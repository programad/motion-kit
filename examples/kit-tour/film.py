"""KIT TOUR: one shot for each thing the kit can do to make a picture feel alive. No sound; a review film.

    python -m motionkit.render examples/kit-tour/film.py --sheet out/tour.png
    python -m motionkit.render examples/kit-tour/film.py --out out/tour.mp4

Each shot is also the kit's own regression picture: after a change to motionkit/, its contact sheet must still
look right.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, faces, amb, fx
from motionkit.camera import Camera

S = style.load('brand.json')
CAM = Camera()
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


DUR = SHOTS[-1][1]


def post(fr, t):
    """paper tooth on the hand-drawn shot only"""
    if t >= SHOTS[1][0]:
        fr = fx.paper(fr, 0.14)
    return fr
