#!/usr/bin/env python3
"""Join review.md headers + summary.json for the top-100 gaming Shorts -> top100.csv + group stats.
perf = outperformance (YT views/subs, IG likes/followers) / that platform's median outperformance  (1.0 = typical top-100 entry).
Run: python3 aggregate_top100.py <research/top100>"""
import csv, json, re, statistics as st, sys
from pathlib import Path

root = Path(sys.argv[1])
KEYS = ['platform', 'game', 'format', 'hook_type', 'hook_text', 'hook_audio', 'facecam', 'voiceover', 'music', 'text_layer',
        'own_footage', 'real_cuts_per_min', 'payoff_at_pct', 'loop', 'comment_trigger', 'non_gaming']
rows = []
for f in sorted(root.glob('analysis/*/*/summary.json')):
    d, rv = f.parent, f.parent / 'review.md'
    if not rv.exists():
        continue
    s, h = json.loads(f.read_text()), {}
    for line in rv.read_text().splitlines()[:40]:
        k, _, v = line.partition(':'); k = k.strip().strip('*`- ')
        if k in KEYS and k not in h:
            h[k] = v.strip().strip('"*` ')
    first = lambda k: (h.get(k, '').split() or ['?'])[0].split(':')[0].strip('(,;').lower()
    num = lambda k: (lambda m: float(m[0]) if m else None)(re.findall(r'[\d.]+', h.get(k, '')))
    rows.append(dict(id=d.name, platform=d.parent.name, creator=s.get('creator'), game=h.get('game', ''), outperf=s.get('outperf'),
                     audience=s.get('audience'), views=s.get('views'), likes=s.get('likes'), comments=s.get('comments'),
                     duration=s['duration'], wpm=s['speech']['wpm'], keyframes_per_s=round(len(s['keyframes']) / s['duration'], 2),
                     detected_cuts_per_min=s['cuts_per_min'], luma=s['luma_mean'], sat=s['sat_mean'],
                     **{k: first(k) for k in ['format', 'hook_type', 'facecam', 'voiceover', 'music', 'text_layer', 'own_footage',
                                               'loop', 'comment_trigger', 'non_gaming']},
                     real_cuts_per_min=num('real_cuts_per_min'), payoff_at_pct=num('payoff_at_pct'),
                     hook_text=h.get('hook_text', ''), hook_audio=h.get('hook_audio', ''), source=s.get('source')))
for p in {r['platform'] for r in rows}:
    med = st.median(r['outperf'] for r in rows if r['platform'] == p and r['outperf'])
    for r in rows:
        if r['platform'] == p: r['perf'] = round((r['outperf'] or 0) / med, 2)
with open(root / 'top100.csv', 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def bucket(v, cuts):
    if v is None: return 'n/a'
    for lo, hi in zip([0] + cuts, cuts):
        if v < hi: return f'{lo}-{hi}'
    return f'>={cuts[-1]}'

def group(name, fn, data=rows):
    g = {}
    for r in data: g.setdefault(fn(r), []).append(r)
    print(f'\n== {name}  (n | share% | median perf | median len s)')
    for k, v in sorted(g.items(), key=lambda kv: -len(kv[1])):
        print(f'  {str(k):26} {len(v):3} | {100 * len(v) / len(data):4.0f}% | {st.median(x["perf"] for x in v):5.2f} | {st.median(x["duration"] for x in v):5.1f}')

gaming = [r for r in rows if r['non_gaming'] != 'yes']
print(f'{len(rows)} shorts ({sum(r["platform"] == "youtube" for r in rows)} YT / {sum(r["platform"] == "instagram" for r in rows)} IG); '
      f'{len(rows) - len(gaming)} flagged non-gaming (excluded below)')
for k in ['platform', 'format', 'hook_type', 'facecam', 'voiceover', 'music', 'text_layer', 'own_footage', 'loop', 'comment_trigger']:
    group(k, lambda r, k=k: r[k], gaming)
group('length', lambda r: bucket(r['duration'], [10, 20, 30, 45, 60]), gaming)
group('real cuts/min', lambda r: bucket(r['real_cuts_per_min'], [5, 15, 30, 60]), gaming)
group('payoff at %', lambda r: bucket(r['payoff_at_pct'], [30, 60, 80, 95]), gaming)
group('speech wpm', lambda r: bucket(r['wpm'], [1, 100, 180]), gaming)
