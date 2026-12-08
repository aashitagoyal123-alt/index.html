---
name: explain
description: Feynman technique — explain a concept in plain language until the exact gap shows. Use when she has to understand something for the dissertation, a viva, or a post, and cannot yet say it simply.
---

# /explain

The Feynman method, applied properly: you do not understand something until you can explain
it without the jargon *and* name the sentence where your explanation breaks.

## When to use
- A paper she has read twice and cannot summarise.
- A concept going into a post, where sounding clever is the failure mode.
- Before supervision, so she can say it out loud in the meeting.

## Process
1. **Write the concept name at the top. Nothing else.**
2. **Explain it to a smart 16-year-old** in under 120 words. No jargon that is not
   immediately defined in the same sentence. No "studies show".
3. **Mark the failure point.** Read it back and find the exact sentence where she would be
   caught: *"and then… it just… helps?"* Write that sentence down verbatim. That is the gap.
4. **Go back to the source for that gap only.** One targeted read, not a re-read.
5. **Rewrite the explanation.** If the gap closes, keep going. If it does not, the concept
   may be contested in the literature — say so.
6. **Add the analogy test.** Give one analogy from Indian daily life, then say where the
   analogy lies. An analogy without a stated limit is a misunderstanding waiting to happen.

## Output shape
```
IDEA: <name>
PLAIN: <under 120 words>
WHERE IT BREAKS: "<the exact sentence>"
WHAT WAS MISSING: <the one thing she did not know>
ANALOGY: <Indian daily life>  · LIES WHERE: <the limit>
SAY IT OUT LOUD: <one sentence she could use in supervision>
```

## Verification
- [ ] Under 120 words, jargon defined inline
- [ ] A verbatim failure sentence, not a vague "needs more work"
- [ ] The gap was filled from a real source, not from the model's memory
- [ ] Analogy has a stated limit
- [ ] Nothing here is a diagnosis or advice
