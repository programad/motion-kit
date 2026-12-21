"""Keynote stage: a big dark hall from the back rows, a wall-sized blank screen, a low stage, a lighting rig, a crowd.

The film stands its presenter on `presenter` (feet, on the stage) and puts its picture on `screen` (a box). dial 0:
dim, one work light on the lectern. dial 1: the full show: beams fan out and sweep, haze catches them, the screen
blazes, phones light up in the crowd. An original design, no real company's keynote look. Anchors: presenter, screen
(box), lectern (x, y of its top), floor (the stage's top), person_h. Options: screen_on (0..1, default follows the
dial), crowd=False, lectern=False.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'presenter': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.7, H * 0.2
        scr = (W * 0.2, H * 0.12, W * 0.6, H * 0.44)
        px, lx = W * 0.5, W * 0.33
    else:
        fl, ph = H * 0.62, H * 0.13
        scr = (W * 0.06, H * 0.2, W * 0.88, H * 0.28)
        px, lx = W * 0.56, W * 0.22
    return {'floor': fl, 'person_h': ph, 'presenter': (px, fl), 'screen': scr, 'lectern': (lx, fl - ph * 0.62)}


def framings():
    """camera keys: wide (the hall), medium (the stage), close (the presenter), insert (the screen)"""
    A = layout()
    x, y, w, h = A['screen']
    px, fl = A['presenter']
    ph = A['person_h']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.3, C.W / 2, fl - ph * 1.3),
            'close': fit(min(3.0, C.H / (ph * 2.0)), px, fl - ph * 0.6),
            'insert': fit(min(C.W / (w * 1.06), C.H / (h * 1.1)), x + w / 2, y + h / 2)}


def _beam(ctx, x, y, ang, length, spread, col, a):
    """one stage beam from a lamp at (x, y), pointing ang radians from straight down"""
    if a <= 0.01:
        return
    dx, dy = math.sin(ang), math.cos(ang)
    ex, ey = x + dx * length, y + dy * length
    nx, ny = dy, -dx
    ctx.set_source(C.lgrad(x, y, ex, ey, [(0, C.alpha(col, a)), (0.6, C.alpha(col, a * 0.35)), (1, C.alpha(col, 0.0))]))
    C.poly(ctx, [(x - nx * spread * 0.04, y - ny * spread * 0.04), (x + nx * spread * 0.04, y + ny * spread * 0.04),
                 (ex + nx * spread, ey + ny * spread), (ex - nx * spread, ey - ny * spread)])
    ctx.fill()


def back(ctx, t, dial=0.0, **o):
    """the dark hall, the screen wall, the rig and its beams, the stage with its lectern"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.smooth(C.clamp(dial))
    fl, ph = A['floor'], A['person_h']
    x, y, w, h = A['screen']
    dark = C.mixc(tone('night'), s.ink, 0.55)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, dark)
        ctx.set_source(C.lgrad(0, 0, 0, fl, [(0, C.alpha(s.primary, 0.0)), (1, C.alpha(s.primary, 0.1 + 0.16 * d))]))
        ctx.rectangle(-300, -300, W + 600, fl + 300); ctx.fill()
    # the screen: a blank wall of light with a thin frame, brighter as the show starts
    on = o.get('screen_on', 0.25 + 0.75 * d) * (0.82 + 0.18 * math.sin(t * 0.45))      # the idle screen breathes
    glow(ctx, x + w / 2, y + h / 2, w * 0.85, tone('glow'), 0.3 * on * (0.94 + 0.06 * C.wob(t, 0.3)))
    C.rect(ctx, x - ph * 0.04, y - ph * 0.04, w + ph * 0.08, h + ph * 0.08, C.mixc(s.ink, s.muted, 0.12), ph * 0.04)
    C.rect(ctx, x, y, w, h, C.mixc(C.mixc(tone('screen'), s.ink, 0.3), C.mixc(tone('screen'), tone('glow'), 0.4), on), ph * 0.02)
    # side drapes
    with C.bleed():
        for sx_, f in ((x - ph * 0.3, -1), (x + w + ph * 0.3, 1)):
            x0 = sx_ if f > 0 else -300
            ww = (W + 300 - sx_) if f > 0 else sx_ + 300
            C.rect(ctx, x0, -300, ww, fl + 300, C.mixc(dark, s.primary, 0.1))
            for q in range(1, 9):
                xx = sx_ + f * q * ph * 0.42
                C.line(ctx, [(xx, -300), (xx, fl)], C.alpha(s.ink, 0.22), ph * 0.05)
    # the rig: a truss with lamps, each a beam that fans out and sweeps with the show
    ry = H * 0.045
    with C.bleed():
        C.rect(ctx, -300, ry - ph * 0.05, W + 600, ph * 0.1, C.mixc(s.ink, s.muted, 0.18))
        for q in range(-2, 40):
            C.line(ctx, [(q * ph * 0.3, ry - ph * 0.05), (q * ph * 0.3 + ph * 0.15, ry + ph * 0.05), (q * ph * 0.3 + ph * 0.3, ry - ph * 0.05)], C.alpha(s.muted, 0.35), 3)
        n = 7 if landscape() else 5
        cols = (s.primary, s.accent, s.secondary, s.paper)
        for i in range(n):
            lx_ = W * (0.08 + 0.84 * i / (n - 1))
            base = (i - (n - 1) / 2) * 0.16
            ang = base * (0.3 + 1.0 * d) + C.mix(math.sin(t * 0.5 + i * 1.3) * 0.08, math.sin(t * 1.4 + i * 1.3) * 0.29, d)     # two sweeps mixed: never t * (how fast)
            a = (0.1 if i == n // 2 else 0.0) * (1 - d) + d * (0.34 + 0.14 * math.sin(t * 2.2 + i * 2.1))
            _beam(ctx, lx_, ry + ph * 0.1, ang, H * 0.95, ph * (0.5 + 0.35 * d), C.mixc(s.paper, cols[i % 4], C.smooth(C.clamp((d - 0.25) / 0.2))), a)
            C.rect(ctx, lx_ - ph * 0.07, ry + ph * 0.02, ph * 0.14, ph * 0.12, C.mixc(s.ink, s.muted, 0.3), ph * 0.03)
            C.circle(ctx, lx_, ry + ph * 0.14, ph * 0.045, C.mixc(C.mixc(s.ink, s.muted, 0.4), cols[i % 4], C.clamp(a * 2.5)))
        # haze low over the stage, drifting
        for i in range(5):
            hx = (W * (0.2 * i) + t * (14 + 5 * i)) % (W * 1.3) - W * 0.15
            glow(ctx, hx, fl - ph * (0.7 + 0.25 * math.sin(i)), ph * 2.4, C.mixc(s.paper, s.primary, 0.4), 0.1 * d)
    # the stage: a low platform, its front edge lit
    with C.bleed():
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(dark, s.ink, 0.3))
        C.rect(ctx, -300, fl, W + 600, ph * 0.16, C.mixc(C.mixc(s.ink, s.muted, 0.25), s.primary, 0.12 + 0.15 * d))
        C.rect(ctx, -300, fl, W + 600, ph * 0.02, C.alpha(s.paper, 0.2 + 0.35 * d))
    px, _ = A['presenter']
    glow(ctx, px, fl, ph * 1.5, s.paper, 0.1 + 0.12 * d)
    with C.bleed():
        ctx.save(); ctx.translate(px, fl + ph * 0.02); ctx.scale(1, 0.14)
        glow(ctx, 0, 0, ph * 1.5, s.paper, 0.25 + 0.2 * d)
        ctx.restore()
    if o.get('lectern', True):
        lx, ly = A['lectern']
        look.block(ctx, lambda: C.poly(ctx, [(lx - ph * 0.16, ly), (lx + ph * 0.16, ly), (lx + ph * 0.11, fl), (lx - ph * 0.11, fl)]), C.mixc(s.ink, s.muted, 0.3), shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, lx - ph * 0.2, ly - ph * 0.04, ph * 0.4, ph * 0.05, ph * 0.02), C.mixc(s.ink, s.muted, 0.45), shadow=False)
        glow(ctx, lx, ly - ph * 0.04, ph * 0.5, s.paper, 0.2 * (1 - 0.5 * d))


def front(ctx, t, dial=0.0, **o):
    """the crowd: rows of plain heads in the dark, a few phones lit as the show peaks"""
    if not o.get('crowd', True):
        return
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.smooth(C.clamp(dial))
    fl, ph = A['floor'], A['person_h']
    r = C.rnd(17)
    rows = 3 if landscape() else 5
    y0 = fl + ph * 0.55
    with C.bleed():
        for row in range(rows):
            k = row / max(rows - 1, 1)
            hy = y0 + (H - y0) * k * 0.95
            hr = ph * (0.13 + 0.1 * k)
            col = C.mixc(C.mixc(tone('night'), s.ink, 0.72), s.primary, 0.1 * (1 - k) + 0.06 * d)
            xx = -hr * (1 + r.random())
            i = 0
            while xx < W + hr * 2:
                bob = C.mix(math.sin(t + i * 1.9 + row) * 0.03, math.sin(t * 2.4 + i * 1.9 + row) * 0.13, d) * hr
                C.circle(ctx, xx, hy + bob, hr, col)
                look.block(ctx, lambda xx=xx, hy=hy, hr=hr, bob=bob: C.rrect(ctx, xx - hr * 1.5, hy + hr * 0.85 + bob, hr * 3, hr * 4, hr * 1.1), col, shadow=False)
                if (i * 7 + row * 3) % 5 == 0:                                  # a phone held up, its screen toward the stage's light
                    g = C.out_back(C.clamp(d * 3 - 1.1 - ((i + row) % 3) * 0.5))
                    if g > 0.01:
                        fx_, fy_ = xx + hr * 1.5, hy - hr * 1.3 + bob
                        with C.grow_from(ctx, fx_, fy_ + hr, g):
                            C.rect(ctx, fx_ - hr * 0.3, fy_ - hr * 0.55, hr * 0.6, hr * 1.1, C.mixc(s.ink, s.muted, 0.2), hr * 0.1)
                            C.rect(ctx, fx_ - hr * 0.24, fy_ - hr * 0.47, hr * 0.48, hr * 0.94, C.mixc(tone('screen'), tone('glow'), 0.7), hr * 0.06)
                            glow(ctx, fx_, fy_, hr * 1.6, tone('glow'), 0.3)
                xx += hr * (3.3 + 0.9 * r.random())
                i += 1
