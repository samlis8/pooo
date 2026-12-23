import base64
import shutil
import subprocess
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from tools import reference_transport as transport
from tools import asset_plan, video_execute as video


def production(root):
    bundle = json.loads((Path(__file__).parents[1] / "examples/lantern-flf.json").read_text())
    track = {"jobs": []}
    t = 0
    for job in bundle["generation"]["jobs"]:
        job["prompt"] += "\n【原生音画】仅环境声"
        end = t + job["duration_seconds"]
        track["jobs"].append(dict(job_id=job["id"], start=t, end=end, dialogue=[]))
        t = end
    publish(root, bundle, track)
    return bundle, track


def publish(root, bundle, track, choice="existing"):
    hashes = {}
    for key, data in [("output", bundle), ("native-track", track),
                      ("asset-plan", asset_plan.build(bundle, choice))]:
        path = root / (key + ".json")
        path.write_text(json.dumps(data))
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
    (root / "delivery-check.json").write_text(
        json.dumps(dict(stage="generation", status="ready", readback=True, sha256=hashes))
    )


class Jobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bundle, self.track = production(self.root)
        self.api = Mock()
        self.api.submit.return_value = "remote1"
        self.api.query.return_value = ("running", None)
        env = patch.dict(
            os.environ,
            {"ARK_API_KEY": "test-secret", "HOME": tmp.name, "USERPROFILE": tmp.name},
            clear=False,
        )
        env.start()
        self.addCleanup(env.stop)
        self.q = video.quote(self.root, "seedance", "0.12", "CNY", "account", ["job_01"])
        self.approval = dict(
            quote_sha256=self.q["sha256"], max_cost="1.20", currency="CNY", references=self.q["references"]
        )

    def run_job(self, **kwargs):
        return video.run(self.root, self.q, self.approval, self.api, polls=1, **kwargs)

    def local_quote(self):
        if not shutil.which("ffmpeg"):
            self.skipTest("FFmpeg required")
        self.png = subprocess.check_output(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
            "color=blue:s=320x320", "-frames:v", "1", "-threads", "1", "-f", "image2pipe", "-c:v", "png", "-"])
        self.ref = transport.PREFIX + hashlib.sha256(self.png).hexdigest()
        transport.stage(self.root, self.ref, self.png)
        self.bundle = json.loads(json.dumps(self.bundle).replace("https://example.com/A.png", self.ref))
        publish(self.root, self.bundle, self.track)
        self.q = video.quote(self.root, "seedance", "0.12", "CNY", "account", ["job_01"])
        self.approval.update(quote_sha256=self.q["sha256"], references=self.q["references"])

    def test_replicate_usd_approval_inline_resume_and_provider_isolation(self):
        self.local_quote()
        with self.assertRaisesRegex(ValueError, "USD"):
            video.quote(self.root, transport.REPLICATE, "0.18", "CNY", "test", ["job_01"])
        self.q = video.quote(self.root, transport.REPLICATE, "0.18", "USD", "test", ["job_01"])
        self.assertEqual(self.q["total"], "1.80")
        self.assertNotIn(transport.DATA, json.dumps(self.q))
        with self.assertRaisesRegex(ValueError, "approval"):
            self.run_job()
        self.approval.update(quote_sha256=self.q["sha256"], currency="USD", max_cost="1.80")
        with patch.dict(os.environ, {"REPLICATE_API_TOKEN": ""}), self.assertRaisesRegex(
            ValueError, "REPLICATE_API_TOKEN"
        ):
            self.run_job()
        self.api.submit.assert_not_called()
        with patch.dict(os.environ, {"REPLICATE_API_TOKEN": "shared-key"}):
            self.run_job()
            sent, token = self.api.submit.call_args.args
            self.assertEqual(token, "shared-key")
            params = sent["body"]["input"]
            self.assertEqual(params["image"], transport.DATA + base64.b64encode(self.png).decode())
            self.assertEqual(params["last_frame_image"], "https://example.com/B.png")
            self.assertTrue(params["generate_audio"])
            transport.path(self.root, self.ref).unlink()
            self.run_job(resume=True)
        self.api.submit.assert_called_once()
        self.assertFalse((self.root / ".pooo").exists())

    def test_replicate_http_recovery_download_without_second_post(self):
        import io
        from tools import video_provider

        quote = video.quote(self.root, transport.REPLICATE, "0.18", "USD", "test", ["job_01"])
        approval = dict(quote_sha256=quote["sha256"], currency="USD", max_cost="1.80",
                        references=quote["references"])
        with (patch.dict(os.environ, {"REPLICATE_API_TOKEN": "shared-test"}),
              patch.object(video_provider, "build_opener") as opener,
              patch.object(video, "probe", return_value={"width": 720, "height": 1280})):
            http = opener.return_value.open
            http.side_effect = [
                io.BytesIO(b'{"id":"p1"}'),
                io.BytesIO(b'{"id":"p1","status":"processing"}'),
                io.BytesIO(b'{"id":"p1","status":"succeeded","output":"https://93.184.216.34/test.mp4"}'),
                io.BytesIO(b"mock clip"),
            ]
            for resume, expected in [(False, "running"), (True, "downloaded")]:
                result = video.run(self.root, quote, approval, video_provider, polls=1, resume=resume)
                self.assertEqual(result["job_01"], expected)
            requests = [c.args[0] for c in http.call_args_list]
            self.assertEqual([r.get_method() for r in requests], ["POST", "GET", "GET", "GET"])
            self.assertNotIn("Authorization", requests[-1].headers)

    def test_replicate_reference_transport_order(self):
        self.local_quote()
        refs = ["https://example.com/B.png", self.ref]
        job = dict(self.bundle["generation"]["jobs"][0], image_role="reference_image", reference_images=refs)
        req = video.adapters.adapt_native(job, transport.REPLICATE)
        params = transport.prepare(self.root, req, encode=True)["body"]["input"]
        self.assertEqual(params["reference_images"], [refs[0], transport.DATA + base64.b64encode(self.png).decode()])
        self.assertEqual(req["body"]["input"]["reference_images"], refs)
        self.assertNotIn("image", params)

    def test_inline_only_at_submission_and_resume_without_png(self):
        self.local_quote()
        self.assertEqual(self.q["references"], [self.ref, "https://example.com/B.png"])
        self.assertNotIn(transport.DATA, json.dumps(self.q))
        self.run_job()
        body = self.api.submit.call_args.args[0]["body"]
        first, last = body["content"][1:]
        self.assertEqual(first["role"], "first_frame")
        self.assertEqual(first["image_url"]["url"], transport.DATA + base64.b64encode(self.png).decode())
        self.assertEqual(last["image_url"]["url"], "https://example.com/B.png")
        transport.path(self.root, self.ref).unlink()
        self.run_job(resume=True)
        self.api.submit.assert_called_once()
        for file in self.root.rglob("*.json"):
            self.assertNotIn(transport.DATA, file.read_text())

    def test_local_changed_budget_and_size_fail_before_claim(self):
        self.local_quote()
        with patch.object(transport, "MAX_BODY", 256), self.assertRaisesRegex(ValueError, "64 MB"):
            self.run_job()
        with patch.dict(self.approval, max_cost="0.01"), self.assertRaisesRegex(ValueError, "approval"):
            self.run_job()
        with patch.dict(self.approval, references=[]), self.assertRaisesRegex(ValueError, "approval"):
            self.run_job()
        transport.path(self.root, self.ref).write_bytes(self.png + b"x")
        with self.assertRaisesRegex(ValueError, "changed"):
            self.run_job()
        self.assertFalse(video.folder(self.root, "job_01", 1).exists())
        self.api.submit.assert_not_called()

    def test_four_reference_images_keep_order_and_roles(self):
        self.local_quote()
        job = self.bundle["generation"]["jobs"][0]
        refs = [self.ref, "https://example.com/B.png", self.ref, self.ref]
        job.update(image_role="reference_image", reference_images=refs)
        req = video.adapters.adapt_native(job, "seedance")
        wire = transport.prepare(self.root, req, encode=True)
        parts = wire["body"]["content"][1:]
        self.assertEqual([p["role"] for p in parts], ["reference_image"] * 4)
        self.assertEqual([p["image_url"]["url"].startswith(transport.DATA) for p in parts],
                         [True, False, True, True])
        with self.assertRaisesRegex(ValueError, "Seedance"):
            video.adapters.adapt_native(job, "minimax-h3")
        for invalid in [[self.ref]*10, ["pooo-png:../test"], ["data:image/png;base64,YWJj"]]:
            with self.assertRaises(ValueError):
                video.adapters.adapt_native(dict(job, reference_images=invalid), "seedance")

    def test_route_change_invalidates_approval_even_with_identical_urls(self):
        publish(self.root, self.bundle, self.track, "mixed")
        with self.assertRaisesRegex(ValueError, "quote or approval mismatch"):
            self.run_job()
        self.api.submit.assert_not_called()

    def test_preview_and_tampered_plan_never_submit(self):
        publish(self.root, self.bundle, self.track, "preview")
        with self.assertRaisesRegex(ValueError, "asset"):
            self.run_job()
        (self.root / "asset-plan.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "asset"):
            self.run_job()
        self.api.submit.assert_not_called()

    def test_legacy_quote_without_plan_can_resume(self):
        self.q.pop("asset_plan_sha256")
        self.q.pop("sha256")
        self.q["sha256"] = video.digest(self.q)
        self.approval["quote_sha256"] = self.q["sha256"]
        folder = video.folder(self.root, "job_01", 1)
        folder.mkdir(parents=True)
        video.record(folder / "state.json", {}, quote=self.q["sha256"], job_id="job_01",
                     task_id="previous", status="running", take=1, production=self.q["production"])
        self.assertEqual(self.run_job(resume=True)["job_01"], "running")
        self.api.submit.assert_not_called()

    def test_resume_does_not_require_new_asset_decision(self):
        self.run_job()
        (self.root / "asset-plan.json").unlink()
        path = self.root / "delivery-check.json"
        receipt = video.read(path)
        del receipt["sha256"]["asset-plan"]
        path.write_text(json.dumps(receipt))
        with self.assertRaisesRegex(ValueError, "asset"):
            self.run_job()
        self.assertEqual(self.run_job(resume=True)["job_01"], "running")
        self.assertEqual(self.api.submit.call_count, 1)

    def test_quote_and_guard(self):
        self.assertEqual(self.q["total"], "1.20")
        for field, value in [
            ("max_cost", "1.19"),
            ("currency", "USD"),
            ("max_cost", "NaN"),
            ("quote_sha256", "bad"),
            ("references", []),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                video.run(self.root, self.q, {**self.approval, field: value}, self.api)
        self.q["total"] = "0.01"
        with self.assertRaises(ValueError):
            self.run_job()
        self.api.submit.assert_not_called()

    def test_reject_stale_missing_key_unknown_or_duplicate(self):
        for ids in [["bad"], ["job_01", "job_01"]]:
            with self.assertRaises(ValueError):
                video.quote(self.root, "seedance", "1", "USD", "test", ids)
        with patch.dict(os.environ, {"ARK_API_KEY": ""}), self.assertRaises(ValueError):
            self.run_job()
        (self.root / "output.json").write_text("{}")
        with self.assertRaises(ValueError):
            self.run_job()
        self.api.submit.assert_not_called()

    def test_timeout_resume_and_terminal_failure(self):
        self.assertEqual(self.run_job()["job_01"], "running")
        self.api.query.return_value = ("failed", None)
        self.assertEqual(self.run_job(resume=True)["job_01"], "failed")
        self.assertEqual(self.run_job()["job_01"], "failed")
        self.assertEqual(self.api.submit.call_count, 1)
        self.assertEqual(self.api.query.call_args.args[-1], "remote1")

    def test_lost_response_never_reposts(self):
        self.api.submit.side_effect = ValueError("interrupted")
        with self.assertRaises(ValueError):
            self.run_job()
        with self.assertRaises(ValueError):
            self.run_job()
        self.assertEqual(self.api.submit.call_count, 1)
        self.assertNotIn("test-secret", "".join(f.read_text() for f in self.root.rglob("*.json")))

    def test_resume_never_creates_and_competing_submission(self):
        with self.assertRaises(ValueError):
            self.run_job(resume=True)

        def submit(*args):
            with self.assertRaises(ValueError):
                self.run_job()
            return "remote1"

        self.api.submit.side_effect = submit
        self.run_job()
        self.assertEqual(self.api.submit.call_count, 1)

    def test_failed_download_reuses_task(self):
        self.api.query.return_value = ("succeeded", "https://cdn.example/movie")
        self.api.download.side_effect = ValueError("interrupted")
        for resume in [False, True]:
            with self.assertRaises(ValueError):
                self.run_job(resume=resume)
        self.assertEqual(self.api.submit.call_count, 1)
        self.assertEqual(self.api.download.call_count, 2)
        self.assertFalse(list(self.root.rglob("clip.mp4")))

    def test_retake_cannot_bypass_pending_or_original_approval(self):
        self.run_job()
        with self.assertRaises(ValueError):
            video.quote(self.root, "seedance", "0.12", "CNY", "account", ["job_01"], 2)
        self.api.query.return_value = ("failed", None)
        self.run_job(resume=True)
        newer = video.quote(self.root, "seedance", "0.12", "CNY", "account", ["job_01"], 2)
        with self.assertRaises(ValueError):
            video.run(self.root, newer, self.approval, self.api, polls=1)
        self.assertEqual(self.api.submit.call_count, 1)

    def test_recovery_after_unknown_submit_with_known_remote_id(self):
        self.api.submit.side_effect = ValueError("lost")
        with self.assertRaises(ValueError):
            self.run_job()
        self.assertEqual(self.run_job(resume=True, recover=("job_01", "remote1"))["job_01"], "running")
        with self.assertRaises(ValueError):
            self.run_job(resume=True, recover=("job_01", "different"))
        self.assertEqual(self.api.submit.call_count, 1)

    def test_prior_conflict_is_checked_before_batch(self):
        self.q = video.quote(self.root, "seedance", "0.12", "CNY", "account", ["job_02"])
        self.approval.update(quote_sha256=self.q["sha256"], references=self.q["references"])
        self.run_job()
        self.q = video.quote(self.root, "seedance", "0.12", "CNY", "account")
        self.approval.update(quote_sha256=self.q["sha256"], references=self.q["references"], max_cost="5")
        with self.assertRaises(ValueError):
            self.run_job()
        self.assertEqual(self.api.submit.call_count, 1)

    def test_corrupt_media_can_be_retrieved_without_second_charge(self):
        self.api.query.return_value = ("succeeded", "cdn")
        self.api.download.side_effect = lambda url, path: path.write_bytes(b"not an MP4")
        with self.assertRaises(ValueError):
            self.run_job()
        state = video.read(video.folder(self.root, "job_01", 1) / "state.json")
        self.assertEqual(state["status"], "invalid_media")
        with self.assertRaises(ValueError):
            self.run_job(resume=True)
        self.assertEqual(self.api.submit.call_count, 1)

    def test_approval_cannot_be_replayed_on_a_fresh_copy(self):
        other = self.root / "fresh"
        other.mkdir()
        production(other)
        with self.assertRaises(ValueError):
            video.run(other, self.q, self.approval, self.api, polls=1)
        self.api.submit.assert_not_called()

    def test_pending_bad_selection_never_authorizes_first_take(self):
        for rate in ["-1", "0", "Infinity", "1e-10", ""]:
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                video.quote(self.root, "seedance", rate, "CNY", "account")
        self.q["jobs"][0]["request"]["url"] = "https://example.org/"
        with self.assertRaises(ValueError):
            self.run_job()
        self.api.submit.assert_not_called()

    def test_known_rejection_is_recorded_and_requote_is_required(self):
        from urllib.error import HTTPError

        from tools import video_provider

        rejected = HTTPError("https://example.test", 401, "test-secret", None, None)
        with patch("tools.video_provider.build_opener") as opener:
            opener.return_value.open.side_effect = rejected
            with self.assertRaisesRegex(ValueError, "401") as error:
                video.run(self.root, self.q, self.approval, video_provider, polls=1)
            self.assertNotIn("test-secret", str(error.exception))
            self.assertEqual(self.run_job()["job_01"], "failed")
            self.assertEqual(opener.return_value.open.call_count, 1)
        self.api.submit.assert_not_called()
        video.quote(self.root, "seedance", "0.12", "CNY", "account", ["job_01"], 2)

    def test_file_key_and_preference(self):
        from tools import pooo_config

        with patch.dict(os.environ, {"ARK_API_KEY": ""}):
            pooo_config.select("video", "seedance")
            (self.root / ".pooo" / ".env").write_text("ARK_API_KEY=secure-local-key")
            self.assertEqual(
                video.quote(self.root, None, "0.12", "CNY", "account", ["job_01"])["jobs"], self.q["jobs"]
            )
            self.run_job()
            self.assertEqual(self.api.submit.call_args.args[1], "secure-local-key")
            self.assertNotIn("secure-local-key", "".join(f.read_text() for f in self.root.rglob("*.json")))

    def test_default_change_blocks_new_submissions_but_allows_resume(self):
        from tools import pooo_config

        pooo_config.select("video", "seedance")
        self.q = video.quote(self.root, None, "0.12", "CNY", "account", ["job_01"])
        self.approval["quote_sha256"] = self.q["sha256"]
        pooo_config.select("video", "minimax-h3")
        with self.assertRaises(ValueError):
            self.run_job()
        self.api.submit.assert_not_called()
        pooo_config.select("video", "seedance")
        self.run_job()
        pooo_config.select("video", "minimax-h3")
        self.assertEqual(self.run_job(resume=True)["job_01"], "running")
        self.assertEqual(self.api.submit.call_count, 1)
