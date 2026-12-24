"""Find the beats and the bar lines of a song, with numpy and ffmpeg only.

    python -m motionkit.beats song.mp3 timing/song            # writes timing/song/beats.json
    python -m motionkit.beats song.mp3 timing/song --bpm 128  # if you know the tempo (your music tool often says)
    python -m motionkit.beats song.mp3 timing/song --downbeat 2   # if the bars start one beat late, shift them
    python -m motionkit.beats song.mp3 --score timing/song/beats.json  # how well an existing beat map fits the song
    python -m motionkit.beats song.mp3 timing/song --stem drums.wav   # the beats from the drum stem, the bars from the mix
    python -m motionkit.beats song.mp3 timing/song --stem drums.wav --strip out/hits.png   # and a picture of three hits
    python -m motionkit.beats --check                         # the self-check, on synthetic audio

How: an onset envelope (how much new sound arrives in each 12 ms), the tempo from its autocorrelation, then the
chain of beats that best follows the envelope at that tempo (dynamic programming, after D. Ellis, 2007). Bar lines
are the every-fourth-beat phase with the most bass. It suits music with a steady pulse.

Nobody has to listen to check it: the fit score is how much stronger the onsets are at the beats than at the
song's average moment (1 = chance). The examples' maps score 2.8 to 3.7; a plain tempo grid laid from their first
beat scores 0.6 to 1.6 and drifts as much as a second off by the end of a song. The same beats moved half a beat
later must score lower, or the map sits on the off-beats: the tool prints both and warns. If your music tool gives
you its own beat map, score that too and keep the better one.

With a drum stem (`--stem`, the same length as the mix and starting with it), the tempo and the bar lines still come
from the mix, and the beats are tracked on the stem's onsets at that tempo: cleaner hits for camera punches and
effect hits. It prints the fit line of both maps, and how far the mix's bar lines sit from the stem's beats;
beats.json says which one its beats came from (`"onsets": "mix"` or `"stem"`). `--strip` draws three hits: the frames of a
camera punch set on the beat (`Camera.punch`), and under them how loud the new sound is in the mix and in the stem.
"""
import argparse, json, os, subprocess, tempfile, wave
import numpy as np

SR, HOP, NFFT = 22050, 256, 1024
LEAD = 0.028         # s: a hit shows in the envelope this long before it sounds, because each 46 ms window already holds the
                     # sound that starts at its end. Measured on drum hits placed by hand (check()) and on real songs
                     # against a map from the music tool itself; every beat time below is corrected by it


def load_audio(path):
    """the file as mono samples at 22 kHz (ffmpeg decodes it)"""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def spectrogram(x):
    """how loud each frequency is, every 12 ms"""
    n = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    return np.abs(np.fft.rfft(x[idx] * np.hanning(NFFT), axis=1))


def onset_envelope(mag):
    """how much NEW sound arrives in each 12 ms: its peaks are drum hits and note starts"""
    logm = np.log1p(30 * mag)
    flux = np.maximum(0, np.diff(logm, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    k = 43                                           # about half a second
    local = np.convolve(flux, np.ones(k) / k, 'same')
    env = np.maximum(0, flux - local)
    return env / (env.std() + 1e-9)


def tempo(env, bpm=None):
    """beats a minute: the spacing at which the onset curve best repeats (70 to 190, or within 4 % of a given bpm)"""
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
    """the beat times: the chain of onsets that is strongest while staying evenly spaced at this tempo"""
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
    # the chain starts up to two beats into the song: walk it back over the hits before it
    beats, strong = beats[::-1], np.median(env[beats])
    while len(beats) > 2:
        want = beats[0] - (beats[min(8, len(beats) - 1)] - beats[0]) / min(8, len(beats) - 1)
        lo, hi = int(round(want - 0.08 * period)), int(round(want + 0.08 * period)) + 1
        if lo < 0:
            break
        j = lo + int(np.argmax(env[lo:hi]))
        if env[j] < 0.3 * strong:
            break                                        # nothing is played there: the song has not started
        beats.insert(0, j)
    return np.array(beats) * HOP / SR + LEAD


def _frame(times, n):
    """the envelope frames where these times show"""
    return np.clip(np.round((np.asarray(times, dtype=float) - LEAD) * SR / HOP).astype(int), 0, n - 1)


def bars(beats, mag, phase=None):
    """every fourth beat. The phase is the one whose beats carry the most bass (the kick on the one)."""
    low = mag[:, 1:8].sum(axis=1)                    # up to about 170 Hz
    low = np.maximum(0, np.diff(np.concatenate([[0], low])))
    idx = _frame(beats, len(low))
    strength = np.array([low[max(0, i - 2):i + 4].max() for i in idx])
    if phase is None:
        phase = int(np.argmax([strength[p::4].mean() for p in range(4)]))
    return beats[phase::4], phase


def fit(env, beats):
    """how much stronger the onsets are at these beats than at an average moment: 1 = no better than chance"""
    near = np.lib.stride_tricks.sliding_window_view(np.pad(env, 2), 5).max(axis=1)   # the strongest onset within 25 ms
    idx = _frame(beats, len(env))
    return float(near[idx].mean() / (near.mean() + 1e-9))


def shift(env, beats):
    """seconds from these beats to the hits, over the whole song: near 0 for a good map, 0.03 for one that is a frame early"""
    idx = _frame(beats, len(env))
    steps = range(-6, 7)
    k = [float(env[np.clip(idx + s, 0, len(env) - 1)].mean()) for s in steps]
    return steps[int(np.argmax(k))] * HOP / SR


def fit_report(env, beats):
    """the fit of a beat map, the fit of the same beats half a beat later, and a warning when the second is higher or
    when the whole map runs early or late"""
    b = np.asarray(beats, dtype=float)
    on, off = fit(env, b), fit(env, b + np.median(np.diff(b)) / 2)
    warn = '' if on > off else '\n  WARNING: it fits better half a beat later, so it is on the off-beats. Try --bpm or another map.'
    late = shift(env, b)
    if not warn and abs(late) > 0.018:
        warn = f'\n  WARNING: the hits come {abs(late) * 1000:.0f} ms {"after" if late > 0 else "before"} these beats, all through the song. Make the map again.'
    return f'fit {on:.2f} (the same beats half a beat later: {off:.2f}; 1 = chance){warn}'


def analyse(path, bpm=None, downbeat=None, stem=None):
    """a song file to {bpm, beats, bars}. stem: a drum stem of the same song; its onsets give the beats, the mix
    still gives the tempo and the bar lines"""
    x = load_audio(path)
    mag = spectrogram(x)
    env = onset_envelope(mag)
    bpm = tempo(env, bpm)
    b = track(env, bpm)
    br, phase = bars(b, mag, None if downbeat is None else (downbeat - 1) % 4)
    d = {'bpm': round(float(bpm), 2), 'duration': round(len(x) / SR, 3), 'downbeat_phase': int(phase) + 1,
         'onsets': 'mix', 'fit': fit_report(env, b)}
    if stem:
        xs = load_audio(stem)
        env_s = onset_envelope(spectrogram(xs))
        bs = track(env_s, bpm)                           # the mix's tempo, the stem's hits
        d.update(onsets='stem', fit_mix=d.pop('fit'), fit=fit_report(env_s, bs),
                 bar_gap=round(float(max(np.abs(bs - t).min() for t in br)), 3),
                 length_gap=round(abs(len(xs) - len(x)) / SR, 3))
        b = bs
    d.update(beats=[round(float(v), 3) for v in b], bars=[round(float(v), 3) for v in br])
    return d


def report_lines(d):
    """the fit lines to print for an analysis: one for the mix, and one for the stem when there is one"""
    if d['onsets'] == 'mix':
        return [d['fit']]
    out = [f"mix:  {d['fit_mix']}", f"stem: {d['fit']}   <- the beats in beats.json",
           f"bars: the mix's; the farthest is {d['bar_gap']:.3f}s from a stem beat"]
    if d['bar_gap'] > 0.05:
        out.append('  WARNING: a bar line sits more than 0.05 s from every stem beat. Is the stem aligned with the mix?')
    if d['length_gap'] > 0.1:
        out.append(f"  WARNING: the stem and the mix differ in length by {d['length_gap']:.2f}s; they should start together.")
    return out


def hits(d, env, n=3):
    """n beats to look at: the hardest hit of each n-th of the song (the ends left out), by this onset envelope"""
    b = np.asarray(d['beats'])
    b = b[(b > 1.0) & (b < d['duration'] - 1.0)]
    k = env[_frame(b, len(env))]
    return [float(part[np.argmax(k[i])]) for part, i in zip(np.array_split(b, n), np.array_split(np.arange(len(b)), n)) if len(part)]


def strip(path, audio, d, stem=None, frames=(-3, -1, 0, 1, 3, 6, 10), tw=250):
    """the review strip: a row for each of three hits. Its pictures are the frames round the beat (30 a second) of a card under
    a Camera.punch set on that beat; under them the onsets of the mix (grey) and of the stem (yellow), the beat's line and
    a dot where the hit itself sounds. A good map has the dot on the line and the biggest picture on `the beat`"""
    import cairo
    from . import camera, core as C
    parts = ((audio, (0.6, 0.6, 0.66, 1)), (stem, (1, 0.77, 0.2, 1)))
    envs = [(onset_envelope(spectrogram(load_audio(f))), col) for f, col in parts if f]
    env = envs[-1][0]
    at = hits(d, env)
    th, gh, pad = tw * 9 // 16, 90, 8
    w, rh = len(frames) * (tw + pad) + pad, th + gh + 44
    out = cairo.ImageSurface(cairo.FORMAT_RGB24, w, rh * len(at) + pad)
    ctx = cairo.Context(out)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    light = (0.9, 0.9, 0.9, 1)
    for r, b in enumerate(at):
        cam, y = camera.Camera().punch(b, 0.14), pad + r * rh
        for i, f in enumerate(frames):
            z = cam.view(b + f / 30)[0]
            ctx.save(); ctx.rectangle(pad + i * (tw + pad), y, tw, th); ctx.clip()
            ctx.set_source_rgb(0.2, 0.22, 0.3); ctx.paint()
            ctx.translate(pad + i * (tw + pad) + tw / 2, y + th / 2); ctx.scale(z, z)
            C.rrect(ctx, -tw * 0.36, -th * 0.36, tw * 0.72, th * 0.72, 12)
            ctx.set_source_rgba(*(envs[-1][1] if f == 0 else light)); ctx.fill()
            C.text(ctx, f'{z:.2f}x', 0, 12, 34, (0.12, 0.12, 0.14, 1), 'mono')
            ctx.restore()
            C.text(ctx, f'the beat {b:.2f}s' if f == 0 else f'{f:+d} fr', pad + i * (tw + pad) + 2, y + th + 18, 14, light, 'mono', 'l')
        t0, t1, gy = b - 0.35, b + 0.35, y + th + 24 + gh                       # the sound: 0.7 s across the whole row
        x = lambda t: pad + (t - t0) / (t1 - t0) * (w - 2 * pad)
        C.line(ctx, [(x(b), gy - gh), (x(b), gy)], light, 2)
        for e, col in envs:
            fr = np.arange(max(0, int((t0 - LEAD) * SR / HOP)), min(len(e), int((t1 - LEAD) * SR / HOP)))
            top = e[fr].max() + 1e-9
            C.line(ctx, [(x(j * HOP / SR + LEAD), gy - 4 - (gh - 16) * e[j] / top) for j in fr], col, 3)
        near = np.arange(*np.clip([int((b - 0.08 - LEAD) * SR / HOP), int((b + 0.08 - LEAD) * SR / HOP) + 1], 0, len(env)))
        hit = float(near[np.argmax(env[near])] * HOP / SR + LEAD)
        C.circle(ctx, x(hit), gy - gh + 10, 7, envs[-1][1])
        C.text(ctx, f'the hit sounds {round((hit - b) * 1000) + 0:+d} ms from the beat', w - pad - 4, gy - gh + 16, 14, light, 'mono', 'r')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.write_to_png(path)
    return path


def _synth(folder, bpm=120.0, start=0.3, bars_n=12):
    """a synthetic song for the self-check: mix.wav (drums under off-grid chord stabs and noise) and drums.wav (the
    drums alone), with the true beat and bar times"""
    rng = np.random.default_rng(7)
    period = 60 / bpm
    n = int(SR * (start + bars_n * 4 * period + 1.0))
    t = np.arange(n) / SR
    drums, other = np.zeros(n), np.zeros(n)
    beats = start + period * np.arange(bars_n * 4)

    def put(sig, at, burst):
        i = int(at * SR)
        k = min(len(burst), n - i)
        sig[i:i + k] += burst[:k]
    u = np.arange(int(0.25 * SR)) / SR
    kick = np.sin(2 * np.pi * (55 + 60 * np.exp(-u * 30)) * u) * np.exp(-u * 12)
    snare = rng.standard_normal(len(u)) * np.exp(-u * 25) * 0.6
    for j, bt in enumerate(beats):
        put(drums, bt, kick if j % 4 == 0 else snare if j % 2 else 0.5 * kick)
        if j % 4 == 0:                                   # a bass note on the one
            put(other, bt, 0.5 * np.sin(2 * np.pi * 70 * u) * np.exp(-u * 4))
    v = np.arange(int(0.4 * SR)) / SR
    for at in rng.uniform(start, t[-1] - 0.5, bars_n * 3):   # chord stabs with no regard for the beat
        put(other, at, 0.12 * sum(np.sin(2 * np.pi * f * v) for f in (330, 415, 494, 660)) * np.exp(-v * 6))
    other += 0.05 * rng.standard_normal(n)
    paths = {}
    for name, sig in (('mix', drums + other), ('drums', drums)):
        sig = sig / np.abs(sig).max() * 0.9
        paths[name] = os.path.join(folder, name + '.wav')
        with wave.open(paths[name], 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((sig * 32767).astype('<i2').tobytes())
    return paths, beats, beats[::4]


def check():
    """the self-check on synthetic audio: the stem path gives beats on the drum hits and bars from the mix, and
    reports both fit lines; the mix-only path is unchanged. Returns the problems found ([] = pass)"""
    bad = []
    with tempfile.TemporaryDirectory() as folder:
        paths, true_beats, true_bars = _synth(folder)

        def off(found, truth):                           # how far each true time is from the nearest found one
            found = np.asarray(found)
            return np.array([np.abs(found - v).min() for v in truth])
        d = analyse(paths['mix'], stem=paths['drums'])
        lines = report_lines(d)
        print('\n'.join(lines))
        if d['onsets'] != 'stem' or 'fit_mix' not in d:
            bad.append('the stem analysis does not say its beats came from the stem, or lost the mix fit line')
        if not (len(lines) >= 3 and lines[0].startswith('mix:') and lines[1].startswith('stem:')):
            bad.append('the report does not print the fit line of both maps')
        if abs(d['bpm'] - 120) > 1.5:
            bad.append(f"tempo {d['bpm']} is not 120")
        late = np.median([np.asarray(d['beats'])[np.abs(np.asarray(d['beats']) - v).argmin()] - v for v in true_beats])
        if abs(late) > 0.012:                            # one hop: early or late as a whole, every cut would be too
            bad.append(f'the beats sit {late * 1000:+.0f} ms from the drum hits as a whole')
        if abs(d['beats'][0] - true_beats[0]) > 0.05:
            bad.append(f"the first beat is at {d['beats'][0]}s, the first drum hit at {true_beats[0]:.3f}s")
        e = off(d['beats'], true_beats[1:-1])
        if np.percentile(e, 90) > 0.05:                  # a cut sits within 0.05 s of a beat (docs/RULES.md)
            bad.append(f'stem beats off the drum hits: 90 % within {np.percentile(e, 90):.3f}s (want 0.05)')
        e = off(d['bars'], true_bars[1:-1])
        if e.max() > 0.05:
            bad.append(f'bars off the downbeats by up to {e.max():.3f}s')
        if d['bar_gap'] > 0.05 or d['length_gap'] > 0.1:
            bad.append('a stem warning on an aligned stem of the same length')
        if 'WARNING' in d['fit']:
            bad.append('the stem map fits better half a beat later')
        late = os.path.join(folder, 'late.wav')            # the same stem 0.2 s late must be called out
        y = np.concatenate([np.zeros(int(0.2 * SR), np.float32), load_audio(paths['drums'])])
        with wave.open(late, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((y * 32767).astype('<i2').tobytes())
        d2 = analyse(paths['mix'], stem=late)
        if sum('WARNING' in x for x in report_lines(d2)) < 2:
            bad.append('a stem 0.2 s late is not warned about (bar lines and length)')
        m = analyse(paths['mix'])
        moved = np.median([np.asarray(d2['beats'])[np.abs(np.asarray(d2['beats']) - v).argmin()] - v
                           for v in m['beats'][2:-2]])
        if abs(moved - 0.2) > 0.03:                      # the beats follow the stem's hits, not the mix's
            bad.append(f'with a stem 0.2 s late the beats moved {moved:.3f}s: they do not come from the stem')
        if m['onsets'] != 'mix' or 'fit_mix' in m or len(report_lines(m)) != 1:
            bad.append('the mix-only analysis changed shape')
        if m['bars'] != d['bars']:
            bad.append('the bars with a stem are not the mix bars')
    print('beats check:', 'clean' if not bad else '\n  '.join(['problems'] + bad))
    return bad


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='beats.json for a song')
    ap.add_argument('audio', nargs='?'); ap.add_argument('out_dir', nargs='?')
    ap.add_argument('--bpm', type=float, help='the tempo, if you know it (searched within 4 %%)')
    ap.add_argument('--downbeat', type=int, help='which beat (1-4) of the tracked beats is the first of a bar')
    ap.add_argument('--stem', metavar='DRUMS', help='a drum stem of the song: beats from its onsets, bars from the mix')
    ap.add_argument('--strip', metavar='PNG', help='also draw three hits: a camera punch on the beat, over the onsets')
    ap.add_argument('--score', metavar='BEATS_JSON', help='only score an existing beat map against the song')
    ap.add_argument('--check', action='store_true', help='the self-check, on synthetic audio')
    a = ap.parse_args()
    if a.check:
        raise SystemExit(1 if check() else 0)
    if not a.audio:
        ap.error('give the song file')
    if a.score:
        with open(a.score, encoding='utf-8') as f:
            b = json.load(f)['beats']
        for name, path in [('mix', a.audio)] + ([('stem', a.stem)] if a.stem else []):
            env = onset_envelope(spectrogram(load_audio(path)))
            print(f"{len(b)} beats in {a.score}{', against the ' + name if a.stem else ''}: {fit_report(env, b)}")
        raise SystemExit(0)
    if not a.out_dir:
        ap.error('give the folder to write beats.json into')
    d = analyse(a.audio, a.bpm, a.downbeat, a.stem)
    lines = report_lines(d)
    if a.strip:
        lines.append(f'three hits: {strip(a.strip, a.audio, d, a.stem)}')
    d = {k: v for k, v in d.items() if k not in ('fit', 'fit_mix', 'bar_gap', 'length_gap')}
    os.makedirs(a.out_dir, exist_ok=True)
    with open(os.path.join(a.out_dir, 'beats.json'), 'w') as f:
        json.dump(d, f)
    gaps = np.diff(d['beats'])
    print(f"{d['bpm']} bpm, {len(d['beats'])} beats, {len(d['bars'])} bars, first beat {d['beats'][0]}s, "
          f"beat gap {gaps.mean():.3f}s +/- {gaps.std():.3f}s -> {a.out_dir}/beats.json")
    print('\n'.join(lines))
