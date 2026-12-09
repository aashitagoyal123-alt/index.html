# Start here

**Open this on both devices: <https://aashitagoyal123-alt.github.io/index.html/>**

That is the whole app. One page, works offline once installed, ₹0/month, nothing to buy.

---

## When you can start

**Now.** Everything except posting works today — Today, therapy practice, Study, Job, AI chat, the vault.

**Your content clock starts Sunday 13 December**, which is day 1 of the 30-day bank. Your first
real posting window is therefore **Wednesday 16 December, 4–8 pm — day 4**, *7 Signs You're
Emotionally Exhausted, Not Lazy*.

Today is a Wednesday, so tonight's 4–8 pm window is a good time to do the twenty-minute setup
below once and never think about it again.

---

## The twenty-minute setup, once

### 1. Put it on your phone (2 min)

Brave on Android → open the link → **⋮ menu → Add to Home screen**. It now opens full-screen
from your home screen, like an app, and keeps working with the phone offline.

### 2. Put it on your laptop (1 min)

Brave on Linux → open the link → an **install icon appears in the address bar** (a small screen
with an arrow). Click it. If it does not appear, use ⋮ → *Cast, save and share* → *Install page
as app*.

### 3. Open it and look around, without doing any work (2 min)

- **Today** is four doors: what is due, who you are seeing, the piece that is due, one next action.
- **Therapy practice** — clients, sessions, notes. Codes only, never names.
- **Content** — the 30-day plan, the bank, this week's packs.
- **Study**, **Job**, **AI chat**, **System**.

Nothing you tap here can send anything to anyone. There is no send button for client data
anywhere in the app.

### 4. Take a backup before you trust it (2 min)

**System → Export backup** → save the JSON somewhere you will find it (your laptop's home folder
is fine). That file plus the app is your entire record. Restore is the same screen.

Do it again at the end of every week. It takes ten seconds and it is the only thing standing
between you and a cleared browser.

### 5. Give the laptop your own AI (6 min, laptop only)

Your phone does not do this part. In a laptop terminal:

```bash
ollama serve                     # only if it is not already running
OLLAMA_ORIGINS=https://aashitagoyal123-alt.github.io ollama serve
ollama create lifeos -f ai/Modelfile
```

Two things to know:

- `OLLAMA_ORIGINS` is what lets the browser page talk to your laptop. Never `*`, never
  `OLLAMA_HOST=0.0.0.0` — that would open your laptop to the whole network.
- The Modelfile bakes **qwen2.5:1.5b**, the model you already have. Nothing new gets downloaded.

Then in the app: **AI chat → provider → Local**. If the laptop is off, the chat says so instead
of pretending.

### 6. Syncthing, so the phone and laptop agree (8 min)

Install Syncthing on both. Share **one** folder between them — call it `LifeOS`. Add the other
device by its device ID.

Put only the **encrypted vault export** in that folder. A plaintext note on a synced folder is
the leak nobody plans for: it is on two disks, in two places, unencrypted.

Then forget about it. The app does not need Syncthing to work; it needs it only to move the
vault between machines.

---

## The daily loop (2 minutes)

A brief lands as a **GitHub issue at 7:15 am** whether your phone was on or not. Read it, open
the app if there is something real:

1. **Today** → the four doors.
2. Anything due, marked done right there.
3. Close it again.

That is the whole daily habit. There is no streak, no score, no nag.

---

## The Wednesday and Saturday content loop (9 minutes)

This is the only part that needs your hands, because you chose manual over any scheduler.

1. **Today → ✍️ Post today's piece.** It opens the day that falls on today, all the way down to
   the copy buttons. (If nothing falls on today, use **Content plan → date box**.)
2. For each network: **Copy for Instagram** / **LinkedIn** / **Threads** / **X**. The count next
   to each button proves it fits — `251/280`, `306/2200` — and the credential line survives every
   cut.
3. Paste, attach the slides or the reel, post.
4. **Tick the network** under *Where it goes*. The app now remembers what you shipped, and the
   line at the top of the plan tells you how many of the next ten days are handled.

**Two pieces, five networks.** Instagram gets the 7-slide carousel, YouTube gets the PsychTale,
the other three get the text. If a week collapses, post the carousels and skip the reels — a
missed reel costs nothing.

**Sunday stays empty.** Nothing is scheduled, nothing is expected, and the weekly review nudge
now arrives **Saturday at 6 pm**, not Sunday.

---

## Therapy practice, per session (3 minutes)

1. Clients exist as codes — `CL-001`, `CL-002`. **Never a name, never an initial.**
2. After a session: the four SOAP fields, in your own words, sign it.
3. Anything you would not want read out in supervision goes in the **vault**, which is
   passphrase-encrypted on the device and never leaves it.

The assistant does not see any of this. Its brief names sessions by code and count, nothing else.

---

## Study and Job

- **Study** holds your dissertation milestones with dates. The nearest one drives a brake in your
  assistant: inside 7 days it offers you the short version of a post, inside 3 days it tells you to
  go and work instead.
- **Job** is a checklist, not an auto-applier. Nothing is submitted anywhere on your behalf.

---

## What arrives without you

| When | What |
|---|---|
| Every day, 7:15 am | The brief: date, your credential line, sessions today, open tasks, the piece due |
| Saturday, 6:00 pm | A five-minute weekly review checklist, before your content window |
| When you push a pack file | Seven branded carousel PNGs and a reel background, back as a downloadable ZIP |

---

## Two things that are honest to know

1. **The bank's slide text is clipped.** 97 of 210 slides stop mid-sentence because the PDF
   extraction cut them at about a hundred characters. The day view warns you on every affected
   day. Write the tails yourself as you go — about four lines a day — or send the PDF again and it
   is one command to rebuild. Captions are clipped too (106–187 characters where Instagram allows
   2,200), so add your own lines there as you post.
2. **Nothing publishes itself.** You asked for free and for manual, and manual is what this is.
   The app's job is that the nine minutes are copying and pasting, not thinking.

---

## When something breaks

| Problem | What to do |
|---|---|
| Page looks stale after an update | Hard refresh: Ctrl+Shift+R |
| Data gone | **System → Restore** → the JSON you exported |
| Chat says it cannot reach your laptop | `ollama serve` with `OLLAMA_ORIGINS` set, then reload the tab |
| A day's slides end mid-thought | Expected — see the clipping note above |
| You forget a step | This file. It lives in the repo and does not expire. |
