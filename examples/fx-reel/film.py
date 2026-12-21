"""FX REEL: the momentary frame effects of motionkit/fx.py (zoom blur, shockwave, bulge, ripple, mosaic, focus pull,
tilt shift, streaks, light leak, letterbox, spot, grade, negative), one per place, each eased in and out and named.

    python -m motionkit.render examples/fx-reel/film.py --check
    python -m motionkit.render examples/fx-reel/film.py --out out/fx-reel.mp4 --max-mb 10

All of them live in the film's post(): the shots are drawn as always, and the finished frame is bent, blurred or
graded for a moment. k = 0 is the plain picture, so every effect is eased from and back to nothing.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, scenes, music, fx, ease as E, figure as F, transitions as tr
from motionkit.camera import Camera
from motionkit.timing import Track

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
DUR = 11 * BAR
FADES = (0.5, 1.1)      # the fade to black is short: the last words land late
BED = dict(mood='bright', bpm=80, seed=13)   # a light, low bed made in code (docs/RULES.md, Music beds)
TRACK = Track(**{k: v for k, v in music.grid(DUR, 'bright', 80).items()})
CAM = Camera()
SHOTS = []

STAND = scenes.load('standup-circle')
SERVERS = scenes.load('server-room')
DESK = scenes.load('late-night-desk')
TERM = scenes.load('terminal')
PHONE = scenes.load('phone-screen')
CALL = scenes.load('call-grid')
STAGE = scenes.load('pitch-stage')
SPLIT = scenes.load('split-screen')
CAST = ('pop-bruno', 'pop-iris', 'pop-sam', 'pop-nana', 'pop', 'pop-kenji')


def standing(ctx, t, who, x, y, h, seed, pose='stand', expr='neutral', yaw=90):
    """one person standing on (x, y), h px tall for the cast's tallest: the cast keeps its ratios"""
    F.person(ctx, x, y, h * F.height_of(who) / F.height_of('pop-sam'), who, pose, yaw=yaw, expr=expr, t=t, seed=seed)


def shot(scene, framing='wide', to=None):
    """add the function as the next shot, one bar long, framed `framing` and easing to `to` by its end"""
    def put(fn):
        t0 = TRACK.bar_near(len(SHOTS) * BAR)
        t1 = TRACK.bar_near((len(SHOTS) + 1) * BAR) if len(SHOTS) < 10 else DUR
        SHOTS.append((t0, t1, fn))
        fn.t0 = t0
        scenes.frame(CAM, t0, scene, framing)
        if to:
            CAM.key(t1 - 0.05, *scene.framings()[to])
        return fn
    return put


@shot(STAND, 'medium', 'wide')
def standup(ctx, t):
    """the standup: five people on the arc, the board filling up (the hook: the camera already pulling back)"""
    lt = t - standup.t0
    A = STAND.layout()
    dial = C.smooth(C.lin(lt, 0.0, 3.0))
    STAND.back(ctx, t, dial)
    for i in (1, 3, 2, 0, 4):
        x, y = A[f'spot{i + 1}']
        standing(ctx, t, CAST[i], x, y, A['person_h'] * A['depth'][i], i, expr='neutral' if lt < 1.5 else 'worried')
    STAND.front(ctx, t, dial)


@shot(SERVERS, 'wide', 'medium')
def outage(ctx, t):
    """the server room as the lights go red; its beacon will open on the next place"""
    lt = t - outage.t0
    A = SERVERS.layout()
    dial = C.smooth(C.lin(lt, 0.2, 2.4))
    SERVERS.back(ctx, t, dial)
    x, y = A['aisle']
    standing(ctx, t, 'pop-sam', x, y, A['person_h'], 7, expr='surprised' if dial > 0.5 else 'neutral')
    SERVERS.front(ctx, t, dial)


@shot(DESK, 'wide')
def night(ctx, t):
    """the late-night desk, the hours passing"""
    lt = t - night.t0
    A = DESK.layout()
    dial = C.smooth(C.lin(lt, 0.0, 3.0))
    DESK.back(ctx, t, dial)
    sx, sy = A['seat']
    h = A['person_h'] * 2.1
    standing(ctx, t, 'pop-iris', sx, sy + h * 0.47, h, 3, yaw=60, expr='deadpan' if dial > 0.7 else 'neutral')
    DESK.front(ctx, t, dial)


@shot(TERM, 'wide', 'close')
def code(ctx, t):
    """the editor and the log: red lines take over"""
    lt = t - code.t0
    TERM.back(ctx, t, C.smooth(C.lin(lt, 0.0, 2.8)))
    TERM.front(ctx, t)


@shot(PHONE, 'wide', 'close')
def buzz(ctx, t):
    """the phone: notifications pile up"""
    lt = t - buzz.t0
    PHONE.back(ctx, t, C.smooth(C.lin(lt, 0.0, 2.8)))
    PHONE.front(ctx, t)


@shot(CALL, 'wide')
def call(ctx, t):
    """the call: cameras go off one by one"""
    lt = t - call.t0
    A = CALL.layout()
    dial = C.smooth(C.lin(lt, 0.2, 2.9))
    CALL.back(ctx, t, dial)
    for i in range(6):
        if CALL.camera_on(i, dial):
            fx, fy = A[f'face{i}']
            h = A['person_h'] * 2.4
            with CALL.clip_tile(ctx, i):
                standing(ctx, t, CAST[i % 6], fx, fy + h * 0.55, h, 20 + i, expr='happy' if i == 0 else 'neutral')
    CALL.front(ctx, t, dial, speaker=0)


@shot(STAGE, 'wide', 'medium')
def demo(ctx, t):
    """demo day: the speaker on the stage, the chart on the screen"""
    lt = t - demo.t0
    A = STAGE.layout()
    dial = C.smooth(C.lin(lt, 0.0, 2.8))
    STAGE.back(ctx, t, dial)
    x, y = A['speaker']
    standing(ctx, t, 'pop-kenji', x, y, A['person_h'], 12, expr='happy' if dial < 0.6 else 'nervous')
    STAGE.front(ctx, t, dial)


@shot(SPLIT, 'wide')
def versus(ctx, t):
    """expectation and reality, side by side"""
    lt = t - versus.t0
    dial = 0.5 + 0.2 * C.smooth(C.lin(lt, 0.3, 2.6))        # reality takes over more of the screen
    SPLIT.back(ctx, t, dial)
    A = SPLIT.layout(dial)
    for side, who, expr, seed in ((SPLIT.clip_left, 'pop-nana', 'happy', 31), (SPLIT.clip_right, 'pop-bruno', 'worried', 32)):
        box = A['left'] if side is SPLIT.clip_left else A['right']
        with side(ctx, dial):
            standing(ctx, t, who, box[0] + box[2] * (0.42 if who == 'pop-nana' else 0.5), C.H * 1.3, C.H * 0.98, seed, expr=expr)   # cut at the thighs: no floor here
    SPLIT.front(ctx, t, dial)


@shot(DESK, 'wide')
def clock_a(ctx, t):
    """the desk again, at three in the morning: its clock will match the clock on the next wall"""
    A = DESK.layout()
    DESK.back(ctx, t, 1.0)
    sx, sy = A['seat']
    h = A['person_h'] * 2.1
    standing(ctx, t, 'pop-iris', sx, sy + h * 0.47, h, 3, yaw=60, expr='sleepy')
    DESK.front(ctx, t, 1.0)


@shot(STAND, 'wide', 'medium')
def morning(ctx, t):
    """the standup the morning after: the same people, the board full"""
    A = STAND.layout()
    STAND.back(ctx, t, 1.0)
    for i in (1, 3, 2, 0, 4):
        x, y = A[f'spot{i + 1}']
        standing(ctx, t, CAST[i], x, y, A['person_h'] * A['depth'][i], i, expr='sleepy' if i % 2 else 'deadpan')
    STAND.front(ctx, t, 1.0)


@shot(SERVERS, 'wide', 'medium')
def fixed(ctx, t):
    """the server room, green again: the end"""
    lt = t - fixed.t0
    A = SERVERS.layout()
    SERVERS.back(ctx, t, 1 - C.smooth(C.lin(lt, 0.0, 2.0)))
    x, y = A['aisle']
    standing(ctx, t, 'pop-sam', x, y, A['person_h'], 7, expr='happy')
    SERVERS.front(ctx, t, 0.0)


def _beacon():
    """where the server room's beacon is on the screen at the end of its shot (the camera's medium framing)"""
    z, x, y = SERVERS.framings()['medium']
    bx, by = SERVERS.layout()['beacon']
    return C.W / 2 + (bx - x) * z, C.H / 2 + (by - y) * z


def _clock(scene, framing='wide'):
    z, x, y = scene.framings()[framing]
    cx, cy = scene.layout()['clock']
    return C.W / 2 + (cx - x) * z, C.H / 2 + (cy - y) * z


CUTS = [s[0] for s in SHOTS[1:]]
T0 = [s[0] for s in SHOTS]
SEAMS = {CUTS[2]: tr.slide(), CUTS[5]: tr.panels(), CUTS[8]: tr.clock(x=_clock(DESK)[0], y=_clock(DESK)[1])}


def pulse(lt, hit, up=0.25, down=0.6):
    """0 -> 1 arriving on `hit`, then back to 0: the shape of an effect on a beat"""
    return E.in_cubic(C.lin(lt, hit - up, hit)) * (1 - E.out_cubic(C.lin(lt, hit, hit + down)))


def hold(lt, a=0.4, b=1.1, c=2.1, d=2.8):
    """0 -> 1 between a and b, held, back to 0 between c and d: the shape of an effect that sets a mood"""
    return C.smooth(C.lin(lt, a, b)) * (1 - C.smooth(C.lin(lt, c, d)))


def _aisle():
    z, x, y = SERVERS.framings()['wide']
    ax, ay = SERVERS.layout()['aisle']
    return (C.W / 2 + (ax - x) * z) / C.W, (C.H / 2 + (ay - 260 - y) * z) / C.H


def _speaker():
    z, x, y = STAGE.framings()['wide']
    sx, sy = STAGE.layout()['speaker']
    return (C.W / 2 + (sx - x) * z) / C.W, (C.H / 2 + (sy - 200 - y) * z) / C.H


# one entry per shot: [(name, from, to)] in the shot's own seconds, and what post() does to the frame
FX = [
    ([('fx.leak', 0.0, 3.0)], lambda fr, t, lt: fx.leak(fr, t, 0.85 * (1 - C.smooth(C.lin(lt, 2.0, 2.9))))),
    ([('fx.shockwave', 0.0, 3.0)], lambda fr, t, lt: fx.shockwave(fr, E.out_cubic(C.lin(lt, 0.75, 2.0)), *_aisle())),
    ([('fx.grade', 0.0, 3.0)], lambda fr, t, lt: fx.grade(fr, hold(lt), saturation=0.0, contrast=1.15, warmth=-0.5, lift=0.04)),
    ([('fx.mosaic', 0.0, 3.0)], lambda fr, t, lt: fx.mosaic(fr, hold(lt, 0.5, 1.2, 1.8, 2.6), 56)),
    ([('fx.bulge', 0.0, 3.0)], lambda fr, t, lt: fx.bulge(fr, 0.5 * pulse(lt, 0.75, 0.25, 0.9) + 0.5 * pulse(lt, 2.25, 0.25, 0.6), 0.5, 0.5, 0.42)),
    ([('fx.ripple', 0.0, 3.0)], lambda fr, t, lt: fx.ripple(fr, t, hold(lt))),
    ([('fx.spot', 0.0, 3.0)], lambda fr, t, lt: fx.spot(fr, hold(lt, 0.3, 0.9, 2.2, 2.8), *_speaker(), radius=0.16)),
    ([('fx.zoom_blur', 0.0, 1.5), ('fx.chroma', 1.5, 3.0)],
     lambda fr, t, lt: fx.chroma(fx.zoom_blur(fr, pulse(lt, 0.75)), pulse(lt, 2.25, 0.2, 0.7), amount=0.02)),
    ([('fx.tilt_shift', 0.0, 3.0)], lambda fr, t, lt: fx.tilt_shift(fr, 0.5, 0.16, 16 * hold(lt))),
    ([('fx.blur', 0.0, 1.5), ('fx.letterbox', 1.5, 3.0)],
     lambda fr, t, lt: fx.letterbox(fx.blur(fr, 18 * pulse(lt, 0.6, 0.45, 0.7)), hold(lt, 1.4, 1.9, 9.0, 10.0))),       # the bars stay to the cut
    ([('fx.streak', 0.0, 1.9), ('fx.negative', 1.9, 3.0)],
     lambda fr, t, lt: fx.negative(fx.streak(fr, 0.6, 0.9 * hold(lt, 0.2, 0.8, 1.4, 1.9)), pulse(lt, 2.25, 0.25, 0.3))),
]


def _shot(t):
    return max(i for i, a in enumerate(T0) if a <= t + 1e-9)


def overlay(ctx, t):
    """the name of the effect in play, in a pill at the foot (it goes through post() like the rest of the frame)"""
    i = _shot(t)
    lt = t - T0[i]
    for name, a, b in FX[i][0]:
        al = C.smooth(C.lin(lt, a + 0.05, a + 0.35)) * (1 - C.smooth(C.lin(lt, b - 0.4, b - 0.1)))
        if al > 0.004:
            C.group(ctx, lambda name=name: look.pill(ctx, name, 300, 890, 30, 'ink', 'paper', 'mono'), al)


def post(fr, t):
    i = _shot(t)
    return FX[i][1](fr, t, t - T0[i])


FORENSICS = [(32.0, 32.6, 'fx.negative passes through grey on its way to the negative and back: one meant beat')]
