"""VFX REEL, PART TWO: the bigger events of motionkit/vfx.py (explosion, firework, confetti, splash, bubbles, arc)
and the ten emote marks, each named on screen. A demo and review film.

    python -m motionkit.render examples/vfx-reel-2/film.py --check
    python -m motionkit.render examples/vfx-reel-2/film.py --sheet out/vfx2-sheet.png
    python -m motionkit.render examples/vfx-reel-2/film.py --out out/vfx-reel-2.mp4 --max-mb 10

Each shot is two bars of the music bed; the one-shots fire on beats, more than once, so the eye can follow them.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx, moves
from motionkit.timing import Track

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
BEAT = 0.75
LEN = 2 * BAR
BED = dict(mood='bright', bpm=80, seed=11)  # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
PX, PY, PW, PH, GAP = 96, 150, 544, 660, 48     # three panels side by side


def panel(i):
    """(x, y, w, h) of panel i"""
    return PX + i * (PW + GAP), PY, PW, PH


def cell(ctx, t, i, name, draw, floor=None, floor_col=None):
    """one named panel: `draw(cx, cy)` is clipped to it; floor = height of a ground strip at its foot"""
    x, y, w, h = panel(i)
    C.rect(ctx, x, y, w, h, S.col('panel'), 28)
    with C.bleed():
        ctx.save(); ctx.new_path(); C.rrect(ctx, x, y, w, h, 28); ctx.clip()
        if floor:
            C.rect(ctx, x, y + h - floor, w, floor, floor_col or C.mixc(S.col('panel'), S.paper, 0.10))
        draw(x + w / 2, y + h / 2)
        ctx.restore()
    look.pill(ctx, name, x + w / 2, y + h + 64, 28, fill='paper', col='ink', fname='mono', shadow=False, tag=f'label {i}')


def shot(title):
    """add the function as the next shot, two bars long, with a heading"""
    def put(fn):
        t0 = len(SHOTS) * LEN

        def run(ctx, t, fn=fn, t0=t0):
            look.backdrop(ctx, t, 'bg')
            amb.specks(ctx, t, 40, seed=3, col='soft', speed=(20, 60))
            vfx.streaks(ctx, t, 26, 'panel', angle=-0.1, seed=int(t0) + 2, speed=1500, lw=(6, 16), a=0.9)
            fn(ctx, t, t - t0, t0)
            look.label(ctx, title, PX, 104, 34, col='paper', fname='display', align='l')
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + LEN, run))
        return fn
    return put


@shot('BIG EVENTS')
def big(ctx, t, lt, t0):
    """an explosion, fireworks, a confetti cannon"""
    def boom(cx, cy):
        vfx.explosion(ctx, t, t0 + 0.0, cx - 40, cy + 60, 190, seed=1)
        vfx.explosion(ctx, t, t0 + 3.0, cx + 50, cy - 40, 230, seed=4)
    with moves.enter(ctx, panel(0)[0] + PW / 2, PY + PH / 2, t, -0.3 + 0.1 * 0, 'rise', dur=0.8, dist=1.5):   # the hook: the panels arrive
        cell(ctx, t, 0, 'vfx.explosion', boom)

    def sky(cx, cy):
        for j, (ox, oy, col, hit) in enumerate(((-110, -120, 'accent', 0.75), (120, -40, 'secondary', 2.25), (-40, -170, 'primary', 3.75), (130, -150, 'accent', 4.5))):
            vfx.firework(ctx, t, t0 + hit, cx + ox, cy + oy, 210, col, seed=j + 1, rise=PH / 2 - oy + 40)
    with moves.enter(ctx, panel(1)[0] + PW / 2, PY + PH / 2, t, -0.3 + 0.1 * 1, 'rise', dur=0.8, dist=1.5):   # the hook: the panels arrive
        cell(ctx, t, 1, 'vfx.firework', sky)

    def party(cx, cy):
        x, y, w, h = panel(2)
        vfx.confetti(ctx, t, t0 - 0.12, x + 40, y + h - 20, 46, angle=-1.1, spread=0.9, speed=(900, 2300), dur=3.1, seed=2)
        vfx.confetti(ctx, t, t0 + 3.0, x + w - 40, y + h - 20, 46, angle=-2.05, spread=0.9, speed=(900, 2300), dur=3.1, seed=5)
    with moves.enter(ctx, panel(2)[0] + PW / 2, PY + PH / 2, t, -0.3 + 0.1 * 2, 'rise', dur=0.8, dist=1.5):   # the hook: the panels arrive
        cell(ctx, t, 2, 'vfx.confetti', party)


@shot('WATER AND ELECTRICITY')
def water(ctx, t, lt, t0):
    """a splash on a surface, bubbles rising, an arc held between two poles"""
    sea = C.alpha(S.secondary, 0.35)

    def pond(cx, cy):
        x, y, w, h = panel(0)
        ys = y + h - 200
        for j, (hit, ox) in enumerate(((0.75, -90), (2.25, 110), (3.75, -20))):
            drop = C.in_cubic(C.lin(t, t0 + hit - 0.5, t0 + hit))             # the pebble that makes it
            if 0 < drop < 1:
                C.circle(ctx, cx + ox, C.mix(y - 30, ys, drop), 16, S.paper)
            vfx.splash(ctx, t, t0 + hit, cx + ox, ys, 230, 300, seed=j + 1)
    cell(ctx, t, 0, 'vfx.splash', pond, floor=200, floor_col=sea)

    def tank(cx, cy):
        x, y, w, h = panel(1)
        C.rect(ctx, x, y + 90, w, h - 90, sea)
        vfx.bubbles(ctx, t, cx - 110, y + h + 10, 120, rise=h - 60, seed=2, rate=4)
        vfx.bubbles(ctx, t, cx + 120, y + h + 10, 160, rise=h - 60, seed=7, rate=6, size=(6, 22))
    cell(ctx, t, 1, 'vfx.bubbles', tank)

    def coil(cx, cy):
        k = C.smooth(C.lin(lt, 0.0, 0.5)) if lt < 3 else 1.0
        a, b = (cx - 190, cy + 120), (cx + 190, cy + 120)
        for p in (a, b):
            C.rect(ctx, p[0] - 16, p[1], 32, 260, S.col('muted'), 8)
            C.circle(ctx, p[0], p[1], 30, S.paper)
        vfx.arc(ctx, t, a, b, 'accent', seed=3, amp=0.22)
        hi = (cx, cy - 190)
        C.circle(ctx, hi[0], hi[1], 22, S.paper)
        sw = C.smooth(C.lin(lt, 2.6, 3.0)) * (1 - C.smooth(C.lin(lt, 5.0, 5.5)))   # a second one switches on and off, eased
        vfx.arc(ctx, t, a, hi, 'secondary', seed=9, k=sw, lw=5)
        vfx.arc(ctx, t, hi, b, 'secondary', seed=12, k=sw, lw=5)
    cell(ctx, t, 2, 'vfx.arc', coil)


def head(ctx, x, y, col):
    """a plain head for a mark to sit over"""
    C.circle(ctx, x, y, 62, S.col(col))
    for ox in (-22, 22):
        C.circle(ctx, x + ox, y - 6, 8, S.ink)


@shot('EMOTE MARKS: vfx.emote')
def feelings(ctx, t, lt, t0):
    """ten marks over ten heads, one every half beat"""
    for i, kind in enumerate(vfx.EMOTES):
        r, c = divmod(i, 5)
        x, y = 960 + (c - 2) * 345, 390 + r * 370
        C.rect(ctx, x - 150, y - 170, 300, 300, C.alpha(S.col('panel'), 0.9), 26)
        look.label(ctx, kind, x, y + 172, 26, col='paper', fname='mono')
        hit = t0 + BEAT + i * BEAT / 2
        nod = 8 * math.sin(math.pi * C.lin(t, hit - 0.1, hit + 0.4)) ** 2
        head(ctx, x - 30, y + 30 + nod, ('primary', 'secondary', 'accent')[i % 3])
        over = kind in ('dizzy', 'shock', 'idea')
        vfx.emote(ctx, t, hit, x - 30 if over else x + 70, y - 80 if over else y - 62, kind, 100 if over else 90,
                  col='paper', hold=LEN - (hit - t0) - 0.7, col2='muted')


DUR = len(SHOTS) * LEN
TRACK = Track(**music.grid(DUR, 'bright', 80))


def post(fr, t):
    return fx.vignette(fr, 0.16)
