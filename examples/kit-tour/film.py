"""KIT TOUR: one shot for each thing the kit can do to make a picture feel alive. No sound; a review film.

    python -m motionkit.render examples/kit-tour/film.py --sheet out/tour.png
    python -m motionkit.render examples/kit-tour/film.py --out out/tour.mp4

Each shot is also the kit's own regression picture: after a change to motionkit/, its contact sheet must still
look right.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, faces, amb, fx, depth
from motionkit.camera import Camera

S = style.load('brand.json')
CAM = Camera()
CAM.key(0.0, zoom=1.2).key(3.5, zoom=1.0, ease=C.out_cubic)
CAM.key(12.0, x=C.W / 2 - 160).key(17.0, x=C.W / 2 + 160, zoom=1.06)        # a slow pan for the depth shot                    # the hook: the whole picture already moving
SHOTS = []


def shot(dur):
    """add the function as the next shot, `dur` seconds long"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0
        SHOTS.append((t0, t0 + dur, fn))
        return fn
    return put


@shot(4.0)
def ambient(ctx, t):
    """a card rests while the world moves: light shafts, dust, glints, clouds and grass, each on its own clock"""
    look.backdrop(ctx, t, 'secondary', pattern='none')
    amb.rays(ctx, t, C.W * 0.2, -80, 7, 'paper', alpha=0.12)
    amb.clouds(ctx, t, 4, seed=3, col='paper', y=(110, 300))
    amb.specks(ctx, t, 34, seed=2, col='paper')
    amb.twinkles(ctx, t, 12, seed=5, col='accent', box=(0, 0, C.W, 600))
    look.block(ctx, lambda: ctx.rectangle(-100, 860, C.W + 200, 400), 'accent', shadow=False)
    amb.grass(ctx, t, -40, C.W + 40, 868, 90, seed=4, col='secondary')
    look.card(ctx, 610, 330, 700, 300)
    C.text_box(ctx, 'THE WORLD KEEPS MOVING', 640, 360, 640, 240, 70, S.ink, 'display')


@shot(4.0)
def hand_drawn(ctx, t):
    """the same shapes with the hand-drawn line: it wobbles, boils 8 times a second, and the colour slips off it"""
    look.backdrop(ctx, t, 'bg')
    with C.hand(1.8, 8, (4, 3)):
        for i, (col, x) in enumerate((('primary', 520), ('secondary', 960), ('accent', 1400))):
            look.block(ctx, lambda x=x: ctx.arc(x, 470, 150, 0, C.TAU), col)
        faces.face(ctx, 960, 470, 150, 'happy', t)
        look.title(ctx, 'DRAWN BY HAND', C.W / 2, 860, 110, 'primary')


@shot(4.0)
def acting(ctx, t):
    """a blob winds up, leaps, lands soft (squash), and its antenna swings after it (follow-through); a puck whips
    across with motion blur"""
    t0 = SHOTS[2][0]
    lt = t - t0
    look.backdrop(ctx, t, 'soft')
    amb.specks(ctx, t, 20, seed=8, col='paper')
    look.block(ctx, lambda: ctx.rectangle(-100, 820, C.W + 200, 400), 'accent', shadow=False)

    def pos(u):
        k = C.anticipate(u, 0.4, 1.2, back=0.08)
        x = C.mix(560, 1360, C.clamp(k, -1, 2))
        hop = math.sin(math.pi * C.clamp(k)) * 260 if 0 < k < 1 else 0.0
        return x, 820 - hop
    x, y = pos(lt)
    land = 0.4 + 1.2 * 0.62
    crouch = max(0.0, -C.anticipate(lt, 0.4, 1.2, back=0.08)) * 2.2
    sx, sy = C.squash(lt, [land], 0.24)
    sx, sy = sx * (1 + crouch * 0.6), sy * (1 - crouch * 0.6)
    lean = C.follow(lambda u: pos(u)[0], lt) - x
    with C.at(ctx, x, y, sx=sx, sy=sy):
        ant = -lean * 0.004
        ctx.save(); ctx.translate(0, -230); ctx.rotate(ant)
        look.ink(ctx, lambda: (ctx.move_to(0, 0), ctx.line_to(0, -90)), lw=7)
        look.block(ctx, lambda: ctx.arc(0, -100, 20, 0, C.TAU), 'accent')
        ctx.restore()
        look.block(ctx, lambda: (ctx.save(), ctx.translate(0, -115), ctx.scale(1.0, 1.0), ctx.arc(0, 0, 120, 0, C.TAU), ctx.restore()), 'primary')
        faces.face(ctx, 0, -125, 95, 'joy' if lt > land else 'thinking', t)

    def puck(u):
        k = C.smooth(C.lin(u - t0, 2.6, 3.1))
        px = C.mix(-200, C.W + 200, k)
        with C.at(ctx, px, 330):
            look.block(ctx, lambda: ctx.arc(0, 0, 50, 0, C.TAU), 'secondary')
    C.motion_blur(ctx, puck, t)
    C.text_box(ctx, 'WIND-UP · SQUASH · FOLLOW-THROUGH · BLUR', 160, 900, 1600, 120, 46, S.ink, 'display')


@shot(5.0)
def layers(ctx, t):
    """four depth layers under a slow camera move: far hills hazed and blurred, a mid skyline, the crisp subject,
    near leaves that cross the frame edge, darker and out of focus"""
    depth.sky(ctx, 'soft', 'bg', pool=(960, 520))
    with depth.layer(ctx, 0.2):
        depth.blurred(ctx, 3, lambda c: depth.hills(c, 600, 80, depth.haze('secondary', 'bg', 0.6), seed=1), box=(0, 380, C.W, 700))
    with depth.layer(ctx, 0.5):
        depth.skyline(ctx, 840, depth.haze('primary', 'bg', 0.55), seed=3, h=(60, 190), windows='accent', t=t)
        depth.hills(ctx, 900, 40, depth.haze('secondary', 'bg', 0.3), seed=2)
    amb.specks(ctx, t, 18, seed=6, col='paper')
    look.block(ctx, lambda: ctx.arc(960, 690, 150, 0, C.TAU), 'accent')
    faces.face(ctx, 960, 690, 150, 'happy', t)
    with depth.layer(ctx, 1.4):
        depth.blurred(ctx, 10, lambda c: depth.framers(c, t, 'secondary', darker=0.35))


DUR = SHOTS[-1][1]


def post(fr, t):
    """paper tooth on the hand-drawn shot only"""
    if SHOTS[1][0] <= t < SHOTS[1][1]:
        fr = fx.paper(fr, 0.14)
    return fr
