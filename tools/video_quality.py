"""Detect review candidates, never infer spoken words or identity from signal levels."""

import re
import subprocess
from pathlib import Path


def scan(path, offset, duration):
    command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-xerror",
        "-protocol_whitelist",
        "file",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-map",
        "0:a:0",
        "-vf",
        f"trim=start={offset}:duration={duration},setpts=PTS-STARTPTS,blackdetect=d=0.25:pix_th=0.10",
        "-af",
        f"atrim=start={offset}:duration={duration},asetpts=PTS-STARTPTS,silencedetect=n=-50dB:d=0.3",
        "-f",
        "null",
        "-",
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ValueError(f"cannot decode {path.name}")
    spans = []
    for kind in ("black", "silence"):
        start = None
        for line in result.stderr.splitlines():
            if not line.startswith((f"[{kind}detect @", f"[Parsed_{kind}detect_")):
                continue
            for edge, value in re.findall(rf"{kind}_(start|end):\s*([0-9.]+)", line):
                if edge == "start":
                    start = float(value)
                elif start is not None:
                    spans.append((kind, start, float(value)))
                    start = None
        if start is not None:
            spans.append((kind, start, duration))
    return spans


def inspect(files, movie, total):
    findings = []

    def add(scope, clip, kind, a, b, **details):
        findings.append(
            dict(
                scope=scope,
                job_id=clip["id"],
                shot_ids=clip.get("shot_ids", []),
                kind=kind,
                start=round(a, 4),
                end=round(b, 4),
                **details,
            )
        )

    def check(scope, clip, spans):
        t = clip["start"]
        for kind, a, b in spans:
            left, right = max(a, t), min(b, t + clip["seconds"])
            if right - left < 0.04:
                continue
            if kind == "black" or b - a >= 0.75:
                add(scope, clip, kind, left, right)
            if kind == "silence":
                for cue in clip.get("dialogue", []):
                    start = max(left, t + cue["start"])
                    end = min(right, t + cue["end"])
                    if end - start >= 0.6 * (cue["end"] - cue["start"]):
                        add(scope, clip, "dialogue_silence", start, end, text=cue["text"])

    final = scan(movie, 0, total)
    for clip in files:
        spans = scan(Path(clip["path"]), clip.get("trim_start", 0), clip["seconds"])
        check("source", clip, [(k, a + clip["start"], b + clip["start"]) for k, a, b in spans])
        check("final", clip, final)
    return dict(
        status="review" if findings else "mechanical_pass",
        findings=findings,
        manual_review=["对白漏词与口型", "人物和声线一致性", "动作衔接", "字幕校时", "留黑和静默是否有意"],
    )
