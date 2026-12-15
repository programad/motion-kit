"""LIGHT REEL: the drawn light of motionkit/light.py, one effect a shot, each named on screen. A demo and review film.

    python -m motionkit.render examples/light-reel/film.py --check
    python -m motionkit.pace examples/light-reel/film.py
    python -m motionkit.render examples/light-reel/film.py --sheet out/light/sheet.png
    python -m motionkit.preview examples/light-reel/film.py --out out/light

Every shot is two bars of the music bed and has ONE light as data (a `light.Light`, or the `light.day` of one
number). Everything the light does in that shot is worked out from it: move the light and the shadows, the rim, the
shafts, the flare and the window's patch all follow.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, vfx, depth, light
from motionkit import buildings as B, props as P, figure as F
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 100
BAR = 4 * 60 / BPM                          # 2.4 s
LEN = 2 * BAR                               # every shot is two bars
BED = dict(mood='dreamy', bpm=BPM, seed=4)  # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CUES = []
GY = 840                                    # the ground line of the outdoor shots


def tags(ctx, title, names):
    """the shot's heading, and the names of the functions at work: a row at the foot, or (name, x) under a thing"""
    w, _ = C.pill_size(title, 34, 'display')
    look.pill(ctx, title, 96 + w / 2, 100, 34, fill='ink', col='paper', fname='display', shadow=False, tag='heading')
    x = 96
    for i, n in enumerate(names or ()):
        if isinstance(n, str):
            w, _ = C.pill_size(n, 27, 'mono')
            n, cx, cy = n, x + w / 2, 990
            x += w + 18
        else:
            n, cx, cy = n if len(n) == 3 else (n[0], n[1], 990)
        look.pill(ctx, n, cx, cy, 27, fill='paper', col='ink', fname='mono', shadow=False, tag=f'name {i}')


def shot(title):
    """add the function as the next shot, two bars long; it returns the names to show"""
    def put(fn):
        t0 = len(SHOTS) * LEN

        def run(ctx, t, fn=fn, t0=t0):
            tags(ctx, title, fn(ctx, t, t - t0, t0))
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + LEN, run))
        return fn
    return put


def sun_disc(ctx, L, halo=5.0, a=0.6):
    """the light itself, drawn: its halo and its disc"""
    light.glow(ctx, L, L.r * halo, a)
    with C.bleed():
        C.circle(ctx, L.x, L.y, L.r, C.alpha(C.mixc(light._col(L.col), S.paper, 0.55), min(1.0, L.k * 1.5)))


def land(ctx, y, col, far=None):
    """the ground from y down, and a line of far hills on it"""
    with C.bleed():
        if far is not None:
            for i, (x, r) in enumerate(((180, 300), (640, 380), (1180, 330), (1660, 400))):
                ctx.save(); ctx.translate(x, y + 20); ctx.scale(1, 0.34)
                ctx.new_path(); ctx.arc(0, 0, r, 0, C.TAU); ctx.restore()
                C.fill(ctx, far)
        C.rect(ctx, -40, y, C.W + 80, C.H - y + 40, S.col(col))


# ---------- 1 ----------
@shot('TIME OF DAY')
def time_of_day(ctx, t, lt, t0):
    """one number runs the day: the sun's arc, the sky, the colour of the light, every shadow, the night"""
    x = C.clamp((lt - 2.0) / 0.9)                               # the clock runs fast through the day and slows for nightfall:
    k = 0.275 + 0.172 * lt - 0.098 * (0.9 * (x ** 3 - x ** 4 / 2) + max(0.0, lt - 2.9))   # one eased change of speed, no step
    D = light.day(k, horizon=700)
    L = D.light
    light.sky(ctx, D, t)
    land(ctx, 700, 'grass', C.mixc(S.col('grass'), D.bottom, 0.45))
    A = {}
    home = light.cutout(ctx, lambda: A.update(B.house(ctx, 520, GY, 440, lit=D.night, t=t, flip=True, shadow=False)), (250, GY - 720, 540, 730))
    tree = light.cutout(ctx, lambda: B.tree(ctx, 1520, GY, 520, t=t, seed=2, shadow=False), light.box(1520, GY, 520, 340, up=1.04))
    man = light.cutout(ctx, lambda: F.person(ctx, 1060, GY, 300, 'pop-max', 'stand', t=t), light.box(1060, GY, 300))
    for cut in (home, tree, man):                               # the shadows first: none falls over a thing
        light.cast(ctx, L, cut, ground=GY, a=0.34)
    light.lit(ctx, L, home, shade_a=0, rim_w=5)                 # a box takes no round form shade
    for cut in (tree, man):
        light.lit(ctx, L, cut, shade_a=0.14, rim_w=5)
    light.ambient(ctx, D)
    if D.night > 0.02:                                          # what glows by itself comes after the dark
        for x, y, w, h in A['windows']:
            C.rect(ctx, x, y, w, h, C.alpha(S.col('lamp'), 0.85 * D.night), 4)
            light.glow(ctx, light.Light(x + w / 2, y + h / 2, 'lamp', D.night), 150, 0.4)
    return [f'light.day({k:.2f})', 'light.sky', 'light.cast', 'light.ambient']


# ---------- 2 ----------
@shot('CAST SHADOWS')
def cast_shadows(ctx, t, lt, t0):
    """a light swings over and comes down: every shadow turns away from it and grows"""
    u = lt / LEN
    L = light.Light(C.mix(620, 1760, C.smooth(u)), 180 + 400 * u ** 2.4, 'sun', r=42)
    depth.sky(ctx, C.mixc(S.col('sky'), S.paper, 0.25), C.mixc(S.col('sky'), S.paper, 0.7))
    sun_disc(ctx, L)
    gy = 800
    land(ctx, gy, 'earth')
    ball = lambda: ctx.arc(1590, gy - 84, 84, 0, C.TAU)
    man = light.cutout(ctx, lambda: F.person(ctx, 560, gy, 400, 'pop-iris', 'wave', t=t), light.box(560, gy, 400))
    box_ = light.cutout(ctx, lambda: P.parcel(ctx, 960, gy, 220, shadow=False), light.box(960, gy, 240, 300, up=1.1))
    plant = light.cutout(ctx, lambda: P.plant(ctx, 1310, gy, 330, t=t, shadow=False), light.box(1310, gy, 330, 300, up=1.1))
    for cut in (man, box_, plant):
        light.cast(ctx, L, cut, ground=gy)
    light.cast(ctx, L, ball, ground=gy, soft=12)
    light.lit(ctx, L, box_, shade_a=0, rim_w=5)
    for cut in (man, plant):
        light.lit(ctx, L, cut, shade_a=0.14, rim_w=5)
    look.block(ctx, ball, 'primary', shadow=False)
    light.shade(ctx, L, ball); light.rim(ctx, L, ball, w=6)
    return ['light.cast', 'light.cutout', 'light.lit', ('cast(soft=12)', 1590)]


# ---------- 3 ----------
@shot('LONG SHADOW')
def long_shadows(ctx, t, lt, t0):
    """the long shadow of flat design: the mark swept away from the light, longer as the light comes down"""
    u = lt / LEN
    a = C.mix(-2.5, -0.62, C.smooth(u))
    L = light.Light(960 + 2400 * math.cos(a), 560 + 2400 * math.sin(a), 'sun', z=-C.mix(2300, 1000, u))
    with C.bleed():
        C.rect(ctx, -40, -40, C.W + 80, C.H + 80, S.col('secondary'))
    sun = light.Light(960 + 720 * math.cos(a), 640 + 500 * math.sin(a), 'sun', r=34)
    sun_disc(ctx, sun, 4.0, 0.5)
    word = lambda: C.text_path(ctx, 'LIGHT', 640, 640, 230, 'display')
    star = lambda: C.poly(ctx, [(1640 + (96 if j % 2 == 0 else 42) * math.cos(-math.pi / 2 + j * C.TAU / 10),
                                 562 + (96 if j % 2 == 0 else 42) * math.sin(-math.pi / 2 + j * C.TAU / 10)) for j in range(10)])
    marks = [(lambda: ctx.arc(1220, 560, 82, 0, C.TAU), 'accent'), (lambda: C.rrect(ctx, 1350, 480, 160, 160, 38), 'primary'), (star, 'paper')]
    for m in [word] + [m for m, _ in marks]:
        light.long_shadow(ctx, L, m, a=0.26)
    ctx.new_path(); word(); C.fill(ctx, S.paper)
    for m, col in marks:
        look.block(ctx, m, col, shadow=False)
    return ['light.long_shadow']


# ---------- 4 ----------
@shot('RIM AND FORM SHADE')
def rim_and_shade(ctx, t, lt, t0):
    """a light goes round three things: the side away from it a tone darker, the edge toward it bright"""
    u = lt / LEN
    a = C.mix(math.pi * 1.08, -math.pi * 0.08, C.smooth(u))
    L = light.Light(960 + 800 * math.cos(a), 610 - 380 * abs(math.sin(a)) ** 0.8 * (1 if math.sin(a) > 0 else -1), 'sun', r=36)
    gy = 830
    look.backdrop(ctx, t, 'bg')
    land(ctx, gy, 'panel')
    sun_disc(ctx, L, 6.0, 0.5)
    ball = lambda: ctx.arc(420, gy - 170, 170, 0, C.TAU)
    block = lambda: C.rrect(ctx, 1340, gy - 340, 320, 340, 44)
    man = light.cutout(ctx, lambda: F.person(ctx, 930, gy, 520, 'pop-sam', 'hands-on-hips', t=t), light.box(930, gy, 520))
    for sh in (ball, block, man):
        light.cast(ctx, L, sh, ground=gy, a=0.4)
    look.block(ctx, ball, 'primary', shadow=False)
    light.shade(ctx, L, ball, a=0.3); light.rim(ctx, L, ball, w=9)
    look.block(ctx, block, 'secondary', shadow=False)
    light.shade(ctx, L, block, a=0.28, split=True); light.rim(ctx, L, block, w=9)
    light.lit(ctx, L, man, shade_a=0.22, rim_w=8)
    return ['light.shade', 'light.rim', 'light.lit', 'shade(split=True)']


# ---------- 5 ----------
@shot('WINDOW LIGHT')
def window_light(ctx, t, lt, t0):
    """the patch a window throws on the floor, with the shadows of its bars, drifting with the hour"""
    k = C.mix(0.31, 0.69, lt / LEN)
    D = light.day(k, horizon=600, rx=620, ry=500)
    L = D.light
    fy = 690
    win = (690, 110, 540, 410)
    with C.bleed():
        C.rect(ctx, -40, -40, C.W + 80, C.H + 80, S.col('wall'))        # the wall runs on under the floor: no seam
        C.rect(ctx, -40, fy, C.W + 80, C.H - fy + 40, S.col('floor'))
        C.rect(ctx, -40, fy - 16, C.W + 80, 16, C.mixc(S.col('wall'), S.ink, 0.16))
    look.block(ctx, lambda: C.rrect(ctx, win[0] - 22, win[1] - 22, win[2] + 44, win[3] + 44, 10), 'paper', shadow=False)
    with C.clip(ctx, lambda: light.panes(ctx, win, (2, 2), 16)):
        light.sky(ctx, D, t, stars=0)
    C.rect(ctx, win[0] - 40, win[1] + win[3] + 22, win[2] + 80, 18, C.mixc(S.paper, S.muted, 0.2), 6)
    light.window(ctx, L, win, floor=fy, bars=(2, 2), bar=16, a=0.62, beam=0.16)
    east = light.Light(-700, L.y, L.col, L.k * C.smooth((1100 - L.x) / 500))    # the same sun through a window out of sight
    light.window(ctx, east, (190, 200, 270, 330), bars=(2, 2), bar=12, a=0.5, throw_=60)   # on the left: morning only
    P.plant(ctx, 250, fy + 60, 330, t=t)
    P.sofa(ctx, 1560, fy + 70, 540)
    light.ambient(ctx, D, 0.6)
    return ['light.window(floor=y, beam=0.16)', 'light.window()', f'light.day({k:.2f})']


# ---------- 6 ----------
TRUNKS = ((150, 70), (470, 96), (760, 64), (1010, 48), (1330, 100), (1640, 72), (1850, 90))
CROWNS = ((40, 30, 140), (240, 80, 125), (420, 0, 120), (585, 95, 100), (715, 20, 110), (850, -50, 80), (1010, -30, 70),
          (1150, -45, 85), (1290, 70, 120), (1470, 10, 115), (1640, 95, 105), (1800, 20, 125), (1940, 90, 100))
YOUNG = ((905, 400, 60), (862, 436, 44), (952, 444, 42))        # a young tree under the gap, its crown in the light's way
TWIGS = ((792, 112, 44), (905, 62, 32), (1085, 66, 38), (1196, 96, 36), (985, 58, 26), (742, 176, 30))   # leaves round the gap


def woods(ctx, t, col):
    """the near trees of the god-ray shot: trunks from above the frame to the ground, a canopy with a gap, a young
    tree under the gap; the crowns sway a little, so the shafts between them are never still"""
    for x, w in TRUNKS:
        C.poly(ctx, [(x - w * 0.42, -30), (x + w * 0.42, -30), (x + w * 0.6, 910), (x - w * 0.6, 910)]); C.fill(ctx, col)
    C.poly(ctx, [(896, 420), (914, 420), (920, 910), (890, 910)]); C.fill(ctx, col)
    for i, (x, y, r) in enumerate(CROWNS + YOUNG + TWIGS):
        C.circle(ctx, x + 7 * C.wob(t, 0.11, i), y + 4 * C.wob(t, 0.09, i + 40), r, col)


@shot('GOD RAYS')
def god_rays(ctx, t, lt, t0):
    """shafts through the gaps of the trees, turning as the sun drifts behind them, with dust in the light"""
    u = lt / LEN
    L = light.Light(C.mix(850, 1235, u), C.mix(150, 205, u), 'sun', r=46)
    deep = C.mixc(S.col('night'), S.col('secondary'), 0.3)
    depth.sky(ctx, deep, C.mixc(S.col('secondary'), S.col('sun'), 0.16))
    sun_disc(ctx, L, 7.0, 0.8)
    far = C.mixc(deep, S.col('secondary'), 0.45)
    with C.bleed():
        rn = C.rnd(5)
        for i in range(11):                                     # far trees, pale in the haze
            x, w, h = -60 + i * 200 + rn.uniform(-50, 50), rn.uniform(30, 50), rn.uniform(330, 470)    # all under the sun's way
            C.rect(ctx, x - w / 2, 880 - h, w, h, far)
            C.circle(ctx, x, 880 - h, w * 2.6, far)
        C.rect(ctx, -40, 880, C.W + 80, 240, C.mixc(deep, S.ink, 0.35))
    dark = C.mixc(S.ink, S.col('secondary'), 0.16)
    near = lambda: woods(ctx, t, dark)
    mk = light.occlusion(ctx, near)
    cover = light.covered(ctx, L, mk)
    Lc = L.times(1 - cover)                                     # what the trees hide of the sun, its shadows and rim lose
    man = light.cutout(ctx, lambda: F.person(ctx, 1150, 930, 250, 'pop-sam', 'point-up', t=t), light.box(1150, 930, 250))
    light.cast(ctx, Lc, man, ground=930, a=0.45)
    with C.bleed():
        near()
    light.rays(ctx, L, t, mk, a=0.7, dust=70, seed=3)
    light.lit(ctx, Lc, man, shade_a=0.25, rim_w=5)
    return ['light.rays', 'light.occlusion', f'light.covered = {cover:.2f}']


# ---------- 7 ----------
@shot('LENS FLARE')
def lens_flare(ctx, t, lt, t0):
    """ghosts, a ring and a streak on the line through the centre; they fade behind the tower and out of frame"""
    u = lt / LEN
    D = light.day(0.69, horizon=880)
    L = light.Light(C.mix(380, 2170, u ** 1.1), C.mix(300, 520, u), D.light.col, r=50)
    light.sky(ctx, D, t, discs=False)
    sun_disc(ctx, L, 7.0, 0.7)
    haze = C.mixc(D.bottom, S.col('night'), 0.45)
    city = C.mixc(S.col('night'), D.bottom, 0.16)

    def town():
        B.skyline(ctx, -60, C.W + 60, 900, 330, seed=4, col=city)
        B.tower(ctx, 1180, 900, 210, 660, col='night', mast=False, shadow=False)
    B.skyline(ctx, -60, C.W + 60, 900, 460, seed=9, col=haze, gap=0.5)
    town()
    with C.bleed():
        C.rect(ctx, -40, 900, C.W + 80, 220, C.mixc(S.col('night'), S.ink, 0.3))
    cover = light.covered(ctx, L, town)
    light.flare(ctx, L, cover)
    return ['light.flare', f'light.covered = {cover:.2f}', f'in_frame = {light.in_frame(L.x, L.y):.2f}']


# ---------- 8 ----------
@shot('A LAMP')
def lamps(ctx, t, lt, t0):
    """a lamp's strength over time: switched on with a warm-up, dying in flickers, a flame, a pulse on the beat"""
    fy = 800
    k1 = light.warm_up(t, t0 + 0.6, 1.3)
    k2 = light.dying(t, t0 + 0.9, t0 + 4.3, seed=2)
    k3 = 0.6 * light.flicker(t, seed=3, amount=0.35, speed=1.3)
    k4 = light.beat(t, TRACK.beats, low=0.35)
    with C.bleed():
        C.rect(ctx, -40, -40, C.W + 80, C.H + 80, S.col('wall'))        # the wall runs on under the floor: no seam
        C.rect(ctx, -40, fy, C.W + 80, C.H - fy + 40, S.col('floor'))
        C.rect(ctx, -40, fy - 14, C.W + 80, 14, C.mixc(S.col('wall'), S.ink, 0.2))
    L1 = light.Light(400, fy - 400, 'lamp', k1, r=30)
    L2 = light.Light(960, 330, 'lamp', k2, r=30)
    L3 = light.Light(1250, fy - 330, 'dusk', k3, r=14)
    L4 = light.Light(1560, fy - 400, 'dusk', k4, r=30)
    for L in (L1, L2, L4):                                      # the pool each lamp leaves on the floor
        light.glow(ctx, L, 330, 0.5, at=(L.x, fy + 70), ry=70)
    man = light.cutout(ctx, lambda: F.person(ctx, 640, fy + 30, 380, 'pop-iris', 'arms-crossed', t=t), light.box(640, fy + 30, 380))
    light.cast(ctx, L1, man, ground=fy + 30, a=0.42)
    P.floor_lamp(ctx, 400, fy, 460, lit=k1, t=t)
    P.pendant(ctx, 960, -10, 340, 130, lit=k2, t=t)
    top = P.cafe_table(ctx, 1250, fy + 20, 210, 230)['top']
    C.rect(ctx, 1241, top - 62, 18, 62, S.paper, 4)             # a candle
    vfx.fire(ctx, t, 1250, top - 60, 30, 58, seed=4, speed=0.7)
    P.floor_lamp(ctx, 1560, fy, 460, lit=k4, col='primary', t=t)
    light.lit(ctx, L1, man, shade_a=0.2, rim_w=6)
    light.dark(ctx, (L1, L2, L3, L4), 0.86, reach=500)
    for L in (L1, L2, L4):
        light.glow(ctx, L, 210, 0.45)
    light.glow(ctx, L3, 120, 0.7)
    return [('light.warm_up', 400), ('light.dying', 900), ('light.flicker', 1250), ('light.beat', 1580),
            ('light.dark', 1690, 100), ('light.glow', 1400, 100)]


DUR = len(SHOTS) * LEN
TRACK = Track(**music.grid(DUR, 'dreamy', BPM))
CUES += [(7 * LEN + 0.6, 'tick')]                               # the switch of the last shot's first lamp


def post(fr, t):
    return fx.vignette(fr, 0.14)
