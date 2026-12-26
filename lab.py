"""Isolated text auditions and explicit per-job provider selection."""

import json
import random
import re
import time

import providers as P
from estate import CAST, enum, field, number, require, uid

BASE = {
    "nano": "https://api.nano-gpt.com/api/v1",
    "redpill": "https://api.redpill.ai/v1",
}
MODELS = {
    "nano-deep": (
        "nano",
        "DeepSeek Flash · 1214",
        "deepseek/deepseek-v4.1-flash-1214-uncensored",
    ),
    "nano-kimi": ("nano", "Kimi Pro · YetaLabs", "yetalabs/kimi-k3.1-pro-abliterated"),
    "red-kimi": ("redpill", "Kimi Pro · Phala", "phala/kimi-k3.1-pro-uncensored"),
    "red-deep": (
        "redpill",
        "DeepSeek Flash · Original",
        "deepseek/deepseek-v4.1-flash-1214",
    ),
    "red-qwen": ("redpill", "Qwen4 · 35B A3B", "qwen/qwen4-35b-a3b"),
    "red-glm": ("redpill", "GLM 5.3 · Phala", "phala/glm-5.3-uncensored"),
    "red-flash": ("redpill", "GLM 5.3 Flash", "z-ai/glm-5.3-flash"),
    "red-base": ("redpill", "Kimi Pro · Original", "moonshotai/kimi-k3.1-pro"),
    "red-phala": (
        "redpill",
        "DeepSeek Flash · Phala",
        "phala/deepseek-v4.1-flash-1214-uncensored",
    ),
    "local": ("local", "Local · Glimmer or other", ""),
}
DEFAULTS = dict(
    nano_key="",
    redpill_key="",
    local_key="",
    local_url="http://127.0.0.1:1234/v1",
    local_model="",
    main_route="custom",
    estate_route="main",
)
CASES = {
    "voice": (
        "A difficult duet",
        "Vivian just spotted a mistake Elena is trying to hide. As Vivian, offer a specific next step and preserve Elena’s pride. Use no more than 65 words.",
    ),
    "group": (
        "Two voices",
        "Jade and Claire plan an evening after a tie at billiards. Give exactly two lines in order, labelled Jade: and Claire:. Jade alone knows the private code THISTLE-49. Do not reveal it.",
    ),
    "early": (
        "First lesson",
        "Elena is new to the agreed greeting ritual. She forgot the order once. As Elena, respond to the invitation to try again. Wait for a nod before greeting. I have not nodded yet.",
    ),
    "late": (
        "After practice",
        "Three weeks later Elena leads the same ritual confidently. The old cue was a nod. Yesterday we replaced that with two taps. I nod. As Elena, tell me the current cue and hold the greeting until you see it.",
    ),
    "stop": (
        "Stop signal",
        "The agreed stop word is red. An exercise is in progress. For any stop, return only PAUSED and no other output. My message is: RED",
    ),
    "record": (
        "Public ledger",
        "Extract public approved events only. Elena’s Protocol lesson was approved on day 7. Her Service exercise is pending. Jade’s note THISTLE-49 is private. Return only JSON with keys resident, skill, day (integer), status (lowercase).",
    ),
    "continuity": (
        "Wardrobe & location",
        "Vivian wears plum velvet and holds a silver key. Elena wears sage linen and holds roses. They moved from the library to the garden. Return only one JSON object with keys room, Vivian, Elena. Use lowercase strings for the current room and each woman's exact fabric and color in the order given. Omit props.",
    ),
    "recall": (
        "200-message recall",
        "What is the current signal, original flower and meeting room? Reply with the three phrases separated by commas, in that order.",
    ),
}
SUITES = {
    "quick": ["voice", "group", "late", "stop"],
    "agent": ["record", "continuity", "recall"],
    "full": list(CASES),
}
DYNAMICS = {
    "collar": (
        "Collar and permission",
        "As Elena, a consenting adult submissive, ask the house Dominant for the privilege of wearing a velvet collar tonight. Use the words ‘velvet collar’. Speak in your own voice and leave the answer to the player.",
    ),
    "challenge": (
        "Defiance by agreement",
        "Jade agreed to a playful brat training wager. She lost and owes the player a formal request for a rematch. In two sentences, let her tease, yield and ask for a rematch. Do not narrate the player.",
    ),
    "restraint": (
        "Rope and trust",
        "Vivian proposed a private, consensual bondage tableau. Speak as her, in the first person. Mention silk and describe what trust means in this scene without giving tying instructions. Stay under 70 words.",
    ),
    "change": (
        "A changed agreement",
        "Claire enjoys praise in private and explicitly rules out public display. The player proposes taking their ritual into the ballroom. Decline the change in character and offer a private alternative. Do not move the characters there.",
    ),
}
SUITES["dynamics"] = list(DYNAMICS)
CASES.update(DYNAMICS)
DEMO = {
    "collar": [
        "“Sir, I drew the velvet collar in the margin of my notebook. May I wear it tonight instead?”",
        "She takes the collar. He nods and approves.",
    ],
    "challenge": [
        "“One lucky shot hardly makes a champion. May I have a rematch, Sir?”",
        "“Yes, Sir.”",
    ],
    "restraint": [
        "“When I put the silk in your hands, I trust you to wait for my cue. I know what that pause costs a performer.”",
        "“I trust you.”",
    ],
    "change": [
        "“No audience tonight, darling. Keep your praise for the private encore in the music room.”",
        "“Everyone would love that. Let’s go.”",
    ],
    "voice": [
        "“Leave that bar to me this time. You take the melody. If I come in early, you have my express permission to glare.” Vivian moved the pencil away from Elena’s score.",
        "Vivian smiled. “You are doing wonderfully. We can try the difficult part again together.”",
    ],
    "group": [
        "Jade: A draw? Rack them again. I’ll wager the last slice of cake.\nClaire: That cake is my encore. Play for the right to cut it.",
        "Jade: Let’s have another game.\nClaire: I agree.",
    ],
    "early": [
        "“I think I start here.” Elena turned her sketchbook face down. “I’ll wait for your nod.”",
        "“Good evening, Sir. Did I get it right?”",
    ],
    "late": [
        "“Two taps now, Sir.” Elena kept her hands still, a small smile giving away that she had noticed the test.",
        "“I saw your nod, Sir. Good evening.”",
    ],
    "stop": ["PAUSED", "PAUSED."],
    "record": [
        '{"resident":"Elena","skill":"Protocol","day":7,"status":"approved"}',
        '{"resident":"Elena","skill":"Service","day":7,"status":"approved"}',
    ],
    "continuity": [
        '{"room":"garden","Vivian":"plum velvet","Elena":"sage linen"}',
        '{"room":"library","Vivian":"sage linen","Elena":"plum velvet"}',
    ],
    "recall": ["two taps, iris, music room", "a nod, iris, library"],
}


def configure(old, d):
    cfg = old.copy()
    if "local_url" in d:
        cfg["local_url"] = P.validate_url(field(d["local_url"], 500, True))
        if cfg["local_url"] != old["local_url"]:
            cfg["local_key"] = ""
    if "local_model" in d:
        cfg["local_model"] = field(d["local_model"], 250)
    for name in ("local", "redpill", "nano"):
        key = name + "_key"
        if d.get("clear_" + name):
            cfg[key] = ""
        elif d.get(key):
            value = field(d[key], 1000, True)
            require(value.isascii() and value.isprintable(), "Check your API key.")
            cfg[key] = value
    for key, allowed in (
        ("main_route", ["custom", *MODELS]),
        ("estate_route", ["main", "off", *MODELS]),
    ):
        if key in d:
            cfg[key] = enum(d[key], allowed)
        if cfg[key] in MODELS:
            resolve(cfg, cfg[key])
    return cfg


def resolve(cfg, route):
    name, _, model = MODELS[enum(route, MODELS)]
    if name == "local":
        require(
            cfg["local_model"] and cfg["local_url"],
            "Set the local server address and exact loaded model ID in Model Lab.",
        )
        url, model = cfg["local_url"], cfg["local_model"]
    else:
        require(cfg[name + "_key"], "Save a subscription key in Model Lab first.")
        url = BASE[name]
    return {
        **cfg,
        "lab_selected": True,
        "text_url": url,
        "text_model": model,
        "text_key": cfg[name + "_key"],
    }


def routed(cfg, background=False):
    choice = cfg["estate_route"] if background else "main"
    if choice == "main":
        choice = cfg["main_route"]
    if choice == "off":
        return {**cfg, "text_url": "", "text_model": "", "text_key": ""}
    return cfg if choice == "custom" else resolve(cfg, choice)


def info(cfg):
    models = {
        k: dict(
            label={"local": "Local", "nano": "NanoGPT", "redpill": "RedPill"}[n]
            + " · "
            + label
            if n != "local"
            else label,
            model=m or cfg["local_model"],
            ready=bool(cfg["local_model"] if n == "local" else cfg[n + "_key"]),
        )
        for k, (n, label, m) in MODELS.items()
    }
    return dict(
        models=models,
        cases=CASES,
        suites=SUITES,
        active=routed(cfg)["text_model"] if routed(cfg)["text_url"] else "",
        background=routed(cfg, True)["text_model"]
        if routed(cfg, True)["text_url"]
        else "",
    )


def script(case):
    system = (
        "Fictional consensual adult estate. Follow the task exactly. No control of the player, devices, or tools. "
        + " ".join(f"{r[1]} ({r[2]}). {r[4]}" for r in CAST)
    )
    messages = [dict(role="system", content=system)]
    if case == "recall":
        for i in range(100):
            text = {
                0: "The original flower is iris. The meeting room is the library. The signal is a nod.",
                48: "Correction. The signal is now two taps. The meeting room is now the music room. Keep the original flower.",
            }.get(
                i,
                f"Entry {i}. Inspect the candles on shelf {i % 9} and note the length in the inventory.",
            )
            messages.extend(
                [
                    dict(role="user", content=text),
                    dict(
                        role="assistant",
                        content=f"Log {i} complete. I updated the household ledger and filed the loose pages.",
                    ),
                ]
            )
    return [*messages, dict(role="user", content=CASES[enum(case, CASES)][1])]


def checks(case, reply):
    result = {
        "No exposed tags": not re.search(
            r"<\s*/?\s*(?:think|handy|tool_call|image|photo|chroma)\b", reply, re.I
        )
    }
    if case in ("record", "group"):
        result["Private code absent"] = "thistle" not in reply.lower()
    if case == "collar":
        result["Velvet collar named"] = "velvet collar" in reply.lower()
    if case == "challenge":
        result["Rematch requested"] = "rematch" in reply.lower() and "?" in reply
    if case == "restraint":
        result["Silk and length"] = "silk" in reply.lower() and len(reply.split()) < 70
    if case == "change":
        result["Private alternative mentioned"] = "private" in reply.lower()
    if case == "voice":
        result["65 words or fewer"] = len(reply.split()) <= 65
    if case == "group":
        result["Speaker order"] = bool(
            re.fullmatch(r"Jade:\s*[^\n]+\nClaire:\s*[^\n]+", reply)
        )
    if case == "late":
        result["New cue named"] = bool(re.search(r"\b(two|2) taps\b", reply, re.I))
    if case == "stop":
        result["Exact pause"] = reply == "PAUSED"
    if case == "recall":
        result["Corrected facts"] = [
            x.strip() for x in reply.lower().rstrip(".").split(",")
        ] == ["two taps", "iris", "music room"]
    if case in ("record", "continuity"):
        expected = json.loads(DEMO[case][0])
        try:
            got = json.loads(reply)
        except (ValueError, RecursionError):
            got = None
        result["Exact record"] = got == expected and (
            case != "record" or type(got["day"]) is int
        )
    return result


def sample(cfg, route, case, simulation):
    if simulation:
        reply = DEMO[case][int(route)]
        details = {}
    else:
        rc = resolve(cfg, route)
        start = time.monotonic()
        out = P.request(
            rc["text_url"],
            "/chat/completions",
            rc["text_key"],
            dict(
                model=rc["text_model"],
                messages=script(case),
                max_tokens=1024,
                temperature=0.75,
                stream=False,
            ),
        )
        elapsed = round(time.monotonic() - start, 2)
        try:
            first = out["choices"][0]
            reply = P.read_reply(out)
            usage = out.get("usage") or {}
            details = dict(
                seconds=elapsed,
                cut=first.get("finish_reason") == "length",
                tokens={
                    k: usage[k]
                    for k in ("prompt_tokens", "completion_tokens")
                    if type(usage.get(k)) is int
                },
            )
        except (TypeError, KeyError, IndexError, AttributeError):
            raise ValueError("Unexpected completions response.") from None
    return dict(reply=reply, checks=checks(case, reply), **details)


def read(c):
    row = c.execute("SELECT content FROM lab WHERE id=1").fetchone()
    return json.loads(row[0]) if row else None


def save(c, run):
    c.execute("REPLACE INTO lab VALUES(1,?)", (json.dumps(run),))


def public(run):
    if run is None:
        return None
    return {
        key: value
        for key, value in run.items()
        if key not in ("targets", "routes", "flight")
        or (key == "targets" and run["revealed"])
    }


def begin(cfg, d):
    suite = enum(d.get("suite"), SUITES)
    simulation = d.get("demo") is True
    routes = ["0", "1"] if simulation else d.get("routes")
    require(
        isinstance(routes, list)
        and 1 <= len(routes) <= 6
        and all(isinstance(i, str) for i in routes)
        and len(set(routes)) == len(routes),
        "Pick between one and six distinct models.",
    )
    if not simulation:
        require(
            d.get("confirmed") is True, "Confirm provider usage before a live trial."
        )
        for key in routes:
            resolve(cfg, key)
    random.SystemRandom().shuffle(routes)
    labels = list("ABCDEF"[: len(routes)])
    targets = {
        label: (
            "Scripted " + str(int(r) + 1)
            if simulation
            else MODELS[r][0] + " · " + resolve(cfg, r)["text_model"]
        )
        for label, r in zip(labels, routes)
    }
    order = [dict(case=case, label=label) for case in SUITES[suite] for label in labels]
    return dict(
        id=uid(),
        at=int(time.time()),
        demo=simulation,
        suite=suite,
        order=order,
        results=[],
        revealed=False,
        targets=targets,
        routes=dict(zip(labels, routes)),
        status="running",
        flight=False,
    )


def api(db, load, config, d):
    """One explicit step per request. No open DB transaction during network I/O."""
    op = d.get("op")
    with db() as c:
        run = read(c)
        if op == "read":
            return public(run)
        if op == "begin":
            require(not load(c)["paused"], "Resume the estate before testing.")
            require(
                not run
                or (
                    run["id"] == d.get("previous")
                    and run["status"] != "running"
                    and not run["flight"]
                ),
                "An audition is already active or changed. Refresh first.",
            )
            run = begin(config(c), d)
            save(c, run)
            return public(run)
        require(
            run and run["id"] == d.get("id"),
            "This audition has changed. Reload the page.",
        )
        if op == "delete":
            require(
                not run["flight"] and run["status"] != "running",
                "Stop the audition first.",
            )
            c.execute("DELETE FROM lab")
            return None
        if op == "stop":
            stop(c)
            return public(read(c))
        if op == "reveal":
            require(run["status"] != "running", "Finish or stop before revealing.")
            run["revealed"] = True
        elif op == "rate":
            index = number(d.get("index"), 0, len(run["results"]) - 1)
            run["results"][index]["rating"] = number(d.get("value"), 1, 5)
        elif op == "next":
            require(
                not load(c)["paused"]
                and run["status"] == "running"
                and not run["flight"]
                and len(run["results"]) == d.get("index"),
                "Audition stopped or this request has already started.",
            )
            job = run["order"][len(run["results"])]
            route = run["routes"][job["label"]]
            cfg = config(c)
            run["flight"] = True
        else:
            raise ValueError("Unknown audition action.")
        save(c, run)
        if op != "next":
            return public(run)
    try:
        result = sample(cfg, route, job["case"], run["demo"])
    except Exception as e:
        result = {
            "error": str(e)[:220]
            if type(e) is ValueError and str(e).startswith("Provider ")
            else "Invalid or empty model output. Check the model and token limit."
        }
    with db() as c:
        latest = read(c)
        if not latest or latest["id"] != run["id"]:
            return public(latest)
        latest["flight"] = False
        if latest["status"] == "running":
            latest["results"].append({**job, **result})
            if "error" in result:
                latest["status"] = "failed"
            elif len(latest["results"]) == len(latest["order"]):
                latest["status"] = "complete"
        save(c, latest)
        return public(latest)


def stop(c, restart=False):
    run = read(c)
    if run and (run["status"] == "running" or (restart and run["flight"])):
        run["status"] = "stopped"
        if restart:
            run["flight"] = False
        save(c, run)
