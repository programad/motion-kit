"""Timing: when each word is spoken or sung, and where the beats are. Pictures are placed on these times, never by ear.

A film folder holds two small files:

    words.json   {"lines": [{"words": [["Your", 0.08], ["community", 0.32], ...], "end": 3.24}, ...]}
    beats.json   {"bpm": 111.4, "beats": [0.31, 0.85, ...], "bars": [0.31, 2.47, ...]}      (python -m motionkit.beats)

    T = Track.load('timing/promo')
    T.at('tired of talking')        # the second the phrase starts
    T.line(3).t0, T.line(3).t1      # a whole line
    T.beat_near(12.4)               # the beat nearest to 12.4 s: put cuts there

Check word timing against the length of the film in seconds, without reading or changing any media:

    python -m motionkit.timing check timing/words.json --duration 90.25

Convert what your voice or music tool gives you:

    python -m motionkit.timing elevenlabs in.json timing/promo/words.json   # "words" from the connector, or the API's character alignment
    python -m motionkit.timing suno alignment.json timing/song/words.json   # Suno's lyric alignment
    python -m motionkit.timing whisper transcript.json timing/x/words.json  # any transcript with word timestamps
"""
import json, math, os, re, sys, bisect, unicodedata
from numbers import Integral


def _norm(s):
    """a word as it is compared: lower case, letters of any language and digits only ("Ação," -> "ação")"""
    s = unicodedata.normalize('NFC', s).lower().replace('’', "'")
    return re.sub(r"[^\w']+|_", '', s)


def _plain(key):
    """a compared word without its accents ("ação" -> "acao")"""
    return ''.join(c for c in unicodedata.normalize('NFD', key) if not unicodedata.combining(c))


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
            with open(p, encoding='utf-8') as f:
                lines = json.load(f)['lines']
        p = os.path.join(beats_from or folder, 'beats.json')
        if os.path.exists(p):
            with open(p, encoding='utf-8') as f:
                d = json.load(f)
            beats, bars, bpm = d['beats'], d.get('bars', []), d.get('bpm')
        tr = cls(lines, None, None, bpm, offset)
        tr.beats = [b + offset + beats_offset for b in (beats or []) if b + offset + beats_offset >= 0]
        tr.bars = [b + offset + beats_offset for b in (bars or []) if b + offset + beats_offset >= 0]
        return tr

    # ----- words -----
    def find(self, phrase, nth=1, after=0.0):
        """Occurrences start at 1 and count matches at or after the given time. Prefer the exact phrase.
        If it is absent, an unaccented term can match an accented word ("acao" finds "ação"). A typed accent must match."""
        if isinstance(nth, bool) or not isinstance(nth, Integral):
            raise TypeError('nth must be a positive integer')
        nth = int(nth)
        if nth < 1:
            raise ValueError('nth must be a positive integer')
        words = [w for w in self.words if w.key]                 # a dash or a lone comma in the transcript is not a word
        keys = [k for k in (_norm(w) for w in phrase.split()) if k]
        if not keys:
            raise KeyError(f'"{phrase}" has no word in it')
        for same in (str, _plain):
            want, said = [same(k) for k in keys], [same(w.key) for w in words]
            hits = [i for i in range(len(words) - len(keys) + 1) if said[i:i + len(keys)] == want]
            if same is _plain:
                # In a mixed phrase like "é acao", only "acao" may have omitted accents.
                accented = [j for j, key in enumerate(keys) if key != want[j]]
                if accented:
                    hits = [i for i in hits if all(words[i + j].key == keys[j] for j in accented)]
            if hits:
                # A decimal offset can put an onset a fraction below the inclusive boundary.
                hits = [i for i in hits if words[i].t0 >= after
                        or math.isclose(words[i].t0, after, rel_tol=0.0, abs_tol=1e-9)]
                if len(hits) >= nth:
                    return words[hits[nth - 1]:hits[nth - 1] + len(keys)]
                break
        import difflib
        near = difflib.get_close_matches(keys[0], {w.key for w in words}, n=3, cutoff=0.6)
        times = [f'{words[i].t0:.2f}s' for i in range(len(words)) if words[i].key == keys[0]][:6]
        hint = f'; "{keys[0]}" is said at {", ".join(times)}' if times else f'; close words: {", ".join(near)}' if near else ''
        raise KeyError(f'"{phrase}" (occurrence {nth}, after {after}s) is not in the words{hint}')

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

    def slips(self, gap=0.08, per_letter=0.035, *, duration=None):
        """List (time, reason) for tight onsets, invalid spans and unusually short words.
        With a duration in seconds, also flag words outside the film after any track offset."""
        if duration is not None and (not _seconds(duration) or duration <= 0):
            raise ValueError('duration must be a positive number of seconds')
        # Decimal timestamps such as 0.18 and 0.10 can subtract to just under 0.08.
        epsilon = 1e-9
        out = []
        for a, b in zip(self.words, self.words[1:]):
            if math.isfinite(a.t0) and math.isfinite(b.t0) and b.t0 - a.t0 < gap - epsilon:
                out.append((a.t0, f'"{a.text}" and "{b.text}" start {b.t0 - a.t0:.3f}s apart'))
        for w in self.words:
            if not (math.isfinite(w.t0) and math.isfinite(w.t1)):
                out.append((w.t0, f'line {w.line + 1}, "{w.text}" has a non-finite time'))
                continue
            if w.t1 <= w.t0:
                out.append((w.t0, f'"{w.text}" must end after it starts (end {w.t1:.3f}s)'))
                continue
            if duration is not None and (w.t0 < -epsilon or w.t1 > duration + epsilon):
                out.append((w.t0, f'"{w.text}" spans {w.t0:.3f}–{w.t1:.3f}s outside the film (0–{duration:.3f}s)'))
            letters = sum(ch.isalpha() for ch in w.text)
            if letters >= 4 and w.t1 - w.t0 < letters * per_letter * 0.5 - epsilon:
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
def _untag(words):
    """[(text, t0, t1)] without the audio tags: [warmly], and tags of several words ([laughs softly]) that arrive in
    pieces"""
    out, tag = [], False
    for txt, s, e in words:
        keep = ''
        for part in re.split(r'([\[\]])', txt):
            if part == '[':
                tag = True
            elif part == ']':
                tag = False
            elif not tag:
                keep += part
        if keep.strip():
            out.append((keep.strip(), s, e))
    return out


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
    words = _untag(words)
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
    continue the word before. Text in (brackets) is a backing vocal that has no time of its own and is dropped, and so
    is a [Section] tag, also when either runs over several fragments."""
    lines, cur, word = [], [], None
    shut = {'(': ')', '[': ']'}
    inside = None                                # the bracket that would end what is being dropped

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
        txt = ''
        for ch in frag['word']:
            if inside is None and ch in shut:
                inside = shut[ch]
            elif inside is None:
                txt += ch
            elif ch == inside:
                inside = None
            elif ch == '\n':                      # a bracket that is never closed ends with its line
                inside, txt = None, txt + ch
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


def _seconds(value):
    """A finite JSON number, excluding booleans."""
    return type(value) in (int, float) and math.isfinite(value)


def _checked_track(data):
    """Read word times without guessing how long the last word of a line lasts."""
    if not isinstance(data, dict) or not isinstance(data.get('lines'), list):
        raise ValueError('expected a list of lines in words.json')
    for i, line in enumerate(data['lines'], 1):
        if not isinstance(line, dict) or not isinstance(line.get('words'), list):
            raise ValueError(f'line {i} needs a list of words')
        if 'end' in line and not _seconds(line['end']):
            raise ValueError(f'line {i} needs a finite end time')
        words = line['words']
        for j, w in enumerate(words, 1):
            if (not isinstance(w, list) or len(w) not in (2, 3) or not isinstance(w[0], str)
                    or not w[0].strip() or not all(_seconds(t) for t in w[1:])):
                raise ValueError(f'line {i}, word {j} needs text and finite times in seconds')
            if w[1] < 0:
                raise ValueError(f'line {i}, word {j} starts before zero')
        if words and len(words[-1]) == 2 and 'end' not in line:
            raise ValueError(f'line {i} needs an end time for its final word')
    track = Track(data['lines'])
    if not track.words:
        raise ValueError('no timed words found')
    return track


def _check(args):
    """Check one local words.json without changing it or reading any media."""
    if len(args) not in (1, 3) or (len(args) == 3 and args[1] != '--duration'):
        sys.exit('usage: python -m motionkit.timing check words.json [--duration SECONDS]')
    try:
        duration = float(args[2]) if len(args) == 3 else None
        with open(args[0], encoding='utf-8') as f:
            track = _checked_track(json.load(f))
        issues = track.slips(duration=duration)
    except (OSError, ValueError, OverflowError) as exc:
        sys.exit(f'{args[0]}: {exc}')
    if issues:
        sys.exit('\n'.join(f'{t:.3f}s  {reason}' for t, reason in issues))
    print(f'{len(track.lines)} lines, {len(track.words)} words, no timing slips found')


def _main(argv):
    if argv[1:2] == ['check']:
        return _check(argv[2:])
    kinds = {'elevenlabs': from_elevenlabs, 'suno': from_suno, 'whisper': from_whisper}
    if len(argv) != 4 or argv[1] not in kinds:
        sys.exit('usage: python -m motionkit.timing {elevenlabs|suno|whisper} in.json out/words.json'
                 '\n       python -m motionkit.timing check words.json [--duration SECONDS]')
    with open(argv[2], encoding='utf-8') as f:
        out = kinds[argv[1]](json.load(f))
    os.makedirs(os.path.dirname(os.path.abspath(argv[3])), exist_ok=True)
    with open(argv[3], 'w', encoding='utf-8') as f:
        f.write('{"lines": [\n' + ',\n'.join(json.dumps(l, ensure_ascii=False) for l in out['lines']) + '\n]}\n')
    if not out['lines']:
        sys.exit(f'{argv[2]}: no words found in it')
    n = sum(len(l['words']) for l in out['lines'])
    print(f"{len(out['lines'])} lines, {n} words, {out['lines'][0]['words'][0][1]:.2f}s to {out['lines'][-1]['end']:.2f}s -> {argv[3]}")


if __name__ == '__main__':
    _main(sys.argv)
