"""Real Devotion API + ZIP, simulated Marinara 2.5.3 DOM and REST.
Optional local extension ZIPs run in the same browser with no external network.
"""

import os
import json
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from companion import serve
from tools.check_extension_packages import paired_packages

import app


class Site(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; connect-src 'self' http: https:; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob: https:",
        )
        self.end_headers()
        self.wfile.write(HTML.encode())


HTML = """<!doctype html><meta charset="utf-8">
<style>
*{box-sizing:border-box}body{background:#0e0d12;color:#ccc;margin:0;font:14px system-ui}
#surface{height:100dvh;display:flex;flex-direction:column;padding-top:38px;margin-right:245px}
header{padding:4px 10px;border-block:1px solid #382936;background:#171318}
header button{flex:none;color:#ccc;background:transparent;border:none;padding:8px 16px}
[role=tablist]{display:flex;align-items:center;overflow:auto}
main{flex:1;padding:22px}
aside{padding:12px;position:fixed;top:0;right:0;width:245px;background:#151318;height:100%}
@media(max-width:800px){aside{display:none}#surface{margin:0}}
</style>
<aside>Chats &nbsp; / &nbsp; RP</aside><div id="surface" data-component="HomeBrowserHub"></div>
<script>
let state={activeChatId:null,isStreaming:false,setActiveChatId:id=>{
state.activeChatId=id;
surface.innerHTML=id?'<textarea data-chat-composer data-chat-id="'+id+'"></textarea>':
'<header><div data-component="HomeBrowserHub.TabStrip"><div role="tablist" data-component="HomeBrowserHub.TabList">'+
["Home","Professor","Gacha Forge","Noodle","Slurp","Otome Hearth"].map((name,i)=>
'<button role="tab" id="marinara-home-tab-'+name.toLowerCase()+'" aria-selected="'+(!i)+'">'+name+'</button>').join("")+
'</div></div></header><main role="tabpanel" data-component="HomeBrowserHub.Content">Home</main>';
}};
state.setActiveChatId(null);
window.__MARINARA_HOST__={stores:{chat:{getState:()=>state},ui:{getState:()=>({setChatBackground:url=>window.photo=url})}},queryClient:{invalidateQueries:async()=>{}}};
window.clean={};window.settings={};
sessionStorage.setItem("handy-adaptive:user-paused","1");
</script>"""

INJECT = """async ([name,source])=>{
const storage=window.settings[name]??={};
const timers=[];
const callbacks=[];
const runtime={storage:{get:async()=>structuredClone(storage),patch:async d=>Object.assign(storage,d)},
log:console,fetch:window.fetch.bind(window),onCleanup(fn){callbacks.push(fn)},
setTimeout:(fn,n)=>{const i=setTimeout(fn,n);timers.push(i);return i},clearTimeout:window.clearTimeout.bind(window),
setInterval:(fn,n)=>{const i=setInterval(fn,n);timers.push(i);return i},clearInterval:window.clearInterval.bind(window)};
window.clean[name]=()=>{timers.forEach(i=>clearInterval(i));callbacks.forEach(fn=>fn());};
const AsyncFunction=Object.getPrototypeOf(async()=>{}).constructor;
await new AsyncFunction("marinara",source)(runtime);
}"""


def add(page, name, path):
    with ZipFile(path) as z:
        files = {Path(p).name: z.read(p).decode() for p in z.namelist()}
    page.add_style_tag(content=files["extension.css"])
    page.evaluate(INJECT, [name, files["extension.js"]])


def exercise(packages):
    app.init()
    server = app.Server(("127.0.0.1", 0), app.Handler)
    estate = serve(server)
    with app.db() as c:
        s = app.load(c)
        app.V.life.deliver(
            s,
            s["people"]["vivian"],
            ["vivian"],
            "Visit",
            "Library",
            "Join me in the library after dinner?",
            "",
            "",
        )
        app.save(c, s)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM") or None, args=["--no-sandbox"]
        )
        ctx = browser.new_context(
            viewport={"width": 1600, "height": 980}, service_workers="block"
        )
        page = ctx.new_page()
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        admin = ctx.new_page()
        admin.set_default_timeout(5000)
        admin.on("dialog", lambda d: d.accept())
        admin.goto(estate)
        admin.fill("[name=password]", app.ACCESS)
        admin.click("#login button")
        admin.click('nav [data-v="Marinara"]')
        admin.click("[data-op=bridge-issue]")
        key = admin.input_value("#pair-key")
        admin.click("dialog [data-op=close]")
        admin.click('nav [data-v="Handy"]')
        admin.get_by_text("Hybrid mode is active.", exact=False).wait_for()
        books = []
        entries = {}
        metadata = {
            "activeAgentIds": ["inventory-tracker", "custom"],
            "other": "retain",
        }
        chats = {
            "study": {
                "id": "study",
                "name": "My existing RP",
                "mode": "roleplay",
                "metadata": metadata,
                "characterIds": ["original"],
            }
        }
        chats["other"] = dict(
            id="other", name="Elsewhere", mode="roleplay", metadata={}, characterIds=[]
        )
        characters = []
        generated_only = False
        media_rows = [
            dict(role="assistant", content="Legacy artifact", createdAt="0002",
                 extra={"chromaLikeness": True}),
            dict(role="assistant", content="Message artifact", createdAt="0003",
                 extra={"chromaServerJob": "fixture-job"}),
            dict(role="assistant", content="Attachment artifact", createdAt="0004",
                 extra={"attachments": [{"type":"image", "chromaServerJob":"fixture-job"}]}),
            dict(role="assistant", content="Native video receipt", createdAt="0005",
                 extra={"attachments": [{
                     "type": "video", "videoId": "fixture-video", "filename": "fixture.mp4",
                     "url": "/api/characters/fixture/gallery/videos/file/fixture.mp4",
                     "name": "Character video", "durationSeconds": 5,
                     "chromaServerJob": "fixture-job",
                 }]}),
            dict(role="assistant", content="Client video receipt", createdAt="0006",
                 extra={"chromaLikeness": True, "attachments": [{
                     "type": "video", "videoId": "fixture-video", "filename": "fixture.webm",
                     "url": "/api/characters/fixture/gallery/videos/file/fixture.webm",
                     "name": "Character video", "durationSeconds": 5,
                 }]}),
        ]

        def route(r):
            req = r.request
            if req.url.startswith(estate + "/"):
                assert "x-admin-secret" not in req.headers
                if req.url.endswith("/bridge") and req.method == "POST":
                    assert (
                        "cookie" not in req.headers
                        and req.headers["authorization"] == "Bearer " + key
                    )
                return r.continue_()
            if not req.url.startswith(ME + "/"):
                return r.abort()
            path = urlsplit(req.url).path
            assert key not in str(req.headers) + str(req.post_data)
            if path == "/":
                return r.continue_()
            data = req.post_data_json if req.post_data else {}

            def out(x):
                return r.fulfill(json=x)

            if path == "/api/characters":
                if req.method == "POST":
                    characters.append(dict(id="card", **data))
                    return out(characters[-1])
                return out(characters)
            if path == "/api/chats":
                if req.method == "POST":
                    chats["new"] = dict(id="new", metadata={}, **data)
                    return out(chats["new"])
                return out(list(chats.values()))
            if path == "/api/backgrounds":
                return out(
                    [
                        dict(filename="Winter.png", source="user"),
                        dict(filename="Rose room.png", source="user"),
                    ]
                )
            if path.startswith("/api/chats/"):
                cid = path.split("/")[3]
                if path.endswith("/metadata"):
                    assert (
                        req.method == "PATCH" and req.headers["x-marinara-csrf"] == "1"
                    )
                    chats[cid]["metadata"].update(data)
                if path.endswith("/game-state"):
                    return out(
                        dict(
                            chatId=cid,
                            location="Conservatory",
                            weather="Rain",
                            presentCharacters=[dict(name="Vivian", mood="Curious")],
                        )
                    )
                if path.endswith("/messages"):
                    return out(media_rows if generated_only else [
                        dict(role="assistant", content="<think>secret</think>Roses.",
                             createdAt="0001", chatId=cid),
                        *media_rows,
                    ])
                return out(chats[cid])
            if path == "/api/lorebooks":
                if req.method == "POST":
                    books.append(dict(id=str(len(books)), **data))
                    entries[books[-1]["id"]] = []
                    return out(books[-1])
                return out(books)
            if path.startswith("/api/lorebooks/") and "/entries" in path:
                rows = entries[path.split("/")[3]]
                if req.method == "POST":
                    rows.append(dict(id="entry", **data))
                    return out(rows[-1])
                if req.method == "PATCH":
                    rows[-1].update(data)
                    return out(rows[-1])
                return out(rows)
            return out([])

        page.route("**/*", route)
        page.goto(ME)
        page.bring_to_front()
        optional = bool(packages)
        if optional:
            for name in ("handy", "chroma"):
                add(page, name, os.environ[name.upper() + "_ZIP"])

        def inject():
            add(page, "devotion", app.STATIC / "Devotion-Marinara.zip")

        inject()

        def click(cmd):
            page.locator('[data-p6="' + cmd + '"]').first.click()

        def setchat(chat):
            page.evaluate("id=>state.setActiveChatId(id)", chat)

        def tool(key):
            return page.locator('[data-field="' + key + '"]')

        def expect(t):
            page.locator("#devotion-estate [role=status]").filter(has_text=t).wait_for()

        def launch():
            page.click("#devotion-estate-launch")

        def panels():
            if optional:
                page.locator("#handy_stop").click(trial=True)
                page.click("#chroma-likeness-launch")
                page.locator("#chroma-likeness-panel[open]").wait_for()
                page.locator("#chroma-likeness-panel header button").first.click()

        page.click("#devotion-estate-tab")
        tool("address").fill(estate)
        tool("token").fill(key)
        click("pair")
        expect("Connected")
        page.wait_for_selector("[data-art=estate]:not([hidden])")
        assert not page.locator("main").is_visible()
        panels()
        page.wait_for_selector("[data-art=jade]:not([hidden])")
        if os.getenv("SHOTS"):
            page.screenshot(
                path=str(Path(os.environ["SHOTS"]) / "estate-tab.jpg"), quality=86
            )
        for width in (390, 820, 1600):
            page.set_viewport_size({"width": width, "height": 960})
            assert page.locator("#devotion-estate").evaluate(
                "p=>p.scrollWidth<=p.clientWidth+1"
            )
        page.click("#marinara-home-tab-professor")
        assert page.locator("main").is_visible()
        page.click("#devotion-estate-tab")
        page.get_by_role("button", name="Later", exact=True).click()
        expect("Response recorded")
        click("advance")
        expect("clock updated")
        tool("speed").select_option("6")
        click("speed")
        page.get_by_text("Runs on Unraid", exact=False).wait_for()
        setchat("study")
        launch()
        click("link")
        expect("Chat linked")
        assert not characters
        click("scene")
        expect("Scene saved")
        index = next(b["id"] for b in books if b["name"] == "Project Devotion · study")
        saved = entries[index][0]
        assert "Vivian" in saved["content"] and not books[int(index)]["isGlobal"]
        click("agents")
        expect("Trackers selected")
        assert metadata["enableAgents"] and metadata["activeAgentIds"] == [
            "inventory-tracker",
            "custom",
            "world-state",
            "character-tracker",
        ]
        click("photos")
        tool("background").select_option("1")
        click("applyBg")
        expect("Background saved")
        assert page.evaluate("window.photo") == "/api/backgrounds/file/Rose%20room.png"
        assert (
            metadata["background"] == "Rose room.png" and metadata["other"] == "retain"
        )
        click("pin")
        expect("Pinned to")
        assert metadata["locationBackgroundPins"][0]["background"] == "Rose room.png"
        click("pin")
        expect("already pinned")
        assert len(metadata["locationBackgroundPins"]) == 1
        click("resetBg")
        expect("Background saved")
        assert metadata["background"] is None and page.evaluate("window.photo") is None
        panels()
        with app.db() as c:
            original_memories = app.load(c)["people"]["vivian"]["memories"]
        click("facts")
        expect("Review the draft")
        assert "Conservatory" in tool("note").input_value()
        click("reply")
        page.wait_for_function(
            "document.querySelector('[data-field=note]').value==='Roses.'"
        )
        with app.db() as c:
            assert app.load(c)["people"]["vivian"]["memories"] == original_memories
        tool("note").fill("I approved the roses.")
        click("memory")
        expect("Saved to Vivian")
        with app.db() as c:
            s = app.load(c)
            assert (
                s["people"]["vivian"]["memories"][0]["text"] == "I approved the roses."
            )
            assert s["speed"] == 6
        generated_only = True
        click("reply")
        expect("No visible reply")
        assert tool("note").input_value() == ""
        with app.db() as c:
            assert app.load(c)["people"]["vivian"]["memories"] == s["people"]["vivian"]["memories"]
        generated_only = False
        click("auto")
        expect("Scene saved")
        tool("note").fill("Do not transfer")
        setchat("other")
        launch()
        assert "Do not transfer" not in page.locator("#devotion-estate").inner_text()
        with app.db() as c:
            s = app.load(c)
            s["people"]["vivian"]["activity"] = "Choosing a seat"
            app.save(c, s)
        setchat("study")
        page.wait_for_timeout(1600)
        assert "Choosing a seat" in saved["content"]
        launch()
        click("clear")
        expect("Scene cleared")
        assert not saved["enabled"] and not saved["content"]
        setchat(None)
        page.click("#devotion-estate-tab")
        page.click("[data-p6=select][data-value=elena]")
        click("create")
        page.wait_for_selector("[data-chat-id=new]")
        assert characters[0]["data"]["name"] == "Elena" and chats["new"][
            "characterIds"
        ] == ["card"]
        setchat(None)
        page.click("#devotion-estate-tab")
        page.evaluate("clean.devotion()")
        assert (
            page.locator("main").is_visible()
            and page.locator("#devotion-estate-tab").count() == 0
        )
        inject()
        page.click("#devotion-estate-tab")
        page.locator("[data-p6=advance]").wait_for()
        admin.click('nav [data-v="Marinara"]')
        admin.click("[data-op=bridge-revoke]")
        click("refresh")
        expect("Pair again")
        assert page.evaluate("sessionStorage.getItem('devotion.p6.access')") is None
        page.evaluate(
            "clean.devotion(); delete window.__MARINARA_HOST__; surface.innerHTML=''"
        )
        inject()
        launch()
        tool("token").wait_for()
        page.locator("#devotion-estate").press("Escape")
        assert not page.locator("#devotion-estate").count()
        assert not errors, errors[:3]
        browser.close()
    server.shutdown()
    server.server_close()
    print(
        "PASS Estate tab, pairing, requests, roleplay, memory, scene sync, trackers, backgrounds, revocation, layout and cleanup",
        "+ both external panels" if optional else "",
    )


if __name__ == "__main__":
    try:
        packages = paired_packages(os.environ)
    except (OSError, ValueError, TypeError, AttributeError, BadZipFile) as error:
        raise SystemExit(f"Package preflight failed: {error}") from error
    print("Paired extension fixture: " + json.dumps(packages) if packages
          else "Devotion-only fixture (no external panels)", flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        app.DATA = Path(tmp)
        with ThreadingHTTPServer(("127.0.0.1", 0), Site) as site:
            ME = serve(site)
            os.environ["DEVOTION_MARINARA_ORIGIN"] = ME
            exercise(packages)
            site.shutdown()
