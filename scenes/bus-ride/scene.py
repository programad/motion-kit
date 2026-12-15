"""Bus ride: inside a city bus, across the aisle: a bench of seats under big windows where the street slides past,
poles and hanging straps, a door with a stop button, a route display and ad cards over the windows.

The film sits its cast on `seat_1` .. `seat_3` (the middle of a seat's top: `sit(name, build)` gives the point and
height for a seated person whose hips rest on it), stands someone on `stand` in the aisle (`strap` is the handle
above, where a raised hand grips) and at `door`, and writes on `display` (the next stop) and `ad` (box). dial 0: the
first bus of a bright morning, nearly empty. dial 1: the evening rush, every seat taken and people standing, dark
outside with lit windows and street lamps, the lights on inside. `dist` (pixels travelled; default t * speed) slides
the street, so the film can ease the bus to a stop; doors (0..1) opens the doors; stop (0..1) lights the stop
button. Options: dist, speed, doors, stop, crowd=False. Anchors: seat_1, seat_2, seat_3, stand, strap, door,
display (box), ad (box), floor, person_h.
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'seat_1': ('bust', 0.56), 'seat_3': ('bust', 0.56), 'stand': 'stand'}
SHEET = {'door': {'doors': 1.0, 'dist': 0.0, 'stop': 1.0}}
SEAT_H = 0.17                                           # a seat's top above the floor, in person heights
SPEED = 260.0                                           # pixels a second, when the film gives no dist


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.42 if land else 0.27)
    fl = H * (0.8 if land else 0.68)                      # the foot of the bus's far side
    ground = fl + ph * 0.05                               # the floor at the bench's front
    top = ground - ph * SEAT_H
    sw = ph * 0.36
    if land:
        x0, n, cast = W * 0.035, 6, (1, 2, 3)
        dx, stand_x = W * 0.685, W * 0.885
    else:
        x0, n, cast = W * 0.03, 3, (0, 1, 2)
        dx, stand_x = W * 0.78, W * 0.7
    seats = [x0 + sw * (i + 0.5) for i in range(n)]
    dw, dh = ph * 0.8, ph * 1.32                          # the doorway (two leaves)
    wt = H * (0.22 if land else 0.16)                     # the windows' top
    wb = top - ph * 0.3                                   # the sill, at a seated person's shoulder
    rail = wt - ph * 0.07                                 # the grab rail over the aisle, below the ad cards
    A = {'floor': fl, 'person_h': ph}
    for k, i in enumerate(cast):
        A[f'seat_{k + 1}'] = (seats[i], top)
    sy = fl + ph * (0.3 if land else 0.42)                # the aisle, in front of the bench
    A['stand'] = (stand_x, sy)
    A['strap'] = (stand_x - ph * 0.2, sy - ph * 1.19)          # where a raised right hand of the tallest cast closes
    A['door'] = (dx, fl + ph * 0.06)
    ds = ph * 0.9
    A['display'] = (min(dx - ds / 2, W * 0.97 - ds), wt - ph * 0.33, ds, ds * 0.18)     # over the door, in the cards' row
    aw = ph * 0.9
    A['ad'] = (seats[n // 2] - aw / 2 if land else W * 0.05, wt - ph * 0.36, aw, ph * 0.22)
    panes, x = [], x0 - sw * 0.1                          # window panes, one over every two seats, pillars between
    while x < (dx - dw / 2 - ph * 0.12 if land else dx - dw / 2 - ph * 0.1) - ph * 0.2:
        pw = min(sw * 2 - ph * 0.06, (dx - dw / 2 - ph * 0.08) - x)
        panes.append((x, wt, pw, wb - wt))
        x += sw * 2
    if land:                                              # one more past the door, over the standing room
        panes.append((dx + dw / 2 + ph * 0.1, wt, W * 1.05 - (dx + dw / 2 + ph * 0.1), wb - wt))
    A['_'] = {'seats': seats, 'sw': sw, 'top': top, 'ground': ground, 'cast': cast, 'door': (dx, dw, dh),
              'wt': wt, 'wb': wb, 'rail': rail, 'panes': panes, 'pole': dx + dw / 2 + ph * 0.06, 'stand_x': stand_x}
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a seated person on the seat `name`: figure.person(ctx, x, y, h, build, pose) rests the hips on its top"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the bus), medium (the bench), close (the middle seat), door (the door and the stop button)"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    x2, top = A['seat_2']
    dx = A['door'][0]
    land = landscape()
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.4 if land else 1.35, (A['seat_1'][0] + A['seat_3'][0]) / 2, top - ph * 0.3),
            'close': fit(2.2 if land else 1.9, x2, top - ph * 0.4),
            'door': fit(1.6 if land else 1.5, dx + (ph * 0.2 if land else -ph * 0.1), fl - ph * 0.6)}


def _dist(t, o):
    return o['dist'] if o.get('dist') is not None else t * o.get('speed', SPEED)


def _h(i, k=0):
    """a steady number 0..1 for slot i (the same street every run)"""
    return (math.sin(i * 12.9898 + k * 78.233) * 43758.5453) % 1.0


def _slots(dist, depth, gap, margin):
    """(i, x) for every slot of a layer on screen: slot i stands at i * gap, and the street slides left by dist * depth"""
    off = dist * depth
    i0 = int(math.floor((off - margin) / gap))
    i1 = int(math.ceil((off + C.W + margin) / gap))
    return [(i, i * gap - off) for i in range(i0, i1 + 1)]


def _here(d, i, n, start=0.08, span=0.84):
    """is extra i of n on board at dial d? 0 or 1, each boarding at its own moment and switching fast"""
    return C.clamp((d - (start + span * (i + 0.5) / n)) * 40 + 0.5)


def _night(d):
    return C.smooth(C.clamp((d - 0.35) / 0.55))


def _outside(ctx, A, s, t, dist, n, glass):
    """the street seen through the glass (glass: a function that adds the panes' path): sky, far towers through the
    gaps, the near shopfronts with two floors over them, lamps and trees at the kerb, sliding past at their own speeds"""
    W, H = C.W, C.H
    G = A['_']
    ph = A['person_h']
    q = ph * 0.3                                           # the street is a few metres off: everything out there is smaller
    wt, wb = G['wt'], G['wb']
    base = wb - q * 0.14                                   # the far pavement's edge, a strip of it over the sill
    with C.clip(ctx, glass):
        sky_t = C.mixc(C.mixc(tone('sky'), s.primary, 0.2), C.mixc(tone('night'), s.ink, 0.35), n)
        sky_b = C.mixc(C.mixc(tone('sky'), s.paper, 0.45), C.mixc(C.mixc(s.accent, tone('night'), 0.55), s.primary, 0.15), n)
        ctx.set_source(C.lgrad(0, wt, 0, base, [(0, sky_t), (1, sky_b)])); ctx.paint()
        far = C.mixc(sky_t, C.mixc(s.primary, s.ink, 0.5), 0.35 + 0.2 * n)
        for i, x in _slots(dist, 0.25, q * 1.3, q * 3):      # far towers, slower, seen where the row has a gap
            bw, bh = q * (0.8 + 0.5 * _h(i, 1)), q * (2.2 + 2.4 * _h(i, 2))
            C.rect(ctx, x, base - bh, bw, bh, far)
            for k in range(int(bh / (q * 0.3))):
                if _h(i * 7 + k, 3) < 0.4:
                    C.rect(ctx, x + bw * 0.3, base - bh + q * (0.15 + 0.3 * k), bw * 0.15, q * 0.12, C.alpha(C.mixc(s.accent, s.paper, 0.4), n * 0.8))
        fac = (s.paper, s.soft, C.mixc(s.accent, s.paper, 0.35), C.mixc(s.secondary, s.paper, 0.45), C.mixc(s.primary, s.paper, 0.5))
        gap = q * 2.4
        for i, x in _slots(dist, 1.0, gap, gap * 1.2):      # the near row: a shop at street level, floors above
            if i % 5 == 2:                                   # a gap in the row: a small square with a bench and a tree
                C.rect(ctx, x, base - q * 0.06, gap, q * 0.06, C.mixc(tone('plant'), tone('night'), 0.5 * n))
                continue
            col = C.mixc(fac[int(_h(i, 4) * 5) % 5], tone('night'), 0.55 * n)
            fw = gap * (0.94 + 0.06 * _h(i, 5))
            top_ = base - q * (2.7 + 1.4 * _h(i, 6))
            C.rect(ctx, x, top_, fw, base - top_ + 2, col)
            C.rect(ctx, x, base - q * 1.0, fw, q * 0.06, C.mixc(col, s.ink, 0.15))
            for r in range(3):                              # the floors above: windows, lit at night
                wy = base - q * (1.7 + 0.75 * r)
                for c in range(3):
                    wx = x + fw * (0.1 + 0.3 * c)
                    lit = n * (1.0 if _h(i * 11 + r * 3 + c, 7) < 0.55 else 0.0)
                    C.rect(ctx, wx, wy, fw * 0.2, q * 0.42, C.mixc(C.mixc(tone('sky'), s.ink, 0.25 + 0.3 * n), C.mixc(s.accent, s.paper, 0.45), lit), q * 0.02)
            awn = (s.primary, s.secondary, s.accent, tone('alarm'))[int(_h(i, 8) * 4) % 4]
            C.rect(ctx, x + fw * 0.06, base - q * 0.78, fw * 0.62, q * 0.78, C.mixc(C.mixc(tone('sky'), s.paper, 0.3), C.mixc(s.accent, s.paper, 0.5), n), q * 0.02)
            C.rect(ctx, x + fw * 0.74, base - q * 0.7, fw * 0.18, q * 0.7, C.mixc(col, s.ink, 0.3), q * 0.02)      # the shop's door
            ctx.new_path(); C.poly(ctx, [(x + fw * 0.03, base - q * 0.98), (x + fw * 0.97, base - q * 0.98), (x + fw * 1.0, base - q * 0.8), (x, base - q * 0.8)])
            C.fill(ctx, C.mixc(awn, tone('night'), 0.4 * n))
            glow(ctx, x + fw * 0.37, base - q * 0.4, q * 0.9, C.mixc(s.accent, s.paper, 0.4), 0.3 * n)
        pave = C.mixc(C.mixc(tone('floor'), s.paper, 0.3), tone('night'), 0.5 * n)
        C.rect(ctx, -10, base, W + 20, H, pave)
        fl = A['floor']                                     # the near pavement, seen only through the open door
        for k in range(1, 6):
            yy = base + (fl - base) * (k / 6) ** 1.4
            C.line(ctx, [(-10, yy), (W + 10, yy)], C.alpha(s.ink, 0.12), max(1.5, q * 0.02))
        for i, x in _slots(dist, 1.6, q * 1.1, q * 2):
            C.line(ctx, [(x, base + (fl - base) * 0.2), (x - q * 0.6, fl + 10)], C.alpha(s.ink, 0.1), max(1.5, q * 0.02))
        C.rect(ctx, -10, fl - ph * 0.06, W + 20, ph * 0.06, C.mixc(pave, s.ink, 0.25))      # the kerb's edge under the step
        for i, x in _slots(dist, 1.3, q * 4.6, q * 3):      # at the near kerb, quicker: a lamp, then a tree
            if i % 2 == 0:
                pole = C.mixc(tone('metal'), s.ink, 0.35 + 0.3 * n)
                C.rect(ctx, x - q * 0.035, base - q * 2.6, q * 0.07, q * 2.8, pole)
                C.rect(ctx, x - q * 0.035, base - q * 2.6, q * 0.4, q * 0.06, pole)
                lamp = C.mixc(s.accent, s.paper, 0.4)
                C.rect(ctx, x + q * 0.22, base - q * 2.56, q * 0.18, q * 0.05, C.mixc(C.mixc(s.paper, s.muted, 0.3), lamp, n), q * 0.02)
                glow(ctx, x + q * 0.31, base - q * 2.45, q * 1.2, lamp, 0.55 * n)
            else:
                trunk = C.mixc(tone('wood'), tone('night'), 0.5 * n)
                C.rect(ctx, x - q * 0.05, base - q * 1.5, q * 0.1, q * 1.7, trunk)
                leaf = C.mixc(tone('plant'), tone('night'), 0.55 * n)
                for dx, dy, r in ((-0.32, -1.7, 0.45), (0.3, -1.8, 0.42), (0.0, -2.15, 0.52)):
                    C.circle(ctx, x + dx * q, base + dy * q, r * q, leaf)
        # the glass: a faint sheen, and the street dimmed a touch by the tint
        ctx.set_source(C.lgrad(0, wt, W, wb, [(0, C.alpha(s.paper, 0.0)), (0.45, C.alpha(s.paper, 0.1)), (0.5, C.alpha(s.paper, 0.0))])); ctx.paint()
        C.rect(ctx, -10, -10, W + 20, H + 20, C.alpha(C.mixc(s.primary, s.ink, 0.6), 0.06 + 0.1 * n))


def back(ctx, t, dial=0.0, **o):
    """the bus's far side with its windows on the street, the ceiling, rail and straps, the door, the bench and who rides"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = _night(d)
    ph, fl = A['person_h'], A['floor']
    wt, wb = G['wt'], G['wb']
    dist = _dist(t, o)
    body = C.mixc(C.mixc(tone('wall'), s.paper, 0.3), s.secondary, 0.12)
    trim = C.mixc(s.secondary, s.ink, 0.15)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, body)
    dx, dw, dh = G['door']

    def glass():
        for (x, y, w, h) in G['panes']:
            C.rrect(ctx, x, y, w, h, ph * 0.04)
        k = C.smooth(C.clamp(o.get('doors', 0.0)))
        C.rrect(ctx, dx - dw / 2, fl - dh, dw, dh, ph * 0.02)    # the doorway (its leaves are drawn over it)
    _outside(ctx, A, s, t, dist, n, glass)
    for (x, y, w, h) in G['panes']:                         # the window frames and their sliding top lights
        ctx.new_path(); C.rrect(ctx, x, y, w, h, ph * 0.04)
        C.stroke(ctx, C.mixc(s.ink, s.muted, 0.35), ph * 0.022)
        C.rect(ctx, x, y + h * 0.22, w, ph * 0.018, C.mixc(s.ink, s.muted, 0.35))
        C.rect(ctx, x + w * 0.5 - ph * 0.04, y + h * 0.22 - ph * 0.03, ph * 0.08, ph * 0.03, C.mixc(s.ink, s.muted, 0.2), ph * 0.01)
    # the panel under the windows, a ledge at the sill, the heater plinth under the bench
    C.rect(ctx, -300, wb + ph * 0.01, W + 600, ph * 0.035, C.mixc(body, s.paper, 0.4))
    with C.bleed():
        floor = C.mixc(C.mixc(tone('floor'), s.ink, 0.15), s.primary, 0.08)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, floor)
        ctx.set_source(C.lgrad(0, fl, 0, H, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.12))]))
        ctx.rectangle(-300, fl, W + 600, H - fl + 300); ctx.fill()
        for k in range(1, 30):                              # the ribbed rubber floor, running down the aisle
            yy = fl + (H - fl) * (k / 30) ** 1.25
            C.line(ctx, [(-300, yy), (W + 300, yy)], C.alpha(s.ink, 0.09), max(1.5, ph * 0.005))
        C.rect(ctx, -300, fl + ph * 0.07, W + 600, ph * 0.025, C.mixc(s.accent, floor, 0.25))     # the yellow edge line
    _door(ctx, A, s, t, n, o)
    _ceiling(ctx, A, s, t, n, o)
    _bench(ctx, A, s, t, d)
    if o.get('crowd', True):
        _riders(ctx, A, s, t, d, n)


def _door(ctx, A, s, t, n, o):
    """the double door: two glass leaves that fold aside with doors 0..1, the step well, a pole with the stop button"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    dx, dw, dh = G['door']
    frame = C.mixc(s.ink, s.muted, 0.35)
    ctx.new_path(); C.rrect(ctx, dx - dw / 2, fl - dh, dw, dh, ph * 0.02)
    C.stroke(ctx, frame, ph * 0.03)
    C.rect(ctx, dx - dw / 2, fl - ph * 0.02, dw, ph * 0.09, C.mixc(s.accent, s.ink, 0.15))          # the step's edge
    k = C.smooth(C.clamp(o.get('doors', 0.0)))
    lw = dw / 2 * (1 - 0.8 * k)                                # each leaf folds toward its own side
    for sgn in (-1, 1):
        ex = dx + sgn * dw / 2
        x0 = ex if sgn < 0 else ex - lw
        leaf = lambda x0=x0: C.rrect(ctx, x0, fl - dh + ph * 0.01, lw, dh - ph * 0.02, ph * 0.015)
        ctx.new_path(); leaf(); C.fill(ctx, C.alpha(C.mixc(tone('sky'), s.paper, 0.5), 0.25))
        ctx.new_path(); leaf(); C.stroke(ctx, C.mixc(s.secondary, s.ink, 0.2), ph * 0.03)
        C.rect(ctx, x0 + lw * 0.1, fl - dh * 0.55, lw * 0.8, ph * 0.025, C.mixc(tone('metal'), s.ink, 0.1), ph * 0.01)   # the push bar
    # the pole beside the door, its stop button lit when the film asks
    px = G['pole']
    C.rect(ctx, px - ph * 0.018, G['rail'], ph * 0.036, fl + ph * 0.1 - G['rail'], C.mixc(s.accent, s.paper, 0.1), ph * 0.018)
    by = fl - ph * 0.72
    stop = C.clamp(o.get('stop', 0.0))
    look.block(ctx, lambda: C.rrect(ctx, px - ph * 0.04, by - ph * 0.05, ph * 0.08, ph * 0.1, ph * 0.02), C.mixc(s.ink, s.muted, 0.3), shadow=False)
    lit = stop * (0.8 + 0.2 * math.sin(t * 6))
    C.circle(ctx, px, by, ph * 0.026, C.mixc(C.mixc(tone('alarm'), s.ink, 0.35), tone('alarm'), lit))
    glow(ctx, px, by, ph * 0.18, tone('alarm'), 0.5 * lit)


def _ceiling(ctx, A, s, t, n, o):
    """the ceiling's lit strip, the ad cards over the windows, the route display, the rail with its swaying straps"""
    W, H = C.W, C.H
    G = A['_']
    ph = A['person_h']
    wt, rail = G['wt'], G['rail']
    ceil = C.mixc(C.mixc(tone('wall'), s.paper, 0.55), s.secondary, 0.05)
    with C.bleed():
        cb = wt - ph * 0.4                                  # the ceiling's edge over the cards
        C.rect(ctx, -300, -300, W + 600, cb + 300, ceil)
        C.rect(ctx, -300, cb - ph * 0.015, W + 600, ph * 0.03, C.mixc(ceil, s.ink, 0.15))
        light = C.mixc(s.paper, s.accent, 0.15)
        C.rect(ctx, -300, cb - ph * 0.08, W + 600, ph * 0.04, C.mixc(C.mixc(ceil, s.ink, 0.06), light, 0.5 + 0.5 * n))
        for i in range(5):
            glow(ctx, W * (0.1 + 0.2 * i), cb - ph * 0.06, ph * 0.9, light, 0.25 * n)
    # the ad cards in their frames over the windows (blank: the film writes on `ad`)
    ax, ay, aw, ah = A['ad']
    for k in range(-3, 4):
        x = ax + k * aw * 1.12
        dxx, dyy, dww, dhh = A['display']
        if x + aw < -20 or x > W + 20 or (x < dxx + dww + aw * 0.08 and x + aw > dxx - aw * 0.08):
            continue
        fill = C.mixc((s.paper, s.soft, C.mixc(s.accent, s.paper, 0.4), C.mixc(s.secondary, s.paper, 0.5))[k % 4], s.paper, 0.1)
        look.block(ctx, lambda x=x: C.rrect(ctx, x - ph * 0.015, ay - ph * 0.015, aw + ph * 0.03, ah + ph * 0.03, ph * 0.015), C.mixc(s.ink, s.muted, 0.4), shadow=False)
        C.rect(ctx, x, ay, aw, ah, s.paper if k == 0 else fill)
        if k != 0:                                          # the other cards carry a picture and lines, never words
            C.circle(ctx, x + aw * 0.18, ay + ah * 0.5, ah * 0.28, C.mixc((s.primary, s.accent, s.secondary)[k % 3], s.paper, 0.15))
            for q in range(2):
                C.rect(ctx, x + aw * 0.4, ay + ah * (0.32 + 0.24 * q), aw * (0.45 - 0.15 * q), ah * 0.1, C.alpha(s.ink, 0.25), ah * 0.04)
    # the route display, hanging by the door
    x, y, w, h = A['display']
    look.block(ctx, lambda: C.rrect(ctx, x - ph * 0.025, y - ph * 0.025, w + ph * 0.05, h + ph * 0.05, ph * 0.02), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    C.rect(ctx, x, y, w, h, tone('screen'), ph * 0.01)
    glow(ctx, x + w / 2, y + h / 2, w * 0.6, C.mixc(s.accent, s.paper, 0.2), 0.12)
    # the rail over the aisle and the straps hanging from it, swinging as the bus sways
    C.rect(ctx, -300, rail - ph * 0.014, W + 600, ph * 0.028, C.mixc(tone('metal'), s.paper, 0.2), ph * 0.014)
    sx0 = A['strap'][0]
    gap = ph * 0.42
    dist = _dist(t, o)
    sway = 0.06 * math.sin(t * 1.1) + 0.03 * math.sin(dist / (ph * 3.1)) * C.clamp(o.get('speed', SPEED) / SPEED)
    k = -int((sx0 + 300) / gap) - 1
    while sx0 + k * gap < W + 300:
        x = sx0 + k * gap
        _strap(ctx, x, rail, A['strap'][1], s, ph, sway + 0.015 * math.sin(t * 1.7 + k))
        k += 1


def _strap(ctx, x, rail, y, s, ph, a):
    """one hanging strap: a band from the rail down to a round handle centred on y, swung by angle a"""
    L = y - rail
    with C.at(ctx, x, rail, rot=a):
        C.rect(ctx, -ph * 0.012, 0, ph * 0.024, L - ph * 0.04, C.mixc(s.ink, s.muted, 0.45), ph * 0.008)
        ctx.new_path(); ctx.arc(0, L, ph * 0.04, 0, C.TAU)
        C.stroke(ctx, C.mixc(s.accent, s.paper, 0.15), ph * 0.016)


def _bench(ctx, A, s, t, d):
    """the bench along the far side: moulded seats in a patterned cover on a heater plinth, poles between the pairs"""
    G = A['_']
    ph = A['person_h']
    seats, sw, top, ground = G['seats'], G['sw'], G['top'], G['ground']
    x0, x1 = seats[0] - sw / 2, seats[-1] + sw / 2
    plinth = C.mixc(C.mixc(tone('wall'), s.ink, 0.25), s.secondary, 0.1)
    C.rect(ctx, x0, top + ph * 0.03, x1 - x0, ground - top - ph * 0.03, plinth, ph * 0.01)
    for k in range(int((x1 - x0) / (ph * 0.05))):            # the heater's grille
        C.rect(ctx, x0 + ph * 0.02 + k * ph * 0.05, ground - ph * 0.08, ph * 0.025, ph * 0.04, C.alpha(s.ink, 0.15))
    C.soft_shadow(ctx, (x0 + x1) / 2, ground, (x1 - x0) * 0.52, ph * 0.02, 0.18)
    cover = C.mixc(s.primary, s.ink, 0.12)
    for i, x in enumerate(seats):
        back_ = lambda x=x: C.rrect(ctx, x - sw * 0.45, top - ph * 0.33, sw * 0.9, ph * 0.33, sw * 0.12)
        look.block(ctx, back_, cover, shadow=False)
        with C.clip(ctx, back_):                             # the cover's pattern: small dashes in two brand colours
            for r in range(6):
                for c in range(5):
                    px = x - sw * 0.42 + c * sw * 0.2 + (sw * 0.1 if r % 2 else 0)
                    py = top - ph * 0.3 + r * ph * 0.055
                    C.rect(ctx, px, py, sw * 0.08, ph * 0.014, C.alpha((s.accent, s.secondary)[(r + c) % 2], 0.55), ph * 0.006)
        props._shade(ctx, back_, 0, top - ph * 0.33, 0, top, 0.18)
        pan = lambda x=x: C.rrect(ctx, x - sw * 0.47, top - ph * 0.01, sw * 0.94, ph * 0.05, ph * 0.02)
        look.block(ctx, pan, C.mixc(cover, s.paper, 0.06), shadow=False)
        props._shade(ctx, pan, 0, top, 0, top + ph * 0.05, 0.25)
    for i in range(2, len(seats), 2):                         # a pole between every pair of seats
        px = seats[i] - sw / 2
        C.rect(ctx, px - ph * 0.016, G['rail'], ph * 0.032, top - G['rail'] - ph * 0.02, C.mixc(s.accent, s.paper, 0.1), ph * 0.016)


def _rider(ctx, x, top, h, col, kind, t, seed, sway):
    """an extra sitting on the bench, the face hidden (bowed over a phone, or looking out of the window behind)"""
    s = look.S()
    dark = C.mixc(col, s.ink, 0.35)
    skin = C.mixc(tone('skin'), s.ink, 0.15 * (seed % 3))
    hair = C.mixc(s.ink, (s.accent, s.muted, s.ink)[seed % 3], 0.3)
    fy = top + h * 0.2
    for q in (-1, 1):
        C.rect(ctx, x + q * h * 0.055 - h * 0.032, top + h * 0.01, h * 0.064, fy - top - h * 0.02, dark, h * 0.02)
        C.rect(ctx, x + q * h * 0.055 - h * 0.042, fy - h * 0.03, h * 0.084, h * 0.03, C.mixc(s.ink, s.muted, 0.2), h * 0.012)
    with C.at(ctx, x, top, rot=sway):
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.1, -h * 0.03, h * 0.2, h * 0.06, h * 0.025), dark, shadow=False, outline=False)
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.125, -h * 0.37, h * 0.25, h * 0.37, h * 0.07), col, shadow=False, outline=False)
        if kind == 'window':                              # turned to the window: we see the back of the head
            C.rect(ctx, -h * 0.03, -h * 0.4, h * 0.06, h * 0.05, skin, h * 0.015)
            C.circle(ctx, -h * 0.01, -h * 0.45, h * 0.086, hair)
            C.circle(ctx, h * 0.07, -h * 0.44, h * 0.022, skin)                      # an ear
            for q in (-1, 1):
                C.line(ctx, [(q * h * 0.115, -h * 0.33), (q * h * 0.12, -h * 0.17), (q * h * 0.05, -h * 0.1)], C.mixc(col, s.ink, 0.1), h * 0.05)
        else:                                             # bowed over a phone
            C.circle(ctx, 0, -h * 0.42, h * 0.085, skin)
            ctx.new_path(); ctx.arc(0, -h * 0.42 + h * 0.015, h * 0.09, math.pi * 0.92, math.pi * 2.08); ctx.close_path(); C.fill(ctx, hair)
            C.circle(ctx, 0, -h * 0.44, h * 0.083, hair)
            for q in (-1, 1):
                C.line(ctx, [(q * h * 0.115, -h * 0.33), (q * h * 0.12, -h * 0.17), (q * h * 0.035, -h * 0.12)], C.mixc(col, s.ink, 0.1), h * 0.05)
            C.circle(ctx, 0, -h * 0.12, h * 0.028, skin)
            C.rect(ctx, -h * 0.03, -h * 0.17, h * 0.06, h * 0.07, C.mixc(s.ink, s.muted, 0.2), h * 0.01)
            glow(ctx, 0, -h * 0.18, h * 0.12, tone('glow'), 0.3 + 0.1 * math.sin(t * 1.3 + seed))


def _stander(ctx, x, y, h, col, t, seed, hold):
    """an extra standing in the aisle, seen from behind, one hand up on a strap (hold: the handle's point)"""
    s = look.S()
    dark = C.mixc(col, s.ink, 0.35)
    skin = C.mixc(tone('skin'), s.ink, 0.12 * (seed % 3))
    hair = C.mixc(s.ink, (s.muted, s.accent, s.ink)[seed % 3], 0.3)
    C.soft_shadow(ctx, x, y, h * 0.16, h * 0.02, 0.18)
    for q in (-1, 1):
        C.rect(ctx, x + q * h * 0.05 - h * 0.035, y - h * 0.47, h * 0.07, h * 0.45, dark, h * 0.025)
        C.rect(ctx, x + q * h * 0.05 - h * 0.045, y - h * 0.03, h * 0.09, h * 0.03, C.mixc(s.ink, s.muted, 0.2), h * 0.012)
    hx, hy = hold
    C.line(ctx, [(x + h * 0.1, y - h * 0.78), (C.mix(x + h * 0.1, hx, 0.5) + h * 0.03, C.mix(y - h * 0.78, hy, 0.5)), (hx, hy + h * 0.02)], C.mixc(col, s.ink, 0.1), h * 0.05)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.13, y - h * 0.82, h * 0.26, h * 0.4, h * 0.08), col, shadow=False, outline=False)
    C.line(ctx, [(x - h * 0.12, y - h * 0.76), (x - h * 0.135, y - h * 0.6), (x - h * 0.12, y - h * 0.47)], C.mixc(col, s.ink, 0.1), h * 0.05)
    C.circle(ctx, hx, hy + h * 0.02, h * 0.028, skin)
    C.rect(ctx, x - h * 0.035, y - h * 0.84, h * 0.07, h * 0.04, skin, h * 0.015)
    C.circle(ctx, x, y - h * 0.9, h * 0.088, hair)


def _riders(ctx, A, s, t, d, n, standing=False):
    """the extras: they board one by one as the dial rises, onto the free seats first (drawn behind the cast), then
    standing in the aisle (standing=True: drawn in front of it, where the cast is not)"""
    G = A['_']
    ph = A['person_h']
    free = [i for i in range(len(G['seats'])) if i not in G['cast']]
    tones_ = (s.muted, C.mixc(s.muted, s.primary, 0.35), C.mixc(s.muted, s.accent, 0.35), C.mixc(s.muted, s.secondary, 0.35))
    stand = _stand_spots(A)
    order = [('seat', i) for i in free] + [('stand', k) for k in range(len(stand))]
    sway = 0.006 * math.sin(t * 1.1)                        # everyone leans a little with the bus
    for j, (kind, i) in enumerate(order):
        a = _here(d, j, len(order))
        if a <= 0.004 or (kind == 'stand') != standing:
            continue
        col = C.mixc(tones_[(j + 2) % 4], tone('night'), 0.2 * n)
        if kind == 'seat':
            h = ph * (0.88 + 0.08 * ((j * 5) % 3) / 2)
            C.group(ctx, lambda i=i, h=h, col=col, j=j: _rider(ctx, G['seats'][i], G['top'], h, col, ('phone', 'window')[j % 2], t, j + 3, sway), a)
        else:
            x, y, hold = stand[i]
            C.group(ctx, lambda x=x, y=y, hold=hold, col=col, j=j: _stander(ctx, x, y, ph * 0.95, col, t, j, hold), a)


def _stand_spots(A):
    """where standing extras hold on: at the two ends of the bench and in front of the door, each under a strap"""
    G = A['_']
    ph = A['person_h']
    sy = A['stand'][1] - ph * 0.03
    sx0, hy = A['strap']
    gap = ph * 0.42
    xs = [G['seats'][0] + ph * 0.02, G['seats'][-1] + ph * 0.06, G['door'][0] - ph * 0.12] if landscape() else \
         [A['stand'][0] + ph * 0.56]
    out = []
    for x in xs:
        hx = sx0 + round((x - ph * 0.1 - sx0) / gap) * gap  # the nearest strap, over the raised hand
        out.append((hx + ph * 0.1, sy, (hx, hy)))
    return out


def _near_bench(ctx, A, s, t, d):
    """(vertical) the bench on the camera's side, its seat backs across the bottom, riders' heads on it as it fills"""
    W, H = C.W, C.H
    ph = A['person_h']
    sw = A['_']['sw'] * 1.3
    y = H * 0.925
    cover = C.mixc(C.mixc(s.primary, s.ink, 0.12), s.ink, 0.2)
    xs = [W * 0.5 + (i - 1.5) * sw for i in range(4)]
    for k, x in enumerate(xs):
        a = _here(d, k, 4, start=0.35, span=0.6)
        if a > 0.004 and k != 1:
            def one(x=x, k=k):
                hh = ph * 1.4
                c = (s.muted, C.mixc(s.muted, s.accent, 0.35), C.mixc(s.muted, s.secondary, 0.35), C.mixc(s.muted, s.primary, 0.35))[k]
                look.block(ctx, lambda: C.rrect(ctx, x - hh * 0.15, y - hh * 0.3, hh * 0.3, hh * 0.4, hh * 0.1), c, shadow=False, outline=False)
                C.rect(ctx, x - hh * 0.035, y - hh * 0.34, hh * 0.07, hh * 0.05, C.mixc(tone('skin'), s.ink, 0.1 * k), hh * 0.015)
                with C.at(ctx, x, y - hh * 0.4, rot=0.03 * math.sin(t * 1.1 + k)):
                    C.circle(ctx, 0, 0, hh * 0.09, C.mixc(s.ink, (s.muted, s.accent, s.ink, s.soft)[k], 0.3))
            C.group(ctx, one, a)
        back_ = lambda x=x: C.rrect(ctx, x - sw * 0.46, y - ph * 0.06, sw * 0.92, ph * 0.6, sw * 0.12)
        look.block(ctx, back_, cover, shadow=False)
        with C.clip(ctx, back_):
            for r in range(5):
                for c in range(5):
                    C.rect(ctx, x - sw * 0.42 + c * sw * 0.2 + (sw * 0.1 if r % 2 else 0), y - ph * 0.03 + r * ph * 0.06, sw * 0.08, ph * 0.016,
                           C.alpha((s.accent, s.secondary)[(r + c) % 2], 0.45), ph * 0.006)
        C.rect(ctx, x - sw * 0.3, y - ph * 0.085, sw * 0.6, ph * 0.035, C.mixc(tone('metal'), s.paper, 0.2), ph * 0.017)    # the grab handle on top


def front(ctx, t, dial=0.0, **o):
    """the sun's patches sliding across the bus as it passes the buildings, and the evening's warmer light inside"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = _night(d)
    ph = A['person_h']
    dist = _dist(t, o)
    day = 1 - n
    if day > 0.01:                                          # light through the windows, cut by the buildings it passes
        for i, x in _slots(dist, 1.0, ph * 1.45, ph * 2):
            if _h(i, 9) < 0.45:
                continue
            w = ph * (0.5 + 0.5 * _h(i, 10))
            y0, y1 = G['wb'] + ph * 0.05, H + 10
            sk = (y1 - y0) * 0.35
            ctx.new_path(); C.poly(ctx, [(x, y0), (x + w, y0), (x + w - sk, y1), (x - sk, y1)])
            ctx.set_source(C.lgrad(0, y0, 0, y1, [(0, C.alpha(s.paper, 0.0)), (0.3, C.alpha(s.paper, 0.1 * day)), (1, C.alpha(s.paper, 0.04 * day))]))
            with C.bleed():
                ctx.fill()
    if o.get('crowd', True):
        _riders(ctx, A, s, t, d, n, standing=True)
    if not landscape():
        _near_bench(ctx, A, s, t, d)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(s.accent, s.primary, 0.3), 0.06 * n))
