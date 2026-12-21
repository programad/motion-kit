"""Junction from above: a crossroads seen from the sky, the lights taking turns, four blocks of roofs around it.

The east-west road flows while the north-south one waits, then they swap. Every lane is real traffic (vehicles.Lane):
cars, buses, trucks, motorbikes and bicycles queue behind the line on red, close up without touching, pull away in
turn on green (the start runs back along the queue), stop on amber only if they can, and never stop inside the box;
traffic keeps right. The film marks roof_1..4 (boxes, clockwise from the top left), stands on corner_1..4 and points
at `box`. dial 0: a quiet morning, a car or two at each light. dial 1: the evening rush at night, every arm queued back
past the edge of the frame (the junction at its limit). The dial sets how much traffic comes, in five steps (0, .25,
.5, .75, 1; a quick cross-fade between two steps if a film turns it).
Anchors: box, corner_1..4, roof_1..4 (boxes), person_h. Options: cycle (seconds for both turns, default 7),
cars=False, green ('ew' or 'ns' holds one road green; default they take turns).
"""
import math
from motionkit import core as C, look, vehicles
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {}
COLS = ('primary', 'accent', 'paper', 'secondary', 'soft', 'muted')


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    L = min(W, H) * 0.105                                  # a car's length: everything is sized from it
    lane = L * 0.8
    rw = lane * 2                                          # a road: one lane each way
    cz = L * 0.5                                           # the zebra's depth
    pv = L * 0.45                                          # the pavement's width
    cx, cy = W / 2, H / 2
    A = {'box': (cx, cy), 'person_h': L * 0.45}
    q = rw / 2 + pv
    for i, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        A[f'corner_{i + 1}'] = (cx + sx * (rw / 2 + pv * 0.5), cy + sy * (rw / 2 + pv * 0.5))
        x0, x1 = sorted((cx + sx * q, cx + sx * (W / 2 + 80)))
        y0, y1 = sorted((cy + sy * q, cy + sy * (H / 2 + 80)))
        vx0, vx1, vy0, vy1 = max(x0, 0) + L * 0.3, min(x1, W) - L * 0.3, max(y0, 0) + L * 0.3, min(y1, H) - L * 0.3
        A[f'roof_{i + 1}'] = (vx0, vy0, vx1 - vx0, vy1 - vy0)
        A.setdefault('_', {})[f'block_{i}'] = (x0, y0, x1 - x0, y1 - y0)
    A['_'].update({'L': L, 'lane': lane, 'rw': rw, 'cz': cz, 'pv': pv})
    return A


def framings():
    """camera keys: wide (the whole junction), close (the box where the roads cross), arm (the queue on the west arm)"""
    A = layout()
    G = A['_']
    cx, cy = A['box']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(min(2.2, min(C.W, C.H) / (G['rw'] * 2.6)), cx, cy),
            'arm': fit(2.0, cx - G['rw'] * 0.5 - G['L'] * 2.4, cy + G['lane'] * 0.2)}


def signals(t, **o):
    """the lights at second t: (ew, ns), each 'green', 'amber' or 'red', and how far each road's traffic has gone (in turns)"""
    T = o.get('cycle', 7.0)
    hold = o.get('green')
    if hold in ('ew', 'ns'):
        go = t / (T * 0.5)
        return (('green', 'red'), (go, 0.0)) if hold == 'ew' else (('red', 'green'), (0.0, go))
    n, u = divmod(t, T)
    h = T / 2
    out, gone = [], []
    for k in (0, 1):
        v = u - k * h
        move = C.inout(C.clamp(v / (h * 0.86)))            # a turn: pull away, cross, brake at the next line
        gone.append(n + (move if v >= 0 else 0.0) if k == 0 else n + (move if v >= 0 else 0.0))
        out.append('green' if 0 <= v < h * 0.72 else 'amber' if h * 0.72 <= v < h * 0.86 else 'red')
    return tuple(out), tuple(gone)


LEVELS = 5                                                   # the dial's steps of traffic
_LANES = {}


def lanes(level, **o):
    """the four lanes' traffic at one step of the dial (0..LEVELS-1): [(vehicles.Lane, place)] where place(s) ->
    (x, y, heading) on screen; worked out once per screen size and options"""
    A = layout()
    G = A['_']
    key = (level, C.W, C.H, o.get('cycle', 7.0), o.get('green'))
    if key in _LANES:
        return _LANES[key]
    L, lane, rw, cz, pv = G['L'], G['lane'], G['rw'], G['cz'], G['pv']
    cx, cy = A['box']
    stop = rw / 2 + pv * 0.4 + cz
    T = o.get('cycle', 7.0)
    per_cycle = 1.1 + 3.4 * level / (LEVELS - 1)                # vehicles a lane brings in each turn of the lights
    out = []
    for li, (k, sg, off) in enumerate(((0, 1, cy + lane / 2), (0, -1, cy - lane / 2), (1, 1, cx - lane / 2), (1, -1, cx + lane / 2))):
        far = (C.W if k == 0 else C.H) / 2 + L * 3.0             # each lane comes in and leaves past the frame
        fl = vehicles.fleet(f'junction-{li}-{level}', per_cycle / T, -60.0, 900.0, L)
        for f in fl:
            f['v0'] = L * 2.9 * f['v0k']
        ln = vehicles.Lane(2 * far, far - stop, far + stop, lambda t, k=k: signals(t, **o)[0][k], fl, v0=L * 2.9,
                           acc=L * 2.4, dec=L * 3.4, gap=L * 0.2, headway=0.45, react=0.4, t0=-60.0)

        def place(s, k=k, sg=sg, off=off, far=far):
            q = s - far
            if k == 0:
                return (cx + sg * q, off, 0.0 if sg > 0 else math.pi)
            return (off, cy + sg * q, math.pi / 2 if sg > 0 else -math.pi / 2)
        out.append((ln, place))
    vehicles.link([ln for ln, _ in out], {0: (2, 3), 1: (2, 3), 2: (0, 1), 3: (0, 1)})   # the two roads give way in the box
    _LANES[key] = out
    return out


def traffic(t, dial=0.0, **o):
    """every vehicle on the road at second t: [(alpha, fleet entry with 's', 'v', 'a', x, y, heading)]; between two
    steps of the dial both are given, faded"""
    x = C.clamp(dial) * (LEVELS - 1)
    lo = min(int(math.floor(x)), LEVELS - 2)
    w = C.smooth(C.clamp((x - lo - 0.4) / 0.2))
    out = []
    for level, a in ((lo, 1 - w), (lo + 1, w)):
        if a <= 0.004:
            continue
        for ln, place in lanes(level, **o):
            for v in reversed(ln.at(t)):                           # from the back of the queue to the front
                px, py, hd = place(v['s'] - v['len'] / 2)
                out.append((a, dict(v, x=px, y=py, heading=hd, stop=ln.stop)))
    return out


def _roof(ctx, i, box, n, t):
    """one block from above: the pavement, then roofs with their own things"""
    s = look.S()
    G = layout()['_']
    L = G['L']
    x, y, w, h = box
    night = C.mixc(tone('night'), s.ink, 0.35)
    pave = C.mixc(C.mixc(tone('floor'), s.paper, 0.55), night, 0.5 * n)
    C.rect(ctx, x - G['pv'], y - G['pv'], w + 2 * G['pv'], h + 2 * G['pv'], pave, L * 0.18)
    r = C.rnd(40 + i)
    kinds = (('roofs', 'garden'), ('roofs', 'roofs'), ('park', 'roofs'), ('roofs', 'garden'))[i]
    horiz = w >= h
    parts = [(x, y, w / 2 - L * 0.08, h), (x + w / 2 + L * 0.08, y, w / 2 - L * 0.08, h)] if horiz else [(x, y, w, h / 2 - L * 0.08), (x, y + h / 2 + L * 0.08, w, h / 2 - L * 0.08)]
    if i in (1, 2):
        parts.reverse()
    for (bx, by, bw, bh), kind in zip(parts, kinds):
        if kind == 'garden':                                  # a small park: grass, a path, round trees
            C.rect(ctx, bx, by, bw, bh, C.mixc(C.mixc(tone('plant'), s.paper, 0.25), night, 0.55 * n), L * 0.12)
            C.rect(ctx, bx + bw * 0.46, by, bw * 0.08, bh, C.alpha(pave, 0.8))
            for q in range(7):
                tx_, ty_ = bx + bw * r.uniform(0.1, 0.9), by + bh * r.uniform(0.1, 0.9)
                if abs(tx_ - (bx + bw * 0.5)) < bw * 0.1:
                    continue
                rr = L * r.uniform(0.2, 0.32) * (1 + 0.03 * math.sin(t * 0.45 + q))
                C.circle(ctx, tx_ + L * 0.05, ty_ + L * 0.07, rr, C.alpha(s.ink, 0.16))
                C.circle(ctx, tx_, ty_, rr, C.mixc(C.mixc(tone('plant'), s.ink, 0.12 + 0.08 * (q % 3)), night, 0.5 * n))
                C.circle(ctx, tx_ - rr * 0.25, ty_ - rr * 0.25, rr * 0.5, C.alpha(s.paper, 0.12 * (1 - n)))
        elif kind == 'park':                                  # a car park: bays and a few parked cars
            C.rect(ctx, bx, by, bw, bh, C.mixc(C.mixc(tone('floor'), s.ink, 0.1), night, 0.5 * n), L * 0.08)
            bay = L * 0.62
            k = 0
            xx = bx + bay * 0.5
            while xx < bx + bw - bay * 0.4:
                for row, yy in enumerate((by + bh * 0.27, by + bh * 0.73)):
                    C.rect(ctx, xx - bay / 2 - 1.5, yy - L * 0.6, 3, L * 1.2, C.alpha(s.paper, 0.45))
                    if (k * 7 + row * 3) % 5 < 3 and bh > L * 3:
                        vehicles.car_top(ctx, xx, yy, L * 0.92, COLS[(k + row * 2) % len(COLS)], heading=math.pi / 2 * (1 if row else -1), kind=('hatch', 'sedan', 'van')[k % 3])
                    k += 1
                xx += bay
        else:                                                 # roofs: two or three buildings with units and skylights
            m = 2 if max(bw, bh) < L * 5 else 3
            for q in range(m):
                if bw >= bh:
                    rx, ry, rw_, rh = bx + q * bw / m + L * 0.06, by + L * 0.06, bw / m - L * 0.12, bh - L * 0.12
                else:
                    rx, ry, rw_, rh = bx + L * 0.06, by + q * bh / m + L * 0.06, bw - L * 0.12, bh / m - L * 0.12
                col = C.mixc(C.mixc((s.soft, s.paper, s.muted, s.primary)[(i + q) % 4], tone('floor'), 0.55), night, 0.5 * n)
                C.rect(ctx, rx + L * 0.1, ry + L * 0.13, rw_, rh, C.alpha(s.ink, 0.2), L * 0.05)
                look.block(ctx, lambda rx=rx, ry=ry, rw_=rw_, rh=rh: C.rrect(ctx, rx, ry, rw_, rh, L * 0.05), col, shadow=False)
                C.rect(ctx, rx + L * 0.1, ry + L * 0.1, rw_ - L * 0.2, rh - L * 0.2, C.mixc(col, s.paper, 0.1), L * 0.03)
                ux, uy = rx + rw_ * r.uniform(0.2, 0.55), ry + rh * r.uniform(0.2, 0.55)
                C.rect(ctx, ux, uy, L * 0.5, L * 0.36, C.mixc(tone('metal'), night, 0.4 * n), L * 0.04)       # a roof unit and its fan
                fx_, fy_ = ux + L * 0.16, uy + L * 0.18
                C.circle(ctx, fx_, fy_, L * 0.11, C.mixc(s.ink, s.muted, 0.4))
                for b in range(3):
                    a = t * 3.0 + b * C.TAU / 3 + q
                    C.line(ctx, [(fx_, fy_), (fx_ + math.cos(a) * L * 0.09, fy_ + math.sin(a) * L * 0.09)], C.alpha(s.paper, 0.7), L * 0.025)
                if rw_ > L * 1.4 and rh > L * 1.4:
                    sx_, sy_ = rx + rw_ * 0.62, ry + rh * 0.66
                    lit = C.mixc(C.mixc(tone('sky'), s.primary, 0.35), C.mixc(s.paper, s.accent, 0.5), n if (i + q) % 2 else n * 0.3)
                    C.rect(ctx, sx_, sy_, L * 0.5, L * 0.34, lit, L * 0.03)                                  # a skylight, lit at night
                    C.rect(ctx, sx_ + L * 0.24, sy_, L * 0.02, L * 0.34, C.alpha(s.ink, 0.3))
                    if (i + q) % 2:
                        glow(ctx, sx_ + L * 0.25, sy_ + L * 0.17, L * 0.7, C.mixc(s.paper, s.accent, 0.5), 0.35 * n)


def back(ctx, t, dial=0.0, **o):
    """the asphalt, the lane marks and zebras, the four blocks, the cars taking turns, the signals"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.4) / 0.5))
    L, lane, rw, cz, pv = G['L'], G['lane'], G['rw'], G['cz'], G['pv']
    cx, cy = A['box']
    night = C.mixc(tone('night'), s.ink, 0.35)
    road = C.mixc(C.mixc(tone('floor'), s.ink, 0.35), night, 0.45 * n)
    mark = C.alpha(C.mixc(s.paper, road, 0.25 + 0.2 * n), 0.9)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, road)
    stop = rw / 2 + pv * 0.4 + cz                               # the stop line's distance from the middle
    for k in (0, 1):                                            # the marks of each road: 0 east-west, 1 north-south
        ctx.save(); ctx.translate(cx, cy)
        if k:
            ctx.rotate(math.pi / 2)
        far = max(W, H)
        for sg in (-1, 1):
            q = stop + L * 0.3
            while q < far:                                      # the dashed middle line
                C.rect(ctx, sg * q - (L * 0.5 if sg < 0 else 0), -L * 0.025, L * 0.5, L * 0.05, mark)
                q += L * 1.0
            zx = sg * (rw / 2 + pv * 0.4) - (cz if sg < 0 else 0)
            for j in range(6):                                  # the zebra
                C.rect(ctx, zx, -rw / 2 + rw * (j + 0.2) / 6, cz, rw / 6 * 0.6, mark)
            C.rect(ctx, sg * stop - (L * 0.07 if sg > 0 else 0), 0 if sg < 0 else -rw / 2, L * 0.07, rw / 2, mark)      # the stop line, on the arriving lane
        ctx.restore()
    for i in range(4):
        _roof(ctx, i, G[f'block_{i}'], n, t)
    # the traffic: every lane queues at its light (vehicles.Lane); the beams first, under everything on the road
    if o.get('cars', True):
        cars = [(a, v) for a, v in traffic(t, d, **o) if -L * 3 < v['x'] < W + L * 3 and -L * 3 < v['y'] < H + L * 3]
        for a, v in cars:
            if n > 0.01:
                C.group(ctx, lambda v=v: vehicles.top_beams(ctx, v, v['x'], v['y'], v['heading'], n), a)
        for a, v in cars:
            brake = max(C.clamp(1 - (v['v'] - 1) / (L * 0.4)), C.clamp((-v['a'] / L - 0.4) / 0.4))
            C.group(ctx, lambda v=v, brake=brake: vehicles.draw_top(ctx, v, v['x'], v['y'], v['heading'], n, brake, beams=False), a)
    # a signal on each arm, on the pavement by its stop line
    lamp = {'green': tone('ok'), 'amber': s.accent, 'red': tone('alarm')}
    turning = [signals(t - 0.04 * j, **o)[0] for j in range(6)]    # one lamp dies as the next lights: a fifth of a second
    for k, sg in ((0, 1), (0, -1), (1, 1), (1, -1)):
        cols = [lamp[q[k]] for q in turning]
        on = tuple(sum(c[j] for c in cols) / len(cols) for j in range(4))
        along, side = -sg * (stop + L * 0.02), sg * (rw / 2 + pv * 0.55)
        x, y = (cx + along, cy + side) if k == 0 else (cx - side, cy + along)
        C.circle(ctx, x + L * 0.03, y + L * 0.04, L * 0.15, C.alpha(s.ink, 0.25))
        look.block(ctx, lambda x=x, y=y: C.rrect(ctx, x - L * 0.15, y - L * 0.15, L * 0.3, L * 0.3, L * 0.08), C.mixc(s.ink, s.muted, 0.25), shadow=False)
        C.circle(ctx, x, y, L * 0.09, on)
        glow(ctx, x, y, L * (0.35 + 0.35 * n), on, 0.55 + 0.3 * n)
    if n > 0.01:                                               # street lamps pool light on the corners
        for i in range(1, 5):
            x, y = A[f'corner_{i}']
            glow(ctx, x, y, L * 1.8, C.mixc(s.paper, s.accent, 0.4), 0.3 * n)


def front(ctx, t, dial=0.0, **o):
    """nothing is above the street but the film's own marks"""
    return None
