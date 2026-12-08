"""Shaded shapes: how a thing in this film is drawn so that it looks designed and not assembled from boxes.

The look stays flat vector with no outlines. Inside that look, every object has:
  a silhouette of its own      drawn as a path (P('M ... C ... Z'), blob, rpoly), never a bare rectangle or circle
  form                         one light from the upper left: lit() grades the fill, hi_edge() and lo_edge() bevel it
  tones that behave like paint tone(): lights lean warm, darks lean cool and stay saturated (never grey mud)
  the details that name it     a rim, a seam, a hinge, a stitch line, a label (always set with text_box)
  a place to stand             ground(): a soft contact shadow

A path here is a function f(ctx) that lays the path on ctx. That is what lets one silhouette be filled, clipped to,
bevelled and shadowed without being typed four times. (So ell, clipped and strand are this module's own: the kit's
oval, clip and line add to the current path instead.)
"""
import math, colorsys, re
import cairo
from motionkit.core import *

LIGHT = (-0.55, -0.83)      # the direction the light comes from (upper left), as a unit vector


# ---------- tones ----------
def _toward(h, target, f):
    d = ((target - h + 0.5) % 1.0) - 0.5
    return (h + d * f) % 1.0


def tone(col, k):
    """a lighter (k > 0) or darker (k < 0) tone of col, mixed the way paint is: a light leans toward warm yellow and
    loses a little saturation, a dark leans toward violet and keeps its saturation. k in -1..1."""
    r, g, b = col[:3]; a = col[3] if len(col) > 3 else 1.0
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if k >= 0:
        l = l + (1 - l) * k; h = _toward(h, 0.14, 0.22 * k) if s > 0.08 else h; s = s * (1 - 0.3 * k)
    else:
        k = -k
        l = l * (1 - k); h = _toward(h, 0.74, 0.16 * k) if s > 0.08 else h; s = min(1.0, s * (1 + 0.25 * k))
    r, g, b = colorsys.hls_to_rgb(h, clamp(l), clamp(s))
    return (r, g, b, a)


def ramp(col):
    """(highlight, light, base, shade, deep) of one colour"""
    return tone(col, 0.5), tone(col, 0.22), col, tone(col, -0.2), tone(col, -0.42)


# ---------- paths ----------
_TOK = re.compile(r'[MmLlHhVvCcSsQqZz]|-?\d*\.?\d+(?:e-?\d+)?')


def P(d, k=1.0, ox=0.0, oy=0.0):
    """a path from an SVG path string (M L H V C S Q Z, absolute or relative), scaled by k and moved by ox, oy.
    Returns f(ctx)."""
    toks = _TOK.findall(d)
    segs = []
    i = 0; cmd = None
    x = y = 0.0; sx = sy = 0.0; px = py = None
    def num():
        nonlocal i
        v = float(toks[i]); i += 1; return v
    while i < len(toks):
        if toks[i].isalpha():
            cmd = toks[i]; i += 1
            if cmd in 'Zz':
                segs.append(('Z',)); x, y = sx, sy; px = py = None
                continue
        rel = cmd.islower(); c = cmd.upper()
        if c == 'M':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            segs.append(('M', nx, ny)); x, y = nx, ny; sx, sy = x, y; cmd = 'l' if rel else 'L'; px = py = None
        elif c == 'L':
            nx, ny = num(), num()
            if rel: nx += x; ny += y
            segs.append(('L', nx, ny)); x, y = nx, ny; px = py = None
        elif c == 'H':
            nx = num() + (x if rel else 0); segs.append(('L', nx, y)); x = nx; px = py = None
        elif c == 'V':
            ny = num() + (y if rel else 0); segs.append(('L', x, ny)); y = ny; px = py = None
        elif c == 'C':
            v = [num() for _ in range(6)]
            if rel: v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y, v[4] + x, v[5] + y]
            segs.append(('C', *v)); px, py = v[2], v[3]; x, y = v[4], v[5]
        elif c == 'S':
            v = [num() for _ in range(4)]
            if rel: v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y]
            c1 = (2 * x - px, 2 * y - py) if px is not None else (x, y)
            segs.append(('C', c1[0], c1[1], *v)); px, py = v[0], v[1]; x, y = v[2], v[3]
        elif c == 'Q':
            v = [num() for _ in range(4)]
            if rel: v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y]
            c1 = (x + 2 / 3 * (v[0] - x), y + 2 / 3 * (v[1] - y)); c2 = (v[2] + 2 / 3 * (v[0] - v[2]), v[3] + 2 / 3 * (v[1] - v[3]))
            segs.append(('C', *c1, *c2, v[2], v[3])); x, y = v[2], v[3]; px = py = None
        else:
            raise ValueError(cmd)
    T = lambda a, b: (ox + a * k, oy + b * k)
    def f(ctx):
        ctx.new_path()
        for s in segs:
            if s[0] == 'M': ctx.move_to(*T(s[1], s[2]))
            elif s[0] == 'L': ctx.line_to(*T(s[1], s[2]))
            elif s[0] == 'C': ctx.curve_to(*T(s[1], s[2]), *T(s[3], s[4]), *T(s[5], s[6]))
            else: ctx.close_path()
    return f


def blob(pts, tension=0.9):
    """a smooth closed curve through the points. Returns f(ctx)."""
    n = len(pts)
    def f(ctx):
        ctx.new_path(); ctx.move_to(*pts[0])
        for i in range(n):
            p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            ctx.curve_to(p1[0] + (p2[0] - p0[0]) * tension / 6 * 2, p1[1] + (p2[1] - p0[1]) * tension / 6 * 2,
                         p2[0] - (p3[0] - p1[0]) * tension / 6 * 2, p2[1] - (p3[1] - p1[1]) * tension / 6 * 2, *p2)
        ctx.close_path()
    return f


def rpoly(pts, r):
    """a polygon with every corner rounded to r (r may be a list, one per corner). Returns f(ctx)."""
    n = len(pts)
    rs = r if isinstance(r, (list, tuple)) else [r] * n
    def f(ctx):
        ctx.new_path()
        for i in range(n):
            p0, p1, p2 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n]
            v1 = (p0[0] - p1[0], p0[1] - p1[1]); v2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1 = math.hypot(*v1) or 1; l2 = math.hypot(*v2) or 1
            rr = min(rs[i], l1 / 2, l2 / 2)
            a = (p1[0] + v1[0] / l1 * rr, p1[1] + v1[1] / l1 * rr); b = (p1[0] + v2[0] / l2 * rr, p1[1] + v2[1] / l2 * rr)
            (ctx.move_to if i == 0 else ctx.line_to)(*a)
            ctx.curve_to(a[0] + (p1[0] - a[0]) * 0.56, a[1] + (p1[1] - a[1]) * 0.56,
                         b[0] + (p1[0] - b[0]) * 0.56, b[1] + (p1[1] - b[1]) * 0.56, *b)
        ctx.close_path()
    return f


def rr(x, y, w, h, r):
    """a rounded rectangle as a path function (r may be (tl, tr, br, bl))"""
    if isinstance(r, (list, tuple)):
        return rpoly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], list(r))
    return lambda ctx: (ctx.new_path(), rrect(ctx, x, y, w, h, r))


def ell(x, y, rx, ry=None, rot=0.0):
    """path: an ellipse (ry defaults to rx: a circle), turned by rot"""
    ry = rx if ry is None else ry
    def f(ctx):
        ctx.new_path(); ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(max(rx, 1e-6), max(ry, 1e-6))
        ctx.arc(0, 0, 1, 0, 2 * math.pi); ctx.restore()
    return f


def both(*paths):
    """several paths as one (for one fill, one clip)"""
    def f(ctx):
        acc = []
        for p in paths:
            p(ctx); acc.append(ctx.copy_path())
        ctx.new_path()
        for a in acc:
            ctx.append_path(a)
    return f


# ---------- fills that give form ----------
class clipped:
    """with clipped(ctx, path): ...   everything drawn inside is cut to the path"""
    def __init__(self, ctx, path):
        self.ctx, self.path = ctx, path
    def __enter__(self):
        self.ctx.save(); self.path(self.ctx); self.ctx.clip(); return self
    def __exit__(self, *a):
        self.ctx.restore()


def paint(ctx, path, col):
    """fill a path with a colour or a gradient"""
    path(ctx)
    if isinstance(col, cairo.Pattern):
        ctx.set_source(col)
    else:
        src(ctx, col)
    ctx.fill()


def lit(ctx, path, col, k=0.16, light=LIGHT):
    """fill the path with col graded along the light: a lighter tone where the light arrives, a darker one where it leaves"""
    path(ctx)
    x0, y0, x1, y1 = ctx.path_extents()
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    r = 0.5 * (abs(light[0]) * (x1 - x0) + abs(light[1]) * (y1 - y0))
    g = cairo.LinearGradient(cx + light[0] * r, cy + light[1] * r, cx - light[0] * r, cy - light[1] * r)
    a, b = tone(col, k), tone(col, -k)
    g.add_color_stop_rgba(0, *a); g.add_color_stop_rgba(0.5, *col) if len(col) == 4 else g.add_color_stop_rgba(0.5, *col, 1.0)
    g.add_color_stop_rgba(1, *b)
    ctx.set_source(g); ctx.fill()


def ball(ctx, x, y, r, col, k=0.3):
    """a sphere: a radial grade from a lit spot at the upper left to a dark limb"""
    g = cairo.RadialGradient(x + LIGHT[0] * r * 0.45, y + LIGHT[1] * r * 0.45, r * 0.05, x, y, r * 1.02)
    g.add_color_stop_rgba(0, *tone(col, k)); g.add_color_stop_rgba(0.55, *col[:3], col[3] if len(col) > 3 else 1.0)
    g.add_color_stop_rgba(1, *tone(col, -k))
    ctx.new_path(); ctx.arc(x, y, r, 0, 2 * math.pi); ctx.set_source(g); ctx.fill()


def _sliver(ctx, path, dx, dy, col):
    """fill the part of the path that a copy of it, moved by dx, dy, does not cover (a bevel on one side)"""
    ctx.save(); path(ctx); ctx.clip()
    path(ctx); x0, y0, x1, y1 = ctx.path_extents()
    ctx.save(); ctx.translate(dx, dy); path(ctx); ctx.restore()
    moved = ctx.copy_path()
    ctx.new_path(); ctx.rectangle(x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 8); ctx.append_path(moved)
    ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); src(ctx, col); ctx.fill()
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.restore()


def hi_edge(ctx, path, w, col=(1, 1, 1, 0.35)):
    """a light bevel along the edges that face the light"""
    _sliver(ctx, path, -LIGHT[0] * w * 1.2, -LIGHT[1] * w * 1.2, col)


def lo_edge(ctx, path, w, col=(0, 0, 0, 0.18)):
    """a dark bevel along the edges that face away from the light"""
    _sliver(ctx, path, LIGHT[0] * w * 1.2, LIGHT[1] * w * 1.2, col)


def form(ctx, path, col, bevel=6, k=0.14, hi=0.3, lo=0.2):
    """the standard solid: graded fill, light bevel, dark bevel"""
    lit(ctx, path, col, k)
    if bevel:
        lo_edge(ctx, path, bevel, alpha(tone(col, -0.6), lo))
        hi_edge(ctx, path, bevel * 0.7, (1, 1, 1, hi))


def gleam(ctx, path, a=0.22, ang=-0.5, pos=0.3, width=0.16, n=2):
    """glass: diagonal bands of light across the path"""
    path(ctx); x0, y0, x1, y1 = ctx.path_extents(); ctx.new_path()
    w, h = x1 - x0, y1 - y0
    with clipped(ctx, path):
        ctx.translate(x0 + w * pos, y0 + h / 2); ctx.rotate(ang)
        L = (w + h) * 1.2
        for i in range(n):
            bw = width * w * (1.0 if i == 0 else 0.35)
            ctx.new_path(); ctx.rectangle(i * width * w * 1.5 - bw / 2, -L, bw, 2 * L); src(ctx, (1, 1, 1, a)); ctx.fill()


def shine(ctx, x, y, w, h, rot=-0.6, a=0.45):
    """a small soft highlight: a rounded streak"""
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    rect(ctx, -w / 2, -h / 2, w, h, (1, 1, 1, a), min(w, h) / 2); ctx.restore()


def ground(ctx, x, y, rx, a=0.26):
    """the contact shadow a thing stands on"""
    soft_shadow(ctx, x, y, rx, max(4.0, rx * 0.11), a)


def strand(ctx, pts, w, col, closed=False, dash=None):
    """a drawn line with round ends (a cord, a seam, a whisker): a mark of its own, never an outline round a shape"""
    ctx.new_path(); ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash:
        ctx.set_dash(dash)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if closed:
        ctx.close_path()
    src(ctx, col); ctx.stroke(); ctx.set_dash([])


def curve(ctx, path, w, col, dash=None):
    """stroke a path function as a drawn line"""
    path(ctx); ctx.set_line_width(w); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if dash:
        ctx.set_dash(dash)
    src(ctx, col); ctx.stroke(); ctx.set_dash([])


def stitches(ctx, path, col, w=3, dash=(10, 9)):
    """a stitched seam along a path"""
    curve(ctx, path, w, col, list(dash))


def steam(ctx, x, y, s, t, n=3, col=(1, 1, 1, 0.6)):
    """curls of steam that rise and fade (they drift, they never loop back on a beat)"""
    for i in range(n):
        ph = (t * 0.45 + i / n) % 1
        xx = x + (i - (n - 1) / 2) * s * 0.34
        yy = y - ph * s
        a = math.sin(ph * math.pi) * (col[3] if len(col) > 3 else 1)
        ctx.new_path(); ctx.move_to(xx, yy)
        ctx.curve_to(xx + s * 0.16, yy - s * 0.14, xx - s * 0.16, yy - s * 0.3, xx + s * 0.04 * math.sin(t * 2 + i), yy - s * 0.46)
        ctx.set_line_width(s * 0.075 * (0.6 + 0.4 * ph)); ctx.set_line_cap(cairo.LINE_CAP_ROUND); src(ctx, (*col[:3], a)); ctx.stroke()


def facet_star(ctx, x, y, r, col, rot=-math.pi / 2, inner=0.46, n=5):
    """a star cut like a gem: every point has a lit half and a shaded half"""
    lt, dk = tone(col, 0.3), tone(col, -0.22)
    for i in range(n):
        a = rot + i * 2 * math.pi / n
        tip = (x + r * math.cos(a), y + r * math.sin(a))
        for side, c in ((-1, lt), (1, dk)):
            b = a + side * math.pi / n
            v = (x + r * inner * math.cos(b), y + r * inner * math.sin(b))
            # which half catches the light depends on where it faces
            nx, ny = math.cos(a + side * math.pi / 2), math.sin(a + side * math.pi / 2)
            cc = lt if nx * LIGHT[0] + ny * LIGHT[1] > 0 else dk
            ctx.new_path(); ctx.move_to(x, y); ctx.line_to(*tip); ctx.line_to(*v); ctx.close_path(); src(ctx, cc); ctx.fill()
    circle(ctx, x, y, r * 0.1, tone(col, 0.45))
