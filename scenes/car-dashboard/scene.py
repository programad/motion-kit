"""Car dashboard: the driver's view of the road to the sun through the windshield, and the dashboard below.

The gauge hole, the centre screen and the radio are left empty for the film (a widgets.speedometer, its own words).
dial 0: a calm neon night. dial 1: a red sky ahead and warning lights blinking on the dash. Anchors: windshield (box),
horizon, gauge (x, y, r), screen (box), radio (box), dash_top (x, y: a spot on the dashboard's top, for a note or a
button), glovebox (box), wheel (x, y, r), mirror (x, y).
"""
import math
from motionkit import core as C, look, neon
from motionkit.scenes import tone, fit, landscape


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        dy = H * 0.6
        return {'windshield': (0, 0, W, dy), 'horizon': H * 0.4, 'dash_y': dy, 'gauge': (W * 0.27, H * 0.79, H * 0.105),
                'screen': (W * 0.47, H * 0.66, W * 0.16, H * 0.15), 'radio': (W * 0.48, H * 0.84, W * 0.14, H * 0.09),
                'dash_top': (W * 0.66, dy + H * 0.035), 'glovebox': (W * 0.7, H * 0.74, W * 0.24, H * 0.13),
                'wheel': (W * 0.27, H * 1.0, H * 0.36), 'mirror': (W * 0.5, H * 0.08)}
    dy = H * 0.52
    return {'windshield': (0, 0, W, dy), 'horizon': H * 0.33, 'dash_y': dy, 'gauge': (W * 0.3, H * 0.63, W * 0.2),
            'screen': (W * 0.56, H * 0.56, W * 0.36, H * 0.12), 'radio': (W * 0.58, H * 0.71, W * 0.32, H * 0.07),
            'dash_top': (W * 0.75, dy + H * 0.02), 'glovebox': (W * 0.1, H * 0.84, W * 0.8, H * 0.1),
            'wheel': (W * 0.3, H * 0.98, W * 0.4), 'mirror': (W * 0.5, H * 0.06)}


def framings():
    """camera keys: wide (the driver's view), close (the gauge), screen (the centre screen and radio), dash (its top)"""
    A = layout()
    gx, gy, gr = A['gauge']
    sx, sy, sw, sh = A['screen']
    rx, ry, rw, rh = A['radio']
    px, py = A['dash_top']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(max(1.3, C.H / (gr * 3.2)), gx, gy),
            'screen': fit(1.8, sx + sw / 2, (sy + ry + rh) / 2),
            'dash': fit(2.0, px, py - C.H * 0.04)}


def _dash_path(ctx, A):
    """the dashboard's outline: a long soft hump under the windshield, down past the bottom of the picture"""
    W, H = C.W, C.H
    dy = A['dash_y']
    gx, gy, gr = A['gauge']
    ctx.move_to(-20, dy + H * 0.04)
    ctx.curve_to(W * 0.1, dy - H * 0.01, gx - gr * 1.6, dy - H * 0.05, gx, dy - H * 0.05)      # the hood over the gauge
    ctx.curve_to(gx + gr * 1.6, dy - H * 0.05, W * 0.45, dy, W * 0.6, dy)
    ctx.line_to(W + 20, dy + H * 0.01)
    ctx.line_to(W + 20, H + 20); ctx.line_to(-20, H + 20); ctx.close_path()


def back(ctx, t, dial=0.0, **o):
    """the night road beyond the glass, the windshield frame, the mirror and the dashboard with its empty holes"""
    A = layout()
    W, H = C.W, C.H
    s = look.S()
    hz = A['horizon']
    speed = o.get('speed', 1.4)
    with C.bleed():
        neon.sky(ctx, t, dial, hz)
        r = min(W, H) * 0.2
        neon.sun(ctx, W * 0.55, hz - r * 0.3, r, t, dial)
        neon.mountains(ctx, hz, t, seed=6, amp=H * 0.09)
        if o.get('road', True):
            end = o.get('end')
            cut = None if not end else C.clamp(1 - end, 0.02, 1.0)
            neon.grid(ctx, hz, t, speed=speed, vx=W * 0.55, end=cut)
            bottom = H + 400
            top = hz if not end else hz + (bottom - hz) * (1 - cut)
            if end:
                C.rect(ctx, -600, hz - 2, W + 1200, top - hz + 2, C.mixc(s.ink, tone('night'), 0.3))
                neon.line(ctx, lambda: (ctx.move_to(-600, top), ctx.line_to(W + 600, top)), 'alarm', 4, glow=2.2)
            neon.road(ctx, hz, t, speed=speed, vx=W * 0.55, width=W * 0.32, top=top)
        # the windshield frame of an open car: a slim top bar and two slim pillars, the sky above it
        frame = C.mixc(s.ink, tone('night'), 0.25)
        C.rect(ctx, -20, H * 0.02, W + 40, H * 0.035, frame)
        for sx_ in (-1, 1):
            x0 = W / 2 + sx_ * W * 0.47
            C.poly(ctx, [(x0, H * 0.02), (x0 + sx_ * W * 0.035, H * 0.02), (W / 2 + sx_ * (W * 0.62), A['dash_y'] + 40),
                         (W / 2 + sx_ * (W * 0.57), A['dash_y'] + 40)]); C.fill(ctx, frame)
        neon.line(ctx, lambda: (ctx.move_to(-20, H * 0.055), ctx.line_to(W + 20, H * 0.055)), 'secondary', 2, glow=1.0, a=0.4)
        C.poly(ctx, [(W * 0.08, H * 0.06), (W * 0.2, H * 0.06), (W * 0.1, A['dash_y']), (-20, A['dash_y'])])   # glare
        C.fill(ctx, C.alpha(s.paper, 0.04))
        # the rear-view mirror on its stem, with a sliver of the road behind in it
        mx, my = A['mirror']
        mw, mh = W * 0.14, H * 0.055
        C.rect(ctx, mx - 6, -10, 12, my - mh / 2 + 10, frame)
        look.block(ctx, lambda: C.rrect(ctx, mx - mw / 2, my - mh / 2, mw, mh, mh * 0.4), frame, shadow=False)
        with C.clip(ctx, lambda: C.rrect(ctx, mx - mw / 2 + 6, my - mh / 2 + 6, mw - 12, mh - 12, mh * 0.3)):
            C.rect(ctx, mx - mw / 2, my - mh / 2, mw, mh, C.mixc(neon._c('sky'), neon._c('alarm'), 0.6 * dial))
            C.rect(ctx, mx - mw / 2, my, mw, mh, C.mixc(s.ink, tone('night'), 0.4))
        # the dashboard
        dash = C.mixc(tone('night'), s.ink, 0.35)
        ctx.new_path(); _dash_path(ctx, A)
        ctx.set_source(C.lgrad(0, A['dash_y'] - H * 0.05, 0, H, [(0, C.mixc(dash, s.paper, 0.06)), (0.35, dash), (1, C.mixc(dash, s.ink, 0.4))]))
        ctx.fill()
        ctx.save(); ctx.new_path(); _dash_path(ctx, A); ctx.clip()                 # the painted cowl: a body-colour strip on top
        ctx.new_path(); _dash_top_line(ctx, A); C.stroke(ctx, C.mixc(neon._c('primary'), s.ink, 0.15), H * 0.05, cap_round=False)
        ctx.restore()
        neon.line(ctx, lambda: _dash_top_line(ctx, A), 'primary', 3, glow=1.8, a=0.8)
        # the gauge in its binnacle under a hood, the screen and the radio: dark, framed, empty
        gx, gy, gr = A['gauge']
        ctx.new_path(); ctx.move_to(gx - gr * 1.55, gy - gr * 0.2)
        ctx.curve_to(gx - gr * 1.45, gy - gr * 1.75, gx + gr * 1.45, gy - gr * 1.75, gx + gr * 1.55, gy - gr * 0.2)
        ctx.close_path(); C.fill(ctx, C.mixc(dash, s.ink, 0.25))
        neon.line(ctx, lambda: (ctx.move_to(gx - gr * 1.55, gy - gr * 0.2),
                                ctx.curve_to(gx - gr * 1.45, gy - gr * 1.75, gx + gr * 1.45, gy - gr * 1.75, gx + gr * 1.55, gy - gr * 0.2)),
                  'soft', 2, glow=0.8, a=0.5)
        C.circle(ctx, gx, gy, gr * 1.12, C.mixc(dash, s.ink, 0.5))
        neon.line(ctx, lambda: (ctx.new_sub_path(), ctx.arc(gx, gy, gr * 1.12, 0, C.TAU)), 'secondary', 2.5, glow=1.4, a=0.7)
        for box, edge in ((A['screen'], 'secondary'), (A['radio'], 'soft')):
            bx, by, bw, bh = box
            look.block(ctx, lambda bx=bx, by=by, bw=bw, bh=bh: C.rrect(ctx, bx - 8, by - 8, bw + 16, bh + 16, 14),
                       C.mixc(dash, s.ink, 0.5), shadow=False)
            C.rect(ctx, bx, by, bw, bh, tone('screen'), 8)
            neon.line(ctx, lambda bx=bx, by=by, bw=bw, bh=bh: C.rrect(ctx, bx - 8, by - 8, bw + 16, bh + 16, 14), edge, 2,
                      glow=1.2, a=0.5)
        # the vents and the glove box
        gbx, gby, gbw, gbh = A['glovebox']
        look.block(ctx, lambda: C.rrect(ctx, gbx, gby, gbw, gbh, 16), C.mixc(dash, s.paper, 0.05), shadow=False)
        C.rect(ctx, gbx + gbw * 0.42, gby + gbh * 0.18, gbw * 0.16, gbh * 0.12, C.mixc(dash, s.paper, 0.25), 6)
        for i in range(4):
            vy = gby - H * 0.06 + i * H * 0.012
            C.rect(ctx, gbx + gbw * 0.1, vy, gbw * 0.8, H * 0.005, C.alpha(s.ink, 0.6), 2)
        # warning lights: a row of small lamps that start blinking as the dial rises
        n = 5
        for i in range(n):
            lx = gx - gr * 0.7 + i * gr * 0.35
            ly = gy - gr * 1.28
            lit = C.smooth(C.clamp((dial - (i + 1) / (n + 1)) * 8))                  # a lamp fades in as the dial passes it
            on = lit * C.smooth(C.clamp((math.sin(t * 7 + i * 1.3) + 0.6) / 0.8))     # and blinks with eased edges
            C.circle(ctx, lx, ly, gr * 0.07, C.mixc(C.mixc(dash, s.ink, 0.4), neon._c('alarm'), on))
            if on > 0.01:
                neon.halo(ctx, lx, ly, gr * 0.22, 'alarm', 0.35 * on)


def _dash_top_line(ctx, A):
    """the dashboard's top edge alone, as an open path (for its neon trim)"""
    W, H = C.W, C.H
    dy = A['dash_y']
    gx, gy, gr = A['gauge']
    ctx.move_to(-20, dy + H * 0.04)
    ctx.curve_to(W * 0.1, dy - H * 0.01, gx - gr * 1.6, dy - H * 0.05, gx, dy - H * 0.05)
    ctx.curve_to(gx + gr * 1.6, dy - H * 0.05, W * 0.45, dy, W * 0.6, dy)
    ctx.line_to(W + 20, dy + H * 0.01)


def front(ctx, t, dial=0.0, **o):
    """the steering wheel in front of everything (the gauge seen through its top), turning a little with the road;
    o['turn'] adds a turn in radians"""
    from motionkit import widgets as Wd
    A = layout()
    wx, wy, wr = A['wheel']
    turn = 0.04 * math.sin(t * 0.7) + o.get('turn', 0.0)
    with C.bleed():
        C.rect(ctx, wx - wr * 0.12, wy, wr * 0.24, C.H, C.mixc(look.S().ink, tone('night'), 0.2))       # the column
        Wd.steering_wheel(ctx, wx, wy, wr, rot=turn, rim='ink')
