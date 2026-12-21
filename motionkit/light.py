"""Drawn light: one light source as data, and what it does to a flat picture. Every function takes the same
`Light`, so one light that moves drives a whole shot: the shadows swing, the rim turns, the flare slides, the
window's patch drifts.

    from motionkit import light
    L = light.Light(1500, 260, 'sun')                    # where it is, its colour (a brand name), strength k = 1
    D = light.day(0.3)                                   # or the time of day from one number; D.light is the Light
    light.sky(ctx, D, t)                                 # the sky of that hour with its sun or moon (on depth.sky)

    light.cast(ctx, L, lambda: C.rrect(ctx, x, y, w, h, 20))    # the shadow of a shape on the ground it stands on
    man = light.cutout(ctx, lambda: F.person(ctx, x, gy, 420, 'pop-sam'), light.box(x, gy, 420))
    light.lit(ctx, L, man, ground=gy)                    # a drawn thing: shadow, itself, form shade and rim, drawn once
    light.long_shadow(ctx, L, path_fn)                   # the flat-design long shadow of a mark, a letter, a card
    light.rim(ctx, L, shape); light.shade(ctx, L, shape) # one at a time: the bright edge, the two-tone form shade
    light.window(ctx, L, (x, y, w, h), floor=gy)         # the patch a window throws, with the bars' shadows
    light.window(ctx, L, win, floor=gy, beam=0.16)       # ... and the lit air between the glass and the patch
    light.rays(ctx, L, t, trees)                         # god rays through the gaps of what stands before the light
    light.rays(ctx, L, t, wall, gaps=holes)              # ... only through the openings named (a wall with windows)
    light.flare(ctx, L, light.covered(ctx, L, trees))    # ghosts, a ring and a streak on the line through the centre
    L = L.times(light.warm_up(t, 2.0))                   # a lamp: warm_up, dying, beat and flicker give its strength
    light.dark(ctx, L, 0.6); light.glow(ctx, L)          # the dark a lamp leaves round its reach; its halo

Shapes: every function that takes a shape takes the kind of path function `look.block` takes (it adds the shape to
the current path), or a `cutout` (anything drawn, captured once: a person from figure.py, a tree, a house).

Rules it keeps: a strength of 0 draws nothing; a light that moves smoothly moves everything it throws smoothly
(nothing here is random per frame: the rays breathe on slow sines, the lamp curves are eased over several frames);
colours are brand names (`sun`, `moon`, `dusk`, `dawn`, `night`, `sky` are mixed from the brand unless it names
them); everything is drawn under `bleed()`. Full-frame soft things (rays, glow, dark) are worked out on a small
map and scaled up, so a call is cheap enough for every frame of a film.

Cost, ms per call at 1920x1080 (`python -m motionkit.light` measures them again and runs the module's checks):
day 0.0, sky 2.4, ambient 0.9, cast 0.1 (a path) / 1.3 (a person), long_shadow 2.3 (a card) / 6.1 (a five-letter
word), rim 0.8 / 2.4, shade 0.6 / 1.7, lit 5.5 (a person: shadow, form shade and rim), window 0.1 (floor) /
1.2 (wall) / 5.5 (with the beam), occlusion 0.1, covered 0.1, rays 13 (17 with gaps), flare 2.0, glow 0.7,
dark 6.4 (two lights); the lamp curves and `throw` cost nothing. A `cutout` is taken once, not per frame.
"""
import math
from contextlib import contextmanager
from dataclasses import dataclass, replace
import numpy as np
import cairo
from . import core as C
from . import style
from . import depth

FLOOR = 0.38        # how much of the floor's depth the screen shows: a shadow thrown 100 px toward the viewer falls 38 px down
REACH = 5.0         # the longest shadow, in heights of the thing that casts it (a light on the horizon would throw it for ever)
BACK = -0.2         # a light's depth when it gives none, in screen widths: behind the picture, so shadows come forward
LOW = 90.0          # px above the ground under which a light loses its shadows (the last of a sunset)
CELL = 6            # screen px per cell of the small maps (rays, cover)
NA, NR = 720, 160   # the rays' polar map: angles round the light, steps out to the farthest corner

TONES = {           # colours of light a brand may name in "colors"; otherwise each is mixed from the brand's own
    'sun':  lambda s: C.mixc(s.accent, s.paper, 0.55),
    'lamp': lambda s: C.mixc(s.accent, s.paper, 0.45),
    'moon': lambda s: C.mixc(s.paper, s.soft, 0.3),
    'dusk': lambda s: C.mixc(s.accent, _tone('alarm'), 0.3),
    'dawn': lambda s: C.mixc(s.accent, s.paper, 0.45),
}


def _tone(name):
    from . import scenes
    return scenes.tone(name)


def _col(c):
    """a colour by brand name, by light tone (TONES), by scene tone (sky, night ...), or a tuple passed through"""
    if not isinstance(c, str):
        return c
    s = style.CURRENT
    if c in s.colors:
        return s.colors[c]
    if c in TONES:
        return TONES[c](s)
    return _tone(c)


# ---------- the light as data ----------
@dataclass(frozen=True)
class Light:
    """a light source as data: where it is on the screen (x, y), its colour (a brand name or a tuple), its strength
    k (0 off .. 1), its depth z in px (negative: behind the picture, shadows come toward the viewer; None: BACK)
    and the radius r of the source itself (a sun's disc, a bulb). far=True: a light so far away (the sun, the
    moon) that its rays are parallel: every shadow it throws points the same way, and every rim and form shade
    turns the same way, wherever the thing stands (judged from the middle of the screen); light.day's light is far"""
    x: float
    y: float
    col: object = 'sun'
    k: float = 1.0
    z: float = None
    r: float = 44.0
    far: bool = False

    def at(self, x, y):
        """the same light at another place"""
        return replace(self, x=x, y=y)

    def times(self, k):
        """the same light, its strength multiplied by k (a lamp curve, a fade)"""
        return replace(self, k=self.k * k)

    def depth(self):
        """its depth in px: z, or BACK screen widths when it gives none"""
        return BACK * C.W if self.z is None else self.z


def of(v):
    """a Light from what a film may pass: a Light, a Day (its light), a dict of Light's fields, or (x, y[, col[, k]])"""
    if isinstance(v, Light):
        return v
    if isinstance(v, Day):
        return v.light
    if isinstance(v, dict):
        return Light(**v)
    return Light(*v)


def box(x, y, h, w=None, up=1.2):
    """the box round a thing h tall standing on (x, y), with room for raised arms: for cutout() and its shadow"""
    w = h * 0.95 if w is None else w
    return (x - w / 2, y - h * up, w, h * up + h * 0.04)


# ---------- time of day ----------
@dataclass(frozen=True)
class Day:
    """one moment of the day (light.day): light (the sun's or the moon's Light), sun and moon (x, y), top and bottom
    (the sky's colours), night (0..1, the stars), warm (0..1, the glow of dawn and dusk), amb (the colour and alpha
    that lie over the land at that hour), horizon (y), r (the sun's radius) and k (the number it came from)"""
    k: float
    light: Light
    sun: tuple
    moon: tuple
    top: tuple
    bottom: tuple
    night: float
    warm: float
    amb: tuple
    horizon: float
    r: float = 48.0


def _keys(keys, k):
    for (k0, a), (k1, b) in zip(keys, keys[1:]):
        if k <= k1:
            u = C.smooth((k - k0) / (k1 - k0))
            return tuple(C.mixc(x, y, u) for x, y in zip(a, b))
    return keys[-1][1]


def day(k, horizon=None, cx=None, rx=None, ry=None, r=None):
    """the time of day from one number, round the clock: 0 midnight, 0.25 dawn, 0.5 noon, 0.75 dusk, 1 midnight
    again. The sun rises on the left, tops out over cx and sets on the right on an arc rx wide and ry high over the
    horizon (y); the moon rides the same arc half a day behind. Returns a Day: where both are, the sky's colours,
    the Light of the hour (warm and low at dawn and dusk, pale at noon, the moon's at night; its strength is 0 as
    it crosses the horizon, so the sun hands over to the moon unseen; a far light, so its shadows are parallel) and
    the tint the land takes"""
    k = k % 1.0
    W, H = C.W, C.H
    hz = H * 0.72 if horizon is None else horizon
    cx = W / 2 if cx is None else cx
    rx = W * 0.4 if rx is None else rx
    ry = hz - H * 0.13 if ry is None else ry
    r = H * 0.045 if r is None else r
    a = C.TAU * (k - 0.25)
    es = math.sin(a)                                            # the sun's height: 1 at noon, 0 on the horizon
    sun = (cx - math.cos(a) * rx, hz - es * ry)
    moon = (cx + math.cos(a) * rx * 0.86, hz + es * ry * 0.9)
    night = C.smooth((-es - 0.04) / 0.34)
    warm = C.smooth(1 - abs(es) / 0.42) * (1 - 0.6 * night)
    s = style.CURRENT
    sky_, ngt = _col('sky'), _col('night')
    N = (C.mixc(ngt, s.ink, 0.55), C.mixc(ngt, s.primary, 0.22))
    from .scenes import deep_sky
    DAWN = (C.mixc(deep_sky(0.4), ngt, 0.25), C.mixc(_col('dawn'), s.paper, 0.2))
    NOON = (C.mixc(sky_, ngt, 0.2), C.mixc(sky_, s.paper, 0.45))
    DUSK = (C.mixc(C.mixc(ngt, s.primary, 0.45), _col('dusk'), 0.18), _col('dusk'))
    GOLD = (C.mixc(deep_sky(0.5), ngt, 0.1), C.mixc(_col('dawn'), s.paper, 0.15))     # noon straight to dusk would pass through grey
    top, bottom = _keys(((0.0, N), (0.18, N), (0.26, DAWN), (0.37, NOON), (0.62, NOON), (0.69, GOLD), (0.75, DUSK), (0.83, N), (1.0, N)), k)
    if es >= 0:
        lk = C.smooth(es / 0.22)
        col = C.mixc(C.mixc(_col('dusk'), _col('sun'), 0.35), C.mixc(_col('sun'), s.paper, 0.35), C.smooth(es / 0.55))
        lt = Light(sun[0], sun[1], col, lk, None, r, far=True)
    else:
        lt = Light(moon[0], moon[1], _col('moon'), 0.5 * C.smooth(-es / 0.22), None, r * 0.8, far=True)
    amb_c = C.mixc(_col('dusk'), C.mixc(ngt, s.ink, 0.45), C.clamp(night * 1.6))
    amb = (amb_c[0], amb_c[1], amb_c[2], 0.5 * night + 0.1 * warm * (1 - night))
    return Day(k, lt, sun, moon, top, bottom, night, warm, amb, hz, r)


def sky(ctx, D, t=0.0, stars=110, discs=True, seed=1):
    """the whole screen as the sky of the hour D (light.day): depth.sky's gradient in the hour's colours, the stars
    coming out as night falls (each twinkles slowly on its own clock), the glow round a low sun, and the sun and the
    moon on their arc, cut off at the horizon"""
    depth.sky(ctx, D.top, D.bottom)
    s = style.CURRENT
    with C.bleed():
        if D.night > 0.01 and stars:
            rn = C.rnd(seed * 71 + 5)
            c = C.mixc(s.paper, _col('moon'), 0.4)
            for i in range(stars):
                x, y, r_ = rn.uniform(-60, C.W + 60), rn.uniform(-40, D.horizon), rn.uniform(1.4, 3.6)
                tw = 0.55 + 0.45 * math.sin(t * rn.uniform(0.5, 1.6) + i)
                C.circle(ctx, x, y, r_, C.alpha(c, D.night * tw * (0.35 + 0.65 * (1 - y / max(1.0, D.horizon)) ** 0.6)))
        if not discs:
            return
        ctx.save()
        ctx.new_path(); ctx.rectangle(-C.W, -C.H * 3, C.W * 3, C.H * 3 + D.horizon); ctx.clip()
        es = (D.horizon - D.sun[1])
        if es > -C.H * 0.2:                                     # the sun: a wide warm glow when it is low, then its disc
            sc = C.mixc(_col('dusk'), C.mixc(_col('sun'), s.paper, 0.3), C.smooth(es / (C.H * 0.34)))
            up = C.smooth((es + C.H * 0.2) / (C.H * 0.2))
            _blob(ctx, D.sun[0], D.sun[1], C.H * (0.42 + 0.3 * D.warm), C.H * (0.42 + 0.14 * D.warm), sc, (0.3 + 0.4 * D.warm) * up)
            C.circle(ctx, D.sun[0], D.sun[1], D.r, C.alpha(C.mixc(sc, s.paper, 0.55), up))
        em = (D.horizon - D.moon[1])
        if em > -C.H * 0.08 and D.night > 0.01:                 # the moon: a crescent, cut from its disc
            mc, mr = _col('moon'), D.r * 0.88
            _blob(ctx, D.moon[0], D.moon[1], mr * 5, mr * 5, mc, 0.22 * D.night)
            ctx.new_path(); ctx.rectangle(D.moon[0] - mr - 2, D.moon[1] - mr - 2, 2 * mr + 4, 2 * mr + 4); ctx.clip()
            ctx.push_group()
            C.circle(ctx, D.moon[0], D.moon[1], mr, mc)
            ctx.set_operator(cairo.OPERATOR_DEST_OUT)
            C.circle(ctx, D.moon[0] - mr * 0.42, D.moon[1] - mr * 0.16, mr * 0.86, (0, 0, 0, 1))
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(D.night)
        ctx.restore()


def ambient(ctx, D, a=1.0):
    """the tint of the hour over everything drawn so far (the land goes blue and dark at night, a little warm at
    dawn and dusk): call it after the place and before what glows by itself (lit windows, lamps, the lit cutouts)"""
    al = D.amb[3] * a
    if al <= 0.004:
        return
    with C.bleed():
        ctx.save(); ctx.identity_matrix()
        ctx.set_source_rgba(D.amb[0], D.amb[1], D.amb[2], al); ctx.paint()
        ctx.restore()


# ---------- small maps: soft things are worked out small and scaled up ----------
@contextmanager
def _screen(ctx):
    """draw in screen px (1920x1080), whatever the camera does"""
    ctx.save(); ctx.identity_matrix(); ctx.scale(C.RS, C.RS)
    try:
        yield
    finally:
        ctx.restore()


def _to_screen(ctx, x, y):
    dx, dy = ctx.user_to_device(x, y)
    return dx / C.RS, dy / C.RS


def _argb(a, col):
    """an (h, w) map of alpha 0..1 as a cairo surface in one colour (premultiplied)"""
    h, w = a.shape
    al = np.clip(a * col[3], 0, 1) * 255.0
    arr = np.empty((h, w, 4), np.float32)
    arr[..., 0], arr[..., 1], arr[..., 2], arr[..., 3] = al * col[2], al * col[1], al * col[0], al
    return cairo.ImageSurface.create_for_data(bytearray(arr.astype(np.uint8).tobytes()), cairo.FORMAT_ARGB32, w, h)


def _lay(ctx, surf, x, y, w, h, pad=False):
    """paint a small surface over the box (x, y, w, h) of the current space, smoothly scaled up"""
    p = cairo.SurfacePattern(surf)
    p.set_filter(cairo.FILTER_BILINEAR)
    p.set_extend(cairo.EXTEND_PAD if pad else cairo.EXTEND_NONE)
    sw, sh = surf.get_width(), surf.get_height()
    p.set_matrix(cairo.Matrix(1, 0, 0, 1, -x, -y) * cairo.Matrix(sw / w, 0, 0, sh / h, 0, 0))
    ctx.save()
    if not pad:
        ctx.new_path(); ctx.rectangle(x, y, w, h); ctx.clip()
    ctx.set_source(p); ctx.paint()
    ctx.restore()


_FALL = {}


def _fall(n=96):
    """a round falloff, 1 in the middle to 0 at the rim, as an (n, n) map"""
    if n not in _FALL:
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        d = np.hypot(xx + 0.5 - n / 2, yy + 0.5 - n / 2) / (n / 2 - 1)
        _FALL[n] = np.clip(1 - d * d, 0, 1) ** 2
    return _FALL[n]


def _blob(ctx, x, y, rx, ry, col, a):
    """a soft round light in one colour, rx by ry about (x, y): a small sprite scaled up (a cairo radial gradient
    over the same area costs five times as much)"""
    if a <= 0.004 or rx <= 0.5 or ry <= 0.5:
        return
    c = _col(col)
    _lay(ctx, _argb(_fall(), (c[0], c[1], c[2], c[3] * min(1.0, a))), x - rx, y - ry, 2 * rx, 2 * ry)


def glow(ctx, L, r=None, a=0.55, at=None, ry=None):
    """the soft light round the source itself (a sun's halo, a bulb's): r px wide (default 5 times the source), in
    the light's colour, as strong as the light. at = (x, y) and ry lay the same light somewhere else as a pool: the
    oval a lamp leaves on a floor or a wall"""
    L = of(L)
    if L.k <= 0.004:
        return
    r = L.r * 5 if r is None else r
    x, y = (L.x, L.y) if at is None else at
    with C.bleed():
        _blob(ctx, x, y, r, r if ry is None else ry, L.col, a * min(1.0, L.k))


CORE = 0.25        # a lamp's light in the dark falls to half a quarter of the way out to its reach, and to nothing at it
DARK = 0.5          # the dark's own colour by default: the brand's night taken this far toward its ink


def clear_map(lights, w, h, cell, reach):
    """how much of the dark each light clears, as an (h, w) map of 0 (dark) .. 1 (lit), one cell every `cell`
    screen px; lights = [(screen x, screen y, strength)]. A light falls off as a real one does, bright at the
    source and soft far out (half its strength at CORE of its reach, none past its reach), and lights add up: two
    lamps across a room leave two pools with the dark between them, never one grey wash"""
    yy, xx = _grid(h, w)
    tot = np.zeros((h, w), np.float32)
    r0 = max(1.0, CORE * reach)
    for sx, sy, k in lights:
        if k <= 0.004:
            continue
        d2 = ((xx + 0.5) * cell - sx) ** 2 + ((yy + 0.5) * cell - sy) ** 2
        tot += min(1.0, k) / (1.0 + d2 / (r0 * r0)) * np.clip(1 - d2 / (reach * reach), 0, 1) ** 2
    return np.clip(tot, 0, 1)


def _clear_wide(lights, w, h, cell, reach):
    """the clearing light.dark used before round 4: a wide lit middle and a quick fall to the dark, the lights
    joined (kept only for the fog check's self-test: it washes a room with three lamps to one grey haze)"""
    yy, xx = _grid(h, w)
    keep = np.ones((h, w), np.float32)
    for sx, sy, k in lights:
        if k <= 0.004:
            continue
        d2 = ((xx + 0.5) * cell - sx) ** 2 + ((yy + 0.5) * cell - sy) ** 2
        c = np.clip(1 - d2 / (reach * reach), 0, 1)
        keep *= 1 - min(1.0, k) * c * c * (3 - 2 * c)
    return 1 - keep


_CLEAR = [clear_map]    # the clearing dark() uses (the fog check swaps in a broken one for its self-test)


def dark(ctx, lights, level=0.6, reach=620, col=None, cell=12):
    """the dark that light leaves: the whole screen goes `level` dark (in a brand colour; default the brand's night
    deepened toward its ink, so a dark room's corners read as dark) except round each light, which clears it by
    its strength: fully at the source, half a quarter of the way to `reach` px, not at all past it (clear_map). A
    lamp that is off (k = 0) leaves it all dark, so a lamp's curve (warm_up, dying, beat) lights the room and lets
    it go, and three lamps leave three pools. lights: one Light or a list. Call it after the room and before what
    the dark must not cover (the lamp's own glow, lit cutouts)"""
    if level <= 0.004:
        return
    ls = [of(v) for v in (lights if isinstance(lights, (list, tuple)) and lights and not isinstance(lights[0], (int, float)) else [lights])]
    w, h = -(-C.W // cell), -(-C.H // cell)
    keep = 1 - _CLEAR[0]([_to_screen(ctx, L.x, L.y) + (L.k,) for L in ls], w, h, cell, reach)
    dc = _col(col) if col is not None else C.mixc(_col('night'), style.CURRENT.ink, DARK)
    with C.bleed(), _screen(ctx):
        _lay(ctx, _argb(keep, (dc[0], dc[1], dc[2], dc[3] * min(1.0, level))), 0, 0, w * cell, h * cell, pad=True)


_GRIDS = {}


def _grid(h, w):
    if (h, w) not in _GRIDS:
        _GRIDS[(h, w)] = tuple(np.mgrid[0:h, 0:w].astype(np.float32))
    return _GRIDS[(h, w)]


# ---------- cutouts: a drawn thing captured once ----------
class Cut:
    """a drawn thing captured once (light.cutout): paint() lays it on the picture; cast, rim, shade and lit take it
    as their shape, so a person is drawn once however many things the light does to it. box = (x, y, w, h) round it"""

    def __init__(self, pat, m, box_):
        self.pat, self.m, self.box = pat, m, box_
        self._soft = {}

    def paint(self, ctx, a=1.0):
        """lay the captured thing on the picture where it was drawn (a fades it as one thing)"""
        if a <= 0.004:
            return
        ctx.save(); ctx.set_matrix(self.m)
        ctx.set_source(self.pat); ctx.paint_with_alpha(min(1.0, a))
        ctx.restore()

    def alpha(self):
        """(its coverage as an (h, w) array of 0..255, the device x and y of that array's corner), or None while
        the film is only being measured (no pixels then)"""
        s = self.pat.get_surface()
        if not isinstance(s, cairo.ImageSurface):
            return None
        s.flush()
        w, h = s.get_width(), s.get_height()
        if w < 1 or h < 1:
            return None
        arr = np.ndarray((h, w, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
        ox, oy = s.get_device_offset()
        return arr[..., 3], -ox, -oy

    def outline(self, rows=150):
        """its silhouette as a path, read from the pixels in about `rows` bands: path() adds it to the current path
        in the cutout's own coordinates (so a transform bends it like any shape). None while only measuring"""
        got = self.alpha()
        if got is None:
            return None
        a, x0, y0 = got
        h, w = a.shape
        step = max(2, h // rows)
        n = -(-h // step)
        full = np.zeros((n * step, w), np.uint8); full[:h] = a
        cov = np.zeros((n, w + 2), np.int8)
        cov[:, 1:-1] = full.reshape(n, step, w).max(axis=1) > 100
        d = np.diff(cov, axis=1)
        rs, cs = np.nonzero(d == 1)
        re, ce = np.nonzero(d == -1)
        runs = [[] for _ in range(n)]
        for r, a_, b_ in zip(rs.tolist(), cs.tolist(), ce.tolist()):
            runs[r].append((a_, b_))
        inv = cairo.Matrix(*self.m); inv.invert()
        P = lambda px, py: inv.transform_point(x0 + px, y0 + py)
        quads = []
        for i in range(n):
            ya, yb = i * step + step / 2, (i + 1) * step + step / 2
            cur, nxt = runs[i], runs[i + 1] if i + 1 < n else []
            if i == 0:
                quads += [(P(a_, 0), P(b_, 0), P(b_, ya), P(a_, ya)) for a_, b_ in cur]
            if cur and len(cur) == len(nxt) and all(a1 < b0 and a0 < b1 for (a0, b0), (a1, b1) in zip(cur, nxt)):
                quads += [(P(a0, ya), P(b0, ya), P(b1, yb), P(a1, yb)) for (a0, b0), (a1, b1) in zip(cur, nxt)]
            else:                                           # the shape forks or ends here: square bands meet in the middle
                ym = (ya + yb) / 2
                quads += [(P(a_, ya), P(b_, ya), P(b_, ym), P(a_, ym)) for a_, b_ in cur]
                quads += [(P(a_, ym), P(b_, ym), P(b_, yb), P(a_, yb)) for a_, b_ in nxt]
        return quads


def _quads(ctx, quads):
    for q in quads:
        ctx.move_to(*q[0]); ctx.line_to(*q[1]); ctx.line_to(*q[2]); ctx.line_to(*q[3]); ctx.close_path()


def _user_box(ctx):
    """the screen as a box of the current space"""
    pts = [ctx.device_to_user(px, py) for px, py in ((0, 0), (C.W * C.RS, 0), (0, C.H * C.RS), (C.W * C.RS, C.H * C.RS))]
    x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
    return (x0, y0, max(p[0] for p in pts) - x0, max(p[1] for p in pts) - y0)


def cutout(ctx, draw, box=None):
    """capture what draw() draws (a person, a tree, a prop: anything) without painting it yet, as a Cut. box =
    (x, y, w, h) round it (light.box for a standing thing) keeps the work small; without it the whole screen is
    captured. Then: light.lit(ctx, L, cut, ground=y), or cast / cut.paint / shade / rim one by one"""
    m = ctx.get_matrix()
    b = _user_box(ctx) if box is None else box
    ctx.save()
    ctx.new_path(); ctx.rectangle(*b); ctx.clip()
    ctx.new_path()
    ctx.push_group()
    try:
        draw()
    finally:
        pat = ctx.pop_group()
        ctx.restore()
    return Cut(pat, m, b)


def _extents(ctx, path_fn):
    ctx.save(); ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    ctx.new_path(); ctx.restore()
    return (x0, y0, x1 - x0, y1 - y0)


def _cut_of(ctx, shape, pad=2.0):
    """a shape as a Cut: a Cut as it is, a path function filled"""
    if isinstance(shape, Cut):
        return shape
    x, y, w, h = _extents(ctx, shape)

    def fill():
        ctx.new_path(); shape()
        ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
    return cutout(ctx, fill, (x - pad, y - pad, w + 2 * pad, h + 2 * pad))


# ---------- cast shadows ----------
def throw(L, x, ground, floor=FLOOR, reach=REACH):
    """where a light throws the shadow of a point 1 px above the ground at (x, ground): (kx, ky, k). The shadow
    lies kx px to the side (always away from the light) and ky px down the screen for every px of height, so it
    grows as the light comes down, up to `reach` heights; k is how strong it is (the light's strength, fading out
    in the last LOW px before the light meets the ground: no light from below)"""
    L = of(L)
    hl = ground - L.y
    if hl <= 0 or L.k <= 0:
        return 0.0, 0.0, 0.0
    if L.far:                                                   # parallel rays: every point throws the same way
        x = C.W / 2
    kx = (x - L.x) / hl
    ky = -L.depth() / hl * floor
    n = math.hypot(kx, ky)
    if n > reach:
        kx, ky = kx * reach / n, ky * reach / n
    if abs(ky) < 0.02:
        ky = 0.02 if ky >= 0 else -0.02                         # a light in the picture's own plane: still a sliver to see
    return kx, ky, L.k * C.smooth(hl / LOW)


def _shadow_matrix(kx, ky, gy):
    """the transform that lays a standing shape down as its shadow: (x, y) -> (x + (gy - y) kx, gy + (gy - y) ky)"""
    return cairo.Matrix(1, 0, -kx, -ky, kx * gy, gy * (1 + ky))


def cast(ctx, L, shape, ground=None, at=None, col='ink', a=0.3, tip=0.45, soft=0.0, floor=FLOOR, reach=REACH):
    """the shadow of a shape on the ground it stands on, thrown away from the light and longer as the light gets
    lower. shape: a path function (as for look.block) or a cutout; ground = y of the ground line under it (default:
    the shape's lowest point), at = x of its foot (default: its middle). col and a: the shadow's brand colour and
    alpha at the foot, paling to a * tip at its far end; soft = px of blur (drawn small, scaled up). Draw it before
    the thing itself. Returns the point where the top of the shape lands, or None when no shadow is drawn"""
    L = of(L)
    cut = shape if isinstance(shape, Cut) else None
    bx, by, bw, bh = cut.box if cut else _extents(ctx, shape)
    gy = by + bh if ground is None else ground
    fx = bx + bw / 2 if at is None else at
    kx, ky, k = throw(L, fx, gy, floor, reach)
    al = a * min(1.0, k)
    if al <= 0.004 or bh <= 0:
        return None
    c = _col(col)
    A = _shadow_matrix(kx, ky, gy)
    grad = C.lgrad(0, gy, 0, by, [(0, C.alpha(c, al)), (1, C.alpha(c, al * tip))])
    with C.bleed():
        if soft > 0.3:
            _soft_shadow(ctx, _cut_of(ctx, shape), A, c, al, tip, gy, soft)
        elif cut is None:
            ctx.save(); ctx.transform(A)
            ctx.new_path(); shape()
            ctx.set_source(grad); ctx.fill()
            ctx.restore()
        else:
            quads = cut.outline()
            if quads:
                ctx.save(); ctx.set_matrix(cut.m); ctx.transform(A)
                ctx.new_path(); _quads(ctx, quads)
                ctx.set_source(grad); ctx.fill()
                ctx.restore()
    return (fx + (gy - by) * kx, gy + (gy - by) * ky)


def _soft_shadow(ctx, cut, A, c, al, tip, gy, sigma):
    """a blurred shadow: the cutout's coverage made small, blurred, tinted and laid down under the shadow transform"""
    got = cut.alpha()
    if got is None:
        return
    a, x0, y0 = got
    k = math.sqrt(abs(cut.m.xx * cut.m.yy - cut.m.xy * cut.m.yx))       # device px per unit of the cutout's space
    sd = sigma * k
    f = max(1, int(sd / 2.0))
    h, w = a.shape
    hh, ww = -(-h // f), -(-w // f)
    full = np.zeros((hh * f, ww * f), np.float32); full[:h, :w] = a
    pad = int(math.ceil(3 * sd / f)) + 1
    sm = np.pad(full.reshape(hh, f, ww, f).mean(axis=(1, 3)), pad)
    sm = depth.blur_array(sm, sd / f) / 255.0
    H2 = sm.shape[0]
    by = cut.box[1]
    # the shadow pales from the foot to the far end: the rows of the small map run from the top of the shape down
    ys = cut.m.transform_point(0, gy)[1], cut.m.transform_point(0, by)[1]
    row_dev = y0 + (np.arange(H2, dtype=np.float32) - pad + 0.5) * f
    u = np.clip((row_dev - ys[0]) / ((ys[1] - ys[0]) or 1.0), 0, 1)
    sm = sm * (1 + (tip - 1) * u)[:, None]
    surf = _argb(sm, (c[0], c[1], c[2], c[3] * al))
    p = cairo.SurfacePattern(surf); p.set_filter(cairo.FILTER_BILINEAR)
    p.set_matrix(cairo.Matrix(*cut.m) * cairo.Matrix(1, 0, 0, 1, -x0, -y0) * cairo.Matrix(1 / f, 0, 0, 1 / f, pad, pad))
    bx, by_, bw, bh = cut.box
    e = 3 * sigma
    ctx.save(); ctx.set_matrix(cut.m); ctx.transform(A)
    ctx.new_path(); ctx.rectangle(bx - e, by_ - e, bw + 2 * e, bh + 2 * e); ctx.clip()
    ctx.set_source(p); ctx.paint()
    ctx.restore()


def long_shadow(ctx, L, path_fn, length=None, height=None, col='ink', a=0.22, fade=1.0, reach=REACH):
    """the flat-design long shadow of a mark seen flat on (an icon, a letter, a word, a badge, a card): the shape
    swept away from the light, paling to nothing by `fade` (0 = a solid band) with the distance swept. The cast
    shadow's special case: the mark stands `height` px off the page (default: half its size) under a light |z| px
    above it, so the sweep is height * distance / |z| long and grows as the light comes down or moves away;
    `length` px overrides it. Draw it before the mark. Returns the sweep (dx, dy), or None when nothing is drawn"""
    L = of(L)
    ctx.save(); ctx.new_path(); path_fn()                       # the mark's path is built once, then only copied
    x0, y0, x1, y1 = ctx.path_extents()
    mark, flat = ctx.copy_path(), ctx.copy_path_flat()
    ctx.new_path(); ctx.restore()
    bx, by, bw, bh = x0, y0, x1 - x0, y1 - y0
    if bw <= 0 or bh <= 0 or L.k <= 0.004:
        return None
    cx, cy = bx + bw / 2, by + bh / 2
    dx, dy = (C.W / 2 - L.x, C.H / 2 - L.y) if L.far else (cx - L.x, cy - L.y)
    dist = math.hypot(dx, dy)
    if dist < 1e-6:
        return None
    size = max(bw, bh)
    if length is None:
        length = min(reach * size, (size * 0.5 if height is None else height) * dist / max(1.0, abs(L.depth())))
    vx, vy = dx / dist * length, dy / dist * length
    al = a * min(1.0, L.k)
    if al <= 0.004 or length < 0.5:
        return None
    c = _col(col)
    fade = C.clamp(fade)
    ux, uy = dx / dist, dy / dist
    pts_all, subs, cur = [], [], []
    for kind, pts in flat:
        if kind == cairo.PATH_MOVE_TO:
            if len(cur) > 1:
                subs.append(cur)
            cur = [pts]
        elif kind == cairo.PATH_LINE_TO:
            cur.append(pts)
        elif kind == cairo.PATH_CLOSE_PATH and cur:
            cur.append(cur[0])
    if len(cur) > 1:
        subs.append(cur)
    with C.bleed():
        ctx.save()
        ctx.new_path()
        for pts in subs:                                        # the swept outline, crisp: each run of edges that face the
            run, sign = [pts[0]], 0                             # same way along the sweep makes one strip to its far copy
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                sg = (x1 - x0) * vy - (y1 - y0) * vx
                sg = 0 if abs(sg) < 1e-9 else (1 if sg > 0 else -1)
                if sg and sign and sg != sign:
                    _strip(ctx, run, vx, vy, sign)
                    run = [(x0, y0)]
                sign = sg or sign
                run.append((x1, y1))
            _strip(ctx, run, vx, vy, sign)
        ctx.save(); ctx.translate(vx, vy); ctx.append_path(mark); ctx.restore()
        if fade <= 0.004:
            ctx.set_source_rgba(c[0], c[1], c[2], c[3] * al); ctx.fill()
        else:                                                   # inside it, the alpha pales with the distance swept
            ctx.set_source(_swept(mark, [q for pts in subs for q in pts], cx, cy, ux, uy, length, fade, (c[0], c[1], c[2], c[3] * al)))
            ctx.fill()
        ctx.restore()
    return (vx, vy)


def _strip(ctx, run, vx, vy, sign):
    """path: the band a run of edges sweeps along (vx, vy): the run, then its far copy back; all strips turn one way"""
    if len(run) < 2 or not sign:
        return
    poly = run + [(x + vx, y + vy) for x, y in reversed(run)]
    if sign < 0:
        poly.reverse()
    ctx.move_to(*poly[0])
    for q in poly[1:]:
        ctx.line_to(*q)
    ctx.close_path()


def _swept(mark, pts, cx, cy, ux, uy, length, fade, col, cell=3.0, most=260000):
    """the inside of a long shadow as a pattern: at every point the alpha of the nearest part of the mark up the
    light's way, paler the farther that is. Worked out on a small map turned so that the sweep runs along its
    rows, then read back into an upright one (a turned bitmap costs ten times as much to paint)"""
    ps = [(x - cx) * ux + (y - cy) * uy for x, y in pts]
    qs = [-(x - cx) * uy + (y - cy) * ux for x, y in pts]
    p0, p1, q0, q1 = min(ps), max(ps), min(qs), max(qs)
    xs, ys = [x for x, _ in pts], [y for _, y in pts]
    bx0, by0 = min(xs) + min(0.0, ux * length), min(ys) + min(0.0, uy * length)
    bx1, by1 = max(xs) + max(0.0, ux * length), max(ys) + max(0.0, uy * length)
    cell = max(cell, math.sqrt((p1 - p0 + length) * (q1 - q0) / most), math.sqrt((bx1 - bx0) * (by1 - by0) / most))
    w, h = int(math.ceil((p1 - p0 + length) / cell)) + 6, int(math.ceil((q1 - q0) / cell)) + 6
    M = cairo.Matrix(1, 0, 0, 1, -cx, -cy) * cairo.Matrix(ux, -uy, uy, ux, 0, 0) \
        * cairo.Matrix(1, 0, 0, 1, -p0, -q0) * cairo.Matrix(1 / cell, 0, 0, 1 / cell, 3, 3)
    small = cairo.ImageSurface(cairo.FORMAT_A8, w, h)
    sc = cairo.Context(small)
    sc.set_matrix(M); sc.append_path(mark); sc.set_source_rgba(1, 1, 1, 1); sc.fill()
    small.flush()
    m = np.ndarray((h, small.get_stride()), np.uint8, small.get_data())[:, :w] > 48
    idx = np.arange(w, dtype=np.float32)[None, :]
    d = (idx - np.maximum.accumulate(np.where(m, idx, -1e6), axis=1)) * cell      # px back up the sweep to the mark
    A = np.where(d <= length + 3 * cell, 1 - fade * np.clip(d / length, 0, 1), 0.0).astype(np.float32)
    for k in (1, 2):                                            # two cells wider on both sides: the crisp outline cuts it
        A[k:] = np.maximum(A[k:], A[:-k]); A[:-k] = np.maximum(A[:-k], A[k:])
    W2, H2 = int(math.ceil((bx1 - bx0) / cell)) + 2, int(math.ceil((by1 - by0) / cell)) + 2
    X = (np.arange(W2, dtype=np.float32)[None, :] - 0.5) * cell + (bx0 - cx)     # the upright map's cells, from the mark's middle
    Y = (np.arange(H2, dtype=np.float32)[:, None] - 0.5) * cell + (by0 - cy)
    fi = np.clip((X * ux + Y * uy - p0) / cell + 2.5, 0, w - 1.001)
    fj = np.clip((Y * ux - X * uy - q0) / cell + 2.5, 0, h - 1.001)
    i0, j0 = fi.astype(np.int32), fj.astype(np.int32)
    fi -= i0; fj -= j0
    j0 *= w; j0 += i0
    flat = A.ravel()
    up = (flat.take(j0) * (1 - fi) + flat.take(j0 + 1) * fi) * (1 - fj) + (flat.take(j0 + w) * (1 - fi) + flat.take(j0 + w + 1) * fi) * fj
    pat = cairo.SurfacePattern(_argb(up, col))
    pat.set_filter(cairo.FILTER_BILINEAR)
    pat.set_matrix(cairo.Matrix(1 / cell, 0, 0, 1 / cell, 1 - bx0 / cell, 1 - by0 / cell))
    return pat


# ---------- rim light and form shade ----------
HIDE_CELLS = 90     # the small maps of rim and shade: cells across the shape's smaller side


def _small(cut, cells=HIDE_CELLS):
    """the cutout's coverage on a small map: (inside: bool (h, w), f device px per cell, x0, y0 its device corner,
    k device px per unit of the cutout's space), or None while only measuring"""
    got = cut.alpha()
    if got is None:
        return None
    a, x0, y0 = got
    h, w = a.shape
    m = cut.m
    k = math.sqrt(abs(m.xx * m.yy - m.xy * m.yx))
    f = max(1, int(round(min(cut.box[2], cut.box[3]) * k / cells)))
    hh, ww = -(-h // f), -(-w // f)
    full = np.zeros((hh * f, ww * f), np.uint8); full[:h, :w] = a
    return full.reshape(hh, f, ww, f).max(axis=(1, 3)) > 128, f, x0, y0, k


def _away(cut, ux, uy):
    """the unit way away from the light (ux, uy) in device px"""
    dx, dy = cut.m.transform_distance(-ux, -uy)
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def _march(inside, dx, dy, c0, c1, any_=True):
    """for every cell, whether the map is True at any (any_) or at every (not any_) point c cells along (dx, dy),
    c from c0 to c1 in half-cell steps"""
    hh, ww = inside.shape
    pad = int(math.ceil(c1)) + 2
    big = np.zeros((hh + 2 * pad, ww + 2 * pad), bool)
    big[pad:pad + hh, pad:pad + ww] = inside
    out = np.zeros((hh, ww), bool) if any_ else np.ones((hh, ww), bool)
    seen, c = set(), c0
    while c <= c1 + 1e-9:
        ox, oy = int(round(dx * c)), int(round(dy * c))
        if (ox, oy) not in seen:
            seen.add((ox, oy))
            sl = big[pad + oy:pad + oy + hh, pad + ox:pad + ox + ww]
            if any_:
                out |= sl
            else:
                out &= sl
        c += 0.5
    return out


def _map_pattern(cut, mask, f, x0, y0):
    """a small map of the cutout (bool, or 0..1) as a pattern in the cutout's space (its alpha), smoothly scaled up"""
    p = cairo.SurfacePattern(_argb(mask.astype(np.float32), (1.0, 1.0, 1.0, 1.0)))
    p.set_filter(cairo.FILTER_BILINEAR)
    p.set_matrix(cairo.Matrix(*cut.m) * cairo.Matrix(1, 0, 0, 1, -x0, -y0) * cairo.Matrix(1 / f, 0, 0, 1 / f, 0, 0))
    return p


def _hidden(cut, ux, uy, s0, s1):
    """what the shape's own copies cover when laid from s0 to s1 (units of the cutout's space) away from the light
    (ux, uy): the edges another part of the same shape hides from it (the inside of a leg, of a far arm), as a
    pattern in the cutout's space (alpha 1: hidden), worked out on a small map. None while only measuring"""
    sm = _small(cut)
    if sm is None or s1 <= s0:
        return None
    inside, f, x0, y0, k = sm
    dx, dy = _away(cut, ux, uy)
    hid = _march(inside, -dx, -dy, s0 * k / f + 1.0, s1 * k / f)   # cells: one more than the rim, so a part never hides its own rim
    return _map_pattern(cut, hid, f, x0, y0) if hid.any() else None


def _gap(inside, dx, dy, c1):
    """for every cell, how many cells of a walk along (dx, dy), out to c1 (in half-cell steps), lie outside the map"""
    hh, ww = inside.shape
    pad = int(math.ceil(c1)) + 2
    big = np.zeros((hh + 2 * pad, ww + 2 * pad), bool)
    big[pad:pad + hh, pad:pad + ww] = inside
    out = np.zeros((hh, ww), np.float32)
    c = 0.5
    while c <= c1 + 1e-9:
        ox, oy = int(round(dx * c)), int(round(dy * c))
        out += 0.5 * ~big[pad + oy:pad + oy + hh, pad + ox:pad + ox + ww]
        c += 0.5
    return out


GAP_CELLS = (1.0, 3.0)  # a walk that leaves the shape for under the first many cells has only grazed a jagged edge; past the second, a gap


def _imprints(cut, ux, uy, w):
    """the holes the plain form shade (the shape less its copy moved w toward the light) leaves inside itself: the
    points from which a walk of w away from the light leaves the shape and comes back into another part of it (a
    lit stripe down the near leg, the print of a hand on the hip). As a pattern in the cutout's space (alpha 1:
    to be shaded too, eased in by the width of the gap crossed), or None when there are none or while only measuring"""
    sm = _small(cut)
    if sm is None:
        return None
    inside, f, x0, y0, k = sm
    dx, dy = _away(cut, ux, uy)
    wc = w * k / f
    end_in = _march(inside, dx, dy, wc, wc)                     # the old rule: the point w away is inside, so no shade
    g0, g1 = GAP_CELLS
    holes = np.where(inside & end_in, np.clip((_gap(inside, dx, dy, wc) - g0) / (g1 - g0), 0.0, 1.0), 0.0).astype(np.float32)
    if holes.max() <= 0.0:
        return None
    grow = holes.copy()                                         # a cell over the hole's own edge, so no seam shows round it
    grow[1:] = np.maximum(grow[1:], holes[:-1]); grow[:-1] = np.maximum(grow[:-1], holes[1:])
    grow[:, 1:] = np.maximum(grow[:, 1:], holes[:, :-1]); grow[:, :-1] = np.maximum(grow[:, :-1], holes[:, 1:])
    return _map_pattern(cut, np.maximum(grow, _blur5(grow)), f, x0, y0)


def _edge(ctx, cut, dx, dy, col, a, hide=None):
    """the part of a cutout that its own copy, moved by (dx, dy), leaves uncovered, in one colour. hide: a
    pattern (_hidden) of edges another part of the same shape stands in front of, taken out too"""
    x, y, w, h = cut.box
    ctx.save(); ctx.set_matrix(cut.m)
    ctx.new_path(); ctx.rectangle(x, y, w, h); ctx.clip()
    ctx.push_group()
    ctx.set_source_rgba(col[0], col[1], col[2], 1); ctx.mask(cut.pat)
    ctx.set_operator(cairo.OPERATOR_DEST_OUT)
    if hide is not None:
        ctx.set_source(hide); ctx.paint()
    ctx.translate(dx, dy)
    ctx.set_source(cut.pat); ctx.paint()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(min(1.0, a * col[3]))
    ctx.restore()


def _toward(L, cut, at):
    """the unit way from the shape to the light (the same for every shape under a far light) and the shape's middle"""
    x, y, w, h = cut.box
    cx, cy = (x + w / 2, y + h / 2) if at is None else at
    dx, dy = (L.x - C.W / 2, L.y - C.H / 2) if L.far else (L.x - cx, L.y - cy)
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n, cx, cy


HIDE = 0.3          # how far (of the shape's smaller side) one part of a shape hides another from its own rim light


def rim(ctx, L, shape, w=7.0, col=None, a=0.9, at=None, hide=HIDE):
    """a thin bright edge on the side of a shape that faces the light (a back light, a low sun, a lamp near by): w
    px at its widest, in the light's colour (or col), as strong as the light. Only the silhouette's outer edge
    takes it: an edge that another part of the same shape stands in front of, seen from the light (the inside of
    the far leg, the inside of an arm held by the body), stays dark, looked for out to `hide` of the shape's
    smaller side (0: every edge that faces the light). shape: a path function or a cutout; at = the point the
    light is judged from (default: the shape's middle). Draw it over the thing"""
    L = of(L)
    if L.k <= 0.004 or w <= 0.1:
        return
    cut = _cut_of(ctx, shape)
    ux, uy, _, _ = _toward(L, cut, at)
    hid = _hidden(cut, ux, uy, w, hide * min(cut.box[2], cut.box[3])) if hide else None
    with C.bleed():
        _edge(ctx, cut, -ux * w, -uy * w, _col(L.col if col is None else col), a * min(1.0, L.k), hid)


def shade(ctx, L, shape, w=None, col='ink', a=0.2, at=None, split=False):
    """the two-tone form shade: the side of a shape away from the light a tone darker. The dark part follows the
    shape's own outline (a crescent on a ball, a band down the far side of a body), w px deep (default: 0.3 of the
    shape's smaller side); where another part of the shape lies that far off (a leg beside a leg, a hand on a hip)
    the shade runs on over it, so no part prints a lit copy of itself inside the shade. split=True cuts it straight across the middle instead (the two-tone of a flat icon).
    shape: a path function or a cutout. Draw it over the thing, under the rim"""
    L = of(L)
    if L.k <= 0.004 or a <= 0.004:
        return
    cut = _cut_of(ctx, shape)
    ux, uy, cx, cy = _toward(L, cut, at)
    x, y, bw, bh = cut.box
    c = _col(col)
    al = a * min(1.0, L.k)
    with C.bleed():
        if split:
            R = math.hypot(bw, bh)
            ctx.save(); ctx.set_matrix(cut.m)
            ctx.new_path(); ctx.rectangle(x, y, bw, bh); ctx.clip()
            ctx.new_path()                                      # the half plane behind the line through the middle
            C.poly(ctx, [(cx + uy * R, cy - ux * R), (cx - uy * R, cy + ux * R),
                         (cx - uy * R - ux * R, cy + ux * R - uy * R), (cx + uy * R - ux * R, cy - ux * R - uy * R)])
            ctx.clip()
            ctx.set_source_rgba(c[0], c[1], c[2], c[3] * al); ctx.mask(cut.pat)
            ctx.restore()
        else:
            w = 0.3 * min(bw, bh) if w is None else w
            holes = _imprints(cut, ux, uy, w)
            if holes is None:
                _edge(ctx, cut, ux * w, uy * w, c, al)
            else:                                               # the plain shade, its holes filled, kept inside the shape
                ctx.save(); ctx.set_matrix(cut.m)
                ctx.new_path(); ctx.rectangle(x, y, bw, bh); ctx.clip()
                ctx.push_group()
                ctx.set_source_rgba(c[0], c[1], c[2], 1); ctx.mask(cut.pat)
                ctx.set_operator(cairo.OPERATOR_DEST_OUT)
                ctx.save(); ctx.translate(ux * w, uy * w); ctx.set_source(cut.pat); ctx.paint(); ctx.restore()
                ctx.set_operator(cairo.OPERATOR_OVER)
                ctx.set_source_rgba(c[0], c[1], c[2], 1); ctx.mask(holes)
                ctx.set_operator(cairo.OPERATOR_DEST_IN)
                ctx.set_source(cut.pat); ctx.paint()
                ctx.pop_group_to_source()
                ctx.paint_with_alpha(min(1.0, al * c[3]))
                ctx.restore()


def lit(ctx, L, cut, ground=None, shadow=0.3, shade_a=0.18, rim_w=6.0, soft=0.0, col='ink'):
    """a cutout under a light in one call, in the right order: its cast shadow on the ground (ground = y; None:
    no shadow), the thing itself, its form shade and its rim. Pass 0 to shadow, shade_a or rim_w to leave one out"""
    L = of(L)
    if ground is not None and shadow > 0:
        cast(ctx, L, cut, ground=ground, col=col, a=shadow, soft=soft)
    cut.paint(ctx)
    if shade_a > 0:
        shade(ctx, L, cut, col=col, a=shade_a)
    if rim_w > 0:
        rim(ctx, L, cut, w=rim_w)


# ---------- window light ----------
def panes(ctx, win, bars=(2, 2), bar=None):
    """path: the glass of a window (x, y, w, h): bars = (columns, rows) of panes with glazing bars `bar` px wide
    between them (default: 4 % of the window's width)"""
    x, y, w, h = win
    nx, ny = bars
    b = w * 0.04 if bar is None else bar
    pw, ph = (w - (nx - 1) * b) / nx, (h - (ny - 1) * b) / ny
    for j in range(ny):
        for i in range(nx):
            ctx.rectangle(x + i * (pw + b), y + j * (ph + b), pw, ph)


def _hull(pts):
    """the convex hull of some points, in order round it"""
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in pts))
    if len(pts) < 3:
        return pts
    def half(seq):
        out = []
        for p in seq:
            while len(out) >= 2 and (out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0]) <= 0:
                out.pop()
            out.append(p)
        return out
    lo, up = half(pts), half(pts[::-1])
    return lo[:-1] + up[:-1]


def _open_panes(ctx, win, bars, bar, opening):
    """path: the panes of a window that let light through an opening (x, y, w, h) of it (between two curtains,
    under a blind): each pane cut to the opening"""
    if opening is None:
        panes(ctx, win, bars, bar)
        return
    ox, oy, ow, oh = opening
    x, y, w, h = win
    nx, ny = bars
    b = w * 0.04 if bar is None else bar
    pw, ph = (w - (nx - 1) * b) / nx, (h - (ny - 1) * b) / ny
    for j in range(ny):
        for i in range(nx):
            x0, y0 = max(x + i * (pw + b), ox), max(y + j * (ph + b), oy)
            x1, y1 = min(x + i * (pw + b) + pw, ox + ow), min(y + j * (ph + b) + ph, oy + oh)
            if x1 > x0 + 0.01 and y1 > y0 + 0.01:
                ctx.rectangle(x0, y0, x1 - x0, y1 - y0)


def window(ctx, L, win, floor=None, bars=(2, 2), bar=None, col=None, a=0.5, tip=0.55, soft=0.0, throw_=None,
           reach=3.0, depth_=FLOOR, beam=0.0, opening=None):
    """the bright shape a window throws, with the shadows of its bars. win = (x, y, w, h), the window on the wall.
    With floor = y of the foot of that wall, the light comes in through the window and lies on the floor, slid to
    the side away from the light and longer as the light gets lower (the same throw as a cast shadow, so it drifts
    with light.day). With floor=None the patch lies on the wall itself, thrown from a window out of sight: it sits
    `throw_` px (default: half the window's width) from win along the light's way, and its top and bottom edges
    lean along that way. Colour: the light's (or col); a = its alpha near the window, a * tip at the far end.
    beam (0..1, floor only) also lights the air between the window and its patch: the alpha of that shaft at the
    glass, thinning toward the floor. opening = (x, y, w, h): only that part of the window lets light in (the gap
    between two curtains, the glass under a blind); the patch, its bars and the beam narrow with it, so curtains
    drawn open pour the light in. Returns the patch's four corners, or None when nothing is drawn"""
    L = of(L)
    x, y, w, h = win
    c = _col(L.col if col is None else col)
    al = a * min(1.0, L.k)
    path = lambda: _open_panes(ctx, win, bars, bar, opening)
    if opening is not None:
        ox0, oy0 = max(x, opening[0]), max(y, opening[1])
        ox1, oy1 = min(x + w, opening[0] + opening[2]), min(y + h, opening[1] + opening[3])
        if ox1 - ox0 < 0.5 or oy1 - oy0 < 0.5:
            return None
    if floor is not None:
        kx, ky, k = throw(L, x + w / 2, floor, depth_, reach)
        al, bk = a * min(1.0, k), beam * min(1.0, k)
        if al <= 0.004 and bk <= 0.004:
            return None
        A = _shadow_matrix(kx, ky, floor)
        with C.bleed():
            if bk > 0.004:                                      # the lit air: from the glass down to the patch
                cs = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)] if opening is None else \
                    [(ox0, oy0), (ox1, oy0), (ox1, oy1), (ox0, oy1)]
                ps = [A.transform_point(px, py) for px, py in cs]
                mx, my = sum(p[0] for p in ps) / 4, sum(p[1] for p in ps) / 4
                gx, gy = sum(p[0] for p in cs) / 4, sum(p[1] for p in cs) / 4
                ctx.new_path(); C.poly(ctx, _hull(cs + ps))
                ctx.set_source(C.lgrad(gx, gy, mx, my, [(0, C.alpha(c, bk)), (1, C.alpha(c, bk * 0.25))])); ctx.fill()
            if al <= 0.004:
                pass
            elif soft > 0.3:
                _soft_shadow(ctx, _cut_of(ctx, path, pad=1.0), A, c, al, tip, y + h, soft)
            else:
                ctx.save(); ctx.transform(A)
                ctx.new_path(); path()
                ctx.set_source(C.lgrad(0, y + h, 0, y, [(0, C.alpha(c, al)), (1, C.alpha(c, al * tip))])); ctx.fill()
                ctx.restore()
        return [A.transform_point(px, py) for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]
    if al <= 0.004:
        return None
    cx, cy = x + w / 2, y + h / 2
    dx, dy = (C.W / 2 - L.x, C.H / 2 - L.y) if L.far else (cx - L.x, cy - L.y)
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    g = w * 0.5 if throw_ is None else throw_
    slope = C.clamp(uy / max(0.25, abs(ux)), -1.2, 1.2) * (1 if ux >= 0 else -1)
    # uprights stay upright, the top and bottom edges lean along the light: (px, py) -> (px + tx, py + ty + (px - cx) slope)
    A = cairo.Matrix(1, slope, 0, 1, ux * g, uy * g - cx * slope)
    with C.bleed():
        if soft > 0.3:
            _soft_shadow(ctx, _cut_of(ctx, path, pad=1.0), A, c, al, 1.0, y + h, soft)
        else:
            ctx.save(); ctx.transform(A)
            ctx.new_path(); path()
            far = (x + w, 0) if ux >= 0 else (x, 0)
            near = (x, 0) if ux >= 0 else (x + w, 0)
            ctx.set_source(C.lgrad(near[0], 0, far[0], 0, [(0, C.alpha(c, al)), (1, C.alpha(c, al * tip))])); ctx.fill()
            ctx.restore()
    return [A.transform_point(px, py) for px, py in ((x, y), (x + w, y), (x + w, y + h), (x, y + h))]


# ---------- what stands before the light: cover, god rays ----------
class Mask:
    """what stands between a light and the viewer, as a small map of the screen (light.occlusion): a = (h, w) of
    0 (open) .. 1 (solid), one cell every `cell` screen px. rays and covered take it in place of the occluders, so
    they are drawn once for both"""

    def __init__(self, a, cell, blind=False):
        self.a, self.cell, self.blind = a, cell, blind

    def over(self, sx, sy, r):
        """the share (0..1) of the disc of radius r round the screen point (sx, sy) that is covered; the part of
        the disc that lies outside the screen counts as open"""
        h, w = self.a.shape
        cx, cy, cr = sx / self.cell, sy / self.cell, max(1.0, r / self.cell)
        x0, x1 = int(math.floor(cx - cr)), int(math.ceil(cx + cr)) + 1
        y0, y1 = int(math.floor(cy - cr)), int(math.ceil(cy + cr)) + 1
        ys, xs = np.mgrid[y0:y1, x0:x1]
        disc = np.clip(cr + 0.5 - np.hypot(xs + 0.5 - cx, ys + 0.5 - cy), 0, 1)
        tot = float(disc.sum())
        if tot <= 0:
            return 0.0
        ok = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
        val = np.where(ok, self.a[np.clip(ys, 0, h - 1), np.clip(xs, 0, w - 1)], 0.0)
        return float((val * disc).sum() / tot)


def _occluders(ctx, occ, small=None):
    """draw the occluders, whatever they were given as: a function that draws them or adds their path, a cutout, or
    a list of such and of plain shapes: (x, y, w, h) a box, (x, y, r) a disc, [(x, y), ...] a polygon. small: the
    matrix from the screen's pixels to the small map's (a cutout sits in screen pixels, not in the ctx's space)"""
    items = occ if isinstance(occ, (list, tuple)) and not (occ and isinstance(occ[0], (int, float))) else [occ]
    ctx.set_source_rgba(1, 1, 1, 1)
    for it in items:
        ctx.new_path()
        if isinstance(it, Cut):
            ctx.save(); ctx.set_matrix(it.m if small is None else it.m.multiply(small))
            ctx.set_source(it.pat); ctx.paint(); ctx.restore()
            continue
        if callable(it):
            it()
        elif len(it) == 4 and isinstance(it[0], (int, float)):
            ctx.rectangle(*it)
        elif len(it) == 3 and isinstance(it[0], (int, float)):
            ctx.arc(it[0], it[1], it[2], 0, C.TAU)
        else:
            C.poly(ctx, it)
        if ctx.has_current_point():
            ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()


def occlusion(ctx, occluders, cell=CELL):
    """what stands before a light as a Mask: the occluders drawn once at 1/cell of the screen. occluders: a
    function that draws them (trees, a skyline, people: anything the film draws) or adds their path, a cutout, or a
    list of those and of plain shapes: (x, y, w, h), (x, y, r), [(x, y), ...]. None: open air"""
    if isinstance(occluders, Mask):
        return occluders
    w, h = -(-C.W // cell), -(-C.H // cell)
    if occluders is None:
        return Mask(np.zeros((h, w), np.float32), cell)
    rs, log, focus = C.RS, C.LOG, C.FOCUS
    m = ctx.get_matrix()
    k = 1.0 / (cell * rs)                                       # device px -> cells
    ctx.save()
    ctx.identity_matrix(); ctx.new_path(); ctx.rectangle(0, 0, w, h); ctx.clip(); ctx.new_path()
    ctx.set_matrix(m * cairo.Matrix(k, 0, 0, k, 0, 0))
    C.RS, C.LOG, C.FOCUS = rs * k, None, None                   # a small render of the same drawing, like a small frame
    ctx.push_group()
    try:
        with C.bleed():
            _occluders(ctx, occluders, cairo.Matrix(k, 0, 0, k, 0, 0))
    finally:
        pat = ctx.pop_group()
        C.RS, C.LOG, C.FOCUS = rs, log, focus
        ctx.restore()
    s = pat.get_surface()
    if not isinstance(s, cairo.ImageSurface):                   # the film is only being measured: no pixels to read
        return Mask(np.zeros((h, w), np.float32), cell, blind=True)
    s.flush()
    sw, sh = s.get_width(), s.get_height()
    ox, oy = s.get_device_offset()
    a = np.zeros((h, w), np.float32)
    if sw > 0 and sh > 0:
        got = np.ndarray((sh, sw, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))[..., 3].astype(np.float32) / 255.0
        x0, y0 = int(round(-ox)), int(round(-oy))
        xa, ya = max(0, x0), max(0, y0)
        xb, yb = min(w, x0 + sw), min(h, y0 + sh)
        if xb > xa and yb > ya:
            a[ya:yb, xa:xb] = got[ya - y0:yb - y0, xa - x0:xb - x0]
    return Mask(a, cell)


def covered(ctx, L, occluders):
    """how much of the light's own disc is hidden by what stands before it: 0 (clear) .. 1 (covered). Pass it to
    flare as `cover`, or use 1 - covered to dim anything the light does. occluders: as for occlusion, or a Mask"""
    L = of(L)
    mk = occlusion(ctx, occluders)
    sx, sy = _to_screen(ctx, L.x, L.y)
    return mk.over(sx, sy, L.r)


def _life(t, seed, live):
    """the slow life of the shafts: a share of light per angle, 1 - live .. 1, turning and breathing on slow sines"""
    rn = C.rnd(seed * 97 + 3)
    ang = np.arange(NA, dtype=np.float32) * (C.TAU / NA)
    m = np.zeros(NA, np.float32)
    for n_, amp in ((3, 0.30), (5, 0.26), (8, 0.20), (13, 0.14), (21, 0.10)):
        m += amp * np.sin(n_ * ang + rn.uniform(0, C.TAU) + rn.uniform(0.05, 0.13) * rn.choice((-1, 1)) * t)
    return np.clip(1 - live * (0.5 - 0.9 * m), 1 - live, 1.0)


_TRIG = {}


def _trig():
    if NA not in _TRIG:
        ang = np.arange(NA, dtype=np.float32) * (C.TAU / NA)
        _TRIG[NA] = (np.cos(ang)[:, None], np.sin(ang)[:, None])
    return _TRIG[NA]


def _along(m, lx, ly, rad):
    """a small map read along every ray from (lx, ly), at the distances rad: (NA, len(rad)); 0 outside the map"""
    h, w = m.shape
    mp = np.zeros((h + 2, w + 2), np.float32)
    mp[1:-1, 1:-1] = m
    cs, sn = _trig()
    xi = np.clip(cs * rad[None, :] + (lx + 1), 0, w + 1).astype(np.int32)
    yi = np.clip(sn * rad[None, :] + (ly + 1), 0, h + 1).astype(np.int32)
    yi *= w + 2; yi += xi
    return mp.ravel().take(yi)


def _blur5(m):
    return (m + np.roll(m, 1, 0) + np.roll(m, -1, 0) + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 5.0


def shafts(occ, lx, ly, t=0.0, source=110.0, length=100.0, live=0.5, seed=1, over=0.0, gaps=None, r0=0.0, soften=0.3):
    """the light in the air round a light, as a map like occ: occ = (h, w) of 0 open .. 1 solid, (lx, ly) the light
    in cells. The light goes out from (lx, ly) in straight lines, as on a plan: a solid stops it at once and throws
    a dark shaft behind it, which the light fills again over `length` cells (and from its sides: `soften` 0..1), so
    what comes through the gaps stands as bright shafts. It falls off `source` cells from the light; `live` (0..1)
    lets the shafts turn and breathe slowly with t. gaps = a map of openings (1 open): then there is light only
    where a line from the light has come through an opening, fading over `length` behind it (a window, a skylight,
    a break in the clouds). r0 = cells round the light inside which nothing blocks (the light's own disc); over
    (0..1) = how much of the light shows on the solids themselves (0: they stand in front of it). A pure function:
    the same inputs, the same map"""
    h, w = occ.shape
    far = max(8.0, max(math.hypot(lx - x, ly - y) for x, y in ((0, 0), (w, 0), (0, h), (w, h))))
    dr = far / NR
    rad = (np.arange(NR, dtype=np.float32) + 0.5) * dr
    soft = _blur5(occ)
    op = np.maximum(_along(soft, lx, ly, rad - dr * 0.25), _along(soft, lx, ly, rad + dr * 0.25))  # two readings a step: no thin solid is stepped over
    op[:, rad <= r0] = 0.0
    way = np.ascontiguousarray((1 - op).T)                      # (NR, NA): how open each ring round the light is
    g = min(1.0, dr / max(dr, length))
    T = np.ones(NA, np.float32)
    Tp = np.empty(NA + 2, np.float32)
    lap = np.empty(NA, np.float32)
    ST = np.empty((NR, NA), np.float32)
    gp = E = None
    if gaps is not None:
        gp = np.ascontiguousarray(_along(_blur5(gaps), lx, ly, rad).T)
        E = np.zeros(NA, np.float32)
        keep = math.exp(-dr / max(dr, length))
    for i in range(NR):
        if soften:                                              # the light creeps into a shadow from both its sides
            Tp[1:-1] = T; Tp[0] = T[-1]; Tp[-1] = T[0]
            np.add(Tp[:-2], Tp[2:], out=lap)
            lap *= 0.5 * soften; T *= 1 - soften; T += lap
        T *= 1 - g; T += g                                      # ... and fills it again over `length`
        np.minimum(T, way[i], out=T)                            # a solid stops it at once
        if gp is None:
            ST[i] = T
        else:
            E *= keep
            np.maximum(E, gp[i], out=E)
            np.multiply(T, E, out=ST[i])
    ST *= np.exp(-(rad / max(1.0, source)) ** 2)[:, None]
    ST *= _life(t, seed, live)[None, :]
    ST = (ST + np.roll(ST, 1, 1) + np.roll(ST, -1, 1)) / 3.0
    yy, xx = _grid(h, w)
    dx, dy = xx + (0.5 - lx), yy + (0.5 - ly)
    ri = np.clip(np.hypot(dx, dy) / dr - 0.5, 0, NR - 1)
    i0 = ri.astype(np.int32); rf = ri - i0; i1 = np.minimum(i0 + 1, NR - 1)
    af = (np.arctan2(dy, dx) % C.TAU) * (NA / C.TAU)
    a0 = af.astype(np.int32); ff = af - a0; a0 %= NA; a1 = (a0 + 1) % NA
    i0 *= NA; i1 *= NA
    flat = ST.ravel()
    out = (flat.take(i0 + a0) * (1 - ff) + flat.take(i0 + a1) * ff) * (1 - rf) + (flat.take(i1 + a0) * (1 - ff) + flat.take(i1 + a1) * ff) * rf
    return out * (1 - soft * (1 - over))                        # the solids stand in front of the lit air


def lit_air(occ, lx, ly, t=0.0, r=7.0, **kw):
    """the map rays() draws for a light whose disc is r cells wide: shafts() from the disc's rim, fading as the disc
    itself is covered (a covered light throws no rays). occ, lx, ly in cells; kw: as for shafts"""
    cover = Mask(occ, 1).over(lx, ly, r)
    if cover >= 0.996:
        return np.zeros(occ.shape, np.float32)
    return shafts(occ, lx, ly, t, r0=r, **kw) * (1 - cover)


def rays(ctx, L, t, occluders=None, a=0.5, source=None, length=None, dust=46, live=0.5, seed=1, col=None, over=0.0,
         gaps=None):
    """god rays: shafts of light from L through the gaps of what stands before it, slowly alive, with dust drifting
    in them. occluders: as for occlusion (a function that draws them, shapes, a cutout) or a Mask: each stops the
    light and throws a dark shaft that fills in again over `length` px (default: a third of the screen's width);
    None gives the soft fan of a light in open air. gaps: openings given the same way (panes, a skylight, a break
    in the clouds): then light comes only through them. source = px from the light at which the lit air has faded
    (default: 0.45 of the screen's width). a = the strongest alpha, col = the colour (default: the light's). The
    rays fade as the light's own disc is covered. Draw it over the place and the occluders: they stay clean in
    front of the shafts (over = 0..1 lets the light show on them too). Returns the map of the shafts"""
    L = of(L)
    k = min(1.0, L.k)
    if k <= 0.004 or a <= 0.004:
        return None
    mk = occlusion(ctx, occluders)
    cell = mk.cell
    sx, sy = _to_screen(ctx, L.x, L.y)
    gp = None if gaps is None else occlusion(ctx, gaps, cell).a
    m = lit_air(mk.a, sx / cell, sy / cell, t, L.r / cell, source=(C.W * 0.45 if source is None else source) / cell,
                length=(C.W / 3 if length is None else length) / cell, live=live, seed=seed, over=over, gaps=gp)
    c = _col(L.col if col is None else col)
    h, w = m.shape
    with C.bleed(), _screen(ctx):
        _lay(ctx, _argb(m, (c[0], c[1], c[2], c[3] * a * k)), 0, 0, w * cell, h * cell, pad=True)
        if dust:
            rn = C.rnd(seed * 313 + 11)
            dc = C.mixc(c, style.CURRENT.paper, 0.5)
            for i in range(dust):
                x0, y0 = rn.uniform(0, C.W), rn.uniform(0, C.H)
                vy, r_, ph = rn.uniform(6, 20), rn.uniform(1.8, 4.6), rn.uniform(0, 50)
                px = (x0 + 30 * C.noise1(t * 0.22 + ph, seed)) % C.W
                py = (y0 + vy * t + 14 * C.noise1(t * 0.3 + ph, seed + 3)) % C.H
                v = float(m[min(h - 1, int(py / cell)), min(w - 1, int(px / cell))])
                al = min(1.0, v * 2.2) * k * (0.6 + 0.4 * C.noise1(t * 0.5 + ph, seed + 7))
                if al > 0.02:
                    C.circle(ctx, px, py, r_, C.alpha(dc, min(1.0, al * 0.9)))
    return m


# ---------- lens flare ----------
GHOSTS = (          # (place on the line: 0 the light, 1 the centre, 2 its mirror; size px; colour; kind; alpha)
    (0.32, 30, 'accent', 'disc', 0.26), (0.5, 13, 'paper', 'disc', 0.4), (0.74, 62, 'secondary', 'hex', 0.16),
    (0.94, 22, 'soft', 'disc', 0.3), (1.2, 92, 'accent', 'ring', 0.2), (1.46, 40, 'primary', 'disc', 0.16),
    (1.8, 124, 'soft', 'hex', 0.11), (2.12, 56, 'paper', 'ring', 0.18),
)


def in_frame(sx, sy, margin=0.16):
    """how much a lens still sees of a light at the screen point (sx, sy): 1 inside the frame, falling to 0 as it
    leaves by `margin` of the screen's width"""
    out = max(0.0, -sx, sx - C.W, -sy, sy - C.H)
    return 1 - C.smooth(out / (C.W * margin))


def flare_parts(sx, sy, k=1.0, cover=0.0, centre=None, size=1.0):
    """the parts of a lens flare for a light at the screen point (sx, sy), as data: [(kind, x, y, r, colour, alpha)]
    with kind in glow, streak, star, ring, disc, hex. Every part sits on the line from the light through the centre
    of the frame, so the whole flare swings round the centre as the light moves; it fades with the light's strength
    k, as the light is covered (cover 0..1) and as it leaves the frame. An empty list when there is nothing to see"""
    v = min(1.0, k) * (1 - C.clamp(cover)) ** 1.5 * in_frame(sx, sy)
    if v <= 0.004:
        return []
    cx, cy = (C.W / 2, C.H / 2) if centre is None else centre
    on = lambda s: (sx + (cx - sx) * s, sy + (cy - sy) * s)
    parts = [('glow', sx, sy, 190 * size * (0.55 + 0.45 * v), None, 0.55 * v),
             ('streak', sx, sy, C.W * 0.4 * size * (0.3 + 0.7 * v), None, 0.7 * v),
             ('star', sx, sy, 110 * size * (0.4 + 0.6 * v), None, 0.85 * v),
             ('ring', sx, sy, 150 * size, 'soft', 0.22 * v)]
    for s, r, col, kind, a in GHOSTS:
        x, y = on(s)
        parts.append((kind, x, y, r * size * (0.75 + 0.25 * v), col, a * v))
    return parts


def flare(ctx, L, cover=0.0, a=1.0, size=1.0, col=None):
    """a lens flare for the light L: a glow, a long streak and a small star on the light, a ring round it, and a
    row of ghosts (discs, hexagons, rings in brand colours) on the line from the light through the centre of the
    frame. It follows the light as it moves and fades when the light is covered (cover = light.covered(...)), goes
    weak or leaves the frame. A lens effect: it is laid on the screen, over everything, whatever the camera does.
    Returns the parts drawn (flare_parts)"""
    L = of(L)
    sx, sy = _to_screen(ctx, L.x, L.y)
    parts = flare_parts(sx, sy, L.k, cover, size=size)
    if not parts or a <= 0.004:
        return []
    lc = _col(L.col if col is None else col)
    with C.bleed(), _screen(ctx):
        for kind, x, y, r, cname, al in parts:
            c = lc if cname is None else _col(cname)
            al = min(1.0, al * a)
            if kind == 'glow':
                _blob(ctx, x, y, r, r, c, al)
            elif kind == 'streak':                              # a long thin lens streak, bright at the light, gone at its ends
                th = max(2.0, r * 0.012)
                ctx.new_path(); C.poly(ctx, [(x - r, y), (x, y - th), (x + r, y), (x, y + th)])
                ctx.set_source(C.lgrad(x - r, 0, x + r, 0, [(0, C.alpha(c, 0)), (0.5, C.alpha(c, al)), (1, C.alpha(c, 0))])); ctx.fill()
            elif kind == 'star':                                # four short points, turned a little by where the light is
                rot = 0.5 + (x / C.W - 0.5) * 0.9
                q = r * 0.07
                with C.at(ctx, x, y, rot=rot):
                    ctx.new_path(); ctx.move_to(0, -r); ctx.curve_to(q, -q, q, -q, r, 0); ctx.curve_to(q, q, q, q, 0, r)
                    ctx.curve_to(-q, q, -q, q, -r, 0); ctx.curve_to(-q, -q, -q, -q, 0, -r); ctx.close_path()
                    C.fill(ctx, C.alpha(C.mixc(c, style.CURRENT.paper, 0.5), al))
            elif kind == 'ring':
                ctx.new_path(); ctx.arc(x, y, r, 0, C.TAU)
                C.stroke(ctx, C.alpha(c, al), max(2.0, r * 0.045))
            elif kind == 'hex':
                ctx.new_path(); C.poly(ctx, [(x + r * math.cos(0.26 + i * C.TAU / 6), y + r * math.sin(0.26 + i * C.TAU / 6)) for i in range(6)])
                C.fill(ctx, C.alpha(c, al))
            else:
                C.circle(ctx, x, y, r, C.alpha(c, al))
    return parts


# ---------- a lamp's strength over time ----------
def _bump(d, c, w):
    return C.smooth(1 - abs(d - c) / w)


def warm_up(t, t0, dur=1.1, seed=1):
    """a lamp switched on at t0: 0 before; two short strikes that do not hold (a tube catching), then it comes up,
    goes a little past full and settles at 1 by t0 + dur. Every strike takes several frames: no one-frame flash"""
    d = t - t0
    if d <= 0:
        return 0.0
    if d >= dur:
        return 1.0
    rn = C.rnd(seed * 131 + 7)
    v = 0.0
    for i in range(2):
        c = dur * (0.1 + 0.17 * i + rn.uniform(-0.015, 0.015))
        v = max(v, (0.34 + 0.2 * i) * _bump(d, c, max(0.07, dur * 0.07)))
    u = C.lin(d, dur * 0.42, dur)
    return max(v, C.out_back(u, 1.3))


def dying(t, t0, t1, seed=1):
    """a lamp that dies between t0 and t1: 1 before; then it dims and falters, in dips that come closer together
    and go deeper; a last flare; out, and 0 from t1 on. Each dip takes several frames"""
    if t <= t0:
        return 1.0
    if t >= t1:
        return 0.0
    span = t1 - t0
    u = (t - t0) / span
    rn = C.rnd(seed * 151 + 9)
    env = (1 - 0.45 * C.smooth(u / 0.85)) * (1 - C.smooth((u - 0.9) / 0.1))
    wdt = max(0.09 / span, 0.03)
    dip = 0.0
    for j in range(1, 9):
        uj = 0.86 * (1 - 0.72 ** j) + rn.uniform(-0.01, 0.01)
        dip = max(dip, min(0.92, 0.3 + 0.08 * j) * _bump(u, uj, wdt))
    last = 0.5 * _bump(u, 0.885, max(0.1 / span, 0.035))
    return max(0.0, min(1.0, env * (1 - dip) + last * (1 - C.smooth((u - 0.9) / 0.1))))


def beat(t, hits, low=0.55, up=0.06, down=0.5):
    """a lamp that pulses on beats: `low` between them, 1 on each of `hits` (seconds: a list, or a track's beats),
    up in `up` seconds just before the hit and settling back over `down` after it. The world carries the beat"""
    v = 0.0
    for h in hits:
        if h - up <= t < h + down:
            v = max(v, C.smooth(C.lin(t, h - up, h)) * (1 - C.out_cubic(C.lin(t, h, h + down))))
    return low + (1 - low) * v


def flicker(t, seed=1, amount=0.18, speed=1.0):
    """the unsteady light of a flame or a bad bulb: 1 - amount .. 1 on smooth noise (it wanders, it never strobes)"""
    n = 0.6 * C.noise1(t * 3.1 * speed, seed) + 0.4 * C.noise1(t * 7.3 * speed + 11, seed + 5)
    return 1 - amount * C.clamp(0.5 + 0.5 * n)


# ---------- checks: python -m motionkit.light ----------
def _canvas(scale=1.0):
    w, h = int(C.W * scale), int(C.H * scale)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(s)
    ctx.scale(scale, scale)
    C.RS = scale
    ctx.set_source_rgb(0.42, 0.47, 0.55); ctx.paint()
    return s, ctx


def _pixels(s):
    s.flush()
    return np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1)).copy()


def shadow_problems(throw_fn=None, ground=820.0, x=960.0):
    """the cast shadow's rule as numbers: for lights all over the sky, the shadow of a point lies on the side away
    from the light, comes toward the viewer for a light behind the picture, and never gets shorter as the light
    comes down. Returns the cases that break it. throw_fn: the throw to test (default light.throw)"""
    fn = throw if throw_fn is None else throw_fn
    bad = []
    for lx in range(-200, C.W + 201, 160):
        last = None
        for ly in range(40, int(ground - LOW - 5), 30):         # coming down
            kx, ky, k = fn(Light(float(lx), float(ly)), x, ground)
            if (x - lx) * kx < -1e-9:
                bad.append(f'light at ({lx}, {ly}): the shadow points toward the light (kx {kx:+.2f})')
            if ky <= 0:
                bad.append(f'light at ({lx}, {ly}): a light behind the picture throws its shadow away from the viewer')
            n = math.hypot(kx, ky)
            if last is not None and n < last - 1e-9:
                bad.append(f'light at ({lx}, {ly}): the shadow got shorter as the light came down ({last:.3f} -> {n:.3f})')
            last = n
    return bad


def shadow_pixels():
    """the same rule read from drawn pixels: a post under five lights; returns the cases where the drawn shadow's
    middle is not on the far side of the post from the light, or where a lower light drew a shorter shadow"""
    bad = []
    gy, px = 760.0, 960.0
    post = lambda ctx: (lambda: ctx.rectangle(px - 20, gy - 300, 40, 300))
    for lx in (300.0, 1620.0):
        last = 0.0
        for ly in (120.0, 300.0, 480.0, 600.0):
            s, ctx = _canvas(0.5)
            before = _pixels(s)
            cast(ctx, Light(lx, ly), post(ctx), col=(0, 0, 0, 1), a=0.8, tip=1.0)
            ch = np.abs(_pixels(s).astype(np.int16) - before).max(axis=2) > 8
            ys, xs = np.nonzero(ch)
            if not len(xs):
                bad.append(f'light at ({lx:.0f}, {ly:.0f}): no shadow drawn'); continue
            mid = xs.mean() / 0.5
            if (mid - px) * (px - lx) <= 0:
                bad.append(f'light at ({lx:.0f}, {ly:.0f}): the drawn shadow lies toward the light')
            if ys.min() / 0.5 < gy - 3:
                bad.append(f'light at ({lx:.0f}, {ly:.0f}): the shadow climbs above the ground line')
            ext = float(np.hypot((xs.max() - xs.min()), (ys.max() - ys.min()))) / 0.5
            if ext < last - 2:
                bad.append(f'light at ({lx:.0f}, {ly:.0f}): a lower light drew a shorter shadow ({last:.0f} -> {ext:.0f} px)')
            last = ext
    C.RS = 1.0
    return bad


def long_problems(fn=None):
    """the long shadow's rule read from drawn pixels: a disc under lights all round it; returns the cases where the
    drawn sweep does not lie on the far side of the disc from the light, where it grows shorter as the light comes
    down (|z| smaller), or where its far end is not paler than its near end. fn: the long_shadow to test"""
    fn = long_shadow if fn is None else fn
    bad = []
    cx, cy, r = C.W / 2, C.H / 2, 60.0
    for i in range(8):
        a = i * C.TAU / 8 + 0.2
        last = 0
        for z in (-1200.0, -700.0, -400.0):                     # the light comes down: sweeps of 75, 130 and 225 px
            L = Light(cx + 1500 * math.cos(a), cy + 1500 * math.sin(a), z=z)
            s, ctx = _canvas(0.5)
            before = _pixels(s)
            fn(ctx, L, lambda: ctx.arc(cx, cy, r, 0, C.TAU), col=(0, 0, 0, 1), a=0.9)
            d = np.abs(_pixels(s).astype(np.int16) - before).max(axis=2)
            ys, xs = np.nonzero(d > 6)
            if not len(xs):
                bad.append(f'light at {math.degrees(a):.0f} deg, z {z:.0f}: no long shadow drawn'); continue
            mx, my = xs.mean() / 0.5 - cx, ys.mean() / 0.5 - cy
            if mx * (cx - L.x) + my * (cy - L.y) <= 0:
                bad.append(f'light at {math.degrees(a):.0f} deg, z {z:.0f}: the long shadow lies toward the light')
            if len(xs) < last - 40:
                bad.append(f'light at {math.degrees(a):.0f} deg, z {z:.0f}: a lower light drew a shorter long shadow')
            last = len(xs)
            ux, uy = -math.cos(a), -math.sin(a)                 # the way of the sweep: sample it near the disc and near its end
            proj = (xs / 0.5 - cx) * ux + (ys / 0.5 - cy) * uy
            near, far = d[ys, xs][(proj > r + 4) & (proj < r + 30)], d[ys, xs][proj > proj.max() - 30]
            if z == -400.0 and len(near) and len(far) and not far.mean() < near.mean():
                bad.append(f'light at {math.degrees(a):.0f} deg, z {z:.0f}: the long shadow does not pale toward its end')
    C.RS = 1.0
    return bad


def flare_problems(parts_fn=None, tol=0.5):
    """the flare's rule: every part lies on the line from the light through the centre of the frame, and the flare
    is gone when the light is fully covered or far outside the frame. Returns the cases that break it"""
    fn = flare_parts if parts_fn is None else parts_fn
    bad = []
    cx, cy = C.W / 2, C.H / 2
    for sx in range(0, C.W + 1, 240):
        for sy in range(0, C.H + 1, 180):
            L_ = math.hypot(cx - sx, cy - sy)
            for kind, x, y, r, col, al in fn(float(sx), float(sy)):
                off = abs((x - sx) * (cy - sy) - (y - sy) * (cx - sx)) / L_ if L_ > 1e-6 else math.hypot(x - sx, y - sy)
                if off > tol:
                    bad.append(f'light at ({sx}, {sy}): the {kind} at ({x:.0f}, {y:.0f}) is {off:.1f} px off the line')
    if fn(500.0, 300.0, 1.0, 1.0):
        bad.append('a fully covered light still flares')
    if fn(-C.W * 0.5, 300.0):
        bad.append('a light half a screen outside the frame still flares')
    return bad


def _lum(px):
    """the luminance 0..1 of BGRA pixels (an (..., 4) uint8 array)"""
    return (0.0722 * px[..., 0] + 0.7152 * px[..., 1] + 0.2126 * px[..., 2]) / 255.0


def _axis(mask):
    """the direction (degrees, 0..180) of the long axis of the True pixels of a mask"""
    ys, xs = np.nonzero(mask)
    if len(xs) < 20:
        return None
    xs, ys = xs - xs.mean(), ys - ys.mean()
    cxx, cyy, cxy = (xs * xs).mean(), (ys * ys).mean(), (xs * ys).mean()
    return math.degrees(0.5 * math.atan2(2 * cxy, cxx - cyy)) % 180


def parallel_problems(throw_fn=None, ground=820.0):
    """a far light's rule (the sun, the moon: light.day's light): things standing on one ground throw parallel
    shadows. For far lights all over the sky the throw is the same at x = 150, 960 and 1770; three posts drawn
    under it throw shadows whose long axes agree within 1.5 degrees; and light.day's light is far. Returns the
    cases. throw_fn: the throw to test (default light.throw)"""
    fn = throw if throw_fn is None else throw_fn
    bad = []
    for lx in range(-200, C.W + 201, 240):
        for ly in range(60, int(ground - LOW - 5), 120):
            L = Light(float(lx), float(ly), far=True)
            got = [fn(L, x, ground)[:2] for x in (150.0, 960.0, 1770.0)]
            spread = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a in got for b in got)
            if spread > 1e-6:
                bad.append(f'far light at ({lx}, {ly}): shadows fan out (the throw differs by {spread:.3f} across the ground)')
    for lx, ly in ((260.0, 240.0), (1500.0, 120.0), (960.0, 400.0)):
        angles = []
        for px in (300.0, 960.0, 1620.0):
            s, ctx = _canvas(0.5)
            before = _pixels(s)
            cast(ctx, Light(lx, ly, far=True), lambda: ctx.rectangle(px - 12, ground - 260, 24, 260), col=(0, 0, 0, 1), a=0.8, tip=1.0)
            angles.append(_axis(np.abs(_pixels(s).astype(np.int16) - before).max(axis=2) > 8))
        if None in angles:
            bad.append(f'far light at ({lx:.0f}, {ly:.0f}): a post threw no shadow'); continue
        spread = max(min(abs(a - b), 180 - abs(a - b)) for a in angles for b in angles)
        if spread > 1.5:
            bad.append(f'far light at ({lx:.0f}, {ly:.0f}): the drawn shadows of three posts differ by {spread:.1f} degrees')
    C.RS = 1.0
    for k in (0.3, 0.5, 0.7, 0.95):
        if not day(k).light.far:
            bad.append(f'light.day({k}): the light of the hour is not far, so its shadows would fan out')
    return bad


def _hidden_lit(sil, lit, ux, uy, s0, s1):
    """the share of the lit pixels (mask) from which a line toward the light (ux, uy) comes back into the
    silhouette (alpha map 0..255) between s0 and s1 px: rim on an edge that the shape itself hides"""
    h, w = sil.shape
    ys, xs = np.nonzero(lit)
    if not len(xs):
        return 0.0, 0
    hid = np.zeros(len(xs), bool)
    for d in np.arange(s0, s1, 1.0):
        x, y = np.round(xs + ux * d).astype(int), np.round(ys + uy * d).astype(int)
        ok = (x >= 0) & (x < w) & (y >= 0) & (y < h)
        hid[ok] |= sil[y[ok], x[ok]] > 128
    return float(hid.mean()), len(xs)


RIM_HIDDEN = 0.03   # the most of a rim that may lie on edges the shape itself hides from the light


def rim_problems(rim_fn=None):
    """the rim light's rule read from pixels: a rim lies only on the outer edge of the silhouette, on the side
    toward the light. Two legs joined at the top under a light from either side: the near leg's outer edge is lit,
    the far leg's inner edge (behind the near leg, seen from the light) stays dark. A person with the hands on the
    hips under four lights: no more than RIM_HIDDEN of the rim lies where a line toward the light comes back into
    the body (between the legs, inside an arm). Returns the cases; rim_fn: the rim to test (default light.rim)"""
    from . import figure as F
    fn = rim if rim_fn is None else rim_fn
    bad = []
    w = 8.0
    legs = lambda ctx: (lambda: (ctx.rectangle(800, 300, 240, 120), ctx.rectangle(800, 300, 90, 500), ctx.rectangle(950, 300, 90, 500)))
    for lx, near, far in ((60.0, (800, 806), (950, 960)), (1860.0, (1034, 1040), (880, 890))):
        s, ctx = _canvas(0.5)
        look_fill = legs(ctx)
        ctx.new_path(); look_fill(); ctx.set_source_rgb(0.2, 0.2, 0.25); ctx.fill()
        before = _pixels(s)
        fn(ctx, Light(lx, 600.0), legs(ctx), w=w, col=(1, 1, 1, 1), a=1.0)
        d = np.abs(_pixels(s).astype(np.int16) - before).max(axis=2)
        band = lambda x0, x1: d[int(440 * 0.5):int(780 * 0.5), int(x0 * 0.5):int(x1 * 0.5)]
        side = 'left' if lx < 960 else 'right'
        if band(*near).mean() < 60:
            bad.append(f'light from the {side}: the near leg\'s outer edge takes no rim ({band(*near).mean():.0f})')
        if band(*far).max() > 12:
            bad.append(f'light from the {side}: the far leg\'s inner edge is lit ({band(*far).max()} of 255), behind the near leg')
    for build, pose in (('pop-sam', 'hands-on-hips'), ('pop-iris', 'stand')):
        for lx, ly in ((80.0, 560.0), (1840.0, 600.0), (300.0, 80.0), (1700.0, 160.0)):
            s, ctx = _canvas(0.5)
            man = cutout(ctx, lambda: F.person(ctx, 960, 900, 600, build, pose), box(960, 900, 600))
            man.paint(ctx)
            before = _pixels(s)
            sil = np.zeros(before.shape[:2], np.uint8)
            got = man.alpha()
            if got is not None:
                a, x0, y0 = got
                hh, ww = a.shape
                X0, Y0 = int(round(x0)), int(round(y0))
                sil[max(0, Y0):Y0 + hh, max(0, X0):X0 + ww] = a[max(0, -Y0):sil.shape[0] - Y0, max(0, -X0):sil.shape[1] - X0]
            L = Light(lx, ly)
            fn(ctx, L, man, w=w, col=(1, 1, 1, 1), a=1.0)
            lit = np.abs(_pixels(s).astype(np.int16) - before).max(axis=2) > 24
            ux, uy, _, _ = _toward(L, man, None)
            share, n = _hidden_lit(sil, lit, ux, uy, (w + 4) * 0.5, 0.2 * man.box[2] * 0.5)
            if n < 200:
                bad.append(f'{build} {pose}, light at ({lx:.0f}, {ly:.0f}): hardly any rim drawn ({n} px)')
            elif share > RIM_HIDDEN:
                bad.append(f'{build} {pose}, light at ({lx:.0f}, {ly:.0f}): {share:.0%} of the rim lies on edges the body hides from the light (limit {RIM_HIDDEN:.0%})')
    C.RS = 1.0
    return bad


def cover_problems(small=True):
    """covered() and the rays' map read a cutout where it is drawn, at any render scale: a disc captured as a cutout
    over a light covers it (1), one beside it does not (0), at scale 1 and 0.5. Returns the cases; small=False
    lays the cutout without the small map's matrix (the old fault: a hand held over the sun hid nothing)"""
    bad = []
    for rs in (1.0, 0.5):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(C.W * rs), int(C.H * rs))
        ctx = cairo.Context(s); ctx.scale(rs, rs)
        C.RS = rs
        disc = cutout(ctx, lambda: C.circle(ctx, 1300, 400, 90, (1, 1, 1, 1)), (1180, 280, 240, 240))
        keep = _occluders
        if not small:
            def _occ(ctx_, occ, small_=None):
                return keep(ctx_, occ)
            globals()['_occluders'] = _occ
        try:
            on, off = covered(ctx, Light(1300, 400, r=40), disc), covered(ctx, Light(600, 400, r=40), disc)
        finally:
            globals()['_occluders'] = keep
        if on < 0.95:
            bad.append(f'scale {rs:g}: a cutout held over the light covers {on:.0%} of it')
        if off > 0.05:
            bad.append(f'scale {rs:g}: a cutout beside the light covers {off:.0%} of it')
    C.RS = 1.0
    return bad


SHADE_GAP = 0.6     # the inner edge of the near leg is shaded at least this share as deep as the rest of its shade


def shade_problems(shade_fn=None):
    """the form shade's rule read from pixels: the shade runs on to the shape's far edge, with no lit stripe where
    another part of the shape lies near (two legs joined at the top, under a light from either side: the near
    leg's inner edge is shaded like the rest of its shade band), and a convex shape (a ball) takes exactly the
    plain crescent. Returns the cases; shade_fn: the shade to test (default light.shade)"""
    fn = shade if shade_fn is None else shade_fn
    bad = []
    legs = lambda ctx: (lambda: (ctx.rectangle(800, 300, 240, 120), ctx.rectangle(800, 300, 90, 500), ctx.rectangle(950, 300, 90, 500)))
    for lx, body, inner in ((60.0, (826, 870), (880, 888)), (1860.0, (970, 1014), (952, 960))):
        s, ctx = _canvas(0.5)
        ctx.new_path(); legs(ctx)(); ctx.set_source_rgb(0.9, 0.85, 0.8); ctx.fill()
        before = _pixels(s)
        fn(ctx, Light(lx, 600.0), legs(ctx), col=(0, 0, 0, 1), a=0.6)
        d = np.abs(_pixels(s).astype(np.int16) - before).max(axis=2)
        band = lambda x0, x1: d[int(460 * 0.5):int(780 * 0.5), int(x0 * 0.5):int(x1 * 0.5)].mean()
        side = 'left' if lx < 960 else 'right'
        if band(*body) < 40:
            bad.append(f'light from the {side}: the near leg takes no form shade ({band(*body):.0f})')
        elif band(*inner) < SHADE_GAP * band(*body):
            bad.append(f'light from the {side}: a lit stripe down the near leg\'s inner edge ({band(*inner):.0f} against {band(*body):.0f} in its shade)')
    s, ctx = _canvas(0.5)
    ball = lambda: ctx.arc(960, 540, 200, 0, 2 * math.pi)
    ctx.new_path(); ball(); ctx.set_source_rgb(0.9, 0.85, 0.8); ctx.fill()
    fn(ctx, Light(300.0, 200.0), ball, col=(0, 0, 0, 1), a=0.6)
    got = _pixels(s)
    s2, ctx2 = _canvas(0.5)
    ball2 = lambda: ctx2.arc(960, 540, 200, 0, 2 * math.pi)
    ctx2.new_path(); ball2(); ctx2.set_source_rgb(0.9, 0.85, 0.8); ctx2.fill()
    cut = _cut_of(ctx2, ball2)
    ux, uy, _, _ = _toward(Light(300.0, 200.0), cut, None)
    w = 0.3 * min(cut.box[2], cut.box[3])
    with C.bleed():
        _edge(ctx2, cut, ux * w, uy * w, (0, 0, 0, 1), 0.6)
    diff = int(np.abs(got.astype(np.int16) - _pixels(s2)).max())
    if diff > 2:
        bad.append(f'a ball\'s form shade is no longer the plain crescent ({diff} of 255 off)')
    C.RS = 1.0
    return bad


def _plain_shade(ctx, L, shape, w=None, col='ink', a=0.2, at=None):
    """the old form shade (the shape less its copy moved toward the light), for the shade check's self-test"""
    L = of(L)
    cut = _cut_of(ctx, shape)
    ux, uy, _, _ = _toward(L, cut, at)
    w = 0.3 * min(cut.box[2], cut.box[3]) if w is None else w
    with C.bleed():
        _edge(ctx, cut, ux * w, uy * w, _col(col), a * min(1.0, L.k))


FOG_CORNER = 0.1    # the most a dark room's corners may be cleared (0 dark .. 1 as lit as the bare wall)
FOG_GAP = 0.5       # midway between two lamps the wall is cleared less than this share of beside a lamp
FOG_HAZE = 0.25     # the most of the screen that may sit half-lit (cleared 0.25 .. 0.75): the grey fog


def fog_problems(clear=None):
    """the dark room's rule read from pixels: a pale wall made dark with light.dark(0.9) round three lamps 560 to
    600 px apart, each with its glow (the night shot of the first light reel, at its reach of 500 px and at the
    default). Each lamp must leave a pool of its own: the corners stay dark (cleared by at most FOG_CORNER), the
    dark comes back between two lamps (FOG_GAP) and at most FOG_HAZE of the screen sits half-lit. Returns the
    cases; clear: the clearing to test (default clear_map)"""
    bad = []
    old = _CLEAR[0]
    _CLEAR[0] = clear_map if clear is None else clear
    try:
        wall = (0.9, 0.84, 0.74, 1.0)
        lamps = [Light(400.0, 400.0, 'lamp', r=30), Light(960.0, 330.0, 'lamp', r=30), Light(1560.0, 400.0, 'lamp', r=30)]
        for reach in (500, 620):
            s0, c0 = _canvas(0.25)
            c0.set_source_rgba(*wall); c0.paint()
            bare = _lum(_pixels(s0))
            dark(c0, lamps, 0.9, reach=reach)
            for L in lamps:
                glow(c0, L)
            lum = _lum(_pixels(s0))
            s1, c1 = _canvas(0.25)
            c1.set_source_rgba(*wall); c1.paint()
            dark(c1, [L.times(0) for L in lamps], 0.9, reach=reach)
            shut = _lum(_pixels(s1))
            cl = (lum - shut) / np.maximum(1e-3, bare - shut)
            h, w = cl.shape
            at = lambda x, y: float(cl[int(y * 0.25), int(x * 0.25)])
            q = (h // 9, w // 12)
            corner = max(float(cl[:q[0], :q[1]].mean()), float(cl[:q[0], -q[1]:].mean()), float(cl[-q[0]:, :q[1]].mean()), float(cl[-q[0]:, -q[1]:].mean()))
            if corner > FOG_CORNER:
                bad.append(f'reach {reach}: the corners of a dark room are {corner:.0%} lit (limit {FOG_CORNER:.0%})')
            gap = at(680, 365) / max(1e-3, at(470, 400))
            if gap > FOG_GAP:
                bad.append(f'reach {reach}: midway between two lamps the wall is {gap:.0%} as lit as beside one: the pools run together (limit {FOG_GAP:.0%})')
            haze = float(((cl > 0.25) & (cl < 0.75)).mean())
            if haze > FOG_HAZE:
                bad.append(f'reach {reach}: {haze:.0%} of the screen is half-lit, a grey fog (limit {FOG_HAZE:.0%})')
    finally:
        _CLEAR[0] = old
        C.RS = 1.0
    return bad


def _zero_cases():
    """(name, draw(ctx, L)) for every function that draws light: each must draw nothing for a light of strength 0"""
    shape = lambda ctx: (lambda: ctx.arc(900, 600, 120, 0, C.TAU))
    occ = [(700, 200, 80, 600), (1000, 200, 80, 600)]
    return [
        ('cast (path)', lambda ctx, L: cast(ctx, L, shape(ctx), ground=760)),
        ('cast (cutout)', lambda ctx, L: cast(ctx, L, _cut_of(ctx, shape(ctx)), ground=760)),
        ('cast (soft)', lambda ctx, L: cast(ctx, L, shape(ctx), ground=760, soft=10)),
        ('long_shadow', lambda ctx, L: long_shadow(ctx, L, shape(ctx))),
        ('long_shadow (solid)', lambda ctx, L: long_shadow(ctx, L, shape(ctx), fade=0)),
        ('rim', lambda ctx, L: rim(ctx, L, shape(ctx))),
        ('shade', lambda ctx, L: shade(ctx, L, shape(ctx))),
        ('shade (split)', lambda ctx, L: shade(ctx, L, shape(ctx), split=True)),
        ('window (floor)', lambda ctx, L: window(ctx, L, (700, 200, 300, 360), floor=760)),
        ('window (beam)', lambda ctx, L: window(ctx, L, (700, 200, 300, 360), floor=760, a=0.0, beam=0.3)),
        ('window (wall)', lambda ctx, L: window(ctx, L, (700, 200, 300, 360))),
        ('rays', lambda ctx, L: rays(ctx, L, 1.0, occ)),
        ('rays (gaps)', lambda ctx, L: rays(ctx, L, 1.0, None, gaps=[(500, 100, 300, 300)])),
        ('flare', lambda ctx, L: flare(ctx, L)),
        ('glow', lambda ctx, L: glow(ctx, L)),
    ]


def zero_problems(k=0.0):
    """nothing is drawn when the strength is 0: every drawing function is run on a canvas with a light of strength
    k and the pixels compared. Returns the names that changed a pixel (k = 0), so with k = 1 it must name them all:
    that is the self-test"""
    bad = []
    for name, fn in _zero_cases():
        s, ctx = _canvas(0.5)
        before = _pixels(s)
        fn(ctx, Light(400.0, 180.0, k=k))
        if np.abs(_pixels(s).astype(np.int16) - before).max() > 0:
            bad.append(name)
    C.RS = 1.0
    return bad


RAY_STEP = 0.02     # the most a cell of the rays' map may change from one frame to the next (of 1) under a light that stands still
RAY_MOVE = 0.02     # the most the whole map may change on average in one frame under a light that travels 300 px a second


def ray_problems(shafts_fn=None, step=RAY_STEP, move=RAY_MOVE):
    """no flicker in the rays: over three seconds of frames, no cell of the map changes by more than `step` between
    two frames while the light stands still, and while it travels at 300 px a second the map changes by less than
    `move` on average and its overall brightness never steps; light comes through a gap (the air behind an opening
    is over three times as bright as the air behind the wall); and a post one cell wide keeps its shadow wherever
    the light stands. Returns the cases that break it"""
    fn = lit_air if shafts_fn is None else shafts_fn
    h, w = 180, 320                                             # a 1920x1080 screen in cells, whatever the film's is
    occ = np.zeros((h, w), np.float32)
    occ[20:150, 100:112] = 1; occ[20:150, 150:158] = 1; occ[60:70, 0:320] = 1; occ[20:60, 200:260] = 1
    bad = []
    prev, worst = None, 0.0
    for i in range(90):
        m = fn(occ, 130.0, 40.0, i / C.FPS)
        if prev is not None:
            worst = max(worst, float(np.abs(m - prev).max()))
        prev = m
    if worst > step:
        bad.append(f'a still light: a cell of the rays changes by {worst:.3f} in one frame (limit {step})')
    prev, worst, lurch = None, 0.0, 0.0
    for i in range(90):
        m = fn(occ, 60.0 + i * 300 / C.FPS / CELL, 40.0, i / C.FPS)
        if prev is not None:
            worst = max(worst, float(np.abs(m - prev).mean()))
            lurch = max(lurch, abs(float(m.mean()) - float(prev.mean())))
        prev = m
    if worst > move:
        bad.append(f'a moving light: the rays change by {worst:.3f} on average in one frame (limit {move})')
    if lurch > move:
        bad.append(f'a moving light: the brightness of the rays steps by {lurch:.4f} in one frame (limit {move})')
    wall = np.zeros((h, w), np.float32)
    wall[70:80, :] = 1; wall[70:80, 150:170] = 0                # a wall under the light with one opening
    m = fn(wall, 160.0, 30.0, 0.0, live=0.0)
    lit_, shut = float(m[82:100, 152:168].mean()), float(m[82:100, 60:100].mean())
    if not lit_ > 3 * shut + 0.02:
        bad.append(f'light does not come through the gap: {lit_:.3f} behind the opening, {shut:.3f} behind the wall')
    post = np.zeros((h, w), np.float32)
    post[60:120, 160] = 1                                       # a post one cell wide: its shadow must never drop out
    for i in range(61):
        lx = 100.0 + i * 2.03
        m = fn(post, lx, 30.0, 0.0, live=0.0)
        ux, uy = 160.5 - lx, 90.0 - 30.0
        n = math.hypot(ux, uy)
        ux, uy = ux / n, uy / n
        bx, by = 160.5 + ux * 6, 90.0 + uy * 6                  # six cells behind the post, and the open air on both sides of that
        dark = float(m[int(by) - 1:int(by) + 2, int(bx) - 1:int(bx) + 2].min())
        open_ = max(float(m[int(by + ux * 9), int(bx - uy * 9)]), float(m[int(by - ux * 9), int(bx + uy * 9)]))
        if not dark < 0.7 * open_:
            bad.append(f'light at x = {lx * CELL:.0f}: a {CELL} px post throws no shadow ({dark:.3f} behind it, {open_:.3f} beside it)')
            break
    return bad


def day_problems(n=2000, fn=None):
    """the day's rule: the Day changes smoothly all round the clock (also from 1 back to 0), the sun is up between
    dawn and dusk, and the light's strength is 0 at the moment it jumps from the sun to the moon. Returns the cases"""
    bad = []
    day = fn or globals()['day']
    prev = day(0.0)
    for i in range(1, n + 1):
        d = day(i / n)
        jump = math.hypot(d.light.x - prev.light.x, d.light.y - prev.light.y)
        if jump > C.W * 0.02 and max(d.light.k, prev.light.k) > 0.02:
            bad.append(f'k = {i / n:.4f}: the light jumps {jump:.0f} px at strength {max(d.light.k, prev.light.k):.2f}')
        if abs(d.light.k - prev.light.k) > 0.03:
            bad.append(f'k = {i / n:.4f}: the light\'s strength jumps by {abs(d.light.k - prev.light.k):.3f}')
        for nm in ('top', 'bottom', 'amb'):
            dc = max(abs(a - b) for a, b in zip(getattr(d, nm), getattr(prev, nm)))
            if dc > 0.02:
                bad.append(f'k = {i / n:.4f}: {nm} jumps by {dc:.3f}')
        prev = d
    for k in (0.3, 0.4, 0.5, 0.6, 0.7):
        if day(k).sun[1] >= day(k).horizon:
            bad.append(f'k = {k}: the sun is under the horizon by day')
    for k in (0.0, 0.1, 0.9):
        if day(k).sun[1] <= day(k).horizon:
            bad.append(f'k = {k}: the sun is over the horizon at night')
    return bad


LAMP_STEP = 0.4     # the most a lamp curve may change in one frame (of 1): a strike takes several frames, never one


def lamp_problems(step=LAMP_STEP):
    """the lamp curves' rule: warm_up is 0 before and 1 after, dying is 1 before and 0 after, beat is 1 on its hits
    and `low` between, and none of them changes by more than `step` in one frame. Returns the cases"""
    bad = []
    if warm_up(0.99, 1.0) != 0 or abs(warm_up(2.2, 1.0) - 1) > 1e-6:
        bad.append('warm_up is not 0 before and 1 after')
    if dying(0.9, 1.0, 3.0) != 1 or dying(3.0, 1.0, 3.0) != 0:
        bad.append('dying is not 1 before and 0 after')
    if abs(beat(2.0, [1.0, 2.0, 3.0]) - 1) > 1e-6 or abs(beat(2.8, [1.0, 2.0, 3.0]) - 0.55) > 0.02:
        bad.append('beat is not 1 on a hit and low between')
    for name, fn in (('warm_up', lambda t: warm_up(t, 0.5)), ('dying', lambda t: dying(t, 0.5, 3.0)),
                     ('beat', lambda t: beat(t, [0.75, 1.5, 2.25])), ('flicker', lambda t: flicker(t))):
        worst = max(abs(fn((i + 1) / C.FPS) - fn(i / C.FPS)) for i in range(120))
        if worst > step:
            bad.append(f'{name} changes by {worst:.2f} in one frame (limit {step})')
    return bad


def timings(n=6):
    """ms per call at 1920x1080 for every function that draws: [(name, ms)]"""
    import time
    from . import figure as F
    out = []
    s, ctx = _canvas(1.0)
    L = Light(420.0, 240.0)
    gy = 860.0
    blockp = lambda: C.rrect(ctx, 1000, gy - 320, 220, 320, 30)
    man = cutout(ctx, lambda: F.person(ctx, 700, gy, 420, 'pop-iris', 'stand'), box(700, gy, 420))
    trees = [(300 + 260 * i, 0, 70, gy) for i in range(6)] + [(0, 0, C.W, 150)]
    mk = occlusion(ctx, trees)
    D = day(0.3)
    cases = [
        ('day', lambda: day(0.3)), ('sky', lambda: sky(ctx, D, 1.0)), ('ambient', lambda: ambient(ctx, day(0.9))),
        ('cast (path)', lambda: cast(ctx, L, blockp)), ('cast (cutout: a person)', lambda: cast(ctx, L, man, ground=gy)),
        ('cast (soft 10)', lambda: cast(ctx, L, blockp, soft=10)), ('long_shadow (a card, 400 px)', lambda: long_shadow(ctx, L, blockp, length=400)),
        ('long_shadow (a five-letter word, 400 px)', lambda: long_shadow(ctx, L, lambda: C.text_path(ctx, 'LIGHT', 960, 600, 230, 'display'), length=400)),
        ('rim (path)', lambda: rim(ctx, L, blockp)), ('rim (a person)', lambda: rim(ctx, L, man)),
        ('shade (path)', lambda: shade(ctx, L, blockp)), ('shade (a person)', lambda: shade(ctx, L, man)),
        ('lit (a person: shadow, paint, shade, rim)', lambda: lit(ctx, L, man, ground=gy)),
        ('cutout (a box)', lambda: cutout(ctx, lambda: C.rect(ctx, 1000, gy - 320, 220, 320, (1, 0, 0, 1)), (990, gy - 330, 240, 340))),
        ('window (floor)', lambda: window(ctx, L, (800, 200, 360, 420), floor=gy)),
        ('window (floor, beam)', lambda: window(ctx, L, (800, 200, 360, 420), floor=gy, beam=0.2)),
        ('window (wall)', lambda: window(ctx, L, (800, 200, 360, 420))),
        ('occlusion (7 boxes)', lambda: occlusion(ctx, trees)), ('covered', lambda: covered(ctx, L, mk)),
        ('rays (mask given)', lambda: rays(ctx, L, 1.0, mk)), ('rays (7 boxes)', lambda: rays(ctx, L, 1.0, trees)),
        ('rays (gaps: 4 panes)', lambda: rays(ctx, L, 1.0, None, gaps=lambda: panes(ctx, (800, 200, 360, 420)))),
        ('flare', lambda: flare(ctx, L)), ('glow', lambda: glow(ctx, L)), ('dark (2 lights)', lambda: dark(ctx, [L, L.at(1400, 300)])),
    ]
    for name, fn in cases:
        fn()
        t0 = time.perf_counter()
        for _ in range(n):
            fn()
        out.append((name, (time.perf_counter() - t0) / n * 1000))
    C.RS = 1.0
    return out


def check(verbose=True):
    """every check of this module, each with the self-test that proves it catches a broken case; returns the findings"""
    bad = []
    groups = [
        ('SHADOW CHECK', shadow_problems() + shadow_pixels() + long_problems(),
         bool(shadow_problems(lambda L, x, g, *a: (lambda r: (-r[0], r[1], r[2]))(throw(L, x, g, *a)))) and
         bool(shadow_problems(lambda L, x, g, *a: (lambda r, hl: (r[0] * (hl / 800) ** 2, r[1] * (hl / 800) ** 2, r[2]))(throw(L, x, g, *a), g - L.y))) and
         bool(long_problems(lambda ctx, L, p, **kw: long_shadow(ctx, L.at(C.W - L.x, C.H - L.y), p, **kw))),
         'a shadow thrown toward the light, or one that shrinks as the light comes down, is no longer caught'),
        ('FLARE CHECK', flare_problems(),
         bool(flare_problems(lambda *a, **kw: [(p[0], p[1], p[2] + (40 if p[0] == 'hex' else 0)) + p[3:] for p in flare_parts(*a, **kw)])),
         'a ghost 40 px off the line is no longer caught'),
        ('ZERO CHECK', zero_problems(0.0), len(zero_problems(1.0)) == len(_zero_cases()),
         'a function that draws nothing at full strength is not seen: the zero check cannot tell'),
        ('RAY CHECK', ray_problems(), bool(ray_problems(lambda occ, lx, ly, t=0.0, **kw: lit_air(occ, lx, ly, t, seed=int(t * C.FPS), **kw))),
         'rays that take a new seed on every frame are no longer caught'),
        ('DAY CHECK', day_problems(), bool(day_problems(fn=lambda k: (lambda d: replace(d, light=d.light.times(1.0 / max(d.light.k, 1e-9))))(day(k)))),
         'a sun that hands over to the moon at full strength (the light jumps across the sky) is no longer caught'),
        ('LAMP CHECK', lamp_problems(), bool(lamp_problems(0.02)), 'a lamp curve that steps in one frame is no longer caught'),
        ('PARALLEL CHECK', parallel_problems(), bool(parallel_problems(lambda L, x, g, *a: throw(replace(L, far=False), x, g, *a))),
         'a sun whose shadows fan out from a point (thrown as a lamp\'s) is no longer caught'),
        ('RIM CHECK', rim_problems(), bool(rim_problems(lambda ctx, L, sh, **kw: rim(ctx, L, sh, hide=0, **kw))),
         'a rim drawn down every edge that faces the light (the inside of the legs, of an arm) is no longer caught'),
        ('FOG CHECK', fog_problems(), bool(fog_problems(_clear_wide)),
         'lamps whose lit middles run together into one grey wash are no longer caught'),
        ('COVER CHECK', cover_problems(), bool(cover_problems(small=False)),
         'a cutout laid on the small map at full size (a hand over the sun that hides nothing) is no longer caught'),
        ('SHADE CHECK', shade_problems(), bool(shade_problems(_plain_shade)),
         'a form shade that leaves a lit stripe down the near leg (a part printed inside the shade) is no longer caught'),
    ]
    for name, found, selftest, why in groups:
        if not selftest:
            found = found + [f'self-test: {why}']
        if found and verbose:
            print(name)
            for f in found[:12]:
                print('  ' + f)
            if len(found) > 12:
                print(f'  ... and {len(found) - 12} more')
        bad += found
    return bad


def main():
    """the command line: run the checks, print the ms per call, exit 1 on a finding"""
    import argparse, os, sys
    ap = argparse.ArgumentParser(description='drawn light: checks and timings')
    ap.add_argument('--brand', help='brand.json to work in (default: examples/blank)')
    ap.add_argument('--no-time', action='store_true', help='skip the timings')
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(a.brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    bad = check()
    if not a.no_time:
        print('ms per call at 1920x1080')
        for name, ms in timings():
            print(f'  {name:44s} {ms:6.1f}')
    print(f'light: {len(bad)} finding{"" if len(bad) == 1 else "s"} (11 checks, each with its self-test)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
