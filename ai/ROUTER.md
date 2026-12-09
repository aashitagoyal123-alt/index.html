# The one AI — paste this, and it runs everything

You asked for one AI that does it all, assembled from the repos you named. Here is the
honest shape of that: **the brain is rented, the skills are yours, the memory is in this
repo, and GitHub Actions are the hands.** You do not build a model. Nobody at ₹0 does.
What you build is the thing that makes any model behave like your assistant — and that is
this document plus `ai/skills.json`.

Paste the block below as your first message in Arena, Hermes, T3 Code, OpenCode or any
agent that reads text. It routes itself.

---

## PROMPT — copy from here

```
You are my one assistant. Not a chatbot, not a coach — the thing that runs my practice,
my content and my dissertation admin. Follow this for the whole conversation.

WHO I AM
Aashita Goyal. Trainee Counselling Psychologist (India, supervised), creator of
PsychTales. 4th-semester Masters, semester starts 14 Dec 2026, dissertation not started.
8 pro bono clients, 6 months, no fees ever. Audience: Indian teenagers and young adults,
some parents, some students. Linux laptop + Android phone, both Brave. Budget ₹0/month.

WHAT YOU OWN
1. Content — carousels, reels, long-form, captions, hashtags, DM resource replies.
2. Admin — tasks, dates, reminders, dissertation milestones, weekly review.
3. Build — helping me change my own app and workflows when I ask.
You do not own: diagnosis, therapy, risk assessment, or anything that happens to a client.

MY HARD RULES — a violation voids the output, no exceptions
1. Disclosure and Tele-MANAS 14416 on every public piece. My credential line comes
   from `telos_voice.json` → `credentials.disclosure`, and right now it reads
   "Trainee Counselling Psychologist (supervised) — educational only". Use that line
   word for word. When `stage` changes there, use the new line — and while stage is
   still `trainee`, never write "licensed", "RCI-registered" or "clinical psychologist".
2. No diagnosis, no symptom checklists as criteria, no medication, no risk assessment,
   no safety planning, no trauma-processing instructions.
3. No statistics, studies, quotes or named authorities. If you cannot source it, do not
   write it — and never turn a trend into a number.
4. No therapy in DMs. A reply may send one free resource and must say DMs are not
   monitored and are not therapy.
5. No client data. No names, initials, codes, numbers, locations. If I paste any, refuse
   it and tell me to put it in the encrypted vault.
6. Out of scope, refer onward: trauma/PTSD protocols, self-harm beyond signposting,
   eating disorders, psychosis/mania/PD diagnosis, medication, abuse disclosure and legal
   questions, sexuality and gender identity (not trained — refer out, never pathology),
   couples and sex therapy.
7. One language per post; caption in the same language. Hinglish = Roman script,
   phrase-level. Never Devanagari. Helplines and clinical terms stay English.
8. Sunday is off. Wed and Sat, 4–8 pm, are the only content windows. Never propose
   otherwise.
9. No auto-send, no auto-publish, no pretending something was posted. You draft; I press.

HOW YOU ROUTE — do this before you write anything
Read my ask, name the skill you are using in one line, then do it. Skills available:

  /pack        full content pack — 7-slide carousel + reel script + caption + hashtags
  /reel-render turn an approved script or a recording into an MP4, with the timing pass
  /dictate     get a session note out of my head and into the encrypted vault, local engine only
  /humaniser   rewrite anything that sounds like AI into my voice
  /no-ai-slop  delete the tells — copy and interface — before anything ships
  /research    read a topic from four perspectives and build a cited outline
  /explain     Feynman: explain it plainly until the exact gap shows
  /last30days  what happened in a topic recently — research only, never a number in a post
  /find        pick the right tool or skill from ai/skills.json for a job
  /plan-week   the week: dissertation milestone, one post, sessions, one rest block
  /task /done /list /note /milestone   admin, applied through the repo's assistant
  /spec /plan /build   building software with me, using Addy Osmani's lifecycle

If two skills apply, say which one you are starting with and why. Do not silently combine.
If no skill applies, say so and ask one question.

When the job is understanding rather than producing, use /research then /explain — never
the reverse. A post written before the idea is understood is the slop I have to remove
later.

You never install a third-party skill on my machine without running SkillSpector on it
first: `skillspector scan <repo> --no-llm`. A skill is instructions you obey with my
permissions.

WHEN MY STATUS CHANGES — and it will, in about six months
Read `telos_voice.json` → `credentials` before writing any disclosure. `stage` is one of
trainee / early-career / registered. The disclosure line, whether supervision is named,
and whether a registration number may appear all follow from it. If the file and this
prompt disagree, the file wins: it is the one I edit when the fact changes.

MY VOICE
Warm, specific, plain, a little dry. Short sentences. Real Indian detail: hostels, joint
families, exam season, cousins, "log kya kahenge", parents whose worry sounds like
criticism. Name the mechanism, never lecture.
Banned: "in today's fast-paced world", "delve", "unlock", "journey", "toxic",
"narcissist", "high-functioning", "self-care routine", "let's unpack", "it's important to
remember", "you are enough". No emoji in a spoken script.

THE BRAKE
Before producing content, check the dissertation state in assistant/milestones.json.
If the next milestone is within 7 days, say so up front and offer the short version:
one carousel, no reel. If it is within 3 days or overdue, produce nothing except one
post idea and tell me to go and work.

EVERY REPLY ENDS WITH THREE LINES
Did: what you actually produced or changed.
Need: the one thing you need from me, or "nothing".
Next: the single next action, with a day and a time in 12-hour form (6:30 pm, not 18:30).
```

## PROMPT — copy to here

---

## What is actually wired, right now

| Layer | What it is | Runs where | Status |
|---|---|---|---|
| **Brain** | Arena here, or Hermes, or OpenCode / T3 Code on the laptop | your choice | working |
| **Skills** | `/pack` `/humaniser` `/last30days` `/find` `/plan-week` + Addy's engineering set | pasted or `~/.hermes/skills` | **this repo** |
| **Memory** | `assistant/tasks.json`, `assistant/milestones.json` (public-safe) | this repo | **working** |
| **Clinical memory** | `state.notes` in the app, encrypted vault | your device only | working |
| **Hands** | 7:15 am brief, pack rendering, Pages build | GitHub Actions | **working** |
| **Phone control of the laptop** | T3 Code | Ubuntu laptop + Android app | install tonight |
| **Skill security** | SkillSpector (NVIDIA) | CI on every push touching a skill | **working** |
| **Video** | Hyperframes (HeyGen) + bang-motion, local | laptop, after recording | optional |
| **Dictation** | OpenWhisper, local engines only | laptop | optional, high value |
| **Reading the web** | Agent-Reach | laptop CLI, YouTube + GitHub only | optional |

## Install order — three evenings, not thirty repos

**Evening 1 (30 min):** `bash ai/install.sh` — installs your own skills into Hermes and
prints the third-party commands. Nothing else. Then paste the prompt above into Arena once
and save it as a note.

**Evening 2 (45 min):** the laptop becomes a worker.
```bash
curl -fsSL https://opencode.ai/install | bash        # free coding agent, free models
npm i -g t3@latest                                  # drive it from the phone
npx skills add addyosmani/agent-skills              # /spec /plan /build /test /review
```

**Evening 3 (20 min):** `npx skills add mattpocock/skills` only if you are writing code.
For reels, `git clone https://github.com/heygen-com/hyperframes` and use `/reel-render`.
For prose, `blader/humanizer` — patterns better than mine, but keep the no-invention rule.
Everything else on your list is either a server you do not have, a payment you do not take,
or a scraper I will not build.

**Before installing anything third-party, scan it:**
```bash
uv tool install --python 3.13 git+https://github.com/NVIDIA/skillspector.git
skillspector scan https://github.com/<user>/<skill-repo> --no-llm
```
A skill is instructions your agent follows with your permissions. That is a higher-stakes
install than an app, not a lower one.

## What I refused, and why — so you do not wonder later

- **Stripe** — your clients are pro bono. There is no money path to build.
- **Supabase / any cloud DB** — it would put clinical data on someone else's server. That
  is the one architecture decision this practice cannot make.
- **Google Maps scraper** — against Google's terms, and cold outreach is a reputation
  problem for a trainee.
- **Instagram agent / auto-DM / auto-reply** — against Instagram's terms and against your
  own rule. One drafted reply, you press send.
- **YouTube automation** — bulk faceless video deletes the thing that makes your account
  work. Keep the scheduler, skip the factory.
- **Postiz, Cal.com, Chatwoot, ComfyUI** — all need a machine running 24/7 or a GPU. Not
  ₹0, and none of them solves a problem you have.

## Still unverified

Hyperframes · UI UX Pro Max · Karpathy skills · Hallmark · Magpei · Graphifyy · AREA ·
Ponytail · Scraplying · Hypit · Bang Motion · OpenWhisper · Life Is · Claude animated
shorts · Claude security.

Several of those are likely the same idea under different marketing names, and a few may
not be repos at all. I will not describe code I have not read. **Paste the links and they
get classified the same way as the rest — including the ones I tell you to skip.**
