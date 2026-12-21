#!/usr/bin/env python3
"""Local sync service for the TaskHub app.

Listens on 127.0.0.1 only. The app talks to it with a secret token (created by
install.sh). The service exits on its own shortly after the app is closed.
"""
import json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import taskhub_store as store

PORT = int(os.environ.get("TASKHUB_PORT", "47831"))
TOKEN_FILE = Path.home() / ".config" / "taskhub" / "token"
IDLE_SECONDS = 45
last_request = time.monotonic()
served = False


def token():
    try:
        return TOKEN_FILE.read_text().strip()
    except OSError:
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body=None):
        data = json.dumps(body if body is not None else {}).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "X-TaskHub-Token, Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self._send(204)

    def do_GET(self):
        if self.path == "/api/ping":
            return self._send(200, {"ok": True, "app": "taskhub"})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        global last_request, served
        if self.path != "/api/sync":
            return self._send(404, {"error": "not found"})
        expected = token()
        if not expected or self.headers.get("X-TaskHub-Token") != expected:
            return self._send(401, {"error": "bad token"})
        try:
            size = min(int(self.headers.get("Content-Length", 0)), 5_000_000)
            body = json.loads(self.rfile.read(size) or b"{}")
            exists, rev, tasks = store.apply_sync(body.get("upserts") or [], body.get("deletes") or [])
        except (ValueError, TypeError) as err:
            return self._send(400, {"error": str(err)})
        last_request, served = time.monotonic(), True
        self._send(200, {"exists": exists, "rev": rev, "tasks": tasks})


def watchdog():
    started = time.monotonic()
    while True:
        time.sleep(5)
        idle = time.monotonic() - last_request
        if (served and idle > IDLE_SECONDS) or (not served and time.monotonic() - started > 120):
            os._exit(0)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=watchdog, daemon=True).start()
    server.serve_forever()
