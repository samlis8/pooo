"""Offline checks for a director's cut. No generation section or provider needed."""
import argparse
import json
import re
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


def check_windows(board, timeline, reading, windows):
    """Validate an editor's blind interpretations against frame and move evidence."""
    if not timeline or not isinstance(windows, dict) or set(windows) != set(reading):
        raise ValueError("windows need a timeline and every shot")
    last = {}
    acquired = set()
    coverage = {}
    for shot, row in zip(board["shots"], timeline["shots"]):
        key = shot["id"]
        moves = row.get("moves", [])
        window = windows[key]
        if not moves and window is None:
            last.clear()
            acquired.clear()
            continue
        if not isinstance(window, dict):
            raise ValueError(f"{key}: missing window")

        def index(i):
            return type(i) is int and 0 <= i < len(moves)

        first = next((f["description"] for f in shot["keyframes"] if f["moment"] == "start"), "")
        i, state, quote = window["entry"]
        if (not index(i) or state not in ("before", "continue", "reset", "conflict")
                or not text(quote) or quote != first):
            raise ValueError(f"{key}: invalid first-frame evidence")
        if window.get("move") != moves[i]["action"]:
            raise ValueError(f"{key}: compare the full incoming move against the full first frame")
        conflict = state == "conflict"
        transfers = {}
        broken = set()
        for j, move in enumerate(moves):
            for event in move.get("custody", []):
                item = event["item"]
                if item in transfers and transfers[item][1] != event["source"]:
                    broken.add(item)
                origin = transfers[item][0] if item in transfers else event["source"]
                transfers[item] = (origin, event["destination"], j)
        seen = set()
        for item, prior, start, end, proof in window["control"]:
            if not all(map(text, (item, start, end))) or item in seen:
                raise ValueError(f"{key}: invalid control row")
            seen.add(item)
            if item in last and prior != last[item]:
                raise ValueError(f"{key}: {item} previous exit is {last[item]}")
            if proof == "conflict":
                conflict = True
            else:
                jump = proof == "jump" or (isinstance(proof, list) and len(proof) == 2 and proof[0] == "jump")
                if prior is not None and prior != start and not jump:
                    raise ValueError(f"{key}: {item} changes at cut")
                if jump and isinstance(proof, list):
                    proof = proof[1]
                if item in transfers:
                    if item in broken or not index(proof) or transfers[item] != (start, end, proof):
                        raise ValueError(f"{key}: {item} expected control {transfers[item]}")
                elif isinstance(proof, list) and len(proof) == 2:
                    j, evidence = proof
                    if not index(j) or not text(evidence) or evidence not in moves[j]["action"]:
                        raise ValueError(f"{key}: {item} missing transfer quote")
                elif proof not in ("same", "jump") or start != end:
                    raise ValueError(f"{key}: {item} no transfer evidence")
            last[item] = end
        if set(transfers) - seen:
            raise ValueError(f"{key}: untracked transfers {sorted(set(transfers) - seen)}")
        omitted = (acquired | (last.keys() & set(shot.get("prop_ids", [])))) - seen
        if omitted:
            raise ValueError(f"{key}: missing continuing control {sorted(omitted)}")
        acquired = {item for item, (_, place, _) in transfers.items() if place.startswith("@")}
        if conflict and "storyboard" not in reading[key][2]:
            raise ValueError(f"{key}: source conflict needs storyboard owner")
        results = window["results"]
        if not isinstance(results, list) or not all(map(index, results)):
            raise ValueError(f"{key}: invalid result move")
        coverage[key] = [moves[j]["end_seconds"] for j in results]
    return coverage


def inspect_pair(pair, timeline, coverage=None):
    """Compare shared camera instructions and distinguish line starts from carries."""
    issues, bridges = {}, []
    rows = {r["shot_id"]: r for r in timeline["shots"]} if timeline else {}
    for shot in pair[0]["shots"]:
        key = shot["shot_id"]
        note = pair[1]["shots"][key]
        camera, _, production = note["capture"].partition(" | ")
        if camera != shot["camera_movement"] or not production.strip():
            issues.setdefault(key, {})["handoff.capture"] = "copy camera_movement then ' | ' and production note"
        if key not in rows:
            continue
        row = rows[key]
        if coverage:
            times = {Decimal(x) for x in re.findall(r"(\d+(?:\.\d+)?)\s*(?:秒|s\b)", shot["camera_movement"])}
            uncovered = [t for t in coverage.get(key, []) if Decimal(str(t)) not in times]
            if uncovered:
                issues.setdefault(key, {})["camera_movement"] = f"cover result through: {uncovered}"
        anchors = {Decimal(x) for x in re.findall(r"\d+(?:\.\d+)?", shot["performance"])}
        missing = []
        for ref in row["dialogue_refs"]:
            onset = ref["start_seconds"]
            if onset < row["start_seconds"]:
                stop = min(row["end_seconds"], ref["end_seconds"])
                length = Decimal(str(stop)) - Decimal(str(row["start_seconds"]))
                bridges.append(dict(shot_id=key, beat_id=ref["beat_id"], line_index=ref["line_index"],
                                    carry_seconds=float(length)))
            elif Decimal(str(onset)) not in anchors:
                missing.append(onset)
        if missing:
            issues.setdefault(key, {})["performance"] = f"missing absolute spoken onset(s): {missing}"
    return issues, bridges


def check_findings(before, reading, findings, issues, final=None):
    """Bind pre-edit diagnoses to exact fields, independently of the audit verdict."""
    if not isinstance(findings, dict) or set(findings) != set(reading):
        raise ValueError("findings must cover every shot")

    def field(pair, i, path):
        key = pair[0]["shots"][i]["shot_id"]
        value = dict(pair[0]["shots"][i], handoff=pair[1]["shots"][key])
        for name in path.split("."):
            value = value.get(name) if isinstance(value, dict) else None
        if not text(value) or path == "shot_id":
            raise ValueError(f"{key}: invalid repair field {path}")
        return value

    for i, shot in enumerate(before[0]["shots"]):
        key = shot["shot_id"]
        test, repairs, owners = findings[key]
        if not text(test) or not isinstance(repairs, list) or not isinstance(owners, list):
            raise ValueError(f"{key}: expected test, repairs and owners")
        if not set(reading[key][2]) <= set(owners) <= OWNERS:
            raise ValueError(f"{key}: invalid or missing frozen owner")
        targets = set()
        for path, excerpt, defect in repairs:
            if not text(path) or not text(excerpt) or not text(defect) or excerpt not in field(before, i, path):
                raise ValueError(f"{key}: cite the exact draft defect in {path}")
            targets.add(path)
            if final and excerpt.strip() in field(final, i, path):
                raise ValueError(f"{key}: unresolved wording in {path}: {excerpt}")
        missing = set(issues.get(key, {})) - targets
        if missing:
            raise ValueError(f"{key}: undiagnosed fields {sorted(missing)}")
        if final and set(owners) != {owner for owner, _ in final[1]["shots"][key]["blocks"]}:
            raise ValueError(f"{key}: final block owners differ from diagnosis")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("pair", type=Path, nargs="?")
    for name in ("before", "reading", "audit", "findings", "windows"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    if args.windows and not (args.blind or args.findings):
        parser.error("--windows needs --blind or --findings")
    flags = args.before, args.reading, args.audit
    if args.blind:
        if not args.reading or args.pair or args.before or args.audit or args.findings or args.diagnose:
            parser.error("--blind needs input and --reading only")
    elif args.diagnose:
        if not (args.pair and args.reading and args.findings) or args.before or args.audit:
            parser.error("--diagnose needs a draft, --reading and --findings only")
    elif not args.pair or ((any(flags) or args.findings) and not all(flags)):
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
    log = read(timeline) if timeline.exists() else None
    if timeline.exists():
        check_timeline(story, board, log)
    report = dict(status="blind" if args.blind else "draft", timeline_checked=timeline.exists(),
                  local_adapter=duration_risks(durations))
    coverage = None
    if args.reading:
        reading = read(args.reading)
        check_reading(board, reading)
        if args.windows:
            coverage = check_windows(board, log, reading, read(args.windows))
            report["coverage_through"] = coverage

    def load_pair(folder):
        pair = read(folder / "direction.json"), read(folder / "handoff.json")
        check_pair(story, board, *pair)
        return pair

    if args.pair:
        final = load_pair(args.pair)
        report["blocks"] = {k: v["blocks"] for k, v in final[1]["shots"].items() if v["blocks"]}
        issues, report["bridges"] = inspect_pair(final, log, coverage)
        report["pair_issues"] = issues
        if args.diagnose:
            check_findings(final, reading, read(args.findings), issues)
            report["status"] = "diagnosed"
        if args.before:
            before = load_pair(args.before)
            report["changes"] = check_revision(before, final, reading, read(args.audit))
            report["status"] = "review_checked"
            if args.findings:
                if issues:
                    raise ValueError(f"unresolved director/handoff checks: {issues}")
                check_findings(before, reading, read(args.findings), inspect_pair(before, log, coverage)[0], final)
                report["status"] = "repairs_checked"
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        raise SystemExit(f"Direction check failed: {error}")
