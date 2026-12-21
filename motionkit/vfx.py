"""Drawn effects: what happens around a hit, a fast move, a fire or a storm. Each one is a pure function of time.

Two families:

    one-shot, fired at t0 (nothing is drawn before t0 or after t0 + dur):
        vfx.ring(ctx, t, hit, x, y)                    # a shockwave ring that grows, thins and is gone
        vfx.rays(ctx, t, hit, x, y)                    # short lines thrown outward from an impact
        vfx.pop(ctx, t, hit, x, y)                     # ring + rays + dots: the classic shape burst
        vfx.sparks(ctx, t, hit, x, y)                  # streaks with gravity (metal on metal, a short circuit)
        vfx.puffs(ctx, t, hit, x, y)                   # round clouds that swell and shrink away (a poof)
        vfx.dust(ctx, t, hit, x, y)                    # two low clouds skidding along the ground from a landing
        vfx.impact_star(ctx, t, hit, x, y)             # the comic star behind a punch or a price
        vfx.bolt(ctx, t, hit, (x0, y0), (x1, y1))      # lightning that strikes in three frames and fades
        vfx.glint(ctx, t, hit, x, y)                   # a four-point glint that opens, turns and closes
        vfx.shine(ctx, t, hit, path_fn, box)           # a band of light crossing a shape (a logo, a coin, glass)
        vfx.swoosh(ctx, t, hit, x, y, r, a0, a1)       # the arc a fast swing leaves behind
        vfx.explosion(ctx, t, hit, x, y)               # a fireball in three tones, a ring, debris and its smoke
        vfx.firework(ctx, t, hit, x, y)                # a rocket climbs, then BURSTS on the hit and droops away
        vfx.confetti(ctx, t, hit, x, y)                # a cannon of paper bits that flutter down
        vfx.splash(ctx, t, hit, x, y)                  # a crown of drops and a ripple on the water
        vfx.emote(ctx, t, hit, x, y, 'question')       # the mark over a head: ! ? heart, anger, sweat, zzz, note, idea ...

    continuous, endless and never a loop (already going at t = 0, so a hook can start on them):
        vfx.smoke(ctx, t, x, y)                        # a column of smoke rising from a point
        vfx.fire(ctx, t, x, y, w, h)                   # flat flames in three tones, licking upward
        vfx.embers(ctx, t, x, y, w)                    # glowing bits rising from a fire
        vfx.rain(ctx, t)                               # slanted rain, with splashes on a ground line
        vfx.snow(ctx, t)                               # flakes in three depths, swaying as they fall
        vfx.streaks(ctx, t)                            # wind or speed lines rushing across the screen
        vfx.focus_lines(ctx, t, x, y)                  # lines from the edges that point at the subject
        vfx.ribbon(ctx, fn, t)                         # the tapering trail behind a moving point
        vfx.beam(ctx, a, b, k)                         # a ray of light or a laser, with a soft halo
        vfx.spotlight(ctx, x, y, tx, ty)               # a cone of light and its pool on the floor
        vfx.arc(ctx, t, a, b)                          # electricity crawling between two points
        vfx.bubbles(ctx, t, x, y)                      # bubbles rising from a place

    python -m motionkit.vfx --check                    # nothing turns up or goes missing in one frame

Rules they keep (docs/RULES.md, Motion): a one-shot grows from nothing on its hit and eases away, so nothing pops;
its parts are LAYERED, each a few frames after the one it follows (the ring, then the rays, then the dots: LAG);
the same seed draws the same pixels; nothing bounces or loops. Colours are brand names. Everything is drawn under
`bleed()`: an effect may cross the screen edge, unless it was given a box: then it stays inside it.
"""
import math
import sys
from contextlib import contextmanager
import cairo
from . import core as C
from . import style


def _col(c):
    return style.CURRENT.col(c)


LAG = 1 / 30        # s: one step of the overlap between the parts of an effect (timeline.py: 2 to 13 frames in all)


def _live(t, t0, dur):
    return t0 <= t < t0 + dur


@contextmanager
def _inside(ctx, box):
    """what is drawn in here stays inside box = (x, y, w, h); with None it may cross the screen edge"""
    ctx.save()
    try:
        if box is not None:
            ctx.new_path(); ctx.rectangle(*box); ctx.clip()
        with C.bleed():
            yield
    finally:
        ctx.restore()


def _halo(ctx, col, lw, glow=3.0, a=0.22):
    """stroke the current path three times: two wide faint passes under a solid line (light without a blur)"""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for k, al in ((glow, a * 0.5), (glow * 0.55, a)):
        ctx.set_source_rgba(col[0], col[1], col[2], col[3] * al)
        ctx.set_line_width(lw * k)
        ctx.stroke_preserve()
    C.stroke(ctx, col, lw)


# ---------- one-shots: fired at t0 ----------
def ring(ctx, t, t0, x, y, r=320, col='paper', lw=18, dur=0.6, r0=0.0):
    """a shockwave ring from (x, y): it grows fast to r, thins as it goes and is gone after dur"""
    if not _live(t, t0, dur):
        return
    k = C.lin(t, t0, t0 + dur)
    w = lw * (1 - k) ** 1.4 * (0.35 + 0.65 * C.smooth(C.lin(k, 0.0, 0.2)))      # thin as it leaves, full, thin again
    if w < 0.3:
        return
    with C.bleed():
        ctx.new_path()
        ctx.arc(x, y, r0 + (r - r0) * C.out_cubic(k), 0, C.TAU)
        C.stroke(ctx, _col(col), w, cap_round=False)


def rays(ctx, t, t0, x, y, r0=60, r1=300, n=10, col='paper', lw=10, dur=0.5, seed=1, rot=0.0):
    """short lines thrown outward from an impact: each leaves r0, stretches, and its tail catches up at r1. The long
    ones go first, the short ones between them follow a moment later"""
    if not _live(t, t0, dur):
        return
    rn = C.rnd(seed * 37 + 5)
    c = _col(col)
    with C.bleed():
        for i in range(n):
            a = rot + (i + rn.uniform(-0.25, 0.25)) * C.TAU / n
            second = n > 5 and i % 2 == 1                  # the second round: later and shorter
            reach = rn.uniform(0.62, 0.78) if second else rn.uniform(0.85, 1.0)
            k = C.lin(t, t0 + (2 * LAG if second else 0.0), t0 + dur)
            head = r0 + (r1 - r0) * reach * C.out_cubic(k)
            tail = r0 + (r1 - r0) * reach * C.out_cubic(C.lin(k, 0.3, 1.0))
            if head - tail < 1:
                continue
            ca, sa = math.cos(a), math.sin(a)
            C.line(ctx, [(x + ca * tail, y + sa * tail), (x + ca * head, y + sa * head)], c, lw * (1 - 0.6 * k))


def pop(ctx, t, t0, x, y, r=260, cols=('accent', 'primary', 'paper'), n=8, dur=0.6, seed=1):
    """the classic shape burst, in three layers that overlap: the ring on the hit, the rays through it a frame later, and
    the dots the rays throw off, each in its own colour"""
    if not _live(t, t0, dur):
        return
    ring(ctx, t, t0, x, y, r * 0.8, cols[2 % len(cols)], lw=r * 0.07, dur=dur * 0.7)
    rays(ctx, t, t0 + LAG, x, y, r * 0.3, r, n, cols[0], lw=r * 0.04, dur=dur * 0.8, seed=seed)
    c = _col(cols[1 % len(cols)])
    with C.bleed():
        for i in range(n):
            a = (i + 0.5) * C.TAU / n
            k = C.lin(t, t0 + (3 + i % 2) * LAG, t0 + dur)
            d = r * (0.45 + (0.65 if i % 2 else 0.5) * C.out_cubic(k))
            s = r * (0.045 if i % 2 else 0.06) * C.out_cubic(C.lin(k, 0.0, 0.25)) * (1 - C.in_cubic(C.lin(k, 0.35, 1.0)))
            if s > 0.3:
                C.circle(ctx, x + math.cos(a) * d, y + math.sin(a) * d, s, c)


def sparks(ctx, t, t0, x, y, n=22, col='accent', speed=(500, 1300), angle=-math.pi / 2, spread=math.pi * 1.3,
           gravity=2200, dur=0.9, lw=6, seed=1, drag=1.6):
    """streaks thrown from a point that arc down under gravity and burn out (a short circuit, metal on metal)"""
    if not _live(t, t0, dur):
        return
    d = t - t0
    rn = C.rnd(seed * 53 + 11)
    c = _col(col)

    def at(a, v, dd):
        dd = max(0.0, dd)
        q = (1 - math.exp(-drag * dd)) / drag           # air drag: fast at first, then it hangs and falls
        return x + math.cos(a) * v * q, y + math.sin(a) * v * q + 0.5 * gravity * dd * dd

    with C.bleed():
        for i in range(n):
            a = angle + rn.uniform(-0.5, 0.5) * spread
            v = rn.uniform(*speed)
            life, thick = dur * rn.uniform(0.55, 1.0), rn.uniform(0.6, 1.0)     # every number before the skip: a spark
            k = d / life                                                        # that dies never changes the next one's
            if k >= 1:
                continue
            w = lw * thick * (1 - k) ** 0.8
            C.line(ctx, [at(a, v, d - 0.045), at(a, v, d)], c, max(0.6, w))


def puffs(ctx, t, t0, x, y, n=7, col='paper', r=70, reach=150, dur=0.8, rise=40, seed=1, a=1.0):
    """a poof: round clouds thrown out from a point that swell, drift up and shrink to nothing"""
    if not _live(t, t0, dur):
        return
    rn = C.rnd(seed * 71 + 3)
    c = C.alpha(_col(col), a)
    with C.bleed():
        for i in range(n):
            ang = (i + rn.uniform(-0.3, 0.3)) * C.TAU / n
            late = rn.uniform(0.0, 0.15)
            k = C.lin(t, t0 + late * dur, t0 + dur * rn.uniform(0.75, 1.0))
            far, big = rn.uniform(0.5, 1.0), rn.uniform(0.55, 1.0)
            if k <= 0 or k >= 1:
                continue
            d = reach * far * C.out_cubic(k)
            s = r * big * C.out_cubic(C.lin(k, 0.0, 0.3)) * (1 - C.in_cubic(C.lin(k, 0.35, 1.0)))
            C.circle(ctx, x + math.cos(ang) * d, y + math.sin(ang) * d * 0.7 - rise * k, s, c)


def dust(ctx, t, t0, x, y, col='paper', r=46, reach=220, dur=0.7, seed=1, a=0.9, side=0):
    """the dust of a landing or a skid: low clouds running along the ground from (x, y). side -1 left, 1 right, 0 both"""
    if not _live(t, t0, dur):
        return
    rn = C.rnd(seed * 91 + 13)
    c = C.alpha(_col(col), a)
    sides = (-1, 1) if side == 0 else (side,)
    with C.bleed():
        for sgn in sides:
            for i in range(4):
                k = C.lin(t, t0 + i * 0.03, t0 + dur * rn.uniform(0.7, 1.0))
                if k <= 0 or k >= 1:
                    continue
                d = reach * (0.35 + 0.22 * i) * C.out_cubic(k)
                s = r * (1.0 - 0.16 * i) * C.out_cubic(C.lin(k, 0.0, 0.25)) * (1 - C.in_cubic(C.lin(k, 0.3, 1.0)))
                C.circle(ctx, x + sgn * d, y - s * 0.7 - 14 * i * k, s, c)


def impact_star(ctx, t, t0, x, y, r=220, col='accent', n=12, hold=0.5, seed=1, inner=None, depth=0.42):
    """the comic star behind a punch, a price or a word: it lands on t0 with an overshoot, holds, and shrinks away"""
    t_in, t_out = max(0.2, C.MIN_EASE), 0.25
    if not (t0 - t_in <= t < t0 + hold + t_out):
        return
    s = C.land(t, t0, t_in) * (1 - C.in_cubic(C.lin(t, t0 + hold, t0 + hold + t_out)))
    if s <= 0.01:
        return
    rn = C.rnd(seed * 17 + 29)
    pts = []
    for i in range(n * 2):
        a = i * math.pi / n - math.pi / 2
        rr = r * (rn.uniform(0.86, 1.0) if i % 2 == 0 else depth + rn.uniform(-0.05, 0.05))
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    turn = 0.06 * C.noise1(t * 0.7, seed)                # it breathes a little while it holds
    with C.bleed(), C.at(ctx, x, y, scale=s, rot=turn):
        C.poly(ctx, pts); C.fill(ctx, _col(col))
        if inner is not None:                                # the inner tone follows the outer one, in and out
            lag = 2.5 * LAG
            q = 0.78 * C.out_cubic(C.lin(t, t0 - t_in + lag, t0 + lag)) * (1 - C.smooth(C.lin(t, t0 + hold - lag, t0 + hold + t_out - lag)))
            if q > 0.01:
                C.poly(ctx, [(px * q, py * q) for px, py in pts]); C.fill(ctx, _col(inner))


def _jag(a, b, seed, rough=0.22, depth=5):
    """a jagged path from a to b by midpoint displacement (the same seed, the same bolt)"""
    rn = C.rnd(seed)
    pts = [a, b]
    amp = math.hypot(b[0] - a[0], b[1] - a[1]) * rough
    for _ in range(depth):
        nxt = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            dx, dy = q[0] - p[0], q[1] - p[1]
            L = math.hypot(dx, dy) or 1.0
            o = rn.uniform(-amp, amp)
            nxt += [((p[0] + q[0]) / 2 - dy / L * o, (p[1] + q[1]) / 2 + dx / L * o), q]
        pts = nxt
        amp *= 0.52
    return pts


def _part(pts, k):
    """the first share k (0..1) of a polyline, by length"""
    if k >= 1:
        return pts
    seg = [math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:])]
    want = sum(seg) * max(0.0, k)
    out = [pts[0]]
    for (p, q), L in zip(zip(pts, pts[1:]), seg):
        if want >= L:
            out.append(q); want -= L
        else:
            f = want / L if L else 0
            out.append((p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f))
            break
    return out


def bolt(ctx, t, t0, a, b, col='paper', lw=9, seed=1, forks=2, dur=0.6, strike=0.1, glow=3.4):
    """lightning from a to b: it strikes in three frames, then thins and fades over dur. forks = side branches"""
    if not _live(t, t0, dur):
        return
    k_draw = C.lin(t, t0, t0 + strike)
    k = C.lin(t, t0 + strike, t0 + dur)
    w = lw * (0.35 + 0.65 * k_draw) * (1 - C.in_cubic(k)) * (0.85 + 0.15 * C.noise1(t * 31, seed))
    if w < 0.4:
        return
    c = C.alpha(_col(col), 1 - k * k)
    main = _jag(a, b, seed * 13 + 1)
    rn = C.rnd(seed * 13 + 2)
    paths = [(main, 1.0)]
    for f in range(forks):
        i = rn.randrange(len(main) // 4, len(main) * 3 // 4)
        p = main[i]
        ang = math.atan2(b[1] - a[1], b[0] - a[0]) + rn.choice((-1, 1)) * rn.uniform(0.4, 0.9)
        L = math.hypot(b[0] - a[0], b[1] - a[1]) * rn.uniform(0.18, 0.34)
        paths.append((_jag(p, (p[0] + math.cos(ang) * L, p[1] + math.sin(ang) * L), seed * 13 + 3 + f, depth=3), 0.5))
    with C.bleed():
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        for pts, wk in paths:
            pts = _part(pts, k_draw)
            if len(pts) < 2:
                continue
            ctx.new_path()
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            _halo(ctx, c, w * wk, glow)


def glint(ctx, t, t0, x, y, r=60, col='paper', dur=0.55, turn=0.9):
    """a four-point glint on a shiny thing: it opens, turns a little and closes"""
    if not _live(t, t0, dur):
        return
    k = C.lin(t, t0, t0 + dur)
    s = math.sin(math.pi * k) ** 0.8
    if s < 0.02:
        return
    with C.bleed(), C.at(ctx, x, y, scale=s, rot=turn * (k - 0.5)):
        q = r * 0.13
        ctx.new_path()
        ctx.move_to(0, -r); ctx.curve_to(q, -q, q, -q, r, 0); ctx.curve_to(q, q, q, q, 0, r)
        ctx.curve_to(-q, q, -q, q, -r, 0); ctx.curve_to(-q, -q, -q, -q, 0, -r)
        ctx.close_path()
        C.fill(ctx, _col(col))


def shine(ctx, t, t0, path_fn, box, col='paper', dur=0.7, lean=0.35, width=0.22, a=0.6):
    """a band of light that crosses a shape once, clipped to it. path_fn draws the shape; box = (x, y, w, h) around it"""
    if not _live(t, t0, dur):
        return
    x, y, w, h = box
    k = C.inout(C.lin(t, t0, t0 + dur))
    bw = w * width
    cx = x - bw - h * lean + (w + 2 * bw + 2 * h * lean) * k
    c = _col(col)
    ctx.save()
    path_fn(); ctx.clip()
    g = cairo.LinearGradient(cx - bw, 0, cx + bw, 0)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], 0)
    g.add_color_stop_rgba(0.5, c[0], c[1], c[2], a)
    g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
    ctx.transform(cairo.Matrix(1, 0, -lean, 1, lean * (y + h / 2), 0))      # lean the band like a pane's reflection
    ctx.set_source(g)
    ctx.rectangle(cx - bw - h, y - h, 2 * bw + 2 * h, 3 * h)
    ctx.fill()
    ctx.restore()


def swoosh(ctx, t, t0, x, y, r, a0, a1, col='paper', lw=22, dur=0.4, echo=True):
    """the arc a fast swing leaves in the air: it draws from angle a0 to a1 round (x, y), and its tail follows. echo =
    a second, thinner arc inside it that starts two frames later (False: one line only)"""
    if not _live(t, t0, dur):
        return
    c = _col(col)
    _swoosh(ctx, C.lin(t, t0, t0 + dur), x, y, r, a0, a1, c, lw)
    if echo:
        _swoosh(ctx, C.lin(t, t0 + 2 * LAG, t0 + dur), x, y, r - lw * 1.7, a0 + (a1 - a0) * 0.12, a0 + (a1 - a0) * 0.9, c, lw * 0.32)


def _swoosh(ctx, k, x, y, r, a0, a1, c, lw):
    """one tapered arc of a swoosh at its progress k: as short as it is thin, so it leaves nothing behind"""
    head = math.sin(math.pi / 2 * C.lin(k, 0.0, 0.65))
    tail = C.inout(C.lin(k, 0.25, 1.0))
    lw *= C.smooth(C.clamp((head - tail) / 0.45))
    if head - tail < 0.004 or lw < 0.3 or r <= 0:
        return
    n = 14
    with C.bleed():
        for i in range(n):                              # tapered: thin at the tail, full at the head
            f0, f1 = tail + (head - tail) * i / n, tail + (head - tail) * (i + 1) / n
            b0, b1 = a0 + (a1 - a0) * f0, a0 + (a1 - a0) * f1
            ctx.new_path()
            if a1 >= a0:
                ctx.arc(x, y, r, b0, b1 + 0.01)
            else:
                ctx.arc_negative(x, y, r, b0, b1 - 0.01)
            C.stroke(ctx, c, lw * ((i + 1) / n) ** 1.3, cap_round=(i == n - 1))


# ---------- continuous: endless fields and emitters, never a loop ----------
def _births(t, rate, life):
    """the indexes of the particles of an endless emitter that are alive at t (particle i is born at i / rate)"""
    return range(math.floor((t - life) * rate) + 1, math.floor(t * rate) + 1)


def smoke(ctx, t, x, y, col='muted', rate=7.0, life=2.6, rise=330, r=(26, 90), wind=40, spread=26, seed=1, a=0.85):
    """a column of smoke from a point: puffs are born small, rise, swell, drift with the wind and thin away"""
    c = _col(col)
    with C.bleed():
        for i in _births(t, rate, life):
            rn = C.rnd(seed * 7919 + i)
            k = (t - i / rate) / life
            ox, sz, wob = rn.uniform(-1, 1), rn.uniform(0.7, 1.0), rn.uniform(0, 9)
            px = x + ox * spread * (0.3 + k) + wind * k * k + 30 * k * C.noise1(t * 0.5 + wob, seed)
            py = y - rise * (k ** 0.8)
            s = (r[0] + (r[1] - r[0]) * C.out_cubic(k)) * sz * C.out_cubic(C.lin(k, 0, 0.12))
            C.circle(ctx, px, py, s, C.alpha(c, a * (1 - C.smooth(C.lin(k, 0.35, 1.0)))))


def fire(ctx, t, x, y, w=220, h=330, cols=('primary', 'accent', 'paper'), seed=1, speed=1.0):
    """flat flames standing on (x, y): three tones, one inside the other, their tongues licking upward"""
    with C.bleed():
        for j, col in enumerate(cols):
            sc = 1.0 - 0.27 * j
            ww, hh = w * sc / 2, h * (1.0 - 0.3 * j)
            n = 28
            left, right = [], []
            for i in range(n + 1):
                v = i / n                                               # 0 at the base, 1 at the tip
                lick = C.noise1(v * 2.2 - t * 2.4 * speed, seed + j * 5)        # noise that travels upward
                sway = (0.20 * C.noise1(v * 1.6 - t * 1.7 * speed, seed + 40 + j) + 0.10 * C.noise1(t * 0.9, seed + 80)) * w * v
                half = ww * (math.sin(math.pi * min(1.0, v * 1.05 + 0.12)) ** 0.75 * (1 - v) ** 0.55 * 1.5) * (1 + 0.28 * lick * v)
                yy = y - hh * v * (1 + 0.10 * C.noise1(t * 3.1 * speed, seed + 9 + j))
                left.append((x + sway - half, yy)); right.append((x + sway + half, yy))
            C.poly(ctx, left + right[::-1])
            C.fill(ctx, _col(col))


def embers(ctx, t, x, y, w=200, col='accent', rate=9.0, life=2.2, rise=420, size=(3, 8), seed=1):
    """glowing bits that leave a fire, wander upward and go out"""
    c = _col(col)
    with C.bleed():
        for i in _births(t, rate, life):
            rn = C.rnd(seed * 4421 + i)
            k = (t - i / rate) / life
            ox, s, ph, up = rn.uniform(-0.5, 0.5), rn.uniform(*size), rn.uniform(0, 20), rn.uniform(0.6, 1.0)
            px = x + ox * w * (0.6 + 0.8 * k) + 34 * C.noise1(t * 1.1 + ph, seed)
            py = y - rise * up * k
            s *= C.out_cubic(C.lin(k, 0, 0.1)) * (1 - C.in_cubic(C.lin(k, 0.5, 1.0)))
            if s > 0.3:
                C.circle(ctx, px, py, s, c)


def rain(ctx, t, n=90, col='paper', lean=0.18, speed=1900, length=(40, 110), lw=3.5, ground=None, seed=1, a=0.5, box=None):
    """slanted rain over the whole picture (or box). ground = y of a floor line: drops end there in small splashes. n may
    follow a dial and be a fraction (the last drop is that much there): never int() it, or drops pop in"""
    x, y, w, h = box if box is not None else (-120, -160, C.W + 240, C.H + 320)
    floor = ground if ground is not None else y + h
    rn = C.rnd(seed * 311 + 17)
    c = _col(col)
    with _inside(ctx, box):
        m = abs(lean) * length[1] if box is not None else 0.0            # in a box a drop comes round again out of sight
        x, w = x - m, w + 2 * m
        for i in range(math.ceil(n)):
            x0, y0 = rn.uniform(0, w), rn.uniform(0, h)
            v = speed * rn.uniform(0.75, 1.15)
            L = rn.uniform(*length)
            al = a * rn.uniform(0.45, 1.0) * min(1.0, n - i)
            span = h + L
            fall = (y0 + v * t) % span
            py = y + fall
            px = x + (x0 + lean * fall) % w
            if ground is not None:
                top = floor - y
                drop_h = top + L
                fall = (y0 + v * t) % (drop_h + v * 0.22)             # after the ground, a short splash time
                py = y + fall
                px = x + (x0 + lean * min(fall, top)) % w
                if fall > top:
                    k = (fall - top) / (v * 0.22)
                    s = 16 * C.out_cubic(k)
                    sx = x + (x0 + lean * top) % w
                    for sgn in (-1, 1):
                        C.line(ctx, [(sx + sgn * s * 0.4, floor - s * 0.3), (sx + sgn * s, floor - s * (1.3 - k))],
                               C.alpha(c, al * (1 - k)), lw * 0.8)
                    continue
            C.line(ctx, [(px - lean * L, py - L), (px, py)], C.alpha(c, al), lw)


def snow(ctx, t, n=80, col='paper', speed=(60, 190), size=(3, 11), sway=38, seed=1, a=0.9, box=None):
    """snow in three depths: small slow flakes far away, large quick ones near, each swaying as it falls (n may be a
    fraction, as in rain)"""
    x, y, w, h = box if box is not None else (-80, -80, C.W + 160, C.H + 160)
    rn = C.rnd(seed * 733 + 5)
    c = _col(col)
    if box is not None:                                                 # a flake comes round again out of sight
        x, y, w, h = x - size[1], y - size[1], w + 2 * size[1], h + 2 * size[1]
    with _inside(ctx, box):
        for i in range(math.ceil(n)):
            x0, y0, d, ph = rn.uniform(0, w), rn.uniform(0, h), rn.random() ** 1.6, rn.uniform(0, 30)
            s = size[0] + (size[1] - size[0]) * d
            v = speed[0] + (speed[1] - speed[0]) * d
            py = y + (y0 + v * t) % h
            px = x + (x0 + sway * (0.4 + d) * C.noise1(t * 0.35 + ph, seed)) % w
            C.circle(ctx, px, py, s, C.alpha(c, a * (0.45 + 0.55 * d) * min(1.0, n - i)))


def streaks(ctx, t, n=16, col='paper', angle=0.0, speed=2600, length=(260, 720), lw=(3, 10), seed=1, a=0.55, box=None):
    """wind or speed lines rushing across the picture along `angle` (0 = to the right): the world going past"""
    x, y, w, h = box if box is not None else (0, 0, C.W, C.H)
    cx, cy = x + w / 2, y + h / 2
    R = math.hypot(w, h) / 2
    rn = C.rnd(seed * 199 + 31)
    c = _col(col)
    ca, sa = math.cos(angle), math.sin(angle)
    with _inside(ctx, box):
        for i in range(math.ceil(n)):
            off = rn.uniform(-1, 1) * R
            L = rn.uniform(*length)
            v = speed * rn.uniform(0.7, 1.2)
            span = 2 * R + L + rn.uniform(200, 1400)                    # a gap before it comes round again
            u = (rn.uniform(0, span) + v * t) % span - R - L
            w0 = rn.uniform(*lw)
            ax, ay = cx + ca * u - sa * off, cy + sa * u + ca * off
            g = cairo.LinearGradient(ax, ay, ax + ca * L, ay + sa * L)   # a soft tail, a full head
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0)
            g.add_color_stop_rgba(1, c[0], c[1], c[2], c[3] * a * min(1.0, n - i))
            ctx.new_path(); ctx.move_to(ax, ay); ctx.line_to(ax + ca * L, ay + sa * L)
            ctx.set_source(g); ctx.set_line_width(w0); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()


def focus_lines(ctx, t, x, y, n=44, col='ink', inner=380, seed=1, a=1.0, width=0.022, breathe=0.12):
    """lines from the edges of the screen that point at (x, y): the comic way to say LOOK HERE. `inner` = the clear
    radius round the subject; each line's tip breathes slowly on its own, so the ring is alive but never jumps"""
    R = math.hypot(max(x, C.W - x), max(y, C.H - y)) + 60
    rn = C.rnd(seed * 61 + 7)
    c = C.alpha(_col(col), a)
    with C.bleed():
        ctx.new_path()
        for i in range(n):
            ang = (i + rn.uniform(-0.4, 0.4)) * C.TAU / n
            half = width * rn.uniform(0.4, 1.3)
            tip = inner * (rn.uniform(0.95, 1.5) + breathe * C.noise1(t * 1.3 + i * 3.7, seed))
            C.poly(ctx, [(x + math.cos(ang) * tip, y + math.sin(ang) * tip),
                         (x + math.cos(ang - half) * R, y + math.sin(ang - half) * R),
                         (x + math.cos(ang + half) * R, y + math.sin(ang + half) * R)])
        C.fill(ctx, c)


def ribbon(ctx, fn, t, col='accent', w=26, length=0.35, n=18, taper=1.4):
    """the trail behind a moving point: fn(t) -> (x, y). A ribbon as wide as w at the point, tapering to nothing
    over the last `length` seconds of its path (a comet, a thrown thing, a cursor in a hurry)"""
    pts = [fn(t - length * i / n) for i in range(n + 1)]
    trail = sum(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(pts, pts[1:]))
    w *= C.smooth(C.clamp(trail / (3.0 * max(w, 1e-6))))              # a point that slows down draws its ribbon in
    if w < 0.4:
        return
    left, right = [], []
    for i, p in enumerate(pts):
        q = pts[min(i + 1, n)] if i < n else pts[i - 1]
        dx, dy = (p[0] - q[0], p[1] - q[1]) if i < n else (q[0] - p[0], q[1] - p[1])
        L = math.hypot(dx, dy)
        if L < 1e-6:
            dx, dy, L = 1.0, 0.0, 1.0
        half = w / 2 * (1 - i / n) ** taper
        left.append((p[0] - dy / L * half, p[1] + dx / L * half))
        right.append((p[0] + dy / L * half, p[1] - dx / L * half))
    with C.bleed():
        C.poly(ctx, left + right[::-1])
        C.fill(ctx, _col(col))
        C.circle(ctx, pts[0][0], pts[0][1], w / 2, _col(col))


def beam(ctx, a, b, k=1.0, col='accent', w=14, glow=3.6, core='paper', a_=1.0):
    """a ray of light or a laser from a towards b: k (0..1) is how far it has reached; a halo and a bright core"""
    if k <= 0:
        return
    e = (a[0] + (b[0] - a[0]) * min(1.0, k), a[1] + (b[1] - a[1]) * min(1.0, k))
    with C.bleed():
        ctx.new_path(); ctx.move_to(*a); ctx.line_to(*e)
        _halo(ctx, C.alpha(_col(col), a_), w, glow, 0.25)
        if core is not None:
            C.line(ctx, [a, e], C.alpha(_col(core), a_), w * 0.36)


def spotlight(ctx, x, y, tx, ty, spread=0.22, col='paper', a=0.32, pool=True):
    """a cone of light from a lamp at (x, y) to a spot on the floor at (tx, ty), and the pool it makes there"""
    c = _col(col)
    L = math.hypot(tx - x, ty - y)
    ang = math.atan2(ty - y, tx - x)
    half = L * math.tan(spread)
    with C.bleed():
        g = cairo.LinearGradient(x, y, tx, ty)
        g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
        g.add_color_stop_rgba(1, c[0], c[1], c[2], a * 0.35)
        nx, ny = -math.sin(ang), math.cos(ang)
        cone = [(x + nx * 8, y + ny * 8), (tx + nx * half, ty + ny * half), (tx - nx * half, ty - ny * half), (x - nx * 8, y - ny * 8)]
        ctx.new_path(); C.poly(ctx, cone)
        ctx.set_source(g); ctx.fill()
        if pool:                                            # the pool, drawn only outside the cone: light is not doubled
            ctx.save()
            ctx.new_path(); ctx.rectangle(-C.W, -C.H, 3 * C.W, 3 * C.H); C.poly(ctx, cone)
            ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ctx.clip()
            ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
            ctx.new_path(); C.oval(ctx, tx, ty, half * 1.02, half * 0.28)
            C.fill(ctx, C.alpha(c, a * 0.35))
            ctx.restore()


# ---------- round two: bigger events, water, electricity, feelings ----------

def explosion(ctx, t, t0, x, y, r=260, cols=('paper', 'accent', 'primary'), smoke_col='muted', dur=1.4, seed=1, debris=14):
    """a flat cartoon explosion: a fireball of lobes that swells in three tones, a ring, debris, and the smoke it leaves"""
    if not _live(t, t0, dur):
        return
    d = t - t0
    rn = C.rnd(seed * 97 + 5)
    ring(ctx, t, t0 + 0.04, x, y, r * 2.1, cols[0], lw=r * 0.07, dur=0.55)
    with C.bleed():
        lobes = [(rn.uniform(0, C.TAU), rn.uniform(0.35, 0.75), rn.uniform(0.42, 0.62), rn.uniform(0.0, 0.08)) for _ in range(9)]
        for a, dist, sz, late in lobes:                    # the smoke: what each lobe turns into
            k = C.lin(d, 0.25 + late, dur * rn.uniform(0.85, 1.0))
            if 0 < k < 1:
                s = r * sz * (0.8 + 0.5 * C.out_cubic(k)) * C.out_cubic(C.lin(k, 0, 0.25)) * (1 - C.in_cubic(C.lin(k, 0.45, 1.0)))
                C.circle(ctx, x + math.cos(a) * r * dist * (1 + 0.35 * k), y + math.sin(a) * r * dist * (1 + 0.2 * k) - 90 * k * k, s,
                         C.alpha(_col(smoke_col), 0.9))
        grow = C.out_back(C.lin(d, 0.0, 0.22), 1.4)
        gone = C.in_cubic(C.lin(d, 0.3, 0.75))
        for j, (cname, scale) in enumerate(zip(reversed(cols), (1.0, 0.72, 0.42))):   # outer tone first, the hot core last
            c = _col(cname)
            sh = max(0.0, grow - gone * (1.0 + 0.25 * j))
            if sh <= 0.01:
                continue
            for a, dist, sz, late in lobes:
                C.circle(ctx, x + math.cos(a) * r * dist * scale * grow, y + math.sin(a) * r * dist * scale * grow, r * sz * scale * sh, c)
            C.circle(ctx, x, y, r * 0.62 * scale * sh, c)
    sparks(ctx, t, t0, x, y, n=debris, col=cols[1], speed=(r * 2.5, r * 5.5), spread=C.TAU, gravity=1700, dur=min(dur, 1.1), lw=r * 0.035, seed=seed + 1)


def firework(ctx, t, t0, x, y, r=300, col='accent', n=26, rise=420, dur=1.9, seed=1, core='paper'):
    """one firework that BURSTS at t0 over (x, y): the rocket climbs to it before, the stars fly out, hang, droop and go"""
    lead = 0.6
    if not (t0 - lead <= t < t0 + dur):
        return
    c, cc = _col(col), _col(core)
    rn = C.rnd(seed * 131 + 9)
    d = t - t0
    with C.bleed():
        if d < 0.3:                                        # the rocket: a thin tapering trail up to the burst, which
            k = C.out_cubic(C.lin(t, t0 - lead, t0))       # burns out while the stars are already flying
            left = 1 - C.smooth(C.lin(d, 0.0, 0.3))
            tail = max(0.0, k - 0.22 - 0.1 * (1 - k)) + 0.2 * (1 - left)
            sway = lambda u: 14 * (math.sin(u * 7 + seed) - math.sin(7 + seed))        # it bursts where it was sent
            pts = [(x + sway(u), y + rise * (1 - u)) for u in [tail + (k - tail) * j / 10 for j in range(11)]]
            for j in range(10):
                C.line(ctx, pts[j:j + 2], C.alpha(cc, 0.9 * left * (j + 1) / 11), 2 + 5 * (j + 1) / 11)
            if d < 0:
                return
        for i in range(n):
            a = (i + rn.uniform(-0.35, 0.35)) * C.TAU / n
            v = rn.uniform(0.72, 1.0) if i % 3 else rn.uniform(0.35, 0.55)      # every third star stays inside: a filled ball
            late = 0.0 if i % 3 else 3 * LAG                                    # ... and is a second shell, a moment later
            life = dur * rn.uniform(0.7, 1.0)
            tw = rn.uniform(0, C.TAU)

            def at(dd, a=a, v=v):
                dd = max(0.0, dd)
                q = 1 - math.exp(-3.4 * dd)                 # thrown hard, then it hangs
                return x + math.cos(a) * r * v * q, y + math.sin(a) * r * v * q + 120 * dd * dd

            k = (d - late) / life
            if k <= 0 or k >= 1:
                continue
            fade = (1 - C.smooth(C.lin(k, 0.55, 1.0))) * C.smooth(C.lin(d - late, 0.0, 0.1))
            flick = 0.75 + 0.25 * math.sin(d * 9 + tw) if k > 0.5 else 1.0
            for j in range(6):                             # a short tail of thinning dots
                px, py = at(d - late - j * 0.035)
                C.circle(ctx, px, py, max(0.5, (7 - j) * (1 - 0.5 * k)), C.alpha(c if j else cc, fade * flick * (1 - j / 7)))
        fl = C.smooth(C.lin(d, 0.0, 0.08)) * (1 - C.smooth(C.lin(d, 0.08, 0.4)))
        if fl > 0.01:                                      # the flash: light, so it has no edge
            R = r * 0.55 * (0.6 + fl)
            g = cairo.RadialGradient(x, y, 0, x, y, R)
            for u, al in ((0.0, 0.95), (0.25, 0.7), (0.6, 0.18), (1.0, 0.0)):
                g.add_color_stop_rgba(u, cc[0], cc[1], cc[2], al * fl)
            ctx.new_path(); ctx.arc(x, y, R, 0, C.TAU); ctx.set_source(g); ctx.fill()


def confetti(ctx, t, t0, x, y, n=60, cols=('primary', 'secondary', 'accent', 'paper'), speed=(500, 1500), angle=-math.pi / 2,
             spread=1.5, gravity=600, dur=3.0, size=(12, 26), seed=1):
    """a confetti cannon fired from (x, y): paper bits fly out one after another, then flutter down turning, each on its
    own way. Paper soon falls at one speed, gravity / 2.6 px a second (more gravity: heavier paper)"""
    if not _live(t, t0, dur):
        return
    d = t - t0
    rn = C.rnd(seed * 173 + 1)
    drag = 2.6
    with C.bleed():
        for i in range(n):
            a = angle + rn.uniform(-0.5, 0.5) * spread
            v = rn.uniform(*speed)
            s = rn.uniform(*size)
            ph, spin, flut = rn.uniform(0, C.TAU), rn.uniform(-5, 5), rn.uniform(2.5, 5.0)
            c = _col(cols[i % len(cols)])
            life = dur * rn.uniform(0.7, 1.0)
            e = d - 5 * LAG * rn.random()                   # the cannon empties over a few frames
            k, light = e / life, rn.random()
            if k <= 0 or k >= 1:
                continue
            q = (1 - math.exp(-drag * e)) / drag            # thrown against the air ...
            fall = gravity / drag * (e - q) * (0.7 + 0.6 * light)                # ... and falling through it
            px = x + math.cos(a) * v * q + 36 * math.sin(e * flut + ph) * C.smooth(C.lin(e, 0.3, 1.0))
            py = y + math.sin(a) * v * q + fall
            al = C.smooth(C.lin(e, 0.0, 0.08)) * (1 - C.smooth(C.lin(k, 0.75, 1.0)))
            with C.at(ctx, px, py, rot=ph + spin * e, sy=max(0.1, abs(math.cos(e * flut * 1.7 + ph)))):      # the flip is the flutter
                C.rect(ctx, -s / 2, -s * 0.3, s, s * 0.6, C.alpha(c, al), s * 0.12)


def splash(ctx, t, t0, x, y, w=260, h=260, col='secondary', n=12, dur=0.9, seed=1, core='paper'):
    """something drops into water at (x, y): the crown of drops is thrown up on the hit, the hole it left closes and sends
    up the column, and each of the two starts a ripple that runs out on the surface"""
    if not _live(t, t0, dur):
        return
    d = t - t0
    c = _col(col)
    rn = C.rnd(seed * 211 + 7)
    with C.bleed():
        for late in (0.0, 0.3 * dur, 0.52 * dur):           # ripples: flat ovals on the surface, one for each event
            k = C.lin(d, late, dur)
            if 0 < k < 1:
                ctx.save(); ctx.translate(x, y); ctx.scale(1, 0.22)
                ctx.new_path(); ctx.arc(0, 0, w * (0.25 + 0.9 * C.out_cubic(k)), 0, C.TAU); ctx.restore()
                C.stroke(ctx, C.alpha(c, (1 - C.smooth(k)) * C.smooth(C.lin(k, 0, 0.15))), max(1.0, 9 * (1 - k)))
        g = 2 * h / (dur * 0.42) ** 2                       # so the highest drop tops out at h
        for i in range(n):
            u = (i + 0.5) / n * 2 - 1 + rn.uniform(-0.06, 0.06)
            vx = u * w * 1.5
            vy = -g * dur * 0.42 * (1 - 0.45 * abs(u)) * rn.uniform(0.8, 1.0)
            px, py = x + u * w * 0.2 + vx * d, y + vy * d + 0.5 * g * d * d        # from the rim of the hole
            big = rn.uniform(9, 17)
            if py > y + 6:
                continue
            ang = math.atan2(vy + g * d, vx)
            s = big * C.smooth(C.lin(d, 0.0, 0.08)) * (1 - 0.5 * C.lin(d, 0, dur)) * C.smooth(C.lin(y + 6 - py, 0.0, 24))
            with C.at(ctx, px, py, rot=ang):                # a drop, stretched along its way
                C.oval(ctx, 0, 0, s * 1.5, s * 0.8); C.fill(ctx, c)
        col_k = math.sin(math.pi * C.lin(d, 0.14 * dur, 0.72 * dur)) ** 0.8     # the column in the middle, after the crown
        if col_k > 0.01:
            top, foot, neck = y - h * 0.75 * col_k, w * 0.1 * C.smooth(C.clamp(col_k * 2)), 6 * C.smooth(C.clamp(col_k * 3))
            ctx.new_path(); ctx.move_to(x - foot, y)
            ctx.curve_to(x - foot * 0.35, y - h * 0.06 * col_k, x - neck, y - h * 0.3 * col_k, x - neck, top)
            ctx.line_to(x + neck, top)
            ctx.curve_to(x + neck, y - h * 0.3 * col_k, x + foot * 0.35, y - h * 0.06 * col_k, x + foot, y)
            ctx.close_path(); C.fill(ctx, c)
        up = C.lin(d, 0.14 * dur + 2 * LAG, 0.8 * dur)      # the drop it pinches off: up last, and down after it
        if 0 < up < 1:
            lift = math.sin(math.pi * up) ** 0.8
            C.circle(ctx, x, y - h * 0.86 * lift, 15 * C.smooth(C.clamp(lift * 3)), _col(core))


def arc(ctx, t, a, b, col='accent', lw=7, amp=0.16, seed=1, strands=2, core='paper', k=1.0):
    """electricity held between two points: jagged strands that crawl and reroute smoothly, with a halo. k fades it in or out"""
    if k <= 0.01:
        return
    c, cc = _col(col), _col(core)
    L = math.hypot(b[0] - a[0], b[1] - a[1]) or 1.0
    nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
    with C.bleed():
        for s in range(strands):
            pts = []
            n = 14
            for i in range(n + 1):
                u = i / n
                env = math.sin(math.pi * u)                 # pinned at both ends
                off = C.noise1(u * 5 + t * 2.2, seed * 31 + s) * 1.7 + C.noise1(u * 17 - t * 5.0, seed * 57 + s) * 0.75     # either side
                o = off * amp * L * env * (1.0 if s == 0 else 1.6)
                pts.append((C.mix(a[0], b[0], u) + nx * o, C.mix(a[1], b[1], u) + ny * o))
            ctx.new_path(); ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            if s == 0:
                _halo(ctx, C.alpha(c, k), lw, glow=3.4)
                ctx.new_path(); ctx.move_to(*pts[0])
                for p in pts[1:]:
                    ctx.line_to(*p)
                C.stroke(ctx, C.alpha(cc, k), lw * 0.4)
            else:
                C.stroke(ctx, C.alpha(c, 0.55 * k), lw * 0.45)
        for p in (a, b):
            C.circle(ctx, p[0], p[1], lw * 1.5, C.alpha(cc, k))


def bubbles(ctx, t, x, y, w=200, rise=700, col='paper', rate=5.0, life=3.2, size=(8, 30), seed=1, a=0.8, sway=26):
    """bubbles leaving a place (a drink, a pot, a diver): outlines with a highlight that rise, wobble and are gone at the top"""
    c = _col(col)
    with C.bleed():
        for i in _births(t, rate, life):
            rn = C.rnd(seed * 4099 + i)
            k = (t - i / rate) / life
            r = rn.uniform(*size)
            px = x + rn.uniform(-0.5, 0.5) * w + sway * math.sin(t * rn.uniform(1.5, 3.0) + rn.uniform(0, 9)) * k
            py = y - rise * k ** 1.15 * (0.6 + 0.4 * r / size[1])
            s = r * C.out_cubic(C.lin(k, 0.0, 0.1))
            al = a * (1 - C.smooth(C.lin(k, 0.8, 1.0)))
            ctx.new_path(); ctx.arc(px, py, s, 0, C.TAU)
            C.stroke(ctx, C.alpha(c, al), max(1.5, s * 0.14))
            ctx.new_path(); ctx.arc(px, py, s * 0.62, math.pi * 1.1, math.pi * 1.45)
            C.stroke(ctx, C.alpha(c, al * 0.9), max(1.2, s * 0.12))


EMOTES = ('exclaim', 'question', 'heart', 'anger', 'sweat', 'zzz', 'note', 'idea', 'dizzy', 'shock')


def _mark(ctx, kind, s, c, c2, d, g):
    """draw one emote mark about (0, 0), s = its size; d = seconds since it landed (for the small life inside it);
    g(j) = how far a part that comes in j steps after the first one has grown (0..1, a little past 1 on the way)"""
    if kind == 'exclaim':                                  # the bar drops in, the dot pops out under it
        with C.at(ctx, 0, s * 0.16, sx=g(0), sy=g(0)):
            C.poly(ctx, [(-s * 0.14, -s * 0.66), (s * 0.14, -s * 0.66), (s * 0.07, 0), (-s * 0.07, 0)]); C.fill(ctx, c)
        C.circle(ctx, 0, s * 0.4, s * 0.11 * g(2), c)
    elif kind == 'question':
        with C.at(ctx, 0, s * 0.14, scale=g(0), rot=-0.5 * (1 - g(0))):
            ctx.new_path(); ctx.arc(0, -s * 0.36, s * 0.24, math.pi, math.pi * 2.5)
            ctx.line_to(0, 0)
            C.stroke(ctx, c, s * 0.15)
        C.circle(ctx, 0, s * 0.4, s * 0.1 * g(2), c)
    elif kind == 'heart':
        b = 1 + 0.08 * math.sin(d * 5.0)
        C.heart_path(ctx, 0, 0, s * 0.5 * b * g(0)); C.fill(ctx, c)
    elif kind == 'anger':                                  # the four-cornered vein: the corners spring out in turn
        for q in range(4):
            k = g(q * 0.8)
            with C.at(ctx, 0, 0, rot=q * math.pi / 2, scale=k):
                ctx.new_path(); ctx.arc(s * 0.36, s * 0.36, s * 0.24, math.pi, math.pi * 1.5)
                C.stroke(ctx, c, s * 0.13)
    elif kind == 'sweat':
        for j, (ox, oy, sz) in enumerate(((-0.2, -0.1, 0.34), (0.22, 0.12, 0.26))):
            fall = s * 0.12 * C.smooth(C.clamp(d * 0.8 - j * 0.2))
            px, py, r = s * ox, s * oy + fall, s * sz
            with C.at(ctx, px, py - r * 1.25, scale=g(j * 3)):          # it swells from its tip, as a drop does
                ctx.new_path(); ctx.move_to(0, 0); ctx.curve_to(r * 0.9, r * 1.15, r * 0.75, r * 2.0, 0, r * 2.0)
                ctx.curve_to(-r * 0.75, r * 2.0, -r * 0.9, r * 1.15, 0, 0)
                C.fill(ctx, c)
    elif kind == 'zzz':                                    # one z on the hit, the next two rise out of it
        for j in range(3):
            u = C.clamp(g(j * 6))
            z = s * (0.2 + 0.11 * j) * (0.4 + 0.6 * u)
            px, py = -s * 0.42 + (j - (1 - u) * 0.6) * s * 0.36, s * 0.38 - (j - (1 - u) * 0.6) * s * 0.41
            C.line(ctx, [(px - z / 2, py - z / 2), (px + z / 2, py - z / 2), (px - z / 2, py + z / 2), (px + z / 2, py + z / 2)], C.alpha(c, C.smooth(u)), s * 0.075)
    elif kind == 'note':
        sway = 0.12 * math.sin(d * 3.0) - 0.45 * (1 - g(1.5))           # the head lands, the flag swings after it
        with C.at(ctx, 0, s * 0.3, rot=sway, scale=g(0)):
            for ox in (-s * 0.22, s * 0.3):
                with C.at(ctx, ox, 0, rot=-0.4):
                    C.oval(ctx, 0, 0, s * 0.17, s * 0.12); C.fill(ctx, c)
            C.line(ctx, [(-s * 0.08, -s * 0.02), (-s * 0.08, -s * 0.66), (s * 0.44, -s * 0.76), (s * 0.44, -s * 0.02)], c, s * 0.08)
            C.line(ctx, [(-s * 0.08, -s * 0.5), (s * 0.44, -s * 0.6)], c, s * 0.08)
    elif kind == 'idea':                                   # a bulb, and its rays once it is lit
        with C.at(ctx, 0, s * 0.24, scale=g(0)):
            C.circle(ctx, 0, -s * 0.32, s * 0.26, c)
            C.rect(ctx, -s * 0.13, -s * 0.1, s * 0.26, s * 0.2, c2, s * 0.05)
        for j in range(5):
            a = math.pi + (j + 0.5) * math.pi / 5
            k = g(2.5 + abs(j - 2) * 0.8)
            if k <= 0.02:
                continue
            far = 0.36 + (0.17 + 0.06 * math.sin(d * 4.0 + j)) * k
            C.line(ctx, [(math.cos(a) * s * 0.36, -s * 0.08 + math.sin(a) * s * 0.36), (math.cos(a) * s * far, -s * 0.08 + math.sin(a) * s * far)], c,
                   s * 0.06 * C.clamp(k * 1.5))
    elif kind == 'dizzy':                                  # stars going round on a flat ring
        for j in range(3):
            a = d * 2.4 + j * C.TAU / 3
            sc = (0.75 + 0.25 * math.sin(a)) * g(j * 1.5)
            C.star_path(ctx, math.cos(a) * s * 0.5, math.sin(a) * s * 0.16, s * 0.17 * sc, s * 0.08 * sc, 5, rot=a); C.fill(ctx, c)
    elif kind == 'shock':                                  # short lines springing up off the head, the middle one first
        for j in range(5):
            a = -math.pi / 2 + (j - 2) * 0.42
            k = g(abs(j - 2) * 1.2)
            if k <= 0.02:
                continue
            near, far = 0.3, 0.3 + 0.48 * k
            C.line(ctx, [(math.cos(a) * s * near, s * 0.4 + math.sin(a) * s * near), (math.cos(a) * s * far, s * 0.4 + math.sin(a) * s * far)], c,
                   s * 0.08 * C.clamp(k * 1.5))


def emote(ctx, t, t0, x, y, kind='exclaim', size=90, col='accent', hold=1.0, col2='paper', rot=0.0):
    """the mark over a head that says what it feels (EMOTES): its main part lands ON t0 and the rest of it follows a few
    frames later (the dot under the bar, the rays round the bulb), it lives a little for `hold`, and shrinks away.
    (x, y) is the middle of the mark: put it up and to the side of the head"""
    assert kind in EMOTES, f'emote {kind!r}: one of {EMOTES}'
    t_in, t_out = max(0.25, C.MIN_EASE), max(0.25, C.MIN_EASE)
    if not (t0 - t_in < t < t0 + hold + t_out):
        return
    left = 1 - C.in_cubic(C.lin(t, t0 + hold, t0 + hold + t_out))
    if left <= 0.01:
        return
    lift = 14 * (1 - C.out_cubic(C.lin(t, t0 - t_in, t0)))

    def grown(j):
        return C.out_back(C.lin(t, t0 - t_in + j * LAG, t0 + j * LAG), 2.0)

    with C.bleed():
        with C.at(ctx, x, y + lift, scale=left, rot=rot):
            _mark(ctx, kind, size, _col(col), _col(col2), max(0.0, t - t0), grown)


# ---------- the check: python -m motionkit.vfx --check ----------
def cases():
    """[(name, draw(ctx, t), first second, last second)] of every effect in this file, for the check and its sheet"""
    x, y = C.W / 2, C.H / 2
    box = (C.W * 0.3, C.H * 0.3, C.W * 0.4, C.H * 0.4)
    one = [('ring', ring, {}), ('rays', rays, {}), ('pop', pop, {}), ('sparks', sparks, {}), ('puffs', puffs, {}), ('dust', dust, {}),
           ('impact_star', impact_star, {'inner': 'paper'}), ('glint', glint, {}), ('explosion', explosion, {}),
           ('firework', firework, {}), ('confetti', confetti, {}), ('splash', splash, {})]
    out = [(n, lambda ctx, t, fn=fn, kw=kw: fn(ctx, t, 1.0, x, y, **kw), 0.2, 4.4) for n, fn, kw in one]
    out += [(f'emote {k}', lambda ctx, t, k=k: emote(ctx, t, 1.0, x, y, k, size=160), 0.6, 2.4) for k in EMOTES]
    glide = lambda s: (C.W * 0.2 + C.W * 0.6 * C.inout(C.lin(s, 0.5, 1.5)), y)
    out += [('bolt', lambda ctx, t: bolt(ctx, t, 1.0, (x - 300, y - 400), (x + 200, y + 400)), 0.8, 2.0),
            ('swoosh', lambda ctx, t: swoosh(ctx, t, 1.0, x, y, 300, -2.0, 1.0), 0.8, 1.8),
            ('ribbon', lambda ctx, t: ribbon(ctx, glide, t), 0.0, 2.4),
            ('smoke', lambda ctx, t: smoke(ctx, t, x, C.H * 0.8), 0.0, 2.0),
            ('fire', lambda ctx, t: fire(ctx, t, x, C.H * 0.8), 0.0, 2.0),
            ('embers', lambda ctx, t: embers(ctx, t, x, C.H * 0.8), 0.0, 2.0),
            ('bubbles', lambda ctx, t: bubbles(ctx, t, x, C.H * 0.8), 0.0, 2.0),
            ('arc', lambda ctx, t: arc(ctx, t, (x - 300, y), (x + 300, y)), 0.0, 2.0),
            ('rain', lambda ctx, t: rain(ctx, t, ground=C.H * 0.9), 0.0, 1.5),
            ('snow', lambda ctx, t: snow(ctx, t), 0.0, 1.5),
            ('streaks', lambda ctx, t: streaks(ctx, t), 0.0, 1.5),
            ('rain in a box', lambda ctx, t: rain(ctx, t, box=box), 0.0, 1.5),
            ('snow in a box', lambda ctx, t: snow(ctx, t, box=box), 0.0, 1.5),
            ('streaks in a box', lambda ctx, t: streaks(ctx, t, box=box), 0.0, 1.5)]
    return out


def boxed_problems(shrink=0):
    """effects given a box that draw outside it: [(name, px of ink outside)]. shrink > 0 asks for a smaller box than the
    one they were given (the self-test)"""
    from . import steady
    box = (C.W * 0.3, C.H * 0.3, C.W * 0.4, C.H * 0.4)
    out = []
    for name, fn, _, _ in cases():
        if not name.endswith('in a box'):
            continue
        worst = 0.0
        for t in (0.3, 0.9, 1.4):
            a = steady.ink(fn, t, 0.5)
            x0, y0 = int((box[0] + shrink) * 0.5) - 1, int((box[1] + shrink) * 0.5) - 1
            x1, y1 = int((box[0] + box[2] - shrink) * 0.5) + 2, int((box[1] + box[3] - shrink) * 0.5) + 2
            a[y0:y1, x0:x1] = 0
            worst = max(worst, float(a.sum()) * 4)
        if worst > 1:
            out.append((name, round(worst)))
    return out


def arc_lean(shift=0.0):
    """electricity that bows to one side of the line it runs along: how far its middle strays, as a share of its swing
    (0 = as often on one side as the other). shift bends it on purpose (the self-test)"""
    import numpy as np
    from . import steady
    y = C.H / 2
    ups = []
    for i in range(24):
        a = steady.ink(lambda ctx, t: arc(ctx, t, (C.W * 0.25, y), (C.W * 0.75, y), strands=1), i * 0.9, 0.25)
        rows = np.arange(a.shape[0]) / 0.25 - y
        ups.append(float((a.sum(axis=1) * rows).sum() / max(a.sum(), 1e-6)) + shift)
    ups = np.array(ups)
    return abs(float(ups.mean())) / max(1e-6, float(np.abs(ups - ups.mean()).mean()) * 3)


def check(verbose=True):
    """every effect: nothing turns up or goes missing in one frame, a boxed effect stays in its box, electricity runs on
    both sides of its line. Each question is tried on a planted fault first. Returns the problems, as lines"""
    from . import steady
    bad = []
    planted = steady.blobs(lambda ctx, t: C.circle(ctx, C.W / 2, C.H / 2, 60, _col('accent')) if t < 1 else None, 0.5, 1.5)
    if not planted or not boxed_problems(80) or arc_lean(120) < 0.5:
        bad.append('vfx: the check does not see its own planted faults')
    n = 0
    for name, fn, t0, t1 in cases():
        n += 1
        for t, x, y, share in steady.blobs(fn, t0, t1)[:1]:
            bad.append(f'{name}: at {t:.2f} s a piece at ({x:.0f}, {y:.0f}) turns up or goes in one frame, {share:.0%} of its size')
    bad += [f'{name}: {px} px of ink outside its box' for name, px in boxed_problems()]
    if arc_lean() > 0.5:
        bad.append('arc: the electricity bows to one side of its line')
    if verbose:
        print('\n'.join('  ' + b for b in bad) + ('\n' if bad else '') + f'vfx: {n} effects, {len(bad)} problem{"" if len(bad) == 1 else "s"}')
    return bad


if __name__ == '__main__':
    import os
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    sys.exit(1 if check() else 0)
