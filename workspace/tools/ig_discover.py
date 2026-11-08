#!/usr/bin/env python3
"""Instagram gaming Reels discovery — run this YOURSELF (it uses your Firefox Instagram session via gallery-dl).
Round 1: researched seed hashtags (<out_dir>/seeds_ig.txt). Round 2: top new hashtags mined from round-1 captions.
Creators: recent reels of the strongest owners. Then follower counts -> likes/followers outperformance. Last 6 months, videos only.
Slow on purpose (8-15s between requests) to keep your account safe; resumable (every request cached in <out_dir>/cache).
Writes candidates_ig.json + hashtags_ig.csv.  Run: .venv/bin/python ig_discover.py <out_dir>"""
import json, re, statistics as st, subprocess, sys
from datetime import datetime, timedelta
from pathlib import Path

GDL = str(Path(__file__).resolve().parents[1] / '.venv' / 'bin' / 'gallery-dl')
PY = str(Path(__file__).resolve().parents[1] / '.venv' / 'bin' / 'python')
TAGWRAP = str(Path(__file__).with_name('gdl_tag_tab.py'))   # hashtag pages: top/clips tab instead of 'recent'
TAB = None
SINCE = (datetime.now() - timedelta(days=183)).strftime('%Y-%m-%d')
out = Path(sys.argv[1]); cache = out / 'cache'; cache.mkdir(parents=True, exist_ok=True)
SEEDS = [l.strip().lstrip('#').lower() for l in (out / 'seeds_ig.txt').read_text().splitlines() if l.strip() and not l.startswith('//')]
GENERIC = {'reels', 'reel', 'viral', 'explore', 'explorepage', 'fyp', 'foryou', 'trending', 'instagood', 'reelsinstagram', 'instagram'}

def gdl(url, name, rng, tab=None):
    f = cache / f'{name}.json'
    if not f.exists():
        cmd = [PY, TAGWRAP] if tab else [GDL]
        r = subprocess.run(cmd + ['--cookies-from-browser', 'firefox', '--sleep-request', '8-15', '-j', '--range', rng, url],
                           capture_output=True, text=True, env={**__import__('os').environ, 'IG_TAG_TAB': tab or ''})
        f.write_text(r.stdout or '[]')
        if r.returncode: print(f'  ! {url}: {r.stderr.strip()[-200:]}', flush=True)
    try:
        return json.loads(f.read_text())
    except json.JSONDecodeError:
        return []

def videos(msgs, source):
    rows = []
    for m in msgs:
        if len(m) == 3 and m[0] == 3 and isinstance(m[2], dict) and m[2].get('extension') == 'mp4':
            d = m[2]
            if (d.get('date') or '')[:10] >= SINCE and d.get('num', 1) == 1:
                cap = d.get('description') or ''
                rows.append(dict(platform='instagram', id=d.get('post_shortcode'), url=d.get('post_url'), source=source,
                                 owner=d.get('username'), likes=d.get('likes') or 0, date=(d.get('date') or '')[:10], caption=cap[:300],
                                 tags=sorted({h.lower() for h in re.findall(r'#(\w+)', cap)}),
                                 audio=' - '.join(', '.join(map(str, x)) if isinstance(x, list) else str(x) for x in (d.get('audio_artist'), d.get('audio_title')) if x)))
    return rows

def scan(tags, pool, rnd):
    global TAB
    if TAB is None:   # pick the tab that actually returns reels: try "top", fall back to "clips"
        n = {tb: len(videos(gdl(f'https://www.instagram.com/explore/tags/{tags[0]}/', f'tag_{tb}_{tags[0]}', '1-45', tb), '')) for tb in ('top', 'clips')}
        TAB = max(n, key=n.get); print(f'hashtag tab check on #{tags[0]}: {n} -> using "{TAB}"', flush=True)
    for t in tags:
        for r in videos(gdl(f'https://www.instagram.com/explore/tags/{t}/', f'tag_{TAB}_{t}', '1-45', TAB), f'hashtag{rnd}:#{t}'):
            pool.setdefault(r['id'], r)
        print(f'  r{rnd} #{t}: {len(pool)} reels', flush=True)

def tag_table(rows, key):
    t = {}
    for r in rows:
        for h in r['tags']:
            t.setdefault(h, []).append(r[key])
    return sorted(((h, len(v), st.median(v)) for h, v in t.items() if h not in GENERIC), key=lambda x: -x[1] * x[2] ** 0.5)

def followers(user):
    for m in gdl(f'https://www.instagram.com/{user}/info/', f'info_{user}', '1'):
        d = m[-1] if isinstance(m[-1], dict) else {}
        for k in ('follower_count', 'followers_count'):
            if d.get(k): return int(d[k])
        if isinstance(d.get('edge_followed_by'), dict): return int(d['edge_followed_by'].get('count', 0))
    return None

pool = {}
scan(SEEDS, pool, 1)
top = sorted(pool.values(), key=lambda r: -r['likes'])[:300]          # mine hashtags from round-1 winners
new = [h for h, n, _ in tag_table(top, 'likes') if h not in SEEDS and n >= 3][:15]
print('round 2 hashtags mined from round-1 winners:', ' '.join('#' + h for h in new), flush=True)
scan(new, pool, 2)
best = {}
for r in pool.values(): best[r['owner']] = max(best.get(r['owner'], 0), r['likes'])
for u in sorted(best, key=best.get, reverse=True)[:20]:
    for r in videos(gdl(f'https://www.instagram.com/{u}/reels/', f'reels_{u}', '1-30'), 'creator'):
        pool.setdefault(r['id'], r)
    print(f'  creator @{u}: {len(pool)} reels', flush=True)
cands = sorted(pool.values(), key=lambda r: -r['likes'])[:250]
owners = sorted({r['owner'] for r in cands})
print(f'follower counts for {len(owners)} owners (slow)...', flush=True)
fol = {u: followers(u) for u in owners}
for r in cands:
    r['followers'] = fol.get(r['owner'])
    r['outperf'] = round(r['likes'] / r['followers'], 3) if r['followers'] else None
cands.sort(key=lambda r: -(r['outperf'] or 0))
(out / 'candidates_ig.json').write_text(json.dumps(cands, indent=1, ensure_ascii=False))
scored = [r for r in cands if r['outperf'] is not None]
with open(out / 'hashtags_ig.csv', 'w') as f:
    f.write('hashtag,viral_reels,median_likes_per_follower,seed\n')
    for h, n, m in tag_table(scored, 'outperf')[:150]:
        f.write(f'#{h},{n},{m:.3f},{h in SEEDS}\n')
print(f"done: {len(cands)} candidates ({len(scored)} with follower counts) -> candidates_ig.json, hashtags_ig.csv")
