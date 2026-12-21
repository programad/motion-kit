"""Beach: two folding chairs under a striped umbrella on the sand, the sea rolling in behind them, a towel and a
sandcastle near the water, other people further along the beach.

The film seats its people on `seat_1`, `seat_2` (the chairs face the camera: `sit(name, build)` gives the point and
height for `figure.person(..., 'sit-chair')`), stands someone at the water's edge on `shore` (feet, `shore_h` tall:
further off than the chairs, so smaller; the tide comes in up to just before it), kneels someone
on `towel` (the towel's middle) and writes in `sky` (box). dial 0: early afternoon, the sun high, the tide out, a
sandcastle by the water, swimmers and other umbrellas along the beach. dial 1: sunset: the sun sinks into the sea and
lays a path of light on it, the sky goes gold and pink, the tide comes in and takes the castle, the swimmers come
out and the others pack up and go. Options: crowd=False (no one else), gulls=False, castle=False.
Anchors: seat_1, seat_2, umbrella (the canopy's middle), shore, shore_h, towel, sun, sky (box), floor, person_h.
"""
import math
from motionkit import core as C, look, amb
from motionkit.scenes import tone, fit, landscape, glow, come

STANDINS = {'seat_1': ('bust', 0.56), 'seat_2': ('bust', 0.56), 'shore': ('stand', 0.55)}
SHEET = {'close': {}}
SEAT_H = 0.17                                           # the chairs' seat top above the sand, in person heights


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.4 if land else 0.24)
    yf = H * (0.86 if land else 0.8)                      # the chairs' feet on the sand
    hz = H * (0.42 if land else 0.38)                     # the horizon
    bx = W * (0.6 if land else 0.55)
    A = {'floor': yf, 'person_h': ph}
    A['seat_1'] = (bx - ph * 0.22, yf - ph * SEAT_H)
    A['seat_2'] = (bx + ph * 0.22, yf - ph * SEAT_H)
    A['umbrella'] = (bx + ph * 0.05, yf - ph * 1.25)
    shore1 = hz + ph * (0.7 if land else 0.85)            # the water's edge at high tide
    A['shore'] = (W * (0.24 if land else 0.2), shore1 + ph * 0.06)
    A['shore_h'] = ph * (A['shore'][1] - hz) / (yf - hz)    # a person's height there, further off than the chairs
    A['towel'] = (W * (0.26 if land else 0.32), yf + ph * (0.08 if land else 0.42))
    A['sky'] = (W * 0.06, H * 0.05, W * 0.45, H * 0.17) if land else (W * 0.08, H * 0.05, W * 0.84, H * 0.13)
    A['_'] = {'hz': hz, 'bx': bx, 'shore0': hz + ph * (0.42 if land else 0.5), 'shore1': shore1}
    A['sun'] = _sun_at(A, 0.0)
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a person seated in a beach chair: figure.person(ctx, x, y, h, build, pose, yaw=90) rests the hips
    on the seat, facing the camera with the sea behind"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the beach), medium (the chairs under the umbrella), close (the two in their chairs),
    shore (the water's edge and the castle), sunset (the sun over the sea)"""
    A = layout()
    ph = A['person_h']
    bx, yf = A['_']['bx'], A['floor']
    sx, sy = A['shore']
    land = landscape()
    sun = _sun_at(A, 1.0)
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.5 if land else 1.3, bx, yf - ph * 0.6),
            'close': fit(2.3 if land else 1.9, bx, yf - ph * 0.45),
            'shore': fit(2.4 if land else 2.6, sx + ph * (0.1 if land else 0.02), sy - ph * 0.25),
            'sunset': fit(2.4, sun[0] - C.W * 0.04, A['_']['hz'] - C.H * 0.04) if land else fit(2.0, sun[0], A['_']['hz'] - C.H * 0.02)}


def _sun_at(A, d):
    """the sun's middle at dial d: high in the afternoon, on the horizon at sunset"""
    W, H = C.W, C.H
    hz = A['_']['hz']
    land = landscape()
    u = C.smooth(C.clamp(d))
    x0, x1 = (W * 0.22, W * 0.34) if land else (W * 0.25, W * 0.4)
    return C.mix(x0, x1, u), C.mix(H * 0.1, hz + A['person_h'] * 0.01, u ** 0.8)


def _tide(A, d):
    """the shoreline's y at dial d: low water early, coming in through the afternoon"""
    G = A['_']
    return C.mix(G['shore0'], G['shore1'], C.smooth(C.clamp((d - 0.25) / 0.65)))


def _wash(t):
    """how far the last wave has run up the sand, 0..1, a slow surge and a quick draw-back"""
    u = (t / 5.0) % 1.0
    return math.sin(u * math.pi) ** 0.7 if u < 0.55 else 0.0 if u > 0.98 else math.sin(0.55 * math.pi) ** 0.7 * (1 - (u - 0.55) / 0.43)


def back(ctx, t, dial=0.0, **o):
    """the sky and the sun, the sea and its waves, the sand, the tide line, the castle, the towel, the people further
    along, the umbrella and the two chairs"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    ph, yf, hz = A['person_h'], A['floor'], G['hz']
    eve = C.smooth(C.clamp((d - 0.35) / 0.65))                # how far into the evening light
    sx, sy = _sun_at(A, d)
    sky_t = C.mixc(C.mixc(tone('sky'), s.primary, 0.35), C.mixc(s.primary, tone('night'), 0.5), eve)
    sky_b = C.mixc(C.mixc(tone('sky'), s.paper, 0.45), C.mixc(s.accent, tone('alarm'), 0.3), eve)
    with C.bleed():
        ctx.set_source(C.lgrad(0, -300, 0, hz, [(0, sky_t), (0.7, C.mixc(sky_t, sky_b, 0.6)), (1, sky_b)])); ctx.rectangle(-300, -300, W + 600, hz + 304); ctx.fill()
    sunc = C.mixc(C.mixc(s.paper, s.accent, 0.25), C.mixc(s.accent, tone('alarm'), 0.4), eve)
    glow(ctx, sx, sy, ph * (0.7 + 0.6 * eve), C.mixc(sunc, s.paper, 0.2), 0.45)
    with C.clip(ctx, lambda: ctx.rectangle(-300, -300, W + 600, hz + 300)):
        C.circle(ctx, sx, sy, ph * (0.08 + 0.03 * eve), sunc)
    amb.clouds(ctx, t, n=3, seed=12, col=C.mixc(s.paper, C.mixc(tone('alarm'), s.accent, 0.5), eve * 0.6), y=(H * 0.06, hz * 0.55), size=(ph * 0.3, ph * 0.5), speed=(4, 10), alpha=0.9)
    shore = _tide(A, d)
    deep = C.mixc(tone('sky'), C.mixc(tone('night'), s.secondary, 0.3), 0.55)     # the sea's own blue, from the brand's sky
    sea_t = C.mixc(deep, C.mixc(tone('night'), sky_t, 0.35), eve)
    sea_b = C.mixc(C.mixc(tone('sky'), s.secondary, 0.3), C.mixc(sky_b, tone('night'), 0.45), eve)
    with C.bleed():
        ctx.set_source(C.lgrad(0, hz, 0, shore, [(0, sea_t), (1, sea_b)])); ctx.rectangle(-300, hz, W + 600, shore - hz + ph * 0.1); ctx.fill()
    _boat(ctx, A, s, t, eve)
    with C.clip(ctx, lambda: ctx.rectangle(-300, hz, W + 600, shore - hz)):
        for i in range(10):                                   # swells rolling in, wider as they come
            u = ((i / 10) + t * 0.03) % 1.0
            y = hz + (shore - hz) * u ** 1.6
            w = ph * (0.3 + 1.6 * u)
            for j in range(4):
                x = ((j * 0.31 + i * 0.17) % 1.0) * (W + w) - w / 2
                C.line(ctx, [(x, y), (x + w, y)], C.alpha(s.paper, 0.18 + 0.2 * u), max(1.5, ph * 0.01 * u))
        if eve > 0.05:                                        # the sun's road on the water
            r = C.rnd(17)
            for i in range(26):
                u = r.uniform(0, 1)
                y = hz + (shore - hz) * u
                w = ph * (0.05 + 0.25 * u) * (0.6 + 0.4 * math.sin(t * 3 + i * 2.3))
                C.line(ctx, [(sx - w / 2, y), (sx + w / 2, y)], C.alpha(C.mixc(sunc, s.paper, 0.4), 0.55 * eve), max(1.5, ph * 0.008))
    _swimmers(ctx, A, s, t, d, shore, o)
    sand = C.mixc(C.mixc(tone('wood'), s.paper, 0.6), C.mixc(s.accent, tone('alarm'), 0.3), 0.25 * eve)
    wet = C.mixc(sand, s.ink, 0.18)
    wash = _wash(t)
    run = shore + ph * 0.07 * wash
    with C.bleed():
        C.rect(ctx, -300, shore, W + 600, H - shore + 300, sand)
        C.rect(ctx, -300, shore, W + 600, ph * 0.09, wet)
        ctx.set_source(C.lgrad(0, shore + ph * 0.06, 0, shore + ph * 0.12, [(0, C.alpha(wet, 1.0)), (1, C.alpha(wet, 0.0))]))
        ctx.rectangle(-300, shore + ph * 0.06, W + 600, ph * 0.06); ctx.fill()
    pts = [(-300, shore - 2)]                                 # the wash: a sheet of water with a foam lip
    for i in range(25):
        x = -300 + (W + 600) * i / 24
        pts.append((x, run + ph * 0.012 * math.sin(i * 1.7 + t * 0.8)))
    pts.append((W + 300, shore - 2))
    C.poly(ctx, pts); C.fill(ctx, C.alpha(C.mixc(sea_b, s.paper, 0.35), 0.85))
    C.line(ctx, pts[1:-1], C.alpha(s.paper, 0.85), max(2, ph * 0.012))
    if o.get('castle', True):
        _castle(ctx, A, s, t, d, shore, sand)
    rr = C.rnd(5)
    for i in range(40):                                       # ripples and footprints in the dry sand
        x, y = rr.uniform(0, W), rr.uniform(shore + ph * 0.15, H)
        C.line(ctx, [(x, y), (x + ph * 0.06, y - ph * 0.004)], C.alpha(s.ink, 0.07), max(1.5, ph * 0.005))
    _towel(ctx, A, s, t)
    _others(ctx, A, s, t, d, o)
    _umbrella(ctx, A, s, t, sx)
    for name in ('seat_1', 'seat_2'):
        _chair(ctx, A[name][0], yf, ph, s, 0 if name == 'seat_1' else 1)


def _boat(ctx, A, s, t, eve):
    """a sailing boat far out on the horizon, sliding along very slowly"""
    W = C.W
    ph, hz = A['person_h'], A['_']['hz']
    x = (W * 0.7 + t * ph * 0.02) % (W + ph) - ph * 0.5
    col = C.mixc(s.paper, C.mixc(s.ink, s.primary, 0.3), eve)
    C.poly(ctx, [(x, hz - ph * 0.005), (x, hz - ph * 0.11), (x + ph * 0.06, hz - ph * 0.01)]); C.fill(ctx, col)
    C.poly(ctx, [(x - ph * 0.04, hz - ph * 0.005), (x + ph * 0.07, hz - ph * 0.005), (x + ph * 0.05, hz + ph * 0.008), (x - ph * 0.03, hz + ph * 0.008)])
    C.fill(ctx, C.mixc(s.ink, s.muted, 0.3))


def _swimmers(ctx, A, s, t, d, shore, o):
    """heads bobbing in the water, too far off for faces, all out of the sea by the evening"""
    if not o.get('crowd', True):
        return
    ph, hz = A['person_h'], A['_']['hz']
    for i, (u, v) in enumerate(((0.12, 0.55), (0.47, 0.4), (0.53, 0.62), (0.86, 0.5))):
        a = 1 - come(d, 0.45 + 0.07 * i)
        if a <= 0:
            continue
        x = C.W * u + ph * 0.03 * math.sin(t * 0.4 + i)
        y = hz + (shore - hz) * v + ph * 0.006 * math.sin(t * 1.8 + i * 2)
        r = ph * 0.018 * (0.5 + v)
        C.circle(ctx, x, y, r, C.alpha(C.mixc(s.ink, tone('wood'), 0.3 * (i % 2)), a))
        C.line(ctx, [(x - r * 2, y + r * 0.6), (x + r * 2, y + r * 0.6)], C.alpha(s.paper, 0.6), max(1.0, r * 0.4))


def _castle(ctx, A, s, t, d, shore, sand):
    """a sandcastle near the water with a little flag, the tide slumping it from dial 0.6 and taking it by 0.9"""
    ph = A['person_h']
    x = A['shore'][0] + ph * (0.4 if landscape() else 0.38)
    y = A['_']['shore1'] - ph * 0.01                          # just inside the high-tide line
    melt = C.smooth(C.clamp((d - 0.62) / 0.26))
    if melt >= 1:
        return
    col = C.mixc(sand, s.ink, 0.12)
    k = 1 - melt
    with C.at(ctx, x, y):
        ctx.scale(1 + 0.4 * melt, k)
        look.block(ctx, lambda: (C.poly(ctx, [(-ph * 0.12, 0), (ph * 0.12, 0), (ph * 0.1, -ph * 0.07), (-ph * 0.1, -ph * 0.07)])), col, shadow=False)
        for q in (-1, 0, 1):
            tw = ph * (0.035 if q else 0.045)
            th = ph * (0.06 if q else 0.1)
            look.block(ctx, lambda q=q, tw=tw, th=th: ctx.rectangle(q * ph * 0.07 - tw / 2, -ph * 0.07 - th, tw, th + 1),
                       C.mixc(col, s.paper, 0.05), shadow=False)
            for j in range(2):
                C.rect(ctx, q * ph * 0.07 - tw / 2 + j * tw * 0.6, -ph * 0.07 - th - ph * 0.012, tw * 0.4, ph * 0.013, C.mixc(col, s.paper, 0.05))
        C.line(ctx, [(0, -ph * 0.18), (0, -ph * 0.24)], s.ink, max(1.5, ph * 0.005))
        wav = math.sin(t * 4) * ph * 0.005
        C.poly(ctx, [(0, -ph * 0.24), (ph * 0.045, -ph * 0.225 + wav), (0, -ph * 0.21)]); C.fill(ctx, tone('alarm'))


def _towel(ctx, A, s, t):
    """a striped towel laid on the sand in a little perspective, flip-flops and a bag at its end"""
    ph = A['person_h']
    x, y = A['towel']
    k = 1.0 if landscape() else 1.4
    w, h = ph * 0.55 * k, ph * 0.12 * k
    quad = [(x - w * 0.42, y - h / 2), (x + w * 0.42, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
    look.block(ctx, lambda: C.poly(ctx, quad), C.mixc(s.paper, s.soft, 0.2), shadow=False)
    with C.clip(ctx, lambda: C.poly(ctx, quad)):
        for i in range(5):
            u = (i + 0.5) / 5
            xt, xb = C.mix(quad[0][0], quad[1][0], u), C.mix(quad[3][0], quad[2][0], u)
            C.poly(ctx, [(xt - w * 0.04, y - h / 2), (xt + w * 0.04, y - h / 2), (xb + w * 0.05, y + h / 2), (xb - w * 0.05, y + h / 2)])
            C.fill(ctx, C.mixc((s.primary, s.accent)[i % 2], s.paper, 0.15))
    for q in (-1, 1):
        ctx.new_path(); C.oval(ctx, x + w * 0.6 + q * ph * 0.025, y + h * 0.2, ph * 0.018, ph * 0.008); C.fill(ctx, C.mixc(tone('alarm'), s.ink, 0.1))
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.75, y - ph * 0.12, ph * 0.14, ph * 0.12, ph * 0.03), C.mixc(s.secondary, s.paper, 0.15), shadow=False)
    C.line(ctx, [(x - w * 0.75 + ph * 0.025, y - ph * 0.12), (x - w * 0.75 + ph * 0.07, y - ph * 0.17), (x - w * 0.75 + ph * 0.115, y - ph * 0.12)], C.mixc(s.secondary, s.ink, 0.3), max(1.5, ph * 0.008))
    bx, by = x + w * 0.85, y + h * 0.9                         # a bucket and spade
    look.block(ctx, lambda: C.poly(ctx, [(bx - ph * 0.05, by - ph * 0.1), (bx + ph * 0.05, by - ph * 0.1), (bx + ph * 0.038, by), (bx - ph * 0.038, by)]),
               C.mixc(s.accent, s.paper, 0.1), shadow=False)
    ctx.new_path(); ctx.arc(bx, by - ph * 0.1, ph * 0.05, math.pi, 0); C.stroke(ctx, C.mixc(s.accent, s.ink, 0.3), max(1.5, ph * 0.006))
    C.line(ctx, [(bx + ph * 0.07, by), (bx + ph * 0.13, by - ph * 0.15)], C.mixc(s.primary, s.ink, 0.2), max(2, ph * 0.012))
    look.block(ctx, lambda: C.poly(ctx, [(bx + ph * 0.05, by + ph * 0.005), (bx + ph * 0.1, by + ph * 0.005), (bx + ph * 0.085, by - ph * 0.04), (bx + ph * 0.06, by - ph * 0.04)]),
               C.mixc(s.primary, s.paper, 0.1), shadow=False)
    r = C.rnd(29)
    for i in range(5):                                         # shells and a starfish in the sand
        sx, sy = C.W * r.uniform(0.05, 0.95), A['floor'] + ph * r.uniform(0.15, 0.6 if landscape() else 0.75)
        if i == 0:
            look.block(ctx, lambda: C.star_path(ctx, sx, sy, ph * 0.035, ph * 0.015, 5), C.mixc(tone('alarm'), s.accent, 0.4), shadow=False)
        else:
            ctx.new_path(); ctx.arc(sx, sy, ph * 0.016, math.pi, 0); ctx.close_path(); C.fill(ctx, C.mixc(s.paper, s.soft, 0.3))


def _others(ctx, A, s, t, d, o):
    """umbrellas and towels further along the beach, folded and carried off one by one as the evening comes"""
    if not o.get('crowd', True):
        return
    ph = A['person_h']
    hz = A['_']['hz']
    shore1 = A['_']['shore1']
    land = landscape()
    spots = ((0.88, 0.25, 0.6), (0.96, 0.55, 0.75), (0.08, 0.6, 0.7)) if land else ((0.95, 0.12, 0.5), (0.06, 0.55, 0.6))
    cols = (tone('alarm'), s.primary, s.secondary)
    for i, (u, v, k) in enumerate(spots):
        a = 1 - come(d, 0.55 + 0.1 * i)
        if a <= 0:
            continue
        x = C.W * u
        y = shore1 + ph * 0.1 + (A['floor'] - shore1) * v
        h = ph * k
        c = C.mixc(cols[i % 3], s.paper, 0.1)

        def camp(x=x, y=y, h=h, c=c, i=i):
            ctx.new_path(); C.oval(ctx, x, y, h * 0.3, h * 0.05); C.fill(ctx, C.mixc(s.paper, c, 0.5))
            C.line(ctx, [(x, y), (x + h * 0.05, y - h * 0.85)], C.mixc(s.ink, s.muted, 0.3), max(1.5, h * 0.02))
            with C.at(ctx, x + h * 0.05, y - h * 0.85, rot=0.08):
                look.block(ctx, lambda: (ctx.new_path(), ctx.arc(0, h * 0.05, h * 0.36, math.pi, 0), ctx.close_path()), c, shadow=False)
            sx = x - h * 0.15
            C.circle(ctx, sx, y - h * 0.32, h * 0.065, C.mixc(s.ink, tone('wood'), 0.4))     # someone on the towel, from behind
            look.block(ctx, lambda: C.rrect(ctx, sx - h * 0.09, y - h * 0.26, h * 0.18, h * 0.24, h * 0.07), C.mixc(cols[(i + 1) % 3], s.ink, 0.15), shadow=False, outline=False)
        C.group(ctx, camp, a)


def _umbrella(ctx, A, s, t, sun_x):
    """a striped beach umbrella over the chairs: its pole in the sand, the canopy stirring in the breeze, the shade
    on the sand moving with the sun"""
    ph = A['person_h']
    yf = A['floor']
    ux, uy = A['umbrella']
    with C.bleed():
        off = (ux - sun_x) * 0.25
        ctx.new_path(); C.oval(ctx, ux + off, yf + ph * 0.02, ph * 0.75, ph * 0.08); C.fill(ctx, C.alpha(s.ink, 0.13))
    C.line(ctx, [(ux, uy), (ux - ph * 0.04, yf + ph * 0.02)], C.mixc(s.paper, s.muted, 0.35), max(2, ph * 0.02))
    flap = ph * 0.01 * math.sin(t * 2.3)
    r = ph * 0.75
    n = 8
    cols = (C.mixc(s.paper, s.accent, 0.1), C.mixc(tone('alarm'), s.accent, 0.25))
    for i in range(n):                                        # the panels, each a wedge with a scalloped hem
        a0, a1 = math.pi + math.pi * i / n, math.pi + math.pi * (i + 1) / n
        p0 = (ux + r * math.cos(a0), uy + ph * 0.18 + r * 0.25 * math.sin(a0) + ph * 0.1)
        p1 = (ux + r * math.cos(a1), uy + ph * 0.18 + r * 0.25 * math.sin(a1) + ph * 0.1)
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + ph * 0.035 + flap * (1 if i % 2 else -1))
        top = (ux, uy - ph * 0.12)
        def panel(p0=p0, p1=p1, mid=mid, top=top):
            ctx.new_path(); ctx.move_to(*top); ctx.line_to(*p0); ctx.curve_to(mid[0] - (p1[0] - p0[0]) * 0.2, mid[1], mid[0] + (p1[0] - p0[0]) * 0.2, mid[1], *p1); ctx.close_path()
        look.block(ctx, panel, cols[i % 2], shadow=False)
    C.circle(ctx, ux, uy - ph * 0.13, ph * 0.02, C.mixc(s.paper, s.muted, 0.35))


def _chair(ctx, x, yf, ph, s, i):
    """a low folding beach chair facing the camera: a striped canvas back, the seat's sling, wooden arms and legs"""
    seat = yf - ph * SEAT_H
    w = ph * 0.34
    wood = C.mixc(tone('wood'), s.paper, 0.2)
    lw = max(2.0, ph * 0.018)
    back_ = lambda: C.rrect(ctx, x - w * 0.42, seat - ph * 0.34, w * 0.84, ph * 0.34, ph * 0.02)
    look.block(ctx, back_, C.mixc(s.paper, s.muted, 0.1), shadow=False)
    with C.clip(ctx, back_):
        for j in range(4):
            C.rect(ctx, x - w * 0.42 + w * 0.84 * j / 4, seat - ph * 0.34, w * 0.84 / 8, ph * 0.34, C.mixc((s.primary, s.secondary)[i % 2], s.paper, 0.1))
    for q in (-1, 1):
        C.line(ctx, [(x + q * w * 0.45, seat - ph * 0.36), (x + q * w * 0.5, yf)], wood, lw)
        C.line(ctx, [(x + q * w * 0.5, seat - ph * 0.12), (x + q * w * 0.38, yf)], C.mixc(wood, s.ink, 0.15), lw)
        C.line(ctx, [(x + q * w * 0.42, seat - ph * 0.12), (x + q * w * 0.58, seat - ph * 0.12)], wood, lw * 1.3)
    look.block(ctx, lambda: (ctx.new_path(), ctx.move_to(x - w * 0.46, seat - ph * 0.01), ctx.curve_to(x - w * 0.2, seat + ph * 0.04, x + w * 0.2, seat + ph * 0.04, x + w * 0.46, seat - ph * 0.01),
                             ctx.line_to(x + w * 0.46, seat - ph * 0.03), ctx.line_to(x - w * 0.46, seat - ph * 0.03), ctx.close_path()),
               C.mixc((s.primary, s.secondary)[i % 2], s.ink, 0.1), shadow=False)


def _gulls(ctx, A, s, t, d):
    """gulls wheeling over the water, their wings beating now and then"""
    W = C.W
    ph, hz = A['person_h'], A['_']['hz']
    col = C.mixc(s.paper, s.ink, 0.15 + 0.5 * C.smooth(C.clamp((d - 0.5) / 0.5)))
    for i in range(4):
        a = t * (0.12 + 0.03 * i) + i * 1.6
        x = W * (0.3 + 0.18 * i) + ph * 0.6 * math.cos(a)
        y = hz * (0.35 + 0.12 * i) + ph * 0.15 * math.sin(a * 1.3)
        r = ph * (0.035 + 0.01 * (i % 2))
        f = math.sin(t * 6 + i * 2) if math.sin(t * 0.7 + i) > 0 else 0.3
        C.line(ctx, [(x - r, y - r * 0.3 * f), (x - r * 0.4, y - r * 0.4 - r * 0.2 * f), (x, y), (x + r * 0.4, y - r * 0.4 - r * 0.2 * f), (x + r, y - r * 0.3 * f)], col, max(2, ph * 0.008))


def front(ctx, t, dial=0.0, **o):
    """the gulls overhead and the evening's warm light laid over everything"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    if o.get('gulls', True):
        _gulls(ctx, A, s, t, d)
    eve = C.smooth(C.clamp((d - 0.55) / 0.45))
    if eve > 0.01:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('alarm'), s.accent, 0.4), 0.12 * eve))
