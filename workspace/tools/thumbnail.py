#!/usr/bin/env python3
"""Thumbnail / cover for a Short, from a thumb spec (projects/<slug>/thumb.json).
One sharp hero frame (or a top/bottom split) pulled from the SOURCE footage (not the compressed render), graded like the
render, plus big 2-3-word text kept inside the centre 4:5 area (y 15-85%) so it survives the profile-grid crop.
Run: .venv/bin/python tools/thumbnail.py projects/<slug>/thumb.json [renders/vN_thumbnail.jpg]  ->  1080x1920 JPG, < 2 MB

{"render": "renders/v4.mp4",                       // which render this thumbnail belongs to (for the record)
 "grade": "cinematic",
 "frame": {"src": "...", "t": 211.9, "x": 0.49, "inset": 0, "grade": "punchy", "lift": 1.1, "zoom": 1.0},   // or:
 "top": {...same keys...}, "bottom": {...},       // split: two 1080x960 halves (before/after, then/now, LS/VC)
 "text": [{"text": "I QUIT GTA", "y": 0.30, "size": 170, "color": "white"},   // color: white | yellow | red
          {"text": "NOV 19:", "y": 0.62, "size": 150, "color": "yellow"}],
 "out": "renders/v4_thumbnail.jpg"}
Hard rules (asserted): 1-3 text lines, <= 4 words per line, no emoji, every line inside y 0.15-0.85."""
import json, re, subprocess, sys
from pathlib import Path
import render   # same folder: reuses the renderer's crop/letterbox/grade chain so the thumbnail matches the video

FF, W, H = render.FF, render.W, render.H
COLORS = {'white': '&H00FFFFFF', 'yellow': '&H0000D7FF', 'red': '&H003030FF'}   # ASS is BGR


def frame_chain(p, w, h, grade, base):
    q = dict(p, start=p['t'], end=p['t'] + 0.05)   # "zoom": 1.4 = centred punch-in (keeps HUD at the frame edges out of wide split halves)
    q.pop('flash', None)
    if 'zoom' in q: q['zoom'] = [q['zoom']] * 2 if not isinstance(q['zoom'], list) else q['zoom']
    return render.part(q, w, h, 0.05, grade, base)


def main(spec_path, out=None):
    spec_path = Path(spec_path).resolve(); base = spec_path.parent; s = json.loads(spec_path.read_text())
    lines = s['text']
    assert 1 <= len(lines) <= 3, 'thumbnail: 1-3 text lines'
    for l in lines:
        assert len(re.findall(r'\w+', l['text'])) <= 4, f"thumbnail: <= 4 words per line ({l['text']})"
        assert not re.search(r'[\U0001F000-\U0001FFFF☀-➿]', l['text']), 'thumbnail: no emoji (libass renders boxes)'
        assert 0.15 <= l['y'] <= 0.85, f"thumbnail: keep text inside the 4:5 grid crop, y 0.15-0.85 ({l['text']})"
    grade = s.get('grade', 'cinematic')
    if 'top' in s:
        (i1, f1), (i2, f2) = frame_chain(s['top'], W, H // 2, grade, base), frame_chain(s['bottom'], W, H // 2, grade, base)
        ins, fc = i1 + i2, f"[0:v]{','.join(f1)}[a];[1:v]{','.join(f2)}[b];[a][b]vstack"
    else:
        ins, f = frame_chain(s['frame'], W, H, grade, base); fc = f"[0:v]{','.join(f)}"
    out = Path(out).resolve() if out else base / s.get('out', 'renders/thumbnail.jpg'); out.parent.mkdir(exist_ok=True)
    ass = out.with_suffix('.ass')
    ev = '\n'.join(f"Dialogue: 0,0:00:00.00,0:00:10.00,Thumb,,0,0,0,,{{\\an5\\pos({W // 2},{round(l['y'] * H)})\\fs{l.get('size', 160)}"
                   f"\\c{COLORS[l.get('color', 'white')]}}}{l['text']}" for l in lines)
    ass.write_text(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
                   "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                   "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                   "Style: Thumb,AvenirNext-Heavy,160,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,0,0,0,0,100,100,0,0,1,9,5,5,60,60,0,1\n\n"
                   f"[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n{ev}\n")
    subprocess.run([FF, '-y', '-v', 'error', *map(str, ins), '-filter_complex', f'{fc},ass={ass}[v]', '-map', '[v]',
                    '-frames:v', '1', '-q:v', '2', str(out)], check=True)
    ass.unlink()
    kb = out.stat().st_size // 1024
    assert kb < 2048, f'thumbnail {kb} KB: YouTube limit is 2 MB'
    print(json.dumps({'thumbnail': str(out), 'kb': kb, 'for': s.get('render')}))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
