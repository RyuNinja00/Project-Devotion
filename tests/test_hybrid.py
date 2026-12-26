"""HTTP checks with a real temporary estate and no external dependencies."""

import contextlib
import http.client
import json
import os
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import hybrid

ORIGIN = "https://marinara.example"
ENV = "DEVOTION_MARINARA_ORIGIN"


class Hybrid(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {ENV: ORIGIN}))
        self.enterContext(
            patch.object(
                app, "DATA", Path(self.enterContext(tempfile.TemporaryDirectory()))
            )
        )
        app.init()
        self.server = app.Server(("127.0.0.1", 0), app.Handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.host = "http://127.0.0.1:" + str(self.server.server_port)
        self.admin = {"X-Devotion": "1", "Origin": self.host}
        status, headers, _ = self.send("/login", {"password": app.ACCESS}, self.admin)
        self.assertEqual(status, 200)
        self.admin["Cookie"] = headers["Set-Cookie"].split(";")[0]
        self.key = self.manage("issue")["key"]
        self.access = {"Origin": ORIGIN, "Authorization": "Bearer " + self.key}

    def send(self, path, body, headers, method="POST"):
        with contextlib.closing(
            http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        ) as conn:
            conn.request(
                method,
                path,
                json.dumps(body),
                {"Content-Type": "application/json", **headers},
            )
            response = conn.getresponse()
            return (
                response.status,
                response.headers,
                json.loads(response.read() or "{}"),
            )

    def manage(self, op):
        status, headers, data = self.send("/bridge-key", dict(op=op), self.admin)
        self.assertEqual(status, 200)
        self.assertNotIn("Access-Control-Allow-Origin", headers)
        return data

    def call(self, op="read", state=None, status=200, **args):
        if state:
            args.update(estate=state["estate"], revision=state["revision"])
        code, headers, data = self.send("/bridge", dict(op=op, **args), self.access)
        self.assertEqual(code, status, data.get("error"))
        self.assertEqual(headers["Access-Control-Allow-Origin"], ORIGIN)
        self.assertNotIn("Access-Control-Allow-Credentials", headers)
        return data

    def test_origins(self):
        for value in [
            "*",
            "https://*.example",
            "https://user@example",
            "https://x/path",
            "data:x",
            "https://example?a",
            "https://example:600000",
        ]:
            with patch.dict(os.environ, {ENV: value}), self.assertRaises(ValueError):
                hybrid.origin()
        for origin in ["", "null", ORIGIN + ".bad", self.host]:
            code, headers, _ = self.send(
                "/bridge", {"op": "read"}, {**self.access, "Origin": origin}
            )
            self.assertEqual(code, 403)
            self.assertNotIn("Access-Control-Allow-Origin", headers)
        code, headers, _ = self.send("/bridge", {}, {"Origin": ORIGIN}, "OPTIONS")
        self.assertEqual(code, 204)
        self.assertEqual(headers["Access-Control-Allow-Methods"], "POST")
        with patch.dict(os.environ, {ENV: ""}):
            self.assertEqual(self.send("/bridge", {}, self.access)[0], 403)

    def test_separate_credentials(self):
        for path in ["/bridge-key", "/action", "/handy", "/state"]:
            status, headers, _ = self.send(path, {}, self.access)
            self.assertEqual(status, 403)
            self.assertNotIn("Access-Control-Allow-Origin", headers)
        self.assertEqual(
            self.send(
                "/bridge", {}, {"Origin": ORIGIN, "Cookie": self.admin["Cookie"]}
            )[0],
            401,
        )
        self.assertEqual(
            self.send(
                "/bridge-key",
                dict(op="issue"),
                {"Origin": self.host, "X-Devotion": "1"},
            )[0],
            401,
        )
        with self.assertRaisesRegex(ValueError, "Handy Adaptive"):
            app.control("invalid", {"op": "play"})
        self.assertIn("phase", app.control("invalid", {"op": "status"}))

    def test_revocation_survives_restart_and_checkpoint(self):
        estate = self.call()["estate"]
        with app.db() as c:
            self.assertNotIn(self.key, "".join(c.iterdump()))
            s = app.load(c)
            app.action(c, s, dict(action="checkpoint", name="Before rotation"))
            app.save(c, s)
        app.init()
        self.assertEqual(estate, self.call()["estate"])
        new = self.manage("issue")["key"]
        self.call(status=401)
        with app.db() as c:
            s = app.load(c)
            app.action(
                c,
                s,
                dict(
                    action="restore",
                    save=c.execute("select id from saves").fetchone()[0],
                ),
            )
            app.save(c, s)
        self.call(status=401)
        self.access["Authorization"] = "Bearer " + new
        self.assertEqual(self.call()["estate"], estate)
        self.manage("revoke")
        app.init()
        self.call(status=401)

    def test_minimal_projection_and_memory_isolation(self):
        with app.db() as c:
            s = app.load(c)
            r = s["people"]["vivian"]
            r.update(notes="secret-notes", activity="secret-work", room="Library")
            s.update(view="Immersive", location="Atelier")
            s["events"][0].update(private=True, body="secret-event")
            s["preferences"] = [{"text": "secret-preference"}]
            app.save(c, s)
        data = self.call()
        data = self.call(
            "memory", data, id="vivian", text="secret-memory", remove="bad"
        )
        self.assertNotIn("secret-", json.dumps(data))
        self.assertFalse(data["bonds"])
        self.assertFalse(
            set(data) & {"jobs", "config", "chats", "preferences", "saves", "photoAuto"}
        )
        for op in [
            "resetResident",
            "settings",
            "handy",
            "render",
            "agencySettings",
            "restore",
        ]:
            self.call(op, data, 400)
        self.call("memory", data, 400, id="", text="should never become global")
        with app.db() as c:
            state = app.load(c)
            self.assertEqual(len(state["preferences"]), 1)
            self.assertEqual(
                state["people"]["vivian"]["memories"][0]["text"], "secret-memory"
            )

    def test_clock_without_browser_and_stale_writes(self):
        data = self.call()
        self.call("speed", data, 400, speed=5)
        current = self.call("speed", data, speed=6)
        self.call("advance", data, 409)
        with app.db() as c:
            anchor = app.load(c)["clock"]
        app.update_time(anchor + 1201)
        self.call("memory", current, 409, id="vivian", text="stale")
        advanced = self.call("speed", self.call(), speed=0)
        self.assertEqual(advanced["time"], data["time"] + 2)
        self.assertEqual(
            self.call("advance", advanced, hours=48)["time"], data["time"] + 3
        )
        app.update_time(anchor + 7200)
        self.assertEqual(self.call()["time"], data["time"] + 3)

    def test_invitations(self):
        with app.db() as c:
            s = app.load(c)
            app.V.life.deliver(
                s,
                s["people"]["vivian"],
                ["vivian"],
                "Visit",
                "Library",
                "Meet here?",
                "",
                "",
            )
            app.save(c, s)
        state = self.call()
        reply = self.call(
            "respond", state, id=state["invitations"][0]["id"], choice="Later"
        )
        self.assertEqual(reply["invitations"], [])
