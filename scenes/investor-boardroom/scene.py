"""Investor boardroom: a long table in front of a wall of glass over the city, high-backed chairs, pendant lamps.

The film sits its people on `founder` (one end) and investor_1..3 (the other end), each the bottom of the chest
behind the table, and writes on `paper` (a box on the table). dial 0: warm afternoon light. dial 1: a cold night, the
city lit below, empty chairs grown along the table between the two sides. Anchors: founder, investor_1..3, table (x,
y of its top), paper (box), window (box), floor, person_h.
"""
import math
from motionkit import core as C, look, props, buildings as B
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'founder': 'bust', 'investor_2': 'bust'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ty, ph = H * 0.72, H * 0.4
        fx, ix = W * 0.14, (W * 0.7, W * 0.8, W * 0.9)
        win = (W * 0.04, H * 0.08, W * 0.92, H * 0.5)
    else:
        ty, ph = H * 0.8, H * 0.24
        fx, ix = W * 0.16, (W * 0.62, W * 0.78, W * 0.94)
        win = (W * 0.04, H * 0.14, W * 0.92, H * 0.44)
    A = {'floor': ty + ph * 0.55, 'person_h': ph, 'founder': (fx, ty + ph * 0.02), 'table': (W / 2, ty), 'window': win,
         'paper': (W * 0.4, ty - ph * 0.012, ph * 0.3, ph * 0.03)}
    for i, x in enumerate(ix):
        A[f'investor_{i + 1}'] = (x, ty + ph * 0.02)
    A['_'] = {'ix': ix, 'fx': fx}
    return A


def framings():
    """camera keys: wide (the room), close (the founder's chair), far (the investors' end), insert (the paper)"""
    A = layout()
    ph = A['person_h']
    fx, fy = A['founder']
    px, py, pw, phh = A['paper']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.9, fx, fy - ph * 0.42),
            'far': fit(1.5 if landscape() else 1.2, A['_']['ix'][1], fy - ph * 0.42),
            'insert': fit(3.0, px + pw / 2, py - ph * 0.08)}


def _chair(ctx, x, y, h, col, k=1.0):
    """a high-backed leather chair seen from the front, behind the table: a tall back with wings and a headrest"""
    s = look.S()
    with C.grow_from(ctx, x, y, k):
        back = [(x - h * 0.26, y), (x - h * 0.3, y - h * 0.75), (x - h * 0.2, y - h), (x + h * 0.2, y - h), (x + h * 0.3, y - h * 0.75), (x + h * 0.26, y)]
        look.block(ctx, lambda: props._rpoly(ctx, back, h * 0.08), col, shadow=False)
        props._shade(ctx, lambda: props._rpoly(ctx, back, h * 0.08), 0, y - h, 0, y, 0.22)
        for q in (0.3, 0.52, 0.74):
            C.line(ctx, [(x - h * 0.2, y - h * q), (x + h * 0.2, y - h * q)], C.alpha(s.ink, 0.14), h * 0.012)


def back(ctx, t, dial=0.0, **o):
    """the wall of glass with the city behind it, the pendant lamps, the chairs behind the table"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.2) / 0.6))
    ph = A['person_h']
    tx, ty = A['table']
    wx, wy, ww, wh = A['window']
    warm = C.mixc(s.accent, s.paper, 0.45)
    cold = C.mixc(tone('sky'), s.primary, 0.35)
    wall = C.mixc(C.mixc(tone('wall'), tone('wood'), 0.3), C.mixc(tone('night'), s.primary, 0.2), 0.75 * n)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
    # the city through the glass: sky of the hour, two rows of far buildings, windows coming on
    sky = C.mixc(C.mixc(tone('sky'), warm, 0.35 * (1 - n)), C.mixc(tone('night'), s.ink, 0.4), n)
    with C.clip(ctx, lambda: ctx.rectangle(wx, wy, ww, wh)):
        C.rect(ctx, wx, wy, ww, wh, sky)
        C.circle(ctx, wx + ww * 0.78, wy + wh * (0.3 + 0.5 * d), ph * 0.16, C.alpha(C.mixc(s.paper, s.accent, 0.5), 1 - n))
        r = C.rnd(8)
        for i in range(30):
            C.circle(ctx, wx + r.random() * ww, wy + r.random() * wh * 0.6, r.uniform(1.5, 3), C.alpha(s.paper, n * (0.5 + 0.5 * C.wob(t, 0.4, i))))
        B.skyline(ctx, wx - 50, wx + ww + 50, wy + wh, wh * 0.62, seed=6, col=C.mixc(sky, C.mixc(s.primary, s.ink, 0.5), 0.35), lit=n, t=t)
        B.skyline(ctx, wx - 50, wx + ww + 50, wy + wh, wh * 0.4, seed=12, col=C.mixc(sky, C.mixc(s.primary, s.ink, 0.5), 0.6), lit=n, t=t)
        C.rect(ctx, wx, wy, ww, wh, C.alpha(s.paper, 0.05))
    panes = 6 if landscape() else 3
    for i in range(panes + 1):
        C.rect(ctx, wx + ww * i / panes - ph * 0.012, wy, ph * 0.024, wh, C.mixc(s.ink, s.muted, 0.3))
    C.rect(ctx, wx - ph * 0.02, wy - ph * 0.02, ww + ph * 0.04, ph * 0.03, C.mixc(s.ink, s.muted, 0.3))
    C.rect(ctx, wx - ph * 0.02, wy + wh - ph * 0.01, ww + ph * 0.04, ph * 0.04, C.mixc(s.ink, s.muted, 0.3))
    # the floor and a long rug
    fl = A['floor']
    with C.bleed():
        C.rect(ctx, -300, wy + wh + ph * 0.03, W + 600, H, C.mixc(wall, s.ink, 0.12))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(C.mixc(tone('wood'), s.ink, 0.3), tone('night'), 0.4 * n))
    # pendant lamps: warm at first, cold by the end; the one over the founder dims
    lamps = 5 if landscape() else 3
    for i in range(lamps):
        lx = W * (0.14 + 0.72 * i / (lamps - 1))
        k = 1.0 - 0.6 * n * (1 - i / (lamps - 1))
        bx = lx
        by = wy + wh * (0.34 if landscape() else 0.5)
        C.line(ctx, [(lx, -20), (bx, by)], C.mixc(s.ink, s.muted, 0.3), 3)
        lc = C.mixc(warm, cold, n)
        with C.bleed():
            ctx.set_source(C.lgrad(0, by, 0, ty, [(0, C.alpha(lc, 0.3 * k * (0.7 + 0.3 * math.sin(t * 0.45 + i)))), (1, C.alpha(lc, 0.0))]))
            C.poly(ctx, [(bx - ph * 0.07, by), (bx + ph * 0.07, by), (bx + ph * 0.55, ty), (bx - ph * 0.55, ty)]); ctx.fill()
        glow(ctx, bx, by, ph * 0.3, lc, 0.5 * k * (0.95 + 0.05 * C.wob(t, 0.5, i)))
        look.block(ctx, lambda bx=bx, by=by: C.rrect(ctx, bx - ph * 0.09, by - ph * 0.05, ph * 0.18, ph * 0.06, ph * 0.02), C.mixc(s.ink, s.muted, 0.25), shadow=False)
    # the chairs: the founder's, the investors', and the empty ones that grow in between
    leather = C.mixc(C.mixc(s.ink, s.primary, 0.3), tone('night'), 0.2 * n)
    fx = A['_']['fx']
    ix = A['_']['ix']
    step = ix[1] - ix[0]
    empties = []
    x = fx + step
    while x < ix[0] - step * 0.5:
        empties.append(x); x += step
    for j, x in enumerate(reversed(empties)):
        _chair(ctx, x, ty + ph * 0.3, ph * 1.02, C.mixc(leather, wall, 0.25), C.out_back(C.clamp(d * (len(empties) + 1.5) - 0.4 - j)))
    _chair(ctx, fx, ty + ph * 0.3, ph * 1.02, C.mixc(leather, s.secondary, 0.25))
    for x in ix:
        _chair(ctx, x, ty + ph * 0.3, ph * 1.12, leather)


def front(ctx, t, dial=0.0, **o):
    """the long table across the frame with its paper, a carafe and glasses, and the cold light settling on it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.2) / 0.6))
    ph = A['person_h']
    tx, ty = A['table']
    wood = C.mixc(C.mixc(tone('wood'), s.ink, 0.35), tone('night'), 0.3 * n)
    with C.bleed():
        C.rect(ctx, -300, ty + ph * 0.07, W + 600, H - ty + 300, C.mixc(wood, s.ink, 0.3))
        look.block(ctx, lambda: ctx.rectangle(-300, ty, W + 600, ph * 0.09), wood, shadow=False)
        ctx.set_source(C.lgrad(0, ty, 0, ty + ph * 0.09, [(0, C.alpha(s.paper, 0.22 - 0.08 * n + 0.05 * math.sin(t * 0.45))), (1, C.alpha(s.paper, 0.0))]))
        ctx.rectangle(-300, ty, W + 600, ph * 0.09); ctx.fill()
    px, py, pw, phh = A['paper']
    C.rect(ctx, px, py, pw, phh * 0.45, s.paper, phh * 0.1)
    C.line(ctx, [(px + pw * 1.12, py + phh * 0.2), (px + pw * 1.5, py + phh * 0.2)], C.mixc(s.ink, s.primary, 0.4), phh * 0.3)      # a pen
    for i, x in enumerate(A['_']['ix']):
        props.cup(ctx, x - ph * 0.22, ty, ph * 0.09, 'soft', kind='glass', steam=0.0)
    props.cup(ctx, A['_']['fx'] + ph * 0.24, ty, ph * 0.08, 'paper', steam=1.0 - d, t=t)
