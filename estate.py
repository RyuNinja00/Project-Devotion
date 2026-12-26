"""Deterministic household simulation. All changes are applied to one save at a time."""

import random
import re
import uuid


def uid():
    return uuid.uuid4().hex[:16]


def require(cond, message):
    if not cond:
        raise ValueError(message)


def field(value, size=200, required=False):
    require(
        isinstance(value, str) and len(value.strip()) <= size,
        f"Use text up to {size} characters.",
    )
    value = value.strip()
    require(not required or value, "A required field is empty.")
    return value


def number(value, low, high):
    require(
        type(value) is int and low <= value <= high,
        f"Use a whole number from {low} to {high}.",
    )
    return value


def enum(value, options):
    require(isinstance(value, str) and value in options, "Invalid selection.")
    return value


def clamp(v):
    return max(0, min(100, v))


def stamp(t):
    return f"Day {t // 24 + 1} · {t % 24:02}:00"


ROOMS = {
    "Great hall": "An oak staircase sweeps toward a gallery of portraits.",
    "Library": "A green reading lamp casts its light over the open ledger.",
    "Orangery": "A glass roof, lemon trees and a long breakfast table.",
    "Music room": "A grand piano and velvet chairs surround a low fire.",
    "Billiard room": "Brass lamps hang over a worn green table.",
    "Atelier": "A dress form stands in front of a three-part mirror.",
    "Practice room": "A quiet private salon with a brass bell and a training journal.",
    "Garden": "Gravel paths wind through the roses to a stone bench.",
    "Private suites": "The upstairs corridor is quiet. Each resident has a separate suite.",
}
SKILLS = {
    "Protocol": "Observe a house ritual and remember its exact sequence.",
    "Service": "Anticipate a need and follow through without prompting.",
    "Composure": "Stay present and communicate clearly under pressure.",
    "Initiative": "Propose and lead an original evening within the agreement.",
    "Attunement": "Notice preferences and adapt without making assumptions.",
    "Mentoring": "Teach another resident and offer precise feedback.",
    "Presentation": "Develop a signature look, voice and entrance.",
    "Rhythm": "Rehearse timing and cue changes in the device simulator.",
}
SCHEDULES = {
    "Early riser": [
        "Orangery",
        "Garden",
        "Library",
        "Atelier",
        "Practice room",
        "Music room",
    ],
    "Night owl": [
        "Private suites",
        "Orangery",
        "Billiard room",
        "Garden",
        "Music room",
        "Billiard room",
    ],
    "Flexible": [
        "Orangery",
        "Atelier",
        "Practice room",
        "Library",
        "Billiard room",
        "Music room",
    ],
}
CAST = [
    (
        "vivian",
        "Vivian",
        39,
        "House mentor",
        "Exacting, quietly funny, decisive. Former concert pianist. Speaks in measured sentences and catches small details.",
        "Teach without taking over. Rehearse the piano duet before Sunday.",
        "Very tall lean Mediterranean woman, angular olive face and hazel eyes, raven updo with a silver streak at one temple.",
        "Long plum velvet evening gown with an antique chain",
        "Early riser",
        [87, 77, 92, 65, 58, 85, 80, 68],
        "Library",
        "I left a second place at the piano. If I play both parts, nobody learns the duet.",
    ),
    (
        "elena",
        "Elena",
        28,
        "Apprentice",
        "Perceptive, warm, a little tentative. A botanical illustrator who keeps notes in the margins of everything.",
        "Lead a greeting ritual from memory and arrange the first roses of the season.",
        "Short plus-size woman, round fair freckled face, long wavy copper hair with bangs and grey-green eyes.",
        "Sage green belted vintage dress with a cream lace collar",
        "Early riser",
        [10, 32, 21, 16, 52, 0, 30, 8],
        "Library",
        "I wrote out the greeting twice. Could I try it once without looking, Sir?",
    ),
    (
        "jade",
        "Jade",
        31,
        "Challenger",
        "A competitive pool player. Direct, teasing, inventive. Likes playful resistance within agreed rules and hates being patronized.",
        "Invent a game of precision and earn the right to teach it.",
        "Athletic muscular East Asian woman with defined arms, dark eyes, sleek jaw-length black bob and sharp fringe.",
        "Tailored sleeveless high-neck black jumpsuit and silver earrings",
        "Night owl",
        [38, 26, 52, 78, 42, 19, 71, 80],
        "Billiard room",
        "Best of three. Winner chooses the music, loser gets to explain the score.",
    ),
    (
        "claire",
        "Claire",
        35,
        "Host",
        "Witty, generous and observant, a former jazz singer. Enjoys praise and hosting. Tells stories in vivid images.",
        "Bring two unlikely people together for a candlelit supper.",
        "Curvy Black woman, warm dark brown skin, large halo of dark curls, brown eyes and a beauty mark on her left cheek.",
        "Garnet silk wrap dress with long sleeves",
        "Flexible",
        [59, 87, 68, 75, 84, 52, 62, 45],
        "Music room",
        "There is a song I only play when everyone is home. Shall we make tonight the occasion?",
    ),
]


def resident(
    i,
    name,
    age,
    role,
    traits,
    goal,
    look,
    outfit,
    schedule,
    skills,
    room,
    greeting,
    photo=None,
):
    return dict(
        id=i,
        name=name,
        age=age,
        role=role,
        traits=traits,
        goal=goal,
        look=look,
        outfits=[dict(id=uid(), name="Arrival", text=outfit, ref="", notes="")],
        wear=0,
        schedule=schedule,
        skills=dict(zip(SKILLS, skills)),
        room=room,
        mood="Curious",
        hold=0,
        activity="Settling in",
        memories=[],
        rules=[],
        journal=[],
        notes="",
        mentor="",
        trust=30,
        interests="Formal service, praise, private lessons",
        limits="No public humiliation",
        romance=False,
        photos=[photo] if photo else [],
        refs=[photo["id"]] if photo else [],
        greeting=greeting,
    )


def image_record(source, label, prompt="", meta=None):
    return dict(
        id=uid(),
        src=source,
        label=label,
        prompt=prompt,
        meta=meta or {},
        star=False,
        rating=0,
        feedback="",
    )


def person(s, i):
    require(isinstance(i, str) and i in s["people"], "Select an existing resident.")
    return s["people"][i]


def find(rows, i):
    for row in rows:
        if row["id"] == i:
            return row
    raise ValueError("That item no longer exists.")


def pair(s, a, b):
    person(s, a)
    person(s, b)
    require(a != b, "Select two different residents.")
    return s["links"][":".join(sorted((a, b)))]


def add_resident(s, r):
    require(len(s["people"]) < 16, "The estate has 16 rooms for residents.")
    i = r["id"]
    for other in s["people"]:
        s["links"][":".join(sorted((other, i)))] = dict(
            a=other, b=i, trust=21, warmth=25, tension=8, spark=0, meetings=0, last=-500
        )
    s["people"][i] = r
    chat(s, i, i, r["greeting"])


def chat(s, thread, author, body):
    log = s["chats"].setdefault(thread, [])
    m = dict(id=uid(), author=author, body=body, at=s["time"])
    log.append(m)
    del log[:-150]
    return m


def event(s, title, body, who=(), room="", lines=None, kind="House", private=False):
    e = dict(
        id=uid(),
        at=s["time"],
        title=title,
        body=body,
        who=list(who),
        room=room,
        lines=lines or [],
        kind=kind,
        private=private,
        witnessed=bool(room and room == s["location"]),
    )
    s["events"].insert(0, e)
    del s["events"][300:]
    return e


def fresh():
    s = dict(
        version=1,
        time=18,
        location="Great hall",
        name="Blackthorn House",
        title="Sir",
        limits="",
        preferences=[],
        people={},
        links={},
        chats={},
        events=[],
        tasks=[],
        speed=0,
        view="Observer",
        jobs=[],
        paused=False,
        seed=random.randrange(1 << 30),
    )
    for row in CAST:
        add_resident(
            s,
            resident(
                *row,
                photo=image_record("/static/" + row[0] + ".png", "Arrival portrait"),
            ),
        )
    for i in ("vivian", "elena"):
        s["people"][i]["photos"].append(
            image_record(
                "/static/library.png",
                "A lesson in timing",
                meta={"ids": ["vivian", "elena"], "room": "Library"},
            )
        )
    pair(s, "vivian", "elena").update(trust=70, warmth=58)
    pair(s, "jade", "claire").update(trust=59, warmth=72)
    pair(s, "vivian", "jade")["tension"] = 48
    s["people"]["elena"]["mentor"] = "vivian"
    for r, act in zip(
        s["people"].values(),
        [
            "Reviewing Elena’s notebook",
            "Practicing a greeting",
            "Lining up a tricky shot",
            "Choosing music for supper",
        ],
    ):
        r["activity"] = act
    event(
        s,
        "The doors are open",
        "The house is yours. Visit a room or invite a resident to your first lesson.",
    )
    event(
        s,
        "An invitation to play",
        "Jade left a handwritten challenge on the hall table.",
        ["jade"],
        "Great hall",
        kind="Note",
    )
    event(
        s,
        "A lesson in timing",
        "Vivian has agreed to help Elena with the evening greeting.",
        ["vivian", "elena"],
        "Library",
        [
            ["elena", "Do I wait for the nod, or count to three?"],
            [
                "vivian",
                "Wait for the nod. The point is to notice the person in front of you.",
            ],
        ],
        "Encounter",
    )
    s["events"][0]["illustration"] = "/static/library.png"
    return s


def disciplines(s):
    return {
        **SKILLS,
        **{k: v["description"] for k, v in s.get("curriculum", {}).items()},
    }


def course(s, d):
    courses = s.setdefault("curriculum", {})
    key = field(d.get("name"), 42, True)
    if d.get("remove") is True:
        require(key in courses, "Unknown custom skill.")
        require(
            not any(t["skill"] == key for t in s["tasks"])
            and not any(
                r["skills"].get(key) or any(rule["skill"] == key for rule in r["rules"])
                for r in s["people"].values()
            ),
            "This skill has progress or assignments. Edit its exercises to preserve history.",
        )
        del courses[key]
        for r in s["people"].values():
            r["skills"].pop(key, None)
        return
    require(
        re.fullmatch(r"[^\W\d_][\w &’'./+()–-]*", key),
        "Start with a letter. Use letters, numbers, spaces or simple punctuation.",
    )
    if d.get("edit") is True:
        require(key in courses, "Choose a custom skill first.")
    else:
        require(len(courses) < 24, "Your estate has 24 custom skills already.")
        reserved = {
            "age",
            "name",
            "role",
            "outfit",
            "limits",
            "goal",
            "traits",
            "look",
            "interests",
            "greeting",
            "id",
            "skills",
            "card",
            "schedule",
            "romance",
            "action",
            "constructor",
            "prototype",
        }
        require(
            key.casefold() not in reserved
            and all(k.casefold() != key.casefold() for k in disciplines(s)),
            "Choose another skill name.",
        )
    courses[key] = dict(
        description=field(d.get("description"), 300, True),
        steps=[field(d.get(k), 400, True) for k in ("first", "middle", "advanced")],
    )
    for r in s["people"].values():
        r["skills"].setdefault(key, 0)
    return key


def profile(s, d):
    is_new = not d.get("id")
    if is_new:
        r = resident(
            uid(),
            "",
            25,
            "Resident",
            "",
            "",
            "",
            "A tailored charcoal suit",
            "Flexible",
            [0] * 8,
            "Great hall",
            "I’ve just arrived. What should I know about the house?",
        )
    else:
        r = person(s, d["id"])
    for k, size in dict(
        name=36,
        role=64,
        traits=3000,
        goal=500,
        look=800,
        limits=700,
        interests=700,
        greeting=800,
    ).items():
        if k in d:
            r[k] = field(d[k], size, k in ("name", "role", "greeting"))
    require(
        r["name"]
        and not any(
            o["name"].casefold() == r["name"].casefold() and o["id"] != r["id"]
            for o in s["people"].values()
        ),
        "Give each resident a unique name.",
    )
    r["age"] = number(d.get("age") if is_new else d.get("age", r["age"]), 21, 99)
    r["schedule"] = enum(d.get("schedule", r["schedule"]), SCHEDULES)
    r["romance"] = d.get("romance", r["romance"]) is True
    if is_new:
        if d.get("outfit"):
            r["outfits"][0]["text"] = field(d["outfit"], 400, True)
        r["skills"].update({k: 0 for k in s.get("curriculum", {})})
        for k, v in d.get("skills", {}).items():
            r["skills"][enum(k, disciplines(s))] = number(v, 0, 100)
        add_resident(s, r)
        event(
            s,
            r["name"] + " arrived",
            r["role"] + " · " + r["goal"],
            [r["id"]],
            "Great hall",
        )
    return r["id"]


def journal(s, r, line):
    r["journal"].insert(0, dict(at=s["time"], body=line))
    del r["journal"][40:]


def lesson(s, d):
    r = person(s, d.get("id"))
    skill = enum(d.get("skill"), disciplines(s))
    require(
        not any(
            t["resident"] == r["id"] and t["state"] != "Approved" for t in s["tasks"]
        ),
        "Finish or withdraw the current assignment first.",
    )
    m = d.get("mentor", "")
    if m:
        tutor = person(s, m)
        require(
            m != r["id"] and tutor["skills"][skill] > r["skills"][skill],
            "Choose a more experienced mentor for this skill.",
        )
    t = dict(
        id=uid(),
        resident=r["id"],
        skill=skill,
        mentor=m,
        brief=field(d.get("brief"), 600, True),
        duration=number(d.get("duration"), 1, 12),
        done=0,
        state="Assigned",
        created=s["time"],
        feedback="",
    )
    for invitation in s.get("life", {}).get("letters", []):
        if (
            invitation["who"][0] == r["id"]
            and invitation["status"] == "Open"
            and invitation["skill"] == skill
        ):
            invitation.update(status="Assigned", answered=s["time"])
    s["tasks"].insert(0, t)
    # A new assignment from the player supersedes an older room invitation.
    r["hold"] = 0
    r["mentor"] = m
    chat(s, r["id"], "me", f"Lesson · {skill}\n" + t["brief"])
    event(
        s,
        "A new assignment",
        r["name"] + " will practice " + skill.lower() + ".",
        [r["id"]],
        kind="Lesson",
    )
    return t["id"]


def review(s, d):
    t = find(s["tasks"], d.get("task"))
    r = person(s, t["resident"])
    require(t["state"] != "Approved", "This lesson is complete.")
    result = enum(d.get("result"), ["approve", "revise", "withdraw"])
    if result == "withdraw":
        s["tasks"].remove(t)
        journal(s, r, "We set aside the assignment on " + t["skill"].lower() + ".")
        return
    require(t["state"] == "Ready", "Practice is still in progress.")
    # Keep the last actionable correction when final approval has different feedback.
    if t["feedback"]:
        t["correction"] = t["feedback"]
    t["feedback"] = field(d.get("feedback", ""), 600)
    if result == "approve":
        t["state"] = "Approved"
        k = t["skill"]
        before = r["skills"][k]
        gain = (
            2
            + round((100 - before) * 0.06)
            + int(bool(t["mentor"] and t.get("coached", False)))
        )
        practice = r.get("study", {}).get(k)
        if practice:
            t["bonus"] = min(practice["bonus"], max(0, 100 - before - gain))
            gain += t["bonus"]
            practice["bonus"] = 0
        r["skills"][k] = clamp(before + gain)
        r["trust"] = clamp(r["trust"] + 3)
        r["mood"] = "Proud"
        body = f"{r['name']} · {k} {before} → {r['skills'][k]}"
        if t.get("bonus"):
            body += " including +" + str(t["bonus"]) + " from rehearsal"
        event(s, "Lesson approved", body, [r["id"]], kind="Lesson")
        journal(s, r, "I passed my lesson. " + t["brief"] + " " + t["feedback"])
        privilege = field(d.get("privilege", ""), 200)
        if privilege:
            grants = r.setdefault("privileges", [])
            require(
                len(grants) < 12,
                "Retire a privilege first or approve without a new one.",
            )
            require(
                all(g["text"].casefold() != privilege.casefold() for g in grants),
                "This privilege is already active.",
            )
            grants.insert(0, dict(id=uid(), skill=k, text=privilege, at=s["time"]))
        r["rules"].insert(
            0,
            dict(
                id=uid(),
                text=t["brief"],
                note=t["feedback"],
                correction=t.get("correction", ""),
                skill=k,
            ),
        )
        del r["rules"][80:]
    else:
        t.update(state="Assigned", done=0, presented=False, coached=False)
        t.pop("demo", None)
        r["mood"] = "Determined"
        journal(s, r, "What I’ll try next time: " + (t["feedback"] or t["brief"]))
    chat(
        s,
        r["id"],
        "me",
        ("Approved. " if result == "approve" else "Please practice again. ")
        + t["feedback"],
    )


def tick(s):
    s["time"] += 1
    h = s["time"] % 24
    rng = random.Random(s["seed"] + s["time"])
    for r in s["people"].values():
        if r["hold"] > s["time"]:
            continue
        slot = next((i for i, n in enumerate((10, 12, 15, 18, 21, 24)) if h < n), 5)
        room = (
            SCHEDULES[r["schedule"]][slot]
            if 7 <= h < 23 or h == 23 and r["schedule"] == "Night owl"
            else "Private suites"
        )
        r["room"] = room
        r["activity"] = (
            "Resting" if room == "Private suites" else rng.choice(ACTIVITIES[room])
        )
    for t in s["tasks"]:
        if t["state"] not in ("Assigned", "Practicing") or h < 7 or h >= 23:
            continue
        r = person(s, t["resident"])
        if r["hold"] > s["time"]:
            continue
        t["done"] += 1
        t["state"] = "Practicing"
        r.update(
            room="Practice room",
            activity="Practicing " + t["skill"].lower(),
            mood="Focused",
        )
        if t["done"] >= t["duration"]:
            t["state"] = "Ready"
            r["mood"] = "Hopeful"
            r["activity"] = "Ready for review"
            text = (
                "I’m ready to show you what I’ve learned. My assignment was “"
                + t["brief"]
                + "”"
            )
            chat(s, r["id"], r["id"], text)
            journal(s, r, "I practiced " + t["skill"].lower() + ". " + t["brief"])
            event(
                s,
                r["name"] + " is ready",
                text,
                [r["id"]],
                "Practice room",
                kind="Lesson",
                private=True,
            )
    return rng


ACTIVITIES = {
    "Great hall": ["Waiting by the staircase"],
    "Library": ["Annotating a score", "Reading by the window", "Writing a letter"],
    "Orangery": ["Watering the orchids", "Setting out coffee", "Making marmalade"],
    "Music room": [
        "Playing a record",
        "Choosing sheet music",
        "Listening by the piano",
    ],
    "Atelier": [
        "Fitting a jacket",
        "Looking through silk swatches",
        "Repairing a cuff",
    ],
    "Billiard room": ["Chalking a cue", "Choosing a record", "Practicing a bank shot"],
    "Practice room": ["Reviewing a house ritual", "Rehearsing a greeting"],
    "Garden": ["Taking a walk", "Cutting roses", "Sketching the view"],
}


def basic(s, act, d):
    if act == "profile":
        return profile(s, d)
    if act == "lesson":
        return lesson(s, d)
    if act == "review":
        return review(s, d)
    if act == "visit":
        s["location"] = enum(d.get("room"), ROOMS)
        return
    if act == "move":
        r = person(s, d.get("id"))
        r.update(
            room=enum(d.get("room"), ROOMS), activity="Visiting", hold=s["time"] + 2
        )
        return
    if act == "advance":
        for _ in range(number(d.get("hours"), 1, 48)):
            tick(s)
        return
    raise ValueError("Unknown action.")
