"""TOGETHER REEL: two people doing things together (motionkit/together.py), one interaction a shot, each named on
screen. A demo and review film.

    python -m motionkit.storyboard examples/together-reel/storyboard.csv --film examples/together-reel/film.py
    python -m motionkit.render examples/together-reel/film.py --check
    python -m motionkit.pace examples/together-reel/film.py
    python -m motionkit.render examples/together-reel/film.py --sheet out/together-reel/sheet.png
    python -m motionkit.preview examples/together-reel/film.py --out out/together-reel

Two walk up to each other and shake hands in the street; a high five in the park; a toast on the beach at sunset;
one points at a balloon and the other follows the arm; a pat on the back in the street; a hug on the platform; a
hand up on the park path; a book passed across a table; a box carried out of the hall on moving day; the first two
walk off together through the park at dusk. A tally in the corner counts the moments. Every contact lands on a
beat of the music bed.
"""
import math, os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, scenes, together as TG, figure as F
from motionkit import transitions as tr
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=11)  # a bright bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CUES = []
PLACES = {}


def place(slug):
    """a scene of scenes/, loaded once"""
    if slug not in PLACES:
        PLACES[slug] = scenes.load(slug)
    return PLACES[slug]


def tags(ctx, title, count):
    """the move's name on a pill at the top left, and the tally of moments together at the top right"""
    w, _ = C.pill_size(title, 34, 'display')
    look.pill(ctx, title, 96 + w / 2, 100, 34, fill='ink', col='paper', fname='display', shadow=False, tag='heading')
    if count:
        s = 'together x%d' % count
        w, _ = C.pill_size(s, 28, 'mono')
        look.pill(ctx, s, C.W - 96 - w / 2, 100, 28, fill='paper', col='ink', fname='mono', shadow=False, tag='tally')


def shot(title, beats, count):
    """add the function as the next shot, `beats` beats long"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0

        def run(ctx, t, fn=fn, t0=t0):
            fn(ctx, t, t0)
            tags(ctx, title, count)
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + beats * BEAT, run))
        return fn
    return put


@contextmanager
def view(ctx, z, x, y):
    """draw inside a slow push about (x, y): z > 1 is closer (the names stay put)"""
    with C.at(ctx, x, y, scale=z):
        ctx.translate(-x, -y)
        yield


def tall(build, ph):
    """a build's own height in px, where pop-sam is ph tall"""
    return ph * F.height_of(build) / F.height_of('pop-sam')


def spark(ctx, t, hit, pt, r, col='accent'):
    """a ring of rays from a contact as it lands, gone in a third of a second (r: its reach, px)"""
    u = (t - hit) / 0.32
    if pt is None or not 0.0 <= u <= 1.0:
        return
    k = C.out_cubic(u)
    C.group(ctx, lambda: look.burst(ctx, pt[0], pt[1], r * (0.3 + 0.7 * k), r * (0.75 + 0.9 * k), 10, col, rot=0.2), 1 - u)


def pair(ctx, kind, x, y, ph, t, hit, a, b, view_=0.0, flash=True, **kw):
    """the two at (x, y), pop-sam ph tall, the move's t0 at `hit`; a small spark where two hands meet (flash)"""
    res = TG.play(ctx, kind, x, y, tall(a, ph), t, hit, a, b, view_, **kw)
    if flash:
        spark(ctx, t, hit, res['contact'], ph * 0.07)
    return res


# ---------------------------------------------------------------------------------------------- 1 walk up, shake hands
T1 = 0.0
H1 = T1 + 6 * BEAT                           # the clasp


@shot('walk up, handshake', 8, 1)
def street(ctx, t, t0):
    """two walk up to each other in the street, stop and shake hands: the clasp on beat 6"""
    sc = place('city-street')
    A = sc.layout()
    x, y = A['walker'][0] + 120, A['walker'][1]
    with view(ctx, 2.2 + 0.4 * C.out_cubic(C.clamp((t - t0) / 2.2)), x, y - A['person_h'] * 0.55):    # the hook: a push in
        scenes.draw(ctx, t, sc, 0.0, lambda c: pair(c, 'walk_up', x, y, A['person_h'], t, H1, 'pop-sam', 'pop-iris', 10.0),
                    traffic=0.0)


CUES += [(H1, 'pop'), (H1 + 0.27, 'tick'), (H1 + 0.63, 'tick')]


# ---------------------------------------------------------------------------------------------- 2 a high five
T2 = T1 + 8 * BEAT
H2 = T2 + BEAT


@shot('high five', 4, 2)
def park_five(ctx, t, t0):
    """a high five on the park path: the slap on the second beat"""
    sc = place('park')
    A = sc.layout()
    x, y = A['path']
    with view(ctx, 1.9 + 0.06 * C.smooth(C.clamp((t - t0) / 2.5)), x - 60, y - A['person_h'] * 0.62):
        scenes.draw(ctx, t, sc, 0.2, lambda c: pair(c, 'high_five', x - 60, y, A['person_h'], t, H2, 'pop-max', 'pop-rui', 20.0))


CUES += [(H2, 'pop')]


# ---------------------------------------------------------------------------------------------- 3 a toast
T4 = T2 + 4 * BEAT
H4 = T4 + 2 * BEAT


@shot('toast', 6, 3)
def beach(ctx, t, t0):
    """a toast at the water's edge at sunset: the glasses meet on the third beat, then each drinks"""
    sc = place('beach')
    A = sc.layout()
    x, y = A['shore']
    x += A['shore_h'] * 0.6
    with view(ctx, 2.0, x, y - A['shore_h'] * 0.55):
        scenes.draw(ctx, t, sc, 0.85, lambda c: pair(c, 'toast', x, y, A['shore_h'], t, H4, 'pop-bruno', 'pop-nana', -15.0),
                    crowd=False)


CUES += [(H4, 'ding')]


# ---------------------------------------------------------------------------------------------- 4 look at that
T5 = T4 + 6 * BEAT
H5 = T5 + 2 * BEAT


def balloon(ctx, t, pt, h):
    """a balloon drifting in the sky where the two look (its string swings)"""
    if pt is None:
        return
    x, y = pt[0] + 14 * math.sin(t * 1.9), pt[1] + 8 * math.sin(t * 1.4 + 1.0)
    r = h * 0.07
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), 'primary', shadow=False)
    ctx.save()
    C.src(ctx, S.ink)
    ctx.set_line_width(2.0)
    ctx.move_to(x, y + r)
    ctx.curve_to(x + r * 0.4, y + r * 2, x - r * 0.4, y + r * 3, x + r * 0.2 * math.sin(t * 3.1), y + r * 4)
    ctx.stroke()
    ctx.restore()


@shot('point at it', 6, 4)
def park_look(ctx, t, t0):
    """one sees a balloon and points; the other follows the arm: the arm is out on the third beat, both heads on it"""
    sc = place('park')
    A = sc.layout()
    x, y = A['path'][0] - 260, A['path'][1]

    def cast(c):
        res = TG.play(c, 'point', x, y, tall('pop-sam', A['person_h']), t, H5, 'pop-sam', 'pop-iris', 0.0)
        balloon(c, t, res['contact'], A['person_h'])
    scenes.draw(ctx, t, sc, 0.45, cast)


CUES += [(H5, 'blip')]


# ---------------------------------------------------------------------------------------------- 5 a pat on the back
T6 = T5 + 6 * BEAT
H6 = T6 + BEAT


@shot('pat on the back', 4, 5)
def street_pat(ctx, t, t0):
    """a pat on the back on the pavement: three pats from the second beat, the one patted looks round"""
    sc = place('city-street')
    A = sc.layout()
    x, y = A['wait'][0], A['wait'][1]
    with view(ctx, 3.0, x - A['person_h'] * 0.2, y - A['person_h'] * 0.55):
        scenes.draw(ctx, t, sc, 0.55, lambda c: pair(c, 'back_pat', x, y, A['person_h'], t, H6, 'pop-max', 'pop-rui', 0.0, flash=False))


CUES += [(H6, 'tick'), (H6 + 0.3, 'tick'), (H6 + 0.6, 'tick')]


# ---------------------------------------------------------------------------------------------- 6 a hug
T7 = T6 + 4 * BEAT
H7 = T7 + 2 * BEAT


@shot('hug', 6, 6)
def platform(ctx, t, t0):
    """a hug on the platform: they step in on the beat before, the squeeze on the third beat"""
    sc = place('train-station')
    A = sc.layout()
    x, y = A['wait'][0] + 80, A['wait'][1]
    with view(ctx, 1.6 + 0.08 * C.smooth(C.clamp((t - t0) / 3.75)), x, y - A['person_h'] * 0.55):
        scenes.draw(ctx, t, sc, 0.3, lambda c: pair(c, 'hug', x, y, A['person_h'], t, H7, 'pop-bruno', 'pop-nana', 25.0, flash=False))


CUES += [(H7, 'thud')]


# ---------------------------------------------------------------------------------------------- 7 a hand up
T_UP = T7 + 6 * BEAT
H_UP = T_UP + 2 * BEAT


@shot('a hand up', 6, 7)
def park_up(ctx, t, t0):
    """one has slipped on the park path and kneels; the other braces a foot back and pulls them up: the grip on the
    second beat"""
    sc = place('park')
    A = sc.layout()
    x, y = A['path'][0] - 330, A['path'][1]
    with view(ctx, 1.7 + 0.08 * C.smooth(C.clamp((t - t0) / 3.75)), x, y - A['person_h'] * 0.5):
        scenes.draw(ctx, t, sc, 0.25, lambda c: pair(c, 'help_up', x, y, A['person_h'], t, H_UP, 'pop-max', 'pop-rui', 20.0))


CUES += [(H_UP, 'pop')]


# ---------------------------------------------------------------------------------------------- 8 across the table
T_TABLE = T_UP + 6 * BEAT
H_TABLE = T_TABLE + 2 * BEAT


@shot('across the table', 6, 8)
def table(ctx, t, t0):
    """both seated at a table drawn from their own builds: a book slides across, the other's hand lands on it on the
    second beat, and draws it home"""
    look.backdrop(ctx, t, 'soft')
    C.rect(ctx, -60, C.H * 0.88, C.W + 120, C.H * 0.2, S.col('floor'))
    with view(ctx, 1.0 + 0.05 * C.smooth(C.clamp((t - t0) / 3.75)), C.W / 2, C.H * 0.6):
        pair(ctx, 'pass_across', C.W / 2, C.H * 0.9, C.H * 0.92, t, H_TABLE, 'pop-bruno', 'pop-nana', 20.0)


CUES += [(H_TABLE, 'blip')]


# ---------------------------------------------------------------------------------------------- 9 carry it together
T_CARRY = T_TABLE + 6 * BEAT
H_CARRY = T_CARRY + 4 * BEAT                         # the first step; the lift three beats before, the box down five after


@shot('carry it together', 10, 9)
def moving_day(ctx, t, t0):
    """moving day in the hall: both bend to the box, lift it level, walk it out in step and set it down together"""
    sc = place('hallway')
    A = sc.layout()
    x, y = A['hall'][0] - 330, A['hall'][1] - 40
    with view(ctx, 1.35, x + 200, y - A['person_h'] * 0.45):
        scenes.draw(ctx, t, sc, 0.5, lambda c: pair(c, 'carry', x, y, A['person_h'], t, H_CARRY, 'pop-sam', 'pop-iris', 30.0,
                                                    flash=False, steps=2))


CUES += [(H_CARRY - 3 * BEAT, 'thud'), (H_CARRY + 5 * BEAT, 'thud')]


# ---------------------------------------------------------------------------------------------- 10 walk off together
T8 = T_CARRY + 10 * BEAT
H8 = T8 + BEAT


@shot('walk off together', 4, 10)
def dusk(ctx, t, t0):
    """the first two walk off together through the park at dusk, in step from the first heel strike"""
    sc = place('park')
    A = sc.layout()
    x, y = A['path'][0] - 520, A['path'][1] + 10
    scenes.draw(ctx, t, sc, 0.9, lambda c: TG.play(c, 'stroll', x, y, tall('pop-sam', A['person_h'] * 0.92), t, H8,
                                                    'pop-sam', 'pop-iris', 50.0, steps=9, start=True), rain=False)


CUES += [(H8, 'whoosh')]


# ---------------------------------------------------------------------------------------------- 11 the end title
T9 = T8 + 4 * BEAT
NAMES = ['walk_up', 'high_five', 'toast', 'point_at', 'back_pat', 'hug', 'help_up', 'pass_across', 'carry', 'stroll']


@shot('motionkit.together', 4, 0)
def end(ctx, t, t0):
    """the names of the moves land one a half beat, then the title"""
    look.backdrop(ctx, t, 'ink')
    for i, n in enumerate(NAMES):
        k = C.enter(t, t0 + 0.1 + i * BEAT / 2)
        if k > 0.01:
            with C.at(ctx, 315 + (i % 4) * 430, 640 + (i // 4) * 120, scale=k):
                look.pill(ctx, n + '()', 0, 0, 34, fill='paper', col='ink', fname='mono', shadow=False, tag='name %d' % i)
    k = C.land(t, t0 + 3 * BEAT)
    if k > 0.01:
        with C.at(ctx, C.W / 2, 420, scale=0.5 + 0.5 * k):
            look.title(ctx, 'TOGETHER', 0, 50, 150, 'accent')


CUES += [(T9 + 0.1 + i * BEAT / 4, 'blip') for i in range(0, len(NAMES), 2)] + [(T9 + 3 * BEAT, 'ding')]

DUR = SHOTS[-1][1]
TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {
    T4: tr.iris(x=C.W / 2, y=C.H * 0.6),
    T6: tr.push(x=C.W / 2, y=C.H / 2),
    T7: tr.dissolve(0.5),
    T_TABLE: tr.wipe(angle=0),
    T9: tr.flash(),
}


def post(fr, t):
    return fx.vignette(fr, 0.12)
