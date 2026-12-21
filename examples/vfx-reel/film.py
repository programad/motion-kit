"""VFX REEL: every drawn effect of motionkit/vfx.py, three to a shot, each named on screen. A demo and review film.

    python -m motionkit.render examples/vfx-reel/film.py --check
    python -m motionkit.render examples/vfx-reel/film.py --sheet out/vfx-sheet.png
    python -m motionkit.render examples/vfx-reel/film.py --out out/vfx-reel.mp4 --max-mb 10

Each shot is one bar of the music bed. One-shot effects fire twice in their bar, one panel after the other, so the
eye can follow them; the continuous ones (smoke, fire, rain, snow) are already going on the first frame.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx
from motionkit.timing import Track
from motionkit import transitions as tr

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
BED = dict(mood='bright', bpm=80, seed=7)   # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
PX, PY, PW, PH, GAP = 96, 150, 544, 660, 48     # three panels side by side


def panel(i):
    """(x, y, w, h) of panel i"""
    return PX + i * (PW + GAP), PY, PW, PH


def cell(ctx, t, i, name, draw, floor=None):
    """one named panel: `draw(cx, cy)` is clipped to it; floor = height of a ground strip at its foot"""
    x, y, w, h = panel(i)
    C.rect(ctx, x, y, w, h, S.col('panel'), 28)
    with C.bleed():
        ctx.save(); ctx.new_path(); C.rrect(ctx, x, y, w, h, 28); ctx.clip()
        if floor:
            C.rect(ctx, x, y + h - floor, w, floor, C.mixc(S.col('panel'), S.paper, 0.10))
        draw(x + w / 2, y + h / 2)
        ctx.restore()
    look.pill(ctx, name, x + w / 2, y + h + 64, 28, fill='paper', col='ink', fname='mono', shadow=False, tag=f'label {i}')


def shot(title):
    """add the function as the next shot, one bar long, with a heading"""
    def put(fn):
        t0 = len(SHOTS) * BAR

        def run(ctx, t, fn=fn, t0=t0):
            look.backdrop(ctx, t, 'bg')
            amb.specks(ctx, t, 40, seed=3, col='soft', speed=(20, 60))
            fn(ctx, t, t - t0, t0)
            look.label(ctx, title, PX, 104, 34, col='paper', fname='display', align='l')
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + BAR, run))
        return fn
    return put


def hits(t0, i):
    """the two times panel i fires in its bar"""
    return t0 + 0.15 + 0.25 * i, t0 + 1.5 + 0.25 * i


@shot('WEATHER AND SPEED')
def weather(ctx, t, lt, t0):
    """rain with splashes, snow in depth, speed lines: all already going on the first frame"""
    x, y, w, h = panel(0)
    cell(ctx, t, 0, 'vfx.rain', lambda cx, cy: vfx.rain(ctx, t, 80, 'paper', ground=y + h - 90, box=(x - 80, y - 120, w + 160, h + 200), seed=2), floor=90)
    x1, y1, w1, h1 = panel(1)
    cell(ctx, t, 1, 'vfx.snow', lambda cx, cy: vfx.snow(ctx, t, 110, 'paper', box=(x1 - 40, y1 - 40, w1 + 80, h1 + 80), seed=4))
    x2, y2, w2, h2 = panel(2)
    cell(ctx, t, 2, 'vfx.streaks', lambda cx, cy: vfx.streaks(ctx, t, 30, 'secondary', angle=-0.12, box=(x2, y2, w2, h2), seed=5, length=(160, 420), speed=1700))


@shot('ON A HIT')
def on_hit(ctx, t, lt, t0):
    """a ring, a round of rays, and the shape burst that joins them"""
    def one(i, fn):
        def draw(cx, cy):
            for j, h in enumerate(hits(t0, i)):
                fn(cx, cy, h, j)
        return draw
    cell(ctx, t, 0, 'vfx.ring', one(0, lambda cx, cy, h, j: vfx.ring(ctx, t, h, cx, cy, 230, ('paper', 'accent')[j], lw=22)))
    cell(ctx, t, 1, 'vfx.rays', one(1, lambda cx, cy, h, j: vfx.rays(ctx, t, h, cx, cy, 50, 240, 10, ('accent', 'secondary')[j], lw=12, seed=j + 1)))
    cell(ctx, t, 2, 'vfx.pop', one(2, lambda cx, cy, h, j: vfx.pop(ctx, t, h, cx, cy, 230, (('accent', 'primary', 'paper'), ('secondary', 'paper', 'soft'))[j], seed=j + 3)))


@shot('BITS AND CLOUDS')
def bits(ctx, t, lt, t0):
    """sparks that arc and burn out, a poof, the dust of a landing"""
    x, y, w, h = panel(0)

    def sparks(cx, cy):
        for j, hh in enumerate(hits(t0, 0)):
            vfx.sparks(ctx, t, hh, cx, y + h - 110, 26, ('accent', 'paper')[j], seed=j + 1, dur=1.0)

    def poof(cx, cy):
        for j, hh in enumerate(hits(t0, 1)):
            vfx.puffs(ctx, t, hh, cx, cy, 8, ('paper', 'soft')[j], r=74, reach=150, seed=j + 5)

    def land(cx, cy):
        gy = y + h - 90
        a, b = hits(t0, 2)
        fall = lambda hit: 1 - C.in_cubic(C.lin(t, hit - 0.3, hit))                 # 1 up in the air, 0 on the ground
        lift = fall(a) if t < a else C.smooth(C.lin(t, a + 0.45, a + 0.95)) * fall(b)   # it falls, is lifted, falls again
        dy, up = -420 * lift, 0.0
        sx, sy = C.squash(t, [a, b], 0.16)
        with C.at(ctx, cx, gy + dy - 700 * up, sx=sx, sy=sy):
            C.rect(ctx, -70, -140, 140, 140, S.primary, 22)
        for hit in (a, b):
            vfx.dust(ctx, t, hit, cx, gy, 'paper', seed=3)

    cell(ctx, t, 0, 'vfx.sparks', sparks, floor=110)
    cell(ctx, t, 1, 'vfx.puffs', poof)
    cell(ctx, t, 2, 'vfx.dust', land, floor=90)


@shot('COMIC AND LIGHT')
def comic(ctx, t, lt, t0):
    """the star behind a punch, lightning, a glint"""
    x, y, w, h = panel(1)

    def star(cx, cy):
        a, b = hits(t0, 0)
        vfx.impact_star(ctx, t, a + 0.1, cx, cy, 210, 'accent', hold=0.55, seed=2, inner='paper')
        vfx.impact_star(ctx, t, b + 0.1, cx, cy, 210, 'primary', n=9, hold=0.55, seed=5, inner='accent')

    def strike(cx, cy):
        for j, hh in enumerate(hits(t0, 1)):
            vfx.bolt(ctx, t, hh, (cx - 90 + 180 * j, y - 20), (cx + 40 - 80 * j, y + h - 60), ('paper', 'accent')[j], seed=j + 2, dur=0.7)
            vfx.ring(ctx, t, hh + 0.07, cx + 40 - 80 * j, y + h - 60, 130, ('paper', 'accent')[j], lw=12, dur=0.45)

    def gl(cx, cy):
        C.circle(ctx, cx, cy, 150, S.accent)                    # a coin
        C.circle(ctx, cx, cy, 112, C.mixc(S.accent, S.ink, 0.14))
        a, b = hits(t0, 2)
        vfx.glint(ctx, t, a, cx - 70, cy - 80, 96, 'paper')
        vfx.glint(ctx, t, a + 0.35, cx + 96, cy + 40, 60, 'paper')
        vfx.glint(ctx, t, b, cx + 60, cy - 96, 96, 'paper')
        vfx.glint(ctx, t, b + 0.35, cx - 90, cy + 66, 60, 'paper')

    cell(ctx, t, 0, 'vfx.impact_star', star)
    cell(ctx, t, 1, 'vfx.bolt', strike, floor=60)
    cell(ctx, t, 2, 'vfx.glint', gl)


@shot('SHINE AND TRAILS')
def trails(ctx, t, lt, t0):
    """a band of light across a card, the arc of a swing, the ribbon behind a moving point"""
    def sh(cx, cy):
        box = (cx - 190, cy - 120, 380, 240)
        path = lambda: C.rrect(ctx, *box, 30)
        ctx.new_path(); path(); C.fill(ctx, S.soft)
        C.rect(ctx, cx - 150, cy - 70, 120, 34, C.alpha(S.paper, 0.85), 10)
        C.rect(ctx, cx - 150, cy + 40, 300, 26, C.alpha(S.ink, 0.35), 10)
        for hh in hits(t0, 0):
            ctx.new_path()
            vfx.shine(ctx, t, hh, path, box, 'paper', dur=0.8)

    def sw(cx, cy):
        a, b = hits(t0, 1)
        k = C.inout(C.lin(t, a - 0.05, a + 0.22)) - C.inout(C.lin(t, b - 0.05, b + 0.22))     # the bat swings over, then back
        ang = -2.5 + 2.9 * k
        C.line(ctx, [(cx, cy + 60), (cx + math.cos(ang) * 230, cy + 60 + math.sin(ang) * 230)], S.accent, 26)
        C.circle(ctx, cx, cy + 60, 26, S.paper)
        vfx.swoosh(ctx, t, a - 0.03, cx, cy + 60, 215, -2.5, 0.4, 'paper', lw=30, dur=0.42)
        vfx.swoosh(ctx, t, b - 0.03, cx, cy + 60, 215, 0.4, -2.5, 'paper', lw=30, dur=0.42)

    def rb(cx, cy):
        fn = lambda u: (cx + 190 * math.sin(u * 2.6 + 0.4), cy + 230 * math.sin(u * 3.7))
        vfx.ribbon(ctx, fn, t, 'secondary', w=34, length=0.42)
        C.circle(ctx, *fn(t), 12, S.paper)

    cell(ctx, t, 0, 'vfx.shine', sh)
    cell(ctx, t, 1, 'vfx.swoosh', sw)
    cell(ctx, t, 2, 'vfx.ribbon', rb)


@shot('FIRE, SMOKE, LIGHT')
def burn(ctx, t, lt, t0):
    """smoke from a chimney, flat flames with embers, a spotlight and a beam"""
    x, y, w, h = panel(0)

    def sm(cx, cy):
        gy = y + h - 80
        vfx.smoke(ctx, t, cx - 30, gy - 170, 'muted', seed=2, rise=420, wind=90)
        C.rect(ctx, cx - 70, gy - 170, 80, 170, S.primary, 8)
        C.rect(ctx, cx - 82, gy - 186, 104, 30, C.mixc(S.primary, S.ink, 0.25), 8)

    def fr(cx, cy):
        gy = y + h - 80
        vfx.fire(ctx, t, cx, gy - 20, 250, 360, seed=3)
        vfx.embers(ctx, t, cx, gy - 220, 200, 'accent', seed=4)
        C.rect(ctx, cx - 150, gy - 34, 300, 36, C.mixc(S.col('panel'), S.ink, 0.5), 16)

    def li(cx, cy):
        gy = y + h - 80
        sway = 110 * C.noise1(t * 0.45, 3)
        vfx.spotlight(ctx, cx, y - 10, cx + sway, gy + 30, 0.2, 'paper', 0.3)
        k = C.out_cubic(C.lin(lt, 0.3, 0.75)) * (1 - C.smooth(C.lin(lt, 2.3, 2.7)))
        vfx.beam(ctx, (x + 2 * (PW + GAP) + 40, cy - 60), (x + 2 * (PW + GAP) + w - 40, cy - 150), k, 'secondary', 12, a_=1 - C.smooth(C.lin(lt, 2.3, 2.7)))

    cell(ctx, t, 0, 'vfx.smoke', sm, floor=80)
    cell(ctx, t, 1, 'vfx.fire + embers', fr, floor=80)
    cell(ctx, t, 2, 'spotlight + beam', li, floor=80)


@shot('LOOK HERE')
def look_here(ctx, t, lt, t0):
    """focus lines round one thing, and everything at once on the last hit"""
    cx, cy = C.W / 2, C.H / 2 + 20
    k = C.out_cubic(C.lin(lt, 0.0, 0.5))
    vfx.focus_lines(ctx, t, cx, cy, 46, 'panel', inner=C.mix(900, 400, k), seed=3)
    vfx.impact_star(ctx, t, t0 + 0.75, cx, cy, 330, 'accent', n=14, hold=3.0, seed=4, inner='paper')
    vfx.pop(ctx, t, t0 + 0.75, cx, cy, 520, ('primary', 'secondary', 'paper'), n=12, dur=0.8)
    s = C.land(t, t0 + 0.75, 0.2)
    if s > 0.01:
        with C.at(ctx, cx, cy, scale=s):
            look.title(ctx, 'VFX', 0, 52, 150, 'ink', shadow=False)
    for i, (dx, dy) in enumerate(((-560, -250), (540, -210), (-500, 260), (580, 250))):
        vfx.pop(ctx, t, t0 + 1.5 + 0.2 * i, cx + dx, cy + dy, 150, ('secondary', 'accent', 'paper'), seed=i)
        vfx.glint(ctx, t, t0 + 2.2 + 0.1 * i, cx + dx * 0.5, cy + dy * 0.9, 70, 'paper')


DUR = len(SHOTS) * BAR
FADES = (0.5, 0.9)      # the fade to black is short: the last words land late
TRACK = Track(**music.grid(DUR, 'bright', 80))

# smoke rolls over the picture into the fire and smoke shot (a film over 20 s has a designed seam)
SEAMS = {5 * BAR: tr.veil('smoke')}


def post(fr, t):
    return fx.vignette(fr, 0.16)
