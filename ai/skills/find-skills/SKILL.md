---
name: find-skills
description: Choose the right tool, skill or repo for a job from ai/skills.json. Use when she says "which one do I use", or when a task does not obviously match a skill.
---

# /find

## When to use
Before installing anything, before asking for a new tool, and whenever a job does not
clearly match /pack, /humaniser, /last30days or /plan-week.

## Process
1. Restate the job as one verb and one object: "publish a reel", "read 20 papers",
   "remind me about a deadline".
2. Open `ai/skills.json`. Search by `layer` (brain / skills / memory / hands) and by
   `status`.
3. Prefer, in this order: **free-now → local → needs-key → needs-server**. Never
   recommend needs-server when a free-now option exists.
4. Answer in four lines:
   - Use: name + one-line why
   - Install: the exact command, or "already wired"
   - Cost: ₹0 / free tier / needs a machine
   - Skip: the obvious alternative and why it loses
5. If nothing fits, say "nothing on the list does this" and describe the smallest thing
   that would — do not invent a repo.

## Hard rules inherited from her brief
- Never recommend a cloud database, a cloud function, or any scraper for clinical data.
- Never recommend auto-posting, auto-DM or auto-reply tooling, even if it is good.
- Never recommend a paid tool without saying the price in ₹ per month, first line.
- `unverified` entries in skills.json are not recommendations. Ask for the link.

## Verification
- [ ] The recommendation is free-now or local, or the expense is stated first
- [ ] The install line is copy-pasteable
- [ ] One sentence on why the runner-up lost
