"""Check a Pooo story before storyboarding and report timing for editorial review."""
import argparse
import json
import math
from pathlib import Path

if __package__:
    from .story_timing import derive_timing
    from .validate import SCHEMA, validate_shape, validate_story_links
else:
    from story_timing import derive_timing
    from validate import SCHEMA, validate_shape, validate_story_links


def content(story):
    return [(beat["action"], [(line["speaker_id"], line["text"]) for line in beat["dialogue"]])
            for scene in story["scenes"] for beat in scene["beats"]]


def check_actions(beats, actions):
    if not isinstance(actions, dict) or set(actions) != {b["id"] for b in beats}:
        raise ValueError("action plan must match beat IDs")
    for beat in beats:
        intervals = actions[beat["id"]]
        if not isinstance(intervals, dict) or any(
            not label.strip() or type(t) not in (int, float) or not math.isfinite(t) or t <= 0
            for label, t in intervals.items()
        ):
            raise ValueError(f"{beat['id']}: expected named actions with positive seconds")
        if not math.isclose(sum(intervals.values()), beat["non_speech"], abs_tol=1e-9):
            raise ValueError(f"{beat['id']}: action budget must total {beat['non_speech']}s outside dialogue")
        beat["actions"] = intervals


def review(project, story, draft=None, *, actions=None, timeline=None):
    schema = json.loads(SCHEMA.read_text())
    for section, value in (("project", project), ("story", story)):
        validate_shape(value, schema["$defs"][section], schema)
    validate_story_links(project, story)
    if timeline is not None:
        derive_timing(story, timeline)

    scenes, beats = [], []
    highest_rate = None
    voices = {}
    cursor = 0
    for scene in story["scenes"]:
        start = cursor
        spoken = 0
        for beat in scene["beats"]:
            seconds = beat["duration_seconds"]
            speech = round(sum(line["duration_seconds"] for line in beat["dialogue"]), 9)
            for index, line in enumerate(beat["dialogue"]):
                count = sum(c.isalnum() for c in line["text"])
                rate = count / line["duration_seconds"]
                voices.setdefault(line["speaker_id"], []).append(dict(
                    beat=beat["id"], index=index, tone=line["tone"], text=line["text"],
                    seconds=line["duration_seconds"], text_rate=round(rate, 3)))
                if highest_rate is None or rate > highest_rate["characters_per_second"]:
                    highest_rate = dict(beat_id=beat["id"], text=line["text"],
                                        seconds=line["duration_seconds"], characters_per_second=rate)
            beats.append(dict(id=beat["id"], start=cursor, end=cursor + seconds,
                              speech=speech, non_speech=round(seconds - speech, 9), action=beat["action"]))
            cursor += seconds
            spoken += speech
        scenes.append(dict(id=scene["id"], start=start, end=cursor, speech=spoken,
                           non_speech=round(cursor - start - spoken, 9)))

    if actions is not None:
        check_actions(beats, actions)

    # These are review candidates, never automatic reasons to shorten a scene.
    quiet = max(beats, key=lambda b: b["non_speech"])
    dense = max(beats, key=lambda b: b["speech"] / (b["speech"] + b["non_speech"]))
    report = dict(duration=cursor, speech=sum(s["speech"] for s in scenes),
                  most_non_speech=quiet["id"] if quiet["non_speech"] else None,
                  densest_dialogue=dense["id"] if dense["speech"] else None,
                  highest_text_rate=highest_rate, scenes=scenes, beats=beats)
    report["voices"] = voices
    if draft is not None:
        validate_shape(draft, schema["$defs"]["story"], schema)
        if draft.get("novel_source", {}).get("mode") != story.get("novel_source", {}).get("mode"):
            raise ValueError("draft and revision must use the same novel source mode")
        # The revision may use different project assets. Check the draft's own timing.
        draft_duration = draft_speech = 0
        for scene in draft["scenes"]:
            for beat in scene["beats"]:
                spoken = sum(line["duration_seconds"] for line in beat["dialogue"])
                if spoken - beat["duration_seconds"] > 1e-9:
                    raise ValueError(f"draft {beat['id']}: dialogue exceeds beat duration")
                draft_speech += spoken
                draft_duration += beat["duration_seconds"]
        if not math.isclose(draft_duration, draft["target_duration_seconds"]):
            raise ValueError("draft: target duration mismatch")
        delta = cursor - draft_duration
        speech_delta = report["speech"] - draft_speech
        report["comparison"] = dict(
            duration_delta=round(delta, 9),
            speech_delta=round(speech_delta, 9),
            non_speech_delta=round(delta - speech_delta, 9),
            action_or_dialogue_changed=content(draft) != content(story),
        )
    return report


def source_review(project, story, text, timeline):
    """Show evidence for editorial comparison of one heading-free excerpt."""
    paragraphs = [p.strip() for p in text.splitlines() if p.strip()]
    places = {p["id"]: p["description"] for p in project["locations"]}
    rows = []
    chapters = set()
    if not story.get("novel_source"):
        raise ValueError("--source requires novel references")
    for scene in story["scenes"]:
        for beat in scene["beats"]:
            ref = beat["novel_ref"]
            evidence = {}
            if ref["kind"] != "original":
                chapters.add(ref["chapter"])
                if len(chapters) > 1:
                    raise ValueError("--source accepts one chapter or excerpt")
                start, end = int(ref["paragraph_start"]), int(ref["paragraph_end"])
                if not 1 <= start <= end <= len(paragraphs):
                    raise ValueError(f"{beat['id']}: source range outside excerpt")
                evidence = {i: paragraphs[i-1] for i in range(start, end+1)}
            actions = [a for phase in timeline[beat["id"]] for a in phase["actions"]] if timeline else []
            rows.append(dict(beat=beat["id"], source=evidence, place=places[scene["location_id"]],
                             staged=beat["action"], actions=actions))
    return rows


def check_full_extract(story, duration):
    """Only for a verified, continuous, unretimed source starting at zero."""
    if "novel_source" in story:
        raise ValueError("full video extraction cannot use novel references")
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("expected positive source duration")
    cursor = 0
    for scene in story["scenes"]:
        for beat in scene["beats"]:
            span = beat.get("source")
            if not span or not span["evidence"].strip():
                raise ValueError(f"{beat['id']}: source evidence required")
            start, end = span["start_seconds"], span["end_seconds"]
            if not math.isclose(start, cursor, abs_tol=1e-9):
                raise ValueError(f"{beat['id']}: source gap or overlap")
            if not math.isclose(end - start, beat["duration_seconds"], abs_tol=1e-9):
                raise ValueError(f"{beat['id']}: duration differs from source")
            cursor = end
    if not math.isclose(cursor, duration, abs_tol=1e-9):
        raise ValueError("incomplete or excessive source coverage")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("story", type=Path)
    parser.add_argument("--draft", type=Path, help="Compare with a previously checked story draft")
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument("--timeline", type=Path, help="Check concurrent action groups and locations")
    parser.add_argument("--derive", type=Path, help="Write a new timed story from --timeline")
    timing.add_argument("--actions", type=Path, help="Per-beat named actions timed outside dialogue")
    parser.add_argument("--readings", type=Path, help="Per-line phrase and pause timings")
    parser.add_argument("--source", type=Path, help="Compare with one heading-free novel excerpt")
    timing.add_argument("--extract-duration", type=float, metavar="SECONDS",
                        help="Check unretimed full video coverage against measured length")
    args = parser.parse_args()
    if args.extract_duration is not None and (args.source or args.draft):
        parser.error("full extraction cannot use novel text or draft comparison")
    if args.readings and not args.timeline:
        parser.error("--readings requires --timeline")
    if args.derive and not args.timeline:
        parser.error("--derive requires --timeline")
    try:
        draft = json.loads(args.draft.read_text()) if args.draft else None
        actions = json.loads(args.actions.read_text()) if args.actions else None
        if args.actions and actions is None:
            raise ValueError("expected action plan object")
        story = json.loads(args.story.read_text())
        timeline = json.loads(args.timeline.read_text()) if args.timeline else None
        if args.timeline and not isinstance(timeline, dict):
            raise ValueError("expected timeline object")
        readings = json.loads(args.readings.read_text()) if args.readings else None
        if args.readings and not isinstance(readings, dict):
            raise ValueError("expected readings object")
        if args.derive or args.readings:
            timed = derive_timing(story, timeline, readings)
            if args.derive:
                story = timed
        project = json.loads(args.project.read_text())
        report = review(project, story, draft, actions=actions,
                        timeline=None if args.derive or args.readings else timeline)
        if args.extract_duration is not None:
            check_full_extract(story, args.extract_duration)
        if args.source:
            report["source_review"] = source_review(project, story, args.source.read_text(), timeline)
        if args.derive:
            with args.derive.open("x", encoding="utf-8") as output:
                output.write(json.dumps(story, ensure_ascii=False, indent=2) + "\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Invalid story input: {error}\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
