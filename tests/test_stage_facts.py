import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from tools.review_direction import check_timeline, inspect_pair, read, shot_facts
from tools.validate import SCHEMA, validate_board_links, validate_shape

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "tests/acceptance/cases"


class FactTests(unittest.TestCase):
    def test_frozen_inputs(self):
        schema = read(SCHEMA)
        self.assertEqual({p.name for p in CASES.iterdir() if p.is_dir()}, {f"{i:02}" for i in range(1, 11)})
        for p in CASES.iterdir():
            if not p.is_dir():
                continue
            self.assertTrue((p / "brief.txt").read_text().strip())
            for name in ("project", "story", "storyboard", "direction"):
                if (p / (name + ".json")).exists():
                    validate_shape(read(p / (name + ".json")), schema["$defs"][name], schema)
            if (p / "storyboard.json").exists():
                validate_board_links(*(read(p / (s + ".json")) for s in ("project", "story", "storyboard")))

    def test_previous_exit_and_partial_move_when_line_starts(self):
        def facts(case):
            raw = subprocess.check_output([sys.executable, "-B", ROOT / "tools/review_direction.py",
                                           CASES / case, "--facts"])
            return json.loads(raw)["shots"]
        a, b = facts("01")
        self.assertEqual(a["exit"], b["previous_exit"])
        self.assertEqual(b["last_control_before"]["sword"], "@zhang:right-hand")
        self.assertEqual(b["last_control_after"]["shen_cord"], "@zhang:right-wrist")
        self.assertNotIn("shen_cord", a["last_control_after"])
        row, = facts("09")
        self.assertEqual(row["cues"][0]["move"], 1)
        self.assertLess(row["cues"][0]["start"], row["moves"][1]["end_seconds"])

    def test_custody_and_stale_timing(self):
        story, board, log = [read(CASES / "01" / (s + ".json"))
                             for s in ("story", "storyboard", "editorial-timeline")]
        bad = copy.deepcopy(log)
        bad["shots"][1]["moves"][1]["custody"][0]["source"] = "@other"
        with self.assertRaisesRegex(ValueError, "custody"):
            shot_facts(story, board, bad)
        log["shots"][0]["dialogue_refs"][0]["end_seconds"] += 1
        with self.assertRaises(ValueError):
            check_timeline(story, board, log)
        self.assertFalse(shot_facts(story, board, None)[0]["cues"])

    def test_natural_performance_and_legacy_onsets(self):
        shot = dict(shot_id="a", performance="她摸到门闩才开口", camera_movement="固定")
        note = dict(capture="固定 | 露出指尖")
        pair = ({"shots": [shot]}, {"shots": {"a": note}})
        row = dict(shot_id="a", start_seconds=1, end_seconds=3, dialogue_refs=[
            dict(beat_id="b", line_index=0, start_seconds=0, end_seconds=1.5),
            dict(beat_id="b", line_index=1, start_seconds=2, end_seconds=3)])
        log = {"shots": [row]}
        self.assertIn("performance", inspect_pair(pair, log)[0]["a"])
        issues, bridges = inspect_pair(pair, log, require_onsets=False)
        self.assertFalse(issues)
        self.assertEqual(bridges[0]["carry_seconds"], .5)
        note["capture"] = "推近 | 门闩"
        self.assertIn("handoff.capture", inspect_pair(pair, log, require_onsets=False)[0]["a"])
