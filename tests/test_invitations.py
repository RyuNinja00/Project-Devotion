"""Prototype 5 clock, privacy, two independent decisions and the background worker."""

import json
from unittest.mock import patch

from test_agency import DecisionCase, answer
from test_devotion import E, P, S, V, app

import agency as A
import invitations as I
import scenes


def choose(x, prefix, msg="A note", **kw):
    title = next(t for t in x["options"].values() if t.startswith(prefix))
    return answer(x, title, message=msg, **kw)


class Invitations(DecisionCase):
    def start_pair(self, **kw):
        self.model(selected=["elena", "vivian"], invites=True, **kw)

    def letter(self, i, prefix, msg="Join me by the piano."):
        self.decide(lambda x: choose(x, prefix, msg), i)
        self.assertEqual(self.record()["method"], "AI")
        self.do("advance", hours=A.due(self.s) - self.s["time"])
        self.assertEqual(self.record()["status"], "Done")
        return self.s["agency"]["threads"][0]

    def test_independent_reply_counter_and_outcome(self):
        self.do("memory", id="elena", text="My hidden cue")
        self.do("memory", id="vivian", text="My private reminder")
        self.start_pair(dialogue=True)
        self.letter("elena", "Offer Vivian a duet")
        p = A.dossier(self.s, "vivian")["packet"]
        self.assertIn("Join me by the piano.", p["cues"]["N0"][1])
        self.assertNotIn("My hidden cue", A.compact(p))
        self.assertIn("My private reminder", A.compact(p))
        self.assertNotIn("N0", A.dossier(self.s, "jade")["packet"]["cues"])
        x = self.letter(
            "vivian", "Suggest to Elena instead · a match", "What about a rematch?"
        )
        self.assertEqual(x["to"], "elena")
        self.assertEqual(x["status"], "Waiting")
        self.assertNotIn("score", E.pair(self.s, *x["who"]))
        prompts = []

        def accept(packet):
            prompts.append(packet)
            if "cast" in packet:
                return "I saved the chalk.\nHave you saved your nerve?"
            self.assertNotIn("Suggest to", A.compact(packet["options"]))
            return choose(packet, "Accept Vivian", "You break first.", sources=["N1"])

        self.assertEqual(self.decide(accept), 2)
        self.assertIn("What about a rematch?", A.compact(prompts[1]))
        for hidden in ["My hidden cue", "My private reminder", "I left a pause"]:
            self.assertNotIn(hidden, A.compact(prompts[1]))
        self.do("advance", hours=1)
        x = I.live(self.s, "vivian")
        self.assertEqual(x["status"], "Booked")
        self.assertIn("Billiard", S.offline(self.s, "elena", "your plans").title())
        self.assertEqual(A.count(self.s), 3)
        self.assertNotIn("lines", self.reload()["agency"]["threads"][0])
        app.init()
        self.reload()
        self.do("advance", hours=x["when"] - self.s["time"])
        x = self.s["agency"]["threads"][0]
        self.assertEqual(x["status"], "Kept")
        self.assertEqual(len(x["notes"]), 3)
        self.assertEqual(sum(E.pair(self.s, *x["who"])["score"].values()), 1)
        scene = E.find(self.s["events"], x["event"])
        self.assertEqual(scene["lines"][0], ["elena", "I saved the chalk."])
        for i in x["who"]:
            self.assertIn(
                "took the last one", A.dossier(self.s, i)["packet"]["cues"]["P0"][1]
            )
            self.assertIn("took the last one", S.offline(self.s, i, "Your invitation?"))
            self.assertIn(
                "took the last one", A.compact(scenes.build(self.s, i, i)["messages"])
            )
            self.assertNotIn("invitations", S.context(self.s, i, True))
        self.assertNotIn("took the last one", A.compact(S.context(self.s, "jade")))

    def test_meeting_can_prompt_a_personal_request(self):
        self.start_pair()
        # No pre-existing player request occupying the writer's slot at 8 PM.
        self.do("lifeSettings", speed=0, practice=True, social=True, cadence="Off")
        self.letter("elena", "Offer Vivian a duet")
        x = self.letter("vivian", "Accept Elena", "I’ll join you.")
        self.do("advance", hours=x["when"] - self.s["time"])
        self.do("lifeSettings", speed=0, practice=True, social=True, cadence="Normal")
        self.assertIn("Kept", A.recent(self.s, "elena")[0]["outcome"])
        self.assertNotIn("Waiting", A.recent(self.s, "vivian")[0]["outcome"])
        self.decide(
            lambda p: choose(
                p,
                "Invite " + self.s["title"] + " to discuss",
                "Will you hear what I learned?",
                sources=["P0"],
            )
        )
        self.assertEqual(self.record()["kind"], "Debrief")
        self.do("advance", hours=A.due(self.s) - self.s["time"])
        letter = self.s["life"]["letters"][0]
        self.assertEqual(letter["body"], "Will you hear what I learned?")
        self.assertEqual(letter["who"], ["elena"])
        self.do("respond", id=letter["id"], choice="Accept")
        self.assertEqual(self.s["location"], "Garden")
        self.assertFalse(I.followup(self.s, "elena", self.s["time"]))
        self.assertTrue(I.followup(self.s, "vivian", self.s["time"]))

    def test_rehearsal_earns_credit_once(self):
        self.start_pair()
        self.letter("elena", "Offer Vivian a rehearsal")
        x = self.letter("vivian", "Accept Elena", "I’ll listen for your pause.")
        self.assertEqual(x["skill"], "Protocol")
        skill = x["skill"]
        levels = [self.person(i)["skills"][skill] for i in x["who"]]
        self.do("advance", hours=x["when"] - self.s["time"])
        self.assertEqual(self.s["agency"]["threads"][0]["status"], "Kept")
        for i, old in zip(x["who"], levels):
            self.assertEqual(self.person(i)["skills"][skill], old)
            self.assertEqual(self.person(i)["lastStudy"], self.s["time"])
        self.assertEqual(self.s["tasks"], [])

    def test_decline_no_booking_and_cooldown(self):
        self.start_pair()
        self.letter("elena", "Offer Vivian a match")
        x = self.letter("vivian", "Decline Elena", "I’d like a quiet evening.")
        self.assertEqual(x["status"], "Declined")
        self.assertFalse(I.live(self.s, "elena"))
        self.assertFalse(I.available(self.s, *x["who"]))
        self.assertFalse(
            any(o["partner"] for o in A.dossier(self.s, "elena")["options"])
        )
        self.assertNotIn("score", E.pair(self.s, *x["who"]))

    def test_wait_and_expire(self):
        self.start_pair()
        x = self.letter("elena", "Offer Vivian a duet")
        self.decide(lambda p: answer(p, "Write a private journal entry"), "vivian")
        self.do("advance", hours=1)
        self.assertEqual(I.owed(self.s, "vivian")["id"], x["id"])
        self.do("advance", hours=35)
        self.assertEqual(self.s["agency"]["threads"][0]["status"], "Expired")
        self.assertIsNone(I.owed(self.s, "vivian"))

    def test_visit_blocks_meeting_until_deadline(self):
        self.start_pair()
        self.letter("elena", "Offer Vivian a duet")
        x = self.letter("vivian", "Accept Elena")
        self.person("elena")["hold"] = x["when"] + 6
        S.advance(self.s, 11)
        self.assertEqual(x["status"], "Missed")
        self.assertNotIn("event", x)

    def test_cancel_active_thread_cancels_staged_reply(self):
        self.start_pair()
        x = self.letter("elena", "Offer Vivian a duet")
        self.decide(lambda p: choose(p, "Accept Elena"), "vivian")
        self.do("callOffInvitation", id=x["id"])
        self.assertEqual(self.record()["status"], "Cancelled")
        self.assertEqual(self.s["agency"]["threads"][0]["status"], "Cancelled")
        with self.assertRaises(ValueError):
            self.do("callOffInvitation", id=x["id"])

    def test_privacy_stop_and_reset(self):
        self.start_pair()
        self.letter("elena", "Offer Vivian a duet", "A note meant for two.")
        self.do(
            "settings", name="Home", title=self.s["title"], view="Immersive", speed=0
        )
        public = self.reload()
        self.assertNotIn("A note meant for two.", json.dumps(public))
        self.assertEqual(public["agency"]["threads"], [])
        self.assertEqual(public["agency"]["socialReady"], [])
        self.do("stop")
        self.assertEqual(self.s["agency"]["threads"][0]["status"], "Cancelled")
        self.do("resume")
        self.do("resetResident", id="vivian", mode="progress", confirm=True)
        self.assertFalse(self.s["agency"]["threads"])
        self.assertFalse(self.s["agency"]["records"])

    def test_changed_limits_or_practice_prevent_meeting(self):
        self.start_pair()
        self.letter("elena", "Offer Vivian a rehearsal")
        self.letter("vivian", "Accept Elena")
        self.do("lifeSettings", practice=False, social=True, cadence="Quiet", speed=0)
        self.assertEqual(self.s["agency"]["threads"][0]["status"], "Cancelled")
        self.do("advance", hours=12)
        self.letter("elena", "Offer Vivian a duet")
        self.do("profile", id="vivian", limits="Quiet mornings.")
        self.assertIsNone(I.owed(self.s, "vivian"))
        self.do("advance", hours=1)
        self.assertEqual(self.s["agency"]["threads"][0]["status"], "Cancelled")

    def test_local_social_turn_uses_no_network(self):
        with patch.object(P, "text") as call:
            self.do("agencyPlan", id="elena", socialTurn=True)
            self.assertEqual(self.record()["kind"], "Offer")
            self.do("advance", hours=1)
            target = self.record()["partner"]
            self.do("agencyPlan", id=target, socialTurn=True)
            self.do("advance", hours=1)
            self.assertIn(self.record()["kind"], ["Accept", "Counter", "Decline"])
            call.assert_not_called()

    def test_ai_upgrade_keeps_selection_and_does_not_opt_in(self):
        self.model(auto=True, selected=["elena"])
        a = self.s["agency"]
        for k in ["invites", "threads", "run"]:
            a.pop(k)
        self.s["version"] = 4
        S.migrate(self.s)
        self.assertFalse(a["invites"])
        self.assertEqual(a["selected"], ["elena"])
        self.assertEqual(self.s["version"], 5)
        self.assertTrue(a["auto"])
        with self.assertRaises(ValueError):
            self.do("agencyPlan", id="elena", socialTurn=True)


class Regression(DecisionCase):
    def test_scheduled_meeting_preempts_same_hour_letter(self):
        s = self.s
        s["time"] = 19
        s["agency"]["auto"] = False
        for i in ["claire", "jade"]:
            self.person(i)["hold"] = 22
        s["life"]["plans"] = [dict(who=["elena", "vivian"], kind="Duet", at=20)]
        S.advance(s, 1)
        self.assertEqual(s["life"]["tally"]["plans"], 1)
        self.assertFalse(s["life"]["letters"])

    def test_missed_evening_does_not_play_next_morning(self):
        self.model()
        self.do("advance", hours=3)
        self.decide(lambda p: answer(p, "Write a private journal entry"))
        self.person()["hold"] = 23
        S.advance(self.s, 10)
        self.assertEqual(self.record()["status"], "Missed")

    def test_changed_bond_prevents_confidence(self):
        self.model()
        with app.db() as c:
            E.pair(self.s, "elena", "vivian")["trust"] = 54
            app.save(c, self.s)
        self.decide(lambda p: answer(p, "Share a confidence with Vivian"))
        E.pair(self.s, "elena", "vivian")["trust"] = 18
        S.advance(self.s, 1)
        self.assertEqual(self.record()["status"], "Cancelled")

    def test_long_entry_carries_goal_and_vote(self):
        self.model()
        self.decide(lambda p: answer(p, diary="X" * 360, goal="Continue the ritual."))
        self.do("advance", hours=1)
        self.do("agencyVote", id=self.record()["id"], vote="More")
        self.assertIn(
            "Continue the ritual. More",
            A.dossier(self.s, "elena")["packet"]["cues"]["D0"][1],
        )

    def test_clock_waits_for_slow_decision_and_catches_up(self):
        self.model()
        self.do("settings", name="Home", title="Sir", view="Observer", speed=60)
        start = self.s["clock"]
        self.do("agencyPlan", id="elena")

        def delayed(cfg, messages):
            app.update_time(start + 121)
            with app.db() as c:
                self.assertEqual(app.load(c)["time"], 18)
            return answer(json.loads(messages[1]["content"]))

        with patch.object(P, "text", side_effect=delayed):
            self.assertTrue(app.run_job())
        app.update_time(start + 122)
        self.reload()
        self.assertEqual(self.s["time"], 20)
        self.assertEqual(self.record()["method"], "AI")
        self.assertEqual(self.record()["status"], "Done")

    def test_clock_recovers_after_backward_host_adjustment(self):
        self.do("settings", name="Home", title="Host", view="Observer", speed=60)
        start = self.s["clock"]
        corrected = start - 3600
        app.update_time(corrected)
        self.reload()
        self.assertEqual(self.s["clock"], corrected)
        self.assertEqual(self.s["time"], 18)
        app.update_time(corrected + 121)
        self.reload()
        self.assertEqual(self.s["time"], 20)

    def test_clock_correction_does_not_advance_manual_or_paused_estate(self):
        for paused, speed in ((False, 0), (True, 60)):
            with self.subTest(paused=paused, speed=speed):
                with app.db() as c:
                    state = app.load(c)
                    state.update(paused=paused, speed=speed, clock=10_000)
                    app.save(c, state)
                self.reload()
                revision = self.s["revision"]
                app.update_time(1_000)
                self.reload()
                self.assertEqual(self.s["clock"], 10_000)
                self.assertEqual(self.s["time"], 18)
                self.assertEqual(self.s["revision"], revision)

    def test_backward_clock_keeps_decision_grace_bounded(self):
        self.model()
        self.do("settings", name="Home", title="Host", view="Observer", speed=60)
        self.do("agencyPlan", id="elena")
        start = self.s["clock"]
        corrected = start - 3600
        app.update_time(corrected)
        self.reload()
        self.assertEqual(self.s["time"], 18)
        self.assertLessEqual(self.s["jobs"][0]["payload"]["graceUntil"], corrected + 180)
        app.update_time(corrected + 121)
        self.reload()
        self.assertEqual(self.s["time"], 18)
        app.update_time(corrected + 185)
        with patch.object(P, "text") as call:
            app.run_job()
            call.assert_not_called()
        self.reload()
        self.assertEqual(self.s["time"], 21)
        self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")

    def test_deferred_clock_has_hard_timeout(self):
        self.model()
        self.do("settings", name="Home", title="Sir", view="Observer", speed=60)
        self.do("agencyPlan", id="elena")
        app.update_time(self.s["clock"] + 185)
        with patch.object(P, "text") as call:
            app.run_job()
            call.assert_not_called()
        self.reload()
        self.assertEqual(self.s["time"], 21)
        self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")


class PlayThrough(DecisionCase):
    def drain(self, fn):
        with patch.object(
            P, "text", side_effect=lambda cfg, m: fn(json.loads(m[1]["content"]))
        ) as call:
            for _ in range(24):
                if not app.run_job():
                    self.reload()
                    return call.call_count
        self.fail("The worker failed to settle")

    def start_run(self, **kw):
        self.do("beginRun", **{**dict(confirm=True, hours=24, cap=4), **kw})

    def test_play_through_with_no_browser_and_manual_preferences(self):
        self.model(auto=False, invites=True)
        self.start_run(hours=8, cap=2)
        self.assertTrue(A.playing(self.s))
        names = []

        def decide(x):
            names.append(x["resident"]["name"])
            if len(names) == 1:
                return choose(x, "Offer ", "Care to join me?")
            self.assertIn("Care to join me?", x["cues"]["N0"][1])
            return choose(x, "Accept ", "Meet me there.")

        self.assertEqual(self.drain(decide), 2)
        self.assertEqual(self.s["time"], 26)
        self.assertEqual(self.s["agency"]["run"]["state"], "Complete")
        x = self.s["agency"]["threads"][0]
        self.assertEqual(x["status"], "Kept")
        self.assertEqual(names, [self.person(i)["name"] for i in x["who"]])
        self.assertFalse(self.s["agency"]["auto"])
        self.assertFalse(V.pending(self.s))

    def test_daily_and_run_caps_and_no_extra_background_calls(self):
        self.model(auto=True, limit=1)
        self.do(
            "settings",
            name="Home",
            title="Sir",
            view="Observer",
            speed=0,
            background=True,
            photoAuto=True,
        )
        self.start_run(cap=6)
        self.assertEqual(
            self.drain(lambda x: answer(x, "Write a private journal entry")), 2
        )
        self.assertEqual(self.s["time"], 42)
        self.assertEqual(A.count(self.s), 1)
        self.assertTrue(all(j["kind"] == "decision" for j in self.s["jobs"]))

    def test_rejects_unconfirmed_or_unbounded_run(self):
        with self.assertRaises(ValueError):
            self.start_run()
        self.model()
        for kw in (dict(confirm=False), dict(hours=25), dict(cap=7), dict(cap=True)):
            with self.assertRaises(ValueError):
                self.start_run(**kw)
        self.start_run()
        for op, kw in (
            ("beginRun", dict(confirm=True, hours=2, cap=1)),
            ("advance", dict(hours=3)),
            ("agencyPlan", dict(id="jade")),
        ):
            with self.assertRaises(ValueError):
                self.do(op, **kw)
        self.do("endRun")
        self.assertFalse(A.playing(self.s))
        self.assertFalse(app.run_job())
        self.assertEqual(self.s["time"], 18)

    def test_malformed_reply_stops_chargeable_work(self):
        self.model()
        self.start_run()
        self.assertEqual(self.drain(lambda p: "invalid"), 1)
        self.assertEqual(self.record()["method"], "Fallback")
        self.assertEqual(self.s["agency"]["run"]["state"], "Stopped")
        self.assertEqual(self.s["time"], 18)

    def test_stop_during_provider_call_never_resumes(self):
        self.model()
        self.start_run()

        def stop(x):
            self.do("stop")
            return answer(x, "Write a private journal entry")

        self.assertEqual(self.drain(stop), 1)
        self.assertFalse(self.s["agency"]["records"])
        self.do("resume")
        self.assertFalse(app.run_job())
        self.assertEqual(self.s["time"], 18)

    def test_restart_never_resumes(self):
        self.model()
        self.start_run()
        app.init()
        self.reload()
        self.assertFalse(A.playing(self.s))
        self.assertFalse(app.run_job())
        self.assertEqual(self.s["agency"]["run"]["state"], "Stopped")
        self.assertEqual(self.s["jobs"][0]["status"], "Cancelled")
