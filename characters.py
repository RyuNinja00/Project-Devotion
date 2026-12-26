"""Character design, drafts and reversible per-resident resets."""

from copy import deepcopy

import estate as E

DRIVES = ("sociability", "ambition", "initiative", "rivalry")
DEFAULTS = {
    "vivian": (
        57,
        80,
        50,
        32,
        "Mentoring",
        "Please give me one detail to refine.",
        "Measured, dry, spare. Let a pause do some of the work.",
    ),
    "jade": (
        66,
        78,
        90,
        94,
        "Initiative",
        "I think I can surprise you.",
        "A dare delivered with a straight face. Keep the sentences short.",
    ),
    "claire": (
        95,
        48,
        78,
        22,
        "Service",
        "I’ve kept a place for you.",
        "Generous and unhurried. Use sensory details and a little wicked humor.",
    ),
    "elena": (
        40,
        93,
        55,
        16,
        "Protocol",
        "I put a star by the part I want you to see.",
        "Tentative openings, precise observations, then a rush of enthusiasm.",
    ),
}
WRITING = dict(
    name=36,
    role=64,
    traits=3000,
    goal=500,
    look=800,
    outfit=400,
    limits=700,
    interests=700,
    greeting=800,
    voice=500,
    signature=200,
)
PERSONALITY = (
    "role",
    "traits",
    "goal",
    "greeting",
    "interests",
    "schedule",
    "voice",
    "signature",
    "focus",
    *DRIVES,
)


def defaults(i):
    *values, focus, signature, voice = DEFAULTS.get(i, (55, 60, 55, 30, "", "", ""))
    return dict(zip(DRIVES, values), focus=focus, signature=signature, voice=voice)


def capture(r, origin):
    return dict(
        origin=origin,
        personality={k: r[k] for k in PERSONALITY},
        skills=r["skills"].copy(),
    )


def initialize(s):
    s.setdefault("drafts", [])
    s.setdefault("origins", {})
    for i, r in s["people"].items():
        for k, v in defaults(i).items():
            r.setdefault(k, v)
        r.setdefault("study", {})
        r.setdefault("lastStudy", -100)
        r.setdefault("lastAsk", -100)
        if i not in s["origins"]:
            row = next((row for row in E.CAST if row[0] == i), None)
            if row:
                base = {**E.resident(*row), **defaults(i)}
                s["origins"][i] = capture(base, "Original cast")
            else:
                s["origins"][i] = capture(r, "At upgrade")


def design(s, d):
    result = {k: E.number(d[k], 0, 100) for k in DRIVES if k in d}
    if "focus" in d:
        result["focus"] = E.enum(d["focus"], ["", *E.disciplines(s)])
    for k in ("signature", "voice"):
        if k in d:
            result[k] = E.field(d[k], WRITING[k])
    return result


def save_profile(s, d):
    extra = design(s, d)
    E.require(isinstance(d.get("skills", {}), dict), "Invalid skill list.")
    i = E.profile(s, d)
    r = E.person(s, i)
    r.update(extra)
    initialize(s)
    if not d.get("id"):
        s["origins"][i] = capture(r, "At arrival")
    return i


def draft(s, d):
    drafts = s["drafts"]
    if d.get("id"):
        entry = E.find(drafts, d["id"])
        if d.get("delete") is True:
            drafts.remove(entry)
            return
    else:
        E.require(
            len(drafts) < 32,
            "The draft shelf holds 32 characters. Remove a draft first.",
        )
        entry = dict(id=E.uid())
    data = d.get("data")
    E.require(
        isinstance(data, dict) and isinstance(data.get("skills", {}), dict),
        "Invalid draft.",
    )
    clean = {k: E.field(data.get(k, ""), size) for k, size in WRITING.items()}
    clean.update(design(s, data))
    clean["name"] = E.field(clean["name"], 36, True)
    clean["age"] = E.number(data["age"], 21, 99) if data.get("age") else ""
    clean["schedule"] = E.enum(data.get("schedule", "Flexible"), E.SCHEDULES)
    clean["romance"] = data.get("romance") is True
    clean["skills"] = {
        E.enum(k, E.disciplines(s)): E.number(v, 0, 100)
        for k, v in data.get("skills", {}).items()
    }
    entry.update(data=clean, at=s["time"])
    s["drafts"] = [entry, *[x for x in drafts if x["id"] != entry["id"]]]
    return entry["id"]


def remove_course(s, key):
    for r in s["people"].values():
        if r.get("focus") == key:
            r["focus"] = ""
        r.get("study", {}).pop(key, None)
    for base in s["origins"].values():
        base["skills"].pop(key, None)
        if base["personality"].get("focus") == key:
            base["personality"]["focus"] = ""
    for entry in s["drafts"]:
        entry["data"]["skills"].pop(key, None)
        if entry["data"].get("focus") == key:
            entry["data"]["focus"] = ""
    for item in s["life"]["letters"]:
        if item.get("skill") == key and item["status"] == "Open":
            item["status"] = "Retired"


def reset(s, i, mode):
    """The caller takes a safety checkpoint in the same transaction."""
    r = E.person(s, i)
    base = s["origins"][i]
    if mode == "mark":
        s["origins"][i] = capture(r, E.stamp(s["time"]))
        return
    if mode in ("personality", "full"):
        r.update(deepcopy(base["personality"]))
        r["feedback"] = []
    if mode in ("progress", "full"):
        r.pop("encouraged", None)
        r.update(
            skills={k: base["skills"].get(k, 0) for k in E.disciplines(s)},
            memories=[],
            rules=[],
            journal=[],
            notes="",
            mentor="",
            trust=30,
            privileges=[],
            feedback=[],
            pace=50,
            hold=0,
            activity="Settling in",
            room="Great hall",
            mood="Curious",
            study={},
            lastStudy=-100,
            lastAsk=-100,
        )
        s["tasks"] = [t for t in s["tasks"] if t["resident"] != i]
        for t in s["tasks"]:
            if t["mentor"] == i and t["state"] != "Approved":
                t["mentor"] = ""
        for other in s["people"].values():
            if other["mentor"] == i:
                other["mentor"] = ""
        for link in s["links"].values():
            if i in (link["a"], link["b"]):
                a, b = link["a"], link["b"]
                link.clear()
                link.update(
                    a=a,
                    b=b,
                    trust=21,
                    warmth=25,
                    tension=8,
                    spark=0,
                    meetings=0,
                    last=-500,
                )
        s["chats"][i] = []
        E.chat(s, i, i, r["greeting"])
        s["scenes"].pop(i, None)
        for thread, log in s["chats"].items():
            if thread.startswith("room/"):
                for msg in log:
                    msg["audience"] = [j for j in msg.get("audience", []) if j != i]
        for items, key in (
            (s["plans"], "who"),
            (s["rituals"], "ids"),
            (s["life"]["plans"], "who"),
            (s["life"]["letters"], "who"),
        ):
            items[:] = [x for x in items if i not in x[key]]
        for e in s["events"]:
            if i in e["who"] and e.get("choice") == "Open":
                e["choice"] = "Archived"
        # Retire retries that would refer to a former conversation or scene.
        affected = {e["id"] for e in s["events"] if i in e["who"]}
        s["jobs"] = [
            j
            for j in s["jobs"]
            if not (
                i in j["payload"].get("ids", [])
                or j["payload"].get("event") in affected
            )
        ]
    E.event(
        s,
        "A new beginning",
        r["name"] + " · " + mode + " reset.",
        [i],
        kind="House",
        private=True,
    )


def author_messages(idea):
    """No estate context is sent when drafting a new resident."""
    return [
        dict(
            role="system",
            content=(
                "Draft one original fictional adult woman age 21 to 99 for a private estate of consenting adults. "
                "The player is the house Dominant. Write one valid JSON object, no commentary. "
                "Give her an independent desire, a distinctive voice, a reason to approach someone and a contradiction. "
                "Use short strings for name (36 characters), role (64), traits, goal, voice, greeting (her first message), "
                "signature (a short line when seeking attention), interests, limits, look (physical description), outfit. "
                "Use an integer age. Set schedule to Early riser, Flexible or Night owl. Include integers 0 through 100 "
                "for sociability, ambition (practice), initiative (asks for attention), rivalry (competitiveness). "
                "Set focus to a skill and skills to a JSON object of starting scores 0 through 100. Valid skills are "
                + ", ".join(E.SKILLS)
                + ". Keep the whole answer under 450 words."
            ),
        ),
        dict(role="user", content=idea),
    ]


def accept_authored(s, reply):
    import json
    import re

    content = re.sub(r"^```(?:json)?\s*|\s*```$", "", str(reply).strip(), flags=re.I)
    try:
        obj = json.loads(content)
    except ValueError:
        raise ValueError(
            "The writer returned incomplete or invalid JSON. Try a shorter idea or a different model."
        ) from None
    E.require(isinstance(obj, dict), "The writer must return one character object.")
    E.number(obj.get("age"), 21, 99)
    for k in ("name", "role", "traits", "greeting", "look"):
        E.field(obj.get(k), WRITING[k], True)
    data = {
        **defaults(""),
        **{
            k: v
            for k, v in obj.items()
            if k in (*WRITING, *DRIVES, "age", "schedule", "focus", "skills")
        },
    }
    E.require(
        isinstance(data.get("skills", {}), dict)
        and all(k in E.SKILLS for k in data.get("skills", {})),
        "The writer returned unknown starting skills.",
    )
    if "outfit" not in data:
        data["outfit"] = "A tailored charcoal suit"
    return draft(s, dict(data=data))
