import http.server
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).parent
sys.path.insert(0, str(SCRIPTS))

import burst_probe
import http_probe
import report as report_mod
import state as state_mod

requires_git = unittest.skipUnless(shutil.which("git"), "git is not installed")


class _TestAppHandler(http.server.BaseHTTPRequestHandler):
    redeemed_count = 0

    def log_message(self, format, *args):
        return

    def do_GET(self):
        origin = self.headers.get("Origin")
        if self.path == "/":
            self.send_response(200)
            self.send_header("Set-Cookie", "sid=supersecretvalue123456; HttpOnly; SameSite=Lax")
            self.send_header("X-Content-Type-Options", "nosniff")
            if origin:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Credentials", "true")
            self.end_headers()
            self.wfile.write(b"ok")
        elif self.path == "/openapi.json":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"openapi":"3.0.0"}')
        elif self.path == "/api/large-json":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            payload = {
                "token": "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyLWEifQ.sig987654",
                "items": [{"id": i, "pad": "x" * 60} for i in range(100)],
            }
            self.wfile.write(json.dumps(payload).encode("utf-8"))
        elif self.path == "/redirect-out":
            self.send_response(302)
            self.send_header("Location", "https://example.com/steal")
            self.end_headers()
        elif self.path == "/api/items/user-b":
            auth = self.headers.get("Authorization", "")
            if auth in ("Bearer token-user-a", "Bearer token-user-b"):
                # Intentional IDOR for test: user-a can read user-b's item
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"owner":"user-b","secret":"eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyLWIifQ.sig123456"}')
            else:
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b"unauthorized")
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"not found")

    def do_POST(self):
        if self.path == "/api/redeem":
            # Intentional race window without lock
            current = _TestAppHandler.redeemed_count
            time.sleep(0.03)
            if current == 0:
                _TestAppHandler.redeemed_count += 1
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"redeemed":true}')
            else:
                self.send_response(409)
                self.end_headers()
                self.wfile.write(b'{"error":"already redeemed"}')
        else:
            self.send_response(404)
            self.end_headers()


class HttpAndBurstProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _TestAppHandler)
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_local_host_allowlist(self):
        for ok in ("http://localhost:3000", "http://127.0.0.1:8080", "http://[::1]:5000"):
            http_probe.validate_local_url(ok)
        loopback = [(0, 0, 0, "", ("127.0.0.1", 80))]
        with mock.patch("http_probe.socket.getaddrinfo", return_value=loopback):
            http_probe.validate_local_url("http://app.test")
        lan = [(0, 0, 0, "", ("192.168.1.20", 80))]
        with mock.patch("http_probe.socket.getaddrinfo", return_value=lan):
            with self.assertRaises(ValueError):
                http_probe.validate_local_url("http://app.test")
        with self.assertRaises(ValueError):
            http_probe.validate_local_url("http://intranet.corp.local")
        for bad in ("https://example.com", "http://10.0.0.5:8000", "https://staging.company.io", "ftp://localhost"):
            with self.assertRaises(ValueError):
                http_probe.validate_local_url(bad)

    def test_baseline_cors_cookies_and_exposed_paths(self):
        res = http_probe.run_baseline(self.base_url)
        self.assertEqual(res["root_status"], 200)
        self.assertTrue(res["cors_probe"]["credentialed_reflection"])
        self.assertEqual(len(res["set_cookie_flags"]), 1)
        self.assertTrue(res["set_cookie_flags"][0]["httpOnly"])
        self.assertFalse(res["set_cookie_flags"][0]["secure"])
        exposed_paths = [p["path"] for p in res["exposed_paths"]]
        self.assertIn("/openapi.json", exposed_paths)

    def test_no_redirect_out_of_scope(self):
        res = http_probe.send_request(self.base_url, "GET", "/redirect-out")
        self.assertEqual(res["status"], 302)
        self.assertEqual(res["location"], "https://example.com/steal")

    def test_replay_detects_idor_and_redacts_jwt(self):
        spec = {
            "identities": {
                "unauth": {},
                "user_a": {"Authorization": "Bearer token-user-a"},
                "user_b": {"Authorization": "Bearer token-user-b"},
            },
            "requests": [
                {
                    "name": "Read user-b item",
                    "method": "GET",
                    "path": "/api/items/user-b",
                    "expected_allowed": ["user_b"],
                }
            ],
        }
        out = http_probe.run_replay(self.base_url, spec)
        item = out["results"][0]
        self.assertEqual(item["responses"]["unauth"]["status"], 401)
        self.assertEqual(item["responses"]["user_a"]["status"], 200)
        self.assertEqual(len(item["anomalies"]), 1)
        self.assertIn("user_a", item["anomalies"][0])
        self.assertIn("<REDACTED_JWT>", item["responses"]["user_a"]["body_preview"])
        self.assertNotIn("sig123456", item["responses"]["user_a"]["body_preview"])

    def test_send_json_encodes_and_parses_response(self):
        res = http_probe.send_json(self.base_url, "GET", "/openapi.json")
        self.assertEqual(res["status"], 200)
        self.assertEqual(res["json"], {"openapi": "3.0.0"})

    def test_send_json_parses_large_and_unredacted_body(self):
        res = http_probe.send_json(self.base_url, "GET", "/api/large-json")
        self.assertEqual(res["status"], 200)
        self.assertGreater(res["content_length"], 4096)
        self.assertIsInstance(res["json"], dict)
        self.assertEqual(len(res["json"]["items"]), 100)
        self.assertEqual(
            res["json"]["token"],
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJ1c2VyLWEifQ.sig987654",
        )
        self.assertIn("<REDACTED_JWT>", res["body_preview"])
        self.assertNotIn("sig987654", res["body_preview"])

    def test_burst_probe_detects_race_condition(self):
        _TestAppHandler.redeemed_count = 0
        out = burst_probe.run_burst(self.base_url, "POST", "/api/redeem", count=6)
        self.assertEqual(out["count"], 6)
        self.assertGreater(out["success_2xx"], 1)


class StateTests(unittest.TestCase):
    @requires_git
    def test_incremental_state_stored_in_git_dir_and_detects_shared_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(["git", "init", "-q", tmp], check=True)
            subprocess.run(["git", "-C", tmp, "config", "user.name", "test"], check=True)
            subprocess.run(["git", "-C", tmp, "config", "user.email", "t@test.local"], check=True)
            (root / "orders.py").write_text("v1\n", encoding="utf-8")
            (root / "auth_middleware.py").write_text("v1\n", encoding="utf-8")
            subprocess.run(["git", "-C", tmp, "add", "."], check=True)
            subprocess.run(["git", "-C", tmp, "commit", "-q", "-m", "init"], check=True)

            first = state_mod.diff_state(root)
            self.assertFalse(first["has_prior_state"])
            self.assertEqual(first["recommended_mode"], "full")
            self.assertTrue(first["state_path"].endswith(".git/security-verify-state.json"))

            state_mod.save_state(root, {
                "target_url": "http://localhost:3000",
                "tested_routes": [{"route": "GET /orders", "file": "orders.py", "verdict": "ok"}],
                "open_findings": [{"id": "F1", "title": "IDOR on orders"}],
            })

            # State file must not pollute git status
            status = subprocess.run(["git", "-C", tmp, "status", "--porcelain"], capture_output=True, text=True, check=True)
            self.assertEqual(status.stdout.strip(), "")

            # Touching a non-shared file keeps incremental mode
            (root / "orders.py").write_text("v2\n", encoding="utf-8")
            inc = state_mod.diff_state(root)
            self.assertTrue(inc["has_prior_state"])
            self.assertEqual(inc["recommended_mode"], "incremental")
            self.assertIn("orders.py", inc["changed_files"])
            self.assertEqual(inc["unchanged_tested_routes"], [])

            # Touching auth middleware invalidates to full mode
            (root / "auth_middleware.py").write_text("v2\n", encoding="utf-8")
            full = state_mod.diff_state(root)
            self.assertTrue(full["shared_config_changed"])
            self.assertEqual(full["recommended_mode"], "full")


class ReportTests(unittest.TestCase):
    def _sample_data(self):
        return {
            "project_name": "demo-app",
            "date": "2026-12-03",
            "target_url": "http://localhost:3000",
            "git_commit": "abc1234",
            "run_mode": "full",
            "asvs_report": "None",
            "dev_flags": ["NODE_ENV=development"],
            "findings": [
                {
                    "severity": "Low",
                    "title": "Minor header issue",
                    "vector": "Headers",
                    "endpoint": "GET /",
                    "code_location": "src/app.ts:10",
                    "impact": "Minor",
                    "proof": "Header missing",
                    "reproducer": "curl -i http://localhost:3000/",
                    "fix": "Add header",
                    "regression_test": "Assert header present",
                },
                {
                    "severity": "High",
                    "title": "Cross-tenant IDOR on order deletion",
                    "vector": "AuthZ / IDOR",
                    "endpoint": "DELETE /api/orders/:id",
                    "code_location": "src/orders.ts:42",
                    "impact": "User A can delete User B orders",
                    "proof": "User A received HTTP 200 and subsequent GET by User B returned 404.",
                    "reproducer": "curl -X DELETE -H 'Authorization: Bearer <USER_A_TOKEN>' http://localhost:3000/api/orders/123",
                    "fix": "Scope delete query by req.user.id",
                    "regression_test": "Test DELETE /api/orders/:id as another user returns 403/404",
                },
            ],
            "dev_artifacts": [
                {
                    "observation": "Session cookie lacks Secure flag",
                    "reason": "Running on http://localhost with NODE_ENV=development",
                    "verify_in_prod": "Confirm cookie.secure is true when NODE_ENV=production",
                }
            ],
            "defense_held": [
                {
                    "check": "Mass assignment of role on profile update",
                    "endpoint": "PATCH /api/profile",
                    "result": "Extra 'role' field ignored by Zod schema",
                }
            ],
        }

    def test_render_report_sorts_severity_and_computes_counts(self):
        md = report_mod.render_report(self._sample_data())
        self.assertIn("**1 High finding, 1 Low finding** (0 Critical, 0 Medium)", md)
        self.assertIn("| 🟠 High | 1 |", md)
        self.assertIn("| 🟢 Low | 1 |", md)
        self.assertIn("| **Total Confirmed** | **2** |", md)
        self.assertLess(md.index("F1: Cross-tenant IDOR"), md.index("F2: Minor header issue"))

    def test_secret_leak_guard_rejects_raw_tokens(self):
        data = self._sample_data()
        data["findings"][0]["reproducer"] = "curl -H 'Authorization: Bearer supersecretrealbearer123456' http://localhost:3000/"
        with self.assertRaises(ValueError):
            report_mod.render_report(data)


if __name__ == "__main__":
    unittest.main()
