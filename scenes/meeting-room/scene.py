"""Meeting room: a whiteboard on the wall, a window, a clock, a long table with four swivel chairs behind it.

The film draws on `board` (a blank box), stands the presenter on `presenter` (feet) and sits people on seat_1..4
(the bottom of the chest, behind the table). dial 0: a clean board in the morning. dial 1: the board is spaghetti
(boxes and arrows, no words), the chairs are pushed back and turned, the clock has run on and it is dark outside.
Anchors: board (box), presenter, seat_1..seat_4, table (x, y of its top), window (box), clock, floor, person_h.
Options: diagram=False (the film draws its own board), hours (the clock at dial 0, default 10.0).
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, come

STANDINS = {'presenter': 'stand', 'seat_2': 'bust'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.7, H * 0.4
        bd = (W * 0.44, H * 0.27, W * 0.42, H * 0.34)
        win, clock = (W * 0.86, H * 0.27, W * 0.17, H * 0.32), (W * 0.1, H * 0.16)
        tx, tw, ty = W * 0.5, W * 0.74, H * 0.82
        px = W * 0.13
    else:
        fl, ph = H * 0.6, H * 0.27
        bd = (W * 0.4, H * 0.25, W * 0.64, H * 0.2)
        win, clock = (W * 0.87, H * 0.25, W * 0.2, H * 0.2), (W * 0.1, H * 0.08)
        tx, tw, ty = W * 0.5, W * 1.1, H * 0.8
        px = W * 0.1
    A = {'floor': fl, 'person_h': ph, 'board': (bd[0] - bd[2] / 2 + bd[2] * 0.012, bd[1] - bd[3] / 2 + bd[2] * 0.012, bd[2] * 0.976, bd[3] - bd[2] * 0.024),
         'presenter': (px, fl + (ty - fl) * 0.25), 'table': (tx, ty), 'clock': clock,
         'window': (win[0] - win[2] / 2, win[1] - win[3] / 2, win[2], win[3])}
    n = 4
    xs = [tx - tw * 0.36 + i * tw * 0.72 / (n - 1) for i in range(n)]
    for i, x in enumerate(xs):
        A[f'seat_{i + 1}'] = (x, ty + ph * 0.03)
    A['_'] = {'bd': bd, 'win': win, 'tw': tw, 'xs': xs}
    return A


def framings():
    """camera keys: wide (the room), medium (the board), close (a seat)"""
    A = layout()
    bx, by, bw, bh = A['_']['bd']
    sx, sy = A['seat_2']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(min(1.8, C.W / (bw * 1.25)), bx, by + bh * 0.1),
            'close': fit(2.0, sx, sy - A['person_h'] * 0.4)}


def _spaghetti(ctx, box, d, t):
    """boxes and arrows drawn on with the dial: five tidy boxes first, then arrows that cross and loop"""
    s = look.S()
    x, y, w, h = box
    r = C.rnd(11)
    cols = (s.primary, C.mixc(s.ink, s.muted, 0.3), s.secondary, s.accent)
    nodes = [(x + w * (0.12 + 0.19 * i), y + h * (0.3 + 0.36 * (i % 2))) for i in range(5)]
    lw = max(2.0, w * 0.006)
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
        for i, (nx, ny) in enumerate(nodes):
            k = come(d, 0.06 + i * 0.08, 0.12)                    # all five are there before an arrow needs them
            if k > 0.01:
                bw_, bh_ = w * 0.11, h * 0.16
                ctx.new_path(); C.rrect(ctx, nx - bw_ / 2, ny - bh_ / 2, bw_ * k, bh_, h * 0.02)
                C.stroke(ctx, C.alpha(cols[i % 4], 0.9 * C.clamp(k * 5)), lw)
        pairs = [(0, 1), (1, 2), (2, 3), (3, 4), (0, 2), (1, 3), (4, 0), (2, 4), (3, 0), (4, 1), (1, 4), (0, 3), (2, 0), (3, 1)]
        for j, (a, b) in enumerate(pairs):
            k = come(d, (2.3 + j * 0.55) / 9.5, 0.1)
            r1, r2 = r.random() - 0.5, r.random() - 0.5
            if k <= 0.01:
                continue
            (x0, y0), (x1, y1) = nodes[a], nodes[b]
            bend = r1 * h * (0.5 + 1.2 * j / len(pairs))
            mx, my = (x0 + x1) / 2 + r2 * w * 0.1 * (j > 3), (y0 + y1) / 2 + bend
            pts = []
            for u in (q / 48 for q in range(49)):                # from the edge of one box to the edge of the other
                px, py = (1 - u) ** 2 * x0 + 2 * u * (1 - u) * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * u * (1 - u) * my + u * u * y1
                if all(abs(px - nx) > w * 0.062 or abs(py - ny) > h * 0.1 for nx, ny in (nodes[a], nodes[b])):
                    pts.append((px, py))
            pts = pts[:max(4, int(round(len(pts) * k)))]
            C.line(ctx, pts, C.alpha(cols[(j + 1) % 4], 0.85), lw)
            tip = C.smooth(C.clamp((k - 0.8) / 0.18))
            if tip > 0:
                ex, ey = pts[-1]
                ang = math.atan2(ey - pts[-3][1], ex - pts[-3][0])
                for da in (2.6, -2.6):
                    C.line(ctx, [(ex, ey), (ex + math.cos(ang + da) * w * 0.018 * tip, ey + math.sin(ang + da) * w * 0.018 * tip)], C.alpha(cols[(j + 1) % 4], 0.85), lw)


def back(ctx, t, dial=0.0, **o):
    """the wall, the window with the sky of the hour, the clock, the whiteboard and what the meeting drew on it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.3) / 0.6))
    fl, ph = A['floor'], A['person_h']
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(tone('wall'), tone('night'), 0.4 * n))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(C.mixc(tone('floor'), s.primary, 0.12), s.ink, 0.1 + 0.25 * n))
        C.rect(ctx, -300, fl - ph * 0.03, W + 600, ph * 0.03, C.mixc(s.paper, s.ink, 0.12 + 0.3 * n))
    wx, wy, ww, wh = A['_']['win']
    props.window(ctx, wx, wy, ww, wh, night=n, t=t, curtains=None, blind=0.25)
    props.wall_clock(ctx, *A['clock'], ph * 0.11, o.get('hours', 10.0) + 7.5 * d, t)
    bx, by, bw, bh = A['_']['bd']
    a = props.whiteboard(ctx, bx, by, bw, bh)
    if o.get('diagram', True):
        _spaghetti(ctx, a['board'], d, t)
    with C.bleed():                                           # the daylight the window lays across the floor: it breathes as clouds pass
        a_ = (0.16 + 0.1 * math.sin(t * 0.45)) * (1 - n)
        ctx.set_source(C.lgrad(0, fl, 0, H, [(0, C.alpha(s.paper, a_)), (1, C.alpha(s.paper, 0.0))]))
        C.poly(ctx, [(wx - ww * 0.5, fl), (wx + ww * 0.5, fl), (wx - ww * 0.6, H + 50), (wx - ww * 2.6, H + 50)]); ctx.fill()
        ctx.set_source(C.lgrad(0, 0, 0, fl, [(0, C.alpha(s.paper, a_ * 0.5)), (1, C.alpha(s.paper, 0.0))]))
        ctx.rectangle(-300, -300, W + 600, fl + 300); ctx.fill()
    if landscape():
        props.plant(ctx, W * 0.965, fl, ph * 0.7, 'snake', t=t)
    # the chairs behind the table: they roll back and turn as the meeting drags on
    r = C.rnd(3)
    for i, x in enumerate(A['_']['xs']):
        k = C.smooth(C.clamp(d * 2.4 - 0.5 - 0.3 * (i % 3)))
        dx = (r.random() - 0.5) * ph * 0.5 * k
        up = ph * 0.05 * k                                   # a seat is lower than a table: only the backs and the arms show over it
        props.office_chair(ctx, x + dx, A['table'][1] + ph * 0.42 - up, ph * 0.82 * (1 - 0.06 * k), col=('primary', 'secondary')[i % 2],
                           turn=(r.random() - 0.5) * 2 * k + 0.08 * math.sin(t * 0.5 + i) * (0.3 + k), shadow=False)
    if n > 0.01:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.shade(tone('night'), -0.5), 0.12 * n))


def front(ctx, t, dial=0.0, **o):
    """the long table in front of the seats, with what a long meeting leaves on it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    tx, ty = A['table']
    tw, ph = A['_']['tw'], A['person_h']
    wood = C.mixc(tone('wood'), s.paper, 0.12)
    with C.bleed():
        C.soft_shadow(ctx, tx, H + 10, tw * 0.5, ph * 0.1, 0.2)
        C.rect(ctx, tx - tw * 0.47, ty + ph * 0.05, tw * 0.94, H - ty + 60, C.mixc(wood, s.ink, 0.3))
        look.block(ctx, lambda: C.rrect(ctx, tx - tw / 2, ty, tw, ph * 0.08, ph * 0.03), wood, shadow=False)
    xs = A['_']['xs']
    for i in range(6):                                         # cups and paper arrive as it drags on
        k = C.out_back(come(d, (1.1 + i * 0.45) / 3.6, 0.12))
        if k > 0.01:
            x = xs[i % 4] + ph * (0.24 if i % 2 else -0.26)
            with C.grow_from(ctx, x, ty, k):
                if i % 3 == 2:
                    C.rect(ctx, x - ph * 0.09, ty - ph * 0.012, ph * 0.18, ph * 0.014, s.paper, ph * 0.004)
                else:
                    props.cup(ctx, x, ty, ph * 0.075, ('paper', 'accent', 'soft', 'secondary')[i % 4], steam=0.5 if i == 0 else 0.0, t=t,
                              kind='paper' if i % 2 else 'mug')
