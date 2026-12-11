"""Map: the world at night, flat (or as a turning globe), with city lights that spread as the dial goes up.

Anchors are places on the flat map (brazil, usa, uk, europe, russia, africa, india, china, japan, australia) for the
film's own arcs, pins and labels; lonlat(lon, lat) gives any other point. `globe=(x, y, r)` draws the world as a
globe instead, turned by `spin` degrees (globe_pt gives a place on it). dial 0: a dark world with a few lights.
dial 1: every city lit. `lights=k` overrides how many lights are on (1 all, 0 none) without the dial.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape

LAND = {
    'north america': [(-168, 65), (-160, 70), (-140, 70), (-125, 72), (-95, 72), (-80, 68), (-62, 60), (-55, 50), (-66, 44),
                      (-75, 35), (-81, 25), (-90, 29), (-97, 26), (-97, 18), (-88, 15), (-83, 9), (-78, 8), (-86, 13),
                      (-105, 20), (-112, 28), (-118, 33), (-124, 40), (-125, 48), (-135, 57), (-150, 60), (-165, 60)],
    'south america': [(-80, 10), (-62, 11), (-50, 2), (-35, -6), (-40, -22), (-48, -28), (-58, -38), (-65, -55), (-72, -50),
                      (-73, -35), (-71, -18), (-81, -5)],
    'eurasia': [(-10, 36), (-9, 44), (-2, 48), (5, 53), (9, 57), (5, 62), (15, 69), (30, 71), (60, 70), (80, 73), (105, 77),
                (140, 72), (170, 68), (180, 66), (160, 60), (142, 52), (135, 43), (128, 35), (121, 30), (122, 22), (108, 18),
                (105, 10), (101, 3), (98, 15), (92, 22), (80, 8), (72, 20), (62, 25), (55, 25), (50, 30), (35, 30),
                (36, 36), (28, 36), (26, 40), (20, 40), (16, 38), (12, 44), (3, 43), (-5, 36)],
    'africa': [(-17, 21), (-10, 30), (-5, 35), (10, 37), (20, 32), (32, 31), (35, 28), (43, 12), (51, 12), (40, -2),
               (40, -15), (35, -25), (20, -35), (17, -28), (12, -15), (13, -5), (8, 4), (-8, 4), (-15, 10)],
    'australia': [(114, -22), (122, -18), (130, -12), (137, -12), (142, -10), (146, -18), (153, -26), (150, -37),
                  (140, -38), (132, -32), (115, -35)],
    'japan': [(130, 31), (135, 34), (140, 35), (142, 40), (141, 45), (139, 42), (136, 37), (131, 34)],
    'britain': [(-5, 50), (1, 51), (0, 54), (-3, 58), (-6, 57), (-5, 54)],
    'greenland': [(-55, 60), (-42, 60), (-20, 70), (-20, 80), (-60, 82), (-70, 76)],
}
PLACES = {'brazil': (-47, -15), 'usa': (-98, 39), 'uk': (-1, 52), 'europe': (10, 50), 'russia': (37, 56),
          'africa': (20, 2), 'india': (78, 22), 'china': (110, 32), 'japan': (139, 36), 'australia': (135, -25)}
LAT_TOP, LAT_BOT = 84.0, -60.0


def _box():
    W, H = C.W, C.H
    if landscape():
        mw = W * 0.94
        mh = mw * (LAT_TOP - LAT_BOT) / 360 * 1.1
        return (W / 2 - mw / 2, H / 2 - mh / 2, mw, mh)
    mh = H * 0.42
    mw = W * 1.0
    return (0, H * 0.3, mw, mh)


def lonlat(lon, lat):
    """the screen point of a longitude and latitude on the flat map"""
    x, y, w, h = _box()
    return x + (lon + 180) / 360 * w, y + (LAT_TOP - lat) / (LAT_TOP - LAT_BOT) * h


def globe_pt(lon, lat, x, y, r, spin=0.0, tilt=18.0):
    """(sx, sy, z) of a place on a globe at (x, y) with radius r turned by spin degrees; z < 0 is the far side"""
    lo, la = math.radians(lon + spin), math.radians(lat)
    px, py, pz = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
    tl = math.radians(tilt)
    py, pz = py * math.cos(tl) + pz * math.sin(tl), -py * math.sin(tl) + pz * math.cos(tl)
    return x + r * px, y - r * py, pz


def layout():
    """anchors: the map box and the named places on it"""
    A = {'map': _box()}
    for k, (lo, la) in PLACES.items():
        A[k] = lonlat(lo, la)
    return A


def framings():
    """camera keys: wide (the world), close (South America and the Atlantic), insert (Brazil)"""
    A = layout()
    bx, by = A['brazil']
    ex, ey = A['europe']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.8, (bx + ex) / 2, (by + ey) / 2),
            'insert': fit(3.0, bx, by)}


def _inside(pt, poly):
    x, y = pt
    n = len(poly)
    ins = False
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            ins = not ins
    return ins


_LIGHTS = []


def _lights():
    if not _LIGHTS:
        r = C.rnd(17)
        while len(_LIGHTS) < 260:
            lo, la = r.uniform(-170, 180), r.uniform(-55, 75)
            if any(_inside((lo, la), p) for p in LAND.values()):
                _LIGHTS.append((lo, la, r.random(), r.uniform(0, 6)))
    return _LIGHTS


def back(ctx, t, dial=0.0, globe=None, spin=0.0, lights=None, **o):
    """the night ocean, the land, the grid of meridians and the city lights"""
    W, H = C.W, C.H
    s = look.S()
    sea = C.mixc(tone('night'), s.ink, 0.25)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(sea, s.ink, 0.3))
        r = C.rnd(5)
        for i in range(70):                                              # stars round the world, twinkling
            C.circle(ctx, r.uniform(-200, W + 200), r.uniform(-200, H + 200), r.uniform(1.5, 3.5),
                     C.alpha(s.paper, 0.3 + 0.4 * C.wob(t, r.uniform(0.3, 0.9), i)))
    lit = C.smooth(C.clamp(dial)) if lights is None else C.clamp(lights)
    land = C.mixc(C.mixc(tone('night'), s.paper, 0.18), s.accent, 0.22 * lit)       # the land warms as it lights up
    if globe is None:
        x, y, w, h = _box()
        look.block(ctx, lambda: C.rrect(ctx, x - 20, y - 20, w + 40, h + 40, s.radius), sea, shadow=False)
        for lo in range(-180, 181, 30):
            a, b = lonlat(lo, LAT_TOP), lonlat(lo, LAT_BOT)
            C.line(ctx, [a, b], C.alpha(s.paper, 0.08), 2)
        for la in range(-60, 85, 20):
            C.line(ctx, [lonlat(-180, la), lonlat(180, la)], C.alpha(s.paper, 0.08), 2)
        for poly in LAND.values():
            look.block(ctx, lambda poly=poly: C.poly(ctx, [lonlat(*p) for p in poly]), land, shadow=False, lw=4)
        pts = [(lonlat(lo, la), k, ph) for lo, la, k, ph in _lights()]
    else:
        gx, gy, gr = globe
        C.soft_shadow(ctx, gx, gy + gr * 1.05, gr * 0.9, gr * 0.1, 0.35)
        look.block(ctx, lambda: ctx.arc(gx, gy, gr, 0, C.TAU), sea, shadow=False)
        with C.clip(ctx, lambda: ctx.arc(gx, gy, gr, 0, C.TAU)):
            for poly in LAND.values():
                dense = []
                for (a, b), (c, d) in zip(poly, poly[1:] + poly[:1]):
                    for u in (0, 0.33, 0.66):
                        dense.append((C.mix(a, c, u), C.mix(b, d, u)))
                pp = []
                for lo, la in dense:
                    sx, sy, z = globe_pt(lo, la, gx, gy, gr, spin)
                    if z < 0:                                                # the far side: pressed onto the rim
                        d = math.hypot(sx - gx, sy - gy) or 1.0
                        sx, sy = gx + (sx - gx) / d * gr * 1.01, gy + (sy - gy) / d * gr * 1.01
                    pp.append((sx, sy))
                if any(globe_pt(lo, la, gx, gy, gr, spin)[2] > 0 for lo, la in dense):
                    look.block(ctx, lambda pp=pp: C.poly(ctx, pp), land, shadow=False, lw=4)
            import cairo
            g = cairo.RadialGradient(gx - gr * 0.35, gy - gr * 0.35, gr * 0.1, gx, gy, gr)
            g.add_color_stop_rgba(0, 1, 1, 1, 0.12); g.add_color_stop_rgba(1, 0, 0, 0, 0.35)
            ctx.set_source(g); ctx.paint()
        look.ink(ctx, lambda: ctx.arc(gx, gy, gr, 0, C.TAU))
        pts = []
        for lo, la, k, ph in _lights():
            sx, sy, z = globe_pt(lo, la, gx, gy, gr, spin)
            if z > 0.05:
                pts.append(((sx, sy), k, ph))
    for (px, py), k, ph in pts:                                       # each light comes on over its own stretch of the dial
        on = C.clamp((lit - k * 0.92) / 0.08)
        if on > 0.01:
            tw = 0.75 + 0.25 * math.sin(t * 2.3 + ph)
            C.circle(ctx, px, py, 16 * on, C.alpha(s.accent, 0.22 * on * tw))
            C.circle(ctx, px, py, 3.5 * on, C.alpha(s.accent, 0.95 * tw))


def front(ctx, t, dial=0.0, clouds=True, **o):
    """night clouds drifting over the flat map"""
    if not clouds or o.get('globe') is not None:
        return None
    s = look.S()
    x, y, w, h = _box()
    r = C.rnd(9)
    for i in range(7):
        ph = ((r.uniform(0, w) + t * r.uniform(25, 60)) % w) / w
        cx = x + ph * w
        cy = y + r.uniform(0.1, 0.9) * h
        a = 0.13 * min(1.0, ph * 8, (1 - ph) * 8)                     # a cloud fades out at one side, in at the other
        for j in range(3):
            C.circle(ctx, cx + j * h * 0.05, cy + (j % 2) * h * 0.02, h * r.uniform(0.04, 0.07), C.alpha(s.paper, a))
