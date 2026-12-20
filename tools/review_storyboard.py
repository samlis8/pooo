"""Validate a creative edit and derive a separate timing proposal and editorial timeline."""
import argparse
import copy
import json
import math
from decimal import Decimal
from pathlib import Path

if __package__:
    from .storyboard_preview import render
    from .validate import SCHEMA, validate_shape, validate_story_links, validate_board_links
else:
    from storyboard_preview import render
    from validate import SCHEMA, validate_shape, validate_story_links, validate_board_links


def seconds(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"invalid seconds: {value}")
    return Decimal(str(value))


def text(value):
    return isinstance(value, str) and bool(value.strip())


def continuity(shot, entry, last):
    key = shot["id"]
    if not isinstance(entry, dict) or not text(entry.get("cut")):
        raise ValueError(f"{key}: missing outgoing cut cue")
    states = entry.get("states", {})
    resets = entry.get("reset", {})
    if not isinstance(states, dict) or not isinstance(resets, dict) or not resets.keys() <= states.keys():
        raise ValueError(f"{key}: invalid states or reset")
    missing = set(shot["prop_ids"]) - states.keys()
    if missing:
        raise ValueError(f"{key}: missing prop states {sorted(missing)}")
    for item, pair in states.items():
        if not text(item) or not isinstance(pair, list) or len(pair) != 2 or not all(map(text, pair)):
            raise ValueError(f"{key}: expected [entry, exit] for {item}")
        if item in resets and not text(resets[item]):
            raise ValueError(f"{key}: missing reset reason for {item}")
        if item in last and last[item] != pair[0] and item not in resets:
            raise ValueError(f"{key}: unexplained transition for {item}: {last[item]} -> {pair[0]}")
        last[item] = pair[1]


def review(project, story, board, plan):
    schema = json.loads(SCHEMA.read_text())
    for section, obj in (("project", project), ("story", story), ("storyboard", board)):
        validate_shape(obj, schema["$defs"][section], schema)
    validate_story_links(project, story)
    if board.get("mode", "creative") != "creative":
        raise ValueError("do not retime an extracted board")
    if not isinstance(plan, dict) or not all(isinstance(plan.get(k), dict) for k in ("shots", "lines")):
        raise ValueError("expected shots and lines maps")
    if plan["shots"].keys() != {x["id"] for x in board["shots"]}:
        raise ValueError("plan must match shot IDs")
    timed = copy.deepcopy(story)
    beats = {b["id"]: b for sc in timed["scenes"] for b in sc["beats"]}
    if plan["lines"].keys() != {k for k, b in beats.items() if b["dialogue"]}:
        raise ValueError("lines must match speaking beats")
    budgets = dict.fromkeys(beats, Decimal(0))
    rows, last = [], {}
    clock = Decimal(0)
    for shot in board["shots"]:
        key, ids = shot["id"], shot["beat_ids"]
        entry = plan["shots"][key]
        continuity(shot, entry, last)
        parts = entry.get("parts", [shot["duration_seconds"]])
        if (not isinstance(parts, list) or len(parts) != len(ids) or len(set(ids)) != len(ids)
                or any(seconds(t) <= 0 for t in parts)
                or sum(map(seconds, parts)) != seconds(shot["duration_seconds"])):
            raise ValueError(f"{key}: positive parts must match beats and total shot duration")
        start = clock
        for bid, part in zip(ids, parts):
            if bid not in beats:
                raise ValueError(f"{key}: unknown beat {bid}")
            budgets[bid] += seconds(part)
            clock += seconds(part)
        rows.append(dict(shot_id=key, start_seconds=float(start), end_seconds=float(clock),
                         cut=entry["cut"], dialogue_refs=[]))
    timed["target_duration_seconds"] = float(clock)
    cursor = Decimal(0)
    changes = []
    for bid, beat in beats.items():
        duration = budgets[bid]
        changes.append(dict(beat_id=bid, original=beat["duration_seconds"], proposed=float(duration)))
        beat["duration_seconds"] = float(duration)
        offsets = plan["lines"].get(bid, [])
        if not isinstance(offsets, list) or len(offsets) != len(beat["dialogue"]):
            raise ValueError(f"{bid}: supply one onset per line")
        previous = cursor
        for i, (line, offset) in enumerate(zip(beat["dialogue"], offsets)):
            start = cursor + seconds(offset)
            end = start + seconds(line["duration_seconds"])
            if start < previous or end > cursor + duration:
                raise ValueError(f"{bid} line {i}: overlap or outside beat")
            previous = end
            for row in rows:
                if seconds(row["start_seconds"]) < end and start < seconds(row["end_seconds"]):
                    row["dialogue_refs"].append(dict(beat_id=bid, line_index=i,
                                                     start_seconds=float(start), end_seconds=float(end)))
        cursor += duration
    validate_shape(timed, schema["$defs"]["story"], schema)
    validate_board_links(project, timed, board)
    return timed, dict(duration_seconds=float(clock), beats=changes, shots=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "story", "storyboard", "plan", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    try:
        project, story, board, plan = [json.loads(p.read_text()) for p in
                                       (args.project, args.story, args.storyboard, args.plan)]
        timed, timeline = review(project, story, board, plan)
        preview = render(timed, board, timeline)
        args.out.mkdir(parents=True, exist_ok=False)
        for name, data in (("story-timed", timed), ("editorial-timeline", timeline)):
            (args.out / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        (args.out / "storyboard.html").write_text(preview)
        print(f"{len(timeline['shots'])} shots, {timeline['duration_seconds']} seconds")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Storyboard review failed: {error}\n")


if __name__ == "__main__":
    main()
