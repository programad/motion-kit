"""Sprout: an original mascot built on motionkit.rig, a round green creature with two leaf ears, to test
Rive/Spine-style animation in the kit (bones that bend one vector outline, spring ears, IK arms, a parallax
head turn, phoneme lip sync).

    from cast import Sprout
    m = Sprout(pose_fn, x=640, y=600, s=0.8)        # pose_fn(t) -> pose dict (see POSE)
    m.draw(cv, t, mouth=lips_obj.at(t))             # cv: rig.CairoCanvas or rig.RecordCanvas

python examples/mascot-lab/cast.py out/cast.png    the review sheet: rest, every face, every mouth shape, turns
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import rig  # noqa: E402
from motionkit.rig import Bone, Skeleton, Skin, ellipse, smooth_closed, smooth_open, tube, ik2, apply, lerp  # noqa

# every channel a pose may set, with its rest value
POSE = dict(
    x=0.0, y=0.0,              # root offset from the ground point (px at s=1)
    sq=0.0,                    # squash (+) / stretch (-), volume kept
    lean=0.0, bend=0.0, nod=0.0,   # hips, belly, head rotation (rad)
    turn=0.0,                  # head/body yaw -1..1: the face slides round the body (parallax)
    lx=-34.0, ly=108.0, rx=34.0, ry=108.0,   # hand targets from each shoulder, body space (px)
    lbend=-1.0, rbend=1.0,     # elbow side
    reach=0.0, reach_x=0.0, reach_y=0.0,     # right hand to a WORLD point with this weight (IK)
    lfoot=0.0, rfoot=0.0,      # foot lift (px)
    look_x=0.0, look_y=0.0,    # pupils -1..1
    lid=0.0,                   # 0 open .. 1 shut (blinks add to it)
    joy=0.0,                   # happy closed eyes ^ ^
    brow=0.0, brow_tilt=0.0,   # raise -1..1, tilt + angry / - worried
    smile=0.3,                 # mouth corners -1..1
    open=0.0,                  # mouth open when no lip sync is given
    cheek=0.5,
    blink=1.0,                 # 1 = blinks on its own
)

H_BODY = 300                 # px from the hips to the crown at s=1


def _bones():
    return [
        Bone('root', None, 0, 0),
        Bone('hips', 'root', 0, -60, rot=-math.pi / 2, length=80),
        Bone('belly', 'hips', 80, 0, length=90),
        Bone('head', 'belly', 90, 0, length=130),
    ]


def _outline():
    """the whole body (a head and body in one), setup pose, ground at 0, as a smooth closed curve"""
    pts = [(0, -30), (70, -40), (118, -90), (132, -170), (122, -250), (90, -312), (40, -342), (0, -347),
           (-40, -342), (-90, -312), (-122, -250), (-132, -170), (-118, -90), (-70, -40)]
    return smooth_closed(pts, 1.0)


def _belly():
    return smooth_closed([(0, -52), (52, -66), (74, -112), (62, -160), (0, -178), (-62, -160), (-74, -112),
                          (-52, -66)], 1.0)


SK = Skeleton(_bones())
BODY = Skin(_outline(), SK, ['root', 'hips', 'belly', 'head'], falloff=2.2)
BELLY = Skin(_belly(), SK, ['root', 'hips', 'belly', 'head'], falloff=2.2)
SHOULDER = (112, -150)       # setup points on the body, carried by the belly bone
HIP = (52, -48)
EAR_BASE = (52, -330)
EYE = (42, -238)
MOUTH = (0, -182)
UPPER, LOWER = 62.0, 58.0    # arm segment lengths
EAR = (52.0, 46.0)           # ear segment lengths


def blink_at(t, seed=0, every=3.1):
    """0..1 lid of an automatic blink (a quick close, a slower open), irregular but repeatable"""
    rnd = lambda i: (math.sin(i * 12.9898 + seed * 78.233) * 43758.5453) % 1
    i = int(t / every)
    for j in (i - 1, i):
        tb = j * every + 0.4 + rnd(j) * (every - 0.6)
        u = t - tb
        if 0 <= u < 0.05:
            return u / 0.05
        if 0.05 <= u < 0.2:
            return 1 - (u - 0.05) / 0.15
    return 0.0


class Sprout:
    """the mascot: a pose function of time in, drawn frames out (bones, skin, springs, IK, face, mouth)"""

    def __init__(self, pose_fn, x=640.0, y=600.0, s=1.0, seed=0, ears=True):
        self.pose_fn, self.X, self.Y, self.S, self.seed = pose_fn, x, y, s, seed
        self._cache = {}
        self.springs = {}
        if ears:
            for side in (-1, 1):
                a1 = rig.Spring(lambda t, sd=side: self._ear_base(t, sd), lambda t, sd=side: self._ear_rest(t, sd),
                                EAR[0] * s, stiffness=95, damping=6.5, inertia=0.55, limit=0.6)
                a2 = rig.Spring(lambda t, sd=side: self._ear_mid(t, sd), lambda t, sd=side: a1.angle_at(t) + sd * 0.25,
                                EAR[1] * s, stiffness=140, damping=7.0, inertia=0.5, limit=0.5)
                self.springs[side] = (a1, a2)

    # ---- pose and world
    def pose(self, t):
        """the full pose at t: POSE defaults under what pose_fn sets"""
        p = dict(POSE)
        p.update(self.pose_fn(t))
        return p

    def world(self, t):
        """bone world matrices and the pose at t (cached)"""
        key = round(t, 5)
        if key not in self._cache:
            if len(self._cache) > 4000:
                self._cache.clear()
            p = self.pose(t)
            S, q = self.S, p['sq']
            W = SK.solve({
                'root': dict(x=self.X + p['x'] * S, y=self.Y + p['y'] * S, sx=S * (1 + q * 0.75), sy=S * (1 - q)),
                'hips': dict(rot=p['lean']), 'belly': dict(rot=p['bend']), 'head': dict(rot=p['nod']),
            })
            self._cache[key] = (W, p)
        return self._cache[key]

    def _rigid(self, W, bone, pts):
        """setup-space points carried rigidly by one bone"""
        return apply(W[bone] @ SK.inv_setup[bone], pts)

    def _ear_base(self, t, side):
        W, p = self.world(t)
        return self._face_pts(W, p, [(side * EAR_BASE[0], EAR_BASE[1])], depth=0.25)[0]

    def _ear_rest(self, t, side):
        W, p = self.world(t)
        return SK.angle(W, 'head') + side * 0.42 - p['turn'] * 0.25

    def _ear_mid(self, t, side):
        a1 = self.springs[side][0].angle_at(t)
        b = self._ear_base(t, side)
        return b + EAR[0] * self.S * np.array([math.cos(a1), math.sin(a1)])

    def _face_pts(self, W, p, pts, depth=1.0):
        """points on the face: carried by the head, then slid round the body by the turn (parallax by depth:
        1 = on the face front, 0 = on the outline) and squeezed toward the far side"""
        P = np.array(pts, float)
        tr = p['turn']
        P[:, 0] = P[:, 0] * (1 - 0.3 * abs(tr) * depth) + tr * 46 * depth
        return self._rigid(W, 'head', P)

    # ---- drawing
    def draw(self, cv, t, mouth=None, xray=False):
        """draw the mascot at t, back to front; mouth from lips.Lips.at(t) or None; xray shows the rig"""
        W, p = self.world(t)
        S = self.S
        ink = 'ink'
        lw = 7 * S
        tr = p['turn']

        # shadow
        lift = max(0.0, -p['y'])
        g = 1 / (1 + lift / 180)
        cv.fill(ellipse(self.X + p['x'] * S, self.Y + 4 * S, 128 * S * g, 20 * S * g), 'ink', 0.13 * g + 0.03)

        body = BODY.deform(W)
        if tr:                                                   # the outline gets a gentle lean into the turn
            body = rig.Warp(_box(body.pts), 5, 3).set(
                lambda u, v: (tr * 14 * math.sin(math.pi * u), 0.0))(body)

        sides = sorted((-1, 1), key=lambda sd: sd * tr)          # the far side first
        # ears behind the head
        for sd in sides:
            self._ear(cv, t, W, p, sd, lw)
        # far arm, legs
        far = sides[0]
        self._legs(cv, W, p, lw)
        if abs(tr) > 0.15:
            self._arm(cv, W, p, far, lw)
        # body
        cv.fill(body, 'primary')
        cv.clip(body)
        shade = body.with_pts(body.pts + np.array([(28 - tr * 30) * S, -14 * S]))
        cv.fill(body, 'primary_dark', 0.55)
        cv.fill(shade, 'primary')
        bel = BELLY.deform(W)
        bel = bel.with_pts(bel.pts + np.array([tr * 34 * S, 0]))
        cv.fill(bel, 'belly')
        for sd in (-1, 1):                                       # cheeks stay on the body when it turns
            sc = 1 - 0.3 * abs(tr) * (1 if sd * tr < 0 else -0.2)
            ck = self._face_pts(W, p, [(sd * 78, -196)])[0]
            cv.fill(ellipse(ck[0], ck[1], 20 * S * sc, 12 * S), 'cheek', 0.35 + 0.55 * p['cheek'])
        cv.unclip()
        cv.stroke(body, ink, lw)
        # face
        self._face(cv, t, W, p, mouth, lw)
        # arms in front
        for sd in (-1, 1):
            if abs(tr) > 0.15 and sd == far:
                continue
            self._arm(cv, W, p, sd, lw)
        if xray:
            self._xray(cv, W, p)

    def _ear(self, cv, t, W, p, side, lw):
        if side not in self.springs:
            return
        a1, a2 = self.springs[side]
        base = self._ear_base(t, side)
        th1, th2 = a1.angle_at(t), a2.angle_at(t)
        mid = base + EAR[0] * self.S * np.array([math.cos(th1), math.sin(th1)])
        tip = mid + EAR[1] * self.S * np.array([math.cos(th2), math.sin(th2)])
        q1 = lerp(base, mid, 0.5)
        q2 = lerp(mid, tip, 0.55)
        leaf = tube([base, q1, mid, q2, tip], np.array([20, 34, 44, 34, 4]) * self.S)
        cv.fill(leaf, 'primary_dark')
        cv.stroke(leaf, 'ink', lw)
        vein = smooth_open([q1, mid, q2])
        cv.stroke(vein, 'ink', lw * 0.45, 0.5)

    def _legs(self, cv, W, p, lw):
        S = self.S
        for sd, lift in ((-1, p['lfoot']), (1, p['rfoot'])):
            hip = self._rigid(W, 'hips', [(sd * HIP[0], HIP[1])])[0]
            foot = np.array([self.X + (p['x'] + sd * 56) * S, self.Y - (14 + lift) * S])
            if p['y'] < 0:                                       # in the air the feet hang under the hips
                foot = np.array([hip[0] + sd * 8 * S, hip[1] + 50 * S * (1 - min(-p['y'] / 60, 0.4))])
            leg = tube([hip, lerp(hip, foot, 0.5), foot], np.array([30, 28, 26]) * S)
            cv.fill(leg, 'primary_dark')
            cv.stroke(leg, 'ink', lw)
            shoe = ellipse(foot[0] + sd * 10 * S, foot[1] + 2 * S, 40 * S, 20 * S)
            cv.fill(shoe, 'secondary')
            cv.stroke(shoe, 'ink', lw)

    def arm_points(self, W, p, side):
        """(shoulder, elbow, hand) world points of one arm: the hand goes to its target by two-bone IK"""
        S = self.S
        sh = self._face_pts(W, p, [(side * SHOULDER[0], SHOULDER[1])], depth=0.35)[0]
        key = 'l' if side < 0 else 'r'
        rot = SK.angle(W, 'belly') - SK.angle(SK.setup(), 'belly')   # the target turns with the belly bone
        c, s_ = math.cos(rot), math.sin(rot)
        lx, ly = p[key + 'x'] * S, p[key + 'y'] * S
        tgt = sh + np.array([c * lx - s_ * ly, s_ * lx + c * ly])
        if side > 0 and p['reach'] > 0:
            tgt = lerp(tgt, np.array([p['reach_x'], p['reach_y']]), p['reach'])
        elbow, hand = ik2(sh, tgt, UPPER * S, LOWER * S, bend=p[key + 'bend'])
        return sh, elbow, hand

    def hand_at(self, t, side=1):
        """where one hand is at t (+1 right, -1 left), to put a held prop there"""
        W, p = self.world(t)
        return self.arm_points(W, p, side)[2]

    def _arm(self, cv, W, p, side, lw):
        S = self.S
        sh, elbow, hand = self.arm_points(W, p, side)
        arm = tube([sh, elbow, hand], np.array([26, 24, 22]) * S)
        cv.fill(arm, 'primary')
        cv.stroke(arm, 'ink', lw)
        mit = ellipse(hand[0], hand[1], 21 * S, 19 * S)
        cv.fill(mit, 'primary')
        cv.stroke(mit, 'ink', lw)

    def _face(self, cv, t, W, p, mouth, lw):
        S = self.S
        tr = p['turn']
        lid = min(1.0, p['lid'] + (blink_at(t, self.seed) if p['blink'] else 0))
        for sd in (-1, 1):
            far = sd * tr < 0
            sc = 1 - 0.3 * abs(tr) * (1 if far else -0.2)
            c = self._face_pts(W, p, [(sd * EYE[0], EYE[1])])[0]
            rx, ry = 25 * S * sc, 33 * S
            ang = SK.angle(W, 'head') + math.pi / 2
            if p['joy'] > 0.5:                                   # ^ ^
                arc = [c + _rot(np.array([dx, -abs(dx) * 0.9 + 6]) * S, ang) for dx in (-18 * sc, 0, 18 * sc)]
                arc[1] = c + _rot(np.array([0, -14]) * S, ang)
                cv.stroke(smooth_open(arc), 'ink', lw * 1.1)
            else:
                eye = ellipse(c[0], c[1], rx, ry, ang)
                cv.fill(eye, 'paper')
                cv.clip(eye)
                px = c + _rot(np.array([p['look_x'] * 9 * S + tr * 6 * S, p['look_y'] * 10 * S + 4 * S]), ang)
                cv.fill(ellipse(px[0], px[1], 14 * S * sc, 17 * S), 'ink')
                cv.fill(ellipse(px[0] - 5 * S, px[1] - 7 * S, 5 * S, 5.5 * S), 'paper')
                if lid > 0.01:                                   # the lid comes down from the top
                    top = c + _rot(np.array([0, -ry / S * S - 4 * S + lid * (2 * ry + 4 * S)]), ang)
                    lidsh = ellipse(top[0], top[1] - ry * 1.4, rx * 1.6, ry * 1.4, ang)
                    cv.fill(lidsh, 'primary')
                    cv.stroke(smooth_open([top + _rot(np.array([-rx, 0]), ang), top + _rot(np.array([0, 2 * S]), ang),
                                           top + _rot(np.array([rx, 0]), ang)]), 'ink', lw * 0.7)
                cv.unclip()
                cv.stroke(eye, 'ink', lw * 0.8)
            # brow
            b0 = self._face_pts(W, p, [(sd * (EYE[0] - 16), EYE[1] - 46 - p['brow'] * 12 + sd * 0),
                                       (sd * (EYE[0] + 16), EYE[1] - 46 - p['brow'] * 12)])
            tilt = p['brow_tilt'] * 9 * S
            b0[0][1] += tilt
            b0[1][1] -= tilt * 0.3
            cv.stroke(smooth_open([b0[0], lerp(b0[0], b0[1], 0.5) + _rot(np.array([0, -4 * S]), ang), b0[1]]),
                      'ink', lw * 1.05)
        self._mouth(cv, W, p, mouth, lw)

    def _mouth(self, cv, W, p, m, lw):
        """the mouth from lip-sync parameters (rig.lips) mixed with the expression's smile"""
        S = self.S
        tr = p['turn']
        if m is None:
            m = dict(open=p['open'], width=1.0, round=0.0, teeth=0.4 if p['open'] > 0.3 else 0, bite=0, tongue=0, k=1)
        k = m.get('k', 1.0)
        smile = p['smile'] * (1 - 0.5 * k * min(1, m['open'] * 1.5 + m['round']))
        op, wd, rd = m['open'], m['width'], m['round']
        hw = 30 * wd * (1 - 0.25 * abs(tr))
        corner = -smile * 10
        up = 3 + op * 4 + rd * 8
        lo = op * 42 + rd * 10 + max(smile, 0) * 8 * (op > 0.05)
        sc = np.array([1.0, 1.0])

        def pts(local):
            return self._face_pts(W, p, [(MOUTH[0] + x, MOUTH[1] + y) for x, y in local], depth=0.92)

        if op < 0.06 and rd < 0.3:                               # closed lips: one line
            line = smooth_open(list(pts([(-hw, corner), (0, smile * 6 + 2), (hw, corner)])))
            cv.stroke(line, 'ink', lw * 0.9)
            return
        ctrl = [(-hw, corner), (-hw * 0.55, -up), (0, -up - 1), (hw * 0.55, -up), (hw, corner),
                (hw * 0.6, lo * 0.8), (0, lo), (-hw * 0.6, lo * 0.8)]
        if rd > 0.3:                                             # an O pushes the corners in and round
            ctrl = [(lerp(x, x * 0.8, rd), y) for x, y in ctrl]
        shape = smooth_closed(list(pts(ctrl)), 1.0)
        cv.fill(shape, 'mouth')
        cv.clip(shape)
        if m['tongue'] > 0.01 or op > 0.4:
            tg = pts([(0, lo + 6 - m['tongue'] * (lo * 0.7))])[0]
            cv.fill(ellipse(tg[0], tg[1], hw * 0.7, 14 * S + op * 6 * S), 'tongue')
        if m['teeth'] > 0.01:
            th = pts([(-hw, -up - 6), (hw, -up - 6), (hw, -up + 9 * m['teeth']), (-hw, -up + 9 * m['teeth'])])
            cv.fill([('M', *th[0]), ('L', *th[1]), ('L', *th[2]), ('L', *th[3]), ('Z',)], 'paper')
        cv.unclip()
        if m['bite'] > 0.01:                                     # f/v: the lower lip tucks under the teeth
            bl = pts([(-hw * 0.7, lo * 0.4 + 4), (0, lo * 0.4 + 7), (hw * 0.7, lo * 0.4 + 4)])
            cv.stroke(smooth_open(list(bl)), 'cheek', lw * 1.2 * m['bite'])
        cv.stroke(shape, 'ink', lw * 0.8)

    def _xray(self, cv, W, p):
        """bones, joints and the skinned outline's control points over the drawing (the rig made visible)"""
        S = self.S
        for b in SK.bones:
            if b.length <= 0:
                continue
            a, z = SK.head(W, b.name), SK.tip(W, b.name)
            d = z - a
            n = np.array([-d[1], d[0]]) / max(np.linalg.norm(d), 1e-9) * 12 * S
            cv.fill([('M', *a), ('L', *(a + d * 0.2 + n)), ('L', *z), ('L', *(a + d * 0.2 - n)), ('Z',)], 'bone', 0.55)
            cv.fill(ellipse(a[0], a[1], 7 * S, 7 * S), 'bone')
        body = BODY.deform(W)
        for q in body.pts[1::3]:
            cv.fill(ellipse(q[0], q[1], 4 * S, 4 * S), 'lattice')


def _rot(v, ang):
    a = ang
    c, s = math.cos(a), math.sin(a)
    return np.array([c * v[0] - s * v[1], s * v[0] + c * v[1]])


def _box(P):
    return (P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max())


# ---------------------------------------------------------------- faces
FACES = {
    'neutral': dict(),
    'happy': dict(smile=1.0, brow=0.3, cheek=0.9),
    'joy': dict(smile=1.0, joy=1.0, brow=0.4, cheek=1.0, open=0.5),
    'surprised': dict(smile=0.0, brow=1.0, open=0.7, lid=0.0),
    'sad': dict(smile=-0.8, brow=0.2, brow_tilt=-1.0, look_y=0.5, lid=0.3, cheek=0.2),
    'angry': dict(smile=-0.6, brow=-0.4, brow_tilt=1.2, lid=0.25, cheek=0.8),
    'sleepy': dict(smile=0.1, lid=0.7, brow=-0.2, blink=0.0),
    'curious': dict(smile=0.2, brow=0.6, brow_tilt=-0.3, look_x=0.6, look_y=-0.4),
}


if __name__ == '__main__':
    import cairo
    from lab_util import palette
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/cast.png'
    from motionkit import lips
    PAL = palette()
    cols, rows = 9, 3
    cw, ch = 300, 340
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * cw, rows * ch)
    ctx = cairo.Context(surf)
    ctx.set_source_rgba(*PAL['bg'])
    ctx.paint()
    cv = rig.CairoCanvas(ctx, PAL)
    cells = [('rest', {}, None), ('xray', {}, 'xray')]
    cells += [(n, f, None) for n, f in FACES.items()]
    cells += [(f'mouth {k}', {}, k) for k in lips.SHAPES]
    cells += [(f'turn {tt:+.1f}', dict(turn=tt, smile=0.6), None) for tt in (-1, -0.5, 0.5, 1)]
    cells += [('squash', dict(sq=0.3), None), ('stretch', dict(sq=-0.25, ly=-120, ry=-120), None),
              ('lean + bend', dict(lean=0.25, bend=0.2, nod=0.15), None)]
    for i, (name, f, extra) in enumerate(cells[:cols * rows]):
        x, y = (i % cols) * cw + cw / 2, (i // cols) * ch + ch - 40
        pose = dict(f, blink=0.0)
        m = Sprout(lambda t, P=pose: P, x, y, 0.72, ears=True)
        mouth = dict(lips.SHAPES[extra], k=1) if extra in lips.SHAPES else None
        m.draw(cv, 0.0, mouth=mouth, xray=extra == 'xray')
        cv.text(name, x, (i // cols) * ch + 26, 20, 'ink')
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    surf.write_to_png(out)
    print(out)
