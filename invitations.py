"""Correspondence between residents. All effects happen on the estate clock."""

import hashlib
import json

import estate as E

KINDS = {"Offer", "Accept", "Counter", "Decline"}
OPEN = {"Waiting", "Booked"}
LABEL = {
    "Duet": "a duet",
    "Challenge": "a match",
    "Study": "a rehearsal",
    "Repair": "a peace walk",
    "Secret": "a confidence",
}
REPLY_HOURS = 36
GRACE = 6


def waking(t):
    h = t % 24
    return t if 7 <= h <= 22 else t + (7 - h) % 24


def live(s, i):
    return next(
        (x for x in s["agency"]["threads"] if i in x["who"] and x["status"] in OPEN),
        None,
    )


def enabled(s, who):
    a = s["agency"]
    return (
        a["invites"]
        and s["life"]["social"]
        and (a["mode"] == "Local" or all(i in a["selected"] for i in who))
        and all(E.person(s, i)["sociability"] for i in who)
    )


def permitted(s, who, activity, skill):
    bond = E.pair(s, *who)
    if activity == "Secret":
        return bond["trust"] >= 40
    if activity == "Repair":
        return bond["tension"] >= 15
    if activity == "Study":
        return s["life"]["practice"] and all(
            E.person(s, i)["ambition"]
            and (not skill or skill in E.person(s, i)["skills"])
            for i in who
        )
    return True


def fingerprint(s, x):
    # Never copy a profile into correspondence. Recheck both people's agreement
    # and the meaning of the skill before sharing another note or meeting.
    fields = ("name", "age", "limits", "romance", "traits", "role", "voice")
    data = [
        s["limits"],
        s["title"],
        s["curriculum"].get(x["skill"]),
        *[[E.person(s, i)[k] for k in fields] for i in x["who"]],
    ]
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def valid(s, x):
    return (
        enabled(s, x["who"])
        and permitted(s, x["who"], x["activity"], x["skill"])
        and x["guard"] == fingerprint(s, x)
    )


def owed(s, i):
    x = live(s, i)
    if x and x["status"] == "Waiting" and x["to"] == i and valid(s, x):
        return x
    return None


def change(s, x, status, result=""):
    x.update(status=status, updated=s["time"], result=result)
    s["agency"]["threads"].sort(key=lambda row: -row["updated"])
    # Earlier turns should recall the result instead of an obsolete deadline.
    for z in s["agency"]["records"]:
        if z.get("thread") == x["id"] and z["status"] == "Done":
            z["outcome"] = summary(s, x)


def cancel(s, x, reason):
    change(s, x, "Cancelled", reason)
    for z in s["agency"]["records"]:
        if z.get("thread") == x["id"] and z["status"] == "Planned":
            z.update(status="Cancelled", notice=reason)


def close_all(s, reason, actor=None):
    for x in list(s["agency"]["threads"]):
        if x["status"] in OPEN and (not actor or actor in x["who"]):
            cancel(s, x, reason)


def maintain(s):
    for x in list(s["agency"]["threads"]):
        if x["status"] not in OPEN:
            continue
        if not valid(s, x):
            cancel(s, x, "The terms or household settings changed.")
        elif x["status"] == "Waiting" and s["time"] >= x["until"]:
            change(s, x, "Expired", "The invitation went unanswered.")
        elif x["status"] == "Booked" and s["time"] - x["when"] >= GRACE:
            change(s, x, "Missed", "They couldn’t find a free hour.")


def available(s, i, j):
    if live(s, i) or live(s, j):
        return False
    # Allow space after a refusal. Don't immediately remake the same plan.
    return not any(
        i in x["who"]
        and j in x["who"]
        and s["time"] - x["updated"] < (24 if x["status"] == "Declined" else 8)
        for x in s["agency"]["threads"]
    )


def choice(s, kind, j, activity, room, skill="", x=None):
    name = E.person(s, j)["name"]
    label = LABEL[activity] + (" · " + skill if skill else "")
    prefix = {
        "Offer": f"Offer {name} ",
        "Counter": f"Suggest to {name} instead · ",
        "Accept": f"Accept {name}’s invitation · ",
        "Decline": f"Decline {name}’s invitation · ",
    }[kind]
    return dict(
        kind=kind,
        partner=j,
        title=prefix + label,
        activity=activity,
        room=room,
        skill=skill,
        thread=x["id"] if x else "",
    )


def replies(s, i, rooms):
    x = owed(s, i)
    if not x or waking(s["time"] + 1) >= x["until"]:
        return []
    j = x["notes"][-1]["author"]
    rows = [
        choice(s, k, j, x["activity"], x["room"], x["skill"], x)
        for k in ("Accept", "Decline")
    ]
    if len(x["notes"]) == 1:
        for activity in ("Duet", "Challenge", "Repair", "Study"):
            if activity == x["activity"] or (
                activity == "Challenge" and not E.person(s, i)["rivalry"]
            ):
                continue
            skill = (
                (E.person(s, i)["focus"] or "Protocol") if activity == "Study" else ""
            )
            if permitted(s, x["who"], activity, skill):
                rows.append(
                    choice(s, "Counter", j, activity, rooms[activity][2], skill, x)
                )
    return rows


def can_send(s, z):
    i, j = z["who"]
    if not enabled(s, z["who"]) or not permitted(
        s, z["who"], z["activity"], z["skill"]
    ):
        return False
    if z["kind"] == "Offer":
        return available(s, i, j)
    x = owed(s, i)
    return x and x["id"] == z["thread"] and j in x["who"] and s["time"] < x["until"]


def send(s, z):
    a = s["agency"]
    i, j = z["who"]
    kind = z["kind"]
    now = s["time"]
    if kind == "Offer":
        x = dict(id=E.uid(), who=[i, j], created=now, notes=[])
        z["thread"] = x["id"]
        a["threads"].insert(0, x)
    else:
        x = owed(s, i)
    x["notes"].append(
        dict(
            at=now,
            author=i,
            body=z["message"],
            kind=kind,
            activity=z["activity"],
            skill=z["skill"],
            method=z["method"],
        )
    )
    if kind in ("Offer", "Counter"):
        x.update(
            to=j,
            until=now + REPLY_HOURS,
            activity=z["activity"],
            skill=z["skill"],
            room=z["room"],
        )
        x["guard"] = fingerprint(s, x)
        change(s, x, "Waiting")
    elif kind == "Accept":
        when = now + 2
        if x["activity"] == "Study":
            when = max(when, *(E.person(s, k)["lastStudy"] + 6 for k in x["who"]))
        x.update(when=waking(when), to="", lines=z["lines"])
        change(s, x, "Booked")
    else:
        x["to"] = ""
        change(s, x, "Declined", E.person(s, i)["name"] + " declined.")
    a["threads"] = [
        r for n, r in enumerate(a["threads"]) if n < 40 or r["status"] in OPEN
    ]
    actor = E.person(s, i)
    actor.update(activity="Writing to " + E.person(s, j)["name"], room="Library")
    return E.event(
        s,
        actor["name"] + " · " + z["title"],
        summary(s, x),
        x["who"],
        "Library",
        [[i, z["message"]]],
        "Plan",
        True,
    )


def meetings(s, free, rng, life):
    for x in list(s["agency"]["threads"]):
        if x["status"] != "Booked" or x["when"] > s["time"]:
            continue
        if any(
            j not in free
            or life.waiting(s, j)
            or (
                x["activity"] == "Study" and s["time"] - E.person(s, j)["lastStudy"] < 6
            )
            for j in x["who"]
        ):
            continue
        scene = life.resolve(
            s,
            dict(
                kind=x["activity"],
                who=x["who"],
                skill=x["skill"],
                lines=x.pop("lines", []),
            ),
            rng,
        )
        x.update(event=scene["id"])
        change(s, x, "Kept", scene["body"])
        for j in x["who"]:
            free.remove(j)


def summary(s, x):
    a, b = (E.person(s, i)["name"] for i in x["who"])
    topic = LABEL[x["activity"]] + (" · " + x["skill"] if x["skill"] else "")
    detail = x["result"]
    if x["status"] == "Waiting":
        detail = (
            "Waiting for "
            + E.person(s, x["to"])["name"]
            + " until "
            + E.stamp(x["until"])
        )
    if x["status"] == "Booked":
        detail = x["room"] + " · " + E.stamp(x["when"])
    return f"{a} & {b} · {topic} · {x['status']}. {detail}"


def recall(s, i, selected=False):
    rows = [
        x
        for x in s["agency"]["threads"]
        if i in x["who"]
        and (not selected or enabled(s, x["who"]))
        and (x["status"] not in OPEN or valid(s, x))
    ]
    return sorted(rows, key=lambda x: (x["status"] not in OPEN, -x["updated"]))[:3]


def rehearsal_due(s, i, when):
    x = live(s, i)
    return bool(
        x
        and x["status"] == "Booked"
        and x["activity"] == "Study"
        and x["when"] - when < 6
    )


def followup(s, i, when):
    if not s["agency"]["invites"]:
        return None
    for x in recall(s, i, selected=True):
        if (
            x["status"] != "Kept"
            or when - x["updated"] > 24
            or i in x.get("discussed", [])
        ):
            continue
        peer = E.person(s, next(j for j in x["who"] if j != i))["name"]
        subject = (
            {
                "Study": "our " + x["skill"].lower() + " rehearsal",
                "Challenge": "the match",
                "Secret": "the library visit",
                "Repair": "the peace walk",
                "Duet": "our duet",
            }[x["activity"]]
            + " with "
            + peer
        )
        return dict(
            kind="Debrief",
            title="Invite " + s["title"] + " to discuss " + subject,
            topic=subject,
            room="Garden",
            skill="",
            partner="",
            thread=x["id"],
        )
    return None


def local_note(s, opt):
    label = LABEL[opt["activity"]]
    if opt["skill"]:
        label += " in " + opt["skill"].lower()
    name = E.person(s, opt["partner"])["name"]
    return {
        "Offer": f"{name}, would you join me for {label}?",
        "Accept": f"Yes, {name}. Save me the first turn.",
        "Counter": f"Could we try {label} instead? I’d like a change of pace.",
        "Decline": f"I’m going to pass this time, {name}. I need some space.",
    }[opt["kind"]]
