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


def rehearse(board, plan, rows):
    """Resolve local action intervals and check dialogue triggers in edit time."""
    sync = plan.get("sync")
    if not isinstance(sync, dict) or sync.keys() != plan["lines"].keys():
        raise ValueError("sync must cover all speaking beats")
    intervals = {}
    refs = {}
    for shot, row in zip(board["shots"], rows):
        key = shot["id"]
        moves = plan["shots"][key].get("moves")
        if not isinstance(moves, list) or not moves:
            raise ValueError(f"{key}: supply ordered moves")
        cursor = Decimal(0)
        origin = seconds(row["start_seconds"])
        row["moves"] = []
        fragments = []
        for i, move in enumerate(moves):
            if not isinstance(move, list) or len(move) != 2 or not text(move[1]):
                raise ValueError(f"{key}: expected [local end, action fragment]")
            end = seconds(move[0])
            if end <= cursor:
                raise ValueError(f"{key}: move {i} needs positive time")
            fragments.append(move[1])
            intervals[key, i] = origin + cursor, origin + end
            row["moves"].append(dict(start_seconds=float(origin + cursor),
                                     end_seconds=float(origin + end), action=move[1]))
            cursor = end
        if cursor != seconds(shot["duration_seconds"]) or "".join(fragments) != shot["action"]:
            raise ValueError(f"{key}: moves must exactly cover shot duration and action text")
        for ref in row["dialogue_refs"]:
            refs.setdefault((ref["beat_id"], ref["line_index"]), []).append(ref)

    for bid, cues in sync.items():
        if not isinstance(cues, list) or len(cues) != len(plan["lines"][bid]):
            raise ValueError(f"{bid}: supply one sync cue per line")
        for i, cue in enumerate(cues):
            if (not isinstance(cue, list) or len(cue) != 4 or not text(cue[0])
                    or type(cue[1]) is not int or not text(cue[3])
                    or (cue[0], cue[1]) not in intervals or cue[2] not in ("during", "after", "lead")):
                raise ValueError(f"{bid} line {i}: invalid sync cue {cue}")
            key, index, relation, reason = cue
            a, b = intervals[key, index]
            copies = refs[bid, i]
            onset = seconds(copies[0]["start_seconds"])
            if not {"during": a <= onset < b, "after": b <= onset, "lead": onset < a}[relation]:
                raise ValueError(f"{bid} line {i}: onset {onset} must be {relation} "
                                 f"{key} move {index} [{a}, {b})")
            for ref in copies:
                ref["sync"] = dict(shot_id=key, move=index, relation=relation, reason=reason)


def check_endpoints(item, op, before, after):
    kinds = {"take": "#@", "release": "@#", "pass": "@@", "shift": "##"}
    if (before == after or not before[1:].strip() or not after[1:].strip()
            or kinds.get(op) != before[0] + after[0]):
        raise ValueError(f"invalid {op} for {item}: {before} -> {after}")


def action_spans(rows, quote):
    """Find verbatim evidence within a shot, preserving its first and final moves."""
    for row in rows:
        moves = row["moves"]
        actions = "".join(m["action"] for m in moves)
        offset = actions.find(quote)
        while offset >= 0:
            cursor = 0
            for move in moves:
                end = cursor + len(move["action"])
                if cursor <= offset < end:
                    first = move
                if offset + len(quote) <= end:
                    yield first, move
                    break
                cursor = end
            offset = actions.find(quote, offset + 1)


def custody_chain(rows, transfers):
    """Check physical control separately from appearance or damage."""
    if not isinstance(transfers, list):
        raise ValueError("custody must be a list")
    moves = {(r["shot_id"], i): m for r in rows for i, m in enumerate(r["moves"])}
    last = {}
    for event in transfers:
        if (not isinstance(event, list) or len(event) != 7 or type(event[2]) is not int
                or not all(text(x) for x in event[:2] + event[3:])):
            raise ValueError(f"invalid custody step {event}")
        item, key, index, op, before, after, quote = event
        move = moves.get((key, index))
        spans = [first for first, last_move in action_spans(rows, quote) if last_move is move]
        if not spans:
            raise ValueError(f"{key}: missing custody evidence for {item}: {quote}")
        check_endpoints(item, op, before, after)
        if item in last:
            previous, end = last[item]
            if previous != before or spans[0]["start_seconds"] < end:
                raise ValueError(f"{key}: {item} last at {previous} until {end}, "
                                 f"cannot {op} from {before} at {move['start_seconds']}")
        last[item] = after, move["end_seconds"]
        move.setdefault("custody", []).append(dict(item=item, operation=op, source=before,
                                                   destination=after, evidence=quote))


def preflight(reading, original, lines):
    """Check the editor's first reading without opening the timing plan."""
    legacy = {"ends", "transfers", "trim"}
    pace = legacy | {"responses", "splits"}
    performance = pace | {"minimums", "motives"}
    if not isinstance(reading, dict) or set(reading) not in (legacy, pace, performance):
        raise ValueError("reading requires ends, transfers and trim")
    if "responses" in reading:
        if not isinstance(reading["responses"], list) or not isinstance(reading["splits"], list):
            raise ValueError("responses and splits must be lists")
        for cue in reading["responses"]:
            if (not isinstance(cue, list) or len(cue) != 4 or not text(cue[0])
                    or type(cue[1]) is not int or not 0 <= cue[1] < len(lines.get(cue[0], []))
                    or not text(cue[2])):
                raise ValueError(f"invalid response: {cue}")
            window = cue[3]
            if "minimums" in reading:
                if (not isinstance(window, list) or len(window) != 3 or not text(window[2])
                        or seconds(window[0]) > seconds(window[1])):
                    raise ValueError(f"invalid response window: {window}")
            elif window is not None and not text(window):
                raise ValueError(f"invalid response delay: {window}")
        for pair in reading["splits"]:
            if (not isinstance(pair, list) or len(pair) != 2
                    or not all(map(text, pair)) or pair[0] == pair[1]):
                raise ValueError(f"invalid split: {pair}")
    ends, transfers, trims = (reading[k] for k in ("ends", "transfers", "trim"))
    if not isinstance(ends, dict) or ends.keys() != lines.keys():
        raise ValueError("ends must cover every speaking beat")
    for bid, conditions in ends.items():
        if not isinstance(conditions, list) or len(conditions) != len(lines[bid]):
            raise ValueError(f"{bid}: one completion decision per line")
        if any(q is not None and not text(q) for q in conditions):
            raise ValueError(f"{bid}: expected an action quote or null")
    if not isinstance(transfers, list):
        raise ValueError("transfers must be a list")
    if "minimums" in reading:
        minimums, motives = reading["minimums"], reading["motives"]
        if not isinstance(minimums, list):
            raise ValueError("minimums must be a list")
        for test in minimums:
            if (not isinstance(test, list) or len(test) != 3 or not text(test[0])
                    or not text(test[2]) or seconds(test[1]) <= 0):
                raise ValueError(f"invalid action minimum: {test}")
        if (not isinstance(motives, list) or len(motives) != len(transfers)
                or any(not isinstance(m, list) or len(m) != 2 or not all(map(text, m)) for m in motives)):
            raise ValueError("motives must give visible evidence and reason for each transfer")
    last = {}
    for entry in transfers:
        if not isinstance(entry, list) or len(entry) != 5 or not all(map(text, entry)):
            raise ValueError(f"invalid transfer requirement: {entry}")
        item, op, source, destination, quote = entry
        check_endpoints(item, op, source, destination)
        if item in last and last[item] != source:
            raise ValueError(f"{item} last at {last[item]}, cannot {op} from {source}")
        last[item] = destination
    draft = {x["id"]: x for x in original["shots"]}
    if not isinstance(trims, dict) or trims.keys() != {x["scene_id"] for x in draft.values()}:
        raise ValueError("trim needs a shorter alternative per scene")
    for scene, test in trims.items():
        if (not isinstance(test, list) or len(test) != 3 or not text(test[0])
                or not text(test[2]) or draft.get(test[0], {}).get("scene_id") != scene
                or not 0 < seconds(test[1]) < seconds(draft[test[0]]["duration_seconds"])):
            raise ValueError(f"{scene}: compare a shorter positive draft shot with a reason")


def action_quote(quote, draft):
    # A proposed missing action may be introduced by an editorial label.
    # Never shorten an actual draft quote or accept just part of the proposal.
    label, sep, action = quote.replace("：", ":", 1).partition(":")
    action = action.strip()
    if (sep and action and label.strip().casefold() in {"补充", "需补", "add action"}
            and not any(action in shot["action"] for shot in draft["shots"])):
        return action
    return quote


def check_pace(reading, timeline, original):
    """Resolve independent visual anchors across cuts, including dialogue bridges."""
    rows = timeline["shots"]
    moves = [(i, move) for i, row in enumerate(rows) for move in row["moves"]]
    lines = {(r["beat_id"], r["line_index"]): r for row in rows for r in row["dialogue_refs"]}

    def locate(quote):
        matches = [(i, m) for i, m in moves if quote in m["action"]]
        if len(matches) != 1 or matches[0][1]["action"].count(quote) != 1:
            raise ValueError(f"need a unique move quote: {quote}")
        return matches[0]

    if "minimums" in reading:
        checks = []
        previous = Decimal(0)
        for quote, minimum, reason in reading["minimums"]:
            quote = action_quote(quote, original)
            shot, move = locate(quote)
            start, end = seconds(move["start_seconds"]), seconds(move["end_seconds"])
            if start < previous:
                raise ValueError(f"separate successive actions in order: {quote}")
            if end - start < seconds(minimum):
                raise ValueError(f"{quote}: {end - start}s below rehearsed minimum {minimum}s")
            checks.append(dict(shot_id=rows[shot]["shot_id"], action=quote,
                               actual=float(end - start), minimum=minimum, reason=reason))
            previous = end
        timeline["performance"] = checks

    for first, second in reading["splits"]:
        if locate(action_quote(first, original))[0] >= locate(action_quote(second, original))[0]:
            raise ValueError(f"split competing images in order: {first} / {second}")
    results = []
    for bid, idx, quote, delay in reading["responses"]:
        line = lines[bid, idx]
        quote = action_quote(quote, original)
        start, end = map(seconds, (line["start_seconds"], line["end_seconds"]))
        shot, move = locate(quote)
        onset = seconds(move["start_seconds"])
        if "minimums" in reading:
            earliest, latest, reason = delay
            if not seconds(earliest) <= onset - start <= seconds(latest):
                raise ValueError(f"{bid} line {idx}: response offset {onset - start} outside window {delay}")
            delay = reason if onset > end else None
        elif onset < start or (onset > end and delay is None):
            raise ValueError(f"{bid} line {idx}: response at {onset} outside cue [{start}, {end}]")
        elif delay is not None:
            _, obstacle = locate(delay)
            if not (end < seconds(obstacle["end_seconds"]) == onset
                    and seconds(obstacle["start_seconds"]) <= end):
                raise ValueError(f"{bid} line {idx}: delay must visibly cover cue end before response")
        results.append(dict(beat_id=bid, line_index=idx, shot_id=rows[shot]["shot_id"],
                            action=quote, gap_seconds=float(onset - end), delay=delay))
    timeline["responses"] = results


def check_reading(reading, original, plan, timeline):
    """Enforce editorial prerequisites chosen before seeing the timing plan."""
    preflight(reading, original, plan["lines"])
    if "custody" not in plan or "sync" not in plan:
        raise ValueError("reading requires custody and sync")
    moves = {(r["shot_id"], i): m for r in timeline["shots"] for i, m in enumerate(r["moves"])}
    for bid, conditions in reading["ends"].items():
        for i, quote in enumerate(conditions):
            if quote is None:
                continue
            key, idx, relation, _ = plan["sync"][bid][i]
            if not text(quote) or relation != "after" or action_quote(quote, original) not in moves[key, idx]["action"]:
                raise ValueError(f"{bid} line {i}: must start after completed move containing {quote!r}")
    # Independently inferred sources protect the first transfer as well as
    # later ones. Keep distinct instances even when two copies look alike.
    remaining = list(plan["custody"])
    for i, (item, op, source, destination, quote) in enumerate(reading["transfers"]):
        found = next((x for x in remaining if x[0] == item), None)
        if (not found or found[3:6] != [op, source, destination]
                or action_quote(quote, original) not in found[6]):
            raise ValueError(f"missing {op} for {item} from {source} to {destination}: {quote}")
        if "motives" in reading:
            cause = action_quote(reading["motives"][i][0], original)
            evidence = list(action_spans(timeline["shots"], cause))
            transfer = moves[found[1], found[2]]
            if len(evidence) != 1 or evidence[0][1]["start_seconds"] > transfer["start_seconds"]:
                raise ValueError(f"{item}: need unique visible motive by transfer time: {cause}")
        remaining.remove(found)
    if remaining:
        raise ValueError(f"unreviewed custody steps: {remaining}")
    if "responses" in reading:
        check_pace(reading, timeline, original)


def review(project, story, board, plan, *, working=False):
    schema = json.loads(SCHEMA.read_text())
    # Check the reading copy's shape without needing or exposing source estimates.
    shape = story
    if working:
        shape = copy.deepcopy(story)
        shape.setdefault("target_duration_seconds", 1)
        for scene in shape.get("scenes", []):
            for beat in scene.get("beats", []):
                beat.setdefault("duration_seconds", 1)
    for section, obj in (("project", project), ("story", shape), ("storyboard", board)):
        validate_shape(obj, schema["$defs"][section], schema)
    if not working:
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
    if working and "target_duration_seconds" in story and seconds(story["target_duration_seconds"]) != clock:
        raise ValueError("locked total changed")
    timed["target_duration_seconds"] = float(clock)
    cursor = Decimal(0)
    changes = []
    for bid, beat in beats.items():
        duration = budgets[bid]
        if working and "duration_seconds" in beat and seconds(beat["duration_seconds"]) != duration:
            raise ValueError(f"{bid}: locked beat changed")
        changes.append(dict(beat_id=bid, original=beat.get("duration_seconds"), proposed=float(duration)))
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
    if working:
        validate_story_links(project, timed)
    validate_board_links(project, timed, board)
    if working or "sync" in plan or "custody" in plan or any("moves" in entry for entry in plan["shots"].values()):
        rehearse(board, plan, rows)
        if "custody" in plan:
            custody_chain(rows, plan["custody"])
    return timed, dict(duration_seconds=float(clock), beats=changes, shots=rows)


def check_readback(story, board, plan, timeline, audit):
    """Compare a separate reading of performance cues to the computed edit."""
    if not isinstance(audit, dict) or audit.keys() != plan["shots"].keys():
        raise ValueError("audit must cover exactly the planned shots")
    beats = {b["id"]: b for sc in story["scenes"] for b in sc["beats"]}
    errors = []
    for shot, row in zip(board["shots"], timeline["shots"]):
        key = shot["id"]
        reading = audit[key]
        if not isinstance(reading, dict) or set(reading) - {"retained"} != {"events", "voices", "issues"}:
            raise ValueError(f"{key}: expected audit events, voices and issues")
        events, voices, issues = (reading[k] for k in ("events", "voices", "issues"))
        if not isinstance(issues, list) or not all(map(text, issues)):
            raise ValueError(f"{key}: invalid audit issues")
        errors.extend(f"{key}: {issue}" for issue in issues)
        sources = [shot["action"], shot["start_state"], shot["end_state"]]
        sources.extend(frame["description"] for frame in shot["keyframes"])

        def cited(quote):
            return text(quote) and any(quote in source for source in sources)

        states = plan["shots"][key].get("states", {})
        if not events and not voices:
            errors.append(f"{key}: silent shot needs subject or focus evidence")
        if not isinstance(events, dict) or events.keys() != states.keys():
            errors.append(f"{key}: audit events must match tracked states {list(states)}")
        else:
            action_seen = False
            for item, (current, target) in states.items():
                steps = events[item]
                if not isinstance(steps, list) or not steps:
                    raise ValueError(f"{key}: missing evidence for {item}")
                for step in steps:
                    if not isinstance(step, list) or len(step) not in (3, 4) or not all(map(text, step)):
                        raise ValueError(f"{key}: invalid step for {item}")
                    before, quote, after = step[:3]
                    if before == after and (len(step) == 3 or step[3] in (before, quote)):
                        errors.append(f"{key}: {item}: can '{quote}' begin with '{before}' "
                                      "already true? Reconstruct acquisition, release or movement "
                                      "before explaining a genuine hold.")
                    action_seen |= quote in shot["action"]
                    if not cited(quote):
                        errors.append(f"{key}: missing shot evidence for {item}: {quote}")
                    if before != current:
                        errors.append(f"{key}: {item} at {quote} requires {before}, found {current}")
                    current = after
                if current != target:
                    errors.append(f"{key}: {item} ends at {current}, planned {target}")

            if states and not action_seen:
                errors.append(f"{key}: reconstruct prerequisites from shot action: {shot['action']}")

        expected = []
        for ref in row["dialogue_refs"]:
            bid, index = ref["beat_id"], ref["line_index"]
            phase = "carry" if ref["start_seconds"] < row["start_seconds"] else "start"
            expected.append([bid, index, beats[bid]["dialogue"][index]["speaker_id"], phase])
        if not isinstance(voices, list):
            raise ValueError(f"{key}: invalid voices")
        for cue in voices:
            if (not isinstance(cue, list) or len(cue) != 5 or type(cue[1]) is not int
                    or not cited(cue[4])):
                raise ValueError(f"{key}: invalid voice cue or missing shot evidence: {cue}")
        actual = [cue[:4] for cue in voices]
        if actual != expected:
            errors.append(f"{key}: performed {actual}, scheduled {expected}")
    if errors:
        raise ValueError("\n".join(errors))


def check_repairs(old_board, old_plan, board, plan, audit):
    """Surface stale boundary prose when an edit changes a tracked fact."""
    previous = {shot["id"]: shot for shot in old_board["shots"]}
    errors = []
    for shot in board["shots"]:
        key = shot["id"]
        if key not in previous:
            continue
        old = previous[key]
        before = old_plan["shots"][key].get("states", {})
        after = plan["shots"][key].get("states", {})
        for i, side in enumerate(("start", "end")):
            changed = {k: [before[k][i], after[k][i]] for k in before.keys() & after.keys()
                       if before[k][i] != after[k][i]}
            if not changed:
                continue
            state = side + "_state"
            old_frame, frame = (next(f["description"] for f in s["keyframes"]
                                     if f["moment"] == side) for s in (old, shot))
            for field, prior, current in ((state, old[state], shot[state]),
                                          (side + "_frame", old_frame, frame)):
                if prior == current:
                    kept = audit[key].get("retained", {})
                    if not isinstance(kept, dict) or not text(kept.get(field)):
                        errors.append(f"{key}: {changed}, recheck unchanged {field}: {current}")
    if errors:
        raise ValueError("\n".join(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "story", "storyboard", "plan", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--audit", type=Path, help="Independent action and speech readback")
    parser.add_argument("--before", type=Path, nargs=2, metavar=("BOARD", "PLAN"),
                        help="Compare repaired boundaries with the original draft")
    parser.add_argument("--working", action="store_true",
                        help="Use a stripped reading copy. Retained seconds are locked. Require moves and sync.")
    parser.add_argument("--reading", type=Path, help="Frozen blind review prerequisites")
    args = parser.parse_args()
    if args.reading and not args.before:
        parser.error("--reading requires --before and --audit")
    if args.before and not args.audit:
        parser.error("--before requires --audit")
    try:
        project, story, board, plan = [json.loads(p.read_text()) for p in
                                       (args.project, args.story, args.storyboard, args.plan)]
        timed, timeline = review(project, story, board, plan, working=args.working)
        if args.audit:
            audit = json.loads(args.audit.read_text())
            check_readback(story, board, plan, timeline, audit)
            if args.before:
                old_board, old_plan = [json.loads(p.read_text()) for p in args.before]
                _, draft = review(project, story, old_board, old_plan, working=args.working)
                check_repairs(old_board, old_plan, board, plan, audit)
                if args.reading:
                    check_reading(json.loads(args.reading.read_text()), old_board, plan, timeline)
                    if "responses" in timeline:
                        for before, after in zip(draft["beats"], timeline["beats"]):
                            after["draft"] = before["proposed"]
        preview = render(timed, board, timeline)
        if not args.audit:
            preview = preview.replace("<main>", "<main><strong>草稿 · 未复审动作和对白</strong> ", 1)
        args.out.mkdir(parents=True, exist_ok=False)
        for name, data in (("story-timed", timed), ("editorial-timeline", timeline)):
            (args.out / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        (args.out / "storyboard.html").write_text(preview)
        status = "readback_checked" if args.audit else "draft"
        if args.reading:
            status = "reading_checked"
        (args.out / "review-status.json").write_text(json.dumps({"status": status}) + "\n")
        print(f"{status}: {len(timeline['shots'])} shots, {timeline['duration_seconds']} seconds")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Storyboard review failed: {error}\n")


if __name__ == "__main__":
    main()
