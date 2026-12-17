"""Liquids in the flat look: readable shapes with good timing, not a simulation for its own sake. A fill rises in a
glass with a meniscus and sloshes when the glass moves (its surface stays level with the world while the glass
tilts); a pour arcs from a lip under gravity, thins as it falls, splashes and raises the level it lands in; a tap
drips on a loop; things splash in; rain rings a puddle; the sea rolls; soda fizzes; steam curls; a spill spreads on a
table and stops at its edge.

    from motionkit import liquid as Q
    g = Q.Fill('glass', 300, vol=0.4, col='juice', pose=(960, 900, 0.0))   # a glass standing on (960, 900), 300 tall
    g.draw(ctx, t)                          # the glass, the juice (level from the glass's own profile, meniscus), glass front
    g = Q.Fill('bottle', 380, vol=0.8, col='soda', pose=lambda t: (x(t), y(t), tilt(t)))   # it moves: the surface
                                            # stays level with the world, sloshes against the move, settles
    p = Q.Pour(bottle, glass, t0=1.0, t1=5.0)  # what rises over the bottle's lip as it tilts falls into the glass
    p.draw(ctx, t)                          # the glass, the stream (arcs, thins, beads at its tail), splash, the bottle
    Q.drip(ctx, t, x, y, period=1.6, to=gy) # a tap that leaks, on a loop: swell, neck, let go, fall, splat
    Q.splash(ctx, t, t0, x, y, 120)         # something lands in liquid: a crown, drops on arcs, a jet, rings
    g.splash(ctx, t, t0, x)                 # ... in a vessel: the crown fits it, drops fall back in, rings stop at its walls
    Q.rings(ctx, t, t0, x, y, 140)          # ripples that spread and fade
    Q.puddle(ctx, t, x, y, 520, rain=5)     # a puddle in the rain: each drop seen falling, then its rings; a loop
    Q.rain(ctx, t)                          # streaks of rain over the frame (or a box); a loop
    Q.sea(ctx, t, y)                        # bands of rolling waves for a sea, or one calm band for a pool; a loop
    Q.sea(ctx, t, y, after=lambda c, i, P: ...)   # draw a bottle riding band i: y, a = Q.ride(P, x)
    Q.fizz(ctx, t, glass)                   # bubbles rising in a fizzy drink and popping at its surface; a loop
    Q.steam(ctx, t, x, y, 140)              # soft curls over a hot drink; a loop
    Q.Spill(x, y, vol).draw(ctx, t)         # a puddle that spreads on a table top, stops at its edge and drips off it

Colours are names: a liquid ('water', 'coffee', 'tea', 'milk', 'juice', 'soda', 'lemonade', 'paint', 'slime',
'honey', 'wine', 'sea') is mixed from the brand's own tokens unless the brand names it in "colors"; any brand colour
name works too. Outlines and fills go through `look.*`, so the brand's manner draws them its own way.

Rules it keeps (`python -m motionkit.liquid out/liquid/liquid.png` writes the sheets and checks each, with a
self-test that proves the check catches a broken case): the level is found from the vessel's own profile, so a pour
raises it by exactly what landed (a narrow neck rises faster); a tilted vessel keeps its liquid's area and a level
surface; a drop keeps its area while it stretches and falls; a slosh dies away; nothing but the stream and the splash
is drawn outside the vessel, and a splash in a vessel (Fill.splash, drip(into=fill)) keeps its rings on the surface
and its crown and drops inside the walls and over the mouth; what says it loops, loops; a spill stops at the table's
edges and only grows.
Everything is a pure function of t: the slosh, the pour and the spill are stepped from their start at a fixed step,
the same in every process.
"""
import math, os, zlib
from contextlib import contextmanager
import numpy as np
import cairo
from . import core as C
from . import style, look

G = 5200.0          # px/s2 at 1080p: a drop falls 300 px in 0.34 s (cartoon timing, a little slower than life)
DT = 1 / 240        # s: the step of every simulation here (slosh, pour, spill)
BIG = 4000.0        # px: far enough to close a half-plane
SLOSH_MAX = 0.42    # rad: the most a surface leans in a slosh (it saturates softly toward it)

# ---------- colours ----------
TONES = {           # a liquid's colour when the brand does not name it: mixed from the brand's own tokens
    'water':    lambda s: C.mixc(_scene('sky'), s.paper, 0.18),
    'sea':      lambda s: C.mixc(C.mixc(s.secondary, _scene('sky'), 0.35), s.ink, 0.2),
    'coffee':   lambda s: C.mixc(_scene('wood'), s.ink, 0.55),
    'tea':      lambda s: C.mixc(s.accent, _scene('wood'), 0.62),
    'milk':     lambda s: C.mixc(s.paper, s.bg, 0.1),
    'juice':    lambda s: C.mixc(s.accent, _scene('alarm'), 0.3),
    'soda':     lambda s: C.mixc(C.mixc(_scene('wood'), _scene('alarm'), 0.2), s.ink, 0.25),
    'lemonade': lambda s: C.mixc(s.accent, s.paper, 0.45),
    'paint':    lambda s: s.primary,
    'slime':    lambda s: C.mixc(s.secondary, s.accent, 0.42),
    'honey':    lambda s: C.mixc(s.accent, _scene('wood'), 0.32),
    'wine':     lambda s: C.mixc(_scene('alarm'), s.ink, 0.5),
    'glass':    lambda s: C.mixc(s.paper, _scene('sky'), 0.45),
}
KINDS = {           # how each liquid behaves: clear (0 opaque .. 1 see-through), visc (1 = water), foam, fizz
    'water':    dict(clear=0.55),
    'sea':      dict(clear=0.0),
    'coffee':   dict(clear=0.05),
    'tea':      dict(clear=0.3),
    'milk':     dict(clear=0.0, visc=1.3),
    'juice':    dict(clear=0.12, visc=1.2),
    'soda':     dict(clear=0.15, foam=1.0, fizz=1.0),
    'lemonade': dict(clear=0.4, foam=0.4, fizz=1.0),
    'paint':    dict(clear=0.0, visc=3.0),
    'slime':    dict(clear=0.15, visc=6.0),
    'honey':    dict(clear=0.25, visc=9.0),
    'wine':     dict(clear=0.2),
}
PLAIN = dict(clear=0.1, visc=1.0, foam=0.0, fizz=0.0)


def _scene(name):
    from . import scenes
    return scenes.tone(name)


def tone(name):
    """a liquid's colour by name: the brand's own if it names it, else mixed from the brand (TONES); a brand colour
    name, a scene tone (sky, wood ...), 'light' or 'dark' (paper or ink, whichever is) or an (r, g, b, a) tuple"""
    if not isinstance(name, str):
        return name
    s = style.CURRENT
    if name in ('light', 'dark'):                               # paper or ink, whichever is lighter (darker)
        return getattr(_S(), 'paper' if name == 'light' else 'ink')
    if name in s.colors:
        return s.colors[name]
    if name in TONES:
        return TONES[name](_S())
    return _scene(name)


def kind(name):
    """how a liquid behaves, as a dict: clear (0 opaque .. 1 see-through), visc (1 = water), foam, fizz"""
    return {**PLAIN, **KINDS.get(name if isinstance(name, str) else '', {})}


_kind = kind


def _lum(c):
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


class _Light:
    """the style's tokens, with paper the lighter of paper and ink and ink the darker: a glint is light and a
    shade is dark even in a style that writes light on a dark board"""

    def __init__(self, s):
        self._s = s

    def __getattr__(self, k):
        s = self._s
        if k in ('paper', 'ink'):
            lo, hi = (s.paper, s.ink) if _lum(s.paper) < _lum(s.ink) else (s.ink, s.paper)
            return hi if k == 'paper' else lo
        return getattr(s, k)


def _S():
    return _Light(look.S())


def _seed(*a):
    return zlib.crc32(repr(a).encode())


# ---------- geometry helpers (numpy) ----------
def _cut(P, n, L):
    """the polygon P (N x 2) cut to the half-plane n . p >= L (Sutherland-Hodgman against one edge)"""
    d = P @ n - L
    ins = d >= 0
    Q = np.roll(P, -1, axis=0)
    dq = np.roll(d, -1)
    cross = ins != (dq >= 0)
    with np.errstate(divide='ignore', invalid='ignore'):
        k = np.where(cross, d / np.where(cross, d - dq, 1.0), 0.0)
    I = P + k[:, None] * (Q - P)
    return np.stack([P, I], axis=1)[np.stack([ins, cross], axis=1)]


def _area(P):
    """the area of a polygon (shoelace)"""
    if len(P) < 3:
        return 0.0
    x, y = P[:, 0], P[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def level(P, n, V, lo=None, hi=None, it=40):
    """the L at which the part of polygon P on the side n . p >= L has area V (the liquid's surface line)"""
    proj = P @ n
    a, b = float(proj.min()), float(proj.max())
    if V <= 0:
        return b
    if V >= _area(P):
        return a
    a, b = (a if lo is None else max(a, lo)), (b if hi is None else min(b, hi))
    fa, fb = _area(_cut(P, n, a)) - V, _area(_cut(P, n, b)) - V
    if fa < 0 or fb > 0:                                    # a warm bracket that missed: start over
        a, b = float(proj.min()), float(proj.max())
        fa, fb = _area(_cut(P, n, a)) - V, _area(_cut(P, n, b)) - V
    side = 0
    for _ in range(it):                                     # regula falsi (Illinois): the area falls as L grows
        m = (a * fb - b * fa) / (fb - fa) if fb != fa else (a + b) / 2
        fm = _area(_cut(P, n, m)) - V
        if abs(fm) < 0.05 or b - a < 1e-4:
            return m
        if fm > 0:
            a, fa = m, fm
            if side == 1:
                fb *= 0.5
            side = 1
        else:
            b, fb = m, fm
            if side == -1:
                fa *= 0.5
            side = -1
    return (a + b) / 2


def _rot(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s], [s, c]])


def _poly(ctx, P):
    """add the polygon P (rows of x, y) to the path"""
    ctx.new_sub_path()
    ctx.move_to(float(P[0][0]), float(P[0][1]))
    for x, y in P[1:]:
        ctx.line_to(float(x), float(y))
    ctx.close_path()


def _smooth_rows(w, sigma):
    """a profile smoothed by a Gaussian of sigma samples (the edges held)"""
    if sigma < 0.5:
        return w
    r = int(3 * sigma)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    return np.convolve(np.pad(w, r, mode='edge'), k, mode='valid')


# ---------- vessels ----------
SHAPES = {          # the outer right profile as (height, half width), both in vessel heights; wall, base and the
                    # round of the bottom corners in heights; view = how far we look down on the rim (its ry / rx)
    'glass':  dict(prof=((0, .30), (1, .37)), wall=.03, base=.09, view=.17, round_=.05),
    'tall':   dict(prof=((0, .21), (1, .26)), wall=.024, base=.075, view=.17, round_=.04),
    'mug':    dict(prof=((0, .37), (1, .39)), wall=.05, base=.06, view=.26, round_=.08, opaque=True, handle=True),
    'bottle': dict(prof=((0, .2), (.54, .2), (.75, .082), (.92, .074), (.925, .09), (1, .09)), wall=.018, base=.035,
                   view=.15, smooth=.022, round_=.05, lip=.92),
    'jar':    dict(prof=((0, .37), (.8, .37), (.87, .31), (1, .31)), wall=.024, base=.045, view=.17, smooth=.018,
                   round_=.06),
    'flask':  dict(prof=((0, .42), (.62, .11), (1, .1)), wall=.018, base=.03, view=.15, smooth=.025, round_=.03),
    'tube':   dict(prof=((0, .19), (.05, .19), (.07, .12), (.86, .12), (1, .18)), wall=.02, base=.07, view=.15, smooth=.01,
                   round_=.02),
}
_VESSELS = {}


class Vessel:
    """the shape of a container `h` px tall, in its own frame: base centre at (0, 0), up is -y. outer and inner are
    polygons (N x 2); cap is the inner area (what it holds); mouth and rim are the half widths of its opening"""

    def __init__(self, kind, h, n=96):
        sh = SHAPES[kind]
        self.kind, self.h, self.sh = kind, float(h), sh
        self.view, self.opaque = sh['view'], sh.get('opaque', False)
        hs = np.linspace(0.0, 1.0, n)
        P = np.array(sh['prof'], float)
        w = _smooth_rows(np.interp(hs, P[:, 0], P[:, 1]), sh.get('smooth', 0) * (n - 1))
        rc = sh['round_']
        wo = w - np.where(hs < rc, rc - np.sqrt(np.maximum(0, rc * rc - (rc - hs) ** 2)), 0.0)
        self.w_out = (hs, w)                                    # the unrounded profile, for the inside and highlights
        b, wall = sh['base'], sh['wall']
        hi = np.linspace(b, 1.0, n)
        wi = np.interp(hi, hs, w)
        slope = np.gradient(wi, hi)
        wi = wi - wall * np.sqrt(1 + slope ** 2)
        if 'lip' in sh:                                         # a bead round the mouth does not widen the inside
            wl = float(np.interp(sh['lip'], hi, wi))
            wi = np.where(hi > sh['lip'], wl, wi)
        ri = rc * 1.25
        wi = wi - np.where(hi - b < ri, ri - np.sqrt(np.maximum(0, ri * ri - (ri - (hi - b)) ** 2)), 0.0)
        wi = np.maximum(wi, 0.25 * np.interp(hi, hs, w))
        self.w_in = (hi, wi)
        H = self.h
        self.outer = np.concatenate([np.stack([wo * H, -hs * H], 1), np.stack([-wo[::-1] * H, -hs[::-1] * H], 1)])
        self.inner = np.concatenate([np.stack([wi * H, -hi * H], 1), np.stack([-wi[::-1] * H, -hi[::-1] * H], 1)])
        self.cap = _area(self.inner)
        self.mouth = float(wi[-1] * H)
        self.rim = float(w[-1] * H)
        self.base = b * H
        self.wall = wall * H
        ys = np.linspace(-H, -b * H, 160)                       # upright: volume under each level line, for speed
        self._lv = ys
        self._vol = np.array([_area(_cut(self.inner, np.array([0.0, 1.0]), y)) for y in ys])

    def half(self, u, inside=False):
        """the half width at height u (0 base .. 1 rim, in vessel heights), outside or inside, in px"""
        hs, w = self.w_in if inside else self.w_out
        return float(np.interp(u, hs, w)) * self.h

    def level_y(self, V):
        """upright: the y (vessel frame, negative) of the surface when it holds area V"""
        return float(np.interp(V, self._vol[::-1], self._lv[::-1]))

    def outer_path(self, ctx):
        """add the outline of the vessel (its own frame) to the path"""
        _poly(ctx, self.outer)

    def inner_path(self, ctx):
        """add the inside of the vessel (its own frame) to the path"""
        _poly(ctx, self.inner)

    def mouth_path(self, ctx, grow=0.0):
        """add the opening (an ellipse at the rim, in the vessel's frame) to the path, counter-clockwise"""
        rx = self.mouth + grow
        ctx.save(); ctx.translate(0, -self.h); ctx.scale(max(rx, 1e-3), max(rx * self.view, 1e-3))
        ctx.new_sub_path(); ctx.arc_negative(0, 0, 1, 0, -C.TAU); ctx.close_path(); ctx.restore()


def vessel(kind, h):
    """the Vessel of that kind and height (made once, then kept)"""
    key = (kind, round(float(h), 3))
    if key not in _VESSELS:
        _VESSELS[key] = Vessel(kind, h)
    return _VESSELS[key]


def _const(v):
    return (lambda t: v) if not callable(v) else v


# ---------- slosh ----------
class Slosh:
    """the tilt of a liquid's surface in a moving vessel, as a damped swing: the surface leans against the vessel's
    acceleration (effective gravity), lags a quick turn of the vessel, swings back past level and settles. A pure
    function of t: stepped at DT from t0, kept in a table. pose(t) -> (x, y, angle) of the vessel's base centre."""

    def __init__(self, pose, width, depth, mid=0.4, damp=0.09, drag=0.35, t0=0.0, f=None):
        self.pose, self.mid, self.t0 = pose, mid, t0
        w = max(width, 1.0)
        om2 = math.pi * G / w * math.tanh(math.pi * max(depth, 1.0) / w)
        self.om = C.TAU * f if f else math.sqrt(om2)
        self.damp, self.drag = damp, drag
        p0 = self._eq(t0)
        self.phi, self.dphi, self.push = [p0[0]], [0.0], [p0[0]]
        self.lag = 0.9 / self.om                             # a hand never changes its push in an instant

    def _pt(self, t):
        x, y, a = self.pose(t)
        return x + math.sin(a) * self.mid, y - math.cos(a) * self.mid, a

    def _eq(self, t):
        h = DT
        (x0, y0, a0), (x1, y1, a1), (x2, y2, a2) = self._pt(t - h), self._pt(t), self._pt(t + h)
        ax, ay = (x2 - 2 * x1 + x0) / (h * h), (y2 - 2 * y1 + y0) / (h * h)
        eq = 0.6 * math.atan2(ax, max(G * 0.3, G + ay))         # the slosh mode takes most, not all, of the push
        return max(-0.7, min(0.7, eq)), (a2 - a0) / (2 * h)

    def _grow(self, i):
        ph, dp = self.phi, self.dphi
        while len(ph) <= i:
            t = self.t0 + (len(ph) - 1) * DT
            eq, da = self._eq(t)
            pu = self.push
            pu.append(pu[-1] + (eq - pu[-1]) * min(1.0, DT / self.lag))
            eq = pu[-1]
            acc = -self.om ** 2 * (ph[-1] - eq) - 2 * self.damp * self.om * (dp[-1] - self.drag * da)
            over = max(0.0, abs(ph[-1]) - 0.6 * SLOSH_MAX) / SLOSH_MAX     # a wave too big breaks: it loses its push
            acc -= 2 * self.om * 6.0 * over * dp[-1]
            v = dp[-1] + acc * DT
            dp.append(v)
            ph.append(ph[-1] + v * DT)

    def at(self, t):
        """(angle of the surface in the world, its speed, the angle it would rest at now) at second t"""
        if t <= self.t0:
            return self.phi[0], 0.0, self.phi[0]
        u = (t - self.t0) / DT
        i = int(u)
        self._grow(i + 1)
        k = u - i
        eq = self._eq(t)[0]
        return (self.phi[i] + (self.phi[i + 1] - self.phi[i]) * k, self.dphi[i] + (self.dphi[i + 1] - self.dphi[i]) * k, eq)


# ---------- a fill: liquid in a vessel ----------
class Fill:
    """liquid in a vessel. kind: glass, tall, mug, bottle, jar, flask; h its height in px; vol the share of what it
    holds (0..1, or a function of t); col a liquid name; pose (x, y, angle) of the base centre or a function of t
    (then the surface sloshes: slosh scales it, 0 for none). The level comes from the vessel's own profile (a narrow
    neck rises faster), the surface stays level with the world when the vessel tilts, a meniscus climbs the walls.
    body colours an opaque vessel (the mug); label puts a blank band round a bottle or a jar; foam is a head (px, or
    a function of t) on top; glass tints the glass (a colour name: a green bottle reads on a pale sky). Draw it with
    draw(), or back() / liquid() / front() with your own things between."""

    def __init__(self, kind='glass', h=300, vol=0.5, col='water', pose=(960.0, 900.0, 0.0), slosh=1.0, t0=0.0,
                 meniscus=1.0, body='light', label=None, foam=0.0, seed=1, tag=None, glass=None):
        self.V = vessel(kind, h)
        self.glass = glass          # a colour name for tinted glass (a green bottle); None: clear
        self.kind, self.h, self.col, self.seed = kind, float(h), col, seed
        self.props = kind_ = _kind(col)
        self.vol = _const(vol)
        self.pose = pose if callable(pose) else (lambda t, p=tuple(pose): (p[0], p[1], p[2] if len(p) > 2 else 0.0))
        self.moving = callable(pose)
        self.body, self.label, self.tag = body, label, tag
        self.meniscus = meniscus
        self.foam = _const(foam if foam is not None else 0.0)
        self.kicks = []             # (t0, x in the world, amplitude px): ripples that run out over the surface
        self.stir = None            # a function of t -> [(x, amplitude)]: a stream landing keeps the surface busy
        self._slosh = None
        if self.moving and slosh:
            d0 = max(0.05, self.vol(t0)) * (self.V.h - self.V.base)
            self._slosh = Slosh(self.pose, 2 * self.V.half(0.5, True), d0, mid=self.V.base + d0 / 2, t0=t0,
                                damp=0.15 + 0.05 * math.log(kind_['visc'] + 1))
        self.slosh_k = slosh
        self.flowing = False        # True while a Pour keeps its volume: then it may stand over the lip (it is leaving)

    # ----- where things are -----
    def at(self, t):
        """(x, y, angle) of the base centre at second t"""
        return self.pose(t)

    def frame(self, t):
        """(rotation matrix, (x, y)): the vessel's own frame in the world at t"""
        x, y, a = self.at(t)
        return _rot(a), np.array([x, y])

    def world(self, P, t):
        """points of the vessel's own frame (N x 2) in the world at t"""
        R, o = self.frame(t)
        return np.asarray(P, float) @ R.T + o

    def interior(self, t):
        """the inside of the vessel in the world at t (N x 2)"""
        return self.world(self.V.inner, t)

    def lip(self, t, outer=False):
        """the lower corner of the opening in the world at t: where liquid leaves first when it tilts"""
        m = self.V.rim if outer else self.V.mouth
        P = self.world([(-m, -self.V.h), (m, -self.V.h)], t)
        return P[int(np.argmax(P[:, 1]))]

    def vol_at(self, t):
        """the liquid's area (px2 of the side view) at t"""
        return C.clamp(self.vol(t), 0.0, 1.0) * self.V.cap

    def angle(self, t):
        """(the surface's angle in the world, its speed, its rest angle) at t"""
        if self._slosh is None:
            return 0.0, 0.0, 0.0
        p, dp, eq = self._slosh.at(t)
        k = self.slosh_k
        m = SLOSH_MAX                                         # a big push makes a wave, not a surface on end
        return m * math.tanh(p * k / m), dp * k / math.cosh(p * k / m) ** 2, m * math.tanh(eq * k / m)

    def kick(self, t0, x, amp=None):
        """a disturbance at second t0 and world x (something landed): ripples run out over the surface"""
        self.kicks.append((t0, x, self.h * 0.03 if amp is None else amp))
        return self

    # ----- the surface -----
    def surface(self, t, n=56):
        """the liquid at t, as a dict: curve (n x 2 world points, left to right), A and B (the chord's ends), nrm
        (the normal pointing into the liquid), L, vol (area shown), cap (what it holds at this tilt), lens (the
        surface seen from above: top and bottom curves), y (the surface at the middle), or None when it is empty"""
        V = self.vol_at(t)
        if V <= 0.5:
            return None
        Pw = self.interior(t)
        phi, dphi, eq = self.angle(t)
        nrm = np.array([-math.sin(phi), math.cos(phi)])
        u = np.array([math.cos(phi), math.sin(phi)])
        lip = self.lip(t)
        Lcap = float(lip @ nrm)
        cap = _area(_cut(Pw, nrm, Lcap))
        Vs = V if self.flowing else min(V, cap)
        if Vs <= 0.5:
            return None
        L = level(Pw, nrm, Vs)
        d = Pw @ nrm - L                                       # where the line crosses the walls
        Q = np.roll(Pw, -1, axis=0); dq = np.roll(d, -1)
        cr = (d >= 0) != (dq >= 0)
        if not cr.any():
            return None
        k = d[cr] / (d[cr] - dq[cr])
        X = Pw[cr] + k[:, None] * (Q[cr] - Pw[cr])
        s = X @ u
        A, B = X[int(np.argmin(s))], X[int(np.argmax(s))]
        Wc = float(np.hypot(*(B - A)))
        ss = np.linspace(0.0, 1.0, n)
        disp = np.zeros(n)
        if self.meniscus and Wc > 4:                           # the meniscus: the surface climbs each wall a little
            m = self.meniscus * max(1.2, 0.011 * self.h)
            lam = 1.7 * m
            disp += m * (np.exp(-ss * Wc / lam) + np.exp(-(1 - ss) * Wc / lam)) - 2 * m * lam / Wc
        if self._slosh is not None:                            # a swing bends the line into the slosh mode's cosine
            dyn = phi - eq
            disp += 0.75 * (Wc / 2) * math.tan(max(-0.6, min(0.6, dyn))) * (np.cos(math.pi * ss) - (1 - 2 * ss))
        xs = (A + np.outer(ss, B - A)) @ np.array([1.0, 0.0])
        for t0, x0, amp in self.kicks:                         # ripples out of a kick, back and forth between walls
            age = t - t0
            if 0 <= age < 2.5:
                ring = (np.abs(xs - x0) - 260 * age) / max(8.0, 0.08 * Wc)
                disp += amp * math.exp(-age * 2.2) * np.cos(ring * 2.1) * np.exp(-0.5 * (ring / 2.2) ** 2)
                disp += 0.5 * amp * math.exp(-age * 1.6) * math.sin(age * 15) * np.cos(C.TAU * ss)
        if self.stir is not None:
            for x0, amp in self.stir(t):
                dd = np.abs(xs - x0)
                disp += amp * (-0.8 * np.exp(-(dd / (0.06 * Wc + 6)) ** 2) +
                               0.5 * np.cos(dd / 7.0 - t * 22) * np.exp(-dd / (0.2 * Wc + 10)))
        curve = A + np.outer(ss, B - A) - np.outer(disp, nrm)
        ry = self.V.view * (Wc / 2) * np.sqrt(np.maximum(0.0, 1 - (2 * ss - 1) ** 2))
        lens = (curve - np.outer(ry, nrm), curve + np.outer(ry, nrm))
        mid = curve[n // 2]
        return dict(curve=curve, A=A, B=B, nrm=nrm, u=u, L=L, vol=Vs, cap=cap, lens=lens, y=float(mid[1]),
                    x=float(mid[0]), width=Wc, angle=phi, spill=max(0.0, V - cap))

    def surface_cap(self, t):
        """the most it holds at t, as it stands or tilts (an upright vessel: all of it), in px2"""
        x, y, a = self.at(t)
        if abs(a) < 1e-6:
            return self.V.cap
        nrm = np.array([0.0, 1.0])
        return _area(_cut(self.interior(t), nrm, float(self.lip(t)[1])))

    def surface_y(self, t, x, S_=None):
        """the world y of the liquid's surface above world x at t (None where there is none)"""
        S_ = S_ or self.surface(t)
        if S_ is None:
            return None
        c = S_['curve']
        if x < c[0, 0] or x > c[-1, 0]:
            return None
        return float(np.interp(x, c[:, 0], c[:, 1]))

    # ----- drawing -----
    def _colors(self):
        s = _S()
        c = tone(self.col)
        cl = self.props['clear']
        body = C.alpha(c, 1 - 0.55 * cl)
        top = C.alpha(C.mixc(c, s.paper, 0.32 if _lum(c) < 0.6 else 0.5), 1 - 0.45 * cl)
        return c, body, top

    def _clip_inside(self, ctx, t, opening=True):
        """clip to the inside of the vessel (and its opening) in the world"""
        x, y, a = self.at(t)
        ctx.save()
        ctx.translate(x, y); ctx.rotate(a)
        ctx.new_path()
        if self.V.opaque:
            self.V.mouth_path(ctx)
        else:
            _poly(ctx, self.V.inner[::-1])                      # counter-clockwise, as the opening
            if opening:
                self.V.mouth_path(ctx)
        ctx.restore()
        ctx.save()
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
        ctx.clip()

    @contextmanager
    def inside(self, ctx, t, S_=None):
        """draw in the liquid only: `with glass.inside(ctx, t): ...` (bubbles, a sinking thing, a stream's plume)"""
        S_ = S_ or self.surface(t)
        if S_ is None:
            yield None
            return
        self._clip_inside(ctx, t)
        ctx.new_path(); self._body_path(ctx, S_); ctx.clip()
        try:
            yield S_
        finally:
            ctx.restore()

    def _body_path(self, ctx, S_):
        c, nrm, u = S_['curve'], S_['nrm'], S_['u']
        A, B = c[0], c[-1]
        _poly(ctx, np.concatenate([c, [B + u * BIG, B + u * BIG + nrm * BIG, A - u * BIG + nrm * BIG, A - u * BIG]]))

    def back(self, ctx, t):
        """the vessel behind its liquid: the glass's far side and rim (a mug: its handle, body and dark inside)"""
        s = _S()
        x, y, a = self.at(t)
        V = self.V
        with C.at(ctx, x, y, rot=a):
            if V.opaque:
                self._mug_back(ctx)
            else:
                g = tone(self.glass or 'glass')
                ctx.new_path(); _poly(ctx, V.inner[::-1]); V.mouth_path(ctx)
                ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
                C.fill(ctx, C.alpha(g, 0.4 if self.glass else 0.16))
                ry = V.rim * V.view
                ctx.save(); ctx.translate(0, -V.h); ctx.scale(1, V.view)
                ctx.new_path(); ctx.arc(0, 0, (V.rim + V.mouth) / 2, math.pi, C.TAU); ctx.restore()
                C.stroke(ctx, C.alpha(C.mixc(g, s.ink, 0.25), 0.55), max(1.2, V.wall * 0.9))
                if V.base > 3:                                  # the floor of the glass, seen from above
                    wb = V.half(V.base / V.h, True)
                    ctx.save(); ctx.translate(0, -V.base); ctx.scale(1, V.view)
                    ctx.new_path(); ctx.arc(0, 0, wb, 0, C.TAU); ctx.restore()
                    C.stroke(ctx, C.alpha(g, 0.35), max(1.0, V.h * 0.006))
        if self.tag is not False:                               # the box turns with the vessel
            x_, y_, a_ = self.at(t)
            with C.at(ctx, x_, y_, rot=a_):
                C.log_box(ctx, -V.rim * 1.3, -V.h * 1.02, V.rim * 2.6, V.h * 1.02, self.tag or self.kind)

    def _mug_back(self, ctx):
        s = _S()
        V = self.V
        body = tone(self.body)
        hx, hy, hr = V.rim + V.h * 0.05, -V.h * 0.5, V.h * 0.22
        ctx.new_path(); ctx.arc(hx, hy, hr, -math.pi * 0.55, math.pi * 0.55)
        C.stroke(ctx, body, V.h * 0.09)
        if s.outline:
            look.ink(ctx, lambda: (ctx.new_sub_path(), ctx.arc(hx, hy, hr + V.h * 0.045, -math.pi * 0.6, math.pi * 0.6),
                                   ctx.new_sub_path(), ctx.arc(hx, hy, hr - V.h * 0.045, -math.pi * 0.5, math.pi * 0.5)))
        look.block(ctx, lambda: _poly(ctx, V.outer), body, shadow=True)
        with C.clip(ctx, lambda: _poly(ctx, V.outer)):
            C.rect(ctx, V.rim * 0.45, -V.h * 1.1, V.rim, V.h * 1.2, C.alpha(s.ink, 0.1))
        ctx.new_path(); V.mouth_path(ctx)
        C.fill(ctx, C.mixc(body, s.ink, 0.38))

    def liquid(self, ctx, t, S_=None):
        """the liquid itself, clipped to the inside: its body, the lit surface seen from above, a foam head"""
        S_ = S_ or self.surface(t)
        if S_ is None:
            return S_
        s = _S()
        c, body, top = self._colors()
        self._clip_inside(ctx, t)
        look.block(ctx, lambda: self._body_path(ctx, S_), body, shadow=False, outline=False)
        if not self.V.opaque:                                   # a little darker toward the bottom: depth, not a gradient show
            y0, y1 = S_['y'], self.at(t)[1]
            g = cairo.LinearGradient(0, y0, 0, y1 + 1)
            dk = C.mixc(c, s.ink, 0.5)
            g.add_color_stop_rgba(0, dk[0], dk[1], dk[2], 0.0)
            g.add_color_stop_rgba(1, dk[0], dk[1], dk[2], 0.22 * body[3])
            ctx.new_path(); self._body_path(ctx, S_); ctx.set_source(g); ctx.fill()
        top_, bot = S_['lens']
        lens = np.concatenate([top_, bot[::-1]])
        look.block(ctx, lambda: _poly(ctx, lens), top, shadow=False, outline=False)
        ctx.new_path(); ctx.move_to(*bot[2])
        for p in bot[3:-2]:
            ctx.line_to(*p)
        C.stroke(ctx, C.alpha(s.paper, 0.45), max(1.0, self.h * 0.006))
        f = self.foam(t) if self.props['foam'] or self.foam(t) else 0.0
        if f > 0.5:
            self._foam(ctx, t, S_, f)
        if s.outline:
            look.ink(ctx, lambda: _poly(ctx, lens), lw=s.outline * 0.6)
        ctx.restore()
        return S_

    def _foam(self, ctx, t, S_, f):
        """a head of foam f px deep on the surface: a band with a bubbly top"""
        s = _S()
        c = tone(self.col)
        fc = C.mixc(s.paper, c, 0.12)
        nrm = S_['nrm']
        top_, bot = S_['lens']
        rn = C.rnd(self.seed * 31 + 5)
        n = len(top_)
        up = top_ - np.outer(np.full(n, f), nrm)
        pts = np.concatenate([up, bot[::-1]])
        look.block(ctx, lambda: _poly(ctx, pts), fc, shadow=False, outline=False)
        ctx.new_path()
        for i in range(0, n, 3):                                # the bubbly top edge
            r = f * rn.uniform(0.25, 0.45)
            p = up[i] + nrm * r * 0.4
            ctx.new_sub_path(); ctx.arc(float(p[0]), float(p[1]) + 0.3 * math.sin(t * 3 + i), r, 0, C.TAU)
        C.fill(ctx, fc)
        for i in range(4, n - 4, 5):                            # a few bubbles in it
            p = up[i] * 0.5 + bot[i] * 0.5
            ctx.new_path(); ctx.arc(float(p[0]) + rn.uniform(-4, 4), float(p[1]) + rn.uniform(-f * 0.2, f * 0.2), rn.uniform(1.5, 3.5), 0, C.TAU)
            C.stroke(ctx, C.alpha(C.mixc(fc, s.ink, 0.25), 0.4), 1.2)

    def front(self, ctx, t):
        """the vessel in front of its liquid: the glass walls and base, highlights, the rim's near half, a label"""
        s = _S()
        x, y, a = self.at(t)
        V = self.V
        with C.at(ctx, x, y, rot=a):
            if V.opaque:
                body = tone(self.body)
                ctx.save(); ctx.translate(0, -V.h); ctx.scale(1, V.view)
                ctx.new_path(); ctx.arc(0, 0, (V.rim + V.mouth) / 2, 0, C.TAU); ctx.restore()
                C.stroke(ctx, C.mixc(body, s.paper, 0.35), max(1.5, V.rim - V.mouth))
                if s.outline:
                    look.ink(ctx, lambda: V.mouth_path(ctx))
                return
            g = tone(self.glass or 'glass')
            if self.glass:                                      # tinted: the near wall colours what is behind it
                ctx.new_path(); _poly(ctx, V.inner)
                C.fill(ctx, C.alpha(g, 0.3))
            wallc = C.alpha(C.mixc(g, s.paper, 0.25), 0.75 if self.glass else 0.5)
            look.block(ctx, lambda: (_poly(ctx, V.outer), _poly(ctx, V.inner[::-1])), wallc, shadow=False, outline=False)
            hs, w = V.w_out
            for f0, f1, u0, u1, al in ((0.15, 0.3, 0.12, 0.86, 0.42), (0.14, 0.2, 0.56, 0.84, 0.28)):
                m = (hs > u0) & (hs < u1)
                if m.sum() < 2:
                    continue
                sgn = -1 if al > 0.4 else 1
                L_ = np.stack([sgn * w[m] * (1 - f0) * V.h, -hs[m] * V.h], 1)
                R_ = np.stack([sgn * w[m] * (1 - f1) * V.h, -hs[m] * V.h], 1)
                ctx.new_path(); _poly(ctx, np.concatenate([L_, R_[::-1]]))
                C.fill(ctx, C.alpha(s.paper, al))
            if self.label:
                self._label(ctx)
            ctx.save(); ctx.translate(0, -V.h); ctx.scale(1, V.view)
            ctx.new_path(); ctx.arc(0, 0, (V.rim + V.mouth) / 2, 0, math.pi); ctx.restore()
            C.stroke(ctx, C.alpha(C.mixc(g, s.paper, 0.5), 0.85), max(1.2, V.wall * 0.9))
            edge = C.mixc(g, s.ink, 0.55) if _lum(s.bg) > 0.45 else C.mixc(g, s.paper, 0.3)
            ctx.new_path(); _poly(ctx, V.outer)
            C.stroke(ctx, C.alpha(edge, 0.5), max(1.2, V.h * 0.006))
            if s.outline:
                look.ink(ctx, lambda: _poly(ctx, V.outer))

    def _label(self, ctx):
        """a blank paper band round the body of a bottle or a jar"""
        s = _S()
        V = self.V
        u0, u1 = (0.16, 0.44) if self.kind == 'bottle' else (0.22, 0.62)
        hs = np.linspace(u0, u1, 24)
        w = np.array([V.half(u) for u in hs]) + 0.6
        P = np.concatenate([np.stack([w, -hs * V.h], 1), np.stack([-w[::-1], -hs[::-1] * V.h], 1)])
        look.block(ctx, lambda: _poly(ctx, P), tone(self.label), shadow=False)
        ctx.save(); ctx.translate(0, -u0 * V.h); ctx.scale(1, V.view * 0.5)
        ctx.new_path(); ctx.arc(0, 0, w[0], 0, math.pi); ctx.restore()
        C.stroke(ctx, C.alpha(s.ink, 0.12), max(1.0, V.h * 0.005))

    def draw(self, ctx, t, between=None):
        """the whole vessel at t: back, liquid, front; between(ctx, t, S) draws inside the liquid (bubbles, a thing)"""
        S_ = self.surface(t)
        self.back(ctx, t)
        self.liquid(ctx, t, S_)
        if between is not None and S_ is not None:
            with self.inside(ctx, t, S_):
                between(ctx, t, S_)
        self.front(ctx, t)
        return S_

    # ----- what lands in it stays in it -----
    def opening(self, t):
        """where a splash in this vessel may show at t, in the world (N x 2): its inside and the column straight up
        out of its mouth (an opaque mug: only the mouth and the column)"""
        V = self.V
        H = V.h
        if V.opaque:
            a = np.linspace(0.0, math.pi, 25)
            near = np.stack([V.mouth * np.cos(a), -H + V.mouth * V.view * np.sin(a)], 1)
            P = np.concatenate([near, [(-V.mouth, -H - BIG), (V.mouth, -H - BIG)]])
        else:
            n = len(V.inner) // 2
            P = np.concatenate([V.inner[:n], [(V.inner[n - 1][0], -H - BIG), (V.inner[n][0], -H - BIG)], V.inner[n:]])
        return self.world(P, t)

    @contextmanager
    def over(self, ctx, t):
        """draw clipped to the vessel's inside and the air over its mouth: `with glass.over(ctx, t): ...`"""
        ctx.save()
        ctx.new_path(); _poly(ctx, self.opening(t)); ctx.clip()
        try:
            yield
        finally:
            ctx.restore()

    @contextmanager
    def on_top(self, ctx, t, S_=None):
        """draw clipped to the liquid's surface as seen from above (rings, a floating slice): `with glass.on_top(ctx, t):`"""
        S_ = S_ or self.surface(t)
        if S_ is None:
            yield None
            return
        top_, bot = S_['lens']
        self._clip_inside(ctx, t)
        ctx.new_path(); _poly(ctx, np.concatenate([top_, bot[::-1]])); ctx.clip()
        try:
            yield S_
        finally:
            ctx.restore()

    def room(self, t, x=None, S_=None):
        """(the surface's world y under x, the half width the surface leaves round x, the half width of the mouth) at
        t: how big a splash fits here"""
        S_ = S_ or self.surface(t)
        if S_ is None:
            return None
        x = S_['x'] if x is None else x
        y = self.surface_y(t, x, S_)
        y = S_['y'] if y is None else y
        hw = S_['width'] / 2 - abs(x - S_['x'])
        return y, max(0.0, hw), max(0.0, self.V.mouth - abs(x - S_['x']))

    def rings(self, ctx, t, t0, x=None, r=None, n=3, dur=1.4, col=None, a=0.75, gap=0.18, S_=None):
        """ripples on this surface from where something touched it (world x, its middle by default) at t0: rings()
        drawn on the surface only, so they run out to the walls and stop there (r: at most, and by default, the walls)"""
        S_ = S_ or self.surface(t)
        rm = self.room(t, x, S_)
        if rm is None:
            return
        y, hw, _ = rm
        x = S_['x'] if x is None else x
        col = C.mixc(tone(self.col), _S().paper, 0.45) if col is None else col
        with self.on_top(ctx, t, S_):
            rings(ctx, t, t0, x, y, hw * 0.95 if r is None else min(r, hw * 0.95), col=col, n=n, dur=dur, flat=self.V.view, a=a, gap=gap)

    def splash(self, ctx, t, t0, x=None, size=None, col=None, seed=1, drops=12, jet=True, ring=True, k=1.0, S_=None):
        """something lands in this vessel's liquid at world x (its middle by default) at t0: splash() kept inside the
        vessel. The crown fits the surface (size is at most what fits), the drops fall back through the mouth, the rings
        run over the surface and stop at the walls. Draw it between liquid() and front(), so the glass is over it"""
        S_ = S_ or self.surface(t)
        rm = self.room(t, x, S_)
        if rm is None:
            return
        y, hw, mw = rm
        x = S_['x'] if x is None else x
        col = self.col if col is None else col
        fit = 0.9 * hw / 0.76                                   # the crown's widest rim is 0.76 of its size
        sz = min(size if size is not None else fit, fit / max(k, 1e-6)) if hw > 0 else 0.0
        if sz <= 0:
            return
        if ring:
            self.rings(ctx, t, t0, x, n=3, dur=1.5, S_=S_, col=C.mixc(tone(col), _S().paper, 0.45),
                       r=sz * k * 1.7)
        with self.over(ctx, t):
            splash(ctx, t, t0, x, y, sz, col=col, seed=seed, flat=self.V.view, drops=drops, jet=jet, ring=False, k=k,
                   reach=0.85 * min(hw, mw))


def tip(kind, h, x, y, t0, dur=0.55, side=1, settle=0.35):
    """a pose function for a vessel standing on (x, y) that is knocked over at t0: it turns on the edge of its foot,
    falls on its side (a tapered glass lies with its wall flat on the table), bounces once and rests"""
    V = vessel(kind, h)
    hs, w = V.w_out
    w0, w1 = float(w[0]) * V.h, float(w[-1]) * V.h
    lean = math.atan2(w1 - w0, V.h)                          # the wall's slope off the vertical
    end = side * (math.pi / 2 - lean)
    px = x + side * w0

    def pose(t):
        u = (t - t0) / dur
        if u <= 0:
            return x, y, 0.0
        if u < 1:
            th = end * u * u * (1.6 - 0.6 * u)                # it leans slowly, then falls fast
        else:
            d = t - t0 - dur
            th = end * (1 - 0.06 * math.exp(-d / (settle * 0.4)) * abs(math.sin(math.pi * C.clamp(d / settle))))
        c, s_ = math.cos(th), math.sin(th)
        ox, oy = x - px, 0.0                                  # the base centre turns round the foot's edge
        return px + ox * c - oy * s_, y + ox * s_ + oy * c, th
    return pose


class Pour:
    """liquid that leaves one vessel over its lip and falls into another (or onto the floor y). The flow comes from
    how far the source's surface stands over its lip as it tilts (a weir: the more it leans, the more it pours; a
    bottle's neck limits it and makes it glug), so animate the source's pose and the pour follows. Every drop is
    followed from the lip on its arc under gravity; what lands in `dst` raises its level by exactly that much, what
    misses or runs over lands on `floor` (see spilled, spill_x). Stepped at DT from t0 to t1 once, when made."""

    def __init__(self, src, dst=None, t0=0.0, t1=None, floor=None, seed=1, glug=None, cd=0.62, reach=None):
        self.src, self.dst, self.t0 = src, dst, t0
        self.t1 = t0 + 8.0 if t1 is None else t1
        self.floor, self.seed, self.cd = floor, seed, cd
        self.glug = (0.18 if src.kind == 'bottle' else 0.0) if glug is None else glug
        src.flowing = True                                   # its level is the pour's to keep, over the lip or not
        self.reach = reach if reach is not None else C.H + 400
        self._run()
        src.vol = self._vol_fn(self.VS, src.V.cap, src.vol)
        if dst is not None:
            dst.vol = self._vol_fn(self.VD, dst.V.cap, dst.vol)
            dst.stir = self._stir
            if dst.props['foam']:
                dst.foam = lambda t: float(np.interp(t, self.T, self.FO))

    def _vol_fn(self, arr, cap, before):
        T = self.T
        return lambda t: before(t) if t < T[0] else float(np.interp(t, T, arr)) / cap

    def _outflow(self, t, Vs, L0):
        """(area a second over the lip, where it leaves, its velocity, the level) at t"""
        src = self.src
        Pw = src.interior(t)
        nrm = np.array([0.0, 1.0])
        L = level(Pw, nrm, Vs, lo=None if L0 is None else L0 - 12, hi=None if L0 is None else L0 + 12)
        lip = src.lip(t)
        head = float(lip[1] - L)
        if head <= 0:
            return 0.0, None, None, L
        x, y, a = src.at(t)
        m2 = 2 * src.V.mouth
        q = (2 / 3) * self.cd * math.sqrt(2 * G) * head ** 1.5       # over a weir: the more it leans, the more
        qn = 0.5 * m2 ** 1.5 * math.sqrt(G)                         # a narrow mouth lets air in as it pours: a limit
        q = min(q, qn)
        th = max(2.0, min(0.67 * head, 0.6 * m2))                  # how thick the sheet leaving the lip is
        sp = min(q / th, 0.8 * math.sqrt(2 * G * head)) + 30.0
        if self.glug:                                              # a bottle glugs: the stream swells and thins
            k = C.clamp(head / (0.5 * src.V.mouth + 1))
            q *= 1 + self.glug * k * math.sin(C.TAU * 5.2 * (t - self.t0))
        out = src.lip(t, outer=True)
        ax = np.array([math.sin(a), -math.cos(a)])            # the vessel's axis, toward its mouth
        side = 1.0 if out[0] >= x else -1.0
        wide = C.clamp((src.V.mouth / src.V.h - 0.12) / 0.2)    # a wide mouth spills sideways over its lip,
        d = ax + np.array([0.7 * side * wide, 0.0])           # a neck sends it along itself
        d /= np.hypot(*d)
        if d[1] < -0.25:                                     # liquid runs over a lip; it is not thrown upward
            d = np.array([side * math.sqrt(1 - 0.0625), -0.25])
        o0, o1 = src.lip(t - DT, outer=True), src.lip(t + DT, outer=True)
        vel = d * sp + 0.3 * (o1 - o0) / (2 * DT)           # it keeps a little of the lip's own swing
        return max(0.0, q), out, vel, L

    def _dst_line(self, t, Vd):
        """the landing line of dst at t: (x0, x1, y of the surface, y of the rim, rim x0, x1)"""
        d = self.dst
        x, y, a = d.at(t)
        self._dx = x
        Vv = d.V
        if abs(a) < 1e-6:
            ly = Vv.level_y(Vd) if Vd > 0.5 else -Vv.base
            u = -ly / Vv.h
            wi = Vv.half(u, True)
            return x - wi, x + wi, y + ly, y - Vv.h, x - Vv.rim, x + Vv.rim
        Pw = d.interior(t)
        L = level(Pw, np.array([0.0, 1.0]), max(Vd, 0.5))
        return x - Vv.mouth, x + Vv.mouth, L, y - Vv.h * math.cos(a), x - Vv.rim, x + Vv.rim

    def _run(self):
        h = DT
        g = np.array([0.0, G])
        n_emit = int(math.ceil((self.t1 - self.t0) / h)) + 1
        n_tot = n_emit + int(2.5 / h)
        T = self.t0 + h * np.arange(n_tot + 1)
        VS, VD, SP, FO, OV = (np.zeros(n_tot + 1) for _ in range(5))
        p0, v0 = np.zeros((n_emit, 2)), np.zeros((n_emit, 2))
        dv, LV = np.zeros(n_emit), np.full(n_emit, np.nan)
        land_t = np.full(n_emit, np.inf)
        land_p = np.zeros((n_emit, 2))
        where = np.zeros(n_emit, int)                        # 1 in dst, 2 on the floor, 3 on dst's rim, 4 gone
        flying = np.zeros(n_emit, bool)
        in_t = np.full(n_emit, np.inf)                       # when it fell in through dst's mouth (then it stays in)
        Vs = self.src.vol_at(self.t0)
        Vd = self.dst.vol_at(self.t0) if self.dst is not None else 0.0
        spilled, foam, L0 = 0.0, 0.0, None
        foam_k = self.dst.props['foam'] if self.dst is not None else 0.0
        for i in range(n_tot):
            t = T[i]
            VS[i], VD[i], SP[i], FO[i] = Vs, Vd, spilled, foam
            if i < n_emit and Vs > 0.5:
                q, out, vel, L0 = self._outflow(t, Vs, L0)
                LV[i] = L0
                if q > 0:
                    d_ = min(q * h, Vs)
                    Vs -= d_
                    p0[i], v0[i], dv[i], flying[i] = out, vel, d_, True
            idx = np.nonzero(flying)[0]
            landed = 0.0
            if len(idx):
                ta = t - T[idx]
                tb = ta + h
                Pa = p0[idx] + v0[idx] * ta[:, None] + 0.5 * g * (ta ** 2)[:, None]
                Pb = p0[idx] + v0[idx] * tb[:, None] + 0.5 * g * (tb ** 2)[:, None]
                done = np.zeros(len(idx), bool)
                if self.dst is not None:
                    x0, x1, sy, ry, rx0, rx1 = self._dst_line(t + h, Vd)
                    x = self._dx
                    k = (sy - Pa[:, 1]) / np.where(Pb[:, 1] != Pa[:, 1], Pb[:, 1] - Pa[:, 1], 1.0)
                    X = Pa[:, 0] + k * (Pb[:, 0] - Pa[:, 0])
                    kr = (ry - Pa[:, 1]) / np.where(Pb[:, 1] != Pa[:, 1], Pb[:, 1] - Pa[:, 1], 1.0)
                    XR = Pa[:, 0] + kr * (Pb[:, 0] - Pa[:, 0])
                    cr = (Pa[:, 1] < ry) & (Pb[:, 1] >= ry)
                    mouth = cr & (XR >= x - self.dst.V.mouth) & (XR <= x + self.dst.V.mouth)
                    in_t[idx[mouth]] = t + kr[mouth] * h
                    inside = np.isfinite(in_t[idx])
                    hit = (Pa[:, 1] < sy) & (Pb[:, 1] >= sy) & (inside | ((X >= x0) & (X <= x1)))
                    hit |= inside & (Pb[:, 1] >= sy)                # the surface rose past it in this step: it is in
                    k = np.clip(k, 1e-6, 1.0)
                    X = np.clip(X, x0 + 1.0, x1 - 1.0)
                    rim = ~hit & ~inside & cr & (XR >= rx0) & (XR <= rx1)
                    for m_, kk, XX, YY, w_ in ((hit, k, X, sy, 1), (rim, kr, XR, ry, 3)):
                        j = idx[m_]
                        land_t[j] = t + kk[m_] * h
                        land_p[j, 0], land_p[j, 1] = XX[m_], YY
                        where[j] = w_
                        done |= m_
                    landed = float(dv[idx[hit]].sum())
                    if foam_k and hit.any():
                        sp = np.hypot(*(v0[idx[hit]] + g * tb[hit][:, None]).T)
                        foam += foam_k * float((dv[idx[hit]] * sp).sum()) * 2.2e-5
                    Vd += landed
                    spilled += float(dv[idx[rim]].sum())
                lim = self.floor if self.floor is not None else self.reach
                fl = ~done & (Pb[:, 1] >= lim)
                if fl.any():
                    j = idx[fl]
                    kk = (lim - Pa[fl, 1]) / np.maximum(1e-9, Pb[fl, 1] - Pa[fl, 1])
                    land_t[j] = t + kk * h
                    land_p[j, 0] = Pa[fl, 0] + kk * (Pb[fl, 0] - Pa[fl, 0])
                    land_p[j, 1] = lim
                    where[j] = 2 if self.floor is not None else 4
                    spilled += float(dv[j].sum())
                    done |= fl
                flying[idx[done]] = False
            if foam:
                foam *= math.exp(-h / 2.2)
            if self.dst is not None:
                ov = self.dst.surface_cap(t + h)
                if Vd > ov:
                    OV[i] = (Vd - ov) / h
                    spilled += Vd - ov
                    Vd = ov
        VS[-1], VD[-1], SP[-1], FO[-1] = Vs, Vd, spilled, foam
        self.T, self.VS, self.VD, self.SP, self.FO, self.OV = T, VS, VD, SP, FO, OV
        self.p0, self.v0, self.dv, self.land_t, self.land_p, self.where = p0, v0, dv, land_t, land_p, where
        self.te = T[:n_emit]
        self.in_t, self.LV = in_t, LV
        self.lost = float(dv[flying].sum())                    # still in the air when the sim ended
        fl = (where == 2) | (where == 3)
        self.spill_x = float((land_p[fl, 0] * dv[fl]).sum() / dv[fl].sum()) if fl.any() else None

    # ----- what it tells the film -----
    def spilled(self, t):
        """the area that has landed outside dst by t (on the floor, on the rim, or run over it)"""
        return float(np.interp(t, self.T, self.SP))

    def flow(self, t):
        """the area a second leaving the source at t (0 when it does not pour)"""
        i = int((t - self.t0) / DT)
        if i < 0 or i >= len(self.dv):
            return 0.0
        return float(self.dv[i] / DT)

    def landing(self, t, win=0.12):
        """(x, y, area a second, mean speed) of what lands in dst around t, or None"""
        m = (self.where == 1) & (self.land_t <= t) & (self.land_t > t - win)
        if not m.any():
            return None
        w = self.dv[m]
        age = self.land_t[m] - self.te[m]
        sp = np.hypot(*(self.v0[m] + np.array([0.0, G]) * age[:, None]).T)
        return (float((self.land_p[m, 0] * w).sum() / w.sum()), float(self.land_p[m, 1].mean()), float(w.sum() / win),
                float((sp * w).sum() / w.sum()))

    def _stir(self, t):
        L_ = self.landing(t, 0.15)
        if L_ is None:
            return []
        return [(L_[0], min(1.0, L_[2] / 9000.0) * max(1.5, self.dst.h * 0.012))]

    def starts(self):
        """(when the stream leaves the lip, when it first lands): the times to put a sound on"""
        on = np.nonzero(self.dv > 0)[0]
        if not len(on):
            return None, None
        hit = self.land_t[np.isfinite(self.land_t) & (self.dv > 0)]
        return float(self.te[on[0]]), (float(hit.min()) if len(hit) else None)

    # ----- drawing -----
    def _parcels(self, t):
        live = (self.te <= t) & (t < self.land_t) & (self.dv > 0)
        if t > self.T[-1]:
            live[:] = False
        return np.nonzero(live)[0]

    def stream(self, ctx, t):
        """the falling stream at t: a ribbon from the lip, thinner as it falls faster, beads where it is a thread"""
        idx = self._parcels(t)
        if not len(idx):
            return
        s = _S()
        c = tone(self.src.col)
        cl = self.src.props['clear']
        body = C.alpha(c, 1 - 0.3 * cl)
        hi = C.alpha(s.paper, 0.38)
        age = t - self.te[idx]
        P = self.p0[idx] + self.v0[idx] * age[:, None] + 0.5 * np.array([0.0, G]) * (age ** 2)[:, None]
        Vv = self.v0[idx] + np.array([0.0, G]) * age[:, None]
        sp = np.maximum(1.0, np.hypot(*Vv.T))
        ve = np.maximum(1.0, np.hypot(*self.v0[idx].T))
        w = (self.dv[idx] / DT) / ve * np.sqrt(ve / sp)
        w = np.minimum(w, 2.2 * self.src.V.mouth)
        if self.dst is not None:                              # in through the mouth: it runs down the inside wall
            ins = self.in_t[idx] <= t
            if ins.any():
                dx_, dy_, da_ = self.dst.at(t)
                u = np.clip((dy_ - P[ins, 1]) / self.dst.V.h, 0, 1)
                wi = np.array([self.dst.V.half(v, True) for v in u])
                lim = np.maximum(0.0, wi - w[ins] / 2)
                P[ins, 0] = np.clip(P[ins, 0], dx_ - lim, dx_ + lim)
        short = np.zeros(len(idx), bool)
        if self.floor is not None:                          # a fall shorter than the mouth: a gush, not a stream
            short = (self.where[idx] == 2) & (self.land_p[idx, 1] - self.p0[idx, 1] < 1.6 * self.src.V.mouth)
            if short.any():
                self._gush(ctx, t, P[short], w[short], body)
            idx, P, w = idx[~short], P[~short], w[~short]
            if not len(idx):
                return
        breaks = np.nonzero(np.diff(idx) > 1)[0] + 1
        with C.bleed():
            for seg in np.split(np.arange(len(idx)), breaks):
                Ps, ws = P[seg][::-1], w[seg][::-1]           # the oldest (lowest) first
                j_new = idx[seg[-1]]
                if t - self.te[j_new] < 1.5 * DT:            # still pouring: the stream holds on to the lip now
                    Ps = np.concatenate([Ps, [self.src.lip(t, outer=True)]])
                    ws = np.concatenate([ws, [ws[-1]]])
                j_old = idx[seg[0]]
                if np.isfinite(self.land_t[j_old]) and self.land_t[j_old] - t < 2 * DT and self.where[j_old] != 4:
                    Ps = np.concatenate([[self.land_p[j_old]], Ps])
                    ws = np.concatenate([[ws[0]], ws])
                self._ribbon(ctx, Ps, ws, body, hi, t)

    def _gush(self, ctx, t, P, w, body):
        """liquid leaving a lip that is close to the floor (a glass on its side): one tongue from the lip, as deep
        as the liquid stands over it, to where it lands"""
        lip = self.src.lip(t, outer=True)
        pts = [lip, lip + [0.0, 3.0]]
        i = int((t - self.t0) / DT)
        if 0 <= i < len(self.LV) and self.dv[i] > 0 and np.isfinite(self.LV[i]):
            pts.append([lip[0], min(lip[1] - 2.0, self.LV[i])])
            pts.append([lip[0] - 6.0, min(lip[1] - 2.0, self.LV[i])])
        r = np.maximum(1.5, np.minimum(w, 30.0) / 2)
        for k in (0.0, 0.25, 0.5, 0.75):
            a = C.TAU * k
            pts.extend(P + np.stack([r * math.cos(a), r * math.sin(a)], 1))
        m = (self.where == 2) & (self.land_t <= t) & (self.land_t > t - 0.06)
        pts.extend(self.land_p[m])
        H = _chaikin(_hull(np.asarray(pts, float)), 2)
        if len(H) >= 3:
            with C.bleed():
                look.block(ctx, lambda: _poly(ctx, H), body, shadow=False, outline=False)

    def _ribbon(self, ctx, Ps, ws, body, hi, t):
        thick = ws >= 1.6
        if thick.sum() >= 2:
            sel = np.nonzero(thick)[0]
            for run in np.split(sel, np.nonzero(np.diff(sel) > 1)[0] + 1):
                if len(run) < 2:
                    continue
                Q_, W_ = Ps[run], ws[run]
                d = np.gradient(Q_, axis=0)
                nn = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.hypot(*d.T))[:, None]
                L_, R_ = Q_ + nn * (W_ / 2)[:, None], Q_ - nn * (W_ / 2)[:, None]
                poly = np.concatenate([L_, R_[::-1]])
                cw = float(np.dot(poly[:, 0], np.roll(poly[:, 1], -1)) - np.dot(poly[:, 1], np.roll(poly[:, 0], -1))) > 0

                def path(poly=poly, Q_=Q_, W_=W_, cw=cw):
                    _poly(ctx, poly)
                    for p, r in ((Q_[0], W_[0]), (Q_[-1], W_[-1])):   # round ends, wound the same way (one shape)
                        ctx.new_sub_path()
                        (ctx.arc if cw else ctx.arc_negative)(float(p[0]), float(p[1]), float(r) / 2, 0, C.TAU if cw else -C.TAU)
                look.block(ctx, path, body, shadow=False, outline=False)
                if W_.max() > 5:                              # light down one side of the stream
                    off = 0.22
                    L2 = Q_ + nn * (W_ * off)[:, None]
                    ctx.new_path(); ctx.move_to(*L2[0])
                    for p in L2[1:]:
                        ctx.line_to(*p)
                    C.stroke(ctx, hi, max(1.2, float(np.median(W_)) * 0.16))
        thin = np.nonzero(~thick)[0]
        for k in thin[::3]:                                   # a thread breaks into beads
            ctx.new_path(); ctx.arc(float(Ps[k][0]), float(Ps[k][1]), 1.6, 0, C.TAU); C.fill(ctx, body)

    def splash_drops(self, ctx, t):
        """droplets thrown up where the stream lands, each on its own arc, back into the liquid"""
        m = (self.where == 1) & (self.land_t <= t) & (self.land_t > t - 0.45)
        idx = np.nonzero(m)[0]
        if not len(idx):
            return
        c = tone(self.dst.col)
        body = C.alpha(c, 1 - 0.3 * self.dst.props['clear'])
        with C.bleed():
            for j in idx[::2]:
                rn = C.rnd(_seed(self.seed, int(j)))
                if rn.random() > 0.55:
                    continue
                age_l = self.land_t[j] - self.te[j]
                imp = float(np.hypot(*(self.v0[j] + np.array([0.0, G]) * age_l)))
                q = self.dv[j] / DT
                k = min(1.0, q / 6000.0) ** 0.5
                vx = rn.uniform(-1, 1) * (40 + 0.12 * imp) * (0.5 + k)
                vy = -rn.uniform(0.35, 1.0) * (70 + 0.28 * imp) * (0.45 + 0.75 * k)
                tau = t - self.land_t[j]
                if tau > -2 * vy / G:
                    continue
                x = self.land_p[j, 0] + vx * tau
                y = self.land_p[j, 1] + vy * tau + 0.5 * G * tau * tau
                r = rn.uniform(1.6, 3.6) * (0.6 + 0.6 * k)
                ang = math.atan2(vy + G * tau, vx)
                with C.at(ctx, x, y, rot=ang):
                    ctx.new_path(); C.oval(ctx, 0, 0, r * 1.5, r * 0.85); C.fill(ctx, body)

    def plume(self, ctx, t):
        """under the surface where the stream goes in: a pale tongue and the bubbles it drags down"""
        L_ = self.landing(t, 0.1)
        if L_ is None or self.dst is None:
            return
        x, y, rate, imp = L_
        s = _S()
        c = tone(self.dst.col)
        w = max(3.0, math.sqrt(rate / 60.0))
        depth = min(self.dst.h * 0.55, imp * 0.09)
        with self.dst.inside(ctx, t) as S_:
            if S_ is None:
                return
            pale = C.alpha(C.mixc(c, s.paper, 0.5), 0.4)
            C.poly(ctx, [(x - w * 0.7, y - 2), (x + w * 0.7, y - 2), (x + w * 0.2, y + depth), (x - w * 0.2, y + depth)])
            C.fill(ctx, pale)
            rn = C.rnd(self.seed * 7 + 3)
            for i in range(10):
                ph = (t * rn.uniform(1.2, 2.2) + rn.random()) % 1.0
                by = y + depth * (0.25 + 0.75 * math.sin(math.pi * ph))
                bx = x + rn.uniform(-1, 1) * w * (1.2 + 1.6 * ph)
                r = rn.uniform(1.4, 3.2)
                ctx.new_path(); ctx.arc(bx, by, r, 0, C.TAU)
                C.stroke(ctx, C.alpha(s.paper, 0.6 * (1 - ph)), 1.2)

    def entry(self, ctx, t):
        """the white collar on the surface round the stream as it goes in"""
        L_ = self.landing(t, 0.1)
        if L_ is None or self.dst is None:
            return
        x, y, rate, imp = L_
        s = _S()
        w = max(3.0, math.sqrt(rate / 60.0))
        r = w * 1.4 + 4 + 1.5 * math.sin(t * 31)
        ctx.save(); ctx.translate(x, y); ctx.scale(1, self.dst.V.view * 1.4)
        ctx.new_path(); ctx.arc(0, 0, r, 0, C.TAU); ctx.restore()
        C.fill(ctx, C.alpha(C.mixc(s.paper, tone(self.dst.col), 0.15), 0.75))

    def runs(self, ctx, t):
        """liquid that ran over dst's rim, running down its outside to the foot"""
        if self.dst is None:
            return
        i = int((t - self.t0) / DT)
        on = np.nonzero(self.OV[:max(0, min(i, len(self.OV)))] > 0)[0]
        if not len(on):
            return
        t_on, t_off = self.T[on[0]], self.T[on[-1]] + DT
        d = self.dst
        x, y, a = d.at(t)
        Vv = d.V
        head = 520.0 * (t - t_on)
        tail = 520.0 * (t - t_off) if t - t_off > 0.25 else -1e9
        hs, w = Vv.w_out
        side = 1.0 if (self.landing(t_off, 0.5) or (x + 1,))[0] >= x else -1.0
        pts = np.stack([side * (w[::-1] * Vv.h + 1.5), -hs[::-1] * Vv.h], 1)
        seglen = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        rate = float(self.OV[on].mean())
        ww = C.clamp(rate / 2500.0, 3.0, Vv.h * 0.05)
        m = (seglen <= head) & (seglen >= tail)
        if m.sum() < 2:
            return
        Q_ = pts[m] + np.array([side * ww * 0.35, 0.0])
        c = tone(d.col)
        with C.at(ctx, x, y, rot=a):
            ctx.new_path(); ctx.move_to(*Q_[0])
            for p in Q_[1:]:
                ctx.line_to(*p)
            C.stroke(ctx, C.alpha(c, 1 - 0.3 * d.props['clear']), ww)

    def draw(self, ctx, t):
        """the whole pour at t: dst (back, liquid, plume), the stream, the splash, dst's front, the runs, the source"""
        if self.dst is not None:
            S_ = self.dst.surface(t)
            self.dst.back(ctx, t)
            self.dst.liquid(ctx, t, S_)
            self.plume(ctx, t)
            self.entry(ctx, t)
        self.stream(ctx, t)
        if self.dst is not None:
            self.splash_drops(ctx, t)
            self.dst.front(ctx, t)
            self.runs(ctx, t)
        self.src.draw(ctx, t)


# ---------- drops and drips ----------
def _smax(a, b, k):
    """a soft maximum: the larger of a and b with the corner where they cross rounded over about 1/k"""
    m = np.maximum(a, b)
    return m + np.log(np.exp((a - m) * k) + np.exp((b - m) * k)) / k


def hanging(A, s, wn, y0=0.0, visc=1.0, n=44):
    """a drop hanging under a nozzle of half width wn at y0: area A, stretched s (0 a bead .. 1 about to let go).
    Returns (outline N x 2 about x = 0, (rx, ry, cy) of its ball). The ball is sized so the whole drop keeps area A"""
    vis = visc ** 0.3

    def build(rx):
        ry = rx * (1 + 0.45 * s)
        Ln = wn * (0.15 + 2.7 * max(0.0, s) ** 1.4) * vis + rx * 0.2 * max(0.0, s)
        cy = y0 + Ln + ry * (0.75 + 0.25 * s)
        wk = wn * (0.95 - 0.88 * C.clamp(s) ** 1.1)
        ys = np.linspace(y0, cy + ry, n)
        v = np.clip((ys - y0) / max(1e-6, cy - y0), 0, 1)
        neck = np.where(ys <= cy, wk + (wn - wk) * (1 - v) ** 2, 0.0)
        e = np.sqrt(np.maximum(0.0, 1 - ((ys - cy) / ry) ** 2)) * rx
        w = _smax(neck, e, 3.0 / max(0.5, wn * 0.35))
        w[-1] = 0.0
        area = float(np.sum((w[1:] + w[:-1]) * np.diff(ys)))
        return ys, w, area, (rx, ry, cy)
    lo, hi = 0.0, math.sqrt(A / math.pi) * 1.5
    for _ in range(30):
        mid = (lo + hi) / 2
        if build(mid)[2] > A:
            hi = mid
        else:
            lo = mid
    ys, w, area, ball = build((lo + hi) / 2)
    P = np.concatenate([np.stack([w, ys], 1), np.stack([-w[::-1], ys[::-1]], 1)])
    return P, ball


def _drop_cycle(r, wn, visc, P):
    """the numbers of one drip cycle: areas, the stretch time, the ball at release"""
    A_full = 1.18 * math.pi * r * r
    _, (rx, ry, cy) = hanging(A_full, 1.0, wn, 0.0, visc)
    A_ball = math.pi * rx * ry
    t_st = min(0.3 * P, 0.38 * visc ** 0.25)
    return dict(A_full=A_full, A_ball=A_ball, A_neck=A_full - A_ball, rx=rx, ry=ry, cy=cy, t_st=t_st, t_rec=min(0.16, 0.1 * P))


def drip_times(t0, period, y, to, size=12, upto=60.0):
    """when the drops of drip(..., t0, period, y, to, size) land: the times to put a sound or a ring on"""
    c = _drop_cycle(size, size * 0.55, 1.0, period)
    tf = math.sqrt(2 * max(1.0, to - (y + c['cy'])) / G)
    k0 = math.floor((0.0 - t0 - tf) / period)
    return [t0 + k * period + tf for k in range(k0, k0 + int(upto / period) + 3) if 0.0 <= t0 + k * period + tf <= upto]


def drip(ctx, t, x, y, period=1.6, size=12, to=None, into=None, col='water', t0=0.0, seed=1, flat=0.28,
         nozzle=None, visc=None):
    """a tap that leaks, on a loop of `period` s from t0: a drop swells under the nozzle at (x, y), stretches on a neck
    that thins, lets go (the neck springs back up: the next drop's start), falls with a wobble that keeps its area, and
    lands on `to` (a surface y): a flat splat with a ring of flecks (into=None), or into liquid (into='liquid': a small
    crown, a jet, rings; into=a Fill: the same, kept inside that vessel). size = the falling drop's radius.
    Returns {'land': the next landing time, 'phase': ...}"""
    s = _S()
    c = tone(col)
    pr = kind(col)
    visc = pr['visc'] if visc is None else visc
    body = C.alpha(c, 1 - 0.4 * pr['clear'])
    lite = C.mixc(c, s.paper, 0.55)
    edge = C.alpha(C.mixc(c, s.ink, 0.4), 0.7) if pr['clear'] > 0.3 else None   # a clear drop shows by its edge
    wn = size * 0.55 if nozzle is None else nozzle
    cy_ = _drop_cycle(size, wn, visc, period)
    to = y + 400 if to is None else to
    u = (t - t0) / period
    k = math.floor(u)
    tau = (u - k) * period
    rb = math.sqrt(cy_['A_ball'] / math.pi)
    y_rel = y + cy_['cy']
    tf = math.sqrt(2 * max(1.0, to - y_rel) / G)
    with C.bleed():
        # the hanging drop of this cycle (the cycle starts as the drop before lets go)
        if tau < cy_['t_rec']:
            q = tau / cy_['t_rec']
            sh = math.exp(-4 * q) * math.cos(3.2 * math.pi * q)          # the neck springs back up, overshoots
            A, st = cy_['A_neck'], max(-0.3, sh)
            phase = 'recoil'
        elif tau < period - cy_['t_st']:
            q = C.lin(tau, cy_['t_rec'], period - cy_['t_st'])
            A, st = cy_['A_neck'] + (cy_['A_full'] - cy_['A_neck']) * C.smooth(q) ** 0.8, 0.22 * q * q
            phase = 'swell'
        else:
            q = C.lin(tau, period - cy_['t_st'], period)
            A, st = cy_['A_full'], 0.22 + 0.78 * q * q
            phase = 'stretch'
        P_, ball = hanging(A, st, wn, 0.0, visc)
        look.block(ctx, lambda: _poly(ctx, P_ + np.array([x, y])), body, shadow=False, outline=False)
        if edge:
            ctx.new_path(); _poly(ctx, P_ + np.array([x, y])); C.stroke(ctx, edge, max(1.0, rb * 0.13))
        bx, by = x - ball[0] * 0.35, y + ball[2] - ball[1] * 0.25
        C.circle(ctx, bx, by, max(0.8, ball[0] * 0.22), C.alpha(s.paper, 0.6))
        # the drops let go before: falling, landing, spreading
        for j in (0, 1, 2):
            tt = tau + j * period                                    # time since that drop let go
            if tt > tf + 1.4 * period or (j == 0 and False):
                continue
            if tt < tf:
                yy = y_rel + 0.5 * G * tt * tt
                e = (math.sqrt(cy_['rx'] / cy_['ry']) - 1) * math.exp(-tt / 0.09) * math.cos(C.TAU * 9 * tt)
                st_ = 1 + 0.22 * C.clamp((G * tt - 900) / 1400)          # fast: drawn a little long, same area
                rx_, ry_ = rb * (1 + e) / math.sqrt(st_), rb / (1 + e) * math.sqrt(st_)
                look.block(ctx, lambda: C.oval(ctx, x, yy, rx_, ry_), body, shadow=False, outline=False)
                if edge:
                    ctx.new_path(); C.oval(ctx, x, yy, rx_, ry_); C.stroke(ctx, edge, max(1.0, rb * 0.13))
                C.circle(ctx, x - rx_ * 0.35, yy - ry_ * 0.3, max(0.8, rx_ * 0.22), C.alpha(s.paper, 0.6))
                if j == 0:
                    phase = phase if phase != 'recoil' else 'fall'
            else:
                dd = tt - tf
                if into:
                    _small_splash(ctx, t, t - dd, x, to, rb, c, lite, flat, seed + k - j, into)
                else:
                    _splat(ctx, dd, x, to, rb, body, lite, flat, seed + k - j, period)
    nxt = t0 + (k + (1 if tau >= tf else 0)) * period + tf
    return {'land': nxt, 'phase': phase}


def _splat(ctx, d, x, y, rb, body, lite, flat, seed, period):
    """a drop on a hard floor: it flattens, throws a ring of flecks, pulls back a little and dries away"""
    if d < 0.045:                                             # the drop squashes on the floor
        q = d / 0.045
        rx, ry = rb * (1 + 0.9 * q), rb * (1 - 0.6 * q) / (1 + 0.4 * q)
        C.oval(ctx, x, y - ry, rx, ry); C.fill(ctx, body)
        return
    q = d - 0.045
    spread = rb * (1.9 + 0.9 * C.out_cubic(C.lin(q, 0, 0.07)) - 0.45 * C.smooth(C.lin(q, 0.07, 0.3)))
    fade = 1 - C.smooth(C.lin(d, 0.35, 0.85 * period))
    if fade <= 0.01:
        return
    rn = C.rnd(seed * 97 + 11)
    ctx.new_path(); n = 14
    for i in range(n + 1):                                      # a scalloped flat splat
        a = C.TAU * i / n
        rr = spread * (1 + 0.12 * math.sin(a * 5 + rn.uniform(0, 6)))
        (ctx.move_to if i == 0 else ctx.line_to)(x + rr * math.cos(a), y + rr * flat * math.sin(a))
    ctx.close_path(); C.fill(ctx, C.alpha(body, body[3] * fade))
    C.oval(ctx, x - spread * 0.2, y - spread * flat * 0.25, spread * 0.35, spread * flat * 0.3)
    C.fill(ctx, C.alpha(lite, 0.55 * fade))
    if q < 0.32:                                                # flecks thrown out round it
        for i in range(8):
            a = C.TAU * (i + rn.uniform(-0.3, 0.3)) / 8
            vx, vy = math.cos(a) * rn.uniform(160, 260), -rn.uniform(160, 300)
            px, py = x + vx * q + math.cos(a) * rb * 1.6, y + math.sin(a) * rb * 1.6 * flat + vy * q + 0.5 * G * q * q
            if py > y + math.sin(a) * rb * flat * 2:
                continue
            C.circle(ctx, px, py, rb * rn.uniform(0.12, 0.22) * (1 - q * 2), body)


def _small_splash(ctx, t, t0, x, y, rb, c, lite, flat, seed, fill=None):
    if isinstance(fill, Fill):                                  # into a vessel: kept inside it (Fill.splash)
        S_ = fill.surface(t)
        rm = fill.room(t, x, S_)
        if rm is None:
            return
        y, hw, mw = rm
        with fill.on_top(ctx, t, S_):
            rings(ctx, t, t0, x, y, min(rb * 9, hw * 0.95), col=C.mixc(c, _S().paper, 0.5), n=2, dur=1.0,
                  flat=fill.V.view, lw=max(1.2, rb * 0.22))
        if t - t0 < 0.5:
            with fill.over(ctx, t):
                splash(ctx, t, t0, x, y, min(rb * 4.2, 0.9 * hw / 0.76), col=c, seed=seed, flat=fill.V.view, drops=5,
                       ring=False, reach=0.85 * min(hw, mw))
        return
    rings(ctx, t, t0, x, y, rb * 9, col=C.mixc(c, _S().paper, 0.5), n=2, dur=1.0, flat=flat, lw=max(1.2, rb * 0.22))
    d = t - t0
    if d < 0.5:
        splash(ctx, t, t0, x, y, rb * 4.2, col=c, seed=seed, flat=flat, drops=5, ring=False)


# ---------- splashes and ripples ----------
def rings(ctx, t, t0, x, y, r=120, col='light', n=3, dur=1.4, flat=0.28, lw=None, a=0.75, gap=0.18):
    """ripples that spread from where something touched the surface at (x, y) at t0: n rings flattened by the view,
    each later, slower and fainter than the one before; they thin and fade as they grow"""
    cc = tone(col)
    for j in range(n):
        d = t - t0 - j * gap
        if not 0 <= d < dur:
            continue
        k = d / dur
        R = r * (0.1 + 0.9 * C.out_cubic(k)) * (1 - 0.14 * j)
        al = a * (1 - C.smooth(k)) * C.smooth(C.lin(d, 0, 0.08)) * (1 - 0.2 * j)
        w = (max(1.5, r * 0.035) if lw is None else lw) * (1 - 0.6 * k)
        ctx.save(); ctx.translate(x, y); ctx.scale(1, flat)
        ctx.new_path(); ctx.arc(0, 0, max(0.5, R), 0, C.TAU); ctx.restore()
        C.stroke(ctx, C.alpha(cc, al), w)


def splash(ctx, t, t0, x, y, size=100, col='water', seed=1, flat=0.28, drops=12, jet=True, ring=True, k=1.0, reach=None):
    """something lands in liquid at (x, y) on its surface at t0: a crown rises and falls back, drops fly off its
    points on arcs and fall back in, a jet rises from the middle and throws one drop, rings spread. size ~ the
    crown's width; k scales the whole splash (a pebble 0.5, a dive 1.5); reach: the drops come down no further than
    this from x (px). In a vessel use Fill.splash, which keeps all of it inside"""
    d = t - t0
    if d < 0 or d > 1.8:
        return
    s = _S()
    c = tone(col)
    pr = kind(col)
    body = C.alpha(c, 1 - 0.35 * pr['clear'])
    lite = C.mixc(c, s.paper, 0.45)
    dark = C.mixc(c, s.ink, 0.25)
    sz = size * k
    rn = C.rnd(seed * 131 + 17)
    with C.bleed():
        if ring:
            rings(ctx, t, t0, x, y, sz * 1.7, col=lite, n=3, dur=1.5, flat=flat)
        hc = sz * 0.62 * (C.out_cubic(C.lin(d, 0, 0.09)) - C.in_cubic(C.lin(d, 0.12, 0.4)))
        rc = sz * (0.2 + 0.22 * C.out_cubic(C.lin(d, 0, 0.4)))
        if hc > 1.0:                                           # the crown: a thin sheet that flares out of the surface
            tr = rc * (1.45 + 0.35 * C.out_cubic(C.lin(d, 0, 0.3)))
            ty = y - hc
            n_sp = 7
            sp = hc * 0.34 * C.smooth(C.lin(d, 0.02, 0.09))

            def rim_pts(a0, a1, sgn):
                pts = []
                for i in range(n_sp * 2 + 1):
                    a = a0 + (a1 - a0) * i / (n_sp * 2)
                    up = sp * (0.75 + 0.25 * math.sin(i * 2.3 + seed)) if i % 2 else 0.0
                    out = 1.0 + (0.08 if i % 2 else 0.0)
                    pts.append((x + tr * out * math.cos(a), ty + tr * flat * math.sin(a) - up))
                return pts
            inner = C.mixc(c, s.ink, 0.12)
            back = rim_pts(math.pi, C.TAU, 1)                   # the far half of the rim, its points behind
            C.poly(ctx, [(x - tr, ty)] + back + [(x + tr, ty)] + [(x + tr * math.cos(a), ty + tr * flat * math.sin(a))
                                                                  for a in np.linspace(0, math.pi, 12)])
            C.fill(ctx, C.alpha(inner, body[3]))
            front = rim_pts(0.0, math.pi, -1)
            wall_r = [(x + C.mix(rc, tr, v ** 1.6), y - hc * v) for v in np.linspace(0, 1, 8)]
            wall_l = [(x - C.mix(rc, tr, v ** 1.6), y - hc * v) for v in np.linspace(1, 0, 8)]
            base = [(x + rc * math.cos(a), y + rc * flat * math.sin(a)) for a in np.linspace(math.pi, 0, 12)]
            look.block(ctx, lambda: C.poly(ctx, wall_r + front + wall_l + base), C.alpha(lite, body[3]), shadow=False, outline=False)
            for i in range(1, n_sp * 2, 2):                     # a bead on each point, about to fly
                px, py = front[i]
                C.circle(ctx, px, py, sz * 0.045, body)
            ctx.new_path(); ctx.move_to(*wall_l[1]); [ctx.line_to(*p) for p in wall_l[2:6]]
            C.stroke(ctx, C.alpha(s.paper, 0.55), max(1.2, sz * 0.025))
        for i in range(drops):                                  # drops thrown off the crown's points
            rr = C.rnd(seed * 977 + i)
            a = math.pi * (i + 0.5) / drops + rr.uniform(-0.15, 0.15)
            tb = rr.uniform(0.05, 0.13)
            dd = d - tb
            if dd < 0:
                continue
            side = math.cos(a)
            vx = side * sz * rr.uniform(2.2, 4.2)
            vy = -sz * rr.uniform(3.2, 5.2) * (1 - 0.35 * abs(side))
            x0 = x + side * rc * 1.4
            y0 = y - sz * 0.75 * C.out_cubic(C.lin(tb, 0, 0.1)) + math.sin(a) * rc * flat
            if reach is not None:                               # it comes down within reach: a flatter throw
                x0 = x + C.clamp(x0 - x, -reach, reach)
                yl = y + math.sin(a) * rc * flat * 1.5
                tl = (-vy + math.sqrt(max(0.0, vy * vy + 2 * G * (yl - y0)))) / G
                room = max(0.0, reach - abs(x0 - x))
                if abs(vx) * tl > room:
                    vx = math.copysign(room / max(tl, 1e-6), vx)
            px, py = x0 + vx * dd, y0 + vy * dd + 0.5 * G * dd * dd
            if py > y + math.sin(a) * rc * flat * 1.5:
                continue
            r = sz * rr.uniform(0.035, 0.07)
            ang = math.atan2(vy + G * dd, vx)
            with C.at(ctx, px, py, rot=ang):
                C.oval(ctx, 0, 0, r * 1.5, r * 0.85); C.fill(ctx, body)
        if jet:                                                  # the jet that comes back up from the middle
            q = C.lin(d, 0.24, 0.72)
            if 0 < q < 1:
                hj = sz * 0.95 * math.sin(math.pi * q) ** 0.8
                wj = sz * 0.085 * (1 - 0.4 * q)
                if hj > 2:
                    look.block(ctx, lambda: (C.poly(ctx, [(x - wj * 1.6, y + 2), (x - wj * 0.6, y - hj), (x + wj * 0.6, y - hj), (x + wj * 1.6, y + 2)]),
                                             ctx.new_sub_path(), ctx.arc(x, y - hj, wj * 1.1, 0, C.TAU)), body, shadow=False, outline=False)
            qb = d - 0.5                                         # its top drop flies on alone
            if 0 < qb < 0.6:
                yb = y - sz * 0.95 - sz * 3.2 * qb + 0.5 * G * qb * qb
                if yb < y:
                    C.circle(ctx, x, yb, sz * 0.07, body)


def drop_in(t, t_hit, x, height, surface, size=60, floats=0.5, bottom=None, spin=1.2):
    """where a thing dropped into liquid is at t: it falls `height` px and meets the surface (y) at t_hit, plunges,
    then bobs up and rests with `floats` of it above (0..1; an ice cube 0.15), or sinks to `bottom` rocking.
    Returns {'x', 'y' (its centre), 'rot', 'wet' (0..1 of it under), 'phase': held|fall|plunge|float|sink|rest}"""
    tf = math.sqrt(2 * height / G)
    if t < t_hit - tf:
        return dict(x=x, y=surface - height, rot=0.0, wet=0.0, phase='held')
    if t < t_hit:
        q = t - (t_hit - tf)
        y = surface - height + 0.5 * G * q * q
        return dict(x=x, y=y, rot=spin * q * q, wet=C.clamp((y - surface + size / 2) / size), phase='fall')
    d = t - t_hit
    v0 = G * tf
    rot0 = spin * tf * tf
    if bottom is None:                                          # it floats: a heavy swing round where it rests
        rest = surface + size * (0.5 - floats)
        om, z = 7.5, 0.32
        A = (surface - size * 0.5) - rest
        B = (0.3 * v0 + z * om * A) / (om * math.sqrt(1 - z * z))
        e = math.exp(-z * om * d)
        y = rest + e * (A * math.cos(om * math.sqrt(1 - z * z) * d) + B * math.sin(om * math.sqrt(1 - z * z) * d))
        rot = rot0 * math.exp(-d * 2.5) + 0.08 * math.sin(d * 3.1) * math.exp(-d * 0.8)
        return dict(x=x, y=y, rot=rot, wet=C.clamp((y + size / 2 - surface) / size), phase='plunge' if d < 0.35 else 'float')
    vt = 150.0                                                   # it sinks: slowed hard by the water, then steady
    y = surface - size * 0.5 + vt * d + (0.3 * v0 - vt) * 0.12 * (1 - math.exp(-d / 0.12))
    stop = bottom - size * 0.5
    if y >= stop:
        y = stop
        return dict(x=x + 0.0, y=y, rot=rot0 * 0.2, wet=1.0, phase='rest')
    sway = math.sin(d * 4.2) * size * 0.25 * math.exp(-d * 0.6)
    return dict(x=x + sway, y=y, rot=rot0 * math.exp(-d) + 0.25 * math.sin(d * 4.2 + 0.6), wet=1.0, phase='sink')


# ---------- puddles and rain ----------
def _blob(x, y, w, h, seed, n=72, wob=1.0):
    """a puddle's outline: an oval w x h with soft lobes (seeded), as N x 2 points"""
    rn = C.rnd(seed * 53 + 1)
    ph = [rn.uniform(0, C.TAU) for _ in range(4)]
    a = np.linspace(0, C.TAU, n, endpoint=False)
    r = 1 + wob * (0.1 * np.sin(2 * a + ph[0]) + 0.07 * np.sin(3 * a + ph[1]) + 0.045 * np.sin(5 * a + ph[2]) + 0.025 * np.sin(7 * a + ph[3]))
    return np.stack([x + w / 2 * r * np.cos(a), y + h / 2 * r * np.sin(a)], 1)


def _in_blob(B, px, py):
    """is (px, py) inside the closed outline B (ray casting)"""
    x, y = B[:, 0], B[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    c = ((y > py) != (y2 > py)) & (px < (x2 - x) * (py - y) / np.where(y2 != y, y2 - y, 1e-9) + x)
    return bool(c.sum() % 2)


def puddle(ctx, t, x, y, w, col='water', rain=5.0, loop=4.0, seed=1, flat=0.3, sky=None, streaks=True, fall=520,
           lean=0.1, h=None, glow=None):
    """a puddle on the ground centred on (x, y), w wide: a dark wet body with the sky in it, and rain on it: each
    drop seen falling the last `fall` px, then a fleck thrown up and rings that spread, clipped to the puddle. rain =
    drops a second, on a loop of `loop` s (every drop comes back on the same spot each loop). glow = (x, colour) puts
    a light's reflection in it (a street lamp at that x): a soft column and bright broken dashes that shimmer. Returns
    the outline"""
    s = _S()
    c = tone(col)
    h = w * flat if h is None else h
    B = _blob(x, y, w, h, seed)
    deep = C.mixc(c, s.ink, 0.35)
    skyc = tone(sky) if sky is not None else C.mixc(c, s.paper, 0.4)
    look.block(ctx, lambda: _poly(ctx, B), deep, shadow=False, outline=False)
    ctx.save(); ctx.new_path(); _poly(ctx, B); ctx.clip()
    rn = C.rnd(seed * 17 + 3)
    for i in range(3):                                       # the sky in it: pale bands that barely drift
        by = y - h * 0.25 + i * h * 0.22
        bw = w * rn.uniform(0.35, 0.6)
        bx = x - w * 0.3 + rn.uniform(-0.1, 0.25) * w + 6 * math.sin(C.TAU * t / loop + i)
        C.rect(ctx, bx, by, bw, h * 0.06 * (1.2 - 0.3 * i), C.alpha(skyc, 0.5 - 0.12 * i), h * 0.03)
    if glow is not None:                                     # a light seen in the water: a soft column, and bright
        gx, gc = glow                                        # broken dashes that shimmer, brightest at the far edge
        gc = tone(gc)
        ctx.save(); ctx.translate(gx, y); ctx.scale(w * 0.07, h * 0.62)
        ctx.new_path(); ctx.arc(0, 0, 1, 0, C.TAU); ctx.restore()
        C.fill(ctx, C.alpha(gc, 0.14))
        for j in range(9):
            q = j / 8
            dw = w * (0.05 - 0.03 * q) * (0.75 + 0.5 * abs(math.sin(C.TAU * 2 * t / loop + j * 1.7)))
            dx = gx + w * 0.008 * math.sin(C.TAU * t / loop + j * 1.3)
            C.rect(ctx, dx - dw / 2, y - h * 0.42 + q * h * 0.8, dw, h * 0.04, C.alpha(gc, 0.9 - 0.6 * q), h * 0.02)
    n = max(1, int(round(rain * loop)))
    hits = []
    for i in range(n):                                       # where and when each drop of the loop lands
        r_ = C.rnd(seed * 7919 + i)
        th = (i + r_.uniform(0.1, 0.9)) / n * loop
        for _ in range(12):
            px, py = x + r_.uniform(-0.48, 0.48) * w, y + r_.uniform(-0.48, 0.48) * h
            if _in_blob(B, px, py):
                break
        hits.append((th, px, py, r_.uniform(0.75, 1.25)))
    lite = C.mixc(c, s.paper, 0.6)
    for th, px, py, sz in hits:
        for k in (-1, 0):
            t_hit = math.floor(t / loop) * loop + th + k * loop
            d = t - t_hit
            if 0 <= d < 1.3:
                rings(ctx, t, t_hit, px, py, 0.13 * w * sz, col=lite, n=2, dur=1.25, flat=h / w * 1.1, lw=2.4 * sz, a=0.85, gap=0.2)
    ctx.restore()
    vs = math.sqrt(2 * G * fall) * 1.0
    with C.bleed():
        for th, px, py, sz in hits:
            for k in (-1, 0, 1):
                t_hit = math.floor(t / loop) * loop + th + k * loop
                d = t - t_hit
                if streaks and -fall / vs < d < 0:           # the drop on its way down, leaning with the rain
                    yy = py + d * vs
                    ln = 64 * sz
                    ctx.new_path(); ctx.move_to(px + lean * (yy - py), yy); ctx.line_to(px + lean * (yy - ln - py), yy - ln)
                    C.stroke(ctx, C.alpha(lite, 0.75), 2.6 * sz)
                if 0 <= d < 0.22:                            # the fleck it throws up
                    q = d / 0.22
                    for j in (-1, 1):
                        fx = px + j * 9 * sz * q
                        fy = py - 26 * sz * q + 0.5 * G * 0.25 * (d ** 2) * 1.0 * 8
                        C.circle(ctx, fx, min(py, fy), 2.2 * sz * (1 - q), C.alpha(lite, 0.9))
    return B


# ---------- waves ----------
def wave_line(t, x0, x1, y, amp=20.0, loop=6.0, seed=1, step=8.0, steep=0.55, drift=1):
    """the points (N x 2) of a rolling wave line from x0 to x1 about y: three trochoid waves (peaked crests, round
    troughs), each travelling a whole number of wavelengths per loop, so the line loops exactly every `loop` s"""
    rn = C.rnd(seed * 29 + 7)
    xs = np.arange(x0 - 40, x1 + 40 + step, step)
    X, Y = xs.astype(float).copy(), np.full(len(xs), float(y))
    for j, (lam, a, n) in enumerate(((420, 1.0, 1), (230, 0.45, 2), (130, 0.2, 3))):
        lam = lam * rn.uniform(0.85, 1.15)
        k = C.TAU / lam
        th = k * xs - drift * C.TAU * n * t / loop + rn.uniform(0, C.TAU)
        A = amp * a
        q = min(steep, 0.9 / max(1e-6, k * A * 3))
        X -= q * A * np.sin(th)
        Y -= A * np.cos(th)
    return np.stack([X, Y], 1)


def sea(ctx, t, y, col='sea', amp=22, layers=3, gap=None, loop=6.0, seed=1, foam='light', bottom=None, x0=None, x1=None,
        far=None, after=None):
    """the sea from the line y down, far to near: `layers` bands of rolling waves (each band its own wave line, the
    near ones bigger, darker and quicker, alternate bands drifting the other way), a foam edge on every crest line,
    caps on the nearest crests. A calm pool is layers=1 with a small amp. Loops every `loop` s. after(ctx, i, P) is
    called after band i with its wave line P (N x 2): draw a boat or a bottle riding it there, half in the water"""
    s = _S()
    c = tone(col)
    x0 = -60 if x0 is None else x0
    x1 = C.W + 60 if x1 is None else x1
    bottom = C.H + 60 if bottom is None else bottom
    gap = amp * 2.2 if gap is None else gap
    farc = C.mixc(c, s.paper, 0.38) if far is None else tone(far)
    fc = tone(foam)
    with C.bleed():
        for i in range(layers):
            k = i / max(1, layers - 1)
            band = C.mixc(farc, c, k) if layers > 1 else c
            yy = y + i * gap
            a_ = amp * (0.55 + 0.45 * k)
            P = wave_line(t, x0, x1, yy, a_, loop, seed + i * 11, drift=1 if i % 2 == 0 else -1)
            look.block(ctx, lambda: _poly(ctx, np.concatenate([P, [(x1 + 60, bottom), (x0 - 60, bottom)]])), band,
                       shadow=False, outline=False)
            ctx.new_path(); ctx.move_to(*P[0])
            for p in P[1:]:
                ctx.line_to(*p)
            C.stroke(ctx, C.alpha(C.mixc(fc, band, 0.25), 0.75), max(2.0, a_ * 0.16))
            if i == layers - 1 and a_ > 6:                    # caps on the near crests
                ys = P[:, 1]
                for j in range(2, len(P) - 2):
                    if ys[j] < ys[j - 1] and ys[j] <= ys[j + 1] and ys[j] < yy - a_ * 0.6:
                        cx_, cy_ = P[j]
                        ctx.new_path(); ctx.arc(cx_ + a_ * 0.35, cy_ + a_ * 0.25, a_ * 0.42, math.pi * 1.05, math.pi * 1.75)
                        C.stroke(ctx, C.alpha(fc, 0.85), max(2.0, a_ * 0.14))
            if after is not None:
                after(ctx, i, P)


def ride(P, x):
    """where a thing floating on wave line P (from wave_line, or sea's after) at x sits: (y, angle of the water)"""
    X, Y = P[:, 0], P[:, 1]
    y = float(np.interp(x, X, Y))
    d = 24.0
    a = math.atan2(float(np.interp(x + d, X, Y)) - float(np.interp(x - d, X, Y)), 2 * d)
    return y, a


def rain(ctx, t, box=None, rate=40.0, loop=2.0, lean=0.12, ln=80.0, w=2.6, col='light', a=0.5, speed=2400.0, seed=1):
    """rain falling over a box (x, y, w, h; the whole frame by default): about `rate` streaks a second for each
    1000 px of width, each a short line leaning with the wind; near ones (seeded) longer, thicker, faster and
    brighter. Every streak comes back each `loop` s, so it loops exactly"""
    x, y, bw, bh = box or (-60.0, -60.0, C.W + 120.0, C.H + 120.0)
    n = max(1, int(rate * loop * bw / 1000.0))
    rn = C.rnd(seed * 41 + 9)
    c = tone(col)
    with C.bleed():
        for i in range(n):
            z = rn.random()                                   # 0 far .. 1 near
            sp, L_ = speed * (0.6 + 0.4 * z), ln * (0.45 + 0.55 * z)
            ph, x0 = rn.random() * loop, x + rn.random() * bw
            cross = (bh + L_) / sp
            for k in range(int(math.ceil(cross / loop)) + 1):
                tt = (t - ph) % loop + k * loop
                if tt > cross:
                    continue
                yy = y + tt * sp
                xx = x0 + lean * tt * sp
                ctx.new_path(); ctx.move_to(xx, min(yy, y + bh)); ctx.line_to(xx - lean * L_, max(y, yy - L_))
                C.stroke(ctx, C.alpha(c, a * (0.35 + 0.65 * z)), w * (0.5 + 0.5 * z))


# ---------- bubbles ----------
def fizz(ctx, t, fill, rate=16.0, size=(2.2, 5.5), seed=1, loop=4.0, cling=10, col=None, S_=None):
    """bubbles in a fizzy drink (a Fill): they leave fixed spots on the bottom and the walls, speed up as they rise,
    wobble, grow a little and pop at the surface (a ring and a fleck); a few sit on the glass. Loops every `loop` s"""
    S_ = S_ or fill.surface(t)
    if S_ is None:
        return
    s = _S()
    c = tone(fill.col)
    bc = tone(col) if col is not None else C.mixc(s.paper, c, 0.2)
    V = fill.V
    rn = C.rnd(seed * 101 + 9)
    sites = []
    for i in range(10):                                       # spots on the bottom and the lower walls
        u = rn.uniform(-0.85, 0.85)
        if i < 6:
            hy = V.base + rn.uniform(1, 4)
            wx = u * V.half(V.base / V.h, True)
        else:
            hu = rn.uniform(V.base / V.h + 0.05, 0.6)
            wx = math.copysign(V.half(hu, True) - 2, u)
            hy = hu * V.h
        sites.append((wx, -hy))
    W_ = fill.world(sites, t)
    m = max(1, int(round(rate * loop / len(sites))))
    with fill.inside(ctx, t, S_) as S2:
        if S2 is None:
            return
        for k, (sx, sy) in enumerate(W_):
            for i in range(m):
                rr = C.rnd(seed * 4099 + k * 131 + i)
                tb = (i + rr.uniform(0, 0.8)) / m * loop
                for lp in (0, -1):
                    age = t - (math.floor(t / loop) * loop + tb + lp * loop)
                    if age < 0 or age > loop:
                        continue
                    acc, v0 = 340 * rr.uniform(0.7, 1.2), 50
                    rise = v0 * age + 0.5 * acc * age * age
                    by = sy - rise
                    bx = sx + 4 * math.sin(age * 9 + i) * min(1.0, age * 3)
                    sfy = fill.surface_y(t, bx, S2)
                    if sfy is None:
                        continue
                    r = rr.uniform(*size) * (1 + 0.5 * min(1.0, rise / V.h))
                    if by - r > sfy:
                        ctx.new_path(); ctx.arc(bx, by, r, 0, C.TAU)
                        C.stroke(ctx, C.alpha(bc, 0.85), max(1.0, r * 0.32))
                        C.circle(ctx, bx - r * 0.3, by - r * 0.3, r * 0.28, C.alpha(s.paper, 0.8))
                    else:                                     # popped: when did it reach the top?
                        tp = (-v0 + math.sqrt(v0 * v0 + 2 * acc * max(0.0, sy - sfy))) / acc
                        q = (age - tp) / 0.16
                        if 0 <= q < 1:
                            ctx.save(); ctx.translate(bx, sfy); ctx.scale(1, 0.4)
                            ctx.new_path(); ctx.arc(0, 0, r * (1 + 1.6 * q), 0, C.TAU); ctx.restore()
                            C.stroke(ctx, C.alpha(bc, 0.8 * (1 - q)), 1.2)
                            C.circle(ctx, bx + r * q, sfy - 10 * q, 1.2 * (1 - q) + 0.4, C.alpha(bc, 1 - q))
        rc = C.rnd(seed * 3 + 1)
        for i in range(cling):                                # bubbles that sit on the glass
            hu = rc.uniform(V.base / V.h + 0.03, 0.9)
            side = rc.choice((-1, 1))
            px, py = fill.world([(side * (V.half(hu, True) - 3), -hu * V.h)], t)[0]
            sfy = fill.surface_y(t, px, S2)
            if sfy is not None and py > sfy + 4:
                r = rc.uniform(1.4, 2.8)
                ctx.new_path(); ctx.arc(px, py, r, 0, C.TAU); C.stroke(ctx, C.alpha(bc, 0.7), 1.0)


# ---------- steam ----------
def steam(ctx, t, x, y, w=120, h=None, n=3, col='light', a=0.45, loop=4.0, seed=1, soft=5.0, k=1.0):
    """soft curls of steam over a hot drink at (x, y) (the middle of its surface), w wide: n wisps that rise, curl,
    widen and fade at the top, blurred soft. Loops every `loop` s; k (0..1) fades it in or out (it cools)"""
    if k <= 0.01:
        return
    from . import depth
    h = w * 1.7 if h is None else h
    c = tone(col)
    rn = C.rnd(seed * 61 + 5)
    wisps = [(rn.uniform(-0.28, 0.28) * w + (i - (n - 1) / 2) * w * 0.26, rn.uniform(0.8, 1.3), rn.uniform(0, C.TAU),
              rn.choice((-1, 1))) for i in range(n)]
    L = 0.62

    def draw(c2):
        for i, (off, f, ph, sg) in enumerate(wisps):
            psi = (t / loop + i / n) % 1.0
            head = psi * (1 + L)
            ss = np.linspace(max(0.0, head - L), min(1.0, head), 26)
            if len(ss) < 2 or ss[-1] - ss[0] < 0.02:
                continue
            tt = C.TAU * t / loop
            X = x + off + sg * w * 0.22 * ss ** 0.8 * np.sin(C.TAU * f * ss * 1.3 - tt + ph)
            X += w * 0.09 * ss * np.cos(C.TAU * 2.2 * ss - 2 * tt + ph)        # the curl
            Y = y - ss * h - h * 0.05 * ss * np.sin(C.TAU * 2.2 * ss - 2 * tt + ph)
            ww = w * (0.06 + 0.16 * ss)
            d = np.stack([np.gradient(X), np.gradient(Y)], 1)
            nn = np.stack([-d[:, 1], d[:, 0]], 1) / np.maximum(1e-6, np.hypot(*d.T))[:, None]
            Lp = np.stack([X, Y], 1) + nn * (ww / 2)[:, None]
            Rp = np.stack([X, Y], 1) - nn * (ww / 2)[:, None]
            env = np.sin(np.pi * C.clamp(1.0) * np.clip((ss - (head - L)) / L, 0, 1)) ** 0.9
            env *= np.clip(ss / 0.18, 0, 1) * np.clip((1 - ss) / 0.3, 0, 1)
            g = cairo.LinearGradient(0, y, 0, y - h)
            for sv in np.linspace(0, 1, 11):
                e = float(np.interp(sv, ss, env, left=0.0, right=0.0))
                g.add_color_stop_rgba(sv, c[0], c[1], c[2], c[3] * a * k * e)
            c2.new_path(); _poly(c2, np.concatenate([Lp, Rp[::-1]]))
            c2.set_source(g); c2.fill()
    depth.blurred(ctx, soft, draw, box=_screen_box(ctx, (x - w * 1.2, y - h * 1.15, w * 2.4, h * 1.25)))


def _screen_box(ctx, box):
    """a box in the drawing's own units as a box on the screen (full-size px), whatever the camera or scale"""
    bx, by, bw, bh = box
    P = np.array([ctx.user_to_device(px, py) for px, py in ((bx, by), (bx + bw, by), (bx, by + bh), (bx + bw, by + bh))])
    P /= C.RS
    x0, y0 = P.min(0)
    x1, y1 = P.max(0)
    return float(x0), float(y0), float(x1 - x0), float(y1 - y0)


# ---------- spills ----------
class Spill:
    """liquid on a table top: a puddle that spreads from (x, y) (where it lands; None: where the Pour lands it) as
    vol(t) grows (an area, px2, or a Pour's spilled), lagging as a thick liquid does, flattened by the view; side
    (-1..1) moves its middle that share of its radius from x as it grows (toward the open table). It stops at the table's edges (x0, x1, and its front y1): it bulges
    against them, and what would spread past runs off as drips to `drip_to`."""

    def __init__(self, x, y, vol, col='water', edges=(None, None, None), flat=0.3, spread=1.6, seed=1, drip_to=None, t0=0.0,
                 side=0.0):
        if x is None and isinstance(vol, Pour):
            x = vol.spill_x if vol.spill_x is not None else vol.src.lip(vol.t1)[0]
        self.x, self.y, self.col, self.flat, self.seed, self.side = x, y, col, flat, seed, side
        self.vol = vol.spilled if isinstance(vol, Pour) else _const(vol)
        self.edges, self.spread, self.drip_to, self.t0 = edges, spread, drip_to, t0
        self.tau = 0.3 * kind(col)['visc'] ** 0.5
        self._R = [0.0]

    def radius(self, t):
        """the radius (px, across) the puddle has reached at t: it chases the size its volume asks for"""
        i = int(max(0.0, t - self.t0) / DT) + 1
        R = self._R
        while len(R) <= i:
            tt = self.t0 + (len(R) - 1) * DT
            want = math.sqrt(max(0.0, self.vol(tt)) * self.spread / (math.pi * self.flat))
            R.append(R[-1] + (want - R[-1]) * min(1.0, DT / self.tau) if want > R[-1] else R[-1])
        u = max(0.0, t - self.t0) / DT
        j = min(int(u), len(R) - 2)
        return R[j] + (R[j + 1] - R[j]) * (u - j)

    def outline(self, t):
        """(the puddle's outline N x 2 as it lies, the share of it that has run off the edges)"""
        R = self.radius(t)
        if R < 1.0:
            return None, 0.0
        B = _blob(self.x + self.side * R, self.y, 2 * R, 2 * R * self.flat, self.seed, n=96, wob=min(1.0, R / 60))
        full = _area(B)
        x0, x1, y1 = self.edges
        X, Y = B[:, 0].copy(), B[:, 1].copy()
        bead = max(2.0, R * 0.03)
        if x0 is not None:
            X = x0 + bead + _softpos(X - x0 - bead, bead)
        if x1 is not None:
            X = x1 - bead - _softpos(x1 - bead - X, bead)
        if y1 is not None:
            Y = y1 - bead * 0.5 - _softpos(y1 - bead * 0.5 - Y, bead * 0.5)
        P = np.stack([X, Y], 1)
        return P, max(0.0, 1 - _area(P) / max(full, 1e-6))

    def draw(self, ctx, t):
        """the puddle at t: its body, a lighter sheen, drips off the edge it reached; returns its outline"""
        P, lost = self.outline(t)
        if P is None:
            return None
        s = _S()
        c = tone(self.col)
        pr = kind(self.col)
        body = C.alpha(c, 1 - 0.45 * pr['clear'])
        look.block(ctx, lambda: _poly(ctx, P), body, shadow=False, outline=False)
        cx, cy = P[:, 0].mean(), P[:, 1].mean()
        sheen = (P - [cx, cy]) * 0.55 + [cx - (P[:, 0].max() - P[:, 0].min()) * 0.08, cy - (P[:, 1].max() - P[:, 1].min()) * 0.12]
        ctx.new_path(); _poly(ctx, sheen)
        C.fill(ctx, C.alpha(C.mixc(c, s.paper, 0.45), 0.4))
        if s.outline:
            look.ink(ctx, lambda: _poly(ctx, P), lw=s.outline * 0.6)
        x0, x1, y1 = self.edges
        if lost > 0.002 and self.drip_to is not None:      # it runs off the edge it reached: drips from there
            if y1 is not None:
                touch = P[P[:, 1] > y1 - max(3.0, self.radius(t) * 0.04)]
                if len(touch):
                    xs = np.sort(touch[:, 0])
                    nd = 1 + min(2, int(len(xs) / 12))
                    for j in range(nd):
                        dx = float(xs[int((j + 0.5) / nd * (len(xs) - 1))])
                        drip(ctx, t, dx, y1, period=0.5 + 0.25 * j, size=6.5 + 2.5 * min(1.0, lost * 8), to=self.drip_to,
                             col=self.col, t0=self.seed * 0.37 + j * 0.21, seed=self.seed + j, nozzle=6.0)
            reach = max(2.0, self.radius(t) * 0.03) + 3.0
            for xe in (x0, x1):
                if xe is None:
                    continue
                near = np.abs(P[:, 0] - xe) < reach
                if near.any():                                # it hangs over the end and drips from there
                    ye = float(P[near, 1].max()) - 2.0
                    drip(ctx, t, xe, ye, period=0.55, size=6.5 + 2.5 * min(1.0, lost * 8), to=self.drip_to, col=self.col,
                         t0=self.seed * 0.29, seed=self.seed + 7, nozzle=6.0)
        return P


def _hull(P):
    """the convex hull of the points P (N x 2), counter-clockwise"""
    P = np.unique(np.round(np.asarray(P, float), 3), axis=0)
    if len(P) < 3:
        return P

    def half(pts):
        out = []
        for p in pts:
            while len(out) >= 2 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out
    lo, hi = half(P), half(P[::-1])
    return np.array(lo[:-1] + hi[:-1])


def _chaikin(P, n=2):
    """a closed outline with its corners cut n times (rounder each time)"""
    P = np.asarray(P, float)
    for _ in range(n):
        if len(P) < 3:
            return P
        Q = np.roll(P, -1, axis=0)
        P = np.stack([0.75 * P + 0.25 * Q, 0.25 * P + 0.75 * Q], 1).reshape(-1, 2)
    return P


def _softpos(v, k):
    """a soft max(v, 0): 0 far below, v far above, round within about k"""
    u = np.asarray(v, float) / max(k, 1e-6)
    return np.where(u > 30, u, np.log1p(np.exp(np.clip(u, -40, 30)))) * k


# ---------- the checks (each with a self-test that proves it catches a broken case) ----------
def _mask(draw, w, h):
    """what draw(ctx) covers on a w x h sheet, as an array 0..1"""
    s_ = cairo.ImageSurface(cairo.FORMAT_A8, int(w), int(h))
    ctx = cairo.Context(s_)
    ctx.set_source_rgba(0, 0, 0, 1)
    draw(ctx)
    s_.flush()
    a = np.ndarray((int(h), s_.get_stride()), np.uint8, s_.get_data())[:, :int(w)]
    return a.astype(np.float32) / 255.0


def _drawn_area(fill, t):
    """the area the liquid's body covers when drawn at t (px2), and the area the model says it holds"""
    S_ = fill.surface(t)
    if S_ is None:
        return 0.0, 0.0

    def d(ctx):
        fill._clip_inside(ctx, t, opening=False)
        ctx.new_path(); fill._body_path(ctx, S_); ctx.fill()
        ctx.restore()
    return float(_mask(d, 1920, 1300).sum()), S_['vol']


def _broken_level(P, n, V, lo=None, hi=None, it=40):
    proj = P @ n
    a, b = float(proj.min()), float(proj.max())
    return b - (b - a) * C.clamp(V / max(_area(P), 1e-9))


def volume_problems(tol=0.015, broken=False):
    """a bottle pours into a glass and into a flask: nothing is made or lost on the way (source + in the air + dst
    + spilled stays what it was), and the drawn level holds exactly what landed (within tol of what it holds)"""
    global level
    out = []
    keep = level
    if broken:
        level = _broken_level
    try:
        for kind_, h, x in (('glass', 300, 760), ('flask', 300, 770)):
            def pose(t):
                k = C.smooth(C.lin(t, 0.3, 1.5)) - C.smooth(C.lin(t, 3.4, 4.2))
                a = -2.05 * k
                px, py = 1010 - 40 * k, 600 - 120 * k
                return px - math.sin(a) * 190, py + math.cos(a) * 190, a
            src = Fill('bottle', 380, vol=0.85, col='juice', pose=pose)
            dst = Fill(kind_, h, vol=0.04, col='juice', pose=(x, 980, 0.0))
            p = Pour(src, dst, t0=0.0, t1=4.6, floor=980)
            total0 = p.VS[0] + p.VD[0] + p.SP[0]
            fly = np.array([p.dv[(p.te < T) & (p.land_t > T)].sum() for T in p.T])
            err = np.abs(p.VS + p.VD + p.SP + fly - total0).max()
            if err > 1e-6 * total0:
                out.append(f'{kind_}: {err:.1f} px2 made or lost between the bottle, the air, the {kind_} and the floor')
            landed = float(p.VD[-1] - p.VD[0])
            if landed < 0.4 * dst.V.cap:
                out.append(f'{kind_}: only {landed:.0f} px2 landed in it (the pour missed)')
            for t in (1.0, 1.8, 2.6, 3.4, 5.0):
                got, want = _drawn_area(dst, t)
                if abs(got - dst.vol_at(t)) > tol * dst.V.cap:
                    out.append(f'{kind_} at {t:.1f} s: the drawn liquid covers {got:.0f} px2 but {dst.vol_at(t):.0f} landed')
    finally:
        level = keep
    return out


def spill_problems(cls=None):
    """a knocked-over glass spills: the puddle never passes the table's edges (x1, the front y1) and only grows"""
    cls = cls or Spill
    g = Fill('glass', 180, vol=0.75, col='paint', pose=tip('glass', 180, 125, 425, 0.3, side=1))
    p = Pour(g, None, t0=0.0, t1=3.0, floor=428)
    x1, y1 = 480.0, 486.0
    sp = cls(None, 438, p, col='paint', edges=(None, x1, y1), flat=0.36, spread=2.4, side=-0.25)
    out, last = [], 0.0
    for t in np.arange(0.5, 3.01, 0.25):
        P, _ = sp.outline(float(t))
        if P is None:
            continue
        if P[:, 0].max() > x1 + 0.5 or P[:, 1].max() > y1 + 0.5:
            out.append(f'at {t:.2f} s the puddle reaches x {P[:, 0].max():.0f}, y {P[:, 1].max():.0f}: past the edge '
                       f'({x1:.0f}, {y1:.0f})')
        a = _area(P)
        if a < last * 0.99:
            out.append(f'at {t:.2f} s the puddle shrinks ({last:.0f} to {a:.0f} px2)')
        last = max(last, a)
    return out


class _Unbounded(Spill):
    def outline(self, t):
        e = self.edges
        self.edges = (None, None, None)
        try:
            return Spill.outline(self, t)
        finally:
            self.edges = e


class _Turned(Fill):
    def angle(self, t):
        a = self.at(t)[2]
        return a, 0.0, a


def tilt_problems(cls=None, tol=0.012):
    """a glass, a bottle and a flask tilted up to 60 degrees: the liquid keeps its area and its surface stays level
    with the world (the chord across the walls is flat), whatever the vessel does"""
    cls = cls or Fill
    out = []
    for kind_, v in (('glass', 0.45), ('bottle', 0.5), ('flask', 0.35), ('jar', 0.4)):
        for deg in (0, 20, 40, 60):
            a = math.radians(deg)
            f = cls(kind_, 300, vol=v, col='water', pose=(960, 900, a), meniscus=0.0)
            S_ = f.surface(0.0)
            if S_ is None:
                out.append(f'{kind_} at {deg} deg: no surface')
                continue
            ang = math.degrees(math.atan2(S_['B'][1] - S_['A'][1], S_['B'][0] - S_['A'][0]))
            if abs(ang) > 0.3:
                out.append(f'{kind_} at {deg} deg: the surface leans {ang:.1f} deg (it must stay level)')
            got, want = _drawn_area(f, 0.0)
            if S_['spill'] <= 0 and abs(got - f.vol_at(0.0)) > tol * f.V.cap:
                out.append(f'{kind_} at {deg} deg: drawn {got:.0f} px2, holds {f.vol_at(0.0):.0f}')
    return out


def _falling(rb, e0, tt):
    """the falling drop's radii at tt s after it let go: a wobble from its stretched shape, the same area"""
    e = e0 * math.exp(-tt / 0.09) * math.cos(C.TAU * 9 * tt)
    st_ = 1 + 0.22 * C.clamp((G * tt - 900) / 1400)
    return rb * (1 + e) / math.sqrt(st_), rb / (1 + e) * math.sqrt(st_)


def drop_problems(shape=None, tol=0.02):
    """a drop keeps its area while it swells to a stop, stretches on its neck and falls wobbling (within tol)"""
    shape = shape or hanging
    out = []
    for r, visc in ((12, 1.0), (20, 1.0), (14, 8.0)):
        wn = r * 0.55
        A = 1.18 * math.pi * r * r
        for s_ in np.linspace(0, 1, 11):
            P_, _ = shape(A, float(s_), wn, 0.0, visc)
            got = _area(P_)
            if abs(got - A) > tol * A:
                out.append(f'r {r} visc {visc:g}: at stretch {s_:.1f} the drop is {got:.0f} px2, it was {A:.0f}')
        c = _drop_cycle(r, wn, visc, 1.6)
        rb = math.sqrt(c['A_ball'] / math.pi)
        e0 = math.sqrt(c['rx'] / c['ry']) - 1
        for tt in np.linspace(0, 0.4, 9):
            rx, ry = _falling(rb, e0, float(tt))
            if abs(rx * ry - rb * rb) > tol * rb * rb:
                out.append(f'r {r}: falling at {tt:.2f} s its area is off by {abs(rx * ry / rb / rb - 1):.1%}')
    return out


def _naive_hanging(A, s, wn, y0=0.0, visc=1.0, n=44):
    P_, ball = hanging(A, 0.0, wn, y0, visc, n)
    return P_ * np.array([1.0, 1.0 + 0.8 * s]), ball


def slosh_problems(damp=None):
    """a glass slides 300 px and stops: its surface leans against the start, swings past level after the stop, never
    jumps between two frames, and is still (under 0.3 deg) 3.5 s after it stopped"""
    out = []

    def pose(t):
        return 700 + 300 * C.inout(C.lin(t, 0.2, 0.75)), 900, 0.0
    f = Fill('glass', 300, vol=0.6, col='water', pose=pose)
    if damp is not None:
        f._slosh.damp = damp
    ts = np.arange(0, 6.0, 1 / C.FPS)
    ph = np.degrees([f.angle(float(t))[0] for t in ts])
    if np.abs(ph).max() < 1.5:
        out.append(f'the surface hardly moves ({np.abs(ph).max():.2f} deg): no slosh')
    after = np.abs(ph[(ts > 0.75) & (ts < 2.0)])
    if after.max() < 0.8:
        out.append('the surface does not swing past level after the stop')
    jump = np.abs(np.diff(ph)).max()
    if jump > math.degrees(f._slosh.om * SLOSH_MAX) / C.FPS * 1.3:
        out.append(f'the surface jumps {jump:.1f} deg between two frames')
    late = np.abs(ph[(ts > 4.25) & (ts < 5.25)]).max()
    if late > 0.3:
        out.append(f'still sloshing {late:.2f} deg 3.5 s after the stop')
    return out


def contain_problems(cls=None):
    """nothing of a liquid (its body, surface, foam, bubbles) is drawn outside its vessel: glasses, a bottle and a
    flask, upright, tilted and sloshing"""
    cls = cls or Fill
    out = []
    cases = [('glass', 0.6, (960, 900, 0.0), 'soda'), ('glass', 0.92, (960, 900, 0.5), 'water'),
             ('bottle', 0.7, lambda t: (900 + 260 * C.smooth(C.lin(t, 0, 0.4)), 900, 0.3), 'juice'),
             ('flask', 0.5, (960, 900, -0.4), 'slime'), ('mug', 0.9, (960, 900, 0.2), 'coffee')]
    for kind_, v, pose, col in cases:
        f = cls(kind_, 300, vol=v, col=col, pose=pose, foam=10.0 if col == 'soda' else 0.0)
        for t in (0.3, 0.6):
            S_ = f.surface(t)

            def drawn(ctx):
                f.liquid(ctx, t, S_)
                if col == 'soda':
                    fizz(ctx, t, f, S_=S_)

            def allowed(ctx):
                x, y, a = f.at(t)
                ctx.translate(x, y); ctx.rotate(a)
                ctx.new_path()
                if f.V.opaque:
                    f.V.mouth_path(ctx, 1.5)
                else:
                    _poly(ctx, f.V.inner[::-1]); f.V.mouth_path(ctx, 1.5)
                ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
                ctx.fill_preserve()
                ctx.set_line_width(3.0); ctx.stroke()
            m = _mask(drawn, 1920, 1200)
            ok = _mask(allowed, 1920, 1200)
            bad = (m > 0.06) & (ok < 0.5)
            if bad.sum() > 4:
                out.append(f'{kind_} ({col}) at {t} s: {int(bad.sum())} px of liquid outside the vessel')
    return out


class _Unclipped(Fill):
    def _clip_inside(self, ctx, t, opening=True):
        ctx.save()


SPLASH_CASES = (    # kind, height, vol, liquid, the splash size asked for, the hit off the middle (px)
    ('tall', 560, 0.58, 'soda', 200, 0), ('glass', 300, 0.5, 'water', 140, 30), ('jar', 300, 0.55, 'soda', 90, 0),
    ('mug', 290, 0.9, 'coffee', 90, 0), ('flask', 300, 0.35, 'slime', 80, 0))


def splash_problems(loose=False, tol=4):
    """what lands in a vessel stays in it: the rings lie on the liquid's surface and stop at the walls, and the crown,
    the drops and the jet show only inside the vessel and over its mouth (a tall glass asked for too big a splash, a
    glass hit off its middle, a jar, a mug, a flask; and drips into a glass). loose=True draws the bare rings() and
    splash() at the same spot instead (the self-test: they spread past the walls)"""
    out = []
    t0 = 0.2
    times = [t0 + d for d in (0.03, 0.08, 0.15, 0.25, 0.4, 0.6, 0.9, 1.3)]
    for kind_, h, v, col, size, dx in SPLASH_CASES:
        f = Fill(kind_, h, vol=v, col=col, pose=(960, 960, 0.0))
        S_ = f.surface(0.0)
        x = S_['x'] + dx
        y = f.surface_y(0.0, x, S_)
        top_, bot = S_['lens']

        def lens(ctx):
            _poly(ctx, np.concatenate([top_, bot[::-1]])); ctx.fill_preserve()
            ctx.set_line_width(4.0); ctx.stroke()

        def opening(ctx):
            _poly(ctx, f.opening(0.0)); ctx.fill_preserve()
            ctx.set_line_width(4.0); ctx.stroke()
        ok_r, ok_s = _mask(lens, 1920, 1080), _mask(opening, 1920, 1080)
        worst = {}
        for t in times:
            if loose:
                ring = lambda ctx: rings(ctx, t, t0, x, y, size * 1.7, col=col, n=3, dur=1.5, flat=f.V.view)
                body = lambda ctx: splash(ctx, t, t0, x, y, size, col=col, flat=f.V.view, ring=False)
            else:
                ring = lambda ctx: f.rings(ctx, t, t0, x, r=size * 1.7, dur=1.5, S_=S_)
                body = lambda ctx: f.splash(ctx, t, t0, x, size, S_=S_, ring=False)
            for what, draw, ok in (('rings', ring, ok_r), ('splash', body, ok_s)):
                n = int(((_mask(draw, 1920, 1080) > 0.06) & (ok < 0.5)).sum())
                if n > tol and n > worst.get(what, (0, 0))[0]:
                    worst[what] = (n, t - t0)
        for what, (n, d) in worst.items():
            where = 'off the surface' if what == 'rings' else 'outside the vessel and the air over its mouth'
            out.append(f'{kind_} ({col}, size {size}): {n} px of its {what} {where}, {d:.2f} s after the hit')
    g = Fill('glass', 300, vol=0.6, col='water', pose=(960, 960, 0.0))
    S_ = g.surface(0.0)
    ok = _mask(lambda ctx: (_poly(ctx, g.opening(0.0)), ctx.fill_preserve(), ctx.set_line_width(4.0), ctx.stroke()),
               1920, 1080)
    for t in np.arange(0.1, 1.5, 0.05):
        m = _mask(lambda ctx: drip(ctx, float(t), 960, 420, period=0.7, size=24, to=S_['y'],
                                   into='liquid' if loose else g), 1920, 1080)
        n = int(((m > 0.06) & (ok < 0.5)).sum())
        if n > tol:
            out.append(f'drips into a glass at {t:.2f} s: {n} px of their rings or splash outside it')
            break
    return out


def _loop_cases(k=1.0):
    return [
        ('drip', 1.4, lambda ctx, t, L: drip(ctx, t, 300, 120, period=L, size=12, to=520, t0=0.2)),
        ('puddle', 4.0, lambda ctx, t, L: puddle(ctx, t, 400, 400, 500, rain=5, loop=L, seed=2)),
        ('sea', 6.0, lambda ctx, t, L: sea(ctx, t, 300, loop=L * k, x0=0, x1=800, bottom=600)),
        ('fizz', 4.0, lambda ctx, t, L: fizz(ctx, t, Fill('tall', 300, vol=0.8, col='soda', pose=(400, 560, 0.0)), loop=L)),
        ('steam', 4.0, lambda ctx, t, L: steam(ctx, t, 400, 420, 140, loop=L, col='ink')),
        ('rain', 2.0, lambda ctx, t, L: rain(ctx, t, (0, 0, 800, 600), loop=L, col='ink', seed=4)),
    ]


def loop_problems(k=1.0):
    """what says it loops draws the same picture at t and at t + its loop (within 2 levels of 255)"""
    out = []
    for name, L, fn in _loop_cases(k):
        for t in (0.37, 1.91):
            a = _rgba(lambda ctx: fn(ctx, t, L), 800, 600)
            b = _rgba(lambda ctx: fn(ctx, t + L, L), 800, 600)
            d = int(np.abs(a.astype(int) - b.astype(int)).max())
            if d > 2:
                out.append(f'{name}: {t:.2f} s and {t + L:.2f} s differ by {d} levels (it does not loop)')
    return out


def _rgba(draw, w, h):
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(w), int(h))
    ctx = cairo.Context(s_)
    draw(ctx)
    s_.flush()
    return np.ndarray((int(h), int(w), 4), np.uint8, s_.get_data()).copy()


def check(verbose=True):
    """every check of this module, each with the self-test that proves it catches a broken case; returns the findings"""
    groups = [
        ('VOLUME CHECK', volume_problems(), bool(volume_problems(broken=True)),
         'a level that ignores the vessel\'s profile (linear in height) is no longer caught'),
        ('TILT CHECK', tilt_problems(), bool(tilt_problems(_Turned)), 'a surface that turns with its glass is no longer caught'),
        ('DROP CHECK', drop_problems(), bool(drop_problems(_naive_hanging)), 'a drop stretched without thinning is no longer caught'),
        ('SLOSH CHECK', slosh_problems(), bool(slosh_problems(damp=0.0)), 'a slosh that never dies away is no longer caught'),
        ('CONTAIN CHECK', contain_problems(), bool(contain_problems(_Unclipped)), 'liquid drawn without its vessel\'s clip is no longer caught'),
        ('SPLASH CHECK', splash_problems(), bool(splash_problems(loose=True)), 'rings and a splash that spread past their vessel\'s walls are no longer caught'),
        ('LOOP CHECK', loop_problems(), bool(loop_problems(1.07)), 'a sea whose waves do not close their loop is no longer caught'),
        ('SPILL CHECK', spill_problems(), bool(spill_problems(_Unbounded)), 'a puddle that ignores the table\'s edges is no longer caught'),
    ]
    bad = []
    for name, found, selftest, why in groups:
        if not selftest:
            found = found + [f'self-test: {why}']
        if found and verbose:
            print(name)
            for f_ in found[:12]:
                print('  ' + f_)
        bad += found
    return bad, len(groups)


# ---------- the review sheets ----------
def _cell(draw, t, view, cw, ch):
    """draw(ctx, t) of the scene box view = (x, y, w, h) into a cw x ch picture of its own"""
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(cw), int(ch))
    ctx = cairo.Context(s_)
    x, y, w, h = view
    k = min(cw / w, ch / h)
    ctx.translate((cw - w * k) / 2, (ch - h * k) / 2); ctx.scale(k, k); ctx.translate(-x, -y)
    out = draw(ctx, t)
    return s_, out


def _room(ctx, view, table=None, wall='bg', top=None, front=None, right=None):
    """the sheet's little set: a wall, and a table top from y = table down (its front edge at y = front, its right
    end at x = right, with the floor beyond)"""
    s = _S()
    x, y, w, h = view
    C.rect(ctx, x - 5, y - 5, w + 10, h + 10, s.col(wall) if isinstance(wall, str) else wall)
    if table is not None:
        tc = _scene('wood') if top is None else tone(top)
        tw = (right - x + 5) if right is not None else w + 10
        if right is not None and front is not None:
            C.rect(ctx, x - 5, front + 140, w + 10, y + h + 10 - front - 140, C.mixc(_scene('floor'), s.ink, 0.05))
        C.rect(ctx, x - 5, table, tw, (front or y + h + 5) - table, C.mixc(tc, s.paper, 0.35))
        if front is not None:
            C.rect(ctx, x - 5, front, tw, (140 if right is not None else y + h + 10 - front), C.mixc(tc, s.ink, 0.15))


def _strips():
    """the effects of the sheet: (title, the call, view box, times, draw(ctx, t) -> caption)"""
    S_ = _S()
    out = []

    # 1 a level that rises
    g1 = Fill('glass', 260, vol=lambda t: 0.92 * C.smooth(C.lin(t, 0.0, 3.2)), col='juice', pose=(200, 420, 0.0))

    def rise(ctx, t):
        _room(ctx, (0, 60, 400, 450), table=420)
        g1.draw(ctx, t)
        return f'vol {g1.vol(t):.2f}'
    out.append(('A LEVEL THAT RISES', "Fill('glass', h, vol=lambda t: ..., col='juice')", (0, 60, 400, 450),
                (0.0, 0.45, 0.9, 1.35, 1.8, 2.25, 2.7, 3.3), rise))

    # 2 one volume in every vessel
    kinds = ['glass', 'tall', 'jar', 'bottle', 'flask', 'mug', 'bottle', 'flask']
    tilt = [0, 0, 0, 0, 0, 0, -0.5, 0.4]

    def same(ctx, t):
        i = int(round(t))
        _room(ctx, (0, 60, 400, 450), table=420)
        f = Fill(kinds[i], 280, vol=1.0, col='slime' if i % 2 else 'tea', pose=(200 - 70 * tilt[i], 420, tilt[i]), body='accent')
        low = float(f.world(f.V.outer, 0.0)[:, 1].max())        # tilted, it rests on its lowest corner
        f.pose = _const((200.0 - 70 * tilt[i], 420.0 - (low - 420.0), tilt[i]))
        f.vol = _const(14000.0 / f.V.cap)
        f.draw(ctx, 0.0)
        return f'{kinds[i]}{" leaning" if tilt[i] else ""} {f.vol(0):.0%}'
    out.append(('ONE VOLUME, EIGHT LEVELS', 'the level comes from the vessel\'s own profile; tilted, the surface stays level',
                (0, 60, 400, 450), tuple(float(i) for i in range(8)), same))

    # 3 tilt: the surface stays level, lags and sloshes
    def tpose(t):
        a = 0.75 * (C.smooth(C.lin(t, 0.1, 0.9)) - C.smooth(C.lin(t, 1.6, 2.3)))
        cx, cy = 200, 290                                     # it turns about its middle
        return cx - math.sin(a) * 130, cy + math.cos(a) * 130, a
    g3 = Fill('glass', 260, vol=0.5, col='water', pose=tpose)

    def tilt_(ctx, t):
        _room(ctx, (0, 60, 400, 450))
        g3.draw(ctx, t)
        return f'glass {round(math.degrees(g3.at(t)[2])):d}°, surface {round(math.degrees(g3.angle(t)[0])) + 0:d}°'
    out.append(('TILT: THE SURFACE STAYS LEVEL', "Fill(..., pose=lambda t: (x, y, angle)): it lags a quick turn, swings, settles",
                (0, 60, 400, 450), (0.0, 0.35, 0.6, 0.9, 1.3, 1.8, 2.2, 3.4), tilt_))

    # 4 slide and stop
    def spose(t):
        return 115 + 175 * C.inout(C.lin(t, 0.1, 0.7)), 420, 0.0
    g4 = Fill('glass', 220, vol=0.62, col='lemonade', pose=spose)

    def slide(ctx, t):
        _room(ctx, (0, 60, 400, 450), table=420)
        g4.draw(ctx, t)
        d = round(math.degrees(g4.angle(t)[0]))
        return f'surface {d:+d}°' if d else 'surface level'
    out.append(('SLIDE AND STOP: SLOSH, THEN SETTLE', 'the surface leans against the push, swings past level after the stop and dies away',
                (0, 60, 400, 450), (0.1, 0.3, 0.5, 0.7, 0.85, 1.05, 1.4, 3.6), slide))

    # 5 the pour
    def bpose(t):
        k = C.smooth(C.lin(t, 0.3, 1.5)) - C.smooth(C.lin(t, 3.4, 4.2))
        a = -2.05 * k
        px, py = 1010 - 40 * k, 600 - 120 * k
        return px - math.sin(a) * 190, py + math.cos(a) * 190, a
    src = Fill('bottle', 380, vol=0.85, col='juice', pose=bpose, label='light')
    dst = Fill('glass', 300, vol=0.04, col='juice', pose=(760, 980, 0.0))
    p5 = Pour(src, dst, t0=0.0, t1=4.6, floor=980)

    def pour(ctx, t):
        _room(ctx, (500, 330, 760, 760), table=980)
        p5.draw(ctx, t)
        return f'{src.vol(t):.0%} / {dst.vol(t):.0%} full'
    out.append(('A POUR', 'Pour(bottle, glass, t0, t1): the stream arcs from the lip, thins as it falls, glugs, splashes; its tail falls away',
                (500, 330, 760, 860), (1.0, 1.2, 1.45, 1.8, 2.6, 3.5, 3.85, 4.1), pour))

    # 6 knocked over: a spill that stops at the edge
    gp = tip('glass', 180, 125, 425, 0.3, side=1)
    g6 = Fill('glass', 180, vol=0.75, col='paint', pose=gp)
    p6 = Pour(g6, None, t0=0.0, t1=3.0, floor=428)
    sp6 = Spill(None, 438, p6, col='paint', edges=(None, 480, 486), flat=0.36, spread=2.4, drip_to=626, seed=4, side=-0.25)

    def spill(ctx, t):
        _room(ctx, (20, 60, 560, 630), table=370, front=486, right=480)
        sp6.draw(ctx, t)
        p6.draw(ctx, t)
        return f'spilled {p6.spilled(t) / g6.V.cap:.0%}'
    out.append(('KNOCKED OVER: A SPILL STOPS AT THE EDGE', 'tip(...) + Pour(glass, None, floor=y) + Spill(x, y, pour, edges=...): it spreads, bulges at the edge, drips off',
                (20, 60, 560, 630), (0.3, 0.55, 0.75, 0.9, 1.1, 1.5, 2.1, 2.9), spill))

    # 7 a tap that drips
    def tap(ctx, x, y):
        m = _scene('metal')
        look.block(ctx, lambda: C.rrect(ctx, x - 90, y - 70, 120, 34, 14), m, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - 14, y - 50, 28, 50, 6), C.mixc(m, S_.ink, 0.12), shadow=False)

    def drips(ctx, t):
        _room(ctx, (0, 60, 400, 450), table=420)
        tap(ctx, 200, 130)
        r = drip(ctx, t, 200, 130, period=1.4, size=17, to=420, col='paint', t0=0.0)
        return r['phase']
    out.append(('A TAP THAT DRIPS (LOOP)', 'drip(ctx, t, x, y, period, size, to=floor): swell, neck, let go, fall, splat',
                (0, 60, 400, 450), (0.2, 0.6, 0.95, 1.18, 1.3, 1.36, 1.45, 1.62), drips))

    # 8 drops into a full glass
    g8 = Fill('jar', 230, vol=0.7, col='water', pose=(200, 470, 0.0))
    sy8 = g8.surface(0.0)['y']
    t8 = drip_times(0.0, 1.4, 130, sy8, 14, 3.0)[0]            # the first landing: the moments round it

    def drips2(ctx, t):
        _room(ctx, (0, 60, 400, 450), table=470)
        tap(ctx, 200, 130)
        S2 = g8.surface(t)
        g8.back(ctx, t); g8.liquid(ctx, t, S2)
        drip(ctx, t, 200, 130, period=1.4, size=14, to=sy8, into='liquid', col='water', t0=0.0)
        g8.front(ctx, t)
        d = t - t8
        return 'falls' if d < 0 else f'+{d * 1000:.0f} ms'
    out.append(('DROPS INTO LIQUID', "drip(..., into='liquid'): a small crown, a jet, rings (drip_times gives the landings)",
                (0, 60, 400, 450), tuple(t8 + d for d in (-0.12, -0.03, 0.02, 0.06, 0.1, 0.16, 0.26, 0.5)), drips2))

    # 9 something dropped in: splash, bob, rings
    g9 = Fill('jar', 300, vol=0.55, col='soda', pose=(200, 500, 0.0))
    S9 = g9.surface(0.0)
    hit = 0.5
    cube = 54

    def ice(ctx, t):
        _room(ctx, (0, 60, 400, 480), table=500)
        st = drop_in(t, hit, 200, 300, S9['y'], size=cube, floats=0.15)
        g9.vol = _const(0.55 + st['wet'] * cube * cube * 0.85 / g9.V.cap)
        S2 = g9.surface(t)
        g9.back(ctx, t); g9.liquid(ctx, t, S2)

        def cube_(c2):
            with C.at(c2, st['x'], st['y'], rot=st['rot']):
                look.block(c2, lambda: C.rrect(c2, -cube / 2, -cube / 2, cube, cube, 10), C.alpha(C.mixc(S_.paper, _scene('sky'), 0.3), 0.85), shadow=False)
                C.rect(c2, -cube * 0.3, -cube * 0.3, cube * 0.22, cube * 0.5, C.alpha(S_.paper, 0.7), 4)
        cube_(ctx)
        with g9.inside(ctx, t, S2):
            fizz(ctx, t, g9, S_=S2)
        g9.splash(ctx, t, hit, 200, 90, seed=2, S_=S2)
        g9.front(ctx, t)
        return st['phase']
    out.append(('SOMETHING DROPPED IN', 'drop_in(t, t_hit, x, height, surface) + Fill.splash(...): crown, drops, jet, rings, all in the jar; it bobs; the level rises',
                (0, 60, 400, 480), (0.3, 0.5, 0.54, 0.6, 0.68, 0.8, 1.0, 1.8), ice))

    # 10 rain on a puddle
    def rainy(ctx, t):
        _room(ctx, (0, 60, 400, 450), wall=C.mixc(S_.ink, S_.bg, 0.3))
        C.rect(ctx, -5, 330, 410, 200, C.mixc(S_.ink, S_.muted, 0.45))
        rain(ctx, t, (0, 60, 400, 290), rate=30, loop=4.0, ln=50, w=2.0, a=0.35, seed=3)
        puddle(ctx, t, 200, 410, 340, rain=7.0, loop=4.0, seed=2)
        return f'{t / 4.0:.0%} of the loop'
    out.append(('RAIN ON A PUDDLE (LOOP)', 'rain(ctx, t, box) + puddle(ctx, t, x, y, w, rain=drops a second, loop=4): each drop a fleck and rings',
                (0, 60, 400, 450), tuple(0.5 * i for i in range(8)), rainy))

    # 11 the sea
    def sea_(ctx, t):
        _room(ctx, (0, 60, 400, 450), wall=C.mixc(S_.paper, _scene('sky'), 0.6))
        sea(ctx, t, 270, amp=20, layers=3, loop=6.0, x0=-20, x1=420, bottom=520)
        return f'{t / 6.0:.0%} of the loop'
    out.append(('THE SEA (LOOP)', 'sea(ctx, t, y, amp, layers=3, loop=6): trochoid waves, far bands paler; layers=1 for a pool',
                (0, 60, 400, 450), tuple(0.75 * i for i in range(8)), sea_))

    # 12 fizz and foam
    g12 = Fill('tall', 300, vol=0.72, col='soda', pose=(200, 470, 0.0), foam=lambda t: 24 * math.exp(-t / 1.6) + 3)

    def fz(ctx, t):
        _room(ctx, (0, 60, 400, 450), table=470)
        g12.draw(ctx, t, between=lambda c2, tt, S2: fizz(c2, tt, g12, S_=S2))
        return f'foam {g12.foam(t):.0f} px'
    out.append(('FIZZ AND FOAM (LOOP)', "fizz(ctx, t, fill): bubbles leave spots on the glass, speed up, pop; Fill(foam=px) a head",
                (0, 60, 400, 450), tuple(0.5 * i for i in range(8)), fz))

    # 13 steam
    m13 = Fill('mug', 170, vol=0.94, col='coffee', pose=(200, 470, 0.0), body='primary')

    def st(ctx, t):
        _room(ctx, (0, 60, 400, 450), table=470)
        m13.draw(ctx, t)
        steam(ctx, t, 200, 470 - 170 + 6, 130, h=190, col='light' if _lum(S_.bg) < 0.5 else 'muted', a=0.6)
        return f'{t / 4.0:.0%} of the loop'
    out.append(('STEAM (LOOP)', 'steam(ctx, t, x, y, w, loop=4): soft curls that rise, widen and fade', (0, 60, 400, 450),
                tuple(0.5 * i for i in range(8)), st))
    return out


def sheet(path, brand=None, only=None, cw=240, ch=270):
    """the review sheet: one strip of eight moments per effect, each named with the call that makes it"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    s = _S()
    strips = _strips()
    if only:
        strips = [st for i, st in enumerate(strips) if i in only]
    head, foot = 44, 26
    rh = head + ch + foot
    W = cw * 8
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, rh * len(strips))
    ctx = cairo.Context(surf)
    C.rect(ctx, 0, 0, W, rh * len(strips), C.mixc(s.bg, s.paper, 0.5))
    for r, (title, call, view, times, fn) in enumerate(strips):
        y0 = r * rh
        C.rect(ctx, 0, y0, W, head, s.ink)
        tw = C.text(ctx, title, 14, y0 + 29, 19, s.paper, 'display', 'l')
        C.text(ctx, call, 14 + tw + 18, y0 + 28, 13, C.mixc(s.paper, s.ink, 0.3), 'mono', 'l')
        for i, t in enumerate(times):
            cell, cap = _cell(fn, t, view, cw, ch)
            ctx.set_source_surface(cell, i * cw, y0 + head); ctx.paint()
            C.text(ctx, f't {t:.2f}' + (f'  {cap}' if cap else ''), i * cw + 8, y0 + head + ch + 18, 12, s.ink, 'text', 'l')
            C.rect(ctx, i * cw + cw - 1, y0 + head, 1, ch + foot, C.alpha(s.ink, 0.25))
    surf.write_to_png(path)
    return path


def timings(n=4):
    """ms per call at 1080p of the main drawings (and to make a pour), on a scratch canvas"""
    import time
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 1080)
    ctx = cairo.Context(s_)
    f = Fill('glass', 300, vol=0.6, col='water', pose=lambda t: (900 + 100 * math.sin(t), 900, 0.2 * math.sin(t * 1.3)))
    t0 = time.perf_counter(); p = None
    for _ in range(n):
        src = Fill('bottle', 380, vol=0.85, col='juice', pose=lambda t: (1100, 500, -1.5 * C.smooth(C.lin(t, 0, 1))))
        p = Pour(src, Fill('glass', 300, vol=0.1, pose=(900, 980, 0.0)), t0=0.0, t1=3.0, floor=980)
    out = [('Pour(...) made, 3 s', (time.perf_counter() - t0) / n * 1000)]
    cases = [
        ('Fill.draw (moving glass)', lambda t: f.draw(ctx, t)),
        ('Pour.draw', lambda t: p.draw(ctx, 1.0 + t)),
        ('drip', lambda t: drip(ctx, t, 500, 200, to=700)),
        ('splash', lambda t: splash(ctx, t, 0.0, 600, 700, 120)),
        ('puddle (rain 5)', lambda t: puddle(ctx, t, 900, 800, 600, rain=5)),
        ('sea (3 layers)', lambda t: sea(ctx, t, 600)),
        ('fizz', lambda t: fizz(ctx, t, f)),
        ('steam', lambda t: steam(ctx, t, 900, 500, 140)),
    ]
    for name, fn in cases:
        t0 = time.perf_counter()
        for i in range(n):
            fn(0.1 + i * 0.13)
        out.append((name, (time.perf_counter() - t0) / n * 1000))
    return out


def main():
    """the command line: write the sheets, run the checks, print the ms per call, exit 1 on a finding"""
    import argparse, sys
    ap = argparse.ArgumentParser(description='liquids: review sheets, checks and timings')
    ap.add_argument('out', nargs='?', help='write the sheet here (and <name>-<style>.png in a few looks)')
    ap.add_argument('--brand', help='brand.json to draw the main sheet in (default: examples/blank)')
    ap.add_argument('--only', help='only these strips, e.g. 0,4,5')
    ap.add_argument('--styles', default='sticker:examples/kerfuffle/brand.json,chalkboard:styles/chalkboard/brand.json,'
                    'flat-vector:styles/flat-vector/brand.json', help='name:brand pairs for the style sheets ("" for none)')
    ap.add_argument('--no-time', action='store_true')
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    only = [int(v) for v in a.only.split(',')] if a.only else None
    if a.out:
        print(sheet(a.out, a.brand, only))
        base, ext = os.path.splitext(a.out)
        for pair in [p for p in a.styles.split(',') if p]:
            name, b = pair.split(':')
            print(sheet(f'{base}-{name}{ext}', os.path.join(root, b), only or [0, 2, 4, 5, 8, 11, 12]))
    style.load(a.brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    bad, n = check()
    if not a.no_time:
        print('ms per call at 1920x1080')
        for name, ms in timings():
            print(f'  {name:32s} {ms:7.1f}')
    print(f'liquid: {len(bad)} finding{"" if len(bad) == 1 else "s"} ({n} checks, each with its self-test)')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
