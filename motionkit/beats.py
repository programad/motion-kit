"""Find the beats and the bar lines of a song, with numpy and ffmpeg only.

    python -m motionkit.beats song.mp3 timing/song            # writes timing/song/beats.json
    python -m motionkit.beats song.mp3 timing/song --bpm 128  # if you know the tempo (your music tool often says)
    python -m motionkit.beats song.mp3 timing/song --downbeat 2   # if the bars start one beat late, shift them

How: an onset envelope (how much new sound arrives in each 12 ms), the tempo from its autocorrelation, then the
chain of beats that best follows the envelope at that tempo (dynamic programming, after D. Ellis, 2007). Bar lines
are the every-fourth-beat phase with the most bass. It suits music with a steady pulse; check the result by
looking at where your cuts fall, and trust your music tool's own beat map over this one if it gives you one.
"""
import argparse, json, os, subprocess
import numpy as np

SR, HOP, NFFT = 22050, 256, 1024


def load_audio(path):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def spectrogram(x):
    n = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    return np.abs(np.fft.rfft(x[idx] * np.hanning(NFFT), axis=1))


def onset_envelope(mag):
    logm = np.log1p(30 * mag)
    flux = np.maximum(0, np.diff(logm, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    k = 43                                           # about half a second
    local = np.convolve(flux, np.ones(k) / k, 'same')
    env = np.maximum(0, flux - local)
    return env / (env.std() + 1e-9)


def tempo(env, bpm=None):
    fps = SR / HOP
    ac = np.correlate(env, env, 'full')[len(env) - 1:]
    lo, hi = (bpm * 0.96, bpm * 1.04) if bpm else (70, 190)
    lags = np.arange(int(fps * 60 / hi), int(fps * 60 / lo) + 1)
    score = ac[lags].astype(np.float64)
    if not bpm:                                      # prefer tempos near 120 when two fit (60 vs 120 vs 240)
        score *= np.exp(-0.5 * (np.log2((60 * fps / lags) / 120) / 0.9) ** 2)
    best = lags[int(np.argmax(score))]
    # refine between whole frames with the neighbours of the peak
    y0, y1, y2 = ac[best - 1], ac[best], ac[best + 1]
    d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2) if (y0 - 2 * y1 + y2) != 0 else 0.0
    return 60 * fps / (best + d)


def track(env, bpm, tight=400.0):
    fps = SR / HOP
    period = 60 * fps / bpm
    n = len(env)
    score = env.copy().astype(np.float64)
    back = np.full(n, -1)
    lo, hi = int(round(period / 2)), int(round(period * 2))
    offs = np.arange(-hi, -lo + 1)
    pen = -tight * np.log(-offs / period) ** 2
    for i in range(hi, n):
        cand = score[i + offs] + pen
        j = int(np.argmax(cand))
        score[i] = env[i] + cand[j]
        back[i] = i + offs[j]
    i = int(np.argmax(score[-int(period):])) + n - int(period)
    beats = []
    while i >= 0:
        beats.append(i); i = back[i]
    return np.array(beats[::-1]) * HOP / SR


def bars(beats, mag, phase=None):
    """every fourth beat. The phase is the one whose beats carry the most bass (the kick on the one)."""
    fps = SR / HOP
    low = mag[:, 1:8].sum(axis=1)                    # up to about 170 Hz
    low = np.maximum(0, np.diff(np.concatenate([[0], low])))
    idx = np.clip((beats * fps).astype(int), 0, len(low) - 1)
    strength = np.array([low[max(0, i - 2):i + 4].max() for i in idx])
    if phase is None:
        phase = int(np.argmax([strength[p::4].mean() for p in range(4)]))
    return beats[phase::4], phase


def analyse(path, bpm=None, downbeat=None):
    x = load_audio(path)
    mag = spectrogram(x)
    env = onset_envelope(mag)
    bpm = tempo(env, bpm)
    b = track(env, bpm)
    br, phase = bars(b, mag, None if downbeat is None else (downbeat - 1) % 4)
    return {'bpm': round(float(bpm), 2), 'duration': round(len(x) / SR, 3), 'downbeat_phase': int(phase) + 1,
            'beats': [round(float(v), 3) for v in b], 'bars': [round(float(v), 3) for v in br]}


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='beats.json for a song')
    ap.add_argument('audio'); ap.add_argument('out_dir')
    ap.add_argument('--bpm', type=float, help='the tempo, if you know it (searched within 4 %%)')
    ap.add_argument('--downbeat', type=int, help='which beat (1-4) of the tracked beats is the first of a bar')
    a = ap.parse_args()
    d = analyse(a.audio, a.bpm, a.downbeat)
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, 'beats.json'), 'w') as f:
        json.dump(d, f)
    gaps = np.diff(d['beats'])
    print(f"{d['bpm']} bpm, {len(d['beats'])} beats, {len(d['bars'])} bars, first beat {d['beats'][0]}s, "
          f"beat gap {gaps.mean():.3f}s +/- {gaps.std():.3f}s -> {a.out_dir}/beats.json")
