"""On-call bedroom: a dark bedroom from the side, a bed with a sleeper's bump, a nightstand with the phone, a window.

Someone of the cast sleeps in it (who='pop-sam'); the film sits them up on `edge`. dial 0: asleep in the dark. dial 1: the
phone on the nightstand is lit and buzzing, and its glow reaches the whole room. Anchors: pillow (where the head
rests), phone (x, y: the phone's middle), edge (where someone sits up), window (box), clock, floor, person_h.
Options: sleeper (0..1, default 1), who (the build asleep), head (False: nobody is drawn, the film draws its own
sleeper), buzz (0..1, default follows the dial), hours (the clock, default 3.05), clock (x, y: hang the clock somewhere
else, when lettering needs its place).
"""
import math
import cairo
from motionkit import core as C, figure, look, props
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, bw, bx = H * 0.8, W * 0.5, W * 0.54
        win, clock = (W * 0.72, H * 0.27, W * 0.17, H * 0.3), (W * 0.44, H * 0.2)
    else:
        fl, bw, bx = H * 0.66, W * 0.7, W * 0.62
        win, clock = (W * 0.62, H * 0.24, W * 0.42, H * 0.2), (W * 0.2, H * 0.2)
    ns_h = bw * 0.26
    ns_x = bx - bw * 0.5 - ns_h * 0.55
    my = fl - bw * 0.2
    A = {'floor': fl, 'person_h': bw * 0.85, 'pillow': (bx - bw * 0.36, my - bw * 0.02), 'edge': (bx, my),
         'phone': (ns_x, fl - ns_h - bw * 0.01), 'window': (win[0] - win[2] / 2, win[1] - win[3] / 2, win[2], win[3]), 'clock': clock,
         '_': {'bed': (bx, bw), 'ns': (ns_x, ns_h), 'win': win}}
    return A


def framings():
    """camera keys: wide (bed and nightstand), close (the face on the pillow), insert (the phone)"""
    A = layout()
    bx, bw = A['_']['bed']
    px, py = A['pillow']
    fx, fy = A['phone']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'close': fit(min(2.6, C.W / (bw * 0.5)), px + bw * 0.04, py - bw * 0.05),
            'insert': fit(min(3.2, C.W / (bw * 0.36)), fx, fy - bw * 0.05)}


def back(ctx, t, dial=0.0, **o):
    """the dark wall and floor, the window with the night, the clock, the nightstand with the phone, the bed"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.smooth(C.clamp(dial))
    fl = A['floor']
    bx, bw = A['_']['bed']
    nx, nh = A['_']['ns']
    dark = C.mixc(tone('night'), s.ink, 0.3)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(tone('wall'), dark, 0.78))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(tone('wood'), dark, 0.72))
        C.rect(ctx, -300, fl - bw * 0.014, W + 600, bw * 0.014, C.mixc(s.paper, dark, 0.72))
    wx, wy, ww, wh = A['_']['win']
    props.window(ctx, wx, wy, ww, wh, night=1.0, t=t)
    with C.bleed():                                           # the moonlight the window lays on the floor
        ctx.set_source(C.lgrad(0, fl, 0, H, [(0, C.alpha(tone('sky'), 0.1 + 0.05 * C.wob(t, 0.25))), (1, C.alpha(tone('sky'), 0.0))]))
        C.poly(ctx, [(wx - ww * 0.4, fl), (wx + ww * 0.4, fl), (wx + ww * 0.1, H + 50), (wx - ww * 0.9, H + 50)]); ctx.fill()
    props.wall_clock(ctx, *o.get('clock', A['clock']), bw * 0.055, o.get('hours', 3.05), t)
    with C.bleed():
        props.rug(ctx, bx - bw * 0.1, fl + (H - fl) * 0.45, bw * 0.9, (H - fl) * 0.4, col='soft', trim='primary')
    props.nightstand(ctx, nx, fl, nh)
    props.cup(ctx, nx + nh * 0.22, fl - nh, nh * 0.2, 'accent', steam=0.0, kind='glass')
    props.phone(ctx, nx - nh * 0.1, fl - nh, nh * 0.34, on=d, lying=True, buzz=o.get('buzz', d), t=t)
    breath = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 3.6)          # the duvet rises and falls: someone is asleep under it
    sl = o.get('sleeper', 1.0)
    there = C.smooth(C.lin(sl, 0.4, 0.6)) if o.get('head', True) else 0.0

    def asleep(pillow, my):
        # a person of the cast on their back, sunk into the mattress, the head on the pillow, the arms under the
        # duvet, which comes up to the chest
        who, arm = o.get('who', 'pop-sam'), dict(flex=0, abd=4, elbow=4)
        h = bw * 0.72 * figure.height_of(who) / figure.height_of('pop-sam')

        def person(c):
            figure.lie(c, pillow[0] + h * 0.35, my + bw * 0.04, h, who, on='back', head='left', pillow=bw * 0.045,
                       expr='sleepy', t=t, armR=arm, armL=arm)
        C.group(ctx, lambda: person(ctx), there)
        under = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)      # how high they reach under the duvet
        c = cairo.Context(under)
        c.rectangle(pillow[0] + bw * 0.1, 0, bw, my + bw); c.clip()
        person(c)
        return my + (under.ink_extents()[1] - my) * there

    props.bed(ctx, bx, fl, bw, sleeper=sl * (0.8 + 0.2 * breath), lying=asleep if there > 0.004 else None)
    with C.bleed():                                           # the room stays dark; the phone's light opens it
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.shade(tone('night'), -0.5), 0.42 - 0.2 * d))
    if d > 0.01:
        fx, fy = A['phone']
        k = 0.92 + 0.08 * C.wob(t, 0.9)
        with C.bleed():
            glow(ctx, fx, fy - nh * 0.3, max(W, H) * 0.75, tone('glow'), 0.34 * d * k)
            glow(ctx, fx, fy - nh * 0.2, bw * 0.3, tone('glow'), 0.4 * d * k)


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the bed"""
    return None
