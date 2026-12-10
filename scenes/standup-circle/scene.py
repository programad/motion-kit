"""Standup circle: a corner of the office with a task board on the wall and five standing spots on an arc.

The film puts one person on each spot (`spot1` .. `spot5`, feet points; the middle ones stand further back, so
multiply their size by `depth[i]`). dial 0: notes spread over the board, the clock inside the time box. dial 1:
the notes have slid into the last column and turned red, the clock is well past. Anchors: spot1..spot5, depth,
board (box), clock, person_h.
"""
import math
from motionkit import core as C, look
from motionkit.scenes import tone, fit, landscape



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
    """[(start column, start row, end row, colour name, go 0..1)] of every note: with the dial they slide to the last column"""
    r = C.rnd(17)
    rows, out, end = [0, 0, 0, 0], [], 0
    for i in range(12):
        c0 = r.choice((0, 0, 1, 1, 2))
        go = C.smooth(C.clamp(dial * 1.6 - r.uniform(0, 0.6)))
        out.append((c0, rows[c0], end, ('accent', 'soft', 'secondary', 'paper')[i % 4], go))
        rows[c0] += 1
        end += 1
    return out


def back(ctx, t, dial=0.0, **o):
    """the wall, the window with blinds, the board and its notes, the clock, the floor, a hanging lamp"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    fy = A['floor_y']
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, tone('wall'))            # the whole screen, under the floor: no hairline between them
        C.rect(ctx, -300, fy, W + 600, H - fy + 300, tone('floor'))
        C.rect(ctx, -300, fy - 16, W + 600, 16, C.shade(tone('wall'), -0.2))
        for k in range(-3, 14):                               # floor boards running toward the wall
            x0 = W * k / 10
            C.line(ctx, [(W / 2 + (x0 - W / 2) * 0.55, fy), (W / 2 + (x0 - W / 2) * 1.6, H + 50)], C.alpha(s.ink, 0.12), 3)
    # window with blinds that breathe in a draught
    wx, wy, ww, wh = (W * 0.04, H * 0.1, W * 0.17, H * 0.40) if landscape() else (W * 0.62, H * 0.37, W * 0.30, H * 0.14)
    if not landscape():
        wx, wy, ww, wh = (W * 0.08, H * 0.37, W * 0.36, H * 0.14)
    look.block(ctx, lambda: ctx.rectangle(wx, wy, ww, wh), tone('sky'))
    for k in range(9):
        yy = wy + 8 + k * (wh - 16) / 9
        sway = 3 * C.wob(t, 0.2, k * 0.4)
        C.rect(ctx, wx + 6 + sway, yy, ww - 12, (wh - 16) / 9 * 0.55, C.alpha(s.paper, 0.75), 3)
    # the board
    bx, by, bw, bh = A['board']
    look.block(ctx, lambda: C.rrect(ctx, bx, by, bw, bh, look.S().radius), 'paper')      # part of the place: framings may crop it
    cw = bw / 4
    for c in range(4):
        hdr = ('muted', 'soft', 'secondary', 'primary')[c]
        C.rect(ctx, bx + c * cw + 10, by + 10, cw - 20, bh * 0.08, C.alpha(s.col(hdr), 0.8), 6)
        if c:
            C.rect(ctx, bx + c * cw - 1.5, by + bh * 0.14, 3, bh * 0.8, C.alpha(s.ink, 0.15))
    nw = min(cw * 0.36, bh * 0.12)

    def slot(c, row):
        return bx + c * cw + cw * (0.28 + 0.44 * (row % 2)), by + bh * 0.2 + (row // 2) * (nw * 1.12) + nw / 2
    for c0, r0, r1, col, go in _notes(dial):
        (ax, ay), (ex, ey) = slot(c0, r0), slot(3, r1)
        cx, cy = C.mix(ax, ex, go), C.mix(ay, ey, go) - math.sin(math.pi * go) * nw * 0.6
        colr = C.mixc(s.col(col), tone('alarm'), C.clamp(go * 3 - 2))
        with C.at(ctx, cx, cy, rot=0.08 * math.sin(r0 * 2.3 + c0) + 0.02 * C.wob(t, 0.3, r0 + c0)):
            look.block(ctx, lambda: ctx.rectangle(-nw / 2, -nw / 2, nw, nw), colr, shadow=False, lw=2.5)
            C.rect(ctx, -nw * 0.3, -nw * 0.15, nw * 0.6, nw * 0.08, C.alpha(s.ink, 0.4), 2)
            C.rect(ctx, -nw * 0.3, nw * 0.05, nw * 0.4, nw * 0.08, C.alpha(s.ink, 0.4), 2)
    # the clock: the 15-minute box in a band round the dial; the hand runs past it with the dial
    cx, cy = A['clock']
    cr = min(W, H) * 0.055
    look.block(ctx, lambda: ctx.arc(cx, cy, cr, 0, C.TAU), 'paper')
    ctx.new_path(); ctx.arc(cx, cy, cr * 0.8, -math.pi / 2, -math.pi / 2 + C.TAU / 4)
    C.stroke(ctx, C.alpha(s.secondary, 0.6), cr * 0.18, cap_round=False)
    ang = -math.pi / 2 + C.TAU * (0.05 + 0.45 * dial) + t * 0.01
    C.line(ctx, [(cx, cy), (cx + cr * 0.75 * math.cos(ang), cy + cr * 0.75 * math.sin(ang))], s.ink, 6)
    C.circle(ctx, cx, cy, 5, s.ink)
    # a tall plant in the corner
    px_, py_ = (W * 0.95, fy + H * 0.06) if landscape() else (W * 0.93, fy + H * 0.04)
    with C.at(ctx, px_, py_, rot=0.03 * C.wob(t, 0.18)):
        for a in (-0.9, -0.4, 0.0, 0.4, 0.9):
            look.block(ctx, lambda a=a: C.oval(ctx, 90 * math.sin(a), -170 - 70 * math.cos(a), 26, 80), tone('plant'), shadow=False)
        look.block(ctx, lambda: C.poly(ctx, [(-50, -90), (50, -90), (40, 0), (-40, 0)]), 'primary')


def front(ctx, t, dial=0.0, **o):
    """a pendant lamp that hangs into the top of the picture and turns slowly"""
    W, H = C.W, C.H
    s = look.S()
    lx = W * 0.5
    ln = H * (0.05 if landscape() else 0.04)
    sw = 0.02 * C.wob(t, 0.12)
    with C.bleed():
        with C.at(ctx, lx, -10, rot=sw):
            C.line(ctx, [(0, 0), (0, ln)], s.ink, 4)
            look.block(ctx, lambda: C.poly(ctx, [(-60, ln + 50), (60, ln + 50), (26, ln), (-26, ln)]), 'ink')
