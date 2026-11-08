#!/usr/bin/env python3
"""Compact per-reel digest for visual reviewers (keeps agent input small): metadata, metrics, phrase-level transcript,
deduplicated on-screen text with first-seen times. Run: python3 digest.py <analysis_dir>  -> writes <reel>/digest.md"""
import json, sys
from pathlib import Path

def phrases(words, gap=0.6, maxw=12):
    out, cur = [], []
    for w in words:
        if cur and (w[1] - cur[-1][2] > gap or len(cur) >= maxw):
            out.append(cur); cur = []
        cur.append(w)
    return out + ([cur] if cur else [])

for d in sorted(Path(sys.argv[1]).iterdir()):
    f = d / 'summary.json'
    if not f.exists():
        continue
    s = json.loads(f.read_text())
    seen, text = {}, []
    for k in s['keyframes']:
        for t, y, _ in k['ocr']:
            key = t.strip().lower()
            if len(key) > 1 and key not in seen:
                seen[key] = k['t']; text.append(f"- {k['t']:5.1f}s  y={y:.2f}  {t}")
    sp = s['speech']
    md = [f"# {s['id']}",
          f"url: {s.get('url')} | date: {s.get('date')} | likes: {s.get('likes')} | comments: {s.get('comments')} | audio track: {s.get('audio')}",
          f"caption: {(s.get('caption') or '').strip()[:400]}",
          f"duration {s['duration']}s, {s['frames']} frames @ {s['fps']}fps | detected cuts {len(s['cuts'])} ({s['cuts_per_min']}/min; includes edits inside "
          f"shown clips + graphic pop-ins) at: {s['cuts']}",
          f"shot length mean/median/max {s['shot_len']} | luma {s['luma_mean']} sat {s['sat_mean']} | motion/sec {s['motion_per_sec']}",
          f"speech: first word {sp['first_word']}s, {sp['words']} words, {sp['wpm']} wpm, longest pause {sp['longest_pause']}s",
          f"keyframes: {len(s['keyframes'])} in {(len(s['keyframes']) + 11) // 12} sheets (6x2 tiles, row-major, timestamp on each tile)",
          "\n## Transcript (phrases)"] + \
         [f"- {p[0][1]:5.1f}-{p[-1][2]:5.1f}s  {' '.join(w[0] for w in p)}" for p in phrases(s['words'])] + \
         ["\n## On-screen text (OCR, first seen; y = 0 top .. 1 bottom)"] + text
    (d / 'digest.md').write_text('\n'.join(md) + '\n')
    print(d.name, len('\n'.join(md)), 'chars')
