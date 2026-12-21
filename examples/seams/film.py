"""SEAMS: eleven places from scenes/, joined by ten designed transitions, each centred on a bar line of the music
bed and named on screen. A demo and review film of motionkit/transitions.py.

    python -m motionkit.render examples/seams/film.py --seams out/seams.png     # five frames across every seam
    python -m motionkit.render examples/seams/film.py --sheet out/seams-sheet.png
    python -m motionkit.render examples/seams/film.py --out out/seams.mp4 --max-mb 28

Each seam belongs to its story: the beacon of the server room opens on the night, the screen pushes into the code,
the clock on one wall matches the clock on the next. The names sit in the steady overlay, drawn after the seams.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, scenes, music, figure as F, transitions as tr
from motionkit.camera import Camera
from motionkit.timing import Track

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
DUR = 11 * BAR
FADES = (0.5, 0.9)      # the fade to black is short: the last words land late
BED = dict(mood='bright', bpm=80, seed=4)   # a light, low bed made in code (docs/RULES.md, Music beds)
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
SEAMS = dict(zip(CUTS, [
    tr.brush(angle=0, col='accent'),                       # the standup is wiped away by the next task
    tr.iris(x=_beacon()[0], y=_beacon()[1], ring='accent'),                    # the red beacon opens on the night
    tr.whip(angle=0),                                      # a whip to the screen
    tr.push(x=C.W / 2, y=C.H * 0.6, depth=1.4),            # into the log, out on the phone
    tr.veil('mist'),                                       # the phone blurs into the call
    tr.flash(),                                            # the call drops: a flash
    tr.leak(),                                             # the stage lights leak into the comparison
    tr.wind(angle=180),                                    # a wind wipe back to the desk
    tr.match(_clock(DESK), _clock(STAND)),                 # clock to clock
    tr.paint(),                                            # the server room paints itself in, darkest first
]))
NAMES = dict(zip(CUTS, ['BRUSH', 'IRIS', 'WHIP PAN', 'PUSH THROUGH', 'MIST VEIL', 'FLASH', 'LIGHT LEAK', 'WIND WIPE',
                        'MATCH CUT', 'PAINT IN']))


def overlay(ctx, t):
    """the name of the seam just passed, in a pill at the top left, after the seam and gone before the next"""
    def chip(name, x):
        """the pill centred on x, moved right if its left end would leave the safe area"""
        x = max(x, C.W * 0.05 + C.pill_size(name, 34, 'display')[0] / 2)
        look.pill(ctx, name, x, 110, 34, 'ink', 'paper', 'display')

    for tc, name in NAMES.items():
        a = C.smooth(C.lin(t, tc + 0.2, tc + 0.55)) * (1 - C.smooth(C.lin(t, tc + BAR - 0.75, tc + BAR - 0.4)))
        if a > 0.004:
            C.group(ctx, lambda name=name: chip(name, 260), a)
    a = 1 - C.smooth(C.lin(t, 2.2, 2.6))
    if a > 0.004:
        C.group(ctx, lambda: chip('TRANSITIONS ON THE BAR', 340), a)
