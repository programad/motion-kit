"""The street and the everyday things of "There's a Goat on My Car": a car, a house, a tree, a meadow, the sun and
its clouds, and what a man carries to work (a phone, a mug, a calendar, a badge, a briefcase, a report).

Flat vector, no outlines (see shade.py for how a shape gets its form). Every prop is drawn in its own units and
scaled by s; x, y is its centre or the middle of its base, as each one says. Every prop tells the safe check where
it is (log_box), and any label on it is set with text_box, so it is centred and padded by construction.
A prop never dances: it may turn, sway or be carried, on its own time.
"""
import math, random
import cairo
from motionkit.core import *
from draw import *
from shade import *

INK = hexc('1E1B2E')
PAPER = hexc('FFFDF6')
GLASS = hexc('BFE6FF')
GOLD = hexc('FFC93C')
STEEL = hexc('B9B6C8')
WOOD = hexc('9B6B43')


def _open(ctx, x, y, k, rot=0.0, flip=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(max(k, 1e-4) * flip, max(k, 1e-4))


def car(ctx, x, y, s, col=hexc('4FA3FF'), t=0.0, roll=0.0):
    """a small round car seen from the side, facing right. x, y = its middle; s = its length. roll turns the wheels."""
    if s < 1:
        return
    _open(ctx, x, y, s / 300)
    log_box(ctx, -156, -100, 312, 200, 'car')
    ground(ctx, 0, 98, 170)
    body = P('M -150 40 C -152 10 -140 -8 -112 -14 C -92 -62 -58 -96 -8 -98 C 46 -100 80 -70 100 -20 '
             'C 128 -16 150 -4 152 22 L 152 44 C 152 56 144 62 132 62 L -134 62 C -146 62 -150 54 -150 40 Z')
    form(ctx, body, col, 7)
    with clipped(ctx, body):
        ctx.new_path(); ctx.rectangle(-160, 34, 320, 40); src(ctx, tone(col, -0.22)); ctx.fill()      # the sill
        for wx in (-88, 88):                                                                          # wheel arches
            circle(ctx, wx, 62, 46, tone(col, -0.5))
        ctx.new_path(); ctx.move_to(-150, 6); ctx.curve_to(-60, -6, 60, -6, 152, 8); ctx.line_to(152, 14)
        ctx.curve_to(60, 0, -60, 0, -150, 12); ctx.close_path(); src(ctx, (1, 1, 1, 0.28)); ctx.fill()  # the shoulder line
    for win in (P('M -86 -20 C -74 -52 -52 -78 -14 -82 L -14 -20 Z'), P('M 0 -82 C 40 -80 64 -56 80 -20 L 0 -20 Z')):
        paint(ctx, win, tone(GLASS, -0.1)); gleam(ctx, win, 0.4, -0.6, 0.35, 0.2)
    strand(ctx, [(-7, -14), (-7, 34)], 2.5, alpha(tone(col, -0.6), 0.5))                                # the door's edge
    fill_rrect(ctx, 8, -8, 22, 7, 3.5, tone(col, -0.4))                                               # handle
    paint(ctx, P('M 66 -30 C 80 -34 90 -28 88 -18 L 70 -18 Z'), tone(col, -0.3))                       # mirror
    paint(ctx, P('M 132 -6 C 146 -4 152 6 152 18 L 134 18 C 130 10 130 2 132 -6 Z'), hexc('FFF3B0'))  # headlight
    paint(ctx, P('M -146 0 C -150 6 -151 14 -150 22 L -138 22 C -138 14 -140 6 -146 0 Z'), hexc('FF4D5E'))
    fill_rrect(ctx, 126, 40, 32, 14, 7, STEEL); fill_rrect(ctx, -158, 40, 28, 14, 7, STEEL)           # bumpers
    for wx in (-88, 88):
        circle(ctx, wx, 62, 37, hexc('23202E'))
        ball(ctx, wx, 62, 22, hexc('D8D5E4'), 0.25)
        ctx.save(); ctx.translate(wx, 62); ctx.rotate(roll)
        for i in range(5):
            a = i * 2 * math.pi / 5
            strand(ctx, [(0, 0), (17 * math.cos(a), 17 * math.sin(a))], 4.5, hexc('8E8AA3'))
        ctx.restore()
        circle(ctx, wx, 62, 6.5, hexc('6E6A85'))
    ctx.restore()


def phone(ctx, x, y, s, t=0.0, screen=hexc('101322'), draw_screen=None, rot=0.0):
    """a phone, upright. x, y = its middle, s = its height. draw_screen(ctx) draws inside the glass (units of 600 high:
    the glass is x -146..146, y -286..286)."""
    if s < 1:
        return
    _open(ctx, x, y, s / 600, rot)
    log_box(ctx, -164, -300, 328, 600, 'phone')
    ground(ctx, 0, 320, 200, 0.3)
    fill_rrect(ctx, -166, -180, 8, 54, 4, hexc('1B1926')); fill_rrect(ctx, -166, -110, 8, 54, 4, hexc('1B1926'))
    fill_rrect(ctx, 158, -150, 8, 86, 4, hexc('1B1926'))                                  # the side keys
    body = rr(-160, -300, 320, 600, 54)
    form(ctx, body, hexc('2E2A40'), 6, 0.2)
    glass = rr(-146, -286, 292, 572, 42)
    paint(ctx, glass, screen)
    if draw_screen:
        with clipped(ctx, glass):
            draw_screen(ctx)
    fill_rrect(ctx, -46, -276, 92, 24, 12, hexc('0B0A12')); circle(ctx, 28, -264, 5, hexc('2B3A66'))   # the camera island
    fill_rrect(ctx, -50, 268, 100, 6, 3, (1, 1, 1, 0.5))
    gleam(ctx, glass, 0.07, -0.5, 0.28, 0.3, 2)
    ctx.restore()


def stamp(ctx, word, x, y, size, t, hit, col=hexc('FF3B4E'), rot=-0.2):
    """a rubber stamp's mark landing on `hit`: a plate with clipped corners, a stitched inner line, the word between
    two stars. The plate is sized to the word (0.9 cap heights of padding)."""
    k = lin(t, hit - 0.3, hit)
    if k <= 0:
        return
    sc = mix(2.2, 1.0, out_cubic(k))
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(max(sc, 1e-3), max(sc, 1e-3))
    tw = text_w(word, size, 'wide')
    w, h = tw + size * 3.3, size * 2.3
    c = size * 0.34
    plate = rpoly([(-w / 2 + c, -h / 2), (w / 2 - c, -h / 2), (w / 2, -h / 2 + c), (w / 2, h / 2 - c), (w / 2 - c, h / 2),
                   (-w / 2 + c, h / 2), (-w / 2, h / 2 - c), (-w / 2, -h / 2 + c)], size * 0.08)
    g = size * 0.2
    inner = rpoly([(-w / 2 + c + g * 0.4, -h / 2 + g), (w / 2 - c - g * 0.4, -h / 2 + g), (w / 2 - g, -h / 2 + c + g * 0.4),
                   (w / 2 - g, h / 2 - c - g * 0.4), (w / 2 - c - g * 0.4, h / 2 - g), (-w / 2 + c + g * 0.4, h / 2 - g),
                   (-w / 2 + g, h / 2 - c - g * 0.4), (-w / 2 + g, -h / 2 + c + g * 0.4)], size * 0.06)
    def draw():
        log_box(ctx, -w / 2, -h / 2, w, h, 'stamp')
        ctx.save(); ctx.translate(size * 0.07, size * 0.1); paint(ctx, plate, (0, 0, 0, 0.25)); ctx.restore()
        form(ctx, plate, col, size * 0.07, 0.12)
        curve(ctx, inner, size * 0.05, (1, 1, 1, 0.75), [size * 0.22, size * 0.16])
        for sgn in (-1, 1):
            star(ctx, sgn * (tw / 2 + size * 0.72), 0, size * 0.3, size * 0.13, (1, 1, 1, 0.9))
        text(ctx, word, 0, size / 2, size, WHITE, 'wide')
    group(ctx, draw, min(1, k * 2) * 0.97)
    ctx.restore()


def badge_id(ctx, x, y, s, rot=0.0, name='EMPLOYEE', col=hexc('4FA3FF'), who=None):
    """a staff badge on its lanyard: strap, clip, a card with a header band, a picture window, a name plate and a bar
    code. The picture is who(ctx, cx, cy, size); without one the window holds a plain round mark. x, y = the
    card's middle."""
    if s < 1:
        return
    _open(ctx, x, y, s / 300, rot)
    log_box(ctx, -112, -230, 224, 384, 'badge')
    for sgn in (-1, 1):                                                         # the strap, two bands meeting at the clip
        paint(ctx, P(f'M {sgn * 6} -170 L {sgn * 22} -170 L {sgn * 60} -330 L {sgn * 40} -330 Z'), tone(col, -0.1 if sgn == 1 else 0.1))
    form(ctx, rr(-20, -188, 40, 34, 8), STEEL, 3)
    fill_rrect(ctx, -11, -162, 22, 22, 5, tone(STEEL, -0.3))
    card = rr(-110, -150, 220, 300, 22)
    ctx.save(); ctx.translate(5, 8); paint(ctx, card, (0, 0, 0, 0.2)); ctx.restore()
    form(ctx, card, WHITE, 4, 0.05)
    with clipped(ctx, card):
        ctx.new_path(); ctx.rectangle(-110, -150, 220, 74); ctx.set_source(lgrad(-110, -150, 110, -76, [(0, tone(col, 0.2)), (1, tone(col, -0.15))])); ctx.fill()
        paint(ctx, P('M 30 -150 L 110 -150 L 110 -76 L 80 -76 Z'), (1, 1, 1, 0.14))
    fill_rrect(ctx, -22, -140, 44, 12, 6, alpha(tone(col, -0.6), 0.55))          # the slot the clip goes through
    text_box(ctx, 'STAFF', -110, -122, 220, 44, 20, WHITE, 'wide', pad=0.5)
    win = rr(-52, -62, 104, 100, 16)
    paint(ctx, win, hexc('ECE9F6')); lo_edge(ctx, win, 3, (0, 0, 0, 0.1))
    if who:
        who(ctx, 0, -12, 76)
    else:
        ball(ctx, 0, -10, 30, tone(col, -0.1))
    text_box(ctx, name, -100, 46, 200, 52, 26, INK, 'text')
    rng = random.Random(4)
    xx = -70
    while xx < 68:                                                              # bar code
        bw = rng.choice((2, 3, 5))
        ctx.new_path(); ctx.rectangle(xx, 106, bw, 26); src(ctx, hexc('3A3550')); ctx.fill(); xx += bw + rng.choice((2, 3, 4))
    ctx.restore()


def house(ctx, x, y, s, col=hexc('FF9EC4'), roof=hexc('8C6BFF'), light=0.0, door=0.0):
    """a small house: weatherboard walls, a shingled roof with eaves, a chimney, two framed windows, a panelled door
    on a step, bushes. x, y = the middle of its base; light 0..1 lights the windows; door 0..1 opens the door."""
    if s < 1:
        return
    _open(ctx, x, y, s / 400)
    log_box(ctx, -230, -424, 460, 430, 'house')
    ground(ctx, 0, 6, 270)
    ch = rr(88, -404, 54, 130, 4)                                                # chimney, behind the roof
    form(ctx, ch, tone(roof, -0.25), 3)
    form(ctx, rr(80, -414, 70, 18, 5), tone(roof, -0.4), 2)
    walls = rr(-180, -262, 360, 262, 8)
    lit(ctx, walls, col, 0.1)
    with clipped(ctx, walls):
        for i in range(10):                                                      # weatherboards
            ctx.new_path(); ctx.rectangle(-180, -262 + i * 27, 360, 3); src(ctx, alpha(tone(col, -0.5), 0.22)); ctx.fill()
        ctx.new_path(); ctx.rectangle(-180, -262, 360, 34); ctx.set_source(lgrad(0, -262, 0, -228, [(0, (0, 0, 0, 0.28)), (1, (0, 0, 0, 0))])); ctx.fill()
        ctx.new_path(); ctx.rectangle(-180, -16, 360, 16); src(ctx, tone(col, -0.45)); ctx.fill()     # the footing
    rf = rpoly([(0, -426), (232, -246), (-232, -246)], [10, 14, 14])
    lit(ctx, rf, roof, 0.14)
    with clipped(ctx, rf):
        for row in range(8):                                                     # shingles
            yy = -410 + row * 24
            for i in range(-10, 11):
                xx = i * 46 + (23 if row % 2 else 0)
                ctx.new_path(); ctx.arc(xx, yy, 24, 0.15, math.pi - 0.15); ctx.set_line_width(4); src(ctx, alpha(tone(roof, -0.5), 0.35)); ctx.stroke()
        paint(ctx, P('M 0 -426 L 232 -246 L 180 -246 Z'), (0, 0, 0, 0.12))
    fill_rrect(ctx, -236, -252, 472, 14, 7, tone(roof, -0.3))                    # the eaves
    for wx in (-124, 56):
        frame = rr(wx - 8, -208, 86, 90, 8)
        form(ctx, frame, WHITE, 3, 0.04)
        pane = rr(wx, -200, 70, 70, 4)
        paint(ctx, pane, mixc(tone(GLASS, -0.12), hexc('FFE27A'), light))
        if light < 0.5:
            gleam(ctx, pane, 0.35, -0.6, 0.3, 0.22, 1)
        ctx.new_path(); ctx.rectangle(wx + 32, -200, 6, 70); ctx.rectangle(wx, -168, 70, 6); src(ctx, WHITE); ctx.fill()
        fill_rrect(ctx, wx - 14, -124, 98, 12, 4, tone(WHITE, -0.12))            # the sill
    dc = tone(col, -0.42)
    form(ctx, rr(-50, -164, 100, 164, (10, 10, 0, 0)), WHITE, 3, 0.04)           # door frame
    if door > 0:
        ctx.new_path(); ctx.rectangle(-40, -154, 80, 154); ctx.set_source(lgrad(0, -154, 0, 0, [(0, hexc('FFFBE0')), (1, hexc('FFE08A'))])); ctx.fill()
    lw = 80 * (1 - 0.85 * door)
    if lw > 2:
        leaf = rr(-40, -154, lw, 154, 3)
        lit(ctx, leaf, dc, 0.12)
        for py in (-140, -70):
            fill_rrect(ctx, -40 + lw * 0.16, py, lw * 0.68, 56, 4, tone(dc, -0.18))
            fill_rrect(ctx, -40 + lw * 0.16, py, lw * 0.68, 5, 2, tone(dc, -0.4))
        ball(ctx, -40 + lw * 0.84, -72, 6, GOLD, 0.4)
    form(ctx, rr(-64, -8, 128, 12, 4), hexc('C9C3DD'), 2)                        # the step
    for bx, bs in ((-170, 1.0), (176, 0.8)):
        bush = blob([(bx - 50 * bs, 0), (bx - 56 * bs, -34 * bs), (bx - 22 * bs, -62 * bs), (bx + 18 * bs, -66 * bs), (bx + 54 * bs, -36 * bs), (bx + 50 * bs, 0)], 1.0)
        lit(ctx, bush, hexc('4FB85F'), 0.2)
        with clipped(ctx, bush):
            circle(ctx, bx - 16 * bs, -44 * bs, 20 * bs, (1, 1, 1, 0.16)); circle(ctx, bx + 26 * bs, -12 * bs, 30 * bs, (0, 0, 0, 0.1))
    ctx.restore()


def doc(ctx, x, y, s, rot=0.0, col=WHITE, name=None, accent=hexc('4FA3FF')):
    """a sheet of paper with its corner folded, a heading and lines of writing; name sets a file name under it.
    x, y = its middle, s = its height."""
    if s < 1:
        return
    _open(ctx, x, y, s / 100, rot)
    log_box(ctx, -40, -52, 78, 102, 'doc')
    sheet = P('M -34 -52 L 18 -52 L 38 -32 L 38 42 C 38 46 34 50 30 50 L -34 50 C -38 50 -40 46 -40 42 L -40 -46 C -40 -50 -38 -52 -34 -52 Z')
    ctx.save(); ctx.translate(2.5, 3); paint(ctx, sheet, (0, 0, 0, 0.16)); ctx.restore()
    lit(ctx, sheet, col, 0.04)
    paint(ctx, P('M 18 -52 L 38 -32 L 22 -32 C 20 -32 18 -34 18 -36 Z'), tone(col, -0.16))
    fill_rrect(ctx, -30, -40, 34, 7, 3.5, accent)
    for i in range(5):
        fill_rrect(ctx, -30, -24 + i * 13, 58 - (i % 2) * 18 - (10 if i == 4 else 0), 5.5, 2.75, hexc('C9C3D9'))
    if name:
        pill(ctx, name, 0, 66, 11, WHITE, alpha(INK, 0.6), 'text', 0.7, 0.5)
    ctx.restore()


def cal_card(ctx, x, y, s, day='MON', num='8', col=hexc('FF3B4E'), rot=0.0):
    """a tear-off calendar: a block of pages on two rings, the day on a coloured band, the date below, a corner
    curling up. x, y = its middle, s = its width."""
    if s < 1:
        return
    _open(ctx, x, y, s / 200, rot)
    log_box(ctx, -100, -122, 200, 240, 'calendar')
    drop(ctx, -100, -110, 200, 220, 20, 0.22, 10)
    for i in (2, 1):                                                             # the pages under this one
        paint(ctx, rr(-100 + i * 3, -110 + i * 5, 200 - i * 6, 220, 20), tone(WHITE, -0.07 * i))
    page = P('M -80 -110 L 80 -110 C 92 -110 100 -102 100 -90 L 100 74 L 64 110 L -80 110 C -92 110 -100 102 -100 90 L -100 -90 C -100 -102 -92 -110 -80 -110 Z')
    lit(ctx, page, WHITE, 0.04)
    with clipped(ctx, page):
        ctx.new_path(); ctx.rectangle(-100, -110, 200, 62); ctx.set_source(lgrad(-100, -110, 100, -48, [(0, tone(col, 0.16)), (1, tone(col, -0.12))])); ctx.fill()
    paint(ctx, P('M 100 74 L 64 110 L 70 84 C 72 78 78 74 84 74 Z'), tone(WHITE, -0.16))     # the curl
    text_box(ctx, day, -100, -104, 200, 56, 26, WHITE, 'text')
    text_box(ctx, num, -100, -48, 200, 158, 100, INK, 'wide', pad=0.3)
    for rx in (-52, 52):                                                         # rings
        circle(ctx, rx, -96, 8, tone(col, -0.5))
        curve(ctx, P(f'M {rx} -96 C {rx - 12} -112 {rx - 8} -130 {rx + 3} -124'), 6, STEEL)
    ctx.restore()


def sun(ctx, x, y, r, t):
    """the sun: a disc with long and short rays that turn slowly"""
    log_box(ctx, x - r, y - r, 2 * r, 2 * r, 'sun')
    ctx.set_source(rgrad(x, y, r * 3, [(0, hexc('FFE27A', 0.45)), (1, hexc('FFE27A', 0))])); ctx.new_path(); ctx.arc(x, y, r * 3, 0, 7); ctx.fill()
    for i in range(14):
        a = t * 0.25 + i * 2 * math.pi / 14
        r0, r1 = r * 1.22, r * (2.1 if i % 2 == 0 else 1.7)
        ctx.save(); ctx.translate(x, y); ctx.rotate(a)
        w0 = r * 0.13
        paint(ctx, P(f'M {r0} {-w0} C {r0 + (r1 - r0) * 0.5} {-w0} {r1} {-w0 * 0.3} {r1} 0 C {r1} {w0 * 0.3} {r0 + (r1 - r0) * 0.5} {w0} {r0} {w0} C {r0 - w0} {w0} {r0 - w0} {-w0} {r0} {-w0} Z'), hexc('FFD23F', 0.85))
        ctx.restore()
    ball(ctx, x, y, r, hexc('FFD23F'), 0.25)
    circle(ctx, x, y, r * 0.78, hexc('FFE78A', 0.55))


def tree(ctx, x, y, s, col=hexc('5CC46A')):
    """a tree: a trunk that flares at the root and forks, a crown built of leaf masses in three tones.
    x, y = the foot of the trunk."""
    if s < 1:
        return
    _open(ctx, x, y, s / 300)
    log_box(ctx, -150, -300, 300, 300, 'tree')
    ground(ctx, 0, 2, 100)
    trunk = P('M -34 0 C -18 -8 -16 -60 -18 -150 L -60 -196 L -48 -206 L -10 -170 L 0 -210 L 14 -206 L 12 -160 L 52 -190 L 62 -178 L 18 -138 C 16 -60 18 -8 34 0 Z')
    lit(ctx, trunk, WOOD, 0.14)
    crown = both(ell(0, -216, 104), ell(-78, -172, 72), ell(80, -170, 70), ell(-36, -260, 62), ell(46, -262, 58))
    lit(ctx, crown, col, 0.16)
    with clipped(ctx, crown):
        for cx, cy, rr_, c in ((-52, -250, 46, tone(col, 0.25)), (20, -240, 54, tone(col, 0.16)), (-90, -190, 34, tone(col, 0.18)),
                               (70, -150, 56, tone(col, -0.2)), (-10, -150, 70, tone(col, -0.14)), (96, -210, 30, tone(col, -0.1))):
            circle(ctx, cx, cy, rr_, c)
        for i in range(14):
            a = i * 2.4
            circle(ctx, 80 * math.cos(a) * (0.4 + 0.6 * ((i * 37) % 10) / 10), -210 + 80 * math.sin(a), 5, (1, 1, 1, 0.2))
    ctx.restore()


def mug(ctx, x, y, s, t=0.0, label='MON', col=WHITE, ink=hexc('FF2BD6'), hot=True):
    """a coffee mug: a tapering body, a rim, the coffee inside, a handle with thickness, steam. Its label is set in
    the body's own box (centred, padded). x, y = the middle of its base, s = its height."""
    if s < 1:
        return
    _open(ctx, x, y, s / 170)
    log_box(ctx, -76, -176, 190, 180, 'mug')
    ground(ctx, 8, 2, 92)
    h = P('M 62 -128 C 132 -134 134 -36 58 -34')
    curve(ctx, h, 22, tone(col, -0.14)); curve(ctx, h, 9, tone(col, 0.02))
    body = P('M -72 -160 L 72 -160 L 64 -22 C 62 -6 52 0 38 0 L -38 0 C -52 0 -62 -6 -64 -22 Z')
    body(ctx); ctx.set_source(lgrad(-72, 0, 72, 0, [(0, tone(col, -0.08)), (0.22, tone(col, 0.04)), (0.7, tone(col, -0.06)), (1, tone(col, -0.24))])); ctx.fill()
    text_box(ctx, label, -58, -128, 116, 104, 38, ink, 'wide', pad=0.35)
    with clipped(ctx, body):
        shine(ctx, -48, -86, 10, 96, 0.03, 0.5)
    ellipse(ctx, 0, -160, 72, 15, tone(col, -0.05))
    ellipse(ctx, 0, -159, 62, 11, hexc('5A3320'))
    ctx.save(); ctx.new_path(); ctx.save(); ctx.translate(0, -159); ctx.scale(62, 11); ctx.arc(0, 0, 1, 0, 7); ctx.restore(); ctx.clip()
    ellipse(ctx, -14, -164, 40, 7, hexc('8A5636')); ctx.restore()
    if hot:
        steam(ctx, 0, -172, 78, t, 3, (1, 1, 1, 0.65))
    ctx.restore()


def wall_clock(ctx, x, y, r, hours, col=hexc('3B2E6E'), accent=hexc('FF2BD6'), second=None):
    """a wall clock: a rim, a face with ticks and four numerals, tapered hands. hours = the time as a number
    (8.5 = half past eight). x, y = its middle, r = its radius to the outside of the rim."""
    log_box(ctx, x - r, y - r, 2 * r, 2 * r, 'clock')
    soft_shadow(ctx, x + r * 0.05, y + r * 1.02, r * 0.8, r * 0.08, 0.25)
    ball(ctx, x, y, r, col, 0.3)
    circle(ctx, x, y, r * 0.9, tone(col, -0.35))
    face = ell(x, y, r * 0.86)
    face(ctx); ctx.set_source(rgrad(x - r * 0.2, y - r * 0.25, r * 1.1, [(0, WHITE), (1, hexc('E9E5F4'))])); ctx.fill()
    for i in range(60):
        a = i / 60 * 2 * math.pi
        big = i % 5 == 0
        r0 = r * (0.7 if big else 0.76)
        strand(ctx, [(x + math.sin(a) * r0, y - math.cos(a) * r0), (x + math.sin(a) * r * 0.8, y - math.cos(a) * r * 0.8)],
             r * (0.022 if big else 0.008), INK if big else hexc('A7A2BD'))
    for n, a in (('12', 0), ('3', math.pi / 2), ('6', math.pi), ('9', 3 * math.pi / 2)):
        text(ctx, n, x + math.sin(a) * r * 0.56, y - math.cos(a) * r * 0.56 + r * 0.055, r * 0.11, INK, 'wide')
    def hand(ang, ln, w, c):
        ctx.save(); ctx.translate(x, y); ctx.rotate(ang)
        ctx.translate(r * 0.012, r * 0.02); paint(ctx, P(f'M {-w} {r * 0.12} L {-w * 0.45} {-ln} L {w * 0.45} {-ln} L {w} {r * 0.12} Z'), (0, 0, 0, 0.18))
        ctx.translate(-r * 0.012, -r * 0.02); paint(ctx, P(f'M {-w} {r * 0.12} L {-w * 0.45} {-ln} C {-w * 0.45} {-ln - w} {w * 0.45} {-ln - w} {w * 0.45} {-ln} L {w} {r * 0.12} Z'), c)
        ctx.restore()
    hand(hours / 12 * 2 * math.pi, r * 0.42, r * 0.04, INK)
    hand((hours % 1) * 2 * math.pi, r * 0.66, r * 0.028, INK)
    if second is not None:
        ctx.save(); ctx.translate(x, y); ctx.rotate(second * 2 * math.pi)
        strand(ctx, [(0, r * 0.16), (0, -r * 0.7)], r * 0.012, accent); ctx.restore()
    ball(ctx, x, y, r * 0.055, accent, 0.3)
    gleam(ctx, face, 0.16, -0.6, 0.22, 0.16, 2)


def briefcase(ctx, x, y, s, col=hexc('6B3E26')):
    """a lawyer's briefcase: a handle with thickness, a leather body with a lid line, stitched edges, brass corners
    and two clasps. x, y = the middle of its base, s = its width."""
    if s < 1:
        return
    _open(ctx, x, y, s / 220)
    log_box(ctx, -110, -178, 220, 180, 'briefcase')
    ground(ctx, 0, 2, 118)
    h = P('M -36 -140 C -36 -182 36 -182 36 -140')
    curve(ctx, h, 15, tone(col, -0.3)); curve(ctx, h, 6, tone(col, 0.1))
    for sgn in (-1, 1):
        fill_rrect(ctx, sgn * 36 - 10, -148, 20, 14, 4, GOLD)
    body = rr(-110, -140, 220, 140, 16)
    form(ctx, body, col, 6, 0.16)
    with clipped(ctx, body):
        ctx.new_path(); ctx.rectangle(-110, -140, 220, 46); src(ctx, tone(col, 0.1)); ctx.fill()        # the lid
        ctx.new_path(); ctx.rectangle(-110, -96, 220, 4); src(ctx, alpha(tone(col, -0.6), 0.6)); ctx.fill()
        for cx_, cy_ in ((-110, -140), (110, -140), (-110, 0), (110, 0)):                               # brass corners
            circle(ctx, cx_, cy_, 28, tone(GOLD, -0.1))
    stitches(ctx, rr(-98, -128, 196, 116, 9), alpha(tone(col, 0.6), 0.7), 2.4, (8, 7))
    for sgn in (-1, 1):                                                          # clasps
        cl = rr(sgn * 58 - 13, -108, 26, 30, 5)
        form(ctx, cl, GOLD, 3, 0.2); fill_rrect(ctx, sgn * 58 - 5, -92, 10, 9, 3, tone(GOLD, -0.5))
    ctx.restore()


def bunting(ctx, x0, x1, y, sag=60, n=16, cols=None, t=0.0):
    """a string of flags that hangs between two points and stirs a little"""
    cols = cols or [hexc('FF2BD6'), hexc('00E5FF'), hexc('FFD23F'), hexc('B6FF3B')]
    pt = lambda u: (x0 + (x1 - x0) * u, y + sag * 4 * u * (1 - u))
    strand(ctx, [pt(i / 40) for i in range(41)], 5, hexc('FFFFFF', 0.8))
    wdt = (x1 - x0) / n
    for i in range(n):
        ax, ay = pt((i + 0.12) / n); bx, by = pt((i + 0.88) / n)
        mx, my = (ax + bx) / 2 + 8 * math.sin(t * 1.7 + i * 1.3), (ay + by) / 2 + wdt * 1.05
        c = cols[i % len(cols)]
        ctx.new_path(); ctx.move_to(ax, ay); ctx.line_to(bx, by); ctx.line_to(mx, my); ctx.close_path(); src(ctx, c); ctx.fill()
        ctx.new_path(); ctx.move_to((ax + bx) / 2, (ay + by) / 2); ctx.line_to(bx, by); ctx.line_to(mx, my); ctx.close_path(); src(ctx, tone(c, -0.22)); ctx.fill()


def disco_ball(ctx, x, y, r, t=0.0, cord=True):
    """a mirror ball: rows of small mirrors on a sphere that turns, each catching the light in its turn, with glints.
    x, y = its middle."""
    log_box(ctx, x - r, y - r, 2 * r, 2 * r, 'mirror ball')
    if cord:
        strand(ctx, [(x, y - r - 400), (x, y - r)], 5, hexc('C9C6D8')); fill_rrect(ctx, x - 14, y - r - 10, 28, 16, 6, hexc('8E8AA3'))
    ball(ctx, x, y, r, hexc('5F5A7A'), 0.2)
    rows = 9
    spin = t * 0.7
    glints = []
    with clipped(ctx, ell(x, y, r)):
        for i in range(rows):
            la0 = -math.pi / 2 + i * math.pi / rows; la1 = la0 + math.pi / rows
            n = max(4, int(18 * math.cos((la0 + la1) / 2)))
            for j in range(n):
                lo0 = spin + j * 2 * math.pi / n; lo1 = lo0 + 2 * math.pi / n
                lm = (lo0 + lo1) / 2
                if math.cos(lm) <= 0.02:
                    continue                                                     # the far side
                g = 0.06
                q = [(x + r * math.cos(la) * math.sin(lo), y + r * math.sin(la)) for la, lo in
                     ((la0 + g * 0.3, lo0 + g), (la0 + g * 0.3, lo1 - g), (la1 - g * 0.3, lo1 - g), (la1 - g * 0.3, lo0 + g))]
                nx, ny, nz = math.cos((la0 + la1) / 2) * math.sin(lm), math.sin((la0 + la1) / 2), math.cos((la0 + la1) / 2) * math.cos(lm)
                b = max(0.0, nx * -0.5 + ny * -0.6 + nz * 0.62)
                fl = (math.sin(i * 12.9898 + j * 78.233) * 43758.5453) % 1
                k = b ** 3 * 0.9 + 0.25 * fl
                c = mixc(hexc('6C6790'), WHITE, clamp(k))
                if fl > 0.8:
                    c = mixc(c, [hexc('FF2BD6'), hexc('00E5FF'), hexc('FFD23F')][(i + j) % 3], 0.45)
                ctx.new_path(); ctx.move_to(*q[0])
                for p_ in q[1:]:
                    ctx.line_to(*p_)
                ctx.close_path(); src(ctx, c); ctx.fill()
                if k > 0.8:
                    glints.append(((q[0][0] + q[2][0]) / 2, (q[0][1] + q[2][1]) / 2, k))
    for gx, gy, k in glints[::3][:3]:
        sparkle(ctx, gx, gy, r * 0.22 * k, (1, 1, 1, 0.9), t * 0.5)


def name_badge(ctx, x, y, s, name='Guest', col=hexc('FF3B4E')):
    """a 'HELLO, my name is' sticker; the name is set in its own box. x, y = its middle, s = its width."""
    if s < 1:
        return
    _open(ctx, x, y, s / 340)
    log_box(ctx, -170, -110, 340, 220, 'name badge')
    card = P('M -148 -110 L 148 -110 C 160 -110 170 -100 170 -88 L 170 70 L 130 110 L -148 110 C -160 110 -170 100 -170 88 L -170 -88 C -170 -100 -160 -110 -148 -110 Z')
    ctx.save(); ctx.translate(4, 7); paint(ctx, card, (0, 0, 0, 0.22)); ctx.restore()
    lit(ctx, card, WHITE, 0.03)
    with clipped(ctx, card):
        ctx.new_path(); ctx.rectangle(-170, -110, 340, 84); ctx.set_source(lgrad(-170, -110, 170, -26, [(0, tone(col, 0.14)), (1, tone(col, -0.14))])); ctx.fill()
        ctx.new_path(); ctx.rectangle(-170, 84, 340, 26); src(ctx, col); ctx.fill()
    paint(ctx, P('M 170 70 L 130 110 L 138 82 C 140 76 146 70 152 70 Z'), tone(WHITE, -0.18))
    text_box(ctx, 'HELLO', -170, -110, 340, 54, 32, WHITE, 'wide', pad=0.4)
    text_box(ctx, 'my name is', -170, -58, 340, 30, 15, WHITE, 'text', pad=0.4)
    text_box(ctx, name, -170, -26, 340, 110, 54, INK, 'text', pad=0.85)
    ctx.restore()


def door(ctx, x, y, s, open_k=0.0, col=hexc('7A4BFF'), light=hexc('FFE9A8'), inside=None):
    """a door in its frame: two panels, a knob, a mat; open_k 0..1 swings it and lets the light out.
    x, y = the middle of the threshold, s = its height. inside(ctx) draws what is seen through the doorway, in the
    door's own units (the opening is x -104..104, y -380..0), cut to the opening."""
    if s < 1:
        return
    _open(ctx, x, y, s / 400)
    log_box(ctx, -124, -400, 248, 404, 'door')
    form(ctx, rr(-124, -400, 248, 400, (14, 14, 0, 0)), WHITE, 5, 0.05)
    ctx.new_path(); ctx.rectangle(-104, -380, 208, 380)
    ctx.set_source(lgrad(0, -380, 0, 0, [(0, mixc(hexc('1A1238'), light, clamp(open_k * 4))), (1, mixc(hexc('0B0B16'), tone(light, 0.4), clamp(open_k * 4)))])); ctx.fill()
    if inside is not None and open_k > 0.02:
        with clipped(ctx, rr(-104, -380, 208, 380, 0)):
            ctx.push_group(); inside(ctx); ctx.pop_group_to_source(); ctx.paint_with_alpha(clamp(open_k * 4))
    if open_k > 0.02:
        paint(ctx, P(f'M -104 0 L 104 0 L {104 + 170 * open_k} {70 * open_k} L {-104 - 60 * open_k} {70 * open_k} Z'), alpha(light, 0.45 * open_k))
    lw = 208 * (1 - 0.8 * open_k)
    leaf = rr(-104, -380, lw, 380, 3)
    lit(ctx, leaf, col, 0.12)
    for py, ph in ((-356, 150), (-180, 150)):
        pn = rr(-104 + lw * 0.14, py, lw * 0.72, ph, 6)
        paint(ctx, pn, tone(col, -0.14)); hi_edge(ctx, pn, 4, (0, 0, 0, 0.22)); lo_edge(ctx, pn, 4, (1, 1, 1, 0.2))
    ball(ctx, -104 + lw * 0.88, -190, 11, GOLD, 0.4)
    form(ctx, rr(-140, -6, 280, 14, 5), hexc('8E8AA3'), 2)
    ctx.restore()


def sign(ctx, x, y, s, word='SOLD', col=hexc('FF3B4E'), rot=0.0, post=True):
    """a board on a post, its word set in the board's own box. x, y = the foot of the post (or the board's middle
    when post=False), s = the board's width."""
    if s < 1:
        return
    _open(ctx, x, y, s / 300, rot)
    oy = -250 if post else 0
    log_box(ctx, -150, oy - 62, 300, 124 if not post else 312, 'sign')
    if post:
        ground(ctx, 0, 2, 60)
        form(ctx, rr(-11, -250, 22, 250, 4), WOOD, 3)
    board = rr(-150, oy - 62, 300, 124, 14)
    ctx.save(); ctx.translate(4, 6); paint(ctx, board, (0, 0, 0, 0.22)); ctx.restore()
    form(ctx, board, col, 6)
    curve(ctx, rr(-138, oy - 50, 276, 100, 8), 4, (1, 1, 1, 0.7))
    text_box(ctx, word, -138, oy - 50, 276, 100, 60, WHITE, 'wide', pad=0.45)
    for sgn in (-1, 1):
        ball(ctx, sgn * 126, oy - 38, 5, tone(STEEL, 0.2), 0.4)
    ctx.restore()


def gauge(ctx, x, y, r, v, col, label=None, value=None):
    """a half-round meter: a track, the reading in colour, a needle. v 0..1. Its number and label are set in boxes
    under the arc. x, y = the middle of its base line, r = its radius."""
    log_box(ctx, x - r - 12, y - r - 12, 2 * r + 24, r + 12 + (r * 0.75 if label else 0), 'meter')
    ctx.new_path(); ctx.arc(x, y, r, math.pi, 2 * math.pi); ctx.set_line_width(r * 0.26); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    src(ctx, hexc('FFFFFF', 0.14)); ctx.stroke()
    if v > 0.005:
        ctx.new_path(); ctx.arc(x, y, r, math.pi, math.pi + math.pi * clamp(v)); ctx.set_line_width(r * 0.26); src(ctx, col); ctx.stroke()
    a = math.pi + math.pi * clamp(v)
    strand(ctx, [(x, y), (x + math.cos(a) * r * 0.74, y + math.sin(a) * r * 0.74)], r * 0.07, WHITE)
    ball(ctx, x, y, r * 0.1, WHITE, 0.2)
    if value is not None:
        text_box(ctx, value, x - r, y + r * 0.12, 2 * r, r * 0.5, r * 0.36, WHITE, 'wide', pad=0.2)
    if label:
        text_box(ctx, label, x - r * 1.3, y + r * 0.6, 2.6 * r, r * 0.42, r * 0.3, hexc('A9A6BE'), 'text', pad=0.2)


def cloud(ctx, x, y, s, col=WHITE, drift=0.0):
    """a cloud: five lobes on a flat base, lit from the upper left, the underside in a cool shade.
    x, y = its middle, s = its width. It carries no outline and casts nothing."""
    if s < 1:
        return
    u = s / 100.0
    x += drift
    lobes = [(-30, 6, 17), (-12, -6, 22), (10, -10, 24), (30, 2, 18), (0, 8, 24)]
    shape = both(*[ell(x + lx * u, y + ly * u, lr * u) for lx, ly, lr in lobes], rr(x - 44 * u, y + 4 * u, 88 * u, 20 * u, 10 * u))
    log_box(ctx, x - 48 * u, y - 34 * u, 96 * u, 60 * u, 'cloud')
    with clipped(ctx, shape):
        ctx.set_source(lgrad(x, y - 34 * u, x, y + 26 * u, [(0, col), (0.55, col), (1, mixc(col, hexc('9EC8F0'), 0.5))]))
        ctx.rectangle(x - 50 * u, y - 36 * u, 100 * u, 64 * u); ctx.fill()
        for lx, ly, lr in lobes[:4]:          # each lobe keeps a little of its own roundness
            ctx.set_source(rgrad(x + (lx - 5) * u, y + (ly - 6) * u, lr * 1.1 * u, [(0, hexc('FFFFFF', 0.9)), (1, hexc('FFFFFF', 0))]))
            ctx.new_path(); ctx.arc(x + lx * u, y + ly * u, lr * u, 0, 2 * math.pi); ctx.fill()


MEADOW_MIN = 300                    # px: the shallowest field a tuft is sized for


def meadow(ctx, y, t=0.0, col=hexc('7BE07B'), seed=4):
    """grass from the line y down to the bottom of the picture: a far hill, a near field that deepens toward the
    viewer, tufts and a few flowers. It is ground, so it runs off the sides on purpose (drawn under bleed()). A meadow
    that rises into the picture (y near or below the bottom) comes up as one sheet: its field keeps a depth of its own,
    because a tuft sized by the strip still in sight grows taller than the picture."""
    import random as _r
    with bleed():
        far = mixc(col, hexc('BFF6C8'), 0.45)
        ctx.new_path(); ctx.move_to(-40, y + 30)
        ctx.curve_to(W * 0.25, y - 60, W * 0.45, y + 10, W * 0.62, y - 20); ctx.curve_to(W * 0.8, y - 50, W * 0.95, y - 6, W + 40, y + 10)
        ctx.line_to(W + 40, H + 40); ctx.line_to(-40, H + 40); ctx.close_path(); src(ctx, far); ctx.fill()
        ctx.new_path(); ctx.move_to(-40, y + 26)
        ctx.curve_to(W * 0.3, y - 8, W * 0.6, y + 44, W + 40, y + 4); ctx.line_to(W + 40, H + 40); ctx.line_to(-40, H + 40); ctx.close_path()
        ctx.set_source(lgrad(0, y, 0, H, [(0, tone(col, 0.1)), (1, tone(col, -0.22))])); ctx.fill()
        rng = _r.Random(seed); deep = max(MEADOW_MIN, H - y)
        for i in range(46):
            gx = rng.uniform(0, W); gy = rng.uniform(y + 50, y + deep - 10); k = 0.6 + 0.9 * (gy - y) / deep
            sw = 3 * math.sin(t * 1.3 + i)
            for j in (-1, 0, 1):
                strand(ctx, [(gx + j * 7 * k, gy), (gx + j * 13 * k + sw, gy - (20 + 6 * (j == 0)) * k)], 4.5 * k, tone(col, -0.28 if j else -0.16))
            if i % 6 == 0:
                fc = [hexc('FFFFFF'), hexc('FFE45C'), hexc('FF8AD8')][i // 6 % 3]
                for a in range(5):
                    ctx.new_path(); ctx.arc(gx + 30 * k + math.cos(a * 1.257) * 6 * k, gy - 12 * k + math.sin(a * 1.257) * 6 * k, 4.6 * k, 0, 2 * math.pi); src(ctx, fc); ctx.fill()
                ctx.new_path(); ctx.arc(gx + 30 * k, gy - 12 * k, 3.6 * k, 0, 2 * math.pi); src(ctx, hexc('FFB020')); ctx.fill()
