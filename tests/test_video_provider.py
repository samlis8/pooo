import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.adapters import adapt
from tools.video_provider import VideoProviderError, download, query, submit


class Response:
    def __init__(self, payload):
        self.payload = payload

    def read(self, size=-1):
        if isinstance(self.payload, bytes):
            if size < 0:
                value, self.payload = self.payload, b""
                return value
            value, self.payload = self.payload[:size], self.payload[size:]
            return value
        return json.dumps(self.payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False


class Opener:
    def __init__(self, response):
        self.response = response
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        return self.response


class VideoProviderTests(unittest.TestCase):
    def setUp(self):
        job = {
            "id": "job_01",
            "shot_ids": ["shot_01"],
            "mode": "text_to_video",
            "prompt": "山风吹过石村。",
            "duration_seconds": 4,
            "aspect_ratio": "9:16",
            "reference_images": [],
            "attempts": [],
        }
        self.minimax = adapt(job, "minimax-h3")
        self.seedance = adapt(job, "seedance")
        self.replicate = adapt(job, "replicate-seedance-2.0")

    def test_submit_uses_provider_request_and_returns_task_id(self):
        cases = ((self.replicate, {"id": "abc"}, "abc"), (self.minimax, {"task_id": "h3-1"}, "h3-1"), (self.seedance, {"id": "seed-1"}, "seed-1"))
        for request, response, expected in cases:
            with (
                self.subTest(provider=request["provider"]),
                patch(
                    "tools.video_provider.build_opener", return_value=Opener(Response(response))
                ) as build,
                patch(
                    "tools.video_provider.socket.getaddrinfo",
                    return_value=[(None, None, None, None, ("93.184.216.34", 443))],
                ),
            ):
                self.assertEqual(submit(request, "secret-token"), expected)
                sent = build.return_value.requests[0]
                self.assertEqual(sent.full_url, request["url"])
                self.assertEqual(sent.get_method(), "POST")
                self.assertEqual(sent.headers["Authorization"], "Bearer secret-token")
                self.assertEqual(json.loads(sent.data), request["body"])

    def test_replicate_polling_and_output(self):
        statuses = {"starting": "queued", "processing": "running", "failed": "failed",
                    "canceled": "cancelled", "aborted": "expired", "succeeded": "succeeded"}
        url = "https://replicate.delivery/example/video.mp4"
        for status, expected in statuses.items():
            opener = Opener(Response(dict(id="abc", status=status, output=url)))
            with patch("tools.video_provider.build_opener", return_value=opener), patch(
                "tools.video_provider.socket.getaddrinfo", return_value=[(None,)*4+(("93.184.216.34",443),)]
            ):
                self.assertEqual(query(self.replicate, "test", "abc"),
                                 (expected, url if status == "succeeded" else None))
                self.assertEqual(opener.requests[0].full_url, "https://api.replicate.com/v1/predictions/abc")
                self.assertEqual(opener.requests[0].get_method(), "GET")

    def test_replicate_rejects_changed_endpoint_and_unknown_status(self):
        with patch("tools.video_provider.build_opener") as opener:
            with self.assertRaises(VideoProviderError):
                submit(dict(self.replicate, url="https://api.replicate.com/v1/other"), "test")
            with self.assertRaises(VideoProviderError):
                query(self.replicate, "test", "../abc")
            opener.assert_not_called()
        other = Response(dict(id="abc", status="processing", model="alibaba/qwen-image-3-pro"))
        with patch("tools.video_provider.build_opener", return_value=Opener(other)), self.assertRaises(VideoProviderError):
            query(self.replicate, "test", "abc")
        for status, output in [("pending", None), ("succeeded", None), ("succeeded", "http://localhost")]:
            with patch("tools.video_provider.build_opener", return_value=Opener(
                    Response(dict(id="abc", status=status, output=output)))), self.assertRaises(VideoProviderError):
                query(self.replicate, "test", "abc")

    def test_query_normalizes_both_provider_responses(self):
        cases = (
            (
                self.minimax,
                {
                    "task": {
                        "id": "h3-1",
                        "status": "succeeded",
                        "content": {"url": "https://cdn.example/video.mp4"},
                    }
                },
            ),
            (
                self.seedance,
                {
                    "id": "seed-1",
                    "status": "succeeded",
                    "content": {"video_url": "https://cdn.example/seed.mp4"},
                },
            ),
        )
        for request, response in cases:
            with (
                self.subTest(provider=request["provider"]),
                patch(
                    "tools.video_provider.build_opener", return_value=Opener(Response(response))
                ) as build,
                patch(
                    "tools.video_provider.socket.getaddrinfo",
                    return_value=[(None, None, None, None, ("93.184.216.34", 443))],
                ),
            ):
                status, url = query(
                    request, "secret-token", "h3-1" if request is self.minimax else "seed-1"
                )
                self.assertEqual(status, response.get("task", response)["status"])
                content = response.get("task", response).get("content", {})
                self.assertEqual(url, content.get("url", content.get("video_url")))
                remote = response.get("task", response)["id"]
                self.assertEqual(
                    build.return_value.requests[0].full_url,
                    request["query_url_template"].format(task_id=remote),
                )

    def test_terminal_provider_status_is_safe_and_never_posts_again(self):
        with patch(
            "tools.video_provider.build_opener",
            return_value=Opener(
                Response({"task": {"id": "h3-1", "status": "failed", "error": {"message": "secret-token"}}})
            ),
        ) as build:
            self.assertEqual(query(self.minimax, "secret-token", "h3-1"), ("failed", None))
        self.assertEqual(build.return_value.requests[0].get_method(), "GET")

    def test_query_rejects_a_different_remote_task(self):
        with patch(
            "tools.video_provider.build_opener",
            return_value=Opener(Response({"task": {"id": "other", "status": "running"}})),
        ):
            with self.assertRaisesRegex(VideoProviderError, "different task"):
                query(self.minimax, "secret-token", "h3-1")

    def test_download_rejects_non_https_and_keeps_partial_file_private(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "video.mp4"
            with self.assertRaisesRegex(VideoProviderError, "HTTPS"):
                download("http://example.test/video.mp4", target)
            self.assertFalse(target.exists())

            opener = Opener(Response(b"video-bytes"))
            with (
                patch(
                    "tools.video_provider.socket.getaddrinfo",
                    return_value=[(None, None, None, None, ("93.184.216.34", 443))],
                ),
                patch("tools.video_provider.build_opener", return_value=opener),
            ):
                download("https://cdn.example/video.mp4", target)
            self.assertEqual(target.read_bytes(), b"video-bytes")
            self.assertEqual(list(Path(directory).iterdir()), [target])
            self.assertNotIn("Authorization", opener.requests[0].headers)

    def test_download_rejects_private_literal_host(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(VideoProviderError, "unsafe"):
                download("https://127.0.0.1/video.mp4", Path(directory) / "video.mp4")


if __name__ == "__main__":
    unittest.main()
