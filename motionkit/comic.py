"""The comic-panel manner: brush ink that tapers, Ben-Day dots and screentone as fills, panels with gutters,
focus and speed lines, sound-effect lettering and balloons. The comic-panel style's look (styles/comic-panel).

    from motionkit import comic
    comic.panel(ctx, quad, lambda: draw_inside(ctx, t), k=enter_k)      # a shot clipped into a slanted panel
    comic.dots(ctx, path_fn, 'primary', cell=16)                        # a shape filled with Ben-Day dots
    comic.focus_lines(ctx, t, cx, cy, r_in=380)                         # radiating lines toward a face
    comic.sfx(ctx, 'VAZOU!', x, y, 220, k=land_k, fill='accent')        # lettering that lands
    box = comic.balloon(ctx, x, y, w, h, tail=(tx, ty), kind='shout')   # one outline, tail included
    comic.say(ctx, 'RESOLVIDO!', box)                                   # the words fitted into it

Everything here draws with brand colour names (look.S()) and the brand's fonts: 'display' for lettering, 'text'
for balloons. Nothing writes words of its own.
"""
import math
from . import core as C, look


def _c(c):
    return look.S().col(c)


# ------------------------------------------------------------------ ink
def brush(ctx, pts, w0=2.0, w1=14.0, col='ink', ends=0.25):
    """a brush stroke along the points that swells from w0 at its ends to w1 in its middle (a filled shape, so
    it reads like ink, not like a constant-width line). ends: how much of the length the taper takes at each end."""
    if len(pts) < 2:
        return
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    tot = L[-1] or 1.0
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        u = L[i] / tot
        k = min(1.0, u / ends, (1 - u) / ends) if ends > 0 else 1.0
        w = w0 + (w1 - w0) * C.smooth(max(0.0, k))
        a = pts[max(0, i - 1)]
        b = pts[min(len(pts) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        left.append((x + nx * w / 2, y + ny * w / 2))
        right.append((x - nx * w / 2, y - ny * w / 2))
    ctx.new_path()
    C.poly(ctx, left + right[::-1])
    C.fill(ctx, _c(col))


def arc_pts(cx, cy, rx, ry, a0, a1, n=24):
    """points along an elliptical arc (for brush strokes that follow a curve)"""
    return [(cx + rx * math.cos(a0 + (a1 - a0) * i / n), cy + ry * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


# ------------------------------------------------------------------ dots and screentone
def dots(ctx, path_fn, col='primary', cell=16.0, size=0.42, angle=0.785, grad=None, a=1.0):
    """fill the shape with Ben-Day dots: round dots of one colour on a grid `cell` px apart, turned by `angle`.
    size: dot radius as a share of the cell (0.5 dots touch). grad=((x0, y0, s0), (x1, y1, s1)) makes it a
    screentone: the dot size runs from s0 at the first point to s1 at the second (light to dark)."""
    ctx.save()
    ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    ctx.clip()
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    R = math.hypot(x1 - x0, y1 - y0) / 2 + cell
    n = int(R / cell) + 1
    if grad:
        (gx0, gy0, s0), (gx1, gy1, s1) = grad
        gdx, gdy = gx1 - gx0, gy1 - gy0
        gl = gdx * gdx + gdy * gdy or 1.0
    ctx.new_path()
    for j in range(-n, n + 1):
        for i in range(-n, n + 1):
            u, v = i * cell, j * cell + (cell / 2 if i % 2 else 0)
            px, py = cx + u * ca - v * sa, cy + u * sa + v * ca
            if px < x0 - cell or px > x1 + cell or py < y0 - cell or py > y1 + cell:
                continue
            s = size
            if grad:
                q = C.clamp(((px - gx0) * gdx + (py - gy0) * gdy) / gl)
                s = s0 + (s1 - s0) * q
            r = s * cell
            if r > 0.4:
                ctx.new_sub_path(); ctx.arc(px, py, r, 0, C.TAU)
    C.fill(ctx, C.alpha(_c(col), _c(col)[3] * a))
    ctx.restore()


def shade(ctx, path_fn, fill, dot='ink', light=(-1.0, -1.0), cell=12.0, depth=0.32):
    """a shape in the comic manner: its flat fill and outline (look.block), then screentone dots darkening it away
    from the light (light = the direction the light comes from)"""
    look.block(ctx, path_fn, fill)
    ctx.save(); ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents(); ctx.restore()
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    lx, ly = light
    n = math.hypot(lx, ly) or 1.0
    lx, ly = lx / n, ly / n
    r = max(x1 - x0, y1 - y0) / 2
    dots(ctx, path_fn, dot, cell, 0.0, grad=((cx + lx * r * 0.1, cy + ly * r * 0.1, 0.0), (cx - lx * r, cy - ly * r, depth)),
         a=0.55)


# ------------------------------------------------------------------ lines that move the eye
class _Boil:
    """random numbers that boil smoothly: two drawings (seeds) a boil step apart, blended across the step, so the
    line still changes like a new hand-drawn frame but never jumps in one video frame (the forensics pop)"""
    def __init__(self, seed, t, boil):
        f = t * boil
        n = math.floor(f)
        self.a, self.b = C.rnd(seed + int(n)), C.rnd(seed + int(n) + 1)
        self.k = C.smooth(f - n)

    def uniform(self, lo, hi):
        return self.a.uniform(lo, hi) * (1 - self.k) + self.b.uniform(lo, hi) * self.k


def focus_lines(ctx, t, cx, cy, r_in=300.0, n=110, col='ink', seed=1, boil=12, width=(3.0, 11.0), box=None):
    """radiating focus lines from the frame's edge toward (cx, cy), stopping at about r_in; they boil (change
    a little) `boil` times a second, like hand-drawn lines on successive drawings. Draw it under core.bleed()."""
    x0, y0, x1, y1 = box or (-200, -200, C.W + 200, C.H + 200)
    R = max(math.hypot(x - cx, y - cy) for x in (x0, x1) for y in (y0, y1)) + 50
    r = _Boil(seed * 7919, t, boil)
    ctx.new_path()
    for i in range(n):
        a = (i + r.uniform(-0.35, 0.35)) * C.TAU / n
        ri = r_in * r.uniform(0.85, 1.45)
        w = r.uniform(*width) * R / 1200
        da = w / R
        ca0, sa0, ca1, sa1 = math.cos(a - da), math.sin(a - da), math.cos(a + da), math.sin(a + da)
        C.poly(ctx, [(cx + ri * math.cos(a), cy + ri * math.sin(a)), (cx + R * ca0, cy + R * sa0), (cx + R * ca1, cy + R * sa1)])
    C.fill(ctx, _c(col))


def speed_lines(ctx, t, angle=0.0, box=None, n=40, col='ink', seed=2, speed=1800.0, length=(180, 520), width=(2.0, 7.0)):
    """parallel streaks rushing along `angle` (radians, the way things move) through the box: the background of
    a thing in a hurry. Draw it under core.bleed() when it crosses the frame."""
    x0, y0, x1, y1 = box or (0, 0, C.W, C.H)
    ca, sa = math.cos(angle), math.sin(angle)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    span = math.hypot(x1 - x0, y1 - y0)
    r = C.rnd(seed)
    ctx.save(); ctx.rectangle(x0, y0, x1 - x0, y1 - y0); ctx.clip()
    ctx.new_path()
    for i in range(n):
        off = r.uniform(-span / 2, span / 2)
        ln = r.uniform(*length)
        w = r.uniform(*width)
        sp = speed * r.uniform(0.7, 1.3)
        p = ((r.uniform(0, span + ln) + t * sp) % (span + ln)) - span / 2 - ln
        px, py = cx + ca * p - sa * off, cy + sa * p + ca * off
        qx, qy = px + ca * ln, py + sa * ln
        nx, ny = -sa * w / 2, ca * w / 2
        C.poly(ctx, [(px, py), (qx + nx, qy + ny), (qx - nx, qy - ny)])
    C.fill(ctx, _c(col))
    ctx.restore()


# ------------------------------------------------------------------ panels
def layout(name, box=None, gutter=26.0, slant=0.0):
    """the panels of a page as quads [(x, y) * 4], clockwise from top-left. name: 'full', '2h' (two side by
    side), '2v' (two stacked), '3h', '3v', '4' (a 2x2 grid), 'L' (a tall panel left, two stacked right),
    '1+3' (a wide top, three below). slant tilts the inner gutters (pixels of lean), the comic look."""
    x0, y0, x1, y1 = box or (40, 40, C.W - 40, C.H - 40)
    g = gutter / 2

    def cols(xa, xb, ya, yb, n, lean):
        out = []
        for i in range(n):
            ua, ub = i / n, (i + 1) / n
            la = xa + (xb - xa) * ua
            lb = xa + (xb - xa) * ub
            ta = la + (lean if i else 0) + (g if i else 0)
            ba = la - (lean if i else 0) + (g if i else 0)
            tb = lb + (lean if i < n - 1 else 0) - (g if i < n - 1 else 0)
            bb = lb - (lean if i < n - 1 else 0) - (g if i < n - 1 else 0)
            out.append([(ta, ya), (tb, ya), (bb, yb), (ba, yb)])
        return out

    def rows(xa, xb, ya, yb, n, lean):
        out = []
        for i in range(n):
            la = ya + (yb - ya) * i / n
            lb = ya + (yb - ya) * (i + 1) / n
            lt = la + (-lean if i else 0) + (g if i else 0)
            rt = la + (lean if i else 0) + (g if i else 0)
            lbm = lb + (-lean if i < n - 1 else 0) - (g if i < n - 1 else 0)
            rbm = lb + (lean if i < n - 1 else 0) - (g if i < n - 1 else 0)
            out.append([(xa, lt), (xb, rt), (xb, rbm), (xa, lbm)])
        return out

    if name == 'full':
        return [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    if name in ('2h', '3h'):
        return cols(x0, x1, y0, y1, int(name[0]), slant)
    if name in ('2v', '3v'):
        return rows(x0, x1, y0, y1, int(name[0]), slant)
    if name == '4':
        ym = (y0 + y1) / 2
        return cols(x0, x1, y0, ym - g, 2, slant) + cols(x0, x1, ym + g, y1, 2, -slant)
    if name == 'L':
        xm = x0 + (x1 - x0) * 0.5
        return cols(x0, xm - g, y0, y1, 1, 0) + rows(xm + g, x1, y0, y1, 2, slant)
    if name == '1+3':
        ym = y0 + (y1 - y0) * 0.5
        return rows(x0, x1, y0, ym + g, 1, 0) + cols(x0, x1, ym + g, y1, 3, slant)
    raise ValueError(f'unknown panel layout {name!r}')


def quad_box(q):
    """the bounding box (x, y, w, h) of a panel quad"""
    xs, ys = [p[0] for p in q], [p[1] for p in q]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def panel(ctx, quad, draw, k=1.0, frm='left', border=7.0, col='ink', paper='paper'):
    """draw() clipped into a panel (a quad from `layout`), with the page paper around it and an ink border.
    k (0..1, eased by the film, used as given) slides the panel in from `frm` ('left', 'right', 'top', 'bottom', 'grow'):
    a panel never pops. The drawing inside keeps its own coordinates: frame it with core.at if needed."""
    if k <= 0.002:
        return
    x, y, w, h = quad_box(quad)
    q = quad
    if k < 0.999:
        e = k                    # the film eases k already: a second ease here bunched the slide into a few frames
        if frm == 'grow':
            cx, cy = x + w / 2, y + h / 2
            s = 0.6 + 0.4 * e
            q = [(cx + (px - cx) * s, cy + (py - cy) * s) for px, py in quad]
        else:
            dx = {'left': -1, 'right': 1}.get(frm, 0) * (w + 80) * (1 - e)
            dy = {'top': -1, 'bottom': 1}.get(frm, 0) * (h + 80) * (1 - e)
            q = [(px + dx, py + dy) for px, py in quad]
    path = lambda: C.poly(ctx, q)
    ctx.save()
    a = C.clamp(k * 1.6)
    with C.clip(ctx, path):
        if k < 0.999 and frm != 'grow':
            ox, oy = q[0][0] - quad[0][0], q[0][1] - quad[0][1]
            ctx.translate(ox, oy)
        elif k < 0.999:                          # 'grow': the drawing grows with its panel, so no word is cut
            ctx.translate(cx, cy); ctx.scale(s, s); ctx.translate(-cx, -cy)
        C.group(ctx, draw, a)
    ctx.restore()
    ctx.new_path(); path()
    ctx.set_line_join(0)
    C.stroke(ctx, C.alpha(_c(col), a), border, cap_round=False)


def page(ctx, col='paper', tone_col='soft', t=0.0):
    """the page under the panels: paper with a faint dot tone, wider than the screen (a shake never shows the edge)"""
    with C.bleed():
        C.rect(ctx, -300, -300, C.W + 600, C.H + 600, _c(col))
        dots(ctx, lambda: ctx.rectangle(-300, -300, C.W + 600, C.H + 600), tone_col, cell=22, size=0.16, a=0.5)


# ------------------------------------------------------------------ lettering
def sfx(ctx, s, x, y, size, k=1.0, fill='accent', rot=-0.08, skew=-0.18, knock='paper', fname='display',
        burst=None, t=0.0, seed=3):
    """sound-effect lettering (POW, KA-CHING): letters that land one after another as k goes 0 to 1, leaning
    (skew) and turned (rot), with an ink outline and a paper knock-out border around the whole word. burst='primary'
    puts a spiky burst behind it. size = cap height, (x, y) = the word's centre. Logged for the safe check."""
    if k <= 0.002:
        return
    n = max(1, len(s))
    st = look.S()
    o = max(4.0, size * 0.07)

    def per(i, ch):
        u = C.clamp((k * (n + 2) - i) / 3)
        e = C.out_back(u, 2.4) if u < 1 else 1.0
        wob = math.sin(i * 1.7 + seed) * 0.08
        return 0.0, (1 - e) * size * 0.25, wob * e, max(0.0, e)

    ctx.save()
    ctx.translate(x, y)
    ctx.rotate(rot)
    ctx.transform(_skew(skew))
    if burst:
        rb = size * (0.9 + 0.6 * len(s) ** 0.5) * C.out_back(C.clamp(k * 1.5))
        if rb > 1:
            spikes(ctx, 0, 0, rb * 0.62, rb, 14, burst, seed=seed, t=t)
    w = C.text_w(s, size, fname)
    for lw, c in ((o * 3.2, st.col(knock)), (o * 1.6, st.ink)):
        ctx.new_path()
        C.text_path(ctx, s, 0, size / 2, size, fname, 'c', 0.0, per)
        ctx.set_line_width(lw); ctx.set_line_join(1); C.src(ctx, c); ctx.stroke()
    C.text(ctx, s, 0, size / 2, size, st.col(fill), fname, 'c', 0.0, per)
    ctx.restore()
    return w


def _skew(k):
    import cairo
    return cairo.Matrix(1, 0, k, 1, 0, 0)


def spikes(ctx, cx, cy, r0, r1, n, col, seed=3, t=0.0, boil=8):
    """a spiky explosion balloon (one outline), its points a little uneven and boiling a few times a second"""
    r = _Boil(seed * 31, t, boil)
    pts = []
    for i in range(n * 2):
        a = i * math.pi / n + r.uniform(-0.08, 0.08)
        rr = (r1 * r.uniform(0.85, 1.08)) if i % 2 == 0 else (r0 * r.uniform(0.9, 1.05))
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    look.block(ctx, lambda: C.poly(ctx, pts), col)


# ------------------------------------------------------------------ balloons and captions
def balloon(ctx, x, y, w, h, tail=None, kind='speech', fill='paper', k=1.0, seed=5, t=0.0):
    """a word balloon in the box x, y, w, h, with its tail pointing at tail=(tx, ty) (a mouth, a screen), drawn as
    ONE outline. kind: 'speech' (an oval), 'shout' (jagged), 'thought' (a cloud with bubbles), 'box' (a square
    balloon for a machine's voice). k (0..1) grows it from the tail's root. Returns the inner text box (x, y, w, h)."""
    if k <= 0.002:
        return (x + w * 0.18, y + h * 0.2, w * 0.64, h * 0.6)
    cx, cy = x + w / 2, y + h / 2
    rx, ry = w / 2, h / 2
    e = C.out_back(C.clamp(k), 1.6)
    if tail:
        tx, ty = tail
        ang = math.atan2(ty - cy, tx - cx)
        ox, oy = cx + rx * 0.8 * math.cos(ang), cy + ry * 0.8 * math.sin(ang)
    else:
        ox, oy = cx, cy
    ctx.save()
    ctx.translate(ox, oy); ctx.scale(max(e, 0.01), max(e, 0.01)); ctx.translate(-ox, -oy)

    def body():
        if kind == 'shout':
            r = _Boil(seed * 13, t, 8)
            n = 22
            pts = []
            for i in range(n * 2):
                a = i * math.pi / n
                s = (1.12 + r.uniform(0, 0.12)) if i % 2 == 0 else 0.92
                pts.append((cx + rx * s * math.cos(a), cy + ry * s * math.sin(a)))
            C.poly(ctx, pts)
        elif kind == 'box':
            C.rrect(ctx, x, y, w, h, min(18, h * 0.15))
        elif kind == 'thought':
            n = 11
            for i in range(n):
                a = i * C.TAU / n
                ctx.new_sub_path()
                ctx.arc(cx + rx * 0.82 * math.cos(a), cy + ry * 0.78 * math.sin(a), min(rx, ry) * 0.42, 0, C.TAU)
            ctx.new_sub_path(); ctx.save(); ctx.translate(cx, cy); ctx.scale(rx * 0.85, ry * 0.8)
            ctx.arc(0, 0, 1, 0, C.TAU); ctx.restore()
        else:
            ctx.new_sub_path(); ctx.save(); ctx.translate(cx, cy); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, C.TAU); ctx.restore()

    def tail_path():
        if not tail or kind == 'thought':
            return
        a = math.atan2(ty - cy, tx - cx)
        bw = min(rx, ry) * 0.32
        b1 = (cx + rx * 0.7 * math.cos(a - 0.25), cy + ry * 0.7 * math.sin(a - 0.25))
        b2 = (cx + rx * 0.7 * math.cos(a + 0.25), cy + ry * 0.7 * math.sin(a + 0.25))
        mx, my = (b1[0] + b2[0]) / 2, (b1[1] + b2[1]) / 2
        bend = 0.18 * bw
        ctx.new_sub_path()
        ctx.move_to(*b1)
        ctx.curve_to(mx + (tx - mx) * 0.5 - bend, my + (ty - my) * 0.5, tx, ty, tx, ty)
        ctx.curve_to(tx, ty, mx + (tx - mx) * 0.5 + bend, my + (ty - my) * 0.5, *b2)
        ctx.close_path()

    # one outline: the tail first, the body over it (RULES: a shape with parts is one outline)
    if tail and kind != 'thought':
        look.block(ctx, tail_path, fill)
    look.block(ctx, body, fill)
    if tail and kind != 'thought':
        ctx.new_path(); tail_path(); C.fill(ctx, _c(fill))      # cover the body's line where the tail joins
        ctx.save(); ctx.new_path(); body(); ctx.clip(); ctx.new_path(); tail_path(); C.fill(ctx, _c(fill)); ctx.restore()
    if kind == 'thought' and tail:
        for j, f in enumerate((0.55, 0.78)):
            bx, by = cx + (tx - cx) * f, cy + (ty - cy) * f
            rr = min(rx, ry) * (0.16 - j * 0.06)
            look.block(ctx, lambda: ctx.arc(bx, by, rr, 0, C.TAU), fill)
    ctx.restore()
    inset = 0.17 if kind in ('speech', 'thought', 'shout') else 0.08
    return (x + w * inset, y + h * (inset + 0.04), w * (1 - 2 * inset), h * (1 - 2 * inset - 0.08))


def say(ctx, s, box, size=54, col='ink', fname='text', k=1.0, tag='balloon text'):
    """the words of a balloon or caption, fitted into its text box (upper case, the comic lettering habit)"""
    if k <= 0.3:
        return
    x, y, w, h = box
    with C.inside(ctx, x - 4, y - 4, w + 8, h + 8, tag):
        C.group(ctx, lambda: C.text_lines(ctx, s.upper(), x, y, w, h, size, _c(col), fname, pad=0.25, gap=0.35),
                C.clamp((k - 0.3) / 0.4))


def caption(ctx, s, x, y, w, h, fill='accent', col='ink', size=44, k=1.0, fname='text'):
    """a narration box (the square caption in a panel's corner): it unrolls from its left edge as k goes 0 to 1"""
    if k <= 0.002:
        return
    e = C.out_cubic(C.clamp(k))
    C.group(ctx, lambda: look.block(ctx, lambda: ctx.rectangle(x, y, w * e, h), fill), C.clamp(e / 0.25))   # its line is not there before it
    if e > 0.85:
        say(ctx, s, (x + 10, y + 6, w - 20, h - 12), size, col, fname, k=(e - 0.85) / 0.15 * 0.7 + 0.3, tag='caption')


# ------------------------------------------------------------------ an ink outline round anything
def inked(ctx, box, draw, width=6.0, col='ink', inner=0.0, _grow=0):
    """draw(c) (a function that draws on the context it is given) with an ink outline round its silhouette, the
    way a comic inks a figure the kit draws flat (figure.person, a cast drawing). box = (x, y, w, h) in the current
    units that holds the whole drawing (a drawing that reaches the box's edge is redrawn in a box grown by half, so a
    raised hand is never cut flat); width in px on the screen. inner > 0 also darkens edges inside the shape
    where colours change sharply (folds between an arm and the body), as a share of width."""
    import cairo
    import numpy as np
    x, y, w, h = box
    pts = [ctx.user_to_device(px, py) for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))]
    m = int(width * C.RS) + 3
    dx0 = int(math.floor(min(p[0] for p in pts))) - m
    dy0 = int(math.floor(min(p[1] for p in pts))) - m
    dx1 = int(math.ceil(max(p[0] for p in pts))) + m
    dy1 = int(math.ceil(max(p[1] for p in pts))) + m
    tw = ctx.get_target()
    if hasattr(tw, 'get_width'):
        sw, sh = tw.get_width(), tw.get_height()
    else:                                                    # a recording surface (the safe check) has no size
        sw, sh = int(C.W * C.RS) + 1, int(C.H * C.RS) + 1
    dx0, dy0, dx1, dy1 = max(dx0, -m), max(dy0, -m), min(dx1, sw + m), min(dy1, sh + m)
    W_, H_ = dx1 - dx0, dy1 - dy0
    if W_ <= 2 or H_ <= 2:
        return
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    c2 = cairo.Context(surf)
    mtx = ctx.get_matrix()
    c2.translate(-dx0, -dy0)
    c2.transform(mtx)
    draw(c2)
    surf.flush()
    a = np.ndarray((H_, W_, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
    al = a[..., 3].astype(np.float32) / 255
    cut = H_ > 2 * m + 2 and W_ > 2 * m + 2 and (                # a sliver at the screen's edge is never re-grown
        (dy0 > -m and al[m].max() > 0) or (dy1 < sh + m and al[-m - 1].max() > 0) or
        (dx0 > -m and al[:, m].max() > 0) or (dx1 < sw + m and al[:, -m - 1].max() > 0))
    if cut and _grow < 3:                                  # the drawing runs past its box: grow the box and redo
        return inked(ctx, (x - w * 0.25, y - h * 0.25, w * 1.5, h * 1.5), draw, width, col, inner, _grow + 1)
    r = max(1, int(round(width * C.RS / 2)))
    d = al.copy()
    for _ in range(r):
        e = d.copy()
        e[1:] = np.maximum(e[1:], d[:-1]); e[:-1] = np.maximum(e[:-1], d[1:])
        e[:, 1:] = np.maximum(e[:, 1:], d[:, :-1]); e[:, :-1] = np.maximum(e[:, :-1], d[:, 1:])
        d = e
    ink = look.S().col(col)
    out = np.zeros_like(a, dtype=np.float32)
    rgb = np.array(ink[:3], np.float32)[::-1] * 255                 # BGR, premultiplied below
    if inner > 0:
        lum = a[..., :3].astype(np.float32).mean(axis=2)
        gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1])); gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1]))
        edge = np.clip((gx + gy - 40) / 60, 0, 1) * al * inner
    else:
        edge = 0
    src_a = al[..., None]
    pre = a[..., :3].astype(np.float32)                               # cairo's data is premultiplied
    under = d[..., None] * rgb
    out[..., :3] = pre + under * (1 - src_a)
    out[..., 3] = (al + d * (1 - al)) * 255
    if inner > 0:
        k = edge[..., None]
        out[..., :3] = out[..., :3] * (1 - k) + rgb * k * (out[..., 3:4] / 255)
    a[...] = np.clip(out, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    ctx.save(); ctx.identity_matrix()
    ctx.set_source_surface(surf, dx0, dy0); ctx.paint()
    ctx.restore()


def cases():
    """[(name, draw(ctx, t))] of what comes on in this look, from 1 s to 2 s"""
    W, H = C.W, C.H
    k = lambda t: C.lin(t, 1.0, 2.0)
    q = layout('2h', slant=40)[0]
    box = lambda ctx: C.rect(ctx, 0, 0, W, H, _c('accent'))
    return [(f'panel from {f}', lambda ctx, t, f=f: panel(ctx, q, lambda: box(ctx), C.smooth(k(t)), f)) for f in ('left', 'top', 'grow')] + [
            ('sfx', lambda ctx, t: sfx(ctx, 'VAZÃO!', W / 2, H / 2, H * 0.2, k(t), burst='primary', t=t)),
            ('balloon', lambda ctx, t: balloon(ctx, W * 0.3, H * 0.3, W * 0.4, H * 0.3, (W * 0.3, H * 0.8), k=k(t), t=t)),
            ('shout', lambda ctx, t: balloon(ctx, W * 0.3, H * 0.3, W * 0.4, H * 0.3, (W * 0.3, H * 0.8), 'shout', k=k(t), t=t)),
            ('caption', lambda ctx, t: caption(ctx, 'mais tarde', W * 0.3, H * 0.3, W * 0.4, H * 0.12, k=k(t)))]


def check(verbose=True):
    """panels, letters, balloons and captions come on by degrees. Returns the problems, as lines"""
    from . import steady
    return steady.check_cases('comic', cases(), verbose=verbose)


if __name__ == '__main__':
    import os, sys
    from . import style
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    sys.exit(1 if check() else 0)
