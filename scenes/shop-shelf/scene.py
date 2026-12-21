"""Shop shelf: an aisle of shelving full of generic goods with blank price tags, a hanging banner, strip lights.

The film stands a shopper on `shopper` and a queue on `queue_1` .. `queue_3` (feet), writes its prices into `tags`
(boxes) and its offer into `banner` (box). dial 0: fully stocked, calm. dial 1: the shelves stripped bare, the
banner swinging, the lights flickering. Anchors: shopper, queue_1, queue_2, queue_3, tags [boxes], tag (the first
one), banner (box), person_h.
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, glow, come

STANDINS = {'shopper': 'stand'}


def _units():
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.8, H * 0.46
        return fl, ph, [(W * (0.17 + 0.33 * i), fl, W * 0.31, ph * 1.3, 4, i + 1) for i in range(3)]
    fl, ph = H * 0.72, H * 0.27
    return fl, ph, [(W * (0.26 + 0.5 * i), fl, W * 0.47, ph * 1.55, 5, i + 1) for i in range(2)]


def _tags(x, y, w, h, rows):
    x0 = x - w / 2
    rh = (h - w * 0.04) / rows
    out = []
    for i in range(rows):
        by = y - h + w * 0.02 + (i + 1) * rh - rh * 0.14
        gw = w * 0.92 / 3
        out += [(x0 + w * 0.04 + g * gw + gw * 0.2, by + rh * 0.015, gw * 0.5, rh * 0.11) for g in range(3)]
    return out


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    fl, ph, units = _units()
    tags = [b for (x, y, w, h, rows, _) in units for b in _tags(x, y, w, h, rows)]
    if landscape():
        A = {'shopper': (W * 0.36, fl + H * 0.1), 'queue_1': (W * 0.62, fl + H * 0.12), 'queue_2': (W * 0.76, fl + H * 0.12),
             'queue_3': (W * 0.9, fl + H * 0.12), 'banner': (W * 0.3, H * 0.035, W * 0.4, H * 0.1)}
    else:
        A = {'shopper': (W * 0.3, fl + H * 0.09), 'queue_1': (W * 0.62, fl + H * 0.13), 'queue_2': (W * 0.8, fl + H * 0.16),
             'queue_3': (W * 0.4, fl + H * 0.19), 'banner': (W * 0.14, H * 0.07, W * 0.72, H * 0.09)}
    A.update({'floor': fl, 'person_h': ph, 'tags': tags, 'tag': tags[4]})
    return A


def framings():
    """camera keys: wide (the aisle), medium (one unit), close (one board), insert (one price tag)"""
    A = layout()
    fl, ph, units = _units()
    x, y, w, h, rows, _ = units[0]
    tx, ty, tw, th = A['tag']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.35, x + w * 0.2, y - h * 0.5),
            'close': fit(2.4, tx + tw / 2, ty - h / rows * 0.3),
            'insert': fit(min(5.0, C.W / (tw * 3.2)), tx + tw / 2, ty + th / 2)}


def back(ctx, t, dial=0.0, **o):
    """the back wall, strip lights, the hanging banner, the shelving with its goods and tags, the tiled floor"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    fl, ph, units = _units()
    flick = 1.0 - 0.35 * C.smooth(C.clamp(d * 2 - 1)) * (0.5 + 0.5 * math.sin(t * 9.0) * math.sin(t * 2.3))
    wall = C.mixc(tone('wall'), s.ink, 0.06 + 0.2 * d * (1.2 - flick))
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(tone('floor'), s.paper, 0.25))
        ts = ph * 0.3
        for k in range(-6, int(W / ts) + 10):
            C.line(ctx, [(k * ts, fl), (W / 2 + (k * ts - W / 2) * 1.7, H + 80)], C.alpha(s.ink, 0.08), 3)
        for k in range(1, 5):
            yy = fl + (H - fl) * (k / 4.5) ** 1.5
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.08), 3)
        # strip lights along the ceiling
        for k in range(3 if landscape() else 2):
            lx = W * (k + 0.5) / (3 if landscape() else 2)
            C.rect(ctx, lx - W * 0.1, -6, W * 0.2, H * 0.018, C.mixc(s.muted, s.paper, 0.5 + 0.5 * flick), 6)
            glow(ctx, lx, H * 0.01, W * 0.22, s.paper, 0.22 * flick)
    for (x, y, w, h, rows, seed) in units:
        props.shelf_unit(ctx, x, y, w, h, rows=rows, stock=1.0 - C.smooth(d), seed=seed)
    # the banner on two cords, swinging more as things get out of hand
    bx, by, bw, bh = A['banner']
    sw = (0.012 + 0.05 * d) * C.wob(t, 0.22)
    with C.at(ctx, bx + bw / 2, -H * 0.02, rot=sw):
        for q in (-0.4, 0.4):
            C.line(ctx, [(q * bw, 0), (q * bw, by + H * 0.02 + 4)], C.mixc(s.ink, s.muted, 0.4), 4)
        look.block(ctx, lambda: C.rrect(ctx, -bw / 2, by + H * 0.02, bw, bh, bh * 0.12), s.col(o.get('banner_col', 'accent')), shadow=False)


def front(ctx, t, dial=0.0, **o):
    """what the rush leaves on the floor: boxes dropped in the aisle, more of them with the dial"""
    W, H = C.W, C.H
    A = layout()
    d = C.clamp(dial)
    ph = A['person_h']
    with C.bleed():
        for i in range(4):
            k = C.out_back(come(d, (1.5 + i * 0.45) / 3.4, 0.12))
            if k > 0.01:
                bx = W * (0.08 + 0.27 * i + 0.05 * math.sin(i * 5))
                by = H * (0.985 + 0.012 * (i % 2))
                with C.grow_from(ctx, bx, by, k):
                    props.parcel(ctx, bx, by, ph * (0.3 + 0.05 * (i % 2)), rot=0.12 * math.sin(i * 3.1), label=False)
