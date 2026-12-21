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

# where the wheels are (u, in units of the length, tail to nose) and their radius (a part of the length): the side
# view and the view from above both draw from these, so a wheelbase is the same in both (the check measures it)
_AXLES = {'bus': ((-0.3, 0.2), 0.052), 'truck': ((-0.32, 0.36), 0.07), 'motorbike': ((-0.32, 0.33), 0.15),
          'bicycle': ((-0.28, 0.28), 0.215)}

_LOG = None             # a list while the check records what the vehicles draw: wheels, their angles, top-view tyres


def _note(ctx, what, x, y, r=0.0, a=0.0, **kw):
    """record a wheel (or a tyre seen from above) on the screen while the check listens; free otherwise"""
    if _LOG is None:
        return
    dx, dy = ctx.user_to_device(x, y)
    dr = math.hypot(*ctx.user_to_device_distance(r, 0))
    _LOG.append(dict(what=what, x=dx, y=dy, r=dr, a=a, **kw))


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
    _note(ctx, 'wheel', x, y, r, a0)
    for k in range(spokes):
        a = a0 + k * C.TAU / spokes
        C.line(ctx, [(x + r * 0.12 * math.cos(a), y + r * 0.12 * math.sin(a)),
                     (x + r * 0.54 * math.cos(a), y + r * 0.54 * math.sin(a))], metal, r * 0.13)
    C.circle(ctx, x, y, r * 0.16, metal)
    ctx.new_path(); ctx.arc(x, y, r * 0.86, math.pi * 1.15, math.pi * 1.7)
    C.stroke(ctx, C.alpha(s.paper, 0.16), r * 0.07)


def springs(t, dist, L, heading=None, k=0.028, lean_k=0.07, f=1.5, damp=0.42):
    """How a vehicle's body rides its springs at second t, worked out from how it moves: dist(t) the distance it has
    travelled (pixels) and heading(t) its direction (radians, clockwise on screen; for turns). It dips its nose when
    it brakes, squats when it pulls away and leans out of a turn, then swings past and settles (f swings a second,
    damp 0..1). Returns {'pitch': nose down (radians), 'lift': pixels, 'lean': toward the right (radians)}, the
    arguments car(), car_angle(), car_front() and car_rear() take."""
    h = 1 / 60

    def acc(tt):
        return (dist(tt + h) - 2 * dist(tt) + dist(tt - h)) / (h * h)
    pitch = C.follow(lambda tt: C.clamp(-acc(tt) / L * k, -0.1, 0.1), t, f, damp, 2.0, 1 / 120)
    lean = 0.0
    if heading is not None:
        def side_acc(tt):
            v = (dist(tt + h) - dist(tt - h)) / (2 * h)
            w = (heading(tt + h) - heading(tt - h)) / (2 * h)
            return v * w
        lean = C.follow(lambda tt: C.clamp(-side_acc(tt) / L * lean_k, -0.1, 0.1), t, f, damp, 2.0, 1 / 120)
    return {'pitch': pitch, 'lift': -abs(pitch) * L * 0.1 - abs(lean) * L * 0.05, 'lean': lean}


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
        pitch=0.0, drive='left', shadow=True, door=0.0):
    """A car from the side, standing on the ground at (x, y), L its length. kind: hatch, sedan, suv, pickup, van.
    facing 1: nose to the right, -1: to the left. roll turns the wheels (pixels travelled). driver: True a plain bust,
    a function (ctx, x, y, r) for the film's own head, None an empty seat. lights and brake 0..1; lift (pixels) and
    pitch (radians, nose down positive) move the body on its springs (springs() works them out from the motion);
    door 0..1 swings the front door toward the camera on its hinge. Returns anchors: roof, hood, driver, head_r,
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
    ang = DOOR_OPEN * C.smooth(C.clamp(door))
    dshape = _door_shape(kind)
    if ang > 0.004:                                           # the doorway: the cabin, the seat, whoever sits there
        hole = [P(u, v) for u, v in dshape[0]]
        with C.clip(ctx, lambda: _rpoly(ctx, hole, L * 0.006)):
            ctx.new_path(); _rpoly(ctx, hole, L * 0.006); C.fill(ctx, inside)
            seat = C.mixc(inside, s.muted, 0.35)
            sx_, sy_ = P(du - 0.055, dv - 0.06)
            look.block(ctx, lambda: C.rrect(ctx, sx_ - L * 0.014, sy_ - L * 0.05, L * 0.028, L * 0.13, L * 0.012), seat, shadow=False, outline=False)
            c0, c1 = P(du - 0.1, 0.17), P(du + 0.04, 0.13)
            look.block(ctx, lambda: C.rrect(ctx, min(c0[0], c1[0]), c0[1], abs(c1[0] - c0[0]), c1[1] - c0[1], L * 0.012), seat, shadow=False, outline=False)
            if driver is True:
                bust(ctx, dxy[0], dxy[1], head_r)
            elif callable(driver):
                driver(ctx, dxy[0], dxy[1], head_r)
            C.line(ctx, [P(du + 0.088, dv - 0.075), P(du + 0.062, dv - 0.02)], C.mixc(s.ink, s.muted, 0.3), L * 0.012)
            a_, b_ = P(dshape[2], 0.095), P(dshape[3], 0.125)
            C.rect(ctx, min(a_[0], b_[0]), b_[1], abs(b_[0] - a_[0]), a_[1] - b_[1], C.mixc(inside, s.ink, 0.3))
        glass = glass[:-1]
    for gi, g in enumerate(glass):
        with C.clip(ctx, lambda g=g: _rpoly(ctx, g, L * 0.012)):
            ctx.paint_with_alpha(0)                           # (keeps the clip's box in the log)
            ctx.new_path(); _rpoly(ctx, g, L * 0.012); C.fill(ctx, inside)
            if gi == len(k['glass']) - 1:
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
    mu = k['glass'][-1][-1][0] - 0.008                         # the mirror, as car_angle() draws it: ahead of the window
    mir_uv = [(mu - 0.012, k['belt'] + 0.008), (mu + 0.011, k['belt'] + 0.008), (mu + 0.014, k['belt'] + 0.032), (mu - 0.012, k['belt'] + 0.034)]
    if ang <= 0.004:                                          # (an open door carries its mirror with it)
        mir = [P(u, v) for u, v in mir_uv]
        look.block(ctx, lambda: _rpoly(ctx, mir, L * 0.006), C.mixc(body_col, s.ink, 0.18), shadow=False)
    if ang > 0.004:                                           # the door, swung toward the camera: its free edge nearer, so larger
        sh3 = _car_shell(kind)
        vm = (0.095 + k['belt']) / 2

        def DP(uv, out=0.004):
            pts = []
            for (u, v), (u3, y3, _) in zip(uv, _door_open(sh3, kind, 1, ang, uv, out)):
                near = (y3 - sh3.hw(v)) * 0.32
                pts.append(P(u3, vm + (v - vm) * (1 + near)))
            return pts
        op, wp = DP(dshape[0]), DP(dshape[1], 0.006)
        look.block(ctx, lambda: _holed(ctx, op, wp, L), body_col, shadow=False)
        ya = min(q[1] for q in op); yb = max(q[1] for q in op)
        with C.clip(ctx, lambda: _holed(ctx, op, wp, L)):
            ctx.set_source(C.lgrad(0, y - k['belt'] * L, 0, y - 0.06 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.22))]))
            ctx.rectangle(min(q[0] for q in op) - 2, ya, max(q[0] for q in op) - min(q[0] for q in op) + 4, yb - ya + 2); ctx.fill()
            # the shoulder's light carries on across the door, as on the shut car
            sl = [(u_, k['belt'] - 0.012 - 0.018 * (u_ + 0.47) / 0.91) for u_ in (dshape[2] - 0.01, dshape[3] + 0.01)]
            C.line(ctx, DP(sl), C.alpha(s.paper, 0.22), L * 0.008)
        hp_ = DP([(dshape[2] + 0.03, k['belt'] - 0.034), (dshape[2] + 0.062, k['belt'] - 0.034), (dshape[2] + 0.062, k['belt'] - 0.026),
                  (dshape[2] + 0.03, k['belt'] - 0.026)], 0.006)
        look.block(ctx, lambda: C.poly(ctx, hp_), C.alpha(s.ink, 0.4), shadow=False, outline=False)
        _door_glass(ctx, wp, inside, ang, L)
        mir = DP(mir_uv, 0.006)
        look.block(ctx, lambda: _rpoly(ctx, mir, L * 0.006), C.mixc(body_col, s.ink, 0.18), shadow=False)
    if kind == 'pickup':                                      # the bed's rail and tailgate line
        C.line(ctx, [P(-0.495, .236), P(-0.085, .236)], C.alpha(s.ink, 0.25), L * 0.006)
    # bumpers and lights: the same sizes and places as every other view of the car
    metal = _tone('metal')
    sill = min(v for _, v in k['body'])
    fu_, ru_ = _car_shell(kind).at(sill + 0.012)
    for u0, u1 in ((ru_ - 0.012, ru_ + 0.061), (fu_ - 0.061, fu_ + 0.012)):
        bump = [P(u0, sill - 0.022), P(u1, sill - 0.022), P(u1, sill + 0.016), P(u0, sill + 0.016)]
        look.block(ctx, lambda bump=bump: _rpoly(ctx, bump, L * 0.01), metal, shadow=False)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    tv = _PLAN[kind]['tail']
    tx, ty = P(-0.488, tv)
    red = C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake))
    with C.clip(ctx, lambda: _rpoly(ctx, body, L * 0.03)):     # the lamps sit on the body, round its corners
        hu = _car_shell(kind).at(k['light'])[0] - 0.036
        hl = [P(hu, k['light'] - 0.016), P(0.52, k['light'] - 0.016), P(0.52, k['light'] + 0.016), P(hu, k['light'] + 0.016)]
        look.block(ctx, lambda: _rpoly(ctx, hl, L * 0.01), lamp, shadow=False)
        tl = [P(-0.52, tv - 0.02), P(-0.47, tv - 0.02), P(-0.47, tv + 0.02), P(-0.52, tv + 0.02)]
        look.block(ctx, lambda: _rpoly(ctx, tl, L * 0.008), red, shadow=False)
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


def car_front(ctx, x, y, w, kind='hatch', col='primary', driver=True, lights=0.0, drive='left', lift=0.0, shadow=True,
              elev=0.08, lean=0.0, roll=0.0):
    """The same car nose to the camera, on the ground at (x, y), w its width (width(kind, L) matches car() at
    length L): the windshield with the driver behind the wheel (screen right for a left-hand-drive car), headlights,
    grille, bumper, a blank plate, the hood seen a little from above (elev). lights 0..1; lean rolls the body as in
    a turn. Returns anchors: driver, head_r, plate (box), roof, hood, lamps, wheels, contacts."""
    L = w / _PLAN[kind]['W']
    A = car_angle(ctx, x, y, L, kind, col, yaw=math.pi / 2, elev=elev, roll=roll, driver=driver, lights=lights, lift=lift,
                  lean=lean, drive=drive, shadow=shadow)
    return _face_anchors(A, 'front')


def car_rear(ctx, x, y, w, kind='hatch', col='primary', driver=True, brake=0.0, drive='left', lift=0.0, shadow=True,
             elev=0.08, lean=0.0, roll=0.0):
    """The same car driving away, on the ground at (x, y), w its width: the rear window with the headrests and the
    driver on screen left (left-hand drive), a tail-light on each side, the bumper, a blank plate, the exhaust.
    brake 0..1; lean rolls the body as in a turn. Returns anchors: driver, head_r, plate (box), roof, tails, wheels,
    contacts."""
    L = w / _PLAN[kind]['W']
    A = car_angle(ctx, x, y, L, kind, col, yaw=-math.pi / 2, elev=elev, roll=roll, driver=driver, brake=brake, lift=lift,
                  lean=lean, drive=drive, shadow=shadow)
    return _face_anchors(A, 'rear')


def _face_anchors(A, end):
    """the anchors of a front or rear view from car_angle's: the plate as a box"""
    out = dict(A)
    pl = A['plate'].get(end)
    if pl:
        xs = [p[0] for p in pl]; ys = [p[1] for p in pl]
        out['plate'] = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
    else:
        out['plate'] = None
    return out


def bus(ctx, x, y, L, col='secondary', roll=0.0, facing=1, lights=0.0, riders=None, door=0.0, shadow=True, side='kerb',
        rear_door=0.0):
    """A city bus from the side, on the ground at (x, y), L its length: a row of windows, two doors on the kerb side,
    a blank route box over the windshield. riders: a function (ctx, i, x, y, r) called for each window (the film's
    heads), True for plain busts, None for empty seats. door 0..1 folds the front door open (each leaf folds in two
    panels, inward), rear_door the back one. side='street' shows the
    side without doors (what the camera sees of a bus on the far side of the road, where traffic keeps right). Returns anchors:
    route (box), panel (the blank side under the windows), windows [(x, y, w, h)], door (box), roof, top."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    body_col = s.col(col)
    rw = L * _AXLES['bus'][1]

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
        for u in _AXLES['bus'][0]:
            C.circle(ctx, P(u, 0)[0], y - rw, rw * 1.25, C.mixc(s.ink, body_col, 0.18))
    wins, doors, route, dxy = _bus_side(ctx, P, box, L, body_col, side, riders, door, rear_door)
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
    for u in _AXLES['bus'][0]:
        wheel(ctx, P(u, 0)[0], y - rw, rw, roll * f, spokes=6)
    return {'route': route, 'panel': box(-0.46, 0.155, 0.31, 0.09), 'windows': wins, 'door': doors[1],
            'roof': (x, y - 0.325 * L), 'top': y - 0.325 * L, 'driver': dxy}


def _bus_side(ctx, P, box, L, body_col, side, riders, door, rear_door, head=None):
    """the things on a bus's side, in the side view's coordinates (P(u, v), box(u0, v1, du, dv)): the windows and
    whoever sits at them, the driver's window, the doors (folding open), the route box. Returns (windows, doors,
    route, driver)."""
    s = look.S()
    head = head or bust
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
                head(ctx, hx_, hy_, r_)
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
        head(ctx, dxy[0], dxy[1], L * 0.02)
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
        op = C.smooth(C.clamp(door if di == 1 else rear_door))
        if op > 0.002:
            _fold_door(ctx, b, op, body_col, inside, L)
            continue
        for leaf in (0, 1):
            lw_ = b[2] / 2 * (1 - 0.82 * op)
            lx = b[0] if leaf == 0 else b[0] + b[2] - lw_
            C.rect(ctx, lx + 1, b[1] + 1, max(lw_ - 2, 1), b[3] - 2, C.mixc(body_col, s.paper, 0.12), L * 0.004)
            C.rect(ctx, lx + lw_ * 0.18, b[1] + b[3] * 0.08, lw_ * 0.64, b[3] * 0.5, C.mixc(inside, _tone('sky'), 0.25), L * 0.003)
    route = box(0.36, 0.318, 0.09, 0.028)
    C.rect(ctx, *route, C.mixc(s.ink, s.muted, 0.1), L * 0.004)
    return wins, doors, route, dxy


def _fold_door(ctx, b, op, body_col, inside, L):
    """a bus doorway (box b) whose two leaves fold inward in two panels each, op 0..1 open: the step and the pole
    behind, each panel narrowing as it turns, the fold line further away (a little shorter), one panel lit, one in
    shade. At op 0 it is the closed door exactly: two leaves, one pane of glass each."""
    s = look.S()
    x0, y0, w, h = b
    metal = _tone('metal')
    C.rect(ctx, x0 + 1, y0 + h * 0.8, w - 2, h * 0.08, C.mixc(inside, s.muted, 0.3))                 # the steps
    C.rect(ctx, x0 + 1, y0 + h * 0.9, w - 2, h * 0.08, C.mixc(inside, s.muted, 0.45))
    C.line(ctx, [(x0 + w / 2, y0 + h * 0.06), (x0 + w / 2, y0 + h * 0.8)], C.mixc(metal, s.ink, 0.15), L * 0.004)
    a = 1.35 * op
    sa = math.sin(a)
    lw = w / 2 - 1                                              # a leaf, as the closed door draws it
    pw = lw / 2
    leaf_c = C.mixc(body_col, s.paper, 0.12)
    pane = C.mixc(inside, _tone('sky'), 0.25)
    for hx, dx in ((x0 + 1, 1), (x0 + w - 1, -1)):
        e1 = hx + dx * pw * math.cos(a)
        e2 = hx + dx * 2 * pw * math.cos(a)
        kf = 1 - 0.1 * sa                                       # the fold line is further in: a little shorter
        top, bot = y0 + 1, y0 + h - 1
        mid = (top + bot) / 2
        for pa, pb, ka, kb, tone_, g0, g1 in ((hx, e1, 1.0, kf, C.mixc(leaf_c, C.mixc(body_col, s.ink, 0.2), sa), 0.36, 1.0),
                                              (e1, e2, kf, 1.0, C.mixc(leaf_c, C.mixc(body_col, s.paper, 0.2), sa), 0.0, 0.64)):
            if abs(pb - pa) < 0.5:
                continue

            def at(f, v, ka=ka, kb=kb, pa=pa, pb=pb):
                kk = ka + (kb - ka) * f
                return (pa + (pb - pa) * f, mid + (v - mid) * kk)
            C.poly(ctx, [at(0, top), at(1, top), at(1, bot), at(0, bot)]); C.fill(ctx, tone_)
            gy0, gy1 = y0 + h * 0.08, y0 + h * 0.58
            C.poly(ctx, [at(g0, gy0), at(g1, gy0), at(g1, gy1), at(g0, gy1)]); C.fill(ctx, pane)
        ctx.new_path(); ctx.move_to(*(e1, mid - (mid - top) * kf)); ctx.line_to(e1, mid + (bot - mid) * kf)
        C.stroke(ctx, C.alpha(s.ink, 0.3 * C.clamp(op * 8)), L * 0.002)


def truck(ctx, x, y, L, col='accent', box_col='paper', roll=0.0, facing=1, lights=0.0, driver=True, shadow=True):
    """A box truck from the side, on the ground at (x, y), L its length: a cab with the driver and a tall cargo box
    whose side is blank for the film's sign. Returns anchors: panel (the box's side), driver, head_r, back (the middle
    of the rear doors, where a delivery comes out), roof, top."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    cab_col = s.col(col)
    rw = L * _AXLES['truck'][1]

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
    for u in _AXLES['truck'][0]:
        wheel(ctx, P(u, 0)[0], y - rw, rw, roll * f, spokes=6)
    return {'panel': (panel[0] + L * 0.03, panel[1] + L * 0.03, panel[2] - L * 0.06, panel[3] - L * 0.06), 'driver': dxy,
            'head_r': head_r, 'back': P(-0.5, 0.3), 'roof': (P(-0.15, 0)[0], y - 0.5 * L), 'top': y - 0.5 * L}


def _spoked(ctx, x, y, r, roll, col, n=12):
    """a thin wheel with wire spokes (a bicycle, a motorbike with n fewer)"""
    s = look.S()
    ctx.new_path(); ctx.arc(x, y, r * 0.93, 0, C.TAU); C.stroke(ctx, C.mixc(s.ink, s.muted, 0.18), r * 0.14)
    a0 = roll / max(r, 1e-3)
    _note(ctx, 'wheel', x, y, r, a0)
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
    (ur_, uf_), rk = _AXLES['bicycle']
    r = L * rk
    metal = _tone('metal')

    def P(u, v):
        return (x + f * u * L, y - v * L)

    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.5, L * 0.03, 0.25)
    rear, front = P(ur_, rk), P(uf_, rk)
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
    (ur_, uf_), rk = _AXLES['motorbike']
    rw = L * rk

    def P(u, v):
        return (x + f * u * L, y - v * L)

    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.52, L * 0.035, 0.28)
    rear, front = P(ur_, rk), P(uf_, rk)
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


def roof_kit(ctx, a, L, kind='taxi', t=0.0, on=1.0, facing=1):
    """What a service car wears on its roof, drawn on the anchors a that car() returned (L the car's length). kind:
    'taxi' (a blank lit box), 'police' (a light bar, two colours flashing in turn while on > 0), 'ambulance' (one
    beacon turning), 'rack' (two bars: stand a parcel or a board on the returned `top`). Returns anchors: box, top."""
    s = look.S()
    rx, ry = a['roof']
    if kind == 'taxi':
        b = (rx - L * 0.06, ry - L * 0.05, L * 0.12, L * 0.045)
        if on > 0.01:
            _glow(ctx, rx, b[1] + b[3] / 2, L * 0.1, s.accent, 0.4 * on)
        look.block(ctx, lambda: C.rrect(ctx, *b, L * 0.012), C.mixc(s.paper, s.accent, 0.25 + 0.5 * on), shadow=False)
        C.rect(ctx, rx - L * 0.02, ry - L * 0.008, L * 0.04, L * 0.01, C.mixc(s.ink, s.muted, 0.3))
        return {'box': (b[0] + L * 0.012, b[1] + L * 0.008, b[2] - L * 0.024, b[3] - L * 0.016), 'top': (rx, b[1])}
    if kind == 'police':
        b = (rx - L * 0.085, ry - L * 0.034, L * 0.17, L * 0.03)
        k = 0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.6)
        left, right = C.smooth(k) * on, C.smooth(1 - k) * on
        ca, cb = _tone('alarm'), s.primary
        if on > 0.01:
            _glow(ctx, b[0] + b[2] * 0.25, b[1], L * 0.16, ca, 0.6 * left)
            _glow(ctx, b[0] + b[2] * 0.75, b[1], L * 0.16, cb, 0.6 * right)
        C.rect(ctx, b[0], b[1], b[2] / 2, b[3], C.mixc(C.mixc(ca, s.ink, 0.45), C.mixc(ca, s.paper, 0.3), left), L * 0.01)
        C.rect(ctx, b[0] + b[2] / 2, b[1], b[2] / 2, b[3], C.mixc(C.mixc(cb, s.ink, 0.45), C.mixc(cb, s.paper, 0.3), right), L * 0.01)
        C.rect(ctx, rx - L * 0.012, b[1], L * 0.024, b[3], C.mixc(s.paper, s.ink, 0.2))
        return {'box': b, 'top': (rx, b[1])}
    if kind == 'ambulance':
        r = L * 0.022
        k = (0.5 + 0.5 * math.sin(t * 2 * math.pi * 1.3)) * on
        ca = _tone('alarm')
        if on > 0.01:
            _glow(ctx, rx, ry - r, L * 0.2, ca, 0.65 * k)
        C.rect(ctx, rx - r * 1.3, ry - r * 0.5, r * 2.6, r * 0.6, C.mixc(s.ink, s.muted, 0.3), r * 0.2)
        look.block(ctx, lambda: C.rrect(ctx, rx - r, ry - r * 2.3, r * 2, r * 2, r * 0.8), C.mixc(C.mixc(ca, s.ink, 0.35), C.mixc(ca, s.paper, 0.35), k), shadow=False)
        return {'box': (rx - r, ry - r * 2.3, r * 2, r * 2), 'top': (rx, ry - r * 2.3)}
    metal = _tone('metal')
    for dx in (-0.1, 0.1):
        C.rect(ctx, rx + dx * L - L * 0.008, ry - L * 0.03, L * 0.016, L * 0.034, C.mixc(metal, s.ink, 0.3))
    C.rect(ctx, rx - L * 0.16, ry - L * 0.038, L * 0.32, L * 0.014, metal, L * 0.006)
    return {'box': (rx - L * 0.16, ry - L * 0.038, L * 0.32, L * 0.014), 'top': (rx, ry - L * 0.038)}


def _limb(ctx, a, b, length, bend, col, w):
    """a two-part limb from a to b whose parts add up to `length`: the joint goes to the `bend` side (1 or -1)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(1e-3, min(math.hypot(dx, dy), length * 0.999))
    hgt = math.sqrt(max((length / 2) ** 2 - (d / 2) ** 2, 0))
    mx, my = a[0] + dx / 2, a[1] + dy / 2
    nx, ny = -dy / math.hypot(dx, dy or 1e-3) if (dx or dy) else 0, dx / math.hypot(dx or 1e-3, dy) if (dx or dy) else 0
    j = (mx + nx * hgt * bend, my + ny * hgt * bend)
    C.line(ctx, [a, j, b], col, w)
    return j


def rider(ctx, a, L, col='secondary', facing=1, helmet='ink', skin=None, lean=0.0):
    """A plain rider on the anchors a that bicycle() or motorbike() returned (L that vehicle's length): hips on the
    saddle, hands on the grip, feet on the pedals (they turn with the wheels) or the peg, a helmet. A stand-in for the
    film's own character; lean (-1..1) tips the body back or forward. Returns anchors: head, head_r, hip, shoulder."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    body = s.col(col)
    sk = s.col(skin) if skin else C.mixc(s.paper, s.accent, 0.2)
    legs = C.mixc(s.ink, s.muted, 0.25)
    sx, sy = a['saddle']
    gx, gy = a['grip']
    reach = abs(gx - sx)
    hip = (sx, sy - L * 0.02)
    sh = (sx + f * reach * (0.42 + 0.2 * lean), sy - reach * 0.92)
    w = reach * 0.17
    feet = a['pedals'] if 'pedals' in a else [a['peg'], a['peg']]
    thigh = reach * 1.32 if 'pedals' in a else reach * 1.05
    _limb(ctx, hip, feet[1], thigh, -f, C.mixc(legs, s.ink, 0.25), w)                  # the far leg, behind the frame's near side
    arm = math.hypot(gx - sh[0], gy - sh[1]) * 1.05
    _limb(ctx, sh, (gx, gy), arm, f, C.mixc(body, s.ink, 0.25), w * 0.8)        # the far arm
    C.line(ctx, [hip, sh], body, w * 1.9)
    _limb(ctx, hip, feet[0], thigh, -f, legs, w)
    C.line(ctx, [(feet[0][0] - f * w * 0.5, feet[0][1] - w * 0.2), (feet[0][0] + f * w * 1.1, feet[0][1] - w * 0.2)], C.mixc(s.ink, s.muted, 0.1), w * 0.9)
    _limb(ctx, sh, (gx, gy), arm, f, body, w * 0.8)
    C.circle(ctx, gx, gy, w * 0.5, sk)
    hr = reach * 0.24
    hd = (sh[0] + f * hr * 0.35, sh[1] - hr * 1.35)
    C.line(ctx, [sh, hd], sk, w * 0.7)
    C.circle(ctx, *hd, hr, sk)
    if helmet:
        hc = s.col(helmet) if helmet != 'ink' else C.mixc(s.ink, s.muted, 0.15)
        with C.clip(ctx, lambda: ctx.rectangle(hd[0] - hr * 2, hd[1] - hr * 2, hr * 4, hr * 2.05)):
            C.circle(ctx, hd[0], hd[1], hr * 1.14, hc)
        C.rect(ctx, min(hd[0], hd[0] + f * hr * 1.5), hd[1] - hr * 0.08, hr * 1.5, hr * 0.2, hc, hr * 0.1)
    return {'head': hd, 'head_r': hr, 'hip': hip, 'shoulder': sh}


def train(ctx, x, y, L, cars=3, col='paper', stripe='primary', roll=0.0, facing=1, lights=0.0, riders=None, shadow=True):
    """A commuter train from the side, its wheels on the rail at y, x the middle, L the whole length: `cars` carriages
    with a row of windows, two doors each and a stripe, a sloped cab at the front (facing). riders as on the bus. Draw
    track() first. Returns anchors: windows [(x, y, w, h)], nose, roof (y), cars [(x of each carriage's middle)]."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    body_col, st = s.col(col), s.col(stripe)
    c = L / cars
    gap = c * 0.02
    hb, ht = 0.055, 0.3                                        # the body's bottom and shoulder, in carriage lengths
    inside = C.mixc(s.ink, body_col, 0.25)
    glass = C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2)
    metal = _tone('metal')
    wins, mids = [], []
    if shadow:
        C.soft_shadow(ctx, x, y, L * 0.52, c * 0.035, 0.28)
    for ci in range(cars):
        lead = ci == cars - 1                                   # the cab is the last one along the facing
        mx = x + f * (ci - (cars - 1) / 2) * c
        mids.append(mx)

        def P(u, v, mx=mx):
            return (mx + f * u * c, y - v * c)
        u0, u1 = -0.5 + gap / c, 0.5 - gap / c
        body = [P(u0, hb), P(u0, ht), P(u0 + 0.02, ht + 0.02), P(u1 - 0.02, ht + 0.02), P(u1, ht), P(u1, hb)]
        if lead:
            body = [P(u0, hb), P(u0, ht), P(u0 + 0.02, ht + 0.02), P(u1 - 0.2, ht + 0.02), P(u1 - 0.02, hb + 0.09), P(u1, hb + 0.03), P(u1, hb)]
            if lights > 0.01:
                lx, ly = P(u1 - 0.012, hb + 0.045)
                _beam(ctx, lx, ly, f, c * 0.7, c * 0.22, C.mixc(s.paper, s.accent, 0.35), lights)
        for u in (-0.36, -0.27, 0.27, 0.36):                    # the bogies' wheels, behind the skirt
            wheel(ctx, P(u, 0)[0], y - c * 0.03, c * 0.03, roll * f, hub='metal', spokes=4)
        C.rect(ctx, min(P(-0.42, 0)[0], P(-0.21, 0)[0]), y - c * 0.062, c * 0.21, c * 0.03, C.mixc(s.ink, s.muted, 0.25), c * 0.008)
        C.rect(ctx, min(P(0.21, 0)[0], P(0.42, 0)[0]), y - c * 0.062, c * 0.21, c * 0.03, C.mixc(s.ink, s.muted, 0.25), c * 0.008)
        if ci < cars - 1:
            jx = P(0.5, 0)[0]
            C.rect(ctx, jx - gap * 1.2, y - c * 0.26, gap * 2.4, c * 0.2, C.mixc(s.ink, s.muted, 0.2), gap * 0.4)
        look.block(ctx, lambda body=body: _rpoly(ctx, body, c * 0.018), body_col, shadow=False)
        with C.clip(ctx, lambda body=body: _rpoly(ctx, body, c * 0.018)):
            C.rect(ctx, mx - c, y - c * 0.135, c * 2, c * 0.035, st)
            C.rect(ctx, mx - c, y - c * 0.09, c * 2, c * 0.04, C.alpha(s.ink, 0.12))
            for u in ((-0.44, -0.33, -0.1, 0.01, 0.12) + (() if lead else (0.35,))):
                b = (min(P(u, 0)[0], P(u + 0.09, 0)[0]), y - c * 0.275, c * 0.09, c * 0.1)
                wins.append(b)
                with C.clip(ctx, lambda b=b: C.rrect(ctx, *b, c * 0.008)):
                    C.rect(ctx, *b, C.mixc(inside, C.mixc(s.paper, s.accent, 0.4), 0.75 * lights))
                    hx_, hy_, r_ = b[0] + b[2] / 2, b[1] + b[3] * 0.6, b[3] * 0.26
                    if riders is True and len(wins) % 3 != 1:
                        bust(ctx, hx_, hy_, r_)
                    elif callable(riders):
                        riders(ctx, len(wins) - 1, hx_, hy_, r_)
                    C.rect(ctx, *b, glass)
            for u in (-0.215, 0.235):
                b = (min(P(u, 0)[0], P(u + 0.085, 0)[0]), y - c * 0.285, c * 0.085, c * 0.215)
                C.rect(ctx, *b, C.mixc(body_col, s.ink, 0.35), c * 0.006)
                for q in (0, 1):
                    C.rect(ctx, b[0] + 1 + q * b[2] / 2, b[1] + 1, b[2] / 2 - 2, b[3] - 2, C.mixc(body_col, s.ink, 0.06), c * 0.004)
                    C.rect(ctx, b[0] + b[2] * (0.09 + 0.5 * q), b[1] + b[3] * 0.08, b[2] * 0.32, b[3] * 0.45, C.mixc(inside, _tone('sky'), 0.25), c * 0.003)
            if lead:
                ws = [P(u1 - 0.185, ht - 0.005), P(u1 - 0.055, hb + 0.115), P(u1 - 0.14, hb + 0.115), P(u1 - 0.24, ht - 0.005)]
                ctx.new_path(); _rpoly(ctx, ws, c * 0.008); C.fill(ctx, inside)
                d_ = P(u1 - 0.175, hb + 0.165)
                with C.clip(ctx, lambda ws=ws: _rpoly(ctx, ws, c * 0.008)):
                    bust(ctx, d_[0], d_[1], c * 0.022)
                ctx.new_path(); _rpoly(ctx, ws, c * 0.008); C.fill(ctx, glass)
        if lead:
            lx, ly = P(u1 - 0.012, hb + 0.045)
            lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
            look.block(ctx, lambda: C.rrect(ctx, lx - c * 0.012, ly - c * 0.012, c * 0.022, c * 0.024, c * 0.006), lamp, shadow=False)
            if lights > 0.01:
                _glow(ctx, lx, ly, c * 0.08, lamp, 0.55 * lights)
            nose = P(u1, hb + 0.05)
    return {'windows': wins, 'nose': nose, 'roof': y - c * 0.32, 'cars': mids, 'top': y - c * 0.32}


def track(ctx, y, x0=None, x1=None, scroll=0.0, h=None):
    """A railway track from the side: the rail's top is at y, sleepers and ballast under it, moving left as scroll
    grows. h: the height of the sleepers and ballast (default a hundredth of the frame's width and a bit)."""
    s = look.S()
    x0 = -80 if x0 is None else x0
    x1 = C.W + 80 if x1 is None else x1
    h = h or C.W * 0.012
    with C.bleed():
        C.rect(ctx, x0, y + h * 0.5, x1 - x0, h * 1.6, C.mixc(_tone('floor'), s.ink, 0.35))
        step = h * 2.6
        xx = x0 - (scroll % step)
        while xx < x1:
            C.rect(ctx, xx, y + h * 0.3, h * 1.1, h * 0.7, C.mixc(_tone('wood'), s.ink, 0.35), h * 0.1)
            xx += step
        C.rect(ctx, x0, y, x1 - x0, h * 0.38, C.mixc(_tone('metal'), s.ink, 0.25))
        C.rect(ctx, x0, y, x1 - x0, h * 0.1, C.alpha(s.paper, 0.35))
    return {'rail': y}


def plane(ctx, x, y, L, col='paper', tail='primary', facing=1, tilt=0.0, gear=0.0, lights=0.0, t=0.0, shadow=False):
    """An airliner from the side. It flies, so (x, y) is the middle of its body and L its length; tilt (radians, nose
    up positive) climbs or lands it; gear 0..1 lowers the wheels (then the ground is the returned `ground` y at tilt
    0); lights 0..1 blinks the beacons at night. Returns anchors: nose, tail, windows (box of the whole row), fin
    (the blank tail fin, for the film's mark), ground."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    body_col, tc = s.col(col), s.col(tail)
    metal = _tone('metal')
    R = L * 0.052
    ctx.save()
    ctx.translate(x, y); ctx.rotate(-tilt * f); ctx.translate(-x, -y)

    def P(u, v):
        return (x + f * u * L, y - v * L)

    if shadow:
        C.soft_shadow(ctx, x, y + L * 0.114, L * 0.45, L * 0.02, 0.22)             # where the wheels stand
    # the far wing and the far tailplane, a shade darker, behind the body
    far = C.mixc(body_col, s.ink, 0.25)
    C.poly(ctx, [P(0.06, 0.03), P(-0.13, 0.085), P(-0.18, 0.085), P(-0.08, 0.03)]); C.fill(ctx, far)
    C.poly(ctx, [P(-0.38, 0.02), P(-0.48, 0.075), P(-0.5, 0.075), P(-0.45, 0.02)]); C.fill(ctx, far)
    # the fin
    fin = [P(-0.33, 0.04), P(-0.455, 0.2), P(-0.5, 0.2), P(-0.47, 0.03)]
    look.block(ctx, lambda: _rpoly(ctx, fin, L * 0.012), tc, shadow=False)
    # the wheels, when down
    g = C.smooth(C.clamp(gear))
    if g > 0.01:
        for u, n in ((0.36, 1), (-0.075, 2)):
            for q in range(n):
                wx_, wy_ = P(u - q * 0.035, -0.052 - 0.045 * g)
                C.line(ctx, [P(u - q * 0.035, -0.04), (wx_, wy_)], C.mixc(metal, s.ink, 0.3), L * 0.008)
                wheel(ctx, wx_, wy_, L * 0.017, 0.0, spokes=4)
    # the body: a tube with a round nose and a tail that sweeps up
    body = [P(-0.5, 0.045), P(-0.36, 0.052), P(0.36, 0.052), P(0.46, 0.03), P(0.5, -0.008), P(0.455, -0.04), P(0.36, -0.052),
            P(-0.2, -0.052), P(-0.42, -0.012)]
    look.block(ctx, lambda: _rpoly(ctx, body, L * 0.03), body_col, shadow=False)
    with C.clip(ctx, lambda: _rpoly(ctx, body, L * 0.03)):
        C.rect(ctx, x - L, y + L * 0.012, 2 * L, L * 0.1, C.alpha(s.ink, 0.1))
        C.rect(ctx, x - L, y + L * 0.004, 2 * L, L * 0.012, tc)
    wb = (min(P(-0.3, 0)[0], P(0.33, 0)[0]), y - L * 0.03, L * 0.63, L * 0.018)
    n = 22
    for i in range(n):
        C.rect(ctx, wb[0] + (i + 0.2) * wb[2] / n, wb[1], wb[2] / n * 0.55, wb[3], C.mixc(C.mixc(s.ink, body_col, 0.25), C.mixc(s.paper, s.accent, 0.4), 0.8 * lights), L * 0.003)
    cw = [P(0.405, 0.03), P(0.445, 0.03), P(0.47, 0.008), P(0.41, 0.008)]
    ctx.new_path(); _rpoly(ctx, cw, L * 0.004); C.fill(ctx, C.mixc(s.ink, body_col, 0.2))
    for u in (0.34, -0.33):
        d = (min(P(u, 0)[0], P(u + 0.018, 0)[0]), y - L * 0.034, L * 0.018, L * 0.05)
        ctx.new_path(); C.rrect(ctx, *d, L * 0.004); C.stroke(ctx, C.alpha(s.ink, 0.25), L * 0.003)
    # the near tailplane, the near wing and its engine
    C.poly(ctx, [P(-0.37, 0.0), P(-0.49, -0.035), P(-0.515, -0.035), P(-0.45, 0.0)])
    C.fill(ctx, C.mixc(body_col, s.ink, 0.1))
    # (all of it clear of the runway, ahead of the wheels, which stand behind the engine in full view)
    eng = [P(0.05, -0.05), P(0.05, -0.097), P(-0.03, -0.089), P(-0.045, -0.056)]
    look.block(ctx, lambda: _rpoly(ctx, eng, L * 0.013), C.mixc(body_col, s.ink, 0.3), shadow=False)
    C.rect(ctx, min(P(0.038, 0)[0], P(0.053, 0)[0]), y + L * 0.048, L * 0.015, L * 0.051, tc, L * 0.005)
    wing = [P(0.075, -0.022), P(-0.175, -0.077), P(-0.232, -0.077), P(-0.1, -0.018)]
    C.poly(ctx, [P(-0.185, -0.074), P(-0.23, -0.074), P(-0.262, -0.03), P(-0.243, -0.03)]); C.fill(ctx, tc)       # the winglet turns up
    look.block(ctx, lambda: _rpoly(ctx, wing, L * 0.01), C.mixc(body_col, s.ink, 0.13), shadow=False)
    if lights > 0.01:
        k = C.smooth(C.clamp(0.2 + math.sin(t * 2 * math.pi * 0.7) * 1.2)) * lights
        _glow(ctx, *P(-0.03, 0.06), L * 0.05, _tone('alarm'), 0.8 * k)
        C.circle(ctx, *P(-0.03, 0.056), L * 0.006, C.alpha(_tone('alarm'), 0.3 + 0.7 * k))
        _glow(ctx, *P(-0.25, -0.035), L * 0.035, s.paper, 0.7 * (1 - k) * lights)
    ctx.restore()
    return {'nose': P(0.5, -0.008), 'tail': P(-0.5, 0.045), 'windows': wb, 'fin': (min(P(-0.47, 0)[0], P(-0.4, 0)[0]), y - L * 0.17, L * 0.07, L * 0.1),
            'ground': y + L * (0.052 + 0.045 + 0.017)}


def _plan_path(ctx, x0, x1, hw, rf, rb):
    """a plan outline from x0 (tail) to x1 (nose), half width hw, the nose corners rounded by rf, the tail ones by rb"""
    ctx.new_sub_path()
    ctx.arc(x1 - rf, -hw + rf, rf, -math.pi / 2, 0)
    ctx.arc(x1 - rf, hw - rf, rf, 0, math.pi / 2)
    ctx.arc(x0 + rb, hw - rb, rb, math.pi / 2, math.pi)
    ctx.arc(x0 + rb, -hw + rb, rb, math.pi, 1.5 * math.pi)
    ctx.close_path()


def _shadow_step(ctx, L, heading):
    """move the vehicle's local frame (turned by heading) so its shadow falls down and to the right on the screen,
    whichever way it points"""
    ch, sh_ = math.cos(heading), math.sin(heading)
    dx, dy = L * 0.02, L * 0.03
    ctx.translate(ch * dx + sh_ * dy, -sh_ * dx + ch * dy)


def _top_shadow(ctx, L, hw, x0=None, x1=None, r=None, heading=0.0):
    """the soft shadow a vehicle seen from above casts down and to the right on the screen (draw inside its local
    frame, turned by heading)"""
    s = look.S()
    x0 = -L / 2 if x0 is None else x0
    x1 = L / 2 if x1 is None else x1
    ctx.save(); _shadow_step(ctx, L, heading)
    ctx.new_path(); C.rrect(ctx, x0, -hw, x1 - x0, 2 * hw, r if r is not None else L * 0.08); C.fill(ctx, C.alpha(s.ink, 0.18))
    ctx.restore()


def car_top(ctx, x, y, L, col='primary', heading=0.0, lights=0.0, brake=0.0, kind='hatch', shadow=True, beams=True):
    """A car seen from straight above, its middle at (x, y), L its length, for maps and junctions seen from the sky.
    heading in radians: 0 points right, positive turns clockwise on screen. kind: hatch, sedan, suv, pickup, van: the
    same car as car() and car_angle() (its width, wheelbase, glass and roof from the same numbers). Returns anchors:
    roof (x, y), nose, tail, corners (its four plan corners on screen, for spacing and overlap checks). beams=False
    leaves out the headlight beams (draw every vehicle's with top_beams() first, under all the traffic)."""
    kind = kind if kind in _SIDE else 'hatch'
    k, p = _SIDE[kind], _PLAN[kind]
    sh = _car_shell(kind)
    s = look.S()
    body_col = s.col(col)
    hw = p['W'] / 2 * L
    rf, rb = L * 0.075, L * 0.055
    ctx.save()
    ctx.translate(x, y); ctx.rotate(heading)
    if shadow:
        _top_shadow(ctx, L, hw, r=L * 0.07, heading=heading)
    if lights > 0.01 and beams:
        for sy_ in (-1, 1):
            _beam(ctx, L * 0.48, sy_ * hw * 0.6, 1, L * 0.7, L * 0.22, C.mixc(s.paper, s.accent, 0.35), lights)
    dark = C.mixc(s.ink, s.muted, 0.2)
    tr = p['track'] * hw
    tw_ = p['tyre'] * p['W'] * L
    for u in k['wheels']:                       # the tyres (as long as the side view's) show a little past the sills
        for sy_ in (-1, 1):
            cy_ = sy_ * (hw + L * 0.012 - tw_ / 2)
            C.rect(ctx, (u - k['rw']) * L, cy_ - tw_ / 2, k['rw'] * L * 2, tw_, dark, L * 0.012)
            _note(ctx, 'tyre', u * L, cy_, k['rw'] * L)
    sill = min(v for _, v in k['body'])
    fu_, ru_ = sh.at(sill + 0.012)                              # the bumpers stand proud of the ends, as in car()
    metal = _tone('metal')
    look.block(ctx, lambda: _plan_path(ctx, (fu_ - 0.08) * L, (fu_ + 0.012) * L, hw * 0.96, rf * 0.9, rf * 0.9), metal, shadow=False)
    look.block(ctx, lambda: _plan_path(ctx, (ru_ - 0.012) * L, (ru_ + 0.08) * L, hw * 0.96, rb * 0.9, rb * 0.9), metal, shadow=False)
    look.block(ctx, lambda: _plan_path(ctx, -L / 2, L / 2, hw, rf, rb), body_col, shadow=False)
    glass = C.mixc(C.mixc(s.ink, body_col, 0.25), _tone('sky'), 0.25)
    belt = k['belt']
    vs = [v for _, v in k['body']]
    roof = max(vs)
    top_hw = p['top'] * hw - sh.d * L
    pil = p['pillar'] * L

    def half(v):
        return (sh.hw(v) - sh.d) * L - pil

    # the windshield and the rear glass, as they lie under the camera
    w0, w1 = p['ws']
    uw0, uw1 = sh.at(w0)[0] * L, sh.at(w1)[0] * L
    C.poly(ctx, [(uw0, -half(w0)), (uw0, half(w0)), (uw1, half(w1)), (uw1, -half(w1))]); C.fill(ctx, glass)
    r0_, r1_ = p['rear']
    ur0, ur1 = sh.at(r0_)[1] * L, sh.at(r1_)[1] * L
    if abs(ur1 - ur0) > L * 0.01:
        C.poly(ctx, [(ur0, -half(r0_)), (ur0, half(r0_)), (ur1, half(r1_)), (ur1, -half(r1_))]); C.fill(ctx, glass)
    # the side glass leaning in from the belt to the roof, between the pillars
    for g in k['glass']:
        us = [u for u, _ in g]
        gv = [v for _, v in g]
        a_, b_ = min(us) * L + L * 0.012, max(us) * L - L * 0.012
        hi_, lo_ = sh.hw(max(gv)) * L, sh.hw(min(gv)) * L
        for sy_ in (-1, 1):
            C.poly(ctx, [(a_, sy_ * hi_), (b_, sy_ * hi_), (b_, sy_ * lo_), (a_, sy_ * lo_)])
            C.fill(ctx, glass)
    # the roof over them, lit from above
    rs = [u for u, v in k['body'] if v >= roof - 0.012]
    ru0, ru1 = min(min(rs) * L, ur1 if abs(ur1 - ur0) > L * 0.01 else min(rs) * L), uw1
    look.block(ctx, lambda: C.rrect(ctx, ru0, -top_hw, ru1 - ru0, 2 * top_hw, L * 0.035), C.mixc(body_col, s.paper, 0.1), shadow=False)
    if kind == 'pickup':                                        # the open bed behind the cab
        bx0, bx1 = -0.488 * L, -0.088 * L
        C.rect(ctx, bx0, -(sh.hw(0.248) * L - L * 0.022), bx1 - bx0, 2 * (sh.hw(0.248) * L - L * 0.022), C.mixc(body_col, s.ink, 0.3), L * 0.012)
    mu = k['glass'][-1][-1][0] * L - L * 0.008
    for sy_ in (-1, 1):
        C.rect(ctx, mu - L * 0.012, sy_ * hw - (L * 0.034 if sy_ < 0 else 0), L * 0.026, L * 0.034, C.mixc(body_col, s.ink, 0.12), L * 0.008)
        lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
        C.rect(ctx, L * 0.466, sy_ * hw * 0.66 - L * 0.04, L * 0.026, L * 0.08, lamp, L * 0.01)
        C.rect(ctx, -L * 0.492, sy_ * hw * 0.7 - L * 0.035, L * 0.02, L * 0.07, C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake)), L * 0.008)
    ctx.restore()
    ch, sh_ = math.cos(heading), math.sin(heading)

    def pt(u, v):
        return (x + ch * u - sh_ * v, y + sh_ * u + ch * v)
    rmid = (ru0 + ru1) / 2
    return {'roof': pt(rmid, 0), 'nose': pt(L / 2, 0), 'tail': pt(-L / 2, 0),
            'corners': [pt(-L / 2, -hw), pt(L / 2, -hw), pt(L / 2, hw), pt(-L / 2, hw)]}


def _corners_of(x, y, heading, x0, x1, hw):
    """the four plan corners on screen of a box from x0 (tail) to x1 (nose), half width hw, turned by heading"""
    ch, sh_ = math.cos(heading), math.sin(heading)
    return [(x + ch * u - sh_ * v, y + sh_ * u + ch * v) for u, v in ((x0, -hw), (x1, -hw), (x1, hw), (x0, hw))]


BUS_W, TRUCK_W, MOTO_W, BIKE_W = 0.21, 0.31, 0.2, 0.18          # widths as parts of the length (seen from above)


def bus_top(ctx, x, y, L, col='secondary', heading=0.0, lights=0.0, brake=0.0, shadow=True, beams=True):
    """The bus seen from straight above, its middle at (x, y), L its length (the same bus as bus(): its wheels where
    the side view has them): the roof with its hatches and the cooling unit, the windshield's edge at the nose, the
    mirrors on their arms. heading as car_top. Returns anchors: roof, nose, tail, corners."""
    s = look.S()
    body = s.col(col)
    hw = BUS_W * L / 2
    ctx.save(); ctx.translate(x, y); ctx.rotate(heading)
    if shadow:
        _top_shadow(ctx, L, hw, r=L * 0.03, heading=heading)
    if lights > 0.01 and beams:
        for sy_ in (-1, 1):
            _beam(ctx, L * 0.49, sy_ * hw * 0.6, 1, L * 0.45, L * 0.12, C.mixc(s.paper, s.accent, 0.35), lights)
    dark = C.mixc(s.ink, s.muted, 0.2)
    us, rk = _AXLES['bus']
    for u in us:
        for sy_ in (-1, 1):
            C.rect(ctx, (u - rk) * L, sy_ * (hw + L * 0.004) - L * 0.009, 2 * rk * L, L * 0.018, dark, L * 0.006)
            _note(ctx, 'tyre', u * L, sy_ * (hw + L * 0.004), rk * L)
    metal = _tone('metal')
    for sy_ in (-1, 1):                                         # the mirrors reach forward on their arms
        C.line(ctx, [(L * 0.47, sy_ * hw * 0.9), (L * 0.505, sy_ * (hw + L * 0.012))], C.mixc(metal, s.ink, 0.3), L * 0.005)
        C.rect(ctx, L * 0.495, sy_ * (hw + L * 0.012) - L * 0.008, L * 0.014, L * 0.016, C.mixc(body, s.ink, 0.25), L * 0.004)
    look.block(ctx, lambda: _plan_path(ctx, -L / 2, L / 2, hw, L * 0.035, L * 0.025), body, shadow=False)
    glass = C.mixc(C.mixc(s.ink, body, 0.25), _tone('sky'), 0.25)
    C.poly(ctx, [(L * 0.455, -hw * 0.86), (L * 0.49, -hw * 0.7), (L * 0.49, hw * 0.7), (L * 0.455, hw * 0.86)]); C.fill(ctx, glass)
    look.block(ctx, lambda: C.rrect(ctx, -L * 0.48, -hw * 0.86, L * 0.925, hw * 1.72, L * 0.02), C.mixc(body, s.paper, 0.1), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, -L * 0.36, -hw * 0.55, L * 0.17, hw * 1.1, L * 0.012), C.mixc(metal, s.paper, 0.2), shadow=False)
    for q in range(4):                                          # the cooling unit's grilles
        C.line(ctx, [(-L * 0.345 + q * L * 0.045, -hw * 0.4), (-L * 0.345 + q * L * 0.045, hw * 0.4)], C.alpha(s.ink, 0.25), L * 0.004)
    for u in (-0.08, 0.22):                                     # two roof hatches
        C.rect(ctx, u * L, -hw * 0.32, L * 0.06, hw * 0.64, C.mixc(glass, s.paper, 0.15), L * 0.008)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    for sy_ in (-1, 1):
        C.rect(ctx, L * 0.488, sy_ * hw * 0.72 - L * 0.012, L * 0.012, L * 0.024, lamp, L * 0.004)
        C.rect(ctx, -L * 0.498, sy_ * hw * 0.76 - L * 0.014, L * 0.01, L * 0.028, C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake)), L * 0.004)
    ctx.restore()
    cs = _corners_of(x, y, heading, -L / 2, L / 2, hw)
    ch, sh_ = math.cos(heading), math.sin(heading)
    return {'roof': (x, y), 'nose': (x + ch * L / 2, y + sh_ * L / 2), 'tail': (x - ch * L / 2, y - sh_ * L / 2), 'corners': cs}


def truck_top(ctx, x, y, L, col='accent', box_col='paper', heading=0.0, lights=0.0, brake=0.0, shadow=True, beams=True):
    """The box truck seen from straight above, its middle at (x, y), L its length (the same truck as truck(): the
    cargo box from the tail to 0.2 of the way, the cab ahead of it): the box's ribbed roof, the cab's roof, its
    windshield and hood, the mirrors. heading as car_top. Returns anchors: roof (the box's middle, for a sign seen
    from the sky), nose, tail, corners."""
    s = look.S()
    cab = s.col(col)
    hw = TRUCK_W * L / 2
    chw = hw * 0.92
    ctx.save(); ctx.translate(x, y); ctx.rotate(heading)
    if shadow:
        _top_shadow(ctx, L, hw, r=L * 0.02, heading=heading)
    if lights > 0.01 and beams:
        for sy_ in (-1, 1):
            _beam(ctx, L * 0.49, sy_ * chw * 0.6, 1, L * 0.5, L * 0.14, C.mixc(s.paper, s.accent, 0.35), lights)
    dark = C.mixc(s.ink, s.muted, 0.2)
    us, rk = _AXLES['truck']
    for u in us:
        for sy_ in (-1, 1):
            C.rect(ctx, (u - rk) * L, sy_ * (hw + L * 0.004) - L * 0.012, 2 * rk * L, L * 0.024, dark, L * 0.008)
            _note(ctx, 'tyre', u * L, sy_ * (hw + L * 0.004), rk * L)
    for sy_ in (-1, 1):
        C.line(ctx, [(L * 0.37, sy_ * chw * 0.95), (L * 0.39, sy_ * (hw + L * 0.03))], C.mixc(_tone('metal'), s.ink, 0.3), L * 0.005)
        C.rect(ctx, L * 0.378, sy_ * (hw + L * 0.03) - L * 0.01, L * 0.024, L * 0.02, C.mixc(cab, s.ink, 0.25), L * 0.005)
    look.block(ctx, lambda: _plan_path(ctx, L * 0.215, L / 2, chw, L * 0.05, L * 0.015), cab, shadow=False)
    glass = C.mixc(C.mixc(s.ink, cab, 0.25), _tone('sky'), 0.25)
    C.poly(ctx, [(L * 0.36, -chw * 0.86), (L * 0.448, -chw * 0.8), (L * 0.448, chw * 0.8), (L * 0.36, chw * 0.86)]); C.fill(ctx, glass)
    look.block(ctx, lambda: C.rrect(ctx, L * 0.228, -chw * 0.86, L * 0.135, chw * 1.72, L * 0.02), C.mixc(cab, s.paper, 0.12), shadow=False)
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    for sy_ in (-1, 1):
        C.rect(ctx, L * 0.486, sy_ * chw * 0.72 - L * 0.016, L * 0.012, L * 0.032, lamp, L * 0.004)
    bc = s.col(box_col)
    look.block(ctx, lambda: C.rrect(ctx, -L * 0.5, -hw, L * 0.7, 2 * hw, L * 0.012), bc, shadow=False)
    for q in range(1, 9):                                       # the roof's ribs
        u = -L * 0.5 + q * L * 0.7 / 9
        C.line(ctx, [(u, -hw * 0.94), (u, hw * 0.94)], C.alpha(s.ink, 0.08), L * 0.005)
    for sy_ in (-1, 1):
        C.rect(ctx, -L * 0.498, sy_ * hw * 0.8 - L * 0.016, L * 0.01, L * 0.032, C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake)), L * 0.004)
    ctx.restore()
    ch, sh_ = math.cos(heading), math.sin(heading)
    return {'roof': (x - ch * L * 0.15, y - sh_ * L * 0.15), 'nose': (x + ch * L / 2, y + sh_ * L / 2),
            'tail': (x - ch * L / 2, y - sh_ * L / 2), 'corners': _corners_of(x, y, heading, -L / 2, L / 2, hw)}


def _rider_top(ctx, L, seat_u, grip_u, grip_hw, col, helmet, lean=0.0):
    """a rider seen from above in the vehicle's frame: shoulders over the seat, arms to the grips, the helmet"""
    s = look.S()
    body = s.col(col)
    hc = s.col(helmet) if helmet != 'ink' else C.mixc(s.ink, s.muted, 0.15)
    sx = seat_u * L + L * 0.06 + lean * L * 0.05
    sw = L * 0.12
    for sy_ in (-1, 1):
        C.line(ctx, [(sx, sy_ * sw * 0.8), ((sx + grip_u * L) / 2 + L * 0.02, sy_ * (sw * 0.85 + grip_hw) / 2 + sy_ * L * 0.02),
                     (grip_u * L, sy_ * grip_hw)], C.mixc(body, s.ink, 0.15), L * 0.05)
        C.circle(ctx, grip_u * L, sy_ * grip_hw, L * 0.026, C.mixc(s.paper, s.accent, 0.2))
    look.block(ctx, lambda: C.oval(ctx, sx - L * 0.02, 0, L * 0.075, sw), body, shadow=False)
    look.block(ctx, lambda: ctx.arc(sx + L * 0.035, 0, L * 0.068, 0, C.TAU), hc, shadow=False)
    C.circle(ctx, sx + L * 0.05, -L * 0.018, L * 0.022, C.alpha(s.paper, 0.25))


def motorbike_top(ctx, x, y, L, col='primary', heading=0.0, lights=0.0, brake=0.0, box=False, rider=None, helmet='ink',
                  shadow=True, beams=True):
    """The motorbike seen from straight above, its middle at (x, y), L its length (the same bike as motorbike():
    its wheels, tank, seat and bars where the side view has them): tyres, tank, seat, handlebar with mirrors, the
    exhaust on its right. box=True adds the delivery box; rider a colour name sits a rider on it (helmet colour
    `helmet`). heading as car_top. Returns anchors: seat, grip, nose, tail, corners."""
    s = look.S()
    fc = s.col(col)
    dark = C.mixc(s.ink, s.muted, 0.2)
    metal = _tone('metal')
    hw = MOTO_W * L / 2
    ctx.save(); ctx.translate(x, y); ctx.rotate(heading)
    if shadow:
        ctx.save(); _shadow_step(ctx, L, heading)
        ctx.new_path(); C.rrect(ctx, -L * 0.47, -hw * 0.5, L * 0.94, hw, hw * 0.5); C.fill(ctx, C.alpha(s.ink, 0.16)); ctx.restore()
    if lights > 0.01 and beams:
        _beam(ctx, L * 0.42, 0, 1, L * 0.9, L * 0.3, C.mixc(s.paper, s.accent, 0.35), lights)
    (ur_, uf_), rk = _AXLES['motorbike']
    rw = L * rk
    for u, wd in ((ur_, 0.062), (uf_, 0.05)):                   # the tyres, fatter behind
        C.rect(ctx, u * L - rw, -L * wd / 2, rw * 2, L * wd, dark, L * wd / 2)
        _note(ctx, 'tyre', u * L, 0.0, rw)
    for u in (ur_, uf_):                                        # the mudguards over them
        C.rect(ctx, u * L - rw * 0.75, -L * 0.03, rw * 1.5, L * 0.06, C.mixc(fc, s.ink, 0.12), L * 0.03)
    C.line(ctx, [(L * 0.06, L * 0.05), (-L * 0.2, L * 0.07), (-L * 0.45, L * 0.07)], metal, L * 0.035)     # the exhaust (right side)
    look.block(ctx, lambda: C.rrect(ctx, -L * 0.1, -L * 0.07, L * 0.25, L * 0.14, L * 0.04), C.mixc(metal, s.ink, 0.35), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, -L * 0.43, -L * 0.045, L * 0.39, L * 0.09, L * 0.04), dark, shadow=False)       # the seat
    look.block(ctx, lambda: C.oval(ctx, L * 0.07, 0, L * 0.11, L * 0.065), fc, shadow=False)                             # the tank
    C.line(ctx, [(L * 0.02, -L * 0.02), (L * 0.13, -L * 0.012)], C.alpha(s.paper, 0.35), L * 0.012)
    if box:
        look.block(ctx, lambda: C.rrect(ctx, -L * 0.5, -L * 0.115, L * 0.23, L * 0.23, L * 0.02), s.paper, shadow=False)
        C.rect(ctx, -L * 0.48, -L * 0.095, L * 0.19, L * 0.19, C.alpha(s.ink, 0.06), L * 0.015)
    gu, ghw = 0.185, hw * 0.95
    C.line(ctx, [(gu * L, -ghw), (gu * L + L * 0.02, -ghw * 0.4), (gu * L + L * 0.02, ghw * 0.4), (gu * L, ghw)], metal, L * 0.018)
    for sy_ in (-1, 1):
        C.line(ctx, [(gu * L, sy_ * ghw * 0.82), (gu * L, sy_ * ghw)], dark, L * 0.03)
        C.line(ctx, [(gu * L + L * 0.02, sy_ * ghw * 0.55), (gu * L + L * 0.06, sy_ * ghw * 0.75)], metal, L * 0.008)
        C.circle(ctx, gu * L + L * 0.065, sy_ * ghw * 0.78, L * 0.016, C.mixc(fc, s.ink, 0.25))
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    look.block(ctx, lambda: C.rrect(ctx, L * 0.27, -L * 0.035, L * 0.03, L * 0.07, L * 0.012), lamp, shadow=False)
    C.rect(ctx, -L * 0.455, -L * 0.022, L * 0.014, L * 0.044, C.mixc(_tone('alarm'), s.ink, 0.2 * (1 - brake)), L * 0.005)
    if rider:
        _rider_top(ctx, L, -0.24, gu, ghw * 0.85, rider, helmet)
    ctx.restore()
    ch, sh_ = math.cos(heading), math.sin(heading)

    def pt(u):
        return (x + ch * u * L, y + sh_ * u * L)
    return {'seat': pt(-0.2), 'grip': pt(gu), 'nose': pt(0.5), 'tail': pt(-0.5),
            'corners': _corners_of(x, y, heading, -L / 2, L / 2, max(hw, L * 0.115 if box else 0))}


def bicycle_top(ctx, x, y, L, col='primary', heading=0.0, rider=None, helmet='ink', shadow=True):
    """The bicycle seen from straight above, its middle at (x, y), L its length (its wheels where bicycle() has them):
    two thin tyres, the frame's top tube, saddle, handlebar. rider a colour name sits a rider on it. heading as
    car_top. Returns anchors: seat, grip, nose, tail, corners."""
    s = look.S()
    fc = s.col(col)
    dark = C.mixc(s.ink, s.muted, 0.18)
    metal = _tone('metal')
    hw = BIKE_W * L / 2
    us, rk = _AXLES['bicycle']
    r = L * rk
    ctx.save(); ctx.translate(x, y); ctx.rotate(heading)
    if shadow:
        ctx.save(); _shadow_step(ctx, L, heading)
        ctx.new_path(); C.rrect(ctx, -L * 0.5, -L * 0.02, L, L * 0.04, L * 0.02); C.fill(ctx, C.alpha(s.ink, 0.16)); ctx.restore()
    for u in us:
        C.rect(ctx, u * L - r, -L * 0.014, r * 2, L * 0.028, dark, L * 0.014)
        _note(ctx, 'tyre', u * L, 0.0, r)
    C.line(ctx, [(us[0] * L, 0), (L * 0.17, 0)], fc, L * 0.024)
    C.line(ctx, [(-L * 0.04, -L * 0.035), (-L * 0.04, L * 0.035)], metal, L * 0.012)        # the cranks
    gu = 0.19
    C.line(ctx, [(gu * L - L * 0.02, -hw), (gu * L, -hw * 0.5), (gu * L, hw * 0.5), (gu * L - L * 0.02, hw)], metal, L * 0.016)
    for sy_ in (-1, 1):
        C.line(ctx, [(gu * L - L * 0.02, sy_ * hw * 0.78), (gu * L - L * 0.02, sy_ * hw)], dark, L * 0.026)
    look.block(ctx, lambda: C.rrect(ctx, -L * 0.2, -L * 0.03, L * 0.13, L * 0.06, L * 0.025), dark, shadow=False)
    if rider:
        _rider_top(ctx, L, -0.2, gu - 0.02, hw * 0.85, rider, helmet, 0.6)
    ctx.restore()
    ch, sh_ = math.cos(heading), math.sin(heading)

    def pt(u):
        return (x + ch * u * L, y + sh_ * u * L)
    return {'seat': pt(-0.14), 'grip': pt(gu), 'nose': pt(0.5), 'tail': pt(-0.5),
            'corners': _corners_of(x, y, heading, -L / 2, L / 2, hw)}


# ---------- one body for every view: the side profile swept across the width ----------
# A vehicle's numbers live in one place: its side profile (_SIDE, in units of its length) and its plan (_PLAN: the
# width, how much the glasshouse leans in, the track, where the glass and the lights are). The side view, the front
# and the rear, every angle in between and the view from above are all drawn from them, so one car keeps its length,
# its height, its wheelbase and its width in every view (the check measures it).
_PLAN = {
    'hatch': dict(W=.45, top=.66, track=.84, tyre=.12, ws=(.237, .343), rear=(.248, .343), lamp=.172, tail=.186,
                  pillar=.045),
    'sedan': dict(W=.43, top=.64, track=.84, tyre=.12, ws=(.235, .33), rear=(.238, .33), lamp=.172, tail=.184,
                  pillar=.045),
    'suv': dict(W=.46, top=.74, track=.84, tyre=.14, ws=(.278, .405), rear=(.282, .392), lamp=.21, tail=.222,
                pillar=.05),
    'pickup': dict(W=.44, top=.72, track=.84, tyre=.14, ws=(.266, .385), rear=(.27, .38), lamp=.2, tail=.21,
                   pillar=.05),
    'van': dict(W=.43, top=.9, track=.86, tyre=.12, ws=(.302, .44), rear=(.3, .42), lamp=.2, tail=.21, pillar=.05),
}


def width(kind='hatch', L=1.0):
    """the width of a car of length L: draw car_front and car_rear at this width to match car() at length L"""
    return _PLAN[kind]['W'] * L


def _bez(a, c1, c2, b, t):
    """a point on a cubic curve"""
    m = 1 - t
    return (m * m * m * a[0] + 3 * m * m * t * c1[0] + 3 * m * t * t * c2[0] + t * t * t * b[0],
            m * m * m * a[1] + 3 * m * m * t * c1[1] + 3 * m * t * t * c2[1] + t * t * t * b[1])


def _ring(pts, r, steps=4):
    """the outline _rpoly draws, as points: every corner rounded by r (less where an edge is short)"""
    n, out = len(pts), []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1 = math.hypot(p0[0] - p1[0], p0[1] - p1[1]) or 1e-6
        d2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) or 1e-6
        rr = min(r, d1 * 0.45, d2 * 0.45)
        a = (p1[0] + (p0[0] - p1[0]) * rr / d1, p1[1] + (p0[1] - p1[1]) * rr / d1)
        b = (p1[0] + (p2[0] - p1[0]) * rr / d2, p1[1] + (p2[1] - p1[1]) * rr / d2)
        c1 = (a[0] + (p1[0] - a[0]) * 0.6, a[1] + (p1[1] - a[1]) * 0.6)
        c2 = (b[0] + (p1[0] - b[0]) * 0.6, b[1] + (p1[1] - b[1]) * 0.6)
        out += [_bez(a, c1, c2, b, k / steps) for k in range(steps + 1)]
    clean = [out[0]]
    for p in out[1:]:                                           # drop the points that sit on the one before
        if math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-5:
            clean.append(p)
    if math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-5:
        clean.pop()
    return clean


def _area2(pts):
    """twice the signed area of a 2D polygon (positive: counter-clockwise with y up)"""
    return sum(pts[i - 1][0] * pts[i][1] - pts[i][0] * pts[i - 1][1] for i in range(len(pts)))


def _newell(P):
    """the (unnormalised) normal of a 3D polygon, from its points in order"""
    nx = ny = nz = 0.0
    for i in range(len(P)):
        (x0, y0, z0), (x1, y1, z1) = P[i - 1], P[i]
        nx += (y0 - y1) * (z0 + z1); ny += (z0 - z1) * (x0 + x1); nz += (x0 - x1) * (y0 + y1)
    return nx, ny, nz


def _hull(pts):
    """the convex hull of 2D points, counter-clockwise on screen"""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


class Cam:
    """an orthographic camera round a vehicle: yaw 0 sees its right side with the nose to screen right, pi/2 its
    front, -pi/2 its back, pi its left side; elev (radians) looks down from above. x, y: the screen point of the
    ground under the vehicle's middle; k: pixels a unit."""

    def __init__(self, x, y, k, yaw=0.0, elev=0.0):
        self.x, self.y, self.k = x, y, k
        self.cy, self.sy, self.ce, self.se = math.cos(yaw), math.sin(yaw), math.cos(elev), math.sin(elev)
        self.c = (self.sy * self.ce, self.cy * self.ce, self.se)

    def p(self, P):
        """screen point of the world point P = (X forward, Y to the right, Z up)"""
        X, Y, Z = P
        d = X * self.sy + Y * self.cy
        return (self.x + self.k * (X * self.cy - Y * self.sy), self.y - self.k * (Z * self.ce - d * self.se))

    def depth(self, P):
        """how near the camera P is (bigger is nearer)"""
        return P[0] * self.c[0] + P[1] * self.c[1] + P[2] * self.c[2]

    def faces(self, n):
        """does a surface with normal n face the camera?"""
        return n[0] * self.c[0] + n[1] * self.c[1] + n[2] * self.c[2] > 1e-9

    def ground(self):
        """the cairo matrix that maps the ground plane (X, Y) onto the screen"""
        import cairo
        k = self.k
        return cairo.Matrix(k * self.cy, k * self.se * self.sy, -k * self.sy, k * self.se * self.cy, self.x, self.y)


class Shell:
    """a body: a closed side profile (u, v) swept across the width, half-width hw(v) at each height, the glasshouse
    split from the lower body at the belt, the edges bevelled by d. Builds once; draw() projects it any way."""

    def __init__(self, prof, hw, belt, d=0.016, r=0.03, steps=4):
        ring = _ring(prof, r, steps)
        if _area2(ring) < 0:
            ring.reverse()                                     # counter-clockwise, v up: the outward normal is (dv, -du)
        cut = []                                               # add the two points where the outline crosses the belt
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            cut.append(a)
            if (a[1] - belt) * (b[1] - belt) < 0:
                k = (belt - a[1]) / (b[1] - a[1])
                cut.append((a[0] + (b[0] - a[0]) * k, belt))
        ring = cut
        n = len(ring)
        self.ring, self.hw, self.belt, self.d = ring, hw, belt, d
        nor = []
        for i in range(n):
            (u0, v0), (u1, v1), (u2, v2) = ring[i - 1], ring[i], ring[(i + 1) % n]
            e1 = (v1 - v0, -(u1 - u0)); e2 = (v2 - v1, -(u2 - u1))
            l1 = math.hypot(*e1) or 1; l2 = math.hypot(*e2) or 1
            nu, nv = e1[0] / l1 + e2[0] / l2, e1[1] / l1 + e2[1] / l2
            ln = math.hypot(nu, nv) or 1
            nor.append((nu / ln, nv / ln))
        V = []
        for (u, v), (nu, nv) in zip(ring, nor):
            h = hw(v)
            V += [(u - d * nu, h, v - d * nv), (u, h - d, v), (u, -(h - d), v), (u - d * nu, -h, v - d * nv)]
        self.V = V
        F = []                                                 # (vertex indices, tag, ring index)
        for i in range(n):
            j = (i + 1) % n
            A0, B0, C0, D0 = 4 * i, 4 * i + 1, 4 * i + 2, 4 * i + 3
            A1, B1, C1, D1 = 4 * j, 4 * j + 1, 4 * j + 2, 4 * j + 3
            F += [([A0, A1, B1, B0], 'bevel+', i), ([B0, B1, C1, C0], 'skin', i), ([C0, C1, D1, D0], 'bevel-', i)]
        hi = [i for i in range(n) if ring[i][1] >= belt - 1e-9]
        lo = [i for i in range(n) if ring[i][1] <= belt + 1e-9]
        for part, tag in ((lo, 'lo'), (hi, 'hi')):
            # each part is one run round the ring: start it where the run begins
            s = next((k for k in range(len(part)) if (part[k] - 1) % n not in part), 0)
            run = part[s:] + part[:s]
            F.append(([4 * i for i in run], 'side+' + tag, -1))
            F.append(([4 * i + 3 for i in run], 'side-' + tag, -1))
        # turn every face outward
        out = []
        for idx, tag, i in F:
            P = [V[q] for q in idx]
            nrm = _newell(P)
            if tag.startswith('side'):
                want = (0, 1 if tag[4] == '+' else -1, 0)
            else:
                (u0, v0), (u1, v1) = ring[i], ring[(i + 1) % n]
                ln = math.hypot(u1 - u0, v1 - v0) or 1
                want = ((v1 - v0) / ln, {'bevel+': 1, 'skin': 0, 'bevel-': -1}[tag], -(u1 - u0) / ln)
            if nrm[0] * want[0] + nrm[1] * want[1] + nrm[2] * want[2] < 0:
                idx = idx[::-1]
            out.append((idx, tag, i))
        self.F = out
        self.twin = {}
        for fi, (idx, _, _) in enumerate(out):
            for q in range(len(idx)):
                self.twin[(idx[q - 1], idx[q])] = fi

    def at(self, v, side=1):
        """(front u, back u) of the outline at height v: where the nose and the tail are at that height"""
        us = []
        R = self.ring
        for i in range(len(R)):
            (u0, v0), (u1, v1) = R[i], R[(i + 1) % len(R)]
            if (v0 - v) * (v1 - v) <= 0 and v0 != v1:
                us.append(u0 + (u1 - u0) * (v - v0) / (v1 - v0))
        return (max(us), min(us)) if us else (0.0, 0.0)

    def top(self, u):
        """the height of the outline's top at u"""
        vs = []
        R = self.ring
        for i in range(len(R)):
            (u0, v0), (u1, v1) = R[i], R[(i + 1) % len(R)]
            if (u0 - u) * (u1 - u) <= 0 and u0 != u1:
                vs.append(v0 + (v1 - v0) * (u - u0) / (u1 - u0))
        return max(vs) if vs else 0.0

    def pose(self, lift=0.0, pitch=0.0, roll=0.0, pivot=0.15, at=(0.0, 0.0, 0.0)):
        """a function moving body points on the springs: lift up, pitch nose down, roll toward the right side"""
        cp, sp, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
        ox, oy, oz = at

        def f(P):
            X, Y, Z = P[0] - ox, P[1] - oy, P[2] - pivot
            X, Z = X * cp + Z * sp, -X * sp + Z * cp
            Y, Z = Y * cr + Z * sr, -Y * sr + Z * cr
            return (X + ox, Y + oy, Z + pivot + lift)
        return f

    def draw(self, ctx, cam, col, move=None, tone=None):
        """draw the shell: its silhouette as one block of the look, then every face that sees the camera, shaded.
        Returns (the moved points, the faces that show, the screen points)."""
        s = look.S()
        V = [move(P) for P in self.V] if move else self.V
        S2 = [cam.p(P) for P in V]
        vis = []
        for idx, tag, i in self.F:
            vis.append(cam.faces(_newell([V[q] for q in idx])))
        nxt = {}
        for fi, (idx, tag, i) in enumerate(self.F):
            if not vis[fi]:
                continue
            for q in range(len(idx)):
                a, b = idx[q - 1], idx[q]
                g = self.twin.get((b, a))
                if g is None or not vis[g]:
                    nxt.setdefault(a, []).append(b)
        loops, seen = [], set()
        for a0 in list(nxt):
            for b0 in nxt[a0]:
                if (a0, b0) in seen:
                    continue
                loop, a, b = [a0], a0, b0
                while (a, b) not in seen:
                    seen.add((a, b)); loop.append(b)
                    a, b = b, next((c for c in nxt.get(b, []) if (b, c) not in seen), None)
                    if b is None:
                        break
                if len(loop) > 3:
                    loops.append([S2[q] for q in loop[:-1]])

        def sil():
            for lp in loops:
                ctx.move_to(*lp[0])
                for p in lp[1:]:
                    ctx.line_to(*p)
                ctx.close_path()
        if loops:
            look.block(ctx, sil, col, shadow=False)
        order = sorted((fi for fi in range(len(self.F)) if vis[fi]),
                       key=lambda fi: sum(cam.depth(V[q]) for q in self.F[fi][0]) / len(self.F[fi][0]))
        with C.clip(ctx, sil):
            for fi in order:
                idx, tag, i = self.F[fi]
                P = [V[q] for q in idx]
                nx, ny, nz = _newell(P)
                ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1
                c_ = (tone or _shade)(col, (nx / ln, ny / ln, nz / ln), tag, s)
                if c_ is None:
                    continue
                ctx.new_path(); C.poly(ctx, [S2[q] for q in idx])
                C.src(ctx, c_); ctx.fill_preserve(); ctx.set_line_width(0.8); ctx.stroke()
        return V, vis, S2, sil


def _shade(col, n, tag, s):
    """the colour of a face of the body from where it faces: lit from above, the sides plain, darker underneath"""
    nx, ny, nz = n
    if tag.startswith('side'):
        return C.mixc(col, s.paper, 0.06) if tag.endswith('hi') else col
    k = C.mixc(col, s.paper, 0.2 * max(nz, 0.0) ** 1.5)
    k = C.mixc(k, s.ink, 0.1 * max(0.0, 1 - nz) * (0.6 + 0.4 * abs(nx)))
    if tag != 'skin':
        k = C.mixc(k, s.paper, 0.1 * max(nz, 0.0) + 0.04)
    return k


_SHELLS = {}


def _car_shell(kind):
    """the car of this kind as a Shell (built once)"""
    if kind not in _SHELLS:
        k, p = _SIDE[kind], _PLAN[kind]
        vs = [v for _, v in k['body']]
        roof, sill, belt = max(vs), min(vs), k['belt']
        W = p['W']

        def hw(v, roof=roof, sill=sill, belt=belt, W=W, top=p['top']):
            if v <= belt:
                q = C.clamp((belt - v) / max(belt - sill, 1e-6))
                return W / 2 * (1 - 0.05 * q * q)
            q = C.clamp((v - belt) / max(roof - belt, 1e-6))
            return W / 2 * (0.95 + (top - 0.95) * q ** 0.85)
        _SHELLS[kind] = Shell(k['body'], hw, belt, d=0.016 if kind != 'van' else 0.02)
    return _SHELLS[kind]


def _poly3(ctx, cam, P, move=None):
    """add the screen polygon of 3D points P (moved on the springs first) to the path"""
    C.poly(ctx, [cam.p(move(q) if move else q) for q in P])


def _faces3(cam, P, hint, move=None):
    """does the 3D polygon P (on a surface whose outside points roughly along hint) face the camera?"""
    M = [move(q) for q in P] if move else P
    n = _newell(M)
    if n[0] * hint[0] + n[1] * hint[1] + n[2] * hint[2] < 0:
        n = (-n[0], -n[1], -n[2])
    return cam.faces(n)


def box3(ctx, cam, lo, hi, col, move=None, edge=None, faces=None):
    """a box from corner lo to corner hi (X, Y, Z) seen by cam: the faces that see the camera, far ones first, lit
    from above. faces: an optional dict tag -> colour for 'top', 'front', 'back', 'left', 'right'. Returns {tag:
    screen polygon} of the faces drawn, for what goes on them."""
    s = look.S()
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    F = {'top': ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
         'front': ([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0)),
         'back': ([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0)),
         'right': ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0)),
         'left': ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0))}
    out = []
    for tag, (P, hint) in F.items():
        if _faces3(cam, P, hint, move):
            M = [move(q) for q in P] if move else P
            out.append((sum(cam.depth(q) for q in M) / 4, tag, [cam.p(q) for q in M]))
    drawn = {}
    for _, tag, pts in sorted(out):
        c_ = (faces or {}).get(tag) or (C.mixc(s.col(col), s.paper, 0.14) if tag == 'top' else
                                        C.mixc(s.col(col), s.ink, 0.1) if tag in ('front', 'back') else s.col(col))
        look.block(ctx, lambda pts=pts: C.poly(ctx, pts), c_, shadow=False)
        if edge:
            ctx.new_path(); C.poly(ctx, pts); C.stroke(ctx, edge, 1.0)
        drawn[tag] = pts
    return drawn


def wheel3(ctx, cam, X, Y, r, tw, side, roll=0.0, steer=0.0, spokes=5, hub='metal', face=True):
    """a wheel seen by cam: a tyre of radius r and width tw centred on (X, Y) on the ground, its outside toward
    side (+1 the right); the rim and the spokes turn with roll (distance travelled, in the units of cam), steer turns
    it about the upright. Returns the screen point where it touches the ground."""
    s = look.S()
    tyre = C.mixc(s.ink, s.muted, 0.18)
    metal = s.col(hub) if hub in s.colors else _tone('metal')
    cs, ss = math.cos(steer), math.sin(steer)
    ax = (-ss * side, cs * side, 0.0)                         # the axle, pointing out of the car

    def ring(rad, off, n=28, a0=0.0):
        out = []
        for q in range(n):
            a = a0 + q * C.TAU / n
            fx, fz = rad * math.cos(a), -rad * math.sin(a)
            out.append((X + fx * cs + ax[0] * off, Y + fx * ss + ax[1] * off, r + fz))
        return out
    outer, inner = ring(r, tw / 2), ring(r, -tw / 2)
    hull = _hull([cam.p(q) for q in outer + inner])
    look.block(ctx, lambda: C.poly(ctx, hull), tyre, shadow=False)
    if _LOG is not None:
        low = max(q[1] for q in hull)
        ground = max(cam.p((X + ax[0] * o, Y + ax[1] * o, 0.0))[1] for o in (tw / 2, -tw / 2))
        cx_, cy_ = cam.p((X, Y, 0.0))
        _LOG.append(dict(what='wheel3', x=cam.p((X, Y, r))[0], y=low, r=r * cam.k, a=roll / max(r * cam.k, 1e-6), ground=ground,
                         cx=cx_, cy=cy_, yaw=math.atan2(cam.sy, cam.cy), elev=math.atan2(cam.se, cam.ce), k=cam.k, X=X, Y=Y))
    shows = cam.faces(ax)
    if face and shows:
        a0 = roll / max(r * cam.k, 1e-6)
        C.poly(ctx, [cam.p(q) for q in outer]); C.fill(ctx, C.mixc(tyre, s.paper, 0.04))
        C.poly(ctx, [cam.p(q) for q in ring(r * 0.62, tw / 2 + 1e-4)]); C.fill(ctx, metal)
        C.poly(ctx, [cam.p(q) for q in ring(r * 0.5, tw / 2 + 2e-4)]); C.fill(ctx, C.mixc(metal, s.ink, 0.45))
        sq = abs(ax[0] * cam.c[0] + ax[1] * cam.c[1] + ax[2] * cam.c[2])
        for q in range(spokes):
            a = a0 + q * C.TAU / spokes
            pa = [cam.p((X + rr * math.cos(a) * cs + ax[0] * (tw / 2 + 3e-4), Y + rr * math.cos(a) * ss + ax[1] * (tw / 2 + 3e-4),
                         r - rr * math.sin(a))) for rr in (r * 0.12, r * 0.54)]
            C.line(ctx, pa, metal, r * cam.k * 0.13 * max(0.35, sq ** 0.5))
        C.poly(ctx, [cam.p(q) for q in ring(r * 0.16, tw / 2 + 4e-4, 16)]); C.fill(ctx, metal)
    elif not shows:
        C.poly(ctx, [cam.p(q) for q in ring(r * 0.55, -tw / 2 - 1e-4, 20)]); C.fill(ctx, C.mixc(tyre, metal, 0.25))
    return cam.p((X, Y, 0.0))


def _plan_pts(sh, vo, z, e, side, wrap, inner, grow=0.0):
    """points round one corner of the body: the outline taken at height vo, set at height z, grown outward by grow:
    from the side wall `wrap` back from the end, round the bevel, to `inner` (0..1 of the half width) across the
    front (e=1) or the back (e=-1)"""
    fu, ru = sh.at(vo)
    u = (fu if e > 0 else ru) + e * grow
    h, d = sh.hw(vo) + grow, sh.d
    return [(u - e * (d + wrap), side * h, z), (u - e * d, side * h, z), (u - e * d * 0.3, side * (h - d * 0.3), z),
            (u, side * (h - d), z), (u, side * inner * (h - d), z)]


def _across(sh, v, end, a, b, n=6, vo=None, grow=0.0):
    """points straight across the front (end=1) or the back (end=-1) at height v (the outline taken at height vo),
    from a to b (-1..1 of the half width)"""
    fu, ru = sh.at(v if vo is None else vo)
    u = (fu if end > 0 else ru) + end * grow
    h = sh.hw(v if vo is None else vo) - sh.d + grow
    return [(u, h * (a + (b - a) * q / n), v) for q in range(n + 1)]


def _wrap(ctx, cam, top, bot, e, col, move, r=0.0, h=None):
    """fill the part of a band that faces the camera: top and bot are its edges as matching 3D points round the
    body (side wall, bevel, end, bevel, side wall); e the end it wraps (1 front, -1 back). Returns its screen polygon."""
    run = []
    for q in range(len(top) - 1):
        quad = [top[q], top[q + 1], bot[q + 1], bot[q]]
        my = (top[q][1] + top[q + 1][1]) / 2
        mu = (top[q][0] + top[q + 1][0]) / 2
        hh = max(abs(t_[1]) for t_ in top)
        sg = 1 if my >= 0 else -1
        if abs(my) > hh - 1e-6:
            hint = (0, sg, 0)
        elif abs(abs(top[q][1]) - abs(top[q + 1][1])) > 1e-9 and abs(top[q][0] - top[q + 1][0]) > 1e-9:
            hint = (e, sg, 0)
        else:
            hint = (e, 0, 0)
        if _faces3(cam, quad, hint, move):
            run.append(q)
    if not run:
        return None
    q0, q1 = min(run), max(run) + 1
    P = top[q0:q1 + 1] + bot[q0:q1 + 1][::-1]
    pts = [cam.p(move(t_)) for t_ in P]
    look.block(ctx, (lambda: _rpoly(ctx, pts, r)) if r else (lambda: C.poly(ctx, pts)), col, shadow=False)
    return pts


def _draw_band(ctx, cam, P, hint, col, move, r=0.0, out=None):
    """fill a 3D band if it faces the camera (its rounded screen polygon)"""
    if not _faces3(cam, P, hint, move):
        return None
    pts = [cam.p(move(q)) for q in P]
    look.block(ctx, (lambda: _rpoly(ctx, pts, r)) if r else (lambda: C.poly(ctx, pts)), col, shadow=False)
    if out is not None:
        out.append(pts)
    return pts


DOOR_OPEN = 1.1                                                 # how far a car door swings at door=1 (radians)


def _door_shape(kind):
    """the front door of a car of this kind in side units (u, v): its outline and its window, and its rear and
    front edges (the hinge is on the front edge)"""
    k = _SIDE[kind]
    ur, uf = k['seams'][-2][0], k['seams'][-1][0]
    g = k['glass'][-1]                                          # the front side window: rear-bottom, rear-top, front-top, front-bottom
    belt = k['belt']
    out = [(ur, 0.095), (uf, 0.095), (uf, belt), (g[3][0] + 0.014, g[3][1]), (g[2][0] + 0.008, g[2][1] + 0.012),
           (ur, g[1][1] + 0.012)]
    return out, list(g), ur, uf


def _holed(ctx, outer, hole, L):
    """path: a door panel (screen points) with its window cut out, so what is behind shows through the glass"""
    _rpoly(ctx, outer, L * 0.008)
    _rpoly(ctx, hole if (_area2(outer) > 0) != (_area2(hole) > 0) else hole[::-1], L * 0.012)


def _door_glass(ctx, wp, inside, ang, L):
    """the window of an opened door (screen points wp): clear glass while it is nearly shut, so whoever sits behind
    shows through as on the shut car, mirroring more of the sky the further it turns"""
    s = look.S()
    ctx.new_path(); _rpoly(ctx, wp, L * 0.012); C.fill(ctx, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2))
    ctx.new_path(); _rpoly(ctx, wp, L * 0.012); C.fill(ctx, C.alpha(C.mixc(inside, _tone('sky'), 0.3), C.clamp(math.sin(ang) * 1.6)))
    xs_ = [q[0] for q in wp]; ys_ = [q[1] for q in wp]
    x0, x1, y0, y1 = min(xs_), max(xs_), min(ys_), max(ys_)
    with C.clip(ctx, lambda: _rpoly(ctx, wp, L * 0.012)):
        C.poly(ctx, [(x0 + (x1 - x0) * 0.18, y1), (x0 + (x1 - x0) * 0.42, y0), (x0 + (x1 - x0) * 0.55, y0), (x0 + (x1 - x0) * 0.31, y1)])
        C.fill(ctx, C.alpha(s.paper, 0.13))


def _door_open(sh, kind, side, ang, uv, out=0.0):
    """3D points of (u, v) on the near door of this side, swung open by ang about the hinge on its front edge"""
    _, _, ur, uf = _door_shape(kind)
    ca, sa = math.cos(ang), math.sin(ang)
    pts = []
    for u, v in uv:
        y0 = side * (sh.hw(v) + out)
        du = u - uf
        pts.append((uf + du * ca, y0 - side * du * sa, v))
    return pts


def car_angle(ctx, x, y, L, kind='hatch', col='primary', yaw=0.75, elev=0.22, roll=0.0, driver=True, lights=0.0,
              brake=0.0, lift=0.0, pitch=0.0, lean=0.0, steer=0.0, door=0.0, drive='left', shadow=True):
    """The same car from any angle, on the ground at (x, y), L its length: yaw (radians) 0 shows its right side
    with the nose to screen right (as car()), pi/2 its front, -pi/2 its back, pi its left side; 0.75 is a front
    three-quarter and -0.75 a rear three-quarter. elev looks down from above (0.22 is a person's eye). roll turns
    the wheels (pixels travelled); lift (pixels), pitch (nose down) and lean (radians, toward the car's right, as in
    a left turn) move the body on its springs; steer (radians, toward the right) turns the front wheels; door 0..1
    opens the front door on the camera's side. driver as in car(); drive 'left' (the driver on the car's left) or
    'right'. Returns anchors: roof, hood, driver, head_r, wheels, contacts (where the tyres touch the ground), nose,
    tail, plate, lamps, tails, wheel_r, cam (the camera, to place more things on the car with cam.p), ahead (the
    screen step for one pixel of travel toward the nose: move x, y by d * ahead and pass roll=d, and the tyres roll
    without slipping)."""
    k, p = _SIDE[kind], _PLAN[kind]
    sh = _car_shell(kind)
    s = look.S()
    body = s.col(col)
    cam = Cam(x, y, L, yaw, elev)
    side = 1 if cam.c[1] >= 0 else -1                          # the side wall the camera sees (+1: the car's right)
    end = 1 if cam.c[0] >= 0 else -1                           # the end it sees (+1: the nose)
    W, rw, d = p['W'], k['rw'], sh.d
    move = sh.pose(lift / L, pitch, lean)
    belt = k['belt']
    vs = [v for _, v in k['body']]
    roof = max(vs)
    if shadow:
        ctx.save()
        g = Cam(x, y, L, yaw, max(elev, 0.05)).ground()
        ctx.transform(g)
        C.soft_shadow(ctx, 0, 0, 0.6, W * 0.72, 0.3)
        ctx.restore()
    hx_, hy_ = cam.p(move((0.5, 0, p['lamp'])))
    if lights > 0.01 and end > 0:
        beam_dir = 1 if cam.cy >= 0 else -1
        _beam(ctx, hx_, hy_, beam_dir, L * 0.9 * abs(cam.cy) + 1, L * 0.34, C.mixc(s.paper, s.accent, 0.35), lights * abs(cam.cy))
    track, tw = p['track'] * W / 2, p['tyre'] * W
    wheels = [(u, sg * track, sg, i == 1) for i, u in enumerate(k['wheels']) for sg in (-1, 1)]
    wheels.sort(key=lambda w: cam.depth((w[0], w[1], rw)))
    contacts = {}

    def mirror(sg, swing=0.0):
        """a door mirror on side sg: a stalk from the door, a rounded housing, its glass facing back; swing: the
        door it sits on is open that far"""
        mu = k['glass'][-1][-1][0] - 0.008                     # just ahead of the front side window, on the door
        h0 = sh.hw(belt + 0.008)
        mv = move
        if swing:
            uf_, yh = _door_shape(kind)[3], sg * sh.hw(belt + 0.02)
            ca, sa = math.cos(swing), math.sin(swing)
            mv = lambda P: move((uf_ + (P[0] - uf_) * ca + sg * sa * (P[1] - yh), yh - sg * (P[0] - uf_) * sa + (P[1] - yh) * ca, P[2]))
        box3(ctx, cam, (mu - 0.004, min(sg * h0, sg * (h0 + 0.022)), belt + 0.009), (mu + 0.005, max(sg * h0, sg * (h0 + 0.022)), belt + 0.016),
             C.mixc(body, s.ink, 0.35), mv)
        ms = _SHELLS.get('_mirror')
        if ms is None:
            ms = _SHELLS['_mirror'] = Shell([(-0.012, -0.012), (0.011, -0.012), (0.014, 0.012), (-0.012, 0.014)],
                                            lambda v: 0.019, 0.0, d=0.004, r=0.006, steps=2)
        yc = sg * (h0 + 0.038)
        mm = lambda P: mv((P[0] + mu, P[1] + yc, P[2] + belt + 0.02))
        ms.draw(ctx, cam, C.mixc(body, s.ink, 0.08), mm)
        gl_ = [(-0.0125, sg * 0.016, -0.009), (-0.0125, -sg * 0.016, -0.009), (-0.0125, -sg * 0.016, 0.011), (-0.0125, sg * 0.016, 0.011)]
        if _faces3(cam, gl_, (-1, 0, 0), mm):
            pts = [cam.p(mm(q)) for q in gl_]
            look.block(ctx, lambda: _rpoly(ctx, pts, L * 0.004), C.mixc(C.mixc(s.ink, body, 0.2), _tone('sky'), 0.35), shadow=False, outline=False)
    # which side walls face the camera (the wheels on a side that does not are behind the body)
    lo_n = _newell([move(sh.V[q]) for q in next(f_[0] for f_ in sh.F if f_[1] == 'side%slo' % ('+' if side > 0 else '-'))])
    near_shows = cam.faces(lo_n)
    # the far side first: its wheels, its mirror
    for w in wheels:
        if w[2] != side or not near_shows:
            contacts[(w[0], w[2])] = wheel3(ctx, cam, w[0], w[1], rw, tw, w[2], roll, steer if w[3] else 0.0)
    mirror(-side)
    V, vis, S2, sil = sh.draw(ctx, cam, body, move)
    tagvis = {}
    for fi, (idx, tag, i) in enumerate(sh.F):
        if tag.startswith('side'):
            tagvis[tag] = (vis[fi], [S2[q] for q in idx])
    lo_vis, lo_poly = tagvis['side%slo' % ('+' if side > 0 else '-')]
    hi_vis, hi_poly = tagvis['side%shi' % ('+' if side > 0 else '-')]
    if kind == 'pickup':                                       # the open bed: its rim, its walls in shade, its floor
        bu0, bu1, bz = -0.488, -0.088, 0.248
        hb = sh.hw(bz) - 0.022
        rim = [(bu0, -hb, bz), (bu1, -hb, bz), (bu1, hb, bz), (bu0, hb, bz)]
        if _faces3(cam, rim, (0, 0, 1), move):
            rp = [cam.p(move(q)) for q in rim]
            ctx.new_path(); C.poly(ctx, rp); C.fill(ctx, C.mixc(body, s.ink, 0.42))
            with C.clip(ctx, lambda: C.poly(ctx, rp)):
                fl = [cam.p(move((u_, y_, 0.12))) for u_, y_, _ in rim]
                ctx.new_path(); C.poly(ctx, fl); C.fill(ctx, C.mixc(body, s.ink, 0.28))
    dark = C.mixc(s.ink, body, 0.18)
    if lo_vis:                                                 # the wheel arches, cut into the side the camera sees
        with C.clip(ctx, lambda: C.poly(ctx, lo_poly)):
            for u in k['wheels']:
                ring_ = [cam.p(move((u + rw * 1.22 * math.cos(a), side * sh.hw(rw), rw - rw * 1.22 * math.sin(a))))
                         for a in [q * C.TAU / 32 for q in range(32)]]
                C.poly(ctx, ring_); C.fill(ctx, dark)
            # a soft shade toward the sill, as on the side view
            ya, yb = cam.p(move((0, side * sh.hw(belt), belt)))[1], cam.p(move((0, side * sh.hw(0.06), 0.06)))[1]
            if abs(yb - ya) > 1:
                ctx.set_source(C.lgrad(0, ya, 0, yb, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.2))]))
                C.poly(ctx, lo_poly); ctx.fill()
    # the side: door seams and the handle
    if lo_vis or hi_vis:
        seam = C.alpha(s.ink, 0.28)
        for u, v in k['seams']:
            a_, b_ = cam.p(move((u, side * (sh.hw(v) + 0.001), v))), cam.p(move((u, side * (sh.hw(0.095) + 0.001), 0.095)))
            C.line(ctx, [a_, b_], seam, L * 0.004)
        su = k['seams'][-2][0] if len(k['seams']) > 1 else k['seams'][0][0] - 0.2
        hu, hv = su + 0.045, belt - 0.03
        hp = [cam.p(move((hu + du_, side * (sh.hw(hv) + 0.002), hv + dv_))) for du_, dv_ in ((-0.016, -0.004), (0.016, -0.004), (0.016, 0.004), (-0.016, 0.004))]
        look.block(ctx, lambda: _rpoly(ctx, hp, L * 0.004), C.alpha(s.ink, 0.4), shadow=False, outline=False)
    for w in wheels:
        if w[2] == side and near_shows:
            contacts[(w[0], w[2])] = wheel3(ctx, cam, w[0], w[1], rw, tw, w[2], roll, steer if w[3] else 0.0)
    # glass, and the people seen through it (and through the doorway when the door is open)
    ang = DOOR_OPEN * C.smooth(C.clamp(door))
    dshape = _door_shape(kind)
    open_ = ang > 0.004 and lo_vis
    glass, holes = [], []
    for sg in (-1, 1):
        if tagvis['side%shi' % ('+' if sg > 0 else '-')][0]:
            for gi, g in enumerate(k['glass']):
                if open_ and sg == side and gi == len(k['glass']) - 1:
                    continue
                glass.append([(u, sg * (sh.hw(v) + 0.001), v) for u, v in g])
    if open_:
        holes.append([(u, side * (sh.hw(v) + 0.001), v) for u, v in dshape[0]])
    du, dv = k['driver']
    for which, (v0, v1) in (('ws', p['ws']), ('rear', p['rear'])):
        e = 1 if which == 'ws' else -1
        rows = [v0 + (v1 - v0) * q / 5 for q in range(6)]
        half = [sh.hw(v) - d - p['pillar'] for v in rows]
        uu = [sh.at(v)[0 if e > 0 else 1] + e * 0.001 for v in rows]
        P = [(u_, -h_, v_) for u_, h_, v_ in zip(uu, half, rows)] + [(u_, h_, v_) for u_, h_, v_ in zip(uu, half, rows)][::-1]
        if _faces3(cam, P, (e, 0, 0.6), move):
            glass.append(P)
    gl2 = [[cam.p(move(q)) for q in g] for g in glass]
    ho2 = [[cam.p(move(q)) for q in g] for g in holes]
    inside = C.mixc(s.ink, body, 0.22)
    head_r = 0.034
    dy = -0.22 * W * (1 if drive == 'left' else -1)            # left-hand drive: the driver sits on the car's left
    heads = []

    def glass_path():
        for g in gl2:
            _rpoly(ctx, g, L * 0.01)

    def seen_path():
        glass_path()
        for g in ho2:
            _rpoly(ctx, g, L * 0.006)
    if gl2 or ho2:
        ctx.new_path(); seen_path(); C.fill(ctx, inside)
        with C.clip(ctx, seen_path):
            seat = C.mixc(inside, s.muted, 0.35)
            things = []
            rows_ = [(du - 0.055, 0)] + ([(du - 0.28, 1)] if kind in ('hatch', 'sedan', 'suv') else [])
            for su, row in rows_:
                for sy_ in (-0.22 * W, 0.22 * W):
                    things.append(('seat', (su, sy_, dv - 0.03)))
            if open_:                                           # the seat cushion seen through the doorway
                things.append(('cushion', (du - 0.03, side * 0.22 * W, 0.15)))
            things.append(('wheel', (du + 0.085, dy, dv - 0.07)))
            if driver:
                things.append(('head', (du, dy, dv)))
            things.sort(key=lambda t_: cam.depth(move(t_[1])))
            for what, P in things:
                if what == 'seat':
                    X, Y, Z = P
                    q = [cam.p(move((X, Y + yy * 0.1 * W, Z + zz))) for yy, zz in ((-1, -0.05), (1, -0.05), (1, 0.035), (-1, 0.035))]
                    look.block(ctx, lambda q=q: _rpoly(ctx, q, L * 0.012), seat, shadow=False, outline=False)
                    hq = [cam.p(move((X - 0.008, Y + yy * 0.055 * W, Z + zz))) for yy, zz in ((-1, 0.04), (1, 0.04), (1, 0.075), (-1, 0.075))]
                    look.block(ctx, lambda hq=hq: _rpoly(ctx, hq, L * 0.008), seat, shadow=False, outline=False)
                elif what == 'cushion':
                    X, Y, Z = P
                    box3(ctx, cam, (X - 0.07, Y - 0.1 * W, Z - 0.03), (X + 0.06, Y + 0.1 * W, Z + 0.02), C.mixc(inside, s.muted, 0.35), move)
                elif what == 'wheel':
                    X, Y, Z = P
                    ring_ = [cam.p(move((X - 0.45 * 0.034 * math.sin(a), Y + 0.034 * math.cos(a), Z + 0.89 * 0.034 * math.sin(a))))
                             for a in [q * C.TAU / 24 for q in range(24)]]
                    ctx.new_path(); C.poly(ctx, ring_); C.stroke(ctx, C.mixc(s.ink, s.muted, 0.3), L * 0.009)
                else:
                    hx, hy = cam.p(move(P))
                    heads.append((hx, hy))
                    if driver is True:
                        bust(ctx, hx, hy, head_r * L)
                    elif callable(driver):
                        driver(ctx, hx, hy, head_r * L)
            ctx.new_path(); glass_path()
            C.fill(ctx, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2))
            for g in ho2:                                       # the sill and the floor at the bottom of the doorway
                ys_ = [q[1] for q in g]
                C.rect(ctx, min(q[0] for q in g) - 2, max(ys_) - L * 0.03, max(q[0] for q in g) - min(q[0] for q in g) + 4, L * 0.03, C.mixc(inside, s.ink, 0.3))
            for g in gl2:
                xs = [q[0] for q in g]; ys = [q[1] for q in g]
                x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
                C.poly(ctx, [(x0 + (x1 - x0) * 0.18, y1), (x0 + (x1 - x0) * 0.42, y0), (x0 + (x1 - x0) * 0.55, y0), (x0 + (x1 - x0) * 0.31, y1)])
                C.fill(ctx, C.alpha(s.paper, 0.13))
    # the ends: bumpers, lamps, grille, plates
    metal = _tone('metal')
    lamp_c = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    red = C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake))
    lamps, tails, plates = [], [], {}
    sill = min(vs)
    if end < 0:                                                 # the exhaust under the back, on the driver's side
        ex = sh.at(sill + 0.01)[1] - 0.004
        ey = 0.24 * W * (-1 if drive == 'left' else 1)
        ring_ = [(ex, ey + 0.013 * math.cos(a), sill - 0.024 + 0.011 * math.sin(a)) for a in [q * C.TAU / 16 for q in range(16)]]
        if _faces3(cam, ring_, (-1, 0, 0), move):
            ctx.new_path(); C.poly(ctx, [cam.p(move(q)) for q in ring_]); C.fill(ctx, C.mixc(metal_ := _tone('metal'), s.ink, 0.35))
            inner = [(ex - 0.001, ey + 0.008 * math.cos(a), sill - 0.024 + 0.007 * math.sin(a)) for a in [q * C.TAU / 16 for q in range(16)]]
            ctx.new_path(); C.poly(ctx, [cam.p(move(q)) for q in inner]); C.fill(ctx, C.mixc(s.ink, s.muted, 0.15))
    for e in (1, -1):
        # the bumper: a band round the end and a little way down each side, standing proud of the body
        vo = sill + 0.012

        def bump(z, e=e):
            left = _plan_pts(sh, vo, z, e, -1, 0.045, 1, 0.012)[:-1]
            right = _plan_pts(sh, vo, z, e, 1, 0.045, 1, 0.012)[:-1][::-1]
            return left + _across(sh, z, e, -1, 1, 6, vo, 0.012)[1:-1] + right
        _wrap(ctx, cam, bump(sill + 0.016), bump(sill - 0.022), e, metal, move, L * 0.01)
        if e == 1:
            gv0, gv1 = p['lamp'] - 0.036, p['lamp'] + 0.0
            gr = _across(sh, gv1, 1, -0.4, 0.4) + _across(sh, gv0, 1, -0.4, 0.4)[::-1]
            gp = _draw_band(ctx, cam, gr, (1, 0, 0), C.mixc(s.ink, s.muted, 0.2), move, L * 0.01)
            if gp:
                for q in (0.3, 0.55, 0.8):
                    vv = gv0 + (gv1 - gv0) * q
                    C.line(ctx, [cam.p(move(t_)) for t_ in _across(sh, vv, 1, -0.36, 0.36, 2)], C.alpha(metal, 0.5), L * 0.004)
            for sg in (-1, 1):
                lv0, lv1 = p['lamp'] - 0.016, p['lamp'] + 0.016
                top = _plan_pts(sh, lv1, lv1, 1, sg, 0.02, 0.58, 0.001)
                bot = _plan_pts(sh, lv0, lv0, 1, sg, 0.02, 0.58, 0.001)
                if _wrap(ctx, cam, top, bot, 1, lamp_c, move, L * 0.01):
                    lamps.append(cam.p(move((sh.at(p['lamp'])[0], sg * 0.8 * (sh.hw(p['lamp']) - d), p['lamp']))))
            P = _across(sh, sill + 0.01, 1, -0.24, 0.24, 2, vo, 0.0135) + _across(sh, sill - 0.015, 1, -0.24, 0.24, 2, vo, 0.0135)[::-1]
            pp = _draw_band(ctx, cam, P, (1, 0, 0), s.paper, move, L * 0.004)
            if pp:
                plates['front'] = pp
        else:
            for sg in (-1, 1):
                tv0, tv1 = p['tail'] - 0.02, p['tail'] + 0.02
                top = _plan_pts(sh, tv1, tv1, -1, sg, 0.014, 0.62, 0.001)
                bot = _plan_pts(sh, tv0, tv0, -1, sg, 0.014, 0.62, 0.001)
                if _wrap(ctx, cam, top, bot, -1, red, move, L * 0.008):
                    tails.append(cam.p(move((sh.at(p['tail'])[1], sg * 0.82 * (sh.hw(p['tail']) - d), p['tail']))))
            pv0, pv1 = p['tail'] - 0.052, p['tail'] - 0.016
            P = _across(sh, pv1, -1, -0.22, 0.22, 2, None, 0.001) + _across(sh, pv0, -1, -0.22, 0.22, 2, None, 0.001)[::-1]
            pp = _draw_band(ctx, cam, P, (-1, 0, 0), s.paper, move, L * 0.004)
            if pp:
                plates['rear'] = pp
    if not open_:
        mirror(side)
    if open_:                                                   # the door, swung out on its hinge (its mirror with it)
        o3 = _door_open(sh, kind, side, ang, dshape[0], 0.004)
        w3 = _door_open(sh, kind, side, ang, dshape[1], 0.006)
        op = [cam.p(move(q)) for q in o3]
        wp = [cam.p(move(q)) for q in w3]
        face_out = _faces3(cam, o3, (-math.sin(ang) * side * 0, side * math.cos(ang), 0), move)
        n_ = _newell([move(q) for q in o3])
        want = (math.sin(ang) * 1.0, side * math.cos(ang), 0.0)
        if n_[0] * want[0] + n_[1] * want[1] < 0:
            n_ = (-n_[0], -n_[1], -n_[2])
        face_out = cam.faces(n_)
        if not face_out:
            mirror(side, ang)
        skin = body if face_out else C.mixc(body, s.ink, 0.45)
        look.block(ctx, lambda: _holed(ctx, op, wp, L), skin, shadow=False)
        if face_out:
            ya, yb = min(q[1] for q in op), max(q[1] for q in op)
            with C.clip(ctx, lambda: _holed(ctx, op, wp, L)):
                ctx.set_source(C.lgrad(0, ya, 0, yb, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.2))]))
                ctx.rectangle(min(q[0] for q in op) - 2, ya, max(q[0] for q in op) - min(q[0] for q in op) + 4, yb - ya); ctx.fill()
            hp_ = [cam.p(move(q)) for q in _door_open(sh, kind, side, ang, [(dshape[2] + 0.03, belt - 0.034), (dshape[2] + 0.062, belt - 0.034),
                                                                           (dshape[2] + 0.062, belt - 0.026), (dshape[2] + 0.03, belt - 0.026)], 0.006)]
            look.block(ctx, lambda: C.poly(ctx, hp_), C.alpha(s.ink, 0.4), shadow=False, outline=False)
        else:
            arm = [cam.p(move(q)) for q in _door_open(sh, kind, side, ang, [(dshape[2] + 0.02, belt - 0.07), (dshape[3] - 0.05, belt - 0.07),
                                                                           (dshape[3] - 0.05, belt - 0.05), (dshape[2] + 0.02, belt - 0.05)], -0.004)]
            look.block(ctx, lambda: C.poly(ctx, arm), C.mixc(body, s.ink, 0.6), shadow=False, outline=False)
        _door_glass(ctx, wp, inside, ang, L)
        if face_out:
            mirror(side, ang)
    if lights > 0.01:
        for lx, ly in lamps:
            _glow(ctx, lx, ly, L * 0.12, lamp_c, 0.55 * lights)
    if brake > 0.01:
        for lx, ly in tails:
            _glow(ctx, lx, ly, L * 0.1, _tone('alarm'), 0.6 * brake)
    roof_u = sum(u for u, v in k['body'] if v == roof) / max(1, sum(1 for u, v in k['body'] if v == roof))
    cowl = p['ws'][0]
    return {'roof': cam.p(move((roof_u, 0, roof))), 'hood': cam.p(move((sh.at(cowl)[0], 0, cowl))), 'driver': heads[0] if heads else cam.p(move((du, dy, dv))),
            'head_r': head_r * L, 'wheels': [cam.p((u, sg * track, rw)) for u in k['wheels'] for sg in (-1, 1)],
            'contacts': contacts, 'wheel_r': rw * L, 'nose': cam.p(move((0.5, 0, p['lamp']))),
            'tail': cam.p(move((-0.5, 0, p['tail']))), 'plate': plates, 'lamps': lamps, 'tails': tails, 'cam': cam,
            'ahead': (cam.cy, cam.se * cam.sy)}


def car_three_quarter(ctx, x, y, L, kind='hatch', col='primary', view='front', facing=1, **kw):
    """The car in a three-quarter view: view 'front' (the nose toward the camera) or 'rear' (driving away); facing
    1 points the nose to screen right, -1 to screen left (then the camera sees the driver's side). Takes everything
    car_angle() takes. Returns its anchors."""
    yaw = 0.75 if view == 'front' else -0.75
    if facing < 0:
        yaw = math.pi - yaw
    return car_angle(ctx, x, y, L, kind, col, yaw=yaw, **kw)


def _plane(cam, move, origin, ex, ey):
    """the cairo matrix that lays flat drawing onto a plane seen by cam: (0, 0) at the 3D point origin, one unit of x
    along the 3D vector ex, one unit of y along ey (the body moved on its springs by move first)"""
    import cairo
    o = cam.p(move(origin))
    a = cam.p(move(tuple(p_ + e for p_, e in zip(origin, ex))))
    b = cam.p(move(tuple(p_ + e for p_, e in zip(origin, ey))))
    return cairo.Matrix(a[0] - o[0], a[1] - o[1], b[0] - o[0], b[1] - o[1], o[0], o[1])


def _flat_heads(ctx, mat, outer, riders):
    """head drawers for flat drawing laid on a plane (mat): each head drawn round on the screen, not squashed with
    the plane: (head(ctx, x, y, r), riders(ctx, i, x, y, r))"""
    sv = math.hypot(mat.xy, mat.yy)

    def at(x_, y_):
        return mat.transform_point(x_, y_)

    def head(c, x_, y_, r):
        c.save(); c.set_matrix(outer)
        X, Y = at(x_, y_)
        bust(c, X, Y, r * sv)
        c.restore()

    def rid(c, i, x_, y_, r):
        c.save(); c.set_matrix(outer)
        X, Y = at(x_, y_)
        riders(c, i, X, Y, r * sv)
        c.restore()
    return head, (rid if callable(riders) else riders)


def bus_angle(ctx, x, y, L, col='secondary', yaw=0.75, elev=0.22, roll=0.0, lights=0.0, brake=0.0, riders=None,
              door=0.0, rear_door=0.0, lift=0.0, pitch=0.0, lean=0.0, shadow=True):
    """The bus from any angle, on the ground at (x, y), L its length: the same bus as bus() (its profile, its
    windows, its doors on the right, the kerb side, folding open with door and rear_door) and bus_top() (its width),
    seen as car_angle() sees a car (yaw 0 its right side, pi/2 its front, 0.75 a front three-quarter). The near side
    is the side view laid on the body, so a film draws on it as on bus(): anchors['plane'] is the cairo matrix that
    maps bus()'s own coordinates (x=0, y=0, this L) onto it. Returns anchors: roof, driver, windows (screen
    polygons), door, plane, contacts, wheel_r, nose, tail, cam, and ahead: the screen step for each pixel it travels
    (move it by d * ahead and pass roll=d, as with car_angle)."""
    import cairo
    s = look.S()
    body_col = s.col(col)
    cam = Cam(x, y, L, yaw, elev)
    hw = BUS_W / 2
    sh = _SHELLS.get('_bus')
    if sh is None:
        sh = _SHELLS['_bus'] = Shell([(-0.5, .04), (-0.5, .3), (-0.48, .325), (0.455, .325), (0.5, .2), (0.5, .04)],
                                     lambda v: hw, 0.17, d=0.008, r=0.02)
    move = sh.pose(lift / L, pitch, lean)
    side = 1 if cam.c[1] >= 0 else -1
    end = 1 if cam.c[0] >= 0 else -1
    us, rk = _AXLES['bus']
    tw, track = 0.034, hw - 0.024
    if shadow:
        ctx.save(); ctx.transform(Cam(x, y, L, yaw, max(elev, 0.05)).ground())
        C.soft_shadow(ctx, 0, 0, 0.56, BUS_W * 0.8, 0.3)
        ctx.restore()
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    if lights > 0.01 and end > 0:
        hx_, hy_ = cam.p(move((0.5, 0, 0.085)))
        _beam(ctx, hx_, hy_, 1 if cam.cy >= 0 else -1, L * 0.6 * abs(cam.cy) + 1, L * 0.22, C.mixc(s.paper, s.accent, 0.35), lights * abs(cam.cy))
    wheels = sorted([(u, sg * track, sg) for u in us for sg in (-1, 1)], key=lambda w: cam.depth((w[0], w[1], rk)))
    lo_n = _newell([move(sh.V[q]) for q in next(f_[0] for f_ in sh.F if f_[1] == 'side%slo' % ('+' if side > 0 else '-'))])
    near_shows = cam.faces(lo_n)
    contacts = {}
    for w in wheels:
        if w[2] != side or not near_shows:
            contacts[(w[0], w[2])] = wheel3(ctx, cam, w[0], w[1], rk, tw, w[2], roll, spokes=6)
    metal = _tone('metal')

    def bumper(e):
        u0, u1 = (0.47, 0.505) if e > 0 else (-0.505, -0.47)
        box3(ctx, cam, (u0, -hw - 0.003, 0.04), (u1, hw + 0.003, 0.07), metal, move)
    bumper(-end)                                               # the far end's bumper is behind the body
    V, vis, S2, sil = sh.draw(ctx, cam, body_col, move)
    faces = {tag: (vis[fi], [S2[q] for q in idx]) for fi, (idx, tag, i) in enumerate(sh.F) if tag.startswith('side')}
    sg_ = '+' if side > 0 else '-'
    (lo_v, lo_p), (hi_v, hi_p) = faces['side%slo' % sg_], faces['side%shi' % sg_]
    mat = _plane(cam, move, (0.0, side * hw, 0.0), (1 / L, 0.0, 0.0), (0.0, 0.0, -1 / L))
    wins, dr, door_b, dxy = [], None, None, cam.p(move((0.42, -0.5 * hw, 0.225)))
    if lo_v or hi_v:                                           # the near side: bus()'s own side, laid on the body
        outer = ctx.get_matrix()
        head, rid = _flat_heads(ctx, mat, outer, riders)

        def clip_side():
            C.poly(ctx, lo_p); C.poly(ctx, hi_p)
        with C.clip(ctx, clip_side):
            ctx.save(); ctx.transform(mat)
            ctx.set_source(C.lgrad(0, -0.15 * L, 0, -0.04 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.22))]))
            ctx.rectangle(-L, -0.15 * L, 2 * L, L); ctx.fill()
            for u in us:
                C.circle(ctx, u * L, -rk * L, rk * L * 1.25, C.mixc(s.ink, body_col, 0.18))
            wb, db, route, dxy_ = _bus_side(ctx, lambda u, v: (u * L, -v * L), lambda u0, v1, du, dv: (u0 * L, -v1 * L, du * L, dv * L),
                                            L, body_col, 'kerb' if side > 0 else 'street', rid, door, rear_door, head=head)
            ctx.restore()
        wins = [[mat.transform_point(px, py) for px, py in ((b[0], b[1]), (b[0] + b[2], b[1]), (b[0] + b[2], b[1] + b[3]), (b[0], b[1] + b[3]))] for b in wb]
        b = db[1]
        door_b = [mat.transform_point(px, py) for px, py in ((b[0], b[1]), (b[0] + b[2], b[1]), (b[0] + b[2], b[1] + b[3]), (b[0], b[1] + b[3]))]
        dxy = mat.transform_point(*dxy_)
    for w in wheels:
        if w[2] == side and near_shows:
            contacts[(w[0], w[2])] = wheel3(ctx, cam, w[0], w[1], rk, tw, w[2], roll, spokes=6)
    inside = C.mixc(s.ink, body_col, 0.22)
    glass = C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2)
    bumper(end)
    tails = []
    if end > 0 and _faces3(cam, [(0.5, -hw, 0.05), (0.5, hw, 0.05), (0.5, hw, 0.19), (0.5, -hw, 0.19)], (1, 0, 0), move):
        def slant(v, yk):
            return (0.5 - (v - 0.2) * 0.36 + 0.001, yk * (hw - 0.006), v)
        wsq = [cam.p(move(slant(v_, k_))) for v_, k_ in ((0.212, -0.92), (0.212, 0.92), (0.305, 0.92), (0.305, -0.92))]
        with C.clip(ctx, lambda: _rpoly(ctx, wsq, L * 0.008)):
            ctx.new_path(); _rpoly(ctx, wsq, L * 0.008); C.fill(ctx, inside)
            hx2, hy2 = cam.p(move((0.42, -0.5 * hw, 0.235)))
            bust(ctx, hx2, hy2, L * 0.02 * cam.ce)
            ctx.new_path(); _rpoly(ctx, wsq, L * 0.008); C.fill(ctx, glass)
            x0_, x1_ = min(q[0] for q in wsq), max(q[0] for q in wsq)
            y0_, y1_ = min(q[1] for q in wsq), max(q[1] for q in wsq)
            C.poly(ctx, [(x0_ + (x1_ - x0_) * 0.25, y1_), (x0_ + (x1_ - x0_) * 0.45, y0_), (x0_ + (x1_ - x0_) * 0.55, y0_), (x0_ + (x1_ - x0_) * 0.35, y1_)])
            C.fill(ctx, C.alpha(s.paper, 0.12))
        rs = [cam.p(move(slant(v_, k_))) for v_, k_ in ((0.309, -0.5), (0.309, 0.5), (0.318, 0.5), (0.318, -0.5))]
        C.poly(ctx, rs); C.fill(ctx, C.mixc(s.ink, s.muted, 0.1))
        fm = _plane(cam, move, (0.5 + 0.001, 0.0, 0.0), (0.0, -1 / L, 0.0), (0.0, 0.0, -1 / L))
        ctx.save(); ctx.transform(fm)
        for k_ in (-1, 1):                                       # the headlamps (seen from the front, +Y is on the left)
            lx = k_ * 0.72 * hw * L
            look.block(ctx, lambda lx=lx: C.rrect(ctx, lx - L * 0.012, -0.097 * L, L * 0.024, L * 0.024, L * 0.006), lamp, shadow=False)
        ctx.restore()
        if lights > 0.01:
            for k_ in (-1, 1):
                _glow(ctx, *cam.p(move((0.5, k_ * 0.72 * hw, 0.085))), L * 0.07, lamp, 0.55 * lights)
    if end < 0 and _faces3(cam, [(-0.5, -hw, 0.05), (-0.5, hw, 0.05), (-0.5, hw, 0.29), (-0.5, -hw, 0.29)], (-1, 0, 0), move):
        rm = _plane(cam, move, (-0.5 - 0.001, 0.0, 0.0), (0.0, 1 / L, 0.0), (0.0, 0.0, -1 / L))
        ctx.save(); ctx.transform(rm)
        look.block(ctx, lambda: C.rrect(ctx, -0.8 * hw * L, -0.285 * L, 1.6 * hw * L, 0.075 * L, L * 0.008), inside, shadow=False, outline=False)
        C.rect(ctx, -0.8 * hw * L, -0.285 * L, 1.6 * hw * L, 0.075 * L, glass)
        red = C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake))
        for k_ in (-1, 1):
            tx_ = k_ * 0.84 * hw * L
            look.block(ctx, lambda tx_=tx_: C.rrect(ctx, tx_ - L * 0.007, -0.116 * L, L * 0.014, L * 0.032, L * 0.005), red, shadow=False)
            tails.append(rm.transform_point(tx_, -0.1 * L))
        ctx.restore()
        if brake > 0.01:
            for tx_, ty_ in tails:
                _glow(ctx, tx_, ty_, L * 0.06, _tone('alarm'), 0.6 * brake)
    return {'roof': cam.p(move((0.0, 0.0, 0.325))), 'driver': dxy, 'windows': wins, 'door': door_b, 'plane': mat,
            'contacts': contacts, 'wheel_r': rk * L, 'nose': cam.p(move((0.5, 0, 0.1))), 'tail': cam.p(move((-0.5, 0, 0.1))),
            'tails': tails, 'cam': cam, 'ahead': (cam.cy, cam.se * cam.sy)}


def _flat_tone(col, n, tag, s):
    """_shade with both halves of each side one colour (a box with no belt line)"""
    return col if tag.startswith('side') else _shade(col, n, tag, s)


def truck_angle(ctx, x, y, L, col='accent', box_col='paper', yaw=0.75, elev=0.22, roll=0.0, lights=0.0, brake=0.0,
                driver=True, lift=0.0, pitch=0.0, lean=0.0, shadow=True):
    """The box truck from any angle, on the ground at (x, y), L its length: the same truck as truck() (its cab and
    driver, its tall cargo box) and truck_top() (its widths, its mirrors), seen as car_angle() sees a car (yaw 0 its
    right side, pi/2 its front). A sign goes on the box's near side: under ctx.transform(anchors['sign']) the
    rectangle (0, 0, w, h) of anchors['sign_size'] is the panel, reading the right way from either side. Returns
    anchors: sign, sign_size, driver, head_r, back (the rear doors' middle), roof, contacts, wheel_r, nose, tail, tails,
    cam, ahead (as bus_angle)."""
    s = look.S()
    cab_col, bc = s.col(col), s.col(box_col)
    cam = Cam(x, y, L, yaw, elev)
    hw = TRUCK_W / 2
    chw = hw * 0.92
    cab = _SHELLS.get('_truck_cab')
    if cab is None:
        cab = _SHELLS['_truck_cab'] = Shell([(0.215, .09), (0.215, .4), (0.36, .4), (0.455, .27), (0.5, .25), (0.5, .09)],
                                            lambda v: chw, 0.27, d=0.008, r=0.02)
        _SHELLS['_truck_box'] = Shell([(-0.5, .115), (-0.5, .5), (0.2, .5), (0.2, .115)], lambda v: hw, 0.3, d=0.006, r=0.012)
    box = _SHELLS['_truck_box']
    move = cab.pose(lift / L, pitch, lean)
    side = 1 if cam.c[1] >= 0 else -1
    end = 1 if cam.c[0] >= 0 else -1
    us, rk = _AXLES['truck']
    tw, track = 0.034, hw - 0.02
    metal = _tone('metal')
    dark = C.mixc(s.ink, s.muted, 0.15)
    if shadow:
        ctx.save(); ctx.transform(Cam(x, y, L, yaw, max(elev, 0.05)).ground())
        C.soft_shadow(ctx, 0, 0, 0.54, TRUCK_W * 0.8, 0.3)
        ctx.restore()
    lamp = C.mixc(s.paper, s.accent, 0.35 + 0.3 * lights)
    if lights > 0.01 and end > 0:
        hx_, hy_ = cam.p(move((0.5, 0, 0.15)))
        _beam(ctx, hx_, hy_, 1 if cam.cy >= 0 else -1, L * 0.7 * abs(cam.cy) + 1, L * 0.26, C.mixc(s.paper, s.accent, 0.35), lights * abs(cam.cy))
    near_shows = cam.faces(_newell([move(box.V[q]) for q in next(f_[0] for f_ in box.F if f_[1] == 'side%slo' % ('+' if side > 0 else '-'))]))
    wheels = sorted([(u, sg * track, sg) for u in us for sg in (-1, 1)], key=lambda w: cam.depth((w[0], w[1], rk)))
    contacts = {}
    for w in wheels:
        if w[2] != side or not near_shows:
            contacts[(w[0], w[2])] = wheel3(ctx, cam, w[0], w[1], rk, tw, w[2], roll, spokes=6)
    box3(ctx, cam, (-0.47, -hw * 0.75, 0.075), (0.3, hw * 0.75, 0.125), dark, move)        # the chassis

    def side_clip(sh):
        P = {tag: [cam.p(move(sh.V[q])) for q in idx] for idx, tag, i in sh.F if tag.startswith('side')}
        sg_ = '+' if side > 0 else '-'
        return lambda: (C.poly(ctx, P['side%slo' % sg_]), C.poly(ctx, P['side%shi' % sg_]))

    def mirror(sg):
        y0 = sg * chw * 0.95
        y1 = sg * (hw + 0.03)
        for z_ in (0.27, 0.315):                                        # two arms from the door
            C.line(ctx, [cam.p(move((0.37, y0, z_))), cam.p(move((0.39, y1, z_)))], C.mixc(metal, s.ink, 0.3), L * 0.005)
        box3(ctx, cam, (0.378, min(y1, y1 + sg * 0.012) - 0.01, 0.255), (0.402, max(y1, y1 + sg * 0.012) - 0.002, 0.33),
             C.mixc(cab_col, s.ink, 0.25), move)

    def draw_box():
        V, vis, S2, sil = box.draw(ctx, cam, bc, move, tone=_flat_tone)
        if near_shows:
            with C.clip(ctx, side_clip(box)):
                ctx.save(); ctx.transform(mat_box)
                ctx.set_source(C.lgrad(0, -0.5 * L, 0, -0.115 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.14))]))
                ctx.rectangle(-0.5 * L, -0.5 * L, 0.7 * L, 0.385 * L); ctx.fill()
                C.rect(ctx, -0.5 * L, -0.5 * L, L * 0.012, 0.385 * L, C.alpha(s.ink, 0.25))      # the rear door frame
                ctx.restore()

    inside = C.mixc(s.ink, cab_col, 0.22)
    glass = C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.2)
    head_r = L * 0.03
    dxy = cam.p(move((0.315, -0.5 * chw, 0.318)))

    def seat(c):
        if driver is True:
            bust(c, dxy[0], dxy[1], head_r)
        elif callable(driver):
            driver(c, dxy[0], dxy[1], head_r)

    def draw_cab():
        cab.draw(ctx, cam, cab_col, move)
        if near_shows:
            with C.clip(ctx, side_clip(cab)):
                ctx.save(); ctx.transform(mat_cab)
                ctx.set_source(C.lgrad(0, -0.26 * L, 0, -0.09 * L, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.22))]))
                ctx.rectangle(0.2 * L, -0.42 * L, 0.32 * L, 0.34 * L); ctx.fill()
                C.circle(ctx, us[1] * L, -rk * L, rk * L * 1.22, C.mixc(s.ink, cab_col, 0.18))
                C.line(ctx, [(0.238 * L, -0.385 * L), (0.238 * L, -0.11 * L)], C.alpha(s.ink, 0.28), L * 0.004)    # the door's seam
                look.block(ctx, lambda: C.rrect(ctx, 0.474 * L, -0.164 * L, L * 0.04, L * 0.028, L * 0.008), lamp, shadow=False)  # round the corner
                ctx.restore()
                g = [mat_cab.transform_point(u * L, -v * L) for u, v in ((0.25, .272), (0.25, .37), (0.352, .37), (0.425, .272))]
                with C.clip(ctx, lambda: _rpoly(ctx, g, L * 0.01)):
                    ctx.new_path(); _rpoly(ctx, g, L * 0.01); C.fill(ctx, inside)
                    seat(ctx)
                    C.line(ctx, [cam.p(move((0.4, -0.5 * chw, .262))), cam.p(move((0.378, -0.5 * chw, .31)))], C.mixc(s.ink, s.muted, 0.3), L * 0.01)
                    ctx.new_path(); _rpoly(ctx, g, L * 0.01); C.fill(ctx, glass)
        ws = [(0.36 + 0.095 * t_, k_ * chw * 0.86, 0.4 - 0.13 * t_) for t_, k_ in ((0.1, -1), (0.1, 1), (0.9, 1), (0.9, -1))]
        if _faces3(cam, ws, (0.13, 0.0, 0.095), move):                 # the windshield
            n_ = (0.13 * 0.004, 0.0, 0.095 * 0.004)
            wsq = [cam.p(move((p_[0] + n_[0], p_[1], p_[2] + n_[2]))) for p_ in ws]
            with C.clip(ctx, lambda: _rpoly(ctx, wsq, L * 0.008)):
                ctx.new_path(); _rpoly(ctx, wsq, L * 0.008); C.fill(ctx, inside)
                seat(ctx)
                ctx.new_path(); _rpoly(ctx, wsq, L * 0.008); C.fill(ctx, glass)
                x0_, x1_ = min(q[0] for q in wsq), max(q[0] for q in wsq)
                y0_, y1_ = min(q[1] for q in wsq), max(q[1] for q in wsq)
                C.poly(ctx, [(x0_ + (x1_ - x0_) * 0.25, y1_), (x0_ + (x1_ - x0_) * 0.45, y0_), (x0_ + (x1_ - x0_) * 0.55, y0_), (x0_ + (x1_ - x0_) * 0.35, y1_)])
                C.fill(ctx, C.alpha(s.paper, 0.12))

    sy_ = 1 if side > 0 else -1
    mat_cab = _plane(cam, move, (0.0, sy_ * chw, 0.0), (1 / L, 0.0, 0.0), (0.0, 0.0, -1 / L))
    mat_box = _plane(cam, move, (0.0, sy_ * hw, 0.0), (1 / L, 0.0, 0.0), (0.0, 0.0, -1 / L))
    red = C.mixc(_tone('alarm'), s.ink, 0.25 * (1 - brake))

    def bumper():
        box3(ctx, cam, (0.468, -chw - 0.004, 0.08), (0.51, chw + 0.004, 0.12), metal, move)

    def rear_bar():
        box3(ctx, cam, (-0.5, -hw * 0.94, 0.075), (-0.47, hw * 0.94, 0.112), dark, move)
        if near_shows:                                                  # the tail lamp seen from the side
            _poly3(ctx, cam, [(-0.4995, side * (hw * 0.94 + 0.001), z_) for z_ in (0.08, 0.108)] +
                   [(-0.486, side * (hw * 0.94 + 0.001), z_) for z_ in (0.108, 0.08)], move)
            C.fill(ctx, red)
    (rear_bar if end > 0 else bumper)()                                  # the far end's bar is behind the body
    if end > 0:
        draw_box(); mirror(-side); draw_cab(); mirror(side)
    else:
        mirror(-side); draw_cab(); mirror(side); draw_box()
    for w in wheels:
        if w[2] == side and near_shows:
            contacts[(w[0], w[2])] = wheel3(ctx, cam, w[0], w[1], rk, tw, w[2], roll, spokes=6)
    tails = []
    (bumper if end > 0 else rear_bar)()
    if end > 0:
        if _faces3(cam, [(0.5, -chw, 0.12), (0.5, chw, 0.12), (0.5, chw, 0.25), (0.5, -chw, 0.25)], (1, 0, 0), move):
            fm = _plane(cam, move, (0.5 + 0.001, 0.0, 0.0), (0.0, -1 / L, 0.0), (0.0, 0.0, -1 / L))
            ctx.save(); ctx.transform(fm)
            look.block(ctx, lambda: C.rrect(ctx, -0.48 * chw * L, -0.225 * L, 0.96 * chw * L, 0.085 * L, L * 0.01), C.mixc(cab_col, s.ink, 0.35), shadow=False)
            for q in range(1, 5):                                       # the grille's bars
                C.rect(ctx, -0.44 * chw * L, (-0.225 + q * 0.017) * L, 0.88 * chw * L, L * 0.004, C.alpha(s.ink, 0.25))
            for k_ in (-1, 1):
                lx = k_ * 0.75 * chw * L
                look.block(ctx, lambda lx=lx: C.rrect(ctx, lx - L * 0.014, -0.164 * L, L * 0.028, L * 0.028, L * 0.008), lamp, shadow=False)
            ctx.restore()
            if lights > 0.01:
                for k_ in (-1, 1):
                    _glow(ctx, *cam.p(move((0.5, k_ * 0.75 * chw, 0.15))), L * 0.09, lamp, 0.55 * lights)
    else:
        if _faces3(cam, [(-0.5, -hw, 0.12), (-0.5, hw, 0.12), (-0.5, hw, 0.5), (-0.5, -hw, 0.5)], (-1, 0, 0), move):
            rm = _plane(cam, move, (-0.5 - 0.001, 0.0, 0.0), (0.0, 1 / L, 0.0), (0.0, 0.0, -1 / L))
            ctx.save(); ctx.transform(rm)
            for k_ in (-1, 1):                                          # the two rear doors, their hinges and the latch
                C.rect(ctx, k_ * 0.003 * L - (0.0 if k_ > 0 else 0.0), -0.49 * L, L * 0.002, 0.37 * L, C.alpha(s.ink, 0.3))
                for v_ in (0.18, 0.31, 0.44):
                    C.rect(ctx, k_ * (hw - 0.012) * L - L * 0.006, -v_ * L, L * 0.012, L * 0.01, C.alpha(s.ink, 0.25))
            C.rect(ctx, -0.012 * L, -0.3 * L, L * 0.024, L * 0.008, C.mixc(metal, s.ink, 0.3))
            ctx.restore()
        rb = _plane(cam, move, (-0.5 - 0.001, 0.0, 0.0), (0.0, 1 / L, 0.0), (0.0, 0.0, -1 / L))
        if _faces3(cam, [(-0.5, -hw, 0.075), (-0.5, hw, 0.075), (-0.5, hw, 0.112), (-0.5, -hw, 0.112)], (-1, 0, 0), move):
            ctx.save(); ctx.transform(rb)
            for k_ in (-1, 1):
                tx_ = k_ * 0.8 * hw * L
                look.block(ctx, lambda tx_=tx_: C.rrect(ctx, tx_ - L * 0.016, -0.108 * L, L * 0.032, L * 0.028, L * 0.006), red, shadow=False)
                tails.append(rb.transform_point(tx_, -0.094 * L))
            ctx.restore()
            if brake > 0.01:
                for tx_, ty_ in tails:
                    _glow(ctx, tx_, ty_, L * 0.07, _tone('alarm'), 0.6 * brake)
    if side > 0:
        sign = _plane(cam, move, (-0.47, hw, 0.47), (1 / L, 0.0, 0.0), (0.0, 0.0, -1 / L))
    else:
        sign = _plane(cam, move, (0.17, -hw, 0.47), (-1 / L, 0.0, 0.0), (0.0, 0.0, -1 / L))
    return {'sign': sign if near_shows else None, 'sign_size': (0.64 * L, 0.325 * L), 'driver': dxy, 'head_r': head_r,
            'back': cam.p(move((-0.5, 0, 0.3))), 'roof': cam.p(move((-0.15, 0, 0.5))), 'contacts': contacts, 'wheel_r': rk * L,
            'nose': cam.p(move((0.5, 0, 0.15))), 'tail': cam.p(move((-0.5, 0, 0.15))), 'tails': tails, 'cam': cam,
            'ahead': (cam.cy, cam.se * cam.sy)}


# ---------- traffic: lanes that queue at a light ----------
def light_cycle(t, cycle=7.0, road=0, green=0.72, amber=0.14):
    """The state of road `road` (0 or 1) at a two-road junction at second t: 'green', 'amber' or 'red'. The roads take
    turns, each half a cycle: green for `green` of its half, amber for `amber`, then red for the rest (both red for a
    moment, so the junction clears before the other road goes)."""
    v = (t - road * cycle / 2) % cycle
    h = cycle / 2
    return 'green' if v < h * green else 'amber' if v < h * (green + amber) else 'red'


class _Car:
    __slots__ = ('i', 's', 'v', 'a', 'len', 'v0', 'wait', 'plan', 'held', 'went')

    def __init__(self, i, s, v, length, v0):
        self.i, self.s, self.v, self.a, self.len, self.v0 = i, s, v, 0.0, length, v0
        self.wait, self.plan, self.held, self.went = None, None, False, (None if v <= 0 else -1e9)


class Lane:
    """One lane of traffic, worked out ahead and then read at any second (the same numbers in every process).
    Vehicles come in at the start (s = 0) when there is room, follow the one ahead with a gap that grows with speed
    and never touch it, stop at the line (s = stop) on red (on amber only if they can stop in time), never stop in the
    junction (they wait at the line while the way out, up to `clear`, is full), and pull away in turn when it goes
    green: each a beat (`react` seconds) after the one ahead starts, so the start runs back along the queue. Leave at
    s = length. fleet: dicts with 'arrive' (s), 'len' (px) and optionally 'v0' (px/s), plus anything the film wants
    back (kind, colour). light(t) -> 'green' | 'amber' | 'red'. Distances in pixels, times in seconds."""

    def __init__(self, length, stop, clear, light, fleet, v0=300.0, acc=260.0, dec=380.0, gap=20.0, headway=0.5,
                 react=0.35, t0=-40.0, dt=1 / 30):
        self.length, self.stop, self.clear, self.light = length, stop, clear, light
        self.fleet = sorted(fleet, key=lambda f: f['arrive'])
        self.v0, self.acc, self.dec, self.gap, self.headway, self.react = v0, acc, dec, gap, headway, react
        self.t0, self.dt = t0, dt
        self.t, self.next, self.cars, self.steps = t0, 0, [], []
        self.prev_light = None
        self.group, self.cross = [self], []

    def inside(self):
        """is any vehicle of this lane inside the junction (past its line, not yet clear) right now?"""
        return any(c.s > self.stop and c.s - c.len < self.clear for c in self.cars)

    def _accel(self, c, gap, dv, s0):
        """the car-following rule: speed up toward v0, ease off as the gap closes on whatever is ahead"""
        v0 = c.v0
        star = s0 + max(0.0, c.v * self.headway + c.v * dv / (2 * math.sqrt(self.acc * self.dec)))
        return self.acc * (1 - (c.v / v0) ** 4 - (star / max(gap, 0.5)) ** 2)

    def _step(self):
        t, dt = self.t, self.dt
        st = self.light(t)
        if st == 'green' and self.prev_light != 'green':
            for c in self.cars:
                c.plan = None
        self.prev_light = st
        while self.next < len(self.fleet) and self.fleet[self.next]['arrive'] <= t:          # come in if there is room
            f = self.fleet[self.next]
            v0 = f.get('v0', self.v0)
            last = self.cars[-1] if self.cars else None
            v = v0
            if last is not None:
                room = last.s - last.len
                if room < self.gap + min(v0, last.v) * self.headway + 2:
                    break
                v = min(v0, max(last.v, math.sqrt(2 * self.dec * max(0.0, room - self.gap))))
            self.cars.append(_Car(self.next, 0.0, v, f['len'], v0))
            self.next += 1
        acc = []
        for j, c in enumerate(self.cars):
            lead = self.cars[j - 1] if j else None
            gap, dv, s0 = 1e9, 0.0, self.gap
            if lead is not None:
                gap, dv = lead.s - lead.len - c.s, c.v - lead.v
            hold = False
            if c.s <= self.stop + 1e-6:                          # still before the line
                if st == 'red':
                    hold = c.plan != 'go'
                elif st == 'amber':
                    if c.plan is None:
                        c.plan = 'stop' if c.v * c.v / (2 * self.dec) <= self.stop - c.s + 1 else 'go'
                    hold = c.plan == 'stop'
                if lead is not None and not hold and lead.s - lead.len < self.clear + c.len + self.gap and lead.v < 0.3 * lead.v0:
                    hold = True                                  # the way out is full: wait at the line, not in the box
                if not hold and self.stop - c.s < c.v * c.v / (2 * self.dec) + 2 * c.len and any(o.inside() for o in self.cross):
                    hold = True                                  # someone is still crossing: let them clear first
                if hold and self.stop - c.s < gap:
                    gap, dv, s0 = self.stop - c.s, c.v, 2.0
            c.held = hold
            a = want = self._accel(c, gap, dv, s0)
            if c.v <= 0.0 and a > 0:                             # standing: go a beat after the way opens
                close = lead is not None and lead.s - lead.len - c.s < 4 * self.gap
                if close:                                        # behind someone: a beat after they start
                    if lead.went is None or t - lead.went < self.react:
                        a = 0.0
                else:                                            # at the line: a beat after it turns
                    if c.wait is None:
                        c.wait = t
                    if t - c.wait < self.react:
                        a = 0.0
            if want <= 0 or c.v > 0:
                c.wait = None
            acc.append(max(a, -3 * self.dec))
        for j, (c, a) in enumerate(zip(self.cars, acc)):
            before = c.s
            if c.v + a * dt < 0:
                c.s += c.v * c.v / (2 * -a) if a < 0 else 0.0
                c.v = 0.0
            else:
                c.s += c.v * dt + 0.5 * a * dt * dt
                c.v += a * dt
                if a < 0 and c.v < 0.012 * c.v0:                 # the last creep of a stop: stand still
                    c.v = 0.0
            if c.v <= 0.0:
                c.went = None
            elif c.went is None:
                c.went = t
            c.a = a
            lead = self.cars[j - 1] if j else None
            if lead is not None and c.s > lead.s - lead.len - self.gap * 0.4:      # never touch the one ahead
                c.s = max(before, lead.s - lead.len - self.gap * 0.4)
                c.v = min(c.v, lead.v)
            if c.held and before <= self.stop and c.s > self.stop:              # never roll over a held line
                c.s, c.v = self.stop, 0.0
        self.cars = [c for c in self.cars if c.s - c.len <= self.length]
        self.t = t + dt
        self.steps.append({c.i: (c.s, c.v, c.a) for c in self.cars})

    def at(self, t):
        """the lane at second t: [{'id', 's' (the front's distance along the lane), 'v', 'a', 'len', **fleet entry}]
        from the front of the queue to the back"""
        k = (t - self.t0) / self.dt
        while len(self.steps) < int(k) + 2:
            for ln in self.group:                                # lanes that meet at a junction move together
                if len(ln.steps) == len(self.steps):
                    ln._step()
        i = max(0, int(math.floor(k)))
        f = k - i
        A, B = self.steps[i], self.steps[min(i + 1, len(self.steps) - 1)]
        out = []
        for idx in sorted(set(A) | set(B)):
            if idx in A and idx in B:
                (s0, v0, a0), (s1, v1, a1) = A[idx], B[idx]
                sv = (s0 + (s1 - s0) * f, v0 + (v1 - v0) * f, a1 if f > 0.5 else a0)
            else:
                sv = A.get(idx) or B[idx]
            out.append(dict(self.fleet[idx], id=idx, s=sv[0], v=sv[1], a=sv[2]))
        return out


def link(lanes, cross):
    """Make lanes that meet at one junction move together, each giving way to the ones it crosses: cross[i] lists
    the lanes lane i crosses (a vehicle does not go over its line while one of theirs is still in the junction).
    The lanes must share t0 and dt."""
    for i, ln in enumerate(lanes):
        ln.group = lanes
        ln.cross = [lanes[j] for j in cross.get(i, ())]
    return lanes


def fleet(seed, rate, t0=-40.0, t1=600.0, L=100.0, mix=None):
    """A stream of vehicles for a Lane: arrivals at about `rate` a second (from t0 to t1, regular with some give),
    each one a car of some kind and colour, a bus, a truck, a motorbike or a bicycle, sized from a car's length L.
    seed: a number or a name (the same seed, the same stream). mix: {kind: weight} over 'car', 'bus', 'truck',
    'motorbike', 'bicycle'. Returns [{'arrive', 'len', 'w', 'v0' (as a part of the lane's), 'what', 'kind', 'col'}]."""
    import random
    import zlib
    rng = random.Random(seed if isinstance(seed, int) else zlib.crc32(str(seed).encode()))
    mix = mix or {'car': 0.74, 'bus': 0.06, 'truck': 0.07, 'motorbike': 0.08, 'bicycle': 0.05}
    names, weights = list(mix), list(mix.values())
    cols = ('primary', 'accent', 'paper', 'secondary', 'soft', 'muted')
    out, t = [], t0 + rng.random() / max(rate, 1e-6)
    while t < t1:
        what = rng.choices(names, weights)[0]
        kind = rng.choice(KINDS) if what == 'car' else what
        Lv = {'bus': 2.3, 'truck': 1.75, 'motorbike': 0.44, 'bicycle': 0.4}.get(what, 1.0) * L
        w = (_PLAN[kind]['W'] if what == 'car' else {'bus': BUS_W, 'truck': TRUCK_W, 'motorbike': MOTO_W, 'bicycle': BIKE_W}[what]) * Lv
        out.append({'arrive': t, 'len': Lv, 'w': w, 'what': what, 'kind': kind, 'col': rng.choice(cols),
                    'v0k': {'bus': 0.85, 'truck': 0.88, 'bicycle': 0.62}.get(what, 1.0), 'rider': rng.choice(cols)})
        t += (0.45 + 1.1 * rng.random()) / max(rate, 1e-6)
    return out


def draw_top(ctx, veh, x, y, heading, lights=0.0, brake=0.0, beams=True):
    """one vehicle of a fleet() seen from above, its middle at (x, y): the right top view for its kind"""
    what, L = veh['what'], veh['len']
    if what == 'bus':
        return bus_top(ctx, x, y, L, veh['col'] if veh['col'] != 'paper' else 'secondary', heading, lights, brake, beams=beams)
    if what == 'truck':
        return truck_top(ctx, x, y, L, veh['col'], 'paper', heading, lights, brake, beams=beams)
    if what == 'motorbike':
        return motorbike_top(ctx, x, y, L, veh['col'], heading, lights, brake, rider=veh['rider'], beams=beams)
    if what == 'bicycle':
        return bicycle_top(ctx, x, y, L, veh['col'], heading, rider=veh['rider'])
    return car_top(ctx, x, y, L, veh['col'], heading, lights, brake, veh['kind'], beams=beams)


def top_beams(ctx, veh, x, y, heading, lights):
    """only the headlight beams of a fleet() vehicle seen from above (the ones draw_top leaves out with beams=False)"""
    if lights <= 0.01 or veh['what'] == 'bicycle':
        return
    s = look.S()
    what, L = veh['what'], veh['len']
    col = C.mixc(s.paper, s.accent, 0.35)
    ctx.save(); ctx.translate(x, y); ctx.rotate(heading)
    if what == 'motorbike':
        _beam(ctx, L * 0.42, 0, 1, L * 0.9, L * 0.3, col, lights)
    else:
        hw, u, ln, sp = ((BUS_W * L / 2, 0.49, 0.45, 0.12) if what == 'bus' else (TRUCK_W * L / 2 * 0.92, 0.49, 0.5, 0.14)
                         if what == 'truck' else (_PLAN[veh['kind']]['W'] / 2 * L, 0.48, 0.7, 0.22))
        for sy_ in (-1, 1):
            _beam(ctx, L * u, sy_ * hw * 0.6, 1, L * ln, L * sp, col, lights)
    ctx.restore()


def _rect_hit(a, b):
    """do two oriented rectangles (lists of four corners) overlap? (separating axes)"""
    for poly in (a, b):
        for i in range(4):
            x0, y0 = poly[i]
            x1, y1 = poly[(i + 1) % 4]
            nx, ny = y0 - y1, x1 - x0
            pa = [nx * px + ny * py for px, py in a]
            pb = [nx * px + ny * py for px, py in b]
            if max(pa) <= min(pb) or max(pb) <= min(pa):
                return False
    return True


def traffic_problems(lanes, t0=0.0, t1=40.0, step=0.1):
    """What is wrong with traffic over [t0, t1]: lanes is [(Lane, place)] where place(s) -> (x, y, heading) on
    screen (s along the lane) and each fleet entry has 'w' (its width). Finds: two vehicles that overlap anywhere
    (in a lane, or crossing in the junction), one that passes the one ahead, one that crosses its line on red, one
    that stands still inside the junction, a queue that pulls away all at once (each must start at least half a
    beat after the one ahead), a stopped gap shorter than half the lane's gap. Returns [problem, ...]."""
    bad = []
    prev = {}
    starts = []
    n = int(round((t1 - t0) / step))
    for q in range(n + 1):
        t = t0 + q * step
        boxes = []
        for li, (lane, place) in enumerate(lanes):
            vs = lane.at(t)
            st = lane.light(t)
            for j, v in enumerate(vs):
                x, y, hd = place(v['s'] - v['len'] / 2)
                ch, sh_ = math.cos(hd), math.sin(hd)
                hl, hw = v['len'] / 2, v['w'] / 2
                boxes.append((li, v['id'], x, y, math.hypot(hl, hw),
                              [(x + ch * u - sh_ * w, y + sh_ * u + ch * w) for u, w in ((-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw))]))
                key = (li, v['id'])
                if key in prev:
                    ps, pv = prev[key]
                    if ps <= lane.stop < v['s'] and st == 'red' and lane.light(t - step) == 'red':
                        bad.append(f'{t:.1f} s: lane {li} vehicle {v["id"]} crosses its line on red')
                    if pv >= 1.0 > v['v'] and lane.stop < v['s'] and v['s'] - v['len'] < lane.clear:
                        bad.append(f'{t:.1f} s: lane {li} vehicle {v["id"]} stops inside the junction')
                prev[key] = (v['s'], v['v'])
                if j and vs[j - 1]['s'] < v['s']:
                    bad.append(f'{t:.1f} s: lane {li} vehicle {v["id"]} passes the one ahead')
                if j and v['v'] < 1 and vs[j - 1]['v'] < 1 and vs[j - 1]['s'] - vs[j - 1]['len'] - v['s'] < lane.gap * 0.5:
                    bad.append(f'{t:.1f} s: lane {li} vehicle {v["id"]} stands {vs[j - 1]["s"] - vs[j - 1]["len"] - v["s"]:.1f} px behind the one ahead')
            if q and st == 'green' and lane.light(t - step) != 'green':         # the queue: stopped, each close behind the next
                ids, ahead = [], None
                for v in vs:
                    if v['s'] > lane.stop + 1:
                        continue
                    if v['v'] >= 1 or (ahead is None and lane.stop - v['s'] > v['len']) or \
                            (ahead is not None and ahead['s'] - ahead['len'] - v['s'] > 4 * lane.gap):
                        break
                    ids.append(v['id']); ahead = v
                starts.append((li, lane, t, ids))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                if math.hypot(a[2] - b[2], a[3] - b[3]) < a[4] + b[4] and _rect_hit(a[5], b[5]):
                    bad.append(f'{t:.1f} s: lane {a[0]} vehicle {a[1]} overlaps lane {b[0]} vehicle {b[1]}')
    for li, lane, tg, ids in starts:                             # the start wave runs back along the queue
        went = {}
        for q in range(1, int(6 / step)):
            for v in lane.at(tg + q * step):
                if v['id'] in ids and v['id'] not in went and v['v'] > 5:
                    went[v['id']] = tg + q * step
        times = [went.get(i) for i in ids]
        for a, b in zip(times, times[1:]):
            if a is not None and b is not None and b - a < max(0.25, lane.react * 0.6):
                bad.append(f'{tg:.1f} s: lane {li} pulls away all at once ({b - a:.2f} s between two starts)')
                break
    return bad


class _Platoon:
    """a lane whose queue moves as one block (everyone starts the moment it goes green): the start-wave self-test"""

    def __init__(self, lane):
        self.lane = lane
        self.light, self.stop, self.clear, self.gap, self.react = lane.light, lane.stop, lane.clear, lane.gap, lane.react

    def at(self, t):
        """the lane's vehicles, the queue at the last red sliding off together"""
        vs = self.lane.at(t)
        t_red = math.floor(t / 7.0) * 7.0
        if self.light(t) == 'green' and t - t_red < 3:
            go = 0.5 * 260 * (t - t_red) ** 2
            base = self.lane.at(t_red - 1e-3)
            pos = {v['id']: v['s'] for v in base if v['v'] < 1}
            vs = [dict(v, s=pos[v['id']] + go, v=260 * (t - t_red)) if v['id'] in pos else v for v in vs]
        return vs


def _crossroads(rate=0.45, react=0.35, ignore=None, L=100.0):
    """a test junction for the check: two roads crossing, one lane each way, the lights taking turns, each road giving
    way to the other in the box; ignore: a road (0 or 1) that drives through its reds and gives way to no one (the
    self-test)"""
    lane, stop = L * 0.8, L * 1.6
    far = L * 9
    out = []
    for li, (k, sg) in enumerate(((0, 1), (0, -1), (1, 1), (1, -1))):
        light = (lambda t: 'green') if ignore == k else (lambda t, k=k: light_cycle(t, 7.0, k))
        fl = fleet(f'check-{li}', rate, -40.0, 120.0, L)
        for f in fl:
            f['v0'] = 300.0 * f['v0k']
        ln = Lane(2 * far, far - stop, far + stop, light, fl, react=react)
        off = lane / 2 * (1 if k == 0 else -1) * sg

        def place(s, k=k, sg=sg, off=off):
            q = s - far
            if k == 0:
                return (sg * q, off, 0.0 if sg > 0 else math.pi)
            return (-off, sg * q, math.pi / 2 if sg > 0 else -math.pi / 2)
        out.append((ln, place))
    cross = {0: (2, 3), 1: (2, 3), 2: (0, 1), 3: (0, 1)}
    link([ln for ln, _ in out], {i: () if ignore == (i // 2) else c for i, c in cross.items()})
    return out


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

    def studio(ctx):
        s = look.S()
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, _tone('floor'))
            ctx.set_source(C.lgrad(0, 0, 0, H, [(0, C.alpha(s.paper, 0.25)), (1, C.alpha(s.paper, 0.0))]))
            ctx.rectangle(-50, -50, W + 100, H + 100); ctx.fill()

    shots = []
    for i, kind in enumerate(KINDS):
        def views(ctx, t, kind=kind, col=cols[i]):
            ground(ctx)
            Ls = W * 0.38
            car(ctx, W * 0.24, gy, Ls, kind, col, roll=t * 300)
            car_front(ctx, W * 0.63, gy, width(kind, Ls), kind, col)                # the same car: its width from the same numbers
            car_rear(ctx, W * 0.85, gy, width(kind, Ls), kind, col)
        views.__name__ = f'{kind}: side, front, rear'
        shots.append(views)

    def facing(ctx, t):
        ground(ctx)
        car(ctx, W * 0.27, gy, W * 0.4, 'sedan', 'soft', facing=-1, roll=t * 300)
        car(ctx, W * 0.73, gy, W * 0.4, 'hatch', 'accent', facing=1, roll=t * 300, lift=10, pitch=0.03)
    facing.__name__ = 'facing left; braking'

    def night(ctx, t):
        ground(ctx, True)
        car(ctx, W * 0.27, gy, W * 0.36, 'suv', 'primary', lights=1.0, brake=1.0, facing=-1)
        car_front(ctx, W * 0.63, gy, width('suv', W * 0.36), 'suv', 'primary', lights=1.0)
        car_rear(ctx, W * 0.85, gy, width('suv', W * 0.36), 'suv', 'primary', brake=1.0)
    night.__name__ = 'night: lights and brake'

    def big(ctx, t):
        ground(ctx)
        bus(ctx, W * 0.5, gy, W * 0.86, riders=True, roll=t * 300, door=1.0, rear_door=0.45)
    big.__name__ = 'bus: doors folding open'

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
    two.__name__ = 'bicycle, motorbikes'
    def service(ctx, t):
        ground(ctx)
        for i, (kind, k, c_) in enumerate((('sedan', 'taxi', 'accent'), ('suv', 'police', 'paper'), ('van', 'ambulance', 'paper'), ('hatch', 'rack', 'secondary'))):
            L_ = W * 0.225
            a = car(ctx, W * (0.13 + 0.245 * i), gy, L_, kind, c_)
            roof_kit(ctx, a, L_, k, t=t + 0.15)
    service.__name__ = 'roof kits'

    def riders_(ctx, t):
        ground(ctx)
        a = bicycle(ctx, W * 0.2, gy, W * 0.3, roll=t * 200)
        rider(ctx, a, W * 0.3)
        a = motorbike(ctx, W * 0.55, gy, W * 0.3, 'accent', roll=t * 200)
        rider(ctx, a, W * 0.3, 'primary')
        a = motorbike(ctx, W * 0.85, gy, W * 0.26, 'secondary', facing=-1, box=True)
        rider(ctx, a, W * 0.26, 'accent', facing=-1, helmet='primary')
    riders_.__name__ = 'riders on two wheels'

    def rail(ctx, t):
        ground(ctx)
        track(ctx, gy - H * 0.02, scroll=t * 300)
        train(ctx, W * 0.5, gy - H * 0.02, W * 0.94, cars=3, riders=True, roll=t * 300)
    rail.__name__ = 'train on its track'

    def air(ctx, t):
        ground(ctx)
        plane(ctx, W * 0.27, H * 0.2, W * 0.44, tilt=0.14)
        L_ = W * 0.62
        plane(ctx, W * 0.6, gy - L_ * 0.114, L_, facing=-1, gear=1.0, tail='accent', shadow=True)
    air.__name__ = 'plane: climbing; wheels down'

    def above(ctx, t):
        s = look.S()
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, C.mixc(_tone('floor'), s.ink, 0.5))
            for i in range(-1, 9):
                C.rect(ctx, W * 0.14 * i, H * 0.5 - H * 0.008, W * 0.07, H * 0.016, C.alpha(s.paper, 0.7))
        for i, kind in enumerate(('hatch', 'sedan', 'pickup', 'van')):
            car_top(ctx, W * (0.14 + 0.24 * i), H * (0.28 if i % 2 else 0.72), W * 0.2, cols[i], heading=0.0 if i % 2 == 0 else math.pi, kind=kind)
        car_top(ctx, W * 0.5, H * 0.5, W * 0.17, 'paper', heading=-0.6, lights=0.0)
    above.__name__ = 'from above: cars'
    def turn(ctx, t):
        studio(ctx)
        for i in range(8):
            yaw = i * math.pi / 4
            car_angle(ctx, W * (0.14 + 0.24 * (i % 4)), H * (0.44 if i < 4 else 0.9), W * 0.19, 'hatch', 'primary', yaw=yaw, roll=t * 200)
    turn.__name__ = 'car_angle: eight angles'

    def q34(ctx, t):
        studio(ctx)
        for i, kind in enumerate(KINDS):
            car_three_quarter(ctx, W * (0.1 + 0.2 * i), H * 0.43, W * 0.165, kind, cols[i], 'front')
            car_three_quarter(ctx, W * (0.1 + 0.2 * i), H * 0.9, W * 0.165, kind, cols[i], 'rear', brake=1.0)
    q34.__name__ = 'three-quarters: front, rear'

    def doors(ctx, t):
        studio(ctx)
        car(ctx, W * 0.21, gy, W * 0.36, 'hatch', 'accent', door=1.0)
        car_angle(ctx, W * 0.7, gy, W * 0.4, 'sedan', 'secondary', yaw=-0.75, door=0.8)
    doors.__name__ = 'doors open on their hinges'

    def buses(ctx, t):
        studio(ctx)
        bus_angle(ctx, W * 0.29, gy - H * 0.1, W * 0.5, yaw=0.62, riders=True, door=0.8, roll=t * 300)
        bus_angle(ctx, W * 0.77, gy - H * 0.13, W * 0.42, 'primary', yaw=-2.35, brake=1.0, riders=True)
    buses.__name__ = 'bus_angle: doors, brakes'

    def trucks(ctx, t):
        studio(ctx)
        s = look.S()
        for x_, y_, L_, c_, kw in ((W * 0.28, gy - H * 0.12, W * 0.46, 'accent', dict(yaw=0.62, lights=1.0, roll=t * 300)),
                                   (W * 0.76, gy - H * 0.14, W * 0.4, 'primary', dict(yaw=-2.4, brake=1.0))):
            a = truck_angle(ctx, x_, y_, L_, c_, **kw)
            if a['sign'] is not None:                           # a mark and a bar on the box: they read left to right
                w_, h_ = a['sign_size']
                ctx.save(); ctx.transform(a['sign'])
                C.circle(ctx, w_ * 0.2, h_ * 0.5, h_ * 0.26, s.col(c_))
                C.rect(ctx, w_ * 0.38, h_ * 0.36, w_ * 0.5, h_ * 0.1, C.alpha(s.ink, 0.7), h_ * 0.03)
                C.rect(ctx, w_ * 0.38, h_ * 0.54, w_ * 0.32, h_ * 0.08, C.alpha(s.ink, 0.4), h_ * 0.03)
                ctx.restore()
    trucks.__name__ = 'truck_angle: box sign'

    def ride(ctx, t):
        ground(ctx)
        L_ = W * 0.27

        def stop(tt):                                          # steady, then a stop over half a second
            return 300 * tt if tt < 1 else 300 + 300 * (tt - 1) - 300 * (tt - 1) ** 2 if tt < 1.5 else 375

        def go(tt):
            return 0.0 if tt < 1 else 0.5 * 600 * (tt - 1) ** 2
        b = springs(1.25, stop, L_)
        car(ctx, W * 0.17, gy, L_, 'sedan', 'primary', pitch=b['pitch'], lift=b['lift'], brake=1.0)
        g = springs(1.3, go, L_)
        car(ctx, W * 0.5, gy, L_, 'hatch', 'accent', pitch=g['pitch'], lift=g['lift'])
        r = springs(1.6, lambda tt: 400 * tt, L_, heading=lambda tt: 0.0 if tt < 1 else -0.9 * (tt - 1))
        car_rear(ctx, W * 0.84, gy, width('suv', L_), 'suv', 'soft', lean=r['lean'], lift=r['lift'])
    ride.__name__ = 'springs: dip, squat, lean'

    def tops(ctx, t):
        s = look.S()
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, C.mixc(_tone('floor'), s.ink, 0.5))
            for i in range(-1, 9):
                C.rect(ctx, W * 0.14 * i, H * 0.5 - H * 0.008, W * 0.07, H * 0.016, C.alpha(s.paper, 0.7))
        bus_top(ctx, W * 0.27, H * 0.27, W * 0.46, heading=math.pi)          # traffic keeps right: this lane goes left
        truck_top(ctx, W * 0.75, H * 0.27, W * 0.36, heading=math.pi)
        car_top(ctx, W * 0.15, H * 0.73, W * 0.2, 'accent', kind='suv')
        motorbike_top(ctx, W * 0.4, H * 0.73, W * 0.11, 'primary', rider='accent')
        motorbike_top(ctx, W * 0.57, H * 0.73, W * 0.11, 'secondary', box=True, rider='primary', helmet='paper')
        bicycle_top(ctx, W * 0.76, H * 0.73, W * 0.1, 'soft', rider='secondary')
        bicycle_top(ctx, W * 0.9, H * 0.73, W * 0.1, 'accent')
    tops.__name__ = 'above: bus, truck, bikes'

    def queue(ctx, t):
        s = look.S()
        L_ = W * 0.085
        stop_x = W * 0.66
        lane_y = H * 0.6
        road = C.mixc(_tone('floor'), s.ink, 0.5)
        pave = C.mixc(_tone('floor'), s.paper, 0.45)
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, pave)
            C.rect(ctx, -50, H * 0.3, W + 100, H * 0.4, road)
            C.rect(ctx, stop_x + L_ * 0.15, H * 0.3, L_ * 1.6, H * 0.4, C.mixc(road, pave, 0.12))    # the junction
        for i in range(12):                                     # the middle line, the zebra, the stop line
            x_ = i * L_ * 1.1
            if x_ < stop_x - L_ * 0.2:
                C.rect(ctx, x_, H * 0.495, L_ * 0.5, H * 0.01, C.alpha(s.paper, 0.8))
        for j in range(6):
            C.rect(ctx, stop_x - L_ * 0.42, H * 0.3 + H * 0.4 * (j + 0.2) / 6, L_ * 0.4, H * 0.4 / 6 * 0.6, C.alpha(s.paper, 0.8))
        C.rect(ctx, stop_x - L_ * 0.5, H * 0.5, L_ * 0.06, H * 0.2, C.alpha(s.paper, 0.9))
        fl = fleet('sheet-queue', 0.5, -40.0, 60.0, L_)
        for f in fl:
            f['v0'] = L_ * 2.9 * f['v0k']
        line = stop_x - L_ * 0.5
        ln = Lane(W + L_ * 4, line + L_ * 2, line + L_ * 4, lambda tt: light_cycle(tt, 7.0, 0), fl, v0=L_ * 2.9,
                  acc=L_ * 2.4, dec=L_ * 3.4, gap=L_ * 0.2, react=0.4)
        tq = 7.9
        for v in reversed(ln.at(tq)):
            draw_top(ctx, v, v['s'] - L_ * 2 - v['len'] / 2, lane_y, 0.0, brake=1.0 if v['v'] < 1 else 0.0)
        lamp = {'green': _tone('ok'), 'amber': s.accent, 'red': _tone('alarm')}[light_cycle(tq, 7.0, 0)]
        lx, ly = stop_x - L_ * 0.45, H * 0.76
        look.block(ctx, lambda: C.rrect(ctx, lx - L_ * 0.15, ly - L_ * 0.15, L_ * 0.3, L_ * 0.3, L_ * 0.08), C.mixc(s.ink, s.muted, 0.25), shadow=False)
        C.circle(ctx, lx, ly, L_ * 0.09, lamp)
        _glow(ctx, lx, ly, L_ * 0.4, lamp, 0.6)
    queue.__name__ = 'Lane: a queue pulls away'
    shots += [facing, night, turn, q34, doors, buses, trucks, ride, big, tr, two, service, riders_, rail, air, above, tops, queue]
    return types.SimpleNamespace(DUR=float(len(shots)), SHOTS=[(float(i), float(i + 1), fn) for i, fn in enumerate(shots)], _dir=root)


def sheet(path, brand=None, cols=3, tw=960):
    """a contact sheet of every vehicle and every view, in the given brand (default: examples/blank)"""
    from . import render
    m = _sheet_film(brand)
    render._film = m
    return render.sheet(m, path, cols=cols, tw=tw)


# ---------- the check: python -m motionkit.vehicles --check ----------
def _listen(fn, w=1600, h=900):
    """run fn(ctx) on a clear surface while the vehicles log their wheels; returns (the log, the drawn mask)"""
    import cairo
    import numpy as np
    global _LOG
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    _LOG = []
    try:
        fn(ctx)
    finally:
        log, _LOG = _LOG, None
    surf.flush()
    px = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride() // 4, 4)[:, :w]
    return log, px[:, :, 3] > 127, px.copy()


def _box(m):
    """the bounding box (x0, y0, x1, y1) of a mask, in pixels"""
    import numpy as np
    ys, xs = np.nonzero(m)
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else (0, 0, 0, 0)


def _wheels(log, what=('wheel', 'wheel3')):
    return [e for e in log if e['what'] in what]


_GY, _X0, _LEN = 700.0, 800.0, 1000.0                        # the check's stage: the ground line, the middle, a length


def contact_problems(lift=0.0):
    """wheels that do not touch the ground: every side view (each car both ways, on its springs too, the bus, the
    truck, the two-wheelers, the train on its rail, the plane on its gear) and car_angle() seen level from any side.
    lift > 0 draws every vehicle that far above its ground (the self-test). Returns [(what, worst gap in px)]."""
    G, X, L = _GY, _X0, _LEN
    cases = []
    for kind in KINDS:
        for f in (1, -1):
            cases.append((f'{kind} facing {f}', lambda ctx, kind=kind, f=f: car(ctx, X, G - lift, L, kind, facing=f, roll=37, lift=14, pitch=0.05, shadow=False)))
        for yaw in (0.0, 0.75, 2.2, -0.75, math.pi):
            cases.append((f'{kind} car_angle yaw {yaw:.2f}', lambda ctx, kind=kind, yaw=yaw: car_angle(ctx, X, G - lift, L * 0.8, kind, yaw=yaw, elev=0.0, roll=21, lift=9, pitch=0.04, lean=0.05, shadow=False)))
    cases += [('bus', lambda ctx: bus(ctx, X, G - lift, L * 1.4, roll=50, door=1.0, shadow=False)),
              ('truck', lambda ctx: truck(ctx, X, G - lift, L * 1.2, roll=50, facing=-1, shadow=False)),
              ('motorbike', lambda ctx: motorbike(ctx, X, G - lift, L * 0.5, roll=50, box=True, shadow=False)),
              ('bicycle', lambda ctx: bicycle(ctx, X, G - lift, L * 0.5, roll=50, facing=-1, shadow=False)),
              ('train', lambda ctx: train(ctx, X, G - lift, L * 1.5, cars=2, roll=50, shadow=False))]
    for yaw in (0.0, 0.75, 2.2, -0.75, -2.4, math.pi):
        cases.append((f'bus_angle yaw {yaw:.2f}', lambda ctx, yaw=yaw: bus_angle(ctx, X, G - lift, L * 1.2, yaw=yaw, elev=0.0, roll=33, lift=6, pitch=0.02, door=1.0, shadow=False)))
        cases.append((f'truck_angle yaw {yaw:.2f}', lambda ctx, yaw=yaw: truck_angle(ctx, X, G - lift, L * 1.1, yaw=yaw, elev=0.0, roll=33, lift=6, pitch=0.02, shadow=False)))
    out = []
    for name, fn in cases:
        log = _listen(fn)[0]
        gaps = [max(abs(e['y'] - e['ground']), abs(e['ground'] - G)) if e['what'] == 'wheel3' else abs(e['y'] + e['r'] - G)
                for e in _wheels(log)]
        if not gaps:
            out.append((name + ': no wheels drawn', 99.0))
            continue
        out.append((name, max(gaps)))
    A = {}
    log = _listen(lambda ctx: A.update(plane(ctx, X, G - L * 0.4 * 0.114 - lift, L * 0.4, gear=1.0)))[0]
    out.append(('plane, wheels down', max(max(abs(e['y'] + e['r'] - G), abs(e['y'] + e['r'] - A['ground'])) for e in _wheels(log))))
    return out


def _side_runs(draw, n=6, step=9.0):
    """the wheels of a side view over n frames while it travels step pixels a frame: [(dx, turned)] per wheel"""
    logs = [_wheels(_listen(lambda ctx, i=i: draw(ctx, i * step))[0], ('wheel',)) for i in range(n)]
    runs = []
    for a, b in zip(logs, logs[1:]):
        for e0, e1 in zip(a, b):
            runs.append((e1['x'] - e0['x'], (e1['a'] - e0['a']) * e0['r']))
    return runs


def skid_problems(roll_k=1.0, angle_step=None):
    """wheels that skate: over six frames of travel the rim must turn exactly as far as the wheel moves (side views
    of every vehicle both ways, car_angle() moved by its 'ahead' step at four angles, bus_angle() and truck_angle() at
    two). roll_k scales the roll a
    film passes (1 is right; 0 skates, 2 spins) and angle_step replaces car_angle's step (both for the self-test).
    Returns [(what, worst slip as a part of the travel)]."""
    import cairo
    X, G, L = _X0, _GY, _LEN * 0.6
    out = []
    sides = [('car', lambda ctx, f, d: car(ctx, X + f * d, G, L, 'sedan', facing=f, roll=roll_k * d, shadow=False)),
             ('bus', lambda ctx, f, d: bus(ctx, X + f * d, G, L * 1.5, facing=f, roll=roll_k * d, shadow=False)),
             ('truck', lambda ctx, f, d: truck(ctx, X + f * d, G, L * 1.3, facing=f, roll=roll_k * d, shadow=False)),
             ('motorbike', lambda ctx, f, d: motorbike(ctx, X + f * d, G, L * 0.5, facing=f, roll=roll_k * d, shadow=False)),
             ('bicycle', lambda ctx, f, d: bicycle(ctx, X + f * d, G, L * 0.5, facing=f, roll=roll_k * d, shadow=False))]
    for name, fn in sides:
        for f in (1, -1):
            runs = _side_runs(lambda ctx, d, fn=fn, f=f: fn(ctx, f, d))
            out.append((f'{name} facing {f}', max(abs(t - dx) / max(abs(dx), 1e-6) for dx, t in runs)))
    angled = [('car_angle', yaw, L, lambda ctx, x, y, Lv, yaw, d: car_angle(ctx, x, y, Lv, 'hatch', yaw=yaw, elev=0.22, roll=roll_k * d, shadow=False))
              for yaw in (0.75, -0.75, 2.4, 1.2)]
    angled += [('bus_angle', yaw, L * 1.5, lambda ctx, x, y, Lv, yaw, d: bus_angle(ctx, x, y, Lv, yaw=yaw, elev=0.22, roll=roll_k * d, shadow=False))
               for yaw in (0.75, -2.4)]
    angled += [('truck_angle', yaw, L * 1.3, lambda ctx, x, y, Lv, yaw, d: truck_angle(ctx, x, y, Lv, yaw=yaw, elev=0.22, roll=roll_k * d, shadow=False))
               for yaw in (2.3, -0.7)]
    for name, yaw, Lv, draw in angled:
        elev = 0.22
        cam0 = Cam(X, G, Lv, yaw, elev)
        ahead = angle_step(yaw, elev) if angle_step else (cam0.cy, cam0.se * cam0.sy)
        logs = [_wheels(_listen(lambda ctx, d=i * 9.0: draw(ctx, X + d * ahead[0], G + d * ahead[1], Lv, yaw, d))[0], ('wheel3',))
                for i in range(6)]
        inv = cam0.ground()
        inv.invert()
        worst = 0.0
        for a, b in zip(logs, logs[1:]):
            for e0, e1 in zip(a, b):
                g0, g1 = inv.transform_point(e0['cx'], e0['cy']), inv.transform_point(e1['cx'], e1['cy'])
                travel, sideways = (g1[0] - g0[0]) * Lv, (g1[1] - g0[1]) * Lv
                turned = (e1['a'] - e0['a']) * e0['r']
                worst = max(worst, (abs(turned - travel) + abs(sideways)) / max(abs(travel), 1.0))
        out.append((f'{name} yaw {yaw:.2f}', worst))
    return out


def _bounds(fn):
    log, m, _ = _listen(fn)
    return log, m, _box(m)


def view_problems(top_L=1.0, top_kind=None, top_of=None, angle_L=1.0):
    """one vehicle, one size in every view: for each car the side view against car_angle() seen level from the same
    side (the silhouettes overlap), the front view's roof as high as the side's, the view from above as long as the
    side, as wide as the front and with its wheels where the side has them; the bus, the truck and the two-wheelers
    from above against their side views, and the bus's and the truck's side views against bus_angle() and
    truck_angle() seen level from both sides. top_L scales the views from above, top_kind swaps the car seen from
    above, top_of swaps the bus's view from above and angle_L scales the views at an angle (each a self-test). Returns [(what, measure, limit)]."""
    import numpy as np
    X, G, L = _X0, _GY, _LEN
    out = []
    for kind in KINDS:
        W = _PLAN[kind]['W']
        for f, yaw in ((1, 0.0), (-1, math.pi)):
            ls, ms, bs = _bounds(lambda ctx: car(ctx, X, G, L, kind, facing=f, shadow=False))
            la, ma, ba = _bounds(lambda ctx: car_angle(ctx, X, G, L * angle_L, kind, yaw=yaw, elev=0.0, shadow=False))
            iou = (ms & ma).sum() / max(1, (ms | ma).sum())
            out.append((f'{kind} facing {f}: side against car_angle, 1 - overlap', 1 - iou, 0.03))
            out.append((f'{kind} facing {f}: side against car_angle, box edges (px)', max(abs(p - q) for p, q in zip(bs, ba)), 3.0))
        ls, ms, bs = _bounds(lambda ctx: car(ctx, X, G, L, kind, shadow=False))
        _, mf, bf = _bounds(lambda ctx: car_front(ctx, X, G, W * L, kind, elev=0.0, shadow=False))
        _, mr, br = _bounds(lambda ctx: car_rear(ctx, X, G, W * L, kind, elev=0.0, shadow=False))
        _, m3, b3 = _bounds(lambda ctx: car_angle(ctx, X, G, L, kind, yaw=0.75, elev=0.0, shadow=False))
        out.append((f'{kind}: roof height, side against front, rear and three-quarter (px)', max(abs(bs[1] - b[1]) for b in (bf, br, b3)), 2.0))
        kt = top_kind or kind
        lt, mt, bt = _bounds(lambda ctx: car_top(ctx, X, 450, L * top_L, kind=kt, shadow=False))
        out.append((f'{kind}: length, side against top (part of L)', abs((bs[2] - bs[0]) - (bt[2] - bt[0])) / L, 0.012))
        col = int(X - 0.1 * L)
        rows = np.nonzero(mt[:, col])[0]
        top_w = rows.max() - rows.min() if len(rows) else 0
        belt = _SIDE[kind]['belt']
        fr = mf[int(G - (belt - 0.025) * L)]
        front_w = np.ptp(np.nonzero(fr)[0]) if fr.any() else 0
        out.append((f'{kind}: width, top against front (part of W)', abs(top_w - front_w) / (W * L), 0.015))
        side_u = sorted((e['x'] - X) / L for e in _wheels(ls))
        side_r = [e['r'] for e in _wheels(ls)]
        tyres = [e for e in lt if e['what'] == 'tyre']
        top_u = sorted(set(round((e['x'] - X) / L, 6) for e in tyres))
        out.append((f'{kind}: wheelbase and wheels, top against side (part of L)',
                    max([abs(a - b) for a, b in zip(side_u, top_u)] + [abs(len(side_u) - len(top_u))]), 0.002))
        out.append((f'{kind}: tyre size, top against side (part)', max(abs(e['r'] - side_r[0]) / side_r[0] for e in tyres), 0.01))
    for name, side_fn, top_fn, Lk, length in (
            ('bus', bus, bus_top, 1.5, True), ('truck', truck, truck_top, 1.3, True),
            ('motorbike', motorbike, motorbike_top, 0.5, False), ('bicycle', bicycle, bicycle_top, 0.5, False)):
        Lv = L * Lk
        top_fn = (top_of or top_fn) if name == 'bus' else top_fn
        ls, ms, bs = _bounds(lambda ctx: side_fn(ctx, X, G, Lv, shadow=False))
        lt, mt, bt = _bounds(lambda ctx: top_fn(ctx, X, 450, Lv * top_L, shadow=False))
        side_u = sorted((e['x'] - X) / Lv for e in _wheels(ls))
        side_r = [e['r'] for e in _wheels(ls)]
        tyres = [e for e in lt if e['what'] == 'tyre']
        top_u = sorted(set(round((e['x'] - X) / Lv, 6) for e in tyres))
        out.append((f'{name}: wheels, top against side (part of L)',
                    max([abs(a - b) for a, b in zip(side_u, top_u)] + [abs(len(side_u) - len(top_u))]), 0.002))
        out.append((f'{name}: tyre size, top against side (part)', max(abs(e['r'] - side_r[0]) / side_r[0] for e in tyres), 0.01))
        if length:
            out.append((f'{name}: length, side against top (part of L)', abs((bs[2] - bs[0]) - (bt[2] - bt[0])) / Lv, 0.012))
    Lb = L * 1.3
    for f, yaw, side in ((1, 0.0, 'kerb'), (-1, math.pi, 'street')):
        for name, side_fn, angle_fn in (('bus', lambda ctx: bus(ctx, X, G, Lb, facing=f, side=side, shadow=False),
                                         lambda ctx: bus_angle(ctx, X, G, Lb * angle_L, yaw=yaw, elev=0.0, shadow=False)),
                                        ('truck', lambda ctx: truck(ctx, X, G, Lb, facing=f, shadow=False),
                                         lambda ctx: truck_angle(ctx, X, G, Lb * angle_L, yaw=yaw, elev=0.0, shadow=False))):
            _, ms, bs = _bounds(side_fn)
            _, ma, ba = _bounds(angle_fn)
            iou = (ms & ma).sum() / max(1, (ms | ma).sum())
            out.append((f'{name} facing {f}: side against {name}_angle, 1 - overlap', 1 - iou, 0.03))
            out.append((f'{name} facing {f}: side against {name}_angle, box edges (px)', max(abs(p - q) for p, q in zip(bs, ba)), 3.0))
    return out


def door_problems(swing=1.0):
    """doors that leave their hinge or swing into the body: every car's front door, both sides, from shut to open
    (its hinge edge stays put, every point stays outside the body, its free edge only moves out), the door opening
    from shut without a jump in car() and car_angle(), and the bus's folding doors (shut at 0, and never drawing
    outside their doorway). swing -1 swings the car doors the wrong way (the self-test). Returns [(what, measure,
    limit)]."""
    import numpy as np
    out = []
    for kind in KINDS:
        sh = _car_shell(kind)
        outline, _, ur, uf = _door_shape(kind)
        worst_h = worst_in = 0.0
        back = True
        for side in (-1, 1):
            prev = None
            for q in range(13):
                ang = swing * DOOR_OPEN * q / 12
                pts = _door_open(sh, kind, side, ang, outline)
                shut = _door_open(sh, kind, side, 0.0, outline)
                for (u, v), P, P0 in zip(outline, pts, shut):
                    if abs(u - uf) < 1e-9:
                        worst_h = max(worst_h, math.dist(P, P0))
                    worst_in = max(worst_in, sh.hw(v) - side * P[1])
                free = max(side * P[1] for P in pts)
                if prev is not None and free < prev - 1e-9:
                    back = False
                prev = free
        out.append((f'{kind}: the hinge edge moves (part of L)', worst_h, 1e-6))
        out.append((f'{kind}: the door goes into the body (part of L)', worst_in, 1e-6))
        out.append((f'{kind}: the free edge swings back in while opening', 0.0 if back else 1.0, 0.5))
    X, G, L = _X0, _GY, _LEN * 0.8
    for name, fn in (('car()', lambda ctx, d: car(ctx, X, G, L, 'hatch', door=d, shadow=False)),
                     ('car_angle()', lambda ctx, d: car_angle(ctx, X, G, L, 'hatch', yaw=0.75, door=d, shadow=False))):
        frames = [_listen(lambda ctx, d=d: fn(ctx, d))[2].astype(np.int16) for d in (0.0, 1 / 30, 2 / 30)]
        area = max(1, (frames[0][:, :, 3] > 127).sum())
        jump = max((np.abs(a - b).max(axis=2) > 24).sum() for a, b in zip(frames, frames[1:])) / area
        out.append((f'{name} door opening: the most pixels that change in one frame (part of the car)', jump, 0.02))
    Lb = _LEN * 1.4
    A = {}
    shut = _listen(lambda ctx: A.update(bus(ctx, X, G, Lb, shadow=False)))[2].astype(np.int16)
    for d in (0.002, 0.5, 1.0):
        img = _listen(lambda ctx: bus(ctx, X, G, Lb, door=d, rear_door=d, shadow=False))[2].astype(np.int16)
        diff = np.abs(img - shut).max(axis=2) > 2
        if d < 0.01:
            out.append(('bus doors at 0.002: pixels unlike the shut doors', float(diff.sum()), 0.0))
            continue
        inside = np.zeros_like(diff)
        for di, u0 in enumerate((-0.135, 0.295)):
            x0 = int(X + u0 * Lb) - 2
            inside[int(G - 0.285 * Lb) - 2:int(G - 0.05 * Lb) + 3, x0:x0 + int(0.075 * Lb) + 5] = True
        out.append((f'bus doors at {d}: pixels changed outside the doorways', float((diff & ~inside).sum()), 0.0))
    return out


def spring_problems(k=0.028):
    """a body that rides its springs the wrong way: springs() must dip the nose when the car brakes, squat when it
    pulls away, lean out of a turn, stay level at a steady speed and settle after a stop; k replaces its stiffness
    (a negative k is the self-test). Returns [(what, measure, limit)]."""
    L, v = 600.0, 500.0

    def brake(t):                                              # steady, then a stop over 0.5 s at t = 1
        return v * t if t < 1 else v + v * (t - 1) - v * (t - 1) ** 2 if t < 1.5 else v + v * 0.25

    def go(t):                                                 # standing, then pulling away at t = 1
        return 0.0 if t < 1 else 0.5 * 800 * (t - 1) ** 2

    out = []
    p = springs(1.3, brake, L, k=k)['pitch']
    out.append(('braking: the nose goes down (pitch must be > 0.01)', 0.0 if p > 0.01 else 1.0, 0.5))
    p = springs(1.3, go, L, k=k)['pitch']
    out.append(('pulling away: the tail squats (pitch must be < -0.01)', 0.0 if p < -0.01 else 1.0, 0.5))
    out.append(('steady speed: pitch', abs(springs(1.0, lambda t: v * t, L, k=k)['pitch']), 1e-6))
    ps = [springs(i / 30, brake, L, k=k)['pitch'] for i in range(0, 120)]
    peak = max(abs(q) for q in ps) or 1.0
    out.append(('one second after the stop: pitch as a part of the dip', abs(springs(2.5, brake, L, k=k)['pitch']) / peak, 0.1))
    out.append(('the most the pitch changes in one frame (radians)', max(abs(a_ - b_) for a_, b_ in zip(ps, ps[1:])), 0.015))
    lean = springs(1.5, lambda t: v * t, L, heading=lambda t: 0.8 * t, k=k)['lean']
    out.append(('a right turn: the body leans left, out of it (lean must be < -0.005)', 0.0 if lean < -0.005 else 1.0, 0.5))
    return out


def queue_problems(scene=True):
    """traffic that queues wrong: a test crossroads at a light morning's and a jammed evening's traffic, and (scene=
    True) the junction-above scene's own lanes at both ends of its dial, each watched for a minute (traffic_problems:
    no overlaps anywhere, no passing, no red light run, no stop inside the junction, a start that runs back along
    the queue, gaps kept). Returns [problem, ...]."""
    bad = []
    for rate in (0.2, 0.6):
        bad += [f'test crossroads at {rate}/s: {p}' for p in traffic_problems(_crossroads(rate), 0.0, 60.0, 0.1)]
    if scene:
        try:
            from . import scenes
            sc = scenes.load('junction-above')
        except Exception:                                       # noqa: BLE001 (no such scene in this copy)
            sc = None
        if sc is not None and hasattr(sc, 'lanes'):
            for level in (0, sc.LEVELS - 1):
                bad += [f'junction-above level {level}: {p}' for p in traffic_problems(sc.lanes(level), 0.0, 40.0, 0.1)]
    return bad


def check(verbose=True):
    """every check of this module, each with the self-test that proves it catches a broken vehicle: wheels on the
    ground, wheels that turn as far as they travel, one size in every view, doors on their hinges, springs the
    right way, traffic that queues at a light. Returns the findings (empty: all pass)."""
    from . import style
    import os
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    bad = []

    def judge(rows):
        return [f'{r[0]}: {r[1]:.4g} (limit {r[2]:.4g})' for r in rows if r[1] > r[2]]
    groups = [
        ('CONTACT', judge([(n, g, 0.5) for n, g in contact_problems()]),
         bool(judge([(n, g, 0.5) for n, g in contact_problems(lift=3.0)])), 'a vehicle drawn 3 px above its ground is no longer caught'),
        ('SKID', judge([(n, s_, 0.02) for n, s_ in skid_problems()]),
         all(judge([(n, s_, 0.02) for n, s_ in skid_problems(rk)]) for rk in (0.0, 2.0, -1.0)) and
         bool(judge([(n, s_, 0.02) for n, s_ in skid_problems(angle_step=lambda yaw, elev: (math.cos(yaw), 0.0))])),
         'wheels that skate (no roll), spin (twice the roll), turn backwards, or a car_angle step that forgets the camera\'s tilt, are no longer caught'),
        ('VIEWS', judge(view_problems()),
         bool(judge(view_problems(top_L=1.05))) and bool(judge(view_problems(top_kind='sedan'))) and bool(judge(view_problems(top_of=truck_top))) and
         {'car_angle', 'bus_angle', 'truck_angle'} <= {w for r in judge(view_problems(angle_L=1.04)) for w in ('car_angle', 'bus_angle', 'truck_angle') if w in r},
         'a view from above 5% too long, a sedan seen from above over a hatch, the truck\'s roof on the bus, or a car, bus or truck seen at an angle 4% too big, is no longer caught'),
        ('DOORS', judge(door_problems()), bool(judge(door_problems(swing=-1.0))), 'a door that swings into the body is no longer caught'),
        ('SPRINGS', judge(spring_problems()), bool(judge(spring_problems(k=-0.028))), 'springs that lift the nose on a stop are no longer caught'),
        ('QUEUE', queue_problems(),
         any('overlaps' in p for p in traffic_problems(_crossroads(0.45, ignore=1), 0.0, 30.0, 0.1)) and
         any('all at once' in p for p in traffic_problems([(_Platoon(ln), pl) for ln, pl in _crossroads(0.45)], 0.0, 30.0, 0.1)),
         'a road that drives through its reds (crashing in the junction), or a queue that moves off as one block, is no longer caught'),
    ]
    for name, found, caught, why in groups:
        if verbose:
            print(f'{name} CHECK: ' + ('pass' if not found else f'{len(found)} finding' + ('s' if len(found) > 1 else '')) +
                  ('; self-test: caught' if caught else '; SELF-TEST FAILED'))
            for f_ in found:
                print('   ' + f_)
        bad += [f'{name}: {f_}' for f_ in found]
        if not caught:
            bad.append(f'{name} self-test: {why}')
    return bad


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser(description='vehicles in the film\'s look')
    ap.add_argument('--sheet', help='write a contact sheet of every vehicle')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    ap.add_argument('--check', action='store_true', help='wheels on the ground and rolling, one size in every view, doors, springs, queues; each with its self-test')
    a = ap.parse_args()
    if not a.sheet and not a.check:
        ap.error('give --sheet PATH or --check')
    if a.sheet:
        print(sheet(a.sheet, a.brand))
    if a.check:
        bad = check()
        print(f'vehicles: {len(bad)} finding{"" if len(bad) == 1 else "s"} (6 checks, each with its self-test)')
        sys.exit(1 if bad else 0)
    sys.exit(0)
