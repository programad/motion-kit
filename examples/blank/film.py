"""The smallest film that renders: two shots, eight seconds, no sound. Copy this folder and start here.

    python -m motionkit.render examples/blank/film.py --sheet out/blank-sheet.png
    python -m motionkit.render examples/blank/film.py --out out/blank.mp4
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, faces, amb, expect
from motionkit.camera import Camera

S = style.load('brand.json')        # every colour and font comes from here
DUR = 8.0
CAM = Camera()


def hello(ctx, t):
    """shot 1: frame 1 is already moving (the backdrop drifts, the burst turns), then the title lands"""
    look.backdrop(ctx, t)
    with C.bleed():                                             # a thing that crosses the screen edge on purpose
        C.group(ctx, lambda: look.burst(ctx, C.W / 2, C.H / 2, 0, 1500, 14, 'accent', rot=t * 0.3), 0.35)
    k = C.land(t, 1.0)                                          # 0 -> 1, arriving ON second 1.0
    with C.at(ctx, C.W / 2, 470, scale=0.4 + 0.6 * k):
        look.title(ctx, 'YOUR TITLE', 0, 70, 170, 'primary')
    kk = C.enter(t, 1.6)
    if kk > 0.01:
        with C.at(ctx, C.W / 2, 700, scale=kk):
            look.pill(ctx, 'drawn in code', 0, 0, 40, 'ink', 'paper')

CAM.punch(1.0)                                                  # the camera pushes in as the title lands


def face(ctx, t):
    """shot 2: ambient motion behind a card, a face from the expression menu, text that fits its box by itself"""
    look.backdrop(ctx, t, 'soft')
    amb.pack(ctx, t, 'air', seed=2)                             # the world keeps moving while the card rests
    look.card(ctx, 360, 240, 1200, 600)
    look.block(ctx, lambda: ctx.arc(700, 540, 170, 0, C.TAU), 'accent')
    faces.face(ctx, 700, 540, 170, 'happy' if t < 6 else 'wink', t)
    C.text_lines(ctx, ['Edit brand.json.', 'Then this file.'], 920, 300, 580, 480, 64, S.ink, 'text', 'l')


SHOTS = [(0.0, 4.0, hello), (4.0, DUR, face)]

EXPECT = [                          # what the shots must do, judged by --check (python -m motionkit.expect lists the tags)
    expect.visible('YOUR TITLE', by=0.5, until=3.9),
    expect.before('YOUR TITLE', 'drawn in code', gap=1.0),
    expect.still('card', 4.2, DUR),
    expect.in_frame('Edit brand.json.', 4.0, DUR, margin=0.04),
]

BED = dict(mood='cozy')             # a quiet music bed made in code: every demo has one (docs/RULES.md)
