# Gaming channel workspace
Faceless, multi-game Shorts/Reels channel. Driven by Claude skills: `/short-create` → `/short-publish` → `/short-analytics`.
The knowledge lives in the `gaming-shorts-playbook` skill.

| Path | What |
|---|---|
| `tools/render.py` | Spec-driven 9:16 renderer (all 9 formats; speed ≤ 1 enforced) |
| `tools/score.py` | Objective pre-publish score + review sheets for the `short-critic` agent |
| `tools/thumbnail.py` | Thumbnail/cover for every render from `thumb.json` (source hero frame or split, 2-3 big words, grid-safe) |
| `tools/beats.py` | Song/trailer tempo, beat and drop map for cutting on the music |
| `tools/analyze.py`, `digest.py`, `ocr` | Every-frame analysis (cuts, motion, keyframes, Apple Vision OCR, Whisper) |
| `tools/track.py`, `pull_metrics.py` | SQLite tracker (`tracker.db`) + metric snapshots |
| `tools/publish_youtube.py`, `publish_instagram.py` | Official-API publishing (require `--confirm`) |
| `tools/yt_discover.py`, `ig_discover.py`, `gdl_tag_tab.py`, `select_top.py`, `aggregate_top100.py` | Trend/hashtag research refresh |
| `library/sfx/` | License-clear SFX (Mixkit) + README |
| `footage/<game>/` | Your raw captures (2160p, USB export) |
| `projects/<slug>/` | One folder per video: BRIEF, raw, log, spec, renders, SCORES, post.json |
| `config/` | Private credentials (700/600): yt_api_key, youtube_client_secret.json, youtube_token.json, instagram.json |
| `LEARNINGS.md` | Weekly decisions from real metrics |

Created and refreshed by `setup.sh` in the claude-gaming-shorts plugin (re-run it to update `tools/`; your data is never touched).

Requires: Homebrew `ffmpeg-full` (keg-only, used by full path), `espeak-ng`, Python venv in `.venv` (Kokoro TTS, Whisper, yt-dlp, gallery-dl, Google API client).
