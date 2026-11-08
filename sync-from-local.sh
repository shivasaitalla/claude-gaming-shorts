#!/usr/bin/env bash
# Refresh this backup from the LOCAL skills/agents/tools (the user runs the local copies; this repo is a backup).
# Re-applies the portability edits: personal paths -> $GAMING_SHORTS_HOME, cross-skill refs -> relative paths.
set -euo pipefail
R="$(cd "$(dirname "$0")" && pwd)"; W="${GAMING_SHORTS_HOME:-$HOME/Private/GamingChannel}"; C="$HOME/.claude"
for s in gaming-shorts-playbook short-create short-publish short-analytics; do rm -rf "$R/skills/$s"; cp -R "$C/skills/$s" "$R/skills/"; done
cp "$C/agents/short-critic.md" "$C/agents/footage-scout.md" "$R/agents/"
rsync -a --delete --exclude __pycache__ --exclude ocr --exclude com.gamingchannel.metrics.plist --exclude '*.template' "$W/tools/" "$R/workspace/tools/"
cp "$W/library/sfx/README.md" "$R/workspace/library/sfx/"
sed 's|^Requires:|Created and refreshed by `setup.sh` in the claude-gaming-shorts plugin (re-run it to update `tools/`; your data is never touched).\n\nRequires:|' "$W/README.md" > "$R/workspace/README.md"
find "$R" -name .DS_Store -delete
cd "$R"
WS='`W=${GAMING_SHORTS_HOME:-$HOME/GamingChannel}`'
sed -i '' "s|^Workspace: \`$W\`|Workspace: $WS (set \`GAMING_SHORTS_HOME\` to override)|" skills/gaming-shorts-playbook/SKILL.md
sed -i '' "s|Workspace \`W=$W\`|Workspace $WS|" skills/short-*/SKILL.md
sed -i '' 's|cd ~/Private/GamingChannel \&\&|cd "$W" \&\&|' skills/short-publish/SETUP.md
sed -i '' 's|`~/.claude/skills/gaming-shorts-playbook/SKILL.md` and its `FORMATS.md`.|`../gaming-shorts-playbook/SKILL.md` and its `FORMATS.md` (paths relative to this skill'"'"'s base directory).|' skills/short-create/SKILL.md
sed -i '' 's|`~/.claude/skills/short-create/SPEC.md`|`../short-create/SPEC.md` (relative to this skill'"'"'s base directory)|' skills/gaming-shorts-playbook/FORMATS.md
sed -i '' 's|(schema: ~/.claude/skills/short-create/SPEC.md)|(schema: skills/short-create/SPEC.md in the claude-gaming-shorts plugin)|' workspace/tools/render.py
sed -i '' 's|`make_shorts.py` already handles|`tools/render.py` handles|' workspace/library/sfx/README.md
perl -0pi -e 's|`~/.claude/skills/gaming-shorts-playbook/FORMATS.md` and the rubric in `~/.claude/skills/short-create/RUBRIC.md`|FORMATS.md and the rubric in RUBRIC.md (your prompt gives their absolute paths)|' agents/short-critic.md
perl -0pi -e 's|section in `~/.claude/skills/gaming-shorts-playbook/FORMATS.md` first|section in FORMATS.md first (your prompt gives its absolute path)|' agents/footage-scout.md
perl -0pi -e 's|(agent on `projects/<slug>/log` to list usable moments for this format\.)(?! Pass)|$1 Pass it the absolute path of the playbook'"'"'s `FORMATS.md`.|' skills/short-create/SKILL.md
if grep -rnF -e "$HOME" -e "$W" -e "~/.claude/skills" skills agents workspace; then echo "personal paths left; fix before committing"; exit 1; fi
echo "synced; review with: git -C $R diff --stat"
