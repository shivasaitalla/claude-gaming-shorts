#!/usr/bin/env python3
"""Channel tracker (SQLite, stdlib). Videos we made, where they were posted, and metric snapshots over time.
  track.py add-video <slug> <format> <game> <render> [--obj N] [--critic N]
  track.py add-post <slug> <youtube|instagram> <post_id> <url> [--privacy public]
  track.py add-metrics <post_id> '<json>'        (views, likes, comments, shares, saves, avg_view_pct, avg_view_s, subs_gained, reach)
  track.py report                                 (latest metrics per post, perf vs channel median, by format)"""
import json, sqlite3, statistics as st, sys
from datetime import datetime, timezone
from pathlib import Path

DB = Path(__file__).resolve().parents[1] / 'tracker.db'
SCHEMA = """create table if not exists videos(slug text primary key, format text, game text, render text, obj int, critic int, created text);
create table if not exists posts(post_id text primary key, slug text, platform text, url text, privacy text, published text);
create table if not exists metrics(post_id text, fetched text, data text);"""
now = lambda: datetime.now(timezone.utc).isoformat(timespec='seconds')

def db():
    c = sqlite3.connect(DB); c.executescript(SCHEMA); return c

def opt(args, name, default=None):
    return args[args.index(name) + 1] if name in args else default

def report(c):
    rows = c.execute("""select p.platform, p.post_id, p.slug, v.format, v.game, v.obj, v.critic, m.data, p.published from posts p
        join videos v using(slug) left join metrics m on m.rowid = (select max(rowid) from metrics where post_id = p.post_id)""").fetchall()
    for plat in sorted({r[0] for r in rows}):
        rs = [(r, json.loads(r[7] or '{}')) for r in rows if r[0] == plat]
        med = st.median([m.get('views', 0) for _, m in rs] or [0]) or 1
        print(f'\n== {plat}: {len(rs)} posts, median views {med:,.0f}')
        for r, m in sorted(rs, key=lambda x: -x[1].get('views', 0)):
            print(f"  {m.get('views', 0) / med:5.2f}x  {m.get('views', 0):>9,} views  {m.get('avg_view_pct', '-')!s:>5}% watched  "
                  f"{m.get('likes', 0):>6} likes {m.get('comments', 0):>4} cmts  {r[3]:16} {r[4] or '':18} {r[2]}  (score {r[5]}/{r[6]})")
        by = {}
        for r, m in rs: by.setdefault(r[3], []).append(m.get('views', 0) / med)
        print('  by format:', ', '.join(f'{f} {st.median(v):.2f}x (n={len(v)})' for f, v in sorted(by.items(), key=lambda kv: -st.median(kv[1]))))

if __name__ == '__main__':
    a, c = sys.argv[1:], db()
    if a[0] == 'add-video':
        c.execute('insert or replace into videos values(?,?,?,?,?,?,?)', (a[1], a[2], a[3], a[4], opt(a, '--obj'), opt(a, '--critic'), now()))
    elif a[0] == 'add-post':
        c.execute('insert or replace into posts values(?,?,?,?,?,?)', (a[3], a[1], a[2], a[4], opt(a, '--privacy', 'private'), now()))
    elif a[0] == 'add-metrics':
        c.execute('insert into metrics values(?,?,?)', (a[1], now(), json.dumps(json.loads(a[2]))))
    elif a[0] == 'posts':
        for r in c.execute('select platform, post_id, slug, privacy, published from posts'): print(*r, sep='\t')
    elif a[0] == 'report':
        report(c)
    c.commit()
