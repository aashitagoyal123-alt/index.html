#!/usr/bin/env python3
"""Schedule one day of the 30-day bank through Postiz.

    POSTIZ_URL=https://api.postiz.com POSTIZ_API_KEY=… \\
      python3 postiz/publish.py --day 1 --type draft
    python3 postiz/publish.py --day 1 --dry-run        # print the payload, send nothing

Two things this deliberately will not do:

1. Invent a caption. It uses her words from content/bank.json, adds the hashtags her own
   rules allow (3-5, always #psychtales, inside the caption) and the credential line from
   telos_voice.json if it is missing.
2. Pretend Instagram can take text. Instagram, YouTube, TikTok and Pinterest need media;
   without a rendered image this skips them and says why, rather than letting the post
   fail on Postiz's side and look like a bug in her app.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BANK = ROOT / "content" / "bank.json"
VOICE = ROOT / "telos_voice.json"

MEDIA_PLATFORMS = ("instagram", "youtube", "tiktok", "pinterest", "dribbble")

# postiz/upload.py sits next to this file; running `python3 postiz/publish.py` puts that
# directory on sys.path, but importing this module from elsewhere does not, so be explicit.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from upload import upload_one  # noqa: E402

# Postiz Cloud. A self-hosted instance is https://your-host/api — the only value that
# ever needs setting, which is why the workflow keeps it optional and asks for the key.
DEFAULT_URL = "https://api.postiz.com"


def load(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        sys.exit(f"Cannot read {path.relative_to(ROOT)}: {err}")


def disclosure() -> str:
    creds = (load(VOICE).get("credentials") or {})
    return str(creds.get("disclosure") or "").strip()


def hashtags(day: dict, limit: int = 4) -> list[str]:
    """Her rule: three to five, #psychtales always one, and generics are not welcome."""
    tags = ["#psychtales"]
    for raw in str(day.get("seo") or "").split(","):
        word = "".join(ch for ch in raw.strip() if ch.isalnum() or ch in " -_")
        tag = "#" + word.replace(" ", "").replace("-", "").replace("_", "").lower()
        if len(tag) > 4 and tag not in tags and len(tags) < limit:
            tags.append(tag)
    return tags


def caption_for(day: dict) -> str:
    body = str(day.get("caption") or "").strip() or str(day.get("topic") or "").strip()
    # The PDF wraps lines mid-sentence; a caption with ragged newlines reads like a fax.
    body = " ".join(line.strip() for line in body.splitlines() if line.strip())
    tags = " ".join(hashtags(day))
    line = disclosure()
    parts = [body, tags]
    if line and line.lower() not in body.lower():
        parts.append("— " + line)
    return "\n\n".join(p for p in parts if p)


def pick_day(bank: dict, wanted: int | None, wanted_date: str | None) -> dict:
    days = bank.get("days") or []
    if not days:
        sys.exit("content/bank.json has no days.")
    if wanted is not None:
        for d in days:
            if int(d.get("day", -1)) == int(wanted):
                return d
        sys.exit(f"No day {wanted} in the bank (it has {len(days)}).")
    try:
        start = date.fromisoformat(str(bank.get("start")))
        when = date.fromisoformat(str(wanted_date))
    except ValueError:
        sys.exit("--date needs YYYY-MM-DD, and the bank needs a start date.")
    offset = (when - start).days + 1
    return pick_day(bank, offset, None)


def schedule_iso(bank: dict, day: dict, wanted_date: str | None, slot: str) -> str:
    """The bank stores 12-hour times like "12:45 pm"; Postiz wants ISO 8601 UTC."""
    raw = (bank.get("slots") or {}).get(slot, "12:45 pm")
    try:
        start = date.fromisoformat(str(bank.get("start")))
        day_date = start.fromordinal(start.toordinal() + int(day["day"]) - 1)
    except (ValueError, KeyError):
        day_date = date.fromisoformat(str(wanted_date))
    hour, minute = 12, 45
    try:
        clock, meridiem = raw.strip().split(" ")
        hour, minute = [int(x) for x in clock.split(":")]
        if meridiem.lower() == "pm" and hour != 12:
            hour += 12
        if meridiem.lower() == "am" and hour == 12:
            hour = 0
    except (ValueError, IndexError):
        pass
    # IST is UTC+5:30, and her audience is in India.
    from datetime import timedelta
    local = datetime(day_date.year, day_date.month, day_date.day, hour, minute)
    return (local - timedelta(hours=5, minutes=30)).replace(tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def api(method: str, path: str, payload: dict | None = None) -> tuple[int, object]:
    base = (os.environ.get("POSTIZ_URL") or DEFAULT_URL).strip().rstrip("/")
    key = (os.environ.get("POSTIZ_API_KEY") or "").strip()
    if not key:
        sys.exit("POSTIZ_API_KEY is not set. Postiz → Settings → Developers → API key.")
    url = f"{base}/public/v1{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    # Postiz wants the key bare. A Bearer prefix is rejected as an unknown key.
    req.add_header("Authorization", key)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=45) as res:
            body = res.read().decode() or "{}"
            try:
                return res.status, json.loads(body)
            except json.JSONDecodeError:
                return res.status, body
    except urllib.error.HTTPError as err:
        detail = err.read().decode()[:400]
        sys.exit(f"Postiz answered HTTP {err.code}: {detail}")
    except urllib.error.URLError as err:
        sys.exit(f"Could not reach {url}: {err.reason}")


def channels() -> list[dict]:
    status, body = api("GET", "/integrations")
    if status != 200 or not isinstance(body, list):
        sys.exit(f"Unexpected answer from /integrations (HTTP {status}): {str(body)[:300]}")
    return body


def platform_of(channel: dict) -> str:
    for key in ("identifier", "providerIdentifier", "platform", "provider", "type"):
        value = channel.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def settings_for(platform: str) -> dict:
    if platform.startswith("instagram"):
        return {"__type": platform, "post_type": "post", "is_trial_reel": False, "collaborators": []}
    if platform == "youtube":
        return {"__type": "youtube", "title": "", "type": "public", "selfDeclaredMadeForKids": "no"}
    return {"__type": platform}


def build_payload(day: dict, bank: dict, when: str, kind: str, picked: list[dict],
                  images: list[str], media: list[dict] | None = None) -> dict:
    """Postiz references uploaded media by id and path, never by URL.

    `media` is what /upload returned. `images` stays for the URL-shaped case, which Postiz
    accepts for some platforms but silently drops for others — the reason a post can look
    scheduled and go out with no picture.
    """
    text = caption_for(day)
    attachments = [{"id": m["id"], "path": m["path"]} for m in (media or [])]
    if not attachments:
        attachments = [{"id": f"img{i}", "path": url} for i, url in enumerate(images)]
    posts = []
    for ch in picked:
        platform = platform_of(ch)
        settings = settings_for(platform)
        title = str(day.get("tale", {}).get("title") or day.get("topic"))
        if platform == "youtube":
            settings["title"] = title[:95]
        elif platform in ("tiktok", "instagram"):
            settings.setdefault("title", title[:95])
        posts.append({
            "integration": {"id": ch.get("id")},
            "value": [{"content": text, "image": attachments}],
            "settings": settings,
        })
    return {"type": kind, "date": when, "shortLink": False, "tags": [], "posts": posts}


def main() -> None:
    parser = argparse.ArgumentParser(description="Schedule one day of the bank through Postiz.")
    parser.add_argument("--day", type=int, default=None)
    parser.add_argument("--date", default=None, help="YYYY-MM-DD, alternative to --day")
    parser.add_argument("--type", default="draft", choices=["draft", "schedule", "now"])
    parser.add_argument("--images", default="", help="comma-separated public URLs of the rendered slides")
    parser.add_argument("--media", default="",
                        help="comma-separated local files to upload first, then attach (the episode-12 flow)")
    parser.add_argument("--channels", default="", help="comma-separated platform names to use; default all safe ones")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    bank = load(BANK)
    day = pick_day(bank, args.day, args.date)
    when = schedule_iso(bank, day, args.date, "carousel")
    images = [u.strip() for u in args.images.split(",") if u.strip()]
    media_sources = [m.strip() for m in args.media.split(",") if m.strip()]

    print(f"Day {day['day']}: {day['topic']}")
    print(f"When: {when}  ·  type: {args.type}")

    media: list[dict] = []
    for source in media_sources:
        try:
            uploaded = upload_one(source, dry_run=args.dry_run)
        except SystemExit:
            raise
        except Exception as err:  # noqa: BLE001
            sys.exit(f"Upload failed for {source}: {err}")
        media.append(uploaded)
        size = (f"{uploaded['bytes']} bytes" if uploaded.get("bytes", 0) < 1024
                else f"{uploaded['bytes']/1024:.0f} KB") if uploaded.get("bytes") else "not sent"
        print(f"media: {uploaded['name']} → id {uploaded['id']} ({size})")

    if args.dry_run:
        picked = [{"id": "dry-integration", "identifier": "threads"}]
        payload = build_payload(day, bank, when, args.type, picked, images, media)
        print("\n--- payload (nothing sent) ---")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return

    wanted = [c.strip().lower() for c in args.channels.split(",") if c.strip()]
    usable, skipped = [], []
    for ch in channels():
        platform = platform_of(ch)
        name = str(ch.get("name") or platform or ch.get("id"))
        if wanted and platform.lower() not in wanted and name.lower() not in wanted:
            continue
        if any(platform.lower().startswith(m) for m in MEDIA_PLATFORMS) and not images and not media:
            skipped.append(f"{name} ({platform}) — needs an image or video; pass --media file.mp4 or --images url")
            continue
        if not platform:
            skipped.append(f"{name} — Postiz did not say which platform this is")
            continue
        usable.append(ch)

    for line in skipped:
        print(f"skip: {line}")
    if not usable:
        sys.exit("Nothing to post to. Connect a channel in Postiz, or pass --media for the ones that need it.")

    payload = build_payload(day, bank, when, args.type, usable, images, media)
    status, body = api("POST", "/posts", payload)
    ok = status in (200, 201)
    print(("✓ " if ok else "✗ ") + f"Postiz answered HTTP {status}")
    if isinstance(body, (dict, list)):
        print(json.dumps(body, indent=2)[:800])
    else:
        print(str(body)[:400])
    if not ok:
        sys.exit(1)
    print(f"\n{args.type}: {day['topic']} → {len(usable)} channel(s).")


if __name__ == "__main__":
    main()
