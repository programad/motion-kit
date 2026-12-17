"""MOVES REEL: every entrance, exit and emphasis of motionkit/moves.py on the same small card, each named.

    python -m motionkit.render examples/moves-reel/film.py --check
    python -m motionkit.render examples/moves-reel/film.py --sheet out/moves-sheet.png
    python -m motionkit.render examples/moves-reel/film.py --out out/moves-reel.mp4 --max-mb 10

Two bars of the music bed per shot. The card is the same everywhere, so the only difference is the move; one
starts every half beat, in reading order. The last shot is a small scene made of nothing but these calls.
"""
import math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, amb, music, vfx, fx, moves
from motionkit.timing import Track
from motionkit import transitions as tr

S = style.load('brand.json')
BAR = 3.0                                   # 80 bpm, four beats a bar
BEAT = 0.75
LEN = 2 * BAR
BED = dict(mood='bright', bpm=80, seed=8)   # a light, low bed made in code (docs/RULES.md, Music beds)
SHOTS = []
COLS = ('accent', 'secondary', 'primary')
TOP = ('swing', 'unfold')                   # moves that turn about the top edge


def shot(title):
    """add the function as the next shot, two bars long, with a heading"""
    def put(fn):
        t0 = len(SHOTS) * LEN

        def run(ctx, t, fn=fn, t0=t0):
            look.backdrop(ctx, t, 'bg')
            amb.bokeh(ctx, t, 9, seed=int(t0) + 1, col='soft', alpha=0.10, speed=26)
            amb.specks(ctx, t, 44, seed=3, col='soft', speed=(30, 80))
            vfx.streaks(ctx, t, 16, 'panel', angle=-0.1, seed=int(t0) + 2, speed=1500, lw=(6, 16), a=0.9)
            fn(ctx, t, t - t0)
            look.label(ctx, title, 96, 104, 34, col='paper', fname='display', align='l')
        run.__doc__ = fn.__doc__
        SHOTS.append((t0, t0 + LEN, run))
        return fn
    return put


def card(ctx, x, y, col, s=1.0):
    """the thing that moves: a card with a mark in one corner, so a turn and a flip can be read"""
    w, h = 150 * s, 110 * s
    C.rect(ctx, x - w / 2, y - h / 2, w, h, S.col(col), 20 * s)
    C.circle(ctx, x - w / 2 + 34 * s, y - h / 2 + 32 * s, 13 * s, S.paper)
    C.line(ctx, [(x - w / 2 + 26 * s, y + h / 2 - 28 * s), (x + w / 2 - 26 * s, y + h / 2 - 28 * s)], C.alpha(S.paper, 0.7), 8 * s)


def cells(n, cols):
    """the centres of n tiles in rows of `cols`, in reading order"""
    rows = math.ceil(n / cols)
    out = []
    for i in range(n):
        r, c = divmod(i, cols)
        in_row = min(cols, n - r * cols)
        gx = 1728 / cols
        x = 960 + (c - (in_row - 1) / 2) * gx
        y = 200 + (r + 0.5) * (800 / rows) - 20
        out.append((x, y))
    return out


def tile(ctx, x, y, name, tw):
    """the place a card lives in, with the name of its move under it"""
    C.rect(ctx, x - tw / 2, y - 105, tw, 250, C.alpha(S.col('panel'), 0.85), 22)
    look.label(ctx, name, x, y + 118, 24, col='paper', fname='mono')


@shot('ENTRANCES: moves.enter')
def entrances(ctx, t, lt):
    """fourteen ways in, each landing on a half beat"""
    pts = cells(len(moves.ENTER), 7)
    for i, (kind, (x, y)) in enumerate(zip(moves.ENTER, pts)):
        with moves.enter(ctx, x, y, lt, -0.3 + i * 0.04, ('rise', 'drop')[i // 7], dur=0.7, dist=1.6):   # the hook: the tiles arrive
            tile(ctx, x, y, kind, 220)
    for i, (kind, (x, y)) in enumerate(zip(moves.ENTER, pts)):
        t0 = BEAT + i * BEAT / 2
        py = y - 55 if kind in TOP else y
        with moves.enter(ctx, x, py, lt, t0, kind, land=True, dist=0.6):
            card(ctx, x, y, COLS[i % 3])


@shot('EXITS: moves.leave')
def exits(ctx, t, lt):
    """eleven ways out; then they all come back, to go again"""
    pts = cells(len(moves.LEAVE), 6)
    for i, (kind, (x, y)) in enumerate(zip(moves.LEAVE, pts)):
        tile(ctx, x, y, kind, 250)
    for i, (kind, (x, y)) in enumerate(zip(moves.LEAVE, pts)):
        t1 = BEAT + i * BEAT / 2
        back = 5.25                                       # all back on the seventh beat
        if lt < back - 0.4:
            with moves.leave(ctx, x, y, lt, t1, kind, dist=0.6):
                card(ctx, x, y, COLS[i % 3])
        else:
            with moves.enter(ctx, x, y, lt, back, 'pop', land=True):
                card(ctx, x, y, COLS[i % 3])


@shot('EMPHASIS: moves.emphasis')
def emphases(ctx, t, lt):
    """twelve ways to ask for a look: once each, then rest"""
    pts = cells(len(moves.EMPHASIS), 6)
    for i, (kind, (x, y)) in enumerate(zip(moves.EMPHASIS, pts)):
        tile(ctx, x, y, kind, 250)
        t0 = BEAT / 2 + i * BEAT / 2
        with moves.emphasis(ctx, x, y, lt, t0, kind):
            card(ctx, x, y, COLS[i % 3])
        if abs(lt - t0 - 0.05) < 0.6:                     # a small ring says which one is going
            vfx.ring(ctx, lt, t0, x, y, r=120, col='paper', dur=0.6, lw=5)


@shot('A WHOLE LIFE: moves.life')
def lives(ctx, t, lt):
    """a small scene made of these calls only: things arrive, one is pointed at, they go"""
    ys = 640
    C.rect(ctx, 150, 400, 1620, 480, C.alpha(S.col('panel'), 0.85), 36)          # the stage stays: the picture is never bare
    spec = [(420, 'left', 'left', 0.75), (780, 'drop', 'fall', 1.5), (1140, 'spin', 'shrink', 2.25), (1500, 'right', 'right', 3.0)]
    for i, (x, ein, eout, t0) in enumerate(spec):
        t1 = 5.3 + i * 0.12
        with moves.life(ctx, x, ys + 110, lt, t0 - 0.5, t1, ein, eout):
            with moves.emphasis(ctx, x, ys, lt, 3.75 + i * BEAT / 2, ('nod', 'tada', 'jello', 'heartbeat')[i]):
                card(ctx, x, ys, COLS[i % 3], 1.9)
    with moves.enter(ctx, 960, 250, lt, -0.2, 'rise', dur=0.6):
        look.pill(ctx, "moves.life(ctx, x, y, t, t0, t1, 'drop', 'fall')", 960, 250, 30, fill='paper', col='ink', fname='mono', shadow=False, tag='label life')


DUR = len(SHOTS) * LEN
TRACK = Track(**music.grid(DUR, 'bright', 80))

# an iris opens on the card that lives a whole life (a film over 20 s has a designed seam)
SEAMS = {3 * LEN: tr.iris(x=C.W / 2, y=C.H / 2)}


def post(fr, t):
    return fx.vignette(fr, 0.16)
