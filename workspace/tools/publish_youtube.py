#!/usr/bin/env python3
"""Upload a Short via the YouTube Data API v3 (OAuth installed-app flow, loopback 127.0.0.1 only). Defaults to PRIVATE.
Setup (once): config/youtube_client_secret.json = a "Desktop app" OAuth client from your Google Cloud project (see short-publish SETUP.md).
Token cached at config/youtube_token.json (chmod 600). NOTE: YouTube locks uploads from un-audited API projects to private until the
project passes YouTube's API compliance audit - check the printed privacyStatus after upload.
Run: .venv/bin/python tools/publish_youtube.py <video.mp4> --slug S --title T --description D --tags a,b
     [--privacy private|unlisted|public] [--publish-at 2026-11-20T17:00:00Z] [--auth-only] --confirm"""
import argparse, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; CFG = ROOT / 'config'
SCOPES = ['https://www.googleapis.com/auth/youtube.upload', 'https://www.googleapis.com/auth/youtube.readonly',
          'https://www.googleapis.com/auth/yt-analytics.readonly']

def creds():
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    tok = CFG / 'youtube_token.json'
    c = Credentials.from_authorized_user_file(tok, SCOPES) if tok.exists() else None
    if c and c.expired and c.refresh_token:
        c.refresh(Request())
    if not c or not c.valid:   # browser consent; redirect listener bound to loopback only
        c = InstalledAppFlow.from_client_secrets_file(CFG / 'youtube_client_secret.json', SCOPES).run_local_server(
            host='127.0.0.1', bind_addr='127.0.0.1', port=0, open_browser=True)
    tok.write_text(c.to_json()); os.chmod(tok, 0o600)
    return c

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('video', nargs='?'); ap.add_argument('--slug'); ap.add_argument('--title'); ap.add_argument('--description', default='')
    ap.add_argument('--tags', default=''); ap.add_argument('--privacy', default='private', choices=['private', 'unlisted', 'public'])
    ap.add_argument('--publish-at'); ap.add_argument('--auth-only', action='store_true'); ap.add_argument('--confirm', action='store_true')
    ap.add_argument('--thumbnail', help='custom thumbnail JPG (tools/thumbnail.py output, < 2 MB)')
    a = ap.parse_args()
    if not a.auth_only and not a.confirm:
        sys.exit('refusing to upload without --confirm (publishing is outward-facing: get the owner\'s explicit go-ahead first)')
    from googleapiclient.discovery import build
    yt = build('youtube', 'v3', credentials=creds())
    if a.auth_only:
        ch = yt.channels().list(part='snippet', mine=True).execute()['items'][0]
        print('authorised for channel:', ch['snippet']['title'], ch['id']); sys.exit()
    from googleapiclient.http import MediaFileUpload
    status = {'privacyStatus': 'private' if a.publish_at else a.privacy, 'selfDeclaredMadeForKids': False}
    if a.publish_at: status['publishAt'] = a.publish_at   # scheduled publish requires private until then
    body = {'snippet': {'title': a.title[:100], 'description': a.description, 'categoryId': '20',
                        'tags': [t.strip() for t in a.tags.split(',') if t.strip()]}, 'status': status}
    req = yt.videos().insert(part='snippet,status', body=body, media_body=MediaFileUpload(a.video, chunksize=-1, resumable=True))
    resp = None
    while resp is None:
        st, resp = req.next_chunk()
        if st: print(f'uploaded {st.progress():.0%}', flush=True)
    vid = resp['id']; url = f'https://www.youtube.com/shorts/{vid}'
    actual = yt.videos().list(part='status', id=vid).execute()['items'][0]['status']['privacyStatus']
    thumb = None
    if a.thumbnail:   # custom thumbnails need a phone-verified channel; report instead of failing the whole publish
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(a.thumbnail, mimetype='image/jpeg')).execute(); thumb = 'set'
        except Exception as e:
            thumb = f'failed: {e}'
    print(json.dumps({'id': vid, 'url': url, 'requested': status['privacyStatus'], 'actual_privacy': actual, 'thumbnail': thumb}))
    if a.slug:
        subprocess.run([sys.executable, ROOT / 'tools' / 'track.py', 'add-post', a.slug, 'youtube', vid, url, '--privacy', actual], check=True)
