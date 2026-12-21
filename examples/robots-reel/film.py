"""ROBOTS REEL: a house robot's day, one thing it can do a shot, each named on screen (motionkit/robots.py). A demo
and review film.

    python -m motionkit.storyboard examples/robots-reel/storyboard.csv --film examples/robots-reel/film.py
    python -m motionkit.render examples/robots-reel/film.py --check
    python -m motionkit.pace examples/robots-reel/film.py
    python -m motionkit.render examples/robots-reel/film.py --sheet out/robots-reel/sheet.png
    python -m motionkit.preview examples/robots-reel/film.py --out out/robots-reel

It switches on off its charger in the hall and reads the day's four jobs off a tablet held in both hands; walks away
down a server room's aisle in the red of an alarm, getting smaller as it goes, and turns to a rack; scans it while a
small desk robot welds, and the lights go green; sweeps the kitchen with a broom; shakes its head at a coffee and
nods at a battery; carries a parcel down the garden path and hands it to the neighbour; then the whole family dances
on the beat in the living room. A tally in the corner counts the jobs. Every hit lands on a beat of the music bed.
"""
import math, os, sys
from contextlib import contextmanager
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, music, fx, scenes, robots as R, figure as F
from motionkit import transitions as tr
from motionkit.timing import Track

S = style.load('brand.json')
BPM = 96
BEAT = 60 / BPM                             # 0.625 s
BAR = 4 * BEAT                              # 2.5 s
BED = dict(mood='bright', bpm=BPM, seed=23)  # a bright bed made in code (docs/RULES.md, Music beds)
SHOTS = []
CUES = []
PLACES = {}
JOBS = []                                   # [(t, jobs done from then)]: the tally
LABELS = []                                 # [(t0, t1, name, tally)] of each shot, for the overlay
HERO = 'accent'                             # the house robot's body colour, apart from every room's blues


def place(slug):
    """a scene of scenes/, loaded once"""
    if slug not in PLACES:
        PLACES[slug] = scenes.load(slug)
    return PLACES[slug]


def jobs_at(t):
    """(jobs done at t, when the last one was ticked off)"""
    n, t1 = 0, -9.0
    for tj, nj in JOBS:
        if t >= tj:
            n, t1 = nj, tj
    return n, t1


def tags(ctx, t, title, tally, a=1.0, ta=1.0):
    """the function's name on a pill at the top left (at strength a); the tally of jobs done at the top right (at
    strength ta; it punches as it ticks)"""
    def heading():
        w, _ = C.pill_size(title, 34, 'mono')
        look.pill(ctx, title, 96 + w / 2, 100, 34, fill='ink', col='paper', fname='mono', shadow=False, tag='heading')

    def count():
        n, t1 = jobs_at(t)
        s = 'jobs %d/4' % n
        w, _ = C.pill_size(s, 28, 'mono')
        k = 1.0 + 0.3 * (1 - C.smooth(C.lin(t, t1, t1 + 0.35)))
        with C.at(ctx, C.W - 96, 100, scale=k):              # it grows from its right edge, inside the safe area
            look.pill(ctx, s, -w / 2, 0, 28, fill='accent' if k > 1.01 else 'paper', col='ink', fname='mono', shadow=False, tag='tally')
    C.group(ctx, heading, a)
    if tally:
        C.group(ctx, count, ta)


def shot(title, beats, tally=True):
    """add the function as the next shot, `beats` beats long"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0

        def run(ctx, t, fn=fn, t0=t0):
            fn(ctx, t, t0)                                      # its name and the tally: the overlay, above the seams
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__      # the contact sheet names each cell by it
        SHOTS.append((t0, t0 + beats * BEAT, run))
        LABELS.append((t0, t0 + beats * BEAT, title, tally))
        return fn
    return put


@contextmanager
def view(ctx, z, x, y):
    """draw inside a slow push about (x, y): (x, y) stays put on the screen, z > 1 is closer (the names stay put)"""
    with C.at(ctx, x, y, scale=z):
        ctx.translate(-x, -y)
        yield


@contextmanager
def aim(ctx, z, x, y):
    """draw inside a camera that looks at (x, y) of the place, z times closer: that point is the frame's middle"""
    with C.at(ctx, C.W / 2, C.H / 2, scale=z):
        ctx.translate(-x, -y)
        yield


def cropped(fn, ctx, *a, **kw):
    """draw a character the camera crops on purpose (a close-up cuts it at the chest or the knees): it may cross the
    frame's edge (core.bleed)"""
    with C.bleed():
        return fn(ctx, *a, **kw)


def bubble(ctx, x, y, r, k, icon, side=1):
    """a round thought bubble over (x, y) that pops in by k (0..1), with icon(ctx, x, y, r) inside; its tail trails
    down to the `side` (1 right, -1 left)"""
    if k <= 0.01:
        return
    with C.at(ctx, x, y, scale=k):
        look.block(ctx, lambda: ctx.arc(0, 0, r, 0, C.TAU), 'paper')
        look.block(ctx, lambda: ctx.arc(side * r * 0.62, r * 1.12, r * 0.16, 0, C.TAU), 'paper', shadow=False)
        look.block(ctx, lambda: ctx.arc(side * r * 0.9, r * 1.45, r * 0.09, 0, C.TAU), 'paper', shadow=False)
        icon(ctx, 0, 0, r)


def mug(ctx, x, y, r):
    """a mug of coffee with steam (a bubble icon)"""
    look.block(ctx, lambda: ctx.arc(x + r * 0.32, y + r * 0.1, r * 0.2, 0, C.TAU), 'wood', shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - r * 0.42, y - r * 0.2, r * 0.7, r * 0.66, r * 0.1), 'wood', shadow=False)
    C.circle(ctx, x + r * 0.32, y + r * 0.1, r * 0.09, S.col('paper'))
    for i in (-1, 1):
        look.ink(ctx, lambda: (ctx.move_to(x - r * 0.07 + i * r * 0.16, y - r * 0.3),
                               ctx.curve_to(x + i * r * 0.16 + r * 0.05, y - r * 0.42, x + i * r * 0.16 - r * 0.15, y - r * 0.52,
                                            x - r * 0.07 + i * r * 0.16, y - r * 0.66)), lw=3, col='muted')


def note(ctx, x, y, r):
    """two quavers on a beam (a list icon for the dance)"""
    for dx in (-0.3, 0.3):
        look.block(ctx, lambda: ctx.arc(x + dx * r, y + 0.42 * r, 0.2 * r, 0, C.TAU), 'ink', shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, x + dx * r + 0.12 * r, y - 0.5 * r, 0.09 * r, 0.95 * r, 1), 'ink', shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - 0.18 * r, y - 0.56 * r, 0.69 * r, 0.2 * r, 2), 'ink', shadow=False)


def parcel(ctx, x, y, ang, size):
    """the neighbour's parcel held at x, y (a cardboard box with a tape band and a label), level whatever the hand
    does; size is a robot hand's width, as handover() gives it"""
    w = size * R.PARCEL
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - w * 0.36, w, w * 0.72, w * 0.08), 'wood')
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.07, y - w * 0.36, w * 0.14, w * 0.72, 1), 'sand', shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x + w * 0.14, y - w * 0.04, w * 0.26, w * 0.18, 2), 'paper', shadow=False)


# ---------------------------------------------------------------------------------------------- 1 boot in the hall
T1 = 0.0
B1 = T1 + 2 * BEAT                          # the face comes on


@shot('boot_at()', 4, tally=False)
def boot(ctx, t, t0):
    """it wakes on its charger in the hall: the screen loads on the first beat, the face is up on the third, it waves on
    the fourth (the cable lets go)"""
    sc = place('hallway')
    A = sc.layout()
    x, y, s = 1090, 950, A['person_h'] * 1.0
    b = R.boot_at(t, t0 + 0.1, 1.6, then='happy')
    if t >= t0 + 3 * BEAT - 0.1:
        b['pose'] = R.pose_at([(-1e9, 'idle'), (t0 + 3 * BEAT - 0.1, 'wave')], t, 0.3, R.servo)
    ck = 1 - C.smooth(C.lin(t, t0 + 2 * BEAT, t0 + 2.6 * BEAT))
    z = 2.3 - 0.35 * C.out_cubic(C.clamp((t - t0) / (4 * BEAT)))
    with aim(ctx, z, 1020, 600):
        scenes.draw(ctx, t, sc, 0.0, lambda c: cropped(R.robot, c, x, y, s, 'android', t=t, seed=3, state='charging' if ck > 0 else None,
                                                        state_k=ck, body=HERO, **b), post=0.0)


CUES += [(T1 + 0.35, 'blip'), (B1, 'ding'), (T1 + 3 * BEAT, 'pop')]


# ---------------------------------------------------------------------------------------------- 2 the day's list
T2 = T1 + 4 * BEAT
ICONS = ('wrench', 'broom', 'parcel', 'note')


def job_icon(ctx, name, x, y, r):
    """the icon of one job on the list"""
    if name == 'wrench':
        R.gear(ctx, 'wrench', x - r * 0.1, y + r * 0.1, -0.8, r * 0.34)
    elif name == 'broom':                       # 12.3 hand widths long, laid corner to corner
        z = r * 0.12
        R.gear(ctx, 'broom', x + 3.1 * z, y - 3.1 * z, 0.75 * math.pi, z)
    elif name == 'parcel':
        R.crate(ctx, x, y + r * 0.1, r * 1.2, col='wood')
    else:
        note(ctx, x, y, r * 0.9)


@shot("hold2('tablet')", 4)
def tablet(ctx, t, t0):
    """it reads the day off a tablet held in both hands: the four jobs pop up on the half beats, then it nods"""
    sc = place('hallway')
    A = sc.layout()
    x, y, s = 1090, 950, A['person_h'] * 1.0
    k = C.smooth(C.lin(t, t0, t0 + 0.4))
    h2 = R.hold2('tablet', x, y, s, 'android', t=t, k=k, seed=2)
    g = R.gesture('nod', t, t0 + 3 * BEAT)
    with aim(ctx, 1.45, 920, 615):
        scenes.draw(ctx, t, sc, 0.0, lambda c: R.robot(c, x, y, s, 'android', 'happy', t=t, seed=3, body=HERO, look_at=(0.0, 0.7), **h2, **g), post=0.0)
    cx, cy, cw, ch = 470, 300, 520, 600                    # the list, on the left
    kk = C.enter(t, t0 + 0.15, 0.35)
    with C.at(ctx, cx + cw / 2, cy + ch / 2, scale=kk):
        look.block(ctx, lambda: C.rrect(ctx, -cw / 2, -ch / 2, cw, ch, 28), 'paper')
        for i, name in enumerate(ICONS):
            ki = C.enter(t, t0 + BEAT * (1 + i * 0.5), 0.3)
            if ki < 0.01:
                continue
            ry = -ch / 2 + 95 + i * 135
            with C.at(ctx, -cw / 2 + 90, ry, scale=ki):
                look.block(ctx, lambda: ctx.arc(0, 0, 52, 0, C.TAU), ('soft', 'sand', 'sky', 'glow')[i], shadow=False)
                job_icon(ctx, name, 0, 0, 52)
            look.block(ctx, lambda: C.rrect(ctx, -cw / 2 + 170, ry - 14, (cw - 260) * ki, 28, 14), 'muted', shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, cw / 2 - 70, ry - 20, 40 * ki, 40, 8), 'bg', shadow=False)


CUES += [(T2 + BEAT * (1 + i * 0.5), 'tick') for i in range(4)] + [(T2 + 3 * BEAT, 'blip')]


# ---------------------------------------------------------------------------------------------- 3 down the aisle
T3 = T2 + 4 * BEAT
HZ = 570.0                                  # the server room's horizon (its floor's lines meet at the frame's middle)
PATH3 = [(840, 1032), (960, 960), (960, 835), (790, 835)]


def walk3(t, t0):
    """the robot's place on the aisle at t: route() on a floor in perspective"""
    return R.route('android', 700, t, t0 + 0.1, PATH3, speed=1.25, depth=0.42, horizon=HZ)


@shot("route(horizon=)", 6)
def aisle(ctx, t, t0):
    """it walks away down the aisle in the red of the alarm, seen from behind and getting smaller, and turns to a rack
    on the left"""
    sc = place('server-room')
    m = walk3(t, t0)

    def cast(c):
        R.robot(c, m['x'], m['y'], m['s'], 'android', 'worried', t=t, seed=3, body=HERO, dist=m['dist'], walk=m['walk'], facing=m['facing'],
                turn=m['turn'], lean=m['lean'], crouch=m['crouch'], steps=m['steps'])
    with view(ctx, 1.0 + 0.06 * C.smooth(C.clamp((t - t0) / (6 * BEAT))), C.W / 2, HZ):
        scenes.draw(ctx, t, sc, 1.0, cast)


CUES += [(T3, 'whoosh')] + [(T3 + BEAT * (i + 1), 'tick') for i in range(4)]


# ---------------------------------------------------------------------------------------------- 4 at the rack
T4 = T3 + 6 * BEAT
FIX = T4 + 4 * BEAT                         # the lights go green


@shot("gear() + tool=", 6)
def rack(ctx, t, t0):
    """at the rack it sweeps a scanner over the lights while the desk robot welds below; on the fourth beat the alarm
    stops and every light goes green"""
    sc = place('server-room')
    dial = 1.0 - C.smooth(C.lin(t, FIX - 0.25, FIX + 0.1))
    x, y, s = 640, 770, 300
    scan = C.smooth(C.lin(t, t0 + 0.2, t0 + 0.7)) * (1 - C.smooth(C.lin(t, FIX, FIX + 0.4)))
    tgt = (548 + 8 * math.sin(C.TAU * (t - t0) / (2 * BEAT)), 575 + 55 * math.sin(C.TAU * (t - t0) / (4 * BEAT)))
    expr = 'scan' if t < FIX else 'proud'
    dx, dy, ds = 470, 850, 175
    weld = C.smooth(C.lin(t, t0 + BEAT, t0 + 1.4 * BEAT)) * (1 - C.smooth(C.lin(t, FIX - 0.2, FIX)))

    def cast(c):
        R.robot(c, dx, dy, ds, 'desk', 'deadpan' if t < FIX else 'happy', t=t, seed=5, body='secondary', facing=-1, turn=0.45,
                reach={'l': (392, 760)}, reach_k=C.smooth(C.lin(t, t0 + 0.4, t0 + 0.9)), tool={'l': 'welder'}, tool_k=weld)
        R.robot(c, x, y, s, 'android', expr, t=t, seed=3, body=HERO, facing=-1, turn=0.55, reach={'l': tgt}, reach_k=scan, hand={'l': 'grip'},
                held={'l': R.holding('scanner', t, scan)}, look_at=(-0.8, 0.0))
    with aim(ctx, 2.05, 760, 620):
        scenes.draw(ctx, t, sc, dial, cast)


CUES += [(T4 + BEAT, 'blip'), (FIX, 'ding')]
JOBS += [(FIX, 1)]


# ---------------------------------------------------------------------------------------------- 5 sweep the kitchen
T5 = T4 + 6 * BEAT
SWEPT = T5 + 5 * BEAT


@shot("hold2('broom')", 6)
def sweep(ctx, t, t0):
    """it sweeps the kitchen floor in two hands, a stroke every two beats, while the little one on the table cheers it
    on; the floor is done on the fifth beat"""
    sc = place('home-kitchen')
    A = sc.layout()
    x, y, s = 700, 960, A['person_h'] * 1.02
    k = C.smooth(C.lin(t, t0, t0 + 0.3)) * (1 - C.smooth(C.lin(t, SWEPT - 0.2, SWEPT + 0.2)))
    h2 = R.hold2('broom', x, y, s, 'android', t=(t - t0) * 0.8 / 0.9 + 0.1, k=k, seed=0)
    tx, ty = A['table']
    cheer = R.pose_at([(-1e9, 'idle'), (SWEPT, 'cheer')], t, 0.3, R.servo)

    def cast(c):
        R.robot(c, x, y, s, 'android', 'happy' if t < SWEPT else 'proud', t=t, seed=3, body=HERO,
                look_at=(0.3, 0.8) if t < SWEPT else (0.4, -0.1), **h2)
        R.robot(c, tx + 60, ty, s * 0.4, 'chat', 'joy' if t >= SWEPT else 'happy', pose=cheer, t=t, seed=7, body='soft',
                look_at=(-0.8, 0.3))
    with aim(ctx, 1.3, 946, 580):
        scenes.draw(ctx, t, sc, 0.12, cast)


CUES += [(T5 + 2 * BEAT * i + BEAT, 'tick') for i in range(2)] + [(SWEPT, 'ding')]
JOBS += [(SWEPT, 2)]


# ---------------------------------------------------------------------------------------------- 6 coffee? no. battery? yes
T6 = T5 + 6 * BEAT
ASK1, ASK2 = T6 + 0.1, T6 + 2 * BEAT


def battery_icon(ctx, x, y, r):
    """a full battery (a bubble icon)"""
    R.battery(ctx, x - r * 0.05, y, r * 1.4, level=1.0, col='secondary')


@shot("gesture('shake')", 4)
def offer(ctx, t, t0):
    """the little one offers a coffee: it shakes its head (no); then a battery: it nods twice (yes)"""
    sc = place('home-kitchen')
    A = sc.layout()
    x, y, s = 900, 960, A['person_h'] * 1.02
    cx, cy = 560, A['counter']
    if t < ASK2:
        g = R.gesture('shake', t, ASK1 + 0.3)
        e = 'deadpan'
    else:
        g = R.gesture('nod', t, ASK2 + 0.3)
        e = 'love'
    k1 = C.enter(t, ASK1, 0.3) * (1 - C.smooth(C.lin(t, ASK2 - 0.2, ASK2)))
    k2 = C.enter(t, ASK2, 0.3)

    def cast(c):
        R.robot(c, cx, cy, 150, 'chat', 'happy', t=t, seed=7, body='soft', look_at=(0.8, -0.2), pose='present')
        cropped(R.robot, c, x, y, s, 'android', e, t=t, seed=3, body=HERO, look_at=(-0.6, -0.3), **g)
    with aim(ctx, 1.8, 760, 470):
        scenes.draw(ctx, t, sc, 0.18, cast)
        bubble(ctx, cx + 165, cy - 135, 70, k1, mug, side=-1)
        bubble(ctx, cx + 165, cy - 135, 70, k2, battery_icon, side=-1)


CUES += [(ASK1, 'blip'), (ASK2, 'blip'), (ASK2 + 0.3 + 0.5, 'ding')]


# ---------------------------------------------------------------------------------------------- 7 down the path
T7 = T6 + 4 * BEAT
PATH7 = [(905, 885), (820, 1010)]


def walk7(t, t0):
    """the robot's place on the garden path at t"""
    return R.route('android', 450, t, t0 + 0.05, PATH7, speed=0.8)


@shot("route() + hold2('box')", 4)
def path(ctx, t, t0):
    """it carries the parcel in both hands out of the door and down the path towards the neighbour"""
    sc = place('doorstep')
    A = sc.layout()
    m = walk7(t, t0)
    h2 = R.hold2('box', m['x'], m['y'], m['s'], 'android', turn=m['turn'], facing=m['facing'], col='wood')
    px, py = 1060, 1010

    def cast(c):
        F.person(c, px, py, A['person_h'], build='pop-iris', pose='stand', yaw=165.0, expr='happy', t=t)
        R.robot(c, m['x'], m['y'], m['s'], 'android', 'happy', t=t, seed=3, body=HERO, dist=m['dist'], walk=m['walk'],
                facing=m['facing'], turn=m['turn'], lean=m['lean'], crouch=m['crouch'], steps=m['steps'], look_at=(0.6, 0.0), **h2)
    with aim(ctx, 1.12, 957, 570):
        scenes.draw(ctx, t, sc, 0.0, cast, door=1.0)


CUES += [(T7 + BEAT * (i + 1), 'tick') for i in range(3)]


# ---------------------------------------------------------------------------------------------- 8 the handover
T8 = T7 + 4 * BEAT
TAKE = T8 + 2 * BEAT                        # the neighbour's hand is on it


@shot('handover()', 6)
def give(ctx, t, t0):
    """it holds the parcel out like a machine, the neighbour takes it like a person on the second beat, and it nods"""
    sc = place('doorstep')
    A = sc.layout()
    rx, px, y = 820, 1050, 1010
    plan = R.handover(t, TAKE - 1.15, rx, px, y, 450, height=A['person_h'], build='pop-iris', yaw=165.0)
    kw = dict(body=HERO, **R.gesture('nod', t, TAKE + 2 * BEAT))
    with aim(ctx, 1.75, 947, 617):
        scenes.draw(ctx, t, sc, 0.0, lambda c: cropped(R.draw_handover, c, plan, parcel, t=t, robot_kw=kw, person_kw=dict(expr='happy')),
                    door=1.0)


CUES += [(TAKE, 'pop'), (TAKE + 2 * BEAT, 'blip')]
JOBS += [(TAKE, 3)]


# ---------------------------------------------------------------------------------------------- 9 the groove
T9 = T8 + 6 * BEAT
CREW = [('wheel', 1135, 'paper'), ('android', 1365, HERO), ('desk', 1590, 'secondary')]


@shot('groove()', 8)
def party(ctx, t, t0):
    """the family dances in the living room, every arm landing on the beat: the little one on the table, three in front
    of the TV; the last job is ticked off on the first beat"""
    sc = place('living-room')
    A = sc.layout()
    ph = A['person_h']

    def cast(c):
        for i, (kind, x, col) in enumerate(CREW):
            g = R.groove(t, BEAT, 8, t0 + BEAT * (i % 2), kind=kind)
            R.robot(c, x, 990, ph * 1.05 * R.KINDS[kind]['rel'], kind, 'joy', t=t, seed=11 + i, body=col, **g)
        tx, ty = A['table']
        g = R.groove(t, BEAT, 8, t0, kind='chat')
        R.robot(c, tx + 40, ty, ph * 0.45, 'chat', 'love', t=t, seed=17, body='soft', **g)
    with aim(ctx, 1.44 + 0.06 * C.smooth(C.clamp((t - t0) / (8 * BEAT))), 1110, 730):
        scenes.draw(ctx, t, sc, 0.6, cast)


CUES += [(T9, 'pop')] + [(T9 + 2 * BEAT * (i + 1), 'tick') for i in range(3)]
JOBS += [(T9, 4)]


# ---------------------------------------------------------------------------------------------- 10 the end title
T10 = T9 + 8 * BEAT
NAMES = ['boot_at()', 'hold2()', 'route()', 'gear()', 'gesture()', 'handover()', 'groove()']


@shot('motionkit.robots', 8, tally=False)
def end(ctx, t, t0):
    """the names of the moves land one a half beat, then the title on beat 5, held a bar; the family dances along the
    bottom"""
    look.backdrop(ctx, t, 'ink')
    for i, n in enumerate(NAMES):
        k = C.enter(t, t0 + 0.1 + i * BEAT / 2)
        if k > 0.01:
            row, col = divmod(i, 4)
            n_row = 4 if row == 0 else len(NAMES) - 4
            with C.at(ctx, C.W / 2 + (col - (n_row - 1) / 2) * 420, 430 + row * 110, scale=k):
                look.pill(ctx, n, 0, 0, 38, fill='paper', col='ink', fname='mono', shadow=False, tag='name %d' % i)
    k = C.land(t, t0 + 4 * BEAT)
    if k > 0.01:
        with C.at(ctx, C.W / 2, 250, scale=0.5 + 0.5 * k):
            look.title(ctx, 'ROBOTS', 0, 50, 150, 'accent')
    kinds = ('chat', 'drone', 'wheel', 'desk', 'rover', 'android')
    cols = ('soft', 'sky', 'paper', 'secondary', 'primary', HERO)
    for i, kind in enumerate(kinds):
        x = 330 + i * 252
        g = R.groove(t, BEAT, 8, T9, kind=kind)
        kd = dict(alt=40.0) if kind == 'drone' else {}
        R.robot(ctx, x, 1010, 330 * R.KINDS[kind]['rel'], kind, 'joy', t=t, seed=21 + i, body=cols[i], **g, **kd)


CUES += [(T10 + 0.1 + i * BEAT / 2, 'blip') for i in range(len(NAMES))] + [(T10 + 4 * BEAT, 'ding')]

DUR = SHOTS[-1][1]
FADES = (0.5, 1.1)      # the fade to black is short: the last words land late
TRACK = Track(**music.grid(DUR, 'bright', BPM))
SEAMS = {
    T3: tr.whip(angle=0),
    T5: tr.iris(x=700, y=330),
    T9: tr.push(x=C.W / 2, y=C.H / 2),
    T10: tr.flash(),
}


def overlay(ctx, t):
    """the shot's name and the tally above the seams: the name fades out into a seam and in after it (words never ride
    through a seam: docs/RULES.md); the tally stays whole into a shot that has one too"""
    i = next((j for j, x in enumerate(LABELS) if x[0] <= t < x[1]), len(LABELS) - 1)
    t0, t1, title, tally = LABELS[i]
    a = tr.words_alpha(SEAMS, t)
    j = i - 1 if t - t0 < t1 - t else i + 1                  # the shot across the nearest cut
    ta = a if not (0 <= j < len(LABELS) and LABELS[j][3]) else 1.0
    tags(ctx, t, title, tally, a, ta)


def post(fr, t):
    return fx.vignette(fr, 0.12)
