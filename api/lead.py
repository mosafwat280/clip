"""POST /api/lead — optional email capture from the landing page.

Appends one JSON line per new address to the private repo clip-leads.
No third-party form service: the data stays in the owner's GitHub account.
"""
import base64
import json
import os
import re
import time
import urllib.request
from http.server import BaseHTTPRequestHandler

TOKEN = (os.environ.get("GH_LEADS_TOKEN") or "").strip()
REPO = (os.environ.get("GH_LEADS_REPO") or "mosafwat280/clip-leads").strip()
PATH = "leads.jsonl"
API = "https://api.github.com/repos/" + REPO + "/contents/" + PATH
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,}$")


def _gh(url, method="GET", body=None):
    req = urllib.request.Request(url, method=method, data=body, headers={
        "Authorization": "token " + TOKEN,
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "clip-landing",
    })
    with urllib.request.urlopen(req, timeout=12) as r:
        return json.loads(r.read().decode() or "{}")


class handler(BaseHTTPRequestHandler):
    def _out(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._out(204, {})

    def do_GET(self):
        self._out(200, {"ok": True, "endpoint": "lead"})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n).decode("utf-8", "replace") if n else "{}"
            data = json.loads(raw or "{}")
        except Exception:
            return self._out(400, {"ok": False, "error": "bad json"})
        if not isinstance(data, dict):
            return self._out(400, {"ok": False, "error": "bad body"})

        email = str(data.get("email") or "").strip().lower()
        src = str(data.get("src") or "landing")[:40]
        if not EMAIL_RE.match(email):
            return self._out(400, {"ok": False, "error": "bad email"})
        if not TOKEN:
            return self._out(503, {"ok": False, "error": "store unavailable"})

        try:
            sha = ""
            old = ""
            try:
                cur = _gh(API)
                sha = cur.get("sha", "")
                old = base64.b64decode(cur.get("content") or "").decode("utf-8", "replace")
            except Exception:
                old = ""
            if email in old:
                return self._out(200, {"ok": True, "dup": True})
            line = json.dumps({"email": email, "src": src, "ts": int(time.time())})
            new = (old + line + "\n")
            body = json.dumps({
                "message": "lead: " + email,
                "content": base64.b64encode(new.encode()).decode(),
                "branch": "main",
                **({"sha": sha} if sha else {}),
            }).encode()
            _gh(API, "PUT", body)
        except Exception:
            return self._out(503, {"ok": False, "error": "store unavailable"})
        return self._out(200, {"ok": True})
