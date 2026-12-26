"""Kinetic type: a title, a headline or one word that moves as type. Each call draws one line at second t.

`lyrics.Block` sets sung lines word by word on their syllables. This module is for everything else that is type: a
title card, a headline, a number, a word that must land.

    kinetic.cascade(ctx, 'HELLO', x, y, 120, t, t0)                # letters arrive one after another
    kinetic.typewriter(ctx, 'npm run deploy', x, y, 60, t, t0)     # typed, with a cursor
    kinetic.scramble(ctx, 'ACCESS GRANTED', x, y, 80, t, t0)       # random letters that settle from the left
    kinetic.tracking(ctx, 'A SHORT FILM', x, y, 60, t, t0)         # wide letter-spacing that closes: a film title
    kinetic.mask_rise(ctx, 'Every word rises', x, y, 90, t, t0)    # words come up from behind their own baseline
    kinetic.stack(ctx, ['SHIP', 'IT ON', 'FRIDAY'], box, t, t0)    # lines set to one width, a poster that builds
    kinetic.swap(ctx, ['fast', 'cheap', 'good'], x, y, 90, t, [1, 2, 3])   # one slot, the word rolls over
    kinetic.highlight(ctx, 'the point', x, y, 80, t, t0)           # a marker bar sweeps in behind the words
    kinetic.underline(ctx, 'really', x, y, 80, t, t0)              # a line draws itself under the word
    kinetic.fill_up(ctx, '87%', x, y, 200, k, t)                   # outline type that fills like a glass
    kinetic.slam(ctx, 'NO', x, y, 260, t, hit)                     # one short word that lands ON the hit and rings
    kinetic.wave(ctx, 'floating', x, y, 100, t)                    # letters riding a slow wave (a word, by choice)

x, y is the anchor of the line (y the baseline), size the cap height, colours are brand names, `fname` a font of
the brand. Every entrance is eased and takes `t1=` to leave the same way; nothing pops (docs/RULES.md, Motion).
Type is read, so keep it still once it has arrived: only `wave` keeps moving, and it is for one word.
Masks, fills and lines are measured on the ink of the words themselves, so an accent (AÇÃO, VOCÊ, É) is never cut.

    python -m motionkit.kinetic --check                        # nothing pops, and no accent is cut, in every entrance
"""
import math
import sys
from contextlib import contextmanager

import cairo

from . import core as C
from . import style

WAYS = ('rise', 'drop', 'pop', 'spin', 'swing', 'left', 'right')
LAG = 2 / 30        # s: how long after a letter lands its lean straightens (one part follows another: timeline.py)
ORDERS = ('ltr', 'rtl', 'centre', 'edges', 'random')
POOL = 'ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#%&?'


def _col(c):
    return style.CURRENT.col(c)


@contextmanager
def _isolated(ctx):
    # Cairo's save/restore omits the current path.
    path = ctx.copy_path()
    ctx.save()
    ctx.new_path()
    try:
        yield
    finally:
        ctx.restore()
        ctx.new_path()
        ctx.append_path(path)


def echo(ctx, t, draw, n=3, dt=1 / 15):
    """Draw n older poses and the current pose using draw(ctx, sample_time, age), oldest first, age 0 now."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise ValueError('n must be a non-negative integer')
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError('dt must be a positive, finite number of seconds')
    for age in range(n, -1, -1):
        with _isolated(ctx):
            draw(ctx, t - age * dt, age)


def _letters(ctx, s, x, y, size, fname, align, track, stroke=False):
    width = C.text_path(ctx, s, x, y, size, fname, align, track)
    if C.LOG is not None and s.strip():
        x0, y0, x1, y1 = ctx.stroke_extents() if stroke else ctx.fill_extents()
        C.log_box(ctx, x0, y0, x1 - x0, y1 - y0, s, words=True)
    return width


@contextmanager
def window(ctx, s, x, y, size, fname='display', align='c', track=0.0):
    """Clip drawing to the letters, including accents, in the current coordinates. Yields the text advance."""
    with _isolated(ctx):
        width = _letters(ctx, s, x, y, size, fname, align, track)
        glyphs = ctx.copy_path()
        with C.clip(ctx, lambda: ctx.append_path(glyphs)):
            yield width


def outline(ctx, s, x, y, size, col='ink', fname='display', align='c', track=0.0, lw=0.04):
    """Stroke the letters without filling them. lw is a fraction of cap height. Returns the text advance."""
    if not math.isfinite(lw) or lw <= 0:
        raise ValueError('lw must be positive and finite')
    with _isolated(ctx):
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(size * lw)
        width = _letters(ctx, s, x, y, size, fname, align, track, stroke=True)
        C.src(ctx, _col(col))
        ctx.stroke()
        return width


def knockout(ctx, s, x, y, size, col='ink', fname='display', align='c', track=0.0, pad=0.12):
    """Draw an ink block with transparent letters. pad is a fraction of cap height. Returns the text advance."""
    if not math.isfinite(pad) or pad < 0:
        raise ValueError('pad must be non-negative and finite')
    with _isolated(ctx):
        width = _letters(ctx, s, x, y, size, fname, align, track)
        x0, y0, x1, y1 = ctx.fill_extents()
        if x0 >= x1 or y0 >= y1:
            return width
        colour = _col(col)
        glyphs = ctx.copy_path()
        ctx.new_path()
        p = size * pad
        ctx.rectangle(x0 - p, y0 - p, x1 - x0 + 2 * p, y1 - y0 + 2 * p)
        ctx.clip()
        # Punch only the temporary plate. Existing artwork must survive the holes.
        ctx.push_group()
        try:
            ctx.set_operator(cairo.OPERATOR_OVER)
            C.src(ctx, colour)
            ctx.paint()
            ctx.set_operator(cairo.OPERATOR_CLEAR)
            ctx.append_path(glyphs)
            ctx.fill()
        finally:
            ctx.pop_group_to_source()
        ctx.paint()
        return width


def _left(s, x, size, fname, align, track=0.0):
    w = C.text_w(s, size, fname, track)
    return x - (w / 2 if align == 'c' else w if align == 'r' else 0), w


def _ink(ctx, s, size, fname, room=0.0):
    """how far the ink of a line goes above and below its baseline, in px: (top, bottom), never less than the capitals.
    room adds a share of the size to both"""
    _, y0, _, y1 = C.ink_box(ctx, s, size, fname)
    return min(y0, -size) - room * size, max(y1, 0.0) + room * size


def _rank(n, order, seed=1):
    """for each letter, its place in the order of arrival"""
    idx = list(range(n))
    if order == 'rtl':
        idx.reverse()
    elif order == 'centre':
        idx.sort(key=lambda i: abs(i - (n - 1) / 2))
    elif order == 'edges':
        idx.sort(key=lambda i: -abs(i - (n - 1) / 2))
    elif order == 'random':
        C.rnd(seed).shuffle(idx)
    rank = [0] * n
    for place, i in enumerate(idx):
        rank[i] = place
    return rank


def cascade(ctx, s, x, y, size, t, t0, col='paper', fname='display', align='c', way='rise', order='ltr', gap=0.04,
            dur=0.4, t1=None, seed=1, track=0.0):
    """letters arrive one after another (way: rise, drop, pop, spin, swing, left, right; order: ltr, rtl, centre,
    edges, random) and, with t1, leave the same way. Returns the time the last letter has landed."""
    assert way in WAYS and order in ORDERS, f'way is one of {WAYS}, order one of {ORDERS}'
    n = len(s)
    rank = _rank(n, order, seed)
    done = t0 + gap * (n - 1) + dur
    if t < t0 or (t1 is not None and t >= t1 + gap * (n - 1) + 0.3):
        return done

    def per(i, ch):
        k = C.lin(t, t0 + rank[i] * gap, t0 + rank[i] * gap + dur)
        ko, kb = C.out_cubic(k), C.out_back(k, 1.6)
        late = C.out_cubic(C.lin(t, t0 + rank[i] * gap + LAG, t0 + rank[i] * gap + dur + LAG))      # the lean follows the letter
        out = C.in_cubic(C.lin(t, t1 + rank[i] * gap, t1 + rank[i] * gap + 0.3)) if t1 is not None else 0.0
        sc = (kb if way in ('pop', 'spin', 'swing') else C.out_cubic(C.clamp(k * 1.7))) * (1 - out)
        dx = dy = rot = 0.0
        if way == 'rise':
            dy, rot = (1 - kb) * size * 0.9, 0.16 * (1 - late)
        elif way == 'drop':
            dy, rot = -(1 - kb) * size * 0.9, -0.16 * (1 - late)
        elif way == 'spin':
            rot = -(1 - ko) * 1.4
        elif way == 'swing':
            rot = 0.5 * C.spring(t, t0 + rank[i] * gap, 2.2, 5.0)
        elif way in ('left', 'right'):
            dx, rot = (1 - ko) * size * 1.2 * (-1 if way == 'left' else 1), 0.14 * (1 - late) * (-1 if way == 'left' else 1)
        dy -= out * size * 0.6
        return dx, dy, rot, sc

    C.text(ctx, s, x, y, size, _col(col), fname, align, track, per)
    return done


def typewriter(ctx, s, x, y, size, t, t0, col='paper', fname='mono', align='l', cps=16.0, cursor='accent', t1=None):
    """the line is typed, `cps` characters a second, each key a quick grow; a block cursor follows and breathes.
    Returns the time the last character is typed."""
    done = t0 + len(s) / cps
    if t < t0 - 0.3:
        return done
    left, _ = _left(s, x, size, fname, align)
    gone = C.smooth(C.lin(t, t1, t1 + 0.3)) if t1 is not None else 0.0
    if gone >= 1:
        return done

    def per(i, ch):
        k = C.out_cubic(C.lin(t, t0 + i / cps, t0 + i / cps + 0.1))
        return 0.0, 0.0, 0.0, k * (1 - gone)

    C.text(ctx, s, left, y, size, _col(col), fname, 'l', 0.0, per)
    if cursor is not None:
        n = int(C.clamp((t - t0) * cps, 0, len(s)))
        frac = C.clamp((t - t0) * cps - n) if n < len(s) else 0.0
        cx = left + C.text_w(s[:n], size, fname) + (C.text_w(s[:n + 1], size, fname) - C.text_w(s[:n], size, fname)) * C.out_cubic(frac)
        breath = 1.0 if t < done else 0.5 + 0.5 * math.cos((t - done) * C.TAU * 0.9)      # steady while typing, then it breathes
        a = C.smooth(C.lin(t, t0 - 0.3, t0)) * (0.25 + 0.75 * breath) * (1 - gone)
        C.rect(ctx, cx + size * 0.08, y - size * 1.08, size * 0.5, size * 1.24, C.alpha(_col(cursor), a), size * 0.06)
    return done


def scramble(ctx, s, x, y, size, t, t0, col='paper', fname='mono', align='c', dur=1.2, hot='accent', seed=1, rate=14.0):
    """a decode: every slot shows random letters (in the colour `hot`) and settles on its own from the left, so the
    line reads itself out. Use a mono font: the slots keep their width. Returns the time the line is settled."""
    done = t0 + dur
    if t < t0:
        return done
    left, w = _left(s, x, size, fname, align)
    n = max(1, len(s))
    cx = left
    for i, ch in enumerate(s):
        aw = C.text_w(ch, size, fname)
        if ch != ' ':
            settle = t0 + dur * (0.25 + 0.75 * (i + 1) / n)
            grow = C.out_cubic(C.lin(t, t0 + 0.02 * i, t0 + 0.02 * i + 0.25))
            if t >= settle:
                k = C.smooth(C.lin(t, settle, settle + 0.25))               # the settled letter cools from hot to col
                C.text(ctx, ch, cx + aw / 2, y, size, C.mixc(_col(hot), _col(col), k), fname, 'c')
            else:
                r = C.rnd(seed * 1009 + i * 31 + int(t * rate))
                with C.at(ctx, cx + aw / 2, y - size / 2, scale=grow):
                    C.text(ctx, r.choice(POOL), 0, size / 2, size, _col(hot), fname, 'c')
        cx += aw
    return done


def tracking(ctx, s, x, y, size, t, t0, col='paper', fname='text', align='c', wide=0.9, dur=1.2, t1=None, track=0.12):
    """a film title: the line fades in with wide letter-spacing that closes slowly to `track`"""
    if t < t0:
        return
    k = C.out_cubic(C.lin(t, t0, t0 + dur))
    a = C.smooth(C.lin(t, t0, t0 + min(dur, 0.5))) * (1 - (C.smooth(C.lin(t, t1, t1 + 0.4)) if t1 is not None else 0.0))
    tr_ = C.mix(wide, track, k) + (0.25 * C.smooth(C.lin(t, t1, t1 + 0.4)) if t1 is not None else 0.0)
    C.group(ctx, lambda: C.text(ctx, s, x, y, size, _col(col), fname, align, tr_), a)


def _words(s, x, size, fname, align):
    """[(word, x_left, width)] of the line"""
    left, _ = _left(s, x, size, fname, align)
    out, cx = [], left
    sp = C.text_w(' ', size, fname)
    for wd in s.split(' '):
        ww = C.text_w(wd, size, fname)
        if wd:
            out.append((wd, cx, ww))
        cx += ww + sp
    return out


def mask_rise(ctx, s, x, y, size, t, t0, col='paper', fname='display', align='c', gap=0.09, dur=0.5, t1=None, down=False, tight=False):
    """every word comes up from behind its own baseline (or down from above with down=True), one after another;
    with t1 they go on and out the other side. tight=True cuts the mask at the ink of the line, accents and all (for
    stacked lines). Returns the time the last word has arrived."""
    ws = _words(s, x, size, fname, align)
    done = t0 + gap * (len(ws) - 1) + dur
    if t < t0:
        return done
    c = _col(col)
    sgn = -1 if down else 1
    up, dn = _ink(ctx, s, size, fname, 0.07)
    if not tight:
        up, dn = min(up, -1.42 * size), max(dn, 0.42 * size)
    travel = max(1.9 * size, dn - up)                              # far enough to be wholly behind the mask
    for i, (wd, wx, ww) in enumerate(ws):
        k = C.out_cubic(C.lin(t, t0 + i * gap, t0 + i * gap + dur))
        out = C.in_cubic(C.lin(t, t1 + i * gap, t1 + i * gap + 0.35)) if t1 is not None else 0.0
        if k <= 0 or out >= 1:
            continue
        ctx.save()
        ctx.rectangle(wx - size * 0.3, y + up, ww + size * 0.6, dn - up)
        ctx.clip()
        with C.bleed() if (k < 1 or out > 0) else _nothing():
            C.text(ctx, wd, wx, y + sgn * travel * (1 - k - out), size, c, fname, 'l')
        ctx.restore()
    return done


class _nothing:
    def __enter__(self): return self
    def __exit__(self, *a): return False


def stack(ctx, lines, box, t, t0, cols=('paper',), fname='display', gap=0.2, each=0.16, dur=0.5, t1=None, max_size=None):
    """a poster that builds: every line is set to the full width of the box (short lines come out huge), and the
    lines rise in one after another. A line with accents over or under its capitals gets the room they take.
    box = (x, y, w, h). Returns the time the last line has arrived."""
    x, y, w, h = box
    sizes = [w / max(1e-6, C.text_w(s, 1.0, fname)) for s in lines]
    if max_size:
        sizes = [min(s, max_size) for s in sizes]
    ink = [_ink(ctx, s, 1.0, fname) for s in lines]                  # what stands over the capitals, and under the line
    over = [max(0.0, -up - 1.0 - 0.06) for up, _ in ink]
    under = [max(0.0, dn - 0.06) for _, dn in ink]
    total = sum(sz * (1 + a + b) for sz, a, b in zip(sizes, over, under)) + gap * sum(sizes[:-1])
    if total > h:
        sizes = [s * h / total for s in sizes]
        total = h
    cy = y + (h - total) / 2
    done = t0
    for i, (s, sz) in enumerate(zip(lines, sizes)):
        cy += sz * (1 + over[i])
        done = mask_rise(ctx, s, x + w / 2, cy, sz, t, t0 + i * each, cols[i % len(cols)], fname, 'c', gap=0.05, dur=dur,
                         t1=None if t1 is None else t1 + i * 0.06, down=bool(i % 2), tight=True)
        cy += sz * (under[i] + gap)
    return done


def swap(ctx, words, x, y, size, t, times, col='accent', fname='display', align='l', dur=0.4):
    """one slot, many words: at each time in `times` the next word rolls up into the slot and the one before rolls
    out above ("fast / cheap / good"). words[0] rolls in at times[0]. Returns the width of the word showing."""
    c = _col(col)
    wmax = max(C.text_w(wd, size, fname) for wd in words)
    left = x - (wmax / 2 if align == 'c' else wmax if align == 'r' else 0)
    ink = [_ink(ctx, wd, size, fname, 0.2) for wd in words]          # room for the accents and for the little overshoot
    up, dn = min([-1.42 * size] + [a for a, _ in ink]), max([0.42 * size] + [b for _, b in ink])
    travel = max(1.9 * size, dn - up)
    ctx.save()
    ctx.rectangle(left - size * 0.3, y + up, wmax + size * 0.6, dn - up)
    ctx.clip()
    now = 0.0
    for i, wd in enumerate(words[:len(times)]):
        k_in = C.out_back(C.lin(t, times[i], times[i] + dur), 1.3)
        k_out = C.in_cubic(C.lin(t, times[i + 1] - 0.12, times[i + 1] + dur * 0.5)) if i + 1 < len(times) and i + 1 < len(words) else 0.0
        if t < times[i] or k_out >= 1:
            continue
        ww = C.text_w(wd, size, fname)
        wx = left + ((wmax - ww) / 2 if align == 'c' else wmax - ww if align == 'r' else 0)
        moving = C.lin(t, times[i], times[i] + dur) < 1 or k_out > 0
        with C.bleed() if moving else _nothing():
            C.text(ctx, wd, wx, y + (1 - k_in - k_out) * travel, size, c, fname, 'l')
        now = ww
    ctx.restore()
    return now


def highlight(ctx, s, x, y, size, t, t0, col='ink', bar='accent', fname='display', align='c', dur=0.45, lean=-0.012, pad=0.3, base='paper'):
    """a marker bar sweeps in behind the words from the left; the words are there from the start, in the colour `base`,
    and each letter turns to `col` as the bar reaches it"""
    left, w = _left(s, x, size, fname, align)
    k = C.inout(C.lin(t, t0, t0 + dur))
    up, dn = _ink(ctx, s, size, fname, 0.1)
    top, foot = min(-size * (1 + pad), up), max(size * pad, dn)          # the bar covers the accents too
    if k > 0:
        with C.at(ctx, left + w / 2, y, rot=lean):
            C.rect(ctx, -w / 2 - size * pad, top, (w + 2 * size * pad) * k, foot - top, _col(bar), size * 0.12)
    if k < 1:
        C.text(ctx, s, left, y, size, _col(base), fname, 'l')
        if k <= 0:
            return
        ctx.save()
        with C.at(ctx, left + w / 2, y, rot=lean):                      # what the bar has reached
            ctx.new_path(); ctx.rectangle(-w / 2 - size * pad, top - size, (w + 2 * size * pad) * k, foot - top + 2 * size)
        ctx.clip()
        with C.bleed():
            C.text(ctx, s, left, y, size, _col(col), fname, 'l')
        ctx.restore()
    else:
        C.text(ctx, s, left, y, size, _col(col), fname, 'l')


def underline(ctx, s, x, y, size, t, t0, col='paper', line='accent', fname='display', align='c', dur=0.4, wavy=0.0, lw=0.13):
    """the word, and a line that draws itself under it from the left (wavy > 0: a squiggle, in px of height)"""
    left, w = _left(s, x, size, fname, align)
    C.text(ctx, s, left, y, size, _col(col), fname, 'l')
    k = C.out_cubic(C.lin(t, t0, t0 + dur))
    if k <= 0:
        return
    yy = y + max(size * 0.34, min(size * 0.55, _ink(ctx, s, size, fname, 0.12)[1] + size * lw / 2))      # clear of a cedilla
    n = max(2, int(w * k / 10))
    pts = [(left + w * k * i / n, yy + (wavy * math.sin(w * k * i / n / (size * 0.22)) if wavy else 0.0)) for i in range(n + 1)]
    C.line(ctx, pts, _col(line), size * lw)


def fill_up(ctx, s, x, y, size, k, t=0.0, col='accent', back='muted', fname='display', align='c', wave=0.06):
    """type that fills like a glass: the letters stand in the colour `back` and the colour `col` rises inside them
    to the share k (0..1), its surface a slow wave. Ease k yourself. Keep the text itself fixed while it fills: a
    number that changes every frame pops (roll it with widgets.ticker beside it instead)."""
    left, w = _left(s, x, size, fname, align)
    C.text(ctx, s, left, y, size, _col(back), fname, 'l')
    if k <= 0:
        return
    ctx.save()
    ctx.new_path()
    C.text_path(ctx, s, left, y, size, fname, 'l')
    ctx.clip()
    up, dn = _ink(ctx, s, size, fname, 0.02)                             # from the foot of the ink to the top of its accents
    top = y + C.mix(dn, up, C.clamp(k))
    amp = size * wave * (1 - C.clamp(k)) ** 0.5 * min(1.0, k * 8)
    n = 40
    pts = [(left - 4 + (w + 8) * i / n, top + amp * math.sin(i / n * 9 + t * 2.4) + amp * 0.5 * math.sin(i / n * 17 - t * 1.7)) for i in range(n + 1)]
    ctx.new_path()
    C.poly(ctx, pts + [(left + w + 4, y + dn + size), (left - 4, y + dn + size)])
    C.fill(ctx, _col(col))
    ctx.restore()


def slam(ctx, s, x, y, size, t, hit, col='paper', fname='display', align='c', big=2.4, t1=None):
    """one short word lands ON the hit: it comes in large and fast, stops dead at its size and rings for a moment.
    For one or two words; a long line slammed is unreadable (docs/RULES.md)."""
    t_in = C.MIN_EASE
    if t < hit - t_in:
        return
    k = C.in_cubic(C.lin(t, hit - t_in, hit))
    out = C.in_cubic(C.lin(t, t1, t1 + 0.25)) if t1 is not None else 0.0
    if out >= 1:
        return
    sc = (C.mix(big, 1.0, k) + 0.05 * C.spring(t, hit, 5.0, 9.0)) * (1 - out)
    rot = 0.03 * C.spring(t, hit, 4.0, 8.0)
    left, w = _left(s, x, size, fname, align)

    def body():
        with C.at(ctx, left + w / 2, y - size / 2, scale=sc, rot=rot):
            C.text(ctx, s, 0, size / 2, size, _col(col), fname, 'c')

    if k < 1 or out > 0:
        with C.bleed():                                    # on its way in it may cross the edge on purpose
            C.group(ctx, body, C.smooth(C.lin(t, hit - t_in, hit - t_in * 0.4)))
    else:
        body()


def wave(ctx, s, x, y, size, t, col='paper', fname='display', align='c', amp=0.16, speed=0.45, spread=0.55, tilt=0.06):
    """letters riding a slow wave that travels along the word. For one word that floats, by choice: type that is
    read stays still (RULES, Motion), and nothing here keeps time with the beat."""
    def per(i, ch):
        ph = C.TAU * (speed * t - i * spread / C.TAU)
        return 0.0, size * amp * math.sin(ph), tilt * math.cos(ph), 1.0
    C.text(ctx, s, x, y, size, _col(col), fname, align, 0.0, per)


# ---------- the check: python -m motionkit.kinetic --check ----------
SAMPLE = 'AÇÃO É JÁ'                                          # the words of the check: an accent over and under capitals


def cases():
    """[(name, draw(ctx, t))] of every entrance and exit in this file, at about 1 s in and from 2.6 s out"""
    x, y, s = C.W / 2, C.H * 0.55, SAMPLE
    size = min(160, C.W * 0.12)
    out = [(f'cascade {w}', lambda ctx, t, w=w: cascade(ctx, s, x, y, size, t, 1.0, way=w, t1=2.6)) for w in WAYS]
    box = (C.W * 0.15, C.H * 0.1, C.W * 0.7, C.H * 0.8)
    out += [('typewriter', lambda ctx, t: typewriter(ctx, s, C.W * 0.15, y, size * 0.75, t, 1.0, t1=2.6)),
            ('scramble', lambda ctx, t: scramble(ctx, s, x, y, size * 0.75, t, 1.0)),
            ('tracking', lambda ctx, t: tracking(ctx, s, x, y, size * 0.75, t, 1.0, t1=2.6)),
            ('mask_rise', lambda ctx, t: mask_rise(ctx, s, x, y, size, t, 1.0, t1=2.6)),
            ('mask_rise tight', lambda ctx, t: mask_rise(ctx, s, x, y, size, t, 1.0, t1=2.6, tight=True)),
            ('stack', lambda ctx, t: stack(ctx, ['AÇÃO', 'É JÁ, VOCÊ'], box, t, 1.0, t1=2.6)),
            ('swap', lambda ctx, t: swap(ctx, ['RÁPIDO', 'BOM', 'AÇÃO'], x, y, size, t, [1.0, 1.8, 2.6], align='c')),
            ('highlight', lambda ctx, t: highlight(ctx, s, x, y, size, t, 1.0)),
            ('underline', lambda ctx, t: underline(ctx, s, x, y, size, t, 1.0)),
            ('fill_up', lambda ctx, t: fill_up(ctx, s, x, y, size, C.inout(C.lin(t, 1.0, 2.2)), t)),
            ('slam', lambda ctx, t: slam(ctx, s, x, y, size, t, 1.0, t1=2.6))]
    return out


def accent_problems(tight=0.0):
    """entrances that cut a letter once it has arrived: [(name, share of the ink missing)]. The same words are drawn
    plainly beside it, and nothing may be missing. tight > 0 cuts that share off the top on purpose (the self-test)"""
    from . import steady
    import numpy as np
    x, y, s = C.W / 2, C.H * 0.55, SAMPLE
    size = min(160, C.W * 0.12)
    done = 2.4
    whole = steady.ink(lambda ctx, t: C.text(ctx, s, x, y, size, _col('paper'), 'display', 'c'), done, 0.5)
    tests = [('mask_rise', lambda ctx, t: mask_rise(ctx, s, x, y, size, t, 1.0)),
             ('mask_rise tight', lambda ctx, t: mask_rise(ctx, s, x, y, size, t, 1.0, tight=True)),
             ('swap', lambda ctx, t: swap(ctx, [s], x, y, size, t, [1.0], align='c')),
             ('fill_up', lambda ctx, t: fill_up(ctx, s, x, y, size, 1.0, t, back=(0, 0, 0, 0)))]
    out = []
    for name, fn in tests:
        a = steady.ink(fn, done, 0.5)
        if tight:
            a[:int((y - size * (1 + tight)) * 0.5)] = 0
        gone = float(np.clip(whole - a, 0, 1).sum() / whole.sum())
        if gone > 0.01:
            out.append((name, round(gone, 3)))
    return out


def check(verbose=True):
    """every way type comes and goes: nothing turns up or goes missing in one frame, and no accent is cut by a mask or
    left empty by a fill. Each question is tried on a planted fault first. Returns the problems, as lines"""
    from . import steady
    bad = []
    if not steady.blobs(lambda ctx, t: C.text(ctx, SAMPLE, C.W / 2, C.H / 2, 120, _col('paper'), 'display') if t > 1 else None, 0.5, 1.5) \
            or not accent_problems(0.02):
        bad.append('kinetic: the check does not see its own planted faults')
    n = 0
    for name, fn in cases():
        n += 1
        for t, x, y, share in steady.blobs(fn, 0.6, 3.4, pad=300)[:1]:
            bad.append(f'{name}: at {t:.2f} s a piece at ({x:.0f}, {y:.0f}) turns up or goes in one frame, {share:.0%} of its size')
    bad += [f'{name}: {gone:.0%} of the ink of "{SAMPLE}" is cut' for name, gone in accent_problems()]
    if verbose:
        print('\n'.join('  ' + b for b in bad) + ('\n' if bad else '') + f'kinetic: {n} entrances, {len(bad)} problem{"" if len(bad) == 1 else "s"}')
    return bad


if __name__ == '__main__':
    import os
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    sys.exit(1 if check() else 0)
