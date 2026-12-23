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
    def __init__(self, payload, headers=None):
        self.payload = payload
        self.headers = headers or {}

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
        self.qwen_turbo = next(profile for profile in PROFILES if profile["id"] == "qwen-image-2.1-turbo")

    def test_profiles_publish_two_fixed_price_reference_models(self):
        profiles = {profile["id"]: profile for profile in PROFILES}
        for profile_id, price in (("seedream-4.5", "0.04"), ("nano-banana", "0.039")):
            with self.subTest(profile=profile_id):
                profile = profiles[profile_id]
                self.assertEqual(profile["protocol"], "replicate")
                self.assertEqual(profile["price_usd"], price)
                self.assertGreater(profile["max_references"], 1)

    def test_profiles_publish_qwen_models_with_cny_prices(self):
        profiles = {profile["id"]: profile for profile in PROFILES}
        for profile_id, price in (("qwen-image-2.1-turbo", "0.10"),
                                  ("qwen-image-2.1-pro", "0.25")):
            with self.subTest(profile=profile_id):
                profile = profiles[profile_id]
                self.assertEqual(profile["protocol"], "dashscope")
                self.assertEqual(profile["price_cny"], price)
                self.assertNotIn("price_usd", profile)
                self.assertEqual(profile["max_references"], 10)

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

    def test_build_input_maps_qwen_ratio_and_keeps_prompt_and_reference_order(self):
        refs = ["data:image/png;base64,AA==", "data:image/png;base64,BB=="]
        self.assertEqual(build_input(self.qwen_turbo, "原始提示词", "3:4", refs), {
            "model": "qwen-image-2.1-turbo", "prompt": "原始提示词", "image": refs,
            "response_format": "b64_json", "n": 1, "size": "1152x1536",
            "prompt_extend": False, "watermark": False,
        })
        self.assertEqual(build_input(self.qwen_turbo, "竖幅", "9:16", [])["size"], "864x1536")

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

    def test_generate_qwen_submits_once_and_decodes_base64(self):
        calls, submitted = [], []

        def urlopen(request, timeout):
            calls.append(request)
            self.assertEqual(request.full_url,
                             "https://dashscope.aliyuncs.com/compatible-mode/v1/images/generations")
            self.assertEqual(request.get_method(), "POST")
            self.assertEqual(timeout, 600)
            self.assertEqual(request.headers["Authorization"], "Bearer test-token")
            return Response({"data": [{"b64_json": "Z2VuZXJhdGVkLWltYWdl"}]},
                            {"x-request-id": "request-1"})

        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "test-token"}, clear=True), \
             patch("tools.asset_provider.urlopen", side_effect=urlopen):
            result = generate(self.qwen_turbo, "原始提示词", "3:4", [], on_submitted=submitted.append)

        self.assertEqual(result, b"generated-image")
        self.assertEqual(submitted, ["request-1"])
        self.assertEqual(len(calls), 1)
        self.assertEqual(json.loads(calls[0].data)["prompt"], "原始提示词")

    def test_generate_qwen_records_a_local_id_when_response_has_no_request_id(self):
        def urlopen(request, timeout):
            return Response({"data": [{"b64_json": "Z2VuZXJhdGVkLWltYWdl"}]})

        submitted = []
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "test-token"}, clear=True), \
             patch("tools.asset_provider.urlopen", side_effect=urlopen):
            result = generate(self.qwen_turbo, "原始提示词", "3:4", [], on_submitted=submitted.append)

        self.assertEqual(result, b"generated-image")
        self.assertRegex(submitted[0], r"^local-[0-9a-f]{32}$")

    def test_generate_qwen_rejects_invalid_response_without_resubmitting(self):
        calls, submitted = [], []

        def urlopen(request, timeout):
            calls.append(request)
            return Response({"error": {"message": "secret=bad"}}, {"x-request-id": "request-2"})

        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "test-token"}, clear=True), \
             patch("tools.asset_provider.urlopen", side_effect=urlopen):
            with self.assertRaisesRegex(AssetProviderError, "DashScope request failed") as error:
                generate(self.qwen_turbo, "原始提示词", "3:4", [], on_submitted=submitted.append)

        self.assertNotIn("bad", str(error.exception))
        self.assertEqual(submitted, [])
        self.assertEqual(len(calls), 1)

    def test_generate_qwen_rejects_empty_or_malformed_data_without_resubmitting(self):
        for data in ([], {}, ["invalid"]):
            with self.subTest(data=data):
                submitted = []
                with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "test-token"}, clear=True), \
                     patch("tools.asset_provider.urlopen", return_value=Response({"data": data})):
                    with self.assertRaisesRegex(AssetProviderError, "returned no image"):
                        generate(self.qwen_turbo, "原始提示词", "3:4", [],
                                 on_submitted=submitted.append)
                self.assertEqual(submitted, [])


if __name__ == "__main__":
    unittest.main()
