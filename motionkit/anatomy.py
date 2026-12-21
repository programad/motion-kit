"""Anatomy: legs, wings, tails, beaks, horns and feelers on any body, each in front of it or behind it by where it really is.

A drawn animal has a fixed paint order, and a limb does not: a leg is behind the belly, comes out under it, passes in
front of it as the animal turns, and goes behind again. Fading a second copy in and out, or a list of which leg is painted
when, has to be worked out again for every animal and is wrong at some angle for each. Here the picture is decided the way
the eye does it: at every point, what is NEAREST is what is seen.

- The body is a few **masses** (eggs with a place in space): they only say how near the body's surface is; the
  drawing of the body stays whatever it is.
- Whatever grows out of it is a **Tube** (a leg, a toe, a tail, a beak: a chain of balls, thick and thin) or a **Plate**
  (a wing, a leaf, a fin: a flat drawing standing in space). A tube carries what grows out of IT (`kids`: toes on a
  foot, a claw on a toe), and so on.
- It is painted in two places. Behind the body: all of it, and the body covers what it covers. In front of the body:
  only the region where it is nearer than the body's surface. Where a leg comes out through the surface that region grows
  from nothing, so nothing appears at once, whatever the turn.
- Limbs among themselves are painted from the farthest to the nearest, compared where they cross in the picture. Two limbs
  can only change places where they are equally near, and there they would touch: so this never pops either.

    an = Anatomy(art, view)                      # view(pose) = the turn.View the animal faces
    an.mass('body', lambda p: [Egg((0, 0, -170), (140, 165, 150))])         # part, eggs: (f, l, y), radii along f, l, y
    an.grow('leg_l', 'root', lambda p: leg(...))   # any number of these: 2 legs, 8 legs, 4 wings, a tail
    an.behind()                                  # here in the art's paint order, before the body is drawn
    ... the body and all that is drawn on it ...
    an.front()                                   # and here, after it

Space is `motionkit.turn`'s: f ahead, l to the side (screen right when it faces us), y as drawn (up is negative).
`wrong_layers` paints an animal with every limb in a flat colour of its own and compares it, point by point, with what is
really nearest; `gait` and `step` walk any number of legs.
"""
import math

import numpy as np

from .rig import Shape, hull, smooth
from .turn import View, outside, ramp

FINE = 40              # places along a long tube where it is compared with the body


class Egg:
    """a mass of the body: its middle at = (f, l, y) and its radii (along f, l, y); one number = a ball"""

    def __init__(self, at, r):
        self.at = np.asarray(at, float)
        self.r = np.asarray((r, r, r) if np.isscalar(r) else r, float)


class Tube:
    """a soft limb: points = [(f, l, y), ...] from its root (inside what it grows from) to its tip, radii one a point (or
    one for all). colour may be a palette name, a colour or `mix(...)`; under = (colour, share): its lower side in shade;
    bands = [(from, to, colour)] along it, 0..1 (a sock, a ring, a hoof); gloss = (colour, alpha) a light along its upper
    side; kids = what grows out of it; cast = (colour, alpha, how far): the shade it throws on what is behind it;
    curve=False keeps its corners; rank = its place among limbs that lie inside each other (the two halves of a beak and the mouth
    between them): the higher one is painted over the lower one, whatever their depth"""

    def __init__(self, points, radii, colour, under=None, bands=(), gloss=None, kids=(), cast=None, curve=True, alpha=1.0, rank=None):
        P = np.asarray(points, float).reshape(-1, 3)
        R = np.full(len(P), float(radii)) if np.isscalar(radii) else np.asarray(radii, float)
        long = float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())
        n = FINE if bands else int(min(max(3.2 * long / max(R.mean(), 1e-6), 7 if curve and len(P) > 2 else 3), FINE))
        self.P, self.R = _along(P, R, n, curve)
        self.colour, self.under, self.bands, self.gloss, self.kids = colour, under, bands, gloss, list(kids)
        self.cast, self.alpha, self.rank = cast, alpha, rank


class Plate:
    """a flat drawing that stands in space (a wing, a fin, an ear): root = (f, l, y), up = the way its own -y runs and
    across = the way its own x runs, as (f, l, y) for one unit of the drawing. shapes = [(shape, colour, alpha, stroke or
    None)], each kept inside the first one. thick = how far it stands off (it is compared that much nearer)"""

    def __init__(self, root, up, across, shapes, thick=0.0):
        self.root, self.up, self.across = (np.asarray(v, float) for v in (root, up, across))
        self.shapes, self.thick, self.kids, self.rank = shapes, thick, [], None


def mix(a, b, k):
    """a colour between two palette colours (k = 0 is a): a far leg paler than a near one, little by little"""
    return ('mix', a, b, round(min(max(float(k), 0.0), 1.0), 3))


def _along(P, R, n, curve=True):
    """n places along a chain of points, evenly spread, on a curve through them (Catmull-Rom), with their radii"""
    if len(P) == 1:
        return P, R
    if curve and len(P) > 2:
        d = np.maximum(np.linalg.norm(np.diff(P, axis=0), axis=1), 1e-6) ** 0.5
        t = np.concatenate(([0.0], np.cumsum(d)))
        m = np.empty_like(P)
        m[1:-1] = ((P[1:-1] - P[:-2]) / d[:-1, None] * d[1:, None] + (P[2:] - P[1:-1]) / d[1:, None] * d[:-1, None]) / (d[:-1] + d[1:])[:, None]
        m[0], m[-1] = (P[1] - P[0]) / d[0], (P[-1] - P[-2]) / d[-1]
        u = np.linspace(0.0, t[-1], n * 3)
        i = np.clip(np.searchsorted(t, u, side='right') - 1, 0, len(P) - 2)
        h, k = d[i], (u - t[i]) / d[i]
        a, b = 2 * k ** 3 - 3 * k ** 2 + 1, k ** 3 - 2 * k ** 2 + k
        Q = a[:, None] * P[i] + (b * h)[:, None] * m[i] + (1 - a)[:, None] * P[i + 1] + ((k ** 3 - k ** 2) * h)[:, None] * m[i + 1]
        S = R[i] + (R[i + 1] - R[i]) * (3 * k ** 2 - 2 * k ** 3)
    else:
        Q, S = P, R
    s = np.concatenate(([0.0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))))
    w = np.linspace(0.0, s[-1], n)
    return np.stack([np.interp(w, s, Q[:, j]) for j in range(3)], axis=1), np.interp(w, s, S)


# ------------------------------------------------------------------------------- what is nearest
class _Cover:
    """what may hide a limb: eggs and balls, as ellipsoids in the picture of one part (x, y) and toward the lens (d)"""

    def __init__(self, C, S, inv):
        self.C, self.inv = C, inv                                    # middles (n, 3); the picture back into the part they are drawn with
        self.K = np.linalg.inv(S[:, :2, :2])                         # the ellipse each one shows
        P = np.linalg.inv(S)
        self.c, self.b = P[:, 2, 2], P[:, 2, :2]
        self.thin = np.sqrt(np.linalg.eigvalsh(S[:, :2, :2])[:, 0])     # its least radius in the picture

    def meets(self, q, r):
        """does any of the picture's discs (middles q, radii r in its own units) come over it at all?"""
        u = (q @ self.inv[:2, :2].T + self.inv[:2, 2])[:, None, :] - self.C[None, :, :2]
        return bool((np.sqrt(np.einsum('nki,kij,nkj->nk', u, self.K, u)) < 1.02 + (r[:, None] + 1.0) / self.thin).any())

    def near(self, q, r):
        """how near its surface is under each picture point q (n, 2): the depth of what covers a limb of radius r there (-inf: nothing)"""
        q = q @ self.inv[:2, :2].T + self.inv[:2, 2]
        u = q[:, None, :] - self.C[None, :, :2]
        Q = np.einsum('nki,kij,nkj->nk', u, self.K, u)
        out = Q > 1.0
        k = np.where(out, 1.0 / np.sqrt(np.maximum(Q, 1e-9)), 1.0)     # beside it: as near as its edge there
        mid = self.C[None, :, 2] - np.einsum('nki,ki->nk', u, self.b) / self.c * k
        far = np.linalg.norm(u, axis=2) * (1.0 - k)                    # and how far beside it
        D = mid + np.sqrt(np.maximum(1.0 - Q, 0.0) / self.c)
        return np.where(out, D - 6.0 * np.maximum(far - r[:, None], 0.0), D).max(axis=1)


def _space(v):
    """the matrix from (f, l, y) to (x, y, toward the lens)"""
    return np.array([[v.s, v.c, 0.0], [v.tilt * v.c, -v.tilt * v.s, 1.0], [v.c, -v.s, 0.0]])


def _eggs(eggs, v, inv):
    M = _space(v)
    A = np.stack([M @ np.diag(e.r) for e in eggs])
    return _Cover(np.stack([M @ e.at for e in eggs]), A @ A.transpose(0, 2, 1) + 1e-6 * np.eye(3), inv)


def _balls(c, inv):
    """a tube's own balls as a cover for what grows out of it"""
    keep = np.unique(np.linspace(0, len(c) - 1, 14).round().astype(int))
    return _Cover(c[keep, :3], np.eye(3)[None] * (c[keep, 3] ** 2)[:, None, None] + 1e-6 * np.eye(3), inv)


class _Seen:
    """a limb placed for one pose: c = its balls (x, y, depth, radius) in its part's picture, W = that part's matrix"""

    def __init__(self, form, v, W, name):
        self.form, self.W, self.v, self.name = form, W, v, name
        self.own, self.clear, self.drawn = None, False, {}
        self.k = math.sqrt(abs(np.linalg.det(W[:2, :2])))
        M = _space(v)
        if isinstance(form, Plate):
            self.M = np.stack([M @ form.across, -(M @ form.up), M @ form.root], axis=1)          # the drawing's (x, y, 1) to (x, y, depth)
            self.M[2, 2] += form.thick
            lo, hi = form.shapes[0][0].pts.min(axis=0), form.shapes[0][0].pts.max(axis=0)
            self.gx, self.gy = np.linspace(lo[0], hi[0], 9), np.linspace(lo[1], hi[1], 17)
            g = np.stack(np.meshgrid(self.gx, self.gy), axis=-1).reshape(-1, 2)
            q = np.c_[g, np.ones(len(g))] @ self.M.T
            mid = np.abs(g[:, 0] - 0.5 * (lo[0] + hi[0])) < 0.3 * (hi[0] - lo[0])
            self.grid, self.c = q, np.c_[q[mid], np.full(mid.sum(), 0.06 * (hi[0] - lo[0]))]
        else:
            q = form.P @ M.T
            self.c = np.c_[q, form.R]
        self.pic = self.c[:, :2] @ W[:2, :2].T + W[:2, 2]
        self.kids = [_Seen(k, v, W, self.name) for k in form.kids]

    def out(self, covers, root=None):
        """what of it is nearer than everything in covers: (which of its balls may be seen, the region of the picture where it is
        the nearer one: None = all of it). root = what it grows from: then, whether all of it that is not in front of the root is
        hidden by the root (so it need not be painted behind it)"""
        r = self.c[:, 3]
        if not covers:
            return np.ones(len(r), bool), None
        g = self.c[:, 2] - np.max([v.near(self.pic, r) for v in covers], axis=0)
        on = g > -r
        if not on.any():
            return (on, None) if root is None else False
        if root is not None:
            on[:] = True
        P, R, D = self.pic[on], r[on] * self.k, self.c[on, 2]
        lo, hi = (P - R[:, None]).min(axis=0) - 1.0, (P + R[:, None]).max(axis=0) + 1.0
        n = [int(min(max(math.ceil((hi[i] - lo[i]) / max(0.22 * R.mean(), 1e-6)), 6), 40)) for i in (0, 1)]
        x, y = np.linspace(lo[0], hi[0], n[0]), np.linspace(lo[1], hi[1], n[1])
        q = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
        few = np.unique(np.linspace(0, len(P) - 1, 16).round().astype(int))
        far = np.linalg.norm(q[:, None] - P[None, few], axis=2) / self.k
        top = D[None, few] + np.sqrt(np.maximum((R[few] / self.k) ** 2 - far ** 2, 0.0)) - 2.0 * np.maximum(far - R[few] / self.k, 0.0)
        g = (top.max(axis=1) - np.max([v.near(q, np.zeros(len(q))) for v in covers], axis=0)).reshape(n[1], n[0])
        if root is not None:
            back = (far < R[few] / self.k).any(axis=1) & (g.ravel() <= 0.0)
            return not back.any() or bool((np.linalg.norm(q[back, None] - root.pic[None], axis=2) < root.c[:, 3] * root.k + 0.6).any(axis=1).all())
        if (g > 0.0).all():
            return on, None
        return (on, _where(x, y, g)) if (g > 0.0).any() else (on & False, None)

    def all_balls(self):
        """its balls and those of all that grows out of it, in the picture: (x, y, depth, radius)"""
        out = [np.c_[self.pic, self.c[:, 2], self.c[:, 3] * self.k]]
        for k in self.kids:
            out.append(k.all_balls())
        return np.concatenate(out)


def _flat_gap(a, A, b, B):
    """how much nearer limb a is than limb b where they cross, when one of them is a plate (its depth is known at every point of the
    picture): 0 when they do not cross, None when neither is a plate. A, B = their balls"""
    if not isinstance(b.form, Plate):
        if not isinstance(a.form, Plate):
            return None
        d = _flat_gap(b, B, a, A)
        return -d
    T = np.array([*(b.W @ np.array([b.M[0], b.M[1], (0.0, 0.0, 1.0)]))[:2], (0.0, 0.0, 1.0)])
    if abs(np.linalg.det(T[:2, :2])) < 1e-3:                           # edge on: only its middle line is there
        return float(A[:, 2].mean() - B[:, 2].mean())
    q = A[:, :3]
    if isinstance(a.form, Plate):
        q = np.c_[a.grid[:, :2] @ a.W[:2, :2].T + a.W[:2, 2], a.grid[:, 2]]
    I = np.linalg.inv(T)
    p = q[:, :2] @ I[:2, :2].T + I[:2, 2]
    P = b.form.shapes[0][0].pts
    mid, half = 0.5 * (P.min(axis=0) + P.max(axis=0)), 0.5 * (P.max(axis=0) - P.min(axis=0)) + 1e-6
    on = (((p - mid) / half) ** 2).sum(axis=1) < 1.2
    return float((q[on, 2] - np.c_[p[on], np.ones(on.sum())] @ b.M[2]).mean()) if on.any() else 0.0


def _sorted(seen):
    """limbs from the farthest to the nearest, each pair compared where they cross in the picture"""
    n = len(seen)
    if n < 2:
        return list(seen)
    B = [b[::2] if len(b) > 40 else b for b in (s.all_balls() for s in seen)]
    rank = [s.form.rank for s in seen]
    mean = [float(b[:, 2].mean()) for b in B]
    over = [set() for _ in range(n)]                                   # over[i]: those that must be painted before i
    for i in range(n):
        for j in range(i + 1, n):
            a, b = B[i], B[j]
            d = _flat_gap(seen[i], a, seen[j], b)
            if d is not None:
                if d:
                    (over[i] if d > 0 else over[j]).add(j if d > 0 else i)
                continue
            if rank[i] is not None and rank[j] is not None:
                (over[i] if rank[i] > rank[j] else over[j]).add(j if rank[i] > rank[j] else i)
                continue
            gap = (a[:, None, 3] + b[None, :, 3]) - np.linalg.norm(a[:, None, :2] - b[None, :, :2], axis=2)
            hit = gap > 0.0
            if hit.any():
                w = gap * hit
                d = float((w * (a[:, None, 2] - b[None, :, 2])).sum() / w.sum())
                (over[i] if d > 0 else over[j]).add(j if d > 0 else i)
    out, left = [], set(range(n))
    while left:
        free = [i for i in left if not (over[i] & left)] or list(left)
        i = min(free, key=lambda k: mean[k])
        out.append(seen[i])
        left.discard(i)
    return out


def _runs(c, on):
    """the balls of a tube as far as they are seen: [[(x, y, r), ...]] one list a stretch, few balls where nothing changes"""
    runs, cur = [], []
    for i in range(len(c)):
        if on[i]:
            if not (len(c) > 20 and 0 < i < len(c) - 1 and on[i - 1] and on[i + 1] and i % 2):
                cur.append((c[i, 0], c[i, 1], c[i, 3]))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return runs


def _tube_ops(s, covers):
    f, c, (on, region) = s.form, s.c, s.out(covers)
    ops, inn = [], [region] if region is not None else []
    for m, run in enumerate(_runs(c, on)):
        key = (on.tobytes(), m)                                        # the same outline behind the body and in front of it
        if key not in s.drawn:
            s.drawn[key] = (hull(run).transformed(s.W),
                            hull([(x - 0.35 * f.under[1] * r, y - 0.7 * f.under[1] * r, r) for x, y, r in run]).transformed(s.W) if f.under else None)
        whole, lit = s.drawn[key]
        if f.cast and covers:
            col, al, far = f.cast
            ops.append((hull([(x, y + 0.5 * far, r + far) for x, y, r in run]).transformed(s.W), col, al, inn + ['body'], None))
        if f.under:
            ops.append((whole, f.under[0], f.alpha, inn, None))
            ops.append((lit, f.colour, f.alpha, inn + [whole], None))
        else:
            ops.append((whole, f.colour, f.alpha, inn, None))
        n = len(c) - 1
        for a, b, col in f.bands:
            i, j = int(round(a * n)), int(round(b * n))
            for r2 in _runs(c[i:j + 1], on[i:j + 1]):
                ops.append((hull(r2).transformed(s.W), col, f.alpha, inn + [whole], None))
        if f.gloss and len(run) > 1:
            ops.append((hull([(x - 0.3 * r, y - 0.42 * r, max(0.16 * r, 0.6)) for x, y, r in run[len(run) // 6: max(len(run) * 4 // 5, len(run) // 6 + 1)]]).transformed(s.W),
                        f.gloss[0], f.gloss[1], inn + [whole], None))
    return ops


def _plate_ops(s, covers):
    f = s.form
    M = np.array([[s.M[0, 0], s.M[0, 1], s.M[0, 2]], [s.M[1, 0], s.M[1, 1], s.M[1, 2]], [0.0, 0.0, 1.0]])
    clip = []
    if covers:
        q = s.grid[:, :2] @ s.W[:2, :2].T + s.W[:2, 2]
        g = s.grid[:, 2] - np.max([v.near(q, np.full(len(q), 0.5)) for v in covers], axis=0)
        if (g <= 0.0).all():
            return []
        clip = ['body']                                               # only over the body: beside it the copy behind it is seen
        if not (g > 0.0).all():
            part = _where(s.gx, s.gy, g.reshape(len(s.gy), len(s.gx)))
            if part is None:
                return []
            clip.append(part.transformed(M).transformed(s.W))
    first = f.shapes[0][0].transformed(M).transformed(s.W)
    ops = []
    for i, (sh, col, al, stroke) in enumerate(f.shapes):
        ops.append((first if i == 0 else sh.transformed(M).transformed(s.W), col, al, clip + ([first] if i else []), stroke * s.k if stroke else None))
    return ops


def _where(xs, ys, g, far=9.0):
    """where a value on a grid is above 0, as an outline (straight through each cell it crosses); at the grid's rim it
    reaches `far` past it. None: nowhere"""
    if not (g > 0.0).any():
        return None
    G = np.full((g.shape[0] + 2, g.shape[1] + 2), -1e-6 * (1.0 + np.abs(g).max()))
    G[1:-1, 1:-1] = np.where(g == 0.0, -1e-9, g)
    X, Y = np.r_[xs[0] - far, xs, xs[-1] + far], np.r_[ys[0] - far, ys, ys[-1] + far]
    up = G > 0.0
    n = up[:-1, :-1].astype(int) + up[:-1, 1:] + up[1:, 1:] + up[1:, :-1]
    on = {}                                                            # each crossed side of a cell: the side the outline goes on to
    for j, i in zip(*np.nonzero((n > 0) & (n < 4))):
        P = ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))
        out, into = [], []
        for a, b in zip(P, P[1:] + P[:1]):
            if up[a] != up[b]:
                (out if up[a] else into).append((min(a, b), max(a, b)))
        for a, b in zip(out, into if len(out) == 1 or up[P[0]] else into[1:] + into[:1]):
            on[a] = b
    ops = []
    while on:
        first, at = next(iter(on)), None
        at, ring = first, []
        while at in on:
            (a, b), nxt = at, on.pop(at)
            k = G[a] / (G[a] - G[b])
            ring.append((X[a[1]] + (X[b[1]] - X[a[1]]) * k, Y[a[0]] + (Y[b[0]] - Y[a[0]]) * k))
            at = nxt
        if len(ring) > 2:
            ops += [('M', *ring[0])] + [('L', *q) for q in ring[1:]] + [('Z',)]
    return Shape(ops) if ops else None


def _paint(s, covers, ops, body=()):
    """a limb and all that grows out of it: what is behind it first, then the limb, then what is in front of it. body = the
    covers a copy behind which is painted already: a limb that comes over none of them is all there"""
    if body:
        b = s.all_balls()
        if not any(v.meets(b[:, :2], b[:, 3] / s.k) for v in body):
            return
    kids = _sorted(s.kids)
    if kids and s.own is None:
        s.own = _balls(s.c, np.linalg.inv(s.W))
        for k in kids:
            k.clear = not isinstance(k.form, Plate) and not k.kids and k.out([s.own], s)
    for k in kids:
        if not k.clear:
            _paint(k, covers, ops, body)
    ops += _plate_ops(s, covers) if isinstance(s.form, Plate) else _tube_ops(s, covers)
    for k in kids:
        _paint(k, covers + [s.own], ops, body)


class Anatomy:
    """an art's limbs and masses (see the module's text). view = a function of the pose that gives its turn.View (or pass
    one to `mass` / `grow` for a part that turns by itself, like a head); cover = the name of the art's shape a see-through plate
    in front of the body is kept inside (default: the outline of the masses themselves)"""

    def __init__(self, art, view, cover=None):
        self.art, self.view, self.cover = art, view, cover
        self.masses, self.limbs, self.flat = [], {}, None

    def mass(self, part, fn, view=None):
        """fn(pose) = [Egg, ...] drawn with this part (they move, lean and squash with it)"""
        self.masses.append((part, fn, view or self.view))

    def grow(self, name, part, fn, view=None):
        """fn(pose) = a Tube, a Plate or None (not there in this pose), placed in the space of this part. A limb that hangs
        on one part and stands on another takes fn(pose, to): to('body', (f, l, y)) = where that point of the body is now, in this
        part's own space (a hip rides on the body while its foot stays on the ground)"""
        self.limbs[name] = (part, fn if fn.__code__.co_argcount - len(fn.__defaults__ or ()) > 1 else lambda p, to, fn=fn: fn(p), view or self.view)

    def behind(self, names=None):
        """paint the limbs here, whole: before the body in the paint order (names = only some of them)"""
        self.art.live(lambda pose, W: self._ops(pose, W, False, names))

    def front(self, names=None):
        """paint here what of the limbs is nearer than the body: after the body and all that is drawn on it"""
        self.art.live(lambda pose, W: self._ops(pose, W, True, names))

    def over(self, name, depth, view=None):
        """name (for `clip=` in the art) the part of the picture where a FLAT DRAWING that stands depth(pose) toward the lens is nearer
        than the body: the art's own wing, painted once before the body and again after it with clip=name, goes in behind the
        body where the body is nearer, and never at once"""
        def region(pose, W):
            covers, _ = self.solve(pose, W)
            key = '@over_' + name
            if key not in W:
                P = np.concatenate([(c.C[:, :2] + s * np.sqrt(np.stack([np.linalg.inv(k)[[0, 1], [0, 1]] for k in c.K]))) @ np.linalg.inv(c.inv)[:2, :2].T
                                    + np.linalg.inv(c.inv)[:2, 2] for c in covers for s in (np.array((-1.4, -1.4)), np.array((1.4, 1.4)), np.array((-1.4, 1.4)), np.array((1.4, -1.4)))])
                x, y = (np.linspace(P[:, i].min(), P[:, i].max(), 34) for i in (0, 1))
                q = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
                g = float(depth(pose)) - np.max([c.near(q, np.zeros(len(q))) for c in covers], axis=0)
                W[key] = None if (g <= 0.0).all() else _where(x, y, g.reshape(34, 34), far=1e4)
            return W[key]
        self.art.where(name, region)

    def solve(self, pose, W):
        """the pose's covers and placed limbs (worked out once a frame)"""
        if '@anatomy' not in W:
            covers = [_eggs(fn(pose), v(pose), np.linalg.inv(W[part])) for part, fn, v in self.masses]
            seen = {}
            for n, (part, fn, v) in self.limbs.items():
                w = v(pose)

                def to(other, at, inv=np.linalg.inv(W[part]), M=_space(w)):
                    x, y, d = M @ np.asarray(at, float)
                    q = inv @ W[other] @ (x, y, 1.0)
                    return np.linalg.solve(M, (q[0], q[1], d))
                f = fn(pose, to)
                if f is not None:
                    seen[n] = _Seen(f, w, W[part], n)
            W['@anatomy'] = covers, seen
        return W['@anatomy']

    def _body(self, pose, W):
        """the outline see-through plates are kept inside"""
        if self.cover:
            return self.art._shape(self.art.names[self.cover], pose, W)
        if '@anatomy_body' not in W:
            from .turn import outline, together
            out = []
            for part, fn, v in self.masses:
                M = _space(v(pose))
                for e in fn(pose):
                    A = M @ np.diag(e.r)
                    out.append(outline([((M @ e.at)[:2], (A @ A.T)[:2, :2])], n=8).transformed(W[part]))
            W['@anatomy_body'] = together(out)
        return W['@anatomy_body']

    def _ops(self, pose, W, front, names=None):
        covers, seen = self.solve(pose, W)
        if front and not covers:
            return []
        ops = []
        for s in _sorted([s for n, s in seen.items() if names is None or n in names]):
            _paint(s, covers if front else [], ops, covers if front else ()) if self.flat is None else self._flat(s, covers if front else [], ops)
        done = []
        for sh, col, al, clips, stroke in ops:
            done.append((sh, col, al, [self._body(pose, W) if isinstance(c, str) else c for c in clips], stroke))
        return done

    def _flat(self, s, covers, ops):
        mine = []
        _paint(s, covers, mine, covers)
        col = self.flat[s.name]
        ops += [(sh, col, 1.0, clip, stroke) for sh, c, al, clip, stroke in mine if al > 0.6 or al == s.form.shapes[0][2]] if isinstance(s.form, Plate) else [(sh, col, 1.0, clip, stroke) for sh, c, al, clip, stroke in mine if al > 0.6]


# ------------------------------------------------------------------------------- limbs by name
def leg(hip, foot, upper, lower, bend, radii, colour, **kw):
    """a two-bone leg (or arm) from the hip to the foot, both (f, l, y): upper and lower = its lengths, bend = the way its
    knee points (f, l, y), radii = (hip, knee, foot). It is straight when the foot is out of reach. Keywords as for Tube"""
    from .puppet import ik3
    knee, end = ik3(np.asarray(hip, float), np.asarray(foot, float), upper, lower, np.asarray(bend, float))
    return Tube([hip, knee, end], radii, colour, **kw)


def toes(at, ahead, angles, length, r, colour, claw=None, y=None, **kw):
    """toes round a foot at (f, l, y): one at each of `angles` (degrees from the way the foot points; 180 = the toe behind)
    lying on the ground (y = the height of their tips), `ahead` = the way it points (degrees from f toward +l). claw = (colour,
    length, radius) at the end of each. Returns the list for a Tube's kids"""
    out = []
    for i, a in enumerate(angles):
        L = length[i] if hasattr(length, '__len__') else length
        w = math.radians(ahead + a)
        d = np.array([math.cos(w), math.sin(w), 0.0])
        tip = np.array([at[0], at[1], at[2] if y is None else y]) + d * L
        kids = []
        if claw:
            kids = [Tube([tip + (0, 0, 0.2 * r), tip + d * claw[1] + (0, 0, 0.45 * r)], (claw[2], claw[2] * 0.45), claw[0], curve=False)]
        mid = np.asarray(at, float) + d * L * 0.5 + (0, 0, 0.3 * ((at[2] if y is None else y) - at[2]))
        out.append(Tube([at, mid, tip], (r * 1.05, r, r * 0.92), colour, kids=kids, **kw))
    return out


def swing(limb, at, deg, axis='l'):
    """a limb and all that grows out of it turned about a point: axis 'l' nods it (a foot whose toes drop when it is
    lifted: + is tips down), 'y' steers it sideways, 'f' tips it over to its side"""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    R = {'l': [[c, 0, -s], [0, 1, 0], [s, 0, c]], 'y': [[c, -s, 0], [s, c, 0], [0, 0, 1]], 'f': [[1, 0, 0], [0, c, -s], [0, s, c]]}[axis]
    limb.P = (limb.P - at) @ np.array(R, float).T + at
    for k in limb.kids:
        swing(k, at, deg, axis)
    return limb


def gait(pairs, kind='walk'):
    """when each leg of `pairs` pairs steps, as phases 0..1: [(left, right), ...] from the front pair back. 'walk': the wave
    runs forward from the hind legs and the two sides are half a beat apart (one pair: left, right; two pairs: a dog's
    walk); 'trot': legs across from each other together (an insect's two threes, a dog's trot)"""
    out = []
    for i in range(pairs):
        a = (0.5 * (i % 2)) if kind == 'trot' or pairs > 2 else 0.25 * (pairs - 1 - i) * (1 if pairs == 2 else 0)
        out.append((a % 1.0, (a + 0.5) % 1.0))
    return out


def step(phase, stride, lift, ground=0.62):
    """a foot at a phase of its walk: (how far ahead of its middle, how high as y). On the ground for `ground` of the beat it
    goes back at the speed the body goes forward; then it swings ahead, lifted"""
    u = phase % 1.0
    if u < ground:
        return stride * (0.5 - u / ground), 0.0
    k = (u - ground) / (1.0 - ground)
    return stride * (smooth(k) - 0.5), -lift * math.sin(math.pi * k) ** 0.8


# ------------------------------------------------------------------------------- checks
def nearest(an, pose, W, xs, ys):
    """what is really nearest at each point of a grid of the picture: (label grid, how clearly): 0 = nothing, 1 = the body, 2.. = the
    limbs in the order they were grown; `how clearly` = how much nearer it is than the next one"""
    covers, seen = an.solve(pose, W)
    X, Y = np.meshgrid(xs, ys)
    q = np.stack([X.ravel(), Y.ravel()], axis=1)
    layers = []
    for group in [covers] + [[s] for s in seen.values()]:
        best = np.full(len(q), -np.inf)
        for g in group:
            if isinstance(g, _Cover):
                p = q @ g.inv[:2, :2].T + g.inv[:2, 2]
                u = p[:, None, :] - g.C[None, :, :2]
                Q = np.einsum('nki,kij,nkj->nk', u, g.K, u)
                D = g.C[None, :, 2] - np.einsum('nki,ki->nk', u, g.b) / g.c + np.sqrt(np.maximum(1.0 - Q, 0.0) / g.c)
                best = np.maximum(best, np.where(Q <= 1.0, D, -np.inf).max(axis=1))
            elif isinstance(g.form, Plate):
                from shapely import contains_xy
                from .drawn import geom
                T = np.array([*(g.W @ np.array([g.M[0], g.M[1], (0.0, 0.0, 1.0)]))[:2], (0.0, 0.0, 1.0)])
                if abs(np.linalg.det(T[:2, :2])) > 1e-4:               # edge on there is nothing of it to see
                    p = q @ np.linalg.inv(T)[:2, :2].T + np.linalg.inv(T)[:2, 2]
                    best = np.where(contains_xy(geom(g.form.shapes[0][0]), p[:, 0], p[:, 1]), np.c_[p, np.ones(len(p))] @ g.M[2], best)
            else:
                b = g.all_balls()
                b = b[:: 1 + len(b) // 60]
                r = b[:, 3].max()
                at = np.flatnonzero((q >= b[:, :2].min(axis=0) - r).all(axis=1) & (q <= b[:, :2].max(axis=0) + r).all(axis=1))
                h2 = (b[None, :, 3] ** 2) - ((q[at, None, :] - b[None, :, :2]) ** 2).sum(axis=2)
                best[at] = np.maximum(best[at], np.where(h2 >= 0, b[None, :, 2] + np.sqrt(np.maximum(h2, 0.0)) / g.k, -np.inf).max(axis=1, initial=-np.inf))
        layers.append(best)
    L = np.stack(layers)
    order = np.sort(L, axis=0)
    lab = np.where(np.isfinite(L.max(axis=0)), L.argmax(axis=0) + 1, 0)
    two = order[-2] if len(L) > 1 else np.full(len(q), -np.inf)
    clear = np.full(len(q), np.inf)
    np.subtract(order[-1], two, out=clear, where=np.isfinite(two))
    return lab.reshape(X.shape), clear.reshape(X.shape)


def wrong_layers(an, pose, box, size=200, sure=8.0, palette=None, as_one=()):
    """paint the animal in a pose with each limb in a flat colour of its own, and compare with what is really nearest: {limb:
    (painted though something is nearer, hidden though it is the nearest)}, areas in the drawing's own units, counted only
    where one thing is `sure` units nearer than the next. box = (x0, y0, x1, y1); as_one = groups of limbs that are not told apart
    (see-through wings one over the other); limbs with a rank are never told apart from each other"""
    import cairo
    from .rig import CairoCanvas
    x0, y0, x1, y1 = box
    k = size / max(x1 - x0, y1 - y0)
    w, h = int((x1 - x0) * k), int((y1 - y0) * k)
    names = list(an.limbs)
    an.flat = {n: (1.0, (i + 1) / (len(names) + 1.0), 0.0 if i % 2 else 1.0) for i, n in enumerate(names)}
    try:
        s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        c = cairo.Context(s)
        c.set_antialias(cairo.ANTIALIAS_NONE)
        cv = CairoCanvas(c, palette or {})
        an.art.draw(cv, pose, -x0 * k, -y0 * k, k)
        px = np.frombuffer(s.get_data(), np.uint8).reshape(h, w, 4)[:, :, 2::-1].astype(int)
    finally:
        flat, an.flat = an.flat, None
    W = an.art.solve(pose, -x0 * k, -y0 * k, k)
    lab, clear = nearest(an, pose, W, np.arange(w) + 0.5, np.arange(h) + 0.5)
    out = {}
    seen = an.solve(pose, W)[1]
    groups = [set(g) for g in as_one] + [{n for n in seen if seen[n].form.rank is not None}]
    order = [n for n in seen]
    for n in order:
        with_it = next((g for g in groups if n in g), {n})
        if n != min(with_it):
            continue
        mine = np.any([np.abs(px - np.round(np.array(flat[m]) * 255)).max(axis=2) <= 1 for m in with_it], axis=0)
        want = np.isin(lab, [order.index(m) + 2 for m in with_it if m in order])
        over = _solid(mine & ~want & (lab > 0) & (clear > sure))
        lost = _solid(want & ~mine & (clear > sure))
        out[n] = (over / k / k, lost / k / k)
    return out


def _solid(m):
    """how much of a mask is more than an edge (what is left after a one-pixel rim is taken off)"""
    e = m.copy()
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        e &= np.roll(np.roll(m, dy, 0), dx, 1)
    return int(e.sum())


def _random_animal(rng, legs, wings=0):
    """an animal of eggs and tubes for the self-test: any number of legs and wings on a long or a round body"""
    from .drawn import Art
    from .rig import ellipse
    long = rng.uniform(70, 170)
    eggs = [Egg((0, 0, -150), (long, rng.uniform(60, 100), rng.uniform(55, 80))), Egg((long * 0.9, 0, -200), rng.uniform(45, 60))]
    a = Art()
    a.part('root')
    a.part('body', 'root', pivot=(0, -150))
    an = Anatomy(a, lambda p: View(p['yaw']))
    an.mass('body', lambda p: eggs)
    for i in range(legs):
        f = long * (0.8 - 1.6 * (i // 2 + 0.5) / max((legs + 1) // 2, 1))
        sg = -1 if i % 2 else 1
        out, r = rng.uniform(60, 150), rng.uniform(7, 14)
        an.grow(f'leg{i}', 'body', lambda p, f=f, sg=sg, out=out, r=r: Tube(
            [(f, sg * 30, -140), (f * 1.2, sg * out, -130), (f * 1.3, sg * out * 1.1, 0)], (r * 1.4, r, r * 0.7), 'x',
            kids=toes((f * 1.3, sg * out * 1.1, 0), 0, (-35, 0, 35), 24, r * 0.5, 'x')))
    for i in range(wings):
        sg = -1 if i % 2 else 1
        sh = ellipse(0, -70, 26, 70)
        an.grow(f'wing{i}', 'body', lambda p, sg=sg, i=i: Plate((-10 - 30 * (i // 2), sg * 25, -205), (-0.3, sg * 0.7, -0.7), (1, 0.2 * sg, 0), [(sh, 'x', 1.0, None)]))
    an.behind()
    from .turn import outline, together

    def body(p):
        M = _space(View(p['yaw']))
        return together([outline([((M @ e.at)[:2], ((M @ np.diag(e.r)) @ (M @ np.diag(e.r)).T)[:2, :2])]) for e in eggs])
    a.add('body', body, 'body')
    an.front()
    return an


def check():
    """self-test: animals with 2 to 10 legs and up to 4 wings, seen from every side, are painted as what is really nearest,
    and no limb grows or shrinks at once as they turn"""
    rng, bad = np.random.default_rng(7), []
    pal = dict(body=(0.5, 0.5, 0.5, 1.0), x=(0.0, 0.0, 0.0, 1.0))
    for legs, wings in ((2, 2), (4, 0), (6, 4), (8, 0), (10, 2)):
        an = _random_animal(rng, legs, wings)
        for yaw in range(10, 360, 30):
            for n, (over, lost) in wrong_layers(an, dict(yaw=float(yaw), body=dict(rot=6.0)), (-330, -360, 330, 60), palette=pal).items():
                if max(over, lost) > 150.0:                         # a spot 12 units across, on an animal 500 long
                    bad.append(f'{legs} legs, {wings} wings, facing {yaw}: {n} is painted {over:.0f} over what is nearer, {lost:.0f} of it is hidden')
    return bad


if __name__ == '__main__':
    probs = check()
    print('\n'.join(probs) if probs else 'anatomy: every limb is painted where it is nearest, on any body, from every side')
    raise SystemExit(1 if probs else 0)
