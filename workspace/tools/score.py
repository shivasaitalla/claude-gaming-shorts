#!/usr/bin/env python3
"""Objective pre-publish score (0-100) for a render, using the same every-frame analysis we ran on 162 researched Shorts.
Writes <render>.review/ (keyframe sheets, OCR, transcript for the short-critic agent) and <render>.score.json.
Run: .venv/bin/python tools/score.py projects/<slug>/spec.json projects/<slug>/renders/v1.mp4"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import analyze  # noqa: E402

FF = '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
# per-format targets (mirrors gaming-shorts-playbook FORMATS.md): length s, own cuts/min, payoff position
TARGETS = {'real-or-game': ((10, 20), (0, 40), (0.65, 0.9)), 'then-vs-now': ((8, 18), (0, 20), (0.6, 0.95)),
           'attempt-counter': ((15, 35), (0, 40), (0.7, 0.92)), 'pause-challenge': ((2, 8), (0, 200), None),
           'lyric-mood-ride': ((20, 60), (0, 6), (0.7, 0.9)), 'meme-to-grief': ((10, 30), (0, 200), (0.6, 0.9)),
           'last-days': ((15, 35), (10, 40), (0.75, 0.95)), 'countdown-pov': ((6, 12), (0, 10), None),
           'physics-glitch': ((5, 18), (0, 10), (0.4, 0.95))}
DEFAULT = ((10, 20), (0, 30), (0.7, 0.95))

def score(spec_path, render):
    spec, render = json.loads(Path(spec_path).read_text()), Path(render).resolve()
    meta = json.loads(render.with_suffix('.json').read_text())
    (lo, hi), (clo, chi), pay = TARGETS.get(spec.get('format'), DEFAULT)
    rdir = render.with_suffix('.review')
    with tempfile.TemporaryDirectory() as td:   # analyse just this render (same pipeline as the research)
        (Path(td) / render.name).symlink_to(render)
        (Path(td) / f'{render.stem}.info.json').write_text('{}')   # analyze.py expects a metadata file
        analyze.main(Path(td), rdir)
    subprocess.run([sys.executable, Path(__file__).with_name('digest.py'), rdir], capture_output=True)   # digest.md for the critic
    s = json.loads((rdir / render.stem / 'summary.json').read_text())
    dur, kfs, words = s['duration'], s['keyframes'], s['words']
    early = ' '.join(t for k in kfs if k['t'] <= 2.5 for t, _, _ in k['ocr']).lower() + ' ' + ' '.join(w for w, a, _ in words if a <= 2.5).lower()
    meas = subprocess.run([FF, '-hide_banner', '-nostats', '-i', render, '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    summ = meas.split('Summary:')[-1]
    lufs = float(re.search(r'I:\s+(-?[\d.]+) LUFS', summ)[1]); tp = float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', summ)[1])
    # safe zones apply to OUR burned-in text only; in-game signs/billboards OCR'd from the footage don't count
    ours = {w for x in spec.get('text', []) + spec.get('voice', []) for w in re.findall(r'\w{3,}', x['text'].lower())}
    boxes = [(y, h) for k in kfs for t, y, h in k['ocr'] if ours & set(re.findall(r'\w{3,}', t.lower()))]
    cuts_min = len(meta['cuts']) / dur * 60
    game = [w for w in re.findall(r'\w+', (spec.get('game') or '').lower()) if len(w) > 2]
    checks = [
        ('length', 15, lo <= dur <= hi, f'length {dur:.1f}s; target {lo}-{hi}s for {spec.get("format")}'),
        ('hook_text_frame0', 15, any(k['ocr'] for k in kfs if k['t'] <= 1.0), 'no readable text in the first second: add a hook/title (mute viewers decide in frame 0)'),
        ('game_named_early', 10, bool(game) and any(g in early for g in game), f'name the game ({spec.get("game")}) in text or audio within 2.5s (topic mapping + search)'),
        ('persistent_text', 10, sum(bool(k['ocr']) for k in kfs) / max(1, len(kfs)) >= 0.6, 'keep a title/label/counter on screen for >=60% of runtime'),
        ('safe_zones', 10, all(0.10 <= y and y + h <= 0.72 for y, h in boxes), 'text outside the safe zone (keep between 10% and 72% of height)'),
        ('payoff_position', 10, pay is None or (meta['payoff_t'] is not None and pay[0] <= meta['payoff_t'] / dur <= pay[1]),
         f'payoff at {(meta["payoff_t"] or 0) / dur:.0%} of runtime; target {pay}' if pay else ''),
        ('cut_rate', 10, clo <= cuts_min <= chi, f'{cuts_min:.0f} cuts/min; target {clo}-{chi}'),
        ('loudness', 10, abs(lufs + 14) <= 1.5 and tp <= -1.0, f'{lufs:.1f} LUFS / {tp:.1f} dBTP; target -14 / <= -1'),
        ('resolution', 5, meta['min_source_height'] >= 1440, f'source is {meta["min_source_height"]}p: 9:16 crop is upscaled (record 2160p)'),
        ('comment_trigger', 5, bool(spec.get('comment_prompt')) or any('?' in t for k in kfs for t, _, _ in k['ocr']), 'no comment trigger (question / pick-one / contrarian line)'),
        ('no_speedup', 0, meta['max_speed'] <= 1, 'gameplay sped up: channel rule violated'),
    ]
    total = sum(p for _, p, ok, _ in checks if ok) + (2 if meta['min_source_height'] >= 1080 and meta['min_source_height'] < 1440 else 0)
    out = dict(render=str(render), objective=total, lufs=lufs, true_peak=tp, duration=dur, cuts_per_min=round(cuts_min, 1),
               passed=[n for n, _, ok, _ in checks if ok], fixes=[msg for n, _, ok, msg in checks if not ok and msg],
               review_dir=str(rdir / render.stem), sheets=sorted(str(p) for p in (rdir / render.stem).glob('sheet_*.jpg')))
    render.with_suffix('.score.json').write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('objective', 'passed', 'fixes')}, indent=1))
    return out

if __name__ == '__main__':
    score(sys.argv[1], sys.argv[2])
