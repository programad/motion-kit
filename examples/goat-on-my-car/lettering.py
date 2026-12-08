"""This film's lyric lettering: the sung words as blocks of type that land on their syllables, in a different place
and a different manner from line to line. It is the same idea as the kit's lyrics.py with two looks of its own
(letters inside a dark edge, and words on labels) and rows that each fill the width of their box.

  Line(track, t0, t1, block(...), block(...))   the words sung in [t0, t1), split over one or more blocks
  block(box, rows, pick=..., enter=..., look=...)   some of those words, set inside box = (x, y, w, h)

A block is laid out once, when the film is loaded: its words are broken into rows, every row is set as large as the
box's width allows (so a short row is big and a long row is small), and the whole block is made smaller if it is
taller than the box. Each word then has its final place before it is sung, and comes in on its own onset (pop, slam,
drop, slide, rise, grow), so nothing shifts when the next word arrives.

`check(lines)` is the rule as a test: no two lines in a row sit in the same part of the screen, and no three in a row
come in the same way. The film calls it when it is loaded and stops if it fails.
"""
import math
import cairo
from motionkit.core import *
from motionkit import style
from draw import fill_rrect, pill

FONT = 'display'
ENTERS = ('pop', 'slam', 'drop', 'left', 'right', 'rise', 'grow')


def _c(name):
    """a colour of the film's brand (brand.json): cream letters, gold for the joke word, maroon labels, a dark edge"""
    return getattr(style.CURRENT, name)


def clean(w, upper=True):
    """a sung word as it is set: capitals (unless upper is False), no quotes, no comma or full stop (a ? or ! stays)"""
    w = w.strip().strip('"“”').rstrip('.,;:')
    return w.upper() if upper else w


def block(box, rows=None, pick=None, enter='pop', look='edge', size=170, fill=None, align='c', valign='c', rot=0.0,
          accent=(), out=None, drift=None, lead=None, gap=0.22, col=None, acc_col=None, font=None, edge=None,
          label=None, dur=None, alt=None, snug=False):
    """the description of one block; Line() lays it out.
    box     (x, y, w, h) the block is set inside
    rows    how many words on each row, e.g. (2, 1, 3); default: all on one row
    pick    (i0, i1): which of the line's words this block holds (default: all)
    enter   how a word comes in: one of ENTERS, or one for each row
    look    'edge' (the letter in cream or gold inside a dark edge) or 'sticker' (each word on a label)
    font    the typeface (default: the brand's display face); edge: the colour of the edge
    label   the dark colour of the labels of 'sticker'; the light one is `col`, the joke word's `acc_col`
    dur     how long a word takes to come in (default 0.26 s, 0.5 s for 'rise'); it lands on its onset
    alt     'sticker': the colour of every second label (default: the light colour with dark letters)
    snug    'sticker': a label is as wide as its word plus a third of a letter each side (for wide typefaces)
    size    the largest letter size a row may take
    fill    for each row, the share of the box's width it is set to (default 1.0 each)
    accent  words (lower case) set in gold
    out     when the block leaves (default: it stays until the shot is cut)
    drift   (dx, dy, t0, t1): the block moves by that much over that time
    lead    row pitch as a share of the letter size (default 1.1; 0.98 for labels)"""
    if lead is None:
        lead = 0.98 if look == 'sticker' else 1.1
    if look not in ('edge', 'sticker'):
        raise SystemExit(f'lyric block: no such look: {look!r}')
    return dict(box=box, rows=rows, pick=pick, enter=enter, look=look, size=size, fill=fill, align=align, valign=valign,
                rot=rot, accent=set(accent), out=out, drift=drift, lead=lead, gap=gap, col=col, acc_col=acc_col,
                font=font or FONT, edge=edge or _c('edge'), label=label or _c('maroon'), dur=dur, alt=alt, snug=snug)


def _layout(words, b):
    x, y, w, h = b['box']
    rows = b['rows'] or (len(words),)
    if sum(rows) != len(words):
        raise SystemExit(f"lyric block: rows {rows} do not add up to its {len(words)} words {[a for a, *_ in words]}")
    fill = b['fill'] if b['fill'] and len(b['fill']) == len(rows) else (1.0,) * len(rows)
    enters = b['enter'] if isinstance(b['enter'], (tuple, list)) else (b['enter'],) * len(rows)
    enters = tuple(enters) + (enters[-1],) * (len(rows) - len(enters))
    gap, lead = b['gap'], b['lead']
    sticker = b['look'] == 'sticker'; FONT = b['font']
    ink, padk = (0.66, 0.33) if sticker and b['snug'] else (1.0, 0.5 if sticker else 0.0)   # letters as a share of the row, padding each side
    lines, sizes, i = [], [], 0
    for n, f in zip(rows, fill):
        ws = words[i:i + n]; i += n
        nat = sum(text_w(a, 1000, FONT) for a, *_ in ws) / 1000 * ink + (gap + 2 * padk) * (len(ws) - 1) + 2 * padk
        lines.append(ws); sizes.append(min(b['size'], w * f / nat))
    total = sum(s * lead for s in sizes)
    k = min(1.0, h / total)
    sizes = [s * k for s in sizes]; total *= k
    yy = y + (h - total) / 2 if b['valign'] == 'c' else y if b['valign'] == 't' else y + h - total
    out = []
    for ri, (ws, s) in enumerate(zip(lines, sizes)):
        pad = s * padk                                # a label is wider than its word by half a letter each side
        ww = [text_w(a, s * ink, FONT) + 2 * pad for a, *_ in ws]
        rw = sum(ww) + gap * s * (len(ws) - 1)
        xx = x + (w - rw) / 2 if b['align'] == 'c' else x if b['align'] == 'l' else x + w - rw
        for (a, on, raw), wd in zip(ws, ww):
            out.append(dict(s=a, on=on, x=xx + wd / 2, y=yy + s * lead / 2, size=s, w=wd, row=ri, n=len(out),
                            enter=enters[ri], acc=raw.lower().strip('"“”?!\'.,;:') in b['accent']))
            xx += wd + gap * s
        yy += s * lead
    return out


class Line:
    """one sung line, laid out: Line(track, t0, t1, block(...), ...). draw(ctx, t) draws what has been sung so far.
    upper=False keeps the words as they are written (a line set as chat labels reads better in sentence case)."""
    def __init__(self, track, t0, t1, *blocks, name='', upper=True):
        self.name = name; self.t0 = t0
        allw = [(clean(w.text, upper), w.t0, w.text) for w in track.words if t0 - 1e-6 <= w.t0 < t1 and clean(w.text)]
        self.text = ' '.join(a for a, *_ in allw)
        self.blocks = []
        for b in blocks:
            i0, i1 = b['pick'] or (0, len(allw))
            self.blocks.append((b, _layout(allw[i0:i1 if i1 is not None else len(allw)], b)))
        self.enters = tuple(sorted({wd['enter'] for _, ws in self.blocks for wd in ws}))

    def cells(self, n=120):
        """the squares of an n-pixel grid this line's words cover"""
        out = set()
        for b, ws in self.blocks:
            for wd in ws:
                x0, x1 = wd['x'] - wd['w'] / 2, wd['x'] + wd['w'] / 2
                y0, y1 = wd['y'] - wd['size'] * 0.55, wd['y'] + wd['size'] * 0.55
                for cx in range(int(x0 // n), int(x1 // n) + 1):
                    for cy in range(int(y0 // n), int(y1 // n) + 1):
                        out.add((cx, cy))
        return out

    def draw(self, ctx, t):
        """draw the line at second t (inside the shot)"""
        for b, ws in self.blocks:
            a_out = 1.0
            if b['out'] is not None:
                a_out = 1 - smooth(lin(t, b['out'], b['out'] + 0.22))
                if a_out <= 0:
                    continue
            ox = oy = 0.0
            if b['drift']:
                dx, dy, ta, tb = b['drift']; e = lin(t, ta, tb); ox, oy = dx * e, dy * e
            for wd in ws:
                _word(ctx, wd, t, b, ox, oy, a_out)


def _word(ctx, wd, t, b, ox, oy, a_out):
    slow = wd['enter'] == 'rise'
    dur = b['dur'] or (0.5 if slow else 0.26)
    k = lin(t, wd['on'] - dur * (0.6 if slow else 1.0), wd['on'] + (dur * 0.4 if slow else 0.0))
    if k <= 0:
        return
    s, size = wd['s'], wd['size']
    sgn = 1 if wd['n'] % 2 else -1
    dx = dy = 0.0; sc = 1.0; r = b['rot'] + 0.012 * sgn; al = min(1.0, k * 2.5) * a_out
    en = wd['enter']
    if en == 'slam':
        e = out_cubic(k); sc = mix(2.3, 1.0, e) + 0.06 * spring(t, wd['on'], 3.0, 6.0); r += -0.14 * (1 - e) * sgn
    elif en == 'pop':
        e = out_back(k, 1.9); dy = size * 0.55 * (1 - e); sc = 0.7 + 0.3 * e
    elif en == 'drop':
        e = out_back(k, 2.2); dy = -size * 1.5 * (1 - e); r += 0.3 * (1 - e) * sgn
    elif en == 'left':
        e = out_cubic(k); dx = -240 * (1 - e)
    elif en == 'right':
        e = out_cubic(k); dx = 240 * (1 - e)
    elif en == 'grow':
        e = out_back(k, 1.6); sc = max(0.02, e)
    elif en == 'rise':
        e = smooth(k); dy = size * 0.3 * (1 - e); al = e * a_out
    else:
        raise SystemExit(f'lyric block: no such way in: {en!r}')
    fill = (b['acc_col'] or _c('gold')) if wd['acc'] else (b['col'] or _c('cream'))
    FONT, EDGE = b['font'], b['edge']

    def one():
        ctx.save(); ctx.translate(wd['x'] + ox + dx, wd['y'] + oy + dy); ctx.rotate(r); ctx.scale(sc, sc)
        if b['look'] == 'sticker':
            dark, light, gold = b['label'], b['col'] or _c('cream'), b['acc_col'] or _c('gold')
            bg, fg = (gold, dark) if wd['acc'] else ((dark, light) if wd['n'] % 2 == 0 else (b['alt'], light) if b['alt'] else (light, dark))
            ctx.rotate(0.02 * sgn)
            ctx.save(); ctx.translate(4, 6); fill_rrect(ctx, -wd['w'] / 2, -size * 0.43, wd['w'], size * 0.86, size * 0.16, (0, 0, 0, 0.25)); ctx.restore()
            pill(ctx, s, 0, 0, size * 0.66, fg, bg, FONT, (wd['w'] - text_w(s, size * 0.66, FONT)) / 2 / (size * 0.66), 0.15, r=size * 0.16)
        else:
            w = text_w(s, size, FONT)
            log_box(ctx, -w / 2, -size * 0.57, w, size * 1.14, 'lyric')
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.new_path(); text_path(ctx, s, size * 0.045, size / 2 + size * 0.08, size, FONT, 'c')
            ctx.set_line_width(size * 0.15); src(ctx, (0, 0, 0, 0.28)); ctx.stroke()
            ctx.new_path(); text_path(ctx, s, 0, size / 2, size, FONT, 'c')
            ctx.set_line_width(size * 0.15); src(ctx, EDGE); ctx.stroke_preserve(); src(ctx, fill); ctx.fill()
        ctx.restore()
    group(ctx, one, al)


def check(lines, same=0.34, verbose=False):
    """the rule as a test: `lines` in the order they are sung. Two lines in a row may not cover the
    same part of the screen (the share of grid squares they have in common stays under `same`), and three lines in a
    row may not all come in the same single way. Returns the faults as text; an empty list is a pass."""
    bad = []
    for a, b in zip(lines, lines[1:]):
        ca, cb = a.cells(), b.cells()
        j = len(ca & cb) / max(1, len(ca | cb))
        if verbose:
            print(f'{a.name:>5} -> {b.name:<5} shared {j:.2f}  {b.text}')
        if j >= same:
            bad.append(f'"{a.text}" ({a.name}) and "{b.text}" ({b.name}) sit in the same place (shared {j:.2f})')
    for a, b, c in zip(lines, lines[1:], lines[2:]):
        if len(a.enters) == 1 and a.enters == b.enters == c.enters:
            bad.append(f'three lines in a row come in the same way ({a.enters[0]}): {a.name}, {b.name}, {c.name}')
    return bad
