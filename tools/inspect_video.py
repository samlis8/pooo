"""Propose source cut candidates for a constant-frame-rate video using FFmpeg."""
import argparse
import bisect
import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path


def inspect_video(path, threshold=0.35):
    if not 0 < threshold < 1:
        raise ValueError("threshold must be between 0 and 1")
    path = Path(path).resolve()
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_streams", "-show_frames",
         "-show_entries", "stream=r_frame_rate,avg_frame_rate:frame=best_effort_timestamp_time", "-of", "json", str(path)],
        check=True, capture_output=True, text=True)
    info = json.loads(probe.stdout)
    if not info.get("streams") or not info.get("frames"):
        raise ValueError("video stream and frame timestamps required")
    stream = info["streams"][0]
    rate = Fraction(stream["r_frame_rate"])
    if rate <= 0:
        rate = Fraction(stream["avg_frame_rate"])
    if rate <= 0:
        raise ValueError("invalid frame rate")
    times = [float(frame["best_effort_timestamp_time"]) for frame in info["frames"]]
    times = [t - times[0] for t in times]
    step = float(1 / rate)
    if any(abs(t - i * step) > max(0.002, step * 0.1) for i, t in enumerate(times)):
        raise ValueError("variable or irregular frame rate; convert to CFR before frame-based extraction")
    scan = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-map", "0:v:0", "-vf",
         f"select=gt(scene\\,{threshold}),showinfo", "-an", "-f", "null", "-"],
        check=True, capture_output=True, text=True)
    candidates = {0}
    for raw in re.findall(r"\bpts_time:([\d.]+)", scan.stderr):
        timestamp = float(raw)
        i = bisect.bisect_left(times, timestamp)
        nearest = min((j for j in (i - 1, i) if 0 <= j < len(times)), key=lambda j: abs(times[j] - timestamp))
        candidates.add(nearest)
    return {"source_video": {"uri": str(path), "fps_num": rate.numerator,
                             "fps_den": rate.denominator, "total_frames": len(times)},
            "candidate_frames": sorted(candidates),
            "note": "Candidates only; inspect adjacent frames and mark verified cuts manually."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--threshold", type=float, default=0.35)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect_video(args.video, args.threshold), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Video inspection failed: {error}\n")


if __name__ == "__main__":
    main()
