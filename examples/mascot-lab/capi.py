"""Capi: one mascot drawn as an illustrator would draw it (a capybara with a ukulele and a mandarin on its head).

Every shape below is placed by hand with `drawn.pen` (vertices with a corner radius), in one view, the way the
mascots of Rive and Lottie files are made. Origin: the middle of the feet on the ground, y up is negative.

    python examples/mascot-lab/capi.py out/capi        # the review sheets (whole, drawing, poses)
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit.drawn import Art, pen, oval, squircle, blend  # noqa: E402
from motionkit.rig import mat, smooth  # noqa: E402

F, FS, FL = 'capi_fur', 'capi_fur_shade', 'capi_fur_light'
UKE = (-34.0, -112.0, -27.0)            # where the ukulele sits on the body and its angle


def _uke(s):
    """a shape drawn along the ukulele (neck to the right) put where the ukulele is held"""
    return s.transformed(mat(UKE[0], UKE[1], math.radians(UKE[2])))


def uke_pt(x, y=0.0):
    """a point of the ukulele (x along the neck from the middle of its body) in the body's space"""
    a = math.radians(UKE[2])
    return (UKE[0] + x * math.cos(a) - y * math.sin(a), UKE[1] + x * math.sin(a) + y * math.cos(a))


def _eye(art, side, cx, cy, rx, ry):
    """one eye: socket, white, pupil with two lights, a lid that closes, a lash line, a lower lid for a smile"""
    n = 'eye_' + side
    art.part(n, 'head', pivot=(cx, cy))
    art.part('pupil_' + side, n, pivot=(cx, cy))
    art.add(n, squircle(cx, cy + 3, rx + 5, ry + 5), FS, a=0.4)
    art.add(n, squircle(cx, cy, rx, ry), 'paper', name='white_' + side)
    art.add(n, oval(cx, cy + ry * 0.98, rx * 0.9, ry * 0.26), 'capi_belly_shade', clip='white_' + side, a=0.3)
    pr = rx * 0.56
    art.add('pupil_' + side, squircle(cx, cy + 2, pr, pr * 1.12), 'pupil', clip='white_' + side)
    art.add('pupil_' + side, oval(cx - pr * 0.38, cy - pr * 0.42, pr * 0.34, pr * 0.34), 'paper', clip='white_' + side)
    art.add('pupil_' + side, oval(cx + pr * 0.36, cy + pr * 0.5, pr * 0.17, pr * 0.17), 'paper', clip='white_' + side, a=0.8)
    top, lo, hi = cy - ry - 12, cy - ry * 0.9, cy + ry + 8
    lid = pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, lo, 0), (cx, lo + 4, None), (cx - rx - 8, lo, 0)])
    shut = pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, hi - 12, 0), (cx, hi, None), (cx - rx - 8, hi - 12, 0)])
    sad = pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, cy - ry * (0.9 if side == 'l' else 0.1), 0),
               (cx, cy - ry * 0.5, None), (cx - rx - 8, cy - ry * (0.1 if side == 'l' else 0.9), 0)])
    art.add(n, lid, F, clip='white_' + side, keys={'blink': shut, 'sad': sad})
    lash = pen([(cx - rx - 4, lo, 0), (cx, lo + 4, None), (cx + rx + 4, lo, 0)], closed=False)
    lash2 = pen([(cx - rx - 4, cy + ry * 0.22, 0), (cx, cy + ry * 0.5, None), (cx + rx + 4, cy + ry * 0.22, 0)], closed=False)
    art.add(n, lash, 'capi_nose', clip='white_' + side, stroke=4, keys={'blink': lash2})
    low = pen([(cx - rx - 8, hi + 4, 0), (cx - rx - 8, hi, 0), (cx, hi, None), (cx + rx + 8, hi, 0), (cx + rx + 8, hi + 4, 0)])
    lowk = pen([(cx - rx - 8, hi + 4, 0), (cx - rx - 8, cy + ry * 0.75, 0), (cx, cy + ry * 0.28, None), (cx + rx + 8, cy + ry * 0.75, 0),
                (cx + rx + 8, hi + 4, 0)])
    art.add(n, low, F, clip='white_' + side, keys={'happy': lowk})


def _hand(art, name, sx):
    """a paw at the end of an arm: palm, thumb, three dark fingers with pads (drawn pointing down from the wrist)"""
    art.part(name, 'body', pivot=(0, 0))
    art.add(name, pen([(-20, -10, 14), (20, -10, 14), (23, 30, 17), (-23, 30, 17)]), F, skin=True)
    art.add(name, oval(sx * 22, 8, 9, 12, sx * 20), F, skin=True)
    for i, (fx, fy) in enumerate(((-14, 33), (0, 38), (14, 33))):
        art.add(name, oval(fx, fy, 8, 10), 'capi_paw')
        art.add(name, oval(fx - 1, fy + 2, 4, 5), 'capi_paw_light')
    art.add(name, pen([(-12, 4, 0), (0, 9, None), (12, 4, 0)], closed=False), FS, stroke=3)


def build():
    """the drawing: parts, then every shape in paint order"""
    a = Art()
    a.part('root')
    a.part('shadow', 'root')
    a.part('foot_l', 'root', pivot=(-80, -24))
    a.part('foot_r', 'root', pivot=(84, -24))
    a.part('body', 'root', pivot=(4, -24))
    a.part('scarf', 'body', pivot=(0, -238))
    a.part('scarf_tail', 'scarf', pivot=(-62, -226))
    a.part('uke', 'body', pivot=(UKE[0], UKE[1]))
    a.part('head', 'body', pivot=(4, -246))
    a.part('ear_l', 'head', pivot=(-122, -472))
    a.part('ear_r', 'head', pivot=(120, -476))
    a.part('tuft', 'head', pivot=(-50, -498))
    a.part('fruit', 'head', pivot=(44, -500))
    a.part('leaf', 'fruit', pivot=(46, -556))
    a.part('brow_l', 'head', pivot=(-66, -468))
    a.part('brow_r', 'head', pivot=(64, -478))
    a.part('muzzle', 'head', pivot=(4, -310))

    a.bend('body', (4, -24), (4, -246))

    a.add('shadow', oval(4, 2, 150, 15), 'shadow', a=0.16)
    a.skin(F, 14)                                             # the whole animal as one fur outline, painted here

    # ---- feet: a dark slab each, three lighter toes, a pad line
    for nm, x0, x1 in (('foot_l', -124, -40), ('foot_r', 44, 130)):
        a.add(nm, pen([(x0 + 8, -40, 16), (x1 - 6, -40, 16), (x1, 2, 13), (x0, 2, 15)]), F, skin='only')
        for i in range(3):
            cx = x0 + 16 + i * (x1 - x0 - 32) / 2
            a.add(nm, oval(cx, -6, 13, 10), 'capi_paw_light')
            a.add(nm, oval(cx, -3, 6, 4), 'capi_paw', a=0.5)

    # ---- body: fur tufts on the silhouette, the wedge, shade, belly, chest fur
    for vs in ([(-104, -160, 0), (-128, -128, 12), (-100, -118, 0)], [(-108, -116, 0), (-136, -82, 12), (-106, -70, 0)],
               [(104, -168, 0), (130, -138, 12), (102, -128, 0)], [(112, -120, 0), (142, -88, 12), (110, -78, 0)],
               [(-112, -72, 0), (-134, -42, 12), (-110, -34, 0)]):
        a.add('body', pen(vs), F, skin='only')
    a.add('body', pen([(-120, -14, 58), (130, -10, 62), (100, -256, 74), (-86, -252, 62)]), F, name='body', skin='only',
          keys={'breath': pen([(-126, -14, 58), (136, -10, 62), (102, -260, 74), (-88, -256, 62)])})
    a.add('body', pen([(-150, -84), (0, -44), (150, -92), (150, 6, 0), (-150, 6, 0)]), FS, clip='body', a=0.5)
    a.add('body', pen([(-64, -24, 42), (84, -20, 46), (66, -196, 62), (-46, -192, 52)]), 'capi_belly', clip='body', name='belly',
          keys={'breath': pen([(-70, -24, 42), (90, -20, 46), (68, -200, 62), (-48, -196, 52)])})
    a.add('body', pen([(-90, -70), (10, -34), (110, -76), (110, 0, 0), (-90, 0, 0)]), 'capi_belly_shade', clip='belly', a=0.7)
    a.add('body', pen([(-56, -206, 0), (-34, -170, 5), (-12, -200, 0), (10, -166, 5), (34, -200, 0), (56, -172, 5), (78, -210, 0)]),
          F, clip='body')
    for vs in ([(-104, -128), (-94, -110), (-104, -96)], [(-100, -64), (-90, -48), (-100, -36)],
               [(108, -134), (98, -116), (108, -102)], [(112, -70), (102, -54), (110, -40)]):
        a.add('body', pen(vs, closed=False), FS, stroke=4)
    for vs in ([(-18, -70), (-8, -58), (-16, -48)], [(24, -64), (34, -52), (26, -42)]):
        a.add('body', pen(vs, closed=False), 'capi_belly_shade', stroke=4)

    # ---- a vest (worn when the pose says so): two panels cut by the body's own outline, so it fits like cloth
    for sg, nm in ((-1, 'vest_l'), (1, 'vest_r')):
        vs = [(sg * 150, -270, 0), (sg * 22 + 8, -270, 0), (sg * 50 + 6, -120, 34), (sg * 74 + 4, -58, 18), (sg * 150, -58, 0)]
        a.add('body', pen(vs), 'capi_vest', clip='body', name=nm, tag='vest')
        a.add('body', pen([(sg * 150, -100, 0), (sg * 40, -88, None), (sg * 40, -50, 0), (sg * 150, -50, 0)]), 'capi_vest_shade',
              clip=(nm, 'body'), tag='vest', a=0.8)
        a.add('body', pen([(sg * 22 + 8, -270, 0), (sg * 50 + 6, -120, 34), (sg * 74 + 4, -58, 18)], closed=False), 'capi_vest_trim',
              stroke=5, clip='body', tag='vest')
    a.add('body', pen([(70, -150, 5), (104, -152, 5), (102, -122, 9), (72, -120, 9)]), 'capi_vest_shade', clip='body', tag='vest')
    a.add('body', pen([(70, -148, 0), (104, -150, 0)], closed=False), 'capi_vest_trim', stroke=3, clip='body', tag='vest')
    for by in (-170, -130):
        a.add('body', oval(-66, by, 6, 6), 'accent', clip='body', tag='vest')

    # ---- scarf: the band round the neck, three stripes, a knot and two tails with their stripes
    a.add('scarf', pen([(-104, -266, 14), (112, -272, 14), (108, -216, 20), (-100, -212, 20)]), 'capi_scarf', name='band')
    a.add('scarf', pen([(-110, -232), (0, -214), (115, -238), (115, -200, 0), (-110, -200, 0)]), 'capi_scarf_shade', clip='band', a=0.8)
    for x in (-10, 32, 74):
        a.add('scarf', pen([(x, -280, 0), (x + 14, -280, 0), (x + 2, -200, 0), (x - 12, -200, 0)]), 'capi_scarf_stripe', clip='band', a=0.9)
    a.add('scarf_tail', pen([(-60, -228, 6), (-36, -230, 6), (-12, -168, 9), (-40, -160, 9)]), 'capi_scarf_shade', name='tail_b')
    a.add('scarf_tail', pen([(-34, -186, 0), (-14, -192, 0), (-8, -180, 0), (-30, -174, 0)]), 'capi_scarf_stripe', clip='tail_b', a=0.9)
    a.add('scarf_tail', pen([(-78, -228, 6), (-54, -228, 6), (-46, -152, 9), (-76, -148, 9)]), 'capi_scarf', name='tail_a')
    a.add('scarf_tail', pen([(-80, -176, 0), (-44, -178, 0), (-44, -166, 0), (-80, -164, 0)]), 'capi_scarf_stripe', clip='tail_a', a=0.9)
    a.add('scarf_tail', pen([(-70, -150, 0), (-70, -138, 0)], closed=False), 'capi_scarf', stroke=4)
    a.add('scarf_tail', pen([(-60, -150, 0), (-58, -137, 0)], closed=False), 'capi_scarf', stroke=4)
    a.add('scarf_tail', pen([(-50, -152, 0), (-46, -140, 0)], closed=False), 'capi_scarf', stroke=4)
    a.add('scarf', oval(-62, -226, 19, 16, -12), 'capi_scarf_shade')
    a.add('scarf', oval(-64, -229, 12, 9, -12), 'capi_scarf')
    a.add('head', pen([(-158, -486, 86), (148, -496, 96), (176, -236, 76), (-168, -228, 82)]), 'capi_scarf_shade', clip='band', a=0.85)

    # ---- ukulele (drawn along its neck, then laid across the body)
    U = lambda s, *k, **kw: a.add('uke', _uke(s), *k, **kw)   # noqa: E731
    U(pen([(58, -10, 3), (152, -8, 3), (152, 8, 3), (58, 10, 3)]), 'uke_neck')
    U(pen([(150, -15, 6), (190, -12, 7), (190, 12, 7), (150, 15, 6)]), 'uke_neck')
    for px, py in ((162, -16), (178, -14), (162, 16), (178, 14)):
        U(oval(px, py, 5, 5), 'uke_peg')
    U(oval(-20, 5, 56, 49), 'uke_wood_dark')
    U(oval(34, 4, 41, 37), 'uke_wood_dark')
    U(oval(-22, 0, 54, 47), 'uke_wood', name='bout')
    U(oval(32, 0, 39, 35), 'uke_wood', name='bout2')
    U(pen([(-10, -30, 0), (30, -28, 0), (30, 28, 0), (-10, 30, 0)]), 'uke_wood')
    U(oval(-40, -22, 30, 16, -20), 'uke_wood_light', clip='bout', a=0.8)
    U(oval(34, -16, 20, 10, -15), 'uke_wood_light', clip='bout2', a=0.8)
    U(oval(20, 0, 16, 16), 'uke_wood_dark')
    U(oval(20, 0, 12, 12), 'uke_hole')
    U(pen([(-52, -20, 3), (-42, -20, 3), (-42, 20, 3), (-52, 20, 3)]), 'uke_neck')
    U(pen([(40, -8, 1), (150, -7, 1), (150, 7, 1), (40, 8, 1)]), 'uke_fret')
    for fx in (72, 96, 116, 134):
        U(pen([(fx, -7, 0), (fx, 7, 0)], closed=False), 'uke_peg', stroke=2, a=0.8)
    for sy in (-5, -1.7, 1.7, 5):
        U(pen([(-47, sy * 1.5, 0), (158, sy, 0)], closed=False), 'uke_string', stroke=1.6, a=0.95)

    # ---- head, behind it: ears and the hair tuft (same fur: they join the head's outline)
    a.add('ear_l', pen([(-152, -524, 24), (-98, -528, 24), (-90, -468, 8), (-154, -460, 8)]), F, skin='only')
    a.add('ear_l', pen([(-140, -512, 14), (-110, -514, 14), (-108, -474, 5), (-140, -472, 5)]), 'capi_ear_in')
    a.add('ear_r', pen([(92, -534, 24), (148, -528, 24), (152, -466, 8), (86, -474, 8)]), F, skin='only')
    a.add('ear_r', pen([(104, -520, 14), (136, -516, 14), (138, -480, 5), (104, -482, 5)]), 'capi_ear_in')
    for vs in ([(-88, -490, 0), (-84, -528, 10), (-58, -494, 0)], [(-68, -494, 0), (-50, -546, 11), (-30, -496, 0)],
               [(-42, -496, 0), (-18, -528, 10), (-10, -498, 0)]):
        a.add('tuft', pen(vs), F, skin='only')
    a.add('head', pen([(-158, -500, 86), (148, -510, 96), (176, -250, 76), (-168, -242, 82)]), F, name='head', skin=True)
    a.add('head', pen([(-146, -494), (-40, -504), (-62, -452), (-140, -436)]), FL, clip='head', a=0.3)
    a.add('head', pen([(-190, -296), (0, -262), (190, -304), (190, -220, 0), (-190, -220, 0)]), FS, clip='head', a=0.5)
    for vs in ([(-18, -486), (-12, -474)], [(-2, -488), (2, -475)], [(14, -486), (16, -474)]):
        a.add('head', pen([(*vs[0], 0), (*vs[1], 0)], closed=False), FS, stroke=4)
    a.add('head', oval(-124, -346, 24, 15), 'capi_blush', clip='head', a=0.6)
    a.add('head', oval(134, -352, 26, 16), 'capi_blush', clip='head', a=0.6)

    # ---- muzzle: the light slab, whisker dots, nose, mouth, tongue, the two front teeth
    a.add('muzzle', pen([(-100, -366, 50), (106, -370, 54), (122, -264, 42), (-110, -258, 42)]), 'capi_muzzle', clip='head', name='muzzle')
    a.add('muzzle', pen([(-130, -290), (0, -270), (130, -296), (130, -240, 0), (-130, -240, 0)]), 'capi_belly_shade', clip='muzzle', a=0.6)
    for dx, dy in ((-72, -322), (-86, -306), (-66, -298), (78, -324), (92, -308), (72, -300)):
        a.add('muzzle', oval(dx, dy, 3.6, 3.6), 'capi_ear_in')
    a.add('muzzle', pen([(-32, -372, 15), (40, -374, 15), (28, -340, 15), (-22, -339, 15)]), 'capi_nose')
    a.add('muzzle', oval(-12, -352, 6, 4, 20), 'capi_nose_dark')
    a.add('muzzle', oval(20, -353, 6, 4, -20), 'capi_nose_dark')
    a.add('muzzle', oval(2, -366, 14, 3.4), 'paper', a=0.3)
    a.add('muzzle', pen([(3, -340, 0), (3, -326, 0)], closed=False), 'capi_nose', stroke=4)
    rest = [(-44, -324, 3), (-16, -313, None), (22, -313, None), (50, -326, 3), (22, -306, None), (-16, -306, None)]
    wide = [(-54, -326, 3), (-18, -314, None), (24, -314, None), (60, -328, 3), (24, -306, None), (-18, -306, None)]
    opn = [(-44, -322, 10), (-16, -326, None), (22, -327, None), (50, -324, 10), (30, -266, 26), (-24, -264, 26)]
    rnd = [(-22, -318, 12), (-10, -324, None), (16, -325, None), (28, -320, 12), (18, -292, 16), (-12, -291, 16)]
    a.add('muzzle', pen(rest), 'mouth', name='mouth', keys={'open': pen(opn), 'wide': pen(wide), 'round': pen(rnd)})
    a.add('muzzle', pen([(-30, -288, 16), (36, -290, 16), (40, -240, 10), (-34, -240, 10)]), 'tongue', clip='mouth',
          keys={'tongue': pen([(-30, -302, 16), (36, -304, 16), (40, -250, 10), (-34, -250, 10)])})
    a.add('muzzle', pen([(3, -284, 0), (3, -262, 0)], closed=False), 'mouth', clip='mouth', stroke=3, a=0.35)
    a.add('muzzle', pen([(-15, -322, 2), (19, -322, 2), (17, -298, 6), (-13, -298, 6)]), 'paper',
          keys={'round': pen([(-11, -322, 2), (15, -322, 2), (14, -308, 6), (-10, -308, 6)])})
    a.add('muzzle', pen([(2, -320, 0), (2, -300, 0)], closed=False), 'capi_belly_shade', stroke=2.5,
          keys={'round': pen([(2, -320, 0), (2, -309, 0)], closed=False)})

    # ---- eyes (uneven on purpose) and brows
    _eye(a, 'l', -68, -412, 35, 42)
    _eye(a, 'r', 64, -418, 42, 49)
    a.add('brow_l', pen([(-100, -474, 7), (-42, -472, 7), (-42, -459, 7), (-100, -460, 7)]), 'capi_nose')
    a.add('brow_r', pen([(34, -484, 7), (100, -488, 7), (100, -474, 7), (34, -470, 7)]), 'capi_nose')

    # ---- glasses (worn when the pose says so): frames round both eyes, a bridge, arms to the ears, a glare
    for cx, cy, rx, ry, nm in ((-68, -412, 35, 42, 'l'), (64, -418, 42, 49, 'r')):
        a.add('eye_' + nm, pen([(cx - rx * 0.9, cy - ry, 0), (cx - rx * 0.3, cy - ry, 0), (cx - rx * 0.9, cy + ry * 0.2, 0),
                                (cx - rx * 1.5, cy + ry * 0.2, 0)]), 'paper', clip='white_' + nm, a=0.35, tag='glasses')
        a.add('eye_' + nm, squircle(cx, cy, rx + 6, ry + 6), 'capi_glass', stroke=7, tag='glasses')
    a.add('head', pen([(-27, -424, 0), (-4, -434, None), (16, -428, 0)], closed=False), 'capi_glass', stroke=7, tag='glasses')
    a.add('head', pen([(-109, -424, 0), (-150, -436, 0)], closed=False), 'capi_glass', stroke=6, tag='glasses')
    a.add('head', pen([(112, -430, 0), (158, -444, 0)], closed=False), 'capi_glass', stroke=6, tag='glasses')

    # ---- the mandarin on the head
    a.add('fruit', oval(46, -497, 34, 7), 'capi_nose', clip='head', a=0.25)
    a.add('fruit', pen([(12, -560, 30), (80, -562, 30), (84, -500, 30), (10, -498, 30)]), 'fruit', name='fruit')
    a.add('fruit', pen([(0, -520), (46, -500), (95, -524), (95, -480, 0), (0, -480, 0)]), 'fruit_shade', clip='fruit', a=0.8)
    a.add('fruit', oval(30, -544, 11, 6, -30), 'fruit_light', a=0.9)
    for dx, dy in ((58, -538), (66, -524), (50, -520)):
        a.add('fruit', oval(dx, dy, 2, 2), 'fruit_shade')
    a.add('leaf', pen([(46, -562, 0), (46, -572, 0)], closed=False), 'leaf_dark', stroke=5)
    a.add('leaf', pen([(46, -568, 2), (64, -592, 14), (92, -586, 3), (74, -564, 12)]), 'leaf', name='leaf')
    a.add('leaf', pen([(48, -568, 0), (88, -585, 0)], closed=False), 'leaf_dark', stroke=2.5, clip='leaf')

    # ---- arms last: soft two-bone limbs in the fur colour, then the paws
    a.limb('arm_l', 'body', (-84, -204), 'hand_l', 58, 56, (25, 22, 19), F, bend=-1.0, rest=(56, 90), shade=FS, skin=True)
    _hand(a, 'hand_l', 1)
    a.limb('arm_r', 'body', (92, -206), 'hand_r', 66, 62, (25, 22, 19), F, bend=1.0, rest=(-18, 44), shade=FS, skin=True)
    _hand(a, 'hand_r', -1)
    return a


ART = build()
STRUM = (-4.0, -8.0)                      # where the strumming paw rests, along the ukulele
FRET = (112.0, -4.0)                      # where the other paw holds the neck

REST = {'hand_l': dict(rot=20), 'hand_r': dict(rot=-60)}
POSES = {
    'rest': REST,
    'happy': blend(REST, {'body': dict(rot=-2, bend=-5), 'head': dict(rot=10, dy=-6), 'keys': {'happy': 1.0, 'open': 0.55, 'wide': 0.6},
                          'brow_l': dict(dy=-8, rot=-8), 'brow_r': dict(dy=-10, rot=8), 'ear_l': dict(rot=-14), 'ear_r': dict(rot=14),
                          'fruit': dict(rot=-8), 'scarf_tail': dict(rot=12)}, 1.0),
    'wave': blend(REST, {'body': dict(rot=3, bend=8), 'head': dict(rot=-14), 'free': {'arm_r': 1.0}, 'hands': {'arm_r': (186, -322)},
                         'hand_r': dict(rot=10), 'keys': {'open': 0.8, 'wide': 0.3, 'happy': 0.4}, 'brow_l': dict(dy=-8),
                         'brow_r': dict(dy=-12), 'uke': dict(rot=-14, dx=-8, dy=10), 'fruit': dict(rot=10),
                         'scarf_tail': dict(rot=-14), 'pupil_l': dict(dx=8, dy=-3), 'pupil_r': dict(dx=9, dy=-3)}, 1.0),
    'sing': blend(REST, {'body': dict(rot=-4, bend=-13, sy=1.03), 'head': dict(rot=-12, dy=-4), 'keys': {'open': 1.0, 'blink': 1.0, 'tongue': 0.6},
                         'brow_l': dict(dy=-14, rot=-14), 'brow_r': dict(dy=-16, rot=14), 'ear_l': dict(rot=-10), 'ear_r': dict(rot=10),
                         'foot_r': dict(dy=-16, rot=-22), 'fruit': dict(rot=14, dx=4), 'scarf_tail': dict(rot=24)}, 1.0),
    'oops': blend(REST, {'body': dict(rot=2, bend=5, sy=0.94, sx=1.04), 'head': dict(rot=7, dy=10), 'keys': {'round': 1.0, 'sad': 0.9},
                         'brow_l': dict(dy=-4, rot=-20), 'brow_r': dict(dy=-6, rot=20), 'ear_l': dict(rot=26), 'ear_r': dict(rot=-26),
                         'fruit': dict(dx=30, dy=-46, rot=50), 'leaf': dict(rot=30), 'pupil_l': dict(dx=6, dy=-14),
                         'pupil_r': dict(dx=7, dy=-16), 'free': {'arm_r': 1.0, 'arm_l': 1.0},
                         'hands': {'arm_r': (176, -150), 'arm_l': (-172, -140)}, 'hand_r': dict(rot=40), 'hand_l': dict(rot=-40),
                         'uke': dict(rot=18, dy=18)}, 1.0),
    'lean': blend(REST, {'body': dict(rot=7, bend=20), 'head': dict(rot=-26), 'foot_l': dict(dy=-22, rot=24, dx=-10),
                         'keys': {'happy': 1.0, 'wide': 1.0, 'open': 0.3}, 'fruit': dict(rot=-16), 'scarf_tail': dict(rot=-30),
                         'ear_l': dict(rot=12), 'ear_r': dict(rot=-8), 'pupil_l': dict(dx=-9), 'pupil_r': dict(dx=-10)}, 1.0),
}
FOLLOWERS = (('ear_l', 0.9, 5.0), ('ear_r', 0.9, 5.4), ('tuft', 0.7, 6.0), ('fruit', 0.6, 3.2), ('leaf', 1.4, 4.2),
             ('scarf_tail', 1.6, 2.6))


def _add(pose, part, **kw):
    d = dict(pose.get(part, {}))
    for k, v in kw.items():
        d[k] = d.get(k, 1.0 if k in ('sx', 'sy') else 0.0) + v
    pose[part] = d


class Capi:
    """Capi performing: a pose function of time, plus what a living thing adds by itself (breath, blinks, parts
    that trail behind the head, paws that stay on the ukulele unless the pose frees them)"""

    def __init__(self, pose_fn, blinks=True):
        from motionkit.rig import Follow
        self.fn = pose_fn
        self.blinks = blinks
        self.lag = {n: Follow(self._swing, freq=f, zeta=0.35) for n, g, f in FOLLOWERS}

    def _swing(self, t):
        p = self.fn(t)
        b = p.get('body', {})
        return b.get('rot', 0.0) + b.get('bend', 0.0) + p.get('head', {}).get('rot', 0.0)

    def pose(self, t):
        """the full pose at t"""
        p = dict(self.fn(t))
        keys = dict(p.get('keys', {}))
        keys['breath'] = keys.get('breath', 0.0) + 0.5 + 0.5 * math.sin(t * 2.1)
        if self.blinks:
            for k in range(int(t / 2.7) + 2):
                tb = 1.3 + k * 2.7 + 0.6 * math.sin(k * 12.9)
                u = (t - tb) / 0.28
                if 0.0 < u < 1.0:
                    keys['blink'] = max(keys.get('blink', 0.0), smooth(min(u / 0.4, 1.0)) * (1.0 - smooth(max(u - 0.5, 0.0) / 0.5)))
        p['keys'] = {k: min(max(v, -0.2), 1.25) for k, v in keys.items()}
        _add(p, 'head', dy=-2.0 * math.sin(t * 2.1 - 0.6))
        now = self._swing(t)
        for n, g, f in FOLLOWERS:
            _add(p, n, rot=(self.lag[n].at(t) - now) * g)
        a = math.radians(UKE[2])
        L = ART._local('uke', p)
        hands = dict(p.get('hands', {}))
        free = p.get('free', {})
        for arm, (ux, uy) in (('arm_l', (STRUM[0], STRUM[1] + 16.0 * p.get('strum', 0.0))), ('arm_r', FRET)):
            q = uke_pt(ux, uy)
            on = (L[0, 0] * q[0] + L[0, 1] * q[1] + L[0, 2], L[1, 0] * q[0] + L[1, 1] * q[1] + L[1, 2])
            w = free.get(arm, 0.0)
            off = hands.get(arm, on)
            hands[arm] = (on[0] * (1 - w) + off[0] * w, on[1] * (1 - w) + off[1] * w)
        p['hands'] = hands
        return p

    def draw(self, cv, t, x, y, s=1.0):
        """paint Capi at t with the feet at (x, y)"""
        ART.draw(cv, self.pose(t), x, y, s)


def main():
    """the review sheets: the mascot whole, its drawing (every path and point), and the poses"""
    import argparse
    import cairo
    import numpy as np
    from motionkit import rig
    from lab_util import palette
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument('out', nargs='?', default='out/capi', help='where the sheets go: <out>.png and so on')
    out = ap.parse_args().out
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    pal = palette()

    def page(w, h):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*pal['bg'][:3])
        c.paint()
        return s, c, rig.CairoCanvas(c, pal)
    s, c, cv = page(1500, 760)
    rest = Capi(lambda t: REST, blinks=False).pose(0.0)
    ART.draw(cv, rest, 330, 700, 1.1)
    W = ART.solve(rest, 1090, 700, 1.1)
    for it in ART.items:                                             # the drawing: every outline and every point
        if it['kind'] != 'shape':
            continue
        sh = ART._shape(it, rest, W)
        cv.stroke(sh, 'ink', 1.2, 0.85)
        i = 0
        for op in sh.ops:
            n = {'M': 1, 'L': 1, 'C': 3, 'Z': 0}[op]
            if op == 'C':
                x, y = sh.pts[i + 2]
                c.arc(x, y, 2.4, 0, 7)
                c.set_source_rgb(0.95, 0.3, 0.2)
                c.fill()
            i += n
    s.write_to_png(out + '-drawing.png')
    s, c, cv = page(1500, 760)
    for i, wear in enumerate(((), ('glasses',), ('vest',), ('glasses', 'vest'))):
        ART.draw(cv, dict(Capi(lambda t: POSES['lean' if i == 3 else 'rest'], blinks=False).pose(9.0), wear=set(wear)), 190 + 372 * i, 700, 0.66)
    s.write_to_png(out + '-wear.png')
    names = list(POSES)
    s, c, cv = page(330 * len(names), 420)
    for i, n in enumerate(names):
        ART.draw(cv, Capi(lambda t, n=n: POSES[n], blinks=False).pose(9.0), 165 + 330 * i, 395, 0.6)
        cv.text(n, 16 + 330 * i, 30, 20, 'muted', 'l')
    s.write_to_png(out + '-poses.png')
    print(ART.count())


if __name__ == '__main__':
    main()
