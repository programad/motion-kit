"""Scene transitions: a designed seam between two shots, centred on the cut (which sits on a bar line).

A film lists its seams by the second of the cut; every other cut stays a plain cut:

    from motionkit import transitions as tr
    SEAMS = {
        T.bar_near(8.0):  tr.iris(x=960, y=420),            # the next place opens from the sun
        T.bar_near(16.0): tr.whip(angle=180),               # a whip pan to the left, smeared
        T.bar_near(24.0): tr.veil('mist'),                  # mist thickens over A and thins over B
    }

During a seam both shots are drawn (each under the camera as it was in its own shot) and the seam lays them
together. The outgoing shot keeps moving past its end and the incoming one is already moving before its start, so
nothing freezes. The film's `overlay` (lyrics, captions, logo) is drawn after the seam, never under it.

    python -m motionkit.render film.py --seams out/seams.png    # every seam: before, a quarter, middle, three quarters, after
    python -m motionkit.transitions out/transitions.png         # every kind, on two plain test pictures
    python -m motionkit.transitions --check                     # each starts on A, ends on B, shows no bare canvas,
                                                                # and only a dissolve is a double exposure

The set: plain cut (no entry), dissolve, wipe, brush, iris (any shape), whip, push (zoom through), veil (mist, smoke,
snow), flash, leak (a light leak), wind (a wipe carrying streaks), match (a match cut), paint (B paints in, darkest
first), page (a page turn), slide (B shoves A out), blinds, clock (a radial wipe), tiles, dots (a halftone wipe), doors, spin, panels
(flat colour panels sweep across), glitch (the signal tears). Why these, and what was left out: docs/decisions.md.
"""
import math
import cairo
import numpy as np
from . import core as C


class Seam:
    """one transition: its kind, its length in seconds and how it lays shot A and shot B together"""
    def __init__(self, kind, dur, fn, ease=C.inout, **opts):
        self.kind, self.dur, self.fn, self.ease, self.opts = kind, dur, fn, ease, opts

    def window(self, tc):
        """(start, end) of the seam centred on the cut at tc"""
        return tc - self.dur / 2, tc + self.dur / 2

    def progress(self, t, tc):
        """0 at the start of the seam, 1 at its end (raw, not eased)"""
        a, b = self.window(tc)
        return C.clamp((t - a) / (b - a))

    def draw(self, ctx, t, tc, A, B):
        """lay the two shots (cairo patterns in screen space) together at time t of the seam around the cut tc"""
        u = self.progress(t, tc)
        self.fn(ctx, self.ease(u), A, B, t, u, **self.opts)

    def __repr__(self):
        return f'{self.kind}({self.dur:g}s)'


# ---------- helpers: painting a whole shot ----------
def _col(c):
    if isinstance(c, str):
        from . import style
        return style.CURRENT.col(c)
    return c


def put(ctx, pat, a=1.0, dx=0.0, dy=0.0, s=1.0, cx=None, cy=None, base=False):
    """paint one shot's picture, moved by (dx, dy) and scaled by s about (cx, cy), with opacity a. base=True for the
    picture laid first: its edge pixels are carried past its edge, so a moved picture never leaves a hairline of
    bare canvas where the other one meets it"""
    if a <= 0.002:
        return
    cx = C.W / 2 if cx is None else cx
    cy = C.H / 2 if cy is None else cy
    ctx.save()
    ctx.translate(cx + dx, cy + dy)
    ctx.scale(s, s)
    ctx.translate(-cx, -cy)
    ctx.set_source(pat)
    pat.set_filter(cairo.FILTER_GOOD)
    pat.set_extend(cairo.EXTEND_PAD if base else cairo.EXTEND_NONE)
    ctx.paint_with_alpha(min(1.0, a))
    ctx.restore()


def _avg(ctx, frames):
    """paint the average of several pictures (each a function that paints one): a smear, a motion blur"""
    for i, fn in enumerate(frames):
        ctx.push_group()
        fn()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(1.0 / (i + 1))     # equal weights: sample i is mixed in at 1/(i+1)


def _smooth_speed(fn, u, secs, samples=5, shutter=0.6):
    """the moments to average for a motion blur at progress u of a seam `secs` seconds long: `samples` of them spread
    over the time the shutter is open. fn(u) -> how far the move has gone, in px: a slow moment needs one sample"""
    du = shutter / C.FPS / max(1e-3, secs)
    a, b = C.clamp(u - du / 2), C.clamp(u + du / 2)
    if abs(fn(b) - fn(a)) < 6:
        return [u]
    return [a + (b - a) * i / (samples - 1) for i in range(samples)]


def _dir(angle):
    a = math.radians(angle)
    return math.cos(a), math.sin(a)


def _reach(x, y):
    """the distance from (x, y) to the farthest corner of the screen"""
    return max(math.hypot(x - cx, y - cy) for cx in (0, C.W) for cy in (0, C.H))


def _project(angle):
    """(dx, dy, lo, hi): the wipe axis and the range the screen covers along it"""
    dx, dy = _dir(angle)
    vals = [cx * dx + cy * dy for cx in (0, C.W) for cy in (0, C.H)]
    return dx, dy, min(vals), max(vals)


# ---------- the transitions ----------
def _dissolve(ctx, k, A, B, t, u):
    put(ctx, A, base=True)
    put(ctx, B, k)


def dissolve(dur=0.5):
    """A fades into B. The plainest seam: use it for time passing in the same place"""
    return Seam('dissolve', dur, _dissolve)


def _wipe(ctx, k, A, B, t, u, angle, soft, edge, edge_w):
    dx, dy, lo, hi = _project(angle)
    span = hi - lo + soft * 2 + edge_w
    pos = lo - soft - edge_w + span * k                 # the front of the wipe, along the axis
    put(ctx, A, base=True)
    g = cairo.LinearGradient(dx * (pos - soft), dy * (pos - soft), dx * pos, dy * pos)
    g.add_color_stop_rgba(0, 0, 0, 0, 1)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.save(); ctx.set_source(B); ctx.mask(g); ctx.restore()
    if edge is not None and 0 < k < 1:                  # a band of colour leading the wipe
        c = _col(edge)
        g = cairo.LinearGradient(dx * (pos - soft), dy * (pos - soft), dx * (pos + edge_w), dy * (pos + edge_w))
        g.add_color_stop_rgba(0, *c[:3], 0)
        g.add_color_stop_rgba(0.45, *c[:3], c[3])
        g.add_color_stop_rgba(1, *c[:3], 0)
        ctx.save(); ctx.set_source(g); ctx.paint(); ctx.restore()


def wipe(dur=0.5, angle=0, soft=90, edge=None, edge_w=60):
    """B slides over A behind a soft edge travelling at `angle` (0: left to right, 90: top to bottom); `edge` names a
    colour for a band that leads it"""
    return Seam('wipe', dur, _wipe, angle=angle, soft=soft, edge=edge, edge_w=edge_w)


def _band_path(ctx, x0, x1, y, h, seed, rag):
    """one brush stroke from x0 to x1, h tall at y, with a ragged rounded head (drawn in the wipe's own frame)"""
    r = C.rnd(seed)
    ctx.move_to(x0 - 40, y - h / 2)
    n = 9
    for i in range(n + 1):                              # the top edge, a little uneven
        ctx.line_to(x0 + (x1 - x0) * i / n, y - h / 2 + r.uniform(-rag, rag) * 0.35)
    for i in range(7):                                  # the head: a rough half-round
        a = -math.pi / 2 + math.pi * i / 6
        rr = h / 2 * (0.75 + 0.25 * r.random())
        ctx.line_to(x1 + math.cos(a) * rr * 0.8 + r.uniform(-rag, rag), y + math.sin(a) * rr)
    for i in range(n, -1, -1):
        ctx.line_to(x0 + (x1 - x0) * i / n, y + h / 2 + r.uniform(-rag, rag) * 0.35)
    ctx.line_to(x0 - 40, y + h / 2)
    ctx.close_path()


def _brush(ctx, k, A, B, t, u, angle, col, strokes, lag, seed):
    put(ctx, A, base=True)
    dx, dy, lo, hi = _project(angle)
    side = abs(-dy * C.W) + abs(dx * C.H)              # how wide the screen is across the wipe
    h = side / strokes * 1.25
    cx, cy = C.W / 2, C.H / 2
    mid = cx * dx + cy * dy
    a = math.radians(angle)

    def frame():
        ctx.translate(cx, cy); ctx.rotate(a); ctx.translate(-cx, -cy)

    nose = max(120.0, h * 0.4 + 30)                     # a stroke's rounded head starts wholly outside the screen

    def heads(delay):
        out = []
        for i in range(strokes):                        # each stroke starts a little after the one before
            v = C.clamp((k * (1 + 0.35) - 0.35 * (i * 7 % strokes) / strokes - delay) / (1 - delay))
            out.append(cx - (mid - lo) - nose + (hi - lo + nose + 240) * C.out_cubic(v))
        return out

    span0 = cy - side / 2
    if col is not None:
        ctx.save(); frame(); ctx.new_path()
        for i, x1 in enumerate(heads(0.0)):
            _band_path(ctx, cx - (mid - lo) - nose - 80, x1, span0 + (i + 0.5) * side / strokes, h, seed + i, 14)
        C.fill(ctx, _col(col)); ctx.restore()
    ctx.save(); frame(); ctx.new_path()
    for i, x1 in enumerate(heads(lag)):
        _band_path(ctx, cx - (mid - lo) - nose - 80, x1, span0 + (i + 0.5) * side / strokes, h, seed + 50 + i, 14)
    ctx.restore()
    ctx.save(); ctx.clip(); put(ctx, B); ctx.restore()


def brush(dur=0.7, angle=0, col='accent', strokes=5, lag=0.18, seed=3):
    """broad brush strokes of colour paint across A and B shows through behind them; col=None paints B directly"""
    return Seam('brush', dur, _brush, ease=lambda x: x, angle=angle, col=col, strokes=strokes, lag=lag, seed=seed)


def _iris(ctx, k, A, B, t, u, x, y, shape, ring, ring_w, reach, lead):
    put(ctx, A, base=True)
    if lead is not None:                                # a disc of colour opens first, B follows inside it
        f = _reach(x, y) * reach * C.clamp(u * 1.3) ** 2.2
        if f > 0.5:
            ctx.save(); ctx.new_path()
            if shape is None:
                ctx.arc(x, y, f, 0, C.TAU)
            else:
                shape(ctx, x, y, f)
            C.fill(ctx, _col(lead)); ctx.restore()
        k = C.clamp((u - 0.16) / 0.84) ** 2.2
    r = _reach(x, y) * reach * k
    if r < 0.5:
        return
    ctx.save(); ctx.new_path()
    if shape is None:
        ctx.arc(x, y, r, 0, C.TAU)
    else:
        shape(ctx, x, y, r)
    path = ctx.copy_path()
    ctx.clip(); put(ctx, B); ctx.restore()
    if ring is not None and k < 1:
        ctx.save(); ctx.new_path(); ctx.append_path(path)
        C.stroke(ctx, _col(ring), ring_w * (1 - k) ** 0.5 * C.clamp(r / (2 * ring_w))); ctx.restore()


def iris(dur=0.6, x=None, y=None, shape=None, ring='paper', ring_w=18, reach=1.02, lead=None):
    """B opens from a point of A (a sun, a button, an eye) in a growing circle, or any shape: shape(ctx, x, y, r)
    adds a path of radius r (core.star_path, core.heart_path ...); raise `reach` until a pointed shape covers the
    screen at the end. lead = a colour that opens a few frames before B does, in layers"""
    return Seam('iris', dur, _iris, ease=lambda v: v ** 2.2, x=C.W / 2 if x is None else x, y=C.H / 2 if y is None else y,
                shape=shape, ring=ring, ring_w=ring_w, reach=reach, lead=lead)


def _smear(pat, dx, dy, length):
    """blur a group's pixels along (dx, dy) by `length` px in place (a box blur, run along rows or columns);
    False when the picture has no pixels here (the dry pass) or the move is not along an axis"""
    try:
        surf = pat.get_surface()
    except Exception:
        return False
    if not isinstance(surf, cairo.ImageSurface) or surf.get_format() != cairo.FORMAT_ARGB32:
        return False
    if abs(dx) > 0.98:
        axis = 1
    elif abs(dy) > 0.98:
        axis = 0
    else:
        return False
    w, h = surf.get_width(), surf.get_height()
    sx = abs(pat.get_matrix().xx) or 1.0                  # pattern pixels per screen unit (the render scale)
    n = min(int(round(length * sx)), w // 2 if axis == 1 else h // 2)
    if n < 2:
        return True
    surf.flush()
    px = np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w]
    f = px.astype(np.float32)
    pad = [(0, 0)] * 3
    pad[axis] = (n // 2 + 1, n - n // 2)
    f = np.pad(f, pad, mode='edge')
    c = np.cumsum(f, axis=axis)
    if axis == 1:
        out = (c[:, n:n + w] - c[:, :w]) / n
    else:
        out = (c[n:n + h] - c[:h]) / n
    px[...] = np.clip(out, 0, 255).astype(np.uint8)
    surf.mark_dirty()
    return True


def _whip(ctx, k, A, B, t, u, angle, samples, shutter, ease_):
    dx, dy = _dir(angle)
    L = abs(dx) * C.W + abs(dy) * C.H

    def at(kk):
        def fn():
            put(ctx, A, dx=-dx * L * kk, dy=-dy * L * kk, base=True)
            put(ctx, B, dx=dx * L * (1 - kk), dy=dy * L * (1 - kk))
        return fn

    du = shutter / C.FPS / max(1e-3, ctx_dur[0])          # one frame's shutter, in units of seam progress
    k0, k1 = ease_(C.clamp(u - du / 2)), ease_(C.clamp(u + du / 2))
    kk = ease_(u)
    length = abs(k1 - k0) * L
    if length < 2:
        at(kk)(); return
    ctx.push_group(); at(kk)(); pic = ctx.pop_group()
    if _smear(pic, dx, dy, length):
        ctx.set_source(pic); ctx.paint()
    else:
        _avg(ctx, [at(ease_(C.clamp(u + du * (i / (samples - 1) - 0.5)))) for i in range(samples)])


ctx_dur = [0.35]


def whip(dur=0.35, angle=0, samples=9, shutter=0.5):
    """a whip pan: A rushes out and B rushes in from the side (angle 0 moves the picture right to left, as the camera
    turns right), smeared along the move; always covers the screen, so no bare edge"""
    def fn(ctx, k, A, B, t, u, **o):
        ctx_dur[0] = dur
        _whip(ctx, k, A, B, t, u, **o)
    return Seam('whip', dur, fn, ease=lambda v: v, angle=angle, samples=samples, shutter=shutter, ease_=C.inout)


def _puffs(ctx, t, cover, col, seed, n=26, hole=None):
    """soft blobs of colour drifting over the screen; `cover` 0..1 is how much of it they hide"""
    if cover <= 0.002:
        return
    r = C.rnd(seed)
    c = _col(col)
    for i in range(n):
        x = r.uniform(-0.1, 1.1) * C.W + math.sin(t * 0.7 + i) * 40 + t * r.uniform(-60, 60)
        y = r.uniform(-0.1, 1.1) * C.H + math.cos(t * 0.5 + i * 1.7) * 30
        rad = r.uniform(0.18, 0.38) * C.W * (0.6 + 0.6 * cover)
        if hole is not None:                             # keep the middle open: push the puff out past the hole
            d = math.hypot(x - C.W / 2, y - C.H / 2) or 1
            if d < hole + rad * 0.3:
                k = (hole + rad * 0.3) / d
                x, y = C.W / 2 + (x - C.W / 2) * k, C.H / 2 + (y - C.H / 2) * k
        g = cairo.RadialGradient(x, y, 0, x, y, rad)
        g.add_color_stop_rgba(0, *c[:3], min(1, cover * 0.95))
        g.add_color_stop_rgba(0.55, *c[:3], min(1, cover * 0.6))
        g.add_color_stop_rgba(1, *c[:3], 0)
        ctx.set_source(g); ctx.arc(x, y, rad, 0, C.TAU); ctx.fill()
    C.src(ctx, C.alpha(c, C.clamp((cover - 0.8) / 0.2) ** 1.5)); ctx.paint()     # fully hidden at the swap


def _veil(ctx, k, A, B, t, u, veil_kind, col, seed):
    kind = veil_kind
    cover = math.sin(math.pi * u) ** 1.6                  # thickens over A, thins over B; whole at the middle
    put(ctx, A if u < 0.5 else B, base=True)
    if kind == 'snow':
        c = _col(col)
        r = C.rnd(seed)
        C.src(ctx, C.alpha(c, cover * 0.5)); ctx.paint()
        ctx.new_path()
        for i in range(260):
            x = (r.uniform(0, C.W) + t * r.uniform(30, 90)) % (C.W + 40) - 20
            y = (r.uniform(0, C.H) + t * r.uniform(120, 260)) % (C.H + 40) - 20
            ctx.new_sub_path(); ctx.arc(x, y, r.uniform(3, 9) * (0.5 + cover), 0, C.TAU)
        C.fill(ctx, C.alpha(c, min(1, cover * 1.6)))
        C.src(ctx, C.alpha(c, C.clamp((cover - 0.7) / 0.3))); ctx.paint()
    else:
        _puffs(ctx, t, cover, col, seed, 30 if kind == 'smoke' else 24)


def veil(kind='mist', dur=0.9, col=None, seed=5):
    """mist, smoke or snow thickens over A until it hides it, and thins away over B (col: the veil's colour, 'paper'
    for mist and snow, 'muted' for smoke)"""
    col = col or ('muted' if kind == 'smoke' else 'paper')
    return Seam(kind, dur, _veil, ease=lambda x: x, veil_kind=kind, col=col, seed=seed)


def _flash(ctx, k, A, B, t, u, col):
    put(ctx, A if u < 0.5 else B, base=True)
    c = _col(col)
    a = 1 - abs(2 * u - 1)
    C.src(ctx, C.alpha(c, a ** 0.6)); ctx.paint()


def flash(dur=0.4, col='paper'):
    """a flash through white (or any colour): A burns out, B comes back from it. A hit, a photo, a memory"""
    return Seam('flash', dur, _flash, ease=lambda x: x, col=col)


def _leak(ctx, k, A, B, t, u, col, col2):
    put(ctx, A, base=True)
    put(ctx, B, C.smooth(C.lin(u, 0.3, 0.7)))
    a = math.sin(math.pi * u)
    ctx.save(); ctx.set_operator(cairo.OPERATOR_SCREEN)
    for c, x, y, rad in ((col, -0.2 + 1.3 * u, 0.3, 0.75), (col2, 1.1 - 1.2 * u, 0.85, 0.6)):
        cc = _col(c)
        g = cairo.RadialGradient(x * C.W, y * C.H, 0, x * C.W, y * C.H, rad * C.W)
        g.add_color_stop_rgba(0, *cc[:3], 0.95 * a)
        g.add_color_stop_rgba(0.5, *cc[:3], 0.45 * a)
        g.add_color_stop_rgba(1, *cc[:3], 0)
        ctx.set_source(g); ctx.paint()
    ctx.restore()


def leak(dur=0.8, col='accent', col2='primary'):
    """a light leak: warm light sweeps across as A gives way to B. Softer than a flash; a memory, a new morning"""
    return Seam('leak', dur, _leak, ease=lambda x: x, col=col, col2=col2)


def _wind(ctx, k, A, B, t, u, angle, col, seed):
    _wipe(ctx, k, A, B, t, u, angle, 220, None, 0)
    dx, dy, lo, hi = _project(angle)
    pos = lo - 220 + (hi - lo + 440) * k
    c = _col(col)
    r = C.rnd(seed)
    ctx.save(); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(70):                                   # streaks and specks carried on the front of the wind
        along = pos + r.uniform(-260, 160) + r.uniform(0, 1) * 160 * math.sin(u * 3 + i)
        across = r.uniform(-0.6, 0.6) * (C.W + C.H)
        x, y = C.W / 2 + dx * (along - (C.W / 2 * dx + C.H / 2 * dy)) - dy * across, \
            C.H / 2 + dy * (along - (C.W / 2 * dx + C.H / 2 * dy)) + dx * across
        ln = r.uniform(40, 160) * math.sin(math.pi * u)
        ctx.move_to(x, y); ctx.line_to(x - dx * ln, y - dy * ln)
        C.src(ctx, C.alpha(c, 0.35 + 0.4 * r.random()))
        ctx.set_line_width(r.uniform(3, 8)); ctx.stroke()
    ctx.restore()


def wind(dur=0.7, angle=0, col='paper', seed=9):
    """a wind wipe: a wide soft front carries streaks and specks across, and B is behind it"""
    return Seam('wind', dur, _wind, angle=angle, col=col, seed=seed)


def _cover(c, q, extent):
    """the smallest scale about q that, with q drawn at c, still covers 0..extent"""
    s = 1.0
    if q > 1:
        s = max(s, c / q)
    if extent - q > 1:
        s = max(s, (extent - c) / (extent - q))
    return s


def _match(ctx, k, A, B, t, u, a, b, push):
    px, py = C.mix(a[0], b[0], k), C.mix(a[1], b[1], k)     # where the matched shape is on screen now
    zoom = 1 + push * math.sin(math.pi * u)

    def lay(pat, q, alpha, base=False):
        s = max(zoom, _cover(px, q[0], C.W), _cover(py, q[1], C.H))
        put(ctx, pat, alpha, dx=px - q[0], dy=py - q[1], s=s, cx=q[0], cy=q[1], base=base)

    lay(A, a, 1.0, True)
    lay(B, b, C.smooth(C.lin(u, 0.36, 0.64)))                # the shapes are on each other by now: a short mix


def match(a, b, dur=0.6, push=0.04):
    """a match cut: the shape at `a` in shot A (a sun, a wheel, a button) and the shape at `b` in shot B are slid
    onto each other while A dissolves into B, so the eye stays on the shape. Both pictures are scaled just enough to
    cover the screen while they slide"""
    return Seam('match', dur, _match, a=a, b=b, push=push)


def _hole(ctx, x, y, r, soft):
    """a mask that is open in a circle of radius r about (x, y), with a soft rim `soft` px wide outside it"""
    g = cairo.RadialGradient(x, y, max(0.0, r), x, y, max(0.0, r) + soft)
    g.add_color_stop_rgba(0, 0, 0, 0, 1)
    g.add_color_stop_rgba(0.5, 0, 0, 0, 0.5)
    g.add_color_stop_rgba(1, 0, 0, 0, 0)
    return g


def _push(ctx, k, A, B, t, u, x, y, depth, col, secs):
    def near(v):                                         # how close the camera has come to the point of A
        return 1 + depth * 3.2 * C.clamp(v) ** 2.6

    def far(v):                                          # B, seen through it, settling as the camera arrives
        return 1 + depth * 0.35 * (1 - C.out_cubic(C.lin(v, 0.25, 1.0)))

    R = _reach(x, y)
    _avg(ctx, [lambda v=v: put(ctx, A, 1.0, s=near(v), cx=x, cy=y, base=True)
               for v in _smooth_speed(lambda v: near(v) * R, u, secs)])
    open_ = C.lin(u, 0.18, 0.86)                         # the point opens like a doorway one walks through
    if open_ > 0:
        r = R * 1.02 * open_ ** 2.4
        soft = 24 + 0.35 * r
        if open_ >= 1:
            put(ctx, B, s=far(u), base=True)
        else:
            ctx.push_group()
            _avg(ctx, [lambda v=v: put(ctx, B, s=far(v), base=True) for v in _smooth_speed(lambda v: far(v) * R, u, secs, 3)])
            ctx.pop_group_to_source()
            ctx.mask(_hole(ctx, x, y, r - soft * 0.3 * (1 - open_), soft * C.smooth(C.clamp(open_ * 4))))
    if col is not None:
        _puffs(ctx, t, math.sin(math.pi * u) ** 2 * 0.85, col, 21)


def push(dur=0.7, x=None, y=None, depth=1.6, col=None):
    """push through: the camera rushes into a point of A (a window, a screen, a cloud), the point opens like a doorway
    and the camera lands in B. The two are never laid over each other. col adds a bank of cloud or spray of that colour
    to push through"""
    return Seam('push', dur, _push, ease=lambda v: v, x=C.W / 2 if x is None else x, y=C.H / 2 if y is None else y,
                depth=depth, col=col, secs=dur)


def _lum_mask(B, u, soft=0.18):
    """a mask that lets B in darkest first (an ink drawing painting itself in), or None if B has no pixels here"""
    try:
        s = B.get_surface()
    except Exception:
        return None
    if not isinstance(s, cairo.ImageSurface) or s.get_format() != cairo.FORMAT_ARGB32:
        return None
    w, h = s.get_width(), s.get_height()
    s.flush()
    px = np.ndarray((h, s.get_stride() // 4, 4), np.uint8, s.get_data())[:, :w, :3].astype(np.float32)
    lum = (0.11 * px[..., 0] + 0.59 * px[..., 1] + 0.3 * px[..., 2]) / 255
    thr = -soft + (1 + 2 * soft) * u                   # rises from below black to above white
    a = np.clip((thr - lum) / soft + 0.5, 0, 1)
    m = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    st = m.get_stride()
    buf = np.ndarray((h, st), np.uint8, m.get_data())
    buf[:, :w] = (a * 255).astype(np.uint8)
    m.mark_dirty()
    p = cairo.SurfacePattern(m)
    p.set_matrix(B.get_matrix())
    return p


def _paint_in(ctx, k, A, B, t, u):
    put(ctx, A, base=True)
    m = _lum_mask(B, k)
    if m is None:
        put(ctx, B, k)
        return
    ctx.save(); ctx.set_source(B); ctx.mask(m); ctx.restore()


def paint(dur=0.9):
    """B paints itself in over A, its darkest parts first (the ink, then the colours, then the light)"""
    return Seam('paint', dur, _paint_in)


def _page(ctx, k, A, B, t, u, back, slant, from_right):
    # the fold: a line that sweeps across the screen; the turned flap is A's part past the fold, mirrored over it
    W, H = C.W, C.H
    reach = W * (1 + abs(slant)) + 60
    sl = slant * H
    out = abs(sl) / 2 + 12                                  # a leaning fold starts wholly outside the screen
    xf = C.mix(W + out, -reach + W, k) if from_right else C.mix(-out, reach, k)

    def fold_x(y):
        return xf + sl * (y / H - 0.5)

    def side(keep_left):
        def path():
            far = -4 * W if keep_left else 5 * W
            ctx.move_to(fold_x(-10), -10); ctx.line_to(fold_x(H + 10), H + 10)
            ctx.line_to(far, H + 10); ctx.line_to(far, -10); ctx.close_path()
        return path

    a_side, b_side = side(from_right), side(not from_right)
    put(ctx, B, 1.0, base=True)
    ctx.save(); a_side(); ctx.clip()
    put(ctx, A, 1.0, base=True)
    ctx.restore()
    # the shadow the lifted page throws on B, next to the fold
    sd = 1 if from_right else -1
    g = cairo.LinearGradient(fold_x(H / 2), 0, fold_x(H / 2) + sd * 90, 0)
    g.add_color_stop_rgba(0, 0, 0, 0, 0.35 * math.sin(math.pi * u)); g.add_color_stop_rgba(1, 0, 0, 0, 0)
    ctx.save(); b_side(); ctx.clip(); ctx.set_source(g); ctx.paint(); ctx.restore()
    # the flap: the back of the turned page, as wide as what has been turned, laid over A from the fold
    wf = (W - xf) if from_right else xf
    if wf > 1:
        def flap():
            ctx.move_to(fold_x(-10), -10); ctx.line_to(fold_x(H + 10), H + 10)
            ctx.line_to(fold_x(H + 10) - sd * wf * 0.92, H + 10); ctx.line_to(fold_x(-10) - sd * wf * 0.92, -10)
            ctx.close_path()
        ctx.save(); a_side(); ctx.clip()
        ctx.save(); flap(); ctx.clip()
        put(ctx, A, 0.18)                                                   # the print shows through the paper
        ctx.restore()
        flap(); C.src(ctx, C.alpha(_col(back), 0.86)); ctx.fill()
        g2 = cairo.LinearGradient(fold_x(H / 2), 0, fold_x(H / 2) - sd * wf * 0.92, 0)
        g2.add_color_stop_rgba(0, 0, 0, 0, 0.0); g2.add_color_stop_rgba(0.75, 0, 0, 0, 0.12); g2.add_color_stop_rgba(1, 0, 0, 0, 0.3)
        flap(); ctx.set_source(g2); ctx.fill()
        flap(); C.src(ctx, C.alpha(_col('ink'), 0.8)); ctx.set_line_width(4); ctx.stroke()
        ctx.restore()


def page(dur=0.8, back='paper', slant=0.18, from_right=True):
    """a page turn: shot A is a page that lifts from its right edge (from_right=False: its left) and turns over,
    showing its paper back and a shadow while shot B lies underneath. slant leans the fold (a hand turns a corner first)"""
    return Seam('page', dur, _page, back=back, slant=slant, from_right=from_right)


KINDS = {
    'dissolve': dissolve, 'wipe': wipe, 'brush': brush, 'iris': iris, 'whip': whip, 'push': push, 'veil': veil,
    'flash': flash, 'leak': leak, 'wind': wind, 'match': match, 'paint': paint, 'page': page,
}


# ---------- more seams: shapes that carry the cut (slide, blinds, clock, tiles, dots, doors, spin, panels, glitch) ----------
def _slide(ctx, k, A, B, t, u, angle, gap, col):
    dx, dy = _dir(angle)
    ext = abs(dx) * C.W + abs(dy) * C.H + gap
    if gap > 0 and col is not None:
        ctx.save(); C.src(ctx, _col(col)); ctx.paint(); ctx.restore()
    else:
        put(ctx, A, base=True)                      # under both: no hairline where the two pictures meet
    put(ctx, A, dx=-dx * ext * k, dy=-dy * ext * k)
    put(ctx, B, dx=dx * ext * (1 - k), dy=dy * ext * (1 - k))


def slide(dur=0.6, angle=0, gap=0, col=None):
    """B shoves A out of the frame: both travel together along `angle` (0: A leaves to the left and B follows from
    the right; 90: A leaves upward; 180: to the right). gap = px of the colour `col` between them (a gutter, like
    two pages). For "meanwhile, next door" and for a list of places"""
    return Seam('slide', dur, _slide, angle=angle, gap=gap, col=col)


def _blinds(ctx, k, A, B, t, u, n, vertical, lag):
    put(ctx, A, base=True)
    span = (C.W if vertical else C.H) / n
    ctx.save(); ctx.new_path()
    for i in range(n):
        ki = C.inout(C.clamp((u - lag * i / max(1, n - 1)) / (1 - lag)))
        if ki <= 0:
            continue
        w = span * ki + (1.0 if ki >= 1 else 0.0)
        if vertical:
            ctx.rectangle(i * span, 0, w, C.H)
        else:
            ctx.rectangle(0, i * span, C.W, w)
    ctx.clip(); put(ctx, B); ctx.restore()


def blinds(dur=0.7, n=9, vertical=False, lag=0.45):
    """B opens in strips like a blind, one strip after another (lag 0: all together). A window, a new day, a list"""
    return Seam('blinds', dur, _blinds, ease=lambda v: v, n=n, vertical=vertical, lag=lag)


def _clock(ctx, k, A, B, t, u, x, y, start, hand, hand_w, ccw):
    put(ctx, A, base=True)
    if k <= 0:
        return
    R = _reach(x, y) + 20
    a0 = math.radians(start)
    a1 = a0 + (-1 if ccw else 1) * C.TAU * k
    ctx.save(); ctx.new_path(); ctx.move_to(x, y)
    (ctx.arc_negative if ccw else ctx.arc)(x, y, R, a0, a1)
    ctx.close_path(); ctx.clip(); put(ctx, B); ctx.restore()
    if hand is not None and k < 1:
        w = hand_w * math.sin(math.pi * min(1.0, k * 6)) ** 0.5 if k < 1 / 12 else hand_w * (1 - C.in_cubic(C.lin(k, 0.85, 1.0)))
        if w > 0.4:
            ctx.save()
            C.line(ctx, [(x, y), (x + math.cos(a1) * R, y + math.sin(a1) * R)], _col(hand), w)
            ctx.restore()


def clock(dur=0.8, x=None, y=None, start=-90, hand='paper', hand_w=14, ccw=False):
    """a clock wipe: B is swept in round (x, y) by a hand that starts at `start` degrees (-90: twelve o'clock).
    Time passing, a deadline, a radar. Put (x, y) on a clock or a dial of A when there is one"""
    return Seam('clock', dur, _clock, x=C.W / 2 if x is None else x, y=C.H / 2 if y is None else y, start=start,
                hand=hand, hand_w=hand_w, ccw=ccw)


def _tiles(ctx, k, A, B, t, u, cols, lag, angle, round_):
    put(ctx, A, base=True)
    size = C.W / cols
    rows = int(math.ceil(C.H / size))
    dx, dy = _dir(angle)
    vals = [(i + 0.5) * dx + (j + 0.5) * dy for i in (0, cols - 1) for j in (0, rows - 1)]
    lo, hi = min(vals), max(vals)
    ctx.save(); ctx.new_path()
    for j in range(rows):
        for i in range(cols):
            d = (((i + 0.5) * dx + (j + 0.5) * dy) - lo) / max(1e-6, hi - lo)
            ki = C.out_cubic(C.clamp((u - lag * d) / (1 - lag)))
            if ki <= 0:
                continue
            h = size * ki / 2 + (0.6 if ki >= 1 else 0.0)
            cx, cy = (i + 0.5) * size, (j + 0.5) * size
            if round_ and ki < 1:
                C.rrect(ctx, cx - h, cy - h, 2 * h, 2 * h, size * 0.5 * (1 - ki))
            else:
                ctx.rectangle(cx - h, cy - h, 2 * h, 2 * h)
    ctx.clip(); put(ctx, B); ctx.restore()


def tiles(dur=0.8, cols=12, lag=0.6, angle=35, round_=True):
    """B grows in as a grid of tiles, a wave of them travelling along `angle`. A dashboard, pixels, a board game,
    anything built from parts"""
    return Seam('tiles', dur, _tiles, ease=lambda v: v, cols=cols, lag=lag, angle=angle, round_=round_)


def _dots(ctx, k, A, B, t, u, cell, lag, angle):
    put(ctx, A, base=True)
    dx, dy, lo, hi = _project(angle)
    rmax = cell * 0.75                                   # at this radius the dots of a staggered grid cover it all
    ctx.save(); ctx.new_path()
    j = 0
    y = -cell / 2
    while y < C.H + cell:
        x = -cell / 2 + (cell / 2 if j % 2 else 0)
        while x < C.W + cell:
            d = ((x * dx + y * dy) - lo) / (hi - lo)
            ki = C.inout(C.clamp((u - lag * d) / (1 - lag)))
            if ki > 0:
                ctx.new_sub_path(); ctx.arc(x, y, rmax * ki, 0, C.TAU)
            x += cell
        y += cell * 0.866
        j += 1
    ctx.clip(); put(ctx, B); ctx.restore()


def dots(dur=0.8, cell=120, lag=0.55, angle=0):
    """a halftone wipe: B grows in as rows of dots that swell until they join, a wave of them travelling along
    `angle`. Print, comics, pop: the playful one"""
    return Seam('dots', dur, _dots, ease=lambda v: v, cell=cell, lag=lag, angle=angle)


def _doors(ctx, k, A, B, t, u, vertical, close, edge, edge_w):
    # opening: A's halves leave over B; closing: B's halves arrive over A
    kk = k if not close else 1 - k
    put(ctx, B if not close else A, base=True)
    half = (C.H if vertical else C.W) / 2
    off = (half + edge_w) * kk
    full_w = max(edge_w, 1e-6)
    moving = A if not close else B
    for sgn in (-1, 1):
        ctx.save(); ctx.new_path()
        if vertical:
            ctx.rectangle(0, (0 if sgn < 0 else half) + sgn * off, C.W, half)
        else:
            ctx.rectangle((0 if sgn < 0 else half) + sgn * off, 0, half, C.H)
        ctx.clip()
        put(ctx, moving, dx=0 if vertical else sgn * off, dy=sgn * off if vertical else 0)
        ctx.restore()
        if edge is not None and 0 < kk < 1:
            c = _col(edge)
            edge_w = full_w * C.smooth(C.clamp(off / (2.0 * full_w)))      # the rim comes out as the doors part
            if vertical:
                C.rect(ctx, 0, half + sgn * off - (edge_w if sgn > 0 else 0), C.W, edge_w, c)
            else:
                C.rect(ctx, half + sgn * off - (edge_w if sgn > 0 else 0), 0, edge_w, C.H, c)


def doors(dur=0.7, vertical=False, close=False, edge=None, edge_w=10):
    """A parts in the middle like sliding doors and B is behind it (close=True: B's two halves shut over A).
    vertical=True parts it up and down. A lift, a shop, a reveal; `edge` gives the doors a rim of that colour"""
    return Seam('doors', dur, _doors, vertical=vertical, close=close, edge=edge, edge_w=edge_w)


def _turned(ctx, pat, a, rot, s, base=False):
    if a <= 0.002:
        return
    ctx.save()
    ctx.translate(C.W / 2, C.H / 2); ctx.rotate(rot); ctx.scale(s, s); ctx.translate(-C.W / 2, -C.H / 2)
    ctx.set_source(pat)
    pat.set_filter(cairo.FILTER_GOOD)
    pat.set_extend(cairo.EXTEND_PAD if base else cairo.EXTEND_NONE)
    ctx.paint_with_alpha(min(1.0, a))
    ctx.restore()


def _spin(ctx, k, A, B, t, u, turn, zoom, secs):
    cover = lambda r: abs(math.cos(r)) + (max(C.W, C.H) / min(C.W, C.H)) * abs(math.sin(r))      # hides the corners at angle r

    def go(v):                                           # A winds up and is fastest at the cut
        return C.clamp(v / 0.56) ** 2.6

    def come(v):                                         # B comes out of the turn and settles
        return (1 - C.clamp((v - 0.44) / 0.56)) ** 2.6

    def a_at(v):
        r = turn * go(v)
        return lambda: _turned(ctx, A, 1.0, r, max(cover(r), 1 + zoom * go(v)), base=True)

    def b_at(v):
        r = -turn * come(v)
        return lambda: _turned(ctx, B, 1.0, r, max(cover(r), 1 + zoom * come(v)), base=True)

    R = math.hypot(C.W, C.H) / 2
    mix = C.smooth(C.lin(u, 0.44, 0.56))                 # the swap happens while both are a blur
    if mix < 1:
        _avg(ctx, [a_at(v) for v in _smooth_speed(lambda v: go(v) * turn * R, u, secs, 7)])
    if mix > 0:
        ctx.push_group()
        _avg(ctx, [b_at(v) for v in _smooth_speed(lambda v: come(v) * turn * R, u, secs, 7)])
        ctx.pop_group_to_source(); ctx.paint_with_alpha(mix)


def spin(dur=0.6, turn=0.5, zoom=0.5):
    """the picture twists away and the next one untwists into place (turn in radians, kept small): a dizzy cut, a
    plot twist, "meanwhile". Both are fastest at the cut and smeared there, and are scaled just enough that no corner
    shows"""
    return Seam('spin', dur, _spin, ease=lambda v: v, turn=turn, zoom=zoom, secs=dur)


def _panels(ctx, k, A, B, t, u, cols, angle, lag):
    dx, dy, lo, hi = _project(angle)
    n = len(cols)
    span = hi - lo
    put(ctx, A, base=True)

    def front(i):                                        # panel i's leading edge along the axis, 0..1 of the screen
        return C.inout(C.clamp((u - lag * i) / (1 - lag * n)))

    def half_plane(f):
        pos = lo + span * f
        px, py = dx * pos, dy * pos
        R = C.W + C.H
        ctx.new_path()
        C.poly(ctx, [(px - dy * R, py + dx * R), (px + dy * R, py - dx * R),
                     (px + dy * R - dx * 2 * R, py - dx * R - dy * 2 * R), (px - dy * R - dx * 2 * R, py + dx * R - dy * 2 * R)])

    for i, c in enumerate(cols):
        f = front(i)
        if f > 0:
            ctx.save(); half_plane(f); C.fill(ctx, _col(c)); ctx.restore()
    f = front(n)
    if f > 0:
        ctx.save(); half_plane(f); ctx.clip(); put(ctx, B); ctx.restore()


def panels(dur=0.9, cols=('primary', 'accent', 'paper'), angle=0, lag=0.12):
    """flat colour panels sweep across one after another and the last one uncovers B: the motion-graphics wipe.
    Brand colours, so the seam belongs to the film; for a new chapter, a title, a change of subject"""
    return Seam('panels', dur, _panels, ease=lambda v: v, cols=tuple(cols), angle=angle, lag=lag)


def _glitch(ctx, k, A, B, t, u, seed, bands, px, tint):
    rn = C.rnd(seed * 97 + int(u * 9))                   # the tear changes nine times across the seam
    amt = math.sin(math.pi * u) ** 1.5
    put(ctx, A if u < 0.5 else B, base=True)
    y = 0.0
    while y < C.H:
        h = rn.uniform(0.4, 1.6) * C.H / bands
        shift = rn.uniform(-1, 1) * px * amt * (1.0 if rn.random() < 0.6 else 0.15)
        swap = rn.random() < C.smooth(C.lin(u, 0.2, 0.8))         # more and more bands already show B
        ctx.save(); ctx.new_path(); ctx.rectangle(0, y, C.W, h + 1); ctx.clip()
        pat = B if swap else A
        pat.set_extend(cairo.EXTEND_REFLECT)
        ctx.translate(shift, 0); ctx.set_source(pat); pat.set_filter(cairo.FILTER_GOOD); ctx.paint()
        if tint is not None and abs(shift) > px * 0.35 * amt and amt > 0.05:
            c = _col(tint)
            ctx.set_source_rgba(c[0], c[1], c[2], 0.22 * amt); ctx.paint()
        ctx.restore()
        pat.set_extend(cairo.EXTEND_NONE)
        y += h


def glitch(dur=0.4, seed=1, bands=9, px=140, tint='primary'):
    """the signal tears: bands of the picture are shoved sideways, more of them already showing B, until B holds.
    For a digital break only (a crash, a dropped call, a hack), one seed per seam"""
    return Seam('glitch', dur, _glitch, ease=lambda v: v, seed=seed, bands=bands, px=px, tint=tint)


# ---------- in the renderer ----------
class _Held:
    """the camera as it was inside one shot: the outgoing shot keeps its last view, the incoming one its first"""
    def __init__(self, cam, lo, hi):
        self.cam, self.lo, self.hi = cam, lo, hi

    def _t(self, t):
        return min(max(t, self.lo), self.hi)

    def apply(self, ctx, t, p=1.0):
        """the camera's transform at t, held inside the shot"""
        return self.cam.apply(ctx, self._t(t), p)

    def view(self, t):
        """the camera's view at t, held inside the shot"""
        return self.cam.view(self._t(t))

    def still(self, t):
        """is the camera at rest at t (held inside the shot)"""
        return self.cam.still(self._t(t))

    def __getattr__(self, name):
        return getattr(self.cam, name)


def table(m):
    """the seams of a film as [(start, end, cut, seam, shot A, shot B)], checked: a seam sits on a cut and stays inside
    the two shots it joins"""
    out = []
    seams = getattr(m, 'SEAMS', None) or {}
    cuts = [s[0] for s in m.SHOTS[1:]]
    for tc, sm in sorted(seams.items()):
        if isinstance(sm, str):
            sm = KINDS[sm]()
        i = min(range(len(cuts)), key=lambda j: abs(cuts[j] - tc)) if cuts else None
        if i is None or abs(cuts[i] - tc) > 1e-3:
            raise ValueError(f'the seam at {tc:.3f}s is not on a cut (cuts: {", ".join(f"{c:.2f}" for c in cuts)})')
        a, b = m.SHOTS[i], m.SHOTS[i + 1]
        t0, t1 = sm.window(tc)
        if t0 < a[0] + 1e-3 or t1 > b[1] - 1e-3:
            raise ValueError(f'the {sm.kind} seam at {tc:.2f}s ({sm.dur:g} s) is longer than the shots it joins allow')
        out.append((t0, t1, cuts[i], sm, a, b))
    for x, y in zip(out, out[1:]):
        if x[1] > y[0] + 1e-6:
            raise ValueError(f'the seams at {x[2]:.2f}s and {y[2]:.2f}s overlap')
    return out


def at(seams, t):
    """the seam in progress at t, or None"""
    for s in seams:
        if s[0] <= t < s[1]:
            return s
    return None


def check(m, seams):
    """findings: a seam centred off the bar line (on a film with a beat map), unless its cut is listed in OFFBEAT"""
    tr = getattr(m, 'TRACK', None)
    off = getattr(m, 'OFFBEAT', {})
    bad = []
    if tr is None or not (tr.bars or tr.beats):
        return bad
    for t0, t1, tc, sm, a, b in seams:
        if any(abs(tc - k) < 1e-3 for k in off):
            continue
        bar = tr.bar_near(tc)
        if abs(bar - tc) > 0.05:
            bad.append(f'  the {sm.kind} seam at {tc:.3f}s is {abs(bar - tc):.3f}s from the bar line ({bar:.3f}s): '
                       f'centre it with T.bar_near, or list the cut in OFFBEAT with a reason')
    return bad


def words_alpha(seams, t):
    """How strongly the words that belong to one shot (its heading, its name chips) show at t, for a film that draws
    them in its overlay, above the seams: 1 between seams; through a seam the outgoing shot's words fade out by the
    cut and the incoming shot's fade in after it, so two layers of words never cross-fade and no seam carries words
    off the frame (craft LABELS check). seams: the film's SEAMS dict. In the overlay:
    `a = transitions.words_alpha(SEAMS, t)`, then draw the words of the shot at t with alpha a."""
    for tc, sm in sorted((seams or {}).items()):
        if isinstance(sm, str):
            sm = KINDS[sm]()
        a, b = sm.window(tc)
        if a <= t < tc:
            return C.smooth((tc - t) / max(1e-6, tc - a))
        if tc <= t < b:
            return C.smooth((t - tc) / max(1e-6, b - tc))
    return 1.0


# ---------- a sheet of every kind ----------
def _demo_film():
    """a small film of two plain pictures joined by every kind of seam, for the review sheet"""
    import types
    from . import look, style
    import os
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))

    def pic_a(ctx, t):
        look.backdrop(ctx, t, 'bg')
        look.block(ctx, lambda: ctx.arc(1300, 430, 170, 0, C.TAU), 'accent')
        look.block(ctx, lambda: C.rrect(ctx, -60, 760, C.W + 120, 400, 0), 'secondary', shadow=False)
        look.title(ctx, 'A', 520, 640, 300, 'primary')

    def pic_b(ctx, t):
        look.backdrop(ctx, t, 'ink')
        look.block(ctx, lambda: ctx.arc(640, 430, 150, 0, C.TAU), 'paper')
        look.block(ctx, lambda: C.rrect(ctx, -60, 820, C.W + 120, 400, 0), 'primary', shadow=False)
        look.title(ctx, 'B', 1400, 640, 300, 'accent')

    kinds = [('dissolve', dissolve()), ('wipe', wipe(edge='paper')), ('brush', brush()), ('iris', iris(x=1300, y=430)),
             ('iris star', iris(x=1300, y=430, shape=lambda ctx, x, y, r: C.star_path(ctx, x, y, r, r * 0.5), reach=2.1)),
             ('whip', whip()), ('push', push(x=1300, y=430, col='paper')), ('mist', veil('mist')),
             ('smoke', veil('smoke')), ('snow', veil('snow')), ('flash', flash()), ('leak', leak()),
             ('wind', wind()), ('match', match((640, 430), (1300, 430)))      # this seam goes from B to A
             , ('paint', paint()), ('page', page()),
             ('slide', slide(gap=60, col='ink')), ('blinds', blinds()), ('clock', clock(x=1300, y=430)), ('tiles', tiles()),
             ('dots', dots()), ('doors', doors(edge='ink')), ('spin', spin()), ('panels', panels()), ('glitch', glitch())]
    shots, seams, t = [], {}, 0.0
    for i in range(len(kinds) + 1):
        shots.append((t, t + 1.0, pic_a if i % 2 == 0 else pic_b))
        if i:
            seams[t] = kinds[i - 1][1]
        t += 1.0
    return types.SimpleNamespace(DUR=t, SHOTS=shots, SEAMS=seams, _dir='.')


# ---------- the check: python -m motionkit.transitions --check ----------
MIXES = ('dissolve', 'leak', 'mist', 'smoke', 'snow', 'flash', 'paint')      # these lay one picture over the other, or hide both, by design


def _seam_frame(sm, pics, u, k=0.25):
    """the seam at its progress u over two still pictures: (h, w, 4) float32"""
    w, h = int(C.W * k), int(C.H * k)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(out)
    ctx.scale(k, k)
    pats = []
    for s in pics:
        p = cairo.SurfacePattern(s)
        p.set_matrix(cairo.Matrix(k, 0, 0, k, 0, 0))
        pats.append(p)
    t0, _ = sm.window(5.0)
    sm.draw(ctx, t0 + u * sm.dur, 5.0, *pats)
    out.flush()
    return np.ndarray((h, w, 4), np.uint8, out.get_data()).astype(np.float32)


def check_one(name, sm, k=0.25):
    """what is wrong with one seam between two still pictures: [problem, ...]. It starts as A and ends as B (no jump at
    either end), it never shows the bare canvas, and unless it is a mix by design the two pictures are laid over each
    other in no more than a fifth of the screen, except for a moment at the cut"""
    w, h = int(C.W * k), int(C.H * k)
    pics = []
    for tone in ((0.1, 0.2, 0.9), (0.95, 0.75, 0.1)):    # flat apart, so any mix of the two is seen for what it is
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        c = cairo.Context(s)
        c.set_source_rgb(*tone); c.paint(); s.flush()
        pics.append(s)
    a, b = (np.ndarray((h, w, 4), np.uint8, s.get_data()).astype(np.float32)[..., :3] for s in pics)
    bad = []
    for u, want, word in ((0.0005, a, 'starts'), (0.9995, b, 'ends')):
        off = np.abs(_seam_frame(sm, pics, u, k)[..., :3] - want).mean(axis=2)
        q = 10
        worst = off[:h // q * q, :w // q * q].reshape(h // q, q, w // q, q).mean(axis=(1, 3)).max()
        if worst > 12:
            bad.append(f'{name}: {word} with a jump of {worst:.0f} grey levels')
    mixed = []
    axis = b[0, 0] - a[0, 0]
    for i in range(1, 24):
        f = _seam_frame(sm, pics, i / 24, k)
        if f[..., 3].min() < 250:
            bad.append(f'{name}: lets the bare canvas through at {i / 24:.0%}')
            break
        at = ((f[..., :3] - a[0, 0]) @ axis) / (axis @ axis)          # 0 = A, 1 = B, between = both at once
        away = np.linalg.norm(f[..., :3] - a[0, 0] - at[..., None] * axis, axis=2)
        mixed.append(float(((at > 0.2) & (at < 0.8) & (away < 25)).mean()))
    if name.split()[0] not in MIXES and sum(m > 0.2 for m in mixed) > 5:
        bad.append(f'{name}: the two pictures lie over each other for {sum(m > 0.2 for m in mixed) / 24:.0%} of the seam')
    return bad


def check_all(verbose=True):
    """check_one on every seam of the demo film, after a planted fault (a plain dissolve that calls itself a push, and a
    seam that jumps at its start). Returns the problems, as lines"""
    m = _demo_film()
    bad = []
    jump = Seam('jump', 0.5, lambda ctx, k, A, B, t, u: put(ctx, B, base=True))
    if not check_one('push', dissolve()) or not check_one('jump', jump):
        bad.append('transitions: the check does not see its own planted faults')
    n = 0
    for sm in list(m.SEAMS.values()) + [push(), iris(lead='accent'), blinds(vertical=True), doors(close=True), doors(vertical=True, edge='ink'), clock(ccw=True)]:
        n += 1
        bad += check_one(sm.kind, sm)
    if verbose:
        print('\n'.join('  ' + b for b in bad) + ('\n' if bad else '') + f'transitions: {n} seams, {len(bad)} problem{"" if len(bad) == 1 else "s"}')
    return bad


if __name__ == '__main__':
    import sys
    from . import render
    if '--check' in sys.argv:
        sys.exit(1 if check_all() else 0)
    m = _demo_film()
    render._film = m
    m.SHOTS = sorted(m.SHOTS, key=lambda s: s[0])
    render.prepare(m)
    print(render.seam_sheet(m, sys.argv[1] if len(sys.argv) > 1 else 'out/transitions.png'))
