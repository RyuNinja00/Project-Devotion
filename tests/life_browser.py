"""Exercise resident initiative, letters and the character editor with a disposable local server."""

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
            wait("s && s.release.endsWith('prototype.6')")
            button("life-clock")
            p.select_option("#life-settings [name=speed]", "60")
            p.select_option("#life-settings [name=cadence]", "Eager")
            sub("#life-settings")
            wait("s.speed===60 && !modal.open")
            ctx = p.context
            p.close()
            with app.db() as db:
                state = app.load(db)
                now = state["clock"] + 60 * 24
            app.update_time(now)
            p = ctx.new_page()
            p.set_default_timeout(5000)
            p.on("pageerror", lambda e: errors.append(str(e)))
            p.goto(f"http://127.0.0.1:{server.server_port}")
            wait("s && s.time===42 && openLetters().length>=2")
            shot("p3-landing")
            nav("House life")
            shot("p3-inbox")
            button("life-later")
            wait("s.life.letters.some(x=>x.visible>s.time)")
            button("life-encourage")
            wait("s.life.letters.some(x=>x.status==='Encouraged')")
            button("life-read")
            wait("s.life.since===s.time")
            button("life-clock")
            p.select_option("#life-settings [name=speed]", "0")
            sub("#life-settings")
            nav("Residents")
            button("new")
            p.select_option("#person [name=archetype]", "Playful challenger")
            button("maker-roll")
            wait("document.querySelector('#person [name=role]').value==='Challenger'")
            p.fill("#person [name=name]", "Mireille")
            p.fill("#person [name=limits]", "Keep the note private.")
            p.fill("#person [name=age]", "41")
            button("maker-appearance")
            button("maker-personality")
            assert p.input_value("#person [name=name]") == "Mireille"
            shot("p3-workshop")
            p.set_viewport_size({"width": 320, "height": 820})
            wait("modal.scrollWidth<=modal.clientWidth+1")
            button("maker-save")
            wait("s.drafts.length===1 && people().length===4")
            button("maker-open")
            assert p.input_value("#person [name=age]") == "41"
            p.check("#person input[type=checkbox][required]")
            sub("#person")
            wait(
                "P().name==='Mireille' && P().focus==='Composure' && P().limits==='Keep the note private.'"
            )
            shot("p3-added")
            button("edit")
            p.fill("#person [name=role]", "Master of ceremonies")
            p.fill("#person [name=voice]", "Speaks in riddles.")
            p.select_option("#person [name=focus]", "Protocol")
            p.check("#person input[type=checkbox][required]")
            sub("#person")
            wait("P().role==='Master of ceremonies' && P().focus==='Protocol'")
            button("maker-copy")
            wait("document.querySelector('#person [name=name]').value===''")
            assert p.input_value("#person [name=voice]") == "Speaks in riddles."
            button("close")
            button("maker-reset")
            p.select_option("#maker-reset [name=mode]", "full")
            p.check("#maker-reset [name=confirm]")
            sub("#maker-reset")
            wait(
                "P().role==='Challenger' && P().focus==='Composure' && s.saves.length===1"
            )
            button("maker-shelf")
            p.once("dialog", lambda dialog: dialog.accept())
            button("maker-delete")
            wait("s.drafts.length===0")
            button("close")
            nav("House life")
            button("advance")
            button("step", "12")
            wait("s.time===54 && openLetters().length>0")
            button("life-accept")
            wait(
                "s.life.letters.some(x=>x.status==='Accepted') && ['Messages','Academy'].includes(page)"
            )
            nav("Residents")
            button("maker-shelf")
            p.click("dialog [data-op=maker-author]")
            p.fill("#maker-idea textarea", "A stage manager in her forties.")
            sub("#maker-idea")
            wait("s.jobs[0].kind==='author' && !modal.open")
            example = dict(
                name="Ada",
                age=45,
                role="Stage manager",
                traits="Forthright",
                voice="Wry",
                look="Green eyes",
                greeting="Shall we begin?",
                focus="Service",
            )
            with patch.object(app.V.P, "text", return_value=json.dumps(example)):
                assert app.run_job()
            wait("s.drafts.length===1")
            button("maker-shelf")
            button("maker-open")
            assert p.input_value("#person [name=name]") == "Ada"
            assert p.input_value("#person [name=voice]") == "Wry"
            from test_arrival_portrait import PNG
            p.set_input_files("#person [name=arrivalFile]", {
                "name": "neutral-portrait.png", "mimeType": "image/png", "buffer": PNG,
            })
            p.locator("#arrival-preview").wait_for(state="visible")
            p.check("#person [name=arrivalConfirmed]")
            p.check("#person [name=openPortraitSetup]")
            p.check("#person input[type=checkbox][required]")
            sub("#person")
            wait("page==='Studio' && P().name==='Ada' && P().refs.length===1 && P().photos[0].id===P().refs[0]")
            assert p.get_by_text("♥ Primary", exact=True).count() >= 1
            assert not p.evaluate("s.jobs.some(j=>j.kind==='photo' && ['Working','Queued'].includes(j.status))")
            # Delay the browser's local decode, close the form and switch to
            # another resident. The original selection must never be sent to
            # the new resident when image decoding completes.
            ada = p.evaluate("P().id")
            with app.db() as c:
                state = app.load(c)
                counts = {i: len(state["people"][i]["photos"]) for i in (ada, "vivian")}
            button("upload")
            p.set_input_files("#upload [name=file]", {
                "name": "neutral-portrait.png", "mimeType": "image/png", "buffer": PNG,
            })
            p.check("#upload [name=confirmed]")
            p.evaluate("""() => {
              window.heldPortraitForm = document.querySelector("#upload");
              const original = HTMLImageElement.prototype.decode;
              HTMLImageElement.prototype.decode = function() {
                if (!this.src.startsWith("blob:")) return original.call(this);
                HTMLImageElement.prototype.decode = original;
                return new Promise(resolve => window.releasePortraitDecode = resolve)
                  .then(() => original.call(this));
              };
            }""")
            p.click("#upload button[type=submit]")
            wait("heldPortraitForm.inert && typeof releasePortraitDecode==='function'")
            button("close")
            button("pick", "vivian")
            p.evaluate("window.releasePortraitDecode()")
            wait("!heldPortraitForm.inert")
            assert p.evaluate("P().id==='vivian' && !modal.open")
            with app.db() as c:
                state = app.load(c)
                assert {i: len(state["people"][i]["photos"]) for i in counts} == counts
            # A request that was already committed stays with its original
            # resident; its late response must not reopen a different gallery.
            button("pick", ada)
            button("upload")
            p.set_input_files("#upload [name=file]", {
                "name": "second-neutral.png", "mimeType": "image/png", "buffer": PNG,
            })
            p.check("#upload [name=confirmed]")
            p.evaluate("""() => {
              window.heldPortraitForm = document.querySelector("#upload");
              const original = window.fetch;
              window.fetch = async (url, opts) => {
                const result = await original(url, opts);
                if (url === "/action" && opts?.body &&
                    JSON.parse(opts.body).action === "upload") {
                  window.fetch = original;
                  await new Promise(resolve => window.releasePortraitUpload = resolve);
                }
                return result;
              };
            }""")
            p.click("#upload button[type=submit]")
            wait("heldPortraitForm.inert && typeof releasePortraitUpload==='function'")
            # The busy guard is held until the response returns; close and
            # pick without the button helper that waits for !busy.
            p.click("dialog [data-op=close]")
            p.locator('.pick [data-op="pick"][data-v="vivian"]').click()
            p.evaluate("window.releasePortraitUpload()")
            wait("!heldPortraitForm.inert && !busy")
            assert p.evaluate("P().id==='vivian' && !modal.open")
            with app.db() as c:
                state = app.load(c)
                assert len(state["people"]["vivian"]["photos"]) == counts["vivian"]
                assert len(state["people"][ada]["photos"]) == counts[ada] + 1
            assert not errors, errors
            print(
                "PASS • browser away and return, requests, 320/390/1400px, drafter, shelf, move-in, edit, copy, reset and checkpoint"
            )
        except Exception:
            print(
                "Browser errors",
                errors,
                "Last content",
                "closed" if p.is_closed() else p.inner_text("body")[-720:],
            )
            raise
        finally:
            b.close()
    server.shutdown()
    server.server_close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        app.DATA = Path(root)
        exercise()
