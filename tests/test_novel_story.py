import json
import unittest
from pathlib import Path

from tools.validate import validate_bundle


ROOT = Path(__file__).resolve().parents[1]


class NovelStoryTests(unittest.TestCase):
    def setUp(self):
        self.bundle = json.loads((ROOT / "examples/threshing-novel.json").read_text())
        self.beat = self.bundle["story"]["scenes"][0]["beats"][0]

    def test_faithful_example_composes_with_existing_pipeline(self):
        validate_bundle(self.bundle)
        paragraphs = (ROOT / "examples/threshing-novel.txt").read_text().strip().split("\n\n")[1:]
        beats = [b for scene in self.bundle["story"]["scenes"] for b in scene["beats"]]
        for index, beat in enumerate(beats, 1):
            self.assertEqual(beat["novel_ref"]["paragraph_start"], index)
            self.assertEqual(beat["novel_ref"]["paragraph_end"], index)
        self.assertEqual(len(beats), len(paragraphs))

    def test_adapted_and_original_events(self):
        self.beat["novel_ref"]["kind"] = "adapted"
        validate_bundle(self.bundle)
        self.beat["novel_ref"] = {"kind": "original"}
        with self.assertRaisesRegex(ValueError, "require adaptation mode"):
            validate_bundle(self.bundle)
        self.bundle["story"]["novel_source"]["mode"] = "adaptation"
        validate_bundle(self.bundle)
        self.beat["novel_ref"]["chapter"] = "第一章"
        with self.assertRaisesRegex(ValueError, "cannot reference"):
            validate_bundle(self.bundle)

    def test_missing_or_invalid_references(self):
        ref = self.beat.pop("novel_ref")
        with self.assertRaisesRegex(ValueError, "novel_ref required"):
            validate_bundle(self.bundle)
        self.beat["novel_ref"] = ref
        ref.pop("chapter")
        with self.assertRaisesRegex(ValueError, "chapter and paragraph"):
            validate_bundle(self.bundle)
        ref.update(chapter="第一章", paragraph_start=2, paragraph_end=1)
        with self.assertRaisesRegex(ValueError, "invalid novel paragraph"):
            validate_bundle(self.bundle)

    def test_references_require_novel_source(self):
        self.bundle["story"].pop("novel_source")
        with self.assertRaisesRegex(ValueError, "requires novel_source"):
            validate_bundle(self.bundle)


if __name__ == "__main__":
    unittest.main()
