"""Provider admission regressions on loopback HTTP servers; no real keys or paid calls."""
import json
from email.utils import formatdate
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

from test_agency import DecisionCase, answer
from test_devotion import P, app


class Writer(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.headers.get("Authorization"), data["model"]))
        status = self.server.statuses.pop(0) if self.server.statuses else 200
        if status == 429:
            response = {"error": {"code": "rate_limit", "message": "PRIVATE_FIXTURE_RESPONSE"}}
        elif self.server.decision and len(self.server.calls) == 1:
            packet = json.loads(data["messages"][1]["content"])
            response = {"choices": [{"message": {"content": answer(
                packet, "Rehearse with Vivian", diary="A neutral practice plan.",
                goal="Practice timing."
            )}}]}
        else:
            response = {"choices": [{"message": {"content": "OK"}}]}
        raw = json.dumps(response).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(raw)))
        if status == 429 and self.server.retry_after is not None:
            self.send_header("Retry-After", self.server.retry_after)
        self.end_headers()
        self.wfile.write(raw)


class ProviderCooldown(DecisionCase):
    def setUp(self):
        super().setUp()
        self.mono = 1000
        self.wall = 1_800_000_000
        cooldowns = P.Cooldowns(clock=lambda: self.mono, wall=lambda: self.wall)
        scope = patch.object(P, "_cooldowns", cooldowns)
        scope.start()
        self.addCleanup(scope.stop)

    def server(self, statuses=(), retry_after="90", decision=False):
        server = ThreadingHTTPServer(("127.0.0.1", 0), Writer)
        server.calls = []
        server.statuses = list(statuses)
        server.retry_after = retry_after
        server.decision = decision
        url = self.start(server) + "/v1"
        return server, url

    def cfg(self, url, key="fixture-one", model="fixture"):
        return {**P.DEFAULTS, "text_url": url, "text_key": key, "text_model": model}

    def ask(self, cfg):
        return P.text(cfg, [{"role": "user", "content": "Reply OK"}])

    def test_second_writer_429_keeps_decision_and_blocks_next_request(self):
        writer, url = self.server((200, 429), decision=True)
        self.do("config", text_url=url, text_key="fixture-one", text_model="fixture")
        self.enable(dialogue=True)
        self.do("agencyPlan", id="elena")
        self.assertTrue(app.run_job())
        self.reload()
        self.assertEqual(self.record()["method"], "AI")
        self.assertIn("Local dialogue", self.record()["notice"])
        self.assertEqual(len(self.s["agency"]["records"]), 1)
        self.assertEqual(len(writer.calls), 2)
        self.assertNotIn("PRIVATE_FIXTURE_RESPONSE", json.dumps(self.reload()))
        with self.assertRaisesRegex(ValueError, "cooldown.*no request sent"):
            self.ask(self.cfg(url, model="different-model"))
        self.assertEqual(len(writer.calls), 2)
        # Independent credentials and endpoint still work.
        self.assertEqual(self.ask(self.cfg(url, key="fixture-two")), "OK")
        other, other_url = self.server()
        self.assertEqual(self.ask(self.cfg(other_url)), "OK")
        self.assertEqual(len(other.calls), 1)
        with app.db() as c:
            state = app.load(c)
            before = state["time"]
            state.update(speed=60, clock=1000)
            app.save(c, state)
        app.update_time(1060)
        self.reload()
        self.assertEqual(self.s["time"], before + 1)
        self.assertEqual(len(writer.calls), 3)
        # Estate time and host wall time are not the cooldown clock.
        self.wall += 86400
        self.mono += 89
        with self.assertRaisesRegex(ValueError, "no request sent"):
            self.ask(self.cfg(url))
        self.assertEqual(len(writer.calls), 3)
        self.mono += 1
        self.assertEqual(self.ask(self.cfg(url)), "OK")
        self.assertEqual(len(writer.calls), 4)

    def test_first_writer_429_falls_back_without_replay(self):
        writer, url = self.server((429,))
        self.do("config", text_url=url, text_key="fixture-one", text_model="fixture")
        self.enable(dialogue=True)
        self.do("agencyPlan", id="elena")
        self.assertTrue(app.run_job())
        self.reload()
        self.assertEqual(self.record()["method"], "Fallback")
        self.assertIn("429", self.record()["notice"])
        self.assertEqual(len(writer.calls), 1)
        with self.assertRaisesRegex(ValueError, "cooldown.*no request sent"):
            self.ask(self.cfg(url))
        self.assertEqual(len(writer.calls), 1)
        self.assertFalse(app.run_job())


    def test_http_date_cooldown_uses_monotonic_elapsed_time(self):
        writer, url = self.server((429,), retry_after=formatdate(self.wall + 45, usegmt=True))
        with self.assertRaisesRegex(ValueError, "429"):
            self.ask(self.cfg(url))
        self.wall -= 3600
        self.mono += 44
        with self.assertRaisesRegex(ValueError, "1 second"):
            self.ask(self.cfg(url))
        self.assertEqual(len(writer.calls), 1)
        self.mono += 1
        self.assertEqual(self.ask(self.cfg(url)), "OK")

    def test_invalid_or_missing_header_uses_default_and_other_errors_do_not(self):
        for header in (None, "not-a-date", "-45"):
            writer, url = self.server((429,), retry_after=header)
            with self.assertRaisesRegex(ValueError, "429"):
                self.ask(self.cfg(url))
            self.mono += 29
            with self.assertRaisesRegex(ValueError, "no request sent"):
                self.ask(self.cfg(url))
            self.assertEqual(len(writer.calls), 1)
            self.mono += 1
            self.assertEqual(self.ask(self.cfg(url)), "OK")
        writer, url = self.server((401,))
        with self.assertRaisesRegex(ValueError, "401"):
            self.ask(self.cfg(url))
        self.assertEqual(self.ask(self.cfg(url)), "OK")

    def test_long_header_does_not_sleep_or_resume_early(self):
        writer, url = self.server((429,), retry_after="172800")
        with self.assertRaisesRegex(ValueError, "429"):
            self.ask(self.cfg(url))
        self.mono += 86400
        with self.assertRaisesRegex(ValueError, "no request sent"):
            self.ask(self.cfg(url))
        self.assertEqual(len(writer.calls), 1)
        self.mono += 86400
        self.assertEqual(self.ask(self.cfg(url)), "OK")

    def test_scope_and_capacity_do_not_expose_credentials_or_evict_active_limits(self):
        limiter = P._cooldowns
        limiter.LIMIT = 1
        a = limiter.identity("https://EXAMPLE.invalid:443/v1", "fixture-one")
        self.assertEqual(a, limiter.identity("https://example.invalid/other", "fixture-one"))
        self.assertNotEqual(a, limiter.identity("https://example.invalid/v1", "fixture-two"))
        self.assertNotEqual(a, limiter.identity("https://different.invalid/v1", "fixture-one"))
        self.assertNotIn(b"fixture-one", a)
        b = limiter.identity("https://example.invalid/v1", "fixture-two")
        limiter.record(a, "60")
        limiter.record(b, "120")
        self.assertEqual(len(limiter.deadlines), 1)
        for scope in (a, b):
            with self.assertRaisesRegex(ValueError, "no request sent"):
                limiter.check(scope)
        self.mono += 61
        with self.assertRaisesRegex(ValueError, "no request sent"):
            limiter.check(b)
        self.mono += 59
        limiter.check(a)
        limiter.check(b)
