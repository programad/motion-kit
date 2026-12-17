"""Stairwell: the stairs of a block of flats seen three-quarter from the hall below: a flight of eight steps up to a
landing, a balustrade on the open side and a rail on the wall, the mailboxes and a flat's door in the hall, the door
of the flat upstairs on the landing under a window.

The flight is drawn from figure.flight_steps and figure.rail_h in the figure rig's own camera (YAW, PITCH), so a
person on figure.flight lands on its treads: `on_stairs(dist, build, down=False, rail=None)` gives the point, height,
pose and camera for `figure.person(ctx, x, y, h, build, pose, **kw)` (dist along the flight as figure.flight counts
it: from about -2 treads in the hall, or on the landing going down, to N + 2 treads at the far end). With rail='R'
going up or 'L' going down the hand slides on the balustrade (front() draws it over the hand: call
figure.hand_over(ctx, rig, nm) after it); 'L' going up or 'R' going down, on the wall rail. The rails are drawn for
`rail_for=` (a build, default pop-sam): pass the climber's build to back() and front() so the hand meets its rail.
dial 0: moving day at eight in the morning, the stairwell empty, the timer light off, the door upstairs shut. Then
the light clicks on, the boxes arrive at the foot of the stairs one by one, the door upstairs opens, and the boxes go
up: dial 1, the evening, every box on the landing, the flat's lamp lit through its open door, dusk in the window.
Options: boxes=False, rail_for=build, light (0..1: the timer light, overriding the dial's).
Anchors: hall (feet: the foot of the stairs), mid (feet: on the fourth tread), landing (feet: on the landing, before
the door), door (the upstairs threshold), window (box), floor (the hall floor's line at the foot), person_h, stairs
(dict: origin, k, yaw, pitch, n, tread, rise, and the rails' lines across the flight).
The steps are a grown-up's (pop-sam's tread and rise). A child climbs them too: where its straight leg would fall short
of a step (the rise is two fifths of pop-leo's leg), on_stairs lowers its hip just enough, eased in and out over a
third of a tread, so its knees bend deeper and every toe stays on its tread; a grown-up's pose is left as it is. A
short-legged cartoon build ('cute': the rise is three fifths of its leg) cannot take them a step at a time: stand it
on hall, mid or landing, where any build stands on a tread.
stairs_report() checks every planted sole against its drawn tread and every hand against its rail, on the screen, the
child's too.
"""
import functools
import math
import cairo
from motionkit import core as C, look, amb, props, figure as F
from motionkit.scenes import tone, fit, landscape, glow

YAW, PITCH = -32.0, 18.0                                # the camera on the flight (degrees, the figure rig's own map)
N = 8                                                   # risers from the hall to the landing
REF = 'pop-sam'                                         # the steps are this build's: every grown-up build climbs them
WIDE = 3.6                                              # the flight's width (hu)
LAND = 5.0                                              # the landing's depth past its edge (hu)
DOOR_H, DOOR_W, DOOR_F = 6.4, 2.6, 2.7                  # the door upstairs: height, width, its middle from the end wall
STANDINS = {'hall': 'stand', 'mid': 'stand', 'landing': 'stand'}
SHEET = {'medium': {}}
_TH, _PH = math.radians(YAW), math.radians(PITCH)
_CT, _ST, _CP, _SP = math.cos(_TH), math.sin(_TH), math.cos(_PH), math.sin(_PH)


def _steps():
    """(steps, tread, rise) of the flight, as figure.flight_steps gives them for the reference build"""
    steps, (tread, rise) = F.flight_steps(F.STYLES[REF], N)
    return steps, tread, rise


class _P:
    """the world of the stairwell on the screen: (f along the flight, s across it toward the lens, h up) in head units"""

    def __init__(self, x0, y0, k):
        self.x0, self.y0, self.k = x0, y0, k

    def __call__(self, f, s, h=0.0):
        """a world point on the screen (the figure rig's map: yaw, then the camera pitched down)"""
        d = f * _ST + s * _CT
        return (self.x0 + (f * _CT - s * _ST) * self.k, self.y0 + (-h * _CP + d * _SP) * self.k)

    def vec(self, v):
        """a world direction on the screen, per head unit"""
        a, b = self(*v), self(0, 0, 0)
        return a[0] - b[0], a[1] - b[1]

    def poly(self, ctx, pts):
        """path: a polygon through world points"""
        C.poly(ctx, [self(*p) for p in pts])

    def plane(self, ctx, o, u, v):
        """a context whose (x, y) are (u, v) units on a plane through world point o: draw a flat thing on a wall"""
        ox, oy = self(*o)
        (ux, uy), (vx, vy) = self.vec(u), self.vec(v)
        ctx.save()
        ctx.transform(cairo.Matrix(ux, uy, vx, vy, ox, oy))
        return _Restore(ctx)


class _Restore:
    """restores the context when the block ends"""

    def __init__(self, ctx):
        self.ctx = ctx

    def __enter__(self):
        return self.ctx

    def __exit__(self, *a):
        self.ctx.restore()


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    steps, tread, rise = _steps()
    ph = H * (0.37 if land else 0.25)
    k = ph / F.height_of(REF)
    fe = (N - 1) * tread + LAND                           # the end wall
    sb = -WIDE / 2
    # the tops of the door and the window just under the top of the picture, the stairwell centred across it
    f0, f1, h0, h1 = _win(tread, rise, fe)
    tops = [(fe - DOOR_F + DOOR_W / 2, sb, N * rise + DOOR_H), (f1, sb, h1)]
    up = max(h * _CP - (f * _ST + s_ * _CT) * _SP for f, s_, h in tops)
    x0 = W * 0.5 - k * (2.0 if land else 4.6)
    y0 = H * (0.06 if land else 0.12) + k * up
    P = _P(x0, y0, k)
    lane_r = WIDE / 2 - 0.18                               # the balustrade's line
    lane_w = -WIDE / 2 + 0.2                               # the wall rail's line
    A = {'person_h': ph, 'floor': P(0, WIDE / 2, 0)[1]}
    A['hall'] = P(-2.4 * tread, 0.5, 0) if land else P(-1.1, 1.3, 0)
    A['mid'] = P(3.5 * tread, 0.5, 4 * rise)
    A['landing'] = P(fe - DOOR_F - 0.4, 0.6, N * rise)
    A['door'] = P(fe - DOOR_F, sb + 0.3, N * rise)
    pts = [P(f, sb, h) for f in (f0, f1) for h in (h0, h1)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    A['window'] = (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
    A['stairs'] = {'origin': (x0, y0), 'k': k, 'yaw': YAW, 'pitch': PITCH, 'n': N, 'tread': tread, 'rise': rise,
                   'rail': lane_r, 'wall_rail': lane_w}
    A['_'] = {'P': P, 'fe': fe, 'steps': steps, 'tread': tread, 'rise': rise}
    return A


def _win(tread, rise, fe):
    """the window's (f0, f1, h0, h1) on the back wall, over the top of the flight (taller in an upright picture)"""
    return 3.7, 6.5, N * rise + 2.7, N * rise + (6.2 if landscape() else 9.6)


def on_stairs(dist, build='pop-sam', down=False, rail=None, lane=0.5):
    """(x, y, h, pose, kw) for a person on the flight at dist (figure.flight's own count, going up or down):
    figure.person(ctx, x, y, h, build, pose, **kw) puts each planted foot on its tread. rail 'R' up or 'L' down holds
    the balustrade, 'L' up or 'R' down the wall rail (the scene's rails must be drawn rail_for=build); without one
    the person keeps to `lane` (hu across the flight, + toward the camera)"""
    A = layout()
    G = A['_']
    P, tread, rise = G['P'], G['tread'], G['rise']
    st = F.STYLES[build]
    pose = F.flight(st, dist, n=N, down=down, tread=tread, rise=rise, rail=rail)
    if REACH['fix'] and _short(build):                    # a child: the hip comes down where a leg cannot reach its step
        pose = _reach(build, pose, dist, down, rail)
    B = st['build']
    off = B['shW'] + .17 * (B['upper'] + B['fore'])        # how far from the rail the body walks (figure.flight)
    near = (rail == 'R') != down
    s = lane if rail not in ('R', 'L') else (A['stairs']['rail'] - off if near else A['stairs']['wall_rail'] + off)
    f = dist if not down else (N - 1) * tread - dist      # going down, the flight's own count runs the other way
    x, y = P(f, s, 0)
    lift = pose['_lift']
    y += lift * P.k * (1 - _CP)                           # person() lifts by '_lift' straight up; the camera is pitched
    h = A['person_h'] * F.height_of(build) / F.height_of(REF)
    return x, y, h, pose, {'yaw': YAW + (180.0 if down else 0.0), 'pitch': PITCH}


REACH = dict(fix=True, ease=0.3, grid=48)              # the self-test turns the fix off; ease: the dip's half-width (treads)


def _need(st, p):
    """how far (hu) the hip of flight pose p must come down for both legs to reach their feet (<= 0: they reach)"""
    B = st['build']
    leg = B['thigh'] + B['shin']
    L = leg * F.REACH_K                                   # how far the rig straightens a leg
    hip = -(B['ankle'] + leg) + p['drop']
    return max((ay - hip) - math.sqrt(L * L - af * af) if abs(af) < L else -1.0 for af, ay, _ in (p['footR'], p['footL']))


@functools.lru_cache(maxsize=32)
def _sink(build, down):
    """(d0, step, [hu]): how far a short leg's hip comes down along the flight, on a grid of 1/48 tread from 3 treads
    before it to N + 4 treads: each dip a leg asks for, eased in and out over REACH['ease'] treads (the body sinks
    into the long step and rises out of it, no jerk); all nought for a leg that always reaches"""
    st = F.STYLES[build]
    _, tread, rise = _steps()
    g = REACH['grid']
    h, d0, n = tread / g, -3 * tread, (N + 7) * g + 1
    need = [max(0.0, _need(st, F.flight(st, d0 + i * h, n=N, down=down, tread=tread, rise=rise))) for i in range(n)]
    w = max(1, int(round(REACH['ease'] * g)))
    ker = [math.cos(math.pi * j / w / 2) ** 2 for j in range(-w, w + 1)]
    return d0, h, tuple(max(need[i + j] * ker[j + w] for j in range(-w, w + 1) if 0 <= i + j < n) for i in range(n))


@functools.lru_cache(maxsize=64)
def _short(build):
    """True when a build's leg is too short for these steps somewhere on the flight, up or down (a child: a grown-up's
    rise is two fifths of its leg, so a straight leg cannot keep its toe on the step it pushes off or reach the one it
    steps down to); no grown-up build is"""
    st = F.STYLES[build]
    B = st['build']
    leg = B['thigh'] + B['shin']
    _, tread, rise = _steps()
    for down in (False, True):
        for i in range(12 * (N + 5) + 1):
            p = F.flight(st, (i / 12 - 2.5) * tread, n=N, down=down, tread=tread, rise=rise)
            hip = -(B['ankle'] + leg) + p['drop']
            if any(math.hypot(p['foot' + nm][0], p['foot' + nm][1] - hip) > leg for nm in 'RL'):
                return True
    return False


def _reach(build, p, dist, down=False, rail=None):
    """flight pose p at dist with the hip lowered as _sink() eases it (at least as far as the legs ask), so a short
    leg reaches its feet: no toe leaves its step early or lands late; a planted foot whose ankle would then fold past
    its limit rises further onto its toe, and a hand on a rail is put back on it"""
    st = F.STYLES[build]
    B = st['build']
    d0, h, env = _sink(build, down)
    u = (dist - d0) / h
    i = int(math.floor(u))
    if 1 <= i < len(env) - 2:                             # Catmull-Rom between the grid's points: smooth in dist
        a_, b_, c_, e_ = env[i - 1:i + 3]
        t = u - i
        sink = b_ + 0.5 * t * (c_ - a_ + t * (2 * a_ - 5 * b_ + 4 * c_ - e_ + t * (3 * (b_ - c_) + e_ - a_)))
    else:
        sink = 0.0
    sink = max(sink, _need(st, p), 0.0)
    if sink <= 0:
        return p
    q = dict(p, drop=p['drop'] + sink)
    leg = B['thigh'] + B['shin']
    hip = -(B['ankle'] + leg) + q['drop']
    fl, a = B['foot'] - B['heel'], B['ankle']
    top = F.LIMITS['ankle'][1] - 2
    for nm in 'RL':
        if p['_contact'][nm][0] != 'toe':
            continue
        af, ay, pitch = q['foot' + nm]
        th = math.radians(pitch)
        toe = (af + math.cos(th) * fl + math.sin(th) * a, ay - math.sin(th) * fl + math.cos(th) * a)
        for _ in range(4):                                # the heel rises about the toe until the ankle is inside its limit
            flex, knee = F.ik2((0.0, 0.0, hip), (af, 0, ay), B['thigh'], B['shin'], +1)
            over = pitch - (flex - knee) - top
            if over <= 0:
                break
            pitch -= over
            th = math.radians(pitch)
            af, ay = toe[0] - math.cos(th) * fl - math.sin(th) * a, toe[1] + math.sin(th) * fl - math.cos(th) * a
        q['foot' + nm] = (af, ay, pitch)
    if rail in ('R', 'L'):                                # the hand back on the rail, as figure.flight put it there
        q['arm' + rail] = dict(pron=0)
        F.arm_to(st, q, rail, p['_touch']['hand on the rail'][1], pole=(-.35, .45, 1.0))
    return q


def framings():
    """camera keys: wide (the stairwell), medium (the flight), close (halfway up), landing (the door upstairs)"""
    A = layout()
    ph = A['person_h']
    mx, my = A['mid']
    lx, ly = A['landing']
    land = landscape()
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.35 if land else 1.3, mx, my - ph * 0.45),
            'close': fit(2.1 if land else 1.9, mx, my - ph * 0.62),
            'landing': fit(1.9 if land else 1.7, (lx + A['door'][0]) / 2, ly - ph * 0.55)}


def _sky(d):
    """the hour in the window: (top, bottom, dusk) from the morning's pale sky to the evening's"""
    s = look.S()
    dusk = C.smooth(C.clamp((d - 0.55) / 0.45))
    top = C.mixc(C.mixc(tone('sky'), s.primary, 0.15), C.mixc(tone('night'), s.primary, 0.25), dusk)
    bot = C.mixc(C.mixc(tone('sky'), s.paper, 0.5), C.mixc(s.accent, s.soft, 0.35), dusk)
    return top, bot, dusk


def _lamp(d, o):
    """how lit the timer light is: off at eight, a stutter as it catches, then on"""
    if 'light' in o:
        return C.clamp(o['light'])
    u = (d - 0.1) / 0.05
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return (0.0, 0.8, 0.15, 0.65, 1.0, 0.45, 1.0)[min(6, int(u * 7))]


def _boxes(d):
    """the moving boxes: [(where, i, a)], where = 'foot' (box i stacked in the hall), 'top' (landing spot i) or 'in'
    (inside the flat, spot i); a = how present. They come in one by one, go up (the top of the pile first, onto the
    landing's bottom spots first) and in (the top of each pile first); the last two wait on the landing."""
    out = []
    for i in range(6):                                   # into the hall, the bottoms of the piles first
        a_in = C.clamp((d - (0.14 + 0.04 * i)) * 30)
        k = UP.index(i)
        a_up = C.clamp((d - (0.48 + 0.055 * k)) * 30)
        if a_in > 0 and a_up < 1:
            out.append(('foot', i, a_in * (1 - a_up)))
    for k in range(6):                                   # landing spot k gets the k-th box up
        a_up = C.clamp((d - (0.48 + 0.055 * k)) * 30)
        a_flat = C.clamp((d - (0.8 + 0.05 * INTO.index(k))) * 30) if k in INTO else 0.0
        if a_up > 0 and a_flat < 1:
            out.append(('top', k, a_up * (1 - a_flat)))
        if a_flat > 0:
            out.append(('in', INTO.index(k), a_flat))
    return out


FOOT = ((0.5, 2.05, 0, 1.5, 1.2, 1.05), (2.15, 2.0, 0, 1.3, 1.25, 1.2), (0.7, 2.15, 1.05, 1.25, 1.0, 0.95),
        (3.6, 2.1, 0, 1.4, 1.2, 0.9), (2.25, 2.05, 1.2, 1.1, 1.05, 0.8), (3.7, 2.15, 0.9, 1.15, 1.0, 0.75))
UP = (2, 4, 5, 0, 1, 3)                                  # the order the boxes go up: the top of each pile first
TOP = ((-1.55, -1.75, None), (-1.5, -0.5, None), (-1.45, 0.3, None), (-1.45, -1.72, 0), (-1.35, -0.45, 1), (-1.3, 0.35, 2))
INTO = (3, 4, 1, 5)                                       # the landing spots carried in, in order
IN = ((-1.6, -2.9, 0), (0.1, -3.3, 0), (-1.3, -2.8, 1.0), (0.3, -3.2, 1.1))


def _top_spot(k, G):
    """landing spot k: (f, s, h, df, ds, dh) of the box there, in the end wall's corner, three piles two high"""
    f, s, under = TOP[k]
    df, ds, dh = FOOT[UP[k]][3:]
    z = 0.0 if under is None else FOOT[UP[under]][5]
    return G['fe'] + f, s, N * G['rise'] + z, df, ds, dh


def _box(ctx, P, f, s, h, df, ds, dh, col, a=1.0, seed=0):
    """a cardboard box standing square to the flight: its top, the side toward the flight's foot and the side
    toward the camera, a strip of tape over the top and down the near side"""
    s_ = look.S()
    if a <= 0.004:
        return

    def draw():
        top = [(f, s, h + dh), (f + df, s, h + dh), (f + df, s + ds, h + dh), (f, s + ds, h + dh)]
        end = [(f, s, h), (f, s + ds, h), (f, s + ds, h + dh), (f, s, h + dh)]
        near = [(f, s + ds, h), (f + df, s + ds, h), (f + df, s + ds, h + dh), (f, s + ds, h + dh)]
        for pts, k in ((end, 0.2), (near, 0.06), (top, -0.12)):
            col_ = C.mixc(col, s_.ink, k) if k > 0 else C.mixc(col, s_.paper, -k)
            look.block(ctx, lambda pts=pts: P.poly(ctx, pts), col_, shadow=False)
        tape = C.alpha(C.mixc(col, s_.paper, 0.4), 0.9)
        w = 0.13
        ctx.new_path(); P.poly(ctx, [(f, s + ds / 2 - w, h + dh), (f + df, s + ds / 2 - w, h + dh), (f + df, s + ds / 2 + w, h + dh), (f, s + ds / 2 + w, h + dh)]); C.fill(ctx, tape)
        ctx.new_path(); P.poly(ctx, [(f, s + ds / 2 - w, h + dh), (f, s + ds / 2 + w, h + dh), (f, s + ds / 2 + w, h + dh * 0.75), (f, s + ds / 2 - w, h + dh * 0.75)]); C.fill(ctx, C.mixc(tape, s_.ink, 0.15))
        if seed % 2 == 0:                                  # a blank label on some
            ctx.new_path(); P.poly(ctx, [(f + df * 0.12, s + ds, h + dh * 0.55), (f + df * 0.42, s + ds, h + dh * 0.55), (f + df * 0.42, s + ds, h + dh * 0.3), (f + df * 0.12, s + ds, h + dh * 0.3)])
            C.fill(ctx, C.mixc(s_.paper, col, 0.1))
    C.group(ctx, draw, a)


def _box_col(i):
    """a moving box's cardboard, a little different each"""
    s = look.S()
    return C.mixc(C.mixc(tone('wood'), s.paper, 0.42 + 0.07 * (i % 3)), s.accent, 0.08 * (i % 2))


def back(ctx, t, dial=0.0, **o):
    """the walls, the hall floor, the steps and the landing, the wall rail, the doors, the window and the timer light,
    and the boxes that wait on the landing"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    P, fe, tread, rise = G['P'], G['fe'], G['tread'], G['rise']
    d = C.clamp(dial)
    sky_t, sky_b, dusk = _sky(d)
    lit = _lamp(d, o)
    hl = N * rise                                          # the landing's height
    sb, sn = -WIDE / 2, WIDE / 2
    paint = C.mixc(C.mixc(tone('wall'), s.paper, 0.25), s.soft, 0.12)
    dado = C.mixc(C.mixc(s.secondary, s.ink, 0.25), paint, 0.45)
    rail_c = C.mixc(dado, s.paper, 0.35)
    top_h = 40.0
    lwr = max(2.0, P.k * 0.07)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, paint)
        # the end wall, square to the landing (a shade darker: it turns from the light); the hall's own side wall
        # nearer the camera, its dado at the hall's height
        end = C.mixc(paint, s.ink, 0.06)
        ctx.new_path(); P.poly(ctx, [(fe, sb, -2), (fe, sb, top_h), (fe, 30, top_h), (fe, 30, -2)]); C.fill(ctx, end)
        ctx.new_path(); P.poly(ctx, [(fe, sb, hl), (fe, sb, hl + 3.2), (fe, sn, hl + 3.2), (fe, sn, hl)]); C.fill(ctx, C.mixc(dado, s.ink, 0.06))
        ctx.new_path(); P.poly(ctx, [(fe, sn, -2), (fe, sn, 3.2), (fe, 30, 3.2), (fe, 30, -2)]); C.fill(ctx, C.mixc(dado, s.ink, 0.06))
        C.line(ctx, [P(fe, sb, hl + 3.2), P(fe, sn, hl + 3.2)], C.mixc(rail_c, s.ink, 0.05), lwr)
        C.line(ctx, [P(fe, sn, 3.2), P(fe, 30, 3.2)], C.mixc(rail_c, s.ink, 0.05), lwr)
        # the back wall's lower half follows the stairs up: the dado and its rail
        lo = [(f, sb, _floor_h(G, f) + 3.2) for f in [C.mix(-30, fe, i / 120) for i in range(121)]]
        ctx.new_path(); P.poly(ctx, [(-30, sb, -2)] + lo + [(fe, sb, -2)]); C.fill(ctx, dado)
        C.line(ctx, [P(*p) for p in lo], rail_c, lwr)
        C.line(ctx, [P(fe, sb, -2), P(fe, sb, top_h)], C.alpha(s.ink, 0.1), max(1.5, P.k * 0.03))
        # the hall floor: square tiles in two tones, toward the camera
        fl = lambda: P.poly(ctx, [(-30, sb, 0), (fe, sb, 0), (fe, 30, 0), (-30, 30, 0)])
        ctx.new_path(); fl(); C.fill(ctx, C.mixc(tone('floor'), s.paper, 0.45))
        with C.clip(ctx, fl):
            tile = 1.25
            c2 = C.mixc(tone('floor'), s.paper, 0.2)
            for i in range(-26, 12):
                for j in range(0, 16):
                    if (i + j) % 2:
                        ctx.new_path(); P.poly(ctx, [(i * tile, sb + j * tile, 0), ((i + 1) * tile, sb + j * tile, 0), ((i + 1) * tile, sb + (j + 1) * tile, 0), (i * tile, sb + (j + 1) * tile, 0)])
                        C.fill(ctx, c2)
        # skirting along the back wall in the hall, and along the hall's side wall
        ctx.new_path(); P.poly(ctx, [(-30, sb, 0), (0, sb, 0), (0, sb, 0.35), (-30, sb, 0.35)]); C.fill(ctx, C.mixc(dado, s.ink, 0.22))
        ctx.new_path(); P.poly(ctx, [(fe, sn, 0), (fe, 30, 0), (fe, 30, 0.35), (fe, sn, 0.35)]); C.fill(ctx, C.mixc(dado, s.ink, 0.28))
    _hall_wall(ctx, A, P, s, t, d, lit, sky_t, sky_b)
    _side_wall(ctx, A, P, s, t, d)
    _window(ctx, A, P, s, t, d, sky_t, sky_b, dusk)
    _flight(ctx, A, P, s, t, d)
    props.plant(ctx, *P(fe - 0.9, sn + 1.3, 0), P.k * 3.6, 'leafy', t=t, seed=5, shadow=False)
    _wall_rail(ctx, A, P, s, o.get('rail_for', REF))
    _upstairs(ctx, A, P, s, t, d, dusk, o.get('boxes', True))
    if o.get('boxes', True):
        tops = [(k, a) for where, k, a in _boxes(d) if where == 'top']
        for k, a in sorted(tops, key=lambda b: (TOP[b[0]][2] is not None, -TOP[b[0]][1])):
            _box(ctx, P, *_top_spot(k, G), _box_col(UP[k]), a, UP[k])
    _light(ctx, A, P, s, t, d, lit, dusk)


def _floor_h(G, f):
    """the height of the floor line under f: the hall, the flight's nosing line eased onto the landing"""
    tread, rise = G['tread'], G['rise']
    if f <= 0:
        return 0.0
    if f >= (N - 1) * tread:
        return N * rise
    return C.clamp(f / ((N - 1) * tread)) * (N - 1) * rise + rise * 0.5 + rise * 0.5 * C.clamp(f / tread)


def _hall_wall(ctx, A, P, s, t, d, lit, sky_t, sky_b):
    """the hall's wall: the way out to the street (a glazed door with the day in it), a plant, a flat's door with its
    mat, the mailboxes, the timer switch with its orange dot"""
    sb = -WIDE / 2
    with P.plane(ctx, (-11.0, sb, 0), (1, 0, 0), (0, 0, -1)):             # the street door: glass in a frame
        w, h = 3.0, DOOR_H + 1.6
        look.block(ctx, lambda: ctx.rectangle(-w / 2 - 0.3, -h - 0.3, w + 0.6, h + 0.3), C.mixc(s.paper, s.muted, 0.2), shadow=False)
        C.rect(ctx, -w / 2, -h, w, h, C.mixc(s.primary, s.ink, 0.35))
        for x, y, ww, hh in ((-w / 2 + 0.25, -h + 0.25, w - 0.5, 1.2), (-w / 2 + 0.25, -h + 1.75, w - 0.5, h - 2.9)):
            with C.clip(ctx, lambda x=x, y=y, ww=ww, hh=hh: ctx.rectangle(x, y, ww, hh)):
                ctx.set_source(C.lgrad(0, y, 0, y + hh, [(0, sky_t), (1, sky_b)])); ctx.paint()
                C.rect(ctx, x - 1, y + hh * 0.72, ww + 2, hh, C.mixc(sky_b, s.ink, 0.3))       # the street outside
                ctx.new_path(); C.poly(ctx, [(x + ww * 0.1, y), (x + ww * 0.45, y), (x + ww * 0.05, y + hh), (x - ww * 0.3, y + hh)])
                C.fill(ctx, C.alpha(s.paper, 0.25))                                            # the glass shines
        C.rect(ctx, w / 2 - 0.55, -h * 0.47, 0.18, 1.2, tone('metal'), 0.08)
    props.plant(ctx, *P(-8.3, sb + 0.8, 0), P.k * 2.7, 'snake', t=t, seed=3, shadow=False)
    with P.plane(ctx, (-6.2, sb, 0), (1, 0, 0), (0, 0, -1)):
        props.door(ctx, 0, 0, DOOR_H, 0.0, col=C.mixc(s.primary, s.ink, 0.25), frame='paper', shadow=False)
        C.rect(ctx, -0.5, -DOOR_H * 0.85, 1.0, 0.4, C.mixc(tone('metal'), s.paper, 0.3), 0.08)          # a blank number plate
    ctx.new_path(); P.poly(ctx, [(-7.3, sb + 0.15, 0), (-5.1, sb + 0.15, 0), (-5.1, sb + 1.35, 0), (-7.3, sb + 1.35, 0)])
    C.fill(ctx, C.mixc(s.accent, s.ink, 0.35))
    # the mailboxes: two rows of three, a slot and a little lock each, post sticking out of some in the morning
    metal = C.mixc(tone('metal'), s.paper, 0.15)
    with P.plane(ctx, (-3.6, sb, 4.9), (1, 0, 0), (0, 0, -1)):
        look.block(ctx, lambda: C.rrect(ctx, -0.1, -0.1, 2.9, 1.7, 0.1), C.mixc(metal, s.ink, 0.25), shadow=False)
        for r in range(2):
            for c in range(3):
                x, y = 0.02 + c * 0.92, 0.02 + r * 0.78
                C.rect(ctx, x, y, 0.86, 0.72, metal, 0.05)
                C.rect(ctx, x + 0.15, y + 0.14, 0.56, 0.08, C.mixc(s.ink, metal, 0.3), 0.03)
                C.circle(ctx, x + 0.72, y + 0.52, 0.05, C.mixc(s.ink, metal, 0.4))
                if (r * 3 + c) % 4 == 1 and d < 0.7:
                    C.rect(ctx, x + 0.2, y + 0.04, 0.4, 0.14, s.paper, 0.02)
    # the timer switch by the foot of the stairs, its dot glowing to be found in the dark
    with P.plane(ctx, (-0.15, sb, 3.6), (1, 0, 0), (0, 0, -1)):
        C.rect(ctx, -0.2, -0.28, 0.4, 0.56, C.mixc(s.paper, s.muted, 0.15), 0.06)
        C.circle(ctx, 0, 0, 0.13, C.mixc(s.paper, s.muted, 0.35))
        C.circle(ctx, 0, 0, 0.055, C.mixc(tone('alarm'), s.accent, 0.5) if lit < 0.5 else C.mixc(s.accent, s.paper, 0.4))


def _side_wall(ctx, A, P, s, t, d):
    """the hall's side wall beside the stairs: a radiator, a board of pinned notes over it, a tall plant"""
    G = A['_']
    fe = G['fe']
    sn = WIDE / 2
    with P.plane(ctx, (fe, sn + 2.6, 0), (0, 1, 0), (0, 0, -1)):
        look.block(ctx, lambda: C.rrect(ctx, 0, -2.6, 3.6, 2.0, 0.12), C.mixc(s.paper, s.muted, 0.12), shadow=False)
        for i in range(10):
            C.rect(ctx, 0.2 + i * 0.34, -2.45, 0.07, 1.7, C.alpha(s.ink, 0.1))
        C.rect(ctx, 0.1, -0.62, 0.25, 0.62, tone('metal'))                     # its pipe into the floor
        look.block(ctx, lambda: C.rrect(ctx, 0.2, -6.4, 3.2, 2.2, 0.08), C.mixc(tone('wood'), s.paper, 0.15), shadow=False)
        C.rect(ctx, 0.35, -6.25, 2.9, 1.9, C.mixc(tone('wood'), s.paper, 0.4), 0.04)
        for i, (x, y, w, h, c) in enumerate(((0.55, -6.05, 0.8, 1.0, s.paper), (1.5, -6.1, 0.9, 0.6, C.mixc(s.paper, s.accent, 0.35)),
                                             (1.55, -5.35, 0.7, 0.8, s.paper), (2.4, -6.0, 0.7, 1.2, C.mixc(s.paper, s.secondary, 0.3)))):
            with C.at(ctx, x + w / 2, y, rot=0.04 * math.sin(i * 2.1 + 0.3)):
                C.rect(ctx, -w / 2, 0, w, h, c, 0.02)
                for q in range(3):
                    C.rect(ctx, -w * 0.35, h * (0.25 + 0.2 * q), w * 0.7, 0.05, C.alpha(s.ink, 0.15))
                C.circle(ctx, 0, 0.09, 0.07, (s.primary, s.alarm if hasattr(s, 'alarm') else s.accent, s.secondary, s.accent)[i % 4])


def _window(ctx, A, P, s, t, d, sky_t, sky_b, dusk):
    """the landing's window on the back wall: the sky of the hour, roofs that light up, clouds, a sill with a plant"""
    G = A['_']
    sb = -WIDE / 2
    f0, f1, h0, h1 = _win(G['tread'], G['rise'], G['fe'])
    w, h = f1 - f0, h1 - h0
    frame = C.mixc(s.paper, s.muted, 0.12)
    with P.plane(ctx, (f0, sb, h1), (1, 0, 0), (0, 0, -1)):
        look.block(ctx, lambda: C.rrect(ctx, -0.22, -0.22, w + 0.44, h + 0.44, 0.06), frame, shadow=False)
        glass = lambda: ctx.rectangle(0, 0, w, h)
        with C.clip(ctx, glass):
            ctx.set_source(C.lgrad(0, 0, 0, h, [(0, sky_t), (1, sky_b)])); ctx.paint()
            sun = C.mixc(s.paper, s.accent, 0.3 + 0.6 * dusk)
            C.circle(ctx, w * (0.2 + 0.55 * d), h * (0.22 + 0.5 * dusk), 0.42, sun)
            for i in range(3):                              # clouds drifting past
                cx = ((t * 0.05 + i * 0.41) % 1.3 - 0.15) * w
                cy = h * (0.16 + 0.13 * i)
                col = C.alpha(C.mixc(s.paper, sky_t, 0.15 + 0.45 * dusk), 0.92)
                for dx, dy, r in ((-0.34, 0.05, 0.2), (0, -0.04, 0.3), (0.32, 0.06, 0.19)):
                    C.circle(ctx, cx + dx, cy + dy, r, col)
            roofs = C.mixc(sky_b, C.mixc(s.primary, s.ink, 0.5), 0.45)
            ctx.new_path(); ctx.move_to(-0.1, h + 0.1)
            for x, y in ((0.0, 0.7), (0.17, 0.7), (0.17, 0.58), (0.33, 0.58), (0.33, 0.75), (0.54, 0.75), (0.54, 0.55), (0.61, 0.49), (0.69, 0.55), (0.69, 0.68), (1.0, 0.68)):
                ctx.line_to(w * x, h * y)
            ctx.line_to(w + 0.1, h + 0.1); ctx.close_path(); C.fill(ctx, roofs)
            for i in range(6):                              # windows across the street light up as the evening comes
                if dusk > 0.15 + 0.12 * i:
                    C.rect(ctx, w * (0.05 + 0.155 * i), h * (0.8 + 0.06 * (i % 2)), 0.16, 0.2, C.mixc(s.accent, s.paper, 0.4))
        C.rect(ctx, w * 0.5 - 0.06, 0, 0.12, h, frame)
        C.rect(ctx, 0, h * 0.4, w, 0.12, frame)
        look.block(ctx, lambda: C.rrect(ctx, -0.4, h + 0.1, w + 0.8, 0.3, 0.05), C.mixc(s.paper, s.muted, 0.22), shadow=False)
        props.plant(ctx, w * 0.82, h + 0.1, 1.6, 'succulent', t=t, shadow=False)


def _flight(ctx, A, P, s, t, d):
    """the side of the stairs (its sawtooth edge, the panel under it with a cupboard door), then each step from the
    top down: the tread with its nosing, the riser, and the runner up the middle"""
    G = A['_']
    tread, rise, fe = G['tread'], G['rise'], G['fe']
    sb, sn = -WIDE / 2, WIDE / 2
    wood = C.mixc(tone('wood'), s.paper, 0.18)
    riser = C.mixc(s.paper, tone('wall'), 0.3)
    side = C.mixc(C.mixc(tone('wall'), s.paper, 0.15), s.ink, 0.1)
    runner = C.mixc(s.primary, s.ink, 0.15)
    rw = 1.15                                              # half the runner's width
    prof = [(0, sn, 0)]
    for j in range(N):
        prof += [(j * tread, sn, (j + 1) * rise), ((j + 1) * tread if j < N - 1 else fe, sn, (j + 1) * rise)]
    prof += [(fe, sn, 0)]
    look.block(ctx, lambda: P.poly(ctx, prof), side, shadow=False)
    C.line(ctx, [P(*p) for p in prof[1:-1]], C.mixc(wood, s.ink, 0.25), max(2.0, P.k * 0.09))
    with P.plane(ctx, ((N - 1) * tread + 1.2, sn, 0), (1, 0, 0), (0, 0, -1)):        # the cupboard under the landing
        look.block(ctx, lambda: C.rrect(ctx, 0, -3.3, 1.9, 3.3, 0.05), C.mixc(side, s.ink, 0.07), shadow=False)
        C.rect(ctx, 0.2, -3.1, 1.5, 1.35, C.alpha(s.ink, 0.06), 0.04)
        C.rect(ctx, 0.2, -1.6, 1.5, 1.35, C.alpha(s.ink, 0.06), 0.04)
        C.circle(ctx, 1.65, -1.7, 0.09, tone('metal'))
    for j in range(N - 1, -1, -1):                         # the steps, far to near
        f0 = j * tread
        f1 = (j + 1) * tread if j < N - 1 else fe
        h = (j + 1) * rise
        ctx.new_path(); P.poly(ctx, [(f0, sb, h), (f1, sb, h), (f1, sn, h), (f0, sn, h)]); C.fill(ctx, wood)
        if j < N - 1:
            ctx.new_path(); P.poly(ctx, [(f0, -rw, h), (f1, -rw, h), (f1, rw, h), (f0, rw, h)]); C.fill(ctx, runner)
        ctx.new_path(); P.poly(ctx, [(f0, sb, h - rise), (f0, sb, h), (f0, sn, h), (f0, sn, h - rise)]); C.fill(ctx, riser)
        ctx.new_path(); P.poly(ctx, [(f0, -rw, h - rise), (f0, -rw, h), (f0, rw, h), (f0, rw, h - rise)]); C.fill(ctx, C.mixc(runner, s.ink, 0.14))
        C.line(ctx, [P(f0, sb, h), P(f0, sn, h)], C.mixc(wood, s.ink, 0.3), max(1.5, P.k * 0.05))      # the nosing
        C.line(ctx, [P(f0, -rw - 0.05, h - rise + 0.05), P(f0, rw + 0.05, h - rise + 0.05)], tone('metal'), max(1.5, P.k * 0.05))   # a stair rod
    for i in range(1, 6):                                  # the landing's floorboards
        sx = sb + WIDE * i / 6
        C.line(ctx, [P((N - 1) * tread, sx, N * rise), P(fe, sx, N * rise)], C.alpha(s.ink, 0.07), max(1.0, P.k * 0.025))


def _wall_rail(ctx, A, P, s, build):
    """the rail on the wall side: a round bar on brackets, at the height figure.rail_h gives the build's hand"""
    G = A['_']
    tread, rise = G['tread'], G['rise']
    st = F.STYLES[build]
    sw = A['stairs']['wall_rail']
    pts = [(f, sw, F.rail_h(st, f, N, tread=tread, rise=rise)) for f in [tread * (i / 6 - 0.6) for i in range(6 * N + 2)]]
    col = C.mixc(tone('wood'), s.ink, 0.15)
    lw = max(3.0, P.k * 0.16)
    for q in range(2, len(pts), 12):                       # brackets to the wall
        f, s_, h = pts[q]
        C.line(ctx, [P(f, s_, h - 0.05), P(f, s_ - 0.1, h - 0.3), P(f, -WIDE / 2, h - 0.3)], tone('metal'), lw * 0.4)
    for a, b in ((pts[0], (pts[0][0], -WIDE / 2, pts[0][2])), (pts[-1], (pts[-1][0], -WIDE / 2, pts[-1][2]))):
        C.line(ctx, [P(*a), P(*b)], col, lw)               # the ends turn into the wall
    C.line(ctx, [P(*p) for p in pts], col, lw)
    C.line(ctx, [P(f, s_, h + 0.05) for f, s_, h in pts], C.alpha(s.paper, 0.25), lw * 0.3)


def _upstairs(ctx, A, P, s, t, d, dusk, boxes):
    """the door of the flat upstairs in the back wall: it opens inward for the move onto the flat's own hall (its lamp
    lit in the evening, the boxes as they go in), a mat in front of it"""
    G = A['_']
    fe, rise = G['fe'], G['rise']
    hl = N * rise
    sb = -WIDE / 2
    fc = fe - DOOR_F
    f0, f1 = fc - DOOR_W / 2, fc + DOOR_W / 2              # the opening; the hinge on its right
    a = math.radians(80) * C.smooth(C.clamp((d - 0.38) / 0.08))
    warm = C.mixc(s.accent, s.paper, 0.35)
    col = C.mixc(s.secondary, s.ink, 0.2)
    opening = lambda: P.poly(ctx, [(f0, sb, hl), (f1, sb, hl), (f1, sb, hl + DOOR_H), (f0, sb, hl + DOOR_H)])
    if a > 0.01:
        with C.clip(ctx, opening):                         # the flat's hall, seen through the doorway
            inner = C.mixc(C.mixc(tone('wall'), s.accent, 0.25), s.ink, 0.42 - 0.3 * dusk)
            ctx.new_path(); P.poly(ctx, [(f0 - 6, sb - 4.5, hl - 1), (f1 + 6, sb - 4.5, hl - 1), (f1 + 6, sb - 4.5, hl + 12), (f0 - 6, sb - 4.5, hl + 12)]); C.fill(ctx, inner)
            ctx.new_path(); P.poly(ctx, [(f1 + 0.8, sb - 4.5, hl - 1), (f1 + 0.8, sb, hl - 1), (f1 + 0.8, sb, hl + 12), (f1 + 0.8, sb - 4.5, hl + 12)]); C.fill(ctx, C.mixc(inner, s.ink, 0.1))
            ctx.new_path(); P.poly(ctx, [(f0 - 6, sb - 4.5, hl), (f1 + 6, sb - 4.5, hl), (f1 + 6, sb, hl), (f0 - 6, sb, hl)]); C.fill(ctx, C.mixc(tone('wood'), s.ink, 0.3 - 0.15 * dusk))
            gx, gy = P(fc - 0.4, sb - 4.4, hl + 5.0)
            glow(ctx, gx, gy, P.k * 4.0, warm, 0.15 + 0.5 * dusk)
            if boxes:
                for where, j, a_ in _boxes(d):
                    if where == 'in':
                        f, s_, z = IN[j]
                        _box(ctx, P, fc + f, sb + s_, hl + z, 1.2, 1.1, 1.0, C.mixc(_box_col(j), s.ink, 0.25), a_, 1)
            # the leaf, turned into the flat on its hinge
            with P.plane(ctx, (f1 - DOOR_W * math.cos(a), sb - DOOR_W * math.sin(a), hl + DOOR_H), (math.cos(a), math.sin(a), 0), (0, 0, -1)):
                _leaf(ctx, s, col, math.sin(a))
    else:
        with P.plane(ctx, (f0, sb, hl + DOOR_H), (1, 0, 0), (0, 0, -1)):
            _leaf(ctx, s, col, 0.0)
    with P.plane(ctx, (f0, sb, hl + DOOR_H), (1, 0, 0), (0, 0, -1)):    # the casing and the threshold
        fw, fc_ = 0.3, C.mixc(s.paper, s.muted, 0.2)
        C.rect(ctx, -fw, -fw, fw, DOOR_H + fw, fc_)
        C.rect(ctx, DOOR_W, -fw, fw, DOOR_H + fw, fc_)
        C.rect(ctx, -fw, -fw, DOOR_W + 2 * fw, fw, fc_)
    ctx.new_path(); P.poly(ctx, [(f0 + 0.2, sb + 0.1, hl), (f1 - 0.2, sb + 0.1, hl), (f1 - 0.2, sb + 1.3, hl), (f0 + 0.2, sb + 1.3, hl)])
    C.fill(ctx, C.mixc(s.accent, s.ink, 0.3))
    if a > 0.01 and dusk > 0:                              # the flat's light out on the landing
        k = math.sin(a) * dusk
        ctx.new_path(); P.poly(ctx, [(f0, sb, hl), (f1, sb, hl), (f1 + 1.2, sb + 3.2, hl), (f0 - 0.6, sb + 3.2, hl)])
        C.fill(ctx, C.alpha(warm, 0.22 * k))


def _leaf(ctx, s, col, turn):
    """the door's leaf in its own plane (0, 0, DOOR_W, DOOR_H): two panels, a knob, a little darker as it turns"""
    look.block(ctx, lambda: ctx.rectangle(0, 0, DOOR_W, DOOR_H - 0.05), C.mixc(col, s.ink, 0.15 * turn), shadow=False)
    for py, ph_ in ((0.08, 0.36), (0.52, 0.38)):
        C.rect(ctx, DOOR_W * 0.14, DOOR_H * py, DOOR_W * 0.72, DOOR_H * ph_, C.alpha(s.ink, 0.1), 0.08)
        C.rect(ctx, DOOR_W * 0.14 + 0.06, DOOR_H * py + 0.06, DOOR_W * 0.72 - 0.12, DOOR_H * ph_ - 0.12, C.mixc(col, s.paper, 0.06), 0.06)
    C.circle(ctx, DOOR_W * 0.12, DOOR_H * 0.5, 0.13, tone('metal'))
    C.rect(ctx, DOOR_W * 0.5 - 0.4, DOOR_H * 0.03, 0.8, 0.34, C.mixc(tone('metal'), s.paper, 0.3), 0.06)     # a blank number


def _light(ctx, A, P, s, t, d, lit, dusk):
    """the timer light on the wall over the flight (a round bulkhead with a grille), its glow; the evening's dimness;
    the window's light falling on the landing and the top steps, motes turning in it"""
    W, H = C.W, C.H
    G = A['_']
    tread, rise = G['tread'], G['rise']
    sb = -WIDE / 2
    f = 1.2
    hh = _floor_h(G, f) + 8.4
    hum = 1.0 - 0.05 * (0.5 + 0.5 * math.sin(t * 31.0)) * (0.5 + 0.5 * math.sin(t * 1.9))
    with C.bleed():                                        # the evening comes in; the lamp holds it back
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(s.primary, s.ink, 0.55), 0.16 * dusk * (1 - 0.45 * lit)))
    lx, ly = P(f, sb, hh)
    glow(ctx, lx, ly, P.k * 3.6, C.mixc(s.accent, s.paper, 0.55), (0.2 + 0.15 * dusk) * lit * hum)
    with P.plane(ctx, (f, sb, hh), (1, 0, 0), (0, 0, -1)):
        look.block(ctx, lambda: C.oval(ctx, 0, 0, 0.62, 0.62), C.mixc(s.paper, s.muted, 0.3), shadow=False)
        C.oval(ctx, 0, 0, 0.48, 0.48); C.fill(ctx, C.mixc(C.mixc(s.paper, s.muted, 0.15), C.mixc(s.paper, s.accent, 0.25), lit))
        for y in (-0.2, 0.0, 0.2):
            C.rect(ctx, -0.46, y - 0.025, 0.92, 0.05, C.mixc(s.paper, s.muted, 0.4))
    a = (0.07 + 0.04 * math.sin(t * 0.7) * math.sin(t * 0.23 + 1)) * (1 - dusk)
    if a > 0.004:
        fe = G['fe']
        hl = N * rise
        f0, f1, h0, h1 = _win(tread, rise, fe)
        poly = [(f1, sb, h1), (f0, sb, h1), (f0 + 0.6, 1.8, h0 - 4.6), (f1 + 1.2, 1.8, h0 - 4.4)]
        ctx.new_path(); P.poly(ctx, poly)
        x0, y0 = P((f0 + f1) / 2, sb, h1)
        x1, y1 = P(f0 + 1.0, 1.0, h0 - 4.5)
        ctx.set_source(C.lgrad(x0, y0, x1, y1, [(0, C.alpha(s.paper, a)), (1, C.alpha(s.paper, 0.0))]))
        with C.bleed():
            ctx.fill()
        amb.specks(ctx, t, n=12, seed=9, col=C.mixc(s.paper, s.accent, 0.2), box=(x1, y0, x0 - x1 + P.k, y1 - y0),
                   size=(1.2, 3.2), speed=(3, 9), alpha=(0.2, 0.5))


def front(ctx, t, dial=0.0, **o):
    """the balustrade on the open side of the flight and the landing (in front of anyone on the stairs), and the boxes
    stacked in the hall beside the stairs"""
    s = look.S()
    A = layout()
    G = A['_']
    P, fe, tread, rise = G['P'], G['fe'], G['tread'], G['rise']
    d = C.clamp(dial)
    st = F.STYLES[o.get('rail_for', REF)]
    sr = A['stairs']['rail']
    wood = C.mixc(tone('wood'), s.ink, 0.08)
    post = C.mixc(s.paper, tone('wall'), 0.2)
    rh = lambda f: F.rail_h(st, f, N, tread=tread, rise=rise)
    lw = max(2.0, P.k * 0.1)
    fs = []                                                # balusters: two on every tread, then along the landing
    for j in range(N - 1):
        fs += [(j * tread + tread * 0.3, (j + 1) * rise), (j * tread + tread * 0.75, (j + 1) * rise)]
    f = (N - 1) * tread + 0.45
    while f < fe - 0.2:
        fs.append((f, N * rise))
        f += 0.5
    for f, h in fs:
        C.line(ctx, [P(f, sr, h), P(f, sr, rh(f) - 0.1)], post, lw)
    f_end = fe - 0.15
    pts = [(f, sr, rh(f)) for f in [-0.25 + (f_end + 0.25) * i / 100 for i in range(101)]]
    C.line(ctx, [P(*p) for p in pts], wood, max(4.0, P.k * 0.22))
    C.line(ctx, [P(f, s_, h + 0.07) for f, s_, h in pts], C.alpha(s.paper, 0.25), max(1.5, P.k * 0.06))
    C.line(ctx, [P(f_end, sr, rh(f_end)), P(fe, sr, rh(f_end))], wood, max(4.0, P.k * 0.22))       # into the end wall
    for f, h in ((-0.25, 0.0), ((N - 1) * tread + 0.05, N * rise)):     # the newel posts at the foot and the landing
        top = rh(f) + 0.5
        w = 0.3
        look.block(ctx, lambda f=f, h=h, top=top: P.poly(ctx, [(f - w, sr - w, h), (f - w, sr + w, h), (f - w, sr + w, top), (f - w, sr - w, top)]), C.mixc(wood, s.ink, 0.14), shadow=False)
        look.block(ctx, lambda f=f, h=h, top=top: P.poly(ctx, [(f - w, sr + w, h), (f + w, sr + w, h), (f + w, sr + w, top), (f - w, sr + w, top)]), C.mixc(wood, s.paper, 0.06), shadow=False)
        ctx.new_path(); P.poly(ctx, [(f - w, sr - w, top), (f + w, sr - w, top), (f + w, sr + w, top), (f - w, sr + w, top)]); C.fill(ctx, C.mixc(wood, s.paper, 0.22))
        cx, cy = P(f, sr, top + 0.2)
        C.circle(ctx, cx, cy, P.k * 0.25, C.mixc(wood, s.paper, 0.1))
        C.circle(ctx, cx - P.k * 0.07, cy - P.k * 0.08, P.k * 0.07, C.alpha(s.paper, 0.35))
    if o.get('boxes', True):
        for where, i, a in sorted(_boxes(d), key=lambda b: (-FOOT[b[1]][0], FOOT[b[1]][2])):
            if where == 'foot':
                f, s_, h, df, ds, dh = FOOT[i]
                _box(ctx, P, f, s_, h, df, ds, dh, _box_col(i), a, i)


def stairs_report(builds=('pop-sam', 'pop-iris', 'pop-bruno', 'pop', 'pop-leo'), steps=90, tol=1.0, _lift_fix=True):
    """problems (strings, empty when sound) of a person on the flight, on the screen: every planted heel and toe of
    figure.flight drawn by on_stairs() must sit on its drawn tread within tol px, and a hand on a rail on the rail
    drawn for its build, going up and down with no rail, the balustrade or the wall rail; the child (pop-leo) too"""
    bad = []
    A = layout()
    G = A['_']
    P, tr, ri = G['P'], G['tread'], G['rise']
    for b in builds:
        st = F.STYLES[b]
        Bd = st['build']
        off = Bd['shW'] + .17 * (Bd['upper'] + Bd['fore'])
        for down in (False, True):
            for rail in (None, 'R', 'L'):
                near = (rail == 'R') != down
                s_r = A['stairs']['rail'] if near else A['stairs']['wall_rail']
                s_p = 0.5 if rail is None else (s_r - off if near else s_r + off)
                sg = -1 if down else 1
                for i in range(steps + 1):
                    d = -2.5 * tr + (N + 4.5) * tr * i / steps
                    x, y, h, p, kw = on_stairs(d, b, down=down, rail=rail)
                    k = h / F.stature(st)
                    if not _lift_fix:                     # the broken copy the self-test must catch
                        y -= p['_lift'] * k * (1 - _CP)
                    q = dict(p, yaw=kw['yaw'], pitch=kw['pitch'], x=x, y=y - p['_lift'] * k)
                    r = F.Rig(st, q, k)
                    f_p = d if not down else (N - 1) * tr - d
                    pts = [(j, hh, s_p) for _, j, hh in p['_planted']]
                    if rail:
                        pts += [(j, None, s_r) for j, _ in p['_touch'].values()]
                    for j, hh, s_ in pts:
                        v = r.J[j]
                        fw = f_p + sg * v[0]
                        hh = F.rail_h(st, fw, N, tread=tr, rise=ri) if hh is None else hh
                        sx, sy = r.proj(v)[:2]
                        ex, ey = P(fw, s_ if hh is not None and j.startswith('hand') else s_p + sg * v[1], hh)
                        e = math.hypot(sx - ex, sy - ey)
                        if e > tol * (8 if j.startswith('hand') else 1):
                            bad.append(f'{b} {"down" if down else "up"} rail={rail} at {d / tr:+.2f} treads: {j} is {e:.1f} px off')
                            break
    return bad


def stairs_selftest():
    """True when stairs_report passes the scene and catches two broken copies: a person lifted without the pitch's
    fix, and a child whose hip is not lowered where its leg falls short of the step"""
    if stairs_report(('pop-sam', 'pop-leo'), steps=30) or not stairs_report(('pop-sam',), steps=30, _lift_fix=False):
        return False
    REACH['fix'] = False
    try:
        return bool(stairs_report(('pop-leo',), steps=30))
    finally:
        REACH['fix'] = True
