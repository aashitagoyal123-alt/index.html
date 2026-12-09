---
name: dictate
description: Get a clinical note out of her head and into the app without typing on a phone — local dictation, then the app's SOAP fields. Use after a session, on the laptop.
---

# /dictate

The reason notes do not get written is not laziness, it is friction: a phone keyboard, four
fields, at the end of a day. Dictation removes the keyboard. The rules below are what keep
it from removing the privacy.

## When to use
After a session, when she is at the laptop and the session is still in her head. Not during
the session — writing while a client talks changes what happens in the room.

## Process
1. **Open OpenWhisper with a LOCAL engine selected.** Whisper or Parakeet on the machine.
   Never the cloud API options — a clinical note must not be transcribed by someone else's
   server. If only a cloud engine is available, stop and type instead.
2. **Dictate in the SOAP order, out loud, in her own words:**
   - "Subjective —" what they brought, in their language.
   - "Objective —" what she observed: presentation, affect, what changed in the room.
   - "Assessment —" her formulation, said as a guess, not a verdict.
   - "Plan —" homework, next session, what goes to supervision.
3. **Say the code, never the name.** "Client CL-zero-zero-three" — and if a name slips out,
   delete it before pasting. The app's phone-number check will not catch a name.
4. **Paste into the app**, then fix the two things dictation always gets wrong: names of
   concepts, and punctuation. Then read it once before signing — you are signing a record,
   not a transcript.
5. **Delete the audio file and the raw transcript** from the desktop. The note lives in the
   app and the vault; a stray .txt on the Desktop is the leak nobody plans for.
6. **Never dictate at the phone over Brave.** Browser dictation sends audio to the browser
   vendor. Laptop, local engine, or type it.

## Hard rules inherited from her brief
- Codes only. No names, ever, even mid-sentence.
- No diagnoses, no risk scores. Dictation records what she thought, not what a tool decided.
- Nothing dictated goes into a chat window, a note-taking app that syncs, or an AI.
- If the session was hard, dictate before eating, not after.

## Verification
- [ ] Local engine, no cloud
- [ ] Code only, no name
- [ ] All four SOAP fields present, even if one is "nothing notable"
- [ ] Read once before signing
- [ ] Audio and raw transcript deleted
