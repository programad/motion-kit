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
from shapely.geometry import Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

from .rig import Shape, ellipse, smooth_closed, tube, lerp, mat, Follow, smooth, hull  # noqa: F401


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


def soft_chain(nodes, sub=4):
    """[(point, radius)] with `sub` steps between neighbours on a smooth curve through them (a tail, a long ear)"""
    P = [np.asarray(q, float) for q, _ in nodes]
    R = [float(r) for _, r in nodes]
    n, out = len(P), []
    for i in range(n - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for j in range(sub):
            u = j / sub
            q = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u +
                       (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
            out.append((q, lerp(R[i], R[i + 1], smooth(u))))
    out.append((P[-1], R[-1]))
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

    def patch(self, lon, lat, rx, ry, n=32):
        """the area of an oval region OF the surface round (lon, lat), as seen: the part that has turned away is cut
        off along the outline, so the region slides to the edge and closes as the form turns (a face on a head)"""
        lo, la = math.radians(lon), math.radians(lat)
        nrm = _dir(lon, lat)
        t1 = np.array([math.cos(lo), 0.0, -math.sin(lo)])
        t2 = np.array([math.sin(lo) * math.sin(la), math.cos(la), math.cos(lo) * math.sin(la)])
        a = np.arange(n) * math.tau / n
        N = nrm[None, :] + np.outer(rx * np.cos(a) / self.rho, t1) + np.outer(ry * np.sin(a) / self.rho, t2)
        N /= np.linalg.norm(N, axis=1, keepdims=True)
        g = self.R[2] / self.radii                           # facing of a direction N is N . g
        gh = g / np.linalg.norm(g)
        f = N @ gh
        vis = f >= 0
        to2 = lambda D: (np.atleast_2d(D) @ self.M.T)[:, :2] + self.c[:2]
        if vis.all():
            return Polygon(to2(N)).buffer(0)
        if not vis.any():
            return Polygon()
        k0 = next(i for i in range(n) if vis[i] and not vis[i - 1])      # the visible run of the region's edge
        run = []
        i = k0
        while vis[i % n]:
            run.append(i % n)
            i += 1
        cut = lambda ia, ib: _unit(N[ia] + (N[ib] - N[ia]) * (f[ia] / (f[ia] - f[ib])))   # where the edge crosses
        enter, leave = cut(run[0], (run[0] - 1) % n), cut(run[-1], (run[-1] + 1) % n)
        e1 = _unit(nrm - gh * float(nrm @ gh))               # on the outline, toward the region's middle
        e2 = np.cross(gh, e1)
        ang = lambda D: math.atan2(float(D @ e2), float(D @ e1))
        a0, a1 = ang(leave), ang(enter)                      # back along the outline through the middle (angle 0)
        arc = [math.cos(a) * e1 + math.sin(a) * e2 for a in np.linspace(a0, a1, 14)[1:-1]]
        return Polygon(to2(np.array([enter] + [N[j] for j in run] + [leave] + arc))).buffer(0)

    def disc(self, lon, lat, rx, ry=None, du=0.0, dv=0.0, n=10):
        """an ellipse of radii rx, ry laid on the surface round (lon, lat), shifted (du, dv) pixels: a shape"""
        ry = rx if ry is None else ry
        a = np.arange(n) * math.tau / n
        return smooth_closed(self.wrap(lon, lat, np.c_[du + rx * np.cos(a), dv + ry * np.sin(a)]), 1.0)


# ---------------------------------------------------------------- forms that merge
def circles(items):
    """the area of a chain of balls [(point, radius)] seen flat: every circle and the band between neighbours"""
    cs = [Point(float(q[0]), float(q[1])).buffer(max(float(r), 0.5), quad_segs=10) for q, r in items]
    return unary_union(cs + [unary_union([a, b]).convex_hull for a, b in zip(cs, cs[1:])])


def blob_geom(blob, n=44):
    """the area of a Blob's outline"""
    A = blob.M[:2]
    vals, vecs = np.linalg.eigh(A @ A.T)
    a = np.arange(n) * math.tau / n
    P = (vecs * np.sqrt(np.maximum(vals, 1e-9))) @ np.stack([np.cos(a), np.sin(a)])
    return Polygon((P.T + blob.c[:2])).buffer(0)


def merge(geoms, join=6.0):
    """forms of one colour as ONE area: their union, with every inward corner where two forms meet filled by
    a curve of radius `join` (a head flows into its ears, an arm into the body). Vector all the way: it does not
    shimmer from frame to frame."""
    u = unary_union([g for g in geoms if not g.is_empty])
    if join > 0:
        u = u.buffer(join, quad_segs=5).buffer(-join, quad_segs=5)
    return u.simplify(0.3)


def to_shape(g):
    """an area as a rig.Shape (straight segments short enough to read as curves; holes stay holes)"""
    cmds = []
    for poly in getattr(g, 'geoms', [g]):
        if poly.is_empty or poly.geom_type != 'Polygon':
            continue
        poly = poly.simplify(0.3)                              # under a third of a pixel: not seen, half the points
        if poly.is_empty or poly.geom_type != 'Polygon':
            continue
        poly = orient(poly, -1.0)
        for ring in [poly.exterior] + list(poly.interiors):
            xy = list(ring.coords)[:-1]
            cmds += [('M', *xy[0])] + [('L', *q) for q in xy[1:]] + [('Z',)]
    return Shape(cmds)


def _wave(ctrl, deg):
    """a periodic curve through [(degrees, value)] control points, eased between them"""
    if not ctrl:
        return 1.0
    c = sorted((a % 360.0, v) for a, v in ctrl)
    c = [(c[-1][0] - 360.0, c[-1][1])] + c + [(c[0][0] + 360.0, c[0][1])]
    deg = deg % 360.0
    for (a0, v0), (a1, v1) in zip(c, c[1:]):
        if a0 <= deg <= a1:
            return lerp(v0, v1, smooth((deg - a0) / max(a1 - a0, 1e-9)))
    return c[0][1]


def head_geom(Rh, centre, radii, shape=None, n=96):
    """a head's outline as an area. Without `shape` it is the ellipsoid's outline. With shape = dict(front=[(deg,
    k)], side=[(deg, k)]) the outline is DESIGNED: k scales the radius at each angle round the head (0 = its +x
    side, 90 = down) for the front view and for the side view (drawn facing +x), and the two are blended by how
    far the head is turned, so cheek tufts, a chin or a brow ridge appear, slide and vanish as it turns."""
    if not shape:
        return blob_geom(Blob(centre, Rh, radii))
    yaw = math.atan2(Rh[0, 2], Rh[2, 2])
    w = math.sin(yaw) ** 2
    a, b, c = radii
    rx = math.sqrt((a * math.cos(yaw)) ** 2 + (c * math.sin(yaw)) ** 2)
    roll = math.atan2(-Rh[0, 1], Rh[1, 1])
    cr, sr = math.cos(roll), math.sin(roll)
    pts = []
    for i in range(n):
        deg = i * 360.0 / n
        m = lerp(_wave(shape.get('front'), deg), _wave(shape.get('side'), deg if math.sin(yaw) >= 0 else 180.0 - deg), w)
        x, y = rx * m * math.cos(math.radians(deg)), b * m * math.sin(math.radians(deg))
        pts.append((centre[0] + cr * x - sr * y, centre[1] + sr * x + cr * y))
    return Polygon(pts).buffer(0)


EAR_POINT = [(-1.0, 0.0), (-0.98, 0.3), (-0.72, 0.62), (-0.3, 0.9), (-0.05, 1.0), (0.12, 0.98), (0.45, 0.78),
             (0.8, 0.45), (0.98, 0.18), (1.0, 0.0)]


def plate(base, tip, U, outline, thin=0.42):
    """a flat designed shape standing in space (an ear, a fin, a leaf): outline points (u -1..1 across, v 0..1
    from base to tip) on the plane through base and tip with half width U (a 3D vector). Seen edge on it keeps
    `thin` of its width, so it never vanishes."""
    b, V = np.asarray(base, float)[:2], (np.asarray(tip, float) - np.asarray(base, float))[:2]
    n = np.array([-V[1], V[0]]) / max(float(np.linalg.norm(V)), 1e-6)
    wU = float(np.dot(np.asarray(U, float)[:2], n))
    full = float(np.linalg.norm(U))
    if abs(wU) < thin * full:
        wU = thin * full * (1.0 if wU >= 0 else -1.0)
    return Polygon([b + n * wU * u + V * v for u, v in outline]).buffer(0)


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
    bib=None,                    # [(x, y), ...]: a designed chest patch (fluff, a bib) on the front of the belly
    head_shape=None,             # dict(front=[(deg, k)], side=[(deg, k)]): a designed head outline (see head_geom)
    neck=20.0, head_up=62.0, head_fwd=4.0,           # chest to neck, neck to head centre (up, forward)
    head=(94.0, 84.0, 86.0),     # head radii: across, up, front to back
    face=None,                   # dict(up, fwd, radii, patch=(lat, rx, ry)): a face in front of the head (skin
                                 # under hair): a form that shows in profile plus a region of the head's surface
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
        """draw the puppet at t; mouth from lips.Lips.at(t) or None; xray shows joints. The order of the layers
        is FIXED (it never flips between frames). Forms of one colour are merged into one outline with soft
        joins; a part that can be in front or behind (an arm, the tail, a snout, a scarf) is drawn behind and
        again in front with an opacity that follows its depth, so a change of side is a short dissolve."""
        J, p = self.solve(t)
        d, S = self.d, self.S
        M3 = self._screen(p)
        col = self.col
        sh_of = lambda c: self._shade_of(cv, c)
        out = lambda g: (g if isinstance(g, Shape) else to_shape(g)).transformed(M3)
        front = lambda dz, band=16.0: smooth(min(max(dz / band + 0.5, 0.0), 1.0))

        def paint(g, colour, a=1.0, lift=0.0):
            """fill a form; with lift, one shade band along its lower edge. Returns its screen shape."""
            if g.is_empty or a <= 0.01:
                return None
            shp = out(g)
            shade = sh_of(colour)
            if lift and shade != colour and a > 0.99:
                cv.fill(shp, shade)
                cv.clip(shp)
                cv.fill(shp, colour, 1.0, (0.0, -lift * S))
                cv.unclip()
            else:
                cv.fill(shp, colour, a)
            return shp

        def contact(g, onto, a, dx=3.0, dy=7.0):
            """the soft shade a form in front leaves on the forms behind it"""
            if a <= 0.004 or g.is_empty:
                return
            shp = out(g)
            for o in onto:
                if o is not None:
                    cv.clip(o)
                    cv.fill(shp, 'shadow', a, (dx * S, dy * S))
                    cv.unclip()

        def buckets(items):
            """[(colour, geom)] -> [(colour, merged geom)] in order of first appearance"""
            order, by = [], {}
            for c, g in items:
                if c not in by:
                    by[c] = []
                    order.append(c)
                by[c].append(g)
            return [(c, merge(by[c], 3.0)) for c in order]

        lift_y = max(0.0, -p['y'])
        g_ = 1 / (1 + lift_y / 160)
        feet_x = [J['ankl'][0], J['ankr'][0]]
        gx = self.X + (p['x'] + (min(feet_x) + max(feet_x)) / 2 * 0.5) * S
        gw = (max(d['torso']) * 0.9 + (max(feet_x) - min(feet_x)) * 0.3 + 26) * S * g_
        cv.fill(ellipse(gx, self.Y + 2 * S, gw, 12 * S * g_), 'shadow', 0.10 * g_ + 0.03)

        C = col('body')
        tz, hz = float(J['belly'][2]), float(J['head'][2])
        under, core, over = [], [], []                       # body level: (colour, geom) / geoms / (colour, geom, alpha)
        put = lambda c, g: core.append(g) if c == C else under.append((c, g))

        # ---------------- gather the body level
        tr = d['torso']
        ts = [(J['pelvis'], tr[0]), (J['belly'], tr[1]), (J['chest'], tr[2])]
        g_torso = circles(ts if not d['split_hips'] else ts[1:])
        core.append(g_torso)
        legs = []
        for k in 'lr':
            pts = hose(J['hip' + k], J['knee' + k], J['ank' + k], *d['leg_r'])
            Rf = J['Rt'] @ rot_x(p[k + 'ft'])
            fb = Blob(J['ank' + k] + Rf @ np.array([0, 0, d['foot_fwd']]), Rf, d['foot'])
            legs.append((circles(pts[:5]), circles(pts[4:]), blob_geom(fb)))
        for th, shin, foot in legs:
            put(col('leg'), shin)
        for th, shin, foot in legs:
            put(col('foot'), foot)
        if d['split_hips']:
            put(col('hips'), circles(ts[:1]))
        for th, shin, foot in legs:
            put(col('thigh'), th)
        g_tail = tail_nodes = None
        if d['tail']:
            tl = d['tail']
            n = len(tl['r'])
            tail_nodes = [(J[f'tail{k}'], tl['r'][k]) for k in range(n)]
            fine = soft_chain(tail_nodes, 4)
            g_tail = circles(fine)
            put(col('tail'), g_tail)
            k_tail = front(float(np.mean([q[2] for q, _ in tail_nodes[1:]])) - tz)
        spikes = []                                          # (geom, level 'body' | 'head' | 'tail', depth)
        if d['spikes']:
            sp = d['spikes']
            hb0 = Blob(J['head'], J['Rh'], d['head'])
            spots = [(J['pelvis'] + J['Rb'] @ np.array([0, -tr[0] * 0.25, -tr[0]]), J['Rb'], 'body'),
                     (J['belly'] + J['Rb'] @ np.array([0, -6, -tr[1] - d['belly_fwd']]), J['Rb'], 'body'),
                     (J['chest'] + J['Rc'] @ np.array([0, -8, -tr[2]]), J['Rc'], 'body')]
            spots += [(hb0.at(180, la), J['Rh'] @ rot_x(math.radians(-la)), 'head') for la in sp.get('lats', (10, 45, 78))]
            for q, R, lv in spots:
                up_, back_ = R @ np.array([0, -1.0, 0]), R @ np.array([0, 0, -1.0])
                tri = [q + up_ * sp['r'] * 0.9 - back_ * 3, q + back_ * sp['r'] * 1.5, q - up_ * sp['r'] * 0.9 - back_ * 3]
                spikes.append((Polygon([v[:2] for v in tri]).buffer(0).buffer(3.5, quad_segs=3), lv, q[2]))
            for g, lv, z in spikes:
                if lv == 'body':
                    under.append((sp['col'], g))
        arms = []
        for k in 'lr':
            ar = d['arm_r']
            root = lerp(J['sh' + k], J['chest'], 0.35)        # the arm starts inside the shoulder
            pts = [(root, ar[0])] + hose(J['sh' + k], J['el' + k], J['hand' + k], *ar)
            g_up, g_lo = circles(pts[:6]), circles(pts[5:-1])
            g_hand = circles([(pts[-1][0], ar[2] * 1.12)])
            az = (J['el' + k][2] + 2 * J['hand' + k][2]) / 3
            arms.append((g_up, g_lo, g_hand, az))
            for c, g in ((col('sleeve'), g_up), (col('arm'), g_lo), (col('hand'), g_hand)):
                put(c, g)
        head_x = []                                          # head level extras: (colour, geom, depth, entry)
        for i, e in enumerate(d['extras']):
            if e['kind'] == 'chain':
                pts = [(J[f'x{i}_{k}'], e['r'][k]) for k in range(len(e['pts']))]
                g, z = circles(pts), float(np.mean([q[2] for q, _ in pts]))
            elif e['kind'] == 'ball':
                g, z = circles([(J[f'x{i}'], e['r'])]), float(J[f'x{i}'][2])
            else:
                R = dict(head=J['Rh'], chest=J['Rc'], pelvis=J['Rb'], neck=J['Rc'])[e['on']]
                bl = Blob(J[f'x{i}'], R, e['radii'])
                g, z = blob_geom(bl), float(bl.c[2])
            if e['on'] == 'head':
                head_x.append((e['col'], g, z + e.get('z', 0.0), e))
            else:
                under.append((e['col'], g))
                over.append((e['col'], g, front(z + e.get('z', 0.0) - tz), e.get('lift', 4)))

        # ---------------- paint the body level
        for c, g in buckets(under):
            paint(g, c, 1.0, 4)
        g_core = merge(core, d.get('join', 9.0))
        core_shape = paint(g_core, C, 1.0, 10)
        torso_shape = out(g_torso)
        if d['tail']:
            tl = d['tail']
            extra = False
            if tl.get('tip'):
                paint(circles(fine[-(4 * tl['tip'] + 1):]), col('tail_tip'))
                extra = True
            if tl.get('spikes'):
                r, c = tl['spikes']
                for (q, rr), (q2, _) in zip(tail_nodes[1:-1], tail_nodes[2:]):
                    along = _unit((q2 - q)[:2])
                    nrm = np.array([along[1], -along[0]]) * (1 if along[0] <= 0 else -1)
                    if nrm[1] > 0:
                        nrm = -nrm
                    b = q[:2] + nrm * rr * 0.8
                    paint(Polygon([b - along * r * 0.9, b + nrm * r * 1.5, b + along * r * 0.9]).buffer(0).buffer(3.0, quad_segs=3), c)
                extra = True
            if extra and k_tail < 0.99:                      # the body covers the tail's markings again
                cv.fill(torso_shape, C, 1.0 - k_tail)
        cv.clip(torso_shape)
        if d['belly'] and Blob(J['belly'], J['Rb'], (tr[1],) * 3).facing(0, d['belly'][0]) > 0.05:
            bb = Blob(J['belly'], J['Rb'], (tr[1],) * 3)
            cv.fill(out(bb.disc(0, d['belly'][0], d['belly'][1], d['belly'][2])), col('belly'))
        if d['bib']:
            fz_b = float(J['Rb'][2, 2])
            if fz_b > 0.15:
                o3 = J['belly'] + J['Rb'] @ np.array([0, 0, tr[1] * 0.9])
                pts2 = [(o3 + J['Rb'] @ np.array([x, y, -abs(x) * 0.35]))[:2] for x, y in d['bib']]
                bib = Polygon(pts2).buffer(0)
                bib = bib.buffer(-2.0).buffer(4.0, quad_segs=3).buffer(-2.0)
                paint(bib, col('belly'), smooth(min(max((fz_b - 0.15) * 5, 0.0), 1.0)))
        cv.unclip()
        for g, lv, z in spikes:
            if lv == 'body':
                paint(g, d['spikes']['col'], front(z - tz - 0.7 * tr[1]))   # over the back only seen from behind
        for c, g, a, lf in over:
            paint(g, c, a, lf)

        # ---------------- gather and paint the head level
        hb = Blob(J['head'], J['Rh'], d['head'])
        Hc = col('head')
        fz = float(J['Rh'][2, 2])                             # > 0 when the face looks toward the viewer
        host = hb
        if d['face']:
            f = d['face']
            host = Blob(J['head'] + J['Rh'] @ np.array([0, -f['up'], f['fwd']]), J['Rh'], f['radii'])
        snout = None
        if d['snout']:
            sn = d['snout']
            snout = Blob(host.c + J['Rh'] @ np.array([0, -sn['up'], sn['fwd']]), J['Rh'], sn['radii'])
        hunder, hcore = [], [head_geom(J['Rh'], J['head'], d['head'], d['head_shape'])]
        hput = lambda c, g: hcore.append(g) if c == Hc else hunder.append((c, g))
        ear_in = []
        if d['ears']:
            e = d['ears']
            for sd in (-1, 1):
                b, mid, tip = J[f'ear_base{sd}'], J[f'ear_mid{sd}'], J[f'ear_tip{sd}']
                back = b + _unit(J['head'] - b) * e['r'] * 0.9
                if e['kind'] == 'point':
                    lo_ = math.radians(sd * e['lon'])
                    U = J['Rh'] @ np.array([math.cos(lo_), 0.0, -math.sin(lo_)]) * e['r']
                    hput(col('ear'), plate(back, tip, U, EAR_POINT))
                    ear_in.append(plate(lerp(back, tip, 0.22), lerp(back, tip, 0.86), U * e.get('inner', 0.5), EAR_POINT))
                elif e['kind'] == 'round':
                    hput(col('ear'), circles([(back, e['r'] * 0.8), (tip, e['r'])]))
                    ear_in.append(circles([(tip + J['Rh'][:, 2] * 3, e['r'] * e.get('inner', 0.55))]))
                else:
                    rs = e.get('rs', (0.8, 1.0, 0.7))
                    hput(col('ear'), circles([(back, e['r'] * rs[0]), (b, e['r'] * rs[0]), (mid, e['r'] * rs[1]),
                                              (tip, e['r'] * rs[2])]))
                    k_in = e.get('inner', 0.5)
                    ear_in.append(circles([(lerp(b, mid, 0.5), e['r'] * rs[0] * k_in), (mid, e['r'] * rs[1] * k_in),
                                           (lerp(mid, tip, 0.75), e['r'] * rs[2] * k_in)]))
        if d['hair']:
            h = d['hair']
            for k in range(h.get('n', 3)):
                a, b = J[f'hair_base{k}'], J[f'hair{k}']
                hput(col('hair'), circles([(a, h['r']), (lerp(a, b, 0.5), h['r'] * 0.9), (b, h['r'] * 0.55)]))
        if d['face']:
            hunder.append((col('face'), blob_geom(host)))
        if snout is not None:
            hput(col('snout'), blob_geom(snout))
        beak = None
        if d['beak']:
            bk = d['beak']
            m_, _ = self._mouth_params(p, mouth)
            drop = (m_['open'] * 0.5 + m_['round'] * 0.12)
            ctr = host.c + J['Rh'] @ np.array([0, -bk['up'], bk['fwd']])
            top = Blob(ctr, J['Rh'], bk['radii'])
            Rl = J['Rh'] @ rot_x(drop)
            low = Blob(ctr + J['Rh'] @ np.array([0, bk['radii'][1] * 0.35, -bk['radii'][2] * 0.2]) +
                       Rl @ np.array([0, bk['radii'][1] * 0.25, bk['radii'][2] * 0.12]), Rl,
                       np.array(bk['radii']) * (0.82, 0.6, 0.86))
            beak = (blob_geom(top), blob_geom(low), drop, front(ctr[2] - hz + 0.45 * bk['fwd'], 0.5 * bk['fwd']))
            hunder += [(col('beak_low'), beak[1]), (col('beak'), beak[0])]
        for g, lv, z in spikes:
            if lv == 'head':
                hunder.append((d['spikes']['col'], g))
        for c, g, z, e in head_x:
            hput(c, g)
        g_head = merge(hcore, d.get('head_join', 6.0))
        contact(g_head, [core_shape] + [None], 0.12, 0, 9)
        for c, g in buckets(hunder):
            paint(g, c)
        head_shape = paint(g_head, Hc, 1.0, 10)
        for g in ear_in:
            if fz > 0.2 and d['ears'].get('inner', 0.5):
                paint(g, col('ear_in'), min(1.0, (fz - 0.2) * 4))
        host_shape = head_shape
        if d['face']:
            f = d['face']                                    # the face is a region OF the head: it turns away by
            lat0, prx, pry = f.get('patch', (0.0, f['radii'][0], f['radii'][1]))   # closing against the edge
            slide_f = -f.get('slide', 32.0) * float(J['Rh'][0, 2])   # it turns a little slower than the head
            paint(hb.patch(slide_f, lat0, prx, pry).intersection(g_head), col('face'))
            host_shape = out(blob_geom(host))
            if fz > -0.3:
                self._face(cv, t, p, host, host_shape, out, snout is None, mouth)
        elif head_shape is not None:
            self._face(cv, t, p, host, head_shape, out, snout is None, mouth)
        if snout is not None:
            sn = d['snout']
            ks = front(snout.c[2] - hz + 0.3 * sn['fwd'], 0.5 * sn['fwd'])
            g_sn = blob_geom(snout)
            contact(g_sn, [host_shape], 0.10 * ks, 0, 6)
            sshape = paint(g_sn, col('snout'), ks)
            if ks > 0.5 and sshape is not None:
                if d['nose'] and fz > -0.35:                  # a ball on the tip, so a profile shows it too
                    la, rx_, ry_ = d['nose']
                    paint(blob_geom(Blob(snout.at(0, la, -ry_ * 0.35), J['Rh'], (rx_, ry_, rx_))), col('nose'))
                self._mouth(cv, p, snout, sshape, out, mouth)
        if beak is not None:
            if beak[2] > 0.03:
                paint(beak[1], col('beak_low'), beak[3])
            paint(beak[0], col('beak'), beak[3])
        for g, lv, z in spikes:
            if lv == 'head':
                paint(g, d['spikes']['col'], front(z - hz - 0.6 * d['head'][2]))
        for c, g, z, e in head_x:
            if c != Hc:
                paint(g, c, front(z - hz), e.get('lift', 4))

        # ---------------- arms that are in front
        for g_up, g_lo, g_hand, az in arms:
            k = front(az - tz - 20)                           # decided at rest: beside the body, not over it
            whole = unary_union([g_up, g_lo, g_hand])
            contact(whole, [core_shape, head_shape], 0.13 * k)
            for c, g in ((col('sleeve'), g_up), (col('arm'), g_lo), (col('hand'), g_hand)):
                paint(g, c, k if c == C else front(az - tz + 22))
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
