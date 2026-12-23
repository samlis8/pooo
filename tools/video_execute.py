"""Quote, authorize and recover native video jobs without modifying the production bundle."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from decimal import Decimal
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import adapters, asset_plan, pooo_config, video_provider
from tools import reference_transport as transport
from tools.validate import validate_bundle


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def sha(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def production(root):
    check = read(root / "delivery-check.json")
    require(
        check["stage"] == "generation" and check["status"] == "ready" and check["readback"] is True,
        "generation delivery is not ready",
    )
    values = []
    for key in ("output", "native-track"):
        raw = (root / (key + ".json")).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == check["sha256"][key], f"changed {key}")
        values.append(json.loads(raw))
    bundle, track = values
    validate_bundle(bundle, require_image_roles=True)
    jobs = bundle["generation"]["jobs"]
    require(len(jobs) == len(track["jobs"]), "incomplete native track")
    t = 0
    for job, part in zip(jobs, track["jobs"]):
        key = job["id"]
        require(re.fullmatch(r"[\w-]{1,120}", key), "unsafe job ID")
        require(
            part["job_id"] == key and part["start"] == t and part["end"] == t + job["duration_seconds"],
            f"{key}: track timing mismatch",
        )
        t = part["end"]
    return bundle, track


def money(value):
    require(
        isinstance(value, str)
        and re.fullmatch(r"[0-9]{1,10}(?:\.[0-9]{1,10})?", value)
        and Decimal(value) > 0,
        "use a positive decimal string",
    )
    return Decimal(value)


def quote(root, model, rate, currency, basis, ids=None, take=1, *, submitting=False, resume=False):
    bundle, track = production(root)
    use_saved_model = model is None
    if use_saved_model:
        model = pooo_config.preferred("video")
    require(model in adapters.MODEL_IDS, "choose --model from " + ", ".join(adapters.MODEL_IDS))
    unit = money(rate)
    if model == transport.REPLICATE:
        require(currency == "USD", "Replicate quotes require USD")
    require(currency in ("USD", "CNY") and basis.strip(), "currency and rate source required")
    jobs = bundle["generation"]["jobs"]
    if ids is None:
        ids = [j["id"] for j in jobs]
    require(
        ids and len(set(ids)) == len(ids) and set(ids) <= {j["id"] for j in jobs},
        "unknown or duplicate job",
    )
    require(type(take) is int and 1 <= take <= 999, "invalid take")
    prior = {}
    if take > 1:
        for key in ids:
            path = folder(root, key, take - 1) / "state.json"
            require(path.is_file(), f"{key}: missing previous take")
            state = read(path)
            require(
                state["job_id"] == key
                and state["take"] == take - 1
                and state["production"] == digest([bundle, track])
                and state["status"] in ("downloaded", "failed", "cancelled", "expired", "invalid_media"),
                f"{key}: reconcile previous take first",
            )
            prior[key] = state["quote"]
    items, refs = [], []
    total = Decimal(0)
    for job in jobs:
        if job["id"] not in ids:
            continue
        require(not job["attempts"], "prior execution history requires reconciliation")
        require(adapters.NATIVE_AUDIO_MARKER in job["prompt"], "native audio plan required")
        req = adapters.adapt_native(job, model)
        if not resume:
            transport.prepare(root, req)
        require(not any(w.startswith("WARNING:") for w in req["warnings"]), "unverified capability")
        params = req["body"]["input"] if model == transport.REPLICATE else req["body"]
        require(params.get("generate_audio") is True, "native audio required")
        for url in job["reference_images"]:
            require(transport.local(url) or url.startswith("https://"), "hosted HTTPS references required")
            if url not in refs:
                refs.append(url)
        cost = unit * params["duration"]
        total += cost
        items.append(dict(id=job["id"], shot_ids=job["shot_ids"], cost=str(cost), request=req))
    data = dict(
        location=digest(str(root.resolve())),
        model=model,
        rate=rate,
        currency=currency,
        basis=basis,
        take=take,
        production=digest([bundle, track]),
        prior=prior,
        jobs=items,
        references=refs,
        total=str(total),
    )
    plan_hash = read(root / "delivery-check.json")["sha256"].get("asset-plan")
    if plan_hash:
        data["asset_plan_sha256"] = plan_hash
    if submitting:
        path = root / "asset-plan.json"
        require(plan_hash and path.is_file() and sha(path) == plan_hash,
                "missing or changed asset plan; deliver generation with --assets")
        plan = read(path)
        require(plan.get("choice") != "preview" and plan == asset_plan.build(bundle, plan.get("choice")),
                "confirm assets and deliver a new generation package before filming")
    if use_saved_model:
        data["use_saved_model"] = True
    return dict(data, sha256=digest(data))


def folder(root, key, take):
    return root / "video-runs" / key / f"take-{take}"


def record(path, state, **changes):
    state.update(changes)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as f:
        json.dump(state, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name, path)


def probe(path):
    p = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-protocol_whitelist",
            "file",
            "-show_streams",
            "-of",
            "json",
            str(path.resolve()),
        ],
        capture_output=True,
        timeout=60,
        check=False,
    )
    require(p.returncode == 0, "invalid media")
    streams = json.loads(p.stdout)["streams"]
    video = next(
        (
            s
            for s in streams
            if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")
        ),
        None,
    )
    audio = next((s for s in streams if s["codec_type"] == "audio"), None)
    require(video and audio, "both video and native audio streams required")
    return dict(
        width=video["width"],
        height=video["height"],
        video_seconds=float(video["duration"]),
        audio_seconds=float(audio["duration"]),
    )


def process(root, item, q, api, token, polls, resume, recovered_id):
    key, req = item["id"], item["request"]
    dest = folder(root, key, q["take"])
    path = dest / "state.json"
    clip = dest / "clip.mp4"
    if path.exists():
        state = read(path)
        require(state["quote"] == q["sha256"], f"{key}: already claimed by another quote")
    else:
        require(not resume, f"{key}: no task to resume")
        wire = transport.prepare(root, req, encode=True)
        dest.mkdir(parents=True, exist_ok=False)
        state = dict(
            job_id=key,
            take=q["take"],
            quote=q["sha256"],
            model=q["model"],
            production=q["production"],
            request=digest(req),
        )
        record(path, state, status="submitting")
        try:
            task = api.submit(wire, token)
        except video_provider.SubmissionRejected as exc:
            record(path, state, status="failed", rejection=str(exc))
            raise
        record(path, state, status="submitted", task_id=task)
    if state["status"] in ("failed", "cancelled", "expired"):
        return state["status"]
    if recovered_id:
        require(
            state["status"] == "submitting" and not state.get("task_id"),
            "cannot replace a known remote task",
        )
    require(
        recovered_id or state.get("task_id"),
        f"{key}: uncertain submission, reconcile with provider before retry",
    )
    if state["status"] == "downloaded" and clip.exists() and sha(clip) == state["sha256"]:
        return "downloaded"
    for i in range(polls):
        if i:
            time.sleep(5)
        task = recovered_id or state["task_id"]
        status, url = api.query(req, token, task)
        record(path, state, status=status, task_id=task)
        if status == "succeeded":
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                temp = Path(tmp) / "clip.mp4"
                api.download(url, temp)
                try:
                    media = probe(temp)
                except (ValueError, KeyError):
                    record(path, state, status="invalid_media")
                    raise
                checksum = sha(temp)
                temp.replace(clip)
            record(path, state, status="downloaded", media=media, sha256=checksum)
            return "downloaded"
        if status not in ("queued", "running"):
            return status
    return state["status"]


def run(root, q, approval, api, polls=120, resume=False, recover=None):
    ids = [item["id"] for item in q["jobs"]]
    expected = quote(root, q["model"], q["rate"], q["currency"], q["basis"], ids, q["take"],
                     submitting=not resume, resume=resume)
    if q.get("use_saved_model"):
        require(
            resume or pooo_config.preferred("video") == q["model"],
            "video model changed, request a new quote",
        )
        expected["use_saved_model"] = True
    if resume:
        # Moving the whole folder may only resume stored task IDs, never create jobs.
        expected["location"] = q["location"]
        expected.pop("asset_plan_sha256", None)
        if "asset_plan_sha256" in q:
            expected["asset_plan_sha256"] = q["asset_plan_sha256"]
    expected["sha256"] = digest({k: v for k, v in expected.items() if k != "sha256"})
    require(
        digest(q) == digest(expected)
        and approval["quote_sha256"] == expected["sha256"]
        and approval["currency"] == q["currency"]
        and approval["references"] == q["references"]
        and money(approval["max_cost"]) >= Decimal(q["total"]),
        "quote or approval mismatch",
    )
    require(type(polls) is int and polls > 0, "positive polls required")
    require(shutil.which("ffprobe"), "install ffprobe before submitting")
    name = expected["jobs"][0]["request"]["auth_env"]
    require(name == pooo_config.key_name("video", q["model"]), "credential mismatch")
    token = pooo_config.credential(name)
    require(token, f"missing video provider credential: configure {name}")
    require(not recover or (resume and recover[0] in ids and recover[1]), "invalid recovery target")
    for key in ids:
        if recover and key != recover[0]:
            continue
        dest = folder(root, key, q["take"])
        if dest.exists():
            path = dest / "state.json"
            require(path.exists(), f"{key}: interrupted claim, reconcile before continuing")
            state = read(path)
            require(
                state["quote"] == expected["sha256"]
                and state["job_id"] == key
                and state["take"] == q["take"]
                and state["production"] == q["production"],
                f"{key}: already claimed by a different quote",
            )
            require(
                state.get("task_id") or state.get("rejection") or recover,
                f"{key}: uncertain submission, check provider task ID",
            )
    results = {}
    for item in expected["jobs"]:
        key = item["id"]
        if resume and not (folder(root, key, q["take"]) / "state.json").exists():
            continue
        if recover and key != recover[0]:
            continue
        results[key] = process(
            root, item, expected, api, token, polls, resume, recover[1] if recover else None
        )
    require(results, "no tasks to resume")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for action in ("quote", "execute", "resume"):
        cmd = commands.add_parser(action)
        cmd.add_argument("generation", type=Path)
        cmd.add_argument("quote", type=Path)
        if action == "quote":
            cmd.add_argument(
                "--model", choices=adapters.MODEL_IDS, help="defaults to saved video preference"
            )
            cmd.add_argument("--job", action="append")
            cmd.add_argument("--take", type=int, default=1)
            cmd.add_argument("--rate", required=True, help="estimated price per generated second")
            cmd.add_argument("--basis", required=True, help="rate source and date")
            cmd.add_argument("--currency", choices=["CNY", "USD"], required=True)
        else:
            cmd.add_argument("approval", type=Path)
            if action == "resume":
                cmd.add_argument("--recover", nargs=2, metavar=("JOB_ID", "REMOTE_ID"))
            cmd.add_argument("--polls", type=int, default=120)
    args = parser.parse_args()
    try:
        if args.command == "quote":
            result = quote(
                args.generation, args.model, args.rate, args.currency, args.basis, args.job, args.take
            )
            with args.quote.open("x", encoding="utf8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            print(json.dumps({k: result[k] for k in ("sha256", "currency", "total")}, indent=2))
            return 0

        q = read(args.quote)
        result = run(
            args.generation,
            q,
            read(args.approval),
            video_provider,
            args.polls,
            args.command == "resume",
            getattr(args, "recover", None),
        )
        print(json.dumps(result, ensure_ascii=False))
        return 0 if len(result) == len(q["jobs"]) and set(result.values()) == {"downloaded"} else 2
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Video job blocked: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
