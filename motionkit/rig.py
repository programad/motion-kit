"""Rig: Rive/Spine-style skeletal animation for vector mascots: bones, skinned Bezier outlines, a warp lattice,
two-bone IK, spring physics and a pose mixer, drawn through one small canvas that renders with cairo or records
vector frames for a web player.

    from motionkit import rig
    sk = rig.Skeleton([rig.Bone('root', None, 0, 0), rig.Bone('spine', 'root', 0, -60, length=60), ...])
    world = sk.solve({'spine': dict(rot=0.1), 'root': dict(x=960, y=800, sy=0.9, sx=1.1)})
    body = rig.Skin(outline, sk)                    # outline: cubic segments in the setup pose; auto weights
    cv = rig.CairoCanvas(ctx)                       # or rig.RecordCanvas() for the web player
    cv.fill(body.deform(world), 'primary')

What each piece is (and which tool it learns from):
  Skeleton / Bone   a tree of local transforms (x, y, rot, sx, sy) solved to world matrices (Spine, Rive bones)
  Skin              a closed path whose Bezier anchors AND handles follow bones by weight (Rive: bones bend vector
                    paths), so a bent spine bends the outline smoothly instead of hinging two pieces
  Warp              a lattice deformer over a box (Live2D warp deformers): head turns, bulges, breathing
  ik2               analytic two-bone IK: a hand reaches a point, an elbow bends the chosen way (Spine/Rive IK)
  Spring            damped spring physics run from t=0 at a fixed step, so a frame drawn alone is the same as in
                    a run (Spine 4.2 physics constraints): ears, antennae, tails lag and overshoot
  mix / States      blend pose dicts by weight, cross-fade between named states on a timeline (Rive state
                    machine blend states, Spine AnimationState mixing)
  Canvas            fill / stroke / clip of plain path lists; CairoCanvas draws, RecordCanvas keeps compact SVG
                    path strings for `rig.player_page()` (a live vector page with sound, like a Rive runtime)
"""
import base64
import gzip
import json
import math
import re

import numpy as np

TAU = math.tau
K = 0.5522847498                                    # cubic circle handle length


# ---------------------------------------------------------------- affine helpers (3x3, column vectors)
def mat(x=0.0, y=0.0, rot=0.0, sx=1.0, sy=1.0, shear=0.0):
    """a 3x3 affine: translate * rotate * shear * scale"""
    c, s = math.cos(rot), math.sin(rot)
    R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    H = np.array([[1, math.tan(shear), 0], [0, 1, 0], [0, 0, 1.0]])
    S = np.array([[sx, 0, 0], [0, sy, 0], [0, 0, 1.0]])
    T = np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])
    return T @ R @ H @ S


def apply(M, pts):
    """transform an (n, 2) array of points by M"""
    pts = np.asarray(pts, float)
    return pts @ M[:2, :2].T + M[:2, 2]


def lerp(a, b, k):
    """a + (b - a) * k, for numbers or arrays"""
    return a + (b - a) * k


def smooth(x):
    """smoothstep of x clamped to 0..1"""
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- paths
# A path is a list of commands: ('M', x, y) ('L', x, y) ('C', x1, y1, x2, y2, x, y) ('Z',).
# A "shape" is the same thing as an (n, 2) point array plus the command letters, so it can be deformed in bulk.

class Shape:
    """a path as letters + one point array, so skinning or warping moves every anchor and handle at once"""

    def __init__(self, cmds):
        self.ops, pts = [], []
        for c in cmds:
            self.ops.append(c[0])
            pts.extend(zip(c[1::2], c[2::2]))
        self.pts = np.array(pts, float).reshape(-1, 2)

    def with_pts(self, pts):
        """the same path letters with new points (what a deformer returns)"""
        s = Shape.__new__(Shape)
        s.ops, s.pts = self.ops, np.asarray(pts, float)
        return s

    def cmds(self):
        """the path back as a command list"""
        out, i = [], 0
        for op in self.ops:
            n = {'M': 1, 'L': 1, 'C': 3, 'Z': 0}[op]
            out.append((op, *self.pts[i:i + n].ravel()))
            i += n
        return out

    def transformed(self, M):
        """the shape moved by a 3x3 affine"""
        return self.with_pts(apply(M, self.pts))


def ellipse(cx, cy, rx, ry, rot=0.0):
    """a closed ellipse as four cubic segments"""
    c = [('M', rx, 0), ('C', rx, ry * K, rx * K, ry, 0, ry), ('C', -rx * K, ry, -rx, ry * K, -rx, 0),
         ('C', -rx, -ry * K, -rx * K, -ry, 0, -ry), ('C', rx * K, -ry, rx, -ry * K, rx, 0), ('Z',)]
    return Shape(c).transformed(mat(cx, cy, rot))


def smooth_closed(pts, tension=1.0):
    """a closed Catmull-Rom curve through pts, as cubic segments (handles at tension/6 of the chord)"""
    pts = [tuple(p) for p in pts]
    n = len(pts)
    cmds = [('M', *pts[0])]
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        k = tension / 6
        c1 = (p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k)
        c2 = (p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k)
        cmds.append(('C', *c1, *c2, *p2))
    cmds.append(('Z',))
    return Shape(cmds)


def smooth_open(pts, tension=1.0):
    """an open Catmull-Rom curve through pts"""
    pts = [tuple(p) for p in pts]
    n = len(pts)
    cmds = [('M', *pts[0])]
    for i in range(n - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, n - 1)]
        k = tension / 6
        cmds.append(('C', p1[0] + (p2[0] - p0[0]) * k, p1[1] + (p2[1] - p0[1]) * k,
                     p2[0] - (p3[0] - p1[0]) * k, p2[1] - (p3[1] - p1[1]) * k, *p2))
    return Shape(cmds)


def tube(points, widths):
    """a closed outline around a polyline with a width at each point, round at both ends (an arm, a leg, a tail)"""
    P = np.asarray(points, float)
    W = np.asarray(widths, float) / 2
    n = len(P)
    tang = np.gradient(P, axis=0)
    tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-9)
    nrm = np.stack([-tang[:, 1], tang[:, 0]], 1)
    left = P + nrm * W[:, None]
    right = P - nrm * W[:, None]
    ring = list(left)
    a0, a1 = math.atan2(nrm[-1, 1], nrm[-1, 0]), math.atan2(-nrm[-1, 1], -nrm[-1, 0])
    for j in range(1, 6):                                     # round cap at the end
        a = a0 - math.pi * j / 6
        ring.append(P[-1] + W[-1] * np.array([math.cos(a), math.sin(a)]))
    ring += list(right[::-1])
    a0 = math.atan2(-nrm[0, 1], -nrm[0, 0])
    for j in range(1, 6):
        a = a0 - math.pi * j / 6
        ring.append(P[0] + W[0] * np.array([math.cos(a), math.sin(a)]))
    return smooth_closed(ring, 0.9)


def _hull_cmds(C):
    cmds = []
    for x, y, r in C:
        cmds += ellipse(x, y, r, r).cmds()
    for (x1, y1, r1), (x2, y2, r2) in zip(C, C[1:]):
        dx, dy = x2 - x1, y2 - y1
        d = math.hypot(dx, dy)
        if d <= abs(r1 - r2) + 1e-6:
            continue
        ux, uy, k = dx / d, dy / d, (r1 - r2) / d
        h = math.sqrt(max(1 - k * k, 0.0))
        na, nb = (ux * k - uy * h, uy * k + ux * h), (ux * k + uy * h, uy * k - ux * h)
        q = [(x1 + r1 * na[0], y1 + r1 * na[1]), (x2 + r2 * na[0], y2 + r2 * na[1]),
             (x2 + r2 * nb[0], y2 + r2 * nb[1]), (x1 + r1 * nb[0], y1 + r1 * nb[1])]
        area = sum(q[i][0] * q[(i + 1) % 4][1] - q[(i + 1) % 4][0] * q[i][1] for i in range(4))
        if area < 0:                                           # the same winding as the circles, so they union
            q = q[::-1]
        cmds += [('M', *q[0]), ('L', *q[1]), ('L', *q[2]), ('L', *q[3]), ('Z',)]
    return cmds


class Hull(Shape):
    """one shape round a chain of circles: every circle plus the band between neighbours. Unlike tube() it stays
    whole when the chain is seen end on (an arm pointing at the camera). It remembers its circles through a scale
    and a move, so a recording stores three numbers a circle instead of a path."""

    def __init__(self, circles, T=(1.0, 1.0, 0.0, 0.0), _base=None):
        self.circles = np.array([(x, y, max(r, 0.01)) for x, y, r in circles], float).reshape(-1, 3)
        self.T = tuple(float(v) for v in T)
        if _base is None:
            b = Shape(_hull_cmds([tuple(c) for c in self.circles]))
            _base = (b.ops, b.pts)
        self._base = _base
        self.ops = _base[0]
        self.pts = _base[1] * np.array(self.T[:2]) + np.array(self.T[2:])

    def transformed(self, M):
        """the hull moved by a 3x3 affine; it stays a Hull when the affine only scales and moves (else it remembers which hull
        it was and how it moved, so a recording still stores its circles)"""
        if abs(M[0][1]) > 1e-12 or abs(M[1][0]) > 1e-12 or M[0][0] <= 0 or M[1][1] <= 0:
            s = Shape.transformed(self, M)
            s.of = (self, np.asarray(M, float))
            return s
        sx, sy, tx, ty = self.T
        return Hull(self.circles, (M[0][0] * sx, M[1][1] * sy, M[0][0] * tx + M[0][2], M[1][1] * ty + M[1][2]),
                    self._base)


def hull(circles):
    """one shape round a chain of circles [(x, y, r), ...] (a Hull): a limb, a tail, a body made of balls"""
    return Hull(circles)


def bezier_points(p0, p1, p2, p3, n):
    """n points along one cubic segment"""
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * t * t * p2 + t ** 3 * p3


# ---------------------------------------------------------------- bones
class Bone:
    """one bone: its parent, its setup offset (x, y) from the parent, setup rotation and length along its +x"""

    def __init__(self, name, parent, x=0.0, y=0.0, rot=0.0, length=0.0, inherit_scale=True):
        self.name, self.parent, self.x, self.y, self.rot, self.length = name, parent, x, y, rot, length
        self.inherit_scale = inherit_scale


class Skeleton:
    """bones in parent-first order; solve(pose) gives world matrices; setup() the bind pose"""

    def __init__(self, bones):
        self.bones = list(bones)
        self.by = {b.name: b for b in self.bones}
        self._setup = self.solve({})
        self.inv_setup = {n: np.linalg.inv(M) for n, M in self._setup.items()}

    def local(self, b, p):
        """a bone's local matrix: its setup offset plus the pose's offsets"""
        return mat(b.x + p.get('x', 0.0), b.y + p.get('y', 0.0), b.rot + p.get('rot', 0.0),
                   p.get('sx', 1.0), p.get('sy', 1.0), p.get('shear', 0.0))

    def solve(self, pose):
        """world matrices for a pose: {bone: dict(x, y, rot, sx, sy, shear)} offsets from the setup pose"""
        W = {}
        for b in self.bones:
            L = self.local(b, pose.get(b.name, {}))
            if b.parent is None:
                W[b.name] = L
            else:
                P = W[b.parent]
                if not b.inherit_scale:                   # keep the parent's rotation and position, drop its scale
                    a = math.atan2(P[1, 0], P[0, 0])
                    P = mat(P[0, 2], P[1, 2], a)
                W[b.name] = P @ L
        return W

    def setup(self):
        """world matrices of the setup (bind) pose"""
        return self._setup

    def head(self, W, name):
        """the world point where a bone starts"""
        return W[name][:2, 2].copy()

    def tip(self, W, name):
        """the world point where a bone ends (its length along its own x)"""
        return apply(W[name], [[self.by[name].length, 0]])[0]

    def angle(self, W, name):
        """a bone's world angle (radians)"""
        M = W[name]
        return math.atan2(M[1, 0], M[0, 0])


def auto_weights(pts, sk, bones, falloff=2.0, top=3):
    """Spine-style automatic weights: each point leans on the bones nearest to it (inverse distance to the bone
    segment, raised to falloff, best `top` kept, normalised). Returns an (n, len(bones)) array."""
    S = sk.setup()
    segs = []
    for nm in bones:
        a = sk.head(S, nm)
        b = sk.tip(S, nm) if sk.by[nm].length > 0 else a
        segs.append((a, b))
    P = np.asarray(pts, float)
    D = np.zeros((len(P), len(bones)))
    for j, (a, b) in enumerate(segs):
        ab = b - a
        L2 = max(float(ab @ ab), 1e-9)
        u = np.clip(((P - a) @ ab) / L2, 0, 1)
        q = a + u[:, None] * ab
        D[:, j] = np.linalg.norm(P - q, axis=1)
    Wt = 1.0 / np.maximum(D, 1.0) ** falloff
    if top < len(bones):
        keep = np.argsort(-Wt, axis=1)[:, :top]
        mask = np.zeros_like(Wt, bool)
        np.put_along_axis(mask, keep, True, axis=1)
        Wt = np.where(mask, Wt, 0)
    return Wt / Wt.sum(axis=1, keepdims=True)


class Skin:
    """a Shape bound to bones: every point (anchor and handle) moves by the weighted bone motion (linear blend
    skinning). weights: an (n, k) array or None for auto_weights."""

    def __init__(self, shape, sk, bones, weights=None, falloff=2.0, top=3):
        self.shape, self.sk, self.bones = shape, sk, list(bones)
        self.w = auto_weights(shape.pts, sk, self.bones, falloff, top) if weights is None else np.asarray(weights)

    def deform(self, W):
        """the shape with every point moved by its weighted bones (linear blend skinning)"""
        P = np.c_[self.shape.pts, np.ones(len(self.shape.pts))]
        out = np.zeros((len(P), 2))
        for j, nm in enumerate(self.bones):
            M = W[nm] @ self.sk.inv_setup[nm]
            out += self.w[:, j:j + 1] * (P @ M.T)[:, :2]
        return self.shape.with_pts(out)


# ---------------------------------------------------------------- warp lattice (Live2D-style)
class Warp:
    """a lattice over the box (x0, y0, x1, y1) with nx * ny control points; move the points (offsets in px) and
    every shape passed through it bends with them (bilinear within each cell, so it is smooth enough at 4x4)"""

    def __init__(self, box, nx=4, ny=4):
        self.box, self.nx, self.ny = box, nx, ny
        self.off = np.zeros((ny, nx, 2))

    def set(self, fn):
        """fn(u, v) -> (dx, dy) for each lattice point at u, v in 0..1"""
        for j in range(self.ny):
            for i in range(self.nx):
                self.off[j, i] = fn(i / (self.nx - 1), j / (self.ny - 1))
        return self

    def points(self, pts):
        """points moved by the lattice (bilinear in each cell)"""
        x0, y0, x1, y1 = self.box
        P = np.asarray(pts, float)
        u = np.clip((P[:, 0] - x0) / (x1 - x0), 0, 1) * (self.nx - 1)
        v = np.clip((P[:, 1] - y0) / (y1 - y0), 0, 1) * (self.ny - 1)
        i = np.minimum(u.astype(int), self.nx - 2)
        j = np.minimum(v.astype(int), self.ny - 2)
        fu, fv = (u - i)[:, None], (v - j)[:, None]
        o = self.off
        d = (o[j, i] * (1 - fu) * (1 - fv) + o[j, i + 1] * fu * (1 - fv) + o[j + 1, i] * (1 - fu) * fv
             + o[j + 1, i + 1] * fu * fv)
        return P + d

    def __call__(self, shape):
        return shape.with_pts(self.points(shape.pts))


# ---------------------------------------------------------------- IK
def ik2(root, target, l1, l2, bend=1.0):
    """two-bone IK: from the root point toward target with segment lengths l1, l2. bend +1 or -1 picks the elbow
    side. Returns (elbow, end) points; when the target is out of reach the arm points straight at it."""
    root, target = np.asarray(root, float), np.asarray(target, float)
    d = target - root
    dist = float(np.linalg.norm(d))
    dist_c = min(max(dist, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-3)
    base = math.atan2(d[1], d[0])
    cos_a = (l1 * l1 + dist_c * dist_c - l2 * l2) / (2 * l1 * dist_c)
    a = math.acos(min(max(cos_a, -1), 1))
    ang = base - bend * a
    elbow = root + l1 * np.array([math.cos(ang), math.sin(ang)])
    e2 = target - elbow
    end = elbow + l2 * e2 / max(np.linalg.norm(e2), 1e-9)
    return elbow, end


# ---------------------------------------------------------------- physics
class Spring:
    """a pendulum on a moving anchor, run from t=0 at a fixed step and cached, so random access is exact.
    anchor(t) -> (x, y) world point; rest(t) -> rest angle (radians, world); length in px.
    stiffness pulls the angle back to rest, damping bleeds speed, inertia is how much the anchor's acceleration
    swings it (Spine 4.2 physics: inertia, strength, damping), gravity pulls down, wind pushes sideways."""

    def __init__(self, anchor, rest, length, stiffness=90.0, damping=7.0, inertia=1.0, gravity=0.0, wind=None,
                 step=1 / 240, limit=1.2):
        self.anchor, self.rest, self.L = anchor, rest, length
        self.k, self.c, self.inertia, self.g, self.wind = stiffness, damping, inertia, gravity, wind
        self.dt, self.limit = step, limit
        self._t, self._s = [0.0], [(0.0, 0.0)]        # steps done: (offset angle from rest, angular speed)
        self._prev = None

    def _acc(self, t):
        h = self.dt
        a0, a1, a2 = (np.asarray(self.anchor(max(t + d, 0.0)), float) for d in (-h, 0, h))
        return (a2 - 2 * a1 + a0) / (h * h)

    def angle_at(self, t):
        """the spring's world angle at t (rest plus the simulated swing)"""
        n = int(t / self.dt)
        while len(self._s) <= n:
            i = len(self._s) - 1
            tt = i * self.dt
            th, om = self._s[-1]
            world = self.rest(tt) + th
            acc = self._acc(tt) * self.inertia
            dirv = np.array([math.cos(world), math.sin(world)])
            perp = np.array([-dirv[1], dirv[0]])
            force = -(acc @ perp) / self.L                       # the anchor's acceleration swings it back
            force += self.g * math.cos(world) / self.L           # gravity pulls a sideways spring down
            if self.wind:
                force += self.wind(tt) @ perp / self.L
            alpha = -self.k * th - self.c * om + force
            om += alpha * self.dt
            th += om * self.dt
            th = max(-self.limit, min(self.limit, th))
            self._s.append((th, om))
        i = min(n, len(self._s) - 1)
        th = self._s[i][0]
        if i + 1 < len(self._s):
            f = t / self.dt - n
            th = lerp(th, self._s[i + 1][0], f)
        return self.rest(t) + th


class Follow:
    """a critically damped follower of a target signal f(t) (a value that chases another with weight), run from
    t0 at a fixed step and cached. freq in Hz: higher follows tighter. zeta 1 = no overshoot, < 1 overshoots."""

    def __init__(self, f, freq=4.0, zeta=1.0, step=1 / 240, t0=0.0):
        self.f, self.w, self.z, self.dt, self.t0 = f, TAU * freq, zeta, step, t0
        x0 = np.atleast_1d(np.asarray(f(t0), float))
        self._x = [x0.copy()]
        self._v = np.zeros_like(x0)

    def at(self, t):
        """the value at t (simulated from the start at the fixed step, cached)"""
        t = max(t, self.t0)                                    # before it starts it stands where it starts
        n = int((t - self.t0) / self.dt)
        while len(self._x) <= n + 1:
            x = self._x[-1]
            tt = self.t0 + (len(self._x) - 1) * self.dt
            g = np.atleast_1d(np.asarray(self.f(tt), float))
            a = self.w * self.w * (g - x) - 2 * self.z * self.w * self._v
            self._v = self._v + a * self.dt
            self._x.append(x + self._v * self.dt)
        f = (t - self.t0) / self.dt - n
        v = self._x[n] * (1 - f) + self._x[n + 1] * f
        return v if v.size > 1 else float(v[0])


# ---------------------------------------------------------------- poses, keys, states
def keys(track, t):
    """a keyframed value: track = [(t, value, ease_name_into_this_key)], ease in 'linear', 'smooth', 'out', 'in',
    'back' (overshoot), 'elastic' and 'bouncy' (Rive's elastic ease), 'hold' (step). Values may be numbers or
    tuples."""
    if t <= track[0][0]:
        return track[0][1]
    for (t0, v0, *_), (t1, v1, *e) in zip(track, track[1:]):
        if t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-9)
            u = EASES[e[0] if e else 'smooth'](u)
            if isinstance(v0, (tuple, list)):
                return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
            return lerp(v0, v1, u)
    return track[-1][1]


def _back(u, s=1.7):
    u -= 1
    return u * u * ((s + 1) * u + s) + 1


def elastic_out(u, amplitude=1.0, period=0.4):
    """Rive's ElasticEase.easeOut (rive-runtime src/animation/elastic_ease.cpp): overshoots and rings to rest.
    amplitude < 1 softens the first swing, period is the ring length as a share of the move"""
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    s = period / 4 if amplitude < 1 else period / TAU * math.asin(1 / amplitude)
    a = amplitude
    if amplitude < 1 and u < abs(s):
        l = u / abs(s)
        a = amplitude * l + (1 - l)
    return a * 2 ** (-10 * u) * math.sin((u - s) * TAU / period) + 1


EASES = {
    'linear': lambda u: u, 'smooth': smooth, 'out': lambda u: 1 - (1 - u) ** 3, 'in': lambda u: u ** 3,
    'back': _back, 'hold': lambda u: 0.0 if u < 1 else 1.0, 'elastic': elastic_out,
    'bouncy': lambda u: elastic_out(u, 0.6, 0.5),
}


def mix(poses, weights):
    """a weighted blend of flat pose dicts ({channel: number}); channels missing from one pose count as that
    pose's default (taken from the first pose that has it)"""
    tot = sum(weights) or 1.0
    keys_ = set().union(*poses)
    out = {}
    for k in keys_:
        dflt = next(p[k] for p in poses if k in p)
        out[k] = sum(w * p.get(k, dflt) for p, w in zip(poses, weights)) / tot
    return out


class States:
    """a state machine on a timeline: plan = [(t, 'state'), ...]; each state is fn(t_local, t) -> pose dict.
    A change cross-fades over `fade` seconds (blend state) so nothing pops; the new state's clock starts at its
    own entry time, so a one-shot (jump, wave) plays from its start."""

    def __init__(self, states, plan, fade=0.3):
        self.states, self.plan, self.fade = states, sorted(plan), fade

    def at(self, t):
        """(pose, state name) at t: the current state, cross-faded from the one before during `fade`"""
        i = max([j for j, (t0, _) in enumerate(self.plan) if t0 <= t] or [0])
        return self._mixed(i, t), self.plan[i][1]

    def _mixed(self, i, t):
        """state i at t; while it fades in, what it fades from is the state before it AS IT IS THEN (which may itself
        still be fading in), so two changes close together do not jump"""
        t0, name = self.plan[i]
        cur = self.states[name](max(t - t0, 0.0), t)
        if i == 0 or t - t0 >= self.fade:
            return cur
        k = smooth((t - t0) / self.fade)
        return mix([self._mixed(i - 1, t), cur], [1 - k, k])


# ---------------------------------------------------------------- canvases
class Canvas:
    """fill / stroke / clip on Shapes or command lists, in one colour per call. Colours are brand names or
    (r, g, b[, a]) tuples 0..1; the palette maps names to tuples."""

    def __init__(self, palette=None):
        self.palette = palette or {}

    show_guides = True

    def guides(self, fn):
        """draw labels, captions or rig overlays through fn(): a cairo canvas skips them when show_guides is
        False; a recording marks them so the web player can hide them (its Guides switch, off by default)"""
        if self.show_guides:
            fn()

    def rgba(self, c, a=1.0):
        """a colour name, a tuple or ('mix', one, other, share of the other) as (r, g, b, a) with an extra alpha"""
        if isinstance(c, tuple) and c and c[0] == 'mix':
            p, q, k = self.rgba(c[1]), self.rgba(c[2]), c[3]
            c = tuple(u + (v - u) * k for u, v in zip(p, q))
        if isinstance(c, str):
            c = self.palette[c]
        c = tuple(c)
        return (*c[:3], (c[3] if len(c) > 3 else 1.0) * a)

    def soft(self, s, color, a=1.0, feather=10.0, n=None):
        """fill a shape whose edge fades out over `feather` pixels, as Rive's feathered shading does: n copies of the
        shape, from feather/2 outside its outline to feather/2 inside, each clear enough that the middle reaches a.
        A shade drawn this way inside a body (clip to it first) reads as a rounded form, not as a flat patch."""
        if feather <= 0.5:
            return self.fill(s, color, a)
        from .drawn import geom
        from .puppet import to_shape
        g = geom(s) if isinstance(s, Shape) else s
        if g.is_empty:
            return
        n = n or int(min(max(feather / 3.0, 4), 14))                   # a step of about 3 px does not show as a ring
        k = 1.0 - (1.0 - min(a, 0.98)) ** (1.0 / n)
        for i in range(n):
            d = feather * (0.5 - (i + 0.5) / n)
            ring = g.buffer(d, quad_segs=4) if abs(d) > 0.05 else g
            if not ring.is_empty:
                self.fill(to_shape(ring), color, k)


def _cmds(s):
    return s.cmds() if isinstance(s, Shape) else s


class CairoCanvas(Canvas):
    """draws straight onto a cairo context (films, review sheets)"""

    def __init__(self, ctx, palette=None):
        super().__init__(palette)
        self.ctx = ctx

    def _path(self, s):
        ctx = self.ctx
        ctx.new_path()
        for c in _cmds(s):
            if c[0] == 'M':
                ctx.move_to(*c[1:])
            elif c[0] == 'L':
                ctx.line_to(*c[1:])
            elif c[0] == 'C':
                ctx.curve_to(*c[1:])
            else:
                ctx.close_path()

    def fill(self, s, color, a=1.0, offset=None):
        """fill a shape in one colour, moved by offset (dx, dy) when given"""
        if offset:
            self.ctx.save()
            self.ctx.translate(*offset)
        self._path(s)
        self.ctx.set_source_rgba(*self.rgba(color, a))
        self.ctx.fill()
        if offset:
            self.ctx.restore()

    def stroke(self, s, color, width, a=1.0):
        """stroke a shape with round caps and joins"""
        import cairo
        self._path(s)
        self.ctx.set_source_rgba(*self.rgba(color, a))
        self.ctx.set_line_width(width)
        self.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        self.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        self.ctx.stroke()

    def gradient(self, s, kind, geom, stops):
        """fill a shape with a 'radial' (x0, y0, r0, x1, y1, r1) or 'linear' (x0, y0, x1, y1) gradient;
        stops [(offset, colour, alpha)]"""
        import cairo
        self._path(s)
        g = cairo.RadialGradient(*geom) if kind == 'radial' else cairo.LinearGradient(*geom)
        for off, c, a in stops:
            g.add_color_stop_rgba(off, *self.rgba(c, a))
        self.ctx.set_source(g)
        self.ctx.fill()

    def clip(self, s):
        """clip what follows to a shape until unclip()"""
        self.ctx.save()
        self._path(s)
        self.ctx.clip()

    def unclip(self):
        """end the last clip()"""
        self.ctx.restore()

    def text(self, s, x, y, size, color, align='c', a=1.0, bold=True):
        """a line of text (labels on review sheets and lab clips)"""
        import cairo
        ctx = self.ctx
        ctx.select_font_face('sans-serif', cairo.FONT_SLANT_NORMAL,
                             cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(size)
        w = ctx.text_extents(s).x_advance
        ctx.move_to(x - {'c': w / 2, 'l': 0, 'r': w}[align], y)
        ctx.set_source_rgba(*self.rgba(color, a))
        ctx.show_text(s)


def _tenths(row):
    """whole numbers of tenths as an SVG path writes them, with no space where none is needed: 0.4 -12.3 5 is .4-12.3 5"""
    out = ''
    for v in row:
        a, b = divmod(abs(v), 10)
        t = ('-' if v < 0 else '') + (f'{a or ""}.{b}' if b else str(a))
        out += t if not out or v < 0 else ' ' + t
    return out


def _svg(s):
    """an outline as an SVG path to a tenth of a pixel, each point told from the one before it (short, and the same text wherever the
    form stands); a hull as 'H sx sy tx ty x y r x y r ...', each circle told from the one before it: the player rebuilds it"""
    if isinstance(s, Hull):
        C = np.rint(s.circles * 10).astype(int)
        T = ' '.join(f'{v:.4g}' if abs(v) < 10 else f'{v:.1f}' for v in s.T)
        return f'H{T} ' + ' '.join(f'{v / 10:g}' for v in np.diff(C, axis=0, prepend=0).ravel().tolist())
    out, at, start = [], (0, 0), (0, 0)
    for c in _cmds(s):
        v = [int(round(q * 10)) for q in c[1:]]
        if c[0] == 'Z':
            out.append('z')
            at = start
            continue
        out.append((c[0].lower() if out else 'M') + _tenths([q - at[i % 2] for i, q in enumerate(v)]))
        at = (v[-2], v[-1])
        if c[0] == 'M':
            start = at
    return ''.join(out)


def _unsvg(t):
    """what _svg wrote, as a list of commands with every point where it is"""
    if t[:1] == 'H':
        v = [float(q) for q in t[1:].split()]
        return Hull(np.cumsum(np.array(v[4:]).reshape(-1, 3), axis=0), v[:4]).cmds()
    out, at, start = [], (0.0, 0.0), (0.0, 0.0)
    for k, a in re.findall(r'([MmlczZ])([^MmlczZ]*)', t):
        v = [float(q) for q in re.findall(r'-?(?:\d+\.?\d*|\.\d+)', a)]
        if k in 'zZ':
            out.append(('Z',))
            at = start
            continue
        v = [q + at[i % 2] for i, q in enumerate(v)]
        at = (v[-2], v[-1])
        if k in 'Mm':
            start = at
        out.append((k.upper(), *v))
    return out


class RecordCanvas(Canvas):
    """keeps each frame as a list of ops with SVG path strings, for player_page(): a live vector page.

    A drawn shape mostly moves as a whole: it turns, slides and stretches with its part. So an outline is written once,
    and a frame that only moves it says so with a matrix, shared by every shape that moves the same way (one part, one
    matrix). A path is written again only when its form really changes. That is about a fifth of the size, and the
    page keeps the paths it has built instead of building every one of them in every frame."""

    NEAR = 0.12                                              # how far a point of a moved outline may be from where it was drawn, in pixels

    def __init__(self, palette=None):
        super().__init__(palette)
        self.frames, self.ops, self.styles, self._sid = [], [], [], {}
        self.paths, self._pid = [], {}                       # every path string once; ops hold its index
        self.mats, self._M = [], []                          # this frame's matrices, as written and as numbers
        self._like, self._last, self._uses = {}, {}, {}      # outlines by their letters; the one last used at this place of the frame
        self._flat, self._held, self._same = {}, [], {}      # drawings already written, by identity; this frame's matrices, by value

    def _style(self, kind, rgba, width=0):
        key = (kind, tuple(round(v, 3) for v in rgba), round(width, 1))
        if key not in self._sid:
            self._sid[key] = len(self.styles)
            r, g, b, a = rgba
            self.styles.append([kind, f'rgba({int(r * 255)},{int(g * 255)},{int(b * 255)},{a:.3f})', round(width, 1)])
        return self._sid[key]

    def _store(self, s):
        p = _svg(s)
        if p not in self._pid:
            self._pid[p] = len(self.paths)
            self.paths.append(p)
        return self._pid[p]

    def _path(self, s):
        """an outline's place in the list of paths, and [] or [the frame's matrix that brings it here]"""
        if not isinstance(s, Shape) or isinstance(s, Hull) or not len(s.pts):
            return self._store(s), []
        if getattr(s, 'of', None):                           # the drawing knows what it moved, and how
            flat, W = s.of
            pid = self._flat.get(id(flat))
            if pid is None:
                pid = self._store(flat)
                self._flat[id(flat)] = pid
                self._held.append(flat)                      # held, so that no other shape takes its id
            A = np.vstack([np.round(W[:2, :2].T, 5), np.round(W[:2, 2], 2)])
            key = A.tobytes()
            if key not in self._same:
                self._same[key] = len(self._M)
                self._M.append(A)
                self.mats.append([float(v) for v in A.ravel()])
            self._uses[pid] = self._uses.get(pid, 0) + 1
            return pid, [self._same[key]]
        P, letters = s.pts, ''.join(s.ops)
        kin = self._like.setdefault(letters, [])
        slot = (len(self.ops), letters)
        first = self._last.get(slot)
        for b in ([first] if first else []) + [k for k in kin if k is not first]:
            pid, Q, inv = b
            if np.abs(P - Q[:, :2]).max() < 0.02:
                m = []
            else:
                m = next(([i] for i in range(len(self._M) - 1, -1, -1) if np.abs(Q @ self._M[i] - P).max() < self.NEAR), None)
                if m is None:
                    A = inv @ P
                    A = np.vstack([np.round(A[:2], 5), np.round(A[2:], 2)])
                    if np.abs(A[:2]).max() > 2.5 or np.abs(Q @ A - P).max() > self.NEAR:      # not the same form (or written too small to be blown up)
                        continue
                    m = [len(self._M)]
                    self._M.append(A)
                    self.mats.append([float(v) for v in A.ravel()])
            self._last[slot] = b
            self._uses[pid] = self._uses.get(pid, 0) + 1
            return pid, m
        Q = np.c_[P, np.ones(len(P))]
        b = (self._store(s), Q, np.linalg.pinv(Q))
        kin.insert(0, b)
        del kin[6:]                                          # the newest ones are the likely ones
        self._last[slot] = b
        self._uses[b[0]] = self._uses.get(b[0], 0) + 1
        return b[0], []

    def fill(self, s, color, a=1.0, offset=None):
        """fill a shape in one colour, moved by offset (dx, dy) when given (the path is stored once)"""
        pid, m = self._path(s)
        op = [self._style('f', self.rgba(color, a)), pid]
        self.ops.append((op + [round(offset[0], 1), round(offset[1], 1)] if offset else op) + m)

    def stroke(self, s, color, width, a=1.0):
        """stroke a shape with round caps and joins"""
        pid, m = self._path(s)
        self.ops.append([self._style('s', self.rgba(color, a), width), pid] + m)

    def gradient(self, s, kind, geom, stops):
        """a gradient fill, kept inline (its geometry changes every frame)"""
        st = []
        for off, c, a in stops:
            r, g, b, al = self.rgba(c, a)
            st.append([round(off, 3), f'rgba({int(r * 255)},{int(g * 255)},{int(b * 255)},{al:.3f})'])
        pid, m = self._path(s)
        self.ops.append(['g', pid, kind[0], [round(v, 1) for v in geom], st] + m)

    def clip(self, s):
        """clip what follows to a shape until unclip()"""
        pid, m = self._path(s)
        self.ops.append(['c', pid] + m)

    def unclip(self):
        """end the last clip()"""
        self.ops.append(['u'])

    def text(self, s, x, y, size, color, align='c', a=1.0, bold=True):
        """a line of text (labels on review sheets and lab clips)"""
        self.ops.append(['t', s, round(x, 1), round(y, 1), size, self._style('f', self.rgba(color, a)), align])

    def guides(self, fn):
        """record fn()'s drawing between guide marks, for the player's Guides switch"""
        self.ops.append(['G'])
        fn()
        self.ops.append(['E'])

    def end_frame(self):
        """close the frame being recorded and start the next"""
        self.frames.append(([['M', self.mats]] if self.mats else []) + self.ops)
        self.ops, self.mats, self._M, self._same = [], [], [], {}

    def data(self, w, h, fps, bg):
        """the recording as a dict for player_page (styles shared, frames as op lists, `keep` = the paths used often
        enough to be kept built)"""
        return dict(w=w, h=h, fps=fps, bg=bg, styles=self.styles, paths=self.paths, frames=self.frames,
                    keep=sorted(k for k, n in self._uses.items() if n > 2))


def join(parts):
    """recordings (RecordCanvas.data) of one clip's frames, a stretch each, as one recording: a slow clip is recorded by several
    processes at once"""
    out = dict(parts[0], styles=[], paths=[], frames=[], keep=[])
    sid, pid, uses = {}, {}, {}
    for d in parts:
        S = [sid.setdefault(tuple(st), len(sid)) for st in d['styles']]
        P = [pid.setdefault(p, len(pid)) for p in d['paths']]
        for fr in d['frames']:
            ops = []
            for op in fr:
                k = op[0]
                if k in ('c', 'g'):
                    op = [k, P[op[1]], *op[2:]]
                elif k == 't':
                    op = [*op[:5], S[op[5]], *op[6:]]
                elif not isinstance(k, str):
                    op = [S[k], P[op[1]], *op[2:]]
                if k in ('c', 'g') or not isinstance(k, str):
                    uses[op[1]] = uses.get(op[1], 0) + 1
                ops.append(op)
            out['frames'].append(ops)
    out['styles'], out['paths'] = [list(st) for st in sid], list(pid)
    out['keep'] = sorted(k for k, n in uses.items() if n > 2)
    return out


def play(data, n, cv, guides=False):
    """draw frame n of a recording on a cairo canvas, as the page's player does: a video made from a recording shows what
    the page shows, without working out one pose again"""
    import cairo
    built = data.setdefault('_built', {})
    rgba = lambda t: tuple(float(v) / (255.0 if i < 3 else 1.0) for i, v in enumerate(t[5:-1].split(',')))
    skip, M = False, []

    def path(i):
        if i not in built:
            built[i] = _unsvg(data['paths'][i])
        return built[i]

    def moved(i, m):
        cv.ctx.save()
        if m is not None:
            a, b, c, d, e, f = M[m]
            if abs(a * d - b * c) < 1e-9:                    # flattened to a line: nothing of it is seen
                a, b, c, d = 1e-4, 0.0, 0.0, 1e-4
            cv.ctx.transform(cairo.Matrix(a, b, c, d, e, f))
        cv._path(path(i))
        cv.ctx.restore()                                     # the outline is moved, a pen's width is not
    for op in data['frames'][n]:
        k = op[0]
        if k == 'M':
            M = op[1]
        elif k in ('G', 'E'):
            skip = k == 'G' and not guides
        elif skip:
            continue
        elif k == 'u':
            cv.ctx.restore()
        elif k == 't':
            cv.text(op[1], op[2], op[3], op[4], rgba(data['styles'][op[5]][1]), op[6])
        elif k == 'c':
            cv.ctx.save()
            moved(op[1], op[2] if len(op) > 2 else None)
            cv.ctx.clip()
        elif k == 'g':
            g = cairo.RadialGradient(*op[3]) if op[2] == 'r' else cairo.LinearGradient(*op[3])
            for off, c in op[4]:
                g.add_color_stop_rgba(off, *rgba(c))
            moved(op[1], op[5] if len(op) > 5 else None)
            cv.ctx.set_source(g)
            cv.ctx.fill()
        else:
            kind, c, w = data['styles'][k]
            m = op[2] if len(op) == 3 else op[4] if len(op) > 4 else None
            cv.ctx.save()
            if len(op) > 3:
                cv.ctx.translate(op[2], op[3])
            moved(op[1], m)
            cv.ctx.set_source_rgba(*rgba(c))
            if kind == 'f':
                cv.ctx.fill()
            else:
                cv.ctx.set_line_width(w)
                cv.ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                cv.ctx.set_line_join(cairo.LINE_JOIN_ROUND)
                cv.ctx.stroke()
            cv.ctx.restore()


def pack(data):
    """a recording (RecordCanvas.data) as the text of a JSON file about a quarter of the size: squeezed with gzip, written
    as letters so that any host serves it, and unpacked by player_page's page as it loads"""
    raw = json.dumps(data, separators=(',', ':')).encode()
    return json.dumps(dict(gz=base64.b64encode(gzip.compress(raw, 9, mtime=0)).decode()))


def pack_parts(data, cap=30 << 20):
    """pack() cut into texts of at most cap bytes, for a host with a file size cap: write the first as NAME.json and the
    others beside it as NAME.2.json, NAME.3.json...; the first says how many there are and the page joins them"""
    gz = json.loads(pack(data))['gz']
    step = max(cap - 64, 1)
    bits = [gz[i:i + step] for i in range(0, len(gz), step)] or ['']
    return [json.dumps(dict(gz=bits[0], parts=len(bits)))] + [json.dumps(dict(gz=b)) for b in bits[1:]]


def player_page(clips, title='Rig player'):
    """one HTML page that plays recorded clips live (canvas + Path2D, the sound as the clock). clips: list of
    dict(name, sub, note, data=<RecordCanvas.data()> or the URL of its JSON (plain, or packed by pack()), audio='<url or ''>', loop=True to
    repeat a silent clip, grid=[nx, ny] for a clip whose nx * ny frames are picked by the pointer's place over the
    picture: a Rive pointer-follow input)."""
    return _PLAYER.replace('__TITLE__', title).replace('__CLIPS__', json.dumps(clips, separators=(',', ':')))


_PLAYER = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="claude:search" content="A player for short animation clips: pick a clip on the left and play it; each frame is drawn live as vector paths on a canvas, with its sound. A Guides switch shows or hides captions and rig overlays. Like a Rive or Spine runtime demo for cartoon mascots.">
<style>
:root{--bg:#14151c;--fg:#f3efe6;--mut:#9a98a8;--acc:#ffc531}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif}
header{padding:14px 18px 6px}h1{font-size:18px;margin:0 0 2px}header p{margin:0;color:var(--mut)}
main{display:grid;grid-template-columns:260px 1fr;gap:14px;padding:12px 18px 24px}
@media(max-width:800px){main{grid-template-columns:1fr}section{order:-1}nav{display:grid;grid-template-columns:1fr 1fr;gap:7px}nav button{margin:0}}
nav button{display:block;width:100%;text-align:left;background:#20222c;color:var(--fg);border:1px solid #2c2f3b;
border-radius:10px;padding:9px 11px;margin:0 0 7px;cursor:pointer;font:inherit}
nav button.on{border-color:var(--acc);background:#2a2618}
nav small{display:block;color:var(--mut);font-size:12px}
canvas{width:100%;height:auto;border-radius:12px;background:#000;display:block}
.bar{display:flex;gap:10px;align-items:center;margin-top:8px}
.bar button:disabled{opacity:.4;cursor:default}.bar button{background:var(--acc);border:0;border-radius:8px;padding:7px 14px;font-weight:700;cursor:pointer}
.bar input{flex:1}#note{color:var(--mut);margin-top:8px;white-space:pre-wrap}
</style></head><body>
<header><h1>__TITLE__</h1><p>Every frame is vector paths drawn live in your browser; the sound is the clock.</p></header>
<main><nav id="list"></nav><section><canvas id="cv"></canvas>
<div class="bar"><button id="play">Play</button><input id="seek" type="range" min="0" max="1000" value="0">
<span id="time">0.0 s</span><label style="color:var(--mut);white-space:nowrap"><input id="guides" type="checkbox" style="flex:none"> Guides</label></div><div id="note"></div></section></main>
<script>
const CLIPS=__CLIPS__;
const cv=document.getElementById('cv'),cx=cv.getContext('2d');
const list=document.getElementById('list'),seek=document.getElementById('seek'),tm=document.getElementById('time');
const playB=document.getElementById('play'),note=document.getElementById('note'),guides=document.getElementById('guides');
guides.onchange=()=>{if(cur&&!playing){if(cur.grid)paint(lastN);else draw(now());}};
async function loaded(r,i,lab){                // the file as text, saying how much has come so far
  const all=+r.headers.get('Content-Length')||0,rd=r.body&&r.body.getReader();
  if(!rd)return r.text();
  const parts=[];let got=0;
  for(;;){const {done,value}=await rd.read();if(done)break;parts.push(value);got+=value.length;
    if(asked===i)note.textContent='loading '+(lab||'')+(got/1048576).toFixed(1)+(all?' of '+(all/1048576).toFixed(1):'')+' MB...';}
  return new TextDecoder().decode(await new Blob(parts).arrayBuffer());
}
async function unpack(d){                      // rig.pack(): gzip, written as letters
  if(!d.gz)return d;
  const b=Uint8Array.from(atob(d.gz),c=>c.charCodeAt(0));
  return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).json();
}
let cur=null,audio=null,playing=false,t0=0,start=0,dur=1,SC=1,asked=-1,seen=0;
const sound=new Audio();sound.preload='auto';      // the only one there is, so two clips can never be heard at once
function stop(){if(playing)t0=now();playing=false;sound.pause();playB.textContent='Play';}
sound.onended=()=>{if(audio){stop();t0=dur;}};
setInterval(()=>{if(playing&&performance.now()-seen>1500)stop();},500);      // no picture is being drawn (the page is hidden or closed): no sound either
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop();});
addEventListener('pagehide',stop);
async function pick(i){
  stop();asked=i;playB.disabled=true;             // nothing plays until the clip that was asked for is here
  const c=CLIPS[i];
  if(typeof c.data==='string'){
    note.textContent='loading...';
    try{const get=async(u,lab)=>{const r=await fetch(u);if(!r.ok)throw new Error(r.status);return JSON.parse(await loaded(r,i,lab));};
      const d=await get(c.data,'');const n=d.parts||1;   // pack_parts(): NAME.2.json... beside the first
      for(let k=2;k<=n;k++)d.gz+=(await get(c.data.replace(/\.json$/,'.'+k+'.json'),'part '+k+' of '+n+': ')).gz;
      c.data=await unpack(d);}
    catch(e){if(asked===i){playB.disabled=!cur;note.textContent='This clip did not load ('+e.message+'). Pick it again to retry.';}return;}
    if(asked!==i)return;                       // another clip was picked while this one loaded
  }
  cur=c;
  const d=cur.data;SC=Math.min(Math.max((cv.clientWidth||d.w)*(window.devicePixelRatio||1)/d.w,1),3);
  cv.width=Math.round(d.w*SC);cv.height=Math.round(d.h*SC);dur=d.frames.length/d.fps;
  stop();playB.disabled=false;audio=cur.audio?sound:null;
  if(audio)sound.src=cur.audio;else sound.removeAttribute('src');
  [...list.children].forEach((b,j)=>b.classList.toggle('on',j===i));note.textContent=cur.note||'';t0=0;
  playB.style.visibility=seek.style.visibility=tm.style.visibility=cur.grid?'hidden':'visible';
  if(cur.grid)paint(Math.floor(d.frames.length/2));else draw(0);
}
function draw(t){
  const d=cur.data;let n=Math.min(Math.floor(t*d.fps),d.frames.length-1);if(n<0)n=0;paint(n);
  seek.value=Math.round(1000*t/dur);tm.textContent=t.toFixed(1)+' s / '+dur.toFixed(1)+' s';
}
let lastN=0;
function mk(s){
  if(s[0]!=='H')return new Path2D(s);
  const a=s.slice(1).split(' ').map(Number),p=new Path2D(),sx=a[0],sy=a[1],tx=a[2],ty=a[3],n=(a.length-4)/3;
  for(let i=7;i<a.length;i++)a[i]+=a[i-3];
  for(let i=0;i<n;i++){const x=a[4+3*i],y=a[5+3*i],r=a[6+3*i];
    p.moveTo(tx+sx*(x+r),ty+sy*y);p.ellipse(tx+sx*x,ty+sy*y,sx*r,sy*r,0,0,6.283185307);p.closePath();
    if(i+1<n){const x2=a[7+3*i],y2=a[8+3*i],r2=a[9+3*i],dx=x2-x,dy=y2-y,dd=Math.hypot(dx,dy);
      if(dd>Math.abs(r-r2)+1e-6){const ux=dx/dd,uy=dy/dd,k=(r-r2)/dd,h=Math.sqrt(Math.max(1-k*k,0));
        const ax=ux*k-uy*h,ay=uy*k+ux*h,bx=ux*k+uy*h,by=uy*k-ux*h;
        let q=[[x+r*ax,y+r*ay],[x2+r2*ax,y2+r2*ay],[x2+r2*bx,y2+r2*by],[x+r*bx,y+r*by]],ar=0;
        for(let j=0;j<4;j++)ar+=q[j][0]*q[(j+1)%4][1]-q[(j+1)%4][0]*q[j][1];
        if(ar<0)q.reverse();
        p.moveTo(tx+sx*q[0][0],ty+sy*q[0][1]);for(let j=1;j<4;j++)p.lineTo(tx+sx*q[j][0],ty+sy*q[j][1]);p.closePath();}}}
  return p;
}
function paint(n){
  const d=cur.data;lastN=n;
  cx.setTransform(SC,0,0,SC,0,0);cx.fillStyle=d.bg;cx.fillRect(0,0,d.w,d.h);
  if(!d.kept){d.kept=new Map((d.keep||[]).map(k=>[k,null]));}
  let skip=false,M=[];
  const path=(i,m)=>{let P=d.kept.get(i);if(!P){P=mk(d.paths[i]);if(d.kept.has(i))d.kept.set(i,P);}
    if(m===undefined)return P;const Q=new Path2D(),a=M[m];Q.addPath(P,new DOMMatrix([a[0],a[1],a[2],a[3],a[4],a[5]]));return Q;};
  for(const op of d.frames[n]){
    if(op[0]==='M'){M=op[1];continue;}
    if(op[0]==='G'){skip=!guides.checked;continue;}
    if(op[0]==='E'){skip=false;continue;}
    if(skip)continue;
    if(op[0]==='u'){cx.restore();continue;}
    if(op[0]==='t'){const st=d.styles[op[5]];cx.fillStyle=st[1];cx.font='700 '+op[4]+'px system-ui,sans-serif';
      cx.textAlign={c:'center',l:'left',r:'right'}[op[6]];cx.fillText(op[1],op[2],op[3]);continue;}
    const P=path(op[1],op[0]==='g'?op[5]:op[0]==='c'?op[2]:op.length===3?op[2]:op[4]);
    if(op[0]==='c'){cx.save();cx.clip(P);continue;}
    if(op[0]==='g'){const g=op[3];const gr=op[2]==='r'?cx.createRadialGradient(g[0],g[1],g[2],g[3],g[4],g[5]):cx.createLinearGradient(g[0],g[1],g[2],g[3]);
      for(const s of op[4])gr.addColorStop(s[0],s[1]);cx.fillStyle=gr;cx.fill(P);continue;}
    const st=d.styles[op[0]];
    if(st[0]==='f'){cx.fillStyle=st[1];if(op.length>3){cx.save();cx.translate(op[2],op[3]);cx.fill(P);cx.restore();}else cx.fill(P);}
    else{cx.strokeStyle=st[1];cx.lineWidth=st[2];cx.lineCap='round';cx.lineJoin='round';cx.stroke(P);}
  }
}
cv.style.touchAction='none';
cv.addEventListener('pointermove',e=>{if(!cur||!cur.grid)return;const r=cv.getBoundingClientRect(),g=cur.grid;
  const i=Math.max(0,Math.min(g[0]-1,Math.floor((e.clientX-r.left)/r.width*g[0])));
  const j=Math.max(0,Math.min(g[1]-1,Math.floor((e.clientY-r.top)/r.height*g[1])));paint(j*g[0]+i);});
function now(){return playing?(audio?audio.currentTime:t0+(performance.now()-start)/1000):t0;}
function loop(){if(!playing)return;let t=now();if(t>=dur){if(cur.loop&&!audio){t0=0;start=performance.now();t=0;}else{stop();t0=t=dur;}}seen=performance.now();draw(t);
  if(playing)requestAnimationFrame(loop);}
playB.onclick=()=>{if(!cur||cur.grid)return;if(playing){stop();draw(t0);return;}
  if(t0>=dur-0.05)t0=0;playing=true;seen=performance.now();playB.textContent='Pause';
  if(audio){audio.currentTime=t0;audio.play().catch(()=>stop());}else{start=performance.now();}requestAnimationFrame(loop);};
seek.oninput=()=>{if(!cur)return;t0=seek.value/1000*dur;if(audio)audio.currentTime=t0;start=performance.now();if(!playing)draw(t0);};
CLIPS.forEach((c,i)=>{const b=document.createElement('button');b.innerHTML=c.name+'<small>'+(c.sub||'')+'</small>';
  b.onclick=()=>pick(i);list.appendChild(b);});
pick(0);
</script></body></html>
"""


# ---------------------------------------------------------------- checks
def check():
    """self-tests: a skin at the setup pose is its own shape, IK reaches a reachable point and points at an
    unreachable one, a spring read out of order equals one read in order, a follower settles on its target"""
    probs = []
    sk = Skeleton([Bone('root', None, 0, 0), Bone('a', 'root', 0, 0, rot=-math.pi / 2, length=100),
                   Bone('b', 'a', 100, 0, length=100)])
    shape = smooth_closed([(-40, 0), (40, 0), (40, -200), (-40, -200)])
    sk_ = Skin(shape, sk, ['root', 'a', 'b'])
    if np.abs(sk_.deform(sk.setup()).pts - shape.pts).max() > 1e-6:
        probs.append('skin: the setup pose moves the shape')
    bent = sk_.deform(sk.solve({'b': dict(rot=0.6)})).pts
    if bent[:, 0].max() <= shape.pts[:, 0].max() + 5:
        probs.append('skin: bending the top bone does not bend the outline')
    e, h = ik2((0, 0), (80, 60), 70, 70, 1)
    if np.hypot(h[0] - 80, h[1] - 60) > 1e-3:
        probs.append('ik2: misses a reachable target')
    if abs(np.hypot(*e) - 70) > 1e-6:
        probs.append('ik2: the upper bone changed length')
    e, h = ik2((0, 0), (500, 0), 70, 70, 1)
    if abs(h[1]) > 1.0 or h[0] < 135:
        probs.append('ik2: an unreachable target is not pointed at')
    mk = lambda: Spring(lambda t: (300 * smooth(t), 0.0), lambda t: -math.pi / 2, 50)
    s1, s2 = mk(), mk()
    seq = [s1.angle_at(i / 30) for i in range(60)]
    if abs(s2.angle_at(59 / 30) - seq[-1]) > 1e-9 or max(abs(a + math.pi / 2) for a in seq) < 0.01:
        probs.append('spring: out-of-order read differs, or it never swings')
    f = Follow(lambda t: 1.0 if t > 0.1 else 0.0, freq=5)
    if abs(f.at(2.0) - 1.0) > 1e-3:
        probs.append('follow: does not settle on its target')
    st = States({'a': lambda tl, t: {'v': 0.0}, 'b': lambda tl, t: {'v': 1.0}}, [(0, 'a'), (1, 'b')], fade=0.4)
    vs = [st.at(1 + i / 100)[0]['v'] for i in range(50)]
    if max(abs(x - y) for x, y in zip(vs, vs[1:])) > 0.06 or vs[-1] != 1.0:
        probs.append('states: a change pops instead of cross-fading')
    st = States({'a': lambda tl, t: {'v': 0.0}, 'b': lambda tl, t: {'v': 1.0}}, [(0, 'a'), (1, 'b'), (1.1, 'a')], fade=0.4)
    vs = [st.at(1 + i / 100)[0]['v'] for i in range(60)]
    if max(abs(x - y) for x, y in zip(vs, vs[1:])) > 0.06:
        probs.append('states: a change that interrupts a cross-fade jumps')
    f = Follow(lambda t: 10.0 * t, freq=3, t0=1.0)
    if f.at(-2.0) != f.at(1.0):
        probs.append('follow: it moves before it starts')
    if _PLAYER.count('new Audio(') != 1:
        probs.append('player: more than one sound can be made, so one can be left playing when another clip is picked')
    rc = RecordCanvas(dict(x=(0, 0, 0, 1)))
    egg, bent, told = ellipse(40, 20, 60, 30), smooth_closed([(0, 0), (50, -20), (90, 40), (10, 70)]), []
    for k in range(12):                                      # a recording gives back every outline where it was, and writes a moved one once
        M = mat(300 + 9.7 * k, 200 - 3.3 * k, 0.13 * k, 1.0 + 0.02 * k, 1.0 - 0.03 * k)
        told.append([egg.transformed(M), bent.transformed(M), bent.with_pts(bent.pts + np.outer(np.arange(len(bent.pts)) == 3, (2.0 * k, 0.0)))])
        rc.fill(told[-1][0], 'x')
        rc.stroke(told[-1][1], 'x', 4)
        rc.clip(told[-1][2])
        rc.unclip()
        rc.end_frame()
    d = rc.data(1280, 720, 30, 'x')
    if json.loads(gzip.decompress(base64.b64decode(json.loads(pack(d))['gz']))) != json.loads(json.dumps(d)):
        probs.append('record: what pack() writes does not unpack to the same recording')
    cut = [json.loads(t) for t in pack_parts(d, 400)]
    if len(cut) < 2 or cut[0]['parts'] != len(cut) or max(len(t) for t in pack_parts(d, 400)) > 400 \
            or json.loads(gzip.decompress(base64.b64decode(''.join(c['gz'] for c in cut)))) != json.loads(json.dumps(d)):
        probs.append('record: pack_parts() does not cut under its cap and join back to the same recording')
    half = [dict(d, frames=d['frames'][:5]), dict(d, frames=d['frames'][5:])]
    two = [[d2['paths'][op[1]] for fr in d2['frames'] for op in fr if op[0] not in ('M', 'u')] for d2 in (d, join(half))]
    if two[0] != two[1] or join(half)['keep'] != d['keep']:
        probs.append('record: a recording made in two halves is not the one made in one go')
    if len(d['paths']) != 1 + 12:
        probs.append(f'record: {len(d["paths"])} paths written for 13 forms')
    for fr, want in zip(d['frames'], told):
        Ms = fr[0][1] if fr[0][0] == 'M' else []
        for op, w in zip([o for o in fr if o[0] not in ('M', 'u')], want):
            at = np.array([v for c in _unsvg(d['paths'][op[1]]) for v in c[1:]]).reshape(-1, 2)
            if len(op) > 2:
                at = np.c_[at, np.ones(len(at))] @ np.array(Ms[op[2]]).reshape(3, 2)
            if np.abs(at - w.pts).max() > 0.25:
                probs.append(f'record: an outline comes back {np.abs(at - w.pts).max():.2f} px off')
    return probs


if __name__ == '__main__':
    import sys
    p = check()
    print('\n'.join(p) if p else 'rig: all checks pass')
    sys.exit(1 if p else 0)
