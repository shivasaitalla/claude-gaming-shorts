---
name: short-publish
description: Publish a finished gaming Short to YouTube Shorts and/or Instagram Reels via their official APIs, with explicit owner confirmation every time, then record the post for analytics. Use when the user wants to upload, post, schedule or publish a video, or says /short-publish.
argument-hint: [project-slug]
disable-model-invocation: true
---

# short-publish
Workspace `W=${GAMING_SHORTS_HOME:-$HOME/GamingChannel}`. Publishing is outward-facing and public, so **never run a publish command without the user's explicit yes, in this conversation, for this video, platform and privacy.** Approval for one video doesn't carry over to the next.

1. **Preflight.**
   - Find the project (`$ARGUMENTS` or ask).
   - Pick the best render from `SCORES.md`: 1080×1920 for Instagram, `_2160x3840` for YouTube.
   - Confirm it scored ≥ 85 (or the user overrides).
   - Check that credentials exist in `config/`: `youtube_client_secret.json`, `instagram.json`. If they're missing, walk the user through [SETUP.md](SETUP.md); never paste tokens into chat.
2. **Metadata** from `post.json`:
   - **YouTube:** title (game + hook, ≤ 100 characters, ideally ≤ 60), description with 3 hashtags.
   - **Instagram:** caption with ≤ 5 hashtags, the comment prompt and the pinned comment text.
3. **In-app music formats** (`needs_in_app_music`: lyric-mood-ride, last-days): the APIs can't attach platform-library songs.
   - Prepare the files and copy.
   - Tell the user to upload in the YouTube/Instagram app and pick the song there.
   - Then record the post manually: `python tools/track.py add-post <slug> <platform> <post_id> <url> --privacy public`.
4. **Confirm:** show platforms, file, title or caption, privacy (YouTube default **private**; `--publish-at` to schedule), and ask: *"Publish this now?"*
5. **Publish** (only after yes):
   - **YouTube:** `.venv/bin/python tools/publish_youtube.py <4K file> --slug <slug> --title "…" --description "…" --tags a,b,c --privacy <p> --confirm`.
     Report `actual_privacy`. Un-audited API projects are forced to private until YouTube's API audit passes (SETUP.md); the user can then make it public in Studio.
   - **Instagram:** `.venv/bin/python tools/publish_instagram.py <1080 file> --slug <slug> --caption "…" --confirm`.
6. **Verify publicly:** fetch the returned URL without logging in and expect it to load. For a private video, say so instead.
7. **Hand off:**
   - Post the pinned comment (suggest the text; the user pins it in the app).
   - Note that `/short-analytics` will pick the post up on the next metrics pull.
