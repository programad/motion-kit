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

A shape, a pivot, a bend and an opacity may also be a FUNCTION of the pose instead of a drawing: a form that has a
place in space (`motionkit.turn`: a ringed abdomen, a snail's house) and is redrawn for every direction the animal
faces. A function that returns None paints nothing.
"""
import math

import numpy as np

from .rig import Shape, apply, bezier_points, ellipse, hull, ik2, mat, smooth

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


def _joined(core, arms, join):
    """a body and its arms as one area, with a curve of radius `join` in each corner where an arm MEETS the body and
    nowhere else: a hand that only passes close to the body leaves its gap open, so no gap fills or opens in one frame"""
    from shapely.ops import unary_union
    u = unary_union([core] + [a for a in arms if not a.is_empty])
    if join <= 0 or not arms:
        return u
    meet = unary_union([core.boundary.intersection(a.boundary) for a in arms if not a.is_empty])
    if meet.is_empty:
        return u
    fill = u.buffer(join, quad_segs=5).buffer(-join, quad_segs=5).difference(u)
    fill = fill.intersection(meet.buffer(2.2 * join, quad_segs=5))    # a corner, not the whole gap beside a hanging arm
    keep = [f for f in getattr(fill, 'geoms', [fill]) if not f.is_empty and f.distance(meet) < 1.0]
    return unary_union([u] + keep).simplify(0.3)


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
        self.surfs = {}

    # ------------------------------------------------------------ every side from one drawing
    def surface(self, name, cx, R, depth=0.85, key=None):
        """a round form (a head, a body) seen from above as an ellipse: half-width R round x = cx from the front,
        R * depth from the side. The pose's `yaw` (degrees, 0 front, 90 facing right, 180 back) turns what is
        drawn on it; `key` names a pose number added for this form alone (a head that turns on its body)"""
        self.surfs[name] = dict(type='round', cx=cx, R=R, depth=depth, key=key)

    def box(self, name, hl, hw, nose=None, tail=None):
        """a box (a vehicle) drawn as flat faces: 'side' shapes are drawn as seen from the side (length along x,
        half-length hl), 'nose' shapes as seen from the front and 'tail' shapes from behind (half-width hw);
        `nose`/`tail` = where along the length that face stands (default the ends). `yaw` slides and squeezes
        each face: 90 is the side view, 0 the front, 40 a three-quarter view with both"""
        self.surfs[name] = dict(type='box', hl=hl, hw=hw, nose=hl if nose is None else nose, tail=-hl if tail is None else tail)

    def on(self, part, surf, mode='front', **opts):
        """how a part's shapes (and its children's) lie on a surface. On a round one: 'front' (drawn on the front,
        wraps round and goes out of sight at the edge), 'back' (drawn as seen from behind), 'outline' (the form
        itself: narrows to its depth), 'attach' (rides a point of the surface: phi = its angle in degrees,
        scale = 'rigid' | 'thin' | 'mirror' | 'trail' (a long body behind, foreshortened by the turn) | 'round' (a snout: r = its half width, deep = its depth, side = its profile drawing
        {top: (at the root, at the tip), bot: (...), drop} with cy and hh its middle and half height, forms = the names of the shapes
        that ARE the snout; the rest wraps round it), vis = 'front' fades it out behind, 'side' sends it behind the form,
        'ahead' shows it only when it faces the lens). On a box: 'side', 'nose', 'tail'. surf=None: the part is left alone."""
        self.parts[part]['on'] = dict(dict(surf=surf, mode=mode, at=self.parts[part]['pivot'][0]), **opts) if surf else False

    def _on(self, part, it=None):
        o = it.get('on') if it else None
        d, n = None, part
        while n is not None and d is None:
            d = self.parts[n].get('on')
            n = self.parts[n]['parent']
        if o is False or (o is None and not d):
            return None
        if o is None:
            return dict(d, mode='outline') if (it and it.get('skin') and d['mode'] == 'front') else d
        return dict(d or {}, mode=o) if isinstance(o, str) else o

    def _theta(self, sf, pose):
        th = pose.get('yaw', 0.0) + (pose.get(sf['key'], 0.0) if sf.get('key') else 0.0)
        return math.radians((th + 180.0) % 360.0 - 180.0)

    def _wrap(self, on, pose, pts):
        """points drawn at rest moved to where the pose's yaw shows them on a round surface, and how visible (0..1)"""
        sf = self.surfs[on['surf']]
        if sf['type'] != 'round':
            return pts, 1.0
        th = self._theta(sf, pose)
        cx, R, d = sf['cx'], sf['R'], sf['depth']
        w = math.sqrt(math.cos(th) ** 2 + (d * math.sin(th)) ** 2)
        mode, alpha = on['mode'], 1.0
        pts = np.array(pts, float)
        x = pts[:, 0] - cx
        if mode == 'outline':
            nx = x * w
        elif mode in ('front', 'back'):
            t = th if mode == 'front' else (th % (2 * math.pi)) - math.pi
            u = np.clip(x / R, -1.0, 1.0)
            ang = np.arcsin(u) + t
            nx = R * w * np.sin(np.clip(ang, -math.pi / 2, math.pi / 2)) + (x - u * R) * max(math.cos(t), 0.0)
            near = min(max(0.0, float(ang.min())), float(ang.max()))       # the angle of the shape that faces the lens most
            self._edge = float(np.abs(ang).max()) > math.pi / 2 - 0.35   # it reaches the edge of the form
            alpha = smooth(min(max(math.cos(near) / 0.2, 0.0), 1.0))
        else:                                                       # attach
            px = on['at'] - cx
            phi = math.radians(on['phi']) if on.get('phi') is not None else math.asin(min(max(px / R, -1.0), 1.0))
            ang = phi + th
            sc = on.get('scale', 'rigid')
            g = 1.0
            if sc == 'thin':
                g = math.sqrt(math.cos(th) ** 2 + (on.get('thin', 0.5) * math.sin(th)) ** 2)
            elif sc == 'round':                                     # a snout: a small form of its own that stands out of the surface
                rs, dp = on['r'], on.get('deep', 0.6)
                Lz = 1.5 * dp * rs                                  # how far its middle stands out; seen from above it is a parabola
                sn, cs = math.sin(ang), math.cos(ang)
                e = lambda u: rs * u * cs + Lz * (1.0 - u * u) * sn   # where the point u (-1..1 across it) is seen
                us = rs * cs / (2.0 * Lz * sn) if abs(sn) > 1e-6 else math.copysign(1e9, cs if cs else 1.0) * (1 if sn >= 0 else -1)
                rel, sub = x - px, on.get('sub', 'front')
                if sub == 'outline':                                # the snout itself: from its far edge to its near edge
                    ends = [e(-1.0), e(1.0)] + ([e(us)] if abs(us) < 1.0 else [])
                    lo, hi = min(ends), max(ends)
                    root = on.get('root', 0.45) * Lz * abs(sn)       # its root is sunk in the head: no gap beside a round cheek
                    lo, hi = (lo - root, hi) if sn > 0 else (lo, hi + root)
                    rel = lo + (rel / rs + 1.0) * 0.5 * (hi - lo)
                elif sub == 'tip':                                  # what sits on its tip (a nose) or hangs from it (a trunk)
                    rel = e(0.0) * on.get('tipk', 0.92) + rel * math.sqrt(cs ** 2 + (0.8 * sn) ** 2)
                    alpha = smooth(min(max((cs + 0.5) / 0.3, 0.0), 1.0))   # a nose is gone soon after the profile
                else:                                               # what is drawn on it (mouth, nostrils) lies on that form:
                    u0 = np.clip(rel / rs, -1.0, 1.0)               # the far half slides to the edge and stops there, the near
                    u = np.minimum(u0, us) if sn > 1e-6 else (np.maximum(u0, us) if sn < -1e-6 else u0)   # half runs back along the side
                    w0 = float(u0.max() - u0.min())
                    if w0 > 1e-3:
                        alpha = smooth(min(max(float(u.max() - u.min()) / (0.12 * w0), 0.0), 1.0))
                    else:
                        alpha = smooth(min(max((rs * cs - 2.0 * Lz * float(u0.mean()) * sn) / (0.15 * rs), 0.0), 1.0))
                    rel = e(u) + (rel - u0 * rs) * max(cs, 0.0)
                self._wa = alpha
                sd = on.get('side')                                 # the snout's PROFILE drawing: how its top and bottom run from
                if sd and abs(sn) > 1e-3:                           # the root to the tip (a fox's tapers, a parrot's hooks down),
                    ends_ = [e(-1.0), e(1.0)] + ([e(us)] if abs(us) < 1.0 else [])   # blended in as the head turns to the side
                    l0, h0 = min(ends_), max(ends_)
                    wg = smooth(min(abs(sn) / 0.9, 1.0))
                    if sub == 'tip':
                        t_ = np.full(len(pts), min(on.get('tipk', 0.92) + 0.08, 1.0))
                        y_ = np.full(len(pts), float(pts[:, 1].mean() - on['cy']))
                    else:
                        t_ = np.clip(((np.asarray(rel, float) - l0) if sn > 0 else (h0 - np.asarray(rel, float))) / max(h0 - l0, 1e-6), 0.0, 1.0)
                        y_ = pts[:, 1] - on['cy']
                    (t0_, t1_), (b0_, b1_) = sd.get('top', (1.0, 1.0)), sd.get('bot', (1.0, 1.0))
                    k_ = np.where(y_ < 0, t0_ + (t1_ - t0_) * t_, b0_ + (b1_ - b0_) * t_)
                    pts[:, 1] += y_ * (k_ - 1.0) * wg + sd.get('drop', 0.0) * on['hh'] * t_ * t_ * wg
                rel = rel * (1.0 + 0.6 * min(cs, 0.0))              # turned away, its round end recedes: it is gone by 140 degrees
                nx = R * w * on.get('out', 1.0) * sn + rel
                if on.get('vis') == 'side':                         # past the profile the form covers it (see draw)
                    alpha = alpha * smooth(min(max((cs + 0.3) / 0.3, 0.0), 1.0))
                pts[:, 0] = cx + nx
                return pts, alpha
            elif sc == 'trail':                                     # a long body BEHIND (phi 180), drawn as its side view: full
                g = math.sin(ang)                                   # length from the side, nothing from the front or the back
                if abs(g) < 0.04:
                    alpha = 0.0
                g = math.copysign(max(abs(g), 0.04), g)
            elif sc == 'mirror':
                g = math.sin(ang) / math.sin(phi)
                if abs(g) < 0.04:                                   # edge on: nothing to see (and no outline to merge)
                    alpha = 0.0
                g = math.copysign(max(abs(g), 0.04), g)
            nx = R * w * on.get('out', 1.0) * math.sin(ang) + (x - px) * g
            if on.get('vis') == 'front':
                alpha = alpha * smooth(min(max((math.cos(ang) + 0.3) / 0.4, 0.0), 1.0))
            elif on.get('vis') == 'side':                           # sticks out ahead (a muzzle, a cap's brim): past the profile
                alpha = alpha * smooth(min(max((math.cos(ang) + 0.35) / 0.35, 0.0), 1.0))   # it goes BEHIND the form (see draw)
            elif on.get('vis') == 'ahead':
                alpha = alpha * smooth(min(max((math.cos(ang) - 0.75) / 0.2, 0.0), 1.0))
        pts[:, 0] = cx + nx
        return pts, alpha

    def _face(self, on, pose, W, pts):
        """points of a box face (already posed, in view space) moved to where the yaw shows that face"""
        sf = self.surfs[on['surf']]
        th = self._theta(sf, pose)
        x0, sc = W['@root']
        sn, cs = math.sin(th), math.cos(th)
        if on['mode'] == 'side':
            al, be, alpha = sn, -sf['hw'] * cs * (1.0 if sn >= 0 else -1.0), smooth(min(abs(sn) / 0.12, 1.0))
        elif on['mode'] == 'nose':
            al, be, alpha = cs, sf['nose'] * sn, smooth(min(max(cs / 0.12, 0.0), 1.0))
        else:
            al, be, alpha = -cs, sf['tail'] * sn, smooth(min(max(-cs / 0.12, 0.0), 1.0))
        al = math.copysign(max(abs(al), 0.02), al if al else 1.0)
        pts = np.array(pts, float)
        pts[:, 0] = x0 + (pts[:, 0] - x0) * al + be * sc
        return pts, alpha

    def _behind(self, it, pose):
        """True when a shape that sticks out ahead (vis 'side') has turned past the profile: what the form does not cover is still seen"""
        on = self._on(it['part'], it) if self.surfs else None
        if not on or on.get('vis') != 'side' or on['mode'] != 'attach':
            return False
        sf = self.surfs[on['surf']]
        phi = math.radians(on['phi']) if on.get('phi') is not None else math.asin(min(max((on['at'] - sf['cx']) / sf['R'], -1.0), 1.0))
        return math.cos(phi + self._theta(sf, pose)) < 0.0

    def _near(self, limb, pose):
        """how much a limb is on the lens side of its body (1 near, 0 on the far side: then the body covers it).
        A shoulder at the edge of the body is still seen (front and back view both show two arms): the body covers
        an arm only once its shoulder is well round the far side."""
        on = limb.get('on')
        if not on or self.surfs[on['surf']]['type'] != 'round':
            return 1.0
        sf = self.surfs[on['surf']]
        phi = math.radians(on['phi']) if on.get('phi') is not None else math.asin(min(max((limb['root'][0] - sf['cx']) / sf['R'], -1.0), 1.0))
        return smooth(min(max((math.cos(phi + self._theta(sf, pose)) + 0.62) / 0.4, 0.0), 1.0))

    def _outside_core(self):
        """everything the skin does not cover (a clip for what is behind the body)"""
        if self._outside is None:
            from shapely.geometry import box as _box
            from .puppet import to_shape
            x0, y0, x1, y1 = self._core_g.bounds
            m = 4.0 * max(x1 - x0, y1 - y0)
            self._outside = to_shape(_box(x0 - m, y0 - m, x1 + m, y1 + m).difference(self._core_g))
        return self._outside

    def _cover(self, nr):
        """the clip for an arm part of the way round to the far side (nr 1 near .. 0 far): everything outside the body,
        and a band inside its edge that narrows to nothing, so the arm slides in behind the edge"""
        k = round(nr, 2)
        if k <= 0.0:
            return self._outside_core()
        if k not in self._covers:
            from shapely.geometry import box as _box
            from .puppet import to_shape
            x0, y0, x1, y1 = self._core_g.bounds
            m = 4.0 * max(x1 - x0, y1 - y0)
            self._covers[k] = to_shape(_box(x0 - m, y0 - m, x1 + m, y1 + m).difference(self._core_g.buffer(-0.45 * min(x1 - x0, y1 - y0) * k * k)))
        return self._covers[k]

    def _at_rest(self, name, pose):
        """a part's pivot as drawn (or as its function of the pose places it)"""
        pv = self.parts[name]['pivot']
        return pv(pose) if callable(pv) else pv

    def _spine(self, part, pose):
        """the base and the top of a bent part's spine"""
        b = self.bends[part]
        return tuple(np.array(v, float) for v in b(pose)) if callable(b) else b

    @staticmethod
    def _alpha(it, pose):
        """a shape's own opacity, a number or a function of the pose"""
        return it['a'](pose) if callable(it['a']) else it['a']

    @staticmethod
    def _live(it, pose, W):
        """the shape as drawn, or as its function draws it for this pose (once per frame: it may clip many others)"""
        if not callable(it['shape']):
            return it['shape']
        done = W.setdefault('@live', {})
        if id(it) not in done:
            done[id(it)] = it['shape'](pose)
        return done[id(it)]

    def _pivot(self, name, pose):
        """a part's pivot where the yaw puts it"""
        px, py = self._at_rest(name, pose)
        on = self._on(name)
        if not on or self.surfs[on['surf']]['type'] != 'round':
            return px, py
        q, _ = self._wrap(on, pose, [(px, py)])
        return float(q[0, 0]), py

    def part(self, name, parent=None, pivot=(0.0, 0.0)):
        """a layer that turns and scales about its pivot (a point, or a function of the pose) and follows its parent"""
        self.parts[name] = dict(parent=parent, pivot=pivot)

    def bend(self, part, base, top=None):
        """let a part curve instead of hinge: its shapes follow a spine from base to top that the pose bends
        (`{part: dict(bend=degrees)}`); its children ride the spine where their pivot is. This is what Rive's
        skinning does when every layer of a body is bound to the same bones: the body and all that is drawn on
        it move as one. `base` may be a function of the pose that gives both points."""
        self.bends[part] = base if callable(base) else (np.array(base, float), np.array(top, float))

    def skin(self, colour, join=12.0, group='skin'):
        """here in the paint order, paint every shape and limb marked `skin=` as ONE outline in one colour, the
        inward corners where they meet filled by a curve: body, head, ears, arms and feet become one animal"""
        self.items.append(dict(kind='skin', part=None, colour=colour, join=join, group=group))

    def form(self, colour, a=0.35, toward=(0.0, 1.0), depth=60.0, feather=70.0, of=None, after=None):
        """just after the one skin (and any form before it) in the paint order, under the marks drawn on it, round the whole body as a lit form: a soft shade inside the one skin's outline (the
        last skin painted), on the side `toward` points to (x, y; y down is under), `depth` art units deep at its
        middle, its edge fading over `feather` units. Called twice, with a light colour and the opposite side, it
        gives the soft roundness of Rive's feathered characters. It follows every pose and turn: it is worked
        out from the outline drawn in that frame. of = the name of a shape to round instead of the skin (a head painted
        again over the body), after = the name of the shape it is painted just after (and after any form already there)."""
        it = dict(kind='form', part=None, colour=colour, a=a, toward=toward, depth=depth, feather=feather, of=of)
        if after:
            at = [self.items.index(self.names[after])]
            while at[-1] + 1 < len(self.items) and self.items[at[-1] + 1]['kind'] == 'form':
                at.append(at[-1] + 1)
        else:
            at = [i for i, o in enumerate(self.items) if o['kind'] in ('skin', 'form') and o.get('group', 'skin') == 'skin' and not o.get('of')]
        self.items.insert(at[-1] + 1 if at else len(self.items), it)

    def add(self, part, shape, colour, name=None, keys=None, clip=None, stroke=None, a=1.0, skin=None, tag=None,
            group='skin', on=None, near=False, soft=None):
        """paint a shape with its part (soft = an edge that fades over this many art units: a shade that rounds a form,
        Rive's feather) (on = a mode of its part's surface for this shape alone, see `on`): keys = {key name: the same outline redrawn}, clip = the name of a shape it
        stays inside (or several names), stroke = a line width instead of a fill, skin = True (part of the one skin, and painted here
        too) or 'only' (part of the skin only) or 'free' (part of the skin, joined with no filled corner: a tail), tag = worn only when the pose's `wear` names it,
        shape and a may be functions of the pose (see the module's text); keys need a drawn shape,
        near = a second copy of a part on the BACK (wings, a house), painted only while its side faces the lens: then it is in front of the body"""
        it = dict(kind='shape', part=part, shape=shape, colour=colour, keys=keys or {}, clip=clip, stroke=stroke, a=a,
                  skin=skin, tag=tag, group=group, on=on, near=near, soft=soft)
        for k, s in it['keys'].items():
            assert s.ops == shape.ops, f'key {k!r} of {name or colour} has another structure'
        if name:
            self.names[name] = it
            it['name'] = name
        self.items.append(it)
        return it

    def live(self, fn):
        """paint here, in the paint order, whatever fn(pose, W) gives for this pose: [(shape in the picture, colour, alpha,
        [shapes it is kept inside], stroke width or None), ...]. W = every part's matrix. `motionkit.anatomy` paints
        limbs this way, in an order that is worked out for each pose"""
        self.items.append(dict(kind='live', part=None, colour=None, fn=fn))

    def where(self, name, fn):
        """name a region of the picture for `clip=`: fn(pose, W) = its shape in the picture (None: nothing is seen).
        `motionkit.anatomy` names this way the part of the picture where a wing is nearer than the body"""
        self.names[name] = dict(kind='where', part=None, fn=fn)

    def limb(self, name, part, root, hand_part, l1, l2, widths, colour, bend=1.0, rest=(0.0, 100.0), shade=None,
             skin=None, group='skin', sleeve=None, on=None, ghost=False):
        """a soft two-bone limb from a point of a part to the pivot of the hand part, painted here in the order;
        the pose places the hand (`hands[name] = (x, y)` in the part's own space, default `rest` from the root).
        ghost=True keeps the limb for the poses and draws nothing (a mascot with no arms)"""
        it = dict(kind='limb', name=name, part=part, root=root, hand=hand_part, l1=l1, l2=l2, widths=widths,
                  colour=colour, bend=bend, rest=rest, shade=shade, skin=skin, group=group, sleeve=sleeve, ghost=ghost,
                  on=dict(on, at=root[0]) if on else None)
        self.limbs[name] = it
        self.items.append(it)

    # ------------------------------------------------------------ pose
    def _local(self, name, pose):
        p = pose.get(name, {})
        px, py = self._pivot(name, pose)
        return (mat(px + p.get('dx', 0.0), py + p.get('dy', 0.0), math.radians(p.get('rot', 0.0)),
                    p.get('sx', 1.0), p.get('sy', 1.0)) @ mat(-px, -py))

    def _bent(self, part, pose, pts):
        """points of a bent part moved onto its curved spine"""
        A = math.radians(pose.get(part, {}).get('bend', 0.0)) if part in self.bends else 0.0
        if abs(A) < 1e-6:
            return pts
        b, top = self._spine(part, pose)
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
        b, top = self._spine(part, pose)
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
        W['@root'] = (x, s)
        hand_of = {l['hand']: l for l in self.limbs.values()}

        def world(name):
            if name in W:
                return W[name]
            if name in hand_of:
                l = hand_of[name]
                P = world(l['part'])
                tx, ty = pose.get('hands', {}).get(l['name'], (l['root'][0] + l['rest'][0], l['root'][1] + l['rest'][1]))
                r0 = l['root']
                if l.get('on'):                                              # the shoulder rides the turning body
                    q, _ = self._wrap(l['on'], pose, [r0])
                    cs = math.cos(self._theta(self.surfs[l['on']['surf']], pose))
                    tx, r0 = float(q[0, 0]) + (tx - r0[0]) * cs, (float(q[0, 0]), r0[1])    # seen from behind, left is right
                (ex, ey), _ = ik2(r0, (tx, ty), l['l1'], l['l2'], l['bend'])
                reach = math.hypot(tx - r0[0], ty - r0[1])
                if reach > (l['l1'] + l['l2']) * 0.999:                       # out of reach: the arm is straight
                    k = (l['l1'] + l['l2']) * 0.999 / reach
                    tx, ty = r0[0] + (tx - r0[0]) * k, r0[1] + (ty - r0[1]) * k
                    (ex, ey), _ = ik2(r0, (tx, ty), l['l1'], l['l2'], l['bend'])
                ang = math.atan2(ty - ey, tx - ex) - math.pi / 2             # the hand art points down at rest
                p = pose.get(name, {})
                px, py = self._at_rest(name, pose)
                G = self._frame(l['part'], pose, (tx, ty))
                M = P @ G @ mat(tx, ty, ang + math.radians(p.get('rot', 0.0)), p.get('sx', 1.0), p.get('sy', 1.0)) @ mat(-px, -py)
                W[name] = M
                W['@' + l['name']] = (r0, (ex, ey), (tx, ty))
                return M
            par = self.parts[name]['parent']
            up = (world(par) @ self._frame(par, pose, self._pivot(name, pose))) if par else root
            W[name] = up @ self._local(name, pose)
            return W[name]
        for n in self.parts:
            world(n)
        return W

    def _shape(self, it, pose, W):
        return self._seen(it, pose, W)[0]

    def _seen(self, it, pose, W):
        """a shape in view space for a pose, and how visible the yaw leaves it (0..1)"""
        if it['kind'] == 'where':
            s = it['fn'](pose, W)
            return s, 0.0 if s is None else 1.0
        s = self._live(it, pose, W)
        if s is None:
            return None, 0.0
        on, alpha = (self._on(it['part'], it) if self.surfs else None), 1.0
        box = bool(on) and self.surfs[on['surf']]['type'] == 'box'
        ks = pose.get('keys', {})
        if it['keys']:
            pts = s.pts.copy()
            for k, alt in it['keys'].items():
                w = ks.get(k, 0.0)
                if w:
                    pts = pts + (alt.pts - s.pts) * w
            s = s.with_pts(pts)
        self._wa, self._lon, self._edge = 1.0, None, False
        if on and not box:
            if on.get('scale') == 'round' and not on.get('sub'):
                forms = on.get('forms', ())
                clips = [it['clip']] if isinstance(it['clip'], str) else list(it['clip'] or ())
                form = it.get('skin') or it.get('name') in forms or any(c in forms for c in clips)
                on = dict(on, sub='outline' if form else 'front')
            self._lon = on
            q, alpha = self._wrap(on, pose, s.pts)
            s = s.with_pts(q)
        if it['part'] in self.bends:
            s = s.with_pts(self._bent(it['part'], pose, s.pts))
        flat, s = s, s.transformed(W[it['part']])
        s.of = (flat, W[it['part']])                                # what was drawn and how it was moved, for a canvas that writes it down
        if box:
            q, alpha = self._face(on, pose, W, s.pts)
            s = s.with_pts(q)
        return s, alpha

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

    def _hidden(self, names):
        """the parts a pose hides: those it names and everything that hangs from them (a hidden head takes its eyes along)"""
        if not names:
            return ()
        out = set()
        for n in self.parts:
            q = n
            while q is not None and q not in names:
                q = self.parts[q]['parent']
            if q is not None:
                out.add(n)
        return out

    def draw(self, cv, pose, x=0.0, y=0.0, s=1.0, only=None):
        """paint the character in a pose with its feet origin at (x, y), scaled by s"""
        W = self.solve(pose, x, y, s)
        hide = self._hidden(pose.get('hide', ()))
        wear = pose.get('wear', self.wear)
        self._core = self._core_g = self._outside = None
        self._covers = {}
        self._hand_limb = {l['hand']: l for l in self.limbs.values()}
        for it in self.items:
            if only and it['part'] not in only:
                continue
            if it['part'] in hide:
                continue
            if it.get('tag') and it['tag'] not in wear:
                continue
            if it['kind'] == 'live':
                on = []                                                    # the clips that are on: the next shape changes only what differs
                for sh, col, al, clips, lw in it['fn'](pose, W):
                    if al < 0.01 or any(c is None for c in clips):
                        continue
                    same = next((i for i, (p, q) in enumerate(zip(on, clips)) if p is not q), min(len(on), len(clips)))
                    for _ in on[same:]:
                        cv.unclip()
                    for c in clips[same:]:
                        cv.clip(c)
                    on = list(clips)
                    if isinstance(lw, tuple):                                  # ('soft', feather in art units): a feathered fill
                        cv.soft(sh, col, al, lw[1] * s) if hasattr(cv, 'soft') else cv.fill(sh, col, al)
                    else:
                        cv.stroke(sh, col, lw, al) if lw else cv.fill(sh, col, al)
                for _ in on:
                    cv.unclip()
                continue
            if it['kind'] == 'form':
                core, edge = getattr(self, '_core_g', None), self._core
                if it.get('of'):
                    edge, _ = self._seen(self.names[it['of']], pose, W)
                    core = geom(edge) if edge is not None else None
                if core is None or core.is_empty or not hasattr(cv, 'soft'):
                    continue
                from shapely import affinity
                from .puppet import to_shape
                tx, ty = it['toward']
                n = math.hypot(tx, ty) or 1.0
                d = it['depth'] * s
                lit = affinity.translate(core, -tx / n * d, -ty / n * d)
                band = core.difference(lit)                                # what the outline, moved away, leaves uncovered
                if band.is_empty:
                    continue
                band = band.buffer(it['feather'] * s * 0.5, quad_segs=4).intersection(core.buffer(it['feather'] * s))
                if band.is_empty:
                    continue
                cv.clip(edge)
                cv.soft(to_shape(band), it['colour'], it['a'], it['feather'] * s)
                cv.unclip()
                continue
            if it['kind'] == 'skin':
                from .puppet import circles, merge, to_shape
                core, arms, free = [], [], []
                for o in self.items:
                    if not o.get('skin') or o['part'] in hide or o.get('group', 'skin') != it['group']:
                        continue
                    if o.get('tag') and o['tag'] not in wear:
                        continue
                    if o['kind'] == 'limb':
                        C, _ = self._limb(o, pose, W)
                        arms.append(circles([((cx, cy), r) for cx, cy, r in C]))
                    else:
                        sh_, al_ = self._seen(o, pose, W)
                        if sh_ is None:
                            continue
                        on_ = self._on(o['part'], o) if self.surfs else None
                        if o['skin'] == 'free':                     # a tail beside the body: a gap that opens must open
                            if al_ > 0.02:                          # little by little, and a filled join opens all at once
                                free.append(geom(sh_))
                        elif on_ and on_.get('vis') == 'side':      # a trunk turned away is still part of the outline
                            core.append(geom(sh_))
                        elif on_ and self.surfs[on_['surf']]['type'] == 'box':
                            core.append(geom(sh_))                  # a face out of sight is a sliver inside the others
                        elif al_ >= 0.999:
                            core.append(geom(sh_))
                        elif al_ > 0.02:                            # going out of sight: it sinks into the form, it does not vanish
                            c_ = sh_.pts.mean(axis=0)
                            core.append(geom(sh_.with_pts(c_ + (sh_.pts - c_) * al_)))
                if not core and not arms and not free:
                    continue
                core_g = merge(core, it['join'] * s)
                if it['group'] == 'skin':
                    self._core = to_shape(core_g)
                    self._core_g, self._outside = core_g, None
                whole = _no_pinholes(_joined(core_g, arms, it['join'] * s), 4 * s)
                cv.fill(to_shape(merge([whole] + free, 0.0) if free else whole), it['colour'])
                continue
            if it.get('skin') in ('only', 'free'):
                continue
            if it['kind'] == 'limb':
                if it.get('ghost'):
                    continue
                C, sc = self._limb(it, pose, W)
                sh = hull(C)
                nr = self._near(it, pose)
                core = getattr(self, '_core', None)
                sleeve = None
                if it['sleeve']:                                           # the top of the arm in the cloth's colour
                    col, frac = it['sleeve']
                    k = max(2, int(round(len(C) * frac)))
                    sleeve = (hull([(x, y, r + 2.5 * sc) for x, y, r in C[:k]]), col)
                wipe = nr < 0.99 and getattr(self, '_core_g', None) is not None
                if it['shade'] and nr >= 0.01:                             # only an arm on the lens side shades the body
                    if core is not None:
                        cv.clip(core)
                    if wipe:
                        cv.clip(self._cover(nr))
                    cv.fill(sh, it['shade'], 0.55 * nr, offset=(0.0, 6.0 * sc))
                    if wipe:
                        cv.unclip()
                    if core is not None:
                        cv.unclip()
                if wipe:                                                   # an arm going to the far side slides in behind the edge
                    cv.clip(self._cover(nr))                               # of the body: never a see-through arm, never the whole
                cv.fill(sh, it['colour'])                                  # far arm on the lens side
                if sleeve:
                    cv.fill(*sleeve)
                if wipe:
                    cv.unclip()
                continue
            sh, vis = self._seen(it, pose, W)
            if sh is None:
                continue
            full = self._alpha(it, pose)
            a = full * vis
            ba = full * getattr(self, '_wa', 1.0)                       # what its own turn leaves of it once it is behind
            hl = self._hand_limb.get(it['part'])
            nr = self._near(hl, pose) if hl else 1.0                       # a hand goes behind the body with its arm
            if it.get('near'):                                             # what is on the back comes in FRONT of the body when the back
                on_ = self._on(it['part'])                                 # (or that side of it) faces the lens: over the body's edge, a wipe
                c_ = math.cos(math.radians(on_.get('phi', 0.0)) + self._theta(self.surfs[on_['surf']], pose))
                nr = smooth(min(max(c_ / 0.4, 0.0), 1.0))
                if nr <= 0.01:
                    continue
            lon = getattr(self, '_lon', None)
            edge = getattr(self, '_edge', False)
            clips = [it['clip']] if isinstance(it['clip'], str) else list(it['clip'] or ())
            behind = a < 0.99 * full and getattr(self, '_core_g', None) is not None and self._behind(it, pose)
            wipe = nr < 0.99 and getattr(self, '_core_g', None) is not None    # a hand goes behind the body with its arm
            stay = None                                                    # what is drawn ON a face stays inside the face: a mouth, an
            if lon and lon['mode'] == 'attach' and not it.get('skin'):     # eye or a brow never hangs in the air beside the head
                if lon.get('scale') == 'round' and lon.get('sub') == 'front':
                    f = [n for n in lon.get('forms', ()) if n in self.names]
                    if f:
                        stay = self._shape(self.names[f[0]], pose, W)
                    else:
                        stay, behind = self._core, False
                elif lon.get('vis') == 'front':
                    stay = self._core
            elif lon and lon['mode'] in ('front', 'back') and (edge or self.surfs[lon['surf']].get('key')) and not it.get('skin') and not it.get('tag'):
                stay = self._core                                          # a mark pushed to the edge of a head narrower than its surface
            if a < 0.01 and not behind:
                continue
            inside = [self._shape(self.names[c], pose, W) for c in clips]
            if any(q is None for q in inside):                             # inside something that is not there
                continue
            if wipe:
                cv.clip(self._cover(nr))
            if stay is not None:
                clips = clips + [None]
                cv.clip(stay)
            for q in inside:
                cv.clip(q)
            lw = it['stroke'] * math.sqrt(abs(np.linalg.det(W[it['part']][:2, :2]))) if it['stroke'] else 0.0
            if behind:                                                     # past the profile: the form covers it, the rest shows.
                k = min(max(a / max(full, 1e-6), 0.0), 1.0)             # It goes in behind the EDGE of the form (a wipe), it is
                cv.clip(self._cover(k))                                    # never seen through: no half-clear snout over a face
                if ba >= 0.01:
                    if it['stroke']:
                        cv.stroke(sh, it['colour'], lw, ba)
                    else:
                        self._paint(cv, it, sh, ba, s)
                cv.unclip()
            elif a >= 0.01:
                if it['stroke']:
                    cv.stroke(sh, it['colour'], lw, a)
                else:
                    self._paint(cv, it, sh, a, s)
            for c in clips:
                cv.unclip()
            if wipe:
                cv.unclip()

    @staticmethod
    def _paint(cv, it, sh, a, s):
        """fill a shape item: sharp, or with its soft edge (its `soft` in art units, times the drawing's scale)"""
        if it.get('soft') and hasattr(cv, 'soft') and len(sh.pts):
            w, h = np.ptp(sh.pts, axis=0)
            f = it['soft'] * s                                             # a mark smaller than four feathers stays sharp
            cv.soft(sh, it['colour'], a, f) if f > 1.0 and min(w, h) > 4.0 * f else cv.fill(sh, it['colour'], a)
        else:
            cv.fill(sh, it['colour'], a)

    def soften(self, colours, by):
        """give every shape already added in one of these colours a soft edge of `by` art units (a whole drawing's
        shades at once). Returns how many it softened."""
        n = 0
        for it in self.items:
            if it['kind'] == 'shape' and not it.get('stroke') and it['colour'] in colours and not it.get('skin'):
                it['soft'] = by
                n += 1
        return n

    def count(self):
        """how much drawing there is: shapes, vertices-worth of points, parts, limbs"""
        sh = [dict(i, shape=self._live(i, {}, {}) or Shape([])) for i in self.items if i['kind'] == 'shape']
        return dict(shapes=len(sh), points=sum(i['shape'].ops.count('C') for i in sh), parts=len(self.parts),
                    limbs=len(self.limbs), keyed=sum(1 for i in sh if i['keys']))


def blend(a, b, k):
    """a pose between two poses (parts, keys, hands, free and plain numbers), k from 0 to 1 (it may overshoot)"""
    out = {}
    for n in set(a) | set(b):
        va, vb = a.get(n), b.get(n)
        if isinstance(va if va is not None else vb, (int, float)):
            if n == 'yaw' and (va is None or vb is None):            # which way it faces is kept, not eased to the front
                out[n] = va if vb is None else vb
                continue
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
    """the pose at t from a plan [(time, pose)]: each pose is reached with a little overshoot, after a dip. A pose
    that starts before the one before it has settled takes over from wherever that one has got to (no jump). The
    result is a copy: a caller may write to it without changing the plan."""
    cur = plan[0][1]
    for t0, p in plan[1:]:
        if t < t0:
            break
        u = (t - t0) / fade
        if u >= 1.0:
            cur = p
            continue
        cur = blend(cur, p, back_out(u * u * (3 - 2 * u)))          # eases in, arrives a little past, settles
        dip = math.sin(math.pi * min(u * 1.6, 1.0)) * 0.05
        b = dict(cur.get('body', {}))
        b['sy'] = b.get('sy', 1.0) - dip
        b['sx'] = b.get('sx', 1.0) + dip * 0.7
        cur['body'] = b
    return dict(cur)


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
    seen = []
    live = Art()
    live.part('p', pivot=lambda q: (q.get('yaw', 0.0), 0.0))
    live.add('p', lambda q: a if q.get('yaw') else None, 'x', name='way', a=lambda q: 0.5)
    live.add('p', b, 'x', clip='way')

    class Seen:
        def fill(self, s, c, al):
            seen.append(al)

        def clip(self, s):
            seen.append('clip')

        def unclip(self):
            pass
    live.draw(Seen(), {'yaw': 10.0})
    live.draw(Seen(), {})
    assert seen == [0.5, 'clip', 1.0], seen                          # nothing at all when the live shape is not there
    q = apply(live.solve({'yaw': 10.0, 'p': dict(rot=90)})['p'], np.array([[10.0, 0.0]]))[0]
    assert np.allclose(q, (10.0, 0.0)), q
    art.part('eye', 'head')
    assert art._hidden(('head',)) == {'head', 'eye'}, art._hidden(('head',))
    rest = dict(yaw=10.0)
    act([(0.0, rest), (1.0, dict(yaw=20.0))], 0.2)['yaw'] = 99.0     # a caller writes to the pose it got
    assert rest['yaw'] == 10.0, 'act handed out the plan\'s own pose'
    print('drawn: all checks pass')


if __name__ == '__main__':
    check()
