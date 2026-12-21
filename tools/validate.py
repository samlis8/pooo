"""Validate Pooo bundles using the JSON Schema keywords used by this project."""
import argparse
import json
import math
from itertools import groupby
from pathlib import Path

SCHEMA = Path(__file__).resolve().parents[1] / "contracts" / "production.schema.json"


def validate_shape(value, schema, root, path="$"):
    if "$ref" in schema:
        target = root
        for part in schema["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        validate_shape(value, target, root, path)
        return
    types = {
        "object": lambda v: isinstance(v, dict),
        "array": lambda v: isinstance(v, list),
        "string": lambda v: isinstance(v, str),
        "number": lambda v: type(v) in (int, float) and math.isfinite(v),
        "integer": lambda v: type(v) in (int, float) and math.isfinite(v) and v == int(v),
    }
    kind = schema["type"]
    if not types[kind](value):
        raise ValueError(f"{path}: expected {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise ValueError(f"{path}: invalid value")
    if kind == "object":
        properties = schema["properties"]
        for key in schema["required"]:
            if key not in value:
                raise ValueError(f"{path}: missing {key}")
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in properties:
                    raise ValueError(f"{path}: unexpected {key}")
        for key, item in value.items():
            if key in properties:
                validate_shape(item, properties[key], root, f"{path}.{key}")
    if kind == "array":
        if len(value) < schema.get("minItems", 0):
            raise ValueError(f"{path}: too few items")
        for index, item in enumerate(value):
            validate_shape(item, schema["items"], root, f"{path}[{index}]")
    if kind == "string" and len(value) < schema.get("minLength", 0):
        raise ValueError(f"{path}: empty string")
    if kind in ("number", "integer") and not value >= schema.get("minimum", float("-inf")):
        raise ValueError(f"{path}: below minimum")


def unique_ids(items, key, label):
    ids = [item[key] for item in items]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label}: duplicate {key}")
    return ids


def validate_novel_ref(beat, novel_source):
    ref = beat.get("novel_ref")
    if not novel_source:
        if ref:
            raise ValueError(f"{beat['id']}: novel_ref requires novel_source")
        return
    if not ref:
        raise ValueError(f"{beat['id']}: novel_ref required for novel adaptation")
    if ref["kind"] == "original":
        if novel_source["mode"] == "faithful":
            raise ValueError(f"{beat['id']}: original events require adaptation mode")
        if any(key in ref for key in ("chapter", "paragraph_start", "paragraph_end")):
            raise ValueError(f"{beat['id']}: original events cannot reference novel paragraphs")
    else:
        if not all(key in ref for key in ("chapter", "paragraph_start", "paragraph_end")):
            raise ValueError(f"{beat['id']}: novel chapter and paragraph range required")
        if ref["paragraph_end"] < ref["paragraph_start"]:
            raise ValueError(f"{beat['id']}: invalid novel paragraph range")


def validate_source_timing(storyboard, require_confirmed=False):
    mode = storyboard.get("mode", "creative")
    shots = storyboard["shots"]
    if mode == "creative":
        if require_confirmed:
            raise ValueError("confirmed validation requires extract mode")
        if "source_video" in storyboard or any("source_range" in shot for shot in shots):
            raise ValueError("creative storyboard: source timing requires extract mode")
        return
    if "source_video" not in storyboard:
        raise ValueError("extract storyboard: source_video required")
    video = storyboard["source_video"]
    fps = video["fps_num"] / video["fps_den"]
    cursor = 0
    for index, shot in enumerate(shots):
        if "source_range" not in shot:
            raise ValueError(f"{shot['id']}: source_range required")
        span = shot["source_range"]
        start, end = span["start_frame"], span["end_frame"]
        if start != cursor or end <= start or end > video["total_frames"]:
            raise ValueError(f"{shot['id']}: source frames must cover video without gaps or overlaps")
        if (index == 0) != (span["transition_in"] == "start"):
            raise ValueError(f"{shot['id']}: invalid source transition")
        if not math.isclose(shot["duration_seconds"], (end - start) / fps, abs_tol=1e-6):
            raise ValueError(f"{shot['id']}: duration differs from source frames")
        if require_confirmed and (span["verification"] != "confirmed" or span["transition_in"] == "unknown"):
            raise ValueError(f"{shot['id']}: source cut needs confirmation")
        cursor = end
    if cursor != video["total_frames"]:
        raise ValueError("extract storyboard: source frames must cover entire video")


def validate_story_links(project, story):
    """Check cross-references and budgets after shape validation."""
    characters = set(unique_ids(project["characters"], "id", "characters"))
    locations = set(unique_ids(project["locations"], "id", "locations"))
    props = set(unique_ids(project["props"], "id", "props"))
    arc_ids = unique_ids(story["character_arcs"], "character_id", "character arcs")
    if not set(arc_ids) <= characters:
        raise ValueError("character arcs: unknown character")
    scenes = story["scenes"]
    unique_ids(scenes, "id", "scenes")
    beat_scene = {}
    beat_props = {}
    beat_order = []
    scene_budgets = {}
    for scene in scenes:
        if scene["location_id"] not in locations:
            raise ValueError(f"{scene['id']}: unknown location")
        if not set(scene["character_ids"]) <= characters:
            raise ValueError(f"{scene['id']}: unknown character")
        for beat in scene["beats"]:
            if beat["id"] in beat_scene:
                raise ValueError(f"{beat['id']}: duplicate beat")
            beat_scene[beat["id"]] = scene["id"]
            validate_novel_ref(beat, story.get("novel_source"))
            beat_props[beat["id"]] = set(beat["prop_ids"])
            if not beat_props[beat["id"]] <= props:
                raise ValueError(f"{beat['id']}: unknown prop")
            beat_order.append(beat["id"])
            spoken = sum(line["duration_seconds"] for line in beat["dialogue"])
            if spoken - beat["duration_seconds"] > 1e-9:
                raise ValueError(f"{beat['id']}: dialogue exceeds beat duration")
            if "source" in beat and beat["source"]["end_seconds"] <= beat["source"]["start_seconds"]:
                raise ValueError(f"{beat['id']}: invalid source time span")
            for line in beat["dialogue"]:
                if line["speaker_id"] not in scene["character_ids"]:
                    raise ValueError(f"{beat['id']}: unknown speaker in scene")
        scene_budgets[scene["id"]] = sum(b["duration_seconds"] for b in scene["beats"])
    if not math.isclose(sum(scene_budgets.values()), story["target_duration_seconds"]):
        raise ValueError("story: target duration mismatch")
    return beat_scene, beat_props, beat_order, scene_budgets


def validate_board_links(project, story, storyboard):
    """Reuse the bundle checks before direction and generation exist."""
    validate_source_timing(storyboard)
    beat_scene, beat_props, beat_order, scene_budgets = validate_story_links(project, story)
    registered_images = {image for asset in project["characters"] + project["locations"] + project["props"]
                         for image in asset["reference_images"]}
    shots = storyboard["shots"]
    shot_ids = unique_ids(shots, "id", "storyboard")
    shot_durations = {}
    frame_images = {}
    scene_durations = dict.fromkeys(scene_budgets, 0)
    covered = []
    covered_props = set()
    for shot in shots:
        if shot["scene_id"] not in scene_budgets:
            raise ValueError(f"{shot['id']}: unknown scene")
        for beat_id in shot["beat_ids"]:
            if beat_scene.get(beat_id) != shot["scene_id"]:
                raise ValueError(f"{shot['id']}: beat outside scene")
            covered.append(beat_id)
        allowed_props = set().union(*(beat_props[bid] for bid in shot["beat_ids"]))
        if not set(shot["prop_ids"]) <= allowed_props:
            raise ValueError(f"{shot['id']}: prop outside beats")
        covered_props.update((bid, pid) for bid in shot["beat_ids"] for pid in shot["prop_ids"] if pid in beat_props[bid])
        registered_images.update(f["image_uri"] for f in shot["keyframes"] if "image_uri" in f)
        frames = shot["keyframes"]
        frame_images[shot["id"]] = {f["moment"]: f.get("image_uri") for f in frames}
        if len(frames) != 2 or set(frame_images[shot["id"]]) != {"start", "end"}:
            raise ValueError(f"{shot['id']}: start and end keyframes required")
        shot_durations[shot["id"]] = shot["duration_seconds"]
        scene_durations[shot["scene_id"]] += shot["duration_seconds"]
    if any((bid, pid) not in covered_props for bid, ids in beat_props.items() for pid in ids):
        raise ValueError("storyboard: beat props must be covered")
    if [key for key, _ in groupby(covered)] != beat_order:
        raise ValueError("storyboard: beats must be covered in story order")
    for scene_id, budget in scene_budgets.items():
        if not math.isclose(budget, scene_durations[scene_id]):
            raise ValueError(f"{scene_id}: beat and shot duration mismatch")
    return shot_ids, shot_durations, frame_images, registered_images


def validate_direction_links(story, shots, direction):
    shot_ids = [shot["id"] for shot in shots]
    if unique_ids(direction["shots"], "shot_id", "direction") != shot_ids:
        raise ValueError("direction: shot IDs must match storyboard order")
    scenes_by_id = {scene["id"]: scene for scene in story["scenes"]}
    for shot, directed in zip(shots, direction["shots"]):
        states = directed["blocking"]["prop_states"]
        if set(unique_ids(states, "prop_id", "prop states")) != set(shot["prop_ids"]):
            raise ValueError(f"{shot['id']}: prop states must match shot props")
        for state in states:
            if "holder_id" in state and state["holder_id"] not in scenes_by_id[shot["scene_id"]]["character_ids"]:
                raise ValueError(f"{shot['id']}: unknown prop holder in scene")


def validate_bundle(bundle, *, require_image_roles=False):
    schema = json.loads(SCHEMA.read_text())
    validate_shape(bundle, schema, schema)
    project = bundle["project"]
    story = bundle["story"]
    shots = bundle["storyboard"]["shots"]
    shot_ids, shot_durations, frame_images, registered_images = validate_board_links(
        project, story, bundle["storyboard"])
    validate_direction_links(story, shots, bundle["direction"])
    generation = bundle["generation"]
    profile = generation["profile"]
    jobs = generation["jobs"]
    unique_ids(jobs, "id", "generation")
    if [sid for job in jobs for sid in job["shot_ids"]] != shot_ids:
        raise ValueError("generation: shot IDs must cover storyboard exactly in order")
    for job in jobs:
        if profile["shot_mode"] == "single_shot" and len(job["shot_ids"]) != 1:
            raise ValueError(f"{job['id']}: profile requires one shot per job")
        duration = sum(shot_durations[sid] for sid in job["shot_ids"])
        if not math.isclose(job["duration_seconds"], duration):
            raise ValueError(f"{job['id']}: duration mismatch")
        if job["duration_seconds"] > profile["max_segment_seconds"]:
            raise ValueError(f"{job['id']}: exceeds profile duration")
        if job["aspect_ratio"] != project["aspect_ratio"] or job["aspect_ratio"] not in profile["aspect_ratios"]:
            raise ValueError(f"{job['id']}: unsupported aspect ratio")
        if job["mode"] not in profile["supported_modes"]:
            raise ValueError(f"{job['id']}: unsupported mode")
        if (job["mode"] == "image_to_video") != bool(job["reference_images"]):
            raise ValueError(f"{job['id']}: reference images must match generation mode")
        if require_image_roles and job["mode"] == "image_to_video" and "image_role" not in job:
            raise ValueError(f"{job['id']}: image_to_video requires image_role for delivery")
        if "image_role" in job:
            counts = {"first_frame": (1, 1), "first_last_frame": (2, 2), "reference_image": (1, 9)}
            low, high = counts[job["image_role"]]
            if job["mode"] != "image_to_video" or not low <= len(job["reference_images"]) <= high:
                raise ValueError(f"{job['id']}: image_role does not match images")
            if job["image_role"] in ("first_frame", "first_last_frame"):
                start = frame_images[job["shot_ids"][0]]["start"]
                end = frame_images[job["shot_ids"][-1]]["end"]
                for image, expected in zip(job["reference_images"], (start, end)):
                    if expected and image != expected:
                        raise ValueError(f"{job['id']}: reference image conflicts with boundary keyframe")
        if not set(job["reference_images"]) <= registered_images:
            raise ValueError(f"{job['id']}: unregistered reference image")
        for index, attempt in enumerate(job["attempts"], 1):
            if attempt["number"] != index:
                raise ValueError(f"{job['id']}: attempts must be numbered in order")
            if attempt["status"] == "succeeded":
                if not attempt.get("output_uri") or "error" in attempt:
                    raise ValueError(f"{job['id']}: success requires output_uri without error")
                if index != len(job["attempts"]):
                    raise ValueError(f"{job['id']}: successful attempt must be last")
            elif not attempt.get("error") or "output_uri" in attempt:
                raise ValueError(f"{job['id']}: failure requires error without output_uri")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--require-confirmed", action="store_true", help="Reject unconfirmed source cuts")
    parser.add_argument("--require-image-roles", action="store_true", help="Require explicit image roles for delivery")
    args = parser.parse_args()
    try:
        bundle = json.loads(args.bundle.read_text())
        validate_bundle(bundle, require_image_roles=args.require_image_roles)
        if args.require_confirmed:
            validate_source_timing(bundle["storyboard"], require_confirmed=True)
    except (ValueError, OSError) as error:
        parser.exit(1, f"Invalid bundle: {error}\n")
    print(f"Valid bundle: {args.bundle}")


if __name__ == "__main__":
    main()
