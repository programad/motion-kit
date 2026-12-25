"""Critters: mascots drawn one by one, each with its own anatomy (no shared face kit).

An owl's face is its facial disc, two huge eyes with a coloured iris and a hooked beak: no eyebrows, no lips. Its
ear tufts do what brows do on a person, its beak opens to talk, its wings are its arms. Every shape is placed by
hand with `drawn.pen`; only the tools underneath are shared (parts, keys, the one skin, the bend, followers, forms in
space). Each one faces any direction: the owl is round, so its drawing slides round it and has a side drawing of what a
turn changes, as keys (`owl_resolve`); the bee (bee.py) and the snail (snail.py) are long, so their parts have a place in
space and are redrawn for each direction. Origin: the middle of the feet on the ground, y up is negative.

    python examples/mascot-lab/critters.py out/critters        # the checks and the review sheets
    python examples/mascot-lab/critters.py --check             # only the checks
"""
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit.drawn import Art, pen, oval, flip, blend, geom  # noqa: E402
from motionkit.rig import Shape, smooth, Follow, apply  # noqa: E402
from motionkit.turn import View, ramp, wrap  # noqa: E402
from motionkit.anatomy import Anatomy, Egg, Tube, mix, swing, toes, wrong_layers  # noqa: E402
from motionkit import timeline as tl  # noqa: E402
import bee  # noqa: E402
import snail  # noqa: E402


def _moved(shape, dx=0.0, dy=0.0):
    """the same outline somewhere else (a key that slides a shape)"""
    p = shape.pts.copy()
    p[:, 0] += dx
    p[:, 1] += dy
    return shape.with_pts(p)


def _other_side(verts, about):
    """a pen outline as it looks from the other side: mirrored about x = about, with its points taken in the opposite
    order so that left stays left. As a key, half of it is the outline seen edge on (upright), all of it the mirror"""
    return pen([(2.0 * about - x, y, r) for x, y, r in reversed(verts)])


def _feather(x, y, w, h, rot=0.0):
    """one feather: a leaf with a round tip, drawn hanging down from (x, y) and turned by rot degrees"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    vs = [(-w * 0.5, 0, w * 0.3), (w * 0.5, 0, w * 0.3), (w * 0.42, h * 0.7, w * 0.5), (0, h, w * 0.28), (-w * 0.42, h * 0.7, w * 0.5)]
    return pen([(x + px * c - py * s, y + px * s + py * c, r) for px, py, r in vs])


def _cage(pts):
    """a soft outline round a cage of hand-placed points: every corner as round as its sides allow, so it has no
    straight side and no flat top (a body, a head)"""
    return pen([(x, y, None) for x, y in pts])


def _grown(pts, sx, sy, cy):
    """a cage made wider by sx and taller by sy about the height cy (a breath, a puff)"""
    return [(x * sx, cy + (y - cy) * sy) for x, y in pts]


def _left(base, right, about=0.0):
    """a drawing for facing LEFT made from the one for facing right: mirrored about x = about, each point matched to
    the base outline's own mirror point, so the outline morphs without folding (the base must be symmetric)"""
    out = []
    for b in base:
        j = min(range(len(base)), key=lambda k: (base[k][0] - (2.0 * about - b[0])) ** 2 + (base[k][1] - b[1]) ** 2)
        out.append((2.0 * about - right[j][0],) + tuple(right[j][1:]))
    return out


def _sides(key, base, right, about=0.0, closed=True):
    """the two side keys of a symmetric pen outline: {key_r: seen facing right, key_l: seen facing left}"""
    return {key + '_r': pen(right, closed=closed), key + '_l': pen(_left(base, right, about), closed=closed)}


# the owl's outlines as cages, seen from the front and from its side (facing right): a deep chest, a straighter
# back that runs down to the tail, a head that is rounder and less wide than from the front
OWL_FRONT_BODY = [(-64, -22), (64, -22), (160, -72), (168, -208), (92, -326), (-92, -326), (-168, -208), (-160, -72)]
OWL_SIDE_BODY = [(-74, -22), (44, -20), (152, -76), (148, -216), (98, -322), (-86, -322), (-110, -236), (-142, -96)]
OWL_FRONT_HEAD = [(-104, -250), (104, -250), (188, -318), (170, -470), (72, -530), (-72, -530), (-170, -470), (-188, -318)]
OWL_SIDE_HEAD = [(-86, -250), (96, -250), (170, -316), (154, -474), (60, -530), (-76, -530), (-148, -470), (-156, -322)]
OWL_FRONT_BELLY = [(-62, -18), (62, -18), (110, -84), (104, -212), (58, -270), (-58, -270), (-104, -212), (-110, -84)]


# ------------------------------------------------------------------------------------------------ the owl
OWL_LIFT = 20.0          # how high its body stands on its legs


def owl_heading(p):
    """which way the owl's face points: its body's yaw and its gaze, as far as its neck goes"""
    return wrap(p.get('yaw', 0.0)) + min(max(p.get('gaze', 0.0), -OWL_NECK), OWL_NECK)


def owl_limbs(a):
    """what stands out of the owl, in space (f ahead, l to the side, y as drawn): two feathered legs with their toes, three
    tail feathers, the hooked beak and its mouth. Each has one size and one place on the body; what is seen of it, and in
    front of what, follows from where it is (motionkit.anatomy)"""
    F, FS = 'owl_f', 'owl_f_shade'
    an = Anatomy(a, lambda p: View(p.get('yaw', 0.0)))
    face_view = lambda p: View(owl_heading(p))                       # noqa: E731
    an.mass('body', lambda p: [Egg((4, 0, -172), (146, 165, 151)), Egg((4, 0, -112), (134, 142, 91))])     # and a full, heavy bottom
    an.mass('head', lambda p: [Egg((6, 0, -390), (158, 178, 141))], face_view)

    for nm, sg in (('near_l', -90.0), ('near_r', 90.0)):             # a folded wing lies ON the flank: over it from the front, behind its edge as soon
        an.over(nm, lambda p, sg=sg: 112.0 + 700.0 * math.cos(math.radians(sg + p.get('yaw', 0.0))))     # as the flank turns away

    def leg(sg, part):
        def one(p, to):
            d, v = p.get(part, {}), View(p.get('yaw', 0.0))
            x, up = d.get('dx', 0.0), d.get('dy', 0.0)
            hip, foot = to('body', (-26 - sg * 6, sg * 50, -74)), (x * v.s - 12 - sg * 15, sg * 58 + x * v.c, -15 + up)     # one foot a little ahead: two legs from the side too
            knee = (0.55 * hip[0] + 0.45 * foot[0] - 5, 0.5 * (hip[1] + foot[1]) + sg * 3, 0.45 * hip[2] + 0.55 * foot[2])
            far = ramp(-v.depth(0.0, sg * 58.0), -10.0, 50.0)        # the far one is a little darker, little by little
            t = toes(foot, 0.0, (-37, 37, 180, 0), (33, 33, 27, 36), 8.5, 'owl_foot', claw=('owl_claw', 10.0, 5.0), y=-8.0 + up,
                     under=('owl_beak_dark', 0.35))
            limb = Tube([hip, knee, foot], (36, 27, 14.5), mix(F, FS, 0.7 * far), under=(FS, 0.4), kids=t)
            for k in t:                                              # a lifted foot lets its toes hang
                swing(k, foot, -sg * d.get('rot', 0.0) * 1.6)
            return limb
        return one
    an.grow('leg_l', 'root', leg(-1.0, 'foot_l'))
    an.grow('leg_r', 'root', leg(1.0, 'foot_r'))

    def feather(side, long, colour):
        def one(p):
            d = p.get('tail', {})
            root = np.array((-104.0, side * 16.0, -96.0))
            t = Tube([root, (-134, side * 28, -72), (-104 - 0.72 * long, side * 42, -38), (-104 - long, side * 48, -14)], (20, 26, 24, 9), colour, under=('owl_wing', 0.25) if side else None)
            swing(t, root, -d.get('rot', 0.0) * 0.8)
            return swing(t, root, 2.2 * p.get('trail', 0.0) * 0.3 + 0.5 * d.get('rot', 0.0), 'y')
        return one
    for nm, side, long, col in (('tail_l', -1, 82, 'owl_wing_tip'), ('tail_r', 1, 82, 'owl_wing_tip'), ('tail_m', 0, 98, 'owl_wing')):
        an.grow(nm, 'body', feather(side, long, col))

    # the beak: a short hook that stands out of the face, the same from every side; its lower half drops to talk
    opened = lambda p: p.get('keys', {}).get('open', 0.0)            # noqa: E731
    an.grow('mouth', 'face', lambda p, to: (lambda o: Tube([(128, 0, -350), (156, 0, -342 + 12 * o), (170, 0, -334 + 18 * o)],
                                                           (17, 14 + 11 * o, 6 + 18 * o), 'mouth', rank=0))(opened(p)), face_view)
    an.grow('tongue', 'face', lambda p, to: (lambda o: Tube([(140, 0, -334 + 12 * o), (172, 0, -330 + 26 * o)], (8, 5 + 6 * o), 'tongue', rank=1)
                                             if o > 0.02 else None)(opened(p)), face_view)
    an.grow('jaw', 'face', lambda p, to: (lambda o: Tube([(130, 0, -340 + 10 * o), (158, 0, -335 + 37 * o), (176, 0, -331 + 36 * o)],
                                                         (14, 11 + 5 * o, 5 + 8 * o), 'owl_beak_dark', rank=2))(opened(p)), face_view)
    nostrils = [Tube([(170, sg * 11, -374), (175, sg * 12, -371)], 2.6, 'owl_beak_dark', curve=False) for sg in (-1, 1)]
    an.grow('beak', 'face', lambda p: Tube([(136, 0, -364), (162, 0, -361), (182, 0, -341 - 4 * opened(p)), (187 + 3 * opened(p), 0, -307 - 12 * opened(p))], (26, 22.5, 14.5, 4.5), 'owl_beak',
                                           under=('owl_beak_dark', 0.42), gloss=('paper', 0.5), kids=nostrils, cast=('owl_rim', 0.2, 5.0), rank=3), face_view)
    return an


def owl():
    """the owl's drawing: one neckless body, a heart-shaped facial disc, iris eyes, a hooked beak, layered wings.
    Drawn from the front, with a second drawing of what changes from the side (the outline of body and head) as keys
    that `owl_resolve` turns up; legs, tail and beak are limbs in space (`owl_limbs`)"""
    F, FS, FL = 'owl_f', 'owl_f_shade', 'owl_f_light'
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('body', 'root', pivot=(0, -24))
    a.part('belly', 'body', pivot=(0, -140))
    a.part('back', 'body', pivot=(0, -150))
    a.part('wing_l', 'body', pivot=(-134, -266))
    a.part('wing_r', 'body', pivot=(134, -266))
    a.part('tip_l', 'wing_l', pivot=(-142, -160))
    a.part('tip_r', 'wing_r', pivot=(142, -160))
    a.part('head', 'body', pivot=(0, -270))
    a.part('crown', 'head', pivot=(0, -490))
    a.part('nape', 'head', pivot=(0, -390))
    a.part('tuft_l', 'head', pivot=(-118, -496))
    a.part('tuft_r', 'head', pivot=(118, -500))
    a.part('face', 'head', pivot=(0, -380))
    a.part('disc_l', 'face', pivot=(-74, -386))
    a.part('disc_r', 'face', pivot=(74, -386))
    a.part('eye_l', 'disc_l', pivot=(-72, -392))
    a.part('eye_r', 'disc_r', pivot=(72, -392))
    a.part('pupil_l', 'eye_l', pivot=(-72, -392))
    a.part('pupil_r', 'eye_r', pivot=(72, -392))
    a.bend('body', (0, -24), (0, -270))

    a.add('shadow', oval(0, 2, 150, 14), 'shadow', a=0.16)

    # ---- wings: layered feathers folded on the flanks; the whole wing lifts at the shoulder, the tip trails. They are
    # painted twice: whole behind the body (here), and after it where they are nearer to us than the body is
    def wings(*near):
        for (sg, w, tp), cl in zip(((-1, 'wing_l', 'tip_l'), (1, 'wing_r', 'tip_r')), near):
            m = (lambda s: s) if sg < 0 else flip
            for x, y, wd, h, r in ((-160, -170, 42, 92, 10), (-142, -176, 42, 102, 4), (-124, -180, 40, 94, -4)):
                a.add(tp, m(_feather(x, y, wd, h, r)), 'owl_wing_tip', clip=cl)
            a.add(w, m(pen([(-170, -288, 44), (-108, -280, 30), (-100, -150, 30), (-182, -138, 30)])), 'owl_wing', name=w, clip=cl)
            for x, y, wd, h, r in ((-164, -214, 34, 70, 10), (-140, -220, 34, 74, 2), (-116, -214, 32, 66, -8)):
                a.add(w, m(_feather(x, y, wd, h, r)), F, clip=cl)
                a.add(w, m(pen([(x, y + 14, 0), (x, y + h - 14, 0)], closed=False)), 'owl_wing', stroke=2.5, a=0.7, clip=cl)
            for x, y, wd, h, r in ((-156, -266, 30, 52, 8), (-130, -268, 30, 54, 0)):
                a.add(w, m(_feather(x, y, wd, h, r)), FL, a=0.9, clip=cl)
            a.add(w, m(pen([(-170, -288, 44), (-108, -280, 30), (-116, -252, 20), (-166, -256, 20)])), FL, clip=(w,) + cl, a=0.35)
    wings((), ())

    # ---- legs, tail and beak have a place in space: painted here behind the body, and again further on where they are
    # nearer to us than it (`owl_limbs`)
    an = a.anatomy = owl_limbs(a)
    an.behind(('leg_l', 'leg_r', 'tail_l', 'tail_r', 'tail_m'))

    a.skin(F, 20)
    a.skin(F, 20, group='tuft_l')
    a.skin(F, 20, group='tuft_r')

    # ---- body and head: one mass (an owl has no neck to see), tufts on the head's corners. Each outline is a cage
    # with no straight side; its side keys are the same owl seen in profile
    a.add('body', _cage(OWL_FRONT_BODY), F, name='body', skin='only',
          keys={'breath': _cage(_grown(OWL_FRONT_BODY, 1.025, 1.012, -24)), 'puff': _cage(_grown(OWL_FRONT_BODY, 1.1, 1.02, -24)),
                'bside_r': _cage(OWL_SIDE_BODY), 'bside_l': _cage(_left(OWL_FRONT_BODY, OWL_SIDE_BODY))})
    tl_a, tr_a = [(-150, -482, 10), (-180, -580, 7), (-70, -520, 14)], [(150, -486, 10), (174, -588, 7), (66, -524, 14)]
    tl_b, tr_b = [(-140, -498, 5), (-168, -562, 4), (-96, -518, 7)], [(140, -502, 5), (164, -570, 4), (92, -522, 7)]
    # a tuft seen from the other side leans the other way: its 'turn' key is its mirror image, and half of it stands upright
    a.add('tuft_l', pen(tl_a), F, skin='only', group='tuft_l',
          keys={'flat': pen([(-150, -482, 10), (-208, -534, 7), (-70, -520, 14)]), 'tuft_l_turn': _other_side(tl_a, -118)})
    a.add('tuft_r', pen(tr_a), F, skin='only', group='tuft_r',
          keys={'flat': pen([(150, -486, 10), (206, -540, 7), (66, -524, 14)]), 'tuft_r_turn': _other_side(tr_a, 118)})
    for g in ('skin', 'tuft_l', 'tuft_r'):                           # each tuft grows out of the head, never out of the other tuft
        a.add('head', _cage(OWL_FRONT_HEAD), F, name='head', skin='only', group=g,
              keys={'hside_r': _cage(OWL_SIDE_HEAD), 'hside_l': _cage(_left(OWL_FRONT_HEAD, OWL_SIDE_HEAD))})
    a.add('tuft_l', pen(tl_b), 'owl_wing', a=0.9,
          keys={'flat': pen([(-140, -498, 5), (-192, -530, 4), (-96, -518, 7)]), 'tuft_l_turn': _other_side(tl_b, -118)})
    a.add('tuft_r', pen(tr_b), 'owl_wing', a=0.9,
          keys={'flat': pen([(140, -502, 5), (190, -536, 4), (92, -522, 7)]), 'tuft_r_turn': _other_side(tr_b, 118)})

    # ---- body: shade under the head, a pale front, rows of small feather marks, ruffles on the flanks
    a.add('body', pen([(-190, -340, 0), (190, -340, 0), (190, -286, 0), (0, -198, None), (-190, -286, 0)]), FS, clip='body', a=0.5)
    a.add('belly', _cage(OWL_FRONT_BELLY), 'owl_belly', clip='body', name='belly',
          keys={'breath': _cage(_grown(OWL_FRONT_BELLY, 1.03, 1.012, -18)), 'puff': _cage(_grown(OWL_FRONT_BELLY, 1.12, 1.02, -18))})
    a.add('belly', pen([(-120, -280, 0), (120, -280, 0), (120, -226, 0), (0, -198, None), (-120, -226, 0)]), 'owl_disc_shade', clip=('belly', 'body'), a=0.8)
    for row, (y, xs) in enumerate(((-176, (-44, 0, 44)), (-140, (-58, -20, 20, 58)), (-104, (-44, 0, 44)), (-68, (-24, 24)))):
        for x in xs:                                                # a row of chest feathers: each a soft scallop with its shade
            a.add('belly', pen([(x - 19, y - 12, 5), (x + 19, y - 12, 5), (x + 15, y + 6, 12), (x, y + 16, 9), (x - 15, y + 6, 12)]),
                  'owl_disc_shade', clip=('belly', 'body'), a=0.9)
            a.add('belly', pen([(x - 12, y - 6, 4), (x + 12, y - 6, 4), (x, y + 11, 6)]), 'owl_mark', clip=('belly', 'body'), a=0.9)
    for sg in (-1, 1):
        for y in (-96, -62):
            a.add('wing_l' if sg < 0 else 'wing_r', pen([(sg * 140, y - 14, 0), (sg * 128, y, None), (sg * 140, y + 12, 0)], closed=False),
                  FS, stroke=4, clip=('body', 'near_l' if sg < 0 else 'near_r'), a=lambda p: ramp(abs(math.cos(math.radians(p.get('yaw', 0.0)))), 0.9, 0.98))      # seen from the front and the back

    an.behind(('beak', 'jaw', 'mouth', 'tongue'))                     # a beak pointing away from us is behind the head

    # ---- head: painted again over the chest (it is in front of it when it tilts), a lighter crown with speckles, the facial disc (a heart: two round fields that meet in a point)
    a.add('head', _cage(OWL_FRONT_HEAD), F, name='head_over', keys={'hside_r': _cage(OWL_SIDE_HEAD), 'hside_l': _cage(_left(OWL_FRONT_HEAD, OWL_SIDE_HEAD))})
    a.add('crown', pen([(-120, -540, 40), (120, -540, 40), (70, -470, 30), (0, -452, 0), (-70, -470, 30)]), FL, clip='head', a=0.45)
    for dx, dy in ((-52, -500), (-20, -510), (16, -506), (50, -498), (-34, -486), (0, -492), (34, -484)):
        a.add('crown', oval(dx, dy, 6, 4.5, 10), 'owl_disc', clip='head', a=0.75)
    for sg, nm in ((-1, 'disc_l'), (1, 'disc_r')):
        a.add(nm, oval(sg * 74, -386, 100, 104), 'owl_rim', clip='head', a=0.55)
    for sg, nm in ((-1, 'disc_l'), (1, 'disc_r')):
        a.add(nm, oval(sg * 74, -384, 92, 96), 'owl_disc', clip='head', name=nm)
        a.add(nm, oval(sg * 92, -340, 70, 60), 'owl_disc_shade', clip=(nm, 'head'), a=0.55)
        for k, r in enumerate((150, 172, 194, 216)):                         # fine feather lines that fan out from the eye
            c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
            x0, y0 = sg * 72 + sg * c * -66, -392 - s * 66
            x1, y1 = sg * 72 + sg * c * -84, -392 - s * 84
            a.add(nm, pen([(x0, y0, 0), (x1, y1, 0)], closed=False), 'owl_disc_shade', stroke=3, clip=(nm, 'head'))

    # ---- eyes: no white. A dark ring, a big amber iris, a pupil with two lights, a feathered lid from above
    for sg, nm in ((-1, 'l'), (1, 'r')):
        cx, cy, R = sg * 72, -392, 56 if sg < 0 else 59
        e, pu = 'eye_' + nm, 'pupil_' + nm
        a.add(e, oval(cx, cy, R + 6, R + 6), 'owl_rim', clip='head')
        a.add(e, oval(cx, cy, R, R), 'owl_iris', name='iris_' + nm, clip='head')
        a.add(e, oval(cx, cy + R * 0.5, R * 1.1, R * 0.7), 'owl_iris_dark', clip=('iris_' + nm, 'head'), a=0.55)
        a.add(pu, oval(cx, cy, R * 0.6, R * 0.6), 'pupil', clip=('iris_' + nm, 'head'),
              keys={'wide': oval(cx, cy, R * 0.78, R * 0.78), 'narrow': oval(cx, cy, R * 0.42, R * 0.42)})
        a.add(pu, oval(cx - R * 0.24, cy - R * 0.26, R * 0.2, R * 0.2), 'paper', clip=('iris_' + nm, 'head'))
        a.add(pu, oval(cx + R * 0.22, cy + R * 0.28, R * 0.09, R * 0.09), 'paper', clip=('iris_' + nm, 'head'), a=0.8)
        top, lo = cy - R - 14, cy - R - 2
        x0, x1 = cx - R - 10, cx + R + 10
        lid = pen([(x0, top, 0), (x1, top, 0), (x1, lo, 0), (cx, lo, None), (x0, lo, 0)])
        shut = pen([(x0, top, 0), (x1, top, 0), (x1, cy + R * 0.5, 0), (cx, cy + R + 10, None), (x0, cy + R * 0.5, 0)])
        half = pen([(x0, top, 0), (x1, top, 0), (x1, cy - R * 0.2, 0), (cx, cy - R * 0.05, None), (x0, cy - R * 0.2, 0)])
        stern = pen([(x0, top, 0), (x1, top, 0), (x1, cy - R * (0.9 if sg < 0 else -0.1), 0), (cx, cy - R * 0.45, None),
                     (x0, cy - R * (-0.1 if sg < 0 else 0.9), 0)])
        a.add(e, lid, 'owl_f_light', clip=('iris_' + nm, 'head'), keys={'blink': shut, 'sleepy': half, 'stern': stern})
        a.add(e, pen([(x0, lo, 0), (cx, lo, None), (x1, lo, 0)], closed=False), 'owl_rim', stroke=6, clip=('iris_' + nm, 'head'),
              keys={'blink': pen([(x0, cy + R * 0.05, 0), (cx, cy + R * 0.6, None), (x1, cy + R * 0.05, 0)], closed=False),
                    'sleepy': pen([(x0, cy - R * 0.2, 0), (cx, cy - R * 0.05, None), (x1, cy - R * 0.2, 0)], closed=False),
                    'stern': pen([(x0, cy - R * (-0.1 if sg < 0 else 0.9), 0), (cx, cy - R * 0.45, None),
                                  (x1, cy - R * (0.9 if sg < 0 else -0.1), 0)], closed=False)})
        low = pen([(x0, cy + R + 16, 0), (x0, cy + R + 4, 0), (cx, cy + R + 4, None), (x1, cy + R + 4, 0), (x1, cy + R + 16, 0)])
        glad = pen([(x0, cy + R + 16, 0), (x0, cy + R * 0.7, 0), (cx, cy + R * 0.3, None), (x1, cy + R * 0.7, 0), (x1, cy + R + 16, 0)])
        a.add(e, low, 'owl_disc', clip=('iris_' + nm, 'head'), keys={'glad': glad})

    an.front(('beak', 'jaw', 'mouth', 'tongue'))

    # ---- what is seen from behind has no size at all until a key grows it; `face` turns the keys up as the owl's back
    # comes round to us: rows of feathers lapping down the back like tiles
    def grown(shape, key='tail_back', at=(0.0, -100.0)):
        p = shape.pts.copy()
        p[:, 0], p[:, 1] = at
        return shape.with_pts(p), {key: shape}
    for row, (y, xs) in enumerate(((-236, (-66, -22, 22, 66)), (-196, (-88, -44, 0, 44, 88)), (-156, (-66, -22, 22, 66)), (-116, (-88, -44, 0, 44, 88)))):
        for x in xs:
            for dy, col, al in ((0, 'owl_wing', 0.55), (-6, F, 1.0)):
                none, key = grown(pen([(x - 23, y - 16 + dy, 4), (x + 23, y - 16 + dy, 4), (x + 19, y + 8 + dy, 13), (x, y + 20 + dy, 10),
                                       (x - 19, y + 8 + dy, 13)]), 'owl_back', (0.0, -150.0))
                a.add('back', none, col, clip='body', a=al, keys=key)
    for y, xs in ((-448, (-52, 0, 52)), (-410, (-78, -26, 26, 78)), (-372, (-104, -52, 0, 52, 104)), (-334, (-78, -26, 26, 78)), (-298, (-52, 0, 52))):
        for x in xs:                                                # and the back of the head, in smaller, paler marks
            none, key = grown(pen([(x - 15, y - 3, 0), (x - 13, y + 5, 6), (x, y + 13, 8), (x + 13, y + 5, 6), (x + 15, y - 3, 0), (x, y + 6, 8)]), 'owl_nape', (0.0, -390.0))
            a.add('nape', none, FS, clip='head', a=0.55, keys=key)
    an.front(('leg_l', 'leg_r', 'tail_l', 'tail_r', 'tail_m'))         # the tail hangs over the low back from behind

    wings(('near_l',), ('near_r',))                                    # and here where they are nearer than the body
    return a


OWL_REST = {'head': dict(rot=3), 'tuft_r': dict(rot=4)}
OWL_POSES = {
    'rest': OWL_REST,
    'glad': blend(OWL_REST, {'yaw': -14.0, 'body': dict(bend=-5, rot=-2), 'head': dict(rot=9, dy=-6), 'keys': {'glad': 1.0, 'open': 0.5, 'wide': 0.4},
                             'tuft_l': dict(rot=-12), 'tuft_r': dict(rot=12), 'wing_l': dict(rot=16), 'wing_r': dict(rot=-16),
                             'tail': dict(rot=10)}, 1.0),
    'wave': blend(OWL_REST, {'yaw': -18.0, 'gaze': 12.0, 'body': dict(bend=8, rot=3), 'head': dict(rot=-12), 'wing_r': dict(rot=-128), 'tip_r': dict(rot=-18),
                             'keys': {'open': 0.7, 'glad': 0.5}, 'pupil_l': dict(dx=10, dy=-4), 'pupil_r': dict(dx=10, dy=-4),
                             'tuft_l': dict(rot=-8), 'tuft_r': dict(rot=10)}, 1.0),
    'hoot': blend(OWL_REST, {'yaw': 0.0, 'body': dict(bend=-10, rot=-3, sy=1.04), 'head': dict(rot=-8, dy=-8), 'keys': {'open': 1.0, 'blink': 1.0, 'puff': 0.8},
                             'wing_l': dict(rot=38), 'wing_r': dict(rot=-38), 'tip_l': dict(rot=14), 'tip_r': dict(rot=-14),
                             'tuft_l': dict(rot=-16), 'tuft_r': dict(rot=16), 'tail': dict(rot=18)}, 1.0),
    'startled': blend(OWL_REST, {'yaw': -10.0, 'gaze': 14.0, 'body': dict(sy=1.07, sx=0.95, dy=-10), 'head': dict(dy=-14), 'keys': {'narrow': 1.0, 'puff': 1.0, 'open': 0.3},
                                 'wing_l': dict(rot=64), 'wing_r': dict(rot=-64), 'tip_l': dict(rot=20), 'tip_r': dict(rot=-20),
                                 'tuft_l': dict(rot=-24, dy=-6), 'tuft_r': dict(rot=24, dy=-6), 'eye_l': dict(sx=1.08, sy=1.08),
                                 'eye_r': dict(sx=1.08, sy=1.08)}, 1.0),
    'stern': blend(OWL_REST, {'yaw': 34.0, 'gaze': -30.0, 'body': dict(bend=4, sy=0.97), 'head': dict(rot=-4, dy=6), 'keys': {'stern': 1.0, 'flat': 0.7},
                              'pupil_l': dict(dx=6, dy=4), 'pupil_r': dict(dx=6, dy=4)}, 1.0),
    'tilt': blend(OWL_REST, {'yaw': -24.0, 'gaze': 16.0, 'head': dict(rot=-34, dx=-6), 'body': dict(bend=6), 'keys': {'wide': 1.0, 'flat': -0.2},
                             'tuft_l': dict(rot=10), 'tuft_r': dict(rot=-6), 'foot_l': dict(dy=-18, rot=18)}, 1.0),
    'sleepy': blend(OWL_REST, {'yaw': 10.0, 'body': dict(sy=0.96, sx=1.03), 'head': dict(rot=8, dy=10), 'keys': {'sleepy': 1.0, 'flat': 1.0, 'puff': 0.5}}, 1.0),
}
OWL_FOLLOW = (('tuft_l', 1.0, 5.0), ('tuft_r', 1.0, 5.4), ('tip_l', 0.8, 3.4), ('tip_r', 0.8, 3.6), ('tail', 0.6, 2.8))


# ------------------------------------------------------------------------------------------------ the bee (her drawing: bee.py)
BEE_REST = {'head': dict(rot=-4)}
BEE_POSES = {
    'rest': BEE_REST,
    'glad': blend(BEE_REST, {'yaw': 40.0, 'body': dict(rot=-8, dy=-16), 'head': dict(rot=8), 'abdomen': dict(rot=10), 'keys': {'glad': 1.0, 'open': 0.5},
                             'ant_l': dict(rot=-14), 'ant_r': dict(rot=14), 'leg_f': dict(rot=-40), 'leg_f2': dict(rot=-50)}, 1.0),
    'wave': blend(BEE_REST, {'yaw': 24.0, 'gaze': 0.0, 'body': dict(rot=6), 'head': dict(rot=-10), 'leg_f': dict(rot=26, splay=126), 'keys': {'open': 0.6, 'glad': 0.5},
                             'abdomen': dict(rot=-8), 'ant_r': dict(rot=12), 'glint_l': dict(dx=4), 'glint_r': dict(dx=4)}, 1.0),
    'buzz': blend(BEE_REST, {'yaw': 62.0, 'body': dict(rot=-14, dy=-26, sy=1.04), 'head': dict(rot=-6), 'abdomen': dict(rot=18), 'keys': {'open': 1.0, 'blink': 1.0},
                             'ant_l': dict(rot=-20), 'ant_r': dict(rot=20), 'leg_f': dict(rot=-70), 'leg_f2': dict(rot=-80),
                             'leg_m': dict(rot=-20), 'leg_h': dict(rot=14), 'sting': dict(rot=-10)}, 1.0),
    'startled': blend(BEE_REST, {'yaw': 46.0, 'gaze': -8.0, 'body': dict(dy=-40, rot=10, sx=0.95, sy=1.06), 'abdomen': dict(rot=-22), 'head': dict(rot=10),
                                 'eye_l': dict(sx=1.1, sy=1.1), 'eye_r': dict(sx=1.1, sy=1.1), 'ant_l': dict(rot=-30), 'ant_r': dict(rot=30),
                                 'keys': {'open': 0.4}, 'leg_f': dict(rot=-60), 'leg_m': dict(rot=30), 'leg_h': dict(rot=40),
                                 'leg_f2': dict(rot=-40), 'leg_m2': dict(rot=26), 'leg_h2': dict(rot=36)}, 1.0),
    'look': blend(BEE_REST, {'yaw': 98.0, 'gaze': -20.0, 'body': dict(rot=12, dy=10), 'head': dict(rot=16), 'abdomen': dict(rot=-6), 'glint_l': dict(dx=6, dy=10),
                             'glint_r': dict(dx=6, dy=10), 'ant_l': dict(rot=20), 'ant_r': dict(rot=26)}, 1.0),
    'sleepy': blend(BEE_REST, {'yaw': 58.0, 'body': dict(dy=34, rot=6), 'head': dict(rot=14), 'abdomen': dict(rot=-12), 'keys': {'sleepy': 1.0},
                               'ant_l': dict(rot=36), 'ant_r': dict(rot=44), 'leg_f': dict(rot=10), 'leg_m': dict(rot=8)}, 1.0),
}
BEE_FOLLOW = (('abdomen', 0.7, 3.0), ('ant_l', 1.2, 5.0), ('ant_r', 1.2, 5.6), ('leg_h', 1.0, 3.6), ('leg_m', 1.0, 4.0), ('leg_h2', 1.0, 3.4),
              ('leg_m2', 1.0, 4.2), ('sting', 0.6, 4.0))


# ------------------------------------------------------------------------------------------------ the snail (its drawing: snail.py)
SNAIL_REST = {'stalk_l': dict(rot=-4), 'stalk_r': dict(rot=6)}
SNAIL_POSES = {
    'rest': SNAIL_REST,
    'glad': blend(SNAIL_REST, {'yaw': 48.0, 'head': dict(bend=-10, dy=-4), 'keys': {'glad': 1.0, 'open': 0.4}, 'stalk_l': dict(rot=-16), 'stalk_r': dict(rot=18),
                               'shell': dict(rot=-3), 'feel_a': dict(rot=-14), 'feel_b': dict(rot=-10)}, 1.0),
    'look_up': blend(SNAIL_REST, {'yaw': 84.0, 'head': dict(bend=-22), 'stalk_l': dict(rot=-10), 'stalk_r': dict(rot=-6), 'pupil_l': dict(dy=-8),
                                  'pupil_r': dict(dy=-9), 'keys': {'open': 0.3}}, 1.0),
    'talk': blend(SNAIL_REST, {'yaw': 62.0, 'head': dict(bend=12), 'keys': {'open': 1.0}, 'stalk_l': dict(rot=8), 'stalk_r': dict(rot=20),
                               'feel_a': dict(rot=12), 'feel_b': dict(rot=16), 'pupil_l': dict(dx=6), 'pupil_r': dict(dx=7)}, 1.0),
    'shy': blend(SNAIL_REST, {'yaw': 70.0, 'gaze': -14.0, 'head': dict(bend=-8, sy=0.78, dy=6), 'keys': {'shy': 1.0}, 'shell': dict(rot=4)}, 1.0),
    'curious': blend(SNAIL_REST, {'yaw': 98.0, 'gaze': 8.0, 'head': dict(bend=30), 'stalk_l': dict(rot=14), 'stalk_r': dict(rot=24), 'pupil_l': dict(dx=8, dy=6),
                                  'pupil_r': dict(dx=9, dy=7), 'feel_a': dict(rot=18), 'body': dict(sx=1.04)}, 1.0),
    'sleepy': blend(SNAIL_REST, {'yaw': 74.0, 'head': dict(bend=18, sy=0.9), 'keys': {'sleepy': 1.0}, 'stalk_l': dict(rot=16), 'stalk_r': dict(rot=26)}, 1.0),
}
SNAIL_FOLLOW = (('stalk_l', 1.4, 2.6), ('stalk_r', 1.4, 2.9), ('feel_a', 1.0, 4.0), ('feel_b', 1.0, 4.4), ('shell', 0.15, 2.0))


def _add(pose, part, **kw):
    """add to a part's numbers in a pose"""
    d = dict(pose.get(part, {}))
    for k, v in kw.items():
        d[k] = d.get(k, 1.0 if k in ('sx', 'sy') else 0.0) + v
    pose[part] = d


class Critter:
    """a drawn mascot performing, built as Rive's characters are: an acting pose (pose_fn(t), default its rest pose)
    under clips playing on the layers of `self.show`. With life=True it has what a living thing does by itself: its
    breath and weight (`life`), looks around with its eyes leading its head (`looks`), and blinks at uneven gaps,
    now and then twice, whenever its head turns, and at the times in blink_at. Loose parts still trail on springs. A clip adds its own
    layers, and changes the base loop with a crossfade: c.show.play('base', dance_clip(name), at=2.0, fade=0.4)."""

    def __init__(self, name, pose_fn=None, life=True, looks=True, blinks=True, t1=40.0, seed=None, blink_at=()):
        self.name = name
        self.art, self.rest, self.poses, self.follow, self.alive = CAST[name]
        self.fn = pose_fn or (lambda t: self.rest)
        self.show = tl.Show()
        seed = sum(map(ord, name)) if seed is None else seed
        starts = []
        if life:
            for layer, clip in LIFE[name]().items():
                self.show.play(layer, clip)
        if life and looks:
            clip, starts = tl.glances(t1, seed, wide=GLANCE[name][0], side=GLANCE[name][1])
            self.show.play('look', clip)
        if life and blinks:
            self.show.shots('blink', tl.blink(), tl.blink_times(t1, seed, also=list(starts) + list(blink_at)))
        self._cache, self.lag = {}, None
        self.rep = None

    def can(self):
        """what it can be told to do: {'actions': [...], 'states': [...]}"""
        self.rep = self.rep or repertoire(self.name)
        return self.rep.names()

    def do(self, what, at, until=None):
        """tell it to do something on the film's clock, before its first frame is drawn: an action at a time
        (c.do('wave', T.at('hello'))) or a state from a time to another (c.do('dance', 8.0, until=16.0))"""
        self.rep = self.rep or repertoire(self.name)
        self.rep.cue(self.show, what, at, until=until)
        self._cache, self.lag = {}, None
        return self

    def acting(self, t):
        """the pose at t before the springs: the acting pose with every layer on it, a look added to where the head
        turns (the pupils a little ahead of the head, the body a little behind)"""
        key = round(t * 240)
        if key not in self._cache:
            if len(self._cache) > 4000:
                self._cache.clear()
            p = dict(self.fn(t))
            more = self.show.at(t)
            lk = more.pop('look', None)
            p = tl.merge(p, more)
            tn = p.pop('turn', {})                                   # a clip's channels 'turn.yaw' and 'turn.gaze'
            p['yaw'] = p.get('yaw', REST_YAW[self.name]) + tn.get('yaw', 0.0)
            p['gaze'] = p.get('gaze', 0.0) + tn.get('gaze', 0.0)
            if lk:
                eyes, head, body = lk.get('eyes', 0.0), lk.get('head', 0.0), lk.get('body', 0.0)
                p = look(self.name, p, head)
                p['eyes'] = p.get('eyes', 0.0) + 9.0 * (eyes - head)
                p['yaw'] += LOOK_BODY * body                         # the body follows a look a little, and the head does not go further for it
                p['gaze'] -= LOOK_BODY * body
                _add(p, 'body', rot=1.6 * body)
            self._cache[key] = p
        return self._cache[key]

    def _swing(self, t):
        p = self.acting(t)
        b, h = p.get('body', {}), p.get('head', {})
        return b.get('rot', 0.0) + b.get('bend', 0.0) + h.get('rot', 0.0) + h.get('bend', 0.0)

    def pose(self, t):
        """the full pose at t, ready to draw. Which way it faces and looks (`yaw`, `gaze`) is only numbers until this last
        step, so a look on a turned body, a turn under a dance and a lag on both simply add up"""
        if self.lag is None:                                         # built at the first frame: the show is complete by then
            self._cache = {}
            self.lag = {n: Follow(self._swing, freq=f, zeta=0.35) for n, g, f in self.follow}
            self.late = Follow(lambda u: self.acting(u)['yaw'], freq=2.6, zeta=0.5)
        p = dict(self.acting(t))
        p['keys'] = {k: min(max(v, -0.3), 1.25) for k, v in p.get('keys', {}).items()}
        now = self._swing(t)
        for n, g, f in self.follow:
            _add(p, n, rot=(self.lag[n].at(t) - now) * g)
        p['trail'] = min(max(self.late.at(t) - p['yaw'], -45.0), 45.0)      # what is loose lags behind a turn, and swings past when it stops
        if self.alive:
            self.alive(p, t)
        return RESOLVE[self.name](p)

    def draw(self, cv, t, x, y, s=1.0):
        """paint the mascot at t with its feet at (x, y)"""
        self.art.draw(cv, self.pose(t), x, y, s)


def turned(pose, k, table):
    """the pose with the head turned by k (-1 left .. 1 right), the way a one-view drawing turns: what is on the face
    slides across the head by its depth, and what nears the edge is squashed. table = {part: (dx, squash, side)}:
    side says which way it must go to be squashed (0: both ways)"""
    p = dict(pose)
    for part, (dx, sq, side) in table.items():
        near = abs(k) if side == 0 else max(k * side, 0.0)
        d = dict(p.get(part, {}))
        d['dx'] = d.get('dx', 0.0) + dx * k
        d['sx'] = d.get('sx', 1.0) * (1.0 - sq * near)
        p[part] = d
    return p


def sphere(pose, deg, table, R):
    """the pose with a round head turned by deg (any angle): each face part sits at its own angle phi round the
    head; it slides to R*sin(phi + turn) and is seen by cos(phi + turn), so it thins to a sliver at the edge and is
    gone behind it. Eyes and mouth use ONE rule, so they stay in line. table = {part: (phi, flat)}; flat=False for
    a part that stands off the head (a feeler, a beak): it keeps its width, and slides by its own share (gain)"""
    p = dict(pose)
    for part, (phi, flat, *g) in table.items():
        gain = g[0] if g else (1.0 if flat else 0.45)
        hide = len(g) > 1 and g[1]                                  # a beak: it stands off the head but is gone behind it
        a0, a1 = math.radians(phi), math.radians(phi + deg)
        d = dict(p.get(part, {}))
        d['dx'] = d.get('dx', 0.0) + R * gain * (math.sin(a1) - math.sin(a0))
        if flat:
            c = max(math.cos(a1), 0.0)
            c *= smooth(c / 0.3)                                     # the last sliver goes: a line at the edge is not an eye
            d['sx'] = d.get('sx', 1.0) * c / math.cos(a0)
            d['sy'] = d.get('sy', 1.0) * (0.25 + 0.75 * smooth(min(c / 0.3, 1.0)))     # a sliver also shortens: it leaves, it does not blink out
        elif hide:
            v = smooth(min(max((math.cos(a1) + 0.46) / 0.34, 0.0), 1.0))
            d['sx'], d['sy'] = d.get('sx', 1.0) * v, d.get('sy', 1.0) * v
        p[part] = d
    return p


OWL_TURN = {'pupil_l': (7, 0.0, 0), 'pupil_r': (7, 0.0, 0)}
OWL_TUFTS = {'tuft_l': (-102.0, False, 0.804), 'tuft_r': (78.0, False, 0.804)}    # on the sides of the head: nearly in line in profile, changed sides from behind
OWL_NECK = 100.0                  # an owl's head turns far on its body, both ways (degrees)
WING_SWEEP = 24.0                 # degrees a folded wing leans back along the owl's side in profile
REST_YAW = dict(owl=0.0, bee=bee.REST_YAW, snail=snail.REST_YAW)       # which way each one faces in its rest pose
GAZE = dict(owl=72.0, bee=58.0, snail=50.0)                             # how far a full look turns each head, in degrees


def look(name, pose, k):
    """a critter's pose with its head turned by k (-1..1, 1 = toward screen right when it faces us) on its body. It only
    adds to the pose's `gaze`: how far that neck really goes, and what the face looks like there, is worked out once, last
    of all, in `Critter.pose`"""
    p = dict(pose)
    p['gaze'] = p.get('gaze', 0.0) + GAZE[name] * k
    return p


def face(name, pose, yaw, head=0.0):
    """a critter's pose with its WHOLE body turned to face yaw degrees (0 = the lens, 90 = screen right, 180 = its back
    to us), and its head turned a further `head` degrees on the body. Any critter, any direction."""
    p = dict(pose)
    p['yaw'] = yaw
    p['gaze'] = p.get('gaze', 0.0) + head
    return p


def owl_eye(h):
    """the owl's left eye (screen left when it faces us) with its head turned h degrees: (the middle of its disc, how wide it is, how
    high), 1 = as from the front. Turned toward it (h > 0) it is the near eye: it slides to the middle of the profile, is
    never wider than from the front, and leaves round the back edge of the face. Turned away it is the far one: it narrows
    as it goes round the head and is there until the head has turned 70 degrees"""
    a = math.radians(h)
    if h > 90.0:
        w = 0.84 * max(math.cos(math.radians((h - 90.0) * 90.0 / 42.0)), 0.0) if h < 132.0 else 0.0
        x = 168.0 - 100.0 * w
    elif h >= 0.0:
        w, x = 1.0 - 0.16 * smooth(max(h - 20.0, 0.0) / 70.0), 84.0 * math.sin(a) - 74.0 * math.cos(a)
    else:
        w = max(math.cos(math.radians(20.0 - h)), 0.0) / math.cos(math.radians(20.0)) if h > -70.0 else 0.0
        x = 152.0 * math.sin(a) - 74.0 * math.cos(a)
    return x, w, 0.6 + 0.4 * ramp(w, 0.0, 0.3)


def owl_resolve(p):
    """the last step before drawing the owl: `yaw` and `gaze` become the pose its drawing takes.

    The owl is round, so its one drawing turns all the way: the belly slides round the body and is gone behind it,
    each wing rides its side (the near wing lies across the body in profile, the far one is hidden) and the face follows on
    the head. Its legs, tail and beak turn by themselves: they have a place in space."""
    yaw, trail = p.get('yaw', 0.0), p.get('trail', 0.0)
    hd = owl_heading(p)
    sb, cb, sh = math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), math.sin(math.radians(hd))
    p = turned(p, sh, OWL_TURN)
    for nm, sg in (('disc_l', 1.0), ('disc_r', -1.0)):
        x, w, h = owl_eye(wrap(sg * hd))
        d = dict(p.get(nm, {}))
        d['dx'], d['sx'], d['sy'] = d.get('dx', 0.0) + sg * (x + 74.0), d.get('sx', 1.0) * w, d.get('sy', 1.0) * h
        p[nm] = d
    p = sphere(p, hd, OWL_TUFTS, 150.0)
    for nm in OWL_TUFTS:                                          # swept back, away from the face: from the side they lie one before the other
        _add(p, nm, rot=-17.0 * sh * abs(sh), sy=0.0)
    k = dict(p.get('keys', {}))
    k['tuft_l_turn'] = k['tuft_r_turn'] = 0.5 - 0.5 * math.cos(math.radians(hd))     # upright in profile, mirrored from behind
    # the side drawings: the outline of the body and of the head
    k['bside_r'], k['bside_l'] = max(sb, 0.0) ** 2, max(-sb, 0.0) ** 2
    k['hside_r'], k['hside_l'] = max(sh, 0.0) ** 2, max(-sh, 0.0) ** 2
    p['keys'] = k
    _add(p, 'head', rot=6.0 * math.sin(math.radians(hd - yaw)), dx=8.0 * sb)
    # the pale front slides round the chest and narrows: in profile it is the curve of the chest, then it is gone
    w = min(max((cb + 0.45) / 1.45, 0.0), 1.0)
    d = dict(p.get('belly', {}))
    d['dx'] = d.get('dx', 0.0) + sb * (120.0 + 89.0 * max(-cb, 0.0))
    d['sx'] = d.get('sx', 1.0) * w
    d['sy'] = d.get('sy', 1.0) * (0.7 + 0.3 * smooth(min(w / 0.3, 1.0)))
    p['belly'] = d
    for nm, phi, tip in (('wing_l', -90.0, 'tip_l'), ('wing_r', 90.0, 'tip_r')):
        a0, a1 = math.radians(phi), math.radians(phi + yaw)
        c = math.cos(a1)
        d = dict(p.get(nm, {}))
        d['dx'] = d.get('dx', 0.0) + 146.0 * (math.sin(a1) - math.sin(a0))
        d['sx'] = d.get('sx', 1.0) * (1.0 + 0.45 * max(c, 0.0))
        d['rot'] = d.get('rot', 0.0) + WING_SWEEP * sb * max(c, 0.0)  # folded along the side, its tip toward the tail
        p[nm] = d
    _add(p, 'body', dy=-OWL_LIFT)                                    # it stands on its legs
    ch = math.cos(math.radians(hd))
    p['keys'] = dict(p.get('keys', {}), owl_back=1.0 if cb < 0.0 else 0.0, owl_nape=1.0 if ch < 0.0 else 0.0)
    p['back'] = dict(p.get('back', {}), dx=-118.0 * sb, sx=max(-cb, 0.0))     # the back's feathers come round the far edge as the belly did
    p['nape'] = dict(p.get('nape', {}), dx=-112.0 * sh, sx=max(-ch, 0.0))
    p['crown'] = dict(p.get('crown', {}), dx=26.0 * sh)
    for nm in ('pupil_l', 'pupil_r'):
        _add(p, nm, dx=p.get('eyes', 0.0))
    for nm, g in (('tuft_l', 0.22), ('tuft_r', 0.22), ('tip_l', 0.12), ('tip_r', 0.12)):      # what is loose trails behind a turn
        _add(p, nm, rot=g * trail)
    return p


# ------------------------------------------------------------------------------------------------ how they move
# Built the way Rive's character files are (docs/MASCOT-RIG.md, round 18): poses a few frames apart on many parts,
# one ease, and every part taking the beat a few frames after the part it hangs on. ORDER is that delay in frames at
# 60 fps: 0 at the core of the body, more the further out and the looser the part (Rive's files: 2 to 13 frames).
ORDER = dict(
    owl={'body': 0, 'keys': 0, 'belly': 3, 'head': 5, 'wing_l': 7, 'wing_r': 8, 'tail': 9, 'tuft_l': 11, 'tuft_r': 13, 'tip_l': 12,
         'tip_r': 14, 'foot_l': 0, 'foot_r': 0, 'pupil_l': 2, 'pupil_r': 2, 'eye_l': 4, 'eye_r': 4},
    bee={'body': 0, 'keys': 0, 'head': 4, 'abdomen': 6, 'sting': 11, 'leg_f': 5, 'leg_f2': 6, 'leg_m': 9, 'leg_m2': 10, 'leg_h': 12,
         'leg_h2': 13, 'ant_l': 9, 'ant_r': 11, 'glint_l': 5, 'glint_r': 5},
    snail={'body': 0, 'keys': 0, 'head': 4, 'shell': 7, 'feel_a': 8, 'feel_b': 10, 'stalk_l': 9, 'stalk_r': 12, 'pupil_l': 11, 'pupil_r': 14},
)
GLANCE = dict(owl=(0.45, 0), bee=(0.5, 0), snail=(0.6, 0))          # how far an idle glance turns the head, and to which side only (0: both)
LOOK_BODY = 9.0           # how far the body follows a full look, in degrees
ARRIVE = (0.12, 0.5, 0.3, 1.1)            # into a pose: leaves fast, arrives a touch past it and settles


def _shift(frames, every, a, b):
    """keys for a weight that rests on one side, moves across in `every` frames, rests on the other and comes back"""
    half = frames // 2
    return [(0, a, 'ease'), (half - every, a, 'hold'), (half, b, 'ease'), (frames - every, b, 'hold')]


def _keys(clip, chan, keys):
    for k in keys:
        clip.key(chan, *k)


def owl_life():
    """an owl standing: it breathes (chest, then head, wings, tufts and tail, each a little later) and now and then
    moves its weight from one foot to the other"""
    b = tl.Clip(240)                                                     # two breaths
    b.swing('keys.breath', (0.0, 1.0), 60)
    b.swing('body.dy', (0.0, -5.0), 60).swing('body.sy', (1.0, 1.022), 60).swing('body.sx', (1.0, 0.992), 60)
    b.swing('belly.sy', (1.0, 1.02), 60)
    b.swing('head.dy', (0.0, -3.0), 60)
    b.swing('wing_l.rot', (0.0, 5.0), 60).swing('wing_r.rot', (0.0, -5.0), 60)
    b.swing('tip_l.rot', (0.0, 5.0), 60).swing('tip_r.rot', (0.0, -5.0), 60)
    b.swing('tuft_l.rot', (2.0, -4.0), 60).swing('tuft_r.rot', (-2.0, 4.0), 60)
    b.swing('tuft_l.sy', (1.0, 0.94), 60).swing('tuft_r.sy', (1.0, 0.94), 60)
    b.swing('tail.rot', (-1.5, 3.0), 60)
    b.stagger(ORDER['owl'])
    s = tl.Clip(600)                                                     # the weight changes feet every five seconds
    _keys(s, 'body.rot', _shift(600, 44, -1.6, 1.6))
    _keys(s, 'body.dx', _shift(600, 44, -4.0, 4.0))
    _keys(s, 'head.rot', _shift(600, 44, 2.2, -2.2))
    _keys(s, 'tail.rot', _shift(600, 44, 2.0, -2.0))
    _keys(s, 'tuft_l.rot', _shift(600, 44, -1.5, 1.5))
    _keys(s, 'tuft_r.rot', _shift(600, 44, -1.5, 1.5))
    s.stagger(ORDER['owl'])
    return dict(base=b, weight=s)


def bee_life():
    """a bee hanging in the air: she bobs, and everything that hangs from her (abdomen, sting, six legs, feelers)
    swings a little later than she does"""
    b = tl.Clip(160)
    b.swing('keys.breath', (0.0, 1.0), 40)
    b.swing('body.dy', (-9.0, 9.0), 40).swing('body.rot', (1.6, -1.6), 40, delay=30).swing('body.sy', (1.02, 0.985), 40)
    b.swing('head.rot', (-2.5, 2.5), 40).swing('head.dy', (-1.5, 1.5), 40)
    b.swing('abdomen.rot', (-4.0, 5.0), 40).swing('abdomen.bend', (-5.0, 7.0), 40)
    b.swing('sting.rot', (-4.0, 4.0), 40)
    for n, k in (('leg_f', 5.0), ('leg_f2', 4.0), ('leg_m', 7.0), ('leg_m2', 6.0), ('leg_h', 9.0), ('leg_h2', 8.0)):
        b.swing(n + '.rot', (-k, k), 40)
    b.swing('ant_l.rot', (-6.0, 5.0), 40).swing('ant_r.rot', (-5.0, 7.0), 40)
    b.stagger(ORDER['bee'])
    s = tl.Clip(520)                                                     # she drifts a little from side to side
    _keys(s, 'body.dx', _shift(520, 70, -8.0, 8.0))
    _keys(s, 'body.rot', [(0, 0.0, 'ease'), (190, 0.0, 'hold'), (225, -3.0, 'ease'), (260, 0.0, 'ease'), (450, 0.0, 'hold'), (485, 3.0, 'ease')])
    _keys(s, 'abdomen.bend', [(0, 0.0, 'ease'), (190, 0.0, 'hold'), (225, 6.0, 'ease'), (260, 0.0, 'ease'), (450, 0.0, 'hold'), (485, -6.0, 'ease')])
    s.stagger(ORDER['bee'])
    return dict(base=b, weight=s)


def snail_life():
    """a snail at rest: slow breath along its foot, the house settling after it, eye stalks that sway and stretch
    and feelers that keep sensing, twice as fast as everything else"""
    b = tl.Clip(360)
    b.swing('keys.breath', (0.0, 1.0), 90)
    b.swing('body.sx', (1.0, 1.014), 90).swing('body.sy', (1.0, 0.985), 90)
    b.swing('head.bend', (-3.0, 3.5), 90).swing('head.dy', (0.0, -3.0), 90)
    b.swing('shell.rot', (0.9, -0.9), 90).swing('shell.dy', (0.0, -2.5), 90)
    b.swing('stalk_l.rot', (-5.0, 4.0), 90).swing('stalk_r.rot', (4.0, -6.0), 90)
    b.swing('stalk_l.sy', (1.0, 1.05), 90).swing('stalk_r.sy', (1.04, 1.0), 90)
    b.swing('feel_a.rot', (-7.0, 6.0), 45).swing('feel_b.rot', (6.0, -5.0), 45)
    b.swing('pupil_l.dx', (-1.5, 1.5), 90).swing('pupil_r.dx', (-1.5, 1.5), 90)
    b.stagger(ORDER['snail'])
    s = tl.Clip(660)                                                     # now and then the neck reaches out and comes back
    _keys(s, 'head.dx', [(0, 0.0, 'ease'), (300, 0.0, 'hold'), (340, 9.0, 'ease'), (430, 9.0, 'hold'), (480, 0.0, 'ease')])
    _keys(s, 'head.bend', [(0, 0.0, 'ease'), (300, 0.0, 'hold'), (340, -7.0, 'ease'), (430, -7.0, 'hold'), (480, 0.0, 'ease')])
    _keys(s, 'stalk_l.rot', [(0, 0.0, 'ease'), (300, 0.0, 'hold'), (340, 9.0, 'ease'), (430, 9.0, 'hold'), (480, 0.0, 'ease')])
    _keys(s, 'stalk_r.rot', [(0, 0.0, 'ease'), (300, 0.0, 'hold'), (340, 12.0, 'ease'), (430, 12.0, 'hold'), (480, 0.0, 'ease')])
    _keys(s, 'shell.rot', [(0, 0.0, 'ease'), (300, 0.0, 'hold'), (340, -1.5, 'ease'), (430, -1.5, 'hold'), (480, 0.0, 'ease')])
    s.stagger(ORDER['snail'])
    return dict(base=b, weight=s)


LIFE = dict(owl=owl_life, bee=bee_life, snail=snail_life)


def dance_clip(name):
    """each critter's dance in its own body, as a clip of 8 beats (30 frames a beat; lock it to a song with
    timeline.beat_clock): the body is down and squashed ON the beat and up between beats, the sway takes a bar, and
    the beat runs out through the body (ORDER). An owl bobs, flaps one wing a beat and taps its feet; a bee bobs in
    the air, wags her abdomen and claps her front legs; a snail pumps its foot and rocks its neck, its house and
    its stalks bouncing after it."""
    c = tl.Clip(240)
    if name == 'owl':
        c.swing('body.dy', (11.0, -7.0), 15).swing('body.sy', (0.93, 1.045), 15).swing('body.sx', (1.055, 0.97), 15)
        c.swing('body.bend', (11.0, -11.0), 60).swing('body.rot', (3.0, -3.0), 60, delay=3)
        c.swing('belly.sy', (0.96, 1.035), 15).swing('turn.yaw', (17.0, -17.0), 60, delay=2)
        c.swing('head.dy', (6.0, -3.0), 15).swing('head.rot', (-9.0, 9.0), 60)
        _keys(c, 'wing_l.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, 46.0), (15, 8.0), (30, 16.0), (45, 8.0))])
        _keys(c, 'wing_r.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, -16.0), (15, -8.0), (30, -46.0), (45, -8.0))])
        _keys(c, 'tip_l.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, 16.0), (15, -3.0), (30, 6.0), (45, -3.0))])
        _keys(c, 'tip_r.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, -6.0), (15, 3.0), (30, -16.0), (45, 3.0))])
        _keys(c, 'foot_l.dy', [(f + 60 * k, v) for k in range(4) for f, v in ((0, 0.0), (15, -20.0), (30, 0.0))])
        _keys(c, 'foot_l.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, 0.0), (15, 16.0), (30, 0.0))])
        _keys(c, 'foot_r.dy', [(f + 60 * k, v) for k in range(4) for f, v in ((30, 0.0), (45, -20.0), (60, 0.0)) if f + 60 * k < 240])
        _keys(c, 'foot_r.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((30, 0.0), (45, -16.0), (60, 0.0)) if f + 60 * k < 240])
        c.key('foot_r.dy', 0, 0.0).key('foot_r.rot', 0, 0.0)
        c.swing('tail.rot', (13.0, -13.0), 60)
        c.swing('tuft_l.rot', (-9.0, 5.0), 15).swing('tuft_r.rot', (9.0, -5.0), 15)
        c.swing('tuft_l.sy', (0.9, 1.05), 15).swing('tuft_r.sy', (0.9, 1.05), 15)
    elif name == 'bee':
        c.swing('body.dy', (14.0, -24.0), 15).swing('body.sy', (0.95, 1.04), 15).swing('body.sx', (1.04, 0.975), 15)
        c.swing('body.dx', (26.0, -26.0), 60).swing('body.rot', (-9.0, 9.0), 60, delay=4)
        c.swing('head.rot', (8.0, -8.0), 60).swing('head.dy', (3.0, -2.0), 15).swing('turn.yaw', (24.0, -24.0), 60, delay=3)
        c.swing('abdomen.rot', (9.0, -7.0), 15).swing('abdomen.bend', (24.0, -16.0), 30)
        c.swing('sting.rot', (-9.0, 8.0), 15)
        _keys(c, 'leg_f.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, -72.0), (15, -12.0), (30, -20.0), (45, -12.0))])
        _keys(c, 'leg_f2.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, -20.0), (15, -12.0), (30, -72.0), (45, -12.0))])
        c.swing('leg_m.rot', (20.0, -14.0), 60).swing('leg_h.rot', (24.0, -16.0), 60)
        c.swing('leg_m2.rot', (-16.0, 12.0), 60).swing('leg_h2.rot', (-20.0, 14.0), 60)
        c.swing('ant_l.rot', (-15.0, 9.0), 15).swing('ant_r.rot', (15.0, -9.0), 15)
    else:
        c.swing('body.sx', (1.04, 0.972), 15).swing('body.sy', (0.96, 1.03), 15).swing('turn.gaze', (20.0, -20.0), 60, delay=3)
        c.swing('head.bend', (12.0, -10.0), 60).swing('head.dy', (8.0, -4.0), 15).swing('head.sy', (0.95, 1.035), 15)
        c.swing('shell.rot', (-5.0, 4.0), 60).swing('shell.dy', (3.0, -8.0), 15).swing('shell.sy', (0.97, 1.03), 15)
        c.swing('stalk_l.rot', (17.0, -9.0), 30).swing('stalk_r.rot', (-9.0, 17.0), 30)
        c.swing('stalk_l.sy', (0.94, 1.05), 15).swing('stalk_r.sy', (0.94, 1.05), 15)
        c.swing('feel_a.rot', (-18.0, 7.0), 15).swing('feel_b.rot', (14.0, -7.0), 15)
        c.swing('head.dx', (6.0, -3.0), 15).swing('pupil_l.dx', (3.0, -3.0), 60).swing('pupil_r.dx', (3.0, -3.0), 60)
        c.swing('stalk_l.dy', (4.0, -3.0), 15).swing('stalk_r.dy', (4.0, -3.0), 15)
    c.stagger(dict(ORDER[name], foot_l=0, foot_r=0))
    return c


SINK = (0.3, 0.45, 0.5, 1.0)              # the squash after a fall starts at the speed the body arrived with: a faster one snaps


def _go_clips():
    """one cycle of each critter's way of travelling, and where in the cycle it gains ground (from, to, in frames)"""
    h = tl.Clip(64)                              # an owl's hop: crouch, push off, open wings, touch down, squash, settle
    _keys(h, 'body.dy', [(0, 0.0), (9, 15.0), (15, -12.0, 'fall'), (29, -74.0, 'rise'), (43, 0.0, 'fall'), (52, 13.0, SINK)])
    _keys(h, 'body.sy', [(0, 1.0), (9, 0.87), (15, 1.1), (29, 1.03), (43, 1.08), (53, 0.88, SINK), (60, 1.015)])
    _keys(h, 'body.sx', [(0, 1.0), (9, 1.1), (15, 0.94), (29, 0.98), (43, 0.95), (53, 1.09, SINK), (60, 0.993)])
    _keys(h, 'belly.sy', [(0, 1.0), (9, 0.95), (29, 1.03), (44, 1.02), (54, 0.94), (60, 1.02)])
    _keys(h, 'head.dy', [(0, 0.0), (9, 8.0), (15, -5.0), (29, -3.0), (44, -1.0), (54, 9.0), (60, 2.0)])
    _keys(h, 'head.rot', [(0, 0.0), (9, 4.0), (22, -5.0), (47, 5.0), (57, -1.0)])
    for sd, n, tip in ((1.0, 'wing_l', 'tip_l'), (-1.0, 'wing_r', 'tip_r')):
        _keys(h, n + '.rot', [(0, 0.0), (9, -7.0 * sd), (17, 52.0 * sd, 'in'), (25, 78.0 * sd, 'out'), (37, 50.0 * sd), (45, 22.0 * sd), (51, -5.0 * sd), (58, 2.0 * sd)])
        _keys(h, tip + '.rot', [(0, 0.0), (9, -4.0 * sd), (19, 8.0 * sd), (27, 22.0 * sd), (41, 10.0 * sd), (49, -8.0 * sd), (57, 3.0 * sd)])
    for sd, n in ((1.0, 'foot_l'), (-1.0, 'foot_r')):
        _keys(h, n + '.dy', [(0, 0.0), (16, 0.0, 'hold'), (29, -66.0, 'rise'), (42, 0.0, 'fall')])
        _keys(h, n + '.rot', [(0, 0.0), (16, 0.0, 'hold'), (24, 26.0 * sd), (36, 12.0 * sd), (42, 0.0)])
    _keys(h, 'tail.dy', [(0, 0.0), (9, 10.0), (17, -12.0, 'fall'), (31, -74.0, 'rise'), (45, 0.0, 'fall'), (50, 9.0, 'land')])
    _keys(h, 'tail.rot', [(0, 0.0), (9, 8.0), (24, -18.0), (40, -10.0), (48, 12.0), (57, -3.0)])
    _keys(h, 'tuft_l.rot', [(0, 0.0), (9, 6.0), (24, -16.0), (40, -8.0), (49, 12.0), (57, -4.0)])
    _keys(h, 'tuft_r.rot', [(0, 0.0), (9, -6.0), (24, 16.0), (40, 8.0), (49, -12.0), (57, 4.0)])
    _keys(h, 'tuft_l.sy', [(0, 1.0), (9, 0.92), (24, 1.08), (48, 0.88), (57, 1.04)])
    _keys(h, 'tuft_r.sy', [(0, 1.0), (9, 0.92), (24, 1.08), (48, 0.88), (57, 1.04)])
    _keys(h, 'shadow.sx', [(0, 1.0), (15, 1.0, 'hold'), (29, 0.68, 'rise'), (43, 1.0, 'fall')])
    h.stagger({'head': 2, 'belly': 3, 'tip_l': 3, 'tip_r': 4, 'tuft_l': 4, 'tuft_r': 6, 'foot_r': 1})
    f = tl.Clip(80)                              # a bee's flight: a wave she banks into, everything hanging trails
    f.swing('body.dy', (-46.0, 46.0), 40).swing('body.rot', (6.0, -18.0), 40, delay=20)
    f.swing('abdomen.bend', (14.0, -14.0), 40, delay=27).swing('abdomen.rot', (5.0, -6.0), 40, delay=27)
    f.swing('head.rot', (-5.0, 7.0), 40, delay=23).swing('sting.rot', (6.0, -6.0), 40, delay=33)
    for n, a, b, d in (('leg_f', 10.0, 22.0, 26), ('leg_f2', 8.0, 20.0, 27), ('leg_m', 12.0, 26.0, 30), ('leg_m2', 10.0, 24.0, 31),
                       ('leg_h', 16.0, 32.0, 33), ('leg_h2', 14.0, 30.0, 34)):
        f.swing(n + '.rot', (a, b), 40, delay=d)
    f.swing('ant_l.rot', (10.0, 20.0), 40, delay=29).swing('ant_r.rot', (12.0, 24.0), 40, delay=31)
    w = tl.Clip(96)                              # a snail's crawl: the neck reaches, the foot stretches, the house is pulled up
    _keys(w, 'head.dx', [(0, 0.0), (30, 11.0), (64, 2.0)])
    _keys(w, 'head.bend', [(0, -3.0), (30, 9.0), (64, -1.0)])
    _keys(w, 'body.sx', [(0, 1.0), (34, 1.065), (72, 1.0)])
    _keys(w, 'body.sy', [(0, 1.0), (34, 0.965), (72, 1.0)])
    _keys(w, 'keys.breath', [(0, 0.0), (34, 1.0), (72, 0.0)])
    _keys(w, 'shell.rot', [(0, 0.0), (40, -3.5), (70, 1.5), (84, 0.0)])
    _keys(w, 'shell.dy', [(0, 0.0), (40, -4.0), (70, 1.0), (84, 0.0)])
    _keys(w, 'stalk_l.rot', [(0, 0.0), (30, 9.0), (64, -3.0), (84, 0.0)])
    _keys(w, 'stalk_r.rot', [(0, 0.0), (30, 12.0), (64, -4.0), (84, 0.0)])
    _keys(w, 'feel_a.rot', [(0, 0.0), (24, -10.0), (48, 6.0), (72, -4.0)])
    _keys(w, 'feel_b.rot', [(0, 0.0), (24, 8.0), (48, -6.0), (72, 4.0)])
    w.stagger({'stalk_l': 6, 'stalk_r': 9, 'feel_a': 3, 'feel_b': 5, 'shell': 3})
    return dict(owl=(h, 15, 43), bee=(f, 0, 80), snail=(w, 30, 78))


GO = _go_clips()


def travel(name, u, span, cycles=None):
    """a critter crossing the stage in its own way, u = 0..1 over the crossing, span = the distance: returns
    (x offset, what the travel clip adds to its pose: put it on with timeline.merge). The owl hops (a crouch, a push
    with open wings, a landing that squashes, a settle), the bee flies a wavy line and banks into it with her legs
    trailing, the snail crawls: its neck reaches out, its foot stretches after it and the house is pulled up last.
    Ground is gained only in the part of the cycle where the body really moves."""
    clip, f0, f1 = GO[name]
    n = cycles or dict(owl=5, bee=3, snail=6)[name]
    h = min(max(u, 0.0), 1.0) * n
    k = min(int(h), n - 1)
    f = (h - k) * clip.frames
    g = min(max((f - f0) / (f1 - f0), 0.0), 1.0)
    go = g if name != 'snail' else smooth(g)
    add = clip.at((k * clip.frames + f) / clip.fps)
    edge = smooth(min(u / 0.04, 1.0)) * smooth(min((1.0 - u) / 0.04, 1.0)) if name == 'bee' else 1.0
    if edge < 1.0:                                                   # the bee eases into and out of her wave
        add = {p: {q: (1.0 + (v - 1.0) * edge if q in tl.SCALES else v * edge) for q, v in d.items()} for p, d in add.items()}
    return span * (k + go) / n, add


def _once(clip, tail=14, slow=1.0):
    """a looping cycle played once, `slow` times slower: its keys as they are, then home to rest over `tail` frames"""
    n = int(round(clip.frames * slow))
    c = tl.Clip(n + tail, loop=False, fps=clip.fps)
    for chan, tr in clip.tracks.items():
        for f, v, cv in tr:
            c.key(chan, round(f * slow), v, cv)
        rest = 1.0 if chan.rsplit('.', 1)[-1] in tl.SCALES and not chan.startswith('keys.') else 0.0
        c.key(chan, 0, rest).key(chan, n + tail, rest)
    c.delays = {k: round(v * slow) for k, v in clip.delays.items()}
    return c


def _chatter(name):
    """talking with no voice track: the mouth opens and closes at an uneven pace, the head nods with it"""
    c = tl.Clip(120)
    _keys(c, 'keys.open', [(0, 0.0), (7, 0.8), (13, 0.2), (21, 0.9), (26, 0.1), (36, 0.7), (44, 0.0), (58, 0.0, 'hold'),
                           (65, 0.9), (72, 0.3), (80, 0.8), (90, 0.0), (120, 0.0, 'hold')])
    head = 'head' if name != 'snail' else 'head'
    c.swing(head + '.rot', (-2.5, 2.5), 30)
    c.swing(head + '.dy', (0.0, -3.0), 15)
    c.stagger(ORDER[name])
    return c


def repertoire(name):
    """what a critter can be told to do, by name, as a Rive character's view model (timeline.Repertoire): an action for
    each of its poses (acted and back to rest), the owl's hop in place, and the states dance, talk and asleep"""
    rest, poses = CAST[name][1], CAST[name][2]
    rep = tl.Repertoire()
    for n, p in poses.items():
        if n not in ('rest', 'sleepy'):
            rep.action(n, tl.act_clip(rest, p, ORDER[name], rest_yaw=REST_YAW[name]))
    if name == 'owl':                                                # the hop in place: seen from the front its wings open
        hop = _once(GO['owl'][0], slow=1.8)                                  # toward us, so they open less and less suddenly than
        for ch in ('wing_l.rot', 'wing_r.rot', 'tip_l.rot', 'tip_r.rot'):    # when it hops past side on
            hop.tracks[ch] = [(f, v * 0.55, 'ease' if cv in ('in', 'out') else cv) for f, v, cv in hop.tracks[ch]]
        rep.action('hop', hop)
    rep.state('dance', dance_clip(name)).state('talk', _chatter(name))
    rep.state('asleep', tl.held(rest, poses['sleepy'], rest_yaw=REST_YAW[name]))
    return rep


def acted(name, plan, t, antic=10, move=26):
    """the pose at t from a plan [(time, pose)], acted the way a change of pose is keyed in Rive's files: the face
    changes first, the body backs away a little before it goes (anticipation), arrives a touch past the pose and
    settles, and each part starts a few frames after the part it hangs on (ORDER). A pose that starts before the
    last one has settled takes over from wherever that one has got to."""
    order = ORDER[name]
    cur = plan[0][1]
    for t0, p in plan[1:]:
        f = (t - t0) * 60.0
        if f <= 0.0:
            break
        if f >= antic + move + 16:
            cur = p
            continue
        out = {}
        for part in set(cur) | set(p):
            a, b = cur.get(part), p.get(part)
            if part in ('yaw', 'gaze'):                              # a turn: the head first, the body on the way, no backing off
                rest = REST_YAW[name] if part == 'yaw' else 0.0
                k = tl.ease(ARRIVE, (f - (4 if part == 'yaw' else 0)) / (antic + move))
                a, b = rest if a is None else a, rest if b is None else b
                out[part] = a + (b - a) * k
            elif part == 'keys':
                out[part] = blend({part: a or {}}, {part: b or {}}, tl.ease('ease', f / 12.0))[part]
            elif isinstance(a if a is not None else b, dict):
                fp = f - order.get(part, 6)
                if fp <= 0.0:
                    k = 0.0
                elif fp < antic:
                    k = -0.11 * math.sin(math.pi / 2 * tl.ease('ease', fp / antic))
                else:
                    k = -0.11 + 1.11 * tl.ease(ARRIVE, (fp - antic) / move)
                out[part] = blend({part: a or {}}, {part: b or {}}, k)[part]
            else:
                out[part] = b if (f > antic and b is not None) else (a if a is not None else b)
        cur = out
    return dict(cur)


def talk(m):
    """mouth keys from the lip sync's numbers (lips.Lips.at): the mouth is a mix of three drawn shapes, open (a),
    round (oo) and wide (ee), whose shares never add up to more than one, so a mix is always a shape between drawn
    ones (an o is part round, part open). A beak only opens; a bee's and a snail's mouth take all three."""
    opn = min(max(m['open'], 0.0), 1.0)
    rnd = min(max(m.get('round', 0.0), 0.0), 1.0)
    wide = min(max((m.get('width', 1.0) - 1.0) / 0.12, 0.0), 1.0)
    return {'open': opn * (1.0 - rnd) * 1.05, 'round': rnd * min(0.7 + opn, 1.0), 'wide': wide * (1.0 - rnd) * (1.0 - opn)}


def alive_enough(name):
    """is this critter animated the way Rive's characters are? Standing still it must move at least 12 channels on
    8 parts, taking the beat at 4 or more different delays; dancing, 16 channels at 6 delays, with a squash. (Rive's
    own files: an idle moves 6 to 24 channels on 6 to 19 parts, a dance 26, at 4 to 11 different delays.)"""
    bad = []
    c = Critter(name, looks=False, blinks=False)
    m = tl.measure(c.acting, 0.0, 6.0)
    if m['channels'] < 12 or m['parts'] < 8 or len(m['stagger']) < 4:
        bad.append(f"{name}: standing still it moves {m['channels']} channels on {m['parts']} parts at {len(m['stagger'])} delays")
    d = dance_clip(name)
    m = tl.measure(d.at, 0.0, 4.0)
    if m['channels'] < 16 or len(m['stagger']) < 6 or not m['squash'] or m['squash'][0] > 0.97:
        bad.append(f"{name}: its dance moves {m['channels']} channels at {len(m['stagger'])} delays, squash {m['squash']}")
    return bad


def _outline(art, pose, name, W=None):
    """a named shape of a drawing as an area, where a pose puts it (the drawing's own units)"""
    W = art.solve(pose) if W is None else W
    return geom(art._shape(art.names[name], pose, W))


def _root(art, pose, part, W=None):
    """where a pose puts a part's pivot (the drawing's own units)"""
    import numpy as np
    W = art.solve(pose) if W is None else W
    q = apply(W[part], np.array([art._at_rest(part, pose)], float))
    return float(q[0][0]), float(q[0][1])


ROUND = 0.84         # how much of its bounding box an outline may fill and still be round (a circle 0.785, the old owl's boxes 0.89)


def drawn_right(name):
    """what the owner's eye caught in the drawings, as checks (docs/RULES.md, twentieth remark). The owl: body and
    head are round from every side, not boxes; in profile the beak stands out of the head; from every side each foot
    is under the body with its leg rooted in it, the beak keeps its size, and no eye is wider than from the front. The snail: each eye stalk is rooted well inside the head. (What is
    painted over what is checked by `layers`.)"""
    from shapely.geometry import Point
    bad = []
    art, rest, poses = CAST[name][:3]
    P = lambda p: Critter(name, lambda t: p, life=False).pose(9.0)      # noqa: E731
    if name == 'owl':
        for yaw in range(0, 360, 30):
            p = P(face('owl', rest, float(yaw)))
            W = art.solve(p)
            body = _outline(art, p, 'body', W)
            for nm, g in (('body', body), ('head', _outline(art, p, 'head', W))):
                x0, y0, x1, y1 = g.bounds
                if g.area / ((x1 - x0) * (y1 - y0)) > ROUND:
                    bad.append(f'owl facing {yaw}: its {nm} fills {g.area / ((x1 - x0) * (y1 - y0)):.2f} of its box (a box, not a round form)')
            x0, _, x1, _ = body.bounds
            limbs = art.anatomy.solve(p, W)[1]
            for lg in ('leg_l', 'leg_r'):
                hip, sole = limbs[lg].pic[0], limbs[lg].pic[-1]
                if not x0 + 0.2 * (x1 - x0) <= sole[0] <= x1 - 0.2 * (x1 - x0):
                    bad.append(f'owl facing {yaw}: the foot of {lg} is not under the body (at {sole[0]:.0f}, body {x0:.0f}..{x1:.0f})')
                if not body.contains(Point(*hip)):
                    bad.append(f'owl facing {yaw}: {lg} is not rooted in the body')
        sizes = []
        for yaw in range(-90, 91, 15):                               # one beak: as big from the side as from the front, and out of the face there
            p = P(face('owl', rest, float(yaw)))
            W = art.solve(p)
            b = art.anatomy.solve(p, W)[1]['beak']
            sizes.append(sum(geom(sh).area for sh, c, *_ in art.anatomy._ops(p, W, True, ('beak',)) if c == 'owl_beak'))
            head = _outline(art, p, 'head', W).bounds
            out = b.pic[:, 0].max() - head[2] if yaw > 0 else head[0] - b.pic[:, 0].min()
            if abs(yaw) == 90 and out < 18.0:
                bad.append(f'owl facing {yaw}: the beak stands only {out:.0f} out of the head')
            for e, sg in (('disc_l', 1.0), ('disc_r', -1.0)):
                if owl_eye(sg * yaw)[1] > 1.0:
                    bad.append(f'owl facing {yaw}: {e} is wider than from the front')
                if abs(yaw) <= 60 and owl_eye(sg * yaw)[1] < 0.15:
                    bad.append(f'owl facing {yaw}: {e} is gone too early')
        if max(sizes) > 1.35 * min(sizes):
            bad.append(f'owl: its beak grows or shrinks as it turns ({min(sizes):.0f} to {max(sizes):.0f})')
        for yaw in (60, 75, 90, 270, 285, 300):
            p = P(face('owl', rest, float(yaw)))
            W = art.solve(p)
            eye, head = _outline(art, p, 'iris_l' if yaw < 180 else 'iris_r', W), _outline(art, p, 'head', W)
            gap = head.exterior.distance(eye) if head.contains(eye) else 0.0
            if gap < 24.0:
                bad.append(f'owl facing {yaw}: its near eye is {gap:.0f} from the edge of the head (24 or more)')
    if name == 'snail':
        cases = dict(poses)
        for k in (-1.0, -0.5, 0.5, 1.0):
            cases[f'look {k}'] = look(name, rest, k)
        for yaw in range(0, 360, 30):
            cases[f'facing {yaw}'] = face(name, rest, float(yaw))
        d = dance_clip(name)
        for f in range(0, 240, 20):
            cases[f'dance frame {f}'] = tl.merge(rest, d.at(f / 60.0))
        for i in range(8):
            cases[f'crawl {i}/8'] = tl.merge(rest, travel(name, (0.4 + i / 8.0) / 6.0, 0.0)[1])
        for cn, c in cases.items():
            p = P(c)
            W = art.solve(p)
            head = _outline(art, p, 'head', W)
            for st in ('stalk_l', 'stalk_r'):
                pt = Point(*_root(art, p, st, W))
                deep = head.exterior.distance(pt) if head.contains(pt) else -head.exterior.distance(pt)
                if deep < 14.0:
                    bad.append(f'snail / {cn}: {st} is rooted {deep:.0f} inside the head (14 or more)')
    return bad


# the clip that brings what is at an animal's back to the front of the picture
BACK = dict(bee='ab_front', snail='sh_front')


def every_side(name):
    """does it have a front, a back and everything between? From every 15 degrees it is a body and never a sliver (the
    turned drawings were once squeezed to nothing on the way round); both eyes are seen from the front and none from
    behind; what is behind it from the front (a bee's abdomen, a snail's house) is in front from behind, and comes there
    little by little; from the side the far eye may go, the near one never does."""
    bad = []
    art, rest = CAST[name][:2]
    for yaw in range(0, 361, 15):
        p = Critter(name, lambda t, y=yaw: face(name, rest, float(y)), life=False).pose(9.0)
        W = art.solve(p)
        box = [b for b in (_box_of(art, p, n, W) for n in dict(owl=('body', 'head'), bee=('thorax', 'head', 'abdomen'), snail=('foot', 'head', 'shell'))[name]) if b]
        w = max(b[2] for b in box) - min(b[0] for b in box)
        h = max(b[3] for b in box) - min(b[1] for b in box)
        if w < 0.45 * h:
            bad.append(f'{name} facing {yaw}: only {w:.0f} wide for its {h:.0f} of height (a sliver, not a body)')
        eyes = dict(owl=('disc_l', 'disc_r'), bee=('eye_l', 'eye_r'), snail=('wl0', 'wr0'))[name]
        lit = [_seen_area(art, p, e, W) for e in eyes]
        if yaw % 360 == 0 and min(lit) < 400:
            bad.append(f'{name} facing us: an eye is missing')
        if yaw == 180 and max(lit) > 30:
            bad.append(f'{name} from behind: an eye is seen ({max(lit):.0f})')
        if 30 <= yaw <= 100 and lit[0] < 400:
            bad.append(f'{name} facing {yaw}: the near eye is gone')
        if 260 <= yaw <= 330 and lit[1] < 400:
            bad.append(f'{name} facing {yaw}: the near eye is gone')
        if name in BACK:
            front = art._shape(art.names[BACK[name]], p, W)
            whole = front is not None and float(abs(front.pts).max()) >= 2999.0 and len(front.pts) <= 5
            if yaw % 360 <= 90 or yaw >= 270:
                if front is not None:
                    bad.append(f'{name} facing {yaw}: what is behind it is painted in front')
            elif yaw == 180 and not whole:
                bad.append(f'{name} from behind: what is at its back is not all in front')
    return bad


def _box_of(art, pose, name, W):
    """the bounds of a named shape where a pose puts it, or None when it is not there"""
    s = art._shape(art.names[name], pose, W)
    return None if s is None else (*s.pts.min(axis=0), *s.pts.max(axis=0))


def _seen_area(art, pose, name, W):
    """how much of a named shape there is where a pose puts it"""
    s = art._shape(art.names[name], pose, W)
    return 0.0 if s is None else geom(s).area


def pieces(art, pose, pal):
    """how many separate pieces the mascot is painted as in this pose (its ground shadow left out): 1 when nothing
    has come off it"""
    import cairo
    import numpy as np
    from motionkit import rig
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 420, 420)
    c = cairo.Context(s)
    bg = (0.0, 1.0, 0.0, 1.0)                                       # a ground no mascot is painted in
    c.set_source_rgb(*bg[:3])
    c.paint()
    art.draw(rig.CairoCanvas(c, dict(pal, shadow=bg)), pose, 210, 330, 0.5)
    px = np.frombuffer(s.get_data(), np.uint8).reshape(420, 420, 4)[:, :, :3].astype(int)
    mask = np.abs(px - px[0, 0]).sum(axis=2) > 24
    parent, size, prev = [], [], []                                 # runs of painted pixels per row, joined to the row above

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for row in mask:
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
        cur = []
        for x0, x1 in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            k = len(parent)
            parent.append(k)
            size.append(int(x1 - x0))
            for q0, q1, j in prev:
                if q0 < x1 and x0 < q1:
                    a, b = find(j), find(k)
                    if a != b:
                        parent[b] = a
                        size[a] += size[b]
            cur.append((x0, x1, k))
        prev = cur
    return sum(1 for i in range(len(parent)) if find(i) == i and size[i] > 12)


def layers(name, pal):
    """is what is painted really what is nearest? Every limb that has a place in space (legs, toes, tail, beak, wings) is painted in a colour of
    its own and compared, point by point, with what is nearest there: from every side, in every pose, dancing and on
    the move. A leg over the belly it is behind is found here, whatever the animal"""
    art, rest, poses = CAST[name][:3]
    if not hasattr(art, 'anatomy'):
        return []
    over = dict(owl=('wing_l', 'wing_r', 'tip_l', 'tip_r'), bee=('ant_l', 'ant_r'))[name]                       # drawn over the limbs, not limbs themselves
    wings = [[n for n in art.anatomy.limbs if n.startswith('wing_')]]
    cases = dict({f'facing {y}': face(name, rest, float(y)) for y in range(0, 360, 20)}, **poses)
    d = dance_clip(name)
    for f in (0, 15, 37, 60, 97, 187):
        cases[f'dance frame {f}'] = tl.merge(rest, d.at(f / 60.0))
    for i in range(5):
        cases[f'travel {i}/5 of a cycle'] = face(name, tl.merge(rest, travel(name, (0.4 + i / 5.0) / dict(owl=5, bee=3)[name], 0.0)[1]), 40.0 + 60.0 * i)
    bad = []
    for cn, c in cases.items():
        p = Critter(name, lambda t, c=c: c, life=False).pose(9.0)
        p['hide'] = over
        for limb, (on, lost) in wrong_layers(art.anatomy, p, (-300, -640, 300, 40), palette=pal, as_one=[w for w in wings if w]).items():
            if max(on, lost) > 120.0:                                # a spot 11 units across, on an animal 500 high
                bad.append(f'{name} / {cn}: {limb} is painted over what is nearer ({on:.0f}) or hidden though it is the nearest ({lost:.0f})')
    return bad


def check_one(name, pal):
    """the check of one critter (see `check`)"""
    bad = []
    art, rest, poses = CAST[name][:3]
    cases = dict(poses)
    for k in (-1.0, -0.5, 0.5, 1.0):
        cases[f'look {k}'] = look(name, rest, k)
    d = dance_clip(name)
    for f in (0, 8, 15, 22, 30, 45, 52, 67, 98, 120, 150, 187, 200, 231):
        cases[f'dance frame {f}'] = look(name, tl.merge(rest, d.at(f / 60.0)), 0.7 * math.sin(f))
    for yw in range(0, 360, 30):
        cases[f'face {yw}'] = face(name, rest, float(yw), 30.0 * math.sin(yw))
    for i in range(16):
        u = (0.4 + i / 16.0) / dict(owl=5, bee=3, snail=6)[name]
        cases[f'travel {i}/16 of a cycle'] = look(name, tl.merge(rest, travel(name, u, 0.0)[1]), 0.6)
    order = [k for k in poses if k != 'rest']
    plan = [(0.0, rest)] + [(1.0 + j, poses[k]) for j, k in enumerate(order)]
    for j in range(len(order)):
        for dt in (0.12, 0.3, 0.5):
            cases[f'on the way to {order[j]} +{dt}'] = acted(name, plan, 1.0 + j + dt)
    for cn, p in cases.items():
        n = pieces(art, Critter(name, lambda t, p=p: p, life=False).pose(9.0), pal)
        if n != 1:
            bad.append(f'{name} / {cn}: painted as {n} pieces')
    living = Critter(name, seed=5)
    for t in (0.4, 1.3, 2.2, 3.1, 4.3, 5.2, 6.4, 7.5, 8.8, 10.1):
        n = pieces(art, living.pose(t), pal)
        if n != 1:
            bad.append(f'{name} / standing at {t} s: painted as {n} pieces')
    bad += alive_enough(name)
    bad += drawn_right(name)
    bad += every_side(name)
    return bad


def check(pal):
    """every critter is one piece in every pose, look, dance frame, hop, flight and crawl frame, while it stands and
    looks around, and half way between two poses; it is animated the way Rive's characters are (`alive_enough`); a
    snail's house is painted before its skin; every action and state of its repertoire is clean; a bee's mouth stays between its eyes through the turn; and each is
    drawn right (`drawn_right`), has a front, a back and all its sides (`every_side`), and paints what is nearest (`layers`)"""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(min(2 * len(CAST), os.cpu_count() or 1)) as pool:
        jobs = [pool.submit(fn, name, pal) for fn in (check_one, layers) for name in CAST]
        bad = [b for j in jobs for b in j.result()]
    kinds = [(it['kind'], it.get('part')) for it in SNAIL.items]
    if kinds.index(('skin', None)) < kinds.index(('shape', 'shell')):
        bad.append('snail: the house is painted after the animal')
    for deg in range(-50, 51, 10):                                   # while both eyes are in sight the mouth is between them
        p = bee.resolve({'yaw': 0.0, 'gaze': float(deg)})
        xs = [x + p[n]['dx'] for n, x in (('eye_l', -41.0), ('mouth', 0.0), ('eye_r', 41.0))]
        if not xs[0] < xs[1] < xs[2]:
            bad.append(f'bee: mouth out of line with the eyes at {deg}')
    for name in CAST:                                                # what it can be told to do starts and ends at rest, and never pops
        bad += [f'{name}: {b}' for b in repertoire(name).check()]
    return bad


# soft shading, as Rive's feathered characters are lit: each drawing's own shades get a soft edge, and the whole body
# (and the owl's head, painted again over its chest) is rounded by a soft shade underneath and a soft light on top
SOFT = dict(owl=(('owl_f_shade', 'owl_disc_shade'), 14.0, 'owl_f_shade', 'owl_f_light', [('head', 'head_over')]),
            bee=(('bee_f_shade', 'bee_f_light'), 14.0, 'bee_f_shade', 'bee_f_light', []),
            snail=(('snail_skin_shade', 'snail_skin_light'), 14.0, 'snail_skin_shade', 'snail_skin_light', []))


def soft_look(art, name):
    """give a critter's drawing its soft shading (SOFT): soft-edged shades and a lit, rounded body"""
    cols, by, shade, light, more = SOFT[name]
    art.soften(set(cols), by)
    art.form(shade, a=0.6, toward=(0.35, 1.0), depth=60, feather=70)
    art.form(light, a=0.5, toward=(-0.4, -1.0), depth=45, feather=60)
    for of, after in more:
        art.form(shade, a=0.6, toward=(0.35, 1.0), depth=50, feather=60, of=of, after=after)
        art.form(light, a=0.5, toward=(-0.4, -1.0), depth=40, feather=55, of=of, after=after)
    return art


OWL, BEE, SNAIL = soft_look(owl(), 'owl'), soft_look(bee.bee(), 'bee'), soft_look(snail.snail(), 'snail')
CAST = dict(owl=(OWL, OWL_REST, OWL_POSES, OWL_FOLLOW, None), bee=(BEE, BEE_REST, BEE_POSES, BEE_FOLLOW, bee.alive),
            snail=(SNAIL, SNAIL_REST, SNAIL_POSES, SNAIL_FOLLOW, None))
RESOLVE = dict(owl=owl_resolve, bee=bee.resolve, snail=snail.resolve)


def main():
    """the review sheets: each critter whole, in its poses and from every direction (--check: only the checks)"""
    import argparse
    import cairo
    from motionkit import rig
    from lab_util import palette
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument('out', nargs='?', default='out/critters', help='where the sheets go: <out>-<name>.png and so on')
    ap.add_argument('--check', action='store_true', help='run the checks and draw nothing')
    a = ap.parse_args()
    out = a.out
    pal = palette()
    bad = check(pal)
    print('\n'.join(bad) if bad else 'critters: every pose, look, dance, travel and idle frame is one piece, each one is alive enough, '
          'and each is drawn right (round, beak out, feet under, stalks rooted, layers in order) from every side')
    if a.check:
        sys.exit(1 if bad else 0)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    for name, (art, rest, poses, follow, alive) in CAST.items():
        names = list(poses)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 420 * len(names), 440)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        cv = rig.CairoCanvas(c, pal)
        for i, n in enumerate(names):
            Critter(name, lambda t, n=n: poses[n], life=False).draw(cv, 9.0, 200 + 420 * i, 410, 0.6)
            cv.text(n, 16 + 420 * i, 30, 20, 'muted', 'l')
        s.write_to_png(f'{out}-{name}-poses.png')
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 760, 760)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        Critter(name, lambda t: rest, life=False).draw(rig.CairoCanvas(c, pal), 9.0, 380, 720, 1.15)
        s.write_to_png(f'{out}-{name}.png')
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 380 * 4, 400 * 3)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        cv = rig.CairoCanvas(c, pal)
        for i in range(12):
            p = face(name, rest, 30.0 * i, 0.0)
            Critter(name, lambda t, p=p: p, life=False).draw(cv, 9.0, 190 + 380 * (i % 4), 380 + 400 * (i // 4), 0.55)
            cv.text(f'{30 * i} degrees', 14 + 380 * (i % 4), 28 + 400 * (i // 4), 18, 'muted', 'l')
        s.write_to_png(f'{out}-{name}-directions.png')
        print(name, art.count())
    if bad:
        sys.exit(1)


if __name__ == '__main__':
    main()
