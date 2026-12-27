"""Sung or spoken lines as type that moves: every word arrives on its own syllable, and no two lines sit in the same place.

A lyric that always sits on one plate at the bottom reads as karaoke. Here each line is a block of type that the
shot places in the free part of ITS picture:

    L = lyrics.Block(T.line(0).words, box=(110, 120, 820, 420), rows=2, enter='slam', accent={'gary'})
    L.draw(ctx, t)                 # inside the shot
    lyrics.check([L1, L2, L3...])  # once, when the film is loaded: stops the film if lines repeat a place

A block is laid out once: the words are split into rows, each row is set as large as the box allows (short rows
come out big, long rows small), and every word has its final place before it is heard, so nothing shifts when the
next word arrives.

style: 'title' (the look's display type), 'label' (each word on its own label), 'band' (the flat way to read on any
picture: each row on a solid strip in the colour `band`, ink by default, that grows word by word), 'outline' (no
plate at all: each word in `fill` with a thick outline and a hard shadow in `band`, so the picture shows round every
letter; the way to put words over animation), 'plain'.

Use fit_ink=True with upright 'outline' or 'plain' words that pop or grow on a clean vector edge.
It gives the whole block a common cap height and leaves room for accents, shadows and the entrance
overshoot inside the box. Explicit row lengths keep a phrase together. With the default False each
row keeps its original size and may extend outside the box during its entrance.
"""
import math
import re
from unicodedata import normalize

import cairo

from . import core as C
from . import look

_OUTLINE, _SHADOW_X, _SHADOW_Y = 0.11, 0.04, 0.06
ENTRANCES = ('pop', 'slam', 'drop', 'left', 'right', 'rise', 'grow')


def clean(s, upper=True, comma=False):
    """a sung word as lettering: quotes and end punctuation off, upper case; comma=True keeps a comma that ends it"""
    keep = ',' if comma and s.rstrip('"”').endswith(',') else ''
    s = re.sub(r'^[\s"“(\[]+|[\s"”)\],.;:]+$', '', s.replace('’', "'"))
    s = re.sub(r'[",;:]+$', '', s) + keep
    return s.upper() if upper else s


class Block:
    """a line of sung or spoken words as moving type in a box: every word arrives on its own time"""
    def __init__(self, words, box, rows=None, enter='pop', fname='display', fill='paper', accent=(), accent_fill='accent',
                 size=150, gap=0.34, t1=None, hold=0.5, align='c', tilt=0.0, upper=True, style='title', fade=0.25,
                 band='ink', commas=False, fit_ink=False):
        """commas=True keeps the commas inside the line (never after its last word): 'NÃO, DESLIGA' is not 'NÃO DESLIGA'"""
        self.words = list(words)
        if fit_ink and not self.words:
            raise ValueError('fit_ink needs at least one word')
        self.texts = [clean(w.text, upper, commas and i < len(self.words) - 1) for i, w in enumerate(self.words)]
        self.box, self.enter, self.fname, self.fill, self.accent_fill = box, enter, fname, fill, accent_fill
        self.accent = {a.lower().strip("?!.,'") for a in accent}
        self.t0 = self.words[0].t0
        self.t1 = t1 if t1 is not None else self.words[-1].t1 + hold
        self.tilt, self.style, self.fade = tilt, style, fade
        self.band, self.gap = band, gap
        assert enter in ENTRANCES or isinstance(enter, (list, tuple)), f'unknown entrance {enter}'
        if fit_ink:
            self._fit_ink(rows, size, align)
            return
        x, y, w, h = box
        n = len(self.words)
        if rows is None:                       # try 1..4 rows, keep the layout with the biggest type
            best = None
            for r in range(1, min(4, n) + 1):
                lay = self._layout(self._split(r), w, h, size, gap)
                if best is None or lay[0] > best[0] * 1.02:
                    best = lay
            lay = best
        else:
            lay = self._layout(self._split(rows) if isinstance(rows, int) else self._take(rows), w, h, size, gap)
        _, rows_, sizes = lay
        total = sum(sizes) + gap * sum(sizes[:-1])
        cy = y + (h - total) / 2
        self.places = []                       # per word: (x_left, baseline, size, width)
        for row, s in zip(rows_, sizes):
            sp = s * 0.32
            ws = [C.text_w(self.texts[i], s, fname) for i in row]
            rw = sum(ws) + sp * (len(row) - 1)
            cx = x + (w - rw) / 2 if align == 'c' else x if align == 'l' else x + w - rw
            for i, ww in zip(row, ws):
                self.places.append((cx, cy + s, s, ww)); cx += ww + sp
            cy += s * (1 + gap)
        xs0 = min(p[0] for p in self.places); xs1 = max(p[0] + p[3] for p in self.places)
        ys0 = min(p[1] - p[2] for p in self.places); ys1 = max(p[1] for p in self.places)
        self.region = (xs0, ys0, xs1, ys1)

    def _fit_ink(self, rows, size, align):
        """Lay out upright vector words once, including the largest shape during their entrance."""
        x, y, w, h = self.box
        n = len(self.words)
        if self.style not in ('plain', 'outline') or self.tilt or C.HAND['wobble'] * C.HAND['text'] > 0:
            raise ValueError('fit_ink needs upright plain or outlined type with a clean vector edge')
        if not self.enter or any(self._way(i) not in ('pop', 'grow') for i in range(n)):
            raise ValueError('fit_ink supports pop and grow entrances')
        if (align not in ('l', 'c', 'r') or not all(math.isfinite(v) for v in (*self.box, size, self.gap))
                or min(w, h) <= 6 or size <= 0 or self.gap < 0):
            raise ValueError('fit_ink needs a positive size, room for a 3 px inset, a nonnegative gap and l, c or r alignment')
        self.texts = [normalize('NFC', t) for t in self.texts]
        self.accent = {normalize('NFC', a) for a in self.accent}

        # Measure paths without drawing into the shot or adding a phantom word to the framing check.
        ctx = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
        ink = []
        for i, text in enumerate(self.texts):
            ctx.new_path()
            advance = C.text_path(ctx, text, 0, 512, 1024, self.fname) / 1024
            l, t, r, b = (v / 1024 for v in ctx.fill_extents())
            if self.style == 'outline':
                rim = _OUTLINE / 2
                l, t, r, b = l - rim, t - rim, r + rim + _SHADOW_X, b + rim + _SHADOW_Y
            # out_back peaks below 1.121. The damped 3 Hz settle stays below 1.05.
            # Include the scale pivot so shrinking towards it stays inside the same rectangle.
            peak = 1.18 if self._way(i) == 'pop' else 1.05
            ink.append((min(l, 0) * peak, min(t, 0) * peak, max(r, 0) * peak, max(b, 0) * peak, advance))

        if rows is None:
            options = [self._split(r) for r in range(1, min(4, n) + 1)]
        elif isinstance(rows, int) and rows > 0:
            options = [self._split(rows)]
        elif (isinstance(rows, (tuple, list)) and all(isinstance(k, int) and k > 0 for k in rows)
              and sum(rows) == n):
            options = [self._take(rows)]
        else:
            raise ValueError('fit_ink needs a row count or positive row lengths covering every word')

        def layout(lines, cap):
            # Keep normal word and baseline advances wherever the visible edges allow them.
            places, left, right, baseline, bottom = [], w, 0, 0, 0
            for row in lines:
                top = cap * min(ink[i][1] for i in row)
                baseline = bottom - top if not places else max(baseline + cap * (1 + self.gap), bottom + 4 - top)
                bottom = baseline + cap * max(ink[i][3] for i in row)
                edge, cursor, line = 0, 0, []
                for i in row:
                    l, _, r, _, advance = ink[i]
                    width = cap * advance
                    cx = -cap * l if not line else max(cursor + width / 2, edge + 3 - cap * l)
                    line.append((cx - width / 2, baseline + cap / 2, cap, width))
                    cursor = cx + width / 2 + cap * 0.32
                    edge = cx + cap * r
                if edge > w - 6 or bottom > h - 6:
                    return None
                dx = (w - edge) / 2 if align == 'c' else 3 if align == 'l' else w - 3 - edge
                left, right = min(left, dx), max(right, dx + edge)
                places.extend((px + dx, py, s, width) for px, py, s, width in line)
            dy = y + (h - bottom) / 2
            return [(x + a, dy + b, s, d) for a, b, s, d in places], (x + left, dy, x + right, dy + bottom)

        best = 0
        for lines in options:
            lo, hi = 0, size
            candidate = layout(lines, size)
            if candidate is not None:
                self.places, self.region = candidate
                return
            for _ in range(22):
                mid = (lo + hi) / 2
                trial = layout(lines, mid)
                if trial is None:
                    hi = mid
                else:
                    lo, candidate = mid, trial
            if candidate is not None and lo > best * 1.02:
                self.places, self.region = candidate
                best = lo
        if not best:
            raise ValueError('fit_ink has no room for the word and row gaps in this box')

    def _split(self, r):
        """r rows of about equal length in letters, in order"""
        n = len(self.texts)
        r = min(r, n)
        lens = [len(t) + 1 for t in self.texts]
        target, rows, cur, acc = sum(lens) / r, [], [], 0
        for i, l in enumerate(lens):
            left_rows = r - len(rows) - 1
            if cur and acc + l / 2 > target and left_rows > 0 and n - i >= left_rows:
                rows.append(cur); cur, acc = [], 0
            cur.append(i); acc += l
        rows.append(cur)
        return rows

    def _take(self, counts):
        rows, i = [], 0
        for c in counts:
            rows.append(list(range(i, i + c))); i += c
        assert i == len(self.texts), f'rows {counts} do not add up to {len(self.texts)} words: {self.texts}'
        return rows

    def _layout(self, rows, w, h, size, gap):
        sizes = []
        for row in rows:
            unit = sum(C.text_w(self.texts[i], 1.0, self.fname) for i in row) + 0.32 * (len(row) - 1)
            sizes.append(min(size, w / unit) if unit > 0 else size)      # a row of only a dash or a quote mark takes no width
        total = sum(sizes) + gap * sum(sizes[:-1])
        if total > h:
            sizes = [s * h / total for s in sizes]
        return (sum(s * len(r) for s, r in zip(sizes, rows)) / len(self.texts), rows, sizes)

    def _way(self, i):
        return self.enter if isinstance(self.enter, str) else self.enter[i % len(self.enter)]

    def _both(self, body):
        """a band block draws its strips, then its words; any other style draws once"""
        if self.style == 'band':
            body('strip'); body('type')
        else:
            body()

    def draw(self, ctx, t):
        """draw the block at second t (inside the shot)"""
        if t < self.t0 - 0.3 or t > self.t1:
            return
        out = C.leave(t, self.t1, self.fade)
        x0, y0, x1, y1 = self.region
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2

        def body(phase=None):
            for i, (w, (px, base, s, ww)) in enumerate(zip(self.words, self.places)):
                way = self._way(i)
                d = 0.26
                if way == 'slam':                                   # a word a quarter of the screen wide or more sets off earlier
                    d += 0.14 * C.smooth(C.lin(ww, C.W * 0.2, C.W * 0.4))
                k = C.lin(t, w.t0 + 0.2 - d, w.t0 + 0.2)            # starts a hair early, so it LANDS on the syllable
                if k <= 0:
                    continue
                e = C.out_back(k)
                dx = dy = rot = 0.0
                sc = 1.0
                a = min(1.0, k * 3)
                if way == 'pop':
                    sc = e
                elif way == 'slam':
                    sc = 1 + (1 - C.out_cubic(k)) * 1.3
                    rot = (1 - C.out_cubic(k)) * 0.12 * (1 if i % 2 else -1)
                    a = C.smooth(k * 1.5)                      # it comes in twice its size: any faster and a big word flashes
                elif way == 'drop':
                    dy = -(1 - e) * s * 1.2
                elif way == 'rise':
                    dy = (1 - C.out_cubic(k)) * s * 0.7
                elif way == 'left':
                    dx = -(1 - e) * s * 1.6
                elif way == 'right':
                    dx = (1 - e) * s * 1.6
                elif way == 'grow':
                    sc = 0.6 + 0.4 * C.out_cubic(k)
                sc *= 1 + 0.08 * C.spring(t, w.t0, 3.0, 7.0)         # a small settle after it lands
                fill = self.accent_fill if (self.texts[i].lower().strip("?!.,'") in self.accent) else self.fill

                def one(px=px, base=base, s=s, ww=ww, fill=fill, i=i):
                    with C.at(ctx, px + ww / 2 + dx, base - s / 2 + dy, scale=sc, rot=rot):
                        if self.style == 'title':
                            look.title(ctx, self.texts[i], 0, s / 2, s, fill, self.fname)
                        elif self.style == 'label':             # each word on its own paper label
                            pad = s * 0.28
                            look.block(ctx, lambda: C.rrect(ctx, -ww / 2 - pad, -s / 2 - pad, ww + 2 * pad, s + 2 * pad, pad * 0.8), fill)
                            C.text(ctx, self.texts[i], 0, s / 2, s, look.S().ink, self.fname)
                        elif self.style == 'band':              # flat: each row on a solid strip that grows word by word
                            px_, py_ = s * (self.gap / 2 + 0.02), s * 0.26
                            if phase != 'type':                 # every strip first, then every word: a lower row's
                                C.rect(ctx, -ww / 2 - px_, -s / 2 - py_, ww + 2 * px_, s + 2 * py_,   # strip never
                                       look.S().col(self.band))                                       # covers type
                            if phase != 'strip':
                                C.text(ctx, self.texts[i], 0, s / 2, s, look.S().col(fill), self.fname)
                        elif self.style == 'outline':           # lettering: a thick ink outline and a hard
                            ink = look.S().col(self.band)        # shadow, no plate: the picture shows round every letter
                            C.text(ctx, self.texts[i], 0, s / 2, s, look.S().col(fill), self.fname,
                                   outline=(s * _OUTLINE, ink), shadow=(s * _SHADOW_X, s * _SHADOW_Y, ink))
                        else:                                   # 'plain'
                            C.text(ctx, self.texts[i], 0, s / 2, s, look.S().col(fill), self.fname)
                C.group(ctx, one, a)

        if out < 0.996 or self.tilt:
            def whole():
                with C.at(ctx, mx, my, scale=0.9 + 0.1 * out, rot=self.tilt):
                    ctx.translate(-mx, -my); self._both(body)
            C.group(ctx, whole, out)
        else:
            self._both(body)


def _cells(region, cell=120):
    x0, y0, x1, y1 = region
    return {(i, j) for i in range(int(x0 // cell), int(x1 // cell) + 1) for j in range(int(y0 // cell), int(y1 // cell) + 1)}


LAST_WORD = 0.4     # seconds a line's last word must be on screen before the cut that ends its shot


def check(blocks, share=0.34, cuts=None):
    """The rule as a test. Two lines in a row may not sit in the same part of the screen, and three in a row may not
    arrive the same way. With `cuts` (the film's cut times, for lines drawn inside shots), a line's last word must
    arrive at least LAST_WORD s before the cut that ends it. Call it when the film is loaded; it stops the film
    otherwise."""
    bad = []
    for b in blocks if cuts else []:
        last = b.words[-1].t0
        ends = [c for c in cuts if b.t0 < c <= b.t1]
        if ends and ends[0] - last < LAST_WORD:
            short = LAST_WORD - (ends[0] - last)
            fix = 'land the word early (up to 0.2 s)' if short < 0.2 else 'hold the shot one beat longer'
            bad.append(f'  {b.t0:6.2f}s "{" ".join(b.texts)}": the last word arrives {ends[0] - last:.2f}s before the '
                       f'cut at {ends[0]:.2f}s: {fix}')
    blocks = sorted(blocks, key=lambda b: b.t0)
    for a, b in zip(blocks, blocks[1:]):
        ca, cb = _cells(a.region), _cells(b.region)
        k = len(ca & cb) / max(1, min(len(ca), len(cb)))
        if k >= share:
            bad.append(f'  {a.t0:6.2f}s "{" ".join(a.texts)}" and {b.t0:6.2f}s "{" ".join(b.texts)}" share {k:.0%} of the screen')
    for a, b, c in zip(blocks, blocks[1:], blocks[2:]):
        if isinstance(a.enter, str) and a.enter == b.enter == c.enter:
            bad.append(f'  three lines in a row arrive by "{a.enter}", from {a.t0:.2f}s')
    if bad:
        raise SystemExit('LYRIC CHECK: lines repeat a place or an entrance\n' + '\n'.join(bad))
