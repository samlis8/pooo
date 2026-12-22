import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.adapters import adapt, adapt_native

ROOT = Path(__file__).resolve().parents[1]
PROFILES_PATH = ROOT / "tools" / "model_profiles.json"


class ModelProfileTests(unittest.TestCase):
    def setUp(self):
        self.job = {"id": "job_audio", "shot_ids": ["shot_01"], "mode": "text_to_video",
                    "prompt": "雨夜车站，远处列车声。", "duration_seconds": 4,
                    "aspect_ratio": "16:9", "reference_images": [], "attempts": []}

    def test_profiles_declare_capabilities_protocol_and_sources(self):
        profiles = json.loads(PROFILES_PATH.read_text())["profiles"]
        self.assertTrue({"minimax-h3", "seedance"}.issubset({profile["id"] for profile in profiles}))
        for profile in profiles:
            with self.subTest(profile=profile["id"]):
                self.assertIn(profile["native_audio"], (True, False, None))
                self.assertIn(profile["multi_shot"], (True, False, None))
                self.assertIn("duration_seconds", profile)
                self.assertIn("aspect_ratios", profile)
                self.assertIn("modes", profile)
                self.assertIn("image_roles", profile)
                self.assertIn("protocol", profile)
                self.assertTrue(profile["official_sources"][0]["url"].startswith("https://"))

    def test_native_marker_routes_direct_adapt_to_native_preview(self):
        marked = dict(self.job, prompt="雨夜【原生音画】车站，远处列车声。")
        self.assertEqual(adapt(marked, "minimax-h3"), adapt_native(marked, "minimax-h3"))
        request = adapt(marked, "minimax-h3")
        self.assertEqual(request["body"]["content"][0]["text"], marked["prompt"])
        self.assertTrue(request["body"]["generate_audio"])

    def test_unsupported_and_unknown_capabilities_are_distinct(self):
        profiles = json.loads(PROFILES_PATH.read_text())
        unsupported = dict(profiles["profiles"][0], id="unsupported", native_audio=False, multi_shot=False)
        unknown = dict(profiles["profiles"][0], id="unknown", native_audio=None, multi_shot=None)
        with tempfile.TemporaryDirectory() as directory:
            profile_path = Path(directory) / "profiles.json"
            profile_path.write_text(json.dumps({"profiles": [unsupported, unknown]}))
            with patch("tools.adapters.MODEL_PROFILES_PATH", profile_path):
                with self.assertRaisesRegex(ValueError, "does not support native audio"):
                    adapt_native(self.job, "unsupported")
                with self.assertRaisesRegex(ValueError, "does not support multi-shot"):
                    adapt(dict(self.job, shot_ids=["shot_01", "shot_02"]), "unsupported")
                request = adapt_native(dict(self.job, shot_ids=["shot_01", "shot_02"]), "unknown")
        self.assertTrue(any("WARNING" in warning for warning in request["warnings"]))
        self.assertTrue(any("unknown" in warning for warning in request["warnings"]))
        self.assertNotIn("generate_audio", request["body"])

    def test_new_compatible_model_uses_its_own_limits_and_field_names(self):
        profile = json.loads(PROFILES_PATH.read_text())["profiles"][0]
        profile.update(id="example", duration_seconds={"min": 1, "max": 3, "integer": False})
        protocol = profile["protocol"]
        protocol["fields"]["content"] = "inputs"
        protocol["native_audio_parameter"] = {"name": "sound", "value": "native"}
        protocol["body"] = {"model": "example"}
        with patch("tools.adapters.load_model_profiles", return_value={"example": profile}):
            body = adapt_native(dict(self.job, duration_seconds=2.5), "example")["body"]
            self.assertEqual(body["inputs"][0]["text"], self.job["prompt"])
            self.assertEqual(body["duration"], 2.5)
            self.assertEqual(body["sound"], "native")
            self.assertNotIn("generate_audio", body)
            with self.assertRaisesRegex(ValueError, "duration"):
                adapt_native(self.job, "example")

    def test_all_references_survive_repeated_image_role(self):
        images = [f"https://example.org/{i}.png" for i in range(9)]
        job = dict(self.job, mode="image_to_video", image_role="reference_image", reference_images=images)
        for model in ("seedance", "minimax-h3"):
            parts = adapt_native(job, model)["body"]["content"][1:]
            self.assertEqual([part["image_url"]["url"] for part in parts], images)

    def test_cli_marker_uses_native_route(self):
        bundle = json.loads((ROOT / "examples" / "lantern.json").read_text())
        job = bundle["generation"]["jobs"][0]
        job["prompt"] = job["prompt"].replace("，", "，【原生音画】", 1)
        with tempfile.TemporaryDirectory() as directory:
            bundle_path = Path(directory) / "bundle.json"
            bundle_path.write_text(json.dumps(bundle, ensure_ascii=False))
            result = subprocess.run([sys.executable, "tools/adapters.py", str(bundle_path), "--model", "minimax-h3"],
                                    cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("【原生音画】", result.stdout)


if __name__ == "__main__":
    unittest.main()
