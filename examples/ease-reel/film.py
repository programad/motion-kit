"""EASE REEL: the curves of motionkit/ease.py side by side, each named, with its graph. A demo and review film.

    python -m motionkit.render examples/ease-reel/film.py --check
    python -m motionkit.render examples/ease-reel/film.py --sheet out/ease-sheet.png
    python -m motionkit.render examples/ease-reel/film.py --out out/ease-reel.mp4 --max-mb 10

Two bars of the music bed per shot: every dot makes the same trip in the same time, there and back, so the only
difference on screen is the curve. The last shot shows paths, arcs and keyed values.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx, ease as E
from motionkit.timing import Track
from motionkit import transitions as tr

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
LEN = 2 * BAR
BED = dict(mood='bright', bpm=80, seed=5)   # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
X0, X1 = 520, 1200                          # the trip every dot makes
COLS = ('accent', 'secondary', 'primary', 'soft', 'paper', 'accent')


def shot(title):
    """add the function as the next shot, two bars long, with a heading"""
    def put(fn):
        t0 = len(SHOTS) * LEN

        def run(ctx, t, fn=fn, t0=t0):
            look.backdrop(ctx, t, 'bg')
            amb.bokeh(ctx, t, 9, seed=int(t0) + 1, col='soft', alpha=0.10, speed=26)
            amb.specks(ctx, t, 44, seed=3, col='soft', speed=(30, 80))
            vfx.streaks(ctx, t, 16, 'panel', angle=-0.1, seed=int(t0) + 2, speed=1500, lw=(6, 16), a=0.9)
            fn(ctx, t, t - t0)
            look.label(ctx, title, 96, 104, 34, col='paper', fname='display', align='l')
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + LEN, run))
        return fn
    return put


def trip(lt):
    """0..1 raw progress of the trip out (the first bar) and 1..0 of the trip back (the second)"""
    return C.lin(lt, 0.25, 1.75), C.lin(lt, 3.25, 4.75)


def rows(ctx, lt, curves):
    """one row per curve: its name, a track, the dot on its trip, and the curve's graph with a marker on it"""
    go, back = trip(lt)
    n = len(curves)
    for i, (name, fn) in enumerate(curves):
        y = 230 + i * (700 / n) + (700 / n) / 2 - 60
        col = S.col(COLS[i % len(COLS)])
        k = fn(go) - fn(back)
        look.label(ctx, name, 96, y + 12, 26, col='paper', fname='mono', align='l')
        C.line(ctx, [(X0, y), (X1, y)], C.alpha(S.paper, 0.12), 6)
        for xx in (X0, X1):
            C.circle(ctx, xx, y, 9, C.alpha(S.paper, 0.3))
        x = C.mix(X0, X1, k)
        vfx.ribbon(ctx, lambda u, fn=fn: (C.mix(X0, X1, fn(C.lin(u - (t_ - lt), 0.25, 1.75)) - fn(C.lin(u - (t_ - lt), 3.25, 4.75))), y), t_, COLS[i % len(COLS)], w=30, length=0.16)
        C.circle(ctx, x, y, 26, col)
        gx, gy, gw, gh = 1500, y - 44, 300, 88           # the graph: time across, value up
        C.rect(ctx, gx - 14, gy - 22, gw + 28, gh + 44, S.col('panel'), 14)
        pts = [(gx + gw * j / 60, gy + gh - gh * fn(j / 60)) for j in range(61)]
        C.line(ctx, pts, C.alpha(col, 0.9), 4)
        u = go if lt < 2.5 else 1 - back
        C.circle(ctx, gx + gw * u, gy + gh - gh * fn(u), 8, S.paper)


t_ = 0.0


@shot('ARRIVING: THE OUT CURVES')
def arrive(ctx, t, lt):
    """fast first, then it settles: from the softest landing to the snappiest"""
    global t_; t_ = t
    rows(ctx, lt, [('out_sine', E.out_sine), ('out_quad', E.out_quad), ('out_cubic', E.out_cubic), ('out_quint', E.out_quint),
                   ('out_expo', E.out_expo), ('out_back', E.out_back)])


@shot('LEAVING AND CROSSING: IN, IN-OUT')
def cross(ctx, t, lt):
    """it gathers speed and is gone; or it starts and stops"""
    global t_; t_ = t
    rows(ctx, lt, [('in_cubic', E.in_cubic), ('in_expo', E.in_expo), ('in_back', E.in_back), ('inout_sine', E.inout_sine),
                   ('inout_cubic', E.inout_cubic), ('inout_expo', E.inout_expo)])


SPRING = E.spring(4, 0.3)
CHAIN = E.chain((0.45, E.in_back), (0.55, E.out_back))


@shot('WITH CHARACTER: SPRING, BOUNCE, STEPS')
def character(ctx, t, lt):
    """curves that say what the thing is made of"""
    global t_; t_ = t
    rows(ctx, lt, [('out_elastic', E.out_elastic), ('out_bounce', E.out_bounce), ('spring(4, 0.3)', SPRING), ('SNAP', E.SNAP),
                   ('steps(6)', E.steps(6)), ('chain(...)', CHAIN)])


ROUTE = E.Path([(240, 760), (520, 330), (860, 640), (1180, 300), (1500, 560), (1700, 300)])
SIZE = E.Keys([(0.3, 18), (1.6, 46, E.out_back), (3.2, 24), (4.6, 60, E.out_elastic), (5.6, 30)])
TINT = E.Keys([(0.3, S.accent), (2.4, S.secondary), (4.4, S.primary), (5.6, S.accent)])


@shot('PATHS, ARCS AND KEYS')
def paths(ctx, t, lt):
    """a route that draws itself with a thing turning along it, an arc against a straight line, a keyed size and colour"""
    t0 = t - lt
    k = E.inout_cubic(C.lin(lt, 0.2, 4.6))
    ctx.new_path(); ROUTE.trace(ctx, 0.0, 1.0)
    C.stroke(ctx, C.alpha(S.paper, 0.10), 8)
    if k > 0.002:
        ctx.new_path(); ROUTE.trace(ctx, 0.0, k)
        C.stroke(ctx, S.secondary, 8)
    x, y, ang = ROUTE.at(k)
    with C.at(ctx, x, y, rot=ang):                         # an arrow that turns along its way
        C.poly(ctx, [(34, 0), (-22, -24), (-10, 0), (-22, 24)]); C.fill(ctx, S.paper)
    look.pill(ctx, 'ease.Path', 420, 880, 26, fill='paper', col='ink', fname='mono', shadow=False, tag='label path')

    a, b = (760, 900), (1160, 900)
    go = E.inout_cubic(C.lin(lt, 0.6, 1.8)) - E.inout_cubic(C.lin(lt, 3.4, 4.6))
    C.line(ctx, [a, b], C.alpha(S.paper, 0.12), 6)
    ax, ay = E.arc(a, b, go, lift=170)
    C.circle(ctx, C.mix(a[0], b[0], go), a[1], 14, C.alpha(S.paper, 0.35))       # the straight way, for comparison
    vfx.ribbon(ctx, lambda u: E.arc(a, b, E.inout_cubic(C.lin(u - t0, 0.6, 1.8)) - E.inout_cubic(C.lin(u - t0, 3.4, 4.6)), lift=170), t, 'accent', w=26, length=0.2)
    C.circle(ctx, ax, ay, 22, S.accent)
    look.pill(ctx, 'ease.arc', 960, 968, 26, fill='paper', col='ink', fname='mono', shadow=False, tag='label arc')

    C.circle(ctx, 1560, 860, SIZE.at(lt), TINT.at(lt))
    look.pill(ctx, 'ease.Keys', 1560, 968, 26, fill='paper', col='ink', fname='mono', shadow=False, tag='label keys')


DUR = len(SHOTS) * LEN
TRACK = Track(**music.grid(DUR, 'bright', 80))

# the sheet turns a page to the curves with character (a film over 20 s has a designed seam)
SEAMS = {2 * LEN: tr.page()}


def post(fr, t):
    return fx.vignette(fr, 0.16)

FORENSICS = [(12.0, 18.0, 'the steps(6) row moves in jumps: that is the curve it shows')]
