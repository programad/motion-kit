"""EMOTION REEL: every expression of the figure kit, named on screen, acted by pairs from the cast. No sound; a
demo and review film.

    python -m motionkit.render examples/emotion-reel/film.py --sheet out/emotions.png
    python -m motionkit.render examples/emotion-reel/film.py --out out/emotions.mp4

Each pair holds two or three expressions (each eases in over 0.35 s with a gesture that fits), then the cast changes.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, figure as F
from motionkit.camera import Camera
from motionkit import transitions as tr

S = style.load('brand.json')
BEAT = 1.45                     # seconds per expression

# (pair, three expressions, backdrop colour)
PLAN = [
    (('pop-kenji', 'pop-zola'), ('neutral', 'happy', 'laugh'), 'soft'),
    (('pop-mei', 'pop-jake'), ('excited', 'proud', 'smug'), 'accent'),
    (('pop-priya', 'pop-dre'), ('wink', 'deadpan', 'skeptical'), 'secondary'),
    (('pop-lena', 'pop-kofi'), ('surprised', 'shocked', 'scared'), 'soft'),
    (('pop-arjun', 'pop-iris'), ('worried', 'nervous', 'thinking'), 'accent'),
    (('pop-max', 'pop-nana'), ('confused', 'disgusted', 'angry'), 'secondary'),
    (('pop-bruno', 'pop-ana'), ('furious', 'sad', 'crying'), 'soft'),
    (('pop-sam', 'pop-tom'), ('sleepy', 'love', 'enjoy'), 'accent'),
]
assert {e for _, es, _ in PLAN for e in es} == set(F.EXPR), 'the reel must show every expression'

# the gesture that goes with each expression (eased in with the face)
GESTURE = {'happy': 'wave', 'laugh': 'contra', 'excited': 'wave', 'confused': 'shrug', 'skeptical': 'shrug',
           'shocked': 'shrug', 'furious': 'point', 'angry': 'point', 'love': 'contra', 'wink': 'point'}
HOLD = 0.35                     # a gesture or face eases in over this long
END_HOLD = 1.0                  # the last expression and its name stay this much longer, to be read (docs/RULES.md)

CAM = Camera()
CAM.key(0.0, zoom=1.14).key(2.2, zoom=1.0, ease=C.out_cubic)          # the hook: the picture already moving
SHOTS = []
t0, done = 0.0, 0
for i, (pair, exprs, bg) in enumerate(PLAN):

    def shot(ctx, t, pair=pair, exprs=exprs, bg=bg, t0=t0, n=i, done=done):
        lt = t - t0
        look.backdrop(ctx, t, bg, pattern='none')
        amb.pack(ctx, t, 'air', seed=n + 2)
        px = 2350 / max(F.height_of(w) for w in pair)                # one size unit for both
        k = min(len(exprs) - 1, int(lt // BEAT))
        keys = [(j * BEAT, e) for j, e in enumerate(exprs)]
        for side, who in enumerate(pair):
            st = F.STYLES[who]
            pose = F.named('stand', st)
            for j, e in enumerate(exprs):                            # each gesture eases in on its own beat
                u = C.smooth(C.lin(lt, j * BEAT + .05 * side, j * BEAT + .05 * side + HOLD + .1))
                g = F.named(GESTURE.get(e, 'stand'), st)
                # the person on the right gestures with the outer arm: across the body, a wave rose into the
                # label and a point covered the mouth (frame check)
                pose = F.blend(pose, F.mirror(g) if side else g, u)
            x = C.W * (.27 if side == 0 else .73)
            F.person(ctx, x, 2600, F.height_of(who) * px, who, pose, yaw=90 + (14 if side == 0 else -14),
                     expr=F.expr_at([(kk + .05 * side, e) for kk, e in keys], lt, HOLD),
                     t=t, seed=n * 2 + side)
        # the name of the expression, sliding up as it changes
        for j, e in enumerate(exprs):
            a = C.smooth(C.lin(lt, j * BEAT, j * BEAT + HOLD))
            if j < len(exprs) - 1:                                    # the old name leaves before the new one comes
                a *= 1 - C.smooth(C.lin(lt, (j + 1) * BEAT - .32, (j + 1) * BEAT - .02))
            if a <= .01:
                continue
            ctx.save()
            ctx.push_group()
            look.pill(ctx, e.upper(), C.W / 2, 175 + 24 * (1 - a), 72, fill='ink', col='paper', shadow=False)
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(a)
            ctx.restore()
        look.label(ctx, f'{done + k + 1:02d} / {len(F.EXPR)}', C.W - 140, 150, 30, 'ink', align='r')
    shot.__name__ = '+'.join(exprs)
    last = END_HOLD if i == len(PLAN) - 1 else 0.0                    # the last face holds on: the film's last words
    SHOTS.append((t0, t0 + BEAT * len(exprs) + last, shot))
    t0, done = t0 + BEAT * len(exprs), done + len(exprs)

DUR = SHOTS[-1][1]
FADES = (0.5, 0.5)      # the fade to black is short: the last words land late
# half way, an iris opens on the next pair from between them (a film over 20 s has a designed seam)
SEAMS = {SHOTS[4][0]: tr.iris(x=C.W / 2, y=C.H * 0.55)}

BED = dict(mood='cozy')             # a quiet music bed made in code: every demo has one (docs/RULES.md)
