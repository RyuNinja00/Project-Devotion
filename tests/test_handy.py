"""Offline Handy regression suite. No device credentials or Internet needed."""

import contextlib
import http.client
import io
import json
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from test_devotion import Base

import app
import handy as H

USER = ("session", "a" * 20)
OTHER = ("session", "b" * 20)
CREDS = dict(appId="example-app-id", key="dummy-connector-secret")
PLAN = dict(
    low=30,
    high=70,
    cap=50,
    confirmed=True,
    actions=[dict(at=i * 400, pos=[50, 65, 45, 35][i % 4]) for i in range(11)],
)


class Device:
    """A local HSP test double with explicit sequencing, gates and fault injection."""

    def __init__(self, step=0):
        self.calls = []
        self.entered = threading.Event()
        self.release = threading.Event()
        self.played = threading.Event()
        self.stopped = threading.Event()
        self.block = None
        self.fail = set()
        self.overrides = {}
        self.sent = []
        self.step = step
        self.ms = 0
        self.sid = None
        self.mode = 0

    def paths(self):
        return [p for p, _ in self.calls]

    def __call__(self, path, body=None):
        self.calls.append((path, body))
        if path == self.block:
            self.entered.set()
            if not self.release.wait(3):
                raise TimeoutError()
        if path in self.fail:
            raise TimeoutError()
        values = {
            "/connected": {"connected": True},
            "/info": dict(fw_version="4.0.4", fw_status=0),
            "/capabilities": dict(slider=1),
            "/slider/stroke": dict(min=0.12, max=0.85),
            "/slider/state": dict(position=0.50, speed=0),
        }
        if path in values:
            assert body is None
            return {**values[path], **self.overrides.get(path, {})}
        if path == "/hsp/setup":
            self.sid = body["stream_id"]
            self.mode = 2
            self.sent = []
            self.ms = 0
        elif path == "/hsp/add":
            assert self.sid is not None
            assert body["flush"] == (len(self.sent) == 0)
            batch = body["points"]
            assert 0 < len(batch) <= 100
            assert batch[-1]["t"] <= self.ms + H.HORIZON
            self.sent += batch
            assert len(self.sent) - 1 == body["tail_point_stream_index"]
        elif path == "/hsp/play":
            assert (
                len(self.sent) > 1
                and not body["loop"]
                and body["playback_rate"] == 1
                and body["pause_on_starving"]
            )
            self.mode = 1
            self.played.set()
        elif path == "/hsp/state":
            assert body is None and self.sid
            self.ms = min(self.ms + self.step, self.sent[-1]["t"])
            if self.ms == self.sent[-1]["t"]:
                self.mode = 4
        elif path == "/hsp/stop":
            assert self.sid and body is None
            self.mode = 2
            self.stopped.set()
        else:
            raise AssertionError(path)
        return {
            **dict(
                stream_id=self.sid,
                play_state=self.mode,
                max_points=200,
                current_time=self.ms,
                tail_point_stream_index=len(self.sent) - 1,
                last_point_time=self.sent[-1]["t"] if self.sent else 0,
            ),
            **self.overrides.get(path, {}),
        }


class Limits(unittest.TestCase):
    def test_bad_plan(self):
        for change in [
            {"low": -1},
            {"high": 102},
            {"high": 33},
            {"cap": 0},
            {"cap": 161},
            {"cap": True},
            {"actions": [dict(at=0, pos=40), dict(at=500, pos=70)]},
            {"actions": [dict(at=1, pos=41), dict(at=600, pos=50)]},
            {"actions": [dict(at=0, pos=41), dict(at=600, pos=20)]},
            {"actions": [dict(at=0, pos=41), dict(at=600, pos=41)]},
            {"actions": [dict(at=0, pos=41), dict(at=90001, pos=42)]},
            {
                "actions": [
                    dict(at=0, pos=41),
                    dict(at=60, pos=42),
                    dict(at=600, pos=40),
                ]
            },
            {"actions": [dict(at=0, pos=41), dict(at=600, pos=float("nan"))]},
            {
                "actions": [
                    dict(at=0, pos=41),
                    dict(at=600, pos=42),
                    dict(at=580, pos=43),
                ]
            },
            {"actions": []},
            {"actions": [{}] * 1201},
        ]:
            with self.assertRaises(ValueError):
                H.validated({**PLAN, **change})

    def test_rounded_leadin_and_segment_limits(self):
        for cap in [10, 11, 39, 50, 69, 160]:
            plan = H.validated(
                dict(
                    low=0,
                    high=100,
                    cap=cap,
                    actions=[dict(at=0, pos=100), dict(at=10000, pos=0)],
                )
            )
            for x in range(0, 101, 3):
                points = H.trajectory(plan, x)
                self.assertEqual(points[0], {"x": x, "t": 0})
                self.assertEqual(points[-1]["x"], 0)
                for a, b in zip(points, points[1:]):
                    dt = b["t"] - a["t"]
                    self.assertTrue(80 <= dt <= 500)
                    self.assertLessEqual(1000 * abs(b["x"] - a["x"]), dt * cap)

    def test_stop_quota_reserve(self):
        h = H.Service("example", "key")

        def reply(req, timeout):
            resp = io.BytesIO(b'{"result":{"play_state":2}}')
            resp.headers = {"X-RateLimit-Remaining": str(H.STOP_RESERVE)}
            return resp

        h.open = reply
        h("/hsp/state")
        with self.assertRaisesRegex(ValueError, "quota"):
            h("/hsp/add", {})
        self.assertEqual(h("/hsp/stop")["play_state"], 2)

    def test_transport_envelope(self):
        h = H.Service("app-id", "ck")
        received = []

        def answer(req, timeout):
            received.append(req)
            return io.BytesIO(b'{"result":{"connected":true}}')

        h.open = answer
        self.assertTrue(h("/connected")["connected"])
        h("/hsp/stop")
        h("/hsp/play", {"start_time": 0})
        self.assertEqual([r.get_method() for r in received], ["GET", "PUT", "PUT"])
        self.assertEqual(received[0].full_url, H.BASE + "/connected")
        self.assertEqual(received[0].get_header("X-connection-key"), "ck")
        self.assertEqual(received[0].get_header("X-api-key"), "app-id")
        self.assertEqual(received[2].data, b'{"start_time": 0}')
        for response in [
            b'{"result":{},"error":{"message":"dummy-connector-secret"}}',
            b"{}",
            b"xx",
        ]:
            h.open = lambda *a, **kw: io.BytesIO(response)
            with self.assertRaises(ValueError) as err:
                h("/connected")
            self.assertNotIn(CREDS["key"], str(err.exception))
        with self.assertRaises(ValueError):
            H.Service("app\n", "key")


class Motion(unittest.TestCase):
    def setUp(self):
        self.device = Device()
        self.offset = 0
        self.c = H.Controller(
            lambda *args: self.device, lambda: time.monotonic() + self.offset
        )

    def tearDown(self):
        self.c.stop()
        self.device.release.set()
        self.assertTrue(self.c.done.wait(2))

    def check(self):
        return self.c.check(USER, CREDS)["permit"]

    def start(self, beat=True):
        self.job = self.c.play(USER, {**PLAN, "permit": self.check()})["job"]
        if beat:
            self.c.beat(USER, self.job)

    def done(self, phase="Idle"):
        self.assertTrue(self.c.done.wait(2))
        result = self.c.summary()
        self.assertEqual(result["phase"], phase, result)
        self.assertIsNone(self.c.api)
        return result

    def test_read_only(self):
        self.check()
        self.assertEqual(
            self.device.paths(),
            ["/connected", "/info", "/capabilities", "/slider/stroke", "/slider/state"],
        )
        self.assertNotIn("permit", self.c.summary())
        self.c.stop()
        self.assertEqual(len(self.device.calls), 5)
        self.assertIsNone(self.c.api)

    def test_firmware_gate(self):
        for path, fault in [
            ("/info", {"fw_status": 2}),
            ("/info", {"fw_version": "3.9"}),
            ("/info", {"fw_status": None}),
            ("/capabilities", {"slider": 0}),
            ("/connected", {"connected": False}),
            ("/slider/state", {"position": 1.01}),
            ("/slider/state", {"speed": 1}),
            ("/slider/stroke", {"min": 0.9}),
        ]:
            self.device.overrides = {path: fault}
            with self.assertRaises(ValueError):
                self.check()
            self.assertEqual(self.device.paths()[-1], path)
            self.done()

    def test_permit_bound_to_tab_and_confirmation(self):
        permit = self.check()
        with self.assertRaises(ValueError):
            self.c.check(OTHER, CREDS)
        for owner, token, ack in [
            (OTHER, permit, True),
            (USER, None, True),
            (USER, permit, 1),
        ]:
            with self.assertRaises(ValueError):
                self.c.play(owner, {**PLAN, "permit": token, "confirmed": ack})
        self.offset = 61
        with self.assertRaises(ValueError):
            self.c.play(USER, {**PLAN, "permit": permit})
        self.done()

    def test_replay_and_no_initial_heartbeat(self):
        self.start(False)
        with self.assertRaises(ValueError):
            self.c.play(USER, PLAN)
        self.c.beat(OTHER, self.job)
        self.c.beat(USER, "wrong-job")
        self.offset = 10
        self.done()
        self.assertFalse(any(path.startswith("/hsp") for path in self.device.paths()))

    def test_range_validation_and_position_change(self):
        permit = self.check()
        with self.assertRaises(ValueError):
            self.c.play(
                USER,
                dict(
                    permit=permit,
                    **{
                        **PLAN,
                        "low": 51,
                        "actions": [dict(at=0, pos=55), dict(at=600, pos=60)],
                    },
                ),
            )
        job = self.c.play(USER, dict(permit=permit, **PLAN))["job"]
        self.device.overrides["/slider/state"] = {"position": 0.55}
        self.c.beat(USER, job)
        self.done()
        self.assertNotIn("/hsp/setup", self.device.paths())

    def test_stop_during_setup(self):
        self.device.block = "/hsp/setup"
        self.start()
        self.assertTrue(self.device.entered.wait(1))
        self.c.stop()
        self.device.release.set()
        self.done()
        self.assertNotIn("/hsp/play", self.device.paths())
        self.assertEqual(self.device.paths()[-1], "/hsp/stop")

    def test_stop_during_play(self):
        self.device.block = "/hsp/play"
        self.start()
        self.assertTrue(self.device.entered.wait(1))
        self.c.stop()
        self.assertTrue(self.device.stopped.wait(1))
        self.device.release.set()
        self.done()
        self.assertEqual(self.device.paths().count("/hsp/stop"), 2)
        self.assertEqual(self.device.mode, 2)

    def test_missing_heartbeat_during_blocked_device_read(self):
        self.device.block = "/hsp/state"
        self.start()
        self.assertTrue(self.device.entered.wait(1.5))
        self.offset = 4
        self.assertTrue(self.device.stopped.wait(1))
        self.device.release.set()
        self.done()
        self.assertEqual(self.device.paths()[-1], "/hsp/stop")

    def test_late_heartbeat_cannot_revive(self):
        self.start()
        self.assertTrue(self.device.played.wait(1))
        self.offset = 4
        self.c.beat(USER, self.job)
        self.done()
        self.assertTrue(self.device.stopped.is_set())

    def test_buffer_guard(self):
        for path, fail in [
            ("/hsp/setup", dict(max_points=2)),
            ("/hsp/add", dict(last_point_time=1)),
            ("/hsp/add", dict(stream_id=0)),
        ]:
            self.device.overrides = {path: fail}
            self.start()
            self.done()
            self.assertNotIn("/hsp/play", self.device.paths())

    def test_unconfirmed_latches(self):
        self.device.fail.add("/hsp/stop")
        self.start()
        self.assertTrue(self.device.played.wait(1))
        self.c.stop()
        self.done("Unconfirmed")
        with self.assertRaises(ValueError):
            self.check()
        self.assertEqual(self.c.stop()["phase"], "Unconfirmed")
        self.assertEqual(self.c.acknowledge()["phase"], "Idle")

    def test_lost_play_reply_is_uncertain(self):
        self.device.fail.add("/hsp/play")
        self.start()
        self.done("Unconfirmed")
        self.assertTrue(self.device.stopped.is_set())

    def test_starvation_does_not_restart(self):
        self.device.overrides["/hsp/state"] = dict(play_state=4)
        self.start()
        self.done()
        self.assertTrue(self.device.stopped.is_set())
        self.assertEqual(self.device.paths().count("/hsp/play"), 1)

    def test_full_pass_and_refill(self):
        self.device.step = 750
        self.start()
        for _ in range(75):
            if self.c.done.wait(0.06):
                break
            self.c.beat(USER, self.job)
        result = self.done()
        self.assertEqual(result["detail"], "Handy confirmed Stop.")
        self.assertEqual(self.device.sent, H.trajectory(H.validated(PLAN), 50))
        self.assertGreater(self.device.paths().count("/hsp/add"), 1)
        self.assertEqual(self.device.paths().count("/hsp/play"), 1)
        self.assertEqual(self.device.mode, 2)


class Integration(Base):
    def test_authenticated_routes(self):
        device = Device()
        controller = H.Controller(lambda *args: device)
        self.start(app.Server(("127.0.0.1", 0), app.Handler))
        headers = {"X-Devotion": "1"}

        def send(data, path="/handy", expect=200):
            with contextlib.closing(
                http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
            ) as client:
                client.request(
                    "POST", path, json.dumps({"tab": USER[1], **data}), headers
                )
                resp = client.getresponse()
                raw = resp.read()
                self.assertNotIn(CREDS["key"].encode(), raw)
                self.assertEqual(resp.status, expect, raw)
                if path == "/login":
                    headers["Cookie"] = resp.getheader("Set-Cookie").split(";")[0]
                return json.loads(raw)

        with patch.object(app, "HANDY", controller):
            send(dict(op="check", **CREDS), expect=401)
            self.assertFalse(device.calls)
            send(dict(password=app.ACCESS), "/login")
            for msg in ("red", "safeword!", "STOP", ""):
                permit = send(dict(op="check", **CREDS))["permit"]
                job = send(dict(op="play", permit=permit, **PLAN))["job"]
                send(dict(op="beat", job=job))
                self.assertTrue(device.played.wait(1))
                device.played.clear()
                if msg:
                    send(dict(action="chat", message=msg), "/action")
                    send(dict(op="check", **CREDS), expect=400)
                    send(dict(action="resume"), "/action")
                else:
                    send({}, "/logout")
                self.assertTrue(controller.done.wait(1))
                self.assertEqual(device.mode, 2)
            self.assertNotIn(
                CREDS["key"].encode(), (app.DATA / "estate.sqlite3").read_bytes()
            )
