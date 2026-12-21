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


def shot_facts(story, board, timeline):
    """Project the locked sources into playback order without interpreting the prose."""
    beats = {b["id"]: b for scene in story["scenes"] for b in scene["beats"]}
    result = []
    last_control = {}
    for index, shot in enumerate(board["shots"]):
        row = timeline["shots"][index] if timeline else {}
        frames = {f["moment"]: f["description"] for f in shot["keyframes"]}
        moves = row.get("moves", [])
        cues = []
        for ref in row.get("dialogue_refs", []):
            line = beats[ref["beat_id"]]["dialogue"][ref["line_index"]]
            at = ref["start_seconds"]
            active = next((i for i, m in enumerate(moves)
                           if m["start_seconds"] <= at < m["end_seconds"]), None)
            cues.append(dict(speaker=line["speaker_id"], text=line["text"], start=at,
                             end=ref["end_seconds"], carry=at < row["start_seconds"], move=active))
        entry = last_control.copy()
        for move in moves:
            for event in move.get("custody", []):
                item = event["item"]
                if last_control.get(item, event["source"]) != event["source"]:
                    raise ValueError(f"{shot['id']}: {item} custody source differs from last transfer")
                last_control[item] = event["destination"]
        result.append(dict(shot_id=shot["id"], previous_exit=result[-1]["exit"] if result else None,
                           entry=[shot["start_state"], frames["start"]], action=shot["action"],
                           exit=[shot["end_state"], frames["end"]], registered=shot["prop_ids"],
                           last_control_before=entry, last_control_after=last_control.copy(),
                           moves=moves, cues=cues))
    return result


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


def check_continuity(windows, timeline, decisions):
    """Check the blind editor's chosen branch before the draft is visible."""
    if not isinstance(decisions, dict) or decisions.keys() != windows.keys():
        raise ValueError("continuity must cover every shot")
    phases = {"before": "new", "continue": "sustain", "reset": "replay", "conflict": "impossible"}
    previous = None
    for row in timeline["shots"]:
        key = row["shot_id"]
        window = windows[key]
        adjacent = {r["shot_id"]: len(r.get("moves", [])) for r in (previous, row) if r}
        previous = row
        if window is None and decisions[key] is None:
            continue
        phase, reason, plans = decisions[key]
        if not window or phase != phases[window["entry"][1]] or not text(reason):
            raise ValueError(f"{key}: entry disagrees with continuation test")
        disputed = {item: (prior, start, end) for item, prior, start, end, proof in window["control"]
                    if proof == "conflict"}
        if not isinstance(plans, dict) or plans.keys() != disputed.keys():
            raise ValueError(f"{key}: choose one plan for each disputed item {sorted(disputed)}")
        for item, plan in plans.items():
            mode, clause, correction, excluded, *insertion = plan
            if (mode not in ("keep", "transfer", "blocked") or not text(clause) or not text(correction)
                    or not isinstance(excluded, list) or not excluded or not all(map(text, excluded))
                    or any(s in clause for s in excluded)):
                raise ValueError(f"{key}: incomplete or contradictory decision for {item}")
            prior, start, end = disputed[item]
            if mode == "blocked":
                if len(insertion) != 1:
                    raise ValueError(f"{key}: {item} blocked transfer needs one proposed insertion")
                target, index = insertion[0]
                if target not in adjacent or type(index) is not int or not 0 <= index <= adjacent[target]:
                    raise ValueError(f"{key}: {item} invalid insertion boundary")
                continue
            if insertion:
                raise ValueError(f"{key}: {item} unexpected insertion")
            events = [e for m in row["moves"] for e in m.get("custody", []) if e["item"] == item]
            if prior is not None and prior != start:
                raise ValueError(f"{key}: {item} unearned transfer across cut")
            if mode == "keep" and (start != end or events):
                raise ValueError(f"{key}: {item} cannot keep through a change of control")
            if mode == "transfer":
                at = start
                for event in events:
                    if at != event["source"]:
                        raise ValueError(f"{key}: {item} broken transfer chain")
                    at = event["destination"]
                if not events or at != end:
                    raise ValueError(f"{key}: {item} transfer needs a matching move")


def executable_fields(shot, note):
    def strings(value, path):
        if isinstance(value, str):
            yield path, value
        elif isinstance(value, (dict, list)):
            children = value.items() if isinstance(value, dict) else enumerate(value)
            for k, child in children:
                if k not in ("shot_id", "prop_id", "holder_id"):
                    yield from strings(child, f"{path}.{k}" if path else str(k))

    fields = dict(strings(shot, ""))
    fields.update(("handoff." + k, note[k]) for k in NOTES)
    return fields


def decision_issues(shot, note, decision, final):
    """Require the chosen instruction in both files and detect stale alternative wording."""
    if not decision or not decision[2]:
        return {}
    fields = executable_fields(shot, note)
    issues = {}
    for item, (_, clause, correction, excluded, *_) in decision[2].items():
        for path in ("blocking.positions", "handoff.entry", "handoff.join", "handoff.exit"):
            if clause not in fields[path]:
                issues[path] = f"missing frozen decision for {item}: {clause}"
        for path, value in fields.items():
            for phrase in excluded:
                if phrase in value:
                    issues[path] = f"stale {item} instruction: {phrase}"
        if final and not any(owner == "storyboard" and correction in msg for owner, msg in note["blocks"]):
            raise ValueError(f"{shot['shot_id']}: missing source correction for {item}: {correction}")
    return issues


def cue_time(phrase):
    match = re.match(r"(\d+(?:\.\d+)?)\s*(?:秒|s)\s*(?=\S)", phrase)
    if not match:
        raise ValueError(f"expected timed action phrase: {phrase}")
    return float(match[1])


def check_playback(timeline, decisions, playback, windows):
    """Bind the editor's phrases to locked moves before evaluating either take."""
    if not isinstance(playback, dict) or playback.keys() != decisions.keys():
        raise ValueError("playback must cover every shot")
    for i, row in enumerate(timeline["shots"]):
        key = row["shot_id"]
        plan = playback[key]
        moves = row.get("moves", [])
        if not moves and plan is None:
            continue
        cut, reject, beats = plan["cut"], plan["reject"], plan["beats"]
        phase, _, disputed = decisions[key]
        if not isinstance(cut, str) or (not i and cut) or (i and (disputed or phase == "impossible") and not text(cut)):
            raise ValueError(f"{key}: invalid or missing incoming cut")
        if not isinstance(reject, list) or not all(map(text, reject)) or any(p in cut for p in reject):
            raise ValueError(f"{key}: conflicting cut instructions")
        spoken = {r["start_seconds"] for r in row["dialogue_refs"] if r["start_seconds"] >= row["start_seconds"]}
        covered = set()
        results = {}
        for index, kind, cue, result, excluded, *proof in beats:
            if type(index) is not int or not 0 <= index < len(moves) or kind not in ("hold", "change", "retouch"):
                raise ValueError(f"{key}: invalid move or action phase")
            move = moves[index]
            at = cue_time(cue)
            start, end = move["start_seconds"], move["end_seconds"]
            if not start <= at < end or (at != start and at not in spoken) or at in covered:
                raise ValueError(f"{key}: invalid or duplicate cue {at} for move {index}")
            covered.add(at)
            if kind == "hold":
                if result != "":
                    raise ValueError(f"{key}: hold cannot create a result")
            elif cue_time(result) != end:
                raise ValueError(f"{key}: move {index} result must land at {end}")
            if results.setdefault(index, (kind, result)) != (kind, result):
                raise ValueError(f"{key}: contradictory phases for move {index}")
            if kind == "retouch":
                if len(proof) != 1:
                    raise ValueError(f"{key}: retouch requires separation")
                earlier, quote = proof[0]
                if type(earlier) is not int or not 0 <= earlier < index or not text(quote) or quote not in moves[earlier]["action"]:
                    raise ValueError(f"{key}: invalid separation evidence")
            elif proof:
                raise ValueError(f"{key}: unexpected separation evidence")
            if (not isinstance(excluded, list) or not excluded or not all(map(text, excluded))
                    or any(p in cue or p in result for p in excluded)):
                raise ValueError(f"{key}: invalid rejected phrasing at {at}")
        if row["start_seconds"] not in covered:
            raise ValueError(f"{key}: missing opening action or contact at {row['start_seconds']}")
        entry = windows[key]["entry"][0]
        if phase == "impossible" and i:
            onset = moves[entry]["start_seconds"]
            if not any(b[0] == entry and cue_time(b[2]) == onset and b[2] in cut for b in beats):
                raise ValueError(f"{key}: cut must include the disputed move's exact conditional onset cue")
        if spoken - covered:
            raise ValueError(f"{key}: missing playback at spoken onset {sorted(spoken - covered)}")


def playback_issues(pair, timeline, playback):
    shots, notes = pair[0]["shots"], pair[1]["shots"]
    issues = {}
    fields = {s["shot_id"]: executable_fields(s, notes[s["shot_id"]]) for s in shots}

    def require(key, path, phrase):
        if phrase not in fields[key][path]:
            issues.setdefault(key, {})[path] = f"missing playback cue: {phrase}"

    def reject(key, phrases, paths=None):
        for path in paths or fields[key]:
            value = fields[key][path]
            for phrase in phrases:
                if phrase in value:
                    issues.setdefault(key, {})[path] = f"stale playback wording: {phrase}"

    for i, shot in enumerate(shots):
        key = shot["shot_id"]
        plan = playback[key]
        if not plan:
            continue
        if plan["cut"]:
            previous = shots[i-1]["shot_id"]
            for side, paths in ((previous, ("transition_out", "handoff.exit")), (key, ("handoff.join", "handoff.entry"))):
                for path in paths:
                    require(side, path, plan["cut"])
                # The outgoing action may legitimately describe the pre-cut state.
                reject(side, plan["reject"], paths[:1])
        ordered = set()
        for index, kind, cue, result, excluded, *_ in plan["beats"]:
            ordered.add(cue)
            if result:
                ordered.add(result)
            if index == 0 and kind == "hold" and cue_time(cue) == timeline["shots"][i]["start_seconds"]:
                require(key, "handoff.entry", cue)
            reject(key, excluded)
        positions = []
        for phrase in sorted(ordered):
            match = re.search(r"(?<![\d.])" + re.escape(phrase), shot["performance"])
            if not match:
                issues.setdefault(key, {})["performance"] = f"missing playback cue: {phrase}"
            else:
                positions.append((match.start(), cue_time(phrase)))
        times = [t for _, t in sorted(positions)]
        if times != sorted(times):
            issues.setdefault(key, {})["performance"] = "playback cues out of order"
    return issues


def inspect_pair(pair, timeline, coverage=None, decisions=None, final=False, playback=None, *, require_onsets=True):
    """Compare shared camera instructions and distinguish line starts from carries."""
    issues, bridges = {}, []
    rows = {r["shot_id"]: r for r in timeline["shots"]} if timeline else {}
    for shot in pair[0]["shots"]:
        key = shot["shot_id"]
        note = pair[1]["shots"][key]
        if decisions:
            stale = decision_issues(shot, note, decisions[key], final)
            if stale:
                issues[key] = stale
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
            elif require_onsets and Decimal(str(onset)) not in anchors:
                missing.append(onset)
        if missing:
            issues.setdefault(key, {})["performance"] = f"missing absolute spoken onset(s): {missing}"
    if playback:
        for key, extra in playback_issues(pair, timeline, playback).items():
            issues.setdefault(key, {}).update(extra)
    return issues, bridges


def check_findings(before, reading, findings, issues, final=None):
    """Bind pre-edit diagnoses to exact fields, independently of the audit verdict."""
    if not isinstance(findings, dict) or set(findings) != set(reading):
        raise ValueError("findings must cover every shot")

    def field(pair, i, path):
        key = pair[0]["shots"][i]["shot_id"]
        value = dict(pair[0]["shots"][i], handoff=pair[1]["shots"][key])
        for name in path.split("."):
            if isinstance(value, list) and name.isdecimal() and int(name) < len(value):
                value = value[int(name)]
            else:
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
    for name in ("before", "reading", "audit", "findings", "windows", "continuity", "playback"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--blind", action="store_true")
    parser.add_argument("--facts", action="store_true", help="Read-only facts and optional production pair checks")
    parser.add_argument("--diagnose", action="store_true")
    args = parser.parse_args()
    if args.playback and not args.continuity:
        parser.error("--playback needs --continuity")
    preview = args.continuity and not (args.before or args.findings or args.audit or args.diagnose)
    if args.continuity and not (args.windows and args.reading):
        parser.error("--continuity needs --windows and --reading")
    if args.windows and not (args.blind or args.findings or preview):
        parser.error("--windows needs --blind or --findings")
    flags = args.before, args.reading, args.audit
    if args.facts:
        if args.blind or args.diagnose or any(flags) or args.findings:
            parser.error("--facts accepts only input and an optional pair")
    elif args.blind:
        if not args.reading or args.pair or args.before or args.audit or args.findings or args.diagnose:
            parser.error("--blind needs input and --reading only")
    elif args.diagnose:
        if not (args.pair and args.reading and args.findings) or args.before or args.audit:
            parser.error("--diagnose needs a draft, --reading and --findings only")
    elif not args.pair or (not preview and (any(flags) or args.findings) and not all(flags)):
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
    decisions = None
    playback = None
    if args.reading:
        reading = read(args.reading)
        check_reading(board, reading)
        if args.windows:
            windows = read(args.windows)
            coverage = check_windows(board, log, reading, windows)
            report["coverage_through"] = coverage
            if args.continuity:
                decisions = read(args.continuity)
                check_continuity(windows, log, decisions)
                report["continuity_checked"] = True
                if args.playback:
                    playback = read(args.playback)
                    check_playback(log, decisions, playback, windows)
                    report["playback_checked"] = True

    def load_pair(folder):
        pair = read(folder / "direction.json"), read(folder / "handoff.json")
        check_pair(story, board, *pair)
        return pair

    if args.facts:
        report.update(status="facts", shots=shot_facts(story, board, log))
    if args.pair:
        final = load_pair(args.pair)
        report["blocks"] = {k: v["blocks"] for k, v in final[1]["shots"].items() if v["blocks"]}
        issues, report["bridges"] = inspect_pair(
            final, log, coverage, decisions, bool(args.before), playback, require_onsets=not args.facts)
        if args.facts:
            # Spoken onsets are supplied by the checked timeline, not by numbers in acting notes.
            if issues:
                raise ValueError(f"production pair mismatch: {issues}")
            report["status"] = "blocked" if report["blocks"] else "pair_checked"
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
                original_issues, _ = inspect_pair(before, log, coverage, decisions, playback=playback)
                check_findings(before, reading, read(args.findings), original_issues, final)
                report["status"] = "repairs_checked"
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        raise SystemExit(f"Direction check failed: {error}")
