"""Standup circle: a corner of the office with a task board on the wall and five standing spots on an arc.

The film puts one person on each spot (`spot1` .. `spot5`, feet points; the middle ones stand further back, so
multiply their size by `depth[i]`). dial 0: notes spread over the board, the clock inside the time box. dial 1:
the notes have slid into the last column and turned red, the clock is well past. Anchors: spot1..spot5, depth,
board (box), clock, person_h.
"""
import math
from motionkit import core as C, look, props
from motionkit.scenes import tone, fit, landscape, come


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    if landscape():
        floor_y = H * 0.62
        xs = (0.16, 0.33, 0.5, 0.67, 0.84)
        ys = (0.93, 0.80, 0.76, 0.80, 0.93)
        board = (W * 0.27, H * 0.10, W * 0.46, H * 0.36)
        ph = H * 0.42
    else:
        floor_y = H * 0.55
        xs = (0.14, 0.32, 0.5, 0.68, 0.86)
        ys = (0.90, 0.74, 0.69, 0.74, 0.90)
        board = (W * 0.08, H * 0.09, W * 0.84, H * 0.25)
        ph = H * 0.24
    depth = tuple(C.mix(0.82, 1.0, (y - min(ys)) / (max(ys) - min(ys))) for y in ys)
    A = {f'spot{i + 1}': (W * x, H * y) for i, (x, y) in enumerate(zip(xs, ys))}
    A.update({'depth': depth, 'board': board, 'floor_y': floor_y, 'person_h': ph,
              'clock': (W * 0.88, H * 0.14) if landscape() else (W * 0.84, H * 0.40)})
    return A


STANDINS = {f'spot{i + 1}': ('stand', d) for i, d in enumerate(layout()['depth'])}


def framings():
    """camera keys: wide (circle and board), medium (two spots), close (one spot), insert (the board)"""
    A = layout()
    bx, by, bw, bh = A['board']
    x2, y2 = A['spot2']
    x3, y3 = A['spot3']
    ph = A['person_h']
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.45, (x2 + x3) / 2, y2 - ph * 0.55),
            'close': fit(2.0, x3, y3 - ph * 0.75),
            'insert': fit(max(1.2, min(C.W / bw, C.H / bh) * 0.9), bx + bw / 2, by + bh / 2)}


def _notes(dial):
    """[(start column, start row, end row, colour name, go 0..1)] of every note: with the dial they slide to the last
    column one after the other, and none rests on the way where a film holds the dial"""
    r = C.rnd(17)
    rows, out = [0, 0, 0, 0], []
    order = list(range(N))
    r.shuffle(order)
    for i in range(N):
        c0 = (0, 1, 0, 2, 1, 0, 2, 0, 1, 1, 2, 0)[i % 12]
        go = come(dial, 0.08 + 0.84 * order[i] / (N - 1), 0.12)
        out.append((c0, rows[c0], order[i], ('accent', 'soft', 'secondary', 'muted')[i % 4], go))
        rows[c0] += 1
    return out


N = 12


def _board(ctx, A, dial, t):
    """the task board: four columns with a coloured head each, and the notes, stuck on with a curl at the bottom"""
    s = look.S()
    bx, by, bw, bh = A['board']
    props.whiteboard(ctx, bx + bw / 2, by + bh / 2, bw, bh)       # part of the place: framings may crop it
    pad = bw * 0.022
    ix, iy, iw, ih = bx + pad, by + pad, bw - 2 * pad, bh - 2 * pad
    cw = iw / 4
    hh = min(ih * 0.085, cw * 0.16)
    for c in range(4):
        C.rect(ctx, ix + c * cw + cw * 0.05, iy, cw * 0.9, hh, C.mixc(s.col(('muted', 'soft', 'secondary', 'primary')[c]), s.paper, 0.15), hh * 0.3)
        C.rect(ctx, ix + c * cw + cw * 0.14, iy + hh * 0.38, cw * (0.34, 0.42, 0.3, 0.38)[c], hh * 0.24, C.alpha(s.paper, 0.85), hh * 0.12)
        if c:
            C.rect(ctx, ix + c * cw - 1.5, iy + hh * 1.3, 3, ih - hh * 1.5, C.alpha(s.ink, 0.12))
    y0 = iy + hh * 1.55
    nw = min(cw * 0.27, (iy + ih - y0) / 4.6)
    gap = (iy + ih - y0 - nw * 4) / 4

    def slot(c, row):                                            # three to a row, four rows: twelve fit in one column
        return ix + c * cw + cw * (0.2 + 0.3 * (row % 3)), y0 + (row // 3) * (nw + gap) + nw / 2
    for i, (c0, r0, r1, col, go) in sorted(enumerate(_notes(dial)), key=lambda q: 0.0 < q[1][4] < 1.0):    # the one on its way is on top
        (ax, ay), (ex, ey) = slot(c0, r0), slot(3, r1)
        air = math.sin(math.pi * go)
        cx, cy = C.mix(ax, ex, go), C.mix(ay, ey, go) - air * nw * 0.7
        colr = C.mixc(C.mixc(s.col(col), s.paper, 0.12), tone('alarm'), C.clamp(go * 3 - 2))
        with C.at(ctx, cx, cy, rot=0.07 * math.sin(i * 2.3 + 1) + 0.012 * C.wob(t, 0.3, i) + 0.12 * air, scale=1 + 0.12 * air):
            C.rect(ctx, -nw * 0.48 + nw * 0.03, -nw * 0.46 + nw * (0.05 + 0.12 * air), nw * 0.98, nw, C.alpha(s.ink, 0.14), nw * 0.04)
            look.block(ctx, lambda: C.poly(ctx, [(-nw / 2, -nw / 2), (nw / 2, -nw / 2), (nw / 2, nw * 0.36), (nw * 0.34, nw / 2), (-nw / 2, nw / 2)]), colr, shadow=False, lw=2.5)
            C.poly(ctx, [(nw / 2, nw * 0.36), (nw * 0.34, nw / 2), (nw * 0.36, nw * 0.35)]); C.fill(ctx, C.mixc(colr, s.ink, 0.22))
            for k, u in enumerate((0.62, 0.44)):
                C.rect(ctx, -nw * 0.34, -nw * 0.2 + k * nw * 0.22, nw * u, nw * 0.085, C.alpha(s.ink, 0.42), nw * 0.04)


def _timer(ctx, x, y, r, dial, t):
    """the clock on the wall: the meeting's quarter of an hour in a band, and the hand that runs well past it"""
    s = look.S()
    C.soft_shadow(ctx, x + r * 0.06, y + r * 0.95, r * 0.9, r * 0.2, 0.12)
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), C.mixc(s.ink, s.muted, 0.2), shadow=False)
    C.circle(ctx, x, y, r * 0.86, s.paper)
    over = C.smooth(C.clamp((dial - 0.44) / 0.2))
    now = 0.05 + 0.45 * C.clamp(dial)
    for a0, a1, c in ((0.0, 0.25, C.mixc(s.secondary, s.paper, 0.2)), (0.25, max(0.25, now), C.mixc(s.paper, tone('alarm'), 0.75 * over))):
        if a1 > a0:
            ctx.new_path(); ctx.arc(x, y, r * 0.71, -math.pi / 2 + C.TAU * a0, -math.pi / 2 + C.TAU * a1)
            C.stroke(ctx, c, r * 0.16, cap_round=False)
    for i in range(12):
        a = i * C.TAU / 12
        C.line(ctx, [(x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a)), (x + r * 0.58 * math.cos(a), y + r * 0.58 * math.sin(a))], C.alpha(s.ink, 0.45), r * (0.05 if i % 3 == 0 else 0.028))
    ang = -math.pi / 2 + C.TAU * now + t * 0.004
    C.line(ctx, [(x - r * 0.12 * math.cos(ang), y - r * 0.12 * math.sin(ang)), (x + r * 0.66 * math.cos(ang), y + r * 0.66 * math.sin(ang))], s.ink, r * 0.075)
    C.circle(ctx, x, y, r * 0.09, s.ink)


def back(ctx, t, dial=0.0, **o):
    """the wall with its window, the board and its notes, the clock, a low bookcase, a plant, and the rug they stand round"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    fy, ph = A['floor_y'], A['person_h']
    d = C.clamp(dial)
    land = landscape()
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, tone('wall'))            # the whole screen, under the floor: no hairline between them
        C.rect(ctx, -300, fy - ph * 0.3, W + 600, ph * 0.3, C.mixc(tone('wall'), s.ink, 0.045))
        C.rect(ctx, -300, fy - ph * 0.305, W + 600, ph * 0.012, C.mixc(tone('wall'), s.paper, 0.5))
        floor = tone('floor')
        C.rect(ctx, -300, fy, W + 600, H - fy + 300, floor)
        for k in range(-6, 17):                                 # floor boards running toward the wall
            x0 = W * k / 10
            C.line(ctx, [(W / 2 + (x0 - W / 2) * 0.55, fy), (W / 2 + (x0 - W / 2) * 1.6, H + 50)], C.alpha(s.ink, 0.08), 3)
        for q in range(1, 5):                                   # and where each board ends
            yy = fy + (H - fy) * (q / 4.5) ** 1.7
            for k in range(-6, 17):
                if (k + q) % 2:
                    f = (yy - fy) / (H + 50 - fy)
                    xa, xb = (W / 2 + (W * j / 10 - W / 2) * C.mix(0.55, 1.6, f) for j in (k, k + 1))
                    C.line(ctx, [(xa, yy), (xb, yy)], C.alpha(s.ink, 0.07), 3)
        C.rect(ctx, -300, fy - ph * 0.04, W + 600, ph * 0.04, C.mixc(s.paper, s.ink, 0.1))
    # the window, and the patch of its light on the floor, that comes and goes with the clouds
    wx, wy, ww, wh = (W * 0.125, H * 0.27, W * 0.13, H * 0.27) if land else (W * 0.26, H * 0.435, W * 0.3, H * 0.12)
    props.window(ctx, wx, wy, ww, wh, t=t, curtains=None, blind=0.22 + 0.02 * C.wob(t, 0.1))
    sun = 0.16 + 0.07 * math.sin(t * 0.45)
    with C.bleed():
        C.poly(ctx, [(wx + ww * 0.1, fy + ph * 0.05), (wx + ww * 1.0, fy + ph * 0.05), (wx + ww * 1.9, fy + ph * 0.5), (wx + ww * 0.6, fy + ph * 0.5)])
        C.fill(ctx, C.alpha(s.paper, sun))
    _board(ctx, A, d, t)
    cx, cy = A['clock']
    _timer(ctx, cx, cy, min(W, H) * 0.062, d, t)
    # a low bookcase under the clock with things on it, and the plant by the window
    if land:
        b = props.bookshelf(ctx, W * 0.88, fy, W * 0.15, ph * 0.42, rows=2, fill=0.8, seed=6)
        props.plant(ctx, W * 0.925, b['top'], ph * 0.24, 'succulent', pot='soft', t=t, seed=2, shadow=False)
        props.cup(ctx, W * 0.845, b['top'], ph * 0.075, 'primary', steam=0.8, t=t)
        props.plant(ctx, W * 0.035, fy + ph * 0.1, ph * 0.78, 'leafy', pot='primary', t=t)
    else:
        props.plant(ctx, W * 0.92, fy + ph * 0.06, ph * 0.62, 'leafy', pot='primary', t=t)
    # the rug the circle stands round
    ys = [A[f'spot{i + 1}'][1] for i in range(5)]
    rx, ry = W * (0.27 if land else 0.33), (max(ys) - min(ys)) * (0.42 if land else 0.3)
    ryc = C.mix(min(ys), max(ys), 0.62)
    rug = C.mixc(s.soft, floor, 0.25)
    ctx.new_path(); C.oval(ctx, W / 2, ryc + ph * 0.012, rx, ry); C.fill(ctx, C.alpha(s.ink, 0.1))
    look.block(ctx, lambda: C.oval(ctx, W / 2, ryc, rx, ry), rug, shadow=False)
    for k, a in ((0.88, 0.6), (0.6, 0.35)):
        ctx.new_path(); C.oval(ctx, W / 2, ryc, rx * k, ry * k); C.stroke(ctx, C.alpha(s.paper, a), ph * 0.012)


def front(ctx, t, dial=0.0, **o):
    """pendant lamps that hang into the top of the picture and sway a hair"""
    W, H = C.W, C.H
    r = C.W * 0.045 if landscape() else C.W * 0.09
    with C.bleed():
        for i, u in enumerate((0.34, 0.5, 0.66) if landscape() else (0.3, 0.7)):
            props.pendant(ctx, W * u, -20, 20 + H * 0.045, r, lit=0.35, col=('accent', 'primary', 'accent')[i], t=t)
