"""Sky and space: rolling hills under a very big sky that goes from dawn to a full night of stars.

The film stands someone on `hill` (feet, the near hill's top), flies things through `sky` (a box of open sky) toward
`zenith`, and lands on `moon`. dial 0: dawn. dial 0.35: day. dial 0.65: dusk. dial 1: deep night with stars, a moon,
the band of the galaxy and a shooting star now and then. Anchors: horizon (y), sun, moon, zenith, hill, sky (box),
floor, person_h. Options: climb (0..1 lifts the view above the hills into space, for a launch), moon=False.
"""
import math
from motionkit import core as C, look, amb
from motionkit.scenes import tone, deep_sky, fit, landscape, glow

STANDINS = {'hill': 'stand'}
SHEET = {'up': {'climb': 1.0}}                             # the sheet shows the view from above the air


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    hz = H * (0.74 if landscape() else 0.78)
    ph = H * (0.16 if landscape() else 0.1)
    return {'horizon': hz, 'floor': hz + H * 0.06, 'person_h': ph, 'hill': (W * 0.3, hz + H * 0.035), 'sun': (W * 0.7, hz - H * 0.3),
            'moon': (W * 0.74, H * 0.2), 'zenith': (W * 0.5, H * 0.06), 'sky': (W * 0.08, H * 0.06, W * 0.84, hz - H * 0.2)}


def framings():
    """camera keys: wide, close (the horizon and the hill), up (the sky alone)"""
    A = layout()
    hx, hy = A['hill']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.8, hx + C.W * 0.06, hy - A['person_h'] * 0.7),
            'up': fit(1.5, C.W / 2, A['horizon'] * 0.4)}


def _sky(d):
    """top and bottom colours of the sky at dial d: dawn, day, the golden hour, dusk, night"""
    s = look.S()
    day_t, day_b = deep_sky(0.25), C.mixc(tone('sky'), s.paper, 0.35)
    dawn_t, dawn_b = deep_sky(0.45), C.mixc(s.accent, s.paper, 0.45)
    dusk_t, dusk_b = C.mixc(C.mixc(tone('night'), s.primary, 0.5), s.secondary, 0.15), C.mixc(s.accent, tone('alarm'), 0.25)
    night_t, night_b = C.mixc(tone('night'), s.ink, 0.6), C.mixc(tone('night'), s.primary, 0.3)
    gold_t, gold_b = deep_sky(0.5), C.mixc(s.accent, s.paper, 0.25)      # day straight to dusk would pass through grey
    keys = ((0.0, dawn_t, dawn_b), (0.35, day_t, day_b), (0.5, gold_t, gold_b), (0.65, dusk_t, dusk_b), (1.0, night_t, night_b))
    for (d0, t0, b0), (d1, t1, b1) in zip(keys, keys[1:]):
        if d <= d1:
            k = C.smooth((d - d0) / (d1 - d0))
            return C.mixc(t0, t1, k), C.mixc(b0, b1, k)
    return night_t, night_b


def back(ctx, t, dial=0.0, **o):
    """the sky of the hour with its sun, clouds, stars, galaxy and moon, then the far and near hills"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    cl = C.smooth(C.clamp(o.get('climb', 0.0)))
    n = C.smooth(C.clamp((d - 0.6) / 0.35))
    n = n + (1 - n) * cl                                       # above the air it is always night
    hz = A['horizon'] + cl * H * 0.6
    top, bot = _sky(d)
    top, bot = C.mixc(top, C.mixc(tone('night'), s.ink, 0.6), cl), C.mixc(bot, C.mixc(tone('night'), s.ink, 0.45), cl)
    with C.bleed():
        ctx.set_source(C.lgrad(0, 0, 0, hz, [(0, top), (1, bot)]))
        ctx.rectangle(-300, -300, W + 600, H + 600); ctx.fill()
        # the sun rides an arc: up at dawn, high by day, down at dusk
        sa = math.pi * (0.08 + 0.9 * C.clamp(d / 0.72))
        sx, sy = W * 0.5 - math.cos(sa) * W * 0.36, hz + H * 0.04 - math.sin(sa) * H * 0.56
        sun = C.mixc(s.paper, s.accent, 0.35 + 0.4 * abs(math.cos(sa)))
        glow(ctx, sx, sy, H * 0.4, sun, 0.4 * (1 - n))
        C.circle(ctx, sx, sy, H * 0.055, C.alpha(sun, 1 - n))
        # the galaxy: a soft slanted band of light and small stars
        if n > 0.01:
            ctx.save(); ctx.translate(W * 0.5, hz * 0.42); ctx.rotate(-0.5 + t * 0.004)
            for i in range(7):
                glow(ctx, (i - 3) * W * 0.16, math.sin(i * 1.7) * H * 0.03, H * 0.24, C.mixc(s.primary, s.paper, 0.45), 0.1 * n)
            r = C.rnd(31)
            for i in range(150):
                x, y = r.gauss(0, W * 0.34), r.gauss(0, H * 0.055)
                C.circle(ctx, x, y, r.uniform(1.0, 2.4), C.alpha(s.paper, n * r.uniform(0.3, 0.8)))
            ctx.restore()
            # the stars turn slowly about a point low in the sky; some twinkle
            r = C.rnd(7)
            ctx.save(); ctx.translate(W * 0.5, hz); ctx.rotate(t * 0.006)
            R = math.hypot(W, H)
            for i in range(170):
                a_, rr = r.uniform(0, 2 * math.pi), R * math.sqrt(r.random())
                tw = 0.55 + 0.45 * math.sin(t * r.uniform(0.6, 2.2) + i)
                C.circle(ctx, math.cos(a_) * rr, math.sin(a_) * rr, r.uniform(1.3, 3.6), C.alpha(C.mixc(s.paper, (s.accent, s.primary, s.paper)[i % 3], 0.25), n * tw))
            ctx.restore()
            # a shooting star now and then
            for q in range(2):
                per = 5.5 + 2.5 * q
                u = ((t + q * 2.7) % per) / 0.9
                if u < 1.0:
                    idx = int((t + q * 2.7) // per)
                    x0 = W * (0.15 + 0.6 * ((idx * 0.37 + q * 0.5) % 1.0))
                    y0 = hz * (0.08 + 0.3 * ((idx * 0.61) % 1.0))
                    x1, y1 = x0 + W * 0.22 * u, y0 + H * 0.1 * u
                    a_ = math.sin(u * math.pi) * n
                    ctx.set_source(C.lgrad(x1 - W * 0.09, y1 - H * 0.041, x1, y1, [(0, C.alpha(s.paper, 0.0)), (1, C.alpha(s.paper, 0.9 * a_))]))
                    ctx.set_line_width(4); ctx.move_to(x1 - W * 0.09, y1 - H * 0.041); ctx.line_to(x1, y1); ctx.stroke()
                    C.circle(ctx, x1, y1, 4, C.alpha(s.paper, a_))
            if o.get('moon', True):
                mx, my = A['moon']
                my += cl * H * 0.1
                mr = H * 0.06
                glow(ctx, mx, my, mr * 4, s.paper, 0.22 * n)
                C.circle(ctx, mx, my, mr, C.alpha(C.mixc(s.paper, s.muted, 0.12), n))
                for dx, dy, rr in ((-0.3, -0.2, 0.22), (0.25, 0.3, 0.16), (0.3, -0.35, 0.1), (-0.15, 0.4, 0.12)):
                    C.circle(ctx, mx + dx * mr, my + dy * mr, rr * mr, C.alpha(C.mixc(s.paper, s.muted, 0.4), n))
    if n < 0.98:
        ctx.save(); ctx.translate(0, cl * H * 0.6)
        amb.clouds(ctx, t, n=5, seed=4, col=C.alpha(C.mixc(s.paper, bot, 0.25 + 0.4 * n), 1 - n), y=(H * 0.08, A['horizon'] * 0.7), size=(H * 0.08, H * 0.17))
        ctx.restore()
    # the hills: three ridges, hazed toward the sky, the near one dark
    land = C.mixc(tone('plant'), s.ink, 0.15)
    with C.bleed():
        for li, (dy, amp, k, seed) in enumerate(((-0.01, 0.07, 0.62, 1), (0.02, 0.055, 0.35, 2), (0.05, 0.04, 0.0, 3))):
            col = C.mixc(C.mixc(land, bot, k), C.mixc(tone('night'), s.ink, 0.5), 0.72 * n * (1 - 0.5 * k))
            base = hz + H * dy
            ctx.new_path(); ctx.move_to(-300, H + 300 + cl * H)
            xx = -300.0
            while xx <= W + 320:
                yy = base - amp * H * (0.5 + 0.5 * math.sin(xx / W * (2.2 + li) * math.pi + seed * 2.1)) * (0.6 + 0.4 * math.sin(xx / W * 5.3 + seed))
                ctx.line_to(xx, yy); xx += 20
            ctx.line_to(W + 320, H + 300 + cl * H); ctx.close_path(); C.fill(ctx, col)
        # a soft rise where the film's person stands
        hx, hy = A['hill']
        hy += cl * H * 0.6
        near = C.mixc(C.mixc(land, s.ink, 0.18), C.mixc(tone('night'), s.ink, 0.55), 0.75 * n)
        ctx.new_path(); ctx.move_to(-300, H + 300 + cl * H)
        ctx.line_to(-300, hy + H * 0.08)
        ctx.curve_to(hx - W * 0.25, hy + H * 0.06, hx - W * 0.12, hy, hx, hy)
        ctx.curve_to(hx + W * 0.14, hy, hx + W * 0.3, hy + H * 0.1, W + 300, hy + H * 0.12)
        ctx.line_to(W + 300, H + 300 + cl * H); ctx.close_path(); C.fill(ctx, near)
        for i in range(-2, 26):                                # grass tufts along the near rise, leaning in the wind
            gx = hx - W * 0.2 + i * W * 0.035
            gy_ = hy + abs(gx - hx) ** 1.6 / (W ** 0.6) * 0.045 + H * 0.004
            lean = math.sin(t * 1.4 + i * 0.7) * H * 0.006
            for q in (-1, 0, 1):
                C.line(ctx, [(gx + q * 5, gy_ + 4), (gx + q * 9 + lean, gy_ - H * 0.014)], C.mixc(near, s.paper, 0.1), 3)


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the sky"""
    return None
