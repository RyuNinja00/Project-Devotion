"""Two-origin integration test. Uses the packaged extension, fake Marinara and local fake model."""

import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from test_devotion import Model, ThreadingHTTPServer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import app


def serve(server):
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return "http://127.0.0.1:" + str(server.server_port)


def exercise():
    app.ACCESS = "test-only"
    app.init()
    server = app.Server(("127.0.0.1", 0), app.Handler)
    url = serve(server)
    fixture = ThreadingHTTPServer(("127.0.0.1", 0), Model)
    fixture.log = []
    model = serve(fixture)
    with ZipFile(app.STATIC / "Devotion-Marinara.zip") as z:
        files = {Path(path).name: z.read(path).decode() for path in z.namelist()}
    manifest = json.loads(files["manifest.json"])["config"]
    assert (
        manifest["runtime"] == "client"
        and "full_page_access" in manifest["capabilities"]
    )
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get("CHROMIUM") or None, args=["--no-sandbox"]
        )
        ctx = browser.new_context(viewport={"width": 1360, "height": 915})
        host = ctx.new_page()
        errors = []
        books = []
        entries = []

        def fake(route):
            r = route.request
            path = r.url.split("http://marinara.test")[-1]
            if path == "/":
                return route.fulfill(
                    content_type="text/html",
                    body='<body><textarea data-chat-composer data-chat-id="study"></textarea></body>',
                )
            if r.method != "GET":
                assert r.headers["x-marinara-csrf"] == "1"
                data = r.post_data_json
            if path == "/api/lorebooks":
                if r.method == "GET":
                    return route.fulfill(json=books)
                assert data["scope"] == {"mode": "specific", "chatIds": ["study"]}
                assert not data["isGlobal"]
                books.append(dict(id="book", **data))
                return route.fulfill(json=books[-1])
            if path == "/api/lorebooks/book/entries":
                if r.method == "GET":
                    return route.fulfill(json=entries)
                entries.append(dict(id="entry", **data))
                return route.fulfill(json=entries[-1])
            if path == "/api/lorebooks/book/entries/entry":
                assert r.method == "PATCH"
                entries[0].update(data)
                return route.fulfill(json=entries[0])
            if path.startswith("/api/chats/study/messages?"):
                return route.fulfill(
                    json=[
                        dict(role="assistant", content="Agreed on the roses. <handy/>"),
                        dict(role="assistant", content="Invisible", hidden=True),
                        dict(
                            role="assistant",
                            content="Private",
                            extra='{"hiddenFromAI":true}',
                        ),
                    ]
                )
            return route.fulfill(status=404)

        ctx.route("http://marinara.test/**", fake)
        host.on("pageerror", lambda error: errors.append(str(error)))
        host.goto("http://marinara.test")
        host.add_style_tag(content=files[manifest["cssPath"]])
        host.evaluate(
            """async js=>{
          const runtime={storage:{get:async()=>({}),patch:async()=>{}},onCleanup(fn){window.cleanup=fn},setInterval:window.setInterval.bind(window)};
          const AsyncFunction=Object.getPrototypeOf(async()=>{}).constructor;
          await new AsyncFunction("marinara",js)(runtime)
        }""",
            files[manifest["jsPath"]],
        )

        def tool(n):
            return host.locator('[data-b="' + n + '"]')

        tool("show").click()
        tool("url").fill(url)
        with host.expect_popup() as pop:
            tool("launch").click()
        p = pop.value
        p.set_default_timeout(4500)

        def until(expr):
            for _ in range(100):
                if p.evaluate(expr):
                    return
                p.wait_for_timeout(50)
            raise AssertionError((expr, p.locator("body").inner_text()[-250:]))

        p.on("pageerror", lambda error: errors.append(str(error)))
        p.on("dialog", lambda dialog: dialog.accept())

        def click(op):
            p.locator('[data-op="' + op + '"]').first.click()

        def tab(name):
            p.locator('nav [data-v="' + name + '"]').click()

        def check():
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+2")

        def snap(name):
            if os.getenv("SHOTS"):
                p.screenshot(path=str(Path(os.environ["SHOTS"]) / (name + ".png")))

        p.fill("[name=password]", app.ACCESS)
        p.click("#login button")
        click("bridge-link")
        p.wait_for_selector("[data-op=bridge-end]")
        p.fill("[name=scene]", "Something about <handy/> and {{secret}}.")
        p.click("#bridge-preview button")
        preview = p.input_value("#scene-text")
        assert (
            "Vivian" in preview
            and "Elena" not in preview
            and "<handy" not in preview
            and "{{" not in preview
        )
        click("bridge-send")
        tool("apply").wait_for()
        assert not books and not entries
        tool("apply").click()
        host.get_by_text("Saved for chat", exact=False).wait_for()
        assert len(entries) == 1 and entries[0]["content"] == preview
        tool("latest").click()
        host.wait_for_function(
            """document.querySelector('[data-b="note"]').value.trim()==='Agreed on the roses.'"""
        )
        tool("send").click()
        p.wait_for_selector("#bridge-note")
        assert not p.evaluate("P().memories.length")
        p.click("[data-op=house-note]")
        assert p.input_value("#lesson [name=brief]") == "Agreed on the roses."
        assert not p.evaluate("s.tasks.length || P().memories.length")
        p.click("dialog [data-op=close]")
        tool("send").click()
        p.wait_for_selector("#bridge-note")
        p.click("#bridge-note [type=submit]")
        until("P().memories[0]?.text==='Agreed on the roses.'")
        p.check("#bridge-preview [name=r-elena]")
        p.check("#bridge-preview [name=social]")
        p.click("#bridge-preview button")
        assert "Elena" in p.input_value(
            "#scene-text"
        ) and "high trust" in p.input_value("#scene-text")
        assert "Agreed on the roses" not in p.input_value("#scene-text")
        click("bridge-send")
        tool("apply").click()
        host.wait_for_function(
            """document.querySelector('[data-b="incoming"]').hidden"""
        )
        assert len(books) == 1 and len(entries) == 1
        tool("clear").click()
        host.get_by_text("Scene cleared", exact=False).wait_for()
        assert not entries[0]["enabled"] and entries[0]["content"] == ""
        host.evaluate(
            """document.querySelector('[data-chat-id]').dataset.chatId='different'"""
        )
        p.wait_for_selector("[data-op=bridge-link]")
        host.evaluate("window.cleanup()")
        assert not host.locator("#devotion-link-v1").count()
        tab("Model Lab")
        p.wait_for_selector("[data-op=lab-demo]")
        snap("lab-home")
        click("lab-demo")
        p.wait_for_selector("[data-op=lab-reveal]")
        assert p.evaluate(
            "audition.results.length===16 && audition.demo && !audition.targets"
        )
        assert not fixture.log
        click("lab-rate")
        until("audition.results[0].rating===1")
        click("lab-reveal")
        until("audition.revealed")
        snap("lab-trials")
        with p.expect_download() as download:
            click("lab-export")
        assert len(json.loads(download.value.path().read_text())["results"]) == 16
        for width in [390, 320]:
            p.set_viewport_size(dict(width=width, height=790))
            check()
            if width == 390:
                snap("lab-phone")
        p.set_viewport_size(dict(width=1360, height=915))
        click("lab-delete")
        p.wait_for_selector("[data-op=lab-demo]")
        p.locator("[data-v=Connections]").first.click()
        p.fill("[name=local_url]", model + "/v1")
        p.fill("[name=local_model]", "Glimmer-test")
        p.click("#lab-keys button")
        until("s.lab.models.local.ready")
        p.select_option("[name=main_route]", "local")
        p.click("#lab-routes button")
        until("s.lab.active==='Glimmer-test'")
        p.locator("[data-v=Audition]").first.click()
        p.click("#lab-start [type=submit]")
        until("audition?.status==='complete'")
        assert len(fixture.log) == 4 and all(
            path == "/v1/chat/completions" for path, _ in fixture.log
        )
        assert all("Agreed on the roses" not in str(b) for _, b in fixture.log)
        assert p.evaluate("audition.results.every(r=>Number.isFinite(r.seconds))")
        with ctx.expect_page() as report:
            p.locator("a.report").click()
        q = report.value
        q.wait_for_selector("#scores tbody tr", timeout=4000)
        assert "23.3%" in q.inner_text("#usage") and "19.7%" in q.inner_text("#usage")
        q.select_option("#main", "rk")
        assert "187.7%" in q.inner_text("#usage")
        q.click("[data-i='1']")
        assert "GLM 5.3 Flash" in q.locator("#scores tbody tr").first.inner_text()
        q.set_viewport_size(dict(width=320, height=760))
        assert q.evaluate("document.documentElement.scrollWidth<=322")
        assert not errors, errors
        browser.close()
    server.shutdown()
    fixture.shutdown()
    print(
        "PASS • packaged extension round trip, chat scope, scene removal, model lab, live fixture, report and phone layout"
    )


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as path:
        app.DATA = Path(path)
        exercise()
