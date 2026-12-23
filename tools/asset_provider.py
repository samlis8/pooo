"""Submit one approved image-generation request and return its bytes."""
import base64
import json
import re
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

if __package__:
    from .pooo_config import NoRedirect, credential
else:
    from pooo_config import NoRedirect, credential

_opener = build_opener(NoRedirect())
_opener.addheaders = [("User-Agent", "Pooo/0.1.0")]
urlopen = _opener.open


REPLICATE_API = "https://api.replicate.com/v1"
DASHSCOPE_IMAGES_API = "https://dashscope.aliyuncs.com/compatible-mode/v1/images/generations"
MAX_DATA_URI_BYTES = 256 * 1024
MAX_POLLS = 120
POLL_SECONDS = 1
_MODEL_ID = re.compile(r"[a-z0-9][a-z0-9_.-]*/[a-z0-9][a-z0-9_.-]*$")
_DASHSCOPE_MODEL_ID = re.compile(r"qwen-image-2\.1-(?:turbo|pro)$")
_DASHSCOPE_SIZES = {
    "1:1": "1024x1024", "3:2": "1536x1024", "2:3": "1024x1536",
    "4:3": "1344x1008", "3:4": "1152x1536", "4:5": "1024x1280",
    "5:4": "1280x1024", "16:9": "1536x864", "9:16": "864x1536",
}


class AssetProviderError(RuntimeError):
    """A safe, user-facing provider failure that never includes credentials."""


def build_input(profile, prompt, ratio, refs):
    """Build a provider request without reading files or credentials."""
    protocol = profile.get("protocol")
    if protocol not in ("replicate", "dashscope"):
        raise ValueError("unsupported image provider protocol")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be non-empty")
    if ratio not in profile.get("ratios", ()):
        raise ValueError("unsupported image aspect ratio")
    if not isinstance(refs, list) or len(refs) > profile.get("max_references", 0):
        raise ValueError("too many reference images")
    if any(not isinstance(ref, str) or not ref for ref in refs):
        raise ValueError("reference images must be non-empty strings")
    if protocol == "dashscope":
        model = profile.get("model")
        if not isinstance(model, str) or not _DASHSCOPE_MODEL_ID.fullmatch(model):
            raise ValueError("invalid image model")
        body = {
            "model": model,
            "prompt": prompt,
            "response_format": "b64_json",
            "n": 1,
            "size": _DASHSCOPE_SIZES[ratio],
            "prompt_extend": False,
            "watermark": False,
        }
        if refs:
            body["image"] = refs
        return body
    fields = profile.get("input", {})
    try:
        body = dict(fields["fixed"])
        body[fields["prompt_field"]] = prompt
        if "reference_field" in fields:
            if refs:
                body[fields["reference_field"]], = refs
        else:
            body[fields["references_field"]] = refs
        body[fields["ratio_field"]] = ratio
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("invalid image profile input schema") from error
    return body


def _image_mime_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _data_uri(path):
    if not isinstance(path, Path):
        raise ValueError("reference image must be a Path")
    try:
        resolved = path.resolve(strict=True)
        if not resolved.is_file() or resolved.stat().st_size > MAX_DATA_URI_BYTES:
            raise ValueError("reference image must be a regular image file no larger than 256 KiB")
        data = resolved.read_bytes()
    except OSError as error:
        raise ValueError("reference image is unreadable") from error
    mime_type = _image_mime_type(data)
    if mime_type is None:
        raise ValueError("reference image must be PNG, JPEG, or WebP")
    return f"data:{mime_type};base64,{base64.b64encode(data).decode('ascii')}"


def _read_json(request):
    with urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _read_json_response(request, timeout=30):
    with urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8")), getattr(response, "headers", {}) or {}


def _prediction_request(url, token, body=None):
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    return Request(url, data=data, headers=headers)


def _output_url(prediction):
    output = prediction.get("output")
    if isinstance(output, list):
        output = output[0] if output else None
    if not isinstance(output, str):
        raise AssetProviderError("Replicate prediction returned no image")
    parsed = urlsplit(output)
    if parsed.scheme != "https" or not parsed.netloc:
        raise AssetProviderError("Replicate prediction returned an invalid image URL")
    return output


def generate(profile, prompt, ratio, paths, *, on_submitted):
    """Submit exactly one request, report its ID, then return its first image."""
    if not isinstance(paths, list):
        raise ValueError("reference images must be a list of Paths")
    refs = [_data_uri(path) for path in paths]
    input_body = build_input(profile, prompt, ratio, refs)
    if profile.get("protocol") == "dashscope":
        return _generate_dashscope(input_body, on_submitted)
    model = profile.get("model")
    if not isinstance(model, str) or not _MODEL_ID.fullmatch(model):
        raise ValueError("invalid image model")
    token = credential("REPLICATE_API_TOKEN")
    if not token:
        raise AssetProviderError("REPLICATE_API_TOKEN is required")
    create_url = f"{REPLICATE_API}/models/{model}/predictions"
    try:
        prediction = _read_json(_prediction_request(create_url, token, {"input": input_body}))
        prediction_id = prediction.get("id")
        if not isinstance(prediction_id, str) or not prediction_id:
            raise AssetProviderError("Replicate did not return a prediction ID")
        on_submitted(prediction_id)
        poll_url = f"{REPLICATE_API}/predictions/{prediction_id}"
        for _ in range(MAX_POLLS):
            status = prediction.get("status")
            if status == "succeeded":
                output_url = _output_url(prediction)
                download_request = Request(output_url)
                with urlopen(download_request, timeout=30) as response:
                    return response.read()
            if status in ("failed", "canceled"):
                raise AssetProviderError("Replicate prediction failed")
            time.sleep(POLL_SECONDS)
            prediction = _read_json(_prediction_request(poll_url, token))
    except AssetProviderError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise AssetProviderError("Replicate request failed") from None
    raise AssetProviderError("Replicate prediction timed out")


def _generate_dashscope(input_body, on_submitted):
    token = credential("DASHSCOPE_API_KEY")
    if not token:
        raise AssetProviderError("DASHSCOPE_API_KEY is required")
    try:
        result, headers = _read_json_response(
            _prediction_request(DASHSCOPE_IMAGES_API, token, input_body), timeout=600)
        request_id = headers.get("x-request-id") or headers.get("x-dashscope-request-id")
        data = result.get("data") if isinstance(result, dict) else None
        output = data[0].get("b64_json") if isinstance(data, list) and data and isinstance(data[0], dict) else None
        if not isinstance(result, dict) or result.get("error"):
            raise AssetProviderError("DashScope request failed")
        if not isinstance(output, str):
            raise AssetProviderError("DashScope returned no image")
        image = base64.b64decode(output, validate=True)
        if not image:
            raise AssetProviderError("DashScope returned no image")
        on_submitted(request_id if isinstance(request_id, str) and request_id else f"local-{uuid.uuid4().hex}")
        return image
    except AssetProviderError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise AssetProviderError("DashScope request failed") from None
