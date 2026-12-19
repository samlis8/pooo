"""Validate Pooo bundles using the JSON Schema keywords used by this project."""
import argparse
import json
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
        "number": lambda v: type(v) in (int, float),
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
    if kind == "number" and not value >= schema.get("minimum", float("-inf")):
        raise ValueError(f"{path}: below minimum")


def unique_ids(items, key, label):
    ids = [item[key] for item in items]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label}: duplicate {key}")
    return ids


def validate_bundle(bundle):
    schema = json.loads(SCHEMA.read_text())
    validate_shape(bundle, schema, schema)
    project = bundle["project"]
    characters = set(unique_ids(project["characters"], "id", "characters"))
    locations = set(unique_ids(project["locations"], "id", "locations"))
    scenes = bundle["story"]["scenes"]
    scene_ids = set(unique_ids(scenes, "id", "scenes"))
    for scene in scenes:
        if scene["location_id"] not in locations:
            raise ValueError(f"{scene['id']}: unknown location")
        if not set(scene["character_ids"]) <= characters:
            raise ValueError(f"{scene['id']}: unknown character")
    shots = bundle["storyboard"]["shots"]
    shot_ids = unique_ids(shots, "id", "storyboard")
    for shot in shots:
        if shot["scene_id"] not in scene_ids:
            raise ValueError(f"{shot['id']}: unknown scene")
    if unique_ids(bundle["direction"]["shots"], "shot_id", "direction") != shot_ids:
        raise ValueError("direction: shot IDs must match storyboard order")
    jobs = bundle["generation"]["jobs"]
    if unique_ids(jobs, "shot_id", "generation") != shot_ids:
        raise ValueError("generation: shot IDs must match storyboard order")
    for shot, job in zip(shots, jobs):
        if shot["duration_seconds"] != job["duration_seconds"]:
            raise ValueError(f"{shot['id']}: duration mismatch")
        if job["aspect_ratio"] != project["aspect_ratio"]:
            raise ValueError(f"{shot['id']}: aspect ratio mismatch")
        if (job["mode"] == "image_to_video") != ("reference_image" in job):
            raise ValueError(f"{shot['id']}: reference image must match generation mode")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    try:
        validate_bundle(json.loads(args.bundle.read_text()))
    except (ValueError, OSError) as error:
        parser.exit(1, f"Invalid bundle: {error}\n")
    print(f"Valid bundle: {args.bundle}")


if __name__ == "__main__":
    main()
