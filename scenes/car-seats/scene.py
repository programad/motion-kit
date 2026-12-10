"""Car seats: the car seen from its hood, through the windshield, two front seats facing the camera.

The driver sits on screen right behind the steering wheel, the passenger on screen left; through the rear window the
road runs away behind them. dial 0: a calm night behind. dial 1: a red sky and a burning horizon behind them. Anchors:
driver, passenger (x, y = where a seated person's chest bottom is: draw people between back() and front()), wheel
(x, y, r), rear (the rear window box), horizon, dash_y, person_h.
"""
import math
from motionkit import core as C, look, neon
from motionkit.scenes import tone, fit, landscape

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
    """the road behind the car through the rear window, the cabin, the seats"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    hz = A['horizon']
    cabin = C.mixc(tone('night'), s.ink, 0.45)
    with C.bleed():
        C.rect(ctx, -20, -20, W + 40, H + 40, cabin)
        rx, ry, rw, rh = A['rear']
        with C.clip(ctx, lambda: C.rrect(ctx, rx, ry, rw, rh, rh * 0.18)):
            neon.sky(ctx, t, dial, hz)
            # behind the car the world burns as the dial rises: a red glow along the horizon
            neon.halo(ctx, W / 2, hz, W * 0.35, 'sunset', 0.5 * dial)
            neon.mountains(ctx, hz, t, seed=9, amp=H * 0.07)
            neon.grid(ctx, hz, -t, speed=o.get('speed', 1.4))          # the floor runs away from us
            neon.road(ctx, hz, -t, speed=o.get('speed', 1.4), width=W * 0.25)
            for i in range(5):                                          # fires on the horizon behind
                fx_ = rx + rw * (0.15 + 0.17 * i)
                k = C.clamp((dial - 0.2 - i * 0.1) * 3)
                if k > 0:
                    hh = H * 0.05 * k * (0.7 + 0.3 * C.noise1(t * 3 + i, seed=i))
                    C.poly(ctx, [(fx_ - 18, hz), (fx_, hz - hh), (fx_ + 18, hz)]); C.fill(ctx, neon._c('sunset'))
        neon.line(ctx, lambda: C.rrect(ctx, rx, ry, rw, rh, rh * 0.18), 'secondary', 2, glow=1.2, a=0.5)
        # the two seat backs and headrests, facing us
        seat = C.mixc(tone('night'), s.paper, 0.06)
        for key in ('passenger', 'driver'):
            x, y = A[key]
            ph = A['person_h']
            look.block(ctx, lambda x=x, y=y, ph=ph: C.rrect(ctx, x - ph * 0.3, y - ph * 0.78, ph * 0.6, ph * 0.9, ph * 0.12),
                       seat, shadow=False)
            look.block(ctx, lambda x=x, y=y, ph=ph: C.rrect(ctx, x - ph * 0.14, y - ph * 1.0, ph * 0.28, ph * 0.2, ph * 0.07),
                       seat, shadow=False)
            neon.line(ctx, lambda x=x, y=y, ph=ph: C.rrect(ctx, x - ph * 0.3, y - ph * 0.78, ph * 0.6, ph * 0.9, ph * 0.12),
                      'primary', 1.6, glow=1.0, a=0.35)


def front(ctx, t, dial=0.0, **o):
    """the dashboard top across the bottom, the steering wheel in front of the driver (o['turn'] in radians turns it),
    the windshield's frame"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    dy = A['dash_y']
    frame = C.mixc(s.ink, tone('night'), 0.25)
    with C.bleed():
        # the dashboard seen from the front: a dark band with the trim
        ctx.new_path(); ctx.move_to(-20, dy)
        ctx.curve_to(W * 0.3, dy - H * 0.03, W * 0.7, dy - H * 0.03, W + 20, dy)
        ctx.line_to(W + 20, H + 20); ctx.line_to(-20, H + 20); ctx.close_path()
        C.fill(ctx, C.mixc(tone('night'), s.ink, 0.3))
        neon.line(ctx, lambda: (ctx.move_to(-20, dy), ctx.curve_to(W * 0.3, dy - H * 0.03, W * 0.7, dy - H * 0.03, W + 20, dy)),
                  'primary', 3, glow=1.8, a=0.8)
        if o.get('wheel', True):
            wx, wy, wr = A['wheel']
            with C.at(ctx, wx, wy, sy=0.55, rot=0.03 * math.sin(t * 0.7) + o.get('turn', 0.0)):     # seen from the front, tilted toward us
                ctx.new_path(); ctx.arc(0, 0, wr, 0, C.TAU); ctx.new_sub_path(); ctx.arc_negative(0, 0, wr * 0.84, C.TAU, 0)
                C.fill(ctx, C.mixc(s.ink, tone('night'), 0.1))
                C.rect(ctx, -wr, -wr * 0.06, wr * 2, wr * 0.12, C.mixc(s.ink, tone('night'), 0.1))
                C.circle(ctx, 0, 0, wr * 0.22, C.mixc(s.ink, tone('night'), 0.2))
                neon.line(ctx, lambda: (ctx.new_sub_path(), ctx.arc(0, 0, wr, 0, C.TAU)), 'secondary', 2.5, glow=1.4, a=0.7)
            C.rect(ctx, wx - wr * 0.08, wy, wr * 0.16, dy - wy + H * 0.2, C.mixc(s.ink, tone('night'), 0.1))
        # the windshield's frame and a faint glare across the glass
        C.rect(ctx, -20, -20, W + 40, H * 0.05 + 20, frame)
        C.poly(ctx, [(-20, -20), (W * 0.07, -20), (-20, dy)]); C.fill(ctx, frame)
        C.poly(ctx, [(W + 20, -20), (W * 0.93, -20), (W + 20, dy)]); C.fill(ctx, frame)
        g = 0.05 + 0.02 * math.sin(t * 0.5)
        C.poly(ctx, [(W * 0.15, H * 0.05), (W * 0.3, H * 0.05), (W * 0.12, dy), (-20, dy)])
        C.fill(ctx, C.alpha(s.paper, g))
