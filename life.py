"""Local initiative, shared plans and the writing desk. No network or hardware calls."""

import estate as E
import invitations as I

CADENCE = {"Quiet": (19,), "Normal": (10, 20), "Eager": (8, 12, 16, 20), "Off": ()}
TITLES = {
    "Duet": ("A second chair", "A duet under the lamps", "Music room"),
    "Challenge": ("A wager in chalk", "Best of three", "Billiard room"),
    "Repair": ("An olive branch", "A walk without keeping score", "Garden"),
    "Study": ("Will you be my mirror?", "A rehearsal for two", "Practice room"),
    "Secret": ("An envelope for later", "A confidence shared", "Library"),
}


def initialize(s):
    s.setdefault(
        "life",
        dict(
            plans=[],
            letters=[],
            practice=True,
            social=True,
            cadence="Normal",
            since=s["time"],
            tally=dict(meetings=0, studies=0, plans=0, letters=0),
        ),
    )


def configure(s, d):
    x = s["life"]
    x["cadence"] = E.enum(d["cadence"], CADENCE)
    for k in ("practice", "social"):
        E.require(type(d[k]) is bool, "Choose an estate setting.")
        x[k] = d[k]
    if not x["social"]:
        x["plans"] = []
    if not x["practice"]:
        x["plans"] = [p for p in x["plans"] if p["kind"] != "Study"]


def stage(s, bond):
    if bond["tension"] >= 45:
        return "Rivals"
    if bond["spark"] >= 16 and all(
        E.person(s, i)["romance"] for i in (bond["a"], bond["b"])
    ):
        return (
            "Sweethearts" if bond["spark"] >= 48 and bond["trust"] >= 65 else "Flirting"
        )
    if min(bond["trust"], bond["warmth"]) >= 68:
        return "Confidantes"
    if bond["trust"] >= 50:
        return "Friends"
    if bond["meetings"] >= 3:
        return "Familiar faces"
    return "Acquaintances"


def record(s, bond, old, title):
    x = s["life"]
    x["tally"]["meetings"] += 1
    current = stage(s, bond)
    bond["recent"] = [
        dict(at=s["time"], title=title, stage=current),
        *bond.get("recent", []),
    ][:4]
    if old != current:
        a, b = bond["a"], bond["b"]
        body = (
            f"{E.person(s, a)['name']} and {E.person(s, b)['name']} · {old} → {current}"
        )
        E.event(s, "A change between them", body, [a, b], kind="Bond", private=True)


def choose_skill(r, rng):
    if r["focus"]:
        return r["focus"]
    known = list(dict.fromkeys(rule["skill"] for rule in r["rules"]))
    if known and rng.random() < 0.7:
        return rng.choice(known[:3])
    keys = sorted(E.SKILLS, key=lambda k: r["skills"][k])
    return rng.choice(keys[:3])


def credit(s, r, k):
    item = r["study"].setdefault(k, dict(sessions=0, bonus=0))
    item.update(
        sessions=item["sessions"] + 1, bonus=min(3, item["bonus"] + 1), at=s["time"]
    )
    r["lastStudy"] = s["time"]
    s["life"]["tally"]["studies"] += 1
    return item


def practice(s, r, rng, steps):
    k = choose_skill(r, rng)
    rank = r["skills"][k]
    book = credit(s, r, k)
    example = (steps[k] if k in steps else s["curriculum"][k]["steps"])[
        0 if rank < 25 else 1 if rank < 65 else 2
    ]
    thought = rng.choice(
        [
            "I lost the thread halfway through and started over. The second time I knew where to pause.",
            "I tried it once from memory before looking at my notes.",
            "I changed one detail and left the rest alone. I think you’ll catch it.",
            "I wrote down exactly where I still wanted a cue.",
            "I practiced the ending first. It changed the way I began.",
        ]
    )
    if r.pop("encouraged", None) is not None:
        thought = "I heard your praise again as I started. " + thought
    insight = f"{k} · {example} {thought}"
    r.update(activity="Practicing " + k.lower(), mood="Absorbed", room="Practice room")
    E.journal(s, r, insight)
    E.event(
        s,
        r["name"] + " took the initiative",
        f"{k} · rehearsal {book['sessions']}. {example}",
        [r["id"]],
        r["room"],
        [[r["id"], thought]],
        "Practice",
        True,
    )


def weighted(rng, rows, weight):
    return rng.choices(rows, weights=[weight(r) for r in rows])[0]


def select_pair(s, available, rng):
    if len(available) < 2:
        return None
    a = weighted(rng, available, lambda i: E.person(s, i)["sociability"])
    p = E.person(s, a)
    others = [
        i
        for i in available
        if i != a
        and E.pair(s, a, i)["last"] <= s["time"] - 2
        and not ((x := I.live(s, a)) and i in x["who"])
    ]
    if not others:
        return None

    def weight(i):
        bond = E.pair(s, a, i)
        q = E.person(s, i)
        interest = 30 + min(60, s["time"] - bond["last"]) + bond["warmth"] // 2
        if p["room"] == q["room"]:
            interest += 65
        if p["mentor"] == i or q["mentor"] == a:
            interest += 35
        return interest + min(p["rivalry"], bond["tension"]) + q["sociability"] // 2

    return a, weighted(rng, others, weight)


def propose(s, a, b, rng):
    plans = s["life"]["plans"]
    if not I.available(s, a, b) or any(i in x["who"] for i in (a, b) for x in plans):
        return
    p, q = E.person(s, a), E.person(s, b)
    bond = E.pair(s, a, b)
    kinds = ["Challenge", "Study", "Secret", "Duet"]
    if bond["tension"] >= 40 and (
        bond.get("lastPlan") == "Challenge" or rng.random() < 0.7
    ):
        kind = "Repair"
    else:
        weights = [
            (p["rivalry"] + q["rivalry"]) / 2,
            (p["ambition"] + q["ambition"]) / 2
            if s["life"]["practice"] and not any(waiting(s, i) for i in (a, b))
            else 0,
            max(0, bond["trust"] - 25),
            35,
        ]
        kind = rng.choices(
            kinds,
            weights=[
                w * 0.15 if k == bond.get("lastPlan") else w
                for k, w in zip(kinds, weights)
            ],
        )[0]
    due = s["time"] + rng.randint(2, 5)
    if not 7 <= due % 24 < 23:
        due += (8 - due % 24) % 24
    title, _, room = TITLES[kind]
    line, answer = {
        "Duet": (
            "I keep coming in a beat too soon. Will you play the other part?",
            "Only if we trade parts halfway through.",
        ),
        "Challenge": (
            "Three frames. Winner picks the next house ritual.",
            "You can pick your own proposal. I’ll play you for first place in line.",
        ),
        "Repair": (
            "I made it a contest when you needed a friend. A walk later?",
            "Just us. Leave the scorebook here.",
        ),
        "Study": (
            "Will you watch my rehearsal and tell me the first thing you notice?",
            "Yes. And then you’ll do the same for me.",
        ),
        "Secret": (
            "There’s a page of my journal I want you to read.",
            "I’ll meet you by the reading lamp.",
        ),
    }[kind]
    if kind == "Challenge" and bond.get("score"):
        title = "A rematch in chalk"
        line = f"That last frame is still bothering me. Another three? We’re at {bond['score'][a]} to {bond['score'][b]}."
        answer = "Deal. And this time I’m breaking."
    if kind == "Study":
        line = f"I want to sharpen my {p['focus'].lower() or 'timing'}. Will you watch the part where I hesitate?"
        answer = "Yes. Watch my " + (q["focus"].lower() or "entrance") + " in return."
    plans.append(
        dict(who=[a, b], kind=kind, at=due, created=s["time"], room=room, title=title)
    )
    E.event(
        s,
        title,
        f"{p['name']} and {q['name']} made plans for {E.stamp(due)} in the {room.lower()}.",
        [a, b],
        p["room"],
        [[a, line], [b, answer]],
        "Plan",
        True,
    )


def resolve(s, plan, rng):
    a, b = plan["who"]
    p, q = E.person(s, a), E.person(s, b)
    bond = E.pair(s, a, b)
    old = stage(s, bond)
    k = plan["kind"]
    _, title, room = TITLES[k]
    trust, warmth, tension = 3, 3, -2
    if k == "Challenge":
        winner = weighted(
            rng, [p, q], lambda r: 60 + r["skills"]["Composure"] + r["rivalry"] // 3
        )
        score = bond.setdefault("score", {a: 0, b: 0})
        score[winner["id"]] += 1
        desc = "played three frames. " + winner["name"] + " took the last one"
        title = (
            f"{winner['name']} won · {p['name']} {score[a]} to {q['name']} {score[b]}"
        )
        first, second = (
            "I could hear you counting my shots.",
            "I was counting how long you took to smile.",
        )
        trust, warmth, tension = 1, -2, 12
    elif k == "Repair":
        desc = "talked through a rivalry on the garden path"
        first, second = (
            "I miss practicing with you.",
            "Then next time we share a notebook. No scores.",
        )
        trust, warmth, tension = 5, 5, -20
    elif k == "Study":
        desc = "took turns rehearsing and correcting each other"
        first, second = (
            "I nearly asked you to prompt me.",
            "You caught yourself. That’s the part I’ll remember.",
        )
        if s["life"]["practice"]:
            for r, partner in ((p, q), (q, p)):
                if not r["ambition"]:
                    continue
                skill = plan.get("skill") or choose_skill(r, rng)
                credit(s, r, skill)
                E.journal(
                    s,
                    r,
                    "I practiced " + skill.lower() + " with " + partner["name"] + ".",
                )
                if r is p:
                    first = (
                        "Tell me where I lose you in my "
                        + skill.lower()
                        + " rehearsal."
                    )
                    second = (
                        "Right at the end. Try holding the last beat until I give the cue."
                        if q["skills"][skill] > p["skills"][skill]
                        else "That’s better than I can manage. Show me how you did it."
                    )
                else:
                    desc += " while working on " + skill.lower()
    elif k == "Secret":
        desc = "traded confidences in the library"
        first, second = (
            "I don’t usually let anyone read a first draft.",
            "Then I’ll remember what you meant, not how you wrote it.",
        )
        trust, warmth = 6, 5
    else:
        desc = "switched parts halfway through a duet"
        first, second = (
            "You slowed down for me.",
            "I liked the way it sounded when you led.",
        )
    for r, other in ((p, q), (q, p)):
        r.update(
            room=room,
            activity=title + " · " + other["name"],
            mood="Competitive" if k == "Challenge" else "Content",
        )
        E.journal(s, r, other["name"] + " and I " + desc + ".")
    bond.update(
        trust=E.clamp(bond["trust"] + trust),
        warmth=E.clamp(bond["warmth"] + warmth),
        tension=E.clamp(bond["tension"] + tension),
        meetings=bond["meetings"] + 1,
        last=s["time"],
        lastPlan=k,
    )
    if plan.get("lines"):
        first, second = plan["lines"]
    scene = E.event(
        s,
        title,
        p["name"] + " and " + q["name"] + " " + desc + ".",
        [a, b],
        room,
        [[a, first], [b, second]],
        "Outcome",
        True,
    )
    record(s, bond, old, title)
    s["life"]["tally"]["plans"] += 1
    return scene


def waiting(s, i):
    return any(t["resident"] == i and t["state"] != "Approved" for t in s["tasks"])


def replying(s, i):
    return any(
        j["kind"] == "reply"
        and j["status"] in ("Queued", "Working")
        and i in j["payload"]["ids"]
        for j in s["jobs"]
    )


def may_write(s, i, when):
    x = s["life"]
    r = E.person(s, i)
    if (
        not r["initiative"]
        or when - r["lastAsk"] < 12
        or r["hold"] > when
        or waiting(s, i)
        or replying(s, i)
    ):
        return False
    if any(
        z["who"][0] == i and z["status"] == "Open" and z["until"] > when
        for z in x["letters"]
    ):
        return False
    return sum(z["at"] // 24 == when // 24 for z in x["letters"]) < len(
        CADENCE[x["cadence"]]
    )


def ask(s, rng, steps, busy):
    x = s["life"]
    now = s["time"]
    if now % 24 not in CADENCE[x["cadence"]]:
        return
    letters = x["letters"]
    if any(z["at"] == now for z in letters):
        return
    choices = [
        r for i, r in s["people"].items() if i not in busy and may_write(s, i, now)
    ]
    # Give the writer the lead after a recent AI turn, but leave the desk
    # open when the provider is offline or the player skips a whole day.
    a = s["agency"]
    if a["mode"] == "AI" and a["auto"]:
        authored = {
            z["who"][0]
            for z in a["records"]
            if z["method"] == "AI"
            and z["status"] in ("Planned", "Done")
            and now - z["at"] < 24
        }
        choices = [
            r
            for r in choices
            if r["id"] not in authored or r["id"] not in a["selected"]
        ]

    if not choices:
        return
    r = weighted(
        rng,
        choices,
        lambda r: r["initiative"] * (1 + min(4, (now - r["lastAsk"]) // 24)),
    )
    i = r["id"]
    who = [i]
    room = rng.choice(["Library", "Music room", "Garden", "Orangery"])
    kind = "Company"
    skill = brief = ""
    note = rng.choice(
        [
            "Will you join me in the "
            + room.lower()
            + "? There’s a decision I want to make with you.",
            "Could I have ten minutes of your attention in the "
            + room.lower()
            + "? I want to tell you what I’m hoping for.",
            "May I have you to myself in the " + room.lower() + " for a little while?",
        ]
    )
    if r["goal"] and rng.random() < 0.5:
        note += " I keep coming back to this. " + r["goal"]
    peers = [
        bond
        for bond in s["links"].values()
        if i in (bond["a"], bond["b"])
        and now - bond["last"] <= 12
        and all(
            E.person(s, j)["sociability"]
            and j not in busy
            and not waiting(s, j)
            and not replying(s, j)
            and E.person(s, j)["hold"] <= now
            for j in (bond["a"], bond["b"])
        )
    ]
    last = next((z["kind"] for z in letters if z["who"][0] == i), "")
    if (
        x["practice"]
        and r["study"]
        and last != "Demonstration"
        and (rng.random() < 0.62 or not peers)
    ):
        skill = max(r["study"], key=lambda k: r["study"][k]["at"])
        level = r["skills"][skill]
        brief = (steps[skill] if skill in steps else s["curriculum"][skill]["steps"])[
            0 if level < 25 else 1 if level < 65 else 2
        ]
        kind = "Demonstration"
        room = "Practice room"
        rehearsals = r["study"][skill]["sessions"]
        request = (
            "I want to earn your approval"
            if r["ambition"] >= 75
            else "I’d like a little guidance"
        )
        opening = rng.choice(
            [
                f"{request} on {skill.lower()}. Would you set me this exercise?",
                f"I’ve rehearsed {skill.lower()} {rehearsals} time{'s' if rehearsals != 1 else ''}. May I have a proper assignment now?",
                f"You’ll notice the difference in my {skill.lower()}. Give me an hour to prove it?",
                f"I picked out a {skill.lower()} exercise. Will you be the one to judge it?",
            ]
        )
        note = f"{opening} “{brief}”"
    elif (
        x["social"]
        and r["sociability"]
        and peers
        and last != "Together"
        and (rng.random() < 0.65 or last == "Company")
    ):
        link = max(peers, key=lambda bond: bond["last"])
        other = link["b"] if link["a"] == i else link["a"]
        who.append(other)
        name = E.person(s, other)["name"]
        kind = "Together"
        note = (
            f"{name} and I both want to go first. Will you hear us out in the {room.lower()}?"
            if link["tension"] >= 40
            else f"{name} and I have been comparing notes. Could we both have your attention in the {room.lower()}?"
        )
    if not last or rng.random() < 0.45:
        intro = r["signature"]
    elif r["rivalry"] >= 70:
        intro = "I’d like the first chance to impress you."
    elif r["initiative"] < 40:
        intro = "I almost kept this to myself."
    elif r["sociability"] >= 75:
        intro = "I have something in mind for us."
    else:
        intro = ""
    body = f"{s['title']}, " + (intro + " " if intro else "") + note
    deliver(s, r, who, kind, room, body, skill, brief)
    return i


def deliver(s, r, who, kind, room, body, skill, brief):
    now = s["time"]
    i = r["id"]
    x = s["life"]
    letters = x["letters"]
    item = dict(
        id=E.uid(),
        at=now,
        until=now + 48,
        visible=now,
        status="Open",
        who=who,
        kind=kind,
        body=body,
        room=room,
        skill=skill,
        brief=brief,
    )
    letters.insert(0, item)
    del letters[48:]
    r["lastAsk"] = now
    x["tally"]["letters"] += 1
    E.chat(s, i, i, body)["letter"] = item["id"]
    return E.event(
        s, "A request from " + r["name"], body, [i], kind="Note", private=True
    )


def respond(s, d):
    x = E.find(s["life"]["letters"], d.get("id"))
    E.require(
        x["status"] == "Open" and x["visible"] <= s["time"] < x["until"],
        "That invitation has passed.",
    )
    choice = E.enum(d.get("choice"), ["Accept", "Later", "Decline", "Encourage"])
    i = x["who"][0]
    r = E.person(s, i)
    if choice == "Later":
        x.update(visible=s["time"] + 6, until=max(x["until"], s["time"] + 12))
        return
    E.require(not replying(s, i), "Wait for the reply to finish.")
    if choice == "Accept" and x["kind"] in ("Demonstration", "Proposal"):
        E.lesson(s, dict(id=i, skill=x["skill"], brief=x["brief"], duration=1))
        text = "I have one hour to prepare. I’ll bring you the result."
    elif choice == "Accept":
        E.require(
            not any(
                waiting(s, j) or replying(s, j) or E.person(s, j)["hold"] > s["time"]
                for j in x["who"]
            ),
            "Finish the outstanding lesson, visit or reply before meeting.",
        )
        s["location"] = x["room"]
        for j in x["who"]:
            E.person(s, j).update(
                room=x["room"],
                hold=s["time"] + 2,
                activity="Meeting with " + s["title"],
            )
        if len(x["who"]) == 2:
            bond = E.pair(s, *x["who"])
            old = stage(s, bond)
            bond.update(
                last=s["time"],
                meetings=bond["meetings"] + 1,
                trust=E.clamp(bond["trust"] + 3),
            )
            record(s, bond, old, "A joint invitation")
            room = "room/" + x["room"]
            audience = [j for j, o in s["people"].items() if o["room"] == x["room"]]
            lines = (
                [
                    "You can judge this one. We’ve both prepared an opening.",
                    "I’ll happily go second. I want to see what I’m up against.",
                ]
                if bond["tension"] >= 40
                else [
                    "We wanted you to see how well we work together.",
                    "Give us one cue. She’ll start and I’ll pick up where she leaves off.",
                ]
            )
            for j, line in zip(x["who"], lines):
                E.chat(s, room, j, line)["audience"] = audience
        text = (
            "Thank you for coming to the "
            + x["room"].lower()
            + ". Let me tell you what I had in mind."
        )
        E.event(
            s,
            "An invitation accepted",
            r["name"] + " has your attention.",
            x["who"],
            x["room"],
            kind="Outcome",
            private=True,
        )
    elif choice == "Encourage":
        r["encouraged"] = s["time"]
        text = "I’ll carry that praise into my next rehearsal."
    else:
        text = (
            "Another time, then. I’ll leave you to your evening."
            if s["time"] % 24 >= 18
            else "Another time, then. I’ll leave you to your day."
        )
    if choice in ("Accept", "Encourage"):
        r.update(
            trust=E.clamp(r["trust"] + (2 if choice == "Accept" else 1)),
            mood="Delighted" if choice == "Accept" else "Encouraged",
        )
    x.update(
        status={"Accept": "Accepted", "Decline": "Declined", "Encourage": "Encouraged"}[
            choice
        ],
        answered=s["time"],
    )
    E.journal(s, r, x["kind"] + " · " + x["status"] + ". " + text)
    E.chat(s, i, i, text)
    return x["kind"]


def hour(s, rng, busy, encounter, steps, carry_out):
    x = s["life"]
    now = s["time"]
    for letter in x["letters"]:
        if letter["status"] == "Open" and letter["until"] <= now:
            letter["status"] = "Expired"
    if now % 24 == 7 and x["social"]:
        # Time apart softens unresolved friction. Older friendships need tending.
        for bond in s["links"].values():
            if bond["meetings"] and now - bond["last"] >= 36:
                bond["warmth"] = max(0, bond["warmth"] - 2)
                bond["tension"] = max(0, bond["tension"] - 3)
                bond["spark"] = max(0, bond["spark"] - 1)
    I.maintain(s)
    if not 7 <= now % 24 < 23:
        return []
    busy.update(i for i, r in s["people"].items() if r["hold"] > now or replying(s, i))
    free = [
        i
        for i, r in s["people"].items()
        if i not in busy and r["room"] != "Private suites"
    ]
    for plan in x["plans"][:]:
        if plan["at"] > now:
            continue
        if any(
            i not in free or (plan["kind"] == "Study" and waiting(s, i))
            for i in plan["who"]
        ):
            if now - plan["at"] >= 24:
                x["plans"].remove(plan)
            continue
        resolve(s, plan, rng)
        x["plans"].remove(plan)
        for i in plan["who"]:
            free.remove(i)
    carry_out(s, free, rng, steps)
    # Reserve the writer's hour before allocating incidental activities.
    writer = ask(s, rng, steps, set(s["people"]) - set(free))
    if writer:
        free.remove(writer)
    results = []
    if x["social"]:
        candidates = [i for i in free if E.person(s, i)["sociability"]]
        pair = select_pair(s, candidates, rng)
        if pair:
            a, b = pair
            p, q = E.person(s, a), E.person(s, b)
            if (
                p["room"] == q["room"]
                or rng.random() < (p["sociability"] + q["sociability"]) / 200
            ):
                q["room"] = p["room"]
                results.append(encounter(s, a, b, rng))
                if (now % 3 == 1 or rng.random() < 0.12) and not (
                    (
                        s["agency"]["auto"]
                        or s["agency"]["run"].get("state") == "Running"
                    )
                    and s["agency"]["mode"] == "AI"
                    and I.enabled(s, [a, b])
                ):
                    propose(s, a, b, rng)
                free.remove(a)
                free.remove(b)
    if x["practice"]:
        ready = [
            r
            for i in free
            if (r := E.person(s, i))["ambition"]
            and not waiting(s, i)
            and now - r["lastStudy"] >= 6
            and not I.rehearsal_due(s, i, now)
            and ("encouraged" in r or rng.random() < r["ambition"] / 140)
        ]
        if ready:
            practice(
                s,
                weighted(
                    rng,
                    ready,
                    lambda r: r["ambition"] + (120 if "encouraged" in r else 0),
                ),
                rng,
                steps,
            )
    return results
