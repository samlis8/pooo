"""Digest-addressed PNG references. Only a submission needs the inline bytes."""
import base64
import copy
import hashlib
import json
import re
import struct
import subprocess

PREFIX = "pooo-png:"
DATA = "data:image/png;base64,"
MAX_IMAGE = 30_000_000
MAX_BODY = 64_000_000
REPLICATE = "replicate-seedance-2.0"
INLINE_MODELS = ("seedance", REPLICATE)


def local(ref):
    if not ref.startswith(PREFIX):
        return False
    if not re.fullmatch(PREFIX + "[0-9a-f]{64}", ref):
        raise ValueError("invalid local PNG digest")
    return True


def path(root, ref):
    if not local(ref):
        raise ValueError("expected a local PNG")
    return root / "references" / (ref[len(PREFIX):] + ".png")


def verified(file, digest, limit=MAX_IMAGE):
    if file.is_symlink() or file.parent.is_symlink() or not file.is_file():
        raise ValueError("missing or linked reference image")
    with file.open("rb") as stream:
        data = stream.read(limit)
    if len(data) >= limit:
        raise ValueError("reference image too large")
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("changed candidate or reference image")
    if not data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") or len(data) < 33:
        raise ValueError("expected PNG reference")
    return data


def candidate(package, item, limit=MAX_IMAGE):
    file = package / "media" / (item["id"] + ".png")
    if (not re.fullmatch(r"[\w-]+", item["id"]) or item["file"] != file.relative_to(package).as_posix()
            or item["status"] != "candidate" or item["role"] not in ("image", "boundary")):
        raise ValueError("not a reviewed PNG candidate")
    data = verified(file, item["sha256"], limit)
    check = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist",
                            "pipe", "-f", "image2pipe", "-c:v", "png", "-i", "pipe:0",
                            "-frames:v", "1", "-f", "null", "-"], input=data, stderr=subprocess.PIPE)
    if check.returncode or check.stderr:
        raise ValueError("invalid PNG reference")
    return data


def stage(dest, ref, data):
    target = path(dest, ref)
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(data)


def _slots(request):
    body = request["body"]
    if request["provider"] == REPLICATE:
        params = body["input"]
        for key in ("image", "last_frame_image"):
            if key in params:
                yield params, key
        refs = params.get("reference_images", [])
        for index in range(len(refs)):
            yield refs, index
    else:
        for part in body["content"]:
            if part["type"] == "image_url":
                yield part["image_url"], "url"


def prepare(root, request, *, encode=False):
    """Preflight the exact JSON wire size. Keep previews and approved quotes compact."""
    if request["provider"] not in INLINE_MODELS:
        return request
    body = request["body"]
    size = len(json.dumps(body, ensure_ascii=False).encode())
    result = copy.deepcopy(request) if encode else request
    for container, key in _slots(result):
        ref = container[key]
        if not local(ref):
            continue
        data = verified(path(root, ref), ref[len(PREFIX):])
        width, height = struct.unpack(">II", data[16:24])
        if not (300 <= min(width, height) <= max(width, height) <= 6000 and 0.4 <= width / height <= 2.5):
            raise ValueError("Seedance requires 300–6000 px and aspect ratio 0.4–2.5")
        size += len(DATA) + 4 * ((len(data) + 2) // 3) - len(ref)
        if size > MAX_BODY:
            raise ValueError("Seedance request exceeds 64 MB; reduce images or authorize HTTPS hosting")
        if encode:
            container[key] = DATA + base64.b64encode(data).decode("ascii")
    return result
