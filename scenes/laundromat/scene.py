"""Laundromat: a self-service laundry straight on: a row of front-loading washers along the back wall, dryers
stacked two high beside them, a shelf of soap over the washers, a strip of high windows, a ceiling fan turning, a row
of joined plastic seats in front, a laundry cart, and a folding table with a change machine behind it.

The film seats people on the row of seats: `sit('seat_l', build)` and `sit('seat_r', build)` give the point and height
for figure.person(..., 'sit-chair', yaw=90), facing the camera, while the washing goes round behind them. Two people:
`a, b = pair(left, right)` picks their seats by their builds (side by side, each sitting a little toward its own end
with `sit(a, left, beside=right)`, or, for two broad builds, the end seat with the middle one empty: then pass
end=True to back() and the full basket waits on the floor; seat_check() measures it at full size). The film stands
someone at the folding table on `fold` (feet; the table is drawn over the legs by front()) and puts the cast's own
washer at `washer` (the middle of its door) and dryer at `dryer`. dial 0: a Sunday morning, the shop just open, one
early washer already turning, a full basket on the end seat. Then the cast's wash goes in and round, the other
machines fill and empty, the wash moves to the dryer and tumbles there, the clothes come out and the folded pile grows
on the table; dial 1: late at night, the high windows dark, most machines still, the folded pile done and the basket
full again, one stranger's machine still going, and a lost sock on the floor. Options: crowd=False (no other
machines run), wash (0..1, the cast's washer running, overriding the dial's), end (someone sits on the end seat).
Anchors: seat_l, seat_r, seat_end (seat tops), fold (feet behind the table), washer, dryer (door middles), table (the
middle of the table top), floor, person_h.
"""
import math
from motionkit import core as C, look, amb, props
from motionkit.scenes import tone, fit, landscape, glow, come, pieces, arrive

SEAT_H = 0.2214                                          # the seats' tops above the floor, in person heights (pop-sam's)
TABLE_H = 0.5                                            # the folding table's top
STANDINS = {'seat_l': ('seated', 1.0), 'seat_r': ('seated', 1.0), 'fold': 'stand'}
SHEET = {'close': {}}
MINE = 1                                                 # which washer is the cast's
GAP = 0.01                                               # the least room between two people side by side (person heights)
NUDGE = 0.04                                             # how far a person may sit off the middle of the seat, away from a neighbour
MYDRYER = 1                                              # and which dryer


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.44 if land else 0.3)                       # people on the seats, at the front
    pw = ph * (1.0 if land else 0.82)                      # the scale at the back wall (a tall frame looks further in)
    fl = H * (0.72 if land else 0.6)                       # the foot of the back wall
    yf = fl + ph * 0.24 if land else H * 0.8               # the floor under the seats
    ww = pw * 0.34                                         # a washer's width
    if land:
        washers = [W * 0.04 + ww * 0.55 + i * ww * 1.06 for i in range(5)]
        dx0, dcols = W * 0.505, 2
        seats = [W * 0.28 + i * ph * 0.33 for i in range(3)]
        tx, cart = W * 0.8, W * 0.95
        ty = yf + ph * 0.04
    else:
        washers = [W * 0.03 + ww * 0.55 + i * ww * 1.06 for i in range(3)]
        dx0, dcols = W * 0.555, 2
        seats = [W * 0.14 + i * ph * 0.33 for i in range(3)]
        tx, cart = W * 0.8, None
        ty = yf + ph * 0.02
    dw = pw * 0.4
    dryers = [(dx0 + dw * (0.55 + c * 1.04), row) for c in range(dcols) for row in (0, 1)]
    A = {'floor': fl, 'person_h': ph}
    A['seat_l'] = (seats[0], yf - ph * SEAT_H)
    A['seat_r'] = (seats[1], yf - ph * SEAT_H)
    A['seat_end'] = (seats[2], yf - ph * SEAT_H)          # the end seat: for a second person too broad for seat_r
    A['washer'] = (washers[MINE], fl - pw * 0.06 - pw * 0.5 * 0.42)
    dxx, drow = dryers[MYDRYER]
    A['dryer'] = (dxx, fl - pw * (0.04 + 0.56 * drow) - pw * 0.54 * 0.42)
    A['fold'] = (tx, (fl + pw * 0.06) if land else ty - ph * 0.12)
    A['table'] = (tx, ty - ph * TABLE_H)
    A['_'] = {'yf': yf, 'ty': ty, 'ww': ww, 'dw': dw, 'pw': pw, 'washers': washers, 'dryers': dryers, 'seats': seats,
              'tx': tx, 'cart': cart, 'land': land}
    return A


def sit(name, build='pop-sam', pose='sit-chair', beside=None):
    """(x, y, h) for a person on seat_l, seat_r or seat_end: figure.person(ctx, x, y, h, build, pose, yaw=90) rests
    the hips on the seat, facing the camera. beside: the build on the next seat (seat_l and seat_r side by side, as
    pair() gives them): each sits as far toward its own end of the seat as GAP between them asks, NUDGE at most"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    if beside and name in ('seat_l', 'seat_r'):
        r = room(build, beside, None, pose) if name == 'seat_l' else room(beside, build, None, pose)
        x += (-1 if name == 'seat_l' else 1) * A['person_h'] * C.clamp((GAP - r) / 2, 0.0, NUDGE)
    return x, top - F.seat_y(build, 0.0, h, pose), h


_PROFILES = {}


def _profile(build, pose='sit-chair'):
    """how far a person seated on these seats reaches left and right of the seat's middle, row by row from above the
    head to the floor, in person heights (drawn once per build and pose): (left, right) lists, None where empty"""
    key = (build, pose)
    if key not in _PROFILES:
        import cairo
        import numpy as np
        from motionkit import figure as F
        ph, cx, top = 400.0, 400, 560                    # drawn at a person height of 400 px, the seat top at 560
        h = ph * F.height_of(build) / F.height_of('pop-sam')
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 2 * cx, 700)
        F.person(cairo.Context(s), cx, top - F.seat_y(build, 0.0, h, pose), h, build, pose, yaw=90)
        s.flush()
        a = np.ndarray((700, 2 * cx), np.uint32, s.get_data(), strides=(s.get_stride(), 4)) >> 24 > 128
        lt, rt = [], []
        for row in a:
            xs = np.flatnonzero(row)
            lt.append((cx - xs[0]) / ph if len(xs) else None)
            rt.append((xs[-1] + 1 - cx) / ph if len(xs) else None)
        _PROFILES[key] = (lt, rt)
    return _PROFILES[key]


def room(left, right, pitch=None, pose='sit-chair'):
    """the least room (person heights) between two people seated side by side, `left` on the left seat and `right`
    `pitch` person heights to its right (default: seat_l to seat_r); below nought they overlap"""
    A = layout()
    if pitch is None:
        pitch = (A['seat_r'][0] - A['seat_l'][0]) / A['person_h']
    _, rt = _profile(left, pose)
    lt, _ = _profile(right, pose)
    return min((pitch - a - b for a, b in zip(rt, lt) if a is not None and b is not None), default=pitch)


def pair(left, right, pose='sit-chair'):
    """the anchors for two people on the row of seats: ('seat_l', 'seat_r') when they fit side by side with GAP
    between them, each moved up to NUDGE toward its own end of the seat (sit(..., beside=the other)), else ('seat_l',
    'seat_end') with the middle seat left empty (two broad builds: an arm would lie over the neighbour's); then pass
    end=True to back(), so the basket waits on the floor, not on the end seat"""
    return ('seat_l', 'seat_r') if room(left, right, None, pose) + 2 * NUDGE >= GAP - 1e-9 else ('seat_l', 'seat_end')


def seat_check(builds=None, place=None, end=True):
    """problems (strings, empty when sound) of the row of seats at this screen size: every two of the cast (`builds`,
    default figure.CAST_ORDER), seated as pair() and sit(..., beside=) place them, drawn at full size, keep at least
    half of GAP apart on every row (no arm over a neighbour's), nobody sits more than NUDGE off a seat's middle, and
    back(end=True) keeps the end seat clear of the basket. place(left, right) -> two (x, y, h): the self-test's
    broken copy; end: what back() is told when the end seat is taken"""
    import cairo
    import numpy as np
    from motionkit import figure as F
    builds = list(builds or F.CAST_ORDER)
    A = layout()
    ph = A['person_h']
    bad = []
    ext = {}                                              # (build, anchor) -> rows (left, right of the anchor), px

    def rows(b, name):
        if (b, name) not in ext:
            x, y, h = sit(name, b)
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W, C.H)
            F.person(cairo.Context(surf), x, y, h, b, 'sit-chair', yaw=90)
            surf.flush()
            a = np.ndarray((C.H, C.W), np.uint32, surf.get_data(), strides=(surf.get_stride(), 4)) >> 24 > 128
            any_ = a.any(1)
            lo = np.where(any_, a.argmax(1), 0).astype(float)
            hi = np.where(any_, C.W - a[:, ::-1].argmax(1), 0).astype(float)
            ext[(b, name)] = (any_, x - lo, hi - x, x)
        return ext[(b, name)]
    for lb in builds:
        for rb in builds:
            if place:
                (xl, _, _), (xr, _, _) = place(lb, rb)
                nl, nr = 'seat_l', 'seat_r'
            else:
                nl, nr = pair(lb, rb)
                xl, xr = sit(nl, lb, beside=rb)[0], sit(nr, rb, beside=lb)[0]
            on_l, _, rl, x0l = rows(lb, nl)
            on_r, lr, _, x0r = rows(rb, nr)
            both = on_l & on_r
            if not both.any():
                continue
            gap = float(((xr - lr) - (xl + rl))[both].min())
            if gap < 0.5 * GAP * ph:
                bad.append(f'{lb} on {nl} and {rb} on {nr}: {gap:.1f} px apart at the closest (at least {0.5 * GAP * ph:.1f})')
            for nm, x, x0 in ((nl, xl, x0l), (nr, xr, x0r)):
                if abs(x - x0) > NUDGE * ph + 1e-6:
                    bad.append(f'{lb} and {rb}: the one on {nm} sits {abs(x - x0) / ph:.3f} off the seat (NUDGE {NUDGE})')
    xe, top = A['seat_end']
    sw = ph * 0.29
    box = (int(xe - sw * 0.38), int(top - ph * 0.28), int(xe + sw * 0.38), int(top - ph * 0.02))

    def seat_pixels(dial):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W, C.H)
        back(cairo.Context(surf), 1.0, dial, end=end)
        surf.flush()
        a = np.ndarray((C.H, C.W, 4), np.uint8, surf.get_data(), strides=(surf.get_stride(), 4, 1))
        return a[box[1]:box[3], box[0]:box[2], :3].astype(int)
    for dial, ref in ((0.0, 0.5), (1.0, 0.92)):            # midday and the late evening: the basket is not on the seat then
        d = float(np.abs(seat_pixels(dial) - seat_pixels(ref)).mean())
        if d > 1.0:
            bad.append(f'back(end={end}) at dial {dial:g}: the end seat is not clear (it differs from dial {ref:g}, '
                       f'when no basket is on it, by {d:.1f})')
    return bad


def seat_selftest():
    """True when seat_check passes the scene and catches two broken copies: two people always on seat_l and seat_r at
    the seats' middles (a broad build's arm over its neighbour's), and the basket left on the end seat"""
    some = ('pop-sam', 'pop-max', 'pop-bruno', 'pop-tom', 'pop-mei')
    if seat_check(some):
        return False
    if not seat_check(some, place=lambda l, r: (sit('seat_l', l), sit('seat_r', r))):
        return False
    return any('end seat' in b for b in seat_check(('pop-sam',), end=False))


def framings():
    """camera keys: wide (the laundromat), medium (the seats and the washers), close (the seats), washer (the cast's
    washer door), fold (the folding table)"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    G = A['_']
    land = landscape()
    sx, sy = A['seat_l']
    wx, wy = A['washer']
    fx, fy = A['fold']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.4 if land else 1.3, (sx + A['seat_r'][0]) / 2 - ph * 0.2 if land else C.W / 2, fl - ph * (0.42 if land else 0.1)),
            'close': fit(2.0 if land else 1.6, (sx + A['seat_r'][0]) / 2, sy - ph * 0.3),
            'washer': fit(3.2 if land else 2.6, wx, wy),
            'fold': fit(2.0 if land else 1.7, fx, fy - ph * 0.6)}


def _day(d, o):
    """the Sunday as numbers: hours (half past eight in the morning to eleven at night), night (0..1), mine (the cast's washer running), dry (the dryer tumbling), pile (how
    much is folded), basket (on the seat 1 / on the floor 0), others (how busy the other machines are), sock, end
    (someone sits on the end seat: the full basket waits on the floor beside it)"""
    return dict(hours=8.5 + 14.5 * d, night=C.smooth(C.clamp((d - 0.62) / 0.3)),
                mine=C.clamp(o.get('wash', come(d, 0.11) * (1 - come(d, 0.46)))),
                dry=come(d, 0.53) * (1 - come(d, 0.72)),
                pile=C.clamp((d - 0.75) / 0.17), basket=1.0 - come(d, 0.09) + come(d, 0.95),
                others=C.clamp(math.sin(math.pi * C.clamp((d - 0.05) / 0.85)) * 1.6) if o.get('crowd', True) else 0.0,
                sock=come(d, 0.72), crowd=o.get('crowd', True), end=bool(o.get('end', False)))


def back(ctx, t, dial=0.0, **o):
    """the wall, the high windows, the shelf of soap, the washers and the dryers turning, the change machine, the
    floor, the ceiling fan, the seats and the cart"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _day(d, o)
    ph, fl = G['pw'], A['floor']                                      # the wall's own scale
    wall = C.mixc(C.mixc(tone('wall'), s.secondary, 0.18), C.mixc(tone('night'), s.primary, 0.2), 0.25 * S['night'])
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, fl + 310, wall)
        C.rect(ctx, -300, fl - ph * 0.5, W + 600, ph * 0.5, C.mixc(wall, s.paper, 0.25))       # tiles to waist height
        for i in range(-2, int(W / (ph * 0.1)) + 3):
            C.rect(ctx, i * ph * 0.1, fl - ph * 0.5, 1.5, ph * 0.5, C.alpha(s.ink, 0.05))
        for j in range(5):
            C.rect(ctx, -300, fl - ph * 0.1 * j, W + 600, 1.5, C.alpha(s.ink, 0.05))
    _windows(ctx, A, s, t, S)
    _floor(ctx, A, s, S)
    _shelf(ctx, A, s, t, S)
    for i, x in enumerate(G['washers']):
        run = S['mine'] if i == MINE else _other(S, i, 'w')
        _washer(ctx, x, fl, G['ww'], ph, s, t, run, i, S)
    for i, (x, row) in enumerate(G['dryers']):
        run = S['dry'] if i == MYDRYER else _other(S, i + 7, 'd')
        _dryer(ctx, x, fl - ph * (0.04 + 0.56 * row), G['dw'], ph, s, t, run, i, S)
    _changer(ctx, A, s, t, S)
    if S['sock'] > 0:                                             # the lost sock, dropped in front of the dryers
        x = G['dryers'][0][0] - G['dw'] * 0.1
        y = fl + ph * 0.06

        def sock():
            with C.at(ctx, x, y, rot=0.3 + 0.5 * (1 - S['sock'])):
                look.block(ctx, lambda: (ctx.new_path(), C.rrect(ctx, -ph * 0.05, -ph * 0.018, ph * 0.08, ph * 0.025, ph * 0.012),
                                         C.rrect(ctx, ph * 0.015, -ph * 0.018, ph * 0.03, ph * 0.05, ph * 0.014)), C.mixc(s.accent, s.paper, 0.3), shadow=False)
                C.rect(ctx, -ph * 0.05, -ph * 0.018, ph * 0.012, ph * 0.025, C.mixc(s.primary, s.paper, 0.2))
        arrive(ctx, S['sock'], x, y, sock, drop=ph * 0.12)
    _fan(ctx, A, s, t, S)
    if G['cart'] is not None:
        _cart(ctx, A, s, t, S)
    _seats(ctx, A, s, t, S)
    if S['night'] > 0:
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(tone('night'), s.primary, 0.3), 0.12 * S['night']))


def _other(S, i, kind):
    """is somebody else's machine i running at this hour: each runs a while, by a seeded share of the day's business;
    one stays on into the night and one is going at opening"""
    if not S['crowd']:
        return 0.0
    if kind == 'w' and i == 0:
        return 1.0                                                   # the early bird's, and the late one's
    r = C.rnd(i * 17 + 3)
    return C.smooth(C.clamp((S['others'] * 0.9 - r.random()) / 0.12))


def _windows(ctx, A, s, t, S):
    """a strip of high windows across the top of the wall: the sky of the hour, clouds by day, dark by night"""
    W = C.W
    ph = A['_']['pw']
    y0, h = (C.H * 0.035, ph * 0.24) if landscape() else (C.H * 0.09, ph * 0.3)
    sky = C.mixc(C.mixc(tone('sky'), s.paper, 0.2), C.mixc(tone('night'), s.primary, 0.25), S['night'])
    frame = C.mixc(s.paper, s.muted, 0.15)
    with C.bleed():
        C.rect(ctx, -300, y0 - ph * 0.02, W + 600, h + ph * 0.04, frame)
        C.rect(ctx, -300, y0, W + 600, h, sky)
        with C.clip(ctx, lambda: ctx.rectangle(-300, y0, W + 600, h)):
            for i in range(5):
                cx = ((t * ph * 0.03 + i * W * 0.27) % (W * 1.4)) - W * 0.2
                for dx, rr in ((-0.07, 0.05), (0, 0.075), (0.08, 0.05)):
                    C.circle(ctx, cx + dx * ph * 1.4, y0 + h * 0.55, rr * ph * 1.2, C.alpha(s.paper, 0.8 * (1 - S['night'])))
            r = C.rnd(5)
            for i in range(20):
                C.circle(ctx, r.random() * W, y0 + r.random() * h, max(1.2, ph * 0.004), C.alpha(s.paper, S['night'] * (0.5 + 0.5 * C.wob(t, 0.4, i))))
        n = int(W / (ph * 0.6)) + 2
        for i in range(n):
            C.rect(ctx, i * ph * 0.6 - ph * 0.01, y0, ph * 0.02, h, frame)
        C.rect(ctx, -300, y0 + h, W + 600, ph * 0.03, C.mixc(frame, s.ink, 0.1))


def _floor(ctx, A, s, S):
    """a chequered floor going back to the machines"""
    W, H = C.W, C.H
    ph, fl = A['_']['pw'], A['floor']
    base = C.mixc(C.mixc(s.paper, s.muted, 0.2), tone('night'), 0.2 * S['night'])
    dark = C.mixc(C.mixc(s.primary, s.ink, 0.45), tone('night'), 0.2 * S['night'])
    vx = W / 2
    with C.bleed():
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, base)
        rows, k = [fl], ph * 0.06
        while rows[-1] < H + 40:
            rows.append(rows[-1] + k)
            k *= 1.22
        sp = ph * 0.13
        spread = lambda y: 1 + (y - fl) / (ph * 0.45)
        for r in range(len(rows) - 1):
            ya, yb = rows[r], rows[r + 1]
            for i in range(-40, 40):
                if (i + r) % 2:
                    continue
                ctx.new_path(); C.poly(ctx, [(vx + i * sp * spread(ya), ya), (vx + (i + 1) * sp * spread(ya), ya),
                                             (vx + (i + 1) * sp * spread(yb), yb), (vx + i * sp * spread(yb), yb)])
                C.fill(ctx, C.alpha(dark, 0.16))
        ctx.set_source(C.lgrad(0, fl, 0, fl + ph * 0.3, [(0, C.alpha(s.ink, 0.15)), (1, C.alpha(s.ink, 0.0))]))
        ctx.rectangle(-300, fl, W + 600, ph * 0.3); ctx.fill()


def _shelf(ctx, A, s, t, S):
    """a shelf over the washers with soap and softener bottles and a box of powder, and the clock beside it"""
    ph, fl = A['_']['pw'], A['floor']
    G = A['_']
    ws = G['washers']
    x0, x1 = ws[0] - G['ww'] * 0.5, ws[-1] + G['ww'] * 0.5
    y = fl - ph * 0.86
    look.block(ctx, lambda: ctx.rectangle(x0, y, x1 - x0, ph * 0.025), C.mixc(tone('wood'), s.paper, 0.2), shadow=False)
    C.rect(ctx, x0, y + ph * 0.025, x1 - x0, ph * 0.012, C.alpha(s.ink, 0.1))
    pal = (s.primary, s.accent, s.secondary, s.soft)
    k = 0
    x = x0 + ph * 0.05
    while x < x1 - ph * 0.08:
        kind = k % 4
        c = C.mixc(pal[(k * 3) % 4], s.paper, 0.1)
        if kind == 3:                                                 # a box of powder
            look.block(ctx, lambda: C.rrect(ctx, x - ph * 0.04, y - ph * 0.09, ph * 0.08, ph * 0.09, ph * 0.006), c, shadow=False)
            C.rect(ctx, x - ph * 0.04, y - ph * 0.06, ph * 0.08, ph * 0.025, C.alpha(s.paper, 0.5))
            x += ph * 0.1
        else:                                                         # a bottle with a handle and a cap
            bw, bh = ph * 0.05, ph * (0.1 + 0.02 * kind)
            look.block(ctx, lambda: C.rrect(ctx, x - bw / 2, y - bh, bw, bh, bw * 0.25), c, shadow=False)
            C.rect(ctx, x - bw * 0.2, y - bh - ph * 0.02, bw * 0.4, ph * 0.022, C.mixc(c, s.ink, 0.3), bw * 0.1)
            C.rect(ctx, x - bw * 0.3, y - bh * 0.6, bw * 0.6, bh * 0.3, C.alpha(s.paper, 0.45), bw * 0.05)
            x += ph * 0.075
        k += 1
    if landscape():
        props.wall_clock(ctx, C.W * 0.15, y - ph * 0.28, ph * 0.07, hours=S['hours'], t=t)


def _drum(ctx, cx, cy, r, s, t, run, seed, kind, S):
    """what shows through a machine's round glass: the steel drum, and when running the washing turning in it
    (water and suds in a washer, warm light in a dryer)"""
    steel = C.mixc(tone('metal'), s.ink, 0.35)
    C.circle(ctx, cx, cy, r, C.mixc(steel, s.ink, 0.2))
    rot = t * (2.2 if kind == 'w' else 3.0) + seed
    for at, there in ((seed, 1 - run), (rot, run)):                   # the drum's holes: standing, and turning (never
        for i in range(14 if there > 0.01 else 0):                    # t * run: the drum would spin back as it stops)
            a = at + i * C.TAU / 14
            C.circle(ctx, cx + math.cos(a) * r * 0.82, cy + math.sin(a) * r * 0.82, r * 0.035, C.alpha(s.ink, 0.35 * there))
    C.group(ctx, lambda: _washing(ctx, cx, cy, r, s, t, rot, seed, kind), run)


def _washing(ctx, cx, cy, r, s, t, rot, seed, kind):
    """the washing turning in a machine's drum, in its water and suds or in the dryer's warm light"""
    r_ = C.rnd(seed * 13 + 1)
    pal = (s.primary, s.accent, s.secondary, s.soft, s.paper)
    if kind == 'd':
        glow(ctx, cx, cy, r * 0.9, C.mixc(s.accent, s.paper, 0.4), 0.3)
    for j in range(7):                                                # the washing, tumbling over the bottom
        a = rot * (0.8 + 0.1 * (j % 3)) + j * 0.9
        rr = r * (0.35 + 0.35 * r_.random())
        px, py = cx + math.cos(a) * rr * 0.6, cy + abs(math.sin(a)) * rr * 0.55 + r * 0.05
        with C.at(ctx, px, py, rot=a):
            look.block(ctx, lambda: C.rrect(ctx, -r * 0.22, -r * 0.12, r * 0.44, r * 0.24, r * 0.1), C.mixc(pal[(j + seed) % 5], s.ink, 0.1), shadow=False)
    if kind == 'w':                                                   # the water and its foam
        lvl = cy + r * 0.25 + r * 0.04 * math.sin(t * 3 + seed)
        with C.clip(ctx, lambda: ctx.arc(cx, cy, r, 0, C.TAU)):
            C.rect(ctx, cx - r, lvl, r * 2, r, C.alpha(C.mixc(tone('sky'), s.primary, 0.4), 0.45))
            for k in range(9):
                bx = cx - r + (k * r * 0.25 + t * r * 0.2 * (1 if k % 2 else -1)) % (r * 2.2)
                C.circle(ctx, bx, lvl - r * 0.02, r * (0.06 + 0.03 * (k % 3)), C.alpha(s.paper, 0.7))


def _washer(ctx, x, fl, w, ph, s, t, run, i, S):
    """a front-loading washer on its plinth: a control strip with a dial and a lamp, the round door with the drum
    behind its glass"""
    h = ph * 0.5
    y1 = fl - ph * 0.06
    y0 = y1 - h
    C.rect(ctx, x - w * 0.48, y1, w * 0.96, ph * 0.06, C.mixc(s.ink, s.muted, 0.35))                 # the plinth
    body = C.mixc(s.paper, s.muted, 0.08)
    shake = ph * 0.002 * math.sin(t * 31 + i) * run
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2 + shake, y0, w, h, w * 0.05), body, shadow=False)
    C.rect(ctx, x - w / 2 + shake, y0, w, h * 0.16, C.mixc(body, s.muted, 0.3), w * 0.05)
    C.circle(ctx, x - w * 0.28 + shake, y0 + h * 0.08, h * 0.04, C.mixc(s.ink, s.muted, 0.4))
    C.rect(ctx, x + w * 0.05 + shake, y0 + h * 0.05, w * 0.28, h * 0.06, C.mixc(s.ink, s.muted, 0.3), h * 0.01)   # its blank display
    lamp = C.mixc(C.mixc(s.ink, s.muted, 0.3), tone('ok'), run)
    C.circle(ctx, x + w * 0.4 + shake, y0 + h * 0.08, h * 0.018, lamp)
    cx, cy, r = x + shake, y0 + h * 0.58, w * 0.36
    C.circle(ctx, cx, cy, r * 1.16, C.mixc(tone('metal'), s.paper, 0.3))
    _drum(ctx, cx, cy, r * 0.94, s, t, run, i, 'w', S)
    C.circle(ctx, cx, cy, r, C.alpha(C.mixc(tone('sky'), s.paper, 0.4), 0.18))                       # the glass
    ctx.new_path(); ctx.arc(cx, cy, r * 0.82, math.pi * 1.05, math.pi * 1.45)
    C.stroke(ctx, C.alpha(s.paper, 0.5), max(2.0, r * 0.06))
    C.rect(ctx, cx + r * 1.08, cy - r * 0.25, r * 0.14, r * 0.5, C.mixc(tone('metal'), s.ink, 0.2), r * 0.05)    # the handle


def _dryer(ctx, x, y, w, ph, s, t, run, i, S):
    """a dryer built into the wall, standing on y: a big round door with warm light inside when it runs, a coin
    slot and a lamp over it"""
    h = ph * 0.54
    y0 = y - h
    body = C.mixc(C.mixc(s.paper, s.muted, 0.15), s.secondary, 0.08)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y0, w, h, w * 0.03), body, shadow=False)
    C.rect(ctx, x - w / 2, y0, w, h * 0.17, C.mixc(body, s.ink, 0.12), w * 0.03)
    C.rect(ctx, x - w * 0.06, y0 + h * 0.05, w * 0.12, h * 0.06, C.mixc(s.ink, s.muted, 0.3), h * 0.01)        # the coin slot
    lamp = C.mixc(C.mixc(s.ink, s.muted, 0.3), C.mixc(s.accent, s.paper, 0.2), run)
    C.circle(ctx, x + w * 0.32, y0 + h * 0.085, h * 0.02, lamp)
    cx, cy, r = x, y0 + h * 0.58, w * 0.36
    C.circle(ctx, cx, cy, r * 1.14, C.mixc(tone('metal'), s.ink, 0.15))
    _drum(ctx, cx, cy, r * 0.96, s, t, run, i + 20, 'd', S)
    C.circle(ctx, cx, cy, r, C.alpha(C.mixc(s.paper, s.accent, 0.2), 0.12))
    ctx.new_path(); ctx.arc(cx, cy, r * 0.84, math.pi * 1.05, math.pi * 1.45)
    C.stroke(ctx, C.alpha(s.paper, 0.45), max(2.0, r * 0.06))


def _changer(ctx, A, s, t, S):
    """a change machine on the wall behind the folding table: a blank lit panel, a coin tray, buttons"""
    ph, fl = A['_']['pw'], A['floor']
    G = A['_']
    x = G['tx'] + ph * 0.2 if G['land'] else C.W * 0.38
    w, h = ph * 0.3, ph * 0.5
    y0 = fl - ph * (1.25 if G['land'] else 1.62)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y0, w, h, w * 0.05), C.mixc(s.primary, s.ink, 0.1), shadow=True)
    C.rect(ctx, x - w * 0.38, y0 + h * 0.1, w * 0.76, h * 0.3, C.mixc(tone('screen'), s.paper, 0.4), w * 0.03)
    for j in range(3):
        C.circle(ctx, x - w * 0.2 + j * w * 0.2, y0 + h * 0.55, w * 0.05, C.mixc(s.paper, s.accent, 0.3 * (j == 1)))
    C.rect(ctx, x - w * 0.2, y0 + h * 0.74, w * 0.4, h * 0.12, C.mixc(s.ink, s.muted, 0.3), w * 0.03)
    board = (x - ph * 0.56, y0 + h * 0.05, ph * 0.34, ph * 0.3)                        # a board of blank notices
    look.block(ctx, lambda: ctx.rectangle(*board), C.mixc(tone('wood'), s.accent, 0.3), shadow=False)
    r = C.rnd(9)
    for k in range(5):
        nx, ny = board[0] + board[2] * (0.08 + 0.18 * k), board[1] + board[3] * (0.12 + 0.3 * (k % 2))
        with C.at(ctx, nx + ph * 0.03, ny + ph * 0.05, rot=(r.random() - 0.5) * 0.2):
            C.rect(ctx, -ph * 0.03, -ph * 0.045, ph * 0.06, ph * 0.09, C.mixc(s.paper, (s.soft, s.accent, s.paper)[k % 3], 0.2))
            C.circle(ctx, 0, -ph * 0.04, ph * 0.006, tone('alarm'))


def _fan(ctx, A, s, t, S):
    """a ceiling fan turning slowly under the windows' strip, seen from a little below"""
    ph = A['_']['pw']
    x, y = (C.W * 0.4, C.H * 0.035 + ph * 0.27) if landscape() else (C.W * 0.62, C.H * 0.09 + ph * 0.33)
    rod = ph * 0.12
    C.line(ctx, [(x, y - ph * 0.04), (x, y + rod)], C.mixc(s.ink, s.muted, 0.3), max(2.0, ph * 0.012))
    hub = y + rod
    for i in range(4):                                                # blades on a flat circle, foreshortened
        a = t * 1.3 + i * C.TAU / 4
        bx, by = x + math.cos(a) * ph * 0.34, hub + math.sin(a) * ph * 0.05
        mx, my = x + math.cos(a) * ph * 0.08, hub + math.sin(a) * ph * 0.012
        w0 = ph * 0.012
        ctx.new_path()
        ctx.move_to(mx - math.sin(a) * w0, my)
        ctx.line_to(bx - math.sin(a) * w0 * 3, by - ph * 0.008)
        ctx.line_to(bx + math.sin(a) * w0 * 3, by + ph * 0.008)
        ctx.line_to(mx + math.sin(a) * w0, my)
        ctx.close_path()
        C.fill(ctx, C.mixc(tone('wood'), s.ink, 0.15 + 0.15 * (math.sin(a) > 0)))
    look.block(ctx, lambda: (ctx.new_path(), C.oval(ctx, x, hub, ph * 0.05, ph * 0.03)), C.mixc(s.ink, s.muted, 0.35), shadow=False)
    C.circle(ctx, x, hub + ph * 0.035, ph * 0.025, C.mixc(s.paper, tone('glow'), 0.3))


def _cart(ctx, A, s, t, S):
    """a laundry cart on castors: a wire basket on a frame with a rail over it, a shirt hanging from the rail"""
    ph, fl = A['_']['pw'], A['floor']
    G = A['_']
    x, y = G['cart'], fl + ph * 0.1
    w = ph * 0.34
    metal = C.mixc(tone('metal'), s.ink, 0.15)
    C.soft_shadow(ctx, x, y, w * 0.55, ph * 0.02, 0.18)
    for q in (-1, 1):
        C.line(ctx, [(x + q * w * 0.45, y - ph * 0.03), (x + q * w * 0.45, y - ph * 0.62)], metal, max(2.0, ph * 0.012))
        C.circle(ctx, x + q * w * 0.45, y - ph * 0.015, ph * 0.018, C.mixc(s.ink, s.muted, 0.3))
    C.line(ctx, [(x - w * 0.45, y - ph * 0.62), (x + w * 0.45, y - ph * 0.62)], metal, max(2.0, ph * 0.012))
    if True:                                                        # a shirt on a hanger, swaying a hair under the fan
        sw = 0.04 * math.sin(t * 1.1)
        with C.at(ctx, x - w * 0.15, y - ph * 0.62, rot=sw):
            C.line(ctx, [(0, 0), (0, ph * 0.03)], metal, 1.5)
            C.poly(ctx, [(-ph * 0.07, ph * 0.04), (ph * 0.07, ph * 0.04), (ph * 0.06, ph * 0.22), (-ph * 0.06, ph * 0.22)])
            C.fill(ctx, C.mixc(s.soft, s.paper, 0.2))
            C.line(ctx, [(-ph * 0.07, ph * 0.04), (0, ph * 0.03), (ph * 0.07, ph * 0.04)], metal, 1.5)
    bx0, by0 = x - w / 2, y - ph * 0.36
    look.block(ctx, lambda: C.rrect(ctx, bx0, by0, w, ph * 0.26, ph * 0.02), C.mixc(tone('metal'), s.paper, 0.3), shadow=False)
    for k in range(1, 8):
        C.line(ctx, [(bx0 + w * k / 8, by0), (bx0 + w * k / 8, by0 + ph * 0.26)], C.alpha(s.ink, 0.15), 1.5)
    for k in range(1, 4):
        C.line(ctx, [(bx0, by0 + ph * 0.26 * k / 4), (bx0 + w, by0 + ph * 0.26 * k / 4)], C.alpha(s.ink, 0.15), 1.5)


def _seats(ctx, A, s, t, S):
    """a row of three joined plastic seats on a steel beam, facing the camera, the basket on the end one"""
    ph = A['person_h']
    G = A['_']
    yf = G['yf']
    xs = G['seats']
    top = yf - ph * SEAT_H
    sw = ph * 0.29
    col = C.mixc(s.accent, s.paper, 0.15)
    metal = C.mixc(tone('metal'), s.ink, 0.2)
    for q in (xs[0] - sw * 0.3, xs[-1] + sw * 0.3):
        C.rect(ctx, q - ph * 0.012, top + ph * 0.04, ph * 0.024, yf - top - ph * 0.04, metal)
        C.rect(ctx, q - ph * 0.05, yf - ph * 0.012, ph * 0.1, ph * 0.012, metal)
    C.rect(ctx, xs[0] - sw * 0.5, top + ph * 0.035, xs[-1] - xs[0] + sw, ph * 0.025, metal)
    C.soft_shadow(ctx, (xs[0] + xs[-1]) / 2, yf, (xs[-1] - xs[0]) * 0.7, ph * 0.02, 0.18)
    for x in xs:
        look.block(ctx, lambda x=x: C.rrect(ctx, x - sw * 0.46, top - ph * 0.33, sw * 0.92, ph * 0.3, ph * 0.06), C.mixc(col, s.ink, 0.08), shadow=False)
        look.block(ctx, lambda x=x: C.rrect(ctx, x - sw * 0.48, top - ph * 0.015, sw * 0.96, ph * 0.05, ph * 0.02), col, shadow=False)
    k = S['basket']                                                   # the laundry basket: on the end seat, unless
    seat, floor_ = (xs[-1], top - ph * 0.015), (xs[-1] + sw * 0.9, yf)  # someone sits there; empty on the floor by the
    if not S['end']:                                                    # seats while it all washes
        arrive(ctx, k, *seat, lambda: _basket(ctx, *seat, ph * 0.22, ph, s, 1.0), drop=ph * 0.05, small=0.85)
        arrive(ctx, (1 - k) * (1 - come(S['pile'], 0.5, 0.3)), *floor_, lambda: _basket(ctx, *floor_, ph * 0.22, ph, s, 0.0), small=0.85)
    else:
        arrive(ctx, max(k, 1 - come(S['pile'], 0.5, 0.3)), *floor_, lambda: _basket(ctx, *floor_, ph * 0.22, ph, s, k), small=0.85)


def _basket(ctx, x, y, w, ph, s, full):
    """a plastic laundry basket standing on y, with handles, the washing heaped over its rim when full"""
    h = w * 0.55
    if full > 0.01:
        pal = (s.primary, s.secondary, s.soft, s.paper)
        for j in range(5):                                            # (it sinks behind the rim as it empties)
            C.circle(ctx, x - w * 0.34 + j * w * 0.17, y - h - w * 0.03 * (1 + (j % 2)) + w * 0.2 * (1 - full), w * 0.13, C.mixc(pal[j % 4], s.ink, 0.06))
    look.block(ctx, lambda: (ctx.new_path(), C.poly(ctx, [(x - w / 2, y - h), (x + w / 2, y - h), (x + w * 0.44, y), (x - w * 0.44, y)])),
               C.mixc(s.secondary, s.paper, 0.35), shadow=False)
    for k in range(1, 6):
        C.line(ctx, [(x - w * 0.5 + w * k / 6, y - h * 0.8), (x - w * 0.47 + w * k / 6 * 0.94, y - h * 0.15)], C.alpha(s.ink, 0.12), max(2.0, w * 0.03))
    C.rect(ctx, x - w * 0.5, y - h, w, h * 0.12, C.mixc(s.secondary, s.ink, 0.1), w * 0.02)


def front(ctx, t, dial=0.0, **o):
    """the folding table over the legs of whoever folds behind it, and the folded pile on it"""
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    S = _day(d, o)
    ph = A['person_h']
    tx, top = A['table']
    w = ph * (0.8 if G['land'] else 0.6)
    yb = G['ty']
    metal = C.mixc(tone('metal'), s.ink, 0.25)
    for q in (-1, 1):
        C.rect(ctx, tx + q * w * 0.42 - ph * 0.012, top, ph * 0.024, yb - top, metal)
    C.soft_shadow(ctx, tx, yb, w * 0.55, ph * 0.02, 0.18)
    look.block(ctx, lambda: C.rrect(ctx, tx - w / 2, top, w, ph * 0.045, ph * 0.01), C.mixc(s.paper, s.muted, 0.15), shadow=False)
    C.rect(ctx, tx - w / 2, top + ph * 0.035, w, ph * 0.01, C.alpha(s.ink, 0.15))
    pal = (s.primary, s.soft, s.secondary, s.paper, s.accent, s.muted)
    for j, q in pieces(6, S['pile'], 0.2):                              # the folded pile, one by one
        y = top - ph * 0.032 * (j + 1) - ph * 0.06 * (1 - q)
        dx = ph * 0.01 * math.sin(j * 2.3)
        C.group(ctx, lambda y=y, dx=dx, j=j: look.block(ctx, lambda: C.rrect(ctx, tx - ph * 0.22 + dx, y, ph * 0.18, ph * 0.032, ph * 0.008), C.mixc(pal[j % 6], s.paper, 0.15), shadow=False), q)
    arrive(ctx, come(d, 0.945), tx + ph * 0.18, top, lambda: _basket(ctx, tx + ph * 0.18, top, ph * 0.22, ph, s, 1.0), drop=ph * 0.05, small=0.85)
