"""Print the creative working text without unlocked timing estimates. Keep dialogue intact."""
import argparse
import copy
import json
from hashlib import sha256
from pathlib import Path

if __package__:
    from . import visual_style as visual
    from .validate import SCHEMA, validate_shape
else:
    import visual_style as visual
    from validate import SCHEMA, validate_shape


def creative_input(path):
    folder = path.parent
    style = folder / (visual.KEY + ".json")
    record = json.loads(style.read_text(encoding="utf8")) if style.exists() else None
    project = folder / "project.json"
    visual.confirmed(record, json.loads(project.read_text(encoding="utf8")))
    receipt = folder / "delivery-check.json"
    if receipt.exists():
        prior = json.loads(receipt.read_text(encoding="utf8"))
        if prior["stage"] != "story" or prior["status"] != "ready":
            raise ValueError("expected a ready story before creative storyboarding")
        for key, source in (("project", project), ("story", path), (visual.KEY, style)):
            if sha256(source.read_bytes()).hexdigest() != prior["sha256"].get(key):
                raise ValueError(f"modified upstream {key}")
    return json.loads(path.read_text(encoding="utf8"))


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
        print(json.dumps(working_story(creative_input(args.story), args.keep_total,
                                       args.lock_beat), ensure_ascii=False, indent=2))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(1, f"Invalid story: {error}\n")
