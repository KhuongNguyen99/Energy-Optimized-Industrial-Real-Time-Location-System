"""Bridge the existing local receiver to one Supabase snapshot. No cloud control."""
import argparse
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen, ProxyHandler, build_opener
import webbrowser

ROOT = Path(__file__).resolve().parent
SOFTWARE = ROOT.parent
PROJECT = json.loads((ROOT / "project.json").read_text(encoding="utf-8"))
HOME = "http://127.0.0.1:8767"
LOCAL = "http://127.0.0.1:8765"
VAULT = ROOT / ".env.uwb"
LOCAL_HTTP = build_opener(ProxyHandler({}))
STATIC = {"index.html", "remote.js", "monitor.css", "map.css", "map.js", "grid.js",
          "mark.svg", "project.json"}


def prepare():
    if not VAULT.exists():
        with VAULT.open("x", encoding="ascii") as f:
            json.dump({role:secrets.token_hex(12)+"."+secrets.token_urlsafe(32)
                       for role in ("gateway","viewer")}, f)
    keys = json.loads(VAULT.read_text(encoding="ascii"))
    return hashlib.sha256((keys["gateway"]+"\n"+keys["viewer"]).encode()).hexdigest()


def api(path, data, token=None, extra=None):
    headers = {"apikey":PROJECT["key"], "Content-Type":"application/json", **(extra or {})}
    if token:
        headers["Authorization"] = "Bearer "+token
    req = Request(PROJECT["url"]+path, json.dumps(data, allow_nan=False).encode(), headers)
    with urlopen(req, timeout=10) as r:
        return json.loads(r.read() or b'{}')


def login(code):
    user, password = code.split(".")
    return api("/auth/v1/token?grant_type=password",
               {"email":"uwb-"+user+"@example.com","password":password})


def reduced(s):
    """Keep radio addresses, debug errors, raw measurements and demo data local."""
    if s.get("mode") != "live":
        return {"mode":"stop","anchors":[],"tags":[],"layout":None}
    anchors = [{k:a.get(k) for k in ("id","phase","sync","radio","age")} for a in s["anchors"]]
    tags = []
    for t in s["tags"]:
        fix = t.get("fix")
        tags.append({"id":t["id"], "heard":t["heard"], "age":t["age"], "stale":t["stale"],
                     "motion":t["motion"], "trail":[[round(x,2),round(y,2)] for x,y in t["trail"][-24:]],
                     "fix":{k:fix[k] for k in ("x_m","y_m","mode","speed_m_s","initialized",
                                                "sigma_xy_m","rms_m","anchors_used")} if fix else None})
    return {"mode":"live","anchors":anchors,"tags":tags,"layout":s["layout"]}


def signature(s):
    # Send on a new packet, change of state, or heartbeat. Ignore ages alone.
    if s["mode"] != "live":
        return ("stop",)
    return (s["mode"],str(s["layout"]),bool(s.get("failed")),
            tuple((a["phase"],a["sync"],a["radio"]) for a in s["anchors"]),
            tuple((t.get("heard_at", t["heard"]),t["motion"],t["stale"],
                   (t["fix"] or {}).get("at")) for t in s["tags"]))


class Relay:
    def __init__(self):
        self.keys = json.loads(VAULT.read_text(encoding="ascii"))
        self.status = "Connecting to Supabase"
        self.last_upload = None
        self.token = None
        self.expires = 0
        self.last_key = None

    def message(self, text):
        if text != self.status:
            print(text,flush=True)
            self.status = text

    def publish(self, s):
        now = time.monotonic()
        key = signature(s)
        if self.last_upload and now-self.last_upload < 10 and key == self.last_key:
            return
        if not self.token or now >= self.expires:
            try:
                auth = login(self.keys["gateway"])
            except HTTPError as e:
                if e.code not in (400, 401):
                    raise
                self.message("Enrolling this PC")
                api("/functions/v1/uwb-enroll", self.keys)
                auth = login(self.keys["gateway"])
            if auth["user"]["app_metadata"].get("uwb_role") != "gateway":
                raise ValueError("Unexpected role")
            self.token = auth["access_token"]
            self.expires = now+auth["expires_in"]-120
        api("/rest/v1/uwb_live?on_conflict=id", {"id":1,"snapshot":reduced(s)}, self.token,
            {"Prefer":"resolution=merge-duplicates,return=minimal"})
        self.last_upload = now
        self.last_key = key
        self.message("Publishing live data" if s["mode"]=="live" else "Local receiver paused")

    def run(self, stop):
        retry = 1
        while not stop.is_set():
            try:
                with LOCAL_HTTP.open(LOCAL+"/api/state",timeout=3) as r:
                    s = json.load(r)
            except (OSError,ValueError):
                self.message("Local tracker unavailable. Start UWB Map.cmd.")
                stop.wait(3)
                continue
            try:
                self.publish(s)
                retry = 1
            except HTTPError as exc:
                if exc.code == 401:
                    self.token = None
                self.message(f"Supabase returned HTTP {exc.code}. Retrying.")
                retry = min(60,retry*2)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                self.message(f"Upload interrupted ({type(exc).__name__}). Retrying.")
                retry = min(60,retry*2)
            stop.wait(retry)


class Preview(BaseHTTPRequestHandler):
    def log_message(self,*_):
        pass

    def reply(self, body, mime="application/json"):
        self.send_response(200)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Frame-Options","DENY")
        self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        return "http://"+self.headers.get("Host","")==HOME

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        name=self.path.split("?")[0].removeprefix("/") or "index.html"
        if name == "api/status":
            return self.reply(json.dumps({"message":self.server.relay.status}).encode())
        if name not in STATIC:
            return self.send_error(404)
        folder = SOFTWARE if name in {"mark.svg","map.js","grid.js","map.css"} else ROOT
        mime={".html":"text/html",".js":"text/javascript",".css":"text/css",".svg":"image/svg+xml",
              ".json":"application/json"}[Path(name).suffix]
        self.reply((folder/name).read_bytes(),mime)

    def do_POST(self):
        if (self.path != "/api/viewer" or not self.allowed() or self.headers.get("Origin") != HOME
                or self.headers.get("X-UWB-Local") != "1"):
            return self.send_error(403)
        self.reply(json.dumps({"code":self.server.relay.keys["viewer"]}).encode())


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--prepare",action="store_true")
    args=parser.parse_args()
    if args.prepare:
        print(prepare())
        return
    if not VAULT.exists():
        raise SystemExit("This PC needs enrollment. See the cloud setup guide.")
    try:
        http=ThreadingHTTPServer(("127.0.0.1",8767),Preview)
    except OSError:
        with LOCAL_HTTP.open(HOME+"/api/status",timeout=2) as r:
            if "message" not in json.load(r):
                raise
        webbrowser.open(HOME)
        return
    http.relay=Relay()
    child=None
    try:
        with LOCAL_HTTP.open(LOCAL+"/api/identity",timeout=2) as res:
            if json.load(res).get("app") != "uwb-map-v1":
                raise SystemExit("Another program is using port 8765.")
    except OSError:
        child=subprocess.Popen([sys.executable,"-B","-u",str(SOFTWARE/"app.py"),"--no-browser"])
    stop=threading.Event()
    threading.Thread(target=http.relay.run,args=(stop,),daemon=True).start()
    print(f"Cloud monitor   {HOME}\nLocal setup     {LOCAL}\nKeep this window open. Press Ctrl+C to stop sharing.",flush=True)
    threading.Thread(target=webbrowser.open,args=(HOME,),daemon=True).start()
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        http.server_close()
        if child and child.poll() is None:
            child.terminate()


if __name__ == "__main__":
    main()
