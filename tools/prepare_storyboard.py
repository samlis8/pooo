"""Print the creative working text without unlocked timing estimates. Keep dialogue intact."""
import argparse
import copy
import json
from pathlib import Path

if __package__:
    from .validate import SCHEMA, validate_shape
else:
    from validate import SCHEMA, validate_shape


def working_story(story, keep_total=False, locked_beats=()):
    schema = json.loads(SCHEMA.read_text())
    validate_shape(story, schema["$defs"]["story"], schema)
    result = copy.deepcopy(story)
    if not keep_total:
        del result["target_duration_seconds"]
    locked = set(locked_beats)
    for scene in result["scenes"]:
        for beat in scene["beats"]:
            if beat["id"] not in locked:
                del beat["duration_seconds"]
            else:
                locked.remove(beat["id"])
    if locked:
        raise ValueError(f"unknown locked beats: {sorted(locked)}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story", type=Path)
    parser.add_argument("--keep-total", action="store_true")
    parser.add_argument("--lock-beat", action="append", default=[])
    args = parser.parse_args()
    try:
        print(json.dumps(working_story(json.loads(args.story.read_text()), args.keep_total,
                                       args.lock_beat), ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Invalid story: {error}\n")
