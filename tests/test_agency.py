"""Regression and integration checks for resident decisions. No external model calls."""

import copy
import json
from unittest.mock import patch

from test_devotion import Base, E, P, S, app

import agency as A


def answer(packet, action="Practice Protocol", **kw):
    reply = dict(
        choice=next(k for k, title in packet["options"].items() if title == action),
        sources=["SELF"],
        diary="I left a pause before the greeting.",
        goal="Ask for the second cue.",
        message="",
    )
    return json.dumps({**reply, **kw})


class DecisionCase(Base):
    def enable(self, **kw):
        settings = dict(
            mode="AI",
            auto=False,
            limit=8,
            chat=False,
            dialogue=False,
            confirm=True,
            selected=list(self.s["people"]),
        )
        self.do("agencySettings", **{**settings, **kw})

    def model(self, **kw):
        self.do(
            "config",
            text_url="http://127.0.0.1:1/v1",
            text_model="fixture",
            text_key="fixture-secret",
        )
        self.enable(**kw)

    def decide(self, fn, i="elena"):
        self.do("agencyPlan", id=i)
        with patch.object(
            P, "text", side_effect=lambda cfg, m: fn(json.loads(m[1]["content"]))
        ) as call:
            self.assertTrue(app.run_job())
        self.reload()
        return call.call_count

    def record(self):
        return self.s["agency"]["records"][0]


class Decisions(DecisionCase):
    def test_local_profile_and_memory_change_the_ten_day_run(self):
        s = self.s
        s["people"]["jade"]["traits"] = "Prefers Claire. Loves competing"
        other = copy.deepcopy(s)
        other["people"]["jade"].update(
            traits="Prefers quiet solitude",
            memories=[
                dict(id="A", text="Practice Composure in private each afternoon.")
            ],
            goal="Master Composure",
        )
        with patch.object(P, "request") as request:
            for w in [s, other]:
                S.advance(w, 24 * 10)
            request.assert_not_called()
        self.assertNotEqual(s["links"], other["links"])
        self.assertNotEqual(
            s["people"]["jade"]["study"], other["people"]["jade"]["study"]
        )
        self.assertTrue(
            any(
                z["skill"] == "Composure" and "Pinned memory" in z["sources"]
                for z in A.completed(other, "jade")
            )
        )

    def test_actor_and_partner_eligibility_and_consent(self):
        with self.assertRaises(ValueError):
            self.enable()
        self.do("config", text_url="http://127.0.0.1:1/v1", text_model="fixture")
        for kw in [
            dict(confirm=False),
            dict(selected=[]),
            dict(selected=["fake"]),
            dict(limit=17),
            dict(selected=["jade", "jade"]),
        ]:
            with self.assertRaises(ValueError):
                self.enable(**kw)
        self.enable(selected=["elena"])
        self.assertEqual(A.ready(self.s), ["elena"])
        with self.assertRaises(ValueError):
            self.do("agencyPlan", id="vivian")
        self.assertFalse(
            any(x["partner"] for x in A.dossier(self.s, "elena")["options"])
        )
        self.lesson()
        self.assertEqual(A.ready(self.s), [])

    def test_model_receives_actual_training_and_can_direct_practice(self):
        self.do("agencySettings", mode="Local", limit=4, auto=False)
        self.do(
            "profile", id="elena", traits="Fussy about timing", goal="Catch the cue"
        )
        self.do("memory", id="elena", text="Service before the bell")
        self.do(
            "lesson",
            id="elena",
            skill="Service",
            brief="Listen for the chime",
            duration=1,
        )
        self.do("advance", hours=1)
        self.do(
            "review",
            task=self.s["tasks"][0]["id"],
            result="approve",
            feedback="Wait a moment longer",
            privilege="Key to the study",
        )
        self.model()
        before = copy.deepcopy(self.person()["skills"])
        seen = []

        def writer(x):
            seen.append(x)
            if "bell" in x["cues"]["M0"][1] and "longer" in x["cues"]["T0"][1]:
                return answer(x, "Practice Service", sources=["M0", "T0", "SELF"])
            return answer(x)

        self.decide(writer)
        self.assertEqual(seen[0]["cues"]["SELF"][1], "Fussy about timing")
        self.assertEqual(seen[0]["cues"]["G0"][1], "Key to the study")
        self.assertIn("chime", seen[0]["cues"]["T0"][1])
        self.assertEqual(self.record()["method"], "AI")
        self.assertEqual(self.record()["skill"], "Service")
        self.assertEqual(self.record()["status"], "Planned")
        self.assertNotIn("Service", self.person()["study"])
        self.do("advance", hours=1)
        self.assertEqual(self.record()["status"], "Done")
        self.assertEqual(before, self.person()["skills"])
        self.assertEqual(self.person()["study"]["Service"]["bonus"], 1)
        self.assertTrue(E.find(self.s["events"], self.record()["event"])["private"])
        self.assertIn("second cue", A.compact(S.context(self.s, "elena")))
        self.assertNotIn("second cue", A.compact(S.context(self.s, "elena", True)))
        self.assertIn("second cue", S.offline(self.s, "elena", "What did you choose?"))

    def test_optional_shared_writer_sees_only_public_context(self):
        self.do("chat", thread="elena", message="Private chat signal")
        self.do("memory", id="elena", text="Her pinned note")
        self.do("memory", id="vivian", text="Different private note")
        self.model(dialogue=True)
        self.assertNotIn("Private chat signal", A.compact(A.preview(self.s, "elena")))
        self.enable(dialogue=True, chat=True)
        prompts = []

        def writer(x):
            prompts.append(A.compact(x))
            if "cast" in x:
                return "I want to try again.\nThen I’ll take the second part."
            return answer(x, "Rehearse with Vivian", skill="Composure")

        self.assertEqual(self.decide(writer), 2)
        self.assertIn("Her pinned note", prompts[0])
        self.assertIn("Private chat signal", prompts[0])
        self.assertNotIn("Different private note", prompts[0])
        self.assertNotIn("Private chat signal", prompts[1])
        self.assertNotIn("Her pinned note", prompts[1])
        self.assertNotIn("Different private note", prompts[1])
        self.assertNotIn("fixture-secret", "".join(prompts))
        before = E.pair(self.s, "elena", "vivian")["trust"]
        self.do("advance", hours=1)
        self.assertEqual(self.record()["method"], "AI")
        self.assertEqual(self.record()["status"], "Done")
        scene = E.find(self.s["events"], self.record()["event"])
        self.assertEqual(
            scene["lines"][1], ["vivian", "Then I’ll take the second part."]
        )
        for i in ["elena", "vivian"]:
            self.assertEqual(self.person(i)["study"]["Composure"]["bonus"], 1)
        self.assertGreater(E.pair(self.s, "elena", "vivian")["trust"], before)

    def test_shared_writer_failure_keeps_action(self):
        self.model(dialogue=True)
        self.assertEqual(
            self.decide(
                lambda x: "One line" if "cast" in x else answer(x, "Challenge Vivian")
            ),
            2,
        )
        self.assertEqual(self.record()["method"], "AI")
        self.assertIn("Local dialogue", self.record()["notice"])
        self.do("advance", hours=1)
        self.assertEqual(sum(E.pair(self.s, "elena", "vivian")["score"].values()), 1)

    def test_real_provider_adapter_and_named_estate_route(self):
        self.do(
            "routes",
            local_model="glimmer-fixture",
            redpill_key="RP-FAKE",
            main_route="local",
            estate_route="red-deep",
        )
        self.enable()
        self.do("agencyPlan", id="elena")

        def fake(url, path, key, data):
            x = json.loads(data["messages"][1]["content"])
            return {
                "choices": [
                    {
                        "message": {
                            "content": answer(
                                x,
                                "Invite Sir to the library",
                                message="Meet me by the fire?",
                            )
                        }
                    }
                ]
            }

        with patch.object(P, "request", side_effect=fake) as post:
            app.run_job()
        url, path, key, data = post.call_args.args
        self.assertEqual(
            (url, path, key),
            ("https://api.redpill.ai/v1", "/chat/completions", "RP-FAKE"),
        )
        self.assertEqual(data["model"], self.reload()["lab"]["background"])
        self.assertNotEqual(data["model"], "glimmer-fixture")
        self.assertNotIn("RP-FAKE", A.compact(self.reload()))
        self.do("advance", hours=1)
        letter = self.s["life"]["letters"][0]
        self.assertEqual(letter["body"], "Meet me by the fire?")
        self.assertEqual(self.s["chats"]["elena"][-1]["letter"], letter["id"])

    def test_vote_replaces_and_can_be_cleared(self):
        self.model()
        self.decide(answer)
        z = self.record()["id"]
        with self.assertRaises(ValueError):
            self.do("agencyVote", id=z, vote="More")
        self.do("advance", hours=1)
        for vote, value in [("More", 1), ("More", 1), ("Less", -1), ("Clear", 0)]:
            self.do("agencyVote", id=z, vote=vote)
            self.assertEqual(
                A.dossier(self.s, "elena")["packet"]["guidance"]["Practice"], value
            )
            self.assertEqual(A.dossier(self.s, "jade")["packet"]["guidance"], {})
        self.assertIn(
            "second cue", A.dossier(self.s, "elena")["packet"]["cues"]["D0"][1]
        )

    def test_malformed_model_output_never_directly_changes_estate(self):
        self.model()
        pack = A.dossier(self.s, "elena")
        valid = json.loads(answer(pack["packet"]))
        for change in [
            dict(choice=True),
            dict(choice="01"),
            dict(choice=4000),
            dict(sources=["UNKNOWN"]),
            dict(sources=[]),
            dict(sources=[{}]),
            dict(skill="Unknown"),
            dict(approve=True),
            dict(command="run"),
            dict(goal=""),
            dict(diary="x" * 361),
        ]:
            with self.assertRaises(ValueError):
                A.parse(json.dumps({**valid, **change}), pack)
        self.assertEqual(self.decide(lambda x: '{"choice":"0","command":"start"}'), 1)
        self.assertEqual(self.record()["method"], "Fallback")
        self.assertTrue(self.record()["notice"])
        self.assertFalse(self.s["tasks"])
        self.assertFalse(app.run_job())

    def test_network_failure_and_truncation(self):
        self.model()
        for reply in [
            TimeoutError("SENSITIVE"),
            {
                "choices": [
                    {"message": {"content": "aborted"}, "finish_reason": "length"}
                ]
            },
            {"choices": [{"message": {"refusal": "Sensitive refusal"}}]},
        ]:
            self.do("agencyPlan", id="elena")
            with patch.object(P, "request", side_effect=[reply]) as post:
                app.run_job()
            post.assert_called_once()
            self.reload()
            self.assertEqual(self.record()["method"], "Fallback")
            self.assertNotIn("sensitive", self.record()["notice"].lower())
            self.do("agencyCancel", id=self.record()["id"])

    def test_stop_between_calls(self):
        self.model(dialogue=True)

        def interrupt(x):
            self.do("stop")
            return answer(x, "Rehearse with Vivian")

        self.assertEqual(self.decide(interrupt), 1)
        self.assertTrue(self.s["paused"])
        self.assertFalse(self.s["agency"]["records"])
        self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")

    def test_mutating_context_while_waiting_discards_success_or_error(self):
        self.model()
        for fail in (False, True):

            def amend(x):
                self.do("memory", id="elena", text="New information")
                if fail:
                    raise TimeoutError()
                return answer(x)

            self.decide(amend)
            self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")
            self.assertFalse(self.s["agency"]["records"])

    def test_changed_context_before_dispatch_or_after_planning(self):
        self.model()
        self.do("agencyPlan", id="elena")
        self.do("profile", id="elena", goal="Try something new")
        with patch.object(P, "text") as fn:
            app.run_job()
            fn.assert_not_called()
        self.reload()
        self.assertFalse(self.s["agency"]["records"])
        self.decide(answer)
        self.do("memory", id="elena", text="Change of plan")
        self.do("advance", hours=1)
        self.assertEqual(self.record()["status"], "Cancelled")

    def test_private_view_and_restart(self):
        self.model()
        self.decide(answer)
        app.init()
        self.reload()
        self.assertEqual(self.record()["status"], "Planned")
        self.do("settings", name="Home", title="Sir", speed=0, view="Immersive")
        self.do("advance", hours=1)
        state = self.reload()
        self.assertEqual(self.record()["status"], "Done")
        self.assertFalse(state["agency"]["records"])
        self.assertNotIn("second cue", A.compact(state))
        with self.assertRaises(ValueError):
            A.preview(self.s, "elena")
        self.do("agencyPlan", id="elena")
        app.init()
        self.reload()
        self.assertIsNone(A.in_flight(self.s))
        self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")

    def test_automatic_dispatch_with_manual_time_and_day_limit(self):
        self.model(auto=True, limit=2)
        with patch.object(
            P,
            "text",
            side_effect=lambda cfg, m: answer(
                json.loads(m[1]["content"]), "Write a private journal entry"
            ),
        ) as fn:
            for _ in range(4):
                self.do("advance", hours=1)
                app.run_job()
            self.assertEqual(fn.call_count, 1)
            self.assertEqual(self.record()["status"], "Done")
            self.do("advance", hours=9)
            app.run_job()
            self.do("advance", hours=8)
            app.run_job()
            self.assertEqual(A.count(self.s), 2)
            self.do("advance", hours=6)
            self.assertFalse(app.run_job())
            self.assertEqual(fn.call_count, 3)
            self.assertGreater(
                len({z["who"][0] for z in self.s["agency"]["records"]}), 1
            )
            self.do("advance", hours=48)
            self.assertEqual(
                len([j for j in self.s["jobs"] if j["status"] == "Queued"]), 1
            )
            self.assertTrue(app.run_job())
            self.assertFalse(app.run_job())
            self.assertEqual(fn.call_count, 4)

    def test_mode_toggle_does_not_reset_attempts(self):
        self.enable(mode="Local", limit=1)
        self.do("agencyPlan", id="elena")
        self.assertEqual(A.count(self.s), 1)
        self.model(limit=1)
        self.assertEqual(A.count(self.s), 0)
        self.decide(answer)
        self.enable(mode="Local", limit=1)
        self.assertEqual(A.count(self.s), 1)
        self.enable(limit=1)
        self.assertEqual(A.count(self.s), 1)
        with self.assertRaises(ValueError):
            self.do("agencyPlan", id="jade")
        self.do("advance", hours=6)
        self.assertEqual(A.count(self.s), 0)

    def test_route_change_and_checkpoint_require_reenabling(self):
        self.model(auto=True, chat=True, dialogue=True)
        self.decide(answer)
        checkpoint = self.do("checkpoint", name="AI in use")
        self.do("config", text_model="new-writer")
        self.assertEqual(self.record()["status"], "Cancelled")
        self.assertEqual(self.s["agency"]["mode"], "Local")
        self.assertFalse(self.s["agency"]["auto"])
        self.do("restore", save=checkpoint)
        self.assertEqual(self.record()["status"], "Cancelled")
        self.assertEqual(self.s["agency"]["mode"], "Local")
        self.assertFalse(any(self.s["agency"][k] for k in ("chat", "dialogue", "auto")))

    def test_project_continuity_and_separate_reset_scopes(self):
        self.model()
        for n, title in enumerate(
            [
                "Begin a personal project in the library",
                "Continue Ledger",
                "Finish Ledger",
            ]
        ):
            self.decide(
                lambda x: answer(
                    x,
                    title,
                    diary="Step " + str(n),
                    project="Ledger",
                    message="A book for us",
                )
            )
            self.assertEqual(self.record()["method"], "AI")
            self.do("advance", hours=1)
            self.assertEqual(len(self.s["agency"]["projects"]["elena"]["steps"]), n + 1)
            app.init()
            self.reload()
        self.assertIn("A book for us", S.offline(self.s, "elena", "Your project?"))
        self.assertNotIn("A book for us", A.compact(S.context(self.s, "elena", True)))
        self.assertFalse(
            any(o["kind"] == "Project" for o in A.dossier(self.s, "elena")["options"])
        )
        self.do("resetResident", id="elena", mode="personality", confirm=True)
        self.assertIn("elena", self.s["agency"]["projects"])
        self.do("resetResident", id="elena", mode="progress", confirm=True)
        self.assertNotIn("elena", self.s["agency"]["projects"])
        self.assertFalse(A.completed(self.s, "elena"))

    def test_assignment_precedes_reserved_turn_and_coaching_requires_presence(self):
        s = self.s
        s["time"] = 19
        s["location"] = "Practice room"
        s["view"] = "Immersive"
        self.person()["hold"] = 22
        E.lesson(
            s,
            dict(
                id="elena",
                skill="Service",
                mentor="vivian",
                duration=1,
                brief="CLASSIFIED-BRIEF",
            ),
        )
        self.person("vivian").update(hold=22, room="Library")
        S.advance(s, 1)
        self.assertEqual(s["tasks"][0]["state"], "Ready")
        self.assertEqual(self.person("vivian")["room"], "Library")
        self.assertFalse(s["tasks"][0].get("coached"))
        with app.db() as c:
            self.assertNotIn("CLASSIFIED-BRIEF", A.compact(app.view(c, s)["events"]))
        before = self.person()["skills"]["Service"]
        E.review(s, dict(task=s["tasks"][0]["id"], result="approve"))
        self.assertEqual(
            self.person()["skills"]["Service"],
            before + 2 + round((100 - before) * 0.06),
        )

    def test_wait_for_resident_hold_and_cancel_on_stop(self):
        self.model()
        self.decide(lambda x: answer(x, "Play a duet with Vivian"))
        self.do("move", id="vivian", room="Garden")
        self.do("advance", hours=1)
        self.assertEqual(self.record()["status"], "Planned")
        self.do("advance", hours=1)
        self.assertEqual(self.record()["status"], "Done")
        self.decide(lambda x: answer(x, "Write a private journal entry"))
        self.do("stop")
        self.assertEqual(self.record()["status"], "Cancelled")
        self.do("resume")
        self.do("advance", hours=1)
        self.assertEqual(self.record()["status"], "Cancelled")

    def test_personalized_lesson_requires_both_assignment_and_approval(self):
        self.do(
            "course",
            name="Bell ritual",
            description="Read a bell cue",
            first="One",
            middle="Two",
            advanced="Three",
        )
        self.do("profile", id="elena", focus="Bell ritual")
        self.model()
        brief = "Greet me after the second chime. Wait for my nod."

        def suggest(x):
            return answer(
                x,
                "Propose my own lesson",
                skill="Bell ritual",
                brief=brief,
                message="May I try our ritual again?",
            )

        self.assertEqual(
            A.dossier(self.s, "elena")["packet"]["training"]["Bell ritual"],
            "Read a bell cue",
        )
        self.decide(suggest)
        self.do("advance", hours=1)
        self.assertFalse(self.s["tasks"])
        letter = self.s["life"]["letters"][0]
        self.assertEqual(letter["kind"], "Proposal")
        self.assertEqual(letter["brief"], brief)
        self.do("respond", id=letter["id"], choice="Accept")
        self.assertEqual(self.s["tasks"][0]["brief"], brief)
        self.assertEqual(self.s["tasks"][0]["state"], "Assigned")
        self.do("advance", hours=1)
        self.assertEqual(self.person()["skills"]["Bell ritual"], 0)
        self.do(
            "review",
            task=self.s["tasks"][0]["id"],
            result="approve",
            feedback="Keep the silence longer",
        )
        self.assertGreater(self.person()["skills"]["Bell ritual"], 0)
        self.assertIn(
            "Keep the silence longer",
            A.dossier(self.s, "elena")["packet"]["cues"]["T0"][1],
        )

    def test_background_clock_drives_ai_without_a_browser(self):
        self.model(auto=True, limit=4)
        self.do("settings", name="Home", title="Sir", speed=24, view="Observer")
        start = self.s["clock"]
        app.update_time(start + 151)
        self.reload()
        self.assertIsNotNone(A.in_flight(self.s))
        with patch.object(
            P,
            "text",
            side_effect=lambda cfg, m: answer(
                json.loads(m[1]["content"]), "Write a private journal entry"
            ),
        ) as fn:
            app.run_job()
            fn.assert_called_once()
            app.update_time(start + 301)
            self.reload()
            self.assertEqual(self.record()["method"], "AI")
            self.assertEqual(self.record()["status"], "Done")
            self.assertFalse(app.run_job())

    def test_correction_survives_approval_and_expires_with_rule(self):
        self.enable(mode="Local", auto=False)
        self.lesson()
        self.do("advance", hours=2)
        task = self.s["tasks"][0]["id"]
        self.do(
            "review", task=task, result="revise", feedback="Wait for the green ribbon"
        )
        self.do("advance", hours=2)
        self.do("review", task=task, result="approve", feedback="Good timing")
        self.do("advance", hours=48)
        cues = A.dossier(self.s, "elena")["packet"]["cues"]
        self.assertIn("green ribbon", cues["R0"][1])
        self.assertIn("Good timing", cues["T0"][1])
        self.assertNotIn("green ribbon", A.compact(S.context(self.s, "elena", True)))
        self.do("forgetRule", id="elena", item=self.person()["rules"][0]["id"])
        self.assertNotIn("R0", A.dossier(self.s, "elena")["packet"]["cues"])

    def test_peer_edit_prevents_stale_dialogue_call(self):
        self.model(dialogue=True)

        def edit(x):
            self.do("profile", id="vivian", limits="Changed between calls")
            return answer(x, "Rehearse with Vivian")

        self.assertEqual(self.decide(edit), 1)
        self.assertFalse(self.s["agency"]["records"])
        self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")
