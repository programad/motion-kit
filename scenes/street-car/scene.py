"""Street and car: a quiet residential street seen from across the road, with a home, a neighbour and a parked car.

The film puts people on `walker` or `visitor` (feet, on the pavement) and things on the car (`roof`, `hood`). dial 0:
a calm afternoon. dial 1: dusk and a traffic jam, a queue of car roofs fills the near lane with brake lights on, the
lamp and the windows come on. Anchors: car (x, y, length), roof, hood, driver, walker, visitor, door (box), lamp,
road (y of the kerb), person_h. Options: car=False (the film draws its own vehicle on `car`), car_kind, car_col,
car_layer='back' (the parked car goes behind the cast instead of in front), door (0..1 opens the home's door).
"""
import math
from motionkit import core as C, look, amb, vehicles, buildings as B
from motionkit.scenes import tone, fit, landscape

STANDINS = {'walker': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        ph = H * 0.2
        gy = H * 0.64                                        # where the houses meet the pavement
        A = {'person_h': ph, 'ground': gy, 'road': gy + H * 0.08, 'home': (W * 0.27, gy, ph * 3.3),
             'next': (W * 0.8, gy, ph * 3.0), 'car': (W * 0.68, gy + H * 0.14, ph * 2.5), 'lamp': (W * 0.5, gy + H * 0.02),
             'walker': (W * 0.44, gy + H * 0.05), 'tree': (W * 0.585, gy)}
    else:
        ph = H * 0.15
        gy = H * 0.56
        A = {'person_h': ph, 'ground': gy, 'road': gy + H * 0.06, 'home': (W * 0.42, gy, ph * 3.3),
             'next': (W * 1.4, gy, ph * 3.0), 'car': (W * 0.56, gy + H * 0.11, ph * 2.5), 'lamp': (W * 0.93, gy + H * 0.012),
             'walker': (W * 0.14, gy + H * 0.035), 'tree': (W * 0.99, gy)}
    hx, hy, hw = A['home']
    dw, dh = hw * 0.17, hw * 0.33
    dx = hx + hw * 0.2 - dw / 2
    A['door'] = (dx, hy - dh, dw, dh)
    A['visitor'] = (dx + dw / 2, hy + (A['walker'][1] - hy) * 0.5)
    cx, cy, L = A['car']
    A['roof'] = (cx - L * 0.155, cy - L * 0.365)
    A['hood'] = (cx + L * 0.36, cy - L * 0.21)
    A['driver'] = (cx, cy - L * 0.285)
    return A


def framings():
    """camera keys: wide (the street), medium (the home and the car), close (the car), door (the home's front door)"""
    A = layout()
    cx, cy, L = A['car']
    dx, dy, dw, dh = A['door']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.25, (cx + A['home'][0]) / 2, A['ground'] - A['person_h'] * 0.35),
            'close': fit(1.7 if landscape() else 1.35, cx, cy - L * 0.22),
            'door': fit(1.9, dx + dw / 2, dy + dh * 0.45)}


def _dusk(dial):
    return C.smooth(C.clamp(dial * 1.15))


def _car(ctx, t, dial, o):
    A = layout()
    cx, cy, L = A['car']
    if o.get('car', True):
        vehicles.car(ctx, cx, cy, L, o.get('car_kind', 'hatch'), o.get('car_col', 'primary'), driver=None,
                     lights=0.0, brake=0.0)


def back(ctx, t, dial=0.0, **o):
    """the sky with drifting clouds, far roofs, the home and its neighbour, a tree, the pavement and the lamp"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = _dusk(dial)
    gy = A['ground']
    sky0 = tone('sky')
    sky = C.mixc(C.mixc(sky0, C.mixc(s.primary, s.soft, 0.5), 0.6 * d), s.ink, 0.3 * d)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, gy + 320, sky)
        ctx.set_source(C.lgrad(0, gy - H * 0.4, 0, gy, [(0, C.alpha(s.accent, 0.0)), (1, C.alpha(C.mixc(s.accent, s.paper, 0.3), 0.55 * d))]))
        ctx.rectangle(-300, gy - H * 0.4, W + 600, H * 0.4); ctx.fill()
    amb.clouds(ctx, t, n=4, seed=3, col=C.mixc(s.paper, sky, 0.25 + 0.3 * d), y=(H * 0.06, H * 0.28), size=(H * 0.1, H * 0.2))
    B.skyline(ctx, -200, W + 200, gy, A['person_h'] * 1.9, seed=6, col=C.mixc(sky, s.ink, 0.22), lit=d * 0.9, frac=0.3, t=t, gap=0.3)
    with C.bleed():
        nx, ny, nw = A['next']
        B.house(ctx, nx, ny, nw, col='soft', roof='secondary', door='primary', lit=d, flip=True, t=t + 3, shadow=False)
        B.fence(ctx, -200, W + 200, gy, A['person_h'] * 0.42, col=C.mixc(s.paper, s.muted, 0.15))
        B.tree(ctx, *A['tree'], A['person_h'] * 2.1, 'round', t=t, seed=2, shadow=False)
        hx, hy, hw = A['home']
        B.house(ctx, hx, hy, hw, col='paper', roof='primary', door='accent', lit=d, door_open=o.get('door', 0.0), t=t, shadow=False)
        B.tree(ctx, hx - hw * 0.62, gy, A['person_h'] * 0.5, 'bush', t=t, seed=5, shadow=False)
        # the pavement, with its slabs, down to the kerb
        ry = A['road']
        pave = C.mixc(C.mixc(tone('floor'), s.paper, 0.3), s.ink, 0.3 * d)
        C.rect(ctx, -300, gy, W + 600, ry - gy + 4, pave)
        for k in range(-2, 30):
            x0 = k * A['person_h'] * 0.55
            C.line(ctx, [(x0, gy), (x0 - (ry - gy) * 0.25, ry)], C.alpha(s.ink, 0.07), 3)
        C.rect(ctx, -300, gy, W + 600, 5, C.alpha(s.ink, 0.12))
    B.street_lamp(ctx, *A['lamp'], A['person_h'] * 2.1, lit=d, t=t, arm=-1)
    if o.get('car_layer') == 'back':
        with C.bleed():
            B.road(ctx, A['road'], H - A['road'] + 300, scroll=0, dashes=False)
        _car(ctx, t, dial, o)


def front(ctx, t, dial=0.0, **o):
    """the road with the parked car at the kerb, and with the dial a queue of car roofs along the near lane"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = _dusk(dial)
    ry = A['road']
    if o.get('car_layer') != 'back':
        with C.bleed():
            B.road(ctx, ry, H - ry + 300, scroll=0, dashes=False)
            C.rect(ctx, -300, ry, W + 600, H - ry + 300, C.alpha(s.ink, 0.25 * d))
        _car(ctx, t, dial, o)
    # the centre line, between the parked car and the near lane
    cx, cy, L = A['car']
    ly = cy + (H - cy) * 0.36
    with C.bleed():
        dl = L * 0.3
        for k in range(-1, int(W / (dl * 1.8)) + 2):
            C.rect(ctx, k * dl * 1.8, ly, dl, L * 0.018, C.alpha(s.paper, 0.7), 3)
        # the jam: cars queue nose to tail in the near lane, creeping, stopping, brake lights breathing
        j = C.smooth(C.clamp((dial - 0.15) / 0.7))
        if j > 0.01:
            jl = L * 1.25
            jy = H + jl * 0.2
            kinds = ('suv', 'sedan', 'van', 'hatch', 'pickup', 'sedan')
            cols = ('secondary', 'soft', 'paper', 'accent', 'muted', 'primary')
            n = int(W / (jl * 1.12)) + 3
            creep = (t * 26 + 14 * math.sin(t * 0.7)) % (jl * 1.12)       # stop and go, never a loop you can see
            for k in range(n):
                x = W + jl - (k + 1) * jl * 1.12 * 1.0 + creep
                arrive = C.out_cubic(C.clamp(j * 1.6 - k * 0.12))
                x = x - (1 - arrive) * (W + jl * 2) * 0.0 + (1 - arrive) * (-(W * 1.2 + jl * 2))
                br = 0.5 + 0.5 * math.sin(t * 0.7 + k * 0.9)
                vehicles.car(ctx, x, jy, jl, kinds[k % 6], cols[k % 6], roll=creep, driver=True, brake=d * br, shadow=False)
