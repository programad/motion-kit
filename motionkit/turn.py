"""Turn: forms that have a place in space, redrawn as flat outlines for every direction an animal faces.

A one-view drawing turns by sliding and squashing, and that breaks on anything long or flat: a bee seen from the
front has her abdomen BEHIND her, a snail's house from the front is a narrow dome with its coil on the side. Here
such a form is a few numbers in the animal's own space, and its outline is worked out for the direction it faces;
colours, marks and faces are still drawn by hand on top (`drawn.Art` takes a function of the pose as a shape).

    v = View(yaw)                          # 0 faces the lens, 90 faces screen right, 180 shows its back
    x, y, d = v.at(f, l, y)                # a point f ahead, l to the side (screen right when it faces us), y as drawn
    body = outline([v.ring((f, y), (tf, ty), r), ...])      # round a chain of rings and balls: exact, all curves
    art.add('abdomen', lambda pose: outline(...), 'bee_f')
    art.add('head2', head, 'fur', clip='front')             # the head again, only where it really is in front:
    front = lambda pose: nearer(thorax, head)               # ... a clip that grows from nothing as the animal turns

Nothing here sorts layers. What is in front of what changes little by little: `nearer` gives the part of the picture
where one ball's surface is closer to the lens than another's, and its edge slides across as the animal turns, so a
second copy of a layer clipped by it never pops.
"""
import bisect
import math

import numpy as np

from .rig import Shape, smooth, smooth_open

EVERYWHERE = Shape([('M', -3000.0, -3000.0), ('L', 3000.0, -3000.0), ('L', 3000.0, 3000.0), ('L', -3000.0, 3000.0), ('Z',)])      # a clip that cuts nothing
TILT = 0.10            # how far down the picture a point comes for each unit it stands nearer (the lens looks down a little)


def ramp(x, a, b):
    """0 at a, 1 at b, eased between (a may be the larger)"""
    return smooth((x - a) / (b - a))


def wrap(deg):
    """an angle brought into -180..180"""
    return (deg + 180.0) % 360.0 - 180.0


def keyed(table, x):
    """a value read from a turn's keys [(angle, value), ...] with a curve through them that never overshoots a key
    (the way a Live2D parameter is keyed at a few angles)"""
    xs = [k[0] for k in table]
    if x <= xs[0]:
        return table[0][1]
    if x >= xs[-1]:
        return table[-1][1]
    i = bisect.bisect_right(xs, x) - 1

    def slope(j):
        if j <= 0 or j >= len(table) - 1:
            return 0.0
        a = (table[j][1] - table[j - 1][1]) / (xs[j] - xs[j - 1])
        b = (table[j + 1][1] - table[j][1]) / (xs[j + 1] - xs[j])
        return 0.0 if a * b <= 0 else 2.0 * a * b / (a + b)
    h = xs[i + 1] - xs[i]
    u = (x - xs[i]) / h
    p, q = table[i][1], table[i + 1][1]
    return (p * (1 + 2 * u) * (1 - u) ** 2 + slope(i) * h * u * (1 - u) ** 2 + q * u * u * (3 - 2 * u) + slope(i + 1) * h * u * u * (u - 1))


class View:
    """the direction an animal faces: turns points of its own space (f ahead, l to the side, y as drawn, up is
    negative) into the picture. l points to screen right when it faces the lens."""

    def __init__(self, yaw, tilt=TILT):
        self.yaw, self.tilt = yaw, tilt
        self.s, self.c = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))

    def depth(self, f, l=0.0):
        """how far toward the lens a point stands"""
        return f * self.c - l * self.s

    def at(self, f, l=0.0, y=0.0):
        """a point in the picture: (x, y, depth)"""
        d = f * self.c - l * self.s
        return f * self.s + l * self.c, y + self.tilt * d, d

    def pts(self, P):
        """many points (f, l, y) at once: (n, 2) places and (n,) depths"""
        P = np.asarray(P, float).reshape(-1, 3)
        d = P[:, 0] * self.c - P[:, 1] * self.s
        return np.c_[P[:, 0] * self.s + P[:, 1] * self.c, P[:, 2] + self.tilt * d], d

    def ring(self, at, along, r):
        """a hoop of radius r round an axis in the animal's middle plane, for `outline`: at = (f, y) its middle, along =
        (f, y) the way the axis runs. Edge on it is a line, end on a circle."""
        L = math.hypot(*along) or 1.0
        n = np.array([along[0] / L * self.s, along[1] / L])
        x, y, _ = self.at(at[0], 0.0, at[1])
        return (x, y), r * r * (np.eye(2) - np.outer(n, n))

    def ball(self, f, l, y, r, ry=None):
        """a ball for `outline`"""
        x, y, _ = self.at(f, l, y)
        return (x, y), np.diag([r * r, (ry or r) ** 2])

    def slab(self, f, y, half_f, half_l, half_y, l=0.0):
        """an egg-shaped slice for `outline`: half_f long, half_l wide, half_y high (half_l = 0: a disc that stands
        upright along the animal's middle, a slice of a snail's house), l to the side of the middle"""
        x, y, _ = self.at(f, l, y)
        return (x, y), np.diag([(half_f * self.s) ** 2 + (half_l * self.c) ** 2, half_y ** 2])


def _root2(S):
    """the matrix that makes the ellipse with spread S out of a unit circle"""
    w, V = np.linalg.eigh(S)
    return V * np.sqrt(np.maximum(w, 1e-6))


def outline(rounds, n=12, grow=0.0):
    """ONE closed outline round a set of ellipses (View.ring / ball / slab), as tight as a rubber band: exact arcs of
    the ellipses and straight runs between them, all as curves, so it moves smoothly as the forms do. grow = pixels
    added all round."""
    C = np.array([r[0] for r in rounds], float)
    A = np.array([_root2(np.asarray(r[1], float)) for r in rounds])

    def best(phi):
        u = np.array([math.cos(phi), math.sin(phi)])
        w = np.einsum('mji,j->mi', A, u)
        return int(np.argmax(C @ u + np.sqrt((w * w).sum(axis=1))))

    def point(i, phi):
        u = np.array([math.cos(phi), math.sin(phi)])
        w = A[i].T @ u
        w = w / max(float(np.linalg.norm(w)), 1e-9)
        return C[i] + A[i] @ w + grow * u, w

    def arc(i, a, b):
        (p, wa), (q, wb) = point(i, a), point(i, b)
        dp = math.atan2(wa[0] * wb[1] - wa[1] * wb[0], float(wa @ wb))
        k = 4.0 / 3.0 * math.tan(dp / 4.0)
        ta, tb = A[i] @ np.array([-wa[1], wa[0]]), A[i] @ np.array([-wb[1], wb[0]])
        g = grow * 4.0 / 3.0 * math.tan((b - a) / 4.0)
        return ('C', *(p + ta * k + g * np.array([-math.sin(a), math.cos(a)])), *(q - tb * k - g * np.array([-math.sin(b), math.cos(b)])), *q)
    out, runs = [], []                                               # runs: [who, from, to] along one ellipse, or [None, from, to, who to who]

    def run(a, i, b, j):
        if i == j:
            if runs and runs[-1][0] == i and b - runs[-1][1] < math.tau / 7.9:      # one long arc, not the pieces the search left
                runs[-1][2] = b
            else:
                runs.append([i, a, b])
        elif b - a < 1e-3:
            runs.append([None, a, b, i, j])
        else:
            m = (a + b) / 2.0
            k = best(m)
            run(a, i, m, k)
            run(m, k, b, j)
    phis = [math.tau * k / n for k in range(n + 1)]
    who = [best(p) for p in phis[:-1]]
    who.append(who[0])
    out.append(('M', *point(who[0], 0.0)[0]))
    for a, b, i, j in zip(phis, phis[1:], who, who[1:]):
        run(a, i, b, j)
    for r in runs:
        if r[0] is None:                                              # the straight run from one ellipse to the next
            p, q = point(r[3], r[1])[0], point(r[4], r[2])[0]
            out.append(('C', *(p + (q - p) / 3.0), *(q - (q - p) / 3.0), *q))
        else:
            out.append(arc(*r))
    keep = [out[0]]                                                   # runs of no length say nothing
    for c in out[1:]:
        if math.hypot(c[5] - keep[-1][-2], c[6] - keep[-1][-1]) > 0.02:
            keep.append(c)
    return Shape(keep + [('Z',)])


def outside(shape, m=2000.0):
    """everything outside a closed outline, as a clip or a fill (a frame with the outline as its hole): what a form's
    own shade is, cut by the same form moved toward the light"""
    x0, y0 = shape.pts.min(axis=0) - m
    x1, y1 = shape.pts.max(axis=0) + m
    box = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]                    # the other way round than the outline
    if _area(shape) < 0:
        box = box[::-1]
    return Shape([('M', *box[0])] + [('L', *q) for q in box[1:]] + [('Z',)] + shape.cmds())


def _area(shape):
    """twice the signed area inside an outline's own points: its sign is the way it is wound"""
    P = shape.pts
    return float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))


def together(shapes):
    """several closed outlines (each one run of lines and curves; None is left out) as one clip or fill: inside any of
    them. All are wound the same way, so where two lie over each other they add up and do not cut a hole"""
    cm = []
    for s in shapes:
        if s is None:
            continue
        c = s.cmds()
        if _area(s) < 0:
            ends = [k[-2:] for k in c if k[0] != 'Z']
            back = [('M', *ends[-1])]
            for k, p in zip(reversed([k for k in c[1:] if k[0] != 'Z']), reversed(ends[:-1])):
                back.append(('C', k[3], k[4], k[1], k[2], *p) if k[0] == 'C' else ('L', *p))
            c = back + [('Z',)]
        cm += c
    return Shape(cm) if cm else None


def nearer(a, b, rows=11, far=3000.0):
    """where ball b is nearer to the lens than ball a (each (x, y, depth, radius)): a clip for a second copy of b's
    drawing, painted after a's. None while b is behind everywhere, everything once it is in front everywhere; between
    the two its edge is where the two surfaces meet, and slides across as the balls turn round each other."""
    ax, ay, ad, ar = a
    bx, by, bd, br = b
    L = math.hypot(bx - ax, by - ay)
    mx, my = ((bx - ax) / L, (by - ay) / L) if L > 1e-6 else (0.0, 1.0)      # from a to b in the picture: b shows on this side
    y0, y1 = max(-ar, -br), min(ar, br)                               # rows along it, (u along, w across), a at 0 and b at L
    edge, some, whole = [], False, True
    for k in range(rows):
        w = y0 + (y1 - y0) * (k + 0.5) / rows
        ha, hb = math.sqrt(max(ar * ar - w * w, 0.0)), math.sqrt(max(br * br - w * w, 0.0))
        lo, hi = max(-ha, L - hb), min(ha, L + hb)
        if hi - lo < 1e-6:
            continue
        us = np.linspace(lo, hi, 60)
        front = (bd + np.sqrt(np.maximum(hb * hb - (us - L) ** 2, 0.0))) - (ad + np.sqrt(np.maximum(ha * ha - us ** 2, 0.0)))
        i = len(us)
        while i > 0 and front[i - 1] > 0.0:                           # from the outer side of b inward
            i -= 1
        if i == len(us):
            u = us[-1]
        elif i == 0:
            u = us[0]
        else:
            u = us[i - 1] + (us[i] - us[i - 1]) * (-front[i - 1]) / max(front[i] - front[i - 1], 1e-9)
        some, whole = some or i < len(us), whole and i == 0
        edge.append((u, w))
    if not some or len(edge) < 2:
        return None
    if whole:
        return EVERYWHERE
    line = smooth_open([(edge[0][0], edge[0][1] - 40.0)] + edge + [(edge[-1][0], edge[-1][1] + 40.0)]).cmds()
    s = Shape([('M', far, -far), ('L', edge[0][0], -far), ('L', *line[0][1:])] + line[1:] + [('L', edge[-1][0], far), ('L', far, far), ('Z',)])
    return s.with_pts(s.pts @ np.array([[mx, my], [-my, mx]]) + np.array([ax, ay]))


def seen_line(view, P, N, least=0.0, off=(0.0, 0.0)):
    """a line drawn on a form, as an open path: its points P (f, l, y), and N the way the form faces at each. Only the
    runs that face the lens are drawn (cut where they go over the edge); None when all of it is away. `least` = how
    squarely it must face us."""
    P, N = np.asarray(P, float).reshape(-1, 3), np.asarray(N, float).reshape(-1, 3)
    q, _ = view.pts(P)
    q = q + np.asarray(off, float)
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
    face = N[:, 0] * view.c - N[:, 1] * view.s - view.tilt * N[:, 2] - least
    cmds, cur = [], []

    def close():
        if len(cur) > 1:
            cmds.extend(smooth_open(cur).cmds())
        cur.clear()
    for i in range(len(q)):
        if i and (face[i] > 0) != (face[i - 1] > 0):
            k = face[i - 1] / (face[i - 1] - face[i])
            cut = tuple(q[i - 1] + (q[i] - q[i - 1]) * k)
            cur.append(cut)
            if face[i] <= 0:
                close()
        if face[i] > 0:
            cur.append(tuple(q[i]))
    close()
    return Shape(cmds) if cmds else None


def spot(view, p, n, rx, ry, turn=0.0, least=0.0):
    """a round mark lying on a form at p (f, l, y) where the form faces n: an ellipse that thins as it nears the edge
    and is None behind it. rx across, ry along; turn in degrees."""
    n = np.asarray(n, float) / max(float(np.linalg.norm(n)), 1e-9)
    face = n[0] * view.c - n[1] * view.s - view.tilt * n[2]
    if face <= least:
        return None
    x, y, _ = view.at(*p)
    m = np.array([n[0] * view.s + n[1] * view.c, n[2]])               # the way it leans away in the picture
    r = np.array([[math.cos(math.radians(turn)), -math.sin(math.radians(turn))], [math.sin(math.radians(turn)), math.cos(math.radians(turn))]])
    S = (r * np.array([rx * rx, ry * ry])) @ r.T
    L = float(np.linalg.norm(m))
    if L > 1e-6:
        u = m / L
        T = np.eye(2) - (1.0 - max(face, 0.0)) * np.outer(u, u)        # flattened along the way it leans
        S = T @ S @ T.T
    return outline([((x, y), S)], n=4)


def plate(shape, at, up, across):
    """a flat drawing (a wing, a leaf) standing in space: its own x runs along `across` and its own -y along `up`
    (both (x, y) vectors in the picture for one unit of the drawing), from the point `at`"""
    M = np.array([[across[0], -up[0]], [across[1], -up[1]]], float)
    return shape.with_pts(shape.pts @ M.T + np.asarray(at, float))


def slows(fn, t, dt=1 / 60):
    """how fast fn(t) changes, per second (a turn that parts trail behind)"""
    return (fn(t + dt) - fn(t - dt)) / (2.0 * dt)


def check():
    """self-test: the outline is the true hull and moves smoothly, the nearer clip opens from nothing to all, marks and
    lines leave at the edge, keys are met and not overshot"""
    from shapely.geometry import Point
    from .drawn import geom
    bad = []
    v = View(70.0)
    rings = [v.ring((-40.0 * k, -100.0), (-1.0, 0.2), r) for k, r in enumerate((60.0, 80.0, 70.0, 30.0))]
    g = geom(outline(rings), 12)
    true = None
    for (x, y), S in rings:
        w, V = np.linalg.eigh(S)
        a = np.linspace(0, math.tau, 90)
        P = (V * np.sqrt(np.maximum(w, 0))) @ np.array([np.cos(a), np.sin(a)])
        for px, py in zip(P[0] + x, P[1] + y):
            true = Point(px, py) if true is None else true.union(Point(px, py))
    true = true.convex_hull
    if g.symmetric_difference(true).area > 0.01 * true.area:
        bad.append(f'outline is not the hull of its rings ({g.symmetric_difference(true).area / true.area:.3f} of its area off)')
    last, step = None, 0.0
    for i in range(0, 1800):
        w = View(i / 10.0)
        gi = outline([w.ring((-40.0 * k, -100.0), (-1.0, 0.2), r) for k, r in enumerate((60.0, 80.0, 70.0, 30.0))])
        box = np.array(geom(gi, 12).bounds)                           # the drawn edge: handles come and go as arcs join
        if last is not None:
            step = max(step, float(np.abs(box - last).max()))
        last = box
    if step > 0.5:
        bad.append(f'outline jumps {step:.2f} px in a tenth of a degree')
    whole = geom(outline([((0.0, 0.0), np.diag([2500.0, 900.0]))]), 12)
    if abs(whole.area - math.pi * 1500) > 10:
        bad.append('one ellipse is not its own outline')
    grown = geom(outline([((0.0, 0.0), np.diag([2500.0, 2500.0]))], grow=10.0), 12)
    if abs(grown.area - math.pi * 3600) > 25:
        bad.append(f'a grown outline has the wrong size: {grown.area:.0f}')
    states = []
    for yaw in range(20, 181, 2):                                     # the abdomen (behind) comes to the front as the back turns to us
        w = View(float(yaw))
        th, ab = (*w.at(0.0, 0.0, -280.0), 100.0), (*w.at(-120.0, 0.0, -250.0), 95.0)
        c = nearer(th, ab)
        lens = Point(th[0], th[1]).buffer(100).intersection(Point(ab[0], ab[1]).buffer(95))
        states.append(0.0 if c is None else geom(c, 6).intersection(lens).area / lens.area)
    if states[0] > 0.01 or states[-1] < 0.99 or max(abs(p - q) for p, q in zip(states, states[1:])) > 0.12:
        bad.append(f'nearer does not open little by little: {[round(s, 2) for s in states[::5]]}')
    if spot(View(180.0), (50, 0, 0), (1, 0, 0), 9, 9) is not None or spot(View(0.0), (50, 0, 0), (1, 0, 0), 9, 9) is None:
        bad.append('a mark on the front is seen from behind, or not from the front')
    ring = [(50 * math.cos(a), 50 * math.sin(a), 0.0) for a in np.linspace(0, math.tau, 40)]
    ln = seen_line(View(0.0), ring, [(p[0], p[1], 0.0) for p in ring])
    if ln is None or abs(np.ptp(ln.pts[:, 0]) - 100.0) > 1.0:
        bad.append('a hoop is not cut at the edges of its form')
    tab = [(0, 0.0), (30, 10.0), (60, 10.0), (90, 0.0)]
    vs = [keyed(tab, x) for x in range(0, 91)]
    if max(vs) > 10.0 + 1e-9 or min(vs) < -1e-9 or any(abs(keyed(tab, a) - b) > 1e-9 for a, b in tab):
        bad.append('keyed misses or overshoots its keys')
    a, b = outline([((0.0, 0.0), np.diag([900.0, 900.0]))]), outline([((30.0, 0.0), np.diag([900.0, 900.0]))])
    for both in (together([a, b]), together([a, Shape([('M', *b.pts[0])] + [('C', *b.pts[i + 2], *b.pts[i + 1], *b.pts[i])
                                                       for i in range(len(b.pts) - 4, -1, -3)] + [('Z',)]), None])):
        import cairo
        cs = cairo.ImageSurface(cairo.FORMAT_A8, 120, 80)
        cx = cairo.Context(cs)
        cx.translate(40, 40)
        for k in both.cmds():
            {'M': cx.move_to, 'L': cx.line_to, 'C': cx.curve_to}[k[0]](*k[1:]) if k[0] != 'Z' else cx.close_path()
        if not cx.in_fill(15.0, 0.0):
            bad.append('two outlines together cut a hole where they overlap')
    out = geom(outside(outline([((0.0, 0.0), np.diag([2500.0, 900.0]))]), 50.0), 8)
    if out.area <= 0:
        bad.append('outside has no area')
    return bad


if __name__ == '__main__':
    problems = check()
    print('\n'.join(problems) if problems else 'turn: outlines, clips, marks and keys behave')
    raise SystemExit(1 if problems else 0)
