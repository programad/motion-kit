"""Map: a flat map of an invented island in seven regions that fill with colour, on a quiet sea.

No real country: it says "where" and "how far it spread" without pointing at a place. The film puts marks on
region_1..7 (the middle of each region) and words on `legend` (a box). dial 0: empty. dial 1: every region filled,
each from its middle, a pin on each. Anchors: region_1..region_7, legend (box), sea (a point of open water),
person_h. Options: values (seven numbers 0..1 instead of the dial), order, pins=False, cols (brand colour names).
region(i) returns a region's outline (i from 1) for the film's own highlight.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, deep_sky, fit, landscape, come

STANDINS = {}

_P = {'a': (0.15, 0.24), 'b': (0.35, 0.15), 'c': (0.57, 0.13), 'd': (0.82, 0.09), 'e': (0.90, 0.36), 'f': (0.80, 0.58),
      'g': (0.73, 0.78), 'h': (0.56, 0.94), 'i': (0.36, 0.80), 'j': (0.21, 0.63), 'k': (0.09, 0.44),
      'm': (0.40, 0.40), 'n': (0.62, 0.41), 'p': (0.52, 0.62)}
_R = ('kabm', 'bcnm', 'cden', 'nefgp', 'mnp', 'pghi', 'kmpij')
_COAST = 'abcdefghijk'
_HUE = (2, 1, 0, 2, 0, 0, 1)                      # which of the three colours each region takes: no two neighbours share one


def _box():
    W, H = C.W, C.H
    if landscape():
        size = min(W * 0.62, H * 0.98)
        return (W * 0.56 - size / 2, H * 0.5 - size / 2, size)
    size = W * 1.04
    return (W * 0.5 - size / 2, H * 0.46 - size / 2, size)


def _pt(key):
    x0, y0, size = _box()
    u, v = _P[key]
    return (x0 + u * size, y0 + v * size)


def _edge(k1, k2):
    """the points between two corners: every border wanders a little, the same way for both regions it divides"""
    a, b = sorted((k1, k2))
    (ax, ay), (bx, by) = _P[a], _P[b]
    seed = ord(a) * 31 + ord(b)
    coast = a in _COAST and b in _COAST
    ln = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / ln, (bx - ax) / ln
    out = 1.0 if nx * ((ax + bx) / 2 - 0.5) + ny * ((ay + by) / 2 - 0.5) > 0 else -1.0
    n = 14 if coast else 9
    pts = []
    for q in range(1, n):
        u = q / n
        env = math.sin(math.pi * u) ** 0.6                    # nothing moves at the corners, where regions meet
        if coast:                                             # a shore swells out to sea, with bays and small teeth on it
            off = out * 0.012 + 0.02 * math.sin(seed * 1.7 + u * 7.4) + 0.006 * math.sin(seed * 0.9 + u * 19.0)
        else:                                                 # a border follows a river
            off = 0.013 * math.sin(seed * 1.7 + u * 6.4) + 0.004 * math.sin(seed * 0.7 + u * 16.0)
        off *= env
        pts.append((ax + (bx - ax) * u + nx * off, ay + (by - ay) * u + ny * off))
    if a != k1:
        pts.reverse()
    x0, y0, size = _box()
    return [(x0 + u * size, y0 + v * size) for u, v in pts]


def _outline(keys):
    pts = []
    for q, k in enumerate(keys):
        pts.append(_pt(k))
        pts += _edge(k, keys[(q + 1) % len(keys)])
    return pts


def region(i):
    """the outline [(x, y), ...] of region i (1 to 7) on this screen"""
    return _outline(_R[i - 1])


def _mid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    x0, y0, size = _box()
    A = {'person_h': size * 0.2, 'sea': (W * 0.1, H * 0.2) if landscape() else (W * 0.16, H * 0.9),
         'legend': (W * 0.035, H * 0.56, W * 0.19, H * 0.36) if landscape() else (W * 0.3, H * 0.82, W * 0.64, H * 0.13)}
    for i in range(7):
        A[f'region_{i + 1}'] = _mid([_pt(k) for k in _R[i]])
    return A


def framings():
    """camera keys: wide (the island), close (one region), coast (the sea and the shore)"""
    A = layout()
    x0, y0, size = _box()
    rx, ry = A['region_4']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(2.0, rx, ry),
            'coast': fit(1.7, x0 + size * 0.2, y0 + size * 0.5)}


def _path(ctx, pts):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def back(ctx, t, dial=0.0, **o):
    """the sea with its slow swell, a boat, a compass with no letters, the island's regions and what has filled"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    x0, y0, size = _box()
    sea = C.mixc(deep_sky(0.3), s.paper, 0.15)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, sea)
        step = size * 0.125                                     # a faint chart grid
        xx = x0 % step - step
        while xx < W + step:
            C.line(ctx, [(xx, -50), (xx, H + 50)], C.alpha(s.paper, 0.1), 2); xx += step
        yy = y0 % step - step
        while yy < H + step:
            C.line(ctx, [(-50, yy), (W + 50, yy)], C.alpha(s.paper, 0.1), 2); yy += step
        r = C.rnd(9)                                            # the swell: short strokes that drift and fade
        for i in range(46):
            bx, by, ph_ = r.random() * W, r.random() * H, r.random()
            u = (t * 0.12 + ph_) % 1.0
            x = (bx + u * size * 0.16) % (W + 80) - 40
            a = math.sin(u * math.pi) * 0.3
            ln = size * 0.03
            ctx.new_path(); ctx.move_to(x - ln, by)
            ctx.curve_to(x - ln * 0.4, by - ln * 0.3, x + ln * 0.4, by + ln * 0.3, x + ln, by)
            C.stroke(ctx, C.alpha(s.paper, a), 3)
    coast = _outline(_COAST)
    # the shallows and the shore, then the land
    for grow, col in ((size * 0.05, C.alpha(s.paper, 0.14)), (size * 0.024, C.alpha(s.paper, 0.22))):
        _path(ctx, coast); ctx.set_line_join(1); C.stroke(ctx, col, grow * 2 * (1 + 0.06 * math.sin(t * 0.8)))
    ctx.save(); ctx.translate(size * 0.008, size * 0.012)
    _path(ctx, coast); C.fill(ctx, C.alpha(s.ink, 0.16))
    ctx.restore()
    land = C.mixc(s.paper, tone('plant'), 0.16)
    _path(ctx, coast); C.fill(ctx, land)
    order = o.get('order', (5, 2, 1, 7, 6, 4, 3))
    vals = o.get('values')
    cols = [s.col(c) for c in o.get('cols', ('primary', 'secondary', 'accent'))]
    R = size * 0.4
    fills = []
    for rank, i in enumerate(order):
        pts = region(i)
        raw = C.clamp(vals[i - 1]) if vals else come(d, (rank + 0.5) / 8.2, 0.12)
        k = raw
        fills.append((i, raw))
        if k > 0.01:
            mx, my = A[f'region_{i}']
            col = C.mixc(cols[(_HUE[i - 1] if len(cols) == 3 else rank) % len(cols)], s.paper, 0.12 + 0.12 * (rank % 2))
            with C.clip(ctx, lambda pts=pts: _path(ctx, pts)):
                C.circle(ctx, mx, my, R * k, col)                   # the colour spreads from the region's middle
                C.circle(ctx, mx, my, R * k * 0.98, C.alpha(s.paper, 0.06))
    for i in range(1, 8):                                       # borders over the fills, the coast over the borders
        _path(ctx, region(i)); ctx.set_line_join(1); C.stroke(ctx, C.mixc(s.paper, s.muted, 0.1), size * 0.008)
    _path(ctx, coast); ctx.set_line_join(1); C.stroke(ctx, C.mixc(s.ink, s.muted, 0.35), size * 0.006)
    if o.get('pins', True):
        for i, k in fills:
            g = C.clamp(k * 1.8 - 0.75)                          # the pin comes as the colour reaches the borders
            if g > 0:
                mx, my = A[f'region_{i}']
                pr = size * 0.018
                with C.grow_from(ctx, mx, my, g, C.smooth):
                    C.soft_shadow(ctx, mx, my, pr * 0.9, pr * 0.3, 0.25)
                    look.block(ctx, lambda mx=mx, my=my, pr=pr: (ctx.new_path(), ctx.move_to(mx, my), ctx.curve_to(mx - pr * 1.4, my - pr * 1.6, mx - pr * 1.1, my - pr * 3.4, mx, my - pr * 3.4),
                                                                 ctx.curve_to(mx + pr * 1.1, my - pr * 3.4, mx + pr * 1.4, my - pr * 1.6, mx, my), ctx.close_path()), C.mixc(s.ink, s.muted, 0.15), shadow=False)
                    C.circle(ctx, mx, my - pr * 2.3, pr * 0.42, s.paper)
    # a small boat that crosses the open water, bobbing
    sx, sy = A['sea']
    bx = sx + math.sin(t * 0.1) * size * 0.05
    by = sy + math.sin(t * 1.1) * size * 0.004
    bs = size * 0.022
    with C.at(ctx, bx, by, rot=math.sin(t * 1.1) * 0.05):
        C.poly(ctx, [(-bs * 1.3, 0), (bs * 1.3, 0), (bs * 0.9, bs * 0.5), (-bs * 0.9, bs * 0.5)]); C.fill(ctx, C.mixc(tone('wood'), s.ink, 0.2))
        C.poly(ctx, [(0, -bs * 0.1), (0, -bs * 1.9), (bs * 1.0, -bs * 0.1)]); C.fill(ctx, s.paper)
        C.poly(ctx, [(-bs * 0.15, -bs * 0.1), (-bs * 0.15, -bs * 1.5), (-bs * 0.9, -bs * 0.1)]); C.fill(ctx, C.mixc(s.paper, s.accent, 0.5))
    # a compass rose with no letters
    cx, cy = (W * 0.93, H * 0.14) if landscape() else (W * 0.86, H * 0.08)
    cr = size * 0.045
    C.circle(ctx, cx, cy, cr * 1.15, C.alpha(s.paper, 0.16))
    for q in range(4):
        a = q * math.pi / 2 + math.sin(t * 0.5) * 0.02
        tip = (cx + math.sin(a) * cr, cy - math.cos(a) * cr)
        l_ = (cx + math.sin(a - 1.57) * cr * 0.2, cy - math.cos(a - 1.57) * cr * 0.2)
        r_ = (cx + math.sin(a + 1.57) * cr * 0.2, cy - math.cos(a + 1.57) * cr * 0.2)
        C.poly(ctx, [tip, l_, (cx, cy)]); C.fill(ctx, tone('alarm') if q == 0 else C.mixc(s.ink, s.muted, 0.2))
        C.poly(ctx, [tip, r_, (cx, cy)]); C.fill(ctx, C.mixc(tone('alarm'), s.ink, 0.25) if q == 0 else C.mixc(s.ink, s.muted, 0.45))
    # the blank legend card
    lx, ly, lw, lh = A['legend']
    C.soft_shadow(ctx, lx + lw / 2, ly + lh, lw * 0.5, lh * 0.04, 0.16)
    look.block(ctx, lambda: C.rrect(ctx, lx, ly, lw, lh, min(lw, lh) * 0.06), C.mixc(s.paper, sea, 0.06), shadow=False)


def front(ctx, t, dial=0.0, **o):
    """nothing lies over the map"""
    return None
