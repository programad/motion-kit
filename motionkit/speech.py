"""Speech: words and their times in, a mouth shape out, for characters who talk or sing.

    from motionkit import speech, figure
    track = speech.lipsync(T.words)                       # or [('hello', 1.0, 1.4), ...]
    figure.person(ctx, x, y, h, 'pop-sam', expr=figure.talk('happy', speech.mouth_at(track, t)), t=t)

Letters are read as sounds with a small rule set for English and one for Portuguese (no dictionary, no service):
speech.lipsync(T.words, lang='pt') for a film that speaks or sings in Portuguese. With by='sound' the words are read by
their real sounds instead (espeak-ng, as motionkit.lips does it), which gets the words right that are not said as they
are written. Consonants are short, vowels take the rest of the word, so a sung word holds its vowel. Shapes ease into
each other (a mouth never pops) and lead the sound by LEAD, m, b and p always close the lips for a frame that is seen,
and a pause longer than REST_GAP rests.

    python -m motionkit.speech        # the checks
"""
import re
import unicodedata

from .figure import VISEMES, lerp, smooth

REST_GAP = 0.18      # a silence longer than this closes the mouth to rest
CONS = 0.075         # how long a consonant shape is held, at most
EASE = 0.06          # each shape eases in over this long (coarticulation: the mouth is already on its way)
LEAD = 0.045         # the lips are in place before the sound is heard: a shape that starts with its sound reads late
SHUT = 0.5          # the share of a closed-lips sound spent on closing: the rest of it stays shut, a frame or more
FULL = 0.16          # a vowel shorter than this opens the mouth less
PRE = 0.045          # a closing starts this long before its sound, on the end of a longer vowel

_DIGRAPHS = [('ph', 'FV'), ('th', 'L'), ('sh', 'EE'), ('ch', 'EE'), ('nh', 'EE'), ('lh', 'L'), ('qu', 'OO'),
             ('oo', 'OO'), ('ou', 'OO'), ('ow', 'OH'), ('ee', 'EE'), ('ea', 'EE'), ('ai', 'EH'), ('ay', 'EH'),
             ('ão', 'OH'), ('õe', 'OH'), ('ck', 'EE'), ('ng', 'EE'), ('wh', 'OO')]
_LETTER = {
    'a': 'AA', 'á': 'AA', 'à': 'AA', 'â': 'AA', 'ã': 'AA', 'e': 'EH', 'é': 'EH', 'ê': 'EH', 'i': 'EE', 'í': 'EE',
    'y': 'EE', 'o': 'OH', 'ó': 'OH', 'ô': 'OH', 'õ': 'OH', 'u': 'OO', 'ú': 'OO', 'ü': 'OO',
    'm': 'MBP', 'b': 'MBP', 'p': 'MBP', 'f': 'FV', 'v': 'FV', 'l': 'L', 'w': 'OO',
    'c': 'EE', 'ç': 'EE', 'd': 'EE', 'g': 'EE', 'j': 'EE', 'k': 'EE', 'n': 'EE', 'q': 'EE', 'r': 'EH', 's': 'EE',
    't': 'EE', 'x': 'EE', 'z': 'EE',
}
VOWELS = ('AA', 'EH', 'EE', 'OH', 'OO')


_VOWEL_LETTERS = set('aáàâãeéêiíyoóôõuúü')
_VOWEL_DIGRAPHS = {'oo', 'ou', 'ow', 'ee', 'ea', 'ai', 'ay', 'ão', 'õe'}


# Portuguese: "ai" and "ão" are two sounds each (vai, não), "ou" is one (sou), and "th", "ee", "ea", "oo" are none
_DIGRAPHS_PT = [('ch', 'EE'), ('nh', 'EE'), ('lh', 'L'), ('ou', 'OH')]


_V = '[aeiouáàéíóúâêôãõ]'


def _portuguese(w):
    """a Portuguese word spelled the way the mouth says it: the u of "que" and "gui" is silent, a final m or n only
    colours its vowel (the lips stay open in "bom"), and a weak final e or o is said "i" or "u" (noite, gato)"""
    w = re.sub(r'([qg])u(?=[eéêií])', r'\1', w)
    w = re.sub(rf'(?<={_V})(m|n|ns)$', '', w)
    if len(re.findall(_V, w)) > 1:                       # a word of one syllable says its vowel in full (me, dó)
        w = re.sub(rf'(?<!{_V})e(?=s?$)', 'i', w)
        w = re.sub(r'o(?=s?$)', 'u', w)
    return w


def sounds(word, lang='en'):
    """the mouth shapes of one word, in order: [('MBP', False), ('AA', True), ...] (True for a vowel). lang 'pt' (or
    'pt-br') reads the letters the Portuguese way"""
    w = re.sub(r"[^\w']", '', unicodedata.normalize('NFC', word).lower()).replace("'", '')
    pt = lang.lower().startswith('pt')
    digraphs = _DIGRAPHS_PT if pt else _DIGRAPHS
    if pt:
        w = _portuguese(w)
    out, i = [], 0
    while i < len(w):
        two = w[i:i + 2]
        hit = next((v for d, v in digraphs if two == d), None)
        if hit:
            out.append((hit, two in _VOWEL_DIGRAPHS, two)); i += 2; continue
        ch = w[i]
        v = _LETTER.get(ch) or _LETTER.get(unicodedata.normalize('NFD', ch)[0])
        if v:
            out.append((v, ch in _VOWEL_LETTERS, ch))
        i += 1
    if not pt and len(out) > 2 and out[-1][2] == 'e' and not out[-2][1] and any(o[1] for o in out[:-1]):
        out.pop()                                    # a silent final e (make, time, phone)
    merged = []
    for v, is_v, _ in out:
        if merged and merged[-1][0] == v:
            merged[-1] = (v, merged[-1][1] or is_v)
        else:
            merged.append((v, is_v))
    return merged


_FROM_LIPS = dict(A='MBP', B='EE', C='EH', D='AA', E='OH', F='OO', G='FV', H='L', X='rest')


def lipsync(words, lang='en', by='letters'):
    """[(t0, t1, viseme)] for a list of words: Track words (.text, .t0, .t1) or (text, t0, t1) tuples; lang ('en', 'pt')
    as in sounds(). by='sound' reads the words by their real sounds with espeak-ng where it is installed (by their
    letters where it is not); lang can then be any of its languages"""
    if by == 'sound':
        from . import lips
        lang = {'en': 'en-us', 'pt': 'pt-br'}.get(lang.lower(), lang)
        return _early([(t0, t1, _FROM_LIPS[sh]) for t0, t1, sh in lips.from_words(words, lang)])
    segs = []
    for w in words:
        text, t0, t1 = (w.text, w.t0, w.t1) if hasattr(w, 'text') else w
        ss = sounds(text, lang) or [('EH', True)]
        dur = max(t1 - t0, .05)
        nv = sum(1 for _, v in ss if v) or 1
        nc = len(ss) - sum(1 for _, v in ss if v)
        cons = min(CONS, dur * .5 / max(nc, 1)) if nc else 0
        vow = (dur - cons * nc) / nv if any(v for _, v in ss) else 0
        if not any(v for _, v in ss):
            cons = dur / len(ss)
        t = t0
        for v, is_v in ss:
            d = vow if is_v else cons
            segs.append((t, t + d, v))
            t += d
    out = []
    for s in segs:                                   # rests in the gaps
        if out and s[0] - out[-1][1] > REST_GAP:
            out.append((out[-1][1], s[0], 'rest'))
        out.append(s)
    return _early(out)


def _early(segs):
    """the closed lips of an m, b or p start in the short gap before them or on the end of the longer sound before
    them, so they shut without a snap"""
    out = [list(s) for s in segs]
    for a, b in zip(out, out[1:]):
        if b[2] == 'MBP' and a[2] != 'rest' and b[0] - a[1] <= REST_GAP:
            early = b[0] - PRE
            if early < a[1]:
                early = early if a[1] - a[0] > PRE * 2 else a[1]
                a[1] = early
            b[0] = early
    return [tuple(s) for s in out]


def _target(seg):
    """the shape of one segment. A quick vowel has no time to open all the way (wide open between two closed lips, it
    snapped)"""
    t0, t1, v = seg
    m = VISEMES[v]
    if v in VOWELS and t1 - t0 < FULL:
        m = dict(m, open=m['open'] * lerp(.5, 1.0, (t1 - t0) / FULL))
    return m


def mouth_at(track, t, ease=EASE, settle=0.2):
    """the mouth at time t: a viseme dict for figure.talk(), eased from the previous shape into this one. Before
    the first sound, in a rest and after the last sound the amount eases to 0, so the expression's own mouth
    (a smile, a frown) comes back; nothing pops. The mouth leads the sound by LEAD."""
    t += LEAD
    if not track or t < track[0][0] - ease:
        return dict(VISEMES['rest'], k=0.0)
    i = 0
    while i + 1 < len(track) and t >= track[i + 1][0]:
        i += 1
    t0, t1, v = track[i]
    if t < t0:                                       # the lead-in to the first sound
        return dict(_target(track[i]), k=smooth((t - (t0 - ease)) / ease))
    if t >= t1:
        shape = _target(track[i])
        if i + 1 < len(track):                       # a gap too short to rest in: the mouth keeps its shape
            return dict(shape, k=1.0)
        return dict(shape, k=1 - smooth((t - t1) / settle))           # after the last sound: back to the expression
    if v == 'rest':                                  # it falls back to the expression, and leaves again just before the
        fall = 1 - smooth((t - t0) / max(min(settle, (t1 - t0) * .8), 1e-3))        # next sound, so the sound finds it open
        rise = smooth((t - (t1 - ease)) / ease)
        a, b = _target(track[i - 1]), _target(track[i + 1]) if i + 1 < len(track) else VISEMES['rest']
        u = rise / (fall + rise) if fall + rise > 0 else 0.0
        return dict({kk: lerp(a[kk], b[kk], u) for kk in a}, k=max(fall, rise))
    b = _target(track[i])
    a = _target(track[i - 1]) if i and track[i - 1][2] != 'rest' else b
    u = smooth((t - t0) / max(min(ease, (t1 - t0) * (SHUT if v == 'MBP' else .8)), 1e-3))
    return dict({kk: lerp(a[kk], b[kk], u) for kk in b}, k=1.0)


def check():
    """self-tests: every m, b and p is seen shut in at least one frame at 24 fps wherever the frames fall, the mouth is
    on its shape by the time the sound starts (never late), and it never jumps in one 60 fps frame"""
    bad = []
    words = [('mama', 0.3, 0.75), ('bumped', 0.8, 1.05), ('people', 1.1, 1.5), ('baby', 1.55, 1.8), ('hope', 2.6, 2.9)]
    for by in ('letters', 'sound'):
        tr = lipsync(words, by=by)
        for t0, t1, v in tr:
            if v == 'MBP' and any(min(mouth_at(tr, i / 24 + off / 240)['open'] for i in range(int(t0 * 24) - 3, int(t1 * 24) + 3)
                                      if t0 - LEAD <= i / 24 + off / 240 <= t1) > .1
                                  for off in range(10)
                                  if any(t0 - LEAD <= i / 24 + off / 240 <= t1 for i in range(int(t0 * 24) - 3, int(t1 * 24) + 3))):
                bad.append(f'{by}: the lips do not close on the sound at {t0:.2f} s')
            if v in VOWELS and t1 - t0 > .1 and mouth_at(tr, t0 + .02)['open'] < .4 * VISEMES[v]['open']:
                bad.append(f'{by}: the mouth is late on the {v} at {t0:.2f} s')
        op = [mouth_at(tr, i / 60)['open'] * mouth_at(tr, i / 60)['k'] for i in range(200)]
        jump = max(abs(a - b) for a, b in zip(op, op[1:]))
        if jump > .55:
            bad.append(f'{by}: the mouth jumps {jump:.2f} in one frame')
    return bad


if __name__ == '__main__':
    import sys
    got = check()
    print('\n'.join('SPEECH CHECK ' + b for b in got) or 'speech: the lips close on m, b and p, lead the sound and never jump')
    sys.exit(1 if got else 0)
