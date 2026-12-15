"""Mascots: an original brand mascot in one call, so a film does not draw one in its cast.py every time.

    from motionkit import mascots
    a = mascots.mascot(ctx, 960, 800, 1.0, shape='drop', expr='happy', gesture='wave', t=t, color='primary')
    a['hand']                                   # where the carrying hand is, in the caller's coordinates (for a prop)
    mascots.mascot(ctx, x, 800, 1.0, 'bean', walk=x - x0, t=t)          # planted feet: the phase comes from distance
    mascots.mascot(ctx, 960, 800, 1.0, 'ghost', gesture=mascots.gesture_at([(0, 'idle'), (2.0, 'cheer')], t), t=t)

    python -m motionkit.mascots out/mascots.png # the review sheets (shapes, expressions, gestures, accessories, gaits,
                                                # pairs) on the flat and the sticker brand, one of every style in
                                                # styles/, and the checks

x, y is the ground point between the feet; s=1 is about 250 px tall. A body is one path function from SHAPES; the
attach points (face, shoulders, hips, top, crown, ears, neck) are MEASURED on that path, so a limb, a hat or a
scarf always lands on the body. Every design here is a plain geometric shape: original and generic.
"""
import bisect, math, os, sys
import cairo
from . import core as C
from . import look, faces, style

LEG = 50            # px from the ground to the bottom of a standing body
HAND = 14           # mitten radius
STRIDE = 80        # px a walk covers in one full cycle (both feet)
RUN = dict(stride=170, lift=44, stance=0.34)             # a run: longer steps, both feet in the air between them
FOOT_GAP = 32       # px each walking foot stands out from the middle, so the legs never cross
# a walk: the foot lifts (px), the body sinks on each contact (dip, px), leans over the planted foot (shift px, roll rad)
# and squashes a little; the swinging foot rolls (pitch, rad); the arms follow `lag` of a cycle behind the legs
WALK = dict(stride=STRIDE, lift=32, stance=0.5, dip=8.0, shift=8.0, roll=0.045, squash=0.03, pitch=0.5, lag=0.06)
BREATH = 1.0        # how deep a mascot breathes at rest (0: not at all); `mascot(breath=)` sets it for one
EASE = 0.45         # seconds a gesture change takes
SITS = ('sit', 'sleep')                                     # the gestures that sit on the ground
SIT_EASE = 1.35     # sitting down and getting up take this many times EASE: the whole body moves, and a hand comes all the way down


# ---------- the bodies: each is ONE path, origin at the bottom centre, y up is negative ----------
def _blob(ctx, t=0.0):
    ctx.new_sub_path(); ctx.move_to(0, 0)
    ctx.curve_to(72, 0, 104, -34, 100, -92); ctx.curve_to(96, -160, 58, -196, -6, -194)
    ctx.curve_to(-66, -192, -106, -150, -102, -86); ctx.curve_to(-98, -28, -66, 0, 0, 0); ctx.close_path()

def _drop(ctx, t=0.0):
    ctx.new_sub_path(); ctx.move_to(8, -226)
    ctx.curve_to(26, -168, 96, -136, 96, -78); ctx.curve_to(96, -28, 52, 0, 0, 0)
    ctx.curve_to(-52, 0, -96, -28, -96, -78); ctx.curve_to(-96, -138, -22, -160, 8, -226); ctx.close_path()

def _bean(ctx, t=0.0):
    ctx.new_sub_path(); ctx.move_to(0, 0)
    ctx.curve_to(60, 0, 88, -34, 84, -84); ctx.curve_to(80, -116, 64, -122, 70, -156)
    ctx.curve_to(74, -204, 40, -226, -4, -224); ctx.curve_to(-58, -222, -88, -184, -84, -128)
    ctx.curve_to(-82, -96, -92, -84, -90, -56); ctx.curve_to(-88, -18, -52, 0, 0, 0); ctx.close_path()

def _box(ctx, t=0.0):
    C.rrect(ctx, -100, -180, 200, 180, 40)

def _bumps(ctx, pts, bulge):
    """ONE closed outline through pts with a round bump between each two (a cloud, a rosette): no inner lines"""
    ctx.new_sub_path(); ctx.move_to(*pts[0])
    cx, cy = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
    for i in range(len(pts)):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
        d = math.hypot(x1 - x0, y1 - y0)
        nx, ny = (y1 - y0) / d, -(x1 - x0) / d
        if nx * ((x0 + x1) / 2 - cx) + ny * ((y0 + y1) / 2 - cy) < 0:
            nx, ny = -nx, -ny
        k = bulge[i] if isinstance(bulge, (list, tuple)) else bulge
        ctx.curve_to(x0 + nx * d * k, y0 + ny * d * k, x1 + nx * d * k, y1 + ny * d * k, x1, y1)
    ctx.close_path()

def _cloud(ctx, t=0.0):
    _bumps(ctx, [(-96, -22), (-112, -84), (-70, -142), (-8, -178), (62, -164), (106, -106), (100, -22), (40, -4), (-36, -4)],
           (0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.32, 0.2, 0.32))

def _flame(ctx, t=0.0):
    ctx.new_sub_path(); ctx.move_to(-14, -236)
    ctx.curve_to(4, -196, 44, -180, 50, -150); ctx.curve_to(62, -164, 66, -180, 62, -196)
    ctx.curve_to(96, -160, 104, -110, 98, -74); ctx.curve_to(90, -26, 50, 0, 0, 0)
    ctx.curve_to(-54, 0, -98, -30, -98, -84); ctx.curve_to(-98, -150, -30, -170, -14, -236); ctx.close_path()

def _star(ctx, t=0.0):
    C.star_path(ctx, 0, -112, 128, 78)

def _egg(ctx, t=0.0):
    ctx.new_sub_path(); ctx.move_to(0, 0)
    ctx.curve_to(64, 0, 98, -40, 94, -100); ctx.curve_to(90, -170, 46, -216, 0, -216)
    ctx.curve_to(-46, -216, -90, -170, -94, -100); ctx.curve_to(-98, -40, -64, 0, 0, 0); ctx.close_path()

def _ghost(ctx, t=0.0):
    k = 7 * math.sin(C.TAU * 0.4 * t)                                    # the hem ripples sideways, the body does not bob
    ctx.new_sub_path(); ctx.move_to(-94, -8)
    ctx.line_to(-94, -110); ctx.curve_to(-94, -238, 94, -238, 94, -110); ctx.line_to(94, -8)
    for i in range(3):
        x1 = 94 - (i + 1) * 62.67
        ctx.curve_to(x1 + 52 + k, 22, x1 + 10 + k, 22, x1, -8)
    ctx.close_path()

def _leaf(ctx, t=0.0):
    ctx.new_sub_path(); ctx.move_to(22, -232)
    ctx.curve_to(96, -190, 112, -86, 60, -22); ctx.curve_to(34, 4, -30, 6, -58, -20)
    ctx.curve_to(-116, -78, -92, -196, 22, -232); ctx.close_path()

def _bolt(ctx, t=0.0):
    C.poly(ctx, [(54, -236), (-72, -112), (-14, -98), (-50, 0), (116, -134), (50, -146), (104, -236)])

def _badge(ctx, t=0.0):
    _bumps(ctx, [(100 * math.cos(i * C.TAU / 10 + 0.314), -112 + 100 * math.sin(i * C.TAU / 10 + 0.314)) for i in range(10)], 0.42)

# name: path, face (x, y, radius), shoulder y, hip y, floats (no legs)
SHAPES = {
    'blob':  dict(path=_blob,  face=(0, -108, 76), sh=-92,  hip=-16),
    'drop':  dict(path=_drop,  face=(0, -84, 72),  sh=-70,  hip=-14),
    'bean':  dict(path=_bean,  face=(-4, -150, 60), sh=-92, hip=-16),
    'box':   dict(path=_box,   face=(0, -98, 76),  sh=-84,  hip=-14),
    'cloud': dict(path=_cloud, face=(0, -92, 70),  sh=-76,  hip=-20, floats=True),
    'flame': dict(path=_flame, face=(0, -88, 72),  sh=-72,  hip=-14),
    'star':  dict(path=_star,  face=(0, -106, 54), sh=-136, hip=-44, hip_x=44),
    'egg':   dict(path=_egg,   face=(0, -112, 70), sh=-90,  hip=-16),
    'ghost': dict(path=_ghost, face=(0, -128, 72), sh=-96,  hip=-30, floats=True),
    'leaf':  dict(path=_leaf,  face=(4, -112, 62), sh=-96,  hip=-18),
    'bolt':  dict(path=_bolt,  face=(22, -124, 40), sh=-118, hip=-30, hip_x=9, hip_cx=-26),
    'badge': dict(path=_badge, face=(0, -112, 70), sh=-100, hip=-16),
}
GESTURES = ('idle', 'wave', 'point_r', 'point_l', 'cheer', 'shrug', 'think', 'facepalm', 'clap', 'hold', 'thumbs',
            'sit', 'sleep', 'dance', 'hold_up', 'push', 'hips', 'cover')
ACCESSORIES = ('hat', 'cap', 'headphones', 'glasses', 'bowtie', 'scarf', 'antenna', 'crown', 'cape')
TOPS = ('tuft', 'sprout', 'ears', 'horns')
MARKS = ('belly', 'spots', 'stripes', 'cheeks')
EMOTES = ('?', '!', 'heart', 'zzz', 'sweat', 'bulb', 'note', 'anger')

_scratch = cairo.Context(cairo.ImageSurface(cairo.FORMAT_A8, 1, 1))
_cache = {}


def _inside(name, x, y):
    _scratch.new_path(); SHAPES[name]['path'](_scratch, 0.0)
    return _scratch.in_fill(x, y)


def _span(name, y):
    """(left, right) of the body at height y, measured on its path"""
    _scratch.new_path(); SHAPES[name]['path'](_scratch, 0.0)
    xs = [x for x in range(-170, 171, 2) if _scratch.in_fill(x, y)]
    return (xs[0], xs[-1]) if xs else (0, 0)


def attach(shape):
    """the attach points of a shape, measured once on its path: face, shoulders, hips, top, crown, ears, neck"""
    if shape in _cache:
        return _cache[shape]
    d = SHAPES[shape]
    fx, fy, fr = d['face']
    _scratch.new_path(); d['path'](_scratch, 0.0)
    top = next(y for y in range(-320, 0) if _scratch.in_fill(fx, y))
    l, r = _span(shape, d['sh'])
    hl, hr = _span(shape, d['hip'])
    hcx = d.get('hip_cx', (hl + hr) / 2)
    hx = d.get('hip_x', min((hr - hl) * 0.26, 40))
    yc = top + 0.3 * (fy - top)                          # where a hat sits: the first height wide enough to carry one,
    for yy in range(top + 6, int(fy - 0.5 * fr)):        # never lower than the brows
        l2, r2 = _span(shape, yy)
        if r2 - l2 >= 84:
            yc = max(yc, yy) if yy - top < 26 else yy
            break
    else:
        yc = fy - 0.5 * fr
    cl, cr = _span(shape, yc)
    el, er = _span(shape, fy)
    ny = min(fy + fr * 1.08, -16)
    nl, nr = _span(shape, ny)
    a = dict(face=(fx, fy, fr), top=(fx, top), floats=d.get('floats', False),
             sh=((l + 9, d['sh']), (r - 9, d['sh'])), hips=((hcx - hx, d['hip']), (hcx + hx, d['hip'])),
             crown=((cl + cr) / 2, yc, max(30, (cr - cl) / 2)), ears=(el, er, fy), neck=(nl, nr, ny))
    reach = [(fx + 0.36 * fr, fy - 0.5 * fr), (fx - 0.36 * fr, fy - 0.5 * fr), (r + 2, d['hip'] - 16), (l - 2, d['hip'] - 16), (max(-hl, hr) + 14, -46), (-max(-hl, hr) - 14, -46), (fx + 0.12 * fr, fy - 0.3 * fr), (fx + fr, fy + 0.62 * fr), (fx - HAND - 2, _clap_y(fx, fy, fr)), (fx + HAND + 2, _clap_y(fx, fy, fr))]
    a['hipw'] = max(-hl, hr)
    a['turn'] = 0.0                                      # how far the face can slide sideways and keep both eyes on the body
    for dd in range(1, int(0.26 * fr)):
        if all(_inside(shape, fx + sg * (dd + 0.52 * fr), fy + yy) for sg in (-1, 1) for yy in (-0.28 * fr, 0.1 * fr)):
            a['turn'] = dd
    a['w'] = max(max(-_span(shape, yy)[0], _span(shape, yy)[1]) for yy in range(-200, 0, 12))
    a['arm'] = max([96] + [1.06 * math.hypot(px - sx, py - sy) for px, py in reach for sx, sy in ((l + 9, d['sh']), (r - 9, d['sh']))
                           if (px - fx) * (sx - fx) > 0 or abs(px - fx) < 0.2 * fr])        # long enough to reach the face and to clap
    _cache[shape] = a
    return a


def _clap_y(fx, fy, fr):
    return min(fy + 0.66 * fr + HAND + 8, -18)


# ---------- gestures: where the two hands are, by name; blended, so nothing pops ----------
def _polar(a, side, deg, reach):
    sx, sy = a['sh'][0 if side < 0 else 1]
    r = math.radians(deg)
    return (sx + side * a['arm'] * reach * math.sin(r), sy + a['arm'] * reach * math.cos(r))


def _sit_hand(a, side):
    """where a sitting hand rests, on the body: beside it and on the ground, or as low as its arm goes"""
    sh = a['sh'][0 if side < 0 else 1]
    x, y = side * (a['hipw'] + 14), (-46 if a['floats'] else 4 - HAND)
    k = min(1.0, a['arm'] / math.hypot(x - sh[0], y - sh[1]))
    return (sh[0] + (x - sh[0]) * k, sh[1] + (y - sh[1]) * k)


def pose(shape, name, t=0.0):
    """a named gesture on a shape: the two hand points, the lean, how far it sits, the hand kinds"""
    p = _pose(shape, name, t, C.wob)
    if name in ('wave', 'cheer', 'clap', 'dance'):                       # where its hands are without their own wave:
        q = _pose(shape, name, t, lambda *a: 0.0)                         # `blend` chooses its way round by these, so
        p['L0'], p['R0'] = q['L'], q['R']                                 # the way never changes while a hand waves
    return p


def _pose(shape, name, t, wob):
    a = attach(shape)
    fx, fy, fr = a['face']
    rest = min(0.96, 98 / a['arm'])                                      # a long arm hangs bent, its hand above the ground
    low = (34 if a['floats'] else LEG) - 20                               # a resting hand never hangs to the ground
    p = dict(L=_polar(a, -1, 24, rest), R=_polar(a, 1, 24, rest), lean=0.0, sit=0.0, hl='mitt', hr='mitt', front=0.0, name=name, shape=shape, ebx=0.7, eby=1.0)
    p['L'], p['R'] = (p['L'][0], min(p['L'][1], low)), (p['R'][0], min(p['R'][1], low))
    if name == 'wave':
        p['R'] = _polar(a, 1, 148 + 20 * wob(t, 2.2), 0.97)
    elif name in ('point_r', 'point_l'):
        s = 1 if name == 'point_r' else -1
        p['R' if s > 0 else 'L'] = _polar(a, s, 96, min(1.0, 124 / a['arm']))
        p['hr' if s > 0 else 'hl'] = 'point'
        p['lean'] = 0.05 * s
    elif name == 'cheer':
        p['L'] = _polar(a, -1, 158 + 7 * wob(t, 1.6), 0.98)
        p['R'] = _polar(a, 1, 158 + 7 * wob(t, 1.6, 2.0), 0.98)
    elif name == 'shrug':
        p['L'], p['R'] = _polar(a, -1, 82, 0.66), _polar(a, 1, 82, 0.66)
        p['hl'] = p['hr'] = 'palm'
    elif name == 'think':
        p['R'] = (fx + max(0.64 * fr, 0.3 * fr + HAND + 8), fy + 0.62 * fr)          # beside the chin, clear of the mouth
        p['front'] = 1.0; p['lean'] = 0.04
    elif name == 'facepalm':
        p['R'] = (fx + 0.12 * fr, fy - max(0.16 * fr, HAND + 3 - 0.06 * fr))                                   # over the eyes, never the mouth
        p['front'] = 1.0; p['lean'] = -0.05; p['hr'] = 'big'
        p['ebx'], p['eby'] = 1.0, -0.35                                  # the elbow out to the side: the forearm stays off the mouth
    elif name == 'clap':
        g = HAND + 2 + 20 * (0.5 + 0.5 * wob(t, 3.0))
        y = _clap_y(fx, fy, fr)
        p['L'], p['R'] = (fx - g, y), (fx + g, y)
        p['front'] = 1.0
    elif name == 'hold':
        p['R'] = _polar(a, 1, 84, 0.8); p['hr'] = 'palm'
    elif name == 'thumbs':
        p['R'] = _polar(a, 1, 104, 0.74); p['hr'] = 'thumb'
    elif name in ('sit', 'sleep'):
        p['sit'] = 1.0
        p['L'], p['R'] = _sit_hand(a, -1), _sit_hand(a, 1)               # the hands rest on the ground beside the body
        if name == 'sleep':
            p['lean'] = 0.1 + 0.015 * wob(t, 0.25)
    elif name == 'dance':                                                # a side-to-side sway, the arms trading places: never a bounce
        w = wob(t, 1.0)
        p['L'], p['R'] = _polar(a, -1, 100 + 44 * w, 0.82), _polar(a, 1, 100 - 44 * w, 0.82)
        p['lean'] = 0.09 * w
    elif name == 'hold_up':                                              # both hands overhead: a sign or a box rests on hand_l and hand_r
        p['L'], p['R'] = _polar(a, -1, 171, 0.98), _polar(a, 1, 171, 0.98)
        p['hl'] = p['hr'] = 'palm'
    elif name == 'push':                                                 # a hand on a thing to the right; the body leans into it
        (lx, ly), (rx, ry) = a['sh']
        p['R'] = (rx + 0.95 * a['arm'], ry + 8)
        p['L'] = _polar(a, -1, 46, min(0.9, 110 / a['arm']))             # the far arm swings back for balance, off the face
        p['lean'] = 0.13
    elif name == 'hips':
        p['L'], p['R'] = (-a['hipw'] - 2, a['hips'][0][1] - 16), (a['hipw'] + 2, a['hips'][1][1] - 16)
    elif name == 'cover':                                                # both hands over the eyes, the mouth stays free
        up = max(0.1 * fr, math.sqrt(max(0.0, (HAND + 0.3 * fr + 2) ** 2 - (0.36 * fr) ** 2)) - 0.36 * fr)
        p['L'], p['R'] = (fx - 0.36 * fr, fy - up), (fx + 0.36 * fr, fy - up)
        p['front'] = 1.0; p['hl'] = p['hr'] = 'big'
        p['ebx'], p['eby'] = 1.0, -0.35                                  # the elbows out to the sides, like a facepalm's: the hands come and go sideways
    elif name == '_back':                                                # (the moves' own in-betweens) arms swung back and down: a wind-up
        p['L'], p['R'] = _polar(a, -1, 46, rest), _polar(a, 1, 46, rest)
        p['L'], p['R'] = (p['L'][0], min(p['L'][1], low)), (p['R'][0], min(p['R'][1], low))
    elif name == '_out':                                                 # arms flung out for balance: a landing
        p['L'], p['R'] = _polar(a, -1, 68, min(0.9, 104 / a['arm'])), _polar(a, 1, 68, min(0.9, 104 / a['arm']))
    elif name != 'idle':
        raise KeyError(f'no gesture {name!r}: one of {GESTURES}')
    return p


def face_zone(shape):
    """(x, y, radius) of the part of the face a passing hand keeps off: the eyes and the mouth, a hand's width more"""
    fx, fy, fr = attach(shape)['face']
    return fx, fy + 0.1 * fr, 0.62 * fr + HAND


NEAR = 1.3          # a hand within this many face-zone radii of the face is "at the face": it comes and goes sideways


def _beside(p, side, zone):
    """where a hand at the face leaves it: the point beside the head at the hand's own height, on its own side, and
    how far in it lay (0 = not at the face, 1 = well in). A hand away from the face is its own point."""
    zx, zy, zr = zone[0], zone[1], zone[2] * NEAR
    d = math.hypot(p[0] - zx, p[1] - zy)
    if d >= zr:
        return p, 0.0
    return (zx + side * math.sqrt(zr * zr - (p[1] - zy) ** 2), p[1]), C.clamp((zr - d) / 12)


def _way(sh, side, n0, n1, zone):
    """how a hand swings round its shoulder from n0 to n1: (angle at n0, angle at n1, the angle it turns by). The
    short way, unless that way crosses the face and the long way does not."""
    (sx, sy), (zx, zy, zr) = sh, zone
    a0, r0 = math.atan2(side * (n0[0] - sx), n0[1] - sy), math.hypot(n0[0] - sx, n0[1] - sy)
    a1, r1 = math.atan2(side * (n1[0] - sx), n1[1] - sy), math.hypot(n1[0] - sx, n1[1] - sy)
    short = (a1 - a0 + math.pi) % C.TAU - math.pi

    def clear(da):                                                        # the nearest this way comes to the face
        return min(math.hypot(sx + side * C.mix(r0, r1, j / 12) * math.sin(a0 + da * j / 12) - zx,
                              sy + C.mix(r0, r1, j / 12) * math.cos(a0 + da * j / 12) - zy) for j in range(1, 12))
    c_short = clear(short)
    if c_short >= zr or short == 0:
        return a0, a1, short
    far = short - math.copysign(C.TAU, short)
    return a0, a1, far if clear(far) > c_short else short


def blend(a, b, k):
    """the pose between two poses of one shape, k = 0..1 (already eased by the caller, or use gesture_at). Each hand
    swings round its own shoulder and never through the face: the swing goes the way that keeps off the eyes and the
    mouth; a hand at the face (a facepalm, covered eyes, a hand at the chin) leaves and arrives sideways, from beside
    the head; and between two places at the face it travels round the head, not across it."""
    if k <= 0:
        return a
    if k >= 1:
        return b
    o = dict(b if k > 0.5 else a)
    sh = attach(b['shape'])['sh']
    zone = face_zone(b['shape'])
    zx, zy, zr = zone
    for key, (sx, sy), side in (('L', sh[0], -1), ('R', sh[1], 1)):
        n0, n1 = a.get(key + '0', a[key]), b.get(key + '0', b[key])       # the two hands without their own wave
        d0, d1 = _beside(n0, side, zone)[1], _beside(n1, side, zone)[1]
        q0, q1 = _beside(a[key], side, zone)[0] if d0 else a[key], _beside(b[key], side, zone)[0] if d1 else b[key]
        wide = False
        if d0 and d1:                                                     # from the face to the face: round the head
            a0, r0 = math.atan2(q0[1] - zy, side * (q0[0] - zx)), math.hypot(q0[0] - zx, q0[1] - zy)
            a1, r1 = math.atan2(q1[1] - zy, side * (q1[0] - zx)), math.hypot(q1[0] - zx, q1[1] - zy)
            an, r = C.mix(a0, a1, k), C.mix(r0, r1, k)
            out = 1 - 0.7 * C.clamp(abs(a1 - a0) / 0.7) * math.sin(math.pi * k)       # a long way round goes wide
            e0, e1 = (1 - k) * out, k * out
            o[key] = (zx + side * r * math.cos(an), zy + r * math.sin(an))
        else:                                                             # each hand swings round its own shoulder
            a0, r0 = math.atan2(side * (q0[0] - sx), q0[1] - sy), math.hypot(q0[0] - sx, q0[1] - sy)
            a1, r1 = math.atan2(side * (q1[0] - sx), q1[1] - sy), math.hypot(q1[0] - sx, q1[1] - sy)
            da = (a1 - a0 + math.pi) % C.TAU - math.pi
            m0, m1, turn = _way((sx, sy), side, _beside(n0, side, zone)[0], _beside(n1, side, zone)[0], zone)
            wide = abs(turn) > math.pi                                    # (by the hands without their own wave)
            turn += (a1 - m1 + math.pi) % C.TAU - math.pi - ((a0 - m0 + math.pi) % C.TAU - math.pi)
            if abs(turn - da) > 1e-9:                                     # the short way crosses the face, or a waving
                da = turn                                                 # hand has just changed which way is short
            if d0 or d1 or wide:                                          # a way round: one even move, out, round and in
                l0, l1 = math.hypot(a[key][0] - q0[0], a[key][1] - q0[1]), math.hypot(b[key][0] - q1[0], b[key][1] - q1[1])
                dip = 0.3 * C.clamp((abs(da) - 2.2) / 0.9)                # on a long way round the arm bends more
                ls = abs(da) * (r0 + r1) / 2 * (1 - 0.6 * dip) + abs(r1 - r0)
                k1, k2 = l0 / (l0 + ls + l1 + 1e-9), 1 - l1 / (l0 + ls + l1 + 1e-9)
                kk = C.lin(k, max(0.0, k1 - 0.06), min(1.0, k2 + 0.06))
                an, r = a0 + da * kk, C.mix(r0, r1, kk) * (1 - dip * math.sin(math.pi * kk))
                e0, e1 = 1 - C.smooth(C.lin(k, 0, k1 + 0.06)), C.smooth(C.lin(k, k2 - 0.06, 1))
            else:
                an, r = a0 + da * k, C.mix(r0, r1, k)
            o[key] = (sx + side * r * math.sin(an), sy + r * math.cos(an))
        if d0 or d1:
            o[key] = (o[key][0] + e0 * (a[key][0] - q0[0]) + e1 * (b[key][0] - q1[0]),
                      o[key][1] + e0 * (a[key][1] - q0[1]) + e1 * (b[key][1] - q1[1]))
        o.pop(key + '0', None)
        if d0 or d1 or wide or 'b' + key in a or 'b' + key in b or (a['ebx'], a['eby']) != (b['ebx'], b['eby']):
            o['b' + key] = C.mix(_side((sx, sy), a[key], _bias(a, key, side)), _side((sx, sy), b[key], _bias(b, key, side)), k)
        else:                                                             # (on a way round, or between two poses whose elbows
            o.pop('b' + key, None)                                        # bend differently, the bend goes over evenly)
    for key in ('lean', 'sit', 'front', 'ebx', 'eby'):
        o[key] = C.mix(a[key], b[key], k)
    return o


def gesture_at(plan, t, ease=EASE):
    """a plan [(time, name), ...] as a gesture for `mascot(gesture=...)`: each change is eased over `ease` seconds
    (sitting down and getting up move the whole body, and take SIT_EASE times as long)"""
    cur = plan[0][1]
    for i in range(1, len(plan)):
        t0, name = plan[i]
        if t < t0:
            break
        dur = max(ease, C.MIN_EASE) * (SIT_EASE if (name in SITS) != (plan[i - 1][1] in SITS) else 1.0)
        k = C.smooth(C.lin(t, t0, t0 + dur))
        if k < 1:
            return (plan[i - 1][1], name, k)
        cur = name
    return cur


def pulse(t, t0, t1, ease=0.3):
    """0 -> 1 -> 0 between t0 and t1, eased both ways: the `emote_k` of an emote that shows for a while"""
    return C.smooth(C.lin(t, t0, t0 + max(ease, C.MIN_EASE))) * (1 - C.smooth(C.lin(t, t1 - max(ease, C.MIN_EASE), t1)))


def limb_points(shape, gesture, t):
    """[(elbow, hand)] of the left and the right arm for a gesture at time t, in body coordinates (for checks)"""
    a, P = attach(shape), _pose_of(shape, gesture, t)
    return [(_bend(a['sh'][i], P[k], a['arm'], _bias(P, k, side)), P[k]) for i, (k, side) in enumerate((('L', -1), ('R', 1)))]


def _pose_of(shape, g, t):
    if isinstance(g, dict):
        return g
    if callable(g):                                                       # a move's own arms: a function of the shape and the time
        return _pose_of(shape, g(shape, t), t)
    if isinstance(g, str):
        return pose(shape, g, t)
    if len(g) == 3 and isinstance(g[2], (int, float)):
        return blend(_pose_of(shape, g[0], t), _pose_of(shape, g[1], t), g[2])
    return _pose_of(shape, gesture_at(g, t), t)


# ---------- gait ----------
def feet(dist, stride=STRIDE, lift=26, stance=0.5):
    """the two feet of a walk after `dist` px: [(x relative to the body, height off the ground, planted?)]. While a
    foot is planted its x falls exactly as fast as the body advances, so it stays where it was put. stance: the share
    of a cycle each foot is down (0.5 a walk; under 0.5 a run, with both feet in the air between steps)."""
    out = []
    for i in (0, 1):
        p = (dist / stride + 0.5 * i) % 1.0
        if p < stance:
            out.append((stride * (stance / 2 - p), 0.0, True))
        else:
            u = (p - stance) / (1 - stance)
            out.append((stride * stance * (-0.5 + (u - math.sin(C.TAU * u) / C.TAU)), lift * math.sin(math.pi * u) ** 2, False))
    return out


def foot_drift(stride=STRIDE, steps=600, stance=0.5):
    """the check: the most a planted foot moves over the ground between two frames of a walk, in px (must be < 0.5)"""
    worst, prev = 0.0, None
    for n in range(steps):
        d = n * stride * 2 / steps
        cur = [(d + x, pl) for x, _, pl in feet(d, stride, stance=stance)]
        if prev:
            for (x0, p0), (x1, p1) in zip(prev, cur):
                if p0 and p1:
                    worst = max(worst, abs(x1 - x0))
        prev = cur
    return worst


def drop_in(t, t0, h=700, dur=0.4):
    """an entrance from above that LANDS on t0: (lift, (sx, sy)) for `mascot(lift=, squash=)`. It falls faster and
    faster, stretched, and squashes on the ground."""
    u = C.lin(t, t0 - dur, t0)
    sx, sy = C.squash(t, [t0], 0.24)
    sy *= 1 + 0.14 * u * (1 - C.lin(t, t0 - 0.03, t0))
    return h * (1 - u * u), (1 / sy, sy)


def pop_in(t, t0, dur=0.4):
    """an entrance out of the ground point, starting at t0: (k, (sx, sy)); draw with `mascot(s=s * k, squash=...)`
    while k > 0. It grows with an overshoot, tall first, then settles."""
    u = C.lin(t, t0, t0 + max(dur, C.MIN_EASE))
    sy = 1 + 0.22 * math.sin(math.pi * u) * (1 - u)
    return C.out_back(u, 1.4), (1 / sy, sy)


def jump(t, t0, dur=0.7, h=170):
    """ONE jump that leaves the ground at t0: (lift, (sx, sy)) for `mascot(lift=, squash=)`. It sinks into a crouch
    and holds it (anticipation), pushes off stretched, tucks a little at the top, stretches again as it falls, squashes
    on landing and rocks back to rest (settle); its volume stays the same all the way. Not for a rhythmic bounce.
    `jump_arms` gives the arms that go with it."""
    u = C.lin(t, t0, t0 + dur)
    lift = h * 4 * u * (1 - u)
    if t < t0:                                                           # down slowly, a hold, and out of it in three frames
        sy = 1 - 0.24 * C.smooth(C.lin(t, t0 - 0.42, t0 - 0.15)) + 0.4 * C.lin(t, t0 - 0.09, t0) ** 2
    else:
        e = abs(1 - 2 * u) ** 1.6                                        # stretched as it leaves and as it lands, tucked at the top
        sy = (1 + 0.16 * e - 0.05 * (1 - e)) if u < 1 else 1 + 0.16 * (1 - C.lin(t, t0 + dur, t0 + dur + 0.07))
        sy *= C.squash(t, [t0 + dur], 0.36, 2.4, 6.0)[1]
    return lift, (1 / sy, sy)


def jump_arms(t, t0, dur=0.7, up='cheer', rest='idle'):
    """the arms of a `jump`, as a gesture for `mascot(gesture=)`: they swing back in the crouch, go up a little after
    the body does, stay up as it lands and come down late, out to the sides first (balance), then to rest."""
    t1 = t0 + dur
    back = C.smooth(C.lin(t, t0 - 0.42, t0 - 0.15)) * (1 - C.smooth(C.lin(t, t0 - 0.08, t0 + 0.06)))
    high = C.smooth(C.lin(t, t0 - 0.04, t0 + 0.22)) * (1 - C.smooth(C.lin(t, t1 + 0.02, t1 + 0.3)))
    out = math.sin(math.pi * C.lin(t, t1 + 0.04, t1 + 0.62)) ** 2 * 0.6
    return (((rest, '_back', back), up, high), '_out', out)


def scoot(x_fn, t, k=0.0006, cap=0.2):
    """a legless mascot's drift: (x, lean) from a position function of time. It leans back a moment before it goes
    (anticipation), leans into the move, pitches forward as it brakes and rocks back to upright (settle); it never
    hops. `scoot_squash` gives the stretch that goes with it."""
    def vel(u):
        return C.velocity(lambda w: (x_fn(w), 0.0), u)[0]

    def want(u):
        acc = (vel(u + 0.2) - vel(u + 0.08)) / 0.12                      # what it is about to do, a few frames ahead
        return C.clamp(k * vel(u - 0.08), -cap, cap) - 0.4 * cap * math.tanh(acc / 2500)
    return x_fn(t), C.clamp(C.follow(want, t, f=1.7, damp=0.42, window=1.6, step=1 / 120), -cap, cap)


def scoot_squash(x_fn, t, amount=0.1):
    """(sx, sy) for a `scoot`: the body stretches along its travel while it moves and piles up, taller, as it stops,
    then settles; the volume stays the same."""
    def want(u):
        return min(amount, abs(C.velocity(lambda w: (x_fn(w), 0.0), u - 0.04)[0]) * 0.00006)
    e = C.follow(want, t, f=2.1, damp=0.36, window=1.6, step=1 / 120)
    return 1 + e, 1 / (1 + e)


def turn_to(t, t0, a=0.0, b=1.0, dur=0.4):
    """a look round from a to b (-1..1, as `turn=`) that starts at t0, as keyword arguments for `mascot`: the eyes go
    first, the face follows three frames later over `dur` s, and the eyes come to rest in it."""
    eyes = C.smooth(C.lin(t, t0, t0 + 0.14))
    face = C.smooth(C.lin(t, t0 + 0.1, t0 + 0.1 + max(dur, C.MIN_EASE)))
    turn = C.mix(a, b, face)
    return dict(turn=turn, look_at=(C.clamp(0.45 * turn + 0.6 * (b - a) * (eyes - face), -1, 1), 0.0))


def glance(t, seed=0, every=4.7):
    """where the eyes of a mascot at rest look, for `look_at=`: ahead, and now and then a look to one side and back"""
    n, ph = divmod(t + seed * 2.31, every)
    side = 1 if C.noise1(n * 1.7, seed + 3) > 0 else -1
    return (0.9 * side * pulse(ph, 0.0, 1.2, 0.16), 0.0)


HIT = 0.36          # seconds the arms of a groove's hit take to come up: they start this long before its time, and are there ON it


def _beat(beats, t):
    """the beat count at t: 2.5 is half way from the third beat to the fourth (it runs on evenly before the first and
    after the last)"""
    i = max(0, min(len(beats) - 2, bisect.bisect_right(beats, t) - 1))
    return i + (t - beats[i]) / max(1e-6, beats[i + 1] - beats[i])


def groove(t, t0, t1, beats, bars=None, sway=1.0, bounce=1.0, accents=(), hit='cheer', per=2, ease=0.8, arms=True):
    """a mascot that moves with the music between t0 and t1, as keyword arguments for `mascot` (hip, lean, squash, turn
    and, with arms=True, gesture). beats: the film's beat times (T.beats); bars: its bar lines (T.bars), so that every
    bar starts on the same side. The hips sway from one foot to the other and land on a side every `per` beats (a whole
    sway takes a bar of four); the body sinks into its knees ON every beat and comes up between them (`bounce`, 0 for
    none: the feet never leave the ground); the top of the body, the face and the loose arms follow a little late.
    accents: times (T.at('word'), a beat) that get a hit: a deeper knee on the half-beat before (the wind-up), then the
    body comes UP and stretches and the arms are at the `hit` gesture ON the time, and all of it goes back into the
    groove. It eases in and out over `ease` s, so it never starts or stops in a frame."""
    if len(beats) < 2 or t <= t0 or t >= t1:
        return dict(hip=(0.0, 0.0), lean=0.0, squash=(1.0, 1.0), turn=0.0, **({'gesture': 'idle'} if arms else {}))
    env = C.smooth(C.clamp((t - t0) / ease)) * C.smooth(C.clamp((t1 - t) / ease))
    b0 = 0
    if bars:                                                             # the beat that the first bar line in the groove falls on
        first = min((x for x in bars if x >= t0 - 1e-6), default=bars[-1])
        b0 = round(_beat(beats, first))
    bp = _beat(beats, t) - b0

    def side(b):                                                         # -1 on a bar's first beat, 1 on its third: it lands and rests
        return math.sin(math.pi / 2 * -math.cos(math.pi * b / per))

    def down(b):                                                         # 1 ON a beat, 0 between two
        return (0.5 + 0.5 * math.cos(C.TAU * b)) ** 1.4
    wind = rise = up = pop = 0.0                                         # the hit under way: its wind-up, the body up, the arms up, the stretch
    for ta in accents:
        j = max(0, min(len(beats) - 2, bisect.bisect_right(beats, ta) - 1))
        bl = beats[j + 1] - beats[j]
        wind = max(wind, math.sin(math.pi * C.lin(t, ta - 0.78 * bl, ta - 0.2 * bl)) ** 2)
        rise = max(rise, C.smooth(C.lin(t, ta - 0.3 * bl, ta)) * (1 - C.smooth(C.lin(t, ta + 0.1 * bl, ta + 0.6 * bl))))
        up = max(up, C.smooth(C.lin(t, ta - HIT, ta)) * (1 - C.smooth(C.lin(t, ta + 0.25, ta + 0.25 + 1.3 * HIT))))
        pop = max(pop, C.smooth(C.lin(t, ta - 0.12, ta)) * (1 - C.smooth(C.lin(t, ta + 0.05, ta + 0.4))))
    dn = bounce * down(bp) * (1 - rise) + 1.2 * wind                     # no dip ON a hit: it winds up deeper before, and comes up
    sy = (1 - 0.05 * env * dn) * (1 + 0.09 * env * pop)
    kw = dict(hip=(13.0 * sway * env * side(bp), env * (9.0 * dn + 3.0 * min(1.0, abs(sway)))),     # (soft knees all through: 3 px)
              lean=0.055 * sway * env * side(bp - 0.22), squash=(1 / sy, sy), turn=0.4 * sway * env * side(bp - 0.3))
    if arms:
        w, late = side(bp - 0.32), bounce * down(bp - 0.16)

        def gesture(shape, tt):                                          # loose arms: they trade places a little after the hips,
            a = attach(shape)                                            # and drop a little after the body does
            p = pose(shape, 'idle', tt)
            p = dict(p, L=_polar(a, -1, 66 + 30 * sway * w - 12 * late, min(0.8, 96 / a['arm'])),
                     R=_polar(a, 1, 66 - 30 * sway * w - 12 * late, min(0.8, 96 / a['arm'])), name='groove')
            p = blend(pose(shape, 'idle', tt), p, env)
            return blend(p, pose(shape, hit, tt), up * env) if up > 0 else p
        kw['gesture'] = gesture
    return kw


# ---------- drawing ----------
def line_col():
    """the colour of limbs and emote strokes: the ink, or the paper colour where the ink would vanish on the background"""
    S = look.S()
    return None if S.on('bg') == 'ink' else 'paper'


def _bias(P, key, side):
    """which way an arm of this pose bends: (x, y) for `_bend`, or the bend itself (-1..1) half-way between two poses"""
    return P['b' + key] if 'b' + key in P else (side * P['ebx'], P['eby'])


def _side(p0, p1, bias):
    """how far and to which side a limb from p0 to p1 bends, -1..1: it swings through straight, it never flips"""
    if not isinstance(bias, tuple):
        return bias
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    d = math.hypot(dx, dy) or 1e-6
    return math.sin(math.pi / 2 * C.clamp(1.6 * (-dy / d * bias[0] + dx / d * bias[1]), -1, 1))


def _bend(p0, p1, length, bias):
    """the elbow or knee between two points of a two-part limb of this length"""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    d = math.hypot(dx, dy) or 1e-6
    h = math.sqrt(max(0.0, (length / 2) ** 2 - (min(d, length) / 2) ** 2))
    nx, ny = -dy / d, dx / d
    if isinstance(bias, tuple):
        h *= math.sin(math.pi / 2 * C.clamp(1.6 * (nx * bias[0] + ny * bias[1]), -1, 1))            # the bend swings through straight, it never flips
    else:
        h *= bias
    return ((p0[0] + p1[0]) / 2 + nx * h, (p0[1] + p1[1]) / 2 + ny * h)


def _limb(ctx, p0, p1, length, bias, lw, noodle):
    """a limb from p0 to p1 through its elbow; returns the direction it arrives in"""
    e = _bend(p0, p1, length, bias)
    def path():
        ctx.move_to(*p0)
        if noodle:
            cx, cy = 2 * e[0] - (p0[0] + p1[0]) / 2, 2 * e[1] - (p0[1] + p1[1]) / 2
            ctx.curve_to(p0[0] + (cx - p0[0]) * 2 / 3, p0[1] + (cy - p0[1]) * 2 / 3, p1[0] + (cx - p1[0]) * 2 / 3, p1[1] + (cy - p1[1]) * 2 / 3, *p1)
        else:
            ctx.line_to(*e); ctx.line_to(*p1)
    look.ink(ctx, path, lw=lw, col=line_col())
    return math.atan2(p1[1] - e[1], p1[0] - e[0]) if math.hypot(p1[0] - e[0], p1[1] - e[1]) > 1 else math.pi / 2


def _hand(ctx, p, kind, ang, side, col):
    r = HAND * (1.35 if kind == 'big' else 1.0)
    def path():
        ctx.new_sub_path(); ctx.arc(p[0], p[1], r, 0, C.TAU); ctx.close_path()
        if kind == 'point':                                  # one finger, along the arm
            with C.at(ctx, p[0], p[1], rot=ang):
                C.rrect(ctx, 0, -5.5, r + 17, 11, 5.5)
        elif kind == 'thumb':                                # the thumb stands straight up
            C.rrect(ctx, p[0] - 6 - side * 3, p[1] - r - 15, 12, 24, 6)
        elif kind == 'palm':                                 # an open hand, turned up
            C.rrect(ctx, p[0] - r - 5, p[1] - 5, 2 * r + 10, 12, 6)
    look.block(ctx, path, col, shadow=False, lw=4)


def _emote(ctx, kind, k, t):
    """a mark above the head, drawn at the origin about 70 px tall, from shapes (no font glyph); k 0..1 eases it"""
    s = look.S()
    def draw():
        if kind == '?':
            look.ink(ctx, lambda: (ctx.move_to(-17, -46), ctx.curve_to(-17, -76, 22, -76, 22, -50), ctx.curve_to(22, -32, 2, -34, 2, -16)), lw=11, col=line_col())
            C.circle(ctx, 2, 3, 7.5, s.col(line_col() or 'ink'))
        elif kind == '!':
            look.block(ctx, lambda: C.poly(ctx, [(-10, -70), (10, -70), (5, -18), (-5, -18)]), 'accent', shadow=False, lw=4)
            look.block(ctx, lambda: ctx.arc(0, 0, 8, 0, C.TAU), 'accent', shadow=False, lw=4)
        elif kind == 'heart':
            with C.at(ctx, 0, -34, scale=1 + 0.06 * C.wob(t, 1.2)):
                look.block(ctx, lambda: C.heart_path(ctx, 0, 0, 26), 'primary', shadow=False, lw=4)
        elif kind == 'zzz':
            for i in range(3):
                u = (t * 0.35 + i / 3) % 1.0
                z = 9 + 9 * u
                C.group(ctx, lambda z=z, u=u: look.ink(ctx, lambda: (ctx.move_to(14 + 46 * u - z, -10 - 62 * u - z), ctx.line_to(14 + 46 * u + z, -10 - 62 * u - z),
                                                                     ctx.line_to(14 + 46 * u - z, -10 - 62 * u + z), ctx.line_to(14 + 46 * u + z, -10 - 62 * u + z)), lw=5.5, col=line_col()),
                        math.sin(math.pi * u))
        elif kind == 'sweat':
            look.block(ctx, lambda: (ctx.move_to(0, -66), ctx.curve_to(8, -44, 22, -34, 22, -18), ctx.arc(0, -18, 22, 0, math.pi),
                                     ctx.curve_to(-22, -34, -8, -44, 0, -66), ctx.close_path()), 'paper', shadow=False, lw=4)
        elif kind == 'bulb':
            for i in range(5):
                a = math.pi * (1.1 + 0.2 * i)
                look.ink(ctx, lambda a=a: (ctx.move_to(40 * math.cos(a), -44 + 40 * math.sin(a)), ctx.line_to(54 * math.cos(a), -44 + 54 * math.sin(a))), lw=5, col='accent')
            look.block(ctx, lambda: C.rrect(ctx, -11, -20, 22, 20, 5), 'muted', shadow=False, lw=4)
            look.block(ctx, lambda: ctx.arc(0, -44, 28, 0, C.TAU), 'accent', shadow=False, lw=4)
        elif kind == 'note':
            with C.at(ctx, 0, 0, rot=0.1 * C.wob(t, 0.8)):
                look.ink(ctx, lambda: (ctx.move_to(-6, -12), ctx.line_to(-6, -68), ctx.line_to(26, -76), ctx.line_to(26, -22)), lw=7, col=line_col())
                for x, y in ((-17, -10), (15, -20)):
                    with C.at(ctx, x, y, rot=-0.35):
                        ctx.new_path(); C.oval(ctx, 0, 0, 14, 10); C.fill(ctx, s.col(line_col() or 'ink'))
        elif kind == 'anger':
            for i in range(4):
                with C.at(ctx, 0, -40, rot=i * math.pi / 2):
                    look.ink(ctx, lambda: (ctx.move_to(9, -30), ctx.curve_to(9, -12, 12, -9, 30, -9)), lw=9, col='primary')
        else:
            raise KeyError(f'no emote {kind!r}: one of {EMOTES}')
    C.group(ctx, lambda: _scaled(ctx, C.out_back(C.clamp(k)), draw), C.clamp(k * 2))


def _scaled(ctx, k, fn):
    with C.at(ctx, 0, 0, scale=max(k, 1e-3)):
        fn()


def _frame(a, P, t, s=1.0, walk=None, run=None, lean=0.0, lift=0.0, squash=(1.0, 1.0), seed=0, hip=None, breath=None):
    """where a mascot's body stands, in the mascot's own frame (the ground point at 0, 0, unscaled, facing right): its
    lean, the place of its bottom centre, its squash, and `out`, which takes a point of the body to that frame. The
    drawing and the checks both read it, so a check measures what is drawn."""
    floats, sit = a['floats'], P['sit']
    running = run is not None and not floats
    if running:
        walk = run
    walking = walk is not None and not floats
    gait = RUN if running else dict(stride=WALK['stride'], lift=WALK['lift'], stance=WALK['stance'])
    sway = 0.022 * C.wob(t, 0.35, seed * 1.3)                            # alive at rest: side to side, never a bob
    rot = lean + P['lean'] + sway + (0.13 if running else 0.035 if walking else 0.0)
    sxq, syq = squash
    base = 34 if floats else LEG                                         # how high the body's bottom stands
    drop = sit * (base - 4) + (0 if lift > 0 or floats else max(0.0, 1 - syq) * LEG * 1.4)
    bx, by = 0.0, -base + drop - lift
    dip = 0.0
    if walking and not running:                                          # a walk has weight: the body sinks as a foot lands and
        ph = walk / s / WALK['stride']                                   # rises over the planted leg, leans over that foot, and
        c2 = 0.5 + 0.5 * math.cos(2 * C.TAU * ph)                        # squashes a little on each contact
        dip = WALK['dip'] * c2
        bx -= WALK['shift'] * math.sin(C.TAU * ph)
        rot -= WALK['roll'] * math.sin(C.TAU * (ph - 0.03))
        sxq, syq = sxq / (1 - WALK['squash'] * c2), syq * (1 - WALK['squash'] * c2)
        by += dip
    if hip is not None:                                                  # the body moved over its feet (a groove): they stay
        bx, by = bx + hip[0], by + (hip[1] if floats else min(hip[1], base - 8))
    br = BREATH if breath is None else breath
    if br:                                                               # a breath: the body widens, and rises a little less
        b = 0.5 - 0.5 * math.cos(C.TAU * (0.27 * t + 0.19 * seed))
        b = b * b * (3 - 2 * b)                                          # in a little faster than out, a rest when empty
        sxq, syq = sxq * (1 + 0.016 * br * b), syq * (1 + 0.008 * br * b)
    cr, sr = math.cos(rot), math.sin(rot)
    if hip is not None and not floats and lift <= 0:                     # and no leg is pulled longer than it is: the body sinks
        for i, side in enumerate((-1, 1)):                               # until both feet reach the ground they stand on
            hp = a['hips'][i]
            hx, hy = bx + hp[0] * sxq * cr - hp[1] * syq * sr, by + hp[0] * sxq * sr + hp[1] * syq * cr
            far = (base - hp[1] - 11) * 1.04 - 0.5
            by += max(0.0, -11 - 9 * sit - math.sqrt(max(0.0, far * far - (hx - C.mix(hp[0] + side * 4, hp[0] + side * 8, sit)) ** 2)) - hy)

    def out(p):                                                          # a body point in the mascot's own frame
        px, py = p[0] * sxq, p[1] * syq
        return (bx + px * cr - py * sr, by + px * sr + py * cr)

    def back(q):                                                         # and a point of that frame, on the body
        lx, ly = q[0] - bx, q[1] - by
        return ((lx * cr + ly * sr) / sxq, (-lx * sr + ly * cr) / syq)
    return dict(rot=rot, bx=bx, by=by, sx=sxq, sy=syq, base=base, out=out, back=back, walking=walking, running=running,
                gait=gait, walk=walk, s=s, lift=lift, dip=dip, floats=floats, fixed=hip is not None)


def _arm(a, P, F, i):
    """(shoulder, hand) of arm i (0 left, 1 right) on the body, with the swing of a walk and never past its reach"""
    side = 1 if i else -1
    sh, hand = a['sh'][i], P['L' if side < 0 else 'R']
    if F['walking'] and P['sit'] < 0.5:
        lag = 0.0 if F['running'] else WALK['lag']                       # the arms follow the legs a little late
        swing = (44 if F['running'] else 26) * math.sin(C.TAU * F['walk'] / F['s'] / F['gait']['stride'] - C.TAU * lag + (0 if i else math.pi))
        hand = (hand[0] + swing * 0.9, hand[1] - abs(swing) * 0.15)
        if F['running']:                                                 # bent arms pumping beside the body
            hand = (sh[0] + side * 30 + swing * 0.35, sh[1] + 0.34 * a['arm'] - swing * 0.6)
        elif lag:                                                        # and their hands come down after the body has
            ph = F['walk'] / F['s'] / WALK['stride'] - lag
            hand = (hand[0], hand[1] - 0.8 * (F['dip'] - WALK['dip'] * (0.5 + 0.5 * math.cos(2 * C.TAU * ph))))
    if P['sit'] > 0 and not F['floats']:                                 # sitting, a resting hand stays ON the ground however the body leans
        rest = _sit_hand(a, side)
        near = C.smooth(C.clamp(1 - math.hypot(hand[0] - rest[0], hand[1] - rest[1]) / 40))
        hand = (hand[0], hand[1] + P['sit'] * near * (-HAND - F['out'](rest)[1]) / (math.cos(F['rot']) * F['sy']))
    d = math.hypot(hand[0] - sh[0], hand[1] - sh[1])
    if d > a['arm']:                                                     # a hand never leaves its arm
        hand = (sh[0] + (hand[0] - sh[0]) * a['arm'] / d, sh[1] + (hand[1] - sh[1]) * a['arm'] / d)
    return sh, hand


def _legs(a, P, F):
    """the two legs in the mascot's own frame: dicts of hip, foot (its ankle), toe (how far the foot stands forward of
    it), pitch (how far the foot is tipped), length and bias for `_limb`; none for a body that floats"""
    if F['floats']:
        return []
    sit, lift, running = P['sit'], F['lift'], F['running']
    ft = feet(F['walk'] / F['s'], **F['gait']) if F['walking'] else None
    legs = []
    for i, side in enumerate((-1, 1)):
        hp = a['hips'][i]
        pitch = 0.0
        if ft:
            hip = F['out']((C.mix(hp[0], side * (a['hipw'] - 8), sit), hp[1]))
            foot = (ft[i][0] * (1 - sit) + side * (FOOT_GAP - 10 * running), -ft[i][1] - 11)
            toe = 8
            if not running and not ft[i][2] and WALK['pitch']:           # the foot rolls: heel up as it leaves, toe up as it lands
                u = ((F['walk'] / F['s'] / WALK['stride'] + 0.5 * i) % 1.0 - WALK['stance']) / (1 - WALK['stance'])
                pitch = WALK['pitch'] * math.sin(C.TAU * u) * math.sin(math.pi * u) ** 0.5
                foot = (foot[0], foot[1] - max(0.0, max(22 * math.sin(pitch), -6 * math.sin(pitch)) - ft[i][1]))   # and never dips under the ground
        else:
            hip = F['out'](hp)
            stand = (hp[0] + side * 4) if F['fixed'] else hip[0] + side * 4               # a groove keeps its feet where they stand
            foot = (C.mix(stand, hp[0] + side * 8, sit), -11 - lift + 0.25 * min(lift, 40) - 9 * sit)
            toe = side * 8 * (1 - sit)
        n = math.hypot(foot[0] - hip[0], foot[1] - hip[1])
        legs.append(dict(hip=hip, foot=foot, toe=toe, pitch=pitch, sit=0.0 if ft else sit, side=side,
                         length=max(n + 0.5, (F['base'] - hp[1] - 11) * 1.04), stretch=n + 0.5 - (F['base'] - hp[1] - 11) * 1.04,
                         bias=(side * 0.8 * (1 - sit) if not ft else 1.0, -0.4 - sit)))
    return legs


def _foot(ctx, leg, dark):
    """one foot: flat on the ground, tipped as it steps, or, sitting, its sole turned to us"""
    k, foot, toe = leg['sit'], leg['foot'], leg['toe']
    if not k and not leg['pitch']:
        look.block(ctx, lambda: C.rrect(ctx, foot[0] - 26 + toe, foot[1] - 12, 52, 24, 12), dark, shadow=False)
        return
    w, h = C.mix(52, 36, k), C.mix(24, 42, k)
    with C.at(ctx, foot[0], foot[1], rot=leg['pitch'] + leg['side'] * 0.16 * k):
        look.block(ctx, lambda: C.rrect(ctx, -w / 2 + toe, -h / 2, w, h, C.mix(12, 16, k)), dark, shadow=False)


def points(shape, gesture='idle', t=0.0, **kw):
    """where a mascot's hands, elbows, feet, head and top are, in its own frame (the ground point at 0, 0, s = 1,
    facing right), without drawing it: what the checks measure. kw: walk, run, lean, lift, squash, seed, hip, breath."""
    a = attach(shape)
    P = _pose_of(shape, gesture, t)
    F = _frame(a, P, t, **kw)
    pts = dict(head=F['out'](a['face'][:2]), top=F['out'](a['top']))
    for i, key in enumerate('LR'):
        sh, hand = _arm(a, P, F, i)
        pts['hand_' + key.lower()] = F['out'](hand)
        pts['elbow_' + key.lower()] = F['out'](_bend(sh, hand, a['arm'], _bias(P, key, 1 if i else -1)))
    for i, leg in enumerate(_legs(a, P, F)):
        pts['foot_' + 'lr'[i]] = leg['foot']
    return pts


def mascot(ctx, x, y, s=1.0, shape='blob', expr='happy', gesture='idle', t=0.0, color='primary', limbs='noodle',
           acc=(), acc_color='accent', emote=None, emote_k=1.0, walk=None, run=None, lean=0.0, lift=0.0, squash=(1.0, 1.0),
           facing=1, look_at=(0, 0), talk=0.0, seed=0, vx=0.0, reach_to=None, reach_k=1.0, turn=None, top=None, mark=None, look_to=None, tag='mascot',
           hip=None, breath=None, reach_l=None, reach_lk=None):
    """an original mascot: a body from SHAPES, a face from faces.EXPRESSIONS, limbs and a gesture from GESTURES.
    x, y: the ground point between the feet. s=1: about 250 px tall. expr: a name, or a plan [(time, name), ...] that
    `faces.acting` eases. gesture: a name, (a, b, k) or a plan
    [(time, name), ...]. walk: px walked so far (planted feet); run: px run so far (longer steps, a
    lean, pumping arms; the body stays level). lift, squash: from `jump`. acc: names from
    ACCESSORIES. emote: a name from EMOTES, eased by emote_k. limbs: 'noodle', 'stick' or None. vx: px a second, for
    the cape. turn: -1..1 slides the face toward one side (a walk turns it by itself). top: a name from TOPS (a
    tuft, a sprout, ears, horns). mark: a name from MARKS (belly, spots, stripes, cheeks), cut by the body. look_to: a point in the caller's coordinates
    that the eyes follow. reach_to: a point in the caller's coordinates that the right hand goes to (reach_k 0..1 eases it; with
    facing=-1 that hand is on the left of the picture); reach_l, reach_lk: the same for the left hand (reach_lk follows
    reach_k when it is not given). hip: (dx, dy) moves the body over its feet, which stay where they stand (from
    `groove`). breath: how deep it breathes, 0 for none (BREATH when not given). Returns the anchors hand, hand_l, hand_r,
    foot_l, foot_r, top, face, mouth and above (where a speech bubble's tail or an emote goes), as x, y in the caller's
    coordinates."""
    a = attach(shape)
    P = _pose_of(shape, gesture, t)
    col = look.S().col(color)
    dark = C.shade(col, -0.24)
    if look.S().col(acc_color) == col:                                   # what it wears never vanishes into its own colour
        acc_color = dark
    fx, fy, fr = a['face']
    floats = a['floats']
    sit = P['sit']
    if P.get('name') == 'sleep' and sit > 0.5:
        expr = 'sleepy'
    F = _frame(a, P, t, s, walk, run, lean, lift, squash, seed, hip, breath)
    walking, running, rot, by, sxq, syq, out = F['walking'], F['running'], F['rot'], F['by'], F['sx'], F['sy'], F['out']
    if turn is None:
        turn = 0.75 if walking else 0.0
    fx += C.clamp(turn, -1, 1) * a['turn']
    if walking and look_at == (0, 0):
        look_at = (0.9, 0)                                               # it looks where it walks
    m0 = ctx.get_matrix()
    f = 1 if facing >= 0 else -1
    for key, pt, kk in (('R', reach_to, reach_k), ('L', reach_l, reach_k if reach_lk is None else reach_lk)):
        if pt is not None and kk > 0:                                    # the caller's point, in the body's own frame
            tgt = F['back'](((pt[0] - x) / (s * f), (pt[1] - y) / s))
            k = C.clamp(kk)
            P = dict(P, **{key: (C.mix(P[key][0], tgt[0], k), C.mix(P[key][1], tgt[1], k))})
    if look_to is not None:                                              # the eyes follow a point of the picture
        dx, dy = (look_to[0] - x) / (s * f) - fx, (look_to[1] - y) / s - (by + fy)
        d = math.hypot(dx, dy) or 1.0
        g = min(1.0, d / 160)
        look_at = (g * dx / d, g * dy / d)
    anchors = {}
    with C.at(ctx, x, y):
        ctx.scale(s * (1 if facing >= 0 else -1), s)                    # facing -1 mirrors the whole mascot
        air = C.clamp(lift / 220)
        C.soft_shadow(ctx, 0, 4, (104 if not floats else 84) * (1 - 0.45 * air), 15 * (1 - 0.3 * air), (0.2 if not floats else 0.13) * (1 - 0.5 * air))
        legs = _legs(a, P, F) if limbs is not None else []
        for i, leg in enumerate(legs):
            _limb(ctx, leg['hip'], leg['foot'], leg['length'], leg['bias'], 10, limbs == 'noodle')
            _foot(ctx, leg, dark)
            anchors['foot_l' if i == 0 else 'foot_r'] = ctx.user_to_device(*leg['foot'])

        def arm(i, side):
            if limbs is None:
                return
            sh, hand = _arm(a, P, F, i)
            ang = _limb(ctx, sh, hand, a['arm'], _bias(P, 'L' if side < 0 else 'R', side), 10, limbs == 'noodle')
            _hand(ctx, hand, P['hl' if side < 0 else 'hr'], ang, side, dark)
            anchors['hand_l' if side < 0 else 'hand_r'] = ctx.user_to_device(*hand)

        with C.at(ctx, F['bx'], by, rot=rot):
            with C.at(ctx, 0, 0, sx=sxq, sy=syq):
                if 'cape' in acc:
                    _cape(ctx, a, t, vx / max(s, 1e-3) * (1 if facing >= 0 else -1), acc_color)
                if 'headphones' in acc:
                    el, er, ey = a['ears']
                    look.ink(ctx, lambda: (ctx.save(), ctx.translate((el + er) / 2, ey), ctx.scale((er - el) / 2 + 4, ey - a['top'][1] + 12),
                                           ctx.arc(0, 0, 1, math.pi, C.TAU), ctx.restore()), lw=10, col=line_col())
                if P['front'] <= 0.02:                                    # in front from the first frame of the move: no swap on the way
                    arm(0, -1); arm(1, 1)
                if top in ('ears', 'horns'):
                    _top(ctx, a, top, col, dark, t, rot)
                elif top is not None and top not in TOPS:
                    raise KeyError(f'no top {top!r}: one of {TOPS}')
                look.block(ctx, lambda: SHAPES[shape]['path'](ctx, t), col)
                if mark:
                    _mark(ctx, a, shape, mark, col, fx, t)
                if top in ('tuft', 'sprout'):
                    _top(ctx, a, top, col, dark, t, rot)
                if shape == 'leaf':
                    look.ink(ctx, lambda: (ctx.move_to(20, -226), ctx.curve_to(14, -214, 12, -204, 12, -192)), lw=5, col=dark)
                if isinstance(expr, str):
                    faces.face(ctx, fx, fy, fr, expr, t, seed=seed + 1, look_at=look_at, talk=talk)
                else:                                                    # a plan [(time, name), ...]: each change is eased
                    faces.acting(ctx, fx, fy, fr, expr, t, seed=seed + 1, look_at=look_at, talk=talk)
                _wear(ctx, dict(a, face=(fx, fy, fr)), shape, acc, acc_color, t, rot, dark)
                if P['front'] > 0.02:
                    arm(0, -1); arm(1, 1)
                anchors['top'] = ctx.user_to_device(*a['top'])
                anchors['face'] = ctx.user_to_device(fx, fy)
                anchors['mouth'] = ctx.user_to_device(fx, fy + 0.36 * fr)
                anchors['above'] = ctx.user_to_device(a['top'][0], a['top'][1] - 30 - (50 if top or any(h in acc for h in ('hat', 'cap', 'crown', 'antenna')) else 0))
        if sit > 0:                                                      # sitting, the feet point at us: in front of the body from
            for leg in legs:                                             # the first frame of the move (they are clear of it then)
                _foot(ctx, leg, dark)
        if emote and emote_k > 0.01:
            tx, ty = out(a['top'])
            ty -= 50 if top or any(h in acc for h in ('hat', 'cap', 'crown', 'antenna')) else 0      # above what it wears or grows
            with C.at(ctx, tx * 0.6 + (34 if emote in ('sweat', 'anger') else 0), ty - 26 + (40 if emote in ('sweat', 'anger') else 0)):
                _emote(ctx, emote, emote_k, t)
        C.log_box(ctx, -a['w'] - 6, by + a['top'][1] - 6, 2 * a['w'] + 12, -(by + a['top'][1] - 6), tag)     # the body, for the safe check
    res = {k: _to_user(m0, v) for k, v in anchors.items()}
    res['hand'] = res.get('hand_r', res['face'])
    for key, pt, kk in (('hand_r', reach_to, reach_k), ('hand_l', reach_l, reach_k if reach_lk is None else reach_lk)):
        if pt is not None and kk >= 0.999 and key in res and C.LOG is not None:
            gap = math.hypot(res[key][0] - pt[0], res[key][1] - pt[1])
            if gap > HAND * s * 0.5:                                     # a hand that holds a thing is ON it (owner, 14 Dec)
                hx, hy = res[key]
                C.SPILL.append(C._dev_box(ctx, hx - HAND * s, hy - HAND * s, 2 * HAND * s, 2 * HAND * s)
                               + (tag, f'!the hand of {tag} stops {gap:.0f} px short of what it holds (out of reach: move the '
                                        f'thing or the body, see mascots.reach_of)'))
    return res


def _to_user(m0, dev):
    inv = cairo.Matrix(m0.xx, m0.yx, m0.xy, m0.yy, m0.x0, m0.y0); inv.invert()
    return inv.transform_point(*dev)


def _top(ctx, a, kind, col, dark, t, rot):
    """what grows on the head, from the measured top and crown"""
    tx, ty = a['top']
    cx, cy, cw = a['crown']
    sw = 8 * math.sin(C.TAU * 0.35 * (t - 0.3)) - 60 * rot               # soft things follow a beat behind
    if kind == 'tuft':
        for i, dx in enumerate((-16, 0, 16)):
            look.ink(ctx, lambda dx=dx, i=i: (ctx.move_to(tx + dx * 0.4, ty + 5), ctx.curve_to(tx + dx * 0.6, ty - 16, tx + dx + sw * 0.5, ty - 26, tx + dx * 1.5 + sw, ty - 30 - 6 * (i == 1))), lw=7, col=line_col())
    elif kind == 'sprout':
        look.ink(ctx, lambda: (ctx.move_to(tx, ty + 5), ctx.curve_to(tx, ty - 14, tx + sw * 0.4, ty - 24, tx + sw * 0.6, ty - 34)), lw=7, col=line_col())
        for sg in (-1, 1):
            look.block(ctx, lambda sg=sg: (ctx.move_to(tx + sw * 0.6, ty - 34), ctx.curve_to(tx + sw * 0.6 + sg * 10, ty - 62, tx + sw + sg * 40, ty - 60, tx + sw + sg * 46, ty - 46),
                                           ctx.curve_to(tx + sw + sg * 34, ty - 30, tx + sw * 0.6 + sg * 14, ty - 28, tx + sw * 0.6, ty - 34), ctx.close_path()), 'secondary', shadow=False, lw=4)
    else:
        w = min(cw, 70)
        for sg in (-1, 1):
            bx = cx + sg * w * 0.62
            if kind == 'ears':
                look.block(ctx, lambda bx=bx, sg=sg: (ctx.move_to(bx - 24, cy + 16), ctx.curve_to(bx - 26 + sg * 8, cy - 30, bx + sg * 14 - 8, cy - 52, bx + sg * 16, cy - 52),
                                                      ctx.curve_to(bx + sg * 14 + 10, cy - 52, bx + 28 + sg * 6, cy - 26, bx + 24, cy + 16), ctx.close_path()), col, shadow=False)
            else:
                look.block(ctx, lambda bx=bx, sg=sg: (ctx.move_to(bx - 13, cy + 14), ctx.curve_to(bx - 10, cy - 14, bx + sg * 6, cy - 34, bx + sg * 22, cy - 44),
                                                      ctx.curve_to(bx + sg * 16, cy - 24, bx + 14, cy - 8, bx + 13, cy + 14), ctx.close_path()), dark, shadow=False)


def _mark(ctx, a, shape, kind, col, fx, t):
    """a marking on the body, cut by the body's own outline so it can never stand off it"""
    _, fy, fr = a['face']
    if kind == 'cheeks':
        for sg in (-1, 1):
            look.block(ctx, lambda sg=sg: C.oval(ctx, fx + sg * fr * 0.6, fy + fr * 0.2, fr * 0.15, fr * 0.1), C.shade(col, 0.4), shadow=False, outline=False)
        return
    if kind not in MARKS:
        raise KeyError(f'no mark {kind!r}: one of {MARKS}')
    with C.clip(ctx, lambda: SHAPES[shape]['path'](ctx, t)):
        if kind == 'belly':
            look.block(ctx, lambda: C.oval(ctx, a['face'][0], fy + fr * 1.55, fr * 0.9, fr * 0.8), C.shade(col, 0.45), shadow=False, outline=False)
        elif kind == 'spots':
            r = C.rnd(sum(map(ord, shape)))
            for i in range(7):
                an, d = r.uniform(0, C.TAU), r.uniform(1.0, 1.7)
                look.block(ctx, lambda an=an, d=d, i=i: ctx.arc(a['face'][0] + fr * d * math.cos(an), fy + fr * d * 0.9 * math.sin(an), 9 + 5 * (i % 3), 0, C.TAU), C.shade(col, -0.2), shadow=False, outline=False)
        elif kind == 'stripes':
            for i in range(3):
                yy = fy + fr * (0.85 + 0.36 * i)
                look.block(ctx, lambda yy=yy: C.rrect(ctx, -200, yy, 400, fr * 0.16, 0), C.shade(col, -0.2), shadow=False, outline=False)


def _cape(ctx, a, t, vx, col):
    (lx, sy), (rx, _) = a['sh']
    lag = C.clamp(-vx * 0.05, -46, 46) + 9 * C.wob(t - 0.3, 0.35)        # the hem follows a beat behind the body
    def path():
        w = a['w'] + 30                                                   # the hem flares past the body's widest point
        ctx.move_to(lx + 8, sy - 6); ctx.line_to(rx - 8, sy - 6)
        ctx.curve_to(rx + 30, sy + 30, w - 8 + lag * 0.5, -40, w + lag, 12)
        ctx.curve_to(w * 0.4 + lag, 28, -w * 0.4 + lag, 2, -w + lag, 14)
        ctx.curve_to(-w + 8 + lag * 0.5, -40, lx - 30, sy + 30, lx + 8, sy - 6); ctx.close_path()
    look.block(ctx, path, col)


def _wear(ctx, a, shape, acc, col, t, rot, dark):
    """the accessories that sit on the body, each placed from the measured attach points"""
    fx, fy, fr = a['face']
    cx, cy, cw = a['crown']
    tx, ty = a['top']
    for name in acc:
        if name == 'glasses':
            for side in (-1, 1):
                look.ink(ctx, lambda side=side: ctx.arc(fx + side * fr * 0.36, fy - fr * 0.1, fr * 0.25, 0, C.TAU), lw=5.5)
            look.ink(ctx, lambda: (ctx.move_to(fx - fr * 0.11, fy - fr * 0.1), ctx.line_to(fx + fr * 0.11, fy - fr * 0.1)), lw=5.5)
        elif name == 'headphones':
            el, er, ey = a['ears']
            for xx in (el, er):
                look.block(ctx, lambda xx=xx: C.rrect(ctx, xx - 13, ey - 26, 26, 52, 12), col, shadow=False)
        elif name == 'bowtie':
            ny = min(fy + 0.98 * fr, -20)
            bx = fx
            look.block(ctx, lambda: (C.poly(ctx, [(bx, ny), (bx - 30, ny - 17), (bx - 30, ny + 17)]), C.poly(ctx, [(bx, ny), (bx + 30, ny - 17), (bx + 30, ny + 17)])), col, shadow=False)
            look.block(ctx, lambda: ctx.arc(bx, ny, 8, 0, C.TAU), col, shadow=False)
        elif name == 'scarf':
            ny = min(fy + 0.9 * fr, -30)
            with C.clip(ctx, lambda: SHAPES[shape]['path'](ctx, t)):                   # the band is cut by the body itself
                look.block(ctx, lambda: C.rrect(ctx, -180, ny - 13, 360, 28, 0), col, shadow=False)
            sw = 10 * math.sin(C.TAU * 0.35 * (t - 0.3)) - 60 * rot                    # the tail hangs, a beat behind
            x0 = _span(shape, ny)[0] + 22
            look.block(ctx, lambda: C.poly(ctx, [(x0 - 12, ny + 8), (x0 + 12, ny + 8), (x0 + 14 + sw, min(ny + 62, -2)), (x0 - 12 + sw, min(ny + 62, -2))]), col, shadow=False)
        elif name == 'antenna':
            sw = 14 * math.sin(C.TAU * 0.35 * (t - 0.35)) - 90 * rot
            look.ink(ctx, lambda: (ctx.move_to(tx, ty + 6), ctx.curve_to(tx, ty - 24, tx + sw * 0.4, ty - 40, tx + sw, ty - 54)), lw=7, col=line_col())
            look.block(ctx, lambda: ctx.arc(tx + sw, ty - 58, 12, 0, C.TAU), col, shadow=False)
        elif name == 'crown':
            w = min(cw, 54)
            y0 = cy + 4
            look.block(ctx, lambda: C.poly(ctx, [(cx - w, y0), (cx - w * 1.12, y0 - 50), (cx - w * 0.5, y0 - 26), (cx, y0 - 60),
                                                 (cx + w * 0.5, y0 - 26), (cx + w * 1.12, y0 - 50), (cx + w, y0)]), col, shadow=False)
        elif name == 'hat':
            w = min(cw, 60)
            hh = max(62, cy - ty + 12)                                               # tall enough to cover a pointed top
            look.block(ctx, lambda: (C.rrect(ctx, cx - w * 0.72, cy - hh, w * 1.44, hh + 4, 8), C.rrect(ctx, cx - w * 1.25, cy - 6, w * 2.5, 16, 8)), 'ink' if look.S().outline else dark, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, cx - w * 0.72, cy - 22, w * 1.44, 14, 0), col, shadow=False, outline=False)
        elif name == 'cap':
            w = min(cw, 62)
            hh = max(w, cy - ty + 10)
            def dome():
                ctx.new_sub_path(); ctx.save(); ctx.translate(cx, cy); ctx.scale(w, hh); ctx.arc(0, 0, 1, math.pi, C.TAU); ctx.restore(); ctx.close_path()
                C.rrect(ctx, cx + w * 0.2, cy - 12, w * 1.35, 14, 7)
            look.block(ctx, dome, col, shadow=False)
            look.block(ctx, lambda: ctx.arc(cx, cy - hh, 6, 0, C.TAU), col, shadow=False)


# ---------- words: a speech bubble from the mouth's side, a sign on the hands ----------
def say(ctx, text, anchors, size=30, k=1.0, fill='paper', col='ink', fname='text', margin=40):
    """a speech bubble for the mascot whose anchors these are (what `mascot` returned): it grows out of the point above
    the head, k 0..1, leans to the side with more room and stays inside the frame; the words are fitted to it."""
    if k <= 0.01:
        return None
    ax, ay = anchors['above']
    w, h = C.pill_size(text, size, fname)
    w = max(w, h * 1.6)
    left = ax > C.W / 2                                                  # the bubble opens toward the middle of the picture
    bx = ax - w + h / 2 + 8 if left else ax - h / 2 - 8
    bx = C.clamp(bx, margin, C.W - margin - w)
    by = max(margin, ay - h - 44)
    tip = C.clamp(ax, bx + h / 2, bx + w - h / 2)
    with C.at(ctx, tip, by + h + 40, scale=C.out_back(C.clamp(k))):
        ox, oy = bx - tip, -h - 40
        look.block(ctx, lambda: (C.rrect(ctx, ox, oy, w, h, h / 2), C.poly(ctx, [(-20, -42), (20, -42), (0, 0)])), fill)
        C.log_box(ctx, ox, oy, w, h, text)
        with C.inside(ctx, ox, oy, w, h, 'speech bubble'):
            C.text_box(ctx, text, ox, oy, w, h, size, look.S().col(col), fname)
    return (bx, by, w, h)


def sign(ctx, text, anchors, s=1.0, w=280, h=90, size=40, k=1.0, fill='paper', col='ink', fname='display'):
    """a sign resting on both hands of a mascot in the 'hold_up' gesture (pass the anchors `mascot` returned and its
    size s): its lower edge lies on hand_l and hand_r and tilts with them; k 0..1 grows it from the hands; the words
    are fitted inside it."""
    if k <= 0.01:
        return
    (x0, y0), (x1, y1) = sorted((anchors['hand_l'], anchors['hand_r']))
    w, h, size = w * s, h * s, size * s
    with C.at(ctx, (x0 + x1) / 2, (y0 + y1) / 2 - HAND * 0.5 * s, rot=math.atan2(y1 - y0, x1 - x0), scale=C.out_back(C.clamp(k))):
        look.card(ctx, -w / 2, -h, w, h, fill, r=min(18 * s, h / 4), tag='sign')
        with C.inside(ctx, -w / 2, -h, w, h, 'sign'):
            C.text_box(ctx, text, -w / 2, -h, w, h, size, look.S().col(col), fname)


def peek(ctx, x, y_edge, s=1.0, k=1.0, shape='blob', t=0.0, show=0.78, **kw):
    """a mascot looking over an edge (the top of a card, a wall, the bottom of the frame): it rises from behind the
    line y_edge, k 0..1 eased by the caller, until `show` of its body stands above it, and both hands hold the edge.
    Everything under the edge is cut away, so draw the thing it hides behind FIRST. Returns the anchors."""
    a = attach(shape)
    base = 34 if a['floats'] else LEG
    up = C.clamp(k) * (show * -a['top'][1] + 12) - 12                    # how much of the body is above the edge (hidden whole at k=0)
    return _peek(ctx, x, y_edge, s, up, shape, t, a, base, kw)


def _peek(ctx, x, y_edge, s, up, shape, t, a, base, kw):
    top_h = -a['top'][1]
    y = y_edge + s * (base + top_h - up)                                 # the top of the body is `up` above the edge
    P = dict(pose(shape, 'idle', t))
    ey = -(top_h - up)                                                   # the edge, in the body's own frame
    g = C.clamp(max(up, 0) / (0.3 * top_h))                                      # the hands come up first and take hold
    gx = min(a['w'] * 0.8, a['sh'][1][0] + a['arm'] * 0.5)
    P['L'], P['R'] = (C.mix(P['L'][0], -gx, g), C.mix(ey + 40, ey, g)), (C.mix(P['R'][0], gx, g), C.mix(ey + 40, ey, g))
    P['front'] = 1.0
    ctx.save()
    ctx.rectangle(x - 400 * s, y_edge - 900 * s, 800 * s, 900 * s); ctx.clip()
    an = mascot(ctx, x, y, s, shape, gesture=P, t=t, **kw)
    ctx.restore()
    col = look.S().col(kw.get('color', 'primary'))
    for key in ('hand_l', 'hand_r'):                                     # the mittens lie over the edge, in front of it
        if key in an and g > 0.5:
            with C.at(ctx, an[key][0], y_edge, scale=s):
                look.block(ctx, lambda: C.rrect(ctx, -HAND - 2, -HAND * 0.9, 2 * HAND + 4, HAND * 1.7, HAND * 0.8), C.shade(col, -0.24), shadow=False, lw=4)
    return an


# ---------- one film's mascot, defined once ----------
class Mascot:
    """a film's own mascot, defined once in cast.py and drawn everywhere the same: `BLOOP = Mascot(shape='drop',
    color='primary', top='sprout', mark='cheeks')`, then `BLOOP(ctx, x, y, 1.0, 'joy', 'wave', t=t)`."""

    def __init__(self, shape='blob', color='primary', **look_kw):
        if shape not in SHAPES:
            raise KeyError(f'no shape {shape!r}: one of {tuple(SHAPES)}')
        self.kw = dict(shape=shape, color=color, **look_kw)

    def __call__(self, ctx, x, y, s=1.0, expr='happy', gesture='idle', t=0.0, **kw):
        """draw it: the same arguments as `mascot`, with this mascot's look filled in; returns the anchors"""
        return mascot(ctx, x, y, s, expr=expr, gesture=gesture, t=t, **dict(self.kw, **kw))

    def sheet(self, path, title='MASCOT'):
        """the review sheet of this one mascot on the current brand: every expression, every gesture, a walk strip,
        and the small size. Look at it before the mascot goes into a shot."""
        S = look.S()
        ex = list(faces.EXPRESSIONS)
        W, H = 1920, 1680
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        C.src(ctx, S.bg); ctx.paint()
        fg = S.on('bg')
        look.label(ctx, title, 50, 56, 26, fg, 'display', 'l')
        for i, e in enumerate(ex):
            x, y = 110 + (i % 16) * 114, 250
            self(ctx, x, y, 0.42, e, t=1.0)
            look.label(ctx, e, x, y + 30, 12, fg, 'mono')
        for i, g in enumerate(GESTURES):
            x, y = 130 + (i % 9) * 207, 560 + (i // 9) * 300
            look.ink(ctx, lambda: (ctx.move_to(x - 80, y), ctx.line_to(x + 80, y)), lw=3, col='muted')
            self(ctx, x, y, 0.62, 'thinking' if g == 'think' else 'happy', g, t=0.4)
            look.label(ctx, g, x, y + 34, 15, fg, 'mono')
        y = 1180
        look.ink(ctx, lambda: (ctx.move_to(40, y), ctx.line_to(1880, y)), lw=3, col='muted')
        for i in range(8):
            d = i * STRIDE / 8 * 0.6
            self(ctx, 110 + i * 150, y, 0.6, t=i * 0.1, **({'walk': d} if not attach(self.kw['shape'])['floats'] else {'lean': 0.12}))
        lf, sq = jump(1.35, 1.0)
        self(ctx, 1400, y, 0.6, 'joy', 'cheer', t=1.35, lift=lf * 0.6, squash=sq)
        self(ctx, 1560, y, 0.6, 'surprised', t=1.0, facing=-1, emote='!')
        self(ctx, 1730, y, 0.6, 'sleepy', 'sleep', t=1.0, emote='zzz')
        look.label(ctx, 'walk (or drift), a jump, facing left, asleep', 960, y + 40, 15, fg, 'mono')
        y = 1590
        look.ink(ctx, lambda: (ctx.move_to(40, y), ctx.line_to(1880, y)), lw=3, col='muted')
        for i, sc in enumerate((1.0, 0.7, 0.48, 0.32, 0.2)):
            self(ctx, 180 + i * 260 - i * i * 18, y, sc, 'joy' if i % 2 else 'happy', 'wave' if i == 0 else 'idle', t=0.6)
        m = meet(ctx, 1330, 1560, y, 2.0, 2.0, self.kw, self.kw, s=0.6)
        look.label(ctx, f'sizes 250 to 50 px; two of them meeting (gap {m["gap"]:.0f} px)', 960, y + 40, 15, fg, 'mono')
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        surf.write_to_png(path)
        return path


# ---------- crowds and pairs ----------
def from_seed(seed):
    """a mascot picked by a number, for a crowd: keyword arguments for `mascot` (shape, colour, limbs, accessory).
    Seeds 0..n-1 never give the same shape and colour twice while n is under 48."""
    cols = ('primary', 'secondary', 'accent', 'soft')
    names = list(SHAPES)
    i = (seed * 7 + 3) % (len(names) * len(cols))
    r = C.rnd(seed * 97 + 11)
    shape, color = names[i % len(names)], cols[(i // len(names) + i) % len(cols)]
    accs = [x for x in ('hat', 'cap', 'glasses', 'bowtie', 'scarf', 'antenna', 'headphones', None, None, None)]
    pick = r.choice(accs)
    return dict(shape=shape, color=color, limbs=r.choice(('noodle', 'noodle', 'stick')), acc=(pick,) if pick else (),
                acc_color=next(c for c in cols[::-1] if c != color), seed=seed)


def reach_of(shape, s=1.0):
    """how far to the side of its middle a mascot's hand can reach at shoulder height, in px"""
    a = attach(shape)
    return (a['sh'][1][0] + a['arm'] * 0.97) * s


def meet(ctx, xa, xb, y, t, t0, a, b, s=1.0, kind='high_five', hold=0.5):
    """two mascots whose hands really meet at t0: a (keyword arguments for `mascot`) stands at xa and b at xb, facing
    each other. kind 'high_five': both hands swing up and slap (a wind-up first, a spark at the hit); 'hand_over': a
    holds a thing out, b takes it. Returns {'point', 'prop', 'gap', 'a', 'b'}: where the hands meet, where the prop is
    now (draw it there), and the px between the two hands at this moment (0 while they touch)."""
    aa, ab = attach(a.get('shape', 'blob')), attach(b.get('shape', 'blob'))
    ba, bb = (34 if aa['floats'] else LEG), (34 if ab['floats'] else LEG)
    span = xb - xa
    ra, rb = reach_of(a.get('shape', 'blob'), s) * 0.9, reach_of(b.get('shape', 'blob'), s) * 0.9
    mx = xa + span * ra / (ra + rb) if span > ra + rb else C.clamp((xa + xb) / 2, xb - rb, xa + ra)
    sya, syb = y + s * (aa['sh'][1][1] - ba), y + s * (ab['sh'][1][1] - bb)      # the two shoulders, on the picture
    sxa, sxb = xa + s * aa['sh'][1][0], xb - s * ab['sh'][1][0]
    lo = max(sya - math.sqrt(max(0.0, (0.9 * s * aa['arm']) ** 2 - (mx - sxa) ** 2)),
             syb - math.sqrt(max(0.0, (0.9 * s * ab['arm']) ** 2 - (sxb - mx) ** 2)))   # the highest point both can reach
    my = max(lo, (sya + syb) / 2 - (0.6 * s * min(aa['arm'], ab['arm']) if kind == 'high_five' else 0.0))
    my = min(my, min(sya + math.sqrt(max(0.0, (0.9 * s * aa['arm']) ** 2 - (mx - sxa) ** 2)), syb + math.sqrt(max(0.0, (0.9 * s * ab['arm']) ** 2 - (sxb - mx) ** 2))))
    if kind == 'high_five':
        k = C.anticipate(t, t0 - 0.45, 0.45, back=0.18) if t < t0 else 1 - C.smooth(C.lin(t, t0 + 0.12, t0 + 0.12 + hold))
        k = min(k, 1.0)
        ga = gb = 'idle'
    else:
        k = C.inout(C.lin(t, t0 - 0.5, t0)) * (1 - C.inout(C.lin(t, t0 + hold, t0 + hold + 0.45)))
        ga, gb = ('hold', 'idle', C.inout(C.lin(t, t0 + hold, t0 + hold + 0.45))), ('idle', 'hold', C.inout(C.lin(t, t0, t0 + hold + 0.45)))
    lean = 0.07 * max(k, 0)
    ka = dict(dict(gesture=ga), **a)
    kb = dict(dict(gesture=gb), **b)
    off = 0.9 * HAND * s                                                 # palms touch: the mittens meet edge to edge
    A = mascot(ctx, xa, y, s, t=t, reach_to=(mx - off, my), reach_k=k, lean=lean, facing=1, look_at=(0.8, 0), **ka)
    B = mascot(ctx, xb, y, s, t=t, reach_to=(mx + off, my), reach_k=k, lean=lean, facing=-1, look_at=(0.8, 0), **kb)
    ha, hb = A['hand_r'], B['hand_r']
    if kind == 'high_five' and t0 <= t < t0 + 0.35:                      # the slap: a few short rays, eased out
        u = (t - t0) / 0.35
        for i in range(7):
            an = -math.pi / 2 + (i - 3) * 0.5
            look.ink(ctx, lambda an=an: (ctx.move_to(mx + s * (22 + 34 * u) * math.cos(an), my + s * (22 + 34 * u) * math.sin(an)),
                                        ctx.line_to(mx + s * (34 + 44 * u) * math.cos(an), my + s * (34 + 44 * u) * math.sin(an))), lw=5 * (1 - u) + 0.5, col='accent')
    prop = ha if t < t0 + hold * 0.5 else hb                              # the hands touch then, so the prop does not jump
    return dict(point=(mx, my), prop=prop, gap=max(0.0, math.hypot(ha[0] - hb[0], ha[1] - hb[1]) - 2 * off), a=A, b=B)


def crowd_picks(n, seed=0):
    """n mascots for a crowd (keyword arguments for `mascot`): no twins, and neighbours differ in shape and in colour"""
    picks, used = [], set()
    i = seed * 13
    while len(picks) < n:
        kw = from_seed(i); i += 1
        if (kw['shape'], kw['color']) in used and len(used) < 48:
            continue
        if picks and (picks[-1]['shape'] == kw['shape'] or picks[-1]['color'] == kw['color']) and len(used) < 40:
            continue
        used.add((kw['shape'], kw['color'])); picks.append(kw)
    return picks


def crowd(ctx, x0, x1, y, n, t, s=0.5, seed=0, cheer=0.0, look_to=None, rows=2):
    """n different mascots standing between x0 and x1 in `rows` staggered rows (the back row first, smaller and
    higher). cheer 0..1 raises their arms one after another (a wave through the crowd, eased; nobody bounces).
    No two share a shape and a colour, and neighbours never share a shape. Returns their (x, y, s) in drawing order."""
    picks = crowd_picks(n, seed)
    out = []
    per = [n // rows + (1 if r < n % rows else 0) for r in range(rows)]
    j = 0
    for r in range(rows - 1, -1, -1):                                    # the back row first
        depth = r / max(1, rows - 1) if rows > 1 else 0.0
        sc = s * (1 - 0.22 * depth)
        for c in range(per[r]):
            kw = picks[j]; j += 1
            xx = x0 + (x1 - x0) * (c + 0.5) / max(per[r], 1)
            yy = y - 130 * s * depth                              # the back row stands a little up the picture, behind the gaps
            k = C.smooth(C.clamp(cheer * (1 + 0.5) - 0.5 * (xx - x0) / max(1.0, x1 - x0)) / 1.0)
            mascot(ctx, xx, yy, sc, expr='joy' if k > 0.5 else 'happy', gesture=('idle', 'cheer', k), t=t + j * 0.37, look_to=look_to, tag=f'crowd{j}', **kw)
            out.append((xx, yy, sc))
    return out


# ---------- the review sheets and the checks ----------
POP = 48            # px (at s = 1) a hand, an elbow, a foot or the head may move in one frame at 30 fps: more is a pop


_CHANGES = {}


def _blend_plain(a, b, k):
    """the blend as it was before the hands learnt their way round the head (each hand the short way round its
    shoulder): kept as the broken case that the checks must catch"""
    o = dict(b if k > 0.5 else a)
    sh = attach(b['shape'])['sh']
    for key, (sx, sy), side in (('L', sh[0], -1), ('R', sh[1], 1)):
        a0, r0 = math.atan2(side * (a[key][0] - sx), a[key][1] - sy), math.hypot(a[key][0] - sx, a[key][1] - sy)
        a1, r1 = math.atan2(side * (b[key][0] - sx), b[key][1] - sy), math.hypot(b[key][0] - sx, b[key][1] - sy)
        an, r = a0 + ((a1 - a0 + math.pi) % C.TAU - math.pi) * k, C.mix(r0, r1, k)
        o[key] = (sx + side * r * math.sin(an), sy + r * math.cos(an))
    for key in ('lean', 'sit', 'front', 'ebx', 'eby'):
        o[key] = C.mix(a[key], b[key], k)
    return o


def change_faults(shape, ga, gb, t0=1.0, fps=30, via=None, ease=EASE):
    """one gesture change on one shape, played at `fps` from t0: (moves, faults). moves: the most a hand, an elbow, a
    foot and the head move in one frame, in px at s = 1, as a dict. faults: a list, one line for a hand that passes
    over the mouth and one for a hand that goes deeper into the face than where it starts or ends (it went through
    the face, not round it). via: a blend function to judge in place of `blend` (the self-test passes broken ones)."""
    a = attach(shape)
    fx, fy, fr = a['face']
    mouth, (zx, zy, zr) = (fx, fy + 0.36 * fr), face_zone(shape)
    moves, faults, prev = dict(hand=0.0, elbow=0.0, foot=0.0, head=0.0), [], None
    for n in range(-1, int(ease * SIT_EASE * fps) + 3):
        t = t0 + n / fps
        g = gesture_at([(t0 - 9.0, ga), (t0, gb)], t, ease)              # the change as a film's plan plays it
        k = g[2] if isinstance(g, tuple) else 1.0 if t >= t0 else 0.0
        A, B = pose(shape, ga, t), pose(shape, gb, t)
        P = A if k <= 0 else B if k >= 1 else (via or blend)(A, B, k)
        cur = points(shape, P, t, breath=0)
        if prev:
            for key in cur:
                kind = key.split('_')[0] if '_' in key else 'head'
                moves[kind] = max(moves[kind], math.hypot(cur[key][0] - prev[key][0], cur[key][1] - prev[key][1]))
        prev = cur
        if 0 < k < 1:
            for key in 'LR':
                if P['front'] > 0.02 and math.hypot(P[key][0] - mouth[0], P[key][1] - mouth[1]) < HAND + 0.3 * fr:
                    faults.append(f'the {key} hand passes over the mouth')
                deep = min(math.hypot(A[key][0] - zx, A[key][1] - zy), math.hypot(B[key][0] - zx, B[key][1] - zy), zr)
                if math.hypot(P[key][0] - zx, P[key][1] - zy) < deep - 1.0:
                    faults.append(f'the {key} hand goes through the face ({deep - math.hypot(P[key][0] - zx, P[key][1] - zy):.0f} px deeper than where it starts or ends)')
    return moves, sorted(set(faults))


def all_changes(shapes=None, starts=(1.0, 1.37), via=None):
    """every gesture after every other on every shape: (the worst (px, shape, from, to) per kind of point, as a dict;
    the failures as lines). A change fails when a point moves more than POP px in a frame at 30 fps or a hand crosses
    the face. starts: the moments the changes begin at (the waving gestures are at another point of their wave)."""
    key = (tuple(shapes or SHAPES), tuple(starts), via)
    if key in _CHANGES:                                                  # (the sheets and the checks ask for the same answer)
        return _CHANGES[key]
    worst, bad = {}, []
    for shape in shapes or SHAPES:
        for ga in GESTURES:
            for gb in GESTURES:
                if ga == gb:
                    continue
                for t0 in starts if {ga, gb} & {'wave', 'cheer', 'clap', 'dance'} else starts[:1]:
                    moves, faults = change_faults(shape, ga, gb, t0, via=via)
                    for kind, v in moves.items():
                        if v > worst.get(kind, (0,))[0]:
                            worst[kind] = (v, shape, ga, gb)
                        if v > POP:
                            bad.append(f'{shape}: from {ga} to {gb} the {kind} moves {v:.0f} px in one frame at 30 fps (a pop: the limit is {POP})')
                    bad += [f'{shape}: from {ga} to {gb} {f}' for f in faults]
    _CHANGES[key] = (worst, bad)
    return worst, bad


def walk_measure(shape='blob', frames=120):
    """one walk cycle of a shape, measured: dict(bounce: px the head rises and falls, shift: px it goes from side to
    side, lift: px the swinging foot leaves the ground, low_on_contact: the head is lowest as a foot lands, loop: px
    between the first pose and the pose one cycle later, step: the most any point moves between two of `frames` poses)"""
    cyc = [points(shape, 'idle', 0.0, walk=WALK['stride'] * n / frames, breath=0, seed=0) for n in range(frames + 1)]
    ys, xs = [c['head'][1] for c in cyc], [c['head'][0] for c in cyc]
    lift = max(-min(c['foot_l'][1], c['foot_r'][1]) - 11 for c in cyc)
    step = max(math.hypot(p[k][0] - q[k][0], p[k][1] - q[k][1]) for p, q in zip(cyc, cyc[1:]) for k in p if not k.startswith('foot'))
    return dict(bounce=max(ys) - min(ys), shift=max(xs) - min(xs), lift=lift, low_on_contact=ys.index(max(ys)) % (frames // 2) in (0, 1, frames // 2 - 1),
                loop=max(math.hypot(cyc[0][k][0] - cyc[-1][k][0], cyc[0][k][1] - cyc[-1][k][1]) for k in cyc[0]), step=step)


def groove_measure(shape, beats, t0, t1, fps=30, against=None, hits=None, **kw):
    """a groove on one shape, played at `fps` and measured: dict(drift: the most a foot moves in the whole groove, px;
    off_beat: how many beats inside it the body is NOT at its lowest on (within a frame); off_side: how many of the
    beats it should land on a side on where it is not farthest out; bounce: px the body comes up between two beats (the
    middle one of all); late_hit: how many accents the hand is not at the hit's pose ON, or the body not up; step: the most a
    hand, an elbow, the head or the top moves in a frame; stretch: px a leg is pulled longer than it is; start: px
    anything moves in the first and last frame). against, hits: the beat and the accent times to judge it by (the
    self-tests pass times that are not the groove's own)."""
    judge = beats if against is None else against
    hits = list(kw.get('accents', ())) if hits is None else hits
    frames = [t0 - 2 / fps + n / fps for n in range(int((t1 - t0) * fps) + 5)]
    a = attach(shape)
    pts, hips, poses, stretch = [], [], [], 0.0
    for t in frames:
        g = groove(t, t0, t1, beats, **kw)
        P = _pose_of(shape, g.get('gesture', 'idle'), t)
        F = _frame(a, P, t, lean=g['lean'], squash=g['squash'], hip=g['hip'], breath=0)
        hips.append((F['bx'], F['by']))                                  # where the body really is, over its feet
        poses.append(P)
        pts.append(points(shape, P, t, lean=g['lean'], squash=g['squash'], hip=g['hip'], breath=0))
        stretch = max([stretch] + [leg['stretch'] for leg in _legs(a, P, F)])
    feet_keys = [k for k in pts[0] if k.startswith('foot')]
    drift = max([0.0] + [math.hypot(p[k][0] - pts[0][k][0], p[k][1] - pts[0][k][1]) for p in pts for k in feet_keys])
    step = [max(math.hypot(p[k][0] - q[k][0], p[k][1] - q[k][1]) for k in p if not k.startswith('foot')) for p, q in zip(pts, pts[1:])]
    ease = kw.get('ease', 0.8)

    def at(b):
        return min(range(len(frames)), key=lambda n: abs(frames[n] - b))
    inside = [b for b in judge if t0 + ease + 0.05 < b < t1 - ease - 0.05]
    plain = [b for b in inside if all(abs(b - h) > 0.12 for h in hits)]  # a hit comes UP on its time: judged by itself
    off_beat = off_side = late_hit = 0
    ups = []
    for b in plain:
        i = at(b)
        lo = max(range(max(0, i - 4), min(len(frames), i + 5)), key=lambda n: hips[n][1])
        off_beat += abs(lo - i) > 1
        if all(abs(b - h) > 0.8 for h in hits):
            ups.append(hips[i][1] - min(hips[n][1] for n in range(max(0, i - 9), min(len(frames), i + 10))))
    per = kw.get('per', 2)
    b0 = round(_beat(beats, min((x for x in kw['bars'] if x >= t0 - 1e-6), default=0.0))) if kw.get('bars') else 0
    for b in inside:
        n = round(_beat(judge, b)) - b0
        if n % per == 0:
            i = at(b)
            far = max(range(max(0, i - 4), min(len(frames), i + 5)), key=lambda m: abs(hips[m][0]))
            off_side += abs(far - i) > 1 or (hips[i][0] > 0) != ((n // per) % 2 == 1)
    for h in hits:
        i = at(h)

        def off(n):                                                      # how far the right hand is from the hit's own pose
            q = pose(shape, kw.get('hit', 'cheer'), frames[n])['R']
            return math.hypot(poses[n]['R'][0] - q[0], poses[n]['R'][1] - q[1])
        late_hit += off(i) > 3 or off(i - 7) < 30 or hips[i][1] > min(hips[n][1] for n in range(i - 6, i + 7)) + 4
    return dict(drift=drift, off_beat=off_beat, off_side=off_side, bounce=sorted(ups)[len(ups) // 2] if ups else 0.0, late_hit=late_hit,
                step=max(step), stretch=stretch, start=max(step[0], step[1], step[-1], step[-2]), beats=len(inside))


def checks():
    """every check of the module as a list of failures (empty = all pass)"""
    bad = []
    for name in SHAPES:
        a = attach(name)
        fx, fy, fr = a['face']
        pts = dict(face=(fx, fy), sh_l=a['sh'][0], sh_r=a['sh'][1], hip_l=a['hips'][0], hip_r=a['hips'][1], top=(a['top'][0], a['top'][1] + 2),
                   eye_l=(fx - 0.36 * fr, fy - 0.1 * fr), eye_r=(fx + 0.36 * fr, fy - 0.1 * fr), mouth=(fx, fy + 0.36 * fr))
        for k, p in pts.items():
            if not _inside(name, *p):
                bad.append(f'{name}: attach point {k} {p} is off the body')
        for sg in (-1, 1):
            for ex in (-0.36, 0.36):
                if not _inside(name, fx + sg * a['turn'] + ex * fr, fy - 0.1 * fr):
                    bad.append(f'{name}: an eye leaves the body at turn {sg}')
        mouth = (fx, fy + 0.36 * fr)
        for g in GESTURES:
            for i in range(12):
                p = pose(name, g, i / 12)
                for key, sh in (('L', a['sh'][0]), ('R', a['sh'][1])):
                    if math.hypot(p[key][0] - sh[0], p[key][1] - sh[1]) > a['arm'] + 0.01:
                        bad.append(f'{name}/{g}: the {key} hand is out of the arm\'s reach (a floating hand)')
                    if math.hypot(p[key][0] - mouth[0], p[key][1] - mouth[1]) < HAND + 0.3 * fr and p['front'] > 0.5:
                        bad.append(f'{name}/{g}: the {key} hand covers the mouth')
    plan = [(i * 0.9, g) for i, g in enumerate(GESTURES + ('idle',))]
    for name in SHAPES:                                       # nothing pops: no hand or elbow jumps between two frames
        prev = None
        for n in range(int(plan[-1][0] * 60) + 60):
            cur = limb_points(name, gesture_at(plan, n / 60), n / 60)
            if prev:
                step = max(math.hypot(p[0] - q[0], p[1] - q[1]) for a1, b1 in zip(prev, cur) for p, q in zip(a1, b1))
                if step > 24:
                    bad.append(f'{name}: an arm jumps {step:.0f} px in one frame at {n / 60:.2f} s ({gesture_at(plan, n / 60)})')
            prev = cur
    d = foot_drift()
    if d >= 0.5:
        bad.append(f'walk: a planted foot slides {d:.2f} px a frame')
    d = foot_drift(RUN['stride'], stance=RUN['stance'])
    if d >= 0.5:
        bad.append(f'run: a planted foot slides {d:.2f} px a frame')
    f0, f1 = feet(0.0), feet(STRIDE)
    if any(abs(p[0] - q[0]) > 1e-6 or abs(p[1] - q[1]) > 1e-6 for p, q in zip(f0, f1)):
        bad.append('walk: the cycle does not loop')
    lifts = [jump(i / 60, 1.0)[0] for i in range(150)]
    if sum(1 for i in range(1, 149) if lifts[i] > lifts[i - 1] and lifts[i] >= lifts[i + 1] and lifts[i] > 1) != 1:
        bad.append('jump: more than one arc')
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    for name in SHAPES:                                       # every option draws on every shape, and the anchors come back
        for g in GESTURES:
            for kw in (dict(), dict(limbs='stick', facing=-1, walk=37.0), dict(limbs=None, run=120.0, acc=ACCESSORIES), dict(lift=60, squash=(0.9, 1.11), top='ears', mark='spots', emote='?')):
                try:
                    an = mascot(ctx, 30, 60, 0.2, name, 'joy', g, t=0.7, **kw)
                    if kw.get('limbs', 1) and not all(k in an for k in ('hand', 'hand_l', 'hand_r', 'top', 'face', 'mouth', 'above')):
                        bad.append(f'{name}/{g}: an anchor is missing')
                except Exception as e:
                    bad.append(f'{name}/{g} {kw}: {type(e).__name__}: {e}')
    for kind in ('high_five', 'hand_over'):
        for na in SHAPES:
            for nb in ('blob', 'bolt', 'ghost'):
                d = (reach_of(na) + reach_of(nb)) * 0.8
                for tt in (2.0, 2.1):
                    g = meet(ctx, 0, d, 0, tt, 2.0, dict(shape=na), dict(shape=nb), kind=kind)['gap']
                    if g > 1.0:
                        bad.append(f'meet {kind} {na}+{nb} at {tt}: the hands are {g:.1f} px apart')
    for sd in range(6):                                       # a crowd: no twins, no two neighbours of one shape or colour
        picks = crowd_picks(16, sd)
        if len({(k['shape'], k['color']) for k in picks}) != 16:
            bad.append(f'crowd seed {sd}: twins')
        if any(p1['shape'] == p2['shape'] or p1['color'] == p2['color'] for p1, p2 in zip(picks, picks[1:])):
            bad.append(f'crowd seed {sd}: two neighbours share a shape or a colour')
    seen = {(from_seed(i)['shape'], from_seed(i)['color']) for i in range(48)}
    if len(seen) != 48:
        bad.append(f'from_seed: only {len(seen)} different mascots in 48 seeds')
    bad += all_changes()[1]                                   # every gesture after every other: no pop, no hand through the face
    if not change_faults('blob', 'idle', 'facepalm', via=_blend_plain)[1] or not change_faults('egg', 'cheer', 'clap', via=_blend_plain)[1]:
        bad.append('self-test: a hand that crosses the mouth on its way to a facepalm or a clap is not caught')
    if max(change_faults('blob', 'idle', 'cheer', via=lambda p, q, k: p if k < 0.5 else q)[0].values()) <= POP:
        bad.append('self-test: a swap of poses half-way through a change is not caught as a pop')
    if max(change_faults('star', 'wave', 'clap', 1.37, via=_blend_plain)[0].values()) <= POP:
        bad.append('self-test: a hand that changes its way round in mid-wave is not caught as a pop')
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    for name in SHAPES:                                       # what `points` says is what `mascot` draws
        for kw in (dict(gesture='idle'), dict(gesture=('cheer', 'think', 0.6), lean=0.1), dict(gesture='sit'), dict(gesture='wave', walk=53.0),
                   dict(gesture='idle', hip=(9.0, 6.0), squash=(1.03, 0.97)), dict(gesture=('sleep', 'dance', 0.4), lift=30, squash=(0.9, 1.1))):
            an = mascot(ctx, 0, 0, 1.0, name, t=0.7, seed=2, **kw)
            pt = points(name, kw['gesture'], 0.7, seed=2, **{k: v for k, v in kw.items() if k != 'gesture'})
            for key in ('hand_l', 'hand_r', 'foot_l', 'foot_r', 'top'):
                if key in pt and math.hypot(an[key][0] - pt[key][0], an[key][1] - pt[key][1]) > 1e-6:
                    bad.append(f'{name} {kw}: `points` puts {key} {math.hypot(an[key][0] - pt[key][0], an[key][1] - pt[key][1]):.2f} px from where `mascot` draws it')
    for name in SHAPES:                                       # the walk has weight: a lift, a shift onto the planted foot, a bounce
        if attach(name)['floats']:
            continue
        m = walk_measure(name)
        if m['bounce'] < 5 or m['shift'] < 8 or m['lift'] < 24 or not m['low_on_contact']:
            bad.append(f'{name}: the walk is a shuffle (bounce {m["bounce"]:.1f} px, shift {m["shift"]:.1f} px, lift {m["lift"]:.1f} px, lowest on contact: {m["low_on_contact"]})')
        if m['loop'] > 1e-6:
            bad.append(f'{name}: the walk cycle does not close ({m["loop"]:.2f} px)')
        if m['step'] > 6:
            bad.append(f'{name}: a point jumps {m["step"]:.1f} px between two of 120 poses of a walk cycle')
    flat, WALK['dip'], WALK['shift'], WALK['roll'], WALK['lift'] = dict(WALK), 0.0, 0.0, 0.0, 12
    m = walk_measure('blob')
    WALK.update(flat)
    if m['bounce'] >= 5 or m['shift'] >= 8 or m['lift'] >= 24:
        bad.append('self-test: a flat walk (no dip, no shift, a low step) is not caught as a shuffle')
    js = [jump(1.0 + n / 30, 1.5) for n in range(60)]         # the jump: a crouch before, a stretch as it leaves, a squash and a settle after
    sy = [q[1][1] for q in js]
    if min(sy[:15]) > 0.85 or jump(1.5, 1.5)[1][1] < 1.1 or min(sy[36:45]) > 0.88 or max(sy[40:55]) < 1.02 or abs(jump(3.2, 1.5)[1][1] - 1) > 0.01:
        bad.append(f'jump: no crouch before ({min(sy[:15]):.2f}), stretch at take-off ({jump(1.5, 1.5)[1][1]:.2f}), squash after ({min(sy[36:45]):.2f}) or settle')
    if any(abs(q[1][0] * q[1][1] - 1) > 1e-9 for q in js) or any(abs(scoot_squash(lambda u: 900 * C.inout(C.lin(u, 0.2, 1.2)), n / 10)[0] * scoot_squash(lambda u: 900 * C.inout(C.lin(u, 0.2, 1.2)), n / 10)[1] - 1) > 1e-9 for n in range(20)):
        bad.append('jump or scoot: the squash does not keep the volume')
    fn = lambda u: 900 * C.inout(C.lin(u, 0.5, 1.6))          # the scoot: a lean back before it goes, a rock back after it stops
    ln = [scoot(fn, n / 30)[1] for n in range(100)]
    if min(ln[:24]) > -0.02 or max(ln[20:50]) < 0.1 or min(ln[48:75]) > -0.01 or abs(ln[-1]) > 0.005 or any(scoot(fn, n / 30)[0] != fn(n / 30) for n in range(0, 100, 7)):
        bad.append(f'scoot: no lean back before the move ({min(ln[:24]):.3f}), no lean into it ({max(ln[20:50]):.3f}), no rock back after it ({min(ln[48:75]):.3f}), or it does not come to rest')
    if max(abs(p - q) for p, q in zip(ln, ln[1:])) > 0.06:
        bad.append(f'scoot: the lean jumps {max(abs(p - q) for p, q in zip(ln, ln[1:])):.3f} rad in one frame')
    tn = [turn_to(2.0 + n / 30, 2.0, -1.0, 1.0) for n in range(-2, 24)]      # a look round: the eyes are there before the face
    if not (tn[5]['look_at'][0] - tn[0]['look_at'][0] > 0.5 and tn[5]['turn'] - tn[0]['turn'] < 0.05) or abs(tn[-1]['turn'] - 1) > 1e-6 or max(abs(p['turn'] - q['turn']) for p, q in zip(tn, tn[1:])) > 0.4:
        bad.append('turn_to: the eyes do not lead the face, or the face jumps')
    beats = [0.4 + 0.5 * n + 0.03 * math.sin(n * 1.9) for n in range(40)]    # a groove, on beats that are not a plain grid
    bars = beats[2::4]
    for name in SHAPES:
        m = groove_measure(name, beats, 1.1, 11.3, bars=bars, accents=(beats[10], beats[17]))
        if (m['drift'] > 1e-6 or m['off_beat'] or m['off_side'] or m['late_hit'] or m['step'] > POP or m['stretch'] > 1e-9 or m['start'] > 1.0
                or (m['bounce'] < 5 and not attach(name)['floats'])):
            bad.append(f'{name}: the groove: feet drift {m["drift"]:.3f} px, {m["off_beat"]} of {m["beats"]} beats not at its lowest, {m["off_side"]} sides not ON their beat, '
                       f'{m["late_hit"]} hits not ON their time, a bounce of {m["bounce"]:.1f} px, {m["step"]:.0f} px in one frame, a leg {m["stretch"]:.1f} px too long, '
                       f'{m["start"]:.2f} px in its first or last frame')
    if not groove_measure('blob', beats, 1.1, 11.3, bars=bars, against=[b + 0.25 for b in beats])['off_beat']:
        bad.append('self-test: a groove half a beat late is not caught')
    if not groove_measure('blob', beats, 1.1, 11.3, bars=bars, accents=(beats[10],), hits=[beats[10] - 0.2])['late_hit']:
        bad.append('self-test: a hit that comes 0.2 s after its time is not caught')
    if groove_measure('blob', beats, 1.1, 11.3, bars=bars, bounce=0.3)['bounce'] >= 5:
        bad.append('self-test: a groove that hardly bounces is not caught')
    for name in SHAPES:                                       # the left hand reaches its point like the right one
        a, (cx, gy, sc) = attach(name), (30, 60, 0.2)
        to = [(cx + side * reach_of(name, sc) * 0.8, gy + sc * (a['sh'][i][1] - (34 if a['floats'] else LEG) + side * 12)) for i, side in enumerate((-1, 1))]
        an = mascot(ctx, cx, gy, sc, name, reach_l=to[0], reach_to=to[1])
        for key, pt in zip(('hand_l', 'hand_r'), to):
            if math.hypot(an[key][0] - pt[0], an[key][1] - pt[1]) > 0.01:
                bad.append(f'{name}: {key} does not reach the point it was sent to')
    return bad


def _sheets(out):
    kit = os.path.dirname(C.KIT)
    brands = [os.path.join(kit, 'examples', b, 'brand.json') for b in ('blank', 'kerfuffle')]
    names = list(SHAPES)
    base = os.path.splitext(out)[0]
    made = []

    def page(path, h, rows):
        W = 1920
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, h * 2)
        ctx = cairo.Context(surf)
        for bi, b in enumerate(brands):
            S = style.load(b)
            ctx.save(); ctx.translate(0, bi * h)
            ctx.rectangle(0, 0, W, h); C.src(ctx, S.bg); ctx.fill()
            rows(ctx, bi)
            ctx.restore()
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        surf.write_to_png(path); made.append(path)

    def ground(ctx, y, x0=40, x1=1880):
        look.ink(ctx, lambda: (ctx.move_to(x0, y), ctx.line_to(x1, y)), lw=3, col='muted')

    def cap(ctx, s, x, y, size=17):
        look.label(ctx, s, x, y, size, 'ink', 'mono')

    def shapes(ctx, bi):
        look.label(ctx, 'MASCOTS: every shape, with its measured attach points (below: 120 px tall)', 50, 52, 24, 'ink', 'display', 'l')
        cols = ('primary', 'secondary', 'accent', 'soft')
        for i, n in enumerate(names):
            x, y = 170 + (i % 6) * 316, 400 + (i // 6) * 380
            ground(ctx, y, x - 140, x + 140)
            mascot(ctx, x, y, 1.0, n, 'happy', 'idle', t=1.0, color=cols[i % 4], limbs='noodle' if i % 2 == 0 else 'stick', seed=i)
            a = attach(n)
            b = 34 if a['floats'] else LEG
            for p in list(a['sh']) + list(a['hips']) + [a['top'], a['crown'][:2]]:
                C.circle(ctx, x + p[0], y - b + p[1], 4.5, look.S().paper); C.circle(ctx, x + p[0], y - b + p[1], 2.5, look.S().ink)
            cap(ctx, n, x, y + 40)
        y = 1100
        ground(ctx, y)
        for i, n in enumerate(names):
            mascot(ctx, 110 + i * 155, y, 0.48, n, 'joy', 'wave' if i % 2 else 'idle', t=0.6, color=cols[(i + 1) % 4], seed=i, facing=-1 if i % 3 == 2 else 1)
    page(out, 1180, shapes)

    def exprs(ctx, bi):
        ex = list(faces.EXPRESSIONS)
        look.label(ctx, 'MASCOTS: every expression, on two shapes', 50, 52, 24, 'ink', 'display', 'l')
        for r, (n, c) in enumerate(((('drop', 'secondary'), ('egg', 'accent')) if bi == 0 else (('box', 'primary'), ('star', 'soft')))):
            for i, e in enumerate(ex):
                x, y = 130 + (i % 8) * 236, 300 + r * 560 + (i // 8) * 280
                mascot(ctx, x, y, 0.72, n, e, 'idle', t=1.0, color=c, seed=3)
                cap(ctx, e, x, y + 36)
    page(base + '-expr.png', 1220, exprs)

    def gest(ctx, bi):
        look.label(ctx, 'MASCOTS: every gesture by name; under each, half way from idle (blend), on stick limbs', 50, 52, 24, 'ink', 'display', 'l')
        sh = ('blob', 'bean', 'flame', 'ghost', 'drop') if bi == 0 else ('egg', 'star', 'cloud', 'bolt', 'box')
        for i, g in enumerate(GESTURES):
            x = 120 + (i % 9) * 210
            for r in range(2):
                y = 310 + (i // 9) * 560 + r * 260
                ground(ctx, y, x - 90, x + 90)
                n = sh[(i + r) % 5]
                an = mascot(ctx, x, y, 0.5, n, 'thinking' if g == 'think' else 'deadpan' if g == 'facepalm' else 'joy' if g in ('cheer', 'clap') else 'happy',
                       g if r == 0 else ('idle', g, 0.5), t=0.4 + 0.3 * r, color=('primary', 'secondary')[r], limbs='stick' if r else 'noodle', seed=i,
                       emote='zzz' if g == 'sleep' and r == 0 else None)
                if g == 'hold':                               # a prop at the returned `hand` anchor
                    with C.at(ctx, an['hand'][0], an['hand'][1] - 18):
                        look.block(ctx, lambda: C.rrect(ctx, -16, -16, 32, 30, 7), 'accent', shadow=False, lw=4)
                if g == 'hold_up' and r == 0:                 # a sign resting on both hands
                    (x0, y0), (x1, y1) = an['hand_l'], an['hand_r']
                    look.block(ctx, lambda: C.rrect(ctx, min(x0, x1) - 16, min(y0, y1) - 40, abs(x1 - x0) + 32, 34, 8), 'accent', shadow=False, lw=4)
                if g == 'push' and r == 0:                    # the thing it pushes stands against both hands
                    hx = an['hand_r'][0] + 8
                    look.block(ctx, lambda: C.rrect(ctx, hx, y - 120, 30, 120, 8), 'muted', shadow=False, lw=4)
                if r == 0:
                    cap(ctx, g, x, y + 34, 15)
    page(base + '-gestures.png', 1180, gest)

    def accs(ctx, bi):
        look.label(ctx, 'MASCOTS: accessories on the measured attach points, emotes drawn as shapes', 50, 52, 24, 'ink', 'display', 'l')
        sh = ('blob', 'drop', 'star') if bi == 0 else ('box', 'leaf', 'ghost')
        for i, ac in enumerate(ACCESSORIES):
            for r in range(2):
                x, y = 120 + i * 210, 340 + r * 300
                mascot(ctx, x, y, 0.66, sh[(i + r) % 3], 'happy', 'idle', t=1.2, color=('primary', 'secondary')[r], acc=(ac,), acc_color='accent', seed=i, vx=160 if r else 0)
            cap(ctx, ac, x, 340 + 300 + 34)
        for i, em in enumerate(EMOTES):
            x, y = 130 + i * 236, 1010
            mascot(ctx, x, y, 0.66, sh[i % 3] if i % 2 else 'egg', {'?': 'thinking', '!': 'surprised', 'heart': 'love', 'zzz': 'sleepy', 'sweat': 'worried', 'bulb': 'joy', 'note': 'happy', 'anger': 'angry'}[em],
                   'idle', t=1.0, color='soft', emote=em, seed=i)
            cap(ctx, em if em not in '?!' else {'?': 'question', '!': 'alert'}[em], x, y + 34)
        for i, k in enumerate((0.15, 0.4, 0.7, 1.0)):
            mascot(ctx, 1360 + i * 150, 1330, 0.5, 'bean', 'joy', 'idle', t=1.0, color='secondary', emote='bulb', emote_k=k, acc=('cap', 'scarf'))
        cap(ctx, 'emote_k 0.15 to 1, two accessories', 1585, 1362, 15)
        for i in range(9):
            kw = from_seed(i)
            mascot(ctx, 90 + i * 135, 1330, 0.42, t=1.0, **kw)
        cap(ctx, 'from_seed(0..8): a crowd without twins', 630, 1362, 15)
    page(base + '-acc.png', 1400, accs)

    def gait(ctx, bi):
        look.label(ctx, f'MASCOTS: gaits. A planted foot stays on its mark (drift {foot_drift():.3f} px a frame); one jump is one arc', 50, 52, 24, 'ink', 'display', 'l')
        n1, n2, n3 = ('bean', 'ghost', 'blob') if bi == 0 else ('egg', 'cloud', 'star')
        y = 330
        ground(ctx, y)
        x0, sp = 110, 180
        for i in range(10):                                  # the walk: the strip advances by exactly what it walks
            d = i * STRIDE / 10 * 0.62
            xx = x0 + i * sp
            ft = feet(d / 0.62)
            for j, (fxp, _, pl) in enumerate(ft):
                if pl:
                    C.circle(ctx, xx + (fxp + (2 * j - 1) * FOOT_GAP + 8) * 0.62, y + 14, 5, look.S().col('primary' if j else 'secondary'))
            mascot(ctx, xx, y, 0.62, n1, 'happy', 'idle', t=i * 0.1, walk=d, color='secondary', limbs='noodle' if bi == 0 else 'stick')
        cap(ctx, 'walk: 10 phases of one cycle; the dot marks the planted foot', 960, y + 46, 15)
        y = 690
        ground(ctx, y)
        for i in range(10):                                  # the scoot: a legless drift that leans into the move
            tt = (0.1, 0.47, 0.56, 0.64, 0.71, 0.78, 0.85, 0.93, 1.03, 1.5)[i]
            fn = lambda u: 110 + 1640 * C.inout(C.lin(u, 0.1, 1.4))
            xx, ln = scoot(fn, tt)
            mascot(ctx, xx, y, 0.6, n2, 'happy' if 0 < i < 9 else 'neutral', 'idle', t=tt, lean=ln, squash=scoot_squash(fn, tt), color='soft', acc=('scarf',) if bi else ())
        cap(ctx, 'scoot: leans back before it goes, into the move, rocks back as it stops; scoot_squash stretches it; never hops', 960, y + 46, 15)
        y = 1090
        ground(ctx, y)
        for i in range(11):                                  # the jump
            tt = 0.62 + i * 0.118
            lf, sq = jump(tt, 1.0)
            mascot(ctx, 100 + i * 163, y, 0.56, n3, 'joy' if lf > 20 else 'happy', jump_arms(tt, 1.0), t=tt, lift=lf * 0.56, squash=sq, color='accent')
        cap(ctx, 'jump + jump_arms: a crouch with the arms back, one arc, a landing squash; the arms go up and come down a little late', 960, y + 46, 15)
        y = 1420
        ground(ctx, y)
        for i in range(10):                                  # the run
            d = i * RUN['stride'] / 10 * 0.62
            xx = 110 + i * 180
            for j, (fxp, _, pl) in enumerate(feet(d / 0.62, **RUN)):
                if pl:
                    C.circle(ctx, xx + (fxp + (2 * j - 1) * (FOOT_GAP - 10) + 8) * 0.62, y + 14, 5, look.S().col('primary' if j else 'secondary'))
            mascot(ctx, xx, y, 0.62, n1 if bi else 'drop', 'joy', 'idle', t=i * 0.1, run=d, color='primary')
        cap(ctx, 'run: longer steps, a lean, both feet off the ground between them; the body stays level', 960, y + 46, 15)
        y = 1800
        ground(ctx, y)
        for i in range(6):                                   # the entrances
            tt = 0.72 + i * 0.09
            lf, sq = drop_in(tt, 1.0, 420)
            mascot(ctx, 110 + i * 150, y, 0.56, 'box' if bi else 'egg', 'surprised' if lf > 5 else 'happy', 'idle', t=tt, lift=lf * 0.56, squash=sq, color='soft')
        for i in range(6):
            tt = 1.0 + 0.03 + i * 0.085
            k, sq = pop_in(tt, 1.0)
            mascot(ctx, 1040 + i * 150, y, 0.56 * max(k, 0.05), 'flame' if bi else 'blob', 'joy', 'idle', t=tt, squash=sq, color='secondary')
        cap(ctx, 'drop_in: lands ON its time, stretched then squashed', 480, y + 46, 15)
        cap(ctx, 'pop_in: grows out of its ground point with an overshoot', 1420, y + 46, 15)
    page(base + '-gait.png', 1880, gait)

    def pairs(ctx, bi):
        look.label(ctx, 'MASCOTS: two at a time. The hands meet at one point (checked); the prop rides the hand that has it', 50, 52, 24, 'ink', 'display', 'l')
        A = dict(shape='blob', color='primary') if bi == 0 else dict(shape='egg', color='secondary', acc=('cap',))
        B = dict(shape='drop', color='accent', limbs='stick') if bi == 0 else dict(shape='star', color='accent')
        for r, kind in enumerate(('high_five', 'hand_over')):
            y = 400 + r * 420
            ground(ctx, y)
            for i, tt in enumerate((1.5, 1.8, 2.0, 2.9) if r == 0 else (1.3, 1.8, 2.0, 3.1)):
                x = 40 + i * 470
                m = meet(ctx, x + 120, x + 330, y, tt, 2.0, dict(A, expr='joy' if abs(tt - 2.1) < 0.2 else 'happy'), B, s=0.62, kind=kind)
                if kind == 'hand_over':
                    px, py = m['prop']
                    with C.at(ctx, px, py - 24, rot=0.2):
                        look.block(ctx, lambda: C.star_path(ctx, 0, 0, 24, 12), 'soft' if bi == 0 else 'primary', shadow=False, lw=4)
                cap(ctx, f't = {tt - 2.0:+.2f} s   gap {m["gap"]:.0f} px', x + 220, y + 40, 15)
            cap(ctx, kind, 960, y - 300, 18)
        for i, kk in enumerate((0.0, 0.25, 0.5, 0.8, 1.0)):   # peeking over a card
            x = 250 + i * 355
            look.card(ctx, x - 150, 1560, 300, 110, 'paper')
            peek(ctx, x, 1560, 0.6, C.smooth(kk), ('egg', 'cloud', 'drop', 'star', 'box')[(i + bi) % 5], t=1.0, color=('secondary', 'soft', 'primary')[i % 3],
                 expr='surprised' if kk < 0.9 else 'joy', look_at=(0, -0.6 if kk < 0.9 else 0), top='tuft' if i == 4 else None)
            cap(ctx, f'peek k={kk}', x, 1625, 15)
        y = 1300
        ground(ctx, y)
        for i, ch in enumerate((0.0, 1.0)):
            crowd(ctx, 60 + i * 960, 60 + i * 960 + 840, y, 9, 1.0, 0.42, seed=bi + 1, cheer=ch, look_to=(960, y - 420))
            cap(ctx, f'crowd(n=9, cheer={ch}): no twins, neighbours differ', 480 + i * 960, y + 36, 15)
        look.block(ctx, lambda: C.star_path(ctx, 960, y - 420, 22, 10), 'accent', shadow=False, lw=4)
        cap(ctx, 'look_to: every eye on the star', 960, y - 380, 14)
    page(base + '-pairs.png', 1720, pairs)
    def feats(ctx, bi):
        look.label(ctx, 'MASCOTS: tops and marks (cut by the body), and the face turning from -1 to 1', 50, 52, 24, 'ink', 'display', 'l')
        sh = ('blob', 'egg', 'drop', 'box', 'bean', 'ghost', 'leaf', 'badge') if bi == 0 else ('egg', 'box', 'cloud', 'blob', 'flame', 'bean', 'star', 'drop')
        for i, tp in enumerate(TOPS + MARKS):
            x = 130 + i * 236
            mascot(ctx, x, 330, 0.72, sh[i], 'happy', 'idle', t=1.1, color=('primary', 'secondary', 'accent', 'soft')[i % 4], top=tp if i < 4 else None, mark=tp if i >= 4 else None, seed=i)
            cap(ctx, tp, x, 366)
        for i, tn in enumerate((-1, -0.5, 0, 0.5, 1)):
            for r, n in enumerate(sh[:2]):
                x = 120 + i * 180 + r * 950
                mascot(ctx, x, 660, 0.72, n, 'neutral', 'idle', t=1.1, color=('secondary', 'accent')[r], turn=tn, top='tuft' if r else None, mark='belly' if r == 0 else 'cheeks', acc=('glasses',) if r else (), seed=2)
                cap(ctx, f'turn {tn:+.1f}', x, 696, 15)
    page(base + '-features.png', 740, feats)

    def acting(ctx, bi):
        look.label(ctx, 'MASCOTS: one mascot acting through a plan (drop_in, gesture_at, say, pulse, jump, sign)', 50, 52, 24, 'ink', 'display', 'l')
        me = Mascot('blob', 'primary', top='tuft', mark='cheeks') if bi == 0 else Mascot('bean', 'secondary', acc=('cap',), mark='belly')
        plan = [(0, 'idle'), (1.3, 'wave'), (2.6, 'idle'), (3.6, 'think'), (5.2, 'idle'), (6.6, 'hold_up')]
        faces_plan = [(0, 'surprised'), (1.1, 'joy'), (3.5, 'thinking'), (4.6, 'joy'), (6.4, 'happy')]
        for i, tt in enumerate((0.6, 0.8, 1.0, 1.6, 2.1, 3.0, 4.0, 4.5, 4.95, 5.5, 5.85, 6.25, 6.9, 7.5)):
            x, y = 150 + (i % 7) * 262, 520 + (i // 7) * 470
            ground(ctx, y, x - 118, x + 118)
            lf, sq = drop_in(tt, 1.0, 300) if tt < 1.6 else jump(tt, 5.5)
            an = me(ctx, x, y, 0.72, faces_plan, plan, t=tt, lift=lf * 0.72, squash=sq, emote='bulb', emote_k=pulse(tt, 4.3, 5.3))
            C_W = C.W
            C.W = x + 500                                    # the sheet stands in for a frame: bubbles open to the right
            say(ctx, 'Hi there!', an, 20, pulse(tt, 1.5, 2.8))
            C.W = C_W
            sign(ctx, '50% OFF', an, 0.72, k=C.lin(tt, 7.0, 7.3))
            cap(ctx, f'{tt:.2f} s', x, y + 34, 15)
    page(base + '-acting.png', 1070, acting)

    def trace(ctx, pts, col='accent', r=2.6):
        for q in pts:
            C.circle(ctx, q[0], q[1], r, look.S().col(col))

    def moves(ctx, bi):
        look.label(ctx, 'MASCOTS: weight and timing. The poses of a row follow one another (the time is under each)', 50, 52, 24, 'ink', 'display', 'l')
        sh = ('bean', 'blob', 'ghost', 'egg', 'drop', 'flame') if bi == 0 else ('badge', 'star', 'cloud', 'box', 'leaf', 'bolt')
        y, sc = 330, 0.46
        ground(ctx, y)
        m = walk_measure(sh[0])
        tops = []
        for i in range(12):                                  # the walk: one cycle in twelve
            d = i * WALK['stride'] / 12
            x = 110 + i * 155
            for j, (fxp, _, pl) in enumerate(feet(d)):
                if pl:
                    C.circle(ctx, x + (fxp + (2 * j - 1) * FOOT_GAP + 8) * sc, y + 14, 5, look.S().col('primary' if j else 'secondary'))
            mascot(ctx, x, y, sc, sh[0], 'happy', 'idle', t=i * 0.04, walk=d * sc, color='secondary', breath=0)
            tp = points(sh[0], 'idle', i * 0.04, walk=d, breath=0)['top']
            tops.append((x + tp[0] * sc, y + tp[1] * sc - 16))
            cap(ctx, f'{i}/12', x, y + 34, 13)
        look.ink(ctx, lambda: [(ctx.line_to if i else ctx.move_to)(*q) for i, q in enumerate(tops)], lw=2.5, col='accent')
        cap(ctx, f'walk, one cycle: it sinks as a foot lands and rises over the planted leg ({m["bounce"]:.0f} px), leans over that foot ({m["shift"]:.0f} px side to side),', 960, y + 60, 15)
        cap(ctx, f'lifts the other foot {m["lift"]:.0f} px and rolls it; the arms swing a little late. The line: the top of the head. The dot: the planted foot', 960, y + 82, 15)
        y = 720
        ground(ctx, y)
        for i in range(12):                                  # the jump, with its arms
            tt = 0.5 + i * 0.125
            lf, sq = jump(tt, 1.0)
            mascot(ctx, 105 + i * 152, y, 0.46, sh[1], 'joy' if lf > 20 else 'happy', jump_arms(tt, 1.0), t=tt, lift=lf * 0.46, squash=sq, color='accent', breath=0)
            cap(ctx, f'{tt - 1.0:+.2f} s', 105 + i * 152, y + 34, 13)
        cap(ctx, 'jump + jump_arms: down and a hold with the arms back (anticipation), off the ground stretched, the arms up after the body,', 960, y + 60, 15)
        cap(ctx, 'tucked at the top, a squash on landing with the arms out, then the arms down and the body back to rest (settle); the volume stays', 960, y + 82, 15)
        y = 1040
        ground(ctx, y)
        fn = lambda u: 110 + 1700 * C.inout(C.lin(u, 0.4, 1.5))
        for i, tt in enumerate((0.3, 0.52, 0.72, 0.8, 0.87, 0.94, 1.0, 1.07, 1.15, 1.27, 1.52, 1.66, 2.3)):       # the scoot
            xx, ln = scoot(fn, tt)
            mascot(ctx, 105 + i * 142, y, 0.5, sh[2], 'happy', 'idle', t=tt, lean=ln, squash=scoot_squash(fn, tt), color='soft', breath=0)
            cap(ctx, f'{tt:.2f} s', 105 + i * 142, y + 34, 13)
            cap(ctx, f'x {xx - 110:.0f}', 105 + i * 142, y + 52, 12)
        cap(ctx, 'scoot + scoot_squash (drawn side by side; x is how far it has come): a lean back before it goes, stretched and leaning in the move,', 960, y + 78, 15)
        cap(ctx, 'pitched forward as it brakes, a rock back after it has stopped, upright', 960, y + 100, 15)
        y = 1400
        ground(ctx, y, 40, 900)
        t_bl, t_gl = (0.08 - 2 * 1.37) % 3.4, 4.7 - 2.31
        for i, (tt, note) in enumerate((((1 - 0.19) / 0.27, 'breath out'), ((1.5 - 0.19) / 0.27, 'breath in'), (t_bl, 'blink'), (t_gl + 0.07, 'glance'), (t_gl + 0.5, 'glance'), (t_gl + 1.16, 'and back'))):   # alive at rest
            x = 120 + i * 150
            mascot(ctx, x, y, 0.55, sh[3], 'neutral', 'idle', t=tt, color='primary', seed=1, look_at=glance(tt, 1))
            cap(ctx, f'{tt:.2f} s', x, y + 34, 13)
            cap(ctx, note, x, y + 52, 12)
        cap(ctx, f'at rest: a breath every 3.7 s ({1.6 * BREATH:.1f}% wider), a blink, look_at=glance(t)', 495, y + 78, 15)
        ground(ctx, y, 1000, 1880)
        for i in range(7):                                   # a look round: the eyes lead
            tt = 2.0 + (i - 1) * 2 / 30 + (0.2 if i == 6 else 0)
            x = 1070 + i * 125
            mascot(ctx, x, y, 0.5, sh[4], 'neutral', 'idle', t=tt, color='secondary', seed=2, breath=0, **turn_to(tt, 2.0, -1.0, 1.0))
            cap(ctx, f'{tt - 2.0:+.2f} s', x, y + 34, 13)
        cap(ctx, 'turn_to: the eyes go first, the face follows three frames later', 1440, y + 78, 15)
        y = 1740
        ground(ctx, y)
        plan = [(0, 'idle'), (1.0, 'sit'), (2.2, 'sleep')]
        for i in range(12):                                  # sitting down: the whole body moves, so it takes longer
            tt = 1.0 + (EASE * SIT_EASE * i / 9 if i < 10 else 1.3 + 0.5 * (i - 10))
            x = 110 + i * 155
            mascot(ctx, x, y, 0.5, sh[5], 'happy', plan, t=tt, color='soft', seed=3, breath=0, emote='zzz' if i == 11 else None)
            cap(ctx, f'{tt - 1.0:+.2f} s', x, y + 34, 13)
        cap(ctx, f'idle to sit in {EASE * SIT_EASE:.2f} s (a plan), then asleep: the soles turn to us, the hands come down to the ground beside the body', 960, y + 58, 15)
    page(base + '-moves.png', 1830, moves)

    worst = all_changes()[0]

    def blends(ctx, bi):
        look.label(ctx, 'MASCOTS: a hand goes round the head, never through it. Each strip is one change; the dots: the way the hands went', 50, 52, 24, 'ink', 'display', 'l')
        cap(ctx, f'checked: every gesture after every other on all 12 shapes at 30 fps. The fastest hand moves {worst["hand"][0]:.1f} px in a frame ({worst["hand"][1]}, {worst["hand"][2]} to {worst["hand"][3]}),', 960, 92, 15)
        cap(ctx, f'the fastest elbow {worst["elbow"][0]:.1f} px, the head {worst["head"][0]:.1f} px; more than {POP} px is a pop, and no hand in front passes over the mouth', 960, 114, 15)
        sh = ('blob', 'egg', 'star', 'drop', 'bean', 'box') if bi == 0 else ('flame', 'badge', 'cloud', 'leaf', 'ghost', 'bolt')
        for r, (ga, gb) in enumerate((('idle', 'facepalm'), ('clap', 'cover'), ('cheer', 'think'), ('think', 'facepalm'), ('wave', 'sit'), ('sleep', 'dance'))):
            n = sh[r]
            x0, y, sc = 70 + (r % 2) * 960, 350 + (r // 2) * 290, 0.36
            ground(ctx, y, x0 - 50, x0 + 870)
            dur = EASE * (SIT_EASE if (ga in SITS) != (gb in SITS) else 1.0)
            plan = [(0, ga), (1.0, gb)]
            for i in range(9):
                tt = 1.0 + dur * i / 8
                mascot(ctx, x0 + i * 100, y, sc, n, 'happy', plan, t=tt, color=('primary', 'secondary', 'soft')[r % 3], seed=r, breath=0, limbs='noodle' if r % 2 == 0 else 'stick')
            for key in ('hand_l', 'hand_r'):                 # the way each hand went, on the last pose
                path = [points(n, gesture_at(plan, 1.0 + dur * j / 24), 1.0 + dur * j / 24, seed=r, breath=0)[key] for j in range(25)]
                if math.hypot(path[0][0] - path[-1][0], path[0][1] - path[-1][1]) > 20:
                    trace(ctx, [(x0 + 8 * 100 + q[0] * sc, y + q[1] * sc) for q in path], r=2.0)
            mv = change_faults(n, ga, gb)[0]
            cap(ctx, f'{n}: {ga} to {gb} in {dur:.2f} s, at most {mv["hand"]:.0f} px a frame', x0 + 400, y + 34, 14)
    page(base + '-blends.png', 1020, blends)

    def groovy(ctx, bi):
        look.label(ctx, 'MASCOTS: a groove. groove(t, t0, t1, T.beats, bars=T.bars, accents=[T.at(...)]) moves a mascot with the music', 50, 52, 24, 'ink', 'display', 'l')
        beats = [0.5 + 0.5 * n + 0.02 * math.sin(n * 1.9) for n in range(24)]
        bars, hit = beats[0::4], beats[10]
        n1 = 'bean' if bi == 0 else 'egg'
        ta, tb = beats[4], beats[12]
        X = lambda u: 110 + 1700 * (u - ta) / (tb - ta)
        y = 400
        ground(ctx, y)
        for i in range(17):                                  # two bars, a pose every half beat
            u = _beat(beats, ta) + i * 0.5
            tt = C.mix(beats[int(u)], beats[int(u) + 1], u - int(u))
            g = groove(tt, 0.3, 11.0, beats, bars=bars, accents=(hit,))
            mascot(ctx, X(tt), y, 0.4, n1, 'joy' if abs(tt - hit) < 0.3 else 'happy', t=tt, color='secondary', breath=0, **g)
        fine = [ta + (tb - ta) * j / 400 for j in range(401)]
        gs = [groove(u, 0.3, 11.0, beats, bars=bars, accents=(hit,)) for u in fine]
        for row, (key, lab, k) in enumerate(((1, 'the knees: down ON every beat, up between; ON the hit it comes up', 3.0), (0, 'the hips: on a side every second beat, a bar for one whole sway', 2.0))):
            yy = y + 80 + row * 105
            look.ink(ctx, lambda: (ctx.move_to(X(ta), yy), ctx.line_to(X(tb), yy)), lw=1.5, col='muted')
            look.ink(ctx, lambda: [(ctx.line_to if j else ctx.move_to)(X(u), yy + (g['hip'][key] - (3.0 if key else 0.0)) * k) for j, (u, g) in enumerate(zip(fine, gs))], lw=3.5, col='primary' if row else 'accent')
            cap(ctx, lab, 960, yy + 52, 14)
            for j in range(4, 13):
                tall = (j - 4) % 4 == 0
                look.ink(ctx, lambda: (ctx.move_to(X(beats[j]), yy - (30 if tall else 16)), ctx.line_to(X(beats[j]), yy + (30 if tall else 16))), lw=3 if tall else 1.5, col='ink' if tall else 'muted')
                if row == 0:
                    cap(ctx, str((j - 4) % 4 + 1), X(beats[j]) + 12, yy - 26, 13)
            if row == 0:
                look.block(ctx, lambda: C.star_path(ctx, X(hit), yy - 64, 13, 6), 'accent', shadow=False, lw=3)
                cap(ctx, 'the hit', X(hit) + 52, yy - 60, 13)
        for r, (tt, lab) in enumerate(((beats[6], 'ON a beat: every shape is down in its knees and on a side; the feet have not moved'), (hit, 'ON the hit: up, stretched, the arms there (they left 0.36 s before)'))):
            y = 900 + r * 290
            ground(ctx, y)
            g = groove(tt, 0.3, 11.0, beats, bars=bars, accents=(hit,))
            for i, n in enumerate(names):
                mascot(ctx, 110 + i * 155, y, 0.42, n, 'joy' if r else 'happy', t=tt, color=('primary', 'secondary', 'accent', 'soft')[i % 4], seed=i, breath=0, limbs='noodle' if i % 3 else 'stick', **g)
            cap(ctx, lab, 960, y + 36, 15)
    page(base + '-groove.png', 1260, groovy)

    style.load(brands[1])                                    # one film's mascot, defined once, on its own review sheet
    made.append(Mascot('drop', 'secondary', top='sprout', mark='cheeks', acc=('scarf',)).sheet(base + '-one.png', 'ONE MASCOT, DEFINED ONCE: mascots.Mascot(...).sheet(path)'))

    import glob
    found = sorted(glob.glob(os.path.join(kit, 'styles', '*', 'brand.json')))
    if found:                                                # the same mascots in every style of the kit
        H = 380
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, H * len(found))
        ctx = cairo.Context(surf)
        for bi, b in enumerate(found):
            S = style.load(b)
            ctx.save(); ctx.translate(0, bi * H); ctx.rectangle(0, 0, 1920, H); ctx.clip()
            C.src(ctx, S.bg); ctx.paint()
            look.label(ctx, os.path.basename(os.path.dirname(b)), 40, 44, 20, S.on('bg'), 'mono', 'l')
            row = (('blob', 'wave', (), None), ('drop', 'think', ('glasses',), '?'), ('box', 'thumbs', ('headphones',), None), ('ghost', 'cheer', ('scarf',), 'note'),
                   ('star', 'point_r', ('cape',), None), ('egg', 'shrug', ('hat',), 'sweat'), ('bean', 'hold', ('cap',), 'bulb'), ('cloud', 'sleep', (), 'zzz'))
            for i, (n, g, ac, em) in enumerate(row):
                mascot(ctx, 150 + i * 232, 340, 0.74, n, 'thinking' if g == 'think' else 'happy', g, t=0.9, color=('primary', 'secondary', 'accent', 'soft')[i % 4],
                       acc=ac, acc_color=('accent', 'primary')[i % 4 == 2], emote=em, seed=i)
            ctx.restore()
        surf.write_to_png(base + '-styles.png'); made.append(base + '-styles.png')
    return made


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/mascots.png'
    for p in _sheets(out):
        print(p)
    bad = checks()
    for b in bad:
        print('FAIL', b)
    print(f'{len(SHAPES)} shapes, {len(GESTURES)} gestures, {len(ACCESSORIES)} accessories, {len(EMOTES)} emotes; '
          f'foot drift {foot_drift():.3f} px; {"all checks pass" if not bad else str(len(bad)) + " FAILED"}')
    sys.exit(1 if bad else 0)
