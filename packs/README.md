# packs/

One JSON per post. These are written **by an agent** (me in conversation, or Hermes on
her laptop) — never generated blind by a cron job.

- `python factory.py --from-pack packs/<file>.json` renders it locally
- pushing a file here triggers **Render a written pack** in Actions: it renders the
  slides, reel, voiceover and captions, uploads a ZIP and opens an issue with the caption

Rules the renderer enforces no matter who wrote the pack:

1. `Trainee Counselling Psychologist (supervised)` disclosure and **Tele-MANAS 14416**
   end up in the caption and on slide 7.
2. The vocabulary scrub runs on the **authored text only**; disclaimers like
   "not a diagnosis" are not treated as claims.
3. A hard claim (cure / guarantee / dosage) replaces the **caption** with safe copy and
   flags the pack — the slides are left alone so you can see what was written.
4. The JSON contract is in `hermes/psychtales-content/SKILL.md`.
