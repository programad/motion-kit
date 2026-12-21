"""Dinner for two: a restaurant table by a tall window over the city at night, seen from the side, two chairs facing
each other across a candle, other tables further back.

The film seats its pair on `seat_l` (facing right) and `seat_r` (facing left): `sit(name, build)` gives the point
and height for `figure.person(..., 'sit-chair', yaw=0)` on seat_l and `yaw=180` on seat_r; the tablecloth is drawn
over their knees by front(). dial 0: seven in the evening, the sky still blue over the city, the table laid, the
other tables taken. dial 1: near midnight, the city lit, the candle burnt down, wine poured and drunk, the main
course and the dessert come and gone, the bill on its dish, every other table empty with its chairs up. Options:
food=False (the plates stay bare for the film's own), bill=False, crowd=False.
Anchors: seat_l, seat_r, table (x, y of the middle of the table top), plate_l, plate_r (on the table top), candle
(the flame), between (a point between the two faces), window (box), floor, person_h.
"""
import math
from motionkit import core as C, look, amb, props, buildings as B
from motionkit.scenes import tone, fit, landscape, glow, come, pieces, arrive

STANDINS = {'seat_l': ('bust', 0.56), 'seat_r': ('bust', 0.56)}
SHEET = {'close': {}}
SEAT_H = 0.221                                          # the chairs' seat top above the floor, in person heights
TABLE_H = 0.42                                          # the table top above the floor
YAW = {'seat_l': 0.0, 'seat_r': 180.0}


def layout():
    """anchors for this screen size"""
    W, H = C.W, C.H
    land = landscape()
    ph = H * (0.58 if land else 0.36)
    fl = H * (0.68 if land else 0.7)                      # the foot of the window wall
    yf = H * (0.96 if land else 0.94)                     # the floor under the table
    tx = W * 0.5
    top = yf - ph * TABLE_H
    A = {'floor': fl, 'person_h': ph, 'table': (tx, top)}
    A['seat_l'] = (tx - ph * 0.44, yf - ph * SEAT_H)
    A['seat_r'] = (tx + ph * 0.44, yf - ph * SEAT_H)
    A['plate_l'] = (tx - ph * 0.17, top)
    A['plate_r'] = (tx + ph * 0.17, top)
    A['candle'] = (tx, top - ph * 0.2)
    A['between'] = (tx, yf - ph * 0.6)
    A['window'] = (W * 0.05, H * 0.06, W * 0.9, fl - H * 0.1) if land else (W * 0.06, H * 0.07, W * 0.88, fl - H * 0.11)
    back = ((W * 0.12, W * 0.88), 0.55, fl + ph * 0.08) if land else ((W * 0.05, W * 0.95), 0.55, fl + ph * 0.12)
    A['_'] = {'yf': yf, 'tw': ph * 0.62, 'back': back}
    return A


def sit(name, build='pop-sam', pose='sit-chair'):
    """(x, y, h) for a person seated on seat_l or seat_r: figure.person(ctx, x, y, h, build, pose, yaw=0 on seat_l,
    yaw=180 on seat_r) rests the hips on the chair with the knees under the table"""
    from motionkit import figure as F
    A = layout()
    xs, top = A[name]
    h = A['person_h'] * F.height_of(build) / F.height_of('pop-sam')
    return xs, top - F.seat_y(build, 0.0, h, pose), h


def framings():
    """camera keys: wide (the room), medium (the table and the pair), close (the two faces across the candle),
    left, right (one face each), table (the table top)"""
    A = layout()
    ph = A['person_h']
    tx, top = A['table']
    land = landscape()
    face = A['seat_l'][1] - ph * 0.45
    return {'wide': (1.0, C.W / 2, C.H / 2),
            'medium': fit(1.4 if land else 1.3, tx, A['between'][1] + ph * 0.05),
            'close': fit(2.0 if land else 1.6, tx, face + ph * 0.02),
            'left': fit(2.8 if land else 2.3, A['seat_l'][0] + ph * 0.1, face),
            'right': fit(2.8 if land else 2.3, A['seat_r'][0] - ph * 0.1, face),
            'table': fit(2.8 if land else 2.4, tx, top - ph * 0.08)}


def _gone(d, i, n, start=0.32, span=0.4):
    """has diner i of n left at dial d? 0 or 1, each leaving at its own moment over a short stretch of the dial"""
    return come(d, start + span * (i + 0.5) / n, 0.08)


def _night(d):
    """how far into the night it is: 0 the blue hour, 1 deep night"""
    return C.smooth(C.clamp(d / 0.7))


def _flicker(t, seed=0):
    """a candle's flicker 0..1, never still and never regular"""
    return 0.5 + 0.25 * math.sin(t * 7.3 + seed) + 0.15 * math.sin(t * 13.1 + seed * 2.1) + 0.1 * math.sin(t * 3.7 + seed * 0.7)


def back(ctx, t, dial=0.0, **o):
    """the window wall over the city, the floor, pendant lamps, the tables further back and their diners, the two
    empty chairs of the film's table"""
    W, H = C.W, C.H
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    n = _night(d)
    ph, fl = A['person_h'], A['floor']
    wall = C.mixc(C.mixc(tone('wall'), tone('wood'), 0.3), s.ink, 0.35)
    with C.bleed():
        C.rect(ctx, -300, -300, W + 600, H + 600, wall)
        floor = C.mixc(tone('wood'), s.ink, 0.42)
        C.rect(ctx, -300, fl, W + 600, H - fl + 300, floor)
        for k in range(-14, 15):                              # floorboards toward the window
            C.line(ctx, [(W / 2 + k * ph * 0.25, fl), (W / 2 + k * ph * 0.25 * (1 + (H - fl) / (ph * 1.2)), H + 40)], C.alpha(s.ink, 0.08), 2)
        C.rect(ctx, -300, fl - ph * 0.02, W + 600, ph * 0.03, C.mixc(wall, s.ink, 0.3))
    _window(ctx, A, s, t, d, n)
    k_, kb, yb = G['back']
    for i, bx in enumerate(k_):                               # pendants over the far tables, then the tables
        props.pendant(ctx, bx, -10, yb - ph * kb * 1.15, ph * kb * 0.16, lit=1.0 - 0.6 * C.clamp((d - 0.85) / 0.1), col='accent', t=t)
    for i, bx in enumerate(k_):
        _back_table(ctx, A, s, t, d, bx, yb, kb, i, o)
    tx, top = A['table']
    props.pendant(ctx, tx, -10, top - ph * 0.62, ph * 0.2, lit=1.0, col='accent', t=t)
    close = C.clamp((d - 0.85) / 0.1)
    if close > 0:                                             # closing time: the room beyond the table goes dim
        with C.bleed():
            C.rect(ctx, -300, -300, W + 600, H + 600, C.alpha(s.ink, 0.14 * close))
    for name in ('seat_l', 'seat_r'):
        _chair(ctx, A[name][0], G['yf'], ph, 1 if name == 'seat_l' else -1, C.mixc(tone('wood'), s.ink, 0.15), s)
    with C.bleed():                                           # the floor's shadow under the table
        ctx.new_path(); C.oval(ctx, tx, G['yf'], G['tw'] * 0.75, ph * 0.03); C.fill(ctx, C.alpha(s.ink, 0.25))


def _window(ctx, A, s, t, d, n):
    """the tall window: the city from the blue hour to deep night, lights coming on, cars far below, the moon"""
    ph = A['person_h']
    x, y, w, h = A['window']
    frame = C.mixc(s.ink, s.muted, 0.25)
    look.block(ctx, lambda: ctx.rectangle(x - ph * 0.03, y - ph * 0.03, w + ph * 0.06, h + ph * 0.06), frame, shadow=False)
    with C.clip(ctx, lambda: ctx.rectangle(x, y, w, h)):
        top = C.mixc(C.mixc(tone('sky'), s.primary, 0.55), tone('night'), 0.25 + 0.75 * n)
        bot = C.mixc(C.mixc(s.accent, tone('alarm'), 0.35), C.mixc(tone('night'), s.primary, 0.3), n)
        ctx.set_source(C.lgrad(0, y, 0, y + h, [(0, top), (0.75, bot), (1, bot)])); ctx.paint()
        if n > 0.3:                                          # stars once the sky is dark enough
            amb.twinkles(ctx, t, n=14, seed=21, col=C.alpha(s.paper, C.clamp((n - 0.3) * 2)), box=(x, y, w, h * 0.4), size=(ph * 0.01, ph * 0.025))
        mx, my = x + w * (0.8 - 0.15 * d), y + h * (0.55 - 0.35 * C.smooth(d))   # the moon rises
        glow(ctx, mx, my, ph * 0.25, C.mixc(s.paper, s.accent, 0.2), 0.25 * n)
        C.circle(ctx, mx, my, ph * 0.045, C.mixc(s.paper, s.accent, 0.15 * (1 - n)))
        base = y + h * 0.86
        lit = 0.25 + 0.75 * C.smooth(C.clamp(d / 0.6))
        far = C.mixc(top, C.mixc(tone('night'), s.primary, 0.25), 0.6)
        B.skyline(ctx, x - ph, x + w + ph, base, h * 0.55, seed=11, col=C.mixc(far, top, 0.25), lit=lit * 0.7, t=t)
        B.skyline(ctx, x - ph, x + w + ph, base + h * 0.03, h * 0.38, seed=5, col=far, lit=lit, t=t)
        C.rect(ctx, x, base + h * 0.03, w, h, C.mixc(far, s.ink, 0.3))
        for i in range(14):                                  # car lights on the road along the river, far below
            sp = (0.03 + 0.02 * (i % 3)) * w
            u = ((i * 0.137 + t * sp / w * (1 if i % 2 else -1)) % 1.0)
            col = C.mixc(s.paper, s.accent, 0.4) if i % 2 else C.mixc(tone('alarm'), s.accent, 0.3)
            C.circle(ctx, x + w * u, base + h * (0.055 + 0.02 * (i % 2)), max(1.5, ph * 0.005), C.alpha(col, 0.5 + 0.5 * lit))
        for i in range(5):                                   # reflections of the room in the glass
            gx = x + w * (0.1 + 0.2 * i)
            ctx.new_path(); C.poly(ctx, [(gx, y), (gx + w * 0.05, y), (gx - w * 0.05, y + h), (gx - w * 0.1, y + h)])
            C.fill(ctx, C.alpha(s.paper, 0.035 + 0.02 * n))
    for u in (0.25, 0.5, 0.75):                               # mullions and a transom
        C.rect(ctx, x + w * u - ph * 0.01, y, ph * 0.02, h, frame)
    C.rect(ctx, x, y + h * 0.22, w, ph * 0.02, frame)
    C.rect(ctx, x - ph * 0.04, y + h, w + ph * 0.08, ph * 0.035, C.mixc(frame, s.paper, 0.15))


def _chair(ctx, x, yf, h, face, col, s, up=False):
    """a bistro chair from the side, its seat's middle at x: four legs splayed a little, the back on the side away
    from the way it faces (face +1 right, -1 left), the seat top at SEAT_H"""
    seat = yf - h * SEAT_H
    sw = h * 0.21
    lw = max(2.0, h * 0.018)
    dark = C.mixc(col, s.ink, 0.25)
    for q, c in ((-1, dark), (1, col)):                       # the far legs a shade darker, the near ones
        dx = q * h * 0.01
        C.line(ctx, [(x - sw * 0.42 + dx, seat), (x - sw * 0.5 + dx, yf)], c, lw)
        C.line(ctx, [(x + sw * 0.42 + dx, seat), (x + sw * 0.5 + dx, yf)], c, lw)
    bx = x - face * sw * 0.45
    C.line(ctx, [(bx, seat), (bx - face * h * 0.03, seat - h * 0.3)], col, lw * 1.2)
    look.block(ctx, lambda: C.rrect(ctx, bx - face * h * 0.03 - h * 0.035, seat - h * 0.31, h * 0.07, h * 0.12, h * 0.02), col, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - sw / 2, seat, sw, h * 0.025, h * 0.008), C.mixc(col, s.paper, 0.08), shadow=False)
    C.rect(ctx, x - sw * 0.44, seat + h * 0.09, sw * 0.88, lw * 0.7, dark)


def _chair_up(ctx, x, top, h, face, col, s):
    """a bistro chair upside down on a table top at closing time: the seat on the table, legs in the air"""
    sw = h * 0.21
    lw = max(2.0, h * 0.018)
    seat = top - h * 0.025
    look.block(ctx, lambda: C.rrect(ctx, x - sw / 2, seat, sw, h * 0.025, h * 0.008), col, shadow=False)
    for q in (-1, 1):
        C.line(ctx, [(x + q * sw * 0.42, seat), (x + q * sw * 0.5, seat - h * (TABLE_H - SEAT_H) * 1.9)], col, lw)
    bx = x - face * sw * 0.45
    C.line(ctx, [(bx, seat + h * 0.025), (bx - face * h * 0.03, seat + h * 0.2)], col, lw * 1.2)


def _cloth(ctx, x, top, yf, tw, h, s):
    """a round table under a long white cloth, seen from the side: the top's rim, the folds, the hem near the floor"""
    paper = C.mixc(s.paper, s.muted, 0.06)
    hem = yf - h * 0.04
    C.rect(ctx, x - h * 0.06, hem - h * 0.01, h * 0.12, yf - hem + h * 0.01, C.mixc(s.ink, s.muted, 0.3))
    C.rect(ctx, x - h * 0.13, yf - h * 0.012, h * 0.26, h * 0.012, C.mixc(s.ink, s.muted, 0.3), h * 0.005)
    pts = [(x - tw / 2, top), (x + tw / 2, top)]
    m = 10
    for i in range(m + 1):                                   # a hem that waves where the folds meet the floor
        u = 1 - i / m
        pts.append((x + tw * (u - 0.5) * 1.06, hem + h * 0.008 * math.sin(i * 1.9)))
    look.block(ctx, lambda: C.poly(ctx, pts), paper, shadow=False)
    with C.clip(ctx, lambda: C.poly(ctx, pts)):
        ctx.set_source(C.lgrad(x - tw / 2, 0, x + tw / 2, 0, [(0, C.alpha(s.ink, 0.12)), (0.35, C.alpha(s.ink, 0.0)), (1, C.alpha(s.ink, 0.16))]))
        ctx.paint()
        for i in range(1, 8):                                # folds falling from the rim
            fx = x - tw / 2 + tw * i / 8
            C.line(ctx, [(fx, top + h * 0.03), (fx + (fx - x) * 0.06, hem)], C.alpha(s.ink, 0.07), max(1.5, h * 0.006))
    look.block(ctx, lambda: C.rrect(ctx, x - tw / 2 - h * 0.01, top - h * 0.012, tw + h * 0.02, h * 0.024, h * 0.01), C.mixc(s.paper, tone('glow'), 0.08), shadow=False)


def _plate(ctx, x, y, h, s, courses):
    """a plate on the table top at (x, y), seen nearly edge on, and what is on it (_courses): 'set' (a folded napkin),
    'main' (a dish that steams), 'eaten' (crumbs and the cutlery crossed), 'dessert' (a slice of cake with a berry),
    'done' (a fork laid across)"""
    pw = h * 0.1
    C.rect(ctx, x - pw * 0.55, y - h * 0.008, pw * 1.1, h * 0.008, C.mixc(s.paper, s.muted, 0.25), h * 0.004)
    ctx.new_path(); C.oval(ctx, x, y - h * 0.01, pw, h * 0.012); C.fill(ctx, C.mixc(s.paper, tone('glow'), 0.1))
    fork = max(1.5, h * 0.006)

    def napkin():
        look.block(ctx, lambda: C.poly(ctx, [(x - pw * 0.35, y - h * 0.012), (x + pw * 0.35, y - h * 0.012), (x, y - h * 0.07)]),
                   C.mixc(s.secondary, s.paper, 0.3), shadow=False)

    def main():
        with C.at(ctx, x, y - h * 0.012):
            look.block(ctx, lambda: (ctx.new_path(), ctx.arc(0, 0, pw * 0.6, math.pi, 0)), C.mixc(s.accent, tone('wood'), 0.4), shadow=False)
            C.circle(ctx, -pw * 0.25, -pw * 0.35, pw * 0.15, tone('plant')); C.circle(ctx, pw * 0.2, -pw * 0.4, pw * 0.12, tone('alarm'))

    def eaten():
        for i in range(3):
            C.circle(ctx, x + pw * (-0.4 + 0.35 * i), y - h * 0.014, max(1.0, h * 0.004), C.mixc(s.accent, tone('wood'), 0.4))
        C.line(ctx, [(x - pw * 0.6, y - h * 0.05), (x + pw * 0.5, y - h * 0.012)], tone('metal'), fork)
        C.line(ctx, [(x - pw * 0.5, y - h * 0.012), (x + pw * 0.6, y - h * 0.05)], tone('metal'), fork)

    def dessert():
        with C.at(ctx, x, y - h * 0.012):
            look.block(ctx, lambda: C.poly(ctx, [(-pw * 0.5, 0), (pw * 0.45, 0), (pw * 0.45, -pw * 0.5), (-pw * 0.5, -pw * 0.2)]),
                       C.mixc(s.paper, s.accent, 0.35), shadow=False)
            C.line(ctx, [(-pw * 0.5, -pw * 0.12), (pw * 0.45, -pw * 0.3)], C.mixc(s.primary, s.ink, 0.2), h * 0.01)
            C.circle(ctx, pw * 0.25, -pw * 0.6, pw * 0.12, tone('alarm'))

    def done():
        C.line(ctx, [(x - pw * 0.1, y - h * 0.05), (x + pw * 0.6, y - h * 0.012)], tone('metal'), fork)
    food = {'set': napkin, 'main': main, 'eaten': eaten, 'dessert': dessert, 'done': done}
    for name, k in courses:
        arrive(ctx, k, x, y, food[name], small=0.85)


def _glass(ctx, x, y, h, s, level, red=True):
    """a wine glass standing on (x, y): a foot, a stem and a bowl filled to level 0..1"""
    gw, gh = h * 0.035, h * 0.06
    stem = h * 0.045
    lw = max(1.5, h * 0.004)
    glassc = C.alpha(s.paper, 0.55)
    C.line(ctx, [(x - gw * 0.6, y), (x + gw * 0.6, y)], glassc, lw * 1.4)
    C.line(ctx, [(x, y), (x, y - stem)], glassc, lw)
    by = y - stem
    bowl = lambda: (ctx.new_path(), ctx.move_to(x - gw, by - gh), ctx.curve_to(x - gw, by - gh * 0.2, x - gw * 0.4, by, x, by),
                    ctx.curve_to(x + gw * 0.4, by, x + gw, by - gh * 0.2, x + gw, by - gh), ctx.close_path())
    if level > 0.01:
        with C.clip(ctx, bowl):
            C.rect(ctx, x - gw, by - gh * level * 0.85, gw * 2, gh, C.mixc(tone('alarm'), s.ink, 0.35) if red else C.mixc(s.accent, s.paper, 0.4))
    bowl(); C.fill(ctx, C.alpha(s.paper, 0.12))
    bowl(); C.stroke(ctx, glassc, lw)
    C.line(ctx, [(x - gw * 0.6, by - gh * 0.8), (x - gw * 0.65, by - gh * 0.35)], C.alpha(s.paper, 0.7), lw)


def _candle(ctx, x, y, h, s, t, left, seed=0):
    """a candle in a low holder on (x, y): left 0..1 of its wax, a flame that flickers, the drips down its side"""
    ch = h * (0.025 + 0.11 * left)
    cw = h * 0.022
    look.block(ctx, lambda: C.rrect(ctx, x - cw * 1.6, y - h * 0.012, cw * 3.2, h * 0.012, h * 0.004), tone('metal'), shadow=False)
    C.rect(ctx, x - cw / 2, y - h * 0.012 - ch, cw, ch, C.mixc(s.paper, s.accent, 0.12), cw * 0.3)
    for i, q in pieces(3, 0.3 + 0.7 * (1 - left)):            # drips that grow as it burns
        dx = (-0.3 + 0.3 * i) * cw
        C.rect(ctx, x + dx - cw * 0.08, y - h * 0.012 - ch, cw * 0.16, ch * (0.2 + 0.12 * i) * q, C.mixc(s.paper, s.accent, 0.2), cw * 0.08)
    fy = y - h * 0.012 - ch
    f = _flicker(t, seed)
    fh = h * (0.032 + 0.012 * f)
    sway = h * 0.004 * math.sin(t * 5.3 + seed)
    glow(ctx, x, fy - fh * 0.5, h * (0.16 + 0.03 * f), C.mixc(s.accent, tone('alarm'), 0.15), 0.3 + 0.12 * f)
    flame = lambda: (ctx.new_path(), ctx.move_to(x + sway, fy - fh), ctx.curve_to(x + cw * 0.7, fy - fh * 0.4, x + cw * 0.5, fy, x, fy),
                     ctx.curve_to(x - cw * 0.5, fy, x - cw * 0.7, fy - fh * 0.4, x + sway, fy - fh), ctx.close_path())
    flame(); C.fill(ctx, C.mixc(s.accent, s.paper, 0.2))
    with C.at(ctx, x, fy - fh * 0.25):
        ctx.new_path(); C.oval(ctx, 0, 0, cw * 0.25, fh * 0.22); C.fill(ctx, C.mixc(s.paper, s.accent, 0.15))
    return fy - fh


def _diner(ctx, x, top, h, face, col, hair, t, seed):
    """a diner at a far table, seen from the side with no face: shoulders over the table, the back of the head"""
    lean = 0.06 + 0.03 * math.sin(t * 0.7 + seed * 1.3)
    with C.at(ctx, x, top, rot=face * lean):
        look.block(ctx, lambda: C.rrect(ctx, -h * 0.075, -h * 0.33, h * 0.15, h * 0.34, h * 0.06), col, shadow=False, outline=False)
        C.line(ctx, [(face * h * 0.02, -h * 0.27), (face * h * 0.1, -h * 0.13), (face * h * 0.2, -h * 0.2)], C.mixc(col, look.S().ink, 0.1), h * 0.045)
        C.circle(ctx, face * h * 0.015, -h * 0.415, h * 0.075, C.mixc(tone('skin'), look.S().ink, 0.1 * (seed % 3)))
        C.circle(ctx, -face * h * 0.012, -h * 0.425, h * 0.078, hair)     # turned a little away: the hair hides the face
        C.circle(ctx, face * h * 0.02, -h * 0.41, h * 0.016, C.mixc(tone('skin'), look.S().ink, 0.1 * (seed % 3) + 0.08))


def _back_table(ctx, A, s, t, d, x, yf, k, i, o):
    """a table further back with a candle and two diners who leave as the night goes on, then the chairs go up"""
    ph = A['person_h']
    h = ph * k
    tw = h * 0.62
    top = yf - h * TABLE_H
    chair = C.mixc(tone('wood'), s.ink, 0.25)
    up = C.smooth(C.clamp((d - 0.82 - 0.06 * i) / 0.06))
    cols = (s.primary, s.secondary, s.accent, s.soft)
    for q in (-1, 1):
        cx = x + q * h * 0.44
        j = i * 2 + (q + 1) // 2
        C.group(ctx, lambda: _chair(ctx, cx, yf, h, -q, chair, s), C.clamp(2 - 2 * up))
        if o.get('crowd', True):
            hair = C.mixc(s.ink, (s.accent, tone('wood'), s.muted, s.ink)[j % 4], 0.3)
            C.group(ctx, lambda: _diner(ctx, cx, yf - h * SEAT_H, h, -q, C.mixc(cols[(j + 1) % 4], s.ink, 0.15), hair, t, j), 1 - _gone(d, j, 4))
    _cloth(ctx, x, top, yf, tw, h, s)
    for q in (-1, 1):                                           # then the chairs go up, set down on the table from above
        C.group(ctx, lambda: _chair_up(ctx, x + q * tw * 0.25, top - h * 0.12 * (1 - up), h, q, chair, s), C.clamp(2 * up - 1))
    _candle(ctx, x, top, h, s, t, 1.0 - 0.6 * d, seed=i + 3)
    if o.get('crowd', True):
        for q in (-1, 1):
            C.group(ctx, lambda: _glass(ctx, x + q * tw * 0.3, top, h, s, 0.5), 1 - _gone(d, i * 2 + (q + 1) // 2, 4))


COURSES = ((-1.0, 'set'), (0.25, 'main'), (0.55, 'eaten'), (0.68, 'dessert'), (0.85, 'done'))


def _courses(d):
    """[(what is on the plates, how far it is there 0..1)] at dial d: one course is cleared as the next is served"""
    out = []
    for i, (a, name) in enumerate(COURSES):
        b = COURSES[i + 1][0] if i + 1 < len(COURSES) else 9.0
        k = come(d, a + 0.03) * (1 - come(d, b))
        if k > 0.004:
            out.append((name, k))
    return out


def _wine(d):
    """the level in the glasses: poured early, sipped, poured again, nearly gone by the end"""
    if d < 0.06:
        return 0.0
    if d < 0.6:
        return C.mix(0.75, 0.2, C.clamp((d - 0.12) / 0.48)) if d >= 0.12 else 0.75 * (d - 0.06) / 0.06
    return C.mix(0.65, 0.1, C.clamp((d - 0.64) / 0.32)) if d >= 0.64 else C.mix(0.2, 0.65, (d - 0.6) / 0.04)


def front(ctx, t, dial=0.0, **o):
    """the film's table, over the pair's knees: the cloth, the candle, the bottle, glasses and plates of each course,
    the bill at the end"""
    s = look.S()
    A = layout()
    G = A['_']
    d = C.clamp(dial)
    ph = A['person_h']
    tx, top = A['table']
    tw = G['tw']
    _cloth(ctx, tx, top, G['yf'], tw, ph, s)
    bot = 1.0 - 0.35 * C.clamp((d - 0.06) / 0.06) - 0.3 * C.clamp((d - 0.6) / 0.04) - 0.2 * C.clamp((d - 0.9) / 0.05)
    bx = tx - tw * 0.13                                          # the bottle, beside the candle
    bw, bh = ph * 0.035, ph * 0.17
    bottle = lambda: (ctx.new_path(), C.rrect(ctx, bx - bw, top - bh * 0.62, bw * 2, bh * 0.62, bw * 0.3),
                      C.rrect(ctx, bx - bw * 0.35, top - bh, bw * 0.7, bh * 0.45, bw * 0.2))
    look.block(ctx, bottle, C.mixc(tone('plant'), s.ink, 0.55), shadow=False)
    with C.clip(ctx, bottle):
        C.rect(ctx, bx - bw, top - bh * 0.62 * bot, bw * 2, bh, C.alpha(C.mixc(tone('alarm'), s.ink, 0.5), 0.6))
    C.rect(ctx, bx - bw * 0.8, top - bh * 0.45, bw * 1.6, bh * 0.18, C.mixc(s.paper, s.accent, 0.2), bw * 0.1)
    courses = _courses(d) if o.get('food', True) else [('set', 1.0)]
    hot, done = dict(courses).get('main', 0.0), dict(courses).get('done', 0.0)
    for name, q in (('plate_l', -1), ('plate_r', 1)):
        px, py = A[name]
        _plate(ctx, px, py, ph, s, courses)
        if hot > 0:                                             # steam off the hot dish
            for j in range(2):
                u = (t * 0.35 + j * 0.5 + (q + 1) * 0.13) % 1.0
                C.line(ctx, [(px + ph * (0.01 * j - 0.005) + ph * 0.01 * math.sin(u * 7 + v * 2), py - ph * (0.06 + 0.12 * u) + ph * 0.02 * v) for v in (0, 1)],
                       C.alpha(s.paper, 0.35 * hot * math.sin(u * math.pi)), max(1.5, ph * 0.005))
        _glass(ctx, px + q * ph * 0.1, py, ph, s, _wine(d))
    for q in (-1, 1):                                            # two coffees at the end
        cx = A['plate_l' if q < 0 else 'plate_r'][0] + q * ph * 0.06
        arrive(ctx, done, cx, top, lambda: props.cup(ctx, cx, top, ph * 0.04, col='paper', steam=0.6, t=t))
    _candle(ctx, tx, top, ph, s, t, 1.0 - 0.8 * d)
    if o.get('bill', True):
        b = C.smooth(C.clamp((d - 0.89) / 0.07))
        if b > 0:                                              # the bill on its little dish, slid in from the waiter's side
            ox = tx + ph * 0.03 + ph * 0.25 * (1 - b)
            C.group(ctx, lambda: (C.rect(ctx, ox - ph * 0.04, top - ph * 0.008, ph * 0.08, ph * 0.008, C.mixc(s.ink, s.muted, 0.4), ph * 0.003),
                                  look.block(ctx, lambda: C.poly(ctx, [(ox - ph * 0.03, top - ph * 0.008), (ox + ph * 0.03, top - ph * 0.008), (ox + ph * 0.012, top - ph * 0.045), (ox - ph * 0.02, top - ph * 0.04)]),
                                             s.paper, shadow=False)), b)
