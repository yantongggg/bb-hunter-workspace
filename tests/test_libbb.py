#!/usr/bin/env python3
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ingest_surface
import libbb
import run_cases


class JsonAtTests(unittest.TestCase):
    sample = {"data": {"id": "abc", "items": [{"n": 1}, {"n": 2}]}, "errors": []}

    def test_dotted(self):
        self.assertEqual(libbb.json_at(self.sample, "data.id"), "abc")

    def test_index(self):
        self.assertEqual(libbb.json_at(self.sample, "data.items[1].n"), 2)

    def test_missing(self):
        with self.assertRaises(KeyError):
            libbb.json_at(self.sample, "data.secret")


class AssertTests(unittest.TestCase):
    def test_json_absent_and_status(self):
        body = json.dumps({"data": {"id": "1"}})
        checks = libbb.evaluate_assert(
            {"status": [403, 404], "json_absent": ["data.api_key"], "json_exists": ["data.id"]},
            404,
            body,
        )
        self.assertTrue(all(checks.values()))

    def test_status_fail(self):
        checks = libbb.evaluate_assert({"status": 401}, 200, "{}")
        self.assertFalse(checks["status"])


class PathTests(unittest.TestCase):
    def test_relative_ok(self):
        libbb.check_path("/api/v1/me")

    def test_query_with_https_literal(self):
        libbb.check_path("/oauth/authorize?redirect_uri=https://example.invalid/cb")

    def test_reject_host(self):
        with self.assertRaises(ValueError):
            libbb.check_path("https://evil.example/api")
        with self.assertRaises(ValueError):
            libbb.check_path("//evil.example/api")
        with self.assertRaises(ValueError):
            libbb.require_https_base("http://example.com")

    def test_lab_base(self):
        libbb.require_base("http://127.0.0.1:8471", lab=True)
        with self.assertRaises(ValueError):
            libbb.require_base("http://127.0.0.1:8471", lab=False)

    def test_extract_scalar(self):
        bucket = {}
        meta = libbb.extract_into('{"data":[{"id":"abc"}]}', {"OWN_ID": "data[0].id"}, bucket)
        self.assertEqual(bucket["OWN_ID"], "abc")
        self.assertTrue(meta["OWN_ID"]["exists"])


class InterpolateTests(unittest.TestCase):
    def test_extra_and_env(self):
        os.environ["BB_TMP_TOKEN"] = "tok"
        try:
            self.assertEqual(libbb.interpolate("Bearer ${BB_TMP_TOKEN}/${OWN_ID}", {"OWN_ID": "99"}), "Bearer tok/99")
        finally:
            del os.environ["BB_TMP_TOKEN"]


class IngestTests(unittest.TestCase):
    def test_js_paths_without_secrets(self):
        text = "fetch('/api/v1/users/${userId}'); const k = 'AKIAIOSFODNN7EXAMPLE';"
        found = ingest_surface.scan_text(text, "app.js")
        self.assertIn("/api/v1/users/${userId}", found["paths"])
        self.assertEqual(found["secret_kinds"][0]["kind"], "aws_access_key_id")
        blob = json.dumps(found)
        self.assertNotIn("AKIAIOSFODNN7EXAMPLE", blob)

    def test_minified_route_constants_are_joined_with_service_prefixes(self):
        text = (
            'og="identity/",ig="workshop/",sg={'
            'LOGIN:"api/auth/login",BUY_PRODUCT:"api/shop/orders",'
            'ORDER:"api/shop/orders/<orderId>"};'
            'const a=og+sg.LOGIN,b=ig+sg.BUY_PRODUCT,c=ig+sg.ORDER;'
            'fetch(a,{method:"POST"});fetch(b,{method:"POST"});fetch(c)'
        )
        found = ingest_surface.scan_text(text, "minified.js")
        self.assertIn("/identity/api/auth/login", found["paths"])
        self.assertIn("/workshop/api/shop/orders", found["paths"])
        self.assertIn("/workshop/api/shop/orders/<orderId>", found["paths"])

    def test_openapi(self):
        tmp = Path("/tmp/bb-hunter-openapi-test.json")
        tmp.write_text(
            json.dumps({"openapi": "3.0.0", "paths": {"/api/orders/{id}": {"get": {}, "delete": {}}}}),
            encoding="utf-8",
        )
        data = ingest_surface.ingest_openapi(tmp)
        tmp.unlink()
        self.assertEqual(data["methods"]["/api/orders/{id}"], ["DELETE", "GET"])


class DryRunTests(unittest.TestCase):
    def test_superbank_dry_run(self):
        items = list(
            run_cases.cases_at(
                Path(__file__).resolve().parents[1] / "platforms" / "yeswehack" / "superbank" / "cases",
                None,
            )
        )
        self.assertTrue(items)

    def test_case_library_parses(self):
        library = Path(__file__).resolve().parents[1] / "templates" / "case-library"
        files = list(library.glob("*.json"))
        self.assertGreaterEqual(len(files), 18)
        for fp in files:
            data = json.loads(fp.read_text(encoding="utf-8"))
            for step in libbb.steps_of(data):
                libbb.check_path(str(step["request"]["path"]))
                self.assertIn(str(step["request"]["method"]).upper(), libbb.METHODS)


if __name__ == "__main__":
    unittest.main()
