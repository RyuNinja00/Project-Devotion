import copy
import json
from unittest.mock import patch

from test_devotion import Base, E, P, S, V, app

import curriculum
import manor
import scenes


class HouseTests(Base):
    def add_skill(self, name="Collar protocol"):
        info = curriculum.catalog()[name]
        return self.do(
            "course",
            name=name,
            description=info["description"],
            **dict(zip(("first", "middle", "advanced"), info["steps"])),
        )

    def style(self, thread="elena", **opts):
        self.do("scene", thread=thread, **{**scenes.DEFAULT, **opts})

    def ritual(self, choice="Gather", **extra):
        return self.do(
            "ritual",
            **{
                **dict(
                    choice=choice,
                    key=manor.board(self.s)["key"],
                    student="elena",
                    partner="vivian",
                ),
                **extra,
            },
        )

    def room(self):
        self.do("encounter", room="Library", a="elena", b="vivian")

    def test_all_tracks_and_corrected_rehearsal(self):
        for key in curriculum.TRACKS:
            self.add_skill(key)
        self.assertEqual(len(self.reload()["disciplines"]), 16)
        self.assertEqual(self.person()["skills"]["Collar protocol"], 0)
        lesson = self.do(
            "lesson",
            id="elena",
            skill="Collar protocol",
            duration=1,
            brief="Ask to wear the velvet collar.",
        )
        self.do("advance", hours=1)
        self.assertIn("mirror", self.s["tasks"][0]["demo"])
        self.do("review", task=lesson, result="revise", feedback="Pause first.")
        self.assertNotIn("demo", self.s["tasks"][0])
        self.assertFalse(self.person()["rules"])
        self.do("advance", hours=1)
        self.assertIn("Pause first.", self.s["tasks"][0]["demo"])
        self.do("review", task=lesson, result="approve", feedback="Keep the pause.")
        self.assertEqual(
            self.reload()["manor"]["standing"]["elena"]["rank"], "Initiate"
        )
        self.assertGreater(self.person()["skills"]["Collar protocol"], 0)
        self.assertEqual(self.person("vivian")["skills"]["Collar protocol"], 0)
        self.assertEqual(S.insight(self.s, self.person())["skill"], "Collar protocol")
        with self.assertRaises(ValueError):
            self.do("course", name="Collar protocol", remove=True)

    def test_custom_skill_lifecycle(self):
        for name in ["name", "PROTOCOL", "<html>", "__proto__", "Role"]:
            with self.assertRaises(ValueError):
                self.do(
                    "course",
                    name=name,
                    description="custom",
                    first="1",
                    middle="2",
                    advanced="3",
                )
        self.add_skill()
        self.do(
            "course",
            edit=True,
            name="Collar protocol",
            description="New",
            first="1",
            middle="2",
            advanced="3",
        )
        i = self.do("profile", name="Wren", age=37)
        self.assertEqual(self.person(i)["skills"]["Collar protocol"], 0)
        self.do("course", name="Collar protocol", remove=True)
        self.assertNotIn("Collar protocol", self.person(i)["skills"])

    def test_private_skills_do_not_enter_room_prompts(self):
        self.add_skill()
        self.style(direction="PRIVATE DIRECTION")
        self.do("memory", id="elena", text="PRIVATE NOTE")
        self.room()
        self.style("room/Library", direction="Shared cue.")
        payload = scenes.preview(
            self.s, dict(thread="house", message="How do you feel?")
        )
        self.assertIn("Shared cue.", json.dumps(payload))
        for phrase in ["PRIVATE DIRECTION", "PRIVATE NOTE", "Collar protocol"]:
            self.assertNotIn(phrase, json.dumps(payload))
            self.assertIn(
                phrase,
                json.dumps(
                    scenes.preview(
                        self.s, dict(thread="elena", message="How do you feel?")
                    )
                ),
            )

    def test_full_context_and_no_mid_record_truncation(self):
        r = self.person()
        r["traits"] = "x" * 3000
        r["memories"] = [{"text": str(i) + " M" * 395} for i in range(8)]
        r["rules"] = [
            {"skill": "Protocol", "text": "PRIORITY", "note": "x" * 590}
            for i in range(5)
        ]
        self.s["preferences"] = [{"text": "PREFERENCE"}]
        for i in range(90):
            E.chat(self.s, "elena", "me" if i % 2 else "elena", "z" * 950)
        before = copy.deepcopy(self.s)
        x = scenes.preview(self.s, dict(thread="elena", message="!" * 3500))[
            "speakers"
        ][0]
        facts = json.loads(
            x["messages"][0]["content"].split("Your character record: ")[1]
        )
        self.assertEqual(facts["preferences"], ["PREFERENCE"])
        self.assertEqual(facts["confirmed lessons"][0]["text"], "PRIORITY")
        self.assertTrue(x["omitted"])
        self.assertLessEqual(x["chars"], 18000)
        self.assertTrue(x["messages"][-1]["content"].endswith("!" * 3500))
        self.assertEqual(self.s, before)

    def test_preview_matches_request_and_style_persists(self):
        self.provider()
        self.style(
            tone="Direct",
            direction="An agreed D/s wager.",
            length="Extended",
            tokens=2048,
            window="Deep",
        )
        data = dict(thread="elena", message="What do you prefer?")
        preview = scenes.preview(self.s, data)
        self.assertTrue(
            preview["speakers"][0]["messages"][-1]["content"].endswith(
                "Player: What do you prefer?"
            )
        )
        self.assertFalse(self.mock.log)
        self.do("chat", **data)
        app.run_job()
        payload = json.loads(self.mock.log[-1][1])
        self.assertEqual(payload["max_tokens"], 2048)
        self.assertEqual(payload["messages"], preview["speakers"][0]["messages"])
        self.assertIn("An agreed D/s wager.", str(payload))
        self.assertIn("frank adult language", str(payload))
        app.init()
        self.assertEqual(self.reload()["scenes"]["elena"]["tokens"], 2048)
        self.do("scene", thread="elena", reset=True)
        self.assertNotIn("elena", self.s["scenes"])

    def test_active_speakers_and_silent_audience(self):
        self.room()
        self.provider()
        for data in [
            dict(speakers=["jade"]),
            dict(speakers=["elena", "elena"]),
            dict(room="Garden"),
        ]:
            with self.assertRaises(ValueError):
                self.do("chat", thread="house", message="A toast.", **data)
        self.do("chat", thread="house", message="A toast.", speakers=["elena"])
        app.run_job()
        self.reload()
        self.assertEqual(len(self.mock.log), 1)
        row = self.s["chats"]["room/Library"][-1]
        self.assertEqual(row["author"], "elena")
        self.assertIn("vivian", row["audience"])
        self.do("chat", thread="house", message="Next?", speakers=["vivian", "elena"])
        app.run_job()
        self.assertIn(
            "Vivian just said",
            json.loads(self.mock.log[-1][1])["messages"][-1]["content"],
        )

    def test_stop_between_speakers(self):
        self.room()
        self.provider()
        self.do("chat", thread="house", message="Each in turn.")

        def stop_after_first(*args):
            self.do("stop")
            return "Discard this."

        with patch.object(P, "text", side_effect=stop_after_first) as writer:
            app.run_job()
            writer.assert_called_once()
        self.assertTrue(self.reload()["paused"])
        self.assertNotIn("Discard this.", json.dumps(self.s["chats"]))

    def test_private_background_skip(self):
        self.provider()
        self.s["background"] = True
        with (
            patch.object(
                S, "advance", return_value=[{"private": True, "id": "private"}]
            ),
            app.db() as conn,
        ):
            V.simmer(conn, self.s, 1)
            self.assertFalse(V.pending(self.s))

    def test_ritual_action_and_persistence(self):
        action = self.ritual()
        self.assertEqual(action["room"], "Billiard room")
        self.assertEqual(self.s["location"], action["room"])
        self.assertFalse(self.s["jobs"])
        first = scenes.preview(self.s, dict(thread="house", message="Your terms?"))
        self.assertIn("velvet collar", json.dumps(first))
        self.assertIn("One game for the privilege", json.dumps(first))
        with self.assertRaises(ValueError):
            self.ritual()
        app.init()
        self.assertEqual(self.reload()["manor"]["previous"]["choice"], "Gather")
        self.do("advance", hours=3)
        self.assertIsNone(manor.board(self.s)["previous"])
        with self.assertRaises(ValueError):
            self.ritual(key=action["key"])

    def test_ritual_training_and_quiet_hours(self):
        r = self.ritual("Teach", mentor=True, brief="Collar ritual.", skill="Protocol")
        self.assertEqual(self.s["tasks"][0]["id"], r["task"])
        self.assertFalse(self.person()["rules"])
        self.do("advance", hours=5)
        self.assertEqual(manor.phase(self.s)["phase"], "Quiet hours")
        with self.assertRaises(ValueError):
            self.ritual()
        self.ritual("Defer")
        self.do("advance", hours=1)
        self.assertEqual(manor.board(self.s)["previous"]["choice"], "Defer")

    def test_provider_status_is_not_dialogue(self):
        for response, code in [
            (
                {"error": {"code": "content_policy_violation", "message": "SECRET"}},
                "policy",
            ),
            ({"choices": [{"message": {"refusal": "SECRET"}}]}, "refusal"),
            (
                {
                    "choices": [
                        {
                            "finish_reason": "content_filter",
                            "message": {"content": "SECRET"},
                        }
                    ]
                },
                "filtered",
            ),
            (
                {"choices": [{"finish_reason": "length", "message": {"content": ""}}]},
                "token limit",
            ),
        ]:
            with self.assertRaisesRegex(ValueError, code) as error:
                P.read_reply(response)
            self.assertNotIn("SECRET", str(error.exception))
        ordinary = "No. That’s a hard limit for me."
        self.assertEqual(
            P.read_reply({"choices": [{"message": {"content": ordinary}}]}), ordinary
        )
        x = P.read_reply(
            {
                "choices": [
                    {
                        "message": {"content": [{"type": "text", "text": "partial"}]},
                        "finish_reason": "length",
                    }
                ]
            }
        )
        self.assertTrue(x.cut)

    def test_provider_decline_http(self):
        self.provider()
        self.mock.decline = 400
        self.do("chat", thread="jade", message="Hello")
        app.run_job()
        job = self.reload()["jobs"][0]
        self.assertIn("content policy", job["error"])
        self.assertNotIn("PRIVATE_SERVER_DATA", job["error"])
        self.assertEqual(job["thread"], "jade")
        self.assertEqual(len(self.mock.log), 1)

    def test_minor_adjustment_is_a_visual_edit(self):
        self.assertEqual(
            P.visual_text("minor adjustment to the color"),
            "minor adjustment to the color",
        )
        for text in ["minor", "minor adjustments to a child", "underage"]:
            with self.assertRaises(ValueError):
                P.visual_text(text)

    def test_grant_revocation_and_restoration(self):
        key = self.lesson()
        self.do("advance", hours=2)
        self.do("review", task=key, result="revise", privilege="Not active")
        self.assertFalse(self.person()["privileges"])
        self.do("advance", hours=2)
        self.do("review", task=key, result="approve", privilege="Choose the ribbon")
        grant = self.person()["privileges"][0]
        score = self.person()["skills"]["Service"]
        self.assertIn("Choose the ribbon", json.dumps(S.context(self.s, "elena")))
        self.assertNotIn(
            "Choose the ribbon", json.dumps(S.context(self.s, "elena", True))
        )
        self.assertNotIn("Choose the ribbon", json.dumps(S.context(self.s, "vivian")))
        checkpoint = self.do("checkpoint", name="Test")
        self.do("revoke", id="elena", item=grant["id"])
        self.assertFalse(self.person()["privileges"])
        self.assertEqual(score, self.person()["skills"]["Service"])
        self.assertIn("Enter on cue", self.person()["rules"][0]["text"])
        self.do("restore", save=checkpoint)
        self.assertEqual(self.person()["privileges"][0]["text"], "Choose the ribbon")

    def test_offline_terms_and_no_private_privilege(self):
        self.ritual()
        self.do(
            "chat",
            thread="house",
            message="Name your terms.",
            speakers=["elena", "vivian"],
        )
        log = self.s["chats"]["room/Billiard room"]
        self.assertIn("Best of three", log[-2]["body"])
        self.assertIn("keep score", log[-1]["body"])

    def test_all_rites_and_midnight(self):
        for n in (7, 12, 17, 21, 23):
            state = copy.deepcopy(self.s)
            state["time"] = n
            board = manor.board(state)
            self.assertEqual(board["current"]["start"], n)
            if n != 23:
                result = manor.decide(
                    state,
                    {
                        "key": board["key"],
                        "student": "jade",
                        "partner": "claire",
                        "choice": "Gather",
                    },
                )
                self.assertTrue(manor.terms(result, "jade"))
            else:
                state["time"] = 30
                self.assertEqual(board["key"], manor.board(state)["key"])

    def test_style_balance_and_windows(self):
        self.style(tokens=512, window="Standard")
        self.do(
            "feedback",
            id="elena",
            message=self.s["chats"]["elena"][0]["id"],
            aspect="Voice",
            direction="More",
        )
        preview = scenes.preview(
            self.s, dict(thread="elena", message="Tell me about your day.")
        )
        self.assertIn(
            '"Voice":1',
            json.dumps(preview["speakers"][0]["messages"][0]["content"]).replace(
                '\\"', '"'
            ),
        )
        self.assertEqual(preview["settings"]["tokens"], 512)
        with self.assertRaises(ValueError):
            self.style(tokens=9999)

    def test_queue_does_not_drop_replies_on_error(self):
        self.provider()
        self.do("chat", thread="claire", message="Tell me a story")
        with patch.object(
            P,
            "request",
            return_value={
                "choices": [
                    {
                        "message": {"content": "The first line"},
                        "finish_reason": "length",
                    }
                ]
            },
        ):
            app.run_job()
        self.reload()
        self.assertTrue(self.s["chats"]["claire"][-1]["cut"])
        self.assertEqual(self.s["chats"]["claire"][-1]["body"], "The first line")
