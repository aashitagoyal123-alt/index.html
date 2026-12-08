# Hermes (laptop) → PsychTales Studio (phone)

Two different jobs, two different machines. Use each where it is actually good.

| Job | Where | Why |
|---|---|---|
| **Writing** — hooks, slides, captions, Hinglish | **Hermes agent on the Linux laptop** | An agent with skills, memory and your writing rules in front of it writes better than a single API call, and it can read the last 20 posts for voice consistency |
| **Rendering** — 7 branded PNGs, reel, captions, MP4 | `factory.py`, laptop or GitHub Actions | Deterministic, no model needed, ~2 seconds per pack |
| **Scheduling** — Instagram, YouTube | **Manually, in Meta Business Suite** | No API at ₹0 that does this for a personal account |
| **Sessions, safety, dissertation** | **PsychTales Studio PWA on the phone** | Offline, local, no server |

## Install Hermes and the content skill

```bash
# 1. Hermes Agent (MIT, Nous Research) — see their repo for the current install line
#    It needs a model: local (Ollama/LM Studio) or an API key.
hermes --version

# 2. Install this skill
mkdir -p ~/.hermes/skills
cp -r <this-repo>/hermes/psychtales-content ~/.hermes/skills/

# 3. Check it is picked up
hermes skills list | grep psychtales
```

Then, from the repo root — one command does both steps:

```bash
python factory.py --hermes "why rest feels like something you have to earn" --lang English
```

That asks Hermes for the pack using the skill, then renders it. Output lands in
`out/` with the slides, reel background, voiceover, captions and `post_copy.txt`.

Or write it by hand and render only:

```bash
python factory.py --from-pack packs/2026-12-09-rest-is-not-a-reward.json
```

If `hermes` is not installed, `--hermes` stops and says so. It will not invent a pack
in its place — that is how you ended up with seven identical template captions.

## Wire in Syncthing so the phone gets the finished files

Syncthing is free, peer-to-peer, no cloud, no account. It is the right answer for
moving the vault and the rendered packs between laptop and phone.

- **Laptop:** install `syncthing` (apt / Flatpak), open `http://127.0.0.1:8384`
- **Phone:** Syncthing from F-Droid or Play Store
- Pair them by scanning the laptop's device ID QR code
- Share one folder only — `~/PsychTales/` — containing:
  - `out/` (rendered packs)
  - `vault/` (the encrypted `.onewell` file exported from the app)
- Set the phone's copy to **Receive Only**, and the laptop's to **Send Only**.
  That way an accidental edit on the phone cannot corrupt the source.
- Do not sync the repo itself, and never sync anything with client data into it.

## What this setup still cannot do

- Publish. Nothing here posts to Instagram or YouTube.
- Run on the phone alone. Hermes needs the laptop and a model.
- Hold clinical notes. Notes stay on paper; the app keeps no clinical record.
