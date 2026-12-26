"""Exercise resident decision controls and project progress through a real disposable server."""

import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app


def exercise():
    app.ACCESS = "test-only"
    app.init()
    with app.db() as c:
        c.execute(
            "replace into config values(1,?)",
            (
                json.dumps(
                    dict(text_url="http://127.0.0.1:1/v1", text_model="test-writer")
                ),
            ),
        )
        s = app.load(c)
        s["seed"] = 19
        app.save(c, s)
    server = app.Server(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or None, args=["--no-sandbox"]
        )
        ctx = b.new_context(viewport=dict(width=1400, height=980))
        p = ctx.new_page()
        p.set_default_timeout(4000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))

        def wait(expr):
            for i in range(90):
                if p.evaluate(expr):
                    return
                p.wait_for_timeout(50)
            raise AssertionError((expr, errors, p.inner_text("body")[-420:]))

        def button(op, v=None):
            p.locator(
                "[data-op='" + op + "']" + ("[data-v='" + v + "']" if v else "")
            ).filter(visible=True).first.click()
            wait("!busy")

        def sub(selector):
            p.locator(selector + " button[type=submit]").first.click()
            wait("!busy")

        def nav(k):
            p.locator('nav [data-v="' + k + '"]').click()

        def shot(label):
            if os.environ.get("SHOTS"):
                p.screenshot(path=os.environ["SHOTS"] + "/" + label + ".png")
            for width in (390, 320):
                p.set_viewport_size({"width": width, "height": 810})
                wait("document.documentElement.scrollWidth<=innerWidth+1")
                if width == 390 and os.getenv("SHOTS"):
                    p.screenshot(path=os.environ["SHOTS"] + "/" + label + "-m.png")
            p.set_viewport_size(dict(width=1400, height=980))

        try:
            p.goto(f"http://127.0.0.1:{server.server_port}")
            p.fill("[name=password]", app.ACCESS)
            sub("#login")
            wait("s && s.release.endsWith('prototype.4')")
            nav("House life")
            button("mind-tab", "Decisions")
            button("mind-settings")
            p.select_option("#mind-settings [name=mode]", "AI")
            p.uncheck("#mind-settings [name=auto]")
            p.check("#mind-settings [name=confirm]")
            shot("p4-settings")
            sub("#mind-settings")
            wait("s.agency.mode==='AI' && !modal.open")
            p.select_option("[name=thinkActor]", "elena")
            button("mind-preview")
            wait("modal.open")
            assert "personal ambition" in p.inner_text("dialog").lower()
            assert "Elena" in p.inner_text("dialog")
            button("close")

            def choose(cfg, messages):
                data = json.loads(messages[1]["content"])
                prefix = [
                    "Begin a personal project in the atelier",
                    "Continue ",
                    "Finish ",
                ][turn]
                return json.dumps(
                    dict(
                        choice=next(
                            k
                            for k, v in data["options"].items()
                            if v.startswith(prefix)
                        ),
                        project="The language of flowers",
                        diary=[
                            "I pressed one violet between the pages of my notebook. I want our first greeting to feel like that pause.",
                            "I painted the cues in the margins. The iris marks the moment to wait.",
                            "I stitched the leaves into the cover. The last page is yours.",
                        ][turn],
                        sources=["GOAL", "SELF"],
                        goal="Try it with the roses from the garden.",
                        message="Each page has a pressed flower and a gesture. Will you choose the first one?",
                    )
                )

            for turn in range(3):
                p.select_option("[name=thinkActor]", "elena")
                button("mind-plan")
                wait("!!s.agency.job")
                with patch.object(app.V.P, "text", side_effect=choose):
                    assert app.run_job()
                wait("!s.agency.job&&s.agency.records[0]?.method==='AI'")
                if turn == 0:
                    shot("p4-intent")
                button("mind-play")
                wait("s.agency.records[0].status==='Done'")
                if turn == 0:
                    button("mind-vote")
                    wait("s.agency.records[0].vote==='More'")
                    shot("p4-diary")
            button("mind-tab", "Projects")
            assert "Each page" in p.inner_text("main")
            shot("p4-work")
            button("mind-discuss")
            assert "your project" in p.input_value("#message")
            nav("House life")
            button("mind-tab", "Decisions")
            p.select_option("[name=thinkActor]", "elena")
            button("mind-plan")
            with patch.object(app.V.P, "text", return_value="not a decision"):
                app.run_job()
            wait("s.agency.records[0].method==='Fallback'")
            button("mind-cancel")
            wait("s.agency.records[0].status==='Cancelled'")
            # Exercise a new estate with no earlier requests occupying a slot.
            with app.db() as c:
                clean = app.V.S.migrate(app.E.fresh())
                app.V.action(
                    c,
                    clean,
                    dict(
                        action="agencySettings",
                        mode="AI",
                        confirm=True,
                        selected=["elena"],
                        limit=4,
                        auto=False,
                    ),
                )
                app.save(c, clean)
            p.reload()
            wait("s && s.time===18 && s.agency.selected.length===1")
            nav("House life")
            button("mind-tab", "Decisions")
            button("mind-plan")

            def proposal(cfg, messages):
                x = json.loads(messages[1]["content"])
                key = next(
                    k for k, v in x["options"].items() if v == "Propose my own lesson"
                )
                return json.dumps(
                    dict(
                        choice=key,
                        sources=["SELF"],
                        goal="Try two cues",
                        diary="I drew up a new exercise.",
                        message="May I try this one?",
                        skill="Protocol",
                        brief="Wait for two taps.",
                    )
                )

            with patch.object(app.V.P, "text", side_effect=proposal):
                assert app.run_job()
            wait("s.agency.records[0]?.kind==='Proposal'")
            button("mind-play")
            wait("s.life.letters[0]?.kind==='Proposal'")
            button("mind-tab", "Overview")
            assert "Wait for two taps." in p.inner_text("main")
            button("life-edit")
            assert p.input_value("#lesson [name=brief]") == "Wait for two taps."
            assert p.input_value("#lesson [name=id]") == "elena"
            p.fill("#lesson [name=brief]", "Wait for the third tap.")
            sub("#lesson")
            wait(
                "s.tasks[0]?.brief==='Wait for the third tap.' && s.life.letters[0].status==='Assigned'"
            )
            assert not errors, errors
            print(
                "PASS • AI consent, context preview, planned and completed turns, ratings, three-step project, discussion, fallback, cancellation and edited AI lesson proposal"
            )
        except Exception:
            print("Browser errors", errors, "Last content", p.inner_text("body")[-800:])
            if os.getenv("SHOTS"):
                p.screenshot(path=os.environ["SHOTS"] + "/decision-error.png")
            raise
        finally:
            b.close()
    server.shutdown()
    server.server_close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        app.DATA = Path(root)
        exercise()
