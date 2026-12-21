"""Faces: one function, a menu of expressions. Every character of a film gets its face from here, so a cast acts
with one vocabulary and stays consistent from shot to shot.

    faces.face(ctx, cx, cy, r, 'happy', t=t, seed=3)        # r: the radius of the head the face sits on
    faces.EXPRESSIONS                                       # the menu; draw them all with sheets.py to review

A character is a function that draws a body and calls face() with an expression NAME. A shot never draws an eye.
"""
import math
from . import core as C
from . import look

# name: (eyes, mouth, brows)
EXPRESSIONS = {
    'neutral':   ('dot', 'smile', None),
    'happy':     ('arc', 'smile', None),
    'joy':       ('arc', 'grin', None),
    'proud':     ('closed', 'smile', None),
    'surprised': ('wide', 'o', 'up'),
    'worried':   ('dot', 'wavy', 'sad'),
    'sad':       ('dot', 'frown', 'sad'),
    'cry':       ('closed', 'frown', 'sad'),
    'angry':     ('dot', 'frown', 'angry'),
    'deadpan':   ('line', 'flat', None),
    'sleepy':    ('closed', 'flat', None),
    'thinking':  ('side', 'flat', 'up'),
    'smug':      ('half', 'smirk', None),
    'wink':      ('wink', 'grin', None),
    'love':      ('heart', 'smile', None),
    'shock':     ('wide', 'gasp', 'up'),
}


def blink(t, seed=0, every=3.4):
    """1 = eyes open, 0 = shut. A blink about every `every` seconds, at a different moment for every seed."""
    ph = (t + seed * 1.37) % every
    return 1 - math.sin(math.pi * C.lin(ph, 0, 0.16)) if ph < 0.16 else 1.0


def face(ctx, cx, cy, r, expr='neutral', t=0.0, seed=0, look_at=(0.0, 0.0), ink=None, white=None, blinks=True, talk=0.0):
    """look_at: where the eyes point, -1..1 each way. talk: 0..1 opens the mouth (for acting, not lip-sync)."""
    eyes, mouth, brows = EXPRESSIONS[expr]
    s = look.S()
    ink = s.ink if ink is None else s.col(ink)
    white = s.paper if white is None else s.col(white)
    lw = max(r * 0.075, 2.2)
    ex, ey, er = r * 0.36, -r * 0.1, r * 0.115
    gx, gy = look_at[0] * r * 0.07, look_at[1] * r * 0.06
    open_ = blink(t, seed) if blinks else 1.0

    def stroke_path(fn, w=lw):
        ctx.new_path(); fn(); C.stroke(ctx, ink, w)

    for side in (-1, 1):
        x, y = cx + side * ex + gx, cy + ey + gy
        kind = eyes
        if kind == 'wink':
            kind = 'arc' if side == 1 else 'dot'
        if kind in ('dot', 'side', 'half') and open_ < 0.35:
            kind = 'line'
        if kind == 'dot':
            C.circle(ctx, x, y, er, ink)
            C.circle(ctx, x + er * 0.3, y - er * 0.35, er * 0.3, white)
        elif kind == 'side':
            C.circle(ctx, x + er * 0.9, y - er * 0.5, er, ink)
        elif kind == 'half':
            C.circle(ctx, x, y + er * 0.2, er, ink)
            stroke_path(lambda: (ctx.move_to(x - er * 1.5, y - er * 0.9), ctx.line_to(x + er * 1.5, y - er * 0.9)))
        elif kind == 'wide':
            C.circle(ctx, x, y, er * 1.75, ink)
            C.circle(ctx, x, y, er * 1.25, white)
            C.circle(ctx, x + gx * 0.6, y + gy * 0.6, er * 0.7, ink)
        elif kind == 'arc':
            stroke_path(lambda: ctx.arc(x, y + er * 0.6, er * 1.25, math.pi * 1.12, math.pi * 1.88))
        elif kind == 'closed':
            stroke_path(lambda: ctx.arc(x, y - er * 0.7, er * 1.25, math.pi * 0.12, math.pi * 0.88))
        elif kind == 'line':
            stroke_path(lambda: (ctx.move_to(x - er * 1.2, y), ctx.line_to(x + er * 1.2, y)))
        elif kind == 'heart':
            look.block(ctx, lambda: C.heart_path(ctx, x, y, er * 1.7), white, shadow=False, lw=lw * 0.8)
        if brows:
            by = y - er * 2.6
            tilt = {'sad': -0.32, 'angry': 0.36, 'up': 0.0}[brows] * side
            lift = -er * 0.9 if brows == 'up' else 0.0
            stroke_path(lambda: (ctx.move_to(x - er * 1.3, by + lift + tilt * er * 2.2), ctx.line_to(x + er * 1.3, by + lift - tilt * er * 2.2)))

    mx, my, mw = cx + gx * 0.6, cy + r * 0.36 + gy * 0.5, r * 0.3
    if talk > 0.05 and mouth in ('smile', 'flat', 'smirk', 'wavy'):
        ctx.new_path(); C.oval(ctx, mx, my, mw * 0.55, mw * 0.5 * talk + 2); C.fill(ctx, ink)
    elif mouth == 'smile':
        stroke_path(lambda: ctx.arc(mx, my - mw * 0.75, mw, math.pi * 0.2, math.pi * 0.8))
    elif mouth == 'grin':
        def d():
            ctx.move_to(mx - mw, my - mw * 0.2); ctx.line_to(mx + mw, my - mw * 0.2)
            ctx.curve_to(mx + mw * 0.9, my + mw * 1.1, mx - mw * 0.9, my + mw * 1.1, mx - mw, my - mw * 0.2)
        ctx.new_path(); d(); C.fill(ctx, ink)
        with C.clip(ctx, d):
            C.circle(ctx, mx, my + mw * 0.95, mw * 0.62, s.col('primary'))
    elif mouth == 'frown':
        stroke_path(lambda: ctx.arc(mx, my + mw * 1.0, mw, math.pi * 1.22, math.pi * 1.78))
    elif mouth == 'flat':
        stroke_path(lambda: (ctx.move_to(mx - mw * 0.7, my), ctx.line_to(mx + mw * 0.7, my)))
    elif mouth == 'smirk':
        stroke_path(lambda: (ctx.move_to(mx - mw * 0.7, my + 2), ctx.curve_to(mx, my + mw * 0.3, mx + mw * 0.5, my, mx + mw * 0.8, my - mw * 0.4)))
    elif mouth == 'wavy':
        stroke_path(lambda: (ctx.move_to(mx - mw * 0.9, my), ctx.curve_to(mx - mw * 0.4, my - mw * 0.5, mx - mw * 0.2, my + mw * 0.5, mx + mw * 0.2, my),
                             ctx.curve_to(mx + mw * 0.5, my - mw * 0.4, mx + mw * 0.7, my + mw * 0.2, mx + mw * 0.9, my)))
    elif mouth == 'o':
        C.circle(ctx, mx, my + mw * 0.1, mw * 0.42, ink)
    elif mouth == 'gasp':
        ctx.new_path(); C.oval(ctx, mx, my + mw * 0.3, mw * 0.5, mw * 0.75); C.fill(ctx, ink)
    if expr == 'cry':
        for side in (-1, 1):
            k = (t * 1.3 + (0.5 if side == 1 else 0)) % 1.0
            C.circle(ctx, cx + side * ex, cy + ey + er * 1.5 + k * r * 0.5, er * 0.55 * (1 - k * 0.5), s.col('secondary'))


SWAP = 0.2          # seconds an expression change takes: the old face fades into the new one, never in one frame


def expr_at(plan, t):
    """[(t0, name), ...] -> (name before, name after, k 0..1) at t: the change at each t0 is eased over SWAP s. One
    name instead of a plan is that face all the time"""
    if isinstance(plan, str):
        return plan, plan, 1.0
    plan = sorted(plan)
    cur = plan[0][1]
    for t0, name in plan[1:]:
        if t < t0 - SWAP / 2:
            break
        if t < t0 + SWAP / 2:
            return cur, name, C.smooth((t - (t0 - SWAP / 2)) / SWAP)
        cur = name
    return cur, cur, 1.0


def acting(ctx, cx, cy, r, plan, t, **kw):
    """face() that follows a plan of expressions [(t0, name), ...], each change eased over SWAP seconds (a cross-fade,
    so a face never swaps in one frame), or one name; kw as face()"""
    a, b, k = expr_at(plan, t)
    if a == b or k >= 0.999:
        face(ctx, cx, cy, r, b, t, **kw); return
    if k <= 0.001:
        face(ctx, cx, cy, r, a, t, **kw); return
    C.group(ctx, lambda: face(ctx, cx, cy, r, a, t, **kw), 1 - k)
    C.group(ctx, lambda: face(ctx, cx, cy, r, b, t, **kw), k)
