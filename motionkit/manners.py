"""Drawing manners: other ways to draw the same shapes. A brand picks one with "manner" in brand.json, and every
card, prop, scene and character that draws with look.* changes with it. No film or scene is rewritten.

    "manner": "marker"                       # in brand.json
    "manner_opts": {"gap": 12, "line": 5}    # optional numbers, listed in each manner's docstring below

    marker     a whiteboard or chalkboard: a wobbling outline, the colour scribbled in as hatching
    crayon     the same hand without the dark outline: dense waxy hatching, the edge in the fill's own colour
    pencil     one direction of coloured strokes, packed closer on the shaded side, on paper with tooth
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
    patent     an ink drawing on old paper: a ruled line heavier on the side away from the light, tone as parallel lines
    transit    a metro map: flat colour, white plates in a dark ring like an interchange, a pale river and lines behind
    terrazzo   the default drawing on a backdrop of small angular chips of every brand colour
    lino       a linocut: colour blocks printed a little off a knife-cut black key line, shading carved as combs
    torn       torn-paper collage: ragged pieces with a white torn rim, printed papers, tape on the cards
    blocks     isometric blocks: every shape a slab with a lit top and a dark side, pushed back at 30 degrees
    chrome     airbrushed chrome: mirror bands with a horizon in every shape, bevel light, star glints
    gouache    opaque paint: brush streaks in every fill, a second tone on the far side, ends that run dry
    woodcut    a woodblock print: the board's grain in every colour, colour graded from the top, a swelling key line
    comic      a comic page: a heavy ink line pressed harder on the shadow side, Ben-Day dots away from the light,
               cover lettering with a drop and a knock-out, a page of big dots
    synth      80s synthwave: fills sinking to the night at their foot under a thin neon edge, chrome titles, a night
               sky with a striped sun and neon mountains over a floor the finish lays a grid on
    charcoal   charcoal and chalk on toned paper: a tone rubbed past its line, strokes on the shadow side, white chalk
               on the lit edge, a contour in two unsteady passes, skin in red chalk
    clay       stop-motion plasticine: lumpy edges touched again every frame, edges that turn away, a waxy light,
               thumbprints and tool marks, a soft contact shadow, letters rolled out of clay

    python -m motionkit.manners --check              # no manner flickers when a shape slides, crawls when the camera pushes
    python -m motionkit.manners --check lino wash    # in, or pops when a shape grows (about 20 s for all of them)

A texture must hold on to its shape. Sizes come from _px() and _k() (they leave the camera out), a noise seed from
_seed(), scattered marks from _sets(), and whatever depends on a shape's size comes in over a ramp (_on), never at an if.

A manner is a dict of functions with the signatures of look.block, look.title, look.backdrop and look.ink; a part
it leaves out is drawn the kit's default way. Add one: write the functions, put them in MANNERS, add a style folder.
"""
from functools import lru_cache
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


def _k(ctx):
    """how much a thing is enlarged by its own transform, apart from the render scale and the camera: every texture,
    line and size below is measured by it, so a camera push enlarges a drawing and never redraws its strokes"""
    return look._k(ctx) / C.ZOOM


def _px(ctx):
    """how many user units one screen pixel (at 1080p, the camera at rest) is under the current transform"""
    return 1.0 / _k(ctx)


def _on(v, a, b):
    """0 at v = a and before, 1 at v = b and after, a soft ramp between (a > b runs the other way): what a manner adds
    or leaves out by the size of a shape comes and goes over a ramp, so a shape that grows never pops"""
    return C.smooth(C.clamp((v - a) / (b - a)))


_PIN = None         # a number while a character's piece is drawn (styled.py): its texture then stays through every pose


def _seed(x0, y0, *_):
    """a noise seed that stays with a shape: it depends on where the shape lies in its own frame, and so slowly that
    a shape moved by its coordinates, not by a transform, keeps its texture too (never use it to seed rnd())"""
    return _PIN if _PIN is not None else C.grip(x0, y0)


def _sets(x0, y0):
    """[(whole number, strength)]: which sets of scattered marks (prints, nicks, blooms) a shape wears. Marks cannot
    slide, so a shape keeps one set over 640 px of a move by coordinates and then dissolves into the next."""
    if _PIN is not None:
        return [(int(_PIN), 1.0)]
    q = (x0 + 0.73 * y0) / 640.0
    i = math.floor(q)
    k = _on(q - i, 0.75, 1.0)
    return [(n % 997, a) for n, a in ((i, 1 - k), (i + 1, k)) if a > 0.004]


def _extent(ctx, path_fn):
    """(x0, y0, x1, y1, share): the path's box in user units and its share of the screen's area (0..1 and more)"""
    ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    ctx.new_path()
    k = _k(ctx)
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
    n, m = int(R / g) + 1, int(R / (90 * u)) + 1
    sd = seed + _tick() * 3.7
    ctx.save()
    ctx.new_path(); path_fn(); ctx.clip()
    ctx.new_path()
    for i in range(-n, n + 1):
        o = i * g + C.noise1(i * 0.9, sd) * g * 0.28
        px, py = cx + nx * o, cy + ny * o
        for j in range(-m, m + 1):                          # counted from the middle: a shape that grows keeps its strokes
            s = j * 90 * u
            off = C.noise1(j * 0.7 + i * 5.3, sd + 11) * wd
            x, y = px + dx * s + nx * off, py + dy * s + ny * off
            ctx.line_to(x, y) if j > -m else ctx.move_to(x, y)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_width(w)
    C.src(ctx, C.alpha(col, a * col[3])); ctx.stroke()
    ctx.restore()


def _wobbly(ctx, path_fn, seed=0):
    """the path, redrawn by the brand's hand if it has one"""
    ctx.new_path(); path_fn()
    if C.hand_on():
        C.wobble_path(ctx, seed=seed)


# ---------- coloured pencil: paper tooth catches a little more pigment on each pass ----------
@lru_cache(maxsize=1)
def _pencil_tile():
    """one repeating, colourless stroke mask shared by every size and colour"""
    n = 192
    rng = random.Random(29)
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, n)
    data = bytearray(n * stride)
    for row in range(0, n, 8):
        phase = rng.random() * C.TAU
        for x in range(n):
            u = C.TAU * x / n
            centre = 3.5 + 0.58 * math.sin(2 * u + phase) + 0.24 * math.sin(5 * u - phase)
            pressure = 0.83 + 0.15 * math.sin(3 * u + phase)
            for j in range(8):
                mark = C.clamp(1.78 - abs(j - centre))
                tooth = rng.random()
                if tooth > 0.13:
                    data[(row + j) * stride + x] = round(255 * mark * pressure * (0.35 + 0.65 * tooth))
    return cairo.ImageSurface.create_for_data(data, cairo.FORMAT_A8, n, n, stride)


def _pencil_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: gap between strokes (8 px), angle in radians (-0.85), shade pressure (0..1) and line (1 px)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, _ = _extent(ctx, path_fn)
    k = _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    # Keep the page, lettering and fine features solid. Fade texture in with size.
    strength = _on(small, 6, 36) * _on(min(_far(fill, c) for c in (s.bg, s.paper, s.ink)), 0.02, 0.10)
    ctx.save()
    ctx.new_path(); path_fn()
    C.src(ctx, C.mixc(fill, s.bg, 0.47 * strength))
    ctx.fill_preserve()
    if strength:
        ctx.save(); ctx.clip_preserve()
        gap = max(2.0, opt('gap', 8.0))
        a = opt('angle', -0.85)
        # A fresh pattern on the same tile keeps the matrix local to this shape.
        mask = cairo.SurfacePattern(_pencil_tile())
        mask.set_extend(cairo.EXTEND_REPEAT)
        mask.set_filter(cairo.FILTER_GOOD)
        # Snap the basis before translating. Rounding only the final offset in
        # Cairo can make a stationary grain flicker during a whole-pixel slide.
        scale = k * 8 / gap
        co = round(math.cos(a) * scale * 65536) / 65536
        si = round(math.sin(a) * scale * 65536) / 65536
        mat = cairo.Matrix(co, -si, si, co)
        mat.translate(-(x0 + x1) / 2, -(y0 + y1) / 2)
        mask.set_matrix(mat)
        C.src(ctx, C.alpha(C.shade(fill, -0.20), strength))
        ctx.mask(mask)
        # Fill the gaps on the shaded side, keeping the grain in the same direction.
        shade = C.clamp(opt('shade', 0.95)) * strength
        if shade:
            grad = cairo.LinearGradient(x0, y0, x1, y1)
            dark = C.shade(fill, -0.38)
            grad.add_color_stop_rgba(0.28, *C.alpha(dark, 0))
            grad.add_color_stop_rgba(0.93, *C.alpha(dark, shade))
            mat.y0 += 4.0
            mask.set_matrix(mat)
            ctx.set_source(grad); ctx.mask(mask)
        ctx.restore()
    line = opt('line', 1.0) if lw is None else lw
    if outline and line > 0:
        C.stroke(ctx, C.shade(fill, -0.32), line / k)
    ctx.new_path()
    ctx.restore()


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
        deep = _on(solid, 0.4, 0.5)                         # strokes over their own colour show by being darker
        fill = C.shade(fill, -0.18 * deep) if _lum(fill) > 0.08 else C.mixc(fill, board, 0.25 * deep)
        gap = opt('gap', 9.0 if crayon else 12.0) * (1 + 2.4 * big)
        seed = _seed(x0, y0)
        hatch(ctx, path_fn, fill, gap=gap, lw=opt('stroke', 8.0 if crayon else 6.0), a=(0.95 - 0.25 * big) if crayon else (0.92 - 0.4 * big),
              angle=-0.9 + 0.5 * C.noise1(seed * 1.6, 5), seed=seed, box=(x0, y0, x1, y1))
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
    a = _on(min(x1 - x0, y1 - y0) * _k(ctx), 60, 84) * _on(share, 0.65, 0.5)
    if opt('brackets', 1) and a > 0.01 and _boxy(ctx, path_fn, x0, y0, x1, y1):
        g = 7 * u
        _brackets(ctx, x0 - g, y0 - g, x1 + g, y1 + g, C.alpha(C.mixc(col, s.paper, 0.5), a), w * 1.6)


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
    on = _on(share, 0.6, 0.4)
    if on > 0.01 and (dark or strong):
        gap = opt('gap', 14.0) * (1 + 2 * math.sqrt(max(share, 0)))
        hatch(ctx, path_fn, line, gap=gap, lw=1.3, a=(0.5 if dark else 0.28) * on, wander=0, angle=-0.785, box=(x0, y0, x1, y1))
        if dark:
            hatch(ctx, path_fn, line, gap=gap, lw=1.3, a=0.5 * on, wander=0, angle=0.785, box=(x0, y0, x1, y1))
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
    a = _on(min(x1 - x0, y1 - y0) * _k(ctx), 95, 125) * _on(share, 0.65, 0.5)
    if opt('double', 1) and a > 0.01 and _boxy(ctx, path_fn, x0, y0, x1, y1):
        g = 7 * u
        ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
        ctx.new_path(); ctx.rectangle(x0 + g, y0 + g, x1 - x0 - 2 * g, y1 - y0 - 2 * g)
        C.stroke(ctx, C.alpha(col, 0.55 * a), w * 0.7, cap_round=False)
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
    sd = _seed(x0, y0)
    on = _on(share, 0.8, 0.55)
    if shadow and on > 0.01:
        k = _k(ctx)
        f = C.RS * k ** 0.5 * shadow_k
        lift, soft, dark = opt('lift', 9.0), opt('soft', 10.0), opt('dark', 0.3)
        n = 5
        for i in range(n, 0, -1):                          # a few wider, fainter copies make a soft edge
            dx, dy = ctx.device_to_user_distance(lift * 0.45 * f, lift * f)
            ctx.save(); ctx.translate(dx, dy)
            _wobbly(ctx, path_fn, seed=sd)
            C.src(ctx, C.alpha(s.shadow_color, on * dark / n * 1.25))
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
    sd = _seed(x0, y0)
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
        for n, a in _sets(x0, y0):
            r = C.rnd(n)
            for i in range(3):                             # blooms: lighter and darker patches where water sat
                bx, by, br = x0 + r.uniform(0.15, 0.85) * w, y0 + r.uniform(0.15, 0.85) * h, max(w, h) * r.uniform(0.25, 0.6)
                c = C.mixc(body, s.paper, 0.5) if i % 2 == 0 else C.shade(body, -0.2)
                g = cairo.RadialGradient(bx, by, 0, bx, by, br)
                g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.38 * a); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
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
    clear = opt('clear', 0.4) * (1 - 0.6 * _on(share, 0.25, 0.45))    # a wall or a floor stays nearly solid
    ctx.new_path(); path_fn(); C.fill(ctx, C.alpha(fill, 1 - clear))
    on = _on(share, 0.7, 0.5)
    if on < 0.01:
        return
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    g = cairo.LinearGradient(0, y0, 0, y0 + (y1 - y0) * 0.6)
    a = opt('sheen', 0.2) * on
    g.add_color_stop_rgba(0, 1, 1, 1, a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); ctx.paint()
    ctx.restore()
    if outline:
        g = cairo.LinearGradient(x0, y0, x1, y1)
        g.add_color_stop_rgba(0, 1, 1, 1, 0.6 * on); g.add_color_stop_rgba(0.5, 1, 1, 1, 0.12 * on); g.add_color_stop_rgba(1, 1, 1, 1, 0.32 * on)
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
    on = _on(share, 0.6, 0.4)
    if shadow and on > 0.01:
        k = _k(ctx)
        f = C.RS * k ** 0.5 * shadow_k
        lift, n = opt('lift', 10.0), 5
        for i in range(n, 0, -1):
            dx, dy = ctx.device_to_user_distance(lift * 0.5 * f, lift * f)
            ctx.save(); ctx.translate(dx, dy); ctx.new_path(); path_fn()
            C.src(ctx, C.alpha(s.shadow_color, on * opt('dark', 0.28) / n * 1.2)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(14.0 * i / n * 2 * u * k ** 0.5); ctx.stroke_preserve(); ctx.fill()
            ctx.restore()
    lit, dk = C.mixc(fill, (1, 1, 1, 1), 0.34 * rd), C.shade(fill, -0.36 * rd)
    g = cairo.LinearGradient(x0, y0, x0 + (x1 - x0) * 0.7, y1)
    g.add_color_stop_rgba(0, *lit); g.add_color_stop_rgba(0.45, *fill); g.add_color_stop_rgba(1, *dk)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()
    if on < 0.01:
        return
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    m = min(x1 - x0, y1 - y0)
    e = min(m * 0.12, 9 * u)
    ctx.save(); ctx.translate(-e, -e); ctx.new_path(); path_fn()          # the shaded side turns away from the light
    C.stroke(ctx, C.alpha(C.shade(fill, -0.5), 0.34 * rd * 2 * on), e * 2.2); ctx.restore()
    ctx.save(); ctx.translate(e, e); ctx.new_path(); path_fn()            # the lit side catches it
    C.stroke(ctx, C.alpha((1, 1, 1, 1), 0.3 * rd * 2 * on), e * 1.6); ctx.restore()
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
    on = _on(share, 0.8, 0.6)
    if outline and on > 0.01:
        col = _line_col(fill)
        w = opt('tube', 5.0) if lw is None else min(lw, 6.0)
        neon.line(ctx, path_fn, col, w=w * _px(ctx), glow=3.0, a=(0.95 if _far(col, fill) < 0.01 else 0.6) * on)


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
        C.stroke(ctx, s.ink, (opt('lead', 7.0) if lw is None else max(lw, 4.0)) * _px(ctx) * _k(ctx) ** 0.5)


def _leaded_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    C.stroke(ctx, S().col(col) if col is not None else S().ink, (5.0 if lw is None else lw) * _px(ctx) * _k(ctx) ** 0.5)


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


# ---------- helpers of the print, paper, block, chrome and paint manners ----------
_W = (1.0, 1.0, 1.0, 1.0)


def _flat(ctx):
    """the current path, flattened: [(points, closed)] in user units"""
    subs, cur = [], []
    for kind, pts in ctx.copy_path_flat():
        if kind == cairo.PATH_MOVE_TO:
            if len(cur) > 1:
                subs.append((cur, False))
            cur = [pts]
        elif kind == cairo.PATH_LINE_TO:
            cur.append(pts)
        elif kind == cairo.PATH_CLOSE_PATH:
            if len(cur) > 1:
                subs.append((cur, True))
            cur = [cur[0]] if cur else []
    if len(cur) > 1:
        subs.append((cur, False))
    return subs


def _rough(ctx, amp, wave=24.0, step=6.0, seed=0, facet=0.0):
    """Replace the current path with a rougher copy: every point pushed along the line's normal by noise of `amp`
    screen px, its bumps about `wave` px apart, a point every `step` px. facet > 0 first straightens every curve into
    flat cuts about that many px long (a knife, not a pen). The noise holds on to the shape and never boils."""
    if facet > 0:                                          # a knife's cuts are laid along the curve: it must be fine
        tol = ctx.get_tolerance(); ctx.set_tolerance(0.03)
        subs = _flat(ctx); ctx.set_tolerance(tol)
    else:
        subs = _flat(ctx)
    ctx.new_path()
    k = _k(ctx)
    a, st = amp / k, step / k
    home = subs[0][0][0] if subs else (0.0, 0.0)
    for pts, closed in subs:
        if closed and pts[0] != pts[-1]:
            pts = pts + [pts[0]]
        if facet > 0 and len(pts) > 3:
            per = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
            fl = min(facet / k, per / 9)                       # a small round thing keeps at least nine sides
            turns = [0.0]                                      # how far the line turns at every point
            for (ax, ay), (bx, by), (cx, cy) in zip(pts, pts[1:], pts[2:]):
                turns.append((math.atan2(cy - by, cx - bx) - math.atan2(by - ay, bx - ax) + math.pi) % C.TAU - math.pi)
            turns.append(0.0)
            bend = [abs(q) if abs(q) < 0.45 else 0.0 for q in turns]
            kept, acc = [pts[0]], 0.0
            for i in range(1, len(pts)):                       # a cut ends after fl px, or after half a radian of a
                (ax, ay), (bx, by) = pts[i - 1], pts[i]        # tight curve, at that very place and not at the next
                ln = math.hypot(bx - ax, by - ay)              # point of the curve: cuts then slide as a shape grows
                cost = max(ln / fl, (bend[i - 1] + bend[i]) / 2 / 0.5)
                at = 1 - acc
                while cost > 0 and at < cost:
                    kept.append((ax + (bx - ax) * at / cost, ay + (by - ay) * at / cost)); at += 1
                acc = (acc + cost) % 1.0
                if abs(turns[i]) >= 0.45 and i < len(pts) - 1:      # a real corner stays a corner
                    kept.append(pts[i]); acc = 0.0
            kept.append(pts[-1])
            pts = kept
        dense = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            ln = math.hypot(x1 - x0, y1 - y0)               # a point at every whole step, then the end: a longer line
            dense += [(x0 + (x1 - x0) * i * st / ln, y0 + (y1 - y0) * i * st / ln)        # gains one at its end and
                      for i in range(1, math.ceil(ln / st - 0.02))] + [(x1, y1)]          # keeps the rest
        sd = seed + C.grip(pts[0][0] - home[0], pts[0][1] - home[1]) * 4      # each part has an edge of its own
        N = len(dense)
        tot = sum(math.hypot(dense[j][0] - dense[j - 1][0], dense[j][1] - dense[j - 1][1]) for j in range(1, N)) * k / wave or 1.0
        out, s_len = [], 0.0
        for i, (x, y) in enumerate(dense):
            px, py = dense[i - 1] if (i > 0 or closed) else dense[i]
            qx, qy = dense[(i + 1) % N] if (i < N - 1 or closed) else dense[i]
            tx, ty = qx - px, qy - py
            tl = math.hypot(tx, ty) or 1.0
            if i:
                s_len += math.hypot(x - dense[i - 1][0], y - dense[i - 1][1])
            v = s_len * k / wave
            if closed:                                         # the noise meets itself where a closed line ends
                w = v / tot
                off = (1 - w) * C.noise1(v, sd) + w * C.noise1(v - tot, sd)
            else:
                off = C.noise1(v, sd)
            out.append((x - ty / tl * a * off, y + tx / tl * a * off))
        ctx.move_to(*out[0])
        for q in out[1:]:
            ctx.line_to(*q)
        if closed:
            ctx.close_path()


def _rim(ctx, path_fn, draw, dx, dy, a=1.0, rough=None):
    """draw() inside a shape, then take away what a copy of the shape moved by (dx, dy) user units covers: what is
    left is the shape's rim on the far side (a comb of shading, a second tone). rough: (amp, wave, seed) of the cut."""
    ctx.save()
    ctx.new_path(); path_fn(); ctx.clip()
    ctx.push_group()
    draw()
    ctx.set_operator(cairo.OPERATOR_DEST_OUT)
    ctx.translate(dx, dy)
    ctx.new_path(); path_fn()
    if rough:
        _rough(ctx, rough[0], wave=rough[1], step=max(2.5, rough[1] / 3), seed=rough[2])
    ctx.set_source_rgba(0, 0, 0, 1); ctx.fill()
    ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()


def _nicks(ctx, path_fn, col, n, box, seed, angle=-0.5, size=1.0):
    """short knife nicks scattered inside a shape (lens-shaped, pointed at both ends), all leaning one way"""
    x0, y0, x1, y1 = box
    u = _px(ctx)
    r = C.rnd(seed)
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    ctx.new_path()
    for _ in range(n):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        ln, wd, an = r.uniform(9, 24) * u * size, r.uniform(1.6, 3.4) * u * size, angle + r.uniform(-0.35, 0.35)
        ca, sa = math.cos(an), math.sin(an)
        ctx.move_to(x - ca * ln, y - sa * ln); ctx.line_to(x + sa * wd, y - ca * wd)
        ctx.line_to(x + ca * ln, y + sa * ln); ctx.line_to(x - sa * wd, y + ca * wd); ctx.close_path()
    C.fill(ctx, col)
    ctx.restore()


# ---------- linocut ----------
def _lino_slip(fill, px):
    """the few px a colour block prints off its key line: each ink has a direction of its own, from its colour"""
    a = (fill[0] * 5.1 + fill[1] * 9.7 + fill[2] * 3.3) * C.TAU
    return math.cos(a) * px, math.sin(a) * px


def _lino_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: key (px of the black key line, 4), cut (px between the strokes of a carved comb, 8), slip (px a colour
    prints off its key line, 2.5), facet (px of one knife cut along a curve, 22)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    small = min(x1 - x0, y1 - y0) * k                          # its lesser side in screen px
    sd = _seed(x0, y0)
    box = (x0, y0, x1, y1)

    def knife():
        ctx.new_path(); path_fn()
        if small > 16:
            f = opt('facet', 22.0) * _on(small, 14, 30)
            _rough(ctx, 1.2 * _on(small, 16, 30), wave=f * 2.2 + 9, step=f * 3 + 9, seed=sd, facet=f)
    wall = _on(share, 0.18, 0.32)                              # 0 a thing, 1 a cleared ground
    black = _far(fill, s.ink) < 0.1 or _lum(fill) < 0.035
    if black or wall > 0.99:
        knife(); C.fill(ctx, fill)
    else:                                                      # the colour block, pulled a little off register
        dx, dy = _lino_slip(fill, opt('slip', 2.5) * u * C.clamp(small / 50) * (1 - wall))
        ctx.save(); ctx.translate(dx, dy); knife(); C.fill(ctx, fill); ctx.restore()
    cut = opt('cut', 8.0)
    if wall > 0.01 and not _plate(fill):                       # a cleared ground keeps the ridges the gouge left
        tone = C.mixc(fill, s.paper, 0.5) if _lum(fill) < 0.3 else C.shade(fill, -0.2)
        for n, a in _sets(x0, y0):
            _nicks(ctx, knife, C.alpha(tone, a * wall), int(26 + 90 * min(share, 1.0)), box, n + 5, size=1.5)
    comb = _on(small, 34, 52) * (1 - wall)
    if comb > 0.01:                                            # a comb of tapering cuts: ink on the far side of a
        d = C.clamp(small * (0.1 if black else 0.2), 6, 12 if _plate(fill) else 30) * u    # colour, paper on the near side of black
        sg = -1 if black else 1
        col = s.paper if black else s.ink
        gap = cut * C.clamp(small / 150, 0.75, 1.5)
        for reach, wide in ((1.0, 0.3), (0.55, 0.52)):         # each stroke is thick at the edge, thin at its tip
            _rim(ctx, knife, lambda: hatch(ctx, path_fn, col, gap=gap, lw=gap * wide, angle=0.785, a=1.0, wander=0.6,
                                           seed=sd, box=box),
                 -sg * d * reach, -sg * d * reach, a=comb, rough=(d / u * 0.28 * reach, gap * 2.6, sd + 9))
    if outline and not black:
        key = (opt('key', 4.0) if lw is None else C.clamp(lw, 2.5, 6.0)) * C.clamp(small / 34, 0.45, 1.0)
        knife(); C.stroke(ctx, s.ink, key * u * k ** 0.5)


def _lino_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    C.stroke(ctx, S().col(col) if col is not None else S().ink, look.plain(look.line_w, ctx, opt('key', 4.0) if lw is None else lw))


def _lino_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type cut in the block: the colour over a black key printed a little off, a highlight carved inside"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.ink
    d = max(1.5, size * 0.045)
    if shadow and _far(col, st.ink) > 0.1:
        ctx.new_path(); C.text_path(ctx, s, x + d, y + d, size, fname, align, track, per_char); C.fill(ctx, st.ink)
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    if size >= 56:
        e = size * 0.05
        ctx.save(); ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char); ctx.clip()
        ctx.new_path(); C.text_path(ctx, s, x + e, y + e, size, fname, align, track, per_char)
        C.stroke(ctx, st.paper if _lum(col) < 0.6 else st.ink, max(1.3, size * 0.017))
        ctx.restore()
    return w


def _lino_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the bare paper, with the stray ridges a gouge leaves in a cleared ground, thicker toward the edges"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else C.mixc(base, s.ink if _lum(base) > 0.3 else s.paper, 0.55)
        r = C.rnd(31)
        ctx.new_path()
        for _ in range(520):
            x, y = r.uniform(0, C.W), r.uniform(0, C.H)
            edge = max(abs(x / C.W - 0.5), abs(y / C.H - 0.5)) * 2          # 0 in the middle, 1 at the frame
            ln, wd, an = r.uniform(8, 22), r.uniform(1.5, 3.2), -0.5 + r.uniform(-0.3, 0.3)
            if r.random() > edge ** 3.2:
                continue
            ca, sa = math.cos(an), math.sin(an)
            ctx.move_to(x - ca * ln, y - sa * ln); ctx.line_to(x + sa * wd, y - ca * wd)
            ctx.line_to(x + ca * ln, y + sa * ln); ctx.line_to(x - sa * wd, y + ca * wd); ctx.close_path()
        C.fill(ctx, mark)


# ---------- torn-paper collage ----------
def _torn_print(ctx, path_fn, fill, kind, box, share, sets, on=1.0):
    """the print on a piece of paper: 1 dots, 2 stripes, 3 squares, 4 flecks, in a tone of the paper's own colour"""
    x0, y0, x1, y1 = box
    u = _px(ctx)
    k = opt('print', 0.5) * on
    tone = C.alpha(C.shade(fill, -0.22) if _lum(fill) > 0.2 else C.mixc(fill, _W, 0.3), k)
    step = 15.0 * (1 + 2.4 * math.sqrt(max(share, 0.0))) * u
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    ctx.new_path()
    nx, ny = int((x1 - x0) / step) + 2, int((y1 - y0) / step) + 2
    if kind == 1:
        for j in range(ny):
            for i in range(nx):
                ctx.new_sub_path(); ctx.arc(x0 + (i + (0.5 if j % 2 else 0)) * step, y0 + j * step, step * 0.2, 0, C.TAU)
        C.fill(ctx, tone)
    elif kind == 2:
        for j in range(ny * 2 + 2):
            ctx.rectangle(x0 - step, y0 + j * step * 0.62, x1 - x0 + 2 * step, step * 0.2)
        C.fill(ctx, tone)
    elif kind == 3:
        w = max(1.2 * u, step * 0.07)
        for i in range(nx):
            ctx.rectangle(x0 + i * step, y0 - step, w, y1 - y0 + 2 * step)
        for j in range(ny):
            ctx.rectangle(x0 - step, y0 + j * step, x1 - x0 + 2 * step, w)
        C.fill(ctx, tone)
    else:
        n = int(min(260, (x1 - x0) * (y1 - y0) / (step * step) * 1.6))
        for seed, on in sets:
            r = C.rnd(seed)
            ctx.new_path()
            for _ in range(n):
                x, y, a, ln = r.uniform(x0, x1), r.uniform(y0, y1), r.uniform(0, C.TAU), r.uniform(0.2, 0.55) * step
                ctx.move_to(x, y); ctx.line_to(x + math.cos(a) * ln, y + math.sin(a) * ln)
            C.stroke(ctx, C.alpha(tone, tone[3] * on), max(1.2 * u, step * 0.07))
    ctx.restore()


def _tape(ctx, x, y, rot, ln, wd, col):
    """a strip of sticky tape, see-through, its two short ends cut with pinking teeth"""
    with C.at(ctx, x, y, rot=rot):
        ctx.new_path()
        t = wd / 4
        pts = [(-ln / 2, -wd / 2), (ln / 2, -wd / 2)]
        pts += [(ln / 2 + (t * 0.8 if i % 2 else 0), -wd / 2 + i * t / 2) for i in range(1, 8)] + [(ln / 2, wd / 2), (-ln / 2, wd / 2)]
        pts += [(-ln / 2 - (t * 0.8 if i % 2 else 0), wd / 2 - i * t / 2) for i in range(1, 8)]
        C.poly(ctx, pts)
        C.src(ctx, C.alpha(col, 0.66)); ctx.fill_preserve()
        C.stroke(ctx, C.alpha(C.shade(col, -0.3), 0.3), wd * 0.05)
        ctx.new_path(); ctx.rectangle(-ln / 2, -wd / 2 + wd * 0.12, ln, wd * 0.14)
        C.fill(ctx, C.alpha(_W, 0.3))


def _torn_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: rip (px the torn edge wanders, 3), rim (px of the paper's white core at a torn edge, 3.5), lift (px the
    shadow falls, 5), print (0..1 strength of the printed papers, 0.5), tape (0 or 1: tape on the cards, 1)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    sd = _seed(x0, y0)
    rip = opt('rip', 3.0) * C.clamp(small / 70, 0.22, 1.0) * _on(small, 7, 20)
    fibre = _on(share, 0.36, 0.24)

    def tear(seed=sd, fine=True):
        ctx.new_path(); path_fn()
        if small > 9:
            _rough(ctx, rip, wave=26, step=6.5, seed=seed)                 # the way the tear wanders
            if fine and fibre > 0.01:
                _rough(ctx, rip * 0.42 * fibre, wave=6.5, step=3.2, seed=seed + 4)   # and the fibres along it
    plate = _plate(fill)
    lie = _on(share, 0.7, 0.5) * _on(small, 7, 16)                       # a piece laid on the sheet, not the sheet itself
    if lie > 0.01:
        if shadow:
            f = C.RS * k ** 0.5 * shadow_k
            lift = opt('lift', 5.0) * C.clamp(small / 60, 0.4, 1.0)
            dx, dy = ctx.device_to_user_distance(lift * 0.5 * f, lift * f)
            ctx.save(); ctx.translate(dx, dy); tear(fine=False)
            C.src(ctx, C.alpha(s.shadow_color, 0.1 * lie)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(lift * 1.2 * u); ctx.stroke_preserve(); ctx.fill_preserve()
            C.src(ctx, C.alpha(s.shadow_color, 0.14 * lie)); ctx.fill()
            ctx.restore()
        rim = opt('rim', 3.5) * C.clamp(small / 70, 0.3, 1.0) * lie * u        # the white core of the sheet, where it tore
        ctx.save(); ctx.translate(-rim * 0.3, -rim * 0.3); tear(sd + 11)
        C.src(ctx, C.mixc(s.paper, _W, 0.6)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(rim * 2); ctx.stroke_preserve(); ctx.fill()
        ctx.restore()
    tear(); C.fill(ctx, fill)
    kind = 0
    if not plate and _far(fill, s.ink) > 0.1 and small > 24:
        near = [i for i, n in enumerate(('primary', 'secondary', 'accent', 'soft', 'muted')) if _far(fill, s.col(n)) < 0.03]
        kind = (near[0] if near else int((fill[0] * 3 + fill[1] * 5 + fill[2] * 7) * 23)) % 5
    if kind:
        _torn_print(ctx, tear, fill, kind, (x0, y0, x1, y1), share, _sets(x0, y0), _on(small, 24, 44))
    on = _on(small, 180, 230) * _on(share, 0.6, 0.45)
    if plate and opt('tape', 1) and on > 0.01 and _boxy(ctx, path_fn, x0, y0, x1, y1):
        ln = C.clamp(small * 0.3, 80, 130) * u * on
        col = C.mixc(s.accent, s.paper, 0.45)
        _tape(ctx, x0 + ln * 0.12, y0 + ln * 0.12, -0.785 + 0.12, ln, ln * 0.3, col)
        _tape(ctx, x1 - ln * 0.12, y0 + ln * 0.12, 0.785 - 0.08, ln, ln * 0.3, col)


def _torn_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type cut out with its margin: a ragged border of white paper round the letters, a soft shadow under it"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.paper) < 2.2:
        col = st.ink
    u = _px(ctx)
    m = max(4.0 * u, size * 0.11)

    def margin(seed):
        ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char)
        _rough(ctx, max(1.0, size * 0.018) / u * u, wave=18, step=6, seed=seed)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(m * 2)
    if size >= 44:
        if shadow:
            ctx.save(); ctx.translate(m * 0.2, m * 0.38); margin(3)
            C.src(ctx, C.alpha(st.shadow_color, 0.2)); ctx.stroke_preserve(); ctx.fill(); ctx.restore()
        margin(3)
        C.src(ctx, C.mixc(st.paper, _W, 0.6)); ctx.stroke_preserve(); ctx.fill()
    elif _style.contrast(col, st.bg) < 2.2:
        col = st.ink
    return C.text(ctx, s, x, y, size, col, fname, align, track, per_char)


def _torn_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a sheet of squared paper with two torn pieces laid on it: a band along the bottom, a corner at the top right"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else C.mixc(base, s.secondary, 0.16)
        step = 48
        ctx.new_path()
        for i in range(-2, C.W // step + 3):
            ctx.rectangle(i * step, -300, 2, C.H + 600)
        for j in range(-2, C.H // step + 3):
            ctx.rectangle(-300, j * step, C.W + 600, 2)
        C.fill(ctx, mark)
        W, H = C.W, C.H
        sway = math.sin(t * 0.35) * 3                          # the loose pieces breathe a little, as if under a fan
        for pts, name, kk, dy in (([(-60, H * 0.76), (W * 0.3, H * 0.8), (W * 0.62, H * 0.74), (W + 60, H * 0.79), (W + 60, H + 60), (-60, H + 60)], 'soft', 0.55, sway),
                                  ([(W * 0.74, -60), (W + 60, -60), (W + 60, H * 0.44), (W * 0.9, H * 0.2)], 'accent', 0.5, -sway)):
            piece = C.mixc(base, s.col(name), kk)
            for dxy, c, seed, line in (((5, 8 + dy), C.alpha(s.shadow_color, 0.16), 5, 6), ((-2, -2 + dy), C.mixc(s.paper, _W, 0.6), 9, 9), ((0, dy), piece, 5, 0)):
                ctx.save(); ctx.translate(*dxy); ctx.new_path(); C.poly(ctx, pts)
                _rough(ctx, 7, wave=46, step=9, seed=seed); _rough(ctx, 2.6, wave=8, step=3.5, seed=seed + 2)
                C.src(ctx, c)
                if line:
                    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(line); ctx.stroke_preserve()
                ctx.fill(); ctx.restore()


# ---------- isometric blocks ----------
def _block_tones(fill):
    """(top, side) of a slab: its lit top and its far side, from the colour of its face"""
    l = _lum(fill)
    if l < 0.07:
        return C.mixc(fill, _W, 0.34), C.mixc(fill, _W, 0.15)
    if l > 0.72:
        return C.shade(fill, -0.09), C.shade(fill, -0.26)
    return C.mixc(fill, _W, 0.42), C.shade(fill, -0.32)


def _extrude(ctx, path_fn, depth, top, side):
    """the walls of a shape pushed `depth` screen px back, up and to the right (opt angle, 30 degrees): one flat
    piece for every stretch of its edge that faces that way, toned from `top` to `side` by the way it faces.
    Returns those stretches of edge, [(x0, y0, x1, y1)] in device px."""
    ang = math.radians(opt('angle', 30.0))
    vx, vy = math.cos(ang) * depth * C.RS, -math.sin(ang) * depth * C.RS
    vl = math.hypot(vx, vy)
    tol = ctx.get_tolerance(); ctx.set_tolerance(0.35)
    ctx.new_path(); path_fn()
    subs = _flat(ctx)
    ctx.set_tolerance(tol)
    dev = [[ctx.user_to_device(*p) for p in pts] for pts, _ in subs]
    ctx.save(); ctx.identity_matrix(); ctx.new_path()
    for pts in dev:
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()
    front = []
    for pts in dev:
        if pts[0] != pts[-1]:
            pts = pts + [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            ex, ey = bx - ax, by - ay
            ln = math.hypot(ex, ey)
            if ln < 0.2:
                continue
            nx, ny = ey / ln, -ex / ln
            d = nx * vx + ny * vy
            if d < 0:
                nx, ny, d = -nx, -ny, -d
            if d < 0.05 * vl:
                continue
            if not ctx.in_fill((ax + bx) / 2 + nx * 0.9, (ay + by) / 2 + ny * 0.9):      # the open side of the edge
                front.append((ax, ay, bx, by, nx, ny))
    ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(0.9)
    for ax, ay, bx, by, nx, ny in front:
        up = C.clamp(-ny)                                       # 1 on a top, 0 on a side wall
        c = C.mixc(side, top, up * up * (3 - 2 * up)) if ny <= 0 else C.shade(side, -0.12 * ny)
        ctx.new_path(); ctx.move_to(ax, ay); ctx.line_to(bx, by); ctx.line_to(bx + vx, by + vy); ctx.line_to(ax + vx, ay + vy)
        ctx.close_path(); C.src(ctx, c); ctx.fill_preserve(); ctx.stroke()
    ctx.restore()
    return [f[:4] for f in front]


def _blocks_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: depth (px a slab goes back, 16), angle (degrees it goes back at, 30), edge (0..1 the light line where a
    face meets its top, 0.5), cast (0..1 strength of the flat shadow a slab throws, 0.14)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    k = _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    depth = min(opt('depth', 16.0), small * 0.3) * k ** 0.5 * _on(share, 0.55, 0.38)
    edges = []
    if depth >= 1.2:
        cast = opt('cast', 0.14)
        cast *= _on(small, 30, 50)
        if shadow and cast > 0.002:                             # its flat shadow on what is behind it
            ang = math.radians(opt('angle', 30.0))
            dx, dy = ctx.device_to_user_distance((math.cos(ang) + 0.5) * depth * C.RS * shadow_k, (0.8 - math.sin(ang)) * depth * C.RS * shadow_k)
            ctx.save(); ctx.translate(dx, dy); ctx.new_path(); path_fn()
            C.src(ctx, C.alpha(s.shadow_color, cast * 0.45)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(depth * 0.6 / k); ctx.stroke_preserve(); ctx.fill_preserve(); ctx.fill()
            ctx.restore()
        edges = _extrude(ctx, path_fn, depth, *_block_tones(fill))
    ctx.new_path(); path_fn(); C.fill(ctx, fill)
    e = opt('edge', 0.5)
    if edges and e and outline and _lum(fill) < 0.8:
        ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
        ctx.identity_matrix(); ctx.new_path()
        for ax, ay, bx, by in edges:
            ctx.move_to(ax, ay); ctx.line_to(bx, by)
        C.stroke(ctx, C.alpha(_W, e), max(1.0, 2.6 * C.RS))
        ctx.restore()


def _blocks_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type as solid letters: the face in its colour, the tops lit, the sides dark, pushed back at 30 degrees"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 1.6:
        col = st.ink
    if size >= 40:
        top, side = _block_tones(col)
        _extrude(ctx, lambda: C.text_path(ctx, s, x, y, size, fname, align, track, per_char), max(2.0, size * 0.12) * _k(ctx) ** 0.5,
                 top, C.mixc(side, st.ink, 0.35))
    return C.text(ctx, s, x, y, size, col, fname, align, track, per_char)


def _blocks_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """isometric paper: fine lines at 30 and 150 degrees and upright, drifting slowly along one of them"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        mark = s.col(tint) if tint is not None else C.mixc(base, s.ink if _lum(base) > 0.3 else s.paper, 0.09)
        step = 78.0
        tn = math.tan(math.radians(30))
        gap = step / math.cos(math.radians(30))                # the upright distance between two slanted lines
        o = (t * drift[0] * 0.4) % step
        ctx.new_path()
        n = int((C.H + C.W * tn) / gap) + 3
        for i in range(-2, n):
            y = i * gap - o * tn * 2
            ctx.move_to(-40, y + 40 * tn); ctx.line_to(C.W + 40, y - (C.W + 40) * tn)          # rising to the right
            y = i * gap - C.W * tn
            ctx.move_to(-40, y - 40 * tn); ctx.line_to(C.W + 40, y + (C.W + 40) * tn)          # falling to the right
        for i in range(-1, int(C.W / step) + 3):
            ctx.move_to(i * step - o, -40); ctx.line_to(i * step - o, C.H + 40)
        C.stroke(ctx, mark, 2.0, cap_round=False)


# ---------- airbrushed chrome ----------
def _chrome_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: shine (0..1 how hard the mirror bands are, 0.85), rim (px of the bevel's light and dark lines, 2.2),
    glint (0 or 1: a star of light on mid-size shapes, 1), line (px of the dark edge that holds a shape, 1.6)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    w, h = x1 - x0, y1 - y0
    small = min(w, h) * k
    sd = _seed(x0, y0)
    plate, black = _plate(fill), _lum(fill) < 0.06
    sh = opt('shine', 0.85) * (0.3 if plate else 0.5 if black else 1.0)
    lite = lambda q: C.mixc(fill, _W, q * sh)
    dark = lambda q: C.shade(fill, -q * sh)

    def spray(x_0, y_0, x_1, y_1, stops, a):
        ctx.new_path(); path_fn()
        ctx.set_source(C.lgrad(x_0, y_0, x_1, y_1, [(p, C.alpha(c, a)) for p, c in stops])); ctx.fill()
    wall = _on(share, 0.32, 0.48)                              # a wall, a floor: sprayed from dark to light, no mirror
    mirror = 0.0 if plate else _on(small, 72, 96) * (1 - wall)
    tall = 0.0 if plate else _on(h / max(w, 1e-6), 1.0, 1.25)
    if mirror < 0.99:                                          # a rod, a pill, a card: a soft tube of light across it
        spray(0, y0, 0, y1, [(0, lite(0.5)), (0.42, fill), (1, dark(0.42))], 1.0)
        if tall > 0.01:
            spray(x0, 0, x1, 0, [(0, dark(0.2)), (0.3, lite(0.6)), (0.55, fill), (1, dark(0.5))], tall)
    if wall > 0.01:
        spray(0, y0, 0, y1, [(0, C.shade(fill, -0.22)), (0.6, fill), (1, C.mixc(fill, _W, 0.1))], wall)
    if mirror > 0.01:                                          # a mirror: sky above a horizon, the ground under it
        spray(0, y0, 0, y1, [(0, lite(0.12)), (0.5, lite(0.95)), (1, lite(0.95))], mirror)
        ym, amp, ph = y0 + h * 0.52, h * 0.045, sd * 60        # what it mirrors slides along it as it moves
        ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
        ctx.new_path(); ctx.move_to(x0 - 2, y1 + 2); ctx.line_to(x0 - 2, ym + amp * math.sin(ph))
        for i in range(1, 25):
            q = i / 24
            ctx.line_to(x0 + w * q, ym + amp * math.sin(ph + q * 5.2) + amp * 0.5 * math.sin(ph * 2 + q * 11))
        ctx.line_to(x1 + 2, y1 + 2); ctx.close_path()
        warm = C.mixc(fill, s.col('glow') if 'glow' in s.colors else _W, 0.55 * sh)
        ground = ((0, dark(0.78)), (0.5, fill), (1, C.mixc(warm, _W, 0.25 * sh)))
        ctx.set_source(C.lgrad(0, ym - amp, 0, y1, [(p, C.alpha(c, mirror)) for p, c in ground])); ctx.fill()
        ctx.restore()
    if wall > 0.99:
        return
    rim = opt('rim', 2.2) * C.clamp(small / 60, 0.35, 1.0) * u
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()           # the bevel: light along the top left, dark opposite
    for dx, c in ((-1, C.alpha(C.shade(fill, -0.7), 0.5)), (1, C.alpha(_W, 0.75 if not plate else 0.9))):
        ctx.save(); ctx.translate(dx * rim, dx * rim); ctx.new_path(); path_fn()
        C.stroke(ctx, C.alpha(c, c[3] * (1 - wall)), rim * 1.5); ctx.restore()
    ctx.restore()
    if outline:
        ctx.new_path(); path_fn()
        C.stroke(ctx, C.alpha(C.shade(fill, -0.82), 0.9 * (1 - wall)), (opt('line', 1.6) if lw is None else min(lw, 2.5)) * u)
    star = _on(small, 104, 134) * _on(share, 0.36, 0.24)
    if opt('glint', 1) and star > 0.02 and not plate:
        _glint(ctx, x0 + w * 0.27, y0 + h * 0.2, C.clamp(small * 0.17, 12, 34) * u * star * (0.82 + 0.18 * math.sin(C.T * 1.9 + sd * 36)))


def _glint(ctx, x, y, r, a=0.95):
    """a star of light: a soft round bloom and four fine rays"""
    g = cairo.RadialGradient(x, y, 0, x, y, r * 0.7)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.85 * a); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.new_path(); ctx.arc(x, y, r * 0.7, 0, C.TAU); ctx.set_source(g); ctx.fill()
    ctx.new_path()
    for ca, sa, ln in ((1, 0, 1.6), (0, 1, 1.6), (0.707, 0.707, 0.7), (0.707, -0.707, 0.7)):
        wd = r * 0.07
        ctx.move_to(x - ca * r * ln, y - sa * r * ln); ctx.line_to(x + sa * wd, y - ca * wd)
        ctx.line_to(x + ca * r * ln, y + sa * r * ln); ctx.line_to(x - sa * wd, y + ca * wd); ctx.close_path()
    C.fill(ctx, C.alpha(_W, a))


def _chrome_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type in chrome: a sky down to a bright horizon, the dark ground under it, a dark edge, a star of light"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.paper
    if size < 44:
        return C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    o = max(2.0, size * 0.09)
    edge = C.shade(st.bg, -0.6) if _lum(st.bg) > 0.2 else C.mixc(st.bg, (0, 0, 0, 1), 0.6)
    if shadow:
        ctx.new_path(); C.text_path(ctx, s, x + o * 0.5, y + o * 0.9, size, fname, align, track, per_char)
        C.stroke(ctx, C.alpha(edge, 0.55), o * 1.4)
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char, outline=(o, edge))
    ctx.save(); ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char); ctx.clip()
    top, hz = y - size * 1.04, y - size * 0.46
    sky = C.mixc(col, st.secondary, 0.55)
    ctx.set_source(C.lgrad(0, top, 0, hz, [(0, C.shade(sky, -0.25)), (0.55, C.mixc(sky, _W, 0.45)), (1, C.mixc(col, _W, 0.96))]))
    ctx.rectangle(x - 4000, top - size, 8000, hz - top + size); ctx.fill()
    ctx.set_source(C.lgrad(0, hz, 0, y + size * 0.06, [(0, C.shade(col, -0.72)), (0.55, col), (1, C.mixc(col, _W, 0.7))]))
    ctx.rectangle(x - 4000, hz, 8000, size * 2); ctx.fill()
    ctx.new_path(); C.text_path(ctx, s, x + size * 0.02, y + size * 0.035, size, fname, align, track, per_char)
    C.stroke(ctx, C.alpha(_W, 0.85), max(1.2, size * 0.022))
    ctx.restore()
    if size >= 70 and not per_char:
        x0 = x - w / 2 if align == 'c' else (x - w if align == 'r' else x)
        _glint(ctx, x0 + w * 0.07, y - size * 0.9, size * (0.26 + 0.04 * math.sin(C.T * 2.1)))
    return w


def _chrome_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a studio sweep sprayed with an airbrush: dark above, a soft band of light at the horizon, a pool of light that
    drifts on the floor, a few far glints"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix()
        H = C.H * C.RS
        top = C.shade(base, -0.5) if _lum(base) < 0.4 else C.shade(base, -0.12)
        hz = C.mixc(base, s.secondary, 0.26) if _lum(base) < 0.4 else C.mixc(base, _W, 0.5)
        ctx.set_source(C.lgrad(0, 0, 0, H, [(0, top), (0.56, base), (0.7, hz), (0.74, C.shade(base, -0.3) if _lum(base) < 0.4 else base), (1, top)]))
        ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        c = s.col(tint) if tint is not None else s.primary
        x, y = C.W * (0.5 + 0.2 * math.sin(t * 0.13)), C.H * 0.86
        ctx.save(); ctx.translate(x, y); ctx.scale(C.W * 0.5, C.H * 0.16)
        g = cairo.RadialGradient(0, 0, 0, 0, 0, 1)
        g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.3); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
        ctx.set_source(g); ctx.arc(0, 0, 1, 0, C.TAU); ctx.fill(); ctx.restore()
        r = C.rnd(17)
        for i in range(9):
            gx, gy, gr = r.uniform(0.04, 0.96) * C.W, r.uniform(0.05, 0.5) * C.H, r.uniform(5, 12)
            _glint(ctx, gx, gy, gr * (0.7 + 0.3 * math.sin(t * (0.8 + i * 0.17) + i * 2.4)), a=0.55)


# ---------- gouache ----------
def _dry(ctx, box, upright, grow, keep, seed):
    """add to the path the gaps a brush leaves as it runs dry: thin strips across a box (pushed out by `grow`),
    about a share `keep` of them, along the stroke (level, or upright)"""
    x0, y0, x1, y1 = box
    u = _px(ctx)
    p = 4.2 * u
    a0, a1 = (x0, x1) if upright else (y0, y1)
    n = int((a1 - a0) / p) + 2
    for i in range(-1, n):
        v = C.noise1(i * 1.7, seed) * 0.5 + 0.5 + 0.25 * C.noise1(i * 0.31, seed + 3)
        if v > keep:
            continue
        th = p * (0.35 + 0.5 * abs(C.noise1(i * 2.3, seed + 7)))
        if upright:
            ctx.rectangle(a0 + i * p, y0 - grow, th, y1 - y0 + 2 * grow)
        else:
            ctx.rectangle(x0 - grow, a0 + i * p, x1 - x0 + 2 * grow, th)


def _dry_ends(ctx, path, box, upright, reach, seed, a=1.0):
    """rub out of what was just painted (inside a group) the gaps a brush leaves as it runs dry: along about a third
    of its hairs the paint stops short of the stroke's end, each by its own length, most a little and a few far.
    A level stroke ends on the right, an upright one at the top. path: the shape, copied."""
    x0, y0, x1, y1 = box
    u = _px(ctx)
    a0, a1 = (x0, x1) if upright else (y0, y1)
    r = C.rnd(seed)
    ctx.save()
    ctx.set_operator(cairo.OPERATOR_DEST_OUT); ctx.set_source_rgba(0, 0, 0, a)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    pos = a0 - 2 * u
    while pos < a1 + 2 * u:
        th = r.uniform(1.8, 4.6) * u
        q = r.random()
        if r.random() < 0.36:
            for e, t0, t1 in ((reach * q ** 1.7, 0.0, 1.0), (reach * q ** 1.7 * 1.7, 0.3, 0.7)):      # a gap narrows as it goes in
                ctx.save(); ctx.new_path()
                if upright:
                    ctx.rectangle(pos + th * t0, y0 - 9 * u, th * (t1 - t0), y1 - y0 + 18 * u)
                else:
                    ctx.rectangle(x0 - 9 * u, pos + th * t0, x1 - x0 + 18 * u, th * (t1 - t0))
                ctx.clip()
                ctx.new_path(); ctx.rectangle(x0 - 99 * u, y0 - 99 * u, x1 - x0 + 198 * u, y1 - y0 + 198 * u)
                ctx.translate(0 if upright else -e, e if upright else 0)
                ctx.append_path(path); ctx.fill()
                ctx.restore()
        pos += th
    ctx.restore()


def _gouache_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: streak (0..1 how strongly the brush shows in a fill, 0.5), dry (px the paint stops short where the
    brush ran dry, at the end of a stroke, 20), tone (0..1 strength of the second tone painted on the far side, 0.5)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    w, h = x1 - x0, y1 - y0
    small = min(w, h) * k
    sd = _seed(x0, y0)
    box = (x0, y0, x1, y1)
    up = _on(h / max(w, 1e-6), 1.35, 1.65)                       # 0 painted in level strokes, 1 in upright ones
    plate = _plate(fill)

    def shape():
        ctx.new_path(); path_fn()
        if small > 10:
            _rough(ctx, 1.5 * C.clamp(small / 80, 0.4, 1.0) * _on(small, 10, 26), wave=70, step=12, seed=sd)
    reach = min(opt('dry', 20.0) * (0.6 if plate else 1.0), small * 0.3) * u * _on(share, 0.55, 0.35)
    reach *= _on(reach, 1.5 * u, 4 * u)
    dry = reach > 0.3 * u
    if dry:                                                     # painted on a sheet of its own, so the gaps are bare
        ctx.save(); ctx.new_path(); ctx.rectangle(x0 - 4 * u, y0 - 4 * u, w + 8 * u, h + 8 * u); ctx.clip()
        ctx.push_group()
    shape()
    path = ctx.copy_path()
    C.fill(ctx, fill)
    st = opt('streak', 0.5) * (0.5 if plate else 1.0)
    dk = C.shade(fill, -0.13) if _lum(fill) > 0.06 else C.mixc(fill, _W, 0.1)
    lt = C.mixc(fill, _W, 0.16)
    if small > 8 and st:
        big = 1 + 2.2 * math.sqrt(max(share, 0.0))
        for an, a in ((0.0, 1 - up), (1.5708, up)):
            a *= st * _on(small, 8, 20)
            if a > 0.004:
                hatch(ctx, shape, dk, gap=13 * big, lw=6.5 * big, angle=an + 0.02, a=0.62 * a, wander=1.2, seed=sd, box=box)
                hatch(ctx, shape, lt, gap=19 * big, lw=4.0 * big, angle=an - 0.015, a=0.6 * a, wander=1.4, seed=sd + 13, box=box)
    tn = opt('tone', 0.5) * _on(small, 36, 56) * _on(share, 0.55, 0.35)
    if tn > 0.004 and not plate:                               # the far side, painted over in a second, darker tone
        d = C.clamp(small * 0.17, 7, 34) * u
        deep = C.shade(fill, -0.3) if _lum(fill) > 0.06 else C.mixc(fill, _W, 0.2)
        _rim(ctx, shape, lambda: (ctx.new_path(), ctx.rectangle(x0 - 9, y0 - 9, w + 18, h + 18), C.fill(ctx, deep)),
             d, -d * 0.8, a=tn * 1.1, rough=(d / u * 0.3, 7.0, sd + 21))
    if dry:
        for n, a in _sets(x0, y0):
            for way, r in ((False, reach * (1 - up)), (True, reach * up)):
                if r > 0.3 * u:
                    _dry_ends(ctx, path, box, way, r, n, a)
        ctx.pop_group_to_source(); ctx.paint(); ctx.restore()


def _gouache_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type painted with a loaded brush: its colour, a darker tone down the far side, bristle gaps across it"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.paper if _lum(st.bg) < 0.4 else st.ink
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    if size >= 56:
        ctx.save(); ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char); ctx.clip()
        e = size * 0.07
        ctx.new_path(); C.text_path(ctx, s, x - e, y - e, size, fname, align, track, per_char)
        ctx.rectangle(x - 4000, y - size * 2, 8000, size * 3)
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); C.fill(ctx, C.alpha(C.shade(col, -0.24), 0.75)); ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        ctx.new_path(); _dry(ctx, (x - 3000, y - size * 1.2, x + 3000, y + size * 0.3), False, 0, 0.3, 5)
        C.fill(ctx, C.alpha(C.mixc(col, _W, 0.3), 0.35))
        ctx.restore()
    return w


def _gouache_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a ground laid in with a wide flat brush: level bands a little lighter and darker, bristle lines along them"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        r = C.rnd(41)
        y = -30.0
        while y < C.H + 30:
            bh = r.uniform(70, 150)
            q = r.uniform(-1, 1)
            c = C.shade(base, 0.05 * q) if q > 0 else C.shade(base, 0.06 * q)
            ctx.new_path(); ctx.rectangle(-60, y, C.W + 120, bh + 2); C.fill(ctx, c)
            for _ in range(int(bh / 16)):
                yy, x0, ln = y + r.uniform(0, bh), r.uniform(-200, C.W * 0.8), r.uniform(C.W * 0.15, C.W * 0.7)
                c2 = C.alpha(C.shade(base, -0.14) if r.random() < 0.6 else C.mixc(base, _W, 0.2), r.uniform(0.12, 0.3))
                th = r.uniform(3, 11)
                ctx.new_path(); C.rrect(ctx, x0, yy, ln, th, th / 2); C.fill(ctx, c2)
            y += bh


# ---------- woodblock print ----------
def _wood_grain(ctx, path_fn, col, box, seed, gap=7.0, a=0.4):
    """the board's grain showing in a printed colour: long, nearly level lines that lean together and apart, some
    strong, some faint. They hold on to the shape and never boil. gap = screen px between two lines."""
    x0, y0, x1, y1 = box
    u = _px(ctx)
    g = gap * u
    n = int((y1 - y0) / g) + 2
    segs = max(2, int((x1 - x0) / (40 * u)))
    ph = seed * 48
    ctx.save()
    ctx.new_path(); path_fn(); ctx.clip()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for band, (wide, strength) in enumerate(((0.9, 0.45), (1.4, 0.75), (2.1, 1.0))):
        ctx.new_path()
        for i in range(-2, n + 2):
            if (i * 7 + (i // 5) * 2) % 3 != band:
                continue
            for j in range(segs + 1):
                x = x0 + (x1 - x0) * j / segs
                sx = (x - x0) / u
                y = y0 + i * g + g * (1.5 * math.sin(sx / 240 + i * 0.15 + ph) + 0.8 * math.sin(sx / 93 - i * 0.1 + ph * 1.7))
                ctx.line_to(x, y) if j else ctx.move_to(x, y)
        ctx.set_line_width(wide * u)
        C.src(ctx, C.alpha(col, a * strength)); ctx.stroke()
    ctx.restore()


def _wood_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: grain (px between two lines of the board's grain, 7), fade (0..1 how deep the colour is graded from
    the top of a shape, 0.5), key (px of the key line, 2.6), swell (px the key line gains on its lower right, 2.2)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    sd = _seed(x0, y0)
    plate = _plate(fill)
    dark = _lum(fill) < 0.04
    ctx.new_path(); path_fn(); C.fill(ctx, fill)
    fade = opt('fade', 0.5) * _on(small, 20, 36)
    if fade > 0.004 and not plate and not dark:            # the colour wiped thin by hand: deep at the top
        deep = C.mixc(C.shade(fill, -0.3), s.secondary, 0.22)
        g = cairo.LinearGradient(0, y0, 0, y0 + (y1 - y0) * (0.62 - 0.2 * _on(share, 0.22, 0.38)))
        g.add_color_stop_rgba(0, deep[0], deep[1], deep[2], 0.85 * fade * 2)
        g.add_color_stop_rgba(0.45, deep[0], deep[1], deep[2], 0.3 * fade * 2)
        g.add_color_stop_rgba(1, deep[0], deep[1], deep[2], 0)
        ctx.save(); ctx.new_path(); path_fn(); ctx.clip(); ctx.set_source(g); ctx.paint(); ctx.restore()
    if small > 8:
        on = _on(small, 8, 20)
        gap = opt('grain', 7.0) * C.clamp(small / 120, 0.62, 1.25)
        if plate:
            _wood_grain(ctx, path_fn, C.shade(fill, -0.1), (x0, y0, x1, y1), sd, gap * 1.3, 0.3 * on)
        else:
            _wood_grain(ctx, path_fn, C.mixc(fill, s.paper, 0.6 if dark else 0.5), (x0, y0, x1, y1), sd, gap, (0.3 if dark else 0.5) * on)
    if outline:
        key = (opt('key', 2.6) if lw is None else C.clamp(lw, 1.6, 5.0)) * C.clamp(small / 40, 0.5, 1.0)
        line = s.ink if not dark else C.mixc(fill, s.paper, 0.35)
        d = opt('swell', 2.2) * C.clamp(small / 60, 0.3, 1.0) * u * _on(small, 14, 28)
        if d > 0.05 * u:                                   # the line swells where the shape turns from the light

            def body():
                ctx.new_path(); path_fn(); C.fill(ctx, line)
            _rim(ctx, path_fn, body, -d, -d)
        ctx.new_path(); path_fn(); C.stroke(ctx, line, key * u * k ** 0.5)


def _wood_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    C.stroke(ctx, S().col(col) if col is not None else S().ink, look.plain(look.line_w, ctx, opt('key', 2.6) if lw is None else lw))


def _wood_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """display type printed from the block: the colour graded darker toward its foot, the grain running through it"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.ink
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    if size >= 40:
        ctx.save(); ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char)
        x0, y0, x1, y1 = ctx.path_extents()
        ctx.clip()
        deep = C.shade(col, -0.38) if _lum(col) > 0.08 else C.mixc(col, st.paper, 0.3)
        g = cairo.LinearGradient(0, y0, 0, y1)
        g.add_color_stop_rgba(0.3, deep[0], deep[1], deep[2], 0)
        g.add_color_stop_rgba(1, deep[0], deep[1], deep[2], 0.9)
        ctx.set_source(g); ctx.paint()
        ctx.restore()

        def letters():
            C.text_path(ctx, s, x, y, size, fname, align, track, per_char)
        _wood_grain(ctx, letters, C.mixc(col, st.paper, 0.55), (x0, y0, x1, y1), 5, C.clamp(size / 16, 4.0, 7.0), 0.5)
    return w


def _wood_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """the sheet with a band of colour wiped across its top and a paler one along its foot, graded to nothing by
    hand, and the board's grain showing where the colour lies"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        top = s.col(tint) if tint is not None else s.secondary
        foot = s.accent
        if _lum(base) < 0.3:
            top, foot = C.mixc(base, s.paper, 0.4), C.mixc(base, s.accent, 0.5)
        for (ya, yb, c, a) in ((0, C.H * 0.3, top, 0.62), (C.H, C.H * 0.8, foot, 0.4)):
            g = cairo.LinearGradient(0, ya, 0, yb)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
            g.add_color_stop_rgba(0.5, c[0], c[1], c[2], a * 0.4)
            g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.rectangle(-40, min(ya, yb), C.W + 80, abs(yb - ya)); ctx.set_source(g); ctx.fill()

        def sheet():
            ctx.rectangle(-40, -40, C.W + 80, C.H + 80)
        _wood_grain(ctx, sheet, C.mixc(base, s.paper, 0.7), (-40, -40, C.W + 40, C.H + 40), 3, 9.0, 0.42)



# ---------- comic (a comic book page) ----------
def _comic_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: dots (0..1 strength of the Ben-Day shade on the side away from the light, 0.55), cell (px between dots,
    11), weight (0..1 how much heavier the ink line runs on the shadow side, 0.6)"""
    from . import comic
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    w, h = x1 - x0, y1 - y0
    small = min(w, h) * k
    lw_ = look.line_w(ctx, lw) if (outline and s.outline) else 0.0
    if lw_ > 0:
        ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, 2 * lw_)
        wt = opt('weight', 0.6) * lw_ * C.clamp(small / 40, 0.3, 1.0) * _on(share, 0.7, 0.5)
        if wt > 0.1 * u:           # the brush presses harder on the side away from the light
            ctx.save()
            ctx.new_path(); ctx.rectangle(x0 - w - 99 * u, y0 - h - 99 * u, 3 * w + 198 * u, 3 * h + 198 * u); path_fn()
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ctx.clip(); ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            ctx.translate(wt, wt); ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, 2 * lw_)
            ctx.restore()
    ctx.new_path(); path_fn(); C.fill(ctx, fill)
    dots = opt('dots', 0.55) * _on(small, 18, 34) * _on(share, 0.6, 0.4)
    if dots > 0.01:
        dc = C.shade(fill, -0.5) if _lum(fill) > 0.22 else C.mixc(fill, _W, 0.3)
        r = max(w, h)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        comic.dots(ctx, path_fn, dc, opt('cell', 11.0) * u, 0.0, grad=((cx - r * 0.05, cy - r * 0.05, 0.0),
                                                                     (x1, y1, 0.36 * dots)), a=0.9)


def _comic_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """skin in a comic: flat, with a few fine dots only along the far edge (a face full of dots reads as stubble)"""
    from . import comic
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    ctx.new_path(); path_fn(); C.fill(ctx, fill)
    r = max(x1 - x0, y1 - y0)
    if r / u > 30:
        comic.dots(ctx, path_fn, C.shade(fill, -0.35), opt('cell', 11.0) * 0.75 * u, 0.0,
                   grad=((x0 + (x1 - x0) * 0.62, y0 + (y1 - y0) * 0.62, 0.0), (x1, y1, 0.3 * opt('dots', 0.55))), a=0.8)


def _comic_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """cover lettering: the colour in a heavy ink outline over a hard ink drop to the lower right, all of it in a
    paper knock-out border, leaning forward a little"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 1.6 and col != st.ink:
        col = st.primary if _style.contrast(st.primary, st.bg) >= 1.6 else st.ink
    if col == st.ink or size < 34:
        return C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    o = max(3.0, size * 0.06)
    d = size * 0.07
    ctx.save()
    ctx.translate(x, y); ctx.transform(cairo.Matrix(1, 0, -0.12, 1, 0, 0)); ctx.translate(-x, -y)
    for ox, oy, wd, c in ((0, 0, o * 3.6, st.paper), (d, d, o * 3.6, st.paper), (d, d, o * 1.6, st.ink)):
        ctx.new_path(); C.text_path(ctx, s, x + ox, y + oy, size, fname, align, track, per_char)
        ctx.set_line_width(wd); ctx.set_line_join(cairo.LINE_JOIN_ROUND); C.src(ctx, c); ctx.stroke_preserve()
        if c == st.ink:
            ctx.fill()
        ctx.new_path()
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char, outline=(o * 1.6, st.ink))
    ctx.restore()
    return w


def _comic_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a printed page: the flat colour, and a field of big Ben-Day dots that swell from one corner to the other"""
    from . import comic
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        dc = s.col(tint) if tint is not None else (C.mixc(base, s.primary, 0.42) if _lum(base) > 0.45 else C.mixc(base, _W, 0.12))
        comic.dots(ctx, lambda: ctx.rectangle(-80, -80, C.W + 160, C.H + 160), dc, 26.0, 0.0,
                   grad=((C.W * 0.25, C.H * 0.1, 0.0), (C.W * 1.02, C.H * 1.02, 0.4)), a=0.55)


# ---------- synth (80s synthwave) ----------
def _synth_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: tube (px of the neon edge, 2.6), fade (0..1 how far a fill sinks toward the night at its foot, 0.45).
    A shape in the brand's 'floor' colour stays flat: the finish lays the grid floor on it"""
    from . import neon
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    if 'floor' in s.colors and _far(fill, s.colors['floor']) < 0.004:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    u = _px(ctx)
    night = s.colors.get('night', s.bg)
    deep = C.mixc(fill, night, opt('fade', 0.45) * (0.5 if _plate(fill) else 1.0))
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgba(0, *fill); g.add_color_stop_rgba(1, *deep)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()
    on = _on(share, 0.7, 0.5)
    if not outline or on < 0.01:
        return
    col = C.mixc(fill, _W, 0.3)
    if _style.contrast(col, s.bg) < 2.0:
        col = s.secondary
    neon.line(ctx, path_fn, col, w=(opt('tube', 2.6) if lw is None else min(lw, 3.5)) * u, glow=1.6, core=0.45,
              a=(0.85 - 0.35 * _on(share, 0.22, 0.38)) * on)


def _synth_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """skin under neon: lit cyan from one side and magenta from the other, plain in the middle; no tube and no rim
    (a line round the eyes and the mouth reads as make-up)"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    g = cairo.LinearGradient(x0, 0, x1, 0)
    for p, c in ((0, C.mixc(fill, s.secondary, 0.22)), (0.3, fill), (0.7, fill), (1, C.mixc(fill, s.primary, 0.22))):
        g.add_color_stop_rgba(p, *c)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()


def _synth_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """big type in chrome with a neon edge (neon.chrome, the 'title' font); smaller type as a lit tube of its colour"""
    from . import neon
    st = S()
    if size >= 70:
        neon.chrome(ctx, s, x, y, size, fname='title' if 'title' in C.FONTS else fname, align=align,
                    edge='primary' if fill in ('paper', 'chrome') else fill, track=max(track, 0.04))
        return C.text_w(s, size, 'title' if 'title' in C.FONTS else fname, max(track, 0.04))
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.paper
    for wd, a in ((size * 0.18, 0.12), (size * 0.08, 0.22)):
        ctx.new_path(); C.text_path(ctx, s, x, y, size, fname, align, track, per_char)
        C.src(ctx, C.alpha(col, a)); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(wd); ctx.stroke()
    return C.text(ctx, s, x, y, size, C.mixc(col, _W, 0.35), fname, align, track, per_char)


def _synth_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """opts: horizon (share of the height, 0.6), sun (px radius, 250). A night sky over a floor: stars, a striped sun
    sitting on the horizon, a neon mountain range, and the floor left flat in the brand's 'floor' colour, where the
    finish's grid_floor lays its glowing lines (so whatever stands on the floor hides the grid)"""
    from . import neon
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if col != 'bg' or (s.pattern if pattern is None else pattern) == 'none':
            return
        hz = C.H * opt('horizon', 0.6)
        neon.sky(ctx, t, 0.0, horizon=hz)
        r = opt('sun', 250.0)
        neon.sun(ctx, C.W / 2, hz - r * 0.62, r, t)            # high enough that its cut bands clear the peaks
        neon.mountains(ctx, hz + 2, t, seed=2, amp=r * 0.5, drift=4.0)
        C.rect(ctx, -600, hz, C.W + 1200, C.H - hz + 600, s.colors.get('floor', s.ink))
        neon.line(ctx, lambda: (ctx.move_to(-600, hz), ctx.line_to(C.W + 600, hz)), 'primary', 2.5, glow=2.4, a=0.9)



# ---------- charcoal (charcoal and chalk on toned paper) ----------
def _charcoal_shape(ctx, path_fn, small, sd):
    """the path as a stick of charcoal draws it: a little unsteady"""
    ctx.new_path(); path_fn()
    if small > 10:
        _rough(ctx, 1.1 * C.clamp(small / 70, 0.4, 1.0) * _on(small, 10, 26), wave=46, step=8, seed=sd)


def _chalk(s):
    """the white chalk of a toned-paper drawing: the brand's 'chalk', or its lightest colour"""
    return s.colors.get('chalk') or max(s.colors.values(), key=_lum)


def _charcoal_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: smudge (px the tone is rubbed out past its line, 7), hatch (0..1 the strokes on the side away from the
    light, 0.6), line (px of the charcoal contour, 3.2), chalk (0..1 white chalk on the lit side, 0.5)"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    w, h = x1 - x0, y1 - y0
    small = min(w, h) * k
    sd = _seed(x0, y0)
    shape = lambda: _charcoal_shape(ctx, path_fn, small, sd)
    sm = opt('smudge', 7.0) * u * C.clamp(small / 60, 0.3, 1.0)
    on = _on(share, 0.7, 0.5)
    if on > 0.01:
        for i, a in ((3, 0.07), (2, 0.1), (1, 0.16)):              # rubbed out past the line with a finger
            shape(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); C.stroke(ctx, C.alpha(fill, a * on), sm * i)
    shape(); C.fill(ctx, fill)
    if on < 0.01:
        return
    box = (x0, y0, x1, y1)
    hk = opt('hatch', 0.6)
    if hk and small > 12:                                           # strokes laid on the side away from the light
        d = C.clamp(small * 0.3, 5, 70) * u
        dark = C.mixc(fill, s.ink, 0.6)
        _rim(ctx, shape, lambda: hatch(ctx, shape, dark, gap=7.5, lw=2.3, angle=-1.1, a=0.8 * hk, wander=1.4,
                                       seed=sd, box=box), -d * 0.6, -d, a=on * _on(small, 12, 26))
    ck = opt('chalk', 0.5)
    if ck and small > 22 and _lum(fill) < 0.8:                      # white chalk lifted along the lit edge
        d = C.clamp(small * 0.16, 4, 30) * u
        _rim(ctx, shape, lambda: hatch(ctx, shape, _chalk(s), gap=8.5, lw=2.0, angle=-1.1, a=0.7 * ck, wander=1.4,
                                       seed=sd + 5, box=box), d * 0.7, d, a=on * _on(small, 22, 40))
    if outline:
        lw_ = (opt('line', 3.2) if lw is None else min(lw, 4.0)) * u * C.clamp(small / 40, 0.45, 1.0)
        line = C.mixc(fill, s.ink, 0.85)
        shape(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); C.stroke(ctx, C.alpha(line, 0.85 * on), lw_)
        ctx.save(); ctx.translate(1.4 * u, -0.9 * u)                # a second, lighter pass a hair off the first
        _charcoal_shape(ctx, path_fn, small, sd + 11); C.stroke(ctx, C.alpha(line, 0.35 * on), lw_ * 0.6)
        ctx.restore()


def _charcoal_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """skin in red chalk: rubbed soft, a few fine strokes on the far side, a contour in a deeper red, no charcoal
    hatching across the face"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    sd = _seed(x0, y0)
    shape = lambda: _charcoal_shape(ctx, path_fn, small, sd)
    for i, a in ((2, 0.08), (1, 0.14)):
        shape(); ctx.set_line_join(cairo.LINE_JOIN_ROUND); C.stroke(ctx, C.alpha(fill, a), opt('smudge', 7.0) * u * 0.6 * i)
    shape(); C.fill(ctx, fill)
    deep = C.mixc(fill, s.ink, 0.35)
    if small > 16:
        d = C.clamp(small * 0.22, 4, 30) * u
        _rim(ctx, shape, lambda: hatch(ctx, shape, deep, gap=8, lw=1.8, angle=-1.1, a=0.45, wander=1.2, seed=sd,
                                       box=(x0, y0, x1, y1)), -d * 0.6, -d, a=_on(small, 16, 32))
    if outline:
        shape(); C.stroke(ctx, C.alpha(deep, 0.8), opt('line', 3.2) * 0.7 * u * C.clamp(small / 40, 0.45, 1.0))


def _charcoal_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """lettering drawn with the stick: the words in their colour (charcoal where it would not show), a smudge of the
    same colour rubbed out round them"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 2.2:
        col = st.ink
    for wd, a in ((size * 0.16, 0.06), (size * 0.08, 0.1)):
        ctx.new_path(); C.text_path(ctx, s, x + size * 0.02, y + size * 0.02, size, fname, align, track, per_char)
        C.src(ctx, C.alpha(col, a)); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_width(wd); ctx.stroke()
    return C.text(ctx, s, x, y, size, col, fname, align, track, per_char)


def _charcoal_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a sheet of toned paper: its colour, a few broad smudges of charcoal and of chalk left from rubbing out, and the
    faint long strokes of a first layout"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        r = C.rnd(61)
        for i in range(7):
            c = s.ink if i % 2 else _chalk(s)
            x, y, rr = r.uniform(0, C.W), r.uniform(0, C.H), r.uniform(180, 520)
            g = cairo.RadialGradient(x, y, 0, x, y, rr)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.07 if i % 2 else 0.1); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.set_source(g); ctx.paint()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(5):
            x0, y0 = r.uniform(-100, C.W), r.uniform(0, C.H)
            an, ln = r.uniform(-0.25, 0.25), r.uniform(300, 900)
            ctx.new_path(); ctx.move_to(x0, y0)
            ctx.curve_to(x0 + ln * 0.33, y0 + math.sin(an) * ln * 0.33 + r.uniform(-20, 20),
                         x0 + ln * 0.66, y0 + math.sin(an) * ln * 0.66 + r.uniform(-20, 20), x0 + ln, y0 + math.sin(an) * ln)
            C.stroke(ctx, C.alpha(s.ink, 0.09), 2.2)


# ---------- clay (stop-motion plasticine) ----------
def _clay_shape(ctx, path_fn, small, sd, lump):
    """the path as a thumb leaves it in plasticine: lumpy, never quite straight"""
    ctx.new_path(); path_fn()
    if small > 8 and lump > 0:
        _rough(ctx, lump * C.clamp(small / 60, 0.3, 1.0) * _on(small, 8, 20), wave=58, step=9, seed=sd)


def _prints(ctx, shape, fill, box, n, seed, size=1.0, a=1.0):
    """thumbprints and tool marks pressed into clay: little fans of ridges, darker on one side of each ridge and
    catching the light on the other"""
    x0, y0, x1, y1 = box
    u = _px(ctx)
    r = C.rnd(seed)
    ctx.save(); shape(); ctx.clip()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(math.ceil(n)):                                  # n = 2.4: two marks and one at 0.4 of its strength
        q = a * min(1.0, n - i)
        dk, lt = C.alpha(C.shade(fill, -0.45), 0.16 * q), C.alpha(C.mixc(fill, _W, 0.5), 0.14 * q)
        cx, cy = r.uniform(x0 + (x1 - x0) * 0.15, x1 - (x1 - x0) * 0.15), r.uniform(y0 + (y1 - y0) * 0.15, y1 - (y1 - y0) * 0.15)
        a0 = r.uniform(0, C.TAU)
        span = r.uniform(1.6, 2.6)
        if r.random() < 0.3:                                       # a tool mark: one short curved groove
            rr = r.uniform(10, 22) * u * size
            for col, off in ((dk, 0.0), (lt, 1.2 * u)):
                ctx.new_path(); ctx.arc(cx + off, cy + off, rr, a0, a0 + span * 0.6)
                C.stroke(ctx, col, 2.2 * u * size)
            continue
        for j in range(4):                                         # a thumbprint: four ridges
            rr = (4.0 + j * 3.2) * u * size
            for col, off in ((dk, 0.0), (lt, 1.0 * u)):
                ctx.new_path(); ctx.arc(cx + off, cy + off, rr, a0, a0 + span)
                C.stroke(ctx, col, 1.3 * u * size)
    ctx.restore()


def _clay_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0, face=False):
    """opts: lump (px the edge wanders, 2.2), round (0..1 how strongly an edge turns away from the light, 0.6),
    prints (0..1 how many thumbprints and tool marks, 0.5), lift (px of the soft contact shadow, 7). A small shape is
    touched again every stop-motion frame (the brand's hand.boil): its lumps move a little, as an animated puppet's do"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, fill)
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    w, h = x1 - x0, y1 - y0
    small = min(w, h) * k
    press = 3 + (_tick() * 37 if share < 0.3 else 0)                # a puppet is touched between frames; the set is not
    sd = _seed(x0, y0) + press
    lump = opt('lump', 2.2) * (0.6 if face else 1.0)
    shape = lambda: _clay_shape(ctx, path_fn, small, sd, lump)
    on = _on(share, 0.6, 0.4)
    if shadow and on > 0.01:
        f = C.RS * k ** 0.5 * shadow_k
        lift, n = opt('lift', 7.0), 4
        for i in range(n, 0, -1):
            dx, dy = ctx.device_to_user_distance(lift * 0.4 * f, lift * f)
            ctx.save(); ctx.translate(dx, dy); shape()
            C.src(ctx, C.alpha(s.shadow_color, on * 0.26 / n * 1.2)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_line_width(10.0 * i / n * 2 * u * k ** 0.5); ctx.stroke_preserve(); ctx.fill()
            ctx.restore()
    shape(); C.fill(ctx, fill)
    on = _on(share, 0.7, 0.5)
    if on < 0.01:
        return
    rd = opt('round', 0.6) * on
    e = C.clamp(min(w, h) * 0.14, 1.5 * u, 12 * u)
    ctx.save(); shape(); ctx.clip()
    n = 6
    for i in range(1, n + 1):                                     # the edge turns away: darkest at the far side
        ctx.save(); ctx.translate(-e * 0.35, -e * 0.5); shape()
        C.stroke(ctx, C.alpha(C.shade(fill, -0.5), 0.1 * rd * 2 / n * 2.4), e * 2.8 * i / n); ctx.restore()
    gx, gy, gr = x0 + w * 0.34, y0 + h * 0.28, max(4 * u, min(w, h) * 0.42)
    g = cairo.RadialGradient(gx, gy, 0, gx, gy, gr)              # a broad, soft, waxy light: matte, not a gloss
    g.add_color_stop_rgba(0, 1, 1, 1, 0.2 * rd); g.add_color_stop_rgba(1, 1, 1, 1, 0)
    ctx.set_source(g); ctx.paint()
    ctx.restore()
    pk = opt('prints', 0.5) * (0.4 if face else 1.0)
    if pk and small > 18:
        cnt = C.clamp(w * h * k * k / (70 * 70) * pk, 1, 6)
        for n, a in _sets(x0, y0):
            _prints(ctx, shape, fill, (x0, y0, x1, y1), cnt, n + press, C.clamp(small / 90, 0.6, 1.2), a * on * _on(small, 18, 32))


def _clay_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """a clay face: smoother than the clothes (fewer prints, smaller lumps), its own soft light and contact shadow"""
    return _clay_block(ctx, path_fn, fill, shadow=shadow, outline=outline, lw=lw, shadow_k=shadow_k, face=True)


def _clay_title(ctx, s, x, y, size, fill='paper', fname='display', align='c', shadow=True, per_char=None, lw=None, track=0.0):
    """letters rolled out of plasticine: a soft contact shadow, the colour, the edge turning away, a waxy light"""
    st = S()
    col = st.col(fill)
    if _style.contrast(col, st.bg) < 1.8:
        col = st.primary if _style.contrast(st.primary, st.bg) >= 1.8 else st.ink
    path = lambda: C.text_path(ctx, s, x, y, size, fname, align, track, per_char)
    for i in range(3, 0, -1):
        ctx.new_path(); ctx.save(); ctx.translate(size * 0.025, size * 0.06); path(); ctx.restore()
        C.src(ctx, C.alpha(st.shadow_color, 0.12)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(size * 0.05 * i); ctx.stroke_preserve(); ctx.fill()
    w = C.text(ctx, s, x, y, size, col, fname, align, track, per_char)
    ctx.save(); ctx.new_path(); path(); ctx.clip()
    e = size * 0.05
    for i in range(1, 6):
        ctx.save(); ctx.translate(-e * 0.3, -e * 0.5); ctx.new_path(); path()
        C.stroke(ctx, C.alpha(C.shade(col, -0.5), 0.07), e * 2.4 * i / 5); ctx.restore()
    g = cairo.LinearGradient(0, y - size, 0, y)
    g.add_color_stop_rgba(0, 1, 1, 1, 0.22); g.add_color_stop_rgba(0.5, 1, 1, 1, 0)
    ctx.set_source(g); ctx.paint()
    ctx.restore()
    return w


def _clay_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(14, 8)):
    """a painted card behind a model set: lighter where the lamp falls, the paint a little mottled"""
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if (s.pattern if pattern is None else pattern) == 'none':
            return
        r = C.rnd(73)
        for i in range(9):
            c = C.mixc(base, _W, 0.5) if i % 2 else C.shade(base, -0.3)
            x, y, rr = r.uniform(0, C.W), r.uniform(0, C.H), r.uniform(200, 600)
            g = cairo.RadialGradient(x, y, 0, x, y, rr)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0.09); g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.set_source(g); ctx.paint()
        g = cairo.RadialGradient(C.W * 0.5, C.H * 0.38, 0, C.W * 0.5, C.H * 0.38, C.W * 0.62)
        g.add_color_stop_rgba(0, 1, 0.97, 0.9, 0.16); g.add_color_stop_rgba(1, 0, 0, 0, 0.12)
        ctx.set_source(g); ctx.paint()


# ---------- patent drawing ----------
def _patent_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: line (px, 2.6), gap (px between the ruled lines of a dark tone, 9). No colour: a tone is parallel lines, closer when it
    is darker, a small dark shape is solid ink, and the line is heavier low on the right"""
    s = S()
    fill = s.col(fill)
    if fill[3] < 0.999:
        ctx.new_path(); path_fn(); C.fill(ctx, C.alpha(C.mixc(s.bg, s.ink, 0.35), fill[3]))
        return
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    tone = C.clamp((_lum(s.bg) - _lum(fill)) / max(0.05, _lum(s.bg) - _lum(s.ink)))       # 0 the page .. 1 ink
    solid = _on(tone, 0.86, 0.95) * _on(share, 0.10, 0.05)
    ctx.new_path(); path_fn(); C.fill(ctx, C.mixc(s.paper if _plate(fill) else s.bg, s.ink, solid))
    a = _on(tone, 0.08, 0.2) * (1 - solid) * _on(share, 1.0, 0.7)
    if a > 0.01:
        gap = opt('gap', 9.0) * C.mix(2.4, 1.0, tone) * (1 + 1.2 * math.sqrt(max(share, 0)))
        hatch(ctx, path_fn, s.ink, gap=gap, lw=C.mix(1.0, 1.7, tone), a=0.72 * a, wander=0, angle=-0.785, box=(x0, y0, x1, y1))
        deep = _on(tone, 0.6, 0.8) * a
        if deep > 0.01:
            hatch(ctx, path_fn, s.ink, gap=gap, lw=1.2, a=0.5 * deep, wander=0, angle=0.785, box=(x0, y0, x1, y1))
    if outline:
        w = (opt('line', 2.6) if lw is None else C.clamp(lw, 1.6, 3.4)) * u
        small = min(x1 - x0, y1 - y0) / u
        d = 1.5 * u * _on(small, 14, 60)
        ctx.save(); ctx.new_path(); path_fn(); ctx.clip()       # the shade line grows inward, so shapes that touch stay apart
        ctx.translate(-d, -d); ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, w + d)
        ctx.restore()
        ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, w * 0.8)


def _patent_ink(ctx, path_fn, lw=None, col=None):
    ctx.new_path(); path_fn()
    C.stroke(ctx, S().ink, (opt('line', 2.6) if lw is None else C.clamp(lw, 1.4, 3.6)) * _px(ctx))


def _patent_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """skin in ink: a thin even wash as dark as the skin is, and its line; ruled lines across a face read as a bruise"""
    s = S()
    fill = s.col(fill)
    tone = C.clamp((_lum(s.bg) - _lum(fill)) / max(0.05, _lum(s.bg) - _lum(s.ink)))
    ctx.new_path(); path_fn(); C.fill(ctx, C.mixc(s.bg, s.ink, 0.55 * tone))
    if outline:
        ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, opt('line', 2.6) * 0.8 * _px(ctx))


# ---------- transit map ----------
def _transit_block(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """opts: ring (px round a plate, 4). Flat colour; only a white plate as large as a card or a label gets the ring"""
    s = S()
    fill = s.col(fill)
    ctx.new_path(); path_fn(); C.fill(ctx, fill)
    if outline and fill[3] >= 0.999 and _plate(fill):
        x0, y0, x1, y1, share = _extent(ctx, path_fn)
        on = _on(min(x1 - x0, y1 - y0) * _k(ctx), 60, 110) * _on(share, 0.6, 0.45)
        if on > 0.01:
            ctx.new_path(); path_fn(); C.stroke(ctx, s.ink, opt('ring', 4.0) * on * _px(ctx))


def _transit_backdrop(ctx, t, col='bg', pattern=None, tint=None, drift=(0, 0)):
    """the page of a map: a pale river and a few of its lines, faint enough to write on. pattern='none': the bare page"""
    from . import transit
    s = S()
    base = s.col(col)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, base); ctx.paint(); ctx.restore()
        if pattern == 'none':
            return
        u = min(C.W, C.H) / 9.0
        W, H = C.W / u, C.H / u
        px = lambda pts: [(x * u, y * u) for x, y in pts]
        water = transit.octilinear([(-3, H - 1), (W * 0.32, H - 1), (W * 0.32 + 4, H + 3)])
        transit._trace(ctx, transit.rounded(px(water), u), C.mixc(base, s.colors.get('sky', s.soft), 0.6), u * 0.95)
        way = transit.octilinear([(W + 3, H * 0.56), (W - 1.0, H * 0.56), (W * 0.885, -3)])
        for i, name in enumerate(('primary', 'secondary', 'accent')):
            d = (i - 1) * u * 0.24
            transit._trace(ctx, transit.rounded(transit.beside(px(way), d), u, d), C.mixc(base, s.col(name), 0.2), u * 0.18)


MANNERS = {
    'pencil': {'block': _pencil_block, 'ink': _marker_ink, 'title': _plain_title},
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
    'patent': {'block': _patent_block, 'ink': _patent_ink, 'title': _plain_title, 'skin': _patent_skin},
    'transit': {'block': _transit_block, 'backdrop': _transit_backdrop},
    'lino': {'block': _lino_block, 'ink': _lino_ink, 'title': _lino_title, 'backdrop': _lino_backdrop},
    'torn': {'block': _torn_block, 'title': _torn_title, 'backdrop': _torn_backdrop},
    'blocks': {'block': _blocks_block, 'title': _blocks_title, 'backdrop': _blocks_backdrop},
    'chrome': {'block': _chrome_block, 'title': _chrome_title, 'backdrop': _chrome_backdrop},
    'gouache': {'block': _gouache_block, 'title': _gouache_title, 'backdrop': _gouache_backdrop},
    'woodcut': {'block': _wood_block, 'ink': _wood_ink, 'title': _wood_title, 'backdrop': _wood_backdrop},
    'comic': {'block': _comic_block, 'title': _comic_title, 'backdrop': _comic_backdrop, 'skin': _comic_skin},
    'synth': {'block': _synth_block, 'title': _synth_title, 'backdrop': _synth_backdrop, 'skin': _synth_skin},
    'charcoal': {'block': _charcoal_block, 'title': _charcoal_title, 'backdrop': _charcoal_backdrop,
                 'skin': _charcoal_skin},
    'clay': {'block': _clay_block, 'title': _clay_title, 'backdrop': _clay_backdrop, 'skin': _clay_skin},
}


# ---------- skin: how a manner draws a character's skin (a face, a hand), read by motionkit/styled.py ----------
# A manner may add a 'skin' function (the signature of look.block) for the skin of a person it draws: a block's
# full treatment (a comb of cuts, a chrome mirror) reads as a bruise or a mask on a face. Without one, skin is a block.
# A manner may also add a 'cloth' function, used for every other part of a character (clothes, hair, shoes).
def _lino_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """a face cut in lino: the colour printed a little off its knife-cut key line, no comb across it"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    sd = _seed(x0, y0)

    def knife():
        ctx.new_path(); path_fn()
        if small > 16:
            f = opt('facet', 22.0) * _on(small, 14, 30)
            _rough(ctx, 1.2 * _on(small, 16, 30), wave=f * 2.2 + 9, step=f * 3 + 9, seed=sd, facet=f)
    dx, dy = _lino_slip(fill, opt('slip', 2.5) * u * C.clamp(small / 50))
    ctx.save(); ctx.translate(dx, dy); knife(); C.fill(ctx, fill); ctx.restore()
    if outline:
        key = (opt('key', 4.0) if lw is None else C.clamp(lw, 2.5, 6.0)) * C.clamp(small / 34, 0.45, 1.0)
        knife(); C.stroke(ctx, s.ink, key * u * k ** 0.5)


def _chrome_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """airbrushed skin: sprayed lighter from the top left and turning darker on the far side, a soft bevel and the
    thin dark edge of the chrome, but no mirror and no star"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    small = min(x1 - x0, y1 - y0) * k
    sh = opt('shine', 0.85)
    ctx.new_path(); path_fn()
    ctx.set_source(C.lgrad(x0, y0, x0 + (x1 - x0) * 0.6, y1, [(0, C.mixc(fill, _W, 0.32 * sh)), (0.5, fill),
                                                             (1, C.shade(fill, -0.3 * sh))]))
    ctx.fill()
    rim = opt('rim', 2.2) * C.clamp(small / 60, 0.35, 1.0) * u
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    for d, c in ((-1, C.alpha(C.shade(fill, -0.6), 0.35)), (1, C.alpha(_W, 0.5))):
        ctx.save(); ctx.translate(d * rim, d * rim); ctx.new_path(); path_fn(); C.stroke(ctx, c, rim * 1.5); ctx.restore()
    ctx.restore()
    if outline:
        ctx.new_path(); path_fn()
        C.stroke(ctx, C.alpha(C.shade(fill, -0.82), 0.9), (opt('line', 1.6) if lw is None else min(lw, 2.5)) * u)


def _soft3d_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """soft clay skin: lit from the top left and turning a little darker on the far side, with no glossy rim (a
    face under a sheen reads as a mask)"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    rd = opt('round', 0.5)
    ctx.new_path(); path_fn()
    ctx.set_source(C.lgrad(x0, y0, x0 + (x1 - x0) * 0.7, y1, [(0, C.mixc(fill, _W, 0.2 * rd)), (0.5, fill),
                                                             (1, C.shade(fill, -0.26 * rd))]))
    ctx.fill()


def _gouache_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """a face painted in gouache: one opaque coat with the same soft brush edge, a gentle second tone down the far
    side and a whisper of the brush, but no dry ends and no streaks across the eyes (they read as a scar)"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u, k = _px(ctx), _k(ctx)
    w, h = x1 - x0, y1 - y0
    small = min(w, h) * k
    sd = _seed(x0, y0)

    def shape():
        ctx.new_path(); path_fn()
        if small > 10:
            _rough(ctx, 1.5 * C.clamp(small / 80, 0.4, 1.0) * _on(small, 10, 26), wave=70, step=12, seed=sd)
    shape(); C.fill(ctx, fill)
    st = opt('streak', 0.5)
    if small > 8 and st:
        hatch(ctx, shape, C.mixc(fill, _W, 0.12), gap=17, lw=3.0, angle=0.02, a=0.28 * st * _on(small, 8, 20), wander=1.0, seed=sd + 13,
              box=(x0, y0, x1, y1))
    tn = opt('tone', 0.5)
    tn *= _on(small, 22, 40)
    if tn > 0.004:
        d = C.clamp(small * 0.14, 5, 22) * u
        deep = C.shade(fill, -0.16)
        _rim(ctx, shape, lambda: (ctx.new_path(), ctx.rectangle(x0 - 9, y0 - 9, w + 18, h + 18), C.fill(ctx, deep)),
             d, -d * 0.8, a=tn * 0.9, rough=(d / u * 0.3, 7.0, sd + 21))


def _wash_skin(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """a face in watercolour: a thinner, even wash with a light pool at its edge and a short bleed, no dark blooms
    (a bloom on a cheek reads as a bruise, a pooled rim round the eyes as dirt)"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    sd = _seed(x0, y0)
    body = C.mixc(fill, s.paper, min(0.6, opt('thin', 0.2) + 0.1))
    with C.hand(wobble=max(C.HAND['wobble'], 2.4) * 1.2, boil=0, misreg=(0, 0), text=0):
        ctx.new_path(); path_fn(); C.wobble_path(ctx, step=22, seed=sd + 9)
        C.src(ctx, C.alpha(body, 0.22)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(opt('bleed', 6.0) * u); ctx.stroke_preserve(); ctx.fill()
    with C.hand(wobble=max(C.HAND['wobble'], 1.4), boil=0, misreg=(0, 0), text=0):
        ctx.new_path(); path_fn(); C.wobble_path(ctx, seed=sd)
        C.fill(ctx, body)
        ctx.save(); ctx.new_path(); path_fn(); C.wobble_path(ctx, seed=sd); ctx.clip()
        ctx.new_path(); path_fn(); C.wobble_path(ctx, seed=sd)
        C.stroke(ctx, C.alpha(C.shade(fill, -0.22), 0.32 * opt('pool', 0.5) * 2), 2.6 * 2 * u)
        ctx.restore()


def _soft3d_cloth(ctx, path_fn, fill, shadow=True, outline=True, lw=None, shadow_k=1.0):
    """cloth on a toy figure: lit from the top left and shaded on the far side like any solid, but its edge turns
    away in a soft fall-off of faint strokes, not the bevel band that reads as a seam on a sleeve or a trouser leg"""
    s = S()
    fill = s.col(fill)
    x0, y0, x1, y1, share = _extent(ctx, path_fn)
    u = _px(ctx)
    rd = opt('round', 0.5)
    lit, dk = C.mixc(fill, _W, 0.24 * rd), C.shade(fill, -0.28 * rd)
    g = cairo.LinearGradient(x0, y0, x0 + (x1 - x0) * 0.7, y1)
    g.add_color_stop_rgba(0, *lit); g.add_color_stop_rgba(0.45, *fill); g.add_color_stop_rgba(1, *dk)
    ctx.new_path(); path_fn(); ctx.set_source(g); ctx.fill()
    m = min(x1 - x0, y1 - y0)
    e = min(m * 0.1, 7 * u)
    if e < 1.5 * u:
        return
    ctx.save(); ctx.new_path(); path_fn(); ctx.clip()
    n = 6
    shade, light = C.shade(fill, -0.55), _W
    for i in range(1, n + 1):                   # widening, faint strokes: a ramp, darkest at the far edge
        ctx.save(); ctx.translate(-e * 0.45, -e * 0.45); ctx.new_path(); path_fn()
        C.stroke(ctx, C.alpha(shade, 0.11 * rd * 2 / n * 2.2), e * 2.6 * i / n); ctx.restore()
    for i in range(1, n + 1):                   # and the near edge catching the light, softer still
        ctx.save(); ctx.translate(e * 0.4, e * 0.4); ctx.new_path(); path_fn()
        C.stroke(ctx, C.alpha(light, 0.08 * rd * 2 / n * 2.2), e * 1.8 * i / n); ctx.restore()
    ctx.restore()


MANNERS['lino']['skin'] = _lino_skin
MANNERS['chrome']['skin'] = _chrome_skin
MANNERS['soft3d']['skin'] = _soft3d_skin
MANNERS['gouache']['skin'] = _gouache_skin
MANNERS['wash']['skin'] = _wash_skin
# ---------- cloth: how a manner draws a character's clothes and hair, where its block suits a room but not a body
MANNERS['soft3d']['cloth'] = _soft3d_cloth


# ---------- does every manner's texture hold on to its shape? ----------
SLIDE, PUSH, GROW = 7.0, 8.0, 5.0       # grey levels a 60 px cell may change in a frame: a shape that slides 4 px, seen
#                                         riding along; the camera 1.1 % closer, seen as if it had not moved; and a jump
#                                         between calm frames while a shape grows


def _review(ctx, dx=0.0):
    """a card, a disc, a thin bar and a sheet of paper: what the check slides and pushes in on"""
    look.block(ctx, lambda: C.rrect(ctx, 300 + dx, 250, 420, 300, 24), 'primary')
    look.block(ctx, lambda: ctx.arc(900 + dx, 400, 110, 0, C.TAU), 'accent')
    look.block(ctx, lambda: C.rrect(ctx, 1080 + dx, 240, 70, 260, 10), 'secondary')
    look.block(ctx, lambda: C.rrect(ctx, 1220 + dx, 240, 300, 300, 10), 'paper')


def held(brand, k=0.5):
    """how well a brand's texture holds on to its shapes, as grey levels a frame (see SLIDE, PUSH, GROW):
    (worst while sliding, worst while the camera pushes in, [(second, x, y, levels)] of the pops of growing shapes)"""
    import numpy as np
    from . import steady
    _style.load(brand)
    keep = (C.W, C.H, C.RS, C.T, C.ZOOM)
    C.W, C.H, C.T = 1920, 1080, 1.0                         # the hand's boil stands still: only the texture is judged

    def picture(draw, z=1.0):
        def shot(ctx, _):
            ctx.save(); ctx.identity_matrix(); C.src(ctx, S().bg); ctx.paint(); ctx.restore()
            ctx.translate(960, 540); ctx.scale(z, z); ctx.translate(-960, -540)
            C.ZOOM = z
            draw(ctx)
            C.ZOOM = 1.0
        a = steady.picture(shot, 0, k)
        if z == 1.0:
            return a
        h, w = a.shape[:2]                                  # seen from where the camera stood before
        src = cairo.ImageSurface.create_for_data(np.dstack([a, a[..., :1]]).astype(np.uint8).copy(), cairo.FORMAT_RGB24, w, h)
        out = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
        c = cairo.Context(out)
        c.translate(w / 2, h / 2); c.scale(1 / z, 1 / z); c.translate(-w / 2, -h / 2)
        c.set_source_surface(src, 0, 0); c.get_source().set_filter(cairo.FILTER_GOOD); c.paint(); out.flush()
        return np.ndarray((h, w, 4), np.uint8, out.get_data())[..., :3].astype(np.float32)

    def worst(a, b):
        q = int(60 * k)
        e = np.abs(a - b).mean(axis=2)
        e = e[:e.shape[0] // q * q, :e.shape[1] // q * q]
        return float(e.reshape(e.shape[0] // q, q, -1, q).mean(axis=(1, 3)).max())

    def grown(ctx, t):
        """a card growing from nothing to most of the screen, then three bars and a strip of paper rising"""
        ctx.save(); ctx.identity_matrix(); C.src(ctx, S().bg); ctx.paint(); ctx.restore()
        f = t * steady.FPS
        if f < 178:
            q = 0.02 * 1.022 ** f
            look.block(ctx, lambda: C.rrect(ctx, 960 - 850 * q, 540 - 475 * q, 1700 * q, 950 * q, min(24, 316 * q)), 'primary')
            return
        h = 20 + 4 * (f - 178)
        for i, col in enumerate(('secondary', 'primary', 'accent', 'paper')):
            look.block(ctx, lambda i=i: C.rrect(ctx, 400 + i * 300, 960 - h, 150, h, 8), col)
    try:
        a = [picture(lambda c, i=i: _review(c, 4 * i)) for i in range(8)]
        step, wide = int(4 * k), int(1560 * k)
        slide = max(worst(a[i][:, step * i:][:, :wide], a[i + 1][:, step * (i + 1):][:, :wide]) for i in range(7))
        z = [picture(_review, 0.97 * 1.011 ** i)[int(180 * k):int(900 * k), int(300 * k):int(1620 * k)] for i in range(26)]
        push = max(worst(p, q) for p, q in zip(z, z[1:]))
        pops = steady.steps(grown, 0, 177 / steady.FPS, step=GROW, quiet=0.45) + \
            steady.steps(grown, 178 / steady.FPS, 326 / steady.FPS, step=GROW, quiet=0.45)
    finally:
        C.W, C.H, C.RS, C.T, C.ZOOM = keep
    return slide, push, pops


def _held(job):
    name, brand = job
    try:
        return name, held(brand)
    except Exception as e:                                  # noqa: BLE001 (report any failure)
        return name, f'{type(e).__name__}: {e}'


def check(names=()):
    """every manner, drawn in the first style that uses it: its texture rides along when a shape slides, is enlarged and
    not redrawn when the camera pushes in, and gains and loses nothing in one frame as a shape grows"""
    import json
    import os
    from concurrent.futures import ProcessPoolExecutor
    from . import styles
    jobs = {}
    for slug in sorted(os.listdir(styles.DIR)):
        b = styles.brand_of(slug)
        if os.path.exists(b):
            m = json.load(open(b)).get('manner')
            if m in MANNERS and (not names or m in names):
                jobs.setdefault(m, b)
    bad = [f'{n}: no such manner, or no style uses it' for n in names if n not in jobs]
    with ProcessPoolExecutor(min(4, os.cpu_count() or 1)) as ex:
        for name, r in ex.map(_held, jobs.items()):
            if isinstance(r, str):
                bad.append(f'{name}: {r}')
                continue
            slide, push, pops = r
            if slide > SLIDE:
                bad.append(f'{name}: the texture changes by {slide:.0f} levels a frame while a shape slides (up to {SLIDE:.0f} rides along)')
            if push > PUSH:
                bad.append(f'{name}: the texture is redrawn while the camera pushes in ({push:.0f} levels a frame, up to {PUSH:.0f})')
            bad += [f'{name}: something pops at frame {round(t * 30)} of the growing shapes, near {x:.0f}, {y:.0f} ({v:.0f} levels)'
                    for t, x, y, v in pops[:3]]
    print('\n'.join('  ' + b for b in bad) if bad else f'manners: {len(jobs)} textures hold on to their shapes')
    return bad


def main():
    """check the manners named on the command line, or all of them"""
    import sys
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    return 1 if check(args) else 0


if __name__ == '__main__':
    from motionkit import manners as _m                    # the module the kit draws with, not this second copy of it
    raise SystemExit(_m.main())
