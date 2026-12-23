"""Submit one approved image-generation request and return its bytes."""
import base64
import json
import re
import time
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
MAX_DATA_URI_BYTES = 256 * 1024
MAX_POLLS = 120
POLL_SECONDS = 1
_MODEL_ID = re.compile(r"[a-z0-9][a-z0-9_.-]*/[a-z0-9][a-z0-9_.-]*$")


class AssetProviderError(RuntimeError):
    """A safe, user-facing provider failure that never includes credentials."""


def build_input(profile, prompt, ratio, refs):
    """Build a provider request without reading files or credentials."""
    if profile.get("protocol") != "replicate":
        raise ValueError("unsupported image provider protocol")
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be non-empty")
    if ratio not in profile.get("ratios", ()):
        raise ValueError("unsupported image aspect ratio")
    if not isinstance(refs, list) or len(refs) > profile.get("max_references", 0):
        raise ValueError("too many reference images")
    if any(not isinstance(ref, str) or not ref for ref in refs):
        raise ValueError("reference images must be non-empty strings")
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
