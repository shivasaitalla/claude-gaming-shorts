#!/usr/bin/env python3
"""Beat/energy map of a song or trailer, for cutting picture on the music.
Run: .venv/bin/python tools/beats.py <media> [out.json]
Prints tempo, beat times, downbeat guesses, energy per second, and the biggest energy jumps (drops/hits)."""
import json, subprocess, sys
import numpy as np

FF = '/opt/homebrew/opt/ffmpeg-full/bin/ffmpeg'
SR, HOP, NFFT = 22050, 512, 2048


def load(path):
    raw = subprocess.run([FF, '-v', 'error', '-i', path, '-vn', '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def onset_env(y):
    n = 1 + (len(y) - NFFT) // HOP
    frames = np.lib.stride_tricks.as_strided(y, (n, NFFT), (y.strides[0] * HOP, y.strides[0]))
    mag = np.log1p(np.abs(np.fft.rfft(frames * np.hanning(NFFT), axis=1)) * 10)
    flux = np.maximum(np.diff(mag, axis=0), 0).sum(1)
    flux = np.r_[0, flux]
    return (flux - flux.mean()) / (flux.std() + 1e-9)


def tempo(env, lo=70, hi=180):
    fps = SR / HOP
    ac = np.correlate(env, env, 'full')[len(env) - 1:]
    lags = np.arange(int(fps * 60 / hi), int(fps * 60 / lo))
    lag = lags[np.argmax(ac[lags])]
    return 60 * fps / lag, lag


def beats(env, lag):
    # ponytail: fixed-period phase search, not dynamic-programming tracking; fine for steady trailer/pop tempos,
    # use librosa.beat if a song drifts.
    phase = max(range(lag), key=lambda p: env[p::lag].sum())
    idx = np.arange(phase, len(env), lag)
    # snap each grid beat to the strongest onset within +-10% of a period
    w = max(1, lag // 10)
    snapped = [i - w + int(np.argmax(env[max(0, i - w):i + w + 1])) if i - w >= 0 else i for i in idx]
    return np.array(snapped) * HOP / SR


def main(path, out=None):
    y = load(path)
    env = onset_env(y)
    bpm, lag = tempo(env)
    bt = beats(env, lag)
    rms = np.array([np.sqrt(np.mean(y[i:i + SR] ** 2)) for i in range(0, len(y), SR)])
    db = 20 * np.log10(rms + 1e-6)
    jumps = sorted(((float(db[i] - db[i - 1]), i) for i in range(1, len(db))), reverse=True)[:8]
    # 4-beat bars: downbeat = beat phase (of 4) with the most onset energy
    strength = [env[(bt[k::4] * SR / HOP).astype(int)].sum() for k in range(4)]
    down = bt[int(np.argmax(strength))::4]
    res = {'file': path, 'duration': round(len(y) / SR, 2), 'bpm': round(bpm, 1),
           'beats': [round(float(t), 3) for t in bt], 'downbeats': [round(float(t), 3) for t in down],
           'energy_db_per_s': [round(float(v), 1) for v in db],
           'biggest_jumps': [{'t': i, 'jump_db': round(j, 1)} for j, i in jumps]}
    if out:
        json.dump(res, open(out, 'w'), indent=1)
    print(f"{path}: {res['duration']}s, ~{res['bpm']} BPM, {len(bt)} beats")
    print('downbeats:', ' '.join(f'{t:.2f}' for t in down[:40]))
    print('energy dB/s:', ' '.join(f'{i}:{v:.0f}' for i, v in enumerate(db)))
    print('biggest jumps:', ', '.join(f"{d['t']}s +{d['jump_db']}dB" for d in res['biggest_jumps']))
    return res


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
