"""Neutral chat composer lifecycle tests against a disposable HTTP server."""
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright

import app


class Composer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pw = sync_playwright().start()
        cls.addClassCleanup(cls.pw.stop)
        cls.browser = cls.pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or (
                shutil.which("chromium")
                if not Path("/usr/lib/chromium").is_symlink()
                or Path("/usr/lib/chromium").exists()
                else None
            ),
            args=["--no-sandbox"],
        )
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.enterContext(patch.object(app, "DATA", Path(
            self.enterContext(tempfile.TemporaryDirectory()))))
        self.enterContext(patch.object(app, "ACCESS", "fixture-passphrase"))
        self.enterContext(patch.object(app, "SESSIONS", {}))
        self.enterContext(patch.object(app, "FAILURES", {}))
        app.init()
        self.server = app.Server(("127.0.0.1", 0), app.Handler)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.p = self.browser.new_page(viewport={"width": 1440, "height": 900})
        self.addCleanup(self.p.close)
        self.p.set_default_timeout(4000)
        self.p.goto(f"http://127.0.0.1:{self.server.server_port}")
        self.p.fill("[name=password]", app.ACCESS)
        self.p.locator("#login button").first.click()
        self.wait("!!s")
        self.nav("Messages")
        self.thread("elena")
        self.p.evaluate("""() => {
          const realFetch = window.fetch;
          window.chatPosts = [];
          window.gateNext = false;
          window.fetch = async (url, options) => {
            const chat = url === "/action" && options?.body &&
                         JSON.parse(options.body).action === "chat";
            if (chat) window.chatPosts.push(JSON.parse(options.body));
            const response = await realFetch(url, options);
            if (chat && window.gateNext) {
              window.gateNext = false;
              const fail = await new Promise(resolve => window.releaseChat = resolve);
              window.releaseChat = null;
              if (fail) throw new TypeError("Fixture response was lost.");
            }
            return response;
          };
        }""")

    def wait(self, expression, timeout=4):
        # Chromium may reject Playwright's injected string predicate eval under
        # the application's real CSP. Poll via the same page.evaluate mechanism
        # used by the other browser suites, retaining a bounded deadline.
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if self.p.evaluate(expression):
                return
            self.p.wait_for_timeout(40)
        self.fail(f"Timed out waiting for {expression}")

    def nav(self, name):
        self.p.locator(f'nav [data-op="nav"][data-v="{name}"]').click()

    def thread(self, name):
        self.p.locator(f'.roster [data-op="chat"][data-v="{name}"]').click()

    def send(self, text):
        self.p.fill("#message", text)
        self.p.press("#message", "Enter")

    def gated(self, text):
        self.p.evaluate("window.gateNext = true")
        self.send(text)
        self.wait("typeof window.releaseChat === 'function'")

    def release(self, fail=False):
        self.p.evaluate("(fail) => window.releaseChat(fail)", fail)
        self.wait("!busy && !window.releaseChat")

    def count(self, thread, message):
        with app.db() as c:
            log = app.load(c)["chats"].get(thread, [])
        return sum(x["author"] == "me" and x["body"] == message for x in log)

    def test_restored_draft_clears_after_send(self):
        self.p.fill("#message", "Restored fixture draft")
        self.nav("Estate")
        self.nav("Messages")
        self.assertEqual(self.p.input_value("#message"), "Restored fixture draft")
        self.p.press("#message", "Enter")
        self.wait("!busy && chatPosts.length === 1")
        self.assertEqual(self.count("elena", "Restored fixture draft"), 1)
        self.assertEqual(self.p.input_value("#message"), "")

    def test_newer_draft_and_caret_survive_late_success(self):
        self.gated("First fixture message")
        self.assertEqual(self.count("elena", "First fixture message"), 1)
        self.p.fill("#message", "Next unsent line")
        self.p.evaluate("document.querySelector('#message').setSelectionRange(4, 4)")
        self.release()
        self.assertEqual(self.p.input_value("#message"), "Next unsent line")
        self.assertEqual(self.p.evaluate("document.activeElement.id"), "message")
        self.assertEqual(self.p.evaluate("document.activeElement.selectionStart"), 4)
        self.assertEqual(self.count("elena", "First fixture message"), 1)
        self.assertEqual(self.p.evaluate("chatPosts.length"), 1)

    def test_switch_thread_preserves_both_drafts_without_focus_theft(self):
        self.gated("Submitted fixture")
        self.p.fill("#message", "Unsent origin")
        self.thread("jade")
        self.p.fill("#message", "Unsent destination")
        target = self.p.locator('.roster [data-op="chat"][data-v="jade"]')
        target.focus()
        self.assertEqual(self.p.evaluate("document.activeElement.dataset.v"), "jade")
        self.release()
        self.assertEqual(self.p.input_value("#message"), "Unsent destination")
        self.assertEqual(self.p.evaluate("document.activeElement.dataset.v"), "jade")
        self.thread("elena")
        self.assertEqual(self.p.input_value("#message"), "Unsent origin")
        self.assertEqual(self.count("elena", "Submitted fixture"), 1)
        self.assertEqual(self.p.evaluate("chatPosts.length"), 1)

    def test_lost_response_does_not_clear_or_retry(self):
        self.gated("Possibly delivered")
        self.release(True)
        self.assertEqual(self.p.input_value("#message"), "Possibly delivered")
        self.assertEqual(self.count("elena", "Possibly delivered"), 1)
        self.assertEqual(self.p.evaluate("chatPosts.length"), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
