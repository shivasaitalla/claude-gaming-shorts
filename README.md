# claude-gaming-shorts

A Claude Code plugin for running a faceless, multi-game gaming channel on YouTube Shorts and Instagram Reels. It turns your own console captures into short videos. The workflow is: brief → record → render → score → publish → learn.

| Component | What it does |
|---|---|
| `gaming-shorts-playbook` skill | Evidence-based rules from 162 analysed Shorts plus algorithm research: 9 formats, hooks, pacing, text, SFX, hashtags, platform specs. |
| `/gaming-shorts:short-create` | Picks a format, writes an exact capture brief for you to record, logs the footage frame by frame, writes a render spec, renders with a thumbnail for every version, then scores and improves (objective score + independent critic incl. a thumbnail check, up to 3 rounds). |
| `/gaming-shorts:short-publish` | Uploads via the official YouTube Data API and Instagram Graph API. Asks for explicit approval every time; YouTube uploads default to private. |
| `/gaming-shorts:short-analytics` | Pulls metrics into SQLite, reports against the channel median, writes weekly learnings. |
| `short-critic`, `footage-scout` agents | Read-only reviewers used inside `short-create`. |
| `workspace/` | The tools the skills run: `render.py` (spec-driven 9:16 renderer, frame-exact cuts on the music), `thumbnail.py`, `beats.py` (tempo/beat/drop map), `score.py`, `analyze.py` (every-frame analysis, Apple Vision OCR, Whisper), `track.py`, publishers, research scripts. |

The house rules are enforced in the tools: gameplay is never sped up (1×, slow-mo or hard cuts only), only your own footage is used, and there's no emoji in burned-in text.

## Requirements
- macOS on Apple silicon (Apple Vision OCR, Homebrew paths)
- `brew install ffmpeg-full espeak-ng uv`, plus Xcode command-line tools (`swiftc`)

## Install
```
/plugin marketplace add Tshivasai/claude-gaming-shorts
/plugin install gaming-shorts@claude-gaming-shorts
```
The repo is private, so `git` on your machine needs GitHub access first (`gh auth login`).

Then create the workspace. It goes in `~/GamingChannel` by default; set `GAMING_SHORTS_HOME` to put it elsewhere.
```
git clone https://github.com/Tshivasai/claude-gaming-shorts && cd claude-gaming-shorts && ./setup.sh
```
`setup.sh` does the following:
- builds the Python 3.12 venv (Kokoro TTS, Whisper, yt-dlp, gallery-dl, Google API client)
- compiles the OCR helper
- downloads the Mixkit SFX

You can re-run it at any time to update the tools. It never touches your footage, projects, credentials or tracker database. If the workspace isn't at the default path, add `"GAMING_SHORTS_HOME": "<path>"` to `env` in `~/.claude/settings.json`.

Publishing credentials are a YouTube OAuth client and an Instagram token. They live in `<workspace>/config/` (mode 700), never in this repo. Setup steps: [skills/short-publish/SETUP.md](skills/short-publish/SETUP.md).

## Updating this backup
The skills/agents/tools are maintained locally; `./sync-from-local.sh` copies them here and re-applies the portability edits, then commit and push.

## Not included
- **Credentials, footage, renders, metrics:** these are local only.
- **SFX audio:** Mixkit's license allows using the sounds in videos but not redistributing the files, so `workspace/library/sfx/fetch_sfx.sh` downloads them.
