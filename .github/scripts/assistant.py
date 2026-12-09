"""PsychTales assistant — the part that keeps working when the tab is closed.

Two jobs:

1. **Commands.** You open an issue (or comment on one) and write a command. This
   script applies it to a JSON file in the repo and replies in the issue. That makes
   GitHub Issues the assistant's chat window, and GitHub's phone app the push
   notification.
2. **The morning brief.** On a schedule, it writes today's page: what is due, what
   is next on the dissertation, and whether a content pack is waiting.

Everything here is public-safe by design: tasks, dates and reminders only. Client
names, codes, phone numbers and clinical notes must never appear in this repo — the
script refuses them rather than trusting good intentions.
"""

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TASKS = ROOT / "assistant" / "tasks.json"
MILE = ROOT / "assistant" / "milestones.json"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

# Anything that looks like clinical data is refused, loudly.
FORBIDDEN = [
    (re.compile(r"\bCL-\d{2,4}[A-Z]?\b", re.I), "a client code"),
    (re.compile(r"(\+?91[\s-]?)?[6-9]\d{9}\b"), "a phone number"),
    (re.compile(r"\b(client|patient)\b.{0,20}\b(name|number|address)\b", re.I), "client details"),
]


def now_ist() -> dt.datetime:
    return dt.datetime.now(IST)


def load(path: Path, key: str):
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get(key, [])


def save(path: Path, key: str, items) -> None:
    data = {"tasks": [], "inbox": []}
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
    data[key] = items
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def refuse(text: str) -> str:
    for pattern, label in FORBIDDEN:
        if pattern.search(text):
            return (
                f"⛔ That looks like {label}, and this repo is public. Nothing was saved.\n\n"
                "The assistant handles dates, tasks and content only. Clinical notes live in the "
                "app and inside the encrypted vault — never here."
            )
    return ""


# --------------------------------------------------------------------------
# Commands
# --------------------------------------------------------------------------
def cmd_task(body: str) -> str:
    problem = refuse(body)
    if problem:
        return problem
    due = ""
    match = re.search(r"\b(due:?\s*)(\d{4}-\d{2}-\d{2})", body, re.I)
    if match:
        due = match.group(2)
        body = body.replace(match.group(0), "").strip()
    if "tomorrow" in body.lower():
        due = due or (now_ist().date() + dt.timedelta(days=1)).isoformat()
        body = re.sub(r"\btomorrow\b", "", body, flags=re.I).strip()
    tasks = load(TASKS, "tasks")
    task = {
        "id": f"t{int(dt.datetime.now().timestamp())}",
        "text": body.strip(" -–—") or "untitled task",
        "due": due or now_ist().date().isoformat(),
        "done": False,
        "created": now_ist().isoformat(),
    }
    tasks.append(task)
    save(TASKS, "tasks", tasks)
    when = f"due {task['due']}" if task["due"] else "no date"
    return f"✅ Added: **{task['text']}** ({when}).\n\nIt will appear in tomorrow's brief."


def cmd_done(body: str) -> str:
    tasks = load(TASKS, "tasks")
    open_tasks = [t for t in tasks if not t.get("done")]
    if not open_tasks:
        return "Nothing open to tick."
    index = None
    num = re.search(r"\d+", body)
    if num:
        index = int(num.group(0)) - 1
        if not (0 <= index < len(open_tasks)):
            return f"There are only {len(open_tasks)} open task(s)."
    else:
        for i, t in enumerate(open_tasks):
            if body.strip().lower() in t["text"].lower():
                index = i
                break
        if index is None:
            listed = "\n".join(f"{i+1}. {t['text']}" for i, t in enumerate(open_tasks))
            return f"Which one? Reply `/done 2`, or say part of the words.\n\n{listed}"
    target = open_tasks[index]
    for t in tasks:
        if t["id"] == target["id"]:
            t["done"] = True
            t["doneAt"] = now_ist().isoformat()
    save(TASKS, "tasks", tasks)
    return f"✅ Ticked: **{target['text']}**. That is one thing off the list."


def cmd_list(_: str) -> str:
    tasks = [t for t in load(TASKS, "tasks") if not t.get("done")]
    if not tasks:
        return "Nothing open. Either you are free, or nothing has been written down."
    lines = []
    for i, t in enumerate(sorted(tasks, key=lambda x: x.get("due") or "9999"), start=1):
        lines.append(f"{i}. {t['text']} — {t.get('due') or 'no date'}")
    return "**Open tasks**\n" + "\n".join(lines)


def cmd_note(body: str) -> str:
    problem = refuse(body)
    if problem:
        return problem
    inbox = load(TASKS, "inbox")
    inbox.append({"at": now_ist().isoformat(), "text": body.strip()})
    save(TASKS, "inbox", inbox)
    return "📥 Noted. It sits in the inbox until it becomes a task or a post."


def cmd_milestone(body: str) -> str:
    milestones = load(MILE, "milestones")
    num = re.search(r"\d+", body)
    if not num:
        listed = "\n".join(
            f"{i+1}. {m['title']} — {m['due']}{' ✓' if m.get('done') else ''}"
            for i, m in enumerate(milestones)
        )
        return f"**Dissertation milestones**\n{listed}\n\nReply `/milestone 1 2027-01-05` to change a date, or `/milestone 1 done`."
    index = int(num.group(0)) - 1
    if not (0 <= index < len(milestones)):
        return f"Only {len(milestones)} milestones."
    rest = body[num.end():].strip()
    target = milestones[index]
    if rest.lower() == "done":
        target["done"] = True
    elif re.match(r"\d{4}-\d{2}-\d{2}", rest):
        target["due"] = rest[:10]
        target["done"] = False
    else:
        return "Give me a date (2027-01-05) or the word done."
    save(MILE, "milestones", milestones)
    return f"✅ **{target['title']}** → {target['due']}{' (done)' if target.get('done') else ''}."


COMMANDS = {
    "task": cmd_task,
    "done": cmd_done,
    "list": cmd_list,
    "note": cmd_note,
    "milestone": cmd_milestone,
}


def run_command(text: str) -> str:
    match = re.search(r"/(task|done|list|note|milestone)\b\s*(.*)", text, re.I | re.S)
    if not match:
        return ""
    name = match.group(1).lower()
    arg = match.group(2).strip()
    try:
        return COMMANDS[name](arg)
    except Exception as exc:  # noqa: BLE001
        return f"⚠️ `{name}` failed: {exc}"


# --------------------------------------------------------------------------
# The brief
# --------------------------------------------------------------------------
def gh(*args: str) -> str:
    result = subprocess.run(["gh", *args], capture_output=True, text=True, cwd=ROOT)
    return result.stdout.strip() if result.returncode == 0 else ""


BANK = ROOT / "content" / "bank.json"


def content_today(today: dt.date) -> list[str]:
    """What the 30-day bank expects of her today.

    The app knows what she has *made*; this knows what is *scheduled*, because that only
    needs the start date and the file. That is enough for the brief to name the piece at
    7:15 am, which is the one thing a static page can never do for her on its own.
    """
    try:
        bank = json.loads(BANK.read_text(encoding="utf-8"))
        start = dt.date.fromisoformat(str(bank.get("start", "")))
    except (OSError, ValueError, json.JSONDecodeError):
        return []
    days = bank.get("days") or []
    slots = bank.get("slots") or {}
    if not days:
        return []

    def when_of(day: dict) -> dt.date | None:
        try:
            return start + dt.timedelta(days=int(day["day"]) - 1)
        except (KeyError, TypeError, ValueError):
            return None

    hit = next((d for d in days if when_of(d) == today), None)
    out: list[str] = []

    if hit:
        out.append(f"📣 Content today: **{hit['topic']}** — day {hit['day']} of {len(days)}")
        if hit.get("format"):
            out.append(f"- carousel at {slots.get('carousel', '12:45 pm')} · {hit['format']}")
        tale = hit.get("tale") or {}
        if tale.get("title"):
            out.append(f"- PsychTale at {slots.get('tale', '7:00 pm')} · **{tale['title']}**")
        if hit.get("lang") == "hinglish":
            out.append("- in Hinglish: Roman script, and the caption in the same language")
    else:
        future = [(when_of(d), d) for d in days]
        future = [(w, d) for w, d in future if w and w > today]
        if future:
            w, d = min(future, key=lambda x: x[0])
            out.append(f"📣 Content: the plan resumes {(w.strftime('%a %d %b'))} — “{d['topic']}”.")
        elif any(w and w < today for w, _ in ((when_of(d), d) for d in days)):
            out.append("📣 Content: the 30-day bank has run out. Set a new start date in the app.")

    # Her two working windows. Naming them on the day is the difference between a plan
    # and a plan she remembers.
    if today.weekday() == 2:
        out.append("- **Wednesday: your content window, 4–8 pm.** Make today's and tomorrow's.")
    elif today.weekday() == 5:
        out.append("- **Saturday: your content window, 4–8 pm.** Make Sunday and Monday now.")
    if out:
        out.append("- open the plan: the app → 📣 Content → Content plan")
        out.append("")
    return out


def build_brief() -> str:
    today = now_ist().date()
    tasks = [t for t in load(TASKS, "tasks") if not t.get("done")]
    milestones = [m for m in load(MILE, "milestones") if not m.get("done")]
    inbox = load(TASKS, "inbox")

    def days(when: str) -> int:
        return (dt.date.fromisoformat(when) - today).days

    overdue = [t for t in tasks if t.get("due") and days(t["due"]) < 0]
    due_today = [t for t in tasks if t.get("due") == today.isoformat()]
    upcoming = sorted(
        [t for t in tasks if t.get("due") and days(t["due"]) > 0], key=lambda x: x["due"]
    )[:5]

    lines = [f"## ☀️ {today.strftime('%A')}, {format_day(today)}", ""]

    next_mile = min(milestones, key=lambda m: m["due"]) if milestones else None
    if next_mile:
        d = days(next_mile["due"])
        when = (
            f"**{abs(d)} day(s) overdue**" if d < 0
            else "**today**" if d == 0
            else f"in **{d} day(s)**"
        )
        lines.append(f"🎓 Dissertation: **{next_mile['title']}** — {when}.")
        if d <= 7:
            lines.append("> This week belongs to the dissertation. Content can wait; Post ONE carousel and skip the reel.")
        lines.append("")

    if overdue:
        lines.append("**Overdue**")
        lines += [f"- [ ] {t['text']} ({abs(days(t['due']))} day(s) late)" for t in overdue]
        lines.append("")
    if due_today:
        lines.append("**Today**")
        lines += [f"- [ ] {t['text']}" for t in due_today]
        lines.append("")
    if upcoming:
        lines.append("**Next up**")
        lines += [f"- [ ] {t['text']} — {t['due']}" for t in upcoming]
        lines.append("")

    lines += content_today(today)

    packs = gh("issue", "list", "--label", "content", "--state", "open", "--limit", "3",
               "--json", "number,title", "--jq", '.[] | "- #\\(.number) \\(.title)"')
    lines.append("**Content**")
    lines.append(packs or "- No rendered pack waiting. Ask for one: “write tomorrow's pack”.")
    lines.append("")

    if inbox:
        lines.append("**Inbox** (not yet a task)")
        lines += [f"- {item['text']}" for item in inbox[-5:]]
        lines.append("")

    if today.weekday() == 6:
        lines += ["**Sunday.** Nothing is scheduled. Rest is maintenance, not a prize.", ""]

    lines += [
        "---",
        "Reply here with a command — I read it and act:",
        "`/task send synopsis draft due:2027-01-30` · `/done 2` · `/list` · "
        "`/milestone 1 2026-12-16` · `/note idea for a reel about comparison`",
        "",
        "_Public repo: no client data. Notes stay in the app and the encrypted vault._",
    ]
    return "\n".join(lines)


def format_day(day: dt.date) -> str:
    hour = "am"
    return f"{day.day} {day.strftime('%b %Y')}"


def main() -> None:
    event = os.environ.get("EVENT_NAME", "")
    body = os.environ.get("ISSUE_BODY", "") or ""
    comment = os.environ.get("COMMENT_BODY", "") or ""
    issue = os.environ.get("ISSUE_NUMBER", "")

    text = comment or body
    if event in ("issues", "issue_comment") and text:
        reply = run_command(text)
        if reply and issue:
            subprocess.run(["gh", "issue", "comment", issue, "--body", reply], cwd=ROOT)
        if not reply:
            print("No command in this issue.")
        return

    brief = build_brief()
    date_label = now_ist().strftime("%d %b")
    existing = gh("issue", "list", "--label", "assistant", "--state", "open", "--limit", "20",
                  "--json", "number,title", "--jq", '.[] | select(.title | contains("' + date_label + '")) | .number')
    if existing.strip():
        first = existing.splitlines()[0]
        subprocess.run(["gh", "issue", "comment", first, "--body", brief], cwd=ROOT)
        print(f"Updated today's brief in #{first}")
    else:
        subprocess.run(
            ["gh", "issue", "create", "--title", f"☀️ Today — {date_label}",
             "--label", "assistant", "--body", brief],
            cwd=ROOT,
        )
        print("Opened today's brief")


if __name__ == "__main__":
    main()
