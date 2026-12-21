"""Night drive: a road on a glowing grid floor to a striped sun, mountains with neon rims, a city skyline, palms.

dial 0: a calm neon night. dial 1: the sky turns red, the city burns, meteors fall. o['end'] (0..1) cuts the floor
short: the edge of the world, the road ends in the void. Anchors: horizon, sun (x, y, r), city (box on the horizon),
car (x, y = the middle of the rear axle on the road, w = the car's width), edge (a point on the floor halfway to the camera),
palm_l, palm_r, person_h. car_rear() draws a convertible from behind on the car anchor.
"""
import math
from motionkit import core as C, look, neon
from motionkit.scenes import tone, fit, landscape, pieces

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
                     C.alpha(look.S().ink, 0.45 * fire * (1 - ph) * C.clamp(ph * 6)))


def _meteors(ctx, t, dial, hz):
    """streaks falling across the sky toward the horizon, more of them as the dial rises"""
    for i, q in pieces(7, C.clamp((dial - 0.35) / 0.4)):
        rr = C.rnd(70 + i)
        period = rr.uniform(1.6, 2.6)
        ph = ((t + rr.uniform(0, period)) / period) % 1.0
        x0 = rr.uniform(0.1, 1.1) * C.W
        y0 = -40
        x = x0 - ph * C.W * 0.35
        y = y0 + ph * (hz + 40)
        L = 140
        neon.line(ctx, lambda x=x, y=y: (ctx.move_to(x, y), ctx.line_to(x + L * 0.7, y - L * 0.7)), 'accent', 3,
                  glow=1.6, a=q * min(1.0, (1 - ph) * 3))
        C.circle(ctx, x, y, 6, C.alpha(neon._c('chrome'), q * min(1.0, (1 - ph) * 3)))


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


def road_x(y, side=1, gap=0.0):
    """the x of the road's edge at height y on the floor (side -1 left, 1 right), plus gap outward: where to stand a
    roadside thing so it never stands on the road"""
    A = layout()
    hz = A['horizon']
    k = max(0.0, (y - hz) / (C.H + 400 - hz))
    return C.W / 2 + side * (k * C.W * (0.3 if landscape() else 0.5) * 1.6 + gap)


def roadside(p, side=1, gap=0.0, near=None):
    """a roadside thing (a sign, a light, a billboard) on its way past the camera: p 0..1 from a speck on the horizon to
    the near edge of the frame; returns (x, y, k), its foot on the verge and its scale (1 at the horizon + 300 px). Start
    it at p=0 when the shot opens or before: on a moving road a sign never stands still"""
    A = layout()
    hz = A['horizon']
    near = C.H + 200 if near is None else near
    y = hz + 2 + (near - hz) * C.clamp(p) ** 2.2                 # far things crawl, near things rush past
    k = (y - hz) / 300.0
    return road_x(y, side, gap * k), y, k

def car_rear(ctx, x, y, w, t=0.0, body='primary', trim='secondary', flame=0.0, seats=None, bounce=True, wheel=-1):
    """an 80s convertible seen from behind and a little above, standing on the road at (x, y) (the bottom of its tyres),
    w wide: tyres, a diffuser with two exhausts, a bumper, a full-width louvred tail-light bar, a blank plate, the rear
    deck with a highlight, two bucket seats, the windshield frame and the side mirrors ahead. seats(ctx, (lx, ly),
    (rx, ry), h) puts the film's people in: each point is a seated person's waist, h the height to draw them as if
    standing (their bodies hide behind the seat backs; heads and shoulders show). flame 0..1 blows fire from the exhausts.
    wheel: the side of the steering wheel (-1: screen left, a left-hand-drive car seen from behind, so the driver goes on the left point; 1: right-hand drive; 0: none). Seen from the hood (car-seats) the
    same driver sits on screen right"""
    s = look.S()
    ink = s.ink
    h = w * 0.42
    y0 = y + (1.2 * math.sin(t * 17) if bounce else 0.0)         # the road hum: a tremor, not a bounce
    bc = s.col(body)
    dark = C.mixc(bc, ink, 0.55)
    with C.bleed():
        C.soft_shadow(ctx, x, y, w * 0.62, h * 0.1, 0.55)
        # the windshield and mirrors ahead (the far end of the cabin), drawn first: everything else is nearer
        wy0, wy1 = y0 - h * 0.9, y0 - h * 1.32
        frame = C.mixc(ink, tone('metal'), 0.25)
        glass = [(x - w * 0.39, wy0), (x + w * 0.39, wy0), (x + w * 0.35, wy1), (x - w * 0.35, wy1)]
        C.poly(ctx, glass); C.fill(ctx, C.alpha(C.mixc(neon._c('secondary'), ink, 0.6), 0.35))
        ctx.new_path(); C.poly(ctx, glass); C.stroke(ctx, frame, w * 0.016)
        neon.line(ctx, lambda: (ctx.move_to(x - w * 0.35, wy1), ctx.line_to(x + w * 0.35, wy1)), trim, 2, glow=1.0, a=0.6)
        for sx_ in (-1, 1):                                        # side mirrors on short stalks
            mx = x + sx_ * w * 0.47
            C.line(ctx, [(x + sx_ * w * 0.39, wy0 - h * 0.02), (mx, wy0 - h * 0.06)], frame, w * 0.012)
            look.block(ctx, lambda mx=mx: C.rrect(ctx, mx - w * 0.035, wy0 - h * 0.15, w * 0.07, h * 0.1, w * 0.02),
                       dark, shadow=False)
        # the steering wheel ahead of the driver's seat (its rim shows past the driver's shoulders)
        if wheel:
            from motionkit import widgets as Wd
            Wd.steering_wheel(ctx, x + wheel * w * 0.2, y0 - h * 1.16, w * 0.15, sy=0.4, glow=0.8)
        # the people, then the seat backs in front of their bodies
        deck_far, deck_near = y0 - h * 0.86, y0 - h * 0.68
        pts = ((x - w * 0.2, y0 - h * 0.6), (x + w * 0.2, y0 - h * 0.6))
        if seats:
            with C.clip(ctx, lambda: ctx.rectangle(x - w * 2, deck_near - h * 8, w * 4, h * 8)):
                seats(ctx, pts[0], pts[1], h * 2.0)
        seat = C.mixc(tone('night'), ink, 0.25)
        for px, _ in pts:
            sb = lambda px=px: C.rrect(ctx, px - w * 0.13, y0 - h * 1.08, w * 0.26, h * 0.52, w * 0.07)
            look.block(ctx, sb, seat, shadow=False)
            C.rect(ctx, px - w * 0.025, y0 - h * 1.04, w * 0.05, h * 0.42, C.mixc(seat, bc, 0.35), w * 0.02)   # a centre stripe
            neon.line(ctx, sb, body, 1.6, glow=0.8, a=0.45)
        # the rear deck: a trapezoid seen from above, lighter toward us, with a soft highlight band
        deck = [(x - w * 0.42, deck_far), (x + w * 0.42, deck_far), (x + w * 0.48, deck_near), (x - w * 0.48, deck_near)]
        C.poly(ctx, deck)
        ctx.set_source(C.lgrad(0, deck_far, 0, deck_near, [(0, C.mixc(bc, ink, 0.35)), (1, C.mixc(bc, s.paper, 0.12))]))
        ctx.fill()
        C.poly(ctx, [(x - w * 0.36, deck_near - h * 0.07), (x + w * 0.36, deck_near - h * 0.07),
                     (x + w * 0.38, deck_near - h * 0.04), (x - w * 0.38, deck_near - h * 0.04)])
        C.fill(ctx, C.alpha(s.paper, 0.18))
        # the rear fascia: from the beltline down to the bumper, wider at the hips
        belt, bump = deck_near, y0 - h * 0.3
        ctx.new_path()
        ctx.move_to(x - w * 0.48, belt)
        ctx.line_to(x + w * 0.48, belt)
        ctx.curve_to(x + w * 0.51, belt + h * 0.08, x + w * 0.51, bump - h * 0.06, x + w * 0.5, bump)
        ctx.line_to(x - w * 0.5, bump)
        ctx.curve_to(x - w * 0.51, bump - h * 0.06, x - w * 0.51, belt + h * 0.08, x - w * 0.48, belt)
        ctx.close_path()
        ctx.set_source(C.lgrad(0, belt, 0, bump, [(0, bc), (1, C.mixc(bc, ink, 0.35))])); ctx.fill()
        neon.line(ctx, lambda: (ctx.move_to(x - w * 0.47, belt), ctx.line_to(x + w * 0.47, belt)), trim, 2.5, glow=1.2, a=0.8)
        # the tail-light bar: a black band with louvred red lamps at both ends
        ly0, ly1 = belt + h * 0.08, belt + h * 0.22
        C.rect(ctx, x - w * 0.46, ly0, w * 0.92, ly1 - ly0, C.mixc(ink, bc, 0.08), h * 0.03)
        for sx_ in (-1, 1):
            a0, a1 = x + sx_ * w * 0.44, x + sx_ * w * 0.16
            l, r_ = min(a0, a1), max(a0, a1)
            neon.halo(ctx, (l + r_) / 2, (ly0 + ly1) / 2, w * 0.16, 'alarm', 0.3)
            for k in range(3):                                     # three slats
                yy = ly0 + (ly1 - ly0) * (0.22 + 0.28 * k)
                neon.line(ctx, lambda yy=yy, l=l, r_=r_: (ctx.move_to(l, yy), ctx.line_to(r_, yy)), 'alarm',
                          h * 0.035, glow=1.6)
        C.rect(ctx, x - w * 0.1, ly0 + h * 0.03, w * 0.2, ly1 - ly0 - h * 0.06, C.mixc(ink, tone('metal'), 0.15), h * 0.02)
        # the plate (blank) and the bumper with a chrome line
        C.rect(ctx, x - w * 0.09, ly1 + h * 0.04, w * 0.18, h * 0.09, C.mixc(s.paper, bc, 0.15), h * 0.015)
        ctx.new_path(); C.rrect(ctx, x - w * 0.09, ly1 + h * 0.04, w * 0.18, h * 0.09, h * 0.015)
        C.stroke(ctx, C.mixc(ink, bc, 0.3), 2)
        C.line(ctx, [(x - w * 0.46, bump - h * 0.02), (x + w * 0.46, bump - h * 0.02)], C.mixc(s.paper, tone('metal'), 0.4), h * 0.018)
        # the diffuser with its fins, and the tyres under the body's sides
        for sx_ in (-1, 1):
            C.rect(ctx, x + sx_ * w * 0.38 - w * 0.085, y0 - h * 0.36, w * 0.17, h * 0.36 - (y0 - y), ink, w * 0.035)
            for k in range(3):                                     # tread grooves catch a little light
                C.rect(ctx, x + sx_ * w * 0.38 - w * 0.07, y0 - h * 0.3 + k * h * 0.09, w * 0.14, h * 0.012,
                       C.mixc(ink, tone('metal'), 0.18))
        C.poly(ctx, [(x - w * 0.42, bump), (x + w * 0.42, bump), (x + w * 0.38, y0 - h * 0.12), (x - w * 0.38, y0 - h * 0.12)])
        C.fill(ctx, C.mixc(ink, bc, 0.1))
        for k in range(-3, 4):
            if abs(k) == 2:
                continue
            fx_ = x + k * w * 0.06
            C.line(ctx, [(fx_, bump + h * 0.02), (fx_, y0 - h * 0.13)], C.mixc(ink, tone('metal'), 0.25), w * 0.006)
        for sx_ in (-1, 1):                                        # exhausts, and their flames
            ex, ey = x + sx_ * w * 0.12, y0 - h * 0.19
            C.circle(ctx, ex, ey, w * 0.026, C.mixc(ink, tone('metal'), 0.6))
            C.circle(ctx, ex, ey, w * 0.017, ink)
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


