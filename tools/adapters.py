"""Offline conversion of Pooo jobs to official video generation request bodies."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

if __package__:
    from .validate import validate_bundle
else:
    from validate import validate_bundle

MIN_JOB_SECONDS, MAX_JOB_SECONDS = 4, 15
DEFAULT_MODELS = ("minimax-h3", "seedance")
SEEDANCE_MODEL = "doubao-seedance-2-0-260128"


def image_inputs(job):
    images = job["reference_images"]
    role = job.get("image_role")
    if job["mode"] == "text_to_video":
        if images or role:
            raise ValueError("text_to_video cannot include images or image_role")
        return []
    if job["mode"] != "image_to_video":
        raise ValueError("unsupported mode")
    if role == "first_frame" and len(images) == 1:
        roles = ["first_frame"]
    elif role == "first_last_frame" and len(images) == 2:
        roles = ["first_frame", "last_frame"]
    elif role == "reference_image" and 1 <= len(images) <= 9:
        roles = ["reference_image"] * len(images)
    else:
        raise ValueError("image_to_video requires an explicit image_role and matching image count")
    for image in images:
        parsed = urlsplit(image)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValueError("reference images must be HTTP(S) URLs")
    return list(zip(images, roles))


def adapt(job, model):
    """Return a request preview. No credentials are read and no request is sent."""
    if model not in DEFAULT_MODELS:
        raise ValueError("unknown model")
    duration = job["duration_seconds"]
    if type(duration) not in (int, float) or not MIN_JOB_SECONDS <= duration <= MAX_JOB_SECONDS or int(duration) != duration:
        raise ValueError("these model profiles require an integer duration from 4 to 15 seconds")
    ratio = job["aspect_ratio"]
    if ratio not in ("16:9", "9:16", "1:1", "4:3"):
        raise ValueError("unsupported Pooo aspect ratio")
    prompt = job["prompt"]
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be non-empty")
    images = image_inputs(job)
    content = [{"type": "text", "text": prompt}]
    content.extend({"type": "image_url", "image_url": {"url": url}, "role": role}
                   for url, role in images)
    warnings = []
    if len(job.get("shot_ids", [])) > 1:
        warnings.append("多镜头切点由提示词表达，实际切换时机需要验收。")
    if model == "minimax-h3":
        if len(prompt) > 7000:
            raise ValueError("MiniMax-H3 prompt exceeds 7000 characters")
        body = {"model": "MiniMax-H3", "content": content, "resolution": "768P",
                "duration": int(duration), "ratio": ratio}
        if images and images[0][1] == "first_frame":
            body["ratio"] = "adaptive"
            warnings.append("首尾帧模式由首帧决定画幅，请检查图片比例。")
        return {"job_id": job["id"], "provider": model, "method": "POST",
                "url": "https://api.minimax.io/v2/video_generation",
                "content_type": "application/json", "auth_env": "MINIMAX_API_KEY",
                "body": body, "query_url_template": "https://api.minimax.io/v2/query/video_generation/{task_id}",
                "warnings": warnings}
    body = {"model": SEEDANCE_MODEL, "content": content, "resolution": "720p",
            "duration": int(duration), "ratio": ratio}
    return {"job_id": job["id"], "provider": model, "method": "POST",
            "url": "https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks",
            "content_type": "application/json", "auth_env": "ARK_API_KEY",
            "body": body, "query_url_template": "https://ark.cn-beijing.volces.com/api/v3/contents/generations/tasks/{task_id}",
            "warnings": warnings}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--job", help="Preview only this job ID")
    parser.add_argument("--model", choices=DEFAULT_MODELS, action="append",
                        help="Provider to preview; defaults to both")
    args = parser.parse_args()
    try:
        bundle = json.loads(args.bundle.read_text())
        validate_bundle(bundle)
        jobs = bundle["generation"]["jobs"]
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
