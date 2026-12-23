"""Personal Pooo model preferences. Only the verify command uses the network."""

import argparse
import json
import os
import re
import stat
import subprocess
import tempfile
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

# Credentials are bound to installed adapters, never to a URL from a project or a preference.
SERVICES = {
    "replicate": ("REPLICATE_API_TOKEN", "https://api.replicate.com/v1/account"),
    "minimax": ("MINIMAX_API_KEY", "https://api.minimax.io/v2/query/video_generation?page_size=1"),
    "ark": (
        "ARK_API_KEY",
        "https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks?page_size=1",
    ),
}
KINDS = ("image", "video")


def models(kind):
    filename = {"image": "image_profiles.json", "video": "model_profiles.json"}[kind]
    profiles = json.loads(Path(__file__).with_name(filename).read_text(encoding="utf8"))["profiles"]
    if kind == "image":
        return {p["id"]: p["protocol"] for p in profiles if p["protocol"] == "replicate"}
    providers = {
        urlsplit(url).hostname: provider
        for provider, (_, url) in SERVICES.items()
        if provider in ("ark", "minimax", "replicate")
    }
    return {p["id"]: providers.get(urlsplit(p["protocol"]["url"]).hostname) for p in profiles}


def key_name(kind, model):
    provider = models(kind).get(model)
    if provider not in SERVICES:
        raise ValueError("Choose a supported model for this stage")
    return SERVICES[provider][0]


def directory():
    return Path.home() / ".pooo"


def private(path, *, folder=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    valid = stat.S_ISDIR(info.st_mode) if folder else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    if not valid or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"Expected a private local {'directory' if folder else 'file'}: {path}")
    if os.name == "posix" and (info.st_uid != os.getuid() or info.st_mode & 0o077):
        raise ValueError(f"Check owner and restrict {path} to {'0700' if folder else '0600'}")
    if os.name == "nt":
        verify_windows_access(path)
    return True


def verify_windows_access(path):
    # Re-read effective inherited and explicit allow rules. Do not trust the parent ACL alone.
    shell = (
        Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    script = """
    $ErrorActionPreference = 'Stop'
    $sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
    $acl = Get-Acl -LiteralPath $env:POOO_ACL_PATH
    $type = [System.Security.Principal.SecurityIdentifier]
    if ($acl.GetOwner($type) -ne $sid) { exit 1 }
    $rules = @($acl.GetAccessRules($true, $true, $type) | Where-Object { $_.AccessControlType -eq 'Allow' })
    if (!$rules.Count -or ($rules | Where-Object { $_.IdentityReference -ne $sid })) { exit 1 }
    """
    try:
        subprocess.run(
            [shell, "-NoProfile", "-NonInteractive", "-Command", script],
            env=dict(os.environ, POOO_ACL_PATH=str(path)),
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        raise ValueError(f"Cannot confirm private access to {path}") from None


def restrict_windows(root):
    # Use the numeric SID so account names and localized group names need no parsing.
    system = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    try:
        user = subprocess.check_output([system / "whoami.exe", "/user", "/fo", "csv", "/nh"])
        sid = re.search(rb'"(S-1-[0-9-]+)"\s*$', user)
        if not sid:
            raise ValueError("Cannot identify Windows account")
        subprocess.run(
            [system / "icacls.exe", root, "/inheritance:r", "/grant:r", f"*{sid[1].decode()}:(OI)(CI)F"],
            check=True,
            capture_output=True,
        )
    except subprocess.SubprocessError:
        raise ValueError("Cannot restrict access to ~/.pooo") from None


def initialize():
    root = directory()
    if not private(root, folder=True):
        root.mkdir(mode=0o700)
        if os.name == "nt":
            restrict_windows(root)
        private(root, folder=True)
    template = "".join(f"{key}=\n" for key, _ in SERVICES.values())
    for name, content in [("config.json", "{}\n"), (".env", template)]:
        path = root / name
        if not private(path):
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="utf8") as out:
                out.write(content)


def preferences():
    root = directory()
    path = root / "config.json"
    if not private(root, folder=True) or not private(path):
        return {}
    try:
        saved = json.loads(path.read_text(encoding="utf8"))
        if not isinstance(saved, dict):
            raise ValueError
        for kind in KINDS:
            if kind in saved:
                choice = saved[kind]
                # A retired image provider must not block video preferences on upgrade.
                if (kind == "image" and isinstance(choice["provider"], str)
                        and isinstance(choice["model"], str) and choice["provider"] not in SERVICES
                        and choice["model"] not in models(kind)):
                    del saved[kind]
                    continue
                if (
                    choice["provider"] not in SERVICES
                    or models(kind)[choice["model"]] != choice["provider"]
                ):
                    raise ValueError
    except (ValueError, KeyError, TypeError):
        raise ValueError("Invalid model preferences in ~/.pooo/config.json") from None
    return saved


def preferred(kind):
    return preferences().get(kind, {}).get("model")


def select(kind, model):
    provider = models(kind).get(model)
    if provider not in SERVICES:
        raise ValueError("Choose a supported model for this stage")
    initialize()
    saved = preferences()
    choice = {"model": model, "provider": provider}
    if saved.get(kind) == choice:
        return
    saved[kind] = choice
    with tempfile.NamedTemporaryFile("w", dir=directory(), encoding="utf8", delete=False) as tmp:
        json.dump(saved, tmp, indent=2, ensure_ascii=False)
        tmp.write("\n")
    try:
        os.replace(tmp.name, directory() / "config.json")
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def _file_entries():
    root = directory()
    path = root / ".env"
    if not private(root, folder=True) or not private(path):
        return {}
    entries = {}
    try:
        for raw in path.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            key, sep, value = line.partition("=")
            key, value = key.strip(), value.strip()
            if not sep or not key.isidentifier() or key in entries:
                raise ValueError
            if value.startswith(("'", '"')):
                if len(value) < 2 or value[-1] != value[0]:
                    raise ValueError
                value = value[1:-1]
            if any(c.isspace() for c in value):
                raise ValueError
            entries[key] = value
    except ValueError:
        raise ValueError("Invalid ~/.pooo/.env. Use one KEY=value per line without duplicates.") from None
    return entries


def _secret(name, entries=None):
    if name not in {key for key, _ in SERVICES.values()}:
        raise ValueError("Unsupported credential")
    token = os.getenv(name, "").strip()
    source = "environment"
    if not token:
        token = (_file_entries() if entries is None else entries).get(name, "")
        source = "file"
    if token and not all(33 <= ord(char) <= 126 for char in token):
        raise ValueError(f"Invalid format for {name}")
    return token, source if token else "missing"


def credential(name):
    return _secret(name)[0]


def status():
    saved = preferences()
    entries = _file_entries()
    result = {"directory": str(directory()), "key_file": str(directory() / ".env")}
    result["credentials"] = {name: _secret(name, entries)[1] for name, _ in SERVICES.values()}
    for kind in KINDS:
        result[kind] = None
        if kind in saved:
            model = saved[kind]["model"]
            name = key_name(kind, model)
            result[kind] = dict(
                provider=saved[kind]["provider"],
                model=model,
                variable=name,
                source=result["credentials"][name],
            )
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def verify(kind, model=None):
    provider = models(kind).get(model if model is not None else preferred(kind))
    if not provider:
        raise ValueError("Select a model first")
    name, url = SERVICES[provider]
    key = credential(name)
    if not key:
        raise ValueError(f"Configure {name} before verification")
    request = Request(url, headers={"Authorization": f"Bearer {key}", "User-Agent": "Pooo/1"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            data = json.load(response)
    except HTTPError as error:
        raise ValueError(f"Authentication not verified: HTTP {error.code}") from None
    except (OSError, HTTPException, ValueError):
        raise ValueError("Authentication not verified: service unavailable or invalid response") from None
    if (
        not isinstance(data, dict)
        or data.get("error")
        or not (data.get("username") if provider == "replicate" else isinstance(data.get("items"), list))
    ):
        raise ValueError("Authentication not verified: unexpected response")
    return "authenticated"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("init", "status", "select", "verify"):
        cmd = commands.add_parser(action)
        if action in ("select", "verify"):
            cmd.add_argument("kind", choices=KINDS)
        if action == "select":
            cmd.add_argument("model")
        elif action == "verify":
            cmd.add_argument("--model", help="Verify this model's provider without saving a preference")
    args = parser.parse_args()
    try:
        if args.command == "init":
            initialize()
        elif args.command == "select":
            select(args.kind, args.model)
        result = status()
        if args.command == "verify":
            result["verification"] = verify(args.kind, args.model)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Configuration blocked: {exc}\n")


if __name__ == "__main__":
    main()
