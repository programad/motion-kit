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
from . import look
from .vehicles import _rpoly, _tone, _glow


def _warm():
    s = look.S()
    return C.mixc(s.accent, s.paper, 0.45)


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


def plant(ctx, x, y, h, kind='leafy', col='secondary', pot='accent', t=0.0, seed=0, shadow=True):
    """A potted plant on the floor at (x, y), h tall, its leaves swaying slowly. kind: 'leafy' (big drooping leaves),
    'snake' (upright blades), 'cactus'."""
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
            a = (i - 3) * 0.13 + 0.02 * C.wob(t, 0.2, i + seed)
            ln = h * (0.74 - 0.07 * abs(i - 3)) * (0.9 + 0.1 * math.sin(i * 2.3))
            with C.at(ctx, x + (i - 3) * h * 0.022, top + h * 0.03, rot=a):
                ctx.new_path(); ctx.move_to(-h * 0.035, 0); ctx.curve_to(-h * 0.05, -ln * 0.5, -h * 0.03, -ln * 0.8, 0, -ln)
                ctx.curve_to(h * 0.03, -ln * 0.8, h * 0.05, -ln * 0.5, h * 0.035, 0); ctx.close_path()
                C.fill(ctx, C.mixc(leaf, s.ink, 0.07 * (i % 3)))
    else:
        for i in range(7):
            a = (i - 3) * 0.42 + 0.04 * C.wob(t, 0.18, i + seed)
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
    back_ = lambda: C.rrect(ctx, x - w * 0.43, y - h, w * 0.86, h * 0.72, w * 0.04)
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
            skip = r.random() > fill
            lean = r.random() < 0.08
            if not skip and bx + bw < x0 + w - t_:
                if lean:
                    with C.at(ctx, bx + bw, fy, rot=0.2):
                        C.rect(ctx, -bw, -bh, bw, bh, c, bw * 0.12)
                    bx += bh * 0.2
                else:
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


def window(ctx, x, y, w, h, night=0.0, t=0.0, curtains='soft', blind=0.0):
    """A window on an inside wall, centred on (x, y): the sky of the hour behind glazing bars (clouds by day, stars
    and a moon as night goes to 1), a sill, curtains that breathe (None for none), a blind that comes down with blind
    0..1. Returns anchors: glass (box), sill (x, y, w)."""
    s = look.S()
    n = C.clamp(night)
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
        C.circle(ctx, b[0] + w * 0.74, b[1] + h * 0.26, w * 0.07, C.alpha(s.paper, n))
        C.circle(ctx, b[0] + w * 0.71, b[1] + h * 0.24, w * 0.06, C.alpha(sky, n))
        for i in range(2):                                    # two clouds drifting, gone by night
            cx = b[0] + ((t * w * 0.012 * (1 + i * 0.6) + w * (0.2 + 0.55 * i)) % (w * 1.5)) - w * 0.25
            cy = b[1] + h * (0.25 + 0.3 * i)
            for dx, rr in ((-0.07, 0.05), (0, 0.07), (0.08, 0.05)):
                C.circle(ctx, cx + dx * w, cy, rr * w, C.alpha(s.paper, 0.9 * (1 - n)))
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


def fridge(ctx, x, y, h, col='paper', notes=0, seed=1, t=0.0, shadow=True):
    """A fridge on the floor at (x, y), h tall: a freezer door over a main door, long handles, and `notes` (0 to 12)
    paper notes stuck on the main door under round magnets, each a little crooked. Returns anchors: door (box),
    notes [(x, y, w, h)] (blank boxes for the film's words), top (y)."""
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
    names = ('accent', 'soft', 'paper', 'secondary')
    cols_, rows_ = 3, 4
    nw, nh = door[2] / cols_ * 0.8, door[3] / rows_ * 0.78
    for i in range(min(int(notes), cols_ * rows_)):
        nx = door[0] + (i % cols_) * door[2] / cols_ + door[2] / cols_ * 0.1
        ny = door[1] + (i // cols_) * door[3] / rows_ + door[3] / rows_ * 0.12
        rot = r.uniform(-0.09, 0.09)
        nc = s.col(names[i % 4]) if names[i % 4] != 'paper' else C.mixc(s.paper, s.accent, 0.12)
        with C.at(ctx, nx + nw / 2, ny, rot=rot + 0.01 * C.wob(t, 0.2, i)):
            C.rect(ctx, -nw / 2, 0, nw, nh, nc, nw * 0.04)
            C.rect(ctx, -nw / 2, nh * 0.84, nw, nh * 0.16, C.alpha(s.ink, 0.07), nw * 0.04)
            C.circle(ctx, 0, nh * 0.1, nw * 0.09, s.col(('primary', 'ink', 'secondary')[i % 3]))
        out.append((nx + nw * 0.1, ny + nh * 0.24, nw * 0.8, nh * 0.6))
    return {'door': door, 'notes': out, 'top': y - h}


def coffee_machine(ctx, x, y, h, pot=1.0, t=0.0, on=1.0, col=None):
    """A filter coffee machine standing on a counter at (x, y), h tall: a body with a water tank, a glass pot on the
    hot plate filled to pot (0 empty .. 1 full), a power light, and steam that rises while there is coffee. Returns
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
            n = int(round(n_full * keep))
            for q in range(n):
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


def wall_clock(ctx, x, y, r, hours=10.15, t=0.0, col='paper'):
    """A round wall clock centred on (x, y): twelve marks, an hour and a minute hand set by hours (15.5 = half past
    three), and a second hand that sweeps with t."""
    s = look.S()
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    C.circle(ctx, x, y, r * 0.86, s.col(col))
    for i in range(12):
        a = i * C.TAU / 12
        C.line(ctx, [(x + r * 0.68 * math.cos(a), y + r * 0.68 * math.sin(a)), (x + r * 0.78 * math.cos(a), y + r * 0.78 * math.sin(a))], C.alpha(s.ink, 0.6), r * (0.05 if i % 3 == 0 else 0.025))
    ha = (hours % 12) / 12 * C.TAU - math.pi / 2
    ma = (hours % 1) * C.TAU - math.pi / 2
    sa = (t % 60) / 60 * C.TAU - math.pi / 2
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


def bed(ctx, x, y, w, col='primary', sheet_col='paper', sleeper=0.0, head=-1, shadow=True):
    """A bed from the side on the floor at (x, y), w long: a headboard at the `head` end (-1 left, 1 right), a
    mattress, a pillow and a duvet. sleeper 0..1 raises the duvet over someone lying under it (the film draws the
    head on `pillow`). Returns anchors: pillow (where a head rests), top (y of the duvet), edge (where someone sits
    up: x, y), foot (x of the foot end)."""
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
    duvet = [(d0, my + w * 0.02), (d0, top + w * 0.03 * k), (d0 - f * w * 0.1, top), (d1 + f * w * 0.1, top + w * 0.02 * k), (d1, my), (d1, my + w * 0.1), (d0, my + w * 0.1)]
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


def phone(ctx, x, y, h, on=0.0, lying=False, col=None, buzz=0.0, t=0.0):
    """A phone standing on its lower edge at (x, y), h tall, or lying flat on a surface (lying=True, seen edge on
    with its glow above it). on 0..1 lights the screen and throws a glow; buzz 0..1 shakes it. Returns anchors:
    screen (a blank box; the edge when lying), glow (the middle of the light)."""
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
        return {'screen': (x - w * 0.45, y - h * 0.085, w * 0.9, h * 0.025), 'glow': (x, y - h * 0.5)}
    w = h * 0.5
    if on > 0.01:
        _glow(ctx, x, y - h / 2, h * 1.2, _tone('glow'), 0.45 * on)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h, w, h, w * 0.16), body, shadow=False)
    scr = (x - w * 0.42, y - h * 0.93, w * 0.84, h * 0.86)
    ctx.new_path(); C.rrect(ctx, *scr, w * 0.1); C.fill(ctx, lit)
    return {'screen': scr, 'glow': (x, y - h / 2)}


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
        C.rect(ctx, x - w * 0.46, y - h * 0.9, w * 0.92, h * 0.55, C.mixc(wood, s.ink, 0.12))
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


if __name__ == '__main__':
    import argparse, sys
    ap = argparse.ArgumentParser(description='furniture and everyday things in the film\'s look')
    ap.add_argument('--sheet', required=True, help='write a contact sheet of every prop')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    a = ap.parse_args()
    print(sheet(a.sheet, a.brand))
    sys.exit(0)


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
