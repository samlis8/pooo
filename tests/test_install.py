"""Exercise the public installation command without touching the user's Skills."""
import json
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

    def test_replicate_first_use_without_preferences(self):
        for key in ("REPLICATE_API_TOKEN", "DASHSCOPE_API_KEY", "ARK_API_KEY", "MINIMAX_API_KEY"):
            self.env.pop(key, None)
        self.install()

        def cli(tool, *args):
            out = subprocess.run([sys.executable, "-B", "tools/" + tool + ".py", *args],
                                 cwd=self.target, env=self.env, text=True, capture_output=True)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertNotIn("test-replicate-secret", out.stdout + out.stderr)
            return json.loads(out.stdout)

        model = "replicate-seedance-2.0"
        fresh = cli("pooo_config", "status")
        self.assertIsNone(fresh["image"])
        self.assertIsNone(fresh["video"])
        self.assertEqual(set(fresh["credentials"].values()), {"missing"})
        preview = cli("adapters", "examples/lantern-flf.json", "--model", model, "--job", "job_01")
        self.assertEqual(preview["requests"][0]["auth_env"], "REPLICATE_API_TOKEN")
        # Walk the installed CLIs through delivery and a one-job estimate before key setup.
        locked, draft, gen = (self.home / name for name in ("locked", "draft", "generation"))
        locked.mkdir()
        draft.mkdir()
        bundle = json.loads((self.target / "examples/lantern-flf.json").read_text())
        for name, value in bundle.items():
            folder = draft if name == "generation" else locked
            (folder / (name + ".json")).write_text(json.dumps(value))
        timeline = dict(duration_seconds=18, shots=[
            dict(shot_id="shot_1", start_seconds=0, end_seconds=10, dialogue_refs=[]),
            dict(shot_id="shot_2", start_seconds=10, end_seconds=18, dialogue_refs=[])])
        plan = dict(language="普通话", voices={}, visibility={}, cast={"job_01": ["mei"], "job_02": ["mei"]})
        (locked / "editorial-timeline.json").write_text(json.dumps(timeline))
        (draft / "native-plan.json").write_text(json.dumps(plan))
        report = cli("deliver", "generation", draft, gen, "--locked", locked,
                     "--assets", "preview", "--preview", "--model", model)
        self.assertEqual(report["status"], "ready")
        quote = cli("video_execute", "quote", gen, self.home / "estimate.json", "--job", "job_01",
                    "--model", model, "--currency", "USD", "--rate", "0.18", "--basis", "offline fixture")
        self.assertEqual(quote["total"], "1.80")
        self.assertFalse((gen / "video-runs").exists())
        self.assertFalse((self.home / ".pooo").exists())
        setup = cli("pooo_config", "init")
        keyfile = Path(setup["key_file"])
        self.assertEqual(keyfile, self.home / ".pooo/.env")
        keyfile.write_text(keyfile.read_text().replace("REPLICATE_API_TOKEN=",
                                                      "REPLICATE_API_TOKEN=test-replicate-secret"))
        status = cli("pooo_config", "status")
        self.assertEqual(status["credentials"]["REPLICATE_API_TOKEN"], "file")
        self.assertIsNone(status["video"])
        self.assertIsNone(status["image"])
        self.assertEqual(json.loads((self.home / ".pooo/config.json").read_text()), {})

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
