"""Furniture and everyday things in the film's look, for rooms, kitchens, shops and doorsteps.

    from motionkit import props
    A = props.sofa(ctx, x, floor, 700)                      # anchors: A['seats'] -> where people sit
    S = props.tv(ctx, x, floor, 520, on=1.0)['screen']      # a blank box for the film's picture
    props.shelf_unit(ctx, x, floor, 600, 620, stock=0.4)    # shop shelves; returns the price-tag boxes

    python -m motionkit.props --sheet out/props.png          # every prop in the default brand

x, y is the point on the floor under the middle of the thing (or the centre, for things that hang on a wall); sizes are
in pixels. Each is one solid colour, shaded, never banded, and writes no words: screens, frames, notes, tags and
labels come back as blank boxes for the film.
"""
import math
from . import core as C
from . import amb, look
from .vehicles import _rpoly, _tone, _glow


def _warm():
    s = look.S()
    return C.mixc(s.accent, s.paper, 0.45)


def _gust(t, i, amt):
    """how far leaf i bends in a breeze from the left at t (radians per unit of wind): a lean and a flutter, each
    leaf a little after the one before it"""
    return amt * (0.75 + 0.25 * math.sin(t * 7.0 - i * 0.9) + 0.1 * math.sin(t * 13.0 - i * 1.7))


def _shade(ctx, path_fn, x0, y0, x1, y1, a=0.16):
    """lay a soft dark gradient over a shape, from (x0, y0) clear to (x1, y1) dark: one colour, shaded"""
    s = look.S()
    with C.clip(ctx, path_fn):
        ctx.set_source(C.lgrad(x0, y0, x1, y1, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, a))]))
        ctx.paint()


def parcel(ctx, x, y, w, h=None, col=None, rot=0.0, label=True, shadow=True):
    """A cardboard box on the floor at (x, y), w wide: a taped lid seam, shaded sides, a blank shipping label.
    Returns anchors: label (box, unrotated), top (y)."""
    s = look.S()
    h = h or w * 0.72
    card = C.mixc(_tone('wood'), s.paper, 0.38) if col is None else s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.62, w * 0.05, 0.22)
    lab = (x - w * 0.34, y - h * 0.5, w * 0.36, h * 0.3)
    with C.at(ctx, x, y, rot=rot):
        body = lambda: C.rrect(ctx, -w / 2, -h, w, h, w * 0.02)
        look.block(ctx, body, card, shadow=False)
        _shade(ctx, body, 0, -h * 0.4, 0, 0, 0.18)
        C.rect(ctx, -w / 2, -h, w, h * 0.16, C.alpha(s.ink, 0.08), w * 0.02)                     # the lid's flap
        C.rect(ctx, -w * 0.07, -h, w * 0.14, h * 0.34, C.alpha(s.paper, 0.45))                   # the tape
        if label:
            C.rect(ctx, -w * 0.34, -h * 0.5, w * 0.36, h * 0.3, s.paper, w * 0.012)
    return {'label': lab, 'top': y - h}


def plant(ctx, x, y, h, kind='leafy', col='secondary', pot='accent', t=0.0, seed=0, shadow=True, wind=0.0):
    """A potted plant on the floor at (x, y), h tall, its leaves swaying slowly. kind: 'leafy' (big drooping leaves),
    'snake' (upright blades), 'cactus', 'barrel' (a round ribbed cactus with a flower), 'succulent' (a rosette).
    wind 0..1 bends the leaves away from a breeze from the left, each leaf flutters a little after the next."""
    s = look.S()
    leaf = s.col(col)
    pc = s.col(pot)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.22, h * 0.025, 0.22)
    ph = h * 0.26
    top = y - ph
    if kind == 'cactus':
        sw = 0.015 * C.wob(t, 0.12, seed)
        with C.at(ctx, x, top, rot=sw):
            look.block(ctx, lambda: C.rrect(ctx, -h * 0.085, -h * 0.72, h * 0.17, h * 0.76, h * 0.085), leaf, shadow=False)
            for sx, yy, ah in ((-1, 0.3, 0.2), (1, 0.42, 0.16)):
                ctx.new_path(); ctx.move_to(sx * h * 0.06, -h * yy); ctx.line_to(sx * h * 0.19, -h * yy); ctx.line_to(sx * h * 0.19, -h * (yy + ah))
                C.stroke(ctx, C.mixc(leaf, s.ink, 0.08), h * 0.085)
            C.line(ctx, [(0, -h * 0.66), (0, -h * 0.1)], C.alpha(s.paper, 0.14), h * 0.012)
    elif kind == 'snake':
        for i in range(7):
            a = (i - 3) * 0.13 + 0.02 * C.wob(t, 0.2, i + seed) + wind * _gust(t, i, 0.16)
            ln = h * (0.74 - 0.07 * abs(i - 3)) * (0.9 + 0.1 * math.sin(i * 2.3))
            with C.at(ctx, x + (i - 3) * h * 0.022, top + h * 0.03, rot=a):
                ctx.new_path(); ctx.move_to(-h * 0.035, 0); ctx.curve_to(-h * 0.05, -ln * 0.5, -h * 0.03, -ln * 0.8, 0, -ln)
                ctx.curve_to(h * 0.03, -ln * 0.8, h * 0.05, -ln * 0.5, h * 0.035, 0); ctx.close_path()
                C.fill(ctx, C.mixc(leaf, s.ink, 0.07 * (i % 3)))
    elif kind == 'barrel':
        sw = 0.012 * C.wob(t, 0.12, seed)
        with C.at(ctx, x, top + h * 0.02, rot=sw):
            ball = lambda: C.oval(ctx, 0, -h * 0.2, h * 0.2, h * 0.22)
            _solid(ctx, ball, leaf, -h * 0.1, 0, h * 0.24, 0, 0.2)
            with C.clip(ctx, ball):
                for i in range(-3, 4):                   # ribs: curves from the crown down round the ball
                    kx = math.sin(i * math.pi / 8)
                    ctx.new_path(); ctx.move_to(0, -h * 0.42); ctx.curve_to(h * 0.27 * kx, -h * 0.36, h * 0.27 * kx, -h * 0.04, 0, h * 0.02)
                    C.stroke(ctx, C.alpha(s.ink, 0.12), h * 0.012)
                    for j in range(4):
                        u_ = 0.2 + j * 0.2
                        C.circle(ctx, h * 0.2 * kx * math.sin(u_ * math.pi) * 1.02, -h * 0.42 + u_ * h * 0.44, h * 0.007, C.alpha(s.paper, 0.75))
            for i in range(5):                           # a flower on the crown
                a_ = i * C.TAU / 5 - math.pi / 2
                C.circle(ctx, math.cos(a_) * h * 0.03, -h * 0.43 + math.sin(a_) * h * 0.018, h * 0.024, s.col('soft' if pot != 'soft' else 'accent'))
            C.circle(ctx, 0, -h * 0.43, h * 0.014, s.accent)
    elif kind == 'succulent':
        for ring, (n, ln, spread, dk) in enumerate(((7, 0.3, 1.25, 0.16), (5, 0.26, 0.85, 0.06), (3, 0.2, 0.4, 0.0))):
            for i in range(n):                           # a rosette: fleshy pointed leaves, the outer ring lowest
                a = (i - (n - 1) / 2) / max(1, (n - 1) / 2) * spread + 0.03 * C.wob(t, 0.15, i + ring * 3 + seed) + wind * _gust(t, i + ring, 0.08)
                with C.at(ctx, x, top + h * 0.02, rot=a):
                    L = h * ln
                    lf = lambda L=L: (ctx.move_to(0, 0), ctx.curve_to(-h * 0.07, -L * 0.3, -h * 0.05, -L * 0.8, 0, -L),
                                      ctx.curve_to(h * 0.05, -L * 0.8, h * 0.07, -L * 0.3, 0, 0), ctx.close_path())
                    look.block(ctx, lf, C.mixc(C.mixc(leaf, s.paper, 0.12), s.ink, dk), shadow=False)
                    C.line(ctx, [(0, -L * 0.15), (0, -L * 0.8)], C.alpha(s.paper, 0.18), h * 0.008)
    else:
        for i in range(7):
            a = (i - 3) * 0.42 + 0.04 * C.wob(t, 0.18, i + seed) + wind * _gust(t, i, 0.3)
            ln = h * (0.62 - 0.05 * abs(i - 3))
            with C.at(ctx, x, top + h * 0.02, rot=a):
                C.line(ctx, [(0, 0), (0, -ln * 0.5)], C.mixc(leaf, s.ink, 0.25), h * 0.014)
                ctx.new_path(); ctx.move_to(0, -ln * 0.3); ctx.curve_to(-h * 0.13, -ln * 0.55, -h * 0.09, -ln * 0.9, 0, -ln)
                ctx.curve_to(h * 0.09, -ln * 0.9, h * 0.13, -ln * 0.55, 0, -ln * 0.3); ctx.close_path()
                C.fill(ctx, C.mixc(leaf, s.ink, 0.07 * (i % 3)))
                C.line(ctx, [(0, -ln * 0.36), (0, -ln * 0.9)], C.alpha(s.paper, 0.14), h * 0.008)
    body = [(x - h * 0.15, top), (x + h * 0.15, top), (x + h * 0.11, y), (x - h * 0.11, y)]
    look.block(ctx, lambda: _rpoly(ctx, body, h * 0.02), pc, shadow=False)
    _shade(ctx, lambda: _rpoly(ctx, body, h * 0.02), x - h * 0.05, 0, x + h * 0.16, 0, 0.2)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.17, top - h * 0.01, h * 0.34, h * 0.055, h * 0.015), C.mixc(pc, s.ink, 0.12), shadow=False)


def sofa(ctx, x, y, w, col='primary', seats=3, cushion='accent', shadow=True):
    """A sofa facing the camera on the floor at (x, y), w wide: a back, two arms, a seat cushion per place, short legs,
    one throw cushion. Returns anchors: seats [(x, y)] (where each person's hips rest), back (y of the back's top),
    arm_l, arm_r (the tops of the arms)."""
    s = look.S()
    c = s.col(col)
    h = w * 0.36
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.56, w * 0.035, 0.25)
    for q in (-0.42, 0.42):
        C.rect(ctx, x + q * w - w * 0.012, y - w * 0.035, w * 0.024, w * 0.035, C.mixc(_tone('wood'), s.ink, 0.3))
    back_ = lambda: C.rrect(ctx, x - w * 0.43, y - h, w * 0.86, h * 0.8, w * 0.04)     # down behind the base: no wall between the cushions
    look.block(ctx, back_, C.mixc(c, s.ink, 0.12), shadow=False)
    _shade(ctx, back_, 0, y - h, 0, y - h * 0.3, 0.14)
    sy = y - h * 0.48
    sw = w * 0.78 / seats
    pts = []
    for i in range(seats):
        sx = x - w * 0.39 + sw * i
        cu = lambda sx=sx: C.rrect(ctx, sx + w * 0.004, sy, sw - w * 0.008, h * 0.3, w * 0.022)
        look.block(ctx, cu, c, shadow=False)
        _shade(ctx, cu, 0, sy, 0, sy + h * 0.3, 0.12)
        pts.append((sx + sw / 2, sy))
    base = lambda: C.rrect(ctx, x - w * 0.43, y - h * 0.22, w * 0.86, h * 0.14, w * 0.012)
    look.block(ctx, base, C.mixc(c, s.ink, 0.2), shadow=False)
    for sgn in (-1, 1):
        arm = lambda sgn=sgn: C.rrect(ctx, x + sgn * w * 0.44 - w * 0.06, y - h * 0.66, w * 0.12, h * 0.58, w * 0.045)
        look.block(ctx, arm, C.mixc(c, s.paper, 0.06), shadow=False)
        _shade(ctx, arm, 0, y - h * 0.5, 0, y - h * 0.08, 0.16)
    if cushion:
        with C.at(ctx, x - w * 0.3, sy - h * 0.14, rot=-0.18):
            look.block(ctx, lambda: C.rrect(ctx, -w * 0.06, -w * 0.06, w * 0.12, w * 0.12, w * 0.025), s.col(cushion), shadow=False)
    return {'seats': pts, 'back': y - h, 'arm_l': (x - w * 0.44, y - h * 0.66), 'arm_r': (x + w * 0.44, y - h * 0.66)}


def tv(ctx, x, y, w, on=1.0, stand='unit', t=0.0, shadow=True):
    """A flat TV facing the camera, w wide. stand: 'unit' (on a low cabinet standing on the floor at (x, y)), 'wall'
    ((x, y) is the screen's centre, no cabinet). on 0..1 lights the screen, which flickers a little. Returns anchors:
    screen (a blank box for the film's picture), top (y)."""
    s = look.S()
    sh = w * 0.56
    if stand == 'unit':
        uh = w * 0.26
        if shadow:
            C.soft_shadow(ctx, x, y, w * 0.66, w * 0.04, 0.22)
        unit = lambda: C.rrect(ctx, x - w * 0.6, y - uh, w * 1.2, uh * 0.9, w * 0.015)
        for q in (-0.5, 0.5):
            C.rect(ctx, x + q * w - w * 0.015, y - uh * 0.12, w * 0.03, uh * 0.12, C.mixc(_tone('wood'), s.ink, 0.4))
        look.block(ctx, unit, _tone('wood'), shadow=False)
        _shade(ctx, unit, 0, y - uh, 0, y, 0.2)
        for q in (-0.3, 0.3):
            C.rect(ctx, x + q * w - w * 0.26, y - uh * 0.86, w * 0.52, uh * 0.62, C.alpha(s.ink, 0.08), w * 0.01)
            C.rect(ctx, x + q * w - w * 0.03, y - uh * 0.6, w * 0.06, w * 0.012, C.alpha(s.ink, 0.3), w * 0.006)
        by = y - uh
        C.rect(ctx, x - w * 0.14, by - w * 0.018, w * 0.28, w * 0.02, C.mixc(s.ink, s.muted, 0.25), w * 0.008)
        C.rect(ctx, x - w * 0.03, by - w * 0.06, w * 0.06, w * 0.05, C.mixc(s.ink, s.muted, 0.25))
        cy = by - w * 0.05 - sh / 2
    else:
        cy = y
    k = C.clamp(on) * (0.94 + 0.06 * C.wob(t, 0.9, 3))
    if k > 0.01:
        _glow(ctx, x, cy, w * 0.9, C.mixc(_tone('glow'), s.paper, 0.3), 0.09 * k)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, cy - sh / 2, w, sh, w * 0.02), C.mixc(s.ink, s.muted, 0.12), shadow=False)
    scr = (x - w * 0.47, cy - sh / 2 + w * 0.03, w * 0.94, sh - w * 0.07)
    C.rect(ctx, *scr, C.mixc(_tone('screen'), C.mixc(s.paper, s.primary, 0.25), 0.8 * k), w * 0.008)
    with C.clip(ctx, lambda: ctx.rectangle(*scr)):
        C.poly(ctx, [(scr[0] + scr[2] * 0.08, scr[1] + scr[3]), (scr[0] + scr[2] * 0.3, scr[1]), (scr[0] + scr[2] * 0.42, scr[1]), (scr[0] + scr[2] * 0.2, scr[1] + scr[3])])
        C.fill(ctx, C.alpha(s.paper, 0.07))
    C.circle(ctx, x + w * 0.44, cy + sh / 2 - w * 0.02, w * 0.006, C.mixc(_tone('alarm'), _tone('ok'), C.clamp(on)))
    return {'screen': scr, 'top': cy - sh / 2}


def floor_lamp(ctx, x, y, h, lit=0.0, col='accent', t=0.0, shadow=True):
    """A floor lamp on the floor at (x, y), h tall: a round foot, a thin stem, a drum shade; lit 0..1 turns it on with
    a soft pool of light. Returns anchors: shade (the middle of the shade)."""
    s = look.S()
    metal = C.mixc(s.ink, s.muted, 0.5)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.14, h * 0.015, 0.22)
    k = C.clamp(lit) * (0.96 + 0.04 * C.wob(t, 0.4))
    sy = y - h * 0.88
    if k > 0.01:
        _glow(ctx, x, sy + h * 0.06, h * 0.55, _warm(), 0.4 * k)
    C.line(ctx, [(x, y), (x, sy)], metal, h * 0.014)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.09, y - h * 0.018, h * 0.18, h * 0.018, h * 0.008), metal, shadow=False)
    shade = [(x - h * 0.085, sy - h * 0.12), (x + h * 0.085, sy - h * 0.12), (x + h * 0.125, sy + h * 0.06), (x - h * 0.125, sy + h * 0.06)]
    look.block(ctx, lambda: _rpoly(ctx, shade, h * 0.012), C.mixc(s.col(col), _warm(), 0.55 * k), shadow=False)
    _shade(ctx, lambda: _rpoly(ctx, shade, h * 0.012), x - h * 0.02, 0, x + h * 0.14, 0, 0.14 * (1 - k))
    return {'shade': (x, sy - h * 0.03)}


def bookshelf(ctx, x, y, w, h, rows=4, fill=0.85, seed=1, col=None, shadow=True):
    """A bookcase on the floor at (x, y), w wide and h tall: rows of book spines of many widths, heights and brand
    colours, a few leaning, gaps where fill (0..1) is low. Returns anchors: shelves [(x, y, w)] (the top of each
    board, to stand a thing on), top (y)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.04, 0.22)
    x0 = x - w / 2
    look.block(ctx, lambda: C.rrect(ctx, x0, y - h, w, h, w * 0.015), wood, shadow=False)
    t_ = w * 0.035
    rh = (h - t_) / rows
    r = C.rnd(seed * 31 + 7)
    names = ('primary', 'secondary', 'accent', 'soft', 'paper', 'muted')
    out = []
    for i in range(rows):
        ry = y - h + t_ + i * rh
        C.rect(ctx, x0 + t_, ry, w - 2 * t_, rh - t_, C.mixc(wood, s.ink, 0.45))
        fy = ry + rh - t_                                    # the board the books stand on
        bx = x0 + t_ + w * 0.01
        while bx < x0 + w - t_ - w * 0.05:
            bw = w * r.uniform(0.03, 0.065)
            bh = (rh - t_) * r.uniform(0.6, 0.92)
            c = s.col(r.choice(names))
            here = C.smooth(C.clamp((fill - r.random()) / 0.03))        # each has its place in the queue to come out
            lean = r.random() < 0.08
            if bx + bw < x0 + w - t_:                       # (a book that is out keeps its place, so none moves along)
                full, bh = bh, bh * here                     # rising out of the board, never see-through
                if lean:
                    if here > 0:
                        with C.at(ctx, bx + bw, fy, rot=0.2):
                            C.rect(ctx, -bw, -bh, bw, bh, c, bw * 0.12)
                    bx += full * 0.2
                elif here > 0:
                    C.rect(ctx, bx, fy - bh, bw, bh, c, bw * 0.12)
                    C.rect(ctx, bx + bw * 0.2, fy - bh * 0.82, bw * 0.6, bh * 0.07, C.alpha(s.ink, 0.18))
            bx += bw + w * 0.004
        out.append((x0 + t_, fy, w - 2 * t_))
    return {'shelves': out, 'top': y - h}


def picture(ctx, x, y, w, h, kind='hills', frame=None):
    """A framed picture on a wall, centred on (x, y). kind: 'hills' (a small landscape), 'abstract' (three shapes),
    'blank' (a mount for the film's own picture). Returns anchors: inside (box)."""
    s = look.S()
    fc = _tone('wood') if frame is None else s.col(frame)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, w * 0.02), fc, shadow=False)
    b = (x - w * 0.42, y - h / 2 + w * 0.08, w * 0.84, h - w * 0.16)
    C.rect(ctx, *b, s.paper)
    with C.clip(ctx, lambda: ctx.rectangle(*b)):
        if kind == 'hills':
            C.rect(ctx, *b, _tone('sky'))
            C.circle(ctx, b[0] + b[2] * 0.72, b[1] + b[3] * 0.3, b[3] * 0.13, s.accent)
            C.circle(ctx, b[0] + b[2] * 0.25, b[1] + b[3] * 1.25, b[2] * 0.5, s.secondary)
            C.circle(ctx, b[0] + b[2] * 0.8, b[1] + b[3] * 1.4, b[2] * 0.55, C.mixc(s.secondary, s.ink, 0.18))
        elif kind == 'abstract':
            C.circle(ctx, b[0] + b[2] * 0.35, b[1] + b[3] * 0.4, b[3] * 0.26, s.primary)
            C.rect(ctx, b[0] + b[2] * 0.45, b[1] + b[3] * 0.42, b[2] * 0.4, b[3] * 0.4, s.accent)
            C.line(ctx, [(b[0] + b[2] * 0.1, b[1] + b[3] * 0.85), (b[0] + b[2] * 0.9, b[1] + b[3] * 0.15)], s.ink, b[3] * 0.035)
    return {'inside': b}


def window(ctx, x, y, w, h, night=0.0, t=0.0, curtains='soft', blind=0.0, outside=False, lit=0.0):
    """A window on an inside wall, centred on (x, y): the sky of the hour behind glazing bars (clouds by day, stars
    and a moon as night goes to 1), a sill, curtains that breathe (None for none), a blind that comes down with blind
    0..1. outside=True is the same window seen from the street: no sky in it, the room's curtains behind the glass, the
    pane pale by day and warm as `lit` goes to 1. Returns anchors: glass (box), sill (x, y, w)."""
    s = look.S()
    n = C.clamp(night)
    if outside:
        return _window_out(ctx, x, y, w, h, n, curtains, blind, C.clamp(lit), t)
    b = (x - w / 2, y - h / 2, w, h)
    frame = C.mixc(s.paper, s.muted, 0.12)
    look.block(ctx, lambda: C.rrect(ctx, b[0] - w * 0.04, b[1] - w * 0.04, w * 1.08, h + w * 0.08, w * 0.02), frame, shadow=False)
    sky = C.mixc(_tone('sky'), C.shade(_tone('night'), -0.35), n)
    with C.clip(ctx, lambda: ctx.rectangle(*b)):
        C.rect(ctx, *b, sky)
        r = C.rnd(41)
        for i in range(14):
            sx, sy = b[0] + r.random() * w, b[1] + r.random() * h * 0.8
            tw = 0.6 + 0.4 * C.wob(t, 0.5, i)
            C.circle(ctx, sx, sy, w * 0.008, C.alpha(s.paper, n * tw))
        amb.crescent(ctx, b[0] + w * 0.74, b[1] + h * 0.26, w * 0.07, C.alpha(s.paper, n))
        for i in range(2):                                    # two clouds drifting, gone by night
            cx = b[0] + ((t * w * 0.012 * (1 + i * 0.6) + w * (0.2 + 0.55 * i)) % (w * 1.5)) - w * 0.25
            cy = b[1] + h * (0.25 + 0.3 * i)
            amb.cloud(ctx, cx, cy, w * 0.21, C.alpha(s.paper, 0.9 * (1 - n)), i + 3, t)
        if blind > 0.01:
            bh = h * C.clamp(blind)
            C.rect(ctx, b[0], b[1], w, bh, C.mixc(s.paper, s.muted, 0.25))
            for i in range(int(bh / (h * 0.06)) + 1):
                C.rect(ctx, b[0], b[1] + i * h * 0.06, w, h * 0.008, C.alpha(s.ink, 0.12))
    C.rect(ctx, x - w * 0.015, b[1], w * 0.03, h, frame)
    C.rect(ctx, b[0], y - w * 0.015, w, w * 0.03, frame)
    C.rect(ctx, b[0] - w * 0.08, b[1] + h + w * 0.03, w * 1.16, w * 0.045, C.mixc(s.paper, s.muted, 0.28), w * 0.01)
    if curtains:
        cc = s.col(curtains)
        C.rect(ctx, b[0] - w * 0.12, b[1] - w * 0.09, w * 1.24, w * 0.025, C.mixc(s.ink, s.muted, 0.4), w * 0.01)
        for sgn in (-1, 1):
            sway = w * 0.012 * C.wob(t, 0.2, sgn)
            ex = x + sgn * w * 0.5
            ctx.new_path(); ctx.move_to(ex + sgn * w * 0.12, b[1] - w * 0.08); ctx.line_to(ex - sgn * w * 0.14, b[1] - w * 0.08)
            ctx.curve_to(ex - sgn * w * 0.16, b[1] + h * 0.5, ex - sgn * w * 0.02 + sway, b[1] + h * 0.7, ex - sgn * w * 0.04 + sway, b[1] + h + w * 0.12)
            ctx.line_to(ex + sgn * w * 0.12, b[1] + h + w * 0.12); ctx.close_path()
            C.fill(ctx, cc)
            for q in (0.02, 0.07):
                C.line(ctx, [(ex + sgn * w * q, b[1] - w * 0.06), (ex + sgn * w * q + sway * 0.5, b[1] + h + w * 0.1)], C.alpha(s.ink, 0.08), w * 0.008)
    return {'glass': b, 'sill': (b[0] - w * 0.08, b[1] + h + w * 0.03, w * 1.16)}


def _window_out(ctx, x, y, w, h, n, curtains, blind, lit, t):
    """a house's window from the street: the frame, the dim or lit room, its curtains and blind behind the glass, a
    reflection by day, the bars, the sill"""
    s = look.S()
    b = (x - w / 2, y - h / 2, w, h)
    dark = lambda c: C.mixc(c, C.mixc(_tone('night'), s.ink, 0.35), 0.4 * n)
    frame = dark(C.mixc(s.paper, s.muted, 0.12))
    warm = C.mixc(s.accent, s.paper, 0.45)
    look.block(ctx, lambda: C.rrect(ctx, b[0] - w * 0.05, b[1] - w * 0.05, w * 1.1, h + w * 0.1, w * 0.02), frame, shadow=False)
    room = C.mixc(C.mixc(C.mixc(_tone('sky'), s.ink, 0.45), _tone('night'), 0.5 * n), warm, lit * (0.94 + 0.06 * C.wob(t, 0.3)))
    with C.clip(ctx, lambda: ctx.rectangle(*b)):
        C.rect(ctx, *b, room)
        if curtains:
            cc = C.mixc(C.mixc(s.col(curtains), room, 0.35 - 0.2 * lit), warm, 0.25 * lit)
            for sgn in (-1, 1):
                ex, sway = x + sgn * w * 0.5, w * 0.008 * C.wob(t, 0.2, sgn)
                ctx.new_path(); ctx.move_to(ex + sgn * 2, b[1]); ctx.line_to(ex - sgn * w * 0.24, b[1])
                ctx.curve_to(ex - sgn * w * 0.25, b[1] + h * 0.45, ex - sgn * w * 0.1 + sway, b[1] + h * 0.6, ex - sgn * w * 0.13 + sway, b[1] + h)
                ctx.line_to(ex + sgn * 2, b[1] + h); ctx.close_path(); C.fill(ctx, cc)
                for q in (0.05, 0.11):
                    C.line(ctx, [(ex - sgn * w * q, b[1]), (ex - sgn * w * q + sway * 0.5, b[1] + h)], C.alpha(s.ink, 0.1), w * 0.01)
        if blind > 0.01:
            bh = h * C.clamp(blind)
            C.rect(ctx, b[0], b[1], w, bh, C.mixc(C.mixc(s.paper, s.muted, 0.25), room, 0.25))
            for i in range(int(bh / (h * 0.06)) + 1):
                C.rect(ctx, b[0], b[1] + i * h * 0.06, w, h * 0.008, C.alpha(s.ink, 0.12))
        a = 0.2 * (1 - lit) * (1 - 0.8 * n)                      # the sky's reflection on the glass
        for u0, u1 in ((0.12, 0.42), (0.52, 0.62)):
            C.poly(ctx, [(b[0] + w * u0, b[1] + h), (b[0] + w * (u0 + 0.4), b[1]), (b[0] + w * (u1 + 0.4), b[1]), (b[0] + w * u1, b[1] + h)])
            C.fill(ctx, C.alpha(s.paper, a))
    C.rect(ctx, x - w * 0.018, b[1], w * 0.036, h, frame)
    C.rect(ctx, b[0], y - w * 0.018, w, w * 0.036, frame)
    C.rect(ctx, b[0] - w * 0.09, b[1] + h + w * 0.04, w * 1.18, w * 0.05, dark(C.mixc(s.paper, s.muted, 0.3)), w * 0.01)
    return {'glass': b, 'sill': (b[0] - w * 0.09, b[1] + h + w * 0.04, w * 1.18)}


def rug(ctx, x, y, w, h, col='soft', trim='paper'):
    """A rug lying on the floor, centred on (x, y), w wide and h deep as seen (already foreshortened): a border and
    fringes at both ends."""
    s = look.S()
    c = s.col(col)
    for sgn in (-1, 1):
        for i in range(9):
            fy = y - h * 0.42 + h * 0.84 * i / 8
            C.line(ctx, [(x + sgn * w * 0.5, fy), (x + sgn * (w * 0.5 + h * 0.12), fy)], s.col(trim), max(2.0, h * 0.03))
    look.block(ctx, lambda: C.oval(ctx, x, y, w / 2, h / 2) if False else C.rrect(ctx, x - w / 2, y - h / 2, w, h, h * 0.12), c, shadow=False)
    ctx.new_path(); C.rrect(ctx, x - w * 0.45, y - h * 0.36, w * 0.9, h * 0.72, h * 0.08)
    C.stroke(ctx, C.alpha(s.col(trim), 0.7), max(2.0, h * 0.035))


def table(ctx, x, y, w, h, col=None, shadow=True):
    """A table seen from the side on the floor at (x, y), w wide and h high. Returns anchors: top (y of the surface)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.55, w * 0.035, 0.22)
    for q in (-0.42, 0.42):
        C.rect(ctx, x + q * w - w * 0.02, y - h, w * 0.04, h, C.mixc(wood, s.ink, 0.25), w * 0.008)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h * 0.09 + w * 0.012, w * 0.012), wood, shadow=False)
    return {'top': y - h}


def chair(ctx, x, y, h, col=None, facing=1, shadow=True):
    """A plain chair from the side on the floor at (x, y), h tall to the top of its back; facing 1: the sitter looks
    right. Returns anchors: seat (x, y of the seat's top)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    f = 1 if facing >= 0 else -1
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.3, h * 0.03, 0.22)
    sy = y - h * 0.48
    dark = C.mixc(wood, s.ink, 0.25)
    C.rect(ctx, x + f * h * 0.17 - h * 0.02, sy, h * 0.04, h * 0.48, dark, h * 0.008)
    C.rect(ctx, x - f * h * 0.2 - h * 0.02, y - h, h * 0.04, h, dark, h * 0.008)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.23, sy - h * 0.03, h * 0.46, h * 0.06, h * 0.015), wood, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - f * h * 0.2 - h * 0.03, y - h, h * 0.06, h * 0.3, h * 0.02), wood, shadow=False)
    return {'seat': (x, sy - h * 0.03)}


def counter(ctx, x0, x1, y, h, col='paper', top=None, doors=None):
    """A kitchen counter along a wall from x0 to x1 on the floor at y, h high: a worktop with a lip, cupboard doors
    with handles, a dark plinth. doors: how many (default: one per 0.75 h). Returns anchors: top (y of the worktop)."""
    s = look.S()
    c = s.col(col)
    tc = C.mixc(_tone('wood'), s.paper, 0.15) if top is None else s.col(top)
    w = x1 - x0
    body = lambda: ctx.rectangle(x0, y - h, w, h)
    look.block(ctx, body, c, shadow=False)
    _shade(ctx, body, 0, y - h * 0.6, 0, y, 0.12)
    C.rect(ctx, x0, y - h * 0.08, w, h * 0.08, C.mixc(s.ink, s.muted, 0.3))
    n = doors or max(1, int(round(w / (h * 0.75))))
    dw = w / n
    for i in range(n):
        C.rect(ctx, x0 + dw * i + dw * 0.05, y - h * 0.88, dw * 0.9, h * 0.76, C.alpha(s.ink, 0.06), h * 0.02)
        C.rect(ctx, x0 + dw * i + dw * (0.8 if i % 2 == 0 else 0.14), y - h * 0.62, dw * 0.06, h * 0.16, _tone('metal'), dw * 0.03)
    look.block(ctx, lambda: C.rrect(ctx, x0 - h * 0.02, y - h - h * 0.06, w + h * 0.04, h * 0.08, h * 0.02), tc, shadow=False)
    return {'top': y - h - h * 0.06}


def _note(ctx, x, y, w, h, rot, i, k=1.0):
    """one paper note under its magnet, hung from (x, y); k 0..1 as it is stuck on: it comes in larger and settles"""
    s = look.S()
    c = C.mixc(s.paper, s.accent, 0.12) if i % 4 == 2 else s.col(('accent', 'soft', 'paper', 'secondary')[i % 4])

    def draw():
        C.rect(ctx, -w / 2, 0, w, h, c, w * 0.04)
        C.rect(ctx, -w / 2, h * 0.84, w, h * 0.16, C.alpha(s.ink, 0.07), w * 0.04)
        C.circle(ctx, 0, h * 0.1, w * 0.09, s.col(('primary', 'ink', 'secondary')[i % 3]))
    with C.at(ctx, x, y, rot=rot, scale=1.25 - 0.25 * k):
        C.group(ctx, draw, k)


def fridge(ctx, x, y, h, col='paper', notes=0, seed=1, t=0.0, shadow=True, door=0.0):
    """A fridge on the floor at (x, y), h tall: a freezer door over a main door, long handles, and `notes` (0 to 12,
    a fraction while the last one is stuck on) paper notes on the main door under round magnets, each a little crooked. Returns anchors: door (box),
    notes [(x, y, w, h)] (blank boxes for the film's words), top (y). door 0..1 swings the main door open on its right
    hinge to 110 degrees (ease it in the film): the light comes on inside over the shelves, and past 90 the door's own
    shelves show."""
    if door > 0:
        return _fridge_open(ctx, x, y, h, col, notes, seed, t, shadow, door)
    s = look.S()
    c = s.col(col)
    w = h * 0.44
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.06, 0.22)
    body = lambda: C.rrect(ctx, x - w / 2, y - h, w, h - h * 0.02, w * 0.06)
    C.rect(ctx, x - w * 0.42, y - h * 0.03, w * 0.84, h * 0.03, C.mixc(s.ink, s.muted, 0.3))
    look.block(ctx, body, c, shadow=False)
    _shade(ctx, body, x - w * 0.1, 0, x + w * 0.5, 0, 0.14)
    C.rect(ctx, x - w / 2, y - h * 0.7, w, h * 0.008, C.alpha(s.ink, 0.25))
    metal = _tone('metal')
    C.rect(ctx, x - w * 0.42, y - h * 0.9, w * 0.05, h * 0.14, metal, w * 0.025)
    C.rect(ctx, x - w * 0.42, y - h * 0.62, w * 0.05, h * 0.26, metal, w * 0.025)
    door = (x - w * 0.3, y - h * 0.66, w * 0.74, h * 0.6)
    r = C.rnd(seed * 13 + 1)
    out = []
    cols_, rows_ = 3, 4
    nw, nh = door[2] / cols_ * 0.8, door[3] / rows_ * 0.78
    for i in range(min(math.ceil(notes - 0.004), cols_ * rows_)):
        nx = door[0] + (i % cols_) * door[2] / cols_ + door[2] / cols_ * 0.1
        ny = door[1] + (i // cols_) * door[3] / rows_ + door[3] / rows_ * 0.12
        rot = r.uniform(-0.09, 0.09)
        _note(ctx, nx + nw / 2, ny, nw, nh, rot + 0.01 * C.wob(t, 0.2, i), i, min(1.0, notes - i))
        out.append((nx + nw * 0.1, ny + nh * 0.24, nw * 0.8, nh * 0.6))
    return {'door': door, 'notes': out, 'top': y - h}


def coffee_machine(ctx, x, y, h, pot=1.0, t=0.0, on=1.0, col=None, brew=0.0):
    """A filter coffee machine standing on a counter at (x, y), h tall: a body with a water tank, a glass pot on the
    hot plate filled to pot (0 empty .. 1 full), a power light, and steam that rises while there is coffee. brew 0..1
    runs it: coffee drips from the spout into the pot (raise pot with it in the film) and the tank gurgles. Returns
    anchors: pot (box), light, spout (where a drip falls from)."""
    s = look.S()
    c = C.mixc(s.ink, s.muted, 0.25) if col is None else s.col(col)
    w = h * 0.62
    body = [(x - w * 0.5, y), (x - w * 0.5, y - h), (x + w * 0.5, y - h), (x + w * 0.5, y - h * 0.68), (x - w * 0.08, y - h * 0.68),
            (x - w * 0.08, y - h * 0.1), (x + w * 0.5, y - h * 0.1), (x + w * 0.5, y)]
    look.block(ctx, lambda: _rpoly(ctx, body, h * 0.03), c, shadow=False)
    _shade(ctx, lambda: _rpoly(ctx, body, h * 0.03), x - w * 0.5, 0, x + w * 0.5, 0, 0.16)
    C.rect(ctx, x - w * 0.42, y - h * 0.92, w * 0.24, h * 0.5, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.55), w * 0.03)   # the water tank
    C.rect(ctx, x - w * 0.42, y - h * 0.92 + h * 0.5 * 0.35, w * 0.24, h * 0.5 * 0.65, C.alpha(s.primary, 0.3), w * 0.03)
    light = (x + w * 0.36, y - h * 0.84)
    C.circle(ctx, *light, w * 0.035, C.mixc(C.mixc(s.ink, s.muted, 0.4), _tone('alarm'), C.clamp(on)))
    spout = (x + w * 0.2, y - h * 0.68)
    C.rect(ctx, spout[0] - w * 0.05, spout[1] - 1, w * 0.1, h * 0.035, C.mixc(c, s.ink, 0.3), w * 0.01)
    # the pot: glass, coffee to its level, a handle, a lid
    px, pw, ph = x + w * 0.2, w * 0.46, h * 0.44
    py = y - h * 0.1
    pot_box = (px - pw / 2, py - ph, pw, ph)
    jar = [(px - pw * 0.36, py - ph), (px + pw * 0.36, py - ph), (px + pw * 0.5, py - ph * 0.5), (px + pw * 0.44, py), (px - pw * 0.44, py), (px - pw * 0.5, py - ph * 0.5)]
    k = C.clamp(pot)
    with C.clip(ctx, lambda: _rpoly(ctx, jar, pw * 0.08)):
        C.rect(ctx, *pot_box, C.alpha(C.mixc(_tone('sky'), s.paper, 0.5), 0.5))
        lvl = py - ph * 0.86 * k
        C.rect(ctx, pot_box[0], lvl, pw, py - lvl + 2, C.mixc(_tone('wood'), s.ink, 0.55))
        C.rect(ctx, pot_box[0], lvl, pw, ph * 0.03, C.alpha(s.paper, 0.2 * (k > 0.02)))
        C.rect(ctx, px - pw * 0.34, py - ph * 0.9, pw * 0.08, ph * 0.7, C.alpha(s.paper, 0.3), pw * 0.04)
    C.rect(ctx, px - pw * 0.4, py - ph - h * 0.02, pw * 0.8, h * 0.035, C.mixc(c, s.ink, 0.2), h * 0.012)
    ctx.new_path(); ctx.arc(px + pw * 0.52, py - ph * 0.5, ph * 0.22, -1.2, 1.2); C.stroke(ctx, C.mixc(c, s.ink, 0.2), pw * 0.07)
    if k > 0.05 and on > 0.01:
        for i in range(3):                                    # steam: wisps that rise, drift and thin
            p = (t * 0.3 + i / 3) % 1.0
            sx = px + pw * 0.2 * math.sin(p * 5 + i * 2.1) + (i - 1) * pw * 0.14
            C.circle(ctx, sx, py - ph - h * 0.06 - p * h * 0.4, h * (0.025 + 0.03 * p), C.alpha(s.paper, 0.45 * k * (1 - p) * C.clamp(p * 5)))
    if brew > 0.01:
        b = C.clamp(brew)
        cof = C.mixc(_tone('wood'), s.ink, 0.55)
        C.rect(ctx, spout[0] - w * 0.012, spout[1] + h * 0.03, w * 0.024, (py - ph - h * 0.02) - spout[1] - h * 0.03, C.alpha(cof, 0.85 * b))
        with C.clip(ctx, lambda: _rpoly(ctx, jar, pw * 0.08)):
            lvl = py - ph * 0.86 * k
            for i in range(3):                           # drops falling inside the pot to the coffee
                p = (t * 2.4 + i / 3) % 1.0
                C.circle(ctx, px + pw * 0.0, py - ph + (lvl - py + ph) * p, w * 0.016, C.alpha(cof, 0.9 * b))
        for i in range(3):                               # the tank gurgles: bubbles rising in the water
            p = (t * 1.3 + i / 3) % 1.0
            C.circle(ctx, x - w * 0.3 + (i - 1) * w * 0.05, y - h * 0.46 - p * h * 0.28, w * 0.018, C.alpha(s.paper, 0.6 * b * (1 - p)))
    return {'pot': pot_box, 'light': light, 'spout': spout}


def shelf_unit(ctx, x, y, w, h, rows=4, stock=1.0, seed=1, col='paper', tags=True, shadow=True):
    """Shop shelving on the floor at (x, y), w wide and h tall: boards with generic goods (boxes, cans, bottles, jars
    in brand colours, no labels) that thin out from the far end of every board as stock falls from 1 to 0, and a
    blank price tag on the board's edge under each kind of goods. Returns anchors: tags [(x, y, w, h)] (blank boxes
    for the film's prices), boards [(x, y, w)], top (y)."""
    s = look.S()
    c = s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.58, w * 0.03, 0.2)
    x0 = x - w / 2
    look.block(ctx, lambda: C.rrect(ctx, x0, y - h, w, h, w * 0.01), C.mixc(c, s.ink, 0.12), shadow=False)
    C.rect(ctx, x0 + w * 0.02, y - h + w * 0.02, w * 0.96, h - w * 0.04, C.mixc(c, s.ink, 0.3))
    rh = (h - w * 0.04) / rows
    r = C.rnd(seed * 17 + 3)
    names = ('primary', 'secondary', 'accent', 'soft', 'paper')
    tag_boxes, boards = [], []
    kinds = ('box', 'can', 'bottle', 'jar')
    for i in range(rows):
        by = y - h + w * 0.02 + (i + 1) * rh - rh * 0.14     # the top of this board
        groups = 3
        gw = w * 0.92 / groups
        for g in range(groups):
            kind = kinds[(i + g + seed) % 4]
            colr = s.col(names[(i * 2 + g + seed) % 5])
            iw = gw / 4.4
            ih = rh * {'box': 0.62, 'can': 0.42, 'bottle': 0.7, 'jar': 0.5}[kind]
            n_full = 4
            keep = C.clamp(stock * 1.15 - 0.15 * r.random())
            full = ih
            for q in range(n_full):
                here = C.smooth(C.clamp((n_full * keep - q - 0.5) / 0.35))      # the last one along is the next to go
                if here <= 0:
                    break
                ih = full * here
                ix = x0 + w * 0.04 + g * gw + q * iw * 1.06
                if kind == 'box':
                    C.rect(ctx, ix, by - ih, iw * 0.92, ih, colr, iw * 0.06)
                    C.rect(ctx, ix + iw * 0.14, by - ih * 0.8, iw * 0.64, ih * 0.32, C.alpha(s.paper, 0.5), iw * 0.04)
                elif kind == 'can':
                    C.rect(ctx, ix + iw * 0.06, by - ih, iw * 0.8, ih, colr, iw * 0.1)
                    C.rect(ctx, ix + iw * 0.06, by - ih * 0.66, iw * 0.8, ih * 0.3, C.alpha(s.paper, 0.45))
                    C.rect(ctx, ix + iw * 0.06, by - ih, iw * 0.8, ih * 0.1, _tone('metal'), iw * 0.04)
                elif kind == 'bottle':
                    C.rect(ctx, ix + iw * 0.14, by - ih * 0.72, iw * 0.64, ih * 0.72, colr, iw * 0.14)
                    C.rect(ctx, ix + iw * 0.34, by - ih, iw * 0.24, ih * 0.34, colr, iw * 0.06)
                    C.rect(ctx, ix + iw * 0.32, by - ih, iw * 0.28, ih * 0.08, C.mixc(s.ink, s.muted, 0.3), iw * 0.03)
                else:
                    C.rect(ctx, ix + iw * 0.08, by - ih * 0.88, iw * 0.78, ih * 0.88, C.alpha(colr, 0.85), iw * 0.16)
                    C.rect(ctx, ix + iw * 0.14, by - ih, iw * 0.66, ih * 0.16, C.mixc(s.ink, s.muted, 0.2), iw * 0.05)
                C.rect(ctx, ix + iw * 0.74, by - ih * 0.9, iw * 0.1, ih * 0.8, C.alpha(s.ink, 0.1))
            if tags:
                tb = (x0 + w * 0.04 + g * gw + gw * 0.2, by + rh * 0.015, gw * 0.5, rh * 0.11)
                tag_boxes.append(tb)
        C.rect(ctx, x0 + w * 0.01, by, w * 0.98, rh * 0.14, C.mixc(c, s.muted, 0.2))
        for tb in tag_boxes[-3:] if tags else []:
            C.rect(ctx, *tb, s.paper, rh * 0.015)
        boards.append((x0 + w * 0.03, by, w * 0.94))
    return {'tags': tag_boxes, 'boards': boards, 'top': y - h}


def wall_clock(ctx, x, y, r, hours=10.15, t=0.0, col='paper', tick=False):
    """A round wall clock centred on (x, y): twelve marks, an hour and a minute hand set by hours (15.5 = half past
    three), and a second hand that sweeps with t (tick=True: it jumps once a second and quivers as it stops)."""
    s = look.S()
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    C.circle(ctx, x, y, r * 0.86, s.col(col))
    for i in range(12):
        a = i * C.TAU / 12
        C.line(ctx, [(x + r * 0.68 * math.cos(a), y + r * 0.68 * math.sin(a)), (x + r * 0.78 * math.cos(a), y + r * 0.78 * math.sin(a))], C.alpha(s.ink, 0.6), r * (0.05 if i % 3 == 0 else 0.025))
    ha = (hours % 12) / 12 * C.TAU - math.pi / 2
    ma = (hours % 1) * C.TAU - math.pi / 2
    sa = (t % 60) / 60 * C.TAU - math.pi / 2
    if tick:
        fr = t % 1.0
        sa = (math.floor(t % 60) - 1 + C.smooth(C.clamp(fr / 0.08)) + 0.25 * math.exp(-fr * 14) * math.sin(fr * 70) * (fr > 0.08)) / 60 * C.TAU - math.pi / 2
    C.line(ctx, [(x, y), (x + r * 0.42 * math.cos(ha), y + r * 0.42 * math.sin(ha))], s.ink, r * 0.08)
    C.line(ctx, [(x, y), (x + r * 0.64 * math.cos(ma), y + r * 0.64 * math.sin(ma))], s.ink, r * 0.055)
    C.line(ctx, [(x - r * 0.12 * math.cos(sa), y - r * 0.12 * math.sin(sa)), (x + r * 0.7 * math.cos(sa), y + r * 0.7 * math.sin(sa))], _tone('alarm'), r * 0.025)
    C.circle(ctx, x, y, r * 0.06, s.ink)


def bin(ctx, x, y, h, col=None, lid=0.0, shadow=True):
    """A pedal bin on the floor at (x, y), h tall; lid 0..1 tips the lid open."""
    s = look.S()
    c = _tone('metal') if col is None else s.col(col)
    w = h * 0.6
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.07, 0.22)
    body = [(x - w * 0.42, y - h * 0.86), (x + w * 0.42, y - h * 0.86), (x + w * 0.36, y), (x - w * 0.36, y)]
    look.block(ctx, lambda: _rpoly(ctx, body, w * 0.06), c, shadow=False)
    _shade(ctx, lambda: _rpoly(ctx, body, w * 0.06), x - w * 0.1, 0, x + w * 0.45, 0, 0.2)
    if lid > 0.001:                                       # the hinge, hidden by the shut lid, joins it to the rim
        C.group(ctx, lambda: C.rect(ctx, x - w * 0.47, y - h * 0.89, w * 0.14, h * 0.06, C.mixc(c, s.ink, 0.3), h * 0.02),
                C.clamp(lid * 10))
    with C.at(ctx, x - w * 0.46, y - h * 0.86, rot=-0.9 * C.smooth(C.clamp(lid))):
        look.block(ctx, lambda: C.rrect(ctx, 0, -h * 0.1, w * 0.92, h * 0.1, h * 0.04), C.mixc(c, s.ink, 0.15), shadow=False)
    C.rect(ctx, x - w * 0.14, y - h * 0.03, w * 0.28, h * 0.03, C.mixc(s.ink, s.muted, 0.3), h * 0.01)


def mailbox(ctx, x, y, h, col='primary', flag=0.0, shadow=True):
    """A mailbox on a post on the ground at (x, y), h tall; flag 0..1 raises its flag. Returns anchors: slot (box)."""
    s = look.S()
    c = s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.12, h * 0.015, 0.22)
    C.rect(ctx, x - h * 0.03, y - h * 0.7, h * 0.06, h * 0.7, _tone('wood'), h * 0.01)
    bw, bh = h * 0.5, h * 0.3
    box = lambda: C.rrect(ctx, x - bw / 2, y - h, bw, bh, bh * 0.45)
    look.block(ctx, box, c, shadow=False)
    C.rect(ctx, x - bw / 2, y - h + bh * 0.5, bw, bh * 0.5, c, bh * 0.06)
    _shade(ctx, lambda: C.rrect(ctx, x - bw / 2, y - h, bw, bh, bh * 0.2), 0, y - h, 0, y - h + bh, 0.18)
    slot = (x - bw * 0.3, y - h + bh * 0.42, bw * 0.6, bh * 0.1)
    C.rect(ctx, *slot, C.alpha(s.ink, 0.5), bh * 0.04)
    with C.at(ctx, x + bw * 0.3, y - h + bh * 0.7, rot=-math.pi / 2 * C.smooth(C.clamp(flag))):
        C.rect(ctx, 0, -h * 0.012, bw * 0.3, h * 0.024, _tone('alarm'), h * 0.008)
        C.rect(ctx, bw * 0.2, -h * 0.05, bw * 0.12, h * 0.07, _tone('alarm'), h * 0.008)
    return {'slot': slot}


def bed(ctx, x, y, w, col='primary', sheet_col='paper', sleeper=0.0, head=-1, shadow=True, lying=None):
    """A bed from the side on the floor at (x, y), w long: a headboard at the `head` end (-1 left, 1 right), a
    mattress, a pillow and a duvet. sleeper 0..1 raises the duvet over someone lying under it: lying(pillow, my)
    draws them (figure.lie) on the mattress's top my, their head on the pillow point, before the duvet goes over them;
    it may return how high they reach under it (a y on the screen), and the duvet lies over that.
    Returns anchors: pillow (where a head rests), top (y of the duvet), edge (where someone sits up: x, y), foot (x of
    the foot end)."""
    s = look.S()
    f = 1 if head >= 0 else -1
    wood = _tone('wood')
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.56, w * 0.03, 0.25)
    my = y - w * 0.2                                           # the mattress's top
    hx = x + f * w * 0.5
    look.block(ctx, lambda: C.rrect(ctx, min(hx, hx - f * w * 0.035), y - w * 0.42, w * 0.035, w * 0.42, w * 0.012), wood, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, min(x - f * w * 0.5, x - f * w * 0.5 + f * w * 0.025), y - w * 0.22, w * 0.025, w * 0.22, w * 0.008), wood, shadow=False)
    C.rect(ctx, x - w * 0.47, y - w * 0.09, w * 0.94, w * 0.05, C.mixc(wood, s.ink, 0.2), w * 0.008)
    for q in (-0.43, 0.43):
        C.rect(ctx, x + q * w - w * 0.012, y - w * 0.045, w * 0.024, w * 0.045, C.mixc(wood, s.ink, 0.35))
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.47, my, w * 0.94, w * 0.115, w * 0.03), C.mixc(s.col(sheet_col), s.muted, 0.12), shadow=False)
    px = x + f * w * 0.36
    look.block(ctx, lambda: C.rrect(ctx, px - w * 0.085, my - w * 0.055, w * 0.17, w * 0.07, w * 0.03), s.col(sheet_col), shadow=False)
    k = C.smooth(C.clamp(sleeper))
    d0, d1 = x + f * w * 0.26, x - f * w * 0.465
    top = my - w * (0.02 + 0.075 * k)
    foot = top + w * 0.02 * k
    high = lying((px, my - w * 0.055), my) if lying else None
    rise = 0.0 if high is None else max(0.0, top - high + w * 0.012)       # over a round belly, and down again to the feet
    slope = (foot - top) * 0.14 / (abs(d1 - d0) / w - 0.2)
    top -= rise
    duvet = [(d0, my + w * 0.02), (d0, top + w * 0.03 * k), (d0 - f * w * 0.1, top), (d0 - f * w * 0.24, top + slope),
             (d1 + f * w * 0.1, foot), (d1, my), (d1, my + w * 0.1), (d0, my + w * 0.1)]
    look.block(ctx, lambda: _rpoly(ctx, duvet, w * 0.025), s.col(col), shadow=False)
    _shade(ctx, lambda: _rpoly(ctx, duvet, w * 0.025), 0, top, 0, my + w * 0.1, 0.2)
    C.line(ctx, [(d0 - f * w * 0.01, my + w * 0.03), (d0 - f * w * 0.01, my + w * 0.09)], C.alpha(s.paper, 0.35), w * 0.012)
    return {'pillow': (px, my - w * 0.055), 'top': top, 'edge': (x, my), 'foot': d1}


def nightstand(ctx, x, y, h, col=None, shadow=True):
    """A bedside table on the floor at (x, y), h tall, with a drawer. Returns anchors: top (x, y of the surface)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    w = h * 0.8
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, h * 0.04, 0.22)
    for q in (-0.4, 0.4):
        C.rect(ctx, x + q * w - h * 0.025, y - h * 0.2, h * 0.05, h * 0.2, C.mixc(wood, s.ink, 0.3))
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h * 0.84, h * 0.04), wood, shadow=False)
    C.rect(ctx, x - w * 0.4, y - h * 0.84, w * 0.8, h * 0.28, C.mixc(wood, s.ink, 0.12), h * 0.02)
    C.circle(ctx, x, y - h * 0.7, h * 0.03, C.mixc(wood, s.ink, 0.45))
    return {'top': (x, y - h)}


def phone(ctx, x, y, h, on=0.0, lying=False, col=None, buzz=0.0, t=0.0, ring=0.0):
    """A phone standing on its lower edge at (x, y), h tall, or lying flat on a surface (lying=True, seen edge on
    with its glow above it). on 0..1 lights the screen and throws a glow; buzz 0..1 shakes it. Returns anchors:
    screen (a blank box; the edge when lying), glow (the middle of the light). ring 0..1 adds the buzz marks that
    pulse out from both sides (lying: from both ends) with t."""
    s = look.S()
    body = C.mixc(s.ink, s.muted, 0.15) if col is None else s.col(col)
    lit = C.mixc(_tone('screen'), _tone('glow'), 0.75 * C.clamp(on))
    x += math.sin(t * 60) * h * 0.02 * buzz
    if lying:
        w = h
        if on > 0.01:
            _glow(ctx, x, y - h * 0.05, h * 1.6, _tone('glow'), 0.5 * on)
            ctx.set_source(C.lgrad(0, y - h * 1.3, 0, y, [(0, C.alpha(_tone('glow'), 0.0)), (1, C.alpha(_tone('glow'), 0.35 * on))]))
            C.poly(ctx, [(x - w * 0.45, y - h * 0.06), (x + w * 0.45, y - h * 0.06), (x + w * 0.95, y - h * 1.3), (x - w * 0.95, y - h * 1.3)]); ctx.fill()
        look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h * 0.08, w, h * 0.08, h * 0.03), body, shadow=False)
        C.rect(ctx, x - w * 0.45, y - h * 0.085, w * 0.9, h * 0.025, lit)
        if ring > 0.01:
            _ring_marks(ctx, x, y - h * 0.05, w * 0.55, h * 0.05, ring, t, h)
        return {'screen': (x - w * 0.45, y - h * 0.085, w * 0.9, h * 0.025), 'glow': (x, y - h * 0.5)}
    w = h * 0.5
    if on > 0.01:
        _glow(ctx, x, y - h / 2, h * 1.2, _tone('glow'), 0.45 * on)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h, w * 0.16), body, shadow=False)
    scr = (x - w * 0.42, y - h * 0.93, w * 0.84, h * 0.86)
    ctx.new_path(); C.rrect(ctx, *scr, w * 0.1); C.fill(ctx, lit)
    if ring > 0.01:
        _ring_marks(ctx, x, y - h / 2, w * 0.62, h * 0.3, ring, t, h)
    return {'screen': scr, 'glow': (x, y - h / 2)}


def _ring_marks(ctx, x, y, dx, span, ring, t, h):
    """buzz marks: two short arcs either side of (x, y), dx out, pulsing outward with t"""
    s = look.S()
    for q in (-1, 1):
        for j in range(2):
            p = (t * 3.0 + j * 0.5) % 1.0
            rr = span * (0.7 + 0.5 * j + 0.25 * p)
            ctx.new_path()
            a0 = 0.0 if q > 0 else math.pi
            ctx.arc(x + q * (dx - span * 0.6), y, rr, a0 - 0.55, a0 + 0.55)
            C.stroke(ctx, C.alpha(s.ink, 0.6 * C.clamp(ring) * (1 - 0.6 * p)), max(1.5, h * 0.025))


def desk(ctx, x, y, w, h, col=None, panel=True, shadow=True):
    """An office desk from the front on the floor at (x, y), w wide and h high: a top on two side panels with a
    modesty panel between them (panel=False: open, legs show). Returns anchors: top (y of the surface), under (box of
    the space below, where knees and bins go)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.54, w * 0.03, 0.22)
    dark = C.mixc(wood, s.ink, 0.22)
    if panel:
        C.rect(ctx, x - w * 0.46, y - h * 0.93, w * 0.92, h * 0.58, C.mixc(wood, s.ink, 0.12))   # up under the top: no gap
    for q in (-1, 1):
        C.rect(ctx, x + q * w * 0.47 - w * 0.015, y - h, w * 0.03, h, dark, w * 0.006)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h * 0.07 + w * 0.008, w * 0.008), wood, shadow=False)
    return {'top': y - h, 'under': (x - w * 0.45, y - h * 0.35, w * 0.9, h * 0.35)}


def monitor(ctx, x, y, w, on=1.0, back=False, t=0.0, col=None):
    """A monitor standing on a surface at (x, y), w wide: a foot, a neck and a 16:10 screen. on 0..1 lights it (a
    slow breathing glow); back=True shows its rear (a row of desks seen from the front). Returns anchors: screen (a
    blank box for the film's picture; the whole back when back=True), top (y)."""
    s = look.S()
    body = C.mixc(s.ink, s.muted, 0.2) if col is None else s.col(col)
    h = w * 0.62
    by = y - w * 0.16
    C.rect(ctx, x - w * 0.035, by - w * 0.02, w * 0.07, w * 0.18, C.mixc(body, s.ink, 0.25))
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.17, y - w * 0.03, w * 0.34, w * 0.03, w * 0.012), body, shadow=False)
    k = C.clamp(on) * (0.94 + 0.06 * C.wob(t, 0.3))
    if k > 0.01 and not back:
        _glow(ctx, x, by - h / 2, w * 0.8, _tone('glow'), 0.22 * k)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, by - h, w, h, w * 0.03), body, shadow=False)
    if back:
        C.rect(ctx, x - w * 0.12, by - h * 0.62, w * 0.24, h * 0.3, C.mixc(body, s.paper, 0.08), w * 0.02)
        return {'screen': (x - w / 2, by - h, w, h), 'top': by - h}
    scr = (x - w * 0.46, by - h + w * 0.035, w * 0.92, h - w * 0.09)
    C.rect(ctx, *scr, C.mixc(_tone('screen'), _tone('glow'), 0.22 * k), w * 0.008)
    return {'screen': scr, 'top': by - h}


def laptop(ctx, x, y, w, on=1.0, back=False, lid=1.0, col=None, t=0.0):
    """A laptop on a surface at (x, y), w wide, seen from the front (its screen faces the camera) or from behind
    (back=True: the lid's back with a blank mark, as on a cafe table). lid 0..1 opens it. Returns anchors: screen
    (a blank box; the lid's back when back=True), mark (the middle of the lid's back), top (y)."""
    s = look.S()
    body = _tone('metal') if col is None else s.col(col)
    k = C.smooth(C.clamp(lid))
    h = w * 0.62 * (0.12 + 0.88 * k)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.52, y - w * 0.03, w * 1.04, w * 0.03, w * 0.012), C.mixc(body, s.ink, 0.15), shadow=False)
    g = C.clamp(on) * k * (0.94 + 0.06 * C.wob(t, 0.3))
    if g > 0.01 and not back:
        _glow(ctx, x, y - h * 0.5, w * 0.75, _tone('glow'), 0.2 * g)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - w * 0.03 - h, w, h, w * 0.025), body, shadow=False)
    if back:
        C.circle(ctx, x, y - w * 0.03 - h / 2, w * 0.045 * k, C.mixc(body, s.paper, 0.35))
        return {'screen': (x - w * 0.44, y - w * 0.03 - h * 0.92, w * 0.88, h * 0.84), 'mark': (x, y - w * 0.03 - h / 2), 'top': y - w * 0.03 - h}
    scr = (x - w * 0.46, y - w * 0.03 - h + w * 0.03, w * 0.92, max(h - w * 0.07, 1))
    C.rect(ctx, *scr, C.mixc(_tone('screen'), _tone('glow'), 0.22 * g), w * 0.008)
    return {'screen': scr, 'mark': (x, y - w * 0.03 - h / 2), 'top': y - w * 0.03 - h}


def office_chair(ctx, x, y, h, col='primary', turn=0.0, shadow=True):
    """A swivel chair from the front on the floor at (x, y), h tall to the top of its back: a five-star base on
    castors, a gas lift, a seat and a tall back. turn (-1..1) swivels the back a little. Returns anchors: seat (x, y of the
    seat's top), back (box of the backrest)."""
    s = look.S()
    c = s.col(col)
    dark = C.mixc(s.ink, s.muted, 0.2)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.3, h * 0.03, 0.22)
    for q in (-0.26, -0.13, 0.13, 0.26):
        C.line(ctx, [(x, y - h * 0.1), (x + q * h, y - h * 0.03)], dark, h * 0.022)
        C.circle(ctx, x + q * h, y - h * 0.02, h * 0.02, C.mixc(dark, s.ink, 0.4))
    C.rect(ctx, x - h * 0.02, y - h * 0.42, h * 0.04, h * 0.33, C.mixc(_tone('metal'), s.ink, 0.2))
    sy = y - h * 0.45
    bx = x + turn * h * 0.05
    back = (bx - h * 0.2 * (1 - 0.25 * abs(turn)), y - h, h * 0.4 * (1 - 0.25 * abs(turn)), h * 0.46)
    C.rect(ctx, (x + bx) / 2 - h * 0.03, y - h * 0.6, h * 0.06, h * 0.13, dark, h * 0.01)    # the spine: back held on the seat
    look.block(ctx, lambda: C.rrect(ctx, *back, h * 0.06), c, shadow=False)
    _shade(ctx, lambda: C.rrect(ctx, *back, h * 0.06), 0, y - h, 0, y - h * 0.54, 0.14)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.24, sy - h * 0.035, h * 0.48, h * 0.085, h * 0.035), C.mixc(c, s.ink, 0.12), shadow=False)
    for q in (-1, 1):
        C.line(ctx, [(x + q * h * 0.25, sy), (x + q * h * 0.25, sy - h * 0.15), (x + q * h * 0.19, sy - h * 0.15)], dark, h * 0.022)
    return {'seat': (x, sy - h * 0.035), 'back': back}


def whiteboard(ctx, x, y, w, h, col='paper', legs=False, floor=None):
    """A whiteboard on the wall, its centre at (x, y), w by h: a thin frame, a pen tray with three pens and a wiper.
    legs=True stands it on a wheeled frame down to `floor` (y). Returns anchors: board (a blank box for the film's
    drawing), tray (y)."""
    s = look.S()
    metal = _tone('metal')
    if legs and floor is not None:
        for q in (-0.42, 0.42):
            C.rect(ctx, x + q * w - w * 0.008, y, w * 0.016, floor - y - w * 0.012, C.mixc(metal, s.ink, 0.2))
            C.rect(ctx, x + q * w - w * 0.05, floor - w * 0.02, w * 0.1, w * 0.012, C.mixc(metal, s.ink, 0.3), w * 0.005)
            for d_ in (-0.04, 0.04):
                C.circle(ctx, x + (q + d_) * w, floor - w * 0.008, w * 0.008, C.mixc(s.ink, s.muted, 0.2))
    C.soft_shadow(ctx, x, y + h / 2 + w * 0.012, w * 0.5, w * 0.012, 0.12) if not legs else None
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, w * 0.012), metal, shadow=False)
    board = (x - w / 2 + w * 0.012, y - h / 2 + w * 0.012, w - w * 0.024, h - w * 0.024)
    C.rect(ctx, *board, C.mixc(s.col(col), s.paper, 0.6), w * 0.006)
    _shade(ctx, lambda: ctx.rectangle(*board), x - w / 2, y - h / 2, x + w / 2, y + h / 2, 0.06)
    ty = y + h / 2
    C.rect(ctx, x - w * 0.3, ty, w * 0.6, w * 0.014, C.mixc(metal, s.ink, 0.25), w * 0.004)
    for i, c_ in enumerate(('primary', 'alarm', 'secondary')):
        cc = _tone('alarm') if c_ == 'alarm' else s.col(c_)
        C.rect(ctx, x - w * 0.24 + i * w * 0.09, ty - w * 0.012, w * 0.065, w * 0.012, cc, w * 0.005)
    C.rect(ctx, x + w * 0.14, ty - w * 0.02, w * 0.08, w * 0.02, C.mixc(s.ink, s.muted, 0.3), w * 0.005)
    return {'board': board, 'tray': ty}


def cup(ctx, x, y, h, col='paper', steam=1.0, t=0.0, kind='mug'):
    """A cup on a surface at (x, y), h tall. kind: 'mug' (a handle), 'paper' (a takeaway cup with a lid and a blank
    sleeve), 'glass'. steam 0..1 lets two slow wisps rise. Returns anchors: rim (x, y), sleeve (a blank box)."""
    s = look.S()
    c = s.col(col)
    if kind == 'paper':
        body = [(x - h * 0.27, y - h * 0.9), (x + h * 0.27, y - h * 0.9), (x + h * 0.2, y), (x - h * 0.2, y)]
        look.block(ctx, lambda: _rpoly(ctx, body, h * 0.03), c, shadow=False)
        sl = (x - h * 0.25, y - h * 0.62, h * 0.5, h * 0.3)
        C.rect(ctx, *sl, C.mixc(_tone('wood'), s.paper, 0.35))
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.31, y - h, h * 0.62, h * 0.13, h * 0.04), C.mixc(s.ink, s.muted, 0.35), shadow=False)
    elif kind == 'glass':
        body = [(x - h * 0.22, y - h), (x + h * 0.22, y - h), (x + h * 0.17, y), (x - h * 0.17, y)]
        ctx.new_path(); _rpoly(ctx, body, h * 0.03); C.fill(ctx, C.alpha(C.mixc(_tone('sky'), s.paper, 0.5), 0.55))
        C.rect(ctx, x - h * 0.19, y - h * 0.62, h * 0.38, h * 0.58, C.alpha(s.col(col), 0.55), h * 0.03)
        sl = (x - h * 0.17, y - h * 0.6, h * 0.34, h * 0.4)
    else:
        ctx.new_path(); ctx.arc(x + h * 0.3, y - h * 0.5, h * 0.2, -math.pi / 2, math.pi / 2)
        C.stroke(ctx, c, h * 0.09)
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.32, y - h, h * 0.64, h, h * 0.1), c, shadow=False)
        _shade(ctx, lambda: C.rrect(ctx, x - h * 0.32, y - h, h * 0.64, h, h * 0.1), x - h * 0.1, 0, x + h * 0.4, 0, 0.14)
        sl = (x - h * 0.24, y - h * 0.75, h * 0.48, h * 0.5)
    if steam > 0.01 and kind != 'glass':
        for i in (0, 1):
            ph_ = (t * 0.35 + i * 0.5) % 1.0
            a = math.sin(ph_ * math.pi) * 0.4 * steam
            sx_ = x + (i - 0.5) * h * 0.22 + math.sin(t * 1.3 + i * 2) * h * 0.06
            sy_ = y - h * 1.1 - ph_ * h * 0.9
            ctx.new_path(); ctx.move_to(sx_, sy_ + h * 0.3)
            ctx.curve_to(sx_ + h * 0.12, sy_ + h * 0.2, sx_ - h * 0.12, sy_ + h * 0.1, sx_, sy_)
            C.stroke(ctx, C.alpha(s.paper, a), h * 0.06)
    return {'rim': (x, y - h), 'sleeve': sl}


def cafe_table(ctx, x, y, w, h, col=None, shadow=True):
    """A round cafe table from the side on the floor at (x, y), w across and h high: a thin top on one pedestal with
    a round foot. Returns anchors: top (y of the surface)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    metal = C.mixc(s.ink, s.muted, 0.35)
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.4, w * 0.035, 0.22)
    C.rect(ctx, x - w * 0.025, y - h, w * 0.05, h, metal)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.22, y - w * 0.035, w * 0.44, w * 0.035, w * 0.015), metal, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, w * 0.05, w * 0.02), wood, shadow=False)
    return {'top': y - h}


def stool(ctx, x, y, h, col=None, shadow=True):
    """A bar stool on the floor at (x, y), h high: a round seat on four splayed legs with a foot ring. Returns
    anchors: seat (x, y of the seat's top)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    dark = C.mixc(s.ink, s.muted, 0.35)
    if shadow:
        C.soft_shadow(ctx, x, y, h * 0.24, h * 0.025, 0.2)
    for q in (-1, 1):
        C.line(ctx, [(x + q * h * 0.12, y - h * 0.95), (x + q * h * 0.2, y)], dark, h * 0.03)
    C.line(ctx, [(x - h * 0.165, y - h * 0.4), (x + h * 0.165, y - h * 0.4)], dark, h * 0.025)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.2, y - h, h * 0.4, h * 0.08, h * 0.035), wood, shadow=False)
    return {'seat': (x, y - h)}


def pendant(ctx, x, y, drop, r, lit=1.0, col='accent', t=0.0):
    """A pendant lamp hanging from the ceiling at (x, y) on a cord `drop` long, its shade r across; lit 0..1 throws a
    soft cone of light down. It sways a hair. Returns anchors: shade (x, y), bulb."""
    s = look.S()
    sw = math.sin(t * 0.9 + x * 0.01) * 0.012
    bx, by = x + math.sin(sw) * drop, y + math.cos(sw) * drop
    C.line(ctx, [(x, y), (bx, by - r * 0.5)], C.mixc(s.ink, s.muted, 0.3), max(r * 0.04, 1.5))
    k = C.clamp(lit) * (0.96 + 0.04 * C.wob(t, 0.4, x))
    if k > 0.01:
        ctx.set_source(C.lgrad(0, by, 0, by + r * 5, [(0, C.alpha(_warm(), 0.3 * k)), (1, C.alpha(_warm(), 0.0))]))
        C.poly(ctx, [(bx - r * 0.45, by), (bx + r * 0.45, by), (bx + r * 2.4, by + r * 5), (bx - r * 2.4, by + r * 5)]); ctx.fill()
        _glow(ctx, bx, by, r * 1.3, _warm(), 0.45 * k)
    shade = [(bx - r * 0.16, by - r * 0.5), (bx + r * 0.16, by - r * 0.5), (bx + r * 0.5, by), (bx - r * 0.5, by)]
    look.block(ctx, lambda: _rpoly(ctx, shade, r * 0.06), C.mixc(s.col(col), _warm(), 0.3 * k), shadow=False)
    C.circle(ctx, bx, by + r * 0.04, r * 0.12, C.mixc(s.paper, _warm(), 0.5 + 0.5 * k))
    return {'shade': (bx, by - r * 0.25), 'bulb': (bx, by)}


def stamp(ctx, x, y, h, press=0.0, col='primary', pad=True):
    """A rubber stamp over a surface at (x, y), h tall: a round handle on a block. press 0..1 brings it down from
    a hand's height onto the surface (ease it in the film, hold at 1 for a beat, then lift); pad=True puts an ink
    pad beside it. Returns anchors: mark (a blank box under the stamp for the film's word), handle (x, y), pad."""
    s = look.S()
    k = C.smooth(C.clamp(press))
    wood = _tone('wood')
    ink = s.col(col)
    px = x + h * 1.1
    if pad:
        look.block(ctx, lambda: C.rrect(ctx, px - h * 0.45, y - h * 0.14, h * 0.9, h * 0.14, h * 0.04), C.mixc(s.ink, s.muted, 0.3), shadow=False)
        C.rect(ctx, px - h * 0.38, y - h * 0.16, h * 0.76, h * 0.05, C.mixc(ink, s.ink, 0.25), h * 0.02)
    lift = h * 0.9 * (1 - k)
    by = y - lift
    C.soft_shadow(ctx, x, y, h * (0.42 - 0.12 * (1 - k)), h * 0.035, 0.12 + 0.14 * k)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.36, by - h * 0.3, h * 0.72, h * 0.3, h * 0.04), wood, shadow=False)
    C.rect(ctx, x - h * 0.36, by - h * 0.07, h * 0.72, h * 0.07, C.mixc(ink, s.ink, 0.2), h * 0.02)
    C.rect(ctx, x - h * 0.07, by - h * 0.72, h * 0.14, h * 0.44, C.mixc(wood, s.ink, 0.2))
    look.block(ctx, lambda: ctx.arc(x, by - h * 0.82, h * 0.18, 0, 2 * math.pi), wood, shadow=False)
    return {'mark': (x - h * 0.33, y - h * 0.02, h * 0.66, h * 0.04), 'handle': (x, by - h * 0.82), 'pad': (px, y - h * 0.16)}


def binders(ctx, x, y, w, h, seed=1, tilt=True):
    """A row of ring binders standing on a surface from x (left) for w pixels, h tall: fat spines in the brand's
    colours, each with a blank label and a finger hole; one leans when tilt is on. Returns the label boxes."""
    s = look.S()
    r = C.rnd(seed)
    cols = (s.primary, s.secondary, s.accent, C.mixc(s.ink, s.muted, 0.4), s.soft)
    labels = []
    xx = x
    i = 0
    while xx < x + w - h * 0.12:
        bw = h * r.uniform(0.16, 0.24)
        if xx + bw > x + w:
            break
        c = cols[int(r.random() * len(cols)) % len(cols)]
        lean = 0.16 if tilt and i == 3 else 0.0
        with C.at(ctx, xx + bw, y, rot=lean):
            look.block(ctx, lambda bw=bw: C.rrect(ctx, -bw, -h, bw - h * 0.012, h, h * 0.02), c, shadow=False)
            C.rect(ctx, -bw * 0.82, -h * 0.82, bw * 0.6, h * 0.3, C.mixc(s.paper, c, 0.08), h * 0.01)
            C.circle(ctx, -bw * 0.52, -h * 0.2, bw * 0.16, C.mixc(c, s.ink, 0.35))
        labels.append((xx + bw * 0.18, y - h * 0.82, bw * 0.6, h * 0.3))
        xx += bw + (h * 0.1 if lean else 0)
        i += 1
    return labels


def stanchion(ctx, x, y, h, rope_to=None, col='alarm'):
    """A queue post on the floor at (x, y), h tall, with a rope sagging to the next post at rope_to (x) when given.
    Returns anchors: top (x, y)."""
    s = look.S()
    metal = C.mixc(_tone('metal'), s.accent, 0.25)
    rc = _tone('alarm') if col == 'alarm' else s.col(col)
    if rope_to is not None:
        ctx.new_path(); ctx.move_to(x, y - h * 0.9)
        ctx.curve_to(x + (rope_to - x) * 0.3, y - h * 0.62, x + (rope_to - x) * 0.7, y - h * 0.62, rope_to, y - h * 0.9)
        C.stroke(ctx, C.mixc(rc, s.ink, 0.15), h * 0.05)
    C.soft_shadow(ctx, x, y, h * 0.2, h * 0.025, 0.2)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.16, y - h * 0.05, h * 0.32, h * 0.05, h * 0.02), C.mixc(metal, s.ink, 0.2), shadow=False)
    C.rect(ctx, x - h * 0.025, y - h * 0.95, h * 0.05, h * 0.92, metal)
    C.circle(ctx, x, y - h * 0.97, h * 0.05, metal)
    return {'top': (x, y - h * 0.97)}


# ---------- the review sheet ----------
def _sheet_film(brand=None):
    import os, types
    from . import style
    from .scenes import standin
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    W, H = C.W, C.H
    gy = H * 0.82
    PH = H * 0.42

    def room(ctx, n=0.0):
        s = look.S()
        with C.bleed():
            C.rect(ctx, -50, -50, W + 100, H + 100, C.mixc(_tone('wall'), _tone('night'), 0.6 * n))
            C.rect(ctx, -50, gy, W + 100, H - gy + 50, C.mixc(_tone('floor'), s.ink, 0.3 * n))
            C.rect(ctx, -50, gy - 14, W + 100, 14, C.mixc(s.paper, s.muted, 0.3))

    def living(n):
        def fn(ctx, t):
            room(ctx, n)
            window(ctx, W * 0.2, H * 0.32, W * 0.2, H * 0.34, night=n, t=t)
            picture(ctx, W * 0.42, H * 0.25, W * 0.1, H * 0.2)
            picture(ctx, W * 0.53, H * 0.28, W * 0.07, H * 0.13, 'abstract', frame='ink')
            rug(ctx, W * 0.36, gy + H * 0.09, W * 0.5, H * 0.1)
            a = sofa(ctx, W * 0.34, gy, W * 0.4)
            standin(ctx, a['seats'][1][0], a['seats'][1][1] + PH * 0.08, PH * 0.75, 'bust')
            floor_lamp(ctx, W * 0.6, gy, PH * 1.05, lit=n, t=t)
            tv(ctx, W * 0.8, gy, W * 0.22, on=1.0, t=t)
            plant(ctx, W * 0.07, gy, PH * 0.6, t=t)
        fn.__name__ = f'window, pictures, sofa, rug, lamp, tv{" at night" if n else ""}'
        return fn

    def kitchen(ctx, t):
        room(ctx)
        a = counter(ctx, W * 0.26, W * 0.74, gy, PH * 0.52)
        coffee_machine(ctx, W * 0.36, a['top'], PH * 0.34, pot=0.6, t=t)
        coffee_machine(ctx, W * 0.52, a['top'], PH * 0.34, pot=0.0, t=t, on=0.0, col='primary')
        fridge(ctx, W * 0.14, gy, PH * 1.1, notes=7, t=t)
        wall_clock(ctx, W * 0.64, H * 0.2, H * 0.07, 15.5, t)
        bin(ctx, W * 0.8, gy, PH * 0.4, lid=0.5)
        table(ctx, W * 0.9, gy, W * 0.12, PH * 0.45)
        standin(ctx, W * 0.66, gy, PH, 'stand')
    kitchen.__name__ = 'fridge with notes, counter, coffee machines, clock, bin, table'

    def shopfloor(ctx, t):
        room(ctx)
        shelf_unit(ctx, W * 0.2, gy, W * 0.3, PH * 1.25, stock=1.0)
        shelf_unit(ctx, W * 0.52, gy, W * 0.3, PH * 1.25, stock=0.45, seed=2)
        shelf_unit(ctx, W * 0.84, gy, W * 0.3, PH * 1.25, stock=0.0, seed=3)
        standin(ctx, W * 0.36, gy + H * 0.08, PH, 'stand')
    shopfloor.__name__ = 'shelf unit: stock 1, 0.45, 0'

    def odds(ctx, t):
        room(ctx)
        bookshelf(ctx, W * 0.14, gy, W * 0.2, PH * 1.3)
        plant(ctx, W * 0.3, gy, PH * 0.7, 'snake', t=t)
        plant(ctx, W * 0.38, gy, PH * 0.45, 'cactus', pot='soft', t=t)
        plant(ctx, W * 0.46, gy, PH * 0.6, 'leafy', pot='primary', t=t)
        parcel(ctx, W * 0.58, gy, W * 0.1)
        b = parcel(ctx, W * 0.685, gy, W * 0.07, W * 0.07)
        parcel(ctx, W * 0.6, gy - W * 0.072, W * 0.06, W * 0.045, rot=0.06)
        chair(ctx, W * 0.78, gy, PH * 0.55)
        mailbox(ctx, W * 0.845, gy, PH * 0.7, flag=1.0)
        mailbox(ctx, W * 0.945, gy, PH * 0.7, col='secondary')
    odds.__name__ = 'bookshelf, plants, parcels, chair, mailboxes'
    def bedroom(n):
        def fn(ctx, t):
            room(ctx, n)
            window(ctx, W * 0.74, H * 0.3, W * 0.16, H * 0.3, night=1.0, t=t)
            a = bed(ctx, W * 0.36, gy, W * 0.5, sleeper=n)
            if n:
                standin(ctx, a['pillow'][0], a['pillow'][1] + PH * 0.1, PH * 0.42, 'bust')
            b = nightstand(ctx, W * 0.045, gy, PH * 0.42)
            phone(ctx, b['top'][0], b['top'][1], PH * 0.2, on=n, lying=True, t=t)
            c = nightstand(ctx, W * 0.9, gy, PH * 0.42, col='soft')
            phone(ctx, c['top'][0] - PH * 0.08, c['top'][1], PH * 0.24, on=1.0)
            cup(ctx, c['top'][0] + PH * 0.1, c['top'][1], PH * 0.1, t=t)
        fn.__name__ = 'bed, nightstands, phones (lying, standing), cup' + (': someone asleep' if n else '')
        return fn

    def office(ctx, t):
        room(ctx)
        whiteboard(ctx, W * 0.2, H * 0.3, W * 0.3, H * 0.34)
        a = desk(ctx, W * 0.56, gy, W * 0.32, PH * 0.6)
        monitor(ctx, W * 0.5, a['top'], W * 0.13, t=t)
        laptop(ctx, W * 0.64, a['top'], W * 0.1, t=t)
        cup(ctx, W * 0.42, a['top'], PH * 0.09, 'primary', t=t)
        office_chair(ctx, W * 0.84, gy, PH * 0.82)
        b = desk(ctx, W * 0.16, gy, W * 0.24, PH * 0.6, panel=False)
        monitor(ctx, W * 0.13, b['top'], W * 0.11, back=True)
        laptop(ctx, W * 0.22, b['top'], W * 0.08, back=True)
        standin(ctx, W * 0.96, gy, PH, 'stand')
    office.__name__ = 'whiteboard, desks, monitor (front, back), laptop (front, back), office chair'

    def cafe(ctx, t):
        room(ctx)
        for i, q in enumerate((0.2, 0.5, 0.8)):
            pendant(ctx, W * q, -10, H * 0.26, H * 0.09, lit=1.0, col=('accent', 'primary', 'secondary')[i], t=t)
        a = cafe_table(ctx, W * 0.3, gy, W * 0.2, PH * 0.6)
        laptop(ctx, W * 0.29, a['top'], W * 0.09, back=True)
        cup(ctx, W * 0.37, a['top'], PH * 0.11, kind='paper', t=t)
        stool(ctx, W * 0.14, gy, PH * 0.5)
        stool(ctx, W * 0.46, gy, PH * 0.5, col='primary')
        b = cafe_table(ctx, W * 0.72, gy, W * 0.16, PH * 0.6)
        cup(ctx, W * 0.69, b['top'], PH * 0.09, 'accent', t=t)
        cup(ctx, W * 0.75, b['top'], PH * 0.12, 'secondary', kind='glass')
        whiteboard(ctx, W * 0.91, H * 0.36, W * 0.13, H * 0.3, legs=True, floor=gy)
    cafe.__name__ = 'pendant lamps, cafe tables, stools, cups (paper, mug, glass), board on wheels'
    def paperwork(ctx, t):
        room(ctx)
        a = counter(ctx, W * 0.1, W * 0.62, gy, PH * 0.6)
        binders(ctx, W * 0.13, a['top'], W * 0.2, PH * 0.3)
        stamp(ctx, W * 0.4, a['top'], PH * 0.2, press=0.0)
        stamp(ctx, W * 0.53, a['top'], PH * 0.2, press=1.0, col='secondary', pad=False)
        for i in range(3):
            stanchion(ctx, W * (0.7 + 0.11 * i), gy, PH * 0.5, rope_to=W * (0.81 + 0.11 * i) if i < 2 else None)
    paperwork.__name__ = 'binders, stamp (up, pressed), queue posts'
    shots = [living(0), living(1), kitchen, shopfloor, odds, bedroom(0), bedroom(1), office, cafe, paperwork]
    return types.SimpleNamespace(DUR=float(len(shots)), SHOTS=[(float(i), float(i + 1), fn) for i, fn in enumerate(shots)], _dir=root)


def sheet(path, brand=None, cols=2, tw=1200):
    """a contact sheet of every prop, in the given brand (default: examples/blank)"""
    from . import render
    m = _sheet_film(brand)
    render._film = m
    return render.sheet(m, path, cols=cols, tw=tw)


def push_button(ctx, x, y, r, press=0.0, col='alarm', glow=0.0, plate=True):
    """A big physical push button seen from a little above, sitting on the surface at y, its cap r wide: a dark
    round collar, a cap shaded round its side, a bevelled rim and a soft highlight on top (one colour, no bands).
    press 0..1 sinks the cap into the collar; glow 0..1 a soft halo. Returns anchors: top (the middle of the cap's
    face, where a hand lands) and plate (a blank box on the collar's front for a label, or None)."""
    s = look.S()
    c = s.col(col)
    d = C.clamp(press) * r * 0.2
    if glow > 0:
        import cairo
        g = cairo.RadialGradient(x, y - r * 0.4, 0, x, y - r * 0.4, r * 2.2)
        g.add_color_stop_rgba(0, *C.alpha(c, 0.45 * glow)); g.add_color_stop_rgba(1, *C.alpha(c, 0.0))
        ctx.set_source(g); ctx.arc(x, y - r * 0.4, r * 2.2, 0, C.TAU); ctx.fill()
    ell = lambda cx, cy, rr, ry: (ctx.save(), ctx.translate(cx, cy), ctx.scale(1, ry), ctx.arc(0, 0, rr, 0, C.TAU), ctx.restore())
    collar = C.mixc(s.ink, _tone('metal'), 0.3)
    # the collar: a short dark drum the cap sinks into
    ch = r * 0.28
    def collar_path():
        ctx.new_path()
        ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.32); ctx.arc(0, 0, r * 1.3, 0, math.pi); ctx.restore()
        ctx.line_to(x - r * 1.3, y - ch)
        ctx.save(); ctx.translate(x, y - ch); ctx.scale(1, 0.32); ctx.arc(0, 0, r * 1.3, math.pi, 0); ctx.restore()
        ctx.close_path()
    look.block(ctx, collar_path, collar)
    ctx.new_path(); ell(x, y - ch, r * 1.12, 0.32); C.fill(ctx, C.mixc(collar, s.ink, 0.5))      # the well
    top, bot = y - ch - r * 0.42 + d, y - ch + r * 0.02
    shade = C.mixc(c, s.ink, 0.4)

    def cap_path():
        ctx.new_path()
        ctx.save(); ctx.translate(x, bot); ctx.scale(1, 0.42); ctx.arc(0, 0, r, 0, math.pi); ctx.restore()
        ctx.line_to(x - r, top)
        ctx.save(); ctx.translate(x, top); ctx.scale(1, 0.42); ctx.arc(0, 0, r, math.pi, 0); ctx.restore()
        ctx.close_path()
    cap_path()
    ctx.set_source(C.lgrad(x - r, 0, x + r, 0, [(0, shade), (0.35, c), (0.6, C.mixc(c, s.paper, 0.08)), (1, shade)]))
    ctx.fill()
    look.ink(ctx, cap_path)
    face = lambda k: (ctx.new_path(), ell(x, top, r * k, 0.42))
    face(1.0); C.fill(ctx, C.mixc(c, s.paper, 0.2))
    face(0.86); C.fill(ctx, C.mixc(c, s.ink, 0.12))
    face(0.8); C.fill(ctx, c)
    look.ink(ctx, lambda: face(1.0))
    ctx.new_path(); ell(x - r * 0.24, top - r * 0.1, r * 0.32, 0.3); C.fill(ctx, C.alpha(s.paper, 0.3))
    box = None
    if plate:                                            # a small plate on the collar's front, upright
        pw, ph = r * 1.3, r * 0.34
        px, py = x - pw / 2, y - ch * 0.35
        look.block(ctx, lambda: C.rrect(ctx, px, py, pw, ph, ph * 0.3), s.ink)
        box = (px, py, pw, ph)
    C.log_box(ctx, x - r * 1.3, top - r * 0.42, r * 2.6, y + r * 0.42 - (top - r * 0.42), 'push button')
    return {'top': (x, top), 'plate': box}


# ---------- everyday things (round 2) ----------
# (helpers for older props that gained a state come first)
def _fridge_open(ctx, x, y, h, col, notes, seed, t, shadow, door):
    """fridge() with its main door swung open by door (0..1): the lit inside, its shelves and food, the door's inside"""
    s = look.S()
    c = s.col(col)
    w = h * 0.44
    if shadow:
        C.soft_shadow(ctx, x, y, w * 0.6, w * 0.06, 0.22)
    body = lambda: C.rrect(ctx, x - w / 2, y - h, w, h - h * 0.02, w * 0.06)
    C.rect(ctx, x - w * 0.42, y - h * 0.03, w * 0.84, h * 0.03, C.mixc(s.ink, s.muted, 0.3))
    look.block(ctx, body, c, shadow=False)
    _shade(ctx, body, x - w * 0.1, 0, x + w * 0.5, 0, 0.14)
    C.rect(ctx, x - w / 2, y - h * 0.7, w, h * 0.008, C.alpha(s.ink, 0.25))
    metal = _tone('metal')
    C.rect(ctx, x - w * 0.42, y - h * 0.9, w * 0.05, h * 0.14, metal, w * 0.025)
    a = C.clamp(door) * math.radians(110)
    lit = C.clamp(door * 5)
    y0, H = y - h * 0.69, h * 0.66
    cav = (x - w / 2 + w * 0.05, y0 + h * 0.01, w * 0.9, H - h * 0.03)
    inside = C.mixc(C.mixc(s.paper, s.muted, 0.35), C.mixc(s.paper, _tone('sky'), 0.15), lit)
    C.rect(ctx, *cav, inside, w * 0.03)
    _shade(ctx, lambda: ctx.rectangle(*cav), cav[0], cav[1], cav[0], cav[1] + cav[3], 0.12)
    r = C.rnd(seed * 29 + 4)
    names = ('primary', 'secondary', 'accent', 'soft')
    for i in range(3):                                   # glass shelves and what stands on them
        sy = cav[1] + cav[3] * (0.27 + i * 0.25)
        bx = cav[0] + cav[2] * 0.06
        while bx < cav[0] + cav[2] * 0.85:
            kind = r.choice(('jar', 'bottle', 'box', 'carton'))
            cc = s.col(r.choice(names))
            iw = cav[2] * {'jar': 0.16, 'bottle': 0.1, 'box': 0.22, 'carton': 0.14}[kind]
            ih = cav[3] * {'jar': 0.1, 'bottle': 0.19, 'box': 0.08, 'carton': 0.17}[kind]
            if bx + iw > cav[0] + cav[2] * 0.94:
                break
            if kind == 'bottle':
                look.block(ctx, lambda bx=bx, iw=iw, ih=ih, cc=cc: _rpoly(ctx, [(bx, sy), (bx, sy - ih * 0.7), (bx + iw * 0.3, sy - ih), (bx + iw * 0.7, sy - ih), (bx + iw, sy - ih * 0.7), (bx + iw, sy)], iw * 0.15), cc, shadow=False)
            else:
                look.block(ctx, lambda bx=bx, iw=iw, ih=ih: C.rrect(ctx, bx, sy - ih, iw, ih, iw * (0.25 if kind == 'jar' else 0.06)), cc if kind != 'carton' else s.paper, shadow=False)
                if kind == 'carton':
                    C.rect(ctx, bx, sy - ih * 0.6, iw, ih * 0.3, cc)
                if kind == 'jar':
                    C.rect(ctx, bx + iw * 0.1, sy - ih * 1.12, iw * 0.8, ih * 0.2, C.mixc(s.ink, s.muted, 0.3), iw * 0.05)
            bx += iw + cav[2] * r.uniform(0.03, 0.08)
        C.rect(ctx, cav[0], sy, cav[2], h * 0.008, C.alpha(C.mixc(_tone('sky'), s.paper, 0.4), 0.9))
    C.rect(ctx, cav[0] + cav[2] * 0.04, cav[1] + cav[3] * 0.8, cav[2] * 0.92, cav[3] * 0.17, C.alpha(C.mixc(_tone('sky'), s.paper, 0.5), 0.7), w * 0.02)
    if lit > 0.01 and _air():
        _glow(ctx, x, cav[1] + cav[3] * 0.2, w * 0.9, C.mixc(s.paper, _tone('sky'), 0.2), 0.35 * lit)
    r2 = C.rnd(seed * 13 + 1)
    def face(ctx_):
        look.block(ctx_, lambda: C.rrect(ctx_, 0, 0, w, H, w * 0.05), c, shadow=False)
        C.rect(ctx_, w * 0.88, h * 0.04, w * 0.05, h * 0.26, metal, w * 0.025)
        cols_, rows_ = 3, 4
        dw, dh = w * 0.74, h * 0.6
        nw, nh = dw / cols_ * 0.8, dh / rows_ * 0.78
        for i in range(min(math.ceil(notes - 0.004), cols_ * rows_)):
            nx = w * 0.04 + (i % cols_) * dw / cols_ + dw / cols_ * 0.1
            ny = h * 0.03 + (i // cols_) * dh / rows_ + dh / rows_ * 0.12
            rot = r2.uniform(-0.09, 0.09)
            _note(ctx_, nx + nw / 2, ny, nw, nh, rot, i, min(1.0, notes - i))
    def back(ctx_):
        look.block(ctx_, lambda: C.rrect(ctx_, 0, 0, w, H, w * 0.05), C.mixc(c, s.muted, 0.12), shadow=False)
        C.rect(ctx_, w * 0.06, h * 0.02, w * 0.88, H - h * 0.04, C.mixc(c, s.muted, 0.22), w * 0.04)
        for i in range(3):                               # the door's shelves with bottles
            by = H * (0.3 + i * 0.27)
            for j in range(4):
                look.block(ctx_, lambda j=j, by=by: C.rrect(ctx_, w * (0.14 + j * 0.19), by - h * 0.1, w * 0.13, h * 0.1, w * 0.04), s.col(names[(i + j) % 4]), shadow=False)
            C.rect(ctx_, w * 0.08, by - h * 0.035, w * 0.84, h * 0.04, C.alpha(C.mixc(_tone('sky'), s.paper, 0.5), 0.8), w * 0.01)
    _swing(ctx, x + w / 2, y0, w, H, a, face, back, col=C.mixc(c, s.muted, 0.3), thick=w * 0.12, side=-1)
    return {'door': (x - w * 0.3, y - h * 0.66, w * 0.74, h * 0.6), 'notes': [], 'top': y - h, 'inside': cav}



# Each one takes the point under its middle on the surface it stands on (or the point it hangs from, or its centre for
# a thing seen from above), draws in the look with the light from the upper left, writes no words, and returns
# anchors with 'box' = (x, y, w, h): the room it takes in every state it can be in (`python -m motionkit.props
# --check` measures that it stands on its line and stays inside that box).
_SOLID = [False]        # True while the stand check measures: shadows, glows, steam and spray are left out


def _air():
    """draw the air round a thing (its shadow, glow, steam, spray)? Not while the stand check measures the solid"""
    return not _SOLID[0]


def _ground(ctx, x, y, rx, ry, shadow=True, a=0.22):
    """the contact shadow of a thing standing at (x, y)"""
    if shadow and _air():
        C.soft_shadow(ctx, x, y, rx, ry, a)


def _solid(ctx, path_fn, col, x0, y0, x1, y1, a=0.16):
    """one solid part: its fill in the look, then the light across it (clear at (x0, y0), darkest at (x1, y1))"""
    look.block(ctx, path_fn, col, shadow=False)
    if a > 0:
        _shade(ctx, path_fn, x0, y0, x1, y1, a)


def _dark(c, k=0.3):
    s = look.S()
    return C.mixc(c, s.ink, k)


def _lite(c, k=0.3):
    s = look.S()
    return C.mixc(c, s.paper, k)


def backpack(ctx, x, y, h, col='primary', trim='accent', shadow=True):
    """A backpack standing on the floor at (x, y), h tall, from the front: a padded body with a rounded top, a zipped
    front pocket, a grab loop, side pockets and the shoulder straps curving out at its sides. Returns anchors: box,
    loop (where a hand lifts it), pocket (box)."""
    s = look.S()
    c = s.col(col)
    w = h * 0.7
    top = y - h * 0.92
    _ground(ctx, x, y, w * 0.62, h * 0.035, shadow)
    for sg in (-1, 1):                                   # the straps, behind: out at the sides and back in at the foot
        ctx.new_path(); ctx.move_to(x + sg * w * 0.28, top + h * 0.1)
        ctx.curve_to(x + sg * w * 0.66, top + h * 0.16, x + sg * w * 0.62, y - h * 0.34, x + sg * w * 0.42, y - h * 0.12)
        C.stroke(ctx, _dark(c, 0.34), w * 0.085)
        side = lambda sg=sg: C.rrect(ctx, x + sg * w * 0.5 - w * 0.09, y - h * 0.42, w * 0.18, h * 0.34, w * 0.07)
        _solid(ctx, side, _dark(c, 0.12), x - w * 0.5, 0, x + w * 0.6, 0, 0.14)
    def body():
        ctx.move_to(x - w * 0.5, y - h * 0.07)
        ctx.line_to(x - w * 0.5, top + h * 0.3)
        ctx.curve_to(x - w * 0.5, top + h * 0.02, x - w * 0.3, top, x, top)
        ctx.curve_to(x + w * 0.3, top, x + w * 0.5, top + h * 0.02, x + w * 0.5, top + h * 0.3)
        ctx.line_to(x + w * 0.5, y - h * 0.07)
        ctx.curve_to(x + w * 0.5, y - h * 0.01, x + w * 0.46, y, x + w * 0.38, y)
        ctx.line_to(x - w * 0.38, y)
        ctx.curve_to(x - w * 0.46, y, x - w * 0.5, y - h * 0.01, x - w * 0.5, y - h * 0.07)
        ctx.close_path()
    lw = h * 0.024                                       # the grab loop, its top on the box's top
    ctx.new_path(); ctx.move_to(x - w * 0.1, top + h * 0.02)
    ctx.curve_to(x - w * 0.1, y - h + lw * 0.2, x + w * 0.1, y - h + lw * 0.2, x + w * 0.1, top + h * 0.02)
    C.stroke(ctx, _dark(c, 0.34), lw)
    _solid(ctx, body, c, x - w * 0.2, 0, x + w * 0.55, 0, 0.2)
    _shade(ctx, body, 0, y - h * 0.3, 0, y, 0.1)
    ctx.new_path(); ctx.arc(x - w * 0.18, top + h * 0.2, w * 0.2, math.pi * 1.1, math.pi * 1.45)
    C.stroke(ctx, C.alpha(s.paper, 0.22), h * 0.016)
    ctx.new_path(); ctx.move_to(x - w * 0.43, top + h * 0.36)          # the main zip, round the top
    ctx.curve_to(x - w * 0.4, top + h * 0.05, x + w * 0.4, top + h * 0.05, x + w * 0.43, top + h * 0.36)
    C.stroke(ctx, _dark(c, 0.4), h * 0.01)
    C.rect(ctx, x + w * 0.4, top + h * 0.33, w * 0.05, h * 0.07, _tone('metal'), w * 0.015)
    pk = (x - w * 0.34, y - h * 0.47, w * 0.68, h * 0.38)
    pocket = lambda: C.rrect(ctx, *pk, w * 0.12)
    _solid(ctx, pocket, _dark(c, 0.07), pk[0], 0, pk[0] + pk[2] * 1.3, 0, 0.16)
    ctx.new_path(); ctx.move_to(pk[0] + w * 0.06, pk[1] + h * 0.06)
    ctx.curve_to(x - w * 0.1, pk[1] + h * 0.035, x + w * 0.1, pk[1] + h * 0.035, pk[0] + pk[2] - w * 0.06, pk[1] + h * 0.06)
    C.stroke(ctx, _dark(c, 0.4), h * 0.01)
    C.rect(ctx, x + w * 0.18, pk[1] + h * 0.045, w * 0.06, h * 0.09, s.col(trim), w * 0.02)
    return {'box': (x - w * 0.66, y - h, w * 1.32, h), 'loop': (x, y - h + lw), 'pocket': pk}


def umbrella(ctx, x, y, h, open_=1.0, col='primary', tip_down=False, shadow=True):
    """An umbrella h tall from the bottom of its crook (at y) to its tip. open_ 0..1 opens it: furled and strapped at 0,
    the ribs spreading into a scalloped dome at 1 (a little past it on the way, then back). tip_down=True: furled and
    standing on its tip with the crook up (lean it on a wall). Returns anchors: box (open or not), grip (where a hand
    holds it), tip."""
    s = look.S()
    c = s.col(col)
    k = C.clamp(open_)
    e = C.smooth(k) + 0.07 * math.sin(math.pi * C.clamp((k - 0.62) / 0.38))    # spreads, snaps a hair past, settles
    metal = C.mixc(s.ink, s.muted, 0.35)
    hr = h * 0.055
    lw = h * 0.026
    cy = -hr - lw / 2
    ya = -h * 0.9
    W = C.mix(h * 0.05, h * 0.56, e)
    D = C.mix(h * 0.6, h * 0.29, k)
    if tip_down:
        _ground(ctx, x, y, h * 0.06, h * 0.012, shadow)
    ctx.save(); ctx.translate(x, y - h if tip_down else y); ctx.scale(1, -1 if tip_down else 1)
    if True:
        ctx.new_path(); ctx.move_to(0, ya); ctx.line_to(0, cy)       # the shaft, then the crook
        ctx.arc(-hr, cy, hr, 0, math.pi); ctx.line_to(-2 * hr, cy - hr * 0.6)
        C.stroke(ctx, _dark(c, 0.45) if not tip_down else _dark(c, 0.45), lw)
        C.line(ctx, [(0, ya), (0, -h * 0.25)], metal, lw * 0.45)
        C.rect(ctx, -lw * 0.35, ya - h * 0.1, lw * 0.7, h * 0.1, metal, lw * 0.3)   # the tip
        n = 4
        tips = []
        for j in range(-n, n + 1):
            th = j / n * math.pi / 2
            tips.append((W * math.sin(th), ya + D + W * 0.07 * math.cos(th)))
        def canopy():
            ctx.move_to(*tips[0])
            ctx.curve_to(-W * 1.02, ya + D * 0.25, -W * 0.55, ya - D * 0.04 * k, 0, ya)
            ctx.curve_to(W * 0.55, ya - D * 0.04 * k, W * 1.02, ya + D * 0.25, *tips[-1])
            for a_, b_ in zip(tips[::-1], tips[::-1][1:]):
                sag = abs(a_[0] - b_[0]) * 0.2
                ctx.curve_to(a_[0] + (b_[0] - a_[0]) * 0.3, a_[1] - sag, a_[0] + (b_[0] - a_[0]) * 0.7, b_[1] - sag, *b_)
            ctx.close_path()
        _solid(ctx, canopy, c, -W * 0.6, 0, W * 1.1, 0, 0.24)
        if k > 0.05:
            for tx_, ty_ in tips[1:-1]:                  # the ribs: from the top out to every tip
                ctx.new_path(); ctx.move_to(0, ya)
                ctx.curve_to(tx_ * 0.45, ya + (ty_ - ya) * 0.05, tx_ * 0.9, ya + (ty_ - ya) * 0.4, tx_, ty_)
                C.stroke(ctx, C.alpha(_dark(c, 0.45), 0.5 * C.clamp(k * 3)), h * 0.008)
            with C.clip(ctx, canopy):
                ctx.new_path(); ctx.arc(-W * 0.2, ya + D * 0.75, W * 0.7, math.pi * 1.12, math.pi * 1.4)
                C.stroke(ctx, C.alpha(s.paper, 0.2 * k), h * 0.025)
        for tx_, ty_ in tips:
            C.circle(ctx, tx_, ty_, h * 0.008, metal)
        if k < 0.1:                                      # furled: a fold across it and the strap round it
            a_ = 1 - k / 0.1
            C.line(ctx, [(-W * 0.6, ya + D * 0.35), (W * 0.5, ya + D * 0.55)], C.alpha(_dark(c, 0.3), 0.6 * a_), h * 0.008)
            C.rect(ctx, -W * 1.05, ya + D * 0.62, W * 2.1, h * 0.04, C.alpha(_dark(c, 0.35), a_), h * 0.01)
    ctx.restore()
    if tip_down:
        return {'box': (x - h * 0.12, y - h, h * 0.24, h), 'grip': (x - hr, y - h + hr * 2), 'tip': (x, y)}
    return {'box': (x - h * 0.64, y - h, h * 1.28, h), 'grip': (x, y + cy - h * 0.05), 'tip': (x, y - h)}


def suitcase(ctx, x, y, h, col='secondary', handle=0.0, tag='accent', shadow=True):
    """A hard-shell trolley case on its wheels on the floor at (x, y), h tall (its handle down), from the front: a
    ribbed shell, wheels under the corners, a side grip with a blank tag (tag=None: none); handle 0..1 pulls the
    telescopic handle up. Returns anchors: box (with the handle all the way up), grip (the handle's top, where a
    hand pulls), label (the tag's blank face), top (y of the shell)."""
    s = look.S()
    c = s.col(col)
    w = h * 0.64
    wr = h * 0.042
    bot = y - wr * 1.6
    top = y - h
    _ground(ctx, x, y, w * 0.6, h * 0.03, shadow)
    dark = C.mixc(s.ink, s.muted, 0.25)
    for q in (-1, 1):
        wx = x + q * w * 0.34
        C.circle(ctx, wx, y - wr, wr, dark)
        C.circle(ctx, wx, y - wr, wr * 0.38, _tone('metal'))
        look.block(ctx, lambda wx=wx: C.rrect(ctx, wx - wr * 1.25, bot - wr * 0.5, wr * 2.5, wr * 1.3, wr * 0.5), C.mixc(dark, s.ink, 0.2), shadow=False)
    ext = h * 0.42 * C.clamp(handle)
    gy = top - h * 0.025 - ext                          # the grip's middle: down, it rests on the shell
    for q in (-1, 1):
        C.rect(ctx, x + q * w * 0.24 - h * 0.012, gy, h * 0.024, top - gy + h * 0.04, _tone('metal'), h * 0.006)
    look.block(ctx, lambda: C.rrect(ctx, x + w * 0.5 - h * 0.02, top + h * 0.3, h * 0.05, h * 0.16, h * 0.02), dark, shadow=False)
    shell = lambda: C.rrect(ctx, x - w / 2, top, w, bot - top, w * 0.12)
    _solid(ctx, shell, c, x - w * 0.3, 0, x + w * 0.6, 0, 0.2)
    _shade(ctx, shell, 0, top + (bot - top) * 0.5, 0, bot, 0.08)
    for q in (-0.22, 0.0, 0.22):                         # ribs: a lit edge and a shaded one
        C.rect(ctx, x + q * w - w * 0.03, top + h * 0.07, w * 0.03, bot - top - h * 0.14, C.alpha(s.paper, 0.16), w * 0.015)
        C.rect(ctx, x + q * w, top + h * 0.07, w * 0.03, bot - top - h * 0.14, C.alpha(s.ink, 0.1), w * 0.015)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.3, gy - h * 0.025, w * 0.6, h * 0.05, h * 0.022), dark, shadow=False)
    lab = None
    if tag:
        tx_, ty_ = x + w * 0.5 + h * 0.02, top + h * 0.36
        C.line(ctx, [(tx_, ty_), (tx_ + h * 0.04, ty_ + h * 0.1)], s.ink, h * 0.008)
        with C.at(ctx, tx_ + h * 0.04, ty_ + h * 0.1, rot=-0.12):
            look.block(ctx, lambda: C.rrect(ctx, -h * 0.05, 0, h * 0.1, h * 0.15, h * 0.02), s.col(tag), shadow=False)
            C.circle(ctx, 0, h * 0.025, h * 0.01, C.mixc(s.col(tag), s.ink, 0.4))
        lab = (tx_ + h * 0.0, ty_ + h * 0.15, h * 0.08, h * 0.08)
    return {'box': (x - w / 2 - h * 0.01, top - h * 0.475, w + h * 0.2, h * 1.475), 'grip': (x, gy), 'label': lab, 'top': top}


def helmet(ctx, x, y, w, col='accent', facing=1, shadow=True):
    """A bicycle helmet resting on its rim on a surface at (x, y), w long, from the side: a long shell with a pointed
    tail, vent slots running front to back, a short visor, the foam liner's edge and the straps meeting at a buckle on
    the surface. facing 1: the visor points right. Returns anchors: box, top (the crown)."""
    s = look.S()
    c = s.col(col)
    f = 1 if facing >= 0 else -1
    _ground(ctx, x, y, w * 0.5, w * 0.04, shadow)
    h = w * 0.5
    strap = C.mixc(s.ink, s.muted, 0.3)
    with C.at(ctx, x, y, sx=f, sy=1):
        bx_ = w * 0.06
        for sx_ in (-0.2, 0.22):                         # the straps: from the rim down to the buckle on the surface
            C.line(ctx, [(w * sx_, -h * 0.2), (bx_ + (w * 0.02 if sx_ > 0 else -w * 0.02), -w * 0.03)], strap, w * 0.02)
        look.block(ctx, lambda: C.rrect(ctx, bx_ - w * 0.045, -w * 0.04, w * 0.09, w * 0.04, w * 0.01), C.mixc(strap, s.ink, 0.35), shadow=False)
        liner = lambda: (ctx.move_to(-w * 0.47, 0), ctx.line_to(-w * 0.48, -h * 0.16),
                         ctx.curve_to(-w * 0.2, -h * 0.34, w * 0.2, -h * 0.34, w * 0.46, -h * 0.26),
                         ctx.line_to(w * 0.45, 0), ctx.curve_to(w * 0.2, -h * 0.2, -w * 0.2, -h * 0.2, -w * 0.47, 0), ctx.close_path())
        look.block(ctx, liner, C.mixc(s.paper, s.muted, 0.22), shadow=False)
        def shell():
            ctx.move_to(-w * 0.48, -h * 0.14)
            ctx.curve_to(-w * 0.53, -h * 0.3, -w * 0.52, -h * 0.5, -w * 0.46, -h * 0.66)
            ctx.curve_to(-w * 0.3, -h * 0.98, w * 0.05, -h * 1.02, w * 0.2, -h * 0.94)
            ctx.curve_to(w * 0.38, -h * 0.84, w * 0.48, -h * 0.6, w * 0.47, -h * 0.24)
            ctx.curve_to(w * 0.2, -h * 0.34, -w * 0.2, -h * 0.34, -w * 0.48, -h * 0.14)
            ctx.close_path()
        _solid(ctx, shell, c, -w * 0.2, -h, w * 0.5, -h * 0.2, 0.22)
        with C.clip(ctx, shell):
            for u0, d, ln in ((-0.3, 0.17, 0.16), (-0.08, 0.13, 0.17), (0.15, 0.17, 0.15), (-0.36, 0.42, 0.13), (-0.14, 0.36, 0.15), (0.08, 0.38, 0.13)):
                um = u0 + ln / 2                         # vent slots: lenses lying along the crown's slope
                cy_ = -h * (1.0 - 1.6 * (um - 0.02) ** 2) + h * d
                ang = math.atan2(-h * 3.2 * (um - 0.02), w)
                with C.at(ctx, w * um, cy_, rot=-ang):
                    slot = lambda ln=ln: (ctx.move_to(-w * ln / 2, 0), ctx.curve_to(-w * ln / 4, -h * 0.07, w * ln / 4, -h * 0.07, w * ln / 2, 0),
                                          ctx.curve_to(w * ln / 4, h * 0.05, -w * ln / 4, h * 0.05, -w * ln / 2, 0), ctx.close_path())
                    ctx.new_path(); slot(); C.fill(ctx, _dark(c, 0.62))
                    with C.clip(ctx, slot):
                        C.rect(ctx, -w * ln, h * 0.01, w * ln * 2, h * 0.05, C.alpha(_lite(c, 0.2), 0.9))
            ctx.new_path(); ctx.arc(-w * 0.06, -h * 0.3, w * 0.4, math.pi * 1.1, math.pi * 1.35)
            C.stroke(ctx, C.alpha(s.paper, 0.28), h * 0.04)
        look.block(ctx, lambda: _rpoly(ctx, [(w * 0.3, -h * 0.52), (w * 0.56, -h * 0.44), (w * 0.54, -h * 0.36), (w * 0.4, -h * 0.36)], w * 0.02), _dark(c, 0.3), shadow=False)
    bx = x - w * 0.53 if f > 0 else x - w * 0.56
    return {'box': (bx, y - h * 1.01, w * 1.09, h * 1.01), 'top': (x + f * w * 0.0, y - h)}


def handset(ctx, x, y, h, rot=0.0, col='paper', shadow=False):
    """an old telephone's handset h long, centred on (x, y), its two cups toward +x (turn it with rot, flip it with a
    negative scale). A coiled cord (`lines.coil`) leaves its lower end: (x, y + h / 2) when it is not turned."""
    c = look.S().col(col)
    with C.at(ctx, x, y, scale=h / 104, rot=rot):
        for sd in (-1, 1):
            with C.at(ctx, 9, sd * 36, rot=sd * -0.16):
                look.block(ctx, lambda: C.rrect(ctx, -9, -14, 25, 28, 8), C.shade(c, -0.16), shadow=False)

        def grip():
            ctx.new_path(); ctx.move_to(-2, -52)
            ctx.curve_to(16, -54, 18, -34, 8, -30); ctx.curve_to(0, -14, 0, 14, 8, 30)
            ctx.curve_to(18, 34, 16, 54, -2, 52); ctx.curve_to(-22, 34, -22, -34, -2, -52); ctx.close_path()
        look.block(ctx, grip, c, shadow=shadow)


def headphones(ctx, x, y, h, col='ink', pad='soft', shadow=True):
    """Over-ear headphones standing on their ear cups on a surface at (x, y), h tall, from the front: a padded
    headband, sliders and the cups seen edge on, their cushions facing in. Returns anchors: box, band (the top of the
    headband, where a hand picks them up)."""
    s = look.S()
    c = s.col(col)
    w = h * 0.9
    cw, ch = h * 0.17, h * 0.42
    _ground(ctx, x, y, w * 0.5, h * 0.03, shadow)
    metal = _tone('metal')
    bw = h * 0.06
    for q in (-1, 1):                                    # the sliders, from the band down into the cups' yokes
        C.line(ctx, [(x + q * (w * 0.5 - cw * 0.5), y - ch * 0.6), (x + q * (w * 0.5 - cw * 0.5), y - h * 0.62)], metal, h * 0.022)
    ctx.new_path(); ctx.move_to(x - w * 0.5 + cw * 0.5, y - h * 0.62)
    ctx.curve_to(x - w * 0.5 + cw * 0.3, y - h * 1.08 + bw, x + w * 0.5 - cw * 0.3, y - h * 1.08 + bw, x + w * 0.5 - cw * 0.5, y - h * 0.62)
    C.stroke(ctx, _dark(c, 0.05), bw)
    ctx.new_path(); ctx.move_to(x - w * 0.3, y - h * 0.88)
    ctx.curve_to(x - w * 0.2, y - h * 0.99, x + w * 0.2, y - h * 0.99, x + w * 0.3, y - h * 0.88)
    C.stroke(ctx, C.mixc(c, s.col(pad), 0.25), bw * 1.25)
    for q in (-1, 1):
        cx_ = x + q * (w * 0.5 - cw * 0.5)
        look.block(ctx, lambda cx_=cx_: C.rrect(ctx, cx_ - cw * 0.3, y - ch * 0.8, cw * 0.6, ch * 0.3, cw * 0.15), metal, shadow=False)
        cup = lambda cx_=cx_: C.rrect(ctx, cx_ - cw * 0.5, y - ch * 0.66, cw, ch * 0.66, cw * 0.4)
        _solid(ctx, cup, c, cx_ - cw, 0, cx_ + cw, 0, 0.2)
        cush = lambda cx_=cx_, q=q: C.rrect(ctx, cx_ - q * cw * 0.5 - (cw * 0.42 if q > 0 else 0), y - ch * 0.62, cw * 0.42, ch * 0.58, cw * 0.2)
        _solid(ctx, cush, s.col(pad), cx_ - cw, 0, cx_ + cw, 0, 0.18)
    return {'box': (x - w * 0.5, y - h, w, h), 'band': (x, y - h)}


def water_bottle(ctx, x, y, h, col='secondary', kind='flask', fill=0.7, shadow=True):
    """A water bottle standing on a surface at (x, y), h tall. kind 'flask': an insulated metal bottle with a loop
    cap and a soft shine; 'clear': a see-through bottle with water to fill (0..1) and a blank band for a label.
    Returns anchors: box, cap (the top), label (blank box, 'clear' only)."""
    s = look.S()
    c = s.col(col)
    w = h * 0.3
    _ground(ctx, x, y, w * 0.7, h * 0.02, shadow)
    neck = y - h * 0.8
    body = [(x - w / 2, y), (x - w / 2, neck + h * 0.1), (x - w * 0.34, neck), (x + w * 0.34, neck), (x + w / 2, neck + h * 0.1), (x + w / 2, y)]
    path = lambda: _rpoly(ctx, body, w * 0.16)
    lab = None
    if kind == 'clear':
        glass = C.mixc(_tone('sky'), s.paper, 0.45)
        ctx.new_path(); path(); C.fill(ctx, C.alpha(glass, 0.55))
        lv = y - (neck + h * 0.08 - y) * -C.clamp(fill) - 0.0
        lv = y - (y - neck - h * 0.06) * C.clamp(fill)
        with C.clip(ctx, path):
            C.rect(ctx, x - w, lv, w * 2, y - lv, C.alpha(C.mixc(_tone('sky'), s.primary, 0.3), 0.55))
            C.rect(ctx, x - w, lv - h * 0.006, w * 2, h * 0.012, C.alpha(s.paper, 0.5))
            C.rect(ctx, x - w * 0.36, neck + h * 0.12, w * 0.1, h * 0.6, C.alpha(s.paper, 0.45), w * 0.05)
        look.ink(ctx, path, col=C.alpha(_dark(glass, 0.4), 0.6))
        lab = (x - w / 2, y - h * 0.5, w, h * 0.2)
        C.rect(ctx, *lab, c)
        C.rect(ctx, lab[0], lab[1] + lab[3] * 0.75, lab[2], lab[3] * 0.25, C.alpha(s.ink, 0.1))
        capc = c
    else:
        _solid(ctx, path, c, x - w * 0.3, 0, x + w * 0.7, 0, 0.26)
        C.rect(ctx, x - w * 0.32, neck + h * 0.12, w * 0.1, h * 0.6, C.alpha(s.paper, 0.35), w * 0.05)
        C.rect(ctx, x - w / 2, y - h * 0.06, w, h * 0.012, C.alpha(s.ink, 0.12))
        capc = C.mixc(s.ink, s.muted, 0.3)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.36, y - h * 0.94, w * 0.72, h * 0.15, w * 0.08), capc, shadow=False)
    _shade(ctx, lambda: C.rrect(ctx, x - w * 0.36, y - h * 0.94, w * 0.72, h * 0.15, w * 0.08), x - w * 0.2, 0, x + w * 0.4, 0, 0.2)
    if kind != 'clear':                                  # the carry loop on the cap
        ctx.new_path(); ctx.move_to(x - w * 0.16, y - h * 0.93)
        ctx.curve_to(x - w * 0.16, y - h * 1.0 + h * 0.012, x + w * 0.16, y - h * 1.0 + h * 0.012, x + w * 0.16, y - h * 0.93)
        C.stroke(ctx, capc, h * 0.024)
    return {'box': (x - w / 2, y - h, w, h), 'cap': (x, y - h), 'label': lab}


def sneakers(ctx, x, y, w, col='paper', trim='primary', sole=None, facing=1, pair=True, shadow=True):
    """A pair of trainers on the floor at (x, y), each w long, from the side (the second a step behind and a shade
    darker; pair=False: one): a thick sole whose toe springs up, a padded collar, a tongue, laces on the instep, a toe
    cap and a heel tab. facing 1: toes to the right. Returns anchors: box, opening (where a foot goes in)."""
    s = look.S()
    f = 1 if facing >= 0 else -1
    up = s.col(col)
    so = C.mixc(s.paper, s.muted, 0.12) if sole is None else s.col(sole)
    tr = s.col(trim)
    _ground(ctx, x, y, w * (0.8 if pair else 0.55), w * 0.04, shadow)
    h = w * 0.4

    def one(ox, dk):
        u = lambda c_: C.mixc(c_, s.ink, dk)
        with C.at(ctx, x + ox, y, sx=f, sy=1):
            def upper():
                ctx.move_to(-w * 0.47, -h * 0.24)
                ctx.curve_to(-w * 0.5, -h * 0.5, -w * 0.49, -h * 0.76, -w * 0.43, -h * 0.86)
                ctx.curve_to(-w * 0.36, -h * 0.76, -w * 0.25, -h * 0.71, -w * 0.15, -h * 0.76)
                ctx.curve_to(-w * 0.13, -h * 0.9, -w * 0.1, -h * 0.99, -w * 0.05, -h * 0.99)
                ctx.curve_to(w * 0.0, -h * 0.99, w * 0.02, -h * 0.9, w * 0.04, -h * 0.84)
                ctx.curve_to(w * 0.14, -h * 0.72, w * 0.26, -h * 0.62, w * 0.36, -h * 0.56)
                ctx.curve_to(w * 0.46, -h * 0.5, w * 0.51, -h * 0.42, w * 0.5, -h * 0.3)
                ctx.line_to(w * 0.4, -h * 0.22)
                ctx.close_path()
            _solid(ctx, upper, u(up), -w * 0.2, -h, w * 0.5, 0, 0.16)
            with C.clip(ctx, upper):
                look.block(ctx, lambda: (ctx.move_to(w * 0.2, -h * 0.2), ctx.curve_to(w * 0.26, -h * 0.42, w * 0.4, -h * 0.5, w * 0.6, -h * 0.46),
                                         ctx.line_to(w * 0.6, -h * 0.1), ctx.close_path()), u(so), shadow=False)
                look.block(ctx, lambda: (ctx.move_to(-w * 0.55, -h * 0.1), ctx.line_to(-w * 0.55, -h * 0.95), ctx.line_to(-w * 0.43, -h * 0.95),
                                         ctx.curve_to(-w * 0.43, -h * 0.6, -w * 0.42, -h * 0.4, -w * 0.38, -h * 0.1), ctx.close_path()), u(tr), shadow=False)
                ctx.new_path(); ctx.move_to(-w * 0.34, -h * 0.26)       # a side panel's seam, no mark
                ctx.curve_to(-w * 0.12, -h * 0.3, w * 0.02, -h * 0.46, w * 0.1, -h * 0.68)
                C.stroke(ctx, C.alpha(s.ink, 0.14 + dk), h * 0.025)
            ctx.new_path(); ctx.move_to(-w * 0.42, -h * 0.84)            # the collar's padded opening
            ctx.curve_to(-w * 0.34, -h * 0.75, -w * 0.25, -h * 0.71, -w * 0.15, -h * 0.76)
            C.stroke(ctx, u(_dark(up, 0.4)), h * 0.07)
            ey = [(-w * 0.07 + i * w * 0.075, -h * 0.86 + i * h * 0.075) for i in range(5)]
            ctx.new_path(); ctx.move_to(*ey[0])                         # the eyestay along the instep
            for p_ in ey[1:]:
                ctx.line_to(*p_)
            C.stroke(ctx, u(_dark(up, 0.18)), h * 0.16)
            for (lx, ly) in ey[:4]:                     # laces across it, one per pair of eyelets
                C.line(ctx, [(lx - w * 0.01, ly - h * 0.07), (lx + w * 0.045, ly + h * 0.05)], u(C.mixc(s.paper, s.muted, 0.06)), h * 0.045)
            def sole_():
                ctx.move_to(-w * 0.5, -h * 0.05)
                ctx.line_to(-w * 0.5, -h * 0.28)
                ctx.curve_to(-w * 0.1, -h * 0.24, w * 0.25, -h * 0.22, w * 0.42, -h * 0.26)
                ctx.curve_to(w * 0.5, -h * 0.28, w * 0.55, -h * 0.24, w * 0.52, -h * 0.17)
                ctx.curve_to(w * 0.5, -h * 0.1, w * 0.44, -h * 0.05, w * 0.34, -h * 0.02)
                ctx.curve_to(w * 0.28, 0, w * 0.22, 0, w * 0.15, 0)
                ctx.line_to(-w * 0.45, 0)
                ctx.curve_to(-w * 0.49, 0, -w * 0.5, -h * 0.02, -w * 0.5, -h * 0.05)
                ctx.close_path()
            look.block(ctx, sole_, u(so), shadow=False)
            _shade(ctx, sole_, 0, -h * 0.28, 0, 0, 0.14)
            with C.clip(ctx, sole_):
                C.rect(ctx, -w * 0.5, -h * 0.08, w * 1.1, h * 0.03, C.alpha(s.ink, 0.1 + dk))

    if pair:
        one(-f * w * 0.34, 0.12)
        one(f * w * 0.14, 0.0)
        return {'box': (x - w * 0.86, y - h, w * 1.53, h) if f > 0 else (x - w * 0.67, y - h, w * 1.53, h),
                'opening': (x + f * (w * 0.14 - w * 0.28), y - h * 0.8)}
    one(0, 0.0)
    return {'box': (x - w * 0.52, y - h, w * 1.07, h), 'opening': (x - f * w * 0.28, y - h * 0.8)}


def coat_rack(ctx, x, y, h, coat='primary', hat='accent', scarf='secondary', t=0.0, col=None, shadow=True):
    """A standing coat rack on the floor at (x, y), h tall: three splayed feet, a turned pole with a knob, four
    hooks, and on them a coat, a knitted hat and a scarf (None leaves a hook bare); the coat sways a hair with t.
    Returns anchors: box, hooks [(x, y)] (where a hand hangs a thing)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    dk = _dark(wood, 0.25)
    _ground(ctx, x, y, h * 0.2, h * 0.02, shadow)
    hy = y - h * 0.86
    hooks = [(x - h * 0.13, hy - h * 0.035), (x + h * 0.13, hy - h * 0.035)]
    for q in (-1, 1):                                    # the feet
        C.line(ctx, [(x, y - h * 0.1), (x + q * h * 0.17, y - h * 0.012)], dk, h * 0.024)
        look.block(ctx, lambda q=q: C.rrect(ctx, x + q * h * 0.17 - h * 0.025, y - h * 0.022, h * 0.05, h * 0.022, h * 0.008), dk, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.02, y - h * 0.035, h * 0.04, h * 0.035, h * 0.01), dk, shadow=False)
    pole = lambda: C.rrect(ctx, x - h * 0.016, y - h * 0.95, h * 0.032, h * 0.87, h * 0.012)
    _solid(ctx, pole, wood, x - h * 0.016, 0, x + h * 0.03, 0, 0.25)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.03, y - h * 0.13, h * 0.06, h * 0.04, h * 0.015), wood, shadow=False)
    look.block(ctx, lambda: ctx.arc(x, y - h * 0.965, h * 0.035, 0, C.TAU), wood, shadow=False)
    for q in (-1, 1):                                    # hooks: out and up, a ball at the end
        ctx.new_path(); ctx.move_to(x, hy + h * 0.03); ctx.curve_to(x + q * h * 0.07, hy + h * 0.03, x + q * h * 0.13, hy + h * 0.01, x + q * h * 0.13, hy - h * 0.03)
        C.stroke(ctx, dk, h * 0.018)
        C.circle(ctx, x + q * h * 0.13, hy - h * 0.035, h * 0.014, dk)
    C.rect(ctx, x - h * 0.02, hy + h * 0.015, h * 0.04, h * 0.03, dk, h * 0.01)
    if scarf:                                            # a scarf over the left hook, both ends hanging
        sc = s.col(scarf)
        with C.at(ctx, hooks[0][0], hooks[0][1] + h * 0.01, rot=0.02 * C.wob(t, 0.2, 1)):
            for dx, ln in ((-h * 0.03, 0.36), (h * 0.02, 0.3)):
                look.block(ctx, lambda dx=dx, ln=ln: C.rrect(ctx, dx - h * 0.022, 0, h * 0.044, h * ln, h * 0.012), _dark(sc, 0.1 if dx < 0 else 0.0), shadow=False)
                for i in range(4):
                    C.line(ctx, [(dx - h * 0.016 + i * h * 0.011, h * ln), (dx - h * 0.016 + i * h * 0.011, h * (ln + 0.03))], sc, h * 0.006)
                C.rect(ctx, dx - h * 0.022, h * (ln - 0.06), h * 0.044, h * 0.015, C.alpha(s.paper, 0.4))
            look.block(ctx, lambda: C.rrect(ctx, -h * 0.05, -h * 0.01, h * 0.08, h * 0.04, h * 0.02), sc, shadow=False)
    if coat:                                             # a coat on the right hook, its hem swinging late
        cc = s.col(coat)
        hx, hy_ = hooks[1]
        sw = 0.025 * C.wob(t, 0.18, 2)
        with C.at(ctx, hx, hy_ + h * 0.01, rot=sw):
            def body():
                ctx.move_to(-h * 0.03, 0); ctx.line_to(h * 0.03, 0)
                ctx.curve_to(h * 0.1, h * 0.02, h * 0.12, h * 0.06, h * 0.12, h * 0.12)
                ctx.line_to(h * 0.14 + sw * h, h * 0.52); ctx.line_to(-h * 0.14 + sw * h, h * 0.52)
                ctx.line_to(-h * 0.12, h * 0.12)
                ctx.curve_to(-h * 0.12, h * 0.06, -h * 0.1, h * 0.02, -h * 0.03, 0); ctx.close_path()
            _solid(ctx, body, cc, -h * 0.1, 0, h * 0.15, h * 0.5, 0.2)
            look.block(ctx, lambda: (ctx.move_to(-h * 0.03, 0), ctx.line_to(h * 0.03, 0), ctx.line_to(h * 0.005, h * 0.2), ctx.close_path()), _dark(cc, 0.3), shadow=False)
            for sg in (-1, 1):                           # lapels and a sleeve
                look.block(ctx, lambda sg=sg: (ctx.move_to(sg * h * 0.03, 0), ctx.line_to(sg * h * 0.075, h * 0.03), ctx.line_to(sg * h * 0.012, h * 0.2), ctx.close_path()), _dark(cc, 0.12), shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, h * 0.085 + sw * h * 0.5, h * 0.1, h * 0.05, h * 0.34, h * 0.02), _dark(cc, 0.1), shadow=False)
            for i in range(3):
                C.circle(ctx, h * 0.02 + sw * h * (0.3 + i * 0.2), h * (0.24 + i * 0.09), h * 0.009, _dark(cc, 0.45))
    if hat:                                              # a knitted hat on top of the knob
        hc = s.col(hat)
        ky = y - h * 0.995
        look.block(ctx, lambda: (ctx.move_to(x - h * 0.06, ky + h * 0.02), ctx.curve_to(x - h * 0.06, ky - h * 0.08, x + h * 0.06, ky - h * 0.08, x + h * 0.06, ky + h * 0.02), ctx.close_path()), hc, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.064, ky, h * 0.128, h * 0.034, h * 0.012), _dark(hc, 0.15), shadow=False)
        for i in range(6):
            C.line(ctx, [(x - h * 0.05 + i * h * 0.02, ky + h * 0.004), (x - h * 0.05 + i * h * 0.02, ky + h * 0.03)], C.alpha(s.ink, 0.15), h * 0.004)
        C.circle(ctx, x, ky - h * 0.068, h * 0.022, C.mixc(hc, s.paper, 0.4))
    top = y - h * 1.09 if hat else y - h
    return {'box': (x - h * 0.24, top, h * 0.535, y - top), 'hooks': hooks}


def guitar(ctx, x, y, h, col=None, stand=True, strum=0.0, t=0.0, shadow=True):
    """An acoustic guitar standing upright on a floor stand at (x, y), h tall, from the front: a spruce top with a
    sound hole and rosette, a bridge, a pickguard, a fretted neck and a head with six pegs; strum 0..1 sets the six
    strings shaking (a blur that fades as t goes on from the strum). Returns anchors: box, neck (where the fretting
    hand goes), strings (where the strumming hand goes)."""
    s = look.S()
    top_c = C.mixc(_tone('wood'), s.paper, 0.4) if col is None else s.col(col)
    wood = _tone('wood')
    dark = C.mixc(wood, s.ink, 0.5)
    _ground(ctx, x, y, h * 0.2, h * 0.02, shadow)
    yb = y - h * 0.05                                    # the body's bottom, in the stand's cradle
    L, rL, rU, wst = h * 0.47, h * 0.18, h * 0.135, h * 0.11
    def outline(k=1.0):
        cx_, cy_ = x, yb - L / 2
        P = lambda px, py: (cx_ + (px - cx_) * k, cy_ + (py - cy_) * k)
        ctx.move_to(*P(x, yb))
        for sg in (1, -1):
            pts = [((x + sg * rL * 0.62, yb), (x + sg * rL, yb - L * 0.14), (x + sg * rL, yb - L * 0.36)),
                   ((x + sg * rL, yb - L * 0.53), (x + sg * wst, yb - L * 0.52), (x + sg * wst, yb - L * 0.6)),
                   ((x + sg * wst, yb - L * 0.67), (x + sg * rU, yb - L * 0.68), (x + sg * rU, yb - L * 0.8)),
                   ((x + sg * rU, yb - L * 0.95), (x + sg * rU * 0.45, yb - L), (x, yb - L))]
            if sg < 0:
                pts = [((x - rU * 0.45, yb - L), (x - rU, yb - L * 0.95), (x - rU, yb - L * 0.8)),
                       ((x - rU, yb - L * 0.68), (x - wst, yb - L * 0.67), (x - wst, yb - L * 0.6)),
                       ((x - wst, yb - L * 0.52), (x - rL, yb - L * 0.53), (x - rL, yb - L * 0.36)),
                       ((x - rL, yb - L * 0.14), (x - rL * 0.62, yb), (x, yb))]
            for c1, c2, e in pts:
                ctx.curve_to(*P(*c1), *P(*c2), *P(*e))
        ctx.close_path()
    body = lambda: outline(1.0)
    if stand:                                            # the stand behind: an A of two legs and a neck post
        st = C.mixc(s.ink, s.muted, 0.25)
        for q in (-1, 1):
            C.line(ctx, [(x + q * h * 0.15, y - h * 0.01), (x, y - h * 0.3)], st, h * 0.014)
        C.line(ctx, [(x, y - h * 0.3), (x, y - h * 0.62)], st, h * 0.014)
    nw = h * 0.05
    neck = lambda: C.rrect(ctx, x - nw / 2, y - h * 0.86, nw, h * 0.4, nw * 0.2)
    look.block(ctx, neck, dark, shadow=False)
    for i in range(1, 12):                               # frets closer as they go down the neck
        fy = yb - L + h * 0.02 - h * 0.4 * (1 - 0.944 ** (i * 1.6))
        if fy > y - h * 0.84:
            C.line(ctx, [(x - nw / 2, fy), (x + nw / 2, fy)], C.alpha(s.paper, 0.55), h * 0.004)
    head = [(x - nw * 0.62, y - h * 0.86), (x + nw * 0.62, y - h * 0.86), (x + nw * 0.8, y - h * 0.99), (x - nw * 0.8, y - h * 0.99)]
    look.block(ctx, lambda: _rpoly(ctx, head, nw * 0.2), C.mixc(wood, s.ink, 0.3), shadow=False)
    for i in range(3):                                   # tuning pegs, three a side
        py = y - h * (0.895 + i * 0.033)
        for q in (-1, 1):
            C.line(ctx, [(x + q * nw * 0.7, py), (x + q * nw * 1.25, py)], _tone('metal'), h * 0.008)
            C.circle(ctx, x + q * nw * 1.3, py, h * 0.011, _tone('metal'))
    C.rect(ctx, x - nw * 0.5, y - h * 0.865, nw, h * 0.008, C.mixc(s.paper, s.muted, 0.2))
    look.block(ctx, body, dark, shadow=False)
    inset = lambda: outline(0.965)
    _solid(ctx, inset, top_c, x - rL * 0.6, 0, x + rL * 1.2, 0, 0.2)
    shy = yb - L * 0.74
    C.circle(ctx, x, shy, h * 0.052, C.mixc(s.paper, s.muted, 0.25))
    C.circle(ctx, x, shy, h * 0.044, top_c)
    C.circle(ctx, x, shy, h * 0.038, C.mixc(s.ink, wood, 0.25))
    ctx.new_path(); ctx.move_to(x + h * 0.045, shy + h * 0.02)
    ctx.curve_to(x + h * 0.11, shy + h * 0.03, x + h * 0.11, shy + h * 0.11, x + h * 0.06, shy + h * 0.12)
    ctx.curve_to(x + h * 0.04, shy + h * 0.08, x + h * 0.04, shy + h * 0.05, x + h * 0.045, shy + h * 0.02); ctx.close_path()
    C.fill(ctx, C.alpha(dark, 0.55))
    by_ = yb - L * 0.2
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.06, by_ - h * 0.012, h * 0.12, h * 0.024, h * 0.008), dark, shadow=False)
    C.rect(ctx, x - h * 0.04, by_ - h * 0.008, h * 0.08, h * 0.004, C.mixc(s.paper, s.muted, 0.15))
    k = C.clamp(strum) * math.exp(-1.6 * max(t, 0.0))
    nut = y - h * 0.86
    for i in range(6):                                   # strings, nut to bridge; a struck one blurs
        sx_ = x + (i - 2.5) * nw * 0.15
        bx_ = x + (i - 2.5) * h * 0.012
        amp = h * 0.013 * k * (1.2 - i * 0.08) * (0.6 + 0.4 * abs(math.sin(t * (40 + i * 7))))
        if amp > 0.3:
            ctx.new_path(); ctx.move_to(sx_, nut); ctx.curve_to(sx_ + amp * 1.3, nut + (by_ - nut) * 0.4, bx_ + amp * 1.3, nut + (by_ - nut) * 0.7, bx_, by_)
            ctx.curve_to(bx_ - amp * 1.3, nut + (by_ - nut) * 0.7, sx_ - amp * 1.3, nut + (by_ - nut) * 0.4, sx_, nut); ctx.close_path()
            C.fill(ctx, C.alpha(s.paper, 0.4))
            for q in (-1, 1):                            # the string's two ghosts at the ends of its swing
                ctx.new_path(); ctx.move_to(sx_, nut)
                ctx.curve_to(sx_ + q * amp, nut + (by_ - nut) * 0.4, bx_ + q * amp, nut + (by_ - nut) * 0.7, bx_, by_)
                C.stroke(ctx, C.alpha(C.mixc(s.paper, _tone('metal'), 0.4), 0.5), max(0.5, h * 0.002))
        C.line(ctx, [(sx_, nut), (bx_, by_)], C.alpha(C.mixc(s.paper, _tone('metal'), 0.4), 0.9), max(0.6, h * (0.0025 + 0.0007 * (5 - i))))
    if stand:                                            # the cradle the body sits in
        st = C.mixc(s.ink, s.muted, 0.25)
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.13, y - h * 0.065, h * 0.26, h * 0.03, h * 0.012), st, shadow=False)
        for q in (-1, 1):
            C.line(ctx, [(x + q * h * 0.12, y - h * 0.05), (x + q * h * 0.15, y - h * 0.01)], st, h * 0.016)
            look.block(ctx, lambda q=q: C.rrect(ctx, x + q * h * 0.15 - h * 0.03, y - h * 0.018, h * 0.06, h * 0.018, h * 0.008), st, shadow=False)
    return {'box': (x - h * 0.19, y - h, h * 0.38, h), 'neck': (x, y - h * 0.7), 'strings': (x, shy + h * 0.06)}


def basket(ctx, x, y, w, fill=1.0, handles=0.0, col='primary', seed=1, shadow=True):
    """A shop's carry basket on the floor at (x, y), w wide, from the front: slotted plastic walls, a rim, goods
    showing over it (fill 0..1: how many), and two handles that fold down outside (handles 0) or stand up and meet
    over the middle to be carried (1). Returns anchors: box, grip (the handles' middle when up)."""
    s = look.S()
    c = s.col(col)
    h = w * 0.48
    top = y - h
    _ground(ctx, x, y, w * 0.55, w * 0.035, shadow)
    th = math.pi * (1 - C.clamp(handles))                # 0: up, pi: folded down toward the camera
    hh = w * 0.42
    def handle(front):
        ay = top - hh * math.cos(th) * (1 if front else 0.98)
        ctx.new_path(); ctx.move_to(x - w * 0.4, top + w * 0.01)
        ctx.curve_to(x - w * 0.4, ay, x - w * 0.15, ay, x, ay)
        ctx.curve_to(x + w * 0.15, ay, x + w * 0.4, ay, x + w * 0.4, top + w * 0.01)
        C.stroke(ctx, _dark(c, 0.25 if front else 0.4), w * 0.028)
        if math.cos(th) > -0.2:
            look.block(ctx, lambda: C.rrect(ctx, x - w * 0.1, ay - w * 0.022, w * 0.2, w * 0.044, w * 0.02), C.mixc(s.ink, s.muted, 0.3), shadow=False)
    if math.cos(th) > 0:
        handle(False)
    r = C.rnd(seed * 7 + 5)
    goods = [('loaf', -0.26), ('bottle', 0.18), ('greens', -0.02), ('box', 0.3), ('fruit', -0.38)]
    n = int(round(len(goods) * C.clamp(fill)))
    for kind, u in goods[:n]:                            # goods stand inside, their tops over the rim
        gx = x + u * w
        if kind == 'loaf':
            with C.at(ctx, gx, top + w * 0.05, rot=-0.35):
                look.block(ctx, lambda: C.rrect(ctx, -w * 0.05, -w * 0.32, w * 0.1, w * 0.4, w * 0.05), C.mixc(_tone('wood'), s.accent, 0.4), shadow=False)
                for i in range(3):
                    C.line(ctx, [(-w * 0.03, -w * (0.26 - i * 0.07)), (w * 0.03, -w * (0.23 - i * 0.07))], C.alpha(s.paper, 0.4), w * 0.008)
        elif kind == 'bottle':
            bc = s.secondary
            look.block(ctx, lambda: _rpoly(ctx, [(gx - w * 0.045, top + w * 0.05), (gx - w * 0.045, top - w * 0.16), (gx - w * 0.02, top - w * 0.22), (gx - w * 0.02, top - w * 0.3),
                                                   (gx + w * 0.02, top - w * 0.3), (gx + w * 0.02, top - w * 0.22), (gx + w * 0.045, top - w * 0.16), (gx + w * 0.045, top + w * 0.05)], w * 0.012), bc, shadow=False)
            C.rect(ctx, gx - w * 0.022, top - w * 0.31, w * 0.044, w * 0.03, C.mixc(s.ink, s.muted, 0.3), w * 0.008)
        elif kind == 'greens':
            for i in range(5):
                with C.at(ctx, gx + (i - 2) * w * 0.02, top + w * 0.03, rot=(i - 2) * 0.32):
                    look.block(ctx, lambda: (ctx.move_to(0, 0), ctx.curve_to(-w * 0.05, -w * 0.08, -w * 0.03, -w * 0.18, 0, -w * 0.2),
                                             ctx.curve_to(w * 0.03, -w * 0.18, w * 0.05, -w * 0.08, 0, 0), ctx.close_path()), C.mixc(_tone('plant'), s.ink, 0.06 * (i % 2)), shadow=False)
        elif kind == 'box':
            look.block(ctx, lambda: C.rrect(ctx, gx - w * 0.065, top - w * 0.12, w * 0.13, w * 0.2, w * 0.01), s.accent, shadow=False)
            C.rect(ctx, gx - w * 0.04, top - w * 0.08, w * 0.08, w * 0.05, C.alpha(s.paper, 0.6), w * 0.008)
        else:
            look.block(ctx, lambda: ctx.arc(gx, top - w * 0.03, w * 0.055, 0, C.TAU), _tone('alarm') if 'alarm' not in s.colors else s.col('alarm'), shadow=False)
            C.line(ctx, [(gx, top - w * 0.085), (gx + w * 0.01, top - w * 0.11)], _tone('wood'), w * 0.01)
    wall = [(x - w * 0.5, top), (x + w * 0.5, top), (x + w * 0.43, y), (x - w * 0.43, y)]
    wp = lambda: _rpoly(ctx, wall, w * 0.03)
    _solid(ctx, wp, c, x - w * 0.3, 0, x + w * 0.6, 0, 0.2)
    with C.clip(ctx, wp):
        for row in range(3):                             # slots in the wall
            ry = top + h * (0.24 + row * 0.24)
            for col_ in range(7):
                rx = x + (col_ - 3) * w * 0.12 * (1 - row * 0.03)
                C.rect(ctx, rx - w * 0.04, ry, w * 0.08, h * 0.13, _dark(c, 0.45), w * 0.02)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.52, top - w * 0.012, w * 1.04, w * 0.05, w * 0.02), _lite(c, 0.1), shadow=False)
    if math.cos(th) <= 0:
        handle(True)
    else:
        handle(True)
    up = top - hh
    return {'box': (x - w * 0.52, up - w * 0.03, w * 1.04, y - up + w * 0.03), 'grip': (x, up)}


def carton(ctx, x, y, w, h=None, flaps=0.0, col=None, tape=True, shadow=True):
    """A cardboard box on the floor at (x, y), w wide, from the front. flaps 0..1 opens it: the tape gives, the end
    flaps swing out first, then the back flap stands up behind and the front flap folds down over the front. Returns
    anchors: box (open or shut), mouth (x, y of the opening's middle: where a thing goes in), top (y)."""
    s = look.S()
    h = h or w * 0.7
    card = C.mixc(_tone('wood'), s.paper, 0.38) if col is None else s.col(col)
    inner = C.mixc(card, s.paper, 0.25)
    edge = _dark(card, 0.25)
    top = y - h
    d = w * 0.62                                         # the box's depth: each flap is half of it
    fl = d / 2
    th_ = w * 0.032
    _ground(ctx, x, y, w * 0.62, w * 0.05, shadow)
    k = C.clamp(flaps)
    e_end = C.smooth(C.clamp(k / 0.55))
    e_fb = C.smooth(C.clamp((k - 0.3) / 0.7))
    over = 0.08 * math.sin(math.pi * C.clamp((k - 0.75) / 0.25))
    ab = (math.pi * 0.62) * (e_fb + over)                # the back flap: 0 flat, up past upright
    if k > 0 and math.sin(ab) > 0.01:
        hb = fl * math.sin(ab)
        look.block(ctx, lambda: C.rrect(ctx, x - w / 2 + th_, top - hb, w - 2 * th_, hb + th_, th_ * 0.5), inner, shadow=False)
        _shade(ctx, lambda: C.rrect(ctx, x - w / 2 + th_, top - hb, w - 2 * th_, hb + th_, th_ * 0.5), 0, top, 0, top - hb, 0.12)
    for q in (-1, 1):                                    # the end flaps: hinged at the top corners, swinging out
        a = (math.pi * 1.2) * e_end
        if k <= 0:
            continue
        with C.at(ctx, x + q * w / 2, top, rot=-q * a):
            look.block(ctx, lambda q=q: C.rrect(ctx, -fl - th_ * 0.5 if q > 0 else -th_ * 0.5, -th_ * 0.75, fl + th_, th_ * 1.5, th_ * 0.3), _dark(card, 0.08), shadow=False)
    body = lambda: C.rrect(ctx, x - w / 2, top, w, h, w * 0.015)
    look.block(ctx, body, card, shadow=False)
    _shade(ctx, body, 0, top + h * 0.3, 0, y, 0.16)
    _shade(ctx, body, x - w * 0.2, 0, x + w * 0.6, 0, 0.1)
    C.rect(ctx, x - w / 2, top, w, h * 0.04, C.alpha(s.ink, 0.07))
    af = math.pi * 1.32 * (e_fb + over)                  # the front flap: up toward the camera, over, down the front
    if k <= 0 or af < 0.01:
        if tape:
            C.rect(ctx, x - w * 0.07, top, w * 0.14, h * 0.3, C.alpha(s.paper, 0.45))
    else:
        hf = fl * math.sin(af)
        if hf > 0:
            look.block(ctx, lambda: C.rrect(ctx, x - w / 2 + th_, top - hf, w - 2 * th_, hf + th_, th_ * 0.5), card, shadow=False)
            if tape:
                C.rect(ctx, x - w * 0.07, top - hf, w * 0.14, hf * 0.45, C.alpha(s.paper, 0.4))
        else:
            look.block(ctx, lambda: C.rrect(ctx, x - w / 2, top - th_ * 0.5, w, -hf + th_, th_ * 0.5), inner, shadow=False)
            _shade(ctx, lambda: ctx.rectangle(x - w / 2, top, w, -hf), 0, top, 0, top - hf, 0.14)
            C.rect(ctx, x - w / 2, top - th_ * 0.5, w, th_, edge)
    return {'box': (x - w / 2 - fl * 1.0, top - fl * 1.02, w + fl * 2.0, h + fl * 1.02), 'mouth': (x, top), 'top': top}


def wastebasket(ctx, x, y, h, paper=3, col='muted', seed=1, shadow=True):
    """An open office wastebasket on the floor at (x, y), h tall: a tapered wall of slots and a rolled rim, with
    `paper` (0 to 5) crumpled sheets heaped over the rim. Returns anchors: box, mouth (x, y of the opening)."""
    s = look.S()
    c = s.col(col)
    w = h * 0.78
    top = y - h
    _ground(ctx, x, y, w * 0.48, h * 0.03, shadow)
    r = C.rnd(seed * 11 + 2)
    for i in range(min(int(paper), 5)):                  # crumpled balls, behind the front wall, tops over the rim
        bx = x + (i - (min(paper, 5) - 1) / 2) * w * 0.2 + r.uniform(-w * 0.03, w * 0.03)
        br = w * r.uniform(0.12, 0.15)
        by = top - br * 0.35 - (i % 2) * br * 0.3
        pts = []
        for j in range(9):
            a = j / 9 * C.TAU + r.uniform(-0.2, 0.2)
            rr = br * r.uniform(0.82, 1.05)
            pts.append((bx + math.cos(a) * rr, by + math.sin(a) * rr))
        look.block(ctx, lambda pts=pts: _rpoly(ctx, pts, br * 0.25), C.mixc(s.paper, s.muted, 0.06 * (i % 2)), shadow=False)
        _shade(ctx, lambda pts=pts: _rpoly(ctx, pts, br * 0.25), bx - br * 0.5, by - br * 0.5, bx + br, by + br, 0.22)
        for j in range(3):
            a = r.uniform(0, C.TAU)
            C.line(ctx, [(bx + math.cos(a) * br * 0.2, by + math.sin(a) * br * 0.2), (bx + math.cos(a + 0.6) * br * 0.75, by + math.sin(a + 0.6) * br * 0.75)], C.alpha(s.ink, 0.14), br * 0.06)
    wall = [(x - w / 2, top), (x + w / 2, top), (x + w * 0.38, y), (x - w * 0.38, y)]
    wp = lambda: _rpoly(ctx, wall, w * 0.03)
    _solid(ctx, wp, c, x - w * 0.3, 0, x + w * 0.6, 0, 0.22)
    with C.clip(ctx, wp):
        for i in range(-4, 5):                           # slots, leaning with the taper
            C.line(ctx, [(x + i * w * 0.1, top + h * 0.14), (x + i * w * 0.078, y - h * 0.12)], _dark(c, 0.4), w * 0.035)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.52, top - h * 0.01, w * 1.04, h * 0.06, h * 0.03), _lite(c, 0.1), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.4, y - h * 0.06, w * 0.8, h * 0.06, h * 0.02), _dark(c, 0.15), shadow=False)
    return {'box': (x - w * 0.52, top - w * 0.32, w * 1.04, h + w * 0.32), 'mouth': (x, top)}


def _swing(ctx, hx, y0, W, H, a, face, inner=None, col=None, thick=None, side=1):
    """A panel hinged on a vertical edge at hx (side 1: it reaches right of the hinge; -1: left), from y0 down H, W
    wide, turned a radians toward the camera (0 shut, pi/2 edge on, past it its inside shows). face(ctx) draws the
    outside in the panel's own frame (0..W across, 0..H down); inner(ctx) the inside. Seen straight on like every
    prop: the face narrows by cos a, the free edge shows the panel's thickness, and the light from the upper left
    falls on each side by its angle. Returns the free edge's x."""
    s = look.S()
    ca, sa = math.cos(a), math.sin(a)
    t_ = thick if thick is not None else W * 0.05
    edge = s.col(col) if isinstance(col, str) else (col or s.muted)
    dark = lambda b: C.clamp((0.8 - b) * 0.25, 0.0, 0.35)
    ctx.save(); ctx.translate(hx, y0); ctx.scale(side, 1)
    if ca > 0.01:
        ctx.save(); ctx.scale(ca, 1); face(ctx); ctx.restore()
        b = 0.6 * sa + 0.8 * ca if side > 0 else -0.6 * sa + 0.8 * ca     # light from the upper left, in front
        if dark(b) > 0.005:
            C.rect(ctx, 0, 0, W * ca, H, C.alpha(s.ink, dark(b)))
    elif ca < -0.01 and inner is not None:
        ctx.save(); ctx.scale(ca, 1); inner(ctx); ctx.restore()
        b = 0.6 * sa * -1 - 0.8 * ca if side > 0 else 0.6 * sa - 0.8 * ca
        if dark(b) > 0.005:
            C.rect(ctx, W * ca, 0, -W * ca, H, C.alpha(s.ink, dark(b)))
    if sa > 0.01:                                         # the free edge's thickness
        ex = W * ca
        be = -0.6 * ca + 0.8 * sa if side > 0 else 0.6 * ca + 0.8 * sa
        ec = C.mixc(edge, s.ink, dark(be) * 0.8)
        C.rect(ctx, min(ex, ex + t_ * sa), 0, abs(t_ * sa), H, ec)
    ctx.restore()
    return hx + side * W * ca


def door(ctx, x, y, h, open_=0.0, col='primary', frame='paper', hinge='left', beyond=None, shadow=True):
    """An inside door in a wall, standing on the floor at (x, y), h tall: a casing round the opening, a panelled
    leaf with a round knob, hinged on its `hinge` side; open_ 0..1 swings it toward the camera to 100 degrees
    (ease it in the film; past 90 its inside shows). beyond: what shows through the opening, a brand colour name
    (default: a dim room) or fn(ctx, box) that draws it (clipped). Returns anchors: box, opening (box: where a
    person walks through), knob (where a hand takes it, as it swings)."""
    s = look.S()
    c = s.col(col)
    w = h * 0.44
    fw = h * 0.045
    x0 = x - w / 2
    opening = (x0, y - h, w, h)
    fc = C.mixc(s.col(frame), s.muted, 0.3)
    a = C.clamp(open_) * math.radians(100)
    if a > 0.002:
        with C.clip(ctx, lambda: ctx.rectangle(*opening)):
            if callable(beyond):
                beyond(ctx, opening)
            else:
                C.rect(ctx, *opening, C.mixc(s.col(beyond) if beyond else _tone('wall'), s.ink, 0.45 if beyond is None else 0.0))
                if beyond is None:
                    C.rect(ctx, x0, y - h * 0.18, w, h * 0.18, C.mixc(_tone('floor'), s.ink, 0.45))
            sw_ = w * math.cos(a) if a < math.pi / 2 else 0.0      # the leaf's shadow on the room beyond
            ctx.set_source(C.lgrad(0, 0, w, 0, [(0, C.alpha(s.ink, 0.25 * math.sin(a))), (1, C.alpha(s.ink, 0.0))]))
            ctx.rectangle(x0 if hinge == 'left' else x0 + w * 0.0, y - h, w, h); ctx.fill()
    for q in (-1, 1):                                    # the casing, and the threshold
        C.rect(ctx, x + q * (w / 2 + fw / 2) - fw / 2, y - h - fw, fw, h + fw, fc, fw * 0.2)
    C.rect(ctx, x0 - fw, y - h - fw, w + 2 * fw, fw, fc, fw * 0.2)
    _shade(ctx, lambda: ctx.rectangle(x0 - fw, y - h - fw, w + 2 * fw, h + fw), x0, y - h, x0 + w * 1.5, y, 0.08)
    C.rect(ctx, x0 - fw * 0.5, y - h * 0.012, w + fw, h * 0.012, C.mixc(fc, s.ink, 0.2))

    def leaf(ctx_):
        look.block(ctx_, lambda: ctx_.rectangle(0, 0, w, h - h * 0.012), c, shadow=False)
        _shade(ctx_, lambda: ctx_.rectangle(0, 0, w, h), 0, 0, w * 1.2, h, 0.12)
        for (px, py, pw, ph) in ((0.14, 0.08, 0.72, 0.36), (0.14, 0.52, 0.72, 0.38)):
            C.rect(ctx_, w * px, h * py, w * pw, h * ph, C.alpha(s.ink, 0.1), w * 0.03)
            C.rect(ctx_, w * px + w * 0.025, h * py + w * 0.025, w * pw - w * 0.05, h * ph - w * 0.05, C.mixc(c, s.paper, 0.06), w * 0.02)
        kx = w * 0.86
        C.rect(ctx_, kx - w * 0.03, h * 0.46, w * 0.06, h * 0.1, C.mixc(_tone('metal'), s.ink, 0.1), w * 0.02)
        C.circle(ctx_, kx, h * 0.5, w * 0.055, _tone('metal'))
        C.circle(ctx_, kx - w * 0.015, h * 0.49, w * 0.018, C.alpha(s.paper, 0.6))

    def back(ctx_):
        look.block(ctx_, lambda: ctx_.rectangle(0, 0, w, h - h * 0.012), C.mixc(c, s.paper, 0.08), shadow=False)
        for (px, py, pw, ph) in ((0.14, 0.08, 0.72, 0.36), (0.14, 0.52, 0.72, 0.38)):
            C.rect(ctx_, w * px, h * py, w * pw, h * ph, C.alpha(s.ink, 0.08), w * 0.03)
        C.circle(ctx_, w * 0.86, h * 0.5, w * 0.05, _tone('metal'))

    side = 1 if hinge == 'left' else -1
    hx = x0 if side > 0 else x0 + w
    fx = _swing(ctx, hx, y - h, w, h, a, leaf, back, col=_dark(c, 0.15), thick=w * 0.08, side=side)
    for i in range(3):                                   # hinges on the casing
        C.rect(ctx, hx - side * fw * 0.15 - fw * 0.15, y - h * (0.88 - i * 0.37), fw * 0.3, h * 0.06, C.mixc(_tone('metal'), s.ink, 0.25), fw * 0.08)
    knob = (hx + side * w * 0.86 * math.cos(a), y - h * 0.5)
    bx = x0 - fw - (w * 0.2 if side > 0 else 0)
    return {'box': (bx, y - h - fw, w + 2 * fw + w * 0.2, h + fw), 'opening': opening, 'knob': knob}


def microwave(ctx, x, y, w, door=0.0, on=0.0, t=0.0, col='paper', shadow=True, dish=True):
    """A microwave oven standing on a counter at (x, y), w wide, from the front: a door with a dark window and a
    grip, a panel with a blank display, buttons and a dial. on 0..1 lights it inside and turns the plate (with t);
    door 0..1 swings the door open on its left hinge (the lamp comes on); dish puts a bowl on the plate. Returns
    anchors: box, display (a blank box for the film's digits), grip (where a hand opens it), inside (the cavity)."""
    s = look.S()
    c = s.col(col)
    h = w * 0.58
    top = y - h
    dw = w * 0.7
    _ground(ctx, x, y, w * 0.55, w * 0.03, shadow)
    for q in (-1, 1):
        C.rect(ctx, x + q * w * 0.4 - w * 0.03, y - w * 0.02, w * 0.06, w * 0.02, C.mixc(s.ink, s.muted, 0.3), w * 0.005)
    body = lambda: C.rrect(ctx, x - w / 2, top, w, h - w * 0.02, w * 0.03)
    _solid(ctx, body, c, x - w * 0.3, top, x + w * 0.6, y, 0.16)
    x0 = x - w / 2 + w * 0.03
    cav = (x0 + w * 0.04, top + h * 0.12, dw - w * 0.08, h * 0.72)
    a = C.clamp(door) * math.radians(105)
    lit = max(C.clamp(on), C.clamp(door * 4))
    if a > 0.002:                                         # the cavity behind the door
        warm = C.mixc(_warm(), s.paper, 0.55)
        C.rect(ctx, *cav, C.mixc(C.mixc(s.ink, s.muted, 0.25), warm, 0.85 * lit), w * 0.01)
        C.rect(ctx, cav[0], cav[1], cav[2], cav[3] * 0.18, C.alpha(s.ink, 0.15))
    def window_(ctx_, shut=True):
        C.rect(ctx_, 0, 0, dw, h * 0.92, C.mixc(c, s.ink, 0.06), w * 0.02)
        g = (dw * 0.08, h * 0.12, dw * 0.74, h * 0.66)
        glass = C.mixc(C.mixc(s.ink, s.muted, 0.2), _warm(), 0.6 * C.clamp(on))
        C.rect(ctx_, *g, glass, w * 0.015)
        if shut:
            with C.clip(ctx_, lambda: ctx_.rectangle(*g)):
                if (on > 0.01 or dish) and a <= 0.002:   # the plate (turning when on) and the bowl, behind the shut glass
                    px_ = g[0] + g[2] / 2 + math.sin(t * 2.2) * g[2] * 0.16 * C.clamp(on)
                    see = 0.3 + 0.7 * C.clamp(on)
                    C.rect(ctx_, g[0] + g[2] * 0.12, g[1] + g[3] * 0.8, g[2] * 0.76, g[3] * 0.04, C.alpha(s.paper, 0.35 * see))
                    if dish:
                        look.block(ctx_, lambda: C.rrect(ctx_, px_ - g[2] * 0.12, g[1] + g[3] * 0.6, g[2] * 0.24, g[3] * 0.2, g[3] * 0.06), C.alpha(C.mixc(s.secondary, s.ink, 0.3), see), shadow=False)
                C.poly(ctx_, [(g[0] + g[2] * 0.1, g[1] + g[3]), (g[0] + g[2] * 0.35, g[1]), (g[0] + g[2] * 0.47, g[1]), (g[0] + g[2] * 0.22, g[1] + g[3])])
                C.fill(ctx_, C.alpha(s.paper, 0.08))
        look.block(ctx_, lambda: C.rrect(ctx_, dw * 0.88, h * 0.18, dw * 0.06, h * 0.56, dw * 0.03), C.mixc(s.ink, s.muted, 0.35), shadow=False)
    def inside(ctx_):
        C.rect(ctx_, 0, 0, dw, h * 0.92, C.mixc(c, s.muted, 0.2), w * 0.02)
        C.rect(ctx_, dw * 0.08, h * 0.12, dw * 0.74, h * 0.66, C.mixc(C.mixc(s.ink, s.muted, 0.3), s.paper, 0.15), w * 0.015)
    if a > 0.002:                                         # the plate on its ring, seen inside, the bowl on it
        px_ = cav[0] + cav[2] / 2
        C.rect(ctx, cav[0] + cav[2] * 0.1, cav[1] + cav[3] * 0.86, cav[2] * 0.8, cav[3] * 0.05, C.mixc(s.paper, s.muted, 0.3), w * 0.01)
        if dish:
            bw, bh = cav[2] * 0.3, cav[3] * 0.24
            look.block(ctx, lambda: C.rrect(ctx, px_ - bw / 2, cav[1] + cav[3] * 0.86 - bh, bw, bh, bh * 0.3), s.secondary, shadow=False)
            _shade(ctx, lambda: C.rrect(ctx, px_ - bw / 2, cav[1] + cav[3] * 0.86 - bh, bw, bh, bh * 0.3), px_ - bw / 2, cav[1] + cav[3] * 0.86 - bh, px_ + bw / 2, cav[1] + cav[3] * 0.86, 0.2)
    _swing(ctx, x0, top + h * 0.04, dw, h * 0.92, a, lambda c_: window_(c_, True), inside, col=_dark(c, 0.2), thick=w * 0.04, side=1)
    panel = (x0 + dw + w * 0.02, top + h * 0.06, w - dw - w * 0.08, h * 0.84)
    disp = (panel[0] + panel[2] * 0.08, panel[1] + panel[3] * 0.04, panel[2] * 0.84, panel[3] * 0.18)
    C.rect(ctx, *disp, C.mixc(_tone('screen'), _tone('glow'), 0.5 * C.clamp(on)), w * 0.01)
    for r_ in range(3):                                  # buttons
        for c_ in range(2):
            C.rect(ctx, panel[0] + panel[2] * (0.1 + c_ * 0.44), panel[1] + panel[3] * (0.3 + r_ * 0.12), panel[2] * 0.36, panel[3] * 0.08, C.mixc(c, s.ink, 0.15), w * 0.008)
    dc = (panel[0] + panel[2] / 2, panel[1] + panel[3] * 0.82)
    look.block(ctx, lambda: ctx.arc(*dc, panel[2] * 0.26, 0, C.TAU), C.mixc(c, s.ink, 0.12), shadow=False)
    C.line(ctx, [dc, (dc[0], dc[1] - panel[2] * 0.2)], C.mixc(s.ink, s.muted, 0.2), w * 0.01)
    if on > 0.01 and _air():
        _glow(ctx, x0 + dw / 2, top + h * 0.45, w * 0.5, _warm(), 0.12 * on)
    return {'box': (x - w / 2 - dw * 0.28, top, w + dw * 0.28, h), 'display': disp,
            'grip': (x0 + dw * 0.91 * math.cos(a), top + h * 0.46), 'inside': cav}


def wallet(ctx, x, y, w, open_=0.0, col=None, cards=('primary', 'secondary', 'accent')):
    """A bifold wallet centred on (x, y), w wide when shut (on a table, seen from above, or held up): stitched
    leather. open_ 0..1 swings its front half over to the left on the fold, showing the card
    slots and the note pocket. Returns anchors: box (open), cards [(x, y, w, h)] (the cards' faces, blank)."""
    s = look.S()
    lc = C.mixc(_tone('wood'), s.ink, 0.35) if col is None else s.col(col)
    h = w * 0.78
    x0, y0 = x - w / 2, y - h / 2
    a = C.clamp(open_) * math.pi
    out = []
    def stitch(ctx_, rx, ry, rw, rh):
        ctx_.new_path(); C.rrect(ctx_, rx, ry, rw, rh, w * 0.04); ctx_.set_dash([w * 0.03, w * 0.022])
        C.stroke(ctx_, C.alpha(s.paper, 0.35), max(1.0, w * 0.008)); ctx_.set_dash([])
    look.block(ctx, lambda: C.rrect(ctx, x0, y0, w, h, w * 0.06), _dark(lc, 0.12), shadow=False)
    for i, cn in enumerate(cards[:3]):                  # the inside: cards in stepped slots
        cy = y0 + h * (0.12 + i * 0.2)
        cb = (x0 + w * 0.1, cy, w * 0.8, h * 0.42)
        look.block(ctx, lambda cb=cb: C.rrect(ctx, *cb, w * 0.04), s.col(cn), shadow=False)
        out.append((cb[0] + cb[2] * 0.08, cb[1] + cb[3] * 0.05, cb[2] * 0.84, h * 0.13))
        look.block(ctx, lambda cy=cy: C.rrect(ctx, x0 + w * 0.05, cy + h * 0.13, w * 0.9, h - (cy - y0) - h * 0.17, w * 0.03), _dark(lc, 0.02 + i * 0.04), shadow=False)
    stitch(ctx, x0 + w * 0.04, y0 + h * 0.04, w * 0.92, h * 0.92)
    def front(ctx_):
        look.block(ctx_, lambda: C.rrect(ctx_, 0, 0, w, h, w * 0.06), lc, shadow=False)
        _shade(ctx_, lambda: C.rrect(ctx_, 0, 0, w, h, w * 0.06), 0, 0, w, h, 0.18)
        stitch(ctx_, w * 0.04, h * 0.05, w * 0.92, h * 0.9)
        C.rect(ctx_, 0, 0, w * 0.06, h, C.alpha(s.ink, 0.12), w * 0.03)
    def inner(ctx_):
        look.block(ctx_, lambda: C.rrect(ctx_, 0, 0, w, h, w * 0.06), _dark(lc, 0.08), shadow=False)
        look.block(ctx_, lambda: C.rrect(ctx_, w * 0.06, h * 0.12, w * 0.88, h * 0.46, w * 0.03), C.mixc(s.paper, _tone('wood'), 0.15), shadow=False)
        look.block(ctx_, lambda: C.rrect(ctx_, w * 0.04, h * 0.36, w * 0.92, h * 0.58, w * 0.03), _dark(lc, 0.02), shadow=False)
        stitch(ctx_, w * 0.04, h * 0.05, w * 0.92, h * 0.9)
    _swing(ctx, x0, y0, w, h, a, front, inner, col=_dark(lc, 0.3), thick=w * 0.04, side=1)
    return {'box': (x0 - w, y0, w * 2, h), 'cards': out}


def notebook(ctx, x, y, w, open_=0.0, col='primary', pen='ink', band=True):
    """A notebook lying on a table seen from above, centred on (x, y), w wide (portrait): a hard cover with rounded
    corners, an elastic band and a ribbon; open_ 0..1 turns the cover over to the left on the spine, showing a ruled
    page (blank: the film writes on it). pen: the colour of a pen lying beside it (None: no pen). Returns anchors:
    box (open, with the pen), page (box of the right-hand page), pen (its tip)."""
    s = look.S()
    c = s.col(col)
    h = w * 1.38
    x0, y0 = x - w / 2, y - h / 2
    a = C.clamp(open_) * math.pi
    page = (x0 + w * 0.08, y0 + h * 0.06, w * 0.86, h * 0.88)
    C.rect(ctx, x0 + w * 0.03, y0 + h * 0.02, w, h, C.alpha(s.ink, 0.12), w * 0.05)          # its shadow on the table
    look.block(ctx, lambda: C.rrect(ctx, x0, y0, w, h, w * 0.05), _dark(c, 0.1), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x0 + w * 0.02, y0 + h * 0.015, w * 0.95, h * 0.97, w * 0.03), C.mixc(s.paper, _tone('wood'), 0.06), shadow=False)
    for i in range(13):                                   # ruled lines, a margin
        ly = y0 + h * (0.12 + i * 0.065)
        C.line(ctx, [(page[0] + w * 0.02, ly), (page[0] + page[2] - w * 0.03, ly)], C.alpha(s.primary, 0.22), max(1.0, w * 0.006))
    C.line(ctx, [(x0 + w * 0.2, y0 + h * 0.04), (x0 + w * 0.2, y0 + h * 0.96)], C.alpha(_tone('alarm'), 0.35), max(1.0, w * 0.006))
    C.rect(ctx, x0 + w * 0.6, y0 + h * 0.97, w * 0.05, h * 0.09, s.col('accent' if col != 'accent' else 'secondary'), w * 0.01)
    def cover(ctx_):
        look.block(ctx_, lambda: C.rrect(ctx_, 0, 0, w, h, w * 0.05), c, shadow=False)
        _shade(ctx_, lambda: C.rrect(ctx_, 0, 0, w, h, w * 0.05), 0, 0, w, h, 0.14)
        C.rect(ctx_, 0, 0, w * 0.07, h, C.alpha(s.ink, 0.12), w * 0.03)
        if band:
            C.rect(ctx_, w * 0.82, -h * 0.005, w * 0.05, h * 1.01, C.mixc(s.ink, s.muted, 0.25))
    def inner(ctx_):
        look.block(ctx_, lambda: C.rrect(ctx_, 0, 0, w, h, w * 0.05), c, shadow=False)
        C.rect(ctx_, w * 0.02, h * 0.015, w * 0.95, h * 0.97, C.mixc(s.paper, s.muted, 0.1), w * 0.03)
    _swing(ctx, x0, y0, w, h, a, cover, inner, col=C.mixc(s.paper, s.muted, 0.2), thick=w * 0.05, side=1)
    tip = None
    if pen:                                               # a pen lying on the table beside it
        pc = s.col(pen)
        px_, py_ = x0 + w * 1.22, y0 + h * 0.5
        with C.at(ctx, px_, py_, rot=0.18):
            C.rect(ctx, -w * 0.035 + w * 0.02, -h * 0.36 + w * 0.02, w * 0.07, h * 0.7, C.alpha(s.ink, 0.12), w * 0.035)
            look.block(ctx, lambda: C.rrect(ctx, -w * 0.035, -h * 0.36, w * 0.07, h * 0.62, w * 0.03), pc, shadow=False)
            look.block(ctx, lambda: (ctx.move_to(-w * 0.035, h * 0.26), ctx.line_to(w * 0.035, h * 0.26), ctx.line_to(0, h * 0.34), ctx.close_path()), C.mixc(s.paper, s.muted, 0.2), shadow=False)
            C.rect(ctx, -w * 0.012, -h * 0.34, w * 0.024, h * 0.2, _tone('metal'), w * 0.01)
            C.rect(ctx, -w * 0.02, -h * 0.3, w * 0.012, h * 0.5, C.alpha(s.paper, 0.3), w * 0.006)
        tip = (px_ - math.sin(0.18) * h * 0.34, py_ + math.cos(0.18) * h * 0.34)
    return {'box': (x0 - w * 1.02, y0 - h * 0.01, w * 2.02 + (w * 0.4 if pen else 0), h * 1.1), 'page': page, 'pen': tip}


def switch_on(t, t0, dur=0.35, seed=0):
    """how lit a lamp is at t when it is switched on at t0: 0 before, a short stutter for dur seconds (two quick
    flickers, as a bulb catches), then 1. Pass it as lit=."""
    if t < t0:
        return 0.0
    u = (t - t0) / max(dur, 1e-3)
    if u >= 1:
        return 1.0
    steps = (0.0, 0.85, 0.15, 0.6, 0.95, 0.4, 1.0)
    i = min(len(steps) - 1, int(u * len(steps)))
    return steps[(i + seed) % len(steps)] if i < len(steps) - 1 else 1.0


def desk_lamp(ctx, x, y, h, lit=0.0, col='accent', facing=1, t=0.0, shadow=True):
    """A balanced-arm desk lamp standing on a desk at (x, y), h tall: a weighted base with a push switch, two arms
    with springs, a cone shade tipped down and forward (facing 1: to the right). lit 0..1 turns it on: the switch
    goes in, the bulb glows, a cone of light falls on the desk ahead (use switch_on(t, t0) for the flicker as it
    catches). Returns anchors: box, switch (where a finger presses), pool (x, y: the middle of the light on the desk)."""
    s = look.S()
    c = s.col(col)
    f = 1 if facing >= 0 else -1
    k = C.clamp(lit)
    metal = C.mixc(s.ink, s.muted, 0.35)
    _ground(ctx, x, y, h * 0.2, h * 0.02, shadow)
    p0 = (x - f * h * 0.04, y - h * 0.062)               # base pivot (on the base's crown), elbow, head
    p1 = (x - f * h * 0.16, y - h * 0.58)
    p2 = (x + f * h * 0.22, y - h * 0.82)
    sa = math.radians(62)                                # the shade's axis: down and forward
    ax, ay = f * math.cos(sa), math.sin(sa)
    L = h * 0.24
    mouth = (p2[0] + ax * L, p2[1] + ay * L)
    nx, ny = -ay, ax
    R0, R1 = h * 0.045, h * 0.13
    if k > 0.01 and _air():                              # the cone of light down to the desk, and its pool
        gy = y
        dx = (gy - mouth[1]) / ay * ax
        px_ = mouth[0] + dx
        ctx.set_source(C.lgrad(mouth[0], mouth[1], px_, gy, [(0, C.alpha(_warm(), 0.38 * k)), (1, C.alpha(_warm(), 0.06 * k))]))
        C.poly(ctx, [(mouth[0] + nx * R1 * 0.95, mouth[1] + ny * R1 * 0.95), (mouth[0] - nx * R1 * 0.95, mouth[1] - ny * R1 * 0.95),
                     (px_ - h * 0.26, gy), (px_ + h * 0.26, gy)]); ctx.fill()
        _glow(ctx, px_, gy, h * 0.3, _warm(), 0.35 * k)
    look.block(ctx, lambda: (ctx.move_to(x - h * 0.17, y), ctx.curve_to(x - h * 0.16, y - h * 0.07, x + h * 0.16, y - h * 0.07, x + h * 0.17, y), ctx.close_path()), c, shadow=False)
    _shade(ctx, lambda: (ctx.move_to(x - h * 0.17, y), ctx.curve_to(x - h * 0.16, y - h * 0.07, x + h * 0.16, y - h * 0.07, x + h * 0.17, y), ctx.close_path()), x - h * 0.1, y - h * 0.06, x + h * 0.2, y, 0.25)
    sw = (x + f * h * 0.09, y - h * 0.035)
    C.rect(ctx, sw[0] - h * 0.018, sw[1] - h * (0.016 - 0.008 * k), h * 0.036, h * (0.016 - 0.008 * k) + h * 0.004, C.mixc(s.ink, s.muted, 0.2), h * 0.006)
    for (a_, b_) in ((p0, p1), (p1, p2)):
        C.line(ctx, [a_, b_], metal, h * 0.022)
        dx_, dy_ = b_[0] - a_[0], b_[1] - a_[1]
        ln = math.hypot(dx_, dy_)
        ux, uy = dx_ / ln, dy_ / ln
        pts = []                                         # a spring beside each arm
        for i in range(15):
            u = 0.2 + 0.5 * i / 14
            off = h * (0.022 + (0.006 if i % 2 else -0.006)) * (1 if 0 < i < 14 else 0.0)
            pts.append((a_[0] + dx_ * u - uy * off * f, a_[1] + dy_ * u + ux * off * f))
        C.line(ctx, pts, C.alpha(metal, 0.8), h * 0.006)
    for p_ in (p0, p1):
        C.circle(ctx, *p_, h * 0.022, C.mixc(metal, s.ink, 0.3))
    def shade():
        ctx.move_to(p2[0] + nx * R0, p2[1] + ny * R0)
        ctx.line_to(mouth[0] + nx * R1, mouth[1] + ny * R1)
        ctx.curve_to(mouth[0] + nx * R1 * 0.4 + ax * h * 0.03, mouth[1] + ny * R1 * 0.4 + ay * h * 0.03,
                     mouth[0] - nx * R1 * 0.4 + ax * h * 0.03, mouth[1] - ny * R1 * 0.4 + ay * h * 0.03, mouth[0] - nx * R1, mouth[1] - ny * R1)
        ctx.line_to(p2[0] - nx * R0, p2[1] - ny * R0)
        ctx.arc(p2[0], p2[1], R0, math.atan2(-ny, -nx), math.atan2(ny, nx)) if f > 0 else ctx.arc_negative(p2[0], p2[1], R0, math.atan2(-ny, -nx), math.atan2(ny, nx))
        ctx.close_path()
    _solid(ctx, shade, c, p2[0] - h * 0.1, p2[1] - h * 0.1, mouth[0] + h * 0.1, mouth[1], 0.22)
    bulb = (mouth[0] - ax * h * 0.012, mouth[1] - ay * h * 0.012)
    C.oval(ctx, bulb[0], bulb[1], R1 * 0.75, R1 * 0.3) if False else None
    ctx.save(); ctx.translate(*mouth); ctx.rotate(math.atan2(ny, nx)); ctx.scale(1, 0.32)
    ctx.new_path(); ctx.arc(0, 0, R1 * 0.92, 0, C.TAU); C.fill(ctx, C.mixc(C.mixc(s.ink, s.muted, 0.3), C.mixc(s.paper, _warm(), 0.5), k))
    ctx.restore()
    if k > 0.01 and _air():
        _glow(ctx, *mouth, h * 0.16, C.mixc(s.paper, _warm(), 0.5), 0.6 * k)
    C.circle(ctx, *p2, h * 0.02, C.mixc(metal, s.ink, 0.3))
    pool_x = mouth[0] + (y - mouth[1]) / ay * ax
    bx0 = min(x - h * 0.18, p1[0] - h * 0.04, mouth[0] - R1 * 1.1)
    bx1 = max(x + h * 0.18, mouth[0] + R1 * 1.2)
    return {'box': (bx0, y - h, bx1 - bx0, h), 'switch': sw, 'pool': (pool_x, y)}


def desk_fan(ctx, x, y, h, t=0.0, on=1.0, turn=0.0, spin=None, col='paper', blade='primary', shadow=True):
    """A desk fan standing on a surface at (x, y), h tall: a round base with two buttons, a stem, a wire guard over
    three blades. on 0..1 runs it (the blades turn with t, blur at speed; or set spin, the blades' angle in radians,
    for a fan that spins up or down); turn -1..1 swings the head from side to side (oscillation: the guard narrows,
    the motor shows behind). Returns anchors: box, button (where a finger presses), head (the guard's centre)."""
    s = look.S()
    c = s.col(col)
    metal = C.mixc(s.ink, s.muted, 0.4)
    k = C.clamp(on)
    _ground(ctx, x, y, h * 0.24, h * 0.025, shadow)
    R = h * 0.3
    hc = (x, y - h + R)
    ya = turn * 0.75
    ca, sa = math.cos(ya), math.sin(ya)
    base = lambda: C.rrect(ctx, x - h * 0.2, y - h * 0.07, h * 0.4, h * 0.07, h * 0.03)
    C.rect(ctx, x - h * 0.025, y - h * 0.45, h * 0.05, h * 0.4, _dark(c, 0.12), h * 0.015)
    _solid(ctx, base, c, x - h * 0.1, y - h * 0.07, x + h * 0.25, y, 0.18)
    btn = (x + h * 0.08, y - h * 0.035)
    for i in range(2):
        C.rect(ctx, x + h * (0.04 + i * 0.07), y - h * (0.05 - (0.008 if i == 0 and k > 0.5 else 0)), h * 0.05, h * 0.022, C.mixc(s.ink, s.muted, 0.3 + 0.2 * i), h * 0.008)
    C.circle(ctx, x, y - h * 0.47, h * 0.035, _dark(c, 0.2))
    mx = hc[0] - sa * R * 0.55                           # the motor behind the guard
    look.block(ctx, lambda: C.rrect(ctx, mx - R * 0.32, hc[1] - R * 0.3, R * 0.64, R * 0.6, R * 0.28), _dark(c, 0.08), shadow=False)
    C.line(ctx, [(x, y - h * 0.47), (mx, hc[1] + R * 0.2)], _dark(c, 0.12), h * 0.04)
    ang = spin if spin is not None else t * 24 * k
    blur = C.clamp((k - 0.25) / 0.5)
    with C.at(ctx, hc[0], hc[1], sx=max(0.05, ca), sy=1):
        ctx.new_path(); ctx.arc(0, 0, R, 0, C.TAU); C.fill(ctx, C.alpha(s.ink, 0.06))
        bc = s.col(blade)
        if blur > 0:
            ctx.new_path(); ctx.arc(0, 0, R * 0.86, 0, C.TAU); C.fill(ctx, C.alpha(bc, 0.35 * blur))
        for i in range(3):
            with C.at(ctx, 0, 0, rot=ang + i * C.TAU / 3):
                bl = lambda: (ctx.move_to(R * 0.1, -R * 0.06), ctx.curve_to(R * 0.4, -R * 0.38, R * 0.86, -R * 0.3, R * 0.86, 0),
                              ctx.curve_to(R * 0.86, R * 0.2, R * 0.4, R * 0.2, R * 0.1, R * 0.06), ctx.close_path())
                ctx.new_path(); bl(); C.fill(ctx, C.alpha(bc, 1 - 0.75 * blur))
        C.circle(ctx, 0, 0, R * 0.16, _dark(c, 0.1))
        C.circle(ctx, -R * 0.04, -R * 0.04, R * 0.07, C.alpha(s.paper, 0.4))
        for rr in (0.36, 0.62, 0.86):                    # the guard: rings and spokes
            ctx.new_path(); ctx.arc(0, 0, R * rr, 0, C.TAU); C.stroke(ctx, C.alpha(metal, 0.75), h * 0.007)
        for i in range(16):
            a_ = i * C.TAU / 16
            C.line(ctx, [(math.cos(a_) * R * 0.18, math.sin(a_) * R * 0.18), (math.cos(a_) * R * 0.98, math.sin(a_) * R * 0.98)], C.alpha(metal, 0.7), h * 0.005)
        ctx.new_path(); ctx.arc(0, 0, R * 0.98, 0, C.TAU); C.stroke(ctx, metal, h * 0.022)
    return {'box': (x - R * 1.08, y - h - R * 0.02, R * 2.16, h + R * 0.02), 'button': btn, 'head': hc}


def toaster(ctx, x, y, h, pop=0.0, heat=0.0, brown=0.5, col='primary', toast=True, shadow=True):
    """A two-slot toaster standing on a counter at (x, y), h tall (its body), from the front: rounded shoulders, a
    shine, a browning dial, a crumb tray and its lever on the side. pop 0..1 throws the toast up out of the slots
    (it jumps past its rest and settles back on the lifter; 0: down and toasting, the lever down); heat 0..1 glows
    in the slots; brown 0..1 how done the bread is; toast 0..1 fades the slices (0 or False: the slots are empty).
    Returns anchors: box (the toast at its highest), lever, toast
    (the top of the front slice)."""
    s = look.S()
    c = s.col(col)
    w = h * 1.3
    top = y - h
    _ground(ctx, x, y, w * 0.55, h * 0.04, shadow)
    k = C.clamp(pop)
    e = C.out_back(k, 2.6) if k > 0 else 0.0
    rest_dn, rest_up = top + h * 0.12, top - h * 0.36
    ty = C.mix(rest_dn, rest_up, e)
    bread = C.mixc(C.mixc(_tone('wood'), s.paper, 0.55), C.mixc(_tone('wood'), s.ink, 0.25), C.clamp(brown))
    crust = _dark(bread, 0.3)

    def slices():
        for i, (dx, dy) in enumerate(((-w * 0.06, -h * 0.03), (w * 0.03, 0.0))):
            sx_, sy_ = x + dx, ty + dy
            sl = lambda sx_=sx_, sy_=sy_: (ctx.move_to(sx_ - h * 0.32, sy_ + h * 0.7), ctx.line_to(sx_ - h * 0.32, sy_ + h * 0.12),
                                           ctx.curve_to(sx_ - h * 0.38, sy_ - h * 0.02, sx_ - h * 0.2, sy_ - h * 0.06, sx_, sy_ - h * 0.03),
                                           ctx.curve_to(sx_ + h * 0.2, sy_ - h * 0.06, sx_ + h * 0.38, sy_ - h * 0.02, sx_ + h * 0.32, sy_ + h * 0.12),
                                           ctx.line_to(sx_ + h * 0.32, sy_ + h * 0.7), ctx.close_path())
            look.block(ctx, sl, crust if i == 0 else crust, shadow=False)
            with C.at(ctx, sx_, sy_ + h * 0.3, scale=0.9):
                look.block(ctx, lambda: (ctx.move_to(-h * 0.32, h * 0.4), ctx.line_to(-h * 0.32, -h * 0.18), ctx.curve_to(-h * 0.38, -h * 0.32, -h * 0.2, -h * 0.36, 0, -h * 0.33),
                                         ctx.curve_to(h * 0.2, -h * 0.36, h * 0.38, -h * 0.32, h * 0.32, -h * 0.18), ctx.line_to(h * 0.32, h * 0.4), ctx.close_path()),
                           _dark(bread, 0.1 if i == 0 else 0.0), shadow=False)
    C.group(ctx, slices, C.clamp(float(toast)))
    if heat > 0.01 and _air():
        _glow(ctx, x, top + h * 0.02, w * 0.5, C.mixc(_warm(), _tone('alarm'), 0.4), 0.35 * C.clamp(heat))
    lv = C.mix(top + h * 0.7, top + h * 0.22, C.clamp(k * 3))
    C.rect(ctx, x + w / 2 - h * 0.02, top + h * 0.2, h * 0.04, h * 0.54, C.mixc(s.ink, s.muted, 0.2), h * 0.02)
    look.block(ctx, lambda: C.rrect(ctx, x + w / 2 - h * 0.02, lv - h * 0.05, h * 0.13, h * 0.1, h * 0.03), C.mixc(s.ink, s.muted, 0.3), shadow=False)
    def body():
        ctx.move_to(x - w / 2, y - h * 0.06)
        ctx.line_to(x - w / 2, top + h * 0.3)
        ctx.curve_to(x - w / 2, top, x - w / 2 + h * 0.06, top, x - w / 2 + h * 0.3, top)
        ctx.line_to(x + w / 2 - h * 0.3, top)
        ctx.curve_to(x + w / 2 - h * 0.06, top, x + w / 2, top, x + w / 2, top + h * 0.3)
        ctx.line_to(x + w / 2, y - h * 0.06)
        ctx.close_path()
    for q in (-1, 1):
        C.rect(ctx, x + q * w * 0.38 - h * 0.05, y - h * 0.06, h * 0.1, h * 0.06, C.mixc(s.ink, s.muted, 0.3), h * 0.015)
    _solid(ctx, body, c, x - w * 0.3, top, x + w * 0.6, y, 0.2)
    with C.clip(ctx, body):
        C.rect(ctx, x - w / 2 + h * 0.1, top + h * 0.12, w * 0.08, h * 0.7, C.alpha(s.paper, 0.28), h * 0.04)
        C.rect(ctx, x - w / 2, y - h * 0.16, w, h * 0.1, C.alpha(s.ink, 0.12))
        if heat > 0.01:
            C.rect(ctx, x - w / 2, top, w, h * 0.04, C.alpha(C.mixc(_warm(), _tone('alarm'), 0.4), 0.6 * C.clamp(heat)))
    dc = (x + w * 0.28, top + h * 0.5)
    look.block(ctx, lambda: ctx.arc(*dc, h * 0.08, 0, C.TAU), C.mixc(s.paper, s.muted, 0.25), shadow=False)
    C.line(ctx, [dc, (dc[0] + h * 0.05, dc[1] - h * 0.04)], s.ink, h * 0.016)
    return {'box': (x - w / 2 - h * 0.0, rest_up - h * 0.06 - h * 0.06 - (rest_dn - rest_up) * 0.12, w + h * 0.11, y - rest_up + h * 0.12 + (rest_dn - rest_up) * 0.12),
            'lever': (x + w / 2 + h * 0.05, lv), 'toast': (x + w * 0.03, ty - h * 0.03)}


def kettle(ctx, x, y, h, steam=0.0, on=0.0, boil=0.0, level=0.6, t=0.0, col='paper', shadow=True):
    """An electric kettle on its base on a counter at (x, y), h tall, from the side (spout to the right): a tapered
    body, a lid with a knob, a handle with its switch, a water window showing the level. on 0..1 lights the switch
    and the base; boil 0..1 rumbles the body and rattles the lid; steam 0..1 sends steam curling out of the spout
    with t. Returns anchors: box (without the steam), spout (where steam and water come out), handle (where a hand
    grips it), switch."""
    s = look.S()
    c = s.col(col)
    _ground(ctx, x, y, h * 0.42, h * 0.025, shadow)
    b = C.clamp(boil)
    jx = h * 0.004 * b * math.sin(t * 71.0) if b > 0 else 0.0
    lid_up = h * 0.012 * b * abs(math.sin(t * 37.0)) if b > 0 else 0.0
    dark = C.mixc(s.ink, s.muted, 0.25)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.4, y - h * 0.06, h * 0.8, h * 0.06, h * 0.025), dark, shadow=False)
    C.circle(ctx, x - h * 0.3, y - h * 0.03, h * 0.01, C.mixc(C.mixc(s.ink, s.muted, 0.5), _tone('ok'), C.clamp(on)))
    x += jx
    by, ty = y - h * 0.05, y - h * 0.8
    body = [(x - h * 0.34, by), (x - h * 0.25, ty), (x + h * 0.2, ty), (x + h * 0.32, by)]
    spout = (x + h * 0.4, ty - h * 0.02)
    look.block(ctx, lambda: (ctx.move_to(x + h * 0.16, ty + h * 0.05), ctx.curve_to(x + h * 0.28, ty + h * 0.04, x + h * 0.34, ty + h * 0.0, spout[0] - h * 0.01, spout[1] - h * 0.015),
                             ctx.line_to(spout[0] + h * 0.015, spout[1] + h * 0.02),
                             ctx.curve_to(x + h * 0.36, ty + h * 0.08, x + h * 0.3, ty + h * 0.16, x + h * 0.25, ty + h * 0.22), ctx.close_path()), _dark(c, 0.06), shadow=False)
    ctx.new_path(); ctx.move_to(x - h * 0.26, ty + h * 0.06)               # the handle: a thick loop at the back
    ctx.curve_to(x - h * 0.52, ty + h * 0.06, x - h * 0.52, by - h * 0.22, x - h * 0.33, by - h * 0.14)
    C.stroke(ctx, _dark(c, 0.15), h * 0.075)
    bp = lambda: _rpoly(ctx, body, h * 0.06)
    _solid(ctx, bp, c, x - h * 0.2, ty, x + h * 0.4, by, 0.2)
    win = (x - h * 0.2, ty + h * 0.16, h * 0.07, h * 0.5)
    C.rect(ctx, *win, C.mixc(s.paper, _tone('sky'), 0.3), h * 0.035)
    lv = win[1] + win[3] * (1 - C.clamp(level))
    with C.clip(ctx, lambda: C.rrect(ctx, *win, h * 0.035)):
        C.rect(ctx, win[0], lv, win[2], win[1] + win[3] - lv, C.mixc(_tone('sky'), s.primary, 0.35))
        if b > 0.05:
            for i in range(4):
                bub = ((t * 1.6 + i * 0.27) % 1.0)
                C.circle(ctx, win[0] + win[2] * (0.3 + 0.4 * (i % 2)), win[1] + win[3] - bub * (win[1] + win[3] - lv), h * 0.008, C.alpha(s.paper, 0.7 * b))
    for i in range(4):
        C.line(ctx, [(win[0] + win[2], win[1] + win[3] * (0.2 + i * 0.2)), (win[0] + win[2] + h * 0.02, win[1] + win[3] * (0.2 + i * 0.2))], C.alpha(s.ink, 0.3), h * 0.006)
    C.rect(ctx, x - h * 0.3, ty + h * 0.06, h * 0.06, h * 0.5, C.alpha(s.paper, 0.0))
    sw = (x - h * 0.43, by - h * 0.16)
    C.rect(ctx, sw[0] - h * 0.025, sw[1] - h * 0.012, h * 0.05, h * 0.03, C.mixc(dark, _tone('ok'), C.clamp(on)), h * 0.01)
    with C.at(ctx, 0, -lid_up):
        look.block(ctx, lambda: (ctx.move_to(x - h * 0.25, ty + h * 0.005), ctx.curve_to(x - h * 0.22, ty - h * 0.08, x + h * 0.17, ty - h * 0.08, x + h * 0.2, ty + h * 0.005), ctx.close_path()), _dark(c, 0.08), shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.05, ty - h * 0.12, h * 0.1, h * 0.06, h * 0.025), dark, shadow=False)
    if steam > 0.01 and _air():
        for i in range(7):                               # steam: puffs from the spout, rising, curling, thinning
            p = (t * 0.55 + i / 7) % 1.0
            px_ = spout[0] + h * (0.1 * p + 0.06 * math.sin(p * 5.0 + i * 1.9)) + h * 0.03 * C.noise1(t * 0.7 + i, 3)
            py_ = spout[1] - h * 0.04 - p * h * 0.75
            r_ = h * (0.03 + 0.07 * p)
            C.circle(ctx, px_, py_, r_, C.alpha(s.paper, 0.5 * C.clamp(steam) * (1 - p) * C.clamp(p * 6)))
    return {'box': (x - jx - h * 0.53, y - h * 0.94, h * 0.95, h * 0.94), 'spout': spout, 'handle': (x - h * 0.46, by - h * 0.4), 'switch': sw}


def keys(ctx, x, y, size, t=0.0, swing=0.0, col='accent', hook=True):
    """A bunch of keys hanging from a hook on the wall at (x, y), `size` long: a ring, a house key, a long key and a
    blank tag in the brand colour. swing 0..1 is a knock at t=0: the bunch swings on the hook and each key on the ring
    a little after it, dying away as t goes on. Returns anchors: box, ring (its centre), tag (the tag's blank face)."""
    s = look.S()
    metal = _tone('metal')
    r = size * 0.11
    if hook:
        look.block(ctx, lambda: C.rrect(ctx, x - size * 0.05, y - size * 0.06, size * 0.1, size * 0.1, size * 0.03), C.mixc(s.ink, s.muted, 0.3), shadow=False)
        ctx.new_path(); ctx.move_to(x, y); ctx.line_to(x, y + size * 0.04); C.stroke(ctx, C.mixc(s.ink, s.muted, 0.3), size * 0.035)
    sw = C.clamp(swing)
    def ang(lag, f=1.25):
        tt = max(0.0, t - lag)
        return sw * 0.55 * math.exp(-1.4 * tt) * math.sin(C.TAU * f * tt + 0.0)
    a0 = ang(0.0)
    tag_box = None
    with C.at(ctx, x, y + size * 0.04, rot=a0 * 0.4):
        ring_c = (0, r)
        ctx.new_path(); ctx.arc(0, r, r, 0, C.TAU); C.stroke(ctx, C.mixc(metal, s.ink, 0.2), size * 0.025)
        hang = (0, 2 * r)
        for i, (base, kind) in enumerate(((-0.42, 'tag'), (0.06, 'house'), (0.4, 'long'))):
            a = base + (ang(0.07 * (i + 1), 1.4) - a0 * 0.4) * 0.8
            with C.at(ctx, hang[0], hang[1], rot=a):
                if kind == 'tag':
                    C.line(ctx, [(0, 0), (0, size * 0.1)], C.mixc(s.ink, s.muted, 0.3), size * 0.02)
                    look.block(ctx, lambda: C.rrect(ctx, -size * 0.13, size * 0.09, size * 0.26, size * 0.42, size * 0.08), s.col(col), shadow=False)
                    C.circle(ctx, 0, size * 0.15, size * 0.025, C.mixc(s.col(col), s.ink, 0.45))
                    tag_box = (x - size * 0.1, y + size * 0.3, size * 0.2, size * 0.25)
                elif kind == 'house':
                    look.block(ctx, lambda: (C.rrect(ctx, -size * 0.1, 0, size * 0.2, size * 0.2, size * 0.07)), metal, shadow=False)
                    C.circle(ctx, 0, size * 0.06, size * 0.03, C.mixc(metal, s.ink, 0.5))
                    blade = [(-size * 0.035, size * 0.19), (size * 0.035, size * 0.19), (size * 0.035, size * 0.6), (0, size * 0.66), (-size * 0.035, size * 0.6),
                             (-size * 0.035, size * 0.5), (-size * 0.065, size * 0.47), (-size * 0.035, size * 0.42), (-size * 0.065, size * 0.37), (-size * 0.035, size * 0.32)]
                    look.block(ctx, lambda: C.poly(ctx, blade), metal, shadow=False)
                    C.line(ctx, [(size * 0.012, size * 0.22), (size * 0.012, size * 0.58)], C.alpha(s.ink, 0.2), size * 0.012)
                else:
                    look.block(ctx, lambda: C.rrect(ctx, -size * 0.07, 0, size * 0.14, size * 0.16, size * 0.03), C.mixc(metal, s.accent, 0.35), shadow=False)
                    C.circle(ctx, 0, size * 0.045, size * 0.025, C.mixc(metal, s.ink, 0.5))
                    look.block(ctx, lambda: C.rrect(ctx, -size * 0.025, size * 0.15, size * 0.05, size * 0.66, size * 0.02), C.mixc(metal, s.accent, 0.35), shadow=False)
                    for j in range(2):
                        C.rect(ctx, size * 0.02, size * (0.68 + j * 0.06), size * 0.05, size * 0.035, C.mixc(metal, s.accent, 0.35))
    return {'box': (x - size * 0.62, y - size * 0.06, size * 1.24, size * 1.08), 'ring': (x, y + size * 0.04 + r), 'tag': tag_box}


def tap(ctx, x, y, h, run=0.0, t=0.0, basin=True, col=None, bowl='paper'):
    """A tall tap over a bowl basin standing on a counter at (x, y), h tall: a swan-neck spout, a lever that lifts as
    run goes up, and running water: run 0..1 sends the stream down (its head falls into the bowl first, then it
    thickens to a full flow that wobbles with t, splashing at the bowl). basin=False: the tap alone over a sunk sink.
    Returns anchors: box, spout (where the water leaves), lever (where a hand lifts it), bowl (box of the basin)."""
    s = look.S()
    metal = _tone('metal') if col is None else s.col(col)
    k = C.clamp(run)
    bw, bh = h * 0.95, h * 0.3
    bowl_box = (x - bw / 2, y - bh, bw, bh)
    tx = x + bw * 0.42                                   # the tap stands behind the bowl's right side
    sp = (x + h * 0.02, y - h * 0.74)
    water = C.mixc(_tone('sky'), s.primary, 0.25)
    ctx.new_path(); ctx.move_to(tx, y - bh + h * 0.02)
    ctx.line_to(tx, y - h * 0.82)
    ctx.curve_to(tx, y - h * 1.02, sp[0], y - h * 1.02, sp[0], y - h * 0.82)
    ctx.line_to(sp[0], sp[1])
    C.stroke(ctx, C.mixc(metal, s.ink, 0.15), h * 0.06)
    ctx.new_path(); ctx.move_to(tx - h * 0.012, y - bh); ctx.line_to(tx - h * 0.012, y - h * 0.82)
    ctx.curve_to(tx - h * 0.012, y - h * 0.98, sp[0] + h * 0.03, y - h * 0.99, sp[0] + h * 0.015, y - h * 0.86)
    C.stroke(ctx, C.alpha(s.paper, 0.4), h * 0.014)
    C.rect(ctx, sp[0] - h * 0.035, sp[1] - h * 0.01, h * 0.07, h * 0.03, C.mixc(metal, s.ink, 0.3), h * 0.01)
    la = -0.15 - 0.75 * k                                # the lever on the tap's side, lifting
    lp = (tx + h * 0.03, y - h * 0.5)
    with C.at(ctx, lp[0], lp[1], rot=la):
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.015, -h * 0.02, h * 0.2, h * 0.04, h * 0.02), metal, shadow=False)
    C.circle(ctx, lp[0], lp[1], h * 0.03, C.mixc(metal, s.ink, 0.2))
    look.block(ctx, lambda: C.rrect(ctx, tx - h * 0.06, y - bh - h * 0.02 if basin else y - h * 0.03, h * 0.12, h * 0.03, h * 0.012), C.mixc(metal, s.ink, 0.2), shadow=False)
    if not basin:
        look.block(ctx, lambda: C.rrect(ctx, tx - h * 0.06, y - h * 0.03, h * 0.12, h * 0.03, h * 0.012), C.mixc(metal, s.ink, 0.2), shadow=False)
    floor_ = y - bh * 0.35 if basin else y
    if k > 0.01:                                         # the stream: its head falls, then it thickens and wobbles
        head = sp[1] + h * 0.02 + (floor_ - sp[1]) * C.clamp(k / 0.35)
        sw = h * 0.035 * (0.35 + 0.65 * C.clamp((k - 0.2) / 0.8))
        pts_l, pts_r = [], []
        n = 14
        for i in range(n + 1):
            u = i / n
            yy = sp[1] + h * 0.02 + (head - sp[1] - h * 0.02) * u
            wob = h * 0.004 * C.noise1(t * 6 - u * 3, 5) * k
            ww = sw * (1 - 0.25 * u) / 2
            pts_l.append((sp[0] - ww + wob, yy)); pts_r.append((sp[0] + ww + wob, yy))
        def stream():
            ctx.move_to(*pts_l[0])
            for p_ in pts_l[1:]:
                ctx.line_to(*p_)
            for p_ in pts_r[::-1]:
                ctx.line_to(*p_)
            ctx.close_path()
        ctx.new_path(); stream(); C.fill(ctx, C.alpha(water, 0.75))
        C.line(ctx, [(p_[0] + sw * 0.18, p_[1]) for p_ in pts_l[1:-1]], C.alpha(s.paper, 0.5), max(1.0, sw * 0.18))
    if basin:
        bp = lambda: (ctx.move_to(x - bw / 2, y - bh), ctx.line_to(x + bw / 2, y - bh),
                      ctx.curve_to(x + bw / 2, y - bh * 0.2, x + bw * 0.3, y, x, y),
                      ctx.curve_to(x - bw * 0.3, y, x - bw / 2, y - bh * 0.2, x - bw / 2, y - bh), ctx.close_path())
        _solid(ctx, bp, s.col(bowl), x - bw * 0.2, y - bh, x + bw * 0.5, y, 0.18)
        look.block(ctx, lambda: C.rrect(ctx, x - bw / 2 - h * 0.01, y - bh - h * 0.012, bw + h * 0.02, h * 0.025, h * 0.012), C.mixc(s.col(bowl), s.paper, 0.4), shadow=False)
    if k > 0.35 and _air():                              # splashes where it lands
        for i in range(6):
            p = (t * 2.3 + i / 6) % 1.0
            dx = (i - 2.5) * h * 0.025 * (0.5 + p)
            yy = (y - bh if basin else y) - h * 0.012 - math.sin(p * math.pi) * h * 0.06 * (0.6 + 0.4 * (i % 2))
            C.circle(ctx, sp[0] + dx, yy, h * 0.008 * (1 - 0.5 * p), C.alpha(water, 0.7 * (1 - p) * k))
    return {'box': (x - bw / 2 - h * 0.01, y - h, bw + h * 0.2, h), 'spout': sp, 'lever': (lp[0] + h * 0.17 * math.cos(la), lp[1] + h * 0.17 * math.sin(la)),
            'bowl': bowl_box if basin else None}


def dresser(ctx, x, y, w, h, open_=0.0, rows=3, col=None, knobs='metal', clothes=True, shadow=True):
    """A chest of drawers standing on the floor at (x, y), w wide and h tall, from the front: a top that overhangs, a
    plinth, `rows` drawers with two knobs each. open_ (a number for the top drawer, or one number per drawer, 0..1)
    pulls drawers out toward the camera: seen a little from above, a drawer's front comes down and its inside shows
    over it, folded clothes in it (clothes=False: empty). Returns anchors: box, top (y of the surface), pulls
    [(x, y)] (the middle of each drawer's front, where a hand pulls)."""
    s = look.S()
    wood = _tone('wood') if col is None else s.col(col)
    _ground(ctx, x, y, w * 0.56, w * 0.04, shadow)
    opens = list(open_) if isinstance(open_, (list, tuple)) else [open_] + [0.0] * (rows - 1)
    opens = (opens + [0.0] * rows)[:rows]
    x0 = x - w / 2
    tt = h * 0.05
    body = lambda: ctx.rectangle(x0, y - h + tt, w, h - tt - h * 0.05)
    _solid(ctx, body, _dark(wood, 0.12), x0, 0, x0 + w * 1.2, 0, 0.1)
    look.block(ctx, lambda: C.rrect(ctx, x0 - w * 0.02, y - h, w * 1.04, tt, tt * 0.3), wood, shadow=False)
    C.rect(ctx, x0 + w * 0.03, y - h * 0.05, w * 0.94, h * 0.05, _dark(wood, 0.35))
    top_ = y - h + tt + h * 0.02
    rh = (y - h * 0.07 - top_) / rows
    pulls = []
    order = list(range(rows))
    for i in order:                                       # drawers, top to bottom; an open one's front over the next
        dy = top_ + i * rh
        o = C.smooth(C.clamp(opens[i]))
        drop = o * rh * 0.32                              # its front comes down as it comes out
        fr = (x0 + w * 0.03, dy + h * 0.008 + drop, w * 0.94, rh - h * 0.016)
        if o > 0.005:
            C.rect(ctx, x0 + w * 0.03, dy + h * 0.008, w * 0.94, rh - h * 0.016, C.mixc(wood, s.ink, 0.6))
            iy = dy + h * 0.008
            inner = (fr[0] + w * 0.03, iy, fr[2] - w * 0.06, drop + h * 0.01)
            C.rect(ctx, *inner, C.mixc(wood, s.paper, 0.2))
            C.rect(ctx, inner[0], inner[1], inner[2], inner[3] * 0.35, C.alpha(s.ink, 0.18))
            if clothes and drop > h * 0.01:
                for j, cn in enumerate(('soft', 'primary', 'paper', 'secondary')):
                    cx_ = inner[0] + inner[2] * (0.06 + j * 0.23)
                    look.block(ctx, lambda cx_=cx_: C.rrect(ctx, cx_, inner[1] + inner[3] * 0.45, inner[2] * 0.2, inner[3] * 0.7 + h * 0.01, h * 0.01), C.mixc(s.col(cn), s.ink, 0.06), shadow=False)
            for q in (0, 1):                              # the drawer box's sides, from the slot down to its front
                sx_ = fr[0] + (fr[2] - w * 0.02) * q
                C.rect(ctx, sx_, iy, w * 0.02, drop + h * 0.01, _dark(wood, 0.2))
        look.block(ctx, lambda fr=fr: C.rrect(ctx, *fr, h * 0.01), wood, shadow=False)
        _shade(ctx, lambda fr=fr: ctx.rectangle(*fr), fr[0], fr[1], fr[0] + fr[2] * 1.2, fr[1] + fr[3], 0.12)
        C.rect(ctx, fr[0] + fr[2] * 0.04, fr[1] + fr[3] * 0.12, fr[2] * 0.92, fr[3] * 0.76, C.alpha(s.ink, 0.06), h * 0.008)
        ky = fr[1] + fr[3] / 2
        for q in (-0.25, 0.25):
            C.circle(ctx, x + q * w, ky, h * 0.022, _tone(knobs) if knobs in ('metal',) else s.col(knobs))
            C.circle(ctx, x + q * w - h * 0.006, ky - h * 0.006, h * 0.008, C.alpha(s.paper, 0.55))
        pulls.append((x, ky))
    return {'box': (x0 - w * 0.02, y - h, w * 1.04, h), 'top': y - h, 'pulls': pulls}


def book(ctx, x, y, w, turn=0.0, col='primary', seed=1, ribbon='accent'):
    """An open book centred on (x, y), w wide open (on a table seen from above, or held up to the camera): a cover
    round two blocks of pages, a gutter, lines of blank text. turn counts pages turned (a fraction is a page in the
    air: it lifts off the right, bends, and lies down on the left). Returns anchors: box, pages [left box, right box]
    (where the film writes)."""
    s = look.S()
    c = s.col(col)
    ph = w * 0.66
    pw = w * 0.47
    x0, y0 = x - w / 2, y - ph / 2
    paper = C.mixc(s.paper, _tone('wood'), 0.05)
    look.block(ctx, lambda: C.rrect(ctx, x0 - w * 0.025, y0 - w * 0.025, w * 1.05, ph + w * 0.05, w * 0.02), c, shadow=False)
    if ribbon:
        C.rect(ctx, x - w * 0.006, y0 + ph, w * 0.012, ph * 0.12, s.col(ribbon), w * 0.004)
    n = math.floor(turn)
    fr = turn - n
    for side, sx in ((-1, x - pw), (1, x)):              # the two blocks of pages, edges stepped at the outside
        for j in range(3):
            ex = sx - w * 0.006 * j if side < 0 else sx + w * 0.006 * j
            C.rect(ctx, ex, y0 + w * 0.004 * j, pw, ph - w * 0.008 * j, C.mixc(paper, s.muted, 0.1 + 0.06 * j))
        C.rect(ctx, sx, y0, pw, ph, paper)
        g = C.lgrad(x, 0, x + side * pw * 0.25, 0, [(0, C.alpha(s.ink, 0.16)), (1, C.alpha(s.ink, 0.0))])
        ctx.set_source(g); ctx.rectangle(sx, y0, pw, ph); ctx.fill()
    def text(ctx_, bx, page_no, sx_=1.0):
        r = C.rnd(seed * 101 + page_no * 7)
        for i in range(11):
            ln = 0.55 + 0.4 * r.random() if i not in (4, 10) else 0.3 + 0.3 * r.random()
            ly = y0 + ph * (0.1 + i * 0.075)
            C.rect(ctx_, bx + pw * 0.12 * sx_, ly, pw * 0.76 * ln * sx_, ph * 0.022, C.alpha(s.ink, 0.22), ph * 0.01)
    text(ctx, x - pw, 2 * n)
    text(ctx, x, 2 * n + 1 + (2 if fr > 0 else 0))
    if fr > 0:                                           # the page in the air: lifting, bending, laying down
        th = math.pi * C.inout(fr)
        ca = math.cos(th)
        ex = x + pw * ca
        lift = ph * 0.05 * math.sin(th)
        bend = pw * 0.22 * math.sin(th)
        def leaf():
            ctx.move_to(x, y0)
            ctx.curve_to(x + (ex - x) * 0.3, y0 - lift * 0.5, ex - (ex - x) * 0.1 - bend * 0.3, y0 - lift, ex, y0 - lift)
            ctx.line_to(ex, y0 + ph + lift)
            ctx.curve_to(ex - (ex - x) * 0.1 - bend * 0.3, y0 + ph + lift, x + (ex - x) * 0.3, y0 + ph + lift * 0.5, x, y0 + ph)
            ctx.close_path()
        look.block(ctx, leaf, paper, shadow=False)
        g = C.lgrad(x, 0, ex if abs(ex - x) > 1 else x + 1, 0, [(0, C.alpha(s.ink, 0.04 + 0.2 * abs(math.sin(th)))), (1, C.alpha(s.ink, 0.02 + 0.1 * (1 - abs(ca))))])
        with C.clip(ctx, leaf):
            ctx.set_source(g); ctx.paint()
            if abs(ca) > 0.15:
                ctx.save(); ctx.translate(x, 0); ctx.scale(ca, 1); ctx.translate(-x, 0)
                text(ctx, x, 2 * n + (1 if ca > 0 else 2))
                ctx.restore()
    C.line(ctx, [(x, y0), (x, y0 + ph)], C.alpha(s.ink, 0.25), w * 0.004)
    return {'box': (x0 - w * 0.03, y0 - w * 0.03 - ph * 0.05, w * 1.06, ph + w * 0.06 + ph * 0.1 + ph * 0.12),
            'pages': [(x - pw + pw * 0.1, y0 + ph * 0.08, pw * 0.8, ph * 0.84), (x + pw * 0.1, y0 + ph * 0.08, pw * 0.8, ph * 0.84)]}


def curtains(ctx, x, y, w, h, drawn=0.0, breeze=0.0, t=0.0, col='soft', rod=True, folds=7):
    """A pair of curtains on a rod, the rod centred at (x, y), w across, falling h: pleated panels with rings, the
    folds shaded. drawn 0..1 pulls them together (0: gathered at the sides, 1: shut in the middle, the folds
    spreading out); breeze 0..1 lifts and ripples their lower half, each fold a little after the one before, with t.
    Returns anchors: box, gap (x0, x1: the open part between them)."""
    s = look.S()
    c = s.col(col)
    d = C.clamp(drawn)
    pw = w * C.mix(0.17, 0.5, d)                         # each panel's width
    rodc = C.mixc(s.ink, s.muted, 0.4)
    if rod:
        C.rect(ctx, x - w * 0.53, y - h * 0.006, w * 1.06, h * 0.012 + 1.0, rodc, h * 0.006)
        for q in (-1, 1):
            C.circle(ctx, x + q * w * 0.54, y, h * 0.014, rodc)
    for sg in (-1, 1):
        outer = x + sg * w * 0.5
        inner = outer - sg * pw
        n = folds
        xs = [outer + (inner - outer) * i / n for i in range(n + 1)]
        def dx(i, v):                                     # sideways push of fold line i at depth v (0 top .. 1 hem)
            gust = breeze * h * 0.05 * (v ** 2) * (1.0 + 0.35 * math.sin(t * 2.6 - i * 0.7 + sg))
            return -sg * gust + (h * 0.012 * v * math.sin(i * 1.7 + sg) * (1 - d) if False else 0.0)
        hem = lambda i: y + h - breeze * h * 0.06 * (0.5 + 0.5 * math.sin(t * 2.6 - i * 0.7 + sg)) * (i / n) ** 1.2 - h * 0.012 * (i % 2)
        def panel():
            ctx.move_to(xs[0], y)
            for i in range(1, n + 1):
                ctx.line_to(xs[i], y + h * 0.01 * (i % 2))
            for j in range(1, 12):                       # down the inner edge, along the hem, up the outer edge
                ctx.line_to(xs[n] + dx(n, j / 12), y + h * j / 12)
            for i in range(n, -1, -1):
                ctx.line_to(xs[i] + dx(i, 1.0), hem(i))
            for j in range(11, 0, -1):
                ctx.line_to(xs[0] + dx(0, j / 12), y + h * j / 12)
            ctx.close_path()
        look.block(ctx, panel, c, shadow=False)
        with C.clip(ctx, panel):                          # the folds: light on their left faces, shade on their right
            for i in range(n):
                xa, xb = xs[i], xs[i + 1]
                lo, hi = (xa, xb) if xa < xb else (xb, xa)
                il, ih = (i, i + 1) if xa < xb else (i + 1, i)
                vs = [j / 12 for j in range(13)]
                p0 = [(lo + dx(il, v), y + h * v) for v in vs] + [(hi + dx(ih, v), y + h * v) for v in vs[::-1]]
                p0[12] = (p0[12][0], y + h * 1.1); p0[13] = (p0[13][0], y + h * 1.1)
                g = C.lgrad(lo + dx(il, 0.5), 0, hi + dx(ih, 0.5), 0,
                            [(0, C.alpha(s.paper, 0.14)), (0.45, C.alpha(s.paper, 0.0)), (1, C.alpha(s.ink, 0.16))])
                ctx.set_source(g); C.poly(ctx, p0); ctx.fill()
        for i in range(0, n + 1, 1):                     # the rings on the rod
            C.circle(ctx, xs[i], y, h * 0.01, C.mixc(rodc, s.paper, 0.2))
    return {'box': (x - w * 0.55, y - h * 0.015, w * 1.1, h * 1.015), 'gap': (x - w * 0.5 + pw, x + w * 0.5 - pw)}


# ---------- review sheets of the round-2 things (cells drawn one by one, captions under them) ----------
def _cell_bg(ctx, w, h, gy, kind='floor'):
    """a cell's backdrop: a wall and a floor meeting at gy ('floor'), a table top seen from above ('flat'), a wall
    with a hook at the top ('hang')"""
    s = look.S()
    if kind == 'flat':
        C.rect(ctx, 0, 0, w, h, C.mixc(_tone('wood'), s.paper, 0.55))
        return
    C.rect(ctx, 0, 0, w, h, _tone('wall'))
    if kind != 'hang':
        C.rect(ctx, 0, gy, w, h - gy, _tone('floor'))
        C.rect(ctx, 0, gy - 5, w, 5, C.mixc(s.paper, s.muted, 0.3))


def _compose(cells, path, cols=6, cw=300, ch=250, scale=1.0, debug=False, brand=None, title=None):
    """lay cells out on one picture: cells are (caption, fn(ctx, cw, ch)); each is drawn alone at `scale`, its caption
    under it. debug=True outlines every returned 'box' in red."""
    import os
    import cairo
    from . import style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    pad, lab = 10, 26
    rows = (len(cells) + cols - 1) // cols
    top = 44 if title else 0
    W_, H_ = int((cols * (cw + pad) + pad) * scale), int((rows * (ch + lab + pad) + pad + top) * scale)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    sc = cairo.Context(surf)
    sc.set_source_rgb(0.12, 0.12, 0.14); sc.paint()
    old = C.RS, C.LOG
    try:
        for i, (cap, fn) in enumerate(cells):
            cs = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(cw * scale), int(ch * scale))
            cx = cairo.Context(cs)
            cx.scale(scale, scale)
            C.RS, C.LOG = scale, None
            got = fn(cx, cw, ch)
            if debug:
                for b in (got if isinstance(got, list) else [got]):
                    if isinstance(b, dict) and b.get('box'):
                        cx.new_path(); cx.rectangle(*b['box']); C.stroke(cx, (1, 0, 0, 0.8), 1.0)
            cs.flush()
            x, y = pad + (i % cols) * (cw + pad), top + pad + (i // cols) * (ch + lab + pad)
            sc.save(); sc.translate(x * scale, y * scale); sc.set_source_surface(cs, 0, 0); sc.paint(); sc.restore()
            C.RS = scale
            sc.save(); sc.scale(scale, scale)
            sz = 13
            while sz > 8 and C.text_w(cap, sz, 'mono') > cw - 4:
                sz -= 0.5
            C.text(sc, cap, x + 2, y + ch + 18, sz, (0.9, 0.9, 0.9, 1), 'mono', 'l')
            sc.restore()
        if title:
            sc.save(); sc.scale(scale, scale)
            C.text(sc, title, pad + 2, 32, 20, (0.95, 0.95, 0.95, 1), 'mono', 'l')
            sc.restore()
    finally:
        C.RS, C.LOG = old
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    surf.write_to_png(path)
    return path



# ---------- the round-2 things: one table for the sheets, the strips and the stand check ----------
def _eased(u, over=0.0):
    """0..1 eased in and out, a little past 1 and back when over > 0 (a strip's eight frames of one move)"""
    return C.smooth(u) + over * math.sin(math.pi * C.clamp((u - 0.6) / 0.4))


_SEQ = [i / 7 for i in range(8)]


def _strip(fn):
    """eight (k, t) pairs from fn(u, i) for u = 0..1"""
    return [fn(u, i) for i, u in enumerate(_SEQ)]


# (name, rest, size, draw(ctx, x, y, S, k, t) -> anchors, states checked, strip [(k, t)] or None, which sheet)
# rest: 'floor' stands on y; 'hang' hangs from the top of its box; 'flat' lies centred on (x, y) seen from above.
# size: S as a share of the cell's height (of its width for 'flat').
THINGS = [
    ('backpack', 'floor', 0.62, lambda c, x, y, S, k, t: backpack(c, x, y, S), (0,), None, None),
    ('umbrella', 'floor', 0.8, lambda c, x, y, S, k, t: umbrella(c, x, y, S, open_=k), (0, 0.3, 0.7, 0.85, 1), _strip(lambda u, i: (u, 0)), 2),
    ('umbrella, tip down', 'floor', 0.8, lambda c, x, y, S, k, t: umbrella(c, x, y, S, open_=0, tip_down=True), (0,), None, None),
    ('suitcase', 'floor', 0.5, lambda c, x, y, S, k, t: suitcase(c, x, y, S, handle=k), (0, 0.5, 1), _strip(lambda u, i: (min(1.0, _eased(u * 1.15, 0.0)) - 0.04 * math.sin(math.pi * C.clamp((u - 0.85) / 0.15)), 0)), 2),
    ('helmet', 'floor', 0.5, lambda c, x, y, S, k, t: helmet(c, x, y, S * 1.1), (0,), None, None),
    ('headphones', 'floor', 0.5, lambda c, x, y, S, k, t: headphones(c, x, y, S), (0,), None, None),
    ('water bottle, flask', 'floor', 0.6, lambda c, x, y, S, k, t: water_bottle(c, x, y, S), (0,), None, None),
    ('water bottle, clear', 'floor', 0.6, lambda c, x, y, S, k, t: water_bottle(c, x, y, S, 'primary', kind='clear', fill=0.6), (0,), None, None),
    ('sneakers', 'floor', 0.5, lambda c, x, y, S, k, t: sneakers(c, x, y, S * 0.9, col='primary', trim='accent'), (0,), None, None),
    ('cactus (barrel)', 'floor', 0.66, lambda c, x, y, S, k, t: (plant(c, x, y, S, 'barrel', pot='soft', t=t), {'box': (x - S * 0.21, y - S * 0.71, S * 0.42, S * 0.71)})[1], (0,), None, None),
    ('succulent', 'floor', 0.66, lambda c, x, y, S, k, t: (plant(c, x, y, S, 'succulent', pot='primary', t=t), {'box': (x - S * 0.33, y - S * 0.6, S * 0.66, S * 0.6)})[1], (0,), None, None),
    ('coat rack', 'floor', 0.8, lambda c, x, y, S, k, t: coat_rack(c, x, y, S * 0.92, t=t), (0,), None, None),
    ('guitar', 'floor', 0.86, lambda c, x, y, S, k, t: guitar(c, x, y, S, strum=k, t=t), (0, 1), _strip(lambda u, i: (1.0, i * 0.09)), 2),
    ('basket', 'floor', 0.9, lambda c, x, y, S, k, t: basket(c, x, y, S * 0.62, handles=k), (0, 0.5, 1), _strip(lambda u, i: (_eased(u, 0.05), 0)), 2),
    ('carton', 'floor', 0.55, lambda c, x, y, S, k, t: carton(c, x, y, S * 0.95, flaps=k), (0, 0.3, 0.6, 1), _strip(lambda u, i: (u, 0)), 2),
    ('wastebasket', 'floor', 0.5, lambda c, x, y, S, k, t: wastebasket(c, x, y, S), (0,), None, None),
    ('door', 'floor', 0.78, lambda c, x, y, S, k, t: door(c, x, y, S, open_=k), (0, 0.4, 0.8, 1), _strip(lambda u, i: (_eased(u, 0.05), 0)), 1),
    ('microwave', 'floor', 0.5, lambda c, x, y, S, k, t: microwave(c, x, y, S * 1.5, door=_eased(C.clamp((k - 0.3) / 0.7), 0.04),
                                                                    on=1.0 if k < 0.3 else 0.0, t=t), (0, 0.65, 1), _strip(lambda u, i: (u, u * 1.5)), 2),
    ('wallet', 'flat', 0.34, lambda c, x, y, S, k, t: wallet(c, x + S * 0.5, y, S, open_=k), (0, 0.5, 1), _strip(lambda u, i: (_eased(u), 0)), 2),
    ('notebook', 'flat', 0.26, lambda c, x, y, S, k, t: notebook(c, x + S * 0.35, y, S, open_=k), (0, 0.5, 1), _strip(lambda u, i: (_eased(u), 0)), 2),
    ('desk lamp', 'floor', 0.78, lambda c, x, y, S, k, t: desk_lamp(c, x - S * 0.12, y, S, lit=k), (0, 1), _strip(lambda u, i: (switch_on(i * 0.07, 0.07), 0)), 1),
    ('desk fan', 'floor', 0.8, lambda c, x, y, S, k, t: desk_fan(c, x, y, S, on=k, turn=math.sin(t * 1.3), spin=t * t * 9), (0, 0.5, 1), _strip(lambda u, i: (u, i * 0.25)), 2),
    ('toaster', 'floor', 0.36, lambda c, x, y, S, k, t: toaster(c, x, y, S, pop=k, heat=1.0 if k == 0 else 0.0), (0, 0.3, 0.6, 1), _strip(lambda u, i: (u, 0)), 2),
    ('kettle', 'floor', 0.6, lambda c, x, y, S, k, t: kettle(c, x, y, S, steam=k, on=1.0, boil=k, t=t), (0, 1), _strip(lambda u, i: (u, i * 0.17)), 1),
    ('keys', 'hang', 0.7, lambda c, x, y, S, k, t: keys(c, x, y, S, swing=k, t=t), (0, 1), _strip(lambda u, i: (1.0, i * 0.09)), 2),
    ('tap and basin', 'floor', 0.62, lambda c, x, y, S, k, t: tap(c, x, y, S, run=k, t=t), (0, 0.2, 1), _strip(lambda u, i: (min(1.0, u * 1.3), i * 0.08)), 1),
    ('dresser', 'floor', 0.66, lambda c, x, y, S, k, t: dresser(c, x, y, S * 1.25, S, open_=k), (0, 0.5, 1), _strip(lambda u, i: (_eased(u, 0.03), 0)), 1),
    ('book', 'flat', 0.7, lambda c, x, y, S, k, t: book(c, x, y, S, turn=k), (0, 0.3, 0.5, 0.8), _strip(lambda u, i: (u * 0.98, 0)), 1),
    ('curtains, drawn', 'hang', 0.8, lambda c, x, y, S, k, t: curtains(c, x, y, S * 1.3, S * 0.95, drawn=k), (0, 0.5, 1), _strip(lambda u, i: (_eased(u), 0)), 1),
    ('curtains, breeze', 'hang', 0.8, lambda c, x, y, S, k, t: curtains(c, x, y, S * 1.3, S * 0.95, drawn=0.55, breeze=k, t=t), (1,), _strip(lambda u, i: (1.0, i * 0.18)), 1),
]

# older props that gained a state this round: strips only (they return no box)
OLDER = [
    ('laptop lid', 'floor', 0.5, lambda c, x, y, S, k, t: laptop(c, x, y, S, lid=k, on=k), _strip(lambda u, i: (_eased(u), 0))),
    ('fridge door', 'floor', 0.88, lambda c, x, y, S, k, t: fridge(c, x - S * 0.1, y, S, notes=5, door=k), _strip(lambda u, i: (_eased(u, 0.03), 0))),
    ('wall clock, tick', 'hang', 0.34, lambda c, x, y, S, k, t: wall_clock(c, x, y + S * 1.25, S, 10.17, t=t, tick=True), _strip(lambda u, i: (0, 3.92 + i * 0.03))),
    ('plant in a gust', 'floor', 0.78, lambda c, x, y, S, k, t: plant(c, x, y, S, wind=k, t=t), _strip(lambda u, i: (math.sin(math.pi * u) ** 0.7, i * 0.14))),
    ('phone, buzzing', 'floor', 0.5, lambda c, x, y, S, k, t: phone(c, x, y, S, on=1.0, buzz=1.0, ring=1.0, t=t), _strip(lambda u, i: (1.0, i * 0.045))),
    ('coffee machine, brewing', 'floor', 0.62, lambda c, x, y, S, k, t: coffee_machine(c, x, y, S, pot=0.15 + 0.6 * k, brew=1.0, t=t), _strip(lambda u, i: (u, i * 0.13))),
]


def _parts(mask):
    """the 8-connected parts of a boolean mask: [(x0, y0, x1, y1, area)] in pixels"""
    import numpy as np
    parent = []
    boxes = []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    prev = []
    for r in range(mask.shape[0]):
        row = mask[r]
        if not row.any():
            prev = []
            continue
        d = np.diff(np.concatenate(([0], row.astype(np.int8), [0])))
        cur = []
        for s0, e0 in zip(np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]):
            lab = len(parent)
            parent.append(lab)
            boxes.append([int(s0), r, int(e0), r + 1, int(e0 - s0)])
            for ps, pe, pl in prev:
                if ps <= e0 and s0 <= pe:
                    a, b = find(lab), find(pl)
                    if a != b:
                        parent[a] = b
            cur.append((s0, e0, lab))
        prev = cur
    out = {}
    for i, b in enumerate(boxes):
        root = find(i)
        o = out.setdefault(root, [b[0], b[1], b[2], b[3], 0])
        o[0], o[1], o[2], o[3] = min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3])
        o[4] += b[4]
    return [tuple(v) for v in out.values()]


def _measure(draw, rest, size, k=0.0, t=0.0, canvas=1000):
    """draw one thing alone (no shadow, glow or steam) and return its ground point, its anchors and its solid mask"""
    import cairo
    import numpy as np
    W = H = canvas
    x, y = W / 2, {'floor': H * 0.86, 'hang': H * 0.1, 'flat': H / 2}[rest]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    old = C.RS, C.LOG
    C.RS, C.LOG = 1.0, None
    _SOLID[0] = True
    try:
        got = draw(ctx, x, y, size, k, t)
    finally:
        _SOLID[0] = False
        C.RS, C.LOG = old
    surf.flush()
    a = np.ndarray((H, W, 4), np.uint8, surf.get_data())[:, :, 3]
    return x, y, got, a > 127


TOL = 1.5       # px: how far a thing's lowest solid pixel may be from its line, and its solid from its box


def stand_problems(name, rest, draw, states, size=320.0, nudge=0.0, shrink=0.0):
    """What is wrong with one thing in each of its states: it floats over or sinks under its line, it does not reach
    what it hangs from, a part of it floats free, or it leaves the box it returns. nudge (px down) and shrink (a share
    off the box) are for the self-test."""
    import numpy as np
    out = []
    for k in states:
        dr = (lambda c, x, y, S, k_, t_: draw(c, x, y + nudge, S, k_, t_)) if nudge else draw
        x, y, got, mask = _measure(dr, rest, size, k)
        if not mask.any():
            out.append(f'{name} k={k:g}: draws nothing solid')
            continue
        bx, by, bw, bh = got['box']
        if shrink:
            bx, by, bw, bh = bx + bw * shrink / 2, by + bh * shrink / 2, bw * (1 - shrink), bh * (1 - shrink)
        rows = np.nonzero(mask.any(axis=1))[0]
        cols = np.nonzero(mask.any(axis=0))[0]
        x0, x1, y0, y1 = cols[0], cols[-1] + 1, rows[0], rows[-1] + 1
        spill = max(bx - x0, x1 - (bx + bw), by - y0, y1 - (by + bh))
        if spill > TOL:
            out.append(f'{name} k={k:g}: leaves its box by {spill:.1f} px')
        if rest == 'floor':
            if abs(by + bh - y) > TOL:
                out.append(f'{name} k={k:g}: its box ends {by + bh - y:+.1f} px off its line')
            if y1 < y - TOL:
                out.append(f'{name} k={k:g}: floats {y - y1:.1f} px over its line')
            elif y1 > y + TOL:
                out.append(f'{name} k={k:g}: sinks {y1 - y:.1f} px under its line')
        if rest == 'hang' and (y0 > y + TOL or by > y + TOL):
            out.append(f'{name} k={k:g}: does not reach what it hangs from ({y0 - y:+.1f} px under its line)')
        if rest in ('floor', 'hang'):
            for p in _parts(mask):
                if p[4] < 40:
                    continue
                if rest == 'floor' and p[3] < y1 - 3:
                    out.append(f'{name} k={k:g}: a part floats free ({p[4]} px, {y1 - p[3]} px over the ground)')
                if rest == 'hang' and p[1] > y0 + 3:
                    out.append(f'{name} k={k:g}: a part hangs free ({p[4]} px, {p[1] - y0} px under its hook)')
    return out


def stand_selftest():
    """the stand check must catch a thing lifted off its line, one pushed into it, a box too small, a lid that floats
    over its pot, and keys that hang under their hook: returns what it failed to catch"""
    miss = []
    bp = THINGS[0]
    if not any('floats' in p for p in stand_problems(bp[0], bp[1], bp[3], (0,), nudge=-10)):
        miss.append('a backpack lifted 10 px is not caught')
    if not any('sinks' in p for p in stand_problems(bp[0], bp[1], bp[3], (0,), nudge=10)):
        miss.append('a backpack pushed 10 px into the floor is not caught')
    if not any('box' in p for p in stand_problems(bp[0], bp[1], bp[3], (0,), shrink=0.2)):
        miss.append('a backpack bigger than its box is not caught')

    def lidded(c, x, y, S, k, t):
        C.rect(c, x - S * 0.3, y - S * 0.5, S * 0.6, S * 0.5, look.S().primary)
        C.rect(c, x - S * 0.32, y - S * 0.6, S * 0.64, S * 0.06, look.S().primary)     # 12 px over the pot
        return {'box': (x - S * 0.32, y - S * 0.6, S * 0.64, S * 0.6)}
    if not any('part floats' in p for p in stand_problems('lidded pot', 'floor', lidded, (0,), size=300)):
        miss.append('a lid floating over its pot is not caught')
    kk = [e for e in THINGS if e[0] == 'keys'][0]
    if not any('hangs from' in p for p in stand_problems(kk[0], kk[1], kk[3], (0,), nudge=30)):
        miss.append('keys 30 px under their hook (their hook plate under the line) are not caught')
    return miss


def stand_report(verbose=True):
    """run the stand check over every round-2 thing in every state it lists, and its self-test; returns the failures"""
    bad = []
    n = 0
    for name, rest, sz, draw, states, strip, _ in THINGS:
        p = stand_problems(name, rest, draw, states)
        n += len(states)
        bad += p
        if verbose:
            print(f'  {name:22s} {rest:5s} {len(states)} state(s)  ' + ('ok' if not p else f'{len(p)} problem(s)'))
    for p in bad:
        print('STAND', p)
    miss = stand_selftest()
    for m in miss:
        print('STAND self-test:', m)
    print(f'stand check: {len(THINGS)} things, {n} states, {len(bad)} problem(s); self-test ' + ('catches all 5 faults' if not miss else f'missed {len(miss)}'))
    return bad + miss


def _thing_cell(rest, sz, draw, k, t):
    """a sheet cell drawing function for one thing in one state"""
    def fn(ctx, w, h):
        gy = h * 0.88 if rest == 'floor' else (h * 0.1 if rest == 'hang' else h / 2)
        _cell_bg(ctx, w, h, gy, rest)
        S = (w if rest == 'flat' else h) * sz
        return draw(ctx, w / 2, gy, S, k, t)
    return fn


def new_sheet(path, brand=None, debug=False, scale=1.0):
    """a contact sheet of every round-2 thing, open where it opens (debug=True outlines the boxes they return)"""
    cells = []
    for name, rest, sz, draw, states, strip, _ in THINGS:
        k = {'toaster': 1.0, 'carton': 1.0, 'book': 0.6, 'kettle': 1.0, 'desk fan': 1.0, 'desk lamp': 1.0, 'tap and basin': 1.0,
             'umbrella': 1.0, 'suitcase': 1.0, 'basket': 1.0, 'notebook': 1.0, 'wallet': 1.0, 'curtains, drawn': 0.5,
             'curtains, breeze': 1.0, 'door': 0.5, 'dresser': 0.8, 'guitar': 1.0}.get(name, 0.0)
        cells.append((name, _thing_cell(rest, sz, draw, k, 0.4)))
    return _compose(cells, path, cols=6, cw=300, ch=250, scale=scale, debug=debug, brand=brand)


def strips_sheet(path, which=1, brand=None, scale=1.0, debug=False):
    """the animated things, one row of eight frames across one move each: which=1 the furniture, doors, lamps, taps,
    kettle, clock, plant, phone, curtains, book and coffee; which=2 the carried and handled things"""
    import os
    import cairo
    from . import style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    rows = [(n, r, sz, d, st) for n, r, sz, d, _, st, wh in THINGS if st and wh == which]
    if which == 1:
        rows = [(n, r, sz, d, st) for n, r, sz, d, st in OLDER] + rows
    cw, ch, lab, pad, side = 200, 150, 16, 6, 150
    W_ = int((side + 8 * (cw + pad) + pad) * scale)
    H_ = int((len(rows) * (ch + lab + pad) + pad) * scale)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    sc = cairo.Context(surf)
    sc.set_source_rgb(0.12, 0.12, 0.14); sc.paint()
    old = C.RS, C.LOG
    try:
        for r_, (name, rest, sz, draw, seq) in enumerate(rows):
            y = pad + r_ * (ch + lab + pad)
            C.RS = scale
            sc.save(); sc.scale(scale, scale)
            lines = C.wrap(name.replace(',', ''), side - 14, 12, 'mono')
            for j, wd in enumerate(lines):
                C.text(sc, wd, 8, y + ch / 2 + 6 - 9 * (len(lines) - 1) + j * 18, 12, (0.92, 0.92, 0.92, 1), 'mono', 'l')
            sc.restore()
            for i, (k, t) in enumerate(seq):
                cs = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(cw * scale), int(ch * scale))
                cx = cairo.Context(cs)
                cx.scale(scale, scale)
                C.RS, C.LOG = scale, None
                got = _thing_cell(rest, sz, draw, k, t)(cx, cw, ch)
                if debug and isinstance(got, dict) and got.get('box'):
                    cx.new_path(); cx.rectangle(*got['box']); C.stroke(cx, (1, 0, 0, 0.8), 1.0)
                cs.flush()
                x = side + pad + i * (cw + pad)
                sc.save(); sc.translate(x * scale, y * scale); sc.set_source_surface(cs, 0, 0); sc.paint(); sc.restore()
                C.RS = scale
                sc.save(); sc.scale(scale, scale)
                C.text(sc, f'k {k:.2f}  t {t:.2f}s', x + 2, y + ch + 13, 11, (0.7, 0.7, 0.7, 1), 'mono', 'l')
                sc.restore()
    finally:
        C.RS, C.LOG = old
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    surf.write_to_png(path)
    return path


if __name__ == '__main__':
    import argparse, os, sys
    ap = argparse.ArgumentParser(description='furniture and everyday things in the film\'s look')
    ap.add_argument('--sheet', help='write a contact sheet of every prop (the older rooms)')
    ap.add_argument('--new', help='write a contact sheet of the round-2 things, each with its box')
    ap.add_argument('--strips', help='write the animated things, eight frames a move (two files: <name>-1, <name>-2)')
    ap.add_argument('--check', action='store_true', help='every round-2 thing stands on its line and stays in its box '
                    '(measured in the plain brand: the drawing, not a brand\'s outline, shadow or wobble)')
    ap.add_argument('--debug', action='store_true', help='outline the boxes on the sheets')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    a = ap.parse_args()
    if a.sheet:
        print(sheet(a.sheet, a.brand))
    if a.new:
        print(new_sheet(a.new, a.brand, debug=a.debug))
    if a.strips:
        root_, ext = os.path.splitext(a.strips)
        for wh in (1, 2):
            print(strips_sheet(f'{root_}-{wh}{ext}', wh, a.brand, debug=a.debug))
    if a.check:
        from . import style
        style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
        sys.exit(1 if stand_report() else 0)
    if not (a.sheet or a.new or a.strips or a.check):
        ap.print_help()
    sys.exit(0)
