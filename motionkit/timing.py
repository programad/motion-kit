"""Timing: when each word is spoken or sung, and where the beats are. Pictures are placed on these times, never by ear.

A film folder holds two small files:

    words.json   {"lines": [{"words": [["Your", 0.08], ["community", 0.32], ...], "end": 3.24}, ...]}
    beats.json   {"bpm": 111.4, "beats": [0.31, 0.85, ...], "bars": [0.31, 2.47, ...]}      (python -m motionkit.beats)

    T = Track.load('timing/promo')
    T.at('tired of talking')        # the second the phrase starts
    T.line(3).t0, T.line(3).t1      # a whole line
    T.beat_near(12.4)               # the beat nearest to 12.4 s: put cuts there

Convert what your voice or music tool gives you:

    python -m motionkit.timing elevenlabs in.json timing/promo/words.json   # "words" from the connector, or the API's character alignment
    python -m motionkit.timing suno alignment.json timing/song/words.json   # Suno's lyric alignment
    python -m motionkit.timing whisper transcript.json timing/x/words.json  # any transcript with word timestamps
"""
import json, math, os, re, sys, bisect


def _norm(s):
    return re.sub(r"[^a-z0-9']+", '', s.lower().replace('’', "'"))


class Word:
    """one spoken or sung word: text, t0, t1, line"""
    def __init__(self, text, t0, t1, line):
        self.text, self.t0, self.t1, self.line = text, t0, t1, line
        self.key = _norm(text)

    def __repr__(self):
        return f'{self.text}@{self.t0:.2f}'


class Line:
    """one line of words: t0, t1, text"""
    def __init__(self, i, words):
        self.i, self.words = i, words
        self.t0, self.t1 = words[0].t0, words[-1].t1
        self.text = ' '.join(w.text for w in words)


class Track:
    """the words and the beats of a film's sound. A film asks it for every time"""
    def __init__(self, lines=None, beats=None, bars=None, bpm=None, offset=0.0):
        self.lines, self.words = [], []
        for i, ln in enumerate(lines or []):
            ws = ln['words']
            objs = []
            for j, w in enumerate(ws):
                t1 = w[2] if len(w) > 2 else (ws[j + 1][1] if j + 1 < len(ws) else ln.get('end', w[1] + 0.4))
                objs.append(Word(w[0], w[1] + offset, t1 + offset, i))
            if objs:
                self.lines.append(Line(i, objs)); self.words += objs
        self.beats = [b + offset for b in (beats or [])]
        self.bars = [b + offset for b in (bars or [])]
        self.bpm = bpm

    @classmethod
    def load(cls, folder, offset=0.0, beats_from=None, beats_offset=0.0):
        """words.json and beats.json from a folder. beats_from: take the beats from another folder (a voice-over
        film cuts on the beats of its music bed); beats_offset: where that music starts in the film, in seconds
        (negative when its first seconds are skipped)."""
        lines = beats = bars = bpm = None
        p = os.path.join(folder, 'words.json')
        if os.path.exists(p):
            lines = json.load(open(p))['lines']
        p = os.path.join(beats_from or folder, 'beats.json')
        if os.path.exists(p):
            d = json.load(open(p)); beats, bars, bpm = d['beats'], d.get('bars', []), d.get('bpm')
        tr = cls(lines, None, None, bpm, offset)
        tr.beats = [b + offset + beats_offset for b in (beats or []) if b + offset + beats_offset >= 0]
        tr.bars = [b + offset + beats_offset for b in (bars or []) if b + offset + beats_offset >= 0]
        return tr

    # ----- words -----
    def find(self, phrase, nth=1, after=0.0):
        """the Word objects of the nth time the phrase is said at or after `after`"""
        keys = [_norm(w) for w in phrase.split()]
        keys = [k for k in keys if k]
        n = 0
        for i in range(len(self.words) - len(keys) + 1):
            if self.words[i].t0 >= after and all(self.words[i + j].key == k for j, k in enumerate(keys)):
                n += 1
                if n == nth:
                    return self.words[i:i + len(keys)]
        raise KeyError(f'"{phrase}" (occurrence {nth}, after {after}s) is not in the words')

    def at(self, phrase, nth=1, after=0.0):
        """the second the phrase starts"""
        return self.find(phrase, nth, after)[0].t0

    def end(self, phrase, nth=1, after=0.0):
        """the second the phrase ends"""
        return self.find(phrase, nth, after)[-1].t1

    def line(self, i):
        """line number i (0 is the first)"""
        return self.lines[i]

    def between(self, t0, t1):
        """the words that start between t0 and t1"""
        return [w for w in self.words if t0 <= w.t0 < t1]

    def slips(self, gap=0.08, per_letter=0.035):
        """Word timings that slipped: two onsets closer than `gap` s, two words glued (no gap and the first one
        very short), or a word far shorter than its letters suggest. [(t, 'why')]; run it before any shot is placed."""
        out = []
        for a, b in zip(self.words, self.words[1:]):
            if b.t0 - a.t0 < gap:
                out.append((a.t0, f'"{a.text}" and "{b.text}" start {b.t0 - a.t0:.3f}s apart'))
        for w in self.words:
            letters = sum(ch.isalpha() for ch in w.text)
            if letters >= 4 and w.t1 - w.t0 < letters * per_letter * 0.5:
                out.append((w.t0, f'"{w.text}" lasts {w.t1 - w.t0:.3f}s, short for {letters} letters: its time may '
                                  f'have gone to the next word'))
        return out

    # ----- beats -----
    def beat_near(self, t, before=False):
        """the beat nearest to t (before=True: the last beat at or before t)"""
        if not self.beats:
            return t
        i = bisect.bisect_right(self.beats, t + 1e-6)
        if before:
            return self.beats[max(i - 1, 0)]
        c = self.beats[max(i - 1, 0):i + 1]
        return min(c, key=lambda b: abs(b - t))

    def bar_near(self, t, before=False):
        """the bar line nearest to t (before=True: the last one at or before t): put scene changes there"""
        if not self.bars:
            return self.beat_near(t, before)
        i = bisect.bisect_right(self.bars, t + 1e-6)
        if before:
            return self.bars[max(i - 1, 0)]
        c = self.bars[max(i - 1, 0):i + 1]
        return min(c, key=lambda b: abs(b - t))

    def pulse(self, t, decay=7.0):
        """1 on every beat, falling to 0 before the next. Drive the WORLD with it (a glow, a backdrop), never a
        character's height: a body that bobs on every beat looks mechanical."""
        if not self.beats:
            return 0.0
        i = bisect.bisect_right(self.beats, t) - 1
        if i < 0:
            return 0.0
        import math
        return math.exp(-decay * (t - self.beats[i]))

    def contact(self, t, hit, wind=0.25, rebound=0.35):
        """A hit you can see: -1..1 for a pose that winds up before the hit (toward -0.3), strikes on the hit frame
        (1 exactly on `hit`) and rebounds after it, settling to 0. Drive a mallet, a foot or a hand with it, so the
        beat has a contact, not only a flash."""
        if t < hit - wind:
            return 0.0
        if t < hit:
            u = (t - (hit - wind)) / wind
            return -0.3 * math.sin(math.pi / 2 * u / 0.62) if u < 0.62 else -0.3 + 1.3 * ((u - 0.62) / 0.38) ** 2
        u = (t - hit) / rebound
        return math.exp(-4 * u) * math.cos(2.4 * math.pi * u) if u < 3 else 0.0

    def ripple(self, t, hit, dist, speed=1800.0, decay=6.0):
        """The same hit reaching a part of the place later the farther it is (`dist` px from the contact, `speed` px a
        second): 0..1, peaking when the wave arrives and falling away, so the beat travels through the place."""
        arrive = hit + dist / speed
        if t < arrive:
            return 0.0
        return math.exp(-decay * (t - arrive))

    def pump(self, t, amount=0.01, settle=0.3):
        """An opt-in beat pump for a card or a word (never a character, never a prop by default): (scale, glow).
        On each beat the element grows by `amount` (1 %) and glows (glow 0..1), easing up in 0.05 s and settling
        back over `settle` seconds, so it breathes with the music without bouncing. Use it on one element at a
        time, chosen on purpose: `s, g = T.pump(t)`, then draw at scale `s` with a glow of alpha `g * .35`."""
        if not self.beats:
            return 1.0, 0.0
        i = bisect.bisect_right(self.beats, t) - 1
        if i < 0:
            return 1.0, 0.0
        d = t - self.beats[i]
        up = .05

        def sm(x):
            x = min(max(x, 0.0), 1.0)
            return x * x * (3 - 2 * x)
        env = sm(d / up) if d < up else 1 - sm((d - up) / max(settle - up, 1e-6))
        return 1.0 + amount * env, env


# ---------- converters ----------
def from_elevenlabs(d):
    """ElevenLabs: either a list of {"text", "start", "end"} words (what the Claude connector returns with a speech
    generation), or the API's with-timestamps answer {"alignment": {"characters", "character_start_times_seconds", ...}}.
    Audio tags like [warmly] are dropped. A line ends at ., ! or ?"""
    words = []
    if isinstance(d, dict) and 'alignment' in d:
        a = d['alignment']
        cur, t0, t1 = '', None, None
        for ch, s, e in zip(a['characters'], a['character_start_times_seconds'], a['character_end_times_seconds']):
            if ch.isspace():
                if cur:
                    words.append((cur, t0, t1)); cur = ''
            else:
                if not cur:
                    t0 = s
                cur += ch; t1 = e
        if cur:
            words.append((cur, t0, t1))
    else:
        items = d.get('words', d) if isinstance(d, dict) else d
        words = [(w['text'].strip(), w['start'], w['end']) for w in items if w.get('type', 'word') == 'word' and w['text'].strip()]
    words = [w for w in words if not re.fullmatch(r'\[.*\]', w[0])]
    lines, cur = [], []
    for txt, s, e in words:
        cur.append([txt, round(s, 3), round(e, 3)])
        if re.search(r'[.!?]["\')]*$', txt) and not txt.endswith('...'):
            lines.append({'words': cur, 'end': round(e, 3)}); cur = []
    if cur:
        lines.append({'words': cur, 'end': cur[-1][2]})
    return {'lines': lines}


def from_suno(d):
    """Suno's lyric alignment: {"words": [{"word": " quit", "start_s": 1.036, "end_s": 1.246}, ...]}.
    Its "words" are fragments: a fragment that starts with a space or a line break starts a new word, the others
    continue the word before. Text in (brackets) is a backing vocal that has no time of its own and is dropped."""
    lines, cur, word = [], [], None

    def close_word():
        nonlocal word
        if word and re.search(r'\w', word[0]):
            cur.append([word[0], round(word[1], 3), round(word[2], 3)])
        word = None

    def close_line():
        nonlocal cur
        close_word()
        if cur:
            lines.append({'words': cur, 'end': cur[-1][2]}); cur = []

    for frag in d['words']:
        txt = re.sub(r'\([^)]*\)', '', frag['word'])
        s, e = frag['start_s'], frag['end_s']
        parts = re.split(r'(\s+)', txt)
        n = max(1, sum(1 for p in parts if p.strip()))
        k = 0
        for p in parts:
            if not p:
                continue
            if p.isspace():
                if '\n' in p:
                    close_line()
                else:
                    close_word()
                continue
            ps, pe = s + (e - s) * k / n, s + (e - s) * (k + 1) / n
            k += 1
            if word is None:
                word = [p, ps, pe]
            else:
                word[0] += p; word[2] = pe
    close_line()
    return {'lines': lines}


def from_whisper(d):
    """any transcript shaped like Whisper's: {"segments": [{"words": [{"word", "start", "end"}, ...]}, ...]}"""
    lines = []
    for seg in d['segments']:
        ws = [[w['word'].strip(), round(w['start'], 3), round(w['end'], 3)] for w in seg.get('words', []) if w['word'].strip()]
        if ws:
            lines.append({'words': ws, 'end': ws[-1][2]})
    return {'lines': lines}


if __name__ == '__main__':
    kinds = {'elevenlabs': from_elevenlabs, 'suno': from_suno, 'whisper': from_whisper}
    if len(sys.argv) != 4 or sys.argv[1] not in kinds:
        sys.exit('usage: python -m motionkit.timing {elevenlabs|suno|whisper} in.json out/words.json')
    out = kinds[sys.argv[1]](json.load(open(sys.argv[2])))
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[3])), exist_ok=True)
    with open(sys.argv[3], 'w') as f:
        f.write('{"lines": [\n' + ',\n'.join(json.dumps(l) for l in out['lines']) + '\n]}\n')
    n = sum(len(l['words']) for l in out['lines'])
    print(f"{len(out['lines'])} lines, {n} words, {out['lines'][0]['words'][0][1]:.2f}s to {out['lines'][-1]['end']:.2f}s -> {sys.argv[3]}")
