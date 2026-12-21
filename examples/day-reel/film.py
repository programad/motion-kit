"""DAY REEL: one person's windy day, in claymation. A showcase of the kit working as a whole: the places of scenes/,
people and a dog drawn in the film's look with look.character, a kettle that pours (liquid), keys and a door, a walk
with the dog (animals.walk_dog), a meeting (together), the wind (cloth), the hour (light.day), lying down on a sofa
(figure.lie); shots framed with framing.shot and checked in EXPECT.

    python -m motionkit.storyboard examples/day-reel/storyboard.csv --film examples/day-reel/film.py
    python -m motionkit.render examples/day-reel/film.py --check
    python -m motionkit.pace examples/day-reel/film.py
    python -m motionkit.render examples/day-reel/film.py --sheet out/day-reel/sheet.png
    python -m motionkit.preview examples/day-reel/film.py --out out/day-reel

The plot: a still morning; the kettle boils and pours; a message from her friend: the park at ten. She grabs the
keys and the dog and is out of the door, and her red scarf is left swinging on the coat rack. The wind gets up on
the street; at the crossing a gust hits her bare neck. In the park her friend, in a yellow scarf, hugs her, sees her
shiver, unwinds the scarf and gives it to her. They walk home at dusk, the yellow scarf flying. Home at night, the
red one is still on the rack. On the sofa, the dog jumps up and brings it to her: two scarves. Nobody speaks.
"""
import copy, math, os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from motionkit import core as C, look, style, music, finish, scenes, together as TG, figure as F, animals as AN
from motionkit import liquid as Q, cloth as K, light, framing as FR, transitions as tr, vfx, props, kinetic, expect
from motionkit.camera import Camera
from motionkit.timing import Track
import cast as CA

S = style.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'brand.json'))
BPM = 96
BEAT = 60 / BPM                              # 0.625 s
BAR = 4 * BEAT                               # 2.5 s
BED = dict(mood='cozy', bpm=BPM, seed=5)     # a quiet bed made in code (docs/RULES.md, Music beds)
ON = 2                                       # stop motion: the set is touched again every other frame
CAM = Camera()
SHOTS = []
CUES = []
FRAMES = []                                  # the framings, in the order they are cut, for EXPECT
FADES = (0.4, 1.0)


def _hex(c):
    """a brand colour as the '#RRGGBB' a cast member's palette holds"""
    return '#%02X%02X%02X' % tuple(int(round(v * 255)) for v in c[:3])


def dressed(name, outfit, **cols):
    """a cast member of figure.py in the clothes of this film: an outfit and brand colours (names or mixes)"""
    st = copy.deepcopy(F.STYLES[name])
    st['outfit'] = outfit
    st['name'] = name + '-' + outfit
    for k, v in cols.items():
        st['palette'][k] = _hex(S.col(v) if isinstance(v, str) else v)
    return st


HER = dressed('pop-zola', 'jacket', shirt='coat', under='paper', trousers=C.mixc(S.ink, S.col('coat'), 0.3))
FRIEND = dressed('pop-mei', 'sweater', shirt=C.mixc(S.paper, S.muted, 0.25), trousers=C.mixc(S.ink, S.primary, 0.3), skin='skin')
SAM_H = F.stature(F.STYLES['pop-sam'])


def tall(st, ph):
    """a build's own height in px, where pop-sam is ph tall"""
    return ph * F.stature(st) / SAM_H


LIN = lambda x: x                            # a straight ramp, for dials


def ramp(t, a, b, fn=C.smooth):
    """0 before a, 1 after b, eased between"""
    return fn(C.clamp((t - a) / (b - a)))


def who(ctx, draw, at):
    """anything drawn in the film's look (motionkit/styled.py), standing on `at`; a sliver too small to trace (the
    dog a few pixels in from the edge in pace's small frames, where styled.materials finds no colour) is drawn plain"""
    try:
        return look.character(ctx, draw, at=at)
    except ValueError:
        return draw(ctx)


def shot(beats):
    """add the function as the next shot, `beats` beats long; it gets the shot's own time (seconds from its start)"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0

        def run(ctx, t, fn=fn, t0=t0):
            fn(ctx, t, t - t0)
        run.__doc__, run.__name__ = fn.__doc__, fn.__name__
        SHOTS.append((t0, t0 + beats * BEAT, run))
        return fn
    return put


def start():
    """where the next shot starts"""
    return SHOTS[-1][1] if SHOTS else 0.0


def frame(t, fr, label=''):
    """cut the camera to the framing fr at t and keep it for the framing check"""
    CAM.cut(t, *fr)
    FRAMES.append(fr.with_(label=label) if label else fr)
    return fr


def subject(st, x, y, h, pose='stand', yaw=90.0, name='her', **kw):
    """a framing Subject for a person standing as figure.person would draw them (solved, not drawn)"""
    return FR.person(K.rig(st, x, y, h, pose, yaw, **kw), name)


# ================================================================================================ 1 the kettle
KIT = scenes.load('home-kitchen')
KA = KIT.layout()
K_PH = KA['person_h']
K_FL = KA['floor'] + K_PH * 0.06                                             # she stands at the counter's foot
K_HX = KA['kettle'][0] - K_PH * 0.36                                         # left of the kettle
KETTLE = (KA['_']['kx'], KA['counter'], K_PH * 0.2)                         # the scene's kettle: x, worktop, height
MUG_X, MUG_Y, MUG_H = KA['window'][0] + KA['window'][2] - K_PH * 0.2, KA['counter'], K_PH * 0.13
PHONE_X = MUG_X + K_PH * 0.17
DOG_K = (KA['kettle'][0] + K_PH * 0.62, KA['floor'] + K_PH * 0.23)          # the dog asleep on the kitchen floor
T1 = start()
CLICK = T1 + 4 * BEAT                                                       # the kettle clicks off


def kettle_dial(t):
    """the kitchen's dial: seven in the morning, the kettle boiling until the click, then its steam dying away"""
    return 0.034 + 0.022 * ramp(t, CLICK - 0.08, CLICK + 0.08, LIN) + 0.05 * ramp(t, CLICK + 0.1, CLICK + 1.6, LIN)


def kettle_grip(x, top, h):
    """where a hand holds the handle of props.kettle(ctx, x, top, h) (its base centre on the worktop)"""
    return x - h * 0.46, top - h * 0.5


def her_kitchen(t):
    """her pose at the counter at film time t: she waits, looks at the kettle, then reaches for its handle"""
    h = tall(HER, K_PH)
    handle = kettle_grip(*KETTLE)
    rest = (K_HX + h * 0.17, K_FL - h * 0.47)
    u = ramp(t, CLICK + 0.15, CLICK + 0.9, C.inout)
    tgt = (C.mix(rest[0], handle[0], u), C.mix(rest[1], handle[1], u) - h * 0.05 * math.sin(math.pi * u))
    p, nm, miss = AN.hand_to(HER, K_HX, K_FL, h, tgt, 'stand', yaw=30.0)
    if u > 0.85:
        p['hand' + nm] = 'grip'
    return p, h


def mug(ctx, t, vol=0.0):
    """her red mug on the counter (the one the tea goes into), steaming once it is full"""
    Q.Fill('mug', MUG_H, vol=vol, col='tea', body='primary', pose=(MUG_X, MUG_Y, 0.0), tag='mug').draw(ctx, t)


def phone_on_counter(ctx, t, buzz_at=None):
    """her phone lying on the counter; it lights and buzzes at buzz_at"""
    on = 0.0 if buzz_at is None else ramp(t, buzz_at - 0.05, buzz_at + 0.1)
    buzz = 1.0 if buzz_at is not None and buzz_at < t < buzz_at + 0.6 else 0.0
    props.phone(ctx, PHONE_X, MUG_Y, K_PH * 0.2, lying=True, on=on, buzz=buzz, t=t, ring=buzz)
    if on > 0.01:                                         # face up, its lit screen throws a pale pool on the wall
        light.glow(ctx, light.Light(PHONE_X, MUG_Y - K_PH * 0.01, 'bg', k=on, r=K_PH * 0.02), r=K_PH * 0.16,
                   a=0.9 * on, at=(PHONE_X, MUG_Y - K_PH * 0.05), ry=K_PH * 0.09)


def dog_asleep(ctx, t, wake=None):
    """the dog asleep on the kitchen floor; its ears lift at `wake`"""
    up = wake is not None and wake < t < wake + 1.4
    x, y = DOG_K
    who(ctx, lambda cc: AN.animal(cc, x, y, K_PH * 0.3, 'dog', pose='lie', t=t, expr='sleepy' if not up else 'surprised',
                                  ears='up' if up else 'droop', flip=True), (x, y))


@shot(6)
def kitchen(ctx, t, lt):
    """seven in the morning: the kettle boils on the counter, clicks off on beat 5 and she reaches for its handle"""
    d = kettle_dial(t)
    KIT.back(ctx, t, d)
    mug(ctx, t)
    phone_on_counter(ctx, t)
    dog_asleep(ctx, t, CLICK)
    p, h = her_kitchen(t)
    kx, top, kh = KETTLE
    who(ctx, lambda cc: F.person(cc, K_HX, K_FL, h, HER, p, yaw=30.0, expr=F.expr_at([(0, 'neutral'), (CLICK, 'happy')], t),
                                 look_at=(kx, top - kh * 0.5)), (K_HX, K_FL))
    KIT.front(ctx, t, d)


CUES += [(CLICK, 'tick')]
_k1 = subject(HER, K_HX, K_FL, tall(HER, K_PH), yaw=30.0)
frame(T1, FR.shot('wide', [_k1]), 'kitchen wide')
_k1b = FR.shot('full', [_k1], zoom_k=0.85)
CAM.key(T1 + 6 * BEAT, *_k1b)
FRAMES[-1] = FR.move(FRAMES[-1], _k1b.with_(label='kitchen push'))


# ================================================================================================ 2 the pour
T2 = start()
P_LAND = T2 + BEAT                                       # the stream lands
P_FULL = T2 + 4 * BEAT
P_BUZZ = T2 + 5 * BEAT
P_X = MUG_X - K_PH * 0.5                                 # she stands at the counter left of the mug
KH = KETTLE[2]
SPOUT = (0.4, -0.82)                                     # the kettle's spout and grip, in its heights from its base
GRIP = (-0.46, -0.5)


def pour_tilt(t):
    """the kettle's tilt: tipped to pour, tipped further as it empties, set upright when the mug is full"""
    a = 0.62 * ramp(t, T2 + 0.05, P_LAND, C.inout) + 0.42 * ramp(t, P_LAND, P_FULL - 0.25, LIN)
    return a * (1 - ramp(t, P_FULL - 0.25, P_FULL + 0.45, C.inout))


def grip_at(t):
    """where her hand holds the kettle's handle: it rises off the counter and comes over the mug"""
    u = ramp(t, T2 - 0.4, T2 + 0.3, C.out_cubic)
    gx = MUG_X - KH * 1.1 + KH * 0.25 * (1 - u)
    gy = MUG_Y - MUG_H - KH * 0.62 + KH * 0.2 * (1 - u)
    return gx, gy


def spout_at(t):
    """where the spout's lip is at t (the kettle turns about the hand on its handle)"""
    gx, gy = grip_at(t)
    a = pour_tilt(t)
    vx, vy = (SPOUT[0] - GRIP[0]) * KH, (SPOUT[1] - GRIP[1]) * KH
    return gx + vx * math.cos(a) - vy * math.sin(a), gy + vx * math.sin(a) + vy * math.cos(a), a


SRC = Q.Fill('jar', KH * 0.7, vol=0.8, col='tea', pose=(0.0, 0.0, 0.0), tag=False)
SRC_TIP = 1.5                                           # the hidden vessel leans further than the kettle: a full pour


def _src_pose(t):
    """the hidden vessel the stream leaves from: its lip is the kettle's spout, its tilt the kettle's"""
    px, py, a = spout_at(t)
    a *= SRC_TIP
    V = SRC.V
    lx, ly = V.mouth * math.cos(a) + V.h * math.sin(a), V.mouth * math.sin(a) - V.h * math.cos(a)
    return px - lx, py - ly, a


SRC.pose, SRC.moving = _src_pose, True
MUG = Q.Fill('mug', MUG_H, vol=0.0, col='tea', body='primary', pose=(MUG_X, MUG_Y, 0.0), tag='mug')
POUR = Q.Pour(SRC, MUG, t0=T2 - 0.4, t1=T2 + 6 * BEAT, seed=4)


def her_pour(t):
    """her pose: the right hand on the kettle's handle, the eyes on the mug"""
    h = tall(HER, K_PH)
    p, nm, _ = AN.hand_to(HER, P_X, K_FL, h, grip_at(t), 'stand', yaw=20.0)
    p['hand' + nm] = 'grip'
    return p, h


@shot(6)
def pour(ctx, t, lt):
    """she tips the kettle over the red mug: the stream lands on beat 2, the mug is full on beat 5, the phone buzzes"""
    d = kettle_dial(t)
    KIT.back(ctx, t, d)
    phone_on_counter(ctx, t, P_BUZZ)
    S_ = MUG.surface(t)
    MUG.back(ctx, t)
    MUG.liquid(ctx, t, S_)
    POUR.plume(ctx, t)
    POUR.entry(ctx, t)
    POUR.stream(ctx, t)
    POUR.splash_drops(ctx, t)
    MUG.front(ctx, t)
    Q.steam(ctx, t, MUG_X, MUG_Y - MUG_H, MUG_H * 0.6, k=ramp(t, P_LAND + 0.5, P_FULL))
    p, h = her_pour(t)
    who(ctx, lambda cc: F.person(cc, P_X, K_FL, h, HER, p, yaw=20.0, expr='happy', look_at=(MUG_X, MUG_Y - MUG_H)), (P_X, K_FL))
    gx, gy = grip_at(t)
    a = pour_tilt(t)
    with C.at(ctx, gx, gy, rot=a):                        # the kettle turns about the hand on its handle
        bx, by = -GRIP[0] * KH, -GRIP[1] * KH
        with C.clip(ctx, lambda: ctx.rectangle(bx - KH, by - KH * 1.3, KH * 2, KH * 1.24)):   # lifted off its base
            props.kettle(ctx, bx, by, KH, on=0.0, level=0.5 - 0.3 * ramp(t, P_LAND, P_FULL), t=t, col='paper',
                         shadow=False)
    KIT.front(ctx, t, d)


CUES += [(P_LAND, 'blip'), (P_FULL, 'ding'), (P_BUZZ, 'tick'), (P_BUZZ + 0.2, 'tick')]
frame(T2, FR.shot('insert', [FR.thing((MUG_X - KH * 1.9, MUG_Y - MUG_H - KH * 1.3, PHONE_X + KH * 0.25, MUG_Y + KH * 0.1), 'mug')],
               zoom_k=1.25),
      'the pour')


# ================================================================================================ 3 the message
PHONE = scenes.load('phone-screen')
T3 = start()
MSG1, MSG2 = T3 + 0.15, T3 + 2 * BEAT
LOCK = T3 + 3.2 * BEAT                                  # she locks the phone and goes


@shot(4)
def message(ctx, t, lt):
    """the phone close: her friend's message pops in on beat 1, her answer flies up on beat 3; she locks the screen
    before the cut (no words ride the whip)"""
    A = PHONE.layout()
    PHONE.back(ctx, t, 0.0, blank_chat=True)
    off = ramp(t, LOCK, LOCK + 0.2)

    def bubbles():
        for i, (txt, t_in, mine) in enumerate((('park at 10?', MSG1, False), ('on my way!', MSG2, True))):
            bx, by, bw, bh = A['bubbles'][i]
            k = C.out_back(C.clamp((t - t_in) / 0.35))
            if k <= 0.01:
                continue
            with C.grow_from(ctx, bx + (bw if mine else 0), by + bh, k):
                look.card(ctx, bx, by, bw, bh, fill='coat' if mine else 'paper', r=bh * 0.45)
                C.text_lines(ctx, [txt], bx + bh * 0.4, by, bw - bh * 0.8, bh, bh * 0.42,
                             S.col('paper' if mine else 'ink'), 'text', 'l')
    if off < 0.99:
        C.group(ctx, bubbles, 1.0 - off)
    if off > 0.01:                                       # the screen goes dark
        sx, sy, sw, sh = A['screen']
        ctx.new_path()
        C.rrect(ctx, sx, sy, sw, sh, sw * 0.2)
        C.fill(ctx, C.alpha(S.col('screen'), 0.97 * off))
    PHONE.front(ctx, t, 0.0, blank_chat=True)


CUES += [(MSG1, 'pop'), (MSG2, 'whoosh'), (LOCK, 'tick')]
_b = PHONE.layout()['bubbles']
CAM.cut(T3, 1.75, C.W / 2, (_b[0][1] + _b[1][1] + _b[1][3]) / 2 - C.H * 0.02)    # the screen's top half, close


# ================================================================================================ 4 out of the door
HAL = scenes.load('hallway')
HA = HAL.layout()
H_PH = HA['person_h']
T4 = start()
KEYS = T4 + 2 * BEAT                               # she takes the keys off their hook
BARK = T4 + 3 * BEAT                               # the dog barks at the door
DOOR_O = T4 + 6 * BEAT                             # the door opens
H_FY = HA['floor'] + H_PH * 0.03                   # she stands by the wall
H_XR = HA['hook_r'][0] + H_PH * 0.45               # she comes in from the right, past the rack
H_XK = HA['keys'][0] + H_PH * 0.2                  # under the keys
H_XD = HA['door'][0] + H_PH * 0.34                 # at the door
H_DOG = (HA['door'][0] - H_PH * 0.36, HA['floor'] + H_PH * 0.05)   # the dog waits left of the door, facing her


def hall_dial(t):
    """the hall's dial: the rack already bare but for her red scarf, the keys on their hook until she takes them"""
    return 0.21 if t < KEYS else 0.225


def her_hall(t):
    """her pose in the hall: in from the right past the rack, a hand up to the keys, across to the door, a hand to
    the latch. Returns (pose, x, yaw, height, the hand's name or None)"""
    h = tall(HER, H_PH)
    w1 = ramp(t, T4, T4 + 1.5 * BEAT, C.out_cubic)                # in to the keys
    w2 = ramp(t, T4 + 3.2 * BEAT, T4 + 4.8 * BEAT, C.inout)       # across to the door
    x = H_XR + (H_XK - H_XR) * w1 + (H_XD - H_XK) * w2
    dist = abs(H_XK - H_XR) * w1 + abs(H_XD - H_XK) * w2
    yaw = 160.0 - 30.0 * ramp(t, BARK - 0.2, BARK + 0.3) * (1 - ramp(t, T4 + 3.2 * BEAT, T4 + 3.6 * BEAT))
    if 0.0 < w1 < 1.0 or 0.0 < w2 < 1.0:
        return F.walk(HER, dist / (h / F.stature(HER)), yaw=yaw), x, yaw, h, None
    rest = (x - h * 0.06, H_FY - h * 0.46)
    if w2 >= 1.0:
        latch = (HA['door'][0] + H_PH * 0.17, HA['floor'] - H_PH * 0.48)
        u = ramp(t, T4 + 4.8 * BEAT, DOOR_O - 0.05, C.inout) * (1 - ramp(t, DOOR_O + 0.4, DOOR_O + 1.0, C.inout))
        tgt = latch
    else:
        tgt = (HA['keys'][0], HA['keys'][1] + H_PH * 0.03)
        u = ramp(t, T4 + 1.4 * BEAT, KEYS, C.out_cubic) * (1 - ramp(t, KEYS + 0.2, KEYS + 0.7, C.inout))
    p, nm, _ = AN.hand_to(HER, x, H_FY, h, (C.mix(rest[0], tgt[0], u), C.mix(rest[1], tgt[1], u)), 'stand', yaw=yaw)
    return p, x, yaw, h, nm


@shot(8)
def hall_out(ctx, t, lt):
    """she comes in past the rack (her red scarf on it), takes the keys on beat 3, the dog barks on beat 4, she goes
    to the door and opens it on beat 7: the day outside, and the first leaves blow in"""
    door = ramp(t, DOOR_O - 0.1, DOOR_O + 0.6, C.out_back)
    d = hall_dial(t)
    HAL.back(ctx, t, d, door=door, post=0.0)
    CA.scarf_on_hook(ctx, HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.02, H_PH * 0.045,
                     swing=0.05 * math.sin(t * 2.3) * ramp(t, DOOR_O, DOOR_O + 0.8))
    dx, dy = H_DOG
    bark = C.clamp(1 - abs(t - BARK) / 0.22)
    who(ctx, lambda cc: AN.animal(cc, dx, dy, H_PH * 0.28, 'dog', pose='stand', t=t, expr='happy', talk=bark,
                                  ears='up' if bark > 0.1 else None, look_to=(H_XK, H_FY - H_PH * 0.5)), (dx, dy))
    p, x, yaw, h, nm = her_hall(t)
    look_at = (dx, dy - H_PH * 0.2) if BARK - 0.2 < t < T4 + 3.4 * BEAT else None
    r = who(ctx, lambda cc: F.person(cc, x, H_FY, h, HER, p, yaw=yaw, expr='happy', look_at=look_at), (x, H_FY))
    if t > KEYS and r is not None:
        hx, hy = r.screen('hand' + (nm or 'R'))
        props.keys(ctx, hx, hy + H_PH * 0.01, H_PH * 0.05, hook=False)
    HAL.front(ctx, t, d, door=door, post=0.0)
    CA.leaves(ctx, t, 0.5 * ramp(t, DOOR_O + 0.2, DOOR_O + 0.8), HA['door'][0] - H_PH * 0.1, HA['hook_r'][0],
              HA['floor'] - H_PH * 0.9, HA['floor'] - H_PH * 0.2, n=8, seed=4, size=H_PH * 0.03, speed=500)


CUES += [(KEYS, 'tick'), (BARK, 'pop'), (DOOR_O, 'whoosh')]
_h1 = subject(HER, H_XK - H_PH * 0.13, H_FY, tall(HER, H_PH), yaw=160.0)
frame(T4, FR.shot('full', [_h1], zoom_k=0.85, cross=True), 'hall full')    # a new room: a new line


# ================================================================================================ 5 left behind
T5 = start()
SLAM = T5 + 0.05


def scarf_swing(t):
    """the scarf's swing after the slam: a kick, then a pendulum dying away"""
    d = t - SLAM
    if d < 0:
        return 0.0
    return 0.42 * math.exp(-d / 0.9) * math.sin(d * 2 * math.pi / 1.1)


@shot(4)
def left_behind(ctx, t, lt):
    """the door slams on beat 1 and the red scarf swings on the empty coat rack in the draught, and settles"""
    HAL.back(ctx, t, 0.225, door=1.0 - ramp(t, T5 - 0.3, SLAM, C.in_cubic), post=0.0)
    CA.scarf_on_hook(ctx, HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.02, H_PH * 0.045, swing=scarf_swing(t))
    HAL.front(ctx, t, 0.225, door=0.0, post=0.0)


CUES += [(SLAM, 'thud')]
CAM.shake(SLAM, 1.4)
hx, hy = HA['hook_r']
frame(T5, FR.shot('insert', [FR.thing((hx - H_PH * 0.16, hy - H_PH * 0.08, hx + H_PH * 0.16, hy + H_PH * 0.42), 'scarf')]), 'the scarf')


# ================================================================================================ 6 the walk
ST = scenes.load('city-street')
SA = ST.layout()
S_PH = SA['person_h']
T6 = start()
GUST1 = T6 + 2 * BEAT
S_FY = SA['walker'][1]
S_X0 = SA['walker'][0] + S_PH * 5.2                     # she walks right to left, into the wind
WALK_V = S_PH * 0.75                                       # px a second


def wind6(t):
    """the street's wind: a breeze, then the gusts start on beat 3"""
    return 300 + 1300 * ramp(t, GUST1 - 0.4, GUST1 + 0.3)


BUNT = K.Bunting((S_X0 - S_PH * 5.6, S_FY - S_PH * 2.1), (S_X0 + S_PH * 0.6, S_FY - S_PH * 2.05), n=13,
                 wind=K.Wind(wind6, gusts=0.6, seed=6), t0=T6, cols=('primary', 'accent', 'paper', 'secondary'))
S_ZOOM = 2.2                                               # the street wide: the shop fronts, the bunting, the two of them


@shot(8)
def street(ctx, t, lt):
    """she walks the dog down the street under the bunting; the wind gets up on beat 3, leaves fly, the flags snap"""
    dist = WALK_V * lt
    ST.back(ctx, t, 0.15, traffic=0.0)
    BUNT.draw(ctx, t)
    who(ctx, lambda cc: AN.walk_dog(cc, S_X0, S_FY, S_PH * 0.3, dist, height=tall(HER, S_PH), build=HER, t=t, pull=0.9,
                                    flip=True), (S_X0 - dist, S_FY))
    ST.front(ctx, t, 0.15, traffic=0.0)
    cx = S_X0 - dist
    CA.leaves(ctx, t, ramp(t, GUST1 - 0.3, GUST1 + 0.5), cx - S_PH * 3, cx + S_PH * 3, S_FY - S_PH * 1.5, S_FY,
              n=22, seed=6, size=S_PH * 0.055, speed=S_PH * 5)


CUES += [(GUST1, 'whoosh'), (GUST1 + 2 * BEAT, 'whoosh')]
_s1 = subject(HER, S_X0 - WALK_V * 2.5, S_FY, tall(HER, S_PH), F.walk(HER, 0.0, yaw=180.0), yaw=180.0)
_s1f = frame(T6, FR.shot('wide', [_s1], zoom=S_ZOOM), 'street wide')
CAM.follow(lambda t: (S_X0 - WALK_V * (t - T6) - S_PH * 0.9, _s1f[2]), T6, T6 + 8 * BEAT, blend=0.2)


# ================================================================================================ 7 the gust
T7 = start()
GUST2 = T7 + 0.05
SHIVER = T7 + 2 * BEAT
X7 = S_X0 - WALK_V * 8 * BEAT - S_PH * 0.2
Y7 = 120.0                                                # she faces left, three-quarter on
COLD = F.named('arms-crossed', HER, yaw=Y7)


def her_cold(t):
    """the gust: the shoulders come up and the arms fold tight round her; a shiver"""
    h = tall(HER, S_PH)
    u = ramp(t, GUST2, GUST2 + 0.45, C.out_back)
    p = F.blend(F.named('stand', HER, yaw=Y7), COLD, C.clamp(u))
    p['shoulders'] = 0.9 * u
    return p, h


@shot(4)
def gust(ctx, t, lt):
    """at the crossing a gust hits: her shoulders come up, her arms fold round her, she shivers on beat 3, a puff of
    cold breath"""
    ST.back(ctx, t, 0.2, traffic=0.0, light='red')
    p, h = her_cold(t)
    sh = ramp(t, SHIVER - 0.1, SHIVER + 0.1) * (1 - ramp(t, SHIVER + 0.7, SHIVER + 1.0))
    jit = S_PH * 0.008 * math.sin(t * 70) * sh
    who(ctx, lambda cc: F.person(cc, X7 + jit, S_FY, h, HER, p, yaw=Y7, expr='worried'), (X7, S_FY))
    ST.front(ctx, t, 0.2, traffic=0.0, light='red')
    z, fx, fy = FRAMES[-1][:3]
    fw, fh = C.W / z, C.H / z
    vfx.streaks(ctx, t, n=10, col='paper', angle=0.08, speed=2600 / z, length=(260 / z, 720 / z), lw=(3 / z, 8 / z),
                seed=7, a=0.4 * ramp(t, GUST2 - 0.1, GUST2 + 0.2) * (1 - 0.6 * ramp(t, GUST2 + 0.8, SHIVER)),
                box=(fx - fw / 2, fy - fh / 2, fw, fh))
    CA.leaves(ctx, t, 1.0, fx - fw * 0.6, fx + fw * 0.6, fy - fh * 0.45, fy + fh * 0.4, n=7, seed=7, size=fh * 0.05,
              speed=fw * 1.6)
    r0 = K.rig(HER, X7, S_FY, h, p, Y7)
    mx, my = r0.screen('headC')
    vfx.puffs(ctx, t, SHIVER + 0.15, mx - h * 0.1, my + h * 0.04, n=4, col='paper', r=h * 0.016, reach=h * 0.05,
              dur=0.9, rise=h * 0.02, seed=7, a=0.45)


CUES += [(GUST2, 'whoosh'), (SHIVER, 'blip')]
CAM.shake(GUST2, 0.8)
_g1 = subject(HER, X7, S_FY, tall(HER, S_PH), COLD, yaw=Y7)
frame(T7, FR.shot('medium', [_g1]), 'the gust')


# ================================================================================================ 8 the hug
PARK = scenes.load('park')
PA = PARK.layout()
P_PH = PA['person_h']
T8 = start()
HUG = T8 + 5 * BEAT
X8, Y8 = PA['path'][0] - P_PH * 0.75, PA['path'][1] - P_PH * 0.04
HUG_K = tall(FRIEND, P_PH) / F.stature(FRIEND)
H_VIEW = -25.0                                           # from her side: her face in the hug, eyes shut, smiling


def gusty(t, seed=0):
    """how hard the wind blows the scarves at t, 0..1: a steady blow with gusts in it"""
    return C.clamp(0.65 + 0.25 * math.sin(t * 1.7 + seed) + 0.15 * math.sin(t * 4.3 + 2 * seed))


def _hug(t):
    """the walk-up and the hug, solved (not drawn)"""
    return TG.solve('walk_up', t, HUG, FRIEND, HER, H_VIEW, k=HUG_K, x=X8, y=Y8, then='hug')


def dog_to_heel(ctx, t, x0, x1, y, t0, t1, size, flip=False):
    """the dog trots from x0 to x1 between t0 and t1 and sits down there, wagging"""
    u = ramp(t, t0, t1, C.inout)
    x = C.mix(x0, x1, u)
    sit = ramp(t, t1, t1 + 0.4)
    pose = AN.blend('stand', 'sit', sit) if sit > 0 else 'stand'
    who(ctx, lambda cc: AN.animal(cc, x, y, size, 'dog', pose=pose, t=t, dist=abs(x - x0), gait='trot', expr='happy',
                                  settle=ramp(t, t1, t1 + 0.5, LIN), flip=flip), (x, y))


@shot(8)
def hug(ctx, t, lt):
    """her friend waits on the path, a yellow scarf streaming; they walk up to each other and hug on beat 6"""
    PARK.back(ctx, t, 0.3, crowd=False, rain=False)
    r = _hug(t)
    dog_to_heel(ctx, t, X8 + P_PH * 1.4, X8 + P_PH * 0.5, Y8 + P_PH * 0.08, T8, T8 + 2.0, P_PH * 0.3, flip=True)
    wrap = lambda c, rg: CA.neck_scarf(c, rg, blow=gusty(t), t=t, tail=0.5, wind=(1.0, -0.12))
    CA.pair(ctx, 'walk_up', X8, Y8, tall(FRIEND, P_PH), t, HUG, FRIEND, HER, H_VIEW, then='hug', extra={'a': wrap})
    PARK.front(ctx, t, 0.3, rain=False)
    CA.leaves(ctx, t, 0.7, 0, C.W, P_PH * 0.6, Y8, n=12, seed=8, size=P_PH * 0.03, speed=P_PH * 3)


CUES += [(HUG, 'thud')]
_p8a = FR.shot('two-shot', FR.pair(_hug(T8 + 0.6), ('friend', 'her')), size='full')
_p8b = FR.shot('two-shot', FR.pair(_hug(HUG), ('friend', 'her')), size='medium-wide')
frame(T8, _p8a, 'park two-shot')
CAM.key(T8 + 0.6, *_p8a)
CAM.key(HUG, *_p8b)
FRAMES[-1] = FR.move(FRAMES[-1], _p8b.with_(label='the hug'))


# ================================================================================================ 9 the scarf
T9 = start()
GIVE = T9 + 2 * BEAT
SMILE = T9 + 5 * BEAT
SCARF_SIZE = (1.4, 1.0, .45)
G_VIEW = -45.0                                           # round to her side: her face as she takes it


def _give(t):
    """the hand-over, solved (not drawn)"""
    return TG.solve('hand_over', t, GIVE, FRIEND, HER, G_VIEW, k=tall(FRIEND, P_PH) / F.stature(FRIEND), x=X8, y=Y8,
                    thing=CA.folded_scarf(), size=SCARF_SIZE)


@shot(8)
def give(ctx, t, lt):
    """her friend holds out the folded yellow scarf; her hands come up under it on beat 3; she takes it and smiles
    on beat 6"""
    PARK.back(ctx, t, 0.32, crowd=False, rain=False)
    cold = 1 - ramp(t, GIVE, SMILE)
    CA.pair(ctx, 'hand_over', X8, Y8, tall(FRIEND, P_PH), t, GIVE, FRIEND, HER, G_VIEW, thing=CA.folded_scarf(),
            size=SCARF_SIZE, mood={'b': ('worried', 0.7 * cold)} if cold > 0.01 else {'b': ('laugh', 0.6 * ramp(t, SMILE, SMILE + 0.4))})
    PARK.front(ctx, t, 0.32, rain=False)
    CA.leaves(ctx, t, 0.4, 0, C.W, P_PH * 0.6, Y8, n=8, seed=9, size=P_PH * 0.03, speed=P_PH * 3)


CUES += [(GIVE, 'blip'), (SMILE, 'pop')]
_p9 = FR.shot('two-shot', FR.pair(_give(GIVE), ('friend', 'her')), size='medium-close')
frame(T9, _p9, 'the scarf')


# ================================================================================================ 10 walk home
T10 = start()
LAMP = T10 + 4 * BEAT                                    # the park lamp comes on as they pass under it
V10 = P_PH * 0.42                                        # px a second: a stroll
X10 = P_PH * 0.55                                        # she starts at the left and walks right, toward the sun
Y10 = PA['path'][1] - P_PH * 0.02
YAW10 = 25.0
H10 = tall(HER, P_PH)
D10 = light.day(0.72, horizon=PA['_']['hz'])            # late afternoon: the sun low on the right, the way they walk


def walked10(t):
    """px she has walked by t (she stands before the shot starts, while the dissolve brings it in)"""
    return V10 * max(0.0, t - T10)


def her_rig10(t):
    """her solved rig at t, walking right (the cloth scarf hangs on it)"""
    d = walked10(t)
    return K.rig(HER, X10 + d, Y10, H10, F.walk(HER, d / (H10 / F.stature(HER)), yaw=YAW10), YAW10)


SCARF10 = K.Scarf(her_rig10, wind=K.Wind(lambda t: 1300 + 400 * math.sin(t * 1.3), angle=180, gusts=0.5, seed=10),
                  t0=T10, cols=('accent', 'accent', 'paper'), length=0.44)


def park_dusk(t):
    """the park's dial: a clear late afternoon (the hour's tint comes from light.day)"""
    return 0.36


def sunlit(ctx, draw, x, y, h, L, w=1.3):
    """a styled figure under the low sun: its long shadow on the path, its shade and its warm rim (w: the box's
    width in heights)"""
    cut = light.cutout(ctx, lambda: who(ctx, draw, (x, y)), light.box(x, y, h, w=h * w))
    light.lit(ctx, L, cut, ground=y, shadow=0.28, shade_a=0.16, rim_w=5.0)


@shot(8)
def dusk(ctx, t, lt):
    """the two walk home through the park toward the low sun, the yellow scarf streaming behind her; the lamp comes
    on as they pass under it (beat 5)"""
    d = walked10(t)
    pd = park_dusk(t)
    PARK.back(ctx, t, pd, crowd=False, rain=False)
    L = D10.light
    light.ambient(ctx, D10, a=4.0)                       # the land goes warm and low as the sun sinks
    light.glow(ctx, L, r=P_PH * 1.6, a=0.45)
    hf = tall(FRIEND, P_PH) * 0.97
    xf, yf = X10 + d - P_PH * 0.5, Y10 - P_PH * 0.05
    kf = hf / F.stature(FRIEND)
    sunlit(ctx, lambda cc: F.person(cc, xf, yf, hf, FRIEND, F.walk(FRIEND, d / kf + 0.4, yaw=YAW10), yaw=YAW10,
                                    expr='happy', look_at=(X10 + d, Y10 - H10 * 0.9)), xf, yf, hf, L)
    r = her_rig10(t)
    sunlit(ctx, lambda cc: K.wear(cc, t, [SCARF10], HER, X10 + d, Y10, H10, pose=r.p, yaw=YAW10, expr='happy'),
           X10 + d, Y10, H10, L)
    dx, dy = X10 + d + P_PH * 0.75, Y10 + P_PH * 0.06
    sunlit(ctx, lambda cc: AN.animal(cc, dx, dy, P_PH * 0.3, 'dog', pose='stand', t=t, dist=d, expr='happy'),
           dx, dy, P_PH * 0.3, L, w=4.0)
    PARK.front(ctx, t, pd, rain=False)
    lx, ly = PA['lamp']
    light.glow(ctx, light.Light(lx, ly, 'lamp', k=light.warm_up(t, LAMP), r=P_PH * 0.04), r=P_PH * 0.5, a=0.7)


CUES += [(LAMP, 'ding')]
_d1 = subject(HER, X10 + V10 * 2.5, Y10, H10, F.walk(HER, 0.0, yaw=YAW10), yaw=YAW10)
_d1f = frame(T10, FR.shot('wide', [_d1], zoom=1.3, cross=True), 'park walk')     # the way home runs the other way
CAM.follow(lambda t: (X10 + walked10(t) + P_PH * 0.5, _d1f[2]), T10, T10 + 8 * BEAT, blend=0.2)


# ================================================================================================ 11 home
T11 = start()
SEE = T11 + 2 * BEAT                                     # she sees the red scarf on the rack
I_X0, I_X1 = HA['door'][0], HA['door'][0] + H_PH * 0.45
NIGHT_HALL = 0.955                                       # the hall's dial: night outside, the porch light on


@shot(4)
def home(ctx, t, lt):
    """night: she comes in at the door in the yellow scarf, sees the red one still on the rack on beat 3 and laughs,
    pointing at it"""
    door = 1.0 - ramp(t, T11 + 2.6 * BEAT, T11 + 3.6 * BEAT, C.inout)
    HAL.back(ctx, t, NIGHT_HALL, door=door, lamp=1.0, post=0.0)
    CA.scarf_on_hook(ctx, HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.02, H_PH * 0.045)
    h = tall(HER, H_PH)
    w = ramp(t, T11 - 0.2, T11 + 1.4 * BEAT, C.out_cubic)
    x = C.mix(I_X0, I_X1, w)
    y = C.mix(HA['door'][1], H_FY, w)
    yaw = C.mix(30.0, 60.0, ramp(t, SEE - 0.3, SEE + 0.2))
    if 0.0 < w < 1.0:
        p = F.walk(HER, abs(x - I_X0) / (h / F.stature(HER)), yaw=yaw)
    else:
        p = F.blend(F.named('stand', HER, yaw=yaw), F.named('point-at', HER, yaw=yaw), ramp(t, SEE + 0.1, SEE + 0.45, C.out_back))
    hook = (HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.15)

    def draw(cc):
        r = F.person(cc, x, y, h, HER, p, yaw=yaw, expr=F.expr_at([(0, 'happy'), (SEE + 0.15, 'laugh')], t),
                     look_at=hook if t > SEE - 0.3 else None)
        CA.neck_scarf(cc, r, tail=0.5)
        return r
    who(ctx, draw, (x, y))
    HAL.front(ctx, t, NIGHT_HALL, door=door, lamp=1.0, post=0.0)


CUES += [(T11 + 0.1, 'thud'), (SEE, 'pop')]
_i1 = subject(HER, I_X1, H_FY, tall(HER, H_PH), yaw=60.0)
frame(T11, FR.shot('medium-wide', [_i1]), 'hall at night')


# ================================================================================================ 12 the sofa
LIV = scenes.load('living-room')
LA = LIV.layout()
L_PH = LA['person_h']
T12 = start()
TROT = T12 + 0.5 * BEAT                                  # the dog comes in with the red scarf
LEAP0 = T12 + 2.6 * BEAT                                 # it leaps; it lands on beat 4
DROP = T12 + 6 * BEAT                                    # the scarf lands on her on beat 7
TOSS = 0.45                                              # the dog tosses it up and over to her: its flight, s
TITLE = T12 + 7 * BEAT                                   # the title on beat 8, held to the end
SOFA_X, SOFA_Y = LA['seat_m'][0] - L_PH * 0.05, LA['seat_m'][1] + L_PH * 0.04    # her hips on the seat
LH = tall(HER, L_PH) * 1.05
LAMP12 = light.Light(LA['_']['lamp'][0], LA['floor'] - L_PH * 1.3, 'lamp', k=1.0, r=L_PH * 0.05)
DOG_TO = (LA['seat_r'][0] + L_PH * 0.28, LA['seat_r'][1] + L_PH * 0.04)          # the sofa's right end, by her feet
DOG_FROM = (DOG_TO[0] + L_PH * 0.9, LA['floor'] + L_PH * 0.28)


def red_scarf_hanging(ctx, x, y, w, t):
    """the red scarf held at its middle (in the dog's mouth): two tails swinging under (x, y)"""
    CA.scarf_on_hook(ctx, x, y, w, swing=0.12 * math.sin(t * 6.0), cols=('primary', 'paper'), fold=0.85)


@shot(12)
def sofa(ctx, t, lt):
    """night: she lies on the sofa in the yellow scarf, eyes shut; the dog trots in with the red scarf, leaps up on
    beat 4, tosses it onto her on beat 7; she turns her face to us and laughs; the title on beat 8, held"""
    LIV.back(ctx, t, 0.27)

    spot = {}

    def her(cc):
        r = CA.layer(cc, (SOFA_X - LH * 0.8, SOFA_Y - LH * 0.6, SOFA_X + LH * 0.8, SOFA_Y + LH * 0.2),
                     lambda c: F.lie(c, SOFA_X, SOFA_Y, LH, HER, on='back', head='left', pillow=LH * 0.09, knee=True,
                                     expr=F.expr_at([(0, 'sleepy'), (DROP + 0.15, 'laugh')], t),
                                     turn=55.0 * ramp(t, DROP + 0.1, DROP + 0.55)))    # she turns her face to us, laughing
        CA.neck_scarf(cc, r, tail=0.35, lie=True, at=0.35 - 0.3 * ramp(t, DROP + 0.1, DROP + 0.55))
        hx, hy = r.screen('hipR')
        sx, sy = r.screen('shR')
        spot['on'] = (C.mix(hx, sx, 0.55), C.mix(hy, sy, 0.55) - LH * 0.04)     # where the red scarf lands, across her
        if t >= DROP:                                     # landed: a small bounce, the tails over her side
            bx, by = spot['on']
            with C.at(cc, bx, by - LH * 0.03 * math.sin(math.pi * ramp(t, DROP, DROP + 0.22, LIN))):
                CA.scarf_on_hook(cc, 0, 0, LH * 0.04, cols=('primary', 'paper'), fold=0.75)
        return r
    who(ctx, her, (SOFA_X, SOFA_Y))
    u = ramp(t, LEAP0, LEAP0 + 1.5, LIN)
    walk = ramp(t, TROT, LEAP0, C.inout)
    fx = C.mix(C.W + L_PH * 0.9, DOG_FROM[0], walk)       # in from off the right edge
    holding = t < DROP - TOSS

    def dog(cc):
        g = AN.leap(cc, fx, DOG_FROM[1], L_PH * 0.3, 'dog', u=u, to=DOG_TO, t=t, flip=True, end='sit',
                    expr='happy', dist=None if u > 0 else (C.W + L_PH * 0.9 - DOG_FROM[0]) * walk)
        spot['mouth'] = AN.anchor(g['animal'], 'mouth')
        if holding:
            red_scarf_hanging(cc, *spot['mouth'], L_PH * 0.03, t)
        return g
    who(ctx, dog, (fx, DOG_FROM[1]))
    if DROP - TOSS <= t < DROP:                           # tossed: an arc from its mouth onto her, the tails trailing
        k = ramp(t, DROP - TOSS, DROP, LIN)
        (x0, y0), (x1, y1) = spot['mouth'], spot['on']
        x, y = C.mix(x0, x1, C.smooth(k)), C.mix(y0, y1, k) - LH * 0.22 * math.sin(math.pi * k)
        who(ctx, lambda cc: CA.scarf_on_hook(cc, x, y, C.mix(L_PH * 0.03, LH * 0.04, k), swing=-0.6 * math.sin(math.pi * k),
                                             cols=('primary', 'paper'), fold=C.mix(0.85, 0.75, k)), (x, y))
    LIV.front(ctx, t, 0.27)
    light.dark(ctx, LAMP12, level=0.45, reach=L_PH * 2.4)
    light.glow(ctx, LAMP12, r=L_PH * 0.5, a=0.5)


def overlay(ctx, t):
    """the title on a clay plaque, steady over the last shot (the camera does not move it)"""
    k = C.out_back(ramp(t, TITLE, TITLE + 0.45, LIN))
    if k > 0.01:
        size = C.H * 0.085
        w = C.text_w('a windy day', size, 'display') + size * 1.2
        h = size * 1.75
        with C.at(ctx, C.W / 2, C.H * 0.16, scale=0.5 + 0.5 * k):
            look.card(ctx, -w / 2, -h / 2, w, h, fill='paper', r=h * 0.35, shadow=True)
            look.title(ctx, 'a windy day', 0, size * 0.5, size, 'primary')


CUES += [(LEAP0 + 1.1, 'thud'), (DROP, 'pop'), (TITLE, 'ding')]
CAM.cut(T12, 1.0, C.W / 2, C.H / 2)
CAM.key(DROP, 1.9, LA['seat_m'][0] + L_PH * 0.3, LA['seat_m'][1] - L_PH * 0.3)          # a slow push in on the two of them
CAM.key(DROP + 0.95, 2.4, (SOFA_X - LH * 0.45 + DOG_TO[0]) / 2 + L_PH * 0.08, SOFA_Y - L_PH * 0.22)   # and in on her laugh, the dog by her feet

DUR = SHOTS[-1][1]
TRACK = Track(**music.grid(DUR, 'cozy', BPM))
SEAMS = {
    T3: tr.flash(),
    T4: tr.whip(),
    T6: tr.wind(angle=0),
    T8: tr.iris(x=C.W / 2, y=C.H * 0.45),
    T10: tr.dissolve(0.8),
    T11: tr.push(x=C.W / 2, y=C.H / 2),
    T12: tr.leak(),
}
HOLDS = [(TITLE + 0.5, DUR, 'the last picture holds for the title')]
EXPECT = [                                                       # windowed, so --check draws few extra frames
    FR.expect(FRAMES),                                           # every framing and every cut keeps the rules
    expect.in_frame('mug', P_LAND, P_FULL, margin=0.04),         # the pour lands in a mug we see whole
    expect.in_frame('park at 10?', MSG1 + 0.4, LOCK, margin=0.04),
    expect.in_frame('on my way!', MSG2 + 0.4, LOCK, margin=0.04),
    expect.in_frame('a windy day', TITLE + 0.5, DUR, margin=0.04),   # the title stays up, whole, to the end
]


def post(fr, t):
    """the brand's finish: the macro lens and its breathing light, a vignette, grain"""
    return finish.apply(fr, t)
