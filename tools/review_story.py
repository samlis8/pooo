"""Check a Pooo story before storyboarding and report timing for editorial review."""
import argparse
import json
from pathlib import Path

if __package__:
    from .validate import SCHEMA, validate_shape, validate_story_links
else:
    from validate import SCHEMA, validate_shape, validate_story_links


def content(story):
    return [(beat["action"], [(line["speaker_id"], line["text"]) for line in beat["dialogue"]])
            for scene in story["scenes"] for beat in scene["beats"]]


def review(project, story, draft=None):
    schema = json.loads(SCHEMA.read_text())
    for section, value in (("project", project), ("story", story)):
        validate_shape(value, schema["$defs"][section], schema)
    validate_story_links(project, story)

    scenes, beats = [], []
    highest_rate = None
    cursor = 0
    for scene in story["scenes"]:
        start = cursor
        spoken = 0
        for beat in scene["beats"]:
            seconds = beat["duration_seconds"]
            speech = round(sum(line["duration_seconds"] for line in beat["dialogue"]), 9)
            for line in beat["dialogue"]:
                count = sum(c.isalnum() for c in line["text"])
                rate = count / line["duration_seconds"]
                if highest_rate is None or rate > highest_rate["characters_per_second"]:
                    highest_rate = dict(beat_id=beat["id"], text=line["text"],
                                        seconds=line["duration_seconds"], characters_per_second=rate)
            beats.append(dict(id=beat["id"], start=cursor, end=cursor + seconds,
                              speech=speech, non_speech=round(seconds - speech, 9), action=beat["action"]))
            cursor += seconds
            spoken += speech
        scenes.append(dict(id=scene["id"], start=start, end=cursor, speech=spoken,
                           non_speech=round(cursor - start - spoken, 9)))

    # These are review candidates, never automatic reasons to shorten a scene.
    quiet = max(beats, key=lambda b: b["non_speech"])
    dense = max(beats, key=lambda b: b["speech"] / (b["speech"] + b["non_speech"]))
    report = dict(duration=cursor, speech=sum(s["speech"] for s in scenes),
                  most_non_speech=quiet["id"] if quiet["non_speech"] else None,
                  densest_dialogue=dense["id"] if dense["speech"] else None,
                  highest_text_rate=highest_rate, scenes=scenes, beats=beats)
    if draft is not None:
        validate_shape(draft, schema["$defs"]["story"], schema)
        if draft.get("novel_source", {}).get("mode") != story.get("novel_source", {}).get("mode"):
            raise ValueError("draft and revision must use the same novel source mode")
        report["comparison"] = dict(
            duration_delta=cursor - draft["target_duration_seconds"],
            action_or_dialogue_changed=content(draft) != content(story),
        )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("story", type=Path)
    parser.add_argument("--draft", type=Path, help="Compare with a previously checked story draft")
    args = parser.parse_args()
    try:
        draft = json.loads(args.draft.read_text()) if args.draft else None
        report = review(json.loads(args.project.read_text()), json.loads(args.story.read_text()), draft)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Invalid story input: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
