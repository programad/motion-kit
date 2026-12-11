"""Sky and space: hills on a horizon under a sky that turns to space, with clouds and stars.

dial 0: a bright day sky with a sun. dial 1: the sky is space: dark, full of stars, the sun gone pale. `climb`
(pixels) is how far the camera has risen: the hills sink out of the bottom and clouds rush down past it (near clouds
faster than far ones), so a thing that rises can ride up through the sky. Anchors: horizon_y, sun, ground.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    hy = H * (0.78 if landscape() else 0.8)
    return {'horizon_y': hy, 'sun': (W * 0.78, H * 0.24), 'ground': (W / 2, hy + H * 0.08)}


def framings():
    """camera keys: wide (the sky and the hills), close (the horizon)"""
    A = layout()
    return {'wide': (1.0, C.W / 2, C.H / 2), 'close': fit(1.6, C.W / 2, A['horizon_y'] - C.H * 0.1)}


def back(ctx, t, dial=0.0, climb=0.0, **o):
    """the sky (day to space), sun, stars, far clouds and the hills"""
    import cairo
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    n = C.smooth(C.clamp(dial))
    top = C.mixc(tone('sky'), C.mixc(s.ink, tone('night'), 0.4), n)
    low = C.mixc(C.mixc(tone('sky'), s.paper, 0.45), tone('night'), n * 0.8)
    with C.bleed():
        g = cairo.LinearGradient(0, -300, 0, H + 300)
        g.add_color_stop_rgb(0, *top[:3]); g.add_color_stop_rgb(1, *low[:3])
        ctx.rectangle(-300, -300, W + 600, H + 600); ctx.set_source(g); ctx.fill()
        r = C.rnd(3)
        for i in range(120):                                             # stars come out with the dial
            sx, sy = r.uniform(-200, W + 200), (r.uniform(-200, H + 200) + climb * 0.05) % (H + 400) - 200
            a = n * (0.4 + 0.6 * C.wob(t, r.uniform(0.3, 1.0), i))
            if a > 0.02:
                C.circle(ctx, sx, sy, r.uniform(1.5, 4), C.alpha(s.paper, a))
    sx, sy = A['sun']
    look.block(ctx, lambda: ctx.arc(sx, sy + climb * 0.1, H * 0.07, 0, C.TAU), C.mixc(s.accent, s.paper, n * 0.7), shadow=False)
    r = C.rnd(6)
    for i in range(10):                                                  # clouds: far ones slow, near ones fast
        depth = r.uniform(0.3, 1.0)
        cx = (r.uniform(-300, W + 300) + t * 30 * depth) % (W + 600) - 300
        cy = (r.uniform(-H * 0.2, H * 0.75) + climb * depth) % (H * 1.6) - H * 0.3
        cw = W * 0.12 * (0.6 + depth)

        def cloud(cx=cx, cy=cy, cw=cw):
            ctx.new_sub_path(); ctx.arc(cx, cy, cw * 0.32, 0, C.TAU)
            ctx.new_sub_path(); ctx.arc(cx + cw * 0.34, cy + cw * 0.06, cw * 0.26, 0, C.TAU)
            ctx.new_sub_path(); ctx.arc(cx - cw * 0.34, cy + cw * 0.08, cw * 0.22, 0, C.TAU)
            C.rrect(ctx, cx - cw * 0.56, cy + cw * 0.02, cw * 1.12, cw * 0.28, cw * 0.14)
        C.group(ctx, lambda cloud=cloud: look.block(ctx, cloud, C.mixc(s.paper, tone('sky'), 0.15), shadow=False, lw=4),
                0.95 - 0.5 * n)
    hy = A['horizon_y'] + climb
    if hy < H + 400:
        with C.bleed():
            for j, (amp, col) in enumerate(((60, C.mixc(tone('plant'), s.ink, 0.35)), (40, tone('plant')))):
                pts = [(-300, H + 600)]
                for i in range(0, W + 601, 40):
                    x = i - 300
                    pts.append((x, hy + j * 50 - amp * (0.5 + 0.5 * math.sin(x / 260 + j * 2))))
                pts.append((W + 300, H + 600))
                look.block(ctx, lambda pts=pts: C.poly(ctx, pts), col, shadow=False, lw=4)


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the sky"""
    return None
