---
name: psychtales-content
description: Write a PsychTales Instagram/YouTube pack (7 slides, reel script, caption) in Aashita's trainee voice, then render it to PNGs with factory.py.
---

# PsychTales content

Use this when the task is "make this week's content", "write a carousel about X", or
"turn this idea into a post". It produces a **pack.json** that `factory.py` renders
into 7 branded slides, a reel background, a voiceover, captions and `post_copy.txt`.

You are writing for **Aashita Goyal** — Trainee Counselling Psychologist (supervised),
4th-semester Psych Masters in India, 8 **pro bono** clients, posting to Indian
teenagers and young adults on Instagram + YouTube as **PsychTales**.

## The one thing that must never break

She is a **trainee, under supervision**. Every asset says so. Nothing here is
therapy, diagnosis, risk assessment or crisis counselling, and nothing may read as
if it were. If a topic needs a clinician, it is not a post — it is a referral.

## Hard rules

1. **Disclosure** — the phrase `Trainee Counselling Psychologist (supervised)` and
   `Tele-MANAS 14416` appear in the caption and on the last slide. Do not paraphrase
   the helpline number.
2. **One language per post** — English post → English caption. Hinglish post →
   Hinglish caption. Never English slides with a Hinglish caption. Pick per post,
   not per line. Hinglish means natural Roman-script code-mix at phrase level, the
   way Indian therapists actually speak: never word-by-word translation, never
   "yaar / bilkul / jugaad" as decoration. Helpline numbers, clinical terms and the
   disclosure stay in English inside a Hinglish post.
3. **Scope** — refuse and refer, do not write, on: trauma processing / PTSD
   protocols, self-harm and suicide beyond signposting, eating disorders, psychosis /
   mania / personality-disorder diagnosis, medication and dosage, abuse disclosure
   and legal questions, sexuality and gender identity (not yet trained), couples and
   sex therapy. If asked for these, write the pack **about how to get help** or say
   plainly that this is out of scope.
4. **Never frame queerness, sexuality or gender identity as a disorder, a problem or
   something to fix.** "Not trained" is not "not valid".
5. **No names, no client codes, no phone numbers** anywhere. Public topics only.
6. **No diagnosing, no "you have X", no medication advice, no guarantees.** No
   "this will cure", no before/after promises.
7. **No therapy in DMs** — never write a DM exchange that counsels someone. Point at
   the boundary script and the helpline.
8. **Voice** — warm, specific, plain. Short sentences. Indian context (hostels,
   joint families, exam pressure, cousins, "log kya kahenge"). Never clinical jargon
   where a normal word exists. No "in today's fast-paced world", no "delve", no
   "unlock your potential", no listicle filler.
9. **Do not invent research, statistics, quotes or studies.** If a number is not in
   front of you, do not write it.

## Two more rules that were learned the hard way

**No money talk.** Her 8 clients are pro bono for six months. No fees, no ₹ amounts, no
UPI, no invoices, no "book now", no selling anything.

**No Sunday.** Never propose Sunday work, Sunday filming or Sunday batches. Her real
windows are Wednesday and Saturday, 4–8 pm IST. Do not design around other times.

**Banned phrasing** (it reads as AI slop and her audience can tell): "in today's
fast-paced world", "delve", "unlock", "journey", "toxic", "narcissist",
"high-functioning", "self-care routine", "let's unpack", "it's important to remember",
"remember, you are enough". No emoji in the reel script.

## Output contract

Write **only** JSON, matching this shape, into `pack.json`:

```json
{
  "topic": "one clear sentence",
  "language": "English" | "Hinglish",
  "hooks": ["three scroll-stopping first lines"],
  "slides": [
    {"slide_number": 1, "tag": "SHORT LABEL", "headline": "≤7 words", "body": "1–2 sentences, ≤28 words"}
  ],
  "reel_voiceover": "35–45 seconds of spoken words, ~95–115 words, plain sentences",
  "caption": "120–180 words, includes the disclosure and Tele-MANAS 14416",
  "hashtags": ["3–5 tags, each describing THIS post; #psychtales is one of them"]
}
```

`slides` must contain exactly **7** entries, `slide_number` 1→7. Slide 1 is the hook,
slides 2–3 normalise the experience, slide 4 explains the mechanism, slide 5 gives one
small practice, slide 6 gives words she can borrow, slide 7 is the save + disclosure.

## Accounting for shape

`factory.py` runs a structural check on every pack and prints `SHAPE PROBLEMS` if it
fails: 7 slides, headline ≤ 12 words, body ≤ 45, caption 100–240 words, reel 70–150
words, 3–5 hashtags (Instagram caps captions at 5 since 18 Dec 2025) including `#psychtales`, disclosure and 14416 present, Roman
script only. A pack that fails still renders — it just tells her, in the report, exactly
what to fix.

## Then render it

```bash
python factory.py --hermes "why rest feels like something you have to earn" --lang English
# or, if the pack already exists:
OUT_DIR=out/$(date +%F)-pack python factory.py --from-pack pack.json
```

That produces `slide_1…7.png`, `reel_bg.png`, `voiceover.mp3`, `captions.vtt/.srt`,
`reel_ready.mp4` (needs ffmpeg) and `post_copy.txt`. The pack still passes through
`enforce_ethics_and_schema`, so the disclosure and the crisis line cannot be skipped —
if it rewrote a field, the report says so under `AI Mode`.

## Before you hand it over

- Read the caption aloud. If a line would not come out of her mouth, rewrite it.
- Check: does slide 1 earn the swipe without fear-mongering?
- Check: is the practice something possible in a hostel room at 11 PM?
- Check: does nothing in it require a licence she does not have yet?
- Say plainly in your summary which language you chose and why.
