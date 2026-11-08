# The 9 chosen formats

For each format:
- **Proof:** outperformance from our research (views ÷ subs on YouTube, likes ÷ followers on Instagram).
- **Capture brief:** exactly what the user must record.
- **Recipe:** how to build the render spec. Schema is in `../short-create/SPEC.md` (relative to this skill's base directory).
- **Targets:** what `score.py` checks.

Shared capture settings for every format:
- PS5 Settings → Captures → Video Clip Format: **2160p**, mic off.
- HUD off, trophy notifications off (or "Do Not Disturb").
- Use Photo Mode for clean camera moves where the game allows it.
- Export via **USB**, never the PS App.
- Note timestamps of good moments as you play.

---

## 1. `real-or-game`: "Real or game?" (extensions: "AI or game?", "Remaster or original?")
- **Why:** a quiz with visible options keeps viewers to the answer.
  - McKeaveney's "which video sold more?" was his #2 reel (6.1× his typical).
  - "Game vs reality" Shorts hit 2,120–3,972×.
  - Viewers commit to a guess in the comments.
- **Capture:**
  - 3–5 photoreal vistas or details (landscape, water, faces, weather), each a 3–5s locked or slow shot.
  - Plus matching **real photos you own or that are licensed** (Unsplash/Pexels-style, or your own), **or AI images you generate**.
  - Keep framing and colour similar so the guess is genuinely hard.
- **Recipe:**
  - **Rounds:** 2–4 rounds of A/B, as a split screen or two sequential shots labelled `A` / `B`.
  - **Title:** "REAL or GAME?" (persistent, plus the game name).
  - **Lock-in:** a tick or ✓ label reveal per round, ~0.5s after a beat.
  - **Final reveal:** at ~75%, with a `reveal` SFX.
  - **Comment trigger:** "Comment your score /4".
  - **Bed:** segments or a soft ambient bed.
- **Targets:** 10–20s; payoff 0.65–0.9; comment prompt.
- **Title template:** "Real or {game}? Only 1 in 10 get all 4 right" · **Hashtags:** #{game} #realorgame #gaming #photorealistic #ps5

## 2. `then-vs-now`: "Then vs Now"
- **Why:**
  - Old-vs-new and generation comparisons: Wolverine 2009 vs 2026, OoT vs BotW.
  - RDR2 1899 vs 1907 split: 9,094×.
  - Instant to read, and it drives "which is better" comments.
- **Capture:**
  - The **same place, action or character** in both games or versions: same camera angle, same time of day if possible, 4–6s each.
  - Also a "detail" pair (water, hair, explosion, rain).
- **Recipe:**
  - **Layout:** a `split` segment (top = then, bottom = now) with labels `{game} {year}`, synced.
  - **Pairs:** 1–3 pairs; the best pair last.
  - **Comment trigger:** a still hold with "Which looks better? Then or now?"
  - **Optional SFX:** `whoosh` between pairs.
- **Targets:** 8–18s; ≤20 cuts/min; payoff 0.6–0.95.
- **Title:** "{game A} vs {game B}: {N} years apart" · **Hashtags:** #{gameA} #{gameB} #thenvsnow #gamingcomparison #ps5

## 3. `attempt-counter`: hardest-difficulty boss / skill attempts
- **Why:**
  - Readable goal plus tension: the GoT bamboo-strike counter got 165×; "fastest clear" 8,015×; Warzone bullet-hole shot 19,141×.
  - Challenge-goal hooks had the highest median perf (4.5) in the top 100.
- **Capture:**
  - **Record every attempt continuously,** including the failures.
  - Set the difficulty in the menu on camera (proof).
  - Keep the boss name or health bar visible (HUD on is fine here).
  - 5–15 attempts total.
- **Recipe:**
  - **Hook (title):** "{boss} on {difficulty}: no damage?"
  - **Segments:** fails as 1–2s cuts at the moment of death, each with `counter: "ATTEMPT N"`.
  - **Success:** the final attempt plays longer, with the last hit at 0.5× slow-mo; payoff at ~85%.
  - **SFX:** `hit` on each fail.
  - **Bed:** the segments' own game audio.
- **Targets:** 15–35s; payoff 0.7–0.92.
- **Title:** "{boss} on {difficulty}. Attempt {N}" · **Hashtags:** #{game} #{boss} #bossfight #{difficulty} #ps5

## 4. `pause-challenge`: "Only 1% can pause at the right time"
- **Why:**
  - McKeaveney's hero asset (18.7M views; 11s average watch on a 2s video). It is a re-skin of a sim-racing gameplay reel.
  - Loops drive rewatches.
- **Capture:** 2–5s of fast, beautiful motion: a sword flurry, lightning, a horse gallop, a car drift.
- **Recipe:**
  - One segment.
  - **Title (persistent):** "Only 1% can pause {game} at the right time!"
  - **Hidden frame:** 2 frames (0.067s) with a `Hidden` reward text ("YOU FOUND IT! Comment {WORD}").
  - **Fakes:** 2–3 near-miss `Hidden` texts ("1 frame off…", "SOOO CLOSE").
  - **SFX:** `deep_boom` on the visual peak.
  - **Comment prompt:** the {WORD}.
  - Tested: `projects/test-pause` (objective 97).
- **Targets:** 2–8s.
- **Title:** "Only 1% can pause this at the right time" · **Hashtags:** #{game} #pausechallenge #gaming #ps5

## 5. `lyric-mood-ride`: lyric mood ride
- **Why:**
  - The RDR2 Arthur ride with "I Think They Call This Love" got 55K likes on a 50K-follower page.
  - Emotion plus a beloved character is the wrapper that makes beauty work.
- **Capture:**
  - One **uncut 30–60s ride, walk or flight** at golden hour, fog or rain.
  - Camera behind the character, steady, with scenery changing every 2–3s.
  - Start and end on similar framing so it loops.
- **Recipe:**
  - One segment.
  - **Song:** pick a trending emotional song in the **app's music library** at upload. Export with game audio only (bed `segments`, gain lowered).
  - **Lyric captions:** add `Lyric`-style text events from the chosen song's lyric timing. The user supplies the song and lines; time them to the song.
  - **Peak lyric:** at ~80%.
  - **Hook:** the first lyric line or a one-line title.
  - **Grade:** cinematic.
- **Targets:** 20–60s; ≤6 cuts/min; payoff 0.7–0.9.
- **Hashtags:** #{game} #{character} #gamingedit #cinematic #ps5

## 6. `meme-to-grief`: meme turned into grief
- **Why:** RDR2's "worst she can say is no" became Mary's breakup letter: 621×. Humour → heartbreak pulls comments and shares.
- **Capture:**
  - The emotional in-game scene (a letter, a death, a goodbye) with the dialogue.
  - Plus 4–6 short establishing shots of the character.
- **Recipe:**
  - **Opening:** big word-by-word meme text (`Big`) over quick character shots. This format allows fast cuts.
  - **Turn:** hard cut to the scene with the in-game dialogue (bed `segments`), captioned.
  - **End:** a long hold (sunrise, empty road).
  - **Payoff (the turn):** at ~60–70%.
- **Targets:** 10–30s; payoff 0.6–0.9.
- **Hashtags:** #{game} #{character} #sad #gaming #ps5

## 7. `last-days`: "Last days of {place} – Part N"
- **Why:**
  - GTA V "Last Days of Los Santos – Part I" got 43× by riding GTA VI hype.
  - Nostalgia + series = follows.
- **Capture:** 10–15 landmark shots, 2–3s each (drive-bys, skyline, sunsets), for a game whose sequel is about to launch.
- **Recipe:**
  - A segment every ~2s.
  - **Title:** "Last days of {place} – Part {N}" (persistent).
  - **Speed:** gentle 0.8–1× only.
  - **Song:** in-app at upload.
  - **Ending:** the best landmark held.
  - **Transition variant (old game → sequel on the music drop):** put the **drop/transition at ~10s** (about 5 bars of the old game). The sequel gets the longer second half. The payoff is the final reveal (release date), held at the end. A 17s build lost the owner's approval (2026-11-08).
- **Targets:** 15–35s; 10–40 cuts/min; payoff 0.75–0.95.
- **Title:** "Last days of {place} before {sequel} – Part {N}" · **Hashtags:** #{game} #{sequel} #nostalgia #gaming

## 8. `countdown-pov`: countdown relatable POV
- **Why:** "Me & my PS5 on November 19th" got 29× (a 679-follower account) and a 1.3% comment rate. It's relatable, timely and loops.
- **Capture:** a **phone video of your TV** showing the store page or countdown for an upcoming game (the live timer is the proof), or a launch-day moment. 6–10s, single take.
- **Recipe:**
  - One segment (phone footage).
  - **Meme text:** e.g. "Me & my PS5 on {date}".
  - No third-party meme overlays.
  - **Comment trigger:** "Drop a 🔥 if you're ready", in the caption only.
- **Targets:** 6–12s.
- **Hashtags:** #{game} #{game}hype #ps5 #gaming

## 9. `physics-glitch`: physics or glitch moments
- **Why:**
  - Absurd crossovers and glitches read in any language: GTA SA "Hulk at the barber" 212×, Spider-Man "wrong mask" 4,215×.
  - Deadpan one-joke memes run 6–12s.
- **Capture:**
  - Keep the PS5 "save last 15 minutes" habit; when something absurd happens, save it.
  - Trim to 5–15s with the setup visible.
- **Recipe:**
  - One segment.
  - **Deadpan line:** a one-line caption on top ("POV: the physics engine had a long day").
  - **SFX:** optional `deep_boom` on the punchline.
  - **Payoff:** wherever it naturally lands (0.4–0.95).
- **Targets:** 5–18s; ≤10 cuts/min.
- **Hashtags:** #{game} #gamingfails #funnygaming #glitch

---

## Backlog formats (paused for now; high effort)
- **Curiosity/detail:**
  - "Devs thought of this" hidden detail (RDR2 robot 9,094×)
  - easter-egg trigger
  - NPC routine
  - "Did you know?" fact (#gamingfacts 206×)
  - sound-design secrets
  - follow-the-object reveal
- **Other ideas:**
  - game vs movie (2,392×)
  - same character across games (2,514×)
  - ranking with an empty slot (2,103×)
  - "Did a game ever make you cry?" (104×)
  - contrarian opener (177×)
  - enemy's-eye POV (122×)
  - dramatic-irony scene
  - wallpaper pick
  - utility lists
