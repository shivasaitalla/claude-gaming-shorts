#!/usr/bin/env python3
"""Hybrid short-form analysis. Every frame is measured (cuts, motion, brightness, saturation, localized change);
every visually distinct frame becomes a keyframe (OCR'd + tiled with timestamps for visual review);
speech gets a word-level Whisper transcript.
Run: .venv/bin/python analyze_reels.py <videos_dir> <out_dir>"""
import json, subprocess, sys
from pathlib import Path
import numpy as np

FF, FP = '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg', '/opt/homebrew/opt/ffmpeg-full/bin/ffprobe'
OCR = Path(__file__).with_name('ocr')
W, H = 90, 160                 # analysis raster (every frame)
GX, GY = 6, 10                 # block grid for localized change (captions, stickers, b-roll windows)
BLOCK_T, MIN_GAP, FORCE_EVERY = 40, 0.4, 2.5   # keyframe: any block changes > BLOCK_T vs last keyframe (>= MIN_GAP s apart), every cut, or every 2.5s

def probe(v):
    s = json.loads(subprocess.run([FP, '-v', 'error', '-show_entries', 'stream=codec_type,r_frame_rate,width,height:format=duration',
                                   '-of', 'json', v], capture_output=True, text=True).stdout)
    vs = next(x for x in s['streams'] if x['codec_type'] == 'video')
    n, d = map(int, vs['r_frame_rate'].split('/'))
    return n / d, float(s['format']['duration'])

def frame_metrics(v):
    p = subprocess.Popen([FF, '-v', 'error', '-i', v, '-vf', f'scale={W}:{H}:flags=area', '-fps_mode', 'passthrough',
                          '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    raw = np.frombuffer(p.stdout.read(), np.uint8).reshape(-1, H, W, 3).astype(np.float32)
    p.wait()
    luma = raw @ np.array([0.299, 0.587, 0.114], np.float32)
    mx, mn = raw.max(-1), raw.min(-1)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1), 0).mean((1, 2)) * 100
    diff = np.r_[0, np.abs(np.diff(luma, axis=0)).mean((1, 2))]
    blocks = luma.reshape(len(luma), GY, H // GY, GX, W // GX).mean((2, 4))     # per-frame block means
    return luma.mean((1, 2)), sat, diff, blocks

def detect(fps, diff, blocks):
    n = len(diff)
    med = np.array([np.median(diff[max(0, i - 6):i + 7]) for i in range(n)])
    # a cut is a one-frame spike: big vs local median AND both neighbours much smaller (sustained motion isn't a cut);
    # catches talking-head jump cuts where framing barely changes. ponytail: misses dissolves (rare in this genre).
    nb = lambda i: max(diff[i - 1] if i > 1 else 0, diff[i + 1] if i + 1 < n else 0)
    cuts = [i for i in range(1, n) if diff[i] > max(7, 3.5 * med[i]) and nb(i) < 0.5 * diff[i]]
    keys, last = [0], 0
    for i in range(1, n):
        if i in cuts:
            keys.append(min(i + 2, n - 1)); last = keys[-1]; continue   # +2 frames: skip transition frames
        gap = (i - last) / fps
        if (gap >= MIN_GAP and np.abs(blocks[i] - blocks[last]).max() > BLOCK_T) or gap >= FORCE_EVERY:
            keys.append(i); last = i
    return cuts, sorted(set(keys))

def transcribe(v, model):
    r = model.transcribe(str(v), word_timestamps=True, condition_on_previous_text=False)
    return [(w['word'].strip(), round(w['start'], 2), round(w['end'], 2)) for s in r['segments'] for w in s['words']]

def run(cmd):
    subprocess.run([str(c) for c in cmd], check=True, capture_output=True)

def dry(vdir):
    for v in sorted(vdir.glob('*.mp4')):
        fps, dur = probe(v); _, _, diff, blocks = frame_metrics(v); cuts, keys = detect(fps, diff, blocks)
        print(f'{v.stem}: {dur:.0f}s cuts={len(cuts)} ({len(cuts)/dur*60:.0f}/min) keys={len(keys)} ({len(keys)/dur:.1f}/s)', flush=True)

def meta(v):
    """(reel id, metadata) from gallery-dl (<file>.mp4.json, has audio track) or yt-dlp (<id>.info.json, has comments)."""
    g = v.with_name(v.name + '.json')
    if g.exists():
        d = json.loads(g.read_text()); date = d['date'][:10].replace('-', '')
        audio = ' - '.join(x for x in (d.get('audio_artist'), d.get('audio_title')) if x) or None
        return f"{date}_{d['post_shortcode']}", dict(url=d.get('post_url'), date=date, caption=d.get('description'), likes=d.get('likes'),
                                                     comments=None, views=None, audio=audio, pinned=d.get('pinned'))
    i = next(v.parent.glob(f'{v.stem}*.info.json'), None)
    d = json.loads(i.read_text()) if i else {}
    disc = d.get('discovery', {})   # set by select_top.py
    return v.stem, dict(url=d.get('webpage_url'), date=d.get('upload_date'), caption=d.get('description') or disc.get('caption'),
                        title=d.get('title'), creator=d.get('channel') or d.get('uploader') or disc.get('owner'),
                        likes=d.get('like_count') or disc.get('likes'), comments=d.get('comment_count') or disc.get('comments'),
                        views=d.get('view_count') or disc.get('views'), audio=d.get('track') or disc.get('audio'), pinned=None,
                        audience=disc.get('subs') or disc.get('followers'), outperf=disc.get('outperf'), source=disc.get('source'),
                        game=disc.get('game'), platform=disc.get('platform'))

def main(vdir, odir):
    import whisper, warnings; warnings.filterwarnings('ignore')
    model = whisper.load_model('small.en')
    odir.mkdir(parents=True, exist_ok=True)
    for v in sorted(vdir.glob('*.mp4')):
        if not v.with_name(v.name + '.json').exists() and not next(v.parent.glob(f'{v.stem}*.info.json'), None):
            continue   # metadata not written yet (download in progress)
        rid, m = meta(v); rd = odir / rid; rd.mkdir(exist_ok=True)
        if (rd / 'summary.json').exists():
            continue
        fps, dur = probe(v)
        luma, sat, diff, blocks = frame_metrics(v)
        cuts, keys = detect(fps, diff, blocks)
        kdir, tdir = rd / 'keys', rd / 'tiles'; kdir.mkdir(exist_ok=True); tdir.mkdir(exist_ok=True)
        lab = "drawtext=fontfile=/System/Library/Fonts/Menlo.ttc:text='%{pts\\:hms}':x=8:y=8:fontsize=34:fontcolor=yellow:box=1:boxcolor=black@0.7"
        for c in range(0, len(keys), 40):   # ffmpeg's expression parser chokes on hundreds of terms
            sel = '+'.join(f'eq(n\\,{k})' for k in keys[c:c + 40])
            run([FF, '-v', 'error', '-y', '-i', v, '-filter_complex', f"[0:v]select='{sel}',split[a][b];[b]scale=320:568,{lab}[l]",
                 '-map', '[a]', '-fps_mode', 'passthrough', '-frame_pts', 1, '-q:v', 3, kdir / 'k%012d.jpg',
                 '-map', '[l]', '-fps_mode', 'passthrough', '-frame_pts', 1, '-q:v', 3, tdir / 't%012d.jpg'])
        for d, pre in [(kdir, 'k'), (tdir, 't')]:
            for i, f in enumerate(sorted(d.glob(f'{pre}*.jpg'), key=lambda x: int(x.stem[1:]))):
                f.rename(d / f'{pre}_{i + 1:04d}.jpg')
        run([FF, '-v', 'error', '-y', '-pattern_type', 'glob', '-i', tdir / 't_*.jpg', '-vf', 'tile=6x2', '-q:v', 3, rd / 'sheet_%03d.jpg'])
        kfiles = sorted(kdir.glob('k_*.jpg'))
        ocr = {}
        for i in range(0, len(kfiles), 50):
            out = subprocess.run([OCR, *map(str, kfiles[i:i + 50])], capture_output=True, text=True).stdout
            for line in out.splitlines():
                d = json.loads(line); ocr[Path(d['file']).name] = [(x['t'], round(x['y'], 3), round(x['h'], 3)) for x in d['lines'] if x['c'] > 0.3]
        words = transcribe(v, model)
        shots = np.diff([0] + cuts + [len(diff)]) / fps
        summary = dict(
            id=rid, **m,
            duration=round(dur, 2), fps=round(fps, 2), frames=len(diff),
            cuts=[round(c / fps, 2) for c in cuts], cuts_per_min=round(len(cuts) / dur * 60, 1),
            shot_len=dict(mean=round(float(shots.mean()), 2), median=round(float(np.median(shots)), 2), max=round(float(shots.max()), 2)),
            first_cut=round(cuts[0] / fps, 2) if cuts else None,
            luma_mean=round(float(luma.mean()), 1), sat_mean=round(float(sat.mean()), 1),
            motion_per_sec=[round(float(diff[int(s * fps):int((s + 1) * fps)].mean()), 2) for s in range(int(dur))],
            speech=dict(first_word=words[0][1] if words else None, words=len(words),
                        wpm=round(len(words) / dur * 60) if words else 0,
                        longest_pause=round(max((b[1] - a[2] for a, b in zip(words, words[1:])), default=0), 2)),
            transcript=' '.join(w for w, _, _ in words), words=words,
            keyframes=[dict(f=k, t=round(k / fps, 2), sheet=i // 12 + 1, tile=i % 12 + 1, ocr=ocr.get(f'k_{i + 1:04d}.jpg', []))
                       for i, k in enumerate(keys)],
        )
        (rd / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False))
        print(f"{rid}: {dur:.1f}s {len(diff)} frames, {len(cuts)} cuts ({summary['cuts_per_min']}/min), {len(keys)} keyframes, "
              f"{len(words)} words ({summary['speech']['wpm']} wpm), first word {summary['speech']['first_word']}s", flush=True)

if __name__ == '__main__':
    dry(Path(sys.argv[1])) if sys.argv[2] == '--dry' else main(Path(sys.argv[1]), Path(sys.argv[2]))
