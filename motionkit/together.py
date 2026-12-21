"""Together: two people of the figure rig who touch each other. A handshake, a high five, a fist bump, a hug, a
thing handed over, a hand on a shoulder, a talk and a walk side by side, each a function of time with real phases
(reach, anticipation, contact, hold, release, settle), for any two builds of the cast and any view.

    from motionkit import together as TG
    r = TG.handshake(ctx, x, floor_y, height, t, t0, a='pop-sam', b='pop-nana', view=0)
    r['contact']   # where the hands meet on the screen: put the spark and the sound there, at r['hits'][0][0]
    r['boxes']     # the box of each person (x0, y0, x1, y1), r['a'] and r['b'] their solved rigs

    python -m motionkit.together out/together/together.png     # the review sheets and every check

How it works. Both people stand in ONE world (X across, Z toward the lens, y down, in head units) and are seen by
one camera turned by `view` degrees about the vertical: view 0 is side-on (a on the left facing right, b facing
left), 35 a three-quarter view with b nearer, -35 with a nearer. One scale for both (`height` is a's height in px),
so a tall and a short person compare truly.

* A contact is planned in the world first (where the two palms meet, where the hand lies on the back), then each arm
  is solved to it: the wrist's place gives the elbow's bend, the elbow swivels about the shoulder-wrist line to the
  nearest place inside the rig's own joint limits, and the result is the rig's own angles (`figure.Rig` draws it).
  Away from the contact an arm moves between poses in joint angles, so a hand travels on arcs.
* A hand that touches is one 3D hand (`motionkit.hands`): palm against palm, each finger closed joint by joint
  round the other hand or the thing, traced with what it touches so each covers the other only where it is nearer.
* Which arm is in front of which body comes from depth, never from a fixed order: every part of both people (legs,
  torso, head, each upper arm, forearm and hand) is a volume, a ray from each part toward the lens says what hides
  it (`motionkit.occlude`), and the parts are painted in that order. A forearm lying on the other person casts the
  same soft contact shadow the figure casts on its own body.
* Feet are planted: a standing foot is a fixed point of the world, a step lifts one foot at a time.

`checks()` measures every move at 30 fps (see TOL), and `selftest()` proves each check catches a broken pair.
"""
import copy
import math
import os
import sys
import cairo
import numpy as np
from . import core as C
from . import look
from . import style
from . import figure as F
from . import occlude as O
from . import hands as HD
from . import workdesk as WD

FPS = 30.0
REF_K = 100.0             # the checks' scale: px per head unit (a cast member about 550 px tall)
UP = np.array((0.0, 0.0, -1.0))
DOWN = np.array((0.0, 0.0, 1.0))
REST_ARM = dict(flex=4.0, abd=6.0, elbow=12.0, twist=0.0)
PALM_N = HD.PALM_BOX['half_n']          # half the palm's thickness, in hand lengths
PALM_AT = 0.27                          # the middle of the palm, along the hand from the wrist (hand lengths)
STAND_DROP = .0075                      # a standing hip sits this share of the leg below a straight leg (soft knees)
STAND_F = .02                           # a standing foot's ankle, this share of the foot ahead of the hip
CLASP = 32.0                            # a handshake's hands cross like an X: each points this far below level
WRIST_MAX = 72.0                        # a wrist bends this far from its forearm, no further (degrees)


# ---------------------------------------------------------------------------------------------- small helpers
def _v(*q):
    return np.array(q if len(q) > 1 else q[0], float)


def _unit(v):
    v = np.asarray(v, float)
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-12 else v


def _mix(a, b, u):
    return a + (b - a) * u


def _ramp(t, a, b, fn=F.smooth):
    """0 before a, 1 after b, eased between"""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return fn(C.clamp((t - a) / (b - a)))


def _bump(t, a, b):
    """0 at a and b, 1 midway, smooth (a lift, a dip)"""
    if t <= a or t >= b:
        return 0.0
    return math.sin(math.pi * (t - a) / (b - a)) ** 2


def _in_quad(x):
    x = C.clamp(x)
    return x * x


def _settle(x, over=.07, at=.78):
    """starts from rest, passes the end a little and comes back (an arm that swings home): no speed at either end,
    so the move before it is not cut off with a jump"""
    x = C.clamp(x)
    if x < at:
        return (1 + over) * F.smooth(x / at)
    return 1 + over * (1 - F.smooth((x - at) / (1 - at)))


def _ease_out(x):
    """away quickly and in softly, from rest (no speed at the very start, unlike out_cubic)"""
    return F.smooth(C.clamp(x) ** .7)


def _via(a, b, via, u, amount=.6):
    """arm angles from a to b (u 0..1, eased from rest to rest) that swing toward `via` on the way: one smooth
    stroke, no key in the middle to jerk through"""
    u = C.clamp(u)
    return _ang_mix(_ang_mix(a, b, F.smooth(u)), via, amount * math.sin(math.pi * u) ** 2)


def _ang_mix(a, b, u):
    """arm angles between two sets (u may pass 0 and 1 for a wind-up or a settle), held inside the joint limits"""
    out = {}
    for kk, lim in (('flex', 'shoulder'), ('abd', 'abduct'), ('elbow', 'elbow'), ('twist', 'twist')):
        lo, hi = F.LIMITS[lim]
        out[kk] = C.clamp(_mix(a.get(kk, 0.0), b.get(kk, 0.0), u), lo, hi)
    return out


def _track(keys, t):
    """arm angles from keys [(time, angles, ease)]: before the first key its angles, between two keys the ease of
    the later one, after the last its angles"""
    if t <= keys[0][0]:
        return dict(keys[0][1])
    for (t0, a0, _), (t1, a1, fn) in zip(keys, keys[1:]):
        if t <= t1:
            return _ang_mix(a0, a1, (fn or F.smooth)(C.clamp((t - t0) / max(t1 - t0, 1e-9))))
    return dict(keys[-1][1])


def _num(keys, t):
    """a number from keys [(time, value, ease)], as _track"""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, a0, _), (t1, a1, fn) in zip(keys, keys[1:]):
        if t <= t1:
            return _mix(a0, a1, (fn or F.smooth)(C.clamp((t - t0) / max(t1 - t0, 1e-9))))
    return keys[-1][1]


def _curve(keys, t):
    """a number from keys [(time, value)] on a smooth curve through them (cubic, the slope at a key from its two
    neighbours, flat at the ends); held before the first key and after the last"""
    if t <= keys[0][0]:
        return keys[0][1]
    if t >= keys[-1][0]:
        return keys[-1][1]
    n = len(keys)

    def slope(i):
        if i == 0 or i == n - 1:
            return 0.0
        return (keys[i + 1][1] - keys[i - 1][1]) / max(keys[i + 1][0] - keys[i - 1][0], 1e-9)
    for i in range(n - 1):
        (t0, v0), (t1, v1) = keys[i], keys[i + 1]
        if t <= t1:
            h = max(t1 - t0, 1e-9)
            u = (t - t0) / h
            m0, m1 = slope(i) * h, slope(i + 1) * h
            return ((2 * u ** 3 - 3 * u * u + 1) * v0 + (u ** 3 - 2 * u * u + u) * m0 + (-2 * u ** 3 + 3 * u * u) * v1
                    + (u ** 3 - u * u) * m1)
    return keys[-1][1]


def _fpose(name):
    """a named finger pose of motionkit.hands as (fingers, thumb)"""
    p = HD.POSES[name]
    return ({n: tuple(float(x) for x in p['f'][n]) for n in HD.ORDER}, tuple(float(x) for x in p['thumb']))


def _fmix(a, b, u):
    """finger angles between two poses"""
    u = C.clamp(u)
    return ({n: tuple(_mix(x, y, u) for x, y in zip(a[0][n], b[0][n])) for n in HD.ORDER},
            tuple(_mix(x, y, u) for x, y in zip(a[1], b[1])))


FLAT = ({n: (4.0, 4.0, 2.0) for n in HD.ORDER}, (20.0, 48.0, 0.0, 4.0))          # an open palm, the fingers together
SOFT = ({'index': (10.0, 14.0, 6.0), 'middle': (13.0, 18.0, 8.0), 'ring': (16.0, 21.0, 9.0), 'little': (19.0, 24.0, 10.0)},
        (26.0, 40.0, 6.0, 8.0))                                                   # a hand at ease


# ---------------------------------------------------------------------------------------------- one person in the world
class Who:
    """One of the two people, standing in the shared world at (x, z), facing `heading` degrees (0 faces +X, 90 the
    lens at view 0). Holds this instant's pose, face and hands, then the solved rig. world() and local() carry a
    point between the person's own frame (f forward, s to their right, y down) and the world."""

    def __init__(self, build, key):
        self.st = F.STYLES[build] if isinstance(build, str) else build
        self.name = build if isinstance(build, str) else str(self.st.get('name', 'person'))
        self.key = key                               # 'a' or 'b'
        self.uid = build if isinstance(build, str) else id(self.st)
        self.B = self.st['build']
        self.x = self.z = self.heading = 0.0
        self.pose = None
        self.face = dict(F.EXPR['neutral'])
        self.arms = {'R': None, 'L': None}           # None (the pose's own), {'ang': ...} or {'at': point, 'swivel': deg}
        self.hand3 = {'R': None, 'L': None}          # a 3D hand: {'f': fingers, 'th': thumb, 'd': dir, 't': thumb side, 'w': 0..1}
        self.rig = None
        self.hands = {}
        self.gaps = []
        self.planted = {}

    # -- frames
    def _cs(self):
        h = math.radians(self.heading)
        return math.cos(h), math.sin(h)

    def world(self, q):
        """a point of the person's frame in the world"""
        c, s = self._cs()
        return np.array((self.x + q[0] * c - q[1] * s, self.z + q[0] * s + q[1] * c, q[2]))

    def local(self, q):
        """a world point in the person's frame"""
        c, s = self._cs()
        dx, dz = q[0] - self.x, q[1] - self.z
        return np.array((dx * c + dz * s, -dx * s + dz * c, q[2]))

    def wdir(self, v):
        """a direction of the person's frame in the world"""
        c, s = self._cs()
        return np.array((v[0] * c - v[1] * s, v[0] * s + v[1] * c, v[2]))

    def ldir(self, v):
        """a world direction in the person's frame"""
        c, s = self._cs()
        return np.array((v[0] * c + v[1] * s, -v[0] * s + v[1] * c, v[2]))

    def J(self, name):
        """a solved joint in the world"""
        return self.world(self.rig.J[name])

    def fwd(self):
        """the way the person faces, in the world (level)"""
        c, s = self._cs()
        return np.array((c, s, 0.0))

    def right(self):
        """the person's right, in the world (level)"""
        c, s = self._cs()
        return np.array((-s, c, 0.0))

    # -- the build's own measures (standing)
    def sh_y(self):
        """the shoulders' height (y, negative is up)"""
        B = self.B
        return -(B['ankle'] + B['shin'] + B['thigh'] + B['torso'])

    def reach(self):
        """the arm's length, shoulder to wrist"""
        return self.B['upper'] + self.B['fore']

    def hand_len(self):
        """the 3D hand's length (as workdesk draws a hand that holds)"""
        return WD.held_len(self.st)

    def hand_w(self):
        """the hand's width factor of the build"""
        return self.st.get('skin_set', {}).get('handW', 1.0)

    def top(self):
        """the top of the head (y)"""
        return -F.stature(self.st)


def _stance(P, lean=0.0, drop=None, nod=0.0, turn=0.0, stoop=0.0):
    """both feet flat on their own spots, the knees a little soft: the pose a standing person of a pair starts from.
    stoop 0..1 brings a tall person down to a much shorter one: the knees bend and the trunk leans in"""
    B = P.B
    L = B['thigh'] + B['shin']
    flat = (STAND_F * B['foot'], -B['ankle'], 0.0)
    p = F.pose(drop=(STAND_DROP * L if drop is None else drop) + .1 * L * stoop, lean=lean + 13 * stoop, nod=nod, turn=turn,
               footR=flat, footL=flat)
    P.planted = {'R': 'flat', 'L': 'flat'}
    return p


def _stoop(P, Q):
    """how far P comes down to a much shorter Q, 0..1: nothing until Q is most of a head shorter"""
    return C.clamp((F.stature(P.st) - F.stature(Q.st) - .9) / 1.3)


def _joint_at(P, pose, name):
    """where joint `name` of P is in the world when P stands in `pose` (arms at rest)"""
    base = dict(pose)
    base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
    return P.world(F.Rig(P.st, base, 1.0).J[name])


def _step(P, u, dist, first='R', lean=0.0):
    """A step of `dist` head units along the person's facing (negative: back), u = 0..1: the first foot lifts and
    lands ahead, the weight follows, then the other foot comes beside it. A planted foot is a fixed point of the
    world. Returns (pose, how far the body has come)."""
    B = P.B
    L = B['thigh'] + B['shin']
    u = C.clamp(u)
    base = STAND_F * B['foot']
    x = dist * F.smooth(u)
    other = 'L' if first == 'R' else 'R'
    half = 0 if u < .5 else 1
    w = F.smooth(u * 2 - half)
    need = L - math.sqrt(max((L * F.REACH_K) ** 2 - (abs(dist) / 2 + abs(base) + .02) ** 2, 1e-6)) + .012
    need = max(need, 2.2 * STAND_DROP * L)
    drop = _mix(STAND_DROP * L, need, math.sin(math.pi * u) ** 2)
    p = F.pose(drop=drop, lean=lean + 2.5 * math.sin(math.pi * u) * (1 if dist >= 0 else -.6))
    P.planted = {}
    for nm in 'RL':
        swing = (nm == first and half == 0) or (nm == other and half == 1)
        if swing and 0 < w < 1:
            h = math.sin(math.pi * w) ** 1.2
            wf = dist * w
            p['foot' + nm] = (base + wf - x, -B['ankle'] - (.26 * B['foot'] + .03 * L) * h, -13 * h * (1 if dist >= 0 else -.4))
            P.planted[nm] = False
        else:
            wf = dist if (nm == first and (half == 1 or w >= 1)) or (nm == other and half == 1 and w >= 1) else 0.0
            p['foot' + nm] = (base + wf - x, -B['ankle'], 0.0)
            P.planted[nm] = 'flat'
    return p, x


# ---------------------------------------------------------------------------------------------- the arm solver
def _arm_ik(B, S, target, side, lean, swivel):
    """The rig's arm angles that put the wrist on `target` (the person's frame) from the shoulder S: the bend of the
    elbow from the distance, the elbow on its circle about the shoulder-wrist line at `swivel` degrees (0 hangs
    below and behind the line, + swings out to the arm's own side). Returns (angles, gap, elbow point): gap is how
    far the target is past the arm's reach (the wrist then stops short, on the line)."""
    l1, l2 = B['upper'], B['fore']
    S = np.asarray(S, float)
    v = np.asarray(target, float) - S
    d0 = float(np.linalg.norm(v))
    c = v / d0 if d0 > 1e-9 else DOWN
    dmin = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(math.radians(F.LIMITS['elbow'][1]))) + 1e-4
    d = C.clamp(d0, dmin, (l1 + l2) * F.REACH_K)
    e = math.degrees(math.acos(C.clamp((d * d - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1, 1)))
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    rho = math.sqrt(max(l1 * l1 - a * a, 0.0))
    r0 = _unit(np.array((-.5, 0.0, 1.0)))                      # the elbow hangs down and a little back
    e0 = r0 - np.dot(r0, c) * c
    if np.linalg.norm(e0) < 1e-4:
        r0 = np.array((-1.0, 0.0, 0.0))
        e0 = r0 - np.dot(r0, c) * c
    e0 = _unit(e0)
    e1 = -side * HD._cross(c, e0)
    ph = math.radians(swivel)
    E = S + c * a + rho * (math.cos(ph) * e0 + math.sin(ph) * e1)
    u = (E - S) / l1
    abd = math.degrees(math.asin(C.clamp(side * u[1], -1, 1)))
    flex = math.degrees(math.atan2(u[0], u[2]))
    if flex - lean < -100:
        flex += 360
    fd = (S + c * d - E) / l2
    twist = 0.0
    if e > .5:
        se = math.sin(math.radians(e))
        n = (fd - u * math.cos(math.radians(e))) / se
        fa = math.radians(flex)
        n0 = np.array((math.cos(fa), 0.0, -math.sin(fa)))
        cc = HD._cross(u, n0)
        twist = math.degrees(math.atan2(-side * float(np.dot(n, cc)), float(np.dot(n, n0))))
        twist *= F.smooth(e / 6.0)
    return dict(flex=flex - lean, abd=abd, elbow=e, twist=twist), d0 - d, E


def _ik_ok(P, probe, nm, ang, E, target, avoid=(), margin=0.0, clear=0.0, hand=None):
    """True when the solved angles are inside the rig's limits (by `margin` degrees), the elbow is clear of the
    person's own torso (the rig would push it out) and the elbow and the forearm stay `clear` head units out of the
    volumes in `avoid` (the other person)"""
    lim = F.LIMITS
    m = margin
    if not (lim['shoulder'][0] + m <= ang['flex'] <= lim['shoulder'][1] - m and m <= ang['abd'] <= lim['abduct'][1] - m
            and lim['elbow'][0] <= ang['elbow'] <= lim['elbow'][1] - m
            and lim['twist'][0] + 2 * m <= ang['twist'] <= lim['twist'][1] - 2 * m):
        return False
    side = 1 if nm == 'R' else -1
    S = probe.J['sh' + nm]
    if hand is not None:                 # the hand's direction (the person's frame): the wrist must be able to bend to it
        fore = _unit(np.asarray(target, float) - np.asarray(E, float))
        if math.degrees(math.acos(C.clamp(float(np.dot(fore, hand)), -1, 1))) > WRIST_MAX - 2 - m:
            return False
    a0 = max(ang['abd'] - m, 0.0)
    if probe.clear_abd(S, ang['flex'] + probe.lean, a0, side, probe.lean) > a0 + 1e-9:
        return False
    if avoid:
        Ew, Tw = P.world(E), P.world(target)
        Sw = P.world(S)
        for u in (0.0, .25, .5, .75):                        # not the wrist: the hand is there to touch
            q = tuple(Ew + (Tw - Ew) * u)
            if any(v.inside(q) > -clear for v in avoid):
                return False
        for u in (.4, .7):                                   # the upper arm too
            q = tuple(Sw + (Ew - Sw) * u)
            if any(v.inside(q) > -clear for v in avoid):
                return False
    return True


def _solve_arm(P, probe, nm, target_w, prefer=18.0, avoid=(), swivel=None, also=(), clear=0.0, hand=None, quick=False):
    """Solve arm nm of person P to the world point target_w. With swivel given, that swivel is used as it is (a
    contact that is tracked frame after frame keeps one swivel, so the elbow cannot jump); else the swivel nearest
    `prefer` that is feasible with room to spare, here and at every point of `also` (where the contact will move
    to), is found. quick: a point out of reach is given up at once (for a caller that only wants to know). Returns
    (angles, gap, swivel, ok)."""
    side = 1 if nm == 'R' else -1
    S = np.array(probe.J['sh' + nm])
    tl = P.local(target_w)
    hl = None if hand is None else P.ldir(_unit(hand))
    if swivel is not None:
        ang, gap, E = _arm_ik(P.B, S, tl, side, probe.lean, swivel)
        return ang, gap, swivel, _ik_ok(P, probe, nm, ang, E, tl, avoid, 0.0, clear, hl)
    more = [P.local(q) for q in also]
    first, found = None, {}
    for i in range(0, 41):
        for sg in ((1, -1) if i else (1,)):
            ph = prefer + sg * i * 4.5
            ang, gap, E = _arm_ik(P.B, S, tl, side, probe.lean, ph)
            if first is None:
                first = (ang, gap, ph)
                if quick and gap > 1e-4:                     # out of reach at one swivel is out of reach at all of them
                    return ang, gap, ph, False
            room = None
            for margin in (0.0, 1.5, 4.0):                   # how much room to spare this swivel leaves
                if not _ik_ok(P, probe, nm, ang, E, tl, avoid, margin, clear, hl):
                    break
                if not all(g2 <= 1e-4 and _ik_ok(P, probe, nm, a2, E2, q, avoid, margin * .5, clear)
                           for q in more for a2, g2, E2 in (_arm_ik(P.B, S, q, side, probe.lean, ph),)):
                    break
                room = margin
            if room is None:
                continue
            for margin in (0.0, 1.5, 4.0):
                if margin <= room and margin not in found:
                    found[margin] = (ang, gap, ph)
            if 4.0 in found:
                return found[4.0][0], found[4.0][1], found[4.0][2], True
    for margin in (1.5, 0.0):
        if margin in found:
            return found[margin][0], found[margin][1], found[margin][2], True
    return first[0], first[1], first[2], False


# ---------------------------------------------------------------------------------------------- the scene
class Scene:
    """Both people at one instant of a move: who stands where, their poses, arms and hands (set by the move), then
    solved into two rigs. Also what a film needs from the move: the contact, its times, the phase."""

    def __init__(self, a, b, view=0.0):
        self.A, self.B = Who(a, 'a'), Who(b, 'b')
        self.view = float(view)
        self.things = []           # held things: dicts with 'draw' (ctx, cam), 'vols', 'shapes', 'after' (unit names)
        self.late = []             # calls made once both people are solved (a held thing takes its place from a hand)
        self.thing = None          # what a film needs of the thing: centre, size, who holds it
        self.planned = True        # False when this pair of builds cannot do the move (out of reach)
        self.contacts = []         # (name, world point on a, world point on b, touching now)
        self.meets = []            # (name, (who, arm), (who, arm), touching now): two 3D hands that meet, skin to skin
        self.hits = []             # (seconds after t0, name)
        self.phase = ''
        self.start = self.end = 0.0
        self.point = None          # the world point of the contact (planned), for the film's spark
        self.kind = ''
        self.k, self.x0, self.y0 = 1.0, 0.0, 0.0

    def people(self):
        """the two people, a then b"""
        return (self.A, self.B)

    def other(self, P):
        """the other person"""
        return self.B if P is self.A else self.A

    def V(self):
        """the direction toward the lens, in the world"""
        v = math.radians(self.view)
        return (math.sin(v), math.cos(v), 0.0)

    def screen(self, q):
        """a world point on the screen: (x, y, depth)"""
        v = math.radians(self.view)
        return (self.x0 + (q[0] * math.cos(v) - q[1] * math.sin(v)) * self.k, self.y0 + q[2] * self.k,
                q[0] * math.sin(v) + q[1] * math.cos(v))

    def solve(self, k=1.0, x0=0.0, y0=0.0):
        """solve both people into rigs at k px per head unit, the pair's ground point at (x0, y0)"""
        if getattr(self, 'follow', False):
            sh = getattr(self, 'shift', None)          # how far the pair has gone along the screen (head units), when set
            x0 -= (getattr(self, 'moved', 0.0) * math.cos(math.radians(self.view)) if sh is None else sh) * k
        self.k, self.x0, self.y0 = k, x0, y0
        for P in self.people():
            _solve_person(self, P)
        for fn in self.late:
            fn()
        return self


def _solve_person(sc, P):
    """the person's pose, arm targets and hand frames into one figure.Rig, and its 3D hands in the world"""
    v = math.radians(sc.view)
    p = copy.deepcopy(P.pose)
    P.gaps = []
    base = dict(p)
    base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
    probe = F.Rig(P.st, base, 1.0)                      # the shoulders, from the trunk's lean and the hips' height
    P.swivel = {}
    for nm in 'RL':
        spec = P.arms[nm]
        if spec is None:
            continue
        if 'ang' in spec:
            ang = dict(spec['ang'])
        else:
            ang, gap, sw, ok = _solve_arm(P, probe, nm, spec['at'], prefer=spec.get('prefer', 18.0),
                                          avoid=spec.get('avoid', ()), swivel=spec.get('swivel'),
                                          clear=spec.get('clear', 0.0))
            P.swivel[nm] = sw
            if gap > 1e-4:
                P.gaps.append((nm, 'reach', gap))
            if not ok:
                P.gaps.append((nm, 'limit', 0.0))
        for kk in ('pron', 'wrist'):
            if kk in spec:
                ang[kk] = spec[kk]
        p['arm' + nm] = ang
    frames = {}
    if any(P.hand3[nm] for nm in 'RL'):
        nat = F.Rig(P.st, p, 1.0)
        for nm in 'RL':
            h3 = P.hand3[nm]
            if not h3:
                continue
            d = _unit(np.array(nat.J['hand' + nm]) - np.array(nat.J['wrist' + nm]))
            t = np.array(nat.T[nm][1])
            if h3.get('d') is not None and h3.get('w', 1.0) > 0:
                w = C.clamp(h3.get('w', 1.0))
                d1 = _unit(_mix(d, P.ldir(h3['d']), w))
                t1 = _unit(_mix(t, P.ldir(h3['t']), w))
                # a wrist bends only so far: past WRIST_MAX from the forearm the hand stops turning (the contact
                # check then says the hand missed, instead of the drawing showing a broken wrist)
                fore = _unit(np.array(nat.J['wrist' + nm]) - np.array(nat.J['elbow' + nm]))
                bend = math.degrees(math.acos(C.clamp(float(np.dot(fore, d1)), -1, 1)))
                if bend > WRIST_MAX:
                    kq = WRIST_MAX / bend
                    d1 = _unit(_mix(fore, d1, kq) / max(float(np.linalg.norm(_mix(fore, d1, kq))), 1e-9))
                    for _ in range(12):              # the mix is not even in angle: close in on the limit
                        b2 = math.degrees(math.acos(C.clamp(float(np.dot(fore, d1)), -1, 1)))
                        if b2 <= WRIST_MAX:
                            break
                        d1 = _unit(_mix(fore, d1, .93))
                    t1 = _unit(t1 - np.dot(t1, d1) * d1)
                    P.bent = max(getattr(P, 'bent', 0.0), bend)
                d, t = d1, _unit(t1 - np.dot(t1, d1) * d1)
            frames[nm] = (d, t)
            p['arm' + nm] = dict(p['arm' + nm], hand_dir=tuple(float(x) for x in d))
            p['hand' + nm] = 'held'
    p['x'] = sc.x0 + (P.x * math.cos(v) - P.z * math.sin(v)) * sc.k
    p['y'] = sc.y0
    p['yaw'] = P.heading + sc.view
    P.log = F.Log()
    P.rig = F.Rig(P.st, p, sc.k, P.log)
    P.depth0 = P.x * math.sin(v) + P.z * math.cos(v)
    P.hands = {}
    for nm, (d, t) in frames.items():
        h3 = P.hand3[nm]
        hd = Hand3(P.world(P.rig.J['wrist' + nm]), P.wdir(d), P.wdir(t), 1 if nm == 'R' else -1, P.hand_len(), P.hand_w())
        hd.f = {n: list(h3['f'][n]) for n in HD.ORDER}
        hd.th = list(h3['th'])
        P.hands[nm] = hd


def _place(sc, d, za=0.0, zb=0.0, ha=0.0, hb=180.0):
    """a on the left facing b, b on the right facing a, d head units between their ground points"""
    sc.A.x, sc.A.z, sc.A.heading = -d / 2, za, ha
    sc.B.x, sc.B.z, sc.B.heading = d / 2, zb, hb


def _look_at(P, Q, k=.6):
    """the nod (degrees, + down) that turns P's face toward Q's: a tall person looks down at a short one"""
    hp = -F.stature(P.st) + P.B['headRy']
    hq = -F.stature(Q.st) + Q.B['headRy']
    d = max(abs(Q.x - P.x), .6)
    return C.clamp(math.degrees(math.atan2(hq - hp, d)) * k, -24, 26)


def _face(a, b=None, u=0.0, **kw):
    """an expression between two named ones, with single values changed (lookX=...)"""
    fa = dict(F.EXPR[a] if isinstance(a, str) else a)
    if b is not None:
        fb = F.EXPR[b] if isinstance(b, str) else b
        fa = {kk: _mix(fa[kk], fb[kk], u) for kk in fa}
    fa.update(kw)
    return fa


def _hand3(fp, d=None, t=None, w=1.0):
    """a 3D hand for Who.hand3: finger pose (fingers, thumb), and the direction and thumb side it is aimed along
    (world), blended from the forearm's own by w"""
    return dict(f=fp[0], th=fp[1], d=d, t=t, w=w)


def _palm(hd):
    """the point on the palm's skin over its middle (world)"""
    return hd.at(PALM_AT, 0.0, PALM_N)


def _wrist_for(pt, d, t, side, L, at=(PALM_AT, 0.0, PALM_N), w=1.0):
    """where the wrist must be for the hand's own point `at` (along the hand, toward the thumb, out of the palm, in
    hand lengths: by default the palm's skin over its middle) to lie on the world point pt, the hand along d, thumb
    side t"""
    d = _unit(d)
    t = _unit(np.asarray(t, float) - np.dot(t, d) * d)
    n = -side * HD._cross(d, t)
    return np.asarray(pt, float) - d * at[0] * L - t * at[1] * L * w - n * at[2] * L


def _thumb_side(d, n, side):
    """the thumb side of a hand that points along d with its palm facing n"""
    return side * HD._cross(_unit(d), _unit(n))


# ---------------------------------------------------------------------------------------------- hands that touch
_CACHE = {}


class Hand3(HD.Hand):
    """motionkit.hands.Hand for a hand that is traced many times in one pose. The field is the same (hand_field_gap
    measures it against Hand.sdf); it is only computed faster: the parts are built once per pose, the sixteen bars of
    the fingers and the thumb are measured in one pass, and a point well outside the hand's bounding ball gets its
    distance to the ball (a lower bound, so a traced ray still cannot step through the hand)."""

    def parts(self):
        """every part as (group, shape), kept until the pose changes"""
        key = (tuple(self.W), tuple(self.d), tuple(self.t), tuple(tuple(self.f[n]) for n in HD.ORDER), tuple(self.th),
               tuple(self.splay[n] for n in HD.ORDER))
        if getattr(self, '_pk', None) != key:
            self._pk, self._pc = key, HD.Hand.parts(self)
            caps = [q for _, q in self._pc[1:-1]]
            self._A = np.array([q.a for q in caps])
            self._AB = np.array([q.b - q.a for q in caps])
            self._L2 = np.maximum((self._AB * self._AB).sum(axis=1), 1e-12)
            self._r = np.array([q.r for q in caps])
        return self._pc

    def field(self, P):
        """Hand.sdf(P), measured in one pass over the bars"""
        parts = self.parts()
        L = self.L
        PA = P[:, None, :] - self._A[None]
        t = np.clip((PA * self._AB[None]).sum(axis=2) / self._L2[None], 0.0, 1.0)
        D = np.linalg.norm(PA - t[:, :, None] * self._AB[None], axis=2) - self._r[None]
        palm = HD._smin(parts[0][1].sdf(P), D[:, 0], 0.03 * L)
        palm = HD._smin(palm, parts[-1][1].sdf(P), 0.05 * L)
        G = D[:, 1:16].reshape(len(P), 5, 3)                  # the thumb and the four fingers, three bars each
        chain = HD._smin(HD._smin(G[:, :, 0], G[:, :, 1], 0.012 * L), G[:, :, 2], 0.012 * L)
        kk = 0.035 * L * np.array((1.6, 1.0, 1.0, 1.0, 1.0))[None]
        return HD._smin(palm[:, None], chain, kk).min(axis=1)

    def sdf(self, P, groups=False):
        """the hand's distance field (see Hand.sdf)"""
        if groups:
            return HD.Hand.sdf(self, P, True)
        c = self.at(.44, 0.0, 0.0)
        db = np.linalg.norm(P - c, axis=1) - .8 * self.L * max(1.0, self.w)
        near = db < .08 * self.L
        if near.all():
            return self.field(P)
        out = db.copy()
        if near.any():
            out[near] = self.field(P[near])
        return out


def hand_field_gap(n=4000, seed=3):
    """the largest difference between Hand3's fast field and motionkit.hands.Hand.sdf over n points round a posed
    hand (head units): 0 when the two agree"""
    rng = np.random.RandomState(seed)
    worst = 0.0
    for pose in ('relaxed', 'open', 'fist'):
        h = Hand3((0.1, -0.2, 0.3), (0.8, 0.1, 0.3), (0.0, 0.2, -1.0), 1, 0.7, 1.05, pose=pose)
        P = h.at(.45, 0, 0) + (rng.rand(n, 3) - .5) * 1.2
        worst = max(worst, float(np.abs(h.field(P) - HD.Hand.sdf(h, P)).max()))
    return worst


def _clasp_frames(delta=CLASP, rise=0.0):
    """the two right hands of a handshake about the point where the palms meet: each hand's direction and thumb
    side. The hands cross like an X (each points forward and `delta` degrees down), thumbs up, palm against palm.
    rise: degrees the whole clasp is tipped up toward b (a short person's hand points up to a tall one's)."""
    cr, sr = math.cos(math.radians(rise)), math.sin(math.radians(rise))
    ux, dn = np.array((cr, 0.0, -sr)), np.array((sr, 0.0, cr))
    c, s = math.cos(math.radians(delta)), math.sin(math.radians(delta))
    return (ux * c + dn * s, ux * s - dn * c), (-ux * c + dn * s, -ux * s - dn * c)


def _palm_bar(o, slim=.7):
    """the other hand's palm as the thing a hand closes round: its box a little narrower and rounder, since a palm
    gives under the fingers that squeeze it (round the full box the knuckles stay straight and the fingers poke out)"""
    b = HD.PALM_BOX
    c = o.at((b['d0'] + b['d1']) / 2, 0.0, 0.0)
    return HD.Box(c, (o.d, o.t, o.n), ((b['d1'] - b['d0']) / 2 * o.L, b['half_t'] * o.L * o.w * slim, b['half_n'] * o.L),
                  0.058 * o.L)


def _clasp_fingers(La, wa, Lb, wb, delta=CLASP):
    """the closed fingers of a handshake, solved once for two hand sizes: every finger of each hand closes joint by
    joint round the other's palm (motionkit.hands.Hand.close), then the thumb comes over its top"""
    key = ('clasp', round(La, 4), round(wa, 3), round(Lb, 4), round(wb, 3), delta)
    if key not in _CACHE:
        (dA, tA), (dB, tB) = _clasp_frames(delta)
        O0 = np.zeros(3)
        hA = HD.Hand(_wrist_for(O0, dA, tA, 1, La), dA, tA, 1, La, wa, pose='open')
        hB = HD.Hand(_wrist_for(O0, dB, tB, 1, Lb), dB, tB, 1, Lb, wb, pose='open')
        out = []
        for h, o in ((hA, hB), (hB, hA)):
            h.close(_palm_bar(o), start={n: FLAT[0][n] for n in HD.ORDER}, palm_stop=False)
            back = o.at(0.30, 0.10, -PALM_N)            # the back of the other hand, under the thumb
            h.close_thumb(HD.Union(o.palm_box(), o.wrist_box()), target=back)
            out.append(({n: tuple(h.f[n]) for n in HD.ORDER}, tuple(h.th)))
        _CACHE[key] = tuple(out)
    return _CACHE[key]


# ---------------------------------------------------------------------------------------------- volumes and order
class _WSlab:
    """a torso slice of one person (occlude.Slab in the person's frame) as a volume in the world"""

    def __init__(self, P, slab):
        self.P, self.s = P, slab
        self.c = tuple(P.world(slab.c))
        self.R = slab.R

    def inside(self, p):
        """how deep the world point p is inside (<= 0 outside)"""
        return self.s.inside(tuple(self.P.local(p)))

    def hit(self, p, V, tmin=1e-4):
        """True when the ray p + tV passes through the slice"""
        return self.s.hit(tuple(self.P.local(p)), tuple(self.P.ldir(V)), tmin)

    def points(self, V, n=5, out=1e-3):
        """sample points on the side the lens sees, in the world"""
        return [tuple(self.P.world(q)) for q in self.s.points(tuple(self.P.ldir(V)), n, out)]


class _Moved:
    """a shape of motionkit.hands given in one person's frame, as a distance field in the world"""

    def __init__(self, P, shape):
        self.P, self.shape = P, shape
        self.cs = P._cs()
        self.o = (P.x, P.z)

    def sdf(self, Q):
        """signed distance from each world point of Q (N x 3)"""
        c, s = self.cs
        dx, dz = Q[:, 0] - self.o[0], Q[:, 1] - self.o[1]
        return self.shape.sdf(np.stack([dx * c + dz * s, -dx * s + dz * c, Q[:, 2]], axis=1))

    def pts(self):
        """points spread over the shape, in the world"""
        q, r = self.shape.pts()
        return [self.P.world(p) for p in q], r


class Unit:
    """one painted part of the pair: a person's legs, torso, head, an upper arm, a forearm, a 3D hand, or a thing.
    vols hide other parts (motionkit.occlude), shapes are its distance fields for the hands' tracing."""

    def __init__(self, name, who, key, draw, vols=(), shapes=(), cast=None):
        self.name, self.who, self.key, self.draw = name, who, key, draw
        self.vols, self.shapes, self.cast = list(vols), list(shapes), cast
        self.c, self.R = None, 0.0


def _wcap(P, cap):
    return O.Capsule(tuple(P.world(cap.a)), tuple(P.world(cap.b)), cap.r)


def body_units(sc, P):
    """a person as painted parts in the figure's own order (far arm, far leg, torso, head, near arm), each with its
    volumes in the world"""
    rig, st, B = P.rig, P.st, P.B
    face = P.face
    vols = WD.body_vols(rig)
    o = F.outfit_of(st)
    bk = F.BULK.get(o, 1.0)
    thin = .94
    W = lambda n: P.world(rig.J[n])
    d = lambda only: (lambda cr: F.draw(cr, rig, face, only=only))
    pre = P.key + '.'
    units = []
    leg_d = [sum(rig.proj(rig.J[j + nm])[2] for j in ('hip', 'knee', 'ankle')) / 3 for nm in 'RL']
    units.append(Unit(pre + 'legs', P, (min(leg_d), 1), d({1}), [_wcap(P, c) for c in vols['legs']]))
    slabs = [_WSlab(P, s) for s in vols['torso']]
    tshapes = [_Moved(P, HD.Slab(s.cf, s.cs, s.a * thin, s.b * thin, s.y0, s.y1)) for s in vols['torso']]
    ups = {nm: F.arm_depths(rig, nm) for nm in 'RL'}
    bias = .02
    hair_d = 0.0
    if F.back_hair_turned(rig) < .5:
        hair_d = min(min(ups[nm][0] + bias for nm in 'RL'), 0.0) - 1e-3
    units.append(Unit(pre + 'hair', P, (hair_d, 1.9), d({1.9})))
    units.append(Unit(pre + 'torso', P, (0.0, 2), d({2}), slabs, tshapes))
    hc = W('headC')
    units.append(Unit(pre + 'head', P, (0.0, 3), d({3}), [_wcap(P, vols['head'][0])],
                      [HD.Capsule(hc, hc, min(B['headRx'], B['headRy']) * thin)]))
    sash = st.get('sash')
    sash_side = (sash.get('side', F.SASH['side']) if isinstance(sash, dict) else F.SASH['side']) if sash else None
    for i, nm in enumerate('RL'):
        d_up, d_lo = ups[nm]
        S_, E, Wr, Hn = W('sh' + nm), W('elbow' + nm), W('wrist' + nm), W('hand' + nm)
        only = {(4, nm)} | ({4.5} if sash_side == nm else set())
        units.append(Unit(pre + 'up' + nm, P, (d_up + bias, 4), d(only), [_wcap(P, vols['upper'][i])],
                          [HD.Cone(_cap_start(P, S_, E, B['wUpper'] * .5), E, B['wUpper'] * .5 * thin, B['wElbow'] * .5 * thin)]))
        three = nm in P.hands
        fore_v = [_wcap(P, vols['fore'][2 * i])] + ([] if three else [_wcap(P, vols['fore'][2 * i + 1])])
        if o in ('tee', 'tank'):
            cone = HD.Cone(E, Wr, B['wElbow'] * .5 * thin, B['wWrist'] * .5 * thin, flat_b=True)
        else:
            cone = HD.Cone(E, Wr + (Hn - Wr) * .3, B['wElbow'] * .5 * bk * thin, B['wWrist'] * .59 * .98, flat_b=True)
        lo = Unit(pre + 'lo' + nm, P, (d_lo + bias + 1e-3, 5), d({(5, nm)}), fore_v, [cone], cast=nm)
        units.append(lo)
        if three:
            hd = P.hands[nm]
            tip = hd.W + hd.d * hd.L * .82
            hu = Unit(pre + 'hand' + nm, P, (d_lo + bias + 2e-3, 5.1), None,
                      [O.Capsule(tuple(hd.W + hd.d * hd.L * .1), tuple(tip), .16 * hd.L * hd.w)], [HD.HandShape(hd)])
            hu.hand, hu.nm = hd, nm
            units.append(hu)
    units.sort(key=lambda u: u.key)
    return units


def _bounds(u):
    """the unit's bounding ball from its volumes"""
    if not u.vols:
        return
    cs = [np.array(v.c) for v in u.vols]
    c = sum(cs) / len(cs)
    u.c = c
    u.R = max(float(np.linalg.norm(np.array(v.c) - c)) + (getattr(v, 'R', None) or getattr(v, 'r', 0.0)) for v in u.vols)


def paint_order(sc, units, after=()):
    """The order to paint the parts of both people in, from depth: each person's parts keep the figure's own order,
    and between the two people a part that hides points of another (a ray from each sample point toward the lens,
    motionkit.occlude) is painted after it. Returns (ordered units, the constraints a cycle forced it to break)."""
    V = sc.V()
    vv = np.array(V)
    pieces, by = [], {}
    for u in units:
        _bounds(u)
        dep = float(np.dot(u.c, vv)) if u.c is not None else 0.0
        pc = O.Piece(u.name, u.vols, V, dep, None, 3)
        pieces.append(pc)
        by[u.name] = (u, pc)
    fixed = []
    traced = lambda u: getattr(u, 'hand', None) is not None
    for P in sc.people():
        mine = [u for u in units if u.who is P and not traced(u)]
        fixed += [(a.name, b.name) for a, b in zip(mine, mine[1:])]
        # a traced hand goes after its own forearm; against the rest of its owner it is placed by depth like
        # against the other person (a far hand can lie on the other's back, in front of both trunks)
        fixed += [(u.name[:-5] + 'lo' + u.nm, u.name) for u in units if u.who is P and traced(u)]
    need = []
    for i, a in enumerate(units):
        for b in units[i + 1:]:
            if a.who is b.who and a.who is not None:
                h, o = (a, b) if traced(a) else (b, a)
                if not traced(h) or traced(o) or o.name == h.name[:-5] + 'lo' + h.nm:
                    continue
            if a.c is None or b.c is None:
                continue
            if getattr(a, 'hand', None) is not None and getattr(b, 'hand', None) is not None:
                continue                                       # two traced hands hide each other pixel by pixel, in any order
            dv = a.c - b.c
            lat = dv - np.dot(dv, vv) * vv                     # apart on the screen: they cannot hide each other
            if float(np.linalg.norm(lat)) > a.R + b.R:
                continue
            need += O.needs([by[a.name][1], by[b.name][1]], V)
    fixed += [pair for pair in after if pair[0] in by and pair[1] in by]
    # a part with a shape that hides a traced hand hides it whichever is painted first: painted after the part, the
    # hand is traced against the part's shape. So that need is a wish (a weight under 1): in a ring it gives way
    # first, and a ring it resolves is not a fault.
    need = [(x, y, n * 1e-3 if traced(by[x][0]) and by[y][0].shapes else n) for x, y, n in need]
    order, broken = O.solve(pieces, need, fixed)
    return [by[n][0] for n in order], [b for b in broken if 1 <= b[2] < 1e8]


SS = 2          # rays per pixel side on a traced hand's edges


def _cast_shadow(cr, G, P, nm, sc, extra=None):
    """the soft contact shadow of a forearm (and its hand) on whatever of the pair is already painted, the figure's
    own shadow carried across two bodies: offset down and away from the light, never on the background and never on
    the arm's own upper part"""
    rig, st, k = P.rig, P.st, sc.k
    S = st['skin_set']
    cast = S.get('cast', .26)
    if not cast:
        return
    el, wr = rig.proj(rig.J['elbow' + nm]), rig.proj(rig.J['wrist' + nm])
    dx, dy = wr[0] - el[0], wr[1] - el[1]
    off = (.035 * k, .06 * k)
    n = math.hypot(dx, dy) or 1.0
    across = abs(off[0] * dy - off[1] * dx) / n / math.hypot(*off)
    amt = cast * F.smooth((across - .5) / .4)
    ring = F.outfit_of(st) not in ('tee', 'tank', 'layered')
    if ring:
        amt = max(amt, cast * 1.1)
    if amt <= .005:
        return
    shade = F.hexc(st['palette'].get('shade') or st['palette']['ink'])
    fn = lambda c_: F.draw(c_, rig, P.face, only={(5, nm)})
    cr.push_group()
    F.draw(cr, rig, P.face, only={(4, nm)})
    own = cr.pop_group()
    offs = [off]
    if ring:
        r = .04 * k
        offs += [(off[0] * .4 + r * math.cos(i * math.pi / 4), off[1] * .4 + r * math.sin(i * math.pi / 4)) for i in range(8)]
    cr.push_group()
    for o_ in offs:
        cr.save()
        cr.translate(*o_)
        fn(cr)
        if extra is not None:
            cr.set_source(extra)
            cr.paint()
        cr.restore()
    shape = cr.pop_group()
    cr.push_group()
    cr.set_source_rgba(shade[0], shade[1], shade[2], amt)
    cr.mask(shape)
    cr.set_operator(cairo.OPERATOR_DEST_OUT)
    cr.set_source(own)
    cr.paint()
    cr.set_operator(cairo.OPERATOR_OVER)
    shadow = cr.pop_group()
    cr.save()
    cr.set_source(shadow)
    cr.identity_matrix()
    cr.mask_surface(G, 0, 0)
    cr.restore()


def _ball(shape):
    """a ball round a distance-field shape: (centre, radius)"""
    pts, r = shape.pts()
    q = np.array([np.asarray(p, float) for p in pts])
    c = q.mean(axis=0)
    return c, float(np.linalg.norm(q - c, axis=1).max()) + r


def _near_shapes(u, done, sc):
    """the distance fields that can cover a traced hand: the other traced hands and the things, and the body parts
    already painted (the parts painted later cover it by the order); only those that overlap the hand on screen"""
    hd = u.hand
    c = hd.at(.44, 0.0, 0.0)
    reach = .62 * hd.L * max(1.0, hd.w)
    vv = np.array(sc.V())
    out = []
    for o in sc.units:
        if o is u or not o.shapes:
            continue
        traced = getattr(o, 'hand', None) is not None or o.who is None
        if not traced and o not in done:
            continue
        for sh in o.shapes:
            if not hasattr(sh, '_ball'):
                sh._ball = _ball(sh)
            dv = sh._ball[0] - c
            lat = dv - np.dot(dv, vv) * vv
            if float(np.linalg.norm(lat)) < sh._ball[1] + reach and float(np.dot(dv, vv)) > -(sh._ball[1] + reach):
                out.append(sh)
    return out


def paint(ctx, sc, manner='auto'):
    """Paint the solved scene: both people part by part in the order depth gives, the 3D hands traced with what
    they touch, the forearms' contact shadows carried from one body to the other. In a look with a drawing manner each
    person is drawn by the look's own hand (figure.InManner; manner=False keeps them flat). Returns the order's names."""
    cam = WD.Cam(sc.x0, sc.y0, sc.k, sc.view, 0.0)
    units = []
    for P in sc.people():
        units += body_units(sc, P)
    after = []
    for i, th in enumerate(sc.things):
        u = Unit('thing%d' % i if i else 'thing', None, (0.0, 0), th['draw'], th.get('vols', ()), th.get('shapes', ()))
        units.append(u)
        after += [(u.name, n) for n in th.get('after', ())]         # a thing is painted before the hands that hold it
    order, broken = paint_order(sc, units, after)
    sc.units, sc.order, sc.broken = order, [u.name for u in order], broken
    looks = {}
    if manner == 'auto' and F.mannered(ctx, sc.k * F.stature(sc.A.st)):
        for P in sc.people():
            im = F.InManner(ctx, [u.draw for u in order if u.who is P and u.draw is not None], at=P.rig.screen('ankleR'))
            looks[P.key] = im, im.line() or (None, None)
    ctx.save()
    ctx.push_group()
    G = ctx.get_group_target()
    done = set()
    for u in order:
        if u.cast and u.who is not None:
            _cast_shadow(ctx, G, u.who, u.cast, sc)
        if getattr(u, 'hand', None) is not None:
            P = u.who
            col = P.rig.hands[u.nm][3] if u.nm in P.rig.hands else F.hexc(P.st['palette']['skin'])
            occ = _near_shapes(u, done, sc)
            im, (ink, ink_w) = looks.get(P.key, (None, (None, None)))
            HD.render(ctx, cam, u.hand, occluders=occ, col=im.ink(col) if im else col, ss=SS, ink=ink, ink_w=ink_w)
        elif u.who is None:
            u.draw(ctx, cam)
        elif u.who.key in looks:
            looks[u.who.key][0].part(ctx, u.draw)
        else:
            u.draw(ctx)
        done.add(u)
    ctx.pop_group_to_source()
    ctx.paint()
    ctx.restore()
    return sc.order


def boxes(sc):
    """the box of each person on the screen, (x0, y0, x1, y1), from the solved joints and the widths of the build"""
    out = []
    for P in sc.people():
        rig, B, k = P.rig, P.B, sc.k
        pts = []
        for nm, r in (('headC', max(B['headRx'], B['headRy']) * 1.18), ('neckB', B['wNeck'] * .5)):
            x, y = rig.screen(nm)
            pts += [(x - r * k, y - r * k), (x + r * k, y + r * k)]
        for nm in 'RL':
            for j, r in (('sh', B['wUpper'] * .6), ('elbow', B['wElbow'] * .6), ('wrist', B['wWrist'] * .6), ('hand', B['hand'] * .75),
                         ('hip', B['wThigh'] * .6), ('knee', B['wKnee'] * .6), ('heel', B['shoeH']), ('toe', B['shoeH'])):
                x, y = rig.screen(j + nm)
                pts += [(x - r * k, y - r * k), (x + r * k, y + r * k)]
            if nm in P.hands:
                hd = P.hands[nm]
                x, y, _ = sc.screen(hd.at(.9, 0, 0))
                pts += [(x - .2 * hd.L * k, y - .2 * hd.L * k), (x + .2 * hd.L * k, y + .2 * hd.L * k)]
        st = P.st
        half = max(max(r[1], r[2]) for r in st['torso']) * k
        cx = rig.screen('neckB')[0]
        pts += [(cx - half, rig.screen('hipR')[1]), (cx + half, rig.screen('hipR')[1])]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        out.append((min(xs), min(ys), max(xs), min(max(ys), sc.y0 + 2)))
    return tuple(out)


# ---------------------------------------------------------------------------------------------- the moves
MOVES = {}


def _move(name):
    def deco(fn):
        MOVES[name] = fn
        return fn
    return deco


def _ik_key(P, pose, nm, target_w, prefer=18.0, avoid=(), also=(), swivel=None, clear=0.0, hand=None, quick=False):
    """the arm angles of a key pose: arm nm of P, the trunk as in `pose`, the wrist on the world point target_w
    (and able to follow it to the points of `also`); hand: the direction (world) the hand must point there, so the
    wrist is not asked to bend further than it can. Returns (angles, swivel, gap, ok): ok is False when the arm
    cannot do it (out of reach, past a joint's limit, through the other person)"""
    base = dict(pose)
    base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
    probe = F.Rig(P.st, base, 1.0)
    ang, gap, sw, ok = _solve_arm(P, probe, nm, target_w, prefer, avoid, swivel, also, clear, hand, quick)
    return ang, sw, gap, bool(ok and gap <= 1e-4)


def _rest_wrist(P, pose, nm):
    """where the wrist of arm nm hangs when P stands in `pose` with the arm at rest (world)"""
    return _joint_at(P, pose, 'wrist' + nm)


def _rest_swivel(P, nm):
    """the swivel at which the solved arm, its wrist where the resting arm's is, is nearest the resting arm (so a
    hand path can start from rest without a jump); found once per build"""
    key = ('rest swivel', P.uid, nm)
    if key not in _CACHE:
        pose = _stance(P)
        w0 = _rest_wrist(P, pose, nm)
        best = None
        for ph in range(-90, 91, 5):
            a = _ik_key(P, pose, nm, w0, swivel=float(ph))[0]
            err = abs(a['flex'] - REST_ARM['flex']) + abs(a['abd'] - REST_ARM['abd']) + .3 * abs(a['twist'] - REST_ARM['twist'])
            if best is None or err < best[0]:
                best = (err, float(ph))
        _CACHE[key] = best[1]
    return _CACHE[key]


def _side_path(P, pose, nm, over, u, sw, fold=.62):
    """arm angles with the hand between the person's side (u = 0, the arm at rest) and the wrist's place `over`
    (u = 1, world), the elbow at swivel sw. The wrist turns about the shoulder from one direction to the other and
    comes in toward it on the way (to `fold` of the shorter distance): the arm folds as it rises, so the hand stays
    near its owner and never sweeps through whoever stands in front (between two poses in joint angles it did)."""
    u = C.clamp(u)
    S = _joint_at(P, pose, 'sh' + nm)
    v0, v1 = _rest_wrist(P, pose, nm) - S, np.asarray(over, float) - S
    r0, r1 = float(np.linalg.norm(v0)), float(np.linalg.norm(v1))
    d0, d1 = v0 / r0, v1 / r1
    w = math.acos(C.clamp(float(np.dot(d0, d1)), -1, 1))
    dr = d0 if w < 1e-4 else (math.sin((1 - u) * w) * d0 + math.sin(u * w) * d1) / math.sin(w)
    B = P.B
    dmin = math.sqrt(B['upper'] ** 2 + B['fore'] ** 2 + 2 * B['upper'] * B['fore'] * math.cos(math.radians(F.LIMITS['elbow'][1])))
    base = _mix(r0, r1, u)
    r = base - max(base - max(fold * min(r0, r1), dmin + .1), 0.0) * math.sin(math.pi * u) ** 2
    planted = dict(P.planted)
    sw0 = _rest_swivel(P, nm)
    P.planted = planted
    ang = _ik_key(P, pose, nm, S + dr * r, swivel=_mix(sw0, sw, F.smooth(u)))[0]
    return _ang_mix(REST_ARM, ang, F.smooth(C.clamp(u / .25)))       # the last of the way home is simply the arm at rest


def _fold(P):
    """how far in toward the shoulder a hand comes on its way up or down (for _side_path): a deep body keeps it
    further out, so the elbow is not pushed round the belly"""
    return C.clamp(.62 + .5 * (max(r[2] for r in P.st['torso']) - .45), .62, .88)


def _memo(sc, tag, fn):
    """a move's plan for this pair of builds (where the contact is, the key poses' arm angles), worked out once"""
    key = ('plan', sc.kind, sc.A.uid, sc.B.uid, tag)
    if key not in _CACHE:
        _CACHE[key] = fn()
    return _CACHE[key]


def _search(cands, attempt, quick=None):
    """the plan of the first candidate both people can do: attempt(c) -> (plan, bad), bad 0 when feasible; when
    none is, the least bad one (the checks then report the pair). quick: attempt, but it may give a candidate up at the
    first thing that is wrong with it (bad > 0, no plan); it goes over the list first when there is one"""
    if quick is not None:
        for c in cands:
            plan, bad = quick(c)
            if bad <= 0:
                return plan
    best = None
    for c in cands:
        plan, bad = attempt(c)
        if bad <= 0:
            return plan
        if best is None or bad < best[0]:
            best = (bad, plan)
    return best[1]


def _cands_z(mid):
    """where across (Z) a contact of two right hands can be: midway between the two right shoulders first, then to
    either side, then with both people standing a little to their own left (as people do to shake hands)"""
    return [(mid + dz, off) for off in (0.0, .15, .3, .45, .6) for dz in (0.0, .1, -.1, .2, -.2, .3, -.3)]


def _vols_of(P, pose, parts=('torso', 'head')):
    """person P standing in `pose`, arms at rest, as volumes in the world (what the other's arm must go round), and
    the rig they come from"""
    own, rig = _own_vols(P, pose, parts)
    return _in_world(P, own), rig


def _own_vols(P, pose, parts=('torso', 'head')):
    """_vols_of in the person's own frame: they stay the same wherever P stands and faces"""
    base = dict(pose)
    base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
    rig = F.Rig(P.st, base, 1.0)
    v = WD.body_vols(rig)
    return [q for part in parts for q in v[part]], rig


def _in_world(P, own):
    """volumes of P's own frame (_own_vols) as they are in the world, P standing where P stands now"""
    return [_WSlab(P, q) if isinstance(q, O.Slab) else _wcap(P, q) for q in own]


def _inside_all(v, Q):
    """v.inside(q) for every world point q of Q (n x 3), measured at once"""
    if isinstance(v, _WSlab):
        s, (c, sn) = v.s, v.P._cs()
        dx, dz = Q[:, 0] - v.P.x, Q[:, 1] - v.P.z
        q = np.hypot((dx * c + dz * sn - s.cf) / s.a, (-dx * sn + dz * c - s.cs) / s.b)
        return np.minimum((1 - q) * min(s.a, s.b), np.minimum(Q[:, 2] - s.y0, s.y1 - Q[:, 2]))
    a, ab = np.array(v.a), np.array(v.b) - np.array(v.a)
    L = float(ab @ ab)
    t = np.clip((Q - a) @ ab / L, 0.0, 1.0) if L >= 1e-12 else np.zeros(len(Q))
    return v.r - np.linalg.norm(Q - a - t[:, None] * ab, axis=1)


def _phase(sc, tau, marks):
    """the name of the phase tau is in: marks = [(until, name), ...] in order, the last name after the last mark"""
    for until, name in marks[:-1]:
        if tau < until:
            sc.phase = name
            return
    sc.phase = marks[-1][1]


@_move('handshake')
def _handshake(sc, tau, pumps=2):
    """reach (a little wind-up first), the palms meet at t0, the fingers close, `pumps` pumps, a held beat, the
    fingers open, both arms swing home and settle"""
    A, B = sc.A, sc.B
    La, Lb = A.hand_len(), B.hand_len()
    ra, rb = A.reach(), B.reach()
    d = .72 * (ra + rb) + .2 * (La + Lb)
    reach_t, wind_t = .5, .22
    p0, per = .18, .36
    p1 = p0 + pumps * per
    rel = p1 + .3
    opened = rel + .16
    home = opened + .62
    sc.start, sc.end = -(reach_t + wind_t) - .08, home + .06
    sc.hits = [(0.0, 'clasp')] + [(p0 + per * (i + .25), 'pump') for i in range(pumps)]
    _phase(sc, tau, [(sc.start, 'rest'), (-reach_t, 'wind-up'), (0.0, 'reach'), (p0, 'clasp'), (p1, 'pump'), (rel, 'hold'),
                     (opened, 'release'), (sc.end, 'settle'), (0, 'rest')])
    xc = -d / 2 + d * ra / (ra + rb)
    env = _ramp(tau, p0, p0 + .14) * (1 - _ramp(tau, p1 - .16, p1))
    amp = .15 * min(A.B['upper'], B.B['upper']) / .95
    ph = (tau - p0) / per
    pump = amp * env * math.sin(2 * math.pi * ph) * (1 - .25 * C.clamp(ph / max(pumps, 1)))
    tall = F.stature(A.st) - F.stature(B.st)
    frames = _clasp_frames(rise=C.clamp(math.degrees(math.atan2(.6 * (A.sh_y() - B.sh_y()), d)), -28, 28))
    lean_of = lambda P: 4.5 + 5 * C.clamp(tall if P is A else -tall, 0, 1.2)

    stoop = {P.key: _stoop(P, Q) for P, Q in ((A, B), (B, A))}

    def attempt(c):
        (zc, off), dy = c
        _place(sc, d, -off, off)
        stand = {P.key: _stance(P, lean=lean_of(P), nod=_look_at(P, Q), stoop=stoop[P.key]) for P, Q in ((A, B), (B, A))}
        yc = sum(_joint_at(P, stand[P.key], 'shR')[2] + .9 * P.B['upper'] for P in (A, B)) / 2 + dy
        C0 = np.array((xc, zc, yc))
        keys, bad = {}, 0.0
        for i, P in enumerate((A, B)):
            d_, t_ = frames[i]
            L = P.hand_len()
            K, sw, gap, ok = _ik_key(P, stand[P.key], 'R', _wrist_for(C0, d_, t_, 1, L), prefer=34.0, hand=d_,
                                     also=[_wrist_for(C0 + DOWN * sg * amp, d_, t_, 1, L) for sg in (-1, 1)])
            keys[P.key] = (K, sw)
            bad += (0 if ok else 1) + gap
        return dict(zc=zc, off=off, yc=yc, keys=keys, ok=bad <= 0), bad
    plan = _memo(sc, pumps, lambda: _search([(c, dy) for dy in (0.0, .15, -.15, .3) for c in _cands_z((A.B['shW'] - B.B['shW']) * .3)],
                                            attempt))
    sc.planned = plan['ok']
    _place(sc, d, -plan['off'], plan['off'])
    Cc = np.array((xc, plan['zc'], plan['yc'] + pump))
    sc.point = Cc
    fing = _clasp_fingers(La, A.hand_w(), Lb, B.hand_w())
    w_open = _ramp(tau, -reach_t, -.12)
    w_close = _ramp(tau, 0.0, .15) * (1 - _ramp(tau, rel, opened))
    w_back = _ramp(tau, opened, opened + .36)
    w_aim = _ramp(tau, -reach_t * .85, -.05) * (1 - _ramp(tau, opened, opened + .34))
    lean_w = _ramp(tau, -reach_t, -.04) * (1 - _ramp(tau, opened, home - .12))
    for i, (P, Q, L, wind, late) in enumerate(((A, B, La, dict(flex=-9, abd=10, elbow=30, twist=0), 0.0),
                                               (B, A, Lb, dict(flex=-5, abd=8, elbow=22, twist=0), .08))):
        lean_c = lean_of(P)

        def body(tt, lw=None):
            lw_ = _ramp(tt, -reach_t, -.04) * (1 - _ramp(tt, opened, home - .12)) if lw is None else lw
            return _stance(P, lean=lean_c * lw_ + 1.6 * (pump / amp if amp else 0) * (1 if lw is None else 0),
                           nod=_look_at(P, Q) + 2.5 * (pump / amp if amp else 0) * (1 if lw is None else 0),
                           stoop=stoop[P.key] * lw_)
        d_, t_ = frames[i]
        K, sw = plan['keys'][P.key]
        P.pose = body(tau)
        if tau < 0:
            P.arms['R'] = {'ang': _track([(sc.start + late, REST_ARM, None), (-reach_t + late * .6, wind, F.smooth), (0.0, K, F.smooth)], tau)}
        elif tau <= opened:
            P.arms['R'] = {'at': _wrist_for(Cc, d_, t_, 1, L), 'swivel': sw}
        else:
            P.arms['R'] = {'ang': _track([(opened, K, None), (home, REST_ARM, _settle)], tau)}
        P.arms['L'] = {'ang': _ang_mix(REST_ARM, dict(flex=-5, abd=8, elbow=18, twist=0), lean_w)}
        fp = _fmix(_fmix(_fmix(SOFT, FLAT, w_open), fing[i], w_close), SOFT, w_back)
        P.hand3['R'] = _hand3(fp, d_, t_, w_aim)
        smile = .3 + .7 * _ramp(tau, -reach_t, -.05) * (1 - .5 * _ramp(tau, opened, home))
        P.face = _face('neutral', 'happy', smile)
    sc.contacts = [('palms', lambda: _palm(A.hands['R']), lambda: _palm(B.hands['R']), 0.0 <= tau <= rel)]
    sc.meets = [('palms', ('a', 'R'), ('b', 'R'), 0.0 <= tau <= rel)]


# ---------------------------------------------------------------------------------------------- the film's calls
def solve(kind, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, k=1.0, x=0.0, y=0.0, **kw):
    """Both people of the move `kind` at time t, solved and not drawn (the contact starts at t0): a Scene, with
    the two rigs at k px per head unit about the ground point (x, y). For checks, and for a film that needs to know
    where a contact will be before it draws it."""
    sc = Scene(a, b, view)
    sc.kind = kind
    MOVES[kind](sc, t - t0, **kw)
    return sc.solve(k, x, y)


def play(ctx, kind, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, manner='auto', **kw):
    """Draw the move `kind` (a name of MOVES) at time t; the named calls (handshake, high_five, ...) are this.
    (x, y) is the ground point midway between the two, `height` the px height of a standing a; b is drawn at the
    same scale. ctx=None solves without drawing; manner=False keeps the people flat in a look with a drawing manner. Returns what a film needs:
    'contact' (x, y) where the two touch (or will), 'touching' True while they do and 'gap' the px between the
    touching parts now; 'hits' [(time, name)] the moments of contact (the clasp, each pump, the slap), for a spark or
    a sound; 'boxes' (box of a, box of b) as (x0, y0, x1, y1); 'heads' the two head centres; 'a', 'b' the solved
    rigs; 'phase' the name of the phase; 'start', 'end' when the move begins and is over; 'thing' the held thing
    (hand_over: 'at' its centre on screen, 'size', 'held_by'); 'planned' False when this pair of builds cannot do the
    move (out of reach); 'scene' the Scene."""
    sc = Scene(a, b, view)
    sc.kind = kind
    MOVES[kind](sc, t - t0, **kw)
    sc.solve(height / F.stature(sc.A.st), x, y)
    if ctx is not None:
        paint(ctx, sc, manner)
    return result(sc, t0)


def result(sc, t0=0.0):
    """what play() returns, from a solved scene"""
    gap, touching = 0.0, False
    for name, fa, fb, on in sc.contacts:
        if on:
            touching = True
            pa, pb = sc.screen(fa()), sc.screen(fb())
            gap = max(gap, math.hypot(pa[0] - pb[0], pa[1] - pb[1]))
    pt = sc.screen(sc.point)[:2] if sc.point is not None else None
    thing = None
    if sc.thing is not None:
        thing = dict(sc.thing, at=sc.screen(sc.thing['c'])[:2])
    v = math.radians(sc.view)
    sh = getattr(sc, 'shift', None)
    moved = ((getattr(sc, 'moved', 0.0) * math.cos(v) if sh is None else sh) * sc.k, 0.0)
    return dict(a=sc.A.rig, b=sc.B.rig, boxes=boxes(sc), contact=pt, touching=touching, gap=gap, thing=thing, planned=sc.planned,
                speaker=getattr(sc, 'speaker', None), moved=moved, wide=getattr(sc, 'wide', None),
                hits=[(t0 + dt, nm) for dt, nm in sc.hits], phase=sc.phase, start=t0 + sc.start, end=t0 + sc.end,
                heads=tuple(P.rig.screen('headC') for P in sc.people()), order=getattr(sc, 'order', None), scene=sc)


def handshake(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, pumps=2):
    """Two people shake right hands: a reach with a little wind-up, the palms meet at t0 and the fingers close,
    `pumps` pumps, a held beat, the release, the arms swing home. See play() for the arguments and what it returns."""
    return play(ctx, 'handshake', x, y, height, t, t0, a, b, view, pumps=pumps)


FIST = _fpose('fist')
OPEN = _fpose('open')
FIST_AT = (.515, 0.02, .03)          # the front of a fist: its knuckles (hand lengths)


def _fast_in(x):
    """slow, then fast into the end: a hand that speeds up into a slap"""
    return C.clamp(x) ** 1.7


def _strike(sc, tau, fist, _plan=None, views=None):
    """a high five (open right hands slap above the shoulders) or a fist bump (right fists meet at the chest): the
    hand rises and cocks back, drives in and lands at t0, stays pressed two frames, bounces back, comes home. Of the
    places the high five's hands can meet (and its wind-up straight back or out to the side), the plan takes the
    first that passes the face checks frame by frame from the views 0 and ±35 and also from ±60 (where the two stand
    nearly in line with the lens and a slap at face height covered a face); when no place clears all five, the first
    that clears the three. views=(...) asks for a plan that clears exactly those views (a film's own camera)."""
    A, B = sc.A, sc.B
    ra, rb = A.reach(), B.reach()
    t_cock, stick = (-.15, .05) if fist else (-.17, .05)
    start = t_cock - (.62 if fist else .66) - .05
    rec, hang, home = stick + .14, stick + (.3 if fist else .38), stick + (.95 if fist else 1.1)
    sc.start, sc.end = start, home + .06
    sc.hits = [(0.0, 'bump' if fist else 'slap')]
    sc.snaps = [0.0, stick]
    _phase(sc, tau, [(start, 'rest'), (t_cock, 'wind-up'), (0.0, 'drive'), (stick, 'contact'), (rec, 'recoil'),
                     (hang, 'held back'), (sc.end, 'settle'), (0, 'rest')])
    stoop = {P.key: _stoop(P, Q) for P, Q in ((A, B), (B, A))}
    sh = {P.key: P.sh_y() + stoop[P.key] * (.1 * (P.B['thigh'] + P.B['shin']) + .04 * P.B['torso']) for P in (A, B)}

    def middle(d):
        """where the hands meet for two people d apart: (x, y)"""
        xc = -d / 2 + d * ra / (ra + rb)
        if fist:
            return xc, sum(sh[P.key] + .42 * P.B['upper'] for P in sc.people()) / 2
        yc = sum(sh[P.key] - .62 * P.B['upper'] for P in sc.people()) / 2
        for P in sc.people():                      # no higher than the shorter one reaches with a bent elbow
            hx = abs(xc - (-d / 2 if P is A else d / 2))
            yc = max(yc, sh[P.key] - math.sqrt(max((.9 * P.reach()) ** 2 - hx * hx - P.B['shW'] ** 2, 0.0)))
        return xc, yc
    lean_keys = [(start, 0.0, None), (t_cock, -3.0, F.smooth), (0.0, 4.5, _fast_in), (rec, 2.5, C.out_cubic), (home, 0.0, F.smooth)]
    down_keys = [(start, 0.0, None), (t_cock, 1.0, F.smooth), (hang, 1.0, None), (home, 0.0, F.smooth)]

    def geo(P, Q, Cc, out=0.0):
        L = P.hand_len()
        to = _unit(np.array((Q.x - P.x, 0.0, 0.0)))
        sz = P.reach() / 1.81
        wide = P.right() * out * sz                # a wind-up and a recoil out to the side, clear of the own face
        if fist:
            hd_, ht_, at = to, UP, FIST_AT
            back, bounce = Cc - to * .5 * sz + DOWN * .07 * sz, Cc - to * .17 * sz + UP * .02
            closed, prefer = FIST, 26.0
        else:
            hd_, ht_, at = UP, _thumb_side(UP, to, 1), (PALM_AT, 0.0, PALM_N)
            back, bounce = Cc - to * .52 * sz + UP * .06 * sz + wide, Cc - to * .24 * sz + UP * .1 * sz + .6 * wide
            closed, prefer = OPEN, 30.0
        wr = lambda q: _wrist_for(q, hd_, ht_, 1, L, at, P.hand_w())
        body = lambda tt: _stance(P, lean=_num(lean_keys, tt), nod=_look_at(P, Q) - (0 if fist else 4) * _bump(tt, start, rec),
                                  stoop=stoop[P.key] * _num(down_keys, tt))
        return hd_, ht_, wr, body, back, bounce, closed, prefer

    def attempt(c):
        (zc, off), dy, df, out = c
        d = df * (ra + rb)
        _place(sc, d, -off, off)
        xc, yc = middle(d)
        Cc = np.array((xc, zc, yc + dy))
        keys, bad = {}, 0.0
        for P, Q in ((A, B), (B, A)):
            hd_, ht_, wr, body, back, bounce, closed, prefer = geo(P, Q, Cc, out)
            K, sw, gap, ok = _ik_key(P, body(0.0), 'R', wr(Cc), prefer=prefer, also=[wr(bounce), wr(back)], hand=hd_)
            Kc, _, g1, ok1 = _ik_key(P, body(t_cock), 'R', wr(back), swivel=sw)
            Kr, _, g2, ok2 = _ik_key(P, body(rec), 'R', wr(bounce), swivel=sw)
            keys[P.key] = (K, sw, Kc, Kr)
            bad += (0 if ok else 1) + (0 if ok1 else .5) + (0 if ok2 else .5) + gap + g1 + g2
            if not fist and bad <= 0:                # the hand stays on the slap while the body moves on (to stick)
                ok3 = all(_ik_key(P, body(tt), 'R', wr(Cc), swivel=sw)[3] for tt in (stick / 2, stick))
                bad += 0 if ok3 else .5
        return dict(Cc=Cc, off=off, d=d, keys=keys, ok=bad <= 0, out=out), bad
    drops = (0.0, .12, -.12) if fist else (0.0, .14, .28, -.14)
    dfs = (.80, .72, .64) if fist else (.74, .66, .58, .5)
    outs = (0.0,) if fist else (0.0, .3)
    cands = [(c, dy, df, out) for df in dfs for dy in drops for c in _cands_z((A.B['shW'] - B.B['shW']) * .5) for out in outs]
    if fist:
        plan = _plan or _memo(sc, fist, lambda: _search(cands, attempt))
    else:
        # standing further to their own left takes the slap out of the line between the heads (for a wide view)
        cands += [((zc, off), dy, df, out) for off in (.75, .9, 1.05) for (zc, _), dy, df, out in cands if _ == 0.0]
        need, want = (tuple(views), ()) if views else (STRIKE_FACE_VIEWS[2:], STRIKE_FACE_VIEWS[:2])
        judge = lambda pl, vs: _face_runs(sc, 'high_five', dict(views=views), pl, start + .1, home, vs)
        plan = _plan or _memo(sc, (fist, views), lambda: _tiered(cands, attempt, judge, need, want))
    sc.planned = plan['ok']
    sc.wide, sc.plan = plan.get('wide'), plan
    _place(sc, plan['d'], -plan['off'], plan['off'])
    Cc = plan['Cc']
    sc.point = Cc
    for P, Q in ((A, B), (B, A)):
        hd_, ht_, wr, body, back, bounce, closed, prefer = geo(P, Q, Cc, plan.get('out', 0.0))
        K, sw, Kc, Kr = plan['keys'][P.key]
        P.pose = body(tau)
        if 0.0 <= tau <= stick:
            P.arms['R'] = {'at': wr(Cc), 'swivel': sw}
        else:
            # the hand comes up close to the body, the elbow folding first, then cocks back: raised straight from
            # the hip it swept forward and low like a reach for a handshake
            if tau < t_cock:
                P.arms['R'] = {'ang': _side_path(P, body(tau), 'R', wr(back), F.smooth(C.clamp((tau - start) / (t_cock - start))), sw, _fold(P))}
            elif tau <= rec:
                P.arms['R'] = {'ang': _track([(t_cock, Kc, None), (0.0, K, _fast_in), (stick, K, None), (rec, Kr, C.out_cubic)], tau)}
            elif tau <= hang:
                P.arms['R'] = {'at': wr(bounce), 'swivel': sw}
            else:
                P.arms['R'] = {'ang': _side_path(P, body(tau), 'R', wr(bounce), 1 - F.smooth(C.clamp((tau - hang) / (home - hang))), sw, _fold(P))}
        swing = _num([(start, 0.0, None), (t_cock, .5, F.smooth), (0.0, 1.0, _fast_in), (rec, .7, C.out_cubic), (home, 0.0, F.smooth)], tau)
        P.arms['L'] = {'ang': _ang_mix(REST_ARM, dict(flex=-16, abd=10, elbow=26, twist=0), swing)}
        shape_w = _ramp(tau, start + .05, t_cock - .05) * (1 - _ramp(tau, hang - .05, home - .25))
        aim = _ramp(tau, t_cock - .12, -.03) * (1 - _ramp(tau, rec, hang + .1))
        P.hand3['R'] = _hand3(_fmix(SOFT, closed, shape_w), hd_, ht_, aim)
        joy = _ramp(tau, start, t_cock)
        hit = _bump(tau, -.06, rec + .3)
        P.face = _face(_face('neutral', 'happy', .3 + .7 * joy * (1 - .5 * _ramp(tau, hang, home))), 'excited', hit * .8)
    pt = (lambda P: P.hands['R'].at(*FIST_AT)) if fist else (lambda P: _palm(P.hands['R']))
    sc.contacts = [('fists' if fist else 'palms', lambda: pt(A), lambda: pt(B), 0.0 <= tau <= stick)]
    sc.meets = [('fists' if fist else 'palms', ('a', 'R'), ('b', 'R'), 0.0 <= tau <= stick)]


STRIKE_FACE_VIEWS = (60.0, -60.0, 35.0, -35.0, 0.0)      # the views a high five's plan is judged from for the faces
WIDE_TRIES = 24            # how many places that clear the faces at 0 and ±35 a plan tries for ±60 before it settles


def _tiered(cands, attempt, judge, need, want, tries=WIDE_TRIES):
    """a plan from candidates in order: the first that both people can reach and whose faces pass from every view of
    `need` and of `want` (judge(plan, views) -> 0 when they pass); when none of the first `tries` that pass `need`
    passes `want` too, the first that passes `need`; else the least bad (the checks then report the pair)"""
    first, best = None, None
    for c in cands:
        plan, bad = attempt(c)
        if bad <= 0 and first is not None:         # the fallback is known: only a plan that clears `want` (seldom) is
            if not judge(plan, want) and not judge(plan, need):        # worth checking against `need` too
                return dict(plan, wide=True)
            tries -= 1
            if tries <= 0:
                break
            continue
        if bad <= 0:
            bad = .9 * judge(plan, need)
        if bad > 0:
            if best is None or bad < best[0]:
                best = (bad, plan)
            continue
        if not want or judge(plan, want) <= 0:
            return dict(plan, wide=True)
        first = dict(plan, wide=False)
    return first or best[1]


@_move('high_five')
def _high_five(sc, tau, _plan=None, views=None):
    """the right hands rise and cock back, slap above the shoulders at t0, bounce apart and come down"""
    _strike(sc, tau, False, _plan, views)


@_move('fist_bump')
def _fist_bump(sc, tau):
    """the right fists form and pull back, meet knuckles to knuckles at the chest at t0, bounce apart and drop"""
    _strike(sc, tau, True)


def high_five(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, views=None):
    """Two people slap right palms above their shoulders: the hand rises and cocks back (the wind-up), drives in,
    lands at t0, bounces back and comes home. The slap is no higher than the shorter one reaches. The plan keeps the
    arms off the faces from the views 0, ±35 and, where the pair allows, ±60 (the scene's 'wide'); views=(60,) or
    another camera range asks for a plan that clears those views. See play()."""
    return play(ctx, 'high_five', x, y, height, t, t0, a, b, view, views=views)


def fist_bump(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0):
    """Two people bump right fists at chest height: the fist forms and pulls back, drives in, the knuckles meet at
    t0, the fists bounce apart and drop. See play()."""
    return play(ctx, 'fist_bump', x, y, height, t, t0, a, b, view)


# ---------------------------------------------------------------------------------------------- a hand on a shoulder
SHOULDER_SPOTS = ((0, 0.0), (35, .06), (62, .14), (80, .26), (90, .4), (90, .62), (90, .86))   # (degrees out from the top, down the upper arm)


def _cap_start(P, S, E, r):
    """where the round start of a drawn upper arm is: the figure draws a hanging arm's top as a flat shoulder line
    (figure.SHOULDER_TOP half widths above the joint), a lifted arm's as a full round cap. S, E: shoulder and
    elbow in the world, r the arm's half width. Returns the centre of the round end."""
    S, E = np.asarray(S, float), np.asarray(E, float)
    bone = E - S
    n = float(np.linalg.norm(bone)) or 1.0
    lift = math.degrees(math.acos(C.clamp(float(np.dot(bone / n, DOWN)), -1, 1)))
    rest = 1 - F.smooth((lift - 30) / 45)
    return S + bone / n * r * (1 - F.SHOULDER_TOP) * rest


def _on_shoulder(B, S, spot, toward, E=None):
    """a place for a hand on B's left shoulder (S, the joint in the world): the point on the skin, the way out of
    the skin there, and the hand's direction and thumb side for a right hand laid on it. spot = (degrees round
    from the top toward B's outer side, how far down the upper arm as a share of it); toward: from the hand's owner
    to B (level). On top the hand lies along `toward` with its fingers over the back of the shoulder; on the side of
    the arm it turns to point up."""
    phi, down = spot
    out = -B.right()
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    m = _unit(UP * cp + out * sp)
    r = .5 * B.B['wUpper'] * F.BULK.get(F.outfit_of(B.st), 1.0)
    # the drawn shoulder is a flat line a little above the joint (figure.SHOULDER_TOP), round only at its outer side
    along = DOWN if E is None else _unit(np.asarray(E, float) - np.asarray(S, float))       # down the arm as it hangs
    pt = np.asarray(S, float) + along * down * B.B['upper'] + UP * F.SHOULDER_TOP * r * cp + out * r * (.2 + .8 * sp)
    want = _unit(toward * math.cos(math.radians(.55 * phi)) + UP * math.sin(math.radians(.55 * phi)))
    d = _unit(want - np.dot(want, m) * m)
    return pt, m, d, _thumb_side(d, -m, 1)


def _laid_fingers(key, hd, obj, cap=(58.0, 46.0, 26.0)):
    """the fingers of a hand laid on a body: each closes from flat until it rests on it (no further than `cap`, so
    a finger that finds nothing does not curl into a claw), the thumb lies beside the palm. Solved once per key."""
    if key not in _CACHE:
        h = HD.Hand(hd.W, hd.d, hd.t, hd.side, hd.L, hd.w, pose='open')
        h.close(obj, start={n: FLAT[0][n] for n in HD.ORDER}, palm_stop=True)
        f = {n: tuple(min(a, c) for a, c in zip(h.f[n], cap)) for n in HD.ORDER}
        _CACHE[key] = (f, (24.0, 44.0, 6.0, 8.0))
    return _CACHE[key]


@_move('shoulder')
def _shoulder(sc, tau, how='pat', pats=3, hold=1.3, _plan=None):
    """a's right hand comes up, lands on b's left shoulder at t0 and pats it (how='pat': `pats` pats, then rests a
    beat) or stays as a steady hand (how='steady', `hold` seconds, a small squeeze), lifts off and comes home; b
    gives a little under each pat and looks at a. The hand comes down onto the shoulder from above its outer side,
    and of the places it can lie the plan takes the first whose arm crosses neither face (TOL 'face_arm')."""
    A, B = sc.A, sc.B
    L = A.hand_len()
    ra = A.reach()
    pat = how == 'pat'
    per = .32
    lands = [i * per for i in range(pats)] if pat else [0.0]
    t_lift = lands[-1] + (.46 if pat else hold)
    t_up = -.2 if pat else -.3
    start = t_up - .6
    t_off = t_lift + .22
    home = t_off + .62
    sc.start, sc.end = start - .05, home + .06
    sc.hits = [(tl, 'pat' if pat else 'touch') for tl in lands]
    sc.snaps = [tl + dt for tl in lands for dt in (0.0, .04)] if pat else []
    _phase(sc, tau, [(sc.start, 'rest'), (t_up, 'reach'), (0.0, 'come down'), (lands[-1] + .05, 'pat' if pat else 'land'),
                     (t_lift, 'rest on it' if pat else 'steady hand'), (t_off, 'lift off'), (sc.end, 'settle'), (0, 'rest')])
    h = .2 * ra / 1.9

    def lift(tt):
        """how far off the shoulder the hand is: 1 lifted, 0 on it"""
        if tt <= t_up:
            return 1.0
        if tt < 0:
            u = (tt - t_up) / -t_up
            return 1 - (u ** 1.5 if pat else F.smooth(u))
        if tt >= t_lift:
            return F.smooth(C.clamp((tt - t_lift) / (t_off - t_lift)))
        if pat and tt < lands[-1]:
            v = (tt % per - .04) / (per - .08)
            return .6 * math.sin(math.pi * C.clamp(v)) ** 1.3
        return 0.0

    def press(tt):
        """b gives under the hand: a bump after each landing, then a little while the hand rests"""
        g = sum(_bump(tt, tl - .02, tl + .24) for tl in lands)
        return (1.0 if pat else .5) * g + .25 * _ramp(tt, lands[-1], lands[-1] + .2) * (1 - _ramp(tt, t_lift, t_off))

    Lb = B.B['thigh'] + B.B['shin']
    seen = lambda tt: _ramp(tt, start + .2, t_up + .1) * (1 - _ramp(tt, t_off, home))

    def body_b(tt):
        pr = press(tt)
        return _stance(B, lean=1.2 * pr, drop=STAND_DROP * Lb + .011 * Lb * pr, nod=_look_at(B, A) + 2.5 * pr, turn=-10 * seen(tt))

    def body_a(tt, lean_in):
        on = _ramp(tt, start, t_up) * (1 - _ramp(tt, t_lift, home - .1))
        return _stance(A, lean=lean_in * on - 1.5 * lift(tt) * on, nod=_look_at(A, B))
    to = np.array((1.0, 0.0, 0.0))

    def place(tt, spot):
        """the wrist's place and the hand's frame at tt"""
        base = dict(body_b(tt))
        base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
        rb_ = F.Rig(B.st, base, 1.0)
        pt, m, d_, t_ = _on_shoulder(B, B.world(rb_.J['shL']), spot, to, B.world(rb_.J['elbowL']))
        up = lift(tt) * h
        # lifted, the hand is above the shoulder's outer side and a little back toward a: never before b's face
        return _wrist_for(pt + m * up - to * .3 * up - B.right() * .3 * up, d_, t_, 1, L, w=A.hand_w()), pt, m, d_, t_

    def attempt(c):
        lean_in, spot, dist = c
        _place(sc, dist)
        avoid, _ = _vols_of(B, body_b(0.0), ('torso', 'head'))
        w0, _, _, d0_, _ = place(0.0, spot)
        K, sw, gap, ok = _ik_key(A, body_a(0.0, lean_in), 'R', w0, prefer=30.0, avoid=avoid, clear=.04, also=[place(t_up, spot)[0]], hand=d0_)
        Ku, _, g1, ok1 = _ik_key(A, body_a(t_up, lean_in), 'R', place(t_up, spot)[0], swivel=sw)
        Ko, _, g2, ok2 = _ik_key(A, body_a(t_off, lean_in), 'R', place(t_off, spot)[0], swivel=sw)
        bad = (0 if ok else 1) + (0 if ok1 else .5) + (0 if ok2 else .5) + gap + g1 + g2
        plan = dict(dist=dist, spot=spot, lean=lean_in, sw=sw, ok=bad <= 0)
        if bad <= 0:                                     # reachable: does the arm cross a face on its way?
            bad += .9 * _face_cost(sc, 'shoulder', dict(how=how, pats=pats, hold=hold), plan,
                                   (t_up - .3, t_up - .15, t_up, .66 * t_up, .33 * t_up, 0.0, (t_lift + t_off) / 2, t_off + .05, t_off + .2,
                                    t_off + .35))
        return plan, bad
    deep = max(r[2] + abs(r[3]) for r in A.st['torso']) + max(r[2] + abs(r[3]) for r in B.st['torso'])
    dists = sorted({max(ra * f, deep + .25) for f in (.95, .85, .75, .65)}, reverse=True)
    # a's own lean first (a little, then further in), then lower places on b's arm
    cands = [(ln, sp, dd) for sp in SHOULDER_SPOTS[:2] for ln in (4.0, 10.0, 16.0) for dd in dists]
    cands += [(ln, sp, dd) for sp in SHOULDER_SPOTS[2:] for ln in (6.0, 16.0) for dd in dists[-2:]]
    plan = _plan or _memo(sc, (how, pats, hold), lambda: _search(cands, attempt))
    sc.planned = plan['ok']
    _place(sc, plan['dist'])
    spot, sw = plan['spot'], plan['sw']
    body_a0 = body_a
    body_a = lambda tt: body_a0(tt, plan['lean'])
    B.pose, A.pose = body_b(tau), body_a(tau)
    wr, pt, m, d_, t_ = place(tau, spot)
    sc.point = pt
    if tau < t_up:
        A.arms['R'] = {'ang': _side_path(A, body_a(tau), 'R', place(t_up, spot)[0], F.smooth(C.clamp((tau - start) / (t_up - start))), sw, .5)}
    elif tau <= t_off:
        A.arms['R'] = {'at': wr, 'swivel': sw}
    else:
        A.arms['R'] = {'ang': _side_path(A, body_a(tau), 'R', place(t_off, spot)[0], 1 - F.smooth(C.clamp((tau - t_off) / (home - t_off))), sw, .5)}
    on_a = _ramp(tau, start, t_up) * (1 - _ramp(tau, t_off, home))
    A.arms['L'] = {'ang': _ang_mix(REST_ARM, dict(flex=-6, abd=8, elbow=16, twist=0), on_a)}
    # the fingers: laid on the shoulder as they are at rest on it, opening a little as the hand lifts
    vols, rb = _vols_of(B, body_b(0.0), ())
    S0, El = B.world(rb.J['shL']), B.world(rb.J['elbowL'])
    p0, m0, d0, t0_ = _on_shoulder(B, S0, spot, to, El)
    hd0 = HD.Hand(_wrist_for(p0, d0, t0_, 1, L, w=A.hand_w()), d0, t0_, 1, L, A.hand_w())
    shapes = [_Moved(B, HD.Slab(s.cf, s.cs, s.a, s.b, s.y0, s.y1)) for s in WD.body_vols(rb)['torso']]
    arm = HD.Cone(_cap_start(B, S0, El, .5 * B.B['wUpper']), El, .5 * B.B['wUpper'], .5 * B.B['wElbow'])
    laid = _laid_fingers(('laid', A.uid, B.uid, spot, round(plan['dist'], 3)), hd0, HD.Union(arm, *shapes))
    grip = 0.0 if pat else .5 * _bump(tau, .25, .95)
    fp = _fmix(laid, (FIST[0], laid[1]), .12 * grip)
    fp = _fmix(fp, FLAT, .55 * lift(tau))
    w_hand = _ramp(tau, start + .1, t_up - .05) * (1 - _ramp(tau, t_off, t_off + .26))
    fp = _fmix(SOFT, fp, w_hand)
    A.hand3['R'] = _hand3(fp, d_, t_, w_hand)
    warm = _ramp(tau, start, t_up)
    A.face = _face('neutral', 'happy', .35 + .5 * warm * (1 - .4 * _ramp(tau, t_off, home)))
    B.face = _face(_face('neutral', 'happy', .2 + .7 * _ramp(tau, -.05, .5) * (1 - .4 * _ramp(tau, t_off, home))), None, 0.0,
                   lookX=.5 * seen(tau))
    touching = tau >= 0 and tau <= t_lift and lift(tau) < 1e-6
    sc.contacts = [('hand on shoulder', lambda: _palm(A.hands['R']), lambda: _on_shoulder(B, B.J('shL'), spot, to, B.J('elbowL'))[0], touching)]
    sc.spot = spot


def shoulder(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, how='pat', pats=3, hold=1.3):
    """a lays the right hand on b's left shoulder: it comes up, lands at t0, then pats (how='pat', `pats` pats and a
    rest) or stays as a steady hand (how='steady', `hold` seconds), lifts off and comes home; b gives a little under
    it. When b's shoulder is out of a's reach the hand goes lower, on b's arm. See play()."""
    return play(ctx, 'shoulder', x, y, height, t, t0, a, b, view, how=how, pats=pats, hold=hold)


# ---------------------------------------------------------------------------------------------- a hug
# where a hugging arm's hand can lie on the other person, best first: ('trunk', down the trunk as a share of it,
# degrees round from the front, degrees the hand is tipped up) or ('sh', degrees out from the top of the shoulder)
HUG_OVER = (('trunk', .17, 156, -35), ('trunk', .17, 156, -62), ('trunk', .17, 140, -35), ('trunk', .17, 140, -62),
            ('sh', 0), ('sh', 30), ('sh', 55))
HUG_ROUND = ((156, 25), (156, 0), (138, 25), (138, 0), (120, 20), (120, -10), (102, 15), (102, -15), (86, 10), (86, -20),
             (70, 10), (70, -20), (56, 0), (56, -30))
HUG_GIVE = .04             # how far two trunks press into each other in a hug (head units)


def _trunk_row(Q, u):
    """Q's trunk at height u (0 the shoulders, 1 the hips; above the shoulders, the shoulders' own): half width,
    half depth, how far forward its middle is"""
    rows = Q.st['torso']
    u = C.clamp(u, rows[1][0], rows[-1][0])
    for r0, r1 in zip(rows[1:], rows[2:]):
        if u <= r1[0]:
            k = (u - r0[0]) / max(r1[0] - r0[0], 1e-9)
            return tuple(_mix(r0[i], r1[i], k) for i in (1, 2, 3))
    return tuple(rows[-1][1:])


def _on_trunk(Q, rig, u, phi, side, out=0.0):
    """a place on Q's trunk (world): at height u (0 the shoulders, 1 the hips, less than 0 above the shoulders), phi
    degrees round from the front by the side `side` (+1 Q's right) and on to the back (180), `out` head units off the
    skin. Returns (the point, the way out of the skin there, the direction round toward the back, the way up the
    spine): the trunk leans, and all four lean with it."""
    W_, D_, F_ = _trunk_row(Q, u)
    y = rig.hipC[2] - Q.B['torso'] * (1 - u)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    m = _unit(np.array((cp / D_, side * sp / W_, 0.0)))
    tan = _unit(np.array((-D_ * sp, side * W_ * cp, 0.0)))
    turn = lambda v: np.array(F.lean_rot(tuple(v), (0.0, 0.0, 0.0), rig.lean))
    pt = np.array(F.lean_rot((F_ + D_ * cp + m[0] * out, side * W_ * sp + m[1] * out, y), rig.hipC, rig.lean))
    return Q.world(pt), Q.wdir(turn(m)), Q.wdir(turn(tan)), Q.wdir(turn(UP))


def _hug_place(P, Q, rq, nm, tgt, s, sp=None):
    """arm nm of P on its way round Q, s = 0 (open, beside Q) to 1 (the hand laid on Q): the wrist's place, the
    hand's direction and thumb side, the point on Q's skin under the palm and the way out of the skin (world).
    rq: Q's rig as Q stands now; sp: P's shoulder (world). A hand that goes over the shoulder comes from above it,
    one that goes round the waist slides round the side, both off the skin until they land; on the way the hand
    goes on from its arm along the skin, never into it."""
    sh = 1 if nm == 'R' else -1
    side = -sh                                           # the two face each other: a right arm goes round the other's left side
    toward = Q.fwd() * -1.0
    if tgt[0] == 'sh':
        phi = math.radians(tgt[1])
        S = Q.world(rq.J['sh' + ('R' if side > 0 else 'L')])
        m = _unit(UP * math.cos(phi) + Q.right() * side * math.sin(phi))
        r = .5 * Q.B['wUpper'] * F.BULK.get(F.outfit_of(Q.st), 1.0)      # the other's arm is lifted: its shoulder is a round cap
        want = _unit(toward * math.cos(.35) + DOWN * math.sin(.35))
        d = _unit(want - np.dot(want, m) * m)
        h = .3 * (1 - s)
        # open: above the shoulder, out past it (clear of the head) and well short of it, so the arm is still bent
        pt = S + m * (r + h) - toward * 2.2 * h + Q.right() * side * 1.5 * h
    else:
        _, u, phi, tilt = tgt
        if u < .35:                                      # over the shoulder: above it until the hand is behind it
            top = -(.5 * Q.B['wUpper'] * F.BULK.get(F.outfit_of(Q.st), 1.0) + .13) / Q.B['torso']
            pt, m, tan, up = _on_trunk(Q, rq, _mix(top, u, s * s), _mix(max(phi - 75.0, 62.0), phi, s), side, .5 * (1 - s) ** 1.2)
        else:
            pt, m, tan, up = _on_trunk(Q, rq, u, _mix(C.clamp(phi - 45.0, 48.0, 82.0), phi, s), side, .5 * (1 - s) ** 1.5)
        a = math.radians(tilt)
        d = _unit(tan * math.cos(a) + up * math.sin(a))
        if sp is not None and s < 1:
            reach = _unit(pt - np.asarray(sp, float))
            along = reach - np.dot(reach, m) * m
            if float(np.linalg.norm(along)) > .25:
                d = _unit(_mix(_unit(along), d, F.smooth(C.clamp((s - .5) / .5))))
                d = _unit(d - np.dot(d, m) * m)
    t = _thumb_side(d, -m, sh)
    return _wrist_for(pt, d, t, sh, P.hand_len(), w=P.hand_w()), d, t, pt, m


def _facing(v, V):
    """points on the side of a body volume that faces V (world)"""
    if isinstance(v, _WSlab):
        return v.points(V, 7)
    c, vv = np.array(v.a), np.array(V)
    sd = HD._cross(vv, DOWN)
    return [tuple(c + _unit(vv + sd * i + DOWN * j) * v.r) for i in (-1.2, -.5, 0.0, .5, 1.2) for j in (-1.2, -.5, 0.0, .5, 1.2)]


def _pressed(A, B, poses, own=None):
    """how deep the trunks and heads of the two are in each other as they stand (less than 0: clear). own: their
    volumes in their own frames {key: _own_vols(..)[0]}, for a caller that only moves them about"""
    worst = -9.0
    vols = {P.key: _in_world(P, own[P.key] if own else _own_vols(P, poses[P.key])[0]) for P in (A, B)}
    for P, Q in ((A, B), (B, A)):
        V = tuple(_unit(np.array((Q.x - P.x, Q.z - P.z, 0.0))))
        pts = np.array([q for v in vols[P.key] for q in _facing(v, V)])
        worst = max(worst, max(float(_inside_all(w, pts).max()) for w in vols[Q.key]))
    return worst


HUG_TURN = 14.0            # degrees each turns the head toward the side it passes the other's on
HUG_FACE_AT = (-.7, -.3, .3, 1.4)    # the moments of a hug its plan is judged at for the faces: the arms going round, the squeeze
HUG_FACE_VIEWS = {1: (0.0, -35.0, -60.0), -1: (35.0, 60.0)}     # the views a plan is judged from, by the side the heads pass


SHOULDER_FACE_VIEWS = (0.0, 35.0, -35.0)


def _face_cost(sc, kind, kw, plan, times, views=SHOULDER_FACE_VIEWS, early=False):
    """0 when the move `kind` planned as `plan` keeps every arm off both faces (TOL 'face_arm') from each of `views`
    at each of `times`, else how far over it goes (0..1): the plans weigh it among the places a hand can go.
    early=True stops at the first moment over (the cost is then at least what it returns)"""
    worst = 0.0
    who = lambda P: P.uid if isinstance(P.uid, str) else P.st
    for view in views:
        for tt in times:
            s2 = Scene(who(sc.A), who(sc.B), view)
            s2.kind = kind
            MOVES[kind](s2, tt, _plan=plan, **kw)
            s2.solve(1.0)
            arm, best = face_facts(s2)
            worst = max(worst, (arm - TOL['face_arm']) / TOL['face_arm'])
            if early and worst > 0:
                return C.clamp(worst)
    return C.clamp(worst)


def _face_runs(sc, kind, kw, plan, t0, t1, views, fps=FPS):
    """0 when the move `kind` planned as `plan` passes the face checks from each of `views` at every frame from t0
    to t1 (an arm over a face for FACE_PASS frames in a row at most, the better face TOL 'face' in sight), else how
    far it falls short (0..1); stops at the first view that fails. Frame by frame, as the check runs, so a sweep
    the check allows is allowed here too"""
    who = lambda P: P.uid if isinstance(P.uid, str) else P.st
    for every, most in ((3, 1), (1, FACE_PASS)):         # a quick look every third frame first, then every frame
        for view in views:
            run = 0
            for i in range(int(math.floor(t0 * fps)), int(math.ceil(t1 * fps)) + 1, every):
                s2 = Scene(who(sc.A), who(sc.B), view)
                s2.kind = kind
                MOVES[kind](s2, i / fps, _plan=plan, **kw)
                s2.solve(1.0)
                arm, best = face_facts(s2)
                run = run + 1 if arm > TOL['face_arm'] + 1e-9 else 0
                short = 0.0 if best is None else (TOL['face'] - best) / TOL['face']
                if run > most or short > 0:
                    return C.clamp(max((arm - TOL['face_arm']) / TOL['face_arm'], short, .05))
    return 0.0


def _hug_face_cost(sc, hold, side, plan):
    """0 when a hug planned as `plan` keeps the arms off the faces and one face readable (TOL 'face_arm', 'face')
    from every view of HUG_FACE_VIEWS[side] at the HUG_FACE_AT moments, else how far it falls short (0..1)"""
    worst = 0.0
    who = lambda P: P.uid if isinstance(P.uid, str) else P.st
    for view in HUG_FACE_VIEWS[side]:
        for tt in HUG_FACE_AT:
            s2 = Scene(who(sc.A), who(sc.B), view)
            s2.kind = sc.kind
            _hug(s2, tt, hold, side, _plan=plan)
            s2.solve(1.0)
            arm, best = face_facts(s2)
            worst = max(worst, (arm - TOL['face_arm']) / TOL['face_arm'], 0.0 if best is None else (TOL['face'] - best) / TOL['face'])
    return C.clamp(worst)


@_move('hug')
def _hug(sc, tau, hold=.9, heads=None, _plan=None):
    """the arms open, both step in, the arms go round each other and the hands land on the backs at t0, a squeeze,
    a held beat (`hold` seconds), the arms let go, both step back and the arms come home. Each stands a little to
    one side, so the heads pass: to their own left (heads=1), or to their own right (heads=-1); by default the side
    that keeps the face the lens sees clear of the other's head (their right when the view is past 12 degrees).
    The taller one's arms go over the other's shoulders (a's, of two of one height), the other's round the waist;
    of the places the hands can lie, the plan takes the first that keeps the arms off the faces and one face
    readable (TOL 'face_arm' and 'face')."""
    A, B = sc.A, sc.B
    side = heads if heads in (1, -1) else (-1 if sc.view > 12 else 1)
    t_in, t_s0 = -.5, -1.2
    t_a0, t_a1 = t_s0 - .25, t_s0 + .45            # the arms open first, then the step brings them round the other
    t_rel = .3 + hold
    t_open = t_rel + .42
    t_b0, t_b1 = t_open, t_open + .7
    home = t_open + .78
    sc.start, sc.end = t_a0 - .05, max(home, t_b1) + .06
    sc.hits = [(0.0, 'embrace'), (.22, 'squeeze')]
    _phase(sc, tau, [(sc.start, 'rest'), (t_s0 + .1, 'arms open'), (t_in, 'step in'), (0.0, 'arms go round'), (.3, 'squeeze'), (t_rel, 'hold'),
                     (t_open, 'let go'), (sc.end, 'step back'), (0, 'rest')])
    tall = F.stature(A.st) - F.stature(B.st)
    stoop = {P.key: _stoop(P, Q) for P, Q in ((A, B), (B, A))}
    step = {P.key: .22 * (P.B['thigh'] + P.B['shin']) for P in (A, B)}
    dirn = {'a': 1.0, 'b': -1.0}
    short = {P.key: C.clamp((F.stature(Q.st) - F.stature(P.st) - .3) / 1.0) for P, Q in ((A, B), (B, A))}

    def squeeze(tt):
        return _ramp(tt, 0.0, .26) * (1 - _ramp(tt, t_rel - .08, t_rel + .2)) + .5 * _bump(tt, .02, .6)

    def body(P, tt, lean_c):
        """P's pose at tt and how far P stands back from the place of the hug"""
        Q = sc.other(P)
        near = _ramp(tt, t_s0, t_in) * (1 - _ramp(tt, t_b0, t_b1))
        low = stoop[P.key] * _ramp(tt, t_in, t_in + .34) * (1 - _ramp(tt, t_b0 - .34, t_b0))
        lean = lean_c * near + 1.4 * squeeze(tt)
        if t_s0 < tt < t_in:
            p, x = _step(P, (tt - t_s0) / (t_in - t_s0), step[P.key], 'R', lean)
            back = step[P.key] - x
        elif t_b0 < tt < t_b1:
            p, x = _step(P, (tt - t_b0) / (t_b1 - t_b0), -step[P.key], 'L', lean)
            back = -x
        else:
            p = _stance(P, lean=lean, stoop=low)
            back = 0.0 if t_in <= tt <= t_b0 else step[P.key]
        p['nod'] = _look_at(P, Q) * (1 - .6 * near) + 5.0 * near + 2.0 * squeeze(tt)
        p['turn'] = -HUG_TURN * side * near * (1 + 1.5 * short[P.key])     # each looks past the other, the shorter one more
        return p, back

    def stand(P, tt, plan):
        """P set in the world at tt; returns the pose"""
        p, back = body(P, tt, plan['lean'])
        P.x = dirn[P.key] * (-plan['d'] / 2 - back)
        P.z = -dirn[P.key] * plan['off'] * plan.get('side', 1)
        P.heading = 0.0 if P is A else 180.0
        return p

    def attempt(c):
        scheme, off, lean = c
        plan = dict(off=off, lean=lean, d=2.0, side=side)
        lo, hi = .2, 3.4
        for _ in range(9):                               # the nearest they can stand: chest to chest, the heads side by side
            plan['d'] = (lo + hi) / 2
            poses = {P.key: stand(P, .26, plan) for P in (A, B)}
            if _pressed(A, B, poses) > HUG_GIVE:
                lo = plan['d']
            else:
                hi = plan['d']
        plan['d'] = hi
        # the shoes must not run into each other: when the chests would meet nearer than the toes allow, the two
        # stand toe to toe and lean in further instead
        toes = sum(abs(_joint_at(P, poses[P.key], 'toeR')[0] - P.x) + .45 * P.B['shoeH'] for P in (A, B)) + .04
        if plan['d'] < toes:
            plan['d'] = toes
            lo, hi = lean, lean + 16.0
            for _ in range(7):
                plan['lean'] = (lo + hi) / 2
                if _pressed(A, B, {P.key: stand(P, .26, plan) for P in (A, B)}) > HUG_GIVE:
                    hi = plan['lean']
                else:
                    lo = plan['lean']
            plan['lean'] = lo
        poses = {P.key: stand(P, 0.0, plan) for P in (A, B)}
        arms, bad = {}, 0.0
        for P, Q in ((A, B), (B, A)):
            avoid, rq = _vols_of(Q, poses[Q.key])
            for nm in 'RL':
                if scheme == 'tall':
                    over = (tall >= 0) == (P is A)
                elif scheme == 'low':
                    over = False
                elif scheme == 'mixed':                  # the taller one's far arm over, the arm on the lens side under
                    over = (tall >= 0) == (P is A) and nm == ('L' if P is A else 'R')
                else:
                    over = nm == ('L' if side > 0 else 'R')
                if over:
                    spots = HUG_OVER
                else:
                    u = C.clamp((_joint_at(P, poses[P.key], 'sh' + nm)[2] + .4 - _joint_at(Q, poses[Q.key], 'shR')[2]) / Q.B['torso'], .4, .72)
                    spots = tuple(('trunk', u, ph, tl) for ph, tl in HUG_ROUND)
                got = None
                for tgt in spots:
                    wr, d_, t_, pt, m = _hug_place(P, Q, rq, nm, tgt, 1.0)
                    sp = _joint_at(P, poses[P.key], 'sh' + nm)
                    also = [_hug_place(P, Q, rq, nm, tgt, s_, sp)[0] for s_ in (0.0, .5)]
                    K, sw, gap, ok = _ik_key(P, poses[P.key], nm, wr, prefer=40.0, avoid=avoid, clear=.05, hand=d_, also=also)
                    if ok:
                        got = dict(tgt=tgt, sw=sw)
                        break
                    if got is None:
                        got = dict(tgt=tgt, sw=sw, miss=True)
                if got.get('miss'):
                    bad += 1
                arms[P.key + nm] = got
        plan.update(arms=arms, ok=bad <= 0, scheme=scheme)
        if bad <= 0:                                     # reachable: how readable it leaves the faces
            bad += .9 * _hug_face_cost(sc, hold, side, plan)
        return plan, bad
    # the taller one's arms go over, the other's under: the four arms then lie in two clean layers. Only when that is
    # out of reach is the crossed hug tried (each one's left arm over, right arm under), whose arms interlock
    cands = [('tall', off, lean) for lean in (6.0, 2.5, 10.0) for off in (.12, .3, 0.0)]
    cands += [('same', off, lean) for lean in (6.0, 10.0) for off in (.3, .2)]
    # when the arms over the shoulders cross the shorter one's face: the arm on the lens side goes round under the
    # shoulders, then every arm does
    cands += [('mixed', off, lean) for lean in (6.0, 10.0) for off in (.12, .3)]
    cands += [('low', off, lean) for lean in (6.0, 10.0) for off in (.12, .3)]
    plan = _plan or _memo(sc, (round(hold, 3), side), lambda: _search(cands, attempt))
    sc.planned = plan['ok']
    poses = {P.key: stand(P, tau, plan) for P in (A, B)}
    rigs = {P.key: _vols_of(P, poses[P.key], ())[1] for P in (A, B)}
    s = _ramp(tau, t_in, 0.0) * (1 - _ramp(tau, t_rel, t_open))
    aim = _ramp(tau, t_a0 + .1, t_a1) * (1 - _ramp(tau, t_open, t_open + .3))
    on = 0.0 <= tau <= t_rel
    sc.contacts = []
    for P, Q in ((A, B), (B, A)):
        for nm in 'RL':
            arm = plan['arms'][P.key + nm]
            tgt, sw = arm['tgt'], arm['sw']
            wr, d_, t_, pt, m = _hug_place(P, Q, rigs[Q.key], nm, tgt, s, _joint_at(P, poses[P.key], 'sh' + nm))
            if t_in <= tau <= t_open:
                P.arms[nm] = {'at': wr, 'swivel': sw}
            else:
                # the open arm's place is beside the other where the hug will be; until both are there it keeps
                # its place before its owner
                pose_h = stand(P, t_in if tau < t_in else t_open, plan)
                rq_h = _vols_of(Q, stand(Q, t_in if tau < t_in else t_open, plan), ())[1]
                w0 = _hug_place(P, Q, rq_h, nm, tgt, 0.0, _joint_at(P, pose_h, 'sh' + nm))[0]
                x_h = P.x
                poses = {R.key: stand(R, tau, plan) for R in (A, B)}
                w0 = w0 + np.array((P.x - x_h, 0.0, 0.0))
                u = F.smooth(C.clamp((tau - t_a0) / (t_a1 - t_a0))) if tau < t_in else 1 - F.smooth(C.clamp((tau - t_open) / (home - t_open)))
                P.arms[nm] = {'ang': _side_path(P, poses[P.key], nm, w0, u, sw, _fold(P))}
            ck = ('hug', A.uid, B.uid, P.key + nm, tgt, round(plan['d'], 3))
            if ck not in _CACHE:                         # the fingers as they lie on the other, found once
                p0 = {R.key: stand(R, 0.0, plan) for R in (A, B)}
                rq0 = _vols_of(Q, p0[Q.key], ())[1]
                w1, d1, t1, _, _ = _hug_place(P, Q, rq0, nm, tgt, 1.0)
                sh = 1 if nm == 'R' else -1
                hd0 = HD.Hand(w1, d1, t1, sh, P.hand_len(), P.hand_w())
                shapes = [_Moved(Q, HD.Slab(v.cf, v.cs, v.a, v.b, v.y0, v.y1)) for v in WD.body_vols(rq0)['torso']]
                if tgt[0] == 'sh':
                    S0 = Q.world(rq0.J['sh' + ('L' if sh > 0 else 'R')])
                    shapes.append(HD.Capsule(S0, S0 + DOWN * .3 * Q.B['upper'], .5 * Q.B['wUpper'] * F.BULK.get(F.outfit_of(Q.st), 1.0)))
                _laid_fingers(ck, hd0, HD.Union(*shapes))
                poses = {R.key: stand(R, tau, plan) for R in (A, B)}
            laid = _CACHE[ck]
            fp = _fmix(FLAT, _fmix(laid, (FIST[0], laid[1]), .07 * squeeze(tau)), F.smooth(C.clamp((s - .55) / .45)))
            P.hand3[nm] = _hand3(_fmix(SOFT, fp, aim), d_, t_, aim)
            name = "%s's %s hand on %s" % (P.key, 'right' if nm == 'R' else 'left', Q.key)
            sc.contacts.append((name, (lambda P=P, nm=nm: _palm(P.hands[nm])),
                                (lambda P=P, Q=Q, nm=nm, tgt=tgt: _hug_place(P, Q, _vols_of(Q, Q.pose, ())[1], nm, tgt, 1.0)[3]), on))
    for P in (A, B):
        P.pose = stand(P, tau, plan)                     # last: the feet that are planted now
        warm = _ramp(tau, t_s0, t_in)
        shut = _ramp(tau, -.12, .2) * (1 - _ramp(tau, t_rel - .05, t_rel + .25))
        P.face = _face(_face('neutral', 'happy', .3 + .7 * warm * (1 - .4 * _ramp(tau, t_b0, t_b1))), 'enjoy', shut)
    ys = [_joint_at(P, P.pose, 'shR')[2] for P in (A, B)]
    sc.point = np.array(((A.x + B.x) / 2, 0.0, max(ys) + .25))
    sc.scheme = plan['scheme']


def hug(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, hold=.9, heads=None):
    """Two people hug: the arms open, both step in, the arms go round each other and the hands land at t0, a
    squeeze, `hold` seconds held, the arms let go and both step back. The taller one's arms go over the other's
    shoulders (a's, of two of one height), the other's round the waist. A hand that cannot reach the back lies on
    the side or on the shoulder. The heads pass on the side that keeps the seen face clear (heads=1 each to their
    own left, -1 to their right, None by the view: keep one value through a camera move that crosses view 12).
    See play()."""
    return play(ctx, 'hug', x, y, height, t, t0, a, b, view, hold=hold, heads=heads)


# ---------------------------------------------------------------------------------------------- a thing handed over
UNDER_AT = (.64, 0.0, PALM_N)     # the place under the fingers that carries a thing held by its end (hand lengths)
GRIP_IN, GRIP_SIDE = .17, .3      # that place is this far in from the thing's end (hand lengths), this share of its half depth to the thumb's side


def _parcel(ctx, info):
    """the thing handed over when the film gives none: a plain parcel, a flat box with a band round it"""
    s = look.S()
    f0, f1, s0, s1, y0, y1 = info['box']
    WD.box(ctx, info['cam'], f0, f1, s0, s1, y0, y1, s.col('accent'))
    m, b, e = (f0 + f1) / 2, .08 * (f1 - f0), .003
    WD.box(ctx, info['cam'], m - b, m + b, s0 - e, s1 + e, y0 - e, y1 + e, s.col('secondary'))


def _under_frame(L, half, dir_x, side):
    """a hand that holds a flat thing by its end, the fingers under it and the thumb on top: its direction, its
    thumb side and where the fingers (UNDER_AT) touch the thing's underside, about the thing's centre. dir_x: +1 a
    hand that points along +X (the giver's), -1 the taker's; side: +1 a right hand, -1 a left. Only the fingers go
    under, so two hands on the two ends of a thing 1.3 hands long do not meet."""
    hx, hz, hy = half
    d_ = np.array((dir_x * 1.0, 0.0, 0.0))
    t_ = _thumb_side(d_, UP, side)
    return d_, t_, np.array((dir_x * (-hx + GRIP_IN * L), t_[1] * GRIP_SIDE * hz, hy))


def _under_grip(L, w, half, dir_x, side):
    """the finger pose of a hand under the end of a flat thing, its thumb over the top, solved once (see
    _under_frame); half = the thing's half sizes (along, across, up) in head units"""
    key = ('under', round(L, 4), round(w, 3), tuple(round(x, 4) for x in half), dir_x, side)
    if key not in _CACHE:
        hx, hz, hy = half
        d_, t_, palm = _under_frame(L, half, dir_x, side)
        side_z = t_[1]
        h = HD.Hand(_wrist_for(palm, d_, t_, side, L, UNDER_AT), d_, t_, side, L, w, pose='open')
        box = HD.Box((0.0, 0.0, 0.0), ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)), (hx, hz, hy), .012)
        h.close(box, start={n: FLAT[0][n] for n in HD.ORDER}, palm_stop=True)
        f = {n: tuple(min(a, c) for a, c in zip(h.f[n], (14.0, 12.0, 8.0))) for n in HD.ORDER}
        h.close_thumb(box, target=palm + np.array((-dir_x * .02 * L, side_z * .12 * L, -2 * hy)))
        _CACHE[key] = (f, tuple(h.th))
    return _CACHE[key]


@_move('hand_over')
def _hand_over(sc, tau, thing=None, size=(1.3, .8, .22), hand='L'):
    """a holds a flat thing by its end (fingers under, thumb on top), pulls it back a little and offers it; b's hand
    (hand='L', the one straight across from a's, or 'R') comes up under its other end and touches it at t0; a beat
    where both hold it; a's thumb lets go and the hand drops away; b takes it to the body. thing(ctx, info) draws it (default a parcel); size =
    its length, depth and height in hand lengths."""
    nb = hand
    sb = 1 if nb == 'R' else -1
    A, B = sc.A, sc.B
    La, Lb = A.hand_len(), B.hand_len()
    half = (.5 * size[0] * La, .5 * size[1] * La, .5 * size[2] * La)
    hx, hz, hy = half
    ra, rb = A.reach(), B.reach()
    d = .6 * (ra + rb) + 2 * hx + (UNDER_AT[0] - GRIP_IN) * (La + Lb)
    t_out, t_offer = -.86, -.34
    b_start, b_pre = -.68, -.12
    rel, a_drop, a_away, a_home = .42, .52, .74, 1.38
    b_pull, b_carry = .62, 1.32
    start = -1.06
    sc.start, sc.end = start - .04, 1.46
    sc.hits = [(0.0, 'take'), (a_drop, 'let go')]
    _phase(sc, tau, [(sc.start, 'carry'), (t_out, 'pull back'), (t_offer, 'offer'), (0.0, 'reach'), (rel, 'both hold'),
                     (b_pull, 'let go'), (b_carry, 'take'), (sc.end, 'settle'), (0, 'carry')])
    stoop = {P.key: _stoop(P, Q) for P, Q in ((A, B), (B, A))}
    fa_, fb_ = _under_frame(La, half, 1, 1), _under_frame(Lb, half, -1, sb)
    frames = {'a': fa_[:2], 'b': fb_[:2]}
    grip_at = {'a': fa_[2], 'b': fb_[2]}
    arm = {'a': 'R', 'b': nb}
    sd = {'a': 1, 'b': sb}
    wrist = lambda P, Cc: _wrist_for(Cc + grip_at[P.key], frames[P.key][0], frames[P.key][1], sd[P.key], P.hand_len(), UNDER_AT)
    under_pt = lambda P: P.hands[arm[P.key]].at(*UNDER_AT)
    give_w = lambda tt: _ramp(tt, t_out, t_offer) * (1 - _ramp(tt, a_drop, a_home - .2))
    take_w = lambda tt: _ramp(tt, b_start, b_pre) * (1 - _ramp(tt, b_pull, b_carry))

    def body(P, Q, tt):
        w = give_w(tt) if P is A else take_w(tt)
        down = _ramp(tt, -.3, .1) * (1 - _ramp(tt, a_away, a_home)) if P is A else .5 * _ramp(tt, b_start, 0.0) + .5 * _ramp(tt, b_pull, b_carry)
        return _stance(P, lean=5.0 * w, nod=_look_at(P, Q) * (1 - .6 * down) + 9 * down, stoop=stoop[P.key] * w)

    def carry_at(P):
        """the thing's centre when P carries it at the body"""
        sgn = 1.0 if P is A else -1.0
        S = _joint_at(P, _stance(P), 'sh' + arm[P.key])
        front = max(r[2] + r[3] for r in P.st['torso'][2:])              # the belly's front
        wr = np.array((P.x + sgn * (front + .16), S[1], S[2] + .95 * P.B['upper']))
        Lp = P.hand_len()
        d_, t_ = frames[P.key]
        return wr + d_ * UNDER_AT[0] * Lp + UP * PALM_N * Lp - grip_at[P.key]

    def attempt(c):
        (zc, off), dy = c
        _place(sc, d, -off, off)
        ysh = [_joint_at(P, body(P, Q, 0.0), 'sh' + arm[P.key])[2] + .78 * P.B['upper'] for P, Q in ((A, B), (B, A))]
        C0 = np.array((-d / 2 + .6 * ra + (UNDER_AT[0] - GRIP_IN) * La + hx, zc, sum(ysh) / 2 + dy - hy))
        keys, bad = {}, 0.0
        for P, Q in ((A, B), (B, A)):
            to = frames[P.key][0]
            near = C0 + DOWN * .1 - to * .1 if P is A else C0 + DOWN * .12 - to * .06
            nm = arm[P.key]
            K, sw, gap, ok = _ik_key(P, body(P, Q, 0.0), nm, wrist(P, C0), prefer=22.0, also=[wrist(P, near)], hand=frames[P.key][0])
            t_near = a_away if P is A else b_pre
            Kn, _, g1, ok1 = _ik_key(P, body(P, Q, t_near), nm, wrist(P, near), swivel=sw)
            Kc, _, g2, ok2 = _ik_key(P, _stance(P), nm, wrist(P, carry_at(P)), prefer=sw, hand=frames[P.key][0])
            keys[P.key] = dict(K=K, sw=sw, Kn=Kn, Kc=Kc, near=near - C0)
            bad += (0 if ok else 1) + (0 if ok1 else .5) + (0 if ok2 else .5) + gap + g1 + g2
        return dict(C0=C0, off=off, keys=keys, ok=bad <= 0), bad
    if nb == 'R':
        zs = _cands_z((A.B['shW'] - B.B['shW']) * .5)
    else:                              # both hands on the thing's same long side, each in front of its own shoulder
        zmid = .8 * (A.B['shW'] + B.B['shW']) / 2 - GRIP_SIDE * hz
        zs = [(zmid + dz, 0.0) for dz in (0.0, .1, -.1, .2, -.2, .3, -.3)]
    plan = _memo(sc, (tuple(size), nb), lambda: _search([(c, dy) for dy in (0.0, .15, -.15, .3) for c in zs], attempt))
    sc.planned = plan['ok']
    _place(sc, d, -plan['off'], plan['off'])
    C0 = plan['C0']
    ka, kb = plan['keys']['a'], plan['keys']['b']
    A.pose, B.pose = body(A, B, tau), body(B, A, tau)
    # the giver's arm: carry, a little back, out to the offer; holds; drops away under the thing; home
    if tau < t_offer:
        A.arms['R'] = {'ang': _track([(start, ka['Kc'], None), (t_out, _ang_mix(ka['Kc'], ka['K'], -.14), F.smooth),
                                      (t_offer, ka['K'], _ease_out)], tau)}
    elif tau <= a_away:
        A.arms['R'] = {'at': wrist(A, C0 + ka['near'] * _ramp(tau, a_drop, a_away)), 'swivel': ka['sw']}
    else:
        A.arms['R'] = {'ang': _track([(a_away, ka['Kn'], None), (a_home, REST_ARM, _settle)], tau)}
    A.arms['L'] = {'ang': dict(REST_ARM)}
    # the taker's arm: up under the other end, touches it, holds, takes it to the body
    if tau < b_pre:
        fold = dict(flex=10, abd=10, elbow=70, twist=0)
        B.arms[nb] = {'ang': _via(REST_ARM, kb['Kn'], fold, (tau - b_start) / (b_pre - b_start), .4)}
    elif tau <= b_pull:
        B.arms[nb] = {'at': wrist(B, C0 + kb['near'] * (1 - _ramp(tau, b_pre, 0.0))), 'swivel': kb['sw']}
    else:
        B.arms[nb] = {'ang': _track([(b_pull, kb['K'], None), (b_carry, kb['Kc'], _settle)], tau)}
    B.arms['L' if nb == 'R' else 'R'] = {'ang': dict(REST_ARM)}
    ga, gb = _under_grip(La, A.hand_w(), half, 1, 1), _under_grip(Lb, B.hand_w(), half, -1, sb)
    open_a, open_b = (ga[0], OPEN[1]), (gb[0], OPEN[1])
    fa = _fmix(_fmix(ga, open_a, _ramp(tau, rel, a_drop)), SOFT, _ramp(tau, a_away, a_home - .2))
    A.hand3['R'] = _hand3(fa, frames['a'][0], frames['a'][1], 1 - _ramp(tau, a_away, a_home - .25))
    wb = _ramp(tau, b_start + .08, b_pre - .1)
    fb = _fmix(_fmix(SOFT, open_b, wb), gb, _ramp(tau, .03, .2))
    B.hand3[nb] = _hand3(fb, frames['b'][0], frames['b'][1], wb)
    A.face = _face('neutral', 'happy', .35 + .5 * _ramp(tau, t_out, t_offer))
    B.face = _face('neutral', 'happy', .25 + .7 * _ramp(tau, -.1, .5))
    draw = thing or _parcel
    info = dict(size=tuple(2 * x for x in half))

    def late():
        if tau < 0.0:
            c = under_pt(A) - grip_at['a']
            by = 'a'
        elif tau <= b_pull:
            c, by = C0.copy(), ('both' if tau <= a_drop else 'b')
        else:
            c, by = under_pt(B) - grip_at['b'], 'b'
        info.update(c=c, held_by=by, box=(c[0] - hx, c[0] + hx, c[1] - hz, c[1] + hz, c[2] - hy, c[2] + hy))
        sc.thing = info
        sc.point = c + grip_at['b']
        o = (c[0] - hx, c[1] - hz, c[2] - hy)
        holders = (['a.handR'] if tau <= a_drop else []) + (['b.hand' + nb] if tau >= 0.0 else [])
        sc.things = [dict(draw=lambda ctx, cam: draw(ctx, dict(info, cam=cam, k=sc.k, screen=sc.screen)),
                          vols=[O.Box(o, (2 * hx, 0, 0), (0, 2 * hz, 0), (0, 0, 2 * hy))],
                          shapes=[HD.Box(c, ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)), (hx, hz, hy), .012)], after=holders)]
    sc.late = [late]
    under = lambda P: (lambda: sc.thing['c'] + grip_at[P.key])
    sc.contacts = [('giver holds', lambda: under_pt(A), under(A), tau <= a_drop),
                   ('taker holds', lambda: under_pt(B), under(B), tau >= 0.0)]


def hand_over(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, thing=None, size=(1.3, .8, .22), hand='L'):
    """a hands b a flat thing: a holds it by its end (fingers under, thumb on top), offers it, b's hand (hand='L', straight across from a's, or
    'R') comes up under its other end and touches it at t0, both hold it for a beat, a lets go, b takes it to the
    body. thing(ctx, info) draws it (info:
    'cam' a workdesk.Cam of the pair's world, 'box' (f0, f1, s0, s1, y0, y1) for workdesk.box, 'c' its centre,
    'size', 'held_by' 'a', 'both' or 'b', 'screen'); default a parcel; size = (length, depth, height) in hand lengths.
    The result's 'thing' says where it is. See play()."""
    return play(ctx, 'hand_over', x, y, height, t, t0, a, b, view, thing=thing, size=size, hand=hand)


# ---------------------------------------------------------------------------------------------- a talk
BABBLE = ('MBP', 'AA', 'EE', 'OH', 'EH', 'rest', 'L', 'AA', 'OO', 'EE', 'MBP', 'EH', 'OH', 'rest', 'FV', 'AA', 'EE', 'L', 'OO', 'rest')
SYLLABLE = .125            # seconds a mouth shape lasts when the film gives no speech
GESTURES = {               # a speaker's arm at each gesture's stroke: (right arm, right hand, left arm, left hand)
    'offer': (dict(flex=12, abd=10, elbow=76, twist=-28), 'open', dict(flex=2, abd=7, elbow=22, twist=0), None),
    'beat':  (dict(flex=8, abd=13, elbow=98, twist=10), 'open', dict(flex=4, abd=8, elbow=30, twist=0), None),
    'both':  (dict(flex=14, abd=15, elbow=80, twist=-36), 'open', dict(flex=14, abd=15, elbow=80, twist=-36), 'open'),
    'point': (dict(flex=20, abd=10, elbow=120, twist=2), 'point', dict(flex=2, abd=7, elbow=20, twist=0), None),
}
GESTURE_ORDER = ('offer', 'beat', 'both', 'point', 'offer', 'both')
STROKE = .62               # seconds between a speaker's gestures


def _mouth_babble(t, seed=0):
    """a mouth shape for someone talking at time t when there is no speech to follow: the shapes of BABBLE in turn,
    one blending into the next"""
    u = t / SYLLABLE
    i = int(math.floor(u))
    a, b = F.VISEMES[BABBLE[(i + seed) % len(BABBLE)]], F.VISEMES[BABBLE[(i + 1 + seed) % len(BABBLE)]]
    w = F.smooth(C.clamp((u - i - .35) / .65))
    return {kk: _mix(a[kk], b[kk], w) for kk in a}


@_move('talk')
def _talk(sc, tau, turns=((0.0, 1.7, 'a'), (1.9, 3.3, 'b'), (3.5, 4.6, 'a')), mouth=None, apart=None, cheat=22.0):
    """two people talk: the one whose turn it is (turns = [(t0, t1, 'a' or 'b')], seconds after t0) gestures, a
    stroke every STROKE seconds, nods on the strokes and moves the mouth (mouth(who, seconds) -> a viseme name or
    dict, from the film's speech; else a babble); the other looks, nods now and then and reacts when the turn ends.
    Both stand turned `cheat` degrees toward the lens, heads toward each other."""
    A, B = sc.A, sc.B
    turns = sorted(turns)
    d = apart if apart is not None else .8 * (A.reach() + B.reach()) + .3
    _place(sc, d, ha=cheat, hb=180.0 - cheat)
    sc.start, sc.end = turns[0][0] - .4, turns[-1][1] + .7
    sc.hits = [(t0_, 'turn ' + who) for t0_, _, who in turns]
    sc.speaker = None
    for t0_, t1_, who in turns:
        if t0_ <= tau <= t1_:
            sc.speaker = who
    sc.phase = (sc.speaker + ' speaks') if sc.speaker else 'pause'
    for P, Q in ((A, B), (B, A)):
        mine = [(t0_, t1_) for t0_, t1_, who in turns if who == P.key]
        theirs = [(t0_, t1_) for t0_, t1_, who in turns if who != P.key]
        speak = max([_ramp(tau, a_ - .12, a_ + .1) * (1 - _ramp(tau, b_ - .05, b_ + .2)) for a_, b_ in mine] or [0.0])
        listen = max([_ramp(tau, a_, a_ + .3) * (1 - _ramp(tau, b_, b_ + .3)) for a_, b_ in theirs] or [0.0])
        # the gestures: a stroke every STROKE seconds of the turn, held, then on to the next; home when the turn ends
        keysR, keysL = [(sc.start, dict(REST_ARM), None)], [(sc.start, dict(REST_ARM), None)]
        shapes, strokes = [], []
        g = 0 if P is A else 2
        for a_, b_ in mine:
            ts = a_ + .3
            while ts < b_ - .2:
                name = GESTURE_ORDER[g % len(GESTURE_ORDER)]
                gR, hR, gL, hL = GESTURES[name]
                for keys, ang in ((keysR, gR), (keysL, gL)):
                    if ts - .44 > keys[-1][0]:
                        keys.append((ts - .44, keys[-1][1], None))              # held until it moves on
                    keys.append((ts, ang, _settle))
                shapes.append((ts - .18, hR, hL))
                strokes.append(ts)
                g += 1
                ts += STROKE
            for keys in (keysR, keysL):
                keys.append((max(b_ + .05, keys[-1][0] + .05), keys[-1][1], None))
                keys.append((max(b_ + .05, keys[-1][0]) + .5, dict(REST_ARM), F.smooth))
            shapes.append((b_ + .3, None, None))
        beat = sum(_bump(tau, ts - .16, ts + .2) for ts in strokes)
        nods = []
        for a_, b_ in theirs:                     # a listener nods twice in a turn and once more as it ends
            nods += [a_ + (b_ - a_) * .38, a_ + (b_ - a_) * .72, b_ + .12]
        nod_l = sum(_bump(tau, tn - .17, tn + .21) * (1.4 if i % 3 == 2 else 1.0) for i, tn in enumerate(nods))
        react = sum(_bump(tau, b_ - .15, b_ + .65) for a_, b_ in theirs)
        sgn = 1.0 if P is A else -1.0
        P.pose = _stance(P, lean=1.0 + 2.5 * speak + 1.2 * beat - 1.5 * react * (1 - speak),
                         nod=_look_at(P, Q) + 3.0 * beat + 5.0 * nod_l, turn=-sgn * cheat * .85)
        P.pose['tilt'] = 3.0 * sgn * listen * (1 - nod_l * .5)
        P.arms['R'] = {'ang': _track(keysR, tau)}
        P.arms['L'] = {'ang': _track(keysL, tau)}
        hR = hL = None
        for ts, a_, b_ in shapes:
            if tau >= ts:
                hR, hL = a_, b_
        if hR:
            P.pose['handR'] = hR
        if hL:
            P.pose['handL'] = hL
        base = _face(_face('neutral', 'happy', .3 + .3 * speak + .45 * react), None, 0.0, lookX=-sgn * .35)
        base['brow'] = base.get('brow', 0) + .35 * beat * speak + .3 * nod_l * (1 - speak)
        if speak > 0:
            sp = max([tau - a_ for a_, b_ in mine if tau >= a_ - .12] or [0.0])
            shape = mouth(P.key, tau) if mouth is not None else _mouth_babble(sp, 0 if P is A else 7)
            base = F.talk(base, shape, speak)
        P.face = base
    sc.point = (sc.A.world((0, 0, sc.A.top() * .86)) + sc.B.world((0, 0, sc.B.top() * .86))) / 2
    sc.contacts = []


def talk(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, turns=((0.0, 1.7, 'a'), (1.9, 3.3, 'b'), (3.5, 4.6, 'a')),
         mouth=None, apart=None, cheat=22.0):
    """Two people talk in turns = [(start, end, 'a' or 'b')] (seconds after t0): the speaker gestures, nods on the
    strokes and moves the mouth (mouth(who, seconds) -> a viseme name or dict from the film's speech; else a babble),
    the listener looks, nods and reacts when the turn ends. The result's 'speaker' is 'a', 'b' or None, 'heads' the
    two head centres (for a speech bubble). See play()."""
    return play(ctx, 'talk', x, y, height, t, t0, a, b, view, turns=turns, mouth=mouth, apart=apart, cheat=cheat)


# ---------------------------------------------------------------------------------------------- a walk side by side
CADENCE = 1.85             # steps a second of a walk side by side


def _gait(P, dist, step, lean=4.0):
    """figure.walk with the step length given (two people in step share one): the stance foot planted on the world,
    heel strike, push-off on the toe, no bob. Returns the pose; P.planted says which part of each foot is down."""
    B = P.B
    legLen = B['thigh'] + B['shin']
    L = step
    c0 = dist / (2 * L)
    p = F.pose(lean=lean, drop=F.DROP * legLen + max(0.0, L / legLen - F.STEP) * .12 * legLen)
    P.planted = {}
    for nm, off in (('R', 0.0), ('L', .5)):
        c = (c0 + off) % 1.0
        if c < .5:
            fa = L / 2 - 2 * L * c
            if c < .07:
                pitch, piv = _mix(14, 0, F.smooth(c / .07)), 'heel'
            elif c > .34:
                pitch, piv = _mix(0, -32, F.smooth((c - .34) / .16)), 'toe'
            else:
                pitch, piv = 0.0, 'flat'
            af, ay = F._ankle(B, fa, pitch, piv)
            P.planted[nm] = piv
        else:
            u = (c - .5) / .5
            pitch = _mix(-32, 14, F.smooth(C.clamp(u * 1.3)))
            a0, a1 = F._ankle(B, -L / 2, -32, 'toe'), F._ankle(B, L / 2, 14, 'heel')
            uu = F.smooth(u)
            af, ay = _mix(a0[0], a1[0], uu), _mix(a0[1], a1[1], uu) - .09 * legLen * math.sin(math.pi * u) ** 1.2
            P.planted[nm] = False
        p['foot' + nm] = (af, ay, pitch)
        sw = math.cos(2 * math.pi * c)
        p['arm' + ('L' if nm == 'R' else 'R')] = dict(flex=18 * sw, abd=7, elbow=18 + 14 * max(0, sw), twist=0.0)
    return p


def _walk_on(tau, v, T, steps, start, stop, k=1.0):
    """how far a walker has come at tau (the first right heel strikes at 0, a step every T): from standing, the
    first step speeds up from rest over .75 T (start); after the last footfall the next half step slows to rest
    (stop). k shortens that first and last half step (so the planted foot ends where a standing foot is). Returns
    (distance, gait weight 0..1: 0 standing, 1 walking)"""
    Ts = .75 * T
    end = steps * T
    if start and tau < 0.0:
        u = C.clamp((tau + Ts) / Ts)
        return k * (v * Ts * (u * u - u ** 3 / 3) - v * Ts * 2 / 3), F.smooth(u)
    if stop and tau > end:
        u = C.clamp((tau - end) / Ts)
        return v * end + k * v * Ts * (u - u ** 3 / 3), 1 - F.smooth(u)
    return v * tau, 1.0


def _blend_stand(P, g, w, swing):
    """a gait pose g weighted by w toward standing: the planted foot keeps its place in the world (it is the gait's),
    the swinging foot comes down beside it, the arms come to rest and the hips up to standing"""
    if w >= 1.0:
        return g
    planted = dict(P.planted)                  # the gait's (_stance sets its own)
    st = _stance(P)
    p = dict(g)
    for kk in ('lean', 'drop'):
        p[kk] = _mix(st[kk], g[kk], w)
    for nm in 'RL':
        p['arm' + nm] = _ang_mix(REST_ARM, g['arm' + nm], w)
    f0, f1 = st['foot' + swing], g['foot' + swing]
    p['foot' + swing] = tuple(_mix(a_, b_, w) for a_, b_ in zip(f0, f1))
    if w <= 0.0:
        planted[swing] = 'flat'
    P.planted = planted
    return p


@_move('stroll')
def _stroll(sc, tau, steps=6, gap=None, look=True, follow=False, start=False, stop=False):
    """the two walk side by side along +X, in step: one shared step length (between the two builds' own), the same
    foot down at the same moment; a pair with very different legs walks two short steps to one long. The first
    right heels strike at t0, a step every 1 / CADENCE seconds; they glance at each other now and then (look).
    start=True: they stand until .75 of a step before t0, and the first step speeds up from rest; stop=True: after
    the last footfall the trailing foot comes beside the other, and the trunk settles. follow=True keeps the pair
    where it is on the screen (a camera that travels with them: the ground moves)."""
    A, B = sc.A, sc.B
    legs = {P.key: P.B['thigh'] + P.B['shin'] for P in (A, B)}
    lo, hi = min(legs.values()), max(legs.values())
    double = hi / lo > 1.55
    step = F.STEP * (hi + (lo * 2 if double else lo)) / 2          # the long-legged one's step
    T = 1.0 / CADENCE
    v = step / T
    wide = lambda P: max(max(r[1] for r in P.st['torso']), P.B['shW']) + P.B['wUpper']   # the arm swings beside the body
    g = gap if gap is not None else wide(A) + wide(B) + .16
    sc.start, sc.end = (-.75 * T if start else 0.0), steps * T + (.75 * T + .4 if stop else 0.0)
    sc.hits = [(i * T, 'step') for i in range(steps + 1)] + ([(steps * T + .75 * T, 'stop')] if stop else [])
    dist, w = _walk_on(tau, v, T, steps, start, stop)
    moving = (not start or tau > -.75 * T) and (not stop or tau < steps * T + .75 * T)
    sc.phase = (('right' if int(math.floor(tau / T)) % 2 == 0 else 'left') + ' foot down') if w >= 1.0 else (
        'stand' if not moving else 'first step' if tau < 0 else 'stop')
    sc.moved = dist
    sc.follow = follow
    settle = 2.5 * _bump(tau, steps * T + .3 * T, steps * T + .75 * T + .4) if stop else 0.0
    for P, Q, z in ((A, B, g / 2), (B, A, -g / 2)):
        P.x, P.z, P.heading = dist, z, 0.0
        mine = step / 2 if double and legs[P.key] == lo else step
        P.pose = _gait(P, dist, mine)
        if w < 1.0:
            # standing at either end: the foot that swings there is the one whose stride is half done
            c = (dist / (2 * mine)) % 1.0
            swing = 'R' if c >= .5 else 'L'
            P.pose = _blend_stand(P, P.pose, w, swing)
        P.pose['lean'] = P.pose['lean'] + settle
        P.arms['R'] = {'ang': P.pose['armR']}
        P.arms['L'] = {'ang': P.pose['armL']}
        sgn = -1.0 if P is A else 1.0          # a is nearer the lens: b is on a's left
        glance = 0.0
        if look:
            t_g = (1.2 if P is A else 2.3)
            glance = _bump(tau % 3.4, t_g - .5, t_g + .9) * (w if stop or start else 1.0)
        P.pose['turn'] = sgn * (8 if P is A else 26) * glance   # the near one glances with the eyes (its face stays to the lens)
        P.pose['nod'] = _look_at(P, Q, .35) * glance
        P.face = _face(_face('neutral', 'happy', .35 + .4 * glance), None, 0.0, lookX=sgn * .4 * glance)
    sc.point = np.array((dist, 0.0, 0.0))
    sc.contacts = []


def stroll(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=40.0, steps=6, gap=None, look=True, follow=False,
           start=False, stop=False):
    """Two people walk side by side in step along the pair's +X (a nearer the lens at view 0; view 40 to 70 shows
    both): one shared step length, the same foot down together, a step every 1 / CADENCE seconds from t0, feet
    planted. (x, y) is where the pair is at t0: they walk on from there, the result's 'moved' says how far (px along
    the screen); follow=True keeps them at (x, y) instead (move the ground by 'moved'). 'hits' are the footfalls.
    See play()."""
    return play(ctx, 'stroll', x, y, height, t, t0, a, b, view, steps=steps, gap=gap, look=look, follow=follow, start=start, stop=stop)



# ---------------------------------------------------------------------------------------------- walk up, then a move
def _start_of(kind, a, b, view=0.0, **kw):
    """where and how a move has the two at its start: (start time, {who: (x, z, heading, pose, face)})"""
    key = ('start of', kind, a if isinstance(a, str) else id(a), b if isinstance(b, str) else id(b), round(float(view), 3),
           repr(sorted(kw.items())))                    # the view too: a hug's heads go the side the lens sees
    if key not in _CACHE:
        probe = Scene(a, b, view)
        probe.kind = kind
        MOVES[kind](probe, 0.0, **kw)
        t = probe.start
        sc = Scene(a, b, view)
        sc.kind = kind
        MOVES[kind](sc, t, **kw)
        _CACHE[key] = (t, {P.key: (P.x, P.z, P.heading, dict(P.pose), dict(P.face)) for P in sc.people()})
    return _CACHE[key]


def _held_at_start(kind, a, b, view=0.0, **kw):
    """what a move has in hand at its start: {who: {arm: the solved arm's angles}} for each hand that holds a thing
    then (a toast's glasses, the thing handed over); empty for a move that starts empty-handed"""
    key = ('held at start', kind, a if isinstance(a, str) else id(a), b if isinstance(b, str) else id(b), round(float(view), 3),
           repr(sorted(kw.items())))
    if key not in _CACHE:
        t, _ = _start_of(kind, a, b, view, **kw)
        sc = Scene(a, b, view)
        sc.kind = kind
        MOVES[kind](sc, t, **kw)
        sc.solve(1.0)
        held = {}
        for th in sc.things:
            for name in th.get('after', ()):
                who, part = name.split('.')
                if part.startswith('hand'):
                    P = sc.A if who == 'a' else sc.B
                    nm = part[4:]
                    held.setdefault(who, {})[nm] = {kk: v for kk, v in P.rig.p['arm' + nm].items()}
        _CACHE[key] = held
    return _CACHE[key]


@_move('approach')
def _approach(sc, tau, to='handshake', to_kw=None, steps=3):
    """the two walk toward each other, each from standing (`steps` steps and two half steps, each at its own step
    length, in time), stop half a second before t0 and settle into the places, the poses and the faces that the move
    `to` (with to_kw) starts from: at t0 that move can take over with no jump. A move that starts with a thing in
    hand (toast, hand_over) has it in hand all the way: that arm keeps its first pose (no swing), the hand its grip"""
    A, B = sc.A, sc.B
    a_, b_ = (P.uid if isinstance(P.uid, str) else P.st for P in (A, B))
    t_to, ends = _start_of(to, a_, b_, sc.view, **(to_kw or {}))
    held = _held_at_start(to, a_, b_, sc.view, **(to_kw or {}))
    if held:                                       # the move's own things, hands and contacts as it starts
        kind = sc.kind
        sc.kind = to
        MOVES[to](sc, t_to, **(to_kw or {}))
        sc.kind = kind
        kept = (list(sc.contacts), list(sc.meets))
    T = 1.0 / CADENCE
    walk = steps * T + .75 * T + .5              # the stop ends .5 s before t0
    sc.start, sc.end = -walk - .75 * T - .05, 0.0
    sc.hits = [(i * T - walk, 'step') for i in range(steps + 1)] + [(steps * T + .75 * T - walk, 'stop')]
    tw = tau + walk
    settle = _ramp(tau, -.5, 0.0)
    _phase(sc, tau, [(-walk - .75 * T, 'stand'), (-walk, 'first step'), (steps * T - walk, 'walk'), (-.5, 'stop'),
                     (0.0, 'settle'), (0, 'ready')])
    for P, Q in ((A, B), (B, A)):
        x, z, h, pose, face = ends[P.key]
        L = F.STEP * (P.B['thigh'] + P.B['shin'])
        k = 1 - 2 * STAND_F * P.B['foot'] / L
        dist, w = _walk_on(tw, L / T, T, steps, True, True, k)
        left = steps * L + k * L / 2 - dist       # still to go
        fwd = np.array((math.cos(math.radians(h)), math.sin(math.radians(h)), 0.0))
        P.x, P.z, P.heading = x - fwd[0] * left, z - fwd[1] * left, h
        P.pose = _gait(P, dist, L)
        if w < 1.0:
            c = (dist / (2 * L)) % 1.0
            P.pose = _blend_stand(P, P.pose, w, 'R' if c >= .5 else 'L')
        P.pose['lean'] += 2.0 * _bump(tau, -.65, -.05)
        for kk in ('lean', 'drop', 'nod', 'turn'):
            P.pose[kk] = _mix(P.pose[kk], pose.get(kk, P.pose[kk]), settle)
        P.pose['nod'] = _mix(_look_at(P, Q, .4) * _ramp(tau, -walk, -.5), P.pose['nod'], settle)
        for nm in 'RL':
            if nm in held.get(P.key, {}):
                P.arms[nm] = {'ang': dict(held[P.key][nm])}
            else:
                P.arms[nm] = {'ang': _ang_mix(P.pose['arm' + nm], pose.get('arm' + nm, REST_ARM), settle)}
        P.face = {kk: _mix(vv, face.get(kk, vv), settle) for kk, vv in _face('neutral', 'happy', .5 * _ramp(tau, -walk, -.6)).items()}
    sc.point = np.array(((A.x + B.x) / 2, 0.0, 0.0))
    sc.contacts = []
    if held:
        sc.contacts, sc.meets = kept


def approach(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, to='handshake', to_kw=None, steps=3):
    """The two walk toward each other from standing and stop where the move `to` starts (a from the left, b from
    the right, each at its own step length, in time; the stop ends half a second before t0), settling into that
    move's first pose and faces. Play `to` from its own start after this (walk_up does both). See play()."""
    return play(ctx, 'approach', x, y, height, t, t0, a, b, view, to=to, to_kw=to_kw, steps=steps)


@_move('walk_up')
def _walk_up(sc, tau, then='handshake', then_kw=None, steps=3):
    """approach, then the move `then`: the walk ends where `then` starts (its own start time before t0), so the two
    run on with no jump; t0 is the move's own t0 (its contact)"""
    a_, b_ = (P.uid if isinstance(P.uid, str) else P.st for P in (sc.A, sc.B))
    s1, _ = _start_of(then, a_, b_, sc.view, **(then_kw or {}))
    kind = sc.kind
    probe = Scene(a_, b_, sc.view)
    probe.kind = then
    MOVES[then](probe, 0.0, **(then_kw or {}))
    if tau < s1:
        sc.kind = 'approach'
        _approach(sc, tau - s1, then, then_kw, steps)
    else:
        sc.kind = then
        MOVES[then](sc, tau, **(then_kw or {}))
    head = Scene(a_, b_, sc.view)
    head.kind = 'approach'
    _approach(head, 0.0, then, then_kw, steps)
    sc.kind = kind
    sc.start, sc.end = s1 + head.start, probe.end
    sc.hits = [(t + s1, nm) for t, nm in head.hits] + list(probe.hits)
    sc.snaps = list(getattr(probe, 'snaps', ()))
    if _held_at_start(then, a_, b_, sc.view, **(then_kw or {})):
        sc.reach_from = s1                         # the hand that carries a thing up to here reaches only from here


def walk_up(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, then='handshake', then_kw=None, steps=3):
    """Two people walk up to each other from standing, stop, and run straight on into the move `then` (handshake,
    high_five, fist_bump, hug, shoulder, talk with cheat=0; toast and hand_over too: what they start with in hand is
    carried all the way, that arm still) with no jump between: t0 is that move's contact. The footfalls are in the
    result's 'hits' with the move's own. See play()."""
    return play(ctx, 'walk_up', x, y, height, t, t0, a, b, view, then=then, then_kw=then_kw, steps=steps)

# ---------------------------------------------------------------------------------------------- a move, then walk off together
PIVOT_HALF = .4            # seconds each half of a turn by stepping takes (two halves, a step each)
BALL_AT = .73              # the ball of a foot, this share of its length from the heel: a foot turns on it
PIVOT_LEAD = .35           # the head leads the body's turn by this share of what is left of it
PIVOT_PEEL = .12           # a step of the turn: the knees give over this share of it before the foot leaves the floor
PIVOT_GIVE = 1.6           # ... by this many times a standing hip's drop (STAND_DROP), more than standing at the step's middle
WALKOFF_STEP = (.12, .5)   # the first step of a turn by stepping is at least and at most this share of the leg


def _end_of(kind, a, b, view=0.0, **kw):
    """where and how a move leaves the two at its end: (end time, {who: (x, z, heading, pose, face, arm angles)})"""
    key = ('end of', kind, a if isinstance(a, str) else id(a), b if isinstance(b, str) else id(b), round(float(view), 3),
           repr(sorted(kw.items())))
    if key not in _CACHE:
        probe = Scene(a, b, view)
        probe.kind = kind
        MOVES[kind](probe, 0.0, **kw)
        t = probe.end
        sc = Scene(a, b, view)
        sc.kind = kind
        MOVES[kind](sc, t, **kw)
        sc.solve(1.0)
        out = {}
        for P in sc.people():
            arms = {}
            for nm in 'RL':                          # the angles the rig drew (an arm it opened clear of the body, opened)
                arms[nm] = {kk: v for kk, v in P.rig.p['arm' + nm].items() if kk != 'hand_dir'}
                arms[nm]['abd'] = float(P.rig.J['anglesarm' + nm][1])
            out[P.key] = (P.x, P.z, P.heading, dict(P.pose), dict(P.face), arms)
        _CACHE[key] = (t, out)
    return _CACHE[key]


def _ball_of(P, pose, nm):
    """the ball of foot nm (P's own frame: forward, right, down) when P stands in `pose`"""
    base = dict(pose)
    base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
    r = F.Rig(P.st, base, 1.0)
    h, t = np.array(r.J['heel' + nm], float), np.array(r.J['toe' + nm], float)
    return h + BALL_AT * (t - h)


def _turned(h, q):
    """a level vector (forward, right) of a frame turned h degrees, in the world (x, z)"""
    c, s = math.cos(math.radians(h)), math.sin(math.radians(h))
    return np.array((q[0] * c - q[1] * s, q[0] * s + q[1] * c))


def _adiff(a, b):
    """b - a in degrees, the short way round (-180..180)"""
    return (b - a + 180.0) % 360.0 - 180.0


CLEAR_FLEX = tuple(range(-40, 61, 5))       # the arm swings the clearance table covers (degrees, the trunk's frame)
CLEAR_LEAN = (-4.0, 0.0, 3.0, 6.0, 10.0)     # ... and the leans


def _arm_clear(P, flex, lean):
    """the least abduction (degrees) that keeps P's upper arm clear of the body at this flex and lean, a little over
    and smooth in both: figure opens an arm that would run into the trunk by whole degrees, a step that shows as a
    jump of the hand, so a move that swings the arms near the body asks for this much itself"""
    key = ('arm clear', P.uid)
    if key not in _CACHE:
        tab = np.zeros((len(CLEAR_FLEX), len(CLEAR_LEAN)))
        for i, fx in enumerate(CLEAR_FLEX):
            for j, ln in enumerate(CLEAR_LEAN):
                r = F.Rig(P.st, F.pose(lean=ln, armR=dict(flex=fx, abd=0.0, elbow=20.0), armL=dict(flex=fx, abd=0.0, elbow=20.0)), 1.0)
                tab[i, j] = max(float(r.J['anglesarmR'][1]), float(r.J['anglesarmL'][1]))
        _CACHE[key] = tab
    tab = _CACHE[key]
    fi = C.clamp((flex - CLEAR_FLEX[0]) / 5.0, 0, len(CLEAR_FLEX) - 1.001)
    i = int(fi)
    lj = float(np.interp(lean, CLEAR_LEAN, range(len(CLEAR_LEAN))))
    j = min(int(lj), len(CLEAR_LEAN) - 2)
    u, v = fi - i, lj - j
    # the table holds whole degrees (the rig's own, each at or over the true one); between them, read smoothly, and
    # two degrees over that
    return float(tab[i, j] * (1 - u) * (1 - v) + tab[i + 1, j] * u * (1 - v) + tab[i, j + 1] * (1 - u) * v + tab[i + 1, j + 1] * u * v) + 2.0


def _pivot_pose(P, af, drop, lift=None, lean=0.0):
    """P with the ankles af {R, L} forward, flat, the hips `drop` down; lift {nm: 0..1} raises a stepping foot off
    the floor, its toes down a little"""
    B = P.B
    L = B['thigh'] + B['shin']
    p = F.pose(drop=drop, lean=lean)
    for nm in 'RL':
        h = (lift or {}).get(nm, 0.0)
        p['foot' + nm] = (af[nm], -B['ankle'] - (.26 * B['foot'] + .03 * L) * h, -13.0 * h)
    return p


def _spread_drop(P, spread):
    """how far down the hips go so that both legs reach feet `spread` apart fore and aft (head units)"""
    B = P.B
    L = B['thigh'] + B['shin']
    need = L - math.sqrt(max((L * F.REACH_K) ** 2 - (abs(spread) / 2 + abs(STAND_F * B['foot']) + .02) ** 2, 1e-6)) + .012
    return max(STAND_DROP * L, need)


def _pivot_plan(P, start, h1, first='R', step=.4, split=.5):
    """A turn by stepping for P from `start` (x, z, heading, pose: standing) to face h1. Foot `first` steps while P
    turns `split` of the way on the ball of the other, and comes down `step` head units ahead of it; then that one
    steps up beside it while P turns the rest of the way on the ball of the first. A ball does not move while P
    turns on it. Returns the plan: 'end' (x, z) where P stands at the end, 'steps' how far each foot goes."""
    x0, z0, h0, p0 = start
    j, k = first, ('L' if first == 'R' else 'R')
    st = _stance(P)
    f_st = st['footR'][0]
    h1 = h0 + _adiff(h0, h1)
    hm = _mix(h0, h1, split)
    af0 = {nm: p0['foot' + nm][0] if p0.get('foot' + nm) else f_st for nm in 'RL'}
    bs = {nm: np.array((x0, z0)) + _turned(h0, _ball_of(P, p0, nm)) for nm in 'RL'}       # the balls at the start
    af_m = {k: f_st - step / 2, j: f_st + step / 2}
    drop_m = _spread_drop(P, step)
    pm = _pivot_pose(P, af_m, drop_m)
    body_m = bs[k] - _turned(hm, _ball_of(P, pm, k))
    land = body_m + _turned(hm, _ball_of(P, pm, j))                                       # where the first foot lands
    body_1 = land - _turned(h1, _ball_of(P, st, j))
    end_k = body_1 + _turned(h1, _ball_of(P, st, k))
    return dict(first=j, other=k, h0=h0, hm=hm, h1=h1, af0=af0, af_m=af_m, af1={nm: f_st for nm in 'RL'},
                drop0=p0['drop'] if p0.get('drop') is not None else st['drop'], drop_m=drop_m, drop1=st['drop'],
                fix=(bs[k], land), lean0=p0.get('lean') or 0.0, end=(float(body_1[0]), float(body_1[1])),
                steps=(float(np.linalg.norm(land - bs[j])), float(np.linalg.norm(end_k - bs[k]))), step=step, split=split,
                give=PIVOT_GIVE * STAND_DROP * (P.B['thigh'] + P.B['shin']))


def _pivot_at(P, plan, u):
    """P at u (0..1) of its planned turn by stepping: sets P.x, P.z, P.heading and P.planted, returns the pose (the
    head leads the turn)"""
    u = C.clamp(u)
    half = 0 if u < .5 else 1
    w = F.smooth(u * 2 - half)
    j, k = plan['first'], plan['other']
    piv, free = (k, j) if half == 0 else (j, k)
    if half == 0:
        h = _mix(plan['h0'], plan['hm'], w)
        af = {nm: _mix(plan['af0'][nm], plan['af_m'][nm], w) for nm in 'RL'}
        drop = _mix(plan['drop0'], plan['drop_m'], w)
    else:
        h = _mix(plan['hm'], plan['h1'], w)
        af = {nm: _mix(plan['af_m'][nm], plan['af1'][nm], w) for nm in 'RL'}
        drop = _mix(plan['drop_m'], plan['drop1'], w)
    wl = C.clamp((w - PIVOT_PEEL) / (1 - PIVOT_PEEL))      # the knees give first, then the foot leaves the floor
    lift = {free: math.sin(math.pi * wl) ** 1.2 * F.smooth(C.clamp(wl / .3)) if 0 < wl < 1 else 0.0}
    drop += plan['give'] * math.sin(math.pi * w) ** 2
    p = _pivot_pose(P, af, drop, lift, lean=plan['lean0'] * (1 - F.smooth(C.clamp(u / .5))) + 2.0 * math.sin(math.pi * u) ** 2)
    q = plan['fix'][half] - _turned(h, _ball_of(P, p, piv))
    P.x, P.z, P.heading = float(q[0]), float(q[1]), h
    P.planted = {piv: 'ball', free: False if 0 < w < 1 else 'flat'}
    p['turn'] = PIVOT_LEAD * _adiff(h, plan['h1']) * F.smooth(C.clamp(u / .3))
    return p


def _pivot_to(P, start, h1, first, target, lo, hi):
    """the plan of P's turn by stepping (_pivot_plan) that ends nearest the world point `target` (x, z): for each
    split of the turn between the two steps, the first step's length (between lo and hi) that comes nearest, the
    split nearest the middle where two come as near"""
    target = np.asarray(target, float)
    best = None
    for split in np.linspace(.25, .85, 13):
        e0 = np.array(_pivot_plan(P, start, h1, first, lo, split)['end'])
        e1 = np.array(_pivot_plan(P, start, h1, first, hi, split)['end'])
        dv = (e1 - e0) / (hi - lo)
        s = C.clamp(lo + float(np.dot(target - e0, dv)) / max(float(np.dot(dv, dv)), 1e-9), lo, hi)
        plan = _pivot_plan(P, start, h1, first, s, float(split))
        err = float(np.linalg.norm(np.array(plan['end']) - target)) + .05 * abs(split - .5)
        if best is None or err < best[0]:
            best = (err, plan)
    return best[1]


@_move('walk_off')
def _walk_off(sc, tau, first='handshake', first_kw=None, to=90.0, steps=4, stop=False, look=True, follow=False):
    """the move `first` (its contact at t0), then from where it leaves them both turn by stepping to face `to`
    (degrees in the world: 90 toward the lens at view 0, -90 away from it) and walk off side by side. Each turns
    on the ball of the foot on the inside of the turn while the other foot steps round, then on that one while the
    first comes up beside it: no foot slides, and the one left behind takes the longer step, so they set off level.
    The walk starts from standing on the foot the turn left free, both on the same beat, mirrored (the arms between
    them swing together and never meet): `steps` steps, then a stop (stop) or on."""
    A, B = sc.A, sc.B
    a_, b_ = (P.uid if isinstance(P.uid, str) else P.st for P in (A, B))
    fkw = dict(first_kw or {})
    t_turn, ends = _end_of(first, a_, b_, sc.view, **fkw)
    probe = Scene(a_, b_, sc.view)
    probe.kind = first
    MOVES[first](probe, 0.0, **fkw)
    T = 1.0 / CADENCE
    t_go = t_turn + 2 * PIVOT_HALF              # the turn is done: the walk starts from standing
    t_w = t_go + .75 * T                        # the walk's first heel strike
    fwd = np.array((math.cos(math.radians(to)), math.sin(math.radians(to))))
    legs = {P.key: P.B['thigh'] + P.B['shin'] for P in (A, B)}
    lo_, hi_ = min(legs.values()), max(legs.values())
    double = hi_ / lo_ > 1.55
    walk_step = F.STEP * (hi_ + (lo_ * 2 if double else lo_)) / 2

    def make():
        starts = {P.key: ends[P.key][:4] for P in (A, B)}
        firsts = {P.key: 'R' if _adiff(starts[P.key][2], to) > 0 else 'L' for P in (A, B)}     # the inside foot
        # where they end: side by side across the way they go, as far apart as a stroll's two, about the middle of
        # where they stood; level, halfway between where each gets on a short first step
        across = np.array((-fwd[1], fwd[0]))
        mid = np.mean([np.array(starts[P.key][:2]) for P in (A, B)], axis=0)
        wide = lambda P: max(max(r[1] for r in P.st['torso']), P.B['shW']) + P.B['wUpper']
        gap = wide(A) + wide(B) + .16
        along = np.mean([float(np.dot(_pivot_plan(P, starts[P.key], to, firsts[P.key], WALKOFF_STEP[0] * legs[P.key])['end'], fwd))
                         for P in (A, B)])
        out = {}
        for P in (A, B):
            side = 1.0 if float(np.dot(np.array(starts[P.key][:2]) - mid, across)) >= 0 else -1.0
            tgt = mid - fwd * float(np.dot(mid, fwd)) + fwd * along + across * side * gap / 2
            out[P.key] = _pivot_to(P, starts[P.key], to, firsts[P.key], tgt, WALKOFF_STEP[0] * legs[P.key],
                                   WALKOFF_STEP[1] * legs[P.key])
        return out
    plans = _memo(sc, ('walk off', first, repr(sorted(fkw.items())), round(float(to), 3), round(sc.view, 3)), make)
    end = t_w + steps * T + (.75 * T + .4 if stop else 0.0)
    walk_hits = [(t_w + i * T, 'step') for i in range(steps + 1)] + ([(t_w + steps * T + .75 * T, 'stop')] if stop else [])
    hits = list(probe.hits) + [(t_turn + PIVOT_HALF, 'step'), (t_go, 'step')] + walk_hits
    sc.follow, sc.moved, sc.shift = follow, 0.0, 0.0
    if tau < t_turn:                             # the first move as it is
        kind = sc.kind
        sc.kind = first
        MOVES[first](sc, tau, **fkw)
        sc.kind = kind
    else:
        sc.things, sc.thing, sc.contacts, sc.meets = [], None, [], []
        walked = []
        for P, Q in ((A, B), (B, A)):
            pose0, face0, arms0 = ends[P.key][3:]
            pl = plans[P.key]
            if tau < t_go:                       # the turn by stepping
                u = (tau - t_turn) / (t_go - t_turn)
                p = _pivot_at(P, pl, u)
                k_in = F.smooth(C.clamp(u / .35))
                p['nod'] = (pose0.get('nod') or 0.0) * (1 - k_in)
                p['turn'] += (pose0.get('turn') or 0.0) * (1 - k_in)
                # the arms swing a little with the steps, out where they clear the body
                sway = 6.0 * math.sin(2 * math.pi * u) * math.sin(math.pi * u) ** 2 * (1 if pl['first'] == 'R' else -1)
                for nm, sg in (('R', 1.0), ('L', -1.0)):
                    fl = REST_ARM['flex'] + sg * sway
                    p['arm' + nm] = _ang_mix(arms0[nm], dict(REST_ARM, flex=fl, abd=max(REST_ARM['abd'], _arm_clear(P, fl, p['lean']))), k_in)
                P.face = {kk: _mix(vv, F.EXPR['happy'][kk], k_in) for kk, vv in face0.items()}
                walked.append(0.0)
            else:                                # the walk, from standing where the turn ended
                mine = walk_step / 2 if double and legs[P.key] == lo_ else walk_step
                dist, w = _walk_on(tau - t_w, walk_step / T, T, steps, True, stop)
                # the gait's own distance: at the start the foot the turn put down last is planted where it is (a
                # standing foot's place), the other foot walks first
                off = walk_step / 2 - mine / 2 - STAND_F * P.B['foot'] + (mine if pl['other'] == 'R' else 0.0)
                p = _gait(P, dist + off, mine)
                swing = {nm: dict(p['arm' + nm]) for nm in 'RL'}
                if w < 1.0:
                    c = ((dist + off) / (2 * mine)) % 1.0
                    p = _blend_stand(P, p, w, 'R' if c >= .5 else 'L')
                for nm in 'RL':                  # from the arms the turn left into the swing, clear of the body
                    a_ = _ang_mix(REST_ARM, swing[nm], w)
                    p['arm' + nm] = dict(a_, abd=max(a_['abd'], _arm_clear(P, a_['flex'], p['lean'])))
                gone = dist + walk_step / 2
                P.x, P.z, P.heading = pl['end'][0] + fwd[0] * gone, pl['end'][1] + fwd[1] * gone, float(to)
                rgt = P.right()
                sgn = 1.0 if (Q.x - P.x) * rgt[0] + (Q.z - P.z) * rgt[1] > 0 else -1.0     # the other on P's right
                glance = _bump((tau - t_w) % 3.4, (1.0 if P is A else 2.0) - .5, (1.0 if P is A else 2.0) + .9) * w if look else 0.0
                p['turn'] = sgn * 22 * glance
                p['nod'] = _look_at(P, Q, .35) * glance
                P.face = _face(_face('neutral', 'happy', .75), None, 0.0, lookX=sgn * .4 * glance)
                walked.append(gone)
            P.pose = p
            P.arms = {nm: {'ang': p['arm' + nm]} for nm in 'RL'}
        sc.moved = sum(walked) / 2
        sc.shift = sc.moved * (fwd[0] * math.cos(math.radians(sc.view)) - fwd[1] * math.sin(math.radians(sc.view)))
        sc.point = np.array(((A.x + B.x) / 2, (A.z + B.z) / 2, 0.0))
        _phase(sc, tau, [(t_turn + PIVOT_HALF, 'turn, first step'), (t_go, 'turn, second step'), (t_w, 'set off'),
                         (end - (.75 * T + .4 if stop else 0.0), 'walk'), (0, 'stop' if stop else 'walk')])
    sc.start, sc.end, sc.hits = probe.start, end, hits
    sc.seams = [t_turn, t_turn + PIVOT_HALF, t_go]


def walk_off(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, first='handshake', first_kw=None, to=90.0,
             steps=4, stop=False, look=True, follow=False):
    """A move that ends with the two facing each other (`first`: handshake, high_five, fist_bump, hug, shoulder),
    then both turn by stepping to face `to` (degrees: 90 toward the lens at view 0, -90 away; at view -35 the walk
    goes right with the faces seen, at view 35 left) and walk off side by side, with no cut and no foot that slides:
    each turns on the ball of the inside foot while the other steps round, then on that one, and they set off level
    from standing on the same beat. t0 is the first move's contact. 'moved' in the result says how far they have
    walked along the screen (px); follow=True keeps them in place instead (move the ground by it). See play()."""
    return play(ctx, 'walk_off', x, y, height, t, t0, a, b, view, first=first, first_kw=first_kw, to=to, steps=steps,
                stop=stop, look=look, follow=follow)


# ---------------------------------------------------------------------------------------------- a toast
GLASS = (.19, .7)          # a glass's radius and height, in the holder's hand lengths
GLASS_HOLD = .38           # where on its height the hand's middle holds it (from the bottom)


def _glass_frame(P, nm, centre, axis, fd):
    """the wrist that holds a glass whose middle at GLASS_HOLD is `centre` (world), its axis `axis` (bottom to top),
    the hand pointing about `fd` (world): the palm against the glass's side, thumb toward its top (motionkit.hands
    wrap). Returns (wrist, hand direction, thumb side, the glass's base)"""
    side = 1 if nm == 'R' else -1
    L, w = P.hand_len(), P.hand_w()
    r, h = GLASS[0] * L, GLASS[1] * L
    axis = _unit(axis)
    d = _unit(np.asarray(fd, float) - np.dot(fd, axis) * axis)
    n = -side * HD._cross(d, axis)
    c = np.asarray(centre, float) - n * r
    W = c - d * PALM_AT * L - n * (HD.PALM_BOX['half_n'] * L + .006)
    return W, d, axis, np.asarray(centre, float) - axis * h * GLASS_HOLD


def _glass_grip(P, nm):
    """the fingers round a glass, solved once for the build (motionkit.hands wrap and finish_wrap)"""
    key = ('glass grip', P.uid, nm)
    if key not in _CACHE:
        side = 1 if nm == 'R' else -1
        L, w = P.hand_len(), P.hand_w()
        hd, cyl = HD.wrap(np.zeros(3), np.array((1.0, 0.0, 0.0)), side, L, w, GLASS[0] * L, GLASS[1] * L, UP, GLASS_HOLD)
        HD.finish_wrap(hd, cyl)
        _CACHE[key] = ({n: tuple(hd.f[n]) for n in HD.ORDER}, tuple(hd.th))
    return _CACHE[key]


def _hull(pts):
    """the convex hull of 2D points, in order"""
    pts = sorted(set((round(p[0], 3), round(p[1], 3)) for p in pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for p in seq:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lo, hi = half(pts), half(pts[::-1])
    return lo[:-1] + hi[:-1]


def draw_glass(ctx, cam, base, axis, r, h, fill=.62, col='accent'):
    """a glass in the pair's world (base centre, axis toward its top, radius, height; head units) with a drink in it:
    the drink's top stays level however the glass tips (`fill` of the height when upright), a clear wall, the rim"""
    S = look.S()
    base, axis = np.asarray(base, float), _unit(axis)
    e1 = _unit(HD._cross(axis, (1.0, 0.0, 0.0)) if abs(axis[0]) < .9 else HD._cross(axis, (0.0, 1.0, 0.0)))
    e2 = HD._cross(axis, e1)
    ring = [e1 * math.cos(a) + e2 * math.sin(a) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
    p2 = lambda q: cam.p2(tuple(q))
    wall = [p2(base + v * r) for v in ring] + [p2(base + axis * h + v * r * 1.06) for v in ring]
    # the drink: every line up the wall clipped to the level surface (y down: the drink is where y > level)
    level = max(float((base + v * r * .92)[2]) for v in ring) - fill * h * max(axis[2] * -1.0, .35)
    pts = []
    for v in ring:
        a, b = base + v * r * .92 + axis * .03 * h, base + v * r * .97 + axis * .97 * h
        ya, yb = float(a[2]), float(b[2])
        if ya <= level and yb <= level:
            continue
        if (ya - level) * (yb - level) < 0:
            q = a + (b - a) * ((level - ya) / (yb - ya))
            keep = a if ya > level else b
            pts += [p2(q), p2(keep)]
        else:
            pts += [p2(a), p2(b)]
    glass = C.mixc(S.paper, S.col('soft'), .25)
    body = _hull(wall)
    with C.bleed():
        if len(pts) >= 3:
            drink = _hull(pts)
            look.block(ctx, lambda: _poly(ctx, drink), C.mixc(S.col(col), S.paper, .08), shadow=False)
        _poly(ctx, body)
        ctx.set_source_rgba(*glass[:3], .38)
        ctx.fill()
        top = [p2(base + axis * h + v * r * 1.06) for v in ring]
        ctx.set_line_width(max(1.0, .018 * cam.k))
        C.src(ctx, C.mixc(S.ink, glass, .55))
        _poly(ctx, top)
        ctx.stroke()
        _poly(ctx, body)
        ctx.stroke()
        # a highlight down the wall on the light's side (upper left)
        x0 = min(p[0] for p in body)
        hy = [p2(base + axis * h * .2 - e1 * 0.0), p2(base + axis * h * .85)]
        ctx.set_line_width(max(1.0, .03 * cam.k))
        ctx.set_source_rgba(*S.paper[:3], .7)
        ctx.move_to(x0 + .3 * r * cam.k, hy[0][1])
        ctx.line_to(x0 + .3 * r * cam.k, hy[1][1])
        ctx.stroke()


def _poly(ctx, pts):
    ctx.new_path()
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()


def _path_bow(a, b, u, bow, ease=F.smooth):
    """a point from a to b (u 0..1, eased from rest to rest) that bows `bow` head units on the way, up and square to
    the way (out to the side when the way is upright): a hand that carries a thing moves on an arc, never on the
    straight line"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    k = ease(C.clamp(u))
    c = b - a
    n = float(np.linalg.norm(c))
    w = UP
    if n > 1e-9:
        c = c / n
        w = UP - np.dot(UP, c) * c
        if float(np.linalg.norm(w)) < .3:
            w = HD._cross(c, UP)
        w = _unit(w)
    return a + (b - a) * k + w * bow * math.sin(math.pi * k)


@_move('toast')
def _toast(sc, tau, sip=True, drink='accent'):
    """both hold a glass; a small dip, the glasses rise and meet rim to rim between them at t0 (the clink), stay a
    beat and come back a little; then each brings the glass to the lips, tips it and drinks (sip=False: they lower
    it), and lowers it again. The glasses come to the middle on arcs, b's a hair later than a's. drink: the brand
    colour of what is in them"""
    A, B = sc.A, sc.B
    t_dip, t_up, t_back, t_hold = -.95, -.72, .32, .62
    t_lip, t_tip, t_down, home = 1.2, 1.85, 2.15, 2.8
    sc.start, sc.end = -1.15, home + .1 if sip else t_hold + .7
    sc.hits = [(0.0, 'clink')] + ([(t_lip + .05, 'sip')] if sip else [])
    sc.snaps = [0.0, .05]
    _phase(sc, tau, [(sc.start, 'hold'), (t_up, 'dip'), (0.0, 'raise'), (.08, 'clink'), (t_hold, 'cheers'),
                     (t_lip if sip else sc.end, 'to the lips' if sip else 'lower'), (t_down, 'sip'), (home, 'lower'), (0, 'hold')])
    ra, rb = A.reach(), B.reach()
    d = .78 * (ra + rb)
    _place(sc, d)
    stoop = {P.key: .5 * _stoop(P, Q) for P, Q in ((A, B), (B, A))}

    def body(P, Q, tt):
        lean = 4.0 * _ramp(tt, t_up, -.08) * (1 - _ramp(tt, t_back, t_lip))
        tip = _ramp(tt, t_lip - .2, t_tip) * (1 - _ramp(tt, t_down, home - .2)) if sip else 0.0
        return _stance(P, lean=lean - 2.0 * tip, nod=_look_at(P, Q) * (1 - tip) - 12.0 * tip,
                       stoop=stoop[P.key] * _ramp(tt, t_up, -.08) * (1 - _ramp(tt, t_back, t_lip)))

    def keys(P, Q):
        """the glass's middle (world) and axis at the key poses: hold, dip, clink, cheers, at the lips, tipped"""
        sgn = 1.0 if P is A else -1.0
        to = np.array((sgn, 0.0, 0.0))
        S = _joint_at(P, _stance(P), 'shR')
        front = max(r[2] + r[3] for r in P.st['torso'][2:])
        L = P.hand_len()
        hold = np.array((P.x + sgn * (front + .42), S[1] + .25 * (S[1] - P.z), S[2] + .85 * P.B['upper']))
        dip = hold + DOWN * .07 + to * -.03
        ys = [_joint_at(R, _stance(R), 'shR')[2] for R in (A, B)]
        xc = -d / 2 + d * ra / (ra + rb)
        r_ = GLASS[0] * L
        clink = np.array((xc - sgn * r_ * 1.02, (A.z + B.z) / 2 + .5 * (A.B['shW'] - B.B['shW']) * 0 + sgn * 0.0, sum(ys) / 2 - .05))
        cheers = clink - to * .28 + UP * .12
        cheers[2] = max(cheers[2], S[2] + .02)         # held up, but not in front of the own face
        hc = _joint_at(P, _stance(P), 'headC')
        mouth = hc + to * P.B['headRx'] * .95 + DOWN * P.B['headRy'] * .42
        lips = mouth + to * (r_ + .05) + DOWN * (GLASS[1] * L * (1 - GLASS_HOLD) - .02)
        tipped = mouth + to * (r_ * .7 + .04) + DOWN * (GLASS[1] * L * (1 - GLASS_HOLD) * .8)
        tilt = -to * math.sin(math.radians(32)) + UP * math.cos(math.radians(32))
        return dict(hold=hold, dip=dip, clink=clink, cheers=cheers, lips=lips, tipped=tipped, tilt=tilt, to=to, top=S[2] + .02)
    zc = (A.B['shW'] - B.B['shW']) * .5

    def fd_of(P, inward):
        """the hand's direction: forward and `inward` across the body"""
        sgn = 1.0 if P is A else -1.0
        return _unit(np.array((sgn, 0.0, 0.0)) + P.right() * -inward)

    def attempt(c):
        dz = c
        out, bad = {}, 0.0
        for P, Q in ((A, B), (B, A)):
            k = keys(P, Q)
            k['clink'][1] = zc + dz
            k['cheers'] = k['clink'] - k['to'] * .28 + UP * .12
            k['cheers'][2] = max(k['cheers'][2], k['top'])
            best = None
            for inward in (.35, .15, .55, 0.0, .8):          # the hand's turn across the body that the arm can hold all the way
                W = lambda q, ax=UP: _glass_frame(P, 'R', q, ax, fd_of(P, inward))
                wc, dc, _, _ = W(k['clink'])
                K, sw, gap, ok = _ik_key(P, body(P, Q, 0.0), 'R', wc, prefer=30.0, hand=dc,
                                         also=[W(k['hold'])[0], W(k['dip'])[0], W(k['cheers'])[0]] + ([W(k['lips'])[0]] if sip else [])
                                         + [W(_path_bow(k['dip'], k['clink'], u, .2, _ease_out))[0] for u in (.25, .5, .75)])
                ok2 = True
                if sip:
                    wt, dt, _, _ = W(k['tipped'], k['tilt'])
                    _, _, g2, ok2 = _ik_key(P, body(P, Q, t_tip), 'R', wt, swivel=sw)
                    gap += g2
                b_ = (0 if ok else 1) + (0 if ok2 else .5) + gap
                if best is None or b_ < best[0]:
                    best = (b_, dict(k=k, sw=sw, inward=inward))
                if b_ <= 0:
                    break
            out[P.key] = best[1]
            bad += best[0]
        return dict(keys=out, ok=bad <= 0), bad
    plan = _memo(sc, sip, lambda: _search([dz for dz in (0.0, .1, -.1, .2, -.2, .3, .4, .5, .6)], attempt))
    sc.planned = plan['ok']
    glasses = {}
    for P, Q, late in ((A, B, 0.0), (B, A, .06)):
        kp = plan['keys'][P.key]
        k, sw = kp['k'], kp['sw']
        tt = tau
        ax = UP
        if tt < t_up:
            q = _path_bow(k['hold'], k['dip'], (tt - t_dip) / (t_up - t_dip), 0.0)
        elif tt < 0.0:
            q = _path_bow(k['dip'], k['clink'], (tt - t_up - late) / (-t_up - late), .2, _ease_out)
        elif tt < .05:
            q = k['clink']
        elif tt < t_hold:
            q = _path_bow(k['clink'], k['cheers'], (tt - .05) / (t_back - .05), .03, C.out_cubic)
        elif not sip:
            q = _path_bow(k['cheers'], k['hold'], (tt - t_hold) / .6, .05)
        elif tt < t_lip:
            q = _path_bow(k['cheers'], k['lips'], (tt - t_hold) / (t_lip - t_hold), .1)
        elif tt < t_down:
            u = _ramp(tt, t_lip, t_tip)
            q = _mix(k['lips'], k['tipped'], u)
            ax = _unit(_mix(UP, k['tilt'], u))
        else:
            u = (tt - t_down) / (home - t_down)
            q = _path_bow(k['tipped'], k['hold'], u, .06)
            ax = _unit(_mix(k['tilt'], UP, F.smooth(C.clamp(u * 1.6))))
        P.pose = body(P, Q, tau)
        W, d_, t_, base = _glass_frame(P, 'R', q, ax, fd_of(P, kp['inward']))
        P.arms['R'] = {'at': W, 'swivel': sw}
        P.arms['L'] = {'ang': dict(REST_ARM)}
        P.hand3['R'] = _hand3(_glass_grip(P, 'R'), d_, t_, 1.0)
        glasses[P.key] = (q, ax)
        joy = _ramp(tau, t_up, -.1) * (1 - .5 * _ramp(tau, t_hold, t_lip))
        P.face = _face(_face('neutral', 'happy', .4 + .6 * joy), 'excited', .6 * _bump(tau, -.1, .5))
        if sip and t_lip < tau < t_down + .1:
            P.face = _face('happy', 'enjoy', _ramp(tau, t_lip, t_tip) * (1 - _ramp(tau, t_down - .1, t_down + .1)))
    info = {}

    def late():
        """each glass takes its place from the solved hand that holds it"""
        sc.things = []
        for P in (A, B):
            hd = P.hands['R']
            L = P.hand_len()
            r, h = GLASS[0] * L, GLASS[1] * L
            mid = hd.at(PALM_AT, 0.0, 0.0) + hd.n * (HD.PALM_BOX['half_n'] * L + .006 + r)
            ax = hd.t
            base = mid - ax * h * GLASS_HOLD
            info[P.key] = (base, ax, r, h)
            sc.things.append(dict(draw=lambda ctx, cam, g=(base, ax, r, h): draw_glass(ctx, cam, *g, col=drink),
                                  vols=[O.Capsule(tuple(base + ax * r), tuple(base + ax * (h - r)), r)],
                                  shapes=[HD.Cylinder(base, ax, r, h)], after=[P.key + '.handR']))
        sc.thing = dict(c=(info['a'][0] + info['b'][0]) / 2, size=(2 * info['a'][2], 2 * info['a'][2], info['a'][3]), held_by='both',
                        glasses=dict(info))
    sc.late = [late]
    rim = lambda P, Q: (lambda: info[P.key][0] + info[P.key][1] * info[P.key][3] * .7
                        + _unit(np.array((info[Q.key][0][0] - info[P.key][0][0], info[Q.key][0][1] - info[P.key][0][1], 0.0))) * info[P.key][2])
    sc.point = (glasses['a'][0] + glasses['b'][0]) / 2
    on = 0.0 <= tau <= .05
    sc.contacts = [('glasses', rim(A, B), rim(B, A), on)]
    sc.meets = [('glasses', lambda: HD.Cylinder(*_glass_args(info['a'])), lambda: HD.Cylinder(*_glass_args(info['b'])), on)]
    sc.face_free = {'a', 'b'} if sip and t_lip - .1 < tau < t_down + .25 else set()


def _glass_args(g):
    base, ax, r, h = g
    return base, ax, r, h


def toast(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, sip=True, drink='accent'):
    """Two people toast: each holds a glass with a drink in it (the drink's top stays level as it tips), a small dip,
    the glasses rise on arcs and meet rim to rim at t0 (put the clink's sound at r['hits']), come back a little, then
    each drinks (sip=False: they lower the glass). drink: the brand colour of the drink (one that stands out from
    the place behind). The result's 'thing' has 'glasses' {who: (base, axis, r, h)}. See play()."""
    return play(ctx, 'toast', x, y, height, t, t0, a, b, view, sip=sip, drink=drink)



# ---------------------------------------------------------------------------------------------- two look at one thing
POINT_AT = (6.5, 1.6, -7.4)   # the thing pointed at (world): ahead to the right, toward the lens, above the heads
POINT = _fpose('point')


def gaze(P):
    """where P's solved head points: a unit world direction from the heading, the head's turn and its nod (+ down)"""
    tn, nd = float(P.rig.p.get('turn') or 0.0), float(P.rig.p.get('nod') or 0.0)
    yaw, el = math.radians(P.heading + tn), math.radians(-nd)
    return np.array((math.cos(el) * math.cos(yaw), math.cos(el) * math.sin(yaw), -math.sin(el)))


def _aim(P, pose, target):
    """the head turn and nod (degrees) that point P's face at the world point target, held inside the neck's
    limits: returns (turn, nod)"""
    d = np.asarray(target, float) - _joint_at(P, pose, 'headC')
    turn = (math.degrees(math.atan2(d[1], d[0])) - P.heading + 180.0) % 360.0 - 180.0
    nod = -math.degrees(math.atan2(-d[2], math.hypot(d[0], d[1])))
    return C.clamp(turn, *F.LIMITS['turn']), C.clamp(nod, *F.LIMITS['nod'])


@_move('point')
def _point(sc, tau, at=POINT_AT, hold=1.4):
    """side by side, a sees something, looks, and points at it, the arm up on an arc (out at t0); b turns to a, then
    follows the arm to the thing: from t0 + .35 both heads are on it for the rest of `hold`. Then the arm comes
    down and they turn to each other, pleased"""
    A, B = sc.A, sc.B
    tgt = np.asarray(at, float)
    t_see, t_lift, t_b, t_follow, t_off = -1.3, -.85, -.6, .35, hold
    home = t_off + .9
    sc.start, sc.end = -1.6, home + .4
    sc.hits = [(0.0, 'point')]
    _phase(sc, tau, [(t_see, 'stand'), (t_lift, 'sees it'), (0.0, 'points'), (t_follow, 'look!'), (t_off, 'both look'),
                     (home, 'arm down'), (0, 'together')])
    wide = lambda P: max(max(r[1] for r in P.st['torso']), P.B['shW']) + P.B['wUpper']
    g = wide(A) + wide(B) + .45
    A.x, A.z, A.heading = g / 2, 0.0, 70.0
    B.x, B.z, B.heading = -g / 2, -.2, 55.0
    rest = {P.key: _stance(P) for P in (A, B)}
    on_a = _aim(A, rest['a'], tgt)
    on_b = _aim(B, rest['b'], tgt)
    to_a = _aim(B, rest['b'], _joint_at(A, rest['a'], 'headC'))
    to_b = _aim(A, rest['a'], _joint_at(B, rest['b'], 'headC'))
    S = _joint_at(A, rest['a'], 'shR')
    nm = 'L' if float(np.dot(tgt - S, A.right())) < 0 else 'R'
    S = _joint_at(A, rest['a'], 'sh' + nm)
    u = _unit(tgt - S)

    def head(keys):
        return tuple(_num([(t, k[i], fn) for t, k, fn in keys], tau) for i in (0, 1))

    def plan():
        pose = _stance(A, nod=on_a[1], turn=on_a[0])
        best = None
        for k in (.9, .86, .82, .94):
            K, sw, gap, ok = _ik_key(A, pose, nm, S + u * k * A.reach(), prefer=20.0, hand=u)
            if best is None or (ok and not best[1]) or (ok == best[1] and gap < best[2]):
                best = (K, ok, gap)
            if ok:
                break
        return dict(K=best[0], ok=best[1])
    pl = _memo(sc, (tuple(round(x, 3) for x in tgt), nm), plan)
    sc.planned = pl['ok']
    ta, na = head([(t_see - .05, (0.0, 0.0), None), (t_see + .4, on_a, F.smooth), (t_off + .05, on_a, None),
                   (home + .25, (.6 * to_b[0], .5 * to_b[1]), F.smooth)])
    tb, nb = head([(t_b - .15, (0.0, 0.0), None), (t_b + .4, to_a, F.smooth), (t_follow - .4, to_a, None), (t_follow, on_b, F.smooth),
                   (t_off + .25, on_b, None), (home, (.8 * to_a[0], .6 * to_a[1]), F.smooth)])
    A.pose = _stance(A, nod=na, turn=ta)
    B.pose = _stance(B, nod=nb, turn=tb, lean=2.5 * _ramp(tau, t_b, t_follow) * (1 - _ramp(tau, t_off, home)))
    K = pl['K']
    A.arms[nm] = {'ang': _track([(t_lift, REST_ARM, None), (0.0, K, lambda x: _settle(x, .05)), (t_off, K, None),
                                 (home, REST_ARM, F.smooth)], tau)}
    A.arms['L' if nm == 'R' else 'R'] = {'ang': dict(REST_ARM)}
    B.arms['R'], B.arms['L'] = {'ang': dict(REST_ARM)}, {'ang': dict(REST_ARM)}
    side = 1 if nm == 'R' else -1
    w = _ramp(tau, t_lift + .15, -.1) * (1 - _ramp(tau, t_off, home - .25))
    A.hand3[nm] = _hand3(_fmix(SOFT, POINT, w), u, _thumb_side(u, DOWN, side), w)
    seen = _ramp(tau, t_see - .1, t_see + .3) * (1 - _ramp(tau, t_off, home))
    A.face = _face(_face('neutral', 'surprised', .7 * seen), 'happy', _ramp(tau, t_off, home))
    sb = _ramp(tau, t_follow - .2, t_follow + .2) * (1 - _ramp(tau, t_off, home))
    B.face = _face(_face('neutral', 'excited', .8 * sb), 'happy', _ramp(tau, t_off, home))
    sc.point = tgt
    sc.contacts = []
    on = t_follow <= tau <= t_off
    sc.looks = [('a', tgt, t_see + .4 <= tau <= t_off), ('b', tgt, on)]


def point_at(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, at=POINT_AT, hold=1.4):
    """Side by side, a sees something and points at it (the arm out at t0, on an arc); b turns to a, then follows
    the arm with the eyes until both heads are on the thing (at: a world point, head units: x to the right, z toward
    the lens, y down from the ground; the result's 'contact' is where it is on the screen, to draw it there). After
    `hold` seconds the arm comes down and they turn to each other. See play()."""
    return play(ctx, 'point', x, y, height, t, t0, a, b, view, at=at, hold=hold)


# ---------------------------------------------------------------------------------------------- a pat on the back
BACK_SPOT = (.3, 132.0)    # where a pat lands: how far down the trunk (0 the shoulders, 1 the hips), degrees round from the front by b's right


@_move('back_pat')
def _back_pat(sc, tau, pats=3, spot=BACK_SPOT):
    """both face +X, b ahead and a a step behind (its right shoulder in line with b's back): a's right hand comes up and pats b's
    back by the right shoulder blade (the side the lens sees), the first pat at t0, `pats` pats, rests a beat and
    comes home. b gives forward under each pat and looks back over the shoulder at a, smiling"""
    A, B = sc.A, sc.B
    L = A.hand_len()
    per = .3
    lands = [i * per for i in range(pats)]
    t_up = -.22
    start = t_up - .75
    t_lift = lands[-1] + .45
    t_off = t_lift + .2
    home = t_off + .65
    sc.start, sc.end = start - .05, home + .1
    sc.hits = [(tl, 'pat') for tl in lands]
    sc.snaps = [tl + dt for tl in lands for dt in (0.0, .04)]
    _phase(sc, tau, [(start, 'side by side'), (t_up, 'reach'), (0.0, 'come down'), (lands[-1] + .05, 'pat'),
                     (t_lift, 'rest on it'), (t_off, 'lift off'), (home, 'settle'), (0, 'side by side')])
    h = .2 * A.reach() / 1.9

    def lift(tt):
        """how far off the back the hand is: 1 lifted, 0 on it"""
        if tt <= t_up:
            return 1.0
        if tt < 0:
            return 1 - ((tt - t_up) / -t_up) ** 1.5
        if tt >= t_lift:
            return F.smooth(C.clamp((tt - t_lift) / (t_off - t_lift)))
        if tt < lands[-1]:
            return .6 * math.sin(math.pi * C.clamp((tt % per - .04) / (per - .08))) ** 1.3
        return 0.0

    def press(tt):
        return sum(_bump(tt, tl - .02, tl + .24) for tl in lands)
    on = lambda tt: _ramp(tt, start, t_up) * (1 - _ramp(tt, t_off, home))

    back_look = lambda tt: _ramp(tt, -.25, .45) * (1 - _ramp(tt, t_off + .1, home + .05))

    def body_b(tt, look=(0.0, 0.0)):
        pr = press(tt)
        bl = back_look(tt)
        return _stance(B, lean=2.0 * pr, nod=3.0 * pr + look[1] * bl, turn=look[0] * bl)

    low = .7 * _stoop(A, B)

    def body_a(tt, lean_in, look):
        return _stance(A, lean=lean_in * on(tt), nod=look[1] * on(tt), turn=look[0] * on(tt), stoop=low * on(tt))

    def place(tt):
        """the wrist's place and the hand's frame at tt: the palm on b's back, the fingers up and across it"""
        base = dict(body_b(tt))
        base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
        rb_ = F.Rig(B.st, base, 1.0)
        pt, m, tan, up = _on_trunk(B, rb_, spot[0], spot[1], 1)
        f = _unit(pt - _joint_at(A, _stance(A), 'shR'))       # the forearm's way: the hand follows it, bent up on the back
        f = _unit(f - np.dot(f, m) * m)
        d_ = _unit(f + up * .6)
        t_ = _thumb_side(d_, -m, 1)
        return _wrist_for(pt + m * lift(tt) * h, d_, t_, 1, L, w=A.hand_w()), pt, m, d_, t_
    wide = lambda P: max(max(r[1] for r in P.st['torso']), P.B['shW'])

    def attempt(c):
        back, apart, lean_in = c
        B.x, B.z, B.heading = .0, 0.0, 0.0
        A.x, A.z, A.heading = -back, apart, 0.0
        look = _aim(A, _stance(A), _joint_at(B, _stance(B), 'headC'))
        look = (C.clamp(look[0], -45.0, 45.0), .5 * look[1])
        avoid, _ = _vols_of(B, body_b(0.0), ('torso', 'head'))
        w0, _, _, d0, _ = place(0.0)
        K, sw, gap, ok = _ik_key(A, body_a(0.0, lean_in, look), 'R', w0, prefer=40.0, avoid=avoid, clear=.03,
                                 also=[place(t_up)[0], place(per / 2)[0]], hand=d0)
        Ko, _, g2, ok2 = _ik_key(A, body_a(t_off, lean_in, look), 'R', place(t_off)[0], swivel=sw)
        bad = (0 if ok else 1) + (0 if ok2 else .5) + gap + g2
        return dict(back=back, apart=apart, lean=lean_in, look=look, sw=sw, ok=bad <= 0), bad
    deep = lambda P: max(r[2] + abs(r[3]) for r in P.st['torso'])
    cands = [(deep(A) + deep(B) + gp, z, ln) for gp in (.45, .3, .6, .75) for z in (-.45, -.3, -.6, -.15) for ln in (3.0, 8.0, 14.0)]
    plan = _memo(sc, (pats, spot), lambda: _search(cands, attempt))
    sc.planned = plan['ok']
    B.x, B.z, B.heading = .0, 0.0, 0.0
    A.x, A.z, A.heading = -plan['back'], plan['apart'], 0.0
    sw = plan['sw']
    to_a = (50.0, .5 * _aim(B, _stance(B), _joint_at(A, _stance(A), 'headC'))[1])   # round over the patted (right) shoulder
    B.pose, A.pose = body_b(tau, to_a), body_a(tau, plan['lean'], plan['look'])
    wr, pt, m, d_, t_ = place(tau)
    sc.point = pt
    pa = body_a(tau, plan['lean'], plan['look'])
    if tau < t_up:
        A.arms['R'] = {'ang': _side_path(A, pa, 'R', place(t_up)[0], F.smooth(C.clamp((tau - start) / (t_up - start))), sw, .55)}
    elif tau <= t_off:
        A.arms['R'] = {'at': wr, 'swivel': sw}
    else:
        A.arms['R'] = {'ang': _side_path(A, pa, 'R', place(t_off)[0], 1 - F.smooth(C.clamp((tau - t_off) / (home - t_off))), sw, .55)}
    A.arms['L'] = {'ang': dict(REST_ARM)}
    B.arms['R'], B.arms['L'] = {'ang': dict(REST_ARM)}, {'ang': dict(REST_ARM)}
    w_hand = _ramp(tau, start + .05, t_up - .3) * (1 - _ramp(tau, t_off + .1, home - .2))   # turned up before it nears the back
    A.hand3['R'] = _hand3(_fmix(SOFT, _fmix(FLAT, SOFT, .3 + .4 * lift(tau)), w_hand), d_, t_, w_hand)
    A.face = _face('neutral', 'proud', .3 + .6 * on(tau))
    B.face = _face(_face('neutral', 'happy', .3 + .6 * _ramp(tau, -.1, .5) * (1 - .3 * _ramp(tau, t_off, home))), 'laugh',
                   .5 * sum(_bump(tau, tl, tl + .3) for tl in lands))
    touching = 0.0 <= tau <= t_lift and lift(tau) < 1e-6
    sc.contacts = [('hand on back', lambda: _palm(A.hands['R']), lambda: _on_trunk(B, B.rig, spot[0], spot[1], 1)[0], touching)]


def back_pat(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, pats=3, spot=BACK_SPOT):
    """Side by side, both facing the same way, a a step behind: a's right hand comes up and pats b's back between
    the shoulder blades, the first pat at t0 (`pats` pats; put a sound at each of the result's 'hits'), rests a
    beat and comes home; b gives a little under each pat. spot = (how far down the trunk, degrees round from the
    front). See play()."""
    return play(ctx, 'back_pat', x, y, height, t, t0, a, b, view, pats=pats, spot=spot)

# ---------------------------------------------------------------------------------------------- a hand up
def _planted_of(p):
    """Who.planted from a figure move's '_planted' list (heel, toe or both of each foot)"""
    parts = {'R': set(), 'L': set()}
    for _, q, _h in p.get('_planted', ()):
        parts[q[-1]].add(q[:-1])
    return {nm: ('flat' if len(v) == 2 else v.pop() if v else False) for nm, v in parts.items()}


def _sphere_meet(S, T, ra, rb, drop=None):
    """where two arms from the shoulders S and T hold one hand between them, as straight as ra and rb (each its
    shoulder's distance to it) allow: on the circle where the two spheres meet, straight below the line between the
    shoulders; when they stand so near that this hangs more than `drop` below that line, `drop` below it (the elbows
    bend instead). None when the two cannot reach"""
    S, T = np.asarray(S, float), np.asarray(T, float)
    v = T - S
    D = float(np.linalg.norm(v))
    if D < 1e-6 or ra + rb < D or abs(ra - rb) > D:
        return None
    u = v / D
    a = (D * D + ra * ra - rb * rb) / (2 * D)
    h = math.sqrt(max(ra * ra - a * a, 0.0))
    if drop is not None and h > drop:
        a, h = D * ra / (ra + rb), drop
    n = DOWN - np.dot(DOWN, u) * u
    n = _unit(n) if float(np.linalg.norm(n)) > 1e-6 else np.array((0.0, 1.0, 0.0))
    return S + u * a + n * h


def _toe_up(P, p, nm):
    """lift the swinging foot nm of pose p (its leg given by angles) so its toe stays out of the floor: figure's
    kneel_down swings the back foot through it as the foot tips onto its ball (by up to a tenth of a head)"""
    r = F.Rig(P.st, p, 1.0)
    pen = max(float(r.J['toe' + nm][2]), float(r.J['heel' + nm][2]))
    if pen <= 0.0:
        return p
    ank = r.J['ankle' + nm]
    leg = p['leg' + nm]
    F._put_foot(P.st, p, nm, float(ank[0]), float(ank[2]) - pen, leg['ankle'] + leg['flex'] - leg['knee'])
    return p


HELP_PULL = -6.0           # the helper's trunk leans this far back (degrees) at the height of the pull
HELP_STEP = .22             # the helper's brace: a step back of this share of the leg, half before the pull
HELP_STRAIGHT = (.975, .8)  # how far the two arms reach (a share of each one's reach) while it pulls, and once up


@_move('help_up')
def _help_up(sc, tau, _plan=None):
    """b kneels on one knee; a stands before b, leans in and offers the right hand; b's right hand comes up off the
    knee and the palms meet at t0, the fingers close; a sets the feet (the knees give), then leans back and pulls,
    the arms straight with the weight, while b rises over the front foot and steps up beside it (figure.kneel_down
    run backward); both settle, a little rock back, the hands let go and come home"""
    A, B = sc.A, sc.B
    t_a0, t_b0 = -1.2, -.85
    t_set, t_r0, t_r1, t_s1 = .15, .32, .92, 1.38
    t_rel, home = 1.85, 2.55
    t_f0, t_f1, t_g0, t_g1 = -.02, t_r0, t_s1 + .05, t_rel + .1    # a's brace: the left foot back, the right beside it
    start = -1.35
    sc.start, sc.end = start, home + .1
    sc.hits = [(0.0, 'clasp'), (t_r0, 'pull'), (t_s1, 'up')]
    _phase(sc, tau, [(t_a0, 'kneels'), (-.3, 'offer'), (0.0, 'reach'), (t_r0, 'grip'), (t_r1, 'pull'), (t_s1, 'step up'),
                     (t_rel, 'settle'), (home, 'let go'), (0, 'stand')])
    ts = F.KNEEL_STEP
    La, Lb = A.hand_len(), B.hand_len()
    ra, rb = A.reach() + PALM_AT * La, B.reach() + PALM_AT * Lb

    def kneel_u(tt):
        """figure.kneel_down's u for b at tt: 1 kneeling, ts with the hips up over the front foot, 0 standing"""
        if tt <= t_r0:
            return 1.0
        if tt <= t_r1:
            return _mix(1.0, ts, (tt - t_r0) / (t_r1 - t_r0))
        return _mix(ts, 0.0, C.clamp((tt - t_r1) / (t_s1 - t_r1)))

    def up(tt):
        """how far b is up, 0 kneeling .. 1 standing"""
        return 1.0 - kneel_u(tt)

    def lean_a(tt):
        """a's trunk: in over b to reach, a little lower as the feet set, back with the weight, a rock and home"""
        return _num([(start, 0.0, None), (t_a0 + .15, 0.0, None), (-.1, 16.0, F.smooth), (t_set, 13.0, F.smooth),
                     (t_r0 + .05, 9.0, F.smooth), ((t_r0 + t_r1) / 2 + .05, HELP_PULL, F.smooth), (t_s1, -1.5, F.smooth),
                     (t_s1 + .25, -3.0, F.smooth), (t_rel, 0.0, F.smooth)], tt)

    def knees_a(tt):
        """how far a's knees give (the set before the pull, once the braced foot is down), 0..1"""
        return _num([(t_f1 - .06, 0.0, None), (t_r0 + .16, 1.0, F.smooth), (t_r1, .6, F.smooth), (t_s1 + .2, 0.0, F.smooth)], tt)

    La_leg = A.B['thigh'] + A.B['shin']

    def body_b(tt, plan):
        """b's pose at tt, set in the world: kneeling, then getting up (figure.kneel_down run backward)"""
        p = F.kneel_down(B.st, kneel_u(tt))
        planted = _planted_of(p)
        fwd = p['_fwd']
        B.x, B.z, B.heading = plan['d'] / 2 - fwd, plan['off'], 180.0
        q = {kk: v for kk, v in p.items() if not kk.startswith('_')}
        if not planted['L']:
            _toe_up(B, q, 'L')
        q['lean'] = q['lean'] + 6.0 * _bump(tt, t_r0, t_s1)                # into the rise, over the front foot
        B.planted = planted
        return q

    sd = HELP_STEP * La_leg

    def body_a(tt, plan):
        """a's pose at tt, set in the world: the left foot steps back to brace (half a step, the hips between the
        feet), held through the pull, and the right foot comes back beside it once b is up"""
        k = knees_a(tt)
        lean = lean_a(tt)
        if tt <= t_f0:
            p, x = _stance(A, lean=lean, drop=STAND_DROP * La_leg + .045 * La_leg * k), 0.0
        else:
            u = .5 * _ramp(tt, t_f0, t_f1) + .5 * _ramp(tt, t_g0, t_g1)
            p, x = _step(A, u, -sd, 'L', lean)
            p['drop'] = max(p['drop'], STAND_DROP * La_leg + .045 * La_leg * k)
        A.x, A.z, A.heading = -plan['d'] / 2 + x, -plan['off'], 0.0
        return p

    def clasp_at(tt, plan, pa, pb):
        """where the palms meet at tt (world), the arms as straight as they pull"""
        Sa, Sb = _joint_at(A, pa, 'shR'), _joint_at(B, pb, 'shR')
        k = _mix(HELP_STRAIGHT[0], HELP_STRAIGHT[1], F.smooth(C.clamp((tt - (t_r1 + t_s1) / 2) / (t_rel - (t_r1 + t_s1) / 2))))
        k = _mix(plan['k0'], k, _ramp(tt, t_set, t_r0 + .2))
        k = max(k, 1.002 * float(np.linalg.norm(Sb - Sa)) / (ra + rb))     # never shorter than the two can stretch
        return None if k > .995 else _sphere_meet(Sa, Sb, k * ra, k * rb, .75 * min(A.B['upper'], B.B['upper']))

    def frames_at(pa, pb):
        """the clasp's two hands, tipped along the line between the two shoulders (a's points down to b kneeling)"""
        v = _joint_at(B, pb, 'shR') - _joint_at(A, pa, 'shR')
        rise = C.clamp(-math.degrees(math.atan2(v[2], abs(v[0]))) * .8, -50.0, 30.0)
        return _clasp_frames(rise=rise)

    def wrists(tt, plan):
        pa, pb = body_a(tt, plan), body_b(tt, plan)
        Cc = clasp_at(tt, plan, pa, pb)
        if Cc is None:
            return None
        fr = frames_at(pa, pb)
        return pa, pb, Cc, fr, _wrist_for(Cc, fr[0][0], fr[0][1], 1, La), _wrist_for(Cc, fr[1][0], fr[1][1], 1, Lb)

    def stretch(tt, plan):
        """the two right shoulders' distance at tt over what the two arms reach"""
        pa, pb = body_a(tt, plan), body_b(tt, plan)
        return float(np.linalg.norm(_joint_at(B, pb, 'shR') - _joint_at(A, pa, 'shR'))) / (ra + rb)

    def attempt(c):
        kp, off, k0 = c
        plan = dict(d=.5 * (ra + rb), off=off, k0=k0)
        for _ in range(5):                 # stand so far apart that the arms are nearly straight at the height of the pull
            tt = max(HELP_PEAK, key=lambda t_: stretch(t_, plan))
            pa, pb = body_a(tt, plan), body_b(tt, plan)
            v = _joint_at(B, pb, 'shR') - _joint_at(A, pa, 'shR')
            want = kp * (ra + rb)
            dx = math.sqrt(max(want * want - v[1] ** 2 - v[2] ** 2, 0.0))
            plan['d'] += dx - abs(float(v[0]))
        bad = 0.0
        w0 = wrists(0.0, plan)
        if w0 is None:
            return dict(plan, ok=False, keys={}, sw={}), 9.0
        pa, pb, Cc, fr, wa, wb = w0
        Ka, swa, ga, oka = _ik_key(A, pa, 'R', wa, prefer=30.0, hand=fr[0][0])
        Kb, swb, gb, okb = _ik_key(B, pb, 'R', wb, prefer=40.0, hand=fr[1][0])
        bad += (0 if oka else 1) + (0 if okb else 1) + ga + gb
        # the elbows' swivels, a key every few tenths of a second: each the one nearest the last that works there,
        # a smooth curve through them (the elbow turns as the body under it moves, never in a jump), then checked
        # between the keys
        sws = {'a': [(0.0, swa)], 'b': [(0.0, swb)]}
        for tk in HELP_KEYS[1:]:
            w = wrists(tk, plan)
            if w is None:
                bad += 1
                continue
            for P, pose_, wr_, i in ((A, w[0], w[4], 0), (B, w[1], w[5], 1)):
                _, sw_, g_, ok_ = _ik_key(P, pose_, 'R', wr_, prefer=sws[P.key][-1][1], hand=w[3][i][0])
                sws[P.key].append((tk, sw_))
                bad += (0 if ok_ else .5) + g_
        plan['sw'] = sws
        for t0_, t1_ in zip(HELP_KEYS, HELP_KEYS[1:]):
            tt = (t0_ + t1_) / 2
            w = wrists(tt, plan)
            if w is None:
                bad += 1
                continue
            pa_, pb_, _, _, wa_, wb_ = w
            bad += sum(0 if _ik_key(P, pose_, 'R', wr_, swivel=swivel(P, tt, plan))[3] else .5
                       for P, pose_, wr_ in ((A, pa_, wa_), (B, pb_, wb_)))
        return dict(plan, ok=bad <= 0, keys=dict(a=(Ka, swa), b=(Kb, swb))), bad

    def swivel(P, tt, plan):
        """P's elbow swivel at tt, on a smooth curve through the plan's keys"""
        return _curve(plan['sw'][P.key], tt)
    HELP_PEAK = (t_r0 + .1, (t_r0 + t_r1) / 2, t_r1 - .1)
    HELP_KEYS = (0.0, t_set, t_r0 + .1, (t_r0 + t_r1) / 2, t_r1, (t_r1 + t_s1) / 2, t_s1, (t_s1 + t_rel) / 2, t_rel)
    sw_ = (A.B['shW'] + B.B['shW']) / 2               # each stands a little to the own left: the right hands meet straight
    cands = [(kp, sw_ * o, k0) for kp in (.95, .93, .97, .9, .87, .84, .8) for o in (1.0, .8, 1.2, .6, 1.4, 1.6)
             for k0 in (.93, .88, .97)]
    plan = _plan or _memo(sc, 'help', lambda: _search(cands, attempt))
    sc.planned = plan['ok']
    pa, pb = body_a(tau, plan), body_b(tau, plan)
    A.pose, B.pose = pa, pb
    planted_b = dict(B.planted)
    w = wrists(min(max(tau, 0.0), t_rel), plan)
    Ka, swa = plan['keys'].get('a', (dict(REST_ARM), 30.0))
    Kb, swb = plan['keys'].get('b', (dict(REST_ARM), 40.0))
    knee = dict(F.kneel_down(B.st, 1.0)['armR'])
    knee = {kk: knee[kk] for kk in ('flex', 'abd', 'elbow', 'twist')}
    knee['flex'] += 8.0                         # the hand on top of the front knee (in the knee, from the far side the
                                                # leg and the hand would hide each other in a ring)
    if tau < 0.0:
        A.arms['R'] = {'ang': _track([(t_a0, REST_ARM, None), (t_a0 + .3, dict(flex=-6, abd=9, elbow=24, twist=0), F.smooth),
                                      (-.08, Ka, F.smooth), (0.0, Ka, None)], tau)}
        B.arms['R'] = {'ang': _track([(t_b0, knee, None), (t_b0 + .25, _ang_mix(knee, dict(flex=10, abd=10, elbow=70, twist=0), .5), F.smooth),
                                      (0.0, Kb, F.smooth)], tau)}
    elif tau <= t_rel and w is not None:
        A.arms['R'] = {'at': w[4], 'swivel': swivel(A, tau, plan)}
        B.arms['R'] = {'at': w[5], 'swivel': swivel(B, tau, plan)}
    else:
        wr = wrists(t_rel, plan)
        swa, swb = swivel(A, t_rel, plan), swivel(B, t_rel, plan)
        if tau <= t_rel + .2 or wr is None:
            A.arms['R'] = {'at': wr[4], 'swivel': swa} if wr else {'ang': dict(REST_ARM)}
            B.arms['R'] = {'at': wr[5], 'swivel': swb} if wr else {'ang': dict(REST_ARM)}
        else:
            Ke_a = _ik_key(A, body_a(t_rel + .2, plan), 'R', wr[4], swivel=swa)[0]
            Ke_b = _ik_key(B, body_b(t_rel + .2, plan), 'R', wr[5], swivel=swb)[0]
            A.arms['R'] = {'ang': _track([(t_rel + .2, Ke_a, None), (home, REST_ARM, _settle)], tau)}
            B.arms['R'] = {'ang': _track([(t_rel + .2, Ke_b, None), (home, REST_ARM, _settle)], tau)}
    B.pose = body_b(tau, plan)                  # again: wrists() moved b about while it looked ahead
    B.planted = planted_b
    A.pose = body_a(tau, plan)
    A.arms['L'] = {'ang': _ang_mix(REST_ARM, dict(flex=-8, abd=14, elbow=24, twist=0), _ramp(tau, t_a0, -.2) * (1 - _ramp(tau, t_s1, home)))}
    B.arms['L'] = {'ang': {kk: B.pose['armL'].get(kk, 0.0) for kk in ('flex', 'abd', 'elbow', 'twist')}}
    # heads: each looks at the other's face
    ha, hb = _joint_at(A, A.pose, 'headC'), _joint_at(B, B.pose, 'headC')
    ta, na = _aim(A, A.pose, hb)
    tb, nb = _aim(B, B.pose, ha)
    look = _ramp(tau, start, t_b0)
    A.pose['nod'], A.pose['turn'] = na * look, 0.0
    B.pose['nod'], B.pose['turn'] = nb * _ramp(tau, start, t_b0 + .3), 0.0
    fing = _clasp_fingers(La, A.hand_w(), Lb, B.hand_w())
    w_open_a = _ramp(tau, t_a0 + .3, -.25)
    w_open_b = _ramp(tau, t_b0 + .2, -.15)
    w_close = _ramp(tau, 0.0, .15) * (1 - _ramp(tau, t_rel, t_rel + .15))
    w_back = _ramp(tau, t_rel + .15, t_rel + .5)
    tw = min(max(tau, 0.0), t_rel)
    fr = frames_at(body_a(tw, plan), body_b(tw, plan))
    A.pose, B.pose = body_a(tau, plan), body_b(tau, plan)
    B.planted = planted_b
    for P, i, w_open, aim0 in ((A, 0, w_open_a, t_a0 + .4), (B, 1, w_open_b, t_b0 + .3)):
        fp = _fmix(_fmix(_fmix(SOFT, FLAT, w_open), fing[i], w_close), SOFT, w_back)
        aim = _ramp(tau, aim0, -.06) * (1 - _ramp(tau, t_rel + .1, t_rel + .45))
        d, t_ = fr[i][0], fr[i][1]
        if P is B:                              # b's hand lies on the knee, palm down, until it comes up to reach
            s_ = _ramp(tau, t_b0, -.06)
            d0 = _unit(B.wdir(np.array((1.0, 0.0, .9))))
            t0_ = _thumb_side(d0, DOWN, 1)
            d, t_ = _unit(_mix(d0, _unit(d), s_)), _unit(_mix(t0_, _unit(t_), s_))
            aim = 1.0 - _ramp(tau, t_rel + .1, t_rel + .45)
        P.hand3['R'] = _hand3(fp, d, t_, aim)
    effort = _bump(tau, t_r0 - .05, t_s1)
    A.face = _face(_face(_face('neutral', 'happy', .5 * look), F.EFFORT['strain'], .55 * effort), 'happy',
                   .8 * _ramp(tau, t_s1, t_s1 + .4))
    B.face = _face(_face(_face('neutral', 'sad', .3 * (1 - _ramp(tau, -.4, 0.0))), F.EFFORT['strain'], .7 * effort), 'laugh',
                   .7 * _ramp(tau, t_s1 - .05, t_s1 + .35) * (1 - .4 * _ramp(tau, t_rel, home)))
    sc.point = w[2] if w is not None else (_joint_at(A, A.pose, 'shR') + _joint_at(B, B.pose, 'shR')) / 2
    on = 0.0 <= tau <= t_rel + .05
    sc.contacts = [('palms', lambda: _palm(A.hands['R']), lambda: _palm(B.hands['R']), on)]
    sc.meets = [('palms', ('a', 'R'), ('b', 'R'), on)]
    if kneel_u(tau) > ts + 1e-6 or tau < t_r0:
        sc.contacts.append(('knee on the floor', lambda: B.J('kneeL') + DOWN * .5 * B.B['wKnee'],
                            lambda: B.J('kneeL') * np.array((1.0, 1.0, 0.0)), kneel_u(tau) > .999))
    sc.pull = ('a', 'R', t_r0 + .1 <= tau <= t_r1)


def help_up(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0):
    """a helps b up off the floor: b kneels on one knee, a leans in and offers the right hand, the palms meet at t0
    and close, a sets the feet and leans back to pull with the weight while b rises over the front foot and steps
    up; both settle, let go and the arms come home. The result's 'hits' are the clasp, the pull and b standing.
    See play()."""
    return play(ctx, 'help_up', x, y, height, t, t0, a, b, view)


# ---------------------------------------------------------------------------------------------- carried between two
CARRY_CADENCE = 1.6        # steps a second of two who carry a thing between them (slower than a stroll)
CARRY_STEP = .8            # their shared step: this share of the shorter one's own (figure.STEP of the leg)
CARRY_TILT = 35.0          # the hands on the box's sides point this far below level (degrees)
CARRY_LEAN = {'a': 3.0, 'b': 1.0}       # the trunks while they walk: the one going forward leans in a little
CARRY_SQUATS = [(lean, drop, back) for drop in (.22, .3, .38, .45) for lean in (40.0, 50.0, 30.0, 58.0)
                for back in (.3, .45, .15)]   # how they bend to the box on the floor: (trunk, hips down, hips back)
CARRY_GRIP = .25          # the palms hold the box's sides this share of its height above its middle


def _carry_box(A, B, size):
    """the box two carry between them: (length along the pair, width across, height) in head units"""
    if size is not None:
        return tuple(float(x) for x in size)
    return (3.2, A.B['shW'] + B.B['shW'], min(A.B['torso'], B.B['torso']))


def _bend_to(P, p, s, sq):
    """pose p bent down toward the floor by s = 0..1 of the squat sq = (trunk lean, hips down as a share of the
    leg, hips back as a share of the thigh): the knees bend, the trunk leans in, the hips go back over the heels and
    the feet stay where they are. Returns (pose, how far back the hips went)"""
    if s <= 0.0:
        return p, 0.0
    lean, drop, back = sq
    B = P.B
    q = dict(p)
    q['lean'] = p['lean'] + lean * s
    q['drop'] = p['drop'] + drop * (B['thigh'] + B['shin']) * s
    fb = back * B['thigh'] * s
    for nm in 'RL':
        f, y, pitch = p['foot' + nm]
        q['foot' + nm] = (f + fb, y, pitch)
    return q, fb


@_move('carry')
def _carry(sc, tau, steps=4, size=None, thing=None, follow=False, _plan=None):
    """a and b carry a box between them, each holding an end by its two sides (palms in, fingers down): the box
    stands on the floor between them; both bend down to it together, take it, and stand up with it, the box level;
    then they walk it along +X in step, a forwards and b backwards (one shared step, a footfall together every
    1 / CARRY_CADENCE s, the first at t0), stop, bend and set it down together, let go and stand up. size =
    (length, width, height) in head units (default from their shoulders); thing(ctx, info) draws it (default a
    parcel, see hand_over). follow=True keeps the pair where it is on the screen (the ground moves)."""
    A, B = sc.A, sc.B
    bl, bw, bh = _carry_box(A, B, size)
    dims = {'w': bw}                      # the width the plan settles on (wider for a body the arms must go round)
    legs = {P.key: P.B['thigh'] + P.B['shin'] for P in (A, B)}
    step = CARRY_STEP * F.STEP * min(legs.values())
    T = 1.0 / CARRY_CADENCE
    v = step / T
    Ts = .75 * T
    t_w0, t_w1 = -Ts, steps * T + Ts
    t_l1 = t_w0 - .1                      # standing, the box at its height
    t_l0 = t_l1 - 1.3                     # the box leaves the floor
    t_g = t_l0 - .25                      # the hands are on it
    t_b0 = t_g - 1.4                      # they bend down to it
    start = t_b0 - .3
    t_s0 = t_w1 + .1                      # down again
    t_s1 = t_s0 + 1.3                     # the box is on the floor
    t_r = t_s1 + .25                      # the hands come off
    t_u = t_r + 1.2                       # standing
    sc.start, sc.end = start, t_u + .2
    sc.hits = [(t_l0, 'lift')] + [(i * T, 'step') for i in range(steps + 1)] + [(t_s1, 'down')]
    _phase(sc, tau, [(t_b0, 'stand'), (t_g, 'bend'), (t_l0, 'take hold'), (t_w0, 'lift'), (t_w1, 'walk'), (t_s1, 'set down'),
                     (t_r, 'let go'), (t_u, 'stand up'), (0, 'stand')])
    La, Lb = A.hand_len(), B.hand_len()
    tilt = math.radians(CARRY_TILT)

    def lift_u(tt):
        """the box: 0 on the floor .. 1 carried"""
        return _ramp(tt, t_l0, t_l1) * (1 - _ramp(tt, t_s0, t_s1))

    def bend_s(tt):
        """how far down both are: 0 standing .. 1 at the box on the floor"""
        if tt < t_l0:
            return _ramp(tt, t_b0, t_g - .1)
        if tt < t_s1:
            return 1.0 - lift_u(tt)
        return 1.0 - _ramp(tt, t_r, t_u)

    def walked(tt):
        """how far the two (and the box) have come at tt, and how much they walk: (distance, weight 0..1)"""
        return _walk_on(min(max(tt, t_w0), t_w1), v, T, steps, True, True)

    def body(P, tt, plan):
        """P's pose at tt, set in the world"""
        dist, w = walked(tt)
        ld = dist if P is A else -dist
        g = _gait(P, ld, step, CARRY_LEAN[P.key] + plan['stoop'][P.key])
        c = (ld / (2 * step)) % 1.0
        p = _blend_stand(P, g, w, 'R' if c >= .5 else 'L')
        p['lean'] += plan['stoop'][P.key] * (1 - w) * _ramp(tt, t_l0, t_l1) * (1 - _ramp(tt, t_s0, t_s1))
        p, fb = _bend_to(P, p, bend_s(tt), plan['sq'][P.key])
        sgn = 1.0 if P is A else -1.0
        P.x, P.z, P.heading = dist - sgn * (bl / 2 + plan['gap'][P.key] + fb), 0.0, (0.0 if P is A else 180.0)
        return p

    def centre(tt, plan):
        """the box's middle (world) at tt"""
        return np.array((walked(tt)[0], 0.0, _mix(-bh / 2, plan['H'], lift_u(tt))))

    def frame(P, nm):
        """hand nm of P on the box: its direction, thumb side and the palm's place about the box's middle"""
        side = 1 if nm == 'R' else -1
        fw, rt = P.fwd(), P.right()
        d = _unit(fw * math.cos(tilt) + DOWN * math.sin(tilt))
        n = -side * rt
        t = _thumb_side(d, n, side)
        inset = .32 * P.hand_len() + .06
        return d, t, -fw * (bl / 2 - inset) + side * rt * (dims['w'] / 2) + UP * CARRY_GRIP * bh

    def wrist(P, nm, c):
        d, t, off = frame(P, nm)
        return _wrist_for(c + off, d, t, 1 if nm == 'R' else -1, P.hand_len())

    def plan_one(P, plan):
        """P's gap to the box's end and squat, and the arm keys: the first that work, else the least bad"""
        front = max(r[2] + r[3] for r in P.st['torso'][2:])
        inset = .32 * P.hand_len() + .06
        sgn = 1.0 if P is A else -1.0
        best = None
        for stoop, sq in ((st_, sq_) for st_ in (0.0, 10.0, 18.0) for sq_ in CARRY_SQUATS):
            for gk in (1.0, 1.25, 1.5):
                gap = max(front + .08, gk * .42 * P.reach() - inset)
                trial = dict(plan, gap=dict(plan['gap'], **{P.key: gap}), sq=dict(plan['sq'], **{P.key: sq}),
                             stoop=dict(plan['stoop'], **{P.key: stoop}))
                pose_dn = body(P, t_g, trial)
                c_dn = centre(t_g, trial)
                knee = max(sgn * _joint_at(P, pose_dn, 'knee' + f)[0] for f in 'RL')
                pen = knee + .5 * P.B['wKnee'] + .04 - sgn * (c_dn[0] - sgn * bl / 2)
                if pen > 0:                          # stand back so far that the knees stay out of the box's end
                    gap += pen
                    trial['gap'][P.key] = gap
                    pose_dn = body(P, t_g, trial)
                lg = F.Log()
                F.Rig(P.st, dict(pose_dn), 1.0, lg)
                if lg.clamped:
                    break
                bad, keys = 0.0, {}
                c_up = centre(t_w0, trial)
                pose_up = body(P, t_w0, trial)
                for nm in 'RL':                       # (body() sets P where it stands at that moment)
                    body(P, t_g, trial)
                    Kd, swd, g1, ok1 = _ik_key(P, pose_dn, nm, wrist(P, nm, c_dn), prefer=35.0, hand=frame(P, nm)[0])
                    body(P, t_w0, trial)
                    Ku, swu, g2, ok2 = _ik_key(P, pose_up, nm, wrist(P, nm, c_up), prefer=swd, hand=frame(P, nm)[0])
                    bad += (0 if ok1 else 1) + (0 if ok2 else 1) + g1 + g2
                    keys[nm] = (Kd, swd, swu)
                if bad <= 0:                 # on the way up, and walking: the swivel eased from the one to the other
                    for tt in ([_mix(t_l0, t_l1, k / 16) for k in range(1, 17)] + [.5 * T, 1.5 * T]
                               + [_mix(t_s0, t_s1, k / 16) for k in range(17)]):
                        pose_ = body(P, tt, trial)
                        c_ = centre(tt, trial)
                        u = lift_u(tt)
                        for nm in 'RL':
                            sw_ = _mix(keys[nm][1], keys[nm][2], u)
                            bad += 0 if _ik_key(P, pose_, nm, wrist(P, nm, c_), swivel=sw_)[3] else .5
                if best is None or bad < best[0]:
                    best = (bad, gap, sq, keys, stoop)
                if bad <= 0:
                    return best
        return best

    def make_plan():
        # the box at a height between the two: each would carry it on straight arms a little forward
        hs = []
        for P in (A, B):
            S = _joint_at(P, _stance(P), 'shR')
            hs.append(S[2] + .9 * P.reach() * math.cos(math.radians(28.0)) - .1 * P.hand_len())
        widths = [bw] if size is not None else [bw, 1.15 * bw, 1.3 * bw, max(bw, F.lift_box(A.st)[0], F.lift_box(B.st)[0])]
        best = None
        for w_ in widths:                 # as narrow as both can hold it: wider where an arm must go round a belly
            dims['w'] = w_
            plan = dict(H=sum(hs) / 2, w=w_, gap={'a': 0.0, 'b': 0.0}, sq={'a': CARRY_SQUATS[0], 'b': CARRY_SQUATS[0]}, keys={},
                        stoop={'a': 0.0, 'b': 0.0})
            bad = 0.0
            for P in (A, B):
                r = plan_one(P, plan)
                bad += r[0]
                plan['gap'][P.key], plan['sq'][P.key], plan['keys'][P.key], plan['stoop'][P.key] = r[1], r[2], r[3], r[4]
            plan['ok'] = bad <= 0
            if best is None or bad < best[0]:
                best = (bad, plan)
            if bad <= 0:
                break
        return best[1]
    plan = _plan or _memo(sc, ('carry', round(bl, 4), round(bw, 4), round(bh, 4), steps), make_plan)
    sc.planned = plan['ok']
    dims['w'] = bw = plan['w']
    c = centre(tau, plan)
    holding = t_g - .1 <= tau <= t_r + .05
    for P in (A, B):
        P.pose = body(P, tau, plan)
    near_w = lambda P, nm, c_: wrist(P, nm, c_ + (1 if nm == 'R' else -1) * P.right() * .18 + UP * .12)
    for P in (A, B):
        for nm in 'RL':
            Kd, swd, swu = plan['keys'][P.key][nm]
            sw = _mix(swd, swu, lift_u(tau))
            if holding:
                P.arms[nm] = {'at': wrist(P, nm, c), 'swivel': sw}
                continue
            tk = t_g - .1 if tau < t_g else t_r + .05
            pose_k = body(P, tk, plan)
            ck = centre(tk, plan)
            Kn = _ik_key(P, pose_k, nm, near_w(P, nm, ck), swivel=swd)[0]
            Kh = _ik_key(P, pose_k, nm, wrist(P, nm, ck), swivel=swd)[0]
            if tau < t_g:
                P.arms[nm] = {'ang': _track([(t_b0, REST_ARM, None), (t_g - .35, Kn, F.smooth), (t_g - .1, Kh, F.smooth)], tau)}
            else:
                P.arms[nm] = {'ang': _track([(t_r + .05, Kh, None), (t_r + .3, Kn, F.smooth), (t_u, REST_ARM, _settle)], tau)}
    for P in (A, B):
        P.pose = body(P, tau, plan)            # again: the keys above moved P about
    # the hands: open as they come, flat on the sides while they hold, soft again after
    w_in = _ramp(tau, t_b0 + .2, t_g - .2)
    w_out = _ramp(tau, t_r, t_r + .35)
    aim = _ramp(tau, t_b0 + .3, t_g - .1) * (1 - _ramp(tau, t_r + .1, t_r + .5))
    for P in (A, B):
        for nm in 'RL':
            d, t_, _ = frame(P, nm)
            P.hand3[nm] = _hand3(_fmix(_fmix(SOFT, FLAT, w_in), SOFT, w_out), d, t_, aim)
    # heads: each to the other's face; down to the box as they bend
    for P, Q in ((A, B), (B, A)):
        tn, nd = _aim(P, P.pose, _joint_at(Q, Q.pose, 'headC'))
        dn = bend_s(tau)
        P.pose['nod'] = _mix(nd, 28.0, dn)
        P.pose['turn'] = 0.0
    effort = _bump(tau, t_g - .1, t_l1 + .1) + _bump(tau, t_s0 - .1, t_s1 + .1)
    for P in (A, B):
        P.face = _face(_face('neutral', 'happy', .5), F.EFFORT['strain'], .45 * effort)
    draw = thing or _parcel
    hx, hz, hy = bl / 2, bw / 2, bh / 2
    info = dict(size=(bl, bw, bh))

    def late():
        info.update(c=c, held_by='both' if holding else None, box=(c[0] - hx, c[0] + hx, c[1] - hz, c[1] + hz, c[2] - hy, c[2] + hy))
        sc.thing = info
        o = (c[0] - hx, c[1] - hz, c[2] - hy)
        holders = ['a.handR', 'a.handL', 'b.handR', 'b.handL'] if holding else []
        sc.things = [dict(draw=lambda ctx, cam: draw(ctx, dict(info, cam=cam, k=sc.k, screen=sc.screen)),
                          vols=[O.Box(o, (2 * hx, 0, 0), (0, 2 * hz, 0), (0, 0, 2 * hy))],
                          shapes=[HD.Box(c, ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)), (hx, hz, hy), .012)], after=holders)]
    sc.late = [late]
    sc.point = c + UP * hy
    on_side = lambda P, nm: (lambda: centre(tau, plan) + frame(P, nm)[2])
    sc.contacts = [('%s %s palm on the box' % (P.key, nm), (lambda P=P, nm=nm: _palm(P.hands[nm])), on_side(P, nm), holding)
                   for P in (A, B) for nm in 'RL']
    floor = lift_u(tau) <= 0.0
    sc.contacts.append(('the box on the floor', lambda: c + DOWN * hy, lambda: c * np.array((1.0, 1.0, 0.0)), floor))
    sc.level = ('a', 'b') if holding and not floor else None
    sc.moved = walked(tau)[0]
    sc.follow = follow


def carry(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, steps=4, size=None, thing=None, follow=False):
    """a and b carry a box between them: both bend to it on the floor and take it by its sides, stand up with it
    level, walk it `steps` steps along the pair's +X in step (a forwards, b backwards; the first footfall at t0, a
    step every 1 / CARRY_CADENCE s), then set it down together, let go and stand. The result's 'hits' are the
    lift, the footfalls and the box down; 'moved' says how far they came (px); 'thing' where the box is (see
    hand_over for thing and its info); follow=True keeps the pair at (x, y) (move the ground by 'moved'). See
    play()."""
    return play(ctx, 'carry', x, y, height, t, t0, a, b, view, steps=steps, size=size, thing=thing, follow=follow)

# ---------------------------------------------------------------------------------------------- across a table
TABLE_SLAB = .1            # a table top's thickness (head units)
TABLE_LEG = .13            # a table or chair leg's square side
PASS_LEAN = 20.0           # how far a seated one leans in (degrees past the seated pose) to reach the middle
PASS_BOW = .1              # how far a slide across the table bows out to the slider's right, a share of its length
PASS_HANG = 16.0           # the free arm hangs by the chair, this far out from the side (degrees)


def _seated(P):
    """P's seated pose (figure's 'sit-chair'), its rig's joints (P's frame) and its own numbers: (pose, rig, dict of
    seat height, seat's back and front, the knees' top and front, the trunk's back, the hips' half width)"""
    key = ('seated', P.uid)
    if key not in _CACHE:
        p = F.named('sit-chair', P.st)
        r = F.Rig(P.st, p, 1.0)
        B = P.B
        J = lambda n: r.J[n]
        hip = -J('hipR')[2]
        knee = J('kneeR')
        back = max(rw[2] - rw[3] for rw in P.st['torso'])
        _CACHE[key] = (p, dict(seat=hip - .5 * B['wThigh'], seat_back=-back - .02, seat_front=.62 * B['thigh'],
                               knee_top=-knee[2] + .5 * B['wKnee'], knee_x=knee[0], back=back,
                               half=max(abs(J('hipR')[1]), abs(J('hipL')[1])) + .5 * B['wThigh'],
                               elbow=-J('elbowR')[2]))
    p, nums = _CACHE[key]
    return dict(p), nums


def _furniture(sc, parts):
    """furniture as things of the scene, one box each (so a leg in front of a shin and one behind it are each painted
    in their own place): parts = [(name, (x0, x1, y0, y1, z0, z1) in the world, colour name)]"""
    out = []
    for name, (x0, x1, y0, y1, z0, z1), col in parts:
        def draw(ctx, cam, bx=(x0, x1, y0, y1, z0, z1), col=col):
            WD.box(ctx, cam, bx[0], bx[1], bx[2], bx[3], bx[4], bx[5], WD._tone(col))
        out.append(dict(draw=draw, vols=[O.Box((x0, y0, z0), (x1 - x0, 0, 0), (0, y1 - y0, 0), (0, 0, z1 - z0))],
                        shapes=[HD.Box(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)),
                                       ((x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2), .005)], name=name))
    return out


@_move('pass_across')
def _pass_across(sc, tau, size=(.95, .7, .16), thing=None, _plan=None):
    """a and b sit at a small table, face to face, each on a chair (figure's 'sit-chair'; the table's height, the
    chairs and where they stand all come from the two builds), each with the left arm hanging by the chair and the
    right hand on the table. a's right hand rests on a flat thing (a book, a note; size = length, width, height in head units)
    before them and slides it across, leaning in; b's right hand comes over and down on its other half at t0; a
    beat where both have it; a's hand lifts off and goes back to rest on the table, b slides it home and sits back,
    the hand still on it. thing(ctx, info) draws it (default a parcel, see hand_over)."""
    A, B = sc.A, sc.B
    pa0, na = _seated(A)
    pb0, nb = _seated(B)
    bl, bwd, bth = size
    t_go, t_b0 = -.8, -.95
    t_off, t_up, t_ahome = .4, .62, 1.5
    t_back, t_bhome = 1.3, 2.0
    start = -1.45
    sc.start, sc.end = start, t_bhome + .2
    sc.hits = [(0.0, 'take'), (t_off, 'let go')]
    _phase(sc, tau, [(t_b0, 'sit'), (t_go, 'reach'), (0.0, 'slide'), (t_off, 'both have it'), (t_up, 'let go'),
                     (t_back, 'pull it in'), (t_bhome, 'sit back'), (0, 'sit')])
    H = max(max(na['knee_top'], nb['knee_top']) + .22 + TABLE_SLAB, min(na['elbow'], nb['elbow']) + .1)
    ra, rb = A.reach(), B.reach()

    def lean(P, tt):
        """the trunk: in to reach the middle, back to sit"""
        if P is A:
            return _num([(t_go, 0.0, None), (0.0, PASS_LEAN, F.smooth), (t_up + .1, PASS_LEAN * .7, F.smooth),
                         (t_ahome, 0.0, F.smooth)], tt)
        return _num([(t_b0, 0.0, None), (0.0, PASS_LEAN, F.smooth), (t_off, PASS_LEAN, None), (t_back, .2 * PASS_LEAN, F.smooth),
                     (t_bhome, 0.0, F.smooth)], tt)

    def body(P, tt, plan, u=None):
        p = dict(pa0 if P is A else pb0)
        p['lean'] = p['lean'] + (lean(P, tt) if u is None else u * PASS_LEAN)
        sgn = 1.0 if P is A else -1.0
        P.x, P.z, P.heading = -sgn * plan['d'] / 2, -sgn * plan['off'], (0.0 if P is A else 180.0)
        P.planted = {'R': 'flat', 'L': 'flat'}
        return p

    def frame(P):
        """the right hand flat on the table or the thing: along the person's facing, the palm down"""
        d = P.fwd()
        return d, _thumb_side(d, DOWN, 1)

    def spot(plan, tt):
        """the thing's middle (world) at tt: before a, slid to the meeting place, then before b; each slide eased and
        a little round (PASS_BOW out to the slider's right: the hand swings about the shoulder)"""
        (x0, y0), (xm, ym), (x1, y1) = plan['xs']
        u = F.smooth(_ramp(tt, t_go, 0.0))
        v = F.smooth(_ramp(tt, t_off + .05, t_back))
        bow = (PASS_BOW * math.hypot(xm - x0, ym - y0) * math.sin(math.pi * u)
               - PASS_BOW * math.hypot(x1 - xm, y1 - ym) * math.sin(math.pi * v))
        return np.array((_mix(_mix(x0, xm, u), x1, v), _mix(_mix(y0, ym, u), y1, v) + bow, -H - bth / 2))

    def palm_at(P, plan, c):
        """where P's palm lies on the thing whose middle is c: on its own half, toward its own right"""
        sgn = 1.0 if P is A else -1.0
        return c + np.array((-sgn * .22 * bl, 0.0, 0.0)) + P.right() * .22 * bwd + UP * bth / 2

    def wrist(P, plan, c, lift=0.0, down=0.0):
        d, t = frame(P)
        return _wrist_for(palm_at(P, plan, c) + UP * (lift - down), d, t, 1, P.hand_len())

    def arc(p0, p1, h, u):
        """a wrist from p0 to p1 over a low arc h high (u from 0 to 1, eased)"""
        s_ = F.smooth(C.clamp(u))
        return _mix(np.asarray(p0, float), np.asarray(p1, float), s_) + UP * h * math.sin(math.pi * s_)

    def hand_R(P, plan, tt):
        """P's right wrist at tt. a: on the thing from the start, slides it, lifts off, back over the table to rest
        flat where the thing lay. b: flat on the table where the thing will come to rest, over to the thing at t0,
        on it as it comes home"""
        if P is A:
            if tt <= t_off:
                return wrist(A, plan, spot(plan, tt))
            return arc(wrist(A, plan, spot(plan, t_off)), wrist(A, plan, spot(plan, start), down=bth), .3, _ramp(tt, t_off, t_ahome))
        if tt >= 0.0:
            return wrist(B, plan, spot(plan, tt))
        return arc(wrist(B, plan, spot(plan, t_back), down=bth), wrist(B, plan, spot(plan, 0.0)), .3, _ramp(tt, t_b0, 0.0))

    def slab(plan):
        """the table top as a volume the arms keep out of"""
        xa_e, xb_e = plan['edges']
        tw = plan['tw']
        return O.Box((xa_e, -tw / 2, -H), (xb_e - xa_e, 0, 0), (0, tw, 0), (0, 0, TABLE_SLAB))

    def clear_of_top(P, pose, ang, vol, nm='R', d=None):
        """True when the forearm and the hand (along d, world; by default along the forearm) of P's arm nm at these
        angles stay out of the table top"""
        arms = {'armR': dict(REST_ARM), 'armL': dict(REST_ARM)}
        arms['arm' + nm] = ang
        rig = F.Rig(P.st, dict(pose, **arms), 1.0)
        E, W = np.array(P.world(rig.J['elbow' + nm])), np.array(P.world(rig.J['wrist' + nm]))
        tip = W + _unit(W - E if d is None else d) * P.hand_len()
        return all(vol.inside(tuple(E + (tip - E) * k / 8)) <= -.04 for k in range(9))

    def swivel_at(P, plan, tt):
        """the right elbow's swivel at tt: a smooth curve through the planned keys"""
        return _curve(plan['sw'][P.key], tt)

    def make_plan():
        best = None
        for Lt in (2.8, 2.5, 2.2, 1.9, 1.6):
            for off in (0.0, .15, -.15):
                ea, eb = na['knee_x'] - .3, nb['knee_x'] - .3
                d = ea + eb + Lt
                xa_edge, xb_edge = -d / 2 + ea, d / 2 - eb
                xm = xa_edge + Lt * ra / (ra + rb)
                ya, yb = -off + A.B['shW'], off - B.B['shW']          # before each one's right shoulder
                plan = dict(d=d, off=off, Lt=Lt, edges=(xa_edge, xb_edge), tw=2.0 * max(na['half'], nb['half']) + 1.2,
                            xs=((xa_edge + .2 + bl / 2, ya), (xm, (ya + yb) / 2), (xb_edge - .2 - bl / 2, yb)), sw={})
                vol = slab(plan)
                bad = 0.0
                for P in (A, B):                   # the right elbow's swivel, eased from key to key, clear of the table
                    sw, ks = 30.0, []
                    for k in range(19):
                        tt = _mix(start, sc.end, k / 18)
                        K, sw, g, ok = _ik_key(P, body(P, tt, plan), 'R', hand_R(P, plan, tt), prefer=sw, hand=frame(P)[0],
                                               avoid=[vol], clear=.08)
                        ks.append((tt, sw))
                        if not ok or g > 1e-4:
                            bad += 1 + g
                    plan['sw'][P.key] = ks
                if bad <= 0:                       # and every frame between the keys
                    for P in (A, B):
                        for k in range(1, 72):
                            tt = _mix(start, sc.end, k / 72)
                            bad += 0 if _ik_key(P, body(P, tt, plan), 'R', hand_R(P, plan, tt), swivel=swivel_at(P, plan, tt),
                                                avoid=[vol], clear=.05, hand=frame(P)[0])[3] else .5
                plan['ok'] = bad <= 0
                if best is None or bad < best[0]:
                    best = (bad, plan)
                if bad <= 0:
                    return plan
        return best[1]
    plan = _plan or _memo(sc, ('pass', tuple(size)), make_plan)
    sc.planned = plan['ok']
    c = spot(plan, tau)
    on_a = tau <= t_off
    on_b = tau >= 0.0
    rest = {P.key: {nm: {kk: (pa0 if P is A else pb0)['arm' + nm].get(kk, 0.0) for kk in ('flex', 'abd', 'elbow', 'twist')}
                    for nm in 'RL'} for P in (A, B)}
    for P in (A, B):
        P.pose = body(P, tau, plan)
        P.arms['R'] = {'at': hand_R(P, plan, tau), 'swivel': swivel_at(P, plan, tau)}
        P.pose = body(P, tau, plan)
        # the left arm hangs by the chair, out of the lap (a hand on the far thigh would sit between the legs), and
        # lags a little as the trunk leans in
        P.arms['L'] = {'ang': dict(flex=4.0 - P.pose['lean'] - .4 * lean(P, tau), abd=PASS_HANG, elbow=14.0, twist=0.0)}
        # the hands: the right flat on the table or the thing, a little curled in the air; the left relaxed in the lap
        d = P.fwd()
        air = _bump(tau, t_off, t_ahome) if P is A else _bump(tau, t_b0, 0.0)
        P.hand3['R'] = _hand3(_fmix(FLAT, SOFT, air), d, _thumb_side(d, DOWN, 1), 1.0)
        P.hand3['L'] = _hand3(SOFT)
    # heads: on each other, down to the thing while it moves
    for P, Q in ((A, B), (B, A)):
        tn, nd = _aim(P, P.pose, _joint_at(Q, Q.pose, 'headC'))
        tn2, nd2 = _aim(P, P.pose, c)
        down = _bump(tau, t_go - .2, .3) if P is A else _bump(tau, -.4, t_back)
        P.pose['nod'] = _mix(nd, nd2, .7 * down)
        P.pose['turn'] = 0.0
    A.face = _face('neutral', 'happy', .4 + .4 * _ramp(tau, -.3, .3))
    B.face = _face('neutral', 'happy', .3 + .6 * _ramp(tau, 0.0, .6))
    # the table and the two chairs, from the plan and the builds
    xa_e, xb_e = plan['edges']
    tw = plan['tw']
    parts = [('table', (xa_e, xb_e, -tw / 2, tw / 2, -H, -H + TABLE_SLAB), 'wood')]
    ins = .06
    for i, (xx, yy) in enumerate(((xa_e + ins, -tw / 2 + ins), (xa_e + ins, tw / 2 - ins - TABLE_LEG),
                                  (xb_e - ins - TABLE_LEG, -tw / 2 + ins), (xb_e - ins - TABLE_LEG, tw / 2 - ins - TABLE_LEG))):
        parts.append(('table leg %d' % i, (xx, xx + TABLE_LEG, yy, yy + TABLE_LEG, -H + TABLE_SLAB, 0.0), 'wood'))
    for P, n in ((A, na), (B, nb)):
        sgn = 1.0 if P is A else -1.0
        X = lambda u: P.x + sgn * u
        f0, f1 = sorted((X(n['seat_back']), X(n['seat_front'])))
        hw = n['half'] + .06
        st, th = n['seat'], .1
        y0, y1 = P.z - hw, P.z + hw
        parts.append(('%s seat' % P.key, (f0, f1, y0, y1, -st, -st + th), 'metal'))
        for j, (xx, yy) in enumerate(((f0 + .02, y0 + .02), (f0 + .02, y1 - .02 - TABLE_LEG * .8),
                                      (f1 - .02 - TABLE_LEG * .8, y0 + .02), (f1 - .02 - TABLE_LEG * .8, y1 - .02 - TABLE_LEG * .8))):
            parts.append(('%s chair leg %d' % (P.key, j), (xx, xx + TABLE_LEG * .8, yy, yy + TABLE_LEG * .8, -st + th, 0.0), 'metal'))
        b0, b1 = sorted((X(n['seat_back']), X(n['seat_back'] - .1)))
        parts.append(('%s chair back' % P.key, (b0, b1, y0 + .05, y1 - .05, -st - .95 * P.B['torso'], -st - .35 * P.B['torso']), 'metal'))
        parts.append(('%s chair post' % P.key, (b0, b1, P.z - .06, P.z + .06, -st - .35 * P.B['torso'], -st), 'metal'))
    furn = _furniture(sc, parts)
    draw = thing or _parcel
    hx, hz, hy = bl / 2, bwd / 2, bth / 2
    info = dict(size=(bl, bwd, bth))

    def late():
        held = 'both' if on_a and on_b else 'a' if on_a else 'b' if on_b else None
        info.update(c=c, held_by=held, box=(c[0] - hx, c[0] + hx, c[1] - hz, c[1] + hz, c[2] - hy, c[2] + hy))
        sc.thing = info
        o = (c[0] - hx, c[1] - hz, c[2] - hy)
        holders = (['a.handR'] if tau <= t_up + .4 else []) + (['b.handR'] if tau >= -.4 else [])
        book = dict(draw=lambda ctx, cam: draw(ctx, dict(info, cam=cam, k=sc.k, screen=sc.screen)),
                    vols=[O.Box(o, (2 * hx, 0, 0), (0, 2 * hz, 0), (0, 0, 2 * hy))],
                    shapes=[HD.Box(c, ((1.0, 0, 0), (0, 1.0, 0), (0, 0, 1.0)), (hx, hz, hy), .01)], after=holders)
        top = dict(furn[0], after=['thing1', 'a.handR', 'b.handR'])         # the right hands lie on it or above it
        sc.things = [top, book] + furn[1:]
    sc.late = [late]
    sc.point = c + UP * hy
    sc.contacts = [('a palm on it', lambda: _palm(A.hands['R']), lambda: palm_at(A, plan, c), on_a),
                   ('b palm on it', lambda: _palm(B.hands['R']), lambda: palm_at(B, plan, c), on_b),
                   ('it lies on the table', lambda: c + DOWN * hy, lambda: np.array((c[0], c[1], -H)), True),
                   ('a hand at rest on the table', lambda: _palm(A.hands['R']), lambda: palm_at(A, plan, spot(plan, start)) + DOWN * bth,
                    tau >= t_ahome),
                   ('b hand at rest on the table', lambda: _palm(B.hands['R']), lambda: palm_at(B, plan, spot(plan, t_back)) + DOWN * bth,
                    tau <= t_b0)]


def pass_across(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, size=(.95, .7, .16), thing=None):
    """a and b sit face to face at a small table (the table and both chairs drawn from their builds), the left arms
    hanging by the chairs: a's right hand on a flat thing on the table slides it across, leaning in; b's comes over and
    down on it at t0; both have it for a beat, a lets go and rests the hand on the table, b slides it home and sits
    back. size = (length, width, height) in head units; thing(ctx, info) draws it (default a parcel; see hand_over
    for info). The result's 'hits' are the take and the let go. See play()."""
    return play(ctx, 'pass_across', x, y, height, t, t0, a, b, view, size=size, thing=thing)


# ---------------------------------------------------------------------------------------------- a dance turn
TURN_TOE = .1               # the ball the turner spins on ends this far ahead of her hips (head units), under the hip on that side
TURN_RISE = -20.0           # the pivot foot's pitch on its ball (degrees: the heel up, the toes down)
TURN_STRAIGHT = (.975, .93, .89, .85, .8)    # the pivot leg on its ball is this share of its full length: all but straight,
                                    # or bent (she dips under a hand that cannot go higher)
TURN_OVER = (.5, .4, .3)    # the joined palms are this far over the top of the turner's head while she spins (the
                            # highest the lead can reach and keep his arm clear of her head as she goes round)
TURN_LIFT = .26             # the free foot's lift while she spins (a share of the shin)
TURN_AXIS = .85             # she bends sideways over the ball she spins on till her head is this share of the way over it
TURN_TUCK = dict(flex=20.0, abd=6.0, elbow=125.0, twist=60.0)    # the turner's free arm while she spins: folded in to her chest
TURN_FREE = dict(flex=-5.0, abd=8.0, elbow=18.0, twist=0.0)      # the lead's other arm, easy by his side
TURN_TIP = 25.0             # how far her palm tips back toward her on the way up and down (degrees)
TURN_FACE_VIEWS = (35.0, -35.0)     # the views a plan is judged from for the faces (view 0 passes by the way it is staged)
TURN_ROOM = .1              # her free hand passes his trunk and head this far off as she goes round; the fingertips where the hands meet
TURN_OUT = ((35.0, .8), (55.0, .75), (20.0, .7), (50.0, .6), (65.0, .55), (40.0, .5))    # her hand out in front on the way up and down: how
                            # high (degrees over level from her shoulder) and how far (of her reach); the first that keeps clear
TURN_HOLD = .01             # the joined palms part no further than this anywhere in the plan (head units; the check allows .04)
TURN_DEEP = .03             # ... and no hand presses into the other's clothes deeper than this (half what the check allows)
TURN_BODY_ROOM = .06        # her trunk and head pass his this far off (a close turn, as dancers turn)
TURN_HEAD_ROOM = .12        # his raised forearm keeps this far off her head (beyond its width) while she spins under it


def _ball_ankle(P, toe, pitch):
    """where the ankle is (forward, down; the person's frame) when the foot's toe is on `toe` at `pitch` (0 flat,
    negative: the heel up, on the ball)"""
    B = P.B
    pa = math.radians(pitch)
    lv = B['foot'] - B['heel']
    return (toe[0] - math.cos(pa) * lv - math.sin(pa) * B['ankle'],
            toe[2] + math.sin(pa) * lv - math.cos(pa) * B['ankle'])


def _ball_drop(P, toe, pitch, straight=TURN_STRAIGHT[0]):
    """the pose's drop that leaves a leg on its ball (toe, pitch as _ball_ankle; spread 0) `straight` of its length"""
    B = P.B
    ax, ay = _ball_ankle(P, toe, pitch)
    L = B['thigh'] + B['shin']
    return ay - math.sqrt(max((straight * L) ** 2 - ax * ax, 1e-6)) + B['ankle'] + L


def _side_over(P, pose, k, nm='L'):
    """the side bend (pose 'side', degrees) that brings P's head k of the way over hip nm, where a foot with no
    spread stands"""
    def head(sd):
        p = dict(pose)
        p['side'] = sd
        p['armR'], p['armL'] = dict(REST_ARM), dict(REST_ARM)
        r = F.Rig(P.st, p, 1.0)
        return float(r.J['headC'][1]), float(r.J['hip' + nm][1])
    h0, hip = head(0.0)
    h1 = head(8.0)[0]
    return 8.0 * k * (hip - h0) / (h1 - h0)


def _ang_curve(keys, t):
    """arm angles on a smooth curve through keys [(time, angles)] (each angle as _curve), held inside the joint limits"""
    out = {}
    for kk, lim in (('flex', 'shoulder'), ('abd', 'abduct'), ('elbow', 'elbow'), ('twist', 'twist')):
        out[kk] = C.clamp(_curve([(tk, K.get(kk, 0.0)) for tk, K in keys], t), *F.LIMITS[lim])
    return out


def _spin_place(P, T, toe_body, heading):
    """put P at `heading` with the point toe_body of its own frame on the floor point T (world): a body that spins
    on a planted ball turns about it"""
    P.heading = heading
    c, s = P._cs()
    P.x = T[0] - (toe_body[0] * c - toe_body[1] * s)
    P.z = T[1] - (toe_body[0] * s + toe_body[1] * c)


def _toe_of(P, p, nm='L'):
    """the toe of foot nm when P stands in pose p (P's own frame)"""
    base = dict(p)
    base['armR'], base['armL'] = dict(REST_ARM), dict(REST_ARM)
    return np.array(F.Rig(P.st, base, 1.0).J['toe' + nm], float)


def _turn_hold(sc, plan, hb, t0, t1, held, fps=FPS, quick=False):
    """(the widest gap between the joined palms while they are `held` (from, to), the deepest a hand goes into the
    other's trunk or head) of the dance turn planned as `plan` (b's hand hb), head units, the move solved at every
    frame from t0 to t1 (quick: only until one of them is over TURN_HOLD or TURN_DEEP, frames far apart first)"""
    who = lambda P: P.uid if isinstance(P.uid, str) else P.st
    ha = 'L' if hb == 'R' else 'R'
    gap, deep = 0.0, -9.0
    frames = range(int(math.ceil(t0 * fps)), int(math.floor(t1 * fps)) + 1)
    for i in [i for k in (0, 4, 2, 6, 1, 3, 5, 7) for i in frames[k::8]]:
        if quick and (gap > TURN_HOLD or deep > TURN_DEEP):
            break
        s2 = Scene(who(sc.A), who(sc.B), 0.0)
        s2.kind = 'dance_turn'
        MOVES['dance_turn'](s2, i / fps, hand=hb, _plan=plan)
        s2.solve(1.0)
        if held[0] <= i / fps <= held[1]:
            gap = max(gap, float(np.linalg.norm(_palm(s2.A.hands[ha]) - _palm(s2.B.hands[hb]))))
        for P in s2.people():
            Q = s2.other(P)
            vols = WD.body_vols(Q.rig)
            pts = [tuple(Q.local(q)) for nm in 'RL' for q in _hand_points(P, nm)]
            deep = max(deep, max(v.inside(q) for part in ('torso', 'head') for v in vols[part] for q in pts))
    return gap, deep


def _turn_faces(sc, plan, hb, n0, t0, t1, views=TURN_FACE_VIEWS, fps=FPS):
    """0 when the dance turn planned as `plan` passes the face checks from each of `views` from t0 to t1, sampled
    as the check samples a side view (every third frame from frame n0), else how far it falls short (0..1)"""
    who = lambda P: P.uid if isinstance(P.uid, str) else P.st
    for view in views:
        run = 0
        for i in range(n0, int(math.ceil(t1 * fps)) + 1, 3):
            if i < t0 * fps - 1e-9:
                continue
            s2 = Scene(who(sc.A), who(sc.B), view)
            s2.kind = 'dance_turn'
            MOVES['dance_turn'](s2, i / fps, hand=hb, _plan=plan)
            s2.solve(1.0)
            arm, best = face_facts(s2)
            run = run + 1 if arm > TOL['face_arm'] + 1e-9 else 0
            short = 0.0 if best is None else (TOL['face'] - best) / TOL['face']
            if run > 1 or short > 0:
                return C.clamp(max((arm - TOL['face_arm']) / TOL['face_arm'], short, .05))
    return 0.0


@_move('dance_turn')
def _dance_turn(sc, tau, hand='R', _plan=None):
    """a dance turn: a takes b's hand (b's `hand`, in his other one) on his palm and lifts it over her head; she comes
    up onto the ball of the foot on that side under it (her weight over it, the other foot lifts, the free arm comes
    in), spins once round on that ball toward that side, her palm turning on his, and lands on the other foot at t0, on
    the beat; the foot she spun on steps in beside it, the joined hands come down between them and part, the arms
    swing home. Nothing slides: the ball she spins on stays where it is, every other foot lifts to move. Her arm
    carries the hold (its angles from key to key); his hand keeps under her palm wherever it is."""
    A, B = sc.A, sc.B
    hb = hand                                          # her raised hand, and the foot she spins on
    ha = 'L' if hb == 'R' else 'R'                     # his hand under it; her free foot and free arm
    sb, sa = (1, -1) if hb == 'R' else (-1, 1)
    La, Lb = A.hand_len(), B.hand_len()
    t_join = -2.35
    t_r0, t_s0, t_s1 = -1.75, -1.35, -.06
    t_down, t_step0, t_step1 = -.32, .12, .55
    t_low0, t_low1, t_let, t_home = .1, .75, .87, 1.55
    t_mu, t_md = t_join + .45, .42                         # her hand out in front of her, on the way up and down
    u_lead = lambda tt: _ramp(tt, t_mu, t_s0) * (1 - _ramp(tt, t_low0, t_md))   # how far up he is (when he must go up)
    sc.start, sc.end = t_join - .75, t_home + .12
    sc.hits = [(t_join, 'take'), (0.0, 'land')]
    _phase(sc, tau, [(sc.start, 'rest'), (t_join, 'reach'), (t_r0, 'lift'), (t_s0, 'rise'), (0.0, 'turn'), (t_step1, 'land'),
                     (t_low1, 'lower'), (t_home, 'let go'), (sc.end, 'settle'), (0, 'rest')])
    Bb = B.B
    nod_a, nod_b = _look_at(A, B), _look_at(B, A)
    stand_a = _stance(A, lean=2.0, nod=nod_a)
    toes_a = _memo(sc, 'turn his toes', lambda: {nm: _toe_of(A, stand_a, nm) for nm in 'RL'})

    def lead(u):
        """a, u of the way up onto the balls of both feet (a short lead goes up to give her hand room over her head)"""
        p = _stance(A, lean=2.0, nod=nod_a)
        if u <= 0:
            return p
        t0a = toes_a['R']
        p['drop'] = _mix(p['drop'], _ball_drop(A, t0a, TURN_RISE * .8, TURN_STRAIGHT[0]), u)
        for nm in 'RL':
            q = toes_a[nm]
            ax, ay = _ball_ankle(A, (float(q[0]), 0.0, float(q[2])), TURN_RISE * .8 * u)
            p['leg' + nm] = dict(p['leg' + nm])
            F._put_foot(A.st, p, nm, ax, ay, TURN_RISE * .8 * u)
        A.planted = {'R': 'toe', 'L': 'toe'}
        return p
    stand_b = _stance(B, nod=nod_b)
    sp0 = _memo(sc, ('turn spots', hb), lambda: (_toe_of(B, stand_b, hb), _vols_of(B, stand_b)[1].J['ankle' + hb],
                                                 _side_over(B, stand_b, TURN_AXIS, hb)))
    toe0, ank0, side1 = np.array(sp0[0]), sp0[1], sp0[2]   # her pivot toe and ankle as she stands (her frame), her lean over it
    abd0 = stand_b['leg' + hb].get('abd', 0.0)
    drop0 = stand_b['drop']
    toe1 = np.array((TURN_TOE, toe0[1], 0.0))
    spin_dir = -1.0 if hb == 'R' else 1.0                  # first try: she turns away from the side she spins on

    def risen(u=1.0, tuck=1.0, down=0.0, st=TURN_STRAIGHT[0]):
        """b on the ball of her pivot foot (u of the way up, her weight over it, the leg st of its length), the other
        foot lifted (tuck of the way), the hips let down again by `down` (her frame)"""
        p = _stance(B, nod=nod_b * (1 - u))
        p['side'] = side1 * u * (1 - down)
        p['drop'] = _mix(_mix(drop0, _ball_drop(B, toe1, TURN_RISE, st), u), drop0, down)
        p['leg' + hb] = dict(p['leg' + hb], abd=_mix(abd0, 0.0, u))
        toe = (_mix(float(toe0[0]), TURN_TOE, u), 0.0, _mix(float(toe0[2]), 0.0, u))
        ax, ay = _ball_ankle(B, toe, TURN_RISE * u)
        F._put_foot(B.st, p, hb, ax, ay, TURN_RISE * u)
        h = TURN_LIFT * Bb['shin'] * tuck
        p['foot' + ha] = (STAND_F * Bb['foot'] - .35 * Bb['foot'] * tuck, -Bb['ankle'] - h, -28.0 * tuck)
        return p

    def make_plan():
        def attempt(c, full=False, quick=False):
            d, za, over, st, up = c
            pa1 = lead(up)
            p1 = risen(st=st)
            tb1 = _toe_of(B, p1, hb)                        # the ball she spins on, her frame (on her ball)
            r1 = _vols_of(B, p1)[1]
            top = float(r1.J['headC'][2]) - Bb['headRy']
            _place(sc, d, za, 0.0)
            x0, z0 = B.x, B.z
            T = B.world(toe0)                               # the ball's spot on the floor (it stays planted)
            _spin_place(B, T, tb1, 180.0)
            G = B.world((float(tb1[0]), float(tb1[1]), top - over))
            found = None
            for psi in (60.0, 45.0, 75.0, 30.0, 90.0, 105.0):
                dl = np.array((math.cos(math.radians(psi)), -sb * math.sin(math.radians(psi)), 0.0))
                db = B.wdir(dl)
                Kb, swb, gap, ok = _ik_key(B, p1, hb, _wrist_for(G, db, _thumb_side(db, DOWN, sb), sb, Lb), prefer=70.0, hand=db,
                                            quick=quick)
                if found is None or (ok and not found[-1]):
                    found = (psi, dl, Kb, swb, 1 + gap, ok)
                if ok:
                    break
            psi, dl, Kb, swb, gb, okb = found
            bad = 0 if okb else gb
            why = [] if okb else ['her hand over her head']
            if not (okb or full):                           # (the rest is worked out for a candidate that may do)
                return dict(cand=c), 100.0 + gb
            Sa = _joint_at(A, stand_a, 'sh' + ha)
            da = _unit(np.array((G[0] - Sa[0], G[1] - Sa[1], 0.0)))
            # landed, her hips down again: her arm keeps her palm where it is (or lets it come down part of the way, or
            # as far as her shoulder came down, when her arm will not reach up there again)
            p_dn = risen(1.0, 0.0, 1.0, st)
            dz = float(F.Rig(B.st, p_dn, 1.0).J['sh' + hb][2] - r1.J['sh' + hb][2])
            for fall in (0.0, .5, 1.0):
                Gl = G + DOWN * dz * fall
                Kbl, _, gap, ok = _ik_key(B, p_dn, hb, _wrist_for(Gl, db, _thumb_side(db, DOWN, sb), sb, Lb), swivel=swb, hand=db)
                if ok:
                    break
            bad += (0 if ok else 1) + gap
            why += [] if ok else ['her hand up there once she is down']
            if quick and bad > 0:
                return None, bad
            Ka, swa, gap, ok = _ik_key(A, pa1, ha, _wrist_for(G, da, _thumb_side(da, UP, sa), sa, La), prefer=30.0, hand=da,
                                       avoid=_vols_of(B, p1)[0], clear=.05)
            bad += (0 if ok else 1) + gap
            why += [] if ok else ['his hand up there (%.2f short)' % gap]
            if not (ok or full):
                return dict(cand=c), 50.0 + gap
            if quick and bad > 0:
                return None, bad
            # where their hands meet before (b where she stands) and after (b on the spot she turned on)
            keys = {}
            for tag, bx, bz in (('M', x0, z0), ('N', B.x, B.z)):
                B.x, B.z, B.heading = bx, bz, 180.0
                Sb = _joint_at(B, stand_b, 'sh' + hb)
                va, vb = _vols_of(A, stand_a)[0], _vols_of(B, stand_b)[0]
                for wide, out in ((w_, o_) for w_ in (0.0, .25, .45) for o_ in (35.0, 55.0, 15.0, 75.0)):
                    # out to the side of the line between them by `wide`, the fingers turned `out` from it
                    M = (Sa + Sb) / 2 + DOWN * .5 * (A.B['upper'] + B.B['upper']) / 2 + B.right() * sb * wide
                    ro = math.radians(out)
                    ua = math.cos(ro) * A.fwd() + math.sin(ro) * sa * A.right()
                    ub = math.cos(ro) * B.fwd() + math.sin(ro) * sb * B.right()
                    Ka2, swa2, ga, oka = _ik_key(A, stand_a, ha, _wrist_for(M, ua, _thumb_side(ua, UP, sa), sa, La), prefer=30.0, hand=ua)
                    Kb2, swb2, gb2, okb2 = _ik_key(B, stand_b, hb, _wrist_for(M, ub, _thumb_side(ub, DOWN, sb), sb, Lb),
                                                   prefer=30.0, hand=ub)
                    tips = max(max(v.inside(tuple(M + ua * .75 * La)) for v in vb), max(v.inside(tuple(M + ub * .75 * Lb)) for v in va))
                    if oka and okb2 and tips < -TURN_ROOM:
                        break
                keys[tag] = dict(M=M, a=(Ka2, swa2), b=(Kb2, swb2), ua=ua, ub=np.array((math.cos(ro), sb * math.sin(ro), 0.0)))
                bad += (0 if oka else 1) + ga + (0 if okb2 else 1) + gb2 + max(tips + TURN_ROOM, 0.0)
                why += [] if oka and okb2 and tips < -TURN_ROOM else ['the hands meeting (%s)' % tag]
                if quick and bad > 0:
                    return None, bad
            # on the way up and on the way down her hand goes out in front of her, raised (clear of her own face)
            B.x, B.z, B.heading = x0, z0, 180.0
            Sbl = _vols_of(B, stand_b)[1].J['sh' + hb]
            dlo = _unit(_mix(keys['M']['ub'], dl, .5))
            do = B.wdir(dlo)
            kos = []                                        # (how high, how far out): the first that keeps clear of him
            for el, rch in TURN_OUT:
                ro = math.radians(el)
                Qo = B.world((Sbl[0] + math.cos(ro) * rch * B.reach(), Sbl[1], Sbl[2] - math.sin(ro) * rch * B.reach()))
                Ko, swo, gap, ok = _ik_key(B, stand_b, hb, _wrist_for(Qo, do, _thumb_side(do, DOWN, sb), sb, Lb), prefer=30.0, hand=do)
                kos.append((Ko, (0 if ok else 1) + gap))
            if quick and min(k[1] for k in kos) > 0:
                return None, 1.0
            # she must turn clear of him: her trunk and head round the ball, past his trunk and head and his raised arm
            pa = dict(pa1)
            pa['arm' + ha], pa['arm' + hb] = dict(Ka), dict(TURN_FREE)
            ra = F.Rig(A.st, pa, 1.0)
            E, W = A.world(ra.J['elbow' + ha]), A.world(ra.J['wrist' + ha])
            worst = over_head = -9.0
            pt = dict(p1)
            pt['arm' + hb], pt['arm' + ha] = dict(Kb), dict(TURN_TUCK)
            rt = F.Rig(B.st, pt, 1.0)
            own = {A.key: _own_vols(A, stand_a)[0], B.key: _own_vols(B, p1)[0]}
            va = _in_world(A, own[A.key])
            for k in range(0, 360, 15):
                _spin_place(B, T, tb1, 180.0 + spin_dir * k)
                worst = max(worst, _pressed(A, B, None, own) + TURN_BODY_ROOM)
                for j in ('wrist' + ha, 'hand' + ha):
                    worst = max(worst, max(v.inside(tuple(B.world(rt.J[j]))) for v in va) + TURN_ROOM)
                hc = B.world(r1.J['headC'])
                for j in range(6):
                    q = E + (W - E) * j / 5.0
                    over_head = max(over_head, Bb['headRx'] + TURN_HEAD_ROOM - float(np.linalg.norm(q - hc)))
                if quick and max(worst, over_head) > 0:
                    return None, max(worst, over_head)
            bad += max(worst, 0.0) + max(over_head, 0.0)
            why += [] if worst <= 0 else ['she turns into him (%.2f)' % worst]
            why += [] if over_head <= 0 else ['his arm over her head (%.2f)' % over_head]
            # on the way up and down her hand keeps out of him, his keeps under it (her body as the move has it then)
            ways = []
            for i, tt in enumerate([_mix(t_join, t_s0, u) for u in (.15, .35, .55, .75)] + [_mix(t_low0, t_low1, u) for u in (.2, .4, .6, .8)]):
                if tt < t_r0:
                    pp, (B.x, B.z, B.heading) = dict(stand_b), (x0, z0, 180.0)
                elif tt < t_s0:
                    pp = risen(_ramp(tt, t_r0, t_s0), 0.0, 0.0, st)
                    _spin_place(B, T, _toe_of(B, pp, hb), 180.0)
                else:
                    pp = risen(1.0, 0.0, 1.0, st)
                    _spin_place(B, T, tb1, 180.0)
                ways.append((i, tt, pp, (B.x, B.z, B.heading)))
            best_o, good_o = None, []
            for Ko, kbad in kos:
                miss = 0.0
                if quick and kbad > 0:
                    continue
                for i, tt, pp, (B.x, B.z, B.heading) in ways:
                    if quick and miss > 0:
                        break
                    if i < 4:
                        K = _ang_curve([(t_join, keys['M']['b'][0]), (t_mu, Ko), (t_s0, Kb)], tt)
                        dw = B.wdir(_unit(_mix(keys['M']['ub'], dl, _ramp(tt, t_join, t_s0))))
                    else:
                        K = _ang_curve([(t_low0, Kbl), (t_md, Ko), (t_low1, keys['N']['b'][0])], tt)
                        dw = B.wdir(_unit(_mix(dl, keys['N']['ub'], _ramp(tt, t_low0, t_low1))))
                    pp = dict(pp)
                    pp['arm' + hb], pp['arm' + ha] = dict(K), dict(REST_ARM)
                    W = B.world(F.Rig(B.st, pp, 1.0).J['wrist' + hb])
                    for q in (W, W + dw * .95 * Lb):
                        miss = max(miss, max(v.inside(tuple(q)) for v in va) + .5 * TURN_ROOM)
                    pm = W + dw * PALM_AT * Lb + DOWN * PALM_N * Lb
                    du = _unit(np.array((pm[0] - Sa[0], pm[1] - Sa[1], 0.0)))
                    ok = _ik_key(A, lead(up * u_lead(tt)), ha, _wrist_for(pm, du, _thumb_side(du, UP, sa), sa, La), prefer=30.0)[3]
                    miss = max(miss, 0.0 if ok else .5)
                if best_o is None or kbad + miss < best_o[1] + best_o[2]:
                    best_o = (Ko, kbad, miss)
                if kbad + miss <= 0:
                    good_o.append(Ko)
            Ko, kbad, miss = best_o
            bad += kbad + miss
            why += [] if kbad <= 0 else ['her hand out in front']
            why += [] if miss <= 0 else ['the hands on the way up or down (%.2f)' % miss]
            plan = dict(d=d, za=za, over=over, st=st, up=up, T=T, x0=x0, z0=z0, G=G, Gl=Gl, tb1=tb1, dl=dl, Kb=Kb, Kbl=Kbl, Ko=Ko, swb=swb, da=da, Ka=Ka,
                        swa=swa, keys=keys, ok=bad <= 0, why=why)
            if bad <= 0:                                    # the hands stay together all the way (the move as it runs)
                for Ko in good_o:                           # (and no hand goes into the other)
                    plan['Ko'] = Ko
                    gap, deep = _turn_hold(sc, plan, hb, t_join, t_home, (t_join, t_low1), quick=quick)
                    if gap <= TURN_HOLD and deep <= TURN_DEEP:
                        break
                bad += max(gap - TURN_HOLD, 0.0) + max(deep - TURN_DEEP, 0.0)
                if quick and bad > 0:
                    return None, bad
                why += [] if gap <= TURN_HOLD else ['the hands part (%.2f)' % gap]
                why += [] if deep <= TURN_DEEP else ['a hand into the other (%.2f)' % deep]
                plan.update(ok=bad <= 0, why=why)
            if bad <= 0:                                    # and from the side views a face stays readable throughout,
                best_s = None                               # turning one way round or the other
                for sd in (spin_dir, -spin_dir):
                    plan['spin'] = sd
                    short = _turn_faces(sc, plan, hb, int(math.floor(sc.start * FPS)), t_join, t_low1)
                    if best_s is None or short < best_s[1]:
                        best_s = (sd, short)
                    if short <= 0:
                        break
                plan['spin'], short = best_s
                bad += short
                plan.update(ok=bad <= 0, why=why + ([] if short <= 0 else ['a face hidden (%.2f)' % short]))
            return plan, bad
        cands = [(d, za, over, st, up) for st in TURN_STRAIGHT for d in (3.0, 2.9, 2.8, 2.7, 2.6, 2.45, 2.3, 2.15, 2.0, 1.85)
                 for over in TURN_OVER for za in (0.0, .2 * sb, .3 * sb, .45 * sb, .9 * sb) for up in (0.0, 1.0)]
        best = _search(cands, attempt, lambda c: attempt(c, quick=True))
        return best if 'keys' in best else attempt(best['cand'], True)[0]
    plan = _plan or _memo(sc, ('turn', hb), make_plan)
    sc.planned = plan['ok']
    T, G, keys, tb1 = plan['T'], plan['G'], plan['keys'], plan['tb1']
    _place(sc, plan['d'], plan['za'], 0.0)
    # her feet and where she stands: up onto the ball (coming forward over it), round, down onto the other foot
    u_up = _ramp(tau, t_r0, t_s0)
    spin = F.smooth(C.clamp((tau - t_s0) / (t_s1 - t_s0)))
    u_dn = _ramp(tau, t_down, 0.0)
    tuck = _ramp(tau, t_r0 + .04, t_s0 + .12) * (1 - _ramp(tau, t_down - .12, 0.0))
    if tau < t_r0:
        B.x, B.z, B.heading = plan['x0'], plan['z0'], 180.0
        pb = _stance(B, nod=nod_b)
        B.planted = {'R': 'flat', 'L': 'flat'}
    elif tau < t_s1:
        pb = risen(u_up, tuck, u_dn, plan['st'])
        _spin_place(B, T, _toe_of(B, pb, hb) if tau < t_s0 else tb1, 180.0 + plan.get('spin', spin_dir) * 360.0 * spin)
        B.planted = {hb: 'toe', ha: 'flat' if tau < t_r0 + .04 else False}
    else:                                                  # down on the other foot; then the pivot foot steps in beside it
        _spin_place(B, T, tb1, 180.0 + plan.get('spin', spin_dir) * 360.0)
        w = _ramp(tau, t_step0, t_step1)
        pb = risen(1.0, tuck, u_dn, plan['st']) if tau < t_step0 else _stance(B, nod=nod_b * w)
        if t_step0 <= tau < t_step1:
            h = math.sin(math.pi * w) ** 1.2
            bx, by = _ball_ankle(B, toe1, TURN_RISE)
            pb['leg' + hb] = dict(pb['leg' + hb], abd=_mix(0.0, abd0, w))
            F._put_foot(B.st, pb, hb, _mix(bx, float(ank0[0]), w),
                        _mix(by, float(ank0[2]), w) - (.24 * Bb['foot'] + .03 * (Bb['thigh'] + Bb['shin'])) * h,
                        _mix(TURN_RISE, 0.0, w) - 8 * h)
        B.planted = {ha: 'flat' if tau >= 0.0 else False,
                     hb: 'toe' if tau < t_step0 else ('flat' if tau >= t_step1 else False)}
    B.pose = pb
    A.planted = {'R': 'flat', 'L': 'flat'}
    A.pose = lead(plan['up'] * u_lead(tau))
    # her arm carries the hold: from where the hands meet, up to over her head as she comes up onto the ball, held
    # there while she turns, down between them once she has landed
    Kbm, Kbn, Kbg = keys['M']['b'][0], keys['N']['b'][0], plan['Kb']
    k_up = _ramp(tau, t_join, t_s0) * (1 - _ramp(tau, t_low0, t_low1))
    if tau < t_join:
        B.arms[hb] = {'ang': _track([(sc.start + .06, REST_ARM, None), (t_join, Kbm, F.smooth)], tau)}
    elif tau <= t_s0:
        B.arms[hb] = {'ang': _ang_curve([(t_join, Kbm), (t_mu, plan['Ko']), (t_s0, Kbg)], tau)}
    elif tau <= t_down:
        B.arms[hb] = {'ang': dict(Kbg)}
    elif tau <= t_low0:                                    # her hips come down: the arm keeps the palm where it is
        dg = B.wdir(plan['dl'])                            # (or lets it come down with her, as planned)
        Gt = _mix(G, plan['Gl'], u_dn)
        B.arms[hb] = {'at': _wrist_for(Gt, dg, _thumb_side(dg, DOWN, sb), sb, Lb), 'swivel': plan['swb']}
    elif tau <= t_low1 + .12:
        B.arms[hb] = {'ang': _ang_curve([(t_low0, plan['Kbl']), (t_md, plan['Ko']), (t_low1, Kbn)], tau)}
    else:                                                  # home the way an arm folds, near her own side
        db0 = B.wdir(keys['N']['ub'])
        B.arms[hb] = {'ang': _side_path(B, pb, hb, _wrist_for(keys['N']['M'], db0, _thumb_side(db0, DOWN, sb), sb, Lb),
                                        1 - _ramp(tau, t_low1 + .12, t_home + .12), keys['N']['b'][1])}
    dlb = _unit(_mix(keys['M']['ub'] if tau <= t_s0 else keys['N']['ub'], plan['dl'], k_up))
    db = B.wdir(dlb)
    # on the way up and down her palm tips back toward her a little (his, under it, then need not bend so far)
    tip = math.radians(TURN_TIP * math.sin(math.pi * k_up))
    nb = B.wdir(np.array((-math.sin(tip), 0.0, math.cos(tip))))
    nb = _unit(nb - np.dot(nb, db) * db)
    w_aim_b = _ramp(tau, t_join - .45, t_join - .05) * (1 - _ramp(tau, t_low1 + .12, t_let + .12))
    fp_b = _fmix(_fmix(SOFT, FLAT, _ramp(tau, t_join - .5, t_join - .1)), SOFT, _ramp(tau, t_low1 + .12, t_let + .12))
    B.hand3[hb] = _hand3(fp_b, db, _thumb_side(db, nb, sb), w_aim_b)
    B.arms[ha] = {'ang': _ang_mix(REST_ARM, TURN_TUCK, tuck)}
    # his hand keeps under her palm, his own palm turned up against it
    on = t_join <= tau <= t_low1
    Kam, swm = keys['M']['a']
    Kan, swn = keys['N']['a']
    if tau < t_join:
        A.arms[ha] = {'ang': _track([(sc.start, REST_ARM, None), (t_join, Kam, F.smooth)], tau)}
        da, na = keys['M']['ua'], UP
    elif tau <= t_low1:
        _solve_person(sc, B)
        hd = B.hands[hb]
        na = _unit(sb * HD._cross(hd.d, hd.t))           # his palm faces hers
        Sa = _joint_at(A, A.pose, 'sh' + ha)
        da = _mix(keys['M']['ua'] if tau <= t_s0 else keys['N']['ua'], _unit(_palm(hd) - Sa), k_up)
        da = _unit(da - np.dot(da, na) * na)
        sw = _mix(swm, plan['swa'], k_up) if tau <= t_s0 else _mix(swn, plan['swa'], k_up)
        ang = _ik_key(A, A.pose, ha, _wrist_for(_palm(hd), da, _thumb_side(da, na, sa), sa, La), swivel=sw)[0]
        pr = dict(A.pose)
        pr['arm' + ha], pr['arm' + hb] = ang, dict(REST_ARM)
        rr = F.Rig(A.st, pr, 1.0)
        fore = _unit(A.wdir(np.array(rr.J['wrist' + ha]) - np.array(rr.J['elbow' + ha])))
        fl = fore - np.dot(fore, na) * na                # a wrist bent far: the hand turns the way his forearm runs
        bend = math.degrees(math.acos(C.clamp(float(np.dot(fore, da)), -1, 1)))
        if float(np.linalg.norm(fl)) > .3:
            da = _unit(_mix(da, _unit(fl), .9 * C.clamp((bend - 45.0) / 25.0)))
        A.arms[ha] = {'at': _wrist_for(_palm(hd), da, _thumb_side(da, na, sa), sa, La), 'prefer': sw}
    else:                                                  # home the way an arm folds, near his own side
        da, na = keys['N']['ua'], UP
        A.arms[ha] = {'ang': _side_path(A, stand_a, ha, _wrist_for(keys['N']['M'], da, _thumb_side(da, UP, sa), sa, La),
                                        1 - _ramp(tau, t_low1, t_home), swn)}
    w_aim_a = _ramp(tau, t_join - .45, t_join - .05) * (1 - _ramp(tau, t_low1, t_let))
    fp_a = _fmix(_fmix(SOFT, FLAT, _ramp(tau, t_join - .5, t_join - .1)), SOFT, _ramp(tau, t_low1, t_let))
    A.hand3[ha] = _hand3(fp_a, da, _thumb_side(da, na, sa), w_aim_a)
    A.arms[hb] = {'ang': _ang_mix(REST_ARM, TURN_FREE, _ramp(tau, sc.start, t_join))}
    sc.point = _palm(B.hands[hb]) if on else keys['M']['M']
    joy = _ramp(tau, t_join - .6, t_join) * (1 - .4 * _ramp(tau, t_let, sc.end))
    A.face = _face('neutral', 'happy', joy)
    B.face = _face('neutral', 'happy', joy)
    sc.contacts = [('palms', lambda: _palm(A.hands[ha]), lambda: _palm(B.hands[hb]), on)]
    sc.meets = [('palms', ('a', ha), ('b', hb), on)]


def dance_turn(ctx, x, y, height, t, t0=0.0, a='pop-sam', b='pop-iris', view=0.0, hand='R'):
    """A dance turn: a takes b's `hand` (her right: the side away from the lens at view 0) on his other palm and lifts
    it over her head; she comes up onto the ball of the foot on that side, spins once round on it under the joined
    hands and lands on the other foot at t0 (on the beat); the pivot foot steps in beside it, the hands come down
    between them and part. The result's 'hits' are the take and the landing. See play()."""
    return play(ctx, 'dance_turn', x, y, height, t, t0, a, b, view, hand=hand)

# ---------------------------------------------------------------------------------------------- faces that stay readable
# A face is a patch of the head's front, from the brow to the chin, turned with the head's turn and nod. A point of
# it is seen when it faces the lens and the ray from it toward the lens passes through no part of the other person,
# none of its owner's arms and hands and no held thing. The share of the facing points that are seen is the face's
# visible fraction: a hug or a hand on a shoulder must leave it readable (TOL['face']).
FACE_GRID = tuple((a, b) for b in (-16.0, -2.0, 12.0, 26.0) for a in (-52.0, -31.0, -10.0, 10.0, 31.0, 52.0))
FACE_FACING = .2           # a face point counts when its outward normal turns at least this far toward the lens
FACE_MIN = 6               # fewer facing points than this: the face is turned away, nothing of it to cover
FACE_PASS = 3              # an arm may sweep past a face (a high five's wind-up): this many frames in a row, no more


def face_points(P):
    """points on P's face (solved) with their outward normals, in the world: FACE_GRID over the front of the head,
    turned by the head's turn, the features a little lower with a nod (as figure.draw_head slides them)"""
    rig, B = P.rig, P.B
    hc = P.J('headC')
    tn, nd = float(rig.p.get('turn') or 0.0), float(rig.p.get('nod') or 0.0)
    rx, ry = B['headRx'], B['headRy']
    out = []
    for a, b in FACE_GRID:
        az, el = math.radians(tn + a), math.radians(b + .3 * nd)
        n = np.array((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
        q = np.array((rx * n[0], rx * n[1], ry * n[2]))
        out.append((hc + P.wdir(q), _unit(P.wdir(n / np.array((rx, rx, ry))))))
    return out


def face_blockers(sc, P, units=None):
    """the volumes that can hide P's face, as (volume, True for an arm that crosses it): every part of the other
    person, P's own arms and hands, held things. The other's upper arm is not counted as crossing: next to the
    shoulder it is the shoulder, which a face in a hug may rest against; a forearm, a hand or a thing crosses it"""
    if units is None:
        units = []
        for R in sc.people():
            units += body_units(sc, R)
        for i, th in enumerate(sc.things):
            units.append(Unit('thing%d' % i, None, (0.0, 0), th['draw'], th.get('vols', ())))
    limb = ('.up', '.lo', '.hand')
    out = []
    for u in units:
        arm = u.who is None or any(m in u.name for m in limb[1:]) or (u.who is P and limb[0] in u.name)
        if u.who is P and not arm:
            continue
        out += [(v, arm) for v in u.vols]
    return out


def face_cover(sc, P, units=None):
    """how the lens sees P's face: dict(facing=points that face the lens, seen=those nothing hides, arm=those an
    arm, a hand or a held thing hides). seen / facing is the visible fraction; facing under FACE_MIN means the face
    is turned away"""
    V = np.array(sc.V())
    vols = face_blockers(sc, P, units)
    out = dict(facing=0, seen=0, arm=0)
    for q, n in face_points(P):
        if float(np.dot(n, V)) < FACE_FACING:
            continue
        out['facing'] += 1
        p = tuple(q + V * 2e-3)
        hit = [arm for v, arm in vols if v.hit(p, tuple(V))]
        if not hit:
            out['seen'] += 1
        elif any(hit):
            out['arm'] += 1
    return out


def face_visible(sc, units=None):
    """{'a': fraction, 'b': fraction} of each face the lens sees (None for a face turned away)"""
    out = {}
    for P in sc.people():
        c = face_cover(sc, P, units)
        out[P.key] = (c['seen'] / c['facing']) if c['facing'] >= FACE_MIN else None
    return out


def face_facts(sc, units=None):
    """what the face checks need of one solved frame: (the largest share of a seen face an arm or hand covers, the
    visible fraction of the best seen face, or None when both are turned away)"""
    arm, best = 0.0, None
    for P in sc.people():
        if P.key in getattr(sc, 'face_free', ()):  # a face meant to be behind a glass (a sip)
            continue
        c = face_cover(sc, P, units)
        if c['facing'] < FACE_MIN:
            continue
        arm = max(arm, c['arm'] / c['facing'])
        best = max(best or 0.0, c['seen'] / c['facing'])
    return arm, best


# ---------------------------------------------------------------------------------------------- CHECKS
# Every move is run at 30 fps for several pairs of builds and measured in the world (head units; REF_K px a head
# unit, a person about 550 px tall, turns them into px). selftest() breaks a pair on purpose, one way per check, and
# proves each check reports it.
TOL = dict(
    touch=.04,        # touching parts are no further apart than this: 4 px on the screen, and the same in depth
    inside=.06,       # a hand sinks no deeper than this into the other's torso or head (cloth and flesh give a little)
    slide=.012,       # a planted heel or toe moves less than this from one frame to the next
    ground=.02,       # a planted heel or toe is this near the ground, and nobody's lowest foot is higher than it
    bone=.002,        # a limb's length changes by less than this over the whole move
    hand_step=.5,     # a hand moves less than this in one frame (50 px: a slap is fast, a pop is faster)
    head_step=.12,    # a head moves less than this in one frame
    hand_jerk=.07,    # a hand's movement changes from one frame to the next by less than this plus JERK_SPEED of its speed
    head_jerk=.025,   # the same for a head (a hit excepted: a slap stops a hand dead)
    thing_jerk=.05,   # the same for a held thing
    wrist=80.0,       # a wrist bends no further than this from its forearm (degrees)
    level=3.0,        # a thing two carry between them stays this level (degrees between the two ends' hands)
    pull=4.0,         # someone who pulls another up leans back at least this far from upright (degrees): the weight
    meet=.03,         # two hands that meet have no more air than this between their skins (3 px), at every frame of it
    press=.05,        # ... and run no deeper than this into each other (skin gives a little)
    attach=.002,      # a 3D hand stays on its wrist and keeps its size
    arc=.05,          # a hand that travels to a contact bows off the straight line by this share of the way, at least
    ease=.45,         # ... and starts slowly: its first frames move no more than this share of its fastest frame
    face_arm=.25,     # a forearm, a hand or a held thing covers no more than this share of a face the lens sees (FACE_PASS)
    face=.4,          # while a face is turned to the lens, the better seen of the two faces keeps this share in sight
    look=10.0,        # a head that looks at a thing points within this of it (degrees)
    turn_step=7.0,    # a head's nod or turn and the trunk's lean change by less than this in one frame (degrees)
    seam=.004,        # where one part of a move hands over to the next (sc.seams), no joint jumps further than this
    seam_v=.9,        # ... nor changes its speed by more than this a second (head units: a hitch of .03 in a frame)
)
JERK_SPEED = .75      # a hand on a fast arc changes its movement by up to this share of it each frame; a pop by more
SEAM_DT = .004        # the seam check compares where each joint is a hair either side of a seam, and this far on
SEAM_JOINTS = ('hipR', 'hipL', 'kneeR', 'kneeL', 'ankleR', 'ankleL', 'heelR', 'heelL', 'toeR', 'toeL', 'neckB', 'headC', 'shR',
               'shL', 'elbowR', 'elbowL', 'wristR', 'wristL', 'handR', 'handL')     # the joints the seam check follows
PAIRS = (('pop-sam', 'pop-iris'), ('pop-sam', 'pop-nana'), ('pop-max', 'pop-rui'), ('pop-bruno', 'pop-nana'))   # a pair, tall with short, broad with slim, big with short
VIEWS = (0.0, 35.0, -35.0)     # the first is measured at every frame; the others for what depends on the view
INTERACTIONS = (('handshake', 'handshake', {}), ('high five', 'high_five', {}), ('fist bump', 'fist_bump', {}),
                ('hand over', 'hand_over', {}), ('shoulder pat', 'shoulder', {'how': 'pat'}),
                ('steady hand', 'shoulder', {'how': 'steady'}), ('hug', 'hug', {}), ('talk', 'talk', {}), ('stroll', 'stroll', {}),
                ('toast', 'toast', {}), ('point', 'point', {}), ('back pat', 'back_pat', {}),
                ('start and stop', 'stroll', {'start': True, 'stop': True, 'steps': 3}), ('walk up', 'walk_up', {}),
                ('walk up, hug', 'walk_up', {'then': 'hug'}),
                ('high five, wide', 'high_five', {'views': (60.0, -60.0)}), ('help up', 'help_up', {}),
                ('carry', 'carry', {}), ('pass across', 'pass_across', {}), ('walk up, toast', 'walk_up', {'then': 'toast'}),
                ('walk up, hand over', 'walk_up', {'then': 'hand_over'}), ('dance turn', 'dance_turn', {}),
                ('walk off', 'walk_off', {}), ('hug, walk off', 'walk_off', {'first': 'hug'}))
CHECK_VIEWS = {'high five, wide': (60.0, -60.0)}      # a move checked from other views than VIEWS
WIDE_VIEWS = {'high five': (60.0, -60.0)}            # ... and from these too where its plan says it clears them (its 'wide')


def _hand_points(P, nm):
    """points of hand nm for the checks (world): the wrist, the hand's middle and, of a 3D hand, its fingertips"""
    if nm in P.hands:
        hd = P.hands[nm]
        pts = [hd.at(PALM_AT, 0.0, 0.0), hd.at(.5, 0.0, 0.0)]
        for n in HD.ORDER:
            pts.append(hd.finger(n, hd.f[n])[0][-1])
        return pts
    return [P.J('wrist' + nm), P.J('hand' + nm)]


def _facts(sc, t):
    """what the checks need of one solved frame"""
    f = dict(t=t, contacts=[], inside=0.0, feet={}, off={}, bones={}, limits=[], pts={}, wrist=0.0, ang={}, thing=None,
             planned=sc.planned)
    for name, fa, fb, on in sc.contacts:
        if on:
            f['contacts'].append((name, np.asarray(fa(), float), np.asarray(fb(), float)))
    for P in sc.people():
        Q = sc.other(P)
        vols = WD.body_vols(Q.rig)
        body = vols['torso'] + vols['head']
        for nm in 'RL':
            for q in _hand_points(P, nm):
                ql = tuple(Q.local(q))
                f['inside'] = max(f['inside'], max(v.inside(ql) for v in body))
            f['pts'][P.key + '.hand' + nm] = P.J('wrist' + nm)
            if nm in P.hands:
                hd = P.hands[nm]
                fore = _unit(P.J('wrist' + nm) - P.J('elbow' + nm))
                f['wrist'] = max(f['wrist'], math.degrees(math.acos(C.clamp(float(np.dot(fore, hd.d)), -1, 1))))
            st = P.planted.get(nm)
            heel, toe = P.J('heel' + nm), P.J('toe' + nm)
            f['feet'][P.key + nm] = (st, heel, toe, heel + BALL_AT * (toe - heel))      # a foot turning on its ball: 'ball'
        low = max(max(P.J(j + nm)[2] for j in ('heel', 'toe')) for nm in 'RL')
        f['off'][P.key] = low                      # y of the lowest point of both feet (0 the ground, negative in the air)
        f['bones'][P.key] = dict(P.rig.bone_lengths())
        f['limits'] += [(P.key,) + tuple(c) for c in P.log.clamped] + [(P.key,) + tuple(g) for g in P.gaps]
        f['pts'][P.key + '.head'] = P.J('headC')
        f['ang'][P.key] = tuple(float(P.rig.p.get(kk) or 0.0) for kk in ('nod', 'turn', 'lean'))
    if sc.thing is not None:
        f['thing'] = np.asarray(sc.thing['c'], float)
    f['attach'] = 0.0                              # a 3D hand off its wrist, or a hand that changed size (head units)
    for P in sc.people():
        for nm, hd in P.hands.items():
            f['attach'] = max(f['attach'], float(np.linalg.norm(hd.W - P.J('wrist' + nm))), abs(hd.L - P.hand_len()))
    f['looks'] = []                                # a head meant to be on a thing: how far off it points (degrees)
    by = {P.key: P for P in sc.people()}
    for who, tgt, on in getattr(sc, 'looks', ()):
        if on:
            P = by[who]
            v = _unit(np.asarray(tgt, float) - P.J('headC'))
            f['looks'].append((who, math.degrees(math.acos(C.clamp(float(np.dot(gaze(P), v)), -1.0, 1.0)))))
    f['pull'] = None                               # someone pulling the other up: (trunk back from upright, elbow bend)
    pull = getattr(sc, 'pull', None)
    if pull is not None and pull[2]:
        P = by[pull[0]]
        v = (P.J('shR') + P.J('shL')) / 2 - (P.J('hipR') + P.J('hipL')) / 2
        back = -math.degrees(math.atan2(float(np.dot(v, P.fwd())), float(np.dot(v, UP))))
        nm = pull[1]
        u, w = P.J('elbow' + nm) - P.J('sh' + nm), P.J('wrist' + nm) - P.J('elbow' + nm)
        f['pull'] = (back, math.degrees(math.acos(C.clamp(float(np.dot(_unit(u), _unit(w))), -1, 1))))
    f['level'] = None                              # a thing carried between two: how far its ends' hands differ (degrees)
    lv = getattr(sc, 'level', None)
    if lv:
        ends = [np.mean([_palm(by[k].hands[nm]) for nm in 'RL' if nm in by[k].hands], axis=0) for k in lv]
        dv = ends[1] - ends[0]
        f['level'] = math.degrees(math.atan2(abs(float(dv[2])), max(math.hypot(float(dv[0]), float(dv[1])), 1e-9)))
    f['meets'] = []
    for name, ra, rb, on in getattr(sc, 'meets', ()):
        if not on:
            continue
        if callable(ra):                           # two things (glasses): their shapes
            sa, sb = ra(), rb()
            f['meets'].append((name,) + shape_gap(sa.sdf, sb.sdf, (np.mean(sa.pts()[0], axis=0) + np.mean(sb.pts()[0], axis=0)) / 2,
                                                  .6 * max(sa.pts()[1], sb.pts()[1]) + .1))
        elif ra[1] in by[ra[0]].hands and rb[1] in by[rb[0]].hands:
            f['meets'].append((name,) + hand_gap(by[ra[0]].hands[ra[1]], by[rb[0]].hands[rb[1]], 'palm' if name == 'palms' else 'hand'))
    return f


def shape_gap(fa, fb, c, r, n=11):
    """how two distance fields meet near the point c, within r: (the air between them, how deep they run into each
    other). The least of max(fa, fb) on a grid, refined twice, is half the gap when apart and minus half the overlap"""
    best = None
    c = np.asarray(c, float)
    for _ in range(3):
        g = np.linspace(-r, r, n)
        Q = c + np.stack(np.meshgrid(g, g, g, indexing='ij'), axis=-1).reshape(-1, 3)
        v = np.maximum(fa(Q), fb(Q))
        i = int(np.argmin(v))
        best = float(v[i]) if best is None else min(best, float(v[i]))
        c, r = Q[i], r * 2.5 / (n - 1)
    return max(2 * best, 0.0), max(-2 * best, 0.0)


def hand_gap(ha, hb, part='hand', n=11):
    """how two 3D hands meet: (the air between their skins, how deep they run into each other), in head units.
    part 'palm' measures the palms alone (a handshake, a high five: the fingers that close round the other hand
    are left out), 'hand' the whole hands (two fists). On a grid round the nearest points, the least of max(field
    a, field b) is half the gap when they are apart and minus half the overlap when they press in; 0 and 0 is skin
    on skin"""
    fa, fb = (ha.palm_box().sdf, hb.palm_box().sdf) if part == 'palm' else (ha.sdf, hb.sdf)
    pa = np.array([ha.at(x, y, z) for x in (.15, .3, .45, .6) for y in (-.15, 0.0, .15) for z in (-PALM_N, PALM_N)])
    pb = np.array([hb.at(x, y, z) for x in (.15, .3, .45, .6) for y in (-.15, 0.0, .15) for z in (-PALM_N, PALM_N)])
    da = fb(pa)
    db = fa(pb)
    c = (pa[int(np.argmin(da))] + pb[int(np.argmin(db))]) / 2
    return shape_gap(fa, fb, c, .25 * max(ha.L, hb.L), n)


def measure(kind, a='pop-sam', b='pop-iris', view=0.0, tamper=None, fps=FPS, order_every=6, **kw):
    """Run the move from before its start to after its end at fps and measure it. tamper(sc, i, t), when given, is
    called on each frame's scene before it is solved (the self-test breaks things with it). Returns a dict: the
    worst value of each measure ('touch', 'touch_px', 'touch_depth', 'inside', 'slide', 'ground', 'bone',
    'hand_step', 'head_step', 'hand_jerk', 'head_jerk', 'thing_jerk', 'wrist', 'turn_step', 'limits', 'cycles',
    'planned', 'frames') and 'failures', a list of (check, detail)."""
    probe = Scene(a, b, view)
    probe.kind = kind
    MOVES[kind](probe, 0.0, **kw)
    n0, n1 = int(math.floor(probe.start * fps)) - 2, int(math.ceil(probe.end * fps)) + 2
    hits = [h for h, _ in probe.hits] + list(getattr(probe, 'snaps', ()))
    m = dict(touch=0.0, touch_px=0.0, touch_depth=0.0, inside=0.0, slide=0.0, ground=0.0, bone=0.0, hand_step=0.0, head_step=0.0,
             hand_jerk=0.0, head_jerk=0.0, thing_jerk=0.0, wrist=0.0, turn_step=0.0, limits=0, cycles=0, planned=True, frames=0,
             touching=0, meet=0.0, press=0.0, attach=0.0, face_arm=0.0, face_hidden=0.0, arc_short=0.0, ease=0.0, reach_step=0.0,
             look=0.0)
    fails = []
    hist = []
    vv = np.array(probe.V())
    first = min([h for h, _ in probe.hits] or [None], key=lambda h: 9e9 if h is None else abs(h))
    reach, run = None, 0
    reach_from = getattr(probe, 'reach_from', None)   # a hand carried still before this (a walk with a thing in hand) is no reach
    i_from = 0
    seams = list(getattr(probe, 'seams', ()))        # where one part of the move hands over to the next
    pulled = None                                  # the pull's (most the puller leans back, straightest elbow)
    for i in range(n0, n1 + 1):
        t = i / fps
        sc = Scene(a, b, view)
        sc.kind = kind
        MOVES[kind](sc, t, **kw)
        if tamper is not None:
            tamper(sc, i - n0, t)
        sc.solve(REF_K, 0.0, 0.0)
        f = _facts(sc, t)
        m['frames'] += 1
        m['planned'] = m['planned'] and f['planned']
        if first is not None and reach is None and t >= first - .5 / fps:
            reach = (len(hist), [P.key + '.hand' + nm for P in sc.people() for nm in P.hands])
        if reach_from is not None and t < reach_from - .5 / fps:
            i_from = len(hist) + 1
        for name, gap, deep in f['meets']:
            m['meet'], m['press'] = max(m['meet'], gap), max(m['press'], deep)
            if gap > TOL['meet']:
                fails.append(('meet', '%s at %.2f s: %.1f px of air between the skins' % (name, t, gap * REF_K)))
            if deep > TOL['press']:
                fails.append(('meet', '%s at %.2f s: %.3f deep in each other' % (name, t, deep)))
        for who, err in f['looks']:
            m['look'] = max(m['look'], err)
            if err > TOL['look']:
                fails.append(('look', '%s looks %.0f deg off the thing at %.2f s' % (who, err, t)))
        m['attach'] = max(m['attach'], f['attach'])
        if f['attach'] > TOL['attach']:
            fails.append(('attach', 'a hand %.3f off its wrist or out of its size at %.2f s' % (f['attach'], t)))
        arm_c, best = face_facts(sc)
        run = run + 1 if arm_c > TOL['face_arm'] + 1e-9 else 0
        m['face_arm'] = max(m['face_arm'], arm_c if run > FACE_PASS else 0.0)
        if run == FACE_PASS + 1:
            fails.append(('face', 'an arm or a hand covers %.0f%% of a face for more than %d frames at %.2f s' % (100 * arm_c, FACE_PASS, t)))
        if best is not None:
            m['face_hidden'] = max(m['face_hidden'], 1 - best)
            if best < TOL['face'] - 1e-9:
                fails.append(('face', 'no face readable at %.2f s: the better seen one shows %.0f%%' % (t, 100 * best)))
        for name, pa, pb in f['contacts']:
            dv = pa - pb
            dist, dep = float(np.linalg.norm(dv)), abs(float(np.dot(dv, vv)))
            px = math.sqrt(max(dist * dist - dep * dep, 0.0)) * REF_K
            m['touch'], m['touch_px'], m['touch_depth'] = max(m['touch'], dist), max(m['touch_px'], px), max(m['touch_depth'], dep)
            m['touching'] += 1
            if dist > TOL['touch']:
                fails.append(('touch', '%s at %.2f s: %.1f px apart on screen, %.3f in depth' % (name, t, px, dep)))
        m['inside'] = max(m['inside'], f['inside'])
        if f['inside'] > TOL['inside']:
            fails.append(('inside', 'a hand %.3f deep in the other body at %.2f s' % (f['inside'], t)))
        m['wrist'] = max(m['wrist'], f['wrist'])
        if f['wrist'] > TOL['wrist']:
            fails.append(('wrist', 'a wrist bent %.0f degrees at %.2f s' % (f['wrist'], t)))
        if f['limits']:
            m['limits'] += len(f['limits'])
            fails.append(('limits', '%s at %.2f s' % (f['limits'][0], t)))
        for key, low in f['off'].items():
            m['ground'] = max(m['ground'], abs(low))
            if abs(low) > TOL['ground']:
                fails.append(('ground', '%s is %.3f %s the ground at %.2f s' % (key, abs(low), 'above' if low < 0 else 'below', t)))
        for key, (st, heel, toe, ball) in f['feet'].items():
            for part, q in (('heel', heel), ('toe', toe), ('ball', ball)):
                if st in ('flat', part) and abs(q[2]) > TOL['ground']:
                    m['ground'] = max(m['ground'], abs(q[2]))
                    fails.append(('ground', "%s's planted %s is %.3f off the ground at %.2f s" % (key, part, abs(q[2]), t)))
        if hist:
            g = hist[-1]
            for key, (st, heel, toe, ball) in f['feet'].items():
                st0, heel0, toe0, ball0 = g['feet'][key]
                for part, q, q0 in (('heel', heel, heel0), ('toe', toe, toe0), ('ball', ball, ball0)):
                    if st in ('flat', part) and st0 in ('flat', part):
                        sl = float(np.linalg.norm(q - q0))
                        m['slide'] = max(m['slide'], sl)
                        if sl > TOL['slide']:
                            fails.append(('slide', "%s's planted %s slid %.3f at %.2f s" % (key, part, sl, t)))
            for key, lens in f['bones'].items():
                for bn, ln in lens.items():
                    db = abs(ln - hist[0]['bones'][key][bn])
                    m['bone'] = max(m['bone'], db)
                    if db > TOL['bone']:
                        fails.append(('bone', '%s %s changed length by %.3f at %.2f s' % (key, bn, db, t)))
            for key, q in f['pts'].items():
                kind_ = 'head' if key.endswith('head') else 'hand'
                step = float(np.linalg.norm(q - g['pts'][key]))
                m[kind_ + '_step'] = max(m[kind_ + '_step'], step)
                if step > TOL[kind_ + '_step']:
                    fails.append((kind_ + '_step', '%s moved %.2f in one frame at %.2f s' % (key, step, t)))
                if len(hist) > 1 and not any(abs(t - 1 / fps - h) < 1.6 / fps for h in hits):
                    jerk = float(np.linalg.norm(q - 2 * g['pts'][key] + hist[-2]['pts'][key]))
                    fast = max(step, float(np.linalg.norm(g['pts'][key] - hist[-2]['pts'][key])))
                    over = jerk - JERK_SPEED * fast
                    m[kind_ + '_jerk'] = max(m[kind_ + '_jerk'], over)
                    if over > TOL[kind_ + '_jerk']:
                        fails.append(('pop', '%s jumped %.2f at %.2f s (moving %.2f a frame)' % (key, jerk, t, fast)))
            if f['thing'] is not None and g['thing'] is not None and len(hist) > 1 and hist[-2]['thing'] is not None:
                jerk = float(np.linalg.norm(f['thing'] - 2 * g['thing'] + hist[-2]['thing']))
                jerk -= JERK_SPEED * max(float(np.linalg.norm(f['thing'] - g['thing'])), float(np.linalg.norm(g['thing'] - hist[-2]['thing'])))
                m['thing_jerk'] = max(m['thing_jerk'], jerk)
                if jerk > TOL['thing_jerk']:
                    fails.append(('pop', 'the thing jumped %.2f at %.2f s' % (jerk, t)))
            for key, ang in f['ang'].items():
                da = max(abs(x - y) for x, y in zip(ang, g['ang'][key]))
                m['turn_step'] = max(m['turn_step'], da)
                if da > TOL['turn_step']:
                    fails.append(('pop', "%s's head or trunk turned %.1f degrees in one frame at %.2f s" % (key, da, t)))
        if f['pull'] is not None:
            pulled = (max(pulled[0], f['pull'][0]), min(pulled[1], f['pull'][1])) if pulled else f['pull']
        if f['level'] is not None:
            m['level'] = max(m.get('level', 0.0), f['level'])
            if f['level'] > TOL['level']:
                fails.append(('level', 'the thing carried tips %.1f degrees between their hands at %.2f s' % (f['level'], t)))
        if order_every and (i - n0) % order_every == 0:
            units = []
            for P in sc.people():
                units += body_units(sc, P)
            _, broken = paint_order(sc, units)
            if broken:
                m['cycles'] += 1
                fails.append(('order', 'parts hide each other in a ring at %.2f s: %s' % (t, broken[0][:2])))
        hist.append(f)
    if reach is not None:
        for key in reach[1]:
            r = travel(np.array([g['pts'][key] for g in hist[min(i_from, reach[0]):reach[0] + 1]]))
            if r is None:
                continue
            m['arc_short'] = max(m['arc_short'], TOL['arc'] - r['arc'])
            m['ease'] = max(m['ease'], r['ease'])
            m['reach_step'] = max(m['reach_step'], r['step'])
            if r['arc'] < TOL['arc']:
                fails.append(('arc', '%s travels %.2f to the contact on a straight line (bows %.1f%%)' % (key, r['way'], 100 * r['arc'])))
            if r['ease'] > TOL['ease']:
                fails.append(('arc', '%s starts at %.0f%% of its top speed (no ease in)' % (key, 100 * r['ease'])))
    m['seam'], m['seam_v'] = 0.0, 0.0
    for s in seams:                                # both sides of a seam, a hair apart: where each joint is, how fast
        jt = {}
        for dt in (-SEAM_DT - 1e-6, -1e-6, 1e-6, SEAM_DT + 1e-6):
            sc = Scene(a, b, view)
            sc.kind = kind
            MOVES[kind](sc, s + dt, **kw)
            if tamper is not None:
                tamper(sc, int(round(s * fps)) - n0, s + dt)
            sc.solve(REF_K, 0.0, 0.0)
            jt[dt > 0, abs(dt) > 1e-5] = {P.key + '.' + nm: P.J(nm) for P in sc.people() for nm in SEAM_JOINTS}
        for nm, q in jt[True, False].items():
            jump = float(np.linalg.norm(q - jt[False, False][nm]))
            dv = float(np.linalg.norm((jt[True, True][nm] - q) - (jt[False, False][nm] - jt[False, True][nm]))) / SEAM_DT
            if jump > m['seam'] and jump > TOL['seam']:
                fails.append(('seam', '%s jumps %.3f at the seam at %.2f s' % (nm, jump, s)))
            if dv > m['seam_v'] and dv > TOL['seam_v']:
                fails.append(('seam', '%s changes speed by %.2f a second at the seam at %.2f s' % (nm, dv, s)))
            m['seam'], m['seam_v'] = max(m['seam'], jump), max(m['seam_v'], dv)
    if pulled is not None:
        m['pull_back'], m['pull_elbow'] = pulled
        if pulled[0] < TOL['pull']:
            fails.append(('pull', 'no weight in the pull: the one who pulls leans back %.1f degrees at most' % pulled[0]))
    if not m['planned']:
        fails.append(('reach', 'this pair cannot do it: a contact is out of reach or past a joint'))
    m['failures'] = fails
    return m


def travel(path, least=.5):
    """how a hand travels to a contact, from its frames (world points, one a frame, the last at the contact):
    dict(way=the straight distance, arc=how far the path bows off the straight line as a share of it, ease=its
    first moving frames' speed as a share of its fastest, step=its fastest frame); None when it hardly travels"""
    if len(path) < 4:
        return None
    sp = np.linalg.norm(np.diff(path, axis=0), axis=1)
    top = float(sp.max())
    if top < 1e-6:
        return None
    moving = np.nonzero(sp > .02 * top)[0]
    i0 = int(moving[0])
    q = path[i0:]
    chord = q[-1] - q[0]
    way = float(np.linalg.norm(chord))
    if way < least:
        return None
    u = chord / way
    off = q - q[0]
    bow = float(np.linalg.norm(off - np.outer(off @ u, u), axis=1).max())
    return dict(way=way, arc=bow / way, ease=float(sp[i0:i0 + 2].max()) / top, step=top)


def _check_one(job):
    """one interaction of checks() for one pair, in a process of its own: [(a, b, view, what measure() found)]. The
    first view measures the whole move, the others what depends on the view; they share the pair's plan, which can
    take longer than all of them"""
    (label, kind, kw), a, b, views = job
    return [(a, b, view, measure(kind, a, b, view, order_every=6, **kw) if iv == 0 else _measure_view(kind, a, b, view, kw))
            for iv, view in enumerate(views)]


def _check_line(label, runs):
    """the line of one interaction from its runs [(a, b, view, what measure() found)]: (the line, its failures)"""
    fails, worst, n = [], {}, len(runs)
    for a, b, view, m in runs:
        for kk, val in m.items():
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                worst[kk] = max(worst.get(kk, 0.0), val)
        seen = set()
        for chk, detail in m['failures']:
            if chk not in seen:               # one line a check and pair, the first moment
                seen.add(chk)
                fails.append((label, chk, '%s with %s, view %g: %s' % (a, b, view, detail)))
    bad = len(fails)
    line = ('  %-13s %d runs: touch %.1f px, depth %.3f, in body %.3f, foot slide %.3f, off ground %.3f, limb %.4f, '
            'hand %.2f/frame (jump %.2f), head %.2f (jump %.3f), wrist %.0f deg, skins %.1f px apart %.3f in, '
            'arm on a face %.0f%%, best face hidden %.0f%%, reach bow short %.3f ease %.2f, look off %.0f deg%s: %s'
            % (label, n, worst.get('touch_px', 0), worst.get('touch_depth', 0), worst.get('inside', 0), worst.get('slide', 0),
               worst.get('ground', 0), worst.get('bone', 0), worst.get('hand_step', 0), worst.get('hand_jerk', 0),
               worst.get('head_step', 0), worst.get('head_jerk', 0), worst.get('wrist', 0), worst.get('meet', 0) * REF_K,
               worst.get('press', 0), 100 * worst.get('face_arm', 0), 100 * worst.get('face_hidden', 0), worst.get('arc_short', 0),
               worst.get('ease', 0), worst.get('look', 0),
               ', seams %.3f apart (speed %.2f)' % (worst['seam'], worst.get('seam_v', 0)) if 'seam' in worst else '',
               'ok' if not bad else '%d FAILED' % bad))
    return line, fails


def checks(pairs=PAIRS, views=VIEWS, out=print, only=None):
    """Measure every interaction for every pair of builds at 30 fps (see TOL), the contacts on the screen at each
    view, and print one line an interaction (only: the labels or move names to run, None for all). Returns (number
    of interactions, list of failures)."""
    fails = []
    gap = hand_field_gap()
    if gap > 1e-9:
        fails.append(('hands', 'field', 'the fast hand field differs from motionkit.hands by %.2g' % gap))
    todo = [x for x in INTERACTIONS if only is None or x[0] in only or x[1] in only]
    import multiprocessing
    jobs = []
    for x in todo:
        label, kind, kw = x
        for a, b in pairs:
            vs = CHECK_VIEWS.get(label, views) if views is VIEWS else views
            if label in WIDE_VIEWS and solve(kind, 0.0, 0.0, a, b, vs[0], **kw).wide:
                vs = tuple(vs) + WIDE_VIEWS[label]
            jobs.append((x, a, b, vs))
    with multiprocessing.Pool() as pool:             # side by side on every core, told in the list's order
        got = pool.imap(_check_one, jobs, chunksize=1)
        for x in todo:
            line, bad = _check_line(x[0], [run for j in jobs if j[0] is x for run in next(got)])
            out(line)
            fails += bad
    for label, chk, detail in fails:
        out('  FAIL %s / %s: %s' % (label, chk, detail))
    return len(todo), fails


def _measure_view(kind, a, b, view, kw, fps=FPS, every=6):
    """the checks that depend on the view, at another view: the contacts on the screen and the paint order (every
    `every` frames and at each hit), the faces (every third frame)"""
    probe = Scene(a, b, view)
    probe.kind = kind
    MOVES[kind](probe, 0.0, **kw)
    n0, n1 = int(math.floor(probe.start * fps)), int(math.ceil(probe.end * fps))
    hit_frames = {int(round(h * fps)) for h, _ in probe.hits}
    m = dict(touch_px=0.0, touch_depth=0.0, cycles=0)
    fails = []
    vv = np.array(probe.V())
    m.update(face_arm=0.0, face_hidden=0.0)
    run = 0
    for i in range(n0, n1 + 1):
        if (i - n0) % every and i not in hit_frames and (i - n0) % 3:
            continue
        t = i / fps
        sc = solve(kind, t, 0.0, a, b, view, REF_K, **kw)
        arm_c, best = face_facts(sc)
        if (i - n0) % 3 == 0:                  # the faces are sampled every third frame: two samples in a row is too long
            run = run + 1 if arm_c > TOL['face_arm'] + 1e-9 else 0
            m['face_arm'] = max(m['face_arm'], arm_c if run > 1 else 0.0)
            if run == 2:
                fails.append(('face', 'an arm or a hand covers %.0f%% of a face for more than %d frames at %.2f s' % (100 * arm_c, FACE_PASS, t)))
        if best is not None:
            m['face_hidden'] = max(m['face_hidden'], 1 - best)
            if best < TOL['face'] - 1e-9:
                fails.append(('face', 'no face readable at %.2f s: the better seen one shows %.0f%%' % (t, 100 * best)))
        if (i - n0) % every and i not in hit_frames:
            continue
        for name, fa, fb, on in sc.contacts:
            if on:
                dv = np.asarray(fa(), float) - np.asarray(fb(), float)
                dist, dep = float(np.linalg.norm(dv)), abs(float(np.dot(dv, vv)))
                px = math.sqrt(max(dist * dist - dep * dep, 0.0)) * REF_K
                m['touch_px'], m['touch_depth'] = max(m['touch_px'], px), max(m['touch_depth'], dep)
                if dist > TOL['touch']:
                    fails.append(('touch', '%s at %.2f s: %.1f px apart on screen, %.3f in depth' % (name, t, px, dep)))
        units = []
        for P in sc.people():
            units += body_units(sc, P)
        _, broken = paint_order(sc, units)
        if broken:
            m['cycles'] += 1
            fails.append(('order', 'parts hide each other in a ring at %.2f s: %s' % (t, broken[0][:2])))
    m['failures'] = fails
    return m


def _stretched(P, part='fore', k=1.08):
    """the self-test's broken build: P with one limb made longer"""
    st = copy.deepcopy(P.st)
    st['build'][part] *= k
    P.st, P.B = st, st['build']


def selftest(out=None):
    """Prove that each check catches what it is for: the handshake is run clean (no failure), then broken on
    purpose, one way a check (a pair offset on the screen, offset only in depth, a hand in the other's chest, a
    sliding foot, both feet off the ground, a limb that grows, a joint past its limit, a hand that pops for one
    frame, a wrist bent back, a forearm across a face, both faces hidden, palms apart, hands run into each other, a
    hand off its wrist, a hand on a straight line, a hand that starts at full speed), three bars are laid in a ring
    for the paint order, and a pair that cannot reach is tried. Returns the list of what was NOT caught."""
    global WRIST_MAX
    a, b = PAIRS[0]
    missed = []
    clean = measure('handshake', a, b)
    if clean['failures']:
        missed.append('the clean handshake fails: %s' % (clean['failures'][0],))

    def moved(dv):
        def tamper(sc, i, t):
            spec = sc.B.arms['R']
            if spec and 'at' in spec:
                spec['at'] = np.asarray(spec['at'], float) + np.array(dv)
        return tamper

    def chest(sc, i, t):
        if 0.3 < t < 0.6:
            sc.A.arms['R'] = {'at': sc.B.world((0.05, 0.0, sc.B.sh_y() + .45 * sc.B.B['torso'])), 'swivel': 20.0}

    def slide(sc, i, t):
        sc.A.x += .02 * i

    def air(sc, i, t):
        for nm in 'RL':
            f, y, pitch = sc.A.pose['foot' + nm]
            sc.A.pose['foot' + nm] = (f, y - .09, pitch)

    def grow(sc, i, t):
        if i > 12:
            _stretched(sc.A)

    def bend(sc, i, t):
        sc.A.arms['L'] = {'ang': dict(flex=0.0, abd=6.0, elbow=176.0, twist=0.0)}

    def pop(sc, i, t):
        if i == 30:
            sc.A.arms['L'] = {'ang': dict(REST_ARM, flex=44.0)}

    def back(sc, i, t):
        h3 = sc.A.hand3['R']
        if h3 and -0.2 < t < 0.2:
            sc.A.hand3['R'] = dict(h3, d=np.array((-1.0, 0.0, 0.0)), t=np.array((0.0, 0.0, -1.0)), w=1.0)
    def over_face(sc, i, t):                   # b lifts the near (left) forearm across the face
        Bq = sc.B
        hc = Bq.world((Bq.B['headFwd'] + .55, -.25, Bq.top() + Bq.B['headRy'] * 1.15))
        sc.B.arms['L'] = {'at': hc, 'swivel': 60.0}

    def wall(sc, i, t):                        # b, as tall as a, stands across a's face, turned away from the lens
        sc.B.x, sc.B.z, sc.B.heading = sc.A.x + .35, sc.A.z + 1.1, 270.0

    def shifted(k):
        """b's 3D hand moved k head units along its palm's normal once solved (+ into a's palm, - away from it)"""
        def tamper(sc, i, t):
            def go():
                hd = sc.B.hands.get('R')
                if hd is not None and 0.0 <= t <= .2:
                    hd.W = hd.W + hd.n * k
            sc.late = list(sc.late) + [go]
        return tamper

    def loose(sc, i, t):                       # the 3D hand slips off its wrist
        def off():
            if 'R' in sc.A.hands:
                sc.A.hands['R'].W = sc.A.hands['R'].W + np.array((.0, .0, .01))
        sc.late = list(sc.late) + [off]
    ref = measure('handshake', a, b, order_every=0)
    path = {}

    def line(bow, ease):
        """b's hand goes to the clasp on a straight line (bow 0) or a bowed one, eased or not"""
        def tamper(sc, i, t):
            if 'start' not in path:                # the clean move's wrist at the start and at the clasp, its swivel
                for tt in (ref_t0, 0.0):
                    s2 = solve('handshake', tt, 0.0, a, b, 0.0, REF_K)
                    path[tt] = s2.B.J('wristR')
                path['start'], path['sw'] = True, s2.B.swivel.get('R', 30.0)
            if ref_t0 <= t < 0.0:
                u = (t - ref_t0) / -ref_t0
                k = F.smooth(u) if ease else u
                q = path[ref_t0] + (path[0.0] - path[ref_t0]) * k + UP * bow * math.sin(math.pi * k)
                sc.B.arms['R'] = {'at': q, 'swivel': path['sw']}
        return tamper
    probe = Scene(a, b, 0.0)
    probe.kind = 'handshake'
    MOVES['handshake'](probe, 0.0)
    ref_t0 = probe.start + .1
    cases = (('a pair offset on the screen', 'touch', moved((.07, 0.0, .05))), ('a pair offset only in depth', 'touch', moved((0.0, .08, 0.0))),
             ('a hand in the chest', 'inside', chest), ('a sliding foot', 'slide', slide), ('feet off the ground', 'ground', air),
             ('a limb that grows', 'bone', grow), ('a joint past its limit', 'limits', bend), ('a hand that pops', 'pop', pop),
             ('a wrist bent back', 'wrist', back), ('a forearm across a face', 'face', over_face), ('both faces hidden', 'face', wall),
             ('palms apart', 'meet', shifted(-.06)), ('hands run into each other', 'meet', shifted(.08)), ('a hand off its wrist', 'attach', loose),
             ('a hand on a straight line', 'arc', line(0.0, True)), ('a hand that starts at full speed', 'arc', line(.3, False)))
    for label, chk, tamper in cases:
        keep = WRIST_MAX
        if chk == 'wrist':
            WRIST_MAX = 175.0                  # without the solver's own stop, the check must still see it
        try:
            m = measure('handshake', a, a if tamper is wall else b, tamper=tamper, order_every=0)
        finally:
            WRIST_MAX = keep
        got = sorted({c for c, _ in m['failures']})
        ok = chk in got
        if ok and label.endswith('in depth'):   # nothing to see on the screen at view 0: only the depth says it
            ok = m['touch_px'] < 1.0 and m['touch_depth'] > TOL['touch']
        if ok and label == 'a hand that starts at full speed':      # the bow is there: only the start is wrong
            ok = all('ease' in d or 'speed' in d for c, d in m['failures'] if c == 'arc')
        if ok and label == 'both faces hidden':
            ok = any('readable' in d for c, d in m['failures'] if c == 'face')
        if not ok:
            missed.append('%s was not caught by the %s check (it reported %s)' % (label, chk, got or 'nothing'))
        if out:
            out('  self-test %-28s -> %s' % (label, 'caught by ' + chk if ok else 'NOT CAUGHT'))
    # the order check: three bars laid in a ring (each passes in front of the next) cannot be painted one after
    # another; two that only cross can
    ring = Scene(a, b, 0.0)
    tri = [np.array((math.cos(i * 2.0944), 0.0, math.sin(i * 2.0944))) for i in range(3)]
    bars = []
    for i in range(3):
        p, q = tri[i], tri[(i + 1) % 3]
        e = (q - p) * .2
        bars.append(Unit('bar%d' % i, None, (0.0, i), None, [O.Capsule(tuple(p - e + (0.0, .3, 0.0)), tuple(q - (0.0, .3, 0.0)), .08)]))
    ok = bool(paint_order(ring, bars)[1]) and not paint_order(ring, bars[:2])[1]
    if not ok:
        missed.append('three bars in a ring were not reported by the order check')
    if out:
        out('  self-test %-28s -> %s' % ('parts that hide in a ring', 'caught by order' if ok else 'NOT CAUGHT'))
    def away(sc, i, t):
        sc.B.pose['turn'] = float(sc.B.pose.get('turn') or 0.0) + 25.0
    m = measure('point', a, b, tamper=away, order_every=0)
    ok = sorted({c for c, _ in m['failures']}) == ['look']
    if not ok:
        missed.append('a head that looks past the thing was not caught by the look check (it reported %s)' % sorted({c for c, _ in m['failures']}))
    if out:
        out('  self-test %-28s -> %s' % ('a head that looks past it', 'caught by look' if ok else 'NOT CAUGHT'))
    # the high five's plan judges the faces frame by frame from each view: the slap a broad and a slim pair plans for
    # the views 0 and ±35 covers a face at 60, which the judge must see; the plan asked for ±60 must clear it
    a2, b2 = 'pop-max', 'pop-rui'
    usual, wide = (solve('high_five', 0.0, 0.0, a2, b2, 0.0, views=v).plan for v in (None, (60.0, -60.0)))
    judge = lambda pl, v: _face_runs(Scene(a2, b2, 0.0), 'high_five', {}, pl, -.85, 1.2, v)
    ok = judge(usual, (60.0,)) > 0 and judge(wide, (60.0, -60.0)) == 0
    if not ok:
        missed.append('a slap in front of a face at view 60 was not caught by the face judge of the plan')
    if out:
        out('  self-test %-28s -> %s' % ('a slap before a face at 60', 'caught by the plan' if ok else 'NOT CAUGHT'))
    def upright(sc, i, t):                     # the helper pulls standing straight: arms only, no weight
        sc.A.pose['lean'] = max(float(sc.A.pose.get('lean') or 0.0), 1.0)
    m = measure('help_up', a, b, tamper=upright, order_every=0)
    ok = 'pull' in {c for c, _ in m['failures']} and not measure('help_up', a, b, order_every=0)['failures']
    if not ok:
        missed.append('a pull with no weight behind it was not caught by the pull check (it reported %s)' % sorted({c for c, _ in m['failures']}))
    if out:
        out('  self-test %-28s -> %s' % ('a pull with no weight', 'caught by pull' if ok else 'NOT CAUGHT'))
    def tipped(sc, i, t):                      # one end's hands carry it a hand higher than the other's
        for nm in 'RL':
            spec = sc.B.arms[nm]
            if spec and 'at' in spec:
                spec['at'] = np.asarray(spec['at'], float) + UP * .3
    m = measure('carry', a, b, tamper=tipped, order_every=0, steps=1)
    ok = 'level' in {c for c, _ in m['failures']} and measure('carry', a, b, order_every=0, steps=1).get('level', 9.0) < 1.0
    if not ok:
        missed.append('a box carried with one end high was not caught by the level check (it reported %s)' % sorted({c for c, _ in m['failures']}))
    if out:
        out('  self-test %-28s -> %s' % ('a carried box that tips', 'caught by level' if ok else 'NOT CAUGHT'))
    # the walk off: a pop or a hitch where the turn hands over to the walk (a footfall: the pop check rests there,
    # the seam check does not), and a body that spins on the spot instead of turning on the ball of a foot
    probe = Scene(a, b, 0.0)
    probe.kind = 'walk_off'
    MOVES['walk_off'](probe, 0.0)
    t_turn, t_go = probe.seams[0], probe.seams[-1]
    start = {}

    def lurch(sc, i, t):                       # the trunk a degree further over from the first frame of the walk
        if t >= t_go:
            sc.A.pose['lean'] = float(sc.A.pose.get('lean') or 0.0) + 1.0

    def hitch(sc, i, t):                       # ... starts to lean on at once (30 degrees a second), no ease
        if t >= t_go:
            sc.A.pose['lean'] = float(sc.A.pose.get('lean') or 0.0) + 30.0 * (t - t_go)

    def spin(sc, i, t):                        # the body turns about its own middle: the balls of the feet slide
        if t <= t_turn:
            start['at'] = (sc.A.x, sc.A.z)
        elif t < t_go and 'at' in start:
            sc.A.x, sc.A.z = start['at']
    clean = measure('walk_off', a, b, order_every=0)['failures']
    for label, chk, tamper, word in (('a lurch where the walk starts', 'seam', lurch, 'jumps'),
                                     ('a hitch where the walk starts', 'seam', hitch, 'speed'),
                                     ('a body that spins on the spot', 'slide', spin, 'slid')):
        m = measure('walk_off', a, b, tamper=tamper, order_every=0)
        ok = not clean and any(c == chk and word in d for c, d in m['failures'])
        if not ok:
            missed.append('%s was not caught by the %s check (it reported %s)' % (label, chk, sorted({c for c, _ in m['failures']})))
        if out:
            out('  self-test %-28s -> %s' % (label, 'caught by ' + chk if ok else 'NOT CAUGHT'))
    m = measure('shoulder', 'pop-leo', 'pop-sam', order_every=0)
    ok = any(c == 'reach' for c, _ in m['failures'])
    if not ok:
        missed.append('a child reaching for a tall shoulder was not reported as out of reach')
    if out:
        out('  self-test %-28s -> %s' % ('a pair that cannot reach', 'caught by reach' if ok else 'NOT CAUGHT'))
    return missed


# ---------------------------------------------------------------------------------------------- the review sheets
SHEET_K = 30.0                     # px a head unit on the strips
CELL_W, ROW_H = 232, 250           # a phase's cell; a strip's height (its label, the pair, the captions)
STRIPS = (
    ('greetings', 'TOGETHER: a handshake, a high five, a fist bump', (
        ('handshake', 'handshake', {}, 'pop-sam', 'pop-iris', 0.0, (-.6, -.25, 0.0, .27, .45, 1.1, 1.45, 2.0)),
        ('handshake', 'handshake', {}, 'pop-bruno', 'pop-nana', -35.0, (-.6, -.25, 0.0, .27, .45, 1.1, 1.45, 2.0)),
        ('high five', 'high_five', {}, 'pop-sam', 'pop-nana', 0.0, (-.78, -.5, -.17, -.06, 0.0, .19, .6, 1.2)),
        ('high five', 'high_five', {}, 'pop-max', 'pop-rui', 35.0, (-.78, -.5, -.17, -.06, 0.0, .19, .6, 1.2)),
        ('fist bump', 'fist_bump', {}, 'pop-max', 'pop-rui', 0.0, (-.72, -.45, -.15, -.05, 0.0, .19, .55, 1.05)),
        ('fist bump', 'fist_bump', {}, 'pop-sam', 'pop-nana', -35.0, (-.72, -.45, -.15, -.05, 0.0, .19, .55, 1.05)))),
    ('touch', 'TOGETHER: a hug, a hand on a shoulder', (
        ('hug', 'hug', {}, 'pop-sam', 'pop-iris', 0.0, (-1.6, -1.12, -.7, -.3, 0.0, .3, 1.5, 1.95)),
        ('hug', 'hug', {}, 'pop-max', 'pop-rui', -35.0, (-1.6, -1.12, -.7, -.3, 0.0, .3, 1.5, 1.95)),
        ('hug', 'hug', {}, 'pop-bruno', 'pop-nana', 35.0, (-1.6, -1.12, -.7, -.3, 0.0, .3, 1.5, 1.95)),
        ('shoulder pat', 'shoulder', {'how': 'pat'}, 'pop-sam', 'pop-nana', 0.0, (-.7, -.4, -.2, 0.0, .16, .32, .9, 1.6)),
        ('shoulder pat', 'shoulder', {'how': 'pat'}, 'pop-bruno', 'pop-nana', -35.0, (-.7, -.4, -.2, 0.0, .16, .32, .9, 1.6)),
        ('steady hand', 'shoulder', {'how': 'steady'}, 'pop-max', 'pop-rui', 35.0, (-.8, -.5, -.3, 0.0, .6, 1.2, 1.5, 2.1)),
        ('steady hand', 'shoulder', {'how': 'steady'}, 'pop-sam', 'pop-iris', 0.0, (-.8, -.5, -.3, 0.0, .6, 1.2, 1.5, 2.1)))),
    ('give-talk-walk', 'TOGETHER: a thing handed over, a talk in turns, a walk side by side in step', (
        ('hand over', 'hand_over', {}, 'pop-sam', 'pop-iris', 0.0, (-1.0, -.84, -.4, -.1, 0.0, .45, .7, 1.4)),
        ('hand over', 'hand_over', {}, 'pop-bruno', 'pop-nana', -35.0, (-1.0, -.84, -.4, -.1, 0.0, .45, .7, 1.4)),
        ('talk', 'talk', {}, 'pop-sam', 'pop-iris', 0.0, (.1, .5, 1.1, 1.6, 2.1, 2.7, 3.2, 4.0)),
        ('talk', 'talk', {}, 'pop-bruno', 'pop-nana', -35.0, (.1, .5, 1.1, 1.6, 2.1, 2.7, 3.2, 4.0)),
        ('stroll', 'stroll', {'follow': True}, 'pop-sam', 'pop-iris', 55.0, (0.0, .135, .27, .405, .54, .675, .81, .945)),
        ('stroll', 'stroll', {'follow': True}, 'pop-max', 'pop-rui', 75.0, (0.0, .135, .27, .405, .54, .675, .81, .945)),
        ('stroll', 'stroll', {'follow': True}, 'pop-nana', 'pop-sam', 110.0, (0.0, .135, .27, .405, .54, .675, .81, .945)))),
)
# every contact close up: (label, move, kw, a, b, view, seconds after t0, which contact is in the middle)
CLOSE = (
    ('the clasp', 'handshake', {}, 'pop-sam', 'pop-iris', 0.0, .12, 0), ('the clasp', 'handshake', {}, 'pop-sam', 'pop-iris', 35.0, .12, 0),
    ('the clasp, big with short', 'handshake', {}, 'pop-bruno', 'pop-nana', -35.0, .9, 0),
    ('the slap', 'high_five', {}, 'pop-sam', 'pop-nana', 0.0, 0.0, 0), ('the slap', 'high_five', {}, 'pop-max', 'pop-rui', 35.0, 0.0, 0),
    ('the bump', 'fist_bump', {}, 'pop-max', 'pop-rui', 0.0, 0.0, 0), ('the bump', 'fist_bump', {}, 'pop-sam', 'pop-nana', -35.0, 0.0, 0),
    ('both hold it', 'hand_over', {}, 'pop-sam', 'pop-iris', 0.0, .3, None), ('both hold it', 'hand_over', {}, 'pop-sam', 'pop-iris', 35.0, .3, None),
    ('the taker has it', 'hand_over', {}, 'pop-bruno', 'pop-nana', -35.0, .7, None),
    ('on the shoulder', 'shoulder', {'how': 'steady'}, 'pop-sam', 'pop-iris', 0.0, .7, 0),
    ('on the shoulder', 'shoulder', {'how': 'steady'}, 'pop-max', 'pop-rui', 35.0, .7, 0),
    ('a pat lands', 'shoulder', {'how': 'pat'}, 'pop-bruno', 'pop-nana', -35.0, .32, 0),
    ('a pat, lifted', 'shoulder', {'how': 'pat'}, 'pop-sam', 'pop-nana', 0.0, .16, 0),
    ('the hug, side on', 'hug', {}, 'pop-sam', 'pop-iris', 0.0, .6, None),
    ('hands on her back', 'hug', {}, 'pop-sam', 'pop-iris', 35.0, .6, 0),
    ('hands on his back', 'hug', {}, 'pop-sam', 'pop-iris', -35.0, .6, 2),
    ('arms over, arms under', 'hug', {}, 'pop-max', 'pop-rui', 35.0, .6, None),
    ('hands on his back', 'hug', {}, 'pop-max', 'pop-rui', -35.0, .6, 2),
    ('big with short', 'hug', {}, 'pop-bruno', 'pop-nana', 0.0, .6, None),
    ('on her shoulders', 'hug', {}, 'pop-bruno', 'pop-nana', 35.0, .6, 0),
)
# round 2: the new moves, a strip each, then their contacts close up
STRIPS2 = (
    ('toast', 'TOGETHER: a toast (the glasses meet rim to rim, then each drinks)', (
        ('toast', 'toast', {}, 'pop-sam', 'pop-iris', 0.0, (-1.0, -.5, 0.0, .3, .9, 1.4, 1.9, 2.6)),
        ('toast', 'toast', {}, 'pop-max', 'pop-rui', 35.0, (-1.0, -.5, 0.0, .3, .9, 1.4, 1.9, 2.6)),
        ('toast', 'toast', {}, 'pop-bruno', 'pop-nana', -35.0, (-1.0, -.5, 0.0, .3, .9, 1.4, 1.9, 2.6)))),
    ('point', 'TOGETHER: one points at a thing, the other follows the arm (both heads end on it)', (
        ('point', 'point', {}, 'pop-sam', 'pop-iris', 0.0, (-1.4, -1.0, -.6, -.3, 0.0, .5, 1.8, 2.5)),
        ('point', 'point', {}, 'pop-max', 'pop-rui', 35.0, (-1.4, -1.0, -.6, -.3, 0.0, .5, 1.8, 2.5)),
        ('point', 'point', {}, 'pop-nana', 'pop-bruno', -35.0, (-1.4, -1.0, -.6, -.3, 0.0, .5, 1.8, 2.5)))),
    ('back-pat', 'TOGETHER: a pat on the back (from a step behind; the one patted looks round)', (
        ('back pat', 'back_pat', {}, 'pop-sam', 'pop-iris', 0.0, (-1.0, -.5, -.2, 0.0, .15, .6, 1.2, 1.8)),
        ('back pat', 'back_pat', {}, 'pop-max', 'pop-rui', 35.0, (-1.0, -.5, -.2, 0.0, .15, .6, 1.2, 1.8)),
        ('back pat', 'back_pat', {}, 'pop-bruno', 'pop-nana', -35.0, (-1.0, -.5, -.2, 0.0, .15, .6, 1.2, 1.8)))),
    ('walk-up', 'TOGETHER: walk up to each other, stop, and straight on into a handshake or a hug (no jump at the seam)', (
        ('walk up, handshake', 'walk_up', {}, 'pop-sam', 'pop-iris', 0.0, (-3.75, -3.3, -2.8, -2.2, -1.5, -1.0, -.5, 0.0)),
        ('walk up, hug', 'walk_up', {'then': 'hug'}, 'pop-bruno', 'pop-nana', 30.0, (-4.4, -3.9, -3.3, -2.8, -2.2, -1.6, -1.0, 0.0)))),
    ('stroll-start-stop', 'TOGETHER: a walk that starts from standing (the first right heel down at 0) and stops (the trailing foot beside)', (
        ('stroll, start', 'stroll', {'follow': True, 'start': True, 'stop': True, 'steps': 3}, 'pop-sam', 'pop-iris', 55.0,
         (-.5, -.3, -.15, 0.0, .27, 1.62, 1.85, 2.3)),
        ('stroll, start', 'stroll', {'follow': True, 'start': True, 'stop': True, 'steps': 3}, 'pop-max', 'pop-rui', 0.0,
         (-.5, -.3, -.15, 0.0, .27, 1.62, 1.85, 2.3)))),
)
CLOSE2_TITLE = 'TOGETHER, round 2: the new contacts close up'
CLOSE2 = (
    ('the clink', 'toast', {}, 'pop-sam', 'pop-iris', 0.0, 0.0, 0), ('the clink', 'toast', {}, 'pop-max', 'pop-rui', 35.0, 0.0, 0),
    ('the clink', 'toast', {}, 'pop-bruno', 'pop-nana', -35.0, 0.0, 0),
)

# round 3: more moves, a strip each, then their contacts close up
STRIPS3 = (
    ('help-up', 'TOGETHER: a hand up (one kneels, the other braces a foot back and leans back to pull; up, settle, let go)', (
        ('help up', 'help_up', {}, 'pop-sam', 'pop-iris', 0.0, (-1.2, -.5, 0.0, .3, .62, .95, 1.3, 2.3)),
        ('help up', 'help_up', {}, 'pop-max', 'pop-rui', 35.0, (-1.2, -.5, 0.0, .3, .62, .95, 1.3, 2.3)),
        ('help up', 'help_up', {}, 'pop-bruno', 'pop-nana', -35.0, (-1.2, -.5, 0.0, .3, .62, .95, 1.3, 2.3)))),
    ('carry', 'TOGETHER: a box carried between two (bend to it together, lift it level, walk in step: one forwards, one '
              'backwards; set it down together)', (
        ('carry', 'carry', {'follow': True}, 'pop-sam', 'pop-iris', 0.0, (-3.0, -2.1, -1.2, -.3, .6, 2.0, 3.7, 5.0)),
        ('carry', 'carry', {'follow': True}, 'pop-max', 'pop-rui', 35.0, (-3.0, -2.1, -1.2, -.3, .6, 2.0, 3.7, 5.0)),
        ('carry', 'carry', {'follow': True}, 'pop-bruno', 'pop-nana', -35.0, (-3.0, -2.1, -1.2, -.3, .6, 2.0, 3.7, 5.0)))),
    ('pass-across', 'TOGETHER: a book passed across a table, both seated (one slides it over, the other takes it, both sit back)', (
        ('pass across', 'pass_across', {}, 'pop-sam', 'pop-iris', 0.0, (-1.45, -.9, -.5, -.2, 0.0, .4, .9, 2.0)),
        ('pass across', 'pass_across', {}, 'pop-max', 'pop-rui', 35.0, (-1.45, -.9, -.5, -.2, 0.0, .4, .9, 2.0)),
        ('pass across', 'pass_across', {}, 'pop-bruno', 'pop-nana', -35.0, (-1.45, -.9, -.5, -.2, 0.0, .4, .9, 2.0)))),
    ('walk-up-held', 'TOGETHER: walk up with a thing in hand (the glass or the parcel carried all the way, that arm still; '
                     'then the toast, the hand over)', (
        ('walk up, toast', 'walk_up', {'then': 'toast'}, 'pop-sam', 'pop-iris', 0.0, (-3.2, -2.6, -2.0, -1.5, -1.0, -.5, 0.0, 1.6)),
        ('walk up, hand over', 'walk_up', {'then': 'hand_over'}, 'pop-max', 'pop-rui', 35.0, (-3.2, -2.6, -2.0, -1.5, -1.0, -.5, 0.0, 1.0)))),
    ('dance-turn', 'TOGETHER: a dance turn (he lifts her hand over her head; up on the ball of one foot, once round '
                   'under it, down on the other foot on the beat; the hands come down and part)', (
        ('dance turn', 'dance_turn', {}, 'pop-sam', 'pop-iris', 0.0, (-2.35, -1.6, -1.1, -.75, -.4, 0.0, .45, 1.5)),
        ('dance turn', 'dance_turn', {}, 'pop-max', 'pop-rui', 35.0, (-2.35, -1.6, -1.1, -.75, -.4, 0.0, .45, 1.5)),
        ('dance turn', 'dance_turn', {}, 'pop-bruno', 'pop-nana', -35.0, (-2.35, -1.6, -1.1, -.75, -.4, 0.0, .45, 1.5)))),
)
# round 4: a move, then a turn by stepping into a walk side by side
WALK_OFF_T = (1.5, 2.04, 2.24, 2.44, 2.64, 2.84, 3.25, 3.8)
STRIPS4 = (
    ('walk-off', 'TOGETHER: a handshake or a hug, then both turn by stepping (on the ball of the inside foot, then the other) and '
                 'walk off side by side', (
        ('handshake, walk off', 'walk_off', {}, 'pop-sam', 'pop-iris', -35.0, WALK_OFF_T),
        ('handshake, walk off away', 'walk_off', {'to': -90.0}, 'pop-bruno', 'pop-nana', -35.0, WALK_OFF_T),
        ('hug, walk off', 'walk_off', {'first': 'hug'}, 'pop-sam', 'pop-nana', 35.0, tuple(t + .42 for t in WALK_OFF_T)),
        ('hug, walk off', 'walk_off', {'first': 'hug'}, 'pop-max', 'pop-rui', 0.0, tuple(t + .42 for t in WALK_OFF_T)))),
)
FLOOR4_TITLE = ('TOGETHER: the feet of a walk off seen from above (a planted foot is outlined, a foot in the air faint; a fan is '
                'a foot turning on its ball)')
FLOOR4 = (('handshake, walk off', 'walk_off', {}, 'pop-sam', 'pop-iris', 1.9, 4.6),
          ('handshake, walk off away', 'walk_off', {'to': -90.0}, 'pop-bruno', 'pop-nana', 1.9, 4.6),
          ('hug, walk off', 'walk_off', {'first': 'hug'}, 'pop-sam', 'pop-nana', 2.3, 5.0),
          ('hug, walk off', 'walk_off', {'first': 'hug'}, 'pop-max', 'pop-rui', 2.3, 5.0))
CLOSE3_TITLE = 'TOGETHER, round 3: the new contacts close up'
CLOSE3 = (
    ('the grip', 'help_up', {}, 'pop-sam', 'pop-iris', 0.0, .2, 0), ('the pull', 'help_up', {}, 'pop-max', 'pop-rui', 35.0, .62, 0),
    ('the pull, big with short', 'help_up', {}, 'pop-bruno', 'pop-nana', -35.0, .62, 0),
    ('hands on the box', 'carry', {}, 'pop-max', 'pop-rui', 35.0, .6, 0), ('the far end', 'carry', {}, 'pop-max', 'pop-rui', 35.0, .6, 2),
    ('taking hold', 'carry', {}, 'pop-sam', 'pop-iris', 0.0, -2.0, 1), ('down together', 'carry', {}, 'pop-bruno', 'pop-nana', -35.0, 4.4, 4),
    ('a hand slides it', 'pass_across', {}, 'pop-sam', 'pop-iris', 0.0, -.4, 0), ('both hands on it', 'pass_across', {}, 'pop-max', 'pop-rui', 35.0, 0.0, 1),
    ('her hand taken', 'dance_turn', {}, 'pop-max', 'pop-rui', 35.0, -2.35, 0), ('palm on palm, she turns', 'dance_turn', {}, 'pop-sam', 'pop-iris', 0.0, -.75, 0),
    ('the hands come down', 'dance_turn', {}, 'pop-bruno', 'pop-nana', 0.0, .45, 0),
)


def _brand():
    """the plain brand the review sheets are drawn on"""
    return style.load(os.path.join(os.path.dirname(C.KIT), 'examples', 'blank', 'brand.json'))


def _cap(ctx, boxes, s, x, y, w, size=12.0, col='ink', fname='mono'):
    """a caption that fits in w px (it shrinks until it does), its box noted for the collision count"""
    while C.text_w(s, size, fname) > w and size > 7.0:
        size -= .5
    look.label(ctx, s, x, y, size, col, fname, 'l')
    boxes.append((x, y - size, x + C.text_w(s, size, fname), y + .3 * size, s))


def _overlaps(boxes, people):
    """the captions that run into another caption or into a drawn person: a list of (caption, what it runs into)"""
    hit = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                hit.append((a[4], b[4]))
        for b in people:
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                hit.append((a[4], 'a person'))
    return hit


def sheets(base, out=None, only=None):
    """Draw the review sheets next to `base` (out/together/together.png -> together-greetings.png, ...): every
    interaction as a strip of eight phases, for two pairs of builds and two views each, and every contact close up
    (only: a set of sheet names, 'hands', 'hands2' and 'hands3' for the close-ups). Returns (paths, the captions that collide)."""
    _brand()
    S = look.S()
    stem = base[:-4] if base.lower().endswith('.png') else base
    os.makedirs(os.path.dirname(stem) or '.', exist_ok=True)
    made, clash = [], []
    left, top = 32, 64
    for name, title, rows in STRIPS + STRIPS2 + STRIPS3 + STRIPS4:
        if only is not None and name not in only:
            continue
        W, H = left * 2 + CELL_W * 8, top + ROW_H * len(rows) + 16
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        C.src(ctx, S.bg)
        ctx.paint()
        caps, people = [], []
        _cap(ctx, caps, title, left, 40, W - 2 * left, 22, 'ink', 'display')
        for r, (label, kind, kw, a, b, view, times) in enumerate(rows):
            y0 = top + r * ROW_H
            ground = y0 + ROW_H - 30
            _cap(ctx, caps, '%s: %s with %s, view %g' % (label, a[4:], b[4:], view), left, y0 + 14, CELL_W * 4, 13, 'ink', 'mono')
            ctx.save()
            C.src(ctx, S.col('muted'))
            ctx.set_line_width(1.0)
            ctx.move_to(left, ground + .5)
            ctx.line_to(W - left, ground + .5)
            ctx.stroke()
            ctx.restore()
            height = SHEET_K * F.stature(F.STYLES[a])
            for i, t in enumerate(times):
                x0 = left + i * CELL_W
                ctx.save()
                ctx.rectangle(x0, y0 + 18, CELL_W, ROW_H - 18)
                ctx.clip()
                res = play(ctx, kind, x0 + CELL_W / 2, ground, height, t, 0.0, a, b, view, **kw)
                ctx.restore()
                people += [(max(bx[0], x0), bx[1], min(bx[2], x0 + CELL_W), bx[3]) for bx in res['boxes']]
                _cap(ctx, caps, '%+.2f s  %s' % (t, res['phase']), x0 + 6, ground + 18, CELL_W - 12, 11.5, 'ink', 'mono')
        clash += _overlaps(caps, people)
        path = '%s-%s.png' % (stem, name)
        surf.write_to_png(path)
        made.append(path)
        if out:
            out(path)
    # every contact close up
    for cells, title, suffix in ((CLOSE, 'TOGETHER: every contact close up (the hands are traced with what they touch; the order of the parts '
                                  'comes from depth)', '-hands.png'), (CLOSE2, CLOSE2_TITLE, '-hands2.png'),
                                 (CLOSE3, CLOSE3_TITLE, '-hands3.png')):
        if not cells or (only is not None and suffix[1:-4] not in only):
            continue
        clash += _close_sheet(stem + suffix, title, cells, made, out)
    if only is None or 'walk-off-floor' in only:
        clash += _floor_sheet(stem + '-walk-off-floor.png', FLOOR4_TITLE, FLOOR4, made, out)
    return made, clash


def _floor_plan(ctx, kind, kw, a, b, x, y, k, t0, t1, fps=FPS):
    """the feet of a move from above, frame by frame from t0 to t1: (x, y) the world's middle on the page, k px a
    head unit, +X to the right and +Z (toward the lens at view 0) up; a in the brand's primary, b in its secondary"""
    S = look.S()
    for i in range(int(math.floor(t0 * fps)), int(math.ceil(t1 * fps)) + 1):
        sc = solve(kind, i / fps, 0.0, a, b, 0.0, 1.0, **kw)
        for P, col in ((sc.A, 'primary'), (sc.B, 'secondary')):
            for nm in 'RL':
                st = P.planted.get(nm)
                h, t = P.J('heel' + nm), P.J('toe' + nm)
                d = (t - h)[:2]
                n = np.array((-d[1], d[0])) / max(float(np.linalg.norm(d)), 1e-9) * .17 * P.B['foot']
                pts = [h[:2] + n, t[:2] + .75 * n, t[:2] - .75 * n, h[:2] - n]
                ctx.save()
                ctx.move_to(x + pts[0][0] * k, y - pts[0][1] * k)
                for q in pts[1:]:
                    ctx.line_to(x + q[0] * k, y - q[1] * k)
                ctx.close_path()
                c = S.col(col if st else 'muted')
                if st:
                    C.src(ctx, (c[0], c[1], c[2], .85))
                    ctx.set_line_width(1.0)
                    ctx.stroke()
                else:
                    C.src(ctx, (c[0], c[1], c[2], .12))
                    ctx.fill()
                ctx.restore()


def _floor_sheet(path, title, cells, made, out=None, left=32, top=64):
    """one sheet of floor plans (_floor_plan), four a row; returns the captions that collide"""
    S = look.S()
    cw, ch, k = 440, 470, 70.0
    W, H = left * 2 + cw * len(cells), top + ch + 40
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    C.src(ctx, S.bg)
    ctx.paint()
    caps = []
    _cap(ctx, caps, title, left, 40, W - 2 * left, 22, 'ink', 'display')
    for i, (label, kind, kw, a, b, t0, t1) in enumerate(cells):
        x0 = left + i * cw
        ctx.save()
        ctx.rectangle(x0 + 4, top, cw - 8, ch)
        ctx.clip()
        _floor_plan(ctx, kind, kw, a, b, x0 + cw / 2, top + ch * (.3 if kw.get('to', 90.0) < 0 else .7), k, t0, t1)
        ctx.restore()
        _cap(ctx, caps, '%s: %s, %s' % (label, a[4:], b[4:]), x0 + 6, top + ch + 14, cw - 12, 12, 'ink', 'mono')
        _cap(ctx, caps, '%+.2f to %+.2f s, from above' % (t0, t1), x0 + 6, top + ch + 30, cw - 12, 12, 'muted', 'mono')
    surf.write_to_png(path)
    made.append(path)
    if out:
        out(path)
    return _overlaps(caps, [])


def _close_sheet(path, title, cells, made, out=None, left=32, top=64):
    """one sheet of contacts close up, seven a row; returns the captions that collide"""
    S = look.S()
    cw, ch, k = 264, 250, 118.0
    cols = 7
    nrow = (len(cells) + cols - 1) // cols
    W, H = left * 2 + cw * cols, top + (ch + 34) * nrow + 8
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    C.src(ctx, S.bg)
    ctx.paint()
    caps = []
    _cap(ctx, caps, title, left, 40, W - 2 * left, 22, 'ink', 'display')
    for i, (label, kind, kw, a, b, view, t, focus) in enumerate(cells):
        x0, y0 = left + (i % cols) * cw, top + (i // cols) * (ch + 34)
        height = k * F.stature(F.STYLES[a])
        res = play(None, kind, 0.0, 0.0, height, t, 0.0, a, b, view, **kw)
        px, py = res['contact']
        if focus is not None:
            px, py = res['scene'].screen(res['scene'].contacts[focus][2]())[:2]
        ctx.save()
        ctx.rectangle(x0 + 3, y0, cw - 6, ch)
        ctx.clip()
        play(ctx, kind, x0 + cw / 2 - px, y0 + ch / 2 - py, height, t, 0.0, a, b, view, **kw)
        ctx.restore()
        _cap(ctx, caps, '%s: %s, %s' % (label, a[4:], b[4:]), x0 + 6, y0 + ch + 14, cw - 12, 11.5, 'ink', 'mono')
        _cap(ctx, caps, '%s at %+.2f s, view %g' % (kind, t, view), x0 + 6, y0 + ch + 30, cw - 12, 11.5, 'muted', 'mono')
    surf.write_to_png(path)
    made.append(path)
    if out:
        out(path)
    return _overlaps(caps, [])


if __name__ == '__main__':
    args = sys.argv[1:]
    only = None
    if '--only' in args:                     # --only hug,toast: those interactions' checks, no sheets, no self-test
        i = args.index('--only')
        only = set(args[i + 1].split(','))
        del args[i:i + 2]
    if '--sheet' in args:                    # --sheet toast,hands2: only those sheets, no checks
        i = args.index('--sheet')
        names = set(args[i + 1].split(','))
        del args[i:i + 2]
        made, clash = sheets(args[0] if args else 'out/together/together.png', print, names)
        for cap, other in clash:
            print('  FAIL sheets: the caption "%s" runs into %s' % (cap, other))
        sys.exit(1 if clash else 0)
    base = args[0] if args else 'out/together/together.png'
    made, clash, missed = [], [], []
    print('checks at %d fps, %d px a head unit (a person about %d px tall)' % (FPS, REF_K, round(REF_K * 5.5)))
    if only is None:                         # the sheets and the self-test beside the checks: they share nothing
        import concurrent.futures
        with concurrent.futures.ProcessPoolExecutor(2) as side:
            drawn, tested = side.submit(sheets, base), side.submit(selftest)
            count, fails = checks()
            (made, clash), missed = drawn.result(), tested.result()
        print('\n'.join(made))
    else:
        count, fails = checks(only=only)
    bad = len(fails) + len(missed) + len(clash)
    for line in missed:
        print('  FAIL self-test: ' + line)
    for cap, other in clash:
        print('  FAIL sheets: the caption "%s" runs into %s' % (cap, other))
    print('together: %d interactions, %d failures' % (count, bad))
    sys.exit(1 if bad else 0)
