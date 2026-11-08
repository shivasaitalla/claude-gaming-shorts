#!/usr/bin/env python3
"""Snapshot metrics for every tracked post into tracker.db (run daily - see short-analytics for scheduling).
YouTube: public stats with the API key (config/yt_api_key); retention/subs via YouTube Analytics if config/youtube_token.json exists.
Instagram: Reel insights via config/instagram.json. Missing config for a platform = that platform is skipped.
Run: .venv/bin/python tools/pull_metrics.py"""
import json, sqlite3, subprocess, sys, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; CFG = ROOT / 'config'
IG_METRICS = ['views', 'reach', 'likes', 'comments', 'shares', 'saved', 'total_interactions', 'ig_reels_avg_watch_time']

def get(url):
    with urllib.request.urlopen(url, timeout=60) as r:
        return json.load(r)

def save(post_id, data):
    subprocess.run([sys.executable, ROOT / 'tools' / 'track.py', 'add-metrics', post_id, json.dumps(data)], check=True)

posts = sqlite3.connect(ROOT / 'tracker.db').execute('select post_id, platform, published from posts').fetchall() if (ROOT / 'tracker.db').exists() else []
yt = [p for p in posts if p[1] == 'youtube']; ig = [p for p in posts if p[1] == 'instagram']
if yt and (CFG / 'yt_api_key').exists():
    key = (CFG / 'yt_api_key').read_text().strip()
    stats = {v['id']: v['statistics'] for i in range(0, len(yt), 50) for v in get(
        'https://www.googleapis.com/youtube/v3/videos?' + urllib.parse.urlencode({'part': 'statistics', 'id': ','.join(p[0] for p in yt[i:i + 50]), 'key': key}))['items']}
    ana = None
    if (CFG / 'youtube_token.json').exists():
        sys.path.insert(0, str(ROOT / 'tools')); from publish_youtube import creds
        from googleapiclient.discovery import build
        ana = build('youtubeAnalytics', 'v2', credentials=creds())
    for pid, _, pub in yt:
        s = stats.get(pid, {}); d = dict(views=int(s.get('viewCount', 0)), likes=int(s.get('likeCount', 0)), comments=int(s.get('commentCount', 0)))
        if ana:
            r = ana.reports().query(ids='channel==MINE', startDate=pub[:10], endDate=date.today().isoformat(), filters=f'video=={pid}',
                                    metrics='averageViewDuration,averageViewPercentage,shares,subscribersGained').execute().get('rows')
            if r: d.update(avg_view_s=r[0][0], avg_view_pct=round(r[0][1], 1), shares=r[0][2], subs_gained=r[0][3])
        save(pid, d); print('youtube', pid, d)
if ig and (CFG / 'instagram.json').exists():
    c = json.loads((CFG / 'instagram.json').read_text()); g = c.get('graph', 'https://graph.facebook.com/v22.0')
    for pid, _, _ in ig:
        d = {}
        for m in IG_METRICS:   # one metric per call: Meta renames/retires metrics, so a bad one shouldn't sink the rest
            try:
                r = get(f'{g}/{pid}/insights?metric={m}&access_token={urllib.parse.quote(c["access_token"])}')['data']
                d[{'saved': 'saves'}.get(m, m)] = r[0]['values'][0]['value']
            except Exception as e:
                d.setdefault('errors', []).append(f'{m}: {str(e)[:60]}')
        save(pid, d); print('instagram', pid, d)
if not posts:
    print('no tracked posts yet')
