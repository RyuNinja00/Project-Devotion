"""Project Devotion • run with Python 3.11 or newer."""

import contextlib
import json
import mimetypes
import os
import secrets
import signal
import sqlite3
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import engine as V
import estate as E
import handy
import hybrid
import lab
import scenes

HANDY = handy.Controller()

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DEVOTION_DATA", ROOT / "data"))
VERSION = "3.0.0-prototype.6"
LOCK = threading.RLock()
# Authentication is process-local. Use elapsed time rather than the host's
# adjustable wall clock, and keep admission state separate from SQLite I/O.
AUTH_LOCK = threading.Lock()
SESSIONS = {}
FAILURES = {}
SESSION_SECONDS = 43200
FAILURE_SECONDS = 60
MAX_FAILURE_IPS = 4096
MAX_SESSIONS = 1024
ACCESS = os.environ.get("DEVOTION_PASSWORD", "") or secrets.token_urlsafe(20)
LOCAL = os.environ.get("DEVOTION_HOST", "127.0.0.1")
PORT = int(os.environ.get("DEVOTION_PORT", "8797"))
STATIC = ROOT / "static"
BOOT = time.time()


def prune_sessions(now):
    """Called with AUTH_LOCK held; remove expired tokens permanently."""
    for token, deadline in list(SESSIONS.items()):
        if deadline <= now:
            del SESSIONS[token]


def session_valid(token):
    with AUTH_LOCK:
        prune_sessions(time.monotonic())
        return token in SESSIONS


@contextlib.contextmanager
def db():
    with (
        LOCK,
        contextlib.closing(sqlite3.connect(DATA / "estate.sqlite3", timeout=15)) as c,
        c,
    ):
        yield c


def encode(d):
    return json.dumps(d, ensure_ascii=False, separators=(",", ":"))


def save(c, s):
    s["revision"] = s.get("revision", 0) + 1
    c.execute("replace into world values(1,?)", (encode(s),))


def load(c):
    return json.loads(c.execute("select content from world where id=1").fetchone()[0])


def init():
    DATA.mkdir(exist_ok=True, parents=True)
    with db() as c:
        c.executescript("""
        create table if not exists world(id integer primary key,content text);
        create table if not exists media(id text primary key,mime text,content blob);
        create table if not exists saves(id text primary key,title text,at integer,content text);
        create table if not exists lab(id integer primary key,content text);
        create table if not exists config(id integer primary key,content text);
        """)
        if not c.execute("select count(*) from world").fetchone()[0]:
            save(c, E.fresh())
        hybrid.init(c)
        lab.stop(c, restart=True)
        s = V.S.migrate(load(c))
        V.agency.end_run(s, "The server restarted. Start a new run to continue.")
        if not s["clock"]:
            s["clock"] = time.time()
        for j in V.pending(s):
            if j["kind"] == "decision":
                j.update(status="Cancelled", label="Decision cancelled on restart")
                continue
            if j["status"] == "Working":
                j.update(
                    status="Failed",
                    error="Interrupted by restart. Verify the provider before retrying.",
                )
        save(c, s)


def view(c, s):
    return {**V.public(c, s, VERSION), "bridge": hybrid.status(c)}


def action(c, s, d):
    op = str(d.get("action", "")).strip()
    if op in ("stop", "restore", "resetResident") or (
        op == "chat" and V.is_stop(d.get("message"))
    ):
        HANDY.stop("Estate session ended")
        lab.stop(c)
    return V.action(c, s, d)


def control(token, d):
    op = d.get("op")
    if op == "stop":
        return HANDY.stop()
    if op == "status":
        return HANDY.summary()
    E.require(not hybrid.origin(), "Use Handy Adaptive inside Marinara.")
    if op == "ack":
        E.require(d.get("confirmed") is True, "Verify the physical stop first.")
        return HANDY.acknowledge()
    tab = d.get("tab")
    E.require(isinstance(tab, str) and 16 <= len(tab) <= 80, "Missing control tab.")
    owner = token, tab
    if op == "beat":
        return HANDY.beat(owner, d.get("job"))
    E.require(op in ("check", "play"), "Unknown device operation.")
    with db() as c:
        E.require(not load(c)["paused"], "Resume the estate before using the device.")
        if op == "play":
            return HANDY.play(owner, d)
    return HANDY.check(owner, d)


def update_time(now):
    with db() as c:
        s = load(c)
        speed = s["speed"]
        if not speed or s["paused"]:
            return
        changed = False
        # Persisted wall-clock anchors may be in the future after NTP correction
        # or a host clock change. Rebase without inventing elapsed estate time.
        if now < s["clock"]:
            s["clock"] = now
            changed = True
        job = V.agency.in_flight(s)
        if job and not V.agency.unchanged(s, job):
            # An invalid decision no longer deserves the inference grace window.
            V.agency.supersede(s, job)
            job = None
            changed = True
        current_job = bool(job)
        if current_job:
            deadline = job["payload"].get("graceUntil", 0)
            latest = now + V.DECISION_GRACE_SECONDS
            if deadline > latest:
                # The original deadline is no longer trustworthy after a clock
                # correction. Never wait longer than one normal grace period.
                job["payload"]["graceUntil"] = latest
                changed = True
        elapsed = (now - s["clock"]) * speed / 3600
        # Slow inference near a tick boundary used to invalidate every decision.
        # Leave the clock anchor intact so the next tick catches up, with a hard cap.
        if elapsed < 1 or (
            current_job and now < job["payload"].get("graceUntil", 0)
        ):
            if changed:
                save(c, s)
            return
        V.simmer(c, s, min(int(elapsed), 48))
        s["clock"] = now if elapsed >= 48 else s["clock"] + int(elapsed) * 3600 / speed
        save(c, s)


def run_job():
    with db() as c:
        s = load(c)
        j = min(
            (j for j in reversed(s["jobs"]) if j["status"] == "Queued"),
            key=lambda j: j["kind"] != "reply",
            default=None,
        )
        if not j:
            if V.agency.playing(s) and not V.pending(s):
                V.continue_run(c, s)
                save(c, s)
                return True
            return False
        j["status"] = "Working"
        save(c, s)
    try:
        with db() as c:
            cfg, args = V.work(c, s, j)

        def active():
            with db() as connection:
                latest = load(connection)
                target = next(
                    (queued for queued in latest["jobs"]
                     if queued["id"] == j["id"] and queued["status"] == "Working"),
                    None,
                )
                if not target:
                    return False
                if target["kind"] == "decision" and not V.agency.unchanged(latest, target):
                    # Once observed invalid, it is terminal even if context changes
                    # back before the original provider call returns.
                    V.agency.supersede(latest, target)
                    save(connection, latest)
                    return False
                return True

        if not active():
            return True
        res = V.perform(j, cfg, args, active)
        with db() as c:
            latest = load(c)
            target = next((k for k in latest["jobs"] if j["id"] == k["id"]), None)
            if target and target["status"] == "Working":
                V.finish(c, latest, target, res)
                save(c, latest)
    except V.P.JobCancelled:
        # A false liveness check already persisted a terminal state or observed
        # explicit cancellation. Never retry a possibly accepted remote request.
        return True
    except Exception as ex:
        with db() as c:
            latest = load(c)
            changed = False
            for k in latest["jobs"]:
                if k["id"] == j["id"] and k["status"] == "Working":
                    changed = True
                    if k["kind"] == "decision":
                        detail = (
                            str(ex)[:180]
                            if type(ex) is ValueError
                            else "Model unavailable or malformed response."
                        )
                        V.agency.finish(latest, k, None, detail)
                        continue
                    k.update(
                        status="Failed",
                        error=str(ex)[:240]
                        if type(ex) is ValueError
                        else "Unexpected provider response. Check the selected API format.",
                    )
            if changed:
                save(c, latest)
    return True


def runner(clock=False):
    while True:
        try:
            if clock:
                update_time(time.time())
            elif run_job():
                continue
        except Exception:
            traceback.print_exc()
        time.sleep(5 if clock else 0.75)


class BodyTimeout(Exception):
    """The declared request body did not arrive within its read budget."""


class Handler(BaseHTTPRequestHandler):
    BODY_TIMEOUT = 120
    server_version = "Devotion"
    sys_version = ""

    def log_message(self, *args):
        pass

    def send(self, status, content, mime="application/json", cookie=None, cache=False):
        if not isinstance(content, bytes):
            content = encode(content).encode()
        self.send_response(status)
        if getattr(self, "bridge_origin", ""):
            self.send_header("Access-Control-Allow-Origin", self.bridge_origin)
            self.send_header("Vary", "Origin")
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header(
                "Access-Control-Allow-Headers", "Authorization, Content-Type"
            )
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Cache-Control", "private, max-age=86400" if cache else "no-store"
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        # A response may disappear after the transaction committed. Do not
        # attempt another response or mistake the disconnect for a failed action.
        with contextlib.suppress(BrokenPipeError, ConnectionResetError, ConnectionAbortedError, TimeoutError):
            self.end_headers()
            self.wfile.write(content)

    def session(self):
        cookies = SimpleCookie()
        with contextlib.suppress(Exception):
            cookies.load(self.headers.get("Cookie", ""))
        return cookies["devotion"].value if "devotion" in cookies else ""

    def login(self, d):
        ip = self.client_address[0]
        token = None
        with AUTH_LOCK:
            now = time.monotonic()
            prune_sessions(now)
            # Entries are small (at most ten timestamps per peer) and expire
            # on any login attempt, not just when that peer returns.
            for peer, times in list(FAILURES.items()):
                active = [t for t in times if now - t < FAILURE_SECONDS]
                if active:
                    FAILURES[peer] = active
                else:
                    del FAILURES[peer]
            fails = FAILURES.get(ip, [])
            if len(fails) >= 10 or (
                not fails and len(FAILURES) >= MAX_FAILURE_IPS
            ):
                # Do not evict an active throttle to admit an unknown peer.
                status, body = 429, {"error": "Try again in one minute."}
            elif not secrets.compare_digest(
                str(d.get("password", "")).encode(), ACCESS.encode()
            ):
                fails.append(now)
                FAILURES[ip] = fails
                status, body = 403, {"error": "Incorrect estate password."}
            else:
                FAILURES.pop(ip, None)
                if len(SESSIONS) >= MAX_SESSIONS:
                    status, body = 429, {
                        "error": "Too many active sessions. Sign out of an existing session or wait for one to expire."
                    }
                else:
                    token = secrets.token_urlsafe(32)
                    SESSIONS[token] = now + SESSION_SECONDS
        # Never perform potentially blocking socket I/O under the auth lock.
        if token is None:
            return self.send(status, body)
        return self.send(
            200,
            {"ok": True},
            cookie="devotion="
            + token
            + f"; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_SECONDS}"
            + ("; Secure" if os.getenv("DEVOTION_HTTPS") == "1" else ""),
        )

    def read_body(self, limit, length_error):
        # This HTTP/1.0 server supports fixed-length JSON only. Reject
        # ambiguous framing rather than accepting a complete-looking prefix.
        lengths = self.headers.get_all("Content-Length", [])
        E.require(
            len(lengths) == 1 and self.headers.get_all("Transfer-Encoding") is None,
            "Provide one Content-Length and no Transfer-Encoding.",
        )
        length = lengths[0].strip()
        E.require(length.isascii() and length.isdecimal(), length_error)
        n = int(length)
        E.require(0 < n <= limit, length_error)
        deadline = time.monotonic() + self.BODY_TIMEOUT
        timeout = self.connection.gettimeout()
        raw = bytearray()
        try:
            while len(raw) < n:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise BodyTimeout()
                self.connection.settimeout(min(timeout, remaining) if timeout else remaining)
                # read1 performs at most one underlying read, so an active
                # trickle cannot keep extending the total body deadline.
                chunk = self.rfile.read1(min(n - len(raw), 65536))
                E.require(bool(chunk), "Incomplete request body.")
                raw.extend(chunk)
            if time.monotonic() > deadline:
                raise BodyTimeout()
        except TimeoutError:
            raise BodyTimeout() from None
        finally:
            self.connection.settimeout(timeout)
        return json.loads(raw)

    def bridge(self):
        host = hybrid.origin()
        if not host or self.headers.get("Origin") != host:
            return self.send(403, {"error": "Unconfigured Marinara origin."})
        self.bridge_origin = host
        if self.command == "OPTIONS":
            return self.send(204, b"")
        if (
            self.command != "POST"
            or self.headers.get_content_type() != "application/json"
        ):
            return self.send(405, {"error": "Use a JSON POST."})
        # Reject unauthorized callers before waiting for or buffering their
        # body. Release the database lock while the authorized body arrives,
        # then verify the key again in the transaction that serves the command.
        header = self.headers.get("Authorization", "")
        admitted = None
        if header.startswith("Bearer "):
            with db() as c:
                admitted = hybrid.authorize(c, header)
        if not admitted:
            self.close_connection = True
            return self.send(401, {"error": "Pair again using a valid Estate key."})
        d = self.read_body(8192, "Invalid command length.")
        E.require(isinstance(d, dict), "Invalid command.")
        with db() as c:
            estate = hybrid.authorize(c, header)
            if not estate or estate != admitted:
                status, reply = 401, {"error": "Pair again using a valid Estate key."}
            else:
                s = load(c)
                write = d.get("op") != "read"
                if write and (d.get("estate") != estate or d.get("revision") != s["revision"]):
                    status, reply = 409, {
                        "error": "The estate changed. Refresh before trying again."
                    }
                else:
                    if write:
                        hybrid.execute(c, s, d)
                        save(c, s)
                    status, reply = 200, hybrid.snapshot(s, estate)
        self.send(status, reply)

    def handle_api(self):
        url = urlsplit(self.path).path
        if url == "/bridge":
            return self.bridge()
        if self.command == "OPTIONS":
            return self.send(404, {})
        post = self.command == "POST"
        if not post and (url == "/" or url.startswith("/static/")):
            path = (STATIC / ("index.html" if url == "/" else url[8:])).resolve()
            if path.parent != STATIC.resolve() or not path.is_file():
                return self.send(404, {})
            if (
                path.name
                in {"estate.png", "vivian.png", "elena.png", "claire.png", "jade.png"}
                and hybrid.origin()
                and self.headers.get("Origin") == hybrid.origin()
            ):
                self.bridge_origin = hybrid.origin()
            mime = (
                {
                    ".js": "text/javascript",
                    ".css": "text/css",
                    ".html": "text/html",
                    ".svg": "image/svg+xml",
                }.get(path.suffix)
                or mimetypes.guess_type(path)[0]
                or "application/octet-stream"
            )
            return self.send(
                200, path.read_bytes(), mime, cache=mime.startswith("image/")
            )
        if not post and url == "/health":
            return self.send(200, {"version": VERSION})
        token = self.session()
        if post:
            origin = self.headers.get("Origin", "")
            if (
                origin and urlsplit(origin).netloc != self.headers.get("Host")
            ) or self.headers.get("X-Devotion") != "1":
                return self.send(
                    403, {"error": "Refresh Project Devotion using its own address."}
                )
            # Login is the only unauthenticated JSON endpoint. An invalid
            # session must not consume a body buffer or hold a read deadline.
            if url != "/login" and (not token or not session_valid(token)):
                self.close_connection = True
                return self.send(401, {"error": "Sign in to your estate."})
            d = self.read_body(12_000_000, "Upload a file under 8 MB.")
            E.require(isinstance(d, dict), "Expected an object.")
            if url == "/login":
                return self.login(d)
        # A session can expire or be revoked while an authorized POST reads
        # its fixed-length body. Do not rely on the earlier admission check.
        if not session_valid(token):
            return self.send(401, {"error": "Sign in to your estate."})
        if post and url == "/bridge-key":
            with db() as c:
                reply = hybrid.manage(c, d.get("op"))
                save(c, load(c))
            return self.send(200, reply)
        if post and url == "/decision-preview":
            with db() as c:
                reply = V.agency.preview(load(c), d.get("id"), d.get("socialTurn") is True)
            return self.send(200, reply)
        if post and url == "/prompt-preview":
            if V.is_stop(d.get("message")):
                return self.send(200, {"stop": True})
            with db() as c:
                result = scenes.preview(load(c), d)
                cfg = lab.routed(V.config(c))
                result["model"] = cfg["text_model"] if cfg["text_url"] else ""
                result["cap"] = result["settings"]["tokens"] or (
                    1024 if cfg.get("lab_selected") else 420
                )
            return self.send(200, result)
        if post and url == "/lab":
            return self.send(200, {"run": lab.api(db, load, V.config, d)})
        if post and url == "/handy":
            return self.send(200, control(token, d))
        if post and url == "/logout":
            HANDY.stop("Signed out")
            with db() as c:
                lab.stop(c)
            with AUTH_LOCK:
                SESSIONS.pop(token, None)
            return self.send(200, {}, cookie="devotion=; Path=/; Max-Age=0")
        if not post and url.startswith("/media/"):
            with db() as c:
                row = c.execute(
                    "select mime,content from media where id=?", (url[7:],)
                ).fetchone()
            if row:
                return self.send(200, row[1], row[0], cache=False)
            return self.send(404, {})
        if (post and url != "/action") or (not post and url != "/state"):
            return self.send(404, {})
        if post and (
            d.get("action") == "stop"
            or d.get("action") == "chat"
            and V.is_stop(d.get("message"))
        ):
            HANDY.stop("Estate stop")
        with db() as c:
            s = load(c)
            if not post and self.headers.get("X-Revision") == str(s["revision"]):
                reply = {"unchanged": True}
            else:
                result = None
                if post:
                    result = action(c, s, d)
                    save(c, s)
                reply = {"state": view(c, s), "result": result}
        self.send(200, reply)

    def do_GET(self):
        try:
            self.handle_api()
        except BodyTimeout:
            with contextlib.suppress(OSError):
                self.send(408, {"error": "Request body timed out. Refresh before trying again."})
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except (
            ValueError,
            TypeError,
            KeyError,
            AttributeError,
            OverflowError,
            IndexError,
        ) as e:
            with contextlib.suppress(OSError):
                self.send(
                    400,
                    {
                        "error": str(e)
                        if type(e) is ValueError
                        else "Invalid input. Check the form."
                    },
                )
        except Exception:
            traceback.print_exc()
            with contextlib.suppress(OSError):
                self.send(500, {"error": "Request failed. Check the local server log."})

    do_POST = do_GET
    do_OPTIONS = do_GET


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(25)
        return sock, addr


def check_storage(expect_existing=False):
    """Probe the configured folder with a disposable SQLite transaction.

    Do not create a new estate, run migrations, inspect existing contents, or
    modify an existing database. A successful check is not an integrity test.
    """
    if not DATA.is_dir():
        raise NotADirectoryError("Data directory does not exist or is not a directory.")
    database = DATA / "estate.sqlite3"
    if expect_existing and (not database.is_file() or database.stat().st_size == 0):
        raise OSError("Expected existing estate.sqlite3 is missing, empty or not a file. Check the upgrade volume or verified backup copy.")
    if database.exists() or database.is_symlink():
        if not database.is_file():
            raise OSError("estate.sqlite3 is not a regular file.")
        # Opening without truncation verifies file permissions without writing.
        with database.open("r+b"):
            pass
    with tempfile.TemporaryDirectory(prefix=".devotion-storage-", dir=DATA) as folder:
        with contextlib.closing(sqlite3.connect(Path(folder) / "probe.sqlite3")) as c:
            with c:
                c.execute("create table probe(value integer)")
                c.execute("insert into probe values(1)")
            if c.execute("select value from probe").fetchone() != (1,):
                raise OSError("SQLite write verification failed.")


def storage_error(error):
    return (
        f"Storage check failed for {DATA}: {error}\n"
        "Check DEVOTION_DATA, the actual mounted directory, and the running "
        "user's directory and database permissions. Do not replace an existing "
        "database. Use python app.py --check-storage to verify access."
    )


def start():
    expect_existing = "--expect-existing" in sys.argv
    if expect_existing and "--check-storage" not in sys.argv:
        sys.exit("--expect-existing requires --check-storage; no server was started.")
    if "--check-storage" in sys.argv:
        try:
            check_storage(expect_existing=expect_existing)
        except (OSError, sqlite3.Error) as error:
            sys.exit(storage_error(error))
        print(f"SQLite storage writable: {DATA}" +
              (" (existing estate file found)" if expect_existing else ""), flush=True)
        return
    if (
        LOCAL not in ("localhost", "127.0.0.1")
        and len(os.getenv("DEVOTION_PASSWORD", "")) < 12
    ):
        sys.exit("Set DEVOTION_PASSWORD to at least 12 characters for LAN access.")
    try:
        init()
    except (PermissionError, NotADirectoryError, IsADirectoryError, FileExistsError) as error:
        sys.exit(storage_error(error))
    except sqlite3.OperationalError as error:
        # SQLite extended result codes share the low byte with their primary code.
        code = getattr(error, "sqlite_errorcode", 0) & 0xff
        if code in (sqlite3.SQLITE_CANTOPEN, sqlite3.SQLITE_READONLY, sqlite3.SQLITE_PERM):
            sys.exit(storage_error(error))
        raise
    server = Server((LOCAL, PORT), Handler)
    for clock in (True, False):
        threading.Thread(target=runner, args=(clock,), daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    print(f"Project Devotion {VERSION} on {LOCAL}:{server.server_port}", flush=True)
    if not os.getenv("DEVOTION_PASSWORD"):
        print("Local session password:", ACCESS, flush=True)
        url += "#" + ACCESS
    if "--open" in sys.argv and LOCAL == "127.0.0.1":
        webbrowser.open(url)
    signal.signal(signal.SIGTERM, signal.default_int_handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        HANDY.stop("Server shutting down")
        server.server_close()
        if not HANDY.done.wait(7) or HANDY.summary()["phase"] == "Unconfirmed":
            print(handy.UNKNOWN, flush=True)


if __name__ == "__main__":
    start()
