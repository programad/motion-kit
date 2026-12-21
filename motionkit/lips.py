"""Lips: phoneme lip sync for rigged mascots, spoken or sung, English or Portuguese.

    from motionkit import lips
    segs = lips.from_words(words, lang='pt-br')              # words: [(text, t0, t1)] (timing/words.json)
    segs = lips.from_rhubarb('vocal.wav', text, lang='en')   # or from the audio itself (Rhubarb Lip Sync)
    env = lips.envelope('vocal.wav')                         # loudness 0..1 every 10 ms (optional)
    mouth = lips.Lips(segs, env)
    m = mouth.at(t)            # dict(open, width, round, teeth, bite, tongue, k): feed a mouth drawing

Three ways to get the mouth shapes, from cheapest to most faithful:
  'letters'   letters read as sounds (speech.sounds, no tools): wrong on English spelling ("goat" -> g-o-a-t)
  'phonemes'  espeak-ng turns each word into IPA phonemes in its language (en, pt-br and ~100 more); the word's
              time is shared by phoneme weight (stressed and long vowels longer, consonants short), so a sung
              word holds its vowel. Needs `espeak-ng` on PATH (apt install espeak-ng; brew install espeak-ng).
  'rhubarb'   Rhubarb Lip Sync reads the audio (with the text as a hint) and returns timed shapes; best on a dry
              voice, weak on a full song mix. Needs the `rhubarb` binary (RHUBARB env var or PATH).
The shapes are Rhubarb's nine (Preston Blair's set, the cartoon standard): A closed (m b p), B teeth (s t k ee),
C open (e), D wide (a), E round (o), F pucker (oo w), G f/v, H l, X rest.

The mouth never jumps: every parameter chases its target with a critically damped spring (~14 Hz), the target
leads the sound by ANTICIP (lips move before the sound is heard), a closure (A) is held at least CLOSE_MIN so
m/b/p always read, and loudness (if given) scales how far the jaw opens, so a held note breathes and a quiet
syllable stays small.
"""
import functools
import json
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata

import numpy as np

from .rig import Follow

ANTICIP = 0.035       # s the mouth leads the sound
CLOSE_MIN = 0.06      # s a closed-lips shape (A) is held at least
REST_GAP = 0.2        # s of silence that rests the mouth (X)
FOLLOW_HZ = 14.0      # how tightly the mouth follows its targets

# mouth parameters of each shape. open: jaw 0..1; width: corners 0.6..1.3; round: lips pushed out; teeth: upper
# teeth showing; bite: lower lip under the upper teeth (f, v); tongue: tip up behind the teeth (l)
SHAPES = {
    'X': dict(open=0.0, width=1.0, round=0.0, teeth=0.0, bite=0.0, tongue=0.0),
    'A': dict(open=0.0, width=0.92, round=0.0, teeth=0.0, bite=0.0, tongue=0.0),
    'B': dict(open=0.22, width=1.12, round=0.0, teeth=1.0, bite=0.0, tongue=0.0),
    'C': dict(open=0.5, width=1.08, round=0.0, teeth=0.6, bite=0.0, tongue=0.0),
    'D': dict(open=0.95, width=1.02, round=0.0, teeth=0.4, bite=0.0, tongue=0.2),
    'E': dict(open=0.6, width=0.8, round=0.6, teeth=0.0, bite=0.0, tongue=0.0),
    'F': dict(open=0.32, width=0.62, round=1.0, teeth=0.0, bite=0.0, tongue=0.0),
    'G': dict(open=0.16, width=0.98, round=0.0, teeth=1.0, bite=1.0, tongue=0.0),
    'H': dict(open=0.55, width=1.0, round=0.0, teeth=0.5, bite=0.0, tongue=1.0),
}
PARAMS = ('open', 'width', 'round', 'teeth', 'bite', 'tongue')
VOWEL_SHAPES = ('C', 'D', 'E', 'F')

# IPA symbol -> (shape, is_vowel, weight). Multi-letter symbols are matched first.
_IPA = {
    'p': ('A', 0, .8), 'b': ('A', 0, .8), 'm': ('A', 0, .9),
    'f': ('G', 0, 1.), 'v': ('G', 0, 1.),
    'l': ('H', 0, .9), 'ɫ': ('H', 0, .9), 'ʎ': ('H', 0, .9),
    'w': ('F', 0, .8), 'u': ('F', 1, 1.), 'ʊ': ('F', 1, .8), 'ũ': ('F', 1, 1.), 'ʉ': ('F', 1, 1.),
    'o': ('E', 1, 1.), 'ɔ': ('E', 1, 1.), 'õ': ('E', 1, 1.), 'ɜ': ('E', 1, 1.), 'ɝ': ('E', 1, 1.), 'ɚ': ('E', 1, .8),
    'ɒ': ('D', 1, 1.), 'ɑ': ('D', 1, 1.1), 'a': ('D', 1, 1.1), 'æ': ('C', 1, 1.), 'ʌ': ('C', 1, 1.),
    'ɐ': ('C', 1, .9), 'ɐ̃': ('C', 1, 1.),
    'e': ('C', 1, 1.), 'ɛ': ('C', 1, 1.), 'ə': ('C', 1, .6), 'ẽ': ('C', 1, 1.),
    'i': ('B', 1, 1.), 'ɪ': ('B', 1, .8), 'y': ('B', 1, .8), 'ĩ': ('B', 1, 1.), 'j': ('B', 0, .6),
    'ʃ': ('F', 0, 1.), 'ʒ': ('F', 0, 1.), 'tʃ': ('F', 0, 1.1), 'dʒ': ('F', 0, 1.1),
    'θ': ('B', 0, 1.), 'ð': ('B', 0, .8),
    's': ('B', 0, 1.), 'z': ('B', 0, .9), 't': ('B', 0, .6), 'd': ('B', 0, .6), 'n': ('B', 0, .7),
    'ŋ': ('B', 0, .7), 'ɲ': ('B', 0, .7), 'k': ('B', 0, .6), 'ɡ': ('B', 0, .6), 'g': ('B', 0, .6),
    'x': ('C', 0, .8), 'h': ('C', 0, .6), 'ɦ': ('C', 0, .6), 'χ': ('C', 0, .8), 'ʁ': ('C', 0, .8),
    'r': ('B', 0, .5), 'ɾ': ('B', 0, .4), 'ɹ': ('E', 0, .8), 'ʔ': ('X', 0, .3),
}
_SKIP = set('ˈˌːˑ_-.|‿') | {'\u0303', '\u0329', '\u032f', '\u0361', '\u02de'}
CONS_SEC = 0.065      # a consonant at weight 1 lasts about this long (shrinks in a fast word)
CONS_SHARE = 0.55     # consonants never take more than this share of a word


@functools.lru_cache(maxsize=4096)
def ipa(word, lang='en-us'):
    """the IPA of one word from espeak-ng ('' when espeak-ng is missing)"""
    exe = shutil.which('espeak-ng') or shutil.which('espeak')
    if not exe:
        return ''
    # '--' and a closed stdin: a word such as "-se" is a word, not options that leave espeak waiting for input for ever
    r = subprocess.run([exe, '-q', '-v', lang, '--ipa', '--', word], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return r.stdout.strip()


def phones(word, lang='en-us'):
    """[(shape, is_vowel, weight, stressed)] for a word, from its IPA (stress marks raise the next vowel)"""
    s = unicodedata.normalize('NFC', ipa(word, lang))
    out, i, stress = [], 0, False
    while i < len(s):
        ch = s[i]
        if ch in 'ˈˌ':
            stress = ch == 'ˈ'
            i += 1
            continue
        if ch.isspace() or ch in _SKIP:
            if ch == 'ː' and out:                         # a long vowel holds longer
                sh, v, w, st = out[-1]
                out[-1] = (sh, v, w * 1.5, st)
            i += 1
            continue
        hit = None
        for n in (3, 2, 1):
            seg = unicodedata.normalize('NFC', s[i:i + n])
            if seg in _IPA:
                hit, step = _IPA[seg], n
                break
        if hit is None:
            base = unicodedata.normalize('NFD', ch)[0]
            hit, step = _IPA.get(base), 1
        if hit:
            sh, v, w = hit
            if v and stress:
                w *= 1.45
            out.append((sh, bool(v), w, stress if v else False))
            if v:
                stress = False
        i += step
    return out


def _letters(word, lang='en-us'):
    """mouth shapes from the spelling alone, read the way the language is"""
    from .speech import sounds
    m = {'MBP': 'A', 'EE': 'B', 'EH': 'C', 'AA': 'D', 'OH': 'E', 'OO': 'F', 'FV': 'G', 'L': 'H'}
    return [(m[v], bool(is_v), 1.0, False) for v, is_v, *_ in sounds(word, lang)]


def from_words(words, lang='en-us', mode='phonemes'):
    """timed shapes [(t0, t1, shape)] from word timings: [(text, t0, t1)] or objects with .text .t0 .t1.
    mode 'phonemes' (espeak-ng, falls back to letters when missing) or 'letters'."""
    segs = []
    for w in words:
        text, t0, t1 = (w.text, w.t0, w.t1) if hasattr(w, 'text') else w
        text = text.strip()
        ph = phones(text, lang) if mode == 'phonemes' else []
        if not ph:
            ph = _letters(text, lang)
        if not ph:
            continue
        dur = max(t1 - t0, 0.05)
        cw = sum(w for _, v, w, _ in ph if not v)
        vw = sum(w for _, v, w, _ in ph if v)
        cons_t = min(cw * CONS_SEC, dur * (CONS_SHARE if vw else 1.0))
        per_c = cons_t / cw if cw else 0
        per_v = (dur - cons_t) / vw if vw else 0
        t = t0
        for sh, v, wt, _ in ph:
            d = wt * (per_v if v else per_c)
            segs.append([t, t + d, sh])
            t += d
    return _tidy(segs)


def _tidy(segs):
    """merge repeats, hold closures at least CLOSE_MIN, put rests in gaps longer than REST_GAP"""
    out = []
    for s in sorted(segs):
        s = list(s)
        if out and s[0] - out[-1][1] > REST_GAP:
            out.append([out[-1][1], s[0], 'X'])
        elif out and s[0] > out[-1][1]:
            out[-1][1] = s[0]
        if out and out[-1][2] == s[2]:
            out[-1][1] = s[1]
            continue
        out.append(s)
    for i, s in enumerate(out):                         # a closure too short to read borrows from its neighbour
        if s[2] == 'A' and s[1] - s[0] < CLOSE_MIN and i + 1 < len(out):
            grow = CLOSE_MIN - (s[1] - s[0])
            s[1] += grow
            out[i + 1][0] = min(out[i + 1][0] + grow, out[i + 1][1] - 0.01)
    return [tuple(s) for s in out]


def rhubarb_exe():
    """the Rhubarb Lip Sync binary: $RHUBARB or rhubarb on PATH (None when missing)"""
    return os.environ.get('RHUBARB') or shutil.which('rhubarb')


def from_rhubarb(audio, text=None, lang='en', t0=0.0, t1=None):
    """timed shapes from Rhubarb Lip Sync run on the audio (a stretch t0..t1 of it). English uses its speech
    recogniser with the text as a hint; any other language uses its phonetic recogniser."""
    exe = rhubarb_exe()
    if not exe:
        raise RuntimeError('rhubarb not found: set RHUBARB=/path/to/rhubarb (github.com/DanielSWolf/rhubarb-lip-sync)')
    with tempfile.TemporaryDirectory() as td:
        wav = os.path.join(td, 'a.wav')
        cmd = ['ffmpeg', '-v', 'error', '-y', '-ss', str(t0)] + (['-to', str(t1)] if t1 else []) + \
              ['-i', audio, '-ac', '1', '-ar', '16000', wav]
        subprocess.run(cmd, check=True)
        args = [exe, '-q', '-f', 'json', '--extendedShapes', 'GHX', wav]
        if lang.startswith('en'):
            if text:
                dlg = os.path.join(td, 'd.txt')
                open(dlg, 'w').write(text)
                args[1:1] = ['-d', dlg]
        else:
            args[1:1] = ['-r', 'phonetic']
        r = subprocess.run(args, capture_output=True, text=True, check=True)
    cues = json.loads(r.stdout)['mouthCues']
    return [(c['start'] + t0, c['end'] + t0, c['value']) for c in cues]


def envelope(audio, t0=0.0, t1=None, hop=0.01, band=(250, 3800)):
    """(times, loudness 0..1) of the audio every hop seconds, band-passed toward the voice and normalised by the
    95th percentile, so a mouth can open with the sound"""
    cmd = ['ffmpeg', '-v', 'error', '-ss', str(t0)] + (['-to', str(t1)] if t1 else []) + \
          ['-i', audio, '-ac', '1', '-ar', '16000', '-af', f'highpass=f={band[0]},lowpass=f={band[1]}',
           '-f', 's16le', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = int(16000 * hop)
    m = len(x) // n
    rms = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1) + 1e-12)
    db = 20 * np.log10(rms)
    hi = max(np.percentile(db, 95), -50.0) if m else 0.0   # silence is silent: it is not its own loudest moment
    env = np.clip((db - (hi - 30)) / 30, 0, 1)
    return t0 + np.arange(m) * hop, env


class Lips:
    """the mouth at any time: shape targets eased by a damped spring; optional loudness scales the jaw"""

    def __init__(self, segs, env=None, gain=0.75, follow_hz=FOLLOW_HZ, anticip=ANTICIP):
        self.segs = sorted(segs)
        self.starts = [s[0] for s in self.segs]
        self.env, self.gain, self.anticip = env, gain, anticip
        t_start = (self.segs[0][0] - 0.5) if self.segs else 0.0
        self.f = Follow(self._target, freq=follow_hz, zeta=0.95, t0=t_start)

    def shape_at(self, t):
        """the shape name (A..H, X) the track asks for at t"""
        import bisect
        i = bisect.bisect_right(self.starts, t) - 1
        if i < 0 or t >= self.segs[i][1] + REST_GAP:
            return 'X'
        return self.segs[i][2] if t < self.segs[i][1] else 'X'

    def loud(self, t):
        """the loudness 0..1 at t (1 when no envelope was given)"""
        if self.env is None:
            return 1.0
        ts, e = self.env
        return float(np.interp(t, ts, e))

    def _target(self, t):
        sh = self.shape_at(t + self.anticip)
        p = SHAPES[sh]
        v = np.array([p[k] for k in PARAMS], float)
        if self.env is not None and sh not in ('A', 'X'):
            v[0] *= (1 - self.gain) + self.gain * min(1.0, self.loud(t + self.anticip * 0.5) * 1.25)
        return np.r_[v, 0.0 if sh == 'X' else 1.0]

    def at(self, t):
        """the smoothed mouth at t: open, width, round, teeth, bite, tongue, k (0 = rest) and the shape"""
        v = self.f.at(t)
        d = dict(zip(PARAMS + ('k',), (float(x) for x in v)))
        d['open'] = max(d['open'], 0.0)
        d['shape'] = self.shape_at(t + self.anticip)
        return d


def load_words(path, t0=0.0, t1=1e9):
    """[(text, t0, t1)] from a motionkit timing/words.json ({lines: [{words: [[w, s, e]]}]}) or a flat list of
    {w, s, e} dicts, keeping words inside t0..t1"""
    d = json.load(open(path))
    if isinstance(d, dict):
        ws = [tuple(w) for line in d['lines'] for w in line['words']]
    else:
        ws = [(w['w'], w['s'], w['e']) for w in d]
    return [(re.sub(r'[^\w\'-]', '', w, flags=re.U) or w, s, e) for w, s, e in ws if s >= t0 and e <= t1]


def check():
    """self-tests: espeak-ng reads English by sound and Portuguese by its own rules, every closure (m, b, p)
    shuts the lips, the mouth never jumps more than MAX_STEP of its opening in one 30 fps frame"""
    probs = []
    if not ipa('goat'):
        return ['espeak-ng not found: phoneme lip sync falls back to letters (apt/brew install espeak-ng)']
    if [s for s, *_ in phones('goat')] != ['B', 'E', 'F', 'B']:
        probs.append(f"phones('goat') reads {phones('goat')}: expected g-oh-oo-t")
    if 'F' not in [s for s, *_ in phones('chave', 'pt-br')]:
        probs.append("phones('chave', 'pt-br') misses the rounded sh")
    if [s for s, *_ in phones('-se', 'pt-br')] != [s for s, *_ in phones('se', 'pt-br')]:
        probs.append("phones('-se', 'pt-br') is not read as the word 'se'")
    words = [('my', 0.0, 0.3), ('mom', 0.4, 0.9), ('baby', 1.0, 1.8), ('papa', 2.4, 3.6)]
    L = Lips(from_words(words))
    for s in L.segs:
        if s[2] == 'A':
            lo = min(L.at(s[0] + i * 0.005)['open'] for i in range(int((s[1] - s[0]) / 0.005) + 1))
            if lo > 0.05:
                probs.append(f'closure at {s[0]:.2f}s only reaches open={lo:.2f}')
    op = [L.at(i / 30)['open'] for i in range(120)]
    jump = max(abs(a - b) for a, b in zip(op, op[1:]))
    if jump > MAX_STEP:
        probs.append(f'the mouth jumps {jump:.2f} in one frame (max {MAX_STEP})')
    return probs


MAX_STEP = 0.75       # of the jaw in one 30 fps frame: a cartoon mouth may snap open over two frames, never pop in one


if __name__ == '__main__':
    import sys
    p = check()
    print('\n'.join(p) if p else 'lips: all checks pass')
    sys.exit(1 if p else 0)
