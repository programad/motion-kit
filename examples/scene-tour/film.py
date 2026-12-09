"""SCENE TOUR: five places from scenes/, each with people on its anchors, its dial eased up, and a framing cut.
No sound; a review film and the shortest worked example of the scene library.

    python -m motionkit.render examples/scene-tour/film.py --sheet out/scene-tour.png
    MK_SIZE=1080x1920 python -m motionkit.render examples/scene-tour/film.py --sheet out/scene-tour-v.png
    python -m motionkit.render examples/scene-tour/film.py --out out/scene-tour.mp4

Every place, anchor and framing comes from the scene; the film only places its cast and eases each dial.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, scenes, figure as F
from motionkit.camera import Camera

S = style.load('brand.json')
CAM = Camera()
STAND = scenes.load('standup-circle')
SERVERS = scenes.load('server-room')
DESK = scenes.load('late-night-desk')
PHONE = scenes.load('phone-screen')
CALL = scenes.load('call-grid')
CAST = ('pop-bruno', 'pop-iris', 'pop-sam', 'pop-nana', 'pop')
SHOTS = []


def shot(dur):
    """add the function as the next shot, `dur` seconds long"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0
        SHOTS.append((t0, t0 + dur, fn))
        fn.t0 = t0
        return fn
    return put


def standing(ctx, t, who, x, y, h, seed, pose='stand', expr='neutral', yaw=90):
    """one person standing on (x, y), h px tall: the cast's heights keep their ratios"""
    F.person(ctx, x, y, h * F.height_of(who) / F.height_of('pop-sam'), who, pose, yaw=yaw, expr=expr, t=t, seed=seed)


@shot(4.0)
def standup(ctx, t):
    """the standup: five people on the arc, the board's notes sliding to the last column"""
    lt = t - standup.t0
    A = STAND.layout()
    dial = C.smooth(C.lin(lt, 0.3, 3.8))
    STAND.back(ctx, t, dial)
    for i in (1, 3, 2, 0, 4):                                  # far ones first
        x, y = A[f'spot{i + 1}']
        standing(ctx, t, CAST[i], x, y, A['person_h'] * A['depth'][i], i,
                 pose='shrug' if i == 2 and lt > 2.2 else 'stand', expr='worried' if dial > 0.6 else 'neutral')
    STAND.front(ctx, t, dial)

z, x, y = STAND.framings()['medium']
CAM.key(0.0, 1.12, C.W / 2, C.H / 2).key(3.8, z, x, y)          # frame 1 is already moving: a slow push in


@shot(4.0)
def outage(ctx, t):
    """the server room: one engineer in the aisle as the lights go red"""
    lt = t - outage.t0
    A = SERVERS.layout()
    dial = C.smooth(C.lin(lt, 0.5, 2.5))
    SERVERS.back(ctx, t, dial)
    x, y = A['aisle']
    standing(ctx, t, 'pop-sam', x, y, A['person_h'], 7, expr='surprised' if dial > 0.5 else 'neutral')
    SERVERS.front(ctx, t, dial)

scenes.frame(CAM, outage.t0, SERVERS, 'wide')
CAM.key(outage.t0 + 3.9, *SERVERS.framings()['medium'])


@shot(4.0)
def night(ctx, t):
    """the late-night desk: the hours pass behind one developer, then the screen in close-up"""
    lt = t - night.t0
    A = DESK.layout()
    dial = C.smooth(C.lin(lt, 0.0, 2.6))
    DESK.back(ctx, t, dial)
    sx, sy = A['seat']
    h = A['person_h'] * 2.1                                    # a whole person; the desk hides the legs
    standing(ctx, t, 'pop-iris', sx, sy + h * 0.47, h, 3, yaw=60, expr='deadpan' if dial > 0.7 else 'neutral')
    DESK.front(ctx, t, dial)

scenes.frame(CAM, night.t0, DESK, 'wide')
scenes.frame(CAM, night.t0 + 2.8, DESK, 'insert')


@shot(4.0)
def prompt(ctx, t):
    """the phone: notifications pile up, then a prompt rises and the film writes its words"""
    lt = t - prompt.t0
    A = PHONE.layout()
    k = C.lin(lt, 1.6, 2.4)
    PHONE.back(ctx, t, C.smooth(C.lin(lt, 0.0, 1.4)) * 0.5, dialog=k)
    if k > 0.6:                                                # the words arrive once the card has landed
        a = C.lin(lt, 2.1, 2.5)
        dx, dy, dw, dh = A['dialog']
        C.group(ctx, lambda: C.text_box(ctx, 'Allow always?', dx, dy + dh * 0.28, dw, dh * 0.2, 60, S.ink, 'display'), a)
        for name, word in (('yes', 'Yes'), ('no', 'No')):
            C.group(ctx, lambda name=name, word=word: C.text_box(ctx, word, *A[name], 40, S.col(S.on('primary' if name == 'yes' else 'soft'))), a)
    PHONE.front(ctx, t)

scenes.frame(CAM, prompt.t0, PHONE, 'wide')
CAM.key(prompt.t0 + 3.9, *PHONE.framings()['close'])


@shot(4.0)
def call(ctx, t):
    """the call: six people, then cameras go off one by one while one person keeps talking"""
    lt = t - call.t0
    A = CALL.layout()
    dial = C.smooth(C.lin(lt, 0.4, 3.6))
    CALL.back(ctx, t, dial)
    for i in range(6):
        if CALL.camera_on(i, dial):
            fx, fy = A[f'face{i}']
            h = A['person_h'] * 2.4
            with CALL.clip_tile(ctx, i):
                standing(ctx, t, CAST[i % 5], fx, fy + h * 0.55, h, 20 + i, expr='happy' if i == 0 else 'neutral')
    CALL.front(ctx, t, dial, speaker=0)

scenes.frame(CAM, call.t0, CALL, 'wide')
DUR = SHOTS[-1][1]

BED = dict(mood='warm')             # a quiet music bed made in code: every demo has one (docs/RULES.md)
