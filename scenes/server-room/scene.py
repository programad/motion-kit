"""Server room: an aisle between two rows of racks running to a far wall, the lights of every rack blinking.

dial 0: calm green lights, the ceiling strips on. dial 1: the lights red, an alarm beacon turning on the ceiling and
its red light sweeping the whole room. Anchors: aisle (feet of a person standing in the aisle), beacon, rack (box of
the nearest left rack face), far_wall (box).
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'aisle': 'stand'}
RACKS = 6                       # per side


def _room():
    W, H = C.W, C.H
    if landscape():
        far = (W * 0.40, H * 0.30, W * 0.60, H * 0.60)
    else:
        far = (W * 0.32, H * 0.34, W * 0.68, H * 0.56)
    near = (-W * 0.18, -H * 0.12, W * 1.18, H * 1.02)
    return near, far


def _g(u):
    """depth 0 (near) .. 1 (far) to how far the picture has shrunk: fast at first, like real perspective"""
    return (1 - 1 / (1 + 3 * u)) / 0.75


def _pt(side, u, h):
    """a point on the left (-1) or right (1) wall, or the floor middle (0), at depth u and height h (0 floor, 1 ceiling)"""
    near, far = _room()
    g = _g(u)
    x0, y0, x1, y1 = (C.mix(a, b, g) for a, b in zip(near, far))
    x = {-1: x0, 0: (x0 + x1) / 2, 1: x1}[side]
    return x, y1 - h * (y1 - y0)


def layout():
    """anchors for this screen size"""
    near, far = _room()
    ax, ay = _pt(0, 0.32, 0)
    _, top = _pt(0, 0.32, 1)
    rx0, ry0 = _pt(-1, 0.18, 0.84)
    rx1, ry1 = _pt(-1, 0.34, 0.02)
    return {'aisle': (ax, ay), 'person_h': (ay - top) * 0.6, 'beacon': _pt(0, 0.55, 0.97),
            'rack': (rx0, ry0, max(rx1 - rx0, 10), ry1 - ry0), 'far_wall': (far[0], far[1], far[2] - far[0], far[3] - far[1])}


def framings():
    """camera keys: wide (down the aisle), medium (the right row), close (one rack), insert (its lights)"""
    W, H = C.W, C.H
    A = layout()
    rx, ry, rw, rh = A['rack']
    lx, ly = _pt(-1, 0.12, 0.5)
    return {'wide': (1.0, W / 2, H / 2),
            'medium': fit(1.4, W * 0.62, H * 0.5),
            'close': fit(1.9, lx + W * 0.12, ly),
            'insert': fit(3.0, lx + W * 0.06, ly)}


def _led(dial, r, i, t):
    """the colour and brightness of one light: green, then amber, then red as the dial goes up"""
    v = r.random()
    lit = [C.smooth(C.clamp((v - dial * k_) / 0.1 + 1)) for k_ in (0.6, 1.15)]
    col = C.mixc(C.mixc(tone('alarm'), look.S().accent, lit[0]), tone('ok'), lit[1])
    rate = r.uniform(0.6, 2.4)
    calm, busy = (0.5 + 0.5 * math.sin(t * v_ * C.TAU + i) for v_ in (rate, rate * 2))     # two rates mixed: t * (a rate the
    return col, 0.35 + 0.65 * C.mix(calm, busy, C.clamp(dial))                             # dial changes) would run wild


def back(ctx, t, dial=0.0, **o):
    """the room: ceiling with light strips, floor tiles, the far wall, both rows of racks and their lights"""
    W, H = C.W, C.H
    near, far = _room()
    s = look.S()
    wall, floor = tone('wall'), tone('floor')
    dark = C.mixc(tone('night'), s.ink, 0.3)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(wall, dark, 0.6))
        # floor and ceiling as quads between the near frame and the far wall
        C.poly(ctx, [_pt(-1, 0, 0), _pt(1, 0, 0), _pt(1, 1, 0), _pt(-1, 1, 0)]); C.fill(ctx, C.mixc(floor, dark, 0.35))
        C.poly(ctx, [_pt(-1, 0, 1), _pt(1, 0, 1), _pt(1, 1, 1), _pt(-1, 1, 1)]); C.fill(ctx, C.mixc(wall, dark, 0.75))
        # floor tiles: lines across at depths, and lines running to the far wall
        for k in range(1, 12):
            u = k / 12
            C.line(ctx, [_pt(-1, u, 0), _pt(1, u, 0)], C.alpha(s.ink, 0.25), 3)
        for k in range(1, 6):
            f = k / 6
            p0 = (C.mix(_pt(-1, 0, 0)[0], _pt(1, 0, 0)[0], f), _pt(0, 0, 0)[1])
            p1 = (C.mix(_pt(-1, 1, 0)[0], _pt(1, 1, 0)[0], f), _pt(0, 1, 0)[1])
            C.line(ctx, [p0, p1], C.alpha(s.ink, 0.25), 3)
        # ceiling light strips, dimming as the alarm takes over
        lit = 1 - 0.7 * C.smooth(C.clamp(dial * 1.5 - 0.3))
        for k in range(6):
            u0, u1 = k / 6 + 0.02, k / 6 + 0.1
            for side in (-0.45, 0.45):
                pts = []
                for u, hh in ((u0, 1), (u1, 1)):
                    x, y = _pt(0, u, hh)
                    xl, _ = _pt(-1, u, hh)
                    pts.append((x + side * (x - xl) * 0.6, y))
                xa, ya = pts[0]; xb, yb = pts[1]
                wa, wb = (W * 0.05) * (1 - _g(u0) * 0.8), (W * 0.05) * (1 - _g(u1) * 0.8)
                C.poly(ctx, [(xa - wa, ya), (xa + wa, ya), (xb + wb, yb), (xb - wb, yb)])
                C.fill(ctx, C.mixc(dark, s.paper, 0.85 * lit))
    # far wall with a door
    fx0, fy0, fx1, fy1 = far
    look.block(ctx, lambda: ctx.rectangle(fx0, fy0, fx1 - fx0, fy1 - fy0), C.mixc(wall, dark, 0.45), shadow=False)
    dw, dh = (fx1 - fx0) * 0.3, (fy1 - fy0) * 0.62
    look.block(ctx, lambda: ctx.rectangle((fx0 + fx1) / 2 - dw / 2, fy1 - dh, dw, dh), C.mixc(tone('metal'), dark, 0.4), shadow=False)
    C.rect(ctx, (fx0 + fx1) / 2 - dw / 2 + dw * 0.15, fy1 - dh * 0.8, dw * 0.7, dh * 0.18, C.alpha(tone('glow'), 0.5))
    # racks, far ones first
    r = C.rnd(21)
    for side in (-1, 1):
        for k in reversed(range(RACKS)):
            u0, u1 = k / RACKS + 0.012, (k + 1) / RACKS - 0.012
            p = [_pt(side, u0, 0), _pt(side, u0, 0.84), _pt(side, u1, 0.84), _pt(side, u1, 0)]
            body = C.mixc(s.ink, tone('metal'), 0.22 + 0.1 * (k % 2))
            look.block(ctx, lambda p=p: C.poly(ctx, p), body, shadow=False, lw=3)
            # rack units and their lights
            rows = 9
            for j in range(rows):
                h = 0.06 + j * (0.74 / rows)
                a0, a1 = _pt(side, u0 + 0.008, h), _pt(side, u1 - 0.008, h)
                b0 = _pt(side, u0 + 0.008, h + 0.6 / rows)
                th = abs(b0[1] - a0[1])
                C.poly(ctx, [a0, a1, (a1[0], a1[1] - th * (a1[1] - _pt(side, u1, h + 0.6 / rows)[1]) / max(th, 1e-3)), b0])
                C.fill(ctx, C.mixc(body, s.ink, 0.35))
                for i in range(4):
                    f = 0.15 + i * 0.12
                    x = C.mix(a0[0], a1[0], f)
                    y = C.mix(a0[1], a1[1], f) - th * 0.5
                    col, on = _led(dial, r, i + j * 4 + k * 40, t)
                    rad = max(1.2, min(th * 0.16, abs(a1[0] - a0[0]) * 0.045))
                    C.circle(ctx, x, y, rad, C.alpha(col, on))
    # the alarm's red light over the whole room
    a = C.smooth(C.clamp((dial - 0.45) * 2.2))
    if a > 0.01:
        bx, by = layout()['beacon']
        ang = t * 4.5
        sweep = 0.5 + 0.5 * math.cos(ang)
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(tone('alarm'), 0.10 * a + 0.12 * a * sweep))
        glow(ctx, bx, by, max(W, H) * 0.35, tone('alarm'), 0.5 * a * sweep)


def front(ctx, t, dial=0.0, **o):
    """the beacon on the ceiling (it turns red and spins with the dial) and cables hanging near the camera"""
    W, H = C.W, C.H
    s = look.S()
    bx, by = layout()['beacon']
    a = C.smooth(C.clamp((dial - 0.45) * 2.2))
    rr = min(W, H) * 0.025
    look.block(ctx, lambda: C.rrect(ctx, bx - rr * 1.4, by - rr * 0.4, rr * 2.8, rr * 0.6, 4), tone('metal'), shadow=False)
    look.block(ctx, lambda: ctx.arc(bx, by + rr * 0.7, rr, math.pi, 0), C.mixc(tone('metal'), tone('alarm'), 0.3 + 0.7 * a), shadow=False)
    # cables sag from the ceiling at the top of the picture and sway a little
    with C.bleed():
        for k, (x0, x1, sag) in enumerate(((-0.05, 0.28, 0.09), (0.7, 1.05, 0.07), (0.15, 0.4, 0.05))):
            xa, xb = W * x0, W * x1
            sw = 6 * C.wob(t, 0.17, k)
            ctx.new_path(); ctx.move_to(xa, -10)
            ctx.curve_to(xa + (xb - xa) * 0.3, H * sag + sw, xa + (xb - xa) * 0.7, H * sag + sw, xb, -10)
            C.stroke(ctx, C.mixc(s.ink, tone('night'), 0.2), 9 + 4 * k)
