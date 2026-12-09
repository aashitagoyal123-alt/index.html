#!/usr/bin/env bash
# Life OS — let this laptop's Ollama answer the app in the browser.
#
# Ollama runs fine on its own; it just refuses to be called by a web page it has not
# been told about. This sets that one thing, permanently, and checks that it worked.
# Nothing here opens Ollama to the network: it stays on 127.0.0.1, where only you reach it.
set -uo pipefail

ORIGIN="https://aashitagoyal123-alt.github.io"   # the app's origin
MODEL="${MODEL:-qwen2.5:3b}"                    # small enough for an 8 GB laptop

say() { printf '%s\n' "$*"; }

if ! command -v ollama >/dev/null 2>&1; then
  say "Ollama is not installed. Get it from https://ollama.com/download (one file, no account)."
  exit 1
fi

say "Ollama: $(ollama --version 2>/dev/null | head -1)"

if systemctl list-unit-files 2>/dev/null | grep -q '^ollama\.service'; then
  say "Found the ollama systemd service — writing a drop-in so the setting survives reboots."
  sudo mkdir -p /etc/systemd/system/ollama.service.d
  sudo tee /etc/systemd/system/ollama.service.d/life-os.conf >/dev/null <<EOF
[Service]
Environment="OLLAMA_ORIGINS=$ORIGIN"
EOF
  sudo systemctl daemon-reload
  sudo systemctl restart ollama
else
  say "No systemd service — starting it in the background for this session."
  pkill -f 'ollama serve' >/dev/null 2>&1 || true
  sleep 1
  mkdir -p "$HOME/.local/share"
  OLLAMA_ORIGINS="$ORIGIN" nohup ollama serve >"$HOME/.local/share/ollama-lifeos.log" 2>&1 &
  sleep 2
fi

# A model to talk to, if there is none yet.
if ! ollama list 2>/dev/null | tail -n +2 | grep -q .; then
  say "No models yet. Pulling $MODEL — about 2 GB, once. (MODEL=qwen2.5:7b $0 for a bigger one.)"
  ollama pull "$MODEL" || { say "Pull failed. Run it by hand: ollama pull $MODEL"; exit 1; }
fi

say ""
say "Models on this laptop:"
ollama list 2>/dev/null

say ""
if curl -fsS --max-time 5 http://localhost:11434/api/tags >/dev/null 2>&1; then
  say "✓ Ollama is answering on http://localhost:11434"
else
  say "✗ Nothing answered on http://localhost:11434 — check: systemctl status ollama"
  exit 1
fi

say ""
say "Now, in the app: 💬 Chat → provider \"Ollama\" → Find my models → Save."
say "If the app still says it cannot reach it, lower Brave Shields (lion icon) for that page."
