"""Things that hang, trail and flap, in the flat look: ropes, cables and chains, flags and bunting, a windsock, a cape
and a scarf on a person, ribbons and streamers, a kite with its tail, a sign that swings on two chains, a pendant lamp
and a tassel. Each one moves with what it hangs from: it lags when its anchor starts, swings on past a stop, and
settles; the wind blows them all from one field with gusts on a clock.

    from motionkit import cloth as K
    wind = K.Wind(1400, gusts=0.6, seed=3)                     # px/s to the right; gusts on a seeded clock
    flag = K.Flag(500, 980, 640, wind=wind)                     # a pole on the ground at (500, 980), 640 tall
    flag.draw(ctx, t)                                           # the pole and the flag that flies from it
    rope = K.Rope((300, 400), lambda t: (x(t), 420), 700)       # 700 px of rope; it hangs in a catenary and swings
    rope.draw(ctx, t, 'rope')                                   # when the moving end stops ('rope', 'cable', 'chain')
    sign = K.Sign((800, 300), (1100, 300), 260, 150, knocks=[(2.0, (900, 0, 0))])
    sign.draw(ctx, t, face=lambda ctx, w, h: ...)               # the board's face is drawn in its own w x h box
    cape = K.Cape(lambda t: K.rig('pop-sam', x(t), 980, 560, pose=walk(t), yaw=0))
    K.wear(ctx, t, [cape], 'pop-sam', x(t), 980, 560, pose=walk(t), yaw=0)   # the person with the cape, in depth order

Every one is a small simulation (points kept at their distances, pins, gravity, the wind, things they must not pass
through), stepped at a fixed 1/240 s from a known start a little before t0, so a frame's shape comes from t alone:
the same t gives the same pixels in any process and in any order (the states are cached on the way). loop=L makes
the shape repeat every L seconds (the first frame equals the last): the anchors and the wind must repeat too
(Wind(loop=L)), and the last part of each cycle is blended into the next.

    python -m motionkit.cloth out/cloth/cloth.png   # the review sheets (strips of moments per thing) and the checks

Checks, each with a self-test that proves it catches a broken case: every segment keeps its length, a pinned end
stays on its anchor, it settles after a move, a loop closes, the same t gives the same shape in a fresh process, and
nothing passes through the pole or the body it hangs on.
"""
import math, os, zlib
import numpy as np
import cairo
from . import core as C
from . import style, look

G = 2400.0          # px/s2 at 1080p: a 2.3 m flag pole is about 700 px
DT = 1 / 240        # s: the fixed step of every simulation here
CHECKPOINT = 48     # steps between cached states (0.2 s)
LIGHT = np.array([-0.42, -0.72, 0.55])
LIGHT = LIGHT / np.linalg.norm(LIGHT)       # toward the light: up, left, and toward the camera
BANDS = (0.28, 0.72)                        # the shade value (0 away from the light .. 1 facing it) of the band lines


def _u(seed, *a):
    """a fixed random number in 0..1 from a seed and a key (zlib.crc32: the same in every process)"""
    return zlib.crc32(repr((seed,) + a).encode()) / 4294967296.0


def _fn(p):
    """an anchor as a function of t: a point (x, y) or (x, y, z), or a function of t returning one"""
    if callable(p):
        return lambda t: _v3(p(t))
    v = _v3(p)
    return lambda t: v


def _v3(p):
    p = tuple(float(c) for c in p)
    return np.array(p if len(p) == 3 else p + (0.0,))


def _S():
    return look.S()


def tone(name):
    """a colour by name: the brand's own if it names it, else a scene tone (wood, metal, ...) mixed from the brand"""
    if not isinstance(name, str):
        return name
    s = _S()
    if name in s.colors:
        return s.colors[name]
    from . import scenes
    return scenes.tone(name)


# ---------------------------------------------------------------------------------------------------- the wind
class Wind:
    """one wind for a shot: speed px/s (a number or a function of t) blowing along `angle` degrees (0 to the right,
    180 to the left, + a little upward), with gusts on a seeded clock (`gusts` = how much stronger a gust is, one
    about every `every` s, `gust_len` long) that travel across the picture at `travel` px/s, and a little turbulence.
    loop=L: the gusts and the turbulence repeat every L seconds. at(t, P) gives the air's velocity at points P."""

    def __init__(self, speed=0.0, angle=0.0, gusts=0.5, every=2.6, gust_len=1.3, turb=0.18, travel=1400.0, seed=1,
                 loop=None, z=0.12):
        self.speed = speed if callable(speed) else (lambda t, s=float(speed): s)
        a = math.radians(angle)
        d = np.array([math.cos(a), -math.sin(a), z])
        self.dir = d / np.linalg.norm(d)
        self.gusts, self.gust_len, self.turb, self.travel = gusts, gust_len, turb, travel
        self.seed, self.loop = seed, loop
        if loop:
            self.n_gust = max(1, round(loop / every))
            every = loop / self.n_gust
        self.every = every
        r = lambda *k: _u(seed, 'turb', *k)
        f = lambda hz: (max(1, round(hz * loop)) / loop if loop else hz) * C.TAU
        # three axes, two waves each: (amplitude, angular speed, phase, x and y wavenumbers)
        self.waves = [[(0.6 + 0.4 * r(ax, i, 0), f(0.35 + 0.9 * r(ax, i, 1)), C.TAU * r(ax, i, 2),
                        (r(ax, i, 3) - 0.5) * 0.004, (r(ax, i, 4) - 0.5) * 0.004) for i in range(2)] for ax in range(3)]

    def gust(self, t):
        """the gust's strength at time t (an array of times works): 0 between gusts, up to about 1 in one"""
        t = np.asarray(t, dtype=float)
        out = np.zeros_like(t)
        if self.gusts <= 0:
            return out
        if self.loop:
            L, n = self.loop, self.n_gust
            tm = np.mod(t, L)
            for i in range(n):
                ti = (i + 0.15 + 0.5 * _u(self.seed, 'g', i, 0)) * self.every
                di = self.gust_len * (0.7 + 0.6 * _u(self.seed, 'g', i, 1))
                si = 0.65 + 0.35 * _u(self.seed, 'g', i, 2)
                for k in (-1, 0, 1):
                    out += si * _bump((tm - ti - k * L) / di)
            return out
        lo = int(math.floor(float(np.min(t)) / self.every)) - 2
        hi = int(math.floor(float(np.max(t)) / self.every)) + 1
        for i in range(lo, hi + 1):
            ti = (i + 0.15 + 0.5 * _u(self.seed, 'g', i, 0)) * self.every
            di = self.gust_len * (0.7 + 0.6 * _u(self.seed, 'g', i, 1))
            si = 0.65 + 0.35 * _u(self.seed, 'g', i, 2)
            out += si * _bump((t - ti) / di)
        return out

    def at(self, t, P):
        """the air's velocity (px/s) at time t at the points P (an (n, 3) array): the base wind, its gusts (which
        reach a point later the further downwind it is) and the turbulence"""
        P = np.atleast_2d(P)
        s = self.speed(t)
        if s == 0:
            return np.zeros((len(P), 3))
        te = t - (P[:, 0] * self.dir[0] + P[:, 1] * self.dir[1]) / self.travel
        g = 1.0 + self.gusts * self.gust(te)
        V = np.outer(g * s, self.dir)
        if self.turb:
            for ax in range(3):
                w = np.zeros(len(P))
                for a, om, ph, kx, ky in self.waves[ax]:
                    w += a * np.sin(om * te + ph + kx * P[:, 0] + ky * P[:, 1])
                V[:, ax] += s * self.turb * w * (0.8 if ax == 0 else 0.6)
        return V


def _bump(x):
    """a gust's shape over 0..1: a quick rise, a slower fall, 0 outside"""
    x = np.asarray(x, dtype=float)
    inside = (x > 0) & (x < 1)
    y = np.where(inside, np.sin(math.pi * np.clip(x, 0, 1) ** 0.6) ** 2, 0.0)
    return y


def gust(t, at, length=1.5, base=0.0, peak=1500.0):
    """a wind speed for Wind(speed=...): base, rising quickly to base + peak in a gust that starts at `at` and lasts
    `length` s, then falling back slowly (a scalar t gives a float)"""
    return base + peak * float(_bump((t - at) / length))


CALM = Wind(0.0)


# ---------------------------------------------------------------------------------------------------- colliders
class Capsule:
    """a thing the cloth may not pass through: a round rod from a to b (points or functions of t), r px thick
    (a pole, a limb). A sphere when b is None."""

    def __init__(self, a, b=None, r=10.0):
        self.a, self.b, self.r = _fn(a), (_fn(b) if b is not None else None), float(r)

    def push(self, t, X, gap=1.0):
        """move the points of X that are inside out to the surface (in place); returns how many were inside"""
        a = self.a(t)
        if self.b is None:
            Q = np.broadcast_to(a, X.shape)
        else:
            b = self.b(t)
            ab = b - a
            L2 = max(float(ab @ ab), 1e-9)
            u = np.clip((X - a) @ ab / L2, 0, 1)
            Q = a + u[:, None] * ab
        D = X - Q
        d = np.sqrt((D * D).sum(1))
        R = self.r + gap
        bad = d < R
        if bad.any():
            nrm = D[bad] / np.maximum(d[bad], 1e-6)[:, None]
            nrm[d[bad] < 1e-6] = (0.0, 0.0, -1.0)
            X[bad] = Q[bad] + nrm * R
        return int(bad.sum())

    def push_links(self, t, X, I, J, w, gap=1.0):
        """move the links I-J (index arrays) that pass inside the rod out of it, each end by its share (only ends that
        may move, by their weights w): a link wrapped round a thin pole cannot cut through it"""
        a = self.a(t)
        b = self.b(t) if self.b is not None else a + np.array([0.0, 1.0, 0.0])
        d = (b - a) / max(float(np.linalg.norm(b - a)), 1e-9)
        P, Q = X[I] - a, X[J] - a
        P = P - (P @ d)[:, None] * d                       # across the rod's axis
        Q = Q - (Q @ d)[:, None] * d
        E = Q - P
        u = np.clip(-(P * E).sum(1) / np.maximum((E * E).sum(1), 1e-9), 0, 1)
        Cp = P + E * u[:, None]
        dist = np.sqrt((Cp * Cp).sum(1))
        R = self.r + gap
        bad = dist < R
        if not bad.any():
            return
        u, Cp, dist = u[bad], Cp[bad], dist[bad]
        n = Cp / np.maximum(dist, 1e-6)[:, None]
        delta = (R - dist)[:, None] * n
        wi, wj = w[I[bad]], w[J[bad]]
        ci, cj = (1 - u) * (wi > 0), u * (wj > 0)
        k = 1.0 / np.maximum(ci * ci + cj * cj, 1e-6)
        X[I[bad]] += delta * (ci * k)[:, None]
        X[J[bad]] += delta * (cj * k)[:, None]

    def dist(self, t, X):
        """the distance of points X from the rod's surface (negative inside)"""
        a = self.a(t)
        if self.b is None:
            return np.sqrt(((X - a) ** 2).sum(1)) - self.r
        b = self.b(t)
        ab = b - a
        u = np.clip((X - a) @ ab / max(float(ab @ ab), 1e-9), 0, 1)
        return np.sqrt(((X - (a + u[:, None] * ab)) ** 2).sum(1)) - self.r


class Floor:
    """the ground (or a table top) at y: nothing hangs through it"""

    def __init__(self, y):
        self.y = float(y)

    def push(self, t, X, gap=0.0):
        """lift the points of X below the floor onto it (in place)"""
        bad = X[:, 1] > self.y - gap
        X[bad, 1] = self.y - gap
        return int(bad.sum())

    def dist(self, t, X):
        """the height of points X above the floor"""
        return self.y - X[:, 1]


# ---------------------------------------------------------------------------------------------------- the solver
class Sim:
    """the stepper every thing here shares: points (n, 3) with inverse masses w (0 = pinned), groups of distance
    constraints (I, J, rest, stiffness; no point twice in one group, so a group is solved at once), pins (indices
    and a function of t giving their places), forces (accel), colliders, knocks (t, dv, weights). Stepped at DT from
    s0 = t0 - warm, with extra damping in the warm-up so the thing is at rest (or flying steadily) by t0."""

    iters = 10
    damp = 0.5          # 1/s: the air's general damping
    gravity = 1.0       # share of G

    def _init(self, X0, w, groups, pins, colliders=(), t0=0.0, warm=1.5, loop=None, knocks=()):
        self.X0 = np.array(X0, dtype=float)
        self.w = np.array(w, dtype=float)
        self.groups = [g if isinstance(g, _Slices) else (np.asarray(g[0]), np.asarray(g[1]),
                                                          np.asarray(g[2], dtype=float), float(g[3]))
                       for g in groups if (g.n if isinstance(g, _Slices) else len(g[0]))]
        self._prep()
        self.pin_idx, self.pin_fn = pins
        self.colliders = list(colliders)
        self.t0, self.warm, self.loop = float(t0), float(warm), loop
        if loop:
            self.warm = max(self.warm, 1.0) + 0.0
        self.s0 = round((self.t0 - self.warm) / DT) * DT
        self.knocks = [(float(tk), np.asarray(dv, dtype=float), (None if wts is None else np.asarray(wts, dtype=float)))
                       for tk, dv, wts in (k if len(k) == 3 else (k[0], k[1], None) for k in knocks)]
        self._ck = {}
        self._cur = None

    # -- forces and constraints (a thing overrides accel and hook) --
    def accel(self, t, X, V):
        """the acceleration of every point: gravity here; a thing adds its wind"""
        A = np.zeros_like(X)
        A[:, 1] = G * self.gravity
        return A

    def hook(self, t, X):
        """a thing's own constraint, applied after each pass (in place); nothing here"""

    def _prep(self):
        """the constraint groups with their weights worked out once, the slices bound to the solver's buffer"""
        self._buf = np.zeros_like(self.X0)
        self._g = []
        for g in self.groups:
            if isinstance(g, _Slices):
                g.weigh(self.w)
                g.bind(self._buf)
                self._g.append(g)
            else:
                self._g.append(_Pairs(*g, self.w))

    tethers = None      # (anchor indices, point indices, longest): a point never further from its anchor than that

    def tether(self, anchors, points, longest):
        """keep each point within `longest` px of its anchor (its length along the cloth from a pinned edge): the
        long-range links that stop a cloth stretching under its own weight and a strong wind"""
        self.tethers = (np.asarray(anchors), np.asarray(points), np.asarray(longest, dtype=float))

    def _tether(self, B):
        A, Pp, Lm = self.tethers
        D = B[Pp] - B[A]
        L = np.sqrt((D * D).sum(1))
        over = L > Lm
        if over.any():
            B[Pp[over]] = B[A[over]] + D[over] * (Lm[over] / L[over])[:, None]

    def _solve(self, X, t, n=None):
        """project X (any array of the points) onto the constraints, n passes"""
        B = self._buf
        B[...] = X
        n = self.iters if n is None else n
        pins = len(self.pin_idx)
        P = self.pin_fn(t) if pins else None
        for it in range(n):
            for g in self._g:
                if g.k >= 0.5 or it % 2 == 0:              # the soft bending links every other pass
                    g.apply(B)
            if pins:
                B[self.pin_idx] = P
            if self.tethers is not None:
                self._tether(B)
            self.hook(t, B)
            if it >= n - 3:
                for c in self.colliders:
                    c.push(t, B)
                self.hook(t, B)
                if pins:
                    B[self.pin_idx] = P
        X[...] = B

    def _step(self, X, Xp, n):
        t = self.s0 + n * DT
        V = (X - Xp) / DT
        A = self.accel(t, X, V)
        a = t - self.s0
        damp = self.damp + (14.0 * (1 - a / self.warm) ** 2 if a < self.warm else 0.0)
        Xn = X + (X - Xp) * max(0.0, 1 - damp * DT) + A * (DT * DT)
        for tk, dv, wts in self.knocks:            # a knock: a sudden change of speed at its step
            if t < tk <= t + DT:
                Xn += (dv[None, :] if wts is None else wts[:, None] * dv[None, :]) * DT * (self.w > 0)[:, None]
        self._solve(Xn, t + DT)
        return Xn, X

    def _state(self, n):
        """the points at step n (and at step n - 1), from the cache or stepped on from the nearest cached state"""
        n = max(0, int(n))
        near = (n // CHECKPOINT) * CHECKPOINT                # a cached state nearer than the current one is used
        if self._cur is None or self._cur[0] > n or (self._cur[0] < near and near in self._ck):
            ks = [k for k in self._ck if k <= n]
            if ks:
                k = max(ks)
                X, Xp = self._ck[k]
                self._cur = (k, X.copy(), Xp.copy())
            else:
                X = self.X0.copy()
                if len(self.pin_idx):
                    X[self.pin_idx] = self.pin_fn(self.s0)
                self._ck[0] = (X.copy(), X.copy())
                self._cur = (0, X.copy(), X.copy())
        k, X, Xp = self._cur
        while k < n:
            X, Xp = self._step(X, Xp, k)
            k += 1
            if k % CHECKPOINT == 0 and k not in self._ck:
                self._ck[k] = (X.copy(), Xp.copy())
        self._cur = (k, X, Xp)
        return X, Xp

    def raw(self, t):
        """the simulated points at time t (between two steps: the mix of both)"""
        f = (t - self.s0) / DT
        n = int(math.floor(f + 1e-6))
        fr = f - n
        if n < 0:
            n, fr = 0, 0.0
        X = self._state(n)[0].copy()
        if fr > 1e-6:
            X1 = self._state(n + 1)[0]
            X = X + (X1 - X) * fr
        return X

    def at(self, t):
        """the points (n, 3) at time t: x, y on the screen, z toward the camera. With loop=L, a cycle from t0 + L
        whose last part is blended into the cycle before, so at(t0 + L) == at(t0) exactly"""
        if not self.loop:
            return self.raw(t)
        L = float(self.loop)
        u = (t - self.t0) % L
        A = self.raw(self.t0 + L + u)
        wl = min(0.6, L * 0.3)
        b = C.smooth(C.clamp((u - (L - wl)) / wl))
        X = A if b <= 0 else A * (1 - b) + self.raw(self.t0 + u) * b
        self._solve(X, self.t0 + L + u, 4)
        return X

    def vel(self, t):
        """the points' velocities (px/s) at time t"""
        return (self.at(t + DT) - self.at(t)) / DT

    def segments(self):
        """every full-strength distance constraint as (I, J, rest) arrays, for the checks"""
        out = [(g.I, g.J, g.R) if isinstance(g, _Slices) else g[:3] for g in self.groups
               if (g.k if isinstance(g, _Slices) else g[3]) >= 0.99]
        return tuple(np.concatenate([o[m] for o in out]) for m in range(3))


class _Pairs:
    """a group of distance constraints by point indices (no point twice)"""

    def __init__(self, I, J, R, k, w):
        self.I, self.J, self.R = I, J, R
        ws = w[I] + w[J]
        self.k = k
        self.kw = np.where(ws > 0, k / np.where(ws > 0, ws, 1.0), 0.0)
        self.wI, self.wJ = w[I][:, None], w[J][:, None]

    def apply(self, X):
        """one pass: move each pair toward its rest length, by their weights"""
        I, J = self.I, self.J
        D = X[J] - X[I]
        L = np.sqrt(np.einsum('ij,ij->i', D, D))
        corr = D * ((1.0 - self.R / np.maximum(L, 1e-9)) * self.kw)[:, None]
        X[I] += corr * self.wI
        X[J] -= corr * self.wJ


class _Slices:
    """a group of distance constraints between two strided views of a grid of points (shape), a and b slice tuples:
    the same as _Pairs, without gathering (much faster for ropes and cloth)"""

    def __init__(self, shape, a, b, rest_pts, k):
        self.shape, self.a, self.b, self.k = tuple(shape), a, b, float(k)
        ix = np.arange(int(np.prod(shape))).reshape(shape)
        self.I, self.J = ix[a].ravel(), ix[b].ravel()
        self.n = len(self.I)
        Rp = np.asarray(rest_pts, dtype=float).reshape(-1, 3)
        self.R = np.sqrt(((Rp[self.J] - Rp[self.I]) ** 2).sum(1))
        self.Rg = self.R.reshape(ix[a].shape)

    def weigh(self, w):
        """the weights of both ends (0 for a pinned point)"""
        W = w[:int(np.prod(self.shape))].reshape(self.shape)          # the grid may be the first points only
        wa, wb = W[self.a], W[self.b]
        ws = wa + wb
        self.kw = np.where(ws > 0, self.k / np.where(ws > 0, ws, 1.0), 0.0)
        self.kwR = self.kw * self.Rg
        self.ones = bool(np.all(wa == 1.0) and np.all(wb == 1.0))
        self.wa, self.wb = wa[..., None], wb[..., None]

    def bind(self, buf):
        """the two views into the solver's buffer, made once"""
        G = buf[:int(np.prod(self.shape))].reshape(self.shape + (3,))
        self.A, self.B = G[self.a], G[self.b]
        self.sub = 'ij,ij->i' if len(self.A.shape) == 2 else 'ijk,ijk->ij'

    def apply(self, X=None):
        """one pass on the bound views"""
        A, B = self.A, self.B
        D = B - A
        L = np.sqrt(np.einsum(self.sub, D, D)) + 1e-9
        c = D * (self.kw - self.kwR / L)[..., None]
        if self.ones:
            A += c
            B -= c
        else:
            A += c * self.wa
            B -= c * self.wb


def _chain_slices(n, pts, k=1.0, skip=1):
    """the even and odd links of a chain of n points as slice groups (skip=2: the links from i to i + 2)"""
    out = []
    step = 2 * skip
    for o in range(step if skip > 1 else 2):
        if skip == 1:
            a, b = slice(o, n - 1, 2), slice(o + 1, n, 2)
        else:
            a, b = slice(o, n - skip, step), slice(o + skip, n, step)
        g = _Slices((n,), (a,), (b,), pts, k)
        if g.n:
            out.append(g)
    return out


def _grid_slices(nv, nu, pts, bend=0.0, shear=0.9):
    """the constraint groups of a cloth grid: along, across, both diagonals, and skip-one links to bend"""
    out = []
    sh = (nv, nu)
    for o in (0, 1):
        out.append(_Slices(sh, (slice(None), slice(o, nu - 1, 2)), (slice(None), slice(o + 1, nu, 2)), pts, 1.0))
        out.append(_Slices(sh, (slice(o, nv - 1, 2), slice(None)), (slice(o + 1, nv, 2), slice(None)), pts, 1.0))
    for o in (0, 1):
        out.append(_Slices(sh, (slice(0, nv - 1), slice(o, nu - 1, 2)), (slice(1, nv), slice(o + 1, nu, 2)), pts, shear))
        out.append(_Slices(sh, (slice(0, nv - 1), slice(o + 1, nu, 2)), (slice(1, nv), slice(o, nu - 1, 2)), pts, shear))
    if bend > 0:
        for o in range(4):
            out.append(_Slices(sh, (slice(None), slice(o, nu - 2, 4)), (slice(None), slice(o + 2, nu, 4)), pts, bend))
            out.append(_Slices(sh, (slice(o, nv - 2, 4), slice(None)), (slice(o + 2, nv, 4), slice(None)), pts, bend))
    return [g for g in out if g.n]


def _alt(I, J, R, k=1.0):
    """split constraints along a chain into two groups (even and odd) so no point is in a group twice"""
    I, J, R = np.asarray(I), np.asarray(J), np.asarray(R, dtype=float)
    idx = np.arange(len(I))
    return [(I[idx % 2 == 0], J[idx % 2 == 0], R[idx % 2 == 0], k), (I[idx % 2 == 1], J[idx % 2 == 1], R[idx % 2 == 1], k)]


def _alt4(I, J, R, k):
    """split skip-one constraints (i, i + 2) into groups with no point twice"""
    I, J, R = np.asarray(I), np.asarray(J), np.asarray(R, dtype=float)
    idx = np.arange(len(I))
    return [(I[(idx % 4) // 2 == g], J[(idx % 4) // 2 == g], R[(idx % 4) // 2 == g], k) for g in (0, 1)]


# ---------------------------------------------------------------------------------------------------- catenary
def catenary(p, q, length, n=24):
    """n + 1 points of a rope of `length` hanging between p and q (x, y on the screen, y down; optional z), spaced
    evenly along it. A rope shorter than the gap is drawn straight."""
    p, q = _v3(p), _v3(q)
    d = q - p
    h = math.hypot(d[0], d[2])
    v = -d[1]                                   # rise from p to q (y up)
    if length <= math.hypot(h, v) * 1.0005:
        return np.array([p + d * i / n for i in range(n + 1)])
    if h < 1e-6:                                # one above the other: the rope folds down between them
        lo = max(p[1], q[1])
        drop = (length - abs(d[1])) / 2
        pts = []
        for i in range(n + 1):
            s = length * i / n
            y = p[1] + s if s < drop + max(0, q[1] - p[1]) else None
            pts.append(s)
        out = []
        for s in pts:
            down = (lo - p[1]) + drop
            y = p[1] + s if s <= down else p[1] + down - (s - down)
            out.append(np.array([p[0], y, p[2]]))
        return np.array(out)
    target = math.sqrt(length ** 2 - v ** 2)
    lo_a, hi_a = 1e-3, 1e7                      # solve 2 a sinh(h / 2a) = sqrt(L^2 - v^2) for a
    for _ in range(200):
        a = math.sqrt(lo_a * hi_a)
        f = 2 * a * math.sinh(min(h / (2 * a), 700)) - target
        if f > 0:
            lo_a = a
        else:
            hi_a = a
    a = math.sqrt(lo_a * hi_a)
    # x1 = horizontal offset of the lowest point from p: v = a (cosh((h - x1)/a) - cosh(-x1/a))
    xm = h / 2 - a * math.asinh(v / (2 * a * math.sinh(h / (2 * a))))
    yfun = lambda x: a * math.cosh((x - xm) / a)          # y up, up to a constant
    arc = lambda x: a * math.sinh((x - xm) / a)           # arc length from the lowest point, signed
    s0 = arc(0.0)
    hor = np.array([d[0], 0.0, d[2]]) / h
    out = []
    for i in range(n + 1):
        s = s0 + length * i / n
        x = xm + a * math.asinh(s / a)
        y_up = yfun(x) - yfun(0.0)
        out.append(p + hor * x + np.array([0.0, -y_up, 0.0]))
    out[-1] = q.copy()
    return np.array(out)


# ---------------------------------------------------------------------------------------------------- a rope
class Rope(Sim):
    """a rope, a string, a cable or a chain of `length` px in n segments from anchor a to anchor b (points or
    functions of t; b=None leaves the end free). It starts hanging at rest (a catenary between the anchors), lags when
    an anchor moves, swings on past a stop and settles. wind=Wind(...) blows it (drag: how much), stiff 0..1 bends it
    less (a cable), end = the free end's weight in points (a bob, a lamp), colliders = things it may not pass through,
    knocks = [(t, (vx, vy, vz)), ...] a sudden push to every point (or [(t, dv, weights)])."""

    def __init__(self, a, b=None, length=400.0, n=20, t0=0.0, warm=1.5, wind=None, drag=1.0, stiff=0.0, end=1.0,
                 colliders=(), knocks=(), loop=None, damp=1.0, iters=12):
        self.a, self.b = _fn(a), (_fn(b) if b is not None else None)
        self.length, self.n, self.wind, self.drag, self.stiff = float(length), int(n), wind or CALM, drag, stiff
        self.damp, self.iters = damp, iters
        s0 = round((t0 - warm) / DT) * DT
        pa = self.a(s0)
        if self.b is not None:
            X0 = catenary(pa, self.b(s0), self.length, self.n)
        else:
            X0 = np.array([pa + np.array([0.0, self.length * i / self.n, 0.0]) for i in range(self.n + 1)])
        w = np.ones(self.n + 1)
        w[0] = 0.0
        if self.b is not None:
            w[-1] = 0.0
        else:
            w[-1] = 1.0 / max(end, 1e-3)
        seg = self.length / self.n
        line = np.array([[0.0, seg * i, 0.0] for i in range(self.n + 1)])       # the rope laid straight: its rest
        groups = _chain_slices(self.n + 1, line)
        if stiff > 0 and self.n > 2:
            groups += _chain_slices(self.n + 1, line, 0.25 * stiff, skip=2)
        if self.b is not None:
            pins = (np.array([0, self.n]), lambda t: np.array([self.a(t), self.b(t)]))
        else:
            pins = (np.array([0]), lambda t: self.a(t)[None, :])
        self._init(X0, w, groups, pins, colliders, t0, warm, loop, knocks)

    def accel(self, t, X, V):
        """gravity and the wind's drag across the rope (along it, a tenth as much)"""
        A = Sim.accel(self, t, X, V)
        if self.drag:
            rel = self.wind.at(t, X) - V
            T = np.zeros_like(X)
            T[1:-1] = X[2:] - X[:-2]
            T[0], T[-1] = X[1] - X[0], X[-1] - X[-2]
            T /= np.maximum(np.sqrt((T * T).sum(1)), 1e-9)[:, None]
            along = (rel * T).sum(1)[:, None] * T
            A += self.drag * ((rel - along) + 0.1 * along)
        return A

    def draw(self, ctx, t, kind='rope', w=None, col=None):
        """draw it at time t: kind 'rope' (twisted strands), 'cable', 'string' (thin), 'chain' (links) or 'beads'"""
        draw_strand(ctx, self.at(t), kind, w, col)


# ---------------------------------------------------------------------------------------------------- a sheet
class Sheet(Sim):
    """a piece of cloth: a grid of nu x nv points laid out by `rest` ((nv, nu, 3) px, the cloth flat and unstretched;
    `start` its first place, default rest), with pins = (point indices, function of t giving their places). It keeps
    its lengths along, across and on the diagonals, and bends a little (bend 0..1). The wind presses on its faces
    (press: how much), so a flag flaps and a cape fills; drag pulls it along with the air."""

    def __init__(self, rest, pins, start=None, wind=None, press=3.0, drag=0.25, bend=0.08, colliders=(), knocks=(),
                 t0=0.0, warm=1.5, loop=None, w=None, damp=0.6, iters=6):
        rest = np.asarray(rest, dtype=float)
        self.nv, self.nu = rest.shape[:2]
        self.wind, self.press, self.drag = wind or CALM, press, drag
        self.damp, self.iters = damp, iters
        nu, nv = self.nu, self.nv
        R = rest.reshape(-1, 3)
        groups = _grid_slices(nv, nu, R, bend)
        wts = np.ones(nu * nv) if w is None else np.asarray(w, dtype=float).reshape(-1).copy()
        pidx = np.asarray(pins[0])
        wts[pidx] = 0.0
        X0 = R.copy() if start is None else np.asarray(start, dtype=float).reshape(-1, 3)
        self._init(X0, wts, groups, (pidx, pins[1]), colliders, t0, warm, loop, knocks)

    def _column_tethers(self, rest, nu, nv, top=None):
        """tether every point to the pinned point at the top of its column (top: the column's anchor index)"""
        R = np.asarray(rest, dtype=float).reshape(nv, nu, 3)
        seg = np.sqrt(((R[1:] - R[:-1]) ** 2).sum(-1))
        cum = np.concatenate([np.zeros((1, nu)), np.cumsum(seg, 0)])
        A, Pp, Lm = [], [], []
        for j in range(1, nv):
            for i in range(nu):
                A.append(i if top is None else top[i])
                Pp.append(j * nu + i)
                Lm.append(cum[j, i] * 1.01)
        self.tether(A, Pp, Lm)

    def normals(self, X):
        """the unit normal at every point of the grid (across x down), (nv, nu, 3)"""
        P = X.reshape(self.nv, self.nu, 3)
        du = np.zeros_like(P)
        dv = np.zeros_like(P)
        du[:, 1:-1] = P[:, 2:] - P[:, :-2]
        du[:, 0], du[:, -1] = P[:, 1] - P[:, 0], P[:, -1] - P[:, -2]
        dv[1:-1] = P[2:] - P[:-2]
        dv[0], dv[-1] = P[1] - P[0], P[-1] - P[-2]
        N = np.cross(du, dv)
        return N / np.maximum(np.sqrt((N * N).sum(-1)), 1e-9)[..., None]

    def accel(self, t, X, V):
        """gravity, the wind pressing on the faces, and its drag"""
        A = Sim.accel(self, t, X, V)
        if self.press or self.drag:
            rel = self.wind.at(t, X) - V
            if self.press:
                N = self.normals(X).reshape(-1, 3)
                A += self.press * (N * rel).sum(1)[:, None] * N
            if self.drag:
                A += self.drag * rel
        return A

    def grid(self, t):
        """the points at time t as an (nv, nu, 3) grid"""
        return self.at(t).reshape(self.nv, self.nu, 3)


# ---------------------------------------------------------------------------------------------------- drawing
def _dev(ctx, px=0.7):
    """px device pixels in the current user units (a seam cover that stays thin at any render scale)"""
    dx, dy = ctx.device_to_user_distance(px, 0)
    return math.hypot(dx, dy)


def smooth_path(ctx, pts, new=True):
    """path: a smooth curve through the points (x, y) (Catmull-Rom as cubic Beziers)"""
    P = [(float(p[0]), float(p[1])) for p in pts]
    if new:
        ctx.new_path()
    if len(P) < 2:
        return
    ctx.move_to(*P[0])
    if len(P) == 2:
        ctx.line_to(*P[1])
        return
    for i in range(len(P) - 1):
        p0 = P[i - 1] if i > 0 else P[i]
        p1, p2 = P[i], P[i + 1]
        p3 = P[i + 2] if i + 2 < len(P) else P[i + 1]
        ctx.curve_to(p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                     p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])


def _resample(P, step):
    """points every `step` px along a polyline (x, y): (positions, unit tangents)"""
    P = np.asarray(P, dtype=float)[:, :2]
    d = np.sqrt(((P[1:] - P[:-1]) ** 2).sum(1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-6:
        return P[:1], np.array([[0.0, 1.0]])
    q = np.arange(step / 2, s[-1], step)
    x = np.interp(q, s, P[:, 0])
    y = np.interp(q, s, P[:, 1])
    tx = np.gradient(np.interp(q, s, P[:, 0])) if len(q) > 1 else np.array([P[-1, 0] - P[0, 0]])
    ty = np.gradient(np.interp(q, s, P[:, 1])) if len(q) > 1 else np.array([P[-1, 1] - P[0, 1]])
    n = np.maximum(np.hypot(tx, ty), 1e-9)
    return np.stack([x, y], 1), np.stack([tx / n, ty / n], 1)


def draw_strand(ctx, X, kind='rope', w=None, col=None):
    """draw a line of points (from a Rope, or catenary()) as kind 'rope' (twisted strands), 'cable' (smooth, with a
    sheen), 'string' (thin), 'chain' (links, face-on and edge-on in turn) or 'beads'; w = its thickness px"""
    s = _S()
    P = np.asarray(X, dtype=float)[:, :2]
    if kind == 'chain':
        w = w or 9.0
        c = tone(col or 'metal')
        dark, lit = C.mixc(c, s.ink, 0.45), C.mixc(c, s.paper, 0.5)
        pitch = w * 1.55
        Q, T = _resample(P, pitch)
        for i, ((x, y), (tx, ty)) in enumerate(zip(Q, T)):
            a = math.atan2(ty, tx)
            with C.at(ctx, x, y, rot=a):
                if i % 2 == 0:
                    ctx.new_path(); C.rrect(ctx, -w * 1.15, -w * 0.62, w * 2.3, w * 1.24, w * 0.62)
                    C.stroke(ctx, dark, w * 0.42)
                    ctx.new_path(); C.rrect(ctx, -w * 1.15, -w * 0.62, w * 2.3, w * 1.24, w * 0.62)
                    C.stroke(ctx, c, w * 0.26)
                    ctx.new_path(); ctx.move_to(-w * 0.5, -w * 0.62); ctx.line_to(w * 0.4, -w * 0.62)
                    C.stroke(ctx, lit, w * 0.12)
                else:
                    C.line(ctx, [(-w * 1.05, 0), (w * 1.05, 0)], dark, w * 0.5)
                    C.line(ctx, [(-w * 0.95, -w * 0.06), (w * 0.95, -w * 0.06)], c, w * 0.26)
        return
    if kind == 'beads':
        w = w or 8.0
        c = tone(col or 'accent')
        Q, _ = _resample(P, w * 2.1)
        for x, y in Q:
            C.circle(ctx, x, y, w, C.mixc(c, s.ink, 0.25))
            C.circle(ctx, x - w * 0.2, y - w * 0.2, w * 0.78, c)
            C.circle(ctx, x - w * 0.38, y - w * 0.38, w * 0.26, C.alpha(s.paper, 0.6))
        return
    if kind == 'string':
        w = w or 2.6
        look.ink(ctx, lambda: smooth_path(ctx, P, new=False), lw=w, col=col or C.mixc(s.ink, s.muted, 0.35))
        return
    w = w or (6.0 if kind == 'cable' else 11.0)
    c = tone(col or ('ink' if kind == 'cable' else _rope_col()))
    if kind == 'cable':
        c = C.mixc(c, s.muted, 0.25) if col is None else c
    look.ink(ctx, lambda: smooth_path(ctx, P, new=False), lw=w, col=c)
    Q, T = _resample(P, max(w * 0.9, 3.0))
    if len(Q) < 2:
        return
    Nrm = np.stack([-T[:, 1], T[:, 0]], 1)
    up = np.where((Nrm @ np.array([-0.45, -0.9]))[:, None] > 0, Nrm, -Nrm)        # the side toward the light
    if kind == 'cable':
        H = Q + up * w * 0.2
        C.line(ctx, H.tolist(), C.alpha(s.paper, 0.32), w * 0.26)
        return
    dark = C.mixc(c, s.ink, 0.32)
    ctx.new_path()
    for (x, y), (tx, ty), (nx, ny) in zip(Q, T, up):       # the twist: short slanted marks across the rope
        ctx.move_to(x - nx * w * 0.42 - tx * w * 0.28, y - ny * w * 0.42 - ty * w * 0.28)
        ctx.line_to(x + nx * w * 0.42 + tx * w * 0.28, y + ny * w * 0.42 + ty * w * 0.28)
    C.stroke(ctx, dark, max(w * 0.16, 1.2))
    H = Q + up * w * 0.22
    C.line(ctx, H.tolist(), C.alpha(s.paper, 0.25), w * 0.18)


def _rope_col():
    s = _S()
    return C.mixc(C.mixc(s.accent, tone('wood'), 0.55), s.paper, 0.15)


def _clip(poly, c, th):
    """split a convex polygon (rows of attributes) by attribute c at th: (the part below, the part at or above)"""
    lo, hi = [], []
    n = len(poly)
    for i in range(n):
        P, Q = poly[i], poly[(i + 1) % n]
        pv, qv = P[c] - th, Q[c] - th
        (hi if pv >= 0 else lo).append(P)
        if (pv >= 0) != (qv >= 0):
            k = pv / (pv - qv)
            R = [p + (q - p) * k for p, q in zip(P, Q)]
            lo.append(R)
            hi.append(R)
    return lo, hi


class Design:
    """what is printed on a cloth, as fields over its (u, v) (0..1 across, 0..1 down) whose signs pick a colour:
    plain front and back colours here; Stripes and Emblem add to it. colour(classes, front) -> a colour"""

    def __init__(self, front='primary', back=None):
        self.front, self.back = front, back

    def fields(self, U, V, aspect):
        """the scalar fields (k, nv, nu) whose zero lines split the colours"""
        return np.zeros((0,) + U.shape)

    def colour(self, cls, front):
        """the colour of a piece from the signs of its fields"""
        return tone(self.front if front or self.back is None else self.back)


class Stripes(Design):
    """bands of colour across a cloth: cols in order along `axis` ('v' down, 'u' across); back=None mirrors them"""

    def __init__(self, cols=('primary', 'paper', 'primary'), axis='v', back=None, widths=None):
        Design.__init__(self, cols[0], back)
        self.cols, self.axis = list(cols), axis
        w = np.array(widths if widths is not None else [1.0] * len(cols), dtype=float)
        self.edges = np.cumsum(w)[:-1] / w.sum()

    def fields(self, U, V, aspect):
        """one field per stripe edge"""
        A = V if self.axis == 'v' else U
        return np.array([A - e for e in self.edges]) if len(self.edges) else np.zeros((0,) + U.shape)

    def colour(self, cls, front):
        """the stripe the piece is in"""
        if not front and self.back is not None:
            return tone(self.back)
        return tone(self.cols[int(sum(1 for c in cls[:len(self.edges)] if c))])


class Emblem(Design):
    """a shape printed on another design: shape 'disc', 'ring', 'star', 'diamond', 'bar' or 'chevron', at (cu, cv),
    r = its size as a share of the cloth's height, in colour col"""

    def __init__(self, under, shape='disc', cu=0.5, cv=0.5, r=0.3, col='paper', ring_col=None):
        Design.__init__(self, under.front, under.back)
        self.under, self.shape, self.c, self.r, self.col = under, shape, (cu, cv), r, col
        self.ring_col = ring_col

    def fields(self, U, V, aspect):
        """the field of the design under it, then this shape's (and a ring's inner edge)"""
        x = (U - self.c[0]) * aspect
        y = V - self.c[1]
        r = self.r
        if self.shape == 'disc':
            f = [r - np.hypot(x, y)]
        elif self.shape == 'ring':
            d = np.hypot(x, y)
            f = [r - d, d - r * 0.62]
        elif self.shape == 'diamond':
            f = [r - (np.abs(x) + np.abs(y))]
        elif self.shape == 'bar':
            f = [r * 0.45 - np.abs(y)]
        elif self.shape == 'chevron':
            f = [r * 0.35 - np.abs(y + np.abs(x) * 0.8 - r * 0.3)]
        else:                                       # a five-pointed star: the signed distance to its outline
            pts = [((r if i % 2 == 0 else r * 0.42) * math.cos(-math.pi / 2 + i * math.pi / 5),
                    (r if i % 2 == 0 else r * 0.42) * math.sin(-math.pi / 2 + i * math.pi / 5)) for i in range(10)]
            f = [_poly_field(x, y, pts)]
        return np.concatenate([self.under.fields(U, V, aspect), np.array(f)])

    def colour(self, cls, front):
        """inside the shape: its colour (a ring's middle: the colour under it)"""
        n = len(cls) - (2 if self.shape == 'ring' else 1)
        inside = cls[n] and (self.shape != 'ring' or cls[n + 1])
        if inside and (front or self.under.back is None):
            return tone(self.col)
        return self.under.colour(cls[:n], front)


def _poly_field(x, y, pts):
    """the signed distance from points (x, y arrays) to a closed polygon's outline: + inside, - outside"""
    d = np.full(x.shape, np.inf)
    inside = np.zeros(x.shape, dtype=bool)
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by) = pts[i], pts[(i + 1) % n]
        ex, ey = bx - ax, by - ay
        u = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.minimum(d, np.hypot(x - ax - u * ex, y - ay - u * ey))
        cross = ((ay > y) != (by > y)) & (x < ax + (y - ay) * ex / (by - ay + 1e-12))
        inside ^= cross
    return np.where(inside, d, -d)


def _subdiv(P, axis):
    """the grid with a new row between every two along `axis`, on a smooth curve through them (4-point scheme)"""
    P = np.moveaxis(P, axis, 0)
    n = P.shape[0]
    if n < 2:
        return np.moveaxis(P, 0, axis)
    E = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]])
    mid = (-E[:-3] + 9 * E[1:-2] + 9 * E[2:-1] - E[3:]) / 16
    out = np.empty((2 * n - 1,) + P.shape[1:])
    out[0::2] = P
    out[1::2] = mid
    return np.moveaxis(out, 0, axis)


def fine(P, k=1):
    """a cloth grid (nv, nu, 3) made k times twice as fine, on smooth curves (for drawing)"""
    for _ in range(k):
        P = _subdiv(_subdiv(P, 0), 1)
    return P


def _shade(c, band):
    s = _S()
    return (C.mixc(c, s.ink, 0.34), C.mixc(c, s.ink, 0.17), c, C.mixc(c, s.paper, 0.2))[band]


def draw_sheet(ctx, P, design=None, aspect=1.0, flat=False, zmin=None, zmax=None, uv=None, back_dark=0.12, fine_k=None):
    """paint a cloth grid P (nv, nu, 3) back to front: each triangle in its design's colours, on the side the
    camera sees (the back darker by back_dark), in flat bands of shade by how it faces the light. zmin/zmax draw only
    the triangles whose middle is in that depth range (to put a pole or a body between). fine_k: how many times to
    make the grid twice as fine for drawing (default: when its cells are over 12 px on the screen)."""
    design = design or Design()
    P = np.asarray(P, dtype=float)
    if fine_k is None:
        cell = np.sqrt(((P[1:, 1:, :2] - P[:-1, :-1, :2]) ** 2).sum(-1)).mean() if min(P.shape[:2]) > 1 else 0
        fine_k = 1 if cell > 12 else 0
    nv0, nu0 = P.shape[:2]
    if fine_k:
        P = fine(P, fine_k)
    nv, nu = P.shape[:2]
    if uv is None:
        U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
    else:
        U, V = uv
        if fine_k:
            U, V = fine(np.stack([U, V, U * 0], -1), fine_k)[..., :2].transpose(2, 0, 1)
    F = design.fields(U, V, aspect)
    k = len(F)
    du = np.zeros_like(P); dv = np.zeros_like(P)
    du[:, 1:-1] = P[:, 2:] - P[:, :-2]; du[:, 0] = P[:, 1] - P[:, 0]; du[:, -1] = P[:, -1] - P[:, -2]
    dv[1:-1] = P[2:] - P[:-2]; dv[0] = P[1] - P[0]; dv[-1] = P[-1] - P[-2]
    N = np.cross(du, dv)
    N /= np.maximum(np.sqrt((N * N).sum(-1)), 1e-9)[..., None]
    S_ = N @ LIGHT                                         # the shade of the front side at every point
    if min(nu, nv) > 2:                                    # softened a little, so the bands are folds, not specks
        Sm = S_.copy()
        Sm[1:-1, 1:-1] = (S_[1:-1, 1:-1] * 4 + S_[:-2, 1:-1] + S_[2:, 1:-1] + S_[1:-1, :-2] + S_[1:-1, 2:]) / 8
        S_ = Sm
    # the triangles, two a cell
    ix = np.arange(nv * nu).reshape(nv, nu)
    a_, b_, c_, d_ = ix[:-1, :-1].ravel(), ix[:-1, 1:].ravel(), ix[1:, 1:].ravel(), ix[1:, :-1].ravel()
    T = np.concatenate([np.stack([a_, b_, c_], 1), np.stack([a_, c_, d_], 1)])
    Pf = P.reshape(-1, 3)
    Z = Pf[T, 2].mean(1)
    keep = np.ones(len(T), dtype=bool)
    if zmin is not None:
        keep &= Z >= zmin
    if zmax is not None:
        keep &= Z < zmax
    X2 = Pf[T][:, :, :2]
    area = (X2[:, 1, 0] - X2[:, 0, 0]) * (X2[:, 2, 1] - X2[:, 0, 1]) - (X2[:, 1, 1] - X2[:, 0, 1]) * (X2[:, 2, 0] - X2[:, 0, 0])
    nz = np.cross(Pf[T[:, 1]] - Pf[T[:, 0]], Pf[T[:, 2]] - Pf[T[:, 0]])[:, 2]
    keep &= np.abs(area) > 1e-6
    front = nz >= 0
    sg = np.where(front, 1.0, -1.0)
    Sv = S_.reshape(-1)[T] * sg[:, None]                   # the shade of the side seen, at the 3 corners
    TH = (-0.15, BANDS[0], BANDS[1])
    band = np.zeros_like(Sv, dtype=int)
    if not flat:
        for th in TH:
            band += (Sv >= th)
    cls = np.zeros(Sv.shape, dtype=np.int64)
    Ff = F.reshape(k, -1) if k else None
    for m in range(k):
        cls |= (Ff[m][T] >= 0).astype(np.int64) << m
    same = (band.min(1) == band.max(1)) & (cls.min(1) == cls.max(1))
    order = np.argsort(Z, kind='stable')
    order = order[keep[order]]
    lw = _dev(ctx)
    ink = _S().ink
    cache = {}

    def colour(bits, fr, bd):
        key = (bits, fr, bd)
        c = cache.get(key)
        if c is None:
            c = design.colour(tuple(bool(bits >> m & 1) for m in range(k)), fr)
            if not fr and back_dark:
                c = C.mixc(c, ink, back_dark)
            if not flat:
                c = _shade(c, bd)
            cache[key] = c
        return c

    items = []                                             # (depth bin, colour, points): drawn sorted by both
    zb = np.floor(Z / 6.0).astype(int).tolist()            # 6 px layers: in one, folds rarely overlap, so a
    cid = {}                                               # layer's pieces of one colour fill as one shape
    X2l = X2.tolist()
    same_l, front_l = same.tolist(), front.tolist()
    band_l, cls_l = band[:, 0].tolist(), cls[:, 0].tolist()
    for ti in order.tolist():
        if same_l[ti]:
            col = colour(cls_l[ti], front_l[ti], band_l[ti])
            items.append((zb[ti], cid.setdefault(col, len(cid)), col, X2l[ti]))
            continue
        t3 = T[ti]
        poly = [[X2l[ti][q][0], X2l[ti][q][1], float(Sv[ti][q])] + [float(Ff[m][t3[q]]) for m in range(k)] for q in range(3)]
        pieces = [poly]
        for m in range(k):                                 # split by the design's lines
            nxt = []
            for pc_ in pieces:
                lo, hi = _clip(pc_, 3 + m, 0.0)
                nxt += [x for x in (lo, hi) if len(x) >= 3]
            pieces = nxt
        if not flat:
            for th in TH:                                  # split by the bands of shade
                nxt = []
                for pc_ in pieces:
                    lo, hi = _clip(pc_, 2, th)
                    nxt += [x for x in (lo, hi) if len(x) >= 3]
                pieces = nxt
        for pc_ in pieces:
            n_ = len(pc_)
            mid = [sum(r[m] for r in pc_) / n_ for m in range(3 + k)]
            bits = sum(1 << m for m in range(k) if mid[3 + m] >= 0)
            bd = 0 if flat else sum(1 for th in TH if mid[2] >= th)
            col = colour(bits, front_l[ti], bd)
            items.append((zb[ti], cid.setdefault(col, len(cid)), col, [(r[0], r[1]) for r in pc_]))
    items.sort(key=lambda it: (it[0], it[1]))
    cur = None
    for _, _, col, pts in items:
        if col is not cur:
            if cur is not None:
                _run_paint(ctx, cur, lw)
            ctx.new_path()
            cur = col
        ar = sum(pts[i][0] * pts[i - 1][1] - pts[i - 1][0] * pts[i][1] for i in range(len(pts)))
        if ar < 0:                                         # one winding for all, so a run fills as one shape
            pts = pts[::-1]
        ctx.move_to(pts[0][0], pts[0][1])
        for q in pts[1:]:
            ctx.line_to(q[0], q[1])
        ctx.close_path()
    if cur is not None:
        _run_paint(ctx, cur, lw)


def _run_paint(ctx, col, lw):
    """fill the path in one colour and stroke it thinly in the same colour (it covers the seams between runs)"""
    C.src(ctx, col)
    ctx.fill_preserve()
    ctx.set_line_width(lw)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.stroke()

def outline_sheet(ctx, P, lw=None):
    """the brand's outline round a cloth grid's edge (only when the brand draws outlines)"""
    s = _S()
    if not getattr(s, 'outline', 0) and lw is None:
        return
    E = np.concatenate([P[0, :, :2], P[:, -1, :2], P[-1, ::-1, :2], P[::-1, 0, :2]])
    look.ink(ctx, lambda: (C.poly(ctx, E.tolist())), lw=lw)


# ---------------------------------------------------------------------------------------------------- poles
def pole(ctx, x, y, top, r, col='metal', finial=True, base=True):
    """a round pole standing on (x, y) up to `top`, r px thick, with a ball on top and a foot (lit from the left)"""
    s = _S()
    c = tone(col)
    look.block(ctx, lambda: C.rrect(ctx, x - r, top, 2 * r, y - top, min(r, 6)), c, shadow=False)
    C.rect(ctx, x - r * 0.55, top + r, r * 0.45, y - top - r * 2, C.mixc(c, s.paper, 0.45), r * 0.22)
    C.rect(ctx, x + r * 0.25, top + r, r * 0.6, y - top - r * 2, C.mixc(c, s.ink, 0.18), r * 0.3)
    if finial:
        look.block(ctx, lambda: ctx.arc(x, top - r * 1.1, r * 1.55, 0, C.TAU), C.mixc(tone('accent'), c, 0.25), shadow=False)
        C.circle(ctx, x - r * 0.5, top - r * 1.6, r * 0.45, C.alpha(s.paper, 0.55))
    if base:
        look.block(ctx, lambda: C.rrect(ctx, x - r * 2.6, y - r * 1.4, r * 5.2, r * 1.6, r * 0.5), C.mixc(c, s.ink, 0.2),
                   shadow=False)


class Flag:
    """a flag on a pole: the pole stands on (x, y), h px tall; the flag (w x fh px) is hoisted at its top on rings
    that turn round the pole, flies with the wind, flaps, and wraps round the pole when the air goes still. design: a
    Design (Stripes, Emblem ...) or a colour name. side: the side it starts on (default: downwind)."""

    def __init__(self, x, y, h, w=None, fh=None, wind=None, design='primary', side=None, pole_col='metal', t0=0.0,
                 warm=2.5, loop=None, nu=19, nv=12, knocks=(), press=3.4, r=None, bend=0.35):
        self.x, self.y, self.h = float(x), float(y), float(h)
        self.w = float(w or h * 0.52)
        self.fh = float(fh or self.w * 0.64)
        self.r = float(r or max(5.0, h * 0.011))
        self.top = self.y - self.h + self.r * 2.6
        self.wind = wind or CALM
        self.design = Design(design) if isinstance(design, str) else design
        self.pole_col = pole_col
        side = side if side is not None else (1.0 if self.wind.dir[0] >= 0 else -1.0)
        self.side = side
        U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
        rest = np.stack([self.x + side * (self.r + U * self.w), self.top + V * self.fh, np.zeros_like(U)], -1)
        if side < 0:                                   # keep the cloth's front toward the camera on either side
            rest = rest[:, ::-1]
        self.hoist = 0 if side > 0 else nu - 1
        self.ring_y = self.top + np.linspace(0, 1, nv) * self.fh
        w_ = np.ones((nv, nu))
        w_[:, self.hoist] = 0.0
        self.sheet = Sheet(rest, (np.array([], dtype=int), None), wind=self.wind, press=press, drag=0.25, bend=bend,
                           colliders=[Capsule((self.x, self.y), (self.x, self.top - self.r * 3), self.r)],
                           knocks=knocks, t0=t0, warm=warm, loop=loop, w=w_)
        hz = np.arange(nv) * nu + self.hoist
        nb = np.arange(nv) * nu + (1 if side > 0 else nu - 2)
        sh, rr, xx, ry = self.sheet, self.r, self.x, self.ring_y

        ix = np.arange(nv * nu).reshape(nv, nu)
        LI = np.concatenate([ix[:, :-1].ravel(), ix[:-1, :].ravel()])      # every link along and across: a flag that
        LJ = np.concatenate([ix[:, 1:].ravel(), ix[1:, :].ravel()])        # wraps the pole wraps it on a slant too
        pole_c = sh.colliders[0]

        def rings(t, X):
            pole_c.push_links(t, X, LI, LJ, sh.w)
            d = X[nb][:, [0, 2]] - np.array([xx, 0.0])
            n = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)
            X[hz, 0] = xx + d[:, 0] / n * rr
            X[hz, 2] = d[:, 1] / n * rr
            X[hz, 1] = ry
        sh.hook = rings
        self.hz = hz

    def at(self, t):
        """the flag's points at t as a (nv, nu, 3) grid"""
        return self.sheet.grid(t)

    def draw(self, ctx, t):
        """the pole, the flag in front of or behind it, and the rings"""
        P = self.at(t)
        asp = self.w / self.fh
        draw_sheet(ctx, P, self.design, asp, zmax=-self.r * 0.5)
        pole(ctx, self.x, self.y, self.y - self.h, self.r, self.pole_col)
        draw_sheet(ctx, P, self.design, asp, zmin=-self.r * 0.5)
        outline_sheet(ctx, P)
        s = _S()
        hz = P[:, self.hoist]
        for j in (0, len(hz) - 1):                         # the two rings that hold it to the pole
            C.rect(ctx, self.x - self.r * 1.35, hz[j][1] - self.r * 0.5, self.r * 2.7, self.r * 1.0,
                   C.mixc(tone(self.pole_col), s.ink, 0.45), self.r * 0.45)
        return P


class Banner:
    """a banner that hangs from a bar (a street-lamp banner, a shop's cloth sign): its top is tied along the bar from
    (x - w/2, y) to (x + w/2, y), h px long; tied=True ties its bottom corners to a second bar too, so it only billows.
    It sways and fills in the wind's gusts."""

    def __init__(self, x, y, w, h, wind=None, design='secondary', tied=False, t0=0.0, warm=2.0, loop=None, nu=11,
                 nv=14, knocks=(), press=2.6, bend=0.3, bar=None):
        self.x, self.y, self.w, self.h, self.tied = float(x), float(y), float(w), float(h), tied
        self.design = Design(design) if isinstance(design, str) else design
        self.bar = bar if bar is not None else (lambda t: (0.0, 0.0))
        U, V = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv))
        rest = np.stack([self.x - self.w / 2 + U * self.w, self.y + V * self.h, np.zeros_like(U)], -1)
        top = list(range(nu))
        if tied:
            top += [(nv - 1) * nu, nv * nu - 1]
        idx = np.array(top)
        base = rest.reshape(-1, 3)[idx].copy()
        barf = self.bar

        def pins(t):
            dx, dy = barf(t)
            return base + np.array([dx, dy, 0.0])
        self.sheet = Sheet(rest, (idx, pins), wind=wind, press=press, drag=0.25, bend=bend, knocks=knocks, t0=t0,
                           warm=warm, loop=loop)

    def at(self, t):
        """the banner's points at t (nv, nu, 3)"""
        return self.sheet.grid(t)

    def draw(self, ctx, t, rods='metal'):
        """the cloth and the rod(s) it hangs from"""
        P = self.at(t)
        dx, dy = self.bar(t)
        r = max(4.0, self.w * 0.025)
        draw_sheet(ctx, P, self.design, self.w / self.h)
        outline_sheet(ctx, P)
        c = tone(rods)
        for yy in ([self.y] + ([self.y + self.h] if self.tied else [])):
            look.block(ctx, lambda yy=yy: C.rrect(ctx, self.x + dx - self.w / 2 - r * 3, yy + dy - r, self.w + r * 6, 2 * r, r),
                       c, shadow=False)
            for sx in (-1, 1):
                C.circle(ctx, self.x + dx + sx * (self.w / 2 + r * 3), yy + dy, r * 1.4, C.mixc(c, _S().ink, 0.3))
        return P


class Washing:
    """a washing line from a to b with things pegged on it: items = [(first, cells, h, design), ...], each hanging
    from cells + 1 neighbouring points of the line from point `first`, h px long. The line sags and swings, the wind
    lifts and fills what hangs on it, a peg holds each top corner."""

    def __init__(self, a, b, items=(), n=40, sag=0.05, wind=None, t0=0.0, warm=2.0, loop=None, press=2.2, drag=0.5,
                 bend=0.25):
        pa, pb = _fn(a)(0.0), _fn(b)(0.0)
        length = float(np.linalg.norm(pb - pa)) * (1 + sag)
        self.line = Rope(a, b, length, n=n, t0=t0, warm=warm, wind=wind, drag=0.3, loop=loop, damp=1.2)
        seg = length / n
        X0 = self.line.X0
        self.items = []
        for first, cells, h, design in items:
            nu = int(cells) + 1
            nv = max(4, int(round(h / seg))) + 1
            U, V = np.meshgrid(np.arange(nu) * seg, np.linspace(0, h, nv))
            rest = np.stack([U, V, np.zeros_like(U)], -1)
            top = X0[first:first + nu]
            start = np.stack([top[None, :, 0] + 0 * V, top[None, :, 1] + V, top[None, :, 2] + 0 * V], -1)
            line = self.line
            sh = Sheet(rest, (np.arange(nu), lambda t, f=first, k=nu: line.at(t)[f:f + k]), start=start, wind=wind,
                       press=press, drag=drag, bend=bend, t0=t0, warm=warm, loop=loop)
            sh._column_tethers(rest, nu, nv)
            self.items.append((sh, Design(design) if isinstance(design, str) else design, first, nu, cells * seg / h))

    def draw(self, ctx, t, line_col=None, peg='accent'):
        """the line, then each thing on it with a peg at its two top corners"""
        s = _S()
        X = self.line.at(t)
        draw_strand(ctx, X, 'string', 3.0, line_col or C.mixc(s.paper, s.muted, 0.35))
        for sh, design, first, nu, aspect in self.items:
            draw_sheet(ctx, sh.grid(t), design, aspect)
            for i in (first, first + nu - 1):
                x, y = X[i][0], X[i][1]
                look.block(ctx, lambda x=x, y=y: C.rrect(ctx, x - 5, y - 12, 10, 26, 4), tone(peg), shadow=False)
        return X


# ---------------------------------------------------------------------------------------------------- bunting
class Bunting(Sim):
    """a string of pennants between a and b (points or functions of t): n triangles, each hinged on the string, that
    swing round it in the wind (seen edge-on they shorten), with the string's sag (share of extra length)."""

    def __init__(self, a, b, n=9, sag=0.06, size=None, wind=None, cols=('primary', 'accent', 'secondary', 'soft'),
                 t0=0.0, warm=2.0, loop=None, knocks=(), press=2.4, drag=0.6, damp=0.8):
        self.a, self.b = _fn(a), _fn(b)
        self.nf, self.cols, self.wind, self.press, self.drag, self.damp = n, cols, wind or CALM, press, drag, damp
        s0 = round((t0 - warm) / DT) * DT
        pa, pb = self.a(s0), self.b(s0)
        span = float(np.linalg.norm(pb - pa))
        length = span * (1 + sag)
        ns = 3 * n + 1                                   # segments: a gap, then two under each pennant
        seg = length / ns
        self.fw = 2 * seg
        self.fh = float(size or self.fw * 1.15)
        S0 = catenary(pa, pb, length, ns)
        tips = []
        for i in range(n):
            A, M, B = S0[3 * i + 1], S0[3 * i + 2], S0[3 * i + 3]
            tips.append(M + np.array([0.0, self.fh, 0.0]))
        X0 = np.concatenate([S0, np.array(tips)])
        w = np.concatenate([np.full(ns + 1, 2.0), np.full(n, 1.0)])
        w[0] = w[ns] = 0.0
        self.ns = ns
        line = np.array([[0.0, seg * i, 0.0] for i in range(ns + 1)])
        groups = _chain_slices(ns + 1, line) + _chain_slices(ns + 1, line, 0.05, skip=2)
        T = np.arange(n) + ns + 1
        Aix, Mix, Bix = 3 * np.arange(n) + 1, 3 * np.arange(n) + 2, 3 * np.arange(n) + 3
        side = math.hypot(self.fw / 2, self.fh)
        groups += [(Aix, T, np.full(n, side), 1.0), (Mix, T, np.full(n, self.fh), 1.0), (Bix, T, np.full(n, side), 1.0)]
        self.ix = (Aix, Mix, Bix, T)
        self._init(X0, w, groups, (np.array([0, ns]), lambda t: np.array([self.a(t), self.b(t)])), (), t0, warm, loop,
                   knocks)

    def accel(self, t, X, V):
        """gravity, the wind's drag on the string and its pressure on each pennant's face"""
        A = Sim.accel(self, t, X, V)
        rel = self.wind.at(t, X) - V
        A[:self.ns + 1] += self.drag * rel[:self.ns + 1]
        Ai, Mi, Bi, Ti = self.ix
        Nn = np.cross(X[Bi] - X[Ai], X[Ti] - X[Mi])
        Nn /= np.maximum(np.sqrt((Nn * Nn).sum(1)), 1e-9)[:, None]
        A[Ti] += self.press * (Nn * rel[Ti]).sum(1)[:, None] * Nn + 0.3 * rel[Ti]
        return A

    def draw(self, ctx, t, string='ink'):
        """the string, then each pennant in two halves, each half shaded by how it faces the light"""
        X = self.at(t)
        s = _S()
        draw_strand(ctx, X[:self.ns + 1], 'string', 3.0, C.mixc(tone(string), s.paper, 0.15))
        Ai, Mi, Bi, Ti = self.ix
        items = []
        for i in range(self.nf):
            base = tone(self.cols[i % len(self.cols)])
            for p0, p1 in ((Ai[i], Mi[i]), (Mi[i], Bi[i])):
                tri = X[[p0, p1, Ti[i]]]
                n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                n /= max(np.linalg.norm(n), 1e-9)
                if n[2] < 0:
                    n = -n
                sh = float(n @ LIGHT)
                col = _shade(base, 0 if sh < -0.15 else 1 if sh < BANDS[0] else 2 if sh < BANDS[1] else 3)
                items.append((float(tri[:, 2].mean()), col, tri[:, :2].tolist()))
        lw = _dev(ctx)
        for _, col, pts in sorted(items, key=lambda it: it[0]):
            ctx.new_path()
            C.poly(ctx, pts)
            _run_paint(ctx, col, lw)
        return X


# ---------------------------------------------------------------------------------------------------- windsock
class Windsock(Sim):
    """a striped windsock on a swivel at the top of a pole standing on (x, y), h tall: in a strong wind it flies
    straight and full, in a light one it droops and goes slack, it turns round the pole to follow the wind"""

    def __init__(self, x, y, h, length=None, r0=None, wind=None, n=8, stripes=('alarm', 'paper'), t0=0.0, warm=2.5,
                 loop=None, full=1400.0, knocks=()):
        self.x, self.y, self.h = float(x), float(y), float(h)
        self.length = float(length or h * 0.55)
        self.r0 = float(r0 or self.length * 0.17)
        self.wind, self.full, self.stripes = wind or CALM, float(full), stripes
        self.pr = max(4.0, h * 0.012)
        self.top = self.y - self.h
        self.n = n
        seg = self.length / n
        d = 1.0 if self.wind.dir[0] >= 0 else -1.0
        piv = np.array([self.x + d * self.pr * 1.5, self.top + self.r0, 0.0])
        self.piv = piv
        X0 = np.array([piv + np.array([d * seg * i, 0.0, 0.0]) for i in range(n + 1)])
        w = np.ones(n + 1)
        w[0] = 0.0
        line = np.array([[0.0, seg * i, 0.0] for i in range(n + 1)])
        groups = _chain_slices(n + 1, line) + _chain_slices(n + 1, line, 0.6, skip=2)
        self.drag, self.damp, self.iters = 2.2, 0.8, 10
        self._init(X0, w, groups, (np.array([0]), lambda t: piv[None, :]),
                   [Capsule((self.x, self.y), (self.x, self.top), self.pr + self.r0 * 0.3)], t0, warm, loop, knocks)

    def fill(self, t):
        """how full the sock is at t, 0 (slack) .. 1 (flying full), from the wind's speed at its middle"""
        v = self.wind.at(t, self.piv[None, :])[0]
        return C.smooth(C.clamp((math.hypot(v[0], v[2]) - 150.0) / (self.full - 150.0)))

    def hook(self, t, X):
        """the hoop swivels round the pole but stays level: the first link is horizontal"""
        X[1, 1] = self.piv[1]

    def accel(self, t, X, V):
        """gravity, less as it fills (the air holds it up), and the wind's drag, more as it fills"""
        A = Sim.accel(self, t, X, V)
        f = self.fill(t)
        rel = self.wind.at(t, X) - V
        A += self.drag * (0.35 + 0.65 * f) * rel
        A[:, 1] -= G * 0.45 * f
        return A

    def draw(self, ctx, t, pole_col='metal'):
        """the pole, then the sock's bands from far to near, its open mouth dark inside"""
        X = self.at(t)
        s = _S()
        f = self.fill(t)
        pole(ctx, self.x, self.y, self.top - self.pr * 2, self.pr, pole_col)
        n = self.n
        D = np.zeros_like(X)
        D[1:-1] = X[2:] - X[:-2]
        D[0], D[-1] = X[1] - X[0], X[-1] - X[-2]
        D /= np.maximum(np.sqrt((D * D).sum(1)), 1e-9)[:, None]
        R = np.array([self.r0 * (1 - 0.55 * i / n) * (1.0 if i == 0 else (0.45 + 0.55 * f)) for i in range(n + 1)])

        def ring(i, k=1.0, shift=0.0):
            dx, dy, dz = D[i]
            m = math.hypot(dx, dy)
            px, py = (-dy / m, dx / m) if m > 1e-6 else (1.0, 0.0)
            minor = abs(dz) * R[i] * k
            ex, ey = (dx / m, dy / m) if m > 1e-6 else (0.0, 1.0)
            out = []
            for a in np.linspace(0, C.TAU, 18, endpoint=False):
                out.append((X[i, 0] + px * math.cos(a) * R[i] * k + ex * math.sin(a) * minor + px * shift,
                            X[i, 1] + py * math.cos(a) * R[i] * k + ey * math.sin(a) * minor + py * shift))
            return out
        bands = []
        for i in range(n):
            pts = np.array(ring(i) + ring(i + 1))
            lit = np.array(ring(i, 0.62, -R[i] * 0.28) + ring(i + 1, 0.62, -R[i + 1] * 0.28))
            bands.append((float(X[i:i + 2, 2].mean()), i, _hull(pts), _hull(lit)))
        mouth_far = D[0, 2] > 0                           # the mouth faces away: we see into it only from the tail
        hoop = tone(pole_col)
        if not mouth_far:
            pass
        for z, i, hull, lit in sorted(bands, key=lambda b: b[0]):
            base = tone(self.stripes[i % len(self.stripes)])
            ctx.new_path(); C.poly(ctx, hull); _run_paint(ctx, C.mixc(base, s.ink, 0.22), _dev(ctx))
            ctx.new_path(); C.poly(ctx, lit); _run_paint(ctx, base, _dev(ctx))
        hr = ring(0)
        if D[0, 2] < 0.2:                                 # the hoop, seen from its open side: dark inside
            ctx.new_path(); C.poly(ctx, hr); C.fill(ctx, C.mixc(tone(self.stripes[0]), s.ink, 0.6))
        ctx.new_path(); C.poly(ctx, hr); C.stroke(ctx, C.mixc(hoop, s.ink, 0.35), max(2.0, self.r0 * 0.12))
        C.line(ctx, [(self.x, self.top), (X[0, 0], X[0, 1] - self.r0 * 0.9)], C.mixc(hoop, s.ink, 0.35), max(2.0, self.pr * 0.5))
        return X


def _hull(P):
    """the convex hull of points (x, y), as a list"""
    P = sorted(map(tuple, np.asarray(P).tolist()))
    if len(P) < 3:
        return P
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(P):
        while len(hi) >= 2 and cr(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


# ---------------------------------------------------------------------------------------------------- on a person
def _fig():
    from . import figure
    return figure


def _style_of(build, palette=None, hat=None, collar=None):
    """the build as figure.person() would draw it (with its palette, hat and collar overrides)"""
    import copy
    F = _fig()
    st = F.STYLES[build] if isinstance(build, str) else build
    if hat is not None or collar is not None or palette:
        st = copy.deepcopy(st)
        if hat is not None:
            st['hat'] = hat
        if collar is not None:
            st['collar'] = collar
        for kk, v in (palette or {}).items():
            st['palette'][kk] = v if isinstance(v, str) else '#%02X%02X%02X' % tuple(int(round(c * 255)) for c in v[:3])
    return st


def rig(build, x, y, height, pose='stand', yaw=90.0, palette=None, hat=None, collar=None, **joints):
    """the solved figure.Rig of a person as figure.person(ctx, x, y, height, build, pose, yaw, ...) places them,
    without drawing (no t: the idle noise is left out). A cape or a scarf takes its anchors from it."""
    import copy
    F = _fig()
    st = _style_of(build, palette, hat, collar)
    p = F.named(pose, st, yaw=yaw) if isinstance(pose, str) else copy.deepcopy(pose)
    for kk, v in joints.items():
        p[kk] = {**p[kk], **v} if isinstance(v, dict) and isinstance(p.get(kk), dict) else v
    k = height / F.stature(st)
    p['x'], p['y'], p['yaw'] = (x + (p.get('_shift', 0.0) + p.get('_fwd', 0.0) * math.cos(math.radians(yaw))) * k,
                                y - p.get('_lift', 0.0) * k, yaw)
    return F.Rig(st, p, k)


def world(r, q):
    """a body point (f, s, y in head units, in the trunk's own frame) of a solved rig, in the world: (x, y, z) px"""
    from .figure import trunk_pt
    x, y, d = r.proj(trunk_pt(r, q))
    return np.array([x, y, d * r.k])


def joint(r, name):
    """a joint of a solved rig in the world: (x, y, z) px, z toward the camera"""
    x, y, d = r.proj(r.J[name])
    return np.array([x, y, d * r.k])


def _profile(st, u):
    """the trunk's half width, half depth and forward offset (hu) at height u (0 shoulders .. 1 hips)"""
    prof = st['torso']
    u = np.clip(u, prof[0][0], prof[-1][0])
    us = np.array([p[0] for p in prof])
    return tuple(np.interp(u, us, np.array([p[m] for p in prof])) for m in (1, 2, 3))


class Body:
    """the trunk, neck, head and legs of a person (rig_fn(t) gives a solved figure.Rig, see rig()) as a thing the cloth
    may not pass through: the trunk is the figure's own oval cross-sections, the limbs and neck round rods"""

    def __init__(self, rig_fn, gap=4.0, legs=True, head=True, arms=False):
        self.rig_fn, self.gap, self.legs, self.head, self.arms = rig_fn, gap, legs, head, arms
        self._c = {}

    def rig(self, t):
        """the rig at t (kept for the last few times asked)"""
        key = round(t, 7)
        r = self._c.get(key)
        if r is None:
            if len(self._c) > 64:
                self._c.clear()
            r = self._c[key] = self.rig_fn(t)
        return r

    def _trunk(self, r, X):
        """X in the trunk's own frame: (f, s, y) in hu, and the inverse"""
        th = math.radians(r.p['yaw'])
        a = (X[:, 0] - r.p['x']) / r.k
        b = X[:, 2] / r.k
        f = a * math.cos(th) + b * math.sin(th)
        s_ = -a * math.sin(th) + b * math.cos(th)
        y = (X[:, 1] - r.p['y']) / r.k
        lean = math.radians(r.lean)
        h0, h2 = r.hipC[0], r.hipC[2]
        df, dy = f - h0, y - h2
        f2 = h0 + df * math.cos(-lean) - dy * math.sin(-lean)
        y2 = h2 + df * math.sin(-lean) + dy * math.cos(-lean)
        return f2, s_, y2

    def _back(self, r, f2, s_, y2):
        th = math.radians(r.p['yaw'])
        lean = math.radians(r.lean)
        h0, h2 = r.hipC[0], r.hipC[2]
        df, dy = f2 - h0, y2 - h2
        f = h0 + df * math.cos(lean) - dy * math.sin(lean)
        y = h2 + df * math.sin(lean) + dy * math.cos(lean)
        a = f * math.cos(th) - s_ * math.sin(th)
        b = f * math.sin(th) + s_ * math.cos(th)
        return np.stack([r.p['x'] + a * r.k, r.p['y'] + y * r.k, b * r.k], 1)

    def rods(self, r):
        """the round parts as Capsules (fixed at this rig): legs, neck, head, and arms when asked"""
        B, k = r.st['build'], r.k
        out = []
        if self.legs:
            for nm in 'RL':
                out.append(Capsule(joint(r, 'hip' + nm), joint(r, 'knee' + nm), B['wThigh'] * 0.5 * k))
                out.append(Capsule(joint(r, 'knee' + nm), joint(r, 'ankle' + nm), B['wKnee'] * 0.5 * k))
        out.append(Capsule(joint(r, 'neckB'), joint(r, 'neckT'), B['wNeck'] * 0.62 * k))
        if self.head:
            out.append(Capsule(joint(r, 'headC'), None, B['headRx'] * 0.98 * k))
        if self.arms:
            for nm in 'RL':
                out.append(Capsule(joint(r, 'sh' + nm), joint(r, 'elbow' + nm), B['wUpper'] * 0.5 * k))
                out.append(Capsule(joint(r, 'elbow' + nm), joint(r, 'wrist' + nm), B['wElbow'] * 0.5 * k))
        return out

    def push(self, t, X, gap=None):
        """move the points of X that are inside the body out to its surface (in place); returns how many were"""
        r = self.rig(t)
        g = (self.gap if gap is None else gap) / r.k
        B = r.st['build']
        f, s_, y = self._trunk(r, X)
        shY = r.hipC[2] - B['torso']
        u = (y - shY) / (r.hipC[2] - shY)
        prof = r.st['torso']
        inr = (u >= prof[0][0]) & (u <= prof[-1][0])
        n = 0
        if inr.any():
            W, D, F_ = _profile(r.st, u)
            xh = (f - F_) / (D + g)
            yh = s_ / (W + g)
            rr = np.sqrt(xh * xh + yh * yh)
            bad = inr & (rr < 1)
            if bad.any():
                rb = np.maximum(rr[bad], 1e-6)
                f[bad] = F_[bad] + xh[bad] / rb * (D[bad] + g)
                s_[bad] = yh[bad] / rb * (W[bad] + g)
                X[bad] = self._back(r, f[bad], s_[bad], y[bad])
                n += int(bad.sum())
        for c in self.rods(r):
            n += c.push(t, X, self.gap)
        return n

    def dist(self, t, X):
        """how far points X are outside the body (px; negative inside)"""
        r = self.rig(t)
        B = r.st['build']
        f, s_, y = self._trunk(r, X)
        shY = r.hipC[2] - B['torso']
        u = (y - shY) / (r.hipC[2] - shY)
        prof = r.st['torso']
        inr = (u >= prof[0][0]) & (u <= prof[-1][0])
        W, D, F_ = _profile(r.st, u)
        rr = np.sqrt(((f - F_) / D) ** 2 + (s_ / W) ** 2)
        d = np.where(inr, (rr - 1) * np.minimum(W, D) * r.k, np.inf)
        for c in self.rods(r):
            d = np.minimum(d, c.dist(t, X))
        return d


def _back_dir(r):
    th = math.radians(r.p['yaw'])
    return np.array([-math.cos(th), 0.0, -math.sin(th)])


class Cape(Sheet):
    """a cape on a person: its top is pinned round the back of the shoulders of rig_fn(t) (a solved figure.Rig, see
    rig()), it hangs `length` (share of the person's height), flares to `flare` times its top's width, fills and
    trails when they walk or run (the air they move through), and never passes through their back or legs.
    Draw it with wear(ctx, t, [cape], ...), which puts it behind or in front of the body by the view."""

    def __init__(self, rig_fn, length=0.42, flare=1.55, outer='alarm', lining='primary', wind=None, t0=0.0, warm=1.5,
                 loop=None, nu=11, nv=13, press=3.5, drag=1.0, bend=0.25, knocks=(), gravity=0.7):
        self.rig_fn = rig_fn
        self.body = Body(rig_fn)
        self.outer, self.lining = outer, lining
        s0 = round((t0 - warm) / DT) * DT
        r = self.body.rig(s0)
        B = r.st['build']
        H = _fig().stature(r.st)
        L = length * H                                    # hu
        tops = self._top_q(r, nu)
        arc = np.concatenate([[0.0], np.cumsum([math.hypot(tops[i + 1][0] - tops[i][0], tops[i + 1][1] - tops[i][1])
                                                for i in range(nu - 1)])])
        tw = float(arc[-1])
        U, V = np.meshgrid(arc / tw - 0.5, np.linspace(0, 1, nv))     # across: as the top is spaced round the back
        # each row at least as wide as the back it lies on (the trunk widens under the shoulders), then the flare
        shY = r.hipC[2] - B['torso']
        top_u = (tops[0][2] - shY) / B['torso']
        rows = []
        for v in np.linspace(0, 1, nv):
            uu = top_u + v * L / B['torso']
            Wb, Db, _ = (float(x) for x in _profile(r.st, np.array(min(uu, 1.0))))
            g = 6.0 / r.k
            back = sum(math.hypot((Db + g) * (math.cos(a1) - math.cos(a0)), (Wb + g) * (math.sin(a1) - math.sin(a0)))
                       for a0, a1 in zip(np.linspace(-0.47 * math.pi, 0.47 * math.pi, 24)[:-1],
                                         np.linspace(-0.47 * math.pi, 0.47 * math.pi, 24)[1:])) if uu <= 1.0 else 0.0
            rows.append(max(tw * (1 + (flare - 1) * v), back * 1.04))
        Wd = np.array(rows)[:, None] * np.ones_like(U)
        rest = np.stack([U * Wd, V * L, np.zeros_like(U)], -1) * r.k
        # its first place: straight down behind the back, a little away from it
        f0 = min(q[0] for q in tops) - 0.25
        start = []
        for j in range(nv):
            for i in range(nu):
                q = (f0 - 0.15 * V[j, i], U[j, i] * Wd[j, i], tops[i][2] + V[j, i] * L)
                start.append(world(r, q))
        self.nu_, self.nv_ = nu, nv
        cache = {}
        bodyc = self.body

        def pins(t):
            key = round(t, 7)
            v = cache.get(key)
            if v is None:
                if len(cache) > 64:
                    cache.clear()
                rr = bodyc.rig(t)
                v = cache[key] = np.array([world(rr, q) for q in self._top_q(rr, nu)])
            return v
        Sheet.__init__(self, rest, (np.arange(nu), pins), start=np.array(start), wind=wind, press=press, drag=drag,
                       bend=bend, colliders=[self.body], knocks=knocks, t0=t0, warm=warm, loop=loop)
        self.gravity = gravity                            # light cloth: the air holds some of its weight
        self.iters = 16
        self._column_tethers(rest, nu, nv)
        # the cloth's front is its outside (away from the back)
        P = self.X0.reshape(nv, nu, 3)
        n = np.cross(P[nv // 2, nu // 2 + 1] - P[nv // 2, nu // 2 - 1], P[nv // 2 + 1, nu // 2] - P[nv // 2 - 1, nu // 2])
        self.flip = float(n @ _back_dir(r)) < 0

    def _top_q(self, r, nu):
        """the cape's top edge in the trunk's frame: round the back of the shoulders, just under their top"""
        B = r.st['build']
        W, D, F_ = (float(v) for v in _profile(r.st, np.array(0.04)))
        shY = r.hipC[2] - B['torso']
        out = []
        g = 6.0 / r.k                                     # just outside the body's own gap
        for psi in np.linspace(-0.47 * math.pi, 0.47 * math.pi, nu):
            out.append((F_ - (D + g) * math.cos(psi), (W + g) * math.sin(psi), shY + 0.04 * r.st['build']['torso']))
        return out

    def design(self):
        """the outside and the lining, on the right sides"""
        return Design(self.lining, self.outer) if self.flip else Design(self.outer, self.lining)

    def draw(self, ctx, t, zmin=None, zmax=None):
        """the cape alone (wear() draws it with its person, in depth order)"""
        P = self.grid(t)
        draw_sheet(ctx, P, self.design(), zmin=zmin, zmax=zmax, back_dark=0.0)
        return P


class Scarf:
    """a scarf on a person: a band wrapped round the neck of rig_fn(t) and two tails from a knot (at the back of the
    neck, or 'side'), that trail behind when they run and swing on when they stop. cols: stripes along the scarf."""

    def __init__(self, rig_fn, length=0.36, width=0.3, cols=('accent', 'paper'), stripes=7, knot='back', wind=None,
                 t0=0.0, warm=1.5, loop=None, nv=12, press=0.8, drag=0.9):
        self.rig_fn, self.body = rig_fn, Body(rig_fn, gap=3.0)
        self.cols, self.knot, self.width_hu = cols, knot, width
        s0 = round((t0 - warm) / DT) * DT
        r = self.body.rig(s0)
        H = _fig().stature(r.st)
        self.tails = []
        for i, (ln, off) in enumerate(((length, -0.11), (length * 0.78, 0.11))):
            L = ln * H
            U, V = np.meshgrid(np.array([-0.5, 0.5]), np.linspace(0, 1, nv))
            rest = np.stack([U * width, V * L, np.zeros_like(U)], -1) * r.k
            kq = self._knot_q(r, off)
            start = np.array([world(r, (kq[0] - 0.05 * V[j, i_], kq[1] + U[j, i_] * width, kq[2] + V[j, i_] * L))
                              for j in range(nv) for i_ in range(2)])
            cache = {}
            bodyc = self.body

            def pins(t, off=off, cache=cache):
                key = round(t, 7)
                v = cache.get(key)
                if v is None:
                    if len(cache) > 64:
                        cache.clear()
                    rr = bodyc.rig(t)
                    kq = self._knot_q(rr, off)
                    v = cache[key] = np.array([world(rr, (kq[0], kq[1] - width / 2, kq[2])),
                                               world(rr, (kq[0], kq[1] + width / 2, kq[2]))])
                return v
            sh = Sheet(rest, (np.array([0, 1]), pins), start=start, wind=wind, press=press, drag=drag, bend=0.4,
                       colliders=[self.body], t0=t0, warm=warm, loop=loop)
            sh.iters = 8
            sh._column_tethers(rest, 2, nv)
            self.tails.append(sh)
        self.design = Stripes(tuple(cols[i % len(cols)] for i in range(stripes)), axis='v')

    def _knot_q(self, r, off):
        """where a tail leaves the wrap, in the trunk's frame"""
        B = r.st['build']
        shY = r.hipC[2] - B['torso']
        y = shY - B['neckBase'] - B['neck'] * 0.1
        rn = B['wNeck'] * 0.5 + self.width_hu * 0.45
        if self.knot == 'side':
            return (0.08, -(rn + 0.05), y + off * 0.6)
        return (-(rn + 0.08), off, y)

    def wrap(self, ctx, r, part='front'):
        """the band round the neck: part 'back' (its far half) or 'front' (the near half and the knot)"""
        s = _S()
        B, k = r.st['build'], r.k
        nb, nt = joint(r, 'neckB'), joint(r, 'neckT')
        cx, cy = (nb[0] * 0.6 + nt[0] * 0.4), (nb[1] * 0.6 + nt[1] * 0.4) + B['neck'] * 0.25 * k
        rx = (B['wNeck'] * 0.5 + self.width_hu * 0.55) * k
        th = math.radians(r.p['yaw'])
        ry = rx * 0.32
        hw = self.width_hu * 0.5 * k
        c1, c2 = tone(self.cols[0]), tone(self.cols[1 % len(self.cols)])
        if part == 'back':
            look.block(ctx, lambda: (ctx.save(), ctx.translate(cx, cy - hw * 0.3), ctx.scale(1, ry / rx),
                                     ctx.arc(0, 0, rx, 0, C.TAU), ctx.restore()), C.mixc(c1, s.ink, 0.3), shadow=False)
            return
        ctx.save()
        ctx.new_path()
        ctx.rectangle(cx - rx * 1.6, cy - hw * 0.2, rx * 3.2, hw * 4)       # the near half of the roll
        ctx.clip()
        look.block(ctx, lambda: C.rrect(ctx, cx - rx, cy - hw, rx * 2, hw * 2, hw), c1, shadow=False)
        for i in range(-2, 3):
            C.rect(ctx, cx + i * rx * 0.36 - rx * 0.07, cy - hw * 0.95, rx * 0.14, hw * 1.9, C.alpha(c2, 0.9), rx * 0.05)
        C.rect(ctx, cx - rx * 0.85, cy - hw * 0.75, rx * 1.4, hw * 0.3, C.alpha(s.paper, 0.22), hw * 0.15)
        ctx.restore()
        look.block(ctx, lambda: C.rrect(ctx, cx - rx, cy - hw, rx * 2, hw * 1.25, hw * 0.6), C.mixc(c1, s.paper, 0.08),
                   shadow=False)

    def draw_tails(self, ctx, t, zmin=None, zmax=None):
        """both tails, with a short fringe at their ends"""
        s = _S()
        for sh in self.tails:
            P = sh.grid(t)
            draw_sheet(ctx, P, self.design, 0.2, zmin=zmin, zmax=zmax, fine_k=1)
            e0, e1 = P[-1, 0], P[-1, 1]
            d = P[-1].mean(0) - P[-2].mean(0)
            d = d / max(np.linalg.norm(d[:2]), 1e-6) * np.linalg.norm(e1[:2] - e0[:2]) * 0.35
            ctx.new_path()
            for u in np.linspace(0.1, 0.9, 5):
                p = e0 * (1 - u) + e1 * u
                ctx.move_to(p[0], p[1]); ctx.line_to(p[0] + d[0], p[1] + d[1])
            C.stroke(ctx, tone(self.cols[-1 if len(self.design.cols) % 2 == 0 else 0]), max(1.5, np.linalg.norm(e1[:2] - e0[:2]) * 0.07))


def wear(ctx, t, things, build, x, y, height, pose='stand', yaw=90.0, expr='neutral', palette=None, hat=None,
         collar=None, **joints):
    """draw a person (as figure.person would) wearing capes and scarves, each in its place in depth: a cape behind
    the back, over the far arm and under the near one in a side view, over the body seen from behind. Returns the rig"""
    F = _fig()
    r = rig(build, x, y, height, pose, yaw, palette=palette, hat=hat, collar=collar, **joints)
    face = F.EXPR[expr] if isinstance(expr, str) else expr
    sy = math.sin(math.radians(yaw))
    far = 'L' if math.cos(math.radians(yaw)) > 0 else 'R'
    near = 'R' if far == 'L' else 'L'
    capes = [c for c in things if isinstance(c, Cape)]
    scarves = [c for c in things if isinstance(c, Scarf)]
    if sy > 0.35:                                         # we see the front: everything hung on the back goes first
        for c in capes:
            c.draw(ctx, t)
        for sc in scarves:
            sc.draw_tails(ctx, t) if sc.knot == 'back' else None
            sc.wrap(ctx, r, 'back')
        F.draw(ctx, r, face)
        for sc in scarves:
            sc.wrap(ctx, r, 'front')
            if sc.knot != 'back':
                sc.draw_tails(ctx, t)
    elif sy < -0.35:                                      # from behind: the body, then what hangs on its back
        for sc in scarves:
            sc.wrap(ctx, r, 'back')
        F.draw(ctx, r, face)
        for c in capes:
            c.draw(ctx, t)
        for sc in scarves:
            sc.wrap(ctx, r, 'front')
            sc.draw_tails(ctx, t)
    else:                                                 # a side view: the far arm, the cape, then the rest
        F.draw(ctx, r, face, only={(4, far), (5, far)})
        for c in capes:
            c.draw(ctx, t)
        for sc in scarves:
            sc.wrap(ctx, r, 'back')
            sc.draw_tails(ctx, t)
        F.draw(ctx, r, face, only={1, 1.9, 2, 3, (4, near), (5, near)})
        for sc in scarves:
            sc.wrap(ctx, r, 'front')
    return r


# ---------------------------------------------------------------------------------------------------- ribbons
class Ribbon(Sheet):
    """a ribbon or a streamer: a strip `length` px long and `width` wide, tied at its top to anchor(t) (a stick's tip,
    a fan's grille, a handlebar). It trails the anchor's path, curls, twists to show its other side, and settles.
    gravity: share of G (a light ribbon falls slowly); the air drags it hard."""

    def __init__(self, anchor, length=600.0, width=26.0, n=30, wind=None, front='alarm', back=None, t0=0.0, warm=1.5,
                 loop=None, gravity=0.45, drag=2.2, press=1.0, knocks=(), down=(0.0, 1.0)):
        self.anchor = _fn(anchor)
        self.front_c, self.back_c = front, back
        s0 = round((t0 - warm) / DT) * DT
        a = self.anchor(s0)
        dx, dy = down
        dn = math.hypot(dx, dy)
        dx, dy = dx / dn, dy / dn
        U, V = np.meshgrid(np.array([-0.5, 0.5]), np.linspace(0, 1, n))
        rest = np.stack([U * width, V * length, np.zeros_like(U)], -1)
        start = np.stack([a[0] + U * width * (-dy) + V * length * dx, a[1] + U * width * dx + V * length * dy,
                          a[2] + np.zeros_like(U)], -1)
        hw = width / 2
        anc = self.anchor

        def pins(t):
            p = anc(t)
            return np.array([p - np.array([hw * -dy, hw * dx, 0.0]), p + np.array([hw * -dy, hw * dx, 0.0])])
        Sheet.__init__(self, rest, (np.array([0, 1]), pins), start=start, wind=wind, press=press, drag=drag, bend=0.12,
                       knocks=knocks, t0=t0, warm=warm, loop=loop)
        self.gravity = gravity
        self.iters = 6
        self._column_tethers(rest, 2, n)

    def draw(self, ctx, t):
        """the strip in its colour, its back side darker (or in `back`)"""
        P = self.grid(t)
        back = self.back_c or C.mixc(tone(self.front_c), _S().ink, 0.25)
        draw_sheet(ctx, P, Design(self.front_c, back), fine_k=1, back_dark=0.0)
        return P


def streamers(anchors, length=220.0, width=18.0, cols=('primary', 'accent', 'secondary', 'paper'), **kw):
    """a row of Ribbons, one from each anchor (a fan's grille, the end of a handlebar), each a little different"""
    out = []
    for i, a in enumerate(anchors):
        out.append(Ribbon(a, length * (0.85 + 0.3 * _u(7, 'len', i)), width, n=12, front=cols[i % len(cols)], **kw))
    return out


# ---------------------------------------------------------------------------------------------------- a kite
class Kite:
    """a kite flown from hand(t) on a line `line` px long: it rides high in the wind's steady part, dives and swoops
    sideways in its gusts, banks into its turns; its line sags and bows downwind; its tail streams and waves. The
    kite is placed by the wind (not simulated); the line and the tail are Ropes."""

    def __init__(self, hand, line=700.0, size=120.0, wind=None, cols=('alarm', 'accent'), tail=None, t0=0.0, warm=2.0,
                 loop=None, angle=52.0, seed=3, bows=('primary', 'accent', 'secondary')):
        self.hand = _fn(hand)
        self.line_len, self.size = float(line), float(size)
        self.wind = wind or Wind(1200, gusts=0.6, seed=seed, loop=loop)
        self.cols, self.angle, self.seed, self.loop, self.bows = cols, angle, seed, loop, bows
        self.line = Rope(self.hand, self.kite_pt, self.line_len * 1.006, n=24, t0=t0, warm=warm, wind=self.wind,
                         drag=0.25, loop=loop)
        self.tail_len = float(tail or size * 2.6)
        self.tail = Rope(self.tail_pt, None, self.tail_len, n=16, t0=t0, warm=warm, wind=self.wind, drag=1.6,
                         loop=loop, end=1.5)

    def pose(self, t):
        """the kite's centre (x, y, z), its roll (radians, + clockwise on the screen) and pitch toward the camera"""
        w = self.wind
        g = float(w.gust(np.array([t]))[0]) if w.gusts else 0.0
        f = lambda hz: (max(1, round(hz * self.loop)) / self.loop if self.loop else hz) * C.TAU
        ph = C.TAU * _u(self.seed, 'kite')
        el, az = self._angles(t, g, f, ph)
        h = self.hand(t)
        d = 1.0 if w.dir[0] >= 0 else -1.0
        L = self.line_len
        pos = h + np.array([d * L * math.cos(el) * math.cos(az), -L * math.sin(el), L * math.cos(el) * math.sin(az) * 0.6])
        # it banks into the swoop: the roll follows its sideways speed
        e = 1e-3
        el2, az2 = self._angles(t + e, float(w.gust(np.array([t + e]))[0]) if w.gusts else 0.0, f, ph)
        roll = 0.32 * (az2 - az) / e + 0.25 * (el2 - el) / e
        return pos, max(-0.7, min(0.7, roll)) * d, 0.0

    def _angles(self, t, g, f, ph):
        # its height (elevation) bobs and drops in a gust; it swoops side to side (azimuth), wider in a gust
        el = math.radians(self.angle + 8 * math.sin(f(0.23) * t + ph) - 16 * g)
        az = (0.26 * math.sin(f(0.31) * t + ph * 2) + 0.16 * math.sin(f(0.67) * t + ph * 3)
              + 0.42 * g * math.sin(f(0.9) * t + ph))
        return el, az

    def _corners(self, t):
        pos, roll, _ = self.pose(t)
        s = self.size
        lean = -0.35 * (1.0 if self.wind.dir[0] >= 0 else -1.0)          # it leans into the wind
        a = roll + lean
        ca, sa = math.cos(a), math.sin(a)
        local = [(0.0, -s * 0.62), (s * 0.42, -s * 0.12), (0.0, s * 0.62), (-s * 0.42, -s * 0.12)]
        return pos, [pos + np.array([x * ca - y * sa, x * sa + y * ca, 0.0]) for x, y in local]

    def kite_pt(self, t):
        """where the line is tied on the kite (its bridle point, a little in front of its middle)"""
        pos, cs = self._corners(t)
        return cs[0] * 0.25 + cs[2] * 0.15 + pos * 0.6

    def tail_pt(self, t):
        """where the tail hangs from (the kite's bottom tip)"""
        return self._corners(t)[1][2]

    def draw(self, ctx, t, line_col=None):
        """the line, the tail with its bows, then the kite (four panels, two colours, the spars)"""
        s = _S()
        draw_strand(ctx, self.line.at(t), 'string', 2.2, line_col)
        T = self.tail.at(t)
        draw_strand(ctx, T, 'string', 2.6, C.mixc(s.ink, s.muted, 0.2))
        Q, D = _resample(T, self.tail_len / 6)
        for i, ((x, y), (dx, dy)) in enumerate(zip(Q[1:], D[1:])):
            c = tone(self.bows[i % len(self.bows)])
            b = self.size * 0.11
            with C.at(ctx, x, y, rot=math.atan2(dy, dx) + math.pi / 2):
                look.block(ctx, lambda: C.poly(ctx, [(0, 0), (-b * 1.4, -b), (-b * 1.4, b)]), c, shadow=False)
                look.block(ctx, lambda: C.poly(ctx, [(0, 0), (b * 1.4, -b), (b * 1.4, b)]), C.mixc(c, s.ink, 0.15), shadow=False)
                C.circle(ctx, 0, 0, b * 0.35, C.mixc(c, s.ink, 0.35))
        pos, cs = self._corners(t)
        c1, c2 = tone(self.cols[0]), tone(self.cols[1 % len(self.cols)])
        quads = [(cs[0], cs[1], c1), (cs[1], cs[2], c2), (cs[2], cs[3], C.mixc(c1, s.ink, 0.12)), (cs[3], cs[0], C.mixc(c2, s.ink, 0.12))]
        for a, b, c in quads:
            look.block(ctx, lambda a=a, b=b: C.poly(ctx, [(pos[0], pos[1]), (a[0], a[1]), (b[0], b[1])]), c, shadow=False)
        sp = C.mixc(tone('wood'), s.ink, 0.3)
        C.line(ctx, [cs[0][:2], cs[2][:2]], sp, max(2.0, self.size * 0.03))
        C.line(ctx, [cs[1][:2], cs[3][:2]], sp, max(2.0, self.size * 0.03))
        return pos


# ---------------------------------------------------------------------------------------------------- a hanging sign
class Sign(Sim):
    """a sign board w x h px hanging on two chains `drop` px long from hooks a and b (points or functions of t). A
    knock (t, (vx, vy, vz), (u, v)) pushes the board at (u, v) of its face (0..1 across, 0..1 down): it swings, turns
    on the chains and settles; the board stays a rigid board."""

    def __init__(self, a, b, w, h, drop=110.0, links=7, knocks=(), wind=None, t0=0.0, warm=1.5, loop=None,
                 thick=None, heavy=6.0, damp=1.6, drag=0.08):
        self.a, self.b = _fn(a), _fn(b)
        self.bw, self.bh, self.drop, self.m = float(w), float(h), float(drop), int(links)
        self.thick = float(thick or max(6.0, h * 0.09))
        self.wind, self.drag, self.damp = wind or CALM, drag, damp
        self.iters = 14
        s0 = round((t0 - warm) / DT) * DT
        pa, pb = self.a(s0), self.b(s0)
        m = self.m
        mid = (pa + pb) / 2
        TL = mid + np.array([-w / 2, drop, 0.0])
        TR = mid + np.array([w / 2, drop, 0.0])
        chA = [pa + (TL - pa) * i / m for i in range(m + 1)]
        chB = [pb + (TR - pb) * i / m for i in range(m + 1)]
        BR, BL = TR + np.array([0.0, h, 0.0]), TL + np.array([0.0, h, 0.0])
        X0 = np.array(chA + chB + [BR, BL])
        iTL, iTR, iBR, iBL = m, 2 * m + 1, 2 * m + 2, 2 * m + 3
        self.board_ix = np.array([iTL, iTR, iBR, iBL])
        w_ = np.ones(len(X0)) * 2.0
        w_[0] = w_[m + 1] = 0.0
        w_[self.board_ix] = 1.0 / heavy
        la = float(np.linalg.norm(TL - pa)) / m
        lb = float(np.linalg.norm(TR - pb)) / m
        ia = np.arange(m)
        ib = np.arange(m) + m + 1
        groups = _alt(ia, ia + 1, np.full(m, la)) + _alt(ib, ib + 1, np.full(m, lb))
        dg = math.hypot(w, h)
        groups += [(np.array([iTL, iBR]), np.array([iTR, iBL]), np.array([w, w]), 1.0),
                   (np.array([iTR, iBL]), np.array([iBR, iTL]), np.array([h, h]), 1.0),
                   (np.array([iTL]), np.array([iBR]), np.array([dg]), 1.0),
                   (np.array([iTR]), np.array([iBL]), np.array([dg]), 1.0)]
        self.rect = np.array([[0.0, 0.0, 0.0], [w, 0.0, 0.0], [w, h, 0.0], [0.0, h, 0.0]])
        kn = []
        for k in knocks:
            tk, dv = k[0], k[1]
            u, v = k[2] if len(k) > 2 else (0.5, 0.5)
            wts = np.zeros(len(X0))
            wts[self.board_ix] = np.array([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v]) * 4
            kn.append((tk, dv, wts))
        self._init(X0, w_, groups, (np.array([0, m + 1]), lambda t: np.array([self.a(t), self.b(t)])), (), t0, warm,
                   loop, kn)

    def hook(self, t, X):
        """keep the board a rigid rectangle: the best rigid fit of its four corners (no shear, no stretch)"""
        Pb = X[self.board_ix]
        c = Pb.mean(0)
        R0 = self.rect - self.rect.mean(0)
        H = R0.T @ (Pb - c)
        U_, _, Vt = np.linalg.svd(H)
        d = np.sign(np.linalg.det(Vt.T @ U_.T))
        Rm = Vt.T @ np.diag([1.0, 1.0, d]) @ U_.T
        X[self.board_ix] = c + R0 @ Rm.T

    def accel(self, t, X, V):
        """gravity and a little air drag"""
        A = Sim.accel(self, t, X, V)
        if self.drag:
            A += self.drag * (self.wind.at(t, X) - V)
        return A

    def corners(self, t):
        """the board's corners at t: top left, top right, bottom right, bottom left (x, y, z)"""
        return self.at(t)[self.board_ix]

    def draw(self, ctx, t, face=None, chain='metal', board='wood', back=None, bracket=True):
        """the bracket, the chains, the board's edge and its face; face(ctx, w, h) draws on the face in its own box
        (the board's front, lettering...), mapped onto the board as it turns. Returns the corners."""
        s = _S()
        X = self.at(t)
        m = self.m
        if bracket:
            pa, pb = X[0], X[m + 1]
            bc = C.mixc(tone(chain), s.ink, 0.45)
            ext = (pb[0] - pa[0]) * 0.18
            C.line(ctx, [(pa[0] - ext, pa[1] - 6), (pb[0] + ext * 2.2, pb[1] - 6)], bc, 10)
            for p in (pa, pb):
                C.circle(ctx, p[0], p[1] - 2, 6, bc)
        draw_strand(ctx, X[:m + 1], 'chain', max(4.0, self.bw * 0.018), chain)
        draw_strand(ctx, X[m + 1:2 * m + 2], 'chain', max(4.0, self.bw * 0.018), chain)
        TL, TR, BR, BL = X[self.board_ix]
        n = np.cross(TR - TL, BL - TL)
        n /= max(np.linalg.norm(n), 1e-9)
        front = n[2] >= 0
        depth = -n * self.thick if front else n * self.thick
        bc = tone(board)
        edge = C.mixc(bc, s.ink, 0.38)
        F_ = [TL, TR, BR, BL]
        Bk = [p + depth for p in F_]
        ctx.new_path(); C.poly(ctx, _hull([p[:2] for p in F_ + Bk])); _run_paint(ctx, edge, _dev(ctx))
        sh = float((n if front else -n) @ LIGHT)
        look.block(ctx, lambda: C.poly(ctx, [p[:2].tolist() for p in F_]), C.mixc(bc, s.paper, 0.12 * sh), shadow=False)
        o, ux, vy = (TL, TR, BL) if front else (TR, TL, BR)
        mtx = cairo.Matrix((ux[0] - o[0]) / self.bw, (ux[1] - o[1]) / self.bw, (vy[0] - o[0]) / self.bh,
                           (vy[1] - o[1]) / self.bh, o[0], o[1])
        det = mtx.xx * mtx.yy - mtx.xy * mtx.yx
        if abs(det) > 0.02:
            ctx.save()
            ctx.transform(mtx)
            if front and face is not None:
                face(ctx, self.bw, self.bh)
            elif front:
                inset = min(self.bw, self.bh) * 0.09
                ctx.new_path(); C.rrect(ctx, inset, inset, self.bw - 2 * inset, self.bh - 2 * inset, inset)
                C.stroke(ctx, C.mixc(bc, s.ink, 0.3), max(2.0, inset * 0.35))
            else:
                (back or (lambda c_, w_, h_: [C.line(c_, [(w_ * 0.1, h_ * f), (w_ * 0.9, h_ * f)], C.mixc(bc, s.ink, 0.15), 3)
                                               for f in (0.3, 0.5, 0.7)]))(ctx, self.bw, self.bh)
            ctx.restore()
        for p in (TL, TR):                                 # the eyes the chains hook into
            C.circle(ctx, p[0], p[1], max(3.0, self.bw * 0.012), C.mixc(tone(chain), s.ink, 0.3))
        return X[self.board_ix]


# ---------------------------------------------------------------------------------------------------- lamp, tassel
class Pendant(Sim):
    """a pendant lamp on a cord from the ceiling point anchor (a point or a function of t), `drop` px down, its shade
    r px wide. Knocks (t, (vx, vy, vz)) set it swinging; so does a ceiling that moves. The light swings with it."""

    def __init__(self, anchor, drop=300.0, r=70.0, knocks=(), wind=None, t0=0.0, warm=1.0, loop=None, n=10,
                 damp=1.2):
        self.anchor = _fn(anchor)
        self.drop, self.r, self.n, self.damp = float(drop), float(r), n, damp
        self.wind = wind or CALM
        self.iters = 12
        s0 = round((t0 - warm) / DT) * DT
        a = self.anchor(s0)
        seg = self.drop / n
        hs = self.r * 0.8
        X0 = np.array([a + np.array([0.0, seg * i, 0.0]) for i in range(n + 1)] + [a + np.array([0.0, self.drop + hs, 0.0])])
        w = np.ones(n + 2) * 3.0
        w[0] = 0.0
        w[n] = w[n + 1] = 0.25                            # the shade is heavy, the cord light
        line = np.array([[0.0, seg * i, 0.0] for i in range(n + 1)])
        groups = _chain_slices(n + 1, line)
        groups += [(np.array([n]), np.array([n + 1]), np.array([hs]), 1.0),
                   (np.array([n - 1]), np.array([n + 1]), np.array([seg + hs]), 0.6)]
        self.hs = hs
        self._init(X0, w, groups, (np.array([0]), lambda t: self.anchor(t)[None, :]), (), t0, warm, loop, knocks)

    def accel(self, t, X, V):
        """gravity and a little air"""
        A = Sim.accel(self, t, X, V)
        A += 0.05 * (self.wind.at(t, X) - V)
        return A

    def axis(self, t):
        """the shade's top (x, y, z) and its axis (a unit vector, down when it hangs still)"""
        X = self.at(t)
        d = X[self.n + 1] - X[self.n]
        return X[self.n], d / max(np.linalg.norm(d), 1e-9)

    def draw(self, ctx, t, col='accent', lit=1.0, floor=None, cord=None):
        """the cord, the light (a cone along the shade's axis, a pool on the floor y when given), the shade, the bulb"""
        s = _S()
        X = self.at(t)
        draw_strand(ctx, X[:self.n + 1], 'string', max(2.0, self.r * 0.04), cord)
        C.rect(ctx, X[0, 0] - self.r * 0.22, X[0, 1] - self.r * 0.06, self.r * 0.44, self.r * 0.14,
               C.mixc(s.ink, s.muted, 0.3), self.r * 0.05)
        top, d = self.axis(t)
        a = math.atan2(-d[0], d[1])
        r = self.r
        warm = C.mixc(tone('accent'), s.paper, 0.55)
        if lit > 0.01:
            L = r * 6.0
            mouth = top + d * self.hs
            px, py = d[1], -d[0]
            far = mouth + d * L
            ctx.new_path()
            C.poly(ctx, [(mouth[0] - px * r * 0.45, mouth[1] - py * r * 0.45), (mouth[0] + px * r * 0.45, mouth[1] + py * r * 0.45),
                         (far[0] + px * r * 2.2, far[1] + py * r * 2.2), (far[0] - px * r * 2.2, far[1] - py * r * 2.2)])
            ctx.set_source(C.lgrad(mouth[0], mouth[1], far[0], far[1], [(0, C.alpha(warm, 0.42 * lit)), (1, C.alpha(warm, 0.0))]))
            ctx.fill()
            if floor is not None and d[1] > 0.2:
                u = (floor - mouth[1]) / d[1]
                fx = mouth[0] + d[0] * u
                spread = r * 1.2 + u * 0.38
                g = cairo.RadialGradient(fx, floor, 1, fx, floor, spread)
                g.add_color_stop_rgba(0, *C.alpha(warm, 0.45 * lit))
                g.add_color_stop_rgba(1, *C.alpha(warm, 0.0))
                ctx.save(); ctx.translate(fx, floor); ctx.scale(1, 0.22); ctx.translate(-fx, -floor)
                ctx.new_path(); ctx.arc(fx, floor, spread, 0, C.TAU); ctx.set_source(g); ctx.fill(); ctx.restore()
        with C.at(ctx, top[0], top[1], rot=a):
            c = tone(col)
            look.block(ctx, lambda: (ctx.move_to(-r * 0.16, 0), ctx.line_to(r * 0.16, 0), ctx.curve_to(r * 0.3, r * 0.1, r * 0.5, r * 0.45, r * 0.52, self.hs),
                                     ctx.line_to(-r * 0.52, self.hs), ctx.curve_to(-r * 0.5, r * 0.45, -r * 0.3, r * 0.1, -r * 0.16, 0), ctx.close_path()),
                       c, shadow=False)
            C.rect(ctx, -r * 0.34, r * 0.18, r * 0.16, self.hs * 0.62, C.alpha(s.paper, 0.35), r * 0.08)
            ctx.save(); ctx.translate(0, self.hs); ctx.scale(1, 0.22)
            ctx.new_path(); ctx.arc(0, 0, r * 0.52, 0, math.pi); C.fill(ctx, C.mixc(c, s.ink, 0.35)); ctx.restore()
            C.circle(ctx, 0, self.hs + r * 0.06, r * 0.17, C.mixc(warm, s.paper, 0.4 + 0.6 * lit))
        return top, d


class Tassel(Sim):
    """a tassel on a cord from anchor (a point or a function of t: a curtain tie, a key, a lamp's pull): a knot, a
    round head and a skirt of threads that fan out when it swings and fall together when it stops"""

    def __init__(self, anchor, cord=90.0, size=46.0, threads=7, knocks=(), wind=None, t0=0.0, warm=1.0, loop=None,
                 n=5, damp=0.6):
        self.anchor = _fn(anchor)
        self.cord, self.size, self.k, self.n, self.damp = float(cord), float(size), threads, n, damp
        self.wind = wind or CALM
        self.iters = 10
        s0 = round((t0 - warm) / DT) * DT
        a = self.anchor(s0)
        seg = self.cord / n
        head = self.size * 0.42
        tl = self.size
        X = [a + np.array([0.0, seg * i, 0.0]) for i in range(n + 1)]
        X.append(a + np.array([0.0, self.cord + head, 0.0]))                 # the head's bottom
        spread = np.linspace(-1, 1, threads)
        for sp in spread:
            X.append(a + np.array([sp * self.size * 0.12, self.cord + head + tl, sp * 2.0]))
        X0 = np.array(X)
        w = np.ones(len(X0))
        w[0] = 0.0
        w[n] = w[n + 1] = 0.5
        line = np.array([[0.0, seg * i, 0.0] for i in range(n + 1)])
        groups = _chain_slices(n + 1, line)
        groups += [(np.array([n]), np.array([n + 1]), np.array([head]), 1.0),
                   (np.array([n - 1]), np.array([n + 1]), np.array([seg + head]), 0.5)]
        tips = np.arange(threads) + n + 2
        base = X0[n + 1]
        groups += [(np.full(1, n + 1), np.array([tp]), np.array([float(np.linalg.norm(X0[tp] - base))]), 1.0) for tp in tips]
        groups += [(np.full(1, n), np.array([tp]), np.array([float(np.linalg.norm(X0[tp] - X0[n]))]), 0.15) for tp in tips]
        self.tips, self.head = tips, head
        self._init(X0, w, groups, (np.array([0]), lambda t: self.anchor(t)[None, :]), (), t0, warm, loop, knocks)

    def accel(self, t, X, V):
        """gravity, the wind, and the threads' own drag"""
        A = Sim.accel(self, t, X, V)
        A += 0.4 * (self.wind.at(t, X) - V)
        return A

    def draw(self, ctx, t, col='alarm', cord=None):
        """the cord, the knot, the threads and the head with its band"""
        s = _S()
        X = self.at(t)
        n = self.n
        c = tone(col)
        draw_strand(ctx, X[:n + 1], 'string', max(2.0, self.size * 0.07), cord or C.mixc(c, s.ink, 0.2))
        top, bot = X[n], X[n + 1]
        d = bot - top
        a = math.atan2(-d[0], d[1])
        hw = self.size * 0.2
        base = [bot + np.array([math.cos(a) * hw * u, math.sin(a) * hw * u, 0.0]) for u in np.linspace(-1, 1, self.k)]
        dark = C.mixc(c, s.ink, 0.25)
        tips = [X[tp] for tp in self.tips]
        o = np.argsort([float(np.dot(p_[:2] - bot[:2], (math.cos(a), math.sin(a)))) for p_ in tips])
        skirt = [base[0][:2]] + [tips[i][:2] for i in o] + [base[-1][:2]]
        look.block(ctx, lambda: C.poly(ctx, skirt), c, shadow=False)        # the threads as one soft skirt
        for i, tp in enumerate(tips):                                       # and a fine line down each thread
            b = base[i]
            m = (b + tp) / 2
            ctx.new_path(); ctx.move_to(b[0], b[1]); ctx.curve_to(m[0], m[1], m[0], m[1], tp[0], tp[1])
            C.stroke(ctx, dark, max(1.2, self.size * 0.03))
        with C.at(ctx, top[0], top[1], rot=a):
            h = self.head
            look.block(ctx, lambda: (ctx.move_to(-hw * 0.5, 0), ctx.curve_to(-hw * 1.3, h * 0.2, -hw * 1.2, h, -hw, h * 1.05),
                                     ctx.line_to(hw, h * 1.05), ctx.curve_to(hw * 1.2, h, hw * 1.3, h * 0.2, hw * 0.5, 0), ctx.close_path()), c, shadow=False)
            C.rect(ctx, -hw * 1.08, h * 0.72, hw * 2.16, h * 0.24, C.mixc(tone('accent'), s.paper, 0.2), h * 0.1)
            C.circle(ctx, -hw * 0.45, h * 0.3, hw * 0.25, C.alpha(s.paper, 0.4))
            C.circle(ctx, 0, -h * 0.05, hw * 0.45, dark)
        return X


# ---------------------------------------------------------------------------------------------------- review sheets
def _ground(ctx, view, y=None, wall='bg', floor='floor'):
    """the sheet's little set: a wall and, below y, a floor"""
    s = _S()
    x0, y0, w, h = view
    p = max(w, h) * 0.5                                  # past the view's edges, so a cell of any shape is covered
    C.rect(ctx, x0 - p, y0 - p, w + 2 * p, h + 2 * p, s.col(wall) if isinstance(wall, str) and wall in s.colors else tone(wall))
    if y is not None:
        C.rect(ctx, x0 - p, y, w + 2 * p, y0 + h + p - y, C.mixc(tone(floor), s.paper, 0.2))


def _track(ctx, view, y, step=160):
    """a wall and a floor with posts every `step` px, so a moving camera shows the ground going by"""
    s = _S()
    _ground(ctx, view, y, 'wall')
    x0, y0, w, h = view
    for k in range(int(x0 // step) - 1, int((x0 + w) // step) + 2):
        x = k * step
        C.rect(ctx, x - 5, y - 150, 10, 150, C.mixc(tone('wall'), s.ink, 0.12))
        C.rect(ctx, x - 30, y + 26, 60, 8, C.mixc(tone('floor'), s.ink, 0.15), 4)


def _sky(ctx, view):
    s = _S()
    x0, y0, w, h = view
    p = max(w, h) * 0.5
    C.rect(ctx, x0 - p, y0 - p, w + 2 * p, h + 2 * p, C.mixc(tone('sky'), s.paper, 0.35))


def _cell(draw, t, view, cw, ch):
    """draw(ctx, t) of the scene box view = (x, y, w, h) into a cw x ch picture of its own"""
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(cw), int(ch))
    ctx = cairo.Context(s_)
    x, y, w, h = view
    k = min(cw / w, ch / h)
    ctx.translate((cw - w * k) / 2, (ch - h * k) / 2); ctx.scale(k, k); ctx.translate(-x, -y)
    out = draw(ctx, t)
    return s_, out


def walker(build, x0, x1, y, height, yaw, t_go, t_stop, run=False, ramp=None):
    """a person who starts at t_go, crosses from x0 to x1 and stops at t_stop: (x(t), pose(t)). ramp=None eases the
    whole way in and out; ramp=s gets up to speed in s seconds, keeps it, and pulls up in the last s (a real stop)"""
    F = _fig()
    st = F.STYLES[build]
    k = height / F.stature(st)
    dur = t_stop - t_go

    def xs(t):
        if ramp is None:
            return x0 + (x1 - x0) * C.inout(C.clamp((t - t_go) / dur))
        r = min(ramp, dur / 2)
        v = (x1 - x0) / (dur - r)
        a = min(max(t - t_go, 0.0), dur)
        if a < r:
            d = v * a * a / (2 * r)
        elif a <= dur - r:
            d = v * (a - r / 2)
        else:
            d = (x1 - x0) - v * (dur - a) ** 2 / (2 * r)
        return x0 + d

    def pose(t):
        d = abs(xs(t) - x0) / k
        p = F.run(st, d, yaw=yaw) if run else F.walk(st, d, yaw=yaw)
        settle = C.smooth(C.clamp((t - t_stop) / 0.35))
        if settle > 0:
            p = F.blend(p, F.named('stand', st, yaw=yaw), settle)
        return p
    return xs, pose


def _strips():
    """the things of the sheet: (title, the call, view box, times, draw(ctx, t) -> caption)"""
    S_ = _S()
    out = []
    star = Emblem(Stripes(('primary', 'paper', 'primary')), 'star', 0.5, 0.5, 0.26, 'accent')

    # 1 a flag in a gusty wind
    w1 = Wind(1700, gusts=0.7, seed=3)
    f1 = Flag(150, 880, 700, wind=w1, design=star)

    def flag1(ctx, t):
        _sky(ctx, (60, 120, 520, 560))
        f1.draw(ctx, t)
        g = float(w1.gust(np.array([t]))[0])
        return f'{"gust" if g > 0.25 else "steady"} +{g:.0%}'
    out.append(('A FLAG IN A GUSTY WIND', 'Flag(x, y, h, wind=Wind(1700, gusts=0.7), design=Emblem(Stripes(...), "star"))',
                (60, 120, 520, 560), tuple(0.25 * i for i in range(10)), flag1))

    # 2 the wind drops: the flag falls and wraps round its pole
    w2 = Wind(lambda t: 1700 * (1 - C.smooth(C.clamp((t - 0.3) / 1.2))) + 120, gusts=0.3, seed=5)
    f2 = Flag(150, 880, 700, wind=w2, design=Stripes(('alarm', 'paper', 'alarm', 'paper', 'alarm')))

    def flag2(ctx, t):
        _sky(ctx, (60, 120, 520, 560))
        f2.draw(ctx, t)
        return f'wind {w2.speed(t):.0f} px/s'
    out.append(('THE WIND DROPS', 'Wind(lambda t: speed): the flag falls, swings in and hangs round its pole, never through it',
                (60, 120, 520, 560), (0.0, 0.6, 1.0, 1.3, 1.6, 1.9, 2.3, 2.8, 3.5, 4.5), flag2))

    # 3 bunting between two posts (a loop)
    w3 = Wind(1500, gusts=0.8, seed=8, loop=3.0, z=0.8)        # blowing across the string, toward us
    b3 = Bunting((80, 300), (500, 320), n=5, wind=w3, loop=3.0, size=100)

    def bunt(ctx, t):
        _ground(ctx, (60, 250, 460, 300), 520, 'wall')
        for x in (80, 500):
            pole(ctx, x, 520, 240, 7, 'wood', finial=False)
        b3.draw(ctx, t)
        return f'{t % 3.0 / 3.0:.0%} of the loop'
    out.append(('BUNTING (A LOOP)', 'Bunting(a, b, n=5, wind=Wind(..., loop=3), loop=3): pennants swing round the string; frame 0 = frame 3 s',
                (60, 250, 460, 300), tuple(0.333333 * i for i in range(10)), bunt))

    # 4 a windsock fills as the wind rises
    w4 = Wind(lambda t: 1700 * C.smooth(C.clamp((t - 0.4) / 2.2)), gusts=0.4, seed=2, angle=0)
    ws = Windsock(330, 900, 520, wind=w4)

    def sock(ctx, t):
        _sky(ctx, (80, 300, 620, 620))
        ws.draw(ctx, t)
        return f'full {ws.fill(t):.0%}'
    out.append(('A WINDSOCK FILLS', 'Windsock(x, y, h, wind): slack and drooping in still air, it lifts, fills and flies as the wind rises',
                (80, 300, 620, 620), (0.0, 0.6, 1.0, 1.4, 1.8, 2.2, 2.6, 3.0, 3.6, 4.4), sock))

    # 5 a rope between a post and a moving end: it lags, swings past the stop, settles
    end5 = lambda t: (520 + 220 * C.inout(C.clamp((t - 0.3) / 0.7)), 420 - 60 * C.inout(C.clamp((t - 0.3) / 0.7)))
    r5 = Rope((120, 380), end5, 760, n=26)

    def rope(ctx, t):
        _ground(ctx, (60, 250, 760, 520), 700, 'wall')
        pole(ctx, 120, 700, 360, 9, 'wood', finial=False)
        r5.draw(ctx, t, 'rope', 12)
        ex, ey = end5(t)
        look.block(ctx, lambda: C.rrect(ctx, ex - 22, ey - 22, 44, 44, 10), tone('metal'), shadow=False)
        sp = np.linalg.norm(r5.vel(t)[13][:2])
        return f'middle {sp:.0f} px/s'
    out.append(('A ROPE: THE END MOVES AND STOPS', 'Rope(a, b=lambda t: ..., length): a catenary at rest; it lags, swings on past the stop, settles',
                (60, 250, 760, 520), (0.2, 0.45, 0.65, 0.85, 1.05, 1.25, 1.5, 1.8, 2.3, 3.2), rope))

    # 6 a chain from a crane's trolley that starts and stops
    tro = lambda t: (200 + 380 * C.inout(C.clamp((t - 0.2) / 1.0)), 230)
    r6 = Rope(tro, None, 420, n=14, end=6.0, stiff=0.0)

    def chain(ctx, t):
        _sky(ctx, (60, 180, 720, 560))
        C.rect(ctx, 0, 200, 900, 18, C.mixc(tone('metal'), S_.ink, 0.4))
        x, y = tro(t)
        look.block(ctx, lambda: C.rrect(ctx, x - 40, y - 14, 80, 36, 8), tone('accent'), shadow=False)
        X = r6.at(t)
        r6.draw(ctx, t, 'chain', 8)
        e = X[-1]
        look.block(ctx, lambda: (ctx.arc(e[0], e[1] + 18, 22, 0, C.TAU)), C.mixc(tone('metal'), S_.ink, 0.35), shadow=False)
        a = math.degrees(math.atan2(X[-1, 0] - X[0, 0], X[-1, 1] - X[0, 1]))
        return f'swing {a:+.0f}°'
    out.append(('A CHAIN ON A TROLLEY', 'Rope(trolley, None, length, end=6, ...).draw(ctx, t, "chain"): the weight lags the start, swings past the stop',
                (60, 180, 720, 560), (0.2, 0.45, 0.7, 0.95, 1.2, 1.4, 1.65, 1.9, 2.4, 3.4), chain))

    # 7 a cape on a runner
    xs7, ps7 = walker('pop-sam', 120, 760, 900, 520, 30, 0.2, 1.8, run=True)
    rf7 = lambda t: rig('pop-sam', xs7(t), 900, 520, pose=ps7(t), yaw=30)
    cape = Cape(rf7)

    def cape_(ctx, t):
        ctx.translate(330 - xs7(t), 0)                       # the camera follows the runner
        _track(ctx, (xs7(t) - 330, 280, 660, 680), 900)
        wear(ctx, t, [cape], 'pop-sam', xs7(t), 900, 520, pose=ps7(t), yaw=30, expr='happy')
        return 'runs' if t < 1.8 else 'stops'
    out.append(('A CAPE: RUN, STOP', 'Cape(lambda t: rig(...)) + wear(ctx, t, [cape], ...): it lags, fills and flies, swings past the stop, settles',
                (0, 280, 660, 680), (0.2, 0.5, 0.8, 1.1, 1.4, 1.7, 1.95, 2.2, 2.6, 3.3), lambda ctx, t: cape_(ctx, t)))

    # 8 a scarf
    xs8, ps8 = walker('pop-iris', 120, 760, 900, 520, -30, 0.2, 1.8, run=True)
    rf8 = lambda t: rig('pop-iris', xs8(t), 900, 520, pose=ps8(t), yaw=-30)
    sc = Scarf(rf8)

    def scarf_(ctx, t):
        ctx.translate(330 - xs8(t), 0)
        _track(ctx, (xs8(t) - 330, 280, 660, 680), 900)
        wear(ctx, t, [sc], 'pop-iris', xs8(t), 900, 520, pose=ps8(t), yaw=-30)
        return 'runs' if t < 1.8 else 'stops'
    out.append(('A SCARF: RUN, STOP', 'Scarf(lambda t: rig(...)): the tails trail from the knot, flutter, fall back and swing',
                (0, 280, 660, 680), (0.2, 0.5, 0.8, 1.1, 1.4, 1.7, 1.95, 2.2, 2.6, 3.3), scarf_))

    # 9 a ribbon on a stick
    def tip9(t):
        a = C.TAU * 0.9 * t
        return (420 + 220 * math.sin(a), 420 + 120 * math.sin(2 * a), 160 * math.cos(a))
    rb = Ribbon(tip9, 760, 30, n=34, front='alarm', back='accent')

    def ribbon_(ctx, t):
        _ground(ctx, (40, 160, 760, 720), None, 'wall')
        x, y, _ = tip9(t)
        rb.draw(ctx, t)
        C.line(ctx, [(x, y), (x - 40, y + 190)], C.mixc(tone('wood'), S_.ink, 0.2), 9)
        return ''
    out.append(('A RIBBON ON A STICK', 'Ribbon(tip, length, width, front, back): it trails the stick\'s figure of eight, curls and turns over',
                (40, 160, 760, 720), tuple(0.15 * i + 0.3 for i in range(10)), ribbon_))

    # 10 streamers on a fan that is switched off
    w10 = Wind(lambda t: 1500 * (1 - C.smooth(C.clamp((t - 1.0) / 1.0))), gusts=0.0, turb=0.5, seed=4)
    sts = streamers([(300, 330 + 40 * i) for i in range(6)], 240, 20, wind=w10, down=(1.0, 0.0))

    def fan(ctx, t):
        _ground(ctx, (80, 220, 560, 440), 620, 'wall')
        look.block(ctx, lambda: ctx.arc(250, 430, 150, 0, C.TAU), tone('metal'), shadow=False)
        look.block(ctx, lambda: ctx.arc(250, 430, 128, 0, C.TAU), C.mixc(tone('metal'), S_.ink, 0.5), shadow=False)
        sp = w10.speed(t) / 1500
        for i in range(3):
            a = t * 40 * sp ** 1.5 + i * C.TAU / 3
            with C.at(ctx, 250, 430, rot=a):
                look.block(ctx, lambda: C.oval(ctx, 0, -58, 34, 58), C.alpha(S_.paper, 0.45 + 0.4 * (1 - sp)), shadow=False)
        for i in range(-4, 5):
            C.line(ctx, [(250 + i * 30, 430 - math.sqrt(max(0, 140 ** 2 - (i * 30) ** 2))), (250 + i * 30, 430 + math.sqrt(max(0, 140 ** 2 - (i * 30) ** 2)))], tone('metal'), 4)
        for st in sts:
            st.draw(ctx, t)
        look.block(ctx, lambda: C.rrect(ctx, 230, 560, 40, 60, 8), tone('metal'), shadow=False)
        return f'fan {sp:.0%}'
    out.append(('STREAMERS ON A FAN', 'streamers(anchors, length, width, wind=...): they flutter in its air, fall and hang when it stops',
                (80, 220, 560, 440), (0.2, 0.4, 0.6, 0.8, 1.2, 1.5, 1.8, 2.1, 2.5, 3.2), fan))

    # 11 a kite
    w11 = Wind(1300, gusts=0.9, seed=6, every=2.0)
    kt = Kite((110, 880), 660, 120, wind=w11)

    def kite_(ctx, t):
        _sky(ctx, (40, 60, 800, 860))
        C.rect(ctx, 0, 880, 900, 100, C.mixc(tone('plant'), S_.paper, 0.25))
        kt.draw(ctx, t)
        look.block(ctx, lambda: ctx.arc(110, 880, 14, 0, C.TAU), S_.ink, shadow=False)
        return f'gust {float(w11.gust(np.array([t]))[0]):.1f}'
    out.append(('A KITE AND ITS TAIL', 'Kite(hand, line, size, wind): it rides, dives and swoops in the gusts; the line bows, the tail streams',
                (40, 60, 800, 860), tuple(0.4 * i for i in range(10)), kite_))

    # 12 a sign knocked
    sg = Sign((260, 260), (500, 260), 300, 170, drop=100, knocks=[(0.4, (520, 0, -300), (0.2, 0.75))])

    def sign_(ctx, t):
        _ground(ctx, (140, 180, 480, 420), None, 'wall')
        C.rect(ctx, 140, 240, 20, 60, C.mixc(tone('metal'), S_.ink, 0.45))

        def face(c2, w, h):
            look.block(c2, lambda: C.rrect(c2, 12, 12, w - 24, h - 24, 14), C.mixc(tone('wood'), S_.paper, 0.25), shadow=False)
            C.text(c2, 'OPEN', w / 2, h / 2 + 22, 64, S_.ink, 'display', 'c')
        cs = sg.draw(ctx, t, face=face)
        n = np.cross(cs[1] - cs[0], cs[3] - cs[0])
        ang = math.degrees(math.atan2(n[0], n[2]))
        return f'turned {ang:+.0f}°'
    out.append(('A SIGN KNOCKED ON ITS CHAINS', 'Sign(a, b, w, h, drop, knocks=[(t, (vx, vy, vz), (u, v))]).draw(ctx, t, face=fn): it swings, turns, settles',
                (140, 180, 480, 420), (0.3, 0.45, 0.6, 0.8, 1.0, 1.3, 1.7, 2.2, 3.0, 4.5), sign_))

    # 13 a pendant lamp bumped
    lp = Pendant((430, 120), 300, 90, knocks=[(0.4, (380, 0, 120))])

    def lamp(ctx, t):
        _ground(ctx, (180, 100, 500, 640), 690, 'night', 'floor')
        C.rect(ctx, 150, 90, 600, 30, C.mixc(tone('night'), S_.ink, 0.3))
        lp.draw(ctx, t, floor=690)
        top, d = lp.axis(t)
        return f'swing {math.degrees(math.atan2(d[0], d[1])):+.0f}°'
    out.append(('A PENDANT LAMP BUMPED', 'Pendant(ceiling, drop, r, knocks=[(t, dv)]).draw(ctx, t, floor=y): the cone and the pool of light swing with it',
                (180, 100, 500, 640), (0.3, 0.45, 0.6, 0.8, 1.0, 1.25, 1.5, 2.0, 2.8, 4.0), lamp))

    # 14 a tassel on a curtain tie that is pulled
    an = lambda t: (400 + 90 * C.inout(C.clamp((t - 0.3) / 0.25)), 300)
    ts = Tassel(an, 70, 70)

    def tassel(ctx, t):
        _ground(ctx, (250, 220, 360, 330), None, 'wall')
        x, y = an(t)
        C.rect(ctx, 250, y - 14, x - 250, 28, tone('secondary'), 10)
        ts.draw(ctx, t, 'alarm')
        return ''
    out.append(('A TASSEL ON A TIE', 'Tassel(anchor, cord, size): it lags the pull, the threads fan out on the swing and fall together',
                (250, 220, 360, 330), (0.25, 0.35, 0.45, 0.55, 0.65, 0.8, 1.0, 1.3, 1.8, 2.6), tassel))

    # 15 a banner on a lamp post in a gust
    w15 = Wind(lambda t: 300 + 1300 * float(_bump((t - 0.4) / 2.2)), gusts=0.0, seed=9, angle=0, z=0.5)
    bn = Banner(400, 280, 180, 380, wind=w15, design=Emblem(Design('secondary'), 'ring', 0.5, 0.38, 0.32, 'paper'))

    def banner(ctx, t):
        _sky(ctx, (200, 180, 400, 560))
        C.rect(ctx, 290, 180, 14, 600, C.mixc(tone('metal'), S_.ink, 0.25), 5)
        bn.draw(ctx, t)
        return f'wind {w15.speed(t):.0f}'
    out.append(('A BANNER IN A GUST', 'Banner(x, y, w, h, wind, design): it swings out in the gust and falls back, rippling',
                (200, 180, 400, 560), (0.2, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1, 2.5, 3.0, 3.8), banner))

    # 16 the washing on a line in a gust
    w16 = Wind(lambda t: gust(t, 0.5, 1.6, 500, 1300), gusts=0.3, seed=12, z=0.7)
    wl = Washing((140, 320), (620, 330), n=24, wind=w16, items=[
        (3, 5, 150, Stripes(('alarm', 'paper', 'alarm'), axis='h', widths=(0.7, 0.1, 0.2))), (11, 4, 120, 'soft'),
        (17, 4, 140, Stripes(('primary', 'paper', 'primary')))])

    def washing(ctx, t):
        _ground(ctx, (100, 220, 560, 420), 600, 'wall')
        for x in (140, 620):
            pole(ctx, x, 600, 300, 6, 'wood', finial=False, base=False)
        wl.draw(ctx, t)
        return f'wind {w16.speed(t):.0f}'
    out.append(('THE WASHING IN A GUST', 'Washing(a, b, items=[(first, cells, h, design)], wind): the gust lifts and fills each thing, the line swings',
                (100, 220, 560, 420), (0.2, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1, 2.5, 3.0, 3.8), washing))
    return out


def sheet(path, brand=None, only=None, cw=200, ch=240, n=10):
    """the review sheet: one strip of moments per thing, each named with the call that makes it"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    s = _S()
    strips = _strips()
    if only:
        strips = [st for i, st in enumerate(strips) if i in only]
    head, foot = 40, 24
    rh = head + ch + foot
    W = cw * n
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, rh * len(strips))
    ctx = cairo.Context(surf)
    C.rect(ctx, 0, 0, W, rh * len(strips), C.mixc(s.bg, s.paper, 0.5))
    for r, (title, call, view, times, fn) in enumerate(strips):
        y0 = r * rh
        C.rect(ctx, 0, y0, W, head, s.ink)
        tw = C.text(ctx, title, 12, y0 + 27, 18, s.paper, 'display', 'l')
        C.text(ctx, C.fit_text(call, W - tw - 40, 12, 'mono') if hasattr(C, 'fit_text') else call, 12 + tw + 16, y0 + 26, 12,
               C.mixc(s.paper, s.ink, 0.3), 'mono', 'l')
        for i, t in enumerate(times[:n]):
            cell, cap = _cell(fn, t, view, cw, ch)
            ctx.set_source_surface(cell, i * cw, y0 + head); ctx.paint()
            C.text(ctx, f't {t:.2f}' + (f'  {cap}' if cap else ''), i * cw + 6, y0 + head + ch + 17, 12, s.ink, 'text', 'l')
            C.rect(ctx, i * cw + cw - 1, y0 + head, 1, ch + foot, C.alpha(s.ink, 0.25))
    surf.write_to_png(path)
    return path


# ---------------------------------------------------------------------------------------------------- checks
STRETCH_TOL = 0.06      # a link may stretch or shrink this share of its length, at most, in any frame
PIN_TOL = 0.01          # px: a pinned point stays this close to its anchor
SETTLE = 12.0           # px/s: the fastest point is slower than this once a thing has had time to settle
PASS_TOL = 1.0          # px: a link may dip this far into a pole or a body (anti-aliasing scale), no more


def _cases():
    """small scenes the checks run on: name -> (thing, its Sim, t0, t1)"""
    out = {}
    end = lambda t: (520 + 220 * C.inout(C.clamp((t - 0.3) / 0.7)), 420 - 60 * C.inout(C.clamp((t - 0.3) / 0.7)))
    r = Rope((120, 380), end, 760, n=26)
    out['rope'] = (r, r, 0.0, 6.0)
    w = Wind(1700, gusts=0.7, seed=3)
    f = Flag(150, 880, 700, wind=w)
    out['flag'] = (f, f.sheet, 0.0, 2.5)
    w2 = Wind(lambda t: 1700 * (1 - C.smooth(C.clamp((t - 0.3) / 1.2))) + 120, gusts=0.3, seed=5)
    f2 = Flag(150, 880, 700, wind=w2)
    out['flag-calm'] = (f2, f2.sheet, 0.0, 4.5)
    sg = Sign((260, 260), (500, 260), 300, 170, drop=100, knocks=[(0.4, (520, 0, -300), (0.2, 0.75))])
    out['sign'] = (sg, sg, 0.0, 6.5)
    b = Bunting((40, 300), (720, 330), n=8, wind=Wind(1100, gusts=0.8, seed=8, loop=3.0), loop=3.0)
    out['bunting'] = (b, b, 0.0, 3.0)
    xs, ps = walker('pop-sam', 120, 760, 900, 520, 30, 0.2, 1.8, run=True)
    cape = Cape(lambda t: rig('pop-sam', xs(t), 900, 520, pose=ps(t), yaw=30))
    out['cape'] = (cape, cape, 0.0, 6.0)
    lp = Pendant((430, 120), 300, 90, knocks=[(0.4, (380, 0, 120))])
    out['lamp'] = (lp, lp, 0.0, 6.5)
    return out


def _frames(t0, t1, fps=30):
    return [t0 + i / fps for i in range(int(round((t1 - t0) * fps)) + 1)]


def stretch_problems(cases=None, names=('rope', 'flag', 'sign', 'cape', 'bunting')):
    """every full-strength link keeps its length within STRETCH_TOL in every frame"""
    cases = cases or _cases()
    out = []
    for nm in names:
        thing, sim, t0, t1 = cases[nm]
        I, J, R = sim.segments()
        free = (sim.w[I] > 0) | (sim.w[J] > 0)              # a link between two pinned points is the anchors' business
        I, J, R = I[free], J[free], R[free]
        worst, at = 0.0, t0
        for t in _frames(t0, t1, 15):
            X = sim.at(t)
            e = np.abs(np.sqrt(((X[J] - X[I]) ** 2).sum(1)) / R - 1).max()
            if e > worst:
                worst, at = e, t
        if worst > STRETCH_TOL:
            out.append(f'{nm}: a link stretches {worst:.1%} at t {at:.2f} (most {STRETCH_TOL:.0%})')
    return out


class _Floppy(Rope):
    """self-test: a rope solved with one pass a step (its links stretch under a quick move)"""
    iters_override = 1

    def _solve(self, X, t, n=None):
        Sim._solve(self, X, t, 1)


def pin_problems(cases=None, names=('rope', 'sign', 'cape', 'bunting', 'lamp', 'flag')):
    """a pinned point stays on its anchor (a flag's rings stay on the pole at their heights)"""
    cases = cases or _cases()
    out = []
    for nm in names:
        thing, sim, t0, t1 = cases[nm]
        worst, at = 0.0, t0
        for t in _frames(t0, t1, 10):
            X = sim.at(t)
            if isinstance(thing, Flag):
                H = X[thing.hz]
                e = max(np.abs(np.hypot(H[:, 0] - thing.x, H[:, 2]) - thing.r).max(), np.abs(H[:, 1] - thing.ring_y).max())
            else:
                e = float(np.abs(X[sim.pin_idx] - sim.pin_fn(t)).max())
            if e > worst:
                worst, at = e, t
        if worst > PIN_TOL:
            out.append(f'{nm}: a fixed point leaves its anchor by {worst:.2f} px at t {at:.2f}')
    return out


class _LoosePin(Rope):
    """self-test: a rope whose pinned ends weigh like the rest and are set only before each pass"""

    def __init__(self, *a, **kw):
        Rope.__init__(self, *a, **kw)
        self.w[self.pin_idx] = 1.0
        self._prep()

    def _solve(self, X, t, n=None):
        P = self.pin_fn(t)
        B = self._buf
        B[...] = X
        for it in range(self.iters):
            B[self.pin_idx] = P
            for g in self._g:
                g.apply(B)
        X[...] = B


def settle_problems(cases=None, names=(('rope', 5.0), ('sign', 5.4), ('cape', 5.0), ('lamp', 5.4))):
    """after the anchor stops (or the knock), the thing comes to rest: its fastest point is under SETTLE px/s"""
    cases = cases or _cases()
    out = []
    for nm, t in names:
        thing, sim, t0, t1 = cases[nm]
        v = max(float(np.sqrt((sim.vel(t + u) ** 2).sum(1)).max()) for u in np.arange(0, 1.0, 1 / 15))
        if v > SETTLE:
            out.append(f'{nm}: still moving at {v:.0f} px/s in the second from t {t:.1f} (it should settle under {SETTLE:.0f})')
    return out


class _Undamped(Pendant):
    """self-test: a lamp in a vacuum with nothing to slow it (it never settles)"""

    def __init__(self, *a, **kw):
        Pendant.__init__(self, *a, **kw)
        self.damp = 0.0

    def _solve(self, X, t, n=None):
        Sim._solve(self, X, t, n)


def loop_problems(cases=None, names=('bunting',), step=1 / 30):
    """what says it loops, loops: the frame at t0 + L is the frame at t0, and the frames by the seam move no more
    than elsewhere (no pop where the cycle is blended)"""
    cases = cases or _cases()
    out = []
    for nm in names:
        thing, sim, t0, t1 = cases[nm]
        L = sim.loop
        if not L:
            out.append(f'{nm}: has no loop')
            continue
        d = float(np.abs(sim.at(t0 + L) - sim.at(t0)).max())
        if d > 1e-6:
            out.append(f'{nm}: the loop does not close: the last frame is {d:.2f} px off the first')
        moves = []
        for t in _frames(t0, t0 + L, 30)[:-1]:
            moves.append(float(np.sqrt(((sim.at(t + step) - sim.at(t)) ** 2).sum(1)).max()))
        seam = max(moves[-int(0.7 / step):] + moves[:3])
        body = sorted(moves)[int(len(moves) * 0.95)]
        if seam > 1.6 * body + 1.0:
            out.append(f'{nm}: a pop at the loop\'s seam: {seam:.1f} px in a frame (elsewhere at most {body:.1f})')
    return out


class _NoBlend(Bunting):
    """self-test: a 'loop' that only wraps the time and does not blend the cycle's end into its start"""

    def at(self, t):
        return self.raw(self.t0 + self.loop + (t - self.t0) % self.loop)


def _digest(sim, times):
    import hashlib
    h = hashlib.md5()
    for t in times:
        h.update(np.round(sim.at(t), 6).tobytes())
    return h.hexdigest()


class _Drifty(Rope):
    """self-test: a rope that steps on from wherever the last call left it (its frames depend on the order asked)"""

    def at(self, t):
        last = getattr(self, '_last', None)
        if last is None:
            X = self.raw(t)
        else:
            lt, X = last
            X = X + (self.raw(t) - self.raw(lt)) * 1.0 + 0.0 * X
            X = X + np.sin(lt * 7.0) * 0.5                  # what the order leaves behind
        self._last = (t, X)
        return X.copy()


def _fresh_cases(broken=False):
    """the scenes the fresh-process check builds (in this process, or in a new one)"""
    end = lambda t: (520 + 220 * C.inout(C.clamp((t - 0.3) / 0.7)), 420)
    cls = _Drifty if broken else Rope
    return {'rope': cls((120, 380), end, 760, n=20),
            'flag': Flag(150, 880, 600, wind=Wind(1600, gusts=0.7, seed=3), nu=12, nv=8).sheet}


FRESH_TIMES = [0.0, 0.4, 0.9, 1.3, 1.6, 2.0]


def fresh_problems(broken=False):
    """the same t gives the same shape in a new process asked in another order (and here, in order)"""
    import subprocess, sys, json
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    here = {}
    for nm, sim in _fresh_cases(broken).items():
        here[nm] = {t: _digest(sim, [t]) for t in FRESH_TIMES}
    order = FRESH_TIMES[::-1][::2] + FRESH_TIMES[::2]
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    code = ('import sys, json; sys.path.insert(0, %r)\n'
            'from motionkit import cloth as K, style\n'
            'style.load(%r)\n'
            'out = {}\n'
            'for nm, sim in K._fresh_cases(%r).items():\n'
            '    out[nm] = {str(t): K._digest(sim, [t]) for t in %r}\n'
            'print(json.dumps(out))\n') % (root, os.path.join(root, 'examples', 'blank', 'brand.json'), broken,
                                           [t for t in order])
    res = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=root)
    if res.returncode:
        return ['fresh process failed: ' + res.stderr.strip().splitlines()[-1]]
    there = json.loads(res.stdout.strip().splitlines()[-1])
    out = []
    for nm in here:
        for t in FRESH_TIMES:
            if str(t) in there[nm] and there[nm][str(t)] != here[nm][t]:
                out.append(f'{nm}: t {t} draws differently in a new process asked in another order')
    return out


def _seg_samples(sim, X):
    I, J, _ = sim.segments()
    return np.concatenate([X[I] * (1 - u) + X[J] * u for u in (0.25, 0.5, 0.75)] + [X])


def pass_problems(cases=None, names=('flag', 'flag-calm', 'cape')):
    """no link passes through the pole it flies from or the body it hangs on (its points and links stay outside)"""
    cases = cases or _cases()
    out = []
    for nm in names:
        thing, sim, t0, t1 = cases[nm]
        worst, at = 0.0, t0
        for t in _frames(t0, t1, 15):
            X = sim.at(t)
            Q = _seg_samples(sim, X)
            if isinstance(thing, Flag):
                pole_ = Capsule((thing.x, thing.y), (thing.x, thing.top - thing.r * 3), thing.r)
                keep = np.ones(len(Q), dtype=bool)
                hz = set(thing.hz.tolist())
                I, J, _ = sim.segments()
                d = pole_.dist(t, Q)
                # a link from a ring starts on the pole: only its far three quarters are tested
                n = len(I)
                ring = np.array([(i in hz) or (j in hz) for i, j in zip(I.tolist(), J.tolist())])
                mask = np.concatenate([~ring, np.ones(n, dtype=bool), np.ones(n, dtype=bool), np.array([i not in hz for i in range(len(X))])])
                d = d[mask]
            else:
                d = thing.body.dist(t, Q)
            m = float(-d.min()) if len(d) else 0.0
            if m > worst:
                worst, at = m, t
        if worst > PASS_TOL:
            out.append(f'{nm}: a link passes {worst:.1f} px into {"the pole" if isinstance(thing, Flag) else "the body"} at t {at:.2f}')
    return out


def _no_colliders(cases):
    """self-test: the same scenes with nothing to stop the cloth"""
    for nm in ('flag-calm', 'cape'):
        thing, sim, t0, t1 = cases[nm]
        sim.colliders = []
        sim._ck, sim._cur = {}, None
    return cases


def check(verbose=True):
    """every check of this module, each with the self-test that proves it catches a broken case; returns the findings"""
    cases = _cases()
    broken_rope = {'rope': (None, _Floppy((120, 380), lambda t: (520 + 520 * C.inout(C.clamp((t - 0.3) / 0.25)), 420), 760, n=26), 0.0, 2.0)}
    loose = {'rope': (None, _LoosePin((120, 380), lambda t: (520 + 220 * C.inout(C.clamp((t - 0.3) / 0.7)), 420), 760, n=26), 0.0, 2.0)}
    undamped = {'lamp': (None, _Undamped((430, 120), 300, 90, knocks=[(0.4, (380, 0, 120))]), 0.0, 6.5)}
    nob = _NoBlend((40, 300), (720, 330), n=8, wind=Wind(1100, gusts=0.8, seed=8), loop=3.0)   # its wind does not loop
    groups = [
        ('LENGTH CHECK', lambda: stretch_problems(cases), lambda: stretch_problems(broken_rope, ('rope',)),
         'a rope solved with one pass a step (it stretches) is no longer caught'),
        ('PIN CHECK', lambda: pin_problems(cases), lambda: pin_problems(loose, ('rope',)),
         'an end that is pulled off its anchor is no longer caught'),
        ('SETTLE CHECK', lambda: settle_problems(cases), lambda: settle_problems(undamped, (('lamp', 6.4),)),
         'a swing that never dies away is no longer caught'),
        ('LOOP CHECK', lambda: loop_problems(cases), lambda: loop_problems({'bunting': (nob, nob, 0.0, 3.0)}),
         'a loop that does not blend its end into its start is no longer caught'),
        ('FRESH CHECK', lambda: fresh_problems(), lambda: fresh_problems(broken=True),
         'a thing whose frame depends on the frames asked before it is no longer caught'),
        ('PASS CHECK', lambda: pass_problems(cases), lambda: pass_problems(_no_colliders(_cases())),
         'cloth with nothing to stop it at the pole or the body is no longer caught'),
    ]
    bad = []
    for name, run, selftest, why in groups:
        found = run()
        if not selftest():
            found = found + [f'self-test: {why}']
        if found and verbose:
            print(name)
            for f_ in found[:12]:
                print('  ' + f_)
        bad += found
    return bad, len(groups)


def main():
    """the command line: write the sheets, run the checks, exit 1 on a finding"""
    import argparse, sys
    ap = argparse.ArgumentParser(description='cloth, ropes and things that hang: review sheets and checks')
    ap.add_argument('out', nargs='?', help='write the sheet here (and <name>-<style>.png in a few looks)')
    ap.add_argument('--brand', help='brand.json to draw the main sheet in (default: examples/blank)')
    ap.add_argument('--only', help='only these strips, e.g. 0,4,5')
    ap.add_argument('--styles', default='sticker:examples/kerfuffle/brand.json,chalkboard:styles/chalkboard/brand.json',
                    help='name:brand pairs for the style sheets ("" for none)')
    ap.add_argument('--sheets-only', action='store_true', help='only the sheets (the checks take about a minute)')
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    only = [int(v) for v in a.only.split(',')] if a.only else None
    if a.out:
        print(sheet(a.out, a.brand, only))
        base, ext = os.path.splitext(a.out)
        for pair in [p for p in a.styles.split(',') if p]:
            name, b = pair.split(':')
            print(sheet(f'{base}-{name}{ext}', os.path.join(root, b), only or [0, 2, 6, 10, 11, 12]))
    if a.sheets_only:
        return
    style.load(a.brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    bad, n = check()
    print(f'cloth: {len(bad)} finding{"" if len(bad) == 1 else "s"} ({n} checks, each with its self-test)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
