#!/usr/bin/env python3
"""Spec-driven 9:16 Shorts renderer (schema: skills/short-create/SPEC.md in the claude-gaming-shorts plugin).
Run: .venv/bin/python tools/render.py projects/<slug>/spec.json [--out NAME]
Baked-in channel rules: never speed up gameplay (speed <= 1), -14 LUFS / -2 dBTP, 1080x1920@30 (+ optional 2160x3840)."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
FF, FP = '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg', '/opt/homebrew/opt/ffmpeg-full/bin/ffprobe'
SFX_DIR, CACHE = ROOT / 'library' / 'sfx', ROOT / '.cache' / 'render'
SR, FPS, W, H = 48000, 30, 1080, 1920
CINE = 'colorbalance=rs=-0.04:bs=0.05:rh=0.05:bh=-0.05,eq=contrast=1.08:saturation=1.12,vignette=PI/6'
GRADES = {'none': 'null', 'natural': 'eq=contrast=1.04:saturation=1.1', 'cinematic': CINE,
          'punchy': 'eq=contrast=1.12:saturation=1.22,vibrance=intensity=0.15,vignette=PI/7',
          'bw': 'hue=s=0,eq=contrast=1.2,vignette=PI/6', 'bloom': "hue=s='min(1,t/0.8)'," + CINE}
SFX = {'whoosh': 'transition_whoosh_cinematic-fast.wav', 'riser': 'suspense_riser_cinematic-trailer.wav',
       'riser_long': 'suspense_riser_cinematic-synth.wav', 'boom': 'important_impact_big-cinematic.mp3',
       'reveal': 'important_impact_whoosh-deep.mp3', 'impact': 'important_impact_trailer-epic.wav',
       'hit': 'attention_sword_samurai-impact.wav', 'slash': 'attention_sword_slash-swoosh.mp3',
       'metal': 'attention_hit_metal-woosh.wav', 'wind': 'transition_swoosh_windy.wav', 'air': 'transition_woosh_air.wav',
       'deep_boom': 'emphasis_boom_deep-intro.wav', 'heartbeat': 'emphasis_impact_deep-heartbeat.wav'}
IMG = {'.png', '.jpg', '.jpeg', '.webp', '.heic'}

def run(cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f'FAILED: {" ".join(map(str, cmd))[:300]}\n{r.stderr[-1500:]}')
    return r.stdout

def key(*a):
    return hashlib.md5(json.dumps(a, sort_keys=True, default=str).encode()).hexdigest()[:12]

def probe(src):   # decoded frame size (some VP9 exports declare 1088 but decode at 1080)
    f = json.loads(run([FP, '-v', 'error', '-select_streams', 'v:0', '-read_intervals', '%+#1', '-show_entries', 'frame=width,height', '-of', 'json', src]))
    return f['frames'][0]['width'], f['frames'][0]['height']

# ---------------------------------------------------------------- video
def part(p, w, h, dur, grade, base):
    """One source -> filter chain producing w x h (a full 9:16 frame, or one half of a split)."""
    src, sp = Path(base, p['src']), p.get('speed', 1)
    assert sp <= 1, f'channel rule: never speed up gameplay ({p})'
    x0, x1 = (p['x'] if isinstance(p.get('x'), list) else [p.get('x', 0.5)] * 2)   # 0 = left edge .. 1 = right edge
    if src.suffix.lower() in IMG:
        ins = ['-loop', 1, '-framerate', FPS, '-t', f'{dur + 0.2:.3f}', '-i', src]
        f = [f'scale={w}:{h}:force_original_aspect_ratio=increase', f"crop={w}:{h}:'(iw-{w})*({x0}+({x1 - x0})*min(t/{dur:.3f},1))':(ih-{h})/2"]
    else:
        ins = ['-ss', p['start'], '-t', f"{p['end'] - p['start'] + 0.2:.3f}", '-i', src]   # padded; -frames:v sets the exact length
        e = f'min(t/{dur:.3f},1)'   # crop sized from the decoded frame (iw/ih), not the container's declared size
        f = [f'setpts=(PTS-STARTPTS)/{sp}', f'fps={FPS}']
        if p.get('inset'):   # trim letterbox bars (fraction of height, top and bottom) before the 9:16 crop
            f.append(f"crop=iw:trunc(ih*(1-2*{p['inset']})/2)*2:0:trunc(ih*{p['inset']}/2)*2")
        f += [f"crop=w='min(iw,trunc(ih*{w}/{h}/2)*2)':h=ih:x='(iw-ow)*({x0}+({x1 - x0})*(3*pow({e},2)-2*pow({e},3)))':y=0", 'hqdn3d=1:1:2:2']
    if p.get('lift'): f.append(f"eq=gamma={p['lift']}")
    f.append(GRADES[p.get('grade', grade)])
    if p.get('zoom'):   # supersampled zoompan = no integer-pixel jitter
        z0, z1 = p['zoom']
        f += [f'scale={w * 2}:{h * 2}:flags=lanczos', f"zoompan=z='{z0}+{z1 - z0}*on/{round(dur * FPS)}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={w}x{h}:fps={FPS}"]
    else:
        f.append(f'scale={w}:{h}:flags=lanczos')
    f.append('cas=0.4')
    if p.get('flash'): f.append('fade=t=in:st=0:d=0.12:color=white')
    return ins, f

def seg_dur(s):
    if 'duration' in s: return s['duration']
    p = s.get('top', s)
    return (p['end'] - p['start']) / p.get('speed', 1)

def render_segment(s, grade, base, nf):
    dur = nf / FPS   # exact frame count from the cumulative timeline, so cuts never drift off the music
    if 'top' in s:   # split screen: two 1080x960 halves stacked
        (i1, f1), (i2, f2) = part(s['top'], W, H // 2, dur, grade, base), part(s['bottom'], W, H // 2, dur, grade, base)
        ins, fc = i1 + i2, f"[0:v]{','.join(f1)}[a];[1:v]{','.join(f2)}[b];[a][b]vstack,format=yuv420p[v]"
    else:
        ins, f = part(s, W, H, dur, grade, base); fc = f"[0:v]{','.join(f)},format=yuv420p[v]"
    out = CACHE / f'seg_{key(s, grade, fc, nf)}.mp4'
    if not out.exists():   # write to .part then rename, so a failed render never poisons the cache
        tmp = out.with_suffix('.part.mp4')
        run([FF, '-y', '-v', 'error', *ins, '-filter_complex', fc, '-map', '[v]', '-an', '-frames:v', nf,
             '-c:v', 'libx264', '-preset', 'fast', '-crf', 10, '-r', FPS, tmp])
        tmp.replace(out)
    return out, dur

# ---------------------------------------------------------------- audio
def clip_audio(src, start, end, speed=1.0, fade=0.03):
    out = CACHE / f'aud_{key(str(src), start, end, speed)}.wav'
    if not out.exists():
        af = (f'atempo={speed},' if speed < 1 else '') + f'afade=t=in:d={fade},areverse,afade=t=in:d={fade},areverse'
        run([FF, '-y', '-v', 'error', '-ss', start, '-t', f'{end - start:.3f}', '-i', src, '-vn', '-ac', 2, '-ar', SR, '-af', af, out])
    return out

def segments_bed(segs, base, total):   # each segment's own game audio, speed-matched (images/no-audio -> silence)
    parts = []
    for s in segs:
        p, d = s.get('top', s), seg_dur(s)
        src = Path(base, p['src'])
        has = src.suffix.lower() not in IMG and 'audio' in run([FP, '-v', 'error', '-show_entries', 'stream=codec_type', '-of', 'csv=p=0', src])
        if s.get('mute') or not has:
            sil = CACHE / f'sil_{d:.3f}.wav'
            if not sil.exists(): sf.write(sil, np.zeros((int(d * SR), 2)), SR)
            parts.append(sil)
        else:
            parts.append(clip_audio(src, p['start'], p['end'], p.get('speed', 1)))
    lst = CACHE / f'bed_{key(list(map(str, parts)))}.txt'; lst.write_text(''.join(f"file '{x}'\n" for x in parts))
    out = lst.with_suffix('.wav')
    run([FF, '-y', '-v', 'error', '-f', 'concat', '-safe', 0, '-i', lst, '-t', f'{total:.3f}', out])
    return out

_kokoro = None
def tts(text, voice='af_heart', speed=0.92):
    global _kokoro
    wav, meta = CACHE / f'tts_{key(text, voice, speed)}.wav', CACHE / f'tts_{key(text, voice, speed)}.json'
    if not wav.exists():
        if _kokoro is None:
            from kokoro import KPipeline
            _kokoro = KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M')
        audio, words, off = [], [], 0.0
        for r in _kokoro(text, voice=voice, speed=speed):
            for tk in r.tokens:
                if tk.start_ts is None: continue
                if tk.text.strip() and not tk.text[0].isalnum() and words: words[-1][0] += tk.text
                elif tk.text.strip(): words.append([tk.text, off + tk.start_ts, off + tk.end_ts])
            a = r.audio.numpy(); audio.append(a); off += len(a) / 24000
        sf.write(wav, np.concatenate(audio), 24000); meta.write_text(json.dumps(words))
    return wav, json.loads(meta.read_text())

HUMANIZE = ('highpass=f=90,equalizer=f=200:t=q:w=1:g=2,equalizer=f=7000:t=q:w=2:g=-1.5,'
            'acompressor=threshold=0.125:ratio=2.5:attack=5:release=90,aecho=0.8:0.6:28|47:0.10|0.06')

def mix(out, total, bed, items):
    """bed: wav or None. items: [(wav, at, gain_db, kind)], kind sfx|voice|music (voice ducks bed+music)."""
    if bed is None:
        bed = CACHE / f'sil_{total:.3f}.wav'
        if not bed.exists(): sf.write(bed, np.zeros((int(total * SR), 2)), SR)
    ins, fc, voice, other = ['-i', bed], ['[0:a]aformat=channel_layouts=stereo[bed]'], [], []
    for k, (p, at, g, kind) in enumerate(items, 1):
        ms = max(0, int(at * 1000)); ins += ['-i', p]
        fc.append(f'[{k}:a]aresample={SR},aformat=channel_layouts=stereo{"," + HUMANIZE if kind == "voice" else ""},'
                  f'volume={g}dB,adelay={ms}|{ms}[i{k}]')
        (voice if kind == 'voice' else other).append(f'[i{k}]')
    if voice:
        fc.append(f"{''.join(voice)}amix=inputs={len(voice)}:normalize=0,apad=whole_dur={total:.3f},asplit=2[v1][v2]")
        fc.append('[bed][v1]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=350[bedd]')
        mix_in = ['[bedd]', '[v2]'] + other
    else:
        mix_in = ['[bed]'] + other
    fc.append(f"{''.join(mix_in)}amix=inputs={len(mix_in)}:normalize=0:duration=first,"
              f'loudnorm=I=-14:TP=-2:LRA=14,alimiter=limit=0.66:level=false,aresample={SR}[out]')
    run([FF, '-y', '-v', 'error', *ins, '-filter_complex', ';'.join(fc), '-map', '[out]', '-t', f'{total:.3f}', out])
    meas = subprocess.run([FF, '-hide_banner', '-nostats', '-i', out, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    lufs = float(meas.split('Integrated loudness:')[1].split('I:')[1].split('LUFS')[0])
    tmp = out.with_suffix('.tmp.wav')
    run([FF, '-y', '-v', 'error', '-i', out, '-af', f'volume={-14 - lufs:.2f}dB,alimiter=limit=0.66:level=false', tmp]); tmp.replace(out)

# ---------------------------------------------------------------- text (ASS @1080x1920; safe zone: top 14%, bottom 35%)
STYLES = """Style: Hook,AvenirNext-Heavy,92,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,5,3,8,90,90,300,1
Style: Title,AvenirNext-Heavy,72,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,4,2,8,90,90,290,1
Style: Cap,AvenirNext-Bold,72,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,5,2,2,90,90,730,1
Style: Label,AvenirNext-Heavy,64,&H00FFFFFF,&H00FFFFFF,&H00101010,&HB0000000,0,0,0,0,100,100,2,0,3,14,0,5,40,40,40,1
Style: Counter,AvenirNext-Heavy,110,&H004EC1F2,&H004EC1F2,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,5,3,8,90,90,430,1
Style: Lyric,HiraMinProN-W3,64,&H00FFFFFF,&H00FFFFFF,&H00202020,&H80000000,0,0,0,0,100,100,1,0,1,2,2,5,90,90,0,1
Style: Big,AvenirNext-Heavy,150,&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,0,0,0,0,100,100,0,0,1,6,4,5,60,60,0,1
Style: Hidden,AvenirNext-Heavy,96,&H00FFFFFF,&H00FFFFFF,&H000000FF,&H000000FF,0,0,0,0,100,100,0,0,3,24,0,5,60,60,0,1"""
POP = r'{\fad(80,180)\fscx118\fscy118\t(0,160,\fscx100\fscy100)}'
GOLD = r'&H004EC1F2&'
POS = {'top_half': r'{\an5\pos(540,860)}', 'bottom_half': r'{\an5\pos(540,1060)}', 'center': r'{\an5\pos(540,960)}', 'lower': r'{\an5\pos(540,1150)}'}

def ts(t):
    t = max(0, t); return f'{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}'

def ev(s, e, style, text):
    return f'Dialogue: 0,{ts(s)},{ts(e)},{style},,0,0,0,,{text}'

def captions(words, style='Cap', maxw=3):
    chunks, cur, out = [], [], []
    for w in words:
        cur.append(w)
        if len(cur) == maxw or w[0][-1] in '.,!?': chunks.append(cur); cur = []
    chunks += [cur] if cur else []
    for ci, ch in enumerate(chunks):
        nxt = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else 1e9
        for j, (w, s, e) in enumerate(ch):
            end = ch[j + 1][1] if j + 1 < len(ch) else min(ch[-1][2] + 0.3, nxt)
            out.append(ev(s, end, style, ' '.join(rf'{{\c{GOLD}}}{x}{{\c&HFFFFFF&}}' if k == j else x for k, (x, _, _) in enumerate(ch))))
    return out

# ---------------------------------------------------------------- build
def build(spec_path, name=None):
    spec_path = Path(spec_path).resolve(); base = spec_path.parent; spec = json.loads(spec_path.read_text())
    CACHE.mkdir(parents=True, exist_ok=True); (base / 'renders').mkdir(exist_ok=True)
    grade, segs = spec.get('grade', 'cinematic'), spec['segments']
    edges = np.round(np.concatenate([[0], np.cumsum([seg_dur(s) for s in segs])]) * FPS).astype(int)
    parts = [render_segment(s, grade, base, int(b - a)) for s, a, b in zip(segs, edges[:-1], edges[1:])]
    starts = np.concatenate([[0], np.cumsum([d for _, d in parts])]); total = float(starts[-1])
    T = lambda i, off=0.0: float(starts[i] + off)
    lst = CACHE / f'cat_{key([str(p) for p, _ in parts])}.txt'; lst.write_text(''.join(f"file '{p}'\n" for p, _ in parts))
    vid = CACHE / f'vid_{key(lst.read_text())}.mp4'
    run([FF, '-y', '-v', 'error', '-f', 'concat', '-safe', 0, '-i', lst, '-c', 'copy', vid])
    # text: spec events (t may be absolute seconds or {"seg": i, "off": s}) + per-segment labels/counters
    at = lambda v: T(v['seg'], v.get('off', 0)) if isinstance(v, dict) else float(v)
    events = []
    for e in spec.get('text', []):
        s, end = at(e['t']), (at(e['end']) if 'end' in e else total)
        events.append(ev(s, end, e.get('style', 'Hook'), (POP if e.get('pop', e.get('style', 'Hook') in ('Hook', 'Counter', 'Big')) else '')
                         + POS.get(e.get('pos'), '') + e['text']))
    for i, s in enumerate(segs):
        for k, style in (('label', 'Label'), ('counter', 'Counter')):
            if s.get(k): events.append(ev(T(i, 0.03), T(i + 1, -0.03), style, (POP if style == 'Counter' else '') + POS.get(s.get(f'{k}_pos'), '') + s[k]))
        for half in ('top', 'bottom'):
            if isinstance(s.get(half), dict) and s[half].get('label'):
                events.append(ev(T(i), T(i + 1), 'Label', POS[f'{half}_half'] + s[half]['label']))
    # audio
    a = spec.get('audio', {}); items = []
    bed = a.get('bed', 'segments')
    bed_wav = segments_bed(segs, base, total) if bed == 'segments' else \
        (clip_audio(Path(base, bed['src']), bed.get('start', 0), bed.get('start', 0) + total) if isinstance(bed, dict) else None)
    if isinstance(bed, dict) and bed.get('gain'): items.append((bed_wav, 0, bed['gain'], 'music')); bed_wav = None
    if a.get('music'):   # licensed track you own the rights to; trending songs get added in-app instead
        m = a['music']; items.append((clip_audio(Path(base, m['src']), m.get('start', 0), m.get('start', 0) + total), m.get('at', 0), m.get('gain', -4), 'music'))
    for x in a.get('sfx', []):
        f = SFX_DIR / SFX.get(x['name'], x['name']); assert f.exists(), f'unknown sfx {x["name"]}'
        items.append((f, at(x['t']), x.get('gain', -10), 'sfx'))
    for v in spec.get('voice', []):
        wav, words = tts(v['text'], v.get('voice', 'af_heart'), v.get('speed', 0.92)); t0 = at(v['t'])
        items.append((wav, t0, v.get('gain', 4), 'voice'))
        if v.get('captions', True): events += captions([(w, t0 + s, t0 + e) for w, s, e in words], v.get('caption_style', 'Cap'))
    stem = name or f"v{max([int(m[1]) for f in (base / 'renders').glob('v*.mp4') if (m := re.fullmatch(r'v(\d+)', f.stem))] + [0]) + 1}"
    wav = CACHE / f'{base.name}_{stem}.wav'; mix(wav, total, bed_wav, items)
    ass = base / 'renders' / f'{stem}.ass'
    ass.write_text(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
                   "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
                   "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                   f"{STYLES}\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n" + '\n'.join(events) + '\n')
    out = base / 'renders' / f'{stem}.mp4'
    for o, scale, crf in [(out, '', 14)] + ([(out.with_name(f'{stem}_2160x3840.mp4'), 'scale=2160:3840:flags=lanczos,', 16)] if spec.get('uhd') else []):
        run([FF, '-y', '-v', 'error', '-i', vid, '-i', wav, '-vf', f'{scale}ass={ass}', '-c:v', 'libx264', '-preset', 'slow', '-crf', crf,
             '-tune', 'film', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', FPS, '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-shortest', o])
    srcs = [Path(base, p['src']) for s in segs for p in ([s['top'], s['bottom']] if 'top' in s else [s])]
    min_h = min(probe(p)[1] for p in srcs)
    meta = dict(render=str(out), duration=round(total, 2), cuts=[round(float(x), 2) for x in starts[1:-1]], segments=len(segs),
                payoff_t=at(spec['payoff_t']) if 'payoff_t' in spec else None, min_source_height=min_h, game=spec.get('game'),
                format=spec.get('format'), max_speed=max(p.get('speed', 1) for s in segs for p in ([s['top'], s['bottom']] if 'top' in s else [s])))
    out.with_suffix('.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return out

if __name__ == '__main__':
    build(sys.argv[1], sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == '--out' else None)
