"""Offline checks for a director's cut. No generation section or provider needed."""
import argparse
import json
from decimal import Decimal
from pathlib import Path

if __package__:
    from .adapters import MIN_JOB_SECONDS, MAX_JOB_SECONDS
    from .validate import SCHEMA, validate_shape, validate_board_links, validate_direction_links
else:
    from adapters import MIN_JOB_SECONDS, MAX_JOB_SECONDS
    from validate import SCHEMA, validate_shape, validate_board_links, validate_direction_links


OWNERS = {"story", "storyboard", "assets", "direction", "generation"}
NOTES = {"entry", "exit", "join", "visible", "capture", "post", "refs"}


def text(value):
    return isinstance(value, str) and value.strip()


def read(path):
    return json.loads(path.read_text())


def duration_risks(durations):
    """Check exact coverage even if contiguous grouping were allowed. Never plan jobs."""
    reachable = {Decimal(0)}
    total = Decimal(0)
    single = []
    allowed = range(MIN_JOB_SECONDS, MAX_JOB_SECONDS + 1)
    for key, value in durations.items():
        total += Decimal(str(value))
        if value not in allowed:
            single.append(key)
        if any(total - n in reachable for n in allowed):
            reachable.add(total)
    return dict(single_incompatible=single, grouping_possible=total in reachable)


def check_timeline(story, board, log):
    rows = log["shots"]
    if [r["shot_id"] for r in rows] != [s["id"] for s in board["shots"]]:
        raise ValueError("timeline shot order mismatch")
    cursor = Decimal(0)
    lines = {}
    for shot, row in zip(board["shots"], rows):
        key = shot["id"]
        end = cursor + Decimal(str(shot["duration_seconds"]))
        if (Decimal(str(row["start_seconds"])), Decimal(str(row["end_seconds"]))) != (cursor, end):
            raise ValueError(f"{key}: stale cut interval")
        if "moves" in row:
            at = cursor
            for move in row["moves"]:
                stop = Decimal(str(move["end_seconds"]))
                if Decimal(str(move["start_seconds"])) != at or not at < stop <= end:
                    raise ValueError(f"{key}: broken move intervals")
                at = stop
            if at != end or "".join(m["action"] for m in row["moves"]) != shot["action"]:
                raise ValueError(f"{key}: stale performed action")
        cursor = end
        for ref in row["dialogue_refs"]:
            pair = ref["beat_id"], ref["line_index"]
            a, b = Decimal(str(ref["start_seconds"])), Decimal(str(ref["end_seconds"]))
            if not a < end or b <= Decimal(str(row["start_seconds"])) or lines.setdefault(pair, (a, b)) != (a, b):
                raise ValueError(f"{key}: misplaced or inconsistent dialogue")
    if cursor != Decimal(str(log["duration_seconds"])):
        raise ValueError("stale timeline total")
    cursor = Decimal(0)
    for scene in story["scenes"]:
        for beat in scene["beats"]:
            end = cursor + Decimal(str(beat["duration_seconds"]))
            for i, line in enumerate(beat["dialogue"]):
                pair = beat["id"], i
                a, b = lines.pop(pair, (None, None))
                if a is None or not cursor <= a < b <= end or b - a != Decimal(str(line["duration_seconds"])):
                    raise ValueError(f"{pair}: missing, overlapping or mistimed line")
                cursor = b
                for row in rows:
                    if Decimal(str(row["start_seconds"])) < b and a < Decimal(str(row["end_seconds"])):
                        if sum((r["beat_id"], r["line_index"]) == pair for r in row["dialogue_refs"]) != 1:
                            raise ValueError(f"{pair}: missing or duplicate carry")
            cursor = end
    if lines:
        raise ValueError("unknown dialogue reference")


def check_reading(board, reading):
    if set(reading) != {s["id"] for s in board["shots"]}:
        raise ValueError("blind reading must cover every shot")
    for shot in board["shots"]:
        key = shot["id"]
        if not isinstance(reading[key], list):
            raise ValueError(f"{key}: expected reading array")
        quote, test, owners = reading[key]
        source = [shot[k] for k in ("action", "purpose", "start_state", "end_state")]
        source.extend(f["description"] for f in shot["keyframes"])
        if (not text(quote) or not any(quote in s for s in source) or not text(test)
                or not isinstance(owners, list) or not set(owners) <= OWNERS):
            raise ValueError(f"{key}: invalid blind evidence or owner")


def check_pair(story, board, direction, handoff):
    schema = read(SCHEMA)
    validate_shape(direction, schema["$defs"]["direction"], schema)
    validate_direction_links(story, board["shots"], direction)
    if (set(handoff["scenes"]) != {s["scene_id"] for s in board["shots"]}
            or not all(map(text, handoff["scenes"].values()))
            or set(handoff["shots"]) != {s["id"] for s in board["shots"]}):
        raise ValueError("handoff scene or shot coverage mismatch")
    for key, note in handoff["shots"].items():
        if not all(text(note.get(k)) for k in NOTES) or not isinstance(note.get("blocks"), list):
            raise ValueError(f"{key}: incomplete handoff")
        for owner, issue in note["blocks"]:
            if owner not in OWNERS or not text(issue):
                raise ValueError(f"{key}: invalid blocker")


def check_revision(before, final, reading, audit):
    if set(audit) != set(reading):
        raise ValueError("audit must cover the blind reading")
    changes = {}
    for old, new in zip(before[0]["shots"], final[0]["shots"]):
        key = new["shot_id"]
        was, now = (p[1]["shots"][key] for p in (before, final))
        fields = [k for k in new if new[k] != old[k]]
        fields.extend("handoff." + k for k in sorted(NOTES | {"blocks"}) if was[k] != now[k])
        if not isinstance(audit[key], list):
            raise ValueError(f"{key}: expected audit array")
        verdict, evidence = audit[key]
        if verdict != ("revised" if fields else "kept") or not text(evidence):
            raise ValueError(f"{key}: audit disagrees with actual changes {fields}")
        if not set(reading[key][2]) <= {owner for owner, _ in now["blocks"]}:
            raise ValueError(f"{key}: frozen upstream block lost")
        if fields:
            changes[key] = fields
    if before[1]["scenes"] != final[1]["scenes"] and not changes:
        raise ValueError("scene revisions need an affected shot and audit")
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("pair", type=Path, nargs="?")
    for name in ("before", "reading", "audit"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--blind", action="store_true")
    args = parser.parse_args()
    flags = args.before, args.reading, args.audit
    if args.blind:
        if not args.reading or args.pair or args.before or args.audit:
            parser.error("--blind needs input and --reading only")
    elif not args.pair or (any(flags) and not all(flags)):
        parser.error("provide a pair, plus all three review options for final checks")
    schema = read(SCHEMA)
    inputs = []
    for name in ("project", "story", "storyboard"):
        data = read(args.input / (name + ".json"))
        validate_shape(data, schema["$defs"][name], schema)
        inputs.append(data)
    _, story, board = inputs
    _, durations, _, _ = validate_board_links(*inputs)
    timeline = args.input / "editorial-timeline.json"
    if timeline.exists():
        check_timeline(story, board, read(timeline))
    report = dict(status="blind" if args.blind else "draft", timeline_checked=timeline.exists(),
                  local_adapter=duration_risks(durations))
    if args.reading:
        reading = read(args.reading)
        check_reading(board, reading)

    def load_pair(folder):
        pair = read(folder / "direction.json"), read(folder / "handoff.json")
        check_pair(story, board, *pair)
        return pair

    if args.pair:
        final = load_pair(args.pair)
        report["blocks"] = {k: v["blocks"] for k, v in final[1]["shots"].items() if v["blocks"]}
        if args.before:
            report["changes"] = check_revision(load_pair(args.before), final, reading, read(args.audit))
            report["status"] = "review_checked"
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        raise SystemExit(f"Direction check failed: {error}")
