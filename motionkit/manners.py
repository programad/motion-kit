"""Drawing manners: other ways to draw the same shapes. A brand picks one with "manner" in brand.json, and every
card, prop, scene and character that draws with look.* changes with it. No film or scene is rewritten.

    "manner": "marker"                       # in brand.json
    "manner_opts": {"gap": 12, "line": 5}    # optional numbers, listed in each manner's docstring below

    marker     a whiteboard or chalkboard: a wobbling outline, the colour scribbled in as hatching
    crayon     the same hand without the dark outline: dense waxy hatching, the edge in the fill's own colour
    hud        a future interface: a thin bright line, a faint tint inside, corner brackets on boxes
    blueprint  a technical drawing: every line in one colour, dark things cross-hatched
    terminal   a text screen: a line box in the fill's colour, a double rule on boxes, a block cursor after titles
    cutout     cut paper: each shape lifts off the sheet with a soft shadow (a style built around its shadow)
    wash       watercolour: a wash that pools darker at its edge and bleeds a little past the line
    glass      frosted panels: see-through fills, a light rim, a sheen from above, on a backdrop of slow colour
    soft3d     toy-like solids: each shape lit from the top left, shaded on the far side, with a soft contact shadow
    neon       a sign on a wall: every shape a glowing tube in its colour, titles lit, bricks behind
    leaded     stained glass: panes that are brightest in the middle, held by a thick dark lead line
    notebook   the marker hand on a ruled school page (pencil and ballpoint numbers come from the brand)
    shapes     the default flat drawing on a backdrop of large plain shapes that turn slowly
    memphis    the default drawing on a backdrop scattered with squiggles, zigzags, dots and triangles
    gradient   every fill runs from the accent's warmth to the soft colour's cool, over drifting lights (add grain)
    deco       the hud line (a fine line, a faint tint) on a backdrop of fans of thin arcs
    retro      the default drawing on a backdrop of thick rainbow bands curving out of two corners
    shadow     shadow theatre: every shape a dark silhouette against a dusk sky, only lamps and cards stay lit
    outline    every shape an ink outline on the page; only the accent colour and ink are filled
    terrazzo   the default drawing on a backdrop of small angular chips of every brand colour

A manner is a dict of functions with the signatures of look.block, look.title, look.backdrop and look.ink; a part
it leaves out is drawn the kit's default way. Add one: write the functions, put them in MANNERS, add a style folder.
"""
import math
import random
import cairo
from . import core as C
from . import look
from . import style as _style


def S():
    """the current brand"""
    return _style.CURRENT


def opt(name, default):
    """a number from the brand's "manner_opts", or the manner's own default"""
    return S().manner_opts.get(name, default)


def _px(ctx):
    """how many user units one screen pixel (at 1080p) is under the current transform"""
    return 1.0 / look._k(ctx)


def _extent(ctx, path_fn):
    """(x0, y0, x1, y1, share): the path's box in user units and its share of the screen's area (0..1 and more)"""
    ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    ctx.new_path()
    k = look._k(ctx)
    return x0, y0, x1, y1, (x1 - x0) * (y1 - y0) * k * k / (C.W * C.H)


def _boxy(ctx, path_fn, x0, y0, x1, y1):
    """is the path about a rectangle (its box's corners, a little inset, lie inside it)?"""
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return False
    e = min(w, h) * 0.16
    ctx.new_path(); path_fn()
    ok = all(ctx.in_fill(x, y) for x, y in ((x0 + e, y0 + e), (x1 - e, y0 + e), (x0 + e, y1 - e), (x1 - e, y1 - e)))
    ctx.new_path()
    return ok


def _tint(share, base, small=0.78):
    """how much of its colour a shape keeps in a line manner: a small thing (a pill, a bar, a face) nearly all of
    it, so it reads and type on it reads; a large one only `base`, so the page stays the page"""
    return base + (small - base) * C.clamp(1 - share / 0.2)


def _lum(c):
    return _style.luminance(c)


def _far(a, b):
    """how different two colours look, 0 (same) to about 1"""
    return math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)) / 3)


def _tick():
    return math.floor(C.T * C.HAND['boil']) if C.HAND['boil'] else 0


def hatch(ctx, path_fn, col, gap=12.0, lw=5.0, angle=-0.9, a=0.9, wander=1.6, seed=0, box=None):
    """scribble the inside of a path with parallel strokes (gap, lw and wander in screen px): a marker's or a
    crayon's fill. The strokes hold on to the shape, so a thing that moves keeps its hatching."""
    x0, y0, x1, y1 = box or _extent(ctx, path_fn)[:4]
    if x1 - x0 <= 0 or y1 - y0 <= 0:
        return
    u = _px(ctx)
    g, w, wd = gap * u, lw * u, wander * u
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2
    dx, dy = math.cos(angle), math.sin(angle)
    nx, ny = -dy, dx
    n = int(R / g) + 1
    sd = seed + _tick() * 3.7
    ctx.save()
    ctx.new_path(); path_fn(); ctx.clip()
    ctx.new_path()
    for i in range(-n, n + 1):
        o = i * g + C.noise1(i * 0.9, sd) * g * 0.28
        px, py = cx + nx * o, cy + ny * o
        segs = max(2, int(2 * R / (90 * u)))
        for j in range(segs + 1):
            s = -R + 2 * R * j / segs
            off = C.noise1(j * 0.7 + i * 5.3, sd + 11) * wd
            x, y = px + dx * s + nx * off, py + dy * s + ny * off
            ctx.line_to(x, y) if j else ctx.move_to(x, y)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(w)
    C.src(ctx, C.alpha(col, a * col[3])); ctx.stroke()
    ctx.restore()


def _wobbly(ctx, path_fn, seed=0):
    """the path, redrawn by the brand's hand if it has one"""
    ctx.new_path(); path_fn()
    if C.hand_on():
        C.wobble_path(ctx, seed=seed)


# ---------- marker (whiteboard, chalkboard) and crayon ----------
def _marker_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0, crayon=False):
    """opts: gap (px between strokes, 12), line (outline px, 5), stroke (hatch px, 6), solid (0..1 tint under it, 0.1)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:                                   # a glow, a shade, a pane of glass: leave it soft
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    board = s.bg
    same = _far(fill, board) < 0.06 or _far(fill, s.paper) < 0.05
    _wobbly(ctx, path_fn)
    solid = _tint(share, opt('solid', 0.4 if crayon else 0.1), 0.8)              # small things are coloured in
    C.fill(ctx, C.mixc(board, fill, solid))                                        # and it hides what is behind it
    if not same:
        big = min(1.0, math.sqrt(max(share, 0.0)))
        if solid > 0.45:
            fill = C.shade(fill, -0.18) if _lum(fill) > 0.08 else C.mixc(fill, board, 0.25)
        gap = opt('gap', 9.0 if crayon else 12.0) * (1 + 2.4 * big)
        seed = (round(x0 / 9) * 13 + round(y0 / 9) * 7) % 97
        hatch(ctx, path_fn, fill, gap=gap, lw=opt('stroke', 8.0 if crayon else 6.0), a=(0.95 - 0.25 * big) if crayon else (0.92 - 0.4 * big),
              angle=-0.9 + 0.5 * C.noise1(seed * 1.3, 5), seed=seed, box=(x0, y0, x1, y1))
        if crayon:
            hatch(ctx, path_fn, C.shade(fill, -0.14), gap=gap * 1.7, lw=opt('stroke', 8.0) * 0.6, a=0.5 - 0.3 * big,
                  angle=0.7, seed=seed + 3, box=(x0, y0, x1, y1))
    if outline:
        line = opt('line', 4.0 if crayon else 5.0) if lw is None else lw
        col = C.shade(fill, -0.3) if (crayon and not same) else s.ink
        for i in range(2 if crayon else 1):               # a crayon goes round twice and misses itself
            _wobbly(ctx, path_fn, seed=i * 5)
            C.stroke(ctx, col, look.plain(look.line_w, ctx, line))


def _marker_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    if C.hand_on():
        C.wobble_path(ctx)
    C.stroke(ctx, S().col(col) if col is not None else S().ink, look.plain(look.line_w, ctx, opt('line', 5.0) if lw is None else lw))


def _marker_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type written by hand: the fill colour unless it would vanish on the board, then the ink"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.ink
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    if size >= 70 and not per_char:                        # underlined once, quickly
        x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
        ctx.new_path(); ctx.move_to(x0 - size * 0.05, y + size * 0.22); ctx.line_to(x0 + w + size * 0.05, y + size * 0.16)
        if C.hand_on():
            C.wobble_path(ctx, seed=7)
        C.stroke(ctx, st.primary, max(4.0, size * 0.06))
    return w


def _board_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the board itself: its colour, with the wide soft smears an eraser leaves"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        mark = s.col(tint) if tint is not None else C.mixc(base, s.ink, 0.05)
        r = C.rnd(11)
        for i in range(7):                                 # still smears: a board does not drift
            x, y = r.uniform(0, C.W), r.uniform(0, C.H)
            w, h, rot = r.uniform(420, 900), r.uniform(70, 150), r.uniform(-0.5, 0.5)
            with C.at(ctx, x, y, rot=rot):
                C.rect(ctx, -w / 2, -h / 2, w, h, C.alpha(mark, 0.55), h / 2)


# ---------- hud (future interface) and blueprint ----------
def _brackets(ctx, x0, y0, x1, y1, col, lw, n=None):
    u = _px(ctx)
    n = n or C.clamp(min(x1 - x0, y1 - y0) * 0.14, 10 * u, 34 * u)
    ctx.new_path()
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        ctx.move_to(cx + sx * n, cy); ctx.line_to(cx, cy); ctx.line_to(cx, cy + sy * n)
    ctx.set_line_join(cairo.LINE_JOIN_MITER)
    ctx.set_line_cap(cairo.LINE_CAP_SQUARE); ctx.set_line_width(lw); C.src(ctx, col); ctx.stroke()


def _plate(fill):
    """is this a paper-like fill (a card words are written on)? The line manners keep it solid so its type reads."""
    return _far(fill, S().paper) < 0.12


def _line_col(fill):
    """the line a fill gets on a dark screen: its own colour, or the muted line when the fill is too dark to see"""
    s = S()
    return fill if _style.contrast(fill, s.bg) >= 2.0 else C.mixc(s.muted, s.bg, 0.25)


def _hud_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: line (px, 2), tint (0..1 of the colour inside the line, 0.14), brackets (0 or 1, 1)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    col = _line_col(fill)
    ctx.new_path(); path_fn()
    C.fill(ctx, C.mixc(s.bg, fill, 0.9 if _plate(fill) else _tint(share, opt('tint', 0.14))))
    if not outline:
        return
    u = _px(ctx)
    w = (opt('line', 2.0) if lw is None else min(lw, 3.0)) * u
    ctx.new_path(); path_fn(); C.stroke(ctx, C.alpha(col, 0.9), w)
    k = look._k(ctx)
    if opt('brackets', 1) and min(x1 - x0, y1 - y0) * k > 70 and share < 0.6 and _boxy(ctx, path_fn, x0, y0, x1, y1):
        g = 7 * u
        _brackets(ctx, x0 - g, y0 - g, x1 + g, y1 + g, C.mixc(col, s.paper, 0.5), w * 1.6)


def _hud_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type, plain and widely spaced; never an outline or a shadow"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.paper
    return C.text(ctx, s, x, y, size, col, fname, align, max(track, 0.04), per_char)


def _hud_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the dark screen: a grid of fine dots and crosses that drifts, brighter every fourth mark"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else C.mixc(base, s.secondary, 0.3)
        step = 60
        ox, oy = (t * drift[0] * 0.5) % (step * 4), (t * drift[1] * 0.5) % (step * 4)
        ctx.new_path()
        for j in range(-5, C.H // step + 6):
            for i in range(-5, C.W // step + 6):
                px, py = i * step + ox, j * step + oy
                if i % 4 == 0 and j % 4 == 0:
                    ctx.rectangle(px - 7, py - 1, 14, 2); ctx.rectangle(px - 1, py - 7, 2, 14)
                else:
                    ctx.rectangle(px - 1.5, py - 1.5, 3, 3)
        C.fill(ctx, mark)


def _blue_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: line (px, 2.5), gap (px between hatch lines, 14)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    dark = _lum(fill) < _lum(s.bg) * 0.8                    # darker than the sheet: cross-hatched, like a cut section
    strong = _far(fill, s.bg) > 0.3 and not dark
    ctx.new_path(); path_fn()
    C.fill(ctx, C.mixc(s.bg, s.paper, 0.9) if _plate(fill) else (C.mixc(s.bg, fill, _tint(share, 0.0, 0.85)) if strong else s.bg))
    u = _px(ctx)
    line = s.paper
    if share < 0.5 and (dark or strong):
        gap = opt('gap', 14.0) * (1 + 2 * math.sqrt(max(share, 0)))
        hatch(ctx, path_fn, line, gap=gap, lw=1.3, a=0.5 if dark else 0.28, wander=0, angle=-0.785, box=(x0, y0, x1, y1))
        if dark:
            hatch(ctx, path_fn, line, gap=gap, lw=1.3, a=0.5, wander=0, angle=0.785, box=(x0, y0, x1, y1))
    if outline:
        ctx.new_path(); path_fn(); C.stroke(ctx, line, (opt('line', 2.5) if lw is None else min(lw, 3.5)) * u)


def _blue_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    C.stroke(ctx, S().paper, (opt('line', 2.5) if lw is None else min(lw, 3.5)) * _px(ctx))


def _blue_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the sheet: a fine grid with a heavier line every fifth, drifting slowly"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        step = 36
        ox, oy = (t * drift[0] * 0.4) % (step * 5), (t * drift[1] * 0.4) % (step * 5)
        for heavy in (False, True):
            ctx.new_path()
            for i in range(-6, C.W // step + 7):
                if (i % 5 == 0) == heavy:
                    ctx.rectangle(i * step + ox, -300, 2.5 if heavy else 1.2, C.H + 600)
            for j in range(-6, C.H // step + 7):
                if (j % 5 == 0) == heavy:
                    ctx.rectangle(-300, j * step + oy, C.W + 600, 2.5 if heavy else 1.2)
            C.fill(ctx, C.alpha(s.paper, 0.2 if heavy else 0.1))


# ---------- terminal ----------
def _term_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: line (px, 2.5), tint (0..1 of the colour inside the box, 0.16), double (0 or 1: the inner rule on boxes, 1)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    col = _line_col(fill)
    ctx.new_path(); path_fn()
    C.fill(ctx, C.mixc(s.bg, fill, 0.9 if _plate(fill) else _tint(share, opt('tint', 0.16))))
    if not outline:
        return
    u = _px(ctx)
    w = (opt('line', 2.5) if lw is None else min(lw, 3.5)) * u
    ctx.new_path(); path_fn(); C.stroke(ctx, col, w)
    k = look._k(ctx)
    if opt('double', 1) and min(x1 - x0, y1 - y0) * k > 110 and share < 0.6 and _boxy(ctx, path_fn, x0, y0, x1, y1):
        g = 7 * u
        ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
        ctx.new_path(); ctx.rectangle(x0 + g, y0 + g, x1 - x0 - 2 * g, y1 - y0 - 2 * g)
        C.stroke(ctx, C.alpha(col, 0.55), w * 0.7, cap_round=False)
        ctx.restore()


def _term_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type as a screen prints it, with a block cursor that blinks after a big line"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.primary
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    if size >= 70 and not per_char and (C.T * 1.6) % 1 < 0.6:
        x1 = x + w / 2 if align == 'c' else (x if align == 'r' else x + w)
        C.rect(ctx, x1 + size * 0.14, y - size * 1.02, size * 0.5, size * 1.12, col)
    return w


def _term_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the screen: rows of dim dashes like old output scrolling up very slowly"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else C.mixc(base, s.primary, 0.13)
        lh, cw = 44, 22
        sc = t * drift[1] * 1.2
        row0 = int(sc // lh)
        ctx.new_path()
        for j in range(-1, C.H // lh + 3):
            r = C.rnd(4000 + j + row0)
            y = j * lh - (sc % lh)
            x = 40 + r.choice((0, 0, 2, 4)) * cw
            for _ in range(r.randint(0, 9)):
                n = r.randint(1, 9)
                ctx.rectangle(x, y + lh * 0.38, n * cw - 8, lh * 0.2)
                x += (n + 1) * cw
                if x > C.W - 80:
                    break
        C.fill(ctx, mark)


# ---------- cut paper ----------
def _cutout_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: lift (px the shadow falls, 9), soft (px it spreads, 10), dark (its strength 0..1, 0.3)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    sd = (round(x0 / 9) * 13 + round(y0 / 9) * 7) % 97
    if shadow and share < 0.7:
        k = look._k(ctx)
        f = C.RS * k ** 0.5 * shadow_k
        lift, soft, dark = opt('lift', 9.0), opt('soft', 10.0), opt('dark', 0.3)
        n = 5
        for i in range(n, 0, -1):                          # a few wider, fainter copies make a soft edge
            dx, dy = ctx.device_to_user_distance(lift * 0.45 * f, lift * f)
            ctx.save(); ctx.translate(dx, dy)
            _wobbly(ctx, path_fn, seed=sd)
            C.src(ctx, C.alpha(s.shadow_color, dark / n * 1.25))
            ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(soft * i / n * 2 * _px(ctx) * k ** 0.5); ctx.stroke_preserve(); ctx.fill()
            ctx.restore()
    _wobbly(ctx, path_fn, seed=sd)
    C.fill(ctx, fill)
    ctx.save(); _wobbly(ctx, path_fn, seed=sd); ctx.clip()       # the cut edge catches the light from above
    u = _px(ctx)
    ctx.translate(0, 2.2 * u); _wobbly(ctx, path_fn, seed=sd)
    C.stroke(ctx, C.alpha(C.mixc(fill, (1, 1, 1, 1), 0.5), 0.5), 2.2 * u)
    ctx.restore()


# ---------- watercolour ----------
def _wash_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: thin (0..1 how much paper shows through the wash, 0.2), pool (0..1 how dark the edge dries, 0.5),
    bleed (px the wash runs past its line, 6), line (px of a pencil outline, 0 = none)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    sd = (round(x0 / 9) * 13 + round(y0 / 9) * 7) % 97
    body = C.mixc(fill, s.paper, opt('thin', 0.2))
    bleed = opt('bleed', 6.0) * u
    with C.hand(wobble=max(C.HAND['wobble'], 2.4) * 1.6, boil=0, misreg=(0, 0), text=0):       # the wet edge runs out
        ctx.new_path(); path_fn(); C.wobble_path(ctx, step=22, seed=sd + 9)
        C.src(ctx, C.alpha(body, 0.3)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(bleed * 2); ctx.stroke_preserve(); ctx.fill()
    with C.hand(wobble=max(C.HAND['wobble'], 1.4), boil=0, misreg=(0, 0), text=0):
        ctx.new_path(); path_fn(); C.wobble_path(ctx, seed=sd)
        C.fill(ctx, body)
        ctx.save(); ctx.new_path(); path_fn(); C.wobble_path(ctx, seed=sd); ctx.clip()
        w, h = x1 - x0, y1 - y0
        r = C.rnd(sd)
        for i in range(3):                                 # blooms: lighter and darker patches where water sat
            bx, by, br = x0 + r.uniform(0.15, 0.85) * w, y0 + r.uniform(0.15, 0.85) * h, max(w, h) * r.uniform(0.25, 0.6)
            c = C.mixc(body, s.paper, 0.5) if i % 2 == 0 else C.shade(body, -0.2)
            g = cairo.RadialGradient(bx, by, 0, bx, by, br)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.38); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.set_source(g); ctx.paint()
        pool = opt('pool', 0.5)
        for lw_, a in ((9.0, 0.22), (3.5, 0.5)):           # pigment pools where the wash dried last: its edge
            ctx.new_path(); path_fn(); C.wobble_path(ctx, seed=sd)
            C.stroke(ctx, C.alpha(C.shade(fill, -0.38), a * pool * 2), lw_ * 2 * u)
        ctx.restore()
    line = opt('line', 0.0) if lw is None else 0.0
    if outline and line > 0:
        ctx.new_path(); path_fn()
        if C.hand_on():
            C.wobble_path(ctx, seed=sd + 2)
        C.stroke(ctx, C.alpha(s.ink, 0.7), line * u)


def _plain_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type with no outline and no shadow; the ink colour when the fill would vanish on the page"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.ink
    return C.text(ctx, s, x, y, size, col, fname, align, track, per_char)


# ---------- glass ----------
def _glass_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: clear (0..1 how see-through a panel is, 0.4), rim (px of the light edge, 1.6), sheen (0..1, 0.2)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    clear = opt('clear', 0.4) * (0.4 if share > 0.35 else 1.0)       # a wall or a floor stays nearly solid
    ctx.new_path(); path_fn(); C.fill(ctx, C.alpha(fill, 1 - clear))
    if share > 0.6:
        return
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    g = cairo.LinearGradient(0, y0, 0, y0 + (y1 - y0) * 0.6)
    a = opt('sheen', 0.2)
    g.add_color_stop_rgba(0, 1, 1, 1, a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); ctx.paint()
    ctx.restore()
    if outline:
        g = cairo.LinearGradient(x0, y0, x1, y1)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.6); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.12); g.add_color_stop_rgba(1, 1, 1, 1, 0.32)
        ctx.new_path(); path_fn(); ctx.set_source(g)
        ctx.set_line_width((opt('rim', 1.6) if lw is None else min(lw, 2.5)) * u); ctx.stroke()


def _glass_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a dark page with large soft lights of the brand's colours drifting across it"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        for i, name in enumerate(('primary', 'secondary', 'soft', 'accent')):
            c = s.col(name)
            x = C.W * (0.5 + 0.42 * math.sin(t * 0.11 + i * 1.9))
            y = C.H * (0.5 + 0.4 * math.cos(t * 0.09 + i * 2.6))
            r = max(C.W, C.H) * (0.42 if i < 3 else 0.26)
            g = cairo.RadialGradient(x, y, 0, x, y, r)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.5 if i < 3 else 0.3); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.set_source(g); ctx.paint()

# ---------- soft 3D ----------
def _soft3d_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: round (0..1 how strongly a shape is lit and shaded, 0.5), lift (px of the soft contact shadow, 10),
    dark (the shadow's strength, 0.28)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    rd = opt('round', 0.5)
    if shadow and share < 0.5:
        k = look._k(ctx)
        f = C.RS * k ** 0.5 * shadow_k
        lift, n = opt('lift', 10.0), 5
        for i in range(n, 0, -1):
            dx, dy = ctx.device_to_user_distance(lift * 0.5 * f, lift * f)
            ctx.save(); ctx.translate(dx, dy); ctx.new_path(); path_fn()
            C.src(ctx, C.alpha(s.shadow_color, opt('dark', 0.28) / n * 1.2)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(14.0 * i / n * 2 * u * k ** 0.5); ctx.stroke_preserve(); ctx.fill()
            ctx.restore()
    lit, dk = C.mixc(fill, (1, 1, 1, 1), 0.34 * rd), C.shade(fill, -0.36 * rd)
    g = cairo.LinearGradient(x0, y0, x0 + (x1 - x0) * 0.7, y1)
    g.add_color_stop_rgba(0, *lit); g.add_color_stop_rgba(0.45, *fill); g.add_color_stop_rgba(1, *dk)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()
    if share > 0.5:
        return
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    m = min(x1 - x0, y1 - y0)
    e = min(m * 0.12, 9 * u)
    ctx.save(); ctx.translate(-e, -e); ctx.new_path(); path_fn()          # the shaded side turns away from the light
    C.stroke(ctx, C.alpha(C.shade(fill, -0.5), 0.34 * rd * 2), e * 2.2); ctx.restore()
    ctx.save(); ctx.translate(e, e); ctx.new_path(); path_fn()            # the lit side catches it
    C.stroke(ctx, C.alpha((1, 1, 1, 1), 0.3 * rd * 2), e * 1.6); ctx.restore()
    ctx.restore()


# ---------- neon sign ----------
def _neon_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: tube (px, 5), tint (0..1 of the colour inside the tube, 0.1)"""
    from . import neon
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    ctx.new_path(); path_fn()
    C.fill(ctx, C.mixc(s.bg, fill, 0.9 if _plate(fill) else _tint(share, opt('tint', 0.1), 0.5)))
    if outline and share < 0.7:
        col = _line_col(fill)
        w = opt('tube', 5.0) if lw is None else min(lw, 6.0)
        neon.line(ctx, path_fn, col, w=w * _px(ctx), glow=3.0, a=0.95 if _far(col, fill) < 0.01 else 0.6)


def _neon_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type as a lit tube: a soft halo of its colour behind a bright core"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.primary
    for wd, a in ((size * 0.22, 0.10), (size * 0.1, 0.2)):
        ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char)
        C.src(ctx, C.alpha(col, a)); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(wd); ctx.stroke()
    return C.text(ctx, s, x, y, size, C.mixc(col, (1, 1, 1, 1), 0.55), fname, align, track, per_char)


def _wall_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a dark brick wall, still, a little lighter in the middle where the signs light it"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else C.mixc(base, s.muted, 0.16)
        bw, bh = 120, 46
        ctx.new_path()
        for j in range(-2, C.H // bh + 3):
            ctx.rectangle(-300, j * bh, C.W + 600, 3)
            for i in range(-3, C.W // bw + 4):
                ctx.rectangle(i * bw + (bw / 2 if j % 2 else 0), j * bh, 3, bh)
        C.fill(ctx, mark)
        g = cairo.RadialGradient(C.W / 2, C.H / 2, 0, C.W / 2, C.H / 2, max(C.W, C.H) * 0.6)
        c = s.primary
        g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.10); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
        ctx.set_source(g); ctx.paint()


# ---------- stained glass ----------
def _leaded_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: lead (px of the dark line between panes, 7), light (0..1 how bright a pane's middle is, 0.4)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = max(x1 - x0, y1 - y0) * 0.62
    li = opt('light', 0.4)
    a, b = C.mixc(fill, (1, 1, 1, 1), li), C.shade(fill, -0.28)
    g = cairo.RadialGradient(cx - r * 0.15, cy - r * 0.2, 0, cx, cy, r)
    g.add_color_stop_rgba(0, *a); g.add_color_stop_rgba(0.55, *fill); g.add_color_stop_rgba(1, *b)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()
    if outline:
        ctx.new_path(); path_fn()
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        C.stroke(ctx, s.ink, (opt('lead', 7.0) if lw is None else max(lw, 4.0)) * _px(ctx) * look._k(ctx) ** 0.5)


def _leaded_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    C.stroke(ctx, S().col(col) if col is not None else S().ink, (5.0 if lw is None else lw) * _px(ctx) * look._k(ctx) ** 0.5)


# ---------- backdrops of their own on the default drawing ----------
def _ruled_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a page of a school notebook: ruled lines and a margin line, still"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        ctx.new_path()
        for j in range(-4, C.H // 54 + 6):
            ctx.rectangle(-300, j * 54 + 20, C.W + 600, 2.5)
        C.fill(ctx, C.alpha(s.col(tint) if tint is not None else s.secondary, 0.3))
        ctx.new_path(); ctx.rectangle(C.W * 0.075, -300, 3, C.H + 600)
        C.fill(ctx, C.alpha(s.primary, 0.45))


def _shapes_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a composition of large plain shapes (a disc, a quarter circle, a triangle, bars) that turn very slowly"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        W, H = C.W, C.H
        m = min(W, H)
        k = 0.16
        c1, c2, c3, c4 = (C.mixc(base, s.col(n), k) for n in ('primary', 'accent', 'secondary', 'ink'))
        with C.at(ctx, W * 0.84, H * 0.2, rot=t * 0.03):
            ctx.new_path(); ctx.arc(0, 0, m * 0.3, 0, C.TAU); C.fill(ctx, c1)
        with C.at(ctx, W * 0.1, H * 0.95, rot=math.sin(t * 0.05) * 0.06):
            ctx.new_path(); ctx.move_to(0, 0); ctx.arc(0, 0, m * 0.52, -math.pi / 2, 0); ctx.close_path(); C.fill(ctx, c3)
        with C.at(ctx, W * 0.6, H * 0.86, rot=-0.2 + math.sin(t * 0.04) * 0.05):
            ctx.new_path(); C.poly(ctx, [(-m * 0.24, m * 0.2), (m * 0.24, m * 0.2), (0, -m * 0.22)]); C.fill(ctx, c2)
        with C.at(ctx, W * 0.26, H * 0.2, rot=-0.5):
            for i in range(4):
                C.rect(ctx, -m * 0.25, i * m * 0.035, m * 0.5 - i * m * 0.06, m * 0.014, c4)


def _memphis_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a scatter of squiggles, zigzags, dots, triangles and rings in the brand's colours, drifting"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        r = C.rnd(21)
        names = ('primary', 'secondary', 'accent', 'soft', 'ink')
        step = 240
        span_x, span_y = (C.W // step + 3) * step, (C.H // step + 3) * step
        for j in range(C.H // step + 3):
            for i in range(C.W // step + 3):
                x = (i * step + r.uniform(0, step * 0.6) + t * drift[0]) % span_x - step
                y = (j * step + r.uniform(0, step * 0.6) + t * drift[1]) % span_y - step
                kind, c = r.randrange(5), C.alpha(s.col(names[r.randrange(len(names))]), 0.5)
                rot, z = r.uniform(0, 6.3) + t * r.uniform(-0.15, 0.15), r.uniform(0.7, 1.3)
                with C.at(ctx, x, y, rot=rot, scale=z):
                    ctx.new_path()
                    if kind == 0:
                        for q in range(5):
                            ctx.line_to(-40 + q * 20, 10 if q % 2 else -10)
                        C.stroke(ctx, c, 7)
                    elif kind == 1:
                        ctx.move_to(-36, 0)
                        ctx.curve_to(-24, -26, -12, 26, 0, 0); ctx.curve_to(12, -26, 24, 26, 36, 0)
                        C.stroke(ctx, c, 7)
                    elif kind == 2:
                        C.poly(ctx, [(-20, 16), (20, 16), (0, -20)]); C.fill(ctx, c)
                    elif kind == 3:
                        ctx.arc(0, 0, 17, 0, C.TAU); C.stroke(ctx, c, 7)
                    else:
                        for q in range(3):
                            ctx.new_sub_path(); ctx.arc(-22 + q * 22, 0, 6, 0, C.TAU)
                        C.fill(ctx, c)

# ---------- grainy gradients ----------
def _gradient_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: turn (0..1 how far a fill runs toward the brand's accent and soft colours, 0.45)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    k = opt('turn', 0.45)
    if _plate(fill) or _far(fill, s.ink) < 0.1 or _far(fill, s.bg) < 0.06:
        k *= 0.15                                           # cards, ink and the page stay nearly themselves
    a, b = C.mixc(fill, s.accent, k * 0.8), C.shade(C.mixc(fill, s.soft, k), -0.12 * k)
    g = cairo.LinearGradient(x0, y0, x1, y1)
    g.add_color_stop_rgba(0, *a); g.add_color_stop_rgba(0.5, *fill); g.add_color_stop_rgba(1, *b)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()


def _gradient_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a page that runs from its colour to a warmer one, with two large soft lights drifting"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        for i, name in enumerate(('accent', 'soft', 'primary')):
            c = s.col(name)
            x = C.W * (0.5 + 0.45 * math.sin(t * 0.1 + i * 2.1))
            y = C.H * (0.5 + 0.45 * math.cos(t * 0.08 + i * 2.9))
            r = max(C.W, C.H) * 0.5
            g = cairo.RadialGradient(x, y, 0, x, y, r)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.42); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.set_source(g); ctx.paint()


def _deco_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """rows of fans: three thin arcs over each other like scales, in the accent colour, with a slow shimmer"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else s.accent
        r = 110
        for j in range(-1, C.H // (r // 2) + 3):
            for i in range(-1, C.W // (2 * r) + 3):
                x, y = i * 2 * r + (r if j % 2 else 0), j * r / 2 + r
                a = 0.1 + 0.08 * math.sin(t * 0.7 + i * 0.9 + j * 0.6)
                ctx.new_path(); ctx.arc(x, y, r, math.pi, C.TAU); ctx.close_path(); C.fill(ctx, base)
                for q in (1.0, 0.72, 0.44):
                    ctx.new_path(); ctx.arc(x, y, r * q, math.pi, C.TAU); C.stroke(ctx, C.alpha(mark, a), 2.2)


def _retro_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a rainbow of thick bands curving out of two corners, breathing slowly"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        names = ('primary', 'accent', 'secondary', 'soft')
        m = min(C.W, C.H)
        for cx, cy, ph in ((0, C.H, 0.0), (C.W, 0, 1.7)):
            r0 = m * (0.16 + 0.015 * math.sin(t * 0.5 + ph))
            bw = m * 0.05
            for q, n in enumerate(names):
                ctx.new_path(); ctx.arc(cx, cy, r0 + (len(names) - q) * bw, 0, C.TAU)
                C.stroke(ctx, C.mixc(base, s.col(n), 0.8), bw * 1.02, cap_round=False)

# ---------- shadow theatre, editorial line, terrazzo ----------
def _shadow_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: haze (0..1 how far large shapes fade toward the sky, 0.22), lit (lightness above which a fill stays a light, 0.8)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, C.alpha(s.ink, fill[3] * 0.5))
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    ctx.new_path(); path_fn()
    if _plate(fill) or _lum(fill) > opt('lit', 0.8):
        C.fill(ctx, C.mixc(fill, s.glow, 0.5))              # a lamp, a window, a card: the only things that are not shadow
    else:
        C.fill(ctx, C.mixc(s.ink, s.bg, opt('haze', 0.22) * C.clamp(share / 0.3)))


def _shadow_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """the title as a cut-out shadow"""
    return C.text(ctx, s, x, y, size, S().ink, fname, align, track, per_char)


def _dusk_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a dusk sky: the sky colour above, the glow at the horizon, and a large low sun that breathes"""
    s = S()
    with C.bleed():
        ctx.save(); ctx.identity_matrix()
        g = cairo.LinearGradient(0, 0, 0, C.H * C.RS)
        top, mid, low = s.col('sky'), s.col(col), s.col('glow')
        g.add_color_stop_rgba(0, *top); g.add_color_stop_rgba(0.55, *mid); g.add_color_stop_rgba(1, *low)
        ctx.set_source(g); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        r = C.H * (0.2 + 0.006 * math.sin(t * 0.8))
        x, y = C.W * 0.7, C.H * 0.62
        for q, a in ((1.9, 0.1), (1.4, 0.16), (1.0, 0.95)):
            ctx.new_path(); ctx.arc(x, y, r * q, 0, C.TAU); C.fill(ctx, C.alpha(s.glow, a))


def _outline_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: line (px, 3.2). A shape is its outline on the page; only the accent colour and ink are ever filled."""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, C.alpha(s.muted, fill[3] * 0.35))
        return
    ctx.new_path(); path_fn()
    if _far(fill, s.accent) < 0.06 or _far(fill, s.primary) < 0.06:
        C.fill(ctx, s.accent)
    else:                                                   # dark fills become ink, over a soft step: a fill that eases
        k = C.clamp((0.3 - _lum(fill)) / 0.16)              # from light to dark must not flip in one frame
        C.fill(ctx, C.mixc(s.paper if _plate(fill) else s.bg, s.ink, k * k * (3 - 2 * k)))
    if outline:
        ctx.new_path(); path_fn()
        C.stroke(ctx, s.ink, (opt('line', 3.2) if lw is None else C.clamp(lw, 2.2, 4.0)) * _px(ctx))


def _terrazzo_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a terrazzo floor: small angular chips of every brand colour set in the page colour, drifting very slowly"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        rng = random.Random(11)
        names = ('primary', 'secondary', 'accent', 'soft', 'muted', 'paper')
        dx, dy = (t * drift[0] * 0.5) % C.W, (t * drift[1] * 0.5) % C.H
        for i in range(150):
            x, y = (rng.uniform(0, C.W) + dx) % C.W, (rng.uniform(0, C.H) + dy) % C.H
            r, n, rot = rng.uniform(9, 34), rng.randint(3, 5), rng.uniform(0, C.TAU)
            c = C.mixc(base, s.col(names[i % len(names)]), 0.85)
            ctx.new_path()
            for j in range(n):
                a = rot + j * C.TAU / n + rng.uniform(-0.3, 0.3)
                q = r * rng.uniform(0.55, 1.0)
                (ctx.move_to if j == 0 else ctx.line_to)(x + q * math.cos(a), y + q * math.sin(a))
            ctx.close_path(); C.fill(ctx, c)


MANNERS = {
    'marker': {'block': _marker_block, 'ink': _marker_ink, 'title': _marker_title, 'backdrop': _board_backdrop},
    'crayon': {'block': lambda *a, **k: _marker_block(*a, crayon=True, **k), 'ink': _marker_ink, 'title': _plain_title},
    'hud': {'block': _hud_block, 'title': _hud_title, 'backdrop': _hud_backdrop},
    'blueprint': {'block': _blue_block, 'ink': _blue_ink, 'title': _hud_title, 'backdrop': _blue_backdrop},
    'terminal': {'block': _term_block, 'title': _term_title, 'backdrop': _term_backdrop},
    'cutout': {'block': _cutout_block, 'title': _plain_title},
    'wash': {'block': _wash_block, 'title': _plain_title},
    'glass': {'block': _glass_block, 'title': _hud_title, 'backdrop': _glass_backdrop},
    'soft3d': {'block': _soft3d_block, 'title': _plain_title},
    'neon': {'block': _neon_block, 'title': _neon_title, 'backdrop': _wall_backdrop},
    'leaded': {'block': _leaded_block, 'ink': _leaded_ink},
    'notebook': {'block': _marker_block, 'ink': _marker_ink, 'title': _marker_title, 'backdrop': _ruled_backdrop},
    'shapes': {'backdrop': _shapes_backdrop},
    'memphis': {'backdrop': _memphis_backdrop},
    'gradient': {'block': _gradient_block, 'title': _plain_title, 'backdrop': _gradient_backdrop},
    'deco': {'block': _hud_block, 'title': _hud_title, 'backdrop': _deco_backdrop},
    'retro': {'backdrop': _retro_backdrop},
    'shadow': {'block': _shadow_block, 'title': _shadow_title, 'backdrop': _dusk_backdrop},
    'outline': {'block': _outline_block, 'title': _plain_title},
    'terrazzo': {'backdrop': _terrazzo_backdrop},
}
