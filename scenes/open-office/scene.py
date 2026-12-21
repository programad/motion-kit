"""Open-plan office: rows of desks seen from the front, monitors back to the camera, heads above the screens.

The film sits its people on desk_1..3 (the bottom of the chest, behind the front row's monitors), stands the boss
on `boss` (feet, by the glass door) and puts marks on the monitors' backs (screen_1..3, boxes). dial 0: quiet rows.
dial 1: chaos: the back row's plain heads stand up, paper flies, the glow behind the screens turns to the alarm
colour. Anchors: desk_1..3, screen_1..3, boss, door (box), clock, floor, person_h. Options: paper (0..1, default
follows the dial), door (0..1 opens the glass door).
"""
import math
from motionkit import core as C, extras, look, props
from motionkit.scenes import tone, fit, landscape, glow, come

STANDINS = {'desk_1': ('bust', 0.8), 'desk_2': ('bust', 0.8), 'desk_3': ('bust', 0.8), 'boss': 'stand'}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        fl, ph = H * 0.62, H * 0.38
        xs = (W * 0.3, W * 0.54, W * 0.78)
        dw, ty = W * 0.22, H * 0.74
        door, boss, clock = (W * 0.04, fl - ph * 1.25, ph * 0.62, ph * 1.25), (W * 0.1, fl + H * 0.06), (W * 0.9, H * 0.12)
    else:
        fl, ph = H * 0.6, H * 0.25
        xs = (W * 0.02, W * 0.5, W * 0.98)
        dw, ty = W * 0.45, H * 0.83
        door, boss, clock = (W * 0.06, fl - ph * 1.25, ph * 0.62, ph * 1.25), (W * 0.24, fl + H * 0.03), (W * 0.84, H * 0.1)
    A = {'floor': fl, 'person_h': ph, 'boss': boss, 'door': door, 'clock': clock}
    mw = dw * 0.46
    for i, x in enumerate(xs):
        A[f'desk_{i + 1}'] = (x, ty - mw * 0.2)
        A[f'screen_{i + 1}'] = (x - mw / 2, ty - mw * 0.16 - mw * 0.62, mw, mw * 0.62)
    A['_'] = {'xs': xs, 'dw': dw, 'ty': ty, 'mw': mw}
    return A


def framings():
    """camera keys: wide (the floor), medium (along the front row), close (one desk)"""
    A = layout()
    G = A['_']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.3, G['xs'][1], G['ty'] - A['person_h'] * 0.25),
            'close': fit(min(2.3, C.W / (G['dw'] * 1.15)), G['xs'][1], G['ty'] - A['person_h'] * 0.3)}


def _chaos(dial):
    return C.smooth(C.clamp((dial - 0.25) / 0.6))


def back(ctx, t, dial=0.0, **o):
    """the wall with its windows, strip lights, the clock, the glass door, the back row with heads above the screens"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    k = _chaos(d)
    fl, ph = A['floor'], A['person_h']
    G = A['_']
    alarm = tone('alarm')
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.mixc(tone('wall'), alarm, 0.1 * k))
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, C.mixc(C.mixc(tone('floor'), s.secondary, 0.1), s.ink, 0.12))
        for q in range(1, 6):
            yy = fl + (H - fl) * (q / 6) ** 1.5
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.06), 3)
        C.rect(ctx, -300, fl - ph * 0.03, W + 600, ph * 0.03, C.mixc(s.paper, s.ink, 0.12))
        # strip lights along the ceiling: they hum, and flicker when it all goes wrong
        for i in range(-1, 5):
            lx = W * (0.08 + 0.26 * i)
            fl_ = 0.9 + 0.1 * C.wob(t, 0.5, i) - 0.5 * k * max(0.0, math.sin(t * 9 + i * 2.1)) * (i % 2)
            C.rect(ctx, lx, H * 0.035, W * 0.16, H * 0.014, C.mixc(C.mixc(s.muted, s.paper, 0.5), s.paper, C.clamp(fl_)), H * 0.006)
            glow(ctx, lx + W * 0.08, H * 0.04, W * 0.14, s.paper, 0.25 * C.clamp(fl_))
    n_win = 3 if landscape() else 2
    for i in range(n_win):
        wx = W * (0.36 + 0.21 * i) if landscape() else W * (0.5 + 0.34 * i)
        props.window(ctx, wx, fl - ph * 1.0, ph * 0.46, ph * 0.62, night=0.0, t=t + i * 3, curtains=None, blind=0.3 + 0.15 * (i % 2))
    props.wall_clock(ctx, *A['clock'], ph * 0.1, 9.2 + 8.5 * d, t)
    with C.bleed():                                           # daylight from the windows breathes over the wall and the floor
        a_ = 0.12 + 0.1 * math.sin(t * 0.45)
        ctx.set_source(C.lgrad(0, fl - ph, 0, H, [(0, C.alpha(s.paper, a_)), (1, C.alpha(s.paper, 0.0))]))
        ctx.rectangle(-300, fl - ph, W + 600, H - fl + ph + 300); ctx.fill()
    # the glass door the boss comes through
    dx, dy, dw_, dh = A['door']
    op = C.smooth(C.clamp(o.get('door', 0.0)))
    C.rect(ctx, dx - dw_ * 0.06, dy - dw_ * 0.06, dw_ * 1.12, dh + dw_ * 0.06, C.mixc(s.ink, s.muted, 0.35), dw_ * 0.03)
    C.rect(ctx, dx, dy, dw_, dh, C.mixc(tone('wall'), s.ink, 0.35))
    C.rect(ctx, dx, dy, dw_ * (1 - 0.8 * op), dh, C.alpha(C.mixc(tone('sky'), s.paper, 0.4), 0.75))
    C.poly(ctx, [(dx + dw_ * 0.15 * (1 - op), dy + dh * 0.5), (dx + dw_ * 0.5 * (1 - op), dy + dh * 0.05), (dx + dw_ * 0.68 * (1 - op), dy + dh * 0.05), (dx + dw_ * 0.3 * (1 - op), dy + dh * 0.5)])
    C.fill(ctx, C.alpha(s.paper, 0.25))
    C.rect(ctx, dx + dw_ * (1 - 0.8 * op) - dw_ * 0.12, dy + dh * 0.48, dw_ * 0.05, dh * 0.12, C.mixc(s.ink, s.muted, 0.3), dw_ * 0.02)
    # the back row: smaller, a step up the floor, a plain head above every screen
    by = fl + (G['ty'] - fl) * 0.16
    sc = 0.62
    xs = G['xs']
    step = (xs[1] - xs[0])
    r = C.rnd(6)
    for j in range(-1, 5):
        x = xs[0] - step * 0.5 + j * step * sc * 1.25 + step * 0.4
        if x < A['door'][0] + A['door'][2] + G['dw'] * 0.2 and landscape():
            continue
        up = come(d, (0.38, 0.57, 0.68)[j % 3], 0.14)                         # they stand up one after the other
        hh = ph * 0.92                                                          # a little bigger than the desks, so a head shows over its screen
        props.office_chair(ctx, x, by, ph * 0.82 * sc, col=('secondary', 'primary')[j % 2], turn=0.5 * up * (1 if j % 2 else -1), shadow=False)
        # sitting, then up on the feet: the same body, lower while it sits (the desk hides the knees)
        extras.stander(ctx, x, by + ph * 0.02, hh, C.mixc(extras.clothes(j + 2), s.ink, 0.1), t, j + 1, view='front', arms=False, shadow=False,
                       down=0.2 * (1 - up))
        a = props.desk(ctx, x, by + ph * 0.03, G['dw'] * sc, ph * 0.54 * sc, shadow=False)
        glow(ctx, x, a['top'] - G['mw'] * sc * 0.5, G['mw'] * sc * 0.9, C.mixc(tone('glow'), alarm, k), 0.3 + 0.1 * math.sin(t * 0.45 + j) + 0.25 * k * (0.6 + 0.4 * math.sin(t * 5 + j)))
        props.monitor(ctx, x, a['top'], G['mw'] * sc, back=True)
    with C.bleed():                                           # a little haze sets the back row back
        C.rect(ctx, -300, -300, W + 600, by + 300 + ph * 0.03, C.alpha(tone('wall'), 0.16))


def _papers(ctx, t, k, A, lo, hi, seed):
    """sheets of paper thrown up from the desks: each rises, turns and falls back on its own clock"""
    s = look.S()
    W, H = C.W, C.H
    if k <= 0.01:
        return
    r = C.rnd(seed)
    for i in range(lo, hi):
        x0, per, ph0 = r.uniform(0.05, 0.95) * W, r.uniform(2.6, 4.2), r.random()
        size, up = A['person_h'] * r.uniform(0.09, 0.14), H * r.uniform(0.25, 0.5)     # (every draw before `continue`:
        u = ((t / per) + ph0) % 1.0
        a = C.clamp(u * 6) * C.clamp((1 - u) * 5) * C.clamp(k * 3 - (i % 5) * 0.4)
        if a <= 0.01:                                       # one skipped would hand its numbers to the next sheet)
            continue
        top = A['_']['ty'] - A['person_h'] * 0.3
        y = top - (4 * u * (1 - u)) * up
        x = x0 + math.sin(u * 5 + i) * W * 0.03 + (u - 0.5) * W * 0.08 * (1 if i % 2 else -1)
        with C.at(ctx, x, y, rot=u * 7 * (1 if i % 2 else -1) + i):
            C.rect(ctx, -size * 0.5, -size * 0.36 * abs(math.cos(u * 9 + i)) - 1, size, size * 0.72 * abs(math.cos(u * 9 + i)) + 2, C.alpha(s.paper, a), size * 0.04)


def front(ctx, t, dial=0.0, **o):
    """the front row of desks with their monitors' backs to us, and the paper in the air"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    k = _chaos(d)
    pk = o.get('paper', k)
    G = A['_']
    ph = A['person_h']
    _papers(ctx, t, pk, A, 0, 9, 21)
    alarm = tone('alarm')
    with C.bleed():
        for i, x in enumerate(G['xs']):
            C.rect(ctx, x - G['dw'] * 0.5, G['ty'] + ph * 0.02, G['dw'], H - G['ty'] + 60, C.mixc(C.mixc(tone('wood'), s.paper, 0.1), s.ink, 0.25))
            look.block(ctx, lambda x=x: C.rrect(ctx, x - G['dw'] * 0.52, G['ty'], G['dw'] * 1.04, ph * 0.06, ph * 0.02), C.mixc(tone('wood'), s.paper, 0.15), shadow=False)
            glow(ctx, x, G['ty'] - G['mw'] * 0.5, G['mw'] * 0.95, C.mixc(tone('glow'), alarm, k), 0.3 + 0.1 * math.sin(t * 0.45 + i) + 0.25 * k * (0.6 + 0.4 * math.sin(t * 5 + i * 2)))
            props.monitor(ctx, x, G['ty'], G['mw'], back=True)
            props.cup(ctx, x + G['dw'] * 0.36, G['ty'], ph * 0.07, ('accent', 'paper', 'secondary')[i], steam=0.7 * (1 - k), t=t + i)
            if i % 2 == 0:
                props.plant(ctx, x - G['dw'] * 0.38, G['ty'], ph * 0.2, 'cactus', pot='soft', t=t, shadow=False)
    _papers(ctx, t, pk, A, 9, 16, 22)
