"""Project Devotion • run with Python 3.11 or newer."""
import contextlib
import json
import mimetypes
import os
import secrets
import sqlite3
import sys
import threading
import time
import traceback
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import estate as E

ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get("DEVOTION_DATA",ROOT/"data"))
VERSION="1.0.0"
LOCK=threading.RLock()
SESSIONS={}
FAILURES={}
ACCESS=os.environ.get("DEVOTION_PASSWORD","") or secrets.token_urlsafe(20)
LOCAL=os.environ.get("DEVOTION_HOST","127.0.0.1")
PORT=int(os.environ.get("DEVOTION_PORT","8797"))
STATIC=ROOT/"static"
BOOT=time.time()

@contextlib.contextmanager
def db():
    with LOCK,contextlib.closing(sqlite3.connect(DATA/"estate.sqlite3",timeout=15)) as c, c:
        yield c
def encode(d):
    return json.dumps(d,ensure_ascii=False,separators=(",",":"))
def save(c,s):
    s["revision"]=s.get("revision",0)+1
    c.execute("replace into world values(1,?)",(encode(s),))
def load(c):
    return json.loads(c.execute("select content from world where id=1").fetchone()[0])
def init():
    DATA.mkdir(exist_ok=True,parents=True)
    with db() as c:
        c.executescript("""
        create table if not exists world(id integer primary key,content text);
        create table if not exists media(id text primary key,mime text,content blob);
        create table if not exists saves(id text primary key,title text,at integer,content text);
        create table if not exists config(id integer primary key,content text);
        """)
        if not c.execute("select count(*) from world").fetchone()[0]:
            save(c,E.fresh())
def view(c,s):
    return dict(**s,release=VERSION,rooms=E.ROOMS,disciplines=E.SKILLS)
def action(c,s,d):
    return E.basic(s,d.get("action"),d)

class Handler(BaseHTTPRequestHandler):
    server_version="Devotion"
    sys_version=""
    def log_message(self,*args):
        pass
    def send(self,status,content,mime="application/json",cookie=None,cache=False):
        if not isinstance(content,bytes):content=encode(content).encode()
        self.send_response(status)
        if cookie:self.send_header("Set-Cookie",cookie)
        self.send_header("Content-Type",mime)
        self.send_header("Content-Length",str(len(content)))
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        self.send_header("Cache-Control","private, max-age=86400" if cache else "no-store")
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers()
        self.wfile.write(content)
    def session(self):
        cookies=SimpleCookie()
        with contextlib.suppress(Exception):cookies.load(self.headers.get("Cookie",""))
        return cookies["devotion"].value if "devotion" in cookies else ""
    def login(self,d):
        now=time.time()
        ip=self.client_address[0]
        with LOCK:
            fails=FAILURES[ip]=[t for t in FAILURES.get(ip,[]) if now-t<60]
            if len(fails)>=10:return self.send(429,{"error":"Try again in one minute."})
            if not secrets.compare_digest(str(d.get("password","")).encode(),ACCESS.encode()):
                fails.append(now)
                return self.send(403,{"error":"Incorrect estate password."})
            FAILURES.pop(ip,None)
            for k,t in list(SESSIONS.items()):
                if t<=now:del SESSIONS[k]
            token=secrets.token_urlsafe(32)
            SESSIONS[token]=now+43200
        return self.send(200,{"ok":True},cookie="devotion="+token+"; HttpOnly; SameSite=Strict; Path=/; Max-Age=43200"+("; Secure" if os.getenv("DEVOTION_HTTPS")=="1" else ""))
    def handle_api(self):
        url=urlsplit(self.path).path
        post=self.command=="POST"
        if not post and (url=="/" or url.startswith("/static/")):
            path=(STATIC/("index.html" if url=="/" else url[8:])).resolve()
            if path.parent!=STATIC.resolve() or not path.is_file():return self.send(404,{})
            mime=mimetypes.guess_type(path)[0] or "application/octet-stream"
            return self.send(200,path.read_bytes(),mime,cache=mime.startswith("image/"))
        if not post and url=="/health":return self.send(200,{"version":VERSION})
        if post:
            origin=self.headers.get("Origin","")
            if (origin and urlsplit(origin).netloc!=self.headers.get("Host")) or self.headers.get("X-Devotion")!="1":
                return self.send(403,{"error":"Refresh Project Devotion using its own address."})
            n=int(self.headers.get("Content-Length","0"))
            E.require(0<n<=12_000_000,"Upload a file under 8 MB.")
            d=json.loads(self.rfile.read(n))
            E.require(isinstance(d,dict),"Expected an object.")
            if url=="/login":return self.login(d)
        token=self.session()
        if SESSIONS.get(token,0)<=time.time():return self.send(401,{"error":"Sign in to your estate."})
        if post and url=="/logout":
            SESSIONS.pop(token,None)
            return self.send(200,{},cookie="devotion=; Path=/; Max-Age=0")
        if not post and url.startswith("/media/"):
            with db() as c:row=c.execute("select mime,content from media where id=?",(url[7:],)).fetchone()
            if row:return self.send(200,row[1],row[0],cache=True)
            return self.send(404,{})
        if (post and url!="/action") or (not post and url!="/state"):return self.send(404,{})
        with db() as c:
            s=load(c)
            result=None
            if post:
                result=action(c,s,d)
                save(c,s)
            reply={"state":view(c,s),"result":result}
        self.send(200,reply)
    def do_GET(self):
        try:self.handle_api()
        except (BrokenPipeError,ConnectionResetError):pass
        except (ValueError,TypeError,KeyError,AttributeError,OverflowError,IndexError) as e:
            self.send(400,{"error":str(e) if type(e) is ValueError else "Invalid input. Check the form."})
        except Exception:
            traceback.print_exc()
            self.send(500,{"error":"Request failed. Check the local server log."})
    do_POST=do_GET
class Server(ThreadingHTTPServer):
    daemon_threads=True
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(25)
        return sock,addr
def start():
    if LOCAL not in ("localhost","127.0.0.1") and len(os.getenv("DEVOTION_PASSWORD",""))<12:
        sys.exit("Set DEVOTION_PASSWORD to at least 12 characters for LAN access.")
    init()
    server=Server((LOCAL,PORT),Handler)
    url=f"http://127.0.0.1:{server.server_port}/"
    print(f"Project Devotion {VERSION} on {LOCAL}:{server.server_port}",flush=True)
    if not os.getenv("DEVOTION_PASSWORD"):
        print("Local session password:",ACCESS,flush=True)
        url+="#"+ACCESS
    if "--open" in sys.argv and LOCAL=="127.0.0.1":webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=="__main__":start()
