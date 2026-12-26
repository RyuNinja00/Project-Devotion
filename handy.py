"""Devotion's single-controller, finite Handy Adaptive HSP transport.

Only an explicitly confirmed plan reaches play(). No credentials or armed
state enter SQLite. Device requests never run under the estate's DB lock.
"""

import json
import math
import re
import secrets
import threading
import time
import urllib.error
import urllib.request

from estate import number, require

BASE = "https://www.handyfeeling.com/api/handy-rest/v3"
HORIZON = 1800
LEASE = 1.8
POLL = 0.46
STOP_RESERVE = 4
CHECK_TTL = 60
UNKNOWN = "Stop unconfirmed. Use the physical device controls now and verify it is stationary."


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Service:
    def __init__(self, app_id, connection_key):
        for value in (app_id, connection_key):
            require(
                isinstance(value, str) and re.fullmatch(r"[!-~]{1,256}", value),
                "Enter an Application ID and a device connection key.",
            )
        self.headers = {
            "X-Api-Key": app_id,
            "X-Connection-Key": connection_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        self.open = urllib.request.build_opener(NoRedirect).open
        self.remaining = None

    def __call__(self, path, body=None):
        if path != "/hsp/stop" and self.remaining is not None:
            require(
                self.remaining > STOP_RESERVE,
                "Low Handy request quota. Wait a minute before checking again.",
            )
        request = urllib.request.Request(
            BASE + path,
            data=None if body is None else json.dumps(body).encode(),
            headers=self.headers,
            method="PUT" if body is not None or path == "/hsp/stop" else "GET",
        )
        try:
            with self.open(request, timeout=2.5) as resp:
                quota = getattr(resp, "headers", {}).get("X-RateLimit-Remaining", "")
                if quota.isdecimal():
                    self.remaining = int(quota)
                result = json.loads(resp.read(65536))
        except urllib.error.HTTPError as exc:
            raise ValueError(
                f"Handy HTTP {exc.code} at {path}. Check your credentials and online connection."
            ) from None
        except (OSError, ValueError):
            raise ValueError(
                "Handy request failed or timed out at " + path + "."
            ) from None
        require(
            isinstance(result, dict)
            and not result.get("error")
            and isinstance(result.get("result"), dict),
            "Handy did not confirm "
            + path
            + ". Check the device, firmware and credentials.",
        )
        return result["result"]


def fraction(x):
    return type(x) in (int, float) and 0 <= x <= 1


def position(call):
    state = call("/slider/state")
    require(fraction(state.get("position")), "No valid position from the slider.")
    require(
        state.get("speed", 0) == 0,
        "Slider is moving. Stop the other controller before checking again.",
    )
    return round(100 * state["position"])


def stroke(call):
    limits = call("/slider/stroke")
    lo, hi = limits.get("min"), limits.get("max")
    require(
        fraction(lo) and fraction(hi) and lo < hi,
        "Global stroke limits could not be verified.",
    )
    return [lo, hi]


def inspect(call):
    require(
        call("/connected").get("connected") is True,
        "Handy is offline. Check the connection key and online mode.",
    )
    info = call("/info")
    status = info.get("fw_status")
    require(
        status != 2,
        "Handy requires a critical firmware update. Use the Handyverse firmware updater first.",
    )
    version = str(info.get("fw_version", ""))
    match = re.match(r"^[vV]?(\d+)(?:[.-]|$)", version)
    require(
        type(status) is int and status in (0, 1) and match and int(match[1]) >= 4,
        "A verified firmware version of 4 or newer is required.",
    )
    require(
        call("/capabilities").get("slider", 0) > 0,
        "This integration requires a physical Handy slider.",
    )
    return dict(
        firmware=version,
        update=status == 1,
        stroke=stroke(call),
        position=position(call),
    )


def validated(data):
    """Check every point again on the server. Input is relative to the existing device range."""
    low = number(data.get("low"), 0, 95)
    high = number(data.get("high"), low + 5, 100)
    cap = number(data.get("cap"), 10, 160)
    raw = data.get("actions")
    require(
        isinstance(raw, list) and 2 <= len(raw) <= 1200,
        "Choose a finite motion preview.",
    )
    points = []
    for item in raw:
        require(isinstance(item, dict), "Invalid motion point.")
        t = number(item.get("at"), 0, 90000)
        x = number(item.get("pos"), low, high)
        if not points:
            require(t == 0, "Preview must begin at zero.")
        else:
            dt = t - points[-1]["t"]
            require(
                dt >= 80 and abs(x - points[-1]["x"]) * 1000 <= dt * cap,
                "A motion point exceeds the request limits.",
            )
        points.append(dict(t=t, x=x))
    require(
        points[-1]["t"] >= 500 and len({v["x"] for v in points}) > 1,
        "Empty motion. Try another preview.",
    )
    return low, high, cap, points


def trajectory(plan, start):
    """Ease from the measured start and subdivide long segments for bounded lookahead."""
    low, high, cap, source = plan
    require(
        low <= start <= high,
        f"Slider is at {start}%, outside {low}–{high}%. Reposition while stopped, then check again.",
    )
    points = [{"t": 0, "x": start}]
    last = 0
    for p in source:
        old = points[-1]
        dx = p["x"] - old["x"]
        dt = max(
            180 if not last else 80, p["t"] - last, math.ceil(abs(dx) * 1000 / cap)
        )
        last = p["t"]
        n = max(1, math.ceil(dt / 400))
        for i in range(1, n + 1):
            x = old["x"] + round(dx * i / n)
            prev = points[-1]
            elapsed = max(
                80,
                math.ceil(abs(x - prev["x"]) * 1000 / cap),
                round(i * dt / n) - round((i - 1) * dt / n),
            )
            points.append({"x": x, "t": prev["t"] + elapsed})
    require(
        points[-1]["t"] <= 95000, "The lead-in would exceed the session length limit."
    )
    return points


class Interrupted(Exception):
    pass


def accepted(st, sid):
    return st.get("stream_id") == sid and st.get("play_state") == 2


class Controller:
    def __init__(self, factory=Service, clock=time.monotonic):
        self.factory = factory
        self.now = clock
        self.lock = threading.RLock()
        self.reset()

    def reset(self):
        self.phase = "Idle"
        self.detail = "No motion requested."
        self.owner = None
        self.api = None
        self.permit = None
        self.expires = 0
        self.sid = None
        self.status = {}
        self.abort = threading.Event()
        self.done = threading.Event()
        self.done.set()
        self.job = None
        self.stop_reason = ""

    def disconnect(self, message):
        self.phase = "Idle"
        self.detail = message
        self.owner = self.api = self.permit = self.sid = None
        self.status = {}

    def summary(self):
        with self.lock:
            if self.phase == "Checked" and self.now() >= self.expires:
                self.disconnect("Connection check expired. Check again.")
            return {"phase": self.phase, "detail": self.detail, **self.status}

    def stop(self, reason="Stop requested"):
        with self.lock:
            if self.phase in ("Checking", "Checked"):
                self.abort.set()
                self.disconnect("Connection released.")
            elif self.phase in ("Preparing", "Playing", "Stopping"):
                self.abort.set()
                self.phase = "Stopping"
                self.stop_reason = reason
                self.detail = reason + ". If motion continues, use the device controls."
                # A pending Play may arrive after this stop. The owning worker also
                # stops serially once the outstanding device command has returned.
                if self.sid is not None and not self.fast_sent:
                    self.fast_sent = True
                    self.fast_done.clear()
                    threading.Thread(
                        target=self.urgent, args=(self.api,), daemon=True
                    ).start()
            return self.summary()

    def urgent(self, api):
        try:
            api("/hsp/stop")
        except Exception:
            pass  # Only the serial stop may report confirmation.
        finally:
            self.fast_done.set()

    def check(self, owner, d):
        with self.lock:
            self.summary()
            require(
                self.phase == "Idle"
                or (self.phase == "Checked" and owner == self.owner),
                "Another controller is active. Stop it first.",
            )
            self.reset()
            self.phase = "Checking"
            self.detail = "Checking without moving…"
            self.owner = owner
            ticket = self.abort
        try:
            api = self.factory(d.get("appId"), d.get("key"))
            info = inspect(api)
        except Exception as exc:
            with self.lock:
                if ticket is self.abort:
                    self.disconnect("Connection check failed.")
            raise ValueError(
                str(exc) if type(exc) is ValueError else "Could not verify the device."
            ) from None
        with self.lock:
            require(
                not ticket.is_set() and ticket is self.abort,
                "Connection check cancelled.",
            )
            self.phase = "Checked"
            self.api = api
            self.detail = "Read-only check complete. No movement sent."
            self.status = info
            self.permit = secrets.token_urlsafe(24)
            self.expires = self.now() + CHECK_TTL
            timer = threading.Timer(CHECK_TTL + 0.1, self.summary)
            timer.daemon = True
            timer.start()
            return {**self.summary(), "permit": self.permit}

    def play(self, owner, d):
        with self.lock:
            self.summary()
            require(
                self.phase == "Checked"
                and self.permit
                and d.get("permit") == self.permit
                and owner == self.owner,
                "Run a fresh connection check in this tab.",
            )
            require(
                d.get("confirmed") is True,
                "Review and confirm placement before starting.",
            )
            plan = validated(d)
            points = trajectory(plan, self.status["position"])
            self.permit = None
            self.phase = "Preparing"
            self.detail = "Verifying limits and preparing the slider…"
            self.expires = self.now() + LEASE
            self.deadline = self.now() + 15
            self.done.clear()
            self.fast_sent = False
            self.fast_done = threading.Event()
            self.fast_done.set()
            self.ready = threading.Event()
            self.job = secrets.token_urlsafe(18)
            self.status.update(elapsed=0, duration=points[-1]["t"])
            threading.Thread(target=self.watch, args=(self.abort,), daemon=True).start()
            threading.Thread(target=self.run, args=(points,), daemon=True).start()
            return {**self.summary(), "job": self.job}

    def beat(self, owner, job):
        with self.lock:
            if (
                owner == self.owner
                and job
                and job == self.job
                and self.phase in ("Preparing", "Playing")
            ):
                if self.now() >= self.expires:
                    self.stop("Control tab timed out")
                else:
                    self.expires = self.now() + LEASE
                    self.ready.set()
            return self.summary()

    def watch(self, ticket):
        # A blocked state request must not mask the loss of the browser.
        while not ticket.wait(0.08):
            with self.lock:
                if ticket is not self.abort or self.phase not in (
                    "Preparing",
                    "Playing",
                ):
                    return
                if self.now() >= min(self.deadline, self.expires):
                    self.stop("Control heartbeat or session timed out")
                    return

    def guard(self):
        if self.abort.is_set():
            raise Interrupted()
        if self.now() >= self.expires or self.now() >= self.deadline:
            raise ValueError("Control heartbeat or session timed out.")

    def run(self, points):
        prepared = False
        possible = False
        play_unknown = False
        error = ""
        sid = secrets.randbelow(4294967295) + 1
        api = self.api

        def send(path, body=None):
            self.guard()
            return api(path, body)

        try:
            while not self.ready.wait(0.05):
                self.guard()
            require(
                stroke(send) == self.status["stroke"],
                "Global stroke changed. Check the device again.",
            )
            require(
                position(send) == points[0]["x"],
                "The slider moved after the check. Verify its new position.",
            )
            st = send("/hsp/setup", {"stream_id": sid})
            prepared = True
            with self.lock:
                self.sid = sid
            require(st.get("stream_id") == sid, "Unexpected HSP session. No play sent.")
            capacity = number(st.get("max_points"), 2, 1000000)
            require(
                position(send) == points[0]["x"]
                and stroke(send) == self.status["stroke"],
                "Device settings changed during preparation.",
            )
            self.guard()
            index = 0

            def add(ms):
                nonlocal index
                end = index
                while end < len(points) and points[end]["t"] <= ms + HORIZON:
                    end += 1
                if end == index:
                    return
                batch = points[index:end]
                require(
                    len(batch) <= min(100, capacity),
                    "Insufficient HSP buffer capacity.",
                )
                if end > capacity:
                    require(
                        points[end - capacity]["t"] <= ms,
                        "Device buffer too small for current timing.",
                    )
                res = send(
                    "/hsp/add",
                    dict(
                        points=batch, tail_point_stream_index=end - 1, flush=index == 0
                    ),
                )
                require(
                    res.get("stream_id") == sid
                    and res.get("tail_point_stream_index") == end - 1
                    and res.get("last_point_time") == batch[-1]["t"],
                    "Buffer acknowledgment did not match. Playback cancelled.",
                )
                index = end

            add(0)
            with self.lock:
                self.guard()
                possible = True
                play_unknown = True
            st = api(
                "/hsp/play",
                dict(
                    start_time=0, loop=False, playback_rate=1.0, pause_on_starving=True
                ),
            )
            play_unknown = False
            with self.lock:
                self.guard()
                self.deadline = self.now() + points[-1]["t"] / 1000 + 3
                self.phase = "Playing"
                self.detail = "Live · one pass"
            while True:
                self.guard()
                require(st.get("stream_id") == sid, "Device session changed.")
                mode = st.get("play_state")
                if mode == 2:
                    require(index == len(points), "Device stopped early.")
                    break
                ms = number(st.get("current_time"), 0, 10000000)
                with self.lock:
                    self.status["elapsed"] = min(ms, points[-1]["t"])
                if index == len(points) and (
                    ms >= points[-1]["t"]
                    or mode in (3, 4)
                    and ms >= points[-1]["t"] - 30
                ):
                    break
                require(
                    mode == 1
                    and st.get("playback_rate", 1) == 1
                    and not st.get("loop", False),
                    "Unexpected play state or rate. No automatic restart.",
                )
                require(
                    ms < points[index - 1]["t"], "Buffer ran dry. No automatic restart."
                )
                if index < len(points) and points[index - 1]["t"] - ms < 1250:
                    add(ms)
                self.abort.wait(POLL)
                st = send("/hsp/state")
        except Interrupted:
            pass
        except Exception as exc:
            error = (
                str(exc) if type(exc) is ValueError else "Unexpected device response."
            )
        finally:
            stopped = False
            if prepared:
                with self.lock:
                    self.phase = "Stopping"
                    self.detail = "Waiting for the Handy to confirm Stop."
                    self.fast_sent = True
                try:
                    stopped = accepted(api("/hsp/stop"), sid)
                except Exception:
                    pass
                self.fast_done.wait()
            with self.lock:
                self.api = self.owner = self.permit = None
                if possible and (not stopped or play_unknown):
                    self.phase = "Unconfirmed"
                    self.detail = UNKNOWN
                else:
                    if (
                        not error
                        and self.abort.is_set()
                        and getattr(self, "stop_reason", "").endswith("timed out")
                    ):
                        error = self.stop_reason + "."
                    note = (
                        "Handy confirmed Stop." if stopped else "No play command sent."
                    )
                    self.disconnect((error + " " + note).strip())
                self.done.set()

    def acknowledge(self):
        with self.lock:
            require(self.phase == "Unconfirmed", "No outstanding physical check.")
            self.disconnect(
                "Physical stop acknowledged by user. A new check is required."
            )
            return self.summary()
