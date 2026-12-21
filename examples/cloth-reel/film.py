"""CLOTH REEL: the things that hang and blow of motionkit/cloth.py, one a shot, each named on screen. A demo and
review film.

    python -m motionkit.storyboard examples/cloth-reel/storyboard.csv --film examples/cloth-reel/film.py
    python -m motionkit.render examples/cloth-reel/film.py --check
    python -m motionkit.pace examples/cloth-reel/film.py
    python -m motionkit.render examples/cloth-reel/film.py --sheet out/cloth/reel-sheet.png
    python -m motionkit.preview examples/cloth-reel/film.py --out out/cloth

The wind gets up. A café at night is so still that only a slammed door moves its lamp; outside, a gust knocks the
sign on its chains, the bunting over the street lifts, the washing fills, a flag cracks, a runner's cape flies, a
scarf streams, the windsock at the airfield fills, and a kite rides it all. The wind's speed, top right, only grows.
Every shot is one or two bars of the music bed; knocks, gusts and stops land on its beats.
"""
import math, os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, scenes, depth, amb
from motionkit import cloth as K, transitions as tr
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=11)  # a bright bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CUES = []
KMH = []                                    # the wind's speed in each shot: the running object
LABELS = []                                 # [(t0, t1, heading, wind before, wind)] of each shot, for the overlay
NAMES = {}                                  # t0 -> the names a shot returned when it was drawn

CAFE = scenes.load('cowork-cafe')
STREET = scenes.load('city-street')
HOME = scenes.load('doorstep')
PARK = scenes.load('park')
APRON = scenes.load('airport-apron')


def tags(ctx, title, names, kmh, a=1.0):
    """the shot's heading, the wind's speed top right, the names of the functions at work in a row at the foot; the
    heading and the names at strength a (they fade out into a seam and in after it), the wind's speed always whole"""
    def words():
        w, _ = C.pill_size(title, 34, 'display')
        look.pill(ctx, title, 96 + w / 2, 100, 34, fill='ink', col='paper', fname='display', shadow=False, tag='heading')
        x = 96
        for i, n in enumerate(names or ()):
            w, _ = C.pill_size(n, 27, 'mono')
            look.pill(ctx, n, x + w / 2, 1000, 27, fill='paper', col='ink', fname='mono', shadow=False, tag=f'name {i}')
            x += w + 18
    C.group(ctx, words, a)
    s = f'wind {kmh:.0f} km/h'
    w, _ = C.pill_size(s, 30, 'mono')
    look.pill(ctx, s, C.W - 96 - w / 2, 100, 30, fill='accent', col='ink', fname='mono', shadow=False, tag='wind')


def shot(title, bars, kmh):
    """add the function as the next shot, `bars` bars long, the wind at kmh; it returns the names to show"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0
        k0 = KMH[-1] if KMH else kmh
        KMH.append(kmh)

        def run(ctx, t, fn=fn, t0=t0):
            NAMES[t0] = fn(ctx, t, t - t0, t0)             # the overlay draws them, above the seams
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + bars * BAR, run))
        LABELS.append((t0, t0 + bars * BAR, title, k0, kmh))
        return fn
    return put


@contextmanager
def cam(ctx, z, x, y):
    """draw the place as a camera at zoom z centred on (x, y) sees it (a scene's framing is such a key)"""
    with C.at(ctx, C.W / 2, C.H / 2, scale=z):
        ctx.translate(-x, -y)
        yield


def fill_frame(ctx, col):
    """the whole frame in one colour (it runs past the edges, under any camera move)"""
    with C.bleed():
        C.rect(ctx, -60, -60, C.W + 120, C.H + 120, S.col(col) if isinstance(col, str) else col)


# ---------- 1: 0.0 - 2.5  a café at night: a slammed door swings the lamp ----------
T1 = 0.0
A1 = CAFE.layout()
LAMP = K.Pendant((A1['table'][0] - 60, 150), 300, 60, knocks=[(T1 + BEAT, (330, 0, 110))], t0=T1)
CUES += [(T1 + BEAT, 'thud')]


@shot('A LAMP SWINGS', 1, 0)
def lamp(ctx, t, lt, t0):
    """a café at night, the air quite still: the door slams on beat 2, the lamp swings, its light sweeps the table"""
    z, x, y = CAFE.framings()['close']
    with cam(ctx, z * (1.0 + 0.05 * lt / BAR), x, y + 20):
        CAFE.back(ctx, t, 1.0)
        LAMP.draw(ctx, t, col='accent', floor=A1['table'][1])
        CAFE.front(ctx, t, 1.0)
    return ['Pendant(ceiling, drop, r, knocks=[(t, dv)])', '.draw(ctx, t, floor=y)']


# ---------- 2: 2.5 - 5.0  the café's sign outside, knocked by the first gust ----------
T2 = SHOTS[-1][1]
A2 = STREET.layout()
SX2, SY2 = A2['window'][0] + A2['window'][2] + 150, A2['window'][1] - 50
SIGN = K.Sign((SX2 - 70, SY2), (SX2 + 70, SY2), 170, 96, drop=56, knocks=[(T2 + BEAT, (300, 0, -240), (0.15, 0.8))],
              t0=T2)
CUES += [(T2 + BEAT - 0.12, 'whoosh'), (T2 + 3 * BEAT, 'tick')]


def sign_face(c2, w, h):
    """the board's face: a painted panel and the word"""
    look.block(c2, lambda: C.rrect(c2, 7, 7, w - 14, h - 14, 9), C.mixc(S.col('wood'), S.paper, 0.3), shadow=False)
    C.text(c2, 'OPEN', w / 2, h / 2 + 13, 38, S.ink, 'display', 'c')


@shot('A SIGN ON CHAINS', 1, 10)
def sign(ctx, t, lt, t0):
    """outside, the first gust knocks the café's sign on beat 2: it swings and turns on its chains and settles"""
    z, x, y = STREET.framings()['close']
    with cam(ctx, z * 1.15, SX2 - 60, SY2 + 90):
        STREET.back(ctx, t, 0.85)
        C.rect(ctx, SX2 - 110, SY2 - 6, 220, 8, C.mixc(S.col('metal'), S.ink, 0.35), 3)
        SIGN.draw(ctx, t, face=sign_face, bracket=False)
        STREET.front(ctx, t, 0.85)
    return ['Sign(a, b, w, h, drop, knocks=[(t, dv, (u, v))])', '.draw(ctx, t, face=fn)']


# ---------- 3: 5.0 - 7.5  bunting over the street ----------
T3 = SHOTS[-1][1]
W3 = K.Wind(1500, gusts=0.9, seed=8, z=0.8, every=2.2)
BUNT = [K.Bunting((-40, 300), (990, 350), n=8, wind=W3, t0=T3, size=86),
        K.Bunting((990, 350), (1960, 290), n=8, wind=W3, t0=T3, size=86,
                  cols=('alarm', 'paper', 'secondary', 'accent'))]
CUES += [(T3 + BEAT, 'whoosh'), (T3 + 3 * BEAT, 'blip')]


@shot('BUNTING', 1, 15)
def bunting(ctx, t, lt, t0):
    """the street: two strings of pennants across it swing up toward us in the gusts and fall back"""
    with cam(ctx, 1.28 - 0.06 * lt / BAR, 940, 470):
        STREET.back(ctx, t, 0.0)
        for b in BUNT:
            b.draw(ctx, t)
        for x, y in ((990, 350), (1960, 290)):                    # the hooks in the walls they are tied to
            C.circle(ctx, x, y, 9, C.mixc(S.col('metal'), S.ink, 0.45))
            C.circle(ctx, x, y, 4, C.mixc(S.col('metal'), S.paper, 0.3))
        STREET.front(ctx, t, 0.0)
    return ['Bunting(a, b, n, wind=Wind(speed, gusts))', '.draw(ctx, t)']


# ---------- 4: 7.5 - 10.0  the washing in the front garden ----------
T4 = SHOTS[-1][1]
A4 = HOME.layout()
G4 = A4['ground']
W4 = K.Wind(lambda t: K.gust(t, T4 + 2 * BEAT - 0.3, 1.4, 900, 900), gusts=0.4, seed=12, z=0.7, angle=4)
LINE = K.Washing((330, 520), (1330, 535), n=40, sag=0.04, wind=W4, t0=T4, items=[
    (5, 6, 190, K.Stripes(('alarm', 'paper', 'alarm'), axis='h', widths=(0.7, 0.1, 0.2))),
    (15, 5, 150, 'soft'),
    (24, 7, 210, K.Stripes(('primary', 'paper', 'primary', 'paper', 'primary'))),
    (34, 3, 110, 'accent')])
CUES += [(T4 + 2 * BEAT, 'whoosh')]


@shot('THE WASHING', 1, 20)
def washing(ctx, t, lt, t0):
    """the washing on its line in the front garden: the gust on beat 3 lifts every towel and the line swings"""
    z, x, y = HOME.framings()['medium']
    with cam(ctx, z, x + 60, y):
        HOME.back(ctx, t, 0.0)
        for px, py in ((330, 520), (1330, 535)):
            K.pole(ctx, px, G4, py - 20, 9, 'wood', finial=False, base=False)
        LINE.draw(ctx, t)
        HOME.front(ctx, t, 0.0)
    return ['Washing(a, b, items=[(first, cells, h, design)], wind)', '.draw(ctx, t)']


# ---------- 5: 10.0 - 12.5  a flag fills the frame ----------
T5 = SHOTS[-1][1]
W5 = K.Wind(1800, gusts=0.8, seed=11, every=1.6)
FLAG = K.Flag(150, 880, 700, w=420, fh=270, wind=W5, t0=T5,
              design=K.Emblem(K.Stripes(('secondary', 'paper', 'secondary')), 'star', 0.42, 0.5, 0.27, 'accent'))
CUES += [(T5 + BEAT, 'whoosh'), (T5 + 3 * BEAT, 'pop')]


@shot('A FLAG', 1, 25)
def flag(ctx, t, lt, t0):
    """the flag alone on a flat ground: it cracks and ripples, its far corner snapping in the gusts"""
    fill_frame(ctx, 'primary')
    with C.bleed():
        for i in range(7):                                       # streaks of air going by
            y = 170 + i * 120
            x = ((t * (900 + 140 * i) + 330 * i) % 2600) - 500
            C.rect(ctx, x, y, 260 + 40 * (i % 3), 8, C.alpha(S.paper, 0.16), 4)
    with C.at(ctx, 700, 560, scale=2.3 + 0.12 * lt / BAR):
        ctx.translate(-300, -330)
        FLAG.draw(ctx, t)
    return ['Flag(x, y, h, w, fh, wind, design=Emblem(Stripes(...)))', '.draw(ctx, t)']


# ---------- 6: 12.5 - 17.5  a runner in a cape ----------
T6 = SHOTS[-1][1]
A6 = PARK.layout()
F6, H6 = A6['floor'] + 24, A6['person_h']
STOP6 = T6 + BAR + BEAT                                          # the stop lands on the second bar's second beat
XS6, PS6 = K.walker('pop-sam', 300, 1240, F6, H6, 30, T6 + 0.25, STOP6, run=True, ramp=0.45)
CAPE = K.Cape(lambda t: K.rig('pop-sam', XS6(t), F6, H6, pose=PS6(t), yaw=30), t0=T6, outer='alarm', lining='primary')
CUES += [(T6 + 0.25, 'whoosh'), (STOP6, 'thud'), (STOP6 + 2 * BEAT, 'tick')]


@shot('A CAPE', 2, 30)
def cape(ctx, t, lt, t0):
    """a runner in a cape: it lags the start, fills and flies on the run, swings on past the stop on the beat, settles"""
    cx = C.mix(720, 1200, C.smooth(C.clamp((t - T6 - 0.3) / (STOP6 - T6 + 0.3))))   # the camera follows, then holds
    with cam(ctx, 1.55, cx, 560):
        PARK.back(ctx, t, 0.0)
        K.wear(ctx, t, [CAPE], 'pop-sam', XS6(t), F6, H6, pose=PS6(t), yaw=30, expr='happy')
        PARK.front(ctx, t, 0.0)
    return ['Cape(lambda t: rig(...))', 'wear(ctx, t, [cape], ...)', 'walker(...)']


# ---------- 7: 17.5 - 20.0  a scarf in a gust ----------
T7 = SHOTS[-1][1]
W7 = K.Wind(lambda t: K.gust(t, T7 + BEAT - 0.1, 1.6, 500, 1900), gusts=0.3, seed=21, angle=180, z=-0.3)
SCARF = K.Scarf(lambda t: K.rig('pop-iris', 1010, F6, H6, pose='hands-on-hips', yaw=35), wind=W7, t0=T7,
                cols=('accent', 'alarm'), length=0.5)
CUES += [(T7 + BEAT, 'whoosh'), (T7 + 3 * BEAT, 'blip')]


@shot('A SCARF', 1, 35)
def scarf(ctx, t, lt, t0):
    """she stands in the park as the gust comes on beat 2: the scarf's tails lift and stream out, then fall"""
    with cam(ctx, 2.0 + 0.06 * lt / BAR, 1010, 600):
        PARK.back(ctx, t, 0.15)
        K.wear(ctx, t, [SCARF], 'pop-iris', 1010, F6, H6, pose='hands-on-hips', yaw=35, expr='happy')
        PARK.front(ctx, t, 0.15)
    return ['Scarf(lambda t: rig(...), wind)', 'wear(ctx, t, [scarf], ...)']


# ---------- 8: 20.0 - 22.5  the windsock at the airfield fills ----------
T8 = SHOTS[-1][1]
A8 = APRON.layout()
W8 = K.Wind(lambda t: 250 + 1450 * C.smooth(C.clamp((t - T8 - 0.2) / (2 * BEAT))), gusts=0.4, seed=2, angle=0)
SOCK = K.Windsock(1560, A8['floor'] + 40, 330, wind=W8, t0=T8)
CUES += [(T8 + 0.2, 'riser'), (T8 + 2 * BEAT, 'ding')]


@shot('A WINDSOCK', 1, 45)
def windsock(ctx, t, lt, t0):
    """the airfield: the windsock hangs slack, lifts, fills on beat 3 and flies straight out"""
    with cam(ctx, 1.45, 1262, 640):
        APRON.back(ctx, t, 0.0)
        SOCK.draw(ctx, t)
        APRON.front(ctx, t, 0.0)
    return ['Windsock(x, y, h, wind)', '.fill(t)', '.draw(ctx, t)']


# ---------- 9: 22.5 - 27.5  a kite rides it all ----------
T9 = SHOTS[-1][1]
X9, Y9, H9 = 330, 1010, 300                                      # small on the hill top: the sky is the picture
R9 = K.rig('pop-nana', X9, Y9, H9, pose='point-up', yaw=60)
HAND9 = K.joint(R9, 'handR')
W9 = K.Wind(1400, gusts=0.9, seed=6, every=2.0)
KITE = K.Kite((HAND9[0], HAND9[1]), 900, 120, wind=W9, t0=T9, cols=('alarm', 'accent'), angle=46)
END9 = T9 + 4 * BEAT                                             # the title lands with 2.5 s still to read it
CUES += [(T9 + BEAT, 'whoosh'), (T9 + 2 * BEAT, 'pop'), (END9, 'ding')]


@shot('A KITE', 2, 50)
def kite(ctx, t, lt, t0):
    """up on the park's hill, the sky: a kite rides the wind, dives and swoops in the gusts, its tail streaming"""
    depth.sky(ctx, top='sky', bottom='paper')
    amb.clouds(ctx, t, n=4, seed=9, y=(120, 520), speed=(30, 60))
    with cam(ctx, 1.0 + 0.04 * C.smooth(C.clamp(lt / (2 * BAR))), 960, 540):
        depth.hills(ctx, 960, 40, C.mixc(S.col('plant'), S.paper, 0.35), seed=3)
        with C.bleed():
            look.block(ctx, lambda: C.oval(ctx, X9 + 60, Y9 + 230, 620, 260), 'plant', shadow=False)
        K.wear(ctx, t, [], 'pop-nana', X9, Y9, H9, pose='point-up', yaw=60, expr='happy')
        KITE.draw(ctx, t)
    k = C.smooth(C.lin(t, END9, END9 + 0.45))
    if k > 0:
        look.pill(ctx, 'motionkit.cloth', 820, 640 - 20 * (1 - k), 58, fill=C.alpha(S.ink, k), col=C.alpha(S.paper, k),
                  fname='display', shadow=False, tag='end title')
    return ['Kite(hand, line, size, wind)', '.draw(ctx, t)']


DUR = SHOTS[-1][1]
FADES = (0.5, 0.6)      # the fade to black is short: the last words land late
TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {
    T2: tr.wind(angle=0),
    T4: tr.wipe(angle=0),
    T5: tr.iris(x=700, y=560),
    T6: tr.push(x=960, y=560),
    T8: tr.whip(angle=0),
    T9: tr.dissolve(0.5),
}


def overlay(ctx, t):
    """the shot's heading and names above the seams (they never ride through one: docs/RULES.md); the wind's speed
    stays put and counts up on beat 1 of each shot"""
    t0, t1, title, k0, kmh = next((x for x in LABELS if x[0] <= t < x[1]), LABELS[-1])
    tags(ctx, title, NAMES.get(t0), C.mix(k0, kmh, C.smooth(C.clamp((t - t0) / BEAT))), tr.words_alpha(SEAMS, t))


def post(fr, t):
    return fx.vignette(fr, 0.12)
