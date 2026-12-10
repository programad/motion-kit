"""Night drive: a road on a glowing grid floor to a striped sun, mountains with neon rims, a city skyline, palms.

dial 0: a calm neon night. dial 1: the sky turns red, the city burns, meteors fall. o['end'] (0..1) cuts the floor
short: the edge of the world, the road ends in the void. Anchors: horizon, sun (x, y, r), city (box on the horizon),
car (x, y = the middle of the rear axle on the road, w = the car's width), edge (a point on the floor halfway to the camera),
palm_l, palm_r, person_h. car_rear() draws a convertible from behind on the car anchor.
"""
import math
from motionkit import core as C, look, neon
from motionkit.scenes import tone, fit, landscape

STANDINS = {}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    hz = H * (0.58 if landscape() else 0.5)
    r = min(W, H) * (0.26 if landscape() else 0.3)
    cw = W * (0.34 if landscape() else 0.74)
    return {'horizon': hz, 'sun': (W / 2, hz - r * 0.3, r),
            'city': (W * (0.2 if landscape() else 0.0), hz - H * 0.13, W * (0.6 if landscape() else 1.0), H * 0.13),
            'car': (W / 2, H * (0.93 if landscape() else 0.86), cw), 'edge': (W / 2, hz + (H - hz) * 0.5),
            'palm_l': (W * 0.06, H * 0.98), 'palm_r': (W * 0.94, H * 0.96), 'person_h': H * 0.3}


def framings():
    """camera keys: wide (the road to the sun), close (the car), horizon (the city and the sun)"""
    A = layout()
    cx, cy, cw = A['car']
    sx, sy, r = A['sun']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.6, cx, cy - cw * 0.25),
            'horizon': fit(1.7, sx, A['horizon'] - r * 0.25)}


def _city(ctx, box, t, dial):
    """the skyline: dark blocks with lit windows; with the dial, fire on the roofs and smoke"""
    x, y, w, h = box
    base = y + h
    r = C.rnd(11)
    xx = x
    night = C.mixc(tone('night'), look.S().ink, 0.35)
    roofs = []
    while xx < x + w:
        bw = r.uniform(0.035, 0.08) * C.W
        bh = h * r.uniform(0.35, 1.0)
        bw = min(bw, x + w - xx)
        C.rect(ctx, xx, base - bh, bw + 1, bh + 2, night)
        rr = C.rnd(int(xx))
        for wy in range(int(bh / 22) - 1):
            for wx in range(int(bw / 18) - 1):
                if rr.random() < 0.35:
                    lit = 0.35 + 0.4 * (C.noise1(t * 0.4 + wx + wy * 3, seed=int(xx)) > 0.5)
                    C.rect(ctx, xx + 8 + wx * 18, base - bh + 12 + wy * 22, 8, 10, C.alpha(neon._c('accent'), lit))
        neon.line(ctx, lambda xx=xx, bh=bh, bw=bw: (ctx.move_to(xx, base - bh), ctx.line_to(xx + bw, base - bh)),
                  'secondary', 2, glow=1.0, a=0.55)
        roofs.append((xx + bw / 2, base - bh, bw))
        xx += bw + r.uniform(4, 20)
    fire = C.smooth(C.clamp((dial - 0.25) / 0.6))
    if fire <= 0:
        return
    for i, (fx_, fy, fw) in enumerate(roofs):
        if C.rnd(40 + i).random() > 0.55:
            continue
        neon.halo(ctx, fx_, fy, fw * 1.4, 'sunset', 0.35 * fire)
        for j in range(3):                                          # flames lick up, never loop: noise drives them
            hh = fw * (0.5 + 0.5 * C.noise1(t * 3.0 + j * 1.7, seed=i)) * fire
            ox = (j - 1) * fw * 0.25
            C.poly(ctx, [(fx_ + ox - fw * 0.18, fy), (fx_ + ox + fw * 0.05 * math.sin(t * 5 + j), fy - hh),
                         (fx_ + ox + fw * 0.18, fy)])
            C.fill(ctx, C.alpha(neon._c('sunset') if j != 1 else neon._c('accent'), 0.9))
        for k in range(4):                                          # smoke rises and thins
            ph = (t * 0.25 + k / 4 + i * 0.13) % 1.0
            C.circle(ctx, fx_ + ph * fw * 0.6, fy - fw * 0.4 - ph * h * 1.2, fw * (0.2 + 0.35 * ph),
                     C.alpha(look.S().ink, 0.45 * fire * (1 - ph)))


def _meteors(ctx, t, dial, hz):
    """streaks falling across the sky toward the horizon, more of them as the dial rises"""
    n = int(round(7 * C.clamp((dial - 0.35) / 0.6)))
    for i in range(n):
        rr = C.rnd(70 + i)
        period = rr.uniform(1.6, 2.6)
        ph = ((t + rr.uniform(0, period)) / period) % 1.0
        x0 = rr.uniform(0.1, 1.1) * C.W
        y0 = -40
        x = x0 - ph * C.W * 0.35
        y = y0 + ph * (hz + 40)
        L = 140
        neon.line(ctx, lambda x=x, y=y: (ctx.move_to(x, y), ctx.line_to(x + L * 0.7, y - L * 0.7)), 'accent', 3,
                  glow=1.6, a=min(1.0, (1 - ph) * 3))
        C.circle(ctx, x, y, 6, neon._c('chrome'))


def back(ctx, t, dial=0.0, **o):
    """the sky, the sun, meteors, mountains, the city, the grid floor, the road and the palms"""
    A = layout()
    hz = A['horizon']
    sx, sy, r = A['sun']
    speed = o.get('speed', 1.4)
    end = o.get('end')
    neon.sky(ctx, t, dial, hz)
    neon.sun(ctx, sx, sy, r, t, dial)
    _meteors(ctx, t, dial, hz)
    neon.mountains(ctx, hz, t, seed=2, amp=C.H * 0.17)
    if o.get('city', True):
        _city(ctx, A['city'], t, dial)
    cut = None if not end else C.clamp(1 - end, 0.02, 1.0)
    neon.grid(ctx, hz, t, speed=speed, end=cut)
    bottom = C.H + 400
    top = hz if not end else hz + (bottom - hz) * (1 - cut)
    if end:                                                         # the void where the floor used to go on
        with C.bleed():
            C.rect(ctx, -600, hz - 2, C.W + 1200, top - hz + 2, C.mixc(look.S().ink, tone('night'), 0.3))
            rr = C.rnd(5)
            for i in range(60):
                C.circle(ctx, rr.uniform(0, C.W), rr.uniform(hz, top), rr.uniform(1, 3), C.alpha(look.S().paper, 0.6))
            neon.line(ctx, lambda: (ctx.move_to(-600, top), ctx.line_to(C.W + 600, top)), 'alarm', 4, glow=2.2)
            for i in range(9):                                     # crumbs of the floor fall into the void
                rr = C.rnd(90 + i)
                ph = (t * 0.5 + rr.random()) % 1.0
                C.rect(ctx, rr.uniform(0, C.W), top - 8 - ph * (top - hz) * 0.8, 16, 10, C.alpha(neon._c('primary'), 1 - ph))
    neon.road(ctx, hz, t, speed=speed, width=C.W * (0.3 if landscape() else 0.5), top=top)
    if o.get('palms', True):
        lx, ly = A['palm_l']
        rx, ry = A['palm_r']
        neon.palm(ctx, lx, ly, C.H * 0.62, 'ink', rim='primary', lean=0.25, t=t, seed=1)
        neon.palm(ctx, rx, ry, C.H * 0.56, 'ink', rim='primary', lean=-0.3, t=t, seed=3)


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the cast here"""
    return


def car_rear(ctx, x, y, w, t=0.0, body='primary', trim='secondary', flame=0.0, seats=None, bounce=True):
    """a convertible seen from behind, its rear axle centred on (x, y) and w wide: wheels, a body with a neon tail-light
    bar, two seats with headrests; seats(ctx, (lx, ly), (rx, ry), h) is called between the seats and the body to put
    the film's people in (each point is where a seated person's waist is, h the height to draw them); flame 0..1
    blows fire from the exhausts"""
    s = look.S()
    h = w * 0.42
    dy = (1.5 * math.sin(t * 17) if bounce else 0.0)               # the road hum, a tremor not a bounce
    y0 = y + dy
    ink = s.ink
    with C.bleed():
        for sx_ in (-1, 1):                                        # tyres
            C.rect(ctx, x + sx_ * w * 0.36 - w * 0.08, y - h * 0.32, w * 0.16, h * 0.32, ink, w * 0.03)
        # the cabin: two seats with headrests seen from behind
        sy = y0 - h * 0.78
        pts = ((x - w * 0.2, sy), (x + w * 0.2, sy))
        for px, py in pts:
            look.block(ctx, lambda px=px, py=py: C.rrect(ctx, px - w * 0.13, py - h * 0.35, w * 0.26, h * 0.5, w * 0.05),
                       C.mixc(tone('night'), ink, 0.2), shadow=False)
            look.block(ctx, lambda px=px, py=py: C.rrect(ctx, px - w * 0.06, py - h * 0.58, w * 0.12, h * 0.2, w * 0.03),
                       C.mixc(tone('night'), ink, 0.1), shadow=False)
        top, mid = y0 - h * 0.62, y0 - h * 0.32
        if seats:                                                  # the people show only above the body's top
            with C.clip(ctx, lambda: ctx.rectangle(x - w * 2, top - h * 8, w * 4, h * 8 + h * 0.1)):
                seats(ctx, pts[0], pts[1], h * 1.9)
        # the body: a wide wedge with the tail-light bar and a bumper
        body_c = s.col(body)
        C.poly(ctx, [(x - w * 0.47, top + h * 0.06), (x + w * 0.47, top + h * 0.06), (x + w * 0.5, mid),
                     (x + w * 0.5, y0 - h * 0.12), (x - w * 0.5, y0 - h * 0.12), (x - w * 0.5, mid)])
        C.fill(ctx, C.mixc(body_c, ink, 0.25))
        C.poly(ctx, [(x - w * 0.47, top + h * 0.06), (x + w * 0.47, top + h * 0.06), (x + w * 0.45, top),
                     (x - w * 0.45, top)])
        C.fill(ctx, C.mixc(body_c, s.paper, 0.15))
        neon.line(ctx, lambda: (ctx.move_to(x - w * 0.44, mid - h * 0.05), ctx.line_to(x + w * 0.44, mid - h * 0.05)),
                  'alarm', h * 0.06, glow=2.4)
        C.rect(ctx, x - w * 0.12, mid + h * 0.02, w * 0.24, h * 0.1, C.mixc(ink, s.paper, 0.15), h * 0.02)  # plate
        neon.line(ctx, lambda: (ctx.move_to(x - w * 0.5, y0 - h * 0.12), ctx.line_to(x + w * 0.5, y0 - h * 0.12)),
                  trim, 3, glow=1.4)
        for sx_ in (-1, 1):                                        # exhausts, and their flames
            ex, ey = x + sx_ * w * 0.3, y0 - h * 0.08
            C.circle(ctx, ex, ey, w * 0.022, C.mixc(ink, s.paper, 0.3))
            if flame > 0:
                L = w * 0.09 * flame * (0.75 + 0.25 * C.noise1(t * 12, seed=3 + sx_))   # it blows at the camera
                neon.halo(ctx, ex, ey, L * 2.2, 'sunset', 0.5 * flame)
                ctx.new_path()
                for k in range(16):
                    a = k / 16 * C.TAU
                    rr = L * (1.0 if k % 2 else 0.6) * (0.8 + 0.2 * C.noise1(t * 9 + k, seed=sx_ + 5))
                    ctx.line_to(ex + math.cos(a) * rr, ey + math.sin(a) * rr * 0.8)
                ctx.close_path(); C.fill(ctx, neon._c('sunset'))
                C.circle(ctx, ex, ey, L * 0.45, neon._c('accent'))
