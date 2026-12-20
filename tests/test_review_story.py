import copy
import json
import unittest
from pathlib import Path

from tools.review_story import check_full_extract, review


class StoryReviewTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "lantern.json"
        bundle = json.loads(path.read_text())
        self.project = bundle["project"]
        self.story = bundle["story"]
        self.beats = self.story["scenes"][0]["beats"]

    def test_silent_action_and_fractional_exchange(self):
        self.beats[1]["dialogue"] = [
            dict(speaker_id="mei", text="谁？", tone="低声", duration_seconds=1.5),
            dict(speaker_id="mei", text="有人吗？", tone="大声", duration_seconds=1.5),
        ]
        report = review(self.project, self.story)
        self.assertEqual(report["highest_text_rate"]["text"], "有人吗？")
        self.assertEqual(report["highest_text_rate"]["characters_per_second"], 2)
        self.assertEqual(report["duration"], 7)
        self.assertEqual(report["speech"], 3)
        self.assertEqual(report["scenes"][0]["non_speech"], 4)
        first, second = report["beats"]
        self.assertEqual((first["start"], first["end"], first["non_speech"]), (0, 4, 4))
        self.assertEqual((second["start"], second["end"], second["non_speech"]), (4, 7, 0))
        self.assertEqual(report["most_non_speech"], first["id"])
        self.assertEqual(report["densest_dialogue"], second["id"])

    def test_exact_decimal_fit_and_real_overrun(self):
        self.beats[0]["duration_seconds"] = 0.3
        self.story["target_duration_seconds"] = 3.3
        self.beats[0]["dialogue"] = [
            dict(speaker_id="mei", text="啊", tone="急", duration_seconds=t)
            for t in (0.1, 0.2)
        ]
        report = review(self.project, self.story)
        self.assertEqual(report["beats"][0]["non_speech"], 0)
        self.beats[0]["dialogue"][1]["duration_seconds"] = 0.21
        with self.assertRaisesRegex(ValueError, "dialogue exceeds"):
            review(self.project, self.story)

    def test_account_for_only_sequential_action_time(self):
        self.beats[1]["dialogue"] = [
            dict(speaker_id="mei", text="谁？", tone="低声", duration_seconds=3)
        ]
        first, second = [b["id"] for b in self.beats]
        actions = {first: {"approach": 2.8, "recognize light": 1.2}, second: {}}
        report = review(self.project, self.story, actions=actions)
        self.assertEqual(report["beats"][0]["actions"], actions[first])
        actions[second] = {"simultaneous glance": 1}
        with self.assertRaisesRegex(ValueError, "budget"):
            review(self.project, self.story, actions=actions)
        for invalid in ({first: {}}, {first: {}, second: {}, "extra": {}}):
            with self.assertRaisesRegex(ValueError, "beat IDs"):
                review(self.project, self.story, actions=invalid)
        for invalid in ({}, {"": 4}, {"hold": True}, {"turn": -1, "hold": 5}, {"hold": 3}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                review(self.project, self.story, actions={first: invalid, second: {}})

    def test_silent_drama_has_no_dialogue_hotspot(self):
        report = review(self.project, self.story)
        self.assertIsNone(report["densest_dialogue"])
        self.assertIsNone(report["highest_text_rate"])

    def test_compare_story_content_separately_from_timing(self):
        draft = copy.deepcopy(self.story)
        self.beats[0]["duration_seconds"] -= 1
        self.story["target_duration_seconds"] -= 1
        result = review(self.project, self.story, draft)
        self.assertFalse(result["comparison"]["action_or_dialogue_changed"])
        self.assertEqual(result["comparison"]["duration_delta"], -1)
        self.assertEqual(result["comparison"]["speech_delta"], 0)
        self.assertEqual(result["comparison"]["non_speech_delta"], -1)
        self.beats[0]["dialogue"] = [
            dict(speaker_id="mei", text="有人吗？", tone="低声", duration_seconds=1)
        ]
        self.assertTrue(review(self.project, self.story, draft)["comparison"]["action_or_dialogue_changed"])
        self.beats[0]["dialogue"] = []
        self.beats[0]["action"] = "梅停下脚步。"
        self.assertTrue(review(self.project, self.story, draft)["comparison"]["action_or_dialogue_changed"])

    def test_reject_unreliable_draft_timing(self):
        draft = copy.deepcopy(self.story)
        draft["target_duration_seconds"] += 10
        with self.assertRaisesRegex(ValueError, "draft.*duration"):
            review(self.project, self.story, draft)
        draft["target_duration_seconds"] -= 10
        draft["scenes"][0]["beats"][0]["dialogue"] = [
            dict(speaker_id="mei", text="等一下", tone="急", duration_seconds=5)
        ]
        with self.assertRaisesRegex(ValueError, "draft.*dialogue"):
            review(self.project, self.story, draft)

    def test_cannot_compare_different_fidelity_modes(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "threshing-novel.json"
        bundle = json.loads(path.read_text())
        draft = copy.deepcopy(bundle["story"])
        draft["novel_source"]["mode"] = "adaptation"
        with self.assertRaisesRegex(ValueError, "novel source mode"):
            review(bundle["project"], bundle["story"], draft)

    def test_story_only_validation(self):
        self.story["target_duration_seconds"] = 8
        with self.assertRaisesRegex(ValueError, "target duration"):
            review(self.project, self.story)
        self.story["target_duration_seconds"] = 7
        self.beats[0]["prop_ids"] = ["missing"]
        with self.assertRaisesRegex(ValueError, "unknown prop"):
            review(self.project, self.story)

    def test_full_extract_is_opt_in_and_checks_source_clock(self):
        a, b = self.beats
        a["source"] = dict(start_seconds=0, end_seconds=4, evidence="walk")
        b["source"] = dict(start_seconds=4, end_seconds=7, evidence="look")
        check_full_extract(self.story, 7)
        with self.assertRaisesRegex(ValueError, "novel references"):
            check_full_extract(dict(self.story, novel_source={"mode": "faithful"}), 7)
        for duration in (6, 8, 0, float("nan")):
            with self.assertRaises(ValueError):
                check_full_extract(self.story, duration)
        for start in (3.9, 4.1):
            b["source"]["start_seconds"] = start
            with self.assertRaisesRegex(ValueError, "gap or overlap"):
                check_full_extract(self.story, 7)
        b["source"]["start_seconds"] = 4
        a["source"]["end_seconds"] = 0.25
        review(self.project, self.story)  # retimed adaptation can cite a shorter excerpt
        with self.assertRaisesRegex(ValueError, "duration differs"):
            check_full_extract(self.story, 7)
        del a["source"]
        with self.assertRaisesRegex(ValueError, "evidence required"):
            check_full_extract(self.story, 7)
