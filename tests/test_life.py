"""Persistence and simulation contracts for Prototype 3."""

import copy
import json
import random
from unittest.mock import patch

from test_devotion import Base, E, P, S, app

import life
import scenes


class Life(Base):
    def routine(self, **values):
        self.do(
            "lifeSettings",
            **{**dict(speed=0, practice=True, social=True, cadence="Normal"), **values},
        )

    def test_clock_catchup_with_local_only(self):
        self.routine(speed=60, cadence="Eager")
        now = self.s["clock"]
        app.init()
        app.update_time(now + 24 * 60)
        self.reload()
        x = self.s["life"]
        self.assertTrue(all(x["tally"].values()))
        self.assertTrue(
            any(e["kind"] == "Outcome" and e["lines"] for e in self.s["events"])
        )
        self.assertFalse(self.s["jobs"])
        self.assertLessEqual(len(x["letters"]), 4)
        self.assertEqual(len({z["who"][0] for z in x["letters"]}), len(x["letters"]))
        self.do("readLife")
        self.assertFalse(any(self.s["life"]["tally"].values()))
        self.assertEqual(x["letters"], self.s["life"]["letters"])
        self.do("stop")
        app.update_time(now + 90000)
        self.assertEqual(self.reload()["time"], 42)

    def test_independent_toggles(self):
        self.routine(cadence="Off", practice=False, social=False)
        self.do("advance", hours=48)
        self.assertFalse(any(self.s["life"]["tally"].values()))
        self.lesson()
        self.do("advance", hours=2)
        self.assertEqual(self.s["tasks"][0]["state"], "Ready")

    def test_twelve_week_bonds_and_bounded_inbox(self):
        S.advance(self.s, 24 * 84)
        x = self.s["life"]
        self.assertLessEqual(len(x["letters"]), 48)
        self.assertLessEqual(len(x["plans"]), 2)
        self.assertGreater(
            len({link["warmth"] for link in self.s["links"].values()}), 1
        )
        self.assertTrue(any(link.get("score") for link in self.s["links"].values()))
        for bond in self.s["links"].values():
            self.assertLessEqual(len(bond["recent"]), 4)
        self.assertTrue(
            all(
                z["status"] == "Expired"
                for z in x["letters"]
                if z["until"] <= self.s["time"]
            )
        )

    def test_focus_and_bonus_approval_only(self):
        self.routine(social=False, cadence="Off")
        self.do("profile", id="elena", focus="Service", ambition=100)
        start = self.person()["skills"]["Service"]
        self.do("advance", hours=48)
        self.assertEqual(self.person()["skills"]["Service"], start)
        self.assertEqual(self.person()["study"]["Service"]["bonus"], 3)
        t = self.lesson()
        self.do("advance", hours=2)
        self.do("review", task=t, result="revise", feedback="Again.")
        self.assertEqual(self.person()["study"]["Service"]["bonus"], 3)
        self.do("advance", hours=2)
        self.do("review", task=t, result="approve")
        self.assertEqual(
            self.person()["skills"]["Service"],
            start + 2 + round((100 - start) * 0.06) + 1 + 3,
        )
        self.assertEqual(self.person()["study"]["Service"]["bonus"], 0)
        self.assertEqual(self.s["tasks"][0]["bonus"], 3)

    def test_postpone_and_accept_invitation_once(self):
        self.routine(social=False, practice=False)
        self.do("advance", hours=2)
        item = self.s["life"]["letters"][0]
        i = item["who"][0]
        self.assertEqual(item["body"], self.s["chats"][i][-1]["body"])
        self.do("respond", choice="Later", id=item["id"])
        with self.assertRaises(ValueError):
            self.do("respond", choice="Accept", id=item["id"])
        self.do("advance", hours=12)
        self.do("respond", choice="Accept", id=item["id"])
        self.assertEqual(self.s["location"], item["room"])
        self.assertEqual(self.person(i)["room"], item["room"])
        with self.assertRaises(ValueError):
            self.do("respond", choice="Accept", id=item["id"])

    def test_choice_to_assign_independent_practice(self):
        self.routine(social=False)
        for i in self.s["people"]:
            self.do(
                "profile",
                id=i,
                initiative=100 if i == "elena" else 0,
                ambition=100 if i == "elena" else 0,
            )
        self.do("advance", hours=2)
        x = self.s["life"]["letters"][0]
        self.assertEqual(x["kind"], "Demonstration")
        self.do("respond", id=x["id"], choice="Accept")
        self.assertEqual(self.s["tasks"][0]["brief"], x["brief"])
        self.do("advance", hours=1)
        self.assertEqual(self.s["tasks"][0]["state"], "Ready")

    def test_joint_meetings_and_audience(self):
        self.routine(practice=False, cadence="Eager")
        self.do("advance", hours=48)
        x = next(
            z
            for z in self.s["life"]["letters"]
            if z["kind"] == "Together" and z["status"] == "Open"
        )
        self.do("respond", id=x["id"], choice="Accept")
        room = self.s["location"]
        audience = [i for i, r in self.s["people"].items() if r["room"] == room]
        messages = self.s["chats"]["room/" + room]
        self.assertEqual(x["who"], [m["author"] for m in messages[-2:]])
        self.assertTrue(all(m["audience"] == audience for m in messages[-2:]))

    def test_zero_drives_and_muted_asks(self):
        self.do("profile", id="elena", initiative=0, ambition=0, sociability=0)
        self.do("advance", hours=48)
        self.assertFalse(self.person()["study"])
        self.assertFalse(any("elena" in x["who"] for x in self.s["life"]["letters"]))
        self.assertTrue(
            all(
                not bond["meetings"]
                for bond in self.s["links"].values()
                if "elena" in (bond["a"], bond["b"])
            )
        )

    def test_defer_when_reserved_and_repair_rivalry(self):
        s = self.s
        bond = E.pair(s, "jade", "claire")
        bond["tension"] = 72
        plan = dict(
            who=["jade", "claire"],
            kind="Repair",
            at=19,
            title="Olive branch",
            room="Garden",
        )
        s["life"]["plans"] = [plan]
        self.person("jade")["hold"] = 20
        S.advance(s, 1)
        self.assertIn(plan, s["life"]["plans"])
        S.advance(s, 1)
        self.assertNotIn(plan, s["life"]["plans"])
        self.assertLess(bond["tension"], 72)
        self.assertIn("garden path", self.person("jade")["journal"][0]["body"])

    def test_private_context_and_immersive(self):
        self.routine(social=False, practice=False)
        for i in self.s["people"]:
            self.do("profile", id=i, signature="TEST-SIGNATURE", voice="measured")
        self.do("advance", hours=2)
        i = self.s["life"]["letters"][0]["who"][0]
        public = S.context(self.s, i, True)
        self.assertNotIn("TEST-SIGNATURE", json.dumps(public))
        self.assertNotIn("requests", public)
        self.assertEqual(public["voice"], "measured")
        self.assertIn(
            "TEST-SIGNATURE", scenes.build(self.s, i, i)["messages"][0]["content"]
        )
        self.do("settings", name="House", title="Sir", view="Immersive", speed=0)
        self.assertFalse(self.reload()["life"]["plans"])
        self.assertEqual(set(self.reload()["life"]["tally"]), {"letters"})

    def test_plans_and_relationships_are_discussable(self):
        s = self.s
        life.propose(s, "elena", "vivian", random.Random(0))
        self.assertIn("Vivian", S.offline(s, "elena", "Tell me your plans."))
        self.assertIn("Vivian", S.offline(s, "elena", "How do you feel about Vivian?"))
        self.assertNotIn("personal plans", S.context(s, "elena", True))
        self.assertTrue(S.context(s, "elena")["personal plans"])


class Characters(Base):
    def reset(self, mode="full", i="elena"):
        return self.do("resetResident", mode=mode, id=i, confirm=True)

    def test_save_draft_update_and_delete(self):
        d = dict(
            name="Petra",
            age=37,
            voice="wry",
            focus="Service",
            skills=dict(Service=42),
            sociability=50,
            photos=["secret"],
            memories=["private"],
        )
        i = self.do("draft", data=d)
        self.assertNotIn("photos", self.s["drafts"][0]["data"])
        self.assertNotIn("memories", self.s["drafts"][0]["data"])
        d["role"] = "Tutor"
        self.do("draft", id=i, data=d)
        self.assertEqual(len(self.s["people"]), 4)
        self.assertEqual(len(self.s["drafts"]), 1)
        self.do("draft", id=i, delete=True)
        self.assertFalse(self.s["drafts"])

    def test_invalid_draft_and_actions(self):
        for data in [
            dict(age=20),
            dict(initiative=101),
            dict(skills={"x": 10}),
            dict(focus="Unknown"),
        ]:
            with self.assertRaises(ValueError):
                self.do("draft", data=dict(name="A", **data))
        with self.assertRaises(ValueError):
            self.do("profile", id="elena", ambition=-2)
        with self.assertRaises(ValueError):
            self.do("resetResident", id="elena", mode="full")
        self.assertFalse(self.reload()["saves"])

    def test_three_reset_modes_and_rollback(self):
        skills = copy.deepcopy(self.person()["skills"])
        primary = self.person()["refs"]
        self.do("profile", id="elena", role="Edited", limits="Keep this.", romance=True)
        self.lesson()
        self.do("advance", hours=2)
        self.reset("personality")
        self.assertEqual(self.person()["role"], "Apprentice")
        self.assertTrue(self.s["tasks"])
        self.do("profile", id="elena", role="New role")
        self.do(
            "review", task=self.s["tasks"][0]["id"], result="approve", privilege="Award"
        )
        self.do("advance", hours=24)
        other = copy.deepcopy(self.person("jade"))
        token = self.reset("progress")
        self.assertEqual(self.person()["role"], "New role")
        self.assertEqual(self.person()["skills"], skills)
        self.assertEqual(self.person()["refs"], primary)
        self.assertTrue(self.person()["romance"])
        self.assertEqual(self.person()["limits"], "Keep this.")
        self.assertEqual(self.person("jade"), other)
        self.assertFalse(self.person()["privileges"])
        self.assertFalse(self.person()["study"])
        self.assertEqual(len(self.s["chats"]["elena"]), 1)
        self.assertFalse(self.s["tasks"])
        self.assertFalse(
            any(
                "elena" in p["who"]
                for p in self.s["life"]["letters"] + self.s["life"]["plans"]
            )
        )
        self.do("restore", save=token)
        self.assertTrue(self.person()["privileges"])
        self.reset()
        self.assertEqual(self.person()["role"], "Apprentice")
        self.assertEqual(self.person()["skills"], skills)

    def test_starting_skills_and_custom_baseline(self):
        i = self.do(
            "profile",
            name="Gia",
            age=36,
            voice="wry",
            skills={"Service": 35},
            focus="Service",
        )
        self.do("profile", id=i, voice="poetic")
        self.reset(i=i)
        self.assertEqual(self.person(i)["voice"], "wry")
        self.assertEqual(self.person(i)["skills"]["Service"], 35)
        self.do("profile", id=i, voice="formal")
        self.reset("mark", i)
        self.do("profile", id=i, voice="plain")
        self.reset(i=i)
        self.assertEqual(self.person(i)["voice"], "formal")

    def test_custom_focus_retirement(self):
        k = "Private bows"
        self.do(
            "course",
            name=k,
            description="Bows",
            first="One",
            middle="Two",
            advanced="Three",
        )
        self.do("profile", id="elena", focus=k)
        self.do("draft", data=dict(name="Mira", focus=k, skills={k: 0}))
        self.reset("mark")
        self.do("advance", hours=24)
        self.do("course", name=k, remove=True)
        self.reset("full")
        self.assertEqual(self.person()["focus"], "")
        self.assertNotIn(k, self.s["drafts"][0]["data"]["skills"])
        self.do("advance", hours=48)

    def test_reset_revokes_active_mentor_without_deleting_student(self):
        self.lesson()
        self.reset(i="vivian")
        self.assertFalse(self.s["tasks"][0]["mentor"])
        self.assertFalse(self.person()["mentor"])
        self.do("advance", hours=2)
        self.assertEqual(self.s["tasks"][0]["state"], "Ready")

    def test_ai_author_private_idea_only_and_rejects_forced_opt_in(self):
        self.provider()
        self.do("authorDraft", idea="A gardener who loves opera.")
        self.assertNotIn("idea", self.reload()["jobs"][0])
        data = dict(
            name="June",
            role="Gardener",
            traits="Loyal",
            age=35,
            look="Grey curls",
            greeting="Hello",
            romance=True,
            memories=["invented"],
            focus="Service",
            skills={"Service": 54},
        )
        with patch.object(
            P, "text", return_value="```json\n" + json.dumps(data) + "\n```"
        ) as model:
            app.run_job()
            args = model.call_args.args
            self.assertNotIn("Vivian", str(args[1]))
            self.assertIn("A gardener", str(args[1]))
        self.reload()
        self.assertEqual(self.s["jobs"][0]["status"], "Complete")
        self.assertEqual(len(self.s["people"]), 4)
        self.assertEqual(self.s["drafts"][0]["data"]["skills"]["Service"], 54)
        self.assertFalse(self.s["drafts"][0]["data"]["romance"])
        self.assertNotIn("memories", self.s["drafts"][0]["data"])

    def test_ai_author_bad_response_and_queue_guard(self):
        self.provider()
        self.do("authorDraft", idea="Make an archivist.")
        with self.assertRaises(ValueError):
            self.reset()
        app.run_job()
        self.reload()
        self.assertEqual(self.s["jobs"][0]["status"], "Failed")
        self.assertFalse(self.s["drafts"])
        self.assertFalse(self.reload()["saves"])
