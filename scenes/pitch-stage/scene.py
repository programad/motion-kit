"""Pitch stage: a stage with a big screen behind the speaker, a small podium, and the audience's heads in front.

The film draws its slide inside `screen` and its speaker on `speaker` (feet). dial 0: house lights up, a polite
room. dial 1: the house goes dark and one hard spotlight holds the speaker (the demo that fails, the big promise).
Anchors: speaker, screen (box), podium (feet of the podium), person_h, stage_y.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'speaker': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        return {'stage_y': H * 0.62, 'screen': (W * 0.26, H * 0.07, W * 0.48, H * 0.42), 'speaker': (W * 0.30, H * 0.80),
                'podium': (W * 0.74, H * 0.78), 'person_h': H * 0.42}
    return {'stage_y': H * 0.50, 'screen': (W * 0.06, H * 0.07, W * 0.88, H * 0.27), 'speaker': (W * 0.42, H * 0.74),
            'podium': (W * 0.80, H * 0.72), 'person_h': H * 0.28}


def framings():
    """camera keys: wide (stage, screen, audience), medium (speaker and screen), close (speaker), insert (the screen)"""
    A = layout()
    sx, sy, sw, sh = A['screen']
    px, py = A['speaker']
    ph = A['person_h']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.3, (px + sx + sw / 2) / 2, (py - ph * 0.5 + sy + sh / 2) / 2),
            'close': fit(2.0, px, py - ph * 0.72),
            'insert': fit(max(1.15, min(C.W / sw, C.H / sh) * 0.9), sx + sw / 2, sy + sh / 2)}


def _dark(dial):
    return C.smooth(C.clamp(dial * 1.3))


def back(ctx, t, dial=0.0, **o):
    """the back wall with its light bars, the big screen, the stage floor and the podium, the spotlight"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = _dark(dial)
    wall = C.mixc(C.mixc(tone('night'), s.primary, 0.12), s.ink, 0.25 + 0.5 * d)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        # vertical light bars on the back wall, breathing slowly; they go out with the house lights
        for k in range(9):
            x = W * (k + 0.5) / 9
            a = (0.12 + 0.06 * C.wob(t, 0.15, k)) * (1 - 0.8 * d)
            C.rect(ctx, x - W * 0.012, -50, W * 0.024, A['stage_y'] + 50, C.alpha(s.soft, a))
    # the screen and its glow
    sx, sy, sw, sh = A['screen']
    glow(ctx, sx + sw / 2, sy + sh / 2, max(sw, sh) * 0.9, C.mixc(s.paper, s.secondary, 0.3), 0.18)
    look.block(ctx, lambda: C.rrect(ctx, sx - 12, sy - 12, sw + 24, sh + 24, 10), s.ink)
    C.rect(ctx, sx, sy, sw, sh, C.mixc(s.paper, s.bg, 0.3), 4)
    if not o.get('blank_screen'):                          # a placeholder slide: a title bar and a rising chart
        C.rect(ctx, sx + sw * 0.08, sy + sh * 0.1, sw * 0.5, sh * 0.09, C.alpha(s.ink, 0.6), 6)
        for k in range(5):
            bh = sh * (0.12 + 0.11 * k) * (0.96 + 0.04 * C.wob(t, 0.4, k))
            C.rect(ctx, sx + sw * (0.12 + k * 0.15), sy + sh * 0.88 - bh, sw * 0.09, bh, s.col(('soft', 'secondary', 'accent', 'primary', 'primary')[k]), 4)
    # the stage floor with its front edge
    fy = A['stage_y']
    floor = C.mixc(tone('wood'), s.ink, 0.25 + 0.45 * d)
    with C.bleed():
        C.rect(ctx, -300, fy, W + 600, H - fy + 300, floor)
        for k in range(-4, 16):
            x0 = W * k / 12
            C.line(ctx, [(W / 2 + (x0 - W / 2) * 0.7, fy), (W / 2 + (x0 - W / 2) * 1.5, H + 40)], C.alpha(s.ink, 0.15), 3)
    # the podium (nobody stands at it unless the film says so)
    px, py = A['podium']
    ph = A['person_h'] * 0.62
    pw = ph * 0.55
    look.block(ctx, lambda: C.poly(ctx, [(px - pw * 0.4, py - ph), (px + pw * 0.4, py - ph), (px + pw * 0.32, py), (px - pw * 0.32, py)]), C.mixc(s.paper, s.ink, 0.2 + 0.4 * d))
    look.block(ctx, lambda: C.poly(ctx, [(px - pw * 0.55, py - ph - pw * 0.18), (px + pw * 0.55, py - ph - pw * 0.18), (px + pw * 0.4, py - ph), (px - pw * 0.4, py - ph)]), C.mixc(s.paper, s.ink, 0.1 + 0.4 * d))
    C.line(ctx, [(px, py - ph - pw * 0.18), (px - pw * 0.25, py - ph - pw * 0.6)], s.ink, 5)
    C.circle(ctx, px - pw * 0.25, py - ph - pw * 0.62, 9, s.ink)
    # the spotlight: a soft cone onto the speaker, narrower and brighter as the house goes dark
    lx, ly = A['speaker'][0], -C.H * 0.05                  # the lamp hangs above the picture
    tx, ty = A['speaker']
    spread = A['person_h'] * (0.55 - 0.2 * d)
    a = 0.10 + 0.25 * d
    sway = 6 * C.wob(t, 0.11)
    C.poly(ctx, [(lx - 20, ly), (lx + 20, ly), (tx + spread + sway, ty), (tx - spread + sway, ty)])
    ctx.set_source(C.lgrad(0, ly, 0, ty, [(0, C.alpha(s.paper, a * 0.15)), (0.55, C.alpha(s.paper, a * 0.5)), (1, C.alpha(s.paper, a))]))
    ctx.fill()
    ctx.save(); ctx.translate(tx + sway, ty); ctx.scale(1, 0.18)
    ctx.arc(0, 0, spread, 0, C.TAU); ctx.restore()
    C.fill(ctx, C.alpha(s.paper, a * 1.6))


def front(ctx, t, dial=0.0, **o):
    """the audience: rows of heads and shoulders along the bottom, swaying slowly, darker as the house goes dark"""
    W, H = C.W, C.H
    s = look.S()
    d = _dark(dial)
    rows = ((0.90, 0.075, 0.55), (0.99, 0.09, 0.85)) if landscape() else ((0.88, 0.05, 0.55), (0.95, 0.06, 0.85))
    with C.bleed():
        for ri, (yy, r, shade_k) in enumerate(rows):
            n = int(W / (r * H * 2.3)) + 2
            col = C.mixc(tone('night'), s.ink, shade_k - 0.2 + 0.3 * d)
            for k in range(n):
                x = (k + 0.5 * ri) * W / (n - 1) + 4 * C.wob(t, 0.17, k + ri * 7)
                y = H * yy
                rr = r * H * (0.9 + 0.2 * math.sin(k * 3.7 + ri))
                look.block(ctx, lambda x=x, y=y, rr=rr: C.rrect(ctx, x - rr * 1.25, y + rr * 0.55, rr * 2.5, rr * 2.2, rr * 0.8), col, shadow=False, outline=False)
                look.block(ctx, lambda x=x, y=y, rr=rr: ctx.arc(x, y, rr * 0.72, 0, C.TAU), col, shadow=False, outline=False)
