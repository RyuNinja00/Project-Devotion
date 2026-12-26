import re

import agency
import characters
import curriculum
import invitations
import life
import manor
from estate import (
    ROOMS,
    SKILLS,
    chat,
    clamp,
    enum,
    event,
    journal,
    pair,
    person,
    require,
    stamp,
    tick,
)

CHALLENGES = {
    "Protocol": [
        "Practice a silent greeting and wait for an explicit cue.",
        "Repeat the greeting in a different room with a new arrival.",
        "Devise a formal welcome for two guests with different roles.",
    ],
    "Service": [
        "Prepare a place for supper from memory.",
        "Anticipate a guest’s needs while keeping the usual ritual.",
        "Organize an evening of service and explain the choices afterward.",
    ],
    "Initiative": [
        "Bring one idea for tomorrow’s agenda.",
        "Plan a surprise inside the agreed boundaries.",
        "Create a new house tradition. Explain when it should change.",
    ],
    "Composure": [
        "Rehearse pausing and asking for clarification.",
        "Practice a mid-scene change of plans and a graceful restart.",
        "Host a rehearsal where everyone can call a pause.",
    ],
    "Attunement": [
        "Remember one preference and ask before acting on it.",
        "Compare two versions of the same ritual and explain the difference.",
        "Design a variation that keeps the part I liked most.",
    ],
    "Mentoring": [
        "Give one specific piece of kind feedback.",
        "Guide a second resident without doing the work for her.",
        "Write a lesson plan with two different routes to success.",
    ],
    "Presentation": [
        "Choose a signature outfit and describe the intention.",
        "Build a formal entrance around a change of music.",
        "Coordinate a paired entrance and keep each individual style.",
    ],
    "Rhythm": [
        "Learn the start and pause cues in the simulator.",
        "Practice matching tempo to a change of music.",
        "Compose a timing exercise for another resident to rehearse.",
    ],
}


def insight(s, r):
    history = [
        t for t in s["tasks"] if t["state"] == "Approved" and t["resident"] == r["id"]
    ]
    votes = {k: 0 for k in r["skills"]}
    for n, t in enumerate(history[:20]):
        votes[t["skill"]] += max(1, 6 - n // 3)
    favorite = (
        max(votes, key=votes.get) if history else min(r["skills"], key=r["skills"].get)
    )
    adjacent = {
        "Protocol": "Composure",
        "Service": "Attunement",
        "Composure": "Protocol",
        "Initiative": "Presentation",
        "Attunement": "Initiative",
        "Mentoring": "Service",
        "Rhythm": "Composure",
        "Presentation": "Mentoring",
    }
    k = (
        adjacent[favorite]
        if favorite in adjacent
        and (r["skills"][favorite] >= 90 or len(history) % 3 == 2)
        else favorite
    )
    v = r["skills"][k]
    index = 0 if v < 25 else 1 if v < 65 else 2
    reason = (
        "You’ve approved "
        + str(sum(1 for t in history if t["skill"] == favorite))
        + " "
        + favorite.lower()
        + " lessons."
        if history
        else "This is one of my least practiced skills."
    )
    if k != favorite:
        reason += " I’d like to try a related skill."
    steps = CHALLENGES[k] if k in CHALLENGES else s["curriculum"][k]["steps"]
    brief = steps[index]
    if any(t["brief"] == brief for t in history[:3]):
        brief = (
            steps[min(2, index + 1)]
            if index < 2
            else "Teach another resident what worked and develop a variation. " + brief
        )
    return dict(
        skill=k, brief=brief, reason=reason, approved=len(history), focus=favorite
    )


def retrieve(entries, query, n, keys=("text",)):
    def terms(t):
        return set(re.findall(r"\w{4,}", t.lower())) - {
            "that",
            "what",
            "about",
            "tell",
            "please",
            "remember",
            "would",
            "your",
            "could",
        }

    words = terms(query)
    return sorted(
        entries, key=lambda x: -len(words & terms(" ".join(x.get(k, "") for k in keys)))
    )[:n]


VIGNETTES = [
    (
        "The piano wager",
        "bet an evening’s choice of music on a duet",
        "If I miss a note, you get to pick the record.",
        "I want the whole evening, not just one song.",
    ),
    (
        "The red envelope",
        "sealed two promises in an envelope for tomorrow",
        "Read mine after breakfast. Promise?",
        "Only if you leave yours under the blue vase.",
    ),
    (
        "Protocol by candlelight",
        "tried a greeting without a single word",
        "I keep counting the seconds aloud in my head.",
        "Then listen for my breath. Start when I go still.",
    ),
    (
        "The second key",
        "compared their ideas for a private lesson",
        "I would rather be trusted with the key than win a prize.",
        "Then tell him that. He can’t read the margins of your journal.",
    ),
    (
        "A dress rehearsal",
        "decided on a different entrance for supper",
        "Stand on the landing. Tell me when you first see me.",
        "There. Now take it slower, let the room come to you.",
    ),
    (
        "The lost ribbon",
        "found a length of burgundy ribbon inside the ledger",
        "It belonged to the first person to master the greeting.",
        "Or someone ran out of bookmarks. I like your version better.",
    ),
    (
        "Supper for two",
        "made a pact to rescue the next disastrous dinner",
        "If the conversation dies, ask about my first lesson.",
        "You’re sure? There are three versions of that story.",
    ),
    (
        "The silver bell",
        "practiced a signal until both could recognize it",
        "Once for attention. Twice if I’ve gone too far.",
        "And if you hear three, it means the tea is getting cold.",
    ),
    (
        "An unlikely alliance",
        "planned a surprise for the house",
        "Let me do the talking this time.",
        "Fine. But I get to see his face when you tell him.",
    ),
    (
        "The invitation",
        "compared two anonymous invitations",
        "I know that handwriting. I’d recognize those loops anywhere.",
        "You could still try to look surprised.",
    ),
    (
        "A matter of taste",
        "disagreed about the rules of a new game",
        "Perfect is boring if you know the ending.",
        "Only because you’ve never seen me play.",
    ),
    (
        "An evening off",
        "agreed to take an hour away from their lessons",
        "I forgot what I was like before the schedule.",
        "Then tell me something that has nothing to do with this house.",
    ),
]
FRICTION = [
    (
        "A sharp word",
        "disagreed over a correction",
        "I asked for advice, not an audience.",
        "You’re right. I should have waited until we were alone.",
    ),
    (
        "An interrupted lesson",
        "argued about being late",
        "I spent half an hour waiting for you.",
        "And I spent it trying to finish a promise I made yesterday.",
    ),
]
FLIRT = [
    (
        "A second dance",
        "invited each other to a private dance",
        "I’d like another dance. Just us this time?",
        "I was wondering how long you’d take to ask.",
    ),
    (
        "A little closer",
        "made plans for a date in the garden",
        "I keep finding excuses to borrow your books.",
        "Keep this one. Bring yourself instead tomorrow.",
    ),
]
ROOM_LIST = list(ROOMS)[:-1]


def active(s, i):
    return next(
        (t for t in s["tasks"] if t["resident"] == i and t["state"] != "Approved"), None
    )


def encounter(s, a, b, rng, forced=False):
    p, q = person(s, a), person(s, b)
    link = pair(s, a, b)
    if forced:
        require(s["location"] in ROOM_LIST, "Use a shared room.")
        for r in (p, q):
            r["room"] = s["location"]
            r["hold"] = s["time"] + 2
    else:
        require(
            p["room"] == q["room"] and p["room"] in ROOM_LIST,
            "They are in different rooms.",
        )
    loc = p["room"]
    previous = life.stage(s, link)
    chance = rng.random()
    flirt = (
        p["romance"]
        and q["romance"]
        and link["trust"] >= 40
        and link["warmth"] >= 40
        and chance > 0.64
    )
    differences = abs(p["rivalry"] - q["rivalry"]) + abs(
        p["sociability"] - q["sociability"]
    )
    tension = chance < 0.09 + differences / 790 + link["tension"] / 540
    # Everyday encounters have diminishing returns. Arguments matter even among old friends.
    trust_gain = (
        3
        if link["trust"] < 48
        else 2
        if link["trust"] < 67
        else 1
        if link["trust"] < 84
        else 0
    )
    warmth_gain = (
        4
        if link["warmth"] < 42
        else 2
        if link["warmth"] < 62
        else 1
        if link["warmth"] < 82
        else 0
    )
    items = FLIRT if flirt else FRICTION if tension else VIGNETTES
    if not tension and not flirt:
        recent = {e["title"] for e in s["events"][:9]}
        items = [i for i in items if i[0] not in recent] or items
    title, desc, x, y = rng.choice(items)
    link.update(
        trust=clamp(link["trust"] + (-4 if tension else trust_gain)),
        warmth=clamp(link["warmth"] + (-6 if tension else warmth_gain + int(flirt))),
        spark=clamp(link["spark"] + (8 if flirt else 0)),
        tension=clamp(link["tension"] + (6 if tension else -2)),
        last=s["time"],
        meetings=link["meetings"] + 1,
    )
    if not tension and not flirt and link["meetings"] % 4 == 0:
        title, desc = "Shared ambitions", "talked about their plans"
        x, y = (
            "One thing I still want to do? " + p["goal"],
            "That sounds like you. Mine is different. " + q["goal"],
        )
    text = f"{p['name']} and {q['name']} {desc}."
    for r, other in ((p, q), (q, p)):
        r.update(
            mood="Irritated" if tension else "Flushed" if flirt else "Intrigued",
            activity="Talking with " + other["name"],
        )
        journal(s, r, f"{other['name']} and I {desc}.")
    e = event(
        s,
        title,
        text,
        [a, b],
        loc,
        [[a, x], [b, y]],
        "Encounter",
        flirt or rng.random() < 0.22,
    )
    if link["meetings"] % 3 == 1 or forced:
        e["choice"] = "Open"
    life.record(s, link, previous, title)
    return e


def decide(s, d):
    from estate import find

    e = find(s["events"], d.get("event"))
    require(e.get("choice") == "Open", "This decision is closed.")
    a, b = e["who"]
    link = pair(s, a, b)
    result = enum(d.get("choice"), ["Collaborate", "Compete", "Privacy"])
    e["choice"] = result
    if result == "Compete":
        link["tension"] = clamp(link["tension"] + 8)
        body = "We’re preparing separate versions for you to judge."
    elif result == "Collaborate":
        link["trust"] = clamp(link["trust"] + 5)
        body = "We’ll work together. We’ve already agreed on a first draft."
    else:
        link["warmth"] = clamp(link["warmth"] + 4)
        body = "Thank you for letting us keep that moment to ourselves."
    for i in (a, b):
        journal(s, person(s, i), e["title"] + " · " + body)
    chat(s, a, a, body)
    s["plans"].append(
        dict(at=s["time"] + 12, who=[a, b], choice=result, title=e["title"])
    )


def migrate(s):
    if s.get("version", 1) < 4:
        for t in s.get("tasks", []):
            if t.get("mentor") and t.get("done", 0):
                t.setdefault("coached", True)
    s.update(version=5)
    agency.initialize(s)
    characters.initialize(s)
    life.initialize(s)
    for k, v in dict(
        plans=[],
        curriculum={},
        rituals=[],
        scenes={},
        background=False,
        photoAuto=False,
        photoDay=-1,
        clock=0,
    ).items():
        s.setdefault(k, v)
    for r in s["people"].values():
        r.setdefault("privileges", [])
        r.setdefault("pace", 50)
        r.setdefault("feedback", [])
    return s


def followup(s, rng):
    for plan in s["plans"][:]:
        if plan["at"] > s["time"]:
            continue
        a, b = plan["who"]
        p, q = [person(s, i) for i in (a, b)]
        result = plan["choice"]
        if result == "Compete":
            win = rng.choice([p, q])
            win["mood"] = "Triumphant"
            body = (
                win["name"]
                + " won the rehearsal by a single point. A rematch is on the cards."
            )
        elif result == "Collaborate":
            body = (
                p["name"]
                + " and "
                + q["name"]
                + " have left you a joint proposal. Ask them about it."
            )
            chat(
                s,
                a,
                a,
                "Our proposal for “"
                + plan["title"]
                + "” is a lesson in two parts. I’ll teach the opening. "
                + q["name"]
                + " will improvise the ending.",
            )
        else:
            body = "The pair have decided to keep their plans between themselves."
        event(
            s,
            plan["title"] + " · follow-up",
            body,
            [a, b],
            kind="Outcome",
            private=result == "Privacy",
        )
        s["plans"].remove(plan)


def advance(s, n):
    new = []
    for _ in range(n):
        rng = tick(s)
        followup(s, rng)
        busy = set()
        if not 7 <= s["time"] % 24 < 23:
            life.hour(s, rng, busy, encounter, CHALLENGES, agency.carry_out)
            continue
        for t in s["tasks"]:
            if t["state"] not in ("Practicing", "Ready") or t["created"] >= s["time"]:
                continue
            if t["state"] == "Ready" and t.get("presented"):
                continue
            a, b = t["resident"], t["mentor"]
            if person(s, a)["hold"] > s["time"]:
                continue
            busy.add(a)
            p = person(s, a)
            if (
                b
                and b not in busy
                and person(s, b)["hold"] <= s["time"]
                and not life.replying(s, b)
                and not (active(s, b) and active(s, b)["state"] != "Ready")
            ):
                q = person(s, b)
                q.update(room="Practice room", activity="Coaching " + p["name"])
                t["coached"] = True
                busy.add(b)
                if t["done"] == 1:
                    link = pair(s, a, b)
                    link["trust"] = clamp(link["trust"] + 4)
                    event(
                        s,
                        "A private rehearsal",
                        q["name"]
                        + " coached "
                        + p["name"]
                        + " in "
                        + t["skill"].lower()
                        + ".",
                        [b, a],
                        "Practice room",
                        [
                            [b, "Show me the moment you start to hesitate."],
                            [a, "It’s the transition. Could we try it once together?"],
                        ],
                        "Lesson",
                        True,
                    )
            if t["state"] == "Ready":
                t["presented"] = True
                t["demo"] = (
                    "I needed my notes for the last step. "
                    if p["skills"][t["skill"]] < 25
                    else "I can demonstrate the sequence without prompting. "
                    if p["skills"][t["skill"]] < 65
                    else "I can teach the sequence and adapt it if you change the cue. "
                ) + (
                    "I worked on your correction. " + t["feedback"]
                    if t["feedback"]
                    else "My focus was " + t["skill"].lower() + "."
                )
                if t["skill"] in curriculum.TRACKS and s.get("curriculum", {}).get(
                    t["skill"]
                ) == curriculum.catalog().get(t["skill"]):
                    t["demo"] = curriculum.demonstration(p, t) + (
                        " I worked on your correction. " + t["feedback"]
                        if t["feedback"]
                        else ""
                    )
        new.extend(life.hour(s, rng, busy, encounter, CHALLENGES, agency.carry_out))
        if s["agency"]["mode"] == "Local":
            actor = agency.suggest(s)
            if actor:
                agency.plan(s, actor, {}, None)
    return new


def context(s, i, public=False, query=""):
    r = person(s, i)
    peers = []
    for key, link in s["links"].items():
        if i not in key.split(":"):
            continue
        o = person(s, link["a"] if link["a"] != i else link["b"])
        peers.append(
            [
                o["name"],
                link["trust"],
                link["tension"],
                link["spark"] if o["romance"] and r["romance"] else 0,
            ]
        )
    facts = {
        k: r[k]
        for k in [
            "name",
            "age",
            "role",
            "traits",
            "goal",
            "room",
            "activity",
            "mood",
            "skills",
            "limits",
            "romance",
        ]
    }
    facts["voice"] = r.get("voice", "")
    facts["outfit"] = r["outfits"][r["wear"]]["text"]
    facts["relationships (name, trust, tension, spark)"] = peers
    if public:
        facts["skills"] = {k: r["skills"][k] for k in SKILLS}
        if facts["activity"].startswith("Practicing "):
            facts["activity"] = "Practicing"
    else:
        facts["independent practice"] = {
            k: v
            for k, v in sorted(r.get("study", {}).items(), key=lambda kv: -kv[1]["at"])[
                :3
            ]
        }
        facts["initiative"] = {k: r.get(k) for k in (*characters.DRIVES, "focus")}
        facts["personal plans"] = [
            dict(
                with_resident=person(s, next(j for j in x["who"] if j != i))["name"],
                room=x["room"],
                plan=x["title"],
                at=x["at"],
            )
            for x in s.get("life", {}).get("plans", [])
            if i in x["who"]
        ]
        facts["requests"] = [
            dict(body=x["body"], status=x["status"])
            for x in s.get("life", {}).get("letters", [])
            if x["who"][0] == i
        ][:2]
        if "agency" in s:
            facts["invitations"] = [
                invitations.summary(s, x) for x in invitations.recall(s, i)
            ]
        facts["recent decisions"] = agency.recent(s, i)[:2] if "agency" in s else []
        project = s.get("agency", {}).get("projects", {}).get(i)
        if project:
            facts["personal project"] = project
        facts["interests"] = r["interests"]
        facts["earned privileges"] = [g["text"] for g in r.get("privileges", [])]
        ratings = r.get("feedback", [])
        facts["style feedback"] = [
            {k: v for k, v in f.items() if k in ("aspect", "direction", "text")}
            for f in ratings[:5]
        ]
        facts["style balance (positive means more)"] = {
            aspect: sum(
                (1 if x["direction"] == "More" else -1)
                for x in ratings
                if x["aspect"] == aspect
            )
            for aspect in sorted({x["aspect"] for x in ratings})
        }
        facts["confirmed lessons"] = [
            {key: v for key, v in entry.items() if key != "id"}
            for entry in retrieve(r["rules"], query, 5, ("text", "note"))
        ]
        facts["personal memories"] = [
            m["text"] for m in retrieve(r["memories"], query, 8)
        ]
        facts["journal"] = r["journal"][:4]
        active_lesson = active(s, i)
        facts["practice"] = (
            {
                key: v
                for key, v in active_lesson.items()
                if key in ("skill", "brief", "feedback", "state", "demo")
            }
            if active_lesson
            else None
        )
        facts["preferences"] = [v["text"] for v in retrieve(s["preferences"], query, 8)]
        facts["proposed next lesson"] = insight(s, r)
    return facts


def offline(s, i, msg, shared=False):
    r = person(s, i)
    t = active(s, i)
    m = msg.lower()
    if not shared and "agency" in s:
        if any(
            word in m
            for word in (
                "invitation",
                "your plans",
                "your plan",
                "planning",
                "later today",
            )
        ):
            rows = invitations.recall(s, i)
            if "invitation" in m:
                for item in s["agency"]["threads"]:
                    t = item["created"]
                    when = f"day {t // 24 + 1} · {t % 12 or 12}:00 {'pm' if t % 24 >= 12 else 'am'}"
                    if i in item["who"] and when in m:
                        rows = [item]
                        break
            if rows and ("invitation" in m or rows[0]["status"] in invitations.OPEN):
                x = rows[0]
                other = person(s, next(j for j in x["who"] if j != i))["name"]
                if x["status"] == "Waiting":
                    return (
                        (
                            "I owe " + other + " an answer."
                            if x["to"] == i
                            else "I’m waiting to hear from " + other + "."
                        )
                        + " "
                        + x["notes"][-1]["body"]
                    )
                if x["status"] == "Booked":
                    return (
                        "I’m meeting "
                        + other
                        + " in the "
                        + x["room"].lower()
                        + " on "
                        + stamp(x["when"])
                        + "."
                    )
                return x["result"]
        project = s["agency"]["projects"].get(i)
        if project and "project" in m:
            return (
                project["title"]
                + " · "
                + project.get("result", project["steps"][-1]["body"])
            )
        if any(
            word in m for word in ("your plans", "your plan", "planning", "later today")
        ):
            upcoming = next((z for z in agency.current(s) if z["who"][0] == i), None)
            if upcoming:
                return (
                    "I plan to "
                    + upcoming["title"][:1].lower()
                    + upcoming["title"][1:]
                    + ". "
                    + upcoming["goal"]
                )
        if any(
            word in m
            for word in (
                "your decision",
                "what did you choose",
                "why did you",
                "your goal",
            )
        ):
            rows = agency.recent(s, i)
            if rows:
                return rows[0]["diary"] + " " + rows[0]["goal"]
    if not shared and any(
        word in m for word in ("your plans", "your plan", "planning", "later today")
    ):
        plan = next(
            (x for x in s.get("life", {}).get("plans", []) if i in x["who"]), None
        )
        if plan:
            other = person(s, next(j for j in plan["who"] if j != i))
            return (
                "I’m meeting "
                + other["name"]
                + " in the "
                + plan["room"].lower()
                + ". We agreed on something together. “"
                + plan["title"]
                + "”"
            )
    if not shared and any(
        word in m
        for word in (
            "how do you feel",
            "getting along",
            "your relationship",
            "tell me about",
        )
    ):
        for j, other in s["people"].items():
            if j != i and other["name"].lower() in m:
                bond = pair(s, i, j)
                memory = bond.get("recent", [])
                feeling = {
                    "Rivals": "I keep measuring myself against her.",
                    "Sweethearts": "I miss her when she’s away.",
                    "Flirting": "She makes me lose my train of thought.",
                    "Confidantes": "She’s the first person I take my doubts to.",
                    "Friends": "I trust her to tell me when I’m wrong.",
                    "Familiar faces": "We’re starting to find our rhythm.",
                    "Acquaintances": "I’m still getting to know her.",
                }
                return (
                    other["name"]
                    + "? "
                    + feeling[life.stage(s, bond)]
                    + (
                        " I keep thinking about “" + memory[0]["title"] + "”."
                        if memory
                        else ""
                    )
                )
    if not shared and any(
        x in m for x in ("attention", "invitation", "request", "you want", "your note")
    ):
        item = next(
            (
                x
                for x in s.get("life", {}).get("letters", [])
                if x["who"][0] == i and x["status"] == "Open"
            ),
            None,
        )
        if item:
            return item["body"]
    if (
        not shared
        and not t
        and r.get("study")
        and any(x in m for x in ("rehears", "practic", "training"))
    ):
        k = max(r["study"], key=lambda k: r["study"][k]["at"])
        return (
            "I’ve been working on "
            + k.lower()
            + ". I’ve had "
            + str(r["study"][k]["sessions"])
            + " rehearsals so far. I’d like to show you the difference."
        )
    if not shared and ("privilege" in m or "earned" in m):
        grants = r.get("privileges", [])
        return (
            ("I earned this for " + grants[0]["skill"] + " · " + grants[0]["text"])
            if grants
            else "I haven’t earned a standing privilege yet. May I propose one for my next lesson?"
        )
    if shared and any(
        term in m for term in ("terms", "wager", "proposal", "ritual", "offer")
    ):
        current = next(
            (
                x
                for x in s.get("rituals", [])
                if x["choice"] == "Gather"
                and x["room"] == s["location"]
                and i in x["ids"]
                and s["time"] - x["at"] < 6
            ),
            None,
        )
        if current:
            return manor.terms(current, i)
    if not shared and "feedback" in m and r.get("feedback"):
        f = r["feedback"][0]
        return f["direction"] + " emphasis on " + f["aspect"].lower() + ". " + f["text"]
    if shared:
        t = None
        r = {**r, "memories": [], "rules": [], "journal": []}
        if any(
            x in m
            for x in (
                "remember",
                "rule",
                "learn",
                "preference",
                "private",
                "lesson",
                "practice",
            )
        ):
            return (
                "Let’s discuss that in private. Here I’d like to talk about my goal. "
                + r["goal"]
            )
    if (
        any(x in m for x in ("what happened", "your day", "tell me about", "today"))
        and r["journal"]
    ):
        return "One thing stayed with me. " + r["journal"][0]["body"]
    if (
        any(x in m for x in ("lesson", "practice", "assignment", "training", "show me"))
        and t
    ):
        return (
            t.get("demo", "I’m working on " + t["skill"].lower() + ".")
            + " My instructions were “"
            + t["brief"]
            + "”"
        )
    if "remember" in m or "rule" in m or "learn" in m:
        notes = [z["text"] for z in retrieve(r["memories"] + r["rules"], msg, 8)]
        return (
            "I remember this. " + notes[0]
            if notes
            else "Give me something to remember. Pin it in our conversation and I’ll keep it."
        )
    if not shared and ("next" in m or "suggest" in m):
        idea = insight(s, r)
        return idea["reason"] + " My proposal: " + idea["brief"]
    if "goal" in m or "want" in m:
        return r["goal"] or "I’m still thinking about my next goal."
    if "wear" in m:
        return "I chose this for tonight. " + r["outfits"][r["wear"]]["text"]
    if "where" in m:
        return "You’ll find me in the " + r["room"].lower() + "."
    if "preference" in m and s["preferences"]:
        return "From your notes: " + s["preferences"][0]["text"]
    if "limit" in m:
        return (
            "My limits here are "
            + (r["limits"] or "something we should discuss before we start")
            + "."
        )
    variants = {
        "vivian": [
            "Shall I demonstrate the greeting, or would you like to see Elena lead it?",
            "I can spare you an hour before the piano needs me. What shall we practice?",
        ],
        "elena": [
            "I saved a page in my notebook for your next instruction.",
            "If I tried the greeting now, would you tell me where I hesitate?",
        ],
        "claire": [
            "I’ll put another record on. You can tell me what stayed with you today.",
            "Let me plan the evening. You can choose the last song.",
        ],
        "jade": [
            "Give me a challenge. One with a rule you think I’ll find hard to keep.",
            "I’ll trade you a secret for a rematch. Fair?",
        ],
    }
    replies = variants.get(
        i, [r["greeting"], r["goal"] or "How should I spend the evening?"]
    )
    return replies[(len(s["chats"].get(i, [])) // 2) % len(replies)]
