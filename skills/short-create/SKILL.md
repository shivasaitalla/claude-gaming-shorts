---
name: short-create
description: End-to-end workflow to make one gaming Short for the user's channel. Pick the format, write an exact capture brief for the user to record, ingest and log the footage, write a render spec, render, score (objective + independent critic), iterate until it's good, then hand off to publishing. Use when the user wants to make, plan or improve a Short/Reel, or says /short-create.
argument-hint: [format] [game] [idea]
---

# short-create

Workspace `W=${GAMING_SHORTS_HOME:-$HOME/GamingChannel}` · Python `$W/.venv/bin/python` · always run tools from `$W`.
First read the playbook: `../gaming-shorts-playbook/SKILL.md` and its `FORMATS.md` (paths relative to this skill's base directory).

## 1. Choose (ask the user)
- Ask with AskUserQuestion when $ARGUMENTS doesn't settle them:
  - the **format** (one of the 9 slugs)
  - the **game**
  - the **idea**
- Suggest timely picks: an upcoming launch, a sequel's hype, something trending in `HASHTAGS.md`.
- Check `$W/.venv/bin/python tools/track.py report`. Avoid repeating the format used in the last 2 posts.
- Slug: `YYYY-MM-DD_<format>_<game>`. Create `$W/projects/<slug>/` with `raw/` and `renders/`.

## 2. Capture brief (the user records)
- Write `projects/<slug>/BRIEF.md` from the format's **Capture** section, made concrete for this game and idea:
  - the exact shots, durations, camera, time of day and difficulty
  - what to keep on or off screen (HUD, trophies)
  - takes needed
  - the shared settings: **2160p, USB export, mic off, HUD and trophy pop-ups off**
- For `real-or-game`, also list the real or AI images needed, with sources the user can legally use.
- Show the brief, then **stop and wait** for the user to drop files into `projects/<slug>/raw/` (or say where they are).

## 3. Ingest and log
1. Probe every file: `ffprobe`. Flag sources under 1440p: the 9:16 crop gets enlarged and looks soft.
2. Run the every-frame analysis on the raw folder:
   `python tools/analyze.py projects/<slug>/raw projects/<slug>/log && python tools/digest.py projects/<slug>/log`.
   Each video needs an `<name>.info.json` file next to it; write `{}` if there isn't one.
3. Spawn the **footage-scout** agent on `projects/<slug>/log` to list usable moments for this format. Pass it the absolute path of the playbook's `FORMATS.md`. It returns timestamps, crop x (0–1), quality issues and the hero frame. For one short clip, view the sheets yourself instead.

## 4. Spec → render
- Write `projects/<slug>/spec.json` per [SPEC.md](SPEC.md), following the format's **Recipe** and the playbook rules:
  - title in frame 0 with the game named
  - payoff at the target position
  - speed ≤ 1
  - no emoji in burned-in text
- Also write `projects/<slug>/post.json` with `title`, `description`, `hashtags_youtube` (3), `hashtags_instagram` (≤5), `pinned_comment`, `needs_in_app_music` (true/false).
- Render: `python tools/render.py projects/<slug>/spec.json` → `renders/vN.mp4` (+ `_2160x3840` if `"uhd": true`).
- **Thumbnail for every render (required).** Write `projects/<slug>/thumb.json` once (schema in [SPEC.md](SPEC.md#thumbnail-thumbjson)), then for each render run
  `python tools/thumbnail.py projects/<slug>/thumb.json projects/<slug>/renders/vN_thumbnail.jpg`. Rules:
  - Pull the hero frame from the **source footage**, not the render: it's sharper.
  - **2–3 big words** (max 3 lines, ≤ 4 words each), naming the hook or the game. No emoji.
  - Every line sits inside **y 15–85%**, so it survives both the 4:5 and 3:4 profile-grid crops.
  - **For transition or comparison formats, use a `top`/`bottom` split** (before/after, then/now, Los Santos/Vice City). For a single hook, use one hero frame.
  - **No HUD, minimap, menus or player names.** Split halves crop wider than the video does, so add `"zoom": 1.4` to keep edge HUD out.
  - High contrast: white or yellow heavy text with outline, and the subject not covered by text.
  - View it at phone-grid size (scale to about 270 px wide) before moving on.

## 5. Score and improve (loop, max 3 rounds)
1. Objective: `python tools/score.py projects/<slug>/spec.json projects/<slug>/renders/vN.mp4` → `vN.score.json` (0–100 plus fixes).
2. Critic: spawn the **short-critic** agent with the paths to:
   - the spec
   - `vN.score.json`
   - its `review_dir`
   - **`vN_thumbnail.jpg`**
   - the playbook's `FORMATS.md` and [RUBRIC.md](RUBRIC.md)

   It returns JSON: a 0–100 video score, dimension scores, the top 3 fixes, and a separate `thumbnail` score with fixes. Don't show it earlier rounds; keep it unanchored. If the thumbnail scores below 8/10, fix `thumb.json` and regenerate it. Thumbnails don't count toward the combined video score.
3. Combined = 0.5 × objective + 0.5 × critic. Log each round in `projects/<slug>/SCORES.md`.
4. If combined < 85 and rounds < 3, apply the fixes to the spec (keep the rules), render vN+1 and re-score. Keep the best version.

Full rubric: [RUBRIC.md](RUBRIC.md).

## 6. Deliver
- Show the user:
  - the best render path and the 4K path
  - the scores per round
  - a 4-frame preview strip (`ffmpeg … tile`)
  - **the final render's thumbnail** (`renders/vN_thumbnail.jpg`); view it and show it, so the user sees what the grid and feed will show
  - the post copy from post.json
- Record: `python tools/track.py add-video <slug> <format> "<game>" <render> --obj N --critic N`.
- Offer **/short-publish**, which uploads the thumbnail with the video. Never publish from this skill.
