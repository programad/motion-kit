"""The snail: one animal drawn for every direction it faces.

Its foot, its neck and its house have a place in space (`motionkit.turn`): the house is a thick disc that stands along
the middle of the animal, so its spiral is on the side, its front and its back are a narrow dome with growth bands over
it, and from behind it hides the head and only the eyes look over it. The head turns on the neck: from the side the
face still looks a little at us. Eyes, lids, mouth and feelers are placed by hand on the head.

Its own space: f ahead (the foot's middle at 0), l to the side (screen right when it faces us, so `_l` parts are at
l < 0 and nearest to us when it faces right), y as drawn (up is negative, the ground is 0).
"""
import math

from motionkit.drawn import Art, pen, oval
from motionkit.rig import smooth_closed, smooth_open
from motionkit.turn import View, keyed, nearer, outline, outside, ramp, seen_line, spot, together, wrap

S, SS, SL = 'snail_skin', 'snail_skin_shade', 'snail_skin_light'
REST_YAW = 82.0
NECK = (-104.0, 60.0)          # how far the face may look from where the body faces (degrees; mirrored when it faces left)
SHELL, R = (-40.0, -178.0), 150.0                              # the house: its middle (f, y) and its radius
THICK = 86.0                                                   # half its thickness; its edge is a soft cushion's
CUSHION = [(THICK * math.sin(math.radians(q)), R * max(1.0 - abs(math.sin(math.radians(q))) ** 2.5, 0.0) ** (1 / 2.5)) for q in range(-80, 81, 10)]   # (l, radius)
FOOT = [(-252, 4, 5), (-206, 26, 13), (-140, 46, 24), (-50, 60, 31), (50, 64, 34), (130, 58, 30), (190, 38, 19)]     # (f, half width, half height)
TUBE = [(-30, 66, 186, 56), (-74, 86, 182, 47), (-112, 98, 187, 45), (-146, 100, 199, 53), (-180, 102, 197, 54), (-206, 118, 183, 38)]   # the neck: (y, back, front, half width)
HEAD_F, FACE_R = 148.0, 44.0                                   # the middle of the head, and how far from it the face slides
EYES = [('l', -1, 22.0, -178.0, 50.0, -312.0, 18.0, 25.0), ('r', 1, 20.0, -180.0, 48.0, -322.0, 18.0, 28.0)]   # side, root (l, y), tip (l, y, how far the farther one leans ahead), ball


_FINE = [(f, keyed([(q[0], q[1]) for q in FOOT], f), keyed([(q[0], q[2]) for q in FOOT], f)) for f in [-252, -240] + list(range(-226, 191, 26))]


def heading(yaw):
    """where its face looks when its body faces yaw and the neck is at ease"""
    return yaw - 52.0 * math.sin(math.radians(yaw))


def view(pose):
    """the directions of a pose, worked out once (`resolve`)"""
    return pose.get('@') or resolve(dict(pose))['@']


def _foot(pose, lo=-999.0, hi=999.0, grow=0.0):
    """the outline of the foot, or of a stretch of it (it breathes: longer and lower)"""
    v, br = view(pose)['body'], pose.get('keys', {}).get('breath', 0.0)
    return outline([v.slab(f * (1.0 + 0.035 * br), -h * (1.0 - 0.06 * br), 34.0 if w > 5 else 3.0, w, h * (1.0 - 0.06 * br))
                    for f, w, h in _FINE if lo <= f <= hi], grow=grow)


def _tube(pose, grow=0.0):
    """the neck and the head as one soft outline: each height is an oval slice"""
    v = view(pose)['body']
    L, R_ = [], []
    for y, a, b, w in TUBE:
        x, yy, _ = v.at((a + b) / 2.0, 0.0, y)
        half = math.hypot((b - a) / 2.0 * v.s, w * v.c) + grow
        L.append((x - half, yy))
        R_.append((x + half, yy))
    top = v.at(HEAD_F + 2.0, 0.0, -216.0 - grow)[:2]
    return smooth_closed(R_ + [top] + L[::-1])


def _house(pose, grow=0.0):
    """the outline of the house"""
    v = view(pose)['body']
    return outline([v.slab(SHELL[0], SHELL[1], r, 9.0, r - 3.0, 0.92 * l) for l, r in CUSHION], grow=grow)


def _side_l(r):
    """how far to the side the house's flank stands at a distance r from its middle"""
    return THICK * max(1.0 - (min(r, R) / R) ** 2.5, 0.0) ** (1 / 2.5)


def _coil(side):
    """the spiral on one flank: its points and the way the flank faces at each"""
    P, N = [], []
    for k in range(46):
        th = math.radians(60 + k * 25)
        r = (R - 12) * (1 - k / 50.0) ** 1.25
        l = _side_l(r)
        slope = (_side_l(r - 2.0) - _side_l(r + 2.0)) / 4.0
        P.append((SHELL[0] + 6 + r * math.cos(th), side * l, SHELL[1] + r * math.sin(th)))
        N.append((slope * math.cos(th), side, slope * math.sin(th)))
    return P, N


def _band(deg):
    """a growth band over the house's edge: from one flank to the other"""
    P, N = [], []
    for l, r in CUSHION[2:-2]:
        th = math.radians(deg) + 0.0022 * (R - r)
        r = r - 3.0
        i = l / THICK
        P.append((SHELL[0] + r * math.cos(th), l, SHELL[1] + r * math.sin(th)))
        N.append((math.cos(th) * (1.0 - i * i), i * 1.2, math.sin(th) * (1.0 - i * i)))
    return P, N


COILS = [_coil(s) for s in (-1, 1)]
TICKS = [_band(190 + k * 20) for k in range(10)]


def _root(pose, eye):
    """where a stalk grows out of the head (the drawing's own units)"""
    v, h = view(pose)['body'], view(pose)['head']
    _, sg, rl, ry, *_ = eye
    x, y, _ = v.at(HEAD_F, 0.0, ry)
    return x + h.at(4.0, sg * rl)[0], y


def _tip(pose, eye):
    """where its eye is: at the end of the stalk, or drawn in when it is shy"""
    v, h = view(pose)['body'], view(pose)['tips']
    _, sg, rl, ry, tl, ty, tf, _r = eye
    x, y, _ = v.at(HEAD_F, 0.0, ty)
    dx, dy, _ = h.at(tf * sg * h.s, sg * tl)                       # so from the side one stands clear of the other
    x, y = x + dx, y + 0.4 * dy
    shy = min(max(pose.get('keys', {}).get('shy', 0.0), 0.0), 1.0)
    a, b = _root(pose, eye)
    return x + (a - x) * 0.6 * shy, y + (b - y) * 0.6 * shy


def _stalk(pose, eye, grow=0.0):
    """a stalk's outline, a little thicker at its root"""
    (x, y), (tx, ty) = _root(pose, eye), _tip(pose, eye)
    d = math.hypot(tx - x, ty - y) or 1.0
    nx, ny = -(ty - y) / d, (tx - x) / d
    a, b = 13.0 + grow, 8.5 + grow
    return pen([(x - nx * a, y - ny * a, 8), (x + nx * a, y + ny * a, 8), (tx + nx * b, ty + ny * b, 8), (tx - nx * b, ty - ny * b, 8)])


def _near(pose, side):
    """is this stalk the nearer of the two? They change places when they are furthest apart, facing us or away"""
    return -side * view(pose)['head'].s >= 0.0


def snail():
    """the snail's drawing"""
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('body', 'root', pivot=(0, 0))                          # the foot on the ground
    a.part('shell', 'body', pivot=lambda p: (SHELL[0] * view(p)['body'].s, -70.0))
    a.part('head', 'body', pivot=lambda p: (HEAD_F * 0.76 * view(p)['body'].s, -40.0))      # the neck and the head: one soft tube
    a.bend('head', lambda p: ((112.0 * view(p)['body'].s, -40.0), (HEAD_F * view(p)['body'].s, -200.0)))
    for e in EYES:                                                # the stalks are rooted well inside the head, so they can lean
        a.part('stalk_' + e[0], 'head', pivot=lambda p, e=e: _root(p, e))      # and slide and never leave it
        a.part('eye_' + e[0], 'stalk_' + e[0], pivot=(0, e[5]))
        a.part('pupil_' + e[0], 'eye_' + e[0], pivot=(0, e[5]))
    for nm, sg in (('feel_a', -1), ('feel_b', 1)):
        a.part(nm, 'head', pivot=lambda p, sg=sg: _feeler(p, sg)[0])
    a.part('mouth', 'head', pivot=(0, -112))

    def ground(p):
        v = view(p)['body']
        return oval(-20 * v.s, 2 - 2.0 * v.c, math.hypot(216 * v.s, 74 * v.c), 13 + 5 * abs(v.c))
    a.add('shadow', ground, 'shadow', a=0.15)

    # ---- the house: painted before the animal, and again after its head once its back turns to us
    def house(front):
        cl = ('sh_front', 'sh_floor') if front else ()
        inn = (('shell',) + cl)
        if front:
            a.add('shell', lambda p: _house(p, 9.0), SS, clip=('head',) + cl, a=0.5)          # its shade on the neck
        a.add('shell', lambda p: _house(p, 4.0), 'snail_shell_dark', clip=cl)
        a.add('shell', _house, 'snail_shell', clip=cl, name=None if front else 'shell')

        def low(p):
            v = view(p)['body']
            x, y, _ = v.at(*[SHELL[0], 0.0, SHELL[1]])
            return pen([(x - 190, y + 34, 0), (x, y + 98, None), (x + 190, y + 34, 0), (x + 190, y + 170, 0), (x - 190, y + 170, 0)])
        a.add('shell', low, 'snail_shell_dark', clip=inn, a=0.55)
        for P, N in TICKS:
            a.add('shell', lambda p, P=P, N=N: seen_line(view(p)['body'], P, N, 0.04), 'snail_shell_band', stroke=7, clip=inn, a=0.8)
        for P, N in COILS:
            a.add('shell', lambda p, P=P, N=N: seen_line(view(p)['body'], P, N, 0.16),
                  'snail_shell_dark', stroke=11, clip=inn)
            a.add('shell', lambda p, P=P, N=N: seen_line(view(p)['body'], P[:34], N[:34], 0.22, off=(2.0, -3.0)),
                  'snail_shell_light', stroke=3.5, clip=inn, a=0.8)

        def shine(p, k):
            x0, y0 = _house(p).pts.min(axis=0)
            x1, _ = _house(p).pts.max(axis=0)
            w = (x1 - x0) / 300.0
            q = (oval(x0 + 98 * w, y0 + 66, 46 * w, 20, -34 * w), oval(x0 + 58 * w, y0 + 112, 10 * w, 16, -20 * w))[k]
            return q
        a.add('shell', lambda p: shine(p, 0), 'snail_shell_light', clip=inn, a=0.6)
        a.add('shell', lambda p: shine(p, 1), 'paper', clip=inn, a=0.5)
    house(False)

    # ---- eye stalks: each grows out of the head, painted as ONE outline with the head (a merge of its own, so the
    #      corner where it leaves the head is filled by a curve) and never with the other stalk: two stalks that come
    #      close must stay two, so the nearer one lays a thin shade on the farther one
    def eye(e, near):
        nm, sg, _, ry, _, ty, _, r = e
        st, ey, pu, g = 'stalk_' + nm, 'eye_' + nm, 'pupil_' + nm, f'stalk_{nm}{int(near)}'
        on = lambda fn: (lambda p: fn(p) if _near(p, sg) == near else None)      # noqa: E731
        ball = oval(0, ty, r + 5, r + 5)
        see = lambda p, k=1.0: k if _near(p, sg) == near else 0.0                 # noqa: E731
        if near:
            other = 'far_l' if nm == 'r' else 'far_r'
            a.add(st, on(lambda p: _stalk(p, e, 5.0)), SS, clip=other)
            a.add(ey, on(lambda p: oval(0, ty, r + 10, r + 10)), SS, clip=other)
        a.add(st, on(lambda p: _stalk(p, e)), S, skin='only', group=g)
        a.add(ey, on(lambda p: ball), S, skin='only', group=g)
        a.add('head', on(_tube), S, skin='only', group=g)
        a.skin(S, 12, group=g)
        if not near:                                              # what the nearer one's shade may fall on
            a.add(st, on(lambda p: together([_stalk(p, e), oval(_tip(p, e)[0], _tip(p, e)[1], r + 5, r + 5)])), S, name='far_' + nm, a=0.0)

        def white(p):                                             # the eye looks where the head does: it slides off the ball as that turns away
            H = wrap(view(p)['head'].yaw)
            k = keyed([(0, 1.0), (50, 1.0), (90, 0.62), (128, 0.0)], abs(H))
            return oval(math.copysign((r + 3.0) * (1.0 - k), H), ty, (r + 0.0) * k, r * (0.4 + 0.6 * ramp(k, 0.0, 0.5))) if k > 0.02 else None
        w = f'w{nm}{int(near)}'
        a.add(ey, white, 'paper', name=w, a=see)
        a.add(ey, oval(0, ty + r * 0.9, r * 1.1, r * 0.4), 'snail_frill', clip=w, a=see)
        a.add(pu, oval(0, ty + 1, r * 0.55, r * 0.6), 'pupil', clip=w, a=see)
        a.add(pu, oval(-5, ty - r * 0.25, r * 0.2, r * 0.2), 'paper', clip=w, a=see)
        x0, x1, top = -r - 10, r + 10, ty - r - 10
        lid = pen([(x0, top, 0), (x1, top, 0), (x1, top + 6, 0), (0, top + 8, None), (x0, top + 6, 0)])
        shut = pen([(x0, top, 0), (x1, top, 0), (x1, ty + r * 0.4, 0), (0, ty + r + 10, None), (x0, ty + r * 0.4, 0)])
        half = pen([(x0, top, 0), (x1, top, 0), (x1, ty - r * 0.2, 0), (0, ty, None), (x0, ty - r * 0.2, 0)])
        a.add(ey, lid, S, clip=w, keys={'blink': shut, 'sleepy': half}, a=see)
        arc = pen([(x0, ty + r * 0.05, 0), (0, ty + r * 0.55, None), (x1, ty + r * 0.05, 0)], closed=False)
        a.add(ey, pen([(x0, top + 6, 0), (0, top + 8, None), (x1, top + 6, 0)], closed=False), 'snail_mouth', stroke=4.5, clip=w, a=see,
              keys={'blink': arc, 'sleepy': pen([(x0, ty - r * 0.2, 0), (0, ty, None), (x1, ty - r * 0.2, 0)], closed=False)})
    for e in EYES:
        eye(e, False)
    for e in EYES:
        eye(e, True)

    def feelers(front):
        for nm, sg in (('feel_a', -1), ('feel_b', 1)):
            def horn(p, sg=sg):
                (x, y), (tx, ty), d = _feeler(p, sg)
                if (d > 0.0) != front:
                    return None
                L = math.hypot(tx - x, ty - y) or 1.0
                nx, ny = -(ty - y) / L, (tx - x) / L
                return pen([(x - 7 * nx, y - 7 * ny, 6), (x + 7 * nx, y + 7 * ny, 6), (tx + 5 * nx, ty + 5 * ny, 5), (tx - 5 * nx, ty - 5 * ny, 5)])
            if front:                                             # it stands off the face: a little shade under it
                a.add(nm, lambda p, h=horn: h(p) and h(p).with_pts(h(p).pts + (2.0, 6.0)), SS, clip='head', a=0.7)
            a.add(nm, horn, S)
            a.add(nm, lambda p, sg=sg: oval(*_feeler(p, sg)[1], 7.5, 7.5) if (_feeler(p, sg)[2] > 0.0) == front else None, SL)
    feelers(False)
    a.skin(S, 16)

    # ---- the foot: long and low, a pointed tail, a frill of pale scallops where it meets the ground
    a.add('body', _foot, S, name='foot', skin='only')
    a.add('head', _tube, S, name='head', skin='only')
    n = 26
    for k in range(n):
        th = math.tau * (k + 0.5) / n
        c, s = math.cos(th), math.sin(th)
        f, l = -22.0 + 214.0 * math.copysign(abs(c) ** 0.8, c), 66.0 * math.copysign(abs(s) ** 0.7, s)
        l *= keyed([(-240, 0.3), (-150, 0.85), (-60, 1.0), (120, 1.0), (195, 0.8)], f)

        def scallop(p, f=f, l=l, nf=c * 66.0, nl=s * 214.0, k=k):
            v, br = view(p)['body'], p.get('keys', {}).get('breath', 0.0)
            L = math.hypot(nf, nl)
            q = ramp((nf * v.c - nl * v.s) / L, -0.05, 0.3)
            if q < 0.03:
                return None
            x, y, _ = v.at(f * (1.0 + 0.035 * br), l, -4.0)
            return oval(x + (3 if k % 2 else -3) * br * v.s, y + 5 * (1 - q), 21 * math.hypot(v.s * nl / L, v.c * nf / L) * q + 7 * q, 9 * q)
        a.add('body', scallop, 'snail_frill')

    def under(p):
        v = view(p)['body']
        return pen([(-290, -28 - 6 * v.c, 0), (0, -15 + 4 * v.c, None), (290, -28 - 6 * v.c, 0), (290, 40, 0), (-290, 40, 0)])
    a.add('body', under, SS, clip='foot', a=0.45)
    for f, y in ((-190, -20), (-150, -29), (-104, -26), (140, -34), (168, -24)):
        for sg in (-1, 1):
            w = keyed([(q[0], q[1]) for q in FOOT], f)
            a.add('body', lambda p, f=f, y=y, sg=sg, w=w: spot(view(p)['body'], (f, sg * w * 0.9, y), (0.0, sg, -0.5), 5, 3.8), SS, clip='foot', a=0.7)

    # ---- neck and head: the face is low on it
    def base(p):
        q = _tube(p).pts
        x0, x1 = q[:, 0].min(), q[:, 0].max()
        return pen([(x0 - 20, -92, 0), ((x0 + x1) / 2 + 14 * view(p)['body'].s, -58, None), (x1 + 20, -100, 0), (x1 + 20, 0, 0), (x0 - 20, 0, 0)])
    a.add('body', lambda p: outside(_foot(p)), S, name='off_foot', a=0.0)
    a.add('head', base, SS, clip=('head', 'off_foot'), a=0.4)      # the neck is in the shade of the head, down to where the foot begins

    def lit(p):                                                   # a lighter band down its left edge, where the light comes from
        v = view(p)['body']
        out = []
        for y, b, f, w in TUBE[2:5]:
            x, yy, _ = v.at((b + f) / 2.0, 0.0, y)
            out.append((x - math.hypot((f - b) / 2.0 * v.s, w * v.c) + 15.0, yy))
        return smooth_open(out)
    a.add('head', lit, SL, stroke=13, clip='head', a=0.5)
    for y in (-78, -98):                                          # creases at the back of the neck
        P, N = [], []
        for k in range(13):
            th = math.radians(98 + k * 13.7)
            P.append((136 + 50 * math.cos(th), 50 * math.sin(th), y - 5 * math.sin(math.pi * k / 12.0)))
            N.append((math.cos(th), math.sin(th), 0.0))
        a.add('head', lambda p, P=P, N=N: seen_line(view(p)['body'], P, N, 0.1), SS, stroke=3.5, a=0.6, clip='head')

    # ---- the mouth, and the short lower feelers
    M = lambda vs: pen([(x - 176, y, r) for x, y, r in vs])        # noqa: E731
    a.add('mouth', M([(158, -118, 3), (176, -110, None), (192, -120, 3), (176, -100, None)]), 'snail_mouth', name='smouth', clip='head',
          keys={'open': M([(158, -120, 6), (176, -126, None), (192, -122, 6), (176, -90, 12)]),
                'round': M([(166, -111, 9), (176, -121, 9), (186, -111, 9), (176, -100, 9)]),
                'wide': M([(152, -121, 4), (176, -116, None), (198, -123, 4), (176, -104, None)]),
                'glad': M([(154, -122, 3), (176, -106, None), (194, -124, 3), (176, -102, None)])})
    a.add('mouth', oval(0, -96, 10, 6), 'tongue', clip=('smouth', 'head'))
    feelers(True)

    # ---- the house again, in front of the neck and the head as its back comes round (never over the foot it sits on)
    a.add('body', lambda p: nearer(view(p)['skull'], view(p)['house']) if view(p)['body'].c < 0.0 else None, S, name='sh_front', a=0.0)
    a.add('body', lambda p: outside(_foot(p, hi=60.0)), S, name='sh_floor', a=0.0)
    house(True)
    return a


def _feeler(pose, sg):
    """a lower feeler: its root and its tip on the face, and how near it is"""
    v, h = view(pose)['body'], view(pose)['head']
    x, y, _ = v.at(HEAD_F, 0.0, -141.0)
    shy = min(max(pose.get('keys', {}).get('shy', 0.0), 0.0), 1.0)
    k = 1.0 - 0.7 * shy
    r = h.at(34.0, sg * 20.0)
    t = h.at(34.0 + 34.0 * k, sg * (20.0 + 16.0 * k))
    return (x + r[0], y + (0 if sg < 0 else 3)), (x + t[0], y + (10 if sg < 0 else 13) * k), r[2]


def resolve(p):
    """the last step before drawing: a pose that says which way it faces (`yaw`, and `gaze`: how far the neck turns the
    head from where it looks at ease) becomes the pose the drawing takes. The face slides round the head, the eyes go to
    the ends of their stalks, and moves along its length are foreshortened."""
    yaw = p.get('yaw', REST_YAW)
    v = View(yaw)
    lo, hi = -82.0 + (NECK[0] + 82.0) * v.s, 82.0 + (NECK[1] - 82.0) * v.s
    H = yaw + min(max(wrap(heading(yaw) - yaw) + p.get('gaze', 0.0), lo), hi)
    h = View(H)
    trail = p.get('trail', 0.0)                                   # how far what is loose lags behind the turn: the ends of the stalks
    p['@'] = {'body': v, 'head': h, 'tips': View(H + 0.55 * trail)}
    x, y, d = v.at(HEAD_F, 0.0, -150.0)
    p['@']['skull'] = (x, y, d + 90.0 * ramp(-v.c, 0.55, 0.0) - 30.0 * ramp(-v.c, 0.5, 1.0), 64.0)      # as balls, to tell who is in front
    x, y, d = v.at(SHELL[0], 0.0, SHELL[1])
    p['@']['house'] = (x, y, d, R)
    lean = min(max(1.8 * v.s, -1.0), 1.0)
    side = lean + 0.35 * (1.0 - abs(lean))                         # a nod is seen from the side; from the front the same number is a small sway

    def scale(part, k, props):
        if part in p:
            q = dict(p[part])
            for n in props:
                if n in ('sx', 'sy'):
                    q[n] = 1.0 + (q.get(n, 1.0) - 1.0) * k
                else:
                    q[n] = q.get(n, 0.0) * k
            p[part] = q
    scale('head', side, ('rot', 'bend', 'dx'))
    scale('shell', side, ('rot', 'dx'))
    scale('body', abs(v.s), ('sx',))
    scale('body', side, ('rot',))
    a, b = p.get('stalk_l', {}).get('rot', 0.0), p.get('stalk_r', {}).get('rot', 0.0)
    splay, fwd = (b - a) / 2.0 * min(max(1.25 * h.c, -1.0), 1.0), (b + a) / 2.0 * side
    for n, r in (('stalk_l', fwd - splay), ('stalk_r', fwd + splay)):
        p[n] = dict(p.get(n, {}), rot=r)
    for n in ('feel_a', 'feel_b'):
        scale(n, min(max(1.8 * h.s, -1.0), 1.0), ('rot',))
    lead = p.get('eyes', 0.0)
    for e in EYES:                                                # the eye goes to the end of its stalk; the pupil looks where the head does
        tx, ty = _tip(p, e)
        q = dict(p.get('eye_' + e[0], {}))
        q['dx'], q['dy'] = q.get('dx', 0.0) + tx, q.get('dy', 0.0) + ty - e[5]
        p['eye_' + e[0]] = q
        q = dict(p.get('pupil_' + e[0], {}))
        Hw = wrap(H)
        w = keyed([(0, 1.0), (50, 0.88), (90, 0.5), (125, 0.05)], abs(Hw))
        q['dx'] = q.get('dx', 0.0) * lean + lead + e[7] * keyed([(0, 0.0), (45, 0.24), (90, 0.75), (125, 1.0)], abs(Hw)) * math.copysign(1.0, Hw)
        q['sx'] = q.get('sx', 1.0) * w
        p['pupil_' + e[0]] = q
    q, Hw = dict(p.get('mouth', {})), wrap(H)                      # the mouth slides round the front of the head
    sn = math.sin(math.radians(Hw))
    a1 = math.radians(Hw - 22.0 * sn * abs(sn))
    c = max(math.cos(a1), 0.0) if abs(Hw) < 150.0 else 0.0
    c *= ramp(c, 0.0, 0.25)
    x, y, _ = v.at(HEAD_F, 0.0, 0.0)
    q['dx'] = q.get('dx', 0.0) + x + FACE_R * math.sin(a1)
    q['dy'] = q.get('dy', 0.0) + y + 4.0 * c
    q['sx'] = q.get('sx', 1.0) * c * 1.12
    q['sy'] = q.get('sy', 1.0) * (0.25 + 0.75 * ramp(c, 0.0, 0.3))
    p['mouth'] = q
    return p
