"""Exercise the distribution as an end user outside the repository."""

import hashlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReleaseTests(unittest.TestCase):
    @unittest.skipUnless((ROOT / ".git").exists(), "release packaging needs a Git checkout")
    def test_clean_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp)
            subprocess.run(["bash", ".github/package.sh", tmp], cwd=ROOT, check=True)
            archive = output / "pooo.zip"
            checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
            self.assertEqual((output / "pooo.zip.sha256").read_text().split(), [checksum, "pooo.zip"])
            diagrams = {f"skills/{name}{lang}.svg" for name in ("workflow", "asset-flow")
                        for lang in ("", ".en")}
            with zipfile.ZipFile(archive) as package:
                self.assertIsNone(package.testzip())
                for name in package.namelist():
                    path = Path(name)
                    self.assertEqual(path.parts[0], "pooo")
                    self.assertNotIn("..", path.parts)
                    if not name.endswith("/"):
                        self.assertIn(path.parts[1], {"README.md", "README.en.md", "install.py", "skills", "contracts", "tools", "examples"})
                        if path.relative_to("pooo").as_posix() not in diagrams:
                            self.assertIn(path.suffix, {".py", ".md", ".json", ".txt"})
                package.extractall(output)
            project = output / "pooo"
            for lang in ("", ".en"):
                readme = (project / f"README{lang}.md").read_text(encoding="utf8")
                images = set(re.findall(r"!\[.*?\]\((.*?)\)", readme))
                self.assertEqual(images, {f"skills/{key}{lang}.svg" for key in ("workflow", "asset-flow")})
                for image in images:
                    self.assertTrue(ET.parse(project / image).getroot().tag.endswith("}svg"))
            self.assertEqual(
                {p.parent.name for p in project.glob("skills/*/SKILL.md")},
                {"pooo-story", "pooo-storyboard", "pooo-direction", "pooo-assets",
                 "pooo-generation", "pooo-editing"},
            )
            home = output / "home"
            home.mkdir()
            env = dict(os.environ, HOME=str(home), USERPROFILE=str(home), CODEX_HOME=str(home / ".codex"))
            subprocess.run([sys.executable, project / "install.py"], env=env, cwd=output, check=True,
                           stdout=subprocess.DEVNULL)
            installed = home / ".agents/skills/pooo"
            for folder in ("skills", "tools", "contracts", "examples"):
                for source in (project / folder).rglob("*"):
                    if source.is_file():
                        self.assertEqual((installed / source.relative_to(project)).read_bytes(), source.read_bytes())
            for args in [
                ["tools/validate.py", "examples/threshing-novel.json"],
                ["tools/adapters.py", "examples/threshing-novel.json", "--job", "segment_01"],
                ["tools/asset_plan.py", "--help"],
                ["tools/video_execute.py", "quote", "--help"],
                ["tools/video_edit.py", "--help"],
            ]:
                subprocess.run([sys.executable, "-E", "-s", *args], cwd=project, check=True,
                               stdout=subprocess.DEVNULL)
