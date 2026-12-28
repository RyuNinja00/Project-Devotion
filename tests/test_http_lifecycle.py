"""Neutral loopback HTTP request framing and response-lock regressions."""
import concurrent.futures
import contextlib
import http.client
import json
import os
import socket
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import app


class HttpLifecycle(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(app, "DATA", Path(
            self.enterContext(tempfile.TemporaryDirectory()))))
        self.enterContext(patch.object(app, "SESSIONS", {}))
        self.enterContext(patch.object(app, "FAILURES", {}))
        self.enterContext(patch.dict(os.environ, {
            "DEVOTION_MARINARA_ORIGIN": "https://fixture.invalid"}))
        app.init()
        self.server = app.Server(("127.0.0.1", 0), app.Handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.headers = {"X-Devotion": "1", "Content-Type": "application/json"}
        status, headers, _ = self.send("/login", {"password": app.ACCESS})
        self.assertEqual(status, 200)
        self.headers["Cookie"] = headers["Set-Cookie"].split(";")[0]
        status, _, data = self.send("/bridge-key", {"op": "issue"})
        self.assertEqual(status, 200)
        self.bridge_headers = {"Origin": "https://fixture.invalid",
                               "Authorization": "Bearer " + data["key"],
                               "Content-Type": "application/json"}

    def send(self, path, data=None, headers=None):
        with contextlib.closing(http.client.HTTPConnection(
                "127.0.0.1", self.server.server_port, timeout=2)) as conn:
            conn.request("GET" if data is None else "POST", path,
                         None if data is None else json.dumps(data),
                         self.headers if headers is None else headers)
            response = conn.getresponse()
            return response.status, response.headers, json.loads(response.read())

    def revision(self):
        with app.db() as c:
            return app.load(c)["revision"]

    def raw(self, path, body, framing, headers=None):
        with contextlib.closing(socket.create_connection(
                ("127.0.0.1", self.server.server_port), timeout=2)) as sock:
            head = f"POST {path} HTTP/1.1\r\nHost: localhost\r\n"
            head += "".join(f"{key}: {value}\r\n"
                            for key, value in (headers or self.headers).items())
            sock.sendall((head + framing + "\r\n").encode() + body)
            sock.shutdown(socket.SHUT_WR)
            response = http.client.HTTPResponse(sock)
            response.begin()
            return response.status, response.read()

    def test_truncated_valid_json_cannot_commit_checkpoint(self):
        body = b'{"action":"checkpoint","name":"Incomplete fixture"}'
        before = self.revision()
        code, _ = self.raw("/action", body, f"Content-Length: {len(body)+9}\r\n")
        self.assertEqual(code, 400)
        self.assertEqual(self.revision(), before)
        with app.db() as c:
            self.assertEqual(c.execute("select count(*) from saves").fetchone()[0], 0)

    def test_bridge_rejects_truncated_json(self):
        body = b'{"op":"read"}'
        code, _ = self.raw("/bridge", body, f"Content-Length: {len(body)+9}\r\n",
                           self.bridge_headers)
        self.assertEqual(code, 400)

    def test_ambiguous_body_framing_is_rejected(self):
        body = b'{"action":"checkpoint","name":"Ambiguous fixture"}'
        before = self.revision()
        framing = f"Content-Length: {len(body)}\r\n"
        for extra in ("Content-Length: 1\r\n", "Transfer-Encoding: chunked\r\n"):
            with self.subTest(extra=extra):
                code, _ = self.raw("/action", body, framing + extra)
                self.assertEqual(code, 400)
        self.assertEqual(self.revision(), before)

    def test_slow_body_expires_without_committing(self):
        body = b'{"action":"checkpoint","name":"Expired fixture"}'
        before = self.revision()
        started = threading.Event()
        read = app.Handler.read_body

        def reading(handler, *args):
            started.set()
            return read(handler, *args)

        with patch.object(app.Handler, "BODY_TIMEOUT", 0.15), \
                patch.object(app.Handler, "read_body", reading):
            with contextlib.closing(socket.create_connection(
                    ("127.0.0.1", self.server.server_port), timeout=2)) as sock:
                headers = "POST /action HTTP/1.1\r\nHost: localhost\r\n"
                headers += "".join(f"{k}: {v}\r\n" for k, v in self.headers.items())
                headers += f"Content-Length: {len(body)}\r\n\r\n"
                sock.sendall(headers.encode() + body[:1])
                self.assertTrue(started.wait(2))
                time.sleep(0.3)
                with contextlib.suppress(BrokenPipeError, ConnectionResetError):
                    sock.sendall(body[1:])
                response = http.client.HTTPResponse(sock)
                response.begin()
                self.assertEqual(response.status, 408)
                response.read()
        self.assertEqual(self.revision(), before)
        self.assertEqual(self.send("/health")[0], 200)

    @contextlib.contextmanager
    def open_post(self, path, headers, length):
        with contextlib.closing(socket.create_connection(
                ("127.0.0.1", self.server.server_port), timeout=2)) as sock:
            head = f"POST {path} HTTP/1.1\r\nHost: localhost\r\n"
            head += "".join(f"{k}: {v}\r\n" for k, v in headers.items())
            head += f"Content-Length: {length}\r\n\r\n"
            sock.sendall(head.encode())
            yield sock

    def test_unauthenticated_post_rejected_before_reading_body(self):
        before = self.revision()
        headers = {k: v for k, v in self.headers.items() if k != "Cookie"}
        for cookie in ("", "devotion=invalid"):
            request = {**headers, "Cookie": cookie}
            with self.subTest(cookie=bool(cookie)), patch.object(app.Handler, "BODY_TIMEOUT", 0.15):
                with self.open_post("/action", request, 12000000) as sock:
                    response = http.client.HTTPResponse(sock)
                    response.begin()
                    self.assertEqual(response.status, 401)
                    response.read()
        self.assertEqual(self.revision(), before)

    def test_invalid_bridge_bearer_rejected_before_reading_body(self):
        before = self.revision()
        for auth in ("", "Bearer " + "x" * 43):
            with self.subTest(auth=bool(auth)), patch.object(app.Handler, "BODY_TIMEOUT", 0.15):
                with self.open_post("/bridge", {**self.bridge_headers, "Authorization": auth}, 8192) as sock:
                    response = http.client.HTTPResponse(sock)
                    response.begin()
                    self.assertEqual(response.status, 401)
                    self.assertEqual(response.headers["Access-Control-Allow-Origin"], "https://fixture.invalid")
                    response.read()
        self.assertEqual(self.revision(), before)

    def test_unauthenticated_complete_payload_never_enters_json_reader(self):
        before = self.revision()
        with patch.object(app.Handler, "read_body",
                          side_effect=AssertionError("Unauthorized body reader invoked")) as read:
            self.assertEqual(self.send("/action", {"action": "checkpoint", "name": "Unauthorized"},
                {**self.headers, "Cookie": "devotion=invalid"})[0], 401)
            self.assertEqual(self.send("/bridge", {"op": "read"},
                {**self.bridge_headers, "Authorization": "Bearer invalid"})[0], 401)
            read.assert_not_called()
        self.assertEqual(self.revision(), before)

    def revoke_during_body(self, path, headers, data, revoke):
        reading = threading.Event()
        original = app.Handler.read_body

        def gated(handler, *args):
            if handler.path == path:
                reading.set()
            return original(handler, *args)

        body = json.dumps(data).encode()
        with patch.object(app.Handler, "read_body", gated):
            with self.open_post(path, headers, len(body)) as sock:
                self.assertTrue(reading.wait(2))
                revoke()
                sock.sendall(body)
                response = http.client.HTTPResponse(sock)
                response.begin()
                self.assertEqual(response.status, 401)
                response.read()

    def test_local_session_revoked_during_body_cannot_commit(self):
        before = self.revision()
        token = self.headers["Cookie"].split("=", 1)[1]
        def revoke():
            with app.AUTH_LOCK:
                app.SESSIONS.pop(token)
        self.revoke_during_body("/action", self.headers,
            {"action": "checkpoint", "name": "Revoked fixture"}, revoke)
        self.assertEqual(self.revision(), before)

    def test_bridge_key_revoked_during_body_cannot_read(self):
        self.revoke_during_body("/bridge", self.bridge_headers, {"op": "read"},
            lambda: self.assertEqual(self.send("/bridge-key", {"op": "revoke"})[0], 200))

    def test_complete_multichunk_body_and_size_limits(self):
        before = self.revision()
        code, _, _ = self.send("/action", {"action": "checkpoint", "name": "Complete",
                                          "padding": "x" * 150000})
        self.assertEqual(code, 200)
        self.assertEqual(self.revision(), before + 1)
        code, _ = self.raw("/action", b"", "Content-Length: 12000001\r\n")
        self.assertEqual(code, 400)
        code, _ = self.raw("/bridge", b"", "Content-Length: 8193\r\n",
                           self.bridge_headers)
        self.assertEqual(code, 400)
        self.assertEqual(self.revision(), before + 1)

    def exercise_blocked_response(self, path, data, headers, expected):
        entered, release = threading.Event(), threading.Event()
        original = app.Handler.send

        def stalled(handler, status, content, *args, **kwargs):
            if handler.path == path and content == expected:
                entered.set()
                if not release.wait(4):
                    raise AssertionError("fixture response not released")
            return original(handler, status, content, *args, **kwargs)

        with patch.object(app.Handler, "send", stalled), \
                concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(self.send, path, data, headers)
            try:
                self.assertTrue(entered.wait(2))
                # A blocked response writer must not hold the database lock;
                # another authenticated client can read and change state.
                other = pool.submit(self.send, "/action",
                                    {"action": "checkpoint", "name": "Independent"})
                self.assertEqual(other.result(timeout=1)[0], 200)
                self.assertEqual(self.send("/health")[0], 200)
            finally:
                release.set()
            first.result(timeout=3)

    def test_unchanged_poll_does_not_hold_database_during_send(self):
        self.exercise_blocked_response("/state", None,
            {**self.headers, "X-Revision": str(self.revision())},
            {"unchanged": True})

    def test_bridge_conflict_does_not_hold_database_during_send(self):
        self.exercise_blocked_response("/bridge", {"op": "test", "estate": "stale", "revision": -1},
            self.bridge_headers, {"error": "The estate changed. Refresh before trying again."})
