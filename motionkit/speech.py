"""Speech: words and their times in, a mouth shape out, for characters who talk or sing.

    from motionkit import speech, figure
    track = speech.lipsync(T.words)                       # or [('hello', 1.0, 1.4), ...]
    figure.person(ctx, x, y, h, 'pop-sam', expr=figure.talk('happy', speech.mouth_at(track, t)), t=t)

Letters are read as sounds with a small rule set for English and one for Portuguese (no dictionary, no service):
speech.lipsync(T.words, lang='pt') for a film that speaks or sings in Portuguese. Consonants are short, vowels take the rest of the word, so a sung word holds its vowel. Shapes ease
into each other (a mouth never pops), m, b and p always close the lips, and a pause longer than REST_GAP rests.
"""
import re
import unicodedata

from .figure import VISEMES, lerp, smooth

REST_GAP = 0.18      # a silence longer than this closes the mouth to rest
CONS = 0.075         # how long a consonant shape is held, at most
EASE = 0.06          # each shape eases in over this long (coarticulation: the mouth is already on its way)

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


def lipsync(words, lang='en'):
    """[(t0, t1, viseme)] for a list of words: Track words (.text, .t0, .t1) or (text, t0, t1) tuples; lang as in
    sounds()"""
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
    return out


def _target(v):
    """(shape, amount) of one segment: a rest hands the mouth back to the expression (amount 0)"""
    return (None, 0.0) if v == 'rest' else (VISEMES[v], 1.0)


def mouth_at(track, t, ease=EASE, settle=0.2):
    """the mouth at time t: a viseme dict for figure.talk(), eased from the previous shape into this one. Before
    the first sound, in a rest and after the last sound the amount eases to 0, so the expression's own mouth
    (a smile, a frown) comes back; nothing pops."""
    if not track or t < track[0][0] - ease:
        return dict(VISEMES['rest'], k=0.0)
    i = 0
    while i + 1 < len(track) and t >= track[i + 1][0]:
        i += 1
    t0, t1, v = track[i]
    if t < t0:                                       # the lead-in to the first sound
        shape, _ = _target(v)
        return dict(shape, k=smooth((t - (t0 - ease)) / ease))
    if t >= t1:
        if i + 1 < len(track):                       # a gap too short to rest in: the mouth keeps its shape
            return dict(VISEMES[v], k=1.0)
        return dict(VISEMES[v], k=1 - smooth((t - t1) / settle))      # after the last sound: back to the expression
    if v == 'rest':                                  # it falls back to the expression, and leaves again just before the
        fall = 1 - smooth((t - t0) / max(min(settle, (t1 - t0) * .8), 1e-3))        # next sound, so the sound finds it open
        rise = smooth((t - (t1 - ease)) / ease)
        a, b = VISEMES[track[i - 1][2]], VISEMES[track[i + 1][2]] if i + 1 < len(track) else VISEMES['rest']
        u = rise / (fall + rise) if fall + rise > 0 else 0.0
        return dict({kk: lerp(a[kk], b[kk], u) for kk in a}, k=max(fall, rise))
    a_shape, a_k = _target(track[i - 1][2]) if i and track[i - 1][2] != 'rest' else _target(v)
    b_shape, b_k = _target(v)
    dur = ease
    u = smooth((t - t0) / max(min(dur, (t1 - t0) * .8), 1e-3))
    m = {kk: lerp(a_shape[kk], b_shape[kk], u) for kk in b_shape}
    m['k'] = lerp(a_k, b_k, u)
    return m
