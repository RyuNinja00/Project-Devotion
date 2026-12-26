"""Exercise a real HTTP server in Chromium. No configured model is needed."""

import os
import shutil
import sys
import tempfile
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from playwright.sync_api import sync_playwright
from test_devotion import Model, ThreadingHTTPServer

import app

tmp = tempfile.TemporaryDirectory()
app.ACCESS = "test-passphrase"
app.DATA = Path(tmp.name)
app.init()
fixture = ThreadingHTTPServer(("127.0.0.1", 0), Model)
fixture.log = []
threading.Thread(target=fixture.serve_forever, daemon=True).start()
fixture_url = "http://127.0.0.1:" + str(fixture.server_port)
srv = app.Server(("127.0.0.1", 0), app.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()
threading.Thread(target=app.runner, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=os.getenv("CHROMIUM")
        or (
            shutil.which("chromium")
            if not Path("/usr/lib/chromium").is_symlink()
            or Path("/usr/lib/chromium").exists()
            else None
        ),
        args=["--no-sandbox"],
    )
    p = b.new_page(viewport={"width": 1440, "height": 990})
    p.set_default_timeout(2800)
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on("console", lambda m: print(m.text[:120]) if m.type == "error" else None)
    p.on("dialog", lambda d: d.accept())
    out = Path(os.environ.get("SHOTS", str(app.DATA)))

    def until(expr):
        for _ in range(100):
            if p.evaluate(expr):
                return
            p.wait_for_timeout(40)
        raise AssertionError(expr)

    def click(op, val=None, scope=""):
        el = (
            p.locator(
                scope
                + ' [data-op="'
                + op
                + '"]'
                + ("" if val is None else '[data-v="' + val + '"]')
            )
            .filter(visible=True)
            .first
        )
        el.click()
        until("!busy")

    def text(s):
        p.get_by_text(s, exact=True).first.wait_for(state="visible")

    def snap(name):
        p.wait_for_timeout(230)
        p.screenshot(path=str(out / (name + ".png")))

    def submit(form):
        p.locator("#" + form + " button[type=submit]").first.click()
        until("!busy")

    def nav(page):
        if p.viewport_size["width"] < 961:
            click("menu")
        click("nav", page, "dialog" if p.viewport_size["width"] < 961 else "nav")

    def view(width, height):
        p.set_viewport_size({"width": width, "height": height})

    def run():
        p.goto("http://127.0.0.1:" + str(srv.server_port))
        p.fill("[name=password]", app.ACCESS)
        submit("login")
        text("Blackthorn House")
        snap("desktop")
        assert p.locator(".portrait img").count() == 4
        assert p.evaluate(
            "[...document.images].every(i=>i.complete && i.naturalWidth>0)"
        )
        for w in [1440, 390, 320]:
            view(w, 844)
            nav("Estate")
            if w == 390:
                snap("mobile")
            for tab in p.evaluate("navigation"):
                nav(tab)
                assert p.evaluate("page") == tab
                if p.evaluate("document.documentElement.scrollWidth > innerWidth+2"):
                    errors.append("Overflow " + str(w) + " " + tab)
                if w == 1440 and tab in ["Studio", "Rooms", "Residents"]:
                    snap(tab)
        view(1440, 990)
        nav("Academy")
        click("lesson")
        p.select_option("#lesson [name=id]", "elena")
        p.select_option("#lesson [name=mentor]", "vivian")
        p.fill("#lesson textarea", "Wait for a nod at the library door.")
        submit("lesson")
        text("Assigned")
        click("advance")
        click("step", "2")
        text("Ready")
        click("review")
        p.fill("#review textarea", "Remember to breathe.")
        submit("review")
        text("Approved")
        nav("Residents")
        click("pick", "elena")
        text("Wait for a nod at the library door.")
        click("profileTab", "Wardrobe")
        click("editOutfit")
        p.fill("#outfit [name=name]", "Autumn")
        p.fill("#outfit textarea[name=text]", "Copper wool coat")
        submit("outfit")
        text("Autumn")
        nav("Messages")
        click("feedback")
        p.select_option("#feedback [name=aspect]", "Banter")
        p.fill("#feedback textarea", "Friendly teasing")
        submit("feedback")
        assert p.evaluate("P().feedback[0].aspect") == "Banter"
        p.fill("#message", "What do you remember?")
        p.press("#message", "Enter")
        text("I remember this. Wait for a nod at the library door.")
        p.locator("[data-op=pin]").last.click()
        p.locator("dialog form button[type=submit]").click()
        until("!busy")
        nav("Rooms")
        click("meet")
        p.select_option("#meet [name=room]", "Garden")
        submit("meet")
        p.wait_for_selector("dialog .bubble")
        click("choice")
        click("advance")
        click("step", "12")
        nav("Chronicle")
        click("logType", "Outcome")
        p.locator(".timeline").first.wait_for()
        nav("Vault")
        p.fill("#checkpoint input", "Before portraits")
        submit("checkpoint")
        text("Before portraits")
        nav("Studio")
        click("upload")
        p.set_input_files("#upload input[type=file]", str(app.STATIC / "elena.png"))
        p.check("#upload input[type=checkbox]")
        submit("upload")
        click("angle")
        click("star")
        p.select_option("#rate select", "1")
        p.fill("#rate input", "Green eyes")
        submit("rate")
        assert p.evaluate("P().refs.length") == 2
        nav("Settings")
        p.fill("[name=text_url]", fixture_url + "/v1")
        p.fill("[name=text_model]", "mock")
        p.select_option("[name=image_mode]", "ComfyUI")
        p.fill("[name=image_url]", fixture_url)
        p.fill("[name=image_model]", "model.safetensors")
        submit("config")
        nav("Studio")
        click("preview")
        text("Photograph preview")
        click("close")
        p.select_option("#camera [name=partner]", "jade")
        submit("camera")
        p.get_by_text("Complete", exact=True).first.wait_for(timeout=10000)
        assert p.evaluate("P().photos[0].meta.ids.join()") == "elena,jade"
        nav("Messages")
        p.fill("#message", "How are you?")
        p.press("#message", "Enter")
        until("!busy")
        p.fill("#message", "A private draft")
        p.get_by_text("A genuine reply.", exact=False).first.wait_for(timeout=9000)
        assert p.input_value("#message") == "A private draft"
        nav("Residents")
        click("new")
        p.fill("#person [name=name]", "Wren")
        p.fill("#person [name=age]", "44")
        p.fill("#person [name=traits]", "Reserved, humorous")
        p.fill("#person [name=look]", "Short black hair")
        p.check("#person input[type=checkbox][required]")
        submit("person")
        text("Wren, 44")
        nav("Vault")
        click("restore")
        text("Blackthorn House")
        assert p.evaluate("people().length") == 4
        click("stop")
        text("Resume")
        click("resume")
        view(390, 844)
        nav("Messages")
        click("chat", "jade", ".roster")
        p.fill("#message", "Where are you?")
        p.press("#message", "Enter")
        until("s.chats.jade.length>1")
        p.reload()
        text("Blackthorn House")
        assert not errors, errors

    try:
        run()
    except Exception:
        print("Page errors", errors, "body", p.locator("body").inner_text()[-1250:])
        snap("failure")
        raise
    finally:
        b.close()
        srv.shutdown()
        fixture.shutdown()
print("PASS • desktop and mobile flows")
