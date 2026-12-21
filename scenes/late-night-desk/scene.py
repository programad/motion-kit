"""Late-night desk: one person at a desk by a window, a monitor turned so the camera sees the face and the screen.

dial 0: daylight, a tidy desk. dial 1: 3 AM, the window dark, the clock past three, four mugs in a row and a rash of notes,
only the monitor lights the room. Anchors: seat (where the person's chest sits, behind the desk), screen (box),
desk_y (the back edge of the desk top), top (the desk top's depth on screen: things stand between desk_y and
desk_y + top), window (box), clock, mug.
"""
import math
from motionkit import widgets as Wd
import cairo
from motionkit import core as C, look
from motionkit.scenes import tone, fit as _fit, landscape as _land, glow, come

STANDINS = {'seat': 'bust'}             # the review sheet puts a grey person here

def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if _land():
        desk_y = H * 0.70
        mon = (W * 0.50, H * 0.30, W * 0.30, H * 0.30)
        return {'desk_y': desk_y, 'seat': (W * 0.33, desk_y + 10), 'screen': (mon[0] + 22, mon[1] + 22, mon[2] - 44, mon[3] - 44),
                'monitor': mon, 'window': (W * 0.06, H * 0.10, W * 0.24, H * 0.34), 'clock': (W * 0.88, H * 0.17),
                'mug': (W * 0.86, desk_y), 'person_h': H * 0.46, 'top': H * 0.1, '_': {'desk_x': (W * 0.12, W * 0.94), 'floor': H * 0.985}}
    desk_y = H * 0.72
    mon = (W * 0.42, H * 0.37, W * 0.52, H * 0.20)
    return {'desk_y': desk_y, 'seat': (W * 0.30, desk_y + 10), 'screen': (mon[0] + 20, mon[1] + 20, mon[2] - 40, mon[3] - 40),
            'monitor': mon, 'window': (W * 0.08, H * 0.08, W * 0.50, H * 0.17), 'clock': (W * 0.80, H * 0.14),
            'mug': (W * 0.30, desk_y), 'person_h': H * 0.34, 'top': H * 0.06, '_': {'desk_x': (W * 0.03, W * 0.985), 'floor': H * 0.93}}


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


TURN = (0.86, 0.82)      # the monitor turned to face the person at the seat (on its left), in perspective: its
                         # width on screen, and how tall its far (left) edge looks against its near (right) edge


def _warp_params(A):
    mx, my, mw, mh = A['monitor']
    return mx, my, mw, mh, mx + mw, my + mh / 2       # ..., the near edge's x (it stays put), the horizon of the turn


def _depth(x, A):
    """how tall the monitor looks at flat x: TURN[1] at its far (left) edge, 1 at its near (right) edge"""
    mx, my, mw, mh, ox, cy = _warp_params(A)
    u = C.clamp((x - mx) / mw)
    return TURN[1] + (1 - TURN[1]) * u


def turned(x, y, A=None):
    """a point of the flat monitor box (the screen anchor's coordinates) where it is drawn on the turned monitor"""
    A = A or layout()
    mx, my, mw, mh, ox, cy = _warp_params(A)
    return ox + TURN[0] * (x - ox), cy + (y - cy) * _depth(x, A)


def _quad(box, A):
    """the four corners of a flat box of the monitor (x, y, w, h) on the turned monitor"""
    x, y, w, h = box
    return [turned(x, y, A), turned(x + w, y, A), turned(x + w, y + h, A), turned(x, y + h, A)]


def _flat(A):
    """the one smooth (affine) map that lays a flat picture on the turned screen: narrowed toward the near edge and
    scaled in height by the screen's mean depth; the picture is clipped to the screen's true perspective outline, so
    nothing is cut into strips and nothing shimmers when the camera moves"""
    mx, my, mw, mh, ox, cy = _warp_params(A)
    a, s = TURN[0], (TURN[1] + 1) / 2
    return cairo.Matrix(a, 0, 0, s, ox - a * ox, cy - s * cy)


from contextlib import contextmanager


def turn(A=None):
    """(kept for old callers) the plain affine part of the turn: narrowing toward the near edge"""
    A = A or layout()
    ox = A['monitor'][0] + A['monitor'][2]
    return cairo.Matrix(TURN[0], 0, 0, 1, ox - TURN[0] * ox, 0)


@contextmanager
def on_screen(ctx, A=None):
    """draw a film's picture on the monitor: `with DESK.on_screen(ctx) as sc:` then draw on sc in the screen anchor's
    flat box as usual; it is laid on the turned screen and clipped to its perspective outline"""
    A = A or layout()
    ctx.save()
    q = _quad(A['screen'], A)
    ctx.new_path(); ctx.move_to(*q[0]); [ctx.line_to(*p) for p in q[1:]]; ctx.close_path(); ctx.clip()
    ctx.transform(_flat(A))
    try:
        yield ctx
    finally:
        ctx.restore()


def _leaf(ctx, x, y, ln, wd, ang, col):
    """one pointed leaf from (x, y), ln long, wd wide, pointing at ang (radians), with a midrib"""
    with C.at(ctx, x, y, rot=ang):
        look.block(ctx, lambda: (ctx.new_path(), ctx.move_to(0, 0), ctx.curve_to(wd, -ln * 0.25, wd * 0.7, -ln * 0.8, 0, -ln),
                                 ctx.curve_to(-wd * 0.7, -ln * 0.8, -wd, -ln * 0.25, 0, 0), ctx.close_path()), col, shadow=False)
        C.line(ctx, [(0, -2), (0, -ln * 0.85)], C.shade(col, 0.25), max(2, wd * 0.12))


def _plant(ctx, x, y, h, t):
    """a potted plant standing on (x, y), h tall: a terracotta pot with a rim and soil, leaves that sway slowly"""
    pw = h * 0.42
    pot = C.mixc(look.S().primary, tone('wood'), 0.55)
    with C.at(ctx, x, y - h * 0.32, rot=0.035 * C.wob(t, 0.21)):
        for i, a in enumerate((-1.1, -0.7, -0.35, 0.0, 0.35, 0.7, 1.1)):
            ln = h * (0.55 + 0.18 * math.cos(a * 1.4))
            _leaf(ctx, 0, 0, ln, h * 0.13, a, C.shade(tone('plant'), (0.12 if i % 2 else -0.05)))
    look.block(ctx, lambda: C.poly(ctx, [(x - pw / 2, y - h * 0.34), (x + pw / 2, y - h * 0.34), (x + pw * 0.38, y), (x - pw * 0.38, y)]), pot)
    look.block(ctx, lambda: C.rrect(ctx, x - pw * 0.56, y - h * 0.4, pw * 1.12, h * 0.09, 3), C.shade(pot, -0.08))


def _books(ctx, x, y, w):
    """books standing on a shelf from x along w at y: different heights and spines with bands and a label, the last
    one leaning, and a short stack lying flat"""
    r = C.rnd(3)
    cols = ('primary', 'secondary', 'accent', 'soft', 'muted', 'paper', 'secondary')
    bx = x + 8
    end = x + w * 0.62
    i = 0
    while bx < end:
        bw, bh = r.uniform(18, 30), r.uniform(62, 98)
        col = look.S().col(cols[i % len(cols)])
        look.block(ctx, lambda bx=bx, bw=bw, bh=bh, col=col: C.rrect(ctx, bx, y - bh, bw, bh, 3), col, shadow=False)
        band = C.shade(col, 0.28)
        C.rect(ctx, bx + 2, y - bh + 8, bw - 4, 4, band)
        C.rect(ctx, bx + 2, y - 14, bw - 4, 4, band)
        C.rect(ctx, bx + bw * 0.25, y - bh * 0.62, bw * 0.5, bh * 0.22, C.mixc(col, look.S().paper, 0.55), 2)
        bx += bw + 3
        i += 1
    lw_, lh = 24, 86                                     # the last book leans on the others
    with C.at(ctx, bx + 2, y, rot=0.32):
        look.block(ctx, lambda: C.rrect(ctx, 0, -lh, lw_, lh, 3), 'accent', shadow=False)
        C.rect(ctx, 2, -lh + 8, lw_ - 4, 4, C.shade(look.S().accent, 0.28))
    sx = x + w * 0.72                                    # a short stack lying flat
    for j, (sw_, col) in enumerate(((w * 0.2, 'secondary'), (w * 0.17, 'soft'), (w * 0.19, 'primary'))):
        yy = y - (j + 1) * 16
        look.block(ctx, lambda sw_=sw_, yy=yy, col=col, j=j: C.rrect(ctx, sx + j * 4 - 6, yy, sw_, 15, 3), col, shadow=False)
    return sx + w * 0.1, y - 48                         # where the plant stands: on the stack


def _chair(ctx, A, n):
    """the office chair's backrest behind the person (they face the monitor, so it is at their back), on a post"""
    x, _ = A['seat']
    ph = A['person_h']
    dy = A['desk_y']
    cw, ch = ph * 0.34, ph * 0.5
    cx = x - ph * 0.22
    col = C.mixc(tone('night'), look.S().ink, 0.35 + 0.2 * n)
    look.block(ctx, lambda: ctx.rectangle(cx - 8, dy - ph * 0.1, 16, ph * 0.3), C.shade(tone('metal'), 0.2))
    look.block(ctx, lambda: C.rrect(ctx, cx - cw / 2, dy - ch - ph * 0.08, cw, ch, cw * 0.3), col)
    C.rrect(ctx, cx - cw * 0.36, dy - ch - ph * 0.08 + ch * 0.12, cw * 0.72, ch * 0.7, cw * 0.22); C.fill(ctx, C.alpha(look.S().paper, 0.08))


def _night(dial):
    return C.smooth(C.clamp(dial * 1.4))


def _floor(n):
    return C.mixc(C.shade(tone('wood'), 0.2), tone('night'), 0.5 * n)


def back(ctx, t, dial=0.0, **o):
    """the room behind the person: wall, window with the sky of the hour, shelf, clock, the monitor"""
    A = layout()
    W, H = C.W, C.H
    n = _night(dial)
    dark = C.mixc(tone('wall'), tone('night'), 0.75 * n)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, dark)
        fl = A['_']['floor']                                  # the floor, with a skirting board along the wall
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, _floor(n))
        C.rect(ctx, -300, fl - 18, W + 600, 18, C.shade(dark, 0.15))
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
    # a shelf on two brackets with books (bands, labels, one leaning, a stack lying flat) and a plant on the stack
    if _land():
        shx, shy, shw = W * 0.60, H * 0.22, W * 0.20
    else:
        shx, shy, shw = W * 0.62, H * 0.24, W * 0.32
    for bxk in (0.15, 0.85):
        look.block(ctx, lambda bxk=bxk: C.poly(ctx, [(shx + shw * bxk - 5, shy + 14), (shx + shw * bxk + 5, shy + 14),
                                                    (shx + shw * bxk + 5, shy + 44), (shx + shw * bxk - 5, shy + 24)]), tone('metal'), shadow=False)
    px_, py_ = _books(ctx, shx, shy, shw)
    _plant(ctx, px_, py_, 110 if _land() else 90, t)
    look.block(ctx, lambda: ctx.rectangle(shx, shy, shw, 14), tone('wood'))
    # the clock: 10 PM at dial 0, past 3 AM at dial 1
    cx, cy = A['clock']
    cr = min(W, H) * 0.06
    look.block(ctx, lambda: ctx.arc(cx, cy, cr, 0, C.TAU), 'paper')
    hours = 22 + 5.2 * dial + t / 3600
    for ang, ln, lw in ((hours / 12 * C.TAU, 0.5, 8), (hours * C.TAU + t * C.TAU / 60, 0.78, 5)):
        C.line(ctx, [(cx, cy), (cx + cr * ln * math.sin(ang), cy - cr * ln * math.cos(ang))], look.S().ink, lw)
    C.circle(ctx, cx, cy, 6, look.S().ink)
    _chair(ctx, A, n)
    # the monitor on its stand, turned toward the seat: the person faces it and the camera still sees the screen
    mx, my, mw, mh = A['monitor']
    look.block(ctx, lambda: C.poly(ctx, _neck(A)), tone('metal'))        # behind the screen: the screen hides its top
    (tx, ty), (bx_, by_) = turned(mx + mw, my + 8, A), turned(mx + mw, my + mh - 8, A)
    look.block(ctx, lambda: C.poly(ctx, [(tx - 6, ty), (tx + 20, ty + 10), (bx_ + 20, by_ - 10), (bx_ - 6, by_)]),
               C.mixc(look.S().ink, tone('metal'), 0.35))                 # its side, on the near edge
    poly = lambda q: (ctx.new_path(), ctx.move_to(*q[0]), [ctx.line_to(*p) for p in q[1:]], ctx.close_path())
    look.block(ctx, lambda: poly(_quad((mx, my, mw, mh), A)), look.S().ink)      # the bezel, in perspective
    sx, sy, sw, sh = A['screen']
    lit = C.mixc(tone('screen'), tone('glow'), 0.15 + 0.1 * C.wob(t, 0.3))
    poly(_quad((sx, sy, sw, sh), A)); C.fill(ctx, lit)
    if not o.get('blank_screen'):
        with on_screen(ctx, A):
            lh = sh / 9
            scroll = (t * 0.6) % 1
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
    # sticky notes on the monitor frame: more of them as the night goes on (placed on the turned frame)
    r = C.rnd(5)
    for i in range(6):
        nx = mx + mw - 10 + r.uniform(-8, 18) if i % 2 else mx - 30 + r.uniform(-10, 10)
        ny = my + 10 + (i // 2) * 52
        rot = r.uniform(-0.2, 0.2)
        k = come(dial, (i - 0.5) / 5, 0.12) if i else 1.0      # each note is stuck on over a stretch of the dial
        if k <= 0.004:
            continue
        gx, gy = turned(nx + 22, ny + 22, A)
        d = _depth(nx + 22, A)
        with C.at(ctx, gx, gy, scale=(0.7 + 0.3 * C.out_back(k)) * d, rot=rot):
            C.group(ctx, lambda i=i: look.block(ctx, lambda: ctx.rectangle(-22, -22, 44, 44), ('accent', 'soft', 'primary')[i % 3],
                                                shadow=False, lw=3), C.smooth(k))
    # the monitor's light on the wall at night
    glow(ctx, mx + mw / 2, my + mh / 2, max(W, H) * 0.45, tone('glow'), 0.22 * n)


def _neck(A):
    """the monitor stand's neck: from behind the turned screen's middle down to the foot on the desk top"""
    mx, my, mw, mh = A['monitor']
    cx, _ = turned(mx + mw / 2, my + mh, A)
    _, cy = turned(mx + mw / 2, my + mh * 0.6, A)
    fy = A['desk_y'] + A['top'] * 0.24
    return [(cx - 20, cy), (cx + 20, cy), (cx + 26, fy), (cx - 26, fy)]


def front(ctx, t, dial=0.0, **o):
    """the desk top across the bottom, the keyboard, the mugs (one, up to four, in a row) with steam, a desk lamp"""
    A = layout()
    W, H = C.W, C.H
    n = _night(dial)
    dy = A['desk_y']
    wood = C.mixc(tone('wood'), tone('night'), 0.45 * n)
    top = A['top']                                       # the desk top seen from a little above: a lighter plane
    x0, x1 = A['_']['desk_x']
    fl = A['_']['floor']
    edge = max(14, top * 0.2)
    fy0 = dy + top + edge                                # the front panel's top
    side = top * 0.5                                     # the right end shows its side, going back
    body = C.shade(wood, 0.12)
    # the panel reaches the floor: the floor in front of it covers whoever is behind the desk (their legs and shoes
    # used to stick out under the plinth)
    C.rect(ctx, x0, fl - 14, x1 - x0, H + 300 - fl + 14, _floor(n))
    # the right end of the desk: its side panel, going back from the front corner
    look.block(ctx, lambda: C.poly(ctx, [(x1, dy + top), (x1 + side * 0.35, dy), (x1 + side * 0.35, fl - top - 8), (x1, fl - 8)]),
               C.shade(wood, 0.3), shadow=False)
    # the front: a closed panel (it hides the person's legs), a pedestal of drawers on the right, a plinth
    look.block(ctx, lambda: ctx.rectangle(x0, fy0 - 2, x1 - x0, fl - 6 - fy0), body, shadow=False)
    pw = (x1 - x0) * 0.3
    for j in range(3):
        dh = (fl - 8 - fy0 - 24) / 3
        yy = fy0 + 12 + j * dh
        look.block(ctx, lambda yy=yy, dh=dh: C.rrect(ctx, x1 - pw + 12, yy, pw - 24, dh - 10, 6), C.shade(wood, 0.04), shadow=False, lw=3)
        C.rrect(ctx, x1 - pw / 2 - 30, yy + dh * 0.35, 60, 10, 5); C.fill(ctx, C.shade(tone('metal'), 0.1))
    C.line(ctx, [(x1 - pw, fy0), (x1 - pw, fl - 8)], C.shade(wood, 0.35), 4)
    look.block(ctx, lambda: ctx.rectangle(x0 + 10, fl - 14, x1 - x0 - 20, 14), C.shade(wood, 0.4), shadow=False)
    # the desk top, then its front edge
    look.block(ctx, lambda: C.poly(ctx, [(x0, dy + top), (x0 + side * 0.35, dy), (x1 + side * 0.35, dy), (x1, dy + top)]),
               C.mixc(wood, tone('paper'), 0.12), shadow=False)
    look.block(ctx, lambda: ctx.rectangle(x0 - 6, dy + top, x1 - x0 + 12, edge), C.shade(wood, 0.25), shadow=False)
    # the monitor's foot: a flat rounded plate with a front edge, on the desk top, the neck coming down into it
    mx, my, mw, mh = A['monitor']
    nk = _neck(A)
    cx, fy = (nk[2][0] + nk[3][0]) / 2, nk[2][1]
    metal = tone('metal')
    with C.clip(ctx, lambda: ctx.rectangle(cx - 200, dy - 8, 400, fy - dy + 8)):     # the neck in front of the desk's back edge
        look.block(ctx, lambda: C.poly(ctx, nk), metal, shadow=False, outline=False)
        look.ink(ctx, lambda: (ctx.new_path(), [ctx.move_to(*p0) or ctx.line_to(*p1) for p0, p1 in ((nk[0], nk[3]), (nk[1], nk[2]))]))
    bw, bd, th = mw * 0.3, top * 0.22, max(8, top * 0.1)
    look.block(ctx, lambda: C.rrect(ctx, cx - bw / 2, fy - bd / 2 + th, bw, bd, bd * 0.5), C.shade(metal, 0.3), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, cx - bw / 2, fy - bd / 2, bw, bd, bd * 0.5), C.shade(metal, 0.06))
    # the keyboard in front of the person, turned like the monitor, between them and the screen (keyboard=False
    # leaves its place free for a film's own thing on the desk; keys= is its left edge, in person heights from the seat)
    px, _ = A['seat']
    if o.get('keyboard', True):
        kw, kh = A['person_h'] * 0.55, top * 0.3
        kx, ky = px + A['person_h'] * o.get('keys', 0.3), dy + top * 0.38
        a_, b_ = TURN
        quad = [(kx, ky), (kx + kw, ky), (kx + kw - 10, ky + kh), (kx - 10, ky + kh)]
        look.block(ctx, lambda: (C.poly(ctx, [(p[0], p[1] + 7) for p in quad])), C.shade(metal, 0.3), shadow=False)
        look.block(ctx, lambda: C.poly(ctx, quad), metal)
        for i in range(10):
            for j in range(2):
                u, v = (i + 0.5) / 10, 0.3 + j * 0.4
                qx = kx + u * kw - v * 10
                qy = ky + v * kh
                C.rect(ctx, qx - kw * 0.035, qy - kh * 0.13, kw * 0.07, kh * 0.26, C.shade(metal, -0.15), 2)
    mxm, gap, size = o.get('mugs') or (A['mug'][0],) + ((80, 60) if _land() else (62, 46))
    # one row on the desk top, a mug's width and a gap apart, every foot on the same line: mugs never overlap or
    # stand on one another (the fresh mug first, the cold ones to its left, kept off the right edge)
    spots = [(0, top * 0.62), (-gap, top * 0.52), (-2 * gap, top * 0.45), (-3 * gap, top * 0.4)]   # all to the left: the right edge stays clear in every framing
    for i in reversed(range(len(spots))):
        k = come(C.clamp(dial), (i - 0.5) / 3, 0.12) if i else 1.0     # each mug fades in over a stretch of the dial
        if k <= 0.004:
            continue
        x, y = mxm + spots[i][0], dy + spots[i][1]
        C.group(ctx, lambda i=i, x=x, y=y: Wd.mug(ctx, x, y, size, ('paper', 'primary', 'accent', 'soft')[i], t,
                                                    steam=1.0 if i == 0 else 0.0, flip=spots[i][0] < 0, tag='mug'), C.smooth(k))
    # a desk lamp, its light warm by day, the only warm light at night
    if not _land():                                     # no room for it beside the person on a phone screen
        return
    lx = x0 + 20                                         # on the desk top's left end
    look.block(ctx, lambda: C.oval(ctx, lx + 40, dy + 4, 46, 12), look.S().ink)
    C.line(ctx, [(lx + 40, dy), (lx + 60, dy - 110), (lx + 120, dy - 150)], look.S().ink, 10)
    look.block(ctx, lambda: C.poly(ctx, [(lx + 100, dy - 175), (lx + 150, dy - 160), (lx + 160, dy - 110), (lx + 92, dy - 130)]), 'accent')


KEYS = 0.14              # the keyboard's left edge for typist(), nearer than front()'s own: seated hands reach it


def typist(ctx, t, dial=0.0, build='pop-iris', expr='neutral', yaw=48.0, **o):
    """The whole shot with one person working in it: the room, the person seated at the desk with both hands on the
    keyboard, the desk in front of them, their forearms over the desk top. Use it in place of back(), a person and
    front(); a person who only stands behind the desk has arms that go through it. Options go to back() and front().
    Returns the solved rig (figure.person)."""
    from motionkit import figure as F, styled
    A = layout()
    o.setdefault('keys', KEYS)
    if not _land():
        o.setdefault('mugs', (C.W * 0.948, 49, 40))              # at the desk's free end: the arms lie where they stood
    back(ctx, t, dial, **o)
    st = F.STYLES[build] if isinstance(build, str) else build
    h = A['person_h'] * 2.1 * F.height_of(build) / F.height_of('pop-iris')
    x, dy = A['seat'][0] - A['person_h'] * 0.1, A['desk_y']
    gy = dy + h * 0.24 - F.seat_y(build, 0.0, h, 'sit-type')      # the chair's seat this far under the desk top
    p = F.named('sit-type', st, yaw=yaw)
    p['handR'] = p['handL'] = 'type'
    # both hands over the keys: the point of the body's own space that lies there on the screen, a hand on each side
    r = F.Rig(st, dict(p, x=x, y=gy, yaw=yaw), h / F.stature(st))
    (ox, oy), (fx, _), (_, uy) = [r.proj(q)[:2] for q in ((0, 0, 0), (1, 0, 0), (0, 0, 1))]
    kx, ky = A['seat'][0] + A['person_h'] * (KEYS + 0.275), dy + A['top'] * 0.36
    for nm, side in (('R', 0.5), ('L', -0.5)):
        F.arm_to(st, p, nm, ((kx - ox) / (fx - ox), side, (ky - oy) / (uy - oy)), pole=(-0.2, 0.6, 1.0))
    r = F.person(ctx, x, gy, h, build, p, yaw=yaw, expr=expr, t=t)
    front(ctx, t, dial, **o)

    # the arms alone once more over the desk top, whole from the shoulder down: a forearm cut at the elbow floats
    def arms(c):
        F.draw(c, r, None, only={4, 5})

    with C.clip(ctx, lambda: ctx.rectangle(-300, dy - 6, C.W + 600, C.H)):
        styled.character(ctx, arms, at=(x, gy)) if F.mannered(ctx, h) else arms(ctx)
    return r
