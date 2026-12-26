import base64
import concurrent.futures
import contextlib
import http.client
import json
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app
import engine as V
import estate as E
import providers as P
import social as S

RAW = (app.STATIC / "elena.png").read_bytes()


class Model(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.server.log.append((self.path, body))
        if getattr(self.server, "decline", None):
            status = self.server.decline
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(
                b'{"error":{"code":"content_policy_violation","message":"PRIVATE_SERVER_DATA"}}'
            )
            return
        value = {}
        if self.path.endswith("/chat/completions"):
            value = {
                "choices": [
                    {"message": {"content": "A genuine reply.\nAnd a second line."}}
                ]
            }
        elif self.path.endswith("/images/edits") or self.path.endswith(
            "/images/generations"
        ):
            value = {"data": [{"b64_json": base64.b64encode(RAW).decode()}]}
        elif self.path.endswith("/upload/image"):
            value = {"name": "test.png", "subfolder": "devotion"}
        elif self.path.endswith("/prompt"):
            value = {"prompt_id": "test"}
        elif "/history/" in self.path:
            value = {
                "test": {
                    "outputs": {
                        "13": {
                            "images": [
                                {
                                    "filename": "result.png",
                                    "type": "output",
                                    "subfolder": "devotion",
                                }
                            ]
                        }
                    }
                }
            }
        elif self.path.startswith("/view?"):
            value = RAW
        elif self.path.endswith("/models"):
            value = {"data": [{"id": "demo"}]}
        else:
            self.send_error(400)
            return
        data = value if isinstance(value, bytes) else json.dumps(value).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_POST = do_GET


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        app.DATA = Path(tmp.name)
        app.init()
        with app.db() as c:
            self.s = app.load(c)
            self.s["seed"] = 19
            app.save(c, self.s)

    def do(self, act, **data):
        with app.db() as c:
            self.s = app.load(c)
            res = V.action(c, self.s, {"action": act, **data})
            app.save(c, self.s)
        return res

    def reload(self):
        with app.db() as c:
            self.s = app.load(c)
            return V.public(c, self.s, app.VERSION)

    def start(self, server):
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.port = server.server_port
        return "http://127.0.0.1:" + str(self.port)

    def provider(self, mode="ComfyUI"):
        self.mock = ThreadingHTTPServer(("127.0.0.1", 0), Model)
        self.mock.log = []
        url = self.start(self.mock)
        self.do(
            "config",
            image_mode=mode,
            image_url=url,
            image_model="demo",
            image_key="API_SECRET",
            text_model="local",
            text_url=url + "/v1",
            text_key="TEXT_SECRET",
        )

    def person(self, i="elena"):
        return self.s["people"][i]

    def lesson(self):
        return self.do(
            "lesson",
            id="elena",
            brief="Enter on cue.",
            skill="Service",
            mentor="vivian",
            duration=2,
        )


class Simulation(Base):
    def test_schedule_deterministic(self):
        x = json.loads(json.dumps(self.s))
        S.advance(x, 47)
        self.do("advance", hours=47)
        self.assertEqual(x["links"], self.s["links"])
        self.assertGreater(sum(p["meetings"] for p in x["links"].values()), 0)

    def test_annual_stability(self):
        for _ in range(365):
            S.advance(self.s, 24)
        self.assertLessEqual(len(self.s["events"]), 300)
        for r in self.s["people"].values():
            self.assertLessEqual(len(r["journal"]), 40)
            self.assertIn(r["room"], E.ROOMS)
        for pair in self.s["links"].values():
            for name in ["trust", "warmth", "tension", "spark"]:
                self.assertTrue(0 <= pair[name] <= 100)
            self.assertEqual(pair["spark"], 0)

    def test_romance(self):
        for i in ("elena", "vivian"):
            self.do("profile", id=i, romance=True)
        S.advance(self.s, 24 * 30)
        self.assertGreater(E.pair(self.s, "elena", "vivian")["spark"], 0)

    def test_boundaries(self):
        for age in [None, 18, 20, 200, True, 25.0, "22"]:
            with self.assertRaises(ValueError):
                self.do("profile", name="New", age=age)
        with self.assertRaises(ValueError):
            self.do("profile", name="JADE", age=36)
        self.assertEqual(len(self.reload()["people"]), 4)

    def test_training(self):
        t = self.lesson()
        with self.assertRaises(ValueError):
            self.lesson()
        with self.assertRaises(ValueError):
            self.do("review", task=t, result="approve")
        self.do("advance", hours=2)
        self.assertTrue(self.s["tasks"][0]["demo"])
        self.do("review", task=t, result="revise", feedback="Try with a bell.")
        self.do("advance", hours=2)
        self.assertIn("bell", self.s["tasks"][0]["demo"])
        self.do("review", task=t, result="approve")
        self.assertGreater(self.person()["skills"]["Service"], 32)
        with self.assertRaises(ValueError):
            self.do("review", task=t, result="approve")
        self.do("chat", thread="elena", message="Which rule?")
        self.assertIn("Enter on cue.", self.s["chats"]["elena"][-1]["body"])

    def test_mentor_check(self):
        with self.assertRaises(ValueError):
            self.do(
                "lesson",
                id="vivian",
                brief="Wait",
                skill="Protocol",
                mentor="jade",
                duration=3,
            )

    def test_zero_sleep_practice(self):
        self.do("advance", hours=5)
        self.lesson()
        self.do("advance", hours=7)
        self.assertEqual(self.s["tasks"][0]["done"], 0)

    def test_privacy(self):
        self.do("memory", id="elena", text="Special private ritual")
        self.do("encounter", room="Garden", a="jade", b="elena")
        self.do("chat", thread="house", message="What do you remember?")
        self.assertNotIn(
            "Special private ritual", json.dumps(self.s["chats"]["room/Garden"])
        )
        self.assertNotIn(
            "Special private ritual",
            json.dumps(V.text_messages(self.s, "elena", "room/Garden", True)),
        )

    def test_reaction(self):
        e = self.do("encounter", room="Library", a="vivian", b="claire")
        self.do("choice", event=e, choice="Collaborate")
        with self.assertRaises(ValueError):
            self.do("choice", event=e, choice="Privacy")
        self.do("advance", hours=12)
        self.assertTrue(any(e["kind"] == "Outcome" for e in self.s["events"]))

    def test_stop(self):
        self.do("chat", thread="elena", message="RED!")
        with self.assertRaises(ValueError):
            self.do("advance", hours=1)
        self.do("resume")
        self.do("advance", hours=1)

    def test_save(self):
        self.do("checkpoint", name="Start")
        k = self.reload()["saves"][0]["id"]
        self.do("advance", hours=13)
        self.do("restore", save=k)
        self.assertEqual(self.s["time"], 18)
        self.assertEqual(len(self.reload()["saves"]), 2)

    def test_clock(self):
        self.do("settings", speed=60, title="Sir", view="Observer", name="House")
        now = self.s["clock"]
        app.update_time(now + 121)
        self.reload()
        self.assertEqual(self.s["time"], 20)
        app.update_time(now + 8e5)
        self.reload()
        self.assertEqual(self.s["time"], 68)

    def test_immersive(self):
        self.do("settings", speed=0, title="Sir", view="Immersive", name="House")
        self.do("advance", hours=24)
        public = self.reload()
        self.assertFalse(any(e["private"] for e in public["events"]))
        self.assertFalse(public["people"]["elena"]["journal"])
        self.assertTrue(any(x["journal"] for x in self.s["people"].values()))

    def test_serial_writers(self):
        def step(_):
            with app.db() as c:
                s = app.load(c)
                V.action(c, s, {"action": "advance", "hours": 1})
                app.save(c, s)

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(step, range(32)))
        self.assertEqual(self.reload()["time"], 50)

    def test_arrival_lesson(self):
        self.assertEqual(self.s["events"][0]["illustration"], "/static/library.png")
        self.assertTrue((app.STATIC / "library.png").is_file())

    def test_context_search(self):
        self.do("memory", id="elena", text="I like juniper and bergamot.")
        for n in range(12):
            self.do("memory", id="elena", text="A newer item " + str(n))
        self.do("chat", thread="elena", message="What do you remember about juniper?")
        self.assertIn("bergamot", self.s["chats"]["elena"][-1]["body"])
        facts = S.context(self.s, "elena", False, "Can you recall juniper?")
        self.assertIn("bergamot", facts["personal memories"][0])

    def test_personal_growth(self):
        t = self.lesson()
        self.do("advance", hours=2)
        self.do("review", task=t, result="approve")
        self.assertEqual(self.reload()["suggestions"]["elena"]["focus"], "Service")
        self.assertEqual(self.reload()["suggestions"]["elena"]["approved"], 1)

    def test_new_arrival_cannot_recall_old_room_chat(self):
        self.do("visit", room="Library")
        self.do("chat", thread="house", message="Our secret is hibiscus.")
        self.do("move", id="jade", room="Library")
        self.do("chat", thread="house", message="Hello everyone.")
        self.assertNotIn(
            "hibiscus",
            json.dumps(V.text_messages(self.s, "jade", "room/Library", True)),
        )
        self.assertIn(
            "hibiscus",
            json.dumps(V.text_messages(self.s, "elena", "room/Library", True)),
        )


class Models(Base):
    def test_refs(self):
        self.provider()
        self.do("memory", id="elena", text="Private detail")
        x = self.do("preview", id="elena", partner="jade")
        self.assertEqual(x["refs"], ["/static/elena.png", "/static/jade.png"])
        self.assertNotIn("Private detail", x["prompt"])
        self.do("config", refs=1)
        with self.assertRaises(ValueError):
            self.do("render", id="jade", partner="elena")
        self.assertEqual(self.do("preview", id="jade", fresh=True)["refs"], [])

    def test_upload_isolation(self):
        self.provider()
        key = self.do(
            "upload", id="elena", data=base64.b64encode(RAW).decode(), confirmed=True
        )
        with self.assertRaises(ValueError):
            self.do("photo", id="jade", photo=key, op="primary")
        self.do("photo", id="elena", photo=key, op="angle")
        self.do(
            "photo",
            id="elena",
            photo=key,
            op="rate",
            rating=1,
            feedback="Silver necklace",
        )
        app.init()
        p = self.do("preview", id="elena")
        self.assertEqual(len(p["refs"]), 2)
        self.assertIn("Silver necklace", p["prompt"])
        self.assertNotIn("Silver necklace", self.do("preview", id="jade")["prompt"])

    def test_untrusted_upload(self):
        with self.assertRaises(ValueError):
            self.do(
                "upload",
                id="elena",
                data=base64.b64encode(b"<svg>bad</svg>" * 8).decode(),
                confirmed=True,
            )

    def test_off_studio(self):
        with self.assertRaises(ValueError):
            self.do("render", id="vivian")
        self.assertFalse(V.pending(self.s))

    def test_adult_and_permission_checks(self):
        with self.assertRaisesRegex(ValueError, "may use"):
            self.do(
                "upload",
                id="elena",
                data=base64.b64encode(RAW).decode(),
                confirmed=False,
            )
        self.do("profile", id="jade", look="underage")
        with self.assertRaisesRegex(ValueError, "fictional adults"):
            self.do("preview", id="elena", partner="jade")
        with self.assertRaises(ValueError):
            self.do("profile", id="jade", age=19)
        self.assertFalse(V.pending(self.s))

    def test_style_and_feedback_survive_preview(self):
        self.do("profile", id="jade", look="Deep brown eyes and transparent glasses")
        self.do(
            "outfit",
            id="jade",
            name="Lace",
            text="Vintage lingerie and a satin robe",
            notes="Sheer cuffs",
        )
        self.do(
            "photo",
            id="jade",
            photo=self.person("jade")["refs"][0],
            op="rate",
            rating=1,
            feedback="Nude lipstick",
        )
        self.do("memory", id="jade", text="PRIVATE MEMORY")
        planned = self.do("preview", id="jade")
        for part in [
            "transparent glasses",
            "Vintage lingerie",
            "Sheer cuffs",
            "Nude lipstick",
        ]:
            self.assertIn(part, planned["prompt"])
        self.assertNotIn("PRIVATE MEMORY", planned["prompt"])
        self.assertNotRegex(
            planned["prompt"].lower(), r"fully (dressed|clothed)|non-explicit|no nudity"
        )
        self.assertFalse(V.pending(self.s))

    def test_wardrobe_switch_excludes_only_wardrobe(self):
        outfit_ref = self.do(
            "upload", id="elena", data=base64.b64encode(RAW).decode(), confirmed=True
        )
        self.do(
            "outfit",
            id="elena",
            name="Dusk",
            text="Copper velvet",
            notes="Silver buttons",
            ref=outfit_ref,
        )
        chosen = self.do("preview", id="elena")
        self.assertEqual(len(chosen["refs"]), 2)
        self.assertIn("Copper velvet", chosen["prompt"])
        for partner in ["", "jade"]:
            planned = self.do("preview", id="elena", partner=partner, wardrobe=False)
            self.assertEqual(planned["outfits"], [])
            self.assertEqual(
                planned["refs"],
                ["/static/elena.png"] + (["/static/jade.png"] if partner else []),
            )
            self.assertNotRegex(
                planned["prompt"],
                "Copper velvet|Silver buttons|Wardrobe:|clothing reference",
            )
        self.assertIn("Copper velvet", self.do("preview", id="elena")["prompt"])
        with self.assertRaises(ValueError):
            self.do("preview", id="elena", wardrobe="false")

    def test_daily_photo_uses_same_plan(self):
        self.provider()
        self.do("outfit", id="elena", name="Linen", text="Sheer shoulder panels")
        with app.db() as c:
            s = app.load(c)
            s.update(photoDay=-1, photoAuto=True, background=False)
            scene = dict(private=False, who=["elena", "jade"], room="Garden")
            with patch.object(S, "advance", return_value=[scene]):
                V.simmer(c, s, 1)
            job = V.pending(s)[0]["payload"]
            plan = V.photo_action(
                c,
                s,
                "preview",
                dict(
                    id="elena",
                    partner="jade",
                    room="Garden",
                    pose="Relaxed candid photograph",
                ),
            )
            for key in ("prompt", "negative", "refs", "outfits"):
                self.assertEqual(job[key], plan[key])
            self.assertIn("Sheer shoulder panels", job["prompt"])

    def test_provider_decline_is_redacted_and_no_fallback(self):
        self.provider("OpenAI-compatible")
        for status in (400, 200):
            self.mock.decline = status
            self.mock.log.clear()
            self.do("render", id="elena", fresh=True)
            self.assertTrue(app.run_job())
            self.reload()
            failure = self.s["jobs"][0]
            self.assertEqual(failure["status"], "Failed")
            self.assertIn("content policy", failure["error"])
            self.assertNotIn("PRIVATE_SERVER_DATA", json.dumps(self.reload()))
            self.assertFalse(app.run_job())
            self.assertEqual([url for url, _ in self.mock.log], ["/images/generations"])
        self.mock.decline = None
        self.do("outfit", id="elena", name="Change", text="Amber jacket")
        self.do("retry", job=failure["id"])
        self.assertTrue(app.run_job())
        self.assertEqual(self.mock.log[0][1], self.mock.log[-1][1])

    def test_comfy(self):
        self.provider()
        preview = self.do("preview", id="elena", partner="jade")
        self.do("render", id="elena", partner="jade")
        app.run_job()
        self.reload()
        self.assertEqual(self.s["jobs"][0]["status"], "Complete", self.s["jobs"][0])
        x = self.person()["photos"][0]
        self.assertEqual(x["src"], self.person("jade")["photos"][0]["src"])
        self.assertEqual(self.person()["photos"][1]["id"], self.person()["refs"][0])
        self.assertEqual(len([v for k, v in self.mock.log if k == "/upload/image"]), 2)
        g = json.loads(dict(self.mock.log)["/prompt"])["prompt"]
        self.assertEqual(g["4"]["inputs"]["text"], preview["prompt"])
        self.assertEqual(g["5"]["inputs"]["text"], preview["negative"])
        self.assertNotRegex(
            preview["negative"].lower(), "nudity|bare chest|sexual content"
        )
        self.assertEqual(x["meta"]["negative"], preview["negative"])
        self.assertEqual(
            len([n for n in g.values() if n["class_type"] == "ReferenceLatent"]), 4
        )
        with self.assertRaises(ValueError):
            self.do("photo", op="primary", id="elena", photo=x["id"])

    def test_compatible(self):
        self.provider("OpenAI-compatible")
        self.do("outfit", id="claire", name="Winter", text="Sheer silver scarf")
        for fresh, path in [(True, "/images/generations"), (False, "/images/edits")]:
            preview = self.do("preview", id="claire", fresh=fresh)
            self.do("render", id="claire", fresh=fresh)
            app.run_job()
            self.reload()
            self.assertEqual(self.s["jobs"][0]["status"], "Complete")
            self.assertEqual(self.mock.log[-1][0], path)
            body = self.mock.log[-1][1]
            self.assertEqual(preview["negative"], "")
            if fresh:
                self.assertEqual(json.loads(body)["prompt"], preview["prompt"])
            else:
                self.assertIn(preview["prompt"].encode(), body)
            self.assertIn("Sheer silver scarf", preview["prompt"])

    def test_queue_and_wardrobe_snapshot(self):
        self.provider()
        self.do("outfit", id="elena", name="Pearl", text="Pearl linen dress")
        self.do("render", id="elena")
        self.do("outfit", id="elena", name="Silk", text="Green silk dress")
        app.run_job()
        self.reload()
        self.assertIn("Pearl linen dress", self.person()["photos"][0]["prompt"])
        self.assertIn("Green silk dress", self.do("preview", id="elena")["prompt"])

    def test_chat(self):
        self.provider()
        self.do("chat", thread="elena", message="Hi")
        app.run_job()
        self.reload()
        self.assertIn("genuine reply", self.s["chats"]["elena"][-1]["body"])
        self.assertNotIn("API_SECRET", json.dumps(self.reload()))
        self.assertNotIn("TEXT_SECRET", json.dumps(self.reload()))

    def test_cancel(self):
        self.provider()
        self.do("render", id="claire")
        self.do("stop")
        self.assertFalse(app.run_job())
        self.assertEqual(len(self.mock.log), 0)

    def test_interrupted(self):
        self.provider()
        self.do("render", id="jade")
        with app.db() as c:
            self.s["jobs"][0]["status"] = "Working"
            app.save(c, self.s)
        app.init()
        self.reload()
        self.assertEqual(self.s["jobs"][0]["status"], "Failed")
        self.assertFalse(app.run_job())

    def test_failure(self):
        self.provider()
        self.do("render", id="elena")
        with patch.object(P, "render", side_effect=ValueError("Disconnected")):
            app.run_job()
        self.reload()
        self.assertEqual(self.s["jobs"][0]["status"], "Failed")
        self.do("retry", job=self.s["jobs"][0]["id"])
        app.run_job()
        self.reload()
        self.assertEqual(len(self.person()["photos"]), 3)

    def test_keys(self):
        self.provider()
        self.do("config", text_url="http://localhost:4444/v1")
        self.assertFalse(self.reload()["config"]["text_key"])
        with self.assertRaises(ValueError):
            self.do("config", image_url="file:///tmp")

    def test_http(self):
        self.start(app.Server(("127.0.0.1", 0), app.Handler))

        def req(method, path, data=None, headers=None):
            with contextlib.closing(
                http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
            ) as client:
                client.request(
                    method,
                    path,
                    json.dumps(data) if data is not None else None,
                    headers or {},
                )
                response = client.getresponse()
                raw = response.read()
                return response.status, raw, response.getheader("Set-Cookie")

        self.assertEqual(req("GET", "/state")[0], 401)
        self.assertEqual(req("GET", "/static/../app.py")[0], 404)
        hdr = {"X-Devotion": "1"}
        cookie = req("POST", "/login", {"password": app.ACCESS}, hdr)[2]
        hdr["Cookie"] = cookie.split(";")[0]
        self.assertEqual(req("GET", "/state", headers=hdr)[0], 200)
        self.assertEqual(
            req(
                "POST",
                "/action",
                {"action": "stop"},
                {**hdr, "Origin": "https://wrong.invalid"},
            )[0],
            403,
        )
        self.assertEqual(
            req("POST", "/action", {"action": "advance", "hours": -2}, hdr)[0], 400
        )
        self.assertEqual(req("POST", "/logout", {}, hdr)[0], 200)
        self.assertEqual(req("GET", "/state", headers=hdr)[0], 401)

    def test_context_capped_and_alternating(self):
        s = self.s
        for i in range(32):
            E.chat(s, "elena", "me" if i % 2 else "elena", "x" * 3000)
        E.chat(s, "elena", "me", "Newest message")
        msgs = V.text_messages(s, "elena", "elena")
        self.assertEqual(msgs[1]["role"], "user")
        self.assertTrue(all(a["role"] != b["role"] for a, b in zip(msgs, msgs[1:])))
        self.assertLess(sum(len(m["content"]) for m in msgs), 20000)
        self.assertIn("Newest message", msgs[-1]["content"])

    def test_change_provider_after_failed_job(self):
        self.provider()
        self.do("render", id="claire")
        with patch.object(P, "render", side_effect=ValueError("Offline")):
            app.run_job()
        self.do("config", image_url="http://localhost:9356")
        with self.assertRaises(ValueError):
            self.do("retry", job=self.s["jobs"][0]["id"])

    def test_stale_reply(self):
        self.provider()
        self.do("chat", thread="jade", message="Hi")
        with patch.object(P, "text", side_effect=ValueError("Offline")):
            app.run_job()
        self.reload()
        old = self.s["jobs"][0]["id"]
        self.do("chat", thread="jade", message="New question")
        app.run_job()
        with self.assertRaises(ValueError):
            self.do("retry", job=old)

    def test_save_database(self):
        import sqlite3

        import backup

        self.do("advance", hours=3)
        with patch.object(backup, "DATA", app.DATA):
            out = backup.backup()
            with contextlib.closing(sqlite3.connect(out)) as c:
                self.assertEqual(app.load(c)["time"], 21)

    def test_dual_portrait_gear(self):
        with self.assertRaises(ValueError):
            self.do(
                "outfit",
                id="elena",
                name="Pair",
                text="Blue coat",
                ref=self.person()["photos"][1]["id"],
            )

    def test_feedback(self):
        msg = self.s["chats"]["elena"][0]["id"]
        data = dict(id="elena", message=msg, aspect="Banter", text="Dry humor")
        self.do("feedback", **data, direction="More")
        self.do("feedback", **data, direction="Less")
        facts = S.context(self.s, "elena")
        self.assertEqual(facts["style balance (positive means more)"]["Banter"], -1)
        self.assertNotIn("Dry humor", json.dumps(S.context(self.s, "elena", True)))
        self.assertNotIn("Dry humor", json.dumps(S.context(self.s, "jade")))
        self.do("feedback", id="elena", message=msg, clear=True)
        self.assertFalse(self.person()["feedback"])

    def test_preview_offline(self):
        self.assertIn("Photorealistic", self.do("preview", id="elena")["prompt"])
        self.assertFalse(V.pending(self.s))


if __name__ == "__main__":
    unittest.main()
