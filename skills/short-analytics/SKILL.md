---
name: short-analytics
description: Track and learn from the channel's published Shorts — pull metrics from YouTube/Instagram into tracker.db, report performance by format/game/hook vs the channel median, check whether pre-publish scores predicted results, and write learnings back into the playbook loop. Use when the user asks how videos are doing, wants a weekly review, or says /short-analytics.
argument-hint: [pull | report | review]
---

# short-analytics
Workspace `W=${GAMING_SHORTS_HOME:-$HOME/GamingChannel}`.

- **pull:** `.venv/bin/python tools/pull_metrics.py`
  - Snapshots every tracked post: YouTube stats via the API key; retention and subscribers via the OAuth token if present; Instagram insights via `config/instagram.json`.
  - A platform with no config is skipped. Report any errors, e.g. an expired Instagram token (see short-publish SETUP.md).
- **report:** `.venv/bin/python tools/track.py report`
  - Latest metrics per post, views ÷ channel median, by format.
- **review (weekly):**
  1. Pull, then report.
  2. Read each post's spec and score: `projects/<slug>/spec.json`, `SCORES.md`.
  3. Answer, with numbers:
     - Which format, game and hook type beat the median?
     - Did the stayed-to-watch / average % viewed track length and payoff position?
     - Which posts got comments, and from what trigger?
     - Did the pre-publish combined score predict real performance? Rank correlation over the last 10 posts.
  4. Compare at fixed ages (24h, 72h, 7d) so older posts don't look better just for being older.
  5. Write decisions to `$W/LEARNINGS.md` (dated):
     - double down on X
     - drop Y
     - next week's 1-variable experiment
  6. If the scores didn't predict results, propose rubric weight changes (RUBRIC.md and score.py) to the user.
  7. **Never edit the playbook's evidence silently.** Show the proposed change, then apply it once the user agrees.
- **Scheduling metric pulls** (pick one with the user):
  - **launchd:** daily, runs without Claude, zero tokens. Install `$W/tools/com.gamingchannel.metrics.plist` into `~/Library/LaunchAgents/` and `launchctl load` it, but only with the user's OK.
  - **Claude desktop scheduled task:** weekly review, prompt "/short-analytics review". Runs locally with the app; no open session needed.
  - **In-session:** `/loop 24h /short-analytics pull`. Only while the CLI stays open; expires after 7 days.
