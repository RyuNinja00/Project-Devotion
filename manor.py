"""Original Blackthorn rituals. No source-card text, character data or executable prompts."""

from estate import (
    chat,
    clamp,
    enum,
    event,
    field,
    journal,
    lesson,
    pair,
    person,
    require,
)

RITES = [
    dict(
        phase="Morning",
        hours="07–12",
        start=7,
        title="The first key",
        room="Great hall",
        skill="Protocol",
        setting="The key to the west wing rests on a folded glove. Two residents have come to ask who may open the house.",
        request="May I earn the key by remembering your exact greeting without a reminder?",
        response="I’ll keep the key until you decide. I want to see what she does with the silence.",
        brief="Present the key, wait for my signal and greet me in the agreed form. Repeat from memory.",
    ),
    dict(
        phase="Afternoon",
        hours="12–17",
        start=12,
        title="A knot in the ledger",
        room="Atelier",
        skill="Attunement",
        setting="Braided silk, two ivory counters and a book of house agreements lie on the worktable. An apprentice has proposed a restraint ritual.",
        request="I want to design the ritual this time. I’ve marked what I want and what I’m leaving out. Will you hear my proposal?",
        response="I’ve made my own list. Let’s find out where we agree before we offer it to you.",
        brief="Design a consensual restraint scene on paper. Describe the mood, agreed roles, boundaries and a signal that changes the scene.",
    ),
    dict(
        phase="Evening",
        hours="17–21",
        start=17,
        title="The velvet wager",
        room="Billiard room",
        skill="Composure",
        setting="A velvet collar sits in an open case by the score rail. The winner may propose tonight’s ritual of service. The final decision is yours.",
        request="One game for the privilege of wearing your collar tonight. I’ve already picked the service I’d offer if I win.",
        response="Let her name her terms first. There’s more to service than winning a game.",
        brief="Offer a ritual of service in your own words. Hold your composure while I consider it, then respond to one change of terms.",
    ),
    dict(
        phase="Candlelight",
        hours="21–23",
        start=21,
        title="A place at your feet",
        room="Music room",
        skill="Initiative",
        setting="The last chord fades. Someone has placed a cushion beside your chair and a sealed proposal on the piano.",
        request="I’d like a place beside you tonight. May I read what I wrote before you decide?",
        response="She revised that letter three times. Let her finish it before you ask me what I think.",
        brief="Write an invitation to a private ritual of praise. State what you want, what you offer and what should remain private.",
    ),
    dict(
        phase="Quiet hours",
        hours="23–07",
        start=23,
        title="Letters under the door",
        room="Library",
        skill="Service",
        setting="The house has gone quiet. Two proposals for tomorrow have arrived under your door.",
        request="I’d like the first hour of service tomorrow. I left my plan on your desk.",
        response="I’ve added one suggestion in the margin. You may want to ask why.",
        brief="Prepare tomorrow’s opening ritual. Recall a preference I gave you and leave room for one decision in the morning.",
    ),
]


def terms(current, i):
    index = next(n for n, r in enumerate(RITES) if r["title"] == current["title"])
    proposals = [
        (
            "One chance at the greeting. If I miss a step, let me try again with the key still in your hand.",
            "I can keep count. She’ll want you to see how carefully she learned the order.",
        ),
        (
            "My terms are the silk we chose and the signals we agreed on. I want to describe the tableau before we decide.",
            "I’ll watch the rhythm of her answers. She knows which moments she wants to linger over.",
        ),
        (
            "Best of three. If I win, I ask to wear your collar and serve at your table. If I lose, I offer the first dance instead.",
            "Let me keep score. I want to see her ask for that collar with the same nerve she brought to the table.",
        ),
        (
            "Let me read the letter all the way through. Then I want to hear which line pleased you most.",
            "I’ll stay for the music. The last verse belongs to the two of you.",
        ),
        (
            "The first hour is yours. I’d like to choose how it begins.",
            "She has a plan. My suggestion can wait for morning.",
        ),
    ]
    return proposals[index][current["ids"].index(i)]


def phase(s):
    h = s["time"] % 24
    return next((x for x in reversed(RITES) if h >= x["start"]), RITES[-1])


def standing(s, i):
    count = sum(
        1
        for task in s["tasks"]
        if task["resident"] == i and task["state"] == "Approved"
    )
    return dict(
        count=count,
        rank="Steward"
        if count >= 6
        else "Trusted"
        if count >= 3
        else "Initiate"
        if count
        else "Guest",
    )


def board(s):
    rite = phase(s)
    key = str(s["time"] - (s["time"] - rite["start"]) % 24)
    previous = next((x for x in s.get("rituals", []) if x["key"] == key), None)
    ids = list(s["people"])
    standings = {i: standing(s, i) for i in ids}
    lead = ids[((int(key) // 24) + RITES.index(rite) + 3) % len(ids)]
    pool = [i for i in ids if i != lead]
    partner = max(
        pool,
        key=lambda i: (
            standings[i]["count"] >= 3,
            s["people"][i]["skills"][rite["skill"]],
            pair(s, lead, i)["trust"],
        ),
    )
    if previous:
        lead, partner = previous["ids"]
    link = pair(s, lead, partner)
    tension = link["tension"] >= 40
    response = (
        "She says she’s ready. I would like her to prove it to you before she tries to teach me."
        if tension
        else "We rehearsed together. This time I promised to let her speak for herself."
        if link["trust"] >= 65
        else rite["response"]
    )
    request = rite["request"]
    if standings[lead]["count"] >= 3:
        request = (
            "I’ve had time to practice. Let me lead the opening this time. " + request
        )
    return dict(
        current={
            **rite,
            "originalRequest": rite["request"],
            "originalResponse": rite["response"],
            "request": request,
            "response": response,
        },
        key=key,
        student=lead,
        partner=partner,
        previous=previous,
        standing=standings,
        schedule=[{k: x[k] for k in ("title", "hours", "phase")} for x in RITES],
    )


def decide(s, d):
    current = board(s)
    require(
        current["key"] == d.get("key") and not current["previous"],
        "The house has moved on. Open the current invitation.",
    )
    rite = current["current"]
    a, b = d.get("student"), d.get("partner")
    lead, partner = person(s, a), person(s, b)
    link = pair(s, a, b)
    choice = enum(d.get("choice"), ["Gather", "Teach", "Defer"])
    room = rite["room"]
    kind = rite["title"]
    row = dict(
        key=current["key"],
        title=kind,
        ids=[a, b],
        choice=choice,
        at=s["time"],
        room=room,
    )
    if choice == "Gather":
        require(
            rite["phase"] != "Quiet hours",
            "The house is asleep. Leave a lesson for tomorrow.",
        )
        require(
            not any(
                t["resident"] in [a, b] and t["state"] in ("Assigned", "Practicing")
                for t in s["tasks"]
            ),
            "A participant is in practice. Choose another pair or finish their lesson.",
        )
        require(
            not any(
                j["status"] in ("Working", "Queued")
                and j["payload"].get("thread") == "room/" + room
                for j in s["jobs"]
            ),
            "Let the room finish its reply.",
        )
        s["location"] = room
        for r in (lead, partner):
            r.update(room=room, hold=s["time"] + 2, activity=kind)
            journal(s, r, "We brought a proposal to the house · " + kind + ".")
        link.update(
            meetings=link["meetings"] + 1,
            last=s["time"],
            trust=clamp(link["trust"] + 2),
            warmth=clamp(link["warmth"] + 2),
        )
        # If the player changed the cast, adapt the lines to the relationship of that pair.
        dialogue = [
            [a, rite["request"] if a == current["student"] else phase(s)["request"]],
            [
                b,
                rite["response"]
                if [a, b] == [current["student"], current["partner"]]
                else phase(s)["response"],
            ],
        ]
        for i, body in dialogue:
            m = chat(s, "room/" + room, i, body)
            m["audience"] = [i for i, r in s["people"].items() if r["room"] == room]
        event(s, kind, rite["setting"], [a, b], room, dialogue, "Ritual")
    elif choice == "Teach":
        brief = field(d.get("brief"), 600, True)
        row["task"] = lesson(
            s,
            dict(
                id=a,
                skill=d.get("skill", rite["skill"]),
                brief=brief,
                mentor=b if d.get("mentor") is True else "",
                duration=2,
            ),
        )
        journal(s, lead, "My proposal became an assignment · " + kind + ".")
    else:
        journal(
            s,
            lead,
            "I decided to put the proposal aside for another evening · " + kind + ".",
        )
    s["rituals"] = [row, *s.get("rituals", [])][:40]
    return row


def context(s, i, shared=False):
    rite = phase(s)
    data = dict(period=rite["phase"], day=s["time"] // 24 + 1, hour=s["time"] % 24)
    if not shared:
        data["standing"] = standing(s, i)["rank"]
    recent = next(
        (
            x
            for x in s.get("rituals", [])
            if i in x["ids"]
            and s["time"] - x["at"] < 24
            and (not shared or x["choice"] == "Gather" and x["room"] == s["location"])
        ),
        None,
    )
    if recent:
        data.update(last_ritual=recent["title"], outcome=recent["choice"])
        if recent["choice"] == "Gather":
            data["opening"] = next(
                r["setting"] for r in RITES if r["title"] == recent["title"]
            )
    return data
