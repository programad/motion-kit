"""Document as landscape: a page on a desk seen from straight above, big enough for the camera to travel over.

Its text is bars (a scene writes no words): a letterhead, a title, numbered clauses down a ruled margin, small print,
a signature line. The film writes its own words into `title`, `clause` (the one clause), `signature`, `note` (a
sticky pad on the desk) and on the stamp's mark: `with DOC.on_stamp(ctx) as box:` gives the mark's own tilted frame.
dial 0: daylight from a window, a tidy desk. Going up: a highlighter sweeps the one clause row by row, a bracket is
inked in the margin, the daylight goes and the lamp's pool closes on the clause; at 0.8 the rubber stamp lands
(`stamp_k(dial)` is 1 from the hit) and goes back to its pad. Depth: the desk, a blotter, a folder and loose sheets
under the page, the things on the desk, then the lamp, a plant and the stamp above it all in `front()`.
Anchors: page, title, clause, margin, fine_print, signature, stamp (boxes), stamp_rot, note (box), lamp, line_h.
Options: blank=('clause', 'title', 'stamp') or True (the film writes there: no stand-in bars), rows (3: the lines of
the film's clause, for the highlighter), last (0.62: how far its last row runs), signed (0..1 draws a signature),
stamp_col ('primary'), tool=False (no rubber stamp: the film's own hand stamps) with mark (0..1, the mark's ink).
"""
import math
from contextlib import contextmanager
from motionkit import core as C, look, amb
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {}
SHEET = {'insert': {'signed': 1.0}}         # the sheet shows the signature once
ROT = -0.12                                 # the stamp mark's tilt
HITS = (0.8,)                               # where something lands on purpose (the check lets it hit)
HIT = HITS[0]                               # the dial at which the stamp lands
SUN = (0.5, 0.86)                           # which way shadows fall: the light comes from the upper left


def _geo():
    """the page and the things around it for this screen shape (the scene's own geometry)"""
    W, H = C.W, C.H
    if landscape():
        ph = H * 0.9
        pw = ph / 1.32
        px, py = W * 0.47 - pw / 2, H * 0.05
        lh = ph * 0.0235
        rows = {'mark': 0.052, 'title': (0.112, 0.044), 'sub': 0.172, 'rule': 0.197, 'paras': ((0.222, 3), (0.315, 4)),
                'clause': (0.432, 0.108), 'after': ((0.566, 3),), 'list': (0.66, 3), 'fine': (0.748, 4, 0.0135),
                'sign': 0.905, 'dots': 0.957}
        things = {'pad': (W * 0.866, H * 0.56, 0.07), 'cup': (W * 0.872, H * 0.2), 'note': (W * 0.118, H * 0.5, -0.07),
                  'pen': (W * 0.79, H * 0.875, 2.52), 'lamp': ((W * 0.022, H * 0.04), (W * 0.135, H * 0.2)),
                  'plant': (-W * 0.012, H * 1.03), 'clips': ((W * 0.205, H * 0.36, 0.7), (W * 0.2, H * 0.71, -0.4)),
                  'mat': (px - pw * 0.2, H * 0.012, pw * 1.45, H * 0.976), 'sizes': (0.16, 0.3, 0.52, 0.6)}
        stamp_w = pw * 0.36
    else:
        pw = W * 0.86
        ph = pw * 1.42
        px, py = (W - pw) / 2, H * 0.148
        lh = ph * 0.0262
        rows = {'mark': 0.047, 'title': (0.1, 0.042), 'sub': 0.157, 'rule': 0.181, 'paras': ((0.205, 3), (0.306, 3)),
                'clause': (0.41, 0.126), 'after': ((0.563, 3),), 'list': (0.666, 2), 'fine': (0.742, 4, 0.0148),
                'sign': 0.905, 'dots': 0.958}
        things = {'pad': (W * 0.775, H * 0.93, 0.05), 'cup': (W * 0.81, H * 0.048), 'note': (W * 0.5, H * 0.056, -0.06),
                  'pen': (W * 0.38, H * 0.93, -0.75), 'lamp': ((W * 0.0, H * 0.0), (W * 0.15, H * 0.058)),
                  'plant': (-W * 0.03, H * 1.015), 'clips': ((W * 0.5, H * 0.975, 0.5),),
                  'mat': (W * 0.015, py - ph * 0.045, W * 0.97, ph * 1.09), 'sizes': (0.13, 0.24, 0.47, 0.5)}
        stamp_w = pw * 0.35
    tx, tw = px + pw * 0.15, pw * 0.76
    return {'page': (px, py, pw, ph), 'lh': lh, 'tx': tx, 'tw': tw, 'rows': rows, 'things': things,
            'mark': (px + pw * 0.705, py + ph * 0.88, stamp_w, stamp_w * 0.44)}


def layout():
    """anchors for this screen size"""
    G = _geo()
    px, py, pw, ph = G['page']
    tx, tw, R, T = G['tx'], G['tw'], G['rows'], G['things']
    Y = lambda f: py + ph * f
    mx, my, mw, mh = G['mark']
    nx, ny, _ = T['note']
    ns = pw * T['sizes'][1]
    return {'page': G['page'], 'line_h': G['lh'],
            'title': (tx, Y(R['title'][0]), tw * 0.72, ph * R['title'][1]),
            'clause': (tx, Y(R['clause'][0]), tw, ph * R['clause'][1]),
            'margin': (px + pw * 0.012, Y(R['clause'][0]), pw * 0.1, ph * R['clause'][1]),
            'fine_print': (tx, Y(R['fine'][0]), tw, ph * R['fine'][2] * R['fine'][1]),
            'signature': (tx + G['lh'] * 1.4, Y(R['sign']) - ph * 0.058, tw * 0.42, ph * 0.055),
            'stamp': (mx - mw * 0.36, my - mh * 0.27, mw * 0.72, mh * 0.54), 'stamp_rot': ROT,
            'note': (nx - ns * 0.4, ny - ns * 0.36, ns * 0.8, ns * 0.74), 'lamp': T['lamp'][1], '_': G}


def framings():
    """camera keys: wide (the desk), medium (the head of the page), close (the one clause; 9:16 its first words and the margin), insert (signature and stamp)"""
    A = layout()
    px, py, pw, ph = A['page']
    cx, cy, cw, ch = A['clause']
    tx, ty, tw, th = A['title']
    sx, sy, sw, sh = A['signature']
    land = landscape()
    mx, my, mw, mh = A['_']['mark']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.72 if land else 1.26, px + pw * 0.5, ty + ph * (0.13 if land else 0.15)),
            'close': fit(C.W / (cw * 1.14), cx + cw / 2, cy + ch / 2) if land else fit(1.8, px + C.W / 3.6, cy + ch / 2),
            'insert': fit(C.W / (pw * 0.92), px + pw * 0.52, sy + sh * 0.3) if land else fit(2.0, mx - mw * 0.1, my - mh * 0.3)}


def stamp_k(dial):
    """how much of the stamp's mark is on the page at this dial: 0 before the stamp lands, 1 from the hit"""
    return 1.0 if dial >= HIT else 0.0


@contextmanager
def on_stamp(ctx, A=None):
    """write on the stamp's mark: `with DOC.on_stamp(ctx) as box:` then draw in box (x, y, w, h), level; it is turned
    with the mark about its middle"""
    A = A or layout()
    x, y, w, h = A['stamp']
    ctx.save()
    ctx.translate(x + w / 2, y + h / 2); ctx.rotate(A['stamp_rot'])
    try:
        yield (-w / 2, -h / 2, w, h)
    finally:
        ctx.restore()


def _soft(ctx, path_fn, lift, blur, a=0.3):
    """the soft shadow a thing `lift` px above the desk lays on it: its shape in a few widening, fading passes"""
    n = 5
    ctx.save(); ctx.translate(SUN[0] * lift, SUN[1] * lift)
    ctx.new_path(); path_fn(); C.fill(ctx, C.alpha(look.S().ink, a * 0.5))
    for i in range(n):
        ctx.new_path(); path_fn()
        C.stroke(ctx, C.alpha(look.S().ink, a * 0.5 / n), blur * 2 * (i + 1) / n)
    ctx.restore()


def _veil(ctx, x, y, r0, r1, col, a):
    """the dark closing in around a pool of light: clear inside r0, the full veil from r1 out"""
    import cairo
    if a <= 0.004:
        return
    g = cairo.RadialGradient(x, y, r0, x, y, r1)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], 0.0)
    g.add_color_stop_rgba(0.55, col[0], col[1], col[2], a * 0.72)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], a)
    with C.bleed():
        ctx.save(); ctx.set_source(g)
        ctx.rectangle(-400, -400, C.W + 800, C.H + 800); ctx.fill()
        ctx.restore()


def _cut(pts, k):
    """the first share k of a line through pts, by length"""
    if k >= 1:
        return list(pts)
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    left = sum(seg) * max(k, 0.0)
    out = [pts[0]]
    for (a, b), ln in zip(zip(pts, pts[1:]), seg):
        if left >= ln:
            out.append(b); left -= ln
        else:
            f = left / max(ln, 1e-6)
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            break
    return out


def _words(ctx, x, y, w, lh, n, seed, col, th=0.42, last=None, first=0.0):
    """n lines of text as bars: words of different lengths set flush left, the last line running short"""
    r = C.rnd(seed)
    bh = lh * th
    ctx.new_path()
    for i in range(n):
        end = x + w * ((last if last is not None else r.uniform(0.35, 0.8)) if i == n - 1 else r.uniform(0.94, 1.0))
        xx = x + (first if i == 0 else 0.0)
        while True:
            ww = r.uniform(0.045, 0.15) * w
            if xx + ww > end:
                if end - xx > 0.03 * w:
                    C.rrect(ctx, xx, y + i * lh + (lh - bh) / 2, end - xx, bh, bh * 0.4)
                break
            C.rrect(ctx, xx, y + i * lh + (lh - bh) / 2, ww, bh, bh * 0.4)
            xx += ww + lh * 0.36
    C.fill(ctx, col)


def _sheet(ctx, x, y, w, h, col, lift=5.0, fold=0.0):
    """a sheet of paper lying flat: its soft shadow, then the sheet (fold > 0 turns its top right corner over)"""
    s = look.S()
    r = w * 0.006
    def path():
        if fold:
            C.poly(ctx, [(x, y), (x + w - fold, y), (x + w, y + fold), (x + w, y + h), (x, y + h)])
        else:
            C.rrect(ctx, x, y, w, h, r)
    _soft(ctx, path, lift, lift * 1.8, 0.34)
    look.block(ctx, path, col, shadow=False)
    if fold:
        look.block(ctx, lambda: C.poly(ctx, [(x + w - fold, y), (x + w, y + fold), (x + w - fold, y + fold)]),
                   C.mixc(s.col(col), s.ink, 0.1), shadow=False)


def _clip_wire(ctx, x, y, ln, rot, col):
    """a paper clip lying at (x, y), ln long: two loops of wire"""
    w = ln * 0.3
    with C.at(ctx, x, y, rot=rot):
        for q, (a, b) in enumerate(((1.0, 1.0), (0.72, 0.62))):
            ctx.new_path()
            C.rrect(ctx, -w * b / 2, -ln * a / 2 + (ln * 0.1 if q else 0), w * b, ln * a - (ln * 0.1 if q else 0), w * b / 2)
            C.stroke(ctx, col, ln * 0.05)


def _pen(ctx, x, y, ln, rot):
    """a pen lying on the desk, its middle at (x, y), its tip toward +x before the turn"""
    s = look.S()
    th = ln * 0.062
    body = C.mixc(s.primary, s.ink, 0.42)
    metal = tone('metal')
    with C.at(ctx, x, y, rot=rot):
        _soft(ctx, lambda: C.rrect(ctx, -ln / 2, -th / 2, ln * 0.96, th, th / 2), 7, 9, 0.3)
        look.block(ctx, lambda: C.poly(ctx, [(ln * 0.36, -th / 2), (ln * 0.47, -th * 0.16), (ln * 0.5, 0), (ln * 0.47, th * 0.16), (ln * 0.36, th / 2)]),
                   metal, shadow=False)
        C.poly(ctx, [(ln * 0.47, -th * 0.16), (ln * 0.5, 0), (ln * 0.47, th * 0.16)]); C.fill(ctx, s.ink)
        look.block(ctx, lambda: C.rrect(ctx, -ln / 2, -th / 2, ln * 0.87, th, th / 2), body, shadow=False)
        C.rect(ctx, -ln * 0.5 + th * 0.3, -th * 0.36, ln * 0.84, th * 0.2, C.alpha(s.paper, 0.2), th * 0.1)      # the light along it
        C.rect(ctx, -ln * 0.06, -th / 2, ln * 0.035, th, metal)                                                  # the cap's ring
        C.rect(ctx, -ln * 0.44, -th * 0.74, ln * 0.33, th * 0.24, metal, th * 0.12)                              # the clip
        C.circle(ctx, -ln * 0.44 + th * 0.12, -th * 0.62, th * 0.16, metal)


def _cup(ctx, x, y, r, t):
    """a mug of coffee from above: handle, rim, the coffee with a slow glint and two wisps of steam"""
    s = look.S()
    body = s.paper
    _soft(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), 12, 16, 0.32)
    with C.at(ctx, x, y, rot=0.6):
        look.block(ctx, lambda: C.rrect(ctx, r * 0.8, -r * 0.2, r * 0.56, r * 0.4, r * 0.16), body, shadow=False)
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), body, shadow=False)
    C.circle(ctx, x, y, r * 0.86, C.mixc(body, s.ink, 0.14))
    coffee = C.mixc(tone('wood'), s.ink, 0.62)
    C.circle(ctx, x, y, r * 0.8, coffee)
    C.circle(ctx, x, y, r * 0.8, C.alpha(C.mixc(tone('wood'), s.paper, 0.3), 0.25))
    C.circle(ctx, x + r * 0.03, y + r * 0.04, r * 0.7, coffee)
    a0 = -2.3 + 0.25 * math.sin(t * 0.5)
    ctx.new_path(); ctx.arc(x, y, r * 0.56, a0, a0 + 0.9)
    C.stroke(ctx, C.alpha(s.paper, 0.2), r * 0.07)
    for k in range(2):
        ph_ = (t * 0.22 + k * 0.5) % 1
        a = 0.3 * math.sin(math.pi * ph_)
        sx, sy = x + (k - 0.5) * r * 0.5 - ph_ * r * 0.5, y - ph_ * r * 0.9
        C.line(ctx, [(sx + r * 0.12 * math.sin(t * 0.9 + k * 2 + j * 0.9), sy - j * r * 0.16) for j in range(5)],
               C.alpha(s.paper, a), r * 0.07)


def _note(ctx, x, y, sz, rot):
    """a pad of sticky notes, its middle at (x, y): the top one blank, a corner lifting"""
    s = look.S()
    col = C.mixc(s.accent, s.paper, 0.3)
    with C.at(ctx, x, y, rot=rot):
        _soft(ctx, lambda: C.rrect(ctx, -sz / 2, -sz / 2, sz, sz, sz * 0.02), 7, 10, 0.3)
        look.block(ctx, lambda: C.rrect(ctx, -sz / 2 + sz * 0.02, -sz / 2 + sz * 0.025, sz, sz, sz * 0.02), C.mixc(col, s.ink, 0.16), shadow=False)
        look.block(ctx, lambda: C.poly(ctx, [(-sz / 2, -sz / 2), (sz / 2, -sz / 2), (sz / 2, sz * 0.36), (sz * 0.36, sz / 2), (-sz / 2, sz / 2)]),
                   col, shadow=False)
        C.rect(ctx, -sz / 2, -sz / 2, sz, sz * 0.13, C.alpha(s.ink, 0.05))
        C.poly(ctx, [(sz / 2, sz * 0.36), (sz * 0.36, sz / 2), (sz * 0.34, sz * 0.34)]); C.fill(ctx, C.mixc(col, s.paper, 0.45))


def _pad(ctx, x, y, w, rot, ink):
    """an open ink pad from above, its middle at (x, y): a tin with the inked felt in it"""
    s = look.S()
    h = w * 0.58
    tin = C.mixc(s.ink, tone('metal'), 0.3)
    with C.at(ctx, x, y, rot=rot):
        _soft(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, w * 0.05), 8, 11, 0.32)
        look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, w * 0.05), tin, shadow=False)
        C.rect(ctx, -w * 0.45, -h * 0.41, w * 0.9, h * 0.82, C.mixc(ink, s.ink, 0.38), w * 0.03)
        C.rect(ctx, -w * 0.43, -h * 0.38, w * 0.86, h * 0.76, C.mixc(ink, s.ink, 0.22), w * 0.025)
        ctx.new_path(); C.rrect(ctx, -w * 0.47, -h * 0.44, w * 0.94, h * 0.88, w * 0.04)
        C.stroke(ctx, C.alpha(s.paper, 0.14), w * 0.008)


def _tool_pose(d, G):
    """where the rubber stamp is at this dial: (x, y, turn, height 0..1). It rests on the pad, is carried over the
    mark, comes down on it at HIT, lifts and goes back"""
    px_, py_, prot = G['things']['pad']
    mx, my, mw, mh = G['mark']
    go = C.inout(C.lin(d, HIT - 0.22, HIT - 0.03))
    home = C.inout(C.lin(d, HIT + 0.06, 1.0))
    k = go - home
    up = C.smooth(C.lin(d, HIT - 0.24, HIT - 0.16)) * (1 - C.in_cubic(C.lin(d, HIT - 0.035, HIT)))
    up += 0.3 * math.sin(math.pi * C.lin(d, HIT - 0.1, HIT - 0.02)) * (1 - C.lin(d, HIT - 0.035, HIT))      # it rises a little more before it comes down
    up += C.smooth(C.lin(d, HIT + 0.035, HIT + 0.09)) * (1 - C.smooth(C.lin(d, 0.94, 1.0)))
    bend = math.sin(math.pi * k) * mw * (0.22 if go < 1 else -0.16)
    dx, dy = mx - px_, my - py_
    ln = math.hypot(dx, dy) or 1.0
    x = C.mix(px_, mx, k) + dy / ln * bend
    y = C.mix(py_, my, k) - dx / ln * bend
    return x, y, C.mix(prot + 0.1, ROT, k), up


def _tool(ctx, x, y, w, h, rot, up):
    """the rubber stamp from above, `up` (0..1) above the desk: a wooden block with a round handle and its shadow"""
    s = look.S()
    wood = C.mixc(tone('wood'), s.paper, 0.12)
    sc = 1.0 + 0.2 * up
    bw, bh = w * 1.05, h * 1.12
    body = lambda: C.rrect(ctx, -bw / 2, -bh / 2, bw, bh, h * 0.14)
    with C.at(ctx, x, y, rot=rot):
        _soft(ctx, body, 5 + 62 * up, 7 + 26 * up, 0.34 - 0.14 * up)
    with C.at(ctx, x, y, rot=rot, scale=sc):
        look.block(ctx, body, C.mixc(wood, s.ink, 0.22), shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, -bw * 0.46, -bh * 0.42, bw * 0.92, bh * 0.84, h * 0.1), wood, shadow=False)
        _soft(ctx, lambda: ctx.arc(0, 0, h * 0.36, 0, C.TAU), 9, 9, 0.3)
        look.block(ctx, lambda: ctx.arc(0, 0, h * 0.36, 0, C.TAU), C.mixc(wood, s.ink, 0.3), shadow=False)
        look.block(ctx, lambda: ctx.arc(-h * 0.02, -h * 0.03, h * 0.28, 0, C.TAU), C.mixc(wood, s.ink, 0.08), shadow=False)
        ctx.new_path(); ctx.arc(-h * 0.02, -h * 0.03, h * 0.19, math.pi * 1.05, math.pi * 1.55)
        C.stroke(ctx, C.alpha(s.paper, 0.35), h * 0.045)


def _mark(ctx, G, ink, word, k):
    """the stamp's mark on the page: a double-ruled plate with a star at each end, its ink a little worn"""
    s = look.S()
    mx, my, mw, mh = G['mark']
    if k <= 0.004:
        return
    def draw():
        with C.at(ctx, mx, my, rot=ROT, scale=1.0 + 0.05 * (1 - k)):
            ctx.new_path(); C.rrect(ctx, -mw / 2, -mh / 2, mw, mh, mh * 0.16); C.stroke(ctx, ink, mh * 0.085)
            ctx.new_path(); C.rrect(ctx, -mw / 2 + mh * 0.14, -mh / 2 + mh * 0.14, mw - mh * 0.28, mh - mh * 0.28, mh * 0.08)
            C.stroke(ctx, ink, mh * 0.03)
            for q in (-1, 1):
                ctx.new_path(); C.star_path(ctx, q * mw * 0.4, 0, mh * 0.095, mh * 0.04); C.fill(ctx, ink)
            if word:
                C.rect(ctx, -mw * 0.3, -mh * 0.13, mw * 0.6, mh * 0.26, ink, mh * 0.05)
            r = C.rnd(77)                                               # worn rubber: specks and scratches where no ink took
            for _ in range(46):
                C.circle(ctx, r.uniform(-0.52, 0.52) * mw, r.uniform(-0.55, 0.55) * mh, r.uniform(0.006, 0.018) * mh, s.paper)
            for _ in range(7):
                x_, y_, a_ = r.uniform(-0.5, 0.5) * mw, r.uniform(-0.5, 0.5) * mh, r.uniform(-0.5, 0.2)
                ln = r.uniform(0.05, 0.14) * mw
                C.line(ctx, [(x_, y_), (x_ + ln * math.cos(a_), y_ + ln * math.sin(a_))], C.alpha(s.paper, 0.85), mh * 0.012)
    C.group(ctx, draw, 0.9 * k)


def _is_blank(o, name):
    """did the film ask to leave this part of the page empty?"""
    b = o.get('blank', ())
    return b is True or name in (b or ())


def _contents(ctx, t, d, G, o):
    """everything printed and written on the page: letterhead, title, clauses, the one clause, small print, signature"""
    s = look.S()
    px, py, pw, ph = G['page']
    tx, tw, lh, R = G['tx'], G['tw'], G['lh'], G['rows']
    Y = lambda f: py + ph * f
    body = C.mixc(s.paper, s.ink, 0.5)
    faint = C.mixc(s.paper, s.ink, 0.3)
    # the ruled margin and two punched holes
    C.rect(ctx, px + pw * 0.118, py, pw * 0.0035, ph, C.alpha(s.primary, 0.32))
    for f in (0.3, 0.72):
        C.circle(ctx, px + pw * 0.05, Y(f), pw * 0.013, C.mixc(s.paper, s.ink, 0.34))
        C.circle(ctx, px + pw * 0.052, Y(f) + pw * 0.003, pw * 0.0105, C.mixc(s.paper, s.ink, 0.2))
    # letterhead: a mark of two discs, a name, an address set right
    my = Y(R['mark'])
    C.circle(ctx, tx + lh * 0.9, my + lh * 0.9, lh * 0.9, s.primary)
    C.circle(ctx, tx + lh * 1.75, my + lh * 0.9, lh * 0.62, C.alpha(s.accent, 0.92))
    C.rect(ctx, tx + lh * 2.9, my + lh * 0.3, tw * 0.2, lh * 0.5, C.mixc(s.paper, s.ink, 0.72), lh * 0.2)
    C.rect(ctx, tx + lh * 2.9, my + lh * 1.1, tw * 0.13, lh * 0.3, faint, lh * 0.15)
    for i, f in enumerate((0.17, 0.12, 0.15)):
        C.rect(ctx, tx + tw * (1 - f), my + lh * (0.2 + i * 0.6), tw * f, lh * 0.26, faint, lh * 0.12)
    # title, a line under it, a rule
    ty, th = Y(R['title'][0]), ph * R['title'][1]
    if not _is_blank(o, 'title'):
        C.rect(ctx, tx, ty + th * 0.2, tw * 0.56, th * 0.6, C.mixc(s.paper, s.ink, 0.88), th * 0.16)
    C.rect(ctx, tx, Y(R['sub']), tw * 0.38, lh * 0.36, body, lh * 0.16)
    C.rect(ctx, tx, Y(R['rule']), tw, ph * 0.0018, C.alpha(s.ink, 0.3))
    # the clauses: a number in the margin, lines of words
    n = 0
    def number(y, hot=False):
        C.rect(ctx, tx - lh * 1.5, y + lh * 0.2, lh * 0.62, lh * 0.62, s.primary if hot else faint, lh * 0.14)
    for y, lines in R['paras']:
        number(Y(y)); _words(ctx, tx, Y(y), tw, lh, lines, 11 + n, body); n += 1
    # the one clause: the highlighter's rows under it, its stand-in words, the bracket inked in the margin
    cy, ch = Y(R['clause'][0]), ph * R['clause'][1]
    rows = max(1, int(o.get('rows', 3)))
    last = o.get('last', 0.62)
    rh = ch / rows
    hl = C.lin(d, 0.08, 0.5)
    r = C.rnd(5)
    for i in range(rows):
        k = C.inout(C.lin(hl, i / rows, (i + 1) / rows))
        x0, tilt = tx - lh * r.uniform(0.25, 0.5), r.uniform(-0.004, 0.004)
        full = (tw * (last if i == rows - 1 and rows > 1 else 1.0)) + lh * r.uniform(0.5, 0.9)
        if k > 0.002:
            bh, ww, sl = rh * 0.8, full * k, rh * 0.16
            with C.at(ctx, x0, cy + rh * (i + 0.5), rot=tilt):
                C.poly(ctx, [(sl, -bh / 2), (ww + sl, -bh / 2), (ww, bh / 2), (0, bh / 2)])
                C.fill(ctx, C.alpha(s.accent, 0.62))
    number(cy + (rh - lh) / 2, hot=True)
    if not _is_blank(o, 'clause'):
        strong = C.mixc(s.paper, s.ink, 0.86)
        for i in range(rows):
            _words(ctx, tx, cy + rh * i + (rh - lh) / 2, tw, lh, 1, 40 + i, strong, th=0.5, last=last if i == rows - 1 and rows > 1 else 1.0)
    bk = C.smooth(C.lin(d, 0.34, 0.5))
    if bk > 0.002:
        bx = px + pw * 0.092
        pts = [(bx + lh * 0.55, cy - lh * 0.15), (bx + lh * 0.05, cy + lh * 0.2), (bx - lh * 0.05, cy + ch * 0.5),
               (bx + lh * 0.08, cy + ch - lh * 0.2), (bx + lh * 0.55, cy + ch + lh * 0.15)]
        C.line(ctx, _cut(pts, bk), tone('alarm'), lh * 0.17)
        sk = C.out_back(C.lin(d, 0.47, 0.54))
        if sk > 0.002:                                                  # an asterisk beside it
            ax, ay = px + pw * 0.045, cy + ch * 0.5
            for a in (0.0, math.pi / 3, 2 * math.pi / 3):
                dx, dy = math.cos(a + 0.2) * lh * 0.5 * sk, math.sin(a + 0.2) * lh * 0.5 * sk
                C.line(ctx, [(ax - dx, ay - dy), (ax + dx, ay + dy)], tone('alarm'), lh * 0.15)
    for y, lines in R['after']:
        number(Y(y)); _words(ctx, tx, Y(y), tw, lh, lines, 21 + n, body); n += 1
    ly, items = R['list']
    number(Y(ly))
    _words(ctx, tx, Y(ly), tw, lh, 1, 31, body, last=0.7)
    for i in range(1, items):
        C.circle(ctx, tx + lh * 0.9, Y(ly) + lh * (i + 0.5), lh * 0.16, body)
        _words(ctx, tx + lh * 1.7, Y(ly) + lh * i, tw - lh * 1.7, lh, 1, 32 + i, body, last=0.45 + 0.3 * ((i * 7) % 3) / 2)
    fy, flines, fp = R['fine']
    _words(ctx, tx, Y(fy), tw, ph * fp, flines, 51, faint, th=0.34, last=0.55)
    # the signature line with its cross, a date line, the page's number
    sy = Y(R['sign'])
    C.line(ctx, [(tx, sy - lh * 0.95), (tx + lh * 0.7, sy - lh * 0.25)], s.ink, lh * 0.11)
    C.line(ctx, [(tx + lh * 0.7, sy - lh * 0.95), (tx, sy - lh * 0.25)], s.ink, lh * 0.11)
    C.rect(ctx, tx + lh * 1.2, sy, tw * 0.44, ph * 0.0022, C.mixc(s.paper, s.ink, 0.75))
    C.rect(ctx, tx + lh * 1.2, sy + lh * 0.5, tw * 0.2, lh * 0.28, faint, lh * 0.12)
    C.rect(ctx, tx + tw * 0.62, sy, tw * 0.38, ph * 0.0022, C.mixc(s.paper, s.ink, 0.75))
    C.rect(ctx, tx + tw * 0.62, sy + lh * 0.5, tw * 0.12, lh * 0.28, faint, lh * 0.12)
    sg = C.clamp(o.get('signed', 0.0))
    if sg > 0.002:                                                      # a signature: one line of loops, drawn on
        x0, w_ = tx + lh * 1.9, tw * 0.34
        pts = []
        for i in range(81):
            u = i / 80
            env = math.sin(math.pi * min(1.0, u * 1.25)) ** 0.6
            pts.append((x0 + w_ * (u + 0.035 * math.sin(u * 30)), sy - lh * 0.55 - lh * (0.85 * env * math.sin(u * 23 + 0.6) * (1 - 0.6 * u) + 0.5 * u * u)))
        C.line(ctx, _cut(pts, sg), C.mixc(s.primary, s.ink, 0.55), lh * 0.12)
    for i in range(3):
        C.circle(ctx, px + pw * 0.5 + (i - 1) * lh * 0.7, Y(R['dots']), lh * 0.13, faint)


def back(ctx, t, dial=0.0, **o):
    """the desk, the blotter, the things lying on it, the folder and sheets, the page with all its contents"""
    W, H = C.W, C.H
    s = look.S()
    G = _geo()
    d = C.clamp(dial)
    px, py, pw, ph = G['page']
    T = G['things']
    ink = s.col(o.get('stamp_col', 'primary'))
    wood = C.mixc(tone('wood'), s.paper, 0.14)
    with C.bleed():                                                     # the desk: boards with a little grain
        C.rect(ctx, -400, -400, W + 800, H + 800, wood)
        r = C.rnd(2)
        bd = max(W, H) * 0.19
        for i in range(-3, int(H / bd) + 4):
            C.rect(ctx, -400, i * bd, W + 800, bd, C.alpha(s.ink if i % 2 else s.paper, 0.035 + 0.02 * r.random()))
            C.rect(ctx, -400, i * bd - 2, W + 800, 4, C.alpha(s.ink, 0.16))
            for _ in range(5):
                gx, gw = r.uniform(-300, W), r.uniform(0.15, 0.5) * W
                C.rect(ctx, gx, i * bd + r.uniform(0.12, 0.88) * bd, gw, 3, C.alpha(s.ink, 0.06), 1.5)
    # the blotter under the papers
    mx, my, mw, mh = T['mat']
    mat = C.mixc(C.mixc(s.primary, s.ink, 0.62), tone('wood'), 0.22)
    with C.bleed():
        _soft(ctx, lambda: C.rrect(ctx, mx, my, mw, mh, pw * 0.03), 5, 9, 0.3)
        look.block(ctx, lambda: C.rrect(ctx, mx, my, mw, mh, pw * 0.03), mat, shadow=False)
        ctx.new_path(); C.rrect(ctx, mx + pw * 0.022, my + pw * 0.022, mw - pw * 0.044, mh - pw * 0.044, pw * 0.018)
        ctx.set_dash([pw * 0.012, pw * 0.01]); C.stroke(ctx, C.alpha(s.paper, 0.16), pw * 0.004, cap_round=False); ctx.set_dash([])
    # the things on the desk
    with C.bleed():
        _note(ctx, T['note'][0], T['note'][1], pw * T['sizes'][1], T['note'][2])
        for cx_, cy_, rot in T['clips']:
            _soft(ctx, lambda: (C.rrect(ctx, cx_ - pw * 0.02, cy_ - pw * 0.02, pw * 0.04, pw * 0.04, pw * 0.02)), 3, 6, 0.12)
            _clip_wire(ctx, cx_, cy_, pw * 0.1, rot, tone('metal'))
        _pad(ctx, T['pad'][0], T['pad'][1], pw * T['sizes'][2], T['pad'][2], ink)
        _cup(ctx, T['cup'][0], T['cup'][1], pw * 0.17, t)
    # a folder, two loose sheets, then the page
    kraft = C.mixc(C.mixc(tone('wood'), s.accent, 0.3), s.paper, 0.42)
    cx, cy = px + pw / 2, py + ph / 2
    with C.bleed():
        with C.at(ctx, cx + pw * 0.035, cy + ph * 0.004, rot=0.028):
            _soft(ctx, lambda: C.rrect(ctx, -pw * 0.54, -ph * 0.515, pw * 1.08, ph * 1.03, pw * 0.012), 5, 9, 0.34)
            look.block(ctx, lambda: (C.rrect(ctx, -pw * 0.54, -ph * 0.515, pw * 1.08, ph * 1.03, pw * 0.012),
                                     C.rrect(ctx, pw * 0.54 - pw * 0.02, -ph * 0.4, pw * 0.06, ph * 0.2, pw * 0.014)), kraft, shadow=False)
            C.rect(ctx, pw * 0.552, -ph * 0.37, pw * 0.03, ph * 0.14, C.alpha(s.paper, 0.7), pw * 0.006)        # its blank tab label
        with C.at(ctx, cx + pw * 0.03, cy - ph * 0.008, rot=0.05):
            _sheet(ctx, -pw / 2, -ph / 2, pw, ph, C.mixc(s.paper, s.muted, 0.16), 4)
            for i in range(9):
                _words(ctx, -pw * 0.36, -ph * 0.42 + i * ph * 0.1, pw * 0.8, G['lh'], 2, 70 + i, C.mixc(s.paper, s.ink, 0.3))
        with C.at(ctx, cx - pw * 0.026, cy + ph * 0.012, rot=-0.036):
            _sheet(ctx, -pw / 2, -ph / 2, pw, ph, C.mixc(s.paper, s.muted, 0.08), 4)
            for i in range(9):
                _words(ctx, -pw * 0.46, -ph * 0.4 + i * ph * 0.1, pw * 0.8, G['lh'], 2, 90 + i, C.mixc(s.paper, s.ink, 0.3))
    _sheet(ctx, px, py, pw, ph, 'paper', 6, fold=pw * 0.055)
    with C.clip(ctx, lambda: ctx.rectangle(px, py, pw, ph)):
        ctx.set_source(C.lgrad(px, py, px + pw, py + ph, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.06))]))
        ctx.rectangle(px, py, pw, ph); ctx.fill()
    _contents(ctx, t, d, G, o)
    mark = o.get('mark', stamp_k(d)) if not o.get('tool', True) else stamp_k(d)
    _mark(ctx, G, ink, not _is_blank(o, 'stamp'), mark)
    # the clip that holds the stack, the pen beside the signature
    _soft(ctx, lambda: C.rrect(ctx, px + pw * 0.205, py - pw * 0.03, pw * 0.035, pw * 0.11, pw * 0.017), 2, 4, 0.14)
    _clip_wire(ctx, px + pw * 0.222, py + pw * 0.022, pw * 0.11, 0.04, tone('metal'))
    with C.bleed():
        _pen(ctx, T['pen'][0], T['pen'][1], pw * T['sizes'][3], T['pen'][2])
    # daylight: the window's light lies across the desk in a slanted band, a tree's shadow moving in it
    day = 1 - C.smooth(C.lin(d, 0.05, 0.6))
    if day > 0.004:
        a = (0.15 + 0.03 * math.sin(t * 0.9)) * day
        lean = 0.5                                                          # the band leans: dx for each dy
        nx, ny = 1 / math.hypot(1, lean), -lean / math.hypot(1, lean)       # across the band, toward the right
        soft = min(W, H) * 0.05
        xl, xr = (-W * 0.07, W * 0.71) if landscape() else (-W * 0.5, W * 0.72)
        with C.bleed():
            for x_, q in ((xl, -1), (xr, 1)):                               # the wall's shade on both sides of it
                ctx.set_source(C.lgrad(x_, 0, x_ + q * nx * soft, q * ny * soft, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, a))]))
                ctx.rectangle(-400, -400, W + 800, H + 800); ctx.fill()
            # a branch outside the window: its shadow lies across the top of the desk and stirs
            bx_, by_ = (W * 0.8, -H * 0.04) if landscape() else (W * 1.02, H * 0.1)
            sway = 0.035 * math.sin(t * 0.7) + 0.02 * math.sin(t * 1.3 + 1)
            with C.at(ctx, bx_, by_, rot=(2.2 if landscape() else 2.75) + sway):
                ln = min(W, H) * 0.4
                C.line(ctx, [(0, 0), (ln * 0.5, -ln * 0.03), (ln, ln * 0.04)], C.alpha(s.ink, a * 0.55), ln * 0.012)
                for i in range(9):
                    u = 0.12 + i * 0.1
                    side = -1 if i % 2 else 1
                    la = side * (0.75 + 0.12 * math.sin(i * 2.3)) + 0.1 * math.sin(t * 1.1 + i * 1.7)
                    with C.at(ctx, ln * u, ln * (0.04 * u * u - 0.03 * math.sin(u * 3)), rot=la):
                        ll, lw_ = ln * (0.2 - 0.06 * u), ln * 0.035
                        ctx.new_path(); ctx.move_to(0, 0); ctx.curve_to(ll * 0.3, -lw_, ll * 0.7, -lw_, ll, 0)
                        ctx.curve_to(ll * 0.7, lw_, ll * 0.3, lw_, 0, 0); ctx.close_path()
                        C.fill(ctx, C.alpha(s.ink, a * 0.55))


def _leaf(ctx, ln, wd, col, rib):
    """one long leaf growing along +x from the origin, with its midrib"""
    look.block(ctx, lambda: (ctx.move_to(0, 0), ctx.curve_to(ln * 0.3, -wd, ln * 0.75, -wd * 0.8, ln, 0),
                             ctx.curve_to(ln * 0.75, wd * 0.8, ln * 0.3, wd, 0, 0), ctx.close_path()), col, shadow=False)
    C.line(ctx, [(ln * 0.04, 0), (ln * 0.9, 0)], rib, max(2.0, wd * 0.07))


def front(ctx, t, dial=0.0, **o):
    """what is above the page: the rubber stamp in the air, the plant's leaves, the lamp, then the dark closing in"""
    W, H = C.W, C.H
    s = look.S()
    G = _geo()
    d = C.clamp(dial)
    px, py, pw, ph = G['page']
    T = G['things']
    A = layout()
    mx, my, mw, mh = G['mark']
    if o.get('tool', True):
        x, y, rot, up = _tool_pose(d, G)
        with C.bleed():
            _tool(ctx, x, y, mw, mh, rot, up)
    # the plant: long leaves reaching in from the corner, stirring
    lx, ly = T['plant']
    green = C.mixc(tone('plant'), s.ink, 0.18)
    leaves = ((-1.45, 0.36, 0.062, 0.1), (-1.12, 0.48, 0.075, 0.0), (-0.76, 0.44, 0.07, 0.16), (-0.4, 0.4, 0.062, 0.05),
              (-0.08, 0.32, 0.055, 0.2))
    with C.bleed():
        for lift in (26, 0):                                            # their shadows on the desk first, then the leaves
            for i, (ang, ln, wd, sh) in enumerate(leaves):
                a = ang + 0.035 * math.sin(t * 0.6 + i * 1.7) + 0.02 * math.sin(t * 1.1 + i)
                with C.at(ctx, lx + SUN[0] * lift, ly + SUN[1] * lift, rot=a):
                    if lift:
                        ctx.new_path(); ctx.move_to(0, 0); ctx.curve_to(pw * ln * 0.3, -pw * wd, pw * ln * 0.75, -pw * wd * 0.8, pw * ln, 0)
                        ctx.curve_to(pw * ln * 0.75, pw * wd * 0.8, pw * ln * 0.3, pw * wd, 0, 0); ctx.close_path()
                        C.fill(ctx, C.alpha(s.ink, 0.14))
                    else:
                        _leaf(ctx, pw * ln, pw * wd, C.mixc(green, s.ink, sh), C.alpha(s.paper, 0.22))
    # the daylight goes and the lamp's pool closes on the clause and the stamp
    cx_, cy_, cw_, ch_ = A['clause']
    fx, fy = C.mix(cx_ + cw_ / 2, mx, 0.4), C.mix(cy_ + ch_ / 2, my, 0.45)
    v = C.smooth(C.clamp(d * 1.15))
    lit = C.smooth(C.lin(d, 0.15, 0.7))
    breathe = 1 + 0.02 * math.sin(t * 1.3)
    r0 = C.mix(max(W, H) * 0.9, ph * 0.3, v) * breathe
    _veil(ctx, fx, fy, r0, r0 + C.mix(max(W, H), ph * 0.62, v), C.shade(tone('night'), -0.45), 0.74 * v)
    warm = C.mixc(s.accent, s.paper, 0.55)
    with C.bleed():
        glow(ctx, fx, fy, ph * 0.6, warm, 0.1 * v * breathe)
    (lx_, ly_) = T['lamp'][1]                                           # dust in the lamp's light
    if lit > 0.01:
        amb.specks(ctx, t, n=26, seed=3, col=C.alpha(warm, lit), box=(min(lx_, fx) - pw * 0.1, min(ly_, fy) - ph * 0.1, abs(fx - lx_) + pw * 0.5, abs(fy - ly_) + ph * 0.3),
                   size=(1.2, 3.2), speed=(5, 14), alpha=(0.15, 0.5))
    with C.bleed():
        _lamp(ctx, T['lamp'][0], T['lamp'][1], (fx, fy), pw * T['sizes'][0], lit, warm)


def _lamp(ctx, base, head, aim, hr, lit, warm):
    """a desk lamp from above: a foot, a jointed arm and a cone shade turned toward `aim`, its light when lit (0..1)"""
    s = look.S()
    (bx, by), (hx, hy) = base, head
    ang = math.atan2(aim[1] - hy, aim[0] - hx)
    ca, sa = math.cos(ang), math.sin(ang)
    metal = C.mixc(s.ink, tone('metal'), 0.3)
    shade = C.mixc(C.mixc(s.primary, s.ink, 0.55), tone('metal'), 0.12)
    cone = [(-hr * 0.62, -hr * 0.3), (hr * 0.5, -hr * 0.78), (hr * 0.5, hr * 0.78), (-hr * 0.62, hr * 0.3)]
    if lit > 0.01:                                                      # its beam toward the page
        dist = math.hypot(aim[0] - hx, aim[1] - hy)
        ctx.set_source(C.lgrad(hx, hy, hx + ca * dist * 0.8, hy + sa * dist * 0.8, [(0, C.alpha(warm, 0.26 * lit)), (0.85, C.alpha(warm, 0.0))]))
        C.poly(ctx, [(hx + ca * hr * 0.5 + sa * hr * 0.7, hy + sa * hr * 0.5 - ca * hr * 0.7), (hx + ca * hr * 0.5 - sa * hr * 0.7, hy + sa * hr * 0.5 + ca * hr * 0.7),
                     (hx + ca * dist * 0.8 - sa * hr * 3.2, hy + sa * dist * 0.8 + ca * hr * 3.2), (hx + ca * dist * 0.8 + sa * hr * 3.2, hy + sa * dist * 0.8 - ca * hr * 3.2)])
        ctx.fill()
    ctx.save(); ctx.translate(SUN[0] * 40, SUN[1] * 40)                 # the shadow of the whole lamp, far below it
    with C.at(ctx, hx, hy, rot=ang):
        for i in range(4):
            ctx.new_path(); C.poly(ctx, cone); C.stroke(ctx, C.alpha(s.ink, 0.045 * (1 - 0.6 * lit)), hr * 0.12 * (i + 1))
        ctx.new_path(); C.poly(ctx, cone); C.fill(ctx, C.alpha(s.ink, 0.16 * (1 - 0.6 * lit)))
    ctx.restore()
    look.block(ctx, lambda: ctx.arc(bx, by, hr * 0.8, 0, C.TAU), metal, shadow=False)
    C.circle(ctx, bx - hr * 0.06, by - hr * 0.08, hr * 0.6, C.mixc(metal, s.paper, 0.08))
    ex, ey = C.mix(bx, hx, 0.42) + (hy - by) * 0.22, C.mix(by, hy, 0.42) - (hx - bx) * 0.22      # the elbow
    jx, jy = hx - ca * hr * 0.6, hy - sa * hr * 0.6                                             # where the arm meets the shade
    for lw_, col in ((hr * 0.17, C.mixc(metal, s.ink, 0.35)), (hr * 0.09, C.mixc(metal, s.paper, 0.14))):
        C.line(ctx, [(bx, by), (ex, ey), (jx, jy)], col, lw_)
    C.circle(ctx, ex, ey, hr * 0.12, C.mixc(metal, s.paper, 0.25))
    C.circle(ctx, bx, by, hr * 0.14, C.mixc(metal, s.paper, 0.25))
    with C.at(ctx, hx, hy, rot=ang):
        look.block(ctx, lambda: C.poly(ctx, cone), shade, shadow=False)
        C.poly(ctx, [(-hr * 0.62, -hr * 0.3), (hr * 0.5, -hr * 0.78), (hr * 0.5, -hr * 0.3), (-hr * 0.62, -hr * 0.1)])
        C.fill(ctx, C.alpha(s.paper, 0.1))                              # the light along its top side
        look.block(ctx, lambda: C.oval(ctx, hr * 0.5, 0, hr * 0.17, hr * 0.78), C.mixc(C.mixc(shade, s.ink, 0.3), warm, lit), shadow=False)
        look.block(ctx, lambda: ctx.arc(-hr * 0.62, 0, hr * 0.2, 0, C.TAU), metal, shadow=False)
        if lit > 0.01:
            glow(ctx, hr * 0.6, 0, hr * 1.5, warm, 0.5 * lit)
