"""One hand as one rig: a palm, a knuckle line, four jointed fingers and an opposing thumb, posed in 3D and drawn
from the same camera as the person. A grip is solved, not drawn: the palm is put against the thing, and each finger
closes joint by joint until it touches the thing (or the palm), as a real hand does.

    from motionkit import hands as HD
    h = HD.Hand(W, d, t, side=1, length=B['hand'])        # wrist point, the hand's direction, the thumb's side
    obj = HD.Cylinder(base, axis, r, height)               # or Box, Capsule, Arc, Union
    h.place_wrap(obj)                                      # or HD.grip(...) for the named grips
    HD.render(ctx, cam, h, occluders=[obj, sleeve], col=skin)
    HD.problems(h, obj)                                    # palm, knuckles and fingers agree; nothing goes through

Why (owner, 13 Dec, the coffee shot: "His hand looks pointing for top and diagonal, and his fingers are totally
horizontal. So her hand orientation is not matching the fingers orientation", then "We need to deep dive into the
human kit to holding objects"): the old grip drew a flat 2D mitten from the forearm, then drew finger rings round
the mug on their own, so palm, knuckles and fingers were three separate guesses. Here they are one chain: the
fingers start on the palm's knuckle line and bend only toward the palm, so they cannot disagree with it.

Proportions (in hand lengths, wrist crease to the middle fingertip) and joint ranges come from adult hand
anthropometry: palm 0.47; fingers past the knuckle index 0.43, middle 0.53, ring 0.49, little 0.39; phalanges
about 0.47 : 0.29 : 0.24 of a finger; knuckles bend 0..90 degrees, the middle joints 0..105, the end joints 0..80;
the thumb sits on the palm's side near the wrist and turns to face the fingers (opposition).

Drawing: the hand and what it holds are traced as distance fields, so what covers what is exact (a finger behind a
mug is hidden by it; a sleeve covers the wrist). Flat art: the hand is one mass of one skin colour, with no outline;
fingers lying side by side or over the palm are told apart by a hairline one step darker. An outlined brand gets
its ink round the hand's silhouette instead.
"""
import functools
import math
import numpy as np
import cairo
from . import core as C
from . import look

# -------------------------------------------------------------------------------------------------- proportions
PALM = 0.47                         # wrist crease to the middle knuckle
# name: (across the palm toward the thumb, along the hand at the knuckle, length past the knuckle, radius)
FINGERS = {
    'index':  (0.160, 0.455, 0.43, 0.055),
    'middle': (0.053, 0.470, 0.53, 0.056),
    'ring':   (-0.053, 0.452, 0.49, 0.053),
    'little': (-0.152, 0.410, 0.39, 0.047),
}
ORDER = ('index', 'middle', 'ring', 'little')
SPLAY = {'index': 5.0, 'middle': 0.0, 'ring': -5.0, 'little': -11.0}   # degrees, fanned about the palm's normal
PHAL = (0.47, 0.29, 0.24)          # proximal, middle and distal phalanx, as shares of the finger
TAPER = (1.0, 0.92, 0.84)          # radius of each phalanx, as a share of the finger's own
LIMITS = ((-15, 90), (0, 105), (0, 80))      # knuckle, middle joint, end joint (degrees; + bends toward the palm)
THUMB = dict(base=(0.07, 0.13, 0.03), segs=(0.18, 0.15, 0.125), radius=(0.082, 0.066, 0.059))
THUMB_LIMITS = dict(abd=(-20, 80), rad=(0, 90), f1=(-10, 60), f2=(-15, 80))
PALM_BOX = dict(d0=0.03, d1=0.47, half_t=0.19, half_n=0.06, round=0.05)
WRIST_LIMITS = dict(flex=75, ext=65, radial=25, ulnar=40)    # how far a wrist bends each way (degrees)

POSES = {   # finger angles (knuckle, middle, end) and the thumb (palmar abduction, radial angle, two bends)
    'relaxed': dict(f=dict(index=(12, 18, 8), middle=(16, 22, 10), ring=(20, 26, 12), little=(24, 30, 14)),
                    thumb=(28, 38, 8, 10)),
    'open':    dict(f={n: (0, 0, 0) for n in ORDER}, thumb=(15, 55, 0, 0)),
    'fist':    dict(f={n: (88, 100, 60) for n in ORDER}, thumb=(55, 20, 35, 40)),
    'point':   dict(f=dict(index=(0, 0, 0), middle=(88, 100, 60), ring=(88, 100, 60), little=(88, 100, 60)),
                    thumb=(55, 20, 35, 40)),
}


def _n(v):
    v = np.asarray(v, float)
    l = float(np.linalg.norm(v))
    return v / l if l > 1e-12 else v


def _cross(a, b):
    """the cross product of two vectors of three (numpy's own takes twenty times as long for one pair, and a plan asks
    for hundreds of thousands)"""
    a0, a1, a2 = map(float, a)
    b0, b1, b2 = map(float, b)
    return np.array((a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0))


def _ortho(v, a):
    """v with its part along unit a removed, unit length"""
    v = np.asarray(v, float)
    return _n(v - np.dot(v, a) * a)


def _rot(v, axis, deg):
    """v turned about a unit axis by deg degrees (right hand rule)"""
    a = _n(axis)
    th = math.radians(deg)
    return v * math.cos(th) + _cross(a, v) * math.sin(th) + a * np.dot(a, v) * (1 - math.cos(th))


# -------------------------------------------------------------------------------------------------- shapes (SDFs)
def _length(q):
    """the length of each row of q (N x 3); np.linalg.norm does the same at three times the price"""
    return np.sqrt(q[:, 0] * q[:, 0] + q[:, 1] * q[:, 1] + q[:, 2] * q[:, 2])


def _seg_dist(P, a, b):
    """distance from points P (N x 3) to the segment a-b"""
    ab = b - a
    q = P - a
    t = np.minimum(np.maximum((q @ ab) / max(float(ab @ ab), 1e-12), 0.0), 1.0)
    return _length(q - t[:, None] * ab)


def _segs_dist(P, A, B):
    """distance from points P (N x 3) to each of the M segments A-B (M x 3 each): N x M. One product for them all: a
    hand is fifteen bars and a mug's handle twelve, and one call for each bar was most of the time a held thing took"""
    AB = B - A
    L2 = np.maximum((AB * AB).sum(1), 1e-12)
    o = A.mean(axis=0)                                # near the bars, so nothing is lost to rounding
    P, A = P - o, A - o
    h = P @ AB.T - (A * AB).sum(1)
    t = np.minimum(np.maximum(h / L2, 0.0), 1.0)
    d2 = (P * P).sum(1)[:, None] - 2 * (P @ A.T) + (A * A).sum(1) + t * (t * L2 - 2 * h)
    return np.sqrt(np.maximum(d2, 0.0))


class Capsule:
    """a round-ended bar from a to b, radius r (a pen, a bar, one phalanx)"""

    def __init__(self, a, b, r):
        self.a, self.b, self.r = np.asarray(a, float), np.asarray(b, float), float(r)

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface: negative inside"""
        return _seg_dist(P, self.a, self.b) - self.r

    def key(self, hd):
        """the shape as a key in a hand's own frame, in hand lengths (Hand._remembered)"""
        return 'capsule', hd._own(self.a), hd._own(self.b), round(self.r / hd.L, 5)

    def pts(self):
        """points spread over the shape (for bounds and contact tests)"""
        return [self.a, self.b], self.r


class Cylinder:
    """an upright can, mug or bottle: base centre, unit axis (from the base toward the top), radius, height"""

    def __init__(self, base, axis, r, h):
        self.base, self.axis, self.r, self.h = np.asarray(base, float), _n(axis), float(r), float(h)

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface: negative inside"""
        q = P - self.base
        y = q @ self.axis
        rad = _length(q - y[:, None] * self.axis)
        dx = rad - self.r
        dy = np.abs(y - self.h / 2) - self.h / 2
        return np.minimum(np.maximum(dx, dy), 0.0) + np.hypot(np.maximum(dx, 0), np.maximum(dy, 0))

    def key(self, hd):
        """the shape as a key in a hand's own frame, in hand lengths (Hand._remembered)"""
        return 'cylinder', hd._own(self.base), hd._own(self.base + self.axis * self.h), round(self.r / hd.L, 5)

    def pts(self):
        """points spread over the shape (for bounds and contact tests)"""
        return [self.base, self.base + self.axis * self.h], self.r


class Box:
    """a box with rounded edges (a phone): centre, three unit axes, half sizes, edge radius"""

    def __init__(self, c, axes, half, round_=0.0):
        self.c = np.asarray(c, float)
        self.ax = [np.asarray(a, float) for a in axes]
        self.half = np.asarray(half, float)
        self.round = float(round_)

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface: negative inside"""
        d = np.abs((P - self.c) @ np.array(self.ax).T) - (self.half - self.round)
        return _length(np.maximum(d, 0)) + np.minimum(d.max(axis=1), 0) - self.round

    def key(self, hd):
        """the shape as a key in a hand's own frame, in hand lengths (Hand._remembered)"""
        return ('box', hd._own(self.c), tuple(hd._own(self.c + a * hd.L) for a in self.ax),
                tuple(round(float(q) / hd.L, 5) for q in self.half), round(self.round / hd.L, 5))

    def pts(self):
        """points spread over the shape (for bounds and contact tests)"""
        out = []
        for i in (-1, 1):
            for j in (-1, 1):
                for k in (-1, 1):
                    out.append(self.c + self.ax[0] * self.half[0] * i + self.ax[1] * self.half[1] * j + self.ax[2] * self.half[2] * k)
        return out, 0.0


class Arc:
    """a bent bar along 3D points (a mug's handle), radius r"""

    def __init__(self, pts, r):
        self.p = [np.asarray(q, float) for q in pts]
        self.r = float(r)

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface: negative inside"""
        q = np.array(self.p)
        return _segs_dist(P, q[:-1], q[1:]).min(axis=1) - self.r

    def key(self, hd):
        """the shape as a key in a hand's own frame, in hand lengths (Hand._remembered)"""
        return 'arc', tuple(hd._own(q) for q in self.p), round(self.r / hd.L, 5)

    def pts(self):
        """points spread over the shape (for bounds and contact tests)"""
        return self.p, self.r


class Union:
    """several shapes as one thing (a mug: its body and its handle)"""

    def __init__(self, *parts):
        self.parts = [p for p in parts if p is not None]

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface: negative inside"""
        return np.min(np.stack([p.sdf(P) for p in self.parts]), axis=0)

    def key(self, hd):
        """the shape as a key in a hand's own frame, in hand lengths (Hand._remembered)"""
        return 'union', tuple(p.key(hd) for p in self.parts)

    def pts(self):
        """points spread over the shape (for bounds and contact tests)"""
        pts, r = [], 0.0
        for p in self.parts:
            q, rr = p.pts()
            pts += list(q)
            r = max(r, rr)
        return pts, r


class Cone:
    """a bar that tapers from radius ra at a to rb at b, round at both ends (a forearm in its sleeve)"""

    def __init__(self, a, b, ra, rb, flat_b=False):
        self.a, self.b, self.ra, self.rb = np.asarray(a, float), np.asarray(b, float), float(ra), float(rb)
        self.flat_b = flat_b            # cut flat at b (a sleeve's cuff), not rounded past it

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface (a close bound): negative inside"""
        ab = self.b - self.a
        L2 = max(float(ab @ ab), 1e-12)
        t0 = ((P - self.a) @ ab) / L2
        t = np.clip(t0, 0.0, 1.0)
        d = _length(P - (self.a + t[:, None] * ab)) - (self.ra + (self.rb - self.ra) * t)
        if self.flat_b:
            d = np.maximum(d, (t0 - 1.0) * math.sqrt(L2))
        return d

    def pts(self):
        """points spread over the shape (for bounds and contact tests)"""
        return [self.a, self.b], max(self.ra, self.rb)


class Slab:
    """an upright elliptic slab (a slice of a torso, as motionkit.occlude.Slab): centre (f, s), half depth a along f,
    half width b along s, between heights y0 and y1 (y down)"""

    def __init__(self, f, s, a, b, y0, y1):
        self.f, self.s, self.a, self.b, self.y0, self.y1 = float(f), float(s), float(a), float(b), float(y0), float(y1)

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the surface (a bound, so a ray never steps through it)"""
        q = np.hypot((P[:, 0] - self.f) / self.a, (P[:, 1] - self.s) / self.b)
        dx = (q - 1.0) * min(self.a, self.b)
        dy = np.abs(P[:, 2] - (self.y0 + self.y1) / 2) - (self.y1 - self.y0) / 2
        return np.minimum(np.maximum(dx, dy), 0.0) + np.hypot(np.maximum(dx, 0), np.maximum(dy, 0))

    def pts(self):
        """points spread over the shape (for bounds)"""
        return [np.array((self.f, self.s, self.y0)), np.array((self.f, self.s, self.y1))], max(self.a, self.b)


def _smin(a, b, k):
    """a smooth minimum: two shapes joined with a fillet of size k (a finger growing out of the palm)"""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1 - h) + a * h - k * h * (1 - h)


# -------------------------------------------------------------------------------------------------- the hand
class Hand:
    """One hand: wrist point W, the hand's direction d (wrist toward the knuckles), the thumb's side t, side +1 for a
    right hand and -1 for a left, length L (wrist crease to the middle fingertip, the build's 'hand'), width w (the
    skin set's 'handW'). The palm's normal n points out of the palm: n = -side * (d x t). Angles in self.f (per
    finger: knuckle, middle, end joint) and self.th (thumb: palmar abduction, radial angle, two bends)."""

    def __init__(self, W, d, t, side=1, length=0.6, width=1.0, pose='relaxed'):
        self.side = 1 if side >= 0 else -1
        self.L, self.w = float(length), float(width)
        self.set_frame(W, d, t)
        p = POSES[pose]
        self.f = {n: list(p['f'][n]) for n in ORDER}
        self.th = list(p['thumb'])
        self.splay = dict(SPLAY)
        self.contact = {}
        self.heel = PALM_BOX['d0']       # where the palm starts from the wrist (a rolled-over hand needs more wrist)
        self._parts = None, None

    def _state(self):
        """what the hand does with its joints, whatever its place and size: a key"""
        return (self.side, self.w, self.heel, tuple(self.th), tuple(self.splay[n] for n in ORDER),
                tuple(tuple(self.f[n]) for n in ORDER))

    def _own(self, q):
        """a point in the hand's own frame, in hand lengths: (along the hand, toward the thumb, out of the palm)"""
        q = (np.asarray(q, float) - self.W) / self.L
        return tuple(round(float(q @ a), 5) for a in (self.d, self.t, self.n))

    def _remembered(self, move, obj, *args):
        """do a move of the grip (its name, the thing, the rest of its arguments) in the hand's own frame, once: the same
        hand on the same thing closes the same way wherever the arm carries it, so a film solves a grip on its first
        frame, and the grip can't change from a rounding while the arm moves"""
        try:
            key = None if obj is None else obj.key(self)
        except AttributeError:                       # a shape of the film's own, with no key: solved where it is
            if move == '_close_thumb' and args[0] is not None:
                q = args[0]
                args = (self.W + (self.d * q[0] + self.t * q[1] + self.n * q[2]) * self.L, *args[1:])
            getattr(self, move)(obj, *args)
            return
        f, th, splay, contact = _solved(self._state(), key, move, args)
        self.f = {n: list(a) for n, a in zip(ORDER, f)}
        self.th, self.splay = list(th), dict(zip(ORDER, splay))
        self.contact.update((n, list(c)) for n, c in contact)

    def set_frame(self, W, d, t):
        """the wrist point and the hand's own axes (t is made square to d)"""
        self.W = np.asarray(W, float)
        self.d = _n(d)
        self.t = _ortho(t, self.d)
        self.n = -self.side * _cross(self.d, self.t)

    def at(self, a, b, c=0.0):
        """a point on the hand: a along d, b toward the thumb, c out of the palm (hand lengths)"""
        L = self.L
        return self.W + self.d * a * L + self.t * b * L * self.w + self.n * c * L

    # -- the chain ---------------------------------------------------------------------------------------------
    def knuckle(self, name):
        """the finger's knuckle on the palm's knuckle line"""
        tb, da, _, _ = FINGERS[name]
        return self.at(da, tb, 0.0)

    def finger_dir(self, name):
        """the straight finger's direction at its knuckle: along d, fanned about n"""
        return _n(_rot(self.d, self.n, self.splay[name] * self._fan()))

    def _fan(self):
        # fanning turns a finger toward the thumb (+) or away from it: about n, toward t is the sign of t . (n x d)
        return 1.0 if np.dot(_cross(self.n, self.d), self.t) > 0 else -1.0

    def finger(self, name, ang=None):
        """the finger's joints from the knuckle to the tip (4 points) and each phalanx's radius"""
        ang = self.f[name] if ang is None else ang
        _, _, ln, r = FINGERS[name]
        v0 = self.finger_dir(name)
        bend = _ortho(self.n, v0)
        p = self.knuckle(name)
        pts, rs, tot = [p], [], 0.0
        for i, a in enumerate(ang):
            tot += math.radians(a)
            v = v0 * math.cos(tot) + bend * math.sin(tot)
            p = p + v * PHAL[i] * ln * self.L
            pts.append(p)
            rs.append(r * TAPER[i] * self.L * self.w ** 0.5)
        return pts, rs

    def thumb(self, th=None):
        """the thumb's joints from its base near the wrist to the tip, and each segment's radius"""
        abd, ra, f1, f2 = self.th if th is None else th
        b = THUMB['base']
        p = self.at(b[0], b[1], b[2])
        m = _n((self.d * math.cos(math.radians(ra)) + self.t * math.sin(math.radians(ra))) * math.cos(math.radians(abd))
               + self.n * math.sin(math.radians(abd)))
        # the thumb bends across the palm toward the little finger and out over the palm
        bend = _ortho(self.n * 0.75 - self.t * 0.65 + self.d * 0.1, m)
        pts, rs, tot = [p], [], 0.0
        for i, a in enumerate((0.0, f1, f2)):
            tot += math.radians(a)
            v = m * math.cos(tot) + bend * math.sin(tot)
            p = p + v * THUMB['segs'][i] * self.L
            pts.append(p)
            rs.append(THUMB['radius'][i] * self.L * self.w ** 0.5)
        return pts, rs

    def palm_box(self):
        """the palm as a rounded box (for contact and penetration tests)"""
        b = PALM_BOX
        L = self.L
        c = self.at((self.heel + b['d1']) / 2, 0.0, 0.0)
        return Box(c, (self.d, self.t, self.n), ((b['d1'] - self.heel) / 2 * L, b['half_t'] * L * self.w, b['half_n'] * L),
                   b['round'] * L)

    def parts(self):
        """every part as (group, Capsule or Box): group 'palm', 'thumb' or the finger's name"""
        key = (self.W.tobytes(), self.d.tobytes(), self.t.tobytes(), self.L) + self._state()
        if self._parts[0] != key:                    # a picture asks a hundred times for a hand that stands still
            self._parts = key, self._make_parts()
        return self._parts[1]

    def _make_parts(self):
        out = [('palm', self.palm_box())]
        pts, rs = self.thumb()
        # the web between the thumb and the index finger: soft skin from the thumb's middle joint to the index's
        # knuckle, so no hole shows between them
        out.append(('web', Capsule((pts[1] + pts[2]) / 2 * 0.4 + pts[1] * 0.6, self.knuckle('index') - self.d * 0.06 * self.L,
                                   0.045 * self.L * self.w ** 0.5)))
        for i in range(3):
            out.append(('thumb', Capsule(pts[i], pts[i + 1], rs[i])))
        for nm in ORDER:
            pts, rs = self.finger(nm)
            for i in range(3):
                out.append((nm, Capsule(pts[i], pts[i + 1], rs[i])))
        out.append(('wrist', self.wrist_box()))
        return out

    def wrist_box(self):
        """the wrist: a round, flattened stalk from inside the cuff into the heel of the palm, wider than thick, so the
        hand turns out of the sleeve on a rounded joint and never shows a corner or a notch there"""
        L = self.L
        return Box(self.at(0.04, 0.0, 0.0), (self.d, self.t, self.n), (0.07 * L, 0.13 * L * self.w, 0.068 * L),
                   0.06 * L)

    def sdf(self, P, groups=False):
        """the hand's distance field: each finger and the thumb joined to the palm with a small fillet, the fingers
        beside each other kept apart (so a hairline can tell them apart). groups=True also returns the group index
        (0 palm, 1 thumb, 2.. the fingers) of the nearest part"""
        parts = self.parts()
        bars = [p for _, p in parts[1:-1]]                                         # the web, then thumb and fingers
        D = _segs_dist(P, np.array([b.a for b in bars]), np.array([b.b for b in bars])) - np.array([b.r for b in bars])
        palm = _smin(parts[0][1].sdf(P), D[:, 0], 0.03 * self.L)                 # the palm and the web
        palm = _smin(palm, parts[-1][1].sdf(P), 0.05 * self.L)                       # and the wrist
        k = 0.035 * self.L
        names = ['palm', 'thumb'] + list(ORDER)
        dist = [palm]
        for g in names[1:]:
            segs = [D[:, i] for i, (nm, _) in enumerate(parts[1:-1]) if nm == g]
            chain = segs[0]
            for s_ in segs[1:]:
                chain = _smin(chain, s_, 0.012 * self.L)
            dist.append(chain)
        raw = np.stack(dist)
        # the thumb grows out of a fleshy ball (the thenar): a wider fillet than the fingers'
        d = np.min(np.stack([_smin(palm, x, k * (1.6 if i == 0 else 1.0)) for i, x in enumerate(dist[1:])]), axis=0)
        if groups:
            return d, np.argmin(raw, axis=0)
        return d

    # -- grips ---------------------------------------------------------------------------------------------------
    def close(self, obj, names=ORDER, step=2.0, start=None, palm_stop=True, gap=0.004, fixed=0):
        """Close each finger as a real hand closes: every joint bends a little at a time; when a phalanx touches the
        thing (or the palm), it and the joints before it stop, and the joints after it keep closing round the thing.
        Records each finger's touching phalanges in self.contact."""
        self._remembered('_close', obj, tuple(names), step, tuple((n, tuple(a)) for n, a in (start or {}).items()),
                         palm_stop, gap, fixed)

    def _close(self, obj, names, step, start, palm_stop, gap, fixed):
        start = dict(start)
        palm = self.palm_box() if palm_stop else None
        for nm in names:
            ang = list(start[nm]) if nm in start else [0.0, 0.0, 0.0]
            locked = [i < fixed for i in range(3)]
            touch = set()
            for _ in range(int(120 / step)):
                if all(locked):
                    break
                trial = [a + (0 if locked[i] else step * (1.0, 1.0, 0.8)[i]) for i, a in enumerate(ang)]
                trial = [min(max(a, LIMITS[i][0]), LIMITS[i][1]) for i, a in enumerate(trial)]
                pts, rs = self.finger(nm, trial)
                hit = -1
                for i in range(3):
                    if all(locked[:i + 1]):
                        continue            # this phalanx does not move this step
                    seg = np.linspace(pts[i], pts[i + 1], 6)
                    dd = obj.sdf(seg) if obj is not None else np.full(6, 9.0)
                    if palm is not None and i > 0:
                        dd = np.minimum(dd, palm.sdf(seg))
                    if (dd - rs[i] - gap * self.L).min() < 0:
                        hit = i
                        break
                if hit >= 0:
                    for j in range(hit + 1):
                        locked[j] = True
                    touch.add(hit)
                    continue
                for i in range(3):
                    if trial[i] >= LIMITS[i][1] - 1e-6:
                        locked[i] = True
                ang = trial
            # a phalanx already resting on the thing counts as touching it
            pts, rs = self.finger(nm, ang)
            for i in range(3):
                seg = np.linspace(pts[i], pts[i + 1], 6)
                if obj is not None and (obj.sdf(seg) - rs[i]).min() < 0.02 * self.L:
                    touch.add(i)
            self.f[nm] = ang
            self.contact[nm] = sorted(touch)

    def fit(self, name, obj, splays=(0.0,), gap=0.004):
        """Find a finger a place clear of the thing when it cannot simply close onto it (a finger under a mug's
        handle): of every spread and curl, the most curled with the least spread that keeps it out of the thing and
        the palm; the joints keep a real finger's coupling (end joint about 0.6 of the middle one). Returns False when
        there is no such place"""
        self.contact.pop(name, None)
        self._remembered('_fit', obj, name, tuple(splays), gap)
        return name in self.contact

    def _fit(self, obj, name, splays, gap):
        best = None
        palm = self.palm_box()
        keep = self.splay[name]
        for sp in splays:
            self.splay[name] = sp
            for a in range(int(LIMITS[0][0]), 91, 5):
                for b in range(0, 101, 10):
                    ang = (float(a), float(b), b * 0.6)
                    p, r = self.finger(name, ang)
                    d = min(float((obj.sdf(np.linspace(p[i], p[i + 1], 8)) - r[i]).min()) for i in range(3))
                    dp = min(float((palm.sdf(np.linspace(p[i], p[i + 1], 8)) - r[i]).min()) for i in (1, 2))
                    if d < gap * self.L or dp < -0.01 * self.L:
                        continue
                    score = (a + b) / 100 - abs(sp) / 12
                    if best is None or score > best[0]:
                        best = (score, sp, ang, d)
        if best is None:
            self.splay[name] = keep
            return
        _, sp, ang, d = best
        self.splay[name] = sp
        self.f[name] = list(ang)
        self.contact[name] = [2] if d < 0.03 * self.L else []

    def _thumb_bend(self, obj, abd, rad, step, gap, max_f2=None):
        """bend the thumb at (abd, rad) until a segment touches the thing: (f1, f2, touching segments) or None
        when the thumb starts inside the thing"""
        pts, rs = self.thumb((abd, rad, 0.0, 0.0))
        for i in range(3):
            # the base of the thumb is the soft ball of the palm: it may press into the thing a little
            if (obj.sdf(np.linspace(pts[i], pts[i + 1], 5)) - rs[i] * (0.35 if i == 0 else 1.0)).min() < 0:
                return None
        f1 = f2 = 0.0
        locked = [False, False]
        touch = set()
        for _ in range(int(140 / step)):
            if all(locked):
                break
            t1 = min(f1 + (0 if locked[0] else step), THUMB_LIMITS['f1'][1])
            t2 = min(f2 + (0 if locked[1] else step), THUMB_LIMITS['f2'][1] if max_f2 is None else max_f2)
            pts, rs = self.thumb((abd, rad, t1, t2))
            hit = -1
            for i in (1, 2):
                if i == 1 and locked[0]:
                    continue
                if (obj.sdf(np.linspace(pts[i], pts[i + 1], 5)) - rs[i] - gap * self.L).min() < 0:
                    hit = i
                    break
            if hit >= 0:
                locked[0] = True
                if hit == 2:
                    locked[1] = True
                touch.add(hit)
                continue
            if t1 >= THUMB_LIMITS['f1'][1]:
                locked[0] = True
            if t2 >= (THUMB_LIMITS['f2'][1] if max_f2 is None else max_f2):
                locked[1] = True
            f1, f2 = t1, t2
        pts, rs = self.thumb((abd, rad, f1, f2))
        for i in (1, 2):
            if (obj.sdf(np.linspace(pts[i], pts[i + 1], 6)) - rs[i]).min() < 0.02 * self.L:
                touch.add(i)
        return f1, f2, touch

    def close_thumb(self, obj, target=None, step=4.0, gap=0.004, abd_range=(-20, 80), rad_range=(0, 90), weight=4.0, max_f2=None):
        """The thumb finds its place as a hand does: of every way the thumb can turn out from the palm (opposition
        and spread, 10 degrees apart), it takes the one whose pad comes to rest on the thing, opposed to the
        fingers, nearest `target` (a point on the thing where this grip puts the thumb), then bends onto it."""
        self._remembered('_close_thumb', obj, None if target is None else self._own(target), step, gap, tuple(abd_range),
                         tuple(rad_range), weight, max_f2)

    def _close_thumb(self, obj, target, step, gap, abd_range, rad_range, weight, max_f2):
        best = None
        for abd in range(abd_range[0], abd_range[1] + 1, 10):
            for rad in range(rad_range[0], rad_range[1] + 1, 10):
                r = self._thumb_bend(obj, abd, rad, step, gap, max_f2)
                if r is None:
                    continue
                f1, f2, touch = r
                tip = self.thumb((abd, rad, f1, f2))[0][-1]
                # a pad resting on the thing, opposed to the fingers, the thumb fairly straight (a thumb curled hard
                # round a mug reads as a claw)
                score = (3.0 if 2 in touch else 0.0) + (1.0 if 1 in touch else 0.0) + abd / 160 - (f1 + f2) / 150
                if target is not None:
                    score -= weight * float(np.linalg.norm(tip - target)) / self.L
                if best is None or score > best[0]:
                    best = (score, abd, rad, f1, f2, touch)
        if best is None:
            self.contact['thumb'] = []
            return
        _, abd, rad, f1, f2, touch = best
        self.th = [abd, rad, f1, f2]
        self.contact['thumb'] = sorted(touch)


@functools.lru_cache(maxsize=4096)
def _solved(state, thing, move, args):
    """one move of a grip for a hand of length 1 with its wrist at the origin (Hand._remembered): the joints after it"""
    side, w, heel, th, splay, f = state
    hd = Hand((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), side, 1.0, w)
    hd.heel, hd.th, hd.splay, hd.f = heel, list(th), dict(zip(ORDER, splay)), {n: list(a) for n, a in zip(ORDER, f)}
    # the points in a key are (along, toward the thumb, out of the palm); this hand's palm faces -side
    getattr(hd, move)(_thing(thing, side), *[_place(a, side) if move == '_close_thumb' and i == 0 else a
                                             for i, a in enumerate(args)])
    return (tuple(tuple(hd.f[n]) for n in ORDER), tuple(hd.th), tuple(hd.splay[n] for n in ORDER),
            tuple((n, tuple(c)) for n, c in hd.contact.items()))


def _place(q, side):
    """a point of a key (Hand._own) in the frame of _solved's hand"""
    return None if q is None else np.array((q[0], q[1], -side * q[2]))


def _thing(key, side):
    """the shape a key describes (the shapes' key()), in the frame of _solved's hand"""
    if key is None:
        return None
    kind, *a = key
    if kind == 'capsule':
        return Capsule(_place(a[0], side), _place(a[1], side), a[2])
    if kind == 'cylinder':
        p, q = _place(a[0], side), _place(a[1], side)
        return Cylinder(p, q - p, a[2], float(np.linalg.norm(q - p)))
    if kind == 'box':
        c = _place(a[0], side)
        return Box(c, [_n(_place(q, side) - c) for q in a[1]], a[2], a[3])
    if kind == 'arc':
        return Arc([_place(q, side) for q in a[0]], a[1])
    return Union(*[_thing(q, side) for q in a[0]])


# -------------------------------------------------------------------------------------------------- named grips
UP = np.array((0.0, 0.0, -1.0))        # the person's frame: f forward, s to their right, y down


def _level(v, up=UP):
    """v laid level (square to up)"""
    return _ortho(v, up)


def wrap(W, fd, side, L, w, r, h, axis=UP, hold_at=0.42):
    """A thing held round its body (a mug, a can, a bottle): the hand goes on from the forearm laid level, its thumb
    toward the thing's top; the palm lies against the side and the thing's axis runs across the palm, a palm's half
    thickness plus the radius from it. hold_at: where on its height the hand's middle is (from the bottom).
    Returns (hand, Cylinder)."""
    axis = _n(axis)
    d = _ortho(fd, axis)
    hd = Hand(W, d, axis, side, L, w)
    c = hd.at(0.27, 0.0, PALM_BOX['half_n'] + 0.006) + hd.n * r
    base = c - axis * h * hold_at
    cyl = Cylinder(base, axis, r, h)
    return hd, cyl


def finish_wrap(hd, obj, body=None):
    """close the fingers round the thing, then the thumb round its near side (toward the wrist), a little above the
    index finger: the four fingers and the thumb come round the thing from opposite sides"""
    body = body or obj                 # the cylinder of a mug that also has a handle
    hd.close(obj, start={n: (8, 0, 0) for n in ORDER})
    ax = body.axis
    c = body.base + ax * float(np.dot(hd.at(0.27, 0.0) - body.base, ax))
    # the thumb rests along the near side, above the index finger and pointing the way the fingers go, its pad on
    # the thing a little past where the palm touches it (never hooked up over the rim, never along the axis)
    a = math.radians(35)
    target = c + (-hd.n * math.cos(a) + hd.d * math.sin(a)) * body.r + hd.t * 0.24 * hd.L
    hd.close_thumb(obj, target=target, rad_range=(0, 50), weight=10.0, max_f2=35)
    return hd


# a mug's handle: a loop out from the side, (offset from the axis, how far the loop reaches, middle height, half
# height) as shares of the mug's radius and height; workdesk.thing draws the same loop. Big enough for three fingers
# side by side and for two to curl inside it (a real mug handle reaches about 3.5 cm out and is about 70% as tall
# as the mug)
HANDLE = (0.92, 1.00, 0.50, 0.38, 0.13)        # ... and the bar's radius as a share of the mug's radius
HANDLE_D = 0.45     # the loop's shape: sin(u) ** HANDLE_D, a D with a long upright bar for the fingers to hook round


def handle_points(base, axis, r, h, out, n=12):
    """the handle loop's centre line, from its top joint to its bottom joint"""
    a0, a1, hm, hh, _ = HANDLE
    axis, out = _n(axis), _n(out)
    return [base + out * (r * a0 + r * a1 * math.sin(i / n * math.pi) ** HANDLE_D) + axis * (h * hm + h * hh * math.cos(i / n * math.pi))
            for i in range(n + 1)]


def mug_shape(base, axis, r, h, out):
    """a mug as one thing: its body and its handle"""
    return Union(Cylinder(base, axis, r, h), Arc(handle_points(base, axis, r, h, out), r * HANDLE[4]))


def handle_grip(W, fd, side, L, w, r, h):
    """A mug by its handle, as people hold one: the hand level, thumb up, its palm toward the mug; the index and
    middle fingers go through the loop and curl toward the mug, their tips on its side; the loop's top rests on the
    index finger and the thumb presses down on it; the handle's outer bar lies across the backs of the fingers; the
    ring and little fingers curl in under the loop. Returns (hand, mug shape, mug base, handle direction)."""
    d = _level(fd)
    hd = Hand(W, d, UP, side, L, w)
    hd.splay.update(index=0.0, middle=0.0, ring=-3.0, little=-7.0)
    pre = (15.0, 10.0, 5.0)
    hd.f.update(index=list(pre), middle=list(pre))
    pi, ri = hd.finger('index')
    pm, rm = hd.finger('middle')
    out = -hd.n                                    # from the mug toward its handle: toward the back of the hand
    bar_r = r * HANDLE[4]
    a0, a1, hm, hh, _ = HANDLE
    # the loop's plane crosses the fingers' first phalanges a third of the way out; its outer bar behind their backs
    cross = (pi[0] + pm[0]) / 2 + (((pi[1] - pi[0]) + (pm[1] - pm[0])) / 2) * 0.4
    bar = cross + out * (max(ri[0], rm[0]) + bar_r + 0.02 * L)
    centre = bar - out * (r * (a0 + a1))
    # the loop's top rests on the index finger: where the loop's top passes over the finger (as far out from the mug
    # as the finger is), its underside is a hair above the finger's top
    reach_f = r * (a0 + a1) - float(np.dot(bar - cross, out))          # the finger's distance from the mug's axis
    us = np.linspace(0, math.pi / 2, 90)
    offs = r * a0 + r * a1 * np.sin(us) ** HANDLE_D
    u = us[min(len(us) - 1, int(np.searchsorted(offs, reach_f)))]
    over = h * hm + h * hh * math.cos(u)                                  # the loop's height there, from the bottom
    top_f = float(np.dot(pi[0] + pi[1], UP)) / 2 + ri[0]                  # the index finger's top (along UP)
    base = centre - UP * float(np.dot(centre, UP)) + UP * (top_f + bar_r + 0.006 * L - over)
    mug = mug_shape(base, UP, r, h, out)
    hd.close(mug, names=('index', 'middle'), start={'index': pre, 'middle': pre})
    # the ring finger goes through the loop too; the little finger stays under it, spread a little and half curled
    # where it is clear of the handle (the tea cup's raised little finger is the far end of the same move)
    hd.close(mug, names=('ring',), start={'ring': (15, 10, 5)})
    p, r = hd.finger('ring')
    if min(float((mug.sdf(np.linspace(p[i], p[i + 1], 8)) - r[i]).min()) for i in range(3)) < -0.01 * L:
        # a wide hand: the loop has room for two fingers only, so the ring finger curls under it with the little
        hd.fit('ring', mug, splays=(-3, -7, -12, -18, -24))
    hd.fit('little', mug, splays=(-7, -15, -22, -30, -35))
    # the thumb's pad on the top of the loop, right over the index finger: it pins the handle down onto the index
    pi, ri = hd.finger('index')
    target = (pi[0] + pi[1]) / 2 + UP * (ri[0] + 2 * bar_r + THUMB['radius'][2] * L * 0.8)
    hd.close_thumb(mug, target=target, max_f2=45, abd_range=(-30, 60), weight=12.0)
    return hd, mug, base, out


def phone_grip(W, fd, side, L, w, size, to_eyes):
    """A phone held up to be read: the palm cradles its back, the fingers go across the back and round its far long
    edge, the thumb comes round the near edge onto the screen's border. The hand goes on from the forearm, laid in
    the screen's plane; the phone stands upright in that plane. size = (long, short, thick). Returns (hand, Box)."""
    nrm = _n(to_eyes)
    d = _ortho(fd, nrm)
    d = _n(d * 0.55 + _ortho(_level(fd), nrm) * 0.45)
    t = side * _cross(d, nrm)
    hd = Hand(W, d, t, side, L, w)
    ph_h, ph_w, T = size
    vy = _ortho(UP, nrm)                       # along the phone, up
    ax = _cross(vy, nrm)                     # across it
    c = hd.at(0.34, 0.02, PALM_BOX['half_n'] + 0.012) + hd.n * (T / 2)
    c = c + vy * ph_h * 0.16
    box = Box(c, (ax, vy, nrm), (ph_w / 2, ph_h / 2, T / 2), T * 0.45)
    hd.close(box, start={n: (5, 0, 0) for n in ORDER})
    # the thumb on the screen's near border, level with the middle of the palm
    hd.close_thumb(box, target=c + nrm * T / 2 - ax * np.sign(np.dot(ax, hd.d)) * ph_w * 0.3 + hd.t * 0.05 * L)
    return hd, box


PEN_PRON = 48.0        # degrees the hand that writes is rolled over, palm down, from the thumb straight up
PEN_TIP = 0.3          # how far the pen's tip stands out past the finger pads (hand lengths)


@functools.lru_cache(maxsize=64)
def _pen_shape(side, w, length, radius):
    """the tripod grip in the hand's own frame, worked out once per hand: (finger angles, thumb angles, the pen's back
    end and tip as (along the hand, toward the thumb, out of the palm)), for a hand of length 1. The pen lies on the
    thumb's side of the index finger's knuckle and runs down along that finger to its pad; the thumb's pad presses it
    from the other side; the middle finger is curled in under it."""
    hd = Hand((0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), side, 1.0, w)
    hd.splay.update(index=3.0, middle=1.0, ring=-3.0, little=-8.0)
    best = None
    for k in (38, 44, 50, 56):
        for m in (30, 40, 50):
            hd.f['index'] = [float(k), float(m), m * 0.45]
            pi, ri = hd.finger('index')
            v0 = hd.finger_dir('index')
            T = math.radians(sum(hd.f['index']))
            pad = -v0 * math.sin(T) + _ortho(hd.n, v0) * math.cos(T)           # where the index's end pad faces
            mid = pi[2] + (pi[3] - pi[2]) * 0.6
            rest = pi[0] + hd.t * (ri[0] + radius) + hd.d * 0.02                  # on the side of the index's knuckle
            for a in range(10, 90, 8):                                             # from the pad round to the thumb's side
                on = _n(pad * math.cos(math.radians(a)) + hd.t * math.sin(math.radians(a)))
                c = mid + on * (ri[2] + radius)
                ax = _n(c - rest)
                pen = Capsule(c + ax * PEN_TIP, c + ax * (PEN_TIP - length), radius)
                deep = max(-float((pen.sdf(np.linspace(pi[i], pi[i + 1], 8)) - ri[i]).min()) for i in range(3))
                down = float(np.dot(ax, hd.n))                                     # a pen that writes points at the page
                score = max(deep - 0.006, 0.0) * 40 - down
                if best is None or score < best[0]:
                    best = (score, list(hd.f['index']), pen, c, ax, on)
    _, hd.f['index'], pen, c, ax, on = best
    pi, ri = hd.finger('index')
    idx = [Capsule(pi[i], pi[i + 1], ri[i]) for i in range(3)]
    best = None
    for abd in range(-20, 81, 5):
        for rad in range(0, 91, 6):
            for f1 in range(-10, 61, 10):
                for f2 in range(-10, 51, 10):
                    tp, tr = hd.thumb((abd, rad, f1, f2))
                    q = tp[2] + (tp[3] - tp[2]) * 0.6
                    along = float(np.dot(q - c, ax))
                    out = (q - c) - ax * along
                    off = abs(float(np.linalg.norm(out)) - tr[2] - radius)
                    err = off * 6 + abs(along + 0.04) + 0.12 * (1 - float(np.dot(_n(out), on))) + (abs(f1) + abs(f2)) / 1500
                    if best is not None and err >= best[0]:
                        continue
                    seg = np.linspace(tp[1], tp[3], 7)
                    if min(float((o.sdf(seg)).min()) - tr[2] for o in idx) < -0.02 or float(pen.sdf(seg).min()) - tr[2] < -0.012:
                        continue
                    best = (err, (abd, rad, f1, f2))
    hd.th = list(best[1])
    hd.close(pen, names=('middle',), start={'middle': (40, 42, 20)})
    hd.close(pen, names=('ring', 'little'), start={'ring': (58, 62, 30), 'little': (62, 64, 32)})

    def own(q):
        return float(np.dot(q, hd.d)), float(np.dot(q, hd.t)), float(np.dot(q, hd.n))
    return {nm: tuple(hd.f[nm]) for nm in ORDER}, tuple(hd.th), own(pen.b), own(pen.a)


def pen_grip(W, fd, side, L, w, length, radius):
    """A pen held to write (the tripod grip): between the pads of the thumb and the index finger, lying on the index
    finger's knuckle, the middle finger curled in under it, the ring and little fingers folded into the palm. The hand
    goes on from the forearm, rolled over (PEN_PRON), so the tip points down and ahead, past the fingers, where a page
    would be. Returns (hand, Capsule from the tip to the back end)."""
    d = _n(fd)
    up = _ortho(UP, d) if abs(float(np.dot(d, UP))) < 0.95 else _ortho(np.array((1.0, 0, 0)), d)
    n0 = -side * _cross(d, up)
    hd = Hand(W, d, up * math.cos(math.radians(PEN_PRON)) + n0 * math.sin(math.radians(PEN_PRON)), side, L, w)
    hd.splay.update(index=3.0, middle=1.0, ring=-3.0, little=-8.0)
    f, th, back, tip = _pen_shape(hd.side, round(float(w), 3), round(length / L, 4), round(radius / L, 4))
    hd.f = {nm: list(f[nm]) for nm in ORDER}
    hd.th = list(th)
    a, b = (hd.W + (hd.d * q[0] + hd.t * q[1] + hd.n * q[2]) * L for q in (tip, back))
    hd.contact = {'index': [2], 'thumb': [2], 'middle': [2]}
    hd.heel = 0.13
    return hd, Capsule(a, b, radius)


# -------------------------------------------------------------------------------------------------- checks
def problems(hd, obj, kind='', forearm=None, palm=True, touch=3, thumb=True, level=None):
    """Where palm, knuckles and fingers disagree, or the hand goes through what it holds: every finger starts on
    the palm's knuckle line; every joint bends toward the palm and inside its range; no part goes into the thing
    (more than a fifth of a finger's radius); the palm touches the thing and faces it (palm=True); `touch` fingers
    touch it (a number, or the names that must); the thumb touches it (thumb=True); the wrist bends no further than
    a wrist can from the forearm (forearm = its direction); level = degrees the hand may tilt off level (a mug held
    upright, its fingers round it level: the hand's direction must be level too, or the hand points up past the
    fingers, owner, 13 Dec)."""
    bad = []
    L = hd.L
    for nm in ORDER:
        p, rs = hd.finger(nm)
        if np.linalg.norm(p[0] - hd.knuckle(nm)) > 1e-6:
            bad.append(f'{kind}: the {nm} finger does not start on the knuckle line')
        if hd.palm_box().sdf(p[0][None])[0] > 0.03 * L:
            bad.append(f'{kind}: the {nm} knuckle is off the palm')
        for i, a in enumerate(hd.f[nm]):
            lo, hi = LIMITS[i]
            if a < lo - 0.5 or a > hi + 0.5:
                bad.append(f'{kind}: the {nm} finger bends {a:.0f} degrees at joint {i + 1} (a hand can {lo}..{hi})')
        # the finger stays in its own plane through the palm's normal: it can only curl toward the palm
        plane = _cross(hd.finger_dir(nm), _ortho(hd.n, hd.finger_dir(nm)))
        if max(abs(float(np.dot(q - p[0], plane))) for q in p) > 0.01 * L:
            bad.append(f'{kind}: the {nm} finger leaves the plane it bends in')
    lo_, hi_ = THUMB_LIMITS['abd']
    if not lo_ - 0.5 <= hd.th[0] <= hi_ + 0.5 or not THUMB_LIMITS['f1'][0] - .5 <= hd.th[2] <= THUMB_LIMITS['f1'][1] + .5 \
            or not THUMB_LIMITS['f2'][0] - .5 <= hd.th[3] <= THUMB_LIMITS['f2'][1] + .5:
        bad.append(f'{kind}: the thumb is bent past what a thumb can do')
    if obj is not None:
        for nm, part in hd.parts():
            if not isinstance(part, Capsule) or nm == 'web':
                continue
            seg = np.linspace(part.a, part.b, 7)
            depth = -(obj.sdf(seg) - part.r).min()
            allow = part.r * (0.7 if nm == 'thumb' and np.allclose(part.a, hd.thumb()[0][0]) else 0.2) + 0.004 * L
            if depth > allow:
                bad.append(f'{kind}: the {nm} goes {depth / L * 100:.0f}% of a hand into the thing')
                break
        if palm:
            pc = hd.at(0.27, 0.0, 0.0)
            gap = float(obj.sdf((pc + hd.n * PALM_BOX['half_n'] * L)[None])[0])
            if gap > 0.06 * L:
                bad.append(f'{kind}: the palm is {gap / L * 100:.0f}% of a hand off the thing it holds')
            eps = 0.01 * L
            g = np.array([(obj.sdf((pc + e)[None])[0] - obj.sdf((pc - e)[None])[0]) / (2 * eps)
                          for e in np.eye(3) * eps])
            if np.dot(-_n(g), hd.n) < 0.5:
                bad.append(f'{kind}: the palm does not face the thing (the back of the hand does)')
        if isinstance(touch, int):
            n_touch = sum(1 for nm in ORDER if hd.contact.get(nm))
            if n_touch < touch:
                bad.append(f'{kind}: only {n_touch} fingers touch the thing')
        else:
            for nm in touch:
                if not hd.contact.get(nm):
                    bad.append(f'{kind}: the {nm} finger does not touch the thing')
        if thumb and not hd.contact.get('thumb'):
            bad.append(f'{kind}: the thumb does not touch the thing')
    if level is not None:
        tilt = math.degrees(math.asin(min(1.0, abs(float(np.dot(hd.d, UP))))))
        if tilt > level:
            bad.append(f'{kind}: the hand points {tilt:.0f} degrees off level while its fingers go round level')
    if forearm is not None:
        fa = _n(forearm)
        # the forearm seen in the hand's own frame (the hand's axes all turn with it, so measure the forearm in them)
        fl = math.degrees(math.atan2(-np.dot(fa, hd.n), np.dot(fa, hd.d)))
        dv = math.degrees(math.atan2(-np.dot(fa, hd.t), np.dot(fa, hd.d)))
        if fl > WRIST_LIMITS['flex'] or -fl > WRIST_LIMITS['ext']:
            bad.append(f'{kind}: the wrist bends {abs(fl):.0f} degrees {"toward" if fl > 0 else "back from"} the palm')
        if dv > WRIST_LIMITS['radial'] or -dv > WRIST_LIMITS['ulnar']:
            bad.append(f'{kind}: the wrist bends {abs(dv):.0f} degrees to the {"thumb" if dv > 0 else "little finger"} side')
    return bad


# -------------------------------------------------------------------------------------------------- drawing
def _cam_axes(cam):
    """the camera's right, screen-down and toward-the-lens axes in the person's frame (orthographic, as Cam.proj)"""
    ct, st, cp, sp = cam.ct, cam.st, cam.cp, cam.sp
    r = np.array((ct, -st, 0.0))
    u = np.array((st * sp, ct * sp, cp))
    v = np.array((st * cp, ct * cp, -sp))
    return r, u, v


class _Grid:
    """the pixels a traced picture covers: its user-space box, the device scale, a ray per pixel centre, and S x S
    rays inside each pixel on an edge (where what a ray meets changes), so only edges pay for smoothing"""

    def __init__(self, ctx, cam, pts, pad, ss, reach):
        self.r, self.u, self.v = _cam_axes(cam)
        self.cam = cam
        P = np.array(pts)
        X = cam.x + (P @ self.r) * cam.k
        Y = cam.y + (P @ self.u) * cam.k
        Z = P @ self.v
        self.x0, self.x1 = math.floor(X.min() - pad * cam.k - 3), math.ceil(X.max() + pad * cam.k + 3)
        self.y0, self.y1 = math.floor(Y.min() - pad * cam.k - 3), math.ceil(Y.max() + pad * cam.k + 3)
        m = ctx.get_matrix()
        self.dev = max(1e-3, math.hypot(m.xx, m.yx))       # device pixels per user unit (a preview draws smaller)
        self.W = max(1, int((self.x1 - self.x0) * self.dev))
        self.H = max(1, int((self.y1 - self.y0) * self.dev))
        self.S = ss
        self.ztop = Z.max() + pad + reach
        self.span = self.ztop - (Z.min() - pad - reach)

    def rays(self, px, py):
        """ray origins for device-pixel coordinates (floats, relative to the box)"""
        sx = (self.x0 + px / self.dev - self.cam.x) / self.cam.k
        sy = (self.y0 + py / self.dev - self.cam.y) / self.cam.k
        return sx[:, None] * self.r + sy[:, None] * self.u + self.ztop * self.v

    def trace(self, origin, fields, eps):
        """march each ray toward the scene: which field it meets first (-1 none), the hit points, their depth"""
        N = len(origin)
        tz = np.zeros(N)
        alive = np.ones(N, bool)
        hit = np.full(N, -1, np.int16)
        for _ in range(100):
            idx = np.nonzero(alive)[0]
            if len(idx) == 0:
                break
            Q = origin[idx] - tz[idx, None] * self.v
            D = np.stack([f(Q) for f in fields])
            j = np.argmin(D, axis=0)
            dmin = D[j, np.arange(len(idx))]
            done = dmin < eps
            hit[idx[done]] = j[done]
            tz[idx] += np.maximum(dmin, eps * 0.5)
            alive[idx[done | (tz[idx] > self.span)]] = False
        return hit, origin - tz[:, None] * self.v, self.ztop - tz

    def shade(self, fields, eps, colour):
        """colour(hit, points, depth, pixel_ids) -> N x 4 straight colours; traced once per pixel, then S x S times
        in the pixels where the first pass changes from one neighbour to the next. Returns H x W x 4 premultiplied"""
        H_, W_, S = self.H, self.W, self.S
        if C.LOG is not None:                               # the film is only being measured: nobody sees these pixels
            return np.zeros((H_, W_, 4))
        py, px = np.mgrid[0:H_, 0:W_]
        px, py = px.ravel() + 0.5, py.ravel() + 0.5
        hit, Q, z = self.trace(self.rays(px, py), fields, eps)
        ids = np.arange(H_ * W_)
        col = colour(hit, Q, z, ids)
        key = (hit.astype(np.int64) * 7919 + np.round(col[:, 0] * 255).astype(np.int64) * 3
               + np.round(col[:, 3] * 255).astype(np.int64)).reshape(H_, W_)
        edge = np.zeros((H_, W_), bool)
        edge[:, 1:] |= key[:, 1:] != key[:, :-1]
        edge[:, :-1] |= key[:, 1:] != key[:, :-1]
        edge[1:, :] |= key[1:, :] != key[:-1, :]
        edge[:-1, :] |= key[1:, :] != key[:-1, :]
        out = np.concatenate([col[:, :3] * col[:, 3:4], col[:, 3:4]], axis=1)
        e = np.nonzero(edge.ravel())[0]
        if len(e) and S > 1:
            o = (np.arange(S) + 0.5) / S - 0.5
            oy, ox = np.meshgrid(o, o, indexing='ij')
            spx = (px[e][:, None] + ox.ravel()[None]).ravel()
            spy = (py[e][:, None] + oy.ravel()[None]).ravel()
            h2, Q2, z2 = self.trace(self.rays(spx, spy), fields, eps)
            c2 = colour(h2, Q2, z2, np.repeat(e, S * S))
            pm = np.concatenate([c2[:, :3] * c2[:, 3:4], c2[:, 3:4]], axis=1).reshape(len(e), S * S, 4).mean(axis=1)
            out[e] = pm
        return out.reshape(H_, W_, 4)

    def paint(self, ctx, pm):
        """pm: H x W x 4 premultiplied colours, painted at the box"""
        H_, W_ = self.H, self.W
        stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_ARGB32, W_)
        data = np.zeros((H_, stride // 4, 4), np.uint8)
        for c_, src in ((0, 2), (1, 1), (2, 0), (3, 3)):
            data[:, :W_, c_] = np.clip(pm[..., src] * 255 + 0.5, 0, 255)
        img = cairo.ImageSurface.create_for_data(bytearray(data.tobytes()), cairo.FORMAT_ARGB32, W_, H_, stride)
        ctx.save()
        ctx.translate(self.x0, self.y0)
        ctx.scale(1 / self.dev, 1 / self.dev)
        ctx.set_source_surface(img, 0, 0)
        ctx.paint()
        ctx.restore()


def _rgba(c):
    return tuple(c[:4]) if len(c) >= 4 else (*c[:3], 1.0)


def render(ctx, cam, hd, occluders=(), col=(0.8, 0.6, 0.45, 1.0), ss=3, groove=None, ink=None, ink_w=None):
    """Trace the hand (and the things that can cover it) for every pixel it may cover and paint the hand where it is
    the nearest surface: what it holds, a sleeve or the body passed as occluders hide it where they are in front.
    col: the skin. groove: the hairline between fingers (default a step darker than the skin). ink: an outline
    colour for outlined brands (default: the brand's ink when it outlines, else none), ink_w: its width in device px.
    Returns the hand's box."""
    pts = []
    for _, p in hd.parts():
        pts += list(p.pts()[0])
    G = _Grid(ctx, cam, pts, 0.12 * hd.L, ss, hd.L * 0.6)
    fields = [hd.sdf] + [o.sdf for o in occluders]
    s = look.S()
    if ink is None and getattr(s, 'outline', 0) > 0:
        ink = s.ink
    groove = _rgba(groove or C.shade(col, -0.075))
    skin = _rgba(col)
    # a hairline where two fingers (or a finger and the thumb) lie side by side, or a finger lies over the palm with
    # a step in depth: found by tracing a ray a line's width to each side and comparing what it meets
    lw = max(0.7, 0.012 * hd.L * cam.k) / cam.k * 0.5        # half the hairline, in head units
    lw_ink = (max(1.4, getattr(s, 'outline', 2) * 0.6) / cam.k * 0.5) if ink is not None else 0.0
    if ink is not None and ink_w:                            # it lies inside the hand's edge, so all of it is needed
        lw_ink = ink_w * 0.8 / G.dev / cam.k
    step = 0.03 * hd.L

    def colour(hit, Q, z, _ids):
        out = np.zeros((len(hit), 4))
        m = hit == 0
        if not m.any():
            return out
        out[m] = skin
        q = Q[m]
        _, g = hd.sdf(q, groups=True)
        mark = np.zeros(len(q), bool)
        inked = np.zeros(len(q), bool)
        for dvec in (G.r, -G.r, G.u, -G.u):
            for w_, tgt in ((lw, 'g'), (lw_ink, 'i')):
                if w_ <= 0:
                    continue
                o = q + dvec * w_ + G.v * hd.L
                h2, p2, _ = G.trace(o, fields, 0.0025 * hd.L)
                if tgt == 'i':
                    inked |= h2 != 0
                    continue
                hh = h2 == 0
                if not hh.any():
                    continue
                _, g2 = hd.sdf(p2, groups=True)
                diff = hh & (g2 != g) & (np.abs(p2 @ G.v - q @ G.v) > step)
                side = hh & (g2 != g) & (g2 >= 2) & (g >= 2)
                mark |= diff | side
        sub = out[m]
        sub[mark] = groove
        if ink is not None:
            sub[inked] = _rgba(ink)
        out[m] = sub
        return out
    pm = G.shade(fields, 0.0025 * hd.L, colour)
    G.paint(ctx, pm)
    return (G.x0, G.y0, G.x1 - G.x0, G.y1 - G.y0)


def draw_thing(ctx, cam, obj, col, occluders=(), ss=3, light=(-0.45, -0.35, -0.82), size=None):
    """Trace a held thing that has no drawing of its own (a pen) in flat colour: lit faces the colour, faces turned
    from the light a step darker. Things that hide it go in occluders."""
    pts, rr = obj.pts()
    size = size or max(rr * 4, 0.05)
    G = _Grid(ctx, cam, pts, rr + 0.02, ss, size)
    fields = [obj.sdf] + [o.sdf for o in occluders]
    lit_c, dark_c = _rgba(col), _rgba(C.shade(col, -0.12))

    def colour(hit, Q, z, _ids):
        out = np.zeros((len(hit), 4))
        m = hit == 0
        if m.any():
            q = Q[m]
            e = 1e-3
            n = np.stack([(obj.sdf(q + d) - obj.sdf(q - d)) for d in np.eye(3) * e], axis=1)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            sub = np.tile(dark_c, (len(q), 1))
            sub[n @ _n(light) > -0.15] = lit_c
            out[m] = sub
        return out
    G.paint(ctx, G.shade(fields, 0.0015 * size, colour))


COVER_ON = True
LAST_COVER = None


class HandShape:
    """a hand as a shape like the others (sdf and pts), for cover()"""

    def __init__(self, hd):
        self.hd = hd

    def sdf(self, P):
        """signed distance from each point of P (N x 3) to the hand: negative inside"""
        return self.hd.sdf(P)

    def pts(self):
        """points spread over the hand (for bounds)"""
        pts, r = [], 0.0
        for _, p in self.hd.parts():
            q, rr = p.pts()
            pts += list(q)
            r = max(r, rr)
        return pts, r


def cover(ctx, cam, draw, own, others, pad, ss=3):
    """Draw a held thing and its hand (draw(ctx)) over a body already drawn, and let the body show through wherever
    the body is in front: every pixel is traced against the drawn things (own) and the body's shapes (others: a
    sleeve, the arms, the torso, the head); where a body shape is met first, the drawing is masked out, so a sleeve
    or a chest in front of a mug or a hand covers it there and nowhere else (owner, 14 Dec: "some hands in front when
    should be behind, some mugs in front when should be behind, arm"). The body shapes are a little thinner than
    drawn, so the cut never opens a hole where the body is not drawn."""
    global LAST_COVER
    pts = []
    for o in own:
        pts += [np.asarray(p, float) for p in o.pts()[0]]
    reach = max([o.pts()[1] for o in own] + [pad])
    G = _Grid(ctx, cam, pts, pad + reach, ss, pad * 4 + reach)
    fields = [o.sdf for o in own] + [o.sdf for o in others]
    n_own = len(own)

    def colour(hit, Q, z, _ids):
        out = np.ones((len(hit), 4))
        out[hit >= n_own, 3] = 0.0
        return out
    m = G.shade(fields, 0.002 * max(reach, 0.05), colour)[..., 3]
    LAST_COVER = dict(grid=G, mask=m)
    if not COVER_ON:          # only for the self-test that proves the order check catches a missing cover
        draw(ctx)
        return
    ctx.push_group()
    draw(ctx)
    ctx.pop_group_to_source()
    H_, W_ = G.H, G.W
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, W_)
    data = np.zeros((H_, stride), np.uint8)
    data[:, :W_] = np.clip(m * 255 + 0.5, 0, 255)
    img = cairo.ImageSurface.create_for_data(bytearray(data.tobytes()), cairo.FORMAT_A8, W_, H_, stride)
    ctx.save()
    ctx.translate(G.x0, G.y0)
    ctx.scale(1 / G.dev, 1 / G.dev)
    ctx.mask_surface(img, 0, 0)
    ctx.restore()


def palm_point(hd):
    """the middle of the palm (3D)"""
    return hd.at(0.27, 0.0, 0.0)
