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

Rules they keep (docs/RULES.md, Motion): a one-shot grows from nothing on its hit and eases away, so nothing pops;
the same seed draws the same pixels; nothing bounces or loops. Colours are brand names. Everything is drawn under
`bleed()`: an effect may cross the screen edge.
"""
import math
import cairo
from . import core as C
from . import style


def _col(c):
    return style.CURRENT.col(c)


def _live(t, t0, dur):
    return t0 <= t < t0 + dur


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
    w = lw * (1 - k) ** 1.4
    if w < 0.3:
        return
    with C.bleed():
        ctx.new_path()
        ctx.arc(x, y, r0 + (r - r0) * C.out_cubic(k), 0, C.TAU)
        C.stroke(ctx, _col(col), w, cap_round=False)


def rays(ctx, t, t0, x, y, r0=60, r1=300, n=10, col='paper', lw=10, dur=0.5, seed=1, rot=0.0):
    """short lines thrown outward from an impact: each leaves r0, stretches, and its tail catches up at r1"""
    if not _live(t, t0, dur):
        return
    k = C.lin(t, t0, t0 + dur)
    rn = C.rnd(seed * 37 + 5)
    c = _col(col)
    with C.bleed():
        for i in range(n):
            a = rot + (i + rn.uniform(-0.25, 0.25)) * C.TAU / n
            reach = rn.uniform(0.75, 1.0)
            head = r0 + (r1 - r0) * reach * C.out_cubic(k)
            tail = r0 + (r1 - r0) * reach * C.out_cubic(C.lin(k, 0.3, 1.0))
            if head - tail < 1:
                continue
            ca, sa = math.cos(a), math.sin(a)
            C.line(ctx, [(x + ca * tail, y + sa * tail), (x + ca * head, y + sa * head)], c, lw * (1 - 0.6 * k))


def pop(ctx, t, t0, x, y, r=260, cols=('accent', 'primary', 'paper'), n=8, dur=0.6, seed=1):
    """the classic shape burst: a ring, a round of rays and a round of dots, each in its own colour"""
    if not _live(t, t0, dur):
        return
    ring(ctx, t, t0, x, y, r * 0.8, cols[2 % len(cols)], lw=r * 0.07, dur=dur * 0.85)
    rays(ctx, t, t0, x, y, r * 0.3, r, n, cols[0], lw=r * 0.04, dur=dur * 0.8, seed=seed)
    k = C.lin(t, t0, t0 + dur)
    c = _col(cols[1 % len(cols)])
    with C.bleed():
        for i in range(n):
            a = (i + 0.5) * C.TAU / n
            d = r * (0.35 + 0.75 * C.out_cubic(k))
            s = r * 0.055 * (1 - C.in_cubic(C.lin(k, 0.35, 1.0)))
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
            life = dur * rn.uniform(0.55, 1.0)
            k = d / life
            if k >= 1:
                continue
            w = lw * rn.uniform(0.6, 1.0) * (1 - k) ** 0.8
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
            if k <= 0 or k >= 1:
                continue
            d = reach * rn.uniform(0.5, 1.0) * C.out_cubic(k)
            s = r * rn.uniform(0.55, 1.0) * C.out_cubic(C.lin(k, 0.0, 0.3)) * (1 - C.in_cubic(C.lin(k, 0.35, 1.0)))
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
        if inner is not None:
            C.poly(ctx, [(px * 0.78, py * 0.78) for px, py in pts]); C.fill(ctx, _col(inner))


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


def swoosh(ctx, t, t0, x, y, r, a0, a1, col='paper', lw=22, dur=0.4):
    """the arc a fast swing leaves in the air: it draws from angle a0 to a1 round (x, y), and its tail follows"""
    if not _live(t, t0, dur):
        return
    k = C.lin(t, t0, t0 + dur)
    head = C.out_cubic(C.lin(k, 0.0, 0.6))
    tail = C.inout(C.lin(k, 0.25, 1.0))
    if head - tail < 0.004:
        return
    c = _col(col)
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
    """slanted rain over the whole picture (or box). ground = y of a floor line: drops end there in small splashes"""
    x, y, w, h = box if box is not None else (-120, -160, C.W + 240, C.H + 320)
    floor = ground if ground is not None else y + h
    rn = C.rnd(seed * 311 + 17)
    c = _col(col)
    with C.bleed():
        for i in range(n):
            x0, y0 = rn.uniform(0, w), rn.uniform(0, h)
            v = speed * rn.uniform(0.75, 1.15)
            L = rn.uniform(*length)
            al = a * rn.uniform(0.45, 1.0)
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
    """snow in three depths: small slow flakes far away, large quick ones near, each swaying as it falls"""
    x, y, w, h = box if box is not None else (-80, -80, C.W + 160, C.H + 160)
    rn = C.rnd(seed * 733 + 5)
    c = _col(col)
    with C.bleed():
        for i in range(n):
            x0, y0, d, ph = rn.uniform(0, w), rn.uniform(0, h), rn.random() ** 1.6, rn.uniform(0, 30)
            s = size[0] + (size[1] - size[0]) * d
            v = speed[0] + (speed[1] - speed[0]) * d
            py = y + (y0 + v * t) % h
            px = x + (x0 + sway * (0.4 + d) * C.noise1(t * 0.35 + ph, seed)) % w
            C.circle(ctx, px, py, s, C.alpha(c, a * (0.45 + 0.55 * d)))


def streaks(ctx, t, n=16, col='paper', angle=0.0, speed=2600, length=(260, 720), lw=(3, 10), seed=1, a=0.55, box=None):
    """wind or speed lines rushing across the picture along `angle` (0 = to the right): the world going past"""
    x, y, w, h = box if box is not None else (0, 0, C.W, C.H)
    cx, cy = x + w / 2, y + h / 2
    R = math.hypot(w, h) / 2
    rn = C.rnd(seed * 199 + 31)
    c = _col(col)
    ca, sa = math.cos(angle), math.sin(angle)
    with C.bleed():
        for i in range(n):
            off = rn.uniform(-1, 1) * R
            L = rn.uniform(*length)
            v = speed * rn.uniform(0.7, 1.2)
            span = 2 * R + L + rn.uniform(200, 1400)                    # a gap before it comes round again
            u = (rn.uniform(0, span) + v * t) % span - R - L
            w0 = rn.uniform(*lw)
            ax, ay = cx + ca * u - sa * off, cy + sa * u + ca * off
            g = cairo.LinearGradient(ax, ay, ax + ca * L, ay + sa * L)   # a soft tail, a full head
            g.add_color_stop_rgba(0, c[0], c[1], c[2], 0)
            g.add_color_stop_rgba(1, c[0], c[1], c[2], c[3] * a)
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
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < 2:
        return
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
