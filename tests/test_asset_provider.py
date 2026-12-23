import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.asset_provider import AssetProviderError, build_input, generate


ROOT = Path(__file__).resolve().parents[1]
PROFILES = json.loads((ROOT / "tools" / "image_profiles.json").read_text())["profiles"]


class Response:
    def __init__(self, payload):
        self.payload = payload

    def read(self):
        if isinstance(self.payload, bytes):
            return self.payload
        return json.dumps(self.payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class AssetProviderTests(unittest.TestCase):
    def setUp(self):
        self.seedream = next(profile for profile in PROFILES if profile["id"] == "seedream-4.5")

    def test_profiles_publish_two_fixed_price_reference_models(self):
        profiles = {profile["id"]: profile for profile in PROFILES}
        for profile_id, price in (("seedream-4.5", "0.04"), ("nano-banana", "0.039")):
            with self.subTest(profile=profile_id):
                profile = profiles[profile_id]
                self.assertEqual(profile["protocol"], "replicate")
                self.assertEqual(profile["price_usd"], price)
                self.assertGreater(profile["max_references"], 1)

    def test_unknown_protocol_cannot_fall_back_to_replicate(self):
        with patch("tools.asset_provider.urlopen") as send, self.assertRaisesRegex(ValueError, "protocol"):
            generate(dict(self.seedream, protocol="retired"), "test", "1:1", [], on_submitted=lambda _: None)
        send.assert_not_called()

    def test_build_input_uses_profile_schema_and_all_references(self):
        refs = ["data:image/png;base64,AA==", "https://example.test/reference.jpg"]
        body = build_input(self.seedream, "夜雨中的车站", "9:16", refs)
        self.assertEqual(body["prompt"], "夜雨中的车站")
        self.assertEqual(body["aspect_ratio"], "9:16")
        self.assertEqual(body["image_input"], refs)
        self.assertEqual(body["max_images"], 1)
        self.assertEqual(body["sequential_image_generation"], "disabled")

    def test_build_input_accepts_an_extension_profile_with_its_own_field_names(self):
        profile = dict(self.seedream, id="extension", max_references=1)
        profile["input"] = {"prompt_field": "caption", "references_field": "frames",
                            "ratio_field": "canvas", "fixed": {"samples": 1}}
        self.assertEqual(build_input(profile, "test", "1:1", ["placeholder"]),
                         {"caption": "test", "frames": ["placeholder"], "canvas": "1:1", "samples": 1})

    def test_replicate_qwen_optional_single_image_and_token(self):
        for owner, name in (("qwen", "qwen-image-2"), ("qwen", "qwen-image-2-pro"),
                            ("alibaba", "qwen-image-3-pro")):
            profile = next(p for p in PROFILES if p["id"] == name)
            body = build_input(profile, "原文", "3:4", [])
            self.assertEqual(body, {"prompt":"原文", "aspect_ratio":"3:4", "enable_prompt_expansion":False})
            self.assertEqual(build_input(profile, "原文", "3:4", ["asset:a"]), dict(body,image="asset:a"))
            with self.assertRaises(ValueError):
                build_input(profile, "原文", "3:4", ["a","b"])
            with patch.dict(os.environ, {"REPLICATE_API_TOKEN":"test-token"}, clear=True), \
                 patch("tools.asset_provider.urlopen", side_effect=[
                     Response({"id":"q1","status":"succeeded","output":"https://replicate.delivery/q.png"}),
                     Response(b"image")]) as send:
                self.assertEqual(generate(profile, "原文", "3:4", [], on_submitted=lambda _: None), b"image")
            req = send.call_args_list[0].args[0]
            self.assertEqual(req.full_url, f"https://api.replicate.com/v1/models/{owner}/{name}/predictions")
            self.assertEqual(req.headers["Authorization"], "Bearer test-token")
            self.assertEqual(json.loads(req.data), {"input":body})

    def test_generate_submits_once_polls_and_downloads_output(self):
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / "approved.png"
            image.write_bytes(b"\x89PNG\r\n\x1a\nimage")
            calls, submitted = [], []

            def urlopen(request, timeout):
                calls.append(request)
                if request.full_url.endswith("/predictions"):
                    return Response({"id": "prediction-1", "status": "starting"})
                if request.full_url.endswith("/prediction-1"):
                    return Response({"id": "prediction-1", "status": "succeeded",
                                     "output": ["https://replicate.delivery/result.png"]})
                self.assertEqual(request.full_url, "https://replicate.delivery/result.png")
                self.assertNotIn("Authorization", request.headers)
                return Response(b"generated-image")

            with patch.dict(os.environ, {"REPLICATE_API_TOKEN": "test-token"}, clear=True), \
                 patch("tools.asset_provider.urlopen", side_effect=urlopen), \
                 patch("tools.asset_provider.time.sleep"):
                result = generate(self.seedream, "雨夜", "9:16", [image], on_submitted=submitted.append)

        self.assertEqual(result, b"generated-image")
        self.assertEqual(submitted, ["prediction-1"])
        self.assertEqual(sum(request.get_method() == "POST" for request in calls), 1)
        request_body = json.loads(calls[0].data)
        self.assertTrue(request_body["input"]["image_input"][0].startswith("data:image/png;base64,"))

    def test_generate_failing_prediction_never_resubmits_or_exposes_provider_error(self):
        calls, submitted = [], []

        def urlopen(request, timeout):
            calls.append(request)
            if request.full_url.endswith("/predictions"):
                return Response({"id": "prediction-2", "status": "starting"})
            return Response({"id": "prediction-2", "status": "failed", "error": "token=test-token"})

        with patch.dict(os.environ, {"REPLICATE_API_TOKEN": "test-token"}, clear=True), \
             patch("tools.asset_provider.urlopen", side_effect=urlopen), \
             patch("tools.asset_provider.time.sleep"):
            with self.assertRaisesRegex(AssetProviderError, "prediction failed") as error:
                generate(self.seedream, "雨夜", "9:16", [], on_submitted=submitted.append)

        self.assertNotIn("test-token", str(error.exception))
        self.assertEqual(submitted, ["prediction-2"])
        self.assertEqual(sum(request.get_method() == "POST" for request in calls), 1)

if __name__ == "__main__":
    unittest.main()
