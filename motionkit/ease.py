"""Easing and paths: HOW a thing gets from here to there. Every function maps 0..1 to 0..1 (some pass 1 on the way).

`core` keeps the handful a film uses every day (smooth, out_cubic, in_cubic, inout, out_back, out_elastic). This is
the full set, and the tools built on it:

    from motionkit import ease
    k = ease.out_expo(C.lin(t, t0, t0 + 0.5))          # the curve families: quad cubic quart quint expo circ sine back
    k = ease.SNAP(x)                                    # named curves for interface motion (cubic-bezier)
    k = ease.spring(6, 0.35)(x)                         # a spring that overshoots and settles: frequency, damping
    v = ease.Keys([(0, 0), (1, 300, ease.out_back), (2.5, 120)]).at(t)     # a value keyed in time
    x, y, ang = ease.Path([(200, 800), (700, 300), (1500, 700)]).at(k)     # a smooth path through points
    x, y = ease.arc((300, 800), (1500, 800), k, lift=260)                  # from a to b on an arc, not a line

Which one (the short guide; docs/CRAFT.md has the long one):
- a thing arriving: an `out_` curve (fast, then it settles). `out_cubic` is the default, `out_expo` is snappier,
  `out_back` overshoots a little: friendly, for cards and stickers.
- a thing leaving: an `in_` curve (it gathers speed and is gone). Leaving is shorter than arriving.
- a thing moving from one place on screen to another: `inout_` (it starts and stops). Never linear: only a clock
  hand, a scroll and a conveyor move at one speed.
- a camera: `inout_sine` or `inout_cubic` over seconds.
- `out_bounce` and `out_elastic` are for objects (a ball, a jelly, a sign on a spring). Never for a person, and
  never repeated on the beat (RULES, Motion: sway, never bounce).
"""
import math
from . import core as C


# ---------- the families ----------
def _in(p):
    return lambda x: C.clamp(x) ** p

def _out(p):
    return lambda x: 1 - (1 - C.clamp(x)) ** p

def _inout(p):
    def f(x):
        x = C.clamp(x)
        return 0.5 * (2 * x) ** p if x < 0.5 else 1 - 0.5 * (2 - 2 * x) ** p
    return f


def linear(x):
    """no easing: one speed from start to end (a clock hand, a scroll; almost never anything else)"""
    return C.clamp(x)

def in_quad(x):
    """starts slow, gentle (power 2)"""
    return _in(2)(x)

def out_quad(x):
    """ends slow, gentle (power 2)"""
    return _out(2)(x)

def inout_quad(x):
    """slow at both ends, gentle (power 2)"""
    return _inout(2)(x)

def in_cubic(x):
    """starts slow (power 3): the default way to leave"""
    return _in(3)(x)

def out_cubic(x):
    """ends slow (power 3): the default way to arrive"""
    return _out(3)(x)

def inout_cubic(x):
    """slow at both ends (power 3): the default way to move across the screen"""
    return _inout(3)(x)

def in_quart(x):
    """starts slow, stronger (power 4)"""
    return _in(4)(x)

def out_quart(x):
    """ends slow, stronger (power 4)"""
    return _out(4)(x)

def inout_quart(x):
    """slow at both ends, stronger (power 4)"""
    return _inout(4)(x)

def in_quint(x):
    """starts very slow (power 5)"""
    return _in(5)(x)

def out_quint(x):
    """ends very slow (power 5): a long, soft landing"""
    return _out(5)(x)

def inout_quint(x):
    """very slow at both ends (power 5): a heavy thing"""
    return _inout(5)(x)

def in_expo(x):
    """nothing, then all at once: a launch"""
    x = C.clamp(x)
    return 0.0 if x <= 0 else (2 ** (10 * x - 10) - 2 ** -10) / (1 - 2 ** -10)

def out_expo(x):
    """most of the way in the first quarter, then a long settle: snappy interface motion"""
    return 1 - in_expo(1 - x)

def inout_expo(x):
    """a snap through the middle"""
    x = C.clamp(x)
    return 0.5 * in_expo(2 * x) if x < 0.5 else 1 - 0.5 * in_expo(2 - 2 * x)

def in_circ(x):
    """a quarter circle: slow, then a sudden end"""
    return 1 - math.sqrt(1 - C.clamp(x) ** 2)

def out_circ(x):
    """a quarter circle: a sudden start, then slow"""
    return math.sqrt(1 - (C.clamp(x) - 1) ** 2)

def inout_circ(x):
    """two quarter circles: a hard snap through the middle"""
    x = C.clamp(x)
    return 0.5 * in_circ(2 * x) if x < 0.5 else 1 - 0.5 * in_circ(2 - 2 * x)

def in_sine(x):
    """the softest start"""
    return 1 - math.cos(C.clamp(x) * math.pi / 2)

def out_sine(x):
    """the softest landing"""
    return math.sin(C.clamp(x) * math.pi / 2)

def inout_sine(x):
    """the softest there-and-stop: slow camera moves, drifting things"""
    return 0.5 - 0.5 * math.cos(C.clamp(x) * math.pi)

def in_back(x, s=1.7):
    """pulls back first, then goes: an anticipation in one curve"""
    x = C.clamp(x)
    return x * x * ((s + 1) * x - s)

def out_back(x, s=1.7):
    """overshoots a little and comes back: friendly arrivals (cards, stickers, buttons)"""
    return 1 - in_back(1 - x, s)

def inout_back(x, s=1.7):
    """pulls back, goes, overshoots, settles"""
    x = C.clamp(x)
    return 0.5 * in_back(2 * x, s * 1.5) if x < 0.5 else 1 - 0.5 * in_back(2 - 2 * x, s * 1.5)

def out_elastic(x, f=3.0, damp=6.0):
    """shoots past and rings like a spring: a sign on a spring, a jelly. f = swings, damp = how fast they die"""
    x = C.clamp(x)
    if x in (0.0, 1.0):
        return x
    return 1 - math.exp(-damp * x) * math.cos(C.TAU * f * x) * (1 - x)

def out_bounce(x, bounces=3, keep=0.45):
    """a dropped thing: it hits the ground and bounces lower each time. For a ball or a box, never a person, and
    never on the beat. bounces = how many after the first hit; keep = the share of height each bounce keeps"""
    x = C.clamp(x)
    # the fall takes time 1, bounce i takes 2 * sqrt(keep ** i): scale so that everything fits in 0..1
    spans = [1.0] + [2 * math.sqrt(keep ** i) for i in range(1, bounces + 1)]
    total = sum(spans)
    u = x * total
    if u <= 1:
        return u * u
    u -= 1
    for i in range(1, bounces + 1):
        if u <= spans[i]:
            h = keep ** i
            v = u / spans[i] * 2 - 1                    # -1..1 across this bounce
            return 1 - h * (1 - v * v)
        u -= spans[i]
    return 1.0


def steps(n):
    """a curve that moves in n jumps (a tick, a stop-motion move, a counter). Returns the function"""
    return lambda x: min(1.0, math.floor(C.clamp(x) * n + 1e-9) / n)


def bezier(x1, y1, x2, y2):
    """a CSS cubic-bezier(x1, y1, x2, y2) curve as a function: copy a curve from any design tool"""
    def bx(u):
        return 3 * (1 - u) ** 2 * u * x1 + 3 * (1 - u) * u * u * x2 + u ** 3

    def by(u):
        return 3 * (1 - u) ** 2 * u * y1 + 3 * (1 - u) * u * u * y2 + u ** 3

    def f(x):
        x = C.clamp(x)
        lo, hi = 0.0, 1.0
        for _ in range(28):                              # bisection: x(u) is monotonic for x1, x2 in 0..1
            mid = (lo + hi) / 2
            if bx(mid) < x:
                lo = mid
            else:
                hi = mid
        return by((lo + hi) / 2)
    return f


STANDARD = bezier(0.2, 0.0, 0.0, 1.0)
"""interface motion: a thing that moves from one place on screen to another (quick start, long settle)"""
ENTER = bezier(0.05, 0.7, 0.1, 1.0)
"""interface motion: a thing that comes onto the screen (already fast, a long soft landing)"""
EXIT = bezier(0.3, 0.0, 0.8, 0.15)
"""interface motion: a thing that leaves the screen (it gathers speed and is gone)"""
SNAP = bezier(0.16, 1.0, 0.3, 1.0)
"""a very quick arrival with a long tail: toasts, menus, tooltips"""
SWIFT = bezier(0.55, 0.0, 0.1, 1.0)
"""a firm there-and-stop: panels, tabs, a card changing place"""


def spring(f=5.0, damping=0.4, span=1.0):
    """a damped spring from 0 to 1 as a function of 0..1: f = swings across the span, damping 0..1 (0.2 wobbly, 0.4
    lively, 0.7 one small overshoot, 1 none). It is at 1 by the end of the span, whatever the settings."""
    def f_(x):
        x = C.clamp(x)
        if x >= 1:
            return 1.0
        w = C.TAU * f / span
        if damping >= 1:
            v = 1 - math.exp(-w * x) * (1 + w * x)
        else:
            wd = w * math.sqrt(1 - damping * damping)
            v = 1 - math.exp(-damping * w * x) * (math.cos(wd * x) + damping * w / wd * math.sin(wd * x))
        return v + (1 - v) * C.smooth(C.lin(x, 0.8, 1.0))      # whatever is left is eased away at the end
    return f_


# ---------- building curves from curves ----------
def reverse(fn):
    """the same curve run backwards (an `out_` becomes its `in_`)"""
    return lambda x: 1 - fn(1 - x)

def mirror(fn):
    """there and back: 0 -> 1 at the middle -> 0, each half on fn (a glance, a nudge, a press)"""
    return lambda x: fn(C.clamp(x) * 2) if x < 0.5 else fn(2 - C.clamp(x) * 2)

def mixed(f1, f2, w=0.5):
    """a blend of two curves (w = the share of the second)"""
    return lambda x: f1(x) * (1 - w) + f2(x) * w

def chain(*parts):
    """curves one after another: chain((0.3, in_back), (0.7, out_bounce)) spends 30 % of the time on the first half
    of the way and 70 % on the second. Each part covers an equal share of the distance"""
    total = sum(p[0] for p in parts)
    n = len(parts)

    def f(x):
        x = C.clamp(x) * total
        for i, (span, fn) in enumerate(parts):
            if x <= span or i == n - 1:
                return (i + fn(x / span)) / n
            x -= span
    return f


def _mix(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(_mix(x, y, k) for x, y in zip(a, b))
    return a + (b - a) * k


class Keys:
    """a value keyed in time: Keys([(t, value), (t, value, ease), ...]).at(t). A value is a number or a tuple (a
    point, a colour, a camera view); each key's ease shapes the move INTO it (default inout_cubic). Before the first
    key and after the last, the value holds."""
    def __init__(self, keys):
        self.keys = sorted(((k[0], k[1], k[2] if len(k) > 2 else inout_cubic) for k in keys), key=lambda k: k[0])
        assert self.keys, 'Keys needs at least one (t, value)'

    def at(self, t):
        """the value at second t"""
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        if t >= ks[-1][0]:
            return ks[-1][1]
        for a, b in zip(ks, ks[1:]):
            if a[0] <= t < b[0]:
                return _mix(a[1], b[1], b[2](C.lin(t, a[0], b[0])))

    def span(self):
        """(first, last) key time"""
        return self.keys[0][0], self.keys[-1][0]


class Path:
    """a smooth path through points (a Catmull-Rom spline), walked at an even speed: Path(pts).at(k) -> (x, y, angle)
    for k 0..1 of its length. Ease k for the timing; the angle turns a thing along its way (a plane, an arrow, a
    car). closed=True joins the end to the start."""
    def __init__(self, pts, closed=False, samples=24):
        pts = [tuple(p) for p in pts]
        assert len(pts) >= 2, 'a path needs at least two points'
        self.closed = closed
        ext = ([pts[-1]] + pts + pts[:2]) if closed else ([pts[0]] + pts + [pts[-1]])
        segs = len(pts) if closed else len(pts) - 1
        self.pts = []
        for i in range(segs):
            p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
            for j in range(samples):
                u = j / samples
                self.pts.append(tuple(0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u ** 3)
                                      for a, b, c, d in zip(p0, p1, p2, p3)))
        self.pts.append(pts[0] if closed else pts[-1])
        self.cum = [0.0]
        for p, q in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.hypot(q[0] - p[0], q[1] - p[1]))
        self.length = self.cum[-1]

    def at(self, k):
        """(x, y, angle) at the share k of the path's length"""
        k = k % 1.0 if self.closed and not 0 <= k <= 1 else C.clamp(k)
        want = k * self.length
        lo, hi = 0, len(self.cum) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.cum[mid] <= want:
                lo = mid
            else:
                hi = mid
        p, q = self.pts[lo], self.pts[hi]
        L = self.cum[hi] - self.cum[lo]
        f = (want - self.cum[lo]) / L if L > 1e-9 else 0.0
        return p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, math.atan2(q[1] - p[1], q[0] - p[0])

    def trace(self, ctx, k0=0.0, k1=1.0, n=80):
        """add the part of the path from k0 to k1 to the current cairo path (stroke it: a route that draws itself)"""
        for i in range(n + 1):
            x, y, _ = self.at(k0 + (k1 - k0) * i / n)
            (ctx.move_to if i == 0 else ctx.line_to)(x, y)


def arc(a, b, k, lift=200.0):
    """from a to b on an arc instead of a straight line (living things move in arcs): (x, y) at the share k. lift =
    px the middle of the way rises above the straight line (negative: it dips)"""
    k = C.clamp(k)
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy) or 1.0
    h = 4 * lift * k * (1 - k)
    nx, ny = dy / L, -dx / L                             # the normal that points up for a move to the right
    if ny > 0:
        nx, ny = -nx, -ny
    return a[0] + dx * k + nx * h, a[1] + dy * k + ny * h


ALL = {n: f for n, f in list(globals().items()) if callable(f) and (n.startswith(('in_', 'out_', 'inout_')) or n == 'linear')}
"""every plain curve by name ('out_expo': fn), for a sheet or a lookup from a storyboard"""
