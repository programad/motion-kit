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
from motionkit import liquid as Q, cloth as K, light, framing as FR, transitions as tr, vfx, props, kinetic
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


HER = dressed('pop-zola', 'jacket', shirt='secondary', under='paper', trousers=C.mixc(S.ink, S.secondary, 0.3))
FRIEND = dressed('pop-mei', 'sweater', shirt=C.mixc(S.paper, S.muted, 0.25), trousers=C.mixc(S.ink, S.primary, 0.3))
SAM_H = F.stature(F.STYLES['pop-sam'])


def tall(st, ph):
    """a build's own height in px, where pop-sam is ph tall"""
    return ph * F.stature(st) / SAM_H


LIN = lambda x: x                            # a straight ramp, for dials


def ramp(t, a, b, fn=C.smooth):
    """0 before a, 1 after b, eased between"""
    return fn(C.clamp((t - a) / (b - a)))


def who(ctx, draw, at):
    """anything drawn in the film's look (motionkit/styled.py), standing on `at`"""
    return look.character(ctx, draw, at=at)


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
DOG_K = (KA['kettle'][0] + K_PH * 0.62, KA['floor'] + K_PH * 0.42)          # the dog asleep on the kitchen floor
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
    who(ctx, lambda cc: F.person(cc, K_HX, K_FL, h, HER, p, yaw=30.0, expr='happy' if t > CLICK else 'neutral',
                                 look_at=(kx, top - kh * 0.5)), (K_HX, K_FL))
    KIT.front(ctx, t, d)


CUES += [(CLICK, 'tick')]
_k1 = subject(HER, K_HX, K_FL, tall(HER, K_PH), yaw=30.0)
frame(T1, FR.shot('wide', [_k1]), 'kitchen wide')
_k1b = FR.shot('full', [_k1], zoom_k=0.72)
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


@shot(4)
def message(ctx, t, lt):
    """the phone close: her friend's message pops in on beat 1, her answer flies up on beat 3"""
    A = PHONE.layout()
    PHONE.back(ctx, t, 0.0)
    for i, (txt, t_in, mine) in enumerate((('park at 10?', MSG1, False), ('on my way!', MSG2, True))):
        bx, by, bw, bh = A['bubbles'][i]
        k = C.out_back(C.clamp((t - t_in) / 0.35))
        if k <= 0.01:
            continue
        with C.grow_from(ctx, bx + (bw if mine else 0), by + bh, k):
            look.card(ctx, bx, by, bw, bh, fill='secondary' if mine else 'paper', r=bh * 0.45)
            C.text_lines(ctx, [txt], bx + bh * 0.4, by, bw - bh * 0.8, bh, bh * 0.42, S.col('paper' if mine else 'ink'),
                         'text', 'l')
    PHONE.front(ctx, t, 0.0)


CUES += [(MSG1, 'pop'), (MSG2, 'whoosh')]


# ================================================================================================ 4 out of the door
HAL = scenes.load('hallway')
HA = HAL.layout()
H_PH = HA['person_h']
T4 = start()
KEYS = T4 + BEAT                                   # she takes the keys
BARK = T4 + 3 * BEAT
DOOR_O = T4 + 5 * BEAT                             # the door opens
H_FY = HA['floor'] + H_PH * 0.03                   # she stands by the wall
H_X0 = HA['keys'][0] - H_PH * 0.08
H_X1 = HA['door'][0] + H_PH * 0.3


def her_hall(t):
    """her pose in the hall: up to the keys, a turn to the door, three steps to it, a hand to the latch"""
    h = tall(HER, H_PH)
    kx, ky = HA['keys']
    u_up = ramp(t, T4, KEYS, C.out_cubic) * (1 - ramp(t, KEYS + 0.25, KEYS + 0.8, C.inout))
    walk = ramp(t, T4 + 2 * BEAT, T4 + 4.4 * BEAT, C.inout)
    x = C.mix(H_X0, H_X1, walk)
    dist = abs(H_X1 - H_X0) * walk
    yaw = C.mix(60.0, 160.0, ramp(t, T4 + 1.6 * BEAT, T4 + 2.4 * BEAT, C.inout))
    if 0.0 < walk < 1.0:
        p = F.walk(HER, dist / (h / F.stature(HER)), yaw=yaw)
        nm = None
    else:
        rest = (x + h * 0.12 * math.cos(math.radians(yaw)), H_FY - h * 0.46)
        if walk >= 1.0:
            latch = (HA['door'][0] + H_PH * 0.17, HA['floor'] - H_PH * 0.48)
            u = ramp(t, T4 + 4.4 * BEAT, DOOR_O, C.inout) * (1 - ramp(t, DOOR_O + 0.3, DOOR_O + 0.9, C.inout))
            tgt = (C.mix(rest[0], latch[0], u), C.mix(rest[1], latch[1], u))
        else:
            tgt = (C.mix(rest[0], kx, u_up), C.mix(rest[1], ky + H_PH * 0.02, u_up))
        p, nm, _ = AN.hand_to(HER, x, H_FY, h, tgt, 'stand', yaw=yaw)
    return p, x, yaw, h, nm


@shot(8)
def hall_out(ctx, t, lt):
    """she takes the keys off the hook on beat 2, the dog barks at the door, she goes to it and opens it onto the
    bright street on beat 6; her red scarf stays on the coat rack"""
    door = ramp(t, DOOR_O - 0.1, DOOR_O + 0.6, C.out_back)

    def cast(c):
        CA.scarf_on_hook(c, HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.02, H_PH * 0.045)
        dx = HA['door'][0] + H_PH * 0.55
        who(c, lambda cc: AN.animal(cc, dx, HA['hall'][1] - H_PH * 0.05, H_PH * 0.3, 'dog', pose='stand', t=t,
                                    expr='surprised' if abs(t - BARK) < 0.4 else 'happy', talk=C.clamp(1 - abs(t - BARK) / 0.25),
                                    flip=True), (dx, HA['hall'][1]))
        p, x, yaw, h, nm = her_hall(t)
        r = who(c, lambda cc: F.person(cc, x, H_FY, h, HER, p, yaw=yaw, expr='excited' if t > KEYS else 'happy'), (x, H_FY))
        if t > KEYS and nm:
            hx, hy = r.screen('hand' + nm)
            props.keys(c, hx, hy + H_PH * 0.02, H_PH * 0.06) if hasattr(props, 'keys') else None
    HAL.back(ctx, t, 0.1, door=door, post=0.0)
    cast(ctx)
    HAL.front(ctx, t, 0.1, door=door, post=0.0)


CUES += [(KEYS, 'tick'), (BARK, 'pop'), (DOOR_O, 'whoosh')]
_h1 = subject(HER, (H_X0 + H_X1) / 2, H_FY, tall(HER, H_PH), yaw=160.0)
frame(T4, FR.shot('full', [_h1]), 'hall full')


# ================================================================================================ 5 left behind
T5 = start()
SLAM = T5 + 0.05


def scarf_swing(t):
    """the scarf's swing after the slam: a kick, then a pendulum dying away"""
    d = t - SLAM
    if d < 0:
        return 0.0
    return 0.32 * math.exp(-d / 0.55) * math.sin(d * 2 * math.pi / 0.9)


@shot(4)
def left_behind(ctx, t, lt):
    """the door slams on beat 1 and the red scarf swings on the empty coat rack in the draught, and settles"""
    HAL.back(ctx, t, 0.1, door=1.0 - ramp(t, T5 - 0.3, SLAM, C.in_cubic), post=0.0)
    CA.scarf_on_hook(ctx, HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.02, H_PH * 0.045, swing=scarf_swing(t))
    HAL.front(ctx, t, 0.1, door=0.0, post=0.0)


CUES += [(SLAM, 'thud')]
CAM.shake(SLAM, 1.4)
hx, hy = HA['hook_r']
frame(T5, FR.shot('insert', [FR.thing((hx - H_PH * 0.25, hy - H_PH * 0.12, hx + H_PH * 0.25, hy + H_PH * 0.75), 'scarf')]), 'the scarf')


# ================================================================================================ 6 the walk
ST = scenes.load('city-street')
SA = ST.layout()
S_PH = SA['person_h']
T6 = start()
GUST1 = T6 + 2 * BEAT
S_FY = SA['walker'][1]
S_X0 = SA['walker'][0] - S_PH * 2.4
WALK_V = S_PH * 0.75                                       # px a second


def wind6(t):
    """the street's wind: a breeze, then the gusts start on beat 3"""
    return 300 + 1300 * ramp(t, GUST1 - 0.4, GUST1 + 0.3)


BUNT = K.Bunting((SA['light'][0] + S_PH * 0.05, SA['light'][1] - S_PH * 0.3), (SA['seat'][0] + S_PH * 0.8, SA['light'][1] - S_PH * 0.35),
                 n=9, wind=K.Wind(wind6, gusts=0.6, seed=6), t0=T6, cols=('primary', 'accent', 'paper', 'secondary'))


@shot(8)
def street(ctx, t, lt):
    """she walks the dog down the street; the wind gets up on beat 3, leaves fly, the bunting snaps"""
    dist = WALK_V * lt
    ST.back(ctx, t, 0.15, traffic=0.6)
    BUNT.draw(ctx, t)
    who(ctx, lambda cc: AN.walk_dog(cc, S_X0, S_FY, S_PH * 0.3, dist, height=tall(HER, S_PH), build=HER, t=t, pull=0.9),
        (S_X0 + dist, S_FY))
    ST.front(ctx, t, 0.15, traffic=0.6)
    CA.leaves(ctx, t, ramp(t, GUST1 - 0.3, GUST1 + 0.5), 0, C.W, S_PH * 0.5, S_FY, n=16, seed=6, size=S_PH * 0.05)


CUES += [(GUST1, 'whoosh'), (GUST1 + 2 * BEAT, 'whoosh')]
_s1 = subject(HER, S_X0 + WALK_V * 2.5, S_FY, tall(HER, S_PH), F.walk(HER, 0.0, yaw=0.0), yaw=0.0)
frame(T6, FR.shot('full', [_s1], zoom_k=0.75), 'street full')
CAM.follow(lambda t: (S_X0 + WALK_V * (t - T6) + S_PH * 0.4, S_FY - S_PH * 0.55), T6, T6 + 8 * BEAT)


# ================================================================================================ 7 the gust
T7 = start()
GUST2 = T7 + 0.05
SHIVER = T7 + 2 * BEAT
X7 = S_X0 + WALK_V * 8 * BEAT + S_PH * 0.2


def her_cold(t):
    """the gust: the shoulders come up, a hand goes to the bare neck, a shiver"""
    h = tall(HER, S_PH)
    u = ramp(t, GUST2, GUST2 + 0.35, C.out_back)
    p = F.shrug(HER, u)
    r0 = K.rig(HER, X7, S_FY, h, p, 60.0)
    nx, ny = r0.screen('neckB')
    rest = (X7 + h * 0.1, S_FY - h * 0.45)
    v = ramp(t, GUST2 + 0.15, GUST2 + 0.6, C.inout)
    p, nm, _ = AN.hand_to(HER, X7, S_FY, h, (C.mix(rest[0], nx + h * 0.02, v), C.mix(rest[1], ny + h * 0.03, v)), p, yaw=60.0)
    return p, h


@shot(4)
def gust(ctx, t, lt):
    """at the crossing a gust hits: her shoulders come up, a hand goes to her bare neck, she shivers on beat 3"""
    ST.back(ctx, t, 0.2, traffic=0.4, light='red')
    p, h = her_cold(t)
    jit = 2.5 * math.sin(t * 70) * ramp(t, SHIVER - 0.1, SHIVER + 0.1) * (1 - ramp(t, SHIVER + 0.5, SHIVER + 0.8))
    who(ctx, lambda cc: AN.animal(cc, X7 + S_PH * 0.45, S_FY + 2, S_PH * 0.3, 'dog', pose='sit', t=t, expr='sad', ears='back'),
        (X7 + S_PH * 0.45, S_FY))
    who(ctx, lambda cc: F.person(cc, X7 + jit, S_FY, h, HER, p, yaw=60.0, expr='worried'), (X7, S_FY))
    ST.front(ctx, t, 0.2, traffic=0.4, light='red')
    CA.leaves(ctx, t, 1.0, X7 - S_PH * 1.5, X7 + S_PH * 1.5, S_FY - S_PH * 1.2, S_FY - S_PH * 0.1, n=10, seed=7, size=S_PH * 0.04,
              speed=S_PH * 4)
    vfx.emote(ctx, t, SHIVER, X7 + S_PH * 0.22, S_FY - S_PH * 1.05, 'sweat', size=S_PH * 0.14, col='secondary')


CUES += [(GUST2, 'whoosh'), (SHIVER, 'blip')]
CAM.shake(GUST2, 0.8)
_g1 = subject(HER, X7, S_FY, tall(HER, S_PH), F.shrug(HER, 1.0), yaw=60.0)
frame(T7, FR.shot('medium', [_g1]), 'the gust')


# ================================================================================================ 8 the hug
PARK = scenes.load('park')
PA = PARK.layout()
P_PH = PA['person_h']
T8 = start()
HUG = T8 + 5 * BEAT
X8, Y8 = PA['path'][0] - P_PH * 0.75, PA['path'][1] - P_PH * 0.04
WIND8 = K.Wind(lambda t: 900 + 700 * ramp(t, HUG - 0.6, HUG), angle=180, gusts=0.5, seed=8, z=-0.2)


def _hug_scene(t):
    """the walk-up and the hug, solved (not drawn)"""
    return TG.solve('walk_up', t, HUG, HER, FRIEND, 15.0, k=tall(HER, P_PH) / F.stature(HER), x=X8, y=Y8, then='hug')


@shot(8)
def hug(ctx, t, lt):
    """her friend waits on the path, a yellow scarf streaming; they walk up to each other and hug on beat 6"""
    PARK.back(ctx, t, 0.3, crowd=False, rain=False)
    dx = X8 - P_PH * 0.75
    who(ctx, lambda cc: AN.animal(cc, dx, Y8, P_PH * 0.3, 'dog', pose='sit', t=t, expr='happy'), (dx, Y8))
    CA.pair(ctx, 'walk_up', X8, Y8, tall(HER, P_PH), t, HUG, HER, FRIEND, 15.0, then='hug')
    PARK.front(ctx, t, 0.3, rain=False)
    CA.leaves(ctx, t, 0.7, 0, C.W, P_PH * 0.3, Y8, n=12, seed=8, size=P_PH * 0.04, speed=P_PH * 3)


CUES += [(HUG, 'thud')]


# ================================================================================================ 9 the scarf
T9 = start()
GIVE = T9 + 2 * BEAT


@shot(8)
def give(ctx, t, lt):
    """her friend holds out the folded yellow scarf; her hands come up under it on beat 3; she takes it and smiles"""
    PARK.back(ctx, t, 0.32, crowd=False, rain=False)
    CA.pair(ctx, 'hand_over', X8, Y8, tall(FRIEND, P_PH), t, GIVE, FRIEND, HER, 190.0, thing=CA.folded_scarf(),
            size=(1.6, .9, .35))
    PARK.front(ctx, t, 0.32, rain=False)


CUES += [(GIVE, 'blip')]


# ================================================================================================ 10 walk home
T10 = start()
LAMP = T10 + 4 * BEAT
X10 = PA['path'][0] + P_PH * 0.2


@shot(8)
def dusk(ctx, t, lt):
    """the two walk home through the park at dusk, the yellow scarf flying from her neck; the lamp comes on"""
    PARK.back(ctx, t, 0.62, crowd=False, rain=False)
    TG.play(ctx, 'stroll', X10, Y8, tall(HER, P_PH) * 0.9, t, T10 + 0.2, HER, FRIEND, 220.0, steps=9, start=True)
    PARK.front(ctx, t, 0.62, rain=False)


CUES += [(LAMP, 'ding')]


# ================================================================================================ 11 home
T11 = start()


@shot(4)
def home(ctx, t, lt):
    """she comes in out of the dark in the yellow scarf, sees the red one still on the rack and laughs"""
    door = 1.0 - ramp(t, T11 + 3 * BEAT, T11 + 4 * BEAT)
    HAL.back(ctx, t, 0.9, door=1.0, lamp=1.0, post=0.0)
    CA.scarf_on_hook(ctx, HA['hook_r'][0], HA['hook_r'][1] + H_PH * 0.02, H_PH * 0.045)
    x, y = HA['door'][0], HA['door'][1]
    h = tall(HER, H_PH) * 0.96

    def draw(cc):
        r = F.person(cc, x, y, h, HER, 'stand', yaw=90.0, expr='laugh' if t > T11 + 2 * BEAT else 'neutral',
                     look_at=HA['hook_r'] if t > T11 + 1.5 * BEAT else None)
        CA.neck_scarf(cc, r, tail=0.5)
        return r
    who(ctx, draw, (x, y))
    HAL.front(ctx, t, 0.9, door=1.0, lamp=1.0, post=0.0)


# ================================================================================================ 12 the sofa
LIV = scenes.load('living-room')
LA = LIV.layout()
T12 = start()
LEAP0 = T12 + 4 * BEAT
LAND = LEAP0 + 1.5
DROP = T12 + 8 * BEAT
TITLE = T12 + 9 * BEAT


@shot(12)
def sofa(ctx, t, lt):
    """she lies on the sofa in the yellow scarf; the dog leaps up with the red scarf and drops it on her; the title"""
    LIV.back(ctx, t, 0.27)
    sx, sy = LA['seat_l'][0] - LA['person_h'] * 0.1, LA['seat_l'][1] + LA['person_h'] * 0.02
    h = tall(HER, LA['person_h']) * 1.1

    def draw(cc):
        r = F.lie(cc, sx + h * 0.3, sy, h, HER, on='back', head='left', pillow=h * 0.08, knee=True,
                  expr='laugh' if t > DROP else 'happy')
        CA.neck_scarf(cc, r, tail=0.4, lie=True)
        return r
    who(ctx, draw, (sx, sy))
    u = C.clamp((t - LEAP0) / 1.5)
    fx, fy = LA['seat_r'][0] + LA['person_h'] * 0.9, LA['floor'] + LA['person_h'] * 0.3
    who(ctx, lambda cc: AN.leap(cc, fx, fy, LA['person_h'] * 0.3, 'dog', u=u, to=LA['seat_r'], t=t, flip=True), (fx, fy))
    LIV.front(ctx, t, 0.27)
    k = C.land(t, TITLE)
    if k > 0.01:
        with C.at(ctx, C.W / 2, C.H * 0.2, scale=0.6 + 0.4 * k):
            look.title(ctx, 'a windy day', 0, 50, 120, 'paper')


CUES += [(LAND, 'thud'), (DROP, 'pop'), (TITLE, 'ding')]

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


def post(fr, t):
    """the brand's finish: the macro lens and its breathing light, a vignette, grain"""
    return finish.apply(fr, t)
