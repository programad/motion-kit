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
  only what is nearer than the body's surface. Where a leg comes out through the surface, exactly the part of its width that
  is outside is painted, so nothing appears at once, whatever the turn.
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

FINE = 40              # places along a tube where it is compared with the body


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
        self.P, self.R = _along(P, R, FINE, curve)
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
        self.size = np.sqrt(np.sqrt(np.maximum(np.linalg.det(S[:, :2, :2]), 1e-12)))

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

    def widths(self, covers):
        """how much of its width is nearer than everything in covers, at each place along it: all of it, none, or the
        part that is out of a surface it goes through"""
        r = self.c[:, 3]
        if not covers:
            return r
        g = self.c[:, 2] - np.max([v.near(self.pic, r) for v in covers], axis=0)
        return np.where(g >= 0.0, r, r * np.sqrt(np.maximum(1.0 - (g / r) ** 2, 0.0)) * (g > -r))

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
    B = [s.all_balls()[::2] for s in seen]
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


def _runs(c, w):
    """the balls of a tube as far as they are seen: [[(x, y, r), ...]] one list a stretch, few balls where nothing changes"""
    runs, cur = [], []
    full = np.abs(w - c[:, 3]) < 1e-9
    for i in range(len(c)):
        if w[i] > 0.35:
            plain = 0 < i < len(c) - 1 and full[i] and full[i - 1] and full[i + 1] and i % 3
            if not plain:
                cur.append((c[i, 0], c[i, 1], w[i]))
        elif cur:
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    return runs


def _tube_ops(s, covers):
    f, c, w = s.form, s.c, s.widths(covers)
    ops = []
    for run in _runs(c, w):
        body = hull(run)
        if f.cast and covers:
            col, al, far = f.cast
            ops.append((hull([(x, y + 0.5 * far, r + far) for x, y, r in run]).transformed(s.W), col, al, 'body', None))
        if f.under:
            whole = body.transformed(s.W)
            ops.append((whole, f.under[0], f.alpha, None, None))
            k = f.under[1]
            ops.append((hull([(x - 0.35 * k * r, y - 0.7 * k * r, r) for x, y, r in run]).transformed(s.W), f.colour, f.alpha, whole, None))
        else:
            whole = body.transformed(s.W)
            ops.append((whole, f.colour, f.alpha, None, None))
        n = len(c) - 1
        for a, b, col in f.bands:
            i, j = int(round(a * n)), int(round(b * n))
            for r2 in _runs(c[i:j + 1], w[i:j + 1]):
                ops.append((hull(r2).transformed(s.W), col, f.alpha, whole, None))
        if f.gloss and len(run) > 1:
            ops.append((hull([(x - 0.3 * r, y - 0.42 * r, max(0.16 * r, 0.6)) for x, y, r in run[len(run) // 6: max(len(run) * 4 // 5, len(run) // 6 + 1)]]).transformed(s.W),
                        f.gloss[0], f.gloss[1], whole, None))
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
    """where a value on a grid is above 0, as an outline (cut straight through each cell where it crosses); the grid's
    outer cells reach `far` past it"""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    from .puppet import to_shape
    cells = []
    if (g > 0.0).all():
        return Shape([('M', xs[0] - far, ys[0] - far), ('L', xs[-1] + far, ys[0] - far), ('L', xs[-1] + far, ys[-1] + far), ('L', xs[0] - far, ys[-1] + far), ('Z',)])
    grow = [xs[0] - far, *xs[1:-1], xs[-1] + far], [ys[0] - far, *ys[1:-1], ys[-1] + far]
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            P = [(grow[0][i], grow[1][j], g[j, i]), (grow[0][i + 1], grow[1][j], g[j, i + 1]),
                 (grow[0][i + 1], grow[1][j + 1], g[j + 1, i + 1]), (grow[0][i], grow[1][j + 1], g[j + 1, i])]
            out = []
            for (x0, y0, a), (x1, y1, b) in zip(P, P[1:] + P[:1]):
                if a > 0:
                    out.append((x0, y0))
                if (a > 0) != (b > 0):
                    k = a / (a - b)
                    out.append((x0 + (x1 - x0) * k, y0 + (y1 - y0) * k))
            if len(out) > 2:
                cells.append(Polygon(out).buffer(0.02))
    return to_shape(unary_union(cells)) if cells else None


def _paint(s, covers, ops):
    """a limb and all that grows out of it: what is behind it first, then the limb, then what is in front of it"""
    kids = _sorted(s.kids)
    if kids:
        for k in kids:
            _paint(k, covers, ops)
    ops += _plate_ops(s, covers) if isinstance(s.form, Plate) else _tube_ops(s, covers)
    if kids:
        own = covers + [_balls(s.c, np.linalg.inv(s.W))]
        for k in kids:
            _paint(k, own, ops)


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
            _paint(s, covers if front else [], ops) if self.flat is None else self._flat(s, covers if front else [], ops)
        done = []
        for sh, col, al, clip, stroke in ops:
            clips = [] if clip is None else clip if isinstance(clip, list) else [clip]
            done.append((sh, col, al, [self._body(pose, W) if isinstance(c, str) else c for c in clips], stroke))
        return done

    def _flat(self, s, covers, ops):
        mine = []
        _paint(s, covers, mine)
        col = self.flat[s.name]
        ops += [(sh, col, 1.0, clip, stroke) for sh, c, al, clip, stroke in mine if al > 0.6 and not (isinstance(clip, str) and clip == 'body')]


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
                b = g.all_balls()[::3]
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


def wrong_layers(an, pose, box, size=200, sure=8.0, body=None, palette=None):
    """paint the animal in a pose with each limb in a flat colour of its own, and compare with what is really nearest: {limb:
    (painted though something is nearer, hidden though it is the nearest)}, areas in the drawing's own units, counted only
    where one thing is `sure` units nearer than the next. box = (x0, y0, x1, y1); body = a function that paints the body (default: the
    whole art is drawn with `palette`)"""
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
    for i, n in enumerate(names):
        mine = np.abs(px - np.round(np.array(flat[n]) * 255)).max(axis=2) <= 1
        want = lab == i + 2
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
