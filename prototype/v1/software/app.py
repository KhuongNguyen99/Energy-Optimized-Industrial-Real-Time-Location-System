"""UWB Tracker. Loopback only, with a single BLE session shared by browser tabs."""
import argparse
import asyncio
import json
import threading
import time
import webbrowser
from concurrent.futures import TimeoutError as RequestTimeout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

from tracking import Tracker, config_form

ROOT = Path(__file__).resolve().parent
FILES = {"/": ("index.html", "text/html"), "/map.css": ("map.css", "text/css"),
         "/map.js": ("map.js", "text/javascript"), "/grid.js": ("grid.js", "text/javascript"),
         "/mark.svg": ("mark.svg", "image/svg+xml")}
HOST = "127.0.0.1"


class LocalMap(ThreadingHTTPServer):
    def __init__(self, port, tracker):
        super().__init__((HOST, port), Request)
        self.url = f"http://{HOST}:{self.server_port}"
        self.loop = asyncio.get_running_loop()
        self.tracker = tracker
        self.last_seen = time.monotonic()
        self.seen = False

    async def action(self, route, data):
        if route == "/api/config":
            return config_form(self.tracker.path)
        if route == "/api/mode":
            await self.tracker.switch(data.get("mode"))
        if route == "/api/setup":
            await self.tracker.configure(data)
        if route == "/api/state":
            self.last_seen = time.monotonic()
            self.seen = True
        return self.tracker.session.snapshot()


class Request(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, body, mime="application/json", status=200):
        if mime == "application/json":
            body = json.dumps(body, allow_nan=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def dispatch(self, write):
        if "http://" + self.headers.get("Host", "") != self.server.url:
            return self.respond({"error": "Local requests only"}, status=403)
        route = self.path.split("?")[0]
        if not write and route in FILES:
            path, mime = FILES[route]
            return self.respond((ROOT / path).read_bytes(), mime)
        if not write and route == "/api/identity":
            return self.respond({"app": "uwb-map-v1"})
        routes = ("/api/setup", "/api/mode") if write else ("/api/state", "/api/config")
        if route not in routes:
            return self.respond({"error": "Unknown request"}, status=404)
        try:
            data = {}
            if write:
                if (self.headers.get("Origin") != self.server.url or
                        self.headers.get_content_type() != "application/json"):
                    return self.respond({"error": "Open the local tracker page."}, status=403)
                size = int(self.headers.get("Content-Length", 0))
                if not 0 < size <= 8192:
                    raise ValueError("Invalid request size")
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError("Expected a JSON object")
            job = asyncio.run_coroutine_threadsafe(self.server.action(route, data), self.server.loop)
            self.respond(job.result(timeout=35))
        except RequestTimeout:
            self.respond({"error": "Receiver busy. Check the connection and retry."}, status=503)
        except (ValueError, OSError, OverflowError) as exc:
            self.respond({"error": str(exc)}, status=400)

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)


async def main(args):
    tracker = Tracker(args.config) if args.config else Tracker()
    try:
        http = LocalMap(args.port, tracker)
    except OSError:
        url = f"http://{HOST}:{args.port}"
        with build_opener(ProxyHandler({})).open(url + "/api/identity", timeout=2) as res:
            if json.load(res) != {"app": "uwb-map-v1"}:
                raise RuntimeError("Port in use. Select another port with --port.")
        print(f"Tracker already running at {url}")
        if not args.no_browser:
            webbrowser.open(url)
        return
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        print(f"UWB Tracker   {http.url}\nKeep this window open. Press Ctrl+C to quit.", flush=True)
        await tracker.switch(args.mode)
        if not args.no_browser:
            await asyncio.to_thread(webbrowser.open, http.url)
        while True:
            await asyncio.sleep(1)
            if not args.no_browser and time.monotonic() - http.last_seen > (90 if http.seen else 180):
                break
    finally:
        await tracker.switch("stop")
        await asyncio.to_thread(http.shutdown)
        http.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--mode", choices=("live", "demo", "stop"), default="live")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--config", type=Path, help="Alternate geometry YAML for testing")
    try:
        asyncio.run(main(parser.parse_args()))
    except KeyboardInterrupt:
        pass
