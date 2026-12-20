import copy
import json
import unittest
from pathlib import Path

from tools.validate import validate_bundle

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads((EXAMPLES / "threshing.json").read_text())

    def test_examples(self):
        for path in EXAMPLES.glob("*.json"):
            with self.subTest(path=path):
                validate_bundle(json.loads(path.read_text()))

    def test_unknown_character(self):
        self.bundle["story"]["scenes"][0]["character_ids"].append("missing")
        with self.assertRaisesRegex(ValueError, "unknown character"):
            validate_bundle(self.bundle)

    def test_dialogue_budget_and_speaker(self):
        beat = self.bundle["story"]["scenes"][0]["beats"][0]
        beat["dialogue"] = [{"speaker_id": "girl", "text": "来了。", "tone": "平静", "duration_seconds": 5}]
        with self.assertRaisesRegex(ValueError, "dialogue exceeds"):
            validate_bundle(self.bundle)
        beat["dialogue"][0]["duration_seconds"] = 2
        beat["dialogue"][0]["speaker_id"] = "man"
        with self.assertRaisesRegex(ValueError, "unknown speaker"):
            validate_bundle(self.bundle)

    def test_source_span(self):
        beat = self.bundle["story"]["scenes"][0]["beats"][0]
        beat["source"] = {"start_seconds": 4, "end_seconds": 3, "evidence": "画面"}
        with self.assertRaisesRegex(ValueError, "source time"):
            validate_bundle(self.bundle)

    def test_beat_coverage(self):
        self.bundle["storyboard"]["shots"][0]["beat_ids"] = ["beat_02"]
        with self.assertRaisesRegex(ValueError, "beats must be covered"):
            validate_bundle(self.bundle)

    def test_keyframes(self):
        self.bundle["storyboard"]["shots"][0]["keyframes"][1]["moment"] = "start"
        with self.assertRaisesRegex(ValueError, "keyframes"):
            validate_bundle(self.bundle)

    def test_scene_duration(self):
        self.bundle["storyboard"]["shots"][0]["duration_seconds"] += 1
        with self.assertRaisesRegex(ValueError, "duration mismatch"):
            validate_bundle(self.bundle)

    def test_target_duration(self):
        self.bundle["story"]["target_duration_seconds"] = 31
        with self.assertRaisesRegex(ValueError, "target duration"):
            validate_bundle(self.bundle)

    def test_direction_order(self):
        self.bundle["direction"]["shots"].reverse()
        with self.assertRaisesRegex(ValueError, "direction"):
            validate_bundle(self.bundle)

    def test_multi_shot_job(self):
        generation = self.bundle["generation"]
        generation["profile"]["shot_mode"] = "multi_shot"
        first, second = generation["jobs"][:2]
        first["shot_ids"] += second["shot_ids"]
        first["duration_seconds"] += second["duration_seconds"]
        generation["jobs"].pop(1)
        validate_bundle(self.bundle)
        generation["profile"]["max_segment_seconds"] = 7
        with self.assertRaisesRegex(ValueError, "profile duration"):
            validate_bundle(self.bundle)
        generation["profile"]["max_segment_seconds"] = 15
        generation["profile"]["shot_mode"] = "single_shot"
        with self.assertRaisesRegex(ValueError, "one shot"):
            validate_bundle(self.bundle)

    def test_job_coverage(self):
        self.bundle["generation"]["jobs"].pop()
        with self.assertRaisesRegex(ValueError, "cover storyboard"):
            validate_bundle(self.bundle)

    def test_image_mode(self):
        job = self.bundle["generation"]["jobs"][0]
        job["mode"] = "image_to_video"
        with self.assertRaisesRegex(ValueError, "reference images"):
            validate_bundle(self.bundle)
        job["reference_images"] = ["images/scene.png"]
        with self.assertRaisesRegex(ValueError, "unregistered reference"):
            validate_bundle(self.bundle)
        self.bundle["project"]["locations"][0]["reference_images"] = ["images/scene.png"]
        validate_bundle(self.bundle)

    def test_delivery_requires_image_role_without_breaking_legacy_bundles(self):
        job = self.bundle["generation"]["jobs"][0]
        job.update(mode="image_to_video", reference_images=["a.png"])
        self.bundle["project"]["characters"][0]["reference_images"] = ["a.png"]
        validate_bundle(self.bundle)
        with self.assertRaisesRegex(ValueError, "job_01.*image_role"):
            validate_bundle(self.bundle, require_image_roles=True)
        job["image_role"] = "reference_image"
        validate_bundle(self.bundle, require_image_roles=True)

    def test_frame_roles_follow_job_boundaries(self):
        generation = self.bundle["generation"]
        generation["profile"]["shot_mode"] = "multi_shot"
        first, second = self.bundle["storyboard"]["shots"][:2]
        first["keyframes"][0]["image_uri"] = "a.png"
        second["keyframes"][1]["image_uri"] = "b.png"
        second["keyframes"].reverse()
        job = generation["jobs"][0]
        job["shot_ids"] += generation["jobs"].pop(1)["shot_ids"]
        job.update(mode="image_to_video", duration_seconds=8, image_role="first_last_frame",
                   reference_images=["a.png", "b.png"])
        validate_bundle(self.bundle)
        for role, images in [("first_frame", ["b.png"]), ("first_last_frame", ["b.png", "a.png"]),
                             ("first_last_frame", ["a.png", "a.png"])]:
            job.update(image_role=role, reference_images=images)
            with self.subTest(images=images), self.assertRaisesRegex(ValueError, "keyframe"):
                validate_bundle(self.bundle)
        job.update(image_role="reference_image", reference_images=["b.png", "a.png"])
        validate_bundle(self.bundle)

    def test_duplicate_keyframe_moment(self):
        frames = self.bundle["storyboard"]["shots"][0]["keyframes"]
        frames.append(frames[0].copy())
        with self.assertRaisesRegex(ValueError, "keyframe"):
            validate_bundle(self.bundle)

    def test_profile_mode_and_ratio(self):
        profile = self.bundle["generation"]["profile"]
        profile["supported_modes"] = ["image_to_video"]
        with self.assertRaisesRegex(ValueError, "unsupported mode"):
            validate_bundle(self.bundle)
        profile["supported_modes"] = ["text_to_video"]
        profile["aspect_ratios"] = ["9:16"]
        with self.assertRaisesRegex(ValueError, "aspect ratio"):
            validate_bundle(self.bundle)

    def test_retry_records(self):
        job = self.bundle["generation"]["jobs"][0]
        job["attempts"] = [{"number": 1, "status": "failed", "error": "timeout"},
                           {"number": 2, "status": "succeeded", "output_uri": "clips/01.mp4"}]
        validate_bundle(self.bundle)
        job["attempts"][0] = copy.deepcopy(job["attempts"][1])
        job["attempts"][0]["number"] = 1
        with self.assertRaisesRegex(ValueError, "must be last"):
            validate_bundle(self.bundle)

    def test_keyframe_reference(self):
        self.bundle["storyboard"]["shots"][0]["keyframes"][0]["image_uri"] = "frames/01.png"
        job = self.bundle["generation"]["jobs"][0]
        job.update(mode="image_to_video", reference_images=["frames/01.png"])
        validate_bundle(self.bundle)

    def test_prop_references(self):
        self.bundle["project"]["props"] = []
        with self.assertRaisesRegex(ValueError, "unknown prop"):
            validate_bundle(self.bundle)

    def test_prop_states(self):
        self.bundle["direction"]["shots"][6]["blocking"]["prop_states"] = []
        with self.assertRaisesRegex(ValueError, "prop states"):
            validate_bundle(self.bundle)

    def test_attempt_number_integer(self):
        self.bundle["generation"]["jobs"][0]["attempts"] = [{"number": 1.5, "status": "failed", "error": "timeout"}]
        with self.assertRaisesRegex(ValueError, "expected integer"):
            validate_bundle(self.bundle)

    def test_nonfinite_number(self):
        self.bundle["storyboard"]["shots"][0]["duration_seconds"] = float("inf")
        with self.assertRaisesRegex(ValueError, "expected number"):
            validate_bundle(self.bundle)


if __name__ == "__main__":
    unittest.main()
