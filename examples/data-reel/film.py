"""DATA REEL: the numbers and charts of motionkit/data.py, each call named on screen. A demo and review film.

    python -m motionkit.render examples/data-reel/film.py --check
    python -m motionkit.render examples/data-reel/film.py --sheet out/data-sheet.png
    python -m motionkit.render examples/data-reel/film.py --out out/data-reel.mp4 --max-mb 10

Two bars of the music bed per shot. Every figure here is made up for the demo.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx, data, moves
from motionkit.timing import Track

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
BEAT = 0.75
LEN = 2 * BAR
BED = dict(mood='bright', bpm=80, seed=17)  # a light, low bed made in code (docs/RULES.md, Music beds)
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


def tile(ctx, lt, i, x, y, w, h, name, hook=False):
    """a panel with the call's name under it; in the first shot the panels arrive as the hook"""
    def draw():
        C.rect(ctx, x, y, w, h, C.alpha(S.col('panel'), 0.92), 28)
        look.label(ctx, name, x + w / 2, y + h + 48, 24, col='paper', fname='mono')
    if hook:
        with moves.enter(ctx, x + w / 2, y + h / 2, lt, -0.3 + 0.07 * i, 'rise', dur=0.8, dist=1.5):
            draw()
    else:
        draw()


def K(lt, t0, dur=1.5):
    return C.lin(lt, t0, t0 + dur)


@shot('NUMBERS THAT MOVE')
def numbers(ctx, t, lt):
    """a counter, a price, a ring, a gauge, a loading bar"""
    tile(ctx, lt, 0, 96, 170, 840, 330, 'data.count', True)
    with moves.enter(ctx, 516, 335, lt, 0.3, 'fade', dur=0.4):
        data.count(ctx, 0, 12480, K(lt, 0.75, 2.6), 516, 370, 96, 'paper', suffix=' users')

    tile(ctx, lt, 1, 984, 170, 840, 330, 'data.odometer', True)
    with moves.enter(ctx, 1404, 335, lt, 0.3, 'fade', dur=0.4):
        price = C.mix(9.0, 49.0, C.inout(K(lt, 1.5, 3.0)))
        data.odometer(ctx, price, 1404, 375, 110, 'accent', decimals=2, prefix='$ ', min_digits=2)

    tile(ctx, lt, 2, 96, 600, 520, 330, 'data.ring', True)
    with moves.enter(ctx, 356, 765, lt, 0.3, 'fade', dur=0.4):
        k = C.out_cubic(K(lt, 1.5, 1.8))
        data.ring(ctx, 356, 765, 112, 0.72 * k, 'secondary', 'paper', 26)
        data.count(ctx, 0, 72, K(lt, 1.5, 1.8), 356, 790, 60, 'paper', suffix='%')

    tile(ctx, lt, 3, 664, 600, 520, 330, 'data.gauge', True)
    with moves.enter(ctx, 924, 765, lt, 0.3, 'fade', dur=0.4):
        v = 0.82 * (1 - math.exp(-3.2 * max(0, lt - 2.25)) * math.cos(9 * max(0, lt - 2.25))) if lt > 2.25 else 0.0
        data.gauge(ctx, 924, 850, 170, v, needle='paper', zones=[(0.5, 'secondary'), (0.8, 'accent'), (1.0, 'primary')], track='paper')

    tile(ctx, lt, 4, 1232, 600, 592, 330, 'data.progress', True)
    with moves.enter(ctx, 1528, 765, lt, 0.3, 'fade', dur=0.4):
        k = C.inout(K(lt, 0.75, 4.0))
        data.progress(ctx, 1292, 730, 472, 44, k, 'accent', 'paper', t=t)
        data.count(ctx, 0, 100, K(lt, 0.75, 4.0), 1528, 870, 54, 'paper', suffix='%', ease=C.inout)


SALES = [12, 18, 15, 26, 22, 34, 31, 46, 58]
LANGS = ['python', 'rust', 'go', 'cobol']
STARS = [92, 71, 54, 12]


@shot('CHARTS THAT DRAW')
def charts(ctx, t, lt):
    """a line, a donut, a ranking, a timeline"""
    tile(ctx, lt, 0, 96, 170, 840, 330, 'data.line_chart  ·  data.sparkline')
    data.line_chart(ctx, (146, 220, 560, 230), SALES, C.inout(K(lt, 0.0, 2.2)), 'accent', 8)
    data.count(ctx, 0, 58, K(lt, 0.0, 2.2), 880, 330, 70, 'paper', align='r', suffix='k', ease=C.inout)
    data.sparkline(ctx, (760, 380, 120, 60), SALES[::-1], C.inout(K(lt, 1.5, 1.5)), 'secondary')

    tile(ctx, lt, 1, 984, 170, 840, 330, 'data.donut')
    kd = C.inout(K(lt, 0.75, 2.2))
    data.donut(ctx, 1200, 335, 130, [5, 3, 2], kd, pull=0 if lt > 3.4 else None)
    data.donut(ctx, 1560, 335, 130, [4, 4, 2, 1], C.inout(K(lt, 1.5, 2.2)), cols=('accent', 'secondary', 'primary', 'paper'), lw=130)

    tile(ctx, lt, 2, 96, 600, 840, 330, 'data.hbars')
    data.hbars(ctx, (150, 630, 730, 270), STARS, K(lt, 1.5, 2.4), LANGS, cols=('secondary', 'accent'), track='paper', text_col='paper',
               show_values=True, lead=0, size=30)

    tile(ctx, lt, 3, 984, 600, 840, 330, 'data.timeline')
    data.timeline(ctx, 1090, 1720, 740, ['idea', 'build', 'test', 'ship'], C.inout(K(lt, 1.5, 2.25)), 'paper', 'accent', now=3, size=30)


DUR = len(SHOTS) * LEN
FADES = (0.5, 0.8)      # the fade to black is short: the last words land late
TRACK = Track(**music.grid(DUR, 'bright', 80))


def post(fr, t):
    return fx.vignette(fr, 0.16)

FORENSICS = [(1.7, 2.0, 'the counter passes 10,000 at thousands a second: its fifth digit arrives within one frame, as on any fast counter')]
