"""Park: a bench by a gravel path in a city park, a pond with ducks, a big tree and a lamp post, the far trees and
the towers beyond them.

The film seats its people on `seat_1`, `seat_2` (the bench's seat top, facing the camera: `sit(name, build)` gives
the point and height for `figure.person(..., 'sit-chair')`), stands someone on `path` (feet, in front of the bench)
and writes in `sky` (box). dial 0: a sunny afternoon, pigeons on the path, ducks on the pond, people strolling far
off. dial 1: dusk in the rain: the clouds come over, the wind takes the leaves, the pigeons fly, the rain sets in,
puddles grow on the path, the lamp comes on and shines in them, the last walkers hurry by under umbrellas. Options:
rain=False (the same dusk, dry), crowd=False (no walkers), birds=False.
Anchors: seat_1, seat_2, bench (x, y of its feet), path, lamp (the light), pond (box), sky (box), floor, person_h.
"""
import math
from motionkit import core as C, look, amb, vfx, buildings as B
from motionkit.scenes import tone, fit, landscape, glow, come

STANDINS = {'seat_1': ('bust', 0.56), 'seat_2': ('bust', 0.56), 'path': 'stand'}
SHEET = {'close': {}}
SEAT_H = 0.19                                           # the bench's seat top above its feet, in person heights


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.42 if land else 0.26)
    yf = H * (0.76 if land else 0.78)                     # the bench's feet
    hz = H * (0.43 if land else 0.5)                      # where the far trees stand
    bx = W * (0.5 if land else 0.52)
    A = {'floor': yf, 'person_h': ph, 'bench': (bx, yf)}
    A['seat_1'] = (bx - ph * 0.25, yf - ph * SEAT_H)
    A['seat_2'] = (bx + ph * 0.25, yf - ph * SEAT_H)
    A['path'] = (bx + ph * (0.95 if land else 0.55), yf + ph * 0.2)
    lx = bx - ph * (0.72 if land else 0.95)
    A['lamp'] = (lx + ph * 1.3 * 0.2, yf - ph * 1.3 * 0.97)
    A['pond'] = (W * 0.04, hz + ph * 0.18, W * 0.3, ph * 0.3) if land else (W * 0.05, hz + ph * 0.12, W * 0.45, ph * 0.26)
    A['sky'] = (W * 0.08, H * 0.06, W * 0.5, H * 0.2) if land else (W * 0.1, H * 0.05, W * 0.8, H * 0.15)
    A['_'] = {'hz': hz, 'lamp_x': lx, 'tree': (bx + ph * 0.55, yf - ph * 0.12) if land else (W * 0.93, yf - ph * 0.12), 'tree_h': ph * (1.7 if land else 1.45),
              'bin': bx + ph * (0.66 if land else -0.69), 'far': (W * (0.83 if land else 0.64), hz + ph * 0.01)}
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a person seated on the bench: figure.person(ctx, x, y, h, build, pose, yaw=90) rests the hips on
    the seat, facing the camera (turn the yaw toward 60 or 120 to face the other seat)"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the park), medium (the bench, the tree and the lamp), close (the two on the bench), pond"""
    A = layout()
    ph = A['person_h']
    bx, yf = A['bench']
    land = landscape()
    px, py, pw, phh = A['pond']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.5 if land else 1.35, bx - ph * 0.15, yf - ph * 0.55),
            'close': fit(2.3 if land else 1.9, bx, yf - ph * 0.5),
            'pond': fit(2.4 if land else 1.6, px + pw * 0.5, py + phh * 0.4)}


def _weather(d):
    """(cloud, rain, dusk): how overcast, how wet and how late it is at dial d"""
    return (C.smooth(C.clamp((d - 0.3) / 0.3)), C.smooth(C.clamp((d - 0.55) / 0.25)), C.smooth(C.clamp((d - 0.45) / 0.55)))


def _branch(A):
    """the branch of the path that runs off to the far trees: (near left x, near right x, near y, far x, far y, eye y);
    its edges run straight to the eye's level, so it narrows as a real path would"""
    ph = A['person_h']
    fx, fy = A['_']['far']
    yt = A['floor'] + ph * 0.06
    return fx - ph * 0.55, fx + ph * 0.7, yt, fx, fy, A['_']['hz'] - ph * 0.05


def _path(A):
    """the gravel path: a band in front of the bench, with a branch that narrows away toward the far trees"""
    W = C.W
    ph = A['person_h']
    yb = A['floor'] + ph * 0.34
    l0, r0, yt, fx, fy, hv = _branch(A)
    at = lambda x0, y: fx + (x0 - fx) * (y - hv) / (yt - hv)       # an edge's x at height y
    y1 = yt - ph * 0.08
    return [(-W * 0.1, yt), (l0 - ph * 0.2, yt), ('c', (l0 - ph * 0.05, yt), (at(l0, y1), y1 + ph * 0.02), (at(l0, y1), y1)),
            (at(l0, fy), fy), (at(r0, fy), fy), (at(r0, y1), y1),
            ('c', (at(r0, y1), y1 + ph * 0.02), (r0 + ph * 0.05, yt), (r0 + ph * 0.2, yt)),
            (W * 1.1, yt), (W * 1.1, yb), (-W * 0.1, yb)]


def _trace(ctx, pts):
    """a closed path of points and ('c', c1, c2, end) curves"""
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        if p[0] == 'c':
            ctx.curve_to(*p[1], *p[2], *p[3])
        else:
            ctx.line_to(*p)
    ctx.close_path()


def back(ctx, t, dial=0.0, **o):
    """the sky and its weather, the towers and far trees, the lawn, the pond and its ducks, the path, puddles, the
    tree, the lamp post, the bench and the bin, the pigeons and the people far off"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    cloud, rain, dusk = _weather(d)
    rain = rain if o.get('rain', True) else 0.0
    ph, yf, hz = A['person_h'], A['floor'], G['hz']
    grey = C.mixc(s.muted, s.ink, 0.25)
    sky_t = C.mixc(C.mixc(tone('sky'), s.primary, 0.25), grey, cloud * 0.7)
    sky_t = C.mixc(sky_t, C.mixc(tone('night'), s.primary, 0.2), dusk * 0.75)
    sky_b = C.mixc(C.mixc(tone('sky'), s.paper, 0.5), C.mixc(grey, s.paper, 0.3), cloud * 0.7)
    sky_b = C.mixc(sky_b, C.mixc(tone('night'), s.accent, 0.25), dusk * 0.7)
    with C.bleed():
        ctx.set_source(C.lgrad(0, -300, 0, hz, [(0, sky_t), (1, sky_b)])); ctx.rectangle(-300, -300, W + 600, hz + 300); ctx.fill()
    sun = (W * (0.8 if landscape() else 0.75), H * 0.12)
    if cloud < 0.95:                                          # the sun, until the clouds take it
        glow(ctx, *sun, ph * 0.6, C.mixc(s.paper, s.accent, 0.4), 0.4 * (1 - cloud))
        C.circle(ctx, *sun, ph * 0.08, C.alpha(C.mixc(s.paper, s.accent, 0.3), 1 - cloud))
    cl = C.mixc(s.paper, grey, cloud * 0.8)
    amb.clouds(ctx, t, n=4, seed=3, col=C.mixc(cl, sky_t, dusk * 0.5), y=(H * 0.05, hz * 0.5), size=(ph * 0.35, ph * 0.6), speed=(10, 24))        # one speed: a cloud's place is t * speed
    if cloud > 0.02:                                          # the cover that comes over
        amb.clouds(ctx, t * 1.5, n=7, seed=9, col=C.mixc(grey, sky_t, 0.3 + 0.3 * dusk), y=(-ph * 0.1, hz * 0.45), size=(ph * 0.6, ph * 1.0),
                   speed=(20, 40), alpha=cloud)
    tow = C.mixc(sky_b, C.mixc(s.primary, s.ink, 0.4), 0.35)
    B.skyline(ctx, -ph, W + ph, hz - ph * 0.05, ph * 0.7, seed=6, col=tow, lit=dusk * 0.9, t=t)
    green = C.mixc(tone('plant'), s.ink, 0.1)
    farg = C.mixc(C.mixc(green, sky_b, 0.35), s.ink, 0.2 * dusk)
    r = C.rnd(41)
    ctx.new_path()                                            # the far trees: a band of crowns
    x = -ph * 0.3
    while x < W + ph * 0.3:
        rr = ph * r.uniform(0.12, 0.2)
        ctx.new_sub_path(); ctx.arc(x, hz - rr * 0.55, rr, 0, C.TAU)
        x += rr * 1.3
    ctx.rectangle(-300, hz - ph * 0.08, W + 600, ph * 0.1)
    C.fill(ctx, farg)
    lawn = C.mixc(C.mixc(green, s.paper, 0.2), s.ink, 0.25 * dusk + 0.08 * cloud)
    with C.bleed():
        ctx.set_source(C.lgrad(0, hz, 0, H, [(0, C.mixc(lawn, sky_b, 0.25)), (1, C.mixc(lawn, s.ink, 0.12))]))
        ctx.rectangle(-300, hz, W + 600, H - hz + 300); ctx.fill()
    _pond(ctx, A, s, t, d, sky_t, sky_b, rain, o)
    _trace(ctx, _path(A))
    gravel = C.mixc(C.mixc(tone('wood'), s.paper, 0.55), s.ink, 0.15 * rain + 0.1 * dusk)
    gravel = C.mixc(gravel, sky_b, 0.3 * rain)                 # wet, it takes the sky's colour
    C.fill(ctx, gravel)
    with C.clip(ctx, lambda: _trace(ctx, _path(A))):
        rg = C.rnd(77)
        for i in range(60):                                   # pebbles
            gx, gy = rg.uniform(0, W), rg.uniform(yf, H)
            C.circle(ctx, gx, gy, ph * rg.uniform(0.004, 0.008), C.alpha(s.ink, 0.12))
        _puddles(ctx, A, s, t, rain, dusk, sky_t, o)
    _trace(ctx, _path(A)); C.stroke(ctx, C.mixc(lawn, s.ink, 0.2), max(2, ph * 0.006))
    _walkers(ctx, A, s, t, d, rain, o)
    tx, ty = G['tree']
    if cloud < 0.99:                                          # the tree's shade on the lawn while the sun is out
        with C.bleed():
            ctx.new_path(); C.oval(ctx, tx - ph * 0.2, ty + ph * 0.05, ph * 0.9, ph * 0.07); C.fill(ctx, C.alpha(s.ink, 0.12 * (1 - cloud)))
    wind = 0.3 + 2.2 * cloud * (1 - 0.4 * rain)
    B.tree(ctx, tx, ty, G['tree_h'], 'round', col='secondary', t=t * wind, seed=5, shadow=False)
    lamp = B.street_lamp(ctx, G['lamp_x'], yf + ph * 0.02, ph * 1.3, lit=C.clamp((dusk - 0.55) / 0.2), t=t, arm=1)
    _bench(ctx, A, s, rain)
    _litter_bin(ctx, G['bin'], yf + ph * 0.01, ph, s)
    if o.get('birds', True):
        _pigeons(ctx, A, s, t, d)


def _pond(ctx, A, s, t, d, sky_t, sky_b, rain, o):
    """the pond: the sky in it, a glint that drifts, reeds, ducks that bob along, rings when it rains"""
    ph = A['person_h']
    x, y, w, h = A['pond']
    cx, cy = x + w / 2, y + h / 2
    edge = lambda: (ctx.new_path(), C.oval(ctx, cx, cy, w / 2, h / 2))
    look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, cx, cy + h * 0.04, w / 2 * 1.03, h / 2 * 1.08)), C.mixc(tone('wood'), s.ink, 0.3), shadow=False, outline=False)
    with C.clip(ctx, edge):
        deep = C.mixc(tone('sky'), s.ink, 0.25)
        ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, C.mixc(sky_b, deep, 0.35)), (1, C.mixc(sky_t, deep, 0.5))])); ctx.paint()
        for i in range(5):                                    # the wind's lines on the water
            u = (i / 5 + t * 0.02) % 1.0
            C.line(ctx, [(x + w * (0.1 + 0.15 * i), y + h * u), (x + w * (0.3 + 0.15 * i), y + h * u)], C.alpha(s.paper, 0.25), max(1.5, ph * 0.004))
        if rain > 0.01:                                       # rings where the drops land
            rr = C.rnd(13)
            for i in range(14):
                px, py = x + w * rr.uniform(0.08, 0.92), y + h * rr.uniform(0.2, 0.85)
                u = (t * 0.9 + rr.uniform(0, 1)) % 1.0
                ctx.new_path(); C.oval(ctx, px, py, ph * 0.06 * u, ph * 0.012 * u)
                C.stroke(ctx, C.alpha(s.paper, 0.5 * (1 - u) * C.clamp(14 * rain - i)), max(1.0, ph * 0.003))
    if o.get('birds', True):
        for i in range(3):                                     # ducks sailing along and back, bobbing
            u = 0.5 + 0.38 * math.sin(t * 0.08 + i * 2.1)
            dx = x + w * u
            dy = cy + h * (-0.15 + 0.15 * i) + ph * 0.005 * math.sin(t * 2 + i)
            face = 1 if math.cos(t * 0.08 + i * 2.1) > 0 else -1
            _duck(ctx, dx, dy, ph * 0.07, face, s, i)
    for i in range(9):                                        # reeds at the near edge
        rx = x + w * (0.62 + 0.035 * i)
        ry = cy + h * 0.42 - abs(i - 4) * h * 0.02
        lean = 0.08 * math.sin(t * 0.8 + i)
        C.line(ctx, [(rx, ry), (rx + ph * lean * 0.3, ry - ph * (0.12 + 0.02 * (i % 3)))], C.mixc(tone('plant'), s.ink, 0.3), max(2, ph * 0.007))


def _duck(ctx, x, y, h, face, s, i):
    """a small duck swimming at waterline y, h tall, facing right (1) or left (-1)"""
    body = C.mixc((s.paper, tone('wood'), s.paper)[i % 3], s.muted, 0.1)
    with C.at(ctx, x, y):
        ctx.scale(face, 1)
        look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, 0, -h * 0.2, h * 0.5, h * 0.24)), body, shadow=False)
        C.circle(ctx, h * 0.32, -h * 0.62, h * 0.17, C.mixc(tone('plant'), s.ink, 0.3) if i % 3 == 0 else body)
        C.poly(ctx, [(h * 0.45, -h * 0.64), (h * 0.66, -h * 0.58), (h * 0.45, -h * 0.54)]); C.fill(ctx, s.accent)
        C.circle(ctx, h * 0.36, -h * 0.66, h * 0.03, s.ink)
        C.rect(ctx, -h * 0.5, -h * 0.02, h, h * 0.04, C.alpha(s.paper, 0.35), h * 0.02)


def _puddles(ctx, A, s, t, rain, dusk, sky_t, o):
    """puddles that spread on the path as it rains, the sky and the lamp in them, rings from the drops"""
    if rain <= 0.01:
        return
    ph = A['person_h']
    yf = A['floor']
    lx = A['lamp'][0]
    lit = C.clamp((dusk - 0.55) / 0.2)
    for i, (u, v, k) in enumerate(((0.18, 0.55, 1.0), (0.42, 0.3, 0.8), (lx / C.W, 0.65, 1.2), (0.7, 0.45, 0.7), (0.9, 0.7, 0.9))):
        px, py = C.W * u, yf + ph * (0.06 + 0.28 * v)
        g = C.smooth(C.clamp(rain * 1.6 - i * 0.12))
        if g <= 0:
            continue
        pw, phh = ph * 0.32 * k * g, ph * 0.035 * k * g
        ctx.new_path(); C.oval(ctx, px, py, pw, phh)
        C.fill(ctx, C.mixc(sky_t, s.paper, 0.15))
        if lit > 0 and abs(px - lx) < pw * 1.2:                  # the lamp's light in it
            with C.clip(ctx, lambda: (ctx.new_path(), C.oval(ctx, px, py, pw, phh))):
                glow(ctx, lx + ph * 0.26, py, ph * 0.25, C.mixc(s.accent, s.paper, 0.3), 0.7 * lit)
        u2 = (t * 1.3 + i * 0.37) % 1.0
        ctx.new_path(); C.oval(ctx, px + pw * 0.3 * math.sin(i * 3.1), py, pw * 0.5 * u2, phh * 0.5 * u2)
        C.stroke(ctx, C.alpha(s.paper, 0.45 * (1 - u2)), max(1.0, ph * 0.003))


def _bench(ctx, A, s, rain):
    """a park bench facing the camera: iron ends, three slats in the back, the seat's front edge, darker when wet"""
    ph = A['person_h']
    bx, yf = A['bench']
    w = ph * 1.0
    seat = yf - ph * SEAT_H
    wood = C.mixc(C.mixc(tone('wood'), s.paper, 0.1), s.ink, 0.25 * rain)
    iron = C.mixc(s.ink, s.muted, 0.35)
    with C.bleed():
        ctx.new_path(); C.oval(ctx, bx, yf, w * 0.55, ph * 0.03); C.fill(ctx, C.alpha(s.ink, 0.2))
    for i in range(3):                                         # the back's slats
        look.block(ctx, lambda i=i: C.rrect(ctx, bx - w / 2, seat - ph * 0.27 + i * ph * 0.075, w, ph * 0.055, ph * 0.012),
                   C.mixc(wood, s.ink, 0.05 * i), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, bx - w / 2 - ph * 0.01, seat - ph * 0.025, w + ph * 0.02, ph * 0.03, ph * 0.01), C.mixc(wood, s.paper, 0.12), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, bx - w / 2 - ph * 0.01, seat + ph * 0.005, w + ph * 0.02, ph * 0.035, ph * 0.01), wood, shadow=False)
    for q in (-1, 1):                                          # the iron ends: a scroll for the arm, two feet
        ex = bx + q * w * 0.44
        C.line(ctx, [(ex, seat - ph * 0.3), (ex, yf)], iron, ph * 0.022)
        C.line(ctx, [(ex - ph * 0.04, yf), (ex + ph * 0.04, yf)], iron, ph * 0.022)
        ctx.new_path(); ctx.arc(ex + q * ph * 0.03, seat - ph * 0.09, ph * 0.035, 0, C.TAU); C.stroke(ctx, iron, ph * 0.014)
    if rain > 0:                                               # drops beaded on the seat's edge
        for i in range(8):
            C.circle(ctx, bx - w * 0.45 + w * 0.9 * i / 7, seat + ph * 0.045, ph * 0.006, C.alpha(s.paper, 0.6 * come(rain, 0.3, 0.4) * rain))


def _litter_bin(ctx, x, y, ph, s):
    """a park's litter bin: a slatted drum on a post"""
    iron = C.mixc(s.ink, s.muted, 0.35)
    C.rect(ctx, x - ph * 0.012, y - ph * 0.2, ph * 0.024, ph * 0.2, iron)
    drum = lambda: C.rrect(ctx, x - ph * 0.08, y - ph * 0.36, ph * 0.16, ph * 0.2, ph * 0.02)
    look.block(ctx, drum, C.mixc(tone('plant'), s.ink, 0.45), shadow=False)
    for i in range(1, 4):
        C.line(ctx, [(x - ph * 0.08 + ph * 0.04 * i, y - ph * 0.35), (x - ph * 0.08 + ph * 0.04 * i, y - ph * 0.17)], C.alpha(s.ink, 0.25), max(1.5, ph * 0.005))
    C.rect(ctx, x - ph * 0.09, y - ph * 0.37, ph * 0.18, ph * 0.025, iron, ph * 0.008)


def _pigeons(ctx, A, s, t, d):
    """pigeons pecking on the path, each taking off and flying away as the weather turns"""
    ph = A['person_h']
    bx, yf = A['bench']
    grey = C.mixc(s.muted, s.paper, 0.3)
    for i in range(4):
        x0 = bx + ph * (-0.75 + 0.42 * i + 0.07 * (i % 2))
        y0 = yf + ph * (0.12 + 0.05 * (i % 2))
        go = C.clamp((d - (0.42 + 0.04 * i)) / 0.06)
        if go >= 1:
            continue
        x = x0 - ph * 3 * go * go
        y = y0 - ph * 2.2 * go
        face = 1 if i % 2 else -1
        peck = max(0.0, math.sin(t * 3 + i * 1.7)) ** 3 * (1 - C.clamp(go * 5))
        h = ph * 0.085
        with C.at(ctx, x, y):
            ctx.scale(face, 1)
            look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, 0, -h * 0.45, h * 0.45, h * 0.3)), grey, shadow=False, outline=False)
            if go > 0:                                         # wings out once it is up
                f = math.sin(t * 18 + i)
                C.poly(ctx, [(-h * 0.1, -h * 0.55), (h * 0.2, -h * 0.55), (-h * 0.2, -h * (0.55 + 0.6 * f))]); C.fill(ctx, C.mixc(grey, s.ink, 0.15))
            hx, hy = h * 0.4, -h * (0.75 - 0.5 * peck)
            C.circle(ctx, hx, hy, h * 0.15, C.mixc(grey, s.ink, 0.15))
            C.poly(ctx, [(hx + h * 0.12, hy - h * 0.03), (hx + h * 0.25, hy + h * 0.02), (hx + h * 0.12, hy + h * 0.05)]); C.fill(ctx, C.mixc(s.accent, s.ink, 0.2))
            if go <= 0:
                C.line(ctx, [(-h * 0.05, -h * 0.2), (-h * 0.05, 0)], C.mixc(tone('alarm'), s.ink, 0.2), max(1.5, h * 0.05))


def _walkers(ctx, A, s, t, d, rain, o):
    """people far off on the path, too small for faces: strolling while it is fine, under umbrellas and quicker in the
    rain, none left at the end"""
    if not o.get('crowd', True):
        return
    ph = A['person_h']
    l0, r0, yt, fx, fy, hv = _branch(A)
    cols = (s.primary, s.secondary, s.accent, s.soft)
    for i in range(4):
        u = (t * 0.045 * (1 if i % 2 else -1) + i * 0.29) % 1.0
        here = (1.0 - come(d, 0.7 + 0.07 * i)) * C.clamp(u * 9) * C.clamp((1 - u) * 9)
        if here <= 0:
            continue
        y = C.mix(fy, yt, u * 0.3)                              # along the far part of the branch only
        k = (y - hv) / (yt - hv)
        x = fx + ((l0 + r0) / 2 + ph * (0.25 if i % 2 else -0.25) - fx) * k
        h = ph * (y - hv) / (A['floor'] - hv)
        step = math.sin((t * 2.6 + i) * C.TAU * 0.5)
        col = C.mixc(cols[i % 4], s.ink, 0.2)

        def walker(i=i, x=x, y=y, h=h, step=step, col=col):
            C.line(ctx, [(x - h * 0.07 * step, y), (x, y - h * 0.45), (x + h * 0.07 * step, y)], C.mixc(s.ink, s.muted, 0.3), max(1.5, h * 0.07))
            look.block(ctx, lambda: C.rrect(ctx, x - h * 0.1, y - h * 0.82, h * 0.2, h * 0.4, h * 0.06), col, shadow=False, outline=False)
            C.circle(ctx, x, y - h * 0.9, h * 0.08, C.mixc(s.ink, tone('wood'), 0.3))     # too far off for a face
            up = come(rain, 0.25 + 0.1 * i, 0.3)                 # an umbrella opened over the head
            if up > 0:
                uc = C.mixc((s.accent, s.primary, tone('alarm'), s.secondary)[i % 4], s.ink, 0.1)
                C.line(ctx, [(x, y - h * 0.7), (x, y - h * (0.7 + 0.4 * up))], s.ink, max(1.0, h * 0.02))
                with C.at(ctx, x, y - h * (0.7 + 0.32 * up), sx=0.2 + 0.8 * up, sy=1.0):
                    look.block(ctx, lambda: (ctx.new_path(), ctx.arc(0, 0, h * 0.28, math.pi, 0), ctx.close_path()), uc, shadow=False, outline=False)
        C.group(ctx, walker, here)


def _flowers(ctx, A, s, t, cloud):
    """a border of flowers along the bottom of the picture, nodding in the wind (which rises with the clouds)"""
    W, H = C.W, C.H
    ph = A['person_h']
    r = C.rnd(91)
    cols = (s.accent, tone('alarm'), s.paper, s.soft, s.primary)
    stem = C.mixc(tone('plant'), s.ink, 0.3)
    land = landscape()
    for i in range(26 if land else 18):
        u = r.uniform(0, 1)
        x = (u * W * 0.32 if u < 0.5 else W * 0.68 + (u - 0.5) * W * 0.64) if land else u * W
        y = H - ph * r.uniform(0.0, 0.08 if land else 0.3)
        h = ph * r.uniform(0.12, 0.2)
        a = (0.06 + 0.2 * cloud) * math.sin(t * 1.7 + x * 0.01)
        tx, ty = x + math.sin(a) * h, y - math.cos(a) * h
        C.line(ctx, [(x, y), (C.mix(x, tx, 0.4), y - h * 0.5), (tx, ty)], stem, max(2, ph * 0.007))
        c = C.mixc(cols[i % 5], s.paper, 0.1)
        for k in range(5):
            C.circle(ctx, tx + ph * 0.022 * math.cos(k * 1.2566 + a), ty + ph * 0.022 * math.sin(k * 1.2566 + a), ph * 0.017, c)
        C.circle(ctx, tx, ty, ph * 0.013, C.mixc(s.accent, s.ink, 0.25))


def front(ctx, t, dial=0.0, **o):
    """grass at the picture's edge, leaves on the wind, the rain, and the dusk over everything with the lamp still
    bright in it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    cloud, rain, dusk = _weather(d)
    rain = rain if o.get('rain', True) else 0.0
    ph = A['person_h']
    green = C.mixc(C.mixc(tone('plant'), s.ink, 0.15), s.ink, 0.3 * dusk)
    amb.grass(ctx, t * 1.8, -ph * 0.2, W * 0.3, H + 4, n=24, h=(ph * 0.1, ph * 0.22), seed=3, col=green, wind=0.2 + 0.4 * cloud, lw=max(3, ph * 0.012))
    amb.grass(ctx, t * 1.8, W * 0.72, W + ph * 0.2, H + 4, n=24, h=(ph * 0.1, ph * 0.22), seed=8, col=green, wind=0.2 + 0.4 * cloud, lw=max(3, ph * 0.012))
    _flowers(ctx, A, s, t, cloud)
    wind = C.clamp((d - 0.35) / 0.15) * (1 - C.clamp((d - 0.75) / 0.15))
    if wind > 0.01:                                           # leaves torn off and carried across
        r = C.rnd(55)
        for i in range(14):
            u = (t * r.uniform(0.15, 0.3) + r.uniform(0, 1)) % 1.0
            lx = -ph * 0.3 + (W + ph * 0.6) * u
            ly = H * r.uniform(0.1, 0.8) + ph * 0.15 * math.sin(u * 9 + i)
            with C.at(ctx, lx, ly, rot=t * 4 + i):
                ctx.new_path(); C.oval(ctx, 0, 0, ph * 0.02, ph * 0.009)
                C.fill(ctx, C.alpha(C.mixc((s.secondary, s.accent, tone('wood'))[i % 3], s.ink, 0.1), C.clamp(14 * wind - i)))
    if rain > 0.01:
        vfx.rain(ctx, t, n=40 + 140 * rain, col=C.mixc(s.paper, s.primary, 0.15), lean=0.12, speed=1700, length=(ph * 0.06, ph * 0.16),
                 lw=max(1.5, ph * 0.005), a=(0.25 + 0.3 * rain) * C.clamp(rain * 8), seed=4)
    if dusk > 0.01:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('night'), s.primary, 0.3), 0.3 * dusk))
        lit = C.clamp((dusk - 0.55) / 0.2)
        if lit > 0:                                           # the lamp is the one warm thing left
            lx, ly = A['lamp']
            glow(ctx, lx, ly, ph * 0.3, C.mixc(s.accent, s.paper, 0.3), 0.55 * lit)
            glow(ctx, lx, A['floor'], ph * 0.45, C.mixc(s.accent, s.paper, 0.3), 0.18 * lit)
