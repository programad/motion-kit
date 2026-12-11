"""Vehicles drawn in the film's look: cars from the side, the front and the rear, a bus, a truck, a motorbike, a bicycle.

    from motionkit import vehicles
    A = vehicles.car(ctx, x, y, 620, kind='hatch', col='primary', roll=dist, facing=1)     # side view, on the ground at y
    vehicles.car_front(ctx, x, y, 420, kind='suv', lights=1.0)                             # nose to the camera
    vehicles.car_rear(ctx, x, y, 420, brake=1.0)                                           # driving away

    python -m motionkit.vehicles --sheet out/vehicles.png        # every vehicle, every view, in the default brand

x, y is the point on the ground under the middle of the vehicle; the size is its length (side) or its width (front,
rear) in pixels. Every function returns anchors (the roof, the hood, the driver's head, a blank panel or plate) so the
film places its cast and its words by name. A vehicle writes no words of its own.

The same car in every view: `kind` and `col` carry over, and the driver sits on the left of the car (`drive='left'`):
far side when the nose points right, screen right from the front, screen left from the rear. Wheels turn with `roll`
(the distance travelled, in pixels) and stay on the ground; `lift` and `pitch` move only the body on its springs.
"""
import math
from . import core as C
from . import look

KINDS = ('hatch', 'sedan', 'suv', 'pickup', 'van')

# side view, in units of the car's length: u from -0.5 (tail) to 0.5 (nose), v up from the ground
_SIDE = {
    'hatch': dict(
        body=[(-0.5, .065), (-0.5, .205), (-0.465, .235), (-0.37, .365), (0.06, .365), (0.235, .225), (0.455, .195),
              (0.5, .15), (0.5, .065)],
        glass=[[(-0.43, .237), (-0.355, .34), (-0.165, .34), (-0.165, .237)],
               [(-0.135, .237), (-0.135, .34), (0.045, .34), (0.18, .237)]],
        seams=[(-0.15, .235), (0.2, .225)], wheels=(-0.31, 0.3), rw=.082, belt=.235, driver=(0.0, .285), light=.172),
    'sedan': dict(
        body=[(-0.5, .065), (-0.5, .195), (-0.47, .22), (-0.335, .228), (-0.235, .35), (0.05, .35), (0.2, .222),
              (0.455, .195), (0.5, .15), (0.5, .065)],
        glass=[[(-0.3, .234), (-0.225, .328), (-0.105, .328), (-0.105, .234)],
               [(-0.078, .234), (-0.078, .328), (0.035, .328), (0.15, .234)]],
        seams=[(-0.31, .228), (-0.092, .232), (0.165, .225)], wheels=(-0.3, 0.31), rw=.08, belt=.232,
        driver=(0.01, .278), light=.172),
    'suv': dict(
        body=[(-0.5, .085), (-0.5, .25), (-0.485, .40), (-0.445, .428), (0.08, .428), (0.24, .268), (0.465, .238),
              (0.5, .19), (0.5, .085)],
        glass=[[(-0.452, .275), (-0.445, .392), (-0.305, .392), (-0.305, .275)],
               [(-0.278, .275), (-0.278, .392), (-0.11, .392), (-0.11, .275)],
               [(-0.083, .275), (-0.083, .392), (0.06, .392), (0.18, .275)]],
        seams=[(-0.292, .27), (-0.097, .27), (0.2, .262)], wheels=(-0.31, 0.31), rw=.096, belt=.272,
        driver=(0.02, .33), light=.21),
    'pickup': dict(
        body=[(-0.5, .085), (-0.5, .248), (-0.075, .248), (-0.06, .408), (0.13, .408), (0.255, .252), (0.465, .226),
              (0.5, .18), (0.5, .085)],
        glass=[[(-0.04, .262), (-0.036, .376), (0.113, .376), (0.2, .262)]],
        seams=[(-0.068, .248), (0.215, .25)], wheels=(-0.31, 0.32), rw=.093, belt=.258, driver=(0.045, .315),
        light=.2),
    'van': dict(
        body=[(-0.5, .07), (-0.5, .445), (-0.47, .472), (0.22, .472), (0.4, .292), (0.485, .252), (0.5, .17),
              (0.5, .07)],
        glass=[[(0.1, .292), (0.1, .437), (0.212, .437), (0.342, .292)]],
        seams=[(0.085, .46), (0.36, .28)], wheels=(-0.3, 0.33), rw=.086, belt=.288, driver=(0.19, .345),
        light=.2),
}

# front and rear views, in units of the car's width: roof and belt heights, ground clearance, tyre width
_FACE = {
    'hatch': dict(roof=.74, belt=.44, clear=.1, tyre=.13, top=.6),
    'sedan': dict(roof=.72, belt=.43, clear=.1, tyre=.13, top=.6),
    'suv': dict(roof=.9, belt=.52, clear=.15, tyre=.16, top=.68),
    'pickup': dict(roof=.88, belt=.52, clear=.15, tyre=.16, top=.64),
    'van': dict(roof=1.1, belt=.56, clear=.11, tyre=.13, top=.78),
}


def _tone(name):
    from . import scenes
    return scenes.tone(name)


def _rpoly(ctx, pts, r):
    """path: a closed polygon with every corner rounded by r (less where an edge is short)"""
    n = len(pts)
    ctx.new_sub_path()
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1 = math.hypot(p0[0] - p1[0], p0[1] - p1[1]) or 1e-6
        d2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) or 1e-6
        rr = min(r, d1 * 0.45, d2 * 0.45)
        a = (p1[0] + (p0[0] - p1[0]) * rr / d1, p1[1] + (p0[1] - p1[1]) * rr / d1)
        b = (p1[0] + (p2[0] - p1[0]) * rr / d2, p1[1] + (p2[1] - p1[1]) * rr / d2)
        (ctx.move_to if i == 0 else ctx.line_to)(*a)
        ctx.curve_to(a[0] + (p1[0] - a[0]) * 0.6, a[1] + (p1[1] - a[1]) * 0.6,
                     b[0] + (p1[0] - b[0]) * 0.6, b[1] + (p1[1] - b[1]) * 0.6, *b)
    ctx.close_path()


def wheel(ctx, x, y, r, roll=0.0, hub='metal', spokes=5):
    """a wheel centred on (x, y): tyre, rim and spokes that turn with roll (the distance travelled, in pixels)"""
    s = look.S()
    tyre = C.mixc(s.ink, s.muted, 0.18)
    metal = s.col(hub) if hub in s.colors else _tone('metal')
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), tyre, shadow=False)
    C.circle(ctx, x, y, r * 0.62, metal)
    C.circle(ctx, x, y, r * 0.5, C.mixc(metal, s.ink, 0.45))
    a0 = roll / max(r, 1e-3)
    for k in range(spokes):
        a = a0 + k * C.TAU / spokes
        C.line(ctx, [(x + r * 0.12 * math.cos(a), y + r * 0.12 * math.sin(a)),
                     (x + r * 0.54 * math.cos(a), y + r * 0.54 * math.sin(a))], metal, r * 0.13)
    C.circle(ctx, x, y, r * 0.16, metal)
    ctx.new_path(); ctx.arc(x, y, r * 0.86, math.pi * 1.15, math.pi * 1.7)
    C.stroke(ctx, C.alpha(s.paper, 0.16), r * 0.07)


def bust(ctx, x, y, r, col=None):
    """a plain head and shoulders for a seat nobody in the cast takes; x, y = the middle of the head, r its radius"""
    s = look.S()
    col = s.col(col) if col is not None else C.mixc(s.muted, s.ink, 0.35)
    look.block(ctx, lambda: C.rrect(ctx, x - r * 1.5, y + r * 1.05, r * 3.0, r * 3.2, r * 0.9), col, shadow=False, outline=False)
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), col, shadow=False, outline=False)


def _beam(ctx, x, y, dx, length, spread, col, a):
    """a headlight's cone from (x, y) toward dx (+1 right, -1 left), fading out"""
    if a <= 0.01:
        return
    C.poly(ctx, [(x, y - spread * 0.08), (x + dx * length, y - spread * 0.5), (x + dx * length, y + spread * 0.6), (x, y + spread * 0.08)])
    ctx.set_source(C.lgrad(x, 0, x + dx * length, 0, [(0, C.alpha(col, 0.5 * a)), (1, C.alpha(col, 0.0))]))
    ctx.fill()


def _glow(ctx, x, y, r, col, a):
    from . import scenes
    scenes.glow(ctx, x, y, r, col, a)


def car(ctx, x, y, L, kind='hatch', col='primary', roll=0.0, facing=1, driver=True, lights=0.0, brake=0.0, lift=0.0,
        pitch=0.0, drive='left', shadow=True):
    """A car from the side, standing on the ground at (x, y), L its length. kind: hatch, sedan, suv, pickup, van.
    facing 1: nose to the right, -1: to the left. roll turns the wheels (pixels travelled). driver: True a plain bust,
    a function (ctx, x, y, r) for the film's own head, None an empty seat. lights and brake 0..1; lift (pixels) and
    pitch (radians, nose down positive) move the body on its springs. Returns anchors: roof, hood, driver, head_r,
    door, wheels, plate, panel (the blank side of a van or a pickup's bed), top(u) -> the height of the body at u."""
    k = _SIDE[kind]
    s = look.S()
    f = 1 if facing >= 0 else -1
    body_col = s.col(col)
    rw = k['rw'] * L

    def P(u, v):
        return (x + f * u * L, y - v * L)

    wx = [P(u, 0)[0] for u in k['wheels']]
    wy = y - rw
    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.56, L * 0.035, 0.3)
    ctx.save()
    if lift or pitch:                                         # only the body rides the springs; the wheels keep the road
        ctx.translate(x, y - L * 0.15 - lift); ctx.rotate(pitch * f); ctx.translate(-x, -(y - L * 0.15))
    hx, hy = P(0.487, k['light'])
    if lights > 0.01:
        _beam(ctx, hx, hy, f, L * 0.9, L * 0.34, C.mixc(s.paper, s.accent, 0.35), lights)
    body = [P(u, v) for u, v in k['body']]
    look.block(ctx, lambda: _rpoly(ctx, body, L * 0.03), body_col, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, body, L * 0.03)):
        # one colour, shaded: darker toward the sill, a soft light along the shoulder
        ctx.set_source(C.lgrad(0, y - k['belt'] * L, 0, y - 0.06 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.22))]))
        ctx.rectangle(x - L, y - k['belt'] * L, 2 * L, L); ctx.fill()
        C.line(ctx, [P(-0.47, k['belt'] - 0.012), P(0.44, k['belt'] - 0.03)], C.alpha(s.paper, 0.22), L * 0.008)
        for u in k['wheels']:                                 # the wheel arches
            C.circle(ctx, P(u, 0)[0], wy, rw * 1.22, C.mixc(s.ink, body_col, 0.18))
    # the cabin: dark inside, the people, then the glass over them
    du, dv = k['driver']
    head_r = L * 0.034
    dxy = P(du, dv)
    glass = [[P(u, v) for u, v in g] for g in k['glass']]
    inside = C.mixc(s.ink, body_col, 0.22)
    for gi, g in enumerate(glass):
        with C.clip(ctx, lambda g=g: _rpoly(ctx, g, L * 0.012)):
            ctx.paint_with_alpha(0)                           # (keeps the clip's box in the log)
            ctx.new_path(); _rpoly(ctx, g, L * 0.012); C.fill(ctx, inside)
            if gi == len(glass) - 1:
                # the seat back, the wheel ahead of the driver, the driver
                sx_, sy_ = P(du - 0.055, dv - 0.06)
                look.block(ctx, lambda: C.rrect(ctx, sx_ - L * 0.014, sy_ - L * 0.05, L * 0.028, L * 0.13, L * 0.012),
                           C.mixc(inside, s.muted, 0.35), shadow=False, outline=False)
                if driver is True:
                    bust(ctx, dxy[0], dxy[1], head_r)
                elif callable(driver):
                    driver(ctx, dxy[0], dxy[1], head_r)
                C.line(ctx, [P(du + 0.088, dv - 0.075), P(du + 0.062, dv - 0.02)], C.mixc(s.ink, s.muted, 0.3), L * 0.012)
            ctx.new_path(); _rpoly(ctx, g, L * 0.012)
            C.fill(ctx, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2))
            x0 = min(p[0] for p in g); x1 = max(p[0] for p in g); y0 = min(p[1] for p in g); y1 = max(p[1] for p in g)
            C.poly(ctx, [(x0 + (x1 - x0) * 0.18, y1), (x0 + (x1 - x0) * 0.42, y0), (x0 + (x1 - x0) * 0.55, y0), (x0 + (x1 - x0) * 0.31, y1)])
            C.fill(ctx, C.alpha(s.paper, 0.13))
    # seams, handle, mirror
    seam = C.alpha(s.ink, 0.28)
    for u, v in k['seams']:
        C.line(ctx, [P(u, v), P(u, 0.095)], seam, L * 0.004)
    su = k['seams'][-2][0] if len(k['seams']) > 1 else k['seams'][0][0] - 0.2
    door = P((su + k['seams'][-1][0]) / 2, k['belt'] * 0.62)
    hx_, hy_ = P(su + 0.045, k['belt'] - 0.03)
    C.rect(ctx, hx_ - L * 0.016, hy_ - L * 0.004, L * 0.032, L * 0.008, C.alpha(s.ink, 0.4), L * 0.004)
    mx, my = P(k['glass'][-1][-1][0] - 0.005, k['belt'] + 0.012)
    look.block(ctx, lambda: C.rrect(ctx, mx - L * 0.014, my - L * 0.014, L * 0.028, L * 0.024, L * 0.008), C.mixc(body_col, s.ink, 0.25), shadow=False)
    if kind == 'pickup':                                      # the bed's rail and tailgate line
        C.line(ctx, [P(-0.495, .236), P(-0.085, .236)], C.alpha(s.ink, 0.25), L * 0.006)
    # bumpers and lights
    metal = _tone('metal')
    for u0 in (-0.508, 0.468):
        bx, by = P(u0 + 0.02, 0.058)
        look.block(ctx, lambda bx=bx, by=by: C.rrect(ctx, bx - L * 0.024, by - L * 0.036, L * 0.048, L * 0.036, L * 0.012), metal, shadow=False)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    look.block(ctx, lambda: C.rrect(ctx, hx - L * 0.02, hy - L * 0.016, L * 0.032 if f > 0 else L * 0.032, L * 0.032, L * 0.012), lamp, shadow=False)
    tx, ty = P(-0.492, k['light'] + 0.012)
    red = C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake))
    look.block(ctx, lambda: C.rrect(ctx, tx - L * 0.012, ty - L * 0.02, L * 0.026, L * 0.04, L * 0.008), red, shadow=False)
    if lights > 0.01:
        _glow(ctx, hx, hy, L * 0.12, lamp, 0.55 * lights)
    if brake > 0.01:
        _glow(ctx, tx, ty, L * 0.1, _tone('alarm'), 0.6 * brake)
    ctx.restore()
    for wxx in wx:
        wheel(ctx, wxx, wy, rw, roll * f)
    prof = sorted(k['body'][1:-1])

    def top(u):
        """the y of the body's top at u (-0.5 tail .. 0.5 nose), to stand something on the car"""
        u = C.clamp(u, -0.5, 0.5)
        for (u0, v0), (u1, v1) in zip(prof, prof[1:]):
            if u0 <= u <= u1 and u1 > u0:
                return y - (v0 + (v1 - v0) * (u - u0) / (u1 - u0)) * L - lift
        return y - prof[-1][1] * L - lift

    roof_u = sum(u for u, v in k['body'] if v == max(v_ for _, v_ in k['body'])) / max(1, sum(1 for u, v in k['body'] if v == max(v_ for _, v_ in k['body'])))
    A = {'roof': (P(roof_u, 0)[0], top(roof_u)), 'hood': (P(0.36, 0)[0], top(0.36)), 'driver': dxy, 'head_r': head_r,
         'door': door, 'wheels': [(wxx, wy) for wxx in wx], 'wheel_r': rw, 'plate': P(-0.5, 0.12), 'top': top,
         'lamp': (hx, hy), 'tail': (tx, ty)}
    if kind == 'van':
        A['panel'] = (min(P(-0.46, 0)[0], P(0.05, 0)[0]), y - 0.43 * L, 0.51 * L, 0.26 * L)
    if kind == 'pickup':
        A['panel'] = (min(P(-0.49, 0)[0], P(-0.09, 0)[0]), y - 0.248 * L, 0.4 * L, 0.01 * L)
    return A


def _face_body(ctx, x, y, w, k, body_col):
    """the shell shared by the front and the rear view: tyres, lower body, greenhouse. Returns its key heights."""
    s = look.S()
    cl, belt, roof = y - k['clear'] * w, y - k['belt'] * w, y - k['roof'] * w
    tyre = C.mixc(s.ink, s.muted, 0.18)
    for sx in (-1, 1):
        look.block(ctx, lambda sx=sx: C.rrect(ctx, x + sx * w * 0.44 - w * k['tyre'] / 2, y - w * 0.22, w * k['tyre'], w * 0.22, w * 0.035), tyre, shadow=False)
    C.rect(ctx, x - w * 0.4, cl - w * 0.03, w * 0.8, w * 0.07, C.mixc(s.ink, s.muted, 0.1))       # the underside
    tw = w * k['top']
    green = [(x - w * 0.43, belt + w * 0.02), (x - tw / 2, roof), (x + tw / 2, roof), (x + w * 0.43, belt + w * 0.02)]
    look.block(ctx, lambda: _rpoly(ctx, green, w * 0.05), body_col, shadow=False)
    lower = [(x - w * 0.5, cl), (x - w * 0.5, belt + w * 0.05), (x - w * 0.45, belt), (x + w * 0.45, belt), (x + w * 0.5, belt + w * 0.05), (x + w * 0.5, cl)]
    look.block(ctx, lambda: _rpoly(ctx, lower, w * 0.045), body_col, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, lower, w * 0.045)):
        ctx.set_source(C.lgrad(0, belt, 0, cl, [(0, C.alpha(s.paper, 0.1)), (0.35, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.24))]))
        ctx.rectangle(x - w, belt - 2, 2 * w, w); ctx.fill()
    return cl, belt, roof, tw


def _cabin(ctx, x, w, belt, roof, tw, body_col, driver, wheel_side, from_back, inset=0.045):
    """the glass of the front or rear view with what shows through it: headrests, the wheel on the driver's side, the
    driver. wheel_side -1: screen left, 1: screen right. Returns the driver's head centre and radius."""
    s = look.S()
    gy0, gy1 = roof + w * inset, belt - w * 0.012
    g = [(x - w * 0.39, gy1), (x - tw / 2 + w * 0.035, gy0), (x + tw / 2 - w * 0.035, gy0), (x + w * 0.39, gy1)]
    inside = C.mixc(s.ink, body_col, 0.22)
    head_r = w * 0.058
    dx_, dy_ = x + wheel_side * w * 0.19, gy1 - w * 0.115
    with C.clip(ctx, lambda: _rpoly(ctx, g, w * 0.03)):
        ctx.new_path(); _rpoly(ctx, g, w * 0.03); C.fill(ctx, inside)
        seat = C.mixc(inside, s.muted, 0.35)
        for sx in (-1, 1):                                    # two seats with headrests
            look.block(ctx, lambda sx=sx: C.rrect(ctx, x + sx * w * 0.19 - w * 0.1, gy1 - w * 0.13, w * 0.2, w * 0.2, w * 0.04), seat, shadow=False, outline=False)
            look.block(ctx, lambda sx=sx: C.rrect(ctx, x + sx * w * 0.19 - w * 0.055, gy1 - w * 0.2, w * 0.11, w * 0.085, w * 0.03), seat, shadow=False, outline=False)

        def rim():
            ctx.new_path(); C.oval(ctx, dx_, gy1 - w * 0.02, w * 0.085, w * 0.06)
            C.stroke(ctx, C.mixc(s.ink, s.muted, 0.25), w * 0.018)
        if from_back:
            rim()                                             # seen from behind: the wheel is beyond the driver
        if driver is True:
            bust(ctx, dx_, dy_, head_r)
        elif callable(driver):
            driver(ctx, dx_, dy_, head_r)
        if not from_back:
            rim()
        ctx.new_path(); _rpoly(ctx, g, w * 0.03)
        C.fill(ctx, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2))
        C.poly(ctx, [(x - w * 0.3, gy1), (x - w * 0.16, gy0), (x - w * 0.06, gy0), (x - w * 0.2, gy1)])
        C.fill(ctx, C.alpha(s.paper, 0.12))
    return (dx_, dy_), head_r


def car_front(ctx, x, y, w, kind='hatch', col='primary', driver=True, lights=0.0, drive='left', lift=0.0, shadow=True):
    """The same car nose to the camera, on the ground at (x, y), w its width: windshield with the driver behind the
    wheel (screen right for a left-hand-drive car), headlights, grille, bumper and a blank plate. lights 0..1.
    Returns anchors: driver, head_r, plate (box), roof, hood, lamps."""
    k = _FACE[kind]
    s = look.S()
    body_col = s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.62, w * 0.05, 0.3)
    ctx.save(); ctx.translate(0, -lift)
    cl, belt, roof, tw = _face_body(ctx, x, y, w, k, body_col)
    side = 1 if drive == 'left' else -1
    dxy, head_r = _cabin(ctx, x, w, belt, roof, tw, body_col, driver, side, False)
    metal = _tone('metal')
    for sx in (-1, 1):                                        # mirrors
        look.block(ctx, lambda sx=sx: C.rrect(ctx, x + sx * w * 0.5 - w * 0.04, belt - w * 0.075, w * 0.08, w * 0.055, w * 0.02), C.mixc(body_col, s.ink, 0.25), shadow=False)
    gy = (belt + cl) / 2 - w * 0.03
    C.rect(ctx, x - w * 0.17, gy - w * 0.035, w * 0.34, w * 0.07, C.mixc(s.ink, s.muted, 0.2), w * 0.02)       # the grille
    for i in range(1, 4):
        C.line(ctx, [(x - w * 0.15, gy - w * 0.035 + w * 0.0175 * i), (x + w * 0.15, gy - w * 0.035 + w * 0.0175 * i)], C.alpha(metal, 0.5), w * 0.005)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    lamps = []
    for sx in (-1, 1):
        lx = x + sx * w * 0.34
        look.block(ctx, lambda lx=lx: C.rrect(ctx, lx - w * 0.085, gy - w * 0.04, w * 0.17, w * 0.08, w * 0.035), lamp, shadow=False)
        C.circle(ctx, lx, gy, w * 0.022, C.alpha(s.paper, 0.7))
        lamps.append((lx, gy))
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.52, cl - w * 0.075, w * 1.04, w * 0.07, w * 0.03), metal, shadow=False)
    plate = (x - w * 0.11, cl - w * 0.068, w * 0.22, w * 0.056)
    C.rect(ctx, *plate, s.paper, w * 0.008)
    if lights > 0.01:
        for lx, ly in lamps:
            _glow(ctx, lx, ly, w * 0.3, lamp, 0.6 * lights)
    ctx.restore()
    return {'driver': (dxy[0], dxy[1] - lift), 'head_r': head_r, 'plate': (plate[0], plate[1] - lift, plate[2], plate[3]),
            'roof': (x, roof - lift), 'hood': (x, belt - lift), 'lamps': [(lx, ly - lift) for lx, ly in lamps]}


def car_rear(ctx, x, y, w, kind='hatch', col='primary', driver=True, brake=0.0, drive='left', lift=0.0, shadow=True):
    """The same car driving away, on the ground at (x, y), w its width: rear window with the headrests and the driver
    on screen left (left-hand drive), a tail-light on each side, bumper, a blank plate, two exhausts. brake 0..1.
    Returns anchors: driver, head_r, plate (box), roof, tails."""
    k = _FACE[kind]
    s = look.S()
    body_col = s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.62, w * 0.05, 0.3)
    ctx.save(); ctx.translate(0, -lift)
    metal = _tone('metal')
    for sx in (-1, 1):                                        # the exhausts hang under the bumper, behind it
        C.rect(ctx, x + sx * w * 0.26 - w * 0.035, y - k['clear'] * w - w * 0.012, w * 0.07, w * 0.04, C.mixc(metal, s.ink, 0.4), w * 0.015)
    cl, belt, roof, tw = _face_body(ctx, x, y, w, k, body_col)
    side = -1 if drive == 'left' else 1
    dxy, head_r = _cabin(ctx, x, w, belt, roof, tw, body_col, driver, side, True, inset=0.07)
    gy = (belt + cl) / 2 - w * 0.04
    red = C.mixc(_tone('alarm'), s.ink, 0.28 * (1 - brake))
    tails = []
    for sx in (-1, 1):
        lx = x + sx * w * 0.36
        look.block(ctx, lambda lx=lx: C.rrect(ctx, lx - w * 0.1, gy - w * 0.04, w * 0.2, w * 0.08, w * 0.03), red, shadow=False)
        C.rect(ctx, lx - sx * w * 0.02 - w * 0.03, gy - w * 0.02, w * 0.06, w * 0.04, C.alpha(s.paper, 0.35), w * 0.012)
        tails.append((lx, gy))
    C.line(ctx, [(x - w * 0.25, gy + w * 0.075), (x + w * 0.25, gy + w * 0.075)], C.alpha(s.ink, 0.25), w * 0.006)   # the hatch's lower edge
    plate = (x - w * 0.11, gy - w * 0.03, w * 0.22, w * 0.06)
    C.rect(ctx, *plate, s.paper, w * 0.008)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.52, cl - w * 0.075, w * 1.04, w * 0.07, w * 0.03), metal, shadow=False)
    if brake > 0.01:
        for lx, ly in tails:
            _glow(ctx, lx, ly, w * 0.28, _tone('alarm'), 0.6 * brake)
    ctx.restore()
    return {'driver': (dxy[0], dxy[1] - lift), 'head_r': head_r, 'plate': (plate[0], plate[1] - lift, plate[2], plate[3]),
            'roof': (x, roof - lift), 'tails': [(lx, ly - lift) for lx, ly in tails]}


def bus(ctx, x, y, L, col='secondary', roll=0.0, facing=1, lights=0.0, riders=None, door=0.0, shadow=True, side='kerb'):
    """A city bus from the side, on the ground at (x, y), L its length: a row of windows, two doors on the kerb side,
    a blank route box over the windshield. riders: a function (ctx, i, x, y, r) called for each window (the film's
    heads), True for plain busts, None for empty seats. door 0..1 slides the front door open. side='street' shows the
    side without doors (what the camera sees of a bus on the far side of the road, where traffic keeps right). Returns anchors:
    route (box), panel (the blank side under the windows), windows [(x, y, w, h)], door (box), roof, top."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    body_col = s.col(col)
    rw = L * 0.052

    def P(u, v):
        return (x + f * u * L, y - v * L)

    def box(u0, v1, du, dv):                                  # a box from unit coords, whatever the facing
        x0 = min(P(u0, 0)[0], P(u0 + du, 0)[0])
        return (x0, y - v1 * L, du * L, dv * L)

    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.54, L * 0.028, 0.3)
    hx, hy = P(0.49, 0.085)
    if lights > 0.01:
        _beam(ctx, hx, hy, f, L * 0.6, L * 0.22, C.mixc(s.paper, s.accent, 0.35), lights)
    body = [P(-0.5, .04), P(-0.5, .3), P(-0.48, .325), P(0.455, .325), P(0.5, .2), P(0.5, .04)]
    look.block(ctx, lambda: _rpoly(ctx, body, L * 0.02), body_col, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, body, L * 0.02)):
        ctx.set_source(C.lgrad(0, y - 0.15 * L, 0, y - 0.04 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.22))]))
        ctx.rectangle(x - L, y - 0.15 * L, 2 * L, L); ctx.fill()
        for u in (-0.3, 0.2):
            C.circle(ctx, P(u, 0)[0], y - rw, rw * 1.25, C.mixc(s.ink, body_col, 0.18))
    inside = C.mixc(s.ink, body_col, 0.22)
    glass = C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2)
    wins = []
    us = (-0.46, -0.355, -0.25, -0.02, 0.085, 0.19) + ((-0.143, 0.287) if side == 'street' else ())
    for i, u0 in enumerate(us):
        b = box(u0, 0.285, 0.09, 0.115)
        wins.append(b)
        with C.clip(ctx, lambda b=b: C.rrect(ctx, *b, L * 0.008)):
            C.rect(ctx, *b, inside)
            hx_, hy_, r_ = b[0] + b[2] / 2, b[1] + b[3] * 0.56, b[3] * 0.24
            if riders is True and i % 3 != 1:
                bust(ctx, hx_, hy_, r_)
            elif callable(riders):
                riders(ctx, i, hx_, hy_, r_)
            C.rect(ctx, *b, glass)
            C.poly(ctx, [(b[0] + b[2] * 0.2, b[1] + b[3]), (b[0] + b[2] * 0.5, b[1]), (b[0] + b[2] * 0.68, b[1]), (b[0] + b[2] * 0.38, b[1] + b[3])])
            C.fill(ctx, C.alpha(s.paper, 0.12))
    # the windshield (its side edge) and the driver's window
    ws = [P(0.38, .17), P(0.38, .285), P(0.445, .285), P(0.487, .17)]
    with C.clip(ctx, lambda: _rpoly(ctx, ws, L * 0.008)):
        ctx.new_path(); _rpoly(ctx, ws, L * 0.008); C.fill(ctx, inside)
        dxy = P(0.42, .225)
        bust(ctx, dxy[0], dxy[1], L * 0.02)
        C.line(ctx, [P(0.462, .178), P(0.45, .21)], C.mixc(s.ink, s.muted, 0.3), L * 0.006)
        ctx.new_path(); _rpoly(ctx, ws, L * 0.008); C.fill(ctx, glass)
    # doors: two leaves each, the front one slides open
    doors = []
    for di, u0 in enumerate((-0.135, 0.295)):
        b = box(u0, 0.285, 0.075, 0.235)
        doors.append(b)
        if side == 'street':
            continue
        C.rect(ctx, *b, C.mixc(body_col, s.ink, 0.5), L * 0.006)
        op = C.smooth(C.clamp(door)) if di == 1 else 0.0
        for leaf in (0, 1):
            lw_ = b[2] / 2 * (1 - 0.82 * op)
            lx = b[0] if leaf == 0 else b[0] + b[2] - lw_
            C.rect(ctx, lx + 1, b[1] + 1, max(lw_ - 2, 1), b[3] - 2, C.mixc(body_col, s.paper, 0.12), L * 0.004)
            C.rect(ctx, lx + lw_ * 0.18, b[1] + b[3] * 0.08, lw_ * 0.64, b[3] * 0.5, C.mixc(inside, _tone('sky'), 0.25), L * 0.003)
    route = box(0.36, 0.318, 0.09, 0.028)
    C.rect(ctx, *route, C.mixc(s.ink, s.muted, 0.1), L * 0.004)
    metal = _tone('metal')
    for u0 in (-0.505, 0.47):
        b = box(u0, 0.07, 0.035, 0.03)
        look.block(ctx, lambda b=b: C.rrect(ctx, *b, L * 0.008), metal, shadow=False)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    look.block(ctx, lambda: C.rrect(ctx, hx - L * 0.012, hy - L * 0.012, L * 0.02, L * 0.024, L * 0.006), lamp, shadow=False)
    tx, ty = P(-0.495, 0.1)
    look.block(ctx, lambda: C.rrect(ctx, tx - L * 0.006, ty - L * 0.016, L * 0.014, L * 0.032, L * 0.005), C.mixc(_tone('alarm'), s.ink, 0.25), shadow=False)
    if lights > 0.01:
        _glow(ctx, hx, hy, L * 0.07, lamp, 0.55 * lights)
    for u in (-0.3, 0.2):
        wheel(ctx, P(u, 0)[0], y - rw, rw, roll * f, spokes=6)
    return {'route': route, 'panel': box(-0.46, 0.155, 0.31, 0.09), 'windows': wins, 'door': doors[1],
            'roof': (x, y - 0.325 * L), 'top': y - 0.325 * L, 'driver': dxy}


def truck(ctx, x, y, L, col='accent', box_col='paper', roll=0.0, facing=1, lights=0.0, driver=True, shadow=True):
    """A box truck from the side, on the ground at (x, y), L its length: a cab with the driver and a tall cargo box
    whose side is blank for the film's sign. Returns anchors: panel (the box's side), driver, head_r, back (the middle
    of the rear doors, where a delivery comes out), roof, top."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    cab_col = s.col(col)
    rw = L * 0.07

    def P(u, v):
        return (x + f * u * L, y - v * L)

    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.54, L * 0.03, 0.3)
    hx, hy = P(0.487, 0.15)
    if lights > 0.01:
        _beam(ctx, hx, hy, f, L * 0.7, L * 0.26, C.mixc(s.paper, s.accent, 0.35), lights)
    metal = _tone('metal')
    C.rect(ctx, min(P(-0.47, 0)[0], P(0.3, 0)[0]), y - 0.125 * L, 0.77 * L, 0.05 * L, C.mixc(s.ink, s.muted, 0.15))     # the chassis
    bx0 = min(P(-0.5, 0)[0], P(0.2, 0)[0])
    panel = (bx0, y - 0.5 * L, 0.7 * L, 0.385 * L)
    look.block(ctx, lambda: C.rrect(ctx, *panel, L * 0.012), box_col, shadow=False)
    with C.clip(ctx, lambda: C.rrect(ctx, *panel, L * 0.012)):
        ctx.set_source(C.lgrad(0, panel[1], 0, panel[1] + panel[3], [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.14))]))
        ctx.rectangle(*panel); ctx.fill()
        ex = P(-0.5, 0)[0]
        C.rect(ctx, ex - (0 if f > 0 else L * 0.012), panel[1], L * 0.012, panel[3], C.alpha(s.ink, 0.25))       # the rear door frame
    cab = [P(0.215, .09), P(0.215, .4), P(0.36, .4), P(0.455, .27), P(0.5, .25), P(0.5, .09)]
    look.block(ctx, lambda: _rpoly(ctx, cab, L * 0.02), cab_col, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, cab, L * 0.02)):
        ctx.set_source(C.lgrad(0, y - 0.26 * L, 0, y - 0.09 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.22))]))
        ctx.rectangle(x - L, y - 0.26 * L, 2 * L, L); ctx.fill()
        C.circle(ctx, P(0.36, 0)[0], y - rw, rw * 1.22, C.mixc(s.ink, cab_col, 0.18))
    g = [P(0.25, .272), P(0.25, .37), P(0.352, .37), P(0.425, .272)]
    inside = C.mixc(s.ink, cab_col, 0.22)
    dxy, head_r = P(0.315, .318), L * 0.03
    with C.clip(ctx, lambda: _rpoly(ctx, g, L * 0.01)):
        ctx.new_path(); _rpoly(ctx, g, L * 0.01); C.fill(ctx, inside)
        if driver is True:
            bust(ctx, dxy[0], dxy[1], head_r)
        elif callable(driver):
            driver(ctx, dxy[0], dxy[1], head_r)
        C.line(ctx, [P(0.4, .262), P(0.378, .31)], C.mixc(s.ink, s.muted, 0.3), L * 0.01)
        ctx.new_path(); _rpoly(ctx, g, L * 0.01); C.fill(ctx, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2))
    C.line(ctx, [P(0.238, .385), P(0.238, .11)], C.alpha(s.ink, 0.28), L * 0.004)
    b = (min(P(0.468, 0)[0], P(0.51, 0)[0]), y - 0.12 * L, 0.042 * L, 0.04 * L)
    look.block(ctx, lambda: C.rrect(ctx, *b, L * 0.01), metal, shadow=False)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    look.block(ctx, lambda: C.rrect(ctx, hx - L * 0.014, hy - L * 0.014, L * 0.026, L * 0.028, L * 0.008), lamp, shadow=False)
    tx, ty = P(-0.492, 0.1)
    look.block(ctx, lambda: C.rrect(ctx, tx - L * 0.008, ty - L * 0.016, L * 0.018, L * 0.032, L * 0.006), C.mixc(_tone('alarm'), s.ink, 0.25), shadow=False)
    if lights > 0.01:
        _glow(ctx, hx, hy, L * 0.09, lamp, 0.55 * lights)
    for u in (-0.32, 0.36):
        wheel(ctx, P(u, 0)[0], y - rw, rw, roll * f, spokes=6)
    return {'panel': (panel[0] + L * 0.03, panel[1] + L * 0.03, panel[2] - L * 0.06, panel[3] - L * 0.06), 'driver': dxy,
            'head_r': head_r, 'back': P(-0.5, 0.3), 'roof': (P(-0.15, 0)[0], y - 0.5 * L), 'top': y - 0.5 * L}


def _spoked(ctx, x, y, r, roll, col, n=12):
    """a thin wheel with wire spokes (a bicycle, a motorbike with n fewer)"""
    s = look.S()
    ctx.new_path(); ctx.arc(x, y, r * 0.93, 0, C.TAU); C.stroke(ctx, C.mixc(s.ink, s.muted, 0.18), r * 0.14)
    a0 = roll / max(r, 1e-3)
    for k in range(n):
        a = a0 + k * C.TAU / n
        C.line(ctx, [(x, y), (x + r * 0.86 * math.cos(a), y + r * 0.86 * math.sin(a))], C.alpha(col, 0.7), max(1.0, r * 0.02))
    C.circle(ctx, x, y, r * 0.1, col)


def bicycle(ctx, x, y, L, col='primary', roll=0.0, facing=1, shadow=True):
    """A bicycle from the side, on the ground at (x, y), L its length: two spoked wheels that turn with roll, a
    diamond frame, saddle, handlebar and pedals that turn with the wheels. Returns anchors: saddle, grip, pedals
    [(x, y), (x, y)] (near, far), so a rider's hips, hands and feet go where the bike is."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    fc = s.col(col)
    r = L * 0.215
    metal = _tone('metal')

    def P(u, v):
        return (x + f * u * L, y - v * L)

    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.5, L * 0.03, 0.25)
    rear, front = P(-0.28, 0.215), P(0.28, 0.215)
    bb, seat, head = P(-0.04, 0.2), P(-0.12, 0.53), P(0.17, 0.53)
    a = roll * f / max(r, 1e-3) * 0.4                        # the cranks turn slower than the wheels (the gearing)
    cr = L * 0.085
    far = (bb[0] - cr * math.cos(a), bb[1] - cr * math.sin(a))
    near = (bb[0] + cr * math.cos(a), bb[1] + cr * math.sin(a))
    C.line(ctx, [bb, far], C.mixc(metal, s.ink, 0.3), L * 0.016)
    C.rect(ctx, far[0] - L * 0.03, far[1] - L * 0.008, L * 0.06, L * 0.016, C.mixc(s.ink, s.muted, 0.3), L * 0.006)
    _spoked(ctx, *rear, r, roll * f, metal)
    _spoked(ctx, *front, r, roll * f, metal)
    lw = L * 0.022
    for a_, b_ in ((rear, bb), (bb, seat), (seat, rear), (seat, head), (bb, head)):
        C.line(ctx, [a_, b_], fc, lw)
    C.line(ctx, [P(0.155, 0.6), front], fc, lw)                                    # the fork
    C.line(ctx, [P(-0.135, 0.6), seat], metal, lw * 0.7)                              # the seat post
    sx_, sy_ = P(-0.14, 0.615)
    look.block(ctx, lambda: C.rrect(ctx, sx_ - L * 0.07, sy_ - L * 0.022, L * 0.13, L * 0.036, L * 0.016), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    grip = P(0.19, 0.68)
    C.line(ctx, [P(0.155, 0.6), P(0.148, 0.68), grip], metal, lw * 0.7)
    C.line(ctx, [P(0.165, 0.68), P(0.215, 0.68)], C.mixc(s.ink, s.muted, 0.2), lw * 1.1)
    C.circle(ctx, *bb, L * 0.035, metal)
    C.line(ctx, [bb, near], metal, L * 0.016)
    C.rect(ctx, near[0] - L * 0.03, near[1] - L * 0.008, L * 0.06, L * 0.016, C.mixc(s.ink, s.muted, 0.3), L * 0.006)
    return {'saddle': (sx_, sy_ - L * 0.022), 'grip': grip, 'pedals': [near, far], 'wheel_r': r}


def motorbike(ctx, x, y, L, col='primary', roll=0.0, facing=1, lights=0.0, box=False, shadow=True):
    """A small motorbike from the side, on the ground at (x, y), L its length: fat tyres, tank, seat, handlebar,
    headlight, exhaust. box=True adds a blank delivery box behind the seat. Returns anchors: saddle, grip, peg (where
    the rider's foot rests), box (x, y, w, h) when there is one, lamp."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    fc = s.col(col)
    metal = _tone('metal')
    dark = C.mixc(s.ink, s.muted, 0.2)
    rw = L * 0.15

    def P(u, v):
        return (x + f * u * L, y - v * L)

    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.52, L * 0.035, 0.28)
    rear, front = P(-0.32, 0.15), P(0.33, 0.15)
    lamp_xy = P(0.275, 0.47)
    if lights > 0.01:
        _beam(ctx, lamp_xy[0], lamp_xy[1], f, L * 1.1, L * 0.5, C.mixc(s.paper, s.accent, 0.35), lights)
    C.line(ctx, [rear, P(-0.04, 0.2)], metal, L * 0.035)                             # the swing arm
    C.line(ctx, [P(-0.36, 0.4), rear], C.mixc(metal, s.ink, 0.2), L * 0.022)         # the rear shock
    wheel(ctx, *rear, rw, roll * f, spokes=6)
    wheel(ctx, *front, rw, roll * f, spokes=6)
    for pts in (  # mudguards hug the tyres
            [P(-0.32 + 0.172 * math.cos(a_), 0.15 + 0.172 * math.sin(a_)) for a_ in (2.5, 2.1, 1.7, 1.3, 0.9)],
            [P(0.33 + 0.172 * math.cos(a_), 0.15 + 0.172 * math.sin(a_)) for a_ in (2.3, 1.9, 1.5, 1.1, 0.7)]):
        C.line(ctx, pts, fc, L * 0.028)
    C.line(ctx, [P(0.215, 0.54), front], metal, L * 0.032)                           # the fork
    eng = [P(-0.1, 0.13), P(-0.12, 0.37), P(0.14, 0.39), P(0.15, 0.15)]
    look.block(ctx, lambda: _rpoly(ctx, eng, L * 0.03), C.mixc(metal, s.ink, 0.35), shadow=False)
    C.circle(ctx, *P(0.02, 0.24), L * 0.055, C.mixc(metal, s.ink, 0.15))
    C.line(ctx, [P(0.06, 0.17), P(-0.2, 0.17), P(-0.46, 0.23)], metal, L * 0.05)       # the exhaust, on the near side
    C.line(ctx, [P(-0.4, 0.216), P(-0.46, 0.23)], C.mixc(metal, s.ink, 0.35), L * 0.056)
    tail = [P(-0.43, 0.4), P(-0.4, 0.45), P(-0.06, 0.45), P(-0.05, 0.33), P(-0.3, 0.33)]
    look.block(ctx, lambda: _rpoly(ctx, tail, L * 0.025), fc, shadow=False)
    tank = [P(-0.08, 0.35), P(-0.05, 0.5), P(0.14, 0.53), P(0.235, 0.45), P(0.2, 0.35)]
    look.block(ctx, lambda: _rpoly(ctx, tank, L * 0.04), fc, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, tank, L * 0.04)):
        C.line(ctx, [P(-0.02, 0.48), P(0.13, 0.505)], C.alpha(s.paper, 0.3), L * 0.012)
    seat = [P(-0.38, 0.44), P(-0.37, 0.5), P(-0.06, 0.5), P(-0.04, 0.43)]
    look.block(ctx, lambda: _rpoly(ctx, seat, L * 0.02), dark, shadow=False)
    grip = P(0.185, 0.65)
    C.line(ctx, [P(0.215, 0.54), P(0.2, 0.64), grip], metal, L * 0.022)
    C.line(ctx, [P(0.155, 0.65), P(0.21, 0.65)], dark, L * 0.035)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    look.block(ctx, lambda: C.rrect(ctx, min(P(0.2, 0)[0], P(0.275, 0)[0]), lamp_xy[1] - L * 0.05, L * 0.075, L * 0.1, L * 0.02), C.mixc(s.ink, s.muted, 0.3), shadow=False)
    look.block(ctx, lambda: C.oval(ctx, lamp_xy[0], lamp_xy[1], L * 0.022, L * 0.05), lamp, shadow=False)
    tl = P(-0.43, 0.42)
    C.rect(ctx, tl[0] - L * 0.012, tl[1] - L * 0.02, L * 0.024, L * 0.04, C.mixc(_tone('alarm'), s.ink, 0.2), L * 0.008)
    peg = P(-0.01, 0.17)
    C.line(ctx, [(peg[0] - L * 0.03, peg[1]), (peg[0] + L * 0.03, peg[1])], dark, L * 0.022)
    if lights > 0.01:
        _glow(ctx, lamp_xy[0], lamp_xy[1], L * 0.2, lamp, 0.55 * lights)
    A = {'saddle': P(-0.2, 0.5), 'grip': grip, 'peg': peg, 'lamp': lamp_xy, 'wheel_r': rw}
    if box:
        b = (min(P(-0.5, 0)[0], P(-0.27, 0)[0]), y - 0.69 * L, 0.23 * L, 0.24 * L)
        look.block(ctx, lambda: C.rrect(ctx, *b, L * 0.02), s.paper, shadow=False)
        C.rect(ctx, b[0], b[1], b[2], L * 0.035, C.alpha(s.ink, 0.12), L * 0.02)
        A['box'] = (b[0] + L * 0.02, b[1] + L * 0.05, b[2] - L * 0.04, b[3] - L * 0.07)
    return A


# ---------- the review sheet ----------
def _sheet_film(brand=None):
    import os, types
    from . import style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    W, H = C.W, C.H
    gy = H * 0.78
    cols = ('primary', 'secondary', 'accent', 'soft', 'paper')

    def ground(ctx, night=False):
        s = look.S()
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, _tone('night') if night else _tone('sky'))
            C.rect(ctx, -50, gy, W + 100, H - gy + 50, _tone('floor'))

    shots = []
    for i, kind in enumerate(KINDS):
        def views(ctx, t, kind=kind, col=cols[i]):
            ground(ctx)
            car(ctx, W * 0.3, gy, W * 0.4, kind, col, roll=t * 300)
            car_front(ctx, W * 0.66, gy, W * 0.17, kind, col)
            car_rear(ctx, W * 0.87, gy, W * 0.17, kind, col)
        views.__name__ = f'{kind}: side, front, rear'
        shots.append(views)

    def facing(ctx, t):
        ground(ctx)
        car(ctx, W * 0.27, gy, W * 0.4, 'sedan', 'soft', facing=-1, roll=t * 300)
        car(ctx, W * 0.73, gy, W * 0.4, 'hatch', 'accent', facing=1, roll=t * 300, lift=10, pitch=0.03)
    facing.__name__ = 'facing left; braking (pitch, lift)'

    def night(ctx, t):
        ground(ctx, True)
        car(ctx, W * 0.26, gy, W * 0.36, 'suv', 'primary', lights=1.0, brake=1.0)
        car_front(ctx, W * 0.66, gy, W * 0.17, 'suv', 'primary', lights=1.0)
        car_rear(ctx, W * 0.87, gy, W * 0.17, 'suv', 'primary', brake=1.0)
    night.__name__ = 'night: lights and brake'

    def big(ctx, t):
        ground(ctx)
        bus(ctx, W * 0.5, gy, W * 0.86, riders=True, roll=t * 300, door=0.6)
    big.__name__ = 'bus (front door opening)'

    def tr(ctx, t):
        ground(ctx)
        truck(ctx, W * 0.36, gy, W * 0.6, roll=t * 300)
        truck(ctx, W * 0.84, gy, W * 0.3, col='primary', facing=-1)
    tr.__name__ = 'truck, both ways'

    def two(ctx, t):
        ground(ctx)
        bicycle(ctx, W * 0.2, gy, W * 0.3, roll=t * 200)
        motorbike(ctx, W * 0.55, gy, W * 0.3, 'accent', roll=t * 200)
        motorbike(ctx, W * 0.85, gy, W * 0.26, 'secondary', facing=-1, box=True, lights=0.0)
    two.__name__ = 'bicycle, motorbike, delivery bike'
    shots += [facing, night, big, tr, two]
    return types.SimpleNamespace(DUR=float(len(shots)), SHOTS=[(float(i), float(i + 1), fn) for i, fn in enumerate(shots)], _dir=root)


def sheet(path, brand=None, cols=3, tw=960):
    """a contact sheet of every vehicle and every view, in the given brand (default: examples/blank)"""
    from . import render
    m = _sheet_film(brand)
    render._film = m
    return render.sheet(m, path, cols=cols, tw=tw)


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser(description='vehicles in the film\'s look')
    ap.add_argument('--sheet', required=True, help='write a contact sheet of every vehicle')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    a = ap.parse_args()
    print(sheet(a.sheet, a.brand))
    sys.exit(0)
