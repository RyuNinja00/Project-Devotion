"""Estate actions, persistent work queue, saves and safe public representation."""

import base64
import binascii
import json
import random
import time
from pathlib import Path

import agency
import characters
import curriculum
import invitations
import lab
import life
import manor
import providers as P
import scenes
import social as S
from estate import (
    CAST,
    ROOMS,
    basic,
    chat,
    course,
    disciplines,
    enum,
    event,
    field,
    find,
    image_record,
    lesson,
    number,
    person,
    require,
    review,
    stamp,
    uid,
)

STATIC = Path(__file__).resolve().parent / "static"


def config(c):
    row = c.execute("select content from config where id=1").fetchone()
    return {**P.DEFAULTS, **lab.DEFAULTS, **(json.loads(row[0]) if row else {})}


def public(c, s, version):
    cfg = config(c)
    prefs = {k: (bool(v) if k.endswith("_key") else v) for k, v in cfg.items()}
    saves = [
        dict(id=i, name=name, at=at)
        for i, name, at in c.execute(
            "select id,title,at from saves order by rowid desc"
        )
    ]
    data = {
        **s,
        "release": version,
        "agency": agency.status(s),
        "config": prefs,
        "lab": lab.info(cfg),
        "rooms": ROOMS,
        "disciplines": disciplines(s),
        "tracks": curriculum.catalog(),
        "manor": manor.board(s),
        "sceneOptions": dict(
            defaults=scenes.DEFAULT,
            tones=list(scenes.TONES),
            lengths=list(scenes.LENGTHS),
            windows=scenes.WINDOWS,
            caps=scenes.CAPS,
            roomOrder=scenes.room_order(s),
        ),
        "saves": saves,
        "poses": P.POSES,
    }
    data["links"] = {
        k: {**bond, "stage": life.stage(s, bond)} for k, bond in s["links"].items()
    }
    data["suggestions"] = {i: S.insight(s, r) for i, r in s["people"].items()}
    data["jobs"] = [{k: v for k, v in j.items() if k != "payload"} for j in s["jobs"]]
    for shown, original in zip(data["jobs"], s["jobs"]):
        if original["kind"] == "reply":
            shown["thread"] = original["payload"].get("thread")
    data["agency"]["records"] = [
        {k: v for k, v in x.items() if k not in ("guard", "lines", "message")}
        for x in data["agency"]["records"]
    ]
    if s["view"] == "Immersive":
        data["agency"].update(
            records=[], tastes={}, projects={}, threads=[], socialReady=[]
        )
        data["events"] = [
            e
            for e in s["events"]
            if (not e["room"] or e["witnessed"]) and not e["private"]
        ]
        data["people"] = {
            i: {
                **r,
                "journal": [],
                "activity": "Away" if r["room"] != s["location"] else r["activity"],
            }
            for i, r in s["people"].items()
        }
        data["plans"] = []
        data["life"] = {
            **s["life"],
            "plans": [],
            "tally": {"letters": s["life"]["tally"]["letters"]},
        }
        data["links"] = {k: {**bond, "recent": []} for k, bond in data["links"].items()}
    return data


DECISION_GRACE_SECONDS = 180


def pending(s):
    return [j for j in s["jobs"] if j["status"] in ("Queued", "Working")]


def queue(s, kind, label, payload):
    require(
        len(pending(s)) < 10,
        "Generation queue is full. Try again after a job finishes.",
    )
    j = dict(
        id=uid(),
        kind=kind,
        label=label,
        payload=payload,
        status="Queued",
        error="",
        at=s["time"],
    )
    if kind == "decision":
        payload["graceUntil"] = time.time() + DECISION_GRACE_SECONDS
    s["jobs"].insert(0, j)
    s["jobs"] = [
        x
        for n, x in enumerate(s["jobs"])
        if n < 35 or x["status"] in ("Queued", "Working")
    ]
    return j["id"]


def upload(c, raw):
    mt = P.mime(raw)
    k = uid()
    c.execute("insert into media values(?,?,?)", (k, mt, raw))
    return "/media/" + k


def get_media(c, src):
    if src.startswith("/static/"):
        require(src[8:] in [x[0] + ".png" for x in CAST], "Missing arrival photo.")
        return "image/png", (STATIC / src[8:]).read_bytes()
    row = c.execute("select mime,content from media where id=?", (src[7:],)).fetchone()
    require(row, "Reference image missing.")
    return row


def checked_portrait(d):
    require(isinstance(d, dict), "Invalid initial portrait.")
    require(
        d.get("confirmed") is True,
        "Confirm the subject is a fictional adult aged 21 or older and that you may use the image.",
    )
    try:
        raw = base64.b64decode(field(d.get("data"), 11_200_000, True), validate=True)
    except binascii.Error:
        raise ValueError("Invalid image encoding.")
    require(len(raw) <= 8 * 1024 * 1024, "Images must be at most 8 MB.")
    P.mime(raw)
    return raw, field(d.get("label", "Uploaded"), 100, True)


def attach_portrait(c, r, raw, label):
    record = image_record(upload(c, raw), label)
    r["photos"].insert(0, record)
    if not r["refs"]:
        r["refs"] = [record["id"]]
    return record["id"]


def photo_action(c, s, act, d):
    r = person(s, d.get("id"))
    if act == "upload":
        return attach_portrait(c, r, *checked_portrait(d))
    if act == "outfit":
        if d.get("item"):
            o = find(r["outfits"], d["item"])
        else:
            o = dict(id=uid(), ref="", notes="")
            r["outfits"].append(o)
        o.update(
            name=field(d.get("name"), 64, True),
            text=field(d.get("text"), 400, True),
            notes=field(d.get("notes", ""), 240),
        )
        if "ref" in d:
            if d["ref"]:
                require(
                    len(find(r["photos"], d["ref"])["meta"].get("ids", [])) < 2,
                    "Select a single-person outfit photo.",
                )
            o["ref"] = d["ref"] or ""
        r["wear"] = r["outfits"].index(o)
        return o["id"]
    if act == "wear":
        r["wear"] = r["outfits"].index(find(r["outfits"], d.get("item")))
        return
    if act == "photo":
        p = find(r["photos"], d.get("photo"))
        k = p["id"]
        refs = r["refs"]
        op = enum(
            d.get("op"), ["primary", "angle", "star", "rate", "delete", "wardrobe"]
        )
        if op in ("primary", "angle", "wardrobe"):
            require(
                len(p["meta"].get("ids", [])) < 2,
                "Use a solo portrait for a reference.",
            )
        if op == "primary":
            r["refs"] = ([k] + [x for x in refs if x != k])[:3]
        elif op == "angle":
            if k in refs:
                require(refs[0] != k, "Choose another primary first.")
                refs.remove(k)
            else:
                require(
                    len(refs) < 3,
                    "Remove an alternate first. Three identity images are allowed.",
                )
                refs.append(k)
        elif op == "wardrobe":
            r["outfits"][r["wear"]]["ref"] = k
        elif op == "star":
            p["star"] = not p["star"]
        elif op == "rate":
            require(
                len(p["meta"].get("ids", [])) < 2,
                "Rate individual portraits for identity feedback.",
            )
            p.update(
                rating=number(d.get("rating"), -1, 1),
                feedback=field(d.get("feedback", ""), 240),
            )
        elif op == "delete":
            require(
                k not in refs and not any(o["ref"] == k for o in r["outfits"]),
                "Remove the reference before deleting this image.",
            )
            r["photos"].remove(p)
        return
    cfg = config(c)
    if act == "preview" and (
        cfg["image_mode"] == "Off" or not cfg["image_url"] or not cfg["image_model"]
    ):
        cfg = {
            **cfg,
            "image_mode": "Preview",
            "image_url": "offline",
            "image_model": "preview",
        }
    plan = P.plan(s, cfg, d)
    if act == "preview":
        return plan
    plan["endpoint"] = cfg["image_url"]
    return queue(s, "photo", r["name"] + " · " + plan["pose"], plan)


def text_messages(s, i, thread, shared=False):
    return scenes.build(s, i, thread, shared)["messages"]


def is_stop(message):
    return isinstance(message, str) and message.strip().casefold().strip(".! ") in (
        "red",
        "stop",
        "safeword",
    )


def converse(c, s, d):
    message = field(d.get("message"), 3500, True)
    if is_stop(message):
        return halt(s)
    require(not s["paused"], "Session stopped. Resume before sending a message.")
    tid, audience, speakers, shared = scenes.participants(s, d)
    require(
        not any(
            j["kind"] == "reply" and j["payload"]["thread"] == tid for j in pending(s)
        ),
        "Please let the current reply finish.",
    )
    m = chat(s, tid, "me", message)
    if shared:
        m["audience"] = audience
    cfg = lab.routed(config(c))
    if cfg["text_url"] and cfg["text_model"]:
        return queue(
            s,
            "reply",
            "Conversation · " + (s["location"] if shared else person(s, tid)["name"]),
            dict(
                ids=speakers,
                audience=audience,
                names=[person(s, i)["name"] for i in speakers],
                thread=tid,
                shared=shared,
                trigger=m["id"],
                endpoint=cfg["text_url"],
                model=cfg["text_model"],
            ),
        )
    for i in speakers:
        m = chat(s, tid, i, S.offline(s, i, message, shared))
        if shared:
            m["audience"] = audience


def halt(s):
    agency.pause(s, "Estate stopped.")
    s.update(paused=True, speed=0)
    for j in pending(s):
        j["status"] = "Cancelled"
    return "Stopped"


def simmer(c, s, n):
    # Any decision queued for the old hour becomes obsolete on advancement,
    # including one whose remote request is still in flight. Retire it before
    # scheduling work for the new hour; the single worker remains serial.
    for job in pending(s):
        if job["kind"] == "decision":
            agency.supersede(s, job)
    recent = [e for e in S.advance(s, n) if not e["private"]]
    cfg = lab.routed(config(c), True)
    candidate = agency.suggest(s) if s["agency"]["mode"] == "AI" else None
    if candidate and not pending(s):
        agency.plan(s, candidate, cfg, queue)
    if (
        recent
        and s["background"]
        and cfg["text_url"]
        and cfg["text_model"]
        and not pending(s)
    ):
        e = recent[-1]
        queue(
            s,
            "dialogue",
            "Estate · " + e["title"],
            dict(event=e["id"], endpoint=cfg["text_url"], model=cfg["text_model"]),
        )
    if (
        recent
        and s["photoAuto"]
        and s["time"] // 24 > s["photoDay"]
        and cfg["image_mode"] != "Off"
        and len(pending(s)) < 4
    ):
        e = recent[-1]
        actors = e["who"]
        if not e["private"] and all(person(s, i)["refs"] for i in actors):
            try:
                photo_action(
                    c,
                    s,
                    "render",
                    dict(
                        id=actors[0],
                        partner=actors[1],
                        room=e["room"],
                        pose="Relaxed candid photograph",
                    ),
                )
                s["photoDay"] = s["time"] // 24
            except ValueError as exc:
                s["photoDay"] = s["time"] // 24
                event(s, "Daily photo skipped", str(exc), kind="Studio")


def continue_run(c, s):
    """Advance only to the next decision. No provider calls under the database lock."""
    run = s["agency"]["run"]
    if not agency.playing(s) or pending(s):
        return
    if run.get("job") and not any(
        j["id"] == run["job"] and j["status"] == "Complete" for j in s["jobs"]
    ):
        return agency.end_run(s, "A decision was cancelled or superseded.")
    cfg = lab.routed(config(c), True)
    if (
        s["paused"]
        or s["speed"]
        or s["agency"]["mode"] != "AI"
        or not (cfg["text_url"] and cfg["text_model"])
    ):
        return agency.end_run(s, "Clock or model settings changed.")
    while s["time"] < run["until"]:
        if run["attempts"] < run["cap"] and agency.due(s) <= run["until"]:
            actor = agency.suggest(s)
            if actor:
                run["job"] = agency.plan(s, actor, cfg, queue, manual=True)
                run["attempts"] += 1
                return
        # This explicit run pays only for decisions and optional paired dialogue.
        # Don't enqueue unrelated background images or ambient model requests.
        S.advance(s, 1)
    run.update(state="Complete", ended=s["time"])


def begin_run(c, s, d):
    a = s["agency"]
    require(not s["paused"] and not s["speed"], "Resume with the manual clock first.")
    require(
        a["mode"] == "AI" and d.get("confirm") is True,
        "Confirm an AI run in House life first.",
    )
    require(not pending(s) and not agency.playing(s), "Finish the current job first.")
    length = number(d.get("hours"), 1, 24)
    cap = number(d.get("cap"), 1, 6)
    a["run"] = dict(
        state="Running",
        start=s["time"],
        until=s["time"] + length,
        cap=cap,
        attempts=0,
        note="",
    )
    continue_run(c, s)


def checkpoint(c, s, name):
    require(
        c.execute("select count(*) from saves").fetchone()[0] < 24,
        "Remove a checkpoint first. Limit 24.",
    )
    obj = {**s, "jobs": []}
    token = uid()
    c.execute(
        "insert into saves values(?,?,?,?)",
        (token, field(name, 60, True), s["time"], json.dumps(obj)),
    )
    return token


def route_changed(s, old, new):
    a = s["agency"]
    if a["mode"] == "AI":
        before, after = lab.routed(old, True), lab.routed(new, True)
        if (before["text_url"], before["text_model"]) != (
            after["text_url"],
            after["text_model"],
        ):
            agency.pause(s, "Estate model changed.")
            a.update(mode="Local", auto=False, chat=False, dialogue=False)


def action(c, s, d):
    act = field(d.get("action"), 40, True)
    if act == "stop":
        return halt(s)
    if act == "resume":
        s.update(paused=False, clock=time.time())
        return
    if act == "endRun":
        return agency.end_run(s, "Stopped by the player.")
    if act == "beginRun":
        return begin_run(c, s, d)
    if agency.playing(s) and act in (
        "settings",
        "lifeSettings",
        "advance",
        "agencyPlan",
    ):
        raise ValueError("End the AI run first in House life.")
    if act == "settings":
        s.update(
            name=field(d.get("name"), 50, True),
            title=field(d.get("title"), 40, True),
            limits=field(d.get("limits", ""), 1000),
            view=enum(d.get("view"), ["Immersive", "Observer", "Administrator"]),
            speed=number(d["speed"], 0, 60),
            clock=time.time(),
            background=bool(d.get("background")),
            photoAuto=bool(d.get("photoAuto")),
        )
        if s["paused"]:
            s["speed"] = 0
        return
    if act == "scene":
        require(
            not any(
                j["kind"] == "reply" and j["payload"]["thread"] == d.get("thread")
                for j in pending(s)
            ),
            "Wait for this conversation to finish first.",
        )
        return scenes.save(s, d)
    if act == "agencySettings":
        return agency.configure(s, d, lab.routed(config(c), True))
    if act == "agencyVote":
        return agency.feedback(s, d)
    if act == "agencyCancel":
        return agency.cancel(s, d)
    if act == "agencyPlan":
        return agency.plan(
            s,
            d.get("id"),
            lab.routed(config(c), True),
            queue,
            manual=True,
            social_turn=d.get("socialTurn") is True,
        )
    if act == "callOffInvitation":
        x = find(s["agency"]["threads"], d.get("id"))
        require(
            s["view"] != "Immersive" and x["status"] in invitations.OPEN,
            "That plan is no longer available.",
        )
        return invitations.cancel(s, x, "Called off by the player.")
    if act == "lifeSettings":
        life.configure(s, d)
        invitations.maintain(s)
        speed = number(d.get("speed"), 0, 60)
        require(not s["paused"] or not speed, "Resume the estate first.")
        if speed != s["speed"]:
            s.update(speed=speed, clock=time.time())
        return
    if act == "readLife":
        x = s["life"]
        x.update(since=s["time"], tally=dict.fromkeys(x["tally"], 0))
        return
    if act == "draft":
        return characters.draft(s, d)
    if act == "resetResident":
        i = person(s, d.get("id"))["id"]
        mode = enum(d.get("mode"), ["mark", "progress", "full", "personality"])
        require(d.get("confirm") is True, "Confirm the reset or new starting point.")
        require(not pending(s), "Wait for the generation queue to finish.")
        token = checkpoint(c, s, "Before " + mode + " · " + s["people"][i]["name"])
        characters.reset(s, i, mode)
        agency.reset(s, i, mode)
        return token
    if act == "course":
        result = course(s, d)
        if d.get("remove") is True:
            characters.remove_course(s, d["name"].strip())
        return result
    if act == "routes":
        trial = lab.read(c)
        require(
            not pending(s) and (not trial or trial["status"] != "running"),
            "Finish active jobs and auditions before changing routes.",
        )
        cfg = lab.configure(config(c), d)
        route_changed(s, config(c), cfg)
        c.execute("replace into config values(1,?)", (json.dumps(cfg),))
        return
    if act == "config":
        require(not pending(s), "Wait for active jobs before switching models.")
        cfg = P.config(config(c), d)
        route_changed(s, config(c), cfg)
        c.execute("replace into config values(1,?)", (json.dumps(cfg),))
        return
    if act == "probe":
        return queue(
            s, "probe", "Connection test", {"kind": enum(d["kind"], ["image", "text"])}
        )
    if act == "checkpoint":
        return checkpoint(c, s, d["name"])
    if act == "removeSave":
        c.execute("delete from saves where id=?", (field(d["save"]),))
        return
    if act == "restore":
        require(not pending(s), "Wait for the queue to finish.")
        row = c.execute(
            "select content from saves where id=?", (field(d["save"]),)
        ).fetchone()
        require(row, "Checkpoint missing.")
        checkpoint(c, s, "Before restore · " + stamp(s["time"]))
        revision = s["revision"]
        s.clear()
        s.update(S.migrate(json.loads(row[0])))
        s.update(
            revision=revision,
            clock=time.time(),
            speed=0,
            photoAuto=False,
            background=False,
        )
        agency.pause(s, "Checkpoint restored.")
        s["agency"].update(mode="Local", auto=False, chat=False, dialogue=False)
        return
    if act == "cancel":
        j = find(s["jobs"], d.get("job"))
        require(j["status"] in ("Queued", "Working"), "Job is already complete.")
        j["status"] = "Cancelled"
        if j["kind"] == "decision":
            agency.end_run(s, "A decision was cancelled.")
        return
    if act == "retry":
        j = find(s["jobs"], d.get("job"))
        require(j["status"] == "Failed", "Only failed jobs can be retried.")
        require(j["kind"] != "decision", "Request a fresh choice from House life.")
        p = j["payload"]
        if j["kind"] == "photo":
            cfg = config(c)
            require(
                p.get("endpoint") == cfg["image_url"],
                "Server changed. Create a new photograph.",
            )
            require(
                p["model"] == cfg["image_model"] and p["engine"] == cfg["image_mode"],
                "Model changed. Create a new shot.",
            )
        if j["kind"] in ("reply", "dialogue", "author"):
            selected = lab.routed(config(c), j["kind"] == "dialogue")
            require(
                p.get("endpoint") == selected["text_url"]
                and p.get("model", selected["text_model"]) == selected["text_model"],
                "Chat server changed. Start a new scene.",
            )
        if j["kind"] == "reply":
            require(
                s["chats"][p["thread"]][-1]["id"] == p.get("trigger"),
                "Conversation moved on. Send a new message.",
            )
        require(
            not s["paused"] and not pending(s),
            "Resume the session and wait for queued jobs before retrying.",
        )
        j["status"] = "Queued"
        j["error"] = ""
        return
    if act == "feedback":
        r = person(s, d.get("id"))
        ratings = r["feedback"]
        message = field(d.get("message"), 32, True)
        if d.get("clear"):
            r["feedback"] = [x for x in ratings if x["id"] != message]
            return
        original = find(s["chats"][r["id"]], message)
        require(original["author"] == r["id"], "Select a resident reply.")
        aspect = enum(
            d.get("aspect"),
            ["Voice", "Initiative", "Protocol", "Pacing", "Banter", "Praise", "Other"],
        )
        direction = enum(d.get("direction"), ["More", "Less"])
        entry = {
            "id": message,
            "aspect": aspect,
            "direction": direction,
            "text": field(d.get("text", ""), 320),
            "at": s["time"],
        }
        r["feedback"] = ([entry] + [x for x in ratings if x["id"] != message])[:40]
        return
    if act == "memory":
        entries = (
            s["preferences"] if not d.get("id") else person(s, d["id"])["memories"]
        )
        if d.get("remove"):
            entries.remove(find(entries, d["remove"]))
        else:
            require(len(entries) < 80, "Remove an old note first.")
            entries.insert(
                0, dict(id=uid(), text=field(d.get("text"), 800, True), at=s["time"])
            )
        return
    if act == "revoke":
        grants = person(s, d.get("id"))["privileges"]
        grants.remove(find(grants, d.get("item")))
        return
    if act == "forgetRule":
        r = person(s, d["id"])
        r["rules"].remove(find(r["rules"], d["item"]))
        return
    if act == "chat":
        return converse(c, s, d)
    if act == "profile":
        portrait = None
        if "arrivalPortrait" in d:
            require(not d.get("id"), "Use the resident gallery to change an existing portrait.")
            # Validate before touching the roster. The media row and world are
            # persisted in the same SQLite transaction by the action handler.
            portrait = checked_portrait(d["arrivalPortrait"])
        i = characters.save_profile(s, d)
        if portrait is not None:
            attach_portrait(c, person(s, i), *portrait)
        S.migrate(s)
        return i
    if act == "pace":
        person(s, d["id"])["pace"] = number(d["pace"], 10, 90)
        return
    if act in ("upload", "outfit", "wear", "photo", "preview", "render"):
        require(not s["paused"] or act != "render", "Resume the session first.")
        return photo_action(c, s, act, d)
    require(not s["paused"], "Session stopped. Resume first.")
    if act == "authorDraft":
        cfg = lab.routed(config(c))
        require(
            cfg["text_url"] and cfg["text_model"], "Connect a conversation model first."
        )
        require(
            len(s["drafts"]) + sum(j["kind"] == "author" for j in pending(s)) < 32,
            "Clear a draft slot first.",
        )
        return queue(
            s,
            "author",
            "Character draft",
            dict(
                idea=field(d.get("idea"), 1400, True),
                endpoint=cfg["text_url"],
                model=cfg["text_model"],
            ),
        )
    if act == "respond":
        return life.respond(s, d)
    if act == "ritual":
        return manor.decide(s, d)
    if act == "advance":
        return simmer(c, s, number(d.get("hours"), 1, 48))
    if act == "encounter":
        s["location"] = enum(d.get("room", s["location"]), ROOMS)
        return S.encounter(s, d["a"], d["b"], random.Random(), True)["id"]
    if act == "choice":
        return S.decide(s, d)
    if act == "review" and d.get("result") == "approve":
        t = find(s["tasks"], d.get("task"))
        review(s, d)
        r = person(s, t["resident"])
        idea = S.insight(s, r)
        chat(
            s,
            r["id"],
            r["id"],
            "I’ve made a note of that. Could we try "
            + idea["skill"].lower()
            + " next? My idea is to "
            + idea["brief"][:1].lower()
            + idea["brief"][1:],
        )
        return
    if act == "review" and d.get("result") == "revise":
        t = find(s["tasks"], d["task"])
        t.pop("presented", None)
        t.pop("demo", None)
    if act == "lesson":
        return lesson(s, d)
    return basic(s, act, d)


def work(c, s, job):
    """Capture exactly the information needed by the worker while the DB is locked."""
    kind, p = job["kind"], job["payload"]
    cfg = config(c)
    if kind == "decision":
        cfg = lab.routed(cfg, True)
        require(
            p["endpoint"] == cfg["text_url"]
            and p["model"] == cfg["text_model"]
            and agency.unchanged(s, job),
            "Resident context changed. Ask again.",
        )
        return cfg, (s, p["actor"], agency.job_dossier(s, job))
    if kind == "photo":
        return cfg, [get_media(c, path) for path in p["refs"]]
    if kind in ("reply", "dialogue", "author"):
        cfg = lab.routed(cfg, kind == "dialogue")
        require(
            p.get("endpoint", cfg["text_url"]) == cfg["text_url"]
            and p.get("model", cfg["text_model"]) == cfg["text_model"],
            "Model changed. Start a new scene.",
        )
    if kind == "author":
        return {**cfg, "reply_cap": 1600}, characters.author_messages(p["idea"])
    if kind == "dialogue":
        e = find(s["events"], p["event"])
        facts = [S.context(s, i, True) for i in e["who"]]
        prompt = (
            "Write exactly two short lines of spoken English, one for each speaker in order, no names, no narration. These are fictional consenting adults in a private estate. Stay within all limits. Capture this event: "
            + e["body"]
            + ". "
            + s["limits"]
            + " Participants "
            + json.dumps(facts, ensure_ascii=False)
        )
        return cfg, [dict(role="user", content=prompt)]
    if kind == "reply":
        cfg = {**cfg, "reply_cap": scenes.settings(s, p["thread"])["tokens"]}
        log = s["chats"][p["thread"]]
        trigger = find(log, p["trigger"])
        captured = {**s, "chats": {p["thread"]: log[: log.index(trigger) + 1]}}
        return cfg, [
            text_messages(captured, i, p["thread"], p["shared"]) for i in p["ids"]
        ]
    return cfg, None


def perform(job, cfg, args, active=lambda: True):
    p = job["payload"]
    if job["kind"] == "decision":
        return agency.generate(cfg, *args, P.text, active)
    if job["kind"] == "photo":
        return P.render(cfg, p, args, active=active)
    if job["kind"] == "probe":
        return P.probe(cfg, p["kind"])
    if job["kind"] in ("dialogue", "author"):
        return P.text(cfg, args)
    replies = []
    for messages in args:
        if not active():
            return []
        for name, prev in zip(p.get("names", p["ids"]), replies):
            messages[-1]["content"] += "\n" + name + " just said: " + prev[:1000]
        replies.append(P.text(cfg, messages))
    return replies


def finish(c, s, j, result):
    p = j["payload"]
    kind = j["kind"]
    if kind == "decision":
        return agency.finish(s, j, result)
    if kind == "photo":
        path = upload(c, result)
        for i in p["ids"]:
            r = person(s, i)
            pic = image_record(
                path,
                p["pose"] + " · " + p["room"],
                p["prompt"],
                {k: v for k, v in p.items() if k not in ("prompt", "endpoint")},
            )
            r["photos"].insert(0, pic)
            if not r["refs"] and len(p["ids"]) == 1:
                r["refs"] = [pic["id"]]
        e = event(s, "New photograph", j["label"], p["ids"], kind="Studio")
        e["illustration"] = path
    elif kind == "reply":
        for i, t in zip(p["ids"], result):
            m = chat(s, p["thread"], i, t)
            if p["shared"]:
                m["audience"] = p.get("audience", p["ids"])
            if getattr(t, "cut", False):
                m["cut"] = True
    elif kind == "author":
        characters.accept_authored(s, result)
        j["label"] = "Saved character draft"
        p.pop("idea", None)
    elif kind == "probe":
        j["label"] = result
    else:
        e = find(s["events"], p["event"])
        lines = [line.strip() for line in result.splitlines() if line.strip()]
        require(
            len(lines) >= 2,
            "Provider did not return two lines. Kept the simulation dialogue.",
        )
        e["lines"] = [[i, line[:600]] for i, line in zip(e["who"], lines)]
    j["status"] = "Complete"
