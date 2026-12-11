"""Road trip: a car seen from the side drives right while hills, houses, lamps, signs and bushes pass at their own speeds.

`dist` (pixels travelled; default t * speed) moves every layer and turns the wheels, so the film can ease the car to
a stop. dial 0: a bright morning on the open road. dial 1: night, lamps and windows lit, headlights on, traffic coming
the other way. Options: place ('country', 'town', 'city'), speed, dist, car=False, car_kind, car_col, driver.
Anchors: car (x, y, length), driver, roof, hood, horizon, road (y of its far edge), person_h.
"""
import math
from motionkit import core as C, look, amb, vehicles, buildings as B
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {}
SHEET = {'medium': {'place': 'town'}, 'close': {'place': 'city'}}     # the sheet shows the other two places
SPEED = 520.0          # pixels a second, when the film gives no dist


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ry, L = H * 0.7, H * 0.5
        A = {'road': ry, 'horizon': H * 0.52, 'car': (W * 0.42, ry + H * 0.17, L)}
    else:
        ry, L = H * 0.76, W * 0.62
        A = {'road': ry, 'horizon': H * 0.6, 'car': (W * 0.46, ry + H * 0.105, L)}
    cx, cy, L = A['car']
    A.update({'person_h': L / 2.5, 'driver': (cx, cy - L * 0.285), 'roof': (cx - L * 0.155, cy - L * 0.365),
              'hood': (cx + L * 0.36, cy - L * 0.21)})
    return A


def framings():
    """camera keys: wide (the road and the land), medium (the car and the roadside), close (the car), cabin (the driver's window)"""
    A = layout()
    cx, cy, L = A['car']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.3, cx + L * 0.1, cy - L * 0.3),
            'close': fit(min(2.0, C.W / (L * 1.25)), cx, cy - L * 0.2),
            'cabin': fit(min(4.0, C.W / (L * 0.42)), cx + L * 0.02, cy - L * 0.28)}


def _dist(t, o):
    return o['dist'] if o.get('dist') is not None else t * o.get('speed', SPEED)


def _h(i, k=0):
    """a steady number 0..1 for slot i (the same landscape every run)"""
    return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0


def _slots(dist, depth, gap, margin):
    """(i, x) for every slot of a layer on screen: slot i stands at i * gap in the world, and the world slides by dist * depth"""
    off = dist * depth
    i0 = int(math.floor((off - margin) / gap))
    i1 = int(math.ceil((off + C.W + margin) / gap))
    return [(i, i * gap - off) for i in range(i0, i1 + 1)]


def _night(dial):
    return C.smooth(C.clamp((dial - 0.35) / 0.55))


def signs(t, **o):
    """the blank faces [(x, y, w, h)] of the roadside signs on screen at second t, left to right, for the film's words"""
    A = layout()
    ph = A['person_h']
    out = []
    for i, x in _slots(_dist(t, o), 1.0, ph * 9.0, ph * 2):
        if i % 2 == 0:
            r = ph * 0.3
            cy = A['road'] - ph * 0.12 - ph * 1.75 + r
            out.append((x - r * 1.45, cy - r * 0.45, r * 2.9, r * 0.9))
    return out


def back(ctx, t, dial=0.0, **o):
    """the sky, far land, the row of houses and trees, the verge with lamps and signs, the road, traffic, the car"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = _night(d)
    dusk = C.smooth(C.clamp(d / 0.5)) * (1 - n)
    place = o.get('place', 'country')
    dist = _dist(t, o)
    ry, hz, ph = A['road'], A['horizon'], A['person_h']
    sky = C.mixc(C.mixc(tone('sky'), C.mixc(s.accent, s.primary, 0.25), 0.45 * dusk), C.mixc(tone('night'), s.ink, 0.45), n)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, sky)
        ctx.set_source(C.lgrad(0, hz - H * 0.35, 0, hz, [(0, C.alpha(s.accent, 0.0)), (1, C.alpha(C.mixc(s.accent, s.paper, 0.4), 0.6 * dusk + 0.15 * (1 - n)))]))
        ctx.rectangle(-300, hz - H * 0.35, W + 600, H * 0.35); ctx.fill()
        # the sun sinks as the day goes, the moon and stars come out
        sx = W * 0.72
        sy = hz - H * 0.36 + H * 0.4 * C.smooth(C.clamp(d / 0.6))
        C.circle(ctx, sx, sy, H * 0.06, C.alpha(C.mixc(s.paper, s.accent, 0.3 + 0.5 * dusk), 1 - n))
        r = C.rnd(5)
        for i in range(40):
            C.circle(ctx, r.random() * W, r.random() * hz * 0.9, r.uniform(1.5, 3.5), C.alpha(s.paper, n * (0.5 + 0.5 * C.wob(t, 0.4, i))))
        C.circle(ctx, W * 0.2, H * 0.14, H * 0.045, C.alpha(s.paper, n))
        C.circle(ctx, W * 0.2 + H * 0.02, H * 0.13, H * 0.04, C.alpha(sky, n))
    amb.clouds(ctx, t, n=4, seed=8, col=C.mixc(s.paper, sky, 0.2 + 0.5 * n), y=(H * 0.05, hz * 0.6), size=(H * 0.08, H * 0.16))
    land = C.mixc(C.mixc(tone('plant'), s.ink, 0.1), C.mixc(tone('night'), s.ink, 0.3), 0.7 * n)
    with C.bleed():
        # far: hills or a skyline, barely moving
        far = C.mixc(sky, C.mixc(land, s.primary, 0.3), 0.45)
        if place == 'city':
            ctx.save(); ctx.translate(-(dist * 0.04) % (H * 3.0), 0)
            B.skyline(ctx, -200, W + H * 3.2, hz + H * 0.05, H * 0.36, seed=3, col=C.mixc(sky, s.ink, 0.3), lit=n, t=t)
            ctx.restore()
        else:
            for i, x in _slots(dist, 0.04, H * 0.9, H * 1.2):
                hh = H * (0.14 + 0.16 * _h(i))
                ctx.new_path(); ctx.move_to(x - H * 0.9, hz + H * 0.06)
                ctx.curve_to(x - H * 0.4, hz + H * 0.06 - hh * 0.2, x - H * 0.3, hz + H * 0.06 - hh, x, hz + H * 0.06 - hh)
                ctx.curve_to(x + H * 0.3, hz + H * 0.06 - hh, x + H * 0.4, hz + H * 0.06 - hh * 0.2, x + H * 0.9, hz + H * 0.06)
                ctx.close_path(); C.fill(ctx, C.mixc(far, sky, 0.25 * _h(i, 2)))
        # the land between the horizon and the road
        C.rect(ctx, -300, hz + H * 0.04, W + 600, ry - hz, land)
        C.rect(ctx, -300, hz + H * 0.04, W + 600, H * 0.012, C.alpha(s.paper, 0.1))
        # middle: houses, blocks and trees on the land, at a third of the speed
        base = hz + H * 0.1
        mh = ph * 0.9
        for i, x in _slots(dist, 0.3, mh * 3.4, mh * 4):
            k = _h(i, 1)
            pick = {'country': ('tree', 'pine', 'house', 'tree', 'none', 'pine'), 'town': ('house', 'tree', 'shop', 'house', 'apartment', 'tree'),
                    'city': ('apartment', 'tower', 'shop', 'apartment', 'tree', 'tower')}[place][int(k * 6) % 6]
            if pick == 'tree':
                B.tree(ctx, x, base, mh * (1.5 + 0.6 * _h(i, 3)), 'round', t=t, seed=i, shadow=False)
                B.tree(ctx, x + mh * 1.3, base, mh * (1.1 + 0.5 * _h(i, 4)), 'round', col=C.mixc(tone('plant'), s.ink, 0.12), t=t, seed=i + 1, shadow=False)
            elif pick == 'pine':
                for q in range(3):
                    B.tree(ctx, x + q * mh * 0.8, base, mh * (1.5 + 0.7 * _h(i, q)), 'pine', t=t, seed=i + q, shadow=False)
            elif pick == 'house':
                B.house(ctx, x, base, mh * 3.0, col=('paper', 'soft', 'accent')[i % 3], roof=('primary', 'secondary', 'muted')[i % 3],
                        door=('accent', 'primary', 'paper')[i % 3], lit=n, flip=i % 2 == 0, t=t + i, shadow=False)
            elif pick == 'shop':
                B.shop(ctx, x, base, mh * 2.6, col=('soft', 'paper')[i % 2], awning=('primary', 'secondary', 'accent')[i % 3], person_h=mh, lit=n, t=t, shadow=False)
            elif pick == 'apartment':
                B.apartment(ctx, x, base, mh * 2.6, mh * (3.4 + 1.6 * _h(i, 5)), col=('soft', 'accent', 'paper')[i % 3], floors=4, cols=4, lit=n, seed=i, t=t, shadow=False)
            elif pick == 'tower':
                B.tower(ctx, x, base, mh * 2.0, mh * (5.0 + 2.0 * _h(i, 6)), col=('primary', 'secondary')[i % 2], lit=n, seed=i, t=t, shadow=False)
        # the far verge: a strip of grass, then lamps, signs and trees standing beside the road, never on it
        vy = ry - ph * 0.12
        C.rect(ctx, -300, vy - ph * 0.1, W + 600, ph * 0.25, C.mixc(land, s.paper, 0.08))
        for i, x in _slots(dist, 1.0, ph * 4.5, ph * 3):
            if i % 4 == 0:
                B.road_sign(ctx, x, vy, ph * 1.75, 'board', fill='secondary', rim='secondary', size=ph * 0.3, shadow=False)
            elif i % 2 == 1:
                B.street_lamp(ctx, x, vy, ph * 2.3, lit=n, t=t + i, arm=1, shadow=False)
            else:
                B.tree(ctx, x, vy, ph * (0.5 if place != 'country' else 1.9), 'bush' if place != 'country' else 'round', t=t, seed=i, shadow=False)
        # the road, two lanes, its dashes running with the distance
        rh = (A['car'][1] - ry) * 1.16
        R = B.road(ctx, ry, rh, scroll=dist, kerb=False)
        C.rect(ctx, -300, ry, W + 600, rh, C.alpha(s.ink, 0.3 * n))
        C.rect(ctx, -300, ry, W + 600, ph * 0.03, C.alpha(s.paper, 0.6))
        C.rect(ctx, -300, ry + rh - ph * 0.03, W + 600, ph * 0.03, C.alpha(s.paper, 0.6))
        C.rect(ctx, -300, ry + rh, W + 600, H - ry - rh + 300, C.mixc(land, s.ink, 0.12))
        # traffic the other way in the far lane: more of it as the day goes on, each car fading in, never popping
        cx, cy, L = A['car']
        fy = ry + rh * 0.36
        gap = L * 1.7
        for i, x in _slots(dist * 1.0 + t * 380, 1.0, gap, L * 1.5):
            a = C.smooth(C.clamp((d - 0.15 - 0.75 * (int(_h(i, 7) * 10) + 0.5) / 10) * 40))
            if a > 0.01:
                kind = vehicles.KINDS[i % 5]
                col = ('secondary', 'soft', 'paper', 'accent', 'muted')[i % 5]
                C.group(ctx, lambda x=x, kind=kind, col=col, i=i: vehicles.car(ctx, x, fy, L * 0.86, kind, col, roll=dist + t * 380, facing=-1, lights=n, shadow=False), a)
    # the car: the wheels keep the road, the body rides the bumps
    if o.get('car', True):
        moving = C.clamp(abs(C.velocity(lambda tt: _dist(tt, o), t)) / 200) if o.get('dist') is not None else 1.0
        lift = L * 0.006 * moving * (C.noise1(dist / (L * 0.9), 3) + 1)
        vehicles.car(ctx, cx, cy, L, o.get('car_kind', 'hatch'), o.get('car_col', 'primary'), roll=dist, facing=1,
                     driver=o.get('driver', True), lights=n, lift=lift, pitch=0.004 * moving * C.noise1(dist / (L * 1.3), 9))


def front(ctx, t, dial=0.0, **o):
    """the near verge: grass along the bottom and bushes and posts that pass close to the camera, fastest of all"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    n = _night(C.clamp(dial))
    dist = _dist(t, o)
    ph = A['person_h']
    land = C.mixc(C.mixc(tone('plant'), s.ink, 0.22), C.mixc(tone('night'), s.ink, 0.4), 0.7 * n)
    with C.bleed():
        for i, x in _slots(dist, 1.7, ph * 5.5, ph * 3):
            if i % 3 == 0:
                C.rect(ctx, x - ph * 0.05, H - ph * 0.85, ph * 0.1, ph * 0.9, C.mixc(s.paper, s.ink, 0.15 + 0.4 * n), ph * 0.02)
                C.rect(ctx, x - ph * 0.05, H - ph * 0.78, ph * 0.1, ph * 0.12, C.mixc(tone('alarm'), s.ink, 0.3 * n))
            else:
                ctx.save(); ctx.translate(x, H + ph * 0.12)
                for dx, dy, r in ((-0.5, -0.3, 0.42), (0.45, -0.28, 0.4), (0, -0.5, 0.56)):
                    C.circle(ctx, dx * ph * 0.9, dy * ph * 0.9, r * ph * 0.9, C.mixc(land, s.ink, 0.1 if dx else 0.0))
                ctx.restore()
