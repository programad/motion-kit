"""Train station: a platform seen from behind the people waiting, a commuter train, a canopy with a departure board.

The film stands its cast on `wait` and `wait_2`, sits someone on `seat`, writes on `board` and `sign`, and walks
people to `door`. dial 0: an empty platform on a clear morning. dial 1: the evening rush, a full platform, every row
of the board late, the lamps on. Anchors: wait, wait_2, seat, door, board (box), clock, sign (box), track (y of the
rail), floor, person_h. Options: train (0 not here yet, 1 stopped, 2 gone; default 1), crowd=False, rows=False,
hours (the clock at dial 0, default 8.1).
"""
import math
from motionkit import core as C, look, vehicles, buildings, props
from motionkit.scenes import tone, fit, landscape, glow

STANDINS = {'wait': 'stand', 'wait_2': 'stand'}
SHEET = {'board': {'train': 0.0}}                          # the sheet shows the empty track once


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.3 if land else 0.2)
    fl = H * (0.86 if land else 0.72)                      # where the film's people stand
    edge = fl - ph * 0.32                                  # the platform's far edge
    c = ph * 5.0                                           # one carriage's length
    rail = edge + c * 0.07                                 # the doors' sills meet the platform
    roof = rail - c * 0.32
    can = roof - ph * (0.42 if land else 0.6)              # the canopy's underside
    bw = min(W * 0.3, ph * 1.9)
    bx = W * (0.63 if land else 0.56)
    board = (bx - bw / 2, can + ph * 0.1, bw, bw * 0.4)
    door_x = W * 0.5 + c * 0.2775                          # the middle carriage's right-hand door when the train has stopped
    sw = ph * 1.5
    A = {'floor': fl, 'person_h': ph, 'track': rail, 'wait': (W * (0.3 if land else 0.3), fl), 'wait_2': (W * (0.47 if land else 0.6), fl + ph * 0.04),
         'door': (door_x, edge + ph * 0.06), 'board': board, 'clock': (bx - bw / 2 - ph * 0.3, can + ph * 0.26),
         'seat': (W * (0.12 if land else 0.14), edge + ph * 0.16 - ph * 0.26), 'sign': (W * (0.24 if land else 0.5) - sw / 2, roof - ph * 0.3, sw, ph * 0.2)}
    A['_'] = {'edge': edge, 'c': c, 'roof': roof, 'can': can, 'bench': (W * (0.12 if land else 0.14), edge + ph * 0.16)}
    return A


def framings():
    """camera keys: wide (the platform), medium (the door and the people waiting), close (one person), board"""
    A = layout()
    ph = A['person_h']
    wx, wy = A['wait']
    bx, by, bw, bh = A['board']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.4, (wx + A['door'][0]) / 2, wy - ph * 0.75),
            'close': fit(2.1, wx, wy - ph * 0.72),
            'board': fit(min(2.6, C.W / (bw * 1.5)), bx + bw / 2 - bw * 0.12, by + bh / 2)}


def _late(d, i):
    """is row i of the board late at dial d? (0 or 1, switching fast at its own moment)"""
    return C.clamp((d - (0.15 + 0.2 * i)) * 40)


def _here(d, i, n):
    """is waiter i of n on the platform at dial d? (0 or 1, each arriving at its own moment)"""
    return C.clamp((d - (0.05 + 0.9 * (i + 0.5) / n)) * 40 + 0.5)


def _waiter(ctx, x, y, h, col, sway):
    """a plain person waiting, seen from behind: no face, so the film's cast stays the only one with a story"""
    s = look.S()
    hr = h * 0.105
    ctx.save(); ctx.translate(x, y); ctx.rotate(sway); ctx.translate(-x, -y)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.1, y - h * 0.46, h * 0.085, h * 0.46, h * 0.03), C.mixc(col, s.ink, 0.35), shadow=False, outline=False)
    look.block(ctx, lambda: C.rrect(ctx, x + h * 0.015, y - h * 0.46, h * 0.085, h * 0.46, h * 0.03), C.mixc(col, s.ink, 0.35), shadow=False, outline=False)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.14, y - h * 0.8, h * 0.28, h * 0.42, h * 0.09), col, shadow=False, outline=False)
    look.block(ctx, lambda: ctx.arc(x, y - h + hr, hr, 0, C.TAU), C.mixc(col, s.ink, 0.25), shadow=False, outline=False)
    ctx.restore()


def train_x(k):
    """where the train's middle is for the `train` option k: 0 still out of the picture on the left, 1 stopped, 2 gone to the right"""
    A = layout()
    span = A['_']['c'] * 1.5 + C.W * 0.6 + 80
    k = C.clamp(k, 0.0, 2.0)
    if k <= 1.0:
        return C.W * 0.5 - span * (1 - C.out_cubic(k))
    return C.W * 0.5 + span * C.in_cubic(k - 1.0)


def back(ctx, t, dial=0.0, **o):
    """the sky and the far city, the far wall, the track, the train and the platform with everyone waiting on it"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.45) / 0.45))                  # evening comes on
    ph, fl, rail, edge, c = A['person_h'], A['floor'], A['track'], G['edge'], G['c']
    with C.bleed():
        top = C.mixc(C.mixc(tone('sky'), s.primary, 0.25), C.mixc(tone('night'), s.ink, 0.4), n)
        bot = C.mixc(C.mixc(tone('sky'), s.paper, 0.4), C.mixc(C.mixc(s.accent, tone('alarm'), 0.3), tone('night'), 0.45), n)
        ctx.set_source(C.lgrad(0, 0, 0, rail, [(0, top), (1, bot)]))
        ctx.rectangle(-300, -300, W + 600, H + 600); ctx.fill()
        for i in range(3):                                    # clouds drift by day
            cx = (W * (0.2 + 0.37 * i) + t * ph * (0.09 + 0.03 * i)) % (W * 1.3) - W * 0.15
            cy = G['can'] + ph * (0.5 + 0.22 * (i % 2))
            for q, r in ((-1.0, 0.6), (0.0, 1.0), (1.1, 0.7)):
                C.circle(ctx, cx + q * ph * 0.2, cy - r * ph * 0.05, ph * 0.17 * r, C.alpha(s.paper, 0.85 * (1 - n)))
    wall_top = G['roof'] - ph * 0.45
    buildings.skyline(ctx, -60, W + 60, wall_top + 4, ph * 1.3, seed=5, col=C.mixc(top, s.ink, 0.25 + 0.2 * n), lit=n, frac=0.4, t=t)
    wall = C.mixc(C.mixc(tone('wall'), s.muted, 0.3), tone('night'), 0.45 * n)
    with C.bleed():
        C.rect(ctx, -80, wall_top, W + 160, rail - wall_top + 10, wall)
        C.rect(ctx, -80, wall_top, W + 160, ph * 0.05, C.mixc(wall, s.ink, 0.25))
    x = -ph * 0.3
    i = 0
    while x < W + ph:                                         # the far wall's panels: every third one a blank poster
        if i % 3 == 1:
            C.rect(ctx, x, wall_top + ph * 0.42, ph * 0.5, ph * 0.72, C.mixc(wall, s.paper, 0.55), ph * 0.02)
            C.rect(ctx, x + ph * 0.06, wall_top + ph * 0.5, ph * 0.38, ph * 0.3, C.mixc(wall, (s.primary, s.accent, s.secondary)[(i // 3) % 3], 0.5), ph * 0.015)
        else:
            C.rect(ctx, x + ph * 0.24, wall_top + ph * 0.05, ph * 0.02, rail - wall_top, C.mixc(wall, s.ink, 0.12))
        x += ph * 0.72
        i += 1
    sx, sy, sw, sh = A['sign']
    look.block(ctx, lambda: C.rrect(ctx, sx, sy, sw, sh, sh * 0.2), C.mixc(s.paper, tone('night'), 0.25 * n), shadow=False)
    vehicles.track(ctx, rail)
    k = o.get('train', 1.0)
    tx = train_x(k)
    if abs(tx - W / 2) < c * 1.5 + W * 0.6 + 60:
        vehicles.train(ctx, tx, rail, c * 3, cars=3, col='paper', stripe='primary', roll=tx, facing=1, lights=max(n, 0.25),
                       riders=True, shadow=False)
    # the platform: its edge, the safety line, then the floor up to the camera
    floor = C.mixc(C.mixc(tone('floor'), s.paper, 0.35), tone('night'), 0.35 * n)
    with C.bleed():
        C.rect(ctx, -80, edge, W + 160, H - edge + 80, floor)
        C.rect(ctx, -80, edge, W + 160, ph * 0.035, C.mixc(s.paper, floor, 0.25))
        C.rect(ctx, -80, edge + ph * 0.07, W + 160, ph * 0.05, C.mixc(s.accent, floor, 0.2 + 0.25 * n))
        ctx.set_source(C.lgrad(0, edge, 0, H, [(0, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.16))]))
        ctx.rectangle(-80, edge, W + 160, H - edge + 80); ctx.fill()
    # daylight falls in under the canopy and drifts as the clouds pass
    glow(ctx, W * (0.5 + 0.3 * math.sin(t * 0.45)), fl, ph * 2.4, C.mixc(s.paper, s.accent, 0.2), (0.3 + 0.08 * math.sin(t * 0.3)) * (1 - n))
    for px in (W * 0.04, W * 0.52, W * 0.97):                 # the canopy's posts stand at the back of the platform
        C.rect(ctx, px - ph * 0.045, G['can'], ph * 0.09, edge + ph * 0.13 - G['can'], C.mixc(tone('metal'), tone('night'), 0.3 * n), ph * 0.01)
        C.rect(ctx, px - ph * 0.07, edge + ph * 0.09, ph * 0.14, ph * 0.05, C.mixc(tone('metal'), s.ink, 0.3), ph * 0.01)
    bx, by = G['bench']
    buildings.bench(ctx, bx, by, ph * 0.9)
    props.bin(ctx, bx + ph * 0.75, by, ph * 0.36)
    if o.get('crowd', True):
        spots = (0.72, 0.9, 0.61, 0.82, 0.385, 0.2, 0.96, 0.55, 0.05, 0.68)
        tones_ = (s.muted, C.mixc(s.muted, s.primary, 0.35), C.mixc(s.muted, s.accent, 0.3), C.mixc(s.muted, s.secondary, 0.3))
        for i, u in enumerate(spots):
            a = _here(d, i, len(spots))
            if a <= 0.004:
                continue
            h = ph * (0.8 + 0.1 * ((i * 7) % 3) / 2)
            y = edge + ph * (0.17 + 0.05 * (i % 3))
            col = C.mixc(tones_[i % 4], tone('night'), 0.3 * n)
            C.group(ctx, lambda u=u, y=y, h=h, col=col, i=i: _waiter(ctx, W * u, y, h, col, 0.012 * math.sin(t * (0.7 + 0.13 * i) + i)), a)


def front(ctx, t, dial=0.0, **o):
    """the canopy overhead with its lamps, the hanging departure board and the clock"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = C.smooth(C.clamp((d - 0.45) / 0.45))
    ph, can = A['person_h'], G['can']
    metal = C.mixc(C.mixc(tone('metal'), s.ink, 0.35), tone('night'), 0.3 * n)
    with C.bleed():
        C.rect(ctx, -80, -80, W + 160, can + 80, metal)
        C.rect(ctx, -80, can - ph * 0.05, W + 160, ph * 0.05, C.mixc(metal, s.ink, 0.3))
        x = -ph * 0.2
        while x < W + ph:
            C.rect(ctx, x, -80, ph * 0.03, can + 80 - ph * 0.05, C.mixc(metal, s.ink, 0.14))
            x += ph * 0.62
    for i, u in enumerate((0.18, 0.5, 0.82)):                 # strip lamps under the canopy
        lx = W * u
        lit = C.mixc(s.paper, s.accent, 0.25)
        C.rect(ctx, lx - ph * 0.3, can, ph * 0.6, ph * 0.035, C.mixc(C.mixc(s.paper, metal, 0.4), lit, n), ph * 0.015)
        glow(ctx, lx, can + ph * 0.1, ph * 1.5, lit, (0.2 + 0.05 * math.sin(t * 0.45 + i * 2)) * n)
    bx, by, bw, bh = A['board']
    for u in (0.15, 0.85):
        C.rect(ctx, bx + bw * u - ph * 0.012, can, ph * 0.024, by - can + 2, C.mixc(metal, s.ink, 0.3))
    look.block(ctx, lambda: C.rrect(ctx, bx - bw * 0.03, by - bh * 0.07, bw * 1.06, bh * 1.14, bh * 0.08), C.mixc(s.ink, s.muted, 0.18), shadow=False)
    C.rect(ctx, bx, by, bw, bh, tone('screen'), bh * 0.04)
    if o.get('rows', True):
        rows = 4
        rh = bh / (rows + 0.6)
        for i in range(rows):
            late = _late(d, i)
            y = by + rh * (0.45 + i)
            blink = 0.65 + 0.35 * math.sin(t * 2.2 + i * 1.3)
            mark = C.mixc(tone('ok'), tone('alarm'), late)
            C.rect(ctx, bx + bw * 0.04, y, bw * 0.09, rh * 0.62, C.alpha(mark, 0.55 + 0.45 * (blink if late > 0.5 or i == 0 else 1.0)), rh * 0.12)
            C.rect(ctx, bx + bw * 0.17, y + rh * 0.12, bw * (0.3 + 0.07 * ((i * 3) % 4)), rh * 0.38, C.alpha(s.paper, 0.75), rh * 0.1)
            C.rect(ctx, bx + bw * 0.74, y + rh * 0.12, bw * 0.2, rh * 0.38, C.alpha(C.mixc(s.paper, tone('alarm'), late), 0.85), rh * 0.1)
    glow(ctx, bx + bw / 2, by + bh / 2, bw * 0.75, C.mixc(tone('ok'), tone('alarm'), d), 0.05 + 0.06 * n)
    cx, cy = A['clock']
    r = ph * 0.17
    C.rect(ctx, cx - ph * 0.012, can, ph * 0.024, cy - r - can + 2, C.mixc(metal, s.ink, 0.3))
    props.wall_clock(ctx, cx, cy, r, o.get('hours', 8.1) + d * 10.4, t)
