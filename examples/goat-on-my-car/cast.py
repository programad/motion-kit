"""The cast of "There's a Goat on My Car": one goat that acts, and the few things only this film needs.

Flat vector, no outlines, one light from the upper left (shade.py). The street and the everyday things are in props.py.

  billy      the goat as a character, cut into parts that act: neck, head, jaw, lids, level pupils, ear, tail.
             It has no mouth to talk with: everything is said by the eye and the chewing.
  goat_eyes  the close-up of the bridge: two level pupils
  key_ring, necktie, sandwich, hill, road, horn_waves, munch

    python examples/goat-on-my-car/cast.py out/goat-cast.png     # the review sheet: look at it before any film
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit.core import *
from draw import *
from shade import *

INK = hexc('1E1B2E')
GOLD = hexc('FFC93C')
CREAM = hexc('F7F3EA')
COATS = [hexc('F7F3EA'), hexc('D9B48A'), hexc('8E8A92'), hexc('F2E2C6'), hexc('5B4A44'), hexc('E9D9C9'), hexc('C99A6B'),
         hexc('F7F3EA'), hexc('A9A4AE'), hexc('E8C9A0')]


def _open(ctx, x, y, k, rot=0.0, flip=1):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(max(k, 1e-4) * flip, max(k, 1e-4))


def auto_blink(t, seed=0.0, every=3.7):
    """a slow blink now and then (0 open .. 1 shut), about 0.3 s long: an animal that only stares looks like a prop"""
    ph = (t + seed * 1.37) % every
    return math.sin(math.pi * lin(ph, 0.0, 0.32)) ** 2 if ph < 0.32 else 0.0


def billy(ctx, x, y, s, t=0.0, look=1, nod=0.0, tilt=0.0, chew=0.0, jaw=0.0, lid=None, pupil=0.0, ear=0.0, tail=0.0,
          col=CREAM, hold=None, bell=True, shadow=True, seed=0.0, tag='goat', stride=0.0):
    """the goat, acting. x, y = the ground under its middle; s = its length; look 1 faces right, -1 left.
    nod   the neck's angle (+ lowers the head, - lifts it)      tilt  the head's own angle on the neck
    chew  0..1: the jaw grinds sideways, the beard follows       jaw   0..1: the mouth opens (a bleat)
    lid   None: it blinks by itself; else 0 open .. 1 shut (0.45 is the unimpressed look)
    pupil -1..1: where the level pupil sits in the eye (toward the tail .. toward the nose)
    ear   an extra flick of the ear, in radians                  tail  an extra flick of the tail
    hold(ctx): draws what it has in its mouth, in the mouth's own units (0, 0 = the lips, +x out of the mouth)
    stride 0..1: it trots (the legs swing in diagonal pairs); 0 = it stands"""
    if s < 1:
        return
    _open(ctx, x, y, s / 300, flip=look)
    log_box(ctx, -150, -312, 340, 312, tag)
    if shadow:
        ground(ctx, 10, 2, 140)
    C = col; D = tone(C, -0.16)
    dark = (C[0] + C[1] + C[2]) / 3 < 0.5
    HOOF = hexc('2B2622') if dark else hexc('4A4038')

    sw = stride * 0.6 * math.sin(t * 15 + seed * 2.1)

    def leg(lx, c, ang=0.0):
        ctx.save(); ctx.translate(lx, -92); ctx.rotate(ang); ctx.translate(-lx, 92)
        paint(ctx, P(f'M {lx - 12} -96 L {lx + 12} -96 L {lx + 8} -14 L {lx - 8} -14 Z'), c)
        paint(ctx, P(f'M {lx - 9} -16 L {lx + 9} -16 L {lx + 11} 0 L {lx - 11} 0 Z'), HOOF)
        ctx.restore()
    for lx in (-66, 62):
        leg(lx, tone(C, -0.26), sw if lx < 0 else -sw)
    ctx.save(); ctx.translate(-118, -152); ctx.rotate(tail + 0.10 * math.sin(t * 2.3 + seed))             # the tail
    paint(ctx, P('M 0 2 C -22 2 -32 -24 -18 -34 C -14 -18 -6 -10 6 -8 Z'), D); ctx.restore()
    body = P('M -120 -130 C -128 -182 -60 -198 0 -192 C 70 -196 128 -178 124 -124 C 122 -84 70 -60 0 -62 C -70 -60 -118 -84 -120 -130 Z')
    lit(ctx, body, C, 0.1)
    with clipped(ctx, body):
        for i in range(7):                                                       # fleece under the belly
            circle(ctx, -90 + i * 30, -62, 20, tone(C, -0.14))
        ellipse(ctx, -30, -172, 80, 26, (1, 1, 1, 0.5 if not dark else 0.16), -0.05)
    for lx in (-92, 92):
        leg(lx, D if lx < 0 else tone(C, -0.08), -sw if lx < 0 else sw)
    # ---- neck and head: one pivot at the shoulder, one where the head sits on the neck
    ctx.save(); ctx.translate(112, -176); ctx.rotate(0.12 + nod + 0.03 * math.sin(t * 1.9 + seed))
    paint(ctx, P('M -30 34 C -34 -6 -14 -40 14 -52 L 44 -20 C 26 -6 22 20 26 44 Z'), tone(C, -0.06))       # the neck
    if bell:
        paint(ctx, P('M -22 6 L 26 -10 L 28 4 L -20 22 Z'), hexc('E5484D'))                                # collar
        ball(ctx, 6, 22, 10, GOLD, 0.4); circle(ctx, 6, 26, 2.4, tone(GOLD, -0.6))
    ctx.translate(20, -40); ctx.rotate(tilt); ctx.translate(-20, 40)
    HORN = hexc('B9A98F') if not dark else hexc('D8CBB4')
    for hx, c in ((8, tone(HORN, -0.2)), (22, HORN)):                                                      # horns
        paint(ctx, P(f'M {hx} -62 C {hx - 14} -104 {hx - 52} -108 {hx - 62} -80 C {hx - 46} -92 {hx - 24} -88 {hx - 14} -58 Z'), c)
    # the lower jaw and the beard move together: sideways when it chews, down when it calls
    cyc = math.sin(t * 10.5 + seed)
    jx = chew * 5.5 * cyc; jy = chew * 2.2 * abs(cyc) + jaw * 15
    ctx.save(); ctx.translate(jx, jy); ctx.translate(40, -14); ctx.rotate(jaw * 0.22); ctx.translate(-40, 14)
    paint(ctx, P('M 30 -20 C 52 -12 78 -10 94 -14 C 96 -4 86 4 70 4 C 52 4 38 -2 28 -10 Z'), tone(C, -0.2))  # jaw
    paint(ctx, P('M 56 -4 C 58 18 50 36 40 44 C 40 26 38 12 44 -4 Z'), tone(C, -0.1))                      # beard
    ctx.restore()
    if jaw > 0.05:                                                                                         # inside
        paint(ctx, P(f'M 52 -12 C 68 -8 84 -9 92 -13 L 90 {-13 + jaw * 13} C 78 {-8 + jaw * 15} 62 {-8 + jaw * 15} 52 {-10 + jaw * 9} Z'),
              hexc('7A2A3A'))
    if hold is not None:                                                                                   # in its mouth
        ctx.save(); ctx.translate(88 + jx * 0.5, -10 + jy * 0.4); hold(ctx); ctx.restore()
    head = P('M -4 -74 C 30 -82 60 -66 84 -44 C 100 -30 98 -10 80 -6 C 54 -2 28 -10 10 -22 C -8 -34 -16 -60 -4 -74 Z')
    lit(ctx, head, C, 0.08)
    paint(ctx, P('M 62 -30 C 80 -38 98 -30 96 -16 C 92 -6 76 -4 62 -8 Z'), tone(C, -0.12))                 # the muzzle
    ellipse(ctx, 84, -20, 3.5, 2.4, hexc('6B5A4E') if not dark else hexc('1B1716'))
    ctx.save(); ctx.translate(-4, -56); ctx.rotate(ear + 0.05 * math.sin(t * 3.1 + seed))                   # ear
    paint(ctx, P('M -2 -2 C -30 -2 -46 16 -42 34 C -24 32 -8 22 4 8 Z'), tone(C, -0.2)); ctx.restore()
    # the eye: a gold iris, the level pupil goats have, and a lid in the coat's own colour
    ex, ey, rx, ry = 40, -46, 12.5, 9.5
    eye = ell(ex, ey, rx, ry)
    paint(ctx, eye, hexc('E9B23C'))
    with clipped(ctx, eye):
        ellipse(ctx, ex - 3, ey - 3, rx * 0.7, ry * 0.6, (1, 1, 1, 0.22))
        fill_rrect(ctx, ex - 8 + pupil * 3.5, ey - 3.2, 16, 6.4, 3.2, INK)
        k = auto_blink(t, seed) if lid is None else lid
        if k > 0.01:
            ctx.new_path(); ctx.rectangle(ex - rx - 2, ey - ry - 2, 2 * rx + 4, (2 * ry + 4) * k); src(ctx, tone(C, -0.1)); ctx.fill()
    ctx.restore()
    ctx.restore()


def head_xy(hx, hy, x, y, s, look=1, nod=0.0, tilt=0.0):
    """where a point of the head (in the head's own units) is on the screen"""
    k = s / 300
    a = 0.12 + nod
    # the head point, turned by tilt about (20, -40), then by the neck about (112, -176)
    px, py = hx - 20, hy + 40
    px, py = px * math.cos(tilt) - py * math.sin(tilt) + 20, px * math.sin(tilt) + py * math.cos(tilt) - 40
    qx, qy = px * math.cos(a) - py * math.sin(a) + 112, px * math.sin(a) + py * math.cos(a) - 176
    return x + look * qx * k, y + qy * k


def mouth_xy(x, y, s, look=1, nod=0.0, tilt=0.0):
    """where the goat's lips are on the screen (for a thing that flies into its mouth)"""
    return head_xy(88, -10, x, y, s, look, nod, tilt)


def eye_xy(x, y, s, look=1, nod=0.0, tilt=0.0):
    """where the goat's eye is on screen, for a thing that must meet it"""
    return head_xy(40, -46, x, y, s, look, nod, tilt)


def goat_eyes(ctx, cx, cy, s, t, lid=0.0, pupil=0.0, col=CREAM):
    """the close-up: the goat's face from the front, filling the picture. Two gold eyes, each with a level pupil;
    the lids come down from above. s = the distance between the eyes."""
    ctx.save(); ctx.translate(cx, cy); k = s / 400; ctx.scale(k, k)
    HORN = hexc('B9A98F')
    for sx in (-1, 1):                                                                     # horns, then ears, behind
        ctx.save(); ctx.scale(sx, 1)
        horn = P('M 110 -440 C 150 -640 330 -720 470 -620 C 360 -640 270 -590 250 -420 Z')
        lit(ctx, horn, HORN if sx < 0 else tone(HORN, -0.12), 0.12)
        with clipped(ctx, horn):
            for i in range(5):
                strand(ctx, [(150 + i * 44, -700 + i * 30), (120 + i * 50, -420)], 7, (0, 0, 0, 0.07))
        ctx.rotate(0.10 * math.sin(t * 2.1 + sx))
        earp = P('M 300 -330 C 430 -380 600 -330 660 -210 C 560 -170 400 -190 300 -250 Z')
        lit(ctx, earp, tone(col, -0.16), 0.08)
        paint(ctx, P('M 350 -300 C 440 -330 550 -300 600 -230 C 520 -220 420 -240 350 -270 Z'), hexc('E7B9A8', 0.8))
        ctx.restore()
    paint(ctx, P('M -70 420 C -60 560 -20 640 0 680 C 20 640 60 560 70 420 Z'), tone(col, -0.14))            # beard
    face = P('M -330 -420 C -150 -520 150 -520 330 -420 C 400 -200 330 60 210 330 C 150 480 -150 480 -210 330 C -330 60 -400 -200 -330 -420 Z')
    lit(ctx, face, col, 0.08)
    with clipped(ctx, face):
        ellipse(ctx, 0, 360, 190, 150, tone(col, -0.12))                                   # the muzzle
        ellipse(ctx, -40, 318, 16, 10, hexc('6B5A4E'), 0.5); ellipse(ctx, 40, 318, 16, 10, hexc('6B5A4E'), -0.5)
        ellipse(ctx, -170, -330, 260, 120, (1, 1, 1, 0.35), -0.2)
    for sx in (-1, 1):
        ex = sx * 200
        eye = ell(ex, -40, 118, 92)
        ctx.save(); ctx.translate(0, 8); paint(ctx, ell(ex, -40, 126, 100), tone(col, -0.2)); ctx.restore()   # socket
        paint(ctx, eye, hexc('E9B23C'))
        with clipped(ctx, eye):
            ctx.set_source(rgrad(ex - 30, -70, 150, [(0, (1, 1, 1, 0.35)), (1, (1, 1, 1, 0))])); ctx.paint()
            ellipse(ctx, ex, -40, 118, 92, (0.45, 0.25, 0.0, 0.10))
            fill_rrect(ctx, ex - 82 + pupil * 22, -40 - 24, 164, 48, 24, INK)                # the level pupil
            fill_rrect(ctx, ex - 62 + pupil * 22, -40 - 18, 34, 10, 5, (1, 1, 1, 0.5))       # a glint
            if lid > 0.005:
                ctx.new_path(); ctx.rectangle(ex - 130, -140, 260, 196 * lid); src(ctx, tone(col, -0.08)); ctx.fill()
                ctx.new_path(); ctx.rectangle(ex - 130, -140 + 196 * lid - 8, 260, 8); src(ctx, tone(col, -0.3)); ctx.fill()
    ctx.restore()


def key_ring(ctx, x, y, s, rot=0.0):
    """a house key on its ring with a tag. x, y = the ring's centre; s = the key's length."""
    _open(ctx, x, y, s / 200, rot)
    log_box(ctx, -40, -40, 230, 110, 'key')
    ring = both(ell(0, 0, 34), ell(0, 0, 24))
    ctx.new_path(); ell(0, 0, 34)(ctx); ctx.new_sub_path(); ctx.arc_negative(0, 0, 24, 2 * math.pi, 0)
    src(ctx, hexc('B9B6C8')); ctx.fill()
    bow = P('M 22 -6 C 22 -34 70 -40 84 -18 L 176 -18 L 190 -4 L 176 10 L 160 10 L 152 20 L 140 10 L 128 10 L 120 22 L 108 10 L 84 10 C 70 34 22 28 22 -6 Z')
    form(ctx, bow, GOLD, 4)
    circle(ctx, 50, -4, 10, tone(GOLD, -0.5))
    ctx.save(); ctx.rotate(1.9)
    tagp = rr(20, -18, 70, 36, 10); form(ctx, tagp, hexc('E5484D'), 3); circle(ctx, 32, 0, 5, tone(hexc('E5484D'), -0.5))
    ctx.restore()
    ctx.restore()


def necktie(ctx, x, y, s, rot=0.0, col=hexc('C2185B'), wave=0.0):
    """a necktie by itself: knot, blade, a diagonal stripe. x, y = the knot; s = its length."""
    _open(ctx, x, y, s / 240, rot)
    log_box(ctx, -40, -20, 80, 250, 'tie')
    w = 10 * wave
    blade = P(f'M -14 14 L 14 14 L {34 + w} 178 L {0 + w} 222 L {-34 + w} 178 Z')
    form(ctx, blade, col, 4)
    with clipped(ctx, blade):
        for i in range(6):
            strand(ctx, [(-60, 40 + i * 40), (60, 10 + i * 40)], 11, alpha(tone(col, 0.5), 0.55))
    knot = P('M -20 -16 L 20 -16 L 14 16 L -14 16 Z')
    form(ctx, knot, tone(col, -0.12), 3)
    ctx.restore()


def badge_tie(ctx, x, y, s):
    """the picture on the man's staff badge (props.badge_id(..., who=badge_tie)): his tie. Nobody is drawn in this
    film, so his badge shows what he wears."""
    necktie(ctx, x, y - 0.44 * s, 0.84 * s)


def sandwich(ctx, x, y, s, rot=0.0):
    """a triangle sandwich: two slices, lettuce, cheese, tomato. x, y = its middle; s = its width."""
    _open(ctx, x, y, s / 220, rot)
    log_box(ctx, -112, -74, 224, 148, 'sandwich')
    ground(ctx, 0, 70, 110, 0.18)
    BREAD = hexc('F2D7A6'); CRUST = hexc('C98B4B')
    lo = P('M -104 62 L 104 62 L 96 34 L -96 34 Z'); form(ctx, lo, CRUST, 3)
    paint(ctx, P('M -108 36 C -90 22 -70 44 -50 30 C -30 18 -10 44 10 30 C 30 18 50 44 70 30 C 86 20 100 30 108 36 L 100 44 L -100 44 Z'), hexc('6CC24A'))
    paint(ctx, P('M -100 28 L 100 28 L 112 40 L 60 34 L 40 46 L 10 34 L -100 34 Z'), hexc('FFC93C'))
    fill_rrect(ctx, -92, 12, 184, 18, 8, hexc('E5484D'))
    top = P('M -100 14 L 0 -70 C 6 -74 12 -72 16 -68 L 104 14 Z'); form(ctx, top, BREAD, 4)
    with clipped(ctx, top):
        strand(ctx, [(-100, 14), (104, 14)], 12, CRUST)
        for i, (px, py) in enumerate(((-30, -10), (10, -34), (40, -4), (-4, 0))):
            circle(ctx, px, py, 3.2, alpha(CRUST, 0.6))
    ctx.restore()


def hill(ctx, cx, base, w, h, col=hexc('5DBB63'), t=0.0):
    """a round green hill behind the scene (scenery: it may run off the sides, so it is not measured)."""
    path = P(f'M {cx - w / 2} {base} C {cx - w * 0.32} {base - h * 0.55} {cx - w * 0.2} {base - h} {cx} {base - h} '
             f'C {cx + w * 0.2} {base - h} {cx + w * 0.32} {base - h * 0.55} {cx + w / 2} {base} Z')
    lit(ctx, path, col, 0.14)
    with clipped(ctx, path):
        ellipse(ctx, cx - w * 0.12, base - h * 0.78, w * 0.2, h * 0.16, (1, 1, 1, 0.14), -0.2)
        for i in range(9):
            ellipse(ctx, cx - w * 0.36 + i * w * 0.09, base - h * (0.18 + 0.1 * (i % 3)), w * 0.035, h * 0.03, (0, 0, 0, 0.06))


def road(ctx, y, t=0.0, h=None, col=hexc('5A5668'), dashes=True, scroll=0.0):
    """the street: a kerb, the asphalt and its centre dashes, from y down to the bottom of the picture."""
    h = H - y if h is None else h
    with bleed():
        ctx.new_path(); ctx.rectangle(-200, y, W + 400, h + 200)
        ctx.set_source(lgrad(0, y, 0, y + h, [(0, tone(col, 0.08)), (1, tone(col, -0.2))])); ctx.fill()
        ctx.new_path(); ctx.rectangle(-200, y - 16, W + 400, 22); src(ctx, hexc('CFCAD9')); ctx.fill()      # kerb
        ctx.new_path(); ctx.rectangle(-200, y - 16, W + 400, 6); src(ctx, hexc('ECE9F3')); ctx.fill()
        if dashes:
            off = scroll % 240
            for i in range(-2, 11):
                fill_rrect(ctx, i * 240 - off, y + h * 0.56, 130, 14, 7, hexc('F3E7B0', 0.9))


def horn_waves(ctx, x, y, t, t0, n=4, col=hexc('FFE45C'), reach=420, look=1):
    """the car horn: arcs that leave the bonnet and fade. Nobody is drawn; the sound is."""
    for i in range(n):
        d = t - t0 - i * 0.09
        if d <= 0 or d > 0.7:
            continue
        r = 40 + reach * out_cubic(d / 0.7); a = 1 - d / 0.7
        ctx.new_path(); ctx.arc(x, y, r, -0.55, 0.55) if look > 0 else ctx.arc(x, y, r, math.pi - 0.55, math.pi + 0.55)
        ctx.set_line_width(16 * a + 3); ctx.set_line_cap(1); src(ctx, alpha(col, a)); ctx.stroke()


def munch(ctx, x, y, t, t0, n=7, seed=0, col=hexc('FFFDF6')):
    """crumbs that fly from a bite at t0"""
    import random
    d = t - t0
    if d < 0 or d > 0.7:
        return
    rng = random.Random(seed)
    for i in range(n):
        a = rng.uniform(-2.6, -0.4); v = rng.uniform(160, 420)
        px = x + math.cos(a) * v * d; py = y + math.sin(a) * v * d + 700 * d * d
        ctx.save(); ctx.translate(px, py); ctx.rotate(d * rng.uniform(-9, 9))
        fill_rrect(ctx, -7, -5, 14, 10, 3, alpha(col, 1 - d / 0.7)); ctx.restore()


# ---------- the review sheet ----------
if __name__ == '__main__':
    import cairo
    from motionkit import style
    import props as PR
    style.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand.json'))
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/goat-cast.png'
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1920, 2000)
    ctx = cairo.Context(surf)
    src(ctx, hexc('EEE8F6')); ctx.paint()

    def label(s, x, y):
        text(ctx, s, x, y, 22, INK, 'text')

    poses = [('at rest', {}), ('chewing', dict(chew=1.0)), ('unimpressed (lid .45)', dict(lid=0.45)),
             ('looks down (nod .35)', dict(nod=0.35, tilt=0.15, pupil=1)),
             ('calls (nod -.6, jaw 1)', dict(nod=-0.6, tilt=-0.2, jaw=1.0, lid=0.7)), ('blink', dict(lid=1.0)),
             ('eats a badge', dict(chew=0.6, hold=lambda c: PR.badge_id(c, 34, 20, 70, 0.5, who=badge_tie))),
             ('faces left', dict(look=-1))]
    for i, (name, kw) in enumerate(poses):
        x, y = 260 + (i % 4) * 460, 400 + (i // 4) * 420
        billy(ctx, x, y, 300, 0.4, **kw); label(name, x, y + 48)
    for i, col in enumerate(COATS[:6]):
        billy(ctx, 190 + i * 300, 1150, 200, 0.2 + i, col=col, seed=i, look=1 if i % 2 == 0 else -1)
    label('coats', 960, 1196)
    key_ring(ctx, 120, 1330, 170); label('key', 170, 1470)
    necktie(ctx, 360, 1270, 170); label('tie', 360, 1470)
    sandwich(ctx, 560, 1360, 190); label('sandwich', 560, 1470)
    PR.mug(ctx, 780, 1430, 190, 0.3, 'TUE'); label('mug', 780, 1470)
    PR.cal_card(ctx, 1000, 1340, 170, 'MEETING', '9:00'); label('calendar', 1000, 1470)
    PR.badge_id(ctx, 1200, 1370, 150, who=badge_tie); label('badge', 1200, 1470)
    PR.briefcase(ctx, 1420, 1430, 200); label('briefcase', 1420, 1470)
    PR.doc(ctx, 1620, 1340, 150); label('report', 1620, 1470)
    PR.name_badge(ctx, 1800, 1350, 190, '?'); label('name badge', 1800, 1470)
    ctx.save(); ctx.rectangle(60, 1540, 900, 420); ctx.clip()            # the street, in the film's own sizes
    src(ctx, hexc('BFE6FF')); ctx.paint()
    ctx.translate(60, 1470); ctx.scale(900 / W, 900 / W)
    hill(ctx, 1260, 612, 1400, 300); PR.meadow(ctx, 572, 0.3)
    PR.house(ctx, 330, 762, 400); PR.tree(ctx, 1690, 762, 270); PR.sun(ctx, 620, 260, 74, 0.3); PR.cloud(ctx, 1180, 250, 210)
    road(ctx, 770, 0.3, dashes=False)
    PR.car(ctx, 960, 639, 640)
    billy(ctx, 952, 639 - 97 * 640 / 300 + 4, 286, 0.3, chew=1)
    ctx.restore()
    label('the street: hill, road, house, tree, sun, cloud, the goat on the car', 510, 1990)
    ctx.save(); ctx.rectangle(1020, 1540, 560, 420); ctx.clip()
    src(ctx, hexc('2A2140')); ctx.paint()
    goat_eyes(ctx, 1300, 1750, 300, 0, 0.3, 0.4)
    ctx.restore()
    label('the close-up: two level pupils', 1300, 1990)
    PR.wall_clock(ctx, 1740, 1630, 80, 8.75); PR.sign(ctx, 1740, 1965, 230, 'HILL', hexc('2E8B57'))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    surf.write_to_png(out); print(out)
