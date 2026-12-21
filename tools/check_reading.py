"""Validate independent reading notes before exposing the creator's plan."""
import argparse
import json
from pathlib import Path

if __package__:
    from .review_storyboard import preflight
else:
    from review_storyboard import preflight


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("working_story", "draft", "reading"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        story, board, reading = (json.loads(path.read_text()) for path in
                                 (args.working_story, args.draft, args.reading))
        lines = {b["id"]: b["dialogue"] for s in story["scenes"]
                 for b in s["beats"] if b["dialogue"]}
        preflight(reading, board, lines)
        print("Reading structure checked. Verify transfer coverage before freezing.")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Reading preflight failed: {exc}\n")
