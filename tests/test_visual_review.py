"""Capture validation, secret scanning, ntfy privacy and the review dashboard's request handling."""
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from bbintel import core, review_queue, review_server
from bbintel.visual_evidence import add_visual, inspect_capture, verify_visual


def png(width=800, height=600, size=4096):
    return b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + width.to_bytes(4, "big") + height.to_bytes(4, "big") + b"\0" * size


class CaptureValidationTests(unittest.TestCase):
    def check(self, name, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / name
            path.write_bytes(data)
            return inspect_capture(path)

    def test_accepts_real_looking_capture(self):
        self.assertEqual(self.check("a.png", png())["kind"], "screenshot")
        self.assertEqual(self.check("a.mp4", b"\0\0\0\x18ftypmp42" + b"\0" * 30000)["kind"], "recording")

    def test_rejects_fake_small_or_mislabelled_files(self):
        for name, data in (("a.png", b"not a png" * 1000), ("a.png", png(size=10)), ("a.png", png(100, 100)),
                           ("a.mp4", b"\0\0\0\x18ftypmp42" + b"\0" * 100), ("a.txt", b"x" * 5000), ("a.mp4", png())):
            with self.subTest(name=name, size=len(data)), self.assertRaises(ValueError):
                self.check(name, data)

    def test_step_is_required_and_unreviewed_capture_does_not_verify(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(core, "ROOT", Path(tmp)):
            shot = Path(tmp) / "s.png"
            shot.write_bytes(png())
            with self.assertRaises(ValueError):
                add_visual("lab", "fixture-one", "H-001", shot, "")
            add_visual("lab", "fixture-one", "H-001", shot, "step 1")
            result = verify_visual("lab", "fixture-one", "H-001")
            self.assertFalse(result["ok"])
            self.assertTrue(any("redacted" in line for line in result["problems"]))
            self.assertFalse(verify_visual("lab", "fixture-one", "H-002")["ok"])


class SecretScanTests(unittest.TestCase):
    def test_detects_credentials_but_not_prose(self):
        self.assertIn("bearer token", review_queue.scan_for_secrets("curl -H 'Authorization: Bearer abcdefghijklmnop1234'"))
        self.assertIn("jwt", review_queue.scan_for_secrets("eyJhbGciOiJIUzI1.eyJzdWIiOiIxMjM0NTY3.SflKxwRJSMeKKF2QT4"))
        self.assertEqual(review_queue.scan_for_secrets("B can read A's order; token redacted."), [])


class NotifyTests(unittest.TestCase):
    def test_noop_without_topic(self):
        with patch.dict("os.environ", {}, clear=True):
            self.assertFalse(review_queue.notify_pending({"id": "F-001"})["sent"])

    def test_message_carries_only_id_and_link(self):
        sent = {}

        class Response:
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def fake_open(request, timeout):
            sent.update(url=request.full_url, body=request.data.decode(), headers=dict(request.header_items()))
            return Response()

        env = {"BB_NTFY_TOPIC": "my-topic", "BB_REVIEW_URL": "http://mac:8765/"}
        with patch.dict("os.environ", env, clear=True), patch("urllib.request.urlopen", fake_open):
            self.assertTrue(review_queue.notify_pending({"id": "F-007", "title": "secret program IDOR", "target": "vercel"})["sent"])
        self.assertEqual(sent["url"], "https://ntfy.sh/my-topic")
        self.assertEqual(sent["body"], "F-007 is ready for accept or drop.")
        self.assertNotIn("vercel", json.dumps(sent))
        self.assertEqual(sent["headers"]["Click"], "http://mac:8765/")


class DashboardRequestTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict("os.environ", {"BB_REVIEW_STATE_DIR": self.tmp.name})
        env.start()
        self.addCleanup(env.stop)
        review_server.Handler.token = review_server.load_token()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), review_server.Handler)
        self.host = f"127.0.0.1:{self.server.server_port}"
        review_server.Handler.allowed_hosts = {self.host}
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.token = review_server.Handler.token

    def request(self, path, method="GET", data=None, headers=None):
        req = urllib.request.Request(f"http://{self.host}{path}", data=data, method=method, headers=headers or {})
        opener = urllib.request.build_opener(type("NoRedirect", (urllib.request.HTTPRedirectHandler,), {"redirect_request": lambda *a: None}))
        try:
            return opener.open(req)
        except urllib.error.HTTPError as err:
            return err

    def test_requires_token_and_valid_host(self):
        self.assertEqual(self.request("/").code, 401)
        self.assertEqual(self.request("/?token=wrong").code, 401)
        self.assertEqual(self.request("/", headers={"Host": "evil.example"}).code, 403)
        redirect = self.request(f"/?token={self.token}")
        self.assertEqual(redirect.code, 303)
        self.assertIn("HttpOnly", redirect.headers["Set-Cookie"])
        page = self.request("/", headers={"Cookie": f"bb_review={self.token}"})
        self.assertEqual(page.code, 200)
        self.assertIn("Content-Security-Policy", page.headers)

    def test_decision_post_needs_cookie_and_same_origin(self):
        body = b"platform=lab&target=fixture-one&finding=F-001&decision=drop"
        cookie = {"Cookie": f"bb_review={self.token}"}
        self.assertEqual(self.request("/decide", "POST", body).code, 403)
        self.assertEqual(self.request("/decide", "POST", body, {**cookie, "Origin": "http://evil.example"}).code, 403)
        ok = self.request("/decide", "POST", body, {**cookie, "Origin": f"http://{self.host}"})
        self.assertEqual(ok.code, 200)
        self.assertIn("Not recorded", ok.read().decode())

    def test_media_rejects_traversal(self):
        cookie = {"Cookie": f"bb_review={self.token}"}
        self.assertEqual(self.request("/media/lab/fixture-one/V-001", headers=cookie).code, 404)
        self.assertEqual(self.request("/media/lab/..%2f..%2fetc/passwd", headers=cookie).code, 404)


if __name__ == "__main__":
    unittest.main()
