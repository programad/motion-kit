"""Kitchen and coffee machine: a small office kitchen with a counter, wall cupboards, a coffee machine, a fridge.

The film stands people on `drinker` (at the machine) and `queue_1` .. `queue_3` (feet) and writes on the fridge notes
(`notes(dial)` gives their boxes). dial 0: a full pot, one note, mid-morning. dial 1: the pot empty and its light
off, twelve notes on the fridge, the clock at the end of the day, the bin's lid up. Anchors: drinker, queue_1,
queue_2, queue_3, machine (the pot's box), fridge (the door's box), clock, counter (y of the worktop), person_h.
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, pieces, come

STANDINS = {'drinker': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.84, H * 0.5
        A = {'floor': fl, 'person_h': ph, 'fr': (W * 0.13, fl, ph * 1.12), 'cnt': (W * 0.24, W * 1.2, fl, ph * 0.52),
             'mach': (W * 0.5, ph * 0.36), 'clock': (W * 0.13, H * 0.15), 'win': (W * 0.32, H * 0.2, W * 0.15, H * 0.22), 'drinker': (W * 0.66, fl + H * 0.06),
             'queue_1': (W * 0.78, fl + H * 0.07), 'queue_2': (W * 0.87, fl + H * 0.07), 'queue_3': (W * 0.95, fl + H * 0.07),
             'bin': (W * 0.29, fl), 'cup': (W * 0.44, W * 1.2, H * 0.1, H * 0.2), 'plant': W * 0.84}
    else:
        fl, ph = H * 0.74, H * 0.3
        A = {'floor': fl, 'person_h': ph, 'fr': (W * 0.2, fl, ph * 1.12), 'cnt': (W * 0.4, W * 1.3, fl, ph * 0.52),
             'mach': (W * 0.62, ph * 0.36), 'clock': (W * 0.2, H * 0.32), 'win': (W * 0.21, H * 0.15, W * 0.3, H * 0.13), 'drinker': (W * 0.86, fl + H * 0.06),
             'queue_1': (W * 0.6, fl + H * 0.12), 'queue_2': (W * 0.4, fl + H * 0.13), 'queue_3': (W * 0.2, fl + H * 0.14),
             'bin': (W * 0.47, fl + H * 0.0), 'cup': (W * 0.42, W * 1.3, H * 0.3, H * 0.11), 'plant': W * 0.9}
    x0, x1, y, h = A['cnt']
    A['counter'] = y - h * 1.06
    mx, mh = A['mach']
    w = mh * 0.62
    A['machine'] = (mx + w * 0.2 - w * 0.23, A['counter'] - mh * 0.1 - mh * 0.44, w * 0.46, mh * 0.44)
    fx, fy, fh = A['fr']
    fw = fh * 0.44
    A['fridge'] = (fx - fw * 0.3, fy - fh * 0.66, fw * 0.74, fh * 0.6)
    A['_'] = {k: A.pop(k) for k in ('cnt', 'cup', 'mach', 'fr', 'bin', 'plant', 'win')}      # the scene's own geometry
    return A


def notes(dial):
    """the blank boxes of the notes on the fridge at this dial, oldest first: [(x, y, w, h)]"""
    A = layout()
    x, y, w, h = A['fridge']
    n = int(round(_count(dial)))
    nw, nh = w / 3 * 0.8, h / 4 * 0.78
    return [(x + (i % 3) * w / 3 + w / 3 * 0.1 + nw * 0.1, y + (i // 3) * h / 4 + h / 4 * 0.12 + nh * 0.24, nw * 0.8, nh * 0.6) for i in range(n)]


def _count(dial):
    """how many notes are on the fridge at this dial; a fraction while one is being stuck on"""
    return 1 + sum(q for _, q in pieces(11, C.clamp(dial)))


def framings():
    """camera keys: wide (the kitchen), medium (the machine and who waits), close (the machine), insert (the fridge door)"""
    A = layout()
    mx, my, mw, mh = A['machine']
    fx, fy, fw, fh = A['fridge']
    dx, dy = A['drinker']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.35, (mx + dx) / 2, A['counter'] - A['person_h'] * 0.1),
            'close': fit(2.6, mx + mw * 0.2, my + mh * 0.3),
            'insert': fit(min(C.W / (fw * 2.2), C.H / (fh * 1.5)), fx + fw / 2, fy + fh / 2)}


def back(ctx, t, dial=0.0, **o):
    """the tiled wall, cupboards, the clock, the fridge with its notes, the counter with the machine, sink and plant"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    late = C.smooth(d)
    fl = A['floor']
    wall = C.mixc(tone('wall'), C.mixc(s.accent, s.ink, 0.3), 0.14 * late)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, tone('floor'))
        ts = A['person_h'] * 0.2                              # floor tiles
        for k in range(-4, int(W / ts) + 8):
            C.line(ctx, [(k * ts + (H - fl) * 0.0, fl), (W / 2 + (k * ts - W / 2) * 1.6, H + 60)], C.alpha(s.ink, 0.08), 3)
        for k in range(1, 4):
            yy = fl + (H - fl) * (k / 3.5) ** 1.5
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.08), 3)
    x0, x1, y, h = A['_']['cnt']
    # the splashback tiles between the counter and the cupboards
    cx0, cx1, cy, ch = A['_']['cup']
    with C.bleed():
        sy0, sy1 = cy + ch, A['counter']
        C.rect(ctx, x0, sy0, x1 - x0, sy1 - sy0, C.mixc(s.paper, wall, 0.45))
        tsz = (sy1 - sy0) / 4
        for k in range(int((x1 - x0) / tsz) + 2):
            C.line(ctx, [(x0 + k * tsz, sy0), (x0 + k * tsz, sy1)], C.alpha(s.ink, 0.06), 2)
        for k in range(1, 4):
            C.line(ctx, [(x0, sy0 + k * tsz), (x1, sy0 + k * tsz)], C.alpha(s.ink, 0.06), 2)
        # the wall cupboards
        look.block(ctx, lambda: ctx.rectangle(cx0, cy, cx1 - cx0, ch), C.mixc(s.soft, s.paper, 0.35), shadow=False)
        dw = ch * 0.8
        for k in range(int((cx1 - cx0) / dw) + 1):
            C.rect(ctx, cx0 + k * dw + dw * 0.06, cy + ch * 0.08, dw * 0.88, ch * 0.84, C.alpha(s.ink, 0.06), ch * 0.03)
            C.rect(ctx, cx0 + k * dw + dw * (0.82 if k % 2 == 0 else 0.12), cy + ch * 0.6, dw * 0.05, ch * 0.22, tone('metal'), dw * 0.025)
        C.rect(ctx, cx0, cy + ch, cx1 - cx0, ch * 0.05, C.alpha(s.ink, 0.15))
    props.window(ctx, *A['_']['win'], night=0.85 * C.smooth(C.clamp(d * 2 - 1)), t=t, curtains=None)
    props.wall_clock(ctx, *A['clock'], A['person_h'] * 0.11, 10.2 + 8.5 * late, t)
    fx, fy, fh = A['_']['fr']
    props.fridge(ctx, fx, fy, fh, notes=_count(d), t=t)
    bx, by = A['_']['bin']
    props.bin(ctx, bx, by, A['person_h'] * 0.36, lid=C.clamp(d * 2 - 0.8))
    with C.bleed():
        props.counter(ctx, x0, x1, y, h)
    # the sink's tap, a plant by the window end of the counter
    top = A['counter']
    px = A['_']['plant']
    props.plant(ctx, px, top, A['person_h'] * 0.3, 'snake', pot='soft', t=t, shadow=False)
    mx, mh = A['_']['mach']
    props.coffee_machine(ctx, mx, top, mh, pot=1.0 - C.smooth(C.clamp(d * 1.25)), t=t, on=1.0 - C.smooth(C.clamp(d * 4 - 2.9)))
    # daylight through the window warms and cools the room as clouds pass
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(s.accent, 0.035 * (0.5 + 0.5 * math.sin(t * 1.3)) * (1 - 0.7 * late)))
    # mugs waiting on the counter: more of them as the pot runs dry
    from motionkit import widgets as Wd
    for i in range(4):
        k = C.out_back(come(d, (1.1 + i * 0.6) / 3.5, 0.12))
        if k > 0.01:
            ux = mx + mh * (0.75 + 0.3 * i)
            with C.grow_from(ctx, ux, top, k):
                Wd.mug(ctx, ux, top, mh * 0.26, fill=('accent', 'paper', 'secondary', 'soft')[i], t=t)


def front(ctx, t, dial=0.0, **o):
    """nothing stands in front of the cast here: the queue is the foreground"""
    return None
