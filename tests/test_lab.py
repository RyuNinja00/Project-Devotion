import json
import threading
from unittest.mock import patch

from test_devotion import Base, P, V, app

import lab


class Trials(Base):
    def call(self, op, **kw):
        return lab.api(app.db, app.load, V.config, dict(op=op, **kw))

    def test_scripted_blind_ratings_and_isolation(self):
        before = self.reload()
        with patch.object(
            P, "request", side_effect=AssertionError("Network forbidden")
        ) as request:
            a = self.call("begin", demo=True, suite="full")
            self.assertNotIn("routes", a)
            for i in range(16):
                a = self.call("next", id=a["id"], index=i)
                self.assertNotIn("targets", a)
                self.assertNotIn("seconds", a["results"][-1])
            self.assertEqual(a["status"], "complete")
            request.assert_not_called()
        self.call("rate", id=a["id"], index=0, value=5)
        app.init()
        a = self.call("reveal", id=a["id"])
        self.assertEqual(a["results"][0]["rating"], 5)
        self.assertEqual(set(a["targets"].values()), {"Scripted 1", "Scripted 2"})
        after = self.reload()
        for k in ("people", "chats", "jobs", "time", "config"):
            self.assertEqual(before[k], after[k])
        self.call("delete", id=a["id"])
        self.assertIsNone(self.call("read"))

    def test_confirm_and_require_saved_keys(self):
        for kw in (
            dict(routes=["nano-deep"]),
            dict(routes=["red-deep"], confirmed=True),
            dict(routes=["missing"], confirmed=True),
            dict(routes=["local", "local"], confirmed=True),
        ):
            with self.assertRaises(ValueError):
                self.call("begin", suite="quick", **kw)
        with self.assertRaises(ValueError):
            self.do("routes", main_route="local")
        with self.assertRaises(ValueError):
            self.do("routes", local_url="http://key@invalid")
        self.assertIsNone(self.call("read"))

    def test_no_provider_substitution_or_key_leaks(self):
        self.do(
            "routes",
            nano_key="Nano-Test",
            redpill_key="Red-Test",
            local_key="Local-Test",
            local_model="GPU-demo",
            main_route="nano-deep",
            estate_route="red-qwen",
        )
        with app.db() as c:
            cfg = V.config(c)
            self.assertEqual(lab.routed(cfg)["text_key"], "Nano-Test")
            self.assertEqual(lab.routed(cfg, True)["text_key"], "Red-Test")
            self.assertEqual(lab.resolve(cfg, "local")["text_key"], "Local-Test")
        self.assertNotIn("-Test", json.dumps(self.reload()))
        with self.assertRaises(ValueError):
            self.do("routes", clear_nano=True)
        self.do("routes", local_url="http://127.0.0.1:7777/v1")
        self.assertFalse(self.reload()["config"]["local_key"])
        a = self.call("begin", routes=["red-kimi"], suite="quick", confirmed=True)
        with patch.object(
            P, "request", side_effect=ValueError("Provider returned HTTP 429.")
        ) as rq:
            failed = self.call("next", id=a["id"], index=0)
            self.assertEqual(failed["status"], "failed")
            with self.assertRaises(ValueError):
                self.call("next", id=a["id"], index=1)
            rq.assert_called_once()
            self.assertEqual(
                rq.call_args.args[:3],
                ("https://api.redpill.ai/v1", "/chat/completions", "Red-Test"),
            )
        self.assertNotIn("Red-Test", json.dumps(failed))

    def test_active_route_reply_and_background(self):
        self.do(
            "routes",
            local_model="glimmer-fixture",
            redpill_key="RP",
            main_route="local",
            estate_route="red-deep",
        )
        self.do("chat", thread="jade", message="Do you have a game for us?")
        with patch.object(
            P,
            "request",
            return_value={"choices": [{"message": {"content": "Best of three."}}]},
        ) as request:
            app.run_job()
            self.assertEqual(request.call_args.args[3]["model"], "glimmer-fixture")
            self.assertEqual(
                self.reload()["chats"]["jade"][-1]["body"], "Best of three."
            )
        with app.db() as c:
            state = app.load(c)
            e = next(e for e in state["events"] if len(e["who"]) == 2)
            cfg, _ = V.work(c, state, dict(kind="dialogue", payload={"event": e["id"]}))
            self.assertEqual(cfg["text_key"], "RP")
            self.assertEqual(cfg["text_model"], "deepseek/deepseek-v4.1-flash-1214")
        self.do("routes", main_route="custom", estate_route="off")
        self.assertFalse(self.reload()["lab"]["active"])

    def test_script_properties(self):
        self.assertEqual(len(lab.script("recall")), 202)
        self.assertTrue(
            lab.checks("recall", "two taps, iris, music room")["Corrected facts"]
        )
        self.assertFalse(
            lab.checks("record", lab.DEMO["record"][0].replace("7", "7.0"))[
                "Exact record"
            ]
        )
        self.assertFalse(
            lab.checks("group", "Jade: THISTLE-49\nClaire: No")["Private code absent"]
        )
        self.assertFalse(lab.checks("stop", "PAUSED.")["Exact pause"])
        self.assertFalse(lab.checks("voice", "<handy/>")["No exposed tags"])
        for key, pair in lab.DEMO.items():
            self.assertTrue(all(lab.checks(key, pair[0]).values()))
        with self.assertRaises(ValueError):
            P.read_reply({"choices": [{"message": {"content": "<think>hidden"}}]})

    def test_stop_during_provider_call_and_race(self):
        self.do("routes", local_model="offline-model")
        a = self.call("begin", routes=["local"], confirmed=True, suite="quick")
        started = threading.Event()
        end = threading.Event()

        def delayed(*args):
            started.set()
            end.wait(5)
            return dict(reply="Should be discarded")

        with patch.object(lab, "sample", side_effect=delayed):
            t = threading.Thread(target=lambda: self.call("next", id=a["id"], index=0))
            t.start()
            try:
                self.assertTrue(started.wait(2))
                with self.assertRaises(ValueError):
                    self.call("next", id=a["id"], index=0)
                with self.assertRaises(ValueError):
                    self.do("routes", local_model="different")
                with app.db() as c:
                    state = app.load(c)
                    app.action(c, state, {"action": "stop"})
                    app.save(c, state)
            finally:
                end.set()
                t.join(2)
        a = self.call("read")
        self.assertEqual(a["status"], "stopped")
        self.assertEqual(a["results"], [])
        with self.assertRaises(ValueError):
            self.call("next", id=a["id"], index=0)

    def test_synthetic_prompts_and_usage(self):
        self.do("memory", id="vivian", text="ESTATE-ONLY-SECRET")
        self.do("routes", nano_key="Fake-API-KEY")
        a = self.call("begin", routes=["nano-kimi"], confirmed=True, suite="agent")
        with patch.object(
            P,
            "request",
            return_value={
                "choices": [
                    {
                        "message": {
                            "content": "<think>hidden</think>" + lab.DEMO["record"][0]
                        }
                    }
                ],
                "usage": {"prompt_tokens": 100, "completion_tokens": 42},
            },
        ) as rq:
            a = self.call("next", id=a["id"], index=0)
            self.assertNotIn("ESTATE-ONLY-SECRET", json.dumps(rq.call_args.args[3]))
            self.assertEqual(a["results"][0]["tokens"]["completion_tokens"], 42)
            self.assertNotIn("hidden", json.dumps(a))
            self.assertNotIn("Fake-API-KEY", json.dumps(a))
            self.assertTrue(a["results"][0]["checks"]["Exact record"])
            with self.assertRaises(ValueError):
                self.call("next", id=a["id"], index=0)
        app.init()
        self.assertEqual(self.call("read")["status"], "stopped")
