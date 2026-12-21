"""Timeline ribbon: a ribbon of years winding through open country from long ago (far, small) to now (near), with
pinned events, a marker that travels it and landmarks that grow newer along the way.

The film writes into each pin's blank card (`card_1` .. `card_n`, boxes) and on the sign at the end (`now_card`);
its narrator stands on `guide` (feet, on the near rise, person_h). dial 0: first light, the route only a dotted
trace, the marker at the start. Going up: the ribbon draws on behind the marker, each pin rises and its card opens as
the marker reaches it, the sun climbs and the land wakes; at 1 the marker is at the sign and its pennant is lit.
`events` (4 to 8, default EVENTS) sets how many pins: pass the same number to layout(), framings(), back() and
front(). `at(i, events)` is the dial that rests the marker on pin i with its card open; `on(i, events)` is a camera
key on that pin and card; `along(u, events)` is any point of the ribbon. 16:9 runs left to right in two rows of cards;
9:16 comes down the screen with cards on alternate sides.
Anchors: card_i, pin_i (the pin's head), marker (at layout's dial), start, now, now_card, guide, person_h, horizon.
Options: marker=False (the film's own traveller rides `marker`), cards=False (the film draws its own cards).
"""
import math
from motionkit import core as C, look, amb, buildings as B
from motionkit.scenes import tone, fit, landscape, glow

EVENTS = 5
STANDINS = {'guide': 'stand'}
_KINDS = ('stones', 'mill', 'house', 'city')        # the landmarks, oldest first
_PINS = ('accent', 'secondary', 'soft', 'paper')


def _n(events):
    """the number of pins: `events` held to 4 .. 8"""
    return max(4, min(8, int(events)))


def _us(n):
    """where the n pins stand along the ribbon, as shares of its length"""
    return [0.09 + 0.75 * i / (n - 1) for i in range(n)]


def along(u, events=EVENTS):
    """the point of the ribbon at share u (0 the start .. 1 now): (x, y, k); k is the size of things there, small far away"""
    W, H = C.W, C.H
    if landscape():
        return (W * (0.05 + 0.79 * u), H * (0.6 + 0.15 * u + 0.045 * math.sin(C.TAU * (1.05 * u + 0.08))), 0.62 + 0.38 * u)
    n = _n(events)
    v = (u - 0.09) / 0.75 * (n - 1)                             # the ribbon swings to the card's side at every pin
    amp = 0.055 * min(1.0, 5 / n) * (0.6 + 0.4 * C.clamp(u))
    return (W * (0.5 - amp * math.cos(math.pi * v)), H * (0.255 + 0.6 * u), 0.6 + 0.4 * u)


def at(i, events=EVENTS):
    """the dial that rests the marker on pin i (1 .. events) with the pin up and its card open"""
    return _us(_n(events))[i - 1] + 0.012


def _pin_h():
    """how tall a pin stands at the near end"""
    return (C.H * 0.1) if landscape() else (C.H * 0.058)


def _rw():
    """half the ribbon's width at the near end"""
    return (C.H * 0.026) if landscape() else (C.W * 0.023)


def layout(events=EVENTS, dial=0.0):
    """anchors for this screen size, for `events` pins; `marker` is where the marker is at `dial`"""
    W, H = C.W, C.H
    n = _n(events)
    us = _us(n)
    land = landscape()
    mx, my, mk = along(C.clamp(dial), n)
    nx, ny, _ = along(1.0, n)
    A = {'events': n, 'horizon': H * (0.47 if land else 0.21), 'start': along(0.0, n)[:2], 'now': (nx, ny), 'marker': (mx, my),
         'person_h': H * (0.3 if land else 0.16), 'guide': (W * 0.94, H * 0.905) if land else (W * 0.2, H * 0.955)}
    if land:
        gap = W * 0.79 * 0.75 / (n - 1)
        cw = min(W * 0.172, 2 * gap * 0.84)
        ch = cw * 0.37
        A['now_card'] = (nx + W * 0.03 - W * 0.1, ny - H * 0.205, W * 0.1, H * 0.075)
        post = A['now_card'][0] + W * 0.1 + H * 0.008
    else:
        gap = H * 0.6 * 0.75 / (n - 1)
        cw, ch = W * 0.365, min(H * 0.085, 2 * gap * 0.45)
        A['now_card'] = (min(nx + W * 0.075, W * 0.7), ny - H * 0.062, W * 0.27, H * 0.05)
        post = A['now_card'][0] - W * 0.008
    for i, u in enumerate(us):
        x, y, k = along(u, n)
        hy = y - _pin_h() * k
        A[f'pin_{i + 1}'] = (x, hy)
        if land:
            A[f'card_{i + 1}'] = (C.clamp(x - cw / 2, W * 0.015, W * 0.985 - cw), H * 0.05 + (i % 2) * (ch + H * 0.03), cw, ch)
        else:
            A[f'card_{i + 1}'] = (W * 0.035 if i % 2 == 0 else W * 0.965 - cw, hy - ch / 2, cw, ch)
    A['_'] = {'us': us, 'gap': gap, 'post': post}
    return A


def on(i, events=EVENTS):
    """a camera key (zoom, x, y) on pin i (1 .. events) and its card"""
    A = layout(events)
    px, py = A[f'pin_{i}']
    cx, cy, cw, ch = A[f'card_{i}']
    if landscape():
        base = py + _pin_h() * 1.1
        return fit(min(C.H / ((base - cy) * 1.12), C.W / (cw * 1.9), 2.4), px, (cy + base) / 2)
    x0, x1 = min(cx, px) - C.W * 0.05, max(cx + cw, px) + C.W * 0.1
    return fit(C.W / ((x1 - x0) * 1.06), (x0 + x1) / 2, py + ch * 0.1)


def framings(events=EVENTS):
    """camera keys: wide (the whole way), medium (long ago: the far end), close (the middle pin and its card), insert (now)"""
    W, H = C.W, C.H
    n = _n(events)
    nx, ny, _ = along(1.0, n)
    if landscape():
        return {'wide': (1.0, W / 2, H / 2), 'medium': fit(1.5, W * 0.3, H * 0.44), 'close': on(n // 2 + 1, n),
                'insert': fit(1.9, nx + W * 0.03, ny - H * 0.1)}
    return {'wide': (1.0, W / 2, H / 2), 'medium': fit(1.34, W * 0.5, H * 0.36), 'close': on(n // 2 + 1, n),
            'insert': fit(2.3, nx + W * 0.135, ny + H * 0.01)}


# ---------- the land ----------
def _ridge(ctx, base, amp, seed, col, sharp=0.0):
    """a ridge across the picture filled down past the bottom; sharp 0 = rolling hills, 1 = peaks"""
    W, H = C.W, C.H
    r = C.rnd(seed)
    ph = [r.uniform(0, C.TAU) for _ in range(3)]
    ctx.new_path(); ctx.move_to(-320, H + 400)
    x = -320.0
    while x <= W + 340:
        u = x / max(W, H)
        v = 0.55 * math.sin(u * 5.2 + ph[0]) + 0.3 * math.sin(u * 11.0 + ph[1]) + 0.15 * math.sin(u * 23.0 + ph[2])
        peak = 1 - abs(((u * 3.1 + ph[0]) % 1.0) * 2 - 1)                  # a saw of peaks
        ctx.line_to(x, base - amp * (C.mix(0.5 + 0.5 * v, peak * (0.7 + 0.3 * math.sin(u * 7 + ph[1])), sharp)))
        x += 16
    ctx.line_to(W + 340, H + 400); ctx.close_path()
    C.fill(ctx, col)


def _stones(ctx, x, y, h):
    """standing stones on the ground at (x, y), h tall: two uprights with a lintel, a third stone, one fallen"""
    s = look.S()
    rock = C.mixc(tone('metal'), s.muted, 0.4)
    C.soft_shadow(ctx, x, y, h * 1.0, h * 0.08, 0.2)
    look.block(ctx, lambda: C.rrect(ctx, x + h * 0.52, y - h * 0.62, h * 0.24, h * 0.62, h * 0.07), C.mixc(rock, s.ink, 0.16), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.9, y - h * 0.16, h * 0.42, h * 0.16, h * 0.06), C.mixc(rock, s.ink, 0.1), shadow=False)
    for q in (-0.34, 0.14):
        look.block(ctx, lambda q=q: C.rrect(ctx, x + q * h, y - h * 0.82, h * 0.22, h * 0.82, h * 0.06), rock, shadow=False)
        C.rect(ctx, x + q * h + h * 0.15, y - h * 0.8, h * 0.07, h * 0.78, C.alpha(s.ink, 0.1), h * 0.03)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.44, y - h, h * 0.92, h * 0.2, h * 0.06), C.mixc(rock, s.paper, 0.12), shadow=False)


def _mill(ctx, x, y, h, t):
    """a windmill on the ground at (x, y), h tall to its cap: a tapered tower, a door, four sails turning slowly"""
    s = look.S()
    C.soft_shadow(ctx, x, y, h * 0.36, h * 0.04, 0.2)
    body = [(x - h * 0.2, y), (x - h * 0.12, y - h * 0.8), (x + h * 0.12, y - h * 0.8), (x + h * 0.2, y)]
    look.block(ctx, lambda: C.poly(ctx, body), C.mixc(s.paper, tone('wood'), 0.16), shadow=False)
    C.poly(ctx, [(x + h * 0.03, y), (x + h * 0.02, y - h * 0.8), (x + h * 0.12, y - h * 0.8), (x + h * 0.2, y)]); C.fill(ctx, C.alpha(s.ink, 0.08))
    look.block(ctx, lambda: (ctx.move_to(x - h * 0.15, y - h * 0.8), ctx.curve_to(x - h * 0.13, y - h * 1.0, x + h * 0.13, y - h * 1.0, x + h * 0.15, y - h * 0.8),
                             ctx.close_path()), s.primary, shadow=False)
    C.rect(ctx, x - h * 0.05, y - h * 0.17, h * 0.1, h * 0.17, C.mixc(tone('wood'), s.ink, 0.3), h * 0.05)
    C.rect(ctx, x - h * 0.035, y - h * 0.5, h * 0.07, h * 0.09, C.mixc(s.ink, s.primary, 0.3), h * 0.02)
    hx, hy = x, y - h * 0.82
    with C.at(ctx, hx, hy, rot=t * 0.55):
        for i in range(4):
            with C.at(ctx, 0, 0, rot=i * math.pi / 2):
                C.rect(ctx, -h * 0.012, -h * 0.6, h * 0.024, h * 0.6, C.mixc(tone('wood'), s.ink, 0.35))
                look.block(ctx, lambda: ctx.rectangle(h * 0.012, -h * 0.58, h * 0.13, h * 0.4), C.mixc(s.paper, s.accent, 0.12), shadow=False)
                for j in range(1, 4):
                    C.rect(ctx, h * 0.012, -h * 0.58 + j * h * 0.1, h * 0.13, h * 0.008, C.alpha(s.ink, 0.22))
    C.circle(ctx, hx, hy, h * 0.04, C.mixc(tone('wood'), s.ink, 0.45))


def _city(ctx, x, y, h, t, lit):
    """a few towers on the ground at (x, y), the tallest h high: the newest thing on the way"""
    B.apartment(ctx, x - h * 0.42, y, h * 0.36, h * 0.6, col='soft', floors=4, cols=3, lit=lit, t=t, balconies=False, shadow=False)
    B.tower(ctx, x + h * 0.34, y, h * 0.28, h * 0.76, col='secondary', lit=lit, t=t, mast=False, shadow=False)
    B.tower(ctx, x, y, h * 0.34, h, col='primary', lit=lit, t=t, shadow=True)


def _landmark(ctx, kind, x, y, sz, t, d):
    """one landmark by name on the ground at (x, y); sz is the size of a small house there"""
    if kind == 'stones':
        _stones(ctx, x, y, sz * 0.5)
    elif kind == 'mill':
        _mill(ctx, x, y, sz * 0.82, t)
    elif kind == 'house':
        B.house(ctx, x, y, sz * 0.95, t=t, lit=0.9 * (1 - C.smooth(C.clamp(d * 2.2))))
    else:
        _city(ctx, x, y, sz * 1.9, t, 0.8 * (1 - C.smooth(C.clamp(d * 2.2))))


def _spots(n):
    """the landmarks for n pins: [(kind, share u, side)], each in a gap between two pins, oldest first"""
    us = _us(n)
    gaps = sorted(set(round(j * (n - 2) / 3) for j in range(4)))
    out = []
    for j, g in enumerate(gaps):
        kind = _KINDS[round(j * 3 / max(1, len(gaps) - 1))]
        out.append((kind, (us[g] + us[g + 1]) / 2, g))
    return out


def _ribbon_pts(n, u0, u1, steps=None):
    """the ribbon between two shares as its two edges: ([left], [right], [middle])"""
    steps = steps or max(8, int(130 * (u1 - u0)))
    L, R, M = [], [], []
    wd = _rw()
    for i in range(steps + 1):
        u = u0 + (u1 - u0) * i / steps
        x, y, k = along(u, n)
        xa, ya, _ = along(u - 0.004, n)
        xb, yb, _ = along(u + 0.004, n)
        dx, dy = xb - xa, yb - ya
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        hw = wd * k
        L.append((x + nx * hw, y + ny * hw)); R.append((x - nx * hw, y - ny * hw)); M.append((x, y))
    return L, R, M


def _card(ctx, box, col, k, grow):
    """a pin's blank card: a paper panel with a band of the pin's colour, opening from the point `grow`"""
    if k <= 0.003:
        return
    s = look.S()
    x, y, w, h = box
    with C.at(ctx, grow[0], grow[1], scale=max(k, 0.02)):
        ctx.translate(-grow[0], -grow[1])
        look.block(ctx, lambda: C.rrect(ctx, x, y, w, h, min(s.radius, h * 0.16)), 'paper')
        with C.clip(ctx, lambda: C.rrect(ctx, x, y, w, h, min(s.radius, h * 0.16))):
            C.rect(ctx, x, y, w, h * 0.09, col)
        C.rrect(ctx, x, y, w, h, min(s.radius, h * 0.16)); C.stroke(ctx, C.alpha(s.ink, 0.16), max(1.5, h * 0.012))


def back(ctx, t, dial=0.0, events=EVENTS, **o):
    """the sky of the hour, the far range, the open land with its landmarks, the ribbon, its pins and cards, the marker"""
    W, H = C.W, C.H
    s = look.S()
    n = _n(events)
    A = layout(n, dial)
    d = C.clamp(dial)
    D = C.smooth(C.clamp(d * 1.25))                                  # how far the day has come
    land = landscape()
    U = min(W, H)
    hz = A['horizon']
    us = A['_']['us']
    night = C.mixc(tone('night'), s.primary, 0.28)
    top = C.mixc(night, C.mixc(tone('sky'), s.primary, 0.14), D)
    low = C.mixc(C.mixc(s.accent, s.paper, 0.4), C.mixc(tone('sky'), s.paper, 0.6), D)
    with C.bleed():
        ctx.set_source(C.lgrad(0, 0, 0, hz, [(0, top), (1, low)]))
        ctx.rectangle(-400, -400, W + 800, H + 800); ctx.fill()
        r = C.rnd(4)                                                 # the last stars
        for i in range(46):
            a = (1 - D) * (0.45 + 0.4 * math.sin(t * r.uniform(0.7, 2.0) + i))
            C.circle(ctx, r.uniform(0, W), r.uniform(0, hz * 0.75), r.uniform(1.2, 2.8), C.alpha(s.paper, max(a, 0.0)))
        # the sun comes up behind the range and climbs as the marker goes
        sx = W * (0.2 + 0.72 * d) if land else W * (0.24 + 0.5 * d)
        sy = hz + U * 0.035 - U * (0.33 if land else 0.2) * C.smooth(d)
        sun = C.mixc(s.accent, s.paper, 0.35 + 0.4 * D)
        glow(ctx, sx, sy, U * 0.42, sun, 0.5 - 0.15 * D + 0.03 * math.sin(t * 0.8))
        C.circle(ctx, sx, sy, U * 0.05, sun)
    amb.clouds(ctx, t, n=4 if land else 3, seed=7, col=C.alpha(C.mixc(s.paper, low, 0.35 * (1 - D) + 0.25 * D), 0.5 + 0.2 * D),
               y=(hz * 0.2, hz * 0.72), size=(U * 0.09, U * 0.16), speed=(5, 13))
    # the far range and the hills under it, hazed toward the sky
    green = C.mixc(tone('plant'), s.paper, 0.1)
    far = C.mixc(C.mixc(s.primary, s.muted, 0.55), low, 0.5)
    with C.bleed():
        _ridge(ctx, hz + U * 0.012, U * 0.16, 3, C.mixc(far, low, 0.3), sharp=1.0)
        _ridge(ctx, hz + U * 0.03, U * 0.1, 8, far, sharp=0.75)
        _ridge(ctx, hz + U * 0.035, U * 0.045, 5, C.mixc(green, low, 0.55))
        ctx.set_source(C.lgrad(0, hz, 0, H, [(0, C.mixc(green, low, 0.42)), (0.5, green), (1, C.mixc(green, s.ink, 0.1))]))
        ctx.rectangle(-400, hz + U * 0.035, W + 800, H); ctx.fill()
        r = C.rnd(12)                                                # fields: soft patches that widen toward the camera
        for i in range(18):
            f = r.random() ** 1.3
            py_ = C.mix(hz + U * 0.06, H * 1.02, f)
            rx = U * r.uniform(0.1, 0.24) * (0.45 + 0.75 * f)
            ctx.new_path(); C.oval(ctx, r.uniform(-0.05, 1.05) * W, py_, rx, rx * r.uniform(0.14, 0.22))
            C.fill(ctx, C.alpha(s.paper if i % 3 else s.ink, 0.07 if i % 3 else 0.05))
        ctx.set_source(C.lgrad(0, hz - U * 0.22, 0, hz + U * 0.04, [(0, C.alpha(night, 0.0)), (1, C.alpha(night, 0.4 * (1 - D)))]))
        ctx.rectangle(-400, hz - U * 0.22, W + 800, H + 800); ctx.fill()                     # first light: the land still dim
        glow(ctx, sx, hz + U * 0.02, U * 0.5, sun, 0.22 * (1 - D))
    # the ribbon: its trace first, then as much of it as the marker has travelled
    L, R, M = _ribbon_pts(n, -0.07, 1.0)
    ctx.new_path()
    for i, p in enumerate(M):
        (ctx.move_to if i == 0 else ctx.line_to)(*p)
    ctx.set_dash([U * 0.014, U * 0.016]); C.stroke(ctx, C.alpha(s.paper, 0.5), U * 0.005); ctx.set_dash([])
    if d > 0.002:
        L, R, M = _ribbon_pts(n, 0.0, d)
        ex, ey, ek = along(d, n)
        hw = _rw() * ek
        ctx.save(); ctx.translate(0, U * 0.006)
        C.poly(ctx, L + R[::-1]); C.fill(ctx, C.alpha(s.ink, 0.2))
        ctx.restore()
        look.block(ctx, lambda: (C.poly(ctx, L + R[::-1]), ctx.new_sub_path(), ctx.arc(ex, ey, hw, 0, C.TAU),
                                 ctx.new_sub_path(), ctx.arc(M[0][0], M[0][1], hw * 0.62 / max(ek, 0.3) * 1.0, 0, C.TAU)), 'primary', shadow=False)
        C.line(ctx, [((a[0] * 3 + b[0]) / 4, (a[1] * 3 + b[1]) / 4) for a, b in zip(L, R)], C.alpha(s.paper, 0.2), max(2.0, hw * 0.16))
        yr = 0.0                                                     # the years: a tick across it, every fifth one long
        j = 0
        while yr < d - 0.004:
            x, y, k = along(yr, n)
            xa, ya, _ = along(yr - 0.004, n); xb, yb, _ = along(yr + 0.004, n)
            ln = math.hypot(xb - xa, yb - ya) or 1.0
            nx_, ny_ = -(yb - ya) / ln, (xb - xa) / ln
            wd = _rw() * k * (0.78 if j % 5 == 0 else 0.4)
            C.line(ctx, [(x - nx_ * wd, y - ny_ * wd), (x + nx_ * wd, y + ny_ * wd)], C.alpha(s.paper, 0.62 if j % 5 == 0 else (0.4 if land else 0.26)), max(1.5, U * 0.003 * k))
            yr += 0.0125; j += 1
    sx0, sy0, sk0 = along(0.0, n)
    look.block(ctx, lambda: ctx.arc(sx0, sy0, U * 0.02 * sk0, 0, C.TAU), 'paper', shadow=False)
    C.circle(ctx, sx0, sy0, U * 0.01 * sk0, s.primary)
    # everything that stands on the land, far things first
    items = []
    if land:
        gapk = min(1.0, A['_']['gap'] / (W * 0.148))
        for kind, u, g in _spots(n):
            x, y, k = along(u, n)
            items.append((y - U * 0.07 * k, 'mark', (kind, x + U * 0.01, y - U * 0.07 * k, U * 0.15 * k * (0.6 + 0.4 * gapk))))
        r = C.rnd(31)
        for i in range(11):                                          # trees, clear of the ribbon, the cards and the sign
            u = r.uniform(-0.05, 1.12)
            x, y, k = along(min(u, 1.0), n)
            x = W * (0.05 + 0.79 * u)
            up = i % 3 != 0
            ty_ = y - U * r.uniform(0.085, 0.13) * k if up else y + U * r.uniform(0.09, 0.2) * k
            hh = U * r.uniform(0.07, 0.11) * k
            if x > W * (0.72 if up else 0.7) or (up and any(abs(x - m[2][1]) < U * 0.2 * k for m in items)):
                continue                                             # not behind a landmark
            items.append((ty_, 'tree', (x, ty_, hh, ('pine', 'round', 'pine', 'bush')[i % 4], i)))
    else:
        ch = A['card_1'][3]
        room = max(H * 0.03, 2 * A['_']['gap'] - ch - H * 0.026)     # between two cards on one side: a landmark's slot
        marks = {g: kind for kind, u, g in _spots(n)}
        for j in range(n - 1):
            side = 1 if j % 2 == 0 else -1                           # across the ribbon from this pin's card
            k = along(us[j], n)[2]
            gy = A[f'pin_{j + 2}'][1] - ch / 2 - H * 0.014
            cx_ = W * (0.5 + side * 0.27)
            rj = C.rnd(40 + j)
            if j in marks:
                items.append((gy, 'mark', (marks[j], cx_, gy, min(U * 0.2, room / 2.05) * (0.62 + 0.38 * k))))
                items.append((gy - 2, 'tree', (W * (0.5 + side * 0.43), gy - room * 0.1, min(room * 0.5, U * 0.1 * k), ('pine', 'round')[j % 2], j)))
            else:
                for q in range(2):
                    tx = cx_ + W * (rj.uniform(-0.15, -0.04) if q == 0 else rj.uniform(0.03, 0.15))
                    items.append((gy + q, 'tree', (tx, gy - room * rj.uniform(0.0, 0.22), min(room * rj.uniform(0.5, 0.78), U * 0.12 * k),
                                                   ('round', 'pine', 'bush')[(j + q) % 3], j * 3 + q)))
    for i, u in enumerate(us):
        x, y, k = along(u, n)
        items.append((y, 'pin', (i, u, x, y, k)))
    nx, ny, _ = along(1.0, n)
    items.append((ny + 1, 'sign', None))
    if o.get('marker', True):
        mx, my, mk = along(d, n)
        items.append((my + 0.5, 'marker', (mx, my, mk)))
    ph_ = _pin_h()
    for _, what, v in sorted(items, key=lambda q: q[0]):
        if what == 'mark':
            _landmark(ctx, v[0], v[1], v[2], v[3], t, d)
        elif what == 'tree':
            B.tree(ctx, v[0], v[1], v[2], kind=v[3], col=C.mixc(tone('plant'), s.ink, 0.12 + 0.1 * (v[4] % 3)), t=t, seed=v[4])
        elif what == 'pin':
            i, u, x, y, k = v
            up = C.out_back(C.smooth(C.lin(d, u - 0.1, u - 0.015)), 2.4)
            if up > 0.003:
                col = s.col(_PINS[i % len(_PINS)])
                hh = ph_ * k * up
                C.soft_shadow(ctx, x, y, U * 0.022 * k * min(up, 1), U * 0.006 * k, 0.3)
                C.line(ctx, [(x, y), (x, y - hh)], C.mixc(s.ink, tone('metal'), 0.25), max(2.5, U * 0.006 * k))
                look.block(ctx, lambda x=x, y=y, hh=hh, k=k, up=up: ctx.arc(x, y - hh, U * 0.02 * k * min(up, 1.1), 0, C.TAU), col, shadow=False)
                C.circle(ctx, x, y - hh, U * 0.008 * k * min(up, 1.1), s.paper if _PINS[i % len(_PINS)] != 'paper' else s.primary)
        elif what == 'sign':
            _sign(ctx, A, t, d)
        else:
            _marker(ctx, v[0], v[1], v[2], t, U)
    # the cards: a thin leader from each pin's head, then the card opening from it
    if o.get('cards', True):
        for i, u in enumerate(us):
            box = A[f'card_{i + 1}']
            hx, hy = A[f'pin_{i + 1}']
            lk = C.smooth(C.lin(d, u - 0.085, u - 0.025))
            ck = C.out_back(C.smooth(C.lin(d, u - 0.09, u + 0.011)), 1.2)      # (opened in less of the dial, it is a pop)
            col = s.col(_PINS[i % len(_PINS)])
            if land:
                tip = (box[0] + box[2] / 2 if abs(box[0] + box[2] / 2 - hx) < 2 else C.clamp(hx, box[0] + box[2] * 0.2, box[0] + box[2] * 0.8), box[1] + box[3])
            else:
                tip = (box[0] + box[2] if i % 2 == 0 else box[0], hy)
            if lk > 0.003:
                ex_, ey_ = C.mix(hx, tip[0], lk), C.mix(hy, tip[1], lk)
                C.line(ctx, [(hx, hy), (ex_, ey_)], C.alpha(s.paper, 0.85), max(2.0, U * 0.0035))
            _card(ctx, box, col if _PINS[i % len(_PINS)] != 'paper' else s.primary, ck, tip)
            if ck > 0:
                C.circle(ctx, tip[0], tip[1], U * 0.006 * C.clamp(ck), s.paper)
    # the near rise where the narrator stands
    gx, gy = A['guide']
    near = C.mixc(C.mixc(green, s.ink, 0.3), night, 0.3 * (1 - D))
    with C.bleed():
        sd = 1 if land else -1                                       # the rise runs out of the frame on the guide's side
        far_x = W + 400 if land else -400
        ctx.new_path(); ctx.move_to(gx - sd * U * 0.36, H + 400)
        ctx.curve_to(gx - sd * U * 0.24, gy + U * 0.03, gx - sd * U * 0.12, gy - U * 0.004, gx, gy - U * 0.004)
        ctx.curve_to(gx + sd * U * 0.1, gy - U * 0.004, gx + sd * U * 0.2, gy + U * 0.02, far_x, gy + U * 0.05)
        ctx.line_to(far_x, H + 400); ctx.close_path(); C.fill(ctx, near)


def _sign(ctx, A, t, d):
    """the sign at the end of the ribbon: a post with a blank board and a pennant that lights when the marker arrives"""
    s = look.S()
    U = min(C.W, C.H)
    nx, ny = A['now']
    bx, by, bw, bh = A['now_card']
    k = C.smooth(C.lin(d, 0.94, 1.0))
    px_ = A['_']['post']
    top = by - U * 0.05
    metal = C.mixc(s.ink, tone('metal'), 0.3)
    C.soft_shadow(ctx, px_, ny, U * 0.05, U * 0.008, 0.28)
    C.rect(ctx, px_ - U * 0.005, top, U * 0.01, ny - top, metal, U * 0.004)
    wave = [(px_ + U * 0.006 + U * 0.075 * q / 6, top + U * 0.006 + U * 0.006 * math.sin(t * 3.2 - q * 0.9) * (q / 6)) for q in range(7)]
    low = [(x, y + U * 0.034 * (1 - 0.75 * i / 6)) for i, (x, y) in enumerate(wave)]
    look.block(ctx, lambda: C.poly(ctx, wave + low[::-1]), C.mixc(C.mixc(s.accent, s.muted, 0.45), s.accent, k), shadow=False)
    if k > 0.01:
        glow(ctx, px_ + U * 0.04, top + U * 0.02, U * 0.2, s.accent, 0.4 * k * (0.8 + 0.2 * math.sin(t * 2.4)))
    look.block(ctx, lambda: C.rrect(ctx, bx, by, bw, bh, min(s.radius, bh * 0.16)), 'paper')
    with C.clip(ctx, lambda: C.rrect(ctx, bx, by, bw, bh, min(s.radius, bh * 0.16))):
        C.rect(ctx, bx, by, bw, bh * 0.1, C.mixc(C.mixc(s.accent, s.muted, 0.45), s.accent, k))
    ex, ey = nx, ny                                                   # the ring at the end of the road
    ctx.new_path(); C.oval(ctx, ex, ey, U * 0.034, U * 0.012); C.stroke(ctx, C.alpha(s.paper, 0.75), U * 0.005)
    for q in range(2):
        u = ((t * 0.5 + q * 0.5) % 1.0)
        ctx.new_path(); C.oval(ctx, ex, ey, U * 0.034 * (1 + 1.6 * u), U * 0.012 * (1 + 1.6 * u))
        C.stroke(ctx, C.alpha(s.accent, 0.7 * k * (1 - u)), U * 0.005)


def _marker(ctx, x, y, k, t, U):
    """the marker riding the ribbon at (x, y): a drop of the accent colour hovering over its own ring"""
    s = look.S()
    r = U * 0.024 * k
    bob = U * 0.004 * math.sin(t * 2.6) * k
    hy = y - r * 2.9 + bob
    for q in range(2):                                                # its rings widen on the ribbon
        u = ((t * 0.7 + q * 0.5) % 1.0)
        ctx.new_path(); C.oval(ctx, x, y, r * (0.6 + 1.6 * u), r * 0.36 * (0.6 + 1.6 * u))
        C.stroke(ctx, C.alpha(s.paper, 0.75 * (1 - u)), max(2.0, r * 0.14))
    glow(ctx, x, hy, r * 3.4, s.accent, 0.4)
    look.block(ctx, lambda: (ctx.move_to(x, y - r * 0.5 + bob), ctx.curve_to(x - r * 0.5, hy + r * 1.1, x - r * 1.05, hy + r * 0.75, x - r, hy),
                             ctx.arc(x, hy, r, math.pi, 0), ctx.curve_to(x + r * 1.05, hy + r * 0.75, x + r * 0.5, hy + r * 1.1, x, y - r * 0.5 + bob),
                             ctx.close_path()), 'accent', shadow=False)
    C.circle(ctx, x, hy, r * 0.42, s.paper)


def front(ctx, t, dial=0.0, events=EVENTS, **o):
    """the near edge: grass on the rise, tall grass and a few flowers in the corner, seeds on the air"""
    W, H = C.W, C.H
    s = look.S()
    A = layout(_n(events))
    D = C.smooth(C.clamp(C.clamp(dial) * 1.25))
    U = min(W, H)
    gx, gy = A['guide']
    night = C.mixc(tone('night'), s.primary, 0.28)
    blade = C.mixc(C.mixc(C.mixc(tone('plant'), s.paper, 0.1), s.ink, 0.34), night, 0.3 * (1 - D))
    land = landscape()
    if land:
        amb.grass(ctx, t, gx - U * 0.2, W + 40, gy + U * 0.03, n=30, h=(U * 0.022, U * 0.05), seed=3, col=blade, lw=U * 0.0045)
    else:
        amb.grass(ctx, t, -40, gx + U * 0.2, gy + U * 0.03, n=30, h=(U * 0.022, U * 0.05), seed=3, col=blade, lw=U * 0.0045)
    x1 = W * (0.26 if land else 0.42)
    g0, g1 = (-40, x1) if land else (W - x1, W + 40)                    # the far corner from the guide
    with C.bleed():
        amb.grass(ctx, t, g0, g1, H + U * 0.012, n=34, h=(U * 0.05, U * 0.13), seed=9, col=blade, lw=U * 0.005)
        r = C.rnd(14)
        for i in range(6):                                              # flowers nodding among it
            fx = r.uniform(0.01, 0.9) * x1
            fx = fx if land else W - fx
            fh = U * r.uniform(0.09, 0.16)
            lean = 0.1 * C.noise1(t * 0.5 - fx / 600, 9) + r.uniform(-0.08, 0.08)
            tx, ty = fx + math.sin(lean) * fh, H + U * 0.012 - math.cos(lean) * fh
            ctx.new_path(); ctx.move_to(fx, H + U * 0.012); ctx.curve_to(fx, H - fh * 0.5, tx, ty + fh * 0.3, tx, ty)
            C.stroke(ctx, blade, U * 0.004)
            col = C.mixc(s.col(('accent', 'paper', 'soft')[i % 3]), night, 0.3 * (1 - D))
            look.block(ctx, lambda tx=tx, ty=ty: ctx.arc(tx, ty, U * 0.012, 0, C.TAU), col, shadow=False)
            C.circle(ctx, tx, ty, U * 0.0045, C.mixc(s.accent if i % 3 else s.primary, s.ink, 0.2))
        amb.grass(ctx, t, g0 if land else W - x1 * 0.8, x1 * 0.8 if land else g1, H + U * 0.012, n=18, h=(U * 0.03, U * 0.07), seed=21, col=C.mixc(blade, s.ink, 0.2), lw=U * 0.006)
    amb.specks(ctx, t, n=14, seed=5, col='paper', box=(0, A['horizon'], W, H - A['horizon']), size=(1.5, 4.0), speed=(6, 16), alpha=(0.2, 0.55))
