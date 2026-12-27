"""Superseded job lifecycle using neutral, in-process model doubles."""
import concurrent.futures
import json
import threading
from unittest.mock import patch

from test_agency import DecisionCase, answer
from test_devotion import P, V, app


class StaleQueue(DecisionCase):
    def state(self):
        with app.db() as c:
            return app.load(c)

    def job(self, jid):
        return next(j for j in self.state()["jobs"] if j["id"] == jid)

    def test_manual_advance_retires_queued_job_immediately(self):
        self.model()
        jid = self.do("agencyPlan", id="elena")
        self.do("advance", hours=1)
        self.assertEqual(self.job(jid)["status"], "Cancelled")
        self.assertIn("superseded", self.job(jid)["label"])
        self.assertFalse(V.pending(self.state()))
        with patch.object(P, "text") as call:
            self.assertFalse(app.run_job())
            call.assert_not_called()
        # The next choice is not blocked by a phantom queue entry.
        self.do("agencyPlan", id="jade")

    def test_invalid_context_releases_clock_grace_without_waiting(self):
        self.model()
        self.do("settings", name="Home", title="Host", speed=60, view="Observer")
        start = self.state()["clock"]
        jid = self.do("agencyPlan", id="elena")
        self.do("memory", id="elena", text="A revised appointment.")
        app.update_time(start + 61)
        self.assertEqual(self.state()["time"], 19)
        self.assertEqual(self.job(jid)["status"], "Cancelled")
        self.assertFalse(V.pending(self.state()))
        with patch.object(P, "text") as call:
            self.assertFalse(app.run_job())
            call.assert_not_called()

    def test_grace_expiry_cancels_in_flight_request_before_it_returns(self):
        self.model()
        self.do("settings", name="Home", title="Host", speed=60, view="Observer")
        start = self.state()["clock"]
        jid = self.do("agencyPlan", id="elena")
        entered, release = threading.Event(), threading.Event()

        def delayed(cfg, messages):
            entered.set()
            if not release.wait(5):
                raise AssertionError("Fixture did not release request")
            return answer(json.loads(messages[1]["content"]))

        with patch.object(P, "text", side_effect=delayed) as call, \
                concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            task = pool.submit(app.run_job)
            try:
                self.assertTrue(entered.wait(3))
                app.update_time(start + 185)
                self.assertEqual(self.state()["time"], 21)
                self.assertEqual(self.job(jid)["status"], "Cancelled")
                self.assertFalse(V.pending(self.state()))
                # No overlap: the single worker remains occupied until return.
                new = self.do("agencyPlan", id="jade")
                self.assertEqual(self.job(new)["status"], "Queued")
                self.assertFalse(task.done())
                revision = self.state()["revision"]
            finally:
                release.set()
            self.assertTrue(task.result(timeout=5))
            call.assert_called_once()
        self.assertEqual(self.state()["revision"], revision)
        self.assertEqual(self.job(new)["status"], "Queued")
        self.assertFalse(self.state()["agency"]["records"])

    def test_valid_clock_grace_still_defers(self):
        self.model()
        self.do("settings", name="Home", title="Host", speed=60, view="Observer")
        start = self.state()["clock"]
        jid = self.do("agencyPlan", id="elena")
        app.update_time(start + 61)
        self.assertEqual(self.state()["time"], 18)
        self.assertEqual(self.job(jid)["status"], "Queued")

    def test_observed_supersession_cannot_resurrect_before_commit(self):
        self.model(dialogue=True)
        jid = self.do("agencyPlan", id="elena")
        original_goal = self.state()["people"]["elena"]["goal"]
        perform = V.perform

        def writer(cfg, messages):
            self.do("profile", id="elena", goal="A temporary scheduling change.")
            return answer(json.loads(messages[1]["content"]), "Rehearse with Vivian")

        def restore_after_writer(job, cfg, args, active):
            result = perform(job, cfg, args, active)
            # Keep the terminal receipt even if the profile returns to its old value.
            self.do("profile", id="elena", goal=original_goal)
            return result

        with patch.object(P, "text", side_effect=writer) as call, \
                patch.object(V, "perform", side_effect=restore_after_writer):
            self.assertTrue(app.run_job())
            call.assert_called_once()
        self.assertEqual(self.job(jid)["status"], "Cancelled")
        self.assertFalse(self.state()["agency"]["records"])
