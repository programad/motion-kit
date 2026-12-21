"""Ambient motion: the world never stands still. Each helper is ONE moving group, a pure function of (t, seed).

The rule (docs/RULES.md, Motion): no stretch of a film longer than 1.5 s where nothing moves (`render --check`
measures it). A drifting backdrop alone is often too slow to count. Add two or three of these groups to a shot,
each on its own speed, so they never move together:

    amb.specks(ctx, t, 30, seed=2)                         # dust in the light, drifting up
    amb.twinkles(ctx, t, 14, seed=3, col='accent')         # four-point glints that fade in and out
    amb.grass(ctx, t, 0, C.W, 900, 60, seed=4)             # blades rooted on a line, swaying in the wind
    amb.pack(ctx, t, 'air', seed=1)                        # three groups in one call: air, night, outdoor, office

Nothing here bounces on the beat or loops on a short period: positions come from smooth noise and slow drift, and
a thing that drifts off one edge comes back at the other (a field that is endless, not a loop). Everything is
drawn under `bleed()`, so it may cross the screen edge. `box` = (x, y, w, h) is the area a group fills (default:
the screen plus a margin, so a camera move does not show where the field ends). Colours are brand names.
"""
import math
import cairo
from . import core as C
from . import style


def _col(c):
    return style.CURRENT.col(c)


def _box(box, margin=80):
    return box if box is not None else (-margin, -margin, C.W + 2 * margin, C.H + 2 * margin)


def _wrap(v, lo, span):
    return lo + (v - lo) % span


def specks(ctx, t, n=30, seed=1, col='paper', box=None, size=(2.5, 7), speed=(8, 30), alpha=(0.25, 0.6), up=True):
    """dust or pollen: small dots drifting slowly (up by default) with a little sideways meander"""
    x, y, w, h = _box(box)
    r = C.rnd(seed * 101 + 7)
    c = _col(col)
    with C.bleed():
        for i in range(math.ceil(n)):
            x0, y0 = r.uniform(0, w), r.uniform(0, h)
            v = r.uniform(*speed) * (-1 if up else 1)
            s, a = r.uniform(*size), r.uniform(*alpha)
            px = _wrap(x + x0 + 24 * C.noise1(t * 0.25 + i * 1.7, seed), x, w)
            py = _wrap(y + y0 + v * t, y, h)
            C.circle(ctx, px, py, s, C.alpha(c, min(1.0, n - i) * a * (0.75 + 0.25 * C.noise1(t * 0.6 + i, seed + 5))))


def _sparkle(ctx, x, y, r, c):
    ctx.new_path()
    k = r * 0.16
    ctx.move_to(x, y - r); ctx.curve_to(x + k, y - k, x + k, y - k, x + r, y)
    ctx.curve_to(x + k, y + k, x + k, y + k, x, y + r)
    ctx.curve_to(x - k, y + k, x - k, y + k, x - r, y)
    ctx.curve_to(x - k, y - k, x - k, y - k, x, y - r)
    ctx.close_path()
    C.fill(ctx, c)


def twinkles(ctx, t, n=14, seed=1, col='paper', box=None, size=(6, 16), period=(1.6, 3.6)):
    """four-point glints that swell and fade, each on its own period and phase (never together)"""
    x, y, w, h = _box(box, 0)
    r = C.rnd(seed * 131 + 3)
    c = _col(col)
    with C.bleed():
        for i in range(math.ceil(n)):
            px, py = x + r.uniform(0, w), y + r.uniform(0, h)
            p, ph, s = r.uniform(*period), r.uniform(0, 1), r.uniform(*size)
            k = max(0.0, math.sin(C.TAU * (t / p + ph))) ** 2
            if k > 0.02:
                _sparkle(ctx, px, py, s * (0.4 + 0.6 * k), C.alpha(c, k * min(1.0, n - i)))


def bokeh(ctx, t, n=10, seed=1, col='paper', box=None, r=(30, 90), alpha=0.12, speed=10):
    """big soft discs of out-of-focus light, drifting very slowly: a near layer for depth"""
    x, y, w, h = _box(box, 120)
    rr = C.rnd(seed * 151 + 11)
    c = _col(col)
    with C.bleed():
        for i in range(math.ceil(n)):
            x0, y0, rad = rr.uniform(0, w), rr.uniform(0, h), rr.uniform(*r)
            vx, vy = rr.uniform(-speed, speed), rr.uniform(-speed, speed) * 0.6
            px = _wrap(x + x0 + vx * t + 30 * C.noise1(t * 0.1 + i, seed), x, w)
            py = _wrap(y + y0 + vy * t, y, h)
            a = min(1.0, n - i) * alpha * (0.7 + 0.3 * C.noise1(t * 0.3 + i * 2.1, seed + 9))
            g = cairo.RadialGradient(px, py, 0, px, py, rad)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
            g.add_color_stop_rgba(0.7, c[0], c[1], c[2], a * 0.8)
            g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.new_path(); ctx.arc(px, py, rad, 0, C.TAU); ctx.set_source(g); ctx.fill()


def cloud(ctx, x, y, s, col='paper', seed=1, t=0.0):
    """one puffy cloud, about 1.5 s wide, its flat base at y + s / 4: a row of puffs, tallest near the middle, all standing on
    the base (none hangs under it), in one flat colour that may be see-through; each swells and shrinks a hair with t"""
    r = C.rnd(seed * 97 + 3)
    base, top = y + 0.25 * s, r.uniform(-0.25, 0.25)              # where along the base the tallest puff stands
    puffs = []
    for j in range(5):
        u = -1 + 0.5 * j + r.uniform(-0.1, 0.1) * (0 < j < 4)
        pr = s * (0.17 + 0.22 * math.exp(-((u - top) / 0.55) ** 2)) * r.uniform(0.88, 1.12)
        puffs.append((u * 0.56 * s, pr * (1 + 0.035 * C.wob(t, 0.09, seed * 7.3 + j * 1.9))))
    ctx.new_path()
    for dx, pr in puffs:
        ctx.new_sub_path(); ctx.arc(x + dx, base - pr, pr, 0, C.TAU)
    (x0, r0), (x1, r1) = puffs[0], puffs[-1]
    ctx.new_sub_path(); ctx.rectangle(x + x0, base - min(r0, r1), x1 - x0, min(r0, r1))
    C.fill(ctx, _col(col))


def clouds(ctx, t, n=4, seed=1, col='paper', y=(120, 380), size=(140, 260), speed=(8, 22), alpha=1.0):
    """puffy clouds sailing slowly sideways across a band of the sky (y = top and bottom of the band)"""
    r = C.rnd(seed * 171 + 5)
    c = C.alpha(_col(col), alpha)
    span = C.W + 2 * 400
    with C.bleed():
        for i in range(n):
            s = r.uniform(*size)
            cy = r.uniform(*y)
            cx = _wrap(r.uniform(0, span) + r.uniform(*speed) * t, -400, span)
            cloud(ctx, cx, cy, s, c, seed * 31 + i, t)


def crescent(ctx, x, y, r, col='paper', full=0.35, tilt=-0.35):
    """a crescent moon cut as one shape (full 0 a sliver .. 1 a whole disc), so it can fade in over any sky: a disc covered by
    a second one in the sky's colour shows as a grey ball while it fades"""
    b = 1 - 2 * C.clamp(full)                                      # the inner edge: a half ellipse, bulging in or out
    with C.at(ctx, x, y, rot=tilt):
        ctx.new_path(); ctx.arc(0, 0, r, -math.pi / 2, math.pi / 2)
        ctx.save(); ctx.scale(b if abs(b) > 1e-3 else 1e-3, 1)
        (ctx.arc_negative if b > 0 else ctx.arc)(0, 0, r, math.pi / 2, -math.pi / 2 if b > 0 else 1.5 * math.pi)
        ctx.restore(); ctx.close_path()
        C.fill(ctx, _col(col))


def grass(ctx, t, x0, x1, y, n=60, h=(40, 90), seed=1, col='secondary', wind=0.22, lw=7):
    """blades rooted on a line from x0 to x1 at y; the tips sway in a gust that travels along the row"""
    r = C.rnd(seed * 191 + 13)
    base = _col(col)
    with C.bleed():
        for i in range(n):
            bx = x0 + (x1 - x0) * (i + r.uniform(-0.4, 0.4)) / max(1, n - 1)
            bh = r.uniform(*h)
            lean = r.uniform(-0.15, 0.15) + wind * C.noise1(t * 0.5 - bx / 600, seed)
            tx, ty = bx + math.sin(lean) * bh, y - math.cos(lean) * bh
            mx, my = bx + math.sin(lean * 0.4) * bh * 0.55, y - bh * 0.55
            ctx.new_path(); ctx.move_to(bx, y); ctx.curve_to(mx, my, mx, my, tx, ty)
            C.stroke(ctx, C.shade(base, r.uniform(-0.25, 0.1)), lw * r.uniform(0.7, 1.1))


def rays(ctx, t, x, y, n=7, col='paper', length=1600, width=0.08, alpha=0.10, seed=1):
    """light shafts fanning down from (x, y), turning and breathing slowly (a window, a lamp, the sun)"""
    r = C.rnd(seed * 211 + 17)
    c = _col(col)
    with C.bleed():
        for i in range(n):
            a0 = math.pi / 2 + r.uniform(-0.6, 0.6) + 0.05 * C.noise1(t * 0.15 + i, seed)
            wa = width * r.uniform(0.5, 1.3)
            k = alpha * (0.55 + 0.45 * C.noise1(t * 0.35 + i * 1.3, seed + 2))
            C.poly(ctx, [(x, y), (x + length * math.cos(a0 - wa), y + length * math.sin(a0 - wa)),
                         (x + length * math.cos(a0 + wa), y + length * math.sin(a0 + wa))])
            C.fill(ctx, C.alpha(c, max(0.0, k)))


def floaters(ctx, t, n=8, seed=1, cols=('primary', 'secondary', 'accent'), box=None, size=(10, 22), speed=(10, 26)):
    """small loose shapes (rings, plus signs, dots) that drift and turn slowly: graphic confetti that never lands"""
    x, y, w, h = _box(box)
    r = C.rnd(seed * 233 + 19)
    with C.bleed():
        for i in range(n):
            x0, y0, s = r.uniform(0, w), r.uniform(0, h), r.uniform(*size)
            vx, vy, spin = r.uniform(*speed) * r.choice((-1, 1)), r.uniform(*speed) * r.choice((-1, 1)) * 0.5, r.uniform(-0.6, 0.6)
            c = _col(cols[i % len(cols)])
            px = _wrap(x + x0 + vx * t, x, w)
            py = _wrap(y + y0 + vy * t + 18 * C.noise1(t * 0.2 + i, seed), y, h)
            kind = i % 3
            with C.at(ctx, px, py, rot=spin * t + i):
                if kind == 0:
                    ctx.new_path(); ctx.arc(0, 0, s, 0, C.TAU); C.stroke(ctx, c, s * 0.35)
                elif kind == 1:
                    C.rect(ctx, -s, -s * 0.2, 2 * s, s * 0.4, c, s * 0.2); C.rect(ctx, -s * 0.2, -s, s * 0.4, 2 * s, c, s * 0.2)
                else:
                    C.circle(ctx, 0, 0, s * 0.6, c)


def blink_lights(ctx, t, pts, col='accent', r=8, seed=1, period=(0.8, 2.4)):
    """small lights at the given points that switch on and off softly, each on its own period (a server rack, a
    city at night, a control panel). The fade takes a quarter of the period, never one frame."""
    rr = C.rnd(seed * 257 + 23)
    c = _col(col)
    for i, (px, py) in enumerate(pts):
        p, ph = rr.uniform(*period), rr.uniform(0, 1)
        k = C.smooth(0.5 + 2 * math.sin(C.TAU * (t / p + ph)))
        C.circle(ctx, px, py, r * 1.9, C.alpha(c, 0.18 * k))
        C.circle(ctx, px, py, r, C.alpha(c, 0.25 + 0.75 * k))


PACKS = {
    'air': lambda ctx, t, s: (specks(ctx, t, 26, s, 'paper'), floaters(ctx, t, 6, s + 1), bokeh(ctx, t, 6, s + 2, 'paper')),
    'night': lambda ctx, t, s: (twinkles(ctx, t, 22, s, 'paper', box=(0, 0, C.W, C.H * 0.6)), specks(ctx, t, 18, s + 1, 'accent', alpha=(0.15, 0.4)),
                                bokeh(ctx, t, 5, s + 2, 'soft', alpha=0.08)),
    'outdoor': lambda ctx, t, s: (clouds(ctx, t, 4, s, 'paper'), specks(ctx, t, 16, s + 1, 'paper', up=False, alpha=(0.2, 0.45)),
                                  twinkles(ctx, t, 6, s + 2, 'paper', box=(0, 0, C.W, C.H * 0.4))),
    'office': lambda ctx, t, s: (rays(ctx, t, C.W * 0.15, -60, 6, 'paper', seed=s), specks(ctx, t, 22, s + 1, 'paper', size=(2, 4.5)),
                                 bokeh(ctx, t, 4, s + 2, 'paper', alpha=0.07)),
}


def pack(ctx, t, kind='air', seed=1):
    """three ambient groups that suit a place, in one call: 'air', 'night', 'outdoor' or 'office'"""
    PACKS[kind](ctx, t, seed)


def swarm(t, n, target, k, seed=1, box=None, spread=60.0, wander=40.0):
    """A crowd that converges: n points that start scattered over the box (default the screen plus a margin) and
    flock to `target` (x, y) as k goes 0 to 1, each on its own delay and its own curved path, never in step. At k=1
    they mill round the target inside `spread`. Returns [(x, y, heading_radians, i)] for the film to draw its own
    figure on (a bot, a fly, a coin); positions are a pure function of (t, k, seed)."""
    r = C.rnd(seed)
    x0, y0, w, h = _box(box, 120)
    tx, ty = target
    out = []
    for i in range(n):
        sx, sy = x0 + r.uniform(0, w), y0 + r.uniform(0, h)
        d = r.uniform(0.0, 0.45)                               # each one sets off a little later
        kk = C.inout(C.clamp((k - d) / (1 - d))) if k > d else 0.0
        a = r.uniform(0, C.TAU)
        ex = tx + spread * math.cos(a + 0.4 * C.noise1(t * 0.3, i)) * r.uniform(0.3, 1.0)
        ey = ty + spread * 0.6 * math.sin(a + 0.4 * C.noise1(t * 0.3, i + 50)) * r.uniform(0.3, 1.0)
        bend = r.uniform(-0.35, 0.35)
        mx, my = (sx + ex) / 2 - (ey - sy) * bend, (sy + ey) / 2 + (ex - sx) * bend
        q = 1 - kk
        x = q * q * sx + 2 * q * kk * mx + kk * kk * ex
        y = q * q * sy + 2 * q * kk * my + kk * kk * ey
        x += wander * C.noise1(t * 0.7 + i * 1.7, seed + i) * (0.3 + 0.7 * (1 - kk))
        y += wander * 0.6 * C.noise1(t * 0.6 + i * 2.3, seed + i + 99) * (0.3 + 0.7 * (1 - kk))
        hx, hy = 2 * q * (mx - sx) + 2 * kk * (ex - mx), 2 * q * (my - sy) + 2 * kk * (ey - my)
        out.append((x, y, math.atan2(hy, hx) if (hx or hy) else 0.0, i))
    return out
