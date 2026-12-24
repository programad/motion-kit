"""Numbers and charts that move: a counter that rolls, a ring that fills, a line that draws, bars that race.

Everything takes k (0 nothing .. 1 all there) or the value itself, so any ease drives it:

    data.odometer(ctx, value, x, y, 120)                   # digits roll like a meter: no digit ever jumps
    data.count(ctx, 0, 1280, k, x, y, 120, suffix=' users')   # the same, from a to b by k
    data.ring(ctx, x, y, 120, k * 0.72)                    # a progress ring with a round end
    data.donut(ctx, x, y, 150, [5, 3, 2], k)               # shares sweep in one after the other
    data.gauge(ctx, x, y, 160, v)                          # a half dial and its needle
    data.line_chart(ctx, box, values, k)                   # the line draws left to right, its area follows
    data.hbars(ctx, box, values, k, labels)                # a ranking: bars grow one after the other
    data.progress(ctx, x, y, w, h, k)                      # a loading bar
    data.timeline(ctx, x0, x1, y, ['idea', 'build', 'ship'], k)   # a line with stops that pop as it reaches them
    data.sparkline(ctx, box, values, k)                    # the small chart beside a number

box = (x, y, w, h). Colours are brand names. Text is in the brand's fonts ('display', 'text', 'mono').
`widgets.bars` (upright bars) lives in widgets.py; these are the rest of the family.
"""
import math
from . import core as C
from . import style
from . import lines as _lines


def _col(c):
    return style.CURRENT.col(c) if isinstance(c, str) else c


def odometer(ctx, value, x, y, size, col='ink', fname='display', align='c', decimals=0, prefix='', suffix='', sep=',',
             min_digits=1, roll=0.35, tight=False):
    """a number shown as rolling digits (y = the baseline). The last digit rolls to the next over the last `roll`
    share of each unit; a digit before it turns over only while the ones after pass from 9 to 0, as on a meter.
    The width never changes while it counts (min_digits): leading zeros keep their place unseen; with tight=True a
    place opens only as its first digit rolls in, for a number that follows something (the end of a bar). A film in
    Portuguese passes sep='.', and the decimals then follow a comma. Returns the width drawn"""
    c = _col(col)
    scale = 10 ** decimals
    v = max(0.0, abs(value)) * scale
    whole = int(math.floor(v + 1e-9))
    frac = v - whole
    digits = max(min_digits + decimals, len(str(whole)), decimals + 1)
    cell = max(C.text_w(d, size, fname) for d in '0123456789') * 1.04
    sepw = C.text_w(sep, size, fname) if sep else 0
    dot = ',' if sep == '.' else '.'
    dotw = C.text_w(dot, size, fname)
    pw = C.text_w(prefix, size, fname) if prefix else 0
    sw = C.text_w(suffix, size, fname) if suffix else 0
    neg = C.text_w('-', size, fname) * 1.2 if value < 0 else 0
    pitch = size * 1.5
    carry = C.smooth(C.clamp((frac - (1 - roll)) / roll)) if roll > 0 else 0.0     # the last digit: a soft step at the end of each unit
    pos = []                                               # from the last digit to the first: (digit, turn 0..1 to the next)
    rest = whole
    turning = carry
    for i in range(digits):
        d = rest % 10
        pos.append((d, turning))
        turning = turning if d == 9 else 0.0               # a 9 that turns takes the next one with it
        rest //= 10
    # how much of each place stands, from the last digit: 1, 0 for a leading zero, in between while its first digit rolls in
    stands = [1.0 if j <= decimals or whole >= 10 ** j else pos[j][1] for j in range(digits)]
    room = [s if tight else 1.0 for s in stands]
    seps = [j for j in range(decimals + 3, digits, 3)] if sep else []       # the separator after digit j
    total = pw + neg + sum(room) * cell + sum(room[j] for j in seps) * sepw + (dotw if decimals else 0) + sw
    cx = x - (total / 2 if align == 'c' else total if align == 'r' else 0)
    if prefix:
        C.text(ctx, prefix, cx, y, size, c, fname, 'l'); cx += pw
    if neg:
        C.text(ctx, '-', cx, y, size, c, fname, 'l'); cx += neg
    for i in range(digits):
        j = digits - 1 - i                                 # index from the right
        d, turn = pos[j]
        ctx.save()
        ctx.rectangle(cx - 2, y - size * 1.22, cell + 4, size * 1.5)
        ctx.clip()
        oy = turn * pitch
        mid = cx + cell * room[j] / 2
        if j <= decimals or whole >= 10 ** j:              # not a leading zero
            C.text(ctx, str(d), mid, y - oy, size, c, fname, 'c')
        if turn > 0:                                       # the next digit rolls up from below (also the first one to stand here)
            C.text(ctx, str((d + 1) % 10), mid, y - oy + pitch, size, c, fname, 'c')
        ctx.restore()
        cx += cell * room[j]
        if decimals and j == decimals:
            C.text(ctx, dot, cx, y, size, c, fname, 'l'); cx += dotw
        elif j in seps:
            if stands[j] > 0.004:                          # it comes in with the digit before it
                C.text(ctx, sep, cx, y, size, C.alpha(c, stands[j]), fname, 'l')
            cx += sepw * room[j]
    if suffix:
        C.text(ctx, suffix, cx, y, size, c, fname, 'l')
    return total


def count(ctx, a, b, k, x, y, size, col='ink', fname='display', align='c', decimals=0, prefix='', suffix='', sep=',', ease=None):
    """count from a to b as k goes 0..1 (eased out by default: quick at first, settling on the number), on rolling digits.
    a and b are rounded to `decimals`, so the last digit comes to rest whole"""
    e = (ease or C.out_cubic)(C.clamp(k))
    a, b = round(a, decimals), round(b, decimals)
    width = len(str(int(max(abs(a), abs(b)))))
    return odometer(ctx, C.mix(a, b, e), x, y, size, col, fname, align, decimals, prefix, suffix, sep, min_digits=width)


def ring(ctx, x, y, r, k, col='accent', track='muted', lw=None, start=-math.pi / 2, track_a=0.3, cap=True):
    """a progress ring: a faint full track and an arc that fills clockwise to the share k, with a round end"""
    lw = lw if lw is not None else r * 0.2
    c = _col(col)
    if track:
        ctx.new_path(); ctx.arc(x, y, r, 0, C.TAU)
        C.stroke(ctx, C.alpha(_col(track), track_a), lw)
    k = C.clamp(k)
    if k > 0.0005:
        ctx.new_path(); ctx.arc(x, y, r, start, start + C.TAU * k)
        C.stroke(ctx, c, lw, cap_round=cap)


def donut(ctx, x, y, r, shares, k, cols=('primary', 'secondary', 'accent', 'paper', 'muted'), lw=None, gap=0.03, start=-math.pi / 2, pull=None):
    """a donut chart: the shares sweep in one after the other, clockwise, as k goes 0..1. lw = r makes it a pie.
    pull = index of a share that sits a little out from the rest"""
    lw = lw if lw is not None else r * 0.42
    tot = float(sum(shares)) or 1.0
    k = C.clamp(k)
    a0 = start
    done = 0.0
    for i, s in enumerate(shares):
        f = s / tot
        kk = C.clamp((k - done) / f) if f > 0 else 0
        done += f
        a1 = a0 + C.TAU * f
        if kk > 0.0005 and C.TAU * f > gap:
            mid = (a0 + a1) / 2
            ox, oy = (math.cos(mid) * r * 0.1, math.sin(mid) * r * 0.1) if pull == i else (0, 0)
            ctx.new_path(); ctx.arc(x + ox, y + oy, r - lw / 2, a0 + gap / 2, a0 + gap / 2 + (C.TAU * f - gap) * kk)
            C.stroke(ctx, _col(cols[i % len(cols)]), lw, cap_round=False)
        a0 = a1


def gauge(ctx, x, y, r, v, col='accent', track='muted', needle='ink', lw=None, zones=None):
    """a half dial: v (0..1) fills the arc and turns the needle. zones = [(share_end, colour), ...] colours the track
    in bands (green, amber, red). Drive v with a spring for a needle that overshoots"""
    lw = lw if lw is not None else r * 0.18
    ctx.new_path(); ctx.arc(x, y, r, math.pi, C.TAU)
    C.stroke(ctx, C.alpha(_col(track), 0.3), lw, cap_round=False)
    if zones:
        a = 0.0
        for end, zc in zones:
            ctx.new_path(); ctx.arc(x, y, r, math.pi * (1 + a), math.pi * (1 + end))
            C.stroke(ctx, C.alpha(_col(zc), 0.55), lw, cap_round=False)
            a = end
    vv = C.clamp(v)
    if not zones and vv > 0.0005:
        ctx.new_path(); ctx.arc(x, y, r, math.pi, math.pi * (1 + vv))
        C.stroke(ctx, _col(col), lw, cap_round=False)
    ang = math.pi * (1 + C.clamp(v, -0.04, 1.04))
    with C.at(ctx, x, y, rot=ang):
        C.poly(ctx, [(r * 0.92, 0), (0, -r * 0.055), (-r * 0.12, 0), (0, r * 0.055)]); C.fill(ctx, _col(needle))
    C.circle(ctx, x, y, r * 0.09, _col(needle))


def _chart_pts(box, values, lo=None, hi=None, smooth=True):
    x, y, w, h = box
    lo = min(values) if lo is None else lo
    hi = max(values) if hi is None else hi
    span = (hi - lo) or 1.0
    pts = [(x + w * i / max(1, len(values) - 1), y + h - h * (v - lo) / span) for i, v in enumerate(values)]
    if not smooth or len(pts) < 3:
        return pts
    out = []
    for i in range(len(pts) - 1):                          # Catmull-Rom through the points, kept monotone in x
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for j in range(12):
            u = j / 12
            yy = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u * u + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u ** 3)
            out.append((C.mix(p1[0], p2[0], u), min(y + h, max(y, yy))))
    out.append(pts[-1])
    return out


def line_chart(ctx, box, values, k, col='accent', lw=8, fill=0.22, dot=True, lo=None, hi=None, smooth=True, axis='muted'):
    """a line chart that draws from left to right as k goes 0..1: the area under it follows the pen, a dot rides the
    tip. fill = the alpha of the area (0 for none); axis = colour of the base line (None for none)"""
    x, y, w, h = box
    c = _col(col)
    if axis:
        C.line(ctx, [(x, y + h), (x + w, y + h)], C.alpha(_col(axis), 0.5), max(2.0, lw * 0.35))
    k = C.clamp(k)
    if k <= 0.0005:
        return None
    part = _lines._cut([_chart_pts(box, values, lo, hi, smooth)], 0.0, k)
    if not part:
        return None
    p = part[0]
    if fill:
        C.poly(ctx, [(p[0][0], y + h)] + p + [(p[-1][0], y + h)])
        ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, C.alpha(c, fill)), (1, C.alpha(c, 0.0))])); ctx.fill()
    C.line(ctx, p, c, lw)
    if dot:
        C.circle(ctx, p[-1][0], p[-1][1], lw * 1.5, c)
        C.circle(ctx, p[-1][0], p[-1][1], lw * 0.7, _col('paper'))
    return p[-1]


def sparkline(ctx, box, values, k, col='secondary', lw=5):
    """the small chart beside a number: a bare line that draws, with a dot on its last point"""
    return line_chart(ctx, box, values, k, col, lw, fill=0.0, dot=True, axis=None)


def hbars(ctx, box, values, k, labels=None, cols=('accent',), track='muted', gap=0.35, size=None, fname='text', text_col='ink',
          lag=0.5, vmax=None, show_values=False, lead=None, decimals=0):
    """a ranking of horizontal bars: they grow from the left one after the other (lag = how much they overlap) as k
    goes 0..1. labels sit left of the bars; show_values counts each bar's number at its end; lead = index of the
    bar to draw in the next colour of cols (the one the film is about); decimals = the places its numbers show"""
    x, y, w, h = box
    n = len(values)
    row = h / n
    bh = row * (1 - gap)
    size = size if size is not None else bh * 0.5
    lw_ = max((C.text_w(s, size, fname) for s in labels), default=0) + size * 0.8 if labels else 0
    vmax = vmax if vmax is not None else (max(values) or 1.0)
    room = max(size * 3.2, size * 0.5 + C.text_w(f'{max(vmax, *values):,.{decimals}f}', size, fname) * 1.08) if show_values else 0   # a long number stays in the box
    bx, bw = x + lw_, w - lw_ - room
    for i, v in enumerate(values):
        t0 = lag * i / max(1, n - 1) if n > 1 else 0
        kk = C.out_cubic(C.lin(k, t0, t0 + 1 - lag))
        by = y + i * row + (row - bh) / 2
        if track:
            C.rect(ctx, bx, by, bw, bh, C.alpha(_col(track), 0.18), bh / 2)
        cname = cols[1 % len(cols)] if lead == i and len(cols) > 1 else cols[0]
        ww = bw * (v / vmax) * kk
        if ww > 1:
            C.rect(ctx, bx, by, max(ww, min(bh, ww)), bh, _col(cname), min(bh, ww) / 2)
        if labels:
            a = C.smooth(C.lin(k, t0, t0 + 0.25))
            C.text(ctx, labels[i], bx - size * 0.6, by + bh / 2 + size / 2, size, C.alpha(_col(text_col), a), fname, 'r')
        if show_values and kk > 0.02:
            odometer(ctx, round(v, decimals) * kk, bx + ww + size * 0.5, by + bh / 2 + size / 2, size, text_col, fname, 'l', decimals,
                     min_digits=len(str(int(abs(round(v))))), tight=True)


def progress(ctx, x, y, w, h, k, col='accent', track='muted', t=None, track_a=0.25):
    """a loading bar from the left: a pill that fills to the share k. With t, a soft band of light keeps crossing the
    filled part, so a bar that waits is not dead"""
    C.rect(ctx, x, y, w, h, C.alpha(_col(track), track_a), h / 2)
    ww = max(0.0, w * C.clamp(k))
    if ww < 1:
        return
    ww = max(ww, h)
    c = _col(col)
    C.rect(ctx, x, y, ww, h, c, h / 2)
    if t is not None:
        ctx.save(); ctx.new_path(); C.rrect(ctx, x, y, ww, h, h / 2); ctx.clip()
        u = (t * 0.45) % 1.6 - 0.3
        sx = x + w * u
        ctx.set_source(C.lgrad(sx - h * 2, 0, sx + h * 2, 0, [(0, C.alpha(_col('paper'), 0.0)), (0.5, C.alpha(_col('paper'), 0.35)), (1, C.alpha(_col('paper'), 0.0))]))
        ctx.rectangle(x, y, ww, h); ctx.fill()
        ctx.restore()


def timeline(ctx, x0, x1, y, stops, k, col='ink', hot='accent', lw=6, size=28, fname='text', r=None, now=None, below=True):
    """a timeline from x0 to x1: the line draws with k, each stop's dot pops as the line reaches it and its label
    comes in under (or over) it. now = index of the stop that is ringed in the hot colour"""
    c = _col(col)
    r = r if r is not None else lw * 2.2
    n = len(stops)
    k = C.clamp(k)
    C.line(ctx, [(x0, y), (x1, y)], C.alpha(c, 0.2), lw)
    if k > 0.0005:
        C.line(ctx, [(x0, y), (C.mix(x0, x1, k), y)], c, lw)
    for i, s in enumerate(stops):
        u = i / max(1, n - 1)
        px = C.mix(x0, x1, u)
        reach = 0.12 / max(1, n - 1) + 0.04
        s0 = max(0.0, u - reach)                           # the first stop comes in from k = 0, the last is at rest at k = 1
        pk = C.out_back(C.lin(k, s0, min(1.0, s0 + reach * 1.5)), 2.2) if k > s0 else 0.0
        if pk <= 0.001:
            continue
        hotc = _col(hot) if now == i else c
        C.circle(ctx, px, y, r * pk, hotc)
        if now == i:
            ctx.new_path(); ctx.arc(px, y, r * 1.9 * pk, 0, C.TAU)
            C.stroke(ctx, C.alpha(hotc, 0.6), lw * 0.5)
        a = C.smooth(C.lin(k, s0, s0 + reach))
        dy = (r * 2 + size * 1.25) if below else -(r * 2 + size * 0.35)
        C.text(ctx, s, px, y + dy + (8 if below else -8) * (1 - a), size, C.alpha(hotc if now == i else c, a), fname, 'c')
