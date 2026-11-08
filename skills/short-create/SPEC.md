# Render spec (`projects/<slug>/spec.json`) for `tools/render.py`
Paths are relative to the project folder (e.g. `raw/clip.mp4`, `../../footage/<game>/x.webm`). Output is 1080×1920 at 30fps.

```jsonc
{
  "format": "then-vs-now",            // one of the 9 slugs (drives score targets)
  "game": "Red Dead Redemption 2",    // named-early check
  "grade": "cinematic",               // none | natural | cinematic | punchy | bw | bloom
  "uhd": true,                        // also write the _2160x3840 file for YouTube
  "payoff_t": {"seg": 2, "off": 1.0}, // when the main payoff lands (seconds, or segment + offset)
  "comment_prompt": "Which looks better?",
  "segments": [
    // single-frame video segment; x = horizontal focus 0 (left) .. 1 (right), or [x0, x1] for an eased pan
    {"src": "raw/a.mp4", "start": 12.0, "end": 15.0, "x": 0.4, "speed": 1, "lift": 1.1, "zoom": [1.0, 1.06],
     "flash": false, "grade": "bw", "label": "ROUND 1", "label_pos": "lower", "counter": "ATTEMPT 3", "mute": false},
    // still image (real photo, AI image, screenshot): needs "duration"; x pans the cover crop
    {"src": "raw/real.jpg", "duration": 2.5, "x": 0.5, "zoom": [1.0, 1.08], "label": "A"},
    // split screen: top + bottom halves (1080x960 each), both trimmed to "duration" (or the top's length)
    {"top": {"src": "raw/old.mp4", "start": 3, "end": 7, "x": 0.5, "label": "GTA V (2013)"},
     "bottom": {"src": "raw/new.mp4", "start": 10, "end": 14, "x": 0.5, "label": "GTA VI (2026)"}, "duration": 4}
  ],
  "text": [
    // t / end: seconds, or {"seg": i, "off": s}. No end = until the video ends. pop defaults on for Hook/Counter/Big
    {"t": 0, "style": "Title", "text": "Then vs Now\\NRDR2"},
    {"t": 1.37, "end": 1.44, "style": "Hidden", "pos": "center", "text": "YOU FOUND IT!"},
    {"t": {"seg": 3, "off": 0}, "end": {"seg": 3, "off": 2}, "style": "Lyric", "pos": "center", "text": "this love"}
  ],
  "voice": [{"t": 0.15, "text": "Ghost of Tsushima is six years old.", "voice": "af_heart", "captions": true}],
  "audio": {
    "bed": "segments",                        // "segments" = each segment's own game audio (speed-matched); or {"src","start","gain"}; or null
    "music": {"src": "raw/licensed.mp3", "start": 0, "gain": -6},   // only music you hold rights to; trending songs go in-app
    "sfx": [{"name": "riser", "t": {"seg": 2, "off": -1.8}, "gain": -12}, {"name": "reveal", "t": 9.5}]
  }
}
```

**Text styles:**

| Style | Use |
|---|---|
| `Hook` | Big top hook, pops in |
| `Title` | Persistent top title |
| `Cap` | Word-by-word captions, lower middle |
| `Label` | Boxed chip, centred (use `pos`) |
| `Counter` | Gold, big, upper |
| `Lyric` | Soft serif |
| `Big` | Huge centre kinetic text |
| `Hidden` | Red box, for 2-frame reveals |

`pos`: `top_half`, `bottom_half`, `center`, `lower`. `\\N` makes a line break. All styles sit inside the safe zone.

**SFX names:** `whoosh`, `wind`, `air`, `riser`, `riser_long`, `reveal`, `boom`, `impact`, `hit`, `slash`, `metal`, `deep_boom`, `heartbeat` (mapped in `render.py`; files in `library/sfx`).

**Hard rules enforced:** `speed` ≤ 1 (assertion); loudness normalised to −14 LUFS / −2 dBTP.
`render.py` writes `renders/vN.json` meta (duration, cuts, payoff_t, min_source_height, max_speed), which `score.py` reads.

## Thumbnail (`thumb.json`)
Made by `tools/thumbnail.py` for every render (`renders/vN_thumbnail.jpg`, 1080×1920 JPG, under 2 MB). The tool reuses the renderer's crop, letterbox and grade chain, so frame keys work as they do in segments (`src`, `x`, `inset`, `grade`, `lift`, plus `t` = the source time of the hero frame and `zoom` = a centred punch-in).

```jsonc
{
  "render": "renders/v4.mp4",
  "grade": "cinematic",
  // ONE hero frame...
  "frame": {"src": "../../footage/<game>/x.webm", "t": 211.9, "x": 0.49, "lift": 1.1},
  // ...or a split: two 1080x960 halves (before/after, then/now). Halves crop wider than the video, so zoom ~1.4 keeps edge HUD out.
  "top":    {"src": "../../footage/<game>/x.webm", "t": 108.6, "x": 0.5, "zoom": 1.45, "grade": "punchy"},
  "bottom": {"src": "../../footage/<sequel>/trailer.mp4", "t": 55.0, "x": 0.5, "inset": 0.0556, "grade": "none"},
  "text": [{"text": "I QUIT GTA", "y": 0.27, "size": 175, "color": "white"},     // white | yellow | red
           {"text": "NOV 19:", "y": 0.60, "size": 165, "color": "yellow"}],
  "out": "renders/thumbnail.jpg"   // default output; the CLI's 2nd argument overrides it (renders/vN_thumbnail.jpg)
}
```
**Asserted:**
- 1–3 lines, ≤ 4 words per line.
- No emoji.
- Every line at y 0.15–0.85, inside the 4:5 and 3:4 grid crops.
- Output under 2 MB (the YouTube limit).
