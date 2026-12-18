"""Puppet: a whole mascot posed in 3D and drawn flat, so one rig gives every angle (front, three-quarter, side,
back) and every cycle (walk, run, wave, dance) with nothing redrawn by hand.

    from motionkit import puppet
    p = puppet.Puppet(design, pose_fn, x=640, y=600, s=1.0)   # design: a dict (see DESIGN); pose_fn(t) -> POSE channels
    p.draw(cv, t, mouth=lips_obj.at(t))                        # cv: rig.CairoCanvas or rig.RecordCanvas

How it differs from Rive and Spine: there an artist draws the front, the three-quarter and the side view and the
runtime blends them. Here the body is balls and soft tubes in space (pelvis, belly, chest, head, snout, ears, tail,
arms and legs with elbows and knees) and the face is drawn ON the head's surface, so turning the character is one
number (`turn`, degrees) and a walk made once is right from every side. Parts are painted back to front by depth;
there is no outline, one shade band under each form, and a soft contact shade where an arm or the chin lies over
the body. Arms are the body's own colour and start inside the shoulder: at rest they sit beside the body, and they
come in front of it only when the hand comes forward.

Space: x to the right, y DOWN (the ground is y = 0, up is negative), z toward the viewer. A character at turn 0
faces the viewer; turn 90 faces screen right. Lengths are pixels at s = 1.

Pieces:
  rot_x / rot_y / rot_z, ik3   3D rotations and a two-bone IK with an elbow/knee hint
  rig.hull                     one shape round a chain of circles that stays whole when a limb points at the camera
  POSE                         every channel a pose may set (flat numbers, so rig.mix and rig.States blend them)
  DESIGN                       every field a design may set, with its default
  Puppet                       solve(t) -> joints, draw(cv, t)
  walk / run / idle / wave     pose cycles that work at any turn
"""
import math

import numpy as np

from . import rig
from .rig import Shape, ellipse, smooth_closed, tube, lerp, mat, Follow, smooth, hull


# ---------------------------------------------------------------- 3D helpers
def rot_x(a):
    """pitch: a positive angle bows forward (the top moves toward +z, the viewer at turn 0)"""
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, s], [0, -s, c]], float)


def rot_y(a):
    """yaw: a positive angle turns the front (+z) toward +x, screen right"""
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rot_z(a):
    """roll: a positive angle leans the top toward +x"""
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def _unit(v):
    v = np.asarray(v, float)
    return v / max(float(np.linalg.norm(v)), 1e-9)


def ik3(root, target, l1, l2, hint):
    """two-bone IK in space: (middle joint, end) from root toward target with lengths l1, l2; the middle joint
    bends toward `hint` (a direction). Out of reach, the limb points straight at the target."""
    root, target = np.asarray(root, float), np.asarray(target, float)
    d = target - root
    dist = float(np.linalg.norm(d))
    dc = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    dh = d / dist if dist > 1e-6 else np.array([0.0, 1.0, 0.0])
    a = (l1 * l1 - l2 * l2 + dc * dc) / (2 * dc)
    h = math.sqrt(max(l1 * l1 - a * a, 0.0))
    perp = np.asarray(hint, float) - dh * float(np.dot(hint, dh))
    if np.linalg.norm(perp) < 1e-6:
        perp = np.cross(dh, [1.0, 0.0, 0.0])
    mid = root + dh * a + _unit(perp) * h
    return mid, root + dh * dc


def hose(a, b, c, ra, rb, rc, n=4):
    """points and radii along a soft limb through three joints (a rubber hose: the middle joint is a bend, not a
    corner): [(point, radius)], 2n + 1 of them"""
    a, b, c = (np.asarray(v, float) for v in (a, b, c))
    ctrl = 2 * b - (a + c) / 2
    out = []
    for i in range(2 * n + 1):
        u = i / (2 * n)
        p = (1 - u) ** 2 * a + 2 * (1 - u) * u * ctrl + u * u * c
        r = lerp(ra, rb, u * 2) if u <= 0.5 else lerp(rb, rc, u * 2 - 1)
        out.append((p, r))
    return out


def _dir(lon, lat):
    """a unit direction on a head: lon degrees round from the front (+ toward +x), lat degrees up"""
    lo, la = math.radians(lon), math.radians(lat)
    return np.array([math.sin(lo) * math.cos(la), -math.sin(la), math.cos(lo) * math.cos(la)])


class Blob:
    """an ellipsoid in view space: centre c, orientation R (3x3), radii (a across, b up, c front to back).
    Its outline is an ellipse from any side; points and shapes can be laid on its surface."""

    def __init__(self, c, R, radii):
        self.c, self.R, self.radii = np.asarray(c, float), np.asarray(R, float), np.asarray(radii, float)
        self.M = self.R * self.radii                         # R @ diag(radii)
        self.rho = float(np.prod(self.radii)) ** (1 / 3)

    def outline(self):
        """the silhouette as a shape (an ellipse), in view pixels"""
        A = self.M[:2]
        vals, vecs = np.linalg.eigh(A @ A.T)
        rx, ry = math.sqrt(max(vals[1], 1e-9)), math.sqrt(max(vals[0], 1e-9))
        return ellipse(self.c[0], self.c[1], rx, ry, math.atan2(vecs[1, 1], vecs[0, 1]))

    def facing(self, lon, lat):
        """how much the surface at (lon, lat) faces the viewer: 1 straight on, 0 on the edge, < 0 behind"""
        n = self.R @ (_dir(lon, lat) / self.radii)
        return float(n[2] / max(np.linalg.norm(n), 1e-9))

    def at(self, lon, lat, lift=0.0):
        """the 3D point on the surface at (lon, lat), `lift` pixels out along the direction"""
        n = _dir(lon, lat)
        return self.c + self.M @ n + self.R @ n * lift

    def wrap(self, lon, lat, pts):
        """2D points (u right, v down, pixels) laid on the surface round (lon, lat): (n, 2) view points"""
        lo, la = math.radians(lon), math.radians(lat)
        n = _dir(lon, lat)
        t1 = np.array([math.cos(lo), 0.0, -math.sin(lo)])
        t2 = np.array([math.sin(lo) * math.sin(la), math.cos(la), math.cos(lo) * math.sin(la)])
        P = np.asarray(pts, float).reshape(-1, 2) / self.rho
        N = n[None, :] + P[:, :1] * t1[None, :] + P[:, 1:] * t2[None, :]
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        return (self.c[None, :] + N @ self.M.T)[:, :2]

    def disc(self, lon, lat, rx, ry=None, du=0.0, dv=0.0, n=10):
        """an ellipse of radii rx, ry laid on the surface round (lon, lat), shifted (du, dv) pixels: a shape"""
        ry = rx if ry is None else ry
        a = np.arange(n) * math.tau / n
        return smooth_closed(self.wrap(lon, lat, np.c_[du + rx * np.cos(a), dv + ry * np.sin(a)]), 1.0)


# ---------------------------------------------------------------- pose and design
POSE = dict(
    x=0.0, y=0.0,                # root offset on screen from the ground point (y negative = up, a jump)
    turn=0.0,                    # degrees: 0 faces the viewer, 90 faces screen right, 180 shows the back
    sq=0.0,                      # squash (+) / stretch (-) of the whole body, volume kept; jiggles after a change
    bob=0.0,                     # the pelvis comes down this many pixels (knees bend: a crouch, a walk's bounce)
    sway=0.0,                    # the pelvis moves sideways (weight on one foot)
    lean=0.0, pitch=0.0,         # the body rolls toward its +x side / bows forward (radians)
    twist=0.0,                   # the chest turns against the hips (radians)
    head_yaw=0.0, head_pitch=0.0, head_roll=0.0,     # the head on the chest (radians; yaw + toward its +x side)
    lhx=0.26, lhy=0.94, lhz=0.04,                    # left hand from its shoulder, in arm lengths:
    rhx=0.26, rhy=0.94, rhz=0.04,                    # x out to the side, y down, z forward
    lfx=0.0, lfy=0.0, lfz=0.0,                       # left foot from its rest place, pixels: x out, y UP, z forward
    rfx=0.0, rfy=0.0, rfz=0.0,
    lft=0.0, rft=0.0,            # foot tip: + toes down (a push off), - toes up (a heel strike), radians
    tail=0.0, tail_lift=0.0,     # tail wag to its +x side and lift (radians)
    ear=0.0,                     # ears: + droop outward, - perk up (radians)
    look_x=0.0, look_y=0.0,      # pupils -1..1
    lid=0.0, joy=0.0, squint=0.0,                    # lids shut 0..1, happy closed eyes, lower lids up
    brow=0.0, brow_tilt=0.0,     # raise -1..1, tilt + angry / - worried (brows show only when they act)
    smile=0.5, open=0.0,         # mouth corners -1..1, mouth open when no lip sync is given
    cheek=0.7, blink=1.0,        # blush strength, 1 = blinks on its own
    jiggle=1.0,                  # 1 = the squash rings after a change
)

DESIGN = dict(
    name='puppet',
    cols={},                     # part -> colour name; a missing part falls back (arm -> body, hand -> arm ...)
    hip_h=62.0, spine=62.0, belly_fwd=6.0,           # pelvis height, pelvis to chest, how far the belly leads
    torso=(50.0, 56.0, 44.0),    # radii: pelvis, belly, chest
    split_hips=False,            # True: the pelvis is its own form in the 'hips' colour (shorts under a shirt)
    belly=None,                  # (lat, rx, ry): a lighter patch on the belly
    neck=20.0, head_up=62.0, head_fwd=4.0,           # chest to neck, neck to head centre (up, forward)
    head=(94.0, 84.0, 86.0),     # head radii: across, up, front to back
    face=None,                   # dict(up, fwd, radii): a face form in front of the head (skin under hair)
    snout=None,                  # dict(up, fwd, radii): a muzzle or beak base on the head
    beak=None,                   # dict(up, fwd, radii): a beak whose lower half drops with the jaw
    nose=None,                   # (lat, rx, ry): a nose on the snout (or the head)
    eyes='white', eye=(27.0, 6.0, 25.0),             # 'white' or 'dot'; (lon, lat, radius)
    cheek=(52.0, -14.0, 15.0),   # (lon, lat, radius)
    mouth=(-28.0, 13.0),         # (lat on the face, or on the snout when there is one; half width)
    brow=True,
    ears=None,                   # dict(kind='point'|'round'|'long', lon, lat, length, r, inner)
    hair=None,                   # dict(lon, lat, length, r, n): tufts on top of the head
    shoulder=(40.0, 4.0), arm=(42.0, 40.0), arm_r=(15.0, 14.0, 16.0),   # shoulder (out, down from the chest)
    hip_x=24.0, foot_x=30.0, leg=(30.0, 30.0), leg_r=(18.0, 16.0, 14.0),
    foot=(20.0, 13.0, 30.0), foot_fwd=10.0,          # foot radii (across, up, front to back), how far it leads
    tail=None,                   # dict(y, back, length, r=[...], lift, curl, tip=n, spikes=(r, col))
    spikes=None,                 # dict(r, col, n): bumps down the back of the head and body
    extras=(),                   # dict(kind='ball'|'blob'|'chain', on='head'|'chest'|'pelvis', at/pts, r/radii,
                                 #      col, soft=Hz or None, z=depth bias)
)

_FALLBACK = dict(head='body', arm='body', sleeve='arm', hand='arm', leg='body', thigh='leg', foot='leg',
                 tail='body', tail_tip='belly', ear='head', ear_in='cheek', snout='head', hips='body', face='head',
                 belly='body', hair='head', brow='shade', nose='pupil', beak='accent', beak_low='accent_dark',
                 lid='face')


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


def _bez(pts, n=9):
    p0, p1, p2 = (np.asarray(q, float) for q in pts)
    c = 2 * p1 - (p0 + p2) / 2
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * c + u * u * p2


class Puppet:
    """one mascot: a design dict and a pose function of time in, drawn frames out. Everything that trails (ears,
    tail, hair, a hat's bobble) follows its place with weight; the squash rings; the head settles after a turn."""

    def __init__(self, design, pose_fn, x=640.0, y=600.0, s=1.0, seed=0):
        d = dict(DESIGN)
        d.update(design)
        self.d, self.name = d, d['name']
        self.pose_fn, self.X, self.Y, self.S, self.seed = pose_fn, x, y, s, seed
        self._cache, self._rc = {}, {}
        self.jig = Follow(lambda t: self._raw(t)['sq'], freq=4.2, zeta=0.32)
        self.lag = Follow(lambda t: [self._raw(t)[k] for k in ('head_yaw', 'head_pitch', 'head_roll', 'lean')],
                          freq=5.5, zeta=0.62)
        self.soft = {}
        for name, hz in self._soft_names():
            self.soft[name] = Follow(lambda t, n=name: self._rigid(t)[0][n] + self._rigid(t)[0]['root'],
                                     freq=hz, zeta=0.42)

    # ---- colours
    def col(self, part, cv=None):
        """the colour name of a part, through the design's cols and the fallbacks (hand -> arm -> body)"""
        cols, seen = self.d['cols'], set()
        while part not in cols and part in _FALLBACK and part not in seen:
            seen.add(part)
            part = _FALLBACK[part]
        return cols.get(part, part)

    def _shade_of(self, cv, colour):
        return colour + '_shade' if colour + '_shade' in cv.palette else colour

    # ---- pose
    def _raw(self, t):
        p = dict(POSE)
        p.update(self.pose_fn(t))
        return p

    def pose(self, t):
        """the full pose at t: POSE defaults under pose_fn, with the jiggle and the head's settle applied"""
        p = self._raw(t)
        if p['jiggle']:
            p['sq'] = lerp(p['sq'], self.jig.at(t), p['jiggle'])
        p['head_yaw'], p['head_pitch'], p['head_roll'], p['lean'] = self.lag.at(t)
        return p

    def _soft_names(self):
        d, out = self.d, []
        if d['ears']:
            out += [('ear_tip-1', 5.0), ('ear_tip1', 5.0)]
            if d['ears']['kind'] == 'long':
                out += [('ear_mid-1', 7.0), ('ear_mid1', 7.0)]
        if d['tail']:
            n = len(d['tail']['r'])
            out += [(f'tail{k}', lerp(7.0, 3.2, k / max(n - 1, 1))) for k in range(1, n)]
        if d['hair']:
            out += [(f'hair{k}', 6.0) for k in range(d['hair'].get('n', 3))]
        for i, e in enumerate(d['extras']):
            if e.get('soft'):
                if e['kind'] == 'chain':
                    out += [(f'x{i}_{k}', lerp(e['soft'] * 1.6, e['soft'], k / max(len(e['pts']) - 1, 1)))
                            for k in range(1, len(e['pts']))]
                else:
                    out.append((f'x{i}', e['soft']))
        return out

    def _rigid(self, t):
        """joints at t before anything trails: (J, pose). J holds 3D points relative to the root, 'root' itself
        (screen offset as a 3D point) and the orientation matrices Rt (turn), Rb (body), Rc (chest), Rh (head)."""
        key = round(t, 5)
        if key in self._rc:
            return self._rc[key]
        if len(self._rc) > 24000:
            self._rc.clear()
        p, d = self.pose(t), self.d
        v = lambda *a: np.array(a, float)
        Rt = rot_y(math.radians(p['turn']))
        Rb = Rt @ rot_z(p['lean']) @ rot_x(p['pitch'])
        Rc = Rb @ rot_y(p['twist'])
        Rh = Rc @ rot_y(p['head_yaw']) @ rot_x(p['head_pitch']) @ rot_z(p['head_roll'])
        J = dict(root=v(p['x'], p['y'], 0.0), Rt=Rt, Rb=Rb, Rc=Rc, Rh=Rh)
        pel = Rt @ v(p['sway'], -(d['hip_h'] - p['bob']), 0)
        J['pelvis'] = pel
        J['belly'] = pel + Rb @ v(0, -d['spine'] * 0.5, d['belly_fwd'])
        J['chest'] = chest = pel + Rb @ v(0, -d['spine'], 0)
        J['neck'] = neck = chest + Rc @ v(0, -d['neck'], 0)
        J['head'] = head = neck + Rh @ v(0, -d['head_up'], d['head_fwd'])
        for sd, k in ((-1, 'l'), (1, 'r')):
            sh = chest + Rc @ v(sd * d['shoulder'][0], d['shoulder'][1], 0)
            l1, l2 = d['arm']
            tgt = sh + Rc @ v(sd * p[k + 'hx'], p[k + 'hy'], p[k + 'hz']) * (l1 + l2)
            el, hand = ik3(sh, tgt, l1, l2, Rc @ v(sd * 0.5, 0.35, -1.0))
            J['sh' + k], J['el' + k], J['hand' + k] = sh, el, hand
            hip = pel + Rb @ v(sd * d['hip_x'], 0, 0)
            ank = Rt @ v(sd * (d['foot_x'] + p[k + 'fx']), -(d['foot'][1] + p[k + 'fy']), p[k + 'fz'])
            knee, ank = ik3(hip, ank, d['leg'][0], d['leg'][1], Rt @ v(sd * 0.35, 0, 1.0))
            J['hip' + k], J['knee' + k], J['ank' + k] = hip, knee, ank
        hb = Blob(head, Rh, d['head'])
        if d['ears']:
            e = d['ears']
            for sd in (-1, 1):
                base = hb.at(sd * e['lon'], e['lat'])
                dv = Rh @ rot_z(sd * (math.radians(e.get('splay', 20)) + p['ear'])) @ _dir(sd * e['lon'] * 0.35,
                                                                                        e.get('up', 75))
                J[f'ear_base{sd}'] = base
                J[f'ear_mid{sd}'] = base + dv * e['length'] * 0.5
                J[f'ear_tip{sd}'] = base + dv * e['length']
        if d['hair']:
            h = d['hair']
            n = h.get('n', 3)
            for k in range(n):
                lon = h.get('lon', 0) + (k - (n - 1) / 2) * h.get('spread', 26)
                J[f'hair_base{k}'] = hb.at(lon, h['lat'], -h['r'] * 0.5)
                J[f'hair{k}'] = hb.at(lon, h['lat'], h['length'] * (1.0 if k == n // 2 else 0.7))
        if d['tail']:
            tl = d['tail']
            n = len(tl['r'])
            base = pel + Rb @ v(0, -tl.get('y', 0.0), -tl.get('back', 30.0))
            J['tail0'] = pos = base
            for k in range(1, n):
                u = k / (n - 1)
                el = tl.get('lift', 0.5) + p['tail_lift'] + tl.get('curl', 0.8) * u
                wag = p['tail'] * (0.4 + 0.6 * u)
                dv = v(math.sin(wag) * math.cos(el), -math.sin(el), -math.cos(wag) * math.cos(el))
                pos = pos + Rb @ dv * tl['length'] / (n - 1)
                J[f'tail{k}'] = pos
        anchors = dict(head=(head, Rh), chest=(chest, Rc), pelvis=(pel, Rb), neck=(neck, Rc))
        for i, e in enumerate(d['extras']):
            c, R = anchors[e['on']]
            if e['kind'] == 'chain':
                for k, q in enumerate(e['pts']):
                    J[f'x{i}_{k}'] = c + R @ np.asarray(q, float)
            else:
                J[f'x{i}'] = c + R @ np.asarray(e['at'], float)
        self._rc[key] = (J, p)
        return self._rc[key]

    def solve(self, t):
        """joints and pose at t with everything that trails settled into place: (J, pose)"""
        key = round(t, 5)
        if key in self._cache:
            return self._cache[key]
        if len(self._cache) > 4000:
            self._cache.clear()
        J0, p = self._rigid(t)
        J = dict(J0)
        for name, f in self.soft.items():
            J[name] = np.asarray(f.at(t)) - J0['root']
        chains = []
        if self.d['tail']:
            chains.append([f'tail{k}' for k in range(len(self.d['tail']['r']))])
        if self.d['ears']:
            for sd in (-1, 1):
                chains.append([f'ear_base{sd}', f'ear_mid{sd}', f'ear_tip{sd}'] if self.d['ears']['kind'] == 'long'
                              else [f'ear_base{sd}', f'ear_tip{sd}'])
                if self.d['ears']['kind'] != 'long':
                    J[f'ear_mid{sd}'] = None
        if self.d['hair']:
            chains += [[f'hair_base{k}', f'hair{k}'] for k in range(self.d['hair'].get('n', 3))]
        for i, e in enumerate(self.d['extras']):
            if e.get('soft') and e['kind'] == 'chain':
                chains.append([f'x{i}_{k}' for k in range(len(e['pts']))])
        for ch in chains:                                    # what trails keeps its length
            for a, b in zip(ch, ch[1:]):
                ln = float(np.linalg.norm(J0[b] - J0[a]))
                J[b] = J[a] + _unit(J[b] - J[a]) * ln
        if self.d['ears'] and self.d['ears']['kind'] != 'long':
            for sd in (-1, 1):
                J[f'ear_mid{sd}'] = (J[f'ear_base{sd}'] + J[f'ear_tip{sd}']) / 2
        self._cache[key] = (J, p)
        return self._cache[key]

    def joint(self, t, name):
        """the SCREEN point of a joint at t ('handr', 'head', 'ankl' ...), to put a prop there or aim at it"""
        J, p = self.solve(t)
        return self._screen(p) @ np.array([J[name][0], J[name][1], 1.0])

    def _screen(self, p):
        S, q = self.S, p['sq']
        return mat(self.X + p['x'] * S, self.Y + p['y'] * S, 0.0, S * (1 + q * 0.8), S * (1 - q))

    # ---- drawing
    def draw(self, cv, t, mouth=None, xray=False):
        """draw the puppet at t, back to front by depth; mouth from lips.Lips.at(t) or None; xray shows joints"""
        J, p = self.solve(t)
        d, S = self.d, self.S
        M3 = self._screen(p)
        col = self.col
        sh_of = lambda c: self._shade_of(cv, c)
        out = lambda shape: shape.transformed(M3)
        circ = lambda items: out(hull([(q[0], q[1], r) for q, r in items]))

        def shaded(shape, colour, lift=10.0):
            """a borderless form: its colour with one shade band along the lower edge"""
            shade = sh_of(colour)
            if shade == colour:
                cv.fill(shape, colour)
                return
            cv.fill(shape, shade)
            cv.clip(shape)
            P = shape.pts
            cx = (P[:, 0].min() + P[:, 0].max()) / 2
            cv.fill(shape.transformed(np.array([[1.03, 0, -0.03 * cx], [0, 1, -lift * S], [0, 0, 1]])), colour)
            cv.unclip()

        def contact(shape, onto, dx=3.0, dy=7.0, a=0.13):
            """the soft shade a form in front leaves on the form behind it"""
            cv.clip(onto)
            cv.fill(shape.transformed(mat(dx * S, dy * S)), 'shadow', a)
            cv.unclip()

        parts = []                                           # (depth, draw function)
        lift = max(0.0, -p['y'])
        g = 1 / (1 + lift / 160)
        feet_x = [J['ankl'][0], J['ankr'][0]]
        gx = self.X + (p['x'] + (min(feet_x) + max(feet_x)) / 2 * 0.5) * S
        gw = (max(d['torso']) * 0.9 + (max(feet_x) - min(feet_x)) * 0.3 + 26) * S * g
        cv.fill(ellipse(gx, self.Y + 2 * S, gw, 12 * S * g), 'shadow', 0.10 * g + 0.03)

        # torso
        tr = d['torso']
        ts = [(J['pelvis'], tr[0]), (J['belly'], tr[1]), (J['chest'], tr[2])]
        torso = circ(ts if not d['split_hips'] else ts[1:])
        hips = circ(ts[:1])
        tz = J['belly'][2]
        belly_blob = Blob(J['belly'], J['Rb'], (tr[1], tr[1], tr[1]))

        def draw_torso():
            if d['split_hips']:
                shaded(hips, col('hips'), 6)
            shaded(torso, col('body'))
            if d['belly'] and belly_blob.facing(0, d['belly'][0]) > 0.05:
                cv.clip(torso)
                cv.fill(out(belly_blob.disc(0, d['belly'][0], d['belly'][1], d['belly'][2])), col('belly'))
                cv.unclip()
        parts.append((tz, draw_torso))

        # legs and feet
        for sd, k in ((-1, 'l'), (1, 'r')):
            lr = d['leg_r']
            pts = hose(J['hip' + k], J['knee' + k], J['ank' + k], *lr)
            up, lo = circ(pts[:5]), circ(pts[4:])
            lz = (J['knee' + k][2] + J['ank' + k][2]) / 2 - 4

            def draw_leg(up=up, lo=lo):
                shaded(lo, col('leg'), 4)
                shaded(up, col('thigh'), 4)
            parts.append((min(lz, tz - 1) if not d['split_hips'] else lz, draw_leg))
            Rf = J['Rt'] @ rot_x(p[k + 'ft'])
            fb = Blob(J['ank' + k] + Rf @ np.array([0, 0, d['foot_fwd']]), Rf, d['foot'])
            parts.append((fb.c[2] + 2, lambda fb=fb: shaded(out(fb.outline()), col('foot'), 4)))

        # tail
        if d['tail']:
            tl = d['tail']
            n = len(tl['r'])
            nodes = [(J[f'tail{k}'], tl['r'][k]) for k in range(n)]
            fine = []
            for (a, ra), (b, rb) in zip(nodes, nodes[1:]):
                fine += [(lerp(a, b, u), lerp(ra, rb, u)) for u in (0.0, 0.5)]
            fine.append(nodes[-1])
            tshape = circ(fine)
            tipn = tl.get('tip', 0)
            tipshape = circ(fine[-(2 * tipn):]) if tipn else None
            zt = float(np.mean([q[2] for q, _ in nodes[1:]]))

            def draw_tail():
                shaded(tshape, col('tail'), 6)
                if tipshape is not None:
                    cv.fill(tipshape, col('tail_tip'))
                if tl.get('spikes'):
                    r, c = tl['spikes']
                    for q, rr in nodes[1:-1]:
                        cv.fill(out(ellipse(q[0], q[1] - rr - r * 0.3, r, r)), c)
            parts.append((zt, draw_tail))

        # back spikes
        if d['spikes']:
            sp = d['spikes']
            pts3 = [J['pelvis'] + J['Rb'] @ np.array([0, -tr[0] * 0.2, -tr[0]]),
                    J['belly'] + J['Rb'] @ np.array([0, -8, -tr[1] - d['belly_fwd']]),
                    J['chest'] + J['Rc'] @ np.array([0, -10, -tr[2]])]
            hb0 = Blob(J['head'], J['Rh'], d['head'])
            pts3 += [hb0.at(180, la) for la in sp.get('lats', (10, 45, 78))]
            for q in pts3:
                q = q + _unit(q - J['belly']) * sp['r'] * 0.25
                parts.append((q[2] - 1, lambda q=q: cv.fill(out(ellipse(q[0], q[1], sp['r'], sp['r'])), sp['col'])))

        # arms
        for sd, k in ((-1, 'l'), (1, 'r')):
            ar = d['arm_r']
            root = lerp(J['sh' + k], J['chest'], 0.35)        # the arm starts inside the shoulder
            pts = [(root, ar[0])] + hose(J['sh' + k], J['el' + k], J['hand' + k], *ar)
            up, lo = circ(pts[:6]), circ(pts[5:-1])
            hand = circ(pts[-2:])
            whole = circ(pts)
            az = (J['el' + k][2] + 2 * J['hand' + k][2]) / 3 - 6

            def draw_arm(up=up, lo=lo, hand=hand, whole=whole, az=az):
                if az > tz:
                    contact(whole, torso)
                shaded(up, col('sleeve'), 4)
                if col('arm') != col('sleeve') or col('hand') != col('arm'):
                    cv.fill(lo, col('arm'))
                    cv.fill(hand, col('hand'))
                else:
                    shaded(whole, col('arm'), 4)
            parts.append((az, draw_arm))

        # head, face, snout, ears, hair
        hb = Blob(J['head'], J['Rh'], d['head'])
        head_shape = out(hb.outline())
        hz = J['head'][2] + 14
        host = hb
        if d['face']:
            f = d['face']
            host = Blob(J['head'] + J['Rh'] @ np.array([0, -f['up'], f['fwd']]), J['Rh'], f['radii'])
        host_shape = out(host.outline())
        snout = None
        if d['snout']:
            sn = d['snout']
            snout = Blob(host.c + J['Rh'] @ np.array([0, -sn['up'], sn['fwd']]), J['Rh'], sn['radii'])
        fz = float(J['Rh'][2, 2])                             # > 0 when the face looks toward the viewer

        def draw_head():
            contact(head_shape, torso, 0, 9, 0.12)
            shaded(head_shape, col('head'))
            if not d['face']:
                self._face(cv, t, p, host, host_shape, out, snout is None, mouth)

        def draw_face():
            cv.fill(host_shape, col('face'))
            self._face(cv, t, p, host, host_shape, out, snout is None, mouth)
        parts.append((hz, draw_head))
        if d['face']:
            parts.append((hz + (0.5 if host.c[2] - hb.c[2] > -0.25 * d['face']['fwd'] else -0.5), draw_face))
        if snout is not None:
            sshape = out(snout.outline())

            def draw_snout():
                if fz > -0.2:
                    contact(sshape, host_shape, 0, 6, 0.10)
                cv.fill(sshape, col('snout'))
                if d['nose']:
                    la, rx_, ry_ = d['nose']
                    if fz > -0.35:                        # a ball on the tip, so a profile shows it too
                        nb = Blob(snout.at(0, la, -ry_ * 0.35), J['Rh'], (rx_, ry_, rx_))
                        cv.fill(out(nb.outline()), col('nose'))
                self._mouth(cv, p, snout, sshape, out, mouth)
            parts.append((hz + (snout.c[2] - hb.c[2]) * 1.5, draw_snout))
        if d['beak']:
            bk = d['beak']
            m, _ = self._mouth_params(p, mouth)
            drop = (m['open'] * 0.5 + m['round'] * 0.12)
            ctr = host.c + J['Rh'] @ np.array([0, -bk['up'], bk['fwd']])
            top = Blob(ctr, J['Rh'], bk['radii'])
            Rl = J['Rh'] @ rot_x(drop)
            low = Blob(ctr + J['Rh'] @ np.array([0, bk['radii'][1] * 0.35, -bk['radii'][2] * 0.2]) +
                       Rl @ np.array([0, bk['radii'][1] * 0.25, bk['radii'][2] * 0.12]), Rl,
                       np.array(bk['radii']) * (0.82, 0.6, 0.86))

            def draw_beak():
                if drop > 0.03:
                    cv.fill(out(low.outline()), col('beak_low'))
                cv.fill(out(top.outline()), col('beak'))
            parts.append((hz + (ctr[2] - hb.c[2]) * 1.5, draw_beak))
        if d['ears']:
            e = d['ears']
            for sd in (-1, 1):
                b, mid, tip = J[f'ear_base{sd}'], J[f'ear_mid{sd}'], J[f'ear_tip{sd}']
                back = b + _unit(J['head'] - b) * e['r'] * 0.9
                if e['kind'] == 'round':
                    es = circ([(back, e['r'] * 0.8), (tip, e['r'])])
                    ins = circ([(tip + J['Rh'][:, 2] * 3, e['r'] * e.get('inner', 0.55))])
                else:
                    rs = e.get('rs', (1.0, 1.0, 0.24)) if e['kind'] == 'point' else e.get('rs', (0.8, 1.0, 0.7))
                    es = circ([(back, e['r'] * rs[0]), (b, e['r'] * rs[0]), (mid, e['r'] * rs[1]),
                               (tip, e['r'] * rs[2])])
                    k_in = e.get('inner', 0.5)
                    ins = circ([(lerp(b, mid, 0.5), e['r'] * rs[0] * k_in), (mid, e['r'] * rs[1] * k_in),
                                (lerp(mid, tip, 0.75), e['r'] * rs[2] * k_in)])

                def draw_ear(es=es, ins=ins):
                    cv.fill(es, col('ear'))
                    if fz > 0.25 and e.get('inner', 0.5):
                        cv.fill(ins, col('ear_in'), min(1.0, (fz - 0.25) * 4))
                parts.append((hz - 3 + min(mid[2] - J['head'][2], 0.0) * 0.01, draw_ear))   # behind the head
        if d['hair']:
            h = d['hair']
            for k in range(h.get('n', 3)):
                a, b = J[f'hair_base{k}'], J[f'hair{k}']
                hs = circ([(a, h['r']), (lerp(a, b, 0.5), h['r'] * 0.9), (b, h['r'] * 0.55)])
                parts.append((b[2] + hz - J['head'][2] - 1, lambda hs=hs: cv.fill(hs, col('hair'))))

        # extras
        for i, e in enumerate(d['extras']):
            zb = e.get('z', 0.0) + (hz - J['head'][2] if e['on'] == 'head' else 0.0)
            if e['kind'] == 'chain':
                pts = [(J[f'x{i}_{k}'], e['r'][k]) for k in range(len(e['pts']))]
                shp = circ(pts)
                z = float(np.mean([q[2] for q, _ in pts]))
            elif e['kind'] == 'ball':
                q = J[f'x{i}']
                shp, z = circ([(q, e['r'])]), q[2]
            else:
                R = dict(head=J['Rh'], chest=J['Rc'], pelvis=J['Rb'], neck=J['Rc'])[e['on']]
                bl = Blob(J[f'x{i}'], R, e['radii'])
                shp, z = out(bl.outline()), bl.c[2]
            parts.append((z + zb, lambda shp=shp, e=e: shaded(shp, e['col'], e.get('lift', 5))))

        for _, fn in sorted(parts, key=lambda q: q[0]):
            fn()
        if xray:
            cv.guides(lambda: self._xray(cv, J, M3))

    def _face(self, cv, t, p, host, host_shape, out, with_mouth, mouth):
        """eyes, lids, brows and cheeks laid on the head's surface (they turn with it and hide behind its edge)"""
        d, S = self.d, self.S
        lon, lat, er = d['eye']
        lid = min(1.0, p['lid'] + (blink_at(t, self.seed) if p['blink'] else 0))
        squint = max(p['squint'], max(p['smile'] - 0.75, 0) * 1.4)
        lidc = self.col('lid') if d['face'] else self.col('head')
        yaw = math.degrees(math.atan2(host.R[0, 2], host.R[2, 2]))
        slide = -max(-18.0, min(18.0, yaw * 0.22))            # features slide a little toward the viewer, so a
        cv.clip(host_shape)                                   # profile keeps a whole near eye
        ck = d['cheek']
        for sd in (-1, 1):
            if ck and host.facing(sd * ck[0] + slide, ck[1]) > 0.1:
                cv.fill(out(host.disc(sd * ck[0] + slide, ck[1], ck[2] * 1.15, ck[2] * 0.7)), self.col('cheek'),
                        0.25 + 0.5 * p['cheek'])
        lon0 = lon
        for sd in (-1, 1):
            lon = lon0 + sd * slide                           # (used as sd * lon below)
            f = host.facing(sd * lon, lat)
            if f < 0.06:
                continue
            w = lambda pts, sd=sd, lon=lon: apply2(out, host.wrap(sd * lon, lat, pts))
            if p['joy'] > 0.5 or lid > 0.9:                   # closed: a soft arc (^ when happy, a line in a blink)
                k = 1.0 if p['joy'] > 0.5 else -0.2
                ww = er * (0.62 if d['eyes'] == 'white' else 0.55)
                arc = w([(-ww, 5 * k), (0, -9 * k), (ww, 5 * k)])
                cv.fill(tube(_bez(arc), np.full(9, 7.0 * S)), 'pupil')
            elif d['eyes'] == 'white':
                eye = out(host.disc(sd * lon, lat, er, er * 1.06))
                cv.fill(eye, 'paper')
                cv.clip(eye)
                pr = er * 0.64
                du, dv = p['look_x'] * er * 0.3 - sd * er * 0.08, p['look_y'] * er * 0.28 + er * 0.05
                cv.fill(out(host.disc(sd * lon, lat, pr, pr * 1.05, du, dv)), 'pupil')
                cv.fill(out(host.disc(sd * lon, lat, pr * 0.3, pr * 0.3, du + pr * 0.34, dv - pr * 0.38, 8)), 'paper')
                cv.fill(out(host.disc(sd * lon, lat, pr * 0.13, pr * 0.13, du - pr * 0.36, dv + pr * 0.4, 6)),
                        'paper', 0.9)
                if lid > 0.01:
                    y1 = -er * 1.1 + lid * 2.2 * er
                    cv.fill(smooth_closed(w([(-er * 1.5, -er * 1.6), (er * 1.5, -er * 1.6), (er * 1.5, y1 - 4),
                                             (0, y1 + 3), (-er * 1.5, y1 - 4)]), 0.6), lidc)
                if squint > 0.01:
                    y0 = er * (1.15 - squint * 0.75)
                    cv.fill(smooth_closed(w([(-er * 1.5, y0 + 5), (0, y0 - 4), (er * 1.5, y0 + 5), (er * 1.5, er * 1.7),
                                             (-er * 1.5, er * 1.7)]), 0.6), lidc)
                cv.unclip()
            else:                                            # dot eyes: one glossy dark oval
                op = max(1 - lid, 0.12)
                du, dv = p['look_x'] * er * 0.28, p['look_y'] * er * 0.24
                rx_, ry_ = er * 0.54, er * 0.68 * op
                cv.fill(out(host.disc(sd * lon, lat, rx_, ry_, du, dv)), 'pupil')
                if op > 0.5:
                    cv.fill(out(host.disc(sd * lon, lat, rx_ * 0.34, rx_ * 0.34, du + rx_ * 0.3, dv - ry_ * 0.4, 8)),
                            'paper')
                    cv.fill(out(host.disc(sd * lon, lat, rx_ * 0.15, rx_ * 0.15, du - rx_ * 0.32, dv + ry_ * 0.42, 6)),
                            'paper', 0.9)
            if d['brow'] and (abs(p['brow']) > 0.12 or abs(p['brow_tilt']) > 0.12):
                y = -er - 13 - p['brow'] * 9
                b = w([(-sd * 15, y + p['brow_tilt'] * 8), (0, y + p['brow_tilt'] * 2 - 3),
                       (sd * 14, y - p['brow_tilt'] * 4)])
                cv.fill(tube(b, np.array([7.5, 8.5, 6.5]) * S), self.col('brow'))
        cv.unclip()
        if d['nose'] and not d['snout']:
            la, rx_, ry_ = d['nose']
            if host.facing(0, la) > 0.0:
                cv.clip(host_shape)
                cv.fill(out(host.disc(0, la, rx_, ry_)), self.col('nose'))
                cv.unclip()
        if with_mouth and not d['beak']:
            self._mouth(cv, p, host, host_shape, out, mouth)

    def _mouth_params(self, p, m):
        if m is None:
            m = dict(open=p['open'], width=1.0, round=0.0, teeth=0.0, bite=0, tongue=0, k=1)
        k = m.get('k', 1.0)
        smile = p['smile'] * (1 - 0.5 * k * min(1, m['open'] * 1.5 + m['round']))
        return m, smile

    def _mouth(self, cv, p, host, host_shape, out, m):
        """a small mouth on the surface, from lip-sync parameters (motionkit.lips) mixed with the smile"""
        d, S = self.d, self.S
        la, mw = d['mouth']
        yaw = math.degrees(math.atan2(host.R[0, 2], host.R[2, 2]))
        lo_ = -max(-48.0, min(48.0, yaw * 0.6))               # the mouth slides round toward the viewer (a cheat
        if host.facing(lo_, la) < 0.02:                       # every cartoon uses: a profile keeps its mouth)
            return
        m, smile = self._mouth_params(p, m)
        op, wd, rd = m['open'], m['width'], m['round']
        hw = mw * (0.75 + 0.25 * wd + 0.2 * max(smile, 0)) * (1 - 0.35 * rd)
        corner = -smile * mw * 0.45
        up = 1 + op * 2 + rd * 4
        lo = op * (15 + mw * 0.6) + rd * 6 + max(smile, 0) * 4
        pts = lambda local: apply2(out, host.wrap(lo_, la, local))
        cv.clip(host_shape)
        if op < 0.08 and rd < 0.3:                           # closed: a small curved line
            line = _bez(pts([(-hw, corner), (0, smile * mw * 0.5 + 1), (hw, corner)]))
            cv.fill(tube(line, np.full(len(line), 6.0 * S)), 'mouth')
            cv.unclip()
            return
        ctrl = [(-hw, corner), (-hw * 0.5, -up), (0, -up), (hw * 0.5, -up), (hw, corner),
                (hw * 0.66, lo * 0.8), (0, lo), (-hw * 0.66, lo * 0.8)]
        shape = smooth_closed(pts(ctrl), 1.0)
        cv.fill(shape, 'mouth')
        cv.clip(shape)
        if m['tongue'] > 0.01 or op > 0.3:
            cv.fill(smooth_closed(pts([(-hw * 0.7, lo), (0, lo - 5 - op * 5 - m['tongue'] * lo * 0.5),
                                       (hw * 0.7, lo), (0, lo + 12)]), 1.0), 'tongue')
        if m['teeth'] > 0.3 and mw > 18:
            cv.fill(smooth_closed(pts([(-hw * 0.5, -up - 4), (hw * 0.5, -up - 4), (hw * 0.45, -up + 5),
                                       (-hw * 0.45, -up + 5)]), 0.4), 'paper')
        cv.unclip()
        cv.unclip()

    def _xray(self, cv, J, M3):
        """the joints and bones over the drawing (the rig made visible)"""
        S = self.S
        P = lambda n: (M3 @ np.array([J[n][0], J[n][1], 1.0]))[:2]
        links = [('pelvis', 'belly'), ('belly', 'chest'), ('chest', 'neck'), ('neck', 'head')]
        for k in 'lr':
            links += [('chest', 'sh' + k), ('sh' + k, 'el' + k), ('el' + k, 'hand' + k), ('pelvis', 'hip' + k),
                      ('hip' + k, 'knee' + k), ('knee' + k, 'ank' + k)]
        if self.d['tail']:
            links += [(f'tail{k}', f'tail{k + 1}') for k in range(len(self.d['tail']['r']) - 1)]
        if self.d['ears']:
            links += [(f'ear_base{sd}', f'ear_tip{sd}') for sd in (-1, 1)]
        for a, b in links:
            cv.stroke([('M', *P(a)), ('L', *P(b))], 'bone', 4 * S, 0.8)
        for a in {n for ab in links for n in ab}:
            q = P(a)
            cv.fill(ellipse(q[0], q[1], 6 * S, 6 * S), 'lattice')


def apply2(out, pts):
    """view points (n, 2) through the puppet's screen transform, as an (n, 2) array"""
    P = np.asarray(pts, float)
    s = Shape([('M', 0.0, 0.0)])
    return out(s.with_pts(P)).pts


# ---------------------------------------------------------------- cycles (pose functions that work at any turn)
def walk(t, period=0.9, stride=44.0, lift=16.0, bounce=5.0, swing=0.32, phase=0.0):
    """a walk in place at t: POSE channels for feet, bounce, sway, twist, arms and tail. One step every period / 2.
    To travel, add x = speed * t with speed = 2 * stride * s / period along the way it faces."""
    out = {}
    ph = (t / period + phase) % 1.0
    for k, off in (('l', 0.0), ('r', 0.5)):
        u = (ph + off) % 1.0
        if u < 0.5:                                          # on the ground, carried back
            v = u / 0.5
            out[k + 'fz'] = stride * (0.5 - v)
            out[k + 'fy'] = 0.0
            out[k + 'ft'] = 0.25 * smooth(max((v - 0.75) / 0.25, 0.0)) - 0.22 * (1 - smooth(min(v / 0.15, 1.0)))
        else:                                                # in the air, swung forward
            v = (u - 0.5) / 0.5
            out[k + 'fz'] = stride * (-0.5 + smooth(v))
            out[k + 'fy'] = lift * math.sin(math.pi * v) ** 0.8
            out[k + 'ft'] = 0.25 * (1 - v) - 0.22 * smooth(max((v - 0.6) / 0.4, 0.0))
        out[k + 'hz'] = 0.04 - swing * math.cos(math.tau * (ph + off))   # the arm swings against its own leg
        out[k + 'hx'] = 0.3
        out[k + 'hy'] = 0.92 - 0.06 * abs(math.cos(math.tau * (ph + off)))
    out['bob'] = bounce * (0.5 + 0.5 * math.cos(2 * math.tau * ph))
    out['sway'] = 5.0 * math.sin(math.tau * ph + math.pi / 2) * -1
    out['lean'] = 0.04 * math.sin(math.tau * ph + math.pi / 2)
    out['twist'] = 0.16 * math.cos(math.tau * ph)
    out['head_yaw'] = -0.10 * math.cos(math.tau * ph)
    out['head_roll'] = -0.03 * math.sin(math.tau * ph + math.pi / 2)
    out['pitch'] = 0.04
    out['tail'] = 0.35 * math.cos(math.tau * ph)
    return out


def run(t, period=0.5, stride=80.0, lift=34.0, hop=16.0, phase=0.0):
    """a run in place at t: a longer step, both feet in the air between steps, the body pitched forward, the
    elbows bent and pumping"""
    out = {}
    ph = (t / period + phase) % 1.0
    for k, off in (('l', 0.0), ('r', 0.5)):
        u = (ph + off) % 1.0
        if u < 0.36:
            v = u / 0.36
            out[k + 'fz'] = stride * (0.42 - 0.9 * v)
            out[k + 'fy'] = 0.0
            out[k + 'ft'] = 0.5 * smooth(max((v - 0.5) / 0.5, 0.0))
        else:
            v = (u - 0.36) / 0.64
            out[k + 'fz'] = stride * (-0.48 + 0.9 * smooth(v))
            out[k + 'fy'] = lift * math.sin(math.pi * min(v * 1.15, 1.0)) ** 0.7 + 4
            out[k + 'ft'] = 0.5 * (1 - v)
        c = math.cos(math.tau * (ph + off))
        out[k + 'hz'] = 0.12 + 0.5 * c
        out[k + 'hx'] = 0.22
        out[k + 'hy'] = 0.55 - 0.18 * c
    air = math.sin(2 * math.tau * ph - 0.6)
    out['y'] = -hop * max(air, 0.0)
    out['bob'] = 7.0 * max(-air, 0.0)
    out['sq'] = 0.05 * max(-air, 0.0) - 0.04 * max(air, 0.0)
    out['pitch'] = 0.20
    out['head_pitch'] = -0.14
    out['twist'] = 0.26 * math.cos(math.tau * ph)
    out['head_yaw'] = -0.2 * math.cos(math.tau * ph)
    out['tail'] = 0.3 * math.cos(math.tau * ph)
    out['tail_lift'] = 0.25
    out['ear'] = 0.25
    return out


def idle(t, seed=0.0):
    """standing and alive at t: breathing, a slow weight shift, the tail drifting"""
    b = math.sin(t * 2.3 + seed)
    return dict(sq=0.014 * b, bob=1.5 * (1 - b), sway=4.0 * math.sin(t * 0.7 + seed), lean=0.02 * math.sin(t * 0.7 + seed),
                head_roll=0.03 * math.sin(t * 0.9 + seed * 2), tail=0.25 * math.sin(t * 1.6 + seed),
                lhz=0.04 + 0.03 * b, rhz=0.04 - 0.03 * b)


def wave(u, side='r'):
    """a wave with one arm, u seconds into it (about 1.6 s): the hand goes up beside the head and rocks"""
    k = smooth(min(u / 0.3, 1.0)) * (1 - smooth(max((u - 1.3) / 0.3, 0.0)))
    rock = math.sin(u * 13.0) * k
    return {side + 'hx': lerp(0.26, 0.98 + 0.14 * rock, k), side + 'hy': lerp(0.94, -0.42 + 0.1 * abs(rock), k),
            side + 'hz': lerp(0.04, 0.3, k), 'head_roll': (0.10 if side == 'r' else -0.10) * k, 'smile': 0.5 + 0.5 * k,
            'lean': (-0.05 if side == 'r' else 0.05) * k}


# ---------------------------------------------------------------- checks
def check():
    """self-tests: IK keeps its lengths and bends toward the hint; a hull seen end on is still a shape; a point on
    a head's front faces the viewer and its back does not; a walk's feet stay on the ground half the time and the
    two sides mirror each other half a cycle apart; a design with every part solves and draws at every turn"""
    probs = []
    mid, end = ik3((0, 0, 0), (0, 50, 10), 30, 30, (0, 0, 1))
    if abs(np.linalg.norm(mid) - 30) > 1e-6 or abs(np.linalg.norm(end - mid) - 30) > 1e-3 or mid[2] <= 0:
        probs.append('ik3: a length changed or the joint bends away from its hint')
    h = hull([(0, 0, 10), (0, 0, 8), (0.0, 0.0, 6)])
    if not np.isfinite(h.pts).all() or len(h.pts) < 12:
        probs.append('hull: a chain seen end on is not a whole shape')
    b = Blob((0, 0, 0), rot_y(0.0), (90, 80, 85))
    if b.facing(0, 0) < 0.99 or b.facing(180, 0) > -0.99 or abs(b.facing(90, 0)) > 1e-6:
        probs.append('blob: facing is wrong')
    if abs(Blob((0, 0, 0), rot_y(math.pi / 2), (90, 80, 40)).outline().pts[:, 0].max() - 40) > 0.5:
        probs.append('blob: a head turned side on does not show its depth as its width')
    on = sum(walk(i / 100 * 0.9)['lfy'] == 0.0 for i in range(100))
    if not 45 <= on <= 55:
        probs.append('walk: a foot is not on the ground half the cycle')
    a, c = walk(0.2), walk(0.2 + 0.45)
    if abs(a['lfz'] - c['rfz']) > 1e-6 or abs(a['lhz'] - c['rhz']) > 1e-6:
        probs.append('walk: the two sides are not half a cycle apart')
    full = dict(name='t', cols={}, ears=dict(kind='long', lon=30, lat=55, length=60, r=14),
                tail=dict(length=80, r=[10, 14, 10], tip=1), hair=dict(lat=85, length=20, r=8),
                snout=dict(up=-10, fwd=50, radii=(30, 24, 34)), nose=(20, 8, 6), belly=(-10, 30, 30),
                spikes=dict(r=8, col='accent'),
                extras=[dict(kind='ball', on='head', at=(0, -90, 0), r=12, col='accent', soft=4.0),
                        dict(kind='chain', on='neck', pts=[(0, 0, 30), (10, 30, 34)], r=[8, 7], col='accent', soft=4.0)])
    pal = {k: (0.5, 0.5, 0.5, 1.0) for k in ('body', 'shade', 'shadow', 'paper', 'pupil', 'mouth', 'tongue', 'cheek',
                                             'accent', 'accent_dark', 'belly', 'bone', 'lattice')}
    try:
        for turn in range(0, 360, 45):
            pp = Puppet(full, lambda t, turn=turn: dict(walk(t), turn=turn), 300, 400)
            rc = rig.RecordCanvas(pal)
            pp.draw(rc, 0.3, xray=True)
            if len(rc.ops) < 20:
                probs.append(f'puppet: almost nothing drawn at turn {turn}')
    except Exception as e:                                   # noqa: BLE001
        probs.append(f'puppet: a full design fails to draw ({type(e).__name__}: {e})')
    return probs


if __name__ == '__main__':
    import sys
    pr = check()
    print('\n'.join(pr) if pr else 'puppet: all checks pass')
    sys.exit(1 if pr else 0)
