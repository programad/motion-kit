"""Supermarket: down a long aisle of shelves in one-point perspective, under rows of lights, with a checkout in front:
a belt that carries the shopping to the till, a seated cashier behind it, a card reader, a bagging shelf, tall
windows onto the car park on the side wall, and fridges glowing along the back wall.

The film stands a shopper on `customer` (feet: at the end of the belt, facing it), seats the cashier on `cashier`
(`sit('cashier', build)` gives the point and height for figure.person(..., 'sit-chair', yaw=90): the counter is drawn
over the legs by front()), and walks people down the aisle with `aisle(u, build)` (u 0 at the mouth of the aisle .. 1
at its far end: the point and the height there, smaller as it goes). dial 0: opening time, the shelves full and the
aisle gleaming, the belt running empty, the morning in the windows, one early shopper far down the aisle. Then the day:
shoppers in the aisle, goods riding the belt to the till, the bag on the bagging shelf filling, the shelves thinning
out; dial 1: closing time, the windows dark with the car park lamps on, the shelves nearly bare, the belt stopped,
the far lights going off row by row, a wet-floor sign in the aisle. Options: crowd=False (no extras), goods=False (the
belt and the bag stay empty for the film's own). Anchors: customer, cashier (seat top), shopper (the mouth of the aisle),
belt (the middle of the belt, on it), till, window (box of the nearest window), floor, person_h.
"""
import math
from motionkit import core as C, look, amb, props
from motionkit.scenes import tone, fit, landscape, glow, come, arrive

STANDINS = {'customer': ('stand', 1 / 1.05), 'cashier': ('seated', 1 / 1.6), 'shopper': ('stand', 1 / 2.6)}  # cashier: 1/1.55 in a tall frame
SHEET = {'medium': {}}
REF = 'pop-sam'
AISLE = (-0.75, 0.75)                                   # the aisle's two shelf faces, across (X), in person heights
Z0, Z1, ZB = 1.8, 11.0, 12.5                            # the shelves' near and far ends, the back wall
HS, HC = 1.2, 2.1                                       # the shelves' height, the ceiling's
SEAT = 0.34                                             # the cashier's stool, above the floor


class _P:
    """the camera: one-point perspective from eye height e in the aisle; (X across, Y up, Z away) -> screen"""

    def __init__(self, vx, vy, k, e):
        self.vx, self.vy, self.k, self.e = vx, vy, k, e

    def __call__(self, X, Y, Z):
        return self.vx + self.k * X / Z, self.vy + self.k * (self.e - Y) / Z

    def quad(self, ctx, pts):
        """a path through the projected corners"""
        ctx.new_path()
        C.poly(ctx, [self(*p) for p in pts])


def _rig():
    """where the checkout's parts stand for this screen size: ck (x0, x1, front Z, back Z, height), cashier (X, Z),
    the belt's end, the scanner, the till's screen (X from, to), the card reader, the bag, the pallet, the baskets"""
    if landscape():
        return dict(ck=(1.0, 2.9, 1.0, 1.38, 0.52), cashier=(2.35, 1.6), belt=1.62, scan=1.75, screen=(2.12, 2.42),
                    reader=1.28, bag=2.65, pallet=(-2.0, 2.15), baskets=(0.45, 1.25))
    return dict(ck=(0.3, 2.2, 1.0, 1.35, 0.52), cashier=(1.08, 1.55), belt=0.82, scan=0.95, screen=(1.45, 1.75),
                reader=0.5, bag=None, pallet=(-1.05, 2.0), baskets=(-0.3, 1.3))


def _cam():
    """the camera for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ph, e = H * 0.48, 1.2
        return _P(W * 0.31, H * 0.93 - ph * e, ph, e)
    ph, e = H * 0.36, 1.6
    return _P(W * 0.38, H * 0.93 - ph * e, ph, e)


def layout():
    """anchors for this screen size"""
    P = _cam()
    ph = P.k
    R = _rig()
    x0, x1, zf, zb, ch = R['ck']
    A = {'floor': P(0, 0, 1.0)[1], 'person_h': ph}
    A['customer'] = P(x0 - 0.28, 0, 1.05)
    A['cashier'] = P(R['cashier'][0], SEAT, R['cashier'][1])
    A['shopper'] = P(0.0, 0, 2.6)
    A['belt'] = P((x0 + R['belt']) / 2, ch, (zf + zb) / 2)
    A['till'] = P(R['scan'], ch, (zf + zb) / 2)
    z0 = 1.7 + (0 if landscape() else 2) * 1.15             # the nearest window pane wholly on the screen
    wx, wy = P(3.4, 1.65, z0)
    wx1, wy1 = P(3.4, 0.25, z0)
    wx2, _ = P(3.4, 0.25, z0 + 0.95)
    A['window'] = (wx2, wy, max(1.0, wx1 - wx2), wy1 - wy)
    A['_'] = {'land': landscape()}
    return A


def sit(name='cashier', build='pop-sam', pose='sit-chair'):
    """(x, y, h) for the cashier on the stool behind the till: figure.person(ctx, x, y, h, build, pose, yaw=90) faces
    the camera with the hips on the seat; the counter hides the legs"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] / _rig()['cashier'][1] * F.height_of(build) / F.height_of(REF)
    return x, top - F.seat_y(build, 0.0, h, pose), h


def aisle(u, build='pop-sam', side=0.0):
    """(x, y, h) for a person standing in the aisle: u 0 at its mouth .. 1 at its far end, side -1..1 from the left
    shelves to the right ones; draw them before front() and after back()"""
    from motionkit import figure as F
    P = _cam()
    Z = C.mix(Z0 + 0.3, Z1 - 0.5, C.clamp(u))
    x, y = P(side * (AISLE[1] - 0.25), 0, Z)
    return x, y, P.k / Z * F.height_of(build) / F.height_of(REF)


def framings():
    """camera keys: wide (the aisle and the checkout), medium (the checkout and the customer), close (the cashier at
    the till), aisle (down the aisle)"""
    A = layout()
    P = _cam()
    land = landscape()
    ph = P.k
    cx, cy = A['cashier']
    bx, by = A['belt']
    ax, ay = P(0, 0.9, 4.0)
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.45 if land else 1.35, (A['customer'][0] + cx) / 2 + ph * 0.1, by - ph * 0.05),
            'close': fit(2.4 if land else 1.9, cx - ph * 0.08 if land else cx, cy - ph * 0.3),
            'aisle': fit(2.0 if land else 1.6, ax, ay)}


def _day(d, o):
    """the shop's day as numbers: dusk (0 morning .. 1 dark), stock (on the shelves), busy (shoppers), off (lights
    gone out, from the far end), belt (running), bag, sign"""
    return dict(crowd=o.get('crowd', True), dusk=C.smooth(C.clamp((d - 0.62) / 0.3)),
                stock=1.0 - 0.82 * C.smooth(C.clamp((d - 0.08) / 0.8)),
                busy=C.clamp(math.sin(math.pi * C.clamp((d - 0.12) / 0.72)) * 1.4) if o.get('crowd', True) else 0.0,
                off=C.clamp((d - 0.9) / 0.1),
                belt=1.0 - come(d, 0.95),
                goods=C.clamp(math.sin(math.pi * C.clamp((d - 0.1) / 0.8)) ** 2 * 1.8) if o.get('goods', True) else 0.0,
                bag=C.clamp((d - 0.2) / 0.5) if o.get('goods', True) else 0.0, taken=come(d, 0.88),
                boxes=[(0, 1.0), (1, 1.0)] + [(i + 2, 1 - come(d, 0.2 + 0.09 * (6 - i))) for i in range(7)], sign=come(d, 0.92), early=1.0 - come(d, 0.12, 0.1))


def back(ctx, t, dial=0.0, **o):
    """the ceiling and its lights, the back wall and its fridges, the window wall, the floor, the shelves down the
    aisle and their ends, the extras in the aisle, the cashier's stool"""
    W, H = C.W, C.H
    s = look.S()
    P = _cam()
    d = C.clamp(dial)
    S = _day(d, o)
    lit = 1.0 - 0.35 * S['off']
    ceil = C.mixc(C.mixc(s.paper, s.muted, 0.34), s.ink, 0.25 * S['off'])
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, P.vy + 300, ceil)
        C.rect(ctx, -300, P.vy, W + 600, H - P.vy + 300, C.mixc(C.mixc(s.paper, s.muted, 0.3), s.ink, 0.15 * S['off']))
    _floor(ctx, P, s, S)
    _back_wall(ctx, P, s, t, S)
    _window_wall(ctx, P, s, t, S)
    _lights(ctx, P, s, t, S)
    _shelves(ctx, P, s, t, S)
    _boards(ctx, P, s, t, S)
    _extras(ctx, P, s, t, S, d)
    arrive(ctx, S['sign'], *P(0.35, 0, 3.2), lambda: _wet_sign(ctx, P, s, 0.35, 3.2))
    _pallet(ctx, P, s, S)
    _stool(ctx, P, s)
    _baskets(ctx, P, s, S)
    if S['off'] > 0:                                        # closing: the far end of the shop goes dark
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(s.ink, 0.1 * S['off']))


def _floor(ctx, P, s, S):
    """the polished floor: tile joints running away and across, and the lights' reflections in it"""
    W, H = C.W, C.H
    for X in [i * 0.6 - 6.0 for i in range(22)]:
        a, b = P(X, 0, 0.6), P(X, 0, ZB)
        C.line(ctx, [a, b], C.alpha(s.ink, 0.05), 1.5)
    Z = 0.7
    while Z < ZB:
        y = P(0, 0, Z)[1]
        C.rect(ctx, -300, y, W + 600, 1.5, C.alpha(s.ink, 0.05))
        Z += 0.6
    for X in (0.0, -2.4, 2.4):                               # the lights' streaks in the shine
        for i in range(9):
            Z = Z0 + 0.2 + i * 1.0
            on = 1.0 - S['off'] * (1.0 if Z > Z1 - (Z1 - Z0) * S['off'] else 0.0)
            P.quad(ctx, [(X - 0.1, -HC, Z), (X + 0.1, -HC, Z), (X + 0.1, -HC, Z + 0.55), (X - 0.1, -HC, Z + 0.55)])
            C.fill(ctx, C.alpha(s.paper, 0.1 * on))


def _back_wall(ctx, P, s, t, S):
    """the back wall far down the aisle: a coloured band, and fridges glowing along it"""
    a, b = P(-9, HC, ZB), P(9, 0, ZB)
    wall = C.mixc(C.mixc(tone('wall'), s.paper, 0.2), s.ink, 0.1 + 0.2 * S['off'])
    C.rect(ctx, a[0], a[1], b[0] - a[0], b[1] - a[1], wall)
    y0, y1 = P(0, HC - 0.25, ZB)[1], P(0, HC - 0.5, ZB)[1]
    C.rect(ctx, a[0], y0, b[0] - a[0], y1 - y0, C.mixc(s.primary, s.paper, 0.15))
    for i in range(-8, 8):                                   # the fridges, their doors glowing
        p0, p1 = P(i * 0.7 + 0.04, 1.3, ZB), P(i * 0.7 + 0.66, 0.05, ZB)
        look.block(ctx, lambda: ctx.rectangle(p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1]), C.mixc(s.paper, s.muted, 0.2), shadow=False)
        C.rect(ctx, p0[0] + 2, p0[1] + 2, p1[0] - p0[0] - 4, (p1[1] - p0[1]) * 0.8, C.mixc(tone('glow'), s.paper, 0.55 - 0.2 * S['off']))
        for j in range(4):
            yy = C.mix(p0[1], p1[1], 0.15 + j * 0.18)
            C.rect(ctx, p0[0] + 3, yy, p1[0] - p0[0] - 6, max(1.0, (p1[1] - p0[1]) * 0.05),
                   C.mixc((s.primary, s.accent, s.secondary, s.soft)[(i + j) % 4], s.paper, 0.35))


def _window_wall(ctx, P, s, t, S):
    """the side wall on the right, past the checkout: tall windows onto the car park, the sky of the hour"""
    X = 3.4
    wall = C.mixc(C.mixc(tone('wall'), s.paper, 0.3), s.ink, 0.08 + 0.15 * S['off'])
    P.quad(ctx, [(X, 0, 0.9), (X, HC, 0.9), (X, HC, ZB), (X, 0, ZB)]); C.fill(ctx, wall)
    sky_t = C.mixc(C.mixc(tone('sky'), s.paper, 0.15), C.mixc(tone('night'), s.primary, 0.2), S['dusk'])
    sky_b = C.mixc(C.mixc(tone('sky'), s.paper, 0.45), C.mixc(C.mixc(tone('night'), s.accent, 0.25), s.primary, 0.1), S['dusk'])
    for i in range(7):
        z0, z1 = 1.7 + i * 1.15, 1.7 + i * 1.15 + 0.95
        if z0 > ZB - 1:
            break
        pane = [(X, 0.25, z0), (X, 1.65, z0), (X, 1.65, z1), (X, 0.25, z1)]
        with C.clip(ctx, lambda: P.quad(ctx, pane)):
            top, bot = P(X, 1.65, z0), P(X, 0.25, z0)
            ctx.set_source(C.lgrad(0, top[1], 0, bot[1], [(0, sky_t), (1, sky_b)])); ctx.paint()
            for j in range(3):                               # clouds by day, drifting
                cz = z0 + ((t * 0.04 + j * 0.37 + i * 0.21) % 1.3) - 0.15
                cx, cy = P(X, 1.35 - 0.2 * j, cz)
                r = P.k / cz * 0.09
                C.circle(ctx, cx, cy, r, C.alpha(s.paper, 0.8 * (1 - S['dusk'])))
                C.circle(ctx, cx + r * 0.9, cy + r * 0.2, r * 0.7, C.alpha(s.paper, 0.8 * (1 - S['dusk'])))
            P.quad(ctx, [(X, 0.25, z0 - 0.2), (X, 0.34, z0 - 0.2), (X, 0.34, z1 + 0.2), (X, 0.25, z1 + 0.2)])     # the far kerb's hedge
            C.fill(ctx, C.mixc(C.mixc(tone('plant'), s.ink, 0.4), tone('night'), 0.6 * S['dusk']))
            if i % 2:                                        # a lamp post out in the car park
                lx, ly = P(X + 3, 1.6, (z0 + z1) / 2 + 1)
                lb = P(X + 3, 0.0, (z0 + z1) / 2 + 1)
                C.line(ctx, [lb, (lx, ly)], C.mixc(tone('metal'), s.ink, 0.3 + 0.3 * S['dusk']), max(1.5, P.k / z0 * 0.008))
                C.circle(ctx, lx, ly, P.k / z0 * 0.015, C.mixc(C.mixc(s.paper, s.muted, 0.3), s.accent, 0.6 * S['dusk']))
                glow(ctx, lx, ly, P.k / z0 * 0.2, C.mixc(s.accent, s.paper, 0.4), 0.7 * S['dusk'])
            ctx.new_path(); C.poly(ctx, [P(X, 1.65, z0 + 0.3), P(X, 1.65, z0 + 0.45), P(X, 0.25, z0 + 0.15), P(X, 0.25, z0)])
            C.fill(ctx, C.alpha(s.paper, 0.12))
        P.quad(ctx, pane)
        ctx.set_line_width(max(2.0, P.k / z0 * 0.025)); C.src(ctx, C.mixc(s.paper, s.muted, 0.2)); ctx.stroke()


def _lights(ctx, P, s, t, S):
    """rows of strip lights over the aisles; at closing they go out from the far end, row by row"""
    for X in (0.0, -2.4, 2.4):
        for i in range(9):
            Z = Z0 - 0.2 + i * 1.0
            on = C.smooth(C.clamp((Z1 - (Z1 - Z0 + 3) * S['off'] - Z) / 1.6 + 1))        # (a tube fades, it does not cut)
            if X == 0.0 and i == 1:                             # one tube left on over the aisle, failing
                on = max(on, C.smooth(C.clamp((math.sin(t * 5.1) + math.sin(t * 3.3 + 1.0)) * 1.2)) * C.clamp(S['off'] * 2 - 1))
            P.quad(ctx, [(X - 0.12, HC, Z), (X + 0.12, HC, Z), (X + 0.12, HC, Z + 0.6), (X - 0.12, HC, Z + 0.6)])
            C.fill(ctx, C.mixc(C.mixc(s.paper, s.muted, 0.6), C.mixc(s.paper, tone('glow'), 0.1), on))
            if on > 0.01:
                x, y = P(X, HC - 0.05, Z + 0.3)
                glow(ctx, x, y, P.k / Z * 0.5, s.paper, 0.18 * on)


def _boards(ctx, P, s, t, S):
    """a board hanging over the mouth of each aisle, a blank band and a simple mark on it (no words), swaying a hair"""
    for X, mark in ((0.0, 0), (-2.4, 1)):
        Z = Z0 + 0.25
        sw = 0.01 * math.sin(t * 0.8 + X)
        top = P(X, HC, Z)
        a, b = P(X - 0.42 + sw, 1.88, Z), P(X + 0.42 + sw, 1.6, Z)
        for q in (-0.3, 0.3):                                  # its two wires
            C.line(ctx, [P(X + q, HC, Z), P(X + q + sw, 1.88, Z)], C.mixc(s.ink, s.muted, 0.3), 1.5)
        look.block(ctx, lambda: C.rrect(ctx, a[0], a[1], b[0] - a[0], b[1] - a[1], (b[1] - a[1]) * 0.12), C.mixc(s.primary, s.ink, 0.05), shadow=False)
        h = b[1] - a[1]
        C.rect(ctx, a[0] + h * 0.9, a[1] + h * 0.42, (b[0] - a[0]) - h * 1.2, h * 0.16, C.alpha(s.paper, 0.5), h * 0.08)
        cx, cy = a[0] + h * 0.48, a[1] + h / 2
        if mark == 0:                                          # a round fruit
            C.circle(ctx, cx, cy, h * 0.26, C.mixc(s.accent, s.paper, 0.15))
            C.line(ctx, [(cx, cy - h * 0.24), (cx + h * 0.08, cy - h * 0.38)], C.mixc(tone('plant'), s.paper, 0.1), h * 0.06)
        else:                                                  # a bottle
            C.rect(ctx, cx - h * 0.12, cy - h * 0.12, h * 0.24, h * 0.42, C.mixc(s.secondary, s.paper, 0.2), h * 0.06)
            C.rect(ctx, cx - h * 0.05, cy - h * 0.34, h * 0.1, h * 0.24, C.mixc(s.secondary, s.paper, 0.2), h * 0.03)


def _goods_on(ctx, P, s, X, face, z0, z1, yb, gap, stock, seed):
    """one board of goods along a shelf face at X (face +1: they face right, -1: left), from z0 to z1, standing on yb;
    each has a seeded place in the queue to sell out (stock 1: all there)"""
    r = C.rnd(seed)
    z = z0 + 0.03
    pal = (s.primary, s.accent, s.secondary, s.soft, C.mixc(s.paper, s.muted, 0.2), C.mixc(tone('alarm'), s.accent, 0.3))
    kind = r.randrange(6)
    while z < z1 - 0.05:
        dz = 0.08 + 0.06 * r.random()
        gh = gap * (0.55 + 0.35 * r.random())
        if r.random() < 0.35:
            kind = r.randrange(6)
        here = C.smooth(C.clamp((stock - r.random()) / 0.05))
        if here > 0:
            gh *= here                                        # sinking as it sells, never see-through
            col = C.mixc(pal[kind], s.ink, 0.06 * ((int(z * 37)) % 3))
            dep = 0.2
            near = [(X, yb, z), (X, yb + gh, z), (X - face * dep, yb + gh, z), (X - face * dep, yb, z)]
            P.quad(ctx, near); C.fill(ctx, C.mixc(col, s.ink, 0.25))
            P.quad(ctx, [(X, yb, z), (X, yb + gh, z), (X, yb + gh, z + dz * 0.9), (X, yb, z + dz * 0.9)])
            C.fill(ctx, col)
            if kind in (0, 2):                                # a band where a label would be, blank
                P.quad(ctx, [(X, yb + gh * 0.45, z), (X, yb + gh * 0.7, z), (X, yb + gh * 0.7, z + dz * 0.9), (X, yb + gh * 0.45, z + dz * 0.9)])
                C.fill(ctx, C.alpha(s.paper, 0.45))
        z += dz


def _face(ctx, P, s, X, face, z0, z1, stock, seed):
    """a shelf run's face at X: the back panel, five boards of goods, the board edges with blank price tags"""
    back = C.mixc(C.mixc(s.primary, s.paper, 0.55), s.ink, 0.2)
    P.quad(ctx, [(X - face * 0.22, 0, z0), (X - face * 0.22, HS, z0), (X - face * 0.22, HS, z1), (X - face * 0.22, 0, z1)])
    C.fill(ctx, back)
    boards = [0.1, 0.36, 0.62, 0.88, 1.12]
    for i, yb in enumerate(boards[:-1]):
        _goods_on(ctx, P, s, X - face * 0.02, face, z0, z1, yb + 0.02, boards[i + 1] - yb - 0.04, stock, seed * 11 + i)
    edge = C.mixc(s.paper, s.muted, 0.15)
    for i, yb in enumerate(boards):
        P.quad(ctx, [(X, yb - 0.02, z0), (X, yb + 0.02, z0), (X, yb + 0.02, z1), (X, yb - 0.02, z1)])
        C.fill(ctx, edge)
        if i < 4:
            for j in range(int((z1 - z0) / 0.7)):
                zt = z0 + 0.2 + j * 0.7
                P.quad(ctx, [(X, yb - 0.018, zt), (X, yb + 0.018, zt), (X, yb + 0.018, zt + 0.1), (X, yb - 0.018, zt + 0.1)])
                C.fill(ctx, C.mixc(s.paper, tone('glow'), 0.2))
    P.quad(ctx, [(X, 0, z0), (X, 0.1, z0), (X, 0.1, z1), (X, 0, z1)])        # the kick plate
    C.fill(ctx, C.mixc(s.ink, s.muted, 0.35))
    P.quad(ctx, [(X, HS, z0), (X, HS + 0.06, z0), (X, HS + 0.06, z1), (X, HS, z1)])
    C.fill(ctx, C.mixc(s.primary, s.ink, 0.15))


def _end(ctx, P, s, xa, xb, z, stock, seed):
    """a shelf run's end facing the camera: an end display of goods"""
    a, b = P(xa, HS + 0.06, z), P(xb, 0, z)
    w, h = b[0] - a[0], b[1] - a[1]
    if w < 2:
        return
    props.shelf_unit(ctx, (a[0] + b[0]) / 2, b[1], w, h, rows=4, stock=stock, seed=seed, col=C.mixc(s.primary, s.paper, 0.75), tags=True, shadow=False)
    C.rect(ctx, a[0], a[1], w, h * 0.05, C.mixc(s.primary, s.ink, 0.15))


def _shelves(ctx, P, s, t, S):
    """the shelf runs either side of the aisle and beyond, far to near, with their ends"""
    st = S['stock']
    l, r = AISLE
    runs = [(l - 2.4 - 0.5, l - 2.4, 1), (l - 0.5, l, 1), (r, r + 0.5, -1)]   # (x from, x to, which face shows)
    for xa, xb, f in runs:
        X = xb if f > 0 else xa
        _face(ctx, P, s, X, f, Z0, Z1, st, int(xa * 10) + 50)
    for xa, xb, f in runs:
        _end(ctx, P, s, xa, xb, Z0, st, int(xb * 10) + 70)


def _extras(ctx, P, s, t, S, d):
    """shoppers in the aisle seen from behind, walking slowly away with a basket, no faces: one early, more at
    midday, none at closing"""
    who = [(0.15, 6.5, 'early'), (-0.35, 3.6, 'busy'), (0.4, 5.2, 'busy'), (-0.2, 8.0, 'busy')]
    tones_ = (C.mixc(s.muted, s.primary, 0.35), C.mixc(s.muted, s.accent, 0.35), C.mixc(s.muted, s.secondary, 0.35), s.muted)
    spots = []
    for i, (side, u, when) in enumerate(who):
        a = S['early'] if when == 'early' else C.smooth(C.clamp(S['busy'] * 2 - i * 0.3))
        if a <= 0.01:
            continue
        way = (u - Z0 - 0.6 + t * 0.06 * (1 + 0.2 * i)) % (Z1 - Z0 - 1.2)                  # strolling away down the aisle
        a *= C.smooth(C.clamp(way / 0.2)) * C.smooth(C.clamp((Z1 - Z0 - 1.2 - way) / 0.2))
        spots.append((Z0 + 0.6 + way, side, i, a))
    if S['early'] > 0.01 and _crowd(S):                        # opening: someone in the shop's colours filling a shelf
        spots.append((4.2, 0.62, 'stock', S['early']))
    if S['sign'] > 0 and _crowd(S):                          # closing: mopping the floor by the sign
        spots.append((3.7, -0.05, 'mop', S['sign']))
    for Z, side, i, a in sorted(spots, key=lambda q: -q[0]):
        if isinstance(i, str):
            x, y = P(side * 0.45 if i == 'mop' else side, 0, Z)
            C.group(ctx, lambda x=x, y=y, Z=Z, i=i: _staff(ctx, x, y, P.k / Z * 0.95, t, i), a)
            continue
        x, y = P(side * 0.45, 0, Z)
        h = P.k / Z * (0.92 + 0.06 * (i % 3))
        C.group(ctx, lambda x=x, y=y, h=h, i=i, Z=Z: _shopper(ctx, x, y, h, tones_[i % 4], t, i), a)


def _crowd(S):
    """are there extras at all (the crowd option)"""
    return S.get('crowd', True)


def _staff(ctx, x, y, h, t, what):
    """someone who works here, from behind in the shop's colour: 'stock' lifts boxes onto the shelf on the right,
    'mop' swings a mop over the floor"""
    s = look.S()
    shirt = C.mixc(s.primary, s.ink, 0.1)
    dark = C.mixc(s.ink, s.muted, 0.25)
    skin = C.mixc(tone('skin'), s.ink, 0.1)
    hair = C.mixc(s.ink, s.accent, 0.25)
    C.soft_shadow(ctx, x, y, h * 0.16, h * 0.02, 0.18)
    for q in (-1, 1):
        C.rect(ctx, x + q * h * 0.05 - h * 0.035, y - h * 0.47, h * 0.07, h * 0.45, dark, h * 0.025)
        C.rect(ctx, x + q * h * 0.05 - h * 0.045, y - h * 0.03, h * 0.09, h * 0.03, C.mixc(s.ink, s.muted, 0.1), h * 0.012)
    if what == 'mop':
        u = math.sin(t * 1.8)
        mx = x + u * h * 0.22
        C.line(ctx, [(x + h * 0.02, y - h * 0.62), (mx, y - h * 0.02)], C.mixc(tone('wood'), s.paper, 0.2), h * 0.025)
        look.block(ctx, lambda: C.rrect(ctx, mx - h * 0.09, y - h * 0.04, h * 0.18, h * 0.04, h * 0.015), C.mixc(s.paper, s.muted, 0.3), shadow=False)
        C.circle(ctx, mx + h * 0.12 * u, y - h * 0.01, h * 0.05, C.alpha(s.paper, 0.25))           # the wet shine behind it
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.13, y - h * 0.82, h * 0.26, h * 0.4, h * 0.08), shirt, shadow=False, outline=False)
    C.rect(ctx, x - h * 0.13, y - h * 0.5, h * 0.26, h * 0.05, C.mixc(shirt, s.ink, 0.3))
    if what == 'stock':
        lift = 0.5 + 0.5 * math.sin(t * 1.6)
        bx, by = x + h * 0.24, y - h * (0.62 + 0.22 * lift)
        C.line(ctx, [(x + h * 0.11, y - h * 0.76), (x + h * 0.2, y - h * 0.66 - h * 0.12 * lift), (bx, by + h * 0.04)], shirt, h * 0.05)
        C.line(ctx, [(x - h * 0.11, y - h * 0.76), (x - h * 0.13, y - h * 0.6), (x - h * 0.1, y - h * 0.47)], shirt, h * 0.05)
        look.block(ctx, lambda: C.rrect(ctx, bx - h * 0.07, by - h * 0.08, h * 0.14, h * 0.1, h * 0.01), C.mixc(tone('wood'), s.paper, 0.35), shadow=False)
    else:
        for q in (-1, 1):
            C.line(ctx, [(x + q * h * 0.11, y - h * 0.76), (x + q * h * 0.08, y - h * 0.62), (x + h * 0.02, y - h * 0.55 + q * h * 0.05)], shirt, h * 0.05)
    C.rect(ctx, x - h * 0.035, y - h * 0.84, h * 0.07, h * 0.04, skin, h * 0.015)
    C.circle(ctx, x, y - h * 0.9, h * 0.088, hair)


def _shopper(ctx, x, y, h, col, t, seed):
    """an extra from behind, walking away slowly, a basket on one arm: legs, coat, the back of the head"""
    s = look.S()
    dark = C.mixc(col, s.ink, 0.35)
    skin = C.mixc(tone('skin'), s.ink, 0.12 * (seed % 3))
    hair = C.mixc(s.ink, (s.muted, s.accent, s.ink)[seed % 3], 0.3)
    step = math.sin(t * 2.4 + seed)
    C.soft_shadow(ctx, x, y, h * 0.16, h * 0.02, 0.18)
    for q in (-1, 1):
        lift = h * 0.02 * max(0.0, q * step)
        C.rect(ctx, x + q * h * 0.05 - h * 0.035, y - h * 0.47 - lift, h * 0.07, h * 0.45, dark, h * 0.025)
        C.rect(ctx, x + q * h * 0.05 - h * 0.045, y - h * 0.03 - lift, h * 0.09, h * 0.03, C.mixc(s.ink, s.muted, 0.2), h * 0.012)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.13, y - h * 0.82, h * 0.26, h * 0.4, h * 0.08), col, shadow=False, outline=False)
    for q in (-1, 1):
        C.line(ctx, [(x + q * h * 0.12, y - h * 0.76), (x + q * h * 0.135, y - h * 0.6), (x + q * h * 0.12, y - h * 0.47)], C.mixc(col, s.ink, 0.1), h * 0.05)
    props.basket(ctx, x + h * 0.15, y - h * 0.38, h * 0.2, fill=0.8, handles=1.0, col=('primary', 'accent', 'secondary')[seed % 3], seed=seed, shadow=False)
    C.rect(ctx, x - h * 0.035, y - h * 0.84, h * 0.07, h * 0.04, skin, h * 0.015)
    C.circle(ctx, x, y - h * 0.9, h * 0.088, hair)


def _wet_sign(ctx, P, s, X, Z):
    """a yellow wet-floor stand in the aisle at closing, a slipping-figure-free warning stripe on it, no words"""
    a, b = P(X - 0.13, 0.5, Z), P(X + 0.13, 0, Z)
    w, h = b[0] - a[0], b[1] - a[1]
    col = C.mixc(s.accent, tone('glow'), 0.4)
    look.block(ctx, lambda: (ctx.new_path(), C.poly(ctx, [(a[0] + w * 0.25, a[1]), (a[0] + w * 0.75, a[1]), (b[0], b[1]), (a[0], b[1])])), col, shadow=False)
    for k in (0.35, 0.6):
        C.rect(ctx, a[0] + w * (0.22 - 0.1 * k), a[1] + h * k, w * (0.56 + 0.2 * k), h * 0.08, C.mixc(s.ink, s.muted, 0.2))


def _pallet(ctx, P, s, S):
    """a pallet of boxes at the front of the shop, by the aisle's mouth, going down through the day"""
    X, Z = _rig()['pallet']
    x, y = P(X, 0, Z)
    k = P.k / Z
    C.soft_shadow(ctx, x, y, k * 0.42, k * 0.03, 0.2)
    look.block(ctx, lambda: ctx.rectangle(x - k * 0.4, y - k * 0.08, k * 0.8, k * 0.08), C.mixc(tone('wood'), s.paper, 0.2), shadow=False)
    for i in range(3):
        C.rect(ctx, x - k * 0.36 + i * k * 0.33, y - k * 0.06, k * 0.06, k * 0.06, C.alpha(s.ink, 0.25))
    spots = [(-0.26, 0), (0.0, 0), (0.26, 0), (-0.13, 1), (0.13, 1), (-0.26, 1), (0.26, 1), (0.0, 2), (-0.13, 2)]
    for i, q in S['boxes']:
        u, row = spots[i]
        bx, by = x + u * k, y - k * 0.08 - row * k * 0.18
        arrive(ctx, q, bx, by, lambda bx=bx, by=by: props.carton(ctx, bx, by, k * 0.25, k * 0.18, col=None, tape=True, shadow=False), drop=k * 0.1, small=0.9)


def _baskets(ctx, P, s, S):
    """a stack of shop baskets on the floor by the end of the belt"""
    X, Z = _rig()['baskets']
    x, y = P(X, 0, Z)
    k = P.k / Z
    for i in range(4):
        props.basket(ctx, x, y - i * k * 0.04, k * 0.26, fill=0.0, handles=0.0, col='primary', seed=i, shadow=i == 0)


def _stool(ctx, P, s):
    """the cashier's stool behind the counter (mostly hidden by it)"""
    X, Z = _rig()['cashier']
    x, y = P(X, 0, Z)
    top = P(X, SEAT, Z)[1]
    props.stool(ctx, x, y, y - top, col=C.mixc(s.ink, s.muted, 0.35), shadow=True)


def front(ctx, t, dial=0.0, **o):
    """the checkout in front of the cashier's legs: the counter, the belt and what rides it, the divider, the
    scanner, the till, the card reader, the bagging shelf and its bag"""
    s = look.S()
    P = _cam()
    d = C.clamp(dial)
    S = _day(d, o)
    R = _rig()
    x0, x1, zf, zb, ch = R['ck']
    body = C.mixc(s.paper, s.muted, 0.12)
    side = C.mixc(body, s.ink, 0.15)
    P.quad(ctx, [(x0, 0, zf), (x0, ch, zf), (x0, ch, zb), (x0, 0, zb)]); C.fill(ctx, side)       # the end we see
    P.quad(ctx, [(x0, ch, zf), (x1 + 2, ch, zf), (x1 + 2, ch, zb), (x0, ch, zb)])                 # the top
    C.fill(ctx, C.mixc(s.paper, s.muted, 0.3))
    bx1 = R['belt']                                             # the belt, from the end to the scanner
    belt = [(x0 + 0.04, ch + 0.005, zf + 0.04), (bx1, ch + 0.005, zf + 0.04), (bx1, ch + 0.005, zb - 0.04), (x0 + 0.04, ch + 0.005, zb - 0.04)]
    P.quad(ctx, belt); C.fill(ctx, C.mixc(s.ink, s.muted, 0.25))
    with C.clip(ctx, lambda: P.quad(ctx, belt)):               # its slats, moving toward the till, then standing (never
        for i in range(80):                                     # t * how fast: they would fly back as it stops)
            on = S['belt'] if i < 40 else 1 - S['belt']
            X = x0 + ((i % 40 * 0.05 + (t * 0.11 if i < 40 else 0.0)) % 2.0)       # (not a whole number of slats in 2.5 s)
            if X < bx1 and on > 0.01:
                P.quad(ctx, [(X, ch + 0.006, zf), (X + 0.008, ch + 0.006, zf), (X + 0.008, ch + 0.006, zb), (X, ch + 0.006, zb)])
                C.fill(ctx, C.alpha(s.paper, 0.22 * on))
    if S['goods'] > 0:
        _belt_goods(ctx, P, s, t, S, x0 + 0.08, bx1 - 0.06, (zf + zb) / 2, ch)
    P.quad(ctx, [(x0, 0, zf), (x0, ch, zf), (x1 + 2, ch, zf), (x1 + 2, 0, zf)]); C.fill(ctx, body)   # the front
    P.quad(ctx, [(x0, ch - 0.02, zf), (x0, ch + 0.012, zf), (x1 + 2, ch + 0.012, zf), (x1 + 2, ch - 0.02, zf)])
    C.fill(ctx, C.mixc(s.primary, s.ink, 0.1))
    P.quad(ctx, [(x0, 0, zf), (x0, 0.06, zf), (x1 + 2, 0.06, zf), (x1 + 2, 0, zf)]); C.fill(ctx, C.mixc(s.ink, s.muted, 0.3))
    for X in (x0 + 0.6, bx1, bx1 + 0.7):                         # the panels' joints
        a, b = P(X, 0.06, zf), P(X, ch - 0.02, zf)
        C.line(ctx, [a, b], C.alpha(s.ink, 0.1), 1.5)
    _till(ctx, P, s, t, S, R, ch, zf, zb)
    if R['bag'] is not None:
        _bagging(ctx, P, s, t, S, R['bag'], ch, zf, zb)


def _belt_goods(ctx, P, s, t, S, xa, xb, z, ch):
    """the shopping riding the belt: each piece set down at the near end, carried to the scanner, gone into the till"""
    pal = (s.primary, s.accent, s.secondary, s.soft, C.mixc(tone('alarm'), s.accent, 0.3))
    span = xb - xa
    n = 6
    for i in range(n):
        u = ((t * 0.07 + i / n) % 1.0)
        there = C.clamp((S['goods'] * 1.25 - u) / 0.25)
        if there <= 0:
            continue
        X = xa + u * span
        a = C.clamp(u / 0.06) * C.clamp((1 - u) / 0.06) * there
        kind = (i * 7) % 4
        w, h = (0.12, 0.08) if kind == 0 else (0.06, 0.16) if kind == 1 else (0.09, 0.11) if kind == 2 else (0.14, 0.05)
        p0, p1 = P(X - w / 2, ch + h, z), P(X + w / 2, ch, z)
        col = C.alpha(pal[i % 5], a)
        if kind == 1:                                            # a bottle
            ctx.new_path(); C.rrect(ctx, p0[0], p0[1] + (p1[1] - p0[1]) * 0.3, p1[0] - p0[0], (p1[1] - p0[1]) * 0.7, (p1[0] - p0[0]) * 0.3)
            C.fill(ctx, col)
            C.rect(ctx, p0[0] + (p1[0] - p0[0]) * 0.3, p0[1], (p1[0] - p0[0]) * 0.4, (p1[1] - p0[1]) * 0.35, col)
        else:
            ctx.new_path(); C.rrect(ctx, p0[0], p0[1], p1[0] - p0[0], p1[1] - p0[1], (p1[0] - p0[0]) * 0.12)
            C.fill(ctx, col)
            C.rect(ctx, p0[0], p0[1] + (p1[1] - p0[1]) * 0.4, p1[0] - p0[0], (p1[1] - p0[1]) * 0.25, C.alpha(s.paper, 0.4 * a))
    d0, d1 = P(xa + 0.02, ch + 0.035, z - 0.1), P(xa + 0.3, ch, z - 0.1)         # the divider bar at the near end
    look.block(ctx, lambda: C.rrect(ctx, d0[0], d0[1], d1[0] - d0[0], d1[1] - d0[1], 2), C.mixc(s.primary, s.ink, 0.2), shadow=False)


def _till(ctx, P, s, t, S, R, ch, zf, zb):
    """the scanner window in the counter top, the till's screen on a stand (blank), and the card reader on its arm"""
    sx, sz = R['scan'], (zf + zb) / 2
    P.quad(ctx, [(sx - 0.1, ch + 0.004, sz - 0.12), (sx + 0.1, ch + 0.004, sz - 0.12), (sx + 0.1, ch + 0.004, sz + 0.12), (sx - 0.1, ch + 0.004, sz + 0.12)])
    C.fill(ctx, C.mixc(s.ink, tone('alarm'), 0.15))
    scan = 0.5 + 0.5 * math.sin(t * 5.0)                           # the red line flickers while it works
    if S['belt'] > 0:
        P.quad(ctx, [(sx - 0.08, ch + 0.006, sz - 0.01), (sx + 0.08, ch + 0.006, sz - 0.01), (sx + 0.08, ch + 0.006, sz + 0.01), (sx - 0.08, ch + 0.006, sz + 0.01)])
        C.fill(ctx, C.alpha(tone('alarm'), (0.5 + 0.4 * scan) * S['belt']))
    xa, xb = R['screen']
    a, b = P(xa, ch + 0.4, zb - 0.06), P(xb, ch + 0.2, zb - 0.06)                  # the till's screen, turned to the cashier: its back
    pole = P((xa + xb) / 2, ch, zb - 0.06)
    C.line(ctx, [pole, ((a[0] + b[0]) / 2, b[1])], C.mixc(s.ink, s.muted, 0.3), max(2.0, (b[0] - a[0]) * 0.08))
    look.block(ctx, lambda: C.rrect(ctx, a[0], a[1], b[0] - a[0], b[1] - a[1], (b[0] - a[0]) * 0.06), C.mixc(s.ink, s.muted, 0.25), shadow=False)
    C.rect(ctx, a[0] + (b[0] - a[0]) * 0.3, a[1] + (b[1] - a[1]) * 0.3, (b[0] - a[0]) * 0.4, (b[1] - a[1]) * 0.4, C.mixc(s.ink, s.muted, 0.4), 3)
    rx = R['reader']
    a, b = P(rx - 0.06, ch + 0.3, zf + 0.04), P(rx + 0.06, ch + 0.17, zf + 0.04)      # the card reader on its arm
    base = P(rx, ch, zf + 0.1)
    C.line(ctx, [base, ((a[0] + b[0]) / 2, b[1])], C.mixc(s.ink, s.muted, 0.3), max(2.0, (b[0] - a[0]) * 0.12))
    look.block(ctx, lambda: C.rrect(ctx, a[0], a[1], b[0] - a[0], b[1] - a[1], (b[0] - a[0]) * 0.15), C.mixc(s.ink, s.muted, 0.15), shadow=False)
    C.rect(ctx, a[0] + (b[0] - a[0]) * 0.15, a[1] + (b[1] - a[1]) * 0.12, (b[0] - a[0]) * 0.7, (b[1] - a[1]) * 0.35, C.mixc(tone('screen'), s.paper, 0.35))


def _bagging(ctx, P, s, t, S, x, ch, zf, zb):
    """the bagging shelf past the till, a paper bag on it filling up through the day"""
    z = (zf + zb) / 2
    a, b = P(x - 0.13, ch + 0.26, z), P(x + 0.13, ch, z)
    w, h = b[0] - a[0], b[1] - a[1]
    f = S['bag']
    here = come(f, 0.05, 0.1) * (1 - S['taken'])

    def bag():
        pal = (s.secondary, s.accent, s.primary)
        for i in range(3):                                         # what is in it, rising over the top as it is put in
            k = come(f, (0.2, 0.46, 0.8)[i], 0.12)
            if k > 0:
                gx = a[0] + w * (0.25 + 0.25 * i)
                C.rect(ctx, gx - w * 0.08, a[1] - h * (0.12 + 0.1 * (i % 2)) * k, w * 0.16, h * 0.4, C.mixc(pal[i], s.paper, 0.1), w * 0.03)
        look.block(ctx, lambda: C.rrect(ctx, a[0], a[1], w, h, w * 0.03), C.mixc(tone('wood'), s.paper, 0.45), shadow=False)
        C.rect(ctx, a[0], a[1], w, h * 0.1, C.alpha(s.ink, 0.06))
    arrive(ctx, here, (a[0] + b[0]) / 2, b[1], bag, small=0.8)
