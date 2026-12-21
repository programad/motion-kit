"""Car seats: the car seen from its hood, through the windshield, two front seats facing the camera.

An open car (a convertible): the driver sits on screen right behind the steering wheel, the passenger on screen left;
behind them the rear deck in the car's colour and the road running away. o['body'] names the car's colour. dial 0: a calm night behind. dial 1: a red sky and a burning horizon behind them. Anchors:
driver, passenger (x, y = where a seated person's chest bottom is: draw people between back() and front()), wheel
(x, y, r), rear (a box on the sky behind them), horizon, dash_y, person_h.
"""
import math
from motionkit import core as C, look, neon
from motionkit.scenes import tone, fit, landscape, come

STANDINS = {'driver': 'bust', 'passenger': 'bust'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        dash_y = H * 0.8
        return {'driver': (W * 0.69, dash_y + H * 0.02), 'passenger': (W * 0.31, dash_y + H * 0.02),
                'wheel': (W * 0.69, dash_y - H * 0.07, H * 0.17), 'rear': (W * 0.14, H * 0.1, W * 0.72, H * 0.3),
                'horizon': H * 0.3, 'dash_y': dash_y, 'person_h': H * 0.4}
    dash_y = H * 0.7
    return {'driver': (W * 0.73, dash_y + H * 0.015), 'passenger': (W * 0.27, dash_y + H * 0.015),
            'wheel': (W * 0.73, dash_y - H * 0.03, W * 0.17), 'rear': (W * 0.08, H * 0.24, W * 0.84, H * 0.2),
            'horizon': H * 0.38, 'dash_y': dash_y, 'person_h': H * 0.3}


def framings():
    """camera keys: wide (both seats), driver (close on the driver), passenger (close on the passenger)"""
    A = layout()
    dx, dy = A['driver']
    px, py = A['passenger']
    ph = A['person_h']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(1.5, C.W / 2, dy - ph * 0.55),
            'driver': fit(1.9, dx, dy - ph * 0.6),
            'passenger': fit(1.9, px, py - ph * 0.6)}


def back(ctx, t, dial=0.0, **o):
    """the open sky and the road running away behind the car, the car's rear deck in its colour behind the seats, the
    two bucket seats"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    hz = A['horizon']
    bc = s.col(o.get('body', 'primary'))
    with C.bleed():
        neon.sky(ctx, t, dial, hz)
        neon.halo(ctx, W / 2, hz, W * 0.35, 'sunset', 0.5 * dial)      # behind the car the world burns as the dial rises
        neon.mountains(ctx, hz, t, seed=9, amp=H * 0.07)
        neon.grid(ctx, hz, -t, speed=o.get('speed', 1.4))              # the floor runs away from us
        neon.road(ctx, hz, -t, speed=o.get('speed', 1.4), width=W * 0.25)
        for i in range(5):                                              # fires on the horizon behind
            fx_ = W * (0.15 + 0.17 * i)
            k = come(dial, 0.32 + i * 0.13, 0.2)
            if k > 0:
                hh = H * 0.05 * k * (0.7 + 0.3 * C.noise1(t * 3 + i, seed=i))
                C.poly(ctx, [(fx_ - 18, hz), (fx_, hz - hh), (fx_ + 18, hz)]); C.fill(ctx, neon._c('sunset'))
        # the rear deck behind the seats: the car's colour, seen from the front, lighter at its far edge
        ph = A['person_h']
        dy_ = A['driver'][1] - ph * 0.5
        deck = [(-20, dy_ + H * 0.02), (W * 0.1, dy_ - H * 0.03), (W * 0.9, dy_ - H * 0.03), (W + 20, dy_ + H * 0.02),
                (W + 20, H + 20), (-20, H + 20)]
        C.poly(ctx, deck)
        ctx.set_source(C.lgrad(0, dy_ - H * 0.03, 0, dy_ + H * 0.2, [(0, C.mixc(bc, s.paper, 0.1)), (1, C.mixc(bc, s.ink, 0.45))]))
        ctx.fill()
        neon.line(ctx, lambda: (ctx.move_to(W * 0.1, dy_ - H * 0.03), ctx.line_to(W * 0.9, dy_ - H * 0.03)), 'secondary', 2,
                  glow=1.0, a=0.6)
        neon.line(ctx, lambda: (ctx.move_to(W * 0.14, dy_ - H * 0.015), ctx.line_to(W * 0.86, dy_ - H * 0.015)), 'alarm', 3,
                  glow=1.4, a=0.5)                              # the tail-light bar's glow seen over the deck
        C.rect(ctx, W * 0.1, dy_ + H * 0.005, W * 0.8, H * 0.5, C.mixc(tone('night'), s.ink, 0.55), H * 0.03)   # the cockpit
        # the two bucket seats facing us
        seat = C.mixc(tone('night'), s.paper, 0.07)
        for key in ('passenger', 'driver'):
            x, y = A[key]
            sb = lambda x=x, y=y, ph=ph: C.rrect(ctx, x - ph * 0.3, y - ph * 0.82, ph * 0.6, ph * 0.95, ph * 0.16)
            look.block(ctx, sb, seat, shadow=False)
            C.rect(ctx, x - ph * 0.07, y - ph * 0.78, ph * 0.14, ph * 0.85, C.mixc(seat, bc, 0.3), ph * 0.05)   # a centre stripe
            for sx_ in (-1, 1):                                           # side bolsters
                C.rect(ctx, x + sx_ * ph * 0.25 - ph * 0.05, y - ph * 0.7, ph * 0.1, ph * 0.75, C.mixc(seat, s.ink, 0.25), ph * 0.05)
            neon.line(ctx, sb, 'primary', 1.6, glow=1.0, a=0.35)


def front(ctx, t, dial=0.0, **o):
    """the windshield's frame, the car's hood and cowl across the bottom, and the back of the steering wheel in front of
    the driver (o['turn'] in radians turns it)"""
    from motionkit import widgets as Wd
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    dy = A['dash_y']
    bc = s.col(o.get('body', 'primary'))
    frame = C.mixc(s.ink, tone('night'), 0.25)
    with C.bleed():
        if o.get('wheel', True):
            wx, wy, wr = A['wheel']
            C.poly(ctx, [(wx - wr * 0.09, wy), (wx + wr * 0.09, wy), (wx + wr * 0.14, dy + H * 0.05), (wx - wr * 0.14, dy + H * 0.05)])
            C.fill(ctx, C.mixc(s.ink, tone('night'), 0.2))                 # the column, into the dashboard
            Wd.steering_wheel(ctx, wx, wy, wr, rot=0.03 * math.sin(t * 0.7) + o.get('turn', 0.0), sy=0.55, rim='ink',
                              from_back=True)
        # the hood: the car's colour, curving down toward us, with the windshield's base on it
        ctx.new_path(); ctx.move_to(-20, dy)
        ctx.curve_to(W * 0.3, dy - H * 0.03, W * 0.7, dy - H * 0.03, W + 20, dy)
        ctx.line_to(W + 20, H + 20); ctx.line_to(-20, H + 20); ctx.close_path()
        ctx.set_source(C.lgrad(0, dy - H * 0.03, 0, H, [(0, C.mixc(bc, s.ink, 0.2)), (0.15, C.mixc(bc, s.paper, 0.12)), (1, C.mixc(bc, s.ink, 0.3))]))
        ctx.fill()
        C.poly(ctx, [(W * 0.35, H + 20), (W * 0.42, dy + H * 0.04), (W * 0.58, dy + H * 0.04), (W * 0.65, H + 20)])
        C.fill(ctx, C.alpha(s.paper, 0.07))                                # a soft highlight down the hood
        ctx.new_path(); ctx.move_to(-20, dy); ctx.curve_to(W * 0.3, dy - H * 0.03, W * 0.7, dy - H * 0.03, W + 20, dy)
        C.stroke(ctx, frame, H * 0.018)                                     # the windshield's base rail
        neon.line(ctx, lambda: (ctx.move_to(-20, dy), ctx.curve_to(W * 0.3, dy - H * 0.03, W * 0.7, dy - H * 0.03, W + 20, dy)),
                  'secondary', 2, glow=1.2, a=0.6)
        # the windshield's slim frame and a faint glare across the glass
        C.rect(ctx, -20, -20, W + 40, H * 0.035 + 20, frame)
        C.poly(ctx, [(-20, -20), (W * 0.045, -20), (-20, dy)]); C.fill(ctx, frame)
        C.poly(ctx, [(W + 20, -20), (W * 0.955, -20), (W + 20, dy)]); C.fill(ctx, frame)
        g = 0.05 + 0.02 * math.sin(t * 0.5)
        C.poly(ctx, [(W * 0.15, H * 0.035), (W * 0.3, H * 0.035), (W * 0.12, dy), (-20, dy)])
        C.fill(ctx, C.alpha(s.paper, g))
