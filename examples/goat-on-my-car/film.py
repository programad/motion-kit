"""THERE'S A GOAT ON MY CAR: a polka, 2 min 20 s, drawn in code.

A man walks out to his car at 7:45 and there is a goat on it. He is never drawn: he is a voice in speech bubbles, a
horn, the things he holds up and the things he leaves on the kerb. The goat is the character, and it acts with its
eye and its jaw only. Close-ups are comic panels, so that everything stays inside the screen.

The lyrics move. There is no lyric plate: every shot places its own line with sing(...), and lettering.py sets it as
blocks of type, word by word, in a different place and manner from line to line; lettering.check stops the film
otherwise.

What this example shows: a full cast and a street drawn as shaded shapes (cast.py, props.py, shade.py), one size for
the car and one for the goat in every shot, a sky that runs from dawn to night, and a chorus that tilts in space.
"""
import math
import cairo
from motionkit.core import *
from motionkit import fx, style
from motionkit import transitions as tr
from motionkit.camera import Camera
from motionkit.timing import Track

BRAND = style.load('brand.json')                # before anything that reads the brand's colours
from draw import *
from shade import strand
from props import *
import cast as C
import lettering as lyr
from lettering import block as blk

TRACK = Track.load('timing')                    # words and beats; the renderer checks every cut against it
AUDIO = 'audio/goat-on-my-car.mp3'
DUR = 139.9
B = TRACK.beat_near
cut = lambda t: round(TRACK.beat_near(t), 3)


def on(word, after=0.0, n=1):
    """the second the n-th `word` at or after `after` is sung"""
    return TRACK.at(word, n, after - 1e-6)


# the brand carries the type (cream and gold letters on maroon); the pictures keep their own bright flat fills
CREAM, GOLD, MAROON, EDGE = BRAND.cream, BRAND.gold, BRAND.maroon, BRAND.edge
RED, PAPER, INK = BRAND.red, BRAND.paper, BRAND.ink
K = BRAND                                       # K.sky, K.teal, K.night ...: every colour of the film has a name in brand.json
SPALS = [(K.tangerine, K.honey), (K.teal, K.mint), (K.rose, K.blush),
         (K.blue, K.sky_pale)]             # the chorus: one flat colour world for each line
VPALS = [(K.apricot, K.vanilla), (K.coral, K.peach), (K.sage, K.sage_pale),
         (K.periwinkle, K.ice)]             # the verses: warm, quieter

# Where things may rest. The world (under the camera) keeps 4.5 % / 5.5 % from the edges, so that a shake or a tilt
# leaves it on the screen; the steady layer (counters, captions) keeps 6 % / 7 %.
WX0, WY0, WX1, WY1 = W * 0.045, H * 0.055, W * 0.955, H * 0.945
FLOOR = WY1 - 4                                 # where a thing stands: just inside the bottom of the safe area
HUD = (W * 0.06, H * 0.07, W * 0.88, H * 0.86)

CAM = Camera(); HITS = []; FXEV = []; CUES = []; TILT_KICKS = []; SFX_DB = -19.0


def hit(t, k=0.5, flash=0.2, split=0.4, sfx='thud', tilt=0.07, db=0.0, side=None):
    """an accent on a sung word: the picture shakes and punches in, flashes, splits its colours and kicks sideways"""
    HITS.append((t, k, 3.2)); CAM.punch(t, 0.05)
    if flash: FXEV.append((t, 'flash', flash, 0.2))
    if split: FXEV.append((t, 'split', split, 0.25))
    if tilt: TILT_KICKS.append((t, tilt * (side or (1 if len(TILT_KICKS) % 2 else -1))))
    if sfx: CUES.append((t, sfx, db))


# ------------------------------------------------------------------ the set: one street, one car, one goat
# One size for the car and one for the goat in every shot (proportions never change between shots): the goat is 0.447 of the
# car's length wherever both are seen, and a "wider camera" scales them together.
CAR_S, GOAT_S = 640, 286
CAR_X, CAR_Y = W / 2, 639
ROAD_Y = 770
KC = CAR_S / 300


def car_top(xu):
    """the height of the car's top line at xu (the car's own units, -150..150): boot, roof, bonnet"""
    if xu <= -112: return -12
    if xu < -58: return mix(-12, -93, (xu + 112) / 54)
    if xu <= 60: return -97
    if xu < 100: return mix(-93, -20, (xu - 60) / 40)
    return -16


ROOF_Y = CAR_Y + car_top(0) * KC + 4
GX = CAR_X - 8


def ramp(stops, x):
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if x <= b:
            return mixc(ca, cb, clamp((x - a) / (b - a)))
    return stops[-1][1]


SKY_TOP = [(0.0, K.dawn), (0.07, K.lilac), (0.14, K.sky), (0.55, K.sky_deep), (0.8, K.sunset), (1.0, K.night)]
SKY_BOT = [(0.0, K.dawn_low), (0.07, K.lilac_low), (0.14, K.sky_low), (0.55, K.sky_deep_low), (0.8, K.sunset_low), (1.0, K.night_low)]


def sun_xy(tod):
    a = lin(tod, -0.05, 0.86)
    return mix(240, 820, a), 400 - 258 * math.sin(math.pi * a), a


def sky(ctx, t, tod, clouds=1.0, speed=14.0):
    grad_bg(ctx, ramp(SKY_TOP, tod), ramp(SKY_BOT, tod))
    if tod > 0.82:
        sparkles(ctx, t, 7, 46, alpha(WHITE, lin(tod, 0.82, 1.0)), (0, 0, W, 560), 15)
    sx, sy, a = sun_xy(tod)
    if a < 0.999:
        sun(ctx, sx, sy, 74, t)
    if clouds > 0:
        with bleed():
            for i, (bx, by, bs) in enumerate(((300, 150, 260), (1180, 110, 210), (1700, 230, 300))):
                x = (bx - t * speed * (0.7 + 0.25 * i)) % (W + 700) - 350
                group(ctx, lambda: cloud(ctx, x, by, bs * (0.9 + 0.1 * clouds)), min(1.0, clouds) * (1 - 0.6 * lin(tod, 0.7, 1.0)))


def car_goat(ctx, t, cx=CAR_X, goat=True, **gk):
    car(ctx, cx, CAR_Y, CAR_S)
    if goat:
        C.billy(ctx, cx - 8, ROOF_Y, GOAT_S, t, **gk)


def wide(ctx, t, tod, goat=True, cx=CAR_X, light=0.0, door=0.0, clouds=1.0, speed=14.0, back=None, **gk):
    """the street: sky, the hill, the meadow, the house, a tree, the road, the car, the goat"""
    sky(ctx, t, tod, clouds, speed)
    with bleed():
        C.hill(ctx, 1260, 612, 1400, 300, mixc(K.hill, K.hill_dusk, lin(tod, 0.6, 1.0)))
    meadow(ctx, 572, t)
    house(ctx, 330, ROAD_Y - 8, 400, light=light, door=door)
    tree(ctx, 1690, ROAD_Y - 8, 270)
    C.road(ctx, ROAD_Y, t, dashes=False)
    if back:
        back(ctx)
    car_goat(ctx, t, cx, goat, **gk)
    grade(ctx, tod)


def grade(ctx, tod):
    """late light laid over the picture: warm toward dusk, blue at night"""
    if tod > 0.6:
        ctx.new_path(); ctx.rectangle(0, 0, W, H); src(ctx, alpha(K.dusk_glow, 0.14 * lin(tod, 0.6, 0.8) * (1 - lin(tod, 0.85, 1.0)))); ctx.fill()
        ctx.new_path(); ctx.rectangle(0, 0, W, H); src(ctx, alpha(K.night, 0.62 * lin(tod, 0.8, 1.0))); ctx.fill()


def stage(ctx, t, i, floor=True, cx=W / 2, cy=430, dim=0.0):
    """the chorus look: a flat colour world with a turning burst behind the car; the street's kerb stays"""
    c0, c1 = SPALS[i % 4]
    grad_bg(ctx, c0, c1, 0.3)
    with bleed():
        burst(ctx, cx, cy, 0, 2400, 22, alpha(WHITE, 0.15 + 0.10 * TRACK.pulse(t)), t * 0.18, 0.5)
    sparkles(ctx, t, 11 + i, 14, alpha(WHITE, 0.8), size=22)
    if floor:
        C.road(ctx, ROAD_Y, t, dashes=False)
    if dim > 0:
        ctx.new_path(); ctx.rectangle(0, 0, W, H); src(ctx, alpha(K.dim, dim)); ctx.fill()


def warm_bg(ctx, t, i):
    c0, c1 = VPALS[i % 4]
    grad_bg(ctx, c0, c1, 0.4)
    if i % 2 == 0:
        dots_bg(ctx, t, alpha(WHITE, 0.30), 60, 7, (40, -26), TRACK.pulse(t))
    else:
        stripes_bg(ctx, t, alpha(WHITE, 0.16), 64, -0.5, 110)


# ------------------------------------------------------------------ type and containers
LINES = []      # every sung line in the order it is sung: lyr.check reads this when the film is loaded
LY = {}         # shot name -> its line


def sing(name, t0, t1, *blocks):
    """the words sung in [t0, t1), set as kinetic type for the shot `name`. Lyrics that always sit in the same
    place read as karaoke, so a line has no fixed home: every shot says where its words go and how they come in,
    and lyr.check stops the film if two lines in a row sit in the same place."""
    LY[name] = lyr.Line(TRACK, t0, t1, *blocks, name=name)
    LINES.append(LY[name])


def edged(ctx, s, x, y, size, fill, k=1.0, rot=0.0, fname='display', edge=EDGE):
    """title lettering: the letter in its colour inside a dark maroon edge, with a soft shadow"""
    if k <= 0.001:
        return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(k, k)
    w = text_w(s, size, fname)
    log_box(ctx, -w / 2, -size / 2, w, size, 'title')
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.new_path(); text_path(ctx, s, size * 0.05, size / 2 + size * 0.09, size, fname, 'c')
    ctx.set_line_width(size * 0.15); src(ctx, (0, 0, 0, 0.28)); ctx.stroke()
    ctx.new_path(); text_path(ctx, s, 0, size / 2, size, fname, 'c')
    ctx.set_line_width(size * 0.15); src(ctx, edge); ctx.stroke_preserve(); src(ctx, fill); ctx.fill()
    ctx.restore()


def panel(ctx, cx, cy, w, h, draw, k=1.0, rot=0.0, border=CREAM, bw=12, r=30):
    """a comic panel: the close-up lives in a frame of its own, so nothing is cut off by the edge of the screen.
    draw(ctx) works in the panel's own coordinates (0, 0 = its middle) and is clipped to the picture."""
    if k <= 0.001:
        return
    ctx.save(); ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(k, k)
    drop(ctx, -w / 2, -h / 2, w, h, r, 0.28, 14)
    log_box(ctx, -w / 2, -h / 2, w, h, 'panel')
    fill_rrect(ctx, -w / 2, -h / 2, w, h, r, border)
    ctx.save(); rrect(ctx, -w / 2 + bw, -h / 2 + bw, w - 2 * bw, h - 2 * bw, r - bw); ctx.clip()
    draw(ctx)
    ctx.restore(); ctx.restore()


def say(ctx, t, s, t_in, t_out=None, x=WX0 + 60, y=FLOOR - 250, size=50, col=CREAM, txt=MAROON, side='l', max_w=640):
    """the man's voice: a bubble whose tail points off the picture. He is never drawn."""
    k = out_back(lin(t, t_in - 0.3, t_in))
    if t_out is not None:
        k *= 1 - smooth(lin(t, t_out, t_out + 0.3))
    bubble(ctx, x, y, s, side, col, txt, size, max_w, 'text', k=k)


def echo(ctx, t, words, times, x, y, size=118, col=GOLD, gap=1.14, out_t=None):
    """the men who answer the singer: their words land one under the other, each on its syllable"""
    for i, (w, ti) in enumerate(zip(words, times)):
        slam(ctx, w, x, y + i * size * gap, size, t, ti + 0.02, col, MAROON, 'display', dur=0.3, depth=12,
               rot0=0.14 * (1 if i % 2 else -1), max_w=470, out_t=out_t)


def echo_row(ctx, t, words, times, cx, y, size=100, col=GOLD):
    ws = [text_w(w, size, 'display') for w in words]; gap = size * 0.5
    x = cx - (sum(ws) + gap * (len(ws) - 1)) / 2
    for w, ww, ti in zip(words, ws, times):
        slam(ctx, w, x + ww / 2, y, size, t, ti + 0.02, col, MAROON, 'display', dur=0.3, depth=12, rot0=-0.12)
        x += ww + gap


def late(ctx, secs=None, label=None):
    """the running count of what the goat has cost so far (steady layer, top right)"""
    if label is None:
        s_ = int(secs); label = f'TIME LOST TO GOAT  {s_ // 3600}:{s_ // 60 % 60:02d}:{s_ % 60:02d}'
    steady(lambda c: pill(c, label, HUD[0] + HUD[2], HUD[1] + 34, 26, CREAM, alpha(MAROON, 0.92), 'mono', 0.8, 0.6, align='r'))


def bump(t, t0, dur=0.5):
    return math.sin(math.pi * lin(t, t0, t0 + dur)) ** 2


def stare(t, *blinks):
    """the unimpressed lid, with a slow blink at each given time"""
    return 0.42 + 0.58 * max([bump(t, b, 0.55) for b in blinks] or [0.0])


# ------------------------------------------------------------------ intro
def hook(ctx, t):
    """frame 1, mid-action: the goat is on the car and chewing, the man has already said it once, the sky and the
    burst behind the car are moving. Then he says it louder, then the horn."""
    th = B(4.1)
    def rays(c):
        with bleed():
            burst(c, CAR_X, 380, 0, 2200, 20, alpha(WHITE, 0.10 + 0.08 * TRACK.pulse(t)), t * 0.2, 0.5)
    sky(ctx, t, 0.10, 1.0, 40)
    rays(ctx)
    with bleed():
        C.hill(ctx, 1260, 612, 1400, 300)
    meadow(ctx, 572, t)
    house(ctx, 330, ROAD_Y - 8, 400)
    tree(ctx, 1690, ROAD_Y - 8, 270)
    C.road(ctx, ROAD_Y, t, dashes=False)
    car_goat(ctx, t, chew=1.0, lid=stare(t, th + 0.7), ear=0.5 * bump(t, th, 0.4), tail=0.6 * bump(t, 1.2, 0.5))
    say(ctx, t, 'Excuse me.', -1.0, B(2.2) - 0.15, y=FLOOR - 40)
    say(ctx, t, 'EXCUSE ME.', B(2.2), th - 0.1, y=FLOOR - 40, size=70)
    C.horn_waves(ctx, CAR_X + 345, CAR_Y + 14, t, th); C.horn_waves(ctx, CAR_X + 345, CAR_Y + 14, t, th + 0.47)
    slam(ctx, 'HONK!', 1560, 360, 150, t, th, GOLD, MAROON, 'display', depth=16, max_w=480)
    late(ctx, 7 + t)
CUES += [(0.06, 'pop', -6), (B(2.2), 'pop', -3)]
hit(B(4.1), 0.7, 0.3, 0.5, 'thud', 0.1); hit(B(4.1) + 0.47, 0.4, 0.0, 0.3, 'thud', 0.05, -4)


def title(ctx, t):
    t0 = T['title']
    grad_bg(ctx, K.bg, K.bg_deep, 0.2)
    with bleed():
        burst(ctx, W / 2, 560, 0, 2400, 24, alpha(GOLD, 0.13 + 0.08 * TRACK.pulse(t)), t * 0.12, 0.5)
    sparkles(ctx, t, 5, 16, alpha(CREAM, 0.9), size=24)
    ta, tb = B(t0 + 0.47), B(t0 + 1.4)
    edged(ctx, "THERE'S A GOAT", W / 2, 500, 210, CREAM, out_back(lin(t, ta - 0.32, ta), 1.6), -0.02)
    edged(ctx, 'ON MY CAR', W / 2, 770, 210, GOLD, out_back(lin(t, tb - 0.32, tb), 1.6), 0.015)
    kg = out_back(lin(t, tb + 0.15, tb + 0.55), 1.5)
    if kg > 0:      # it stands on its own word, chewing
        ctx.save(); ctx.translate(1260, 396); ctx.scale(kg, kg)
        C.billy(ctx, 0, 0, 250, t, chew=1.0, lid=stare(t, t0 + 2.9), shadow=False)
        ctx.restore()
hit(6.47, 0.4, 0.2, 0.3, 'thud', 0.05); hit(7.4, 0.6, 0.3, 0.4, 'thud', 0.08)


def pre(ctx, t):
    """earlier that morning: the same street, the lights still on, no goat yet"""
    t0 = T['pre']
    wide(ctx, t, mix(0.0, 0.09, lin(t, t0, t0 + 3.3)), goat=False, light=1 - smooth(lin(t, t0 + 1.6, t0 + 2.1)), speed=30)
    k = out_back(lin(t, t0 + 0.05, t0 + 0.4))
    steady(lambda c: pill(c, 'EARLIER THAT MORNING', HUD[0] + 2, HUD[1] + 46, 34 * k + 0.01, CREAM, alpha(MAROON, 0.92), 'display', 0.9, 0.6, align='l'))


# ------------------------------------------------------------------ verse 1
sing('v1a', 13.3, 16.9,
     blk((112, 290, 345, 360), (1, 1), (0, 2), 'pop'),
     blk((1010, 110, 520, 250), (2, 3), (2, 7), 'pop', accent={'coffee'}))


def v1a(ctx, t):
    warm_bg(ctx, t, 0)
    t7, tc = on('Seven'), on('coffee')
    def scr(c):
        c.new_path(); c.rectangle(-146, -286, 292, 572)
        c.set_source(lgrad(0, -286, 0, 286, [(0, K.screen_top), (1, K.screen_low)])); c.fill()
        text_box(c, 'TUESDAY', -146, -236, 292, 44, 20, alpha(WHITE, 0.85), 'text')
        text_box(c, '7:45', -146, -196, 292, 132, 96, WHITE, 'wide', pad=0.35)
        kn = out_back(lin(t, t7 + 0.6, t7 + 0.95))
        if kn > 0:
            c.save(); c.translate(0, 70); c.scale(kn, kn)
            fill_rrect(c, -128, -52, 256, 104, 22, alpha(WHITE, 0.94)); log_box(c, -128, -52, 256, 104, 'card')
            text_lines(c, ['Meeting, 9:00', 'Do not be late.'], -128, -52, 256, 104, 19, INK, 'text', 'l', pad=0.9, gap=0.8,
                       fills=[INK, K.muted])
            c.restore()
    k = out_back(lin(t, t7 - 0.4, t7), 1.3)
    phone(ctx, 690, mix(H + 420, 480, k), 660, t, draw_screen=scr, rot=-0.10 * (1 - k) + 0.03 * math.sin(t * 1.4))
    km = out_back(lin(t, tc - 0.4, tc), 1.4)
    mug(ctx, 1240, mix(H + 440, 800, km), 420, t, 'TUE', K.paper, RED)
    LY['v1a'].draw(ctx, t)
CUES += [(13.41, 'ding', -4), (15.34, 'pop', -4)]


sing('v1b', 17.0, 20.6,
     blk((140, 95, 700, 200), (2, 2), (0, 4), 'left', 'sticker', accent={'nine'}),
     blk((950, 735, 740, 240), (3, 2), (4, 9), 'right', 'sticker'))


def v1b(ctx, t):
    warm_bg(ctx, t, 1)
    tm, tp = on('meeting', 17), on('had', 18)
    cal_card(ctx, 480, 575, 430 * out_back(lin(t, tm - 0.35, tm), 1.4), 'MEETING', '9:00', RED, -0.05 + 0.02 * math.sin(t * 1.7))
    k = out_back(lin(t, tp - 0.35, tp), 1.3)
    if k > 0:
        ctx.save(); ctx.translate(1310, 395); ctx.scale(0.9 * k, 0.9 * k)
        card(ctx, -400, -300, 800, 600, PAPER, 30)
        fill_rrect(ctx, -400, -300, 800, 124, 30, MAROON); ctx.new_path(); ctx.rectangle(-400, -230, 800, 54); src(ctx, MAROON); ctx.fill()
        text_box(ctx, 'THE PLAN', -400, -300, 800, 124, 60, CREAM, 'display')
        for i, it in enumerate(('tie', 'badge', 'quarterly report', 'be early')):
            yy = -150 + i * 108; ti = B(tp + 0.35 + i * 0.47)
            checkbox(ctx, -310, yy + 46, 58, lin(t, ti - 0.12, ti + 0.14))
            text_box(ctx, it, -260, yy, 620, 92, 42, INK, 'text', 'l')
        ctx.restore()
    LY['v1b'].draw(ctx, t)
for i in range(4):
    CUES.append((B(on('had', 18) + 0.35 + i * 0.47), 'tick', -6))


sing('v1c', 20.6, 24.3,
     blk((150, 725, 740, 250), (2, 3), (0, 5), 'pop'),
     blk((1040, 90, 720, 215), (2, 3), (5, 10), 'drop', accent={'street'}))


def v1c(ctx, t):
    warm_bg(ctx, t, 2)
    tl, tt = on('locked', 20), on('turned', 22)
    def door_panel(c):
        c.set_source(lgrad(0, -340, 0, 340, [(0, K.door_sky), (1, K.sky_low)])); c.paint()
        with bleed():
            house(c, -60, 430, 1500, light=0.0, door=1 - smooth(lin(t, tl - 0.55, tl - 0.08)))
        turn = smooth(lin(t, tl - 0.05, tl + 0.22))
        kk = out_back(lin(t, tl - 0.5, tl - 0.15))
        C.key_ring(c, 140, 120, 200 * kk, -0.2 + 1.2 * turn)
    panel(ctx, 520, 395, 760, 580, door_panel, out_back(lin(t, T['v1c'] - 0.05, T['v1c'] + 0.3), 1.2), -0.015)
    def street_panel(c):
        c.set_source(lgrad(0, -340, 0, 340, [(0, K.sky), (1, K.sky_low)])); c.paint()
        c.scale(1.2, 1.2)
        with bleed():
            C.hill(c, 200, -60, 1300, 300)
            c.save(); c.translate(-W / 2, 0); C.road(c, 1, t, 400, dashes=True); c.restore()
            car(c, 10, -130, CAR_S)         # the roof is above the top of the picture: he has not looked up yet
    panel(ctx, 1400, 615, 760, 580, street_panel, out_back(lin(t, tt - 0.32, tt), 1.3), 0.02)
    LY['v1c'].draw(ctx, t)
CUES += [(on('locked', 20), 'tick', 0), (on('turned', 22), 'whoosh', -6)]


sing('v1d', 24.3, 27.95,
     blk((208, 160, 370, 280), (2, 3), (0, 5), 'drop'),
     blk((1340, 135, 380, 470), (1, 1, 1, 1), (5, 9), 'drop', accent={'four', 'feet'}))


def v1d(ctx, t):
    warm_bg(ctx, t, 3)
    t0 = T['v1d']
    counts = [on('four', 24), on('four', 24) + 0.28, on('little', 24), on('feet', 24)]
    def roof(c):
        c.set_source(lgrad(0, -330, 0, 330, [(0, K.sky), (1, K.sky_low)])); c.paint()
        z = mix(2.25, 2.5, lin(t, t0, t0 + 3.7))
        c.save(); c.scale(z, z); c.translate(-GX, -(ROOF_Y - 58))
        with bleed():
            car_goat(c, t, tail=0.5 * bump(t, counts[2], 0.4))
        c.restore()
        for i, (lx, ti) in enumerate(zip((-92, -66, 62, 92), counts)):
            kk = out_back(lin(t, ti - 0.28, ti + 0.02), 2.2)
            if kk > 0:
                pill(c, str(i + 1), lx * GOAT_S / 300 * z - 8 * z, 58 * z + 62 + 74 * (i % 2), 40 * kk + 0.01, MAROON, CREAM, 'display', 0.8, 0.45)
    panel(ctx, W / 2, 440, 1560, 660, roof, out_back(lin(t, t0 - 0.05, t0 + 0.3), 1.2))
    LY['v1d'].draw(ctx, t)
for i, tt_ in enumerate([on('four', 24), on('four', 24) + 0.28, on('little', 24), on('feet', 24)]):
    CUES.append((tt_, 'pop', -5 + i))


# ------------------------------------------------------------------ chorus 1
sing('c1a', 27.95, 30.0,
     blk((115, 150, 480, 540), (2, 1, 3), None, ('pop', 'slam', 'pop'), size=280, fill=(0.62, 1.0, 0.92)))


def c1a(ctx, t):
    stage(ctx, t, 0)
    tg = on('goat', 28)
    car_goat(ctx, t, chew=1.0, lid=stare(t, 29.9))
    LY['c1a'].draw(ctx, t)
    echo(ctx, t, ['ON', 'MY', 'CAR!'], [30.38, 30.811, 31.174], 1570, 240)
    late(ctx, 62 + (t - 28) * 3)
hit(on('goat', 28), 0.85, 0.45, 0.6, 'thud', 0.12)
for i, tt_ in enumerate((30.38, 30.811, 31.174)):
    hit(tt_, 0.3 + 0.1 * i, 0.0, 0.25, 'thud', 0.04, -5)


sing('c1b', 31.5, 33.9,
     blk((1010, 100, 780, 250), (3, 3), None, 'right', accent={'whose'}))


def c1b(ctx, t):
    stage(ctx, t, 1, floor=False)
    t0 = T['c1b']; tw = on('whose', 31)
    def head(c):
        c.set_source(lgrad(0, -340, 0, 340, [(0, K.panel_mint), (1, K.panel_mint_low)])); c.paint()
        z = 2.7; c.save(); c.scale(z, z); c.translate(-(GX + 150), -(ROOF_Y - 196))
        with bleed():
            C.billy(c, GX, ROOF_Y, GOAT_S, t, chew=0.7, lid=stare(t, 33.5), pupil=0.6 * math.sin(t * 0.9), shadow=False)
        c.restore()
        pill(c, 'NO NAME. NO NUMBER.', 0, 268, 30, CREAM, alpha(MAROON, 0.92), 'display', 0.9, 0.6)
    panel(ctx, 540, 450, 820, 690, head, out_back(lin(t, t0 - 0.05, t0 + 0.3), 1.2), -0.012)
    kb = out_back(lin(t, tw - 0.35, tw), 1.5)
    ctx.save(); ctx.translate(1400, 560); ctx.rotate(0.05 * (1 - kb) + 0.02 * math.sin(t * 2))
    name_badge(ctx, 0, 0, 430 * kb, '?', RED); ctx.restore()
    LY['c1b'].draw(ctx, t)
    echo_row(ctx, t, ['WHOSE', 'YOU', 'ARE?!'], [34.025, 34.579, 34.956], 1400, 885, 92)
hit(on('whose', 31), 0.5, 0.2, 0.3, 'thud', 0.06)
for i, tt_ in enumerate((34.025, 34.579, 34.956)):
    hit(tt_, 0.3 + 0.1 * i, 0.0, 0.25, 'thud', 0.04, -5)


sing('c1c', 35.3, 39.1,
     blk((120, 92, 640, 150), (4, 4), (0, 8), 'pop', accent={'nice', 'twice'}, align='l'),
     blk((800, 815, 960, 170), (5,), (8, 13), 'left', accent={'far'}))


def c1c(ctx, t):
    stage(ctx, t, 2)
    cx = 1150
    tn, tw, th = on('nice', 35), on('twice', 35), on("hasn't", 35)
    car_goat(ctx, t, cx, chew=0.5, lid=stare(t, 38.25))
    say(ctx, t, 'Please.', tn, tw - 0.12, x=150, y=455, size=56)
    say(ctx, t, 'PLEASE.', tw, None, x=150, y=475, size=92)
    k = out_back(lin(t, th - 0.3, th), 1.3)
    if k > 0:
        ctx.save(); ctx.translate(400, 645); ctx.scale(k, k)
        card(ctx, -270, -110, 540, 220, PAPER, 26)
        text_box(ctx, 'DISTANCE MOVED', -270, -110, 540, 76, 30, MAROON, 'display')
        text_box(ctx, '0.0 cm', -270, -44, 540, 96, 54, INK, 'mono')
        progress(ctx, -220, 62, 440, 22, 0.0, RED, K.bar_empty)
        ctx.restore()
    LY['c1c'].draw(ctx, t)
    late(ctx, 95 + (t - 35) * 3)
CUES += [(on('nice', 35), 'pop', -4), (on('twice', 35), 'pop', -1), (on("hasn't", 35), 'ding', -5)]
hit(on('twice', 35), 0.4, 0.0, 0.25, None, 0.05)


sing('c1d', 39.2, 42.0,
     blk((1255, 165, 440, 100), (2,), (0, 2), 'pop'),
     blk((1215, 480, 520, 150), (3,), (3, 6), 'drop'))


def c1d(ctx, t):
    """the held 'goat': back on the street, the word held as long as the note"""
    wide(ctx, t, 0.13, chew=1.0, lid=stare(t, 41.6), speed=30)
    tg = on('goat', 39)
    stretch(ctx, 'GOAT', 1475, 372, 190, t, tg, tg + 0.8, CREAM, 'display', 1.5, MAROON, max_w=560)
    LY['c1d'].draw(ctx, t)
    late(ctx, 130 + (t - 39) * 3)
hit(on('goat', 39), 0.6, 0.3, 0.4, 'thud', 0.1)


def c1e(ctx, t):
    """the band plays on, and nothing happens: the goat gets its entry, as in a field guide"""
    t0 = T['c1e']
    stage(ctx, t, 3, floor=False)
    def port(c):
        c.set_source(lgrad(0, -330, 0, 330, [(0, K.panel_blue), (1, K.panel_blue_low)])); c.paint()
        z = 1.55; c.save(); c.scale(z, z); c.translate(-(GX + 20), -(ROOF_Y - 150))
        with bleed():
            car_goat(c, t, chew=1.0, lid=stare(t, t0 + 2.0))
        c.restore()
    panel(ctx, 500, 450, 740, 680, port, out_back(lin(t, t0 - 0.05, t0 + 0.3), 1.2), -0.012)
    k = out_back(lin(t, t0 + 0.1, t0 + 0.45), 1.2)
    if k > 0:
        ctx.save(); ctx.translate(1330, 450); ctx.scale(k, k)
        card(ctx, -420, -310, 840, 620, PAPER, 30)
        fill_rrect(ctx, -420, -310, 840, 130, 30, MAROON); ctx.new_path(); ctx.rectangle(-420, -230, 840, 50); src(ctx, MAROON); ctx.fill()
        text_box(ctx, 'THE GOAT', -420, -310, 840, 130, 62, CREAM, 'display')
        rows = (('SPECIES', 'Capra hircus'), ('OWNER', 'unknown'), ('MOOD', 'fine'), ('PLANS TO MOVE', 'none'))
        for i, (a_, b_) in enumerate(rows):
            ti = B(t0 + 0.6 + i * 0.47); kk = lin(t, ti - 0.2, ti + 0.1)
            if kk <= 0: continue
            yy = -160 + i * 112
            group(ctx, lambda: (text_box(ctx, a_, -390, yy, 380, 96, 30, K.brown, 'text', 'l'),
                                text_box(ctx, b_, -10, yy, 400, 96, 40, INK, 'text', 'l')), kk)
        ctx.restore()
    late(ctx, mix(180, 1860, inout(lin(t, t0, t0 + 3.4))))
for i in range(4):
    CUES.append((B(43.5 + 0.6 + i * 0.47), 'tick', -6))


# ------------------------------------------------------------------ verse 2
sing('v2a', 47.0, 50.5,
     blk((115, 140, 470, 250), (2, 2), (0, 4), 'pop', accent={'honked'}),
     blk((115, 440, 470, 250), (2, 2), (4, 8), 'pop', accent={'chew'}))


def v2a(ctx, t):
    stage(ctx, t, 3)
    th1, th2, tc = on('honked', 47), on('horn', 47), on('chew', 49)
    car_goat(ctx, t, chew=smooth(lin(t, tc - 0.1, tc + 0.3)), lid=stare(t, 48.75), ear=0.5 * bump(t, th1, 0.35))
    for tt_ in (th1, th1 + 0.26, th2, th2 + 0.26):
        C.horn_waves(ctx, CAR_X + 345, CAR_Y + 14, t, tt_)
    slam(ctx, 'HONK!', 1575, 300, 150, t, th1, GOLD, MAROON, 'display', depth=16, max_w=470, out_t=tc - 0.5)
    slam(ctx, 'HOOONK!', 1575, 470, 100, t, th2, CREAM, MAROON, 'display', depth=12, max_w=470, out_t=tc - 0.5)
    slam(ctx, 'CHEW.', 1575, 300, 150, t, tc, CREAM, MAROON, 'display', depth=16, max_w=470)
    slam(ctx, 'CHEW.', 1575, 470, 150, t, B(tc + 0.47), CREAM, MAROON, 'display', depth=16, max_w=470)
    LY['v2a'].draw(ctx, t)
    late(ctx, 1900 + (t - 47) * 4)
hit(on('honked', 47), 0.7, 0.3, 0.5, 'thud', 0.1); hit(on('horn', 47), 0.5, 0.0, 0.3, 'thud', 0.06)
hit(on('chew', 49), 0.35, 0.0, 0.0, 'pop', 0.04)

EATS = []     # (time, name): every bite, for the goat's jaw and the list


def chewing(t):
    """the jaw works for a second after each bite"""
    return max([clamp(1 - (t - a) / 1.1) for a, _ in EATS if a <= t] or [0.0])


def lunge(t):
    return max([bump(t, a - 0.12, 0.34) for a, _ in EATS] or [0.0])


def offer(ctx, t, draw, t_show, t_eat, hold=(200, 40), start=(2080, 640)):
    """a thing is held up to the goat by a hand we never see: it comes in from the right of the picture to just in front of
    its nose on t_show, and goes into its mouth on t_eat"""
    if t < t_show - 0.45 or t > t_eat + 0.25:
        return
    mx, my = C.mouth_xy(GX, ROOF_Y, GOAT_S, 1, 0.10 * lunge(t), 0.0)
    hx, hy = mx + hold[0], my + hold[1]
    ka = out_back(lin(t, t_show - 0.45, t_show), 1.3)
    x, y = mix(start[0], hx, ka), mix(start[1], hy, ka)
    ke = in_cubic(lin(t, t_eat - 0.06, t_eat + 0.2))
    if ke >= 1:
        return
    x, y = mix(x, mx, ke), mix(y, my, ke)
    draw(ctx, x, y + 6 * math.sin(t * 5), 1 - 0.88 * ke, 0.06 * math.sin(t * 3.3) + 1.2 * ke)


def eaten_card(ctx, t, items, t_in=None, x=110, y=150, w=470):
    """the list of what it has eaten so far: each line is ticked on its bite"""
    h = 96 + 76 * len(items) + 22
    k = 1.0 if t_in is None else out_back(lin(t, t_in - 0.3, t_in), 1.3)
    if k <= 0:
        return
    ctx.save(); ctx.translate(x + w / 2, y + h / 2); ctx.scale(k, k); ctx.translate(-w / 2, -h / 2)
    card(ctx, 0, 0, w, h, PAPER, 26)
    fill_rrect(ctx, 0, 0, w, 96, 26, MAROON); ctx.new_path(); ctx.rectangle(0, 56, w, 40); src(ctx, MAROON); ctx.fill()
    text_box(ctx, 'EATEN SO FAR', 0, 0, w, 96, 44, CREAM, 'display')
    for i, (name, te) in enumerate(items):
        yy = 104 + i * 76
        checkbox(ctx, 52, yy + 38, 44, lin(t, te, te + 0.25), RED)
        text_box(ctx, name, 86, yy, w - 100, 76, 34, INK, 'text', 'l')
    ctx.restore()


def feed_scene(ctx, t, i):
    stage(ctx, t, i)
    car_goat(ctx, t, chew=max(chewing(t), 0.15), lid=stare(t), nod=0.10 * lunge(t), pupil=1.0)
    for a, _ in EATS:
        mx, my = C.mouth_xy(GX, ROOF_Y, GOAT_S)
        C.munch(ctx, mx, my, t, a + 0.16, 7, int(a * 10))


sing('v2b', 50.6, 54.2,
     blk((1060, 812, 740, 178), (3, 2), (0, 5), 'left', accent={'badge'}),
     blk((115, 815, 760, 172), (4,), (5, 9), 'slam', accent={'ate'}))


def v2b(ctx, t):
    feed_scene(ctx, t, 0)
    ts, te = on('badge', 50), on('ate', 52)
    offer(ctx, t, lambda c, x, y, sc, r: badge_id(c, x, y - 20 * sc, 200 * sc, r, 'EMPLOYEE', K.badge_blue, who=C.badge_tie), ts, te, (175, 80))
    eaten_card(ctx, t, [('my badge', te)], T['v2b'] + 0.3)
    LY['v2b'].draw(ctx, t)
    late(ctx, 1920 + (t - 50) * 4)
EATS.append((on('ate', 52), 'badge'))


V2C = [('lunch', on('lunch', 54), B(on('lunch', 54) + 0.52)), ('tie', on('tie', 55), B(on('tie', 55) + 0.5)),
       ('report', on('quarterly', 56), on('report', 56) + 0.2)]
for name, ts_, te_ in V2C:
    EATS.append((te_, name))


# three things in three seconds: each is named on a card of type in the same spot, and makes way for the next
sing('v2c', 54.3, 58.1,
     blk((1400, 185, 400, 290), (1, 1), (0, 2), 'slam', accent={'lunch'}, out=on('my', 55) - 0.4),
     blk((1400, 185, 400, 290), (1, 1), (2, 4), 'slam', accent={'tie'}, out=on('my', 56) - 0.4),
     blk((1400, 185, 400, 320), (1, 1, 1), (4, 7), 'slam', accent={'report'}))


def v2c(ctx, t):
    feed_scene(ctx, t, 1)
    draws = {'lunch': lambda c, x, y, sc, r: C.sandwich(c, x, y, 190 * sc, r),
             'tie': lambda c, x, y, sc, r: C.necktie(c, x, y - 90 * sc, 200 * sc, r, wave=math.sin(t * 6)),
             'report': lambda c, x, y, sc, r: doc(c, x, y, 190 * sc, r - 0.08, WHITE, None, RED)}
    for name, ts, te in V2C:
        offer(ctx, t, draws[name], ts, te, (190, 50))
    eaten_card(ctx, t, [('my badge', 0), ('my lunch', V2C[0][2]), ('my tie', V2C[1][2]), ('my quarterly report', V2C[2][2])])
    LY['v2c'].draw(ctx, t)
    late(ctx, 1940 + (t - 54) * 4)


PAGES = [round(58.55 + i * 0.235, 3) for i in range(8)]
for p_ in PAGES:
    EATS.append((p_, 'page'))


sing('v2d', 58.2, 61.7,
     blk((115, 815, 800, 170), (4,), (0, 4), 'left', accent={'every'}),
     blk((1345, 420, 440, 290), (3, 2, 1), (4, 10), ('pop', 'pop', 'slam'), accent={'snort'}))


def v2d(ctx, t):
    feed_scene(ctx, t, 2)
    ts = on('snort', 58)
    mx, my = C.mouth_xy(GX, ROOF_Y, GOAT_S)
    for i, te in enumerate(PAGES):         # the report, page by page, in an arc from the right
        k = lin(t, te - 0.7, te)
        if 0 < k < 1:
            e = inout(k)
            x = mix(1760, mx, e); y = mix(820, my, e) - 330 * math.sin(e * math.pi) * (0.8 + 0.2 * (i % 2))
            doc(ctx, x, y, 170 * (1 - 0.75 * e ** 3), -1.5 * e + 0.3 * i, WHITE, None, RED)
    left = sum(1 for p in PAGES if p > t)
    pill(ctx, f'PAGES LEFT: {left}', 1570, 330, 40, MAROON, CREAM, 'display', 0.9, 0.6)
    nx, ny = C.head_xy(92, -22, GX, ROOF_Y, GOAT_S)
    for j in (0, 1):                       # the little snort: two puffs from its nose
        d = t - ts - j * 0.12
        if 0 < d < 0.8:
            group(ctx, lambda: cloud(ctx, nx + 30 + 150 * out_cubic(d / 0.8), ny + 6 - 30 * j * d, 46 + 80 * d), 0.9 * (1 - d / 0.8))
    eaten_card(ctx, t, [('my badge', 0), ('my lunch', 0), ('my tie', 0), ('my quarterly report', 0), ('every page of it', PAGES[-1])])
    LY['v2d'].draw(ctx, t)
    late(ctx, 1960 + (t - 58) * 4)
CUES += [(a, 'pop', -9) for a, n in EATS] + [(on('snort', 58), 'whoosh', -4)]


# ------------------------------------------------------------------ chorus 2
sing('c2a', 61.7, 63.8,
     blk((115, 150, 470, 130), (2,), (0, 2), 'pop'),
     blk((560, 800, 800, 200), (1,), (2, 3), 'slam', size=230),
     blk((1330, 200, 470, 330), (2, 1), (3, 6), 'pop'))


def c2a(ctx, t):
    stage(ctx, t, 1)
    tg = on('goat', 61.7)
    car_goat(ctx, t, chew=1.0, lid=stare(t, 63.6))
    LY['c2a'].draw(ctx, t)
    echo(ctx, t, ['ON', 'MY...'], [64.135, 64.506], 345, 420)
    late(ctx, 3480 + (t - 61.7) * 6)
hit(on('goat', 61.7), 0.85, 0.45, 0.6, 'thud', 0.12)
for i, tt_ in enumerate((64.135, 64.506)):
    hit(tt_, 0.3 + 0.1 * i, 0.0, 0.25, 'thud', 0.04, -5)


sing('c2b', 65.2, 67.3,
     blk((935, 772, 790, 218), (4, 2), None, 'grow', accent={'hour'}))


def c2b(ctx, t):
    stage(ctx, t, 2, floor=False)
    t0 = T['c2b']; th = on('hour', 65)
    hrs = mix(7.75, 8.75, inout(lin(t, t0 + 0.1, th + 0.5)))
    kc = out_back(lin(t, t0 - 0.05, t0 + 0.3), 1.2)
    wall_clock(ctx, 470, 430, 235 * kc + 0.01, hrs, MAROON, RED)
    def port(c):
        tod = mix(0.10, 0.30, inout(lin(t, t0 + 0.1, th + 0.5)))
        c.set_source(lgrad(0, -300, 0, 300, [(0, ramp(SKY_TOP, tod)), (1, ramp(SKY_BOT, tod))])); c.paint()
        z = 1.25; c.save(); c.scale(z, z); c.translate(-(GX + 10), -(ROOF_Y - 110))
        with bleed():
            sun(c, GX - 250 + 120 * (tod - 0.1) / 0.2, ROOF_Y - 150 - 150 * math.sin((tod - 0.1) / 0.2 * math.pi / 2), 40, t)
            C.hill(c, GX + 200, ROOF_Y + 190, 1100, 260)
            car_goat(c, t, chew=1.0, lid=stare(t, 67.3))
        c.restore()
    panel(ctx, 1330, 455, 800, 570, port, kc, 0.012)
    LY['c2b'].draw(ctx, t)
    echo_row(ctx, t, ['HOUR', 'SO', 'FAR!'], [67.829, 68.235, 68.64], 470, 800, 96)
    late(ctx, mix(3540, 3600, lin(t, t0, th + 0.5)) + max(0, t - th - 0.5))
hit(on('hour', 65), 0.5, 0.2, 0.3, 'thud', 0.06)
for i, tt_ in enumerate((67.829, 68.235, 68.64)):
    hit(tt_, 0.3 + 0.1 * i, 0.0, 0.25, 'thud', 0.04, -5)


# "How bizarre" is not set as type: the boss's reply bubble types it as it is sung
sing('c2c', 69.0, 72.9,
     blk((620, 92, 560, 130), (4,), (0, 4), 'pop', accent={'boss'}),
     blk((640, 395, 520, 290), (2, 2), (4, 8), 'pop', accent={'truth'}),
     blk((640, 765, 230, 200), (1, 1), (8, 10), 'pop'))


def c2c(ctx, t):
    stage(ctx, t, 3, floor=False)
    t0 = T['c2c']; tt1, tt2 = on('told', 69), on('truth', 69); th, tb = on('How', 71), on('bizarre', 71)
    def scr(c):
        c.new_path(); c.rectangle(-146, -286, 292, 572)
        c.set_source(lgrad(0, -286, 0, 286, [(0, K.call_top), (1, K.call_low)])); c.fill()
        circle(c, 0, -120, 66, K.badge_blue); briefcase(c, 0, -92, 78)
        text_box(c, 'BOSS', -146, -40, 292, 70, 40, WHITE, 'text')
        sec = int(max(0, t - t0)) + 4
        text_box(c, f'0:{sec:02d}', -146, 26, 292, 44, 22, K.call_text, 'mono')
        circle(c, 0, 190, 42, RED)
        fill_rrect(c, -22, 183, 44, 14, 7, WHITE)
    k = out_back(lin(t, t0 - 0.05, t0 + 0.35), 1.2)
    phone(ctx, 400, mix(H + 420, 450, k), 700, t, draw_screen=scr, rot=0.04 * math.sin(t * 1.3))
    # what he said, and what he sent to prove it
    words = "There's a goat on my car."
    typed = int(len(words) * lin(t, tt1 - 0.1, tt2 + 0.45))
    bubble(ctx, 1790, 350, words, 'r', CREAM, MAROON, 46, 1100, 'text', k=out_back(lin(t, tt1 - 0.4, tt1 - 0.08)), typed=typed)
    def photo(c):
        c.set_source(lgrad(0, -200, 0, 200, [(0, K.sky), (1, K.sky_low)])); c.paint()
        z = 0.78; c.save(); c.scale(z, z); c.translate(-GX, -(ROOF_Y - 20))
        with bleed():
            C.hill(c, GX + 200, ROOF_Y + 180, 1100, 260); C.road(c, ROAD_Y, t, 300, dashes=False)
            car_goat(c, t, chew=1.0, lid=0.42)
        c.restore()
    panel(ctx, 1500, 565, 560, 360, photo, out_back(lin(t, tt2 + 0.3, tt2 + 0.62), 1.4), 0.03, PAPER, 14, 22)
    reply = 'How bizarre.'
    bubble(ctx, 900, 905, reply, 'l', WHITE, INK, 64, 800, 'text', k=out_back(lin(t, th - 0.35, th - 0.05)),
              typed=int(len(reply) * lin(t, th, tb + 0.5)))
    kp = lin(t, th - 0.2, th + 0.05)
    if kp > 0:
        pill(ctx, 'BOSS', 910, 943, 20 * kp + 0.01, WHITE, alpha(INK, 0.6), 'text', 0.8, 0.5, align='l')
    LY['c2c'].draw(ctx, t)
    late(ctx, 3700 + (t - 69) * 6)
CUES += [(on('told', 69) - 0.1, 'tick', -5), (on('truth', 69) + 0.6, 'pop', -4), (on('How', 71), 'ding', -3)]
hit(on('bizarre', 71), 0.35, 0.0, 0.25, None, 0.05)


sing('c2d', 72.95, 75.8,
     blk((130, 840, 400, 130), (2,), (0, 2), 'pop'),
     blk((1345, 840, 450, 130), (3,), (3, 6), 'pop'))


def c2d(ctx, t):
    wide(ctx, t, 0.30, chew=1.0, lid=stare(t, 75.4), speed=30)
    tg = on('goat', 73)
    stretch(ctx, 'GOAT', 960, 905, 170, t, tg, tg + 0.76, CREAM, 'display', 1.5, MAROON, max_w=600)
    LY['c2d'].draw(ctx, t)
    late(ctx, 4020 + (t - 73) * 6)
hit(on('goat', 73), 0.6, 0.3, 0.4, 'thud', 0.1)


# ------------------------------------------------------------------ the bridge: half time, no shake, long looks
sing('b1', 76.5, 80.6,
     blk((120, 815, 760, 170), (3, 3), (0, 6), 'rise', accent={'curb'}),
     blk((1270, 120, 530, 320), (3, 3), (6, 12), 'rise', accent={'eyes'}))


def b1(ctx, t):
    """he sits down. Nobody is drawn: his briefcase and his coffee are on the kerb, and the goat looks down at them"""
    t0 = T['b1']
    look = smooth(lin(t, on('looked', 76) - 0.3, on('eyes', 76)))
    def kerb(c):
        kk = out_back(lin(t, on('sat', 76) - 0.3, on('sat', 76) + 0.05), 1.3)
        briefcase(c, 1500, 865, 230 * kk)
        mug(c, 1690, 865, 150 * out_back(lin(t, on('curb', 76) - 0.3, on('curb', 76) + 0.05), 1.3), t, 'TUE', PAPER, RED)
    wide(ctx, t, 0.36, back=kerb, chew=0.4, lid=0.42 - 0.3 * look, nod=0.30 * look, tilt=0.22 * look, pupil=1.0 * look)
    LY['b1'].draw(ctx, t)


sing('b2', 80.8, 84.3,
     blk((200, 200, 330, 460), (1, 1, 1), (0, 3), 'rise', accent={'level'}),
     blk((1390, 200, 330, 460), (1, 1, 1), (3, 6), 'rise', accent={'wise'}))


def b2(ctx, t):
    t0 = T['b2']
    grad_bg(ctx, K.plum, K.plum_deep, 0.2)
    dots_bg(ctx, t, alpha(WHITE, 0.05), 60, 6, (14, -8), 0.0)
    to, tw = on('old', 80), on('wise', 80)
    lid = 0.12 + 0.88 * bump(t, to + 0.05, 1.0)
    def eyes(c):
        c.set_source(lgrad(0, -360, 0, 360, [(0, K.panel_dusk), (1, K.panel_dusk_low)])); c.paint()
        with bleed():
            C.goat_eyes(c, 0, 36, mix(318, 350, lin(t, t0, t0 + 3.8)), t, lid, 0.5 * math.sin((t - t0) * 0.9))
    panel(ctx, W / 2, 430, 1620, 690, eyes, out_back(lin(t, t0 - 0.05, t0 + 0.35), 1.1))
    LY['b2'].draw(ctx, t)


sing('b3', 84.4, 87.9,
     blk((1060, 812, 740, 180), (3, 2), (0, 5), 'pop', 'sticker', size=96, accent={'meeting'}),
     blk((120, 812, 660, 180), (3, 2), (5, 10), 'pop', 'sticker', size=96, accent={'tie'}))


def b3(ctx, t):
    """what it never had floats off over the street: his nine o'clock and his tie"""
    tm, tt_ = on('meeting', 84), on('wore', 84)
    wide(ctx, t, 0.42, chew=0.3, lid=0.3, nod=-0.08, speed=22)
    def float_up(draw, t0, x0, y0, dx, dy, life=2.6):
        d = t - t0
        if d < -0.3 or d > life:
            return
        k = out_back(lin(t, t0 - 0.3, t0), 1.4); e = smooth(lin(d, 0, life))
        a = 1 - smooth(lin(d, life - 0.7, life))
        ctx.save(); ctx.translate(x0 + dx * e + 14 * math.sin(d * 2.1), y0 + dy * e)
        group(ctx, lambda: draw(k, 0.5 * e * (1 if dx > 0 else -1) + 0.08 * math.sin(d * 2.6)), a)
        ctx.restore()
    float_up(lambda k, r: cal_card(ctx, 0, 0, 230 * k, 'MEETING', '9:00', RED, r), tm, 1480, 470, 120, -170, 2.5)
    float_up(lambda k, r: C.necktie(ctx, 0, -90, 210 * k, r, wave=math.sin(t * 4)), tt_, 620, 470, -90, -130, 1.3)
    LY['b3'].draw(ctx, t)


# the words pass like the clouds: they come in from the right and the whole block drifts left
sing('b4', 88.1, 91.8,
     blk((1265, 100, 540, 540), (2, 3, 3, 2, 2), None, 'right', accent={'clouds'}, drift=(-60, 0, 88.1, 91.8)))


def b4(ctx, t):
    t0 = T['b4']
    up = smooth(lin(t, t0, t0 + 1.2))
    wide(ctx, t, mix(0.44, 0.5, lin(t, t0, t0 + 3.8)), clouds=1.25, speed=120, chew=0.25, lid=0.25, nod=-0.28 * up,
         tilt=-0.1 * up, pupil=-0.3)
    LY['b4'].draw(ctx, t)


sing('b5', 92.0, 96.7,
     blk((120, 815, 800, 170), (3, 3), (0, 6), 'rise'),
     blk((1240, 380, 540, 200), (3, 3), (6, 12), 'pop', accent={'called', 'hill'}))


def b5(ctx, t):
    tl, th, tc = on('lifted', 92), on('head', 92), on('called', 94)
    up = smooth(lin(t, tl, th + 0.1)); op = smooth(lin(t, tc - 0.08, tc + 0.16)) * (1 - smooth(lin(t, 96.5, 96.85)))
    nod, tilt = -0.28 - 0.34 * up, -0.1 - 0.14 * up
    wide(ctx, t, 0.54, chew=0.2 * (1 - up), lid=0.25 + 0.5 * op, nod=nod, tilt=tilt, jaw=op, speed=40)
    mx, my = C.mouth_xy(GX, ROOF_Y, GOAT_S, 1, nod, tilt)
    for i in range(4):
        rings(ctx, t, tc + i * 0.36, mx + 20, my, alpha(CREAM, 0.9), 2, 620, 12, 0.9)
    stretch(ctx, 'MEEEH', 1490, 250, 150, t, tc, tc + 1.3, CREAM, 'display', 1.45, MAROON, max_w=560)
    LY['b5'].draw(ctx, t)
hit(on('called', 94), 0.55, 0.25, 0.3, 'whoosh', 0.08)

# the nine that answer: (start on the hill, where it ends on the street, coat, when it sets off)
HERD = [(-190, 290, 1), (60, 520, 2), (-120, 1490, 3), (150, 1645, 4), (-40, 630, 5), (220, 1310, 6), (-250, 405, 7),
        (110, 1570, 8), (10, 1400, 9)]
HERD_T0, HERD_STEP, HERD_RUN = 97.2, 0.36, 2.3


def green_top(x):
    """where the grass begins at x: the hill's ridge, or the far edge of the meadow"""
    u = (x - 1260) / 700
    return min(612 - 300 * (1 - u * u) ** 1.5 if abs(u) < 1 else 612, 572)


def herd(ctx, t, front):
    """nine goats answer. Each runs from the ridge to its place on the street with its hooves on the grass all the
    way (it follows the ridge where a straight line would cross the sky), grows as it comes nearer, turns to the car
    as it slows, and stops. Far goats are drawn behind the car; from the kerb on a goat is in front of it, and it
    changes layer by a 0.3 s dissolve, so nothing jumps in front of the car in one frame. Nearest goat last."""
    out = []
    for i, (hx, tx, ci) in enumerate(HERD):
        ti = HERD_T0 + i * HERD_STEP
        k = lin(t, ti, ti + HERD_RUN)
        if k <= 0:
            continue
        e = inout(k)
        x0, y0 = 1260 + hx, green_top(1260 + hx) + 14
        y1 = 866 + 15 * (i % 3)
        x = mix(x0, tx, e); y = max(mix(y0, y1, e ** 1.5), green_top(x) + 14)
        s = mix(46, GOAT_S, clamp((y - 330) / (y1 - 330)) ** 1.2)
        going, rest = (1 if tx > x0 else -1), (1 if tx < CAR_X else -1)
        look = mix(going, rest, smooth(lin(e, 0.86, 0.985)))
        look = math.copysign(max(abs(look), 0.05), look if look else rest)
        near = smooth(lin(y, 745, 840))
        if (front and near <= 0) or (not front and near >= 1):
            continue
        out.append((y, i, x, s, look, k, e, ci, going, near))
    for y, i, x, s, look, k, e, ci, going, near in sorted(out):
        def one():
            C.billy(ctx, x, y, s, t, look=look, stride=1 - smooth(lin(k, 0.86, 1.0)), col=C.COATS[ci], seed=i * 1.7,
                    chew=0.6 * smooth(lin(k, 0.95, 1.0)), lid=None, tag='goat' if k >= 1 else 'running goat')
        if not front:
            for j in range(3):          # dust behind the hooves
                circle(ctx, x - going * (0.5 + 0.22 * j) * s, y - 0.06 * s, 0.07 * s * (1 + j * 0.4),
                       alpha(WHITE, (0.30 - 0.08 * j) * (1 - smooth(lin(e, 0.6, 0.86)))))
            one()
        elif near >= 1:
            one()
        else:
            group(ctx, one, near)


sing('b6', 96.9, 100.9,
     blk((115, 88, 370, 250), (3, 1, 1), None, ('pop', 'drop', 'drop'), fill=(1.0, 0.62, 0.8), accent={'down'}))


def b6(ctx, t):
    t0 = T['b6']
    wide(ctx, t, 0.56, back=lambda c: herd(c, t, False), chew=0.0, lid=0.3, nod=-0.25 + 0.2 * smooth(lin(t, t0, t0 + 1)), tilt=-0.1, speed=40)
    herd(ctx, t, True)
    n = 1 + sum(1 for i in range(len(HERD)) if t >= HERD_T0 + i * HERD_STEP + HERD_RUN)
    kp = out_back(lin(t, t0 + 0.7, t0 + 1.05))
    if kp > 0:
        steady(lambda c: pill(c, f'GOATS: {n}', HUD[0] + HUD[2] - 2, HUD[1] + 58, 44 * kp + 0.01, MAROON, CREAM, 'display', 0.9, 0.6, align='r'))
    LY['b6'].draw(ctx, t)
for i in range(len(HERD)):
    ta_ = HERD_T0 + i * HERD_STEP + HERD_RUN
    HITS.append((ta_, 0.22 + 0.03 * i, 4.0)); CUES.append((ta_, 'thud', -10 + i))
CUES.append((102.7, 'riser', -8))                # it ends as the last chorus begins


# ------------------------------------------------------------------ the last chorus: ten goats, one car
def pile_layout(cx=CAR_X, ground=850, z=0.6):
    """ten goats on the car, as a wider camera sees them: the car and the goats are scaled together (z), so the goat
    is the same size against the car as everywhere else. Four on the car (boot, roof, roof, bonnet), three on their
    backs, two on theirs, and the one that started it on top."""
    cs, gs = CAR_S * z, GOAT_S * z
    kc = cs / 300; cy = ground - 0.33 * cs
    back = 0.635 * gs
    r1 = [(-128, 1), (-46, -1), (34, 1), (124, -1)]
    row1 = [(cx + xu * kc, cy + car_top(xu) * kc + 3, lk) for xu, lk in r1]
    def above(row, lks, sink=7):
        return [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - back + sink, lk) for a, b, lk in zip(row, row[1:], lks)]
    row2 = above(row1, (1, -1, 1)); row3 = above(row2, (-1, 1)); row4 = above(row3, (1,))
    goats = []
    for r, row in enumerate((row1, row2, row3, row4)):
        for j, (x, y, lk) in enumerate(row):
            n = len(goats)
            goats.append(dict(x=x, y=y, s=gs, look=lk, col=C.COATS[(n + 1) % 10] if r < 3 else C.CREAM, seed=n * 1.3, row=r))
    return dict(cx=cx, cy=cy, cs=cs, goats=goats)


PILE = pile_layout()


def pile(ctx, t, n=10, sway=0.0, lids=None, order=None):
    """the car and the first n goats of the pile (the hero is the last one, on top)"""
    L = PILE
    car(ctx, L['cx'], L['cy'], L['cs'])
    gs = L['goats']
    show = gs[:max(0, n - 1)] + ([gs[-1]] if n >= 10 else [])
    if 0 < n < 10:
        show = gs[:n]
    for i, g in enumerate(show):
        nd = sway * 0.10 * math.sin(2 * math.pi * t / (60 / TRACK.bpm * 2) + i * 1.1)
        C.billy(ctx, g['x'], g['y'], g['s'], t, look=g['look'], col=g['col'], seed=g['seed'], chew=0.6 if i % 3 else 1.0,
                lid=(lids if lids is not None else (0.42 if g['row'] == 3 else None)), nod=nd, shadow=False)


# the count on the left, the goats on the right, the car's words on the road, and the men's answer mirrors them
sing('c3a', 103.2, 105.6,
     blk((115, 135, 470, 105), (2,), (0, 2), 'pop'),
     blk((115, 250, 470, 300), (1,), (2, 3), 'slam', size=320, accent={'ten'}),
     blk((1320, 250, 480, 300), (1,), (3, 4), 'slam', size=320),
     blk((115, 815, 620, 170), (3,), (4, 7), 'pop'))


def c3a(ctx, t):
    stage(ctx, t, 0)
    tt_, tg = on('ten', 103), on('goats', 103)
    pile(ctx, t)
    LY['c3a'].draw(ctx, t)
    echo_row(ctx, t, ['ON', 'MY', 'CAR!'], [105.961, 106.332, 106.766], 1440, 905, 100)
hit(on('ten', 103), 0.7, 0.4, 0.5, 'thud', 0.1); hit(on('goats', 103), 0.85, 0.3, 0.5, 'thud', 0.12)
for i, tt_ in enumerate((105.961, 106.332, 106.766)):
    hit(tt_, 0.3 + 0.1 * i, 0.0, 0.25, 'thud', 0.04, -5)


sing('c3b', 107.1, 109.4,
     blk((1365, 150, 440, 540), (2, 1, 1, 2), None, 'right', accent={'whose'}))


def c3b(ctx, t):
    stage(ctx, t, 1, floor=False)
    t0 = T['c3b']
    for i in range(10):
        ti = t0 + 0.12 + i * 0.2
        k = out_back(lin(t, ti - 0.02, ti + 0.3), 1.6)
        if k > 0:
            ctx.save(); ctx.translate(225 + (i % 5) * 240, 250 + (i // 5) * 245); ctx.rotate(0.04 * math.sin(i * 2.3) + 0.015 * math.sin(t * 2 + i))
            name_badge(ctx, 0, 0, 212 * k, '?', [RED, K.blue, K.teal, K.violet, K.rose][i % 5])
            ctx.restore()
    LY['c3b'].draw(ctx, t)
    echo_row(ctx, t, ['WHOSE', 'THEY', 'ARE?!'], [109.626, 110.203, 110.589], 705, 770, 104)
for i in range(10):
    CUES.append((round(107.25 + i * 0.2, 3), 'pop', -10))
for i, tt_ in enumerate((109.626, 110.203, 110.589)):
    hit(tt_, 0.3 + 0.1 * i, 0.0, 0.25, 'thud', 0.04, -5)


sing('c3c', 110.85, 114.65,
     blk((160, 92, 400, 172), (2, 2), (0, 4), 'drop', accent={'nine'}),
     blk((630, 92, 400, 172), (2, 2), (4, 8), 'drop', accent={'ten'}),
     # "far" is sung 0.08 s before the cut, so this block's words take 0.5 s to grow: early enough to be read
     blk((1140, 92, 620, 172), (2, 2), (8, 12), 'grow', accent={'happier'}, dur=0.5))


def c3c(ctx, t):
    stage(ctx, t, 2, floor=False)
    t0 = T['c3c']; tn, tt_, th, tf = on('nine', 110), on('ten', 112), on('happier', 112), on('far', 113)
    k = out_back(lin(t, t0 - 0.05, t0 + 0.3), 1.2)
    cal_card(ctx, 360, 520, 370 * k, 'MEETING', '9:00', RED, -0.05)
    cal_card(ctx, 830, 520, 370 * k, 'MEETING', '10:00', K.blue, 0.04)
    stamp(ctx, 'MISSED', 372, 660, 40, t, tn, MAROON, -0.2)
    stamp(ctx, 'MISSED', 842, 660, 40, t, tt_, MAROON, -0.14)
    v = mix(0.18, 1.0, out_back(lin(t, th, tf), 1.2))
    kg = out_back(lin(t, tt_ + 0.15, tt_ + 0.5), 1.2)
    if kg > 0:
        ctx.save(); ctx.translate(1450, 640); ctx.scale(0.9 * kg, 0.9 * kg)
        card(ctx, -320, -330, 640, 590, K.gauge_card, 34)
        gauge(ctx, 0, 0, 250, clamp(v), GOLD, 'HAPPINESS', 'MAX' if v > 0.97 else f'{int(clamp(v) * 100)}%')
        ctx.restore()
    LY['c3c'].draw(ctx, t)
hit(on('nine', 110), 0.5, 0.15, 0.3, 'thud', 0.06); hit(on('ten', 112), 0.5, 0.15, 0.3, 'thud', 0.06)
hit(on('far', 113), 0.4, 0.2, 0.3, 'ding', 0.05)


sing('c3d', 114.7, 118.0,
     blk((150, 185, 470, 95), (2,), (0, 2), 'pop'),
     blk((150, 420, 470, 250), (2, 1), (4, 7), 'pop'))


def c3d(ctx, t):
    stage(ctx, t, 3)
    tg = on('goats', 114.7)
    bunting(ctx, WX0 + 30, WX1 - 30, 96, 70, 18, [RED, GOLD, K.teal, CREAM], t)
    pile(ctx, t, sway=1.0)
    stretch(ctx, 'TEN GOATS', 385, 330, 150, t, tg, tg + 0.9, CREAM, 'display', 1.3, MAROON, max_w=460)
    kk = out_back(lin(t, on('ten', 114.7) - 0.3, on('ten', 114.7)), 1.5)
    if kk > 0:
        ctx.save(); ctx.translate(1575, 380); ctx.scale(kk, kk)
        slab_text(ctx, '10', 0, 120, 240, GOLD, MAROON, 'display', 14, 20)
        pill(ctx, 'GOATS ON CAR', 0, 210, 34, CREAM, alpha(MAROON, 0.92), 'display', 0.9, 0.6)
        ctx.restore()
    for tc_ in (tg, B(tg + 1.88)):
        confetti(ctx, t, tc_, 110, int(tc_), W / 2, 520, 1.3, 1.0, [RED, GOLD, CREAM, K.teal, WHITE])
    LY['c3d'].draw(ctx, t)
hit(on('goats', 114.7), 0.8, 0.4, 0.5, 'thud', 0.12)


# ------------------------------------------------------------------ the end: it is not a car now
def dusk_stage(ctx, t, tod, grass=0.0):
    grad_bg(ctx, ramp(SKY_TOP, tod), ramp(SKY_BOT, tod))
    if tod > 0.82:
        sparkles(ctx, t, 7, 46, alpha(WHITE, lin(tod, 0.82, 1.0)), (0, 0, W, 620), 15)
    with bleed():
        burst(ctx, W / 2, 480, 0, 2400, 22, alpha(WHITE, 0.10 * (1 - lin(tod, 0.8, 1.0))), t * 0.1, 0.5)
    C.road(ctx, ROAD_Y, t, dashes=False)
    if grass > 0:       # the grass comes up over the road: a hill has no asphalt
        meadow(ctx, mix(H + 80, ROAD_Y - 60, grass), t)


sing('o1', 119.4, 121.3,
     blk((1310, 170, 470, 480), (2, 2, 1), None, 'drop', accent={'not'}))


def o1(ctx, t):
    t0 = T['o1']; tn, tc = on('not', 119), on('car', 119)
    dusk_stage(ctx, t, 0.79)
    pile(ctx, t)
    k = out_back(lin(t, t0 + 0.02, t0 + 0.34), 1.3)
    drop_ = in_cubic(lin(t, 121.6, 122.3))
    if k > 0 and drop_ < 1:
        ctx.save(); ctx.translate(350, 380 + 900 * drop_); ctx.rotate(0.5 * drop_); ctx.scale(k, k)
        card(ctx, -230, -150, 460, 300, PAPER, 30)
        text_box(ctx, 'THIS IS A', -230, -150, 460, 100, 36, K.brown, 'text')
        text_box(ctx, 'CAR', -230, -70, 460, 200, 150, INK, 'display')
        ks = lin(t, tn - 0.02, tn + 0.22)
        if ks > 0:
            line_ = [(-190, 44), (-190 + 380 * ks, 12)]
            strand(ctx, line_, 22, RED)
        ctx.restore()
    grade(ctx, 0.66)
    LY['o1'].draw(ctx, t)
hit(on('not', 119), 0.5, 0.2, 0.3, 'whoosh', 0.06)


sing('o2', 123.6, 125.6,
     blk((115, 150, 470, 470), (2, 1), None, ('pop', 'slam'), size=300, fill=(0.5, 1.0), accent={'hill'}))


def o2(ctx, t):
    th = on('hill', 123)
    g = smooth(lin(t, th, th + 1.6))
    dusk_stage(ctx, t, 0.80, g)
    pile(ctx, t)
    ks = out_back(lin(t, th - 0.3, th), 1.5)
    sign(ctx, 1560, 866, 400 * ks, 'HILL', K.sign_green, -0.04 * (1 - ks))
    confetti(ctx, t, th, 130, 5, W / 2, 520, 1.3, 1.0, [RED, GOLD, CREAM, K.teal, WHITE])
    grade(ctx, 0.68)
    LY['o2'].draw(ctx, t)
hit(on('hill', 123), 0.9, 0.5, 0.6, 'thud', 0.14)


def o3(ctx, t):
    """the band plays the day out: lights, flags, a mirror ball, and ten goats that sway and do not get down"""
    t0 = T['o3']
    tod = mix(0.80, 0.93, lin(t, t0, t0 + 5.6))
    dusk_stage(ctx, t, tod, 1.0)
    bunting(ctx, WX0 + 30, WX1 - 30, 96, 70, 18, [RED, GOLD, K.teal, CREAM], t)
    pile(ctx, t, sway=1.0)
    sign(ctx, 1560, 866, 400, 'HILL', K.sign_green)
    grade(ctx, tod)
    kd = out_cubic(lin(t, t0 + 0.2, t0 + 1.1))
    disco_ball(ctx, 350, mix(-160, 330, kd), 110, t)
    for i in range(16):            # the mirror ball's spots wander over the street
        a = t * 0.8 + i * 0.3927
        x = 350 + math.cos(a) * (300 + 70 * (i % 4)) * 2.2; y = 520 + math.sin(a * 1.3 + i) * 300
        if WX0 < x < WX1 and WY0 < y < WY1:
            ellipse(ctx, x, y, 26, 16, alpha(K.glint, 0.22 * kd), a)
    for tc_ in TRACK.bars:
        if t0 <= tc_ < t0 + 5.6:
            confetti(ctx, t, tc_, 60, int(tc_ * 3), W / 2, 420, 1.4, 0.9, [RED, GOLD, CREAM, K.teal, WHITE], 2.6)
    late(ctx, label="TIME LOST TO GOAT  who's counting")


def o4(ctx, t):
    """night. The pile is a dark shape against the sky, and ten level pupils are still looking at him."""
    t0 = T['o4']; tend = TRACK.beats[-2]
    dusk_stage(ctx, t, 1.0, 1.0)
    pile(ctx, t, lids=0.0)
    sign(ctx, 1560, 866, 400, 'HILL', K.sign_green)
    dark = smooth(lin(t, t0, t0 + 0.8))
    ctx.new_path(); ctx.rectangle(0, 0, W, H); src(ctx, alpha(K.midnight, 0.74 * dark)); ctx.fill()
    shut = smooth(lin(t, tend, tend + 0.35))
    for i, g in enumerate(PILE['goats']):          # the eyes stay lit
        ex, ey = C.eye_xy(g['x'], g['y'], g['s'], g['look'])
        k = g['s'] / 300
        lid = max(C.auto_blink(t, g['seed'] * 2.3, 2.9), shut)
        if lid < 0.95:
            ctx.save(); ctx.translate(ex, ey); ctx.rotate(0.12 * g['look'])
            ctx.set_source(rgrad(0, 0, 60 * k, [(0, alpha(K.eye_glow, 0.6 * dark)), (1, alpha(K.eye_glow, 0))])); ctx.new_path(); ctx.arc(0, 0, 60 * k, 0, 7); ctx.fill()
            ctx.scale(1, 1 - lid)
            ellipse(ctx, 0, 0, 15 * k, 11.5 * k, K.eye_glow)
            fill_rrect(ctx, -9.5 * k, -3.6 * k, 19 * k, 7.2 * k, 3.6 * k, K.ink)
            ctx.restore()
    ta = B(t0 + 0.9)
    edged(ctx, 'THERE ARE TEN GOATS', 430, 300, 66, CREAM, out_back(lin(t, ta - 0.32, ta), 1.5), -0.02)
    edged(ctx, 'ON MY CAR', 430, 415, 110, GOLD, out_back(lin(t, B(ta + 0.9) - 0.32, B(ta + 0.9)), 1.5), 0.015)
    ke = lin(t, ta + 1.8, ta + 2.2)
    if ke > 0:
        steady(lambda c: pill(c, 'a song about a goat, drawn in code', HUD[0] + HUD[2] / 2, HUD[1] + HUD[3] - 44, 30, alpha(CREAM, ke),
                              alpha(MAROON, 0.9 * ke), 'text', 0.9, 0.6))
hit(TRACK.beats[-2], 0.5, 0.3, 0.3, 'thud', 0.06)


# ------------------------------------------------------------------ the lyric rule, as a check
_bad = lyr.check(LINES)
if _bad:
    raise SystemExit('LYRIC CHECK (two lines in a row in the same place, or three that come in the same way):\n  ' + '\n  '.join(_bad))


# ------------------------------------------------------------------ the cut list (every cut on a beat)
T = {}
plan = [
    ('hook', 0.0, hook), ('title', cut(6.0), title), ('pre', cut(9.75), pre),
    ('v1a', cut(13.0), v1a), ('v1b', cut(16.8), v1b), ('v1c', cut(20.5), v1c), ('v1d', cut(24.25), v1d),
    ('c1a', cut(27.95), c1a), ('c1b', cut(31.78), c1b), ('c1c', cut(35.54), c1c), ('c1d', cut(39.1), c1d), ('c1e', cut(43.5), c1e),
    ('v2a', cut(46.9), v2a), ('v2b', cut(50.55), v2b), ('v2c', cut(54.3), v2c), ('v2d', cut(58.1), v2d),
    ('c2a', cut(61.65), c2a), ('c2b', cut(65.05), c2b), ('c2c', cut(69.28), c2c), ('c2d', cut(72.95), c2d),
    ('b1', cut(76.3), b1), ('b2', cut(80.7), b2), ('b3', cut(84.3), b3), ('b4', cut(88.05), b4), ('b5', cut(91.8), b5),
    ('b6', cut(96.75), b6),
    ('c3a', cut(103.1), c3a), ('c3b', cut(107.37), c3b), ('c3c', cut(111.15), c3c), ('c3d', cut(114.5), c3d),
    ('o1', cut(119.3), o1), ('o2', cut(123.5), o2), ('o3', cut(127.64), o3), ('o4', cut(133.27), o4),
]
for name, t0, fn in plan:
    T[name] = t0
SHOTS = [(t0, (plan[i + 1][1] if i + 1 < len(plan) else DUR), fn) for i, (name, t0, fn) in enumerate(plan)]
for name, t0, fn in plan[1:]:
    CUES.append((t0, 'whoosh', -13))

# the party dissolves into the same hill at night: time passing in one place (a film over 20 s has a designed seam)
SEAMS = {T['o4']: tr.dissolve(0.5)}

CHORUS = [(T['c1a'], T['c1e']), (T['c2a'], T['b1']), (T['c3a'], T['o1'])]
CALM = (T['b1'], T['b5'])


def tilt(t):
    """the picture as a card in space: it swings slowly through each chorus and kicks sideways on a hit"""
    ry = rz = 0.0
    for a, b in CHORUS:
        if a <= t < b:
            env = smooth(lin(t, a, a + 0.4)) * (1 - smooth(lin(t, b - 0.4, b)))
            bar = 60 / TRACK.bpm * 4
            ry += 0.05 * env * math.sin(2 * math.pi * t / (bar * 2))
            rz += 0.012 * env * math.sin(2 * math.pi * t / (bar * 4))
            break
    for t0, k in TILT_KICKS:
        d = t - t0
        if 0 <= d < 1.0:
            ry += k * math.exp(-d * 6) * math.cos(d * 16)
    return ry, rz


def shake(t):
    """(dx, dy, roll): every hit adds trauma that dies away; the shake is noise scaled by its square, sideways
    first and a third as much up and down, so it reads as an impact and never as a bounce"""
    tr = min(1.0, sum(k * math.exp(-d * max(0.0, t - t0)) for t0, k, d in HITS if t0 - 0.02 <= t < t0 + 3)) ** 2
    if tr < 1e-4:
        return 0.0, 0.0, 0.0
    return 40 * tr * noise1(t * 22, 1), 13 * tr * noise1(t * 22, 2), 0.025 * tr * noise1(t * 18, 3)


def overlay(ctx, t):
    draw_steady(ctx)


def post(fr, t):
    """on the finished picture: the shake and the tilt (both extend the picture by its own mirror image, so no edge
    ever shows), the flash and the colour split of a hit, a vignette and the brand's grain"""
    k = fr.shape[0] / H
    dx, dy, roll = shake(t)
    ry, rz = tilt(t)
    fr = fx.shift(fr, dx * k, dy * k)
    fr = fx.tilt(fr, 0.0, ry, rz + roll)
    fl = sp = 0.0
    for t0, kind, amt, d in FXEV:
        dd = t - t0
        if -0.02 <= dd < d:
            e = amt * (1 - max(dd, 0) / d)
            if kind == 'flash': fl = max(fl, e)
            elif kind == 'split': sp = max(sp, e)
    fr = fx.rgb_split(fr, sp * 12 * k)
    fr = fx.flash(fr, fl)
    fr = fx.vignette(fr, 0.18)
    return fx.grain(fr, t, BRAND.grain)

# Found by the first forensics pass on the rendered file (10 Dec 2026): a goat's head at 101.7 s and the end of the hill wipe at 125.2 s. The film was approved as it is,
# so these are listed rather than changed; fixing them is a later round (docs/decisions.md, Forensics thresholds).
KNOWN = 'found by the first forensics pass, left as approved'
FORENSICS = [
    (101.52, 101.82, KNOWN),
    (125.02, 125.32, KNOWN),
]
