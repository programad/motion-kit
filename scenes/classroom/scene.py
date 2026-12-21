"""Classroom: a lesson seen from the back of the room: the chalkboard on the front wall, the teacher beside it, the
teacher's desk under tall windows, and rows of pupils' desks from behind, the nearest one at the bottom of the picture.

The film stands its teacher on `teacher` (feet), writes on `board` (box: the board's clean part), and seats its own
pupils on `pupil_1`, `pupil_2` (the nearest desk, seen from behind: `sit(name, build)` gives the point and height for
a seated person at `pupil_h`, the nearer row's size; the chair's back is drawn over them by front()). dial 0: a quarter
to eight, an empty room with the chairs up on the desks, a clean board. dial 1: three in the afternoon, every seat
taken, chalk diagrams over the rest of the board, books open, a paper plane on the floor, the low sun warm. Options:
chalk=False (no diagrams of the scene's own), hand (0..1: a pupil in the far row puts a hand up), crowd=False.
Anchors: teacher, board (box), pupil_1, pupil_2, pupil_h, desk (x, y of the teacher's desk top), window (box), clock,
floor, person_h.
"""
import math
from motionkit import core as C, look, amb, props, buildings as B
from motionkit.scenes import tone, deep_sky, fit, landscape, glow, come, pieces

STANDINS = {'teacher': 'stand', 'pupil_1': ('bust', 0.7), 'pupil_2': ('bust', 0.7)}
SHEET = {'medium': {'hand': 1.0}}
SEAT_H = 0.19                                           # a chair's seat above the floor, in person heights (at the row's size)
DESK_H = 0.36                                           # a pupil's desk top above the floor


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.4 if land else 0.215)
    fl = H * (0.66 if land else 0.5)                      # the foot of the front wall
    if land:
        board = (W * 0.17, fl - ph * 1.4, W * 0.46, ph * 0.84)
        win = (W * 0.73, fl - ph * 1.6, W * 0.24, ph * 1.08)
        teacher, desk = (W * 0.665, fl + ph * 0.05), (W * 0.83, fl + ph * 0.14)
        rows = ((0.82, fl + ph * 0.55, (W * 0.2, W * 0.5, W * 0.8)), (1.18, H + ph * 0.06, (W * 0.24, W * 0.76)))
        clock = ((board[0] + board[2] + win[0]) / 2, fl - ph * 1.22)
    else:
        board = (W * 0.05, fl - ph * 1.58, W * 0.6, ph * 0.86)
        win = (W * 0.72, fl - ph * 2.28, W * 0.23, ph * 1.12)
        teacher, desk = (W * 0.7, fl + ph * 0.05), (W * 0.3, fl + ph * 0.14)
        rows = ((1.05, fl + ph * 1.15, (W * 0.27, W * 0.76)), (1.5, H * 1.0, (W * 0.5,)))
        clock = (board[0] + board[2] * 0.5, fl - ph * 1.77)
    bx, by, bw, bh = board
    A = {'floor': fl, 'person_h': ph, 'teacher': teacher, 'board': (bx + bw * 0.04, by + bh * 0.08, bw * 0.55, bh * 0.8)}
    k, yf, xs = rows[1]
    gap = ph * k * 0.34                                   # two pupils share a desk
    A['pupil_1'] = (xs[0] - gap, yf - ph * k * SEAT_H)
    A['pupil_2'] = (xs[0] + gap, yf - ph * k * SEAT_H)
    A['pupil_h'] = ph * k
    A['desk'] = (desk[0], desk[1] - ph * 0.42)
    A['window'] = win
    A['clock'] = clock
    A['_'] = {'board': board, 'rows': rows, 'gap_k': 0.34, 'deskfoot': desk, 'door': W * 0.065 if land else None}
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a pupil seated at the nearest desk: figure.person(ctx, x, y, h, build, pose, yaw=-90) rests the
    hips on the chair, seen from behind (turn the yaw toward -60 or -120 to show a cheek)"""
    from motionkit import figure as F
    A = layout()
    x, top = A[name]
    h = A['pupil_h'] * F.height_of(build) / F.height_of('pop-sam')
    return x, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the room), medium (the teacher at the board), close (the teacher), board (the board's clean part)"""
    A = layout()
    ph, fl = A['person_h'], A['floor']
    tx, ty = A['teacher']
    bx, by, bw, bh = A['board']
    land = landscape()
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.45 if land else 1.4, (bx + bw * 0.6 + tx) / 2 if land else C.W / 2, fl - ph * (0.6 if land else 0.8)),
            'close': fit(2.2 if land else 2.0, tx, ty - ph * (0.78 if land else 0.95)),
            'board': fit(min(C.W / (bw * 1.25), C.H / (bh * 1.6)), bx + bw / 2, by + bh / 2)}


def _here(d, i, n, start=0.06, span=0.7):
    """is pupil i of n in the room at dial d? 0 or 1, each arriving at its own moment over a short stretch of the dial"""
    return come(d, start + span * (i + 0.5) / n, 0.09)


def _sun(d):
    """how warm and low the light is: the morning's cool light to the afternoon's gold"""
    return C.smooth(C.clamp((d - 0.3) / 0.7))


def back(ctx, t, dial=0.0, **o):
    """the front wall with the board, clock, door and windows, the teacher's desk, the far desks and who sits there"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    gold = _sun(d)
    ph, fl = A['person_h'], A['floor']
    wall = C.mixc(C.mixc(tone('wall'), s.accent, 0.08), C.mixc(s.accent, s.paper, 0.6), 0.15 * gold)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        C.rect(ctx, -300, fl - ph * 0.34, W + 600, ph * 0.34, C.mixc(wall, tone('wood'), 0.35))     # wood panelling below
        C.rect(ctx, -300, fl - ph * 0.355, W + 600, ph * 0.025, C.mixc(tone('wood'), s.paper, 0.25))
        floor = C.mixc(tone('wood'), s.paper, 0.32)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, floor)
        vx = W * 0.5
        for k in range(-16, 17):                            # floorboards running from the camera to the wall
            C.line(ctx, [(vx + k * ph * 0.22, fl), (vx + k * ph * 0.22 * (1 + (H - fl) / ph), H + 40)], C.alpha(s.ink, 0.07), 2)
        C.rect(ctx, -300, fl - ph * 0.03, W + 600, ph * 0.03, C.mixc(tone('wood'), s.ink, 0.3))
    _windows(ctx, A, s, t, d, gold)
    _door(ctx, A, s)
    _board(ctx, A, s, t, d, o)
    _bunting(ctx, A, s, t)
    props.wall_clock(ctx, *A['clock'], ph * 0.11, 7.75 + 7.25 * C.smooth(d), t)
    _teacher_desk(ctx, A, s, t, d)
    # the far rows: desks, then each pupil, then the chair's back toward us
    rows = G['rows']
    n_all = sum(len(r[2]) * 2 for r in rows) - 2
    j = 0
    for ri, (k, yf, xs) in enumerate(rows[:-1]):
        for di, x in enumerate(xs):
            j = _desk_row(ctx, A, s, t, d, k, yf, x, ri, di, j, n_all, o)
    k, yf, xs = rows[-1]                                    # the nearest row: the film's desk (its pupils sit after back())
    for di, x in enumerate(xs):
        if di == 0:
            _desk(ctx, x, yf, k, ph, s, t, d, 7)
        else:
            j = _desk_row(ctx, A, s, t, d, k, yf, x, len(rows) - 1, di, j, n_all, o)
    with C.bleed():                                         # the low sun's warmth over the room as the day goes
        C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(C.mixc(s.accent, s.paper, 0.2), 0.06 * gold))


def _windows(ctx, A, s, t, d, gold):
    """the tall windows: the sky of the hour, a tree outside that sways, the sill with a plant"""
    G = A['_']
    ph, fl = A['person_h'], A['floor']
    x, y, w, h = A['window']
    frame = C.mixc(s.paper, s.muted, 0.12)
    look.block(ctx, lambda: C.rrect(ctx, x - ph * 0.04, y - ph * 0.04, w + ph * 0.08, h + ph * 0.08, ph * 0.01), frame, shadow=False)
    glass = lambda: ctx.rectangle(x, y, w, h)
    with C.clip(ctx, glass):
        top = C.mixc(deep_sky(0.2), C.mixc(s.accent, s.primary, 0.35), gold * 0.6)
        bot = C.mixc(C.mixc(tone('sky'), s.paper, 0.45), C.mixc(s.accent, s.paper, 0.35), gold)
        ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, top), (1, bot)])); ctx.paint()
        sx = x + w * (0.15 + 0.6 * C.smooth(d))              # the sun crosses the sky
        C.circle(ctx, sx, y + h * (0.32 + 0.25 * gold), ph * 0.1, C.mixc(s.paper, s.accent, 0.2 + 0.6 * gold))
        glow(ctx, sx, y + h * (0.32 + 0.25 * gold), ph * 0.5, C.mixc(s.paper, s.accent, 0.5), 0.35)
        amb.clouds(ctx, t, n=2, seed=7, col=C.mixc(s.paper, top, 0.15), y=(y + h * 0.1, y + h * 0.35), size=(ph * 0.12, ph * 0.2))
        B.skyline(ctx, x - ph, x + w + ph, y + h + 2, h * 0.45, seed=3, col=C.mixc(top, C.mixc(s.primary, s.ink, 0.4), 0.3), lit=0.0, t=t)
        B.skyline(ctx, x - ph, x + w + ph, y + h + 2, h * 0.28, seed=8, col=C.mixc(top, C.mixc(s.primary, s.ink, 0.5), 0.5), lit=0.0, t=t)
        B.tree(ctx, x + w * 0.8, y + h + ph * 0.12, h * 0.62, 'round', t=t * 1.6, seed=4, shadow=False)
    for u in (1 / 3, 2 / 3):                                # glazing bars
        C.rect(ctx, x + w * u - ph * 0.012, y, ph * 0.024, h, frame)
    C.rect(ctx, x, y + h * 0.3, w, ph * 0.024, frame)
    C.rect(ctx, x - ph * 0.06, y + h + ph * 0.035, w + ph * 0.12, ph * 0.04, C.mixc(s.paper, s.muted, 0.25), ph * 0.01)
    props.plant(ctx, x + w * 0.16, y + h + ph * 0.035, ph * 0.26, 'cactus', t=t, shadow=False)


def _bunting(ctx, A, s, t):
    """a string of paper flags along the top of the front wall, stirring in the draught from the windows"""
    ph = A['person_h']
    wx = A['window'][0]
    y0 = A['_']['board'][1] - ph * (0.2 if landscape() else 0.62)
    x0, x1 = -ph * 0.1, wx - ph * 0.12
    n = max(6, int((x1 - x0) / (ph * 0.12)))
    sag = ph * 0.07
    pts = [(C.mix(x0, x1, i / n), y0 + sag * 4 * (i / n) * (1 - i / n)) for i in range(n + 1)]
    C.line(ctx, pts, C.alpha(s.ink, 0.45), max(1.5, ph * 0.004))
    cols = (s.primary, s.accent, s.secondary, s.soft)
    fw, fh = ph * 0.045, ph * 0.075
    for i in range(1, n):
        x, y = pts[i]
        a = 0.1 * math.sin(t * 1.4 + i * 0.7) + 0.05 * math.sin(t * 0.6 + i * 1.9)
        with C.at(ctx, x, y, rot=a):
            look.block(ctx, lambda: C.poly(ctx, [(-fw, 0), (fw, 0), (0, fh)]), C.mixc(cols[i % 4], s.paper, 0.12), shadow=False, outline=False)


def _door(ctx, A, s):
    """the door at the front of the room, square at the bottom, with a small pane"""
    ph, fl = A['person_h'], A['floor']
    x = A['_']['door']
    if x is None:                                           # the upright picture has no wall to spare for it
        return
    dw, dh = ph * 0.5, ph * 1.2
    look.block(ctx, lambda: ctx.rectangle(x - dw / 2 - ph * 0.035, fl - dh - ph * 0.035, dw + ph * 0.07, dh + ph * 0.035), C.mixc(s.paper, s.muted, 0.15), shadow=False)
    col = C.mixc(tone('wood'), s.paper, 0.15)
    look.block(ctx, lambda: ctx.rectangle(x - dw / 2, fl - dh, dw, dh), col, shadow=False)
    C.rect(ctx, x - dw * 0.3, fl - dh * 0.86, dw * 0.6, dh * 0.22, C.mixc(tone('sky'), s.paper, 0.4), ph * 0.006)
    C.rect(ctx, x + dw * 0.28, fl - dh * 0.5, dw * 0.14, ph * 0.025, tone('metal'), ph * 0.01)


def _board(ctx, A, s, t, d, o):
    """the chalkboard in its wooden frame: a tray with chalk and a duster, the scene's own diagrams on its right part
    filling in as the lesson goes (the film's words go in the clean `board` box)"""
    ph = A['person_h']
    bx, by, bw, bh = A['_']['board']
    wood = C.mixc(tone('wood'), s.paper, 0.1)
    look.block(ctx, lambda: C.rrect(ctx, bx - ph * 0.04, by - ph * 0.04, bw + ph * 0.08, bh + ph * 0.08, ph * 0.015), wood, shadow=False)
    slate = C.mixc(C.mixc(tone('plant'), s.ink, 0.62), s.primary, 0.08)
    C.rect(ctx, bx, by, bw, bh, slate)
    with C.clip(ctx, lambda: ctx.rectangle(bx, by, bw, bh)):            # old chalk, wiped but never quite gone
        for i in range(7):                                  # long sweeps of a duster, side to side
            cx = bx + bw * (0.1 + 0.135 * i + 0.03 * math.sin(i * 2.3))
            cy = by + bh * (0.2 + 0.6 * ((i * 0.37) % 1.0))
            ctx.new_path(); C.oval(ctx, cx, cy, bw * 0.09, bh * 0.045)
            C.fill(ctx, C.alpha(s.paper, 0.03))
    chalk = C.alpha(C.mixc(s.paper, slate, 0.08), 0.85)
    lw = max(2.0, ph * 0.008)
    if o.get('chalk', True):
        x0, x1 = bx + bw * 0.64, bx + bw * 0.97
        cw = x1 - x0
        steps = [C.clamp((d - a) / 0.12) for a in (0.1, 0.26, 0.37, 0.52, 0.62, 0.8)]   # each done before a film holds the dial
        if steps[0] > 0:                                     # a triangle with its sides marked
            k = steps[0]
            pts = [(x0 + cw * 0.08, by + bh * 0.42), (x0 + cw * 0.44, by + bh * 0.42), (x0 + cw * 0.08, by + bh * 0.1)]
            _chalk_path(ctx, pts + [pts[0]], k, chalk, lw)
        if steps[1] > 0:                                     # a curve on two axes
            k = steps[1]
            ox, oy = x0 + cw * 0.56, by + bh * 0.44
            _chalk_path(ctx, [(ox, by + bh * 0.08), (ox, oy), (x1 - cw * 0.02, oy)], min(1, k * 2), chalk, lw)
            if k > 0.5:
                _chalk_path(ctx, [(ox + cw * 0.4 * u, oy - bh * 0.32 * (u ** 2)) for u in [i / 16 for i in range(17)]], (k - 0.5) * 2, C.alpha(s.accent, 0.85), lw)
        if steps[2] > 0:                                     # a circle cut in shares
            k = steps[2]
            cx, cy, r = x0 + cw * 0.22, by + bh * 0.72, bh * 0.16
            _chalk_path(ctx, [(cx + r * math.cos(a / 24 * C.TAU), cy + r * math.sin(a / 24 * C.TAU)) for a in range(25)], k, chalk, lw)
            for i, a in enumerate((0.0, 2.1, 4.0)):
                _chalk_path(ctx, [(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], C.clamp((k - 0.55 - 0.12 * i) / 0.2), chalk, lw)
        if steps[3] > 0:                                     # three lines of working, no words: wavy strokes
            k = steps[3]
            for i in range(3):
                kk = C.clamp(k * 3 - i)
                if kk > 0:
                    yy = by + bh * (0.6 + 0.1 * i)
                    _chalk_path(ctx, [(x0 + cw * (0.5 + 0.45 * u), yy + bh * 0.012 * math.sin(u * 40 + i)) for u in [j / 20 for j in range(21)]], kk, chalk, lw)
        if steps[4] > 0:                                     # an arrow from the triangle to the curve
            k = steps[4]
            arc = [(x0 + cw * (0.27 + 0.26 * u), by + bh * (0.07 - 0.06 * math.sin(u * math.pi))) for u in [i / 12 for i in range(13)]]
            col = C.alpha(C.mixc(s.secondary, s.paper, 0.3), 0.9)
            _chalk_path(ctx, arc, k, col, lw)
            ex, ey = arc[-1]                                # its head, once the line gets there
            for hx, hy in ((ex - bh * 0.045, ey - bh * 0.02), (ex - bh * 0.01, ey - bh * 0.05)):
                _chalk_path(ctx, [(ex, ey), (hx, hy)], C.clamp((k - 0.8) / 0.2), col, lw)
        if steps[5] > 0:                                     # a box round the answer
            k = steps[5]
            _chalk_path(ctx, [(x0 + cw * 0.46, by + bh * 0.55), (x0 + cw * 0.98, by + bh * 0.55), (x0 + cw * 0.98, by + bh * 0.92), (x0 + cw * 0.46, by + bh * 0.92), (x0 + cw * 0.46, by + bh * 0.55)], k, C.alpha(s.accent, 0.8), lw)
    # the tray, a stick of chalk and the duster
    ty = by + bh + ph * 0.02
    C.rect(ctx, bx - ph * 0.02, ty, bw + ph * 0.04, ph * 0.035, C.mixc(wood, s.ink, 0.15), ph * 0.008)
    C.rect(ctx, bx + bw * 0.1, ty - ph * 0.014, ph * 0.07, ph * 0.016, s.paper, ph * 0.006)
    C.rect(ctx, bx + bw * 0.16, ty - ph * 0.012, ph * 0.05, ph * 0.014, C.mixc(s.accent, s.paper, 0.3), ph * 0.006)
    look.block(ctx, lambda: C.rrect(ctx, bx + bw * 0.78, ty - ph * 0.045, ph * 0.16, ph * 0.05, ph * 0.012), C.mixc(tone('wood'), s.ink, 0.2), shadow=False)
    C.rect(ctx, bx + bw * 0.78, ty - ph * 0.012, ph * 0.16, ph * 0.016, C.mixc(s.paper, s.muted, 0.3), ph * 0.004)


def _chalk_path(ctx, pts, k, col, lw):
    """a chalk line along pts, drawn on to the share k of its length"""
    if k <= 0 or len(pts) < 2:
        return
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
    goal = sum(segs) * C.clamp(k)
    out = [pts[0]]
    for (a, b), L in zip(zip(pts, pts[1:]), segs):
        if goal <= 0:
            break
        u = min(1.0, goal / L) if L > 0 else 1.0
        out.append((C.mix(a[0], b[0], u), C.mix(a[1], b[1], u)))
        goal -= L
    C.line(ctx, out, col, lw)


def _teacher_desk(ctx, A, s, t, d):
    """the teacher's desk from the class's side: a top with a lamp, a pile of exercise books that grows, an apple"""
    ph = A['person_h']
    x, y = A['_']['deskfoot']
    w, h = ph * 0.95, ph * 0.42
    props.desk(ctx, x, y, w, h)
    top = y - h
    for i, q in [(0, 1.0), (1, 1.0)] + [(i + 2, q) for i, q in pieces(8, C.smooth(d))]:    # the exercise books handed in,
        C.rect(ctx, x - w * 0.36 + (i % 2) * ph * 0.006, top - ph * 0.016 * (i + q), ph * 0.2, ph * 0.016 * q,      # one on another
               C.mixc((s.primary, s.secondary, s.accent, s.soft)[i % 4], s.paper, 0.15), ph * 0.004)
    C.circle(ctx, x + w * 0.12, top - ph * 0.035, ph * 0.035, tone('alarm'))
    C.line(ctx, [(x + w * 0.12, top - ph * 0.07), (x + w * 0.13, top - ph * 0.09)], tone('wood'), ph * 0.008)
    props.cup(ctx, x + w * 0.3, top, ph * 0.08, col='paper', steam=1.0 - d, t=t)


def _pupil(ctx, x, top, h, col, t, seed, hand=0.0):
    """a pupil on a chair seen from behind: shoulders, the back of the head, a hand that goes up with hand 0..1"""
    s = look.S()
    hair = C.mixc(s.ink, (s.accent, s.muted, s.ink, tone('wood'))[seed % 4], 0.3)
    skin = C.mixc(tone('skin'), s.ink, 0.12 * (seed % 3))
    lean = 0.03 * math.sin(t * 0.5 + seed * 1.7)
    with C.at(ctx, x, top, rot=lean):
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.13, -h * 0.38, h * 0.26, h * 0.4, h * 0.08), col, shadow=False, outline=False)
        if hand > 0.01:                                     # the arm comes up from the shoulder, the elbow leads
            u = C.out_back(C.clamp(hand))
            sx, sy = h * 0.1, -h * 0.33
            ex, ey = sx + h * 0.08, sy - h * 0.16 * u
            hx, hy = sx + h * 0.06, sy - h * 0.36 * u
            C.line(ctx, [(sx, sy), (ex, ey), (hx, hy)], C.mixc(col, s.ink, 0.08), h * 0.055)
            C.circle(ctx, hx, hy - h * 0.02, h * 0.03, skin)
        C.rect(ctx, -h * 0.035, -h * 0.42, h * 0.07, h * 0.05, skin, h * 0.015)
        C.circle(ctx, 0, -h * 0.48, h * 0.088, hair)
        if seed % 3 == 1:                                   # a ponytail on some
            C.circle(ctx, h * 0.0, -h * 0.4, h * 0.035, hair)


def _chair_back(ctx, x, yf, k, ph, s, col):
    """a pupil's chair seen from behind: two posts from the floor and a curved back rest at a sitter's waist"""
    h = ph * k
    metal = C.mixc(tone('metal'), s.ink, 0.3)
    seat = yf - h * SEAT_H
    for q in (-1, 1):
        C.rect(ctx, x + q * h * 0.13 - h * 0.01, seat - h * 0.21, h * 0.02, yf - seat + h * 0.21, metal, h * 0.01)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.16, seat - h * 0.012, h * 0.32, h * 0.04, h * 0.012), C.mixc(col, s.ink, 0.1), shadow=False)
    back_ = lambda: C.rrect(ctx, x - h * 0.16, seat - h * 0.23, h * 0.32, h * 0.12, h * 0.04)
    look.block(ctx, back_, col, shadow=False)
    props._shade(ctx, back_, 0, seat - h * 0.23, 0, seat - h * 0.11, 0.18)


def _chair_up(ctx, x, top, k, ph, s, col):
    """a chair upside down on a desk top, as the cleaners leave them: seat on the desk, legs in the air"""
    h = ph * k
    metal = C.mixc(tone('metal'), s.ink, 0.3)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.15, top - h * 0.04, h * 0.3, h * 0.04, h * 0.012), col, shadow=False)
    for q in (-1, 1):
        C.line(ctx, [(x + q * h * 0.12, top - h * 0.04), (x + q * h * 0.14, top - h * 0.22)], metal, h * 0.018)
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.15, top, h * 0.3, h * 0.11, h * 0.03), col, shadow=False)


def _desk(ctx, x, yf, k, ph, s, t, d, seed):
    """a double desk seen from the pupils' side: its top in a little perspective, a metal frame, books that open"""
    h = ph * k
    w = h * 0.78
    top = yf - h * DESK_H - h * 0.16                         # it stands further from the camera than the chairs
    metal = C.mixc(tone('metal'), s.ink, 0.3)
    for q in (-1, 1):
        C.rect(ctx, x + q * w * 0.44 - h * 0.012, top, h * 0.024, h * (DESK_H + 0.02), metal, h * 0.01)
    C.rect(ctx, x - w * 0.44, top + h * 0.16, w * 0.88, h * 0.02, metal)
    look.block(ctx, lambda: C.poly(ctx, [(x - w * 0.47, top - h * 0.05), (x + w * 0.47, top - h * 0.05), (x + w * 0.5, top + h * 0.01), (x - w * 0.5, top + h * 0.01)]),
               C.mixc(tone('wood'), s.paper, 0.3), shadow=False)
    C.rect(ctx, x - w * 0.5, top + h * 0.01, w, h * 0.03, C.mixc(tone('wood'), s.ink, 0.2))
    for q in (-1, 1):                                        # each place: a book that opens as the lesson starts
        op = C.smooth(C.clamp(d * 3 - 0.4 - 0.2 * ((seed + q) % 3)))
        bx = x + q * w * 0.24
        bw = h * (0.12 + 0.08 * op)
        C.poly(ctx, [(bx - bw, top - h * 0.035), (bx + bw, top - h * 0.035), (bx + bw * 1.04, top - h * 0.005), (bx - bw * 1.04, top - h * 0.005)])
        C.fill(ctx, C.mixc(s.paper, (s.primary, s.accent, s.secondary)[(seed + q) % 3], 0.15 * (1 - op)))
        C.line(ctx, [(bx, top - h * 0.035), (bx, top - h * 0.005)], C.alpha(s.ink, 0.25 * op), h * 0.004)
    return top


def _desk_row(ctx, A, s, t, d, k, yf, x, ri, di, j, n_all, o, cast=False):
    """one double desk of a row and its two places (j counts the pupils so each arrives at its own moment)"""
    ph = A['person_h']
    h = ph * k
    gap = h * A['_']['gap_k']
    top = _desk(ctx, x, yf, k, ph, s, t, d, ri * 3 + di)
    cols = (s.primary, s.secondary, s.accent, s.soft)
    for q in (-1, 1):
        px = x + q * gap
        a = 1.0 if cast else _here(d, j, n_all)
        col = C.mixc(cols[(j + ri) % 4], s.muted, 0.35)
        chair = C.mixc(cols[(di + ri) % 4], s.paper, 0.1)
        if not cast:
            down = C.smooth(C.clamp(a * 2))                  # the chair comes down off the desk, then someone sits on it
            C.group(ctx, lambda px=px, chair=chair: _chair_up(ctx, px, top - h * 0.05 - h * 0.12 * down, k * 0.85, ph, s, chair), 1 - down)
            if o.get('crowd', True):
                hand = C.clamp(o.get('hand', 0.0)) if (ri == 0 and di == 1 and q == 1) else 0.0
                C.group(ctx, lambda px=px, col=col, hand=hand, j=j: _pupil(ctx, px, yf - h * SEAT_H, h * 0.92, col, t, j, hand),
                        C.smooth(C.clamp(a * 2 - 1)))
            C.group(ctx, lambda px=px, chair=chair: _chair_back(ctx, px, yf, k, ph, s, chair), down)
        j += 1
    return j


def front(ctx, t, dial=0.0, **o):
    """the nearest desks: the cast's chair backs over the film's pupils, the other desk's pupils, dust in the sunbeam"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    gold = _sun(d)
    ph = A['person_h']
    k, yf, xs = G['rows'][-1]
    h = ph * k
    gap = h * G['gap_k']
    cols = (s.primary, s.secondary, s.accent, s.soft)
    # the sunbeams from the windows across the room, and dust turning in them
    wx, wy, ww, wh = A['window']
    a = 0.05 + 0.05 * (0.5 + 0.5 * math.sin(t * 0.9)) * (0.6 + 0.4 * math.sin(t * 0.23 + 1.0))   # clouds cross the sun
    for i in range(3):
        x0 = wx + ww * (0.1 + 0.3 * i)
        sk = (H - wy) * (0.55 + 0.2 * gold)
        ctx.new_path(); C.poly(ctx, [(x0, wy + wh * 0.1), (x0 + ww * 0.22, wy + wh * 0.1), (x0 + ww * 0.22 - sk, H + 20), (x0 - sk, H + 20)])
        ctx.set_source(C.lgrad(wx, wy, wx - sk, H, [(0, C.alpha(C.mixc(s.paper, s.accent, 0.3 * gold), a)), (1, C.alpha(s.paper, 0.0))]))
        with C.bleed():
            ctx.fill()
    amb.specks(ctx, t, n=18, seed=5, col=C.mixc(s.paper, s.accent, 0.3), box=(wx - ww * 1.2, wy + wh * 0.2, ww * 1.4, H - wy - wh * 0.2), size=(1.5, 4), speed=(4, 12), alpha=(0.2, 0.5))
    # the backs of the film's two chairs, over its pupils
    x = xs[0]
    for q in (-1, 1):
        _chair_back(ctx, x + q * gap, yf, k, ph, s, C.mixc(cols[(q + 2) % 4], s.paper, 0.1))
    # a paper plane that lands by the end of the day
    pk = C.smooth(C.clamp((d - 0.8) / 0.15))
    if pk > 0.01:
        px, py = (W * 0.5, H * 0.94) if landscape() else (W * 0.515, A['floor'] + ph * 1.25)   # in the aisle
        with C.at(ctx, px, py - ph * 0.15 * (1 - pk), rot=-0.25 + 0.25 * pk):
            C.group(ctx, lambda: (C.poly(ctx, [(-ph * 0.09, 0), (ph * 0.1, -ph * 0.02), (-ph * 0.03, -ph * 0.04)]), C.fill(ctx, s.paper),
                                  C.poly(ctx, [(-ph * 0.09, 0), (ph * 0.1, -ph * 0.02), (-ph * 0.02, ph * 0.015)]), C.fill(ctx, C.mixc(s.paper, s.muted, 0.25))), pk)
