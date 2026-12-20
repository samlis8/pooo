"""Derive optional story durations from sequential groups of concurrent performances."""
import copy
import json
import math

if __package__:
    from .validate import SCHEMA, validate_shape
else:
    from validate import SCHEMA, validate_shape


def beat_duration(beat, location_id, phases):
    label = beat["id"]
    if not isinstance(phases, list) or not phases:
        raise ValueError(f"{label}: expected at least one phase")
    dialogue = beat["dialogue"]
    cursor = 0
    total = 0
    for index, phase in enumerate(phases):
        where = f"{label} phase {index}"
        if not isinstance(phase, dict) or set(phase) != {"location_id", "lines", "actions"}:
            raise ValueError(f"{where}: expected location_id, lines and actions")
        if phase["location_id"] != location_id:
            raise ValueError(f"{where}: location differs from {location_id}, split the scene")
        lines, actions = phase["lines"], phase["actions"]
        if not isinstance(lines, list) or not isinstance(actions, dict) or not (lines or actions):
            raise ValueError(f"{where}: expected dialogue indices or timed actions")
        speech = 0
        for line in lines:
            if type(line) is not int or line != cursor or cursor >= len(dialogue):
                raise ValueError(f"{where}: cover dialogue exactly once in order from index 0")
            speech += dialogue[cursor]["duration_seconds"]
            cursor += 1
        for name, seconds in actions.items():
            if (not isinstance(name, str) or not name.strip() or type(seconds) not in (int, float)
                    or not math.isfinite(seconds) or seconds <= 0):
                raise ValueError(f"{where}: expected named actions with positive seconds")
        total += max(speech, max(actions.values(), default=0))
    if cursor != len(dialogue):
        raise ValueError(f"{label}: missing dialogue in timeline")
    return round(total, 9)


def time_readings(story, readings):
    """Align spoken phrases verbatim and derive line budgets before phase timing."""
    beats = {b["id"]: b for scene in story["scenes"] for b in scene["beats"] if b["dialogue"]}
    if not isinstance(readings, dict) or readings.keys() != beats.keys():
        raise ValueError("readings must match speaking beat IDs")
    for key, beat in beats.items():
        rows = readings[key]
        if not isinstance(rows, list) or len(rows) != len(beat["dialogue"]):
            raise ValueError(f"{key}: expected one reading per line")
        for index, (line, phrases) in enumerate(zip(beat["dialogue"], rows)):
            label = f"{key} line {index}"
            if not isinstance(phrases, list) or not phrases:
                raise ValueError(f"{label}: missing phrases")
            text = ""
            seconds = 0
            for part in phrases:
                if (not isinstance(part, list) or len(part) != 3
                        or not isinstance(part[0], str) or not part[0].strip()
                        or any(type(t) not in (int, float) or not math.isfinite(t) for t in part[1:])
                        or part[1] <= 0 or part[2] < 0):
                    raise ValueError(f"{label}: expected [phrase, spoken seconds, pause seconds]")
                text += part[0]
                seconds += part[1] + part[2]
            if text != line["text"]:
                raise ValueError(f"{label}: phrases differ from dialogue")
            seconds = round(seconds, 9)
            if not math.isclose(line.setdefault("duration_seconds", seconds), seconds, abs_tol=1e-9):
                raise ValueError(f"{label}: reading requires {seconds}s")


def derive_timing(story, timeline, readings=None):
    """Fill only missing durations. Treat supplied timings as locked."""
    schema = json.loads(SCHEMA.read_text())
    defs = schema["$defs"]
    defs["beat"]["required"].remove("duration_seconds")
    defs["story"]["required"].remove("target_duration_seconds")
    result = copy.deepcopy(story)
    if readings is not None:
        defs["dialogue"]["required"].remove("duration_seconds")
        validate_shape(result, defs["story"], schema)
        time_readings(result, readings)
        defs["dialogue"]["required"].append("duration_seconds")
    validate_shape(result, defs["story"], schema)
    ids = [b["id"] for s in result["scenes"] for b in s["beats"]]
    if not isinstance(timeline, dict) or len(ids) != len(timeline) or set(ids) != set(timeline):
        raise ValueError("timeline must match unique beat IDs")
    total = 0
    for scene in result["scenes"]:
        for beat in scene["beats"]:
            seconds = beat_duration(beat, scene["location_id"], timeline[beat["id"]])
            if not math.isclose(beat.setdefault("duration_seconds", seconds), seconds, abs_tol=1e-9):
                raise ValueError(f"{beat['id']}: timeline requires duration {seconds}")
            total += seconds
    total = round(total, 9)
    if not math.isclose(result.setdefault("target_duration_seconds", total), total, abs_tol=1e-9):
        raise ValueError(f"target duration mismatch: timeline requires {total}")
    return result
