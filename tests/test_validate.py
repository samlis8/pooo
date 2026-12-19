import copy
import json
import unittest
from pathlib import Path

from tools.validate import validate_bundle

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "lantern.json"


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads(EXAMPLE.read_text())

    def test_example(self):
        validate_bundle(self.bundle)

    def test_unknown_scene(self):
        self.bundle["storyboard"]["shots"][0]["scene_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "unknown scene"):
            validate_bundle(self.bundle)

    def test_duplicate_shot(self):
        shots = self.bundle["storyboard"]["shots"]
        shots.append(copy.deepcopy(shots[0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate_bundle(self.bundle)

    def test_direction_order(self):
        self.bundle["direction"]["shots"].reverse()
        with self.assertRaisesRegex(ValueError, "direction"):
            validate_bundle(self.bundle)

    def test_invalid_duration(self):
        self.bundle["storyboard"]["shots"][0]["duration_seconds"] = 0
        with self.assertRaisesRegex(ValueError, "minimum"):
            validate_bundle(self.bundle)

    def test_image_mode_requires_reference(self):
        self.bundle["generation"]["jobs"][0]["mode"] = "image_to_video"
        with self.assertRaisesRegex(ValueError, "reference image"):
            validate_bundle(self.bundle)

    def test_duration_mismatch(self):
        self.bundle["generation"]["jobs"][0]["duration_seconds"] = 5
        with self.assertRaisesRegex(ValueError, "duration mismatch"):
            validate_bundle(self.bundle)


if __name__ == "__main__":
    unittest.main()
