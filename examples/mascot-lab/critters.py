"""Critters: mascots drawn one by one, each with its own anatomy (no shared face kit).

An owl's face is its facial disc, two huge eyes with a coloured iris and a hooked beak: no eyebrows, no lips. Its
ear tufts do what brows do on a person, its beak opens to talk, its wings are its arms. Every shape is placed by
hand with `drawn.pen`, in one view, as in a Rive file; only the tools underneath are shared (parts, keys, the
one skin, the bend, followers). Origin: the middle of the feet on the ground, y up is negative.

    python examples/mascot-lab/critters.py out/critters        # the review sheets
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit.drawn import Art, pen, oval, flip, blend  # noqa: E402
from motionkit.rig import smooth, Follow  # noqa: E402


def _moved(shape, dx=0.0, dy=0.0):
    """the same outline somewhere else (a key that slides a shape)"""
    p = shape.pts.copy()
    p[:, 0] += dx
    p[:, 1] += dy
    return shape.with_pts(p)


def _feather(x, y, w, h, rot=0.0):
    """one feather: a leaf with a round tip, drawn hanging down from (x, y) and turned by rot degrees"""
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    vs = [(-w * 0.5, 0, w * 0.3), (w * 0.5, 0, w * 0.3), (w * 0.42, h * 0.7, w * 0.5), (0, h, w * 0.28), (-w * 0.42, h * 0.7, w * 0.5)]
    return pen([(x + px * c - py * s, y + px * s + py * c, r) for px, py, r in vs])


# ------------------------------------------------------------------------------------------------ the owl
def owl():
    """the owl's drawing: one neckless body, a heart-shaped facial disc, iris eyes, a hooked beak, layered wings"""
    F, FS, FL = 'owl_f', 'owl_f_shade', 'owl_f_light'
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('tail', 'root', pivot=(70, -60))
    a.part('foot_l', 'root', pivot=(-62, -26))
    a.part('foot_r', 'root', pivot=(64, -26))
    a.part('body', 'root', pivot=(0, -24))
    a.part('belly', 'body', pivot=(0, -140))
    a.part('wing_l', 'body', pivot=(-134, -266))
    a.part('wing_r', 'body', pivot=(134, -266))
    a.part('tip_l', 'wing_l', pivot=(-142, -160))
    a.part('tip_r', 'wing_r', pivot=(142, -160))
    a.part('head', 'body', pivot=(0, -270))
    a.part('tuft_l', 'head', pivot=(-118, -486))
    a.part('tuft_r', 'head', pivot=(118, -490))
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
        a.add(nm, pen([(cx - 11, -96, 6), (cx + 11, -96, 6), (cx + 9, -16, 6), (cx - 9, -16, 6)]), 'owl_foot')
        a.add(nm, pen([(cx - 11, -96, 6), (cx - 2, -96, 3), (cx - 3, -16, 3), (cx - 9, -16, 6)]), 'owl_beak_dark', a=0.45)

    a.skin(F, 16)

    # ---- body and head: one mass (an owl has no neck to see), tufts on the head's corners
    a.add('body', pen([(-136, -20, 86), (136, -20, 86), (150, -300, 110), (-150, -300, 110)]), F, name='body', skin='only',
          keys={'breath': pen([(-140, -20, 86), (140, -20, 86), (153, -304, 110), (-153, -304, 110)]),
                'puff': pen([(-156, -20, 96), (156, -20, 96), (166, -306, 116), (-166, -306, 116)])})
    a.add('tuft_l', pen([(-150, -470, 10), (-178, -566, 7), (-70, -506, 14)]), F, skin='only',
          keys={'flat': pen([(-150, -470, 10), (-206, -520, 7), (-70, -506, 14)])})
    a.add('tuft_r', pen([(150, -474, 10), (172, -574, 7), (66, -510, 14)]), F, skin='only',
          keys={'flat': pen([(150, -474, 10), (204, -526, 7), (66, -510, 14)])})
    a.add('head', pen([(-170, -262, 96), (170, -262, 96), (158, -512, 104), (-158, -512, 104)]), F, name='head', skin='only')
    a.add('tuft_l', pen([(-140, -486, 5), (-166, -548, 4), (-96, -504, 7)]), 'owl_wing', a=0.9,
          keys={'flat': pen([(-140, -486, 5), (-190, -516, 4), (-96, -504, 7)])})
    a.add('tuft_r', pen([(140, -490, 5), (162, -556, 4), (92, -508, 7)]), 'owl_wing', a=0.9,
          keys={'flat': pen([(140, -490, 5), (188, -522, 4), (92, -508, 7)])})

    # ---- body: shade under the head, a pale front, rows of small feather marks, ruffles on the flanks
    a.add('body', pen([(-160, -300, 0), (160, -300, 0), (160, -238, 0), (0, -214, None), (-160, -238, 0)]), FS, clip='body', a=0.55)
    a.add('belly', pen([(-96, -16, 70), (96, -16, 70), (100, -262, 84), (-100, -262, 84)]), 'owl_belly', clip='body', name='belly',
          keys={'breath': pen([(-99, -16, 70), (99, -16, 70), (103, -266, 84), (-103, -266, 84)]),
                'puff': pen([(-112, -16, 76), (112, -16, 76), (114, -266, 88), (-114, -266, 88)])})
    a.add('belly', pen([(-120, -262, 0), (120, -262, 0), (120, -222, 0), (0, -196, None), (-120, -222, 0)]), 'owl_disc_shade', clip='belly', a=0.8)
    for row, (y, xs) in enumerate(((-176, (-44, 0, 44)), (-140, (-58, -20, 20, 58)), (-104, (-44, 0, 44)), (-68, (-24, 24)))):
        for x in xs:                                                # a row of chest feathers: each a soft scallop with its shade
            a.add('belly', pen([(x - 19, y - 12, 5), (x + 19, y - 12, 5), (x + 15, y + 6, 12), (x, y + 16, 9), (x - 15, y + 6, 12)]),
                  'owl_disc_shade', clip='belly', a=0.9)
            a.add('belly', pen([(x - 12, y - 6, 4), (x + 12, y - 6, 4), (x, y + 11, 6)]), 'owl_mark', clip='belly', a=0.9)
    for sg in (-1, 1):
        for y in (-96, -62):
            a.add('wing_l' if sg < 0 else 'wing_r', pen([(sg * 122, y - 14, 0), (sg * 110, y, None), (sg * 122, y + 12, 0)], closed=False),
                  FS, stroke=4, clip='body')

    # ---- feet: three toes each with a dark claw, gripping the ground, under a ruff of leg feathers
    for nm, cx in (('foot_l', -62), ('foot_r', 64)):
        for dx, r in ((-24, 22), (0, 0), (24, -22)):
            a.add(nm, oval(cx + dx, -4, 9, 5, 0), 'owl_claw')
            a.add(nm, pen([(cx + dx * 0.3 - 9, -30, 8), (cx + dx * 0.3 + 9, -30, 8), (cx + dx + 10, -6, 9), (cx + dx - 10, -6, 9)]), 'owl_foot')
            a.add(nm, pen([(cx + dx - 6, -14, 0), (cx + dx + 6, -14, 0)], closed=False), 'owl_beak_dark', stroke=2.5, a=0.8)
        for dx in (-22, 0, 22):
            a.add(nm, pen([(cx + dx - 15, -44, 6), (cx + dx + 15, -44, 6), (cx + dx, -20, 7)]), F)

    # ---- head: a lighter crown with speckles, the facial disc (a heart: two round fields that meet in a point)
    a.add('head', pen([(-120, -512, 40), (120, -512, 40), (70, -458, 30), (0, -440, 0), (-70, -458, 30)]), FL, clip='head', a=0.45)
    for dx, dy in ((-52, -488), (-20, -498), (16, -494), (50, -486), (-34, -474), (0, -480), (34, -472)):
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

    # ---- beak: the dark inside, a lower half that drops to talk, the hooked upper half over it
    a.add('jaw', pen([(-17, -352, 5), (17, -352, 5), (9, -332, 6), (0, -324, 4), (-9, -332, 6)]), 'mouth', name='gape',
          keys={'open': pen([(-22, -352, 5), (22, -352, 5), (15, -312, 8), (0, -288, 6), (-15, -312, 8)])})
    a.add('jaw', oval(0, -318, 9, 7), 'tongue', clip='gape', keys={'open': oval(0, -306, 9, 9)})
    a.add('jaw', pen([(-12, -338, 4), (0, -334, None), (12, -338, 4), (0, -322, 5)]), 'owl_beak_dark',
          keys={'open': pen([(-18, -314, 4), (0, -304, None), (18, -314, 4), (0, -284, 6)])})
    a.add('beak', pen([(-24, -372, 10), (24, -372, 10), (8, -334, 6), (0, -322, 4), (-8, -334, 6)]), 'owl_beak', name='beak')
    a.add('beak', pen([(-30, -350, 0), (0, -340, None), (30, -350, 0), (30, -316, 0), (-30, -316, 0)]), 'owl_beak_dark', clip='beak', a=0.6)
    a.add('beak', oval(-7, -364, 7, 3.4, -14), 'paper', clip='beak', a=0.55)
    a.add('beak', oval(-8, -352, 2.4, 1.8), 'owl_beak_dark')
    a.add('beak', oval(8, -352, 2.4, 1.8), 'owl_beak_dark')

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

    def leg(nm, x, y, k1, k2, a_=1.0):
        a.add(nm, pen([(x, y, 0), (x + k1[0], y + k1[1], 7), (x + k1[0] + k2[0], y + k1[1] + k2[1], 0)], closed=False), 'bee_leg', stroke=7, a=a_)
        a.add(nm, oval(x + k1[0] + k2[0], y + k1[1] + k2[1], 6, 6), 'bee_leg', a=a_)
    leg('leg_h2', -44, -226, (-22, 40), (-16, 30), 0.6)
    leg('leg_m2', 0, -220, (-6, 44), (10, 30), 0.6)
    leg('leg_f2', 84, -236, (26, 30), (8, 30), 0.6)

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
    a.add('abdomen', T(pen([(-210, -262, 0), (-20, -236, None), (60, -262, 0), (60, -150, 0), (-210, -150, 0)])), FS, clip='abdomen', a=0.32)
    a.add('abdomen', T(pen([(-170, -318, 0), (-60, -346, None), (10, -318, 0)], closed=False)), FL, stroke=9, clip='abdomen', a=0.6)
    a.add('abdomen', T(oval(-196, -258, 16, 22)), 'bee_band', clip='abdomen')

    # ---- thorax: a ball of fluff (tufts on its outline), a pale ruff toward the head
    for k in range(11):
        r = math.radians(-200 + k * 26)
        cx, cy = 20 + 84 * math.cos(r), -286 + 80 * math.sin(r)
        a.add('body', oval(cx, cy, 20, 17, math.degrees(r)), F, skin='only')
    a.add('body', oval(20, -286, 88, 84), F, name='thorax', skin='only', keys={'breath': oval(20, -286, 91, 87)})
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
    leg('leg_f', 62, -226, (28, 36), (10, 34))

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
                'glad': pen([(138, -276, 3), (158, -262, None), (178, -276, 3), (158, -258, None)])})
    a.add('mouth', oval(158, -252, 10, 6), 'tongue', clip=('bmouth', 'head'))
    a.add('mouth', pen([(140, -272, 0), (136, -264, 0)], closed=False), 'bee_band', stroke=4, clip='head')
    a.add('mouth', pen([(176, -272, 0), (180, -264, 0)], closed=False), 'bee_band', stroke=4, clip='head')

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
    """what a bee does by itself: it hangs in the air and bobs, its wings beat"""
    _add(p, 'body', dy=-10.0 * math.sin(t * 3.1), rot=1.5 * math.sin(t * 1.7))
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
    a.part('stalk_l', 'head', pivot=(132, -204))
    a.part('stalk_r', 'head', pivot=(166, -206))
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
    neck = [(70, -40, 20), (180, -36, 30), (196, -150, 50), (176, -214, 34), (118, -210, 34), (96, -120, 40)]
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
                'glad': pen([(154, -122, 3), (176, -106, None), (194, -124, 3), (176, -102, None)])})
    a.add('mouth', oval(176, -96, 10, 6), 'tongue', clip='smouth')

    # ---- eye stalks: each a thin soft tube with the eye itself at its tip; they lean, cross and pull in. They are
    #      NOT in the merged skin: two stalks that come close must stay two (the merge is for limbs on a body)
    for nm, e, pu, x, y, tx, ty, R in (('stalk_l', 'eye_l', 'pupil_l', 132, -204, 112, -312, 25), ('stalk_r', 'eye_r', 'pupil_r', 166, -206, 190, -322, 28)):
        sh = pen([(x - 10, y, 8), (x + 10, y, 8), (tx + 8, ty, 8), (tx - 8, ty, 8)])
        a.add(nm, sh, S, keys={'shy': pen([(x - 12, y, 8), (x + 12, y, 8), (x + (tx - x) * 0.4 + 10, y + (ty - y) * 0.4, 8),
                                                     (x + (tx - x) * 0.4 - 10, y + (ty - y) * 0.4, 8)])})
        dx, dy = -(tx - x) * 0.6, -(ty - y) * 0.6
        K = lambda s: {'shy': _moved(s, dx, dy)}                    # noqa: E731
        ball = oval(tx, ty, R + 5, R + 5)
        a.add(e, ball, S, keys=K(ball))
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
    """a drawn mascot performing: a pose function of time plus what a living thing adds by itself (breath, blinks,
    parts that trail behind the head and the body)"""

    def __init__(self, art, pose_fn, follow=(), blink='blink', every=2.9, alive=None):
        self.art, self.fn, self.follow, self.blink, self.every, self.alive = art, pose_fn, follow, blink, every, alive
        self.lag = {n: Follow(self._swing, freq=f, zeta=0.35) for n, g, f in follow}

    def _swing(self, t):
        p = self.fn(t)
        b, h = p.get('body', {}), p.get('head', {})
        return b.get('rot', 0.0) + b.get('bend', 0.0) + h.get('rot', 0.0) + h.get('bend', 0.0)

    def pose(self, t):
        """the full pose at t"""
        p = dict(self.fn(t))
        keys = dict(p.get('keys', {}))
        keys['breath'] = keys.get('breath', 0.0) + 0.5 + 0.5 * math.sin(t * 2.1)
        if self.blink:
            for k in range(int(t / self.every) + 2):
                tb = 1.1 + k * self.every + 0.6 * math.sin(k * 12.9)
                u = (t - tb) / 0.26
                if 0.0 < u < 1.0:
                    keys[self.blink] = max(keys.get(self.blink, 0.0), smooth(min(u / 0.4, 1.0)) * (1.0 - smooth(max(u - 0.5, 0.0) / 0.5)))
        p['keys'] = {k: min(max(v, -0.3), 1.25) for k, v in keys.items()}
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
OWL_HEAD = {'disc_l': (-29.5, True), 'disc_r': (29.5, True), 'beak': (0.0, False, 1.08, True)}
OWL_TURN = {'pupil_l': (7, 0.0, 0), 'pupil_r': (7, 0.0, 0), 'tuft_l': (-14, 0.3, 1), 'tuft_r': (-14, 0.3, -1)}
SNAIL_HEAD = {'mouth': (38.0, True), 'feel_a': (62.0, False, 1.0), 'feel_b': (50.0, False, 1.0)}
SNAIL_TURN = {'stalk_l': (10, 0.0, 0), 'stalk_r': (-4, 0.0, 0), 'pupil_l': (8, 0.0, 0), 'pupil_r': (9, 0.0, 0)}
TURNS = dict(owl=OWL_TURN, snail=SNAIL_TURN)


NECK = dict(owl=(-100.0, 100.0), bee=(-28.0, 80.0), snail=(-55.0, 20.0))     # how far each head turns on its body, in degrees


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
    p = turned(pose, math.sin(math.radians(hd)), OWL_TURN)
    p = sphere(p, hd, OWL_HEAD, 150.0)
    p = sphere(p, yaw, {'belly': (0.0, True)}, 120.0)
    _add(p, 'head', rot=6.0 * math.sin(math.radians(hd - yaw)))
    for nm, phi, tip in (('wing_l', -90.0, 'tip_l'), ('wing_r', 90.0, 'tip_r')):
        a0, a1 = math.radians(phi), math.radians(phi + yaw)
        c = math.cos(a1)
        vis = smooth(min(max((c + 0.45) / 0.35, 0.0), 1.0))          # a wing on the far side is behind the body
        d = dict(p.get(nm, {}))
        d['dx'] = d.get('dx', 0.0) + 132.0 * (math.sin(a1) - math.sin(a0))
        d['sx'] = d.get('sx', 1.0) * vis * (1.0 + 0.45 * max(c, 0.0))
        d['sy'] = d.get('sy', 1.0) * (0.3 + 0.7 * vis)
        p[nm] = d
    for nm, phi in (('foot_l', -28.0), ('foot_r', 28.0)):
        a0, a1 = math.radians(phi), math.radians(phi + yaw)
        _add(p, nm, dx=128.0 * (math.sin(a1) - math.sin(a0)))
    _add(p, 'tail', dx=132.0 * (math.sin(math.radians(150.0 + yaw)) - 0.5))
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


def dance(name, sway, hit, odd):
    """what each critter does on a beat, in its own body: sway is -1..1 over a bar, hit is 1 on the beat and dies
    away, odd alternates the sides. An owl bobs and flaps, a bee loops in the air and wags, a snail rocks its neck"""
    if name == 'owl':
        return {'body': dict(bend=12 * sway, rot=3 * sway, dy=12 * hit, sy=1.0 - 0.05 * hit, sx=1.0 + 0.04 * hit),
                'head': dict(rot=-10 * sway, dy=5 * hit), 'wing_l': dict(rot=(46 if odd else 12) * hit + 6),
                'wing_r': dict(rot=-(12 if odd else 46) * hit - 6), 'tip_l': dict(rot=12 * hit), 'tip_r': dict(rot=-12 * hit),
                'foot_l': dict(dy=-16 * hit * odd, rot=14 * hit * odd), 'foot_r': dict(dy=-16 * hit * (1 - odd), rot=-14 * hit * (1 - odd)),
                'tail': dict(rot=14 * sway), 'tuft_l': dict(rot=-10 * hit), 'tuft_r': dict(rot=10 * hit)}
    if name == 'bee':
        return {'body': dict(dx=26 * sway, dy=-30 * hit + 8, rot=-9 * sway), 'abdomen': dict(rot=8 * sway, bend=26 * sway + 18 * hit),
                'head': dict(rot=8 * sway), 'leg_f': dict(rot=-60 * hit * odd - 10), 'leg_f2': dict(rot=-60 * hit * (1 - odd) - 10),
                'leg_m': dict(rot=20 * sway), 'leg_h': dict(rot=24 * sway), 'leg_m2': dict(rot=-16 * sway), 'leg_h2': dict(rot=-20 * sway),
                'ant_l': dict(rot=-16 * hit), 'ant_r': dict(rot=16 * hit), 'sting': dict(rot=-8 * sway)}
    return {'body': dict(sx=1.0 + 0.035 * hit, sy=1.0 - 0.03 * hit), 'head': dict(bend=11 * sway, dy=8 * hit, sy=1.0 - 0.05 * hit),
            'shell': dict(rot=-4 * sway, dy=-6 * hit), 'stalk_l': dict(rot=(16 if odd else -8) * hit + 4 * sway),
            'stalk_r': dict(rot=(-8 if odd else 16) * hit + 5 * sway), 'feel_a': dict(rot=-18 * hit), 'feel_b': dict(rot=14 * hit)}


def travel(name, u, span):
    """a critter crossing the stage in its own way, u = 0..1 over the crossing, span = the distance: returns
    (x offset, pose additions). The owl hops (a crouch, a leap with open wings, a landing), the bee flies a wavy line
    and banks into it, the snail crawls: a wave runs along its foot and it gains ground only as the wave passes"""
    if name == 'owl':
        hops = 5
        h = u * hops
        f = h - math.floor(h)
        air = max(math.sin(math.pi * min(max((f - 0.25) / 0.6, 0.0), 1.0)), 0.0)        # 0 on the ground, 1 at the top
        go = (math.floor(h) + smooth(min(max((f - 0.25) / 0.6, 0.0), 1.0))) / hops
        crouch = math.sin(math.pi * min(f / 0.25, 1.0)) if f < 0.25 else math.sin(math.pi * min((f - 0.85) / 0.15, 1.0)) if f > 0.85 else 0.0
        up = -70 * air                                               # the owl leaves the ground, its shadow does not
        return span * go, {'body': dict(dy=up, sy=1.0 - 0.1 * crouch + 0.05 * air, sx=1.0 + 0.07 * crouch - 0.03 * air),
                           'wing_l': dict(rot=70 * air), 'wing_r': dict(rot=-70 * air), 'tip_l': dict(rot=18 * air), 'tip_r': dict(rot=-18 * air),
                           'foot_l': dict(rot=20 * air, dy=up + 6 * air), 'foot_r': dict(rot=-20 * air, dy=up + 6 * air),
                           'tail': dict(rot=-16 * air, dy=up), 'shadow': dict(sx=1.0 - 0.3 * air),
                           'tuft_l': dict(rot=-12 * air), 'tuft_r': dict(rot=12 * air)}
    if name == 'bee':
        w = math.sin(u * math.pi * 6)
        slope = math.cos(u * math.pi * 6)
        return span * u, {'body': dict(dy=-46 * w, rot=-12 * slope - 6), 'abdomen': dict(bend=14 * slope), 'head': dict(rot=6 * slope),
                          'leg_h': dict(rot=20), 'leg_m': dict(rot=14), 'leg_h2': dict(rot=20), 'leg_m2': dict(rot=14)}
    waves = 6
    h = u * waves
    f = h - math.floor(h)
    go = (math.floor(h) + smooth(f)) / waves
    reach = math.sin(math.pi * f)                                       # the front stretches out, then the tail catches up
    return span * go, {'body': dict(sx=1.0 + 0.06 * reach), 'head': dict(bend=10 * reach - 3, dx=8 * reach),
                       'shell': dict(rot=-3 * reach, dy=-3 * reach), 'stalk_l': dict(rot=8 * reach), 'stalk_r': dict(rot=10 * reach),
                       'keys': {'breath': reach}}


def talk(m):
    """mouth shapes for a beak or a small mouth: it opens and shuts with the sound, a little more on round vowels"""
    return {'open': min(m['open'] * 1.3 + 0.25 * m['round'], 1.1)}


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
    """every critter is one piece in every pose, look and dance move; a snail's house is painted before its skin;
    a bee's mouth stays between its eyes through the turn"""
    bad = []
    for name, (art, rest, poses, follow, alive) in CAST.items():
        cases = dict(poses)
        for k in (-1.0, -0.5, 0.5, 1.0):
            cases[f'look {k}'] = look(name, rest, k)
        for sw, hit, odd in ((1, 1, 1), (-1, 1, 0), (1, 0, 0), (-1, 0, 1), (0, 1, 1)):
            cases[f'dance {sw} {hit} {odd}'] = look(name, blend(rest, dance(name, sw, hit, odd), 1.0), 0.8 * sw)
        for yw in range(0, 360, 30):
            cases[f'face {yw}'] = face(name, rest, float(yw), 30.0 * math.sin(yw))
        for u in (0.05, 0.11, 0.3, 0.5, 0.57, 0.9):
            cases[f'travel {u}'] = look(name, blend(rest, travel(name, u, 0.0)[1], 1.0), 0.6)
        for cn, p in cases.items():
            n = pieces(art, Critter(art, lambda t, p=p: p, follow, blink=None, alive=alive).pose(9.0), pal)
            if n != 1:
                bad.append(f'{name} / {cn}: painted as {n} pieces')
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
    print('\n'.join(bad) if bad else 'critters: every pose, look and dance move is one piece')
    for name, (art, rest, poses, follow, alive) in CAST.items():
        names = list(poses)
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 330 * len(names), 440)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        cv = rig.CairoCanvas(c, pal)
        for i, n in enumerate(names):
            Critter(art, lambda t, n=n: poses[n], blink=None, alive=alive).draw(cv, 9.0, 165 + 330 * i, 410, 0.6)
            cv.text(n, 16 + 330 * i, 30, 20, 'muted', 'l')
        s.write_to_png(f'{out}-{name}-poses.png')
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 760, 760)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        Critter(art, lambda t: rest, blink=None, alive=alive).draw(rig.CairoCanvas(c, pal), 9.0, 380, 720, 1.15)
        s.write_to_png(f'{out}-{name}.png')
        print(name, art.count())


if __name__ == '__main__':
    main()
