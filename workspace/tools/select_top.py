#!/usr/bin/env python3
"""Pick the top-N outperforming gaming Shorts per platform with diversity caps, download them, and drop visual near-duplicates
(reposts/compilations of the same clip), back-filling from the ranked list.
Caps: <=2 per creator, <=4 per game; mix of hashtag- and creator-sourced picks (each >= 30% when available).
Run: .venv/bin/python select_top.py <research_dir> [N=50] [youtube|instagram]"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

FF = '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
YTDLP = str(Path(__file__).resolve().parents[1] / '.venv' / 'bin' / 'yt-dlp')
GAMES = {'gta': ['gta', 'grand theft auto', 'vicecity', 'vice city'], 'cod': ['callofduty', 'call of duty', 'warzone', 'blackops', 'modernwarfare', 'mw4'],
         'fortnite': ['fortnite'], 'roblox': ['roblox', 'brainrot'], 'minecraft': ['minecraft'], 'pokemon': ['pokemon', 'pokémon'],
         'valorant': ['valorant'], 'cs2': ['cs2', 'counter-strike', 'csgo'], 'lol': ['leagueoflegends', 'league of legends'],
         'eldenring': ['eldenring', 'elden ring'], 'residentevil': ['residentevil', 'resident evil'], 'fc': ['eafc', 'fc27', 'fifa'],
         'wolverine': ['wolverine'], 'deltarune': ['deltarune', 'undertale'], 'poppy': ['poppyplaytime', 'poppy playtime'],
         'meccha': ['mecchachameleon', 'meccha'], 'subnautica': ['subnautica'], 'rdr': ['rdr2', 'red dead', 'arthur morgan'],
         'ghost': ['ghostoftsushima', 'ghost of tsushima', 'ghostofyotei', 'yotei'], 'nintendo': ['zelda', 'mario', 'nintendo', 'switch2']}

def game(c):
    t = ' '.join([c.get('title', ''), c.get('caption', ''), ' '.join(c.get('tags', []))]).lower()
    return next((g for g, kws in GAMES.items() if any(k in t for k in kws)), 'other')

def rank(cands, n):
    cands = [c for c in cands if c.get('outperf')]
    cands.sort(key=lambda c: -c['outperf'])
    picked, per_creator, per_game = [], {}, {}
    for want_src in ('hashtag', 'creator', None):   # guarantee ~30% from each pool, then fill by outperformance
        for c in cands:
            if len(picked) >= (int(n * 0.3) * (1 if want_src == 'hashtag' else 2) if want_src else n):
                break
            if c in picked or (want_src and not c['source'].startswith(want_src)):
                continue
            who, g = c.get('channel') or c.get('owner'), game(c)
            if per_creator.get(who, 0) >= 2 or per_game.get(g, 0) >= 4:
                continue
            c['game'] = g; picked.append(c)
            per_creator[who] = per_creator.get(who, 0) + 1; per_game[g] = per_game.get(g, 0) + 1
    return picked, [c for c in cands if c not in picked]

def dhash(v, dur):
    hs = []
    for p in (0.1, 0.3, 0.5, 0.7, 0.9):
        raw = subprocess.run([FF, '-v', 'error', '-ss', f'{dur * p:.2f}', '-i', str(v), '-frames:v', '1', '-vf', 'scale=9:8,format=gray',
                              '-f', 'rawvideo', '-'], capture_output=True).stdout
        a = np.frombuffer(raw, np.uint8).reshape(8, 9).astype(int) if len(raw) == 72 else np.zeros((8, 9), int)
        hs.append((a[:, 1:] > a[:, :-1]).flatten())
    return hs

def dup(h1, h2):   # same clip if >=3 of 5 sampled frames are near-identical
    return sum((a != b).sum() <= 10 for a, b in zip(h1, h2)) >= 3

def fetch(c, vdir):
    stem = f"{c['platform'][:2]}_{(c.get('published') or c.get('date', '')).replace('-', '')}_{c['id']}"
    if not list(vdir.glob(stem + '.mp4')):
        subprocess.run([YTDLP, '--no-warnings', '-q', '-f', 'bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/b', '--merge-output-format', 'mp4',
                        '--write-info-json', '-o', str(vdir / f'{stem}.%(ext)s'), c['url']], capture_output=True)
    v = next(vdir.glob(stem + '.mp4'), None)
    if v:   # carry discovery metadata (subs/followers, outperformance, source) into the info json for the analysis step
        info = next(vdir.glob(stem + '*.info.json'), None)
        if info:
            d = json.loads(info.read_text()); d['discovery'] = c; info.write_text(json.dumps(d))
    return v

if __name__ == '__main__':
    root, n = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 50
    only = sys.argv[3] if len(sys.argv) > 3 else None
    for plat, fname in [('youtube', 'candidates_yt.json'), ('instagram', 'candidates_ig.json')]:
        if only and plat != only: continue
        f = root / fname
        if not f.exists():
            print(f'{plat}: {fname} missing, skipped'); continue
        vdir = root / 'videos' / plat; vdir.mkdir(parents=True, exist_ok=True)
        picked, backups = rank(json.loads(f.read_text()), n)
        final, hashes = [], []
        queue = picked + backups
        while queue and len(final) < n:
            c = queue.pop(0)
            v = fetch(c, vdir)
            if not v:
                print(f'  download failed: {c["url"]}'); continue
            dur = float(subprocess.run(['/opt/homebrew/opt/ffmpeg-full/bin/ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                                        '-of', 'csv=p=0', str(v)], capture_output=True, text=True).stdout or 0)
            if dur > 180:   # Instagram metadata has no duration; long-form posts slip through discovery
                print(f'  not short-form ({dur:.0f}s) dropped: {c["url"]}'); v.unlink(); continue
            h = dhash(v, dur)
            if any(dup(h, x) for x in hashes):
                print(f'  near-duplicate dropped: {c["url"]}'); v.unlink(); continue
            final.append(c); hashes.append(h)
        (root / f'selected_{plat}.json').write_text(json.dumps(final, indent=1, ensure_ascii=False))
        games = {}
        for c in final: games[c.get('game', game(c))] = games.get(c.get('game', game(c)), 0) + 1
        print(f"{plat}: {len(final)} selected ({sum(c['source'].startswith('hashtag') for c in final)} hashtag / "
              f"{sum(c['source'] == 'creator' for c in final)} creator), games {games}")
