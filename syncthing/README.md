# Syncthing: phone ↔ laptop, no cloud

One folder, two devices, no account. Free forever.

## Layout

```
~/PsychTales/            ← the only folder you share
├─ .stignore             ← copy from this repo (keeps the folder honest)
├─ vault/
│   └─ psychtales-vault.onewell   ← exported from the app, same name every time
└─ out/
    └─ 2026-12-09-rest-is-not-a-reward/   ← rendered packs, slide_*.png + MP4
```

## Setup

1. **Laptop (Linux)**
   ```bash
   sudo apt install syncthing
   systemctl --user enable --now syncthing@$USER   # or run `syncthing` manually
   ```
   Open `http://127.0.0.1:8384` → **Add Folder** → path `~/PsychTales` → Folder ID auto-generated.
2. **Phone** — install **Syncthing** (F-Droid or Play Store).
3. **Pair** — on the phone: Devices → **+** → scan the QR from the laptop's web UI (Actions → Show ID).
4. **Share** — on the laptop, edit the folder → Sharing → tick the phone.
5. **Direction** — laptop folder: **Send Only**. Phone folder: **Receive Only**.
   An accidental edit on the phone then cannot corrupt the source; it just shows a
   "local changes" warning you can revert.
6. Copy `.stignore` from this repo into `~/PsychTales/`.

## What may go in the folder

| Yes | No |
|---|---|
| `psychtales-vault.onewell` (encrypted) | Any plain-text client list |
| Rendered packs (`slide_*.png`, `MP4`) | A SOAP note with a name in it |
| `packs/*.json` (public topics only) | Anything with `CL-` codes and real details |

Syncthing shares files; it does not encrypt them. The vault is encrypted before it
ever reaches the folder — that is the whole point.

## Honest limits

- It syncs when both devices are awake and on the same network (or via a relay).
  There is no "live" second-by-second sync, and no server holding a copy.
- If both devices are off, nothing syncs. That is the trade for having no cloud.
- Version history on the phone is off by default; turn it on if you want the old
  vault back after a bad edit.
