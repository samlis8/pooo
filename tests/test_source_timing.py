import json
import unittest
from pathlib import Path

from tools.validate import validate_bundle, validate_source_timing


class SourceTimingTests(unittest.TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "threshing.json"
        self.bundle = json.loads(path.read_text())
        self.board = self.bundle["storyboard"]
        self.board.update(mode="extract", source_video={
            "uri": "source.mp4", "fps_num": 30, "fps_den": 1, "total_frames": 900})
        cursor = 0
        for i, shot in enumerate(self.board["shots"]):
            end = cursor + int(shot["duration_seconds"] * 30)
            shot["source_range"] = {"start_frame": cursor, "end_frame": end,
                                    "transition_in": "start" if i == 0 else "cut",
                                    "verification": "confirmed"}
            cursor = end

    def test_confirmed_bundle(self):
        validate_bundle(self.bundle)
        validate_source_timing(self.board, require_confirmed=True)

    def test_gap_overlap_and_duration(self):
        span = self.board["shots"][1]["source_range"]
        for start in (119, 121):
            span["start_frame"] = start
            with self.assertRaisesRegex(ValueError, "gaps or overlaps"):
                validate_bundle(self.bundle)
        span["start_frame"] = 120
        span["end_frame"] = 239
        with self.assertRaisesRegex(ValueError, "duration differs"):
            validate_bundle(self.bundle)

    def test_pending_and_unknown(self):
        span = self.board["shots"][1]["source_range"]
        span["verification"] = "candidate"
        validate_bundle(self.bundle)
        with self.assertRaisesRegex(ValueError, "needs confirmation"):
            validate_source_timing(self.board, require_confirmed=True)
        span.update(verification="confirmed", transition_in="unknown")
        with self.assertRaisesRegex(ValueError, "needs confirmation"):
            validate_source_timing(self.board, require_confirmed=True)

    def test_missing_metadata_and_creative(self):
        source = self.board.pop("source_video")
        with self.assertRaisesRegex(ValueError, "source_video required"):
            validate_bundle(self.bundle)
        self.board["source_video"] = source
        self.board["mode"] = "creative"
        with self.assertRaisesRegex(ValueError, "requires extract mode"):
            validate_bundle(self.bundle)

    def test_fractional_fps(self):
        board = {"mode": "extract", "source_video": {"uri": "source", "fps_num": 30000,
                 "fps_den": 1001, "total_frames": 300}, "shots": [
                 {"id": "shot", "duration_seconds": 10.01, "source_range": {
                  "start_frame": 0, "end_frame": 300, "transition_in": "start", "verification": "confirmed"}}]}
        validate_source_timing(board, require_confirmed=True)


if __name__ == "__main__":
    unittest.main()
