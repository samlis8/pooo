"""Exercise the public installation command without touching the user's Skills."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name) / "test home"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CODEX_HOME=str(self.home / ".codex"), PATH="")
        self.target = self.home / ".agents/skills/pooo"
        self.source = self.home / "source"
        self.source.mkdir()
        for name in ("skills", "examples", "contracts", "tools"):
            shutil.copytree(ROOT / name, self.source / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copyfile(ROOT / "install.py", self.source / "install.py")

    def install(self, success=True):
        result = subprocess.run([sys.executable, self.source / "install.py"], cwd=self.home,
                                text=True, capture_output=True, env=self.env)
        self.assertEqual(result.returncode, 0 if success else 1, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_complete_install_repeat_and_update(self):
        (self.source / "tools/.env").write_text("private")
        output = self.install()
        self.assertIn("ffmpeg", output)
        self.assertEqual(len(list(self.target.glob("skills/*/SKILL.md"))), 6)
        self.assertFalse((self.target / "tools/.env").exists())
        self.assertFalse((self.home / ".pooo").exists())
        subprocess.run([sys.executable, self.target / "tools/validate.py",
                        self.target / "examples/threshing-novel.json"], cwd=self.home,
                       env=self.env, check=True, stdout=subprocess.DEVNULL)
        self.assertIn("unchanged", self.install())
        (self.home / ".pooo").mkdir()
        key = self.home / ".pooo/.env"
        key.write_text("private")
        (self.source / "skills/output.md").write_text("updated")
        self.assertIn("updated", self.install())
        self.assertEqual((self.target / "skills/output.md").read_text(), "updated")
        self.assertEqual(key.read_text(), "private")

    def test_preserve_unmanaged_or_modified_files(self):
        self.target.mkdir(parents=True)
        user = self.target / "notes.txt"
        user.write_text("mine")
        self.install(False)
        self.assertEqual(user.read_text(), "mine")
        user.unlink()
        self.target.rmdir()
        self.install()
        notes = self.target / "skills/output.md"
        notes.write_text("custom")
        self.install(False)
        self.assertEqual(notes.read_text(), "custom")

    def test_interrupted_swap_restores_last_install_before_retry(self):
        self.install()
        backup = self.home / ".agents/.pooo-previous"
        self.target.rename(backup)
        self.assertIn("unchanged", self.install())
        self.assertFalse(backup.exists())
        self.assertTrue((self.target / "tools/validate.py").is_file())

    def test_incomplete_update_preserves_previous_installation(self):
        self.install()
        (self.source / "skills/pooo-direction/SKILL.md").unlink()
        self.install(False)
        self.assertTrue((self.target / "skills/pooo-direction/SKILL.md").is_file())

    def test_existing_individual_skill_is_not_shadowed(self):
        skill = self.home / ".codex/skills/pooo-story"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text("original")
        self.install(False)
        self.assertFalse(self.target.exists())
        self.assertEqual((skill / "SKILL.md").read_text(), "original")

    @unittest.skipIf(os.name == "nt", "requires POSIX symlinks")
    def test_symlink_target_is_refused(self):
        self.target.parent.mkdir(parents=True)
        self.target.symlink_to(self.source, target_is_directory=True)
        self.install(False)
        self.assertTrue(self.target.is_symlink())
