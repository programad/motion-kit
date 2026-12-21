"""Living room and TV: a sofa facing the camera under a window, a TV on its cabinet to one side, a low table in front.

The film sits people on `seat_l`, `seat_m`, `seat_r` (the bottom of the chest) and puts its picture in `tv` (box).
dial 0: a tidy afternoon. dial 1: night, the blind half down, the lamp on, pictures askew, parcels by the sofa, mugs
and crumpled paper on the table: a binge. Anchors: seat_l, seat_m, seat_r, tv (box), table (x, y of its top), window
(box), floor, person_h. Options: tv_on (0..1, default 1), blank_tv is not needed: the screen is always blank; pics
(which of the two pictures hang on the wall, default (0, 1); () = a bare wall, for words set over it).
"""
import math
from motionkit import core as C, look, props, widgets as Wd
from motionkit.scenes import tone, fit, landscape, come

STANDINS = {'seat_m': 'bust'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl = H * 0.76
        A = {'floor': fl, 'sofa': (W * 0.36, fl, W * 0.5), 'tvu': (W * 0.835, fl, W * 0.22), 'win': (W * 0.2, H * 0.27, W * 0.2, H * 0.3),
             'lamp': (W * 0.655, fl), 'plant': (W * 0.07, fl), 'table': (W * 0.4, H * 0.9), 'table_w': W * 0.3, 'person_h': H * 0.36,
             'pics': ((W * 0.42, H * 0.2, W * 0.09, H * 0.17, 'hills'), (W * 0.52, H * 0.24, W * 0.06, H * 0.12, 'abstract'))}
    else:
        fl = H * 0.56
        A = {'floor': fl, 'sofa': (W * 0.46, fl, W * 0.8), 'tvu': (W * 0.68, H * 0.97, W * 0.5), 'win': (W * 0.33, H * 0.2, W * 0.4, H * 0.17),
             'lamp': (W * 0.93, fl), 'plant': (W * 0.14, H * 0.95), 'table': (W * 0.52, H * 0.655), 'table_w': W * 0.44, 'person_h': H * 0.24,
             'pics': ((W * 0.76, H * 0.15, W * 0.2, H * 0.1, 'hills'), (W * 0.76, H * 0.27, W * 0.14, H * 0.07, 'abstract'))}
    sx, sy, sw = A['sofa']
    h = sw * 0.36
    for name, q in (('seat_l', 0), ('seat_m', 1), ('seat_r', 2)):
        A[name] = (sx - sw * 0.39 + sw * 0.78 / 3 * (q + 0.5), sy - h * 0.42)
    tx, ty, tw = A['tvu']
    cy = ty - tw * 0.26 - tw * 0.05 - tw * 0.28
    A['tv'] = (tx - tw * 0.47, cy - tw * 0.28 + tw * 0.03, tw * 0.94, tw * 0.56 - tw * 0.07)
    wx, wy, ww, wh = A['win']
    A['window'] = (wx - ww / 2, wy - wh / 2, ww, wh)
    A['_'] = {k: A.pop(k) for k in ('win', 'pics', 'sofa', 'tvu', 'lamp', 'plant', 'table_w')}      # the scene's own geometry
    return A


def framings():
    """camera keys: wide (the room), medium (the sofa), close (the middle seat), insert (the TV)"""
    A = layout()
    sx, sy, sw = A['_']['sofa']
    tx, ty, tw, th = A['tv']
    mx, my = A['seat_m']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(max(1.2, min(1.6, C.W / (sw * 1.25))), sx, sy - A['person_h'] * 0.35),
            'close': fit(2.0, mx, my - A['person_h'] * 0.4),
            'insert': fit(max(1.2, min(C.W / (tw * 1.3), C.H / (th * 1.5))), tx + tw / 2, ty + th / 2)}


def _n(dial):
    return C.smooth(C.clamp(dial * 1.3))


def back(ctx, t, dial=0.0, **o):
    """the wall, the window with the sky of the hour, pictures, the plant, the rug, the sofa, the lamp and the TV"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    n = _n(dial)
    fl = A['floor']
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(tone('wall'), tone('night'), 0.7 * n))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(tone('wood'), s.ink, 0.1 + 0.35 * n))
        for k in range(1, 7):                                 # floorboards running toward the camera
            yy = fl + (H - fl) * (k / 7) ** 1.6
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.1), 3)
        C.rect(ctx, -300, fl - H * 0.016, W + 600, H * 0.016, C.mixc(s.paper, s.ink, 0.1 + 0.4 * n))
    wx, wy, ww, wh = A['_']['win']
    props.window(ctx, wx, wy, ww, wh, night=n, t=t, blind=0.45 * C.smooth(C.clamp(dial * 2 - 0.6)))
    for i, (px, py, pw, ph, kind) in enumerate(A['_']['pics']):
        if i not in o.get('pics', (0, 1)):
            continue
        tilt = (0.11 if i == 0 else -0.16) * C.smooth(C.clamp(dial * 1.6 - 0.3 - 0.2 * i))
        with C.at(ctx, px, py - ph / 2, rot=tilt):          # it hangs from its top edge, so it swings from there
            props.picture(ctx, 0, ph / 2, pw, ph, kind, frame=None if i == 0 else 'ink')
    sx, sy, sw = A['_']['sofa']
    with C.bleed():
        props.rug(ctx, sx, fl + (H - fl) * (0.3 if landscape() else 0.12), sw * 1.15, (H - fl) * (0.34 if landscape() else 0.1))
    px, py = A['_']['plant']
    if landscape():
        props.plant(ctx, px, py, A['person_h'] * 0.75, t=t)
    lx, ly = A['_']['lamp']
    props.floor_lamp(ctx, lx, ly, A['person_h'] * 1.45, lit=n, t=t)
    props.sofa(ctx, sx, sy, sw, cushion='accent')
    # the mess by the sofa: parcels that arrive one by one, each growing from the floor
    for i in range(3):
        k = C.out_back(come(dial, (1.4 + i * 0.5) / 3.2, 0.12))
        if k > 0.01:
            bx = sx + sw * (0.57 + 0.09 * (i % 2)) if landscape() else sx - sw * 0.34 + i * sw * 0.02
            bw = sw * (0.14 - 0.03 * i)
            by = sy + (H - fl) * 0.1 - sum(sw * (0.14 - 0.03 * j) * 0.72 for j in range(i)) if not landscape() else sy + (H - fl) * 0.08 - (i // 2) * sw * 0.1
            with C.grow_from(ctx, bx, by, k):
                props.parcel(ctx, bx, by, bw, rot=0.04 * (i - 1), shadow=i == 0)
    if landscape():
        tx, ty, tw = A['_']['tvu']
        props.tv(ctx, tx, ty, tw, on=o.get('tv_on', 1.0), t=t)
    if n > 0.01:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.shade(tone('night'), -0.5), 0.22 * n))


def front(ctx, t, dial=0.0, **o):
    """the low table in front of the sofa with what piles up on it; in a vertical film the TV and a plant stand here"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    n = _n(dial)
    x, y = A['table']
    w = A['_']['table_w']
    top = C.mixc(tone('wood'), s.paper, 0.18)
    with C.bleed():
        C.soft_shadow(ctx, x, y + w * 0.2, w * 0.6, w * 0.05, 0.25)
        for q in (-0.42, 0.42):
            C.rect(ctx, x + q * w - w * 0.02, y, w * 0.04, w * 0.22, C.mixc(tone('wood'), s.ink, 0.35))
        look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y, w, w * 0.06, w * 0.015), C.mixc(top, s.ink, 0.35 * n), shadow=False)
    # a remote always; mugs and crumpled paper with the dial
    C.rect(ctx, x + w * 0.28, y - w * 0.018, w * 0.12, w * 0.02, C.mixc(s.ink, s.muted, 0.2), w * 0.008)
    for i in range(4):
        k = C.out_back(come(dial, (1.0 + i * 0.6) / 3.6, 0.12))
        if k > 0.01:
            mx = x - w * 0.38 + i * w * 0.16
            with C.grow_from(ctx, mx, y, k):
                Wd.mug(ctx, mx, y, w * 0.1, fill=('paper', 'accent', 'soft', 'secondary')[i], t=t, steam=1.0 if i == 0 else 0.0)
    for i in range(5):
        k = C.out_back(come(dial, (1.7 + i * 0.25) / 3.0, 0.12))
        if k > 0.01:
            bx = x - w * 0.02 + i * w * 0.055
            with C.grow_from(ctx, bx, y, k):
                look.block(ctx, lambda bx=bx, i=i: C.star_path(ctx, bx, y - w * 0.022, w * 0.028, w * 0.02, 7, rot=i), C.mixc(s.paper, s.ink, 0.06), shadow=False)
    if not landscape():                                        # they stand nearer than the table, so they come last
        tx, ty, tw = A['_']['tvu']
        props.tv(ctx, tx, ty, tw, on=o.get('tv_on', 1.0), t=t)
        props.plant(ctx, *A['_']['plant'], A['person_h'] * 0.7, t=t)
