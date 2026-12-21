"""TOGETHER REEL: Nana's day out, told in the moves of motionkit/together.py. A demo and review film.

    python -m motionkit.storyboard examples/together-reel/storyboard.csv --film examples/together-reel/film.py
    python -m motionkit.render examples/together-reel/film.py --check
    python -m motionkit.craft examples/together-reel/film.py
    python -m motionkit.pace examples/together-reel/film.py
    python -m motionkit.render examples/together-reel/film.py --sheet out/together-reel/sheet.png
    python -m motionkit.preview examples/together-reel/film.py --out out/together-reel

It is Nana's birthday. Sam meets her off the morning train: a hug, and the two turn and walk off together without a
cut, out of the picture. Rui slaps her a high five in the park; Iris bumps fists with her in the hall; Bruno walks up
the high street with a present; the rain comes, she slips on the park path and Max pulls her up; she and Bruno toast
the sunset on the beach and he walks her home through the park at dusk; and at night, at home, Sam spins her under
his arm and she lands it. Each moment is snapped: the photo flies into the strip along the bottom, where the tally
counts them, and at the end the photos lay out the day and the tally grows into the title. The strip is drawn in the
overlay, above the seams, so no words ride through one. Every contact lands on a beat of the music bed.
"""
import math, os, sys, zlib
from contextlib import contextmanager
import cairo
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, scenes, vfx, amb, together as TG, figure as F, workdesk as WD
from motionkit import transitions as tr
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=11)  # a bright bed made in code (docs/RULES.md, Music beds)
SHOTS = []
HEADS = []                                  # (t0, heading, the hour and the place) of each shot, for the strip
SNAPS = []                                  # (t, shot index, caption, crop box) the photo of each moment
CUES = []
PLACES = {}
BAND = 150                                  # px: the strip along the bottom (the heading, the hour, the photos, the tally)
PIC = C.H - BAND                            # the picture above it
PHOTO = (400, 300)                          # px of a photo in the album (a 4:3 crop of the picture)


def place(slug):
    """a scene of scenes/, loaded once"""
    if slug not in PLACES:
        PLACES[slug] = scenes.load(slug)
    return PLACES[slug]


def tall(build, ph):
    """a build's own height in px, where pop-sam is ph tall"""
    return ph * F.height_of(build) / F.height_of('pop-sam')


def framed(x, y, z, sx, sy):
    """the lens (x, y, z, sx, sy) held so the place still fills the picture: its point (x, y) is drawn at (sx, sy), z
    times closer, and no edge of the place comes into the picture above the strip"""
    sx = min(max(sx, C.W - z * (C.W - x)), z * x)
    sy = min(max(sy, PIC - z * (C.H - y)), z * y)
    return x, y, z, sx, sy


@contextmanager
def lens(ctx, cam):
    """draw the place through the lens cam = (x, y, z, sx, sy) (see framed)"""
    x, y, z, sx, sy = framed(*cam)
    with C.at(ctx, sx, sy, scale=z):
        ctx.translate(-x, -y)
        yield


def on_screen(cam, p):
    """where the place's point p lands on the screen through the lens"""
    x, y, z, sx, sy = framed(*cam)
    return sx + (p[0] - x) * z, sy + (p[1] - y) * z


def shot(title, beats, hour):
    """add the function as the next shot, `beats` beats long, named in the strip with its hour and place"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0

        def run(ctx, t, fn=fn, t0=t0):
            fn(ctx, t, t0)
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + beats * BEAT, run))
        HEADS.append((t0, title, hour))
        return fn
    return put


def snap(t, caption, cam, who):
    """the moment at t becomes a photo: cam(t) the shot's lens, who(None, t) the pair solved there; the crop is 4:3
    about the two of them, with room above the heads"""
    r = who(None, t)
    pts = [on_screen(cam(t), (b[i], b[j])) for b in r['boxes'] for i in (0, 2) for j in (1, 3)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    h = min(PIC, max(420.0, (y1 - y0) * 1.3, (x1 - x0) * 0.95 * 3 / 4))
    w = h * 4 / 3
    cx = min(max((x0 + x1) / 2, w / 2), C.W - w / 2)
    cy = min(max((y0 + y1) / 2 - (y1 - y0) * 0.04, h / 2), PIC - h / 2)
    SNAPS.append((t, len(SHOTS) - 1, caption, (cx - w / 2, cy - h / 2, w, h)))


def pair(ctx, kind, x, y, ph, t, hit, a, b, view_=0.0, burst=True, **kw):
    """the two at (x, y), pop-sam ph tall, the move's t0 at `hit`; a burst where they meet as it lands"""
    res = TG.play(ctx, kind, x, y, tall(a, ph), t, hit, a, b, view_, **kw)
    if ctx is not None and burst and res['contact'] is not None:
        cx, cy = res['contact']
        vfx.pop(ctx, t, hit, cx, cy, r=ph * 0.16, cols=('accent', 'primary', 'paper'), n=9, dur=0.5)
    return res


# ---------------------------------------------------------------------------------------------- 1 the morning train
T_TRAIN = 0.0
H_TRAIN = T_TRAIN + 4 * BEAT                 # the embrace
X1, Y1, PH1, V1 = 760.0, 1040.0, 330.0, 35.0
WALK1 = H_TRAIN + 2.86                       # the first step of the walk off


def cam1(t):
    """a push in on the two as they meet (the train's windows above the picture); as they turn, the lens pulls back
    to the platform, and once they walk it drifts the other way and lets them go"""
    k = C.smooth(C.lin(t, H_TRAIN + 0.6, WALK1 + 0.6))
    push = 0.14 * C.out_cubic(C.lin(t, T_TRAIN, T_TRAIN + 2.2))
    drift = 150.0 * max(0.0, t - WALK1) ** 1.2
    return X1, Y1, 2.24 + push - 0.7 * k, 960.0 - drift, 820.0 + 80 * k


def who1(ctx, t):
    """Sam and Nana: the hug, then the turn and the walk off together"""
    return pair(ctx, 'walk_off', X1, Y1, PH1, t, H_TRAIN, 'pop-sam', 'pop-nana', V1, burst=False, first='hug', steps=12)


@shot('a hug, then walk off', 16, '8:10  the platform')
def platform(ctx, t, t0):
    """the morning train pulls out behind them; Sam and Nana hug on the beat, turn on the spot, step by step, and walk
    off together out of the picture"""
    sc = place('train-station')
    k = min(2.0, 1.08 + 0.12 * (t - t0) + 0.8 * C.in_cubic(C.lin(t, t0, t0 + 3.0)))   # the train she came on pulls out
    with lens(ctx, cam1(t)):
        scenes.draw(ctx, t, sc, 0.0, lambda c: who1(c, t), crowd=False, train=k)


snap(H_TRAIN + 0.25, 'walk_off(first="hug")', cam1, who1)
CUES += [(T_TRAIN + 0.3, 'whoosh', -4), (H_TRAIN, 'thud'), (H_TRAIN + 0.22, 'pop', -4), (WALK1, 'tick', -6),
         (WALK1 + 0.54, 'tick', -6), (WALK1 + 2.16, 'tick', -6)]


# ---------------------------------------------------------------------------------------------- 2 a high five
T_FIVE = T_TRAIN + 16 * BEAT
H_FIVE = T_FIVE + 2 * BEAT
X2, Y2, PH2 = 1560.0, 905.0, 454.0


def cam2(t):
    """side on, waist up: a little push as the hands come up"""
    z = 1.9 + 0.12 * C.smooth(C.lin(t, T_FIVE, H_FIVE))
    return X2, Y2, z, 930.0 + 50 * C.smooth(C.lin(t, T_FIVE, T_FIVE + 2.5)), 1010.0


def who2(ctx, t):
    """Rui and Nana, side on: both faces"""
    return pair(ctx, 'high_five', X2, Y2, PH2, t, H_FIVE, 'pop-rui', 'pop-nana', 0.0)


@shot('high five', 4, '10:30  the park')
def park_five(ctx, t, t0):
    """Rui slaps her a high five on the park path in the sun: the slap on the third beat"""
    sc = place('park')
    with lens(ctx, cam2(t)):
        scenes.draw(ctx, t, sc, 0.05, lambda c: who2(c, t), crowd=False)


snap(H_FIVE + 0.05, 'high_five()', cam2, who2)
CUES += [(H_FIVE, 'pop')]


# ---------------------------------------------------------------------------------------------- 3 a fist bump
T_BUMP = T_FIVE + 4 * BEAT
H_BUMP = T_BUMP + 2 * BEAT
X3, Y3, PH3, V3 = 1060.0, 950.0, 497.0, 0.0


def cam3(t):
    """in the hall, the lens slides in toward the door as the fists come up"""
    k = C.smooth(C.lin(t, T_BUMP, H_BUMP + 0.4))
    return X3, Y3, 1.18 + 0.1 * k, 1000.0 - 50 * k, 900.0


def who3(ctx, t):
    """Iris and Nana bump fists"""
    return pair(ctx, 'fist_bump', X3, Y3, PH3, t, H_BUMP, 'pop-iris', 'pop-nana', V3)


@shot('fist bump', 4, '11:20  Iris at home')
def hall(ctx, t, t0):
    """Iris lets her in and they bump fists in the hall: the bump on the third beat"""
    sc = place('hallway')
    with lens(ctx, cam3(t)):
        scenes.draw(ctx, t, sc, 0.1, lambda c: who3(c, t))


snap(H_BUMP + 0.05, 'fist_bump()', cam3, who3)
CUES += [(H_BUMP, 'pop')]


# ---------------------------------------------------------------------------------------------- 4 a present
T_GIFT = T_BUMP + 4 * BEAT
H_GIFT = T_GIFT + 6 * BEAT                   # her hand takes the present
X4, Y4, PH4, V4 = 1085.0, 689.0, 178.0, 10.0
GIFT = (1.7, 1.2, 0.55)                      # the present's length, depth and height in hand lengths


def cam4(t):
    """the street wide as they walk up; the lens pushes in with Bruno and settles on the two"""
    k = C.smooth(C.lin(t, T_GIFT, H_GIFT))
    z = 2.2 + 1.15 * k
    return X4, Y4, z, 1000.0 - 120 * (1 - k), 880.0


def who4(ctx, t):
    """Bruno walks up with a present, Nana walks up to meet him, he hands it over"""
    return pair(ctx, 'walk_up', X4, Y4, PH4, t, H_GIFT, 'pop-bruno', 'pop-nana', V4, then='hand_over', steps=2,
                then_kw=dict(thing=present, size=GIFT))


def present(ctx, info):
    """Bruno's present: a box in the brand's red with a yellow ribbon round it both ways"""
    f0, f1, s0, s1, y0, y1 = info['box']
    cam, e = info['cam'], .003
    WD.box(ctx, cam, f0, f1, s0, s1, y0, y1, S.col('primary'))
    m, b = (f0 + f1) / 2, .08 * (f1 - f0)
    WD.box(ctx, cam, m - b, m + b, s0 - e, s1 + e, y0 - e, y1 + e, S.col('accent'))
    n, c = (s0 + s1) / 2, .07 * (s1 - s0)
    WD.box(ctx, cam, f0 - e, f1 + e, n - c, n + c, y0 - e, y1 + e, S.col('accent'))


def poster(ctx, sc):
    """the shelter's poster: the sea at sunset, where the day is going"""
    x, y, w, h = sc.layout()['poster']
    C.rect(ctx, x, y, w, h, S.col('accent'), w * 0.06)
    C.circle(ctx, x + w * 0.5, y + h * 0.5, w * 0.26, S.col('sun'))
    C.rect(ctx, x, y + h * 0.55, w, h * 0.45, S.col('primary'), w * 0.06)
    C.rect(ctx, x, y + h * 0.55, w, h * 0.06, S.col('glow'))


@shot('walk up, hand over', 8, '12:15  the high street')
def street(ctx, t, t0):
    """Bruno walks up the high street with a present; they stop face to face and he hands it over on the beat"""
    sc = place('city-street')
    with lens(ctx, cam4(t)):
        scenes.draw(ctx, t, sc, 0.2, lambda c: (poster(c, sc), who4(c, t)), traffic=0.35)


snap(H_GIFT + 0.3, 'hand_over()', cam4, who4)
CUES += [(H_GIFT - 3.09, 'tick', -6), (H_GIFT - 2.55, 'tick', -6), (H_GIFT - 2.01, 'tick', -6), (H_GIFT, 'pop')]


# ---------------------------------------------------------------------------------------------- 5 a hand up
T_RAIN = T_GIFT + 8 * BEAT
H_RAIN = T_RAIN + 3 * BEAT                   # the palms meet
X5, Y5, PH5, V5 = 860.0, 925.0, 454.0, -12.0


def cam5(t):
    """down on her at first, then up with her as she stands"""
    k = C.smooth(C.lin(t, H_RAIN, H_RAIN + 1.6))
    return X5, Y5, 1.5 + 0.06 * k, 900.0, 900.0 - 40 * k


def who5(ctx, t):
    """Nana has slipped in the rain and kneels; Max pulls her up"""
    return pair(ctx, 'help_up', X5, Y5, PH5, t, H_RAIN, 'pop-max', 'pop-nana', V5)


@shot('a hand up', 6, '16:40  rain in the park')
def park_rain(ctx, t, t0):
    """the rain has come; she has slipped on the wet path and kneels; Max braces and pulls her up: the grip on the
    third beat"""
    sc = place('park')
    with lens(ctx, cam5(t)):
        scenes.draw(ctx, t, sc, 0.72, lambda c: (down(c, t), who5(c, t)), crowd=False)
        hx, hy = HEAD5
        vfx.emote(ctx, t, T_RAIN + 0.5, hx + PH5 * 0.16, hy - PH5 * 0.1, 'exclaim', size=PH5 * 0.11, hold=0.6)


def down(ctx, t):
    """the puddle she has just gone down in throws up its splash as the mist clears"""
    x0, y0, x1, y1 = KNEE5
    vfx.splash(ctx, t, T_RAIN + 0.3, (x0 + x1) / 2, y1, w=PH5 * 0.5, h=PH5 * 0.35, col='soft', dur=0.9)


_r5 = who5(None, T_RAIN)
KNEE5, HEAD5 = _r5['boxes'][1], _r5['heads'][0]                    # where she kneels, where his head is
snap(H_RAIN + 1.45, 'help_up()', cam5, who5)
CUES += [(T_RAIN + 0.3, 'thud', -4), (T_RAIN + 0.5, 'blip', -6), (H_RAIN, 'pop'), (H_RAIN + 1.38, 'thud', -3)]


# ---------------------------------------------------------------------------------------------- 6 a toast at sunset
T_TOAST = T_RAIN + 6 * BEAT
H_TOAST = T_TOAST + 2 * BEAT                 # the clink
X6, Y6, PH6, V6 = 640.0, 905.0, 432.0, 0.0


def cam6(t):
    """waist up, against the sun on the sea; a slow push, and a punch in on the glasses as they meet"""
    z = 2.3 + 0.15 * C.smooth(C.lin(t, T_TOAST, T_TOAST + 3.75))
    cx, cy = CLINK
    sx, sy = 960.0 + (cx - X6) * z, 1400.0 + (cy - Y6) * z               # the glasses where the push has them
    punch = 0.55 * C.out_cubic(C.lin(t, H_TOAST - 0.12, H_TOAST)) * (1 - C.smooth(C.lin(t, H_TOAST + 0.25, H_TOAST + 1.1)))
    return cx, cy, z + punch, sx, sy


def who6(ctx, t):
    """Bruno and Nana toast, then drink"""
    r = pair(ctx, 'toast', X6, Y6, PH6, t, H_TOAST, 'pop-bruno', 'pop-nana', V6, burst=False, drink='primary')
    if ctx is not None and r['contact'] is not None:
        vfx.glint(ctx, t, H_TOAST - 0.05, *r['contact'], r=PH6 * 0.1)
    return r


CLINK = TG.play(None, 'toast', X6, Y6, tall('pop-bruno', PH6), H_TOAST, H_TOAST, 'pop-bruno', 'pop-nana', V6)['contact']


@shot('a toast', 6, '19:50  the beach')
def beach(ctx, t, t0):
    """at the water's edge as the sun goes down, Bruno and Nana touch glasses on the third beat and drink"""
    sc = place('beach')
    with lens(ctx, cam6(t)):
        scenes.draw(ctx, t, sc, 0.9, lambda c: who6(c, t), crowd=False)


snap(H_TOAST + 0.2, 'toast()', cam6, who6)
CUES += [(H_TOAST, 'ding'), (H_TOAST + 1.25, 'blip', -6)]


# ---------------------------------------------------------------------------------------------- 7 the walk home
T_DUSK = T_TOAST + 6 * BEAT
H_DUSK = T_DUSK + 0.5                        # the first heel strike
X7, Y7, PH7, V7 = 700.0, 925.0, 420.0, 50.0


def cam7(t):
    """a wide of the park at dusk; the lens pans along with them"""
    k = C.lin(t, T_DUSK, T_DUSK + 2.5)
    return X7, Y7, 1.12, 860.0 - 120 * k, 860.0


def who7(ctx, t):
    """Bruno walks her home through the park, in step"""
    return pair(ctx, 'stroll', X7, Y7, PH7, t, H_DUSK, 'pop-bruno', 'pop-nana', V7, burst=False, steps=8, start=True)


@shot('stroll', 4, '21:10  the walk home')
def dusk(ctx, t, t0):
    """Bruno walks her home through the park at dusk, side by side and in step from the first heel strike, as the
    lamp comes on"""
    sc = place('park')
    with lens(ctx, cam7(t)):
        scenes.draw(ctx, t, sc, 0.95, lambda c: who7(c, t), rain=False, crowd=False)


snap(H_DUSK + 1.08, 'stroll()', cam7, who7)
CUES += [(H_DUSK, 'tick', -5), (H_DUSK + 0.54, 'tick', -7), (H_DUSK + 1.08, 'tick', -5), (H_DUSK + 1.62, 'tick', -7)]


# ---------------------------------------------------------------------------------------------- 8 a dance turn
T_DANCE = T_DUSK + 4 * BEAT
H_DANCE = T_DANCE + 6 * BEAT                 # she lands
X8, Y8, PH8, V8 = 1100.0, 960.0, 447.0, 10.0


def cam8(t):
    """the room at night; the lens comes in as she spins"""
    z = 1.42 + 0.2 * C.smooth(C.lin(t, T_DANCE + 1.0, H_DANCE))
    return X8, Y8, z, 1015.0, 880.0


def who8(ctx, t):
    """Sam lifts her hand, she spins once under it and lands"""
    return pair(ctx, 'dance_turn', X8, Y8, PH8, t, H_DANCE, 'pop-sam', 'pop-nana', V8, burst=False)


@shot('a dance turn', 8, '22:30  home')
def living_room(ctx, t, t0):
    """at home that night Sam takes her hand and lifts it; she comes up on one foot, spins once round under it and
    lands on the sixth beat, and the confetti flies"""
    sc = place('living-room')
    with lens(ctx, cam8(t)):
        scenes.draw(ctx, t, sc, 0.85, lambda c: who8(c, t))
        vfx.confetti(ctx, t, H_DANCE, X8, Y8 - PH8 * 1.1, n=70, speed=(400, 1100), spread=2.2, dur=2.6)


snap(H_DANCE + 0.15, 'dance_turn()', cam8, who8)
CUES += [(H_DANCE - 2.35, 'blip', -4), (H_DANCE - 1.2, 'whoosh', -3), (H_DANCE, 'pop'), (H_DANCE + 0.05, 'ding', -4)]


# ---------------------------------------------------------------------------------------------- 9 the album
T_END = T_DANCE + 8 * BEAT
LAND = [T_END + (i + 1) * BEAT / 2 for i in range(len(SNAPS))]    # each photo lands on a half beat
TITLE = T_END + 5 * BEAT


@shot('', 8, '')
def album(ctx, t, t0):
    """the day laid out: the photos come up out of the strip into rows, and the tally grows into the title; the
    last of the confetti still drifts in the dark"""
    look.backdrop(ctx, t, 'night')
    amb.bokeh(ctx, t, n=14, seed=5, col='glow', alpha=0.1, speed=26)
    amb.twinkles(ctx, t, n=26, seed=4, col='glow')


CUES += [(x, 'blip', -5) for x in LAND] + [(TITLE, 'ding')]

DUR = SHOTS[-1][1]
FADES = (0.5, 0.5)      # the fade to black is short: the last words land late
TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {
    T_FIVE: tr.whip(0.4, angle=180),         # they walk off to the left; the lens whips after them to the park
    T_RAIN: tr.veil('mist', 0.9),            # the weather turns
    T_DUSK: tr.iris(0.7, x=C.W / 2, y=C.H * 0.4),   # the sun closes on the day
    T_END: tr.flash(0.4),                    # the last photo
}


# ---------------------------------------------------------------------------------------------- the strip and the album
_PICS = {}


def photo(i):
    """the i-th snap as a picture (a cairo surface PHOTO px): the frame at its moment, cropped"""
    if i not in _PICS:
        t, k, _, (x, y, w, h) = SNAPS[i]
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, *PHOTO)
        c2 = cairo.Context(surf)
        c2.scale(PHOTO[0] / w, PHOTO[1] / h)
        c2.translate(-x, -y)
        log, ct = C.LOG, C.T
        C.LOG = None                         # the photo's own drawing is no part of the frame's checks
        try:
            SHOTS[k][2](c2, t)
        finally:
            C.LOG, C.T = log, ct
        surf.flush()
        _PICS[i] = surf
    return _PICS[i]


def slot(i):
    """the middle of the i-th photo's place in the strip, its height and its tilt"""
    return 695 + i * 100, PIC + BAND / 2, 72.0, ((zlib.crc32(b'tilt%d' % i) % 9) - 4) * 0.012


def tile(i):
    """the middle of the i-th photo's place in the album, its height and its tilt"""
    col, row = i % 4, i // 4
    return C.W / 2 + (col - 1.5) * 400, 440 + row * 340, 230.0, ((zlib.crc32(b'tilt%d' % i) % 9) - 4) * 0.01


def print_(ctx, i, x, y, h, rot, border, a=1.0):
    """the photo i as a print: its middle at (x, y), the picture h tall, a paper border, tilted"""
    w = h * PHOTO[0] / PHOTO[1]
    with C.at(ctx, x, y, rot=rot):
        def body():
            if border > 0.3:
                look.block(ctx, lambda: C.rrect(ctx, -w / 2 - border, -h / 2 - border, w + 2 * border, h + 2 * border,
                                                border * 0.4), 'paper', shadow=False)
            ctx.save()
            ctx.rectangle(-w / 2, -h / 2, w, h)
            ctx.clip()
            ctx.translate(-w / 2, -h / 2)
            ctx.scale(w / PHOTO[0], h / PHOTO[1])
            ctx.set_source_surface(photo(i), 0, 0)
            ctx.get_source().set_filter(cairo.FILTER_GOOD)
            ctx.paint()
            ctx.restore()
        C.group(ctx, body, a)


def _flight(t, i):
    """where photo i is at t: (x, y, h, tilt, border), or None before its moment"""
    ts, _, _, (x, y, w, h) = SNAPS[i]
    if t < ts:
        return None
    sx, sy, sh, sr = slot(i)
    k = C.inout(C.lin(t, ts + 0.18, ts + 0.85))
    lift = C.smooth(C.lin(t, ts, ts + 0.18))
    bx, by, bh = x + w / 2, y + h / 2, h * (1 - 0.06 * lift)
    px, py = bx + (sx - bx) * k, by + (sy - by) * k - math.sin(math.pi * k) * 60
    ph = bh + (sh - bh) * k
    border = (14 * lift) * (1 - k) + 5 * k
    rot = sr * k + 0.05 * math.sin(math.pi * k)
    if t >= LAND[0] - BEAT / 2:                                    # the album: up out of the strip into its rows
        tx, ty, th, tr_ = tile(i)
        q = C.inout(C.lin(t, LAND[i] - 0.45, LAND[i]))
        px, py = sx + (tx - sx) * q, sy + (ty - sy) * q - math.sin(math.pi * q) * 80
        ph = sh + (th - sh) * q
        border, rot = 5 + 9 * q, sr + (tr_ - sr) * q
    return px, py, ph, rot, border


def count(t):
    """how many photos have landed in the strip by t"""
    return sum(1 for ts, *_ in SNAPS if t >= ts + 0.85)


def overlay(ctx, t):
    """above the seams and the camera: the flash of each snap, the strip with the heading, the hour, the photos and
    the tally; at the end the album and the title"""
    for ts, *_ in SNAPS:                                            # the flash as a photo is taken
        u = (t - ts) / 0.3
        if 0 <= u < 1:
            C.src(ctx, C.alpha(S.col('paper'), 0.45 * (1 - u) ** 2))
            ctx.rectangle(0, 0, C.W, PIC)
            ctx.fill()
    away = C.in_cubic(C.lin(t, T_END - 0.1, T_END + 0.4))                 # the strip drops away for the album
    if away < 1:
        with C.at(ctx, 0, away * (BAND + 20)):
            strip(ctx, t)
    for i in range(len(SNAPS)):
        f = _flight(t, i)
        if f is not None:
            print_(ctx, i, *f)
    if t >= LAND[0] - BEAT / 2:
        for i, (_, _, cap, _) in enumerate(SNAPS):
            k = C.enter(t, LAND[i] - 0.05, 0.3)
            if k > 0.01:
                x, y, h, _ = tile(i)
                C.group(ctx, lambda cap=cap, x=x, y=y, h=h: look.label(ctx, cap, x, y + h / 2 + 50, 26, 'paper', 'mono'),
                        min(1.0, k))
        k = C.land(t, TITLE, 0.45)
        if k > 0.01:
            with C.at(ctx, C.W / 2, 175, scale=0.4 + 0.6 * k):
                look.title(ctx, 'TOGETHER x%d' % len(SNAPS), 0, 50, 112, 'accent')


def strip(ctx, t):
    """the strip: the shot's heading and its hour on the left, the photos so far, the tally on the right"""
    C.rect(ctx, 0, PIC, C.W, BAND + 40, S.col('ink'))
    i = max(j for j, h in enumerate(HEADS) if t >= h[0] - 1e-9)
    _, title, hour = HEADS[i]
    if title:
        k = C.out_cubic(C.lin(t, HEADS[i][0], HEADS[i][0] + 0.35)) if i else 1.0
        with C.at(ctx, 0, -(1 - k) * 24):                          # down into place: never below it
            C.group(ctx, lambda: (look.label(ctx, title, 96, PIC + 60, 40, 'paper', 'display', align='l'),
                                  look.label(ctx, hour, 96, PIC + 96, 24, 'soft', 'mono', align='l')), k)
    n = count(t)
    if n:
        pop = C.land(t, SNAPS[n - 1][0] + 0.85, 0.25)
        with C.at(ctx, C.W - 96, PIC + 84, scale=0.85 + 0.15 * pop):
            look.label(ctx, 'together x%d' % n, 0, 0, 32, 'accent', 'mono', align='r')


def post(fr, t):
    return fx.vignette(fr, 0.12)
