#!/usr/bin/env python3
"""A stand-in for the Playwright bridge, so the tests need no browser.

Speaks the same protocol as scripts/wp_bridge.mjs:

  fake_bridge.py --serve   print {"ok":true,"port":N} and answer HTTP
  fake_bridge.py           one JSON request on stdin, one reply on stdout

FAKE_PAGE   fixture JSON: the screens, what a click or a type moves to
FAKE_LOG    file to append every request to
FAKE_ERROR  text to fail every request with
"""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = os.environ.get("FAKE_PAGE", "")
LOG = os.environ.get("FAKE_LOG", "")
ERROR = os.environ.get("FAKE_ERROR", "")


def load_page():
    with open(PAGE, encoding="utf-8") as f:
        return json.load(f)


class World:
    def __init__(self):
        self.page = load_page()
        self.screen = self.page.get("start") or next(iter(self.page["screens"]))
        self.values = {}
        self.shots = []

    def screen_doc(self):
        doc = self.page["screens"][self.screen]
        out = []
        for el in doc.get("elements") or []:
            row = dict(el)
            key = row.get("testid") or row.get("id") or ""
            if key in self.values:
                row["value"] = self.values[key]
            out.append(row)
        return out

    def url(self):
        return self.page["url"] + self.page["screens"][self.screen].get("path", "/")

    def match(self, sel):
        if not sel:
            return None
        rows = self.screen_doc()
        if "x" in sel:
            return {"kind": "point", "x": sel["x"], "y": sel["y"]}
        for row in rows:
            if "testid" in sel and row.get("testid") == sel["testid"]:
                return row
            if "id" in sel and row.get("id") == sel["id"]:
                return row
            if "role" in sel and row.get("role") == sel["role"]:
                if not sel.get("name") or row.get("name") == sel["name"]:
                    return row
            if "label" in sel and row.get("name") == sel["label"]:
                return row
            if "placeholder" in sel and row.get("name") == sel["placeholder"]:
                return row
            if "text" in sel and row.get("name") == sel["text"]:
                return row
        return None

    def handle(self, req):
        cmd = req.get("cmd")
        doc = self.page["screens"][self.screen]
        if cmd == "snap":
            return {"ok": True, "url": self.url(),
                    "title": doc.get("title", ""), "elements": self.screen_doc()}
        if cmd == "wait":
            words = req.get("text") or ""
            names = [r.get("name") or "" for r in self.screen_doc()]
            if any(words and words in n for n in names):
                return {"ok": True, "url": self.url(), "title": doc.get("title", ""),
                        "elements": self.screen_doc()}
            return {"ok": False, "error": "locator.waitFor: Timeout 30000ms exceeded."}
        if cmd == "open":
            target = req.get("to") or ""
            if target.startswith(self.page["url"]):
                target = target[len(self.page["url"]):] or "/"
            for name, s in self.page["screens"].items():
                if s.get("path") == target:
                    self.screen = name
                    return {"ok": True, "url": self.url(), "title": s.get("title", ""),
                            "elements": self.screen_doc()}
            return {"ok": False, "error": "net::ERR_FILE_NOT_FOUND at %s" % target}
        if cmd == "click":
            row = self.match(req.get("selector"))
            if not row:
                return {"ok": False, "error": "locator.click: Error: no element matches"}
            key = row.get("testid") or row.get("id") or ""
            nxt = (doc.get("click") or {}).get(key)
            if nxt:
                self.screen = nxt
            return {"ok": True, "url": self.url(),
                    "title": self.page["screens"][self.screen].get("title", ""),
                    "elements": self.screen_doc()}
        if cmd == "type":
            row = self.match(req.get("selector"))
            if not row:
                return {"ok": False, "error": "locator.fill: Error: no element matches"}
            key = row.get("testid") or row.get("id") or ""
            self.values[key] = req.get("text") or ""
            nxt = (doc.get("type") or {}).get(key)
            if nxt:
                self.screen = nxt
            return {"ok": True, "url": self.url(),
                    "title": self.page["screens"][self.screen].get("title", ""),
                    "elements": self.screen_doc()}
        if cmd == "key":
            return {"ok": True, "url": self.url(), "title": doc.get("title", ""),
                    "elements": self.screen_doc()}
        if cmd == "scroll":
            return {"ok": True, "url": self.url(), "title": doc.get("title", ""),
                    "elements": self.screen_doc()}
        if cmd == "shot":
            path = req.get("path") or "shot.png"
            self.shots.append(path)
            return {"ok": True, "path": path, "width": 1280, "height": 800,
                    "full": 1600, "url": self.url()}
        return {"ok": False, "error": "unknown bridge command: %s" % cmd}


WORLD = World()
LOCK = threading.Lock()


def answer(req):
    if LOG:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(req) + "\n")
    if ERROR:
        return {"ok": False, "error": ERROR}
    with LOCK:
        return WORLD.handle(req)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/ping":
            return self._send({"ok": True, "pid": os.getpid()})
        if self.path == "/stop":
            self._send({"ok": True})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return None
        return self._send({"ok": False, "error": "GET /ping or /stop"})

    def do_POST(self):
        length = int(self.headers.get("content-length") or 0)
        raw = self.rfile.read(length).decode("utf-8") if length else "{}"
        try:
            req = json.loads(raw or "{}")
        except ValueError:
            return self._send({"ok": False, "error": "bad JSON"})
        return self._send(answer(req))


def serve():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    sys.stdout.write(json.dumps({"ok": True, "port": server.server_address[1],
                                 "pid": os.getpid()}) + "\n")
    sys.stdout.flush()
    server.serve_forever()


if __name__ == "__main__":
    if "--serve" in sys.argv[1:]:
        serve()
    else:
        body = sys.stdin.read()
        try:
            req = json.loads(body or "{}")
        except ValueError:
            req = {}
        sys.stdout.write(json.dumps(answer(req)) + "\n")
