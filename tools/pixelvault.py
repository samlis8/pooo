"""Explicitly approved, temporary PixelVault hosting for reviewed PNGs."""
import argparse
import hashlib
import json
import re
import secrets
import sys
from http.client import HTTPException
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import reference_transport as transport
from tools.prepare_assets import read, write, require
from tools.video_provider import _RejectRedirect

API = "https://api.pixelvault.dev/v1/images"
LIMIT = 5_000_000


def fetch(req, *, image=False):
    with build_opener(_RejectRedirect()).open(req, timeout=30) as response:
        if image:
            require(response.status == 200 and response.headers.get_content_type() == "image/png",
                    "expected PNG download")
            return response.read(LIMIT + 1)
        return json.loads(response.read(65536))


def upload(data):
    boundary = secrets.token_hex(20)
    header = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="image.png"'
              '\r\nContent-Type: image/png\r\n\r\n').encode()
    req = Request(API, data=header + data + f'\r\n--{boundary}--\r\n'.encode(),
                  headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
    return fetch(req)["data"]


def host(package, approval, dest):
    raw = (package / "assets.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    ids = approval["images"]
    require(approval["allow_public_pixelvault"] is True and digest == approval["manifest_sha256"]
            and isinstance(ids, list) and ids and len(ids) == len(set(ids)), "invalid upload approval")
    items = {item["id"]: item for item in json.loads(raw)["items"]}
    for key in ids:
        transport.candidate(package, items[key], LIMIT + 1)
    dest.mkdir(mode=0o700)
    urls = {}
    for key in ids:
        data = transport.candidate(package, items[key], LIMIT + 1)
        receipt = dest / (key + ".private.json")
        write(receipt, {"status": "submitting"})
        result = upload(data)
        write(receipt, {"id": result["id"], "token": result["delete_token"]})
        url = result["url"]
        parts = urlsplit(url)
        require(parts.scheme == "https" and parts.netloc == "img.pixelvault.dev"
                and result["temporary"] is True and 0 < result["expires_in"] <= 2592000,
                "unexpected host or retention")
        require(fetch(Request(url), image=True) == data, "hosted image differs from candidate")
        urls[key] = url
    write(dest / "selection.json", {"manifest_sha256": digest, "approved": urls})


def cleanup(dest):
    receipts = list(dest.glob("*.private.json"))
    require(receipts, "no upload receipts")
    incomplete = False
    for receipt in receipts:
        item = read(receipt)
        if item.get("status") == "deleted":
            continue
        if item.get("status") == "submitting":
            incomplete = True
            continue
        require(re.fullmatch(r"anon_[\w-]+", item.get("id", ""))
                and re.fullmatch(r"pv_del_[\w-]+", item["token"]), "check incomplete upload receipt")
        req = Request(API + "/" + item["id"], method="DELETE",
                      headers={"Authorization": "Bearer " + item["token"]})
        require(fetch(req)["success"] is True, "deletion not confirmed")
        write(receipt, {"status": "deleted"})
    require(not incomplete, "check incomplete upload receipt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    send = actions.add_parser("upload")
    send.add_argument("package", type=Path)
    send.add_argument("approval", type=Path)
    send.add_argument("dest", type=Path)
    actions.add_parser("cleanup").add_argument("dest", type=Path)
    args = parser.parse_args()
    try:
        if args.action == "upload":
            host(args.package, read(args.approval), args.dest)
        else:
            cleanup(args.dest)
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError):
        parser.exit(1, "Blocked: check approval, PNG files and private upload receipts before retrying.\n")
