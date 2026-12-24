"""Papercraft: what cut card can do. Flaps that fold on a hinge, pop-up pages, puppets of card pinned at the joints, a lit cloth.

    from motionkit import papercraft as P
    P.hinge(ctx, house, (400, 800), (900, 800), P.rise(C.lin(t, 2.0, 2.7)))      # house(ctx) stands up off the page
    P.puppet(ctx, 960, 900, 620, P.walk(t), face=1)                              # a card figure with brass pins, mid step
    P.lit_cloth(ctx); P.puppet(ctx, 960, 900, 620, P.wave(t), one='ink', rods=400)   # the same one, as a shadow puppet

    python -m motionkit.papercraft out/paper.png                 # the review sheet: a page that pops up, the puppet's
                                                                 # moves, the shadow theatre (--row 0, 1 or 2 for one)

Each sheet is a `craftlooks.paper_layer`: its fibres go with it when it turns, its shadow falls down the picture
whichever way it is turned. Card does not bend, so nothing here does: a flap is flat at every angle, a limb is straight
and turns on its pin only. Move a puppet in held poses (`ON = 2` in the film, or `core.on_twos(t)`).
Colours are names of the brand, or tuples.
"""
import math

import cairo
import numpy as np

from . import core as C, look, scenes
from .craftlooks import paper_layer


def _col(c):
    """a colour by its name in the brand (or the scenes' own mix, for a brand with no skin or wood), or a tuple as it is"""
    return scenes.tone(c) if isinstance(c, str) else c


# ---------------------------------------------------------------- folds
def hinge(ctx, draw, a, b, angle, dark=0.55, back=None):
    """fold a flat drawing on the line from a to b: angle 0 lies open, a quarter turn is edge on (nothing to see), more is folded over.
    draw(ctx) draws it open, in the film's px. It gets darker as it turns out of the light (dark: how much, 0..1).
    back(ctx) draws the other side, seen past a quarter turn; without it the same drawing shows through, mirrored"""
    k = math.cos(angle)
    if abs(k) < 0.004:
        return
    lean = math.atan2(b[1] - a[1], b[0] - a[0])
    ctx.save()
    ctx.translate(*a); ctx.rotate(lean); ctx.scale(1, k); ctx.rotate(-lean); ctx.translate(-a[0], -a[1])
    ctx.push_group()
    (back if back and k < 0 else draw)(ctx)
    if abs(k) < 0.9999:
        ctx.set_operator(cairo.OPERATOR_ATOP)                  # only the card gets darker, never the picture behind it
        ctx.set_source_rgba(0.05, 0.04, 0.08, dark * (1 - abs(k))); ctx.paint()
        ctx.set_operator(cairo.OPERATOR_OVER)
    ctx.pop_group_to_source(); ctx.paint()
    ctx.restore()


def rise(k, over=1.4):
    """the angle of a pop-up piece as its page opens: lying shut at k = 0, up at 1, past upright and back on the way (over)"""
    return math.pi / 2 * (1 - C.out_back(C.clamp(k), over))


# ---------------------------------------------------------------- the puppet
# lengths as shares of its height, hip to knee and so on; the coat hides the hip, so its pin is on the coat
BONES = dict(thigh=0.235, shin=0.215, sole=0.05, trunk=0.285, upper=0.16, fore=0.17)
# every angle in degrees. Limbs hang straight down at 0; + swings forward, to where the puppet faces. knee and elbow only
# fold the way a body's do: a knee takes the shin back, an elbow takes the hand forward
REST = dict(lean=0, head=0, arm=8, elbow=12, back_arm=-10, back_elbow=14, leg=5, knee=0, back_leg=-5, back_knee=0)
COLS = dict(coat='primary', legs='muted', skin='skin', hair='wood', hat='accent', boots='ink', pin='accent', rod='wood')


def _wave(u):
    return math.sin(u * C.TAU)


def walk(u):
    """the pose of a walking puppet at u steps of the cycle (1 = two steps); move it `stride(h)` px per cycle"""
    reach = math.sin(math.radians(25))

    def leg(v):
        v %= 1.0
        if v < 0.5:                                            # on the ground: the foot goes back at one even speed
            return math.degrees(math.asin(reach * (1 - 4 * v))), 0.0
        return C.mix(-25, 25, C.smooth(2 * v - 1)), 46 * math.sin((2 * v - 1) * math.pi) ** 1.5      # in the air: the knee folds
    (l, k), (bl, bk) = leg(u), leg(u + 0.5)
    return dict(REST, lean=4, head=-3, leg=l, knee=k, back_leg=bl, back_knee=bk,
                arm=-31 * _wave(u + 0.25), elbow=20 + 10 * _wave(u + 0.75), back_arm=31 * _wave(u + 0.25), back_elbow=20 + 10 * _wave(u + 0.25))


def stride(h):
    """how far a walking puppet of height h goes in one cycle of `walk` without its feet sliding"""
    j = joints(h, walk(0.0))
    return 2 * (j['ankle'][0] - j['back_ankle'][0])


def wave(u):
    """the pose of a waving puppet: the arm up, the forearm to and fro once per u"""
    return dict(REST, head=-6, arm=128, elbow=34 + 24 * _wave(u), back_arm=-34, back_elbow=6)


def bow(k):
    """the pose of a bow: k from 0 (upright) to 1 (down), an arm across the waist, the other out behind"""
    k = C.smooth(C.clamp(k))
    return dict(REST, lean=58 * k, head=22 * k, arm=C.mix(8, -34, k), elbow=C.mix(12, 96, k), back_arm=C.mix(-10, -64, k), back_elbow=C.mix(14, 4, k),
                leg=C.mix(5, 12, k), back_leg=C.mix(-5, -14, k))


def joints(h, pose=None, x=0.0, y=0.0, face=1):
    """where every pin of a puppet is, in px, its lower foot on y: {'hip', 'neck', 'shoulder', 'elbow', 'hand', 'knee', 'ankle', 'back_elbow' ...}"""
    p = _pose(pose)
    b = {n: v * h for n, v in BONES.items()}

    def go(q, length, deg):                                    # deg from hanging straight down, + forward
        r = math.radians(deg)
        return q[0] + length * math.sin(r), q[1] + length * math.cos(r)
    out = {'hip': (0.0, 0.0)}
    out['neck'] = go(out['hip'], -b['trunk'], -p['lean'])
    out['shoulder'] = go(out['hip'], -b['trunk'] * 0.86, -p['lean'])
    low = 0.0
    for side in ('', 'back_'):
        out[side + 'knee'] = go(out['hip'], b['thigh'], p[side + 'leg'])
        out[side + 'ankle'] = go(out[side + 'knee'], b['shin'], p[side + 'leg'] - p[side + 'knee'])
        out[side + 'elbow'] = go(out['shoulder'], b['upper'], p[side + 'arm'] + p['lean'] * 0.3)
        out[side + 'hand'] = go(out[side + 'elbow'], b['fore'], p[side + 'arm'] + p[side + 'elbow'] + p['lean'] * 0.3)
        r = math.radians(p[side + 'leg'] - p[side + 'knee'])
        for fx, fy in _BOOT:                                   # whichever corner of either boot is lowest stands on the ground
            low = max(low, out[side + 'ankle'][1] + (fy * math.cos(r) - fx * math.sin(r)) * h)
    return {n: (x + q[0] * face, y + q[1] - low) for n, q in out.items()}


def _pose(pose):
    pose = pose or {}
    strange = set(pose) - set(REST)
    if strange:
        raise KeyError(f'no joint {", ".join(sorted(strange))} in a puppet; it has {", ".join(REST)}')
    p = dict(REST, **pose)
    for n in ('knee', 'back_knee', 'elbow', 'back_elbow'):
        p[n] = max(0.0, min(150.0, p[n]))                      # a pinned knee stops at straight
    return p


# outlines, as shares of the height, each round its own pin at (0, 0), facing right, cut with straight snips
_BOOT = [(-0.034, -0.040), (0.032, -0.042), (0.036, 0.004), (0.062, 0.012), (0.090, 0.026), (0.096, 0.042), (0.090, 0.050), (-0.032, 0.050), (-0.036, 0.020)]
_COAT = [(-0.030, -0.292), (0.026, -0.296), (0.054, -0.268), (0.070, -0.215), (0.074, -0.160), (0.064, -0.100), (0.082, -0.030), (0.108, 0.062),
         (0.074, 0.044), (0.044, 0.070), (0.012, 0.048), (-0.022, 0.072), (-0.054, 0.048), (-0.092, 0.066), (-0.078, -0.020), (-0.062, -0.100), (-0.072, -0.180), (-0.064, -0.250)]
_HEAD = [(-0.026, 0.020), (-0.030, -0.020), (-0.052, -0.040), (-0.066, -0.075), (-0.064, -0.118), (-0.040, -0.150), (0.002, -0.160), (0.040, -0.148),
         (0.058, -0.118), (0.060, -0.092), (0.088, -0.072), (0.084, -0.060), (0.062, -0.058), (0.064, -0.046), (0.058, -0.030), (0.040, -0.014), (0.018, -0.010), (0.022, 0.020)]
_HAIR = [(-0.030, -0.016), (-0.062, -0.018), (-0.080, -0.060), (-0.078, -0.120), (-0.050, -0.150), (0.010, -0.150), (0.012, -0.116), (-0.014, -0.106), (-0.022, -0.070)]
_HAT = [(-0.094, -0.112), (-0.074, -0.140), (-0.062, -0.216), (-0.030, -0.236), (0.006, -0.224), (0.030, -0.240), (0.048, -0.220), (0.056, -0.146), (0.098, -0.128), (0.100, -0.112)]
_BAND = [(-0.070, -0.136), (-0.066, -0.160), (0.053, -0.164), (0.057, -0.140)]
_SCARF = [(-0.046, -0.312), (0.040, -0.318), (0.052, -0.290), (0.020, -0.272), (0.030, -0.214), (0.004, -0.204), (-0.010, -0.266), (-0.050, -0.274)]


def _limb(length, r0, r1, seed):
    """the outline of a straight strip of card with a round end about each pin, cut by hand: a few flat snips, none quite the same"""
    rng = np.random.default_rng(seed)
    pts = []
    for cy, r, a0 in ((length, r1, 0.0), (0.0, r0, math.pi)):
        for i in range(8):
            a = a0 + math.pi * i / 7
            rr = r * (1 + rng.uniform(-0.05, 0.05))
            pts.append((rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def _cut(ctx, pts, h, col, gap, turn, seed, holes=()):
    """one sheet of the puppet: its outline (shares of h), and holes cut through it"""
    def path(c):
        C.poly(c, [(px * h, py * h) for px, py in pts])
        for hole in holes:
            C.poly(c, [(px * h, py * h) for px, py in hole])
    paper_layer(ctx, path, col, gap, seed=seed, holes=bool(holes), turn=turn)


def _pin(ctx, at, r, col, flat):
    """a brass pin through two sheets: a small dome with its glint, or, on a shadow puppet, the light through its hole"""
    x, y = at
    if not flat:
        C.circle(ctx, x + r * 0.15, y + r * 0.4, r * 1.25, (0.08, 0.05, 0.05, 0.35))
        C.circle(ctx, x, y, r * 1.06, C.shade(col, -0.5))
    C.circle(ctx, x, y, r * (0.5 if flat else 0.9), col)
    if not flat:
        C.circle(ctx, x - r * 0.28, y - r * 0.32, r * 0.3, (1, 1, 0.94, 0.75))


def puppet(ctx, x, y, h, pose=None, cols=None, one=None, face=1, rods=0, seed=1):
    """a figure of cut card, h px tall, its lower foot at (x, y) and its hip over x, jointed with pins; returns its `joints` in px.

    pose: angles by name (`REST` has them all), or `walk(u)`, `wave(u)`, `bow(k)`. face: 1 right, -1 left.
    cols: colours for its parts over `COLS` (coat, legs, skin, hair, hat, boots, pin, rod). one: a single colour for all of it,
    a shadow puppet, with holes cut in the coat and the hat for the light. rods: px of rod below the ground line, held to a
    hand and to the back. Put a thing in its hand at the returned joints['hand']"""
    p = _pose(pose)
    col = {n: _col(c) for n, c in dict(COLS, **(cols or {})).items()}
    lamp = col['pin']
    if one is not None:
        solid = _col(one)
        col = {n: solid for n in col}
    far = (lambda c: c) if one is not None else (lambda c: C.shade(c, -0.28))
    j = joints(h, p)
    pin = 0.0125 * h
    gap = 0.012 * h
    lean = math.radians(p['lean'])

    def sheet(at, deg, pts, c, seed_, lift=1.0, holes=()):
        """one card, turned by deg about its pin (+ forward, which is anticlockwise for a thing that hangs)"""
        a = -math.radians(deg)
        with C.at(ctx, *j[at], rot=a):
            _cut(ctx, pts, h, c, gap * lift, a, seed + seed_, holes)

    def leg(side, c, boot):
        s = 0 if side == '' else 40
        shin = p[side + 'leg'] - p[side + 'knee']
        sheet(side + 'knee', shin, _limb(BONES['shin'], 0.034, 0.025, s + 2), c, s + 2)
        sheet(side + 'ankle', shin, _BOOT, boot, s + 3)
        sheet('hip', p[side + 'leg'], _limb(BONES['thigh'], 0.046, 0.035, s + 1), c, s + 1)
        _pin(ctx, j[side + 'knee'], pin, lamp, one is not None)

    def arm(side, c, skin):
        s = 10 if side == '' else 50
        up = p[side + 'arm'] + p['lean'] * 0.3
        with C.at(ctx, *j[side + 'elbow'], rot=-math.radians(up + p[side + 'elbow'])):
            a = -math.radians(up + p[side + 'elbow'])
            reach = BONES['fore']
            hand = [(-0.016, reach - 0.034), (0.017, reach - 0.036), (0.034, reach - 0.030), (0.036, reach - 0.014), (0.025, reach - 0.008),
                    (0.024, reach + 0.018), (0.010, reach + 0.030), (-0.010, reach + 0.028), (-0.023, reach + 0.010)]
            _cut(ctx, hand, h, skin, gap * 0.6, a, seed + s + 3)
            _cut(ctx, _limb(reach - 0.040, 0.029, 0.024, s + 2), h, c, gap, a, seed + s + 2)
        sheet('shoulder', up, _limb(BONES['upper'], 0.036, 0.029, s + 1), c, s + 1)
        if side:
            _pin(ctx, j['back_elbow'], pin, lamp, one is not None)

    ctx.save()
    ctx.translate(x, y); ctx.scale(face, 1)
    if rods:
        for at, foot in (('hand', 0.24), ('neck', -0.20)):     # behind the figure, as they are held to its back
            C.line(ctx, [j[at], (j[at][0] + foot * h, rods)], col['rod'], max(2.0, 0.010 * h))
    arm('back_', far(col['coat']), far(col['skin']))
    leg('back_', far(col['legs']), far(col['boots']))
    leg('', col['legs'], col['boots'])
    # the trunk: the head goes under the scarf, the coat over the legs
    diamonds = [[(cx, cy - 0.016), (cx + 0.013, cy), (cx, cy + 0.016), (cx - 0.013, cy)]
                for cx, cy in ((0.036, -0.235), (0.044, -0.185), (0.040, -0.135), (-0.060, 0.012), (0.076, 0.012))]
    sheet('neck', -p['lean'] - p['head'], _HEAD, col['skin'], 21, holes=() if one is None else [_ring(0.036, -0.094, 0.008)])
    with C.at(ctx, *j['neck'], rot=lean + math.radians(p['head'])):
        a = lean + math.radians(p['head'])
        if one is None:
            C.circle(ctx, 0.036 * h, -0.092 * h, 0.0075 * h, _col('ink'))
            C.circle(ctx, 0.030 * h, -0.056 * h, 0.012 * h, C.alpha(_col('primary'), 0.55))
            _cut(ctx, _HAIR, h, col['hair'], gap * 0.4, a, seed + 22)
        _cut(ctx, _HAT, h, col['hat'], gap * 0.7, a, seed + 23,
             () if one is None else [_ring(cx, -0.178, 0.009) for cx in (-0.034, -0.004, 0.026)])
        if one is None:
            _cut(ctx, _BAND, h, col['coat'], gap * 0.2, a, seed + 24)
    sheet('hip', -p['lean'], _COAT, col['coat'], 20, 1.2, () if one is None else diamonds)
    if one is None:
        with C.at(ctx, *j['hip'], rot=lean):
            for cy in (-0.205, -0.150, -0.095):
                C.circle(ctx, 0.050 * h, cy * h, 0.0085 * h, col['hat'])
            _cut(ctx, _SCARF, h, col['hat'], gap * 0.7, lean, seed + 25)
    arm('', col['coat'], col['skin'])
    for at in (('hip', 'shoulder', 'elbow') if one is None else ('shoulder', 'elbow')):
        _pin(ctx, j[at], pin, lamp, one is not None)
    ctx.restore()
    return joints(h, p, x, y, face)


def _ring(cx, cy, r, n=9):
    return [(cx + r * math.cos(C.TAU * i / n), cy + r * math.sin(C.TAU * i / n)) for i in range(n)]


def lit_cloth(ctx, box=None, glow='glow', edge='primary', dusk='night', x=0.5, y=0.45):
    """the screen of a shadow theatre: a cloth lit from behind, bright in the middle and deep at its edges, its weave showing"""
    bx, by, w, h = box or (0, 0, C.W, C.H)
    glow, edge, dusk = (_col(c) for c in (glow, edge, dusk))
    with C.clip(ctx, lambda: ctx.rectangle(bx, by, w, h)):
        ctx.save()
        ctx.translate(bx + w * x, by + h * y); ctx.scale(1, h / w * 1.25)
        g = cairo.RadialGradient(0, 0, w * 0.03, 0, 0, w * 0.68)
        for at, c in ((0, C.shade(glow, 0.45)), (0.3, glow), (0.72, C.mixc(edge, glow, 0.25)), (1, C.mixc(edge, dusk, 0.72))):
            g.add_color_stop_rgba(at, *c[:3], 1)
        ctx.set_source(g); ctx.paint(); ctx.restore()
        ctx.new_path()
        for i in range(int(w / 5) + 1):
            ctx.move_to(bx + i * 5 + 0.5, by); ctx.rel_line_to(0, h)
        ctx.set_line_width(1.4); C.src(ctx, (0.25, 0.1, 0.05, 0.07)); ctx.stroke()
        for i in range(int(h / 5) + 1):
            ctx.move_to(bx, by + i * 5 + 0.5); ctx.rel_line_to(w, 0)
        C.src(ctx, (1, 0.95, 0.8, 0.08)); ctx.stroke()


# ---------------------------------------------------------------- the review sheet
def _hill(pts):
    return lambda c: C.poly(c, pts)


def _page(ctx, k):
    """a pop-up page at k (0 shut .. 1 open): sun, hills, a tree, a house and its door, each on its own fold (1920 x 1080)"""
    S = look.S()
    ctx.set_source(C.lgrad(0, 0, 0, C.H, [(0, S.night), (1, S.wall)])); ctx.paint()
    paper_layer(ctx, lambda c: C.poly(c, [(120, 640), (1800, 640), (1900, 1010), (20, 1010)]), S.paper, 26, seed=60)
    ctx.set_source(C.lgrad(0, 640, 0, 700, [(0, (0.1, 0.06, 0.05, 0.35)), (1, (0.1, 0.06, 0.05, 0))]))      # the gutter of the page
    C.poly(ctx, [(120, 640), (1800, 640), (1824, 730), (96, 730)]); ctx.fill()
    up = lambda i: rise(C.lin(k, i * 0.12, i * 0.12 + 0.4))
    hinge(ctx, lambda c: paper_layer(c, lambda q: q.arc(1330, 640, 330, math.pi, C.TAU), S.accent, 16, seed=61), (900, 640), (1700, 640), up(0))
    hinge(ctx, lambda c: paper_layer(c, _hill([(190, 646), (250, 470), (410, 290), (560, 400), (760, 200), (980, 420), (1130, 350), (1400, 510), (1740, 646)]),
                                     S.soft, 18, seed=62), (190, 646), (1740, 646), up(1))
    hinge(ctx, lambda c: paper_layer(c, _hill([(140, 730), (240, 600), (520, 540), (800, 610), (1100, 560), (1480, 600), (1790, 730)]), S.secondary, 20,
                                     torn=True, seed=63), (140, 730), (1790, 730), up(2))

    for x, y, w_, i in ((300, 150, 330, 0), (1000, 110, 260, 1), (1560, 190, 300, 2)):      # clouds that fold down from a string
        C.line(ctx, [(x + w_ / 2, -10), (x + w_ / 2, y)], C.alpha(S.paper, 0.5), 3)
        hinge(ctx, lambda c, x=x, y=y, w_=w_, i=i: paper_layer(c, _hill([(x, y + 62), (x + w_ * 0.1, y + 22), (x + w_ * 0.28, y + 24), (x + w_ * 0.4, y), (x + w_ * 0.66, y),
              (x + w_ * 0.76, y + 26), (x + w_ * 0.94, y + 30), (x + w_, y + 66), (x + w_ * 0.8, y + 84), (x + w_ * 0.18, y + 82)]), S.paper, 14, seed=76 + i),
              (x, y), (x + w_, y), up(1 + i))

    def tree(c):
        paper_layer(c, _hill([(1378, 860), (1386, 700), (1424, 700), (1434, 860)]), S.wood, 10, seed=64)
        for i, (w_, y_) in enumerate(((190, 730), (156, 620), (116, 520))):
            paper_layer(c, _hill([(1405 - w_, y_), (1405, y_ - 190), (1405 + w_, y_), (1405 + w_ * 0.5, y_ + 16), (1405, y_ - 4), (1405 - w_ * 0.5, y_ + 18)]),
                        S.ok, 12, seed=65 + i)
    hinge(ctx, tree, (1300, 860), (1510, 860), up(3))

    def house(c):
        paper_layer(c, _hill([(748, 520), (750, 372), (812, 370), (814, 540)]), S.wood, 8, seed=71)
        paper_layer(c, _hill([(420, 880), (424, 548), (650, 408), (880, 548), (886, 880)]), S.primary, 22, seed=70)
        paper_layer(c, _hill([(372, 566), (648, 388), (930, 560), (916, 592), (650, 430), (388, 596)]), S.paper, 14, seed=72)
        paper_layer(c, _hill([(700, 720), (700, 620), (812, 618), (814, 720)]), S.glow, 5, seed=73)
        C.line(c, [(757, 622), (757, 718)], S.paper, 8); C.line(c, [(703, 670), (811, 669)], S.paper, 8)
        paper_layer(c, _hill([(500, 880), (500, 660), (624, 660), (624, 880)]), S.ink, 0, seed=74)
        hinge(c, lambda d: (paper_layer(d, _hill([(500, 880), (500, 660), (624, 660), (624, 880)]), S.accent, 8, seed=75),
                            C.circle(d, 604, 776, 7, S.ink)), (500, 660), (500, 880), 1.05 * C.smooth(C.lin(k, 0.86, 1.0)))
    hinge(ctx, house, (420, 880), (886, 880), up(4))


def _moves(ctx, i):
    """the puppet's poses on the review sheet, one a cell (640 x 640)"""
    S = look.S()
    C.rect(ctx, 0, 0, 640, 640, S.bg)
    paper_layer(ctx, _hill([(-40, 560), (180, 552), (420, 562), (700, 550), (700, 700), (-40, 700)]), S.wall, 14, seed=80)
    pose, face, name = MOVES[i]
    puppet(ctx, 320 - 14 * face, 590, 500, pose, face=face, seed=3)
    return name


MOVES = [(REST, 1, 'standing'), (walk(0.0), 1, 'a step'), (walk(0.18), 1, 'passing'), (wave(0.12), 1, 'a wave'), (bow(1.0), 1, 'a bow'), (walk(0.5), -1, 'to the left')]


def _theatre(ctx):
    """a shadow theatre: two puppets on rods before a lit cloth, in the frame of the stage (1920 x 1080)"""
    S = look.S()
    lit_cloth(ctx)
    from . import depth
    depth.blurred(ctx, 5, lambda c: (C.poly(c, [(-60, 1100), (-60, 760), (170, 640), (330, 700), (520, 560), (760, 740), (980, 690), (1220, 780), (1480, 600), (1720, 720), (1990, 610),
                                                (1990, 1100)]), C.fill(c, C.alpha(S.primary, 0.55))))
    paper_layer(ctx, _hill([(-60, 1100), (-60, 965), (400, 952), (900, 966), (1400, 950), (1990, 964), (1990, 1100)]), S.ink, 6, seed=90)
    puppet(ctx, 690, 965, 720, wave(0.1), one='ink', rods=240, cols=dict(pin='glow'), seed=4)
    puppet(ctx, 1290, 965, 660, bow(0.7), one='ink', rods=240, face=-1, cols=dict(pin='glow'), seed=5)
    for side in (0, 1):                                        # the curtains, sheet over sheet
        for i in range(3):
            w_ = 250 - i * 66
            pts = [(-60, -60), (w_, -60), (w_ - 26, 260), (w_ + 14, 520), (w_ - 40, 800), (w_ + 6, 1140), (-60, 1140)]
            paper_layer(ctx, _hill([(C.W - a if side else a, b) for a, b in pts]), C.shade(S.primary, -0.12 - 0.14 * i), 16, seed=91 + i + side * 4)
    teeth = [(-60, -60), (1980, -60)] + [(1980 - i * 85, 150 if i % 2 else 84) for i in range(25)]
    paper_layer(ctx, _hill(teeth), S.primary, 18, seed=99)


OPENING = (0.05, 0.16, 0.29, 0.42, 0.54, 1.0)


def sheet(path, row=None):
    """the review sheet: a pop-up page opening, the puppet's poses, the shadow theatre. row = only that one (0, 1, 2)"""
    from . import styles
    pad, cw = 10, 620
    n = 3
    ph = int(cw * 9 / 16)
    blocks = [2 * (ph + 40 + pad), 2 * (cw + 40 + pad), int((n * (cw + pad) - pad) * 9 / 16) + 40 + pad]
    show = range(3) if row is None else (row,)
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, n * (cw + pad) + pad, sum(blocks[r] for r in show) + pad)
    ctx = cairo.Context(sf)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    top = pad

    def cell(x0, y0, w_, h_, scale, draw, name):
        ctx.save(); ctx.rectangle(x0, y0, w_, h_); ctx.clip(); ctx.translate(x0, y0); ctx.scale(scale, scale)
        said = draw(ctx); ctx.restore()
        C.text(ctx, name or said, x0 + 4, y0 + h_ + 26, 15, (0.9, 0.9, 0.9, 1), 'mono', 'l')
    for r in show:
        if r == 2:
            w_ = n * (cw + pad) - pad
            cell(pad, top, w_, int(w_ * 9 / 16), w_ / C.W, _theatre, 'puppets in one colour on rods, a cloth lit from behind')
        for i in range(6) if r < 2 else ():
            x0 = pad + (i % n) * (cw + pad)
            if r == 0:
                cell(x0, top + (i // n) * (ph + 40 + pad), cw, ph, cw / C.W, lambda c, k=OPENING[i]: _page(c, k), f'the page opens: {OPENING[i]:.0%}')
            else:
                cell(x0, top + (i // n) * (cw + 40 + pad), cw, cw, cw / 640, lambda c, i=i: _moves(c, i), '')
        top += blocks[r]
    return styles._save(sf, path)


if __name__ == '__main__':
    import argparse
    from . import style, styles
    ap = argparse.ArgumentParser(description='the review sheet of the paper folds and the card puppet')
    ap.add_argument('png')
    ap.add_argument('--row', type=int, choices=(0, 1, 2), help='only the pop-up page (0), the poses (1) or the shadow theatre (2)')
    a = ap.parse_args()
    style.load(styles.brand_of('paper-diorama'))
    print(sheet(a.png, a.row))
