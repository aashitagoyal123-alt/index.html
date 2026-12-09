#!/usr/bin/env python3
"""Prove the whole episode-12 flow without her Postiz account.

    python3 postiz/selftest.py

Starts a stand-in Postiz on a random local port that answers /integrations, accepts a
multipart /upload and records /posts, then runs publish.py against it exactly as the workflow
would. Asserts what actually arrived: a real multipart body with a `file` field, a bare API key,
and a post whose media id and path came from the upload rather than from a URL.

Exit code 0 means the flow works. Anything else means it does not, and the reason is printed.
"""
import json
import os
import socket
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEEN = {"uploads": [], "posts": []}


class FakePostiz(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _json(self, code, payload):
        raw = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path.endswith("/integrations"):
            return self._json(200, [
                {"id": "ig-1", "name": "PsychTales IG", "identifier": "instagram"},
                {"id": "yt-1", "name": "PsychTales YT", "identifier": "youtube"},
                {"id": "li-1", "name": "LinkedIn", "identifier": "linkedin"},
            ])
        return self._json(404, {})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        ctype = self.headers.get("Content-Type", "")
        if self.path.endswith("/upload"):
            SEEN["uploads"].append({
                "auth": self.headers.get("Authorization", ""),
                "multipart": ctype.startswith("multipart/form-data"),
                "has_file": b'name="file"; filename="' in body,
                "payload_bytes": len(body),
            })
            return self._json(200, {"id": "media-xyz", "path": "https://cdn.example/media-xyz.mp4"})
        if self.path.endswith("/posts"):
            SEEN["posts"].append(json.loads(body))
            return self._json(201, {"ok": True})
        return self._json(404, {})


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def main() -> int:
    port = free_port()
    server = ThreadingHTTPServer(("127.0.0.1", port), FakePostiz)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    print(f"stand-in Postiz on 127.0.0.1:{port}")

    reel = ROOT / "postiz" / "selftest-reel.mp4"
    reel.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"pretend this is a reel" * 40)

    env = dict(os.environ)
    env.update({"POSTIZ_URL": f"http://127.0.0.1:{port}", "POSTIZ_API_KEY": "selftest-key"})
    result = subprocess.run(
        [sys.executable, str(ROOT / "postiz" / "publish.py"),
         "--day", "4", "--media", str(reel), "--type", "schedule"],
        capture_output=True, text=True, env=env, cwd=str(ROOT), timeout=120,
    )
    print(result.stdout.strip()[-500:] or result.stderr.strip()[-500:])

    checks = []

    def check(label, ok):
        checks.append((label, bool(ok)))

    up = SEEN["uploads"][0] if SEEN["uploads"] else {}
    check("publish.py exited 0", result.returncode == 0)
    check("one upload happened", len(SEEN["uploads"]) == 1)
    check("upload is multipart/form-data", up.get("multipart"))
    check("upload carries a file field", up.get("has_file"))
    check("key sent bare, no Bearer", up.get("auth") == "selftest-key")

    post = SEEN["posts"][0] if SEEN["posts"] else {}
    entries = post.get("posts", [])
    check("one post request", len(SEEN["posts"]) == 1)
    check("scheduled, not drafted", post.get("type") == "schedule")
    check("instagram and youtube both included", len(entries) == 3)
    media = entries[0]["value"][0]["image"][0] if entries else {}
    check("media id came from the upload", media.get("id") == "media-xyz")
    check("media path came from the upload", media.get("path", "").endswith("media-xyz.mp4"))
    check("credential line is in the caption", "Trainee Counselling Psychologist" in
          (entries[0]["value"][0]["content"] if entries else ""))
    check("disclosure sits before nothing that would cut it", len(entries[0]["value"][0]["content"]) < 2200
          if entries else False)

    reel.unlink(missing_ok=True)
    server.shutdown()

    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(("  ok   " if ok else "  FAIL ") + label)
    print(f"\n{len(checks) - len(failed)}/{len(checks)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
