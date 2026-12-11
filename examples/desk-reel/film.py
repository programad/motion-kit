"""Desk reel: a person at a desk from every side, in ONE camera (motionkit.workdesk). The camera orbits, the screen
stays the person's screen, the mug is held by its handle with the fingers round it, the laptop and the phone face
their user. It is also the kit's test bench for desk shots: `python -m motionkit.sense` must pass on it.

    python -m motionkit.live examples/desk-reel/film.py
    python -m motionkit.sense examples/desk-reel/film.py
    python -m motionkit.render examples/desk-reel/film.py --sheet out/desk-reel.png
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, workdesk as WD
from motionkit.scenes import tone

S = style.load('brand.json')
DUR = 15.0
GY = C.H * 0.93          # the person's ground point
PH = C.H * 0.78          # standing height


def room(ctx, t, horizon=0.62):
    with C.bleed():
        C.rect(ctx, -60, -60, C.W + 120, C.H + 120, tone('wall'))
        C.rect(ctx, -60, C.H * horizon, C.W + 120, C.H, tone('floor'))
        C.rect(ctx, -60, C.H * horizon - 10, C.W + 120, 10, C.mixc(S.paper, S.muted, 0.3))


def drift(view, t, t0, span=10.0):
    """a slow camera move round the desk during a shot (yaw, pitch): the picture is never frozen"""
    y, p = WD.VIEWS[view]
    u = C.smooth(C.clamp((t - t0) / 3.0))
    return y - span / 2 + span * u, p


def code(t):
    """the film's picture on any screen: lines of code that type themselves"""
    def fn(c, w, h):
        C.rect(c, 0, 0, w, h * 0.1, S.col('primary'))
        n = int(2 + (t * 3) % 9)
        for i in range(n):
            ww = w * (0.25 + 0.5 * ((i * 37) % 7) / 7)
            C.rect(c, w * 0.06 + (i % 3) * w * 0.04, h * (0.18 + i * 0.085), ww, h * 0.045, C.alpha(S.paper, 0.8), h * 0.015)
        C.rect(c, w * 0.06, h * (0.18 + n * 0.085), w * 0.02, h * 0.05, tone('glow'))
    return fn


def orbit(ctx, t):
    """shot 1: the camera turns round the desk from the front to the side; everything turns together"""
    room(ctx, t)
    u = 1 - (1 - C.clamp(t / 3.0)) ** 2       # frame 1 is already moving (the hook), it settles at the end
    WD.draw(ctx, C.W * 0.44, GY, PH, build='pop-sam', yaw=70 - 50 * u, pitch=15 - 3 * u, screen=code(t), t=t,
            items=('mug', 'phone'))


def over_shoulder(ctx, t):
    """shot 2: over the shoulder: the screen faces the person, so here we read it"""
    room(ctx, t, 0.58)
    yw, pt = drift('over-shoulder', t, 3.0)
    WD.draw(ctx, C.W * 0.5, GY, PH, build='pop-iris', yaw=yw, pitch=pt, screen=code(t), t=t, items=('mug',))


def coffee(ctx, t):
    """shot 3: a sip break, the mug held by its handle in a three-quarter view"""
    room(ctx, t)
    yw, pt = drift('three-quarter', t, 6.0, -12.0)
    WD.draw(ctx, C.W * 0.44, GY, PH, build='pop-sam', yaw=yw, pitch=pt, screen=code(t), t=t,
            holding=('mug', 'handle'), items=('mug', 'phone'), expr='enjoy')


def face_and_screen(ctx, t):
    """shot 4: the face and the screen in one shot (the screen cheated 35 degrees toward us)"""
    room(ctx, t)
    yw, pt = drift('face-and-screen', t, 9.0, 6.0)
    WD.draw(ctx, C.W * 0.46, GY, PH, build='pop-iris', yaw=yw, pitch=pt, cheat=-35, screen=code(t), t=t, items=('mug',))


def phone(ctx, t):
    """shot 5: a phone in the hand, its screen toward the eyes, seen from behind and to the side"""
    room(ctx, t)
    yw, pt = drift('three-quarter-back', t, 12.0, -10.0)
    WD.draw(ctx, C.W * 0.5, GY, PH, build='pop-sam', yaw=yw, pitch=pt, device='laptop', screen=code(t),
            t=t, holding=('phone', None), items=('mug',))


SHOTS = [(0.0, 3.0, orbit), (3.0, 6.0, over_shoulder), (6.0, 9.0, coffee), (9.0, 12.0, face_and_screen), (12.0, DUR, phone)]
FADES = (0.5, 1.0)
BED = dict(mood='cozy')
