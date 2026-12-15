"""LIQUID REEL: the liquids of motionkit/liquid.py, one effect a shot, each named on screen. A demo and review film.

    python -m motionkit.storyboard examples/liquid-reel/storyboard.csv --film examples/liquid-reel/film.py
    python -m motionkit.render examples/liquid-reel/film.py --check
    python -m motionkit.pace examples/liquid-reel/film.py
    python -m motionkit.render examples/liquid-reel/film.py --sheet out/liquid/reel-sheet.png
    python -m motionkit.preview examples/liquid-reel/film.py --out out/liquid

The water grows from shot to shot: one drop from a tap, a glass under it, a pour, a slide, ice, a mug, the same
volume in six vessels, a puddle in the rain, the sea; then the glass from the pour is knocked over and spills. Every
shot is one or two bars of the music bed; drops, splashes and stops land on its beats.
"""
import math, os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, depth, amb
from motionkit import liquid as Q, transitions as tr
from motionkit import props as P, buildings as B
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=7)  # a bright bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CUES = []


def tags(ctx, title, names):
    """the shot's heading, and the names of the functions at work in a row at the foot"""
    w, _ = C.pill_size(title, 34, 'display')
    look.pill(ctx, title, 96 + w / 2, 100, 34, fill='ink', col='paper', fname='display', shadow=False, tag='heading')
    x = 96
    for i, n in enumerate(names or ()):
        w, _ = C.pill_size(n, 27, 'mono')
        look.pill(ctx, n, x + w / 2, 1000, 27, fill='paper', col='ink', fname='mono', shadow=False, tag=f'name {i}')
        x += w + 18


def shot(title, bars):
    """add the function as the next shot, `bars` bars long; it returns the names to show"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0

        def run(ctx, t, fn=fn, t0=t0):
            tags(ctx, title, fn(ctx, t, t - t0, t0))
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + bars * BAR, run))
        return fn
    return put


@contextmanager
def view(ctx, z, x=960, y=540):
    """draw the scene inside a slow push or pull about (x, y): z > 1 is closer (the shot's names stay put)"""
    with C.at(ctx, x, y, scale=z):
        ctx.translate(-x, -y)
        yield


def fill_frame(ctx, col):
    """the whole frame in one colour (it runs past the edges, under any camera move)"""
    with C.bleed():
        C.rect(ctx, -60, -60, C.W + 120, C.H + 120, S.col(col) if isinstance(col, str) else col)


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


def tap(ctx, x, y, k=1.0):
    """a chrome tap out of the wall on the left, its nozzle's mouth at (x, y)"""
    m = S.col('metal')
    lit, dark = C.mixc(m, S.paper, 0.45), C.mixc(m, S.ink, 0.25)
    with C.bleed():
        look.block(ctx, lambda: C.rrect(ctx, x - 470 * k, y - 160 * k, 470 * k + 26 * k, 52 * k, 24 * k), m, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - 26 * k, y - 150 * k, 52 * k, 150 * k, 18 * k), m, shadow=False)
        C.rect(ctx, x - 470 * k, y - 152 * k, 470 * k, 10 * k, lit, 5 * k)
        C.rect(ctx, x - 16 * k, y - 120 * k, 10 * k, 112 * k, lit, 5 * k)
        C.rect(ctx, x - 30 * k, y - 10 * k, 60 * k, 12 * k, dark, 6 * k)
        look.block(ctx, lambda: C.rrect(ctx, x - 330 * k, y - 236 * k, 46 * k, 80 * k, 14 * k), dark, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x - 390 * k, y - 252 * k, 166 * k, 34 * k, 17 * k), m, shadow=False)


def first_drop(t_land, period, y, to, size):
    """the t0 of drip(...) whose drops land at t_land (and every period after)"""
    tf = Q.drip_times(0.0, period, y, to, size, 3 * period)[0]
    return t_land - tf


# ---------- 1: 0.0 - 2.5 ----------
D1 = dict(x=960, y=420, period=2 * BEAT, size=36, to=880, col='water', seed=3, flat=0.3)
D1['t0'] = first_drop(BEAT, D1['period'], D1['y'], D1['to'], D1['size'])
CUES += [(BEAT, 'blip'), (3 * BEAT, 'blip')]


@shot('A TAP THAT DRIPS', 1)
def drips(ctx, t, lt, t0):
    """one drop at a time from a tap: it swells, necks, lets go on the beat before, falls and splats on the steel"""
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
    tap(ctx, D1['x'], D1['y'], 2.0)
    r = Q.drip(ctx, t, **D1)
    return ['drip(ctx, t, x, y, period, size, to)', 'drip_times(...)', r['phase']]


# ---------- 2: 2.5 - 5.0 ----------
G2 = Q.Fill('glass', 600, vol=0.56, col='water', pose=(960, 1000, 0.0))
SY2 = G2.surface(0.0)['y']
D2 = dict(x=960, y=150, period=2 * BEAT, size=19, to=SY2, into='liquid', col='water', seed=5)
D2['t0'] = first_drop(BAR + BEAT, D2['period'], D2['y'], D2['to'], D2['size'])
for _tl in (BAR + BEAT, BAR + 3 * BEAT):
    G2.kick(_tl, 960, 7.0)
CUES += [(BAR + BEAT, 'blip'), (BAR + 3 * BEAT, 'blip')]


@shot('DROPS INTO LIQUID', 1)
def into_glass(ctx, t, lt, t0):
    """under the tap a glass: each drop goes in with a small crown and a jet, and rings run over the surface"""
    with view(ctx, 1.0 + 0.1 * C.smooth(lt / BAR), 960, SY2):
        return _into_glass(ctx, t)


def _into_glass(ctx, t):
    tiles(ctx, C.mixc(S.col('secondary'), S.paper, 0.5), 180)
    worktop(ctx, 1000, 'wood', 40)
    tap(ctx, D2['x'], D2['y'], 1.3)
    S_ = G2.surface(t)
    G2.back(ctx, t)
    G2.liquid(ctx, t, S_)
    Q.drip(ctx, t, **D2)
    G2.front(ctx, t)
    return ["drip(..., into='liquid')", 'Fill.kick(t, x)', 'rings']


# ---------- 3: 5.0 - 10.0 ----------
TOP3 = 900
GL3 = Q.Fill('glass', 300, vol=0.03, col='juice', pose=(860, TOP3, 0.0))


def bottle_pose(t):
    """the bottle is lifted, tipped over the glass, held while it pours, and set back down"""
    k = C.smooth(C.lin(t, 2 * BAR + 0.4, 2 * BAR + 1.25)) - C.smooth(C.lin(t, 4 * BAR - 1.4, 4 * BAR - 0.55))
    a = -2.05 * k
    px, py = 1130 - 62 * k, TOP3 - 190 - 240 * k
    return px - math.sin(a) * 190, py + math.cos(a) * 190, a


BT3 = Q.Fill('bottle', 380, vol=0.85, col='juice', pose=bottle_pose, label='light')
P3 = Q.Pour(BT3, GL3, t0=2 * BAR, t1=4 * BAR, floor=TOP3, seed=3)
_on, _hit = P3.starts()
CUES += [(_hit, 'pop'), (4 * BAR - 0.55, 'tick')]


@shot('A POUR', 2)
def pour(ctx, t, lt, t0):
    """a bottle tips over a glass: the stream arcs from its lip, glugs, thins as it falls; the level rises by what lands"""
    with view(ctx, 1.12 + 0.1 * C.smooth(lt / (2 * BAR)), 920, 700):
        _pour(ctx, t)
    return ['Pour(bottle, glass, t0, t1)', 'Fill.level', f'glass {GL3.vol(t):.0%}']


def _pour(ctx, t):
    fill_frame(ctx, 'wall')
    P.window(ctx, 360, 400, 480, 440, t=t)
    P.counter(ctx, -80, C.W + 80, TOP3 + 340 * 1.06, 340, col='secondary')
    P3.draw(ctx, t)


# ---------- 4: 10.0 - 12.5 ----------
T4 = 4 * BAR


def slide_pose(t):
    """slid along the bar from the left: it slows and stops on the beat"""
    u = C.clamp((t - T4 + 0.25) / (BEAT * 2 + 0.25))
    return 160 + 1240 * (1 - (1 - u) ** 2.4), 830, 0.0


GL4 = Q.Fill('glass', 380, vol=0.62, col='juice', pose=slide_pose)
CUES += [(T4 + 0.05, 'whoosh'), (T4 + 2 * BEAT, 'tick')]


@shot('SLIDE AND STOP', 1)
def slide(ctx, t, lt, t0):
    """the full glass slides down the bar and stops: the surface leans back, swings past level and settles"""
    fill_frame(ctx, C.mixc(S.primary, S.paper, 0.62))
    with C.bleed():
        for i in range(6):
            C.rect(ctx, 120 + i * 320, 160, 200, 300, C.alpha(S.paper, 0.35), 16)
    worktop(ctx, 790, 'wood', 110)
    x, y, a = GL4.at(t)
    v = (GL4.at(t + 0.02)[0] - GL4.at(t - 0.02)[0]) / 0.04
    k = C.clamp(v / 1400)
    if k > 0.05:                                               # speed lines while it slides
        for j, dy in enumerate((-260, -170, -80)):
            C.rect(ctx, x - 190 - 300 * k - 50 * j, y + dy, 240 * k, 10, C.alpha(S.paper, 0.8 * k), 5)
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


@shot('SOMETHING DROPPED IN', 1)
def ice_in(ctx, t, lt, t0):
    """an ice cube falls into soda: a crown, drops on arcs, a jet that throws one drop; it bobs; the level rises"""
    fill_frame(ctx, 'soft')
    with C.bleed():
        for i, (x, y, r) in enumerate(((300, 260, 150), (1620, 330, 210), (1450, 820, 120), (420, 760, 90))):
            C.circle(ctx, x, y, r, C.alpha(S.paper, 0.22))
    worktop(ctx, 930, 'soft', 50)
    st = ice(t)
    S_ = GL5.surface(t)
    GL5.back(ctx, t)
    GL5.liquid(ctx, t, S_)

    def cube(c2):
        with C.at(c2, st['x'], st['y'], rot=st['rot']):
            look.block(c2, lambda: C.rrect(c2, -CUBE / 2, -CUBE / 2, CUBE, CUBE, 22), C.alpha(C.mixc(S.paper, S.col('sky'), 0.3), 0.88), shadow=False)
            C.rect(c2, -CUBE * 0.3, -CUBE * 0.3, CUBE * 0.2, CUBE * 0.48, C.alpha(S.paper, 0.75), 8)
    cube(ctx)
    with GL5.inside(ctx, t, S_):
        Q.fizz(ctx, t, GL5, rate=26, S_=S_, loop=BAR)
    Q.splash(ctx, t, HIT5, 960, SY5, 200, col='soda', seed=2, flat=GL5.V.view)
    GL5.front(ctx, t)
    return ['drop_in(t, t_hit, ...)', 'splash(ctx, t, t0, x, y)', 'fizz(ctx, t, glass)']


# ---------- 6: 15.0 - 17.5 ----------
T6 = 6 * BAR
TOP6 = 760
MUG = Q.Fill('mug', 290, vol=0.9, col='coffee', body='primary', pose=(1180, TOP6, 0.0))
SY6 = MUG.surface(0.0)['y']
HIT6 = T6 + 2 * BEAT
CUES += [(HIT6, 'blip')]


@shot('STEAM', 1)
def steam_(ctx, t, lt, t0):
    """a hot mug by the window: steam curls up and fades, on a loop of one bar; a sugar lump goes in on the beat"""
    fill_frame(ctx, C.mixc(S.secondary, S.ink, 0.45))
    P.window(ctx, 560, 400, 560, 470, t=t)
    P.cafe_table(ctx, 1180, C.H + 60, 780, C.H + 60 - TOP6)
    MUG.back(ctx, t)
    S_ = MUG.surface(t)
    MUG.liquid(ctx, t, S_)
    st = Q.drop_in(t, HIT6, 1180, 560, SY6, size=44, floats=0.0, bottom=SY6 + 90)
    if st['phase'] in ('fall', 'plunge'):
        look.block(ctx, lambda: C.rrect(ctx, st['x'] - 22, st['y'] - 22, 44, 44, 7), 'paper', shadow=False)
    Q.splash(ctx, t, HIT6, 1180, SY6, 90, col='coffee', seed=4, flat=MUG.V.view, k=0.6, drops=6)
    MUG.front(ctx, t)
    Q.steam(ctx, t, 1180, SY6 - 6, 220, h=380, col='light', a=0.75, loop=BAR, seed=2)
    return ['steam(ctx, t, x, y, w, loop)', "Fill('mug')", 'splash(k=0.6)']


# ---------- 7: 17.5 - 20.0 ----------
T7 = 7 * BAR
KINDS7 = ('glass', 'tall', 'jar', 'bottle', 'flask')
AREA7 = 24000.0


def _fill7(i):
    f = Q.Fill(KINDS7[i], 380, col=('juice', 'slime', 'paint', 'soda', 'wine')[i], pose=(300 + i * 330, 860, 0.0))
    t_on = T7 + 0.15 + i * BEAT / 2
    f.vol = lambda t, f=f, t_on=t_on: AREA7 / f.V.cap * C.smooth(C.lin(t, t_on, t_on + 0.55))
    return f


F7 = [_fill7(i) for i in range(len(KINDS7))]
CUES += [(T7 + 0.15 + i * BEAT, 'tick') for i in range(3)]


@shot('ONE VOLUME, FIVE LEVELS', 1)
def same_volume(ctx, t, lt, t0):
    """the same amount in five shapes: each level comes from the vessel's own profile, a narrow neck rises highest"""
    fill_frame(ctx, 'accent')
    with C.bleed():
        C.rect(ctx, -60, 860, C.W + 120, C.H, C.mixc(S.accent, S.ink, 0.12))
    for f in F7:
        f.draw(ctx, t)
    k0 = C.smooth(C.lin(t, T7 + 0.2, T7 + 0.6))
    if k0 > 0:
        look.pill(ctx, 'the same amount in each', C.W / 2, 250 - 20 * (1 - k0), 34, fill=C.alpha(S.ink, k0),
                  col=C.alpha(S.paper, k0), fname='display', shadow=False, tag='same')
    for i, f in enumerate(F7):
        t_on = T7 + 0.15 + i * BEAT / 2
        k = C.smooth(C.lin(t, t_on + 0.35, t_on + 0.7))
        if k > 0:
            x, y, _ = f.at(t)
            look.pill(ctx, f'{f.vol(t):.0%} full', x, y - f.h - 50 + 16 * (1 - k), 26, fill=C.alpha(S.paper, k),
                      col=C.alpha(S.ink, k), fname='mono', shadow=False, tag=f'level {i}')
    return ['Fill(kind, h, vol=area / cap)', 'the level from the profile']


# ---------- 8: 20.0 - 22.5 ----------
T8 = 8 * BAR


@shot('RAIN ON A PUDDLE', 1)
def rainy(ctx, t, lt, t0):
    """a street at night in the rain: streaks over everything, and every drop that lands in the puddle rings it"""
    depth.sky(ctx, top='night', bottom='panel')
    B.skyline(ctx, -60, C.W + 60, 640, 360, seed=3, col=C.mixc(S.col('panel'), S.col('night'), 0.4), lit=1.0, t=t)
    with C.bleed():
        C.rect(ctx, -60, 640, C.W + 120, C.H, S.col('road'))
        C.rect(ctx, -60, 640, C.W + 120, 20, C.mixc(S.col('road'), S.paper, 0.15))
    B.street_lamp(ctx, 1560, 700, 560, lit=1.0, t=t)
    Q.puddle(ctx, t, 820, 820, 1080, rain=10, loop=BAR, seed=4, sky='lamp', h=190)
    Q.rain(ctx, t, rate=60, loop=BAR, col='light', a=0.42, seed=2)
    return ['rain(ctx, t)', 'puddle(ctx, t, x, y, w, rain)', 'rings']


# ---------- 9: 22.5 - 27.5 ----------
T9 = 9 * BAR
SEA_Y, AMP9, LOOP9 = 560, 26, 2 * BAR
HIT9 = T9 + 2 * BEAT
BX9 = 930


def _band(t, i=1):
    """the wave line the bottle rides: the sea's band i, drawn the same way"""
    k = i / 2
    return Q.wave_line(t, -60, C.W + 60, SEA_Y + i * AMP9 * 2.2, AMP9 * (0.55 + 0.45 * k), LOOP9, 2 + i * 11,
                       drift=1 if i % 2 == 0 else -1)


def bottle9(t):
    """thrown in from the left, it lands on the beat with a splash, rolls on the waves and settles to bobbing"""
    if t < HIT9:
        u = C.clamp((t - HIT9 + 0.7) / 0.7)
        y0, a0 = Q.ride(_band(HIT9), BX9)
        return C.mix(560, BX9, u), y0 + 6 - 560 * (1 - u * u), 1.22 + 0.8 * a0 + 2.2 * (1 - u)
    d = t - HIT9
    x = BX9 + 40 * math.sin(0.9 * d)
    y, a = Q.ride(_band(t), x)
    sink = 6 + 70 * math.exp(-d / 0.3) * math.sin(9 * d)     # it plunges, comes up, rides
    return x, y + sink, 1.22 + 0.8 * a


BT9 = Q.Fill('bottle', 290, vol=0.35, col='water', pose=bottle9, label='accent')
CUES += [(HIT9, 'pop')]


@shot('THE SEA', 2)
def seaside(ctx, t, lt, t0):
    """bands of rolling waves, far to near; a bottle thrown in rides the middle band, its water sloshing inside"""
    depth.sky(ctx, top='sky', bottom='paper')
    with C.bleed():
        C.circle(ctx, 1500, 300, 150, C.alpha(S.col('sun'), 0.35))
        C.circle(ctx, 1500, 300, 96, S.col('sun'))
    amb.clouds(ctx, t, n=3, seed=4, y=(140, 330))
    y_hit, _ = Q.ride(_band(HIT9), BX9)

    def mid(c2, i, P_):
        if i == 1:
            BT9.draw(c2, t)
            Q.splash(c2, t, HIT9, BX9, y_hit, 230, col='sea', seed=6, flat=0.26)
    Q.sea(ctx, t, SEA_Y, amp=AMP9, layers=3, loop=LOOP9, seed=2, after=mid)
    return ['sea(ctx, t, y, layers=3)', 'sea(after=fn) + ride(P, x)', 'splash']


# ---------- 10: 27.5 - 32.5 ----------
T10 = 11 * BAR
HIT10 = T10 + 2 * BEAT
TOP10, FRONT10, EDGE10 = 720, 880, 1520
GP10 = Q.tip('glass', 300, 700, 800, HIT10, side=1)
GL10 = Q.Fill('glass', 300, vol=0.72, col='juice', pose=GP10)
P10 = Q.Pour(GL10, None, t0=HIT10, t1=T10 + 2 * BAR, floor=806, seed=5)
SP10 = Q.Spill(None, 818, P10, col='juice', edges=(None, EDGE10, FRONT10), flat=0.34, spread=2.2, drip_to=1150, seed=4,
               side=-0.25)
CUES += [(HIT10, 'thud'), (T10 + 4 * BEAT + 1.25, 'ding')]


def orange(t):
    """an orange rolls in from the left, bumps the glass on the beat and rolls back a little"""
    r = 82
    x_hit = 700 - GL10.V.half((800 - (800 - r)) / 300, False) - r     # it touches the glass's wall at its own middle
    if t < HIT10:
        u = C.clamp((t - T10 + 0.3) / (HIT10 - T10 + 0.3))
        x = C.mix(-120, x_hit, 1 - (1 - u) ** 1.4)
    else:
        x = x_hit - 60 * C.out_cubic(C.clamp((t - HIT10) / 0.8))
    return x, 800 - r, x / r, r


@shot('KNOCKED OVER', 2)
def knocked(ctx, t, lt, t0):
    """the glass from the pour is knocked over: one gush, a puddle that spreads to the table's edge and drips off"""
    fill_frame(ctx, 'wall')
    P.window(ctx, 1660, 330, 400, 400, t=t)
    with C.bleed():
        C.rect(ctx, -60, FRONT10 + 150, C.W + 120, C.H, S.col('floor'))
    worktop(ctx, TOP10, 'wood', FRONT10 - TOP10, x1=EDGE10)
    with C.bleed():
        C.rect(ctx, -60, FRONT10 + 70, EDGE10 + 60, 80, C.mixc(S.col('wood'), S.ink, 0.3))
    SP10.draw(ctx, t)
    x, y, rot, r = orange(t)
    with C.at(ctx, x, y, rot=rot):
        look.block(ctx, lambda: ctx.arc(0, 0, r, 0, C.TAU), 'accent', shadow=False)
        C.circle(ctx, -r * 0.35, -r * 0.35, r * 0.2, C.alpha(S.paper, 0.5))
        C.rect(ctx, -4, -r - 10, 8, 16, S.col('wood'), 3)
    P10.draw(ctx, t)
    k = C.smooth(C.lin(t, T10 + 4 * BEAT + 1.25, T10 + 4 * BEAT + 1.7))
    if k > 0:
        look.pill(ctx, 'motionkit.liquid', C.W / 2, 300 - 20 * (1 - k), 54, fill=C.alpha(S.ink, k), col=C.alpha(S.paper, k),
                  fname='display', shadow=False, tag='end title')
    return ['tip(glass, t0)', 'Pour(glass, None, floor)', 'Spill(x, y, pour, edges)']


DUR = SHOTS[-1][1]
TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {
    T6: tr.iris(x=1180, y=600),
    T7: tr.wipe(angle=0),
    T8: tr.dissolve(0.5),
    T9: tr.push(x=960, y=560),
    T10: tr.whip(angle=180),
}


def post(fr, t):
    return fx.vignette(fr, 0.12)
