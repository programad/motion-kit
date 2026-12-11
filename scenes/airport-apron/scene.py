"""Airport apron: an airliner parked in front of a glass terminal and a control tower, seen from the side.

People are small here: the plane is the star. The film stands ground crew on `marshal` and `stairs`, puts its mark
on `fin` (while the plane is parked) and flies things through `sky`. dial 0: a clear morning. dial 1: night, the
terminal lit, runway lights, beacons. Anchors: marshal, stairs, fin (box), tower (the cab's middle), sky (box),
terminal (box of the glass front), floor, person_h. Options: flight (0 parked .. 1 gone: it rolls, lifts its nose
and climbs away), bridge=False, plane_col, tail_col.
"""
import math
from motionkit import core as C, look, vehicles, buildings
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'marshal': 'stand', 'stairs': 'stand'}
SHEET = {'medium': {'flight': 0.56}}       # the sheet shows the takeoff once


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    L = W * (0.6 if land else 0.92)
    fl = H * (0.8 if land else 0.76)                       # the apron under the wheels
    px = W * (0.46 if land else 0.5)
    py = fl - L * 0.114                                    # the body's middle when it stands on its wheels
    ph = L * 0.05
    hz = fl - L * 0.03                                     # where the apron meets the far grass
    th = L * 0.25
    tx0 = W * (0.0 if land else -0.1)
    tw = W * (0.72 if land else 0.8)
    twr = (W * (0.86 if land else 0.82), hz - L * 0.46)
    A = {'floor': fl, 'person_h': ph, 'marshal': (px + L * 0.62 if land else W * 0.5 + L * 0.3, fl + ph * 0.5), 'stairs': (px + L * 0.3, fl + ph * 0.25),
         'fin': (px - L * 0.47, py - L * 0.17, L * 0.07, L * 0.1), 'tower': twr,
         'sky': (W * 0.06, H * 0.05, W * 0.88, (hz - th) - H * 0.12), 'terminal': (max(tx0, 0), hz - th * 0.82, min(tw, W) - max(tx0, 0), th * 0.6)}
    A['_'] = {'L': L, 'px': px, 'py': py, 'hz': hz, 'th': th, 'tx0': tx0, 'tw': tw}
    return A


def framings():
    """camera keys: wide (the apron), medium (the plane), close (the ground crew by the nose), fin (the tail)"""
    A = layout()
    G = A['_']
    fx, fy, fw, fh = A['fin']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(min(1.45, C.W / (G['L'] * 0.9)), G['px'], G['py'] - G['L'] * 0.03),
            'close': fit(3.0, G['px'] + G['L'] * 0.42, A['floor'] - A['person_h'] * 1.6),
            'fin': fit(3.2, fx + fw * 1.4, fy + fh * 0.6)}


def flight_path(u):
    """where the plane is for the `flight` option u: (dx, dy, tilt, gear). It waits, rolls, lifts its nose, climbs away"""
    G = layout()['_']
    u = C.clamp(u)
    roll = C.clamp((u - 0.1) / 0.9)
    dx = (C.W * 1.1 + G['L']) * roll ** 2.2
    tilt = 0.2 * C.smooth(C.clamp((u - 0.38) / 0.14))
    climb = C.clamp((u - 0.45) / 0.55)
    dy = -C.H * 0.75 * climb ** 1.6 - G['L'] * 0.3 * tilt        # the tail clears the ground as the nose comes up
    return dx, dy, tilt, 1 - C.smooth(C.clamp((u - 0.62) / 0.15))


def back(ctx, t, dial=0.0, **o):
    """the sky of the hour, the far land, the terminal and its tower, the apron, the bridge and the plane"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.4) / 0.5))
    L, fl, hz, ph = G['L'], A['floor'], G['hz'], A['person_h']
    night = C.mixc(tone('night'), s.ink, 0.45)
    top = C.mixc(C.mixc(tone('sky'), s.primary, 0.3), night, n)
    dusk = C.mixc(s.accent, tone('alarm'), 0.25)
    bot = C.mixc(C.mixc(C.mixc(tone('sky'), s.paper, 0.45), dusk, math.sin(C.clamp(d / 0.8) * math.pi) * 0.7), C.mixc(night, s.primary, 0.3), n)
    with C.bleed():
        ctx.set_source(C.lgrad(0, 0, 0, hz, [(0, top), (1, bot)]))
        ctx.rectangle(-300, -300, W + 600, H + 600); ctx.fill()
        r = C.rnd(11)
        for i in range(70):                                    # stars come out
            x, y = r.uniform(0, W), r.uniform(0, hz * 0.8)
            tw = 0.6 + 0.4 * math.sin(t * r.uniform(0.6, 2.0) + i)
            C.circle(ctx, x, y, r.uniform(1.2, 3.0), C.alpha(s.paper, n * tw * 0.9))
        sa = math.pi * (0.12 + 0.85 * C.clamp(d / 0.75))        # the sun crosses and sets
        sx, sy = W * 0.5 - math.cos(sa) * W * 0.4, hz - math.sin(sa) * hz * 0.72
        sun = C.mixc(s.paper, s.accent, 0.35 + 0.4 * abs(math.cos(sa)))
        glow(ctx, sx, sy, H * 0.35, sun, 0.4 * (1 - n))
        C.circle(ctx, sx, sy, L * 0.035, C.alpha(sun, 1 - n))
        for i in range(4):                                     # clouds drift
            cx = (W * (0.1 + 0.3 * i) + t * L * (0.012 + 0.004 * i)) % (W * 1.4) - W * 0.2
            cy = hz * (0.2 + 0.13 * ((i * 3) % 4))
            for q, rr in ((-1.0, 0.6), (0.0, 1.0), (1.1, 0.72), (2.0, 0.45)):
                C.circle(ctx, cx + q * L * 0.035, cy - rr * L * 0.008, L * 0.03 * rr, C.alpha(C.mixc(s.paper, night, 0.55 * n), 0.85 - 0.45 * n))
    # the far land and a far skyline
    buildings.skyline(ctx, -60, W + 60, hz + 2, L * 0.09, seed=9, col=C.mixc(bot, s.ink, 0.3 + 0.2 * n), lit=n, frac=0.3, t=t)
    with C.bleed():
        C.rect(ctx, -80, hz - L * 0.012, W + 160, L * 0.02, C.mixc(C.mixc(tone('plant'), s.ink, 0.25), night, 0.5 * n))
    # the control tower: a stalk, a glass cab, a turning beacon
    tx, ty = A['tower']
    stalk = C.mixc(C.mixc(s.paper, s.muted, 0.35), night, 0.45 * n)
    look.block(ctx, lambda: C.poly(ctx, [(tx - L * 0.02, hz), (tx - L * 0.014, ty + L * 0.02), (tx + L * 0.014, ty + L * 0.02), (tx + L * 0.02, hz)]), stalk, shadow=False)
    cab = [(tx - L * 0.045, ty + L * 0.022), (tx - L * 0.058, ty - L * 0.022), (tx + L * 0.058, ty - L * 0.022), (tx + L * 0.045, ty + L * 0.022)]
    look.block(ctx, lambda: C.poly(ctx, cab), C.mixc(C.mixc(tone('sky'), s.primary, 0.35), C.mixc(s.paper, s.accent, 0.45), n), shadow=False)
    for q in (-0.5, 0.0, 0.5):
        C.rect(ctx, tx + q * L * 0.05 - L * 0.002, ty - L * 0.022, L * 0.004, L * 0.044, C.alpha(s.ink, 0.35))
    look.block(ctx, lambda: C.rrect(ctx, tx - L * 0.064, ty - L * 0.034, L * 0.128, L * 0.014, L * 0.005), C.mixc(stalk, s.ink, 0.2), shadow=False)
    C.rect(ctx, tx - L * 0.003, ty - L * 0.075, L * 0.006, L * 0.042, C.mixc(tone('metal'), s.ink, 0.2))
    sweep = math.cos(t * 1.3)                                   # the beacon turns: it flashes as it faces us
    glow(ctx, tx, ty - L * 0.078, L * (0.03 + 0.07 * n), tone('ok'), (0.25 + 0.75 * n) * C.clamp(sweep * 2) + 0.1)
    C.circle(ctx, tx, ty - L * 0.078, L * 0.007, C.mixc(tone('ok'), s.paper, 0.5 * C.clamp(sweep * 2)))
    # the terminal: a long glass hall under a floating roof
    x0, tw, th = G['tx0'], G['tw'], G['th']
    wall = C.mixc(C.mixc(s.paper, s.muted, 0.25), night, 0.5 * n)
    look.block(ctx, lambda: ctx.rectangle(x0 - 40, hz - th * 0.9, tw + 40, th * 0.9 + 4), wall, shadow=False)
    gx, gy, gw, gh = x0 - 40, hz - th * 0.82, tw + 40 - th * 0.08, th * 0.6
    C.rect(ctx, gx, gy, gw, gh, C.mixc(C.mixc(tone('sky'), s.primary, 0.4), C.mixc(s.paper, s.accent, 0.5), 0.85 * n))
    ctx.set_source(C.lgrad(0, gy, 0, gy + gh, [(0, C.alpha(s.paper, 0.25 * (1 - n))), (1, C.alpha(s.ink, 0.12))]))
    ctx.rectangle(gx, gy, gw, gh); ctx.fill()
    step = th * 0.22
    x = gx + (step - (gx % step))
    i = 0
    while x < gx + gw:
        C.rect(ctx, x - th * 0.008, gy, th * 0.016, gh, C.mixc(wall, s.ink, 0.25))
        if i % 3 == 1:                                         # people in the hall, far and small
            bob = math.sin(t * 0.9 + i) * th * 0.004
            C.rect(ctx, x + step * 0.35, gy + gh - th * 0.17 + bob, th * 0.035, th * 0.17, C.alpha(s.ink, 0.28), th * 0.015)
            C.circle(ctx, x + step * 0.35 + th * 0.0175, gy + gh - th * 0.2 + bob, th * 0.02, C.alpha(s.ink, 0.28))
        x += step
        i += 1
    C.rect(ctx, gx, gy + gh * 0.48, gw, th * 0.014, C.mixc(wall, s.ink, 0.25))
    look.block(ctx, lambda: C.poly(ctx, [(x0 - 60, hz - th * 0.9), (x0 - 60, hz - th * 1.0), (x0 + tw + th * 0.16, hz - th * 0.96), (x0 + tw + th * 0.1, hz - th * 0.88)]),
               C.mixc(C.mixc(s.primary, s.ink, 0.3), night, 0.4 * n), shadow=False)
    # the apron: concrete, a taxi line, the runway's edge lights
    apron = C.mixc(C.mixc(tone('floor'), s.paper, 0.3), night, 0.5 * n)
    with C.bleed():
        C.rect(ctx, -80, hz, W + 160, H - hz + 80, apron)
        ctx.set_source(C.lgrad(0, hz, 0, H, [(0, C.alpha(s.paper, 0.1)), (1, C.alpha(s.ink, 0.14))]))
        ctx.rectangle(-80, hz, W + 160, H - hz + 80); ctx.fill()
        ly = fl + L * 0.045
        C.rect(ctx, -80, ly, W + 160, L * 0.006, C.mixc(s.accent, apron, 0.25))
        x = -L * 0.05
        i = 0
        while x < W + 40:
            C.rect(ctx, x, ly + L * 0.07, L * 0.07, L * 0.009, C.alpha(s.paper, 0.5), L * 0.003)
            k = 0.55 + 0.45 * math.sin(t * 2.4 - i * 0.7)        # the edge lights run along the runway
            lx, lyy = x + L * 0.035, hz + L * 0.008
            C.circle(ctx, lx, lyy, L * 0.0035, C.mixc(apron, s.primary, 0.3 + 0.7 * n * k))
            glow(ctx, lx, lyy, L * 0.02, s.primary, 0.7 * n * k)
            x += L * 0.14
            i += 1
    # a windsock by the tower: the place's slow life
    wx, wy = tx - L * 0.13, hz
    C.rect(ctx, wx - L * 0.0025, wy - L * 0.1, L * 0.005, L * 0.1, C.mixc(tone('metal'), s.ink, 0.2))
    a = 0.22 + 0.16 * math.sin(t * 0.45) + 0.05 * math.sin(t * 2.3)
    ctx.save(); ctx.translate(wx, wy - L * 0.095); ctx.rotate(a)
    for q in range(4):
        C.poly(ctx, [(q * L * 0.014, -L * 0.011 * (1 - q * 0.14)), ((q + 1) * L * 0.014, -L * 0.011 * (1 - (q + 1) * 0.14)),
                     ((q + 1) * L * 0.014, L * 0.011 * (1 - (q + 1) * 0.14)), (q * L * 0.014, L * 0.011 * (1 - q * 0.14))])
        C.fill(ctx, (tone('alarm'), s.paper)[q % 2])
    ctx.restore()
    # the plane, and the bridge from the terminal to its front door while it is parked
    u = o.get('flight', 0.0)
    dx, dy, tilt, gear = flight_path(u)
    px, py = G['px'], G['py']
    if o.get('bridge', True):
        reach = 1 - C.smooth(C.clamp(u / 0.1))                 # it pulls back before the plane rolls
        bx1 = px + L * 0.349
        by_ = py - L * 0.034
        x_from = bx1 + L * 0.16
        x_to = x_from - L * 0.142 * reach
        bc = C.mixc(C.mixc(s.paper, s.muted, 0.3), night, 0.4 * n)
        C.rect(ctx, x_from + L * 0.03, by_ + L * 0.05, L * 0.012, fl - by_ - L * 0.05, C.mixc(tone('metal'), s.ink, 0.25))
        look.block(ctx, lambda: C.rrect(ctx, x_to, by_ - L * 0.006, x_from - x_to + L * 0.07, L * 0.058, L * 0.008), bc, shadow=False)
        C.rect(ctx, x_to + L * 0.012, by_ + L * 0.006, max(x_from - x_to + L * 0.046, 1), L * 0.02, C.mixc(C.mixc(tone('sky'), s.primary, 0.4), C.mixc(s.paper, s.accent, 0.5), 0.8 * n), L * 0.004)
        C.rect(ctx, x_to - L * 0.004, by_ - L * 0.008, L * 0.012, L * 0.062, C.mixc(bc, s.ink, 0.45), L * 0.003)
    if dx < W * 1.1 + L * 0.9:
        if gear > 0.5 and dy > -L * 0.2:
            C.soft_shadow(ctx, px + dx, fl + L * 0.004, L * 0.42, L * 0.014, 0.25 * (1 - C.clamp(-dy / (L * 0.2))))
        vehicles.plane(ctx, px + dx, py + dy, L, col=o.get('plane_col', 'paper'), tail=o.get('tail_col', 'primary'), facing=1,
                       tilt=tilt, gear=gear, lights=max(n, 0.15), t=t, shadow=False)
    # a baggage truck waits behind the wing
    vehicles.truck(ctx, px - L * 0.5, fl + L * 0.035, ph * 3.4, col='accent', box_col='paper', facing=1, lights=n * 0.6, shadow=True)


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the apron: the film's people and the sky stay clear"""
    return None
