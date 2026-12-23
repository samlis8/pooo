import json
import subprocess
import sys
import unittest
from pathlib import Path

from tools.adapters import adapt

ROOT = Path(__file__).resolve().parents[1]


class AdapterTests(unittest.TestCase):
    def setUp(self):
        self.job = {"id": "job_01", "shot_ids": ["shot_01"], "mode": "text_to_video",
                    "prompt": "正午打谷场，镜头缓慢横摇。", "duration_seconds": 4,
                    "aspect_ratio": "16:9", "reference_images": [], "attempts": []}

    def test_replicate_inputs_and_native_dialogue(self):
        model = "replicate-seedance-2.0"
        urls = [f"https://example.com/{n}.png" for n in range(9)]
        job = dict(self.job, aspect_ratio="9:16", prompt="图1朝右。图2朝左。\n【原生音画】\n甲：「看图1。」",
                   mode="image_to_video", reference_images=urls, image_role="reference_image")
        request = adapt(job, model)
        self.assertEqual(request["auth_env"], "REPLICATE_API_TOKEN")
        self.assertEqual(request["body"], {"input": dict(reference_images=urls,
            prompt='[Image1]朝右。[Image2]朝左。\n【原生音画】\n甲："看图1。"',
            resolution="720p", generate_audio=True, duration=4, aspect_ratio="9:16")})
        for change in [dict(reference_images=urls[:1]), dict(reference_images=urls*2),
                       dict(prompt="X"*4001), dict(duration_seconds=3)]:
            with self.assertRaises(ValueError):
                adapt(dict(job, **change), model)
        first = dict(job, image_role="first_frame", reference_images=urls[:1], prompt="固定机位")
        self.assertEqual(adapt(first, model)["body"]["input"]["image"], urls[0])
        self.assertNotIn("image", adapt(self.job, model)["body"]["input"])

    def test_minimax_text(self):
        request = adapt(self.job, "minimax-h3")
        self.assertEqual(request["url"], "https://api.minimax.io/v2/video_generation")
        self.assertEqual(request["body"]["model"], "MiniMax-H3")
        self.assertEqual(request["body"]["ratio"], "16:9")
        self.assertEqual(request["body"]["content"], [{"type": "text", "text": self.job["prompt"]}])

    def test_seedance_text(self):
        body = adapt(self.job, "seedance")["body"]
        self.assertEqual(body["model"], "doubao-seedance-2-0-260128")
        self.assertEqual(body["duration"], 4)
        self.assertEqual(body["resolution"], "720p")

    def test_first_and_last_frame(self):
        self.job.update(mode="image_to_video", image_role="first_last_frame",
                        reference_images=["https://example.com/first.png", "https://example.com/last.png"])
        for model in ("minimax-h3", "seedance"):
            with self.subTest(model=model):
                request = adapt(self.job, model)
                self.assertEqual([c["role"] for c in request["body"]["content"][1:]],
                                 ["first_frame", "last_frame"])
        self.assertEqual(adapt(self.job, "minimax-h3")["body"]["ratio"], "adaptive")

    def test_reference_images(self):
        self.job.update(mode="image_to_video", image_role="reference_image",
                        reference_images=["https://example.com/character.png"])
        for model in ("minimax-h3", "seedance"):
            self.assertEqual(adapt(self.job, model)["body"]["content"][1]["role"], "reference_image")

    def test_missing_role_and_local_image(self):
        self.job.update(mode="image_to_video", reference_images=["local.png"])
        with self.assertRaisesRegex(ValueError, "image_role"):
            adapt(self.job, "minimax-h3")
        self.job["image_role"] = "first_frame"
        with self.assertRaisesRegex(ValueError, "HTTP"):
            adapt(self.job, "seedance")

    def test_duration_limits(self):
        for duration in (3, 4.5, 16):
            for model in ("minimax-h3", "seedance"):
                with self.subTest(duration=duration, model=model), self.assertRaises(ValueError):
                    adapt(dict(self.job, duration_seconds=duration), model)

    def test_prompt_limit(self):
        with self.assertRaisesRegex(ValueError, "7000"):
            adapt(dict(self.job, prompt="字" * 7001), "minimax-h3")

    def test_delivery_examples(self):
        for name in ("lantern", "lantern-flf", "threshing-novel"):
            bundle = json.loads((ROOT / "examples" / f"{name}.json").read_text())
            jobs = bundle["generation"]["jobs"]
            for job in jobs:
                for model in ("minimax-h3", "seedance"):
                    with self.subTest(name=name, job=job["id"], model=model):
                        self.assertEqual(adapt(job, model)["body"]["duration"], job["duration_seconds"])
            if name == "lantern-flf":
                first, second = jobs
                self.assertEqual(first["reference_images"][-1], second["reference_images"][0])
                left, right = bundle["storyboard"]["shots"]
                self.assertEqual(left["end_state"], right["start_state"])

    def test_cli_defaults_and_errors(self):
        result = subprocess.run([sys.executable, "tools/adapters.py", "examples/threshing.json",
                                 "--job", "job_02"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual([r["provider"] for r in data["requests"]], ["minimax-h3", "seedance"])
        result = subprocess.run([sys.executable, "tools/adapters.py", "examples/threshing.json",
                                 "--job", "job_03"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(json.loads(result.stdout)["errors"]), 2)


if __name__ == "__main__":
    unittest.main()
