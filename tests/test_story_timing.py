import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.review_story import review, source_review
from tools.story_timing import derive_timing


class StoryTimingTests(unittest.TestCase):
    def setUp(self):
        bundle = json.loads((Path(__file__).resolve().parents[1] / "examples/lantern.json").read_text())
        self.project = bundle["project"]
        self.story = bundle["story"]
        self.story.pop("target_duration_seconds")
        self.scene = self.story["scenes"][0]
        first, second = self.scene["beats"]
        for beat in (first, second):
            beat.pop("duration_seconds")
        first["dialogue"] = [dict(speaker_id="mei", text="喂？", tone="轻声", duration_seconds=t)
                             for t in (1.1, 1.4)]
        self.timeline = {
            first["id"]: [
                dict(location_id="station", lines=[0, 1], actions={"梅走近": 3, "光斑晃动": 1}),
                dict(location_id="station", lines=[], actions={"梅停步": 0.5})],
            second["id"]: [dict(location_id="station", lines=[], actions={"梅抬头": 1.2})],
        }
        self.phase = self.timeline[first["id"]][0]

    def test_parallel_sequential_silent_and_speech_only(self):
        original = copy.deepcopy(self.story)
        result = derive_timing(self.story, self.timeline)
        self.assertEqual(original, self.story)
        self.assertEqual(result["target_duration_seconds"], 4.7)
        self.assertEqual(result["scenes"][0]["beats"][0]["duration_seconds"], 3.5)
        report = review(self.project, result, timeline=self.timeline)
        self.assertEqual(report["beats"][0]["non_speech"], 1)
        self.phase["actions"] = {}
        self.assertEqual(derive_timing(self.story, self.timeline)["target_duration_seconds"], 4.2)

    def test_mismatched_location_and_missing_beat(self):
        self.project["locations"].append(dict(id="road", description="路", reference_images=[]))
        self.phase["location_id"] = "road"
        with self.assertRaisesRegex(ValueError, "location"):
            derive_timing(self.story, self.timeline)
        self.timeline.clear()
        with self.assertRaisesRegex(ValueError, "beat IDs"):
            derive_timing(self.story, self.timeline)

    def test_invalid_phase_and_line_coverage(self):
        for indices in ([1, 0], [0], [0, 0, 1], [0, 1, 2], [False, 1]):
            self.phase["lines"] = indices
            with self.subTest(indices=indices), self.assertRaises(ValueError):
                derive_timing(self.story, self.timeline)
        self.phase["lines"] = [0, 1]
        for actions in ({1: 2}, {"": 1}, {"walk": -1}, {"look": True}, {"walk": float("nan")}):
            self.phase["actions"] = actions
            with self.assertRaises(ValueError):
                derive_timing(self.story, self.timeline)

    def test_locked_budget_and_stale_timing(self):
        result = derive_timing(self.story, self.timeline)
        self.phase["actions"]["梅走近"] = 5
        with self.assertRaisesRegex(ValueError, "duration"):
            review(self.project, result, timeline=self.timeline)
        self.story["target_duration_seconds"] = 10
        with self.assertRaisesRegex(ValueError, "target"):
            derive_timing(self.story, self.timeline)

    def test_split_location_and_preserve_existing_file(self):
        other = dict(self.scene, id="scene_2", location_id="road", beats=[self.scene["beats"].pop()])
        self.story["scenes"].append(other)
        self.project["locations"].append(dict(id="road", description="路", reference_images=[]))
        self.timeline[other["beats"][0]["id"]][0]["location_id"] = "road"
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / name for name in ["project", "untimed", "timeline", "story"]]
            for path, data in zip(paths, [self.project, self.story, self.timeline]):
                path.write_text(json.dumps(data))
            project, untimed, plan, output = paths
            cli = [sys.executable, Path(__file__).resolve().parents[1] / "tools/review_story.py", project]
            cmd = cli + [untimed, "--timeline", plan, "--derive", output]
            result = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(len(json.loads(result.stdout)["scenes"]), 2)
            before = output.read_bytes()
            check = subprocess.run(cli + [output, "--timeline", plan], capture_output=True)
            self.assertEqual(check.returncode, 0, check.stderr)
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(output.read_bytes(), before)
            self.assertEqual(json.loads(untimed.read_text()), self.story)

    def test_breath_inside_parallel_action_and_recheck(self):
        first = self.scene["beats"][0]
        line = first["dialogue"][0]
        line.pop("duration_seconds")
        line["text"] = "喂… 是我。"
        plan = {first["id"]: [[["喂… ", 0.6, 0.4], ["是我。", 0.9, 0]], [["喂？", 1.4, 0]]]}
        timed = derive_timing(self.story, self.timeline, plan)
        self.assertEqual(timed["target_duration_seconds"], 5)
        self.assertEqual(derive_timing(timed, self.timeline, plan), timed)
        report = review(self.project, timed)
        self.assertEqual([r["seconds"] for r in report["voices"]["mei"]], [1.9, 1.4])
        self.assertNotIn("duration_seconds", line)
        plan[first["id"]][0][0][2] = 0
        with self.assertRaisesRegex(ValueError, "reading requires"):
            derive_timing(timed, self.timeline, plan)

    def test_stale_incomplete_and_invalid_readings(self):
        key = self.scene["beats"][0]["id"]
        for bad in [[], [["谁？", 1.1, 0]], [["喂？", 1.2, -0.1]], [["喂？", True, 0]],
                    [["喂？", 0, 1.1]], [["喂？", 1.1, float("nan")]]]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                derive_timing(self.story, self.timeline, {key: [bad, [["喂？", 1.4, 0]]]})
        for plan in [{}, {key: []}, {key: [], "unknown": []}]:
            with self.assertRaises(ValueError):
                derive_timing(self.story, self.timeline, plan)

    def test_excerpt_context_range_and_original(self):
        self.story["novel_source"] = {"mode": "adaptation"}
        first, second = self.scene["beats"]
        first["novel_ref"] = dict(kind="source", chapter="一", paragraph_start=2, paragraph_end=2)
        second["novel_ref"] = dict(kind="original")
        text = "雨停了。\n\n  她在站内谈起山顶。\n"
        rows = source_review(self.project, self.story, text, self.timeline)
        self.assertEqual(rows[0]["source"], {2: "她在站内谈起山顶。"})
        self.assertIn("梅停步", rows[0]["actions"])
        self.assertEqual(rows[1]["source"], {})
        with self.assertRaisesRegex(ValueError, "outside"):
            source_review(self.project, self.story, "只有一段", self.timeline)
        second["novel_ref"] = dict(first["novel_ref"], chapter="二")
        with self.assertRaisesRegex(ValueError, "one chapter"):
            source_review(self.project, self.story, text, self.timeline)
