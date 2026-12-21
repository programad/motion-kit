"""Music beds: a light, low background score synthesized in code, for demos and films with no song of their own.
No samples, no service, no licence beyond the kit's own (MIT): anyone who renders the kit gets the same music.

A film asks for one:   BED = True                     (the cozy default)
                       BED = dict(mood='cozy', key='F', bpm=72, seed=1, gain=-20)

The renderer writes it to a WAV and mixes it in. With no voice or song over it, the whole mix sits at BED_LUFS (quiet,
under the picture); under a voice or a song it is `gain` dB below them. Every bed is seeded, so a film sounds the
same on every render, and it fades in and out with the film.

    python -m motionkit.music out/bed.wav 30 [mood]      # listen to (or measure) one bed on its own
"""
import sys
import wave
import numpy as np

SR = 44100
BED_LUFS = -24           # a demo with only the bed: low, a feeling under the picture, never a song
NOTES = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8,
         'Ab': 8, 'A': 9, 'A#': 10, 'Bb': 10, 'B': 11}

# moods: (chords as scale-degree stacks in semitones from the key, bpm, swing of the arpeggio, hats on/off)
MOODS = {
    'cozy':   ([(0, 4, 7, 11), (9, 12, 16, 19), (5, 9, 12, 16), (7, 11, 14, 17)], 72, .08, True),   # Imaj7 vi7 IVmaj7 V7
    'warm':   ([(0, 4, 7, 14), (5, 9, 12, 16), (2, 5, 9, 12), (7, 11, 14, 17)], 66, .06, False),   # Iadd9 IVmaj7 ii7 V7
    'bright': ([(0, 4, 7, 11), (2, 5, 9, 12), (4, 7, 11, 14), (5, 9, 12, 16)], 84, .04, True),     # I ii iii IV
    'dreamy': ([(0, 4, 7, 11), (5, 9, 12, 16), (9, 12, 16, 19), (5, 9, 12, 14)], 60, .1, False),   # I IV vi IVadd9
}
PENTA = (0, 2, 4, 7, 9)


def _hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _lowpass(x, cutoff):
    """a gentle low-pass in the frequency domain (cutoff in Hz, soft roll-off)"""
    X = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(X * (g[:, None] if X.ndim == 2 else g), n=len(x), axis=0)


def _reverb(x, seconds=1.8, mix=.28, seed=0):
    """a soft room: the dry sound plus a convolution with decaying, darkened noise"""
    rng = np.random.default_rng(seed)
    n = int(SR * seconds)
    ir = rng.standard_normal((n, 2)) * np.exp(-np.arange(n) / SR * 4.2)[:, None]
    ir = _lowpass(ir, 3500)
    ir /= np.abs(ir).sum(axis=0) ** .5 * 6
    L = len(x) + n
    N = 1 << (L - 1).bit_length()
    wet = np.fft.irfft(np.fft.rfft(x, N, axis=0) * np.fft.rfft(ir, N, axis=0), N, axis=0)[:len(x)]
    return x * (1 - mix) + wet * mix


def _keys(f, n, vel=1.0):
    """an electric-piano note: a soft tine and a warm body, both decaying"""
    t = np.arange(n) / SR
    env = np.minimum(1, t / .008) * np.exp(-t * 1.7)
    tine = np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t * 7) * .22
    body = np.sin(2 * np.pi * f * t + .6 * np.sin(2 * np.pi * f * t) * np.exp(-t * 3))
    return (body + tine) * env * vel


def _pad(f, n, detune=.0025):
    """a slow pad: three detuned sines, a long swell in and out"""
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * (1 + d) * t + ph) for d, ph in ((-detune, 0), (0, 1.3), (detune, 2.1)))
    d = n / SR
    a = np.minimum(1, t / (d * .18)) * np.clip((d - t) / (d * .45), 0, 1) ** 1.5
    return s / 3 * a


def _bass(f, n):
    """a round bass note: a sine with a little second harmonic, a soft attack and a long natural decay"""
    t = np.arange(n) / SR
    env = np.minimum(1, t / .02) * np.exp(-t * 1.6) * np.clip((n / SR - t) / .08, 0, 1)
    return (np.sin(2 * np.pi * f * t) + .25 * np.sin(4 * np.pi * f * t)) * env


def bed(dur, path, mood='cozy', key='F', bpm=None, seed=0):
    """write a music bed of `dur` seconds to a stereo WAV at `path`: chords on soft keys and a pad, a round bass,
    a sparse pentatonic tune, quiet brushed hats, a soft room; it fades in and out. Returns path."""
    chords, bpm0, swing, hats = MOODS[mood]
    bpm = bpm or bpm0
    beat = 60 / bpm
    bar = beat * 4
    root = 53 + NOTES[key] - NOTES['F']          # F3 by default
    rng = np.random.default_rng(seed)
    n = int(SR * (dur + 2.5))
    out = np.zeros((n, 2))

    def put(snd, t, gain=1.0, pan=0.0):
        a = max(0, int(t * SR))
        if a >= n:
            return
        b = min(n, a + len(snd))
        out[a:b, 0] += snd[:b - a] * gain * (1 - pan) * .5
        out[a:b, 1] += snd[:b - a] * gain * (1 + pan) * .5

    bars = int(np.ceil(dur / bar)) + 1
    tune_last = 2
    for i in range(bars):
        t0 = i * bar
        ch = chords[i % len(chords)]
        for j, iv in enumerate(ch):                                   # the pad holds the chord for the bar
            put(_pad(_hz(root + iv + 12), int(bar * 1.6 * SR)), t0 - bar * .1, .09, (-.4, .4, -.2, .2)[j])
        for k, at in ((0, 0), (1, 2.5)):                              # a round bass under it: beat 1 and the and of 3
            put(_bass(_hz(root + ch[0] - 12 + (7 if k and rng.random() < .4 else 0)), int(beat * 2.4 * SR)),
                t0 + at * beat, .3 if k == 0 else .2)
        for k in range(8):                                            # the keys break the chord in eighths
            if rng.random() < .3 and k % 2:
                continue
            iv = ch[(k * 3 + i) % len(ch)] + (12 if k >= 4 and rng.random() < .5 else 0)
            tt = t0 + k * beat / 2 + (swing * beat / 2 if k % 2 else 0) + rng.normal(0, .006)
            put(_keys(_hz(root + 12 + iv), int(beat * 2.5 * SR), .55 + .25 * rng.random()), tt, .09,
                (-.25 if k % 2 else .25))
        for k in range(4):                                            # a sparse tune on top, mostly steps
            if rng.random() < .45:
                continue
            tune_last = int(np.clip(tune_last + rng.choice((-1, -1, 0, 1, 1, 2, -2)), 0, 9))
            note = root + 24 + PENTA[tune_last % 5] + 12 * (tune_last // 5)
            put(_keys(_hz(note), int(beat * 3 * SR), .5), t0 + k * beat + rng.normal(0, .01), .07, .1)
        if hats:                                                      # brushed hats on the off-beats, very low
            for k in range(4):
                m = int(.09 * SR)
                h = rng.uniform(-1, 1, m) * np.exp(-np.arange(m) / SR * 45)
                h = np.diff(h, prepend=0)
                put(h, t0 + k * beat + beat / 2 + swing * beat / 2, .03 + .01 * rng.random(), .3)
    out = _lowpass(out, 5200)                                         # warm, nothing bright or sharp
    out = _reverb(out, seed=seed)
    t = np.arange(n) / SR
    fade = np.minimum(1, t / 1.8) * np.clip((dur - t) / 2.5, 0, 1)
    out = out[:int(SR * dur)] * fade[:int(SR * dur), None]
    peak = np.abs(out).max() or 1
    out = out / peak * .7
    pcm = (out * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


def grid(dur, mood='cozy', bpm=None):
    """the beats and bar lines of a bed, exactly as bed() lays them down: {'beats': [...], 'bars': [...], 'bpm': n}.
    A bed made in code knows its own beats, so a demo cuts on them without guessing. (The beat finder, run on a bed,
    locks onto its off-beat hats and keys: the bass and the chords change on these.) Use timing.Track(**grid(...))"""
    bpm = bpm or MOODS[mood][1]
    beat = 60 / bpm
    n = int(dur / beat) + 1
    beats = [round(i * beat, 4) for i in range(n) if i * beat <= dur]
    return {'beats': beats, 'bars': beats[::4], 'bpm': bpm}


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit('usage: python -m motionkit.music out/bed.wav <seconds> [' + ' | '.join(MOODS) + ']')
    p, d = sys.argv[1], float(sys.argv[2])
    print(bed(d, p, sys.argv[3] if len(sys.argv) > 3 else 'cozy'))
