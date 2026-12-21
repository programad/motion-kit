"""Small synthesized sound effects, mixed quietly under the voice or the song. No samples, no licences.

A film lists cues:   CUES = [(1.36, 'pop'), (9.4, 'whoosh'), (10.0, 'thud', -3), (20.0, 'ding')]
                     (time in seconds, kind, optional gain in dB)

The renderer writes them to one WAV and mixes it in. Keep them sparse and quiet: a cue marks a hit the picture makes.
Every sound is seeded, so the same film sounds the same on every render.
"""
import wave
import numpy as np

SR = 44100


def _env(n, attack=0.005, decay=8.0):
    t = np.arange(n) / SR
    return np.minimum(1, t / attack) * np.exp(-decay * t)


def _noise(n, seed):
    return np.random.default_rng(seed).uniform(-1, 1, n)


def _lowpass(x, k):
    """a cheap one-pole low-pass, k in 0..1 (smaller = darker)"""
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc += k * (v - acc); y[i] = acc
    return y


def pop(seed=0):
    """sound: a short round pop (a thing appears)"""
    n = int(SR * 0.12); t = np.arange(n) / SR
    f = 520 * np.exp(-18 * t) + 180
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 30) * 0.8

def tick(seed=0):
    """sound: a tiny click (a key, a counter step)"""
    n = int(SR * 0.04); t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1900 * t) * _env(n, 0.001, 90) * 0.5

def ding(seed=0):
    """sound: a small bell (good news, a notification)"""
    n = int(SR * 0.9); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * 1318.5 * t) + 0.5 * np.sin(2 * np.pi * 1975.5 * t) + 0.25 * np.sin(2 * np.pi * 2637 * t)) * _env(n, 0.002, 5) * 0.4

def thud(seed=0):
    """sound: a low hit (a thing lands hard)"""
    n = int(SR * 0.35); t = np.arange(n) / SR
    f = 150 * np.exp(-14 * t) + 42
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 11)
    click = _lowpass(_noise(n, seed + 3), 0.25) * _env(n, 0.001, 60) * 0.5
    return (body + click) * 0.9

def whoosh(seed=0):
    """sound: a breath of noise (a thing flies past)"""
    n = int(SR * 0.45); t = np.arange(n) / SR
    x = _lowpass(_noise(n, seed + 5), 0.12)
    shape = np.sin(np.pi * np.clip(t / 0.45, 0, 1)) ** 2
    return x * shape * 1.6

def riser(seed=0):
    """sound: one second of rising tone (before a reveal)"""
    n = int(SR * 1.0); t = np.arange(n) / SR
    f = 220 * 2 ** (t * 2.2)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + _lowpass(_noise(n, seed + 7), 0.3) * 0.35) * (t / 1.0) ** 2

def blip(seed=0):
    """sound: two quick notes (a message, a confirm)"""
    n = int(SR * 0.16); t = np.arange(n) / SR
    f = np.where(t < 0.07, 880, 1320)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.003, 14) * 0.45

def sad(seed=0):
    """sound: a falling, wobbling note (a small failure)"""
    n = int(SR * 0.7); t = np.arange(n) / SR
    f = 392 * 2 ** (-t * 0.9)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * (1 + 0.3 * np.sin(2 * np.pi * 6 * t)) * _env(n, 0.01, 3.5) * 0.4

KINDS = {'pop': pop, 'tick': tick, 'ding': ding, 'thud': thud, 'whoosh': whoosh, 'riser': riser, 'blip': blip, 'sad': sad}


def render(cues, dur, path):
    """write every cue into one stereo WAV of length dur"""
    out = np.zeros(int(SR * (dur + 1.5)))
    for i, cue in enumerate(cues):
        t, kind = cue[0], cue[1]
        db = cue[2] if len(cue) > 2 else 0.0
        snd = KINDS[kind](seed=i)
        if kind == 'riser':             # a riser ENDS on its cue
            t -= len(snd) / SR
        a = int(t * SR)
        snd = snd[max(0, -a):]          # what would sound before the film starts is cut off: the rest stays on its time
        a = max(0, a)
        b = min(len(out), a + len(snd))
        if b > a:
            out[a:b] += snd[:b - a] * 10 ** (db / 20)
    out = np.tanh(out * 0.9)            # a soft limiter
    pcm = (out[:int(SR * dur)] * 32767 * 0.8).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(np.repeat(pcm, 2).tobytes())
    return path
