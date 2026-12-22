"""Install or refresh the complete Pooo suite for the current Codex user, offline."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILLS = ("pooo-story", "pooo-storyboard", "pooo-direction", "pooo-assets",
          "pooo-generation", "pooo-editing")
MARKER = ".pooo-install.json"


def inventory(root):
    files = {}
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Refusing to replace a symbolic link: {path}")
        if path.is_dir() or path == root / MARKER:
            continue
        if path.name == ".DS_Store" or (path.parent.name == "__pycache__" and path.suffix == ".pyc"):
            continue
        if not path.is_file():
            raise ValueError(f"Unexpected file: {path}")
        files[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return files


def stage(dest):
    for directory, pattern in (("tools", "*.py"), ("tools", "*.json"), ("skills", "**/*.md"),
                               ("skills", "*.svg"), ("examples", "*.txt"), ("examples", "*.json"),
                               ("contracts", "*.json")):
        for path in (ROOT / directory).glob(pattern):
            out = dest / path.relative_to(ROOT)
            if path.is_symlink() or path.resolve() != path:
                raise ValueError(f"Unexpected source link: {path}")
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, out)
    entries = {p.parent.name for p in dest.rglob("SKILL.md")}
    if entries != set(SKILLS):
        raise ValueError("Expected the six Pooo Skills. Download the complete repository.")
    for skill in SKILLS:
        entry = dest / "skills" / skill / "SKILL.md"
        if f"name: {skill}" not in entry.read_text(encoding="utf8").splitlines():
            raise ValueError(f"Invalid Skill entry: {entry}")
    for name in ("skills/workflow.md", "skills/output.md", "skills/model-setup.md",
                 "skills/external-input.md", "tools/pooo_config.py", "tools/video_edit.py",
                 "tools/video_execute.py", "tools/asset_images.py", "tools/asset_plan.py"):
        if not (dest / name).is_file():
            raise ValueError(f"Missing suite file: {name}")
    for args in (("deliver.py", "--help"), ("validate.py", "examples/threshing-novel.json")):
        subprocess.run([sys.executable, "-E", "-s", "-B", "tools/" + args[0], args[1]],
                       cwd=dest, check=True, stdout=subprocess.DEVNULL)


def install():
    if sys.version_info < (3, 9):
        raise ValueError("Python 3.9+ required")
    home = Path.home()
    parent = home / ".agents/skills"
    target = parent / "pooo"
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
    for base in (parent, codex / "skills"):
        for skill in SKILLS:
            if (base / skill / "SKILL.md").exists():
                raise ValueError(f"Existing standalone Skill at {base / skill}. Resolve the duplicate first.")
    if target.is_symlink() or (target.exists() and not (target / MARKER).is_file()):
        raise ValueError(f"Unmanaged installation at {target}. No changes made.")
    parent.mkdir(parents=True, exist_ok=True)
    # Keep interrupted upgrades recoverable and out of the Skill search path.
    old = parent.parent / ".pooo-previous"
    if old.exists() or old.is_symlink():
        if old.is_symlink() or target.exists() or not (old / MARKER).is_file():
            raise ValueError(f"Check the existing backup at {old} before continuing.")
        old.rename(target)
    with tempfile.TemporaryDirectory(dir=parent.parent, prefix=".pooo-") as tmp:
        new = Path(tmp) / "new"
        stage(new)
        files = inventory(new)
        (new / MARKER).write_text(json.dumps(files, sort_keys=True), encoding="utf8")
        updating = target.exists()
        if updating:
            current = inventory(target)
            if current != json.loads((target / MARKER).read_text(encoding="utf8")):
                raise ValueError(f"Local changes in {target}. Preserve them before updating.")
            if current == files:
                return "unchanged", target
            target.rename(old)
        try:
            new.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)
            raise
        if updating:
            shutil.rmtree(old)
            return "updated", target
        return "installed", target


if __name__ == "__main__":
    try:
        status, location = install()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"Pooo installation failed: {error}")
    print(f"Pooo {status} at {location}")
    print(", ".join(SKILLS))
    for tool in ("ffmpeg", "ffprobe"):
        print(f"{tool}: {shutil.which(tool) or 'missing (needed for media operations)'}")
