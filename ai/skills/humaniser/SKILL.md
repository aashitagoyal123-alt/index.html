---
name: humaniser
description: Rewrite AI-sounding text into Aashita's voice. Use when a draft sounds like a blog post, a LinkedIn post, or a chatbot — or whenever she says "humanise this".
---

# /humaniser

## When to use
Any draft that will be read by a person: captions, carousels, reel scripts, DM replies,
long-form. Also use it on your own output before handing it over.

## Process
1. **Mark the tells.** Copy the draft and underline, mechanically:
   - openings that set a scene instead of saying the thing ("In today's world…", "We've all been there")
   - triads ("clear, compassionate, and practical")
   - abstractions where a detail belongs ("challenges", "wellbeing", "growth")
   - second-person advice with no situation attached ("Set boundaries")
   - hedges stacked twice ("it can sometimes often feel")
   - a closing that summarises what you just said, then adds a question nobody asked
2. **Cut, don't polish.** Delete the first sentence if it warms up. Delete the last
   paragraph if it repeats. Aim to lose 20% of the words and none of the meaning.
3. **Replace abstractions with one concrete Indian scene.** "Family expectations" becomes
   "your mother asking, at dinner, in front of your cousin, when the results come out".
4. **Check the register.** Would a 4th-semester trainee say this out loud to a 19-year-old,
   in a room, without wincing? If not, it goes.
5. **Language integrity.** English stays English. Hinglish stays Roman-script Hinglish at
   phrase level, not word-by-word. Never Devanagari. Helplines and clinical terms English.
6. **Do not add warmth you did not have.** No new emoji, no "you've got this", no
   reassurance the draft did not earn.

## If you install the upstream pack
`blader/humanizer` is better researched than this file: 35 numbered patterns, a voice rule
and a validator. Use both — its pattern list, my no-invention rule. Since v4 the upstream
skill allows adding facts to a rewrite. For anything public and clinical that is the one
thing that must not happen: a rewrite may lose a fact, never gain one.

## Banned, on sight
in today's fast-paced world · delve · unlock · journey · toxic · narcissist ·
high-functioning · self-care routine · let's unpack · it's important to remember ·
you are enough · healing is not linear · sit with your feelings · lean in ·
"here's the thing" · "the truth is" · "and that's okay" as a closing.

## Verification — before returning text
- [ ] First sentence states the subject, no warm-up
- [ ] At least one concrete scene or object from Indian daily life
- [ ] No banned phrase survives (search the text)
- [ ] Same language start to finish; caption matches script
- [ ] Under the format's word limit
- [ ] Disclosure + Tele-MANAS 14416 present if it is public
- [ ] Nothing clinical it is not allowed to say: no diagnosis, no numbers, no risk advice

## Rationalisations to refuse
- *"The user likes a warm tone."* Warmth is not padding. Warmth is specificity about a
  hard thing.
- *"The list format is clearer."* Then make it a list of scenes, not a list of virtues.
- *"It's only slightly AI-ish."* Slightly is what makes a caption read as filler.
