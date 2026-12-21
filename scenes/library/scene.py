"""Library: a public reading room straight on: tall bookcases along the back wall either side of a tall arched window
with bare trees outside, a library ladder on its rail, a long-case clock with its pendulum swinging, a long rug and a
long reading table with a green top, balanced-arm lamps and open books; the readers sit behind it facing the camera.

The film seats its pair behind the table: `sit('seat_l', build)` and `sit('seat_r', build)` give the point and
height for figure.person(..., 'sit-chair', yaw=90), facing the camera with the table drawn over their laps by
front() (`book_l`, `book_r`: the open books in front of them, on the table top); it stands a browser on `shelf` (feet,
at the bookcase past the end of the table: on the right in a wide frame, on the left in a tall one). dial 0: a winter
afternoon, the low sun through the window laying a beam across the room and the shadows of the bars and the trees on
the floor, every seat at the table taken (in a wide frame two other readers bowed over their books), books piled at
the table's ends and gaps on the shelves. Then the beam slides and reddens, the lamps come on one by one, the other
readers leave one by one, the piles go back to the shelves and the ladder travels along its rail; dial 1: closing
time at night, the window dark with the moon in it, the room dim, the lamps lit and the empty chairs pushed in.
Options: crowd=False (no other readers), lamps (0..1, overriding the dial's). Anchors: seat_l, seat_r (seat tops),
book_l, book_r (on the table top), shelf (feet), window (box), clock (the dial), floor, person_h.
"""
import math
import cairo
from motionkit import core as C, look, amb, props
from motionkit.scenes import tone, fit, landscape, glow, come, pieces

SEAT_H = 0.2214                                          # the chairs' seat tops above the floor, in person heights (pop-sam's)
TABLE_H = 0.42                                           # the table top above the floor
STANDINS = {'seat_l': ('seated', 1.0), 'seat_r': ('seated', 1.0), 'shelf': 'stand'}
SHEET = {'close': {}}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.46 if land else 0.32)
    fl = H * (0.66 if land else 0.67)                      # the foot of the back wall
    yf = fl + ph * (0.24 if land else 0.28)                # the floor under the chairs
    if land:
        seats = {'x1': W * 0.19, 'seat_l': W * 0.39, 'seat_r': W * 0.61, 'x2': W * 0.81}
        t0, t1 = W * 0.11, W * 0.89
        win = (W * 0.5, W * 0.17)
        shelf = (W * 0.94, fl + ph * 0.06)
    else:                                                  # upright: the browser on the left, the table to the right
        seats = {'seat_l': W * 0.45, 'seat_r': W * 0.79}
        t0, t1 = W * 0.29, W * 0.97
        win = (W * 0.57, W * 0.34)
        shelf = (W * 0.14, fl + ph * 0.06)
    top_b = yf - ph * TABLE_H                              # the table top's back edge (at the chairs)
    A = {'floor': fl, 'person_h': ph}
    A['seat_l'] = (seats['seat_l'], yf - ph * SEAT_H)
    A['seat_r'] = (seats['seat_r'], yf - ph * SEAT_H)
    A['book_l'] = (seats['seat_l'], top_b + ph * 0.05)
    A['book_r'] = (seats['seat_r'], top_b + ph * 0.05)
    A['shelf'] = shelf
    wx, ww = win
    wy0, wy1 = H * (0.05 if land else 0.1), fl - ph * 0.42
    A['window'] = (wx - ww / 2, wy0, ww, wy1 - wy0)
    cx = wx + ww / 2 + ph * 0.2
    A['clock'] = (cx, fl - ph * 1.25)
    A['_'] = {'yf': yf, 'top_b': top_b, 'seats': seats, 't0': t0, 't1': t1, 'land': land, 'cx': cx}
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a reader on seat_l or seat_r: figure.person(ctx, x, y, h, build, pose, yaw=90) rests the hips on
    the chair, facing the camera across the table"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the reading room), medium (the table and the pair), close (the pair over their books),
    window (the window and the clock), shelf (the bookcase and the ladder)"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    land = landscape()
    lx, ly = A['seat_l']
    rx, _ = A['seat_r']
    x, y, w, h = A['window']
    sx, sy = A['shelf']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.3 if land else 1.25, (lx + rx) / 2, ly - ph * 0.25),
            'close': fit(1.9 if land else 1.7, (lx + rx) / 2, ly - ph * 0.38),
            'window': fit(1.6 if land else 1.5, x + w / 2 + ph * 0.1, y + h * 0.55),
            'shelf': fit(1.8 if land else 1.6, sx + ph * (0.25 if sx < C.W / 2 else -0.25), sy - ph * 0.62)}


def _day(d, o):
    """the afternoon as numbers: sun (the beam's strength), red (how low and red), night (0..1), lamps (each lamp's
    switch), here (each extra reader still there), piles (how many books still out), ladder (along its rail)"""
    lam = o.get('lamps')
    on = [come(d, t0, 0.05) for t0 in (0.42, 0.55, 0.66, 0.79)]
    if lam is not None:
        on = [C.clamp(lam)] * 4
    return dict(sun=(1 - C.smooth(C.clamp((d - 0.5) / 0.3))), red=C.smooth(C.clamp(d / 0.7)),
                night=C.smooth(C.clamp((d - 0.62) / 0.3)), lamps=on,
                here=[(1 - come(d, 0.37, 0.08)) * o.get('crowd', True), (1 - come(d, 0.62, 0.08)) * o.get('crowd', True)],
                piles=1 - C.smooth(C.clamp((d - 0.15) / 0.6)), ladder=C.smooth(C.clamp((d - 0.1) / 0.8)),
                close=C.clamp((d - 0.9) / 0.08))


def back(ctx, t, dial=0.0, **o):
    """the wall, the window and its sky, the bookcases and the ladder, the clock, the floor, the sun's beam, the
    chairs and the other readers"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _day(d, o)
    ph, fl = A['person_h'], A['floor']
    wall = C.mixc(C.mixc(tone('wall'), tone('wood'), 0.25), C.mixc(tone('night'), s.primary, 0.2), 0.3 * S['night'])
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, fl + 310, wall)
        C.rect(ctx, -300, fl - ph * 0.08, W + 600, ph * 0.08, C.mixc(tone('wood'), s.ink, 0.35))          # skirting
    _floor(ctx, A, s, S)
    _window(ctx, A, s, t, S)
    _cases(ctx, A, s, t, S)
    _clock(ctx, A, s, t, S)
    with C.bleed():                                                     # the shade under the high ceiling
        ctx.set_source(C.lgrad(0, 0, 0, fl - ph * 0.7, [(0, C.alpha(C.mixc(s.ink, tone('wood'), 0.3), 0.3)), (1, C.alpha(s.ink, 0.0))]))
        ctx.rectangle(-300, -300, W + 600, fl - ph * 0.7 + 300); ctx.fill()
    _beam(ctx, A, s, t, S)
    _chairs(ctx, A, s, t, S)
    _readers(ctx, A, s, t, S)
    dim = 0.16 * S['night'] + 0.12 * S['close']
    if dim > 0:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('night'), s.primary, 0.25), dim))


def _floor(ctx, A, s, S):
    """a parquet floor of herringbone blocks going back to the wall"""
    W, H = C.W, C.H
    ph, fl = A['person_h'], A['floor']
    base = C.mixc(C.mixc(C.mixc(tone('wood'), s.ink, 0.2), s.muted, 0.15), tone('night'), 0.25 * S['night'])
    with C.bleed():
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, base)
        vx, vy = W / 2, fl - ph * 0.9                                   # the boards run back to the eye's height
        sp, line = ph * 0.11, C.alpha(s.ink, 0.08)
        rows, k = [fl], ph * 0.03
        while rows[-1] < H + 40:
            rows.append(rows[-1] + k)
            k *= 1.22
        at = lambda u, y: vx + u * sp * (y - vy) / (fl - vy)
        for i in range(-60, 61):
            C.line(ctx, [(at(i, fl), fl), (at(i, H + 40), H + 40)], line, 1.5)
            for r in range(len(rows) - 1):                              # the boards' ends, staggered
                if (i + r) % 2 == 0:
                    y = rows[r] + (rows[r + 1] - rows[r]) * (0.3 if i % 3 else 0.7)
                    C.line(ctx, [(at(i, y), y), (at(i + 1, y), y)], line, 1.5)
        ctx.set_source(C.lgrad(0, fl, 0, fl + ph * 0.3, [(0, C.alpha(s.ink, 0.18)), (1, C.alpha(s.ink, 0.0))]))
        ctx.rectangle(-300, fl, W + 600, ph * 0.3); ctx.fill()
    G = A['_']                                                          # the long rug under the table
    yf = G['yf']
    U = lambda X: (X - vx) * (fl - vy) / (yf - vy)
    y0, y1 = fl + ph * 0.1, yf + ph * 0.2
    u0, u1 = U(G['t0'] + ph * 0.05), U(G['t1'] - ph * 0.05)
    at2 = lambda u, y: vx + u * (y - vy) / (fl - vy)
    quad = lambda a, b, c, d: [(at2(a, c), c), (at2(b, c), c), (at2(b, d), d), (at2(a, d), d)]
    rug = C.mixc(C.mixc(C.mixc(s.primary, tone('wood'), 0.62), s.ink, 0.12), tone('night'), 0.2 * S['night'])
    ctx.new_path(); C.poly(ctx, quad(u0, u1, y0, y1)); C.fill(ctx, rug)
    k = (u1 - u0) * 0.012
    ctx.new_path(); C.poly(ctx, quad(u0 + k, u1 - k, y0 + ph * 0.012, y1 - ph * 0.03))
    C.fill(ctx, C.mixc(C.mixc(C.mixc(s.accent, tone('wood'), 0.6), s.ink, 0.1), tone('night'), 0.2 * S['night']))
    k2 = k * 2.2
    ctx.new_path(); C.poly(ctx, quad(u0 + k2, u1 - k2, y0 + ph * 0.022, y1 - ph * 0.055)); C.fill(ctx, rug)
    for j in range(1, 8):                                               # the woven bands across it
        y = C.mix(y0 + ph * 0.03, y1 - ph * 0.06, j / 8)
        C.line(ctx, [(at2(u0 + k2, y), y), (at2(u1 - k2, y), y)], C.alpha(s.ink, 0.07), max(1.5, ph * 0.004))


def _window(ctx, A, s, t, S):
    """the tall arched window: the sky from the low winter sun to night, bare branches outside, a deep sill"""
    ph = A['person_h']
    x, y, w, h = A['window']
    r = w / 2
    frame = C.mixc(tone('wood'), s.paper, 0.55)
    arch = lambda grow=0: (ctx.new_path(), ctx.move_to(x - grow, y + r + h * 0.0 + h - r),
                           ctx.line_to(x - grow, y + r), ctx.arc(x + r, y + r, r + grow, math.pi, 0),
                           ctx.line_to(x + w + grow, y + h), ctx.close_path())
    look.block(ctx, lambda: arch(ph * 0.05), frame, shadow=False)
    top = C.mixc(C.mixc(tone('sky'), s.primary, 0.25), C.mixc(tone('night'), s.primary, 0.2), S['night'])
    low = C.mixc(C.mixc(C.mixc(tone('sky'), s.paper, 0.3), C.mixc(s.accent, tone('alarm'), 0.3 * S['red']), 0.25 + 0.5 * S['red']),
                 C.mixc(tone('night'), s.primary, 0.35), S['night'])
    with C.clip(ctx, arch):
        ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, top), (1, low)])); ctx.paint()
        sx, sy = x + w * (0.25 + 0.5 * (1 - S['sun'])), y + h * (0.55 + 0.35 * S['red'])
        glow(ctx, sx, sy, w * 0.6, C.mixc(s.accent, s.paper, 0.4), 0.6 * S['sun'] * (1 - S['night']))
        C.circle(ctx, sx, sy, w * 0.07, C.alpha(C.mixc(s.paper, s.accent, 0.3 + 0.4 * S['red']), S['sun'] * (1 - S['night'])))
        if S['night'] > 0:                                              # the moon, and the stars
            C.circle(ctx, x + w * 0.7, y + h * 0.2, w * 0.05, C.alpha(s.paper, S['night']))
            rr = C.rnd(3)
            for i in range(12):
                C.circle(ctx, x + rr.random() * w, y + rr.random() * h * 0.6, max(1.2, ph * 0.004), C.alpha(s.paper, S['night'] * (0.5 + 0.5 * C.wob(t, 0.3, i))))
        twig = C.mixc(C.mixc(tone('wood'), s.ink, 0.55), tone('night'), 0.4 * S['night'])
        _twigs(ctx, x, y, w, h, t, twig)
        for k in range(4):                                              # the old glass's reflections
            gx = x + w * (0.15 + 0.22 * k)
            ctx.new_path(); C.poly(ctx, [(gx, y), (gx + w * 0.06, y), (gx - w * 0.06, y + h), (gx - w * 0.12, y + h)])
            C.fill(ctx, C.alpha(s.paper, 0.05))
    bar = max(2.0, ph * 0.016)
    for u in (1 / 3, 2 / 3):
        C.rect(ctx, x + w * u - bar / 2, y + r * (1 - math.sqrt(max(0.0, 1 - ((u - 0.5) * 2) ** 2))), bar, h, frame)
    for v in (0.42, 0.7):
        C.rect(ctx, x, y + h * v - bar / 2, w, bar, frame)
    C.rect(ctx, x - ph * 0.08, y + h, w + ph * 0.16, ph * 0.04, C.mixc(frame, s.ink, 0.1), ph * 0.01)


def _twigs(ctx, x, y, w, h, t, col):
    """the two bare trees outside the window (x, y, w, h), stirring in the wind"""
    sway = 0.035 * math.sin(t * 0.9) + 0.015 * math.sin(t * 2.3 + 1.0)
    _branch(ctx, x + w * 0.05, y + h, -math.pi / 2 + 0.35 + sway, h * 0.55, w * 0.05, col, 5, 11)
    _branch(ctx, x + w * 1.0, y + h * 0.85, -math.pi / 2 - 0.55 + sway * 1.3, h * 0.4, w * 0.04, col, 4, 7)


def _branch(ctx, x, y, a, ln, wd, col, depth, seed):
    """a bare branch from (x, y) at angle a, forking into smaller ones"""
    if depth == 0 or ln < 4:
        return
    x2, y2 = x + math.cos(a) * ln, y + math.sin(a) * ln
    C.line(ctx, [(x, y), (x2, y2)], col, max(1.2, wd))
    r = C.rnd(seed)
    _branch(ctx, x2, y2, a - 0.35 - 0.2 * r.random(), ln * 0.66, wd * 0.65, col, depth - 1, seed * 3 + 1)
    _branch(ctx, x2, y2, a + 0.3 + 0.2 * r.random(), ln * 0.6, wd * 0.65, col, depth - 1, seed * 3 + 2)


def _cases(ctx, A, s, t, S):
    """the bookcases either side of the window, gaps that fill as the piles go back, and the ladder on its rail"""
    W = C.W
    ph, fl = A['person_h'], A['floor']
    G = A['_']
    x, y, w, h = A['window']
    hc = fl - (-ph * 0.1)                                               # up past the top of the picture
    fill = 0.8 + 0.17 * (1 - S['piles'])
    wood = C.mixc(tone('wood'), s.ink, 0.15)
    left = (-ph * 0.1, x - ph * 0.16)
    right = (G['cx'] + ph * 0.16, W + ph * 0.1)
    for (a, b), seed in ((left, 3), (right, 5)):
        n = max(1, int(round((b - a) / (ph * 0.62))))
        cw = (b - a) / n
        for i in range(n):
            props.bookshelf(ctx, a + cw * (i + 0.5), fl, cw + 1, hc, rows=7, fill=fill, seed=seed * 7 + i, col=wood, shadow=False)
    for a, b in (left, right):                                          # the cases sit back in the room's shade
        C.rect(ctx, a, -300, b - a, fl + 300, C.alpha(C.mixc(wood, s.ink, 0.35), 0.16))
    if not G['land']:
        return
    C.rect(ctx, right[0], fl - ph * 1.32, right[1] - right[0], ph * 0.012, C.mixc(tone('metal'), s.accent, 0.3))    # the ladder's rail
    sx = A['shelf'][0]
    lx = C.mix(right[0] + ph * 0.25, min(right[1] - ph * 0.35, sx - ph * 0.45), S['ladder'])
    _ladder(ctx, lx, fl, ph, s)


def _ladder(ctx, x, fl, ph, s):
    """a library ladder hooked on its rail, its feet out from the bookcase on little wheels"""
    top = fl - ph * 1.32
    w = ph * 0.2
    col = C.mixc(tone('wood'), s.paper, 0.25)
    dark = C.mixc(col, s.ink, 0.2)
    for q in (-1, 1):
        C.line(ctx, [(x + q * w * 0.4, top), (x + q * w * 0.5 + ph * 0.12, fl + ph * 0.04)], dark, max(2.0, ph * 0.02))
        C.circle(ctx, x + q * w * 0.5 + ph * 0.12, fl + ph * 0.04, ph * 0.015, C.mixc(s.ink, s.muted, 0.3))
    for k in range(1, 9):
        u = k / 9
        yy = C.mix(top, fl + ph * 0.04, u)
        xo = ph * 0.12 * u
        C.line(ctx, [(x - w * 0.4 - w * 0.1 * u + xo, yy), (x + w * 0.4 + w * 0.1 * u + xo, yy)], col, max(2.0, ph * 0.014))
    C.circle(ctx, x - w * 0.4, top, ph * 0.014, C.mixc(tone('metal'), s.ink, 0.2))
    C.circle(ctx, x + w * 0.4, top, ph * 0.014, C.mixc(tone('metal'), s.ink, 0.2))


def _clock(ctx, A, s, t, S):
    """a long-case clock against the wall between the window and the bookcase, its pendulum swinging"""
    ph, fl = A['person_h'], A['floor']
    G = A['_']
    x = G['cx']
    w = ph * 0.2
    hc = ph * 1.34
    wood = C.mixc(tone('wood'), s.ink, 0.25)
    C.soft_shadow(ctx, x, fl, w * 0.6, ph * 0.02, 0.2)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, fl - hc + ph * 0.25, w, hc - ph * 0.25, w * 0.04), wood, shadow=False)
    look.block(ctx, lambda: (ctx.new_path(), ctx.move_to(x - w * 0.6, fl - hc + ph * 0.3), ctx.line_to(x - w * 0.6, fl - hc + ph * 0.06),
                             ctx.arc(x, fl - hc + ph * 0.06, w * 0.6, math.pi, 0), ctx.line_to(x + w * 0.6, fl - hc + ph * 0.3), ctx.close_path()),
               C.mixc(wood, s.paper, 0.1), shadow=False)
    cy = fl - hc + ph * 0.15
    props.wall_clock(ctx, x, cy, w * 0.42, hours=_hours(S), t=t, tick=True)
    win = (x - w * 0.28, fl - hc + ph * 0.5, w * 0.56, ph * 0.62)                       # the pendulum's window
    C.rect(ctx, *win, C.mixc(wood, s.ink, 0.45), w * 0.06)
    with C.clip(ctx, lambda: ctx.rectangle(*win)):
        a = 0.22 * math.sin(t * math.pi)                                                 # one swing a second
        px, py = x, win[1] + ph * 0.02
        bx, by = px + math.sin(a) * ph * 0.5, py + math.cos(a) * ph * 0.5
        C.line(ctx, [(px, py), (bx, by)], C.mixc(s.accent, tone('metal'), 0.4), max(1.5, ph * 0.008))
        C.circle(ctx, bx, by, w * 0.17, C.mixc(s.accent, tone('metal'), 0.3))
        C.circle(ctx, bx - w * 0.05, by - w * 0.05, w * 0.05, C.alpha(s.paper, 0.5))
    C.rect(ctx, x - w * 0.55, fl - ph * 0.06, w * 1.1, ph * 0.06, C.mixc(wood, s.ink, 0.2))


def _hours(S):
    """the hour on the clock: three in the afternoon to nine at night"""
    return 15.0 + 6.0 * C.clamp(S['red'] * 0.6 + S['night'] * 0.4)


def _beam(ctx, A, s, t, S):
    """the low sun through the window: a beam laid across the room onto the floor, sliding and reddening, with dust
    turning in it"""
    ph, fl = A['person_h'], A['floor']
    x, y, w, h = A['window']
    k = S['sun'] * (1 - S['night'])
    if k < 0.01:
        return
    col = C.mixc(C.mixc(s.paper, s.accent, 0.35 + 0.35 * S['red']), tone('alarm'), 0.15 * S['red'])
    sh = ph * (0.9 + 1.2 * S['red'])                                    # the lower the sun, the longer the beam
    y0 = y + h * 0.3
    pts = [(x, y0), (x + w, y0), (x + w + sh, C.H + 40), (x + sh * 0.6, C.H + 40)]
    with C.bleed():
        ctx.new_path(); C.poly(ctx, pts)
        ctx.set_source(C.lgrad(0, y0, 0, C.H, [(0, C.alpha(col, 0.0)), (0.35, C.alpha(col, 0.16 * k)), (1, C.alpha(col, 0.08 * k))]))
        ctx.fill()
        fy = fl + ph * 0.05
        u0 = (fy - y0) / (C.H + 40 - y0)
        patch = [(C.mix(x, x + sh * 0.6, u0), fy), (C.mix(x + w, x + w + sh, u0), fy), (x + w + sh * 1.3, fl + ph * 0.6), (x + sh * 0.9, fl + ph * 0.6)]
        ctx.new_path(); C.poly(ctx, patch); C.fill(ctx, C.alpha(col, 0.18 * k))
        (p0x, p0y), (p1x, _), _, (p3x, p3y) = patch                       # the window's bars and the trees, cast on the floor
        a, b, e = (p1x - p0x) / w, (p3x - p0x) / h, (p3y - p0y) / h
        shade = C.alpha(C.mixc(s.ink, tone('wood'), 0.3), 0.12 * k)
        with C.clip(ctx, lambda: C.poly(ctx, patch)):
            ctx.save()
            ctx.transform(cairo.Matrix(a, 0, -b, -e, p0x - a * x + b * (y + h), p0y + e * (y + h)))
            _twigs(ctx, x, y, w, h, t, shade)
            bar = max(2.0, ph * 0.03)
            for u in (1 / 3, 2 / 3):
                C.rect(ctx, x + w * u - bar / 2, y, bar, h, shade)
            for v in (0.42, 0.7):
                C.rect(ctx, x, y + h * v - bar / 2, w, bar, shade)
            ctx.restore()
        with C.clip(ctx, lambda: C.poly(ctx, pts)):
            amb.specks(ctx, t, n=22, seed=12, col=C.alpha(s.paper, 0.7 * k), box=(x, y0, w + sh, C.H - y0))


def _chairs(ctx, A, s, t, S):
    """a chair behind each place at the table, its back showing over the shoulders; at closing the empty ones are
    pushed in under the table"""
    ph = A['person_h']
    G = A['_']
    yf = G['yf']
    wood = C.mixc(tone('wood'), s.ink, 0.2)
    for name, x in G['seats'].items():
        cast = name in ('seat_l', 'seat_r')
        inn = 0.0 if cast else S['close']
        top = yf - ph * SEAT_H
        back = top - ph * (0.42 - 0.12 * inn)
        bw = ph * 0.22
        look.block(ctx, lambda x=x, back=back: C.rrect(ctx, x - bw / 2, back, bw, ph * 0.14, ph * 0.02), wood, shadow=False)
        for q in (-1, 1):
            C.rect(ctx, x + q * bw * 0.42 - ph * 0.012, back, ph * 0.024, top - back + ph * 0.02, C.mixc(wood, s.ink, 0.15))
        for k in range(3):
            C.rect(ctx, x - bw * 0.25 + k * bw * 0.25 - ph * 0.006, back + ph * 0.14, ph * 0.012, top - back - ph * 0.14, C.mixc(wood, s.ink, 0.1))


def _readers(ctx, A, s, t, S):
    """the other readers at the ends of the table, heads bowed over their books (no faces), leaving one by one"""
    ph = A['person_h']
    G = A['_']
    tones_ = (C.mixc(s.muted, s.secondary, 0.4), C.mixc(s.muted, s.accent, 0.35))
    for i, name in enumerate(('x1', 'x2')):
        if name not in G['seats']:
            continue
        a = S['here'][i]
        if a <= 0.01:
            continue
        x = G['seats'][name]
        top = G['yf'] - ph * SEAT_H
        C.group(ctx, lambda x=x, top=top, i=i: _reader(ctx, x, top, G['yf'], G['top_b'], ph, tones_[i], t, i), a)


def _reader(ctx, x, top, yf, tb, h, col, t, seed):
    """an extra seated behind the table, bowed over a book: legs under the table, shoulders, forearms on the table's
    edge, the top of the head (no face)"""
    s = look.S()
    skin = C.mixc(tone('skin'), s.ink, 0.15 * seed)
    hair = C.mixc(s.ink, (s.accent, s.muted)[seed % 2], 0.3)
    dark = C.mixc(col, s.ink, 0.4)
    nod = h * 0.004 * math.sin(t * 0.6 + seed)
    for q in (-1, 1):                                                   # the legs, under the table
        C.rect(ctx, x + q * h * 0.055 - h * 0.035, top, h * 0.07, yf - top - h * 0.02, dark, h * 0.025)
        C.rect(ctx, x + q * h * 0.055 - h * 0.045, yf - h * 0.03, h * 0.09, h * 0.03, C.mixc(s.ink, s.muted, 0.2), h * 0.012)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.14, top - h * 0.04, h * 0.28, h * 0.09, h * 0.04), dark, shadow=False, outline=False)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.13, top - h * 0.36 + nod, h * 0.26, h * 0.4, h * 0.08), col, shadow=False, outline=False)
    for q in (-1, 1):
        C.line(ctx, [(x + q * h * 0.12, top - h * 0.3), (x + q * h * 0.15, tb - h * 0.04), (x + q * h * 0.05, tb + h * 0.0)], C.mixc(col, s.ink, 0.1), h * 0.05)
    C.circle(ctx, x, top - h * 0.38 + nod, h * 0.085, skin)
    ctx.new_path(); ctx.arc(x, top - h * 0.4 + nod, h * 0.09, math.pi * 0.85, math.pi * 2.15); ctx.close_path(); C.fill(ctx, hair)
    C.circle(ctx, x, top - h * 0.42 + nod, h * 0.086, hair)


def front(ctx, t, dial=0.0, **o):
    """the reading table over everyone's laps: its top with the open books, the lamps, the piles of books at its
    ends; its front edge and legs"""
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _day(d, o)
    ph = A['person_h']
    yf, tb = G['yf'], G['top_b']
    t0, t1 = G['t0'], G['t1']
    tf = tb + ph * 0.07                                                   # the top's front edge, nearer the camera
    wood = C.mixc(tone('wood'), s.paper, 0.05)
    leg = yf + ph * 0.1
    for xx in (t0 + ph * 0.06, t1 - ph * 0.06):
        C.rect(ctx, xx - ph * 0.025, tf, ph * 0.05, leg - tf, C.mixc(wood, s.ink, 0.25))
    C.soft_shadow(ctx, (t0 + t1) / 2, leg, (t1 - t0) * 0.55, ph * 0.03, 0.2)
    ctx.new_path(); C.poly(ctx, [(t0 + ph * 0.03, tb), (t1 - ph * 0.03, tb), (t1, tf), (t0, tf)])
    C.fill(ctx, C.mixc(wood, C.mixc(tone('plant'), s.ink, 0.3), 0.55))                   # the green leather top
    C.rect(ctx, t0 - ph * 0.005, tf, t1 - t0 + ph * 0.01, ph * 0.05, C.mixc(wood, s.ink, 0.2), ph * 0.008)
    C.rect(ctx, t0, tf + ph * 0.05, t1 - t0, ph * 0.012, C.alpha(s.ink, 0.15))
    seats = G['seats']
    lamps = [((seats['seat_l'] + seats.get('x1', t0 + ph * 0.1)) / 2, 1), ((seats['seat_l'] + seats['seat_r']) / 2, -1),
             ((seats['seat_r'] + seats.get('x2', t1 - ph * 0.1)) / 2, -1)]
    order = (1, 0, 2)
    for k, (lx, f) in enumerate(lamps):                                   # the lamps, coming on one by one
        lit = S['lamps'][order[k]]
        if not G['land'] and k != 1:
            continue
        props.desk_lamp(ctx, lx, tb + ph * 0.035, ph * 0.3, lit=lit, col=C.mixc(tone('plant'), s.ink, 0.25), facing=f, t=t, shadow=False)
    for name in ('book_l', 'book_r'):                                    # the cast's open books, flat on the top
        bx, by = A[name]
        with C.at(ctx, bx, by, sy=0.32):
            props.book(ctx, 0, 0, ph * 0.26, turn=0.0, col='primary' if name == 'book_l' else 'secondary', seed=3)
    for name in ('x1', 'x2'):                                            # the readers' books
        if name in seats:
            with C.at(ctx, seats[name], tb + ph * 0.045, sy=0.32):
                props.book(ctx, 0, 0, ph * 0.22, turn=(t * 0.08) % 1.0 if S['here'][0 if name == 'x1' else 1] > 0.5 else 0.0,
                           col='accent', seed=5)
    piles = pieces(5, S['piles'])                                        # the piles at the ends, going back to the shelves
    pal = (s.primary, s.accent, s.secondary, s.soft, s.muted)
    for side, x0 in ((-1, t0 + ph * 0.12), (1, t1 - ph * 0.12)):
        for j, q in piles:
            y = tb + ph * 0.05 - ph * 0.03 * (j + 1) - ph * 0.05 * (1 - q)
            dx = ph * 0.012 * math.sin(j * 1.9 + side)
            C.group(ctx, lambda y=y, dx=dx, x0=x0, j=j: look.block(ctx, lambda: C.rrect(ctx, x0 - ph * 0.08 + dx, y, ph * 0.16, ph * 0.03, ph * 0.005), C.mixc(pal[(j + side) % 5], s.ink, 0.1), shadow=False), q)
