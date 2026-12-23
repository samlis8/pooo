import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from tools import pooo_config as config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.root = self.home / ".pooo"
        self.env = self.root / ".env"
        self.prefs = self.root / "config.json"
        env = patch.dict(os.environ, {"HOME": temp.name, "USERPROFILE": temp.name}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_offline_and_unknown_model_do_not_initialize(self):
        self.assertIsNone(config.preferred("image"))
        self.assertIsNone(config.status()["video"])
        with self.assertRaises(ValueError):
            config.select("image", "seedance")
        self.assertFalse(self.root.exists())

    def test_retired_image_provider_does_not_block_upgrade_or_select_a_replacement(self):
        config.select("video", "seedance")
        saved = config.preferences()
        saved["image"] = {"provider": "retired", "model": "old-image"}
        self.prefs.write_text(json.dumps(saved))
        keys = "RETIRED_KEY=unused\nARK_API_KEY=video-test\n"
        self.env.write_text(keys)
        status = config.status()
        self.assertIsNone(status["image"])
        self.assertEqual(status["video"]["source"], "file")
        self.assertNotIn("RETIRED_KEY", status["credentials"])
        self.assertEqual(json.loads(self.prefs.read_text()), saved)
        config.select("image", "qwen-image-3-pro")
        self.assertEqual(config.preferred("video"), "seedance")
        self.assertEqual(self.env.read_text(), keys)

    def test_first_use_and_switch(self):
        config.select("image", "nano-banana")
        self.assertEqual(
            set(self.env.read_text().splitlines()),
            {"REPLICATE_API_TOKEN=", "MINIMAX_API_KEY=", "ARK_API_KEY="},
        )
        if os.name == "posix":
            for p, mode in [(self.root, 0o700), (self.prefs, 0o600), (self.env, 0o600)]:
                self.assertEqual(p.stat().st_mode & 0o777, mode)
        keys = "REPLICATE_API_TOKEN=local-test\nARK_API_KEY=video-test\n"
        self.env.write_text(keys)
        config.select("video", "seedance")
        config.select("image", "seedream-4.5")
        config.initialize()
        self.assertEqual(config.preferred("image"), "seedream-4.5")
        self.assertEqual(config.preferred("video"), "seedance")
        self.assertEqual(self.env.read_text(), keys)
        self.assertEqual(config.status()["image"]["source"], "file")
        self.assertEqual(config.status()["video"]["source"], "file")
        config.select("video", "minimax-h3")
        self.assertEqual(config.status()["video"]["source"], "missing")
        self.assertNotIn("local-test", self.prefs.read_text())
        os.environ["REPLICATE_API_TOKEN"] = "env-test"
        self.assertEqual(config.credential("REPLICATE_API_TOKEN"), "env-test")
        self.assertEqual(config.status()["image"]["source"], "environment")
        self.assertNotIn("env-test", json.dumps(config.status()))

    def test_bad_files_are_not_replaced_or_echoed(self):
        config.initialize()
        self.prefs.write_text("secret-broken")
        with self.assertRaises(ValueError) as error:
            config.select("image", "nano-banana")
        self.assertNotIn("secret-broken", str(error.exception))
        self.assertEqual(self.prefs.read_text(), "secret-broken")
        for bad in [
            "REPLICATE_API_TOKEN=a\nREPLICATE_API_TOKEN=private",
            "export private",
            "ARK_API_KEY=a b private",
        ]:
            self.env.write_text(bad)
            with self.assertRaises(ValueError) as error:
                config.credential("REPLICATE_API_TOKEN")
            self.assertNotIn("private", str(error.exception))

    @unittest.skipUnless(os.name == "posix", "POSIX permission checks")
    def test_refuses_links_and_exposed_keys(self):
        self.root.symlink_to(self.home)
        with self.assertRaises(ValueError):
            config.initialize()
        self.root.unlink()
        config.initialize()
        self.env.chmod(0o644)
        with self.assertRaises(ValueError):
            config.credential("ARK_API_KEY")
        self.env.unlink()
        self.env.symlink_to(self.prefs)
        with self.assertRaises(ValueError):
            config.initialize()

    def test_fresh_shared_token_without_saved_choices(self):
        model = "replicate-seedance-2.0"
        self.assertEqual(config.key_name("image", "qwen-image-3-pro"), config.key_name("video", model))
        self.assertIsNone(config.status()["video"])
        self.assertFalse(self.root.exists())
        config.initialize()
        self.assertEqual(self.env.read_text().count("REPLICATE_API_TOKEN="), 1)
        self.env.write_text("REPLICATE_API_TOKEN=temporary")
        with patch.object(config, "build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(b'{"username":"example"}')
            self.assertEqual(config.verify("video", model), "authenticated")
            self.assertEqual(opener.return_value.open.call_args.args[0].full_url,
                             "https://api.replicate.com/v1/account")
        self.assertEqual(config.preferences(), {})
        config.select("image", "qwen-image-3-pro")
        config.select("video", model)
        for kind in ("image", "video"):
            self.assertEqual(config.status()[kind]["source"], "file")
            self.assertEqual(config.status()[kind]["provider"], "replicate")
        config.select("video", "seedance")
        self.assertEqual(config.preferred("image"), "qwen-image-3-pro")
        self.assertEqual(config.status()["video"]["variable"], "ARK_API_KEY")

    def test_check_is_read_only_and_redacted(self):
        for kind, model, key, host, payload in [
            ("image", "nano-banana", "REPLICATE_API_TOKEN", "api.replicate.com", {"username": "private"}),
            ("video", "seedance", "ARK_API_KEY", "ark.cn-beijing.volces.com", {"items": []}),
            ("video", "minimax-h3", "MINIMAX_API_KEY", "api.minimax.io", {"items": []}),
        ]:
            with self.subTest(model=model), patch.object(config, "build_opener") as opener:
                config.select(kind, model)
                self.env.write_text(key + "=private")
                config.status()
                opener.assert_not_called()
                send = opener.return_value.open
                send.return_value = io.BytesIO(json.dumps(payload).encode())
                self.assertEqual(config.verify(kind), "authenticated")
                req = send.call_args.args[0]
                self.assertEqual((req.get_method(), req.host, req.data), ("GET", host, None))
                self.assertEqual(req.get_header("Authorization"), "Bearer private")
                send.side_effect = HTTPError("url", 401, "private", None, None)
                with self.assertRaises(ValueError) as error:
                    config.verify(kind)
                self.assertNotIn("private", str(error.exception))

    def test_cli_never_prints_key(self):
        cli = [sys.executable, str(Path(__file__).parents[1] / "tools/pooo_config.py")]
        subprocess.run([*cli, "select", "image", "nano-banana"], check=True, capture_output=True)
        self.env.write_text("REPLICATE_API_TOKEN=private-key")
        result = subprocess.run([*cli, "status"], check=True, capture_output=True, text=True)
        self.assertNotIn("private-key", result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["image"]["source"], "file")

    def test_replicate_uses_selected_token_without_injecting_environment(self):
        from tools import asset_provider

        config.select("image", "nano-banana")
        self.env.write_text('REPLICATE_API_TOKEN="file-only-token"\n')
        profile = json.loads((Path(config.__file__).parent / "image_profiles.json").read_text())[
            "profiles"
        ][1]
        with patch.object(
            asset_provider, "urlopen", return_value=io.BytesIO(b'{"id":"demo","status":"failed"}')
        ) as send:
            with self.assertRaises(asset_provider.AssetProviderError):
                asset_provider.generate(profile, "test", "9:16", [], on_submitted=lambda _: None)
            self.assertEqual(send.call_args.args[0].get_header("Authorization"), "Bearer file-only-token")
        self.assertNotIn("REPLICATE_API_TOKEN", os.environ)

    def test_no_network_on_missing_or_invalid_key(self):
        config.select("image", "seedream-4.5")
        with patch.object(config, "build_opener") as opener:
            for raw in ["", "REPLICATE_API_TOKEN=invalid key"]:
                self.env.write_text(raw)
                with self.assertRaises(ValueError):
                    config.verify("image")
            opener.assert_not_called()

    def test_windows_new_directory_permissions_use_current_sid(self):
        with (
            patch.object(config.subprocess, "check_output", return_value=b'"test","S-1-5-21-123"\r\n'),
            patch.object(config.subprocess, "run") as run,
        ):
            config.restrict_windows(self.home)
        args = run.call_args.args[0]
        self.assertIn("/inheritance:r", args)
        self.assertIn("*S-1-5-21-123:(OI)(CI)F", args)
        self.assertTrue(run.call_args.kwargs["check"])

    def test_one_off_setup_reports_sources_without_saving_model(self):
        config.initialize()
        self.env.write_text("ARK_API_KEY=hidden")
        result = config.status()
        self.assertIsNone(result["video"])
        self.assertEqual(result["credentials"]["ARK_API_KEY"], "file")
        self.assertNotIn("hidden", json.dumps(result))

    def test_windows_acl_verification_fails_closed(self):
        with patch.object(config.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "acl")):
            with self.assertRaisesRegex(ValueError, "private"):
                config.verify_windows_access(self.env)
