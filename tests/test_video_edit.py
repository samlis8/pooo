import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

if __package__:
    from .test_video_execute import production, publish
else:
    from test_video_execute import production, publish
from tools import video_edit as edit


def ff(*args):
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", *map(str, args)], capture_output=True, check=True
    ).stdout


def make(path, duration, color="red", hz=440, size="160x90", fps=24):
    audio = ["-f", "lavfi", "-i", f"sine=frequency={hz}"] if hz is not None else []
    ff(
        "-f",
        "lavfi",
        "-i",
        f"color={color}:s={size}:r={fps}",
        *audio,
        "-t",
        duration,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        path,
    )
    return path


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
class Editing(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "export"
        self.first = make(self.root / "A one.mp4", 1)
        self.second = make(self.root / "B.mp4", 1, "blue", 880, "320x180", 30)
        self.cue = dict(start=0.1, end=0.8, text="回来。")
        self.plan = dict(
            aspect_ratio="16:9",
            clips=[
                dict(id="a", path=str(self.first), seconds=1),
                dict(id="b", path=str(self.second), seconds=1, dialogue=[self.cue]),
            ],
        )

    def test_real_cut_order_sound_and_soft_subtitles(self):
        edit.render(self.plan, self.out)
        movie = self.out / "final.mp4"
        info = edit.probe(movie)
        for key in ("audio_seconds", "video_seconds"):
            self.assertAlmostEqual(info[key], 2, delta=0.05)
        self.assertEqual((info["width"], info["height"]), (160, 90))
        for at, dominant, freq in [(0.3, 0, 440), (1.3, 2, 880)]:
            rgb = ff(
                "-ss",
                at,
                "-i",
                movie,
                "-frames:v",
                1,
                "-vf",
                "scale=1:1",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            )
            self.assertGreater(rgb[dominant], 200)
            pcm = ff("-ss", at, "-i", movie, "-t", 0.4, "-ac", 1, "-ar", 8000, "-f", "s16le", "-")
            signs = [b > 127 for b in pcm[1::2]]
            self.assertAlmostEqual(sum(a != b for a, b in zip(signs, signs[1:])) / 0.8, freq, delta=8)
        sub = ff("-i", movie, "-map", "0:s:0", "-f", "srt", "-").decode()
        self.assertIn("00:00:01,100 --> 00:00:01,800", sub)
        self.assertEqual(sub.count("回来。"), 1)
        self.assertIn("回来。", (self.out / "captions.srt").read_text())
        with self.assertRaises(FileExistsError):
            edit.render(self.plan, self.out)

    def test_no_partial_publish(self):
        for path in [
            self.root / "missing.mp4",
            make(self.root / "mute.mp4", 1, hz=None),
            make(self.root / "short.mp4", 0.5),
            make(self.root / "long.mp4", 1.5),
            make(self.root / "square.mp4", 1, size="100x100"),
            self.root / "invalid.mp4",
        ]:
            if path.name == "invalid.mp4":
                path.write_bytes(b"corrupt")
            self.plan["clips"][1]["path"] = str(path)
            with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                edit.render(self.plan, self.out)
            self.assertFalse(self.out.exists())

    def test_native_offsets_order_and_missing_selection(self):
        bundle, track = production(self.root)
        track["jobs"][1]["dialogue"] = [{**self.cue, "parts": [{}, {}]}]
        publish(self.root, bundle, track)
        plan = edit.from_generation(self.root, {"job_02": str(self.second), "job_01": str(self.first)})
        self.assertEqual([c["id"] for c in plan["clips"]], ["job_01", "job_02"])
        self.assertIn("00:00:10,100", edit.captions(plan["clips"]))
        with self.assertRaises((OSError, ValueError)):
            edit.from_generation(self.root, {"job_01": str(self.first)})
        with self.assertRaises(ValueError):
            edit.from_generation(self.root, {"extra": str(self.first)})

    def test_invalid_cue(self):
        self.cue["end"] = 1.1
        with self.assertRaises(ValueError):
            edit.render(self.plan, self.out)
        self.assertFalse(self.out.exists())

    def test_black_and_dialogue_silence_reported_by_job(self):
        self.plan["clips"][1]["path"] = str(make(self.root / "black.mp4", 1, "black", 0))
        edit.render(self.plan, self.out)
        report = json.loads((self.out / "quality.json").read_text())
        self.assertEqual(report["status"], "review")
        for scope in ["source", "final"]:
            hits = [v for v in report["findings"] if v["scope"] == scope]
            self.assertEqual({x["job_id"] for x in hits}, {"b"})
            self.assertTrue({"black", "silence", "dialogue_silence"} <= {x["kind"] for x in hits})
            self.assertTrue(all(1 <= x["start"] < x["end"] <= 2 for x in hits))

    def test_trim_and_opt_in_loudness(self):
        self.plan["clips"][0].update(path=str(make(self.root / "handle.mp4", 1.5)), trim_start=0.5)
        report = edit.render(self.plan, self.out, normalize=True)
        self.assertTrue(report["normalize"])
        self.assertAlmostEqual(report["media"]["audio_seconds"], 2, delta=0.08)

    def test_download_batch_retake_and_versioned_cut(self):
        import os
        from unittest.mock import Mock, patch

        from tools import video_execute as video

        production(self.root)
        api = Mock()
        api.submit.side_effect = ["one", "two", "three"]
        api.query.side_effect = lambda req, token, key: ("succeeded", key)
        clips = {
            "one": make(self.root / "one.mp4", 10),
            "two": make(self.root / "two.mp4", 8, "blue"),
            "three": make(self.root / "three.mp4", 8, "green"),
        }
        api.download.side_effect = lambda key, target: shutil.copyfile(clips[key], target)

        def submit(ids, take):
            q = video.quote(self.root, "seedance", "0.5", "USD", "test", ids, take)
            a = dict(quote_sha256=q["sha256"], currency="USD", max_cost="9", references=q["references"])
            return video.run(self.root, q, a, api)

        with patch.dict(os.environ, {"ARK_API_KEY": "stub"}):
            with self.assertRaises(ValueError):
                submit(["job_02"], 2)
            submit(None, 1)
            v1 = edit.render(edit.from_generation(self.root, {}), self.out)
            submit(["job_02"], 2)
            with self.assertRaisesRegex(ValueError, "choose"):
                edit.from_generation(self.root, {})
            v2 = edit.render(edit.from_generation(self.root, {"job_02": 2}), self.root / "edit2")
        self.assertEqual(api.submit.call_count, 3)
        self.assertEqual(v1["clips"][0], v2["clips"][0])
        self.assertNotEqual(v1["clips"][1]["sha256"], v2["clips"][1]["sha256"])
        self.assertEqual(v1["sha256"], edit.sha(self.out / "final.mp4"))
        self.assertNotEqual(v1["sha256"], v2["sha256"])
        Path(v2["clips"][1]["path"]).write_bytes(b"changed")
        with self.assertRaises(ValueError):
            edit.from_generation(self.root, {"job_02": 2})

    def test_trim_scans_only_retained_media_in_local_time(self):
        source = self.root / "handle.mp4"
        ff(
            "-f",
            "lavfi",
            "-i",
            "color=red:s=160x90:r=30:d=1.5",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=880:duration=1.5",
            "-vf",
            "drawbox=color=black:t=fill:enable='gte(t,1)'",
            "-af",
            "volume=0:enable='gte(t,0.6)'",
            source,
        )
        self.plan["clips"][1].update(path=str(source), trim_start=0.5)
        report = edit.render(self.plan, self.out)
        quality = json.loads((self.out / "quality.json").read_text())
        for scope in ["source", "final"]:
            black = next(x for x in quality["findings"] if x["scope"] == scope and x["kind"] == "black")
            self.assertAlmostEqual(black["start"], 1.5, delta=0.05)
            self.assertAlmostEqual(black["end"], 2, delta=0.05)
        self.assertEqual(report["editorial_review"], "pending")

    def test_black_interval_at_trim_boundary(self):
        from tools.video_quality import scan

        movie = self.root / "boundary.mp4"
        ff(
            "-f",
            "lavfi",
            "-i",
            "color=red:s=160x90:r=30:d=2",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=880:duration=2",
            "-vf",
            "drawbox=color=black:t=fill:enable='between(t,0.5,0.99)'",
            movie,
        )
        black = next(x for x in scan(movie, 0.5, 1) if x[0] == "black")
        self.assertAlmostEqual(black[1], 0, delta=0.04)
        self.assertAlmostEqual(black[2], 0.5, delta=0.04)

    def test_both_http_protocols_with_real_download_and_resume(self):
        import io
        import os
        from unittest.mock import patch

        from tools import video_execute as video
        from tools import video_provider

        production(self.root)
        for model, job, seconds, created, content in [
            ("minimax-h3", "job_01", 10, {"task_id": "h3"}, {"url": "https://cdn.example/a.mp4"}),
            ("seedance", "job_02", 8, {"id": "ark"}, {"video_url": "https://cdn.example/b.mp4"}),
        ]:
            with self.subTest(model=model):
                q = video.quote(self.root, model, "0.5", "USD", "test", [job])
                approval = dict(
                    quote_sha256=q["sha256"], currency="USD", max_cost="5", references=q["references"]
                )
                remote = next(iter(created.values()))

                def response(status, remote=remote, content=content, model=model):
                    payload = {"id": remote, "status": status, "content": content}
                    if model == "minimax-h3":
                        payload = {"task": payload}
                    return io.BytesIO(json.dumps(payload).encode())

                clip = make(self.root / (model + ".mp4"), seconds)
                with (
                    patch.dict(os.environ, {"ARK_API_KEY": "test", "MINIMAX_API_KEY": "test"}),
                    patch(
                        "tools.video_provider.socket.getaddrinfo",
                        return_value=[(None, None, None, None, ("93.184.216.34", 443))],
                    ),
                    patch("tools.video_provider.build_opener") as opener,
                ):
                    http = opener.return_value.open
                    http.side_effect = [
                        io.BytesIO(json.dumps(created).encode()),
                        response("queued"),
                        response("succeeded"),
                        io.BytesIO(clip.read_bytes()),
                    ]
                    self.assertEqual(
                        video.run(self.root, q, approval, video_provider, polls=1)[job], "queued"
                    )
                    self.assertEqual(
                        video.run(self.root, q, approval, video_provider, polls=1, resume=True)[job],
                        "downloaded",
                    )
                    self.assertEqual(
                        [x.args[0].get_method() for x in http.call_args_list], ["POST", "GET", "GET", "GET"]
                    )
                    self.assertNotIn("Authorization", http.call_args.args[0].headers)
                    self.assertEqual(
                        video.sha(video.folder(self.root, job, 1) / "clip.mp4"), video.sha(clip)
                    )
        self.assertEqual(edit.render(edit.from_generation(self.root, {}), self.out)["seconds"], 18)


class DetectorLogs(unittest.TestCase):
    def test_detects_both_ffmpeg_log_prefixes(self):
        from unittest.mock import patch

        from tools.video_quality import scan

        for black, silence in [("blackdetect", "silencedetect"),
                               ("Parsed_blackdetect_2", "Parsed_silencedetect_2")]:
            with self.subTest(prefix=black), patch("tools.video_quality.subprocess.run") as run:
                run.return_value.returncode = 0
                run.return_value.stderr = (
                    "    comment: black_start:0 black_end:5\n"
                    f"[{black} @ 0xabc] black_start:0.2 black_end:0.9 black_duration:0.7\n"
                    f"[{silence} @ 0xabc] silence_start: 1\n"
                    f"[{silence} @ 0xabc] silence_end: 2 | silence_duration: 1\n"
                )
                self.assertEqual(scan(Path("test.mp4"), 0, 5),
                                 [("black", .2, .9), ("silence", 1, 2)])
