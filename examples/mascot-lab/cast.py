"""Pom: an original round, soft, borderless mascot on motionkit.rig, drawn the way Rive and app mascots are drawn
(no outlines: form from a shade, a highlight and a lighter belly; big glossy eyes; nub arms; a springy tuft and
ears; a body that jiggles after every move).

    from cast import Pom
    m = Pom(pose_fn, x=640, y=600, s=1.0, soft=False)   # pose_fn(t) -> pose dict (see POSE); soft: gradients
    m.draw(cv, t, mouth=lips_obj.at(t))                  # cv: rig.CairoCanvas or rig.RecordCanvas

python examples/mascot-lab/cast.py out/cast.png    the review sheet: rest, flat and soft, faces, mouths, turns
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import rig  # noqa: E402
from motionkit.rig import Bone, Skeleton, Skin, ellipse, smooth_closed, tube, apply, lerp  # noqa: E402

# every channel a pose may set, with its rest value
POSE = dict(
    x=0.0, y=0.0,              # root offset from the ground point (px at s=1)
    sq=0.0,                    # squash (+) / stretch (-), volume kept; jiggles after a change
    lean=0.0, bend=0.0, nod=0.0,   # hips, belly, head rotation (rad)
    turn=0.0,                  # yaw -1..1: the face slides round the body
    lx=-60.0, ly=80.0, rx=60.0, ry=80.0,     # where each arm points, from its shoulder (px, body space)
    reach=0.0, reach_x=0.0, reach_y=0.0,     # right arm to a WORLD point with this weight
    lfoot=0.0, rfoot=0.0,      # foot lift (px)
    look_x=0.0, look_y=0.0,    # pupils -1..1
    lid=0.0,                   # 0 open .. 1 shut (blinks add to it)
    joy=0.0,                   # happy closed eyes ^ ^
    squint=0.0,                # lower lids up (a smiling eye)
    brow=0.0, brow_tilt=0.0,   # raise -1..1, tilt + angry / - worried (brows show only when they act)
    smile=0.4,                 # mouth corners -1..1
    open=0.0,                  # mouth open when no lip sync is given
    cheek=0.6,
    blink=1.0,                 # 1 = blinks on its own
    jiggle=1.0,                # 1 = the squash rings after a change (soft body)
)


def _bones():
    return [
        Bone('root', None, 0, 0),
        Bone('hips', 'root', 0, -40, rot=-math.pi / 2, length=80),
        Bone('belly', 'hips', 80, 0, length=80),
        Bone('head', 'belly', 80, 0, length=110),
    ]


def _outline():
    """one round body (head and body together), a little wider low down, ground at 0"""
    pts = []
    for i in range(16):
        a = -math.pi / 2 + i * math.tau / 16
        x, y = math.cos(a), math.sin(a)
        rx = 136 + 10 * max(y, 0)                     # fuller below the middle
        ry = 128 if y < 0 else 118
        pts.append((x * rx, -146 + y * ry))
    return smooth_closed(pts, 1.0)


def _belly():
    return smooth_closed([(0, -32), (60, -42), (90, -80), (78, -122), (0, -138), (-78, -122), (-90, -80),
                          (-60, -42)], 1.0)


SK = Skeleton(_bones())
BODY = Skin(_outline(), SK, ['root', 'hips', 'belly', 'head'], falloff=2.2)
BELLY = Skin(_belly(), SK, ['root', 'hips', 'belly', 'head'], falloff=2.2)
SHOULDER = (112, -110)
EAR = (84, -248)
TUFT = (6, -272)
EYE = (50, -168)
MOUTH = (0, -114)
CHEEK = (92, -122)
ARM = 50.0                   # nub arm length


def blink_at(t, seed=0, every=3.1):
    """0..1 lid of an automatic blink (a quick close, a slower open), irregular but repeatable"""
    rnd = lambda i: (math.sin(i * 12.9898 + seed * 78.233) * 43758.5453) % 1
    i = int(t / every)
    for j in (i - 1, i):
        tb = j * every + 0.4 + rnd(j) * (every - 0.6)
        u = t - tb
        if 0 <= u < 0.06:
            return u / 0.06
        if 0.06 <= u < 0.2:
            return 1 - (u - 0.06) / 0.14
    return 0.0


class Pom:
    """the mascot: a pose function of time in, drawn frames out (bones, skin, springs, jiggle, face, mouth)"""

    def __init__(self, pose_fn, x=640.0, y=600.0, s=1.0, seed=0, soft=False):
        self.pose_fn, self.X, self.Y, self.S, self.seed, self.soft = pose_fn, x, y, s, seed, soft
        self._cache = {}
        # follow-through: the squash rings, the body lags a touch, the arms swing after their targets
        self.jig = rig.Follow(lambda t: self._raw(t)['sq'], freq=4.2, zeta=0.32)
        self.lag = rig.Follow(lambda t: [self._raw(t)[k] for k in ('lean', 'nod', 'turn')], freq=5.0, zeta=0.6)
        self.arms = {sd: rig.Follow(lambda t, sd=sd: self._arm_target(t, sd), freq=4.0, zeta=0.45)
                     for sd in (-1, 1)}
        self.springs = {}
        for sd in (-1, 1):
            self.springs[sd] = rig.Spring(lambda t, sd=sd: self._anchor(t, (sd * EAR[0], EAR[1]), 0.3),
                                          lambda t, sd=sd: self._head_angle(t) + sd * 0.55,
                                          34 * s, stiffness=120, damping=7, inertia=0.5, limit=0.6)
        self.tuft = [rig.Spring(lambda t: self._anchor(t, TUFT, 0.4), lambda t: self._head_angle(t) + 0.25,
                                30 * s, stiffness=80, damping=5, inertia=0.7, limit=0.8)]
        self.tuft.append(rig.Spring(lambda t: self._tuft_mid(t), lambda t: self.tuft[0].angle_at(t) + 0.5,
                                    26 * s, stiffness=110, damping=5.5, inertia=0.6, limit=0.8))

    # ---- pose and world
    def _raw(self, t):
        p = dict(POSE)
        p.update(self.pose_fn(t))
        return p

    def pose(self, t):
        """the full pose at t: POSE defaults under pose_fn, with the jiggle and lag applied"""
        p = self._raw(t)
        if p['jiggle']:
            p['sq'] = lerp(p['sq'], self.jig.at(t), p['jiggle'])
        p['lean'], p['nod'], p['turn'] = self.lag.at(t)
        return p

    def world(self, t):
        """bone world matrices and the pose at t (cached)"""
        key = round(t, 5)
        if key not in self._cache:
            if len(self._cache) > 6000:
                self._cache.clear()
            p = self.pose(t)
            S, q = self.S, p['sq']
            W = SK.solve({
                'root': dict(x=self.X + p['x'] * S, y=self.Y + p['y'] * S, sx=S * (1 + q * 0.8), sy=S * (1 - q)),
                'hips': dict(rot=p['lean']), 'belly': dict(rot=p['bend']), 'head': dict(rot=p['nod']),
            })
            self._cache[key] = (W, p)
        return self._cache[key]

    def _head_angle(self, t):
        return SK.angle(self.world(t)[0], 'head')

    def _anchor(self, t, pt, depth):
        W, p = self.world(t)
        return self._face_pts(W, p, [pt], depth)[0]

    def _tuft_mid(self, t):
        a = self.tuft[0].angle_at(t)
        return self._anchor(t, TUFT, 0.4) + 30 * self.S * np.array([math.cos(a), math.sin(a)])

    def _face_pts(self, W, p, pts, depth=1.0):
        """points on the face, carried by the head bone and slid round the body by the turn (depth 1 = the
        front of the face, 0 = the outline), squeezed toward the far side"""
        P = np.array(pts, float)
        tr = p['turn']
        P[:, 0] = P[:, 0] * (1 - 0.25 * abs(tr) * depth) + tr * 50 * depth
        return apply(W['head'] @ SK.inv_setup['head'], P)

    def _shoulder(self, W, p, side):
        return self._face_pts(W, p, [(side * SHOULDER[0], SHOULDER[1])], depth=0.3)[0]

    def _arm_target(self, t, side):
        """the arm's aim (unit vector, world) before its lag"""
        p = self._raw(t)
        W, _ = self.world(t)
        key = 'l' if side < 0 else 'r'
        rot = SK.angle(W, 'belly') - SK.angle(SK.setup(), 'belly')
        c, s_ = math.cos(rot), math.sin(rot)
        lx, ly = p[key + 'x'], p[key + 'y']
        v = np.array([c * lx - s_ * ly, s_ * lx + c * ly])
        v = v / max(np.linalg.norm(v), 1e-6)
        if side > 0 and p['reach'] > 0:
            sh = self._shoulder(W, p, side)
            r = np.array([p['reach_x'], p['reach_y']]) - sh
            r = r / max(np.linalg.norm(r), 1e-6)
            v = lerp(v, r, p['reach'])
            v = v / max(np.linalg.norm(v), 1e-6)
        return v

    def arm_points(self, W, p, side, t):
        """(shoulder, hand) world points of one nub arm after its lag"""
        sh = self._shoulder(W, p, side)
        v = np.asarray(self.arms[side].at(t))
        v = v / max(np.linalg.norm(v), 1e-6)
        reach = p['reach'] if side > 0 else 0.0
        return sh, sh + v * ARM * self.S * (1 + 0.25 * reach)

    def hand_at(self, t, side=1):
        """where one hand is at t (+1 right, -1 left), to put a held prop there"""
        W, p = self.world(t)
        return self.arm_points(W, p, side, t)[1]

    # ---- drawing
    def _volume(self, cv, shape, base, dark, light, box, off=(-12, -16)):
        """a borderless form: a shade crescent bottom right and a highlight top left (flat), or a radial
        gradient (soft)"""
        S = self.S
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        if self.soft:
            cx, cy = x0 + w * 0.34, y0 + h * 0.28
            cv.gradient(shape, 'radial', (cx, cy, 0, cx, cy, max(w, h) * 0.95),
                        [(0, light, 1), (0.42, base, 1), (1, dark, 1)])
            return
        cv.fill(shape, dark)
        cv.clip(shape)
        cv.fill(shape.with_pts(shape.pts + np.array(off) * S), base)
        cv.fill(ellipse(x0 + w * 0.3, y0 + h * 0.2, w * 0.15, h * 0.075, -0.55), light, 0.5)
        cv.unclip()

    def draw(self, cv, t, mouth=None, xray=False):
        """draw the mascot at t, back to front; mouth from lips.Lips.at(t) or None; xray shows the rig"""
        W, p = self.world(t)
        S, tr = self.S, p['turn']
        # floor shadow
        lift = max(0.0, -p['y'])
        g = 1 / (1 + lift / 160)
        sx = self.X + p['x'] * S
        sh = ellipse(sx, self.Y + 2 * S, 120 * S * g, 16 * S * g)
        if self.soft:
            cv.gradient(sh, 'radial', (sx, self.Y, 0, sx, self.Y, 120 * S * g),
                        [(0, 'shadow', 0.28 * g), (1, 'shadow', 0.0)])
        else:
            cv.fill(sh, 'shadow', 0.12 * g + 0.03)
        body = BODY.deform(W)
        if tr:
            P = body.pts
            box = (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())
            body = rig.Warp(box, 5, 3).set(lambda u, v: (tr * 10 * math.sin(math.pi * u), 0.0))(body)
        P = body.pts
        box = (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())
        far = -1 if tr > 0 else 1
        # behind the body: ears, tuft, far arm when turned, feet
        for sd in sorted((-1, 1), key=lambda d: d * tr):
            self._ear(cv, t, W, p, sd)
        self._tuft(cv, t, W, p)
        if abs(tr) > 0.2:
            self._arm(cv, t, W, p, far)
        self._feet(cv, W, p)
        # the body: one form, no outline
        self._volume(cv, body, 'body', 'body_dark', 'body_light', box)
        cv.clip(body)
        bel = BELLY.deform(W)
        bel = bel.with_pts(bel.pts + np.array([tr * 30 * S, 0]))
        cv.fill(bel, 'belly')
        for sd in (-1, 1):
            sc = 1 - 0.3 * abs(tr) * (1 if sd * tr < 0 else -0.2)
            ck = self._face_pts(W, p, [(sd * CHEEK[0], CHEEK[1])])[0]
            cv.fill(ellipse(ck[0], ck[1], 21 * S * sc, 12 * S), 'cheek', 0.35 + 0.5 * p['cheek'])
        cv.unclip()
        self._face(cv, t, W, p)
        self._mouth(cv, W, p, mouth)
        for sd in (-1, 1):
            if abs(tr) > 0.2 and sd == far:
                continue
            self._arm(cv, t, W, p, sd)
        if xray:
            self._xray(cv, W, p, body)

    def _ear(self, cv, t, W, p, side):
        S = self.S
        base = self._anchor(t, (side * EAR[0], EAR[1]), 0.3)
        a = self.springs[side].angle_at(t)
        d = np.array([math.cos(a), math.sin(a)])
        n = np.array([-d[1], d[0]])
        tip = base + d * 40 * S
        pts = [base - n * 26 * S, base + d * 26 * S - n * 22 * S, tip, base + d * 26 * S + n * 22 * S,
               base + n * 26 * S, base - d * 14 * S]
        cv.fill(smooth_closed(pts, 1.0), 'body_dark')
        inner = smooth_closed([base + d * 6 * S - n * 12 * S, base + d * 26 * S, base + d * 6 * S + n * 12 * S,
                               base - d * 4 * S], 1.0)
        cv.fill(inner, 'ear_in')

    def _tuft(self, cv, t, W, p):
        S = self.S
        base = self._anchor(t, TUFT, 0.4)
        a1, a2 = self.tuft[0].angle_at(t), self.tuft[1].angle_at(t)
        mid = base + 30 * S * np.array([math.cos(a1), math.sin(a1)])
        tip = mid + 26 * S * np.array([math.cos(a2), math.sin(a2)])
        cv.fill(tube([base, lerp(base, mid, 0.5), mid, lerp(mid, tip, 0.5), tip],
                     np.array([30, 26, 20, 12, 4]) * S), 'body_dark')
        side = base + 22 * S * np.array([math.cos(a1 - 0.9), math.sin(a1 - 0.9)])
        cv.fill(tube([base, side], np.array([22, 6]) * S), 'body_dark')

    def _feet(self, cv, W, p):
        S = self.S
        for sd, lift in ((-1, p['lfoot']), (1, p['rfoot'])):
            fx = self.X + (p['x'] + sd * 52) * S
            fy = self.Y - (10 + lift) * S
            if p['y'] < 0:                               # in the air the feet tuck under the body
                hip = apply(W['hips'] @ SK.inv_setup['hips'], [[sd * 50, -30]])[0]
                fx, fy = hip[0], hip[1] + 4 * S
            foot = ellipse(fx + sd * 6 * S, fy, 38 * S, 17 * S)
            cv.fill(foot, 'foot_dark')
            cv.clip(foot)
            cv.fill(ellipse(fx + sd * 6 * S - 3 * S, fy - 5 * S, 38 * S, 17 * S), 'foot')
            cv.unclip()

    def _arm(self, cv, t, W, p, side):
        S = self.S
        sh, hand = self.arm_points(W, p, side, t)
        root = sh - (hand - sh) * 0.15
        arm = tube([root, lerp(root, hand, 0.5), hand], np.array([44, 40, 36]) * S)
        cv.fill(arm, 'body_dark')
        cv.clip(arm)
        cv.fill(arm.with_pts(arm.pts + np.array([-5, -6]) * S), 'body')
        cv.unclip()

    def _face(self, cv, t, W, p):
        S, tr = self.S, p['turn']
        lid = min(1.0, p['lid'] + (blink_at(t, self.seed) if p['blink'] else 0))
        squint = max(p['squint'], max(p['smile'] - 0.7, 0) * 1.2)
        ang = SK.angle(W, 'head') + math.pi / 2
        rot = lambda v: np.array([math.cos(ang) * v[0] - math.sin(ang) * v[1],
                                  math.sin(ang) * v[0] + math.cos(ang) * v[1]])
        for sd in (-1, 1):
            far = sd * tr < 0
            sc = 1 - 0.28 * abs(tr) * (1 if far else -0.15)
            c = self._face_pts(W, p, [(sd * EYE[0], EYE[1])])[0]
            rx, ry = 33 * S * sc, 38 * S
            if p['joy'] > 0.5 or lid > 0.92:             # closed: a soft arc (^ when happy, - when blinking)
                k = 1.0 if p['joy'] > 0.5 else -0.25
                arc = [c + rot(np.array([-rx * 0.8, 6 * S * k])), c + rot(np.array([0, -12 * S * k])),
                       c + rot(np.array([rx * 0.8, 6 * S * k]))]
                cv.fill(tube(_bez(arc), np.full(9, 9 * S)), 'pupil')
                continue
            eye = ellipse(c[0], c[1], rx, ry, ang - math.pi / 2)
            cv.fill(eye, 'eye')
            cv.clip(eye)
            cv.fill(ellipse(c[0], c[1] + 26 * S, rx * 1.2, ry * 0.5), 'eye_shade')
            pc = c + rot(np.array([p['look_x'] * 10 * S + tr * 7 * S, p['look_y'] * 10 * S + 3 * S]))
            cv.fill(ellipse(pc[0], pc[1], 21 * S * sc, 24 * S), 'pupil')
            cv.fill(ellipse(pc[0] + 7 * S, pc[1] - 9 * S, 8 * S, 8.5 * S), 'eye')
            cv.fill(ellipse(pc[0] - 7 * S, pc[1] + 9 * S, 3.6 * S, 3.6 * S), 'eye', 0.85)
            if lid > 0.01:                               # the upper lid comes down, body coloured
                top = c[1] - ry + lid * 2 * ry
                cv.fill(ellipse(c[0], top - ry * 1.3, rx * 1.5, ry * 1.3), 'body')
            if squint > 0.01:                            # the lower lid rises: a smiling eye
                bot = c[1] + ry * (1.35 - squint * 0.75)
                cv.fill(ellipse(c[0], bot + ry * 0.4, rx * 1.4, ry * 0.75), 'body')
            cv.unclip()
            if abs(p['brow']) > 0.12 or abs(p['brow_tilt']) > 0.12:   # brows appear only when they act
                y = EYE[1] - 52 - p['brow'] * 12
                b = self._face_pts(W, p, [(sd * (EYE[0] - 18), y + p['brow_tilt'] * 8),
                                          (sd * (EYE[0] + 16), y - p['brow_tilt'] * 4)])
                cv.fill(tube([b[0], lerp(b[0], b[1], 0.5) + rot(np.array([0, -4 * S])), b[1]],
                             np.array([11, 12, 9]) * S), 'body_deep')

    def _mouth(self, cv, W, p, m):
        """the mouth from lip-sync parameters (motionkit.lips) mixed with the expression's smile"""
        S, tr = self.S, p['turn']
        if m is None:
            m = dict(open=p['open'], width=1.0, round=0.0, teeth=0.5 if p['open'] > 0.3 else 0, bite=0,
                     tongue=0, k=1)
        k = m.get('k', 1.0)
        smile = p['smile'] * (1 - 0.5 * k * min(1, m['open'] * 1.5 + m['round']))
        op, wd, rd = m['open'], m['width'], m['round']
        hw = 22 * wd * (1 - 0.2 * abs(tr)) * (1 - 0.3 * rd)
        corner = -smile * 9
        up = 2 + op * 3 + rd * 6
        lo = op * 34 + rd * 8 + max(smile, 0) * 7

        def pts(local):
            return self._face_pts(W, p, [(MOUTH[0] + x, MOUTH[1] + y) for x, y in local], depth=0.92)

        if op < 0.07 and rd < 0.3:                       # closed: a small filled smile
            th = 3.2 + 1.5 * abs(smile)
            line = _bez(list(pts([(-hw, corner), (0, smile * 9 + 1), (hw, corner)])))
            cv.fill(tube(line, np.full(len(line), th * 2 * S)), 'mouth')
            return
        ctrl = [(-hw, corner), (-hw * 0.5, -up), (0, -up), (hw * 0.5, -up), (hw, corner),
                (hw * 0.62, lo * 0.82), (0, lo), (-hw * 0.62, lo * 0.82)]
        shape = smooth_closed(list(pts(ctrl)), 1.0)
        cv.fill(shape, 'mouth')
        cv.clip(shape)
        if m['tongue'] > 0.01 or op > 0.35:
            tg = pts([(0, lo + 5 - m['tongue'] * lo * 0.65)])[0]
            cv.fill(ellipse(tg[0], tg[1], hw * 0.72, (11 + op * 7) * S), 'tongue')
        if m['teeth'] > 0.01:
            th = pts([(-hw * 0.55, -up - 4), (hw * 0.55, -up - 4), (hw * 0.5, -up + 7 * m['teeth']),
                      (-hw * 0.5, -up + 7 * m['teeth'])])
            cv.fill(smooth_closed(list(th), 0.4), 'teeth')
        if m['bite'] > 0.01:                             # f/v: the lower lip tucks under the teeth
            bl = pts([(-hw, lo * 0.55), (hw, lo * 0.55), (hw, lo + 4), (-hw, lo + 4)])
            cv.fill(smooth_closed(list(bl), 0.4), 'tongue', 0.9 * m['bite'])
        cv.unclip()

    def _xray(self, cv, W, p, body):
        """bones and the skinned outline's points over the drawing (the rig made visible)"""
        S = self.S
        for b in SK.bones:
            if b.length <= 0:
                continue
            a, z = SK.head(W, b.name), SK.tip(W, b.name)
            d = z - a
            n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9) * 11 * S
            cv.fill([('M', *a), ('L', *(a + d * 0.2 + n)), ('L', *z), ('L', *(a + d * 0.2 - n)), ('Z',)], 'bone', 0.6)
            cv.fill(ellipse(a[0], a[1], 7 * S, 7 * S), 'bone')
        for q in body.pts[::3]:
            cv.fill(ellipse(q[0], q[1], 4.5 * S, 4.5 * S), 'lattice')


def _bez(pts, n=9):
    """n points on a smooth curve through three points (a quadratic through the middle one)"""
    p0, p1, p2 = (np.asarray(q, float) for q in pts)
    c = 2 * p1 - (p0 + p2) / 2
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * c + u * u * p2


# ---------------------------------------------------------------- faces
FACES = {
    'neutral': dict(),
    'happy': dict(smile=1.0, cheek=1.0),
    'joy': dict(smile=1.0, joy=1.0, cheek=1.0, open=0.55),
    'surprised': dict(smile=0.0, brow=0.9, open=0.6, sq=-0.06),
    'sad': dict(smile=-0.7, brow=0.15, brow_tilt=-1.0, look_y=0.6, lid=0.35, cheek=0.3),
    'angry': dict(smile=-0.5, brow=-0.3, brow_tilt=1.2, lid=0.3, cheek=0.9),
    'sleepy': dict(smile=0.15, lid=0.62, blink=0.0),
    'curious': dict(smile=0.3, brow=0.5, brow_tilt=-0.25, look_x=0.7, look_y=-0.4),
}


if __name__ == '__main__':
    import cairo
    from lab_util import palette
    from motionkit import lips
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/cast.png'
    PAL = palette()
    cols, rows = 8, 3
    cw, ch = 300, 330
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, rows * ch)
    ctx = cairo.Context(surf)
    ctx.set_source_rgba(*PAL['bg'])
    ctx.paint()
    cv = rig.CairoCanvas(ctx, PAL)
    cells = [('flat', {}, None, False), ('soft', {}, None, True), ('xray', {}, 'xray', False)]
    cells += [(n, f, None, False) for n, f in FACES.items() if n != 'neutral']
    cells += [(f'mouth {k}', {}, k, False) for k in lips.SHAPES]
    cells += [(f'turn {tt:+.1f}', dict(turn=tt, smile=0.7), None, False) for tt in (-1, -0.5, 0.5, 1)]
    cells += [('squash', dict(sq=0.25, jiggle=0), None, False),
              ('stretch', dict(sq=-0.2, ly=-120, ry=-120, jiggle=0), None, False)]
    for i, (name, f, extra, soft) in enumerate(cells[:cols * rows]):
        x, y = (i % cols) * cw + cw / 2, (i // cols) * ch + ch - 28
        pose = dict(f, blink=0.0)
        m = Pom(lambda t, P=pose: P, x, y, 0.82, soft=soft)
        mouth = dict(lips.SHAPES[extra], k=1) if extra in lips.SHAPES else None
        m.draw(cv, 3.0, mouth=mouth, xray=extra == 'xray')
        cv.text(name, x, (i // cols) * ch + 24, 20, 'ink')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    surf.write_to_png(out)
    print(out)
