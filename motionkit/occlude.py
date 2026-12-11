"""Who hides whom, from 3D geometry: the draw order of pieces (a person's legs, torso, head, arms; a desk top, a
chair's seat, a monitor) decided by casting a ray from points on each piece toward the lens and seeing which other
piece it passes through. The camera is orthographic, so the ray is the same direction everywhere.

    pieces = [Piece('legs', vols, pts), Piece('seat-sides', vols, pts), ...]
    order, need, cycles = solve(pieces, V, depth, fixed=[('torso', 'head')])

A Piece has volumes (boxes, capsules, elliptic slabs) that can hide things, and sample points on its seen surface
that can be hidden. `need` holds (a, b, n): b must be drawn after a, because b hides n points of a.
`passes(pieces, ...)` finds a piece's points deep inside another's volume (a chair back through a back).
Points are (f, s, y) in the person's frame, as workdesk and figure use; V points toward the lens.
"""
import math


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def _norm(a):
    n = math.sqrt(_dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _inv3(c0, c1, c2):
    """inverse of the 3x3 matrix with columns c0, c1, c2, as rows"""
    r0, r1, r2 = _cross(c1, c2), _cross(c2, c0), _cross(c0, c1)
    det = _dot(c0, r0)
    if abs(det) < 1e-12:
        return None
    return (tuple(v / det for v in r0), tuple(v / det for v in r1), tuple(v / det for v in r2))


class Box:
    """a box (parallelepiped): corner o and three edge vectors a, b, c (any orientation)"""

    def __init__(self, o, a, b, c):
        self.o, self.e = o, (a, b, c)
        self.inv = _inv3(a, b, c)
        self.len = tuple(math.sqrt(_dot(v, v)) for v in (a, b, c))
        self.c = _add(_add(_add(o, a, 0.5), b, 0.5), c, 0.5)
        self.r = 0.5 * math.sqrt(sum(_dot(v, v) for v in (a, b, c))) + 1e-6

    def local(self, p):
        """p in the box's own unit coordinates (0..1 inside)"""
        d = _sub(p, self.o)
        return tuple(_dot(r, d) for r in self.inv)

    def inside(self, p):
        """how deep p is inside (head units; <= 0 outside)"""
        u = self.local(p)
        return min(min(u[i], 1 - u[i]) * self.len[i] for i in range(3))

    def hit(self, p, V, tmin=1e-4):
        """True when the ray p + tV (t > tmin) passes through the box"""
        u = self.local(p)
        d = tuple(_dot(r, V) for r in self.inv)
        t0, t1 = tmin, 1e9
        for i in range(3):
            if abs(d[i]) < 1e-12:
                if u[i] < 0 or u[i] > 1:
                    return False
                continue
            a, b = (0 - u[i]) / d[i], (1 - u[i]) / d[i]
            if a > b:
                a, b = b, a
            t0, t1 = max(t0, a), min(t1, b)
            if t0 > t1:
                return False
        return True

    def points(self, V, n=3, out=1e-3, keep=None):
        """sample points on the faces the lens sees (an n x n grid, inset), nudged out of the box; keep(normal) can
        pick the faces"""
        pts = []
        a, b, c = self.e
        for ax, (e1, e2, e3) in enumerate(((a, b, c), (b, c, a), (c, a, b))):
            nrm = _norm(_cross(e1, e2)) if True else None
            # the face's outward normal: away from the box's middle
            for side in (0.0, 1.0):
                base = _add(self.o, e3, side)
                fc = _add(_add(base, e1, 0.5), e2, 0.5)
                nn = nrm if _dot(nrm, _sub(fc, self.c)) > 0 else (-nrm[0], -nrm[1], -nrm[2])
                if _dot(nn, V) <= 0.05 or (keep is not None and not keep(nn)):
                    continue
                for i in range(n):
                    for j in range(n):
                        u, v = (i + 0.5) / n, (j + 0.5) / n
                        q = _add(_add(base, e1, 0.1 + 0.8 * u), e2, 0.1 + 0.8 * v)
                        pts.append(_add(q, nn, out))
        return pts


def box(f0, f1, s0, s1, y0, y1, rot=0.0, pivot=(0.0, 0.0)):
    """an upright box in the person's frame, turned by rot (radians) about a vertical axis through pivot (f, s)"""
    c, s_ = math.cos(rot), math.sin(rot)
    T = lambda q: (pivot[0] + (q[0] - pivot[0]) * c - (q[1] - pivot[1]) * s_,
                   pivot[1] + (q[0] - pivot[0]) * s_ + (q[1] - pivot[1]) * c, q[2])
    o = T((f0, s0, y0))
    return Box(o, _sub(T((f1, s0, y0)), o), _sub(T((f0, s1, y0)), o), _sub(T((f0, s0, y1)), o))


class Capsule:
    """a capsule (a limb): the segment a-b thickened by radius r"""

    def __init__(self, a, b, r):
        self.a, self.b, self.r = a, b, r
        self.c = _add(a, _sub(b, a), 0.5)
        self.R = math.sqrt(_dot(_sub(b, a), _sub(b, a))) / 2 + r

    def _dist(self, p):
        ab = _sub(self.b, self.a)
        L = _dot(ab, ab)
        t = 0.0 if L < 1e-12 else max(0.0, min(1.0, _dot(_sub(p, self.a), ab) / L))
        q = _add(self.a, ab, t)
        return math.sqrt(_dot(_sub(p, q), _sub(p, q)))

    def inside(self, p):
        """how deep p is inside (<= 0 outside)"""
        return self.r - self._dist(p)

    def hit(self, p, V, tmin=1e-4):
        """True when the ray p + tV passes within r of the segment"""
        # closest approach between the ray and the segment
        u, v, w = V, _sub(self.b, self.a), _sub(p, self.a)
        a, b, c, d, e = _dot(u, u), _dot(u, v), _dot(v, v), _dot(u, w), _dot(v, w)
        den = a * c - b * b
        best = 1e9
        cands = []
        if den > 1e-12:
            t = (b * e - c * d) / den
            s = (a * e - b * d) / den
            cands.append((t, s))
        for s in (0.0, 1.0):
            cands.append(((-d + b * s) / a, s))
        if c > 1e-12:
            cands.append((tmin, max(0.0, min(1.0, (e + b * tmin) / c))))
        for t, s in cands:
            t, s = max(tmin, t), max(0.0, min(1.0, s))
            q = _add(p, u, t)
            r = _add(self.a, v, s)
            best = min(best, math.sqrt(_dot(_sub(q, r), _sub(q, r))))
        return best < self.r

    def points(self, V, n=5, out=1e-3):
        """points on the capsule's seen outline and middle: along the bone, the near surface and both sides"""
        ab = _sub(self.b, self.a)
        side = _cross(ab, V)
        if _dot(side, side) < 1e-10:
            side = _cross((0.0, 0.0, 1.0), V)
        side = _norm(side)
        pts = []
        for i in range(n):
            q = _add(self.a, ab, i / (n - 1))
            pts.append(_add(q, V, self.r + out))
            pts.append(_add(_add(q, side, self.r * 0.9), V, self.r * 0.35 + out))
            pts.append(_add(_add(q, side, -self.r * 0.9), V, self.r * 0.35 + out))
        return pts


class Slab:
    """an elliptic slab (a slice of a torso): centre (f, s) = c, half depth a (along f), half width b (along s),
    between heights y0 and y1 (y0 < y1, y down)"""

    def __init__(self, c, a, b, y0, y1):
        self.cf, self.cs, self.a, self.b, self.y0, self.y1 = c[0], c[1], a, b, y0, y1
        self.c = (c[0], c[1], (y0 + y1) / 2)
        self.R = math.sqrt(max(a, b) ** 2 + ((y1 - y0) / 2) ** 2)

    def inside(self, p):
        """how deep p is inside (approximate; <= 0 outside)"""
        q = math.hypot((p[0] - self.cf) / self.a, (p[1] - self.cs) / self.b)
        dh = (1 - q) * min(self.a, self.b)
        dv = min(p[2] - self.y0, self.y1 - p[2])
        return min(dh, dv)

    def hit(self, p, V, tmin=1e-4):
        """True when the ray p + tV passes through the slab"""
        px, py = (p[0] - self.cf) / self.a, (p[1] - self.cs) / self.b
        vx, vy = V[0] / self.a, V[1] / self.b
        A, Bq, Cq = vx * vx + vy * vy, 2 * (px * vx + py * vy), px * px + py * py - 1
        # the t range inside the ellipse
        if A < 1e-12:
            if Cq > 0:
                return False
            t0, t1 = -1e9, 1e9
        else:
            disc = Bq * Bq - 4 * A * Cq
            if disc < 0:
                return False
            sq = math.sqrt(disc)
            t0, t1 = (-Bq - sq) / (2 * A), (-Bq + sq) / (2 * A)
        # and inside the height range
        if abs(V[2]) < 1e-12:
            if not self.y0 <= p[2] <= self.y1:
                return False
            h0, h1 = -1e9, 1e9
        else:
            h0, h1 = (self.y0 - p[2]) / V[2], (self.y1 - p[2]) / V[2]
            if h0 > h1:
                h0, h1 = h1, h0
        lo, hi = max(t0, h0, tmin), min(t1, h1)
        return lo < hi

    def points(self, V, n=5, out=1e-3):
        """points round the slab's seen side, at two heights"""
        pts = []
        vh = math.atan2(V[1] * self.a, V[0] * self.b)        # the ellipse's parameter facing the lens
        for y in (self.y0 + (self.y1 - self.y0) * 0.25, self.y0 + (self.y1 - self.y0) * 0.75):
            for i in range(n):
                t = vh + (i / (n - 1) - 0.5) * math.pi * 0.95
                q = (self.cf + self.a * math.cos(t), self.cs + self.b * math.sin(t), y)
                nrm = _norm((math.cos(t) / self.a, math.sin(t) / self.b, 0.0))
                pts.append(_add(_add(q, nrm, out), V, out))
        return pts


class Piece:
    """a drawable piece: its name, its volumes (what it can hide with), its sample points (where it can be hidden)
    and its depth (for ties)"""

    def __init__(self, name, vols, V, depth, pts=None, n=3):
        self.name, self.vols, self.depth = name, vols, depth
        self.pts = pts if pts is not None else [p for v in vols for p in v.points(V, n) if True]


def _hides(vol, p, V):
    # a quick reject: the ray from p misses the volume's bounding sphere
    c = getattr(vol, 'c', None)
    R = getattr(vol, 'R', None) or getattr(vol, 'r', None)
    if c is not None and R is not None:
        w = _sub(c, p)
        t = _dot(w, V)
        if t < -R:
            return False
        d2 = _dot(w, w) - t * t
        if d2 > R * R:
            return False
    return vol.hit(p, V)


def needs(pieces, V, skip=(), margin=0.02):
    """(a, b, n): b hides n sample points of a, so b goes after a. Points inside one of b's volumes are not
    counted (they touch or pass through it: see passes())."""
    out = []
    skip = set(skip) | {(b, a) for a, b in skip}
    for a in pieces:
        for b in pieces:
            if a is b or (a.name, b.name) in skip:
                continue
            n = 0
            for p in a.pts:
                if any(v.inside(p) > -margin * 0.25 for v in b.vols):
                    continue
                if any(_hides(v, p, V) for v in b.vols):
                    n += 1
            if n:
                out.append((a.name, b.name, n))
    return out


def passes(pieces, pairs, margin=0.05):
    """for each (a, b) in pairs: how far a's sample points go inside b's volumes (the deepest, head units), when
    deeper than margin: a thing passing through another"""
    by = {p.name: p for p in pieces}
    out = []
    for a, b in pairs:
        if a not in by or b not in by:
            continue
        deep = 0.0
        for v in by[a].vols:
            for p in [v.c] + by[a].pts:
                for w in by[b].vols:
                    deep = max(deep, w.inside(p))
        if deep > margin:
            out.append((a, b, deep))
    return out


def solve(pieces, need, fixed=()):
    """a draw order where every b comes after its a (need and fixed), ties broken by depth (far first). A cycle is
    broken at its weakest constraint; returns (order, broken)"""
    names = [p.name for p in pieces]
    depth = {p.name: p.depth for p in pieces}
    w = {}
    for a, b, n in need:
        w[(a, b)] = w.get((a, b), 0) + n
    for a, b in fixed:
        w[(a, b)] = 1e9
    # mutual constraints: keep the stronger one
    broken = []
    for (a, b) in list(w):
        if (b, a) in w and (a, b) in w:
            if w[(a, b)] >= w[(b, a)]:
                broken.append((b, a, w.pop((b, a))))
            else:
                broken.append((a, b, w.pop((a, b))))
    while True:
        indeg = {n: 0 for n in names}
        for (a, b) in w:
            if a in indeg and b in indeg:
                indeg[b] += 1
        order, left = [], set(names)
        while True:
            ready = [n for n in left if indeg[n] == 0]
            if not ready:
                break
            n = min(ready, key=lambda x: (depth[x], x))
            order.append(n)
            left.discard(n)
            for (a, b) in w:
                if a == n and b in left:
                    indeg[b] -= 1
        if not left:
            return order, broken
        # a cycle: drop the weakest constraint among what is left
        cand = [(v, k) for k, v in w.items() if k[0] in left and k[1] in left and v < 1e9]
        if not cand:
            return order + sorted(left, key=lambda x: depth[x]), broken
        v, k = min(cand)
        broken.append((k[0], k[1], v))
        del w[k]


def violations(order, need, fixed=()):
    """the constraints a draw order breaks: (a, b, n) where b hides a but is drawn under it"""
    pos = {n: i for i, n in enumerate(order)}
    bad = []
    for a, b, n in list(need) + [(a, b, 0) for a, b in fixed]:
        if a in pos and b in pos and pos[b] < pos[a]:
            bad.append((a, b, n))
    return bad
