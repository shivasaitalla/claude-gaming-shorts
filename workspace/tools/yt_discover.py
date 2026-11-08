#!/usr/bin/env python3
"""YouTube gaming Shorts discovery via the official Data API v3 (key in tools/.yt_api_key).
Pool 1 (hashtags): Gaming-category short videos per query, sorted by views, last 6 months.
Pool 2 (creators): recent uploads of the strongest channels found in pool 1.
Every candidate: confirmed Short (/shorts/<id> resolves), <=180s, with views/subscribers outperformance.
Run: python3 -I yt_discover.py <out.json>   (~4-5K of the 10K daily quota units)"""
import json, re, sys, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

KEY = (Path(__file__).resolve().parents[1] / 'config' / 'yt_api_key').read_text().strip()
SINCE = (datetime.now(timezone.utc) - timedelta(days=183)).strftime('%Y-%m-%dT%H:%M:%SZ')
OUT = Path(sys.argv[1]).parent
SEEDS = [l.strip() for l in (OUT / 'seeds_yt.txt').read_text().splitlines() if l.strip() and not l.startswith('//')]   # researched seeds
ROUND2 = 15   # new hashtags mined from round-1 winners

CACHE = OUT / 'cache_yt'; CACHE.mkdir(exist_ok=True)

def api(ep, **p):   # every response cached on disk (quota is 10K units/day; a search costs 100)
    import hashlib
    f = CACHE / f"{ep}_{hashlib.md5(urllib.parse.urlencode(sorted(p.items())).encode()).hexdigest()[:12]}.json"
    if f.exists():
        return json.loads(f.read_text())
    p['key'] = KEY
    with urllib.request.urlopen(f'https://www.googleapis.com/youtube/v3/{ep}?{urllib.parse.urlencode(p)}', timeout=30) as r:
        d = json.load(r)
    f.write_text(json.dumps(d))
    return d

def chunks(xs, n=50):
    return [xs[i:i + n] for i in range(0, len(xs), n)]

def secs(iso):
    m = re.fullmatch(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', iso or '')
    if not m:
        return 10 ** 6   # P0D (live/premiere) or day-long formats -> never a Short
    h, mi, s = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + s

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k): return None

SHORTS = OUT / 'cache_yt' / 'shorts_check.json'
_sc = json.loads(SHORTS.read_text()) if SHORTS.exists() else {}

def is_short(vid):   # /shorts/<id> answers 200 for Shorts and redirects to /watch for normal videos
    import time
    if vid not in _sc:
        for wait in (0, 2, 5, 15):   # throttled + retried: youtube.com resets bursts of HEAD requests
            time.sleep(wait or 0.4)
            try:
                _sc[vid] = urllib.request.build_opener(NoRedirect).open(
                    urllib.request.Request(f'https://www.youtube.com/shorts/{vid}', method='HEAD'), timeout=15).status == 200
                break
            except urllib.error.HTTPError:
                _sc[vid] = False; break
            except (urllib.error.URLError, ConnectionError, TimeoutError):
                continue
        SHORTS.write_text(json.dumps(_sc))
    return _sc.get(vid, False)

def details(ids):
    vids, chans = {}, {}
    for c in chunks(list(ids)):
        for v in api('videos', part='snippet,statistics,contentDetails', id=','.join(c))['items']:
            vids[v['id']] = v
    for c in chunks(list({v['snippet']['channelId'] for v in vids.values()})):
        for ch in api('channels', part='snippet,statistics,contentDetails', id=','.join(c))['items']:
            chans[ch['id']] = ch
    return vids, chans

def rows(vids, chans, source):
    out = []
    for v in vids.values():
        ch, st = chans.get(v['snippet']['channelId'], {}), v.get('statistics', {})
        subs = int(ch.get('statistics', {}).get('subscriberCount', 0) or 0)
        dur, views = secs(v['contentDetails']['duration']), int(st.get('viewCount', 0))
        if dur > 180 or v['snippet']['publishedAt'] < SINCE or subs < 100 or views < 100_000:
            continue
        out.append(dict(platform='youtube', id=v['id'], url=f'https://www.youtube.com/shorts/{v["id"]}', source=source,
                        title=v['snippet']['title'], channel=v['snippet']['channelTitle'], channel_id=v['snippet']['channelId'],
                        subs=subs, views=views, likes=int(st.get('likeCount', 0)), comments=int(st.get('commentCount', 0)),
                        duration=dur, published=v['snippet']['publishedAt'][:10], tags=v['snippet'].get('tags', [])[:15],
                        outperf=round(views / subs, 2)))
    return out

def hashtags(v):
    sn = v['snippet']; text = f"{sn['title']} {sn.get('description', '')} " + ' '.join('#' + t.replace(' ', '') for t in sn.get('tags', []))
    return {h.lower() for h in re.findall(r'#\w+', text)}

def search(queries, found, rnd):
    for q in queries:   # 1 page (top 50 by views) per query keeps both rounds inside the daily quota
        try:
            items = api('search', part='id', type='video', q=q, videoCategoryId=20, videoDuration='short', order='viewCount',
                        publishedAfter=SINCE[:10] + 'T00:00:00Z', maxResults=50)['items']
        except urllib.error.HTTPError as e:
            print(f'  ! search stopped at {q}: HTTP {e.code} (quota?) - continuing with what we have', flush=True); break
        for it in items:
            found.setdefault(it['id']['videoId'], f'hashtag{rnd}:{q}')
        print(f'  r{rnd} {q}: {len(found)} ids', flush=True)

def tag_table(pool, vids):
    import statistics as st
    t = {}
    for r in pool:
        for h in hashtags(vids[r['id']]):
            t.setdefault(h, []).append(r)
    return sorted(((h, len(rs), st.median(x['outperf'] for x in rs), sum(x['views'] for x in rs)) for h, rs in t.items()),
                  key=lambda x: -x[1] * x[2] ** 0.5)

if __name__ == '__main__':
    found, allv, allc = {}, {}, {}
    search(SEEDS, found, 1)
    vids, chans = details(found); allv |= vids; allc |= chans
    pool = rows(vids, chans, 'hashtag')
    seen = {q.lower() for q in SEEDS}
    new = [h for h, n, m, v in tag_table(pool, allv) if h not in seen and n >= 2 and h not in ('#shorts', '#short', '#viral', '#fyp')][:ROUND2]
    print('round 2 hashtags mined from round-1 winners:', ' '.join(new), flush=True)
    f2 = {}
    search(new, f2, 2)
    v2, c2 = details(set(f2) - set(found)); allv |= v2; allc |= c2
    pool += rows(v2, c2, 'hashtag')
    found |= f2
    for r in pool: r['source'] = found[r['id']]
    vids, chans = allv, allc
    # pool 2: creators = top 40 channels by best outperforming hashtag hit; scan their last ~100 uploads
    best = {}
    for r in pool: best[r['channel_id']] = max(best.get(r['channel_id'], 0), r['views'])
    creators = sorted(best, key=best.get, reverse=True)[:40]
    up_ids = set()
    for cid in creators:
        pl, tok = chans[cid]['contentDetails']['relatedPlaylists']['uploads'], None
        for _ in range(2):
            r = api('playlistItems', part='contentDetails', playlistId=pl, maxResults=50, **({'pageToken': tok} if tok else {}))
            up_ids |= {i['contentDetails']['videoId'] for i in r['items'] if i['contentDetails'].get('videoPublishedAt', '') >= SINCE}
            tok = r.get('nextPageToken')
            if not tok: break
    v3, c3 = details(up_ids - set(found)); allv |= v3
    pool += rows(v3, c3, 'creator')
    pool = [r for r in pool if is_short(r['id'])]
    pool.sort(key=lambda r: -r['outperf'])
    with open(OUT / 'hashtags_yt.csv', 'w') as f:   # which hashtags the confirmed viral Shorts actually carry
        f.write('hashtag,viral_shorts,median_outperf,total_views,seed\n')
        for h, n, m, v in tag_table(pool, allv)[:150]:
            f.write(f'{h},{n},{m:.2f},{v},{h in seen}\n')
    Path(sys.argv[1]).write_text(json.dumps(pool, indent=1, ensure_ascii=False))
    print(f"{len(pool)} confirmed Shorts ({sum(r['source'] == 'creator' for r in pool)} from creators) -> {sys.argv[1]}")
