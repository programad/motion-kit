"""Late-night desk: one person at a desk by a window, a monitor turned so the camera sees the face and the screen.

dial 0: daylight, a tidy desk. dial 1: 3 AM, the window dark, the clock past three, four mugs in a row and a rash of notes,
only the monitor lights the room. Anchors: seat (where the person's chest sits, behind the desk), screen (box),
desk_y (the back edge of the desk top), top (the desk top's depth on screen: things stand between desk_y and
desk_y + top), window (box), clock, mug.
"""
import math
from motionkit import widgets as Wd
from motionkit import core as C, look
from motionkit.scenes import tone, fit as _fit, landscape as _land, glow

STANDINS = {'seat': 'bust'}             # the review sheet puts a grey person here

def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if _land():
        desk_y = H * 0.70
        mon = (W * 0.50, H * 0.30, W * 0.30, H * 0.30)
        return {'desk_y': desk_y, 'seat': (W * 0.33, desk_y + 10), 'screen': (mon[0] + 22, mon[1] + 22, mon[2] - 44, mon[3] - 44),
                'monitor': mon, 'window': (W * 0.06, H * 0.10, W * 0.24, H * 0.34), 'clock': (W * 0.88, H * 0.17),
                'mug': (W * 0.86, desk_y), 'person_h': H * 0.46, 'top': H * 0.1}
    desk_y = H * 0.72
    mon = (W * 0.42, H * 0.37, W * 0.52, H * 0.20)
    return {'desk_y': desk_y, 'seat': (W * 0.30, desk_y + 10), 'screen': (mon[0] + 20, mon[1] + 20, mon[2] - 40, mon[3] - 40),
            'monitor': mon, 'window': (W * 0.08, H * 0.08, W * 0.50, H * 0.17), 'clock': (W * 0.80, H * 0.14),
            'mug': (W * 0.30, desk_y), 'person_h': H * 0.34, 'top': H * 0.06}


def framings():
    """camera keys: wide, medium (person and screen), close (the seat), insert (the screen)"""
    A = layout()
    W, H = C.W, C.H
    sx, sy, sw, sh = A['screen']
    px, py = A['seat']
    z_ins = min(W / (sw * 1.25), H / (sh * 1.25))
    return {'wide': (1.0, W / 2, H / 2),
            'medium': _fit(1.35, (px + sx + sw) / 2, py - A['person_h'] * 0.35),
            'close': _fit(2.1, px, py - A['person_h'] * 0.45),
            'insert': _fit(z_ins, sx + sw / 2, sy + sh / 2)}


def _night(dial):
    return C.smooth(C.clamp(dial * 1.4))


def back(ctx, t, dial=0.0, **o):
    """the room behind the person: wall, window with the sky of the hour, shelf, clock, the monitor"""
    A = layout()
    W, H = C.W, C.H
    n = _night(dial)
    dark = C.mixc(tone('wall'), tone('night'), 0.75 * n)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, dark)
    # window: sky from day to night, stars that come out, city lights that go off one by one
    x, y, w, h = A['window']
    sky = C.mixc(tone('sky'), C.shade(tone('night'), -0.35), n)
    look.block(ctx, lambda: C.rrect(ctx, x - 14, y - 14, w + 28, h + 28, 10), C.mixc(tone('wood'), tone('night'), 0.5 * n))
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
        C.rect(ctx, x, y, w, h, sky)
        r = C.rnd(7)
        for i in range(28):
            sx_, sy_ = x + r.uniform(0, w), y + r.uniform(0, h * 0.6)
            tw = 0.6 + 0.4 * C.wob(t, r.uniform(0.2, 0.6), i)
            C.circle(ctx, sx_, sy_, r.uniform(1.5, 3.5), C.alpha(look.S().paper, n * tw))
        # the moon rises with the hour
        mx, my = x + w * 0.75, y + h * (0.9 - 0.6 * n)
        C.circle(ctx, mx, my, h * 0.11, C.alpha(look.S().paper, 0.2 + 0.8 * n))
        # skyline
        bx = x - 10
        k = 0
        while bx < x + w:
            bw, bh = r.uniform(w * 0.10, w * 0.2), r.uniform(h * 0.2, h * 0.5)
            col = C.mixc(tone('night'), look.S().ink, 0.3 + 0.4 * n)
            C.rect(ctx, bx, y + h - bh, bw - 4, bh, col)
            for j in range(int(bh // 26)):
                for i in range(int(bw // 22)):
                    k += 1
                    lit, last = r.random() < 0.55, r.random()
                    on = C.clamp((last - n * 0.85) / 0.08)          # each light goes off over a stretch of the dial
                    if lit and on > 0.01:
                        C.rect(ctx, bx + 6 + i * 22, y + h - bh + 10 + j * 26, 8, 12, C.alpha(look.S().accent, (0.25 + 0.75 * n) * on))
            bx += bw
        C.rect(ctx, x + w / 2 - 4, y, 8, h, C.mixc(tone('wood'), tone('night'), 0.5 * n))
        C.rect(ctx, x, y + h / 2 - 4, w, 8, C.mixc(tone('wood'), tone('night'), 0.5 * n))
    # a shelf with books and a plant that sways
    if _land():
        shx, shy, shw = W * 0.60, H * 0.22, W * 0.20
    else:
        shx, shy, shw = W * 0.62, H * 0.24, W * 0.32
    look.block(ctx, lambda: ctx.rectangle(shx, shy, shw, 14), tone('wood'))
    r = C.rnd(3)
    bx = shx + 12
    for i in range(6):
        bw, bh = r.uniform(18, 30), r.uniform(60, 96)
        look.block(ctx, lambda bx=bx, bw=bw, bh=bh: C.rrect(ctx, bx, shy - bh, bw, bh, 4),
                   ('primary', 'secondary', 'accent', 'soft', 'muted', 'paper')[i % 6], shadow=False)
        bx += bw + 4
    px_ = shx + shw - 60
    with C.at(ctx, px_, shy, rot=0.04 * C.wob(t, 0.21)):
        for a in (-0.7, -0.25, 0.25, 0.7):
            look.block(ctx, lambda a=a: C.oval(ctx, 70 * math.sin(a), -90 - 30 * math.cos(a), 18, 46), tone('plant'), shadow=False)
        look.block(ctx, lambda: C.poly(ctx, [(-36, -60), (36, -60), (28, 0), (-28, 0)]), 'primary')
    # the clock: 10 PM at dial 0, past 3 AM at dial 1
    cx, cy = A['clock']
    cr = min(W, H) * 0.06
    look.block(ctx, lambda: ctx.arc(cx, cy, cr, 0, C.TAU), 'paper')
    hours = 22 + 5.2 * dial + t / 3600
    for ang, ln, lw in ((hours / 12 * C.TAU, 0.5, 8), (hours * C.TAU + t * C.TAU / 60, 0.78, 5)):
        C.line(ctx, [(cx, cy), (cx + cr * ln * math.sin(ang), cy - cr * ln * math.cos(ang))], look.S().ink, lw)
    C.circle(ctx, cx, cy, 6, look.S().ink)
    # the monitor on its stand
    mx, my, mw, mh = A['monitor']
    # the stand's neck rises from the desk behind the screen (drawn before it, so the screen hides its top end);
    # front() draws the foot and the bit of neck in front of the desk's back edge
    look.block(ctx, lambda: C.poly(ctx, _neck(A)), tone('metal'))
    look.block(ctx, lambda: C.rrect(ctx, mx, my, mw, mh, 16), look.S().ink)
    sx, sy, sw, sh = A['screen']
    lit = C.mixc(tone('screen'), tone('glow'), 0.15 + 0.1 * C.wob(t, 0.3))
    C.rect(ctx, sx, sy, sw, sh, lit, 6)
    if not o.get('blank_screen'):
        r = C.rnd(11)
        lh = sh / 9
        scroll = (t * 0.6) % 1
        with C.clip(ctx, lambda: ctx.rectangle(sx, sy, sw, sh)):
            base = int(t * 0.6)                                  # each line keeps its look as it scrolls up
            for i in range(10):
                row = base + i
                rr = C.rnd(11 * 1000 + row)
                ind = rr.choice((0, 0, 1, 1, 2))
                ln = rr.uniform(0.25, 0.7)
                col = (tone('glow'), look.S().accent, look.S().soft, look.S().paper)[row % 4]
                if row % 5 in (1, 2):                            # some lines turn red, eased over the dial
                    col = C.mixc(col, tone('alarm'), C.smooth(C.lin(dial, 0.55, 0.7)))
                C.rect(ctx, sx + 16 + ind * 26, sy + 12 + (i - scroll) * lh, (sw - 60) * ln, lh * 0.42, C.alpha(col, 0.85), 4)
    # sticky notes on the monitor frame: more of them as the night goes on
    r = C.rnd(5)
    for i in range(6):
        nx = mx + mw - 10 + r.uniform(-8, 18) if i % 2 else mx - 30 + r.uniform(-10, 10)
        ny = my + 10 + (i // 2) * 52
        rot = r.uniform(-0.2, 0.2)
        k = C.clamp(1 + 5 * dial - i) if i else 1.0      # each note is stuck on over a fifth of the dial, never popped
        if k <= 0.004:
            continue
        with C.at(ctx, nx + 22, ny + 22, scale=0.7 + 0.3 * C.out_back(k), rot=rot):
            C.group(ctx, lambda i=i: look.block(ctx, lambda: ctx.rectangle(-22, -22, 44, 44), ('accent', 'soft', 'primary')[i % 3],
                                                shadow=False, lw=3), C.smooth(k))
    # the monitor's light on the wall at night
    glow(ctx, mx + mw / 2, my + mh / 2, max(W, H) * 0.45, tone('glow'), 0.22 * n)


def _neck(A):
    """the monitor stand's neck: from behind the screen's middle down to the foot on the desk top"""
    mx, my, mw, mh = A['monitor']
    cx, fy = mx + mw / 2, A['desk_y'] + A['top'] * 0.24
    return [(cx - 20, my + mh * 0.6), (cx + 20, my + mh * 0.6), (cx + 26, fy), (cx - 26, fy)]


def front(ctx, t, dial=0.0, **o):
    """the desk top across the bottom, the keyboard, the mugs (one, up to four, in a row) with steam, a desk lamp"""
    A = layout()
    W, H = C.W, C.H
    n = _night(dial)
    dy = A['desk_y']
    wood = C.mixc(tone('wood'), tone('night'), 0.45 * n)
    top = A['top']                                       # the desk top seen from a little above: a lighter plane
    with C.bleed():                                      # back edge at dy, front edge at dy + top, then the front
        look.block(ctx, lambda: ctx.rectangle(-300, dy + top, W + 600, H - dy - top + 300), C.shade(wood, 0.12), shadow=False)
        look.block(ctx, lambda: ctx.rectangle(-300, dy, W + 600, top), C.mixc(wood, tone('paper'), 0.12), shadow=False)
        C.rect(ctx, -300, dy + top, W + 600, 16, C.shade(wood, 0.3))
    # the monitor's foot: a flat rounded plate with a front edge, on the desk top, the neck coming down into it
    mx, my, mw, mh = A['monitor']
    cx, fy = mx + mw / 2, dy + top * 0.24
    metal = tone('metal')
    with C.clip(ctx, lambda: ctx.rectangle(cx - 200, dy - 8, 400, fy - dy + 8)):     # from just above the edge line, so the line goes behind it     # the neck between the desk's back edge and the foot
        look.block(ctx, lambda: C.poly(ctx, _neck(A)), metal, shadow=False, outline=False)
        look.ink(ctx, lambda: (ctx.new_path(), [ctx.move_to(*p0) or ctx.line_to(*p1) for p0, p1 in ((_neck(A)[0], _neck(A)[3]), (_neck(A)[1], _neck(A)[2]))]))
    bw, bd, th = mw * 0.34, top * 0.22, max(8, top * 0.1)
    look.block(ctx, lambda: C.rrect(ctx, cx - bw / 2, fy - bd / 2 + th, bw, bd, bd * 0.5), C.shade(metal, 0.3), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, cx - bw / 2, fy - bd / 2, bw, bd, bd * 0.5), C.shade(metal, 0.06))
    look.block(ctx, lambda: C.rrect(ctx, cx - 34, fy - bd * 0.28, 68, bd * 0.42, bd * 0.2), C.shade(metal, 0.18), shadow=False)
    kw, kh = A['screen'][2] * 0.8, top * 0.34
    kx, ky = A['screen'][0] + A['screen'][2] * 0.1, dy + top * 0.52
    look.block(ctx, lambda: C.rrect(ctx, kx, ky, kw, kh, 10), metal)
    for i in range(12):
        C.rect(ctx, kx + 14 + i * (kw - 28) / 12, ky + kh * 0.25, (kw - 28) / 12 - 6, kh * 0.45,
               C.shade(metal, -0.15), 3)
    mxm, mym = A['mug']
    # one row on the desk top, a mug's width and a gap apart, every foot on the same line: mugs never overlap or
    # stand on one another (the fresh mug first, the cold ones to its left, kept off the right edge)
    gap = 80 if _land() else 62
    spots = [(0, top * 0.62), (-gap, top * 0.52), (-2 * gap, top * 0.45), (-3 * gap, top * 0.4)]   # all to the left: the right edge stays clear in every framing
    for i in reversed(range(len(spots))):
        k = C.clamp(3 * C.clamp(dial) - i + 1) if i else 1.0     # each mug fades in over a quarter of the dial
        if k <= 0.004:
            continue
        x, y = mxm + spots[i][0], dy + spots[i][1]
        C.group(ctx, lambda i=i, x=x, y=y: Wd.mug(ctx, x, y, 60 if _land() else 46, ('paper', 'primary', 'accent', 'soft')[i], t,
                                                    steam=1.0 if i == 0 else 0.0, flip=spots[i][0] < 0, tag='mug'), C.smooth(k))
    # a desk lamp, its light warm by day, the only warm light at night
    if not _land():                                     # no room for it beside the person on a phone screen
        return
    lx = W * 0.06
    look.block(ctx, lambda: C.oval(ctx, lx + 40, dy + 4, 46, 12), look.S().ink)
    C.line(ctx, [(lx + 40, dy), (lx + 60, dy - 110), (lx + 120, dy - 150)], look.S().ink, 10)
    look.block(ctx, lambda: C.poly(ctx, [(lx + 100, dy - 175), (lx + 150, dy - 160), (lx + 160, dy - 110), (lx + 92, dy - 130)]), 'accent')
