"""Home kitchen: a family kitchen straight on, from the first kettle of the day to supper: a counter along the back
wall under a window, a tap and basin under it, a kettle and a toaster on one side, a microwave on the other, wall
cupboards, a fridge with notes on it, the back door to the garden, a tiled floor, and a table with two chairs in front.

The film stands people at `sink` (feet: at the basin) and `kettle` (feet: by the kettle and the toaster), in the back
door on `door`, and seats two at the table: `sit('seat_l', build)` and `sit('seat_r', build)` give the point and
height for figure.person(..., 'sit-chair', yaw=0 on seat_l, yaw=180 on seat_r); the table is drawn over their knees by
front(). dial 0: seven in the morning, the sun low and gold in the window, the kettle boiling, toast in the toaster,
two mugs on the table. Then the toast pops, breakfast is eaten and cleared, the sun's patch crosses the floor and the
clock goes round, the shopping comes in and the fruit bowl fills; dial 1: half past seven in the evening, the window
blue, the blind half down, the lamp over the table lit, supper turning in the microwave and the table laid for two.
Options: food=False (the table and the counter stay bare for the film's own things), lamp (0..1, overriding the
dial's), door (0..1, the back door's swing), sitters ({'seat_l': build, ...}: that chair made to fit, with
sit(name, build, fitted=True)). Anchors: sink, kettle, door (feet), seat_l, seat_r (seat tops), table
(the middle of the table top), window (box), clock (its middle), counter (y of the worktop), floor, person_h.
"""
import math
from motionkit import core as C, look, amb, props
from motionkit.scenes import tone, fit, landscape, glow, come, arrive

STANDINS = {'sink': 'stand', 'seat_l': ('seated-r', 1.0), 'seat_r': ('seated-l', 1.0)}
SHEET = {'medium': {}}
SEAT_H = 0.2214                                          # the chairs' seat top above the floor, in person heights (pop-sam's)
TABLE_H = 0.42                                           # the table top above the floor
COUNTER_H = 0.5                                          # the counter's worktop above the floor
YAW = {'seat_l': 0.0, 'seat_r': 180.0}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.5 if land else 0.31)
    fl = H * (0.665 if land else 0.5)                       # the foot of the back wall and the counter
    yf = H * (0.955 if land else 0.86)                    # the floor under the table
    top = fl - ph * COUNTER_H - ph * COUNTER_H * 0.06
    tx = W * (0.66 if land else 0.5)
    A = {'floor': fl, 'person_h': ph, 'counter': top}
    wx = W * (0.47 if land else 0.5)                      # the window and the tap under it
    ww, wh = (W * 0.22, ph * 0.62) if land else (W * 0.44, ph * 0.66)
    wy = top - ph * 0.12 - wh
    A['window'] = (wx - ww / 2, wy, ww, wh)
    A['sink'] = (wx, fl + ph * 0.1)
    kx = W * (0.31 if land else 0.2)
    A['kettle'] = (kx, fl + ph * 0.1)
    A['door'] = (W * 0.915, fl + ph * 0.02) if land else (W * 0.5, fl + ph * 0.1)
    A['seat_l'] = (tx - ph * 0.44, yf - ph * SEAT_H)
    A['seat_r'] = (tx + ph * 0.44, yf - ph * SEAT_H)
    A['table'] = (tx, yf - ph * TABLE_H)
    A['clock'] = (W * 0.105, fl - ph * 1.22) if land else (W * 0.5, wy - ph * 0.2)
    A['_'] = {'yf': yf, 'tw': ph * 0.66, 'wx': wx, 'kx': kx, 'tx': tx, 'land': land,
              'c0': W * 0.2 if land else -ph * 0.2, 'c1': W * 0.82 if land else W + ph * 0.2,
              'fridge': W * 0.105 if land else None, 'mw': W * (0.7 if land else 0.835), 'toast': W * (0.24 if land else 0.07)}
    return A


def sit(name, build='pop-sam', pose='sit-chair', fitted=False):
    """(x, y, h) for a person seated on seat_l or seat_r: figure.person(ctx, x, y, h, build, pose, yaw=0 on seat_l,
    yaw=180 on seat_r) rests the hips on the chair with the knees under the table. The chairs are made for pop-sam,
    so a shorter build's feet hang a little; fitted=True puts the feet on the floor, with the chair drawn to fit by
    the option sitters={name: build}"""
    from motionkit import figure as F
    A = layout()
    xs, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    if fitted:
        top = A['_']['yf'] - _seat_h(name, build, pose)
    return xs, top - F.seat_y(build, 0.0, h, pose), h


def _seat_h(name, build=None, pose='sit-chair'):
    """the seat top of chair `name` above the floor in px: pop-sam's, or fitted to `build` (feet on the floor)"""
    ph = layout()['person_h']
    if not build:
        return ph * SEAT_H
    from motionkit import figure as F
    return -F.seat_y(build, 0.0, ph * F.height_of(build) / F.height_of('pop-sam'), pose)


def framings():
    """camera keys: wide (the kitchen), medium (the counter and the table), close (the pair at the table), sink
    (the tap under the window), counter (the kettle and the toaster)"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    tx, top = A['table']
    land = landscape()
    face = A['seat_l'][1] - ph * 0.42
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.25 if land else 1.4, (A['sink'][0] + tx) / 2 if land else C.W / 2, fl - ph * 0.12 if land else fl + ph * 0.4),
            'close': fit(2.0 if land else 1.6, tx, face + ph * 0.06),
            'sink': fit(2.2 if land else 1.7, A['sink'][0], A['counter'] - ph * 0.2),
            'counter': fit(2.4 if land else 1.8, (A['_']['toast'] + A['_']['kx']) / 2 + ph * 0.15 if land else A['_']['kx'] + ph * 0.1, A['counter'] - ph * 0.1)}


def _day(d, o):
    """the day, as numbers: hours (on the clock), sun (0 dawn .. 1 sunset, the sun's way across), night (0..1),
    and each step of the story"""
    hours = 7.0 + 12.5 * d
    sun = C.clamp((hours - 6.5) / 13.0)
    night = C.smooth(C.clamp((d - 0.8) / 0.18)) * 0.85
    food = o.get('food', True)
    return dict(hours=hours, sun=sun, night=night, food=food,
                boil=1.0 - C.clamp((d - 0.035) / 0.02),            # the kettle boils, then clicks off
                steam=1.0 - C.clamp((d - 0.06) / 0.06),
                pop=C.clamp((d - 0.03) / 0.04),                   # the toast pops
                toast=1.0 - come(d, 0.085, 0.05),              # the toast goes to the table
                breakfast=1.0 - come(d, 0.2),           # breakfast cleared
                dishes=come(d, 0.24) * (1.0 - come(d, 0.42)),  # in the rack to dry
                shopping=come(d, 0.64),                 # the shopping comes in
                bag=come(d, 0.58) * (1.0 - come(d, 0.7)),
                lamp=C.clamp(o.get('lamp', C.smooth(C.clamp((d - 0.84) / 0.06)))),
                blind=0.45 * C.smooth(C.clamp((d - 0.88) / 0.08)),
                supper=come(d, 0.93), mw=come(d, 0.86))


def _sky_tint(s, S):
    """the colour the low sun lends the room: gold at seven, white at noon, rose at sunset, nothing at night"""
    low = abs(S['sun'] - 0.5) * 2
    c = C.mixc(s.paper, s.accent, 0.2 + 0.4 * low ** 1.5)
    return c, (0.18 + 0.1 * (1 - low)) * (1 - S['night'] / 0.85)


def back(ctx, t, dial=0.0, **o):
    """the back wall, the tiles, the floor, the window, the cupboards, the counter and everything on it, the fridge,
    the back door, the clock, the sun's light and the two chairs"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _day(d, o)
    ph, fl, top = A['person_h'], A['floor'], A['counter']
    wall = C.mixc(C.mixc(tone('wall'), s.accent, 0.12), C.mixc(tone('night'), s.primary, 0.25), 0.3 * S['night'])
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, fl + 310, wall)
        C.rect(ctx, -300, -300, W + 600, 300 + ph * 0.03, C.mixc(wall, s.paper, 0.35))      # the ceiling's edge
    _tiles(ctx, A, s, S)
    _floor(ctx, A, s, S)
    _window(ctx, A, s, t, S)
    _cupboards(ctx, A, s, S)
    if G['fridge'] is not None:
        props.fridge(ctx, G['fridge'], fl + ph * 0.02, ph * 1.08, col=C.mixc(s.paper, s.soft, 0.25), notes=3, seed=4, t=t)
        _door(ctx, A, s, t, S, o)
    c = props.counter(ctx, G['c0'], G['c1'], fl, ph * COUNTER_H, col=C.mixc(s.secondary, s.paper, 0.55),
                      top=C.mixc(tone('wood'), s.paper, 0.3))
    _on_counter(ctx, A, s, t, S)
    cx, cy = A['clock']
    props.wall_clock(ctx, cx, cy, ph * 0.075, hours=S['hours'], t=t)
    _light(ctx, A, s, t, S)
    for name in ('seat_l', 'seat_r'):                        # the chairs, behind whoever sits on them
        x, _ = A[name]
        sh = _seat_h(name, o.get('sitters', {}).get(name))
        props.chair(ctx, x, G['yf'], sh / 0.51, col=C.mixc(tone('wood'), s.ink, 0.1), facing=1 if name == 'seat_l' else -1)
    if S['night'] > 0:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('night'), s.primary, 0.3), 0.2 * S['night'] * (1 - 0.5 * S['lamp'])))
    tx, ttop = A['table']
    if G['land']:                                            # the lamp over the table (a tall frame has no room for its cord)
        props.pendant(ctx, tx, -10, ttop - ph * 0.46 + 10, ph * 0.22, lit=S['lamp'], col='accent', t=t)


def _tiles(ctx, A, s, S):
    """the tiled splashback between the worktop and the cupboards"""
    ph, top = A['person_h'], A['counter']
    G = A['_']
    y0, y1 = top - ph * 0.5, top
    col = C.mixc(C.mixc(s.paper, s.secondary, 0.12), tone('night'), 0.25 * S['night'])
    C.rect(ctx, G['c0'], y0, G['c1'] - G['c0'], y1 - y0, col)
    tw = ph * 0.075
    n = int((G['c1'] - G['c0']) / tw) + 2
    for i in range(n):
        C.rect(ctx, G['c0'] + i * tw, y0, 1.5, y1 - y0, C.alpha(s.ink, 0.07))
    k = 0
    y = y1
    while y > y0:
        C.rect(ctx, G['c0'], y, G['c1'] - G['c0'], 1.5, C.alpha(s.ink, 0.07))
        y -= tw * 0.5
        k += 1


def _floor(ctx, A, s, S):
    """a floor of square tiles going back to the counter, every other one a shade darker"""
    W, H = C.W, C.H
    ph, fl = A['person_h'], A['floor']
    base = C.mixc(C.mixc(C.mixc(s.paper, tone('wood'), 0.3), s.accent, 0.08), tone('night'), 0.3 * S['night'])
    vx = W / 2
    with C.bleed():
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, base)
        rows, k = [fl], ph * 0.07                        # each row of tiles a little deeper than the one behind it
        while rows[-1] < H + 40:
            rows.append(rows[-1] + k)
            k *= 1.25
        sp = ph * 0.15
        spread = lambda y: 1 + (y - fl) / (ph * 0.55)
        for r in range(len(rows) - 1):
            ya, yb = rows[r], rows[r + 1]
            for i in range(-26, 26):
                if (i + r) % 2:
                    continue
                xa0, xa1 = vx + i * sp * spread(ya), vx + (i + 1) * sp * spread(ya)
                xb0, xb1 = vx + i * sp * spread(yb), vx + (i + 1) * sp * spread(yb)
                ctx.new_path(); C.poly(ctx, [(xa0, ya), (xa1, ya), (xb1, yb), (xb0, yb)])
                C.fill(ctx, C.alpha(s.ink, 0.045))
        ctx.set_source(C.lgrad(0, fl, 0, H, [(0, C.alpha(s.ink, 0.12)), (0.3, C.alpha(s.ink, 0.0))])); ctx.rectangle(-300, fl, W + 600, H - fl + 300); ctx.fill()


def _window(ctx, A, s, t, S):
    """the window over the tap: the sky of the hour (gold at seven, blue, rose, then the evening) over the garden
    hedge, a tree outside stirring in the wind, plants on the sill, and the blind coming down at night"""
    ph = A['person_h']
    gx, gy, gw, gh = A['window']
    n = S['night'] / 0.85
    low = abs(S['sun'] - 0.5) * 2
    frame = C.mixc(s.paper, s.muted, 0.12)
    look.block(ctx, lambda: C.rrect(ctx, gx - ph * 0.035, gy - ph * 0.035, gw + ph * 0.07, gh + ph * 0.07, ph * 0.012), frame, shadow=False)
    top = C.mixc(C.mixc(tone('sky'), s.primary, 0.15), C.mixc(tone('night'), s.primary, 0.2), n)
    hor = C.mixc(C.mixc(top, s.paper, 0.3), s.accent, 0.55 * low * (1 - n))
    with C.clip(ctx, lambda: ctx.rectangle(gx, gy, gw, gh)):
        ctx.set_source(C.lgrad(0, gy, 0, gy + gh, [(0, top), (1, hor)])); ctx.paint()
        r = C.rnd(41)
        for i in range(12):                                     # stars, by night
            C.circle(ctx, gx + r.random() * gw, gy + r.random() * gh * 0.5, max(1.2, ph * 0.004), C.alpha(s.paper, n * (0.6 + 0.4 * C.wob(t, 0.5, i))))
        for i in range(2):                                      # clouds drifting by day
            cx = gx + ((t * gw * 0.015 * (1 + i * 0.6) + gw * (0.15 + 0.5 * i)) % (gw * 1.5)) - gw * 0.25
            cy = gy + gh * (0.2 + 0.22 * i)
            for dx, rr in ((-0.07, 0.045), (0, 0.065), (0.08, 0.045)):
                C.circle(ctx, cx + dx * gw, cy, rr * gw, C.alpha(C.mixc(s.paper, s.accent, 0.3 * low), 0.85 * (1 - n)))
        leaf = C.mixc(C.mixc(tone('plant'), s.ink, 0.25), C.mixc(C.mixc(tone('night'), tone('plant'), 0.3), s.ink, 0.1), 0.7 * n)
        trunk = C.mixc(C.mixc(tone('wood'), s.ink, 0.4), tone('night'), 0.6 * n)
        tx0 = gx + gw * 0.82
        C.line(ctx, [(tx0, gy + gh), (tx0 + ph * 0.01, gy + gh * 0.45)], trunk, ph * 0.03)
        for i, (u, v, rr) in enumerate(((0.7, 0.3, 0.13), (0.88, 0.22, 0.15), (0.98, 0.38, 0.13), (0.78, 0.45, 0.12), (0.62, 0.42, 0.09))):
            sway = ph * 0.014 * math.sin(t * 1.3 + i * 0.9) + ph * 0.006 * math.sin(t * 2.9 + i * 2.1)
            C.circle(ctx, gx + gw * u + sway, gy + gh * v + sway * 0.3, gw * rr, C.mixc(leaf, s.paper, 0.08 * (i % 2)))
        hedge = C.mixc(leaf, s.ink, 0.12)
        for i in range(9):
            C.circle(ctx, gx + gw * i / 8, gy + gh * 0.95, gw * 0.09, hedge)
        if S['blind'] > 0.01:
            bh = gh * S['blind']
            C.rect(ctx, gx, gy, gw, bh, C.mixc(s.paper, s.muted, 0.25))
            for i in range(int(bh / (gh * 0.06)) + 1):
                C.rect(ctx, gx, gy + i * gh * 0.06, gw, gh * 0.008, C.alpha(s.ink, 0.12))
            C.rect(ctx, gx, gy + bh - gh * 0.02, gw, gh * 0.02, C.mixc(s.paper, s.muted, 0.45))
    C.rect(ctx, gx + gw / 2 - ph * 0.012, gy, ph * 0.024, gh, frame)
    C.rect(ctx, gx, gy + gh * 0.42 - ph * 0.012, gw, ph * 0.024, frame)
    sx, sy, sw = gx - ph * 0.06, gy + gh + ph * 0.02, gw + ph * 0.12
    C.rect(ctx, sx, sy, sw, ph * 0.03, C.mixc(s.paper, s.muted, 0.28), ph * 0.008)
    props.plant(ctx, sx + sw * 0.16, sy, ph * 0.13, kind='succulent', pot='accent', t=t, seed=3, shadow=False)
    props.plant(ctx, sx + sw * 0.82, sy, ph * 0.17, kind='leafy', pot='secondary', t=t, seed=5, shadow=False)


def _cupboards(ctx, A, s, S):
    """wall cupboards either side of the window, with a shelf of jars under the right ones"""
    ph = A['person_h']
    G = A['_']
    x, y, w, h = A['window']
    col = C.mixc(C.mixc(s.secondary, s.paper, 0.55), tone('night'), 0.2 * S['night'])
    y0 = y - ph * 0.12 if G['land'] else -ph * 0.1            # in a tall frame they go up to the ceiling
    y1 = A['counter'] - ph * (0.46 if G['land'] else 0.48)
    for a, b in ((G['c0'] + ph * 0.02, x - ph * 0.12), (x + w + ph * 0.12, G['c1'] - ph * 0.02)):
        if b - a < ph * 0.2:
            continue
        n = max(1, int(round((b - a) / (ph * 0.34))))
        dw = (b - a) / n
        C.rect(ctx, a, y1, b - a, ph * 0.02, C.alpha(s.ink, 0.12))                 # their shadow on the tiles
        for i in range(n):
            box = (a + dw * i + 1, y0, dw - 2, y1 - y0)
            look.block(ctx, lambda: C.rrect(ctx, *box, ph * 0.01), col, shadow=False)
            C.rect(ctx, box[0] + dw * 0.08, y0 + (y1 - y0) * 0.06, dw * 0.84 - 2, (y1 - y0) * 0.88, C.alpha(s.ink, 0.05), ph * 0.004)
            hx = box[0] + (dw * 0.84 if i % 2 == 0 else dw * 0.12)
            C.rect(ctx, hx - ph * 0.006, y1 - ph * 0.12, ph * 0.012, ph * 0.08, tone('metal'), ph * 0.006)
        if S['lamp'] > 0:                                        # the strip lights under them, on in the evening
            C.rect(ctx, a + ph * 0.02, y1 - ph * 0.012, b - a - ph * 0.04, ph * 0.01, C.mixc(s.paper, s.accent, 0.3 * S['lamp']))
            with C.clip(ctx, lambda: ctx.rectangle(a, y1, b - a, A['counter'] - y1)):
                ctx.set_source(C.lgrad(0, y1, 0, A['counter'], [(0, C.alpha(C.mixc(s.paper, s.accent, 0.4), 0.45 * S['lamp'])), (1, C.alpha(C.mixc(s.paper, s.accent, 0.4), 0.0))]))
                ctx.paint()


def _door(ctx, A, s, t, S, o):
    """the back door to the garden, its top half glazed: the garden at the hour, and the door's swing"""
    ph, fl = A['person_h'], A['floor']
    x = A['door'][0]
    dh = ph * 1.16

    def garden(c, box):
        bx, by, bw, bh = box
        sky = C.mixc(C.mixc(tone('sky'), s.paper, 0.2), C.mixc(tone('night'), s.primary, 0.25), S['night'] / 0.85)
        c.set_source(C.lgrad(0, by, 0, by + bh, [(0, sky), (1, C.mixc(sky, s.accent, 0.2))])); c.paint()
        green = C.mixc(C.mixc(tone('plant'), s.ink, 0.2), tone('night'), 0.5 * S['night'])
        for i in range(4):
            C.circle(c, bx + bw * (0.1 + 0.3 * i), by + bh * 0.5, bw * 0.28, green)
        C.rect(c, bx - 10, by + bh * 0.52, bw + 20, bh, C.mixc(green, s.ink, 0.15))
        C.rect(c, bx + bw * 0.3, by + bh * 0.7, bw * 0.4, bh, C.mixc(C.mixc(s.paper, s.muted, 0.5), tone('night'), 0.4 * S['night']))
    sw = C.clamp(o.get('door', 0.0))
    props.door(ctx, x, fl, dh, sw, col=C.mixc(s.secondary, s.ink, 0.15), frame='paper', hinge='right', beyond=garden, shadow=False)
    if sw < 0.01:                                       # the glazed top half of the shut door
        dw = dh * 0.44
        gx, gy, gw, gh = x - dw * 0.34, fl - dh * 0.9, dw * 0.68, dh * 0.36
        look.block(ctx, lambda: C.rrect(ctx, gx - ph * 0.012, gy - ph * 0.012, gw + ph * 0.024, gh + ph * 0.024, ph * 0.008),
                   C.mixc(s.secondary, s.ink, 0.25), shadow=False)
        with C.clip(ctx, lambda: ctx.rectangle(gx, gy, gw, gh)):
            garden(ctx, (gx, gy, gw, gh))
            ctx.new_path(); C.poly(ctx, [(gx + gw * 0.6, gy), (gx + gw * 0.8, gy), (gx + gw * 0.4, gy + gh), (gx + gw * 0.2, gy + gh)])
            C.fill(ctx, C.alpha(s.paper, 0.18))
        C.rect(ctx, gx + gw / 2 - ph * 0.006, gy, ph * 0.012, gh, C.mixc(s.secondary, s.ink, 0.25))
        C.rect(ctx, gx, gy + gh / 2 - ph * 0.006, gw, ph * 0.012, C.mixc(s.secondary, s.ink, 0.25))


def _on_counter(ctx, A, s, t, S):
    """the toaster, the kettle, the tap and basin with a rack of drying plates, a bread board, jars and the microwave"""
    ph, top = A['person_h'], A['counter']
    G = A['_']
    food = S['food']
    for i, col in enumerate(('accent', 'primary', 'secondary')):                # three jars against the tiles
        jx = G['kx'] + ph * (0.14 + 0.07 * i) if G['land'] else G['toast'] - ph * 0.03 + ph * 0.07 * i + ph * 0.42
        jh = ph * (0.11 - 0.015 * i)
        if not G['land'] and i:
            continue
        look.block(ctx, lambda: C.rrect(ctx, jx - ph * 0.026, top - jh, ph * 0.052, jh, ph * 0.01), C.alpha(C.mixc(s.paper, tone('glow'), 0.3), 0.9), shadow=False)
        C.rect(ctx, jx - ph * 0.022, top - jh * 0.62, ph * 0.044, jh * 0.58, C.mixc(s.col(col), s.paper, 0.3), ph * 0.006)
        C.rect(ctx, jx - ph * 0.028, top - jh - ph * 0.014, ph * 0.056, ph * 0.016, C.mixc(tone('wood'), s.ink, 0.1), ph * 0.004)
    props.toaster(ctx, G['toast'], top, ph * 0.13, pop=S['pop'] if food else 0.0, heat=(1 - S['pop']) if food else 0.0,
                  brown=0.6, col='primary', toast=S['toast'] if food else 0.0)
    props.kettle(ctx, G['kx'], top, ph * 0.2, steam=S['steam'] if food else 0.0, on=S['boil'] if food else 0.0,
                 boil=S['boil'] if food else 0.0, level=0.5, t=t, col='paper')
    wx = G['wx']
    rx = wx + ph * (0.36 if G['land'] else 0.3)
    if food:                                                                      # the breakfast things drying
        arrive(ctx, S['dishes'], rx, top, lambda: _rack(ctx, rx, top, ph, s))
    tp = props.tap(ctx, wx, top, ph * 0.3, run=0.0, t=t, basin=True)
    m = props.microwave(ctx, G['mw'], top, ph * (0.44 if G['land'] else 0.4), on=S['mw'] if food else 0.0, t=t, col='paper')
    if food and S['mw'] > 0:                                                      # supper turning in the light
        bx, by, bw, bh = m['inside']
        glow(ctx, bx + bw / 2, by + bh / 2, bw * 0.9, C.mixc(s.accent, s.paper, 0.3), 0.35 * S['mw'])


def _rack(ctx, x, top, ph, s):
    """a wire rack of plates and a mug drying beside the basin"""
    w = ph * 0.2
    metal = tone('metal')
    for i in range(4):
        px = x - w * 0.3 + i * w * 0.2
        look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, px, top - ph * 0.08, ph * 0.012, ph * 0.075)), C.mixc(s.paper, s.soft, 0.2 + 0.1 * (i % 2)), shadow=False)
    C.rect(ctx, x - w / 2, top - ph * 0.05, w, ph * 0.008, metal)
    C.rect(ctx, x - w / 2, top - ph * 0.012, w, ph * 0.012, metal)
    for q in (-0.5, 0.5):
        C.rect(ctx, x + q * w - ph * 0.004, top - ph * 0.05, ph * 0.008, ph * 0.05, metal)
    props.cup(ctx, x + w * 0.62, top, ph * 0.08, col='accent', steam=0.0, t=0.0)


def _light(ctx, A, s, t, S):
    """the sun through the window: a beam to the floor and its patch, which crosses the room as the day goes"""
    ph, fl = A['person_h'], A['floor']
    x, y, w, h = A['window']
    tint, k = _sky_tint(s, S)
    k *= 1 - S['blind']
    if k < 0.01:
        return
    sh = (0.5 - S['sun']) * ph * 2.2                       # morning: thrown to the right; evening: to the left
    drop = ph * (0.5 + 0.35 * abs(S['sun'] - 0.5) * 2)
    y0, y1 = fl + ph * 0.06, fl + ph * 0.06 + drop * 0.5
    patch = [(x + sh, y0), (x + w + sh, y0), (x + w + sh * 1.6, y1), (x + sh * 1.6, y1)]
    with C.bleed():
        warm = C.mixc(tint, s.accent, 0.25)
        for g in (0.024, 0.012, 0.0):                                   # the patch, soft at its edges,
            gx, gy = ph * g, ph * g * 0.4
            ctx.new_path(); C.poly(ctx, [(patch[0][0] - gx, y0 - gy), (patch[1][0] + gx, y0 - gy), (patch[2][0] + gx, y1 + gy), (patch[3][0] - gx, y1 + gy)])
            ctx.set_source(C.lgrad(0, y0, 0, y1, [(0, C.alpha(warm, k * 0.5)), (1, C.alpha(warm, k * 0.15))])); ctx.fill()
        lerp = lambda u, v: (x + w * u + sh * (1 + 0.6 * v), y0 + (y1 - y0) * v)
        bar = ph * 0.012
        ctx.new_path(); C.poly(ctx, [lerp(0.5, 0), lerp(0.5, 1), (lerp(0.5, 1)[0] + bar * 1.6, y1), (lerp(0.5, 0)[0] + bar, y0)])
        C.fill(ctx, C.alpha(C.mixc(tone('wood'), s.ink, 0.5), 0.05 * k / 0.28))      # crossed by the glazing bars' shadow
        my = 0.52
        ctx.new_path(); C.poly(ctx, [lerp(0, my), lerp(1, my), (lerp(1, my)[0], lerp(1, my)[1] + bar * 0.7), (lerp(0, my)[0], lerp(0, my)[1] + bar * 0.7)])
        C.fill(ctx, C.alpha(C.mixc(tone('wood'), s.ink, 0.5), 0.05 * k / 0.28))
        with C.clip(ctx, lambda: C.poly(ctx, patch)):                  # the tree outside, dappling it
            for i in range(5):
                lx = patch[1][0] - w * (0.12 + 0.1 * i) + ph * 0.02 * math.sin(t * 1.3 + i * 0.9)
                C.circle(ctx, lx, y0 + (y1 - y0) * (0.3 + 0.12 * (i % 3)), w * 0.07, C.alpha(C.mixc(tone('wood'), s.ink, 0.5), 0.05 * k / 0.28))
        with C.clip(ctx, lambda: C.poly(ctx, patch)):                  # dust turning in the light over it
            amb.specks(ctx, t, n=10, seed=7, col=C.alpha(s.paper, 0.6 * k / 0.28), box=(min(x + sh, x + sh * 1.6), y0 - ph * 0.3, w + abs(sh) * 0.6, y1 - y0 + ph * 0.3))


def front(ctx, t, dial=0.0, **o):
    """the table over the pair's knees, and what is on it at the hour: breakfast, the fruit bowl, the shopping bag,
    supper for two"""
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _day(d, o)
    ph = A['person_h']
    tx, top = A['table']
    tw = G['tw']
    props.table(ctx, tx, G['yf'], tw, ph * TABLE_H, col=C.mixc(tone('wood'), s.paper, 0.15))
    if not S['food']:
        return
    for q in (-1, 1):                                            # breakfast: a cup each
        cx = tx + q * tw * 0.3
        arrive(ctx, S['breakfast'], cx, top, lambda: props.cup(ctx, cx, top, ph * 0.075, col='accent' if q < 0 else 'primary',
                                                               steam=1.0 - C.clamp(d / 0.2), t=t))

    def toast():
        """the toast, on its plate"""
        _plate(ctx, tx, top, ph, s)
        for i in range(2):
            look.block(ctx, lambda: C.rrect(ctx, tx - ph * 0.05 + i * ph * 0.05, top - ph * 0.03 - ph * 0.012 * i, ph * 0.06, ph * 0.03, ph * 0.008),
                       C.mixc(tone('wood'), s.accent, 0.5), shadow=False)
    arrive(ctx, S['breakfast'] * (1 - S['toast']), tx, top, toast, drop=ph * 0.05)
    bowl = tx + tw * 0.05 * S['bag']                             # the fruit bowl, full since the shopping came
    arrive(ctx, S['shopping'] * (1 - S['supper']), bowl, top, lambda: _bowl(ctx, bowl, top, ph, s))
    arrive(ctx, S['bag'], tx - tw * 0.3, top, lambda: _bag(ctx, tx - tw * 0.3, top, ph, s), drop=ph * 0.05)

    def supper():
        """supper, laid for two, the pot between them"""
        for q in (-1, 1):
            props.cup(ctx, tx + q * tw * 0.17, top, ph * 0.07, kind='glass', steam=0.0)
            _plate(ctx, tx + q * tw * 0.33, top, ph, s)
        _pot(ctx, tx, top, ph, s, t)
    arrive(ctx, S['supper'], tx, top, supper, small=0.85)


def _plate(ctx, x, top, ph, s):
    """a plate on the table seen edge on"""
    look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, x, top - ph * 0.008, ph * 0.09, ph * 0.012)), C.mixc(s.paper, s.soft, 0.15), shadow=False)


def _bowl(ctx, x, top, ph, s):
    """a fruit bowl heaped with round fruit"""
    for i, (u, v, c) in enumerate(((-0.05, 0.07, 'accent'), (0.0, 0.1, 'secondary'), (0.05, 0.07, 'primary'), (-0.025, 0.12, 'accent'))):
        C.circle(ctx, x + ph * u, top - ph * v, ph * 0.032, C.mixc(s.col(c), s.paper, 0.1))
        C.circle(ctx, x + ph * u - ph * 0.01, top - ph * v - ph * 0.01, ph * 0.008, C.alpha(s.paper, 0.4))
    look.block(ctx, lambda: (ctx.new_path(), ctx.move_to(x - ph * 0.1, top - ph * 0.07),
                             ctx.curve_to(x - ph * 0.08, top, x + ph * 0.08, top, x + ph * 0.1, top - ph * 0.07), ctx.close_path()),
               C.mixc(s.paper, s.soft, 0.35), shadow=False)


def _pot(ctx, x, top, ph, s, t):
    """a lidded pot on a trivet, steam curling from under its lid"""
    w, h = ph * 0.15, ph * 0.08
    C.rect(ctx, x - w * 0.45, top - ph * 0.01, w * 0.9, ph * 0.01, C.mixc(tone('wood'), s.ink, 0.3))
    col = C.mixc(s.accent, tone('alarm'), 0.3)
    for q in (-1, 1):
        hx = x + q * (w / 2 + ph * 0.006) - ph * 0.012
        look.block(ctx, lambda: C.rrect(ctx, hx, top - h * 0.85, ph * 0.024, ph * 0.014, ph * 0.006), C.mixc(col, s.ink, 0.3), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, top - ph * 0.01 - h, w, h, ph * 0.014), col, shadow=False)
    C.rect(ctx, x - w / 2, top - ph * 0.01 - h * 0.7, w, h * 0.08, C.alpha(s.paper, 0.25))
    look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, x, top - ph * 0.01 - h, w * 0.52, ph * 0.014)), C.mixc(col, s.ink, 0.15), shadow=False)
    C.circle(ctx, x, top - ph * 0.01 - h - ph * 0.018, ph * 0.012, C.mixc(col, s.ink, 0.35))
    for j in range(4):                                          # the steam
        u = (t * 0.35 + j / 4) % 1.0
        pts = [(x + w * (j - 1.5) * 0.22 + ph * 0.02 * math.sin(u * 6 + v * 1.5 + j), top - h - ph * (0.03 + 0.22 * u) - ph * 0.05 * v) for v in (0, 0.5, 1)]
        C.line(ctx, pts, C.alpha(s.paper, 0.55 * math.sin(u * math.pi)), max(2.0, ph * 0.01))


def _bag(ctx, x, top, ph, s):
    """a paper shopping bag, a loaf and greens showing over its top"""
    w, h = ph * 0.14, ph * 0.17
    look.block(ctx, lambda: C.rrect(ctx, x - ph * 0.015, top - h - ph * 0.06, ph * 0.03, ph * 0.1, ph * 0.01), C.mixc(tone('wood'), s.accent, 0.4), shadow=False)
    for i in range(3):
        C.line(ctx, [(x + ph * 0.02 + i * ph * 0.012, top - h), (x + ph * 0.03 + i * ph * 0.02, top - h - ph * 0.08)], C.mixc(tone('plant'), s.ink, 0.1), max(2.0, ph * 0.008))
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, top - h, w, h, ph * 0.006), C.mixc(tone('wood'), s.paper, 0.45), shadow=False)
    C.rect(ctx, x - w / 2, top - h, w, h * 0.12, C.alpha(s.ink, 0.06))
