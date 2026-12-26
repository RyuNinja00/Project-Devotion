"""The Marinara extension gets a separate credential and a deliberately small API."""

import hashlib
import os
import secrets
from urllib.parse import urlsplit

import engine as V
import estate as E


def origin():
    value = os.getenv("DEVOTION_MARINARA_ORIGIN", "").strip().rstrip("/")
    if not value:
        return ""
    url = urlsplit(value)
    if (
        url.scheme not in ("http", "https")
        or not url.hostname
        or url.username is not None
        or not url.port
        and ":" in url.netloc.replace("[" + url.hostname + "]", "")
        or value != f"{url.scheme}://{url.netloc}"
        or any(ch in value for ch in "*\\,")
        or not value.isascii()
        or any(ch.isspace() for ch in value)
    ):
        raise ValueError(
            "DEVOTION_MARINARA_ORIGIN must be one HTTP(S) origin without a path."
        )
    return value


def init(c):
    origin()
    c.execute(
        "create table if not exists bridge(id integer primary key, estate text, host text, digest text)"
    )
    c.execute(
        "insert or ignore into bridge values(1,?,'','')", (secrets.token_hex(16),)
    )


def status(c):
    host, digest = c.execute("select host,digest from bridge where id=1").fetchone()
    return dict(origin=origin(), issued=bool(digest and host == origin()))


def fingerprint(key):
    return hashlib.sha256(key.encode()).hexdigest()


def manage(c, op):
    E.require(op in ("issue", "revoke"), "Unknown key operation.")
    E.require(origin() or op == "revoke", "Configure DEVOTION_MARINARA_ORIGIN first.")
    key = secrets.token_urlsafe(32) if op == "issue" else ""
    c.execute(
        "update bridge set host=?,digest=? where id=1",
        (origin(), fingerprint(key) if key else ""),
    )
    return {"key": key, "bridge": status(c)}


def authorize(c, header):
    estate, host, digest = c.execute(
        "select estate,host,digest from bridge where id=1"
    ).fetchone()
    if (
        host
        and host == origin()
        and header.startswith("Bearer ")
        and secrets.compare_digest(digest, fingerprint(header[7:]))
    ):
        return estate
    return None


def take(row, keys):
    return {key: row[key] for key in keys.split()}


def snapshot(s, estate):
    immersive = s["view"] == "Immersive"
    residents = []
    for r in s["people"].values():
        resident = take(
            r, "id name age role traits goal look limits skills room mood activity"
        )
        if immersive and r["room"] != s["location"]:
            resident["activity"] = "Away"
        resident["wardrobe"] = r["outfits"][r["wear"]]["text"] if r["outfits"] else ""
        # A private replacement portrait must never be requested or replaced with
        # the wrong starter likeness in the extension.
        resident["starterPortrait"] = bool(
            r["refs"]
            and any(
                pic["id"] == r["refs"][0] and pic["src"] == f"/static/{r['id']}.png"
                for pic in r["photos"]
            )
        )
        residents.append(resident)
    return dict(
        protocol=6,
        estate=estate,
        **take(s, "revision name limits time speed paused view location"),
        mode=s["agency"]["mode"],
        paid=bool(
            s["background"]
            or s["photoAuto"]
            or (s["agency"]["auto"] and s["agency"]["mode"] != "Local")
        ),
        people=residents,
        events=[
            take(e, "at title body room who")
            for e in s["events"]
            if not e["private"] and (not immersive or not e["room"] or e["witnessed"])
        ][:12],
        invitations=[
            take(x, "id kind who body room until")
            for x in s["life"]["letters"]
            if x["status"] == "Open" and x["visible"] <= s["time"] < x["until"]
        ],
        bonds=[]
        if immersive
        else [
            dict(a=x["a"], b=x["b"], stage=V.life.stage(s, x))
            for x in s["links"].values()
        ],
    )


def execute(c, s, d):
    # Rebuild commands instead of forwarding arbitrary action/fields to the admin API.
    op = d.get("op")
    if op == "speed":
        speed = d.get("speed")
        E.require(
            type(speed) is int and speed in (0, 1, 6, 24, 60), "Invalid clock rate."
        )
        cmd = dict(
            action="lifeSettings",
            speed=speed,
            **take(s["life"], "cadence social practice"),
        )
    elif op == "advance":
        cmd = dict(action="advance", hours=1)
    elif op == "respond":
        cmd = dict(action="respond", **take(d, "id choice"))
    elif op == "memory":
        E.person(s, d["id"])
        cmd = dict(action="memory", **take(d, "id text"))
    else:
        raise ValueError("Unknown Estate command.")
    V.action(c, s, cmd)
