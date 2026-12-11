"""City street: a downtown avenue from across the road, with shops, a tower, a bus stop, a crossing and passing traffic.

The film puts people on `walker`, `wait` and `seat` (feet or hips, on the pavement), words on `sign` and `poster`
(boxes), goods in `window` (box). dial 0: a quiet morning, a few cars. dial 1: the evening rush, night, lit windows,
both lanes full. Traffic keeps right: the near lane runs to the right, the far lane to the left. Options: light
('green', 'amber', 'red', 'flash'), traffic (0..1), bus (None or 0..2: 1 is standing at the stop; its doors are on the far side, at the kerb), riders.
Anchors: walker, wait, seat, sign, window, poster, light, crossing, lobby, road (y of the kerb), person_h.
"""
import math
from motionkit import core as C, look, amb, vehicles, buildings as B, props as P
from motionkit.scenes import tone, fit, landscape

STANDINS = {'walker': 'stand', 'wait': 'stand'}
SHEET = {'medium': {'bus': 0.88, 'riders': True}}      # the sheet shows the film's bus on its way to the stop


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ph, gy = H * 0.165, H * 0.6
        xs = {'apt': W * 0.115, 'shop': W * 0.36, 'tower': W * 0.615, 'shop2': W * 0.875, 'stop': W * 0.62, 'lamp': W * 0.235,
              'tree': W * 0.755, 'tree2': W * 1.02, 'cross': W * 0.105, 'walker': W * 0.3, 'bin': W * 0.47, 'light': W * 0.105 + H * 0.265}
    else:
        ph, gy = H * 0.115, H * 0.6
        xs = {'apt': -W * 0.12, 'shop': W * 0.4, 'tower': W * 1.0, 'shop2': W * 1.7, 'stop': W * 0.7, 'lamp': W * 0.6,
              'tree': W * 0.98, 'tree2': W * 1.5, 'cross': W * 0.3, 'walker': W * 0.27, 'bin': W * 0.15, 'light': W * 0.05}
    pave = ph * 0.42
    ry = gy + pave
    rh = min(H - ry, ph * 2.3)
    A = {'person_h': ph, 'ground': gy, 'road': ry, 'walker': (xs['walker'], gy + pave * 0.55),
         'crossing': (xs['cross'], gy + pave * 0.7), '_': {'x': xs, 'pave': pave, 'rh': rh, 'far': ry + rh * 0.36, 'near': ry + rh * 0.86}}
    sw = ph * 2.7
    x0 = xs['shop'] - sw / 2
    A['sign'] = (x0 + sw * 0.08, gy - ph * 1.92, sw * 0.84, ph * 0.3)
    A['window'] = (x0 + sw * 0.07, gy - ph * 0.98, sw * 0.5, ph * 0.72)
    sh = ph * 1.35
    A['wait'] = (xs['stop'] - sh * 0.95, gy + pave * 0.5)
    A['seat'] = (xs['stop'], gy + pave * 0.3 - sh * 0.3)
    A['poster'] = (xs['stop'] + sh * 0.45, gy - sh * 0.7, sh * 0.3, sh * 0.5)
    A['light'] = (xs['light'], gy - ph * 1.9)
    A['lobby'] = (xs['tower'], gy)
    return A


def framings():
    """camera keys: wide (the avenue), medium (the shop and the bus stop), close (the shopfront), stop (the bus shelter)"""
    A = layout()
    xs, ph, gy = A['_']['x'], A['person_h'], A['ground']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.35, (xs['shop'] + xs['stop']) / 2, gy - ph * 0.5),
            'close': fit(1.9 if landscape() else 1.5, xs['shop'], gy - ph * 0.75),
            'stop': fit(2.0 if landscape() else 1.5, xs['stop'], gy - ph * 0.45)}


def _night(dial):
    return C.smooth(C.clamp((dial - 0.3) / 0.6))


def _h(i, k=0):
    return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0


def back(ctx, t, dial=0.0, **o):
    """the sky, the far skyline, the row of buildings, the pavement with its lamp, trees, shelter and crossing, the road"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = _night(d)
    dusk = C.smooth(C.clamp(d / 0.45)) * (1 - n)
    xs, ph, gy, ry = A['_']['x'], A['person_h'], A['ground'], A['road']
    pave, rh = A['_']['pave'], A['_']['rh']
    sky = C.mixc(C.mixc(tone('sky'), C.mixc(s.accent, s.primary, 0.25), 0.45 * dusk), C.mixc(tone('night'), s.ink, 0.45), n)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, sky)
        ctx.set_source(C.lgrad(0, gy - H * 0.5, 0, gy, [(0, C.alpha(s.accent, 0.0)), (1, C.alpha(C.mixc(s.accent, s.paper, 0.4), 0.55 * dusk + 0.12 * (1 - n)))]))
        ctx.rectangle(-300, gy - H * 0.5, W + 600, H * 0.5); ctx.fill()
        r = C.rnd(4)
        for i in range(36):
            C.circle(ctx, r.random() * W, r.random() * gy * 0.7, r.uniform(1.5, 3.2), C.alpha(s.paper, n * (0.5 + 0.5 * C.wob(t, 0.4, i))))
    amb.clouds(ctx, t, n=4, seed=3, col=C.mixc(s.paper, sky, 0.2 + 0.5 * n), y=(H * 0.04, gy * 0.45), size=(H * 0.07, H * 0.14))
    with C.bleed():
        B.skyline(ctx, -200, W + 200, gy, ph * 4.6, seed=5, col=C.mixc(sky, C.mixc(s.primary, s.ink, 0.5), 0.3), lit=n, t=t)
        B.skyline(ctx, -200, W + 200, gy, ph * 3.3, seed=9, col=C.mixc(sky, C.mixc(s.primary, s.ink, 0.5), 0.5), lit=n, t=t)
    # the row, drawn from the outside in so the shop's awning sits over its neighbours' edges
    B.tower(ctx, xs['tower'], gy, ph * 2.5, ph * 5.2 if landscape() else ph * 4.6, col='primary', lit=n, seed=4, t=t, shadow=False)
    B.apartment(ctx, xs['apt'], gy, ph * 2.6, ph * 3.9, col='accent', floors=4, cols=4, lit=n, seed=2, t=t, shadow=False)
    B.shop(ctx, xs['shop2'], gy, ph * 2.5, col='paper', awning='secondary', person_h=ph, lit=n, t=t, shadow=False)
    B.shop(ctx, xs['shop'], gy, ph * 2.7, col='soft', awning='primary', person_h=ph, lit=n, t=t, shadow=False)
    # the pavement and the road with its crossing
    with C.bleed():
        C.rect(ctx, -300, gy, W + 600, pave + 4, C.mixc(C.mixc(tone('floor'), s.paper, 0.3), s.ink, 0.4 * n))
        for i in range(-2, int(W / (ph * 0.9)) + 3):
            C.rect(ctx, i * ph * 0.9, gy, ph * 0.012, pave, C.alpha(s.ink, 0.1))
    B.road(ctx, ry, rh, scroll=0.0, kerb=True, crossing=xs['cross'])
    with C.bleed():
        C.rect(ctx, -300, ry, W + 600, rh, C.alpha(s.ink, 0.3 * n))
        C.rect(ctx, -300, ry + rh, W + 600, H - ry - rh + 300, C.mixc(C.mixc(tone('floor'), s.paper, 0.3), s.ink, 0.25 + 0.4 * n))
    B.tree(ctx, xs['tree'], gy + pave * 0.15, ph * 1.9, 'round', t=t, seed=2)
    B.tree(ctx, xs['tree2'], gy + pave * 0.15, ph * 1.7, 'round', t=t, seed=5)
    B.street_lamp(ctx, xs['lamp'], gy + pave * 0.25, ph * 2.5, lit=n, t=t, arm=1)
    B.bus_stop(ctx, xs['stop'], gy + pave * 0.3, ph * 1.35, col='primary', lit=n, t=t)
    P.bin(ctx, xs['bin'], gy + pave * 0.3, ph * 0.5)
    B.traffic_light(ctx, xs['light'], gy + pave * 0.75, ph * 2.0, state=o.get('light', 'green'), t=t)


def _lane(ctx, t, d, n, y, L, facing, speed, k, amount, big):
    """one lane of passing traffic: each vehicle keeps its slot and fades in as the dial passes its own threshold"""
    W = C.W
    gap = L * 1.55
    off = t * speed * facing
    i0 = int(math.floor((off - gap * 2) / gap))
    i1 = int(math.ceil((off + W + gap * 2) / gap))
    for i in range(i0, i1 + 1):
        x = i * gap - off
        a = C.smooth(C.clamp((d * 0.85 + 0.2 - (int(_h(i, k) * 10) + 0.5) / 10) * 40)) * amount
        if a <= 0.01:
            continue
        pick = int(_h(i, k + 3) * 10)
        col = ('secondary', 'soft', 'paper', 'accent', 'muted', 'primary')[int(_h(i, k + 5) * 6) % 6]

        def one(x=x, pick=pick, col=col):
            if pick == 0:
                a_ = vehicles.motorbike(ctx, x, y, L * 0.5, col, roll=t * speed, facing=facing, lights=n, box=True, shadow=False)
                vehicles.rider(ctx, a_, L * 0.5, 'accent', facing=facing)
            elif pick == 2 and big:
                vehicles.truck(ctx, x, y, L * 1.45, col, roll=t * speed, facing=facing, lights=n, shadow=False)
            else:
                vehicles.car(ctx, x, y, L, vehicles.KINDS[pick % 5], col, roll=t * speed, facing=facing, lights=n, shadow=False)
        C.group(ctx, one, a)


def front(ctx, t, dial=0.0, **o):
    """the traffic: the far lane running left (or the film's bus at the stop), then the near lane running right"""
    A = layout()
    d = C.clamp(dial)
    n = _night(d)
    ph, xs = A['person_h'], A['_']['x']
    L = ph * 2.5
    amount = o.get('traffic', 1.0)
    bus = o.get('bus')
    with C.bleed():
        if bus is None:
            _lane(ctx, t, d, n, A['_']['far'], L * 0.94, -1, 300.0, 1, amount, False)
        else:
            BL = ph * 5.2
            bx = xs['stop'] + (1 - bus) * (C.W + BL)
            vehicles.bus(ctx, bx, A['_']['far'], BL, 'secondary', roll=bx, facing=-1, lights=n, riders=o.get('riders'), shadow=False, side='street')
        _lane(ctx, t, d, n, A['_']['near'], L * 1.12, 1, 380.0, 2, amount, True)
