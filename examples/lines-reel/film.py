"""LINES REEL: the lines of motionkit/lines.py drawing themselves, each call named on screen. A demo and review film.

    python -m motionkit.render examples/lines-reel/film.py --check
    python -m motionkit.render examples/lines-reel/film.py --sheet out/lines-sheet.png
    python -m motionkit.render examples/lines-reel/film.py --out out/lines-reel.mp4 --max-mb 10

Two bars of the music bed per shot. Every line starts on a beat; nothing is there before its pen arrives.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx, lines
from motionkit.timing import Track

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
BEAT = 0.75
LEN = 2 * BAR
BED = dict(mood='bright', bpm=80, seed=14)  # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []


def shot(title):
    """add the function as the next shot, two bars long, with a heading"""
    def put(fn):
        t0 = len(SHOTS) * LEN

        def run(ctx, t, fn=fn, t0=t0):
            look.backdrop(ctx, t, 'bg')
            amb.bokeh(ctx, t, 9, seed=int(t0) + 1, col='soft', alpha=0.10, speed=26)
            amb.specks(ctx, t, 44, seed=3, col='soft', speed=(30, 80))
            vfx.streaks(ctx, t, 22, 'panel', angle=-0.1, seed=int(t0) + 2, speed=1500, lw=(6, 16), a=0.9)
            fn(ctx, t, t - t0)
            look.label(ctx, title, 96, 104, 34, col='paper', fname='display', align='l')
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + LEN, run))
        return fn
    return put


def k_at(lt, t0, dur=0.75):
    return C.smooth(C.lin(lt, t0, t0 + dur))


def name(ctx, s, x, y, lt, t0):
    """the call's name, fading in with its line"""
    f = k_at(lt, t0, 0.4)
    if f > 0.01:
        look.label(ctx, s, x, y, 24, col='paper', fname='mono')
        if f < 1:
            w = C.text_w(s, 24, 'mono') + 20
            C.rect(ctx, x - w / 2, y - 34, w, 46, C.alpha(S.bg, 1 - f))


@shot('LINES THAT DRAW THEMSELVES')
def drawing(ctx, t, lt):
    """a path, a word, a pen filling a shape"""
    wave = lambda: (ctx.move_to(120, 420), ctx.curve_to(360, 180, 520, 660, 760, 420), ctx.curve_to(1000, 180, 1160, 660, 1400, 420),
                    ctx.curve_to(1560, 260, 1700, 300, 1800, 420))
    lines.hatch(ctx, lambda: ctx.rectangle(0, 0, 1920, 1080), (0, 0, 1920, 1080), C.out_cubic(C.lin(lt, -0.25, 0.9)), 'panel', lw=46, gap=120,
                angle=-0.35)                                 # the hook: a broad pen crosses the whole picture
    k = C.inout(C.lin(lt, -0.4, 2.0))
    lines.draw_on(ctx, wave, k, 'panel', 26)
    lines.draw_on(ctx, wave, k, 'secondary', 10)
    lines.draw_on(ctx, wave, C.inout(C.lin(lt, 2.4, 4.4)), 'accent', 10, k0=C.inout(C.lin(lt, 2.4, 4.4)) - 0.18)   # a comet runs it again
    x, y, ang = lines.point(ctx, wave, k)
    if 0 < k < 1:
        with C.at(ctx, x, y, rot=ang):
            C.poly(ctx, [(30, 0), (-16, -18), (-16, 18)]); C.fill(ctx, S.paper)
    name(ctx, 'lines.draw_on  ·  lines.point', 480, 250, lt, 0.2)

    lines.write_on(ctx, 'written', 560, 850, 150, C.lin(lt, 0.75, 3.4), 'paper')
    name(ctx, 'lines.write_on', 560, 960, lt, 0.75)

    star = lambda: C.star_path(ctx, 1440, 760, 190, 86, 5)
    lines.hatch(ctx, star, (1250, 570, 380, 380), C.inout(C.lin(lt, 2.25, 4.6)), 'accent', lw=9, gap=22)
    lines.draw_on(ctx, star, k_at(lt, 1.5, 1.0), 'paper', 8)
    name(ctx, 'lines.hatch', 1440, 1000, lt, 2.25)


def chip(ctx, x, y, w, h, col='panel', text=None):
    C.rect(ctx, x - w / 2, y - h / 2, w, h, S.col(col), 22)
    if text:
        look.label(ctx, text, x, y + 13, 36, col='paper', fname='display')


@shot('MARKS BY HAND')
def marks(ctx, t, lt):
    """the pen that points: circle it, underline it, cross it out, tick it, brace it, call it out"""
    chip(ctx, 330, 380, 380, 150, text='THIS ONE')
    lines.circle_it(ctx, 330, 380, 235, 115, k_at(lt, 0.0, 0.7), 'accent', 9)
    name(ctx, 'lines.circle_it', 330, 560, lt, 0.0)

    look.label(ctx, 'important', 960, 400, 64, col='paper', fname='display')
    w = C.text_w('important', 64, 'display')
    lines.underline(ctx, 960 - w / 2, 960 + w / 2, 425, k_at(lt, 0.75, 0.6), 'secondary', 8)
    name(ctx, 'lines.underline', 960, 560, lt, 0.75)

    chip(ctx, 1590, 380, 380, 150, text='PLAN A')
    lines.cross_out(ctx, 1420, 320, 340, 120, k_at(lt, 1.5, 0.6), 'primary', 12)
    name(ctx, 'lines.cross_out', 1590, 560, lt, 1.5)

    for i, word in enumerate(('write', 'check', 'render')):
        y = 720 + i * 78
        C.rect(ctx, 150, y - 26, 52, 52, S.col('panel'), 10)
        look.label(ctx, word, 230, y + 14, 38, col='paper', fname='text', align='l')
        lines.tick(ctx, 180, y, 50, k_at(lt, 2.25 + i * BEAT / 2, 0.35), 'secondary')
    lines.bracket(ctx, 460, 690, 910, k_at(lt, 3.375, 0.6), 'paper', 6, depth=34, left=False)
    name(ctx, 'lines.tick  ·  lines.bracket', 376, 1000, lt, 2.25)

    C.circle(ctx, 960, 800, 86, S.primary)
    C.circle(ctx, 990, 770, 22, S.paper)
    lines.callout(ctx, (990, 770), (1110, 690), k_at(lt, 3.0, 1.0), 'the detail', 'paper', size=34)
    lines.arrow(ctx, (760, 940), (890, 850), k_at(lt, 3.75, 0.5), 'accent', 9, bend=-0.35)
    name(ctx, 'lines.callout  ·  lines.arrow', 1040, 1000, lt, 3.0)

    lines.arrow(ctx, (1400, 720), (1780, 720), k_at(lt, 3.75, 0.6), 'paper', 10)
    lines.arrow(ctx, (1400, 800), (1780, 800), k_at(lt, 4.125, 0.6), 'secondary', 10, bend=0.3, both=True)
    lines.arrow(ctx, (1400, 900), (1780, 900), k_at(lt, 4.5, 0.6), 'accent', 8, bend=-0.25, dash=(4, 22))
    name(ctx, 'lines.arrow', 1590, 1000, lt, 3.75)


NODES = {'in': (300, 560), 'api': (760, 360), 'queue': (760, 760), 'worker': (1240, 760), 'db': (1240, 360), 'out': (1660, 560)}
WIRES = (('in', 'api', 'elbow', 0.75), ('in', 'queue', 'elbow', 1.125), ('api', 'db', 'straight', 1.5), ('queue', 'worker', 'straight', 1.875),
         ('db', 'out', 'curve', 2.25), ('worker', 'out', 'curve', 2.625))
BW, BH = 220, 110


def wire(ctx, a, b, kind):
    """the path of one connector, for the pulses to run on"""
    def path():
        ctx.move_to(*a)
        mx = (a[0] + b[0]) / 2
        if kind == 'straight':
            ctx.line_to(*b)
        elif kind == 'curve':
            ctx.curve_to(mx, a[1], mx, b[1], b[0], b[1])
        else:
            ctx.line_to(mx, a[1]); ctx.line_to(mx, b[1]); ctx.line_to(*b)
    return path


@shot('DIAGRAMS: CONNECTORS, GRID, PULSES')
def diagram(ctx, t, lt):
    """a grid runs in, boxes are joined one wire after the other, then data runs down the wires"""
    lines.grid(ctx, (96, 190, 1728, 760), C.lin(lt, -0.3, 1.2), 12, 5, 'paper', a=0.12)
    for (a, b, kind, t0) in WIRES:
        pa, pb = (NODES[a][0] + BW / 2, NODES[a][1]), (NODES[b][0] - BW / 2, NODES[b][1])
        lines.connector(ctx, pa, pb, k_at(lt, t0, 0.6), kind, 'paper', 6)
        if lt > t0 + 0.6:
            f = C.smooth(C.lin(lt, t0 + 0.6, t0 + 1.2))
            lines.pulse(ctx, wire(ctx, pa, pb, kind), t + t0, 'accent', n=2, speed=0.45, a=f)
    for i, (nm, (x, y)) in enumerate(NODES.items()):
        chip(ctx, x, y, BW, BH, text=nm.upper())
    x, y = NODES['worker']
    sel = lambda: C.rrect(ctx, x - BW / 2 - 22, y - BH / 2 - 22, BW + 44, BH + 44, 30)
    lines.marching(ctx, sel, t, 'accent', 5, k=k_at(lt, 3.75, 0.75))
    name(ctx, 'lines.grid  ·  lines.connector  ·  lines.pulse  ·  lines.marching', 960, 1000, lt, 0.75)


DUR = len(SHOTS) * LEN
TRACK = Track(**music.grid(DUR, 'bright', 80))


def post(fr, t):
    return fx.vignette(fr, 0.16)
