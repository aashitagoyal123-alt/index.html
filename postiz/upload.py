#!/usr/bin/env python3
"""Upload one media file to Postiz and get back the id/path a post needs.

    python3 postiz/upload.py out/slide_1.png
    python3 postiz/upload.py --url https://example.com/reel.mp4
    python3 postiz/upload.py --url ... --dry-run

Postiz keeps media, not links: a post references {id, path} that this returns, which is why a
post with an "" in the image array is silently rejected instead of being fetched by Postiz.

Standard library only — the multipart body is assembled by hand because urllib has no helper
for it and pulling in requests for one POST is not worth a dependency she has to install.

Environment: POSTIZ_URL (default https://api.postiz.com), POSTIZ_API_KEY (bare, no "Bearer").
"""
import argparse
import json
import mimetypes
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

DEFAULT_URL = "https://api.postiz.com"
MAX_BYTES = 50 * 1024 * 1024  # Postiz answers 413 above this


def base_url() -> str:
    return (os.environ.get("POSTIZ_URL") or DEFAULT_URL).strip().rstrip("/")


def api_key() -> str:
    key = (os.environ.get("POSTIZ_API_KEY") or "").strip()
    if not key:
        sys.exit("POSTIZ_API_KEY is not set. Postiz → Settings → Developers → API key.")
    return key


def multipart(field: str, filename: str, blob: bytes, ctype: str) -> tuple[bytes, str]:
    """Build a one-file multipart/form-data body and its Content-Type header."""
    boundary = "----LifeOS" + uuid.uuid4().hex
    parts = [
        f"--{boundary}\r\n".encode(),
        f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'.encode(),
        f"Content-Type: {ctype}\r\n\r\n".encode(),
        blob,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def upload_bytes(blob: bytes, filename: str, ctype: str | None = None) -> dict:
    if not blob:
        sys.exit(f"{filename} is empty — nothing to upload.")
    if len(blob) > MAX_BYTES:
        sys.exit(f"{filename} is {len(blob)/1048576:.1f} MB; Postiz refuses anything over 50 MB.")
    ctype = ctype or mimetypes.guess_type(filename)[0] or "application/octet-stream"
    body, content_type = multipart("file", filename, blob, ctype)
    url = f"{base_url()}/public/v1/upload"
    req = urllib.request.Request(url, data=body, method="POST")
    req.add_header("Authorization", api_key())  # bare key; "Bearer" is rejected
    req.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(req, timeout=120) as res:
            payload = json.loads(res.read().decode() or "{}")
    except urllib.error.HTTPError as err:
        detail = err.read().decode()[:400]
        sys.exit(f"Upload failed, HTTP {err.code}: {detail}")
    except urllib.error.URLError as err:
        sys.exit(f"Could not reach {url}: {err.reason}")
    if not isinstance(payload, dict) or "id" not in payload or "path" not in payload:
        sys.exit(f"Unexpected upload answer: {str(payload)[:300]}")
    return {"id": payload["id"], "path": payload["path"], "name": filename, "bytes": len(blob)}


def download(url: str) -> tuple[bytes, str]:
    """The episode's first step: fetch the file before uploading it."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "LifeOS/1.0"}), timeout=120) as res:
            blob = res.read(MAX_BYTES + 1)
            if len(blob) > MAX_BYTES:
                sys.exit("That file is larger than 50 MB.")
            name = os.path.basename(urllib.parse.urlparse(url).path) or "download.bin"
            return blob, name
    except urllib.error.URLError as err:
        sys.exit(f"Could not download {url}: {err}")


def upload_one(source: str, dry_run: bool = False) -> dict:
    if source.startswith(("http://", "https://")):
        if dry_run:
            return {"id": "<uploaded-id>", "path": "<uploaded-path>", "name": source.rsplit("/", 1)[-1], "bytes": 0}
        blob, name = download(source)
        return upload_bytes(blob, name)
    path = Path(source)
    if not path.is_file():
        sys.exit(f"No such file: {source}")
    if dry_run:
        return {"id": "<uploaded-id>", "path": "<uploaded-path>", "name": path.name, "bytes": path.stat().st_size}
    return upload_bytes(path.read_bytes(), path.name)


def main() -> None:
    ap = argparse.ArgumentParser(description="Upload a file to Postiz and print the media id/path.")
    ap.add_argument("file", nargs="?", help="a local file")
    ap.add_argument("--url", help="download this first, then upload")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    source = args.url or args.file
    if not source:
        sys.exit("Give me a file or --url.")
    result = upload_one(source, args.dry_run)
    print(json.dumps(result, indent=2))
    if not args.dry_run:
        print(f"\nReady to attach: {result['id']}  ({result['path']})", flush=True)


if __name__ == "__main__":
    main()
