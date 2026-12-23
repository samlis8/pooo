"""Submit, query and download one trusted Pooo video-provider request."""

import ipaddress
import json
import os
import re
import socket
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

if __package__:
    from .reference_transport import REPLICATE
else:
    from reference_transport import REPLICATE

TIMEOUT_SECONDS = 30
MAX_DOWNLOAD_BYTES = 512 * 1024 * 1024
_PROVIDERS = {
    REPLICATE: {"host": "api.replicate.com", "task_key": "id"},
    "minimax-h3": {"host": "api.minimax.io", "task_key": "task_id"},
    "seedance": {"host": "ark.cn-beijing.volces.com", "task_key": "id"},
}
_REPLICATE_STATUSES = {
    "starting": "queued", "processing": "running", "succeeded": "succeeded",
    "failed": "failed", "canceled": "cancelled", "aborted": "expired",
}
_STATUSES = {"queued", "running", "succeeded", "failed", "cancelled", "expired"}


class VideoProviderError(ValueError):
    """Safe provider failure that never exposes credentials or remote details."""


class SubmissionRejected(VideoProviderError):
    """A definite refusal before the provider accepted the task."""


class _RejectRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise HTTPError(request.full_url, code, "redirect rejected", headers, fp)


def _provider(request):
    if not isinstance(request, dict):
        raise VideoProviderError("invalid video request")
    provider = _PROVIDERS.get(request.get("provider"))
    if provider is None or request.get("method") != "POST":
        raise VideoProviderError("unsupported video provider")
    if provider is _PROVIDERS[REPLICATE] and (
        request.get("url") != "https://api.replicate.com/v1/models/bytedance/seedance-2.0/predictions"
        or request.get("query_url_template") != "https://api.replicate.com/v1/predictions/{task_id}"
    ):
        raise VideoProviderError("invalid Replicate endpoint")
    parsed = urlsplit(str(request.get("url", "")))
    if (parsed.scheme, parsed.hostname, parsed.username, parsed.password) != (
        "https",
        provider["host"],
        None,
        None,
    ):
        raise VideoProviderError("invalid video provider endpoint")
    if request.get("content_type") != "application/json" or not isinstance(request.get("body"), dict):
        raise VideoProviderError("invalid video provider request")
    return provider


def _request(url, token, body=None):
    if not isinstance(token, str) or not token:
        raise VideoProviderError("video provider token is required")
    headers = {"Authorization": f"Bearer {token}", "User-Agent": "Pooo/1"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
    return Request(url, data=data, headers=headers)


def _read_json(request):
    try:
        with build_opener(_RejectRedirect()).open(request, timeout=TIMEOUT_SECONDS) as response:
            value = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if request.get_method() == "POST" and exc.code in (400, 401, 402, 403, 404, 413, 415, 422, 429):
            raise SubmissionRejected(f"video submission rejected: HTTP {exc.code}") from None
        raise VideoProviderError(f"video provider request failed: HTTP {exc.code}") from None
    except (OSError, HTTPException, ValueError):
        raise VideoProviderError("video provider request failed") from None
    if not isinstance(value, dict):
        raise VideoProviderError("video provider returned an invalid response")
    return value


def _task(data, provider):
    task = data.get("task") if provider is _PROVIDERS["minimax-h3"] else data
    if not isinstance(task, dict):
        raise VideoProviderError("video provider returned an invalid task")
    return task


def submit(request, token):
    """Submit exactly once and return the remote task ID. This function never retries."""
    provider = _provider(request)
    task = _read_json(_request(request["url"], token, request["body"]))
    task_id = task.get(provider["task_key"])
    if not isinstance(task_id, str) or not task_id:
        raise VideoProviderError("video provider did not return a task ID")
    return task_id


def _query_url(request, task_id, provider):
    if not isinstance(task_id, str) or not task_id or any(character.isspace() for character in task_id):
        raise VideoProviderError("invalid video task ID")
    if provider is _PROVIDERS[REPLICATE] and not re.fullmatch(r"[A-Za-z0-9_-]+", task_id):
        raise VideoProviderError("invalid Replicate prediction ID")
    template = request.get("query_url_template")
    if not isinstance(template, str) or template.count("{task_id}") != 1:
        raise VideoProviderError("invalid video provider query endpoint")
    url = template.format(task_id=quote(task_id, safe=""))
    parsed = urlsplit(url)
    if (parsed.scheme, parsed.hostname, parsed.username, parsed.password) != (
        "https",
        provider["host"],
        None,
        None,
    ):
        raise VideoProviderError("invalid video provider query endpoint")
    return url


def query(request, token, task_id):
    """Return normalized remote status and an HTTPS output URL only after success."""
    provider = _provider(request)
    task = _task(_read_json(_request(_query_url(request, task_id, provider), token)), provider)
    remote_task_id = task.get("id")
    if not isinstance(remote_task_id, str) or remote_task_id != task_id:
        raise VideoProviderError("video provider returned a different task")
    status = task.get("status")
    if provider is _PROVIDERS[REPLICATE]:
        if task.get("model", "bytedance/seedance-2.0") != "bytedance/seedance-2.0":
            raise VideoProviderError("Replicate prediction belongs to another model")
        status = _REPLICATE_STATUSES.get(status) if isinstance(status, str) else None
    if not isinstance(status, str) or status not in _STATUSES:
        raise VideoProviderError("video provider returned an invalid task status")
    if status != "succeeded":
        return status, None
    content = task.get("content")
    url = content.get("url") if provider is _PROVIDERS["minimax-h3"] and isinstance(content, dict) else None
    if provider is _PROVIDERS["seedance"] and isinstance(content, dict):
        url = content.get("video_url")
    if provider is _PROVIDERS[REPLICATE]:
        url = task.get("output")
    if not isinstance(url, str) or not url:
        raise VideoProviderError("video provider returned no video URL")
    _safe_download_url(url)
    return status, url


def _safe_download_url(url):
    parsed = urlsplit(url)
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.port not in (None, 443)
    ):
        raise VideoProviderError("video download URL must be HTTPS")
    host = parsed.hostname.rstrip(".").lower()
    if host == "localhost" or host.endswith(".localhost"):
        raise VideoProviderError("unsafe video download host")
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        try:
            addresses = {
                ipaddress.ip_address(row[4][0])
                for row in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            }
        except OSError:
            raise VideoProviderError("video download host could not be resolved") from None
    else:
        addresses = {address}
    if not addresses or any(not address.is_global for address in addresses):
        raise VideoProviderError("unsafe video download host")


def download(url, path):
    """Download an HTTPS video without credentials or redirects, then atomically publish it."""
    _safe_download_url(url)
    if not isinstance(path, Path) or not path.parent.is_dir():
        raise VideoProviderError("video output directory is unavailable")
    temporary = path.with_name(f".{path.name}.part")
    if temporary.exists():
        raise VideoProviderError("video download is already in progress")
    try:
        opener = build_opener(_RejectRedirect())
        with opener.open(Request(url), timeout=TIMEOUT_SECONDS) as response:
            with temporary.open("wb") as output:
                size = 0
                while True:
                    chunk = response.read(64 * 1024)
                    if not chunk:
                        break
                    if not isinstance(chunk, bytes):
                        raise VideoProviderError("video download was invalid")
                    size += len(chunk)
                    if size > MAX_DOWNLOAD_BYTES:
                        raise VideoProviderError("video download was too large")
                    output.write(chunk)
        if not size:
            raise VideoProviderError("video download was empty")
        os.replace(temporary, path)
    except VideoProviderError:
        raise
    except (OSError, HTTPException):
        raise VideoProviderError("video download failed") from None
    finally:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
