"""Recreate the guide images using a disposable estate, local decisions and no provider."""

import os
import sys
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app  # noqa: E402


def capture(url, output):
    output.mkdir(exist_ok=True, parents=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM") or None)
        page = browser.new_page(viewport={"width": 1320, "height": 960})
        page.set_default_timeout(7000)
        page.goto(url)
        page.fill("[name=password]", app.ACCESS)
        page.locator("#login button").click()
        page.locator("main .hero").wait_for()

        def wait(condition):
            for _ in range(160):
                if page.evaluate(condition):
                    return
                page.wait_for_timeout(50)
            raise AssertionError(condition)

        def nav(name):
            page.locator(f'nav [data-v="{name}"]').click()

        def button(op, value=None):
            query = f'button[data-op="{op}"]'
            if value is not None:
                query += f'[data-v="{value}"]'
            page.locator(query).filter(visible=True).first.click()
            wait("!busy")

        def shot(name):
            wait(
                "!document.querySelector('#toast.show') && Array.from(document.images).every(i=>i.complete)"
            )
            page.screenshot(
                path=output / (name + ".jpg"), quality=88, animations="disabled"
            )
            print("Captured", name)

        shot("estate")
        nav("Vault")
        page.fill("#checkpoint input", "Arrival")
        page.locator("#checkpoint button").click()
        wait("s.saves.length===1")
        nav("Academy")
        button("lesson")
        page.select_option("#lesson [name=id]", "elena")
        page.select_option("#lesson [name=skill]", "Service")
        page.select_option("#lesson [name=mentor]", "vivian")
        page.fill(
            "#lesson [name=brief]", "Serve tea. Wait for two taps before pouring."
        )
        page.locator("#lesson button[type=submit]").click()
        wait("s.tasks.length===1")
        button("advance")
        button("step", "2")
        wait("s.tasks[0].state==='Ready'")
        button("review")
        page.fill("#review [name=feedback]", "Keep the pause before you pour.")
        page.fill("#review [name=privilege]", "Choose the next tea service")
        page.locator("#review [name=feedback]").blur()
        shot("lesson")
        page.locator("#review button[value=approve]").click()
        wait("s.tasks[0].state==='Approved'")
        nav("House life")
        button("mind-tab", "Decisions")
        wait("s.agency.records.some(z=>z.status==='Done')")
        shot("decisions")
        button("mind-tab", "Overview")
        button("advance")
        button("step", "24")
        wait("s.time===44")
        shot("house-life")
        browser.close()


def main():
    with tempfile.TemporaryDirectory() as work:
        app.DATA = Path(work)
        app.init()
        with app.db() as c:
            state = app.load(c)
            state["seed"] = 19
            app.save(c, state)
        server = app.Server(("127.0.0.1", 0), app.Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            capture(f"http://127.0.0.1:{server.server_port}", ROOT / "docs" / "images")
        finally:
            server.shutdown()
            thread.join()
            server.server_close()


if __name__ == "__main__":
    main()
