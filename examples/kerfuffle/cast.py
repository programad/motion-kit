"""The cast and props of the Kerfuffle films. Every character is a function with an expression name; sizes are numbers.

    python cast.py out/cast.png        # the review sheet: everyone, every expression. Look at it before any film.

Kerfuffle is a made-up product. Blip, the members and Gary are original designs for this example.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, faces, style

HERE = os.path.dirname(os.path.abspath(__file__))
S = style.load(os.path.join(HERE, 'brand.json'))


# ---------- Blip, the mascot: a speech bubble on two feet ----------
def blip(ctx, x, y, s=1.0, expr='happy', t=0.0, wave=0.0, lean=0.0, squash=0.0, look_at=(0, 0), talk=0.0, color='primary', tag='blip'):
    """x, y: the ground point between the feet. s=1: 250 px tall. wave 0..1 lifts the right arm.
    lean: radians. squash: + is flatter and wider (a landing), - is taller. expr: a face, or a plan [(t0, name), ...]
    whose changes are eased (faces.acting), here and in member()."""
    sway = 0.02 * C.wob(t, 0.35, 1.0)                       # alive at rest: a slow side-to-side sway, never a bob
    with C.at(ctx, x, y, scale=s, rot=lean + sway):
        C.soft_shadow(ctx, 0, 4, 120, 16, 0.18)
        for side in (-1, 1):                                # legs and feet
            look.ink(ctx, lambda side=side: (ctx.move_to(side * 40, -70), ctx.line_to(side * 40, -14)), lw=9)
            look.block(ctx, lambda side=side: C.rrect(ctx, side * 40 - 26 + side * 8, -22, 52, 24, 12), color, shadow=False)
        with C.at(ctx, 0, -64, sx=1 + squash * 0.25, sy=1 - squash * 0.25):
            a = -0.5 - wave * 1.9 + (0.25 * C.wob(t, 2.6) if wave > 0.5 else 0)     # right arm: down, or up and waving
            look.ink(ctx, lambda: (ctx.move_to(112, -84), ctx.line_to(112 + 62 * math.cos(a + math.pi / 2), -84 + 62 * math.sin(a + math.pi / 2))), lw=11)
            look.ink(ctx, lambda: (ctx.move_to(-112, -84), ctx.line_to(-150, -40)), lw=11)
            def body():
                C.rrect(ctx, -122, -186, 244, 186, 74)
                C.poly(ctx, [(-106, -36), (-58, -8), (-132, 26)])                   # the bubble's tail
            look.block(ctx, body, color)
            faces.acting(ctx, 0, -100, 84, expr, t, seed=1, look_at=look_at, talk=talk)
        C.log_box(ctx, -125, -252, 250, 252, tag)


# ---------- members: profile tiles with a face ----------
def member(ctx, x, y, r, color='secondary', expr='neutral', t=0.0, seed=0, kind=None, online=None, asleep=False, look_at=(0, 0), tag=None, talk=0.0):
    """x, y: the centre. r: half the tile. kind: None, 'gary', 'bot' or 'you'. online: True / False puts a status dot.
    asleep: a lurker, grey, with a floating z; a number between 1 and 0 while it wakes up."""
    asleep = float(asleep)
    col = C.mixc(S.col(color), C.mixc(S.muted, S.paper, 0.45), asleep)
    with C.at(ctx, x, y, rot=0.03 * C.wob(t, 0.3, seed * 1.7)):
        if kind == 'bot':
            look.ink(ctx, lambda: (ctx.move_to(0, -r), ctx.line_to(0, -r * 1.42)), lw=7)
            look.block(ctx, lambda: ctx.arc(0, -r * 1.5, r * 0.15, 0, C.TAU), 'primary', shadow=False)
        if kind == 'gary':                                   # a tuft of hair
            look.block(ctx, lambda: (ctx.move_to(-r * 0.5, -r * 0.92), ctx.curve_to(-r * 0.4, -r * 1.45, r * 0.1, -r * 1.5, r * 0.05, -r * 1.05),
                                     ctx.curve_to(r * 0.3, -r * 1.4, r * 0.65, -r * 1.25, r * 0.5, -r * 0.92), ctx.close_path()), 'ink', shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, -r, -r, 2 * r, 2 * r, r * 0.46), col)
        for e, a in (('sleepy', asleep), (expr, 1 - asleep)):
            if a > 0.001:
                C.group(ctx, lambda: faces.acting(ctx, 0, r * 0.04 if kind != 'gary' else -r * 0.04, r * 0.92, e, t, seed=seed + 2, look_at=look_at,
                                                  blinks=not asleep, talk=talk), a)
        if kind == 'gary':                                   # round glasses and a moustache
            gy = -r * 0.13
            for side in (-1, 1):
                look.ink(ctx, lambda side=side: ctx.arc(side * r * 0.33, gy, r * 0.24, 0, C.TAU), lw=5)
            look.ink(ctx, lambda: (ctx.move_to(-r * 0.09, gy), ctx.line_to(r * 0.09, gy)), lw=5)
            ctx.new_path()
            ctx.move_to(0, r * 0.16)
            ctx.curve_to(-r * 0.2, r * 0.04, -r * 0.42, r * 0.14, -r * 0.5, r * 0.3)
            ctx.curve_to(-r * 0.3, r * 0.3, -r * 0.12, r * 0.3, 0, r * 0.24)
            ctx.curve_to(r * 0.12, r * 0.3, r * 0.3, r * 0.3, r * 0.5, r * 0.3)
            ctx.curve_to(r * 0.42, r * 0.14, r * 0.2, r * 0.04, 0, r * 0.16)
            C.fill(ctx, S.ink)
        if kind == 'bot':                                    # two bolts
            for side in (-1, 1):
                C.circle(ctx, side * r * 0.98, 0, r * 0.1, S.ink)
        if kind == 'you':                                    # a little crown: it's your community
            look.block(ctx, lambda: C.poly(ctx, [(-r * 0.42, -r * 0.96), (-r * 0.5, -r * 1.42), (-r * 0.2, -r * 1.18), (0, -r * 1.52),
                                                 (r * 0.2, -r * 1.18), (r * 0.5, -r * 1.42), (r * 0.42, -r * 0.96)]), 'accent', shadow=False)
        if online is not None:
            C.group(ctx, lambda: look.block(ctx, lambda: ctx.arc(r * 0.82, r * 0.82, r * 0.2, 0, C.TAU), 'secondary' if online else 'muted', shadow=False, lw=5), 1 - asleep)
        if asleep:
            for i in range(2):
                k = (t * 0.45 + i * 0.5) % 1.0
                C.group(ctx, lambda i=i, k=k: C.text(ctx, 'z', r * (0.8 + 0.5 * k), -r * (0.9 + 0.9 * k), r * (0.2 + 0.14 * k), S.muted, 'display'),
                        asleep * math.sin(math.pi * k))
        C.log_box(ctx, -r, -r, 2 * r, 2 * r, tag or kind or 'member')


def gary(ctx, x, y, r, expr='joy', t=0.0, **kw):
    """the member the ad is about, in the accent colour. Same expressions as member"""
    member(ctx, x, y, r, 'accent', expr, t, seed=7, kind='gary', **kw)


def name_tag(ctx, s, cx, cy, size=26, fill='paper', k=1.0):
    """a name under a tile; k 0..1 pops it in"""
    if k <= 0.01:
        return
    with C.at(ctx, cx, cy, scale=C.out_back(k)):
        look.pill(ctx, s, 0, 0, size, fill, 'ink', 'text', tag=s)


def say(ctx, s, x, y, size=30, k=1.0, fill='paper', tail='bl', fname='text', col='ink'):
    """a speech bubble that pops out of the point x, y (where its tail ends). k 0..1.
    tail: 'bl' or 'br' puts the bubble above the point, 'tl' or 'tr' below it."""
    if k <= 0.01:
        return
    w, h = C.pill_size(s, size, fname)
    w = max(w, h * 1.5)
    sc = C.out_back(C.clamp(k))
    bx = 8 - h / 2 if tail[1] == 'l' else h / 2 - 8 - w        # so that the tail's tip is the point x, y
    by = -h - 40 if tail[0] == 'b' else 40
    with C.at(ctx, x, y, scale=sc):
        look.bubble(ctx, bx, by, w, h, fill, tail, r=h / 2, tag=s)
        C.text_box(ctx, s, bx, by, w, h, size, S.col(col), fname)


# ---------- the logo ----------
def wordmark(ctx, cx, cy, size, k=1.0, t=0.0, fill='primary'):
    """the Kerfuffle wordmark, centred on cx, cy. k 0..1: the letters slam in one after another."""
    word = 'Kerfuffle'
    def pc(i, ch):
        a = C.out_back(C.lin(k, i * 0.07, 0.4 + i * 0.07))
        return (0, (1 - a) * -size * 0.9, (1 - a) * 0.25 * (1 if i % 2 else -1), max(a, 0.001))
    look.title(ctx, word, cx, cy + size / 2, size, fill, 'display', per_char=pc if k < 1 else None)


def lockup(ctx, cx, cy, size, k=1.0, t=0.0):
    """Blip's head beside the wordmark"""
    w = C.text_w('Kerfuffle', size, 'display')
    icon = size * 1.5
    total = icon + size * 0.4 + w
    x0 = cx - total / 2
    a = C.out_back(C.lin(k, 0, 0.5))
    with C.at(ctx, x0 + icon / 2, cy, scale=max(a, 0.001) * icon / 250):
        def body():
            C.rrect(ctx, -122, -100, 244, 186, 74)
            C.poly(ctx, [(-106, 50), (-58, 78), (-132, 112)])
        look.block(ctx, body, 'primary')
        faces.face(ctx, 0, -14, 84, 'joy', t, seed=1)
    wordmark(ctx, x0 + icon + size * 0.4 + w / 2, cy, size, k, t, 'primary')
    C.log_box(ctx, x0, cy - icon / 2, total, icon, 'lockup')


# ---------- props ----------
def ice_cube(ctx, x, y, r, melt=0.0):
    """a block of ice around a tile of half-size r, centred on x, y. melt 0..1: it sinks into a puddle."""
    if melt >= 0.995:
        return
    k = 1 - melt
    R = r * 1.32
    base = y + R
    C.group(ctx, lambda: look.block(ctx, lambda: C.oval(ctx, x, base + 6, R * (0.6 + 0.9 * melt), 16 + 14 * melt), 'ice', shadow=False), min(1, melt * 4) * C.smooth(C.lin(k, 0, 0.15)))     # and the puddle dries
    def cube():
        h = 2 * R * k
        look.block(ctx, lambda: C.rrect(ctx, x - R * (1 + 0.08 * melt), base - h, 2 * R * (1 + 0.08 * melt), h, 22), C.alpha(S.ice, 0.6), shadow=False)
        with C.clip(ctx, lambda: C.rrect(ctx, x - R, base - h, 2 * R, h, 22)):
            for dx in (-0.55, -0.3):
                look.ink(ctx, lambda dx=dx: (ctx.move_to(x + R * dx, base - h + 26), ctx.line_to(x + R * (dx - 0.22), base - h + 26 + R * 0.5)), lw=7, col=C.alpha(S.paper, 0.9))
    C.group(ctx, cube, min(1.0, k * 3))
    for i in range(3):                                       # drips while it melts
        if 0.05 < melt < 0.95:
            d = (melt * 5 + i * 0.37) % 1.0
            C.circle(ctx, x + R * (-0.7 + 0.7 * i), base - 2 * R * k * (1 - d) + 4, 7 * (1 - d * 0.4), S.sky)


def lamp(ctx, x, y, on=0.0, t=0.0, h=430):
    """a heat lamp on a stand at x, y (the foot), shining down to the right. on 0..1."""
    hx, hy = x + 150, y - h
    if on > 0.01:                                            # the warm cone
        def cone():
            C.poly(ctx, [(hx - 40, hy + 20), (hx + 70, hy - 10), (hx + 420, y + 10), (hx + 30, y + 10)])
        C.group(ctx, lambda: (ctx.new_path(), cone(), C.fill(ctx, S.accent)), 0.42 * on * (0.9 + 0.1 * C.wob(t, 1.1)))
    look.ink(ctx, lambda: (ctx.move_to(x, y), ctx.line_to(x, y - h * 0.8), ctx.curve_to(x, y - h * 1.1, x + 60, y - h * 1.12, hx - 10, hy - 10)), lw=14)
    look.block(ctx, lambda: C.rrect(ctx, x - 70, y - 22, 140, 26, 12), 'muted')
    with C.at(ctx, hx, hy, rot=0.5):
        look.block(ctx, lambda: (ctx.move_to(-70, 0), ctx.curve_to(-70, -95, 70, -95, 70, 0), ctx.close_path()), 'primary')
        look.block(ctx, lambda: C.oval(ctx, 0, 6, 62, 16), C.mixc(S.paper, S.accent, on), shadow=False)
    C.log_box(ctx, x - 70, hy - 100, 300, h + 104, 'lamp')


def tumbleweed(ctx, x, y, r, roll=0.0):
    """a ball of dry twigs. roll: radians turned."""
    C.soft_shadow(ctx, x, y + r + 4, r * 0.9, 10, 0.2)
    rd = C.rnd(4)
    twig = S.col('twig')
    with C.at(ctx, x, y, rot=roll):
        look.block(ctx, lambda: ctx.arc(0, 0, r, 0, C.TAU), C.alpha(S.col('straw'), 0.55), shadow=False, lw=4)
        for i in range(13):
            a0, a1 = rd.uniform(0, C.TAU), rd.uniform(0, C.TAU)
            r0, r1 = r * rd.uniform(0.75, 1.0), r * rd.uniform(0.75, 1.0)
            cx_, cy_ = rd.uniform(-r, r) * 0.5, rd.uniform(-r, r) * 0.5
            look.ink(ctx, lambda: (ctx.move_to(r0 * math.cos(a0), r0 * math.sin(a0)),
                                   ctx.curve_to(cx_, cy_, -cy_, cx_, r1 * math.cos(a1), r1 * math.sin(a1))), lw=5, col=twig if i % 3 else S.ink)
        C.log_box(ctx, -r, -r, 2 * r, 2 * r, 'tumbleweed')


def casserole(ctx, cx, cy, s=1.0, t=0.0):
    """a potluck dish, steaming"""
    with C.at(ctx, cx, cy, scale=s):
        for i in (-1, 0, 1):
            ph = t * 1.4 + i
            look.ink(ctx, lambda i=i, ph=ph: (ctx.move_to(i * 46, -70), ctx.curve_to(i * 46 + 18 * math.sin(ph), -95, i * 46 - 18 * math.sin(ph), -120, i * 46 + 8 * math.sin(ph), -146)),
                     lw=7, col=S.muted)
        for side in (-1, 1):
            look.block(ctx, lambda side=side: C.rrect(ctx, side * 128 - 22, -30, 44, 26, 10), 'secondary', shadow=False)
        look.block(ctx, lambda: C.oval(ctx, 0, -38, 112, 30), 'accent')
        look.block(ctx, lambda: (ctx.move_to(-118, -38), ctx.line_to(118, -38), ctx.curve_to(112, 60, 70, 62, 60, 62), ctx.line_to(-60, 62),
                                 ctx.curve_to(-70, 62, -112, 60, -118, -38), ctx.close_path()), 'secondary')
        for i, (dx, dy) in enumerate(((-60, -44), (-20, -32), (22, -46), (62, -36), (0, -52))):
            C.circle(ctx, dx, dy, 9, S.primary if i % 2 else C.shade(S.accent, -0.25))


# ---------- the review sheet ----------
if __name__ == '__main__':
    import cairo
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/cast.png'
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    W, H = 1920, 1500
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    C.src(ctx, S.bg); ctx.paint()
    look.label(ctx, 'KERFUFFLE CAST', 60, 70, 34, 'ink', 'display', 'l')
    names = list(faces.EXPRESSIONS)
    for i, e in enumerate(names):                            # Blip in every expression
        x, y = 150 + (i % 8) * 232, 340 + (i // 8) * 300
        blip(ctx, x, y, 0.72, e, t=1.0, wave=1.0 if e in ('joy', 'wink') else 0.0)
        look.label(ctx, e, x, y + 44, 18, 'ink', 'mono')
    y = 940
    look.label(ctx, 'members: you, bot, gary, a member, a lurker (and in ice)', 60, y - 160, 20, 'ink', 'mono', 'l')
    member(ctx, 170, y, 86, 'secondary', 'happy', 1.0, kind='you', online=True)
    member(ctx, 400, y, 86, 'soft', 'deadpan', 1.0, kind='bot', online=True)
    gary(ctx, 630, y, 86, 'joy', 1.0, online=True)
    member(ctx, 860, y, 86, 'sky', 'surprised', 1.0, seed=3)
    member(ctx, 1090, y, 86, asleep=True, t=1.0, seed=4, online=False)
    member(ctx, 1340, y, 86, asleep=True, t=1.0, seed=5); ice_cube(ctx, 1340, y, 86, 0.0)
    member(ctx, 1620, y, 86, 'sky', 'worried', t=1.0, seed=5); ice_cube(ctx, 1620, y, 86, 0.55)
    y = 1330
    look.label(ctx, 'props and logo', 60, y - 240, 20, 'ink', 'mono', 'l')
    lamp(ctx, 120, y + 60, 1.0, h=300)
    tumbleweed(ctx, 620, y - 40, 90, 0.6)
    casserole(ctx, 900, y - 40, 0.9, 1.0)
    lockup(ctx, 1450, y - 60, 92)
    surf.write_to_png(out)
    print(out)
