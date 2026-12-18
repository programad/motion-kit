"""Four original soft, borderless mascots on motionkit.rig, each a short design record over one drawing class:
Pom (a bear cub), Pip (a chick with a beak), Mochi (a bunny with long spring ears) and Fig (a frog).

    from cast import Mascot
    m = Mascot('pip', pose_fn, x=640, y=600, s=1.0)     # pose_fn(t) -> pose dict (see POSE)
    m.draw(cv, t, mouth=lips_obj.at(t))                  # cv: rig.CairoCanvas or rig.RecordCanvas

No outlines: a flat body with one shade along its base, a lighter belly, big simple eyes set low and close, a small
mouth, stub limbs a tone darker than the body. The body jiggles after a move, arms and ears trail.

python examples/mascot-lab/cast.py out/cast     one wide review sheet per mascot (out/cast-pom.png ...)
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
    lx=-14.0, ly=100.0, rx=14.0, ry=100.0,   # where each arm points, from its shoulder (body space)
    reach=0.0, reach_x=0.0, reach_y=0.0,     # right arm to a WORLD point with this weight
    lfoot=0.0, rfoot=0.0,      # foot lift (px)
    look_x=0.0, look_y=0.0,    # pupils -1..1
    lid=0.0,                   # 0 open .. 1 shut (blinks add to it)
    joy=0.0,                   # happy closed eyes ^ ^
    squint=0.0,                # lower lids up (a smiling eye)
    brow=0.0, brow_tilt=0.0,   # raise -1..1, tilt + angry / - worried (brows show only when they act)
    smile=0.5,                 # mouth corners -1..1
    open=0.0,                  # mouth open when no lip sync is given
    cheek=0.7,
    blink=1.0,                 # 1 = blinks on its own
    jiggle=1.0,                # 1 = the squash rings after a change (soft body)
)

# a design: the body's half width, centre height and radii, where the features sit, and which parts it has
DESIGNS = {
    'pom': dict(w=126, cy=-140, ry_top=122, ry_low=126, low_k=0.07, top_k=0.0,
                eyes='white', ex=37, ey=-164, er=30, mouth=(0, -118), mw=13, cheek=(80, -130),
                ears='round', ear=(86, -238), tuft=None, belly=(0, -80, 76, 60), shoulder=(110, -116), foot=46),
    'pip': dict(w=114, cy=-126, ry_top=122, ry_low=112, low_k=0.1, top_k=0.2,
                eyes='dot', ex=38, ey=-158, er=27, mouth=(0, -134), mw=15, cheek=(72, -128),
                ears=None, ear=(0, 0), tuft=(0, -244), belly=None, shoulder=(102, -104), foot=40, beak=True),
    'mochi': dict(w=120, cy=-124, ry_top=108, ry_low=110, low_k=0.08, top_k=0.04,
                  eyes='dot', ex=42, ey=-142, er=27, mouth=(0, -112), mw=11, cheek=(78, -116),
                  ears='long', ear=(44, -218), tuft=None, belly=(0, -66, 62, 46), shoulder=(106, -100), foot=42),
    'fig': dict(w=142, cy=-108, ry_top=90, ry_low=94, low_k=0.04, top_k=0.0,
                eyes='white', ex=58, ey=-190, er=31, mouth=(0, -112), mw=36, cheek=(104, -116),
                ears='bumps', ear=(58, -186), tuft=None, belly=(0, -62, 92, 46), shoulder=(126, -92), foot=62),
}


def _bones():
    return [
        Bone('root', None, 0, 0),
        Bone('hips', 'root', 0, -40, rot=-math.pi / 2, length=70),
        Bone('belly', 'hips', 70, 0, length=70),
        Bone('head', 'belly', 70, 0, length=100),
    ]


SK = Skeleton(_bones())
BONES = ['root', 'hips', 'belly', 'head']
ARM = 46.0                   # stub arm length


def body_outline(d):
    """a design's body: one round form, fuller low (low_k), narrower at the crown (top_k), ground at 0"""
    pts = []
    for i in range(20):
        a = -math.pi / 2 + i * math.tau / 20
        x, y = math.cos(a), math.sin(a)
        rx = d['w'] * (1 + d['low_k'] * max(y, 0) - d['top_k'] * max(-y, 0) ** 1.5)
        ry = d['ry_top'] if y < 0 else d['ry_low']
        pts.append((x * rx, d['cy'] + y * ry))
    return smooth_closed(pts, 1.0)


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


class Mascot:
    """one mascot of DESIGNS: a pose function of time in, drawn frames out (bones, skin, springs, jiggle, face)"""

    def __init__(self, design, pose_fn, x=640.0, y=600.0, s=1.0, seed=0):
        self.name, self.d = design, DESIGNS[design]
        self.pose_fn, self.X, self.Y, self.S, self.seed = pose_fn, x, y, s, seed
        d = self.d
        self.body = Skin(body_outline(d), SK, BONES, falloff=2.2)
        self.belly = None
        if d['belly']:
            bx, by, brx, bry = d['belly']
            self.belly = Skin(ellipse(bx, by, brx, bry), SK, BONES, falloff=2.2)
        self._cache = {}
        # follow-through: the squash rings, the body lags a touch, the arms swing after their targets
        self.jig = rig.Follow(lambda t: self._raw(t)['sq'], freq=4.2, zeta=0.32)
        self.lag = rig.Follow(lambda t: [self._raw(t)[k] for k in ('lean', 'nod', 'turn')], freq=5.0, zeta=0.6)
        self.arms = {sd: rig.Follow(lambda t, sd=sd: self._arm_target(t, sd), freq=4.0, zeta=0.45)
                     for sd in (-1, 1)}
        self.ears = {}
        if d['ears'] == 'round':
            for sd in (-1, 1):
                self.ears[sd] = [rig.Spring(lambda t, sd=sd: self._anchor(t, (sd * d['ear'][0], d['ear'][1]), 0.3),
                                            lambda t, sd=sd: self._head_angle(t) + sd * 0.5,
                                            30 * s, stiffness=140, damping=8, inertia=0.4, limit=0.4)]
        if d['ears'] == 'long':
            for sd in (-1, 1):
                a1 = rig.Spring(lambda t, sd=sd: self._anchor(t, (sd * d['ear'][0], d['ear'][1]), 0.3),
                                lambda t, sd=sd: self._head_angle(t) + sd * 0.16,
                                66 * s, stiffness=75, damping=5.5, inertia=0.55, limit=0.7)
                a2 = rig.Spring(lambda t, sd=sd, a1=a1: self._seg_end(t, sd, a1, 66),
                                lambda t, sd=sd, a1=a1: a1.angle_at(t) + sd * 0.22,
                                58 * s, stiffness=60, damping=4.5, inertia=0.6, limit=0.9)
                self.ears[sd] = [a1, a2]
        self.tuft = None
        if d['tuft']:
            self.tuft = rig.Spring(lambda t: self._anchor(t, d['tuft'], 0.4), lambda t: self._head_angle(t),
                                   34 * s, stiffness=80, damping=5, inertia=0.7, limit=0.7)

    def col(self, part):
        """the brand colour name of one of this mascot's parts (pom_body, pip_beak, ...)"""
        return f'{self.name}_{part}'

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

    def _seg_end(self, t, sd, spring, length):
        a = spring.angle_at(t)
        base = self._anchor(t, (sd * self.d['ear'][0], self.d['ear'][1]), 0.3)
        return base + length * self.S * np.array([math.cos(a), math.sin(a)])

    def _face_pts(self, W, p, pts, depth=1.0):
        """points on the face, carried by the head bone and slid round the body by the turn (depth 1 = the
        front of the face, 0 = the outline), squeezed toward the far side"""
        P = np.array(pts, float)
        tr = p['turn']
        P[:, 0] = P[:, 0] * (1 - 0.25 * abs(tr) * depth) + tr * 0.36 * self.d['w'] * depth
        return apply(W['head'] @ SK.inv_setup['head'], P)

    def _shoulder(self, W, p, side):
        sx, sy = self.d['shoulder']
        return self._face_pts(W, p, [(side * sx, sy)], depth=0.3)[0]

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
        """(shoulder, hand) world points of one stub arm after its lag"""
        sh = self._shoulder(W, p, side)
        v = np.asarray(self.arms[side].at(t))
        v = v / max(np.linalg.norm(v), 1e-6)
        reach = p['reach'] if side > 0 else 0.0
        return sh, sh + v * ARM * self.S * (1 + 0.3 * reach)

    def hand_at(self, t, side=1):
        """where one hand is at t (+1 right, -1 left), to put a held prop there"""
        W, p = self.world(t)
        return self.arm_points(W, p, side, t)[1]

    # ---- drawing
    def _shaded(self, cv, shape, base, shade, lift=14):
        """a borderless form: the base colour with one soft shade band along its lower edge"""
        cv.fill(shape, shade)
        cv.clip(shape)
        P = shape.pts
        cx = (P[:, 0].min() + P[:, 0].max()) / 2
        up = shape.with_pts(np.c_[cx + (P[:, 0] - cx) * 1.03, P[:, 1] - lift * self.S])
        cv.fill(up, base)
        cv.unclip()

    def draw(self, cv, t, mouth=None, xray=False):
        """draw the mascot at t, back to front; mouth from lips.Lips.at(t) or None; xray shows the rig"""
        W, p = self.world(t)
        S, tr, d = self.S, p['turn'], self.d
        lift = max(0.0, -p['y'])
        g = 1 / (1 + lift / 160)
        sx = self.X + p['x'] * S
        cv.fill(ellipse(sx, self.Y + 3 * S, d['w'] * 0.95 * S * g, 13 * S * g), 'shadow', 0.1 * g + 0.03)
        body = self.body.deform(W)
        if tr:
            P = body.pts
            box = (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())
            body = rig.Warp(box, 5, 3).set(lambda u, v: (tr * 8 * math.sin(math.pi * u), 0.0))(body)
        far = -1 if tr > 0 else 1
        for sd in sorted((-1, 1), key=lambda s_: s_ * tr):
            self._ear(cv, t, W, p, sd)
        self._tuft(cv, t)
        if abs(tr) > 0.2:
            self._arm(cv, t, W, p, far)
        self._feet(cv, W, p)
        self._shaded(cv, body, self.col('body'), self.col('shade'))
        cv.clip(body)
        if self.belly:
            bel = self.belly.deform(W)
            cv.fill(bel.with_pts(bel.pts + np.array([tr * 0.24 * d['w'] * S, 0])), self.col('belly'))
        for sd in (-1, 1):
            sc = 1 - 0.3 * abs(tr) * (1 if sd * tr < 0 else -0.2)
            ck = self._face_pts(W, p, [(sd * d['cheek'][0], d['cheek'][1])])[0]
            cv.fill(ellipse(ck[0], ck[1], 17 * S * sc, 10 * S), self.col('cheek'), 0.3 + 0.5 * p['cheek'])
        cv.unclip()
        if d['ears'] == 'bumps':                         # a frog's eyes sit in two bumps on top
            for sd in (-1, 1):
                c = self._face_pts(W, p, [(sd * d['ear'][0], d['ear'][1])])[0]
                cv.fill(ellipse(c[0], c[1], 45 * S, 45 * S), self.col('body'))
        self._face(cv, t, W, p)
        if d.get('beak'):
            self._beak(cv, W, p, mouth)
        else:
            self._mouth(cv, W, p, mouth)
        for sd in (-1, 1):
            if abs(tr) > 0.2 and sd == far:
                continue
            self._arm(cv, t, W, p, sd)
        if xray:
            cv.guides(lambda: self._xray(cv, W, p, body))

    def _ear(self, cv, t, W, p, side):
        S, d = self.S, self.d
        if side not in self.ears:
            return
        base = self._anchor(t, (side * d['ear'][0], d['ear'][1]), 0.3)
        a = self.ears[side][0].angle_at(t)
        dv = np.array([math.cos(a), math.sin(a)])
        if d['ears'] == 'round':
            c = base + dv * 16 * S
            cv.fill(ellipse(c[0], c[1], 36 * S, 36 * S), self.col('body'))
            cv.fill(ellipse(c[0], c[1] + 2 * S, 19 * S, 19 * S), self.col('ear_in'))
            return
        a2 = self.ears[side][1].angle_at(t)
        mid = base + dv * 66 * S
        tip = mid + 58 * S * np.array([math.cos(a2), math.sin(a2)])
        root = base - dv * 24 * S
        line = [root, base, lerp(base, mid, 0.5), mid, lerp(mid, tip, 0.5), tip]
        cv.fill(tube(line, np.array([30, 36, 42, 44, 38, 24]) * S), self.col('body'))
        cv.fill(tube(line[1:], np.array([8, 18, 22, 18, 8]) * S), self.col('ear_in'), 0.75)

    def _tuft(self, cv, t):
        if not self.tuft:
            return
        S = self.S
        base = self._anchor(t, self.d['tuft'], 0.4)
        a = self.tuft.angle_at(t)
        for da, ln in ((-0.55, 24), (0.5, 22), (0.0, 34)):
            dv = np.array([math.cos(a + da), math.sin(a + da)])
            root = base - dv * 16 * S
            cv.fill(tube([root, base + dv * ln * 0.5 * S, base + dv * ln * S], np.array([20, 18, 13]) * S),
                    self.col('body'))

    def _feet(self, cv, W, p):
        S, d = self.S, self.d
        for sd, lift in ((-1, p['lfoot']), (1, p['rfoot'])):
            fx = self.X + (p['x'] + sd * d['foot']) * S
            fy = self.Y - (11 + lift) * S
            if p['y'] < 0:                               # in the air the feet tuck under the body
                hip = apply(W['hips'] @ SK.inv_setup['hips'], [[sd * d['foot'], -26]])[0]
                fx, fy = hip[0], hip[1] + 4 * S
            foot = ellipse(fx + sd * 4 * S, fy, 31 * S, 15 * S)
            self._shaded(cv, foot, self.col('feet'), self.col('feet_shade'), lift=5)

    def _arm(self, cv, t, W, p, side):
        S = self.S
        sh, hand = self.arm_points(W, p, side, t)
        root = sh - (hand - sh) * 0.2
        arm = tube([root, lerp(root, hand, 0.55), hand], np.array([34, 34, 26]) * S)
        cv.fill(arm, self.col('limb'))

    def _face(self, cv, t, W, p):
        S, tr, d = self.S, p['turn'], self.d
        lid = min(1.0, p['lid'] + (blink_at(t, self.seed) if p['blink'] else 0))
        squint = max(p['squint'], max(p['smile'] - 0.75, 0) * 1.4)
        ang = SK.angle(W, 'head') + math.pi / 2             # 0 when the head is upright
        rot = lambda v: np.array([math.cos(ang) * v[0] - math.sin(ang) * v[1],
                                  math.sin(ang) * v[0] + math.cos(ang) * v[1]])
        er = d['er'] * S
        for sd in (-1, 1):
            far = sd * tr < 0
            sc = 1 - 0.26 * abs(tr) * (1 if far else -0.15)
            c = self._face_pts(W, p, [(sd * d['ex'], d['ey'])])[0]
            if p['joy'] > 0.5 or lid > 0.9:              # closed: a soft arc (^ when happy, a line when blinking)
                k = 1.0 if p['joy'] > 0.5 else -0.2
                w = er * (0.62 if d['eyes'] == 'white' else 0.55) * sc
                arc = [c + rot(np.array([-w, 5 * S * k])), c + rot(np.array([0, -9 * S * k])),
                       c + rot(np.array([w, 5 * S * k]))]
                cv.fill(tube(_bez(arc), np.full(9, 7.5 * S)), 'pupil')
            elif d['eyes'] == 'white':
                eye = ellipse(c[0], c[1], er * sc, er * 1.04, ang)
                cv.fill(eye, 'paper')
                cv.clip(eye)
                pr = er * 0.66
                pc = c + rot(np.array([p['look_x'] * er * 0.26 + tr * er * 0.2 - sd * er * 0.1,
                                       p['look_y'] * er * 0.26 + er * 0.06]))
                cv.fill(ellipse(pc[0], pc[1], pr * sc, pr * 1.04), 'pupil')
                cv.fill(ellipse(pc[0] + pr * 0.34, pc[1] - pr * 0.38, pr * 0.3, pr * 0.3), 'paper')
                cv.fill(ellipse(pc[0] - pr * 0.36, pc[1] + pr * 0.4, pr * 0.13, pr * 0.13), 'paper', 0.9)
                if lid > 0.01:                           # the upper lid comes down, body coloured
                    top = c[1] - er * 1.04 + lid * 2.08 * er
                    cv.fill(ellipse(c[0], top - er * 1.3, er * 1.5, er * 1.3), self.col('body'))
                if squint > 0.01:                        # the lower lid rises: a smiling eye
                    bot = c[1] + er * (1.5 - squint * 0.8)
                    cv.fill(ellipse(c[0], bot + er * 0.4, er * 1.4, er * 0.8), self.col('body'))
                cv.unclip()
            else:                                        # dot eyes: one glossy dark oval
                op = max(1 - lid, 0.12)
                pc = c + rot(np.array([p['look_x'] * 7 * S + tr * 4 * S, p['look_y'] * 6 * S]))
                rx, ry = er * 0.52 * sc, er * 0.64 * op
                dot = ellipse(pc[0], pc[1], rx, ry, ang)
                cv.fill(dot, 'pupil')
                if op > 0.5:
                    cv.fill(ellipse(pc[0] + rx * 0.3, pc[1] - ry * 0.4, rx * 0.34, rx * 0.34), 'paper')
                    cv.fill(ellipse(pc[0] - rx * 0.32, pc[1] + ry * 0.42, rx * 0.15, rx * 0.15), 'paper', 0.9)
            if d['ears'] != 'bumps' and (abs(p['brow']) > 0.12 or abs(p['brow_tilt']) > 0.12):   # only when they act
                y = d['ey'] - d['er'] - 16 - p['brow'] * 10
                b = self._face_pts(W, p, [(sd * (d['ex'] - 15), y + p['brow_tilt'] * 8),
                                          (sd * (d['ex'] + 13), y - p['brow_tilt'] * 4)])
                cv.fill(tube([b[0], lerp(b[0], b[1], 0.5) + rot(np.array([0, -3 * S])), b[1]],
                             np.array([8, 9, 7]) * S), self.col('brow'))

    def _mouth_params(self, p, m):
        if m is None:
            m = dict(open=p['open'], width=1.0, round=0.0, teeth=0.0, bite=0, tongue=0, k=1)
        k = m.get('k', 1.0)
        smile = p['smile'] * (1 - 0.5 * k * min(1, m['open'] * 1.5 + m['round']))
        return m, smile

    def _mouth(self, cv, W, p, m):
        """a small mouth from lip-sync parameters (motionkit.lips) mixed with the expression's smile"""
        S, tr, d = self.S, p['turn'], self.d
        m, smile = self._mouth_params(p, m)
        op, wd, rd = m['open'], m['width'], m['round']
        mw = d['mw']
        hw = mw * (0.75 + 0.25 * wd + 0.2 * max(smile, 0)) * (1 - 0.2 * abs(tr)) * (1 - 0.35 * rd)
        corner = -smile * mw * 0.45
        up = 1 + op * 2 + rd * 4
        lo = op * (16 + mw * 0.6) + rd * 6 + max(smile, 0) * 4

        def pts(local):
            return self._face_pts(W, p, [(d['mouth'][0] + x, d['mouth'][1] + y) for x, y in local], depth=0.92)

        if op < 0.08 and rd < 0.3:                       # closed: a small curved line
            line = _bez(list(pts([(-hw, corner), (0, smile * mw * 0.5 + 1), (hw, corner)])))
            cv.fill(tube(line, np.full(len(line), 6.5 * S)), 'mouth')
            return
        ctrl = [(-hw, corner), (-hw * 0.5, -up), (0, -up), (hw * 0.5, -up), (hw, corner),
                (hw * 0.66, lo * 0.8), (0, lo), (-hw * 0.66, lo * 0.8)]
        shape = smooth_closed(list(pts(ctrl)), 1.0)
        cv.fill(shape, 'mouth')
        cv.clip(shape)
        if m['tongue'] > 0.01 or op > 0.3:
            tg = pts([(0, lo + 3 - m['tongue'] * lo * 0.6)])[0]
            cv.fill(ellipse(tg[0], tg[1], hw * 0.75, (7 + op * 6) * S), 'tongue')
        if m['teeth'] > 0.3 and mw > 20:
            th = pts([(-hw * 0.5, -up - 4), (hw * 0.5, -up - 4), (hw * 0.45, -up + 5), (-hw * 0.45, -up + 5)])
            cv.fill(smooth_closed(list(th), 0.4), 'paper')
        cv.unclip()

    def _beak(self, cv, W, p, m):
        """a chick's beak: the top stays, the lower half drops with the jaw; a pucker narrows it"""
        S, d = self.S, self.d
        m, smile = self._mouth_params(p, m)
        op, rd = m['open'], m['round']
        hw = d['mw'] * (1 - 0.3 * rd) * (0.9 + 0.1 * m['width'])
        drop = op * 20 + rd * 5

        def pts(local):
            return self._face_pts(W, p, [(d['mouth'][0] + x, d['mouth'][1] + y) for x, y in local], depth=1.0)

        if drop > 1.5:
            low = pts([(-hw * 0.8, 2), (hw * 0.8, 2), (hw * 0.55, drop + 6), (0, drop + 10), (-hw * 0.55, drop + 6)])
            cv.fill(smooth_closed(list(low), 0.8), self.col('beak_low'))
            inn = pts([(-hw * 0.6, 2), (hw * 0.6, 2), (hw * 0.4, drop + 1), (0, drop + 3), (-hw * 0.4, drop + 1)])
            cv.fill(smooth_closed(list(inn), 0.8), 'mouth')
            if op > 0.4:
                tg = pts([(0, drop + 1)])[0]
                sh = smooth_closed(list(inn), 0.8)
                cv.clip(sh)
                cv.fill(ellipse(tg[0], tg[1], hw * 0.4, 6 * S), 'tongue')
                cv.unclip()
        lift = smile * 2
        top = pts([(-hw, 1 - lift), (-hw * 0.5, -8), (0, -11), (hw * 0.5, -8), (hw, 1 - lift), (hw * 0.4, 6), (0, 8),
                   (-hw * 0.4, 6)])
        cv.fill(smooth_closed(list(top), 0.9), self.col('beak'))

    def _xray(self, cv, W, p, body):
        """bones and the skinned outline's points over the drawing (the rig made visible)"""
        S = self.S
        for b in SK.bones:
            if b.length <= 0:
                continue
            a, z = SK.head(W, b.name), SK.tip(W, b.name)
            dv = z - a
            n = np.array([-dv[1], dv[0]]) / max(np.linalg.norm(dv), 1e-9) * 11 * S
            cv.fill([('M', *a), ('L', *(a + dv * 0.2 + n)), ('L', *z), ('L', *(a + dv * 0.2 - n)), ('Z',)],
                    'bone', 0.6)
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
    'joy': dict(smile=1.0, joy=1.0, cheek=1.0, open=0.6),
    'surprised': dict(smile=0.0, brow=0.9, open=0.65, sq=-0.06),
    'sad': dict(smile=-0.8, brow=0.15, brow_tilt=-1.0, look_y=0.6, lid=0.3, cheek=0.3),
    'angry': dict(smile=-0.6, brow=-0.3, brow_tilt=1.2, lid=0.25, cheek=0.9),
    'sleepy': dict(smile=0.2, lid=0.6, blink=0.0),
    'curious': dict(smile=0.3, brow=0.5, brow_tilt=-0.25, look_x=0.7, look_y=-0.4),
}


def sheet(design, out):
    """one wide review sheet of a mascot: rest, feelings, turns, mouth shapes, squash and stretch"""
    import cairo
    from lab_util import palette
    from motionkit import lips
    PAL = palette()
    cells = [('rest', {}, None), ('happy', FACES['happy'], None), ('joy', FACES['joy'], None),
             ('surprised', FACES['surprised'], None), ('sad', FACES['sad'], None), ('angry', FACES['angry'], None),
             ('sleepy', FACES['sleepy'], None), ('turn -0.8', dict(turn=-0.8), None), ('turn +0.8', dict(turn=0.8), None),
             ('says A (m b p)', {}, 'A'), ('says D (ah)', {}, 'D'), ('says F (oo)', {}, 'F'),
             ('wave', dict(rx=70, ry=-90, smile=1.0), None), ('squash', dict(sq=0.25, jiggle=0), None),
             ('stretch', dict(sq=-0.2, lx=-60, ly=-110, rx=60, ry=-110, jiggle=0), None), ('rig', {}, 'xray')]
    cols, cw, ch = 8, 320, 330
    rows = (len(cells) + cols - 1) // cols
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, rows * ch)
    ctx = cairo.Context(surf)
    ctx.set_source_rgba(*PAL['bg'])
    ctx.paint()
    cv = rig.CairoCanvas(ctx, PAL)
    for i, (name, f, extra) in enumerate(cells):
        x, y = (i % cols) * cw + cw / 2, (i // cols) * ch + ch - 26
        pose = dict(f, blink=0.0)
        m = Mascot(design, lambda t, P=pose: P, x, y, 0.8)
        mouth = dict(lips.SHAPES[extra], k=1) if extra in lips.SHAPES else None
        m.draw(cv, 3.0, mouth=mouth, xray=extra == 'xray')
        cv.text(name, (i % cols) * cw + 14, (i // cols) * ch + 26, 18, 'muted', 'l')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    surf.write_to_png(out)
    return out


if __name__ == '__main__':
    prefix = sys.argv[1] if len(sys.argv) > 1 else 'out/cast'
    for name in DESIGNS:
        print(sheet(name, f'{prefix}-{name}.png'))
