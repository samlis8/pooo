"""Offline conversion of Pooo jobs to official video generation request bodies."""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from . import reference_transport as transport
    from .validate import validate_bundle
else:
    import reference_transport as transport
    from validate import validate_bundle

MIN_JOB_SECONDS, MAX_JOB_SECONDS = 4, 15
DEFAULT_MODELS = ("minimax-h3", "seedance")
MODEL_PROFILES_PATH = Path(__file__).with_name("model_profiles.json")
NATIVE_AUDIO_MARKER = "【原生音画】"


def load_model_profiles():
    """Read the local, offline provider profiles for request previews."""
    try:
        profiles = json.loads(MODEL_PROFILES_PATH.read_text())["profiles"]
    except (OSError, KeyError, json.JSONDecodeError) as error:
        raise ValueError(f"invalid model profiles: {error}") from error
    return {profile["id"]: profile for profile in profiles}


MODEL_IDS = tuple(load_model_profiles())


def image_inputs(job, profile):
    images = job["reference_images"]
    role = job.get("image_role")
    if job["mode"] not in profile["modes"]:
        raise ValueError("unsupported mode")
    if job["mode"] == "text_to_video":
        if images or role:
            raise ValueError("text_to_video cannot include images or image_role")
        return []
    image_role = profile["image_roles"].get(role)
    if not image_role or not image_role["min"] <= len(images) <= image_role["max"]:
        raise ValueError("image_to_video requires an explicit image_role and matching image count")
    roles = image_role["content_roles"]
    if len(roles) == 1:
        roles = roles * len(images)
    if len(roles) != len(images):
        raise ValueError("image role count does not match reference images")
    for image in images:
        if transport.local(image):
            if profile["id"] not in transport.INLINE_MODELS:
                raise ValueError("local PNG requires Seedance or separately approved HTTPS hosting")
            continue
        parsed = urlsplit(image)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("reference images must be HTTP(S) URLs")
    return list(zip(images, roles))


def _check_capability(profile, capability, required):
    if not required:
        return []
    value = profile[capability]
    label = "multi-shot" if capability == "multi_shot" else capability.replace("_", " ")
    if value is False:
        raise ValueError(f"{profile['id']} does not support {label}")
    if value is None:
        return [f"WARNING: {profile['id']} {label} capability is unknown; this is an offline preview, not provider confirmation."]
    return []


def provider_prompt(job, model):
    prompt = job["prompt"]
    if model != transport.REPLICATE:
        return prompt
    visual, marker, audio = prompt.partition(NATIVE_AUDIO_MARKER)
    if job.get("image_role") == "reference_image":
        visual = re.sub(r"(?<!\w)图([1-9])(?![0-9])", r"[Image\1]", visual)
        if any(not 1 <= int(i) <= len(job["reference_images"])
               for i in re.findall(r"\[Image(\d+)\]", visual)):
            raise ValueError("unknown Replicate image index")
    audio = re.sub(r'：「(.*)」$', r'："\1"', audio, flags=re.MULTILINE)
    return visual + marker + audio


def _adapt(job, model, native_audio=False):
    profiles = load_model_profiles()
    if model not in profiles:
        raise ValueError("unknown model")
    profile = profiles[model]
    duration = job["duration_seconds"]
    limits = profile["duration_seconds"]
    if (type(duration) not in (int, float) or not limits["min"] <= duration <= limits["max"]
            or (limits.get("integer") and int(duration) != duration)):
        qualifier = "integer " if limits.get("integer") else ""
        raise ValueError(f"{model} requires a {qualifier}duration from {limits['min']} to {limits['max']} seconds")
    ratio = job["aspect_ratio"]
    if ratio not in profile["aspect_ratios"]:
        raise ValueError("unsupported Pooo aspect ratio")
    prompt = job["prompt"]
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be non-empty")
    prompt = provider_prompt(job, model)
    max_characters = profile.get("prompt", {}).get("max_characters")
    if max_characters and len(prompt) > max_characters:
        raise ValueError(f"{model} prompt exceeds {max_characters} characters")
    images = image_inputs(job, profile)
    content = [{"type": "text", "text": prompt}]
    content.extend({"type": "image_url", "image_url": {"url": url}, "role": role}
                   for url, role in images)
    warnings = _check_capability(profile, "native_audio", native_audio)
    if any(transport.local(url) for url, _ in images):
        warnings.append("Local PNG references will be sent as Base64 only on approved submission.")
    warnings.extend(_check_capability(profile, "multi_shot", len(job.get("shot_ids", [])) > 1))
    protocol = profile["protocol"]
    fields = protocol["fields"]
    body = dict(protocol["body"])
    if model == transport.REPLICATE:
        body["prompt"] = prompt
        if images and images[0][1] == "reference_image":
            body["reference_images"] = [url for url, _ in images]
        elif images:
            body["image"] = images[0][0]
            if len(images) == 2:
                body["last_frame_image"] = images[1][0]
    else:
        body[fields["content"]] = content
    body[fields["duration"]] = int(duration) if limits.get("integer") else duration
    body[fields["ratio"]] = ratio
    if images and images[0][1] == "first_frame" and protocol.get("ratio_when_first_frame"):
        body[fields["ratio"]] = protocol["ratio_when_first_frame"]
        warnings.append("首尾帧模式由首帧决定画幅，请检查图片比例。")
    if native_audio and profile["native_audio"] is True:
        parameter = protocol.get("native_audio_parameter")
        if parameter:
            body[parameter["name"]] = parameter["value"]
        else:
            warnings.append(f"WARNING: {model} native audio parameter is unknown; no audio field was guessed.")
    elif native_audio:
        warnings.append(f"WARNING: {model} native audio parameter is unknown; no audio field was guessed.")
    if model == transport.REPLICATE:
        body = {"input": body}
    return {"job_id": job["id"], "provider": model, "method": protocol["method"],
            "url": protocol["url"], "content_type": protocol["content_type"],
            "auth_env": protocol["auth_env"], "body": body,
            "query_url_template": protocol["query_url_template"], "warnings": warnings}


def adapt_native(job, model):
    """Return a native-audio request preview without sending a provider request."""
    return _adapt(job, model, native_audio=True)


def adapt(job, model):
    """Return a request preview. The native-audio marker selects adapt_native()."""
    return _adapt(job, model, native_audio=NATIVE_AUDIO_MARKER in job.get("prompt", ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--job", help="Preview only this job ID")
    parser.add_argument("--model", choices=MODEL_IDS, action="append",
                        help="Provider to preview; defaults to MiniMax and Ark")
    args = parser.parse_args()
    try:
        bundle = json.loads(args.bundle.read_text())
        validate_bundle(bundle)
        jobs = bundle["generation"]["jobs"]
        lines = Counter(line["text"] for scene in bundle["story"]["scenes"]
                        for beat in scene["beats"] for line in beat["dialogue"])
        if lines:
            scripts = [job["prompt"].partition(NATIVE_AUDIO_MARKER)[2] for job in jobs]
            if not all(scripts) or any(sum(s.count(f"：「{line}」") for s in scripts) != count
                                       for line, count in lines.items()):
                raise ValueError("missing native audio or dialogue mismatch; run deliver.py generation")
        if args.job:
            jobs = [job for job in jobs if job["id"] == args.job]
            if not jobs:
                raise ValueError(f"unknown job: {args.job}")
        requests, errors = [], []
        for job in jobs:
            for model in args.model or DEFAULT_MODELS:
                try:
                    requests.append(adapt(job, model))
                except ValueError as error:
                    errors.append({"job_id": job["id"], "provider": model, "error": str(error)})
        print(json.dumps({"requests": requests, "errors": errors}, ensure_ascii=False, indent=2))
        return 1 if errors else 0
    except (ValueError, OSError) as error:
        parser.exit(1, f"Invalid bundle: {error}\n")


if __name__ == "__main__":
    raise SystemExit(main())
