"""LIQUID REEL: the liquids of motionkit/liquid.py, one effect a shot, each named on screen. A demo and review film.

    python -m motionkit.storyboard examples/liquid-reel/storyboard.csv --film examples/liquid-reel/film.py
    python -m motionkit.render examples/liquid-reel/film.py --check
    python -m motionkit.pace examples/liquid-reel/film.py
    python -m motionkit.render examples/liquid-reel/film.py --sheet out/liquid/reel-sheet.png
    python -m motionkit.preview examples/liquid-reel/film.py --out out/liquid
    python examples/liquid-reel/film.py --tune-jug        # finds JUG_TILT and JUG_AIM again (about a minute)

A cat that cannot take its eyes off a drip. It watches the tap drip into the sink and into a glass, watches juice
poured, and flinches when the glass is slid to a stop right under its nose. Meanwhile the water grows: ice into soda,
sugar into coffee, one jug shared out into four shapes, rain on a puddle, the sea, where the cat head-butts a corked
bottle off a pier. Back on the counter the cat looks at the glass, looks at us, and nudges it over the same way: the
juice runs to the edge and drips off it, drip, drip, like the tap, and the title fills up with every drop. Every shot is one or two bars of the music bed; drops, splashes and stops
land on its beats.
"""
import math, os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, depth, amb, kinetic as K, animals as A
from motionkit import liquid as Q, transitions as tr
from motionkit import buildings as B
from motionkit.timing import Track

S = style.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand.json'))
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=7)  # a bright bed made in code (docs/RULES.md, Music beds)
SHOTS, TITLES, NAMES, CUES = [], [], {}, []


# ---------- the labels: a heading and the names at work, drawn over the seams (overlay), never through them ----------
def shot(title, bars):
    """add the function as the next shot, `bars` bars long; what it returns is the row of names at its foot"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0
        i = len(SHOTS)

        def run(ctx, t, fn=fn, t0=t0, i=i):
            NAMES[i] = fn(ctx, t, t - t0, t0)
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + bars * BAR, run))
        TITLES.append(title)
        return fn
    return put


def tags(ctx, title, names, a=1.0):
    """the shot's heading, and the names of the functions at work in a row at the foot, at opacity a"""
    w, _ = C.pill_size(title, 34, 'display')
    look.pill(ctx, title, 96 + w / 2, 100, 34, fill=C.alpha(S.ink, a), col=C.alpha(S.paper, a), fname='display',
              shadow=False, tag='heading')
    x = 96
    for i, n in enumerate(names or ()):
        w, _ = C.pill_size(n, 27, 'mono')
        look.pill(ctx, n, x + w / 2, 1000, 27, fill=C.alpha(S.paper, a), col=C.alpha(S.ink, a), fname='mono',
                  shadow=False, tag=f'name {i}')
        x += w + 18


def _label_k(i, t):
    """how much of shot i's labels shows at t: they go before a seam starts and come back after it ends (a plain
    cut just swaps them), so two headings never cross-fade in one place"""
    t0, t1, _ = SHOTS[i]
    k = 1.0
    for tc, sm in SEAMS.items():
        w0, w1 = sm.window(tc)
        if abs(tc - t0) < 1e-6:
            k *= C.smooth(C.lin(t, w1, w1 + 0.2))
        if abs(tc - t1) < 1e-6:
            k *= 1 - C.smooth(C.lin(t, w0 - 0.2, w0))
    if i == len(SHOTS) - 1:                                   # the end: the labels make way for the title
        k *= 1 - C.smooth(C.lin(t, TITLE_IN - 0.4, TITLE_IN))
    return k


def overlay(ctx, t):
    """the steady layer over the shots and their seams: the labels of the shot on screen, and the end title"""
    for i, (t0, t1, _) in enumerate(SHOTS):
        if t0 <= t < t1 or (i == len(SHOTS) - 1 and t >= t1):
            k = _label_k(i, t)
            if k > 0.01:
                tags(ctx, TITLES[i], NAMES.get(i), k)
    end_title(ctx, t)


@contextmanager
def view(ctx, z, x=960, y=540):
    """draw the scene inside a slow push or pull about (x, y): z > 1 is closer (the labels stay put)"""
    with C.at(ctx, x, y, scale=z):
        ctx.translate(-x, -y)
        yield


def fill_frame(ctx, col):
    """the whole frame in one colour (it runs past the edges, under any camera move)"""
    with C.bleed():
        C.rect(ctx, -200, -200, C.W + 400, C.H + 400, S.col(col) if isinstance(col, str) else col)


def tiles(ctx, col, size=150, y1=C.H):
    """a tiled wall: a colour with paler grout lines"""
    c = S.col(col) if isinstance(col, str) else col
    fill_frame(ctx, c)
    g = C.mixc(c, S.paper, 0.55)
    with C.bleed():
        for x in range(-30, C.W + 60, size):
            C.rect(ctx, x, -60, 4, y1 + 60, g)
        for y in range(-40, int(y1), size):
            C.rect(ctx, -60, y, C.W + 120, 4, g)


def worktop(ctx, y, col='wood', depth_=70, x0=-60, x1=None):
    """a counter or table seen a little from above: a lit top from y down depth_ px, then its dark front edge"""
    x1 = C.W + 60 if x1 is None else x1
    c = S.col(col)
    with C.bleed():
        C.rect(ctx, x0, y, x1 - x0, depth_, C.mixc(c, S.paper, 0.3))
        C.rect(ctx, x0, y + depth_, x1 - x0, C.H + 60 - y - depth_, C.mixc(c, S.ink, 0.18))
        C.rect(ctx, x0, y + depth_, x1 - x0, 8, C.mixc(c, S.paper, 0.5))


def tap(ctx, x, y, k=1.0, handle=330):
    """a chrome tap out of the wall on the left, its nozzle's mouth at (x, y), its handle `handle` px (at k=1) left
    of the nozzle"""
    m = S.col('metal')
    lit, dark = C.mixc(m, S.paper, 0.45), C.mixc(m, S.ink, 0.25)
    h = handle
    with C.bleed():
        look.block(ctx, lambda: C.rrect(ctx, x - 470 * k, y - 160 * k, 470 * k + 26 * k, 52 * k, 24 * k), m, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - 26 * k, y - 150 * k, 52 * k, 150 * k, 18 * k), m, shadow=False)
        C.rect(ctx, x - 470 * k, y - 152 * k, 470 * k, 10 * k, lit, 5 * k)
        C.rect(ctx, x - 16 * k, y - 120 * k, 10 * k, 112 * k, lit, 5 * k)
        C.rect(ctx, x - 30 * k, y - 10 * k, 60 * k, 12 * k, dark, 6 * k)
        look.block(ctx, lambda: C.rrect(ctx, x - h * k, y - 236 * k, 46 * k, 80 * k, 14 * k), dark, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - (h + 60) * k, y - 252 * k, 166 * k, 34 * k, 17 * k), m, shadow=False)


def first_drop(t_land, period, y, to, size):
    """the t0 of drip(...) whose drops land at t_land (and every period after)"""
    tf = Q.drip_times(0.0, period, y, to, size, 3 * period)[0]
    return t_land - tf


def watch_drops(t, lands, x, y_from, y_to, fall):
    """where an eye that follows a drip looks at t: at the drop waiting at (x, y_from), down with each drop as it
    falls (it lands at the times `lands`, after `fall` s), a beat on the splat, then back up to the next one"""
    y = y_from
    for tl in lands:
        if tl - fall <= t < tl:
            q = (t - tl + fall) / fall
            return x, y_from + (y_to - y_from) * q * q
        if tl <= t < tl + 0.55:
            return x, C.mix(y_to, y_from, C.inout(C.lin(t, tl + 0.12, tl + 0.55)))
    return x, y


def cat(ctx, x, y, size, t, **kw):
    """the cat of this film: a dark coat that reads on the pale kitchen"""
    return A.animal(ctx, x, y, size, 'cat', t=t, coat='panel', seed=4, **kw)


# ---------- the kitchen of shots 3, 4 and 10: the wall, the window on the left, the teal counter ----------
KTOP, KFRONT = 812, 930          # the counter's top: its back edge against the wall and its front edge
GY = 878                         # where a glass stands on it
CAT_X, CAT_Y, CAT_S = 500, 846, 300
GLASS_X = 900                    # where the glass stops in shot 4 and stands in shot 10


def kitchen(ctx, t):
    """the wall, the window (left), the counter: a lit top seen a little from above and teal cupboards under it"""
    fill_frame(ctx, 'wall')
    from motionkit import props as P
    P.window(ctx, 330, 420, 470, 420, t=t)
    top = C.mixc(S.col('wood'), S.paper, 0.38)
    front = S.col('secondary')
    with C.bleed():
        C.rect(ctx, -200, KTOP, C.W + 400, KFRONT - KTOP, top)
        C.rect(ctx, -200, KTOP, C.W + 400, 5, C.mixc(top, S.ink, 0.18))
        C.rect(ctx, -200, KFRONT, C.W + 400, C.H + 400, front)
        C.rect(ctx, -200, KFRONT, C.W + 400, 16, C.mixc(top, S.ink, 0.22))
        for x in range(-230, C.W + 300, 320):                 # the cupboard doors and their handles
            C.rect(ctx, x + 14, KFRONT + 44, 292, 400, C.alpha(S.ink, 0.07), 10)
            C.rect(ctx, x + (250 if (x // 320) % 2 else 40), KFRONT + 70, 28, 9, C.mixc(S.col('metal'), S.paper, 0.2), 4)


# ---------- 1: 0.0 - 2.5 ----------
D1 = dict(x=960, y=520, period=2 * BEAT, size=36, to=880, col='water', seed=3, flat=0.3)
D1['t0'] = first_drop(BEAT, D1['period'], D1['y'], D1['to'], D1['size'])
LANDS1 = Q.drip_times(D1['t0'], D1['period'], D1['y'], D1['to'], D1['size'], BAR)
FALL1 = math.sqrt(2 * (D1['to'] - D1['y'] - 2.2 * D1['size']) / Q.G)
CUES += [(tl, 'blip') for tl in LANDS1]


@shot('A TAP THAT DRIPS', 1)
def drips(ctx, t, lt, t0):
    """one drop at a time from a tap: it swells, necks, lets go on the beat before, falls and splats on the steel;
    the cat on the counter follows every drop down with its eyes"""
    with view(ctx, 1.0 + 0.16 * (1 - lt / BAR) ** 1.4, 960, 560):     # the hook: we pull back from the drop
        return _drips(ctx, t)


def _drips(ctx, t):
    tiles(ctx, 'tile', 200, y1=650)
    m = C.mixc(S.col('metal'), S.ink, 0.3)                      # dark steel: a clear drop reads on it
    with C.bleed():
        C.rect(ctx, -60, 600, C.W + 120, 54, S.paper)
        C.rect(ctx, -60, 650, C.W + 120, C.H - 590, m)
        C.rect(ctx, -60, 650, C.W + 120, 30, C.mixc(m, S.ink, 0.3))
        for i, x in enumerate((300, 1500)):                        # the steel's sheen
            C.poly(ctx, [(x, 700), (x + 160, 700), (x + 40, 1100), (x - 120, 1100)])
            C.fill(ctx, C.alpha(S.paper, 0.07))
    for r, c in ((120, C.mixc(m, S.ink, 0.25)), (76, C.mixc(m, S.ink, 0.6))):
        ctx.save(); ctx.translate(1300, 900); ctx.scale(1, 0.3)
        ctx.new_path(); ctx.arc(0, 0, r, 0, C.TAU); ctx.restore()
        C.fill(ctx, c)
    tap(ctx, D1['x'], D1['y'], 2.0, handle=170)     # the heading's corner stays clear
    r = Q.drip(ctx, t, **D1)
    ex = A.acting([(0.0, 'neutral')] + [(tl, k) for tl in LANDS1 for k in ('surprised',)] +
                  [(tl + 0.3, 'neutral') for tl in LANDS1], t, 0.08)
    cat(ctx, 1455, 604, 330, t, pose='sit', flip=True, look_to=watch_drops(t, LANDS1, D1['x'], D1['y'] + 60, D1['to'], FALL1),
        expr=ex, ears='up')
    return ['drip(ctx, t, x, y, period, size, to)', 'drip_times(...)', r['phase']]


# ---------- 2: 2.5 - 5.0 ----------
G2 = Q.Fill('glass', 600, vol=0.56, col='water', pose=(960, 930, 0.0))   # its foot clear of the names
SY2 = G2.surface(0.0)['y']
D2 = dict(x=960, y=150, period=2 * BEAT, size=26, to=SY2, into=G2, col='water', seed=5)
D2['t0'] = first_drop(BAR + BEAT, D2['period'], D2['y'], D2['to'], D2['size'])
LANDS2 = [BAR + BEAT, BAR + 3 * BEAT]
for _tl in LANDS2:
    G2.kick(_tl, 960, 7.0)
CUES += [(tl, 'blip') for tl in LANDS2]


@shot('DROPS INTO LIQUID', 1)
def into_glass(ctx, t, lt, t0):
    """under the tap a glass: each drop goes in with a small crown and a jet that stay inside it, and rings run over
    the surface to the walls; the cat's face, close, follows the drops in"""
    with view(ctx, 1.0 + 0.1 * C.smooth(lt / BAR), 960, 930):
        return _into_glass(ctx, t)


def _into_glass(ctx, t):
    tiles(ctx, C.mixc(S.col('secondary'), S.paper, 0.5), 180)
    worktop(ctx, 930, 'wood', 40)
    tap(ctx, D2['x'], D2['y'], 1.3)
    S_ = G2.surface(t)
    G2.back(ctx, t)
    G2.liquid(ctx, t, S_)
    Q.drip(ctx, t, **D2)
    G2.front(ctx, t)
    fall = math.sqrt(2 * (SY2 - D2['y'] - 30) / Q.G)
    ex = A.acting([(0.0, 'neutral')] + [(tl, 'surprised') for tl in LANDS2] + [(tl + 0.35, 'neutral') for tl in LANDS2],
                  t, 0.08)
    cat(ctx, 1990, 934, 560, t, flip=True, look_to=watch_drops(t, LANDS2, 960, D2['y'] + 60, SY2, fall), expr=ex)
    return ["drip(..., into=glass)", 'Fill.kick(t, x)', 'rings to the walls']


# ---------- 3: 5.0 - 10.0 ----------
T3 = 2 * BAR
GX3 = 1180
GL3 = Q.Fill('glass', 300, vol=0.03, col='juice', pose=(GX3, GY, 0.0))


def bottle_pose(t):
    """the bottle is lifted, tipped over the glass, held while it pours, and set back down"""
    k = C.smooth(C.lin(t, T3 + 0.4, T3 + 1.25)) - C.smooth(C.lin(t, T3 + 2 * BAR - 1.4, T3 + 2 * BAR - 0.55))
    a = -2.05 * k
    px, py = GX3 + 270 - 62 * k, GY - 218 - 240 * k
    return px - math.sin(a) * 190, py + math.cos(a) * 190, a


BT3 = Q.Fill('bottle', 380, vol=0.85, col='juice', pose=bottle_pose, label='light')
P3 = Q.Pour(BT3, GL3, t0=T3, t1=T3 + 2 * BAR, floor=GY, seed=3)
_on3, HIT3 = P3.starts()
CUES += [(HIT3, 'pop'), (T3 + 2 * BAR - 0.55, 'tick')]
VOL = GL3.vol(4 * BAR - 0.01)                                 # how full the glass is from now on (shots 4 and 10)


@shot('A POUR', 2)
def pour(ctx, t, lt, t0):
    """a bottle tips over a glass: the stream arcs from its lip, glugs, thins as it falls; the level rises by what
    lands. The cat watches every drop of it from the other end of the counter"""
    with view(ctx, 1.02 + 0.08 * C.smooth(lt / (2 * BAR)), 900, 640):
        _pour(ctx, t)
    return ['Pour(bottle, glass, t0, t1)', 'Fill.level', f'glass {GL3.vol(t):.0%}']


def _pour(ctx, t):
    kitchen(ctx, t)
    S_ = GL3.surface(t)
    if t < HIT3 - 0.3:
        tgt = BT3.lip(t)
    elif t < T3 + 2 * BAR - 1.2:
        tgt = (GX3, S_['y'] if S_ else GY - 20)
    else:
        tgt = (GX3, GY - 120)
    ex = A.acting([(T3, 'neutral'), (HIT3, 'happy'), (T3 + 2 * BAR - 0.9, 'neutral')], t)
    lick = 0.5 * max(0.0, math.sin(C.TAU * 2.2 * (t - T3 - 4.2))) * (T3 + 4.2 < t < T3 + 4.9)
    cat(ctx, CAT_X, CAT_Y, CAT_S, t, look_to=tgt, expr=ex, talk=lick)
    P3.draw(ctx, t)


# ---------- 4: 10.0 - 12.5 ----------
T4 = 4 * BAR
STOP4 = T4 + 2 * BEAT


def slide_pose(t):
    """slid in along the counter from the right: it slows and stops on the beat in front of the cat"""
    u = C.clamp((t - T4 + 0.3) / (STOP4 - T4 + 0.3))
    return 2250 - (2250 - GLASS_X) * (1 - (1 - u) ** 2.4), GY, 0.0


GL4 = Q.Fill('glass', 300, vol=VOL, col='juice', pose=slide_pose)
CUES += [(T4 + 0.05, 'whoosh'), (STOP4, 'tick')]


@shot('SLIDE AND STOP', 1)
def slide(ctx, t, lt, t0):
    """the glass slides down the counter and stops under the cat's nose: the surface leans back, swings past level
    and settles; the cat flinches back, then leans in to sniff"""
    with view(ctx, 0.9 + 0.05 * C.smooth(lt / BAR), 760, 700):
        kitchen(ctx, t)
        x, y, a = GL4.at(t)
        v = (GL4.at(t + 0.02)[0] - GL4.at(t - 0.02)[0]) / 0.04
        k = C.clamp(-v / 1400)
        ex = A.acting([(T4, 'neutral'), (STOP4 - 0.1, 'surprised'), (STOP4 + 0.8, 'happy')], t, 0.12)
        back = C.smooth(C.lin(t, STOP4 - 0.15, STOP4 + 0.05)) - C.smooth(C.lin(t, STOP4 + 0.5, STOP4 + 1.1))
        sniff = C.smooth(C.lin(t, STOP4 + 0.9, STOP4 + 1.4))
        lean = (x - 40, GY - 230, 0.8 * sniff) if sniff > 0.01 else None
        cat(ctx, CAT_X - 18 * back, CAT_Y, CAT_S, t, look_to=(x, GY - 200), expr=ex,
            ears='back' if back > 0.5 else None, lean_to=lean)
        if k > 0.05:                                           # speed lines while it slides
            for j, dy in enumerate((-260, -170, -80)):
                C.rect(ctx, x + 190 + 50 * j, y + dy, 240 * k, 10, C.alpha(S.paper, 0.8 * k), 5)
        GL4.draw(ctx, t)
    d = round(math.degrees(GL4.angle(t)[0]))
    return ['Fill(pose=lambda t: (x, y, angle))', 'the slosh', f'surface {d:+d}°' if d else 'surface level']


# ---------- 5: 12.5 - 15.0 ----------
T5 = 5 * BAR
HIT5 = T5 + BEAT
CUBE = 120
GL5_REST = Q.Fill('tall', 560, vol=0.58, col='soda', pose=(960, 930, 0.0))
SY5 = GL5_REST.surface(0.0)['y']


def ice(t):
    """where the ice cube is: dropped from above, it plunges on the beat and bobs up"""
    return Q.drop_in(t, HIT5, 960, 400, SY5, size=CUBE, floats=0.15)


GL5 = Q.Fill('tall', 560, col='soda', pose=(960, 930, 0.0), foam=lambda t: 26 * math.exp(-max(0.0, t - HIT5) / 1.2) * (t > HIT5) + 6,
             vol=lambda t: 0.58 + ice(t)['wet'] * CUBE * CUBE * 0.85 / GL5_REST.V.cap)
CUES += [(HIT5, 'pop')]
ICE_END = ice(6 * BAR)                                         # where the cube floats as the iris opens from it


def ice_cube(ctx, x, y, rot, size, a=0.88):
    """an ice cube: a pale rounded block with a bright streak"""
    with C.at(ctx, x, y, rot=rot):
        look.block(ctx, lambda: C.rrect(ctx, -size / 2, -size / 2, size, size, size * 0.18),
                   C.alpha(C.mixc(S.paper, S.col('sky'), 0.3), a), shadow=False)
        C.rect(ctx, -size * 0.3, -size * 0.3, size * 0.2, size * 0.48, C.alpha(S.paper, 0.75), size * 0.07)


@shot('SOMETHING DROPPED IN', 1)
def ice_in(ctx, t, lt, t0):
    """an ice cube falls into soda: a crown, drops on arcs, a jet that throws one drop, all kept inside the glass;
    it bobs; the level rises"""
    fill_frame(ctx, 'soft')
    with C.bleed():
        for i, (x, y, r) in enumerate(((300, 260, 150), (1620, 330, 210), (1450, 820, 120), (420, 760, 90))):
            C.circle(ctx, x, y, r, C.alpha(S.paper, 0.22))
    worktop(ctx, 930, 'soft', 50)
    st = ice(t)
    S_ = GL5.surface(t)
    GL5.back(ctx, t)
    GL5.liquid(ctx, t, S_)
    ice_cube(ctx, st['x'], st['y'], st['rot'], CUBE)
    with GL5.inside(ctx, t, S_):
        Q.fizz(ctx, t, GL5, rate=26, S_=S_, loop=BAR)
    GL5.splash(ctx, t, HIT5, 960, 200, col='soda', seed=2, S_=S_)
    GL5.front(ctx, t)
    return ['drop_in(t, t_hit, ...)', 'Fill.splash(ctx, t, t0, x)', 'fizz(ctx, t, glass)']


# ---------- 6: 15.0 - 17.5 ----------
T6 = 6 * BAR
MUG_Y = 1320                                                   # the mug's foot: most of it below the frame until the camera follows
MUG = Q.Fill('mug', 440, vol=0.86, col='coffee', body='primary', pose=(960, MUG_Y, 0.0))
SY6 = MUG.surface(0.0)['y']
HELD6 = (ICE_END['x'], ICE_END['y'])                           # the sugar cube is held where the ice cube was
HIT6 = T6 + 2 * BEAT
LET6 = HIT6 - math.sqrt(2 * (SY6 - HELD6[1]) / Q.G)            # the tongs let go
SUGAR = 96
TILT6 = 310                                                    # px the camera follows the cube down
CUES += [(HIT6, 'blip'), (LET6, 'tick')]


def sugar(t):
    """the sugar cube: held in the tongs, let go so it lands on beat 3, plunges and sinks to the bottom"""
    return Q.drop_in(t, HIT6, HELD6[0], SY6 - HELD6[1], SY6, size=SUGAR, floats=0.0, bottom=MUG_Y - 34, spin=0.8)


def tongs(ctx, t):
    """sugar tongs from above: they hold the cube, spring open a little to let it go, and rise out of the shot"""
    st = sugar(t)
    let = LET6
    op = C.smooth(C.lin(t, let - 0.08, let + 0.06))
    up = C.in_cubic(C.lin(t, let + 0.25, let + 0.85)) * 700
    x, y = HELD6[0], HELD6[1] - up
    m = S.col('metal')
    for sg in (-1, 1):
        tip = (x + sg * (SUGAR / 2 + 6 + 26 * op), y + 10)
        root = (x + sg * 30, y - 520)
        look.block(ctx, lambda: C.poly(ctx, [(root[0] - 9, root[1]), (root[0] + 9, root[1]), (tip[0] + 8 * sg, tip[1]),
                                              (tip[0] - 2 * sg, tip[1] + 34), (tip[0] - 12 * sg, tip[1])]),
                   C.mixc(m, S.ink, 0.12) if sg > 0 else m, shadow=False)
    C.rect(ctx, x - 40, y - 560, 80, 60, C.mixc(m, S.ink, 0.25), 22)
    return st


@shot('SUGAR IN THE COFFEE', 1)
def sugar_in(ctx, t, lt, t0):
    """a sugar cube held where the ice was is let go and the camera follows it down into a hot mug on the beat: a
    plop, a splash and rings that stay in the mug; the steam breaks and curls back"""
    tilt = TILT6 * C.inout(C.lin(t, LET6 - 0.05, HIT6 + 0.65))
    with view(ctx, 1.0 + 0.05 * C.smooth(lt / BAR), 960, 700), C.at(ctx, 0, -tilt):
        with C.bleed():
            C.rect(ctx, -300, -300, C.W + 600, C.H + 900, C.mixc(S.secondary, S.ink, 0.5))
            C.circle(ctx, 960, 900, 700, C.alpha(S.paper, 0.06))
        worktop(ctx, MUG_Y - 14, 'wood', 50)
        with C.bleed():                                      # the table's front, down past the frame after the tilt
            C.rect(ctx, -300, MUG_Y + 36, C.W + 600, 600, C.mixc(S.col('wood'), S.ink, 0.18))
        st = sugar(t)
        saucer = C.mixc(S.paper, S.col('wood'), 0.15)
        with C.at(ctx, 960, MUG_Y - 4):
            ctx.save(); ctx.scale(1, 0.2); ctx.new_path(); ctx.arc(0, 0, 300, 0, C.TAU); ctx.restore()
            C.fill(ctx, C.mixc(saucer, S.ink, 0.25))
            ctx.save(); ctx.translate(0, -12); ctx.scale(1, 0.2); ctx.new_path(); ctx.arc(0, 0, 290, 0, C.TAU); ctx.restore()
            C.fill(ctx, saucer)
            ctx.save(); ctx.translate(0, -14); ctx.scale(1, 0.2); ctx.new_path(); ctx.arc(0, 0, 190, 0, C.TAU); ctx.restore()
            C.fill(ctx, C.mixc(saucer, S.ink, 0.08))
        MUG.back(ctx, t)
        S_ = MUG.surface(t)
        MUG.liquid(ctx, t, S_)
        if st['phase'] in ('held', 'fall', 'plunge'):
            with C.at(ctx, st['x'], st['y'], rot=st['rot']):
                look.block(ctx, lambda: C.rrect(ctx, -SUGAR / 2, -SUGAR / 2, SUGAR, SUGAR, 10), 'paper', shadow=False)
                for i in range(5):
                    C.circle(ctx, -SUGAR * 0.3 + i * SUGAR * 0.15, -SUGAR * 0.25 + (i % 2) * SUGAR * 0.3, 3, C.alpha(S.ink, 0.1))
        MUG.splash(ctx, t, HIT6, HELD6[0], 150, seed=4, S_=S_)
        MUG.front(ctx, t)
        gap = C.smooth(C.lin(t, HIT6 - 0.3, HIT6)) - C.smooth(C.lin(t, HIT6 + 0.4, HIT6 + 1.3))
        Q.steam(ctx, t, 960, SY6 - 6, 320, h=460, col='light', a=0.7 * (1 - 0.8 * gap), loop=BAR, seed=2)
        tongs(ctx, t)
    return ["drop_in(..., bottom=y)", "Fill('mug').splash(...)", 'steam(...)']


# ---------- 7: 17.5 - 25.0 ----------
T7 = 7 * BAR
FLOOR7 = 870
KINDS7 = (('flask', 300), ('glass', 270), ('jar', 230), ('tube', 360))
XS7 = (700, 1010, 1320, 1640)
JUG_H, JUG_V0, JUG_STEP = 340, 0.9, 0.2
JUG_LIFT = (470, 470, 470, 640)    # px: how high the jug's middle hangs over the shelf for each pour (the tall
                                   # tube wants a steeper stream)
JUG_TILT = (65.736, 78.427, 88.534, 99.821)        # degrees: each pour leaves the next fifth of the jug in it
JUG_AIM = (407.7, 327.1, 297.2, 270.6)             # px left of the vessel the jug's middle hangs: the stream lands in it
JUG_LAND = (0.553, 0.553, 0.55, 0.438)             # s from the tip to the stream's first landing (measured)
UP7, HOLD7, DOWN7 = 0.3, 0.35, 0.3
JUG_OUT = T7 + 8 * BEAT - 0.35                               # the empty jug lifts away


def _pour_t(i):
    """when the jug starts to tip over vessel i: its stream lands on beats 1, 3, 5 and 7 of the shot"""
    return T7 + (1 + 2 * i) * BEAT - JUG_LAND[i]


def jug_pose(t, tilt=JUG_TILT, aim=JUG_AIM):
    """the measuring jug: over each vessel in turn it tips, pours a fifth of itself and comes back up; between them it
    lifts and swings over to the next on an arc"""
    ts = [_pour_t(i) for i in range(4)]
    i = max([j for j in range(4) if t >= ts[j] - 0.5] + [0])
    tp = ts[i]
    a = sum(math.radians(tilt[j]) * (C.smooth(C.lin(t, ts[j], ts[j] + UP7)) -
                                     C.smooth(C.lin(t, ts[j] + UP7 + HOLD7, ts[j] + UP7 + HOLD7 + DOWN7))) for j in range(4))
    piv = lambda j: (XS7[j] - aim[j], FLOOR7 - JUG_LIFT[j])
    if t < tp and i > 0:
        u = C.inout(C.lin(t, tp - 0.5, tp))
        p0, p1 = piv(i - 1), piv(i)
        px, py = C.mix(p0[0], p1[0], u), C.mix(p0[1], p1[1], u) - 90 * math.sin(math.pi * u)
    else:
        px, py = piv(i)
        if i == 0:
            py -= 90 * (1 - C.smooth(C.lin(t, T7 - 0.2, tp)))  # it comes down into place first
        if i == 3:                                              # and when it is empty it lifts out of the shot
            py -= 1100 * C.in_cubic(C.lin(t, JUG_OUT, JUG_OUT + 0.7))
    return px - math.sin(a) * JUG_H / 2, py + math.cos(a) * JUG_H / 2, a


def make_pours(tilt=JUG_TILT, aim=JUG_AIM, upto=4):
    """the jug and its four pours, in order (each pour takes what the one before left in the jug)"""
    jug = Q.Fill('tall', JUG_H, vol=JUG_V0, col='primary', pose=lambda t: jug_pose(t, tilt, aim))
    out = []
    for i in range(upto):
        k, h = KINDS7[i]
        d = Q.Fill(k, h, vol=0.0, col='primary', pose=(XS7[i], FLOOR7, 0.0))
        tp = _pour_t(i)
        out.append((d, Q.Pour(jug, d, t0=tp - 0.05, t1=tp + UP7 + HOLD7 + DOWN7 + 0.1, floor=FLOOR7, seed=3 + i)))
    return jug, out


JUG, POURS7 = make_pours()
HITS7 = [p.starts()[1] for _, p in POURS7]
SAME7 = T7 + 9 * BEAT                                         # the four levels side by side, the jug gone: the point
CUES += [(h, 'tick') for h in HITS7] + [(SAME7, 'pop')]
ML = 200                                                      # what a fifth of the jug is called on screen


def _pour_parts(ctx, d, p, t):
    """one pour without its source (the jug is drawn once, over all four)"""
    S_ = d.surface(t)
    d.back(ctx, t)
    d.liquid(ctx, t, S_)
    p.plume(ctx, t)
    p.entry(ctx, t)
    p.stream(ctx, t)
    p.splash_drops(ctx, t)
    d.front(ctx, t)
    p.runs(ctx, t)


def jug_marks(ctx, t):
    """the jug's handle and its marks: a line at every fifth, so its level is seen to step down by one each pour"""
    x, y, a = JUG.at(t)
    V = JUG.V
    with C.at(ctx, x, y, rot=a):
        hx = -V.half(0.5) - 34
        ctx.new_path(); ctx.arc(hx + 36, -V.h * 0.55, V.h * 0.2, math.pi * 0.5, math.pi * 1.5)
        C.stroke(ctx, C.alpha(C.mixc(S.col('metal'), S.ink, 0.15), 0.9), 16)
        for j in range(1, 5):                                  # the level after each pour, from the last up
            ly = V.level_y(V.cap * (JUG_V0 - (4 - j) * JUG_STEP))
            w = V.half(-ly / V.h)
            C.rect(ctx, w - 40, ly - 2, 34, 5, C.alpha(S.ink, 0.55), 2)
            C.text(ctx, f'{j * ML}', w - 48, ly + 7, 20, C.alpha(S.ink, 0.6), 'mono', 'r')


@shot('ONE AMOUNT, FOUR LEVELS', 3)
def same_volume(ctx, t, lt, t0):
    """one jug shared out: it pours the same 200 ml into four shapes in turn, its own level stepping down one mark
    each time, and lifts away empty; four levels stand side by side, each from its vessel's profile, the narrow tube
    highest: the same 200 ml in each"""
    push = C.inout(C.lin(t, JUG_OUT + 0.3, SAME7 + 0.9))           # in on the four levels once the jug has gone
    with view(ctx, 1.0 + 0.03 * C.smooth(lt / (3 * BAR)) + 0.13 * push, C.mix(1000, 1170, push), C.mix(700, 720, push)):
        fill_frame(ctx, 'accent')
        with C.bleed():
            C.rect(ctx, -200, FLOOR7, C.W + 400, C.H + 400, C.mixc(S.accent, S.ink, 0.12))
        for d, p in POURS7:
            _pour_parts(ctx, d, p, t)
        JUG.draw(ctx, t)
        jug_marks(ctx, t)
        for i, (d, p) in enumerate(POURS7):
            k = C.smooth(C.lin(t, HITS7[i] + 0.5, HITS7[i] + 0.8))
            pop = 1 + 0.18 * math.sin(math.pi * C.lin(t, SAME7, SAME7 + 0.3))
            if k > 0:
                look.pill(ctx, f'{ML} ml', XS7[i], FLOOR7 + 34 - 10 * (1 - k), 26 * pop, fill=C.alpha(S.paper, k),
                          col=C.alpha(S.ink, k), fname='mono', shadow=False, tag=f'ml {i}')
    k0 = C.smooth(C.lin(t, SAME7 - 0.15, SAME7 + 0.2)) * _label_k(6, t)
    if k0 > 0:
        look.pill(ctx, f'the same {ML} ml in each', C.W / 2, 300 - 24 * (1 - k0), 44, fill=C.alpha(S.ink, k0),
                  col=C.alpha(S.paper, k0), fname='display', shadow=False, tag='same')
    left = max(0, round((JUG.vol(t) - (JUG_V0 - 4 * JUG_STEP)) / JUG_STEP))
    return ['Pour(jug, vessel) x 4', 'the level from the profile', f'jug {left * ML} ml']


# ---------- 8: 25.0 - 27.5 ----------
T8 = 10 * BAR
LAMP8 = 1560


@shot('RAIN ON A PUDDLE', 1)
def rainy(ctx, t, lt, t0):
    """a street at night in the rain: streaks over everything, and every drop that lands in the puddle rings it; the
    puddle is darker than the road, with the night sky and the lamp in it"""
    with view(ctx, 1.12 + 0.06 * C.smooth(lt / BAR), 1140, 760):
        depth.sky(ctx, top='night', bottom='panel')
        B.skyline(ctx, -60, C.W + 60, 640, 360, seed=3, col=C.mixc(S.col('panel'), S.col('night'), 0.4), lit=1.0, t=t)
        with C.bleed():
            C.rect(ctx, -200, 640, C.W + 400, C.H + 400, S.col('road'))
            C.rect(ctx, -200, 640, C.W + 400, 20, C.mixc(S.col('road'), S.paper, 0.15))
        B.street_lamp(ctx, LAMP8, 700, 560, lit=1.0, t=t)
        Q.puddle(ctx, t, 1140, 830, 1300, col='night', rain=10, loop=BAR, seed=4, sky='panel', h=200,
                 glow=(LAMP8 + 115, 'lamp'))                  # the lamp's head, seen in the water under it
        Q.rain(ctx, t, rate=60, loop=BAR, col='light', a=0.42, seed=2)
    return ['rain(ctx, t)', 'puddle(..., glow=(x, lamp))', 'rings']


# ---------- 9: 27.5 - 30.0 ----------
T9 = 11 * BAR
SEA_Y, AMP9, LOOP9 = 560, 26, 2 * BAR
HIT9 = T9 + 2 * BEAT
BX9 = 980
PIER = (-60, 580, 560)                                     # the pier: from x0 to x1, its deck at y
SWAT9 = T9 + BEAT                                          # the cat swats the bottle off the end of the pier
BOT9_X = PIER[1] - 70                                      # where the bottle stands on the deck


def _band(t, i=1):
    """the wave line the bottle rides: the sea's band i, drawn the same way"""
    k = i / 2
    return Q.wave_line(t, -60, C.W + 60, SEA_Y + i * AMP9 * 2.2, AMP9 * (0.55 + 0.45 * k), LOOP9, 2 + i * 11,
                       drift=1 if i % 2 == 0 else -1)


def bottle9(t):
    """it stands at the end of the pier; swatted off, it turns over in the air, lands on the beat with a splash and
    rides the waves"""
    y_hit, a_hit = Q.ride(_band(HIT9), BX9)
    deck = PIER[2] - 30
    if t < SWAT9:
        return BOT9_X, deck, 0.0
    if t < HIT9:
        u = C.clamp((t - SWAT9) / (HIT9 - SWAT9))
        h, a1 = BT9.h, 1.22 + 0.8 * a_hit
        c0 = (BOT9_X, deck - h / 2)                            # it turns over about its middle as it flies
        c1 = (BX9 + math.sin(a1) * h / 2, y_hit + 6 - math.cos(a1) * h / 2)
        cx = C.mix(c0[0], c1[0], 1 - (1 - u) ** 1.7)           # knocked sideways first, away from the cat's head
        cy = C.mix(c0[1], c1[1], u) - 4 * 200 * u * (1 - u)
        a = (a1 + C.TAU) * u
        return cx - math.sin(a) * h / 2, cy + math.cos(a) * h / 2, a
    d = t - HIT9
    x = BX9 + 40 * math.sin(0.9 * d)
    y, a = Q.ride(_band(t), x)
    sink = 6 + 70 * math.exp(-d / 0.3) * math.sin(9 * d)     # it plunges, comes up, rides
    return x, y + sink, 1.22 + 0.8 * a


def cat9(ctx, t):
    """the cat on the pier: eyes on the bottle beside it, a swat with a paw on the beat, then it watches it fly, land
    and ride, pleased with itself"""
    rise = C.smooth(C.lin(t, SWAT9 - 0.3, SWAT9)) - C.smooth(C.lin(t, SWAT9 + 0.15, SWAT9 + 0.6))
    bx, by, _ = BT9.at(t)
    ex = A.acting([(T9, 'neutral'), (SWAT9 - 0.3, 'angry'), (SWAT9 + 0.1, 'neutral'), (HIT9, 'surprised'),
                   (HIT9 + 0.4, 'happy')], t, 0.12)
    cat(ctx, CAT9_X, PIER[2] - 30, 230, t, pose=A.blend('sit', 'stand', rise), look_to=(bx, by - 60),
        lean_to=(BOT9_X - 10, PIER[2] - 100, rise) if rise > 0.01 else None, expr=ex,
        ears='back' if SWAT9 - 0.3 < t < SWAT9 + 0.1 else None)


CAT9_X = 340
BT9 = Q.Fill('bottle', 220, vol=0.35, col='water', pose=bottle9, label='paper', glass='wood')
CUES += [(SWAT9, 'whoosh'), (HIT9, 'pop')]


def cork(ctx, f, t):
    """a cork in the bottle's mouth"""
    x, y, a = f.at(t)
    with C.at(ctx, x, y, rot=a):
        w = f.V.mouth + 3
        look.block(ctx, lambda: C.rrect(ctx, -w, -f.h - 26, 2 * w, 36, 6), C.mixc(S.col('wood'), S.paper, 0.15), shadow=False)


def pier(ctx):
    """a wooden pier from the left: posts into the water, a deck of planks"""
    x0, x1, y = PIER
    wd = C.mixc(S.col('wood'), S.ink, 0.35)
    with C.bleed():
        for x in range(int(x0) + 40, int(x1), 110):
            C.rect(ctx, x, y, 22, 260, C.mixc(wd, S.ink, 0.2))
        C.rect(ctx, x0, y - 30, x1 - x0, 34, wd, 6)
        C.rect(ctx, x0, y - 30, x1 - x0, 8, C.mixc(wd, S.paper, 0.25), 4)


@shot('THE SEA', 1)
def seaside(ctx, t, lt, t0):
    """bands of rolling waves, far to near; the cat on the pier swats a corked bottle off the end: it lands on the beat
    and rides the middle band, its water sloshing inside"""
    push = C.inout(C.lin(t, HIT9 + 0.1, HIT9 + 0.9))               # in on the bottle once it rides
    with view(ctx, 1.0 + 0.04 * C.smooth(lt / BAR) + 0.18 * push, C.mix(1000, 720, push), C.mix(560, 600, push)):
        depth.sky(ctx, top='sky', bottom='paper')
        with C.bleed():
            C.circle(ctx, 1500, 300, 150, C.alpha(S.col('sun'), 0.35))
            C.circle(ctx, 1500, 300, 96, S.col('sun'))
        amb.clouds(ctx, t, n=3, seed=4, y=(140, 330))
        y_hit, _ = Q.ride(_band(HIT9), BX9)

        def mid(c2, i, P_):
            if i == 0:
                pier(c2)
                cat9(c2, t)
                if t < SWAT9:
                    BT9.draw(c2, t)
                    cork(c2, BT9, t)
            if i == 1 and t >= SWAT9:
                BT9.draw(c2, t)
                cork(c2, BT9, t)
                Q.splash(c2, t, HIT9, BX9, y_hit, 230, col='sea', seed=6, flat=0.26)
        Q.sea(ctx, t, SEA_Y, amp=AMP9, layers=3, loop=LOOP9, seed=2, after=mid)
    return ['sea(ctx, t, y)', 'sea(after=fn) + ride(P, x)', "Fill(glass='wood')"]


# ---------- 10: 30.0 - 40.0 ----------
T10 = 12 * BAR
LOOK_US = T10 + 1.25                                          # the cat cannot reach, looks at us, deadpan ...
HIT10 = T10 + 5 * BEAT                                        # ... and nudges the glass over on beat 6
GP10 = Q.tip('glass', 300, GLASS_X, GY, HIT10, side=1)
GL10 = Q.Fill('glass', 300, vol=VOL, col='juice', pose=GP10)
P10 = Q.Pour(GL10, None, t0=HIT10, t1=T10 + 3 * BAR, floor=GY + 6, seed=5)
SP10 = Q.Spill(None, GY + 14, P10, col='juice', edges=(None, None, KFRONT - 4), flat=0.3, spread=2.4, seed=4, side=0.1)
DRIP10 = 2 * BEAT                                             # the spill drips off the edge as the tap did
LANDS10 = [T10 + 8 * BEAT + 2 * BEAT * j for j in range(3)]   # beats 9, 11 and 13 of the shot
DROP10 = dict(period=DRIP10, size=22, to=C.H + 140, col='juice', seed=6, nozzle=9.0)
CUES += [(HIT10, 'tick'), (HIT10 + 0.45, 'thud')] + [(tl, 'blip') for tl in LANDS10]
TITLE_IN = LANDS10[0] - 0.6
DUR = T10 + 4 * BAR
FADES = (0.5, 0.6)      # the fade to black is short: the last words land late


def _edge_x():
    """where the spill first reaches the counter's front edge (the drips fall from there)"""
    for i in range(400):
        tt = HIT10 + i * 0.02
        P_, _ = SP10.outline(tt)
        if P_ is not None and P_[:, 1].max() > KFRONT - 8:
            near = P_[P_[:, 1] > KFRONT - 12]
            return float(near[:, 0].mean()), tt
    return GLASS_X + 260, HIT10 + 2.0


EDGE_X, EDGE_T = _edge_x()
DROP10['t0'] = first_drop(LANDS10[0], DRIP10, KFRONT - 2, DROP10['to'], DROP10['size'])


def cat10(ctx, t):
    """the cat: gets up and pushes its face into the glass to drink, cannot reach, looks at us, deadpan, and nudges the
    glass over with its head on the beat; flinches at the gush, sits back and follows the drips down off the edge,
    then looks at us again, pleased"""
    rise = C.smooth(C.lin(t, T10 + 0.1, T10 + 0.45)) - C.smooth(C.lin(t, HIT10 + 0.5, HIT10 + 1.1))
    pose = A.blend('sit', 'stand', rise)
    turn = 60 * (C.smooth(C.lin(t, LOOK_US, LOOK_US + 0.25)) - C.smooth(C.lin(t, HIT10 - 0.6, HIT10 - 0.4)))
    turn += 60 * C.smooth(C.lin(t, LANDS10[-1] + 0.3, LANDS10[-1] + 0.6))
    if t < HIT10 + 0.5:
        tgt = (GLASS_X, GY - 200)
    elif t < EDGE_T:
        P_, _ = SP10.outline(t)
        tgt = (float(P_[:, 0].max()) if P_ is not None else GLASS_X + 200, GY)
    else:
        fall = math.sqrt(2 * (DROP10['to'] - KFRONT) / Q.G)
        tgt = watch_drops(t, LANDS10, EDGE_X, KFRONT, KFRONT + 420, fall)
    sip = C.smooth(C.lin(t, T10 + 0.3, T10 + 0.6)) - C.smooth(C.lin(t, T10 + 1.0, T10 + 1.2))    # face in the glass
    push = C.smooth(C.lin(t, HIT10 - 0.35, HIT10 + 0.02)) - C.smooth(C.lin(t, HIT10 + 0.3, HIT10 + 0.6))
    lean = (GLASS_X - 20, GY - 312, sip) if sip > 0.01 else (GLASS_X + 60, GY - 290, push) if push > 0.01 else None
    ex = A.acting([(T10, 'neutral'), (T10 + 1.0, 'sad'), (LOOK_US + 0.1, 'neutral'), (HIT10 - 0.4, 'angry'),
                   (HIT10 + 0.35, 'surprised'), (HIT10 + 1.2, 'neutral'), (LANDS10[-1] + 0.3, 'happy')], t, 0.12)
    lick = 0.55 * max(0.0, math.sin(C.TAU * 2.4 * (t - LANDS10[-1] - 0.7))) * (LANDS10[-1] + 0.7 < t < LANDS10[-1] + 1.5)
    lick += 0.5 * max(0.0, math.sin(C.TAU * 3.0 * (t - T10 - 0.55))) * (T10 + 0.55 < t < T10 + 0.95)
    cat(ctx, CAT_X, CAT_Y, CAT_S, t, pose=pose, turn=turn if turn > 0.5 else 0.0, look_to=None if turn > 30 else tgt,
        lean_to=lean, expr=ex, ears='back' if HIT10 + 0.3 < t < HIT10 + 0.9 else None, talk=lick)


@shot('KNOCKED OVER', 4)
def knocked(ctx, t, lt, t0):
    """the glass from the pour, on the same counter: the cat nudges it over; one gush, a puddle that spreads to the
    counter's edge and drips off it in the tap's rhythm, drip, drip, drip"""
    with view(ctx, 1.0 + 0.07 * C.smooth(lt / (4 * BAR)), 900, 760):
        kitchen(ctx, t)
        SP10.draw(ctx, t)
        cat10(ctx, t)
        P10.draw(ctx, t)
        if t >= LANDS10[0] - DRIP10 * 0.98:
            Q.drip(ctx, t, EDGE_X, KFRONT - 2, **DROP10)
    return ['tip(glass, t0)', 'Pour(glass, None, floor)', 'Spill(x, y, pour, edges)']


def end_title(ctx, t):
    """the title: the word fills up with juice, a step for every drop off the edge, and holds; the module's name under it"""
    if t < TITLE_IN:
        return
    a = C.smooth(C.lin(t, TITLE_IN, TITLE_IN + 0.35))
    k = sum(C.out_cubic(C.lin(t, tl, tl + 0.4)) for tl in LANDS10) / len(LANDS10)
    x, y, size = 1240, 420, 210
    C.group(ctx, lambda: K.fill_up(ctx, 'LIQUID', x, y, size, k, t=t, col=Q.tone('juice'),
                                   back=C.mixc(S.col('wall'), S.ink, 0.13), fname='display'), a)
    C.log_box(ctx, x - 340, y - size, 680, size, 'end title')
    b = C.smooth(C.lin(t, LANDS10[-1], LANDS10[-1] + 0.35))
    if b > 0:
        look.pill(ctx, 'motionkit.liquid', x, y + 80, 34, fill=C.alpha(S.ink, b), col=C.alpha(S.paper, b), fname='mono',
                  shadow=False, tag='end name')


TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {
    T6: tr.iris(x=ICE_END['x'], y=ICE_END['y']),
    T7: tr.wipe(angle=0),
    T8: tr.dissolve(0.5),
    T9: tr.push(x=960, y=560),
    T10: tr.whip(angle=180),
}


def post(fr, t):
    """the finish over every frame: a light vignette"""
    return fx.vignette(fr, 0.12)


def _tune_jug():
    """find JUG_TILT (so each pour leaves the next fifth in the jug) and JUG_AIM (so each stream lands in the middle
    of its vessel) by bisection on the measured pours; prints the numbers to paste above"""
    tilt, aim = list(JUG_TILT), list(JUG_AIM)
    want = JUG_STEP * Q.vessel('tall', JUG_H).cap
    for i in range(4):
        for _ in range(2):
            lo, hi = 20.0, 135.0
            for _ in range(12):
                tilt[i] = (lo + hi) / 2
                jug, out = make_pours(tilt, aim, i + 1)
                d, p = out[i]
                if d.vol_at(T7 + 6) + p.spilled(T7 + 6) < want:
                    lo = tilt[i]
                else:
                    hi = tilt[i]
            m = p.dv > 0
            aim[i] += float((p.land_p[m, 0] * p.dv[m]).sum() / p.dv[m].sum()) - XS7[i]
        best = None
        for da in range(-60, 61, 10):                          # then the aim that misses least
            a_ = list(aim); a_[i] += da
            jug, out = make_pours(tilt, a_, i + 1)
            miss = out[i][1].spilled(T7 + 6)
            if best is None or miss < best[0]:
                best = (miss, da)
        aim[i] += best[1]
        jug, out = make_pours(tilt, aim, i + 1)
        d, p = out[i]
        print(i, f'tilt {tilt[i]:.3f}', f'aim {aim[i]:.1f}', f'landed {d.vol_at(T7 + 6):.0f}', f'missed {p.spilled(T7 + 6):.0f}',
              f'lands {p.starts()[1] - _pour_t(i):.3f} s after the tip')
    print('JUG_TILT =', tuple(round(v, 3) for v in tilt))
    print('JUG_AIM =', tuple(round(v, 1) for v in aim))


if __name__ == '__main__' and '--tune-jug' in sys.argv:
    _tune_jug()
