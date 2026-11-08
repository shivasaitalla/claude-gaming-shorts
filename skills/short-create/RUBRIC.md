# Scoring rubric

## Objective (`tools/score.py`, 0–100; per-format targets in score.py `TARGETS`, mirroring FORMATS.md)
| Check | Pts | Pass condition |
|---|---|---|
| length | 15 | Within the format's target seconds |
| hook_text_frame0 | 15 | OCR finds text in the first 1.0s |
| game_named_early | 10 | Game name in OCR text or transcript within 2.5s |
| persistent_text | 10 | Text on ≥60% of keyframes |
| safe_zones | 10 | All text boxes between 10% and 72% of the height |
| payoff_position | 10 | `payoff_t` ÷ duration within the format's range |
| cut_rate | 10 | Own cuts/min within the format's range |
| loudness | 10 | −14 ±1.5 LUFS and true peak ≤ −1 dBTP |
| resolution | 5 (+2 partial) | Source ≥ 1440p (1080p gets 2) |
| comment_trigger | 5 | `comment_prompt` set, or a "?" on screen |
| no_speedup | gate | Max speed ≤ 1 |

## Critic (short-critic agent, 0–100, independent; views every keyframe sheet of the render)
| Dimension | Weight | Question |
|---|---|---|
| Frame-0 hook | 25 | Would a stranger stop scrolling? Is the goal, question or oddity obvious on mute? |
| Mechanism clarity | 15 | Is the format's mechanism (quiz, comparison, counter, hidden frame, lyric arc…) instantly readable? |
| Payoff | 15 | Strong, clearly visible, landing late (not past 95%)? |
| Mute readability | 15 | Fully understandable without sound? |
| Pacing | 10 | No dead stretches; a change every 2–5s (or a deliberate one-take with scenery change)? |
| Visual quality | 10 | Sharp, well framed (subject not cut off), graded, no HUD/UI clutter? |
| Text craft | 5 | Short, legible, inside the safe zone, no emoji boxes? |
| Comment pull | 5 | Will people answer, pick a side or share their own? |

The critic returns: `{"score": N, "dims": {...}, "top_fixes": ["concrete spec change", ...], "verdict": "publish" | "revise"}`.

## Loop
- Combined = 0.5 × objective + 0.5 × critic.
- Ship at **≥ 85**, or after 3 rounds take the best version.
- Fix the biggest point-loss first. Never break a channel rule to gain points.

## After publishing (the real score)
Real metrics in `tracker.db` beat any pre-publish score. In weekly analytics reviews, check whether the combined score predicted performance. If it didn't, adjust the weights here and in score.py, and note it in `GamingChannel/LEARNINGS.md`.

## Thumbnail check (separate, 0–10; doesn't count toward the combined video score)
Judge it at phone-grid size (about 270 px wide). Ship at **≥ 8**.

| Points | Check |
|---|---|
| 3 | Reads in under 1 second at grid size: 2–3 big words, high contrast, outline |
| 2 | Promises what the video delivers (the same hook, game or comparison), with no bait |
| 2 | Clean picture: sharp hero frame, no HUD/minimap/menus/player names, text not covering the subject |
| 2 | Survives the crops: text and subject inside y 15–85% and away from the right ~6% (action rail) |
| 1 | Names or clearly shows the game (or both games, for a transition or comparison) |
