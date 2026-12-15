"""Waiting room: a clinic's waiting room from the middle of the floor, a row of linked seats against the wall, the
door to the consulting room with its call lamp, a number display, the reception counter behind its glass screen.

The film sits its cast on `seat_1` .. `seat_3` (the middle of a seat's top: `sit(name, build)` gives the point and
height to draw a seated person whose hips rest on it), stands people on `counter` (in front of the reception) and
`door` (in the doorway), puts a receptionist behind the counter with the `clerk` option, and writes the number on
`display` (box). dial 0: an empty room at half past eight, the water cooler full, the magazines in a neat pile.
dial 1: every other seat taken and two people standing, the cooler nearly dry, cups in the bin, the magazines
spread out, the clock at five, dusk in the window. Options: call (0..1 lights the lamp over the door and the
display's frame: "next"), door (0..1 opens the door), clerk (a function the scene calls behind the counter, before the counter is drawn:
`clerk=lambda: person(...)` on the `clerk` anchor), crowd=False. Anchors: seat_1, seat_2, seat_3, counter, door,
clerk, display (box), clock, window (box), floor, person_h.
"""
import math
from motionkit import core as C, look, props
from motionkit.vehicles import _rpoly
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'seat_1': ('bust', 0.56), 'seat_3': ('bust', 0.56), 'counter': 'stand'}
SEAT_H = 0.17                                           # a seat's top above the floor, in person heights
SHEET = {'medium': {'call': 1.0}, 'close': {'door': 0.7, 'call': 1.0}}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.4 if land else 0.25)
    fl = H * (0.74 if land else 0.52)                     # the foot of the back wall
    if land:                                              # the seats stand against the wall
        ground = fl + ph * 0.06
        x0, n, cast = W * 0.1, 5, (0, 1, 3)
        door_x, rx0, rx1 = W * 0.585, W * 0.69, W * 1.02
    else:                                                 # a row in the middle of the room, the wall behind it
        ground = fl + ph * 0.72
        x0, n, cast = W * 0.04, 3, (0, 1, 2)
        door_x, rx0, rx1 = W * 0.3, W * 0.585, W * 1.04
    top = ground - ph * SEAT_H                            # the seats' top
    sw = ph * (0.34 if land else 0.37)                    # one seat's width
    seats = [x0 + sw * (i + 0.5) for i in range(n)]
    dw, dh = ph * 0.56, ph * 1.22
    ch = ph * 0.47                                        # the counter's height above its own front foot
    cf = fl + ph * 0.11                                   # the counter's front foot
    A = {'floor': fl, 'person_h': ph}
    for k, i in enumerate(cast):
        A[f'seat_{k + 1}'] = (seats[i], top)
    A['door'] = (door_x, fl + ph * 0.03)
    A['counter'] = (rx0 + (rx1 - rx0) * (0.22 if land else 0.25), cf + ph * 0.1)
    A['clerk'] = (rx0 + (rx1 - rx0) * (0.62 if land else 0.58), fl + ph * 0.02)
    ds = ph * 0.46
    A['display'] = ((rx0 + min(rx1, W)) / 2 - ds * 0.6, fl - ph * 1.62, ds * 1.2, ds * 0.42) if land else (W * 0.38 - ds * 0.6, H * 0.11, ds * 1.2, ds * 0.42)
    A['clock'] = (W * 0.5, fl - ph * 1.5) if land else (W * 0.1, fl - ph * 1.5)
    A['window'] = (seats[0] - sw * 0.25, fl - ph * 1.42, sw * 3.9, ph * 0.62) if land else (W * 0.6, fl - ph * 1.82, W * 0.37, ph * 0.55)
    rack = (seats[4], fl - ph * 0.98) if land else (W * 0.5, fl - ph * 0.9)
    A['_'] = {'seats': seats, 'sw': sw, 'top': top, 'ground': ground, 'cast': cast, 'door': (door_x, dw, dh),
              'rec': (rx0, rx1, cf, ch), 'cooler': W * (0.035 if land else 0.075), 'rack': rack,
              'bin': W * 0.078 if land else W * 0.16}
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a seated person on the seat `name`: figure.person(ctx, x, y, h, build, pose) rests the hips on its top"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the room), medium (the seats and the door), close (the door and its lamp), counter (the reception)"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    sx = A['seat_2'][0]
    dx, dy = A['door']
    rx0, rx1, cf, ch = A['_']['rec']
    land = landscape()
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.4, (sx + dx) / 2, fl - ph * 0.42) if land else fit(1.25, C.W * 0.45, A['_']['ground'] - ph * 0.35),
            'close': fit(1.65 if land else 1.6, dx, fl - ph * 0.68),
            'counter': fit(1.9 if land else 1.5, (rx0 + min(rx1, C.W)) / 2, fl - ph * 0.5)}


def _here(d, i, n, start=0.08, span=0.84):
    """is extra i of n in the room at dial d? 0 or 1, each arriving at its own moment and switching fast"""
    return C.clamp((d - (start + span * (i + 0.5) / n)) * 40 + 0.5)


def _night(d):
    return C.smooth(C.clamp((d - 0.4) / 0.55))


def back(ctx, t, dial=0.0, **o):
    """the wall with its window, clock and display, the door, the reception, the water cooler and the row of seats"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = _night(d)
    ph, fl = A['person_h'], A['floor']
    wall = C.mixc(tone('wall'), C.mixc(s.secondary, s.paper, 0.6), 0.25)
    dado = C.mixc(wall, C.mixc(s.secondary, s.ink, 0.2), 0.3)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        C.rect(ctx, -300, fl - ph * 0.42, W + 600, ph * 0.42, dado)              # the wipe-clean lower wall
        C.rect(ctx, -300, fl - ph * 0.44, W + 600, ph * 0.025, C.mixc(dado, s.paper, 0.5))
        floor = C.mixc(C.mixc(tone('floor'), s.paper, 0.45), s.secondary, 0.08)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, floor)
        vx = W * 0.5                                                          # tiles running to a point behind the wall
        for k in range(-14, 15):
            C.line(ctx, [(vx + k * ph * 0.18, fl), (vx + k * ph * 0.18 * (1 + (H - fl) / (ph * 0.55)), H + 40)], C.alpha(s.ink, 0.06), 2)
        for k in range(1, 6):
            yy = fl + (H - fl) * (k / 5.5) ** 1.5
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.06), 2)
        C.rect(ctx, -300, fl - ph * 0.035, W + 600, ph * 0.035, C.mixc(dado, s.ink, 0.25))  # the skirting
        # the ceiling's edge with its light panels; one of them hums
        C.rect(ctx, -300, -300, W + 600, 300 + H * 0.035, C.mixc(wall, s.paper, 0.5))
        for i, u in enumerate((0.18, 0.5, 0.82)):
            hum = 1.0 if i != 1 else 0.82 + 0.18 * (math.sin(t * 7.3) * math.sin(t * 2.1) > -0.6)
            C.rect(ctx, W * u - ph * 0.5, H * 0.035, ph, ph * 0.03, C.mixc(s.paper, s.accent, 0.1), ph * 0.01)
            glow(ctx, W * u, H * 0.04, ph * 1.4, C.mixc(s.paper, s.accent, 0.2), 0.16 * hum)
    # the window: the day goes by outside behind a half-lowered blind
    wx, wy, ww, wh = A['window']
    props.window(ctx, wx + ww / 2, wy + wh / 2, ww, wh, night=0.8 * n, t=t, curtains=None, blind=0.32)
    # posters: a heart and a cross, simple signs a clinic hangs (no words)
    _posters(ctx, A, s, ph, fl)
    props.wall_clock(ctx, *A['clock'], ph * 0.1, 8.5 + 8.6 * C.smooth(d), t)
    _door(ctx, A, s, t, d, o)
    _display(ctx, A, s, t, o.get('call', 0.0))
    _reception(ctx, A, s, t, d, o)
    _cooler(ctx, A, s, t, d)
    _rack(ctx, A, s, d)
    props.bin(ctx, A['_']['bin'], A['floor'] + ph * 0.02, ph * 0.26, col=C.mixc(s.secondary, s.muted, 0.4))
    _bin_cups(ctx, A, s, d)
    # the row of linked seats, then whoever waits on them
    _seats(ctx, A, s)
    if o.get('crowd', True):
        _crowd(ctx, A, s, t, d, n)


def _posters(ctx, A, s, ph, fl):
    """two health posters on the wall: a heart and a cross on a soft panel, with blank lines for no words"""
    W = C.W
    spots = ((W * 0.668, fl - ph * 0.78),) if landscape() else ((W * 0.1, fl - ph * 1.02),)
    for i, (x, y) in enumerate(spots):
        w, h = ph * 0.26, ph * 0.34
        look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, ph * 0.012), s.paper, shadow=False)
        C.rect(ctx, x - w * 0.4, y - h * 0.42, w * 0.8, h * 0.46, C.mixc((s.secondary, s.soft)[i % 2], s.paper, 0.45), ph * 0.01)
        if i % 2 == 0:
            ctx.new_path(); C.heart_path(ctx, x, y - h * 0.2, w * 0.13); C.fill(ctx, tone('alarm'))
        else:
            C.rect(ctx, x - w * 0.06, y - h * 0.33, w * 0.12, h * 0.26, s.paper)
            C.rect(ctx, x - w * 0.17, y - h * 0.24, w * 0.34, h * 0.09, s.paper)
        for k in range(3):
            C.rect(ctx, x - w * 0.36, y + h * (0.12 + 0.1 * k), w * (0.72 - 0.2 * (k == 2)), h * 0.035, C.alpha(s.ink, 0.18), h * 0.015)


def _door(ctx, A, s, t, d, o):
    """the consulting room's door in its frame, the call lamp above it; door 0..1 swings it open into a lit room"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x, dw, dh = G['door']
    x0, y0 = x - dw / 2, fl - dh
    frame = C.mixc(s.paper, s.muted, 0.18)
    look.block(ctx, lambda: C.rrect(ctx, x0 - ph * 0.04, y0 - ph * 0.04, dw + ph * 0.08, dh + ph * 0.04, ph * 0.008), frame, shadow=False)
    # the room behind: a lit floor, a couch's end, a lamp
    inner = C.mixc(C.mixc(tone('wall'), s.paper, 0.3), s.accent, 0.06)
    C.rect(ctx, x0, y0, dw, dh, inner)
    C.rect(ctx, x0, fl - dh * 0.22, dw, dh * 0.22, C.mixc(inner, s.ink, 0.12))
    look.block(ctx, lambda: C.rrect(ctx, x0 + dw * 0.45, fl - dh * 0.36, dw * 0.7, dh * 0.12, dh * 0.02), C.mixc(s.secondary, s.paper, 0.3), shadow=False)
    C.rect(ctx, x0 + dw * 0.5, fl - dh * 0.24, dw * 0.04, dh * 0.15, C.mixc(tone('metal'), s.ink, 0.2))
    k = C.smooth(C.clamp(o.get('door', 0.0)))
    ang = k * 1.3                                         # the panel turns on its left hinge, into the room
    vx, vy, dist = C.W * 0.5, fl - ph * 0.9, dw * 3.2      # seen in perspective from where the camera stands
    f = 1.0 / (1.0 + dw * math.sin(ang) / dist)
    fx = vx + (x0 + dw * math.cos(ang) - vx) * f
    quad = [(x0, y0), (fx, vy + (y0 - vy) * f), (fx, vy + (fl - vy) * f), (x0, fl)]

    def at(u, v):
        """a point on the panel: u across from the hinge, v down from the top"""
        tx, ty = C.mix(quad[0][0], quad[1][0], u), C.mix(quad[0][1], quad[1][1], u)
        bx, by = C.mix(quad[3][0], quad[2][0], u), C.mix(quad[3][1], quad[2][1], u)
        return (C.mix(tx, bx, v), C.mix(ty, by, v))

    def part(u0, v0, u1, v1, col):
        C.poly(ctx, [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]); C.fill(ctx, col)
    if fx - x0 > 1:
        col = C.mixc(tone('wood'), s.paper, 0.35)
        look.block(ctx, lambda: C.poly(ctx, quad), C.mixc(col, s.ink, 0.15 * k), shadow=False)
        ctx.new_path(); part(0.62, 0.14, 0.78, 0.44, C.mixc(tone('sky'), s.paper, 0.4))       # the narrow pane
        ctx.new_path(); part(0.08, 0.88, 0.92, 0.98, C.mixc(tone('metal'), col, 0.3))          # the kick plate
        ctx.new_path(); part(0.8, 0.5, 0.93, 0.522, tone('metal'))                            # the handle
        if k > 0.01:                                        # the edge of the panel, its thickness toward the camera
            C.line(ctx, [quad[1], quad[2]], C.mixc(col, s.ink, 0.3), ph * 0.012 * k)
    # the call lamp over the door: off, or lit and breathing while the film calls the next one in
    call = C.clamp(o.get('call', 0.0))
    lx, ly, lw_, lh = x - ph * 0.12, y0 - ph * 0.16, ph * 0.24, ph * 0.09
    look.block(ctx, lambda: C.rrect(ctx, lx - ph * 0.015, ly - ph * 0.015, lw_ + ph * 0.03, lh + ph * 0.03, ph * 0.02), C.mixc(s.ink, s.muted, 0.3), shadow=False)
    on = call * (0.85 + 0.15 * math.sin(t * 5.0))
    C.rect(ctx, lx, ly, lw_, lh, C.mixc(C.mixc(s.paper, s.muted, 0.35), tone('ok'), on), ph * 0.012)
    glow(ctx, x, ly + lh / 2, ph * 0.5, tone('ok'), 0.4 * on)


def _display(ctx, A, s, t, call):
    """the number display: a dark screen for the film's number, its frame lighting when the film calls"""
    x, y, w, h = A['display']
    ph = A['person_h']
    for u in (0.2, 0.8):                                    # it hangs from the ceiling on two rods
        C.rect(ctx, x + w * u - ph * 0.008, -10, ph * 0.016, y + 10, C.mixc(tone('metal'), s.ink, 0.25))
    look.block(ctx, lambda: C.rrect(ctx, x - ph * 0.03, y - ph * 0.03, w + ph * 0.06, h + ph * 0.06, ph * 0.025), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    C.rect(ctx, x, y, w, h, tone('screen'), ph * 0.012)
    k = C.clamp(call)
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):              # a slow scan line so a held shot breathes
        sy = y + (t * 0.35 % 1.0) * h
        C.rect(ctx, x, sy - h * 0.06, w, h * 0.12, C.alpha(tone('glow'), 0.07))
    if k > 0.01:
        ctx.new_path(); C.rrect(ctx, x - ph * 0.012, y - ph * 0.012, w + ph * 0.024, h + ph * 0.024, ph * 0.02)
        C.stroke(ctx, C.alpha(tone('ok'), 0.9 * k), ph * 0.012)
        glow(ctx, x + w / 2, y + h / 2, w * 0.9, tone('ok'), 0.18 * k)


def _reception(ctx, A, s, t, d, o):
    """the reception: shelves of binders on the wall, the film's clerk, then the counter with its glass screen"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    rx0, rx1, cf, ch = G['rec']
    w = rx1 - rx0
    # the back office: a shelf with binders and a small plant
    sy = fl - ph * 0.98
    C.rect(ctx, rx0 + w * 0.08, sy, w * 0.84, ph * 0.025, C.mixc(tone('wood'), s.paper, 0.2), ph * 0.006)
    props.binders(ctx, rx0 + w * 0.1, sy, w * 0.5, ph * 0.2, seed=4)
    props.plant(ctx, rx0 + w * 0.78, sy, ph * 0.22, 'snake', t=t, shadow=False)
    if o.get('clerk'):
        o['clerk']()
    top = cf - ch
    # the counter: its top seen a little from above, a front of one colour shaded, a kick at the foot
    front = C.mixc(tone('wood'), s.paper, 0.25)
    look.block(ctx, lambda: ctx.rectangle(rx0, top + ph * 0.04, w, ch - ph * 0.04), front, shadow=False)
    with C.clip(ctx, lambda: ctx.rectangle(rx0, top + ph * 0.04, w, ch - ph * 0.04)):
        ctx.set_source(C.lgrad(0, top, 0, cf, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.16))])); ctx.paint()
        for k in range(1, 4):
            C.rect(ctx, rx0 + w * k / 4 - ph * 0.004, top + ph * 0.06, ph * 0.008, ch, C.alpha(s.ink, 0.08))
    C.rect(ctx, rx0, cf - ph * 0.035, w, ph * 0.035, C.mixc(front, s.ink, 0.35))
    look.block(ctx, lambda: C.rrect(ctx, rx0 - ph * 0.02, top, w + ph * 0.04, ph * 0.05, ph * 0.012), C.mixc(s.paper, tone('wood'), 0.15), shadow=False)
    # the glass screen standing on the counter, with its pass-through slot
    gx0, gx1, gt = rx0 + w * 0.04, rx1 - w * 0.04, top - ph * 0.42
    ctx.new_path(); ctx.rectangle(gx0, gt, gx1 - gx0, top - gt - ph * 0.06)
    C.fill(ctx, C.alpha(C.mixc(tone('sky'), s.paper, 0.5), 0.28))
    for gx in (gx0, gx1):
        C.rect(ctx, gx - ph * 0.008, gt, ph * 0.016, top - gt, C.mixc(tone('metal'), s.ink, 0.15))
    C.rect(ctx, gx0, gt - ph * 0.008, gx1 - gx0, ph * 0.016, C.mixc(tone('metal'), s.ink, 0.15))
    for k in range(3):                                     # the glint on the glass drifts as people pass
        gx = gx0 + (gx1 - gx0) * (0.2 + 0.28 * k) + ph * 0.03 * math.sin(t * 0.4 + k)
        ctx.new_path(); ctx.move_to(gx, gt + ph * 0.05); ctx.line_to(gx + ph * 0.07, gt + ph * 0.05); ctx.line_to(gx - ph * 0.03, top - ph * 0.1); ctx.line_to(gx - ph * 0.1, top - ph * 0.1); ctx.close_path()
        C.fill(ctx, C.alpha(s.paper, 0.16))
    # on the counter: a bell and a pen pot (the slot sits between them)
    bx = rx0 + w * 0.14
    C.rect(ctx, bx - ph * 0.04, top - ph * 0.012, ph * 0.08, ph * 0.012, C.mixc(s.ink, s.muted, 0.3), ph * 0.004)
    ctx.new_path(); ctx.arc(bx, top - ph * 0.012, ph * 0.03, math.pi, 0); C.fill(ctx, tone('metal'))
    px = rx0 + w * 0.82
    C.rect(ctx, px - ph * 0.02, top - ph * 0.06, ph * 0.04, ph * 0.06, s.primary, ph * 0.006)
    for q, c in ((-0.012, s.accent), (0.004, s.ink), (0.016, s.secondary)):
        C.line(ctx, [(px + q * ph, top - ph * 0.06), (px + q * ph * 1.6, top - ph * 0.1)], c, ph * 0.008)


def _cooler(ctx, A, s, t, d):
    """the water cooler: its bottle empties with the dial, a bubble rises now and then, cups stacked by its tap"""
    G = A['_']
    ph = A['person_h']
    x, y = G['cooler'], A['floor'] + ph * 0.05
    h = ph * 0.78
    w = ph * 0.2
    C.soft_shadow(ctx, x, y, w * 0.7, w * 0.08, 0.2)
    body = lambda: C.rrect(ctx, x - w / 2, y - h * 0.62, w, h * 0.62, w * 0.08)
    look.block(ctx, body, C.mixc(s.paper, s.muted, 0.12), shadow=False)
    props._shade(ctx, body, x - w * 0.1, 0, x + w * 0.55, 0, 0.16)
    C.rect(ctx, x - w * 0.18, y - h * 0.5, w * 0.36, h * 0.08, C.mixc(s.ink, s.muted, 0.3), w * 0.04)     # the tap's recess
    C.rect(ctx, x - w * 0.12, y - h * 0.5, w * 0.08, h * 0.03, tone('alarm'), w * 0.02)
    C.rect(ctx, x + w * 0.04, y - h * 0.5, w * 0.08, h * 0.03, s.primary, w * 0.02)
    # the bottle, upside down on top: water that runs down as the day goes
    bx0, bw, bt, bb = x - w * 0.4, w * 0.8, y - h, y - h * 0.62
    bottle = lambda: C.rrect(ctx, bx0, bt, bw, bb - bt, bw * 0.28)
    level = 1.0 - 0.88 * C.smooth(d)
    with C.clip(ctx, bottle):
        C.rect(ctx, bx0, bt, bw, bb - bt, C.alpha(C.mixc(tone('sky'), s.paper, 0.3), 0.55))
        wy = bt + (bb - bt) * (1 - level)
        C.rect(ctx, bx0, wy + w * 0.02 * math.sin(t * 1.7), bw, bb - wy + w * 0.1, C.alpha(C.mixc(s.primary, tone('sky'), 0.55), 0.75))
        u = (t * 0.45) % 1.0                                # a bubble goes up every couple of seconds
        by = bb - (bb - bt) * u
        if by > wy:
            C.circle(ctx, x + w * 0.08 * math.sin(t * 3), by, w * 0.06, C.alpha(s.paper, 0.7))
        C.rect(ctx, bx0 + bw * 0.12, bt + (bb - bt) * 0.1, bw * 0.1, (bb - bt) * 0.75, C.alpha(s.paper, 0.35), bw * 0.05)
    look.ink(ctx, bottle)
    C.rect(ctx, x - w * 0.15, bb - w * 0.02, w * 0.3, w * 0.08, C.mixc(s.ink, s.muted, 0.3))
    # the cup stack on the cooler's side runs down too
    cups = 1.0 - 0.75 * C.smooth(d)
    sh = h * 0.3 * cups
    C.rect(ctx, x + w * 0.52, y - h * 0.42, w * 0.16, sh, C.mixc(s.paper, s.muted, 0.1), w * 0.03)
    for k in range(int(sh / (h * 0.03))):
        C.rect(ctx, x + w * 0.52, y - h * 0.42 + k * h * 0.03, w * 0.16, h * 0.004, C.alpha(s.ink, 0.12))


def _bin_cups(ctx, A, s, d):
    """crumpled paper cups on the bin, one more every so often as the day goes"""
    ph = A['person_h']
    x, y = A['_']['bin'], A['floor'] + ph * 0.02
    w = ph * 0.2
    for i in range(4):
        k = C.out_back(C.clamp(d * 4.5 - 0.9 - i * 0.7))
        if k > 0.01:
            cx = x + w * (-0.24 + 0.16 * i)
            cy = y - ph * 0.26 * 0.86 - w * 0.06 - (w * 0.07 if i % 2 else 0)
            with C.grow_from(ctx, cx, cy + w * 0.06, k), C.at(ctx, cx, cy + w * 0.05, rot=(-0.5, 0.35, -0.15, 0.6)[i]):
                cup = [(-w * 0.06, -w * 0.16), (w * 0.06, -w * 0.16), (w * 0.045, 0), (-w * 0.045, 0)]
                look.block(ctx, lambda cup=cup: C.poly(ctx, cup), C.mixc(s.paper, s.muted, 0.06), shadow=False)
                C.rect(ctx, -w * 0.065, -w * 0.17, w * 0.13, w * 0.022, C.mixc(s.paper, s.muted, 0.25), w * 0.01)


def _rack(ctx, A, s, d):
    """a magazine rack on the wall: two rows of pockets, full in the morning, emptied one magazine at a time"""
    ph = A['person_h']
    x, y = A['_']['rack']
    w, h = ph * 0.3, ph * 0.34
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y, w, h, ph * 0.012), C.mixc(tone('wood'), s.paper, 0.35), shadow=False)
    cols = (s.primary, s.accent, s.secondary, s.soft, C.mixc(s.accent, s.primary, 0.5), s.secondary)
    for k in range(6):
        r, c = divmod(k, 3)
        px, py = x - w * 0.44 + c * w * 0.3, y + h * (0.12 + 0.46 * r)
        gone = C.smooth(C.clamp((d - (0.15 + 0.12 * ((k * 4) % 6))) * 30))     # each taken at its own moment
        if gone < 0.99:
            mh = h * 0.3 * (1 - gone)
            C.rect(ctx, px + w * 0.02, py + h * 0.32 - mh, w * 0.24, mh, C.mixc(cols[k], s.paper, 0.15), ph * 0.004)
            C.rect(ctx, px + w * 0.06, py + h * 0.32 - mh + h * 0.04, w * 0.16, h * 0.02, C.alpha(s.paper, 0.7 * (1 - gone)))
        C.rect(ctx, px, py + h * 0.2, w * 0.28, h * 0.16, C.mixc(C.mixc(tone('wood'), s.paper, 0.35), s.ink, 0.12), ph * 0.004)   # the pocket's lip


def _seats(ctx, A, s):
    """the linked seats: shell backs and pans on one beam, a T foot at each end and between every two"""
    G = A['_']
    ph = A['person_h']
    seats, sw, top, ground = G['seats'], G['sw'], G['top'], G['ground']
    col = C.mixc(s.primary, s.paper, 0.1)
    metal = C.mixc(tone('metal'), s.ink, 0.2)
    x0, x1 = seats[0] - sw / 2, seats[-1] + sw / 2
    C.soft_shadow(ctx, (x0 + x1) / 2, ground, (x1 - x0) * 0.55, ph * 0.025, 0.2)
    feet = [x0 + sw * 0.25] + [seats[i] + sw / 2 for i in range(1, len(seats) - 1, 2)] + [x1 - sw * 0.25]
    for fx in feet:
        C.rect(ctx, fx - ph * 0.012, top + ph * 0.03, ph * 0.024, ground - top - ph * 0.03, metal)
        C.rect(ctx, fx - ph * 0.07, ground - ph * 0.016, ph * 0.14, ph * 0.016, metal, ph * 0.006)
    C.rect(ctx, x0 + sw * 0.1, top + ph * 0.035, x1 - x0 - sw * 0.2, ph * 0.03, metal, ph * 0.008)
    for x in seats:
        back_ = lambda x=x: C.rrect(ctx, x - sw * 0.42, top - ph * 0.31, sw * 0.84, ph * 0.31, sw * 0.16)
        look.block(ctx, back_, C.mixc(col, s.ink, 0.1), shadow=False)
        props._shade(ctx, back_, 0, top - ph * 0.31, 0, top, 0.14)
        pan = lambda x=x: C.rrect(ctx, x - sw * 0.45, top - ph * 0.012, sw * 0.9, ph * 0.05, ph * 0.02)
        look.block(ctx, pan, col, shadow=False)
        props._shade(ctx, pan, 0, top, 0, top + ph * 0.04, 0.2)


def _sitter(ctx, x, top, h, col, kind, t, seed, tap=0.0):
    """an extra waiting on a seat, facing the camera with the face hidden (bowed over a phone, behind a magazine, under
    a cap): only the film's cast has a face and a story here"""
    s = look.S()
    dark = C.mixc(col, s.ink, 0.35)
    skin = C.mixc(tone('skin'), s.ink, 0.15 * (seed % 3))
    hair = C.mixc(s.ink, (s.accent, s.muted, s.ink)[seed % 3], 0.3)
    fy = top + h * 0.2                                       # the floor under the feet, as the cast's feet land
    for q in (-1, 1):                                        # shins and shoes; one foot taps when impatient
        lift = h * 0.025 * max(0.0, math.sin(t * 9 + seed)) * tap if q == 1 else 0.0
        C.rect(ctx, x + q * h * 0.055 - h * 0.032, top + h * 0.01, h * 0.064, fy - top - h * 0.02 - lift, dark, h * 0.02)
        C.rect(ctx, x + q * h * 0.055 - h * 0.042, fy - h * 0.03 - lift, h * 0.084, h * 0.03, C.mixc(s.ink, s.muted, 0.2), h * 0.012)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.1, top - h * 0.03, h * 0.2, h * 0.06, h * 0.025), dark, shadow=False, outline=False)   # the knees
    torso = [(x - h * 0.13, top - h * 0.36), (x + h * 0.13, top - h * 0.36), (x + h * 0.11, top - h * 0.01), (x - h * 0.11, top - h * 0.01)]
    look.block(ctx, lambda: _rpoly(ctx, torso, h * 0.05), col, shadow=False, outline=False)
    nod = 0.03 * math.sin(t * 0.6 + seed)
    hx, hy, hr = x, top - h * 0.44, h * 0.085
    if kind == 'mag':                                        # a magazine held up, the face behind it
        C.circle(ctx, hx, hy, hr, skin)
        ctx.new_path(); ctx.arc(hx, hy, hr * 1.04, math.pi * 1.05, math.pi * 1.95); ctx.close_path(); C.fill(ctx, hair)
        for q in (-1, 1):
            C.line(ctx, [(x + q * h * 0.12, top - h * 0.32), (x + q * h * 0.11, top - h * 0.24), (x + q * h * 0.1, top - h * 0.36)], col, h * 0.05)
        mw, mh = h * 0.17, h * 0.2
        with C.at(ctx, x, top - h * 0.38, rot=nod * 0.5):
            for q in (-1, 1):
                ctx.new_path(); ctx.move_to(0, -mh * 0.45); ctx.line_to(q * mw, -mh * 0.5); ctx.line_to(q * mw, mh * 0.5); ctx.line_to(0, mh * 0.45); ctx.close_path()
                C.fill(ctx, C.mixc((s.accent, s.secondary, s.soft)[seed % 3], s.paper, 0.15 + 0.15 * (q > 0)))
            C.line(ctx, [(0, -mh * 0.45), (0, mh * 0.45)], C.alpha(s.ink, 0.2), h * 0.006)
            for q in (-1, 1):
                C.circle(ctx, q * mw * 0.98, mh * 0.2, h * 0.022, skin)
    else:                                                    # bowed over a phone (or a cap pulled down)
        with C.at(ctx, hx, hy + h * 0.035, rot=nod):      # bowed: the crown to the camera, the face down out of sight
            C.circle(ctx, 0, 0, hr, skin)
            if kind == 'cap':
                ctx.new_path(); ctx.arc(0, 0, hr * 1.05, math.pi, 0); C.fill(ctx, (s.primary, s.accent, s.secondary)[seed % 3])
                C.rect(ctx, -hr * 1.2, -hr * 0.05, hr * 2.4, hr * 0.32, C.mixc((s.primary, s.accent, s.secondary)[seed % 3], s.ink, 0.25), hr * 0.15)
            else:
                ctx.new_path(); ctx.arc(0, hr * 0.18, hr * 1.06, math.pi * 0.92, math.pi * 2.08); ctx.close_path(); C.fill(ctx, hair)
                C.circle(ctx, 0, -hr * 0.12, hr * 0.98, hair)
                C.line(ctx, [(-hr * 0.2, -hr * 0.55), (hr * 0.05, hr * 0.1)], C.alpha(s.paper, 0.12), hr * 0.12)   # the parting's sheen
        for q in (-1, 1):                                    # the arms come in to the hands at the lap
            C.line(ctx, [(x + q * h * 0.12, top - h * 0.32), (x + q * h * 0.12, top - h * 0.17), (x + q * h * 0.035, top - h * 0.11)], col, h * 0.05)
        C.circle(ctx, x, top - h * 0.11, h * 0.028, skin)
        if kind == 'phone':
            C.rect(ctx, x - h * 0.03, top - h * 0.16, h * 0.06, h * 0.07, C.mixc(s.ink, s.muted, 0.2), h * 0.01)
            glow(ctx, x, top - h * 0.17, h * 0.12, tone('glow'), 0.25 + 0.1 * math.sin(t * 1.3 + seed))


def _crowd(ctx, A, s, t, d, n):
    """the extras: they take the free seats one by one as the dial rises, then a queue forms at the counter"""
    G = A['_']
    ph = A['person_h']
    free = [i for i in range(len(G['seats'])) if i not in G['cast']]
    kinds = ('phone', 'mag', 'cap', 'phone')
    order = free + ['queue', 'queue2']
    for j, i in enumerate(order):
        a = _here(d, j, len(order))
        if a <= 0.004:
            continue
        col = _tones(s)[(j + 1) % 4]
        if isinstance(i, int):
            h = ph * (0.88 + 0.08 * ((j * 5) % 3) / 2)
            C.group(ctx, lambda i=i, h=h, col=col, j=j: _sitter(ctx, G['seats'][i], G['top'], h, col, kinds[j % 4], t, j + 3,
                                                               tap=C.clamp(d * 3 - 1.8)), a)
        else:
            C.group(ctx, lambda i=i, col=col, j=j: _stander(ctx, *_stand_spot(A, i), ph * 0.93, col, t, j, back=True), a)


def _stand_spot(A, i):
    """where a standing extra waits: first or second in the queue behind whoever is at the counter"""
    ph = A['person_h']
    x, y = A['counter']
    if i == 'queue':
        return (x + ph * 0.38, y + ph * 0.05) if landscape() else (x + ph * 0.36, y + ph * 0.16)
    return (x + ph * 0.74, y + ph * 0.1) if landscape() else (x + ph * 0.62, y + ph * 0.34)


def _tones(s):
    """the extras' clothes: muted, each with a hint of a brand colour"""
    return (s.muted, C.mixc(s.muted, s.primary, 0.35), C.mixc(s.muted, s.accent, 0.35), C.mixc(s.muted, s.secondary, 0.35))


def _stander(ctx, x, y, h, col, t, seed, back=False):
    """an extra standing, seen from the front with the head down over a phone, or from behind (back=True)"""
    s = look.S()
    dark = C.mixc(col, s.ink, 0.35)
    skin = C.mixc(tone('skin'), s.ink, 0.12 * (seed % 3))
    hair = C.mixc(s.ink, (s.muted, s.accent, s.ink)[seed % 3], 0.3)
    sway = 0.008 * math.sin(t * 0.5 + seed)
    C.soft_shadow(ctx, x, y, h * 0.16, h * 0.02, 0.18)
    with C.at(ctx, x, y, rot=sway):
        for q in (-1, 1):
            C.rect(ctx, q * h * 0.05 - h * 0.035, -h * 0.47, h * 0.07, h * 0.45, dark, h * 0.025)
            C.rect(ctx, q * h * 0.05 - h * 0.045, -h * 0.03, h * 0.09, h * 0.03, C.mixc(s.ink, s.muted, 0.2), h * 0.012)
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.13, -h * 0.82, h * 0.26, h * 0.4, h * 0.08), col, shadow=False, outline=False)
        if back:
            for q in (-1, 1):
                C.line(ctx, [(q * h * 0.12, -h * 0.76), (q * h * 0.135, -h * 0.6), (q * h * 0.12, -h * 0.47)], C.mixc(col, s.ink, 0.12), h * 0.05)
            C.rect(ctx, -h * 0.035, -h * 0.84, h * 0.07, h * 0.04, skin, h * 0.015)
            C.circle(ctx, 0, -h * 0.9, h * 0.088, hair)
            return
        for q in (-1, 1):
            C.line(ctx, [(q * h * 0.12, -h * 0.76), (q * h * 0.13, -h * 0.6), (q * h * 0.03, -h * 0.55)], col, h * 0.05)
        C.circle(ctx, 0, -h * 0.55, h * 0.026, skin)
        C.rect(ctx, -h * 0.028, -h * 0.6, h * 0.056, h * 0.065, C.mixc(s.ink, s.muted, 0.2), h * 0.01)
        C.circle(ctx, 0, -h * 0.89, h * 0.085, skin)
        ctx.new_path(); ctx.arc(0, -h * 0.875, h * 0.09, math.pi * 0.98, math.pi * 2.02); ctx.close_path(); C.fill(ctx, hair)
        C.circle(ctx, 0, -h * 0.905, h * 0.08, hair)


def _fore_row(ctx, A, s, t, d):
    """(vertical) the backs of a near row of seats at the bottom of the picture, the room's later arrivals on them"""
    W, H = C.W, C.H
    ph = A['person_h']
    sw = A['_']['sw'] * 1.25
    y = H * 0.915
    col = C.mixc(C.mixc(s.primary, s.paper, 0.1), s.ink, 0.22)
    xs = [W * 0.5 + (i - 1.5) * sw * 1.02 for i in range(4)]
    for k, x in enumerate(xs):                              # who sits there: the heads and shoulders, from behind
        a = _here(d, k, 4, start=0.3, span=0.62)
        if a > 0.004 and k != 2:
            def one(x=x, k=k):
                hh = ph * 1.45
                c = _tones(s)[k % 4]
                look.block(ctx, lambda: C.rrect(ctx, x - hh * 0.15, y - hh * 0.3, hh * 0.3, hh * 0.4, hh * 0.1), c, shadow=False, outline=False)
                C.rect(ctx, x - hh * 0.035, y - hh * 0.34, hh * 0.07, hh * 0.05, C.mixc(tone('skin'), s.ink, 0.1 * k), hh * 0.015)
                with C.at(ctx, x, y - hh * 0.4, rot=0.04 * math.sin(t * 0.4 + k)):
                    C.circle(ctx, 0, 0, hh * 0.09, C.mixc(s.ink, (s.muted, s.accent, s.ink, s.soft)[k], 0.3))
            C.group(ctx, one, a)
        back_ = lambda x=x: C.rrect(ctx, x - sw * 0.44, y - ph * 0.08, sw * 0.88, ph * 0.6, sw * 0.18)
        look.block(ctx, back_, col, shadow=False)
        props._shade(ctx, back_, 0, y, 0, y + ph * 0.3, 0.18)
        ctx.new_path(); C.rrect(ctx, x - sw * 0.4, y - ph * 0.06, sw * 0.8, ph * 0.6, sw * 0.16)          # the shell's rolled rim
        C.stroke(ctx, C.alpha(s.paper, 0.14), ph * 0.01)


def _daylight(ctx, A, s, t, n):
    """the window's light falling across the room toward the floor, brighter and dimmer as clouds pass, gone by dusk"""
    k = (0.7 + 0.3 * math.sin(t * 0.9) * math.sin(t * 0.31 + 1.0)) * (1 - n)
    if k <= 0.01:
        return
    wx, wy, ww, wh = A['window']
    ph, fl = A['person_h'], A['floor']
    drop = fl + ph * 0.5 - (wy + wh)                       # from the sill down to the floor in front of the wall
    sk = drop * 0.45                                        # the sun is high and to the right
    ctx.new_path(); C.poly(ctx, [(wx + ww * 0.04, wy + wh), (wx + ww * 0.96, wy + wh), (wx + ww * 0.96 - sk, wy + wh + drop), (wx + ww * 0.04 - sk, wy + wh + drop)])
    ctx.set_source(C.lgrad(0, wy + wh, 0, wy + wh + drop, [(0, C.alpha(s.paper, 0.05 * k)), (0.7, C.alpha(s.paper, 0.13 * k)), (1, C.alpha(s.paper, 0.0))]))
    with C.bleed():
        ctx.fill()


def front(ctx, t, dial=0.0, **o):
    """the window's daylight across the room, a plant in the near corner, the evening's warmer light over the whole room"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    d = C.clamp(dial)
    n = _night(d)
    ph = A['person_h']
    _daylight(ctx, A, s, t, n)
    if landscape():
        props.plant(ctx, W * 0.965, H * 0.99, ph * 0.9, 'leafy', t=t, seed=3)
    else:
        _fore_row(ctx, A, s, t, d)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(s.accent, s.primary, 0.3), 0.07 * n))
