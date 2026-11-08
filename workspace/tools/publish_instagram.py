#!/usr/bin/env python3
"""Publish a Reel via the Instagram Graph API content-publishing flow, using RESUMABLE upload straight from this laptop
(no public hosting/bucket needed). Requires an Instagram Professional (Creator/Business) account + Meta app token.
Setup (once): config/instagram.json = {"ig_user_id": "...", "access_token": "...", "graph": "https://graph.facebook.com/v22.0"} (chmod 600)
Run: .venv/bin/python tools/publish_instagram.py <video.mp4> --slug S --caption "..." [--thumb-ms 0] [--no-feed] --confirm"""
import argparse, json, subprocess, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.loads((ROOT / 'config' / 'instagram.json').read_text())
G, UID, TOK = CFG.get('graph', 'https://graph.facebook.com/v22.0'), CFG['ig_user_id'], CFG['access_token']

def call(method, url, data=None, headers=None, body=None):
    if data is not None:
        body = urllib.parse.urlencode({**data, 'access_token': TOK}).encode()
    elif method == 'GET':
        url += ('&' if '?' in url else '?') + 'access_token=' + urllib.parse.quote(TOK)
    with urllib.request.urlopen(urllib.request.Request(url, data=body, method=method, headers=headers or {}), timeout=600) as r:
        return json.load(r)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('video'); ap.add_argument('--slug'); ap.add_argument('--caption', default=''); ap.add_argument('--thumb-ms', type=int, default=0)
    ap.add_argument('--no-feed', action='store_true'); ap.add_argument('--confirm', action='store_true')
    a = ap.parse_args()
    if not a.confirm:
        sys.exit('refusing to publish without --confirm (publishing is outward-facing: get the owner\'s explicit go-ahead first)')
    v = Path(a.video); size = v.stat().st_size
    c = call('POST', f'{G}/{UID}/media', {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': a.caption,
                                         'share_to_feed': 'false' if a.no_feed else 'true', 'thumb_offset': a.thumb_ms})
    print('container', c['id'], flush=True)
    up = call('POST', c['uri'], headers={'Authorization': f'OAuth {TOK}', 'offset': '0', 'file_size': str(size)}, body=v.read_bytes())
    print('upload', up, flush=True)
    for _ in range(60):   # container processing
        s = call('GET', f'{G}/{c["id"]}?fields=status_code,status')
        if s.get('status_code') == 'FINISHED': break
        if s.get('status_code') == 'ERROR': sys.exit(f'processing failed: {s}')
        time.sleep(10)
    else:
        sys.exit('timed out waiting for processing')
    mid = call('POST', f'{G}/{UID}/media_publish', {'creation_id': c['id']})['id']
    link = call('GET', f'{G}/{mid}?fields=permalink').get('permalink')
    print(json.dumps({'id': mid, 'url': link}))
    if a.slug:
        subprocess.run([sys.executable, ROOT / 'tools' / 'track.py', 'add-post', a.slug, 'instagram', mid, link or '', '--privacy', 'public'], check=True)
