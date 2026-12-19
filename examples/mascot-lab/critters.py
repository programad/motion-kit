"""Critters: mascots drawn one by one, each with its own anatomy (no shared face kit).

An owl's face is its facial disc, two huge eyes with a coloured iris and a hooked beak: no eyebrows, no lips. Its
ear tufts do what brows do on a person, its beak opens to talk, its wings are its arms. Every shape is placed by
hand with `drawn.pen`, in one view, as in a Rive file (the owl also has a side drawing of what a turn changes, as
keys); only the tools underneath are shared (parts, keys, the one skin, the bend, followers). Origin: the middle of the feet on the ground, y up is negative.

    python examples/mascot-lab/critters.py out/critters        # the review sheets
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit.drawn import Art, pen, oval, flip, blend, geom  # noqa: E402
from motionkit.rig import smooth, Follow, apply  # noqa: E402
from motionkit import timeline as tl  # noqa: E402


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
def owl():
    """the owl's drawing: one neckless body, a heart-shaped facial disc, iris eyes, a hooked beak, layered wings.
    Drawn from the front, with a second drawing of what changes from the side (the outline of body and head, the
    beak, the toes) as keys that `face` turns up"""
    F, FS, FL = 'owl_f', 'owl_f_shade', 'owl_f_light'
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('tail', 'root', pivot=(70, -60))
    a.part('tail_b', 'root', pivot=(0, -96))
    a.part('foot_l', 'root', pivot=(-62, -26))
    a.part('foot_r', 'root', pivot=(64, -26))
    a.part('toes_l', 'foot_l', pivot=(-62, -36))
    a.part('toes_r', 'foot_r', pivot=(64, -36))
    a.part('toes_r2', 'foot_r', pivot=(64, -36))                 # the same toes again, painted over the left foot: `face` shows one
    a.part('body', 'root', pivot=(0, -24))
    a.part('belly', 'body', pivot=(0, -140))
    a.part('back', 'body', pivot=(0, -150))
    a.part('wing_l', 'body', pivot=(-134, -266))
    a.part('wing_r', 'body', pivot=(134, -266))
    a.part('tip_l', 'wing_l', pivot=(-142, -160))
    a.part('tip_r', 'wing_r', pivot=(142, -160))
    a.part('head', 'body', pivot=(0, -270))
    a.part('tuft_l', 'head', pivot=(-118, -496))
    a.part('tuft_r', 'head', pivot=(118, -500))
    a.part('face', 'head', pivot=(0, -380))
    a.part('disc_l', 'face', pivot=(-74, -386))
    a.part('disc_r', 'face', pivot=(74, -386))
    a.part('eye_l', 'disc_l', pivot=(-72, -392))
    a.part('eye_r', 'disc_r', pivot=(72, -392))
    a.part('pupil_l', 'eye_l', pivot=(-72, -392))
    a.part('pupil_r', 'eye_r', pivot=(72, -392))
    a.part('beak', 'face', pivot=(0, -356))
    a.part('jaw', 'beak', pivot=(0, -340))
    a.bend('body', (0, -24), (0, -270))

    a.add('shadow', oval(0, 2, 150, 14), 'shadow', a=0.16)

    # ---- tail: a fan of three feathers behind the body, seen past its right side
    for i, r in enumerate((-78, -62, -46)):
        a.add('tail', _feather(70, -70, 46, 118, r), 'owl_wing_tip' if i != 1 else 'owl_wing')
    for r in (-78, -62, -46):
        c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
        a.add('tail', pen([(70 - 20 * s, -70 + 20 * c, 0), (70 - 104 * s, -70 + 104 * c, 0)], closed=False), FS, stroke=2.5, a=0.7)

    for nm, cx in (('foot_l', -62), ('foot_r', 64)):                 # legs: behind the body, so a lifted body still stands on them
        a.add(nm, pen([(cx - 11, -96, 6), (cx + 11, -96, 6), (cx + 9, -16, 6), (cx - 9, -16, 6)]), 'owl_foot', name='leg' + nm[-2:])
        a.add(nm, pen([(cx - 11, -96, 6), (cx - 2, -96, 3), (cx - 3, -16, 3), (cx - 9, -16, 6)]), 'owl_beak_dark', a=0.45)

    a.skin(F, 20)

    # ---- body and head: one mass (an owl has no neck to see), tufts on the head's corners. Each outline is a cage
    # with no straight side; its side keys are the same owl seen in profile
    a.add('body', _cage(OWL_FRONT_BODY), F, name='body', skin='only',
          keys={'breath': _cage(_grown(OWL_FRONT_BODY, 1.025, 1.012, -24)), 'puff': _cage(_grown(OWL_FRONT_BODY, 1.1, 1.02, -24)),
                'bside_r': _cage(OWL_SIDE_BODY), 'bside_l': _cage(_left(OWL_FRONT_BODY, OWL_SIDE_BODY))})
    tl_a, tr_a = [(-150, -482, 10), (-180, -580, 7), (-70, -520, 14)], [(150, -486, 10), (174, -588, 7), (66, -524, 14)]
    tl_b, tr_b = [(-140, -498, 5), (-168, -562, 4), (-96, -518, 7)], [(140, -502, 5), (164, -570, 4), (92, -522, 7)]
    # a tuft seen from the other side leans the other way: its 'turn' key is its mirror image, and half of it stands upright
    a.add('tuft_l', pen(tl_a), F, skin='only',
          keys={'flat': pen([(-150, -482, 10), (-208, -534, 7), (-70, -520, 14)]), 'tuft_l_turn': _other_side(tl_a, -118)})
    a.add('tuft_r', pen(tr_a), F, skin='only',
          keys={'flat': pen([(150, -486, 10), (206, -540, 7), (66, -524, 14)]), 'tuft_r_turn': _other_side(tr_a, 118)})
    a.add('head', _cage(OWL_FRONT_HEAD), F, name='head', skin='only',
          keys={'hside_r': _cage(OWL_SIDE_HEAD), 'hside_l': _cage(_left(OWL_FRONT_HEAD, OWL_SIDE_HEAD))})
    a.add('tuft_l', pen(tl_b), 'owl_wing', a=0.9,
          keys={'flat': pen([(-140, -498, 5), (-192, -530, 4), (-96, -518, 7)]), 'tuft_l_turn': _other_side(tl_b, -118)})
    a.add('tuft_r', pen(tr_b), 'owl_wing', a=0.9,
          keys={'flat': pen([(140, -502, 5), (190, -536, 4), (92, -522, 7)]), 'tuft_r_turn': _other_side(tr_b, 118)})

    # ---- body: shade under the head, a pale front, rows of small feather marks, ruffles on the flanks
    a.add('body', pen([(-180, -330, 0), (180, -330, 0), (180, -240, 0), (0, -214, None), (-180, -240, 0)]), FS, clip='body', a=0.55)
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
                  FS, stroke=4, clip='body')

    # ---- feet: three toes each with a dark claw, under a ruff of leg feathers. From the front the toes fan toward
    # us; their side keys lay them along the ground, two pointing where the owl faces and one back
    def toe(part, cx, tx, right, left):
        def one(t, flat):
            if not flat:
                return (oval(cx + t, -4, 9, 5, 0), pen([(cx + t * 0.3 - 9, -30, 8), (cx + t * 0.3 + 9, -30, 8), (cx + t + 10, -6, 9), (cx + t - 10, -6, 9)]),
                        pen([(cx + t - 6, -14, 0), (cx + t + 6, -14, 0)], closed=False))
            t, ty = t
            s = 1.0 if t > 0 else -1.0
            lo = [(cx + t + 11, ty - 6 if s > 0 else ty + 3, 7), (cx + t - 11, ty + 3 if s > 0 else ty - 6, 7)]
            return (oval(cx + t + 9 * s, ty - 1, 10, 5, 0), pen([(cx - 9, -30, 8), (cx + 9, -30, 8)] + lo),
                    pen([(cx - 1, -30, 0), (cx + 1, -30, 0)], closed=False))        # the knuckle line is tucked under the thigh
        for sh, r_, l_, col, kw in zip(one(tx, False), one(right, True), one(left, True), ('owl_claw', 'owl_foot', 'owl_beak_dark'),
                                      ({}, {}, dict(stroke=2.5, a=0.8))):
            a.add(part, sh, col, keys={'feet_r': r_, 'feet_l': l_}, **kw)
    for part, cx in (('toes_r', 64), ('toes_l', -62), ('toes_r2', 64)):
        # seen from the side: the toe that pointed at us lies a little lower (nearer), one runs ahead, one points back
        for tx, right, left in ((-24, (-30, -5), (-54, -7)), (24, (54, -7), (30, -5)), (0, (36, 0), (-36, 0))):
            toe(part, cx, tx, right, left)
    for nm, cx in (('foot_l', -62), ('foot_r', 64)):                 # the feathers of the thigh, over the top of the foot
        a.add(nm, pen([(cx - 21, -50, 8), (cx + 21, -50, 8), (cx + 15, -31, 9), (cx, -22, 6), (cx - 15, -31, 9)]), F)

    # ---- head: a lighter crown with speckles, the facial disc (a heart: two round fields that meet in a point)
    a.add('head', pen([(-120, -540, 40), (120, -540, 40), (70, -470, 30), (0, -452, 0), (-70, -470, 30)]), FL, clip='head', a=0.45)
    for dx, dy in ((-52, -500), (-20, -510), (16, -506), (50, -498), (-34, -486), (0, -492), (34, -484)):
        a.add('head', oval(dx, dy, 6, 4.5, 10), 'owl_disc', clip='head', a=0.75)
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

    # ---- beak: the dark inside, a lower half that drops to talk, the hooked upper half over it. From the front it
    # is a short hook between the eyes; its side keys are the beak in profile, standing out of the face
    up = [(-27, -376, 11), (27, -376, 11), (9, -334, 6), (0, -318, 4), (-9, -334, 6)]
    up_side = [(-24, -386, 8), (44, -386, None), (60, -342, 14), (46, -306, 2), (-20, -342, 6)]
    cast = lambda vs: [(x + 5, y + 10, r) for x, y, r in vs]       # noqa: E731  the beak's shadow on the face: it stands off it
    a.add('beak', pen(cast(up)), 'owl_rim', clip='head', a=0.2, keys=_sides('beak', cast(up), cast(up_side), about=5.0))
    gape = [(-19, -354, 5), (19, -354, 5), (10, -332, 6), (0, -322, 4), (-10, -332, 6)]
    a.add('jaw', pen(gape), 'mouth', name='gape',
          keys=dict(_sides('beak', gape, [(-16, -354, 5), (24, -352, 5), (32, -342, 6), (22, -334, 4), (-16, -346, 6)]),
                    open=pen([(-24, -354, 5), (24, -354, 5), (16, -310, 8), (0, -286, 6), (-16, -310, 8)])))
    a.add('jaw', oval(0, -318, 9, 7), 'tongue', clip='gape',
          keys={'open': oval(0, -304, 9, 9), 'beak_r': oval(16, -326, 9, 5), 'beak_l': oval(-16, -326, 9, 5)})
    low = [(-13, -338, 4), (0, -334, None), (13, -338, 4), (0, -320, 5)]
    a.add('jaw', pen(low), 'owl_beak_dark',
          keys=dict(_sides('beak', low, [(-18, -340, 4), (10, -336, None), (34, -327, 4), (4, -320, 5)]),
                    open=pen([(-19, -314, 4), (0, -304, None), (19, -314, 4), (0, -282, 6)])))
    a.add('beak', pen(up), 'owl_beak', name='beak', keys=_sides('beak', up, up_side))
    dark = [(-32, -350, 0), (0, -340, None), (32, -350, 0), (32, -312, 0), (-32, -312, 0)]
    a.add('beak', pen(dark), 'owl_beak_dark', clip='beak', a=0.6,
          keys=_sides('beak', dark, [(-32, -342, 0), (22, -330, None), (80, -322, 0), (80, -296, 0), (-32, -300, 0)]))
    a.add('beak', oval(-8, -366, 8, 3.6, -14), 'paper', clip='beak', a=0.55,
          keys={'beak_r': oval(20, -372, 13, 3.6, 12), 'beak_l': oval(-20, -372, 13, 3.6, -12)})
    a.add('beak', oval(-8, -352, 2.4, 1.8), 'owl_beak_dark', keys={'beak_r': oval(18, -358, 2.8, 2.0), 'beak_l': oval(-30, -358, 0.1, 0.1)})
    a.add('beak', oval(8, -352, 2.4, 1.8), 'owl_beak_dark', keys={'beak_r': oval(30, -358, 0.1, 0.1), 'beak_l': oval(-18, -358, 2.8, 2.0)})

    # ---- what is seen from behind has no size at all until a key grows it; `face` turns the keys up as the owl's back
    # comes round to us: rows of feathers lapping down the back like tiles, and the tail as a fan over the low back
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
    for i, r in enumerate((-24, 24, 0)):
        none, key = grown(_feather(0, -100, 46, 112, r))
        a.add('tail_b', none, 'owl_wing_tip' if i != 2 else 'owl_wing', keys=key)
    for r in (-24, 0, 24):
        c, s = math.cos(math.radians(r)), math.sin(math.radians(r))
        none, key = grown(pen([(-20 * s - 1.3 * c, -100 + 20 * c - 1.3 * s, 0), (-20 * s + 1.3 * c, -100 + 20 * c + 1.3 * s, 0),
                               (-98 * s + 1.3 * c, -100 + 98 * c + 1.3 * s, 0), (-98 * s - 1.3 * c, -100 + 98 * c - 1.3 * s, 0)]))
        a.add('tail_b', none, FS, a=0.7, keys=key)

    # ---- wings: layered feathers folded on the flanks; the whole wing lifts at the shoulder, the tip trails
    for sg, w, tp in ((-1, 'wing_l', 'tip_l'), (1, 'wing_r', 'tip_r')):
        m = (lambda s: s) if sg < 0 else flip
        for i, (x, y, wd, h, r) in enumerate(((-160, -170, 42, 92, 10), (-142, -176, 42, 102, 4), (-124, -180, 40, 94, -4))):
            a.add(tp, m(_feather(x, y, wd, h, r)), 'owl_wing_tip')
        a.add(w, m(pen([(-170, -288, 44), (-108, -280, 30), (-100, -150, 30), (-182, -138, 30)])), 'owl_wing', name=w)
        for i, (x, y, wd, h, r) in enumerate(((-164, -214, 34, 70, 10), (-140, -220, 34, 74, 2), (-116, -214, 32, 66, -8))):
            a.add(w, m(_feather(x, y, wd, h, r)), F)
            a.add(w, m(pen([(x, y + 14, 0), (x, y + h - 14, 0)], closed=False)), 'owl_wing', stroke=2.5, a=0.7)
        for i, (x, y, wd, h, r) in enumerate(((-156, -266, 30, 52, 8), (-130, -268, 30, 54, 0))):
            a.add(w, m(_feather(x, y, wd, h, r)), FL, a=0.9)
        a.add(w, m(pen([(-170, -288, 44), (-108, -280, 30), (-116, -252, 20), (-166, -256, 20)])), FL, clip=w, a=0.35)
    return a


OWL_REST = {'head': dict(rot=3), 'tuft_r': dict(rot=4)}
OWL_POSES = {
    'rest': OWL_REST,
    'glad': blend(OWL_REST, {'body': dict(bend=-5, rot=-2), 'head': dict(rot=9, dy=-6), 'keys': {'glad': 1.0, 'open': 0.5, 'wide': 0.4},
                             'tuft_l': dict(rot=-12), 'tuft_r': dict(rot=12), 'wing_l': dict(rot=16), 'wing_r': dict(rot=-16),
                             'tail': dict(rot=10)}, 1.0),
    'wave': blend(OWL_REST, {'body': dict(bend=8, rot=3), 'head': dict(rot=-12), 'wing_r': dict(rot=-128), 'tip_r': dict(rot=-18),
                             'keys': {'open': 0.7, 'glad': 0.5}, 'pupil_l': dict(dx=10, dy=-4), 'pupil_r': dict(dx=10, dy=-4),
                             'tuft_l': dict(rot=-8), 'tuft_r': dict(rot=10)}, 1.0),
    'hoot': blend(OWL_REST, {'body': dict(bend=-10, rot=-3, sy=1.04), 'head': dict(rot=-8, dy=-8), 'keys': {'open': 1.0, 'blink': 1.0, 'puff': 0.8},
                             'wing_l': dict(rot=38), 'wing_r': dict(rot=-38), 'tip_l': dict(rot=14), 'tip_r': dict(rot=-14),
                             'tuft_l': dict(rot=-16), 'tuft_r': dict(rot=16), 'tail': dict(rot=18)}, 1.0),
    'startled': blend(OWL_REST, {'body': dict(sy=1.07, sx=0.95, dy=-10), 'head': dict(dy=-14), 'keys': {'narrow': 1.0, 'puff': 1.0, 'open': 0.3},
                                 'wing_l': dict(rot=64), 'wing_r': dict(rot=-64), 'tip_l': dict(rot=20), 'tip_r': dict(rot=-20),
                                 'tuft_l': dict(rot=-24, dy=-6), 'tuft_r': dict(rot=24, dy=-6), 'eye_l': dict(sx=1.08, sy=1.08),
                                 'eye_r': dict(sx=1.08, sy=1.08)}, 1.0),
    'stern': blend(OWL_REST, {'body': dict(bend=4, sy=0.97), 'head': dict(rot=-4, dy=6), 'keys': {'stern': 1.0, 'flat': 0.7},
                              'pupil_l': dict(dx=6, dy=4), 'pupil_r': dict(dx=6, dy=4)}, 1.0),
    'tilt': blend(OWL_REST, {'head': dict(rot=-34, dx=-6), 'body': dict(bend=6), 'keys': {'wide': 1.0, 'flat': -0.2},
                             'tuft_l': dict(rot=10), 'tuft_r': dict(rot=-6), 'foot_l': dict(dy=-18, rot=18)}, 1.0),
    'sleepy': blend(OWL_REST, {'body': dict(sy=0.96, sx=1.03), 'head': dict(rot=8, dy=10), 'keys': {'sleepy': 1.0, 'flat': 1.0, 'puff': 0.5}}, 1.0),
}
OWL_FOLLOW = (('tuft_l', 1.0, 5.0), ('tuft_r', 1.0, 5.4), ('tip_l', 0.8, 3.4), ('tip_r', 0.8, 3.6), ('tail', 0.6, 2.8))


# ------------------------------------------------------------------------------------------------ the bee
def _rot(shape, cx, cy, deg):
    """the same outline turned about a point"""
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    p = shape.pts.copy()
    x, y = p[:, 0] - cx, p[:, 1] - cy
    p[:, 0], p[:, 1] = cx + x * c - y * s, cy + x * s + y * c
    return shape.with_pts(p)


def bee():
    """the bee's drawing, in the air and seen three-quarter: a striped abdomen, a fuzzy thorax, a head that is
    mostly two dark glossy eyes, elbowed feelers, four clear wings, six thin legs"""
    F, FS, FL = 'bee_f', 'bee_f_shade', 'bee_f_light'
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('body', 'root', pivot=(20, -280))                     # the thorax: the whole bee hangs from it
    a.part('abdomen', 'body', pivot=(-20, -262))
    a.part('sting', 'abdomen', pivot=(-176, -206))
    a.bend('abdomen', (-10, -266), (-176, -206))
    for n, px in (('wing_a', 6), ('wing_b', -6), ('wing_c', 30), ('wing_d', 20)):
        a.part(n, 'body', pivot=(px, -346))
    for n, px, py in (('leg_h', -30, -222), ('leg_m', 16, -214), ('leg_f', 62, -226), ('leg_h2', -44, -226), ('leg_m2', 0, -220),
                      ('leg_f2', 84, -236)):
        a.part(n, 'body', pivot=(px, py))
    a.part('head', 'body', pivot=(86, -300))
    a.part('ant_l', 'head', pivot=(112, -398))
    a.part('ant_r', 'head', pivot=(160, -392))
    a.part('eye_l', 'head', pivot=(104, -326))
    a.part('eye_r', 'head', pivot=(186, -322))
    a.part('glint_l', 'eye_l', pivot=(104, -326))
    a.part('glint_r', 'eye_r', pivot=(186, -322))
    a.part('mouth', 'head', pivot=(158, -274))

    a.add('shadow', oval(0, 2, 96, 10), 'shadow', a=0.13)

    # ---- far wings and far legs, behind everything
    def wing(n, L, wd, rot, al):
        w = pen([(n[0] - 10, n[1], 8), (n[0] + 10, n[1], 8), (n[0] + wd, n[1] - L * 0.62, wd * 0.9), (n[0], n[1] - L, wd * 0.7),
                 (n[0] - wd, n[1] - L * 0.62, wd * 0.9)])
        return _rot(w, n[0], n[1], rot), al
    for nm, base, L, wd, rot, al in (('wing_c', (30, -346), 150, 46, -34, 0.55), ('wing_d', (20, -346), 104, 36, -74, 0.5)):
        sh, al = wing(base, L, wd, rot, al)
        a.add(nm, sh, 'bee_wing', a=al)

    def leg(nm, x, y, k1, k2, col='bee_leg'):
        a.add(nm, pen([(x, y, 0), (x + k1[0], y + k1[1], 7), (x + k1[0] + k2[0], y + k1[1] + k2[1], 0)], closed=False), col, stroke=7)
        a.add(nm, oval(x + k1[0] + k2[0], y + k1[1] + k2[1], 6, 6), col)
    leg('leg_h2', -44, -226, (-22, 40), (-16, 30), 'bee_leg_far')    # the far legs are paler, never see-through
    leg('leg_m2', 0, -220, (-6, 44), (10, 30), 'bee_leg_far')
    leg('leg_f2', 84, -236, (26, 30), (8, 30), 'bee_leg_far')

    a.skin(F, 14)

    # ---- abdomen: a fat drop that curls, made of plates: dark bands with a furry front edge, a crease behind each,
    #      a pale underside, a gloss along the top and a pointed tip with the sting
    T = lambda sh: _rot(sh, -20, -262, -20)                        # noqa: E731  (drawn level, then hung at its angle)
    ab = T(pen([(-196, -258, 26), (-150, -326, 70), (-40, -356, 80), (34, -262, 84), (-40, -172, 80), (-150, -196, 70)]))
    ab2 = T(pen([(-200, -258, 26), (-152, -330, 72), (-40, -360, 82), (36, -262, 86), (-40, -168, 82), (-152, -192, 72)]))
    a.add('sting', T(pen([(-176, -268, 3), (-232, -258, 0), (-176, -248, 3)])), 'bee_leg')
    a.add('abdomen', ab, F, name='abdomen', skin='only', keys={'breath': ab2})
    a.add('abdomen', T(pen([(-210, -262, 0), (-20, -226, None), (60, -262, 0), (60, -150, 0), (-210, -150, 0)])), 'bee_fluff', clip='abdomen', a=0.55)
    for k, (x0, x1) in enumerate(((-176, -146), (-124, -88), (-64, -22))):
        bow = 12 + 4 * k                                             # each plate wraps the body: its edges bow toward the tip
        a.add('abdomen', T(pen([(x0, -380, 0), (x1, -380, 0), (x1 - bow, -262, None), (x1, -144, 0), (x0, -144, 0), (x0 - bow, -262, None)])),
              'bee_band', clip='abdomen')
        a.add('abdomen', T(pen([(x0 + 10, -380, 0), (x0 + 22, -380, 0), (x0 + 22 - bow, -262, None), (x0 + 22, -144, 0), (x0 + 10, -144, 0),
                                (x0 + 10 - bow, -262, None)])), 'bee_band_light', clip='abdomen', a=0.5)
        for j in range(7):                                           # fur where the yellow plate laps over the dark one
            y = -350 + j * 30
            xx = x1 - bow * (1 - ((y + 262) / 110.0) ** 2)
            a.add('abdomen', oval(*T(oval(xx + 3, y, 1, 1)).pts.mean(axis=0), 9, 12, -20), F, clip='abdomen')
        a.add('abdomen', T(pen([(x1 + 16, -350, 0), (x1 + 16 - bow, -262, None), (x1 + 16, -174, 0)], closed=False)), FS, stroke=3,
              clip='abdomen', a=0.7)
    # the shade of the underside is a dark veil, so yellow plates and dark plates both go darker under it (a yellow
    # veil made the dark plates look see-through)
    a.add('abdomen', T(pen([(-210, -262, 0), (-20, -236, None), (60, -262, 0), (60, -150, 0), (-210, -150, 0)])), 'bee_band', clip='abdomen', a=0.13)
    a.add('abdomen', T(pen([(-170, -318, 0), (-60, -346, None), (10, -318, 0)], closed=False)), FL, stroke=9, clip='abdomen', a=0.4)
    a.add('abdomen', T(oval(-196, -258, 16, 22)), 'bee_band', clip='abdomen')

    # ---- thorax: a ball of fluff (tufts on its outline), a pale ruff toward the head. It is in the one skin, and it
    #      is painted again here, over the abdomen's plates: the thorax is in front of the abdomen, and shades it
    tufts = []
    for k in range(11):
        r = math.radians(-200 + k * 26)
        cx, cy = 20 + 84 * math.cos(r), -286 + 80 * math.sin(r)
        tufts.append(oval(cx, cy, 20, 17, math.degrees(r)))
        a.add('body', tufts[-1], F, skin='only')
    a.add('body', oval(20, -286, 88, 84), F, name='thorax', skin='only', keys={'breath': oval(20, -286, 91, 87)})
    a.add('body', oval(6, -280, 98, 94), 'bee_band', clip='abdomen', a=0.16, keys={'breath': oval(6, -280, 101, 97)})
    for t in tufts:
        a.add('body', t, F)
    a.add('body', oval(20, -286, 88, 84), F, keys={'breath': oval(20, -286, 91, 87)})
    a.add('body', pen([(-80, -286, 0), (20, -240, None), (120, -286, 0), (120, -180, 0), (-80, -180, 0)]), FS, clip='thorax', a=0.4)
    for dx, dy, r in ((-30, -318, -30), (-4, -336, -10), (26, -340, 10), (-40, -286, -40), (-12, -300, -16), (16, -306, 6), (-24, -256, -30),
                      (4, -268, -8)):
        a.add('body', pen([(dx - 7, dy + 6, 0), (dx, dy - 8, None), (dx + 7, dy + 6, 0)], closed=False), FS, stroke=3.5, a=0.7)
    for k in range(6):
        r = math.radians(-70 + k * 28)
        a.add('body', oval(66 + 16 * math.cos(r), -300 + 60 * math.sin(r), 17, 15), 'bee_fluff')

    # ---- near legs: the front pair are its hands
    leg('leg_h', -30, -222, (-24, 46), (-18, 34))
    leg('leg_m', 16, -214, (-6, 50), (12, 34))

    # ---- head: round, the eyes are most of it; small jaws under them; feelers with an elbow
    for nm, x, y, kx, ky, tx, ty in (('ant_l', 112, -398, -6, -52, -34, -20), ('ant_r', 160, -392, 16, -54, 34, -18)):
        a.add(nm, pen([(x, y + 34, 0), (x + kx, y + ky, 8), (x + kx + tx, y + ky + ty, 0)], closed=False), 'bee_leg', stroke=6)
        a.add(nm, oval(x + kx + tx, y + ky + ty, 9, 9), 'bee_leg')
    a.add('head', pen([(70, -400, 70), (222, -396, 74), (214, -250, 66), (80, -246, 66)]), F, name='head', skin='only')
    a.add('head', pen([(60, -290, 0), (146, -262, None), (232, -290, 0), (232, -230, 0), (60, -230, 0)]), FS, clip='head', a=0.45)
    a.add('head', oval(140, -388, 46, 12), FL, clip='head', a=0.6)
    for sg, e, g, cx, cy, rx, ry, rot in ((-1, 'eye_l', 'glint_l', 104, -326, 30, 44, 8), (1, 'eye_r', 'glint_r', 186, -322, 34, 48, -8)):
        a.add(e, oval(cx, cy, rx + 4, ry + 4, rot), FS, a=0.7, clip='head')
        a.add(e, oval(cx, cy, rx, ry, rot), 'bee_eye', name=e, clip='head')
        a.add(e, oval(cx + 4, cy + ry * 0.5, rx, ry * 0.6, rot), 'bee_eye_light', clip=(e, 'head'), a=0.6)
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
    a.add('mouth', pen([(142, -272, 3), (158, -264, None), (174, -272, 3), (158, -255, None)]), 'bee_band', name='bmouth', clip='head',
          keys={'open': pen([(142, -274, 6), (158, -280, None), (174, -274, 6), (158, -246, 12)]),
                'round': pen([(148, -264, 9), (158, -274, 9), (168, -264, 9), (158, -253, 9)]),
                'wide': pen([(136, -274, 4), (158, -269, None), (180, -274, 4), (158, -258, None)]),
                'glad': pen([(138, -276, 3), (158, -262, None), (178, -276, 3), (158, -258, None)])})
    a.add('mouth', oval(158, -252, 10, 6), 'tongue', clip=('bmouth', 'head'))
    a.add('mouth', pen([(140, -272, 0), (136, -264, 0)], closed=False), 'bee_band', stroke=4, clip='head')
    a.add('mouth', pen([(176, -272, 0), (180, -264, 0)], closed=False), 'bee_band', stroke=4, clip='head')

    # ---- the near front leg is its hand: painted after the head, so a wave passes in front of the face, not behind it
    leg('leg_f', 62, -226, (28, 36), (10, 34))

    # ---- near wings, in front: clear, with veins
    for nm, base, L, wd, rot in (('wing_a', (6, -346), 170, 52, -22), ('wing_b', (-6, -346), 118, 40, -62)):
        sh, _ = wing(base, L, wd, rot, 1.0)
        a.add(nm, sh, 'bee_wing', a=0.78, name=nm)
        for k in (-0.5, 0.0, 0.5):
            v = pen([(base[0], base[1] - 8, 0), (base[0] + wd * k * 0.5, base[1] - L * 0.5, None), (base[0] + wd * k, base[1] - L * 0.86, 0)], closed=False)
            a.add(nm, _rot(v, base[0], base[1], rot), 'bee_wing_vein', stroke=2.5, clip=nm, a=0.9)
        a.add(nm, _rot(oval(base[0] - wd * 0.3, base[1] - L * 0.6, wd * 0.2, L * 0.22), base[0], base[1], rot), 'paper', clip=nm, a=0.6)
    return a


BEE_REST = {'head': dict(rot=-4)}
BEE_POSES = {
    'rest': BEE_REST,
    'glad': blend(BEE_REST, {'body': dict(rot=-8, dy=-16), 'head': dict(rot=8), 'abdomen': dict(rot=10), 'keys': {'glad': 1.0, 'open': 0.5},
                             'ant_l': dict(rot=-14), 'ant_r': dict(rot=14), 'leg_f': dict(rot=-40), 'leg_f2': dict(rot=-50)}, 1.0),
    'wave': blend(BEE_REST, {'body': dict(rot=6), 'head': dict(rot=-10), 'leg_f': dict(rot=-150), 'keys': {'open': 0.6, 'glad': 0.5},
                             'abdomen': dict(rot=-8), 'ant_r': dict(rot=12), 'glint_l': dict(dx=4), 'glint_r': dict(dx=4)}, 1.0),
    'buzz': blend(BEE_REST, {'body': dict(rot=-14, dy=-26, sy=1.04), 'head': dict(rot=-6), 'abdomen': dict(rot=18), 'keys': {'open': 1.0, 'blink': 1.0},
                             'ant_l': dict(rot=-20), 'ant_r': dict(rot=20), 'leg_f': dict(rot=-70), 'leg_f2': dict(rot=-80),
                             'leg_m': dict(rot=-20), 'leg_h': dict(rot=14), 'sting': dict(rot=-10)}, 1.0),
    'startled': blend(BEE_REST, {'body': dict(dy=-40, rot=10, sx=0.95, sy=1.06), 'abdomen': dict(rot=-22), 'head': dict(rot=10),
                                 'eye_l': dict(sx=1.1, sy=1.1), 'eye_r': dict(sx=1.1, sy=1.1), 'ant_l': dict(rot=-30), 'ant_r': dict(rot=30),
                                 'keys': {'open': 0.4}, 'leg_f': dict(rot=-60), 'leg_m': dict(rot=30), 'leg_h': dict(rot=40),
                                 'leg_f2': dict(rot=-40), 'leg_m2': dict(rot=26), 'leg_h2': dict(rot=36)}, 1.0),
    'look': blend(BEE_REST, {'body': dict(rot=12, dy=10), 'head': dict(rot=16), 'abdomen': dict(rot=-6), 'glint_l': dict(dx=6, dy=10),
                             'glint_r': dict(dx=6, dy=10), 'ant_l': dict(rot=20), 'ant_r': dict(rot=26)}, 1.0),
    'sleepy': blend(BEE_REST, {'body': dict(dy=34, rot=6), 'head': dict(rot=14), 'abdomen': dict(rot=-12), 'keys': {'sleepy': 1.0},
                               'ant_l': dict(rot=36), 'ant_r': dict(rot=44), 'leg_f': dict(rot=10), 'leg_m': dict(rot=8)}, 1.0),
}
BEE_FOLLOW = (('abdomen', 0.7, 3.0), ('ant_l', 1.2, 5.0), ('ant_r', 1.2, 5.6), ('leg_h', 1.0, 3.6), ('leg_m', 1.0, 4.0), ('leg_h2', 1.0, 3.4),
              ('leg_m2', 1.0, 4.2), ('sting', 0.6, 4.0))


def bee_alive(p, t):
    """what no key can hold: a bee's wings beat eleven times a second"""
    beat = math.sin(t * 2 * math.pi * 11.0)
    for n, k in (('wing_a', 24), ('wing_b', 20), ('wing_c', -20), ('wing_d', -16)):
        _add(p, n, rot=k * beat, sx=-0.25 * abs(beat))


# ------------------------------------------------------------------------------------------------ the snail
def snail():
    """the snail's drawing, seen from the side: a soft foot with a frilled edge, a neck that sways, eyes at the
    tips of two long stalks, two short feelers, a small mouth low on the head, a spiral house"""
    S, SS, SL = 'snail_skin', 'snail_skin_shade', 'snail_skin_light'
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('body', 'root', pivot=(0, 0))                          # the foot on the ground
    a.part('shell', 'body', pivot=(-40, -70))
    a.part('head', 'body', pivot=(110, -40))                      # the neck and the head: one soft tube
    a.part('stalk_l', 'head', pivot=(132, -176))                  # the stalks are rooted well inside the head, so they can lean
    a.part('stalk_r', 'head', pivot=(168, -178))                  # and slide and never leave it
    a.part('eye_l', 'stalk_l', pivot=(112, -312))
    a.part('eye_r', 'stalk_r', pivot=(190, -322))
    a.part('pupil_l', 'eye_l', pivot=(112, -312))
    a.part('pupil_r', 'eye_r', pivot=(190, -322))
    a.part('feel_a', 'head', pivot=(184, -150))
    a.part('feel_b', 'head', pivot=(176, -134))
    a.part('mouth', 'head', pivot=(176, -112))
    a.bend('head', (110, -40), (150, -200))

    a.add('shadow', oval(-20, 2, 220, 13), 'shadow', a=0.15)

    # ---- the house, painted BEFORE the animal: the neck, the stalks and the foot are always in front of it
    cx, cy, R = -44, -178, 150
    a.add('shell', oval(cx, cy + 4, R + 4, R + 2), 'snail_shell_dark')
    a.add('shell', oval(cx, cy, R, R - 4), 'snail_shell', name='shell')
    a.add('shell', pen([(cx - R - 10, cy + 40, 0), (cx, cy + 96, None), (cx + R + 10, cy + 40, 0), (cx + R + 10, cy + R + 10, 0),
                        (cx - R - 10, cy + R + 10, 0)]), 'snail_shell_dark', clip='shell', a=0.55)
    pts = []
    for k in range(40):                                              # the spiral, from the rim to the middle
        th = math.radians(60 + k * 27)
        r = (R - 14) * (1 - k / 44.0) ** 1.25
        pts.append((cx + 6 + r * math.cos(th), cy + r * math.sin(th), None))
    a.add('shell', pen(pts, closed=False), 'snail_shell_dark', stroke=11, clip='shell')
    a.add('shell', pen([(x + 2, y - 3, r) for x, y, r in pts[:30]], closed=False), 'snail_shell_light', stroke=3.5, clip='shell', a=0.8)
    for k in range(9):
        th = math.radians(196 + k * 19)
        a.add('shell', pen([(cx + (R - 6) * math.cos(th), cy + (R - 8) * math.sin(th), 0),
                            (cx + (R - 30) * math.cos(th + 0.07), cy + (R - 30) * math.sin(th + 0.07), 0)], closed=False),
              'snail_shell_band', stroke=7, clip='shell', a=0.85)
    a.add('shell', oval(cx - 56, cy - 84, 44, 20, -34), 'snail_shell_light', clip='shell', a=0.6)
    a.add('shell', oval(cx - 92, cy - 40, 10, 16, -20), 'paper', clip='shell', a=0.5)

    # ---- eye stalks: each grows out of the head. A stalk is painted as ONE outline with the head (a merge of its own,
    #      so the corner where it leaves the head is filled by a curve) and never with the other stalk: two stalks
    #      that come close must stay two
    neck = [(70, -40, 20), (180, -36, 30), (196, -150, 50), (176, -214, 34), (118, -210, 34), (96, -120, 40)]
    for nm, e, x, y, tx, ty, R in (('stalk_l', 'eye_l', 132, -176, 112, -312, 25), ('stalk_r', 'eye_r', 168, -178, 190, -322, 28)):
        mx, my = x + (tx - x) * 0.4, y + (ty - y) * 0.4
        a.add(nm, pen([(x - 13, y, 8), (x + 13, y, 8), (tx + 8, ty, 8), (tx - 8, ty, 8)]), S, skin='only', group=nm,
              keys={'shy': pen([(x - 14, y, 8), (x + 14, y, 8), (mx + 10, my, 8), (mx - 10, my, 8)])})
        ball = oval(tx, ty, R + 5, R + 5)
        a.add(e, ball, S, skin='only', group=nm, keys={'shy': _moved(ball, -(tx - x) * 0.6, -(ty - y) * 0.6)})
        a.add('head', pen(neck), S, skin='only', group=nm)
        a.skin(S, 12, group=nm)

    a.skin(S, 16)

    # ---- the foot: long and low, a pointed tail, a frill of pale scallops where it meets the ground
    foot = [(-250, -4, 6), (-150, -44, 60), (60, -66, 50), (190, -50, 40), (208, -6, 22), (0, 2, 0)]
    foot2 = [(-262, -4, 6), (-156, -40, 60), (60, -62, 50), (196, -48, 40), (214, -6, 22), (0, 2, 0)]
    a.add('body', pen(foot), S, name='foot', skin='only', keys={'breath': pen(foot2)})
    for k in range(11):
        x = -214 + k * 40
        a.add('body', oval(x, -4, 22, 9), 'snail_frill', keys={'breath': oval(x + (4 if k % 2 else -4), -4, 22, 9)})
    a.add('body', pen([(-260, -30, 0), (0, -16, None), (220, -30, 0), (220, 6, 0), (-260, 6, 0)]), SS, clip='foot', a=0.45)
    for x, y in ((-190, -22), (-150, -30), (-104, -26), (140, -34), (170, -24)):
        a.add('body', oval(x, y, 5, 3.6), SS, clip='foot', a=0.7)

    # ---- neck and head: one tube that rises from the foot and ends in a round head; the face is low on it
    a.add('head', pen(neck), S, name='head', skin='only')
    a.add('head', pen([(60, -60, 0), (130, -90, None), (200, -60, 0), (200, -30, 0), (60, -30, 0)]), SS, clip='head', a=0.4)
    a.add('head', pen([(104, -200, 20), (130, -206, 14), (116, -110, 20), (98, -112, 14)]), SL, clip='head', a=0.55)
    for y in (-78, -98):
        a.add('head', pen([(104, y, 0), (126, y - 6, None), (148, y, 0)], closed=False), SS, stroke=3.5, a=0.6, clip='head')

    # ---- short lower feelers and the mouth
    for nm, x, y, tx, ty in (('feel_a', 184, -150, 34, 4), ('feel_b', 176, -134, 30, 16)):
        a.add(nm, pen([(x, y - 7, 6), (x + tx, y + ty - 5, 6), (x + tx, y + ty + 5, 6), (x, y + 7, 6)]), S,
              keys={'shy': pen([(x, y - 7, 6), (x + tx * 0.3, y + ty * 0.3 - 5, 6), (x + tx * 0.3, y + ty * 0.3 + 5, 6), (x, y + 7, 6)])})
        a.add(nm, oval(x + tx, y + ty, 7, 7), SL, keys={'shy': oval(x + tx * 0.3, y + ty * 0.3, 7, 7)})
    a.add('mouth', pen([(158, -118, 3), (176, -110, None), (192, -120, 3), (176, -100, None)]), 'snail_mouth', name='smouth',
          keys={'open': pen([(158, -120, 6), (176, -126, None), (192, -122, 6), (176, -90, 12)]),
                'round': pen([(166, -111, 9), (176, -121, 9), (186, -111, 9), (176, -100, 9)]),
                'wide': pen([(152, -121, 4), (176, -116, None), (198, -123, 4), (176, -104, None)]),
                'glad': pen([(154, -122, 3), (176, -106, None), (194, -124, 3), (176, -102, None)])})
    a.add('mouth', oval(176, -96, 10, 6), 'tongue', clip='smouth')

    # ---- the eyes at the tips of the stalks (the stalks themselves are painted with the head, above)
    for nm, e, pu, x, y, tx, ty, R in (('stalk_l', 'eye_l', 'pupil_l', 132, -176, 112, -312, 25), ('stalk_r', 'eye_r', 'pupil_r', 168, -178, 190, -322, 28)):
        dx, dy = -(tx - x) * 0.6, -(ty - y) * 0.6
        K = lambda s: {'shy': _moved(s, dx, dy)}                    # noqa: E731
        w = oval(tx + 2, ty, R, R)
        a.add(e, w, 'paper', name='w' + e, keys=K(w))
        sd = oval(tx + 2, ty + R * 0.9, R, R * 0.4)
        a.add(e, sd, 'snail_frill', clip='w' + e, keys=K(sd))
        pp = oval(tx + 6, ty + 1, R * 0.55, R * 0.6)
        a.add(pu, pp, 'pupil', clip='w' + e, keys=K(pp))
        g = oval(tx + 1, ty - R * 0.25, R * 0.2, R * 0.2)
        a.add(pu, g, 'paper', clip='w' + e, keys=K(g))
        x0, x1, top = tx - R - 8, tx + R + 10, ty - R - 10
        lid = pen([(x0, top, 0), (x1, top, 0), (x1, top + 6, 0), (tx, top + 8, None), (x0, top + 6, 0)])
        shut = pen([(x0, top, 0), (x1, top, 0), (x1, ty + R * 0.4, 0), (tx, ty + R + 10, None), (x0, ty + R * 0.4, 0)])
        half = pen([(x0, top, 0), (x1, top, 0), (x1, ty - R * 0.2, 0), (tx, ty, None), (x0, ty - R * 0.2, 0)])
        a.add(e, lid, S, clip='w' + e, keys={'blink': shut, 'sleepy': half, 'shy': _moved(shut, dx, dy)})
        arc = pen([(x0, ty + R * 0.05, 0), (tx, ty + R * 0.55, None), (x1, ty + R * 0.05, 0)], closed=False)
        a.add(e, pen([(x0, top + 6, 0), (tx, top + 8, None), (x1, top + 6, 0)], closed=False), 'snail_mouth', stroke=4.5, clip='w' + e,
              keys={'blink': arc, 'sleepy': pen([(x0, ty - R * 0.2, 0), (tx, ty, None), (x1, ty - R * 0.2, 0)], closed=False),
                    'shy': _moved(arc, dx, dy)})
    return a


SNAIL_REST = {'stalk_l': dict(rot=-4), 'stalk_r': dict(rot=6)}
SNAIL_POSES = {
    'rest': SNAIL_REST,
    'glad': blend(SNAIL_REST, {'head': dict(bend=-10, dy=-4), 'keys': {'glad': 1.0, 'open': 0.4}, 'stalk_l': dict(rot=-16), 'stalk_r': dict(rot=18),
                               'shell': dict(rot=-3), 'feel_a': dict(rot=-14), 'feel_b': dict(rot=-10)}, 1.0),
    'look_up': blend(SNAIL_REST, {'head': dict(bend=-22), 'stalk_l': dict(rot=-10), 'stalk_r': dict(rot=-6), 'pupil_l': dict(dy=-8),
                                  'pupil_r': dict(dy=-9), 'keys': {'open': 0.3}}, 1.0),
    'talk': blend(SNAIL_REST, {'head': dict(bend=12), 'keys': {'open': 1.0}, 'stalk_l': dict(rot=8), 'stalk_r': dict(rot=20),
                               'feel_a': dict(rot=12), 'feel_b': dict(rot=16), 'pupil_l': dict(dx=6), 'pupil_r': dict(dx=7)}, 1.0),
    'shy': blend(SNAIL_REST, {'head': dict(bend=-8, sy=0.78, dy=6), 'keys': {'shy': 1.0}, 'shell': dict(rot=4)}, 1.0),
    'curious': blend(SNAIL_REST, {'head': dict(bend=30), 'stalk_l': dict(rot=14), 'stalk_r': dict(rot=24), 'pupil_l': dict(dx=8, dy=6),
                                  'pupil_r': dict(dx=9, dy=7), 'feel_a': dict(rot=18), 'body': dict(sx=1.04)}, 1.0),
    'sleepy': blend(SNAIL_REST, {'head': dict(bend=18, sy=0.9), 'keys': {'sleepy': 1.0}, 'stalk_l': dict(rot=16), 'stalk_r': dict(rot=26)}, 1.0),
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

    def acting(self, t):
        """the pose at t before the springs: the acting pose with every layer on it, the look turned into a head
        turn (the pupils a little ahead of the head, the body a little behind)"""
        key = round(t * 240)
        if key not in self._cache:
            if len(self._cache) > 4000:
                self._cache.clear()
            p = dict(self.fn(t))
            more = self.show.at(t)
            lk = more.pop('look', None)
            p = tl.merge(p, more)
            if lk:
                eyes, head, body = lk.get('eyes', 0.0), lk.get('head', 0.0), lk.get('body', 0.0)
                p = look(self.name, p, head)
                for n in PUPILS[self.name]:
                    _add(p, n, dx=9.0 * (eyes - head))
                _add(p, 'body', rot=1.6 * body)
            self._cache[key] = p
        return self._cache[key]

    def _swing(self, t):
        p = self.acting(t)
        b, h = p.get('body', {}), p.get('head', {})
        return b.get('rot', 0.0) + b.get('bend', 0.0) + h.get('rot', 0.0) + h.get('bend', 0.0)

    def pose(self, t):
        """the full pose at t"""
        if self.lag is None:                                         # built at the first frame: the show is complete by then
            self._cache = {}
            self.lag = {n: Follow(self._swing, freq=f, zeta=0.35) for n, g, f in self.follow}
        p = dict(self.acting(t))
        p['keys'] = {k: min(max(v, -0.3), 1.25) for k, v in p.get('keys', {}).items()}
        now = self._swing(t)
        for n, g, f in self.follow:
            _add(p, n, rot=(self.lag[n].at(t) - now) * g)
        if self.alive:
            self.alive(p, t)
        return p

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
            d['sx'] = d.get('sx', 1.0) * c / math.cos(a0)
            d['sy'] = d.get('sy', 1.0) * (0.25 + 0.75 * smooth(min(c / 0.3, 1.0)))     # a sliver also shortens: it leaves, it does not blink out
        elif hide:
            v = smooth(min(max((math.cos(a1) + 0.3) / 0.3, 0.0), 1.0))
            d['sx'], d['sy'] = d.get('sx', 1.0) * v, d.get('sy', 1.0) * v
        p[part] = d
    return p


BEE_HEAD = {'eye_l': (-37.0, True), 'eye_r': (35.0, True), 'mouth': (10.0, True), 'ant_l': (-29.0, False), 'ant_r': (12.0, False)}
OWL_HEAD = {'disc_l': (-29.5, True), 'disc_r': (29.5, True), 'beak': (0.0, False, 1.2, True)}
OWL_TURN = {'pupil_l': (7, 0.0, 0), 'pupil_r': (7, 0.0, 0)}
OWL_TUFTS = {'tuft_l': (-102.0, False, 0.804), 'tuft_r': (78.0, False, 0.804)}    # on the sides of the head: nearly in line in profile, changed sides from behind
SNAIL_HEAD = {'mouth': (38.0, True), 'feel_a': (62.0, False, 1.0), 'feel_b': (50.0, False, 1.0)}
SNAIL_TURN = {'stalk_l': (4, 0.0, 0), 'stalk_r': (-2, 0.0, 0), 'pupil_l': (8, 0.0, 0), 'pupil_r': (9, 0.0, 0)}
TURNS = dict(owl=OWL_TURN, snail=SNAIL_TURN)


WING_SWEEP = 24.0                 # degrees a folded wing leans back along the owl's side in profile
NECK = dict(owl=(-100.0, 100.0), bee=(-8.0, 80.0), snail=(-55.0, 20.0))     # how far each head turns on its body, in degrees


def look(name, pose, k):
    """a critter's pose with its head turned by k (-1..1) on its body, never past what its neck allows (`NECK`): an
    owl swivels far both ways, a bee drawn three-quarter cannot look back into her own body, a snail turns its
    face to the lens. The body's own turn is `face`"""
    lo, hi = NECK[name]
    if name == 'bee':
        deg = min(max(80.0 * k, lo), hi)
        p = sphere(pose, deg, BEE_HEAD, 70.0)
        _add(p, 'head', rot=5.0 * deg / 80.0, dx=6.0 * deg / 80.0)
        _add(p, 'abdomen', bend=-8.0 * deg / 80.0)
        return p
    if name == 'owl':
        return face('owl', pose, 0.0, 72.0 * k)
    p = turned(pose, k, TURNS[name])
    p = sphere(p, min(max(55.0 * k, lo), hi), SNAIL_HEAD, 44.0)
    _add(p, 'head', bend=9.0 * k)
    _add(p, 'stalk_l', rot=7.0 * k)
    _add(p, 'stalk_r', rot=10.0 * k)
    return p


def _wrap180(d):
    """an angle brought into -180..180"""
    return (d + 180.0) % 360.0 - 180.0


def face(name, pose, yaw, head=0.0):
    """a critter's pose with its WHOLE body turned to face yaw degrees (0 = the lens, 90 = its left side to us and
    walking right, 180 = its back), and its head turned a further `head` degrees on the body.

    The owl is round, so its one drawing turns all the way: the belly slides round the body and is gone behind it,
    each wing rides its side (the near wing lies across the body in profile, the far one is hidden), the tail swings
    out behind, the feet step round, and the face follows on the head. The bee and the snail are drawn from the side:
    they face right or left (the drawing mirrored), and pass through the turn with the head leading (`around`)"""
    if name != 'owl':
        return around(name, pose, math.cos(math.radians(yaw - 90.0)), head)
    lo, hi = NECK['owl']
    hd = _wrap180(yaw) + min(max(head, lo), hi)
    sb, cb, sh = math.sin(math.radians(yaw)), math.cos(math.radians(yaw)), math.sin(math.radians(hd))
    p = turned(pose, sh, OWL_TURN)
    p = sphere(p, hd, OWL_HEAD, 135.0)
    p = sphere(p, hd, OWL_TUFTS, 150.0)
    k = dict(p.get('keys', {}))
    k['tuft_l_turn'] = k['tuft_r_turn'] = 0.5 - 0.5 * math.cos(math.radians(hd))     # upright in profile, mirrored from behind
    # the side drawings: the outline of the body and of the head, the beak in profile, the toes along the ground
    k['bside_r'], k['bside_l'] = max(sb, 0.0) ** 2, max(-sb, 0.0) ** 2
    k['hside_r'], k['hside_l'] = max(sh, 0.0) ** 2, max(-sh, 0.0) ** 2
    k['beak_r'], k['beak_l'] = smooth(max(sh, 0.0)), smooth(max(-sh, 0.0))
    k['feet_r'], k['feet_l'] = smooth(max(sb, 0.0)), smooth(max(-sb, 0.0))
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
        vis = smooth(min(max((c + 0.45) / 0.35, 0.0), 1.0))          # a wing on the far side is behind the body
        d = dict(p.get(nm, {}))
        d['dx'] = d.get('dx', 0.0) + 146.0 * (math.sin(a1) - math.sin(a0))
        d['sx'] = d.get('sx', 1.0) * vis * (1.0 + 0.45 * max(c, 0.0))
        d['sy'] = d.get('sy', 1.0) * (0.3 + 0.7 * vis)
        d['rot'] = d.get('rot', 0.0) + WING_SWEEP * sb * max(c, 0.0)  # folded along the side, its tip toward the tail
        p[nm] = d
    # the feet stand under the body, either side of its middle: from the side one is seen a little ahead of the other
    for nm, phi in (('foot_l', -72.0), ('foot_r', 72.0)):
        a0, a1 = math.radians(phi), math.radians(phi + yaw)
        z = math.cos(a1)
        _add(p, nm, dx=66.0 * (math.sin(a1) - math.sin(a0)) + 30.0 * z * sb, dy=-5.0 * max(-z, 0.0) * abs(sb))
    hide = 'toes_r2' if sb >= 0.0 else 'toes_r'                      # the right foot is behind the left one when the owl faces right
    p[hide] = dict(p.get(hide, {}), sx=0.0, sy=0.0)
    _add(p, 'tail', dx=70.0 * cb - 88.0 * sb - 70.0)                 # its root stays inside the rump
    t = dict(p.get('tail', {}))                                      # the tail points away from where the owl faces: it thins and
    t['sx'] = t.get('sx', 1.0) * min(max(2.0 * math.cos(math.radians(yaw - 300.0)), -1.0), 1.0)      # comes out on the other side
    p['tail'] = t
    back = smooth(min(max((-cb - 0.25) / 0.45, 0.0), 1.0))
    p['keys'] = dict(p.get('keys', {}), tail_back=back, owl_back=1.0 if cb < 0.0 else 0.0)
    p['back'] = dict(p.get('back', {}), dx=-118.0 * sb, sx=max(-cb, 0.0))     # the back's feathers come round the far edge as the belly did
    _add(p, 'tail_b', dx=-80.0 * sb)
    return p


def around(name, pose, d, head=0.0):
    """a bee or a snail facing right (d = 1) or left (d = -1); in between it is on its way round: the drawing
    narrows through the turn while the head turns to the lens first and is the last to turn away"""
    mid = 1.0 - abs(d)
    k = head / 80.0 - (0.35 if name == 'bee' else 1.0) * mid
    p = look(name, pose, k)
    w = math.copysign(max(abs(d), 0.06), d if d else 1.0)
    for part in ('root',):
        q = dict(p.get(part, {}))
        q['sx'] = q.get('sx', 1.0) * w
        p[part] = q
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
GLANCE = dict(owl=(0.45, 0), bee=(0.5, 1), snail=(0.6, 0))          # how far an idle glance turns the head; 1 = only towards the lens
PUPILS = dict(owl=('pupil_l', 'pupil_r'), bee=('glint_l', 'glint_r'), snail=('pupil_l', 'pupil_r'))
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
        c.swing('belly.sy', (0.96, 1.035), 15)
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
        c.swing('head.rot', (8.0, -8.0), 60).swing('head.dy', (3.0, -2.0), 15)
        c.swing('abdomen.rot', (9.0, -7.0), 15).swing('abdomen.bend', (24.0, -16.0), 30)
        c.swing('sting.rot', (-9.0, 8.0), 15)
        _keys(c, 'leg_f.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, -72.0), (15, -12.0), (30, -20.0), (45, -12.0))])
        _keys(c, 'leg_f2.rot', [(f + 60 * k, v) for k in range(4) for f, v in ((0, -20.0), (15, -12.0), (30, -72.0), (45, -12.0))])
        c.swing('leg_m.rot', (20.0, -14.0), 60).swing('leg_h.rot', (24.0, -16.0), 60)
        c.swing('leg_m2.rot', (-16.0, 12.0), 60).swing('leg_h2.rot', (-20.0, 14.0), 60)
        c.swing('ant_l.rot', (-15.0, 9.0), 15).swing('ant_r.rot', (15.0, -9.0), 15)
    else:
        c.swing('body.sx', (1.04, 0.972), 15).swing('body.sy', (0.96, 1.03), 15)
        c.swing('head.bend', (12.0, -10.0), 60).swing('head.dy', (8.0, -4.0), 15).swing('head.sy', (0.95, 1.035), 15)
        c.swing('shell.rot', (-5.0, 4.0), 60).swing('shell.dy', (3.0, -8.0), 15).swing('shell.sy', (0.97, 1.03), 15)
        c.swing('stalk_l.rot', (17.0, -9.0), 30).swing('stalk_r.rot', (-9.0, 17.0), 30)
        c.swing('stalk_l.sy', (0.94, 1.05), 15).swing('stalk_r.sy', (0.94, 1.05), 15)
        c.swing('feel_a.rot', (-18.0, 7.0), 15).swing('feel_b.rot', (14.0, -7.0), 15)
        c.swing('head.dx', (6.0, -3.0), 15).swing('pupil_l.dx', (3.0, -3.0), 60).swing('pupil_r.dx', (3.0, -3.0), 60)
        c.swing('stalk_l.dy', (4.0, -3.0), 15).swing('stalk_r.dy', (4.0, -3.0), 15)
    c.stagger(dict(ORDER[name], foot_l=0, foot_r=0))
    return c


def _go_clips():
    """one cycle of each critter's way of travelling, and where in the cycle it gains ground (from, to, in frames)"""
    h = tl.Clip(64)                              # an owl's hop: crouch, push off, open wings, touch down, squash, settle
    _keys(h, 'body.dy', [(0, 0.0), (9, 15.0), (15, -12.0, 'fall'), (29, -74.0, 'rise'), (43, 0.0, 'fall'), (48, 13.0, 'land')])
    _keys(h, 'body.sy', [(0, 1.0), (9, 0.87), (15, 1.1), (29, 1.03), (43, 1.08), (48, 0.87, 'land'), (57, 1.03)])
    _keys(h, 'body.sx', [(0, 1.0), (9, 1.1), (15, 0.94), (29, 0.98), (43, 0.95), (48, 1.1, 'land'), (57, 0.985)])
    _keys(h, 'belly.sy', [(0, 1.0), (9, 0.95), (29, 1.03), (47, 0.93), (55, 1.05)])
    _keys(h, 'head.dy', [(0, 0.0), (9, 8.0), (15, -5.0), (29, -3.0), (47, 10.0), (56, -3.0)])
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
            if part == 'keys':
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
    q = apply(W[part], np.array([art.parts[part]['pivot']], float))
    return float(q[0][0]), float(q[0][1])


ROUND = 0.84         # how much of its bounding box an outline may fill and still be round (a circle 0.785, the old owl's boxes 0.89)


def drawn_right(name):
    """what the owner's eye caught in the drawings, as checks (docs/RULES.md, twentieth remark). The owl: body and
    head are round from every side, not boxes; in profile the beak stands out of the head; from every side each foot
    is under the body with its leg inside it. The snail: each eye stalk is rooted well inside the head. The bee: the
    thorax is painted over the abdomen's plates, no leg is see-through, its hand is painted after its head"""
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
            for ft in ('foot_l', 'foot_r'):
                x, _ = _root(art, p, ft, W)
                if not x0 + 0.22 * (x1 - x0) <= x <= x1 - 0.22 * (x1 - x0):
                    bad.append(f'owl facing {yaw}: {ft} is not under the body (at {x:.0f}, body {x0:.0f}..{x1:.0f})')
                leg = _outline(art, p, 'leg' + ft[-2:], W)
                if leg.intersection(body).area < 0.3 * leg.area:
                    bad.append(f'owl facing {yaw}: the leg of {ft} does not reach into the body')
        for yaw in (90, 270):
            p = P(face('owl', rest, float(yaw)))
            W = art.solve(p)
            beak, head = _outline(art, p, 'beak', W), _outline(art, p, 'head', W)
            out = beak.bounds[2] - head.bounds[2] if yaw == 90 else head.bounds[0] - beak.bounds[0]
            if out < 40.0 or beak.difference(head).area < 0.5 * beak.area:
                bad.append(f'owl facing {yaw}: the beak stands only {out:.0f} out of the head')
    if name == 'snail':
        cases = dict(poses)
        for k in (-1.0, -0.5, 0.5, 1.0):
            cases[f'look {k}'] = look(name, rest, k)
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
    if name == 'bee':
        its = art.items
        clips = lambda it: (it['clip'],) if isinstance(it['clip'], str) else tuple(it['clip'] or ())      # noqa: E731
        plates = [i for i, it in enumerate(its) if it['kind'] == 'shape' and it['part'] == 'abdomen' and 'abdomen' in clips(it)]
        thorax = [i for i, it in enumerate(its) if it['kind'] == 'shape' and it['part'] == 'body' and not it.get('skin')
                  and it['colour'] == 'bee_f' and not clips(it)]
        if not thorax or min(thorax) < max(plates):
            bad.append("bee: the abdomen's plates are painted over the thorax")
        if any(it['a'] < 1.0 for it in its if it['kind'] == 'shape' and it['part'].startswith('leg_')):
            bad.append('bee: a leg is see-through')
        hand = [i for i, it in enumerate(its) if it.get('part') == 'leg_f']
        if min(hand) < its.index(art.names['head']):
            bad.append('bee: its hand is painted before its head (a wave would pass behind the face)')
    return bad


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


def check(pal):
    """every critter is one piece in every pose, look, dance frame, hop, flight and crawl frame, while it stands and
    looks around, and half way between two poses; it is animated the way Rive's characters are (`alive_enough`); a
    snail's house is painted before its skin; a bee's mouth stays between its eyes through the turn; and each is
    drawn right (`drawn_right`)"""
    bad = []
    for name, (art, rest, poses, follow, alive) in CAST.items():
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
    kinds = [(it['kind'], it.get('part')) for it in SNAIL.items]
    if kinds.index(('skin', None)) < max(i for i, k in enumerate(kinds) if k[1] == 'shell'):
        bad.append('snail: the house is painted over the animal')
    for deg in range(-50, 51, 10):                                   # while both eyes are in sight
        p = sphere({}, deg, BEE_HEAD, 70.0)
        xs = [70.0 * math.sin(math.radians(BEE_HEAD[n][0] + deg)) for n in ('eye_l', 'mouth', 'eye_r')]
        if not xs[0] < xs[1] < xs[2] or abs(p['mouth']['dx'] - 70.0 * (math.sin(math.radians(10 + deg)) - math.sin(math.radians(10)))) > 1e-6:
            bad.append(f'bee: mouth out of line with the eyes at {deg}')
    return bad


OWL, BEE, SNAIL = owl(), bee(), snail()
CAST = dict(owl=(OWL, OWL_REST, OWL_POSES, OWL_FOLLOW, None), bee=(BEE, BEE_REST, BEE_POSES, BEE_FOLLOW, bee_alive),
            snail=(SNAIL, SNAIL_REST, SNAIL_POSES, SNAIL_FOLLOW, None))


def main():
    """the review sheets: each critter whole and in its poses"""
    import cairo
    from motionkit import rig
    from lab_util import palette
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/critters'
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    pal = palette()
    bad = check(pal)
    print('\n'.join(bad) if bad else 'critters: every pose, look, dance, travel and idle frame is one piece, each one is alive enough, '
          'and each is drawn right (round, beak out, feet under, stalks rooted, layers in order)')
    for name, (art, rest, poses, follow, alive) in CAST.items():
        names = list(poses)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 330 * len(names), 440)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        cv = rig.CairoCanvas(c, pal)
        for i, n in enumerate(names):
            Critter(name, lambda t, n=n: poses[n], life=False).draw(cv, 9.0, 165 + 330 * i, 410, 0.6)
            cv.text(n, 16 + 330 * i, 30, 20, 'muted', 'l')
        s.write_to_png(f'{out}-{name}-poses.png')
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 760, 760)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        Critter(name, lambda t: rest, life=False).draw(rig.CairoCanvas(c, pal), 9.0, 380, 720, 1.15)
        s.write_to_png(f'{out}-{name}.png')
        print(name, art.count())


if __name__ == '__main__':
    main()
