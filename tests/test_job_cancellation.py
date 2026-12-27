"""Disposable worker lifecycle tests; requests are synthetic and never leave the process."""
import concurrent.futures
import threading
from unittest.mock import patch

from test_devotion import Base, P, V, app


class JobCancellation(Base):
    def queue_background(self, same_route=False):
        self.do("config", image_mode="ComfyUI",
                image_url="http://127.0.0.1:19001", image_model="fixture",
                text_url=("http://127.0.0.1:19001/v1" if same_route else
                          "http://127.0.0.1:19002/v1"), text_model="fixture")
        # Queue a neutral payload directly: this is a worker test, not a prompt test.
        with app.db() as c:
            s = app.load(c)
            jid = V.queue(s, "photo", "Synthetic background request", {
                "model": "fixture", "prompt": "Neutral fixture", "ids": ["elena"],
                "refs": [], "seed": 1,
            })
            app.save(c, s)
        return jid

    def exercise(self, history, same_route=False):
        job = self.queue_background(same_route=same_route)
        entered, release, replied = threading.Event(), threading.Event(), threading.Event()
        calls = []

        def request(url, path, *args, **kwargs):
            calls.append((url, path))
            if path == "/prompt":
                return {"prompt_id": "fixture"}
            if path == "/history/fixture" and not entered.is_set():
                entered.set()
                if not release.wait(5):
                    raise AssertionError("test did not release mock request")
                return history
            # A follow-up poll or output download after cancellation is a failure.
            raise ValueError("Unexpected post-cancel request")

        def reply(cfg, messages):
            replied.set()
            return "The fixture reply."

        with patch.object(P, "request", side_effect=request), \
                patch.object(P, "graph", return_value={}), \
                patch.object(P, "text", side_effect=reply), \
                patch.object(P.time, "sleep", return_value=None), \
                concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            def worker():
                return app.run_job(), app.run_job()

            task = pool.submit(worker)
            try:
                self.assertTrue(entered.wait(5))
                self.do("chat", thread="elena", message="Is the test ready?")
                # The one general worker is occupied by the in-flight read.
                self.assertFalse(replied.is_set())
                self.do("cancel", job=job)
                with app.db() as c:
                    media_before = c.execute("select count(*) from media").fetchone()[0]
            finally:
                release.set()
            self.assertEqual(task.result(timeout=5), (True, True))
        self.assertTrue(replied.is_set())
        self.assertEqual([path for _, path in calls], ["/prompt", "/history/fixture"])
        with app.db() as c:
            s = app.load(c)
            self.assertEqual(next(j for j in s["jobs"] if j["id"] == job)["status"], "Cancelled")
            self.assertEqual(s["jobs"][0]["status"], "Complete")
            self.assertEqual(c.execute("select count(*) from media").fetchone()[0], media_before)
        self.assertFalse(app.run_job())

    def test_cancel_pending_poll_does_not_poll_again(self):
        self.exercise({})

    def test_cancel_completed_poll_does_not_download(self):
        self.exercise({"fixture": {"outputs": {"13": {"images": [{"filename": "fixture.png"}]}}}})

    def test_cancel_same_host_releases_worker_without_overlap(self):
        self.exercise({}, same_route=True)

    def test_restart_after_acceptance_is_not_replayed(self):
        jid = self.queue_background()
        with app.db() as c:
            s = app.load(c)
            s["jobs"][0]["status"] = "Working"
            app.save(c, s)
        app.init()
        with patch.object(P, "request") as request:
            self.assertFalse(app.run_job())
            request.assert_not_called()
        with app.db() as c:
            job = next(j for j in app.load(c)["jobs"] if j["id"] == jid)
            self.assertEqual(job["status"], "Failed")
            self.assertIn("Verify the provider before retrying", job["error"])

    def test_cancel_during_poll_delay_prevents_next_request(self):
        cfg = {**P.DEFAULTS, "image_mode": "ComfyUI",
               "image_url": "http://127.0.0.1:19001"}
        payload = {"model": "fixture", "prompt": "Neutral fixture",
                   "ids": ["fixture"], "seed": 1}
        state = {"active": True}
        with patch.object(P, "graph", return_value={}), \
                patch.object(P, "request", side_effect=[{"prompt_id": "fixture"}, {}]) as request, \
                patch.object(P.time, "sleep", side_effect=lambda _: state.update(active=False)):
            with self.assertRaises(P.JobCancelled):
                P.render(cfg, payload, [], active=lambda: state["active"])
        self.assertEqual([call.args[1] for call in request.call_args_list],
                         ["/prompt", "/history/fixture"])

    def test_cancel_before_submission_or_after_upload(self):
        cfg = {**P.DEFAULTS, "image_mode": "ComfyUI",
               "image_url": "http://127.0.0.1:19001"}
        payload = {"model": "fixture", "prompt": "Neutral fixture",
                   "ids": ["fixture"], "seed": 1}
        state = {"active": False}
        with patch.object(P, "request") as request:
            with self.assertRaises(P.JobCancelled):
                P.render(cfg, payload, [], active=lambda: state["active"])
            request.assert_not_called()
        state["active"] = True
        def upload(*args, **kwargs):
            state["active"] = False
            return {"name": "fixture.png"}
        with patch.object(P, "request", side_effect=upload) as request:
            with self.assertRaises(P.JobCancelled):
                P.render(cfg, payload, [("image/png", b"fixture")],
                         active=lambda: state["active"])
            self.assertEqual([call.args[1] for call in request.call_args_list],
                             ["/upload/image"])

    def test_cancel_after_submission_does_not_poll_or_replay(self):
        cfg = {**P.DEFAULTS, "image_mode": "ComfyUI",
               "image_url": "http://127.0.0.1:19001"}
        payload = {"model": "fixture", "prompt": "Neutral fixture",
                   "ids": ["fixture"], "seed": 1}
        state = {"active": True}
        def accepted(*args, **kwargs):
            state["active"] = False
            return {"prompt_id": "fixture"}
        with patch.object(P, "graph", return_value={}), \
                patch.object(P, "request", side_effect=accepted) as request:
            with self.assertRaises(P.JobCancelled):
                P.render(cfg, payload, [], active=lambda: state["active"])
            self.assertEqual([call.args[1] for call in request.call_args_list], ["/prompt"])
