"""Exercise Prototype 2 through the real local HTTP app and browser, with no provider."""

import os
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app


def exercise():
    app.ACCESS = "test-only"
    app.init()
    server = app.Server(("127.0.0.1", 0), app.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        b = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or None, args=["--no-sandbox"]
        )
        p = b.new_page(viewport=dict(width=1400, height=980))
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
            p.wait_for_selector(".ritualBanner")
            p.click(".ritualBanner")
            p.select_option("#house-ritual [name=student]", "elena")
            p.select_option("#house-ritual [name=partner]", "vivian")
            shot("p2-rituals")
            p.click("button[value=Gather]")
            wait("thread==='house'")
            assert "privilege" in p.inner_text("#stream")
            button("house-cast")
            p.uncheck("[name=sp-vivian]")
            sub("#house-cast")
            p.fill("#message", "What are your terms?")
            button("house-preview")
            p.wait_for_selector(".inspect")
            assert p.locator(".inspect").count() == 1
            assert "The velvet wager" in p.inner_text(".inspect")
            button("close")
            p.press("#message", "Enter")
            wait("!busy && s.chats[tid()].at(-1).author==='elena'")
            nav("Academy")
            button("pick", "elena")
            button("house-catalog")
            shot("p2-catalog")
            button("house-create", "Collar protocol")
            sub("#house-course")
            wait("!!s.curriculum['Collar protocol']")
            button("house-start", "Collar protocol")
            assert "collar" in p.input_value("#lesson textarea")
            sub("#lesson")
            button("advance")
            button("step", "2")
            button("review")
            assert "mirror" in p.inner_text("dialog")
            p.fill("#review textarea", "Hold the pause.")
            p.fill("#review [name=privilege]", "Choose the ribbon.")
            sub("#review")
            wait("s.manor.standing.elena.count===1")
            nav("Messages")
            button("chat", "elena")
            p.fill("#message", "May I see the new ritual?")
            button("house-style")
            p.select_option("#house-style [name=tone]", "Direct")
            p.select_option("#house-style [name=length]", "Extended")
            p.fill("#house-style textarea", "Private velvet collar ceremony.")
            shot("p2-style")
            sub("#house-style")
            wait("s.scenes.elena?.tone==='Direct'")
            assert p.input_value("#message") == "May I see the new ritual?"
            button("house-preview")
            p.wait_for_selector(".inspect")
            result = p.inner_text(".inspect")
            assert (
                "Private velvet collar ceremony." in result
                and "Hold the pause." in result
            )
            assert "Choose the ribbon." in result
            assert not p.evaluate("s.jobs.length")
            button("close")
            nav("Marinara")
            p.click("#bridge-preview button")
            assert "Collar protocol" not in p.input_value("#scene-text")
            assert "Choose the ribbon." not in p.input_value("#scene-text")
            button("close")
            p.check("[name=courses]")
            p.check("[name=lesson]")
            p.click("#bridge-preview button")
            assert "Collar protocol" in p.input_value("#scene-text")
            assert "Hold the pause." in p.input_value("#scene-text")
            button("close")
            nav("Estate")
            button("advance")
            button("step", "2")
            nav("Rituals")
            p.click("summary")
            p.select_option("#house-ritual [name=student]", "elena")
            p.select_option("#house-ritual [name=partner]", "jade")
            p.select_option("#house-ritual [name=skill]", "Collar protocol")
            p.click("button[value=Teach]")
            wait("page==='Academy'&&s.tasks[0].state==='Assigned'")
            nav("Model Lab")
            button("lab-demo", "dynamics")
            wait("audition?.status==='complete'")
            assert p.evaluate("audition.demo && audition.results.length===8")
            assert not errors, errors
            print(
                "PASS • rituals, group speaker selection, draft preview, skill training, standing, private style, Marinara scope and phone sizing"
            )
        except Exception:
            print("Browser errors", errors, "Last content", p.inner_text("body")[-520:])
            raise
        finally:
            b.close()
    server.shutdown()
    server.server_close()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        app.DATA = Path(root)
        exercise()
