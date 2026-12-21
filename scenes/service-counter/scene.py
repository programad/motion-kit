"""Service counter: a public office from the side, a counter with a glass screen, binders, a stamp, and a queue.

The film stands its person on `customer` and the clerk on `clerk` (feet), and puts words under the stamp (`stamp`, a
box on the counter) and on the number board (`ticket`, a box). dial 0: one person waiting. dial 1: the queue leaves
the frame and doubles back along the wall, and the clock has run on. Anchors: customer, clerk, counter (x, y of its
top), stamp (box), ticket (box), shelf (box), clock, floor, person_h. Options: press (1 rests the stamp on the form, 0 lifts it a hand high; default 1),
queue=False (the film draws its own).
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape

STANDINS = {'customer': 'stand', 'clerk': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.82, H * 0.42
        cx, cust, clerk = W * 0.7, W * 0.58, W * 0.86
        clock = (W * 0.2, H * 0.16)
    else:
        fl, ph = H * 0.7, H * 0.27
        cx, cust, clerk = W * 0.62, W * 0.36, W * 0.88
        clock = (W * 0.16, H * 0.12)
    ch = ph * 0.58
    cw = ph * 0.6
    top = fl - ch
    A = {'floor': fl, 'person_h': ph, 'customer': (cust, fl), 'clerk': (clerk, fl), 'counter': (cx, top), 'clock': clock,
         'stamp': (cx + cw * 0.08, top - ph * 0.012, ph * 0.13, ph * 0.02),
         'ticket': (cust - ph * 0.3, fl - ph * 1.72, ph * 0.6, ph * 0.26),
         'shelf': (clerk - ph * 0.1, fl - ph * 1.5, min(W - clerk + ph * 0.1, ph * 0.8) + 40, ph * 0.5),
         '_': {'cw': cw, 'ch': ch, 'gap': ph * (0.44 if landscape() else 0.3)}}
    return A


def framings():
    """camera keys: wide (the office), close (the counter), insert (the stamp)"""
    A = layout()
    cx, top = A['counter']
    ph = A['person_h']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.6 if landscape() else 1.3, cx, top - ph * 0.3),
            'insert': fit(3.2, cx + A['_']['cw'] * 0.3, top - ph * 0.08)}


def _person(ctx, x, y, h, col, lean=0.0):
    """a plain waiting figure: a round head on a soft body, one colour"""
    with C.at(ctx, x, y, rot=lean):
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.14, -h * 0.78, h * 0.28, h * 0.78, h * 0.11), col, shadow=False)
        look.block(ctx, lambda: ctx.arc(0, -h * 0.89, h * 0.11, 0, 2 * math.pi), col, shadow=False)


def _queue(ctx, t, d, A, row):
    """the people behind the customer (row 0, on the floor line) or the line doubling back along the wall (row 1)"""
    s = look.S()
    W = C.W
    ph, fl, gap = A['person_h'], A['floor'], A['_']['gap']
    x0 = A['customer'][0]
    n = int((x0 + ph) / gap) + 1
    for i in range(1, n + 1) if row == 0 else range(n + 1, 2 * n + 2):
        k = C.smooth(C.clamp((d * (2 * n + 2) * 1.08 - (i - 1) + 0.999) / 1.4)) if i > 1 else 1.0
        if k <= 0.004:
            continue
        sway = math.sin(t * 0.8 + i * 1.7) * 0.025
        tone_ = C.mixc(C.mixc((s.secondary, s.primary, s.accent, s.muted)[i % 4], s.muted, 0.55), tone('wall'), 0.15 + (0.4 if row else 0.0))
        if row == 0:
            x, y, h = x0 - i * gap, fl, ph * (0.94 + 0.08 * math.sin(i * 2.3))
        else:
            j = i - n - 1
            x, y, h = -ph * 0.2 + j * gap * 0.8 + gap * 0.3, fl - ph * 0.07, ph * 0.8 * (0.94 + 0.08 * math.sin(i * 1.9))
            if x > x0 - gap * 0.6:
                continue
        x -= gap * 0.9 * (1 - k)                              # each steps in from the end of the line
        C.group(ctx, lambda x=x, y=y, h=h, tone_=tone_, sway=sway: _person(ctx, x, y, h, tone_, sway), k)


def back(ctx, t, dial=0.0, **o):
    """the wall, the clock, the number board, the clerk's shelves of binders, the line along the wall, the counter's far side"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    fl, ph = A['floor'], A['person_h']
    cx, top = A['counter']
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(tone('wall'), s.secondary, 0.06))
        C.rect(ctx, -300, fl - ph * 0.5, W + 600, ph * 0.5, C.mixc(C.mixc(tone('wall'), s.secondary, 0.06), s.ink, 0.07))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(tone('floor'), s.ink, 0.1))
        for q in range(-3, 30):
            C.line(ctx, [(q * ph * 0.5, fl), (q * ph * 0.5 - ph * 0.25, H + 50)], C.alpha(s.ink, 0.06), 3)
        C.rect(ctx, -300, fl - ph * 0.03, W + 600, ph * 0.03, C.mixc(s.paper, s.ink, 0.12))
        a_ = 0.1 + 0.08 * math.sin(t * 0.45)                    # the strip light hums
        ctx.set_source(C.lgrad(0, 0, 0, fl, [(0, C.alpha(s.paper, a_)), (1, C.alpha(s.paper, 0.0))]))
        ctx.rectangle(-300, -300, W + 600, fl + 300); ctx.fill()
    props.wall_clock(ctx, *A['clock'], ph * 0.11, 9.0 + 7.9 * d, t)
    # the blank number board hangs over the head of the queue
    tx, ty, tw, th = A['ticket']
    for q in (0.2, 0.8):
        C.line(ctx, [(tx + tw * q, -20), (tx + tw * q, ty)], C.mixc(s.ink, s.muted, 0.4), 4)
    look.block(ctx, lambda: C.rrect(ctx, tx - ph * 0.03, ty - ph * 0.03, tw + ph * 0.06, th + ph * 0.06, ph * 0.03), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    C.rect(ctx, tx, ty, tw, th, C.mixc(tone('screen'), tone('glow'), 0.12 + 0.05 * math.sin(t * 2.2)), ph * 0.012)
    # the clerk's side: shelves of binders up the wall
    sx, sy, sw, sh = A['shelf']
    for r_ in range(2):
        yy = sy + sh * (0.5 + 0.5 * r_)
        C.rect(ctx, sx, yy, sw, ph * 0.03, C.mixc(tone('wood'), s.ink, 0.15))
        props.binders(ctx, sx + ph * 0.03, yy, sw - ph * 0.06, sh * 0.42, seed=3 + r_, tilt=r_ == 0)
    with C.bleed():                                           # the day wears on: the room greys as the queue grows
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('night'), s.muted, 0.5), 0.2 * C.smooth(d)))
    if o.get('queue', True):
        _queue(ctx, t, d, A, 1)
        with C.bleed():
            C.rect(ctx, -300, fl - ph * 1.1, cx + 300, ph * 1.1, C.alpha(tone('wall'), 0.12))
        _queue(ctx, t, d, A, 0)


def front(ctx, t, dial=0.0, **o):
    """the counter with its glass screen and the stamp, and the queue posts on the public's side"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    fl, ph = A['floor'], A['person_h']
    cx, top = A['counter']
    cw, ch = A['_']['cw'], A['_']['ch']
    wood = C.mixc(tone('wood'), s.paper, 0.1)
    C.soft_shadow(ctx, cx, fl, cw * 0.8, ph * 0.03, 0.22)
    look.block(ctx, lambda: C.rrect(ctx, cx - cw / 2, top, cw, ch, ph * 0.015), C.mixc(s.primary, s.ink, 0.1), shadow=False)
    C.rect(ctx, cx - cw / 2, fl - ph * 0.05, cw, ph * 0.05, C.mixc(s.ink, s.muted, 0.2))
    look.block(ctx, lambda: C.rrect(ctx, cx - cw * 0.62, top - ph * 0.02, cw * 1.24, ph * 0.045, ph * 0.015), wood, shadow=False)
    # the glass screen: a pane on a frame, with a slot at the bottom to pass paper through
    gx = cx - cw * 0.08
    C.rect(ctx, gx - ph * 0.012, top - ph * 1.25, ph * 0.024, ph * 1.25 - ph * 0.12, C.alpha(C.mixc(tone('sky'), s.paper, 0.5), 0.55))
    C.rect(ctx, gx - ph * 0.02, top - ph * 1.27, ph * 0.04, ph * 0.04, C.mixc(tone('metal'), s.ink, 0.2))
    C.rect(ctx, gx - ph * 0.02, top - ph * 0.14, ph * 0.04, ph * 0.03, C.mixc(tone('metal'), s.ink, 0.2))
    C.line(ctx, [(gx + ph * 0.004, top - ph * 1.15), (gx + ph * 0.004, top - ph * 0.6)], C.alpha(s.paper, 0.5), ph * 0.006)
    bx, by, bw, bh = A['stamp']
    C.rect(ctx, bx - bw * 0.25, by + bh * 0.1, bw * 1.5, bh * 0.5, s.paper, bh * 0.1)                # the form on the counter
    props.stamp(ctx, bx + bw / 2, by + bh * 0.1, ph * 0.13, press=o.get('press', 1.0), pad=False)
    # queue posts along the public's side, in front of the line
    if o.get('queue', True):
        gap = A['_']['gap'] * 2
        x = A['customer'][0] - gap * 0.75
        with C.bleed():
            while x > -gap:
                props.stanchion(ctx, x, fl + ph * 0.12, ph * 0.46, rope_to=x - gap)
                x -= gap
