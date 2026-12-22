"""Exercise the distribution as an end user outside the repository."""

import hashlib
import subprocess
import sys
import tempfile
import unittest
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
            with zipfile.ZipFile(archive) as package:
                self.assertIsNone(package.testzip())
                for name in package.namelist():
                    path = Path(name)
                    self.assertEqual(path.parts[0], "pooo")
                    self.assertNotIn("..", path.parts)
                    if not name.endswith("/"):
                        self.assertIn(path.parts[1], {"README.md", "skills", "contracts", "tools", "examples"})
                        if name != "pooo/skills/workflow.svg":
                            self.assertIn(path.suffix, {".py", ".md", ".json", ".txt"})
                package.extractall(output)
            project = output / "pooo"
            self.assertTrue((project / "README.md").is_file())
            self.assertTrue((project / "skills/workflow.svg").is_file())
            self.assertEqual(
                {p.parent.name for p in project.glob("skills/*/SKILL.md")},
                {"pooo-story", "pooo-storyboard", "pooo-direction", "pooo-assets",
                 "pooo-generation", "pooo-editing"},
            )
            for args in [
                ["tools/validate.py", "examples/threshing-novel.json"],
                ["tools/adapters.py", "examples/threshing-novel.json", "--job", "segment_01"],
                ["tools/video_execute.py", "quote", "--help"],
                ["tools/video_edit.py", "--help"],
            ]:
                subprocess.run([sys.executable, "-E", "-s", *args], cwd=project, check=True,
                               stdout=subprocess.DEVNULL)
