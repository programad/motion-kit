"""The bee: one animal drawn for every direction it faces.

Her long parts have a place in space (`motionkit.turn`): the abdomen is a row of hoops along a curling axis, so her
bands are straight across from the side, nested rings from behind and hidden from the front; the thorax and the head
are balls of fluff; wings, legs and feelers stand out from them. Everything that makes her this bee (the plates' furry
edges, the ruff, the glossy eyes, the lids and the mouth) is placed by hand on those forms.

Her own space: f ahead of the middle of her thorax, l to the side (screen right when she faces us, so `_l` parts are
at l < 0 and nearest to us when she faces right), y as drawn (up is negative, the ground is 0).
"""
import math

from motionkit.drawn import Art, pen, oval
from motionkit.rig import smooth_open
from motionkit.turn import EVERYWHERE, View, keyed, nearer, outline, outside, plate, ramp, seen_line, together, wrap

F, FS, FL = 'bee_f', 'bee_f_shade', 'bee_f_light'
THORAX, HEAD = (0.0, -286.0), (125.0, -324.0)                  # (f, y) of their middles
WAIST, DROOP = (-40.0, -264.0), 20.0                           # where the abdomen starts, and how far it hangs, in degrees
DROP = [(-42, 60), (-22, 78), (8, 91), (40, 95), (74, 90), (106, 77), (135, 57), (158, 34), (171, 14)]   # its hoops: (along it, radius)
BANDS = [2.0, 44.0, 68.0, 104.0, 126.0]                        # where dark and yellow change along it: dark starts at 2
WAIST_U = DROP[0][0]
REST_YAW = 74.0
EYE, EYE_R = 36.0, 70.0                                        # where the eyes sit round the head, and the head's radius for its face


def heading(yaw):
    """where her face looks when her body faces yaw and her neck is at ease: from the side she still looks a little at us"""
    return yaw - 62.0 * math.sin(math.radians(yaw))


def view(pose):
    """the directions of a pose, worked out once (`resolve`)"""
    return pose.get('@') or resolve(dict(pose))['@']


def _axis(pose):
    """the abdomen's hoops as it hangs, curls, swings and breathes: [(along, f, y, radius, (way f, way y))]"""
    p, br = view(pose)['abdomen'], pose.get('keys', {}).get('breath', 0.0)
    out, (f, y), last = [], WAIST, None
    for u, r in _fine():
        a = math.radians(DROOP - p.get('rot', 0.0) - p.get('bend', 0.0) * min(max(u / 171.0, 0.0), 1.0))
        way = (-math.cos(a), math.sin(a))
        if last is not None:
            f, y = f + way[0] * (u - last), y + way[1] * (u - last)
        else:
            f, y = f + way[0] * u, y + way[1] * u
        out.append((u, f, y, r * (1.0 + 0.022 * br), way))
        last = u
    return out


_HOOPS = []


def _fine():
    """the hoops of DROP with one more at each change of colour"""
    if not _HOOPS:
        _HOOPS.extend(sorted([(float(u), float(r)) for u, r in DROP] + [(b, keyed(DROP, b)) for b in BANDS]))
    return _HOOPS


def _part_of(pose, lo=-99.0, hi=999.0, grow=0.0, shift=(0.0, 0.0)):
    """the outline of a stretch of the abdomen"""
    v = view(pose)
    rs = []
    for u, f, y, r, way in v['axis']:
        if lo - 1e-6 <= u <= hi + 1e-6:
            (cx, cy), S = v['tail'].ring((f, y), way, r)
            rs.append(((cx + v['slip'][0] + shift[0], cy + v['slip'][1] + shift[1]), S))
    return outline(rs, grow=grow)


def _hoop(v, u):
    """points and outward directions round the abdomen at u: [(f, l, y)], [(nf, nl, ny)] every 6 degrees"""
    ax = v['axis']
    i = min(range(len(ax)), key=lambda k: abs(ax[k][0] - u))
    _, f, y, r, (wf, wy) = ax[i]
    a, b = ax[max(i - 1, 0)], ax[min(i + 1, len(ax) - 1)]
    slope = (b[3] - a[3]) / max(b[0] - a[0], 1e-6)               # it widens or narrows here: the way it faces leans with it
    P, N = [], []
    for k in range(60):
        t = math.tau * k / 60
        df, dl, dy = -math.sin(t) * wy, math.cos(t), math.sin(t) * wf        # across the axis
        P.append((f + r * df, r * dl, y + r * dy))
        N.append((df - slope * wf, dl, dy - slope * wy))
    return P, N


def _tuft(v, p, n, rx, ry, turn=0.0, slip=(0.0, 0.0), full=0.25):
    """a puff of fur standing on a form: a ball, not a mark, so it keeps its shape and only shrinks as it goes over the edge"""
    L = math.sqrt(sum(q * q for q in n)) or 1.0
    k = ramp((n[0] * v.c - n[1] * v.s) / L, -0.12, full)
    if k < 0.03:
        return None
    x, y, _ = v.at(*p)
    m = (n[0] * v.s + n[1] * v.c, n[2])                           # and it sinks past the edge as it goes, so it leaves no specks inside
    M = math.hypot(*m) or 1.0
    away = 1.3 * max(rx, ry) * (1.0 - k)
    return oval(x + slip[0] + away * m[0] / M, y + slip[1] + away * m[1] / M, rx * k, ry * k, turn)


# her six legs: (part, side, hip, knee from the hip, foot from the knee); side -1 is l < 0. The far one of a pair
# hangs a little differently, so that from the side it is not hidden by the near one
LEGS = [('leg_h', -1, (-48, 26, -226), (-24, 24, 48), (-16, 6, 34)), ('leg_m', -1, (-4, 32, -216), (-6, 24, 50), (12, 4, 34)),
        ('leg_f', -1, (40, 26, -232), (28, 16, 38), (12, -4, 34)),
        ('leg_h2', 1, (-52, 26, -226), (-20, 24, 46), (-12, 6, 34)), ('leg_m2', 1, (-14, 32, -216), (-2, 24, 48), (12, 4, 34)),
        ('leg_f2', 1, (52, 26, -232), (30, 16, 32), (10, -4, 32))]


def _leg(pose, nm, side, hip, knee, foot):
    """a leg's three points in the picture, swung about its hip (a swing forward and up also goes outward)"""
    v = view(pose)
    a = math.radians(v['legs'].get(nm, 0.0))
    df, dl = 0.86, 0.51 * side

    def swing(q):
        al = q[0] * df + q[1] * side * dl                         # its share along the way the leg swings
        f, l = q[0] - al * df, q[1] * side - al * dl
        al, y = al * math.cos(a) - q[2] * math.sin(a), al * math.sin(a) + q[2] * math.cos(a)
        return f + al * df, l + al * dl, y
    b = math.radians(v['splay'].get(nm, 0.0))                     # and `splay` lifts it out to the side: a wave beside her head

    def lift(q):
        f, l, y = q
        return f, l * math.cos(b) + side * y * math.sin(b), y * math.cos(b) - side * l * math.sin(b)
    k = lift(swing(knee))
    t = lift(swing((knee[0] + foot[0], knee[1] + foot[1], knee[2] + foot[2])))
    h = (hip[0], hip[1] * side, hip[2])
    return [v['body'].at(h[0] + q[0], h[1] + q[1], h[2] + q[2])[:2] for q in ((0, 0, 0), k, t)]


# her four wings: (part, side, length, half width, the way it stands (f, l, y))
WINGS = [('wing_a', -1, 170.0, 52.0, (-58.0, 86.0, -138.0)), ('wing_b', -1, 120.0, 40.0, (-94.0, 60.0, -52.0)),
         ('wing_c', 1, 162.0, 50.0, (-70.0, 86.0, -128.0)), ('wing_d', 1, 112.0, 38.0, (-100.0, 58.0, -36.0))]


def _wing(pose, side, L, wd, way, shape):
    """a drawing of the wing (its root at 0,0, its tip at 0,-L) placed where the wing stands"""
    v = view(pose)['body']
    ux, uy, _ = v.at(way[0], way[1] * side, way[2])
    n = math.hypot(ux, uy)
    x, y, _ = v.at(-18.0, 16.0 * side, -346.0)
    q = 0.5 + 0.5 * abs(math.sin(math.radians(v.yaw - 44.0 * side)))     # nearly edge on from one three-quarter side
    return plate(shape, (x, y), (ux / L, uy / L), (-uy / n * q, ux / n * q))


def _wing_front(pose, side):
    """0 when a wing springs from behind the body, 1 when from in front of it"""
    v = view(pose)['body']
    return ramp(v.depth(-20.0, 16.0 * side), -6.0, 10.0)


def bee():
    """the bee's drawing"""
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('body', 'root', pivot=(0, -280))                      # the thorax: the whole bee hangs from it
    a.part('head', 'body', pivot=lambda p: (-62.0 * view(p)['body'].s, -300.0))
    for nm, side, *_ in WINGS:
        for g in ('', '_g'):
            a.part(nm + g, 'body', pivot=lambda p, side=side: view(p)['body'].at(-18.0, 16.0 * side, -346.0)[:2])
    for nm in ('ant_l', 'ant_r'):
        a.part(nm, 'head', pivot=lambda p, nm=nm: _feeler(p, nm)[0])
    a.part('eye_l', 'head', pivot=(-41, -326))
    a.part('eye_r', 'head', pivot=(41, -324))
    a.part('glint_l', 'eye_l', pivot=(-41, -326))
    a.part('glint_r', 'eye_r', pivot=(41, -324))
    a.part('mouth', 'head', pivot=(0, -274))

    a.add('shadow', lambda p: oval(0, 2, 62 + 42 * abs(view(p)['body'].s), 10), 'shadow', a=0.13)

    # ---- what is behind her body: the wings (each seen again in front of the body when it springs from the near side)
    #      and the legs, the far ones paler
    def wings(front):
        for nm, side, L, wd, way in WINGS:
            w = pen([(-9, 0, 8), (9, 0, 8), (wd, -L * 0.62, wd * 0.9), (0, -L, wd * 0.7), (-wd, -L * 0.62, wd * 0.9)])
            put = lambda s, side=side, L=L, wd=wd, way=way: (lambda p: _wing(p, side, L, wd, way, s))      # noqa: E731
            on = (lambda k: lambda p, side=side: k * _wing_front(p, side)) if front else (lambda k: k)     # noqa: E731
            cl = ('bee_all',) if front else ()
            a.add(nm + '_g', put(w), 'bee_wing', a=on(0.3), clip=cl)            # where it was a moment ago: a wing this fast leaves a trace
            a.add(nm, put(w), 'bee_wing', a=on(0.78), name=None if front else nm, clip=cl)
            for k in (-0.5, 0.0, 0.5):
                a.add(nm, put(pen([(0, -8, 0), (wd * k * 0.5, -L * 0.5, None), (wd * k, -L * 0.86, 0)], closed=False)), 'bee_wing_vein',
                      stroke=2.5, clip=(nm,) + cl, a=on(0.9))
            a.add(nm, put(oval(-wd * 0.3, -L * 0.6, wd * 0.2, L * 0.22)), 'paper', clip=(nm,) + cl, a=on(0.6))

    def leg(spec, colour, al, clip=None):
        a.add('body', lambda p: smooth_leg(_leg(p, *spec)), colour, stroke=7.5, a=al, clip=clip)
        a.add('body', lambda p: oval(*_leg(p, *spec)[2], 6.5, 6.5), colour, a=al, clip=clip)

    def smooth_leg(q):
        return pen([(*q[0], 0), (*q[1], 8), (*q[2], 0)], closed=False)
    lens = lambda p, side: -side * view(p)['body'].s               # noqa: E731  > 0 on the side that faces us
    wings(False)
    for sp in LEGS:
        leg(sp, 'bee_leg_far', 1.0)
        leg(sp, 'bee_leg', lambda p, side=sp[1]: ramp(lens(p, side), -0.4, -0.05))

    a.skin(F, 14)

    # ---- abdomen: plates along a drop that hangs and curls. From in front of it the far bands are painted first, from
    #      behind it the near ones last; the two orders meet when she is seen from the side
    def abdomen(front):
        cl = ('ab_front',) if front else ()
        inn = ('abdomen',) + cl
        near = lambda p: view(p)['tail'].c < 0.0                  # noqa: E731  its tip is nearer to us than its waist

        def sting(p):                                             # it flicks (`sting.rot`) at the end of the abdomen
            v, (_, f, y, _, (wf, wy)) = view(p)['tail'], view(p)['axis'][-1]
            r = math.radians(-p.get('sting', {}).get('rot', 0.0))
            return outline([v.ring((f, y), (wf, wy), 9.0),
                            v.ball(f + 52 * (wf * math.cos(r) + wy * math.sin(r)), 0.0, y + 52 * (wy * math.cos(r) - wf * math.sin(r)), 1.6)])
        slid = lambda fn: (lambda p: None if fn(p) is None else fn(p).with_pts(fn(p).pts + view(p)['slip']))   # noqa: E731
        if not front:
            a.add('body', slid(lambda p: None if near(p) else sting(p)), 'bee_leg')
            a.add('body', lambda p: _part_of(p), F, name='abdomen', skin='only')
        a.add('body', lambda p: _part_of(p), F, clip=cl)
        cuts = list(zip(BANDS, (True, False, True, False, True)))
        if not front:
            a.add('body', lambda p: None if near(p) else _part_of(p), 'bee_band')
            for i in range(len(cuts) - 1, -1, -1):                 # from the tip up: each stretch covers what is beyond it
                b, dark = cuts[i][0], not cuts[i][1]
                a.add('body', lambda p, b=b: None if near(p) else _part_of(p, hi=b), 'bee_band' if dark else F)
        for b, dark in cuts:                                       # from the waist down
            a.add('body', lambda p, b=b: _part_of(p, lo=b) if near(p) else None, 'bee_band' if dark else F, clip=cl)
        for u in (22.0, 86.0, 143.0):                              # a sheen along each dark plate
            a.add('body', slid(lambda p, u=u: seen_line(view(p)['tail'], *_hoop_at(view(p), u))), 'bee_band_light', stroke=9, clip=inn, a=0.45)
        for u in (-12.0, 54.0, 114.0):                             # a crease before each furry edge
            a.add('body', slid(lambda p, u=u: seen_line(view(p)['tail'], *_hoop_at(view(p), u))), FS, stroke=3.5, clip=inn, a=0.7)
        for u in (BANDS[0], BANDS[2], BANDS[4]):                   # fur where a yellow plate laps over the dark one behind it
            for k in range(0, 60, 4):
                def fur(p, u=u, k=k):
                    v = view(p)
                    P, N = _hoop(v, u)
                    return _tuft(v['tail'], P[k], N[k], 10, 12, -20, v['slip'], full=0.3)
                a.add('body', fur, F, clip=inn)
        a.add('body', lambda p: outside(_part_of(p, shift=(-7.0 * view(p)['tail'].s, -26.0))), 'bee_band', clip=inn, a=0.14)      # its underside

        def gloss(p):
            v = view(p)
            q = [(v['tail'].at(f, 0.0, y), r) for u, f, y, r, _ in v['axis'] if 5.0 <= u <= 140.0]
            return smooth_open([(x + v['slip'][0], y + v['slip'][1] - 0.72 * r) for (x, y, _), r in q])
        a.add('body', gloss, FL, stroke=9, clip=inn, a=0.35)
        a.add('body', slid(lambda p: sting(p) if near(p) else None), 'bee_leg', clip=cl)
    a.add('body', lambda p: together([_part_of(p, grow=3.0), oval(0, -286, 110, 106), _head_at(p)]), F, name='bee_all', a=0.0)      # for clips only
    a.add('body', lambda p: nearer(view(p)['thorax'], view(p)['ab']) if view(p)['tail'].c < 0.0 else None, F, name='ab_front', a=0.0)
    a.add('body', lambda p: nearer(view(p)['skull'], view(p)['thorax_low']) if view(p)['body'].c < 0.0 else None, F, name='th_front', a=0.0)
    abdomen(False)

    # ---- thorax: a ball of fluff. It is in the one skin, and painted again over the abdomen, which it shades, and over
    #      the head when her back turns to us
    tufts = [oval(84 * math.cos(r), -286 + 80 * math.sin(r), 20, 17, math.degrees(r)) for r in (math.radians(-200 + k * 26) for k in range(14))]
    for t in tufts:
        a.add('body', t, F, skin='only')
    a.add('body', oval(0, -286, 88, 84), F, name='thorax', skin='only', keys={'breath': oval(0, -286, 91, 87)})

    def thorax(front):
        cl = ('th_front',) if front else ()
        if front:
            a.add('body', oval(0, -290, 118, 112), FS, clip=('head_out',) + cl, a=0.55)
        else:
            a.add('body', oval(-6, -278, 100, 97), 'bee_band', clip='abdomen', a=0.16)
        for t in tufts:
            a.add('body', t, F, clip=cl)
        a.add('body', oval(0, -286, 88, 84), F, clip=cl, keys={'breath': oval(0, -286, 91, 87)})
        a.add('body', pen([(-100, -286, 0), (0, -240, None), (100, -286, 0), (100, -180, 0), (-100, -180, 0)]), FS, clip=('thorax',) + cl, a=0.4)
        for row, (lat, n, off) in enumerate(((-52, 6, 0), (-26, 9, 20), (2, 10, 0), (28, 9, 20))):       # little locks all round it
            for k in range(n):
                lo, la = math.radians(off + 360.0 * k / n), math.radians(lat)
                nrm = (math.cos(lo) * math.cos(la), math.sin(lo) * math.cos(la), math.sin(la))

                def lock(p, nrm=nrm):
                    v = view(p)['body']
                    c = nrm[0] * v.c - nrm[1] * v.s
                    if c < 0.32:
                        return None
                    k = ramp(c, 0.32, 0.6)
                    x, y = 78 * (nrm[0] * v.s + nrm[1] * v.c), -284 + 74 * nrm[2]
                    return pen([(x - 7 * k, y + 6 * k, 0), (x, y - 8 * k, None), (x + 7 * k, y + 6 * k, 0)], closed=False)
                a.add('body', lock, FS, stroke=3.5, clip=cl, a=0.7)
    thorax(False)

    def ruff(clip=None):                                           # a pale collar round the neck
        for k in range(18):
            t = math.tau * k / 18
            for ring, (f, r, s) in enumerate(((36.0, 78.0, 18.0), (54.0, 64.0, 16.0))):
                p3 = (f, r * math.cos(t), -302 + 0.94 * r * math.sin(t))
                nn = (1.3, math.cos(t), math.sin(t))
                a.add('body', lambda p, p3=p3, nn=nn, s=s: _tuft(view(p)['body'], p3, nn, s, s * 0.9, full=0.2), 'bee_fluff', clip=clip)
    ruff()

    # ---- head: a ball that is mostly two dark glossy eyes; small jaws under them; feelers with an elbow
    for nm in ('ant_l', 'ant_r'):
        a.add(nm, lambda p, nm=nm: pen([(*_feeler(p, nm)[0], 0), (*_feeler(p, nm)[1], 10), (*_feeler(p, nm)[2], 0)], closed=False), 'bee_leg', stroke=6.5)
        a.add(nm, lambda p, nm=nm: oval(*_feeler(p, nm)[2], 9.5, 9.5), 'bee_leg')
    skull = pen([(-76, -400, 72), (76, -400, 72), (74, -248, 68), (-74, -248, 68)])
    a.add('head', skull, F, name='head', skin='only')
    a.add('body', lambda p: _head_at(p), F, name='head_out', a=0.0)                      # the head as the body sees it: what the thorax shades
    a.add('head', skull, F)
    a.add('head', pen([(-90, -290, 0), (0, -262, None), (90, -290, 0), (90, -230, 0), (-90, -230, 0)]), FS, clip='head', a=0.45)
    a.add('head', pen([(-58, -384, 14), (0, -398, None), (58, -384, 14), (40, -372, 10), (0, -381, None), (-40, -372, 10)]), FL, clip='head', a=0.55)
    for e, g, cx, cy, rx, ry, rot in (('eye_l', 'glint_l', -41, -326, 32, 46, 7), ('eye_r', 'glint_r', 41, -324, 34, 48, -7)):
        a.add(e, oval(cx, cy, rx + 4, ry + 4, rot), FS, a=0.7, clip='head')
        a.add(e, oval(cx, cy, rx, ry, rot), 'bee_eye', name=e, clip='head')
        a.add(e, oval(cx + 2, cy + ry * 0.5, rx, ry * 0.6, rot), 'bee_eye_light', clip=(e, 'head'), a=0.6)
        a.add(g, oval(cx - rx * 0.3, cy - ry * 0.42, rx * 0.34, ry * 0.26, rot - 20), 'paper', clip=(e, 'head'))
        a.add(g, oval(cx + rx * 0.3, cy + ry * 0.3, rx * 0.14, rx * 0.14), 'paper', clip=(e, 'head'), a=0.8)
        x0, x1, top = cx - rx - 12, cx + rx + 12, cy - ry - 14
        lid = pen([(x0, top, 0), (x1, top, 0), (x1, top + 6, 0), (cx, top + 8, None), (x0, top + 6, 0)])
        shut = pen([(x0, top, 0), (x1, top, 0), (x1, cy + ry * 0.4, 0), (cx, cy + ry + 12, None), (x0, cy + ry * 0.4, 0)])
        half = pen([(x0, top, 0), (x1, top, 0), (x1, cy - ry * 0.3, 0), (cx, cy - ry * 0.1, None), (x0, cy - ry * 0.3, 0)])
        a.add(e, lid, F, clip=(e, 'head'), keys={'blink': shut, 'sleepy': half})
        a.add(e, pen([(x0, top + 6, 0), (cx, top + 8, None), (x1, top + 6, 0)], closed=False), 'bee_band', stroke=5, clip=(e, 'head'),
              keys={'blink': pen([(x0, cy + ry * 0.05, 0), (cx, cy + ry * 0.5, None), (x1, cy + ry * 0.05, 0)], closed=False),
                    'sleepy': pen([(x0, cy - ry * 0.3, 0), (cx, cy - ry * 0.1, None), (x1, cy - ry * 0.3, 0)], closed=False)})
        low = pen([(x0, cy + ry + 18, 0), (x0, cy + ry + 6, 0), (cx, cy + ry + 6, None), (x1, cy + ry + 6, 0), (x1, cy + ry + 18, 0)])
        glad = pen([(x0, cy + ry + 18, 0), (x0, cy + ry * 0.7, 0), (cx, cy + ry * 0.25, None), (x1, cy + ry * 0.7, 0), (x1, cy + ry + 18, 0)])
        a.add(e, low, F, clip=(e, 'head'), keys={'glad': glad})
    M = lambda vs: pen([(x - 158, y, r) for x, y, r in vs])        # noqa: E731
    a.add('mouth', M([(142, -272, 3), (158, -264, None), (174, -272, 3), (158, -255, None)]), 'bee_band', name='bmouth', clip='head',
          keys={'open': M([(142, -274, 6), (158, -280, None), (174, -274, 6), (158, -246, 12)]),
                'round': M([(148, -264, 9), (158, -274, 9), (168, -264, 9), (158, -253, 9)]),
                'wide': M([(136, -274, 4), (158, -269, None), (180, -274, 4), (158, -258, None)]),
                'glad': M([(138, -276, 3), (158, -262, None), (178, -276, 3), (158, -258, None)])})
    a.add('mouth', oval(0, -252, 10, 6), 'tongue', clip=('bmouth', 'head'))
    for sg in (-1, 1):
        a.add('mouth', pen([(sg * 18, -272, 0), (sg * 22, -264, 0)], closed=False), 'bee_band', stroke=4, clip='head')

    # ---- in front of the head and of each other as her back comes round: the thorax over the head, the abdomen over both
    thorax(True)
    ruff('th_front')
    abdomen(True)

    def legs_show(p):                                              # as her back comes round, the abdomen covers the near legs from its tip to its waist
        c = view(p)['body'].c
        return None if c >= 0.0 else outside(_part_of(p, lo=keyed([(0.0, 158.0), (0.42, WAIST_U)], -c)))
    a.add('body', lambda p: legs_show(p) or EVERYWHERE, F, name='legs_show', a=0.0)
    for sp in LEGS:                                                # the legs of the near side, in front of the body
        if sp[0][4] != 'f':
            leg(sp, 'bee_leg', lambda p, side=sp[1]: ramp(lens(p, side), 0.05, 0.3), 'legs_show')
    for sp in LEGS:                                                # the front pair are her hands: they pass in front of the face
        if sp[0][4] == 'f':
            leg(sp, 'bee_leg', lambda p, side=sp[1]: ramp(view(p)['body'].depth(24.0, 34.0 * side), -4.0, 14.0))
    wings(True)
    return a


def _hoop_at(v, u):
    """a hoop of the abdomen anywhere along it, for a line drawn round it: (points, the way they face)"""
    ax = v['axis']
    i = 0
    while i < len(ax) - 2 and ax[i + 1][0] < u:
        i += 1
    k = (u - ax[i][0]) / (ax[i + 1][0] - ax[i][0])
    P0, N0 = _hoop(v, ax[i][0])
    P1, N1 = _hoop(v, ax[i + 1][0])
    mix = lambda A, B: [tuple(p + (q - p) * k for p, q in zip(m, n)) for m, n in zip(A, B)]       # noqa: E731
    return mix(P0, P1), mix(N0, N1)


def _head_at(pose):
    """the head's outline in the body's space (where the pose puts it), for the shade the thorax casts on it"""
    v = view(pose)
    h = pose.get('head', {})
    return oval(h.get('dx', 0.0), -324 + h.get('dy', 0.0), 77 * h.get('sx', 1.0), 77 * h.get('sy', 1.0)) if v else None


def _feeler(pose, nm):
    """a feeler's root, elbow and tip on the head (the head's own space, its middle at x = 0)"""
    h, e, sg = view(pose)['head'], view(pose)['feel'], -1.0 if nm == 'ant_l' else 1.0
    return [(w.at(f, sg * l)[0], -324 + y) for w, f, l, y in ((h, 4, 22, -58), (e, 20, 36, -124), (e, 44, 72, -146))]


def resolve(p):
    """the last step before drawing: a pose that says which way she faces (`yaw`, and `gaze`: how far her neck turns her
    head from where it looks at ease) becomes the pose the drawing takes. The face slides round the head, the head and
    what hangs from her go where the body carries them, and swings that happen along her length are foreshortened."""
    yaw = p.get('yaw', REST_YAW)
    trail = p.get('trail', 0.0)                                   # how far what hangs from her lags behind her own turn
    side = math.sin(math.radians(yaw))
    lo, hi = -82.0 + (NECK[0] + 82.0) * side, 82.0 + (NECK[1] - 82.0) * side
    rel = min(max(wrap(heading(yaw) - yaw) + p.get('gaze', 0.0), lo), hi)
    H = yaw + rel
    v, h = View(yaw), View(H)
    ab = dict(p.get('abdomen', {}))
    t = View(yaw + ab.get('yaw', 0.0) + 0.6 * trail)
    s = {'body': v, 'head': h, 'feel': View(H + 0.5 * trail), 'tail': t, 'abdomen': ab, 'legs': {n[0]: p.get(n[0], {}).get('rot', 0.0) for n in LEGS},
         'splay': {n[0]: p.get(n[0], {}).get('splay', 0.0) for n in LEGS}}
    p['@'] = s
    w0, w1 = v.at(WAIST[0], 0.0, WAIST[1]), t.at(WAIST[0], 0.0, WAIST[1])
    s['slip'] = (w0[0] - w1[0], w0[1] - w1[1])                     # the abdomen swings about its waist
    s['axis'] = _axis(p)
    m = s['axis'][5]
    s['thorax'] = (0.0, -286.0, 46.0 + 54.0 * ramp(-v.c, 0.5, 0.0), 104.0)                       # as balls, to tell who is in front (the first number after
    x, y, d = t.at(m[1], 0.0, m[2])                                # the place is how near; the thorax wins from the side)
    s['ab'] = (x + s['slip'][0], y + s['slip'][1], d + 60.0 * ramp(-v.c, 0.3, 1.0), 97.0)
    x, y, d = v.at(HEAD[0], 0.0, HEAD[1])
    s['skull'], s['thorax_low'] = (x, y, d + 62.0, 84.0), (0.0, -286.0, 0.0, 104.0)

    def add(part, **kw):
        q = dict(p.get(part, {}))
        for k, val in kw.items():
            q[k] = q.get(k, 1.0 if k in ('sx', 'sy') else 0.0) + val
        p[part] = q
    lean = min(max(2.2 * v.s, -1.0), 1.0)                          # a dip of the nose is seen from the side; from the front the
    lean += 0.6 * (1.0 - abs(lean))                                # same number rocks her from side to side
    for part in ('body', 'head'):
        if part in p:
            p[part] = dict(p[part], rot=p[part].get('rot', 0.0) * lean)
    add('head', dx=x, dy=y - HEAD[1])
    splay = min(max(1.6 * h.c, -1.0), 1.0)
    for n in ('ant_l', 'ant_r'):
        if n in p:
            p[n] = dict(p[n], rot=p[n].get('rot', 0.0) * splay)
    for nm, side, L, wd, way in WINGS:                             # a wing on the right of the picture beats the other way
        turn = min(max(-v.at(way[0], way[1] * side)[0] / 40.0, -1.0), 1.0)
        for g in ('', '_g'):
            if nm + g in p:
                p[nm + g] = dict(p[nm + g], rot=p[nm + g].get('rot', 0.0) * turn)
    for n in ('glint_l', 'glint_r'):                              # the lights in her eyes say where she looks
        q = dict(p.get(n, {}))
        q['dx'] = q.get('dx', 0.0) * lean + p.get('eyes', 0.0)
        p[n] = q
    p.update(face(p, H))
    return p


def face(p, H):
    """where the eyes and the mouth go on a head that looks H degrees away from the lens: they slide round the ball and
    thin toward its edge by one rule, so they stay in line. The near eye is drawn further back from the side than it
    would be on a ball, and the mouth stays in sight a little longer: a profile needs an eye and a mouth."""
    out, H = {}, wrap(H)
    sn = math.sin(math.radians(H))
    for n, phi in (('eye_l', -EYE), ('eye_r', EYE), ('mouth', 0.0)):
        at = phi
        if n == 'mouth':
            at -= 26.0 * sn * abs(sn)
        elif phi * sn < 0.0:
            at -= 24.0 * sn * abs(sn)
        c0, a1 = math.cos(math.radians(phi)), math.radians(at + H)
        c = max(math.cos(a1), 0.0) if abs(wrap(at + H)) < 90.0 else 0.0
        c *= ramp(c, 0.0, 0.25)                                    # the last sliver goes: a line at the edge is not an eye
        q = dict(p.get(n, {}))
        rim = math.sin(a1)                                        # and leave at the very edge of the head, not in a cheek
        q['dx'] = q.get('dx', 0.0) + EYE_R * (rim - math.sin(math.radians(phi))) + 16.0 * math.copysign(ramp(abs(rim), 0.8, 1.0), rim)
        q['sx'] = q.get('sx', 1.0) * c / c0
        q['sy'] = q.get('sy', 1.0) * (0.25 + 0.75 * ramp(c, 0.0, 0.3))
        out[n] = q
    return out


NECK = (-104.0, 60.0)          # how far her face may look from where her body faces (degrees; mirrored when she faces left)


def alive(p, t):
    """what no key can hold: the wings beat. A real bee's are a blur; at 30 pictures a second anything faster than about
    eight beats a second plays back as a slow wobble, so they beat at 7.5 and leave a pale trace of where they were"""
    for g, t1 in (('', t), ('_g', t - 1.0 / 30.0)):
        beat = math.sin(t1 * math.tau * 7.5)
        for n, k in (('wing_a', 24.0), ('wing_b', 20.0), ('wing_c', 24.0), ('wing_d', 20.0)):
            q = dict(p.get(n + g, {}))
            q['rot'] = q.get('rot', 0.0) + k * beat
            p[n + g] = q
