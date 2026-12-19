"""Drawn mascots: a character as an illustrator's drawing (a hundred hand-placed paths), moved as a layer tree.

This is how the mascots of Rive and Lottie files are made (docs/MASCOT-RIG.md, "What real Rive mascots are made
of"): the quality is in the drawing, one view at a time, and the rig is small. A drawing here is

    art = Art()
    art.part('body', pivot=(0, -40))                          # a layer: turns and scales about its pivot
    art.part('head', 'body', pivot=(10, -250))                # a child follows its parent
    art.add('body', pen([(-120, 0, 60), (120, 0, 60), (80, -260, 90), (-70, -250, 70)]), 'fur')
    art.add('head', pen(...), 'mouth', name='mouth', keys={'open': pen(...)})   # the outline redrawn per key
    art.add('head', pen(...), 'tongue', clip='mouth')         # painted only inside another shape
    art.limb('arm_r', 'body', (90, -200), 'hand_r', 80, 70, (30, 26, 22), 'fur')   # a soft two-bone arm
    art.draw(cv, pose, x, y, s)

`pen` places vertices the way Rive's pen does: a vertex is (x, y, r), a corner rounded by r (None = as round as
its two sides allow, 0 = sharp), so a slab, a wedge or a tuft is four to eight points and a straight side can sit
next to a curved one. Two outlines with the same number of vertices morph into each other (`keys=`): a mouth
shape, a blink, a squashed belly are drawn, not computed.

The paint order is the order of `add` and never changes (docs/RULES.md). A pose is
`{part: dict(dx, dy, rot, sx, sy)}` plus `keys: {name: 0..1}` and `hands: {limb: (x, y)}`.
"""
import math

import numpy as np

from .rig import Shape, apply, bezier_points, ellipse, hull, ik2, mat

K = 0.58


def pen(verts, closed=True):
    """a path through hand-placed vertices (x, y[, r]): each corner rounded by r (None: as round as its sides
    allow; 0: sharp). Same vertex count, same structure: two pen paths morph."""
    v = [(p[0], p[1], p[2] if len(p) > 2 else None) for p in verts]
    n = len(v)
    cm = []
    for i in range(n):
        x, y, r = v[i]
        if not closed and i in (0, n - 1):
            cm.append(('M' if i == 0 else 'L', x, y))
            if i:
                cm.append(('C', x, y, x, y, x, y))
            else:
                cm.append(('C', x, y, x, y, x, y))
            continue
        px, py, _ = v[i - 1]
        qx, qy, _ = v[(i + 1) % n]
        a, b = math.hypot(px - x, py - y), math.hypot(qx - x, qy - y)
        ends_p = not closed and i - 1 == 0
        ends_q = not closed and i + 1 == n - 1
        lim = min(a * (1.0 if ends_p else 0.5), b * (1.0 if ends_q else 0.5))
        d = lim if r is None else min(r, lim)
        s = (x + (px - x) / max(a, 1e-9) * d, y + (py - y) / max(a, 1e-9) * d)
        e = (x + (qx - x) / max(b, 1e-9) * d, y + (qy - y) / max(b, 1e-9) * d)
        cm.append(('M' if not cm else 'L', *s))
        cm.append(('C', s[0] + (x - s[0]) * K, s[1] + (y - s[1]) * K, e[0] + (x - e[0]) * K, e[1] + (y - e[1]) * K, *e))
    if closed:
        cm.append(('Z',))
    return Shape(cm)


def oval(cx, cy, rx, ry, rot=0.0):
    """a true oval (four curves); it morphs only into another oval"""
    return ellipse(cx, cy, rx, ry, math.radians(rot))


def squircle(cx, cy, rx, ry, rot=0.0):
    """a soft rounded box as a four-vertex pen path (it morphs into any other four-vertex outline)"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    return pen([(cx + x * c - y * s, cy + x * s + y * c) for x, y in ((-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry))])


def flip(shape, about=0.0):
    """the shape mirrored left to right about x = about"""
    p = shape.pts.copy()
    p[:, 0] = 2 * about - p[:, 0]
    return shape.with_pts(p)


def geom(shape, n=7):
    """a closed shape as a shapely area (curves cut into short lines), to be merged with others"""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    rings, cur, i = [], [], 0
    for op in shape.ops:
        k = {'M': 1, 'L': 1, 'C': 3, 'Z': 0}[op]
        if op == 'M':
            if len(cur) > 2:
                rings.append(cur)
            cur = [tuple(shape.pts[i])]
        elif op == 'L':
            cur.append(tuple(shape.pts[i]))
        elif op == 'C':
            q = bezier_points(np.array(cur[-1]), shape.pts[i], shape.pts[i + 1], shape.pts[i + 2], n)
            cur += [tuple(v) for v in q[1:]]
        i += k
    if len(cur) > 2:
        rings.append(cur)
    return unary_union([Polygon(r).buffer(0) for r in rings])


def _no_pinholes(g, r):
    """an area with every hole shrunk by r: the gap an arm leaves against the body does not read as a hole in the
    animal, and a growing gap opens from nothing instead of popping in"""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    out = []
    for p in getattr(g, 'geoms', [g]):
        if p.geom_type != 'Polygon':
            continue
        holes = [Polygon(h).buffer(-r) for h in p.interiors]
        out.append(Polygon(p.exterior).difference(unary_union([h for h in holes if not h.is_empty])) if holes else p)
    return unary_union(out)


class Art:
    """a drawn character: parts (layers with a parent and a pivot) and items painted in the order they were added"""

    def __init__(self):
        self.parts, self.items, self.limbs, self.names, self.bends = {}, [], {}, {}, {}
        self.wear = set()

    def part(self, name, parent=None, pivot=(0.0, 0.0)):
        """a layer that turns and scales about its pivot and follows its parent"""
        self.parts[name] = dict(parent=parent, pivot=pivot)

    def bend(self, part, base, top):
        """let a part curve instead of hinge: its shapes follow a spine from base to top that the pose bends
        (`{part: dict(bend=degrees)}`); its children ride the spine where their pivot is. This is what Rive's
        skinning does when every layer of a body is bound to the same bones: the body and all that is drawn on
        it move as one."""
        self.bends[part] = (np.array(base, float), np.array(top, float))

    def skin(self, colour, join=12.0, group='skin'):
        """here in the paint order, paint every shape and limb marked `skin=` as ONE outline in one colour, the
        inward corners where they meet filled by a curve: body, head, ears, arms and feet become one animal"""
        self.items.append(dict(kind='skin', part=None, colour=colour, join=join, group=group))

    def add(self, part, shape, colour, name=None, keys=None, clip=None, stroke=None, a=1.0, skin=None, tag=None,
            group='skin'):
        """paint a shape with its part: keys = {key name: the same outline redrawn}, clip = the name of a shape it
        stays inside (or several names), stroke = a line width instead of a fill, skin = True (part of the one skin, and painted here
        too) or 'only' (part of the skin only), tag = worn only when the pose's `wear` names it"""
        it = dict(kind='shape', part=part, shape=shape, colour=colour, keys=keys or {}, clip=clip, stroke=stroke, a=a,
                  skin=skin, tag=tag, group=group)
        for k, s in it['keys'].items():
            assert s.ops == shape.ops, f'key {k!r} of {name or colour} has another structure'
        if name:
            self.names[name] = it
        self.items.append(it)
        return it

    def limb(self, name, part, root, hand_part, l1, l2, widths, colour, bend=1.0, rest=(0.0, 100.0), shade=None,
             skin=None, group='skin', sleeve=None):
        """a soft two-bone limb from a point of a part to the pivot of the hand part, painted here in the order;
        the pose places the hand (`hands[name] = (x, y)` in the part's own space, default `rest` from the root)"""
        it = dict(kind='limb', name=name, part=part, root=root, hand=hand_part, l1=l1, l2=l2, widths=widths,
                  colour=colour, bend=bend, rest=rest, shade=shade, skin=skin, group=group, sleeve=sleeve)
        self.limbs[name] = it
        self.items.append(it)

    # ------------------------------------------------------------ pose
    def _local(self, name, pose):
        p = pose.get(name, {})
        px, py = self.parts[name]['pivot']
        return (mat(px + p.get('dx', 0.0), py + p.get('dy', 0.0), math.radians(p.get('rot', 0.0)),
                    p.get('sx', 1.0), p.get('sy', 1.0)) @ mat(-px, -py))

    def _bent(self, part, pose, pts):
        """points of a bent part moved onto its curved spine"""
        A = math.radians(pose.get(part, {}).get('bend', 0.0)) if part in self.bends else 0.0
        if abs(A) < 1e-6:
            return pts
        b, top = self.bends[part]
        L = float(np.linalg.norm(top - b))
        ax = (top - b) / L
        nx = np.array([-ax[1], ax[0]])
        q = np.asarray(pts, float) - b
        u, d = q @ ax / L, q @ nx
        uc = np.clip(u, 0.0, 1.0)
        th = A * uc
        c = b + (np.outer(np.sin(th), ax) + np.outer(1 - np.cos(th), nx)) * (L / A)
        c = c + np.outer(np.minimum(u, 0.0) * L, ax)
        c = c + np.outer(np.maximum(u - 1.0, 0.0) * L, ax * math.cos(A) + nx * math.sin(A))
        return c + d[:, None] * (np.outer(np.cos(th), nx) - np.outer(np.sin(th), ax))

    def _frame(self, part, pose, at):
        """the rigid frame of a bent part's spine at a point (what a child or a hand there rides)"""
        A = math.radians(pose.get(part, {}).get('bend', 0.0)) if part in self.bends else 0.0
        if abs(A) < 1e-6:
            return np.eye(3)
        b, top = self.bends[part]
        L = float(np.linalg.norm(top - b))
        ax = (top - b) / L
        u = float((np.array(at, float) - b) @ ax / L)
        s0 = b + ax * L * u
        c = self._bent(part, pose, np.array([s0]))[0]
        return mat(c[0], c[1], A * min(max(u, 0.0), 1.0)) @ mat(-s0[0], -s0[1])

    def solve(self, pose, x=0.0, y=0.0, s=1.0):
        """every part's matrix for a pose (hands are placed by their limbs)"""
        W = {}
        root = mat(x, y, 0.0, s, s)
        hand_of = {l['hand']: l for l in self.limbs.values()}

        def world(name):
            if name in W:
                return W[name]
            if name in hand_of:
                l = hand_of[name]
                P = world(l['part'])
                tx, ty = pose.get('hands', {}).get(l['name'], (l['root'][0] + l['rest'][0], l['root'][1] + l['rest'][1]))
                (ex, ey), _ = ik2(l['root'], (tx, ty), l['l1'], l['l2'], l['bend'])
                reach = math.hypot(tx - l['root'][0], ty - l['root'][1])
                if reach > (l['l1'] + l['l2']) * 0.999:                       # out of reach: the arm is straight
                    k = (l['l1'] + l['l2']) * 0.999 / reach
                    tx, ty = l['root'][0] + (tx - l['root'][0]) * k, l['root'][1] + (ty - l['root'][1]) * k
                    (ex, ey), _ = ik2(l['root'], (tx, ty), l['l1'], l['l2'], l['bend'])
                ang = math.atan2(ty - ey, tx - ex) - math.pi / 2             # the hand art points down at rest
                p = pose.get(name, {})
                px, py = self.parts[name]['pivot']
                G = self._frame(l['part'], pose, (tx, ty))
                M = P @ G @ mat(tx, ty, ang + math.radians(p.get('rot', 0.0)), p.get('sx', 1.0), p.get('sy', 1.0)) @ mat(-px, -py)
                W[name] = M
                W['@' + l['name']] = (l['root'], (ex, ey), (tx, ty))
                return M
            par = self.parts[name]['parent']
            up = (world(par) @ self._frame(par, pose, self.parts[name]['pivot'])) if par else root
            W[name] = up @ self._local(name, pose)
            return W[name]
        for n in self.parts:
            world(n)
        return W

    def _shape(self, it, pose, W):
        s = it['shape']
        ks = pose.get('keys', {})
        if it['keys']:
            pts = s.pts.copy()
            for k, alt in it['keys'].items():
                w = ks.get(k, 0.0)
                if w:
                    pts = pts + (alt.pts - s.pts) * w
            s = s.with_pts(pts)
        if it['part'] in self.bends:
            s = s.with_pts(self._bent(it['part'], pose, s.pts))
        return s.transformed(W[it['part']])

    def _limb(self, it, pose, W):
        """a limb's circles in view space (a soft curve through the elbow)"""
        r0, el, hd = W['@' + it['name']]
        P = W[it['part']]
        sc = math.sqrt(abs(np.linalg.det(P[:2, :2])))
        w0, w1, w2 = it['widths']
        n, Q, R = 7, [], []
        for i in range(n + 1):
            u = i / n
            a = np.array(r0) * (1 - u) ** 2 + np.array(el) * 2 * u * (1 - u) + np.array(hd) * u ** 2
            b = (np.array(r0) * (1 - 2 * u) + np.array(el) * 2 * u) if u < 0.5 else (np.array(el) * (2 - 2 * u) + np.array(hd) * (2 * u - 1))
            Q.append(a * 0.55 + b * 0.45)
            R.append(((w0 + (w1 - w0) * u * 2) if u < 0.5 else (w1 + (w2 - w1) * (u - 0.5) * 2)) * sc)
        Q = apply(P, self._bent(it['part'], pose, np.array(Q)))
        return [(q[0], q[1], r) for q, r in zip(Q, R)], sc

    def draw(self, cv, pose, x=0.0, y=0.0, s=1.0, only=None):
        """paint the character in a pose with its feet origin at (x, y), scaled by s"""
        W = self.solve(pose, x, y, s)
        hide = pose.get('hide', ())
        wear = pose.get('wear', self.wear)
        self._core = None
        for it in self.items:
            if only and it['part'] not in only:
                continue
            if it['part'] in hide:
                continue
            if it.get('tag') and it['tag'] not in wear:
                continue
            if it['kind'] == 'skin':
                from .puppet import circles, merge, to_shape
                core, arms = [], []
                for o in self.items:
                    if not o.get('skin') or o['part'] in hide or o.get('group', 'skin') != it['group']:
                        continue
                    if o.get('tag') and o['tag'] not in wear:
                        continue
                    if o['kind'] == 'limb':
                        C, _ = self._limb(o, pose, W)
                        arms.append(circles([((cx, cy), r) for cx, cy, r in C]))
                    else:
                        core.append(geom(self._shape(o, pose, W)))
                core_g = merge(core, it['join'] * s)
                if it['group'] == 'skin':
                    self._core = to_shape(core_g)
                cv.fill(to_shape(_no_pinholes(merge([core_g] + arms, it['join'] * s), 20 * s)), it['colour'])
                continue
            if it.get('skin') == 'only':
                continue
            if it['kind'] == 'limb':
                C, sc = self._limb(it, pose, W)
                sh = hull(C)
                if it['shade']:
                    core = getattr(self, '_core', None)
                    if core is not None:
                        cv.clip(core)
                    cv.fill(sh, it['shade'], 0.55, offset=(0.0, 6.0 * sc))
                    if core is not None:
                        cv.unclip()
                cv.fill(sh, it['colour'])
                if it['sleeve']:                                           # the top of the arm in the cloth's colour
                    col, frac = it['sleeve']
                    k = max(2, int(round(len(C) * frac)))
                    cv.fill(hull([(x, y, r + 2.5 * sc) for x, y, r in C[:k]]), col)
                continue
            sh = self._shape(it, pose, W)
            a = it['a']
            clips = [it['clip']] if isinstance(it['clip'], str) else list(it['clip'] or ())
            for c in clips:
                cv.clip(self._shape(self.names[c], pose, W))
            if it['stroke']:
                sc = math.sqrt(abs(np.linalg.det(W[it['part']][:2, :2])))
                cv.stroke(sh, it['colour'], it['stroke'] * sc, a)
            else:
                cv.fill(sh, it['colour'], a)
            for c in clips:
                cv.unclip()

    def count(self):
        """how much drawing there is: shapes, vertices-worth of points, parts, limbs"""
        sh = [i for i in self.items if i['kind'] == 'shape']
        return dict(shapes=len(sh), points=sum(i['shape'].ops.count('C') for i in sh), parts=len(self.parts),
                    limbs=len(self.limbs), keyed=sum(1 for i in sh if i['keys']))


def blend(a, b, k):
    """a pose between two poses (parts, keys, hands, free and plain numbers), k from 0 to 1 (it may overshoot)"""
    out = {}
    for n in set(a) | set(b):
        va, vb = a.get(n), b.get(n)
        if isinstance(va if va is not None else vb, (int, float)):
            out[n] = (va or 0.0) * (1 - k) + (vb or 0.0) * k
        elif n in ('keys', 'free'):
            ka, kb = va or {}, vb or {}
            out[n] = {m: ka.get(m, 0.0) * (1 - k) + kb.get(m, 0.0) * k for m in set(ka) | set(kb)}
        elif n == 'hands':
            ka, kb = va or {}, vb or {}
            out[n] = {}
            for m in set(ka) | set(kb):
                pa, pb = ka.get(m, kb.get(m)), kb.get(m, ka.get(m))
                out[n][m] = (pa[0] * (1 - k) + pb[0] * k, pa[1] * (1 - k) + pb[1] * k)
        elif n in ('hide', 'wear'):
            out[n] = (vb if k > 0.5 else va) or ()
        else:
            pa, pb = va or {}, vb or {}
            out[n] = {}
            for m in set(pa) | set(pb):
                d = 1.0 if m in ('sx', 'sy') else 0.0
                out[n][m] = pa.get(m, d) * (1 - k) + pb.get(m, d) * k
    return out


def back_out(u, s=1.4):
    """an ease that arrives a little past its target and settles (0..1)"""
    u = min(max(u, 0.0), 1.0) - 1.0
    return 1.0 + (s + 1.0) * u ** 3 + s * u ** 2


def act(plan, t, fade=0.5):
    """the pose at t from a plan [(time, pose)]: each pose is reached with a little overshoot, after a dip"""
    cur = plan[0][1]
    for t0, p in plan[1:]:
        if t < t0:
            break
        u = (t - t0) / fade
        if u >= 1.0:
            cur = p
            continue
        mid = blend(cur, p, back_out(u * u * (3 - 2 * u)))          # eases in, arrives a little past, settles
        dip = math.sin(math.pi * min(u * 1.6, 1.0)) * 0.05
        b = dict(mid.get('body', {}))
        b['sy'] = b.get('sy', 1.0) - dip
        b['sx'] = b.get('sx', 1.0) + dip * 0.7
        mid['body'] = b
        return mid
    return cur


def check():
    """self-test: pen keeps its structure, a child follows its parent, a key morphs, a hand reaches its target"""
    a = pen([(0, 0, 10), (100, 0, None), (100, 60, 0), (0, 60, 5)])
    b = pen([(0, 0, 0), (120, 0, 3), (100, 90, 20), (0, 60, 5)])
    assert a.ops == b.ops and len(a.pts) == 16
    art = Art()
    art.part('body', pivot=(0, 0))
    art.part('head', 'body', pivot=(0, -100))
    art.part('hand', 'body')
    art.add('body', a, 'x', name='a', keys={'k': b})
    art.add('head', a, 'x')
    art.limb('arm', 'body', (50, -80), 'hand', 60, 60, (10, 9, 8), 'x')
    W = art.solve({'body': dict(rot=90), 'hands': {'arm': (120, -20)}})
    p = apply(W['head'], np.array([[0.0, -100.0]]))[0]
    assert abs(p[0] - 100) < 1e-6 and abs(p[1]) < 1e-6, p
    h = apply(W['hand'], np.array([[0.0, 0.0]]))[0]
    t = apply(W['body'], np.array([[120.0, -20.0]]))[0]
    assert np.allclose(h, t, atol=1e-6)
    s = art._shape(art.names['a'], {'keys': {'k': 0.5}}, art.solve({}))
    assert np.allclose(s.pts, (a.pts + b.pts) / 2)
    assert art.count()['shapes'] == 2
    print('drawn: all checks pass')


if __name__ == '__main__':
    check()
