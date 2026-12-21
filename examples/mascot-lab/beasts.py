"""Beasts: animals grown whole, each from one body with whatever its kind has on it: two long legs, four, six, eight, twenty,
wings, a tail, eight arms. Nobody says which leg is painted when: every part has a place in space, and what is nearest is
what is seen (`motionkit.anatomy`). So a new animal is only its forms, and it can face any way and walk from the start.

A pose is `yaw` (which way it faces), `walk` (how many steps it has made), `go` (0 stands, 1 walks), `t` (seconds, for what never
rests: a breath, a tail), and `blink` (0..1). Space: f ahead, l to the side, y as drawn (up is negative, the ground is 0).

    python examples/mascot-lab/beasts.py out/beasts.png        # every beast from twelve sides, and the layer check
    python examples/mascot-lab/beasts.py --check
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..')))
from motionkit.anatomy import Plate, Tube, gait, grown, leg, mix, spot, step, swing, toes, wrong_layers  # noqa: E402
from motionkit.drawn import oval, pen  # noqa: E402
from motionkit.turn import View, ramp  # noqa: E402

wave = lambda t, every, at=0.0: math.sin(math.tau * (t / every + at))      # noqa: E731


def _feet(p, n, stride, lift, kind='walk'):
    """where each of n pairs of feet is in its step: [((ahead, up) left, right), ...]"""
    go, out = p.get('go', 0.0), []
    for pair in gait(n, kind):
        out.append([tuple(go * v for v in step(p.get('walk', 0.0) + ph, stride, lift)) for ph in pair])
    return out


def _far(p, l, a, b, k=0.6):
    """a colour a little darker on the far side"""
    return mix(a, b, k * ramp(-View(p.get('yaw', 0.0)).depth(0.0, l), -14.0, 40.0))


def _lid(w, h, p, colour, turn=0.0):
    """an eyelid that comes down over an eye drawn round 0,0"""
    y = -h - 4 + (2 * h + 8) * p.get('blink', 0.0)
    return pen([(-w - 4, -h - 30, 0), (w + 4, -h - 30, 0), (w + 4, y + turn, 0), (0, y + 3, None), (-w - 4, y - turn, 0)]), colour, 1.0, None


def flamingo(p):
    """two long legs whose ankles bend backward, a neck like an S, a beak that breaks downward"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    bob = -5.0 * go * abs(wave(p.get('walk', 0.0), 1.0)) + 1.5 * wave(t, 3.0)
    legs = []
    for sg, (fx, up) in zip((-1, 1), _feet(p, 1, 96.0, 44.0)[0]):
        l = sg * 18.0
        foot = (-6 + fx, l, -7 + up)
        c = _far(p, l, 'flam_leg', 'flam_leg_far', 0.8)
        web = toes(foot, 0.0, (-36, 36, 0), 34, 6.0, c, y=-5.0 + up)
        for k in web:
            swing(k, foot, -1.0 * up)
        legs.append(leg((-2, sg * 15, -232 + bob), foot, 118.0, 116.0, (-1, 0, 0.1), (15, 7.5, 6), c, bands=[(0.44, 0.56, 'flam_deep')], kids=web))
    sway = 5.0 * wave(t, 2.6) + 9.0 * go * wave(p.get('walk', 0.0), 0.5)
    neck = [(40, 0, -284 + bob), (90, 0, -318 + bob), (66 + 0.4 * sway, 0, -392 + bob), (84 + sway, 0, -452 + bob)]
    h = (98 + sway, 0, -462 + bob)
    eye = [spot(h, 25, sg * 72, 14, [(oval(0, 0, 8, 8.5), 'flam_eye', 1.0, None), (oval(1, 0, 4.4, 5), 'pupil', 1.0, None),
                                     (oval(-1, -2, 1.7, 1.7), 'paper', 1.0, None), _lid(8, 8, p, 'flam')]) for sg in (-1, 1)]
    beak = Tube([(h[0] + 14, 0, h[2] + 1), (h[0] + 44, 0, h[2] + 6), (h[0] + 58, 0, h[2] + 34)], (15, 12, 4.5), 'flam_beak', bands=[(0.62, 1.0, 'pupil')])
    head = Tube([h, (h[0] + 5, 0, h[2] + 2)], (25, 22), 'flam', kids=eye + [beak])
    wing = pen([(-34, -4, 26), (30, -14, 26), (34, 60, 34), (4, 132, 14), (-26, 84, 40)])
    folds = [(pen([(x, 20, 0), (x + 4, 60 + 1.2 * abs(x), None), (x - 2, 96 - 0.6 * abs(x), 0)], closed=False), 'flam_deep', 0.7, 4.0) for x in (-14, 6, 22)]
    flap = 4.0 * wave(t, 3.0, 0.2)
    wings = [Plate((40, sg * 48, -272 + bob), (0.98, -sg * 0.06, -0.12 + 0.01 * flap), (-0.12, -sg * 0.22, 0.95), [(wing, 'flam_wing', 1.0, None)] + folds, thick=16.0) for sg in (-1, 1)]
    tail = [Tube([(-60, 0, -262 + bob), (-108, 9 * i, -246 + bob), (-140, 17 * i, -222 + bob + 4 * abs(i))], (22, 15, 4), 'flam_wing' if i else 'flam_deep') for i in (-1, 1, 0)]
    return Tube([(-52, 0, -258 + bob), (0, 0, -266 + bob), (44, 0, -276 + bob)], (36, 54, 34), 'flam', under=('flam_deep', 0.22),
                kids=legs + wings + tail + [Tube(neck, (30, 17, 14, 16), 'flam', kids=[head])])


def fox(p):
    """four legs in dark socks, a pointed muzzle, tall ears, a tail as big as the body"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    bob = -4.0 * go * abs(wave(p.get('walk', 0.0), 1.0)) + 1.5 * wave(t, 2.8)
    kids = []
    for (hip_f, foot_f, bend), pair in zip(((62, 62, (-1, 0, 0)), (-66, -76, (1, 0, 0))), _feet(p, 2, 78.0, 26.0)):
        for sg, (fx, up) in zip((-1, 1), pair):
            l = sg * 27.0
            foot = (foot_f + fx, l, -11 + up)
            paw = Tube([foot, (foot[0] + 15, l, -10 + up)], (11.5, 11), 'fox_sock')
            kids.append(leg((hip_f, sg * 22, -128 + bob), foot, 60.0, 62.0, bend, (27, 15, 11), _far(p, l, 'fox', 'fox_shade'), bands=[(0.6, 1.0, 'fox_sock')], kids=[paw]))
    nod = 3.0 * wave(t, 3.4) + 4.0 * go * wave(p.get('walk', 0.0), 0.5, 0.2)
    h = np3(116, 0, -240 + bob + nod)
    ears = [Tube([h + (-14, sg * 28, -30), h + (-20, sg * 38, -66), h + (-20, sg * 42, -96)], (23, 15, 3.5), 'fox', bands=[(0.66, 1.0, 'fox_sock')],
                 kids=[Plate(h + (4, sg * 33, -44), (-0.22, sg * 0.2, -0.95), (0, 1, 0), [(pen([(-12, 6, 6), (12, 6, 6), (0, -34, 4)]), 'fox_cream', 1.0, None)], thick=3.0, flush=True)]) for sg in (-1, 1)]
    cheek = [Tube([h + (18, sg * 24, 16), h + (4, sg * 42, 26)], (27, 11), 'fox_cream') for sg in (-1, 1)]
    nose = Tube([h + (86, 0, 9), h + (90, 0, 10)], (9.5, 8), 'pupil', gloss=None)
    muzzle = Tube([h + (30, 0, 3), h + (62, 0, 6), h + (82, 0, 10)], (22, 12.5, 8), 'fox', kids=[nose])
    chin = Tube([h + (26, 0, 21), h + (58, 0, 20), h + (78, 0, 18)], (30, 17, 9), 'fox_cream')
    eyes = [spot(h, 50, sg * 40, 14, [(oval(0, 0, 9, 11.5, sg * 12), 'pupil', 1.0, None), (oval(-2.5, -4, 3, 3.4), 'paper', 1.0, None), _lid(9, 11.5, p, 'fox_shade')]) for sg in (-1, 1)]
    head = Tube([h + (-8, 0, 0), h + (4, 0, 2)], (48, 48), 'fox', kids=ears + cheek + [chin, muzzle] + eyes)
    neck = Tube([(70, 0, -162 + bob), (96, 0, -206 + bob + 0.5 * nod)], (44, 36), 'fox', under=('fox_cream', 0.55, (0.8, 0)), kids=[head])
    s = 34.0 * wave(t, 1.9)
    tail = Tube([(-84, 0, -158 + bob), (-138, 0.25 * s, -178 + bob), (-186, 0.7 * s, -232 + bob), (-196, 1.1 * s, -300 + bob)], (24, 27, 36, 9), 'fox',
                under=('fox_shade', 0.25), bands=[(0.72, 1.0, 'fox_cream')])
    return Tube([(-70, 0, -152 + bob), (0, 0, -148 + bob), (66, 0, -156 + bob)], (47, 43, 50), 'fox', under=('fox_cream', 0.34, (0.3, 0)), kids=kids + [tail, neck])


def dragon(p):
    """four legs, two wings, a tail with a spade on it, spikes down the back, horns"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    bob = -5.0 * go * abs(wave(p.get('walk', 0.0), 1.0)) + 2.0 * wave(t, 2.4)
    kids = []
    for (hip_f, foot_f, bend, r), pair in zip(((46, 54, (-1, 0, 0), (28, 20, 15)), (-52, -50, (1, 0, 0), (36, 22, 16))), _feet(p, 2, 64.0, 26.0)):
        for sg, (fx, up) in zip((-1, 1), pair):
            l = sg * 42.0
            foot = (foot_f + fx, l, -15 + up)
            claws = toes(foot, 0.0, (-30, 30, 0), 20, 8.0, _far(p, l, 'drag', 'drag_shade'), claw=('drag_horn', 9.0, 5.0), y=-9.0 + up)
            kids.append(leg((hip_f, sg * 32, -104 + bob), foot, 46.0, 48.0, bend, r, _far(p, l, 'drag', 'drag_shade'), kids=claws))
    nod = 4.0 * wave(t, 3.1) + 4.0 * go * wave(p.get('walk', 0.0), 0.5, 0.25)
    h = np3(106, 0, -262 + bob + nod)
    horns = [Tube([h + (-18, sg * 26, -36), h + (-40, sg * 36, -66), h + (-50, sg * 34, -92)], (12, 8, 2.5), 'drag_horn', bands=[(0.3, 0.42, 'drag_belly'), (0.6, 0.7, 'drag_belly')]) for sg in (-1, 1)]
    ears = [Tube([h + (-20, sg * 44, -14), h + (-38, sg * 74, -26)], (13, 3), 'drag_wing') for sg in (-1, 1)]
    nostril = [Tube([h + (80, sg * 12, 0), h + (83, sg * 13, 0)], 4.4, 'drag_deep') for sg in (-1, 1)]
    snout = Tube([h + (28, 0, 14), h + (62, 0, 14)], (36, 28), 'drag', under=('drag_belly', 0.8, (0.2, 0)), kids=nostril)
    eyes = [spot(h, 54, sg * 48, 16, [(oval(0, 0, 15, 17), 'paper', 1.0, None), (oval(sg * -2, 1, 10.5, 13), 'drag_eye', 1.0, None), (oval(sg * -2, 1, 4, 11), 'pupil', 1.0, None),
                                      (oval(-5, -6, 3.6, 3.8), 'paper', 1.0, None), _lid(15, 17, p, 'drag_shade', 3.0 * sg)]) for sg in (-1, 1)]
    grin = Tube([h + (50, -33, 22), h + (79, -22, 27), h + (89, 0, 27), h + (79, 22, 27), h + (50, 33, 22)], 2.4, 'drag_deep')
    snout.kids.append(grin)
    head = Tube([h + (-6, 0, 0), h + (6, 0, 4)], (52, 50), 'drag', kids=horns + ears + [snout] + eyes)
    neck = Tube([(44, 0, -160 + bob), (78, 0, -202 + bob), (98, 0, -236 + bob + 0.6 * nod)], (48, 36, 34), 'drag', under=('drag_belly', 0.5, (0.8, 0)), kids=[head])
    spike = pen([(-15, 10, 3), (15, 10, 3), (-7, -24, 4)])
    spikes = [Plate((f, 0, y + bob), (-0.2 * c, 0, -1), (1, 0, c * 0.4), [(spike.scaled(k) if hasattr(spike, 'scaled') else spike, 'drag_wing', 1.0, None)])
              for f, y, c, k in ((52, -218, 0.9, 1), (22, -211, 0.2, 1), (-14, -206, 0.0, 1), (-52, -198, -0.5, 1), (-88, -172, -1.2, 1))]
    f = 0.5 + 0.5 * wave(t, 1.3)
    web = pen([(-8, 0, 6), (8, 2, 6), (66, -66, 0), (44, -84, None), (40, -128, 0), (8, -122, None), (-22, -160, 0), (-30, -80, None)])
    bone = [(pen([(-6, -40, 0), q], closed=False), 'drag_shade', 0.8, 4.0) for q in ((38, -124, 0), (62, -64, 0))]
    wings = []
    for sg in (-1, 1):                                                 # an arm with a finger's claw, and the skin that hangs on it
        root, up, across = np3(2, sg * 36, -196 + bob), np3(-0.34, sg * (0.5 + 0.4 * f), -0.84 + 0.5 * f), np3(-0.66, sg * (0.5 - 0.3 * f), 0.24 + 0.3 * f)
        wings.append(Tube([root + up * y + across * x for x, y in ((4, -8), (-18, 84), (-22, 158))], (10, 7, 2.5), 'drag_shade',
                          kids=[Plate(root, up, across, [(web, 'drag_wing', 1.0, None)] + bone, thick=-11.0)]))
    s = 30.0 * wave(t, 2.2)
    tip = np3(-228, 1.1 * s, -128 + bob * 0.5)
    spade = Tube([tip + (4, 0, 4), tip + (-13, 0.3 * s, -10), tip + (-44, 0.8 * s, -40)], (6, 17, 2), 'drag_wing')
    tail = Tube([(-84, 0, -126 + bob), (-140, 0.3 * s, -92 + bob), (-196, 0.8 * s, -96 + bob), tip], (44, 27, 15, 7), 'drag', under=('drag_belly', 0.35, (0.1, 0)), kids=[spade])
    return Tube([(-52, 0, -134 + bob), (0, 0, -142 + bob), (44, 0, -152 + bob)], (62, 62, 54), 'drag', under=('drag_belly', 0.38, (0.3, 0)), kids=kids + [tail, neck] + spikes + wings)


def ladybird(p):
    """six legs in two threes, a dome with dots, feelers"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    bob = -2.0 * go * abs(wave(p.get('walk', 0.0), 0.5)) + 1.5 * wave(t, 2.2)
    kids = []
    for (hip_f, foot_f, out), pair in zip(((44, 84, 112), (0, 4, 130), (-44, -80, 116)), _feet(p, 3, 46.0, 22.0, 'trot')):
        for sg, (fx, up) in zip((-1, 1), pair):
            foot = (foot_f + fx, sg * out, -5 + up)
            kids.append(leg((hip_f, sg * 42, -40 + bob), foot, 54.0, 60.0, (0.2 * hip_f / 44.0, sg * 0.5, -1), (10, 8, 5.5), _far(p, sg * 60.0, 'lady_leg', 'lady_leg_far', 0.8)))
    h = np3(92, 0, -78 + bob)
    look = 6.0 * wave(t, 3.7)
    feel = [Tube([h + (18, sg * 14, -30), h + (30, sg * 26, -74 + 0.4 * look * sg), h + (52, sg * 42, -92 + look * sg)], (4.5, 4, 3.6), 'lady_leg',
                 kids=[Tube([h + (52, sg * 42, -92 + look * sg)], 8.0, 'lady_leg')]) for sg in (-1, 1)]
    eyes = [spot(h, 42, sg * 42, 20, [(oval(0, 0, 15, 18), 'paper', 1.0, None), (oval(sg * -2.5, 2, 8, 10), 'pupil', 1.0, None), (oval(sg * -2.5 - 2.5, -2, 2.8, 3), 'paper', 1.0, None),
                                      _lid(15, 18, p, 'lady_leg_far')]) for sg in (-1, 1)]
    smile = spot(h, 42, 0, -18, [(pen([(-14, -5, 0), (14, -5, 0), (10, 8, 6), (-10, 8, 6)]), 'lady_leg', 0.01, None),
                                 (pen([(-11, -3, 0), (0, 5, None), (11, -3, 0)], closed=False), 'paper', 1.0, 3.5)])
    head = Tube([h + (-8, 0, 0), h + (4, 0, 2)], (42, 40), 'lady_leg', kids=feel + eyes + [smile])
    B = [((-44, 0, -92 + bob), 66), ((4, 0, -98 + bob), 76), ((44, 0, -88 + bob), 60)]
    dots = [spot(B[i][0], B[i][1], az, el, [(oval(0, 0, r, r), 'lady_leg', 1.0, None)], thick=6.0) for i, az, el, r in
            ((1, 78, 34, 17), (1, -78, 34, 17), (2, 58, 48, 13), (2, -58, 48, 13), (0, 128, 34, 15), (0, -128, 34, 15), (0, 104, 4, 10), (0, -104, 4, 10))]
    ridge = lambda f: min(q[2] - math.sqrt(max(r * r - (f - q[0]) ** 2, 0.0)) for q, r in B if abs(f - q[0]) <= r)      # noqa: E731
    seam = Tube([(f, 0, ridge(f) + 1.0) for f in range(78, -106, -12)], 3.0, 'lady_deep')      # the line between its wing cases
    return Tube([q for q, _ in B], [r for _, r in B], 'lady', under=('lady_deep', 0.3), gloss=('paper', 0.28), kids=kids + dots + [seam, head])


def spider(p):
    """eight legs, a big soft abdomen behind a small front, four eyes"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    bob = -4.0 * go * abs(wave(p.get('walk', 0.0), 0.5)) + 3.0 * wave(t, 2.6)
    kids = []
    for i, (around, pair) in enumerate(zip((32, 68, 108, 146), _feet(p, 4, 50.0, 30.0, 'trot'))):
        for sg, (fx, up) in zip((-1, 1), pair):
            a = math.radians(around)
            foot = (24 + 168 * math.cos(a) + fx, sg * 168 * math.sin(a), -5 + up)
            c = _far(p, sg * 60.0, 'spid_leg', 'spid_far', 1.0)
            kids.append(leg((24 + 26 * math.cos(a), sg * 30 * math.sin(a), -96 + bob), foot, 104.0, 122.0, (0.3 * math.cos(a), sg * 0.3 * math.sin(a), -1), (13, 9, 5), c,
                            bands=[(0.7, 0.82, 'spid_band')]))
    h = np3(38, 0, -104 + bob)
    eyes = []
    for sg in (-1, 1):
        eyes.append(spot(h, 46, sg * 27, 12, [(oval(0, 0, 16, 17), 'paper', 1.0, None), (oval(sg * -2, 1.5, 9.5, 10.5), 'pupil', 1.0, None), (oval(sg * -2 - 3, -2.5, 3.2, 3.4), 'paper', 1.0, None), _lid(16, 17, p, 'spid')]))
        eyes.append(spot(h, 46, sg * 66, 34, [(oval(0, 0, 8, 8.5), 'paper', 1.0, None), (oval(sg * -1, 1, 4.6, 5), 'pupil', 1.0, None), _lid(8, 8.5, p, 'spid')]))
    fangs = [Tube([h + (40, sg * 9, 20), h + (46, sg * 8, 37)], (6, 2.5), 'paper') for sg in (-1, 1)]
    ab = np3(-74, 0, -138 + 1.4 * bob)
    marks = [spot(ab, 76, az, el, [(oval(0, 0, r, 0.7 * r), 'spid_band', 1.0, None)], thick=5.0) for az, el, r in ((180, 62, 22), (180, 34, 17), (180, 10, 12), (0, 84, 18))]
    back = Tube([(-30, 0, -112 + 1.2 * bob), ab], (34, 76), 'spid', under=('spid_deep', 0.3), gloss=('paper', 0.12), kids=marks)
    return Tube([h + (-10, 0, 0), h], (44, 46), 'spid', under=('spid_deep', 0.25), kids=kids + eyes + fangs + [back])


def octopus(p):
    """eight arms round a soft head: no bones, no front legs, no back legs"""
    t, go = p.get('t', 0.0), p.get('go', 0.0)
    bob = 6.0 * wave(t, 2.8)
    arms = []
    for i in range(8):
        a = math.radians(22.5 + 45.0 * i)
        ph = t / 2.8 + i / 8.0
        w, curl = 14.0 * math.sin(math.tau * ph), 16.0 * math.sin(math.tau * (ph + 0.25)) + 10.0 * go * math.sin(math.tau * (p.get('walk', 0.0) + i / 8.0))
        d, s = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        P = [(d[0] * r + s[0] * k, d[1] * r + s[1] * k, y) for r, k, y in
             ((30, 0, -92 + bob), (74, 0.2 * w, -50 + 0.5 * bob), (118, 0.7 * w, -16), (158, 1.5 * w, -16 - 0.3 * abs(curl)), (172, 2.4 * w, -46 - curl))]
        arms.append(Tube(P, (34, 31, 21, 12, 5), mix('octo', 'octo_deep', 0.55 * ramp(-View(p.get('yaw', 0.0)).depth(d[0] * 100, d[1] * 100), 0.0, 90.0)), under=('octo_belly', 0.22, (0.0, 0.0))))
    top = np3(-14, 0, -210 + bob)
    eyes = [spot((14, 0, -150 + bob), 66, sg * 38, 16, [(oval(0, 0, 22, 23), 'paper', 1.0, None), (pen([(-15, -7, 8), (15, -7, 8), (15, 9, 8), (-15, 9, 8)]), 'pupil', 1.0, None),
                                                           (oval(-6, -3, 4, 4), 'paper', 1.0, None), _lid(22, 23, p, 'octo')]) for sg in (-1, 1)]
    mouth = spot((14, 0, -150 + bob), 66, 0, -10, [(oval(0, 0, 9, 8 + 2.5 * wave(t, 2.8)), 'octo_deep', 1.0, None)])
    dots = [spot(top, 82, az, el, [(oval(0, 0, r, r), 'octo_belly', 0.8, None)], thick=5.0) for az, el, r in ((30, 48, 13), (-20, 62, 9), (-64, 36, 11), (110, 40, 14), (170, 30, 12), (-140, 50, 15), (62, 22, 7))]
    return Tube([(0, 0, -106 + bob), (14, 0, -150 + bob), top], (52, 66, 82), 'octo', under=('octo_deep', 0.18), gloss=('paper', 0.22), kids=arms + eyes + [mouth] + dots)


def centipede(p):
    """twenty legs on a body that winds: a wave of steps runs along it"""
    t, go, w = p.get('t', 0.0), p.get('go', 0.0), p.get('walk', 0.0)
    n = 11
    mid = lambda u: np3(190 - 380 * u, 34.0 * math.sin(math.tau * (0.9 * u + 0.25 * t)) * min(1.0, 2.2 * u + 0.15), -46 - 5.0 * math.sin(math.tau * (1.6 * u - t * 0.6)))   # noqa: E731
    kids = []
    for i in range(10):
        c = mid((i + 0.6) / (n - 0.4))
        for sg in (-1, 1):
            fx, up = (go * v for v in step(w + 0.13 * i + (0.5 if sg > 0 else 0.0), 30.0, 16.0))
            col = _far(p, sg * 50.0, 'cent_leg', 'cent_leg_far', 0.8)
            kids.append(leg(c + (0, sg * 16, 8), (c[0] + fx - 4, c[1] + sg * 58, -5 + up), 34.0, 38.0, (0, sg * 0.4, -1), (7, 6, 4.5), col, bands=[(0.78, 1.0, 'cent_shoe')]))
    h = mid(0.0) + (20, 0, -20)
    feel = [Tube([h + (10, sg * 12, -26), h + (26, sg * 26, -58), h + (54, sg * 42, -64 + 5 * wave(t, 1.6, 0.25 * sg))], (4.4, 4, 3.4), 'cent_leg') for sg in (-1, 1)]
    eyes = [spot(h, 38, sg * 34, 20, [(oval(0, 0, 12, 13), 'paper', 1.0, None), (oval(sg * -1.5, 1.5, 6.4, 7.5), 'pupil', 1.0, None), (oval(sg * -1.5 - 2, -1.5, 2.3, 2.4), 'paper', 1.0, None), _lid(12, 13, p, 'cent_ring')]) for sg in (-1, 1)]
    smile = spot(h, 38, 0, -16, [(pen([(-14, -6, 0), (14, -6, 0), (10, 9, 6), (-10, 9, 6)]), 'cent', 0.01, None), (pen([(-10, -3, 0), (0, 5, None), (10, -3, 0)], closed=False), 'cent_leg', 1.0, 3.5)])
    head = Tube([h], 38, 'cent', gloss=None, kids=feel + eyes + [smile])
    return Tube([mid(i / (n - 1)) for i in range(n)], [27] * (n - 2) + [24, 15], 'cent', under=('cent_ring', 0.3), bands=[((i + 0.42) / 10, (i + 0.56) / 10, 'cent_ring') for i in range(10)], kids=kids + [head])


def np3(*v):
    """a point in space that can be added to"""
    import numpy as np
    return np.array(v, float)


KINDS = dict(flamingo=flamingo, fox=fox, dragon=dragon, ladybird=ladybird, spider=spider, octopus=octopus, centipede=centipede)
BEASTS = {n: grown(fn) for n, fn in KINDS.items()}
STRIDE = dict(flamingo=96.0, fox=78.0, dragon=64.0, ladybird=46.0, spider=50.0, octopus=40.0, centipede=30.0)      # how far each goes in a step


def check(pal, names=None):
    """from every side, standing and in the middle of a step, everything that is painted is what is nearest there"""
    bad = []
    for n in names or BEASTS:
        for i, yaw in enumerate(range(0, 360, 30)):
            p = dict(yaw=float(yaw), t=0.37 * i, walk=0.21 * i, go=float(i % 2))
            for part, (on, lost) in wrong_layers(BEASTS[n].anatomy, p, (-300, -560, 300, 60), palette=pal).items():
                if max(on, lost) > 120.0:
                    bad.append(f'{n} facing {yaw}: {part} is painted over what is nearer ({on:.0f}) or hidden though it is the nearest ({lost:.0f})')
    return bad


def main():
    """every beast from twelve sides, walking (--check: only the layer check)"""
    import argparse
    import cairo
    from motionkit import rig
    from lab_util import palette
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument('out', nargs='?', default='out/beasts.png')
    ap.add_argument('--check', action='store_true', help='run the check and draw nothing')
    ap.add_argument('--only', help='names, with commas between')
    a = ap.parse_args()
    pal, names = palette(), a.only.split(',') if a.only else list(BEASTS)
    if a.check:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(min(len(names), os.cpu_count() or 1)) as pool:
            bad = [b for part in pool.map(check, [pal] * len(names), [[n] for n in names]) for b in part]
        print('\n'.join(bad) if bad else f'beasts: {", ".join(names)}: every part is painted where it is nearest, from every side')
        sys.exit(1 if bad else 0)
    os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
    w, h, k = 260, 250, 0.46
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, w * 12, h * len(names))
    c = cairo.Context(s)
    c.set_source_rgb(*pal['bg'][:3])
    c.paint()
    cv = rig.CairoCanvas(c, pal)
    for j, n in enumerate(names):
        for i in range(12):
            BEASTS[n].draw(cv, dict(yaw=30.0 * i, t=0.3 * i, walk=0.14 * i, go=1.0), w * (i + 0.5), h * j + 232, k)
    s.write_to_png(a.out)
    print(a.out)


if __name__ == '__main__':
    main()
