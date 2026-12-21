"""CAMERA REEL: one world in depth, seven camera moves, each named. A demo and review film of motionkit/camera.py.

    python -m motionkit.render examples/camera-reel/film.py --check
    python -m motionkit.render examples/camera-reel/film.py --sheet out/camera-sheet.png
    python -m motionkit.render examples/camera-reel/film.py --out out/camera-reel.mp4 --max-mb 10

The place is drawn once, in layers (sky, far hills, a town, the ground, leaves near the lens), wider than the
screen, so every move has room. Each shot is two bars of the music bed and changes only the camera.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, depth, music, vfx, ease as E, figure as F
from motionkit.camera import Camera
from motionkit import transitions as tr
from motionkit.timing import Track

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
LEN = 2 * BAR
BED = dict(mood='cozy', bpm=80, seed=6)     # a light, low bed made in code (docs/RULES.md, Music beds)
CAM = Camera()
SHOTS = []
NAMES = []
GY = 860                                    # the ground line
WIDE = 2600                                 # the world goes this far past each side of the screen
HERO = (960, GY)
ROUTE = E.Path([(-200, 420), (300, 300), (760, 520), (1250, 330), (1700, 480), (2200, 300)])


def plane_at(lt):
    """where the paper plane is, in its shot's seconds: (x, y, angle)"""
    return ROUTE.at(E.inout_sine(C.lin(lt, 0.2, 5.6)) * 0.86 + 0.07)


def world(ctx, t, plane=None, expr='neutral', pose='stand'):
    """the place: sky, far hills, a town, the ground with one person, leaves near the lens"""
    depth.sky(ctx, 'soft', 'bg', pool=(960, 520))
    with depth.layer(ctx, 0.2):
        amb.clouds(ctx, t, 5, seed=3, col='paper', y=(90, 330))
        depth.hills(ctx, 640, 90, depth.haze('secondary', 'bg', 0.62), seed=1, width=C.W + 2 * WIDE)
    with depth.layer(ctx, 0.5):
        depth.skyline(ctx, 800, depth.haze('primary', 'bg', 0.5), seed=3, h=(70, 220), windows='accent', t=t, width=C.W + 2 * WIDE)
        depth.hills(ctx, 850, 36, depth.haze('secondary', 'bg', 0.3), seed=2, width=C.W + 2 * WIDE)
    with C.bleed():
        C.rect(ctx, -WIDE, GY - 6, C.W + 2 * WIDE, 900, S.secondary)
        C.rect(ctx, -WIDE, GY + 70, C.W + 2 * WIDE, 900, C.mixc(S.secondary, S.ink, 0.12))
    amb.grass(ctx, t, -400, C.W + 400, GY, 70, seed=4, col='secondary', h=(24, 60))
    C.soft_shadow(ctx, HERO[0], GY + 4, 120, 20, 0.22)
    F.person(ctx, HERO[0], GY, 360, 'pop-iris', pose, expr=expr, t=t, seed=2)
    if plane is not None:
        px, py, ang = plane
        with C.bleed():
            vfx.ribbon(ctx, lambda u: plane_at(u - (t - plane_lt[0]))[:2], t, 'paper', w=18, length=0.5)
            with C.at(ctx, px, py, rot=ang):
                C.poly(ctx, [(46, 0), (-34, -26), (-18, 0), (-34, 26)]); C.fill(ctx, S.paper)
                C.poly(ctx, [(46, 0), (-18, 0), (-34, 26)]); C.fill(ctx, C.mixc(S.paper, S.ink, 0.14))
    with depth.layer(ctx, 1.4):
        depth.blurred(ctx, 9, lambda c: depth.framers(c, t, 'secondary', darker=0.35))
    amb.specks(ctx, t, 26, seed=6, col='paper')


plane_lt = [0.0]


def shot(name):
    """add the function as the next shot, two bars long; its camera move is set up by the function's `cam(t0)`"""
    def put(fn):
        t0 = len(SHOTS) * LEN
        NAMES.append((t0, name))

        def run(ctx, t, fn=fn, t0=t0):
            fn(ctx, t, t - t0)
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + LEN, run))
        fn.t0 = t0
        return fn
    return put


@shot('CAM.key')
def pull_back(ctx, t, lt):
    """keys: the shot starts close on the person and eases back to the whole place"""
    world(ctx, t, expr='happy', pose='wave')

CAM.key(0.0, zoom=1.7, x=960, y=640).key(4.6, zoom=1.0, ease=E.out_cubic)


@shot('CAM.roll')
def dutch(ctx, t, lt):
    """a roll: the horizon tips slowly, and the view tightens just enough to hide the corners"""
    world(ctx, t, expr='worried')

CAM.cut(dutch.t0, zoom=1.15, x=960, y=600).key(dutch.t0 + 5.5, zoom=1.3, x=960, y=620)
CAM.roll(dutch.t0, 0.0).roll(dutch.t0 + 4.5, 0.07, E.inout_sine).roll(dutch.t0 + LEN - 1e-3, 0.07).roll(dutch.t0 + LEN, 0.0)


@shot('CAM.handheld')
def shoulder(ctx, t, lt):
    """handheld: the frame breathes like a camera on a shoulder"""
    world(ctx, t, expr='neutral')

CAM.cut(shoulder.t0, zoom=1.35, x=960, y=600)
CAM.handheld(shoulder.t0, shoulder.t0 + LEN, 2.2, 1.3)


@shot('CAM.follow')
def chase(ctx, t, lt):
    """follow: the view chases a paper plane on a soft spring"""
    plane_lt[0] = lt
    world(ctx, t, plane=plane_at(lt), expr='surprised', pose='point')

CAM.cut(chase.t0, zoom=1.45, x=420, y=420)
CAM.follow(lambda t: (C.clamp(plane_at(t - chase.t0)[0], 300, 1620), C.clamp(plane_at(t - chase.t0)[1] + 60, 380, 560)), chase.t0, chase.t0 + LEN, blend=0.01)


@shot('CAM.crash')
def crash(ctx, t, lt):
    """a crash zoom that lands on the beat, with a punch of shake after it"""
    world(ctx, t, expr=F.expr_at([(0, 'neutral'), (2.1, 'surprised')], lt))
    vfx.focus_lines(ctx, t, 960, 560, 40, 'paper', inner=C.mix(1400, 330, E.out_cubic(C.lin(lt, 2.0, 2.4))), a=0.5 * C.smooth(C.lin(lt, 2.0, 2.3)) * (1 - C.smooth(C.lin(lt, 3.6, 4.4))))

CAM.cut(crash.t0, zoom=1.0)
CAM.crash(crash.t0 + 2.25, zoom=2.1, x=960, y=560)
CAM.shake(crash.t0 + 2.25, 0.8)
CAM.key(crash.t0 + 3.6, zoom=2.1, x=960, y=560).key(crash.t0 + 5.6, zoom=1.9, x=960, y=560)


@shot('CAM.vertigo')
def dizzy(ctx, t, lt):
    """the dolly zoom: the town and the hills swell behind a person who stays the same size"""
    world(ctx, t, expr='nervous')

CAM.cut(dizzy.t0, zoom=1.2, x=960, y=600)
CAM.vertigo(dizzy.t0 + 0.8, dizzy.t0 + 4.8, 0.9, E.inout_sine)


@shot('CAM.orbit')
def alive(ctx, t, lt):
    """an orbit: a hold that keeps drifting on a slow circle"""
    world(ctx, t, expr='happy', pose='wave')

CAM.cut(alive.t0, zoom=1.25, x=960, y=600)
CAM.orbit(alive.t0 - 0.9, alive.t0 + LEN + 0.9, 110, 0.16)

DUR = len(SHOTS) * LEN
TRACK = Track(**music.grid(DUR, 'cozy', 80))


# a whip pan to the left finds the paper plane the next shot follows (a film over 20 s has a designed seam)
SEAMS = {chase.t0: tr.whip(angle=180)}


def overlay(ctx, t):
    """the name of the move, in a pill at the top left"""
    for t0, name in NAMES:
        a = C.smooth(C.lin(t, t0 + 0.15, t0 + 0.5)) * (1 - C.smooth(C.lin(t, t0 + LEN - 0.5, t0 + LEN - 0.15)))
        if a > 0.004:
            C.group(ctx, lambda name=name: look.pill(ctx, name, 250, 110, 34, 'ink', 'paper', 'mono'), a)
