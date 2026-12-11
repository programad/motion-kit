"""Robots and bots: a screen face for machines, a family of original robots, their walk, roll and hover.

    robots.screen_face(ctx, cx, cy, w, h, 'happy', t=t)             # LED eyes and mouth on a dark screen
    robots.robot(ctx, x, y, 240, kind='desk', expr='joy', pose='wave', t=t)
    robots.robot(ctx, x0 + d, y, 240, kind='rover', dist=d, t=t)    # wheels turn by the distance covered

Everything is drawn with look.block / look.ink and brand colour NAMES (body=, trim=, screen=, led=), so a robot
restyles with every look. The expression names are the ones of faces.EXPRESSIONS, plus the machine states in STATES.
A robot is anchored at the ground point under it and sized by its height in pixels (antenna not counted).

    python -m motionkit.robots out/robots.png      # the review sheets, on two brands, and the checks
"""
import math
from . import core as C
from . import look
from . import faces

STATES = ('loading', 'error', 'offline', 'scan')        # machine-only screens, used like an expression name
SCREENS = tuple(faces.EXPRESSIONS) + STATES             # every name screen_face() takes
SWAP = 0.3          # seconds a screen takes to change: the old face shuts to a line, the new one opens from it

_X_EYES = ('x', 'wavy', None)


def _pal(led, warn, screen):
    """the screen colours from brand names: (screen, led, warn)"""
    s = look.S()
    sc = s.col(screen)
    ledc = C.shade(s.col('secondary'), 0.45) if led is None else s.col(led)
    warnc = C.shade(s.col('primary'), 0.25) if warn is None else s.col(warn)
    return sc, ledc, warnc


def _leds(ctx, name, w, h, t, seed, look_at, talk, col, warn, g, blinks):
    """one screen's lit shapes around the origin; g > 0 fattens every shape (the glow pass)"""
    r = min(w * 0.5, h * 0.72)
    lw = max(r * 0.1, 2.0) + g
    er = r * 0.15
    ex = min(w * 0.23, r * 0.52)
    ey = -h * 0.1

    def stroke(fn, c=col, k=1.0):
        ctx.new_path(); fn(); C.stroke(ctx, c, lw * k)

    def fill(fn, c=col):
        ctx.new_path(); fn(); C.src(ctx, c)
        if g:
            ctx.fill_preserve(); C.stroke(ctx, c, g)
        else:
            ctx.fill()

    if name == 'loading':                                   # three dots, each swelling in turn (no hop)
        for i in (-1, 0, 1):
            p = 0.5 + 0.5 * math.cos(C.TAU * (t * 0.8 - (i + 1) / 3.0))
            fill(lambda: ctx.arc(i * r * 0.62, 0, er * (0.55 + 0.75 * p * p), 0, C.TAU))
        return
    if name == 'offline':                                   # the dot a switched-off tube leaves
        fill(lambda: ctx.arc(0, 0, er * 0.32, 0, C.TAU), C.alpha(col, 0.45))
        return
    if name == 'scan':                                      # a bar sweeping from side to side, eased at each end
        x = w * 0.36 * math.sin(C.TAU * 0.35 * t + seed)
        v = math.cos(C.TAU * 0.35 * t + seed)
        fill(lambda: C.rrect(ctx, x - lw * 0.6, -h * 0.3, lw * 1.2, h * 0.6, lw * 0.5))
        fill(lambda: C.rrect(ctx, x - v * lw * 2.2 - lw * 0.3, -h * 0.24, lw * 0.6, h * 0.48, lw * 0.3), C.alpha(col, 0.4))
        return
    if name == 'error':
        eyes, mouth, brows = _X_EYES
        col = warn
    else:
        eyes, mouth, brows = faces.EXPRESSIONS[name]
    gx, gy = look_at[0] * w * 0.07, look_at[1] * h * 0.07
    open_ = faces.blink(t, seed) if blinks else 1.0

    for side in (-1, 1):
        x, y = side * ex + gx, ey + gy
        kind = eyes
        if kind == 'wink':
            kind = 'arc' if side == 1 else 'dot'
        if kind == 'dot':
            hh = er * 1.5 * max(0.14, open_)
            fill(lambda: C.rrect(ctx, x - er * 0.8, y - hh, er * 1.6, 2 * hh, min(er * 0.7, hh)))
        elif kind == 'side':
            hh = er * 1.3 * max(0.14, open_)
            fill(lambda: C.rrect(ctx, x + er * 0.2, y - er * 0.5 - hh, er * 1.6, 2 * hh, min(er * 0.7, hh)))
        elif kind == 'half':
            fill(lambda: C.rrect(ctx, x - er, y - er * 0.1, er * 2, er * 1.4, er * 0.5))
            stroke(lambda: (ctx.move_to(x - er * 1.4, y - er * 0.9), ctx.line_to(x + er * 1.4, y - er * 0.9)))
        elif kind == 'wide':
            stroke(lambda: ctx.arc(x, y, er * 1.65, 0, C.TAU))
            fill(lambda: ctx.arc(x + gx * 0.5, y + gy * 0.5, er * 0.62, 0, C.TAU))
        elif kind == 'arc':
            stroke(lambda: ctx.arc(x, y + er * 0.9, er * 1.5, math.pi * 1.15, math.pi * 1.85))
        elif kind == 'closed':
            stroke(lambda: ctx.arc(x, y - er * 0.9, er * 1.5, math.pi * 0.15, math.pi * 0.85))
        elif kind == 'line':
            stroke(lambda: (ctx.move_to(x - er * 1.4, y), ctx.line_to(x + er * 1.4, y)))
        elif kind == 'heart':
            fill(lambda: C.heart_path(ctx, x, y, er * 2.0))
        elif kind == 'x':
            stroke(lambda: (ctx.move_to(x - er * 1.1, y - er * 1.1), ctx.line_to(x + er * 1.1, y + er * 1.1),
                            ctx.move_to(x + er * 1.1, y - er * 1.1), ctx.line_to(x - er * 1.1, y + er * 1.1)))
        if brows:
            by = y - er * 2.7
            tilt = {'sad': -0.3, 'angry': 0.34, 'up': 0.0}[brows] * side
            lift = -er * 0.5 if brows == 'up' else 0.0
            stroke(lambda: (ctx.move_to(x - er * 1.3, by + lift + tilt * er * 2.2), ctx.line_to(x + er * 1.3, by + lift - tilt * er * 2.2)), k=0.8)

    mx, my, mw = gx * 0.6, h * 0.24 + gy * 0.5, r * 0.34
    if talk > 0.05 and mouth in ('smile', 'flat', 'smirk', 'wavy'):
        hh = mw * (0.12 + 0.42 * talk)
        fill(lambda: C.rrect(ctx, mx - mw * 0.6, my - hh, mw * 1.2, 2 * hh, min(hh, mw * 0.3)))
    elif mouth == 'smile':
        stroke(lambda: ctx.arc(mx, my - mw * 0.75, mw, math.pi * 0.2, math.pi * 0.8))
    elif mouth == 'grin':
        fill(lambda: (ctx.move_to(mx - mw, my - mw * 0.25), ctx.line_to(mx + mw, my - mw * 0.25),
                      ctx.arc(mx, my - mw * 0.25, mw, 0, math.pi), ctx.close_path()))
    elif mouth == 'frown':
        stroke(lambda: ctx.arc(mx, my + mw * 1.0, mw, math.pi * 1.22, math.pi * 1.78))
    elif mouth == 'flat':
        stroke(lambda: (ctx.move_to(mx - mw * 0.7, my), ctx.line_to(mx + mw * 0.7, my)))
    elif mouth == 'smirk':
        stroke(lambda: (ctx.move_to(mx - mw * 0.7, my + mw * 0.1), ctx.line_to(mx + mw * 0.3, my + mw * 0.1), ctx.line_to(mx + mw * 0.8, my - mw * 0.4)))
    elif mouth == 'wavy':
        stroke(lambda: (ctx.move_to(mx - mw, my + mw * 0.15), ctx.line_to(mx - mw * 0.5, my - mw * 0.15), ctx.line_to(mx, my + mw * 0.15),
                        ctx.line_to(mx + mw * 0.5, my - mw * 0.15), ctx.line_to(mx + mw, my + mw * 0.15)))
    elif mouth == 'o':
        stroke(lambda: ctx.arc(mx, my, mw * 0.36, 0, C.TAU))
    elif mouth == 'gasp':
        fill(lambda: C.oval(ctx, mx, my + mw * 0.1, mw * 0.5, mw * 0.7))
    if name == 'cry':
        for side in (-1, 1):
            k = (t * 1.3 + (0.5 if side == 1 else 0)) % 1.0
            d = er * 0.8 * math.sin(math.pi * k) ** 0.5
            fill(lambda: C.rrect(ctx, side * ex - d / 2, ey + er * 1.2 + k * h * 0.3, d, d * 1.5, d * 0.3))


def screen_face(ctx, cx, cy, w, h, expr='neutral', t=0.0, seed=0, look_at=(0.0, 0.0), talk=0.0, expr_mix=None,
                screen='ink', led=None, warn=None, glow=True, blinks=True, frame=True):
    """a machine's face: LED eyes and mouth on a dark screen w x h centred on cx, cy. expr: any name in SCREENS
    (the 16 of faces.EXPRESSIONS, or 'loading', 'error', 'offline', 'scan'). expr_mix=(a, b, k) is the change from
    a to b at k 0..1 (the old face shuts to a line, the new one opens: never a pop); look_at -1..1; talk 0..1."""
    a, b, k = expr_mix if expr_mix else (expr, expr, 1.0)
    if a == b:
        k = 1.0
    sc, ledc, warnc = _pal(led, warn, screen)
    off = (1 - k) * (a == 'offline') + k * (b == 'offline')            # how switched off the screen is
    if off:
        sc = C.mixc(sc, look.S().col('muted'), 0.3 * off)
    rr = min(w, h) * 0.24

    def path():
        C.rrect(ctx, cx - w / 2, cy - h / 2, w, h, rr)
    if frame:
        look.block(ctx, path, sc, shadow=False)
    name, sy = (a, 1 - C.smooth(2 * k)) if k < 0.5 else (b, C.smooth(2 * k - 1))
    sy = max(0.07, sy)
    with C.clip(ctx, path):
        with C.at(ctx, cx, cy, sx=1.0, sy=sy):
            if glow:
                C.group(ctx, lambda: _leds(ctx, name, w, h, t, seed, look_at, talk, ledc, warnc, min(w, h) * 0.09, blinks), 0.22)
            _leds(ctx, name, w, h, t, seed, look_at, talk, ledc, warnc, 0.0, blinks)
        if frame and off < 1:                                              # a soft highlight across the glass
            C.group(ctx, lambda: (ctx.new_path(), C.poly(ctx, [(cx - w * 0.5, cy - h * 0.5), (cx - w * 0.12, cy - h * 0.5), (cx - w * 0.42, cy + h * 0.5), (cx - w * 0.5, cy + h * 0.5)]),
                                  C.fill(ctx, look.S().col('paper'))), 0.07 * (1 - off))


def expr_at(plan, t, swap=SWAP):
    """[(t0, name), ...] -> (name before, name after, k 0..1) at t: each change is eased over `swap` seconds.
    Pass the result as expr_mix= to screen_face() or robot()."""
    plan = sorted(plan)
    cur = plan[0][1]
    for t0, name in plan[1:]:
        if t < t0 - swap / 2:
            break
        if t < t0 + swap / 2:
            return cur, name, (t - (t0 - swap / 2)) / swap
        cur = name
    return cur, cur, 1.0


# ---------- the review sheets ----------
def _label(ctx, s, x, y, size=18, align='c'):
    look.label(ctx, s, x, y, size, 'ink', 'mono', align)


def sheet_screens(ctx, W, H):
    """every screen name, the change between two faces, and the smallest size"""
    _label(ctx, 'robots.screen_face: the 16 expressions of faces.EXPRESSIONS and 4 machine states', 60, 60, 24, 'l')
    for i, e in enumerate(SCREENS):
        x, y = 150 + (i % 8) * 232, 190 + (i // 8) * 230
        screen_face(ctx, x, y, 190, 130, e, t=1.0 + i * 0.13, seed=i)
        _label(ctx, e, x, y + 100)
    y = 190 + 3 * 230 + 30
    _label(ctx, "expr_mix=('happy', 'surprised', k): the old face shuts, the new one opens", 60, y - 100, 20, 'l')
    for i in range(8):
        k = i / 7
        screen_face(ctx, 150 + i * 232, y, 190, 130, expr_mix=('happy', 'surprised', k), t=1.0, blinks=False)
        _label(ctx, 'k %.2f' % k, 150 + i * 232, y + 100)
    y += 260
    _label(ctx, "to 'offline' and back (eased), talk 0..1, look_at, other led colours, and small (60 px wide)", 60, y - 100, 20, 'l')
    for i, k in enumerate((0.0, 0.35, 0.6, 1.0)):
        screen_face(ctx, 150 + i * 232, y, 190, 130, expr_mix=('neutral', 'offline', k), t=1.0, blinks=False)
        _label(ctx, 'off %.2f' % k, 150 + i * 232, y + 100)
    for i, tk in enumerate((0.3, 1.0)):
        screen_face(ctx, 150 + (4 + i) * 232, y, 190, 130, 'happy', t=1.0, talk=tk, blinks=False)
        _label(ctx, 'talk %.1f' % tk, 150 + (4 + i) * 232, y + 100)
    screen_face(ctx, 150 + 6 * 232, y, 190, 130, 'neutral', t=1.0, look_at=(1, -0.6), led='accent', blinks=False)
    _label(ctx, 'look_at, accent', 150 + 6 * 232, y + 100)
    for i, e in enumerate(('joy', 'angry', 'loading', 'error')):
        screen_face(ctx, 150 + 7 * 232 - 50 + (i % 2) * 100, y - 34 + (i // 2) * 68, 60, 42, e, t=1.0, led='soft' if i % 2 else None)
    _label(ctx, 'small', 150 + 7 * 232, y + 100)


SHEETS = [('screens', sheet_screens, 1920, 1300)]
CHECKS = []


def main(out):
    """draw every sheet on two brands and run the checks; returns the paths written"""
    import os, cairo
    from . import style
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    root = os.path.dirname(C.KIT)
    stem = out[:-4] if out.endswith('.png') else out
    paths = []
    for name, fn, W, H in SHEETS:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H * 2)
        ctx = cairo.Context(surf)
        for j, brand in enumerate(('blank', 'kerfuffle')):
            st = style.load(os.path.join(root, 'examples', brand, 'brand.json'))
            ctx.save(); ctx.translate(0, j * H)
            ctx.rectangle(0, 0, W, H); ctx.clip()
            C.src(ctx, st.bg); ctx.paint()
            fn(ctx, W, H)
            _label(ctx, 'brand: ' + brand, W - 40, 26, 16, 'r')
            ctx.restore()
        p = '%s-%s.png' % (stem, name)
        surf.write_to_png(p); paths.append(p); print(p)
    bad = 0
    for chk in CHECKS:
        ok, msg = chk()
        print(('ok   ' if ok else 'FAIL ') + msg)
        bad += not ok
    if bad:
        raise SystemExit('%d robot check(s) failed' % bad)
    return paths


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/robots.png')
