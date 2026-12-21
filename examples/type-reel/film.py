"""TYPE REEL: every move of motionkit/kinetic.py, each named on screen. A demo and review film of kinetic type.

    python -m motionkit.render examples/type-reel/film.py --check
    python -m motionkit.render examples/type-reel/film.py --sheet out/type-sheet.png
    python -m motionkit.render examples/type-reel/film.py --out out/type-reel.mp4 --max-mb 10

One bar of the music bed per shot. Type is read, so each line arrives, rests and leaves; the world behind it
(dust, soft lights, streaks) keeps moving.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx, kinetic as K
from motionkit.timing import Track
from motionkit import transitions as tr

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
BED = dict(mood='bright', bpm=80, seed=11)  # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CX = C.W / 2


def shot(*names):
    """add the function as the next shot, one bar long; the calls it shows are named at the foot"""
    def put(fn):
        t0 = len(SHOTS) * BAR

        def run(ctx, t, fn=fn, t0=t0):
            look.backdrop(ctx, t, 'bg')
            amb.bokeh(ctx, t, 9, seed=len(names) + int(t0), col='soft', alpha=0.10, speed=26)
            amb.specks(ctx, t, 44, seed=3, col='soft', speed=(30, 80))
            vfx.streaks(ctx, t, 16, 'panel', angle=-0.1, seed=int(t0) + 2, speed=1500, lw=(6, 16), a=0.9)
            fn(ctx, t, t0)
            n = len(names)
            for i, name in enumerate(names):
                look.pill(ctx, name, CX + (i - (n - 1) / 2) * 520, 968, 26, fill='paper', col='ink', fname='mono', shadow=False, tag=f'label {i}')
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + BAR, run))
        return fn
    return put


@shot('kinetic.cascade')
def letters(ctx, t, t0):
    """letters arrive one after another: rising, spinning, swinging in from the middle"""
    K.cascade(ctx, 'ONE BY ONE', CX, 330, 120, t, t0 - 0.25, 'paper', way='rise', t1=t0 + 2.55)
    K.cascade(ctx, 'EVERY LETTER', CX, 560, 120, t, t0 + 0.15, 'accent', way='spin', order='centre', t1=t0 + 2.6)
    K.cascade(ctx, 'LANDS', CX, 790, 120, t, t0 + 0.7, 'secondary', way='swing', order='random', gap=0.07, t1=t0 + 2.65)


@shot('kinetic.typewriter', 'kinetic.scramble')
def typed(ctx, t, t0):
    """a typed command with its cursor, and a line that decodes itself"""
    C.rect(ctx, 300, 250, 1320, 200, S.col('panel'), 28)
    K.typewriter(ctx, '$ render film.py --check', 360, 376, 54, t, t0 + 0.1, 'paper', cps=14)
    K.scramble(ctx, 'ZERO FINDINGS', CX, 700, 110, t, t0 + 0.9, 'paper', dur=1.3, hot='secondary', seed=4)


@shot('kinetic.tracking', 'kinetic.highlight', 'kinetic.underline')
def titles(ctx, t, t0):
    """a film title that closes its spacing, a marker bar, a line drawn under a word"""
    K.tracking(ctx, 'A SHORT FILM ABOUT TYPE', CX, 300, 44, t, t0 + 0.05, 'paper', dur=1.6, t1=t0 + 2.6)
    K.highlight(ctx, 'MARK THE POINT', CX, 560, 110, t, t0 + 0.75, 'ink', 'accent')
    K.underline(ctx, 'really', CX, 800, 96, t, t0 + 1.5, 'paper', 'primary', wavy=9)


@shot('kinetic.mask_rise')
def rise(ctx, t, t0):
    """words that come up from behind their own baseline, and leave upward"""
    K.mask_rise(ctx, 'Every word rises', CX, 420, 130, t, t0 + 0.05, 'paper', t1=t0 + 2.45)
    K.mask_rise(ctx, 'from its own line', CX, 660, 130, t, t0 + 0.5, 'accent', t1=t0 + 2.55, down=True)


@shot('kinetic.stack')
def poster(ctx, t, t0):
    """a poster that builds: three lines set to one width"""
    K.stack(ctx, ['SHIP', 'IT ON', 'FRIDAY'], (580, 120, 760, 720), t, t0 + 0.0, ('paper', 'accent', 'primary'), t1=t0 + 2.6)


@shot('kinetic.swap', 'kinetic.fill_up')
def slot(ctx, t, t0):
    """one slot whose word rolls over, and a number that fills like a glass"""
    w = C.text_w('WE WANT IT ', 96, 'display')
    C.text(ctx, 'WE WANT IT', 250, 420, 96, S.paper, 'display', 'l')
    K.swap(ctx, ['FAST', 'CHEAP', 'GOOD'], 250 + w, 420, 96, t, [t0 + 0.1, t0 + 1.05, t0 + 2.0], 'accent')
    k = C.inout(C.lin(t, t0 + 0.2, t0 + 2.4)) * 0.87
    K.fill_up(ctx, '87%', 1420, 760, 230, k, t, 'secondary', 'muted')


@shot('kinetic.slam', 'kinetic.wave')
def land(ctx, t, t0):
    """one word that lands on the beat and rings, one that floats"""
    hit = t0 + 0.75
    vfx.ring(ctx, t, hit, CX, 400, 520, 'accent', lw=30, dur=0.7)
    vfx.rays(ctx, t, hit, CX, 400, 330, 560, 14, 'primary', lw=18, dur=0.6, seed=3)
    K.slam(ctx, 'DONE', CX, 500, 250, t, hit, 'paper', big=1.8)
    a = C.smooth(C.lin(t, t0 + 1.05, t0 + 1.4))              # whole 1.6 s before the end: the last words hold
    C.group(ctx, lambda: K.wave(ctx, 'and it floats', CX, 800, 84, t, 'secondary'), a)


SHOTS[-1] = (SHOTS[-1][0], SHOTS[-1][1] + 1.0, SHOTS[-1][2])      # the last words are read, then the film fades out
DUR = SHOTS[-1][1]
FADES = (0.5, 1.0)
TRACK = Track(**music.grid(DUR, 'bright', 80))
HOLDS = []
SEAMS = {4 * BAR: tr.brush()}           # a brush stroke paints the poster in (a film over 20 s has a designed seam)


def post(fr, t):
    return fx.vignette(fr, 0.16)
