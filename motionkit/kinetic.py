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
"""
import math
import cairo
from . import core as C
from . import style

WAYS = ('rise', 'drop', 'pop', 'spin', 'swing', 'left', 'right')
ORDERS = ('ltr', 'rtl', 'centre', 'edges', 'random')
POOL = 'ABCDEFGHJKLMNPQRSTUVWXYZ0123456789#%&?'


def _col(c):
    return style.CURRENT.col(c)


def _left(s, x, size, fname, align, track=0.0):
    w = C.text_w(s, size, fname, track)
    return x - (w / 2 if align == 'c' else w if align == 'r' else 0), w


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
        out = C.in_cubic(C.lin(t, t1 + rank[i] * gap, t1 + rank[i] * gap + 0.3)) if t1 is not None else 0.0
        sc = (kb if way in ('pop', 'spin', 'swing') else min(1.0, k * 3.5) ** 0.5 if k > 0 else 0.0) * (1 - out)
        dx = dy = rot = 0.0
        if way == 'rise':
            dy = (1 - kb) * size * 0.9
        elif way == 'drop':
            dy = -(1 - kb) * size * 0.9
        elif way == 'spin':
            rot = -(1 - ko) * 1.4
        elif way == 'swing':
            rot = 0.5 * C.spring(t, t0 + rank[i] * gap, 2.2, 5.0)
        elif way in ('left', 'right'):
            dx = (1 - ko) * size * 1.2 * (-1 if way == 'left' else 1)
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
    with t1 they go on and out the other side. tight=True cuts the mask at the capitals (for stacked lines of capitals). Returns the time the last word has arrived."""
    ws = _words(s, x, size, fname, align)
    done = t0 + gap * (len(ws) - 1) + dur
    if t < t0:
        return done
    c = _col(col)
    sgn = -1 if down else 1
    for i, (wd, wx, ww) in enumerate(ws):
        k = C.out_cubic(C.lin(t, t0 + i * gap, t0 + i * gap + dur))
        out = C.in_cubic(C.lin(t, t1 + i * gap, t1 + i * gap + 0.35)) if t1 is not None else 0.0
        if k <= 0 or out >= 1:
            continue
        ctx.save()
        if tight:
            ctx.rectangle(wx - size * 0.3, y - size * 1.07, ww + size * 0.6, size * 1.14)
        else:
            ctx.rectangle(wx - size * 0.3, y - size * 1.42, ww + size * 0.6, size * 1.84)
        ctx.clip()
        with C.bleed() if (k < 1 or out > 0) else _nothing():
            C.text(ctx, wd, wx, y + sgn * ((1 - k) * size * 1.9) - sgn * out * size * 1.9, size, c, fname, 'l')
        ctx.restore()
    return done


class _nothing:
    def __enter__(self): return self
    def __exit__(self, *a): return False


def stack(ctx, lines, box, t, t0, cols=('paper',), fname='display', gap=0.2, each=0.16, dur=0.5, t1=None, max_size=None):
    """a poster that builds: every line is set to the full width of the box (short lines come out huge), and the
    lines rise in one after another. box = (x, y, w, h). Returns the time the last line has arrived."""
    x, y, w, h = box
    sizes = [w / max(1e-6, C.text_w(s, 1.0, fname)) for s in lines]
    if max_size:
        sizes = [min(s, max_size) for s in sizes]
    total = sum(sizes) + gap * sum(sizes[:-1])
    if total > h:
        sizes = [s * h / total for s in sizes]
        total = h
    cy = y + (h - total) / 2
    done = t0
    for i, (s, sz) in enumerate(zip(lines, sizes)):
        cy += sz
        done = mask_rise(ctx, s, x + w / 2, cy, sz, t, t0 + i * each, cols[i % len(cols)], fname, 'c', gap=0.05, dur=dur,
                         t1=None if t1 is None else t1 + i * 0.06, down=bool(i % 2), tight=True)
        cy += sz * gap
    return done


def swap(ctx, words, x, y, size, t, times, col='accent', fname='display', align='l', dur=0.4):
    """one slot, many words: at each time in `times` the next word rolls up into the slot and the one before rolls
    out above ("fast / cheap / good"). words[0] rolls in at times[0]. Returns the width of the word showing."""
    c = _col(col)
    wmax = max(C.text_w(wd, size, fname) for wd in words)
    left = x - (wmax / 2 if align == 'c' else wmax if align == 'r' else 0)
    ctx.save()
    ctx.rectangle(left - size * 0.3, y - size * 1.42, wmax + size * 0.6, size * 1.84)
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
            C.text(ctx, wd, wx, y + (1 - k_in) * size * 1.9 - k_out * size * 1.9, size, c, fname, 'l')
        now = ww
    ctx.restore()
    return now


def highlight(ctx, s, x, y, size, t, t0, col='ink', bar='accent', fname='display', align='c', dur=0.45, lean=-0.012, pad=0.3):
    """a marker bar sweeps in behind the words from the left; the words are there from the start"""
    left, w = _left(s, x, size, fname, align)
    k = C.inout(C.lin(t, t0, t0 + dur))
    if k > 0:
        with C.at(ctx, left + w / 2, y - size / 2, rot=lean):
            C.rect(ctx, -w / 2 - size * pad, -size * (0.5 + pad), (w + 2 * size * pad) * k, size * (1 + 2 * pad), _col(bar), size * 0.12)
    C.text(ctx, s, left, y, size, C.mixc(_col('paper'), _col(col), k) if isinstance(col, str) else col, fname, 'l')


def underline(ctx, s, x, y, size, t, t0, col='paper', line='accent', fname='display', align='c', dur=0.4, wavy=0.0, lw=0.13):
    """the word, and a line that draws itself under it from the left (wavy > 0: a squiggle, in px of height)"""
    left, w = _left(s, x, size, fname, align)
    C.text(ctx, s, left, y, size, _col(col), fname, 'l')
    k = C.out_cubic(C.lin(t, t0, t0 + dur))
    if k <= 0:
        return
    yy = y + size * 0.34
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
    top = y - size * 1.02 * C.clamp(k) - size * 0.02
    amp = size * wave * (1 - C.clamp(k)) ** 0.5 * min(1.0, k * 8)
    n = 40
    pts = [(left - 4 + (w + 8) * i / n, top + amp * math.sin(i / n * 9 + t * 2.4) + amp * 0.5 * math.sin(i / n * 17 - t * 1.7)) for i in range(n + 1)]
    ctx.new_path()
    C.poly(ctx, pts + [(left + w + 4, y + size * 0.4), (left - 4, y + size * 0.4)])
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
