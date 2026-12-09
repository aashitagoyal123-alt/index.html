---
name: reel-render
description: Turn a recorded face reel or a /pack script into a rendered MP4 — frames, captions, timing — using Hyperframes locally or the Actions renderer. Use after recording on Wednesday or Saturday, never before the script passes /pack.
---

# /reel-render

You record once and you do not want to learn a video editor at 11 pm. This turns a script
and a recording into a file that can be posted.

## When to use
After a recording, or once a `/pack` script is approved. **Never before** — rendering an
unapproved script burns your only recording window.

## Process
1. **Confirm the script exists and is approved.** If it came from `/pack`, it already has the
   disclosure line and the 14416 line. If not, stop and run `/pack`.
2. **Timing pass — this is the part that decides retention.** Measure the spoken script at
   ~150 words/minute:
   - 0–2 s: the hook. If the first sentence is not a claim or a question, rewrite it.
   - 2–8 s: the promise — what they will know by the end.
   - middle: one idea per 8–10 s. If a sentence needs two breaths, split the frame.
   - last 3 s: the ask (one word) and nothing else.
3. **Frames.** Write the composition as HTML (Hyperframes renders HTML) or use its Studio
   app: title frame, one line per frame, caption text burned in at 42–56 px, safe margins
   for a phone. No emoji in the burn-in. Disclosure on the final frame, legible at arm's
   length.
4. **Render.** Local Hyperframes for iteration; the Actions renderer for the final file so it
   does not tie up your laptop.
5. **Check before posting, with your own eyes:** first frame readable in the grid, captions
   not clipped, audio not peaking, disclosure actually on screen and not cut off.

## Hard rules inherited from her brief
- No stock b-roll of people in distress, no AI-generated faces, no AI voice for a reel that
  is supposed to carry her face.
- Disclosure and 14416 appear on screen, not only in the caption.
- Never auto-post. The renderer produces a file; she presses publish.
- Nothing from a session, ever — no case detail, no code, no "someone I work with".

## Verification
- [ ] Hook lands under 2 seconds
- [ ] One idea per frame
- [ ] Disclosure + 14416 visible on the last frame
- [ ] Renders at 9:16, under 60 seconds, audio not clipped
- [ ] File is in `out/`, which is the only folder Syncthing copies to the phone
