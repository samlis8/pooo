"""Join native audiovisual jobs in editorial order. Never replace an earlier cut."""

import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.video_execute import digest, folder, probe, production, read, require, sha
from tools.video_quality import inspect


def from_generation(root, selection):
    bundle, track = production(root)
    source = digest([bundle, track])
    jobs = bundle["generation"]["jobs"]
    require(set(selection) <= {j["id"] for j in jobs}, "unknown selected job")
    clips = []
    for job, part in zip(jobs, track["jobs"]):
        key = job["id"]
        if key not in selection:
            require(not folder(root, key, 2).exists(), f"{key}: choose a take explicitly after a retake")
        choice = selection.get(key, 1)
        clip = dict(
            id=key, seconds=job["duration_seconds"], shot_ids=job["shot_ids"], dialogue=part["dialogue"]
        )
        if type(choice) is int and choice > 0:
            dest = folder(root, key, choice)
            state = read(dest / "state.json")
            path = dest / "clip.mp4"
            require(
                state["status"] == "downloaded"
                and state["job_id"] == key
                and state["take"] == choice
                and state["production"] == source
                and state["sha256"] == sha(path),
                f"{key}: unverified candidate",
            )
            clip.update(take=choice, sha256=state["sha256"])
        else:
            require(isinstance(choice, str) and choice, f"{key}: supply path or take number")
            path = Path(choice)
        clips.append(dict(clip, path=str(path.resolve())))
    return dict(aspect_ratio=bundle["project"]["aspect_ratio"], production=source, clips=clips)


def stamp(t):
    seconds, ms = divmod(round(t * 1000), 1000)
    m, s = divmod(seconds, 60)
    h, m = divmod(m, 60)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def captions(clips):
    subtitles = []
    origin = 0
    for clip in clips:
        for cue in clip.get("dialogue", []):
            start, end = cue["start"], cue["end"]
            require(
                0 <= start < end <= clip["seconds"] and cue["text"].strip(),
                f"{clip['id']}: invalid subtitle",
            )
            times = f"{stamp(origin + start)} --> {stamp(origin + end)}"
            subtitles.append(f"{len(subtitles) + 1}\n{times}\n{cue['text']}\n")
        origin += clip["seconds"]
    return "\n".join(subtitles)


def check(info, seconds, ratio, label):
    require(
        info["height"] > 0 and abs(info["width"] / info["height"] / ratio - 1) < 0.015,
        f"{label}: aspect ratio mismatch",
    )
    for key in ["video_seconds", "audio_seconds"]:
        require(abs(info[key] - seconds) <= 0.08, f"{label}: {key} differs from plan")


def ffmpeg(args):
    result = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-xerror", *args], capture_output=True, text=True, check=False
    )
    require(result.returncode == 0, f"FFmpeg failed: {result.stderr[-500:]}")


def render(plan, out, normalize=False):
    if out.exists():
        raise FileExistsError(out)
    clips = plan["clips"]
    require(clips and len({c["id"] for c in clips}) == len(clips), "missing or duplicate clips")
    w, h = map(int, plan["aspect_ratio"].split(":"))
    require(w > 0 and h > 0, "invalid aspect ratio")
    srt = captions(clips)
    inputs, filters, files = [], [], []
    total = 0
    for i, clip in enumerate(clips):
        path = Path(clip["path"]).resolve(strict=True)
        seconds = clip["seconds"]
        require(math.isfinite(seconds) and seconds > 0, "invalid duration")
        info = probe(path)
        offset = clip.get("trim_start", 0)
        require(math.isfinite(offset) and offset >= 0, "invalid trim_start")
        check(info, seconds + offset, w / h, clip["id"])
        if not i:
            width, height = info["width"] // 2 * 2, info["height"] // 2 * 2
        checksum = sha(path)
        require(checksum == clip.get("sha256", checksum), "source changed")
        files.append(dict(clip, path=str(path), sha256=checksum, start=total))
        inputs.extend(["-protocol_whitelist", "file", "-i", str(path)])
        filters.extend(
            [
                f"[{i}:v:0]trim=start={offset}:duration={seconds},setpts=PTS-STARTPTS,"
                f"scale={width}:{height},setsar=1,fps=30,format=yuv420p[v{i}]",
                f"[{i}:a:0]atrim=start={offset}:duration={seconds},asetpts=PTS-STARTPTS,"
                f"aresample=48000,aformat=channel_layouts=stereo[a{i}]",
            ]
        )
        total += seconds
    joins = "".join(f"[v{i}][a{i}]" for i in range(len(clips)))
    filters.append(f"{joins}concat=n={len(clips)}:v=1:a=1[v][joined]")
    audio = "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000" if normalize else "anull"
    filters.append(f"[joined]{audio}[a]")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)
        movie = stage / "final.mp4"
        maps = ["-map", "[v]", "-map", "[a]"]
        if srt:
            sub = stage / "captions.srt"
            sub.write_text(srt, encoding="utf8")
            inputs.extend(["-i", str(sub)])
            maps.extend(["-map", f"{len(clips)}:s:0", "-c:s", "mov_text", "-disposition:s:0", "default"])
        ffmpeg(
            [
                *inputs,
                "-filter_complex",
                ";".join(filters),
                *maps,
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(movie),
            ]
        )
        info = probe(movie)
        check(info, total, w / h, "final")
        quality = inspect(files, movie, total)
        (stage / "quality.json").write_text(
            json.dumps(quality, ensure_ascii=False, indent=2), encoding="utf8"
        )
        report = dict(
            plan,
            editorial_review="pending",
            normalize=normalize,
            quality=quality["status"],
            clips=files,
            media=info,
            sha256=sha(movie),
            seconds=total,
        )
        (stage / "edit-check.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
        )
        stage.rename(out)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--generation", type=Path)
    source.add_argument("--plan", type=Path)
    parser.add_argument("--selection", type=Path)
    parser.add_argument("--normalize", action="store_true")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        require(not (args.plan and args.selection), "--selection requires --generation")
        plan = (
            read(args.plan)
            if args.plan
            else from_generation(args.generation, read(args.selection) if args.selection else {})
        )
        report = render(plan, args.output, args.normalize)
        print(json.dumps(dict(media=report["media"], quality=report["quality"])))
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Edit blocked: {exc}\n")


if __name__ == "__main__":
    main()
