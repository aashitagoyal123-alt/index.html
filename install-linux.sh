#!/usr/bin/env bash
# =====================================================================
# Onewell Therapist OS — 1-Click Linux Desktop Installer (Zero Coding)
# Creates a native Linux App Launcher (.desktop) + Local Content Studio
# =====================================================================
set -euo pipefail

APP_DIR="$HOME/.local/share/onewell-os"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
ICON_DIR="$HOME/.local/share/icons/hicolor/512x512/apps"
OUTPUT_DESKTOP="${HOME}/Desktop/Onewell-Packs"
REPO_CLONE_URL="https://github.com/aashitagoyal123-alt/index.html.git"
LIVE_APP_URL="https://aashitagoyal123-alt.github.io/index.html/"

echo "🌿 Installing Onewell Therapist OS on your Linux laptop..."
mkdir -p "$APP_DIR" "$BIN_DIR" "$DESKTOP_DIR" "$ICON_DIR" "$OUTPUT_DESKTOP"

# 1. Copy or download Onewell files
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_DIR/factory.py" && -f "$SCRIPT_DIR/index.html" ]]; then
  cp -r "$SCRIPT_DIR/"* "$APP_DIR/"
else
  if command -v git >/dev/null 2>&1; then
    rm -rf "$APP_DIR/repo_tmp"
    git clone --depth 1 "$REPO_CLONE_URL" "$APP_DIR/repo_tmp"
    cp -r "$APP_DIR/repo_tmp/"* "$APP_DIR/"
    rm -rf "$APP_DIR/repo_tmp"
  else
    echo "⚠️ Please run this script from inside the downloaded Onewell folder (or install git)."
    exit 1
  fi
fi

# 2. Set up isolated Python environment for local Carousel + Voiceover + Reel rendering
if command -v python3 >/dev/null 2>&1; then
  if [[ ! -d "$APP_DIR/.venv" ]]; then
    echo "📦 Setting up local media engine (Pillow + Indian Neural Voice)..."
    python3 -m venv "$APP_DIR/.venv" || true
  fi
  if [[ -x "$APP_DIR/.venv/bin/pip" ]]; then
    "$APP_DIR/.venv/bin/pip" install --quiet --upgrade pip pillow edge-tts || true
  fi
fi

# 3. Install app icon
if [[ -f "$APP_DIR/icons/icon-512.png" ]]; then
  cp "$APP_DIR/icons/icon-512.png" "$ICON_DIR/onewell-os.png"
fi

# 4. Create 'onewell-app' launcher (opens standalone app window, works offline via local server!)
cat > "$BIN_DIR/onewell-app" <<'EOF'
#!/usr/bin/env bash
APP_DIR="$HOME/.local/share/onewell-os"
PORT=18420

# Start lightweight local server on 127.0.0.1 if not already running (100% offline-capable & private)
if ! ss -ltn 2>/dev/null | grep -q ":${PORT} "; then
  nohup python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$APP_DIR" >/dev/null 2>&1 &
  sleep 0.5
fi

URL="http://127.0.0.1:${PORT}/index.html"

# Open in dedicated chromeless app window (prioritizes Brave on Linux, including Flatpak/Snap!)
if command -v brave-browser >/dev/null 2>&1; then
  exec brave-browser --app="$URL"
elif command -v brave >/dev/null 2>&1; then
  exec brave --app="$URL"
elif command -v flatpak >/dev/null 2>&1 && flatpak info com.brave.Browser >/dev/null 2>&1; then
  exec flatpak run com.brave.Browser --app="$URL"
fi

for BROWSER in chromium chromium-browser google-chrome microsoft-edge; do
  if command -v "$BROWSER" >/dev/null 2>&1; then
    exec "$BROWSER" --app="$URL"
  fi
done

exec xdg-open "$URL"
EOF
chmod +x "$BIN_DIR/onewell-app"

# 5. Create 'onewell-make-pack' GUI prompt (asks for topic in a popup box -> saves ZIP/files to Desktop!)
cat > "$BIN_DIR/onewell-make-pack" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail
APP_DIR="$HOME/.local/share/onewell-os"
STAMP="$(date +%Y-%m-%d_%H-%M)"

if command -v zenity >/dev/null 2>&1; then
  TOPIC="$(zenity --entry --title="Onewell 6-Agent Content Studio" --text="Enter a PUBLIC psychoeducational topic (Never enter client names/codes):" --entry-text="Why people-pleasing is a nervous system freeze response" --width=460 || true)"
elif command -v kdialog >/dev/null 2>&1; then
  TOPIC="$(kdialog --inputbox "Enter a PUBLIC psychoeducational topic:" "Why people-pleasing is a nervous system freeze response" || true)"
else
  read -r -p "Enter public topic: " TOPIC
fi

[[ -z "${TOPIC:-}" ]] && exit 0

DEST="$HOME/Desktop/Onewell-Packs/Pack_${STAMP}"
mkdir -p "$DEST"

PY_BIN="python3"
[[ -x "$APP_DIR/.venv/bin/python" ]] && PY_BIN="$APP_DIR/.venv/bin/python"

OUT_DIR="$DEST" TOPIC="$TOPIC" "$PY_BIN" "$APP_DIR/factory.py"

if command -v notify-send >/dev/null 2>&1; then
  notify-send "🌿 Onewell Pack Ready!" "Saved 7 PNGs + Voiceover + Reel to $DEST"
fi
xdg-open "$DEST" >/dev/null 2>&1 || true
EOF
chmod +x "$BIN_DIR/onewell-make-pack"

# 6. Create Linux Application Menu entries (.desktop)
cat > "$DESKTOP_DIR/onewell-os.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Onewell Therapist OS
Comment=Life HQ, Coded Practice Manager & AI Content Agent
Exec=$BIN_DIR/onewell-app
Icon=$ICON_DIR/onewell-os.png
Terminal=false
Categories=Office;Utility;
StartupNotify=true
EOF

cat > "$DESKTOP_DIR/onewell-factory.desktop" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Onewell — Generate Content Pack (Local)
Comment=Generate 7 Carousel PNGs + Voiceover MP3 + Reel MP4 straight to Desktop
Exec=$BIN_DIR/onewell-make-pack
Icon=$ICON_DIR/onewell-os.png
Terminal=false
Categories=AudioVideo;Graphics;Office;
StartupNotify=true
EOF

update-desktop-database "$DESKTOP_DIR" >/dev/null 2>&1 || true

echo ""
echo "✅ Installed! Open your Linux App Menu (Super/Windows key) and search 'Onewell':"
echo "   1. 'Onewell Therapist OS' — opens your full offline-ready app in its own window"
echo "   2. 'Onewell — Generate Content Pack' — popup box that renders PNGs/MP3/MP4 straight into ~/Desktop/Onewell-Packs"
echo ""
echo "💡 Tip: For MP4 Reel video rendering on Linux, make sure ffmpeg is installed:"
echo "   Ubuntu/Mint/Pop!_OS/Debian: sudo apt install -y ffmpeg zenity"
echo "   Fedora:                     sudo dnf install -y ffmpeg zenity"
echo "   Arch/Manjaro:               sudo pacman -S --needed ffmpeg zenity"
