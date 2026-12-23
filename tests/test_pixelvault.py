import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools import pixelvault as vault


@unittest.skipUnless(shutil.which("ffmpeg"), "FFmpeg required")
class TemporaryHosting(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dest = self.root / "private"
        (self.root / "media").mkdir()
        self.png = self.root / "media/test.png"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=320x320",
                        "-threads", "1", "-frames:v", "1", str(self.png)], check=True)
        item = dict(id="test", status="candidate", role="image", file="media/test.png",
                    sha256=hashlib.sha256(self.png.read_bytes()).hexdigest())
        raw = json.dumps({"items": [item]}).encode()
        (self.root / "assets.json").write_bytes(raw)
        self.approval = dict(allow_public_pixelvault=True, images=["test"],
                             manifest_sha256=hashlib.sha256(raw).hexdigest())
        self.result = dict(id="anon_test", temporary=True, expires_in=2592000,
                           url="https://img.pixelvault.dev/test.png", delete_token="pv_del_test")

    @patch.object(vault, "fetch")
    def test_approved_upload_verify_and_cleanup(self, fetch):
        fetch.side_effect = [{"data": self.result}, self.png.read_bytes(), {"success": True}]
        vault.host(self.root, self.approval, self.dest)
        req = fetch.call_args_list[0].args[0]
        self.assertEqual(req.full_url, vault.API)
        self.assertIn(self.png.read_bytes(), req.data)
        self.assertNotIn(b"pv_del", req.data)
        selection = vault.read(self.dest / "selection.json")
        self.assertEqual(selection["approved"], {"test": self.result["url"]})
        self.assertNotIn("pv_del", json.dumps(selection))
        with self.assertRaises(FileExistsError):
            vault.host(self.root, self.approval, self.dest)
        vault.cleanup(self.dest)
        vault.cleanup(self.dest)
        self.assertEqual(fetch.call_count, 3)
        self.assertEqual(fetch.call_args.args[0].get_method(), "DELETE")
        self.assertNotIn("pv_del", (self.dest / "test.private.json").read_text())

    @patch.object(vault, "fetch")
    def test_no_implicit_or_partial_upload(self, fetch):
        for change in [dict(allow_public_pixelvault=False), dict(images=[]),
                       dict(manifest_sha256="stale"), dict(images=["test", "missing"])]:
            with self.assertRaises((ValueError, KeyError)):
                vault.host(self.root, dict(self.approval, **change), self.dest)
        self.png.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            vault.host(self.root, self.approval, self.dest)
        fetch.assert_not_called()

    @patch.object(vault, "fetch")
    def test_untrusted_download_host(self, fetch):
        fetch.return_value = {"data": dict(self.result, url="https://img.pixelvault.dev@other.example/a")}
        with self.assertRaisesRegex(ValueError, "host"):
            vault.host(self.root, self.approval, self.dest)
        fetch.assert_called_once()
        self.assertFalse((self.dest / "selection.json").exists())

    @patch.object(vault, "fetch")
    def test_corrupt_download_keeps_cleanup_receipt_only(self, fetch):
        fetch.side_effect = [{"data": self.result}, b"corrupt"]
        with self.assertRaisesRegex(ValueError, "differs"):
            vault.host(self.root, self.approval, self.dest)
        self.assertTrue((self.dest / "test.private.json").exists())
        self.assertFalse((self.dest / "selection.json").exists())
