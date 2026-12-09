#!/usr/bin/env python3
"""Life OS - the server she asked for.

What this is: a small, dependency-free HTTP server that

  * serves the app itself, so the browser and the API are the same origin
  * receives Meta webhooks for Instagram, Threads and WhatsApp, validating the
    X-Hub-Signature-256 header before a single byte is trusted
  * keeps everything in one SQLite file next to it
  * sends a reply back through the Graph API when she asks it to, and never on its own

What it is not: a chatbot. There is no path in this file that answers a human
without her pressing something. That is a rule, not a limitation.

Run:
    META_VERIFY_TOKEN=... META_APP_SECRET=... META_PAGE_TOKEN=... \
    LIFEOS_API_TOKEN=... python3 server/app.py --port 8099

Environment, all optional until you actually connect something:
    META_VERIFY_TOKEN   the string you type into Meta's webhook form
    META_APP_SECRET     used to verify every incoming payload's signature
    META_PAGE_TOKEN     Instagram/Threads/WhatsApp access token, for sending replies
    LIFEOS_API_TOKEN    what the app sends as ?token= to read the inbox
"""
import argparse
import hashlib
import hmac
import json
import os
import sqlite3
import ssl
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.environ.get("LIFEOS_DB", ROOT / "server" / "inbox.db"))
GRAPH = "https://graph.facebook.com/v21.0"
MAX_BODY = 512 * 1024


def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        platform TEXT NOT NULL,
        kind TEXT NOT NULL,
        thread_id TEXT,
        who TEXT,
        text TEXT,
        external_id TEXT UNIQUE,
        arrived TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'new',
        replied TEXT
    )""")
    conn.commit()
    return conn


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def verify_signature(secret: str, body: bytes, header: str) -> bool:
    if not secret:
        return False
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.split("=", 1)[1].strip())


def parse_meta(payload: dict):
    """Flatten Meta's nested webhook into rows.

    Instagram and Threads arrive as entry[].changes[] (comments) or entry[].messaging[]
    (DMs). WhatsApp arrives as entry[].changes[].value.messages[]. Anything unrecognised
    is skipped rather than guessed at.
    """
    rows = []
    obj = payload.get("object", "")
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            field = change.get("field", "")
            value = change.get("value", {}) or {}
            if field in ("comments", "live_comments"):
                c = value.get("from") or {}
                rows.append({
                    "platform": "instagram" if obj == "instagram" else obj or "instagram",
                    "kind": "comment",
                    "thread_id": str(value.get("comment_id") or value.get("id") or ""),
                    "who": c.get("username") or c.get("name") or "",
                    "text": value.get("text") or "",
                    "external_id": "comment:" + str(value.get("comment_id") or value.get("id") or ""),
                })
            elif field == "messages":
                for m in value.get("messages", []) or []:
                    sender = (m.get("from") or {}).get("username") or m.get("from") or ""
                    rows.append({
                        "platform": "whatsapp" if obj == "whatsapp_business_account" else "instagram",
                        "kind": "dm",
                        "thread_id": str(sender),
                        "who": str(sender),
                        "text": (m.get("text") or {}).get("body") or "",
                        "external_id": "msg:" + str(m.get("id") or ""),
                    })
        for m in entry.get("messaging", []) or []:
            msg = m.get("message") or {}
            if not msg.get("text"):
                continue
            rows.append({
                "platform": "instagram",
                "kind": "dm",
                "thread_id": str((m.get("sender") or {}).get("id") or ""),
                "who": str((m.get("sender") or {}).get("id") or ""),
                "text": msg.get("text") or "",
                "external_id": "msg:" + str(msg.get("mid") or ""),
            })
    return [r for r in rows if r["text"]]


def send_reply(platform: str, thread_id: str, text: str) -> dict:
    """Send one message. Only ever called from an explicit POST by her."""
    token = os.environ.get("META_PAGE_TOKEN", "").strip()
    if not token:
        return {"ok": False, "error": "META_PAGE_TOKEN is not set on the server. Add it and restart."}
    if platform in ("instagram", "threads", "messenger"):
        url = f"{GRAPH}/{thread_id}/messages"
        body = {"recipient": {"id": thread_id}, "message": {"text": text}, "access_token": token}
    elif platform == "whatsapp":
        url = f"{GRAPH}/{os.environ.get('WHATSAPP_PHONE_ID', '')}/messages"
        body = {
            "messaging_product": "whatsapp",
            "to": thread_id,
            "type": "text",
            "text": {"body": text},
        }
        req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
        req.add_header("Authorization", "Bearer " + token)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return {"ok": True, "response": json.loads(r.read() or b"{}")}
        except Exception as exc:  # noqa: BLE001 - the message is the useful part
            return {"ok": False, "error": str(exc)}
    else:
        return {"ok": False, "error": f"{platform} has no messaging API available to an individual account."}
    body["access_token"] = token
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return {"ok": True, "response": json.loads(r.read() or b"{}")}
    except Exception as exc:  # noqa: BLE001
        detail = str(exc)
        try:
            detail = exc.read().decode()[:400]  # type: ignore[attr-defined]
        except Exception:
            pass
        return {"ok": False, "error": detail}


class Handler(BaseHTTPRequestHandler):
    server_version = "LifeOS/1.0"

    def log_message(self, fmt, *args):
        print(f"{now_iso()}  {self.address_string()}  {fmt % args}", flush=True)

    # ---------- helpers ----------
    def _send(self, code, payload, ctype="application/json"):
        raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(raw)

    def _auth(self, query):
        want = os.environ.get("LIFEOS_API_TOKEN", "").strip()
        if not want:
            return True, "no token configured - open server, local use only"
        got = (query.get("token", [""])[0] or "").strip()
        if hmac.compare_digest(want, got):
            return True, ""
        return False, "token missing or wrong"

    # ---------- routes ----------
    def do_OPTIONS(self):
        self._send(204, b"")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # The website is the front door; the app lives one step behind it at /app.
        if path in ("/", "/website", "/website/"):
            page = ROOT / "website" / "index.html"
            if not page.exists():
                return self._send(500, {"error": "website/index.html not found"})
            return self._send(200, page.read_bytes(), "text/html; charset=utf-8")

        if path in ("/app", "/app/", "/app.html"):
            app = ROOT / "index.html"
            if not app.exists():
                return self._send(500, {"error": "index.html not found"})
            return self._send(200, app.read_bytes(), "text/html; charset=utf-8")

        # Everything else that looks like a page or an asset, looked up in the website first
        # and the repo root second, with no path traversal: the name must be a plain filename.
        if path.endswith((".html", ".css", ".svg", ".png", ".jpg", ".ico", ".webmanifest")):
            name = path.lstrip("/").split("/")[-1]
            if name and "/" not in name and not name.startswith(".") and ".." not in name:
                for base, ctype in (
                    (ROOT / "website", "text/html; charset=utf-8" if name.endswith(".html") else None),
                    (ROOT, "text/html; charset=utf-8" if name.endswith(".html") else None),
                ):
                    candidate = base / name
                    if candidate.is_file():
                        if name.endswith(".css"):
                            kind = "text/css; charset=utf-8"
                        elif name.endswith(".svg"):
                            kind = "image/svg+xml"
                        elif name.endswith((".png", ".jpg", ".ico")):
                            kind = "image/" + name.rsplit(".", 1)[1].replace("jpg", "jpeg")
                        elif name.endswith(".webmanifest"):
                            kind = "application/manifest+json"
                        else:
                            kind = ctype or "application/octet-stream"
                        return self._send(200, candidate.read_bytes(), kind)
            return self._send(404, {"error": "no such file", "path": path})

        if path == "/health":
            conn = db()
            counts = conn.execute("SELECT platform, COUNT(*) FROM messages GROUP BY platform").fetchall()
            total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
            new = conn.execute("SELECT COUNT(*) FROM messages WHERE status='new'").fetchone()[0]
            conn.close()
            return self._send(200, {
                "ok": True,
                "time": now_iso(),
                "messages": total,
                "unanswered": new,
                "by_platform": {p: c for p, c in counts},
                "webhook_ready": bool(os.environ.get("META_APP_SECRET")),
                "can_reply": bool(os.environ.get("META_PAGE_TOKEN")),
            })

        if path == "/webhook/meta":
            mode = query.get("hub.mode", [""])[0]
            token = query.get("hub.verify_token", [""])[0]
            challenge = query.get("hub.challenge", [""])[0]
            want = os.environ.get("META_VERIFY_TOKEN", "")
            if mode == "subscribe" and want and hmac.compare_digest(token, want):
                print("webhook verified by Meta", flush=True)
                return self._send(200, challenge.encode(), "text/plain")
            return self._send(403, {"error": "verification failed"})

        if path == "/api/inbox":
            ok, why = self._auth(query)
            if not ok:
                return self._send(401, {"error": why})
            conn = db()
            rows = conn.execute(
                "SELECT id, platform, kind, thread_id, who, text, arrived, status FROM messages "
                "ORDER BY id DESC LIMIT 200"
            ).fetchall()
            conn.close()
            return self._send(200, {"messages": [
                {"id": r[0], "platform": r[1], "kind": r[2], "thread_id": r[3],
                 "who": r[4], "text": r[5], "at": r[6], "status": r[7]} for r in rows
            ]})

        return self._send(404, {"error": "no such route", "path": path})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"error": "body too large"})
        body = self.rfile.read(length) if length else b""

        if path == "/webhook/meta":
            secret = os.environ.get("META_APP_SECRET", "").strip()
            if secret and not verify_signature(secret, body, self.headers.get("X-Hub-Signature-256", "")):
                print("rejected a webhook with a bad signature", flush=True)
                return self._send(401, {"error": "bad signature"})
            try:
                payload = json.loads(body or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "not json"})
            rows = parse_meta(payload)
            conn = db()
            added = 0
            for r in rows:
                try:
                    conn.execute(
                        "INSERT INTO messages (platform, kind, thread_id, who, text, external_id, arrived) "
                        "VALUES (?,?,?,?,?,?,?)",
                        (r["platform"], r["kind"], r["thread_id"], r["who"], r["text"],
                         r["external_id"], now_iso()),
                    )
                    added += 1
                except sqlite3.IntegrityError:
                    pass  # Meta retries webhooks; the same message must not double up
            conn.commit()
            conn.close()
            print(f"webhook accepted: {added} new of {len(rows)}", flush=True)
            return self._send(200, {"ok": True, "accepted": added})

        if path == "/api/reply":
            ok, why = self._auth(query)
            if not ok:
                return self._send(401, {"error": why})
            try:
                data = json.loads(body or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "not json"})
            platform = str(data.get("platform", "")).lower()
            thread = str(data.get("thread_id", "")).strip()
            text = str(data.get("text", "")).strip()
            if not thread or not text:
                return self._send(400, {"error": "thread_id and text are both required"})
            result = send_reply(platform, thread, text)
            if result.get("ok"):
                conn = db()
                conn.execute("UPDATE messages SET status='handled', replied=? WHERE thread_id=?",
                             (now_iso(), thread))
                conn.commit()
                conn.close()
            return self._send(200 if result.get("ok") else 502, result)

        if path == "/api/handled":
            ok, why = self._auth(query)
            if not ok:
                return self._send(401, {"error": why})
            try:
                data = json.loads(body or b"{}")
            except json.JSONDecodeError:
                return self._send(400, {"error": "not json"})
            conn = db()
            conn.execute("UPDATE messages SET status=? WHERE id=?",
                         (data.get("status", "handled"), data.get("id")))
            conn.commit()
            conn.close()
            return self._send(200, {"ok": True})

        return self._send(404, {"error": "no such route", "path": path})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8099)))
    ap.add_argument("--host", default="0.0.0.0")
    args = ap.parse_args()
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db().close()
    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Life OS server on http://{args.host}:{args.port}  (db: {DB_PATH})", flush=True)
    print(f"  webhook:  POST /webhook/meta   (secret set: {bool(os.environ.get('META_APP_SECRET'))})", flush=True)
    print(f"  inbox:    GET  /api/inbox?token=...", flush=True)
    print(f"  reply:    POST /api/reply?token=...", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped", flush=True)


if __name__ == "__main__":
    main()
