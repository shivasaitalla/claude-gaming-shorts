#!/usr/bin/env bash
# Creates or updates the channel workspace at $GAMING_SHORTS_HOME (default ~/GamingChannel).
# Safe to re-run: refreshes tools/ and docs, never touches footage, projects, config, tracker.db or LEARNINGS.md.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/workspace" && pwd)"
W="${GAMING_SHORTS_HOME:-$HOME/GamingChannel}"

need() { command -v "$1" >/dev/null || { echo "Missing $1. Install: $2"; exit 1; }; }
[ -x /opt/homebrew/opt/ffmpeg-full/bin/ffmpeg ] || { echo "Missing ffmpeg-full. Install: brew install ffmpeg-full"; exit 1; }
need espeak-ng "brew install espeak-ng"
need uv "brew install uv"
need swiftc "xcode-select --install"

mkdir -p "$W"/{footage,projects,library/sfx,config,.cache}
chmod 700 "$W/config"
rsync -a --exclude '*.template' "$SRC/tools/" "$W/tools/"
sed "s|__W__|$W|g" "$SRC/tools/com.gamingchannel.metrics.plist.template" > "$W/tools/com.gamingchannel.metrics.plist"
cp "$SRC/README.md" "$SRC/requirements.txt" "$W/"
cp "$SRC/library/sfx/README.md" "$SRC/library/sfx/fetch_sfx.sh" "$W/library/sfx/"
[ -e "$W/LEARNINGS.md" ] || cp "$SRC/LEARNINGS.md" "$W/"

[ "$W/tools/ocr" -nt "$W/tools/ocr.swift" ] || swiftc -O "$W/tools/ocr.swift" -o "$W/tools/ocr"
"$W/library/sfx/fetch_sfx.sh"
[ -x "$W/.venv/bin/python" ] || uv venv -q -p 3.12 "$W/.venv"
uv pip install -q --python "$W/.venv/bin/python" -r "$W/requirements.txt"

echo "Workspace ready: $W"
[ "$W" = "$HOME/GamingChannel" ] || echo "Add to ~/.claude/settings.json \"env\": \"GAMING_SHORTS_HOME\": \"$W\""
echo "Publishing credentials: see skills/short-publish/SETUP.md"
