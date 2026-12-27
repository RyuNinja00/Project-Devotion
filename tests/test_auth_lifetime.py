"""Exercise session lifetime and login admission over local HTTP."""
import concurrent.futures
import contextlib
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

import app


class AuthLifetime(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(app, "DATA", Path(
            self.enterContext(tempfile.TemporaryDirectory()))))
        self.enterContext(patch.object(app, "SESSIONS", {}))
        self.enterContext(patch.object(app, "FAILURES", {}))
        self.enterContext(patch.object(app, "ACCESS", "fixture-password"))
        self.wall = self.enterContext(patch.object(app.time, "time", return_value=100000))
        self.elapsed = self.enterContext(patch.object(app.time, "monotonic", return_value=500))
        app.init()
        self.server = app.Server(("127.0.0.1", 0), app.Handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def request(self, path, body=None, cookie=None):
        headers = {"X-Devotion": "1"}
        if cookie:
            headers["Cookie"] = cookie
        with contextlib.closing(http.client.HTTPConnection(
            "127.0.0.1", self.server.server_port, timeout=5
        )) as client:
            client.request("GET" if body is None else "POST", path,
                           None if body is None else json.dumps(body), headers)
            response = client.getresponse()
            response.read()
            return response.status, response.getheader("Set-Cookie")

    def login(self, valid=True):
        return self.request("/login", {"password": app.ACCESS if valid else "wrong"})

    def cookie(self):
        status, cookie = self.login()
        self.assertEqual(status, 200)
        return cookie.split(";")[0]

    def test_forward_wall_jump_does_not_expire_session(self):
        cookie = self.cookie()
        self.wall.return_value += 86400
        self.elapsed.return_value += 2
        self.assertEqual(self.request("/state", cookie=cookie)[0], 200)

    def test_backward_wall_jump_cannot_extend_session(self):
        cookie = self.cookie()
        self.elapsed.return_value += 43200
        self.wall.return_value -= 86400
        self.assertEqual(self.request("/state", cookie=cookie)[0], 401)
        self.assertEqual(app.SESSIONS, {})
        self.wall.return_value += 86400
        self.assertEqual(self.request("/state", cookie=cookie)[0], 401)

    def test_throttle_ignores_forward_then_backward_wall_jumps(self):
        for _ in range(10):
            self.assertEqual(self.login(False)[0], 403)
        self.wall.return_value += 86400
        self.elapsed.return_value += 59
        self.assertEqual(self.login()[0], 429)
        self.wall.return_value -= 172800
        self.elapsed.return_value += 1
        self.assertEqual(self.login()[0], 200)

    def test_login_prunes_unrelated_expired_failures_and_sessions(self):
        app.FAILURES["192.0.2.1"] = [440]
        app.FAILURES["192.0.2.2"] = [441]
        app.SESSIONS["expired"] = 500
        app.SESSIONS["valid"] = 501
        self.assertEqual(self.login(False)[0], 403)
        self.assertNotIn("192.0.2.1", app.FAILURES)
        self.assertIn("192.0.2.2", app.FAILURES)
        self.assertNotIn("expired", app.SESSIONS)
        self.assertIn("valid", app.SESSIONS)

    def test_regular_request_removes_expired_sessions(self):
        cookie = self.cookie()
        app.SESSIONS["expired"] = 500
        self.assertEqual(self.request("/state", cookie=cookie)[0], 200)
        self.assertNotIn("expired", app.SESSIONS)

    def test_failed_login_table_capacity_does_not_evict_active_throttles(self):
        with patch.object(app, "MAX_FAILURE_IPS", 2):
            app.FAILURES.update({"192.0.2.1": [500] * 10,
                                 "192.0.2.2": [500]})
            self.assertEqual(self.login(False)[0], 429)
            self.assertEqual(len(app.FAILURES), 2)
            self.assertEqual(len(app.FAILURES["192.0.2.1"]), 10)
            self.elapsed.return_value += 60
            self.assertEqual(self.login(False)[0], 403)
            self.assertEqual(len(app.FAILURES), 1)

    def test_parallel_attempts_share_one_peer_budget(self):
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
            statuses = list(pool.map(lambda _: self.login(False)[0], range(12)))
        self.assertEqual(statuses.count(403), 10)
        self.assertEqual(statuses.count(429), 2)
        self.assertEqual(self.login()[0], 429)

    def test_session_capacity_preserves_existing_sessions(self):
        with patch.object(app, "MAX_SESSIONS", 2):
            first, second = self.cookie(), self.cookie()
            self.assertEqual(self.login()[0], 429)
            self.assertEqual(len(app.SESSIONS), 2)
            self.assertEqual(self.request("/state", cookie=first)[0], 200)
            self.assertEqual(self.request("/logout", {}, second)[0], 200)
            self.assertEqual(self.request("/state", cookie=second)[0], 401)
            self.cookie()
            self.assertEqual(len(app.SESSIONS), 2)


if __name__ == "__main__":
    unittest.main()
