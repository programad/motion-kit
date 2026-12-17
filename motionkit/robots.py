"""Robots and bots: a screen face for machines, a family of original robots, their walk, roll and hover.

    robots.screen_face(ctx, cx, cy, w, h, 'happy', t=t)             # LED eyes and mouth on a dark screen
    robots.robot(ctx, x, y, 240, kind='desk', expr='joy', pose='wave', t=t)
    robots.robot(ctx, x0 + d, y, 240, kind='rover', dist=d, t=t)    # wheels turn by the distance covered

Everything is drawn with look.block / look.ink and brand colour NAMES (body=, trim=, screen=, led=), so a robot
restyles with every look. The expression names are the ones of faces.EXPRESSIONS, plus the machine states in STATES.
A robot is anchored at the ground point under it and sized by its height in pixels (antenna not counted).

    python -m motionkit.robots out/robots.png      # the review sheets, on two brands, and the checks
"""
import math
from . import core as C
from . import look
from . import faces
from . import style as _style

STATES = ('loading', 'error', 'offline', 'scan', 'speak')        # machine-only screens, used like an expression name
SCREENS = tuple(faces.EXPRESSIONS) + STATES             # every name screen_face() takes
SWAP = 0.3          # seconds a screen takes to change: the old face shuts to a line, the new one opens from it

_X_EYES = ('x', 'wavy', None)


def _pal(led, warn, screen):
    """the screen colours from brand names: (screen, led, warn)"""
    s = look.S()
    sc = s.col(screen)
    if _style.luminance(sc) > 0.4:                          # a look with light ink (chalk, blueprint): the glass stays dark
        sc = C.shade(min((s.col('bg'), s.col('ink'), sc), key=_style.luminance), -0.45)
    ledc = C.shade(s.col('secondary'), 0.45) if led is None else s.col(led)
    if _style.contrast(ledc, sc) < 3:
        ledc = C.shade(ledc, 0.6)
    warnc = C.shade(s.col('primary'), 0.25) if warn is None else s.col(warn)
    if _style.contrast(warnc, sc) < 3:
        warnc = C.shade(warnc, 0.5)
    return sc, ledc, warnc


def _dark(trimc):
    """the colour of feet, tracks and bases: near the ink, unless the ink would vanish into the background"""
    s = look.S()
    d = C.mixc(s.col('ink'), trimc, 0.25)
    return d if _style.contrast(d, s.col('bg')) >= 1.5 else C.shade(trimc, -0.25)


def _hz(f, loop):
    """a rate in cycles a second, snapped to a whole number of cycles in `loop` seconds when a loop is given"""
    return f if not loop else max(1, round(f * loop)) / loop


def _rad(w, loop):
    """a rate in radians a second, snapped to a whole number of turns in `loop` seconds when a loop is given"""
    return w if not loop else max(1, round(w * loop / C.TAU)) * C.TAU / loop


def _loop_blink(t, seed, loop, every=3.4, dur=0.16):
    """faces.blink() inside a loop of `loop` seconds: only the blinks that start and end inside it, so the last
    frame is the first"""
    ph = t % loop
    q = (ph + seed * 1.37) % every
    if q >= dur or ph - q < 0 or ph - q > loop - dur:
        return 1.0
    return 1 - math.sin(math.pi * C.lin(q, 0, dur))


def _leds(ctx, name, w, h, t, seed, look_at, talk, col, warn, g, blinks, loop=None):
    """one screen's lit shapes around the origin; g > 0 fattens every shape (the glow pass)"""
    r = min(w * 0.5, h * 0.72)
    lw = max(r * 0.1, 2.0) + g
    er = r * 0.15
    ex = min(w * 0.23, r * 0.52)
    ey = -h * 0.1

    def stroke(fn, c=col, k=1.0):
        ctx.new_path(); fn(); C.stroke(ctx, c, lw * k)

    def fill(fn, c=col):
        ctx.new_path(); fn(); C.src(ctx, c)
        if g:
            ctx.fill_preserve(); C.stroke(ctx, c, g)
        else:
            ctx.fill()

    if name == 'loading':                                   # three dots, each swelling in turn (no hop)
        for i in (-1, 0, 1):
            p = 0.5 + 0.5 * math.cos(C.TAU * (t * _hz(0.8, loop) - (i + 1) / 3.0))
            fill(lambda: ctx.arc(i * r * 0.62, 0, er * (0.55 + 0.75 * p * p), 0, C.TAU))
        return
    if name == 'offline':                                   # the dot a switched-off tube leaves
        fill(lambda: ctx.arc(0, 0, er * 0.32, 0, C.TAU), C.alpha(col, 0.45))
        return
    if name == 'speak':                                     # a voice: five bars that follow `talk`, never still, never a jump
        for i in range(-2, 3):
            lv = 0.14 + 0.86 * C.clamp(talk) * (0.35 + 0.65 * abs(C.noise1(t * 4.0 + i * 3.7, seed + i))) * (1 - 0.12 * abs(i))
            hh = h * 0.34 * lv
            fill(lambda: C.rrect(ctx, i * r * 0.36 - lw * 0.7, -hh, lw * 1.4, 2 * hh, lw * 0.6))
        return
    if name == 'scan':                                      # a bar sweeping from side to side, eased at each end
        x = w * 0.36 * math.sin(C.TAU * _hz(0.35, loop) * t + seed)
        v = math.cos(C.TAU * _hz(0.35, loop) * t + seed)
        fill(lambda: C.rrect(ctx, x - lw * 0.6, -h * 0.3, lw * 1.2, h * 0.6, lw * 0.5))
        fill(lambda: C.rrect(ctx, x - v * lw * 2.2 - lw * 0.3, -h * 0.24, lw * 0.6, h * 0.48, lw * 0.3), C.alpha(col, 0.4))
        return
    if name == 'error':
        eyes, mouth, brows = _X_EYES
        col = warn
    else:
        eyes, mouth, brows = faces.EXPRESSIONS[name]
    gx, gy = look_at[0] * w * 0.07, look_at[1] * h * 0.07
    open_ = (faces.blink(t, seed) if not loop else _loop_blink(t, seed, loop)) if blinks else 1.0

    for side in (-1, 1):
        x, y = side * ex + gx, ey + gy
        kind = eyes
        if kind == 'wink':
            kind = 'arc' if side == 1 else 'dot'
        if kind == 'dot':
            hh = er * 1.5 * max(0.14, open_)
            fill(lambda: C.rrect(ctx, x - er * 0.8, y - hh, er * 1.6, 2 * hh, min(er * 0.7, hh)))
        elif kind == 'side':
            hh = er * 1.3 * max(0.14, open_)
            fill(lambda: C.rrect(ctx, x + er * 0.2, y - er * 0.5 - hh, er * 1.6, 2 * hh, min(er * 0.7, hh)))
        elif kind == 'half':
            fill(lambda: C.rrect(ctx, x - er, y - er * 0.1, er * 2, er * 1.4, er * 0.5))
            stroke(lambda: (ctx.move_to(x - er * 1.4, y - er * 0.9), ctx.line_to(x + er * 1.4, y - er * 0.9)))
        elif kind == 'wide':
            stroke(lambda: ctx.arc(x, y, er * 1.65, 0, C.TAU))
            fill(lambda: ctx.arc(x + gx * 0.5, y + gy * 0.5, er * 0.62, 0, C.TAU))
        elif kind == 'arc':
            stroke(lambda: ctx.arc(x, y + er * 0.9, er * 1.5, math.pi * 1.15, math.pi * 1.85))
        elif kind == 'closed':
            stroke(lambda: ctx.arc(x, y - er * 0.9, er * 1.5, math.pi * 0.15, math.pi * 0.85))
        elif kind == 'line':
            stroke(lambda: (ctx.move_to(x - er * 1.4, y), ctx.line_to(x + er * 1.4, y)))
        elif kind == 'heart':
            fill(lambda: C.heart_path(ctx, x, y, er * 2.0))
        elif kind == 'x':
            stroke(lambda: (ctx.move_to(x - er * 1.1, y - er * 1.1), ctx.line_to(x + er * 1.1, y + er * 1.1),
                            ctx.move_to(x + er * 1.1, y - er * 1.1), ctx.line_to(x - er * 1.1, y + er * 1.1)))
        if brows:
            by = y - er * 2.7
            tilt = {'sad': -0.3, 'angry': 0.34, 'up': 0.0}[brows] * side
            lift = -er * 0.5 if brows == 'up' else 0.0
            stroke(lambda: (ctx.move_to(x - er * 1.3, by + lift + tilt * er * 2.2), ctx.line_to(x + er * 1.3, by + lift - tilt * er * 2.2)), k=0.8)

    mx, my, mw = gx * 0.6, h * 0.24 + gy * 0.5, r * 0.34
    if talk > 0.05 and mouth in ('smile', 'flat', 'smirk', 'wavy'):
        hh = mw * (0.12 + 0.42 * talk)
        fill(lambda: C.rrect(ctx, mx - mw * 0.6, my - hh, mw * 1.2, 2 * hh, min(hh, mw * 0.3)))
    elif mouth == 'smile':
        stroke(lambda: ctx.arc(mx, my - mw * 0.75, mw, math.pi * 0.2, math.pi * 0.8))
    elif mouth == 'grin':
        fill(lambda: (ctx.move_to(mx - mw, my - mw * 0.25), ctx.line_to(mx + mw, my - mw * 0.25),
                      ctx.arc(mx, my - mw * 0.25, mw, 0, math.pi), ctx.close_path()))
    elif mouth == 'frown':
        stroke(lambda: ctx.arc(mx, my + mw * 1.0, mw, math.pi * 1.22, math.pi * 1.78))
    elif mouth == 'flat':
        stroke(lambda: (ctx.move_to(mx - mw * 0.7, my), ctx.line_to(mx + mw * 0.7, my)))
    elif mouth == 'smirk':
        stroke(lambda: (ctx.move_to(mx - mw * 0.7, my + mw * 0.1), ctx.line_to(mx + mw * 0.3, my + mw * 0.1), ctx.line_to(mx + mw * 0.8, my - mw * 0.4)))
    elif mouth == 'wavy':
        stroke(lambda: (ctx.move_to(mx - mw, my + mw * 0.15), ctx.line_to(mx - mw * 0.5, my - mw * 0.15), ctx.line_to(mx, my + mw * 0.15),
                        ctx.line_to(mx + mw * 0.5, my - mw * 0.15), ctx.line_to(mx + mw, my + mw * 0.15)))
    elif mouth == 'o':
        stroke(lambda: ctx.arc(mx, my, mw * 0.36, 0, C.TAU))
    elif mouth == 'gasp':
        fill(lambda: C.oval(ctx, mx, my + mw * 0.1, mw * 0.5, mw * 0.7))
    if name == 'cry':
        for side in (-1, 1):
            k = (t * _hz(1.3, loop) + (0.5 if side == 1 else 0)) % 1.0
            d = er * 0.8 * math.sin(math.pi * k) ** 0.5
            fill(lambda: C.rrect(ctx, side * ex - d / 2, ey + er * 1.2 + k * h * 0.3, d, d * 1.5, d * 0.3))


def screen_face(ctx, cx, cy, w, h, expr='neutral', t=0.0, seed=0, look_at=(0.0, 0.0), talk=0.0, expr_mix=None,
                screen='ink', led=None, warn=None, glow=True, blinks=True, frame=True, loop=None):
    """a machine's face: LED eyes and mouth on a dark screen w x h centred on cx, cy. expr: any name in SCREENS
    (the 16 of faces.EXPRESSIONS, or 'loading', 'error', 'offline', 'scan', 'speak': voice bars driven by talk). expr_mix=(a, b, k) is the change from
    a to b at k 0..1 (the old face shuts to a line, the new one opens: never a pop); look_at -1..1; talk 0..1.
    loop: seconds after which the face is the same again (blinks and the loading and scan cycles fit inside it)."""
    a, b, k = expr_mix if expr_mix else (expr, expr, 1.0)
    if a == b:
        k = 1.0
    sc, ledc, warnc = _pal(led, warn, screen)
    off = (1 - k) * (a == 'offline') + k * (b == 'offline')            # how switched off the screen is
    if off:
        sc = C.mixc(sc, look.S().col('muted'), 0.3 * off)
    rr = min(w, h) * 0.24

    def path():
        C.rrect(ctx, cx - w / 2, cy - h / 2, w, h, rr)
    if frame:
        look.block(ctx, path, sc, shadow=False)
    name, sy = (a, 1 - C.smooth(2 * k)) if k < 0.5 else (b, C.smooth(2 * k - 1))
    sy = max(0.07, sy)
    with C.clip(ctx, path):
        with C.at(ctx, cx, cy, sx=1.0, sy=sy):
            if glow:
                C.group(ctx, lambda: _leds(ctx, name, w, h, t, seed, look_at, talk, ledc, warnc, min(w, h) * 0.09, blinks, loop), 0.22)
            _leds(ctx, name, w, h, t, seed, look_at, talk, ledc, warnc, 0.0, blinks, loop)
        if frame and off < 1:                                              # a soft highlight across the glass
            C.group(ctx, lambda: (ctx.new_path(), C.poly(ctx, [(cx - w * 0.5, cy - h * 0.5), (cx - w * 0.12, cy - h * 0.5), (cx - w * 0.42, cy + h * 0.5), (cx - w * 0.5, cy + h * 0.5)]),
                                  C.fill(ctx, look.S().col('paper'))), 0.07 * (1 - off))


def expr_at(plan, t, swap=SWAP):
    """[(t0, name), ...] -> (name before, name after, k 0..1) at t: each change is eased over `swap` seconds.
    Pass the result as expr_mix= to screen_face() or robot()."""
    plan = sorted(plan)
    cur = plan[0][1]
    for t0, name in plan[1:]:
        if t < t0 - swap / 2:
            break
        if t < t0 + swap / 2:
            return cur, name, (t - (t0 - swap / 2)) / swap
        cur = name
    return cur, cur, 1.0


# ---------- the robot family ----------
# every kind is designed 200 units tall (antenna not counted), feet or wheels on y = 0, and scaled to `s` pixels
KINDS = {
    'desk':    dict(rel=0.62, hip=(22, -50), leg=(23, 24), limb=13, foot=(32, 12), sho=(55, -106), arm=(30, 28), stride=50, shadow=62,
                    head=(0, -164, 76, 50), style='box'),
    'android': dict(rel=1.0, hip=(15, -106), leg=(52, 52), limb=12, foot=(30, 10), sho=(37, -157), arm=(38, 36), stride=90, shadow=48,
                    head=(0, -183, 44, 24), style='crest', hand='hand', hang=7, track=0.4),
    'chat':    dict(rel=0.4, hip=(28, -32), leg=(14.5, 14.5), limb=12, foot=(32, 13), sho=(64, -100), arm=(24, 22), stride=34, shadow=70,
                    head=(0, -112, 96, 72)),
    'drone':   dict(rel=0.5, sho=(50, -88), arm=(24, 22), limb=10, shadow=50, head=(0, -124, 78, 50)),
    'wheel':   dict(rel=0.6, sho=(45, -112), arm=(28, 26), limb=12, shadow=46, head=(0, -158, 70, 42), wheel=30, wheels=(0,), style='dome'),
    'rover':   dict(rel=0.7, sho=(45, -92), arm=(30, 28), limb=12, shadow=84, head=(0, -160, 78, 44), wheel=14, wheels=(-48, 0, 48), style='hood'),
}
WALKERS = ('desk', 'android', 'chat')
HEADS = ('box', 'visor', 'dome', 'hood', 'crest')              # robot(head_style=): the head around the screen; chat and drone carry the screen on the body
TOOLS = ('claw', 'hand', 'welder', 'brush', 'screwdriver', 'tray', 'magnet')      # robot(tool=): what sits on a wrist
GEAR = ('wrench', 'scanner', 'tablet', 'broom', 'can')    # hand tools: held in a jointed hand (holding()) or clamped in a claw (tool=)
STANCE = 0.6        # the share of a step cycle a foot spends planted (above 0.5: both feet are down between steps)

# pose: each arm is (shoulder, elbow) in degrees. Shoulder 0 = hanging straight down, 90 = straight out to its side,
# 180 = straight up; elbow adds to it (+ lifts the forearm further out and up, - folds it in across the body).
# head = tilt in degrees, drop = how far the head and chest sink (units), claw = 0 shut .. 1 open
POSES = {
    'idle':  dict(l=(8, 12), r=(8, 12), head=0, drop=0, claw=0.4),
    'wave':  dict(l=(8, 12), r=(128, 38), head=4, drop=0, claw=1.0),
    'point': dict(l=(8, 12), r=(96, 0), head=0, drop=0, claw=0.0),
    'think': dict(l=(10, -75), r=(28, 132), head=-7, drop=0, claw=0.3),
    'cheer': dict(l=(152, 14), r=(152, 14), head=0, drop=-2, claw=1.0),
    'shrug': dict(l=(34, 84), r=(34, 84), head=6, drop=-3, claw=1.0),
    'carry': dict(l=(30, -88), r=(30, -88), head=0, drop=0, claw=0.8),
    'type':  dict(l=(16, -82), r=(16, -82), head=0, drop=2, claw=0.5),
    'slump': dict(l=(3, 2), r=(3, 2), head=0, drop=9, claw=0.2),
}
POSES.update({
    'present': dict(l=(8, 12), r=(72, 34), head=3, drop=0, claw=1.0),
    'hips':    dict(l=(40, -100), r=(40, -100), head=0, drop=0, claw=0.2),
    'salute':  dict(l=(6, 8), r=(104, 88), head=0, drop=-2, claw=0.0),
    'open':    dict(l=(78, 18), r=(78, 18), head=0, drop=-1, claw=1.0),
})
POSES['sad-slump'] = POSES['slump']

# a robot hand (the android's): how far each of its three fingers is curled (0 straight .. 1 folded into the palm),
# how far they fan out (0 together .. 1 wide), and how far the thumb stands out (0 tucked across .. 1 out)
HANDS = {
    'relax':  (0.35, 0.42, 0.5, 0.22, 0.45),
    'open':   (0.0, 0.0, 0.0, 0.85, 1.0),
    'flat':   (0.0, 0.0, 0.0, 0.06, 0.3),
    'fist':   (1.0, 1.0, 1.0, 0.0, 0.15),
    'grip':   (0.8, 0.84, 0.88, 0.0, 0.3),
    'point':  (0.0, 1.0, 1.0, 0.0, 0.2),
    'thumbs': (1.0, 1.0, 1.0, 0.0, 1.0),
    'pinch':  (0.6, 1.0, 1.0, 0.0, 0.75),
}
POSE_HANDS = dict(idle=('relax', 'relax'), wave=('relax', 'open'), point=('relax', 'point'), think=('relax', 'relax'),
                  cheer=('open', 'open'), shrug=('open', 'open'), carry=('grip', 'grip'), type=('relax', 'relax'),
                  slump=('relax', 'relax'), present=('relax', 'flat'), hips=('fist', 'fist'), salute=('relax', 'flat'),
                  open=('open', 'open'))
for _n, _p in POSES.items():                            # every pose carries its hands, so a change of pose blends them
    _p['hl'], _p['hr'] = (HANDS[h] for h in POSE_HANDS.get(_n, ('relax', 'relax')))
ELBOW = 150.0       # an android's elbow folds at most this far either way (degrees); seen from the side only forwards
WRIST = 70.0        # a hand bends this far from its forearm, no further (degrees)


def hand_of(h):
    """a hand shape: a name in HANDS or a vector of five numbers -> the vector"""
    return tuple(HANDS[h]) if isinstance(h, str) else tuple(h)


def blend_pose(a, b, k, clamp=True):
    """the pose between two poses (names or pose dicts) at k 0..1: every joint angle is mixed, so arms swing over
    (clamp=False lets k run past 1: a servo's overshoot)"""
    a = POSES[a] if isinstance(a, str) else a
    b = POSES[b] if isinstance(b, str) else b
    k = C.clamp(k) if clamp else k
    out = {}
    for key in ('l', 'r'):
        out[key] = (C.mix(a[key][0], b[key][0], k), C.mix(a[key][1], b[key][1], k))
    for key in ('head', 'drop', 'claw'):
        out[key] = C.mix(a[key], b[key], k)
    for key in ('hl', 'hr'):
        if key in a and key in b:
            out[key] = tuple(C.mix(p, q, k) for p, q in zip(a[key], b[key]))
    out['names'] = (a.get('names', (None, None))[1] if k < 0.5 else None, None)
    return out


def pose_at(plan, t, dur=0.45, ease=None):
    """[(t0, pose name), ...] -> the pose dict at t; each change starts at its t0 and eases over `dur` seconds.
    Pass the result as pose= to robot(). ease=robots.servo (with dur=SERVO['dur']) moves like a machine."""
    plan = sorted(plan)
    cur = dict(POSES[plan[0][1]], live=(plan[0][1], 1.0))
    for t0, name in plan[1:]:
        if t <= t0:
            break
        if ease is None:
            k = C.inout(C.lin(t, t0, t0 + max(dur, C.MIN_EASE)))
            cur = dict(blend_pose(cur, name, k), live=(name, k))
        else:
            k = ease(C.lin(t, t0, t0 + max(dur, C.MIN_EASE)))
            cur = dict(blend_pose(cur, name, k, clamp=False), live=(name, C.clamp(k)))
    return cur


# ---------- servo motion: a machine moves quickly, overshoots a hair, stops dead and holds ----------
SERVO = dict(dur=0.2, over=0.05, peak=0.7)     # seconds a move takes, its overshoot (share of the move), where the overshoot peaks


def servo(x, over=None):
    """a machine's ease 0..1 -> 0..1: it spins up at once, runs at full speed, brakes hard past the mark by `over`
    (at SERVO['peak']) and snaps back, dead still from 1 on. The organic ease is core.inout."""
    over = SERVO['over'] if over is None else over
    x = C.clamp(x)
    a = SERVO['peak']
    if x >= 1:
        return 1.0
    if x < a:
        u, ta, td = x / a, 0.12, 0.14                      # a short spin-up, full speed, a short hard brake
        vm = 1.0 / (1 - ta / 2 - td / 2)
        if u < ta:
            p = vm * u * u / (2 * ta)
        elif u < 1 - td:
            p = vm * (u - ta / 2)
        else:
            p = 1 - vm * (1 - u) ** 2 / (2 * td)
        return (1 + over) * p
    return 1 + over * (1 - C.smooth((x - a) / (1 - a)))


def servo_at(keys, t, dur=None, over=None, organic=False):
    """[(t0, value), ...] -> the value at t: each change starts at its t0 and takes `dur` s with servo() (quick, a
    hair past, a dead stop, then held until the next key); organic=True eases with core.inout over twice as long"""
    dur = SERVO['dur'] if dur is None else dur
    keys = sorted(keys)
    v = keys[0][1]
    for t0, b in keys[1:]:
        if t <= t0:
            break
        if organic:
            e = C.inout(C.lin(t, t0, t0 + 2 * dur))
        else:
            e = servo(C.lin(t, t0, t0 + dur), over)
        v = v + (b - v) * e
    return v


# gesture name: (seconds, {robot keyword: [(time after t0, value), ...]}); every value starts and ends at 0
GESTURES = {
    'nod':   (0.95, {'nod': [(0.0, 0.6), (0.26, -0.08), (0.48, 0.5), (0.74, 0.0)]}),
    'shake': (1.1, {'head_turn': [(0.0, -0.45), (0.28, 0.45), (0.56, -0.36), (0.84, 0.0)]}),
    'scan':  (2.3, {'head_turn': [(0.0, -0.55), (0.55, -0.18), (0.95, 0.18), (1.35, 0.55), (1.95, 0.0)]}),
    'look':  (1.7, {'head_turn': [(0.0, 0.6), (1.3, 0.0)]}),
    'shrug': (1.4, {'shrug': [(0.0, 1.0), (0.95, 0.0)], 'nod': [(0.05, -0.25), (0.95, 0.0)]}),
}


def gesture(name, t, t0, organic=False, side=1, amount=1.0, pose='idle'):
    """a head or shoulder move starting at t0, as keyword arguments for robot(): 'nod' (two quick nods), 'shake'
    (no), 'scan' (the head steps across and back, holding at each stop: pair it with expr='scan'), 'look' (to
    `side` and back) or 'shrug' (shoulders up, palms out, held, down). Servo moves by default; organic=True eases.
    pose: the pose the shrug starts from and returns to. Before t0 and after GESTURES[name][0] s all is at rest."""
    dur, tracks = GESTURES[name]
    out = {}
    for key, keys in tracks.items():
        sg = side if key == 'head_turn' else 1
        out[key] = amount * sg * servo_at([(-1e9, 0.0)] + [(t0 + a, v) for a, v in keys], t, organic=organic)
    if name == 'shrug':
        up, down = t0, t0 + tracks['shrug'][1][0]
        out['pose'] = pose_at([(-1e9, pose), (up, 'shrug'), (down, pose)], t, *((0.55,) if organic else (SERVO['dur'] * 1.5, servo)))
    return out



# ---------- groove: a robot dance that loops on a count of beats ----------
GROOVE = (                                               # one pose a beat: the arms hit it ON the beat (a servo's overshoot)
    dict(l=(90, 88), r=(25, -70), head=-7, look=0.0),    # left forearm up, right across the belly
    dict(l=(25, -70), r=(90, 88), head=7, look=0.0),
    dict(l=(92, 86), r=(92, 86), head=0, look=0.0),      # both up: goal posts
    dict(l=(70, -84), r=(70, -84), head=0, look=0.0),    # forearms folded in front
    dict(l=(12, 14), r=(148, 10), head=-6, look=0.35),   # point up, then down, on each side
    dict(l=(12, 14), r=(48, 4), head=6, look=0.35),
    dict(l=(148, 10), r=(12, 14), head=6, look=-0.35),
    dict(l=(48, 4), r=(12, 14), head=-6, look=-0.35),
)


def groove(t, beat, count=8, t0=0.0, moves=GROOVE, organic=False, kind=None):
    """a robot dancing in place, as keyword arguments for robot(): pose, crouch, head_turn, lean and loop. Every
    beat (`beat` seconds, the first at t0) the arms snap to the next of `moves` and land ON the beat, the body dips
    into the beat and comes up between, the head looks where the hand points. It loops after `count` beats: the
    frame at t0 + count * beat is the frame at t0 (pass t as it is; loop= makes the blink, sway and antenna fit).
    kind='drone' sways instead of dipping. organic=True eases the moves instead of snapping them."""
    n = len(moves)
    period = count * beat
    p = ((t - t0) % period) / beat                          # beats into the loop
    db = min(0.6, C.clamp(0.6 * beat, SERVO['dur'], 1.8 * SERVO['dur']) * (1.5 if organic else 1.0) / beat)    # a held moment after each move
    lead = (0.5 if organic else SERVO['peak']) * db          # a move starts early so that it lands on its beat
    j = math.floor(p + lead)
    k = (p + lead - j) / db
    e = C.inout(C.clamp(k)) if organic else servo(k)
    a, b = moves[(j - 1) % count % n], moves[j % count % n]
    pose = {key: (C.mix(a[key][0], b[key][0], e), C.mix(a[key][1], b[key][1], e)) for key in ('l', 'r')}
    pose.update(head=C.mix(a['head'], b['head'], e), drop=0.0, claw=0.7, live=('groove', 1.0))
    look_ = C.mix(a.get('look', 0.0), b.get('look', 0.0), e)
    i = math.floor(p)
    q = p - i
    dip = 1 - C.smooth(q / 0.6) if q < 0.6 else (C.smooth((q - 0.82) / 0.18) if q > 0.82 else 0.0)    # down ON the beat
    side = math.sin(math.pi * p / 2 + 0.0) if count % 4 == 0 else 0.0                                   # a slow sway over two beats
    out = dict(pose=pose, head_turn=look_, loop=period, lean=0.025 * side, crouch=5.0 * dip)
    if kind == 'drone':
        out.update(crouch=0.0, lean=0.06 * side)
    return out

def _cap(ctx, x0, y0, x1, y1, wd):
    """path: a capsule from one point to another"""
    a = math.atan2(y1 - y0, x1 - x0)
    ctx.new_sub_path()
    ctx.arc(x0, y0, wd / 2, a + math.pi / 2, a + math.pi * 1.5)
    ctx.arc(x1, y1, wd / 2, a - math.pi / 2, a + math.pi / 2)
    ctx.close_path()


def arm_points(sx, sy, side, sh, el, L1, L2):
    """shoulder, elbow, wrist of an arm from its two angles in degrees (forward kinematics: the joints cannot part)"""
    a = math.radians(sh)
    ex, ey = sx + side * L1 * math.sin(a), sy + L1 * math.cos(a)
    b = math.radians(sh + el)
    return (sx, sy), (ex, ey), (ex + side * L2 * math.sin(b), ey + L2 * math.cos(b))


def _reach_angles(target, sx, sy, f, L1, L2, tip, flip=0.0):
    """(shoulder, elbow) in degrees that put the claw's tip on `target` (body units): the arm's sideways reach is
    scaled by f (its side, or less when the body is turned), the elbow bends outwards (flip 1: the other way, an
    android's elbow seen from the side; in between the two are mixed)"""
    if flip:
        a0, e0 = _reach_angles1(target, sx, sy, f, L1, L2, tip, 1)
        a1, e1 = _reach_angles1(target, sx, sy, f, L1, L2, tip, -1)
        k = C.clamp(flip)
        return C.mix(a0, a1, k), C.mix(e0, e1, k)
    return _reach_angles1(target, sx, sy, f, L1, L2, tip, 1)


def _reach_angles1(target, sx, sy, f, L1, L2, tip, br=1):
    """_reach_angles() on one elbow branch (br 1 or -1)"""
    tx, ty = target
    ux, uy = (tx - sx) / f, ty - sy                        # in the arm's own unscaled plane
    d = max(math.hypot(ux, uy), 1e-6)
    dirx, diry = ux / d, uy / d                            # the forearm's direction, refined below
    a = b = 0.0
    for _ in range(12):
        wx, wy = ux - tip * dirx, uy - tip * diry
        dw = max(math.hypot(wx, wy), 1e-6)
        dd = min(max(dw, abs(L1 - L2) + 0.01), L1 + L2 - 0.01)
        base = math.atan2(wx, wy)
        a = base + br * math.acos(C.clamp((L1 * L1 + dd * dd - L2 * L2) / (2 * L1 * dd), -1, 1))
        ex, ey = L1 * math.sin(a), L1 * math.cos(a)
        wx, wy = wx / dw * dd, wy / dw * dd
        b = math.atan2(wx - ex, wy - ey)
        dirx, diry = math.sin(b), math.cos(b)
    return math.degrees(a), math.degrees(b - a)


REACH = dict(back=0.35)     # elbow='down': how far an elbow that can hang no lower swings back, out of the picture, instead of out to the side
ELBOWS = ('out', 'down')    # robot(elbow=): how an arm solved to a point bends; 'out' is the solver every older call uses


def _reach_down(target, sx, sy, f, L1, L2, tip, lim=None):
    """(shoulder, elbow, upper arm share, forearm share) that put the claw's tip on `target` (body units) with the
    elbow hanging as low as it can: the arm is solved in depth with the elbow turned round the shoulder-to-wrist line
    towards the floor (and REACH['back'] behind), then seen in the picture, so a part that points back is drawn
    shorter. Reaching out level the elbow hangs under the line; reaching straight down it falls on the line, like a
    knee seen from the front; it never rises like a wing. lim: the most the elbow may bend (degrees): a nearer
    target stops it short"""
    ux, uy = (target[0] - sx) / f, target[1] - sy             # in the arm's own unscaled plane
    d = max(math.hypot(ux, uy), 1e-6)
    dirx, diry = ux / d, uy / d                               # the forearm's way in the picture, refined below
    dmin = abs(L1 - L2) + 0.01
    if lim is not None:                                       # the nearest a wrist may come: the elbow bent by lim
        dmin = max(dmin, math.sqrt(max(0.0, L1 * L1 + L2 * L2 + 2 * L1 * L2 * math.cos(math.radians(lim)))) + 0.01)
    bk = REACH['back']
    ex = ey = fx = fy = 0.0
    lam, last = 0.5, (0.0, 0.0)
    for _ in range(40):                                       # damped: near straight down the plain iteration swings from side to side
        wx, wy = ux - tip * dirx, uy - tip * diry
        dw = max(math.hypot(wx, wy), 1e-6)
        dd = min(max(dw, dmin), L1 + L2 - 0.01)
        ax, ay = wx / dw, wy / dw                             # the shoulder-to-wrist line
        wx, wy = ax * dd, ay * dd
        c = (L1 * L1 - L2 * L2 + dd * dd) / (2 * dd)          # the elbow's circle round that line: its centre and radius
        hh = math.sqrt(max(0.0, L1 * L1 - c * c))
        gx, gy = -ay * ax, 1.0 - ay * ay                      # 'down' square to the line (its length is |ax|), and a little back
        n3 = max(math.sqrt(gx * gx + gy * gy + bk * bk), 1e-9)
        ex, ey = c * ax + hh * gx / n3, c * ay + hh * gy / n3
        fx, fy = wx - ex, wy - ey
        fl = math.hypot(fx, fy)
        if fl > 1e-6:
            ch = (fx / fl - dirx, fy / fl - diry)
            if ch[0] * last[0] + ch[1] * last[1] < 0:         # it swung back: take smaller steps
                lam *= 0.5
            last = ch
            nx_, ny_ = dirx + lam * ch[0], diry + lam * ch[1]
            nl = max(math.hypot(nx_, ny_), 1e-9)
            dirx, diry = nx_ / nl, ny_ / nl
    a = math.atan2(ex, ey)
    b = math.atan2(fx, fy)
    return math.degrees(a), math.degrees(_wrap(b - a)), math.hypot(ex, ey) / L1, math.hypot(fx, fy) / L2


def _aim_angles(target, sx, sy, f, L1, L2, hand):
    """(shoulder, elbow) in degrees for an arm that points at `target`: the forearm's line runs through it. The
    elbow keeps a slight bend (outwards, or forwards seen from the side) and bends more for a thing so near that
    the hand (`hand` long past the wrist) would reach it"""
    ux, uy = (target[0] - sx) / f, target[1] - sy             # in the arm's own unscaled plane
    r, phi = max(math.hypot(ux, uy), 1e-6), math.atan2(ux, uy)
    for e0 in range(8, 128, 8):                                # the forearm's line through the thing: sin(b - phi) = L1 sin(e0) / r
        b = phi + math.asin(C.clamp(L1 * math.sin(math.radians(e0)) / r, -1, 1))
        a = b - math.radians(e0)
        wx, wy = L1 * math.sin(a) + L2 * math.sin(b), L1 * math.cos(a) + L2 * math.cos(b)
        if (ux - wx) * math.sin(b) + (uy - wy) * math.cos(b) >= hand * 1.15:
            break
    return math.degrees(b) - e0, float(e0)


def _rpoly(ctx, pts, r):
    """path: a closed polygon with its corners rounded by r"""
    n = len(pts)
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1, d2 = math.hypot(ax - bx, ay - by), math.hypot(cx - bx, cy - by)
        q = min(r, d1 / 2, d2 / 2)
        p1 = (bx + (ax - bx) * q / d1, by + (ay - by) * q / d1)
        p2 = (bx + (cx - bx) * q / d2, by + (cy - by) * q / d2)
        (ctx.move_to if i == 0 else ctx.line_to)(*p1)
        ctx.curve_to(C.mix(p1[0], bx, 0.6), C.mix(p1[1], by, 0.6), C.mix(p2[0], bx, 0.6), C.mix(p2[1], by, 0.6), *p2)
    ctx.close_path()


def _fingers(wd, hv, lat=1.0):
    """the three fingers of a hand in the wrist's frame: [(curl, knuckle, middle joint, tip), ...] index first"""
    tl = 1.0 if lat >= 0 else -1.0
    l1, l2 = wd * 0.5, wd * 0.42
    out = []
    for j, i in enumerate((tl, 0.0, -tl)):                    # index (on the thumb's side), middle, ring
        cj = C.clamp(hv[j], 0.0, 1.0)
        kx, ky = wd * 1.16, i * wd * 0.42
        d = i * (0.04 + 0.42 * hv[3])
        dx, dy = math.cos(d), math.sin(d)
        t1, t2 = cj * 1.5, cj * 1.65                            # each joint folds towards the palm: seen from above it shortens
        p1 = (kx + dx * l1 * math.cos(t1), ky + dy * l1 * math.cos(t1))
        p2 = (p1[0] + dx * l2 * math.cos(t1 + t2), p1[1] + dy * l2 * math.cos(t1 + t2))
        out.append((cj, (kx, ky), p1, p2))
    return out


GRIP_AT = 1.22      # where a held bar runs across a hand, in hand widths from the wrist


def _hand(ctx, wd, hv, limb, joint, lat=1.0, grip=None, later=None):
    """a robot hand in the wrist's own frame (x runs on along the hand): a dark palm, a thumb on the `lat` side
    (-1..1: which edge of the palm it is on; 0 in front of the palm) and three two-part fingers curled by hv (a
    HANDS vector). grip(gx, gy, angle) is called between the palm and the fingers, so the fingers close OVER a held
    thing. later (a list): the fingers and thumb are not drawn now but added to it as a function, so a thing held in
    both hands can be drawn between both palms and both sets of fingers. Returns (the grip point, the index finger's
    tip), both in this frame."""
    th = hv[4]
    tl = 1.0 if lat >= 0 else -1.0
    fw = wd * 0.42
    look.block(ctx, lambda: C.rrect(ctx, wd * 0.25, -wd * 0.66, wd * 1.0, wd * 1.32, wd * 0.34), joint, shadow=False)
    gp = (wd * GRIP_AT, 0.0)                                    # where a held bar runs, under the curled fingers
    if grip:
        grip(gp[0], gp[1], math.pi / 2)
    fings = _fingers(wd, hv, lat)
    ta = lat * C.mix(-0.75, 0.95, th)                           # the thumb: across the palm when tucked, out to the side when not
    if th > 0.9 and hv[0] > 0.9:                                # a thumb up: square to the fist
        ta = tl * 1.5
    tb = (wd * 0.6, lat * wd * 0.58)
    tL = wd * 0.62 * (0.8 + 0.2 * abs(lat))

    def draw():
        for j, (cj, (kx, ky), p1, p2) in enumerate(fings):
            look.block(ctx, lambda: _cap(ctx, kx, ky, p1[0] + 1e-3, p1[1], fw), limb, shadow=False)
            look.block(ctx, lambda: _cap(ctx, p1[0], p1[1], p2[0] + 1e-3, p2[1], fw * 0.92), C.shade(limb, -0.1) if cj > 0.5 else limb, shadow=False)
        look.block(ctx, lambda: _cap(ctx, tb[0], tb[1], tb[0] + tL * math.cos(ta) + 1e-3, tb[1] + tL * math.sin(ta), wd * 0.44), limb, shadow=False)
    if later is None:
        draw()
    else:
        m_ = ctx.get_matrix()

        def deferred():
            ctx.save(); ctx.set_matrix(m_)
            draw()
            ctx.restore()
        later.append(deferred)
    return gp, fings[0][3]


def _drops(ctx, x, y, t, seed, k, n=5, col='secondary', fall=60.0, r=3.0):
    """water falling from x, y in the caller's frame: drops that leave in turn, speed up and fade"""
    for i in range(n):
        u = (t * 1.6 + i / n + seed * 0.29) % 1.0
        px, py = x + (i % 3 - 1) * r * 0.9 * u, y + fall * u * u
        C.group(ctx, lambda: look.block(ctx, lambda: (ctx.move_to(px, py - r * 2.2), ctx.curve_to(px + r, py - r * 0.6, px + r, py + r, px, py + r),
                                                       ctx.curve_to(px - r, py + r, px - r, py - r * 0.6, px, py - r * 2.2), ctx.close_path()), col, shadow=False), k * (1 - u * 0.7))


def gear(ctx, name, x, y, ang, size, t=0.0, k=0.0, seed=0, lead=None, floor=None, floor_dev=None, info=None, plumb=True):
    """a hand tool from GEAR held at its grip x, y: ang is the grip's line (the bar across a palm), the hand points
    along ang - 90 degrees, size is the hand's width. At work (k 0..1) the wrench works to and fro, the scanner throws
    a sweeping beam, the tablet's screen lights, the broom raises dust and the can tips and pours. Drawn in the robot's
    own manner (capsules, rounded plates, a rivet, the accent colour). The can hangs plumb under the fist with its
    spout towards `lead` (1 the right of the screen, -1 the left; None: the way the hand points) and its water falls
    to `floor` (a y in the caller's frame, or floor_dev on the screen); with a floor the broom slides in the hand until
    its bristles touch it. info (a dict) gets the measures check_gear reads. Returns its working point."""
    if name not in GEAR:
        raise ValueError('gear: one of %s' % (GEAR,))
    S_ = look.S()
    z = size
    metal, dark, acc = C.shade(S_.col('muted'), 0.25), C.shade(S_.col('muted'), -0.35), S_.col('accent')
    kk = C.smooth(C.clamp(k))
    fy_dev = floor_dev if floor_dev is not None else (ctx.user_to_device(x, floor)[1] if floor is not None else None)
    zd = math.hypot(*ctx.user_to_device_distance(z, 0.0))           # a hand width on the screen
    with C.at(ctx, x, y, rot=ang):                          # x runs along the grip, -y the way the hand points
        dx_, dy_ = ctx.user_to_device_distance(1.0, 0.0)
        hx_, hy_ = ctx.user_to_device_distance(0.0, -1.0)
        if name in ('broom', 'can'):                        # these hang: +x goes down the screen
            up = 1.0 if dy_ > 0 else -1.0
        else:                                               # these stand: +x goes up the screen
            up = -1.0 if dy_ > 0 else 1.0
        ctx.scale(up, 1.0)
        if name == 'wrench':                                # a box end and an open jaw; at work it rocks on the jaw
            ctx.rotate(0.3 * kk * math.sin(C.TAU * 1.4 * t + seed))
            look.block(ctx, lambda: _cap(ctx, -1.7 * z, 0, 1.6 * z, 0, 0.62 * z), metal, shadow=False)
            look.block(ctx, lambda: _cap(ctx, -0.55 * z, 0, 0.55 * z, 0, 0.7 * z), acc, shadow=False)
            look.block(ctx, lambda: ctx.arc(-1.9 * z, 0, 0.6 * z, 0, C.TAU), metal, shadow=False)
            C.circle(ctx, -1.9 * z, 0, 0.26 * z, dark)
            look.block(ctx, lambda: _rpoly(ctx, [(1.4 * z, -0.5 * z), (2.5 * z, -0.75 * z), (2.6 * z, -0.28 * z), (2.05 * z, -0.2 * z),
                                                 (2.05 * z, 0.2 * z), (2.6 * z, 0.28 * z), (2.5 * z, 0.75 * z), (1.4 * z, 0.5 * z)], 0.12 * z), metal, shadow=False)
            wp = (2.3 * z, 0.0)
        elif name == 'scanner':                             # a pistol grip under a barrel; the beam sweeps what it points at
            if kk > 0:
                sw = 0.5 + 0.5 * math.sin(C.TAU * 1.1 * t + seed)
                C.group(ctx, lambda: look.block(ctx, lambda: (ctx.move_to(0.95 * z, -2.5 * z), ctx.line_to(-0.9 * z, -8.5 * z), ctx.line_to(2.8 * z, -8.5 * z), ctx.close_path()),
                                                 acc, shadow=False, lw=0), 0.28 * kk)
                yy = -2.5 * z - 6.0 * z * sw
                hw_ = 0.45 * z + (1.85 * z - 0.45 * z) * sw
                look.ink(ctx, lambda: (ctx.move_to(0.95 * z - hw_, yy), ctx.line_to(0.95 * z + hw_, yy)), lw=max(1.5, 0.22 * z), col=C.mixc(acc, S_.col('paper'), 0.4))
            look.block(ctx, lambda: _cap(ctx, -1.0 * z, 0, 0.6 * z, 0, 0.66 * z), dark, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, 0.35 * z, -2.5 * z, 1.2 * z, 3.0 * z, 0.4 * z), metal, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, 0.5 * z, -2.65 * z, 0.9 * z, 0.4 * z, 0.15 * z), acc, shadow=False)
            C.circle(ctx, 0.95 * z, -0.1 * z, 0.16 * z, dark)
            wp = (0.95 * z, -2.6 * z)
        elif name == 'tablet':                              # a plate gripped by its edge; at work its screen lights
            look.block(ctx, lambda: C.rrect(ctx, -2.3 * z, -3.8 * z, 4.6 * z, 4.1 * z, 0.45 * z), dark, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, -2.0 * z, -3.5 * z, 4.0 * z, 3.3 * z, 0.25 * z), C.mixc(S_.col('ink'), acc, 0.15 * kk), shadow=False)
            for i in range(3):
                ln = (0.5 + 0.35 * ((i * 7 + seed) % 3)) * min(1.0, kk * 3 - i * 0.6) if kk > 0 else 0.0
                if ln > 0:
                    look.ink(ctx, lambda: (ctx.move_to(-1.6 * z, -3.0 * z + i * 0.7 * z), ctx.line_to(-1.6 * z + 2.6 * z * ln, -3.0 * z + i * 0.7 * z)),
                             lw=max(1.5, 0.22 * z), col=(acc, S_.col('secondary'), S_.col('paper'))[i])
            if kk > 0:
                C.group(ctx, lambda: C.circle(ctx, 1.2 * z, -2.5 * z, 0.4 * z, acc), kk * (0.6 + 0.4 * math.sin(C.TAU * 1.5 * t + seed)))
            wp = (0.0, -1.9 * z)
        elif name == 'broom':                               # a long handle and a head of bristles; at work it sweeps and raises dust
            ctx.rotate(0.12 * kk * math.sin(C.TAU * 1.2 * t + seed))
            if fy_dev is not None:                          # the hand holds the handle higher or lower so the bristles touch the floor
                y0_, y1_ = ctx.user_to_device(10.6 * z, 0.0)[1], ctx.user_to_device(11.6 * z, 0.0)[1]
                if abs(y1_ - y0_) > 1e-6:
                    ctx.translate(C.clamp((fy_dev - y0_) / (y1_ - y0_) * z, -7.5 * z, 1.5 * z), 0.0)
            look.block(ctx, lambda: _cap(ctx, -1.6 * z, 0, 8.0 * z, 0, 0.42 * z), metal, shadow=False)
            look.block(ctx, lambda: _cap(ctx, -1.7 * z, 0, -1.2 * z, 0, 0.55 * z), acc, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, 7.7 * z, -0.9 * z, 0.8 * z, 1.8 * z, 0.25 * z), dark, shadow=False)
            look.block(ctx, lambda: _rpoly(ctx, [(8.4 * z, -1.1 * z), (10.6 * z, -1.9 * z), (10.6 * z, 1.9 * z), (8.4 * z, 1.1 * z)], 0.25 * z), acc, shadow=False)
            for j in range(-2, 3):
                look.ink(ctx, lambda: (ctx.move_to(9.0 * z, j * 0.4 * z), ctx.line_to(10.5 * z, j * 0.7 * z)), lw=max(1.0, 0.12 * z), col=C.shade(acc, -0.25))
            wp = (10.6 * z, 0.0)
        else:                                               # 'can': a watering can under the fist on its top handle; at work it tips and pours
            ctx.scale(up, 1.0)                              # undo the flip, then hang it plumb: its -y straight down the screen
            if lead is None:
                lead = 1.0 if hx_ >= -1e-9 else -1.0         # the spout leads the way the hand points across the screen
            (ax_, ay_), (bx_, by_) = ctx.user_to_device_distance(1.0, 0.0), ctx.user_to_device_distance(0.0, 1.0)
            det = 1.0 if ax_ * by_ - ay_ * bx_ >= 0 else -1.0
            if plumb:
                ctx.rotate(det * _wrap(math.pi / 2 - math.atan2(-by_, -bx_)))
            if info is not None:
                vx_, vy_ = ctx.user_to_device_distance(0.0, -1.0)
                info['plumb'] = abs(math.degrees(_wrap(math.atan2(vy_, vx_) - math.pi / 2)))
            sx_ = 1.0 if ctx.user_to_device_distance(1.0, 0.0)[0] * lead >= 0 else -1.0
            ctx.scale(sx_, 1.0)

            def spout_y(r_):
                m_ = ctx.get_matrix()
                ctx.rotate(r_)
                yy = ctx.user_to_device(3.9 * z, -3.6 * z)[1]
                ctx.set_matrix(m_)
                return yy
            ctx.rotate(0.6 * kk if spout_y(0.6) > spout_y(-0.6) else -0.6 * kk)     # it tips the spout down
            look.block(ctx, lambda: _rpoly(ctx, [(1.7 * z, -2.4 * z), (2.1 * z, -2.9 * z), (4.1 * z, -3.9 * z), (3.8 * z, -3.3 * z)], 0.12 * z), metal, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, 3.7 * z, -4.2 * z, 0.8 * z, 0.8 * z, 0.3 * z), acc, shadow=False)
            for sgn in (-1, 1):
                look.block(ctx, lambda: _cap(ctx, sgn * 1.1 * z, 0.0, sgn * 1.1 * z, -1.6 * z, 0.42 * z), dark, shadow=False)
            look.block(ctx, lambda: _cap(ctx, -1.2 * z, 0, 1.2 * z, 0, 0.5 * z), dark, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, -2.0 * z, -5.6 * z, 4.0 * z, 4.2 * z, 0.7 * z), metal, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, -2.0 * z, -4.0 * z, 4.0 * z, 0.5 * z, 0.2 * z), acc, shadow=False)
            wp = (4.1 * z, -3.8 * z)
        dev = ctx.user_to_device(*wp)
        if info is not None:
            hd_ = ctx.user_to_device_distance(0.0, -1.0)
            gd_ = ctx.user_to_device(0.0, 0.0)
            info.update(tip=dev, floor=fy_dev, ahead=((dev[0] - gd_[0]) * hd_[0] + (dev[1] - gd_[1]) * hd_[1]) / max(math.hypot(*hd_), 1e-9) / zd)
    wp = ctx.device_to_user(*dev)
    if kk > 0.05 and name in ('can', 'broom'):              # water falls and dust rises straight up and down the screen
        ctx.save(); ctx.identity_matrix()
        if name == 'can':
            fall = max(0.0, fy_dev - dev[1] - 0.32 * zd) if fy_dev is not None else 6.0 * zd
            if info is not None:
                info['drop_bottom'] = dev[1] + fall + 0.32 * zd
            _drops(ctx, dev[0], dev[1], t, seed, kk, fall=fall, r=0.32 * zd)
        else:
            smoke(ctx, dev[0], dev[1], 2.2 * zd, t, seed, kk * 0.8, 'muted', 3)
        ctx.restore()
    return wp


def holding(name, t=0.0, k=0.0, seed=0, lead=None, floor=None):
    """a held= callback for robot() that puts a tool from GEAR in a jointed hand (k: how hard it is at work)"""
    return lambda c, x, y, ang, sz: gear(c, name, x, y, ang, sz, t, k, seed, lead, floor)


HOLD2 = ('box', 'tablet', 'broom')      # hold2(): things held in both hands
HOLD = dict(defer=True)                 # both=: the fingers are drawn after the held thing (off only for the self-test)
GRIPF = dict(come_round=True)           # grip=: turned, an arm that would be drawn too foreshortened to reach its bar comes round (off only for the self-test)
HELDF = dict(fore=True, least=0.15)     # held=: from behind, a thing in a posed hand turned away from us is foreshortened with its forearm, never swung upright (off only for the self-test)
HOLD2_SIZE = dict(box=(0.3, 0.22), tablet=(0.34, 0.24), broom=(0.86, 0.02))     # width, height (broom: length, handle) in robot heights
HOLD2_TILT = 0.9                        # box, tablet: the hands point in and down by this much (radians), cupping the lower corners
HOLD2_DEPTH = dict(box=0.14, tablet=0.025, broom=0.12)   # how deep the box and the tablet are, how far before the body the broom is held (robot heights)


def _faces2(gl, gr, w, depth, th, f):
    """where the faces of a thing held by its front side edges lie, along the line between the grips from their middle:
    (the face to us: front or, turned past side on, back; its near side or None; the tilt of the grip line, radians).
    w: the face's width as seen, depth: how deep it is, th: radians it is turned (0 its front to us, pi its back) towards f"""
    (lx, ly), (rx, ry) = sorted((gl, gr))
    aw = abs(w)
    tilt = math.atan2(ry - ly, max(rx - lx, 0.5 * aw))                  # side on the grips close up: the line stays level
    sd = depth * math.sin(th)                                            # the near side, seen
    near = gl if f > 0 else gr                                           # the side that turns towards us
    nx = -aw / 2 if near[0] <= (gr if f > 0 else gl)[0] else aw / 2
    face = (-aw / 2 - (f * sd if math.cos(th) < 0 else 0.0), aw / 2 - (f * sd if math.cos(th) < 0 else 0.0))
    side = None
    if sd > 0.5:
        s0, s1 = sorted((nx, nx - f * sd))
        ov = 0.07 * aw                                                   # the side runs on under the face, so no seam shows between them
        if abs(s1 - face[0]) <= abs(s0 - face[1]):
            s1 += ov
        else:
            s0 -= ov
        side = (s0, s1)
    return face, side, tilt


def _box2(ctx, gl, gr, w, h, col='accent', depth=0.0, th=0.0, f=1, part='front'):
    """a box held by its two side edges: its middle between the two grip points, tilted as they are, w x h; turned th
    radians towards f (hold2(turn=)) it shows its near side, `depth` deep (part 'under', drawn before the near hand
    that holds it) beside its face (part 'front'; past side on its back)"""
    cx, cy = (gl[0] + gr[0]) / 2, (gl[1] + gr[1]) / 2
    if not depth or not th:
        if part != 'front':
            return
        with C.at(ctx, cx, cy, rot=math.atan2(gr[1] - gl[1], gr[0] - gl[0])), C.at(ctx, 0, -h * 0.22):    # the grips near its lower corners
            look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, w * 0.07), col)
            look.block(ctx, lambda: C.rrect(ctx, -w * 0.08, -h / 2, w * 0.16, h, 1), C.shade(look.S().col(col), -0.25), shadow=False)
            look.ink(ctx, lambda: (ctx.move_to(-w / 2, -h * 0.22), ctx.line_to(w / 2, -h * 0.22)), lw=max(1.5, w * 0.03))
        return
    (f0, f1), side, tilt = _faces2(gl, gr, w, depth, th, f)
    aw = abs(w)
    r = aw * 0.07
    with C.at(ctx, cx, cy, rot=tilt), C.at(ctx, 0, -h * 0.22):
        if part == 'under':
            if side:
                s0, s1 = side
                sc = C.shade(look.S().col(col), -0.2)
                look.block(ctx, lambda: C.rrect(ctx, s0, -h / 2, s1 - s0, h, min(r, (s1 - s0) / 2)), sc)
                look.ink(ctx, lambda: (ctx.move_to(s0, -h * 0.22), ctx.line_to(s1, -h * 0.22)), lw=max(1.5, aw * 0.03))
            return
        fw, fc = f1 - f0, (f0 + f1) / 2
        if fw > 0.5:
            look.block(ctx, lambda: C.rrect(ctx, f0, -h / 2, fw, h, min(r, fw / 2)), col)
            look.block(ctx, lambda: C.rrect(ctx, fc - fw * 0.08, -h / 2, fw * 0.16, h, 1), C.shade(look.S().col(col), -0.25), shadow=False)
            look.ink(ctx, lambda: (ctx.move_to(f0, -h * 0.22), ctx.line_to(f1, -h * 0.22)), lw=max(1.5, aw * 0.03))


def _tablet2(ctx, gl, gr, w, h, t=0.0, k=0.0, seed=0, depth=0.0, th=0.0, f=1, part='front'):
    """a tablet held up by its two side edges, its screen to us; at work (k) the screen lights and a chart grows.
    Turned th radians towards f (hold2(turn=)): its edge, `depth` deep, shows on the near side (part 'under'), the
    screen narrows, and past side on its plain back comes round"""
    S_ = look.S()
    acc = S_.col('accent')
    cx, cy = (gl[0] + gr[0]) / 2, (gl[1] + gr[1]) / 2
    kk = C.smooth(C.clamp(k))
    if depth and th:
        (f0, f1), side, tilt = _faces2(gl, gr, w, depth, th, f)
        shell = C.shade(S_.col('muted'), -0.35)
        with C.at(ctx, cx, cy, rot=tilt), C.at(ctx, 0, -h * 0.22):
            if part == 'under':
                if side:
                    look.block(ctx, lambda: C.rrect(ctx, side[0], -h / 2, side[1] - side[0], h, min(h * 0.12, (side[1] - side[0]) / 2)), C.shade(shell, -0.25))
                return
            fw = f1 - f0
            if fw <= 0.5:
                return
            if math.cos(th) < 0:                                # its back: a plain shell with a lens in a corner
                look.block(ctx, lambda: C.rrect(ctx, f0, -h / 2, fw, h, min(h * 0.12, fw / 2)), shell)
                look.block(ctx, lambda: C.rrect(ctx, f0 + fw * 0.12, -h * 0.36, fw * 0.76, h * 0.72, min(h * 0.08, fw * 0.3)), C.shade(shell, 0.08), shadow=False)
                C.circle(ctx, (f0 + fw * 0.82) if f < 0 else (f1 - fw * 0.82), -h * 0.36, max(1.0, h * 0.035), C.shade(shell, -0.4))
                return
            ctx.translate((f0 + f1) / 2, 0)
            ctx.scale(fw / max(abs(w), 1e-6), 1.0)                  # the screen narrows as it turns
            _tablet_face(ctx, abs(w), h, t, kk, seed, acc, S_)
        return
    if part != 'front':
        return
    with C.at(ctx, cx, cy, rot=math.atan2(gr[1] - gl[1], gr[0] - gl[0])), C.at(ctx, 0, -h * 0.22):
        _tablet_face(ctx, w, h, t, kk, seed, acc, S_)


def _tablet_face(ctx, w, h, t, kk, seed, acc, S_):
    """the tablet's front, w x h about the origin: bezel, screen, the chart that grows as it lights (kk)"""
    look.block(ctx, lambda: C.rrect(ctx, -w / 2, -h / 2, w, h, h * 0.12), C.shade(S_.col('muted'), -0.35))
    sw, sh_ = w * 0.84, h * 0.78
    look.block(ctx, lambda: C.rrect(ctx, -sw / 2, -sh_ / 2, sw, sh_, h * 0.06), C.mixc(S_.col('ink'), acc, 0.12 * kk), shadow=False)
    for i in range(4):                                  # bars that grow one after another as it lights
        g = C.smooth(C.clamp(kk * 4 - i)) * (0.35 + 0.15 * ((i * 5 + seed) % 4))
        if g > 0.01:
            bh = sh_ * 0.8 * g
            look.block(ctx, lambda: C.rrect(ctx, -sw * 0.27 + i * sw * 0.15, sh_ * 0.4 - bh, sw * 0.1, bh, 2), (acc, S_.col('secondary'), S_.col('paper'), acc)[i], shadow=False)
    if kk > 0:
        C.group(ctx, lambda: C.circle(ctx, sw * 0.25, -sh_ * 0.3, h * 0.05, acc), kk * (0.6 + 0.4 * math.sin(C.TAU * 1.5 * t + seed)))


def _broom2(ctx, gl, gr, length, floor, t=0.0, k=0.0, seed=0, hand=10.0, fan=1.0):
    """a long broom held in both hands: its handle runs through both grip points, its head rests on the floor y and
    its top stands past the upper hand; at work (k) it raises dust where the head is. fan: how wide its head's fan is
    seen (1 face on, less turned to the side). Returns the y of the head's lowest corner"""
    S_ = look.S()
    metal, dark, acc = C.shade(S_.col('muted'), 0.25), C.shade(S_.col('muted'), -0.35), S_.col('accent')
    lo, hi = (gl, gr) if gl[1] > gr[1] else (gr, gl)
    dx, dy = lo[0] - hi[0], lo[1] - hi[1]
    n = max(math.hypot(dx, dy), 1e-6)
    dx, dy = dx / n, dy / n                                 # down the handle, to the head
    z = hand
    hh = 2.2 * z                                            # the head's height along the handle
    sk = (floor - hh * dy - 2.6 * z * fan * abs(dx) - lo[1]) / max(dy, 0.2)    # from the lower hand down to the head: its lower corner on the floor
    hx, hy = lo[0] + dx * sk, lo[1] + dy * sk
    top = (hi[0] - dx * 0.11 * length, hi[1] - dy * 0.11 * length)
    look.block(ctx, lambda: _cap(ctx, top[0], top[1], hx + 1e-3, hy, 0.42 * z), metal, shadow=False)
    look.block(ctx, lambda: _cap(ctx, top[0], top[1], top[0] + dx * 0.5 * z + 1e-3, top[1] + dy * 0.5 * z, 0.55 * z), acc, shadow=False)
    with C.at(ctx, hx, hy, rot=math.atan2(dy, dx)):        # x runs on down the handle
        look.block(ctx, lambda: C.rrect(ctx, -0.6 * z, -0.45 * z, 0.8 * z, 0.9 * z, 0.25 * z), dark, shadow=False)
        look.block(ctx, lambda: _rpoly(ctx, [(0.0, -1.1 * z * fan), (hh, -2.6 * z * fan), (hh, 2.6 * z * fan), (0.0, 1.1 * z * fan)], 0.25 * z * min(1.0, fan * 2)), acc, shadow=False)
        for j in range(-3, 4):
            look.ink(ctx, lambda: (ctx.move_to(0.5 * z, j * 0.3 * z * fan), ctx.line_to(hh * 0.97, j * 0.72 * z * fan)), lw=max(1.0, 0.12 * z), col=C.shade(acc, -0.25))
    if k > 0.05:
        smoke(ctx, hx + dx * hh, floor - 0.2 * z, 2.6 * z, t, seed, C.smooth(C.clamp(k)) * 0.8, 'muted', 3)
    return hy + hh * dy + 2.6 * z * fan * abs(dx)           # the lowest point of the head: on the floor


def hold2(name, x, y, s, kind='android', at=None, t=0.0, k=0.0, seed=0, col='accent', side=1, turn=0.0, facing=1):
    """a thing held in both hands, as keyword arguments for robot(): grip=, both=, hand= and elbow='down'. The robot
    stands on x, y, s tall: robot(ctx, x, y, s, kind, **hold2('box', x, y, s)). 'box' and 'tablet' are held near
    their lower corners, the hands cupping in and down, the fingers over the front (at: the grip line's middle; default
    before the belly, low enough that the elbows hang; a wide body holds it wider). 'broom' leans across the body with
    the hand on its `side` lower (at: where its head rests on the floor, default beside that foot; a wide body with
    short arms holds it flatter) and at work (k 0..1) sweeps to and fro, more outward than in, the hands riding the
    handle. tablet: k lights its screen. turn, facing: the robot's own, 0..2: turned, the box shows its near side
    (HOLD2_DEPTH deep) and the near hand holds it from outside, the tablet narrows to its edge, the broom comes round
    in front of the body; from behind (past 1) it is in front of the robot, behind its body, the hands on its far
    side (robot() draws it so) and a tablet shows its back. Standing kinds only: a drone bobs away from its grips"""
    if name not in HOLD2:
        raise ValueError('hold2: one of %s' % (HOLD2,))
    K, u = KINDS[kind], s / 200.0
    turn = C.clamp(turn, 0.0, 2.0)
    th = turn * math.pi / 2
    tc, ts = math.cos(th), math.sin(th) * facing
    sho = {key: (x + sg * K['sho'][0] * u * tc, y + K['sho'][1] * u) for key, sg in (('l', -1), ('r', 1))}
    w, h = (v * s for v in HOLD2_SIZE[name])
    out = dict(hand={'l': 'grip', 'r': 'grip'} if K.get('hand') == 'hand' else None, elbow='down')
    reach = K['arm'][0] + K['arm'][1] + 0.62 * K['limb']      # the arm's reach, in body units
    rk = C.smooth(C.clamp((turn - 0.5) / 0.5))                  # past three-quarter: from the front's layout to the turned one
    if name in ('box', 'tablet'):
        hw = max(w / 2 / u, K['sho'][0] - 0.45 * reach)         # a wide body holds it wider, so the claws come to its edges
        dy = min(55.0, math.sqrt(max((0.85 * reach) ** 2 - (K['sho'][0] - hw) ** 2, (0.3 * reach) ** 2)))
        w = 2 * hw * u
        cx, cy = at if at is not None else (x + ts * 0.15 * s, y + (K['sho'][1] + dy) * u)    # in front of the belly: the elbows hang
        wd = w * tc + 0.12 * w * abs(ts)                        # turned, its face is seen narrower (from behind, mirrored)
        tl = HOLD2_TILT                                         # the hands cup its lower corners, pointing in and down
        al, ar = math.pi / 2 + tl, 1.5 * math.pi - tl
        if rk > 0:                                              # turned on round, each hand's way in and down as it is seen
            al = C.mix(al, math.atan2(math.sin(tl), math.cos(tl) * tc) + math.pi / 2, rk)
            ar = C.mix(ar, math.atan2(math.sin(tl), -math.cos(tl) * tc) + math.pi / 2, rk)
        out['grip'] = {'l': (cx - wd / 2, cy, al), 'r': (cx + wd / 2, cy, ar)}
        D = HOLD2_DEPTH[name] * s
        if name == 'box':
            fn = lambda c, gl, gr, part: _box2(c, gl, gr, wd, h, col, D, th, facing, part)
        else:
            fn = lambda c, gl, gr, part: _tablet2(c, gl, gr, wd, h, t, k, seed, D, th, facing, part)
        out['both'] = lambda c, gl, gr, sz: fn(c, gl, gr, 'front')
        out['both'].under = lambda c, gl, gr, sz: fn(c, gl, gr, 'under')     # its near side: robot() draws it before the near hand
        return out
    sw = side * 0.1 * s * C.smooth(C.clamp(k)) * (math.sin(C.TAU * 0.9 * t + seed) + 0.25)    # the sweep, more outward than in: the head moves most, the top little
    lo_key, hi_key = ('r', 'l') if side > 0 else ('l', 'r')
    arm_ = (K['arm'][0] + K['arm'][1]) * u

    def layout(tc_):
        """the broom's head and top and the hands' places on its handle, for shoulders seen tc_ wide"""
        sho_ = {key: (x + sg * K['sho'][0] * u * tc_, y + K['sho'][1] * u) for key, sg in (('l', -1), ('r', 1))}
        hx0, fl = at if at is not None else (x + side * (K['sho'][0] * u * tc_ + 0.07 * s), y)
        lean = max(0.03 * s, (K['sho'][0] - 0.6 * reach) * u * tc_)                    # past the other shoulder, within its reach

        def ends(sw_, hx_=None, ln_=None):
            """the broom's head and top for a sweep sw_"""
            return ((hx0 if hx_ is None else hx_) + sw_, fl - 0.06 * s), (x - side * (lean if ln_ is None else ln_) + 0.25 * sw_, y + K['sho'][1] * u - 0.015 * s)

        def on_handle(head_, top_, c, r, upper):
            """where the handle passes r from c (the upper or lower crossing), as a share of the way from head to top"""
            L0 = math.dist(head_, top_)
            dx0, dy0 = (top_[0] - head_[0]) / L0, (top_[1] - head_[1]) / L0
            ox, oy = head_[0] - c[0], head_[1] - c[1]
            b_ = ox * dx0 + oy * dy0
            disc = b_ * b_ - (ox * ox + oy * oy - r * r)
            q = -b_ if disc < 0 else (-b_ + math.sqrt(disc) if upper else -b_ - math.sqrt(disc))
            return C.clamp(q / L0, 0.3, 0.95)

        def places(hx_, ln_):
            """the hands' places on the handle, found standing still: they ride it as it sweeps"""
            h0, t0_ = ends(0.0, hx_, ln_)
            f_lo_ = on_handle(h0, t0_, sho_[lo_key], 0.72 * arm_, False)      # each hand where its arm comes to the handle easily
            return f_lo_, min(0.97, max(on_handle(h0, t0_, sho_[hi_key], 0.55 * arm_, True), f_lo_ + 0.12 * s / math.dist(h0, t0_)))

        def stretch(hx_, ln_):
            """the most any arm must stretch, as a share of its reach, at either end of the sweep"""
            fs = places(hx_, ln_)
            worst_ = 0.0
            for sw_ in (-0.075 * s * side, 0.0, 0.125 * s * side):
                h_, t_ = ends(sw_, hx_, ln_)
                for key_, f_ in zip((lo_key, hi_key), fs):
                    worst_ = max(worst_, math.dist(sho_[key_], (C.mix(h_[0], t_[0], f_), C.mix(h_[1], t_[1], f_))) / (reach * u))
            return worst_
        if at is None:                                          # a wide body with short arms holds it flatter: the head further out, the top nearer
            tries = [(stretch(hx0 + side * i * 0.04 * s, ln_), i, j) for i in range(16) for j, ln_ in enumerate((lean, (lean + 0.03 * s) / 2, 0.03 * s))]
            ok_ = [tr for tr in tries if tr[0] <= 0.9]
            _, i, j = ok_[0] if ok_ else min(tries)
            hx0, lean = hx0 + side * i * 0.04 * s, (lean, (lean + 0.03 * s) / 2, 0.03 * s)[j]
        head_, top_ = ends(sw)
        return head_, top_, places(hx0, lean), fl

    fan = 1.0
    if rk <= 0:
        head, top, (f_lo, f_hi), fl = layout(tc)
    else:                                                       # turned on round: the front's broom, a plane before the body, seen turned
        h1, t1, (g_lo, g_hi), fl = layout(1.0)
        zb = HOLD2_DEPTH['broom'] * s
        P = lambda p: (x + (p[0] - x) * tc + facing * zb * math.sin(th), p[1])
        h1, t1 = P(h1), P(t1)
        if rk < 1:
            h0, t0, (q_lo, q_hi), _ = layout(tc)
            h1, t1 = (C.mix(h0[0], h1[0], rk), C.mix(h0[1], h1[1], rk)), (C.mix(t0[0], t1[0], rk), C.mix(t0[1], t1[1], rk))
            g_lo, g_hi = C.mix(q_lo, g_lo, rk), C.mix(q_hi, g_hi, rk)
        head, top = h1, t1
        L1_ = math.dist(head, top)                              # the hands slide along the handle to where the arms, as seen, reach it easily
        dx1, dy1 = (top[0] - head[0]) / L1_, (top[1] - head[1]) / L1_

        def at_(c, r, upper):
            ox, oy = head[0] - c[0], head[1] - c[1]
            b_ = ox * dx1 + oy * dy1
            disc = max(0.0, b_ * b_ - (ox * ox + oy * oy - r * r))
            rt = disc / math.sqrt(disc + (0.08 * s) ** 2)       # as the arm's circle comes off the handle its two crossings meet smoothly, not head-on
            return (-b_ + rt if upper else -b_ - rt) / L1_
        q_lo = C.clamp(at_(sho[lo_key], 0.72 * arm_, False), 0.3, 0.95)
        q_up = at_(sho[hi_key], 0.55 * arm_, True)              # the handle passes its shoulder: that hand slides down to take it lower, not at the shoulder
        q_up = C.mix(C.clamp(q_up, 0.3, 0.95), C.clamp(at_(sho[hi_key], 0.55 * arm_, False), 0.3, 0.95), C.smooth(C.clamp((q_up - 0.85) / 0.25)))
        q_hi = min(0.97, max(q_up, q_lo + 0.12 * s / L1_))
        f_lo, f_hi = C.mix(g_lo, q_lo, rk), C.mix(g_hi, q_hi, rk)
        fan = C.mix(1.0, max(0.3, abs(tc)), rk)                 # its head's fan is seen edge on from the side
    a = math.atan2(top[1] - head[1], top[0] - head[0])
    out['grip'] = {}
    for key, f_ in ((lo_key, f_lo), (hi_key, f_hi)):
        gx, gy = C.mix(head[0], top[0], f_), C.mix(head[1], top[1], f_)
        ang = a
        if math.cos(ang - math.pi / 2) * (gx - sho[key][0]) + math.sin(ang - math.pi / 2) * (gy - sho[key][1]) < 0:
            ang += math.pi                                      # the hand comes at the handle from its own shoulder
        out['grip'][key] = (gx, gy, ang)
    gp = {key_: out['grip'][key_][:2] for key_ in ('l', 'r')}

    def broom_(c, gl, gr, sz):
        if rk > 0:                                              # turned, it keeps its own line: from behind a hand that cannot come round to it is hidden by the body
            gl, gr = ((C.mix(g_[0], gp[key_][0], rk), C.mix(g_[1], gp[key_][1], rk)) for g_, key_ in ((gl, 'l'), (gr, 'r')))
        return _broom2(c, gl, gr, math.dist(head, top), fl, t, k, seed, sz, fan)
    out['both'] = broom_
    return out


def _tool(ctx, name, wd, claw, limb, joint, t=0.0, seed=0, k=1.0, level=0.0, floor_dev=None):
    """draw what sits on a wrist, in the wrist's own frame (x runs on along the forearm); returns its working point
    in that frame: the weld tip, the bristles, the tray's top, the magnet's face, the point between the fingers"""
    S_ = look.S()
    if name in GEAR:                                        # a hand tool clamped between two shut claw fingers
        for sgn in (-1, 1):
            look.block(ctx, lambda: _cap(ctx, wd * 0.1, sgn * wd * 0.24, wd * 0.1 + wd * 0.95 * math.cos(sgn * 0.12), sgn * wd * 0.24 + wd * 0.95 * math.sin(sgn * 0.12), wd * 0.5), joint, shadow=False)
        wp = gear(ctx, name, wd * 0.62, 0.0, math.pi / 2, wd * 0.95, t, k, seed, floor_dev=floor_dev)
        for sgn in (-1, 1):                                 # the finger tips close over the handle
            look.block(ctx, lambda: _cap(ctx, wd * 0.62, sgn * wd * 0.3, wd * 1.0, sgn * wd * 0.3, wd * 0.36), joint, shadow=False)
        return wp
    if name not in ('hand', 'claw', None):                  # a tool is bigger than the wrist it sits on
        wd = wd * 1.4
    if name == 'hand':                                      # a palm and three short fingers that fan open
        for i in (-1, 0, 1):
            sp = i * (0.16 + 0.34 * claw)
            look.block(ctx, lambda: _cap(ctx, wd * 0.5, i * wd * 0.22, wd * 0.5 + wd * 0.72 * math.cos(sp), i * wd * 0.22 + wd * 0.72 * math.sin(sp), wd * 0.46), joint, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, -wd * 0.1, -wd * 0.56, wd * 0.8, wd * 1.12, wd * 0.34), joint, shadow=False)
        return wd * 0.9, 0.0
    if name == 'welder':                                    # a nozzle; at work (k) its tip glows and throws sparks
        look.block(ctx, lambda: _rpoly(ctx, [(0, -wd * 0.5), (wd * 0.9, -wd * 0.36), (wd * 0.9, wd * 0.36), (0, wd * 0.5)], wd * 0.12), joint, shadow=False)
        look.block(ctx, lambda: _rpoly(ctx, [(wd * 0.9, -wd * 0.24), (wd * 1.6, -wd * 0.1), (wd * 1.6, wd * 0.1), (wd * 0.9, wd * 0.24)], wd * 0.05), limb, shadow=False)
        kk = C.smooth(k)
        if kk > 0:
            fl = 0.75 + 0.25 * math.sin(t * 31 + seed)
            C.group(ctx, lambda: C.circle(ctx, wd * 1.72, 0, wd * 0.62 * fl, S_.col('accent')), 0.45 * kk)
            C.group(ctx, lambda: C.circle(ctx, wd * 1.72, 0, wd * 0.26, S_.col('paper')), kk)
            sparks(ctx, wd * 1.72, 0, wd * 1.5, t, seed, kk)
        return wd * 1.72, 0.0
    if name == 'brush':                                     # a ferrule and a head of bristles in the accent colour
        look.block(ctx, lambda: C.rrect(ctx, 0, -wd * 0.42, wd * 0.8, wd * 0.84, wd * 0.14), joint, shadow=False)
        look.block(ctx, lambda: _rpoly(ctx, [(wd * 0.8, -wd * 0.5), (wd * 1.75, -wd * 0.62), (wd * 1.95, 0), (wd * 1.75, wd * 0.62), (wd * 0.8, wd * 0.5)], wd * 0.18), S_.col('accent'), shadow=False)
        return wd * 1.9, 0.0
    if name == 'screwdriver':                               # a handle and a blade; at work (k) the stripes on the handle run round
        look.block(ctx, lambda: _cap(ctx, wd * 0.9, 0, wd * 2.1, 0, wd * 0.26), limb, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, wd * 2.0, -wd * 0.24, wd * 0.34, wd * 0.48, wd * 0.05), limb, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, 0, -wd * 0.46, wd * 1.0, wd * 0.92, wd * 0.3), S_.col('accent'), shadow=False)
        with C.clip(ctx, lambda: C.rrect(ctx, 0, -wd * 0.46, wd * 1.0, wd * 0.92, wd * 0.3)):
            ph = (t * 2.2 * k + seed * 0.37) % 1.0
            for j in (0, 1, 2):
                yy = -wd * 0.46 + wd * 0.92 * ((ph + j / 3.0) % 1.0)
                look.ink(ctx, lambda: (ctx.move_to(wd * 0.14, yy), ctx.line_to(wd * 0.86, yy)), lw=max(1.5, wd * 0.1), col=C.shade(S_.col('accent'), -0.3))
        return wd * 2.34, 0.0
    if name == 'tray':                                      # a tray that stays level whatever the arm does
        with C.at(ctx, wd * 0.5, 0, rot=level):
            look.block(ctx, lambda: _cap(ctx, 0, 0, 0, -wd * 0.5, wd * 0.5), joint, shadow=False)
            look.block(ctx, lambda: _rpoly(ctx, [(-wd * 2.3, -wd * 0.95), (wd * 2.3, -wd * 0.95), (wd * 1.9, -wd * 0.45), (-wd * 1.9, -wd * 0.45)], wd * 0.14), limb, shadow=False)
            return ctx.user_to_device(0, -wd * 0.95)        # device point: the caller of _tool turns it back
    if name == 'magnet':                                    # a horseshoe with pale pole ends
        r0, r1 = wd * 0.42, wd * 1.0
        look.block(ctx, lambda: C.rrect(ctx, -wd * 0.1, -wd * 0.3, wd * 0.6, wd * 0.6, wd * 0.12), joint, shadow=False)
        look.block(ctx, lambda: (ctx.move_to(wd * 1.3, -r1), ctx.line_to(wd * 2.1, -r1), ctx.line_to(wd * 2.1, -r0), ctx.line_to(wd * 1.3, -r0),
                                 ctx.arc_negative(wd * 1.3, 0, r0, -math.pi / 2, math.pi / 2), ctx.line_to(wd * 2.1, r0), ctx.line_to(wd * 2.1, r1), ctx.line_to(wd * 1.3, r1),
                                 ctx.arc(wd * 1.3, 0, r1, math.pi / 2, -math.pi / 2), ctx.close_path()), S_.col('accent'), shadow=False)
        for sgn in (-1, 1):
            look.block(ctx, lambda: C.rrect(ctx, wd * 1.78, sgn * (r0 + r1) / 2 - (r1 - r0) / 2, wd * 0.34, r1 - r0, 1), S_.col('paper'), shadow=False)
        return wd * 2.12, 0.0
    for sgn in (-1, 1):                                     # 'claw': two stout fingers
        sp = sgn * (0.1 + 0.5 * claw)
        look.block(ctx, lambda: _cap(ctx, wd * 0.1, sgn * wd * 0.24, wd * 0.1 + wd * 0.95 * math.cos(sp), sgn * wd * 0.24 + wd * 0.95 * math.sin(sp), wd * 0.5), joint, shadow=False)
    return wd * 0.9, 0.0


def _arm(ctx, pts, wd, limb, joint, claw, tool='claw', t=0.0, seed=0, tool_k=1.0, level=0.0, hand=None, bend=0.0, lat=1.0, grip=None, info=None, floor_dev=None,
         later=None):
    """draw a segmented arm through shoulder, elbow, wrist, with its hand or tool; returns the tool's working point.
    hand: a HANDS vector for a 'hand' (the jointed hand), bend: radians the hand turns at the wrist, lat: the thumb's
    side, grip(device x, y, angle, size, hand angle): draws a held thing inside the hand; info gets the hand's device
    points; later: a list that takes the hand's fingers to draw after a thing held in both hands"""
    (sx, sy), (ex, ey), (wx, wy) = pts
    look.block(ctx, lambda: _cap(ctx, sx, sy, ex, ey, wd), limb, shadow=False)
    look.block(ctx, lambda: _cap(ctx, ex, ey, wx, wy, wd * 0.86), limb, shadow=False)
    a = math.atan2(wy - ey, wx - ex)
    with C.at(ctx, wx, wy, rot=a + bend):
        if tool == 'hand' and hand is not None:
            def cb(gx, gy, ga):
                d = ctx.user_to_device_distance(math.cos(ga), math.sin(ga))
                e = ctx.user_to_device_distance(1.0, 0.0)
                grip(ctx.user_to_device(gx, gy), math.atan2(d[1], d[0]), math.hypot(*ctx.user_to_device_distance(wd, 0)), math.atan2(e[1], e[0]))
            gp, tp = _hand(ctx, wd, hand, limb, joint, lat, cb if grip else None, later)
            tip = ctx.user_to_device(*tp)
            if info is not None:
                d = ctx.user_to_device_distance(1.0, 0.0)
                info.update(grip=ctx.user_to_device(*gp), tip=tip, palm=ctx.user_to_device(wd * 0.75, 0.0), dir=math.atan2(d[1], d[0]))
        else:
            tip = _tool(ctx, tool, wd, claw, limb, joint, t, seed, tool_k, level - a - bend, floor_dev)
            if tool != 'tray':
                tip = ctx.user_to_device(*tip)
    tip = ctx.device_to_user(*tip)
    for (jx, jy), jr in (((sx, sy), 0.62), ((ex, ey), 0.52), ((wx, wy), 0.5)):
        look.block(ctx, lambda: ctx.arc(jx, jy, wd * jr, 0, C.TAU), joint, shadow=False)
    return tip


def gait(kind, dist):
    """where the two feet are for a walk that has covered `dist` units (1/200 of the robot's height):
    [(x from the body's centre line, lift off the ground), ...]. A planted foot moves back exactly as fast as the
    body moves on, so it stays where it was put; the swinging foot leaves and lands at ground speed (no skid)."""
    S = KINDS[kind]['stride']
    R = STANCE * S / 2
    out = []
    for i in (0, 1):
        u = (dist / S + 0.5 * i) % 1.0
        if u < STANCE:
            out.append((R - u * S, 0.0))
        else:
            v = (u - STANCE) / (1 - STANCE)
            m = -S * (1 - STANCE)
            h00, h10, h01, h11 = 2 * v ** 3 - 3 * v ** 2 + 1, v ** 3 - 2 * v ** 2 + v, -2 * v ** 3 + 3 * v ** 2, v ** 3 - v ** 2
            out.append((-R * h00 + m * h10 + R * h01 + m * h11, max(9.0, S * 0.14) * math.sin(math.pi * v) ** 2))
    return out


def feet(kind, x, s, dist, walk=1.0, turn=0.0):
    """the screen x and lift of both feet of a walker of height s standing at x after `dist` pixels of walking"""
    tc = math.cos(C.clamp(turn) * math.pi / 2)
    K = KINDS[kind]
    u = s / 200.0
    g = gait(kind, dist / u)
    return [(x + u * C.mix(side * K['hip'][0] * tc, side * K['hip'][0] * 0.3 * tc + gx, walk), u * gl * walk) for side, (gx, gl) in zip((-1, 1), g)]


def wheel_angle(kind, s, dist):
    """radians a rover's wheels have turned after `dist` pixels: the distance over the wheel's radius"""
    return dist / (KINDS[kind]['wheel'] * s / 200.0)


def hover(t, seed=0, amp=7.0, loop=None):
    """(dx, tilt) of a hovering bot: a slow drift from side to side and the lean that goes with it; no vertical bob.
    loop: seconds after which the drift is back where it started"""
    if not loop:
        ph = C.TAU * 0.21 * t + seed * 1.7
        return amp * math.sin(ph) + amp * 0.35 * math.sin(ph * 0.47 + 1.0), -0.045 * math.cos(ph)
    ph = C.TAU * _hz(0.21, loop) * t + seed * 1.7
    ph2 = C.TAU * _hz(0.21 * 0.47, loop) * t + seed * 1.7 * 0.47 + 1.0
    return amp * math.sin(ph) + amp * 0.35 * math.sin(ph2), -0.045 * math.cos(ph)


KNEE = dict(towards=True, ease=1.0)    # a walker's knee seen from the front bends towards us (off only for the self-test: sideways, as before); a crouch bends it over its first `ease` units
_KNEES = None               # check_knees(): a list here collects (leg, hip, knee, ankle) of every walker's leg drawn, in device pixels


def _leg(ctx, hip, ankle, L1, L2, bend, wd, limb, joint, front=0.0):
    """a two-part leg from hip to ankle, the knee solved so both parts keep their length. front 1 = seen from the
    front: the knee bends towards the viewer, so it sits on the line from hip to ankle"""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    d = max(1e-3, min(math.hypot(dx, dy), L1 + L2 - 0.01))
    a = math.atan2(dy, dx)
    ca = C.clamp((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)
    ka = a - bend * math.acos(ca)
    kx, ky = hip[0] + L1 * math.cos(ka), hip[1] + L1 * math.sin(ka)
    kx, ky = C.mix(kx, (hip[0] + ankle[0]) / 2, front), C.mix(ky, (hip[1] + ankle[1]) / 2, front)
    look.block(ctx, lambda: _cap(ctx, hip[0], hip[1], kx, ky, wd), limb, shadow=False)
    look.block(ctx, lambda: _cap(ctx, kx, ky, ankle[0], ankle[1], wd * 0.9), limb, shadow=False)
    look.block(ctx, lambda: ctx.arc(kx, ky, wd * 0.56, 0, C.TAU), joint, shadow=False)
    return kx, ky


def _rivets(ctx, pts, col, r=2.2):
    for px, py in pts:
        C.circle(ctx, px, py, r, col)


CONDITIONS = ('damaged', 'charging', 'sleep')          # robot(state=...)
BADGE = dict(desk=(0, -77), android=(0, -128), chat=(0, -50), drone=(0, -84), rover=(0, -76), wheel=(0, -92))    # where a status badge sits


def glitch(t, seed=0):
    """0..1: a twitch that swells and settles over half a second, about every 1.6 s (eased both ways, never a pop)"""
    ph = (t * 0.9 + seed * 0.37) % 1.45
    return math.sin(math.pi * ph / 0.45) ** 2 if ph < 0.45 else 0.0


def sparks(ctx, x, y, r, t, seed=0, k=1.0, col='accent', n=3):
    """electric sparks around x, y within r: small stars that swell and fade (0.45 s each), at changing spots"""
    for i in range(n):
        per = 0.8 + 0.23 * i
        tt = t + seed * 0.31 + i * 0.37
        ph = (tt % per) / 0.45
        if ph >= 1 or k <= 0.01:
            continue
        rd = C.rnd(seed * 131 + i * 17 + int(tt / per))
        e = math.sin(math.pi * ph)
        px, py = x + rd.uniform(-0.6, 0.6) * r, y + rd.uniform(-0.6, 0.6) * r
        L = r * rd.uniform(0.5, 0.8) * (0.4 + 0.6 * e)
        rot = rd.uniform(0, 1.5)

        def star():
            for q in range(4):
                a = rot + q * math.pi / 2
                look.ink(ctx, lambda: (ctx.move_to(px + L * 0.25 * math.cos(a), py + L * 0.25 * math.sin(a)), ctx.line_to(px + L * math.cos(a), py + L * math.sin(a))), lw=5, col=col)
            C.circle(ctx, px, py, L * 0.2, look.S().col('paper'))
        C.group(ctx, star, e * k)


def smoke(ctx, x, y, r, t, seed=0, k=1.0, col='muted', n=4):
    """puffs leaving x, y: each grows, drifts to the side as it climbs about 1.6 r, and fades out"""
    for i in range(n):
        u = (t * 0.45 + i / n + seed * 0.173) % 1.0
        a = math.sin(math.pi * u) ** 0.8 * 0.75 * k
        px = x + r * (0.55 * u + 0.16 * math.sin(u * 5 + i * 2.1))
        py = y - r * 1.6 * u
        C.group(ctx, lambda: look.block(ctx, lambda: ctx.arc(px, py, r * (0.14 + 0.26 * u), 0, C.TAU), col, shadow=False, lw=3), a)


def battery(ctx, x, y, w, level=None, t=0.0, col='secondary'):
    """a battery badge w wide centred on x, y. level 0..1 (None: it charges, a cell every 1.5 s); the cell being
    filled swells in softly"""
    S_ = look.S()
    h = w * 0.42
    level = (t / 6.0) % 1.0 if level is None else C.clamp(level)
    look.block(ctx, lambda: C.rrect(ctx, x + w / 2 - 1, y - h * 0.22, w * 0.08, h * 0.44, 1.5), 'ink', shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, h * 0.25), C.mixc(S_.col('ink'), S_.col('muted'), 0.2), shadow=False)
    cw = (w - h * 0.3) / 4
    for i in range(4):
        f = C.smooth(C.clamp(level * 4 - i))
        if f > 0.01:
            C.group(ctx, lambda: (ctx.new_path(), C.rrect(ctx, x - w / 2 + h * 0.15 + i * cw + cw * 0.1, y - h * 0.3, cw * 0.8, h * 0.6, 1.5), C.fill(ctx, S_.col(col))), f)


def _cable(ctx, kind, dark, joint, drop):
    """a charging cable from the back of the body to the floor and away to the left"""
    y0 = {'desk': -70, 'android': -118, 'chat': -60, 'drone': -90, 'rover': -60, 'wheel': -84}[kind]
    look.ink(ctx, lambda: (ctx.move_to(-20, y0), ctx.curve_to(-100, y0 + 10, -70, -4 - drop, -120, -4 - drop), ctx.line_to(-150, -4 - drop)), lw=5, col=dark)
    look.block(ctx, lambda: C.rrect(ctx, -164, -10 - drop, 16, 12, 3), joint, shadow=False)


def _stalk(limbc):
    """the colour of thin ink parts (an antenna's stalk): the ink, or the limbs' colour where the ink would vanish
    into the background (a dark look whose ink is dark: the antenna's ball floated over the head)"""
    s = look.S()
    return None if _style.contrast(s.col('ink'), s.col('bg')) >= 1.5 else limbc


def _head(ctx, style, cx, cy, w, h):
    """(path, top y) of a head of the given style around a screen w x h centred on cx, cy"""
    if style == 'visor':                                    # a tall helmet; the screen is a band across it
        hw = w / 2 + 3
        return (lambda: C.rrect(ctx, cx - hw, cy - h / 2 - 13, 2 * hw, h + 24, hw * 0.78)), cy - h / 2 - 13
    if style == 'dome':                                     # a round top on a flat collar
        r = math.hypot(w / 2, h / 2) + 3
        return (lambda: (ctx.move_to(cx - r, cy + h / 2 + 4), ctx.line_to(cx - r, cy + h * 0.1), ctx.arc(cx, cy + h * 0.1, r, math.pi, 0),
                         ctx.line_to(cx + r, cy + h / 2 + 4), ctx.close_path())), cy + h * 0.1 - r
    if style == 'crest':                                    # an egg: a round crown over a narrower jaw
        r = w / 2 + 5
        jy, jw = cy + h / 2 + 12, r * 0.46
        return (lambda: (ctx.move_to(cx - r, cy - 2), ctx.arc(cx, cy - 2, r, math.pi, 0),
                         ctx.curve_to(cx + r, cy + h * 0.45, cx + r * 0.82, jy, cx + jw, jy), ctx.line_to(cx - jw, jy),
                         ctx.curve_to(cx - r * 0.82, jy, cx - r, cy + h * 0.45, cx - r, cy - 2), ctx.close_path())), cy - 2 - r
    if style == 'hood':                                     # wider at the brow than at the chin
        return (lambda: _rpoly(ctx, [(cx - w / 2 - 17, cy - h / 2 - 11), (cx + w / 2 + 17, cy - h / 2 - 11), (cx + w / 2 + 6, cy + h / 2 + 9), (cx - w / 2 - 6, cy + h / 2 + 9)], 12)), cy - h / 2 - 11
    return (lambda: C.rrect(ctx, cx - w / 2 - 8, cy - h / 2 - 9, w + 16, h + 18, 16)), cy - h / 2 - 9


SIDE = dict(shade=0.3)      # how much darker the side of a turned box reads at three-quarters (it fades to none front and side on)


def _side_plane(ctx, path_fn, cx, hw, col, turn, facing, depth):
    """the side of a box-like part seen at three-quarters: inside its outline, the band on the side turned away from
    the camera is painted darker. hw: its half width face on, depth: its depth over its width (the side view's
    width). The band grows from nothing face on to the whole part side on, and its shade fades back to the part's
    own colour side on, so the front and side views are left as they were."""
    if not 0.0 < turn < 1.0 or SIDE['shade'] <= 0:
        return
    th = turn * math.pi / 2
    f = depth * math.sin(th) / (math.cos(th) + depth * math.sin(th))
    x0 = cx - facing * hw
    x1 = x0 + facing * 2 * hw * f
    band = C.shade(col, -SIDE['shade'] * math.sin(math.pi * turn))
    with C.clip(ctx, path_fn):
        ctx.new_path(); ctx.rectangle(min(x0, x1), -2000, abs(x1 - x0), 4000); C.fill(ctx, band)


WRAP = dict(on=True)        # visor and crest heads: the glass band wraps the head and the face rides round with it (off: the flat band, for the self-test)


def _wrap_band(ctx, hstyle, hcx, hcy, hw_, hh_, turn, facing, col):
    """the glass band of a visor or crest head turned by `turn` (0..2) towards `facing`: it wraps the front half of a
    round head, so its trailing edge sits at -cos(yaw) of the head's half width (the whole width face on, the middle
    side on, gone from the back) and the shell shows beside it; drawn inside the head's clip"""
    R = hw_ / 2 + (5 if hstyle == 'crest' else 3)
    x0 = hcx - facing * R * math.cos(turn * math.pi / 2)
    x1 = hcx + facing * (R + hw_)
    if abs(x1 - x0) > 1e-6 and turn < 2:
        C.rect(ctx, min(x0, x1), hcy - hh_ / 2 + 1.5, abs(x1 - x0), hh_ - 3, col, (hh_ - 3) * 0.3 * C.smooth(min(1.0, turn / 0.25)))


def _round_face(hstyle, hcx, hw_, turn, facing):
    """(x, width) of the screen on a visor or crest head turned by `turn` (0..1): it rides round the head like a
    patch on a cylinder, so a turn of the head moves the face as far as the band (a head shake reads), narrowing
    towards the edge but never past the shell and never thinner than half its width"""
    R = hw_ / 2 + (5 if hstyle == 'crest' else 3)
    sxh = 1 - 0.16 * turn                                   # the shell's own narrowing (_draw_head)
    th = turn * math.pi / 2
    al = math.asin(min(0.95, hw_ / 2 / R))
    xl, xr = R * math.sin(max(th - al, -math.pi / 2)) * sxh, min(R * math.sin(min(th + al, math.pi / 2)) * sxh, R * sxh - 2)
    xl = min(xl, xr - 0.5 * hw_)
    return hcx + facing * (xl + xr) / 2, xr - xl


BACK = dict(fade=0.25, ahead=True)      # turned past side on (turn 1..2): over this much of a turn the front fades round the far side and the back comes in;
                                        # ahead: arms at work in front of it (reach, grip, aim, held, hold, both) are drawn behind its body (off only for the self-test)


def _back_plate(ctx, cx, cy, w, h, col, jointc, vents=3, screws=None):
    """the back of a robot's body or head: a hatch w x h on cx, cy a shade darker than `col`, vent slots across it,
    and the screws (a list of points, or None)"""
    look.block(ctx, lambda: C.rrect(ctx, cx - w / 2, cy - h / 2, w, h, min(w, h) * 0.22), C.shade(col, -0.12), shadow=False)
    for j in range(vents):
        vy = cy - h * 0.28 + j * h * 0.56 / max(vents - 1, 1)
        look.ink(ctx, lambda: (ctx.move_to(cx - w * 0.3, vy), ctx.line_to(cx + w * 0.3, vy)), lw=max(2.0, h * 0.07), col=C.shade(col, -0.35))
    if screws:
        _rivets(ctx, screws, jointc)


def _draw_head(ctx, hstyle, hcx, hcy, hw_, hh_, turn, facing, headc, jointc, glassc, droop=0.0, back=False):
    """the shell of a head of style `hstyle` round a screen hw_ x hh_ on hcx, hcy (ears, collar, band, brow; the
    screen itself is drawn after it), turned by `turn` towards `facing`; returns the y of its top. back: seen from
    behind (turn, facing as robot() mirrors them: the back slides towards `facing`)"""
    tc, ts = math.cos(turn * math.pi / 2), math.sin(turn * math.pi / 2) * facing
    bs = -1.0 if back else 1.0                               # what sits on the side of the head keeps behind its middle
    head, top_y = _head(ctx, hstyle, hcx, hcy, hw_, hh_)
    def ear(sgn):                                            # a round speaker on a short axle: a tab from the front, a disc from the side
        ex, ew = hcx + sgn * (hw_ / 2 + 13) * tc - bs * ts * hw_ * 0.2 * turn, 11 + 14 * turn
        look.block(ctx, lambda: C.rrect(ctx, ex - ew / 2, hcy - 13, ew, 26, min(ew, 26) * 0.42), jointc, shadow=False)
        if turn > 0.05:
            C.group(ctx, lambda: (ctx.new_path(), ctx.arc(ex, hcy, 3 + 5 * turn, 0, C.TAU), C.fill(ctx, C.shade(jointc, 0.35))), min(1.0, turn * 2))
    ears = hstyle == 'box'
    if ears and turn > 0.5:
        ear(facing)                                          # the far ear, behind the head
    if hstyle == 'crest':                                    # swept fins on both sides, behind the shell
        r = hw_ / 2 + 5
        for sgn in (-1, 1):
            if turn > 0.5 and sgn == facing:
                continue
            bx = hcx + sgn * r * tc - bs * ts * hw_ * 0.25 * turn
            look.block(ctx, lambda: _rpoly(ctx, [(bx - sgn * 4, hcy - 4), (bx + sgn * 12, hcy - 17), (bx + sgn * 15, hcy - 12), (bx + sgn * 6, hcy + 7), (bx - sgn * 3, hcy + 7)], 4), jointc, shadow=False)
    with C.at(ctx, hcx, 0, sx=1 - 0.16 * turn, sy=1.0):  # a head is a little less deep than wide
        with C.at(ctx, -hcx, 0):
            if hstyle == 'dome':
                look.block(ctx, lambda: C.rrect(ctx, hcx - hw_ * 0.42, hcy + hh_ / 2 + 1, hw_ * 0.84, 10, 4), jointc, shadow=False)
            if hstyle == 'visor':
                for sgn in (-1, 1):
                    if not (turn > 0.5 and sgn == facing):
                        look.block(ctx, lambda: ctx.arc(hcx + sgn * (hw_ / 2 + 3) * tc - bs * ts * hw_ * 0.2 * turn, hcy + 2, 6.5, 0, C.TAU), jointc, shadow=False)
            look.block(ctx, head, headc)
            if hstyle in ('box', 'hood'):                   # a box head shows its side at three-quarters
                _side_plane(ctx, head, hcx, hw_ / 2 + (8 if hstyle == 'box' else 17), headc, turn, facing, 0.84)
            if hstyle in ('visor', 'crest'):                # the band the screen sits in, from side to side
                with C.clip(ctx, head):
                    if back:                                # from behind only its ends show, round the side
                        _wrap_band(ctx, hstyle, hcx, hcy, hw_, hh_, 2.0 - turn, -facing, glassc)
                    elif turn <= 0 or not WRAP['on']:
                        C.rect(ctx, hcx - hw_, hcy - hh_ / 2 + 1.5, 2 * hw_, hh_ - 3, glassc)
                    else:                                   # it wraps the front half of the head: turned, the shell shows on the trailing side
                        _wrap_band(ctx, hstyle, hcx, hcy, hw_, hh_, turn, facing, glassc)
            elif hstyle == 'hood':                          # a brow that shades the screen
                look.block(ctx, lambda: C.rrect(ctx, hcx - hw_ / 2 - 21, top_y - 3, hw_ + 42, 11, 5), jointc, shadow=False)
            elif hstyle == 'dome':
                look.ink(ctx, lambda: ctx.arc(hcx, hcy + hh_ * 0.1, math.hypot(hw_ / 2, hh_ / 2) - 3, math.pi * 1.12, math.pi * 1.42), lw=3, col=C.shade(headc, 0.4))
    if ears:
        for sgn in ((-1, 1) if turn <= 0.5 else (-facing,)):
            ear(sgn)
    return top_y


def shadow_k(alt, s):
    """1 on the ground .. towards 0 high up: how near the ground a flying thing of size s is at height alt (its
    shadow shrinks and pales with this, but stays visible)"""
    return 1.0 / (1.0 + max(0.0, alt) / s)


def robot(ctx, x, y, s, kind='desk', expr='neutral', pose='idle', t=0.0, seed=0, dist=None, walk=1.0, facing=1,
          look_at=None, talk=0.0, expr_mix=None, body='primary', trim='muted', screen='ink', led=None,
          antenna=True, panel=True, rivets=True, hold=None, shadow=True, state=None, state_k=1.0, turn=0.0, reach=None, reach_k=1.0, steps=None, alt=0.0, head_style=None, tool=None, tool_k=1.0, land=0.0,
          head_turn=0.0, nod=0.0, shrug=0.0, lean=0.0, crouch=0.0, loop=None, hand=None, wrist=None, aim=None, aim_k=1.0, held=None,
          elbow=None, grip=None, both=None):
    """an original robot standing on x, y (the ground point under it), s pixels tall. kind: 'desk' (a box on two
    legs), 'drone' (round, hovering), 'rover' (on a track), 'wheel' (balancing on one wheel), 'android' (tall,
    humanoid), 'chat' (a small companion).
    expr: any name in SCREENS (or expr_mix=expr_at(plan, t)); pose: a name in POSES or a dict from blend_pose() /
    pose_at(). dist: pixels travelled so far (walkers step with planted feet, the rover's wheels turn by it; walk
    0..1 eases a walker from standing into the stride); facing: 1 right, -1 left. hold(ctx, gx, gy): draws a prop
    between the claws. state: 'damaged' (head knocked askew and twitching, one arm limp, sparks, smoke), 'charging'
    (on its cable, a battery filling, at rest; the drone lands) or 'sleep', eased in by state_k 0..1; with
    expr='neutral' the screen follows the state. turn: 0 = seen from the front, 0.5 = three-quarter, 1 = from the
    side, turned towards `facing` (ease it over 0.3 s or more): the face and chest slide round, the far arm goes
    behind the body, the hips close up, and positive shoulder angles reach forward; on to 2 = from behind (going
    away towards `facing`): the face goes round the far side as the back comes in (a hatch and vents, the android's
    spine), its left and right change sides and its knees bend away from us; an arm that reaches, points, grips or holds
    (reach=, aim=, grip=, held=, hold=, both=) works in front of it, so it and what it holds go behind the body, the
    hands on the far side of a thing held in both (BACK['ahead']), and a thing held in a posed hand that points away is
    as short as its forearm (HELDF), never swung upright. Walking, a knee bends the way it goes: forwards from
    the side, towards us from the front, away from behind (on the line from hip to foot). reach={'r': (x, y)} (and/or
    'l'): that claw goes to the point (the knob, the button, the thing it hands over), solved from the shoulder, on
    top of the pose and eased in by reach_k 0..1; out of reach it stretches towards it. Colours are brand names. head_style: a name in
    HEADS for another head around the screen (each kind has its own). tool: a name in TOOLS, or {'l': ..., 'r': ...},
    for what sits on the wrists ('welder' sparks and 'screwdriver' turns by tool_k 0..1, a 'tray' stays level).
    alt: a drone's height in pixels; land 0..1 sets it down (thruster off, sitting on its belly). head_turn -1..1
    turns the head alone on its neck (+ to the right of the screen), nod -1..1 tips it (+ chin down), shrug 0..1
    lifts the shoulders and sinks the head (drive all three with servo_at() or gesture()). lean: radians the body
    tips on its base (+ clockwise), crouch: units a walker's hips sink on bending knees (others sink on their base).
    loop: seconds after which every idle motion (blink, sway, antenna, hover) is back where it started (groove()).
    A jointed hand (the android's, or tool='hand'): hand= a name in HANDS or {'l': ..., 'r': ...} (else the pose's
    own, blended with it), wrist={'r': degrees} bends it (within WRIST), aim={'r': (x, y)} points the arm and the
    index finger at a thing (eased by aim_k), held={'r': fn(ctx, x, y, angle, size)} draws a thing in that hand
    with the fingers closed over it (x, y its grip, angle the bar across the palm; the hand points along angle - 90
    degrees; holding(name) gives one for a tool in GEAR). An android's elbow folds no
    more than ELBOW and, seen from the side, only forwards. elbow: how an arm solved to a reach= point bends, a name
    in ELBOWS or {'l': ..., 'r': ...}: 'out' (as before) or 'down' (the elbow hangs under the line to a point at or
    below the shoulder, as a person's does handing a thing over, never out like a wing). grip={'r': (x, y, angle)}
    puts that hand on a bar (a broom's handle, a box's edge): its grip point on x, y and the hand square across the
    bar's angle (it points along angle - 90 degrees; a claw clamps the bar between its fingers), eased in by reach_k;
    both(ctx, grip_l, grip_r, hand width) draws the thing held in both hands between the palms and the fingers
    (under claws). hold2() gives all of it for a box, a tablet or a broom. Returns the
    anchors (hand_l, hand_r, tool_l, tool_r, head, face, top, feet; grip_, palm_, tip_ and the angle dir_ of a
    jointed hand) in the caller's coordinates."""
    K = KINDS[kind]
    S_ = look.S()
    u = s / 200.0
    P = dict(POSES[pose]) if isinstance(pose, str) else dict(pose)
    live = P.get('live', (pose, 1.0) if isinstance(pose, str) else (None, 0.0))
    sk = C.smooth(state_k) if state else 0.0
    if state not in (None,) + CONDITIONS:
        raise ValueError('state: one of %s' % (CONDITIONS,))
    if state in ('sleep', 'charging'):
        P = blend_pose(P, 'slump', sk)
        P['head'] += (9 if state == 'sleep' else 3) * sk
        live = (live[0], live[1] * (1 - sk))
        if kind == 'drone':                                # landed: the arms rest out to the sides, off the floor
            P['l'] = P['r'] = (C.mix(P['l'][0], 62, sk), C.mix(P['l'][1], 50, sk))
    if kind == 'drone' and land > 0:
        lk = C.smooth(C.clamp(land))
        P['l'], P['r'] = (C.mix(P['l'][0], 62, lk), C.mix(P['l'][1], 50, lk)), (C.mix(P['r'][0], 62, lk), C.mix(P['r'][1], 50, lk))
    elif state == 'damaged':
        P['l'] = (C.mix(P['l'][0], 2 + 3 * math.sin(t * 1.7 + seed), sk), C.mix(P['l'][1], 3, sk))
        P['head'] += sk * (12 + 6 * glitch(t, seed))
        P['drop'] += 3 * sk
    if state and expr == 'neutral' and expr_mix is None:
        expr_mix = ('neutral', {'damaged': 'error', 'charging': 'sleepy', 'sleep': 'sleepy'}[state], C.clamp(state_k))
    rest = sk if state in ('sleep', 'charging') else 0.0
    if kind == 'drone':
        rest = max(rest, C.clamp(land))
    tools = tool if isinstance(tool, dict) else {'l': tool, 'r': tool}
    hstyle = head_style or K.get('style')
    if tool is not None and any(v not in TOOLS + GEAR + (None,) for v in tools.values()):
        raise ValueError('tool: one of %s' % (TOOLS,))
    if hstyle is not None and hstyle not in HEADS:
        raise ValueError('head_style: one of %s' % (HEADS,))
    if elbow is not None and any(v not in ELBOWS + (None,) for v in (elbow.values() if isinstance(elbow, dict) else (elbow,))):
        raise ValueError('elbow: one of %s' % (ELBOWS,))
    turn = C.clamp(turn, 0.0, 2.0)
    back = turn > 1.0                                                      # seen from behind: the front view mirrored, a back for a front
    if back:
        turn = 2.0 - turn
    sg_ = -1.0 if back else 1.0                                            # from behind, its left is on the right
    dfac = -facing if back else facing                                     # the way its front (or its back) slides round
    tc, ts = math.cos(turn * math.pi / 2) * sg_, math.sin(turn * math.pi / 2) * dfac

    def front(halfw):
        """what sits on the front of the body slides towards the side it is turned to, and narrows"""
        ctx.save(); ctx.translate(ts * halfw * 0.42, 0); ctx.scale(1 - 0.45 * turn, 1)

    def details(halfw, fd, bd):
        """the front's details (fd), or from behind the back's (bd): past the side view the front fades as it goes
        round and the back comes in"""
        if not back:
            front(halfw); fd(); ctx.restore()
            return
        k = C.smooth(C.clamp((1.0 - turn) / BACK['fade']))
        if k < 1:
            ctx.save(); ctx.translate(facing * halfw * 0.42, 0); ctx.scale(0.55, 1)      # as side on
            C.group(ctx, fd, 1 - k)
            ctx.restore()
        if k > 0:
            front(halfw); C.group(ctx, bd, k); ctx.restore()
    bodyc, trimc = S_.col(body), S_.col(trim)
    limbc, jointc, darkc = C.shade(trimc, 0.25), C.shade(trimc, -0.35), _dark(trimc)
    moving = dist is not None and walk > 0
    hturn, hfacing, hback = turn, dfac, back                               # the head's own turn: the body's plus head_turn
    if head_turn and not back:
        yaw_ = C.clamp(turn * facing + head_turn, -1, 1)
        hturn, hfacing = abs(yaw_), (1 if yaw_ > 0 else -1 if yaw_ < 0 else facing)
    elif head_turn:                                                        # from behind, a head turned far enough shows its face again
        yaw_ = C.clamp((2.0 - turn) * facing + head_turn, -2, 2)
        hback = abs(yaw_) > 1.0
        sy_ = 1 if yaw_ > 0 else -1 if yaw_ < 0 else facing
        hturn, hfacing = (2.0 - abs(yaw_), -sy_) if hback else (abs(yaw_), sy_)
    htc, hts = (tc, ts) if not head_turn else (math.cos(hturn * math.pi / 2), math.sin(hturn * math.pi / 2) * hfacing)
    if look_at is None:
        look_at = (0.55 * facing, 0.0) if dist is not None else (0.25 * math.sin(t * _rad(0.5, loop) + seed) * (1 - hturn) + 0.5 * hts, 0.0)
    m0 = ctx.get_matrix()
    inv = ctx.get_matrix(); inv.invert()
    inv0 = inv
    anchors = {}
    jointed = K.get('hand') == 'hand'                                      # the android's arms bend like a person's
    fold = C.smooth(C.clamp((turn - 0.25) / 0.5))

    def mark(name, px, py):
        anchors[name] = inv.transform_point(*ctx.user_to_device(px, py))

    dx, tilt = 0.0, 0.0
    if kind == 'drone':
        dx, tilt = hover(t, seed, loop=loop)
        if dist is not None:
            tilt += 0.07 * facing * walk
        dx, tilt = dx * (1 - rest), tilt * (1 - rest)
    elif kind == 'wheel' and dist is not None:
        tilt = 0.07 * facing * walk                                         # it leans into the way it rolls
    elif moving and kind in WALKERS:
        tilt = 0.018 * math.sin(C.TAU * dist / u / K['stride']) * walk       # a small side-to-side sway, never a bob
    else:
        tilt = 0.008 * math.sin(t * _rad(0.9, loop) + seed)
    tilt += lean
    drop = P['drop']
    if shadow:
        high = shadow_k(alt, s) if kind == 'drone' else 1.0                   # a drone flying higher throws a smaller, paler shadow that never vanishes
        C.soft_shadow(ctx, x + dx * u, y + 3 * u, K['shadow'] * u * (0.8 if kind == 'drone' else 1.0) * (0.45 + 0.55 * high), 9 * u * (0.55 + 0.45 * high),
                      C.mix(0.34, 0.24, rest) * (0.6 + 0.4 * high) if kind == 'drone' else 0.24)

    with C.at(ctx, x, y, scale=u):
        # --- what carries it
        if kind in WALKERS:
            hx, hy = K['hip']
            fw, fh = K['foot']
            g = gait(kind, dist / u) if dist is not None else [(0, 0), (0, 0)]
            w_ = walk if dist is not None else 0.0
            if steps is not None:                                           # planned footfalls (walk_to, route): screen x, lift (and y) of each foot
                g = [(0.0, st_[1] / u) for st_ in steps]
            order = (0, 1) if (g[0][1] <= g[1][1]) else (1, 0)             # the lifted foot is drawn in front
            fpos = {}
            for i in (0, 1):
                side = (-1, 1)[i]
                fpos[i] = (C.mix(side * hx * tc, side * hx * 0.3 * tc + g[i][0], w_), -g[i][1] * w_)
                if steps is not None:
                    fpos[i] = ((steps[i][0] - x) / u, -steps[i][1] / u)
                    if len(steps[i]) > 2:                                   # route(): a foot nearer us or further off on the floor
                        fpos[i] = (fpos[i][0], (steps[i][2] - y - steps[i][1]) / u)
            for i in order:
                side = (-1, 1)[i]
                fx, fy = fpos[i]
                bend = facing                                               # a knee bends the way it walks: from the side forwards; from the front towards us
                fr = 1 - w_ * (turn if back or KNEE['towards'] else 1.0)   # (and from behind away), so there it sits on the line from hip to foot
                if not KNEE['towards']:                                     # the self-test's old knees: sideways from the front, flipping at half stride
                    bend = facing if w_ > 0.5 else side * sg_
                if crouch:                                                  # bent knees: forward in a side view, towards us from the front, eased in over the first unit
                    fr *= 1 - turn * C.clamp(crouch / KNEE['ease'])
                hip_, ank_ = (side * hx * tc * C.mix(1.0, K.get('track', 1.0) if steps is not None else 0.3, w_), hy + crouch), (fx, fy - fh + 2)
                knee_ = _leg(ctx, hip_, ank_, K['leg'][0], K['leg'][1], bend, K['limb'], limbc, jointc, front=fr)
                if _KNEES is not None:
                    _KNEES.append((i,) + tuple(ctx.user_to_device(*p_) for p_ in (hip_, knee_, ank_)))
                look.block(ctx, lambda: C.rrect(ctx, fx - fw / 2 + facing * 3 * max(w_, turn) - (fw * 0.12 * turn if facing < 0 else 0), fy - fh, fw * (1 + 0.12 * turn), fh, fh * 0.45), darkc, shadow=False)
            mark('feet', 0, 0)
        elif kind == 'wheel':
            wr = K['wheel']
            ang = (dist or 0.0) / u / wr
            look.block(ctx, lambda: ctx.arc(0, -wr, wr, 0, C.TAU), darkc)
            look.block(ctx, lambda: ctx.arc(0, -wr, wr * 0.66, 0, C.TAU), limbc, shadow=False)
            with C.at(ctx, 0, -wr, rot=ang):
                for q in range(5):
                    qa = q * C.TAU / 5
                    look.ink(ctx, lambda: (ctx.move_to(0, 0), ctx.line_to(wr * 0.6 * math.cos(qa), wr * 0.6 * math.sin(qa))), lw=3.5)
                C.circle(ctx, wr * 0.82, 0, 3.2, S_.col('accent'))          # the valve: one mark that shows the turn
            mark('feet', 0, 0)
        elif kind == 'rover':
            wr = K['wheel']
            ang = (dist or 0.0) / u / wr
            look.block(ctx, lambda: C.rrect(ctx, -72, -2 * wr - 8, 144, 2 * wr + 8, wr + 4), darkc)
            per = 16.0                                                       # tread lugs travel with the ground
            off = ((dist or 0.0) / u) % per
            for j in range(-5, 5):
                lx = j * per + off
                if -56 < lx < 56:
                    look.ink(ctx, lambda: (ctx.move_to(-lx, -2 * wr - 8), ctx.line_to(-lx, -2 * wr - 3)), lw=3)
                    look.ink(ctx, lambda: (ctx.move_to(lx, 0), ctx.line_to(lx, -5)), lw=3)
            for wx in K['wheels']:
                look.block(ctx, lambda: ctx.arc(wx, -wr - 4, wr, 0, C.TAU), limbc, shadow=False)
                with C.at(ctx, wx, -wr - 4, rot=ang):
                    for q in range(3):
                        qa = q * C.TAU / 3
                        look.ink(ctx, lambda: (ctx.move_to(0, 0), ctx.line_to(wr * 0.8 * math.cos(qa), wr * 0.8 * math.sin(qa))), lw=3)
                C.circle(ctx, wx, -wr - 4, wr * 0.28, jointc)
            mark('feet', 0, 0)
        else:                                                                # drone: the thruster's glow reaches down
            mark('feet', dx, 0)

        with C.at(ctx, dx, 0):
            piv = K['hip'][1] if kind in WALKERS else dict(drone=-124, wheel=-30).get(kind, -40)
            ctx.translate(0, piv + crouch); ctx.rotate(tilt); ctx.translate(0, -piv + (drop if kind != 'drone' else 54 * rest - alt / u))
            if state == 'charging':
                C.group(ctx, lambda: _cable(ctx, kind, darkc, jointc, 54 * rest if kind == 'drone' else drop), sk)
            hcx, hcy, hw_, hh_ = K['head']
            sxx, syy = K['sho']
            syy -= 10 * shrug                                               # a shrug lifts the shoulders
            L1, L2 = K['arm']
            hands = {}

            arms = {}
            fores = {}                                                      # how much of each forearm the turn leaves on the screen (1 drawn flat)
            gbend = {}                                                      # grip=: the wrist bend that squares a hand to its bar (ease, radians)
            later = [] if both is not None and HOLD['defer'] else None      # both=: fingers drawn after the thing held in both hands

            def calc_arm(key, side):
                sh, el = P[key]
                kt = 0.0                                                    # how far the arm is on a target (aim, reach, grip): then a held thing keeps its length
                l1 = l2 = 1.0                                               # how much of each part is seen (elbow='down' swings it back)
                if K.get('hang'):                                           # long arms hang close to the body, not out like a scarecrow's
                    hk = max(0.0, 1 - abs(sh) / 40.0)
                    sh, el = sh - K['hang'] * hk, el - 4 * hk
                nm, nk = live
                if nm == 'wave' and key == 'r':
                    el += nk * 26 * math.sin(_rad(C.TAU * 1.6, loop) * t)
                elif nm == 'type':
                    el += nk * 7 * math.sin(_rad(C.TAU * 3.1, loop) * t + (0 if key == 'l' else 2.1))
                elif nm in ('idle', None):
                    sh += 1.5 * math.sin(t * _rad(1.1, loop) + seed + side)
                if moving and kind in WALKERS:                              # seen from the side, the arms swing with the stride
                    sh += turn * walk * 20 * side * facing * math.sin(C.TAU * dist / u / K['stride'])
                if jointed:                                                 # an android's elbow: within its limit, forwards from the side
                    el = C.clamp(C.mix(el, abs(el), fold), -ELBOW, ELBOW)
                rf = side * sg_ * (1 - turn) + facing * turn                 # turned, a raised arm reaches forward
                tg = (reach or {}).get(key)
                rk = reach_k
                ag = (aim or {}).get(key) if aim_k > 0 else None
                if ag is not None:                                           # pointing: the forearm and the finger run on to the thing
                    f = rf if abs(rf) > 0.3 else (0.3 if rf >= 0 else -0.3)
                    a_, b_ = _aim_angles(ctx.device_to_user(*m0.transform_point(*ag)), side * sxx * tc, syy, f, L1, L2, K['limb'] * (2.3 if jointed else 1.2))
                    kk = C.smooth(aim_k)
                    kt = kk
                    sh, el, rf = C.mix(sh, a_, kk), C.mix(el, b_, kk), C.mix(rf, f, kk)
                elif tg is not None and rk > 0:
                    tgu = ctx.device_to_user(*m0.transform_point(*tg))
                    f = rf if abs(rf) > 0.3 else (0.3 if rf >= 0 else -0.3)
                    kk = C.smooth(rk)
                    kt = kk
                    if (elbow.get(key) if isinstance(elbow, dict) else elbow) == 'down':
                        a_, b_, k1, k2 = _reach_down(tgu, side * sxx * tc, syy, f, L1, L2, K['limb'] * 0.9, ELBOW)
                        l1, l2 = C.mix(1.0, k1, kk), C.mix(1.0, k2, kk)
                    else:
                        a_, b_ = _reach_angles(tgu, side * sxx * tc, syy, f, L1, L2, K['limb'] * 0.9, fold if jointed else 0.0)
                    sh, el, rf = C.mix(sh, a_, kk), C.mix(el, b_, kk), C.mix(rf, f, kk)
                elif (grip or {}).get(key) is not None and rk > 0:              # a hand on a bar: its grip point on it, the hand square across it
                    gx_, gy_, gang = grip[key]
                    G = ctx.device_to_user(*m0.transform_point(gx_, gy_))
                    hd = math.atan2(*reversed(ctx.device_to_user_distance(*m0.transform_distance(math.cos(gang - math.pi / 2), math.sin(gang - math.pi / 2)))))
                    f = rf if abs(rf) > 0.3 else (0.3 if rf >= 0 else -0.3)
                    if GRIPF['come_round']:                                  # turned, an arm drawn too foreshortened to reach its bar comes round enough to
                        R_ = 0.95 * (L1 + L2 + K['limb'] * (GRIP_AT if (tools.get(key) or K.get('hand', 'claw')) == 'hand' else 0.62))
                        dy_ = G[1] - syy
                        need = abs(G[0] - side * sxx * tc) / math.sqrt(R_ * R_ - dy_ * dy_) if R_ > abs(dy_) + 1e-6 else 1.0
                        if need > abs(f):
                            f = math.copysign(min(1.0, need), f)
                    kk = C.smooth(rk)
                    kt = kk
                    down = (elbow.get(key) if isinstance(elbow, dict) else elbow) == 'down'

                    def solve(pt, tip_, dn):
                        if dn:
                            return _reach_down(pt, side * sxx * tc, syy, f, L1, L2, tip_, ELBOW)
                        return _reach_angles(pt, side * sxx * tc, syy, f, L1, L2, tip_, fold if jointed else 0.0) + (1.0, 1.0)
                    if (tools.get(key) or K.get('hand', 'claw')) == 'hand':
                        best = None
                        for dn in ((True, False) if down else (False,)):     # elbow down if the wrist can square the hand from there, else out
                            W_ = (G[0] - GRIP_AT * K['limb'] * math.cos(hd), G[1] - GRIP_AT * K['limb'] * math.sin(hd))
                            for _ in range(12):                             # the wrist bends the hand square to the bar, within WRIST
                                sol = solve(W_, 0.0, dn)
                                p_ = arm_points(side * sxx * tc, syy, f, sol[0], sol[1], L1 * sol[2], L2 * sol[3])
                                fa = math.atan2(p_[2][1] - p_[1][1], p_[2][0] - p_[1][0])
                                need = _wrap(hd - fa)
                                cl = C.clamp(need, -math.radians(WRIST), math.radians(WRIST))
                                W_ = C.mix(W_[0], G[0] - GRIP_AT * K['limb'] * math.cos(fa + cl), 0.6), C.mix(W_[1], G[1] - GRIP_AT * K['limb'] * math.sin(fa + cl), 0.6)    # damped: near the shoulder it would swing to and fro
                            miss_ = math.dist((p_[2][0] + GRIP_AT * K['limb'] * math.cos(fa + cl), p_[2][1] + GRIP_AT * K['limb'] * math.sin(fa + cl)), G)
                            if best is None or miss_ < best[0] - 0.5:
                                best = (miss_, sol, cl)
                        a_, b_, k1, k2 = best[1]
                        gbend[key] = (kk, best[2])
                    else:                                                   # a claw clamps it between its fingers
                        a_, b_, k1, k2 = solve(G, K['limb'] * 0.62, down)
                    l1, l2 = C.mix(1.0, k1, kk), C.mix(1.0, k2, kk)
                    sh, el, rf = C.mix(sh, a_, kk), C.mix(el, b_, kk), C.mix(rf, f, kk)
                pts = arm_points(side * sxx * tc, syy, rf, sh, el, L1 * l1, L2 * l2)
                a_ = math.atan2(pts[2][1] - pts[1][1], pts[2][0] - pts[1][0])
                arms[key] = pts
                fores[key] = C.mix(math.hypot(pts[2][0] - pts[1][0], pts[2][1] - pts[1][1]) / max(L2 * l2, 1e-9), 1.0, kt)
                hands[key] = (pts[2][0] + K['limb'] * 0.9 * math.cos(a_), pts[2][1] + K['limb'] * 0.9 * math.sin(a_))

            def hand_bend(key, side):
                """radians a jointed hand turns at its wrist: wrist=, eased off by aim=, squared to a bar by grip="""
                wb = (wrist.get(key, 0.0) if isinstance(wrist, dict) else (wrist or 0.0))
                if (aim or {}).get(key) is not None:
                    wb *= 1 - C.smooth(aim_k)
                sg = 1.0 if (side * sg_ * (1 - turn) + facing * turn) >= 0 else -1.0
                bend = -sg * math.radians(C.clamp(wb, -WRIST, WRIST))
                if key in gbend:
                    bend = C.mix(bend, gbend[key][1], gbend[key][0])
                return bend

            def draw_arm(key, side, defer=None):
                tl = tools.get(key) or K.get('hand', 'claw')
                m_ = ctx.get_matrix()
                lvl = math.atan2(m0.yx, m0.xx) - math.atan2(m_.yx, m_.xx)   # what turns a thing here back level
                hv = bend = None
                lat_ = 1.0
                if tl == 'hand':
                    hv = hand.get(key) if isinstance(hand, dict) else hand
                    own = hv is not None
                    hv = hand_of(hv) if hv is not None else P.get('h' + key) or tuple(C.mix(p, q, C.clamp(P['claw'])) for p, q in zip(HANDS['fist'], HANDS['open']))
                    if (aim or {}).get(key) is not None and not own:              # pointing, unless the hand was given (a held scanner aims)
                        hv = tuple(C.mix(p, q, C.smooth(aim_k)) for p, q in zip(hv, HANDS['point']))
                    (ex_, ey_), (wx_, wy_) = arms[key][1], arms[key][2]
                    bend = hand_bend(key, side)
                    ha_ = math.atan2(wy_ - ey_, wx_ - ex_) + bend
                    med = -1.0 if wx_ > 0 else 1.0                          # the thumb faces the body's middle, or forwards seen from the side
                    px_, py_ = med * (1 - turn) + facing * turn, -0.5
                    lat_ = C.clamp(2.5 * (-math.sin(ha_) * px_ + math.cos(ha_) * py_) / math.hypot(px_, py_), -1, 1)
                info = {}
                cb = None
                hf = (held or {}).get(key)
                if hf is not None and hv is not None:
                    def cb(dp, da, dsz, dh):
                        ctx.save(); ctx.set_matrix(m0)
                        gx_, gy_ = inv0.transform_point(*dp)
                        vx_, vy_ = inv0.transform_distance(math.cos(da), math.sin(da))
                        hx_, hy_ = inv0.transform_distance(math.cos(dh), math.sin(dh))
                        ba = math.atan2(vy_, vx_)
                        if math.cos(ba - math.atan2(hy_, hx_) - math.pi / 2) < 0:    # the bar's + end: the hand's way turned a quarter clockwise
                            ba += math.pi
                        kf = fores.get(key, 1.0)
                        if HELDF['fore'] and back and kf < 0.999:       # from behind, pointed away from us it is as short along the hand as the forearm is
                            ah_ = math.atan2(hy_, hx_)
                            ctx.translate(gx_, gy_); ctx.rotate(ah_); ctx.scale(max(kf, HELDF['least']), 1.0); ctx.rotate(-ah_); ctx.translate(-gx_, -gy_)
                        hf(ctx, gx_, gy_, ba, abs(inv0.transform_distance(dsz, 0)[0]) or dsz)
                        ctx.restore()
                tip = _arm(ctx, arms[key], K['limb'], limbc, jointc, P['claw'], tl, t, seed + (3 if key == 'l' else 0), tool_k, lvl,
                           hand=hv, bend=bend or 0.0, lat=lat_, grip=cb, info=info, floor_dev=m0.transform_point(x, y)[1] if tl in GEAR else None,
                           later=defer if (grip or {}).get(key) is not None else None)
                mark('hand_' + key, *hands[key])
                mark('tool_' + key, *tip)
                mark('sho_' + key, *arms[key][0])
                mark('elbow_' + key, *arms[key][1])
                mark('wrist_' + key, *arms[key][2])
                if info:
                    for nm_ in ('grip', 'palm', 'tip'):
                        anchors[nm_ + '_' + key] = inv0.transform_point(*info[nm_])
                    vx_, vy_ = inv0.transform_distance(math.cos(info['dir']), math.sin(info['dir']))
                    anchors['dir_' + key] = math.atan2(vy_, vx_)

            calc_arm('l', -1); calc_arm('r', 1)

            def claw_pt(key):
                """where a claw closes, from the solved arm"""
                (ex_, ey_), (wx_, wy_) = arms[key][1], arms[key][2]
                a_ = math.atan2(wy_ - ey_, wx_ - ex_)
                return inv.transform_point(*ctx.user_to_device(wx_ + K['limb'] * 0.62 * math.cos(a_), wy_ + K['limb'] * 0.62 * math.sin(a_)))

            def grip_pt(key, side):
                """where a thing held in this hand runs through it, before the arm is drawn: a jointed hand's grip, a claw's point"""
                if (tools.get(key) or K.get('hand', 'claw')) != 'hand':
                    return claw_pt(key)
                (ex_, ey_), (wx_, wy_) = arms[key][1], arms[key][2]
                ha_ = math.atan2(wy_ - ey_, wx_ - ex_) + hand_bend(key, side)
                return inv.transform_point(*ctx.user_to_device(wx_ + K['limb'] * GRIP_AT * math.cos(ha_), wy_ + K['limb'] * GRIP_AT * math.sin(ha_)))

            def arms_and_things(sel, things, behind):
                """the near arms in sel and, with things, what they hold: palms, the thing, then fingers (a thing's `under`
                part, its near side, first); from behind (the hands at work on its far side) the arms, then the thing"""
                if things and hold and not behind:                           # under the claws, so they are seen holding it
                    hold(ctx, (hands['l'][0] + hands['r'][0]) / 2, (hands['l'][1] + hands['r'][1]) / 2)
                if things and both is not None:
                    under = getattr(both, 'under', None)
                    handed = [(tools.get(k_) or K.get('hand', 'claw')) == 'hand' for k_ in ('l', 'r')]
                    if behind:
                        for key, side in sel:
                            draw_arm(key, side)
                        gl_, gr_ = anchors.get('grip_l') or claw_pt('l'), anchors.get('grip_r') or claw_pt('r')
                        ctx.save(); ctx.set_matrix(m0)
                        if under is not None:
                            under(ctx, gl_, gr_, K['limb'] * u)
                        both(ctx, gl_, gr_, K['limb'] * u)
                        ctx.restore()
                        return
                    if under is not None:
                        gl_, gr_ = grip_pt('l', -1), grip_pt('r', 1)
                        ctx.save(); ctx.set_matrix(m0)
                        under(ctx, gl_, gr_, K['limb'] * u)
                        ctx.restore()
                    if not any(handed):                                      # claws close over it: it goes under them
                        gl_, gr_ = claw_pt('l'), claw_pt('r')
                        ctx.save(); ctx.set_matrix(m0)
                        both(ctx, gl_, gr_, K['limb'] * u)
                        ctx.restore()
                    for key, side in sel:
                        draw_arm(key, side, later)
                    if any(handed):
                        gl_, gr_ = anchors.get('grip_l') or claw_pt('l'), anchors.get('grip_r') or claw_pt('r')
                        ctx.save(); ctx.set_matrix(m0)
                        both(ctx, gl_, gr_, K['limb'] * u)
                        ctx.restore()
                    for fn_ in later or ():
                        fn_()
                else:
                    for key, side in sel:
                        draw_arm(key, side)
                    if things and hold and behind:                           # from behind it hides the claws on its far side
                        hold(ctx, (hands['l'][0] + hands['r'][0]) / 2, (hands['l'][1] + hands['r'][1]) / 2)

            if turn > 0.5:                                                   # the far arm, behind the body
                draw_arm('l' if facing < 0 else 'r', facing)
            near = [(key, side) for key, side in (('l', -1), ('r', 1)) if not (turn > 0.5 and side == facing)]
            ahead = set()                                                    # from behind, arms at work in front of it go behind the body, with what they hold
            if back and BACK['ahead']:
                if both is not None or hold:
                    ahead = {'l', 'r'}
                else:
                    ahead = {k_ for k_ in ('l', 'r') if ((reach or {}).get(k_) is not None or (grip or {}).get(k_) is not None) and reach_k > 0
                             or (held or {}).get(k_) is not None or (aim or {}).get(k_) is not None and aim_k > 0}
            if ahead:
                arms_and_things([kv for kv in near if kv[0] in ahead], True, True)
            # --- body
            if kind == 'desk':
                look.block(ctx, lambda: C.rrect(ctx, -10, -134, 20, 16, 4), jointc, shadow=False)
                with C.at(ctx, 0, 0, sx=1 - 0.22 * turn, sy=1.0):             # a box is less deep than it is wide
                    look.block(ctx, lambda: C.rrect(ctx, -50, -124, 100, 78, 14), bodyc)
                    _side_plane(ctx, lambda: C.rrect(ctx, -50, -124, 100, 78, 14), 0, 50, bodyc, turn, dfac, 0.78)
                def fd():
                    if panel:
                        look.block(ctx, lambda: C.rrect(ctx, -30, -92, 60, 30, 7), C.shade(bodyc, 0.3), shadow=False)
                        for i, cn in enumerate(('accent', 'secondary', 'paper')):
                            C.circle(ctx, -17 + i * 17, -77, 5, S_.col(cn))
                    if rivets:
                        _rivets(ctx, [(-41, -115), (41, -115), (-41, -55), (41, -55)], jointc)
                details(42, fd, lambda: _back_plate(ctx, 0, -86, 56, 46, bodyc, jointc, 3, rivets and [(-41, -115), (41, -115), (-41, -55), (41, -55)]))
                head = lambda: C.rrect(ctx, -46, -198, 92, 68, 16)
                top = (0, -198)
            elif kind == 'android':
                look.block(ctx, lambda: C.rrect(ctx, -6, -172, 12, 12, 3), jointc, shadow=False)
                look.block(ctx, lambda: C.rrect(ctx, -21, -112, 42, 20, 9), limbc, shadow=False)
                with C.at(ctx, 0, 0, sx=1 - 0.28 * turn, sy=1.0):             # a chest is narrower seen from the side
                    look.block(ctx, lambda: (ctx.move_to(-28, -166), ctx.line_to(28, -166), ctx.curve_to(36, -166, 36, -158, 34, -150),
                                             ctx.line_to(22, -108), ctx.line_to(-22, -108), ctx.line_to(-34, -150),
                                             ctx.curve_to(-36, -158, -36, -166, -28, -166), ctx.close_path()), bodyc)
                    _side_plane(ctx, lambda: (ctx.move_to(-28, -166), ctx.line_to(28, -166), ctx.curve_to(36, -166, 36, -158, 34, -150),
                                              ctx.line_to(22, -108), ctx.line_to(-22, -108), ctx.line_to(-34, -150),
                                              ctx.curve_to(-36, -158, -36, -166, -28, -166), ctx.close_path()), 0, 36, bodyc, turn, dfac, 0.72)
                def fd():
                    if panel:
                        look.block(ctx, lambda: ctx.arc(0, -146, 8, 0, C.TAU), C.shade(bodyc, 0.3), shadow=False)
                        C.circle(ctx, 0, -146, 3.6, S_.col('accent'))
                    if rivets:
                        _rivets(ctx, [(-14, -118), (14, -118)], jointc, 1.8)

                def bd():                                           # a spine down the back, a vent each side of it
                    look.block(ctx, lambda: C.rrect(ctx, -4.5, -163, 9, 52, 4.5), jointc, shadow=False)
                    for sgn in (-1, 1):
                        for j in range(3):
                            look.ink(ctx, lambda: (ctx.move_to(sgn * 12, -152 + j * 8), ctx.line_to(sgn * 22, -152 + j * 8)), lw=2.5, col=C.shade(bodyc, -0.3))
                details(28, fd, bd)
                head = lambda: C.rrect(ctx, -27, -203, 54, 40, 15)
                top = (0, -203)
            elif kind == 'chat':
                look.block(ctx, lambda: C.rrect(ctx, -64, -180, 128, 152, 58), bodyc)
                def fd():
                    if panel:
                        for i in (-1, 0, 1):
                            C.circle(ctx, i * 14, -50, 4, C.shade(bodyc, 0.35))
                details(64, fd, lambda: _back_plate(ctx, 0, -110, 64, 58, bodyc, jointc, 4, rivets and [(-26, -132), (26, -132)]))
                head = None
                top = (0, -180)
            elif kind == 'drone':
                g_ = 0.5 + 0.12 * math.sin(t * _rad(5.3, loop) + seed) + 0.08 * math.sin(t * _rad(8.1, loop))
                glowc = S_.col('accent')
                C.group(ctx, lambda: (ctx.new_path(), C.poly(ctx, [(-15, -62), (15, -62), (26, -14), (-26, -14)]), C.fill(ctx, glowc)), (0.3 * g_ + 0.1) * (1 - rest))
                C.group(ctx, lambda: (ctx.new_path(), C.poly(ctx, [(-9, -62), (9, -62), (12, -32), (-12, -32)]), C.fill(ctx, C.shade(glowc, 0.5))), (0.5 * g_ + 0.3) * (1 - rest))
                look.block(ctx, lambda: (ctx.move_to(-16, -74), ctx.line_to(16, -74), ctx.line_to(21, -58), ctx.line_to(-21, -58), ctx.close_path()), jointc, shadow=False)
                mark('belly', 0, -58)
                pod = lambda sgn: look.block(ctx, lambda: C.rrect(ctx, sgn * 66 * tc - sg_ * ts * turn * 26 - 13, -138, 26, 34, 9), limbc, shadow=False)
                for sgn in (-1, 1):
                    if not (turn > 0.5 and sgn == -facing):
                        pod(sgn)
                look.block(ctx, lambda: ctx.arc(0, -124, 58, 0, C.TAU), bodyc)
                if turn > 0.5:                                           # the near pod comes round to the front
                    pod(-facing)
                def fd():
                    if panel:
                        look.ink(ctx, lambda: ctx.arc(0, -124, 58, math.pi * 0.2, math.pi * 0.8), lw=3, col=C.shade(bodyc, -0.25))
                    if rivets:
                        _rivets(ctx, [(-30, -80), (30, -80), (0, -73)], jointc)
                details(58, fd, lambda: _back_plate(ctx, 0, -124, 52, 44, bodyc, jointc, 3, rivets and [(-30, -80), (30, -80)]))
                head = None
                top = (0, -182)
            elif kind == 'wheel':
                look.block(ctx, lambda: _cap(ctx, 0, -30, 0, -70, 12), limbc, shadow=False)       # the fork, from the axle up
                look.block(ctx, lambda: ctx.arc(0, -30, 8, 0, C.TAU), jointc, shadow=False)
                look.block(ctx, lambda: C.rrect(ctx, -8, -132, 16, 12, 3), jointc, shadow=False)
                look.block(ctx, lambda: (ctx.move_to(-30, -124), ctx.line_to(30, -124), ctx.curve_to(46, -124, 46, -100, 40, -86),
                                         ctx.curve_to(34, -70, 18, -64, 0, -64), ctx.curve_to(-18, -64, -34, -70, -40, -86),
                                         ctx.curve_to(-46, -100, -46, -124, -30, -124), ctx.close_path()), bodyc)
                def fd():
                    if panel:
                        look.block(ctx, lambda: C.rrect(ctx, -20, -112, 40, 10, 5), C.shade(bodyc, 0.3), shadow=False)
                        C.circle(ctx, -10, -92, 4, S_.col('accent')); C.circle(ctx, 4, -92, 4, S_.col('secondary'))
                    if rivets:
                        _rivets(ctx, [(-32, -116), (32, -116)], jointc)
                details(40, fd, lambda: _back_plate(ctx, 0, -97, 46, 34, bodyc, jointc, 3, rivets and [(-32, -116), (32, -116)]))
                head = lambda: C.rrect(ctx, -44, -192, 88, 62, 30)
                top = (0, -192)
            else:                                                            # rover
                look.block(ctx, lambda: C.rrect(ctx, -7, -132, 14, 32, 3), jointc, shadow=False)
                look.block(ctx, lambda: (ctx.move_to(-52, -42), ctx.line_to(52, -42), ctx.line_to(38, -100), ctx.curve_to(36, -108, 30, -108, 26, -108),
                                         ctx.line_to(-26, -108), ctx.curve_to(-30, -108, -36, -108, -38, -100), ctx.close_path()), bodyc)
                _side_plane(ctx, lambda: (ctx.move_to(-52, -42), ctx.line_to(52, -42), ctx.line_to(38, -100), ctx.curve_to(36, -108, 30, -108, 26, -108),
                                          ctx.line_to(-26, -108), ctx.curve_to(-30, -108, -36, -108, -38, -100), ctx.close_path()), 0, 52, bodyc, turn, dfac, 0.7)
                def fd():
                    if panel:
                        look.block(ctx, lambda: C.rrect(ctx, -22, -92, 44, 12, 6), C.shade(bodyc, 0.3), shadow=False)
                        look.block(ctx, lambda: C.rrect(ctx, -22, -72, 44, 12, 6), C.shade(bodyc, 0.3), shadow=False)
                        C.circle(ctx, 14, -86, 3.4, S_.col('accent'))
                    if rivets:
                        _rivets(ctx, [(-42, -50), (42, -50)], jointc)
                details(40, fd, lambda: _back_plate(ctx, 0, -76, 52, 36, bodyc, jointc, 3, rivets and [(-42, -50), (42, -50)]))
                head = lambda: C.rrect(ctx, -48, -196, 96, 66, 18)
                top = (0, -196)

            # --- head (turns a little on its neck) and face
            ha = math.radians(P['head'] + 18 * nod * hts * (-1 if hback else 1))    # a nod tips the head in a side view, slides the face in a front view
            with C.at(ctx, hcx, hcy + hh_ * 0.8 + 6 * shrug + 5 * nod * (1 - hturn), rot=ha):
                oy = -hh_ * 0.8 - hcy
                with C.at(ctx, 0, oy):
                    if head and hstyle == 'crest':                      # the antenna stands on the crown
                        top = (0, _head(ctx, hstyle, hcx, hcy, hw_, hh_)[1] + 3)
                    if antenna:
                        ax = 0 if kind != 'chat' else 22
                        droop = sk if state else 0.0
                        sway = 3 * math.sin(t * _rad(1.3, loop) + seed) * (1 - droop) + 11 * droop
                        tip = top[1] - 16 + 9 * droop
                        look.ink(ctx, lambda: (ctx.move_to(ax, top[1] + 4), ctx.curve_to(ax, top[1] - 8, ax + sway * 0.4, top[1] - 13, ax + sway, tip)), lw=4, col=_stalk(limbc))
                        look.block(ctx, lambda: ctx.arc(ax + sway, tip - 3, 5.5, 0, C.TAU), C.mixc(S_.col('accent'), trimc, 0.6 * droop), shadow=False)
                    headc = C.shade(bodyc, 0.12) if kind != 'android' else bodyc
                    if head:
                        top = (0, _draw_head(ctx, hstyle, hcx, hcy, hw_, hh_, hturn, hfacing, headc,
                                             jointc, _pal(led, None, screen)[0], droop=sk if state else 0.0, back=hback))
                    fw_ = hw_ * (1 - 0.4 * hturn)
                    nd = nod * (1 - hturn)
                    fx_, fy_ = hcx + hts * ((hw_ - fw_) * 0.5 + hw_ * 0.06 * hturn), hcy + hh_ * 0.24 * nd
                    if not hback:
                        if head and hstyle in ('visor', 'crest') and hturn > 0 and WRAP['on']:     # a round head: the face rides round with the band
                            fx_, fw_ = _round_face(hstyle, hcx, hw_, hturn, hfacing)
                        screen_face(ctx, fx_, fy_, fw_, hh_ * (1 - 0.2 * abs(nd)), expr, t, seed, look_at, talk, expr_mix, screen=screen, led=led, loop=loop)
                    else:                                                       # from behind: the face goes round the far side, the head's back shows
                        kf = C.smooth(C.clamp((1.0 - hturn) / BACK['fade']))
                        bx_, bw_ = fx_, fw_
                        fw_ = hw_ * 0.6
                        fx_ = hcx - hfacing * ((hw_ - fw_) * 0.5 + hw_ * 0.06)    # where it was side on
                        if head and hstyle in ('visor', 'crest') and WRAP['on']:
                            fx_, fw_ = _round_face(hstyle, hcx, hw_, 1.0, -hfacing)
                        if kf < 1:
                            C.group(ctx, lambda: screen_face(ctx, fx_, fy_, fw_, hh_ * (1 - 0.2 * abs(nd)), expr, t, seed, look_at, talk, expr_mix, screen=screen, led=led, loop=loop), 1 - kf)
                        if kf > 0 and head:
                            C.group(ctx, lambda: _back_plate(ctx, bx_, hcy + hh_ * 0.05, bw_ * 0.62, hh_ * 0.52, headc, jointc, 2), kf)
                    mark('head', hcx, hcy)
                    mark('face', fx_, fy_)
                    mark('top', top[0], top[1])

            # --- arms, always from the shoulder joint on the body
            arms_and_things([kv for kv in near if kv[0] not in ahead], not ahead, False)
            if state == 'damaged':
                smoke(ctx, top[0] + 14, top[1] + 6, 46, t, seed, sk)
                sparks(ctx, -sxx, syy, 30, t, seed, sk)
                sparks(ctx, hcx + hw_ * 0.5, hcy + hh_ * 0.7, 22, t + 0.37, seed + 5, sk)
            elif state == 'charging':
                bx_, by_ = BADGE[kind]
                C.group(ctx, lambda: battery(ctx, bx_, by_, 40 if kind != 'android' else 26, t=t + seed), sk)
            elif state == 'sleep':
                smoke(ctx, hcx + hw_ * 0.45, top[1] + 4, 34, t * 0.6, seed, sk, col='soft', n=3)
    C.log_box(ctx, x - 0.42 * s, y - s * 1.1, 0.84 * s, s * 1.1, 'robot ' + kind)
    return anchors


def travel(t, t0, t1, x0, x1, settle=0.35):
    """a robot going from x0 to x1 between t0 and t1: {'x': ..., 'dist': ..., 'walk': ..., 'facing': ...}. Draw it at
    x and pass the rest on: robot(ctx, m['x'], y, s, kind, dist=m['dist'], walk=m['walk'], facing=m['facing']).
    The speed eases in and out, and the stride (walk 0..1) eases in over `settle` seconds and out again, so a walker
    starts from standing and ends standing with its feet under it."""
    k = C.inout(C.lin(t, t0, t1))
    settle = min(settle, (t1 - t0) / 2)
    w = C.smooth(C.lin(t, t0, t0 + settle)) * (1 - C.smooth(C.lin(t, t1 - settle, t1)))
    return dict(x=C.mix(x0, x1, k), dist=(x1 - x0) * k, walk=w, facing=1 if x1 >= x0 else -1)


def walk_to(kind, s, t, t0, t1, x0, x1, turn=0.0):
    """a walker going from standing at x0 to standing at x1 on planned footfalls: {'x', 'dist', 'walk', 'facing',
    'steps'} to pass on as robot(ctx, m['x'], y, s, kind, dist=m['dist'], walk=m['walk'], facing=m['facing'],
    steps=m['steps'], turn=turn). Every foot is put down once and stays there until it is lifted again, from the
    first step to the last (on the way they fall near one line, as a walk does; the last steps open to standing width), and the walk ends with the feet under the body (travel() blends the stride instead)."""
    K, u = KINDS[kind], s / 200.0
    h = K['hip'][0] * u * math.cos(C.clamp(turn) * math.pi / 2)
    D = x1 - x0
    M = max(1, int(round(abs(D) / (K['stride'] * u / 2))))
    tc = min(0.35, (t1 - t0) * 0.2)                 # the opening step and the closing step are taken standing
    k = C.inout(C.lin(t, t0 + 0.7 * tc, t1 - tc))
    lead = 1 if D >= 0 else 0                       # the foot on the side it is going to steps first
    out = []
    for i in (0, 1):
        side = (-1, 1)[i]
        pos, lift = x0 + side * h, 0.0
        mine = [j for j in range(-1, M + 1) if (j % 2 == 1) == (i == lead)]
        for j in mine:
            to = x0 + D * C.clamp((j + 1.5) / M) + side * h * (1.0 if j == mine[-1] or M < 3 else K.get('track', 1.0))   # on the way the feet fall near one line, as in gait()
            v = C.lin(t, t0, t0 + tc) if j < 0 else C.lin(t, t1 - tc, t1) if j == M else C.lin(k, (j + 0.1) / M, (j + 0.9) / M)
            if v >= 1:
                pos = to
                continue
            if v > 0:
                pos, lift = C.mix(pos, to, C.smooth(v)), max(9.0, K['stride'] * 0.14) * u * math.sin(math.pi * v) ** 2
            break
        out.append((pos, lift))
    w = C.smooth(C.lin(t, t0, t0 + tc)) * (1 - C.smooth(C.lin(t, t1 - tc, t1)))
    return dict(x=C.mix(x0, x1, k), dist=D * k, walk=w, facing=1 if D >= 0 else -1, steps=out)


def check_walk_to():
    """planned footfalls: a foot on the ground does not move, one foot is always down, no leg is overstretched, and it ends standing"""
    worst, air, far = 0.0, 0, 0.0
    for kind in WALKERS:
        for x0, x1 in ((200.0, 900.0), (900.0, 260.0), (300.0, 420.0), (300.0, 330.0)):
            s = 240.0
            K, u = KINDS[kind], s / 200.0
            dur = 1.0 + abs(x1 - x0) / (1.1 * s)
            prev, N = None, int(dur * 240)
            for f in range(N + 1):
                m = walk_to(kind, s, f / 240.0, 0.0, dur, x0, x1)
                st = m['steps']
                air += st[0][1] > 0 and st[1][1] > 0
                hipw = K['hip'][0] * u
                far = max(far, max(math.hypot(p - m['x'] - sd * hipw * C.mix(1.0, K.get('track', 1.0), m['walk']), (-K['hip'][1] - K['foot'][1] + 2) * u - lf) / ((K['leg'][0] + K['leg'][1]) * u) for (p, lf), sd in zip(st, (-1, 1))))
                if prev:
                    for a, b in zip(prev, st):
                        if a[1] == 0 and b[1] == 0:
                            worst = max(worst, abs(a[0] - b[0]))
                prev = st
            end = walk_to(kind, s, dur, 0.0, dur, x0, x1)
            worst = max(worst, abs(end['steps'][0][0] - (x1 - K['hip'][0] * u)), abs(end['steps'][1][0] - (x1 + K['hip'][0] * u)), end['walk'])
    return worst < 0.01 and air == 0 and far <= 1.0, 'walk_to: planted feet move %.4f px, both feet in the air on %d frames, longest leg %.2f of its length, ends standing' % (worst, air, far)


ROUTE = dict(depth=0.3, corner=0.32, ramp=0.55, spin=1.7, step=0.3)    # floor squash on screen, corner radius (of s), seconds to full speed, fastest heading change (rad/s), a standing step (s)
ROUTE_SPEED = dict(desk=0.85, android=0.95, chat=0.8, rover=1.1, wheel=1.25, drone=1.3)       # cruising speed in heights a second
_ROUTES = {}


def _route_table(kind, s, pts, speed, depth, corner, spin):
    """a route on the floor sampled every 2 px of floor: arc length, floor point, heading, speed, time"""
    key = (kind, s, tuple(pts), speed, depth, corner, spin)
    if key in _ROUTES:
        return _ROUTES[key]
    P = [(float(px), float(py) / depth) for px, py in pts]          # floor: x across, z towards us (screen y = z * depth)
    P = [p for i, p in enumerate(P) if i == 0 or math.dist(p, P[i - 1]) > 1e-6]
    if len(P) < 2:
        P = P + [(P[0][0] + 1e-3, P[0][1])]
    r = corner * s
    dense = [P[0]]
    for i in range(1, len(P) - 1):                                  # each corner is rounded: a quadratic curve that cuts it
        a, b, c = P[i - 1], P[i], P[i + 1]
        la, lc = math.dist(a, b), math.dist(b, c)
        cut = min(r, 0.45 * la, 0.45 * lc)
        q0 = (b[0] + (a[0] - b[0]) * cut / la, b[1] + (a[1] - b[1]) * cut / la)
        q2 = (b[0] + (c[0] - b[0]) * cut / lc, b[1] + (c[1] - b[1]) * cut / lc)
        for j in range(17):
            v = j / 16
            dense.append(((1 - v) ** 2 * q0[0] + 2 * v * (1 - v) * b[0] + v * v * q2[0], (1 - v) ** 2 * q0[1] + 2 * v * (1 - v) * b[1] + v * v * q2[1]))
    dense.append(P[-1])
    cum = [0.0]
    for i in range(1, len(dense)):
        cum.append(cum[-1] + math.dist(dense[i], dense[i - 1]))
    L = cum[-1]
    n = max(2, int(math.ceil(L / 2.0)))
    ds = L / n
    pt, j = [], 0
    for i in range(n + 1):                                          # the same path, evenly spaced
        a_ = i * ds
        while j < len(cum) - 2 and cum[j + 1] < a_:
            j += 1
        k = 0.0 if cum[j + 1] - cum[j] < 1e-9 else C.clamp((a_ - cum[j]) / (cum[j + 1] - cum[j]))
        pt.append((C.mix(dense[j][0], dense[j + 1][0], k), C.mix(dense[j][1], dense[j + 1][1], k)))
    hd = []
    w = max(1, int(round(0.015 * s / ds)))
    for i in range(n + 1):                                          # the heading over a few samples, so the curve's facets do not show
        a, b = pt[max(0, i - w)], pt[min(n, i + w)]
        hd.append(math.atan2(b[1] - a[1], b[0] - a[0]))
    vmax = speed * s
    acc = vmax / ROUTE['ramp']
    v = []
    for i in range(n + 1):                                          # into a bend no faster than the heading may turn
        i0, i1 = max(0, i - 4 * w), min(n, i + 4 * w)
        k = abs(_wrap(hd[i1] - hd[i0])) / max((i1 - i0) * ds, 1e-9)
        v.append(min(vmax, spin / k) if k > 1e-9 else vmax)
    v[0] = v[-1] = 0.0
    for i in range(1, n + 1):
        v[i] = min(v[i], math.sqrt(v[i - 1] ** 2 + 2 * acc * ds))
    for i in range(n - 1, -1, -1):
        v[i] = min(v[i], math.sqrt(v[i + 1] ** 2 + 2 * acc * ds))
    T = [0.0]
    for i in range(n):
        T.append(T[-1] + 2 * ds / max(v[i] + v[i + 1], 1e-6))
    fc, last = [], 1 if math.cos(hd[0]) >= 0 else -1                # facing: by the way it goes across, kept while it goes straight at us
    for h in hd:
        if abs(math.cos(h)) > 0.02:
            last = 1 if math.cos(h) > 0 else -1
        fc.append(last)
    tab = dict(pt=pt, hd=hd, v=v, T=T, ds=ds, L=L, n=n, vmax=vmax, fc=fc)
    if len(_ROUTES) > 64:
        _ROUTES.clear()
    _ROUTES[key] = tab
    return tab


def _route_at(tab, a):
    """floor point, heading, speed and facing at arc length a along a route table"""
    n, ds = tab['n'], tab['ds']
    f = C.clamp(a / ds, 0, n)
    i = min(int(f), n - 1)
    k = f - i
    p, q = tab['pt'][i], tab['pt'][i + 1]
    h = tab['hd'][i] + _wrap(tab['hd'][i + 1] - tab['hd'][i]) * k
    return (C.mix(p[0], q[0], k), C.mix(p[1], q[1], k)), h, C.mix(tab['v'][i], tab['v'][i + 1], k), tab['fc'][i if k < 0.5 else i + 1]


def _route_s(tab, t):
    """arc length along a route table t seconds after it set off"""
    T = tab['T']
    if t <= 0:
        return 0.0
    if t >= T[-1]:
        return tab['L']
    lo, hi = 0, len(T) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if T[mid] <= t:
            lo = mid
        else:
            hi = mid
    k = (t - T[lo]) / max(T[hi] - T[lo], 1e-12)
    return (lo + k) * tab['ds']


def route(kind, s, t, t0, pts, speed=None, depth=None, corner=None, spin=None, settle=True, back=True, horizon=None, vanish=None):
    """a robot going along a path of floor points [(x, y), ...] (screen positions of the ground under it): it sets off
    from standing, slows into each corner (the corners are rounded and its heading turns no faster than `spin`), and
    stops with a settle (it tips on past the stop and rocks back). Returns {'x', 'y', 's', 'dist', 'walk', 'facing',
    'turn', 'lean', 'crouch', 'steps', 'speed', 'heading', 'end'}: draw robot(ctx, m['x'], m['y'], m['s'], kind, dist=m['dist'],
    walk=m['walk'], facing=m['facing'], turn=m['turn'], lean=m['lean'], crouch=m['crouch'], steps=m['steps']).
    Walkers put each foot down on the floor beside the path and it stays there until it is lifted again; going
    across it is seen from the side, coming at us from the front, going away from behind (turn 1..2; back=False:
    from the side, as before). Rollers and drones lean into their speed. depth: how much a step towards us moves
    down the screen. horizon: the screen y of the horizon, for a floor in perspective: s is its height at the path's
    first point, it shrinks towards the horizon (m['s']), and its steps and speed are the same on the floor, so they
    shorten on the screen as it goes away; vanish: the x the floor's lines run to (default the frame's middle)"""
    if horizon is not None:
        return _route_far(kind, s, t, t0, pts, speed, depth, corner, spin, settle, back, horizon, vanish)
    K, u = KINDS[kind], s / 200.0
    depth = ROUTE['depth'] if depth is None else depth
    tab = _route_table(kind, s, pts, ROUTE_SPEED[kind] if speed is None else speed, depth, ROUTE['corner'] if corner is None else corner,
                       ROUTE['spin'] if spin is None else spin)
    walker = kind in WALKERS
    tc = ROUTE['step'] if walker else 0.0
    tb0 = t0 + 0.7 * tc                                              # a walker takes its first step standing, then sets off
    tb1 = tb0 + tab['T'][-1]
    sfn = lambda tt: _route_s(tab, tt - tb0)
    a = sfn(t)
    (fx, fz), h, v, fcg = _route_at(tab, a)
    across, towards = math.cos(h), math.sin(h)
    if back:                                                         # 0 coming at us, 1 across, 2 going away
        turn = C.clamp(abs(math.atan2(across, towards)) / (math.pi / 2), 0.0, 2.0)
    else:
        turn = C.clamp(abs(math.atan2(across, towards)) / (math.pi / 2)) if towards > 0 else 1.0
    side_on = min(turn, 2.0 - turn)
    out = dict(x=fx, y=fz * depth, s=s, dist=a, facing=fcg, turn=turn, speed=v, end=tb1 + tc, lean=0.0, crouch=0.0, heading=h)
    if settle:
        d = lag(sfn, t, freq=1.5, damp=0.25, settle=3.0, step=1 / 90.0) - a      # the top runs on past a stop, then rocks back
        g = math.tanh(d / (0.035 * s))
        out['lean'] = 0.1 * g * fcg * min(turn, 1.0)               # seen from the side (or from behind, a wobble) it tips; from the front a walker dips
        out['crouch'] = 5.0 * abs(g) * (1 - side_on) if walker else 0.0
    if not walker:
        out['walk'] = v / tab['vmax']
        out['steps'] = None
        return out
    out['walk'] = C.smooth(C.lin(t, t0, t0 + tc)) * (1 - C.smooth(C.lin(t, tb1, tb1 + tc)))
    hw, L = K['hip'][0] * u, tab['L']
    M = max(1, int(round(L / (K['stride'] * u / 2))))
    lead = 1 if math.cos(tab['hd'][0]) >= 0 else 0
    lift_h = max(9.0, K['stride'] * 0.14) * u

    def foot_at(a_, side, wide):
        (px, pz), hh, _, _ = _route_at(tab, a_)
        nx, nz = math.sin(hh), -math.cos(hh)                         # the floor's normal to the way it goes (+: its right when coming at us)
        o = side * hw * (1.0 if wide else K.get('track', 1.0))
        return (px + nx * o, (pz + nz * o) * depth)

    steps = []
    for i in (0, 1):
        side = (-1, 1)[i]
        pos, lift = foot_at(0.0, side, True), 0.0
        mine = [j for j in range(-1, M + 1) if (j % 2 == 1) == (i == lead)]
        for j in mine:
            to = foot_at(L * C.clamp((j + 1.5) / M), side, j == mine[-1] or M < 3)
            w = C.lin(t, t0, t0 + tc) if j < 0 else C.lin(t, tb1, tb1 + tc) if j == M else C.lin(a, L * (j + 0.1) / M, L * (j + 0.9) / M)
            if w >= 1:
                pos = to
                continue
            if w > 0:
                k = C.smooth(w)
                pos, lift = (C.mix(pos[0], to[0], k), C.mix(pos[1], to[1], k)), lift_h * math.sin(math.pi * w) ** 2
                nx, nz = math.sin(h), -math.cos(h)                   # a swing that would cut across the other leg goes round it
                lat = ((pos[0] - fx) * nx + (pos[1] / depth - fz) * nz) * side
                push = max(0.0, 0.3 * hw - lat) * math.sin(math.pi * w)
                pos = (pos[0] + nx * side * push, pos[1] + nz * side * push * depth)
            break
        steps.append((pos[0], lift, pos[1]))
    out['steps'] = steps
    return out


def _floor_map(horizon, y0, vanish):
    """(to the floor, to the screen) for a floor in perspective seen with its horizon at screen y `horizon`: a screen
    point maps to the flat floor that route() walks (a point on row y0 stays where it is, rows further up stretch
    away), and a floor point maps back to the screen with its scale (1 on row y0, 0 at the horizon)"""
    d0 = y0 - horizon
    if d0 <= 0:
        raise ValueError('route: the path must start below the horizon')

    def to_floor(px, py):
        k = (py - horizon) / d0
        if k <= 0.02:
            raise ValueError('route: every point of the path must be below the horizon')
        return vanish + (px - vanish) / k, y0 + d0 * (1.0 - 1.0 / k)

    def to_screen(fx, fy):
        k = 1.0 / max(1.0 - (fy - y0) / d0, 1e-6)
        return vanish + (fx - vanish) * k, horizon + d0 * k, k
    return to_floor, to_screen


def _route_far(kind, s, t, t0, pts, speed, depth, corner, spin, settle, back, horizon, vanish):
    """route() on a floor in perspective: the path is laid on the flat floor, walked there, and seen back on the
    screen, each point at its own scale"""
    to_floor, to_screen = _floor_map(horizon, pts[0][1], C.W / 2.0 if vanish is None else vanish)
    m = route(kind, s, t, t0, [to_floor(px, py) for px, py in pts], speed, depth, corner, spin, settle, back)
    x, y, k = to_screen(m['x'], m['y'])
    m.update(x=x, y=y, s=s * k, dist=m['dist'] * k, scale=k)       # a wheel rolls by the floor it covers, at its size here
    if m['steps']:
        st = []
        for fx, lift, fy in m['steps']:
            sx, sy, kf = to_screen(fx, fy)
            st.append((sx, lift * kf, sy))
        m['steps'] = st
    return m


def _route_measure(fn, t0, t1, s, kind, fps=240):
    """measures of a route over time: (planted-foot slide px, frames with both feet up, longest leg share, fastest
    turn change per 1/30 s, frames with a foot on the wrong side of the way)"""
    K, u = KINDS[kind], s / 200.0
    slide, air, far, dturn, cross = 0.0, 0, 0.0, 0.0, 0
    prev, down = None, [None, None]
    n = int((t1 - t0) * fps)
    for f in range(n + 1):
        m = fn(t0 + f / fps)
        st = m['steps']
        if st:
            air += st[0][1] > 0 and st[1][1] > 0
            for p_, sd in zip(st, (-1, 1)):
                off = math.hypot(p_[0] - m['x'], (p_[2] - m['y']) / ROUTE['depth'])
                lat = ((p_[0] - m['x']) * math.sin(m['heading']) - (p_[2] - m['y']) / ROUTE['depth'] * math.cos(m['heading'])) * sd
                cross += lat < -0.25 * K['hip'][0] * u and min(m['turn'], 2 - m['turn']) < 0.75   # a foot on the wrong side of the way, seen: the legs cross
                far = max(far, math.hypot(max(0.0, off - K['hip'][0] * u), (-K['hip'][1] - K['foot'][1] + 2) * u - p_[1]) / ((K['leg'][0] + K['leg'][1]) * u))
        if st:                                                       # how far each foot has gone since it was put down
            for i, p_ in enumerate(st):
                down[i] = (down[i] or p_) if p_[1] == 0 else None
                if down[i]:
                    slide = max(slide, math.hypot(p_[0] - down[i][0], p_[2] - down[i][2]))
        if prev:
            if f % (fps // 30) == 0:
                dturn = max(dturn, abs(m['turn'] - prev30['turn']))
        if f % (fps // 30) == 0:
            prev30 = m
        prev = m
    return slide, air, far, dturn, cross


def _corner_speeds(tab, pts):
    """the slowest speed (share of cruising) near each corner of a route table"""
    out = []
    for cx, cy in pts[1:-1]:
        i = min(range(tab['n'] + 1), key=lambda i: math.dist(tab['pt'][i], (cx, cy / ROUTE['depth'])))
        out.append(min(tab['v'][max(0, i - 40):i + 41]) / tab['vmax'])
    return out


def check_gear():
    """tools in a hand: the can hangs plumb at every hand angle, a broom with a floor touches it, water never falls
    through the floor, and the scanner's lens, the wrench's jaw and the tablet sit ahead of the fist or along it, as
    drawn. Self-test: an unplumbed can, a broom that does not slide, and a hand turned the wrong way are caught."""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    plumb, touch, below, behind = 0.0, 0.0, 0.0, 0.0
    bad_plumb, bad_touch, bad_ahead = 0.0, 0.0, 1e9
    for ang in range(-180, 180, 15):
        a = math.radians(ang)
        for flip in (1, -1):
            ctx.identity_matrix(); ctx.scale(flip, 1.0)
            inf = {}
            gear(ctx, 'can', 400 * flip, 300, a, 20, t=0.7, k=0.0, info=inf)
            plumb = max(plumb, inf['plumb'])
            inf = {}
            gear(ctx, 'can', 400 * flip, 300, a, 20, t=0.7, k=1.0, floor=420, info=inf)
            below = max(below, inf.get('drop_bottom', 0.0) - 420)
            inf = {}
            gear(ctx, 'can', 400 * flip, 300, a, 20, t=0.7, k=0.0, info=inf, plumb=False)
            bad_plumb = max(bad_plumb, inf['plumb'])
            if math.sin(a) > 0.5:                                    # a broom held with its head below the fist slides down to the floor
                inf = {}
                gear(ctx, 'broom', 400 * flip, 200, a, 20, t=0.0, k=0.0, floor=330, info=inf)
                touch = max(touch, abs(inf['tip'][1] - 330))
                inf = {}
                gear(ctx, 'broom', 400 * flip, 200, a, 20, t=0.0, k=0.0, info=inf)
                bad_touch = max(bad_touch, abs(inf['tip'][1] - 330))
            for nm in ('scanner', 'tablet'):
                inf = {}
                gear(ctx, nm, 400 * flip, 300, a, 20, t=0.0, k=0.0, info=inf)
                behind = min(behind, inf['ahead']) if behind else inf['ahead']
    ctx.identity_matrix()
    an = robot(ctx, 300, 500, 300, 'android', pose=blend_pose('idle', dict(POSES['idle'], r=(36, 12)), 1.0), hand={'r': 'grip'}, held={'r': lambda c, x, y, ang, sz: None})
    got = []
    robot(ctx, 300, 500, 300, 'android', pose=blend_pose('idle', dict(POSES['idle'], r=(36, 12)), 1.0), hand={'r': 'grip'}, held={'r': lambda c, x, y, ang, sz: got.append(ang)})
    turn_ok = abs(math.degrees(_wrap(got[0] - math.pi / 2 - an['dir_r']))) < 0.01      # the hand points along the grip's angle - 90 degrees

    def ahead(ang):
        inf = {}
        gear(ctx, 'scanner', 400, 300, ang, 20, info=inf)
        return ((inf['tip'][0] - 400) * math.cos(an['dir_r']) + (inf['tip'][1] - 300) * math.sin(an['dir_r'])) / 20
    good_ahead, bad_ahead = ahead(got[0]), ahead(got[0] + math.pi)                    # the lens ahead of the real hand; the bar the other way round: behind
    turn_ok = turn_ok and good_ahead > 1.0
    self_ok = bad_plumb > 5 and bad_touch > 5 and bad_ahead < 0
    ok = plumb < 0.01 and touch < 0.01 and below <= 0.01 and behind > 1.0 and turn_ok and self_ok
    return ok, ('gear: the can hangs plumb at 48 hand angles (%.4f deg off), a broom touches the floor (%.4f px), water stops at the floor '
                '(%.2f px past it), the scanner lens and the tablet sit %.1f hand widths ahead of the fist at least, a held tool gets the '
                'hand\'s angle %s; self-test: unplumbed %.0f deg, a broom that does not slide misses by %.0f px, a bar turned round puts '
                'the lens %.1f widths behind, caught %s') % (plumb, touch, below, behind, 'yes (lens %.1f ahead)' % good_ahead if turn_ok else 'no', bad_plumb, bad_touch, -bad_ahead, self_ok)


def check_route():
    """a route with corners: planted feet never slide (walkers), one foot is always down, no leg overstretches, the body
    turns no faster than a third of a second for a quarter turn, the legs never cross, it slows into the corners (the
    sharper the slower) and cruises on the straights, and it stops with a settle that dies away. Self-test: feet
    carried along with the body, swapped feet, a heading that snaps at the corners and no turn limit are caught."""
    path = [(200, 700), (900, 700), (900, 1000), (400, 1060), (400, 760)]
    worst = dict(slide=0.0, air=0, far=0.0, dturn=0.0, cross=0, corner=0.0, order=0, top=0.0, rest=0.0, rock=0.0, moved=0.0)
    for kind in ('android', 'desk', 'chat', 'rover', 'wheel', 'drone'):
        s = 200.0
        end = route(kind, s, 0.0, 0.0, path)['end']
        sl, air, far, dturn, cr = _route_measure(lambda tt: route(kind, s, tt, 0.0, path), 0.0, end, s, kind)
        worst['slide'], worst['air'], worst['far'], worst['cross'] = max(worst['slide'], sl), worst['air'] + air, max(worst['far'], far), worst['cross'] + cr
        worst['dturn'] = max(worst['dturn'], dturn)
        tab = _route_table(kind, s, path, ROUTE_SPEED[kind], ROUTE['depth'], ROUTE['corner'], ROUTE['spin'])
        vc = _corner_speeds(tab, path)
        worst['corner'] = max(worst['corner'], max(vc))
        worst['order'] += not (vc[2] < vc[0] < vc[1])                # the sharper the corner, the slower: 158, 90, then 68 degrees
        worst['top'] = max(worst['top'], max(tab['v']) / tab['vmax'])
        ms = [route(kind, s, end + f / 30, 0.0, path) for f in range(0, 75)]
        worst['rock'] = max(worst['rock'], max(abs(m['lean']) for m in ms[:30]))
        worst['rest'] = max(worst['rest'], abs(ms[-1]['lean']))
        worst['moved'] = max(worst['moved'], max(math.hypot(m['x'] - ms[0]['x'], m['y'] - ms[0]['y']) for m in ms))
    # self-test 1: feet carried with the body slide
    glued = lambda tt: dict(route('android', 200.0, tt, 0.0, path), steps=[(route('android', 200.0, tt, 0.0, path)['x'] + d, 0.0, route('android', 200.0, tt, 0.0, path)['y']) for d in (-15, 15)])
    sl_bad = _route_measure(glued, 1.0, 1.5, 200.0, 'android')[0]
    # self-test 2: no rounding and no turn limit: the heading snaps at a corner
    snap = _route_measure(lambda tt: route('rover', 200.0, tt, 0.0, path, corner=0.0, spin=1e9), 0.0, 6.0, 200.0, 'rover')[3]
    at_us = [(200, 700), (200, 1000)]                                # coming at us: the legs are seen apart
    swapped = _route_measure(lambda tt: dict(route('android', 200.0, tt, 0.0, at_us), steps=route('android', 200.0, tt, 0.0, at_us)['steps'][::-1]), 0.0, 3.0, 200.0, 'android')[4]
    flat = max(_corner_speeds(_route_table('rover', 200.0, path, ROUTE_SPEED['rover'], ROUTE['depth'], ROUTE['corner'], 1e9), path))
    self_ok = sl_bad > 0.5 and snap > 0.11 and flat > 0.9 and swapped > 0
    ok = (worst['slide'] < 1e-6 and worst['air'] == 0 and worst['far'] <= 1.0 and worst['cross'] == 0 and worst['dturn'] <= 0.11 and worst['corner'] <= 0.9 and worst['order'] == 0
          and worst['top'] >= 0.97 and worst['rock'] >= 0.01 and worst['rest'] < 0.002 and worst['moved'] < 1e-9 and self_ok)
    return ok, ('route: planted feet slide %.4f px, both feet up on %d frames, longest leg %.2f of its length (limit 1), legs crossed on %d frames, the turn moves at most '
                '%.3f per frame at 30 fps (limit 0.11), corners taken at %.2f of cruising speed at most (limit 0.9), a sharper corner slower '
                '(%d kinds out of order), cruising reached (%.2f), it rocks %.3f rad past the stop and is still within 2.5 s (%.4f), not a pixel '
                'of drift (%.1e); self-test: feet carried along slide %.1f px, a snapped corner turns %.2f a frame, no turn limit takes corners '
                'at %.2f, swapped feet cross on %d frames, caught %s') % (worst['slide'], worst['air'], worst['far'], worst['cross'], worst['dturn'], worst['corner'], worst['order'], worst['top'],
                                         worst['rock'], worst['rest'], worst['moved'], sl_bad, snap, flat, swapped, self_ok)


def look_to(frm, target, reach=400.0):
    """the look_at= that points a face at `frm` (its 'head' anchor, or any x, y) towards `target`: (-1..1, -1..1),
    full sideways from `reach` pixels away"""
    dx, dy = target[0] - frm[0], target[1] - frm[1]
    d = max(math.hypot(dx, dy), 1e-6)
    m = min(1.0, d / reach) / d
    return dx * m, dy * m


def boot_at(t, t0, dur=1.8, then='neutral', pose='idle'):
    """a robot switching on at t0: {'expr_mix': ..., 'pose': ...} to pass as robot(..., **boot_at(t, t0)). The dark
    screen opens on 'loading', then on `then`, and the slumped body straightens into `pose`; every step is eased."""
    em = expr_at([(t0 - 1e6, 'offline'), (t0 + 0.15 * dur, 'loading'), (t0 + 0.72 * dur, then)], t)
    k = C.inout(C.lin(t, t0 + 0.5 * dur, t0 + 0.92 * dur))
    return dict(expr_mix=em, pose=dict(blend_pose('slump', pose, k), live=(pose, k)))


def shutdown_at(t, t0, dur=1.3, frm='neutral', pose='idle'):
    """a robot switching off at t0, the reverse of boot_at(): the face goes sleepy, the body slumps, the screen
    shuts to a dot; pass as robot(..., **shutdown_at(t, t0))"""
    em = expr_at([(t0 - 1e6, frm), (t0 + 0.2 * dur, 'sleepy'), (t0 + 0.8 * dur, 'offline')], t)
    k = C.inout(C.lin(t, t0 + 0.1 * dur, t0 + 0.85 * dur))
    return dict(expr_mix=em, pose=dict(blend_pose(pose, 'slump', k), live=(pose, 1 - k)))


def crate(ctx, x, y, w=54, col='accent', handle=False):
    """a small box a robot can carry; x, y is its centre. handle: a grip on top for a robot arm (w * 0.5 above y)"""
    if handle:
        look.block(ctx, lambda: C.rrect(ctx, x - w * 0.13, y - w * 0.5, w * 0.26, w * 0.2, 3), C.shade(look.S().col(col), -0.25), shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - w * 0.36, w, w * 0.72, 5), col, shadow=False)
    look.ink(ctx, lambda: (ctx.move_to(x - w / 2, y - w * 0.1), ctx.line_to(x + w / 2, y - w * 0.1)), lw=3)


def lineup(ctx, x, y, s, kinds=('chat', 'drone', 'wheel', 'desk', 'rover', 'android'), gap=1.0, **kw):
    """the family side by side at their relative sizes (s = the android's height); returns their x positions"""
    xs = []
    for i, k in enumerate(kinds):
        xs.append(x + i * gap * s * 0.72)
        robot(ctx, xs[-1], y, s * KINDS[k]['rel'], kind=k, seed=i, **kw)
    return xs


# ---------- checks ----------
def check_feet(step=1.5):
    """a planted foot must not slide: its screen x may not change while it is on the ground"""
    worst = 0.0
    for kind in WALKERS:
        s = 240.0
        last = None
        d = 0.0
        while d < 900:
            f = feet(kind, 100 + d, s, d)
            if last:
                for (x0, l0), (x1, l1) in zip(last, f):
                    if l0 == 0 and l1 == 0:
                        worst = max(worst, abs(x1 - x0))
            last = f
            d += step
        a, b = feet(kind, 0, s, 0), feet(kind, 0, s, KINDS[kind]['stride'] * s / 200)
        loop = max(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(a, b))
        worst = max(worst, loop)
    return worst < 0.5, 'planted feet: worst slide %.4f px over 900 px of walking, cycle loops (limit 0.5)' % worst


def check_wheels():
    """a wheel's rim must travel exactly the distance covered"""
    s = 240.0
    r = KINDS['rover']['wheel'] * s / 200
    worst = max(abs(wheel_angle('rover', s, d) * r - d) for d in range(0, 2000, 37))
    return worst < 0.01, 'rover wheels: rim travel equals distance (worst %.5f px)' % worst


def check_joints():
    """every arm part keeps its length in every pose and blend: joints cannot open"""
    worst = 0.0
    names = [n for n in POSES]
    for kind, K in KINDS.items():
        L1, L2 = K['arm']
        for a in names:
            for b in names:
                for k in (0, 0.33, 0.5, 1):
                    P = blend_pose(a, b, k)
                    for key, side in (('l', -1), ('r', 1)):
                        sh, el, wr = arm_points(side * K['sho'][0], K['sho'][1], side, P[key][0], P[key][1], L1, L2)
                        worst = max(worst, abs(math.dist(sh, el) - L1), abs(math.dist(el, wr) - L2))
    return worst < 1e-6, 'arm joints: gap %.2g units over every pose and blend, 5 kinds' % worst


def check_hover():
    """a hovering bot drifts sideways only, and slowly"""
    v = max(abs(hover(t / 30 + 1 / 30)[0] - hover(t / 30)[0]) * 30 for t in range(900))
    return v < 14, 'hover: sideways drift only, at most %.1f units/s' % v


CHECKS = [check_feet, check_wheels, check_joints, check_hover]


# ---------- the industrial arm ----------
ARM = dict(base=(0, -46), L=(84, 74), wrist=26)         # design units: the arm at full stretch stands 230 high


def arm_solve(x, y, s, target, wrist_angle=math.pi / 2, elbow=1):
    """the joints of a robot arm based at x, y that puts its gripper on `target`: (shoulder, elbow, wrist, grip).
    If the target is out of reach the arm stretches towards it and the grip stops short: always draw what it
    holds at the returned grip point, never at the target. elbow: 1 or -1, the side the elbow bends to (1 = up
    for work on the right of the base, -1 for work on the left); keep it for a whole move, a flip is a jump."""
    u = s / 200.0
    L1, L2, L3 = ARM['L'][0] * u, ARM['L'][1] * u, ARM['wrist'] * u
    sx, sy = x + ARM['base'][0] * u, y + ARM['base'][1] * u
    wx, wy = target[0] - L3 * math.cos(wrist_angle), target[1] - L3 * math.sin(wrist_angle)
    dx, dy = wx - sx, wy - sy
    d = math.hypot(dx, dy)
    lo, hi = abs(L1 - L2) + 1e-3, L1 + L2 - 1e-3
    if d < 1e-6:
        dx, dy, d = 0.0, -1.0, 1.0
    dd = min(max(d, lo), hi)
    wx, wy = sx + dx / d * dd, sy + dy / d * dd
    a = math.atan2(wy - sy, wx - sx)
    ca = C.clamp((L1 * L1 + dd * dd - L2 * L2) / (2 * L1 * dd), -1, 1)
    ea = a - elbow * math.acos(ca)
    ex, ey = sx + L1 * math.cos(ea), sy + L1 * math.sin(ea)
    return (sx, sy), (ex, ey), (wx, wy), (wx + L3 * math.cos(wrist_angle), wy + L3 * math.sin(wrist_angle))


def arm_path(p0, p1, k, lift=120.0):
    """the point a gripper passes at k 0..1 on its way from p0 to p1: eased, and lifted over what lies between"""
    e = C.inout(k)
    return C.mix(p0[0], p1[0], e), C.mix(p0[1], p1[1], e) - lift * math.sin(math.pi * e)


def arm(ctx, x, y, s, target, grip=1.0, hold=None, t=0.0, wrist_angle=math.pi / 2, elbow=1, body='accent', trim='muted', shadow=True):
    """an industrial robot arm bolted down at x, y (the middle of its base on the floor); s sizes it (its shoulder
    is 0.23 s above the floor and it reaches 0.92 s from there). It puts its gripper on `target` (solved, so every
    part keeps its length); grip: 1 open .. 0 shut on the prop; hold(ctx, gx, gy) draws the prop under the
    gripper; elbow as arm_solve(). Returns the grip point: draw what it carries there."""
    S_ = look.S()
    u = s / 200.0
    bodyc, trimc = S_.col(body), S_.col(trim)
    jointc, darkc = C.shade(trimc, -0.35), _dark(trimc)
    sh, el, wr, gp = arm_solve(x, y, s, target, wrist_angle, elbow)
    if shadow:
        C.soft_shadow(ctx, x, y + 3 * u, 62 * u, 9 * u, 0.24)
    loc = lambda p: ((p[0] - x) / u, (p[1] - y) / u)
    sh, el, wr, gp_ = loc(sh), loc(el), loc(wr), loc(gp)
    with C.at(ctx, x, y, scale=u):
        look.block(ctx, lambda: C.rrect(ctx, -56, -14, 112, 14, 5), darkc)
        look.block(ctx, lambda: (ctx.move_to(-34, -14), ctx.line_to(34, -14), ctx.line_to(22, -46), ctx.line_to(-22, -46), ctx.close_path()), bodyc)
        _rivets(ctx, [(-46, -7), (46, -7), (-26, -7), (26, -7)], jointc)
        look.block(ctx, lambda: _cap(ctx, sh[0], sh[1], el[0], el[1], 26), bodyc, shadow=False)
        look.block(ctx, lambda: _cap(ctx, sh[0] + (el[0] - sh[0]) * 0.25, sh[1] + (el[1] - sh[1]) * 0.25, sh[0] + (el[0] - sh[0]) * 0.75, sh[1] + (el[1] - sh[1]) * 0.75, 9), C.shade(bodyc, 0.3), shadow=False)
        look.block(ctx, lambda: _cap(ctx, el[0], el[1], wr[0], wr[1], 20), bodyc, shadow=False)
        if hold:
            hold(ctx, gp_[0], gp_[1])
        with C.at(ctx, wr[0], wr[1], rot=wrist_angle):
            L3 = ARM['wrist']
            look.block(ctx, lambda: C.rrect(ctx, 0, -6, L3 * 0.5, 12, 3), jointc, shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, L3 * 0.42, -20, 8, 40, 3), darkc, shadow=False)
            for sgn in (-1, 1):
                off = sgn * (8 + 10 * C.clamp(grip))
                look.block(ctx, lambda: C.rrect(ctx, L3 * 0.5, off - 3.5, L3 * 0.62, 7, 3), darkc, shadow=False)
        for (jx, jy), jr in ((sh, 17), (el, 13), (wr, 10)):
            look.block(ctx, lambda: ctx.arc(jx, jy, jr, 0, C.TAU), jointc, shadow=False)
            C.circle(ctx, jx, jy, jr * 0.35, C.shade(trimc, 0.3))
    C.log_box(ctx, x - 56 * u, y - 46 * u, 112 * u, 46 * u, 'robot arm')
    return gp


# ---------- a four-legged robot pet (seen from the side) ----------
PET = dict(hip=(48, -72), leg=(38, 38), foot=(24, 10), stride=84.0, phase=(0.0, 0.5, 0.5, 0.0))   # legs: front near, front far, hind near, hind far


def _step(uu, S):
    """one foot at phase uu of a cycle S long: (x from its hip, lift). Planted it runs back at ground speed."""
    R = STANCE * S / 2
    uu %= 1.0
    if uu < STANCE:
        return R - uu * S, 0.0
    v = (uu - STANCE) / (1 - STANCE)
    m = -S * (1 - STANCE)
    h00, h10, h01, h11 = 2 * v ** 3 - 3 * v ** 2 + 1, v ** 3 - 2 * v ** 2 + v, -2 * v ** 3 + 3 * v ** 2, v ** 3 - v ** 2
    return -R * h00 + m * h10 + R * h01 + m * h11, max(9.0, S * 0.14) * math.sin(math.pi * v) ** 2


def pet_feet(x, s, dist, facing=1, walk=1.0):
    """the screen x and lift of the pet's four feet (front near, front far, hind near, hind far) after `dist` pixels"""
    u = s / 200.0
    out = []
    for i, ph in enumerate(PET['phase']):
        hx = PET['hip'][0] * (1 if i < 2 else -1) + (5 if i % 2 else -5)
        gx, gl = _step(dist * facing / u / PET['stride'] + ph, PET['stride'])
        out.append((x + facing * u * (hx + gx * walk), u * gl * walk))
    return out


def pet(ctx, x, y, s, expr='happy', t=0.0, seed=0, dist=None, walk=1.0, facing=1, sit=0.0, wag=1.0, look_at=None, talk=0.0,
        expr_mix=None, body='primary', trim='muted', screen='ink', led=None, shadow=True):
    """an original four-legged robot pet seen from the side, standing on x, y (the ground under its middle), s pixels
    to the top of its head. expr as screen_face(); dist: pixels trotted so far (diagonal pairs of feet, planted, no
    bob); sit 0..1 lowers the haunches (ease it); wag 0..1 swings the tail from side to side; facing 1 right, -1 left.
    Returns the anchors (head, top, tail, feet) in the caller's coordinates."""
    S_ = look.S()
    u = s / 200.0
    bodyc, trimc = S_.col(body), S_.col(trim)
    limbc, jointc, darkc = C.shade(trimc, 0.25), C.shade(trimc, -0.35), _dark(trimc)
    farc = C.shade(trimc, -0.12)
    inv = ctx.get_matrix(); inv.invert()
    anchors = {}

    def mark(name, px, py):
        anchors[name] = inv.transform_point(*ctx.user_to_device(px, py))

    hx0, hy0 = PET['hip']
    L1, L2 = PET['leg']
    fw, fh = PET['foot']
    w_ = walk if dist is not None else 0.0
    sit = C.clamp(sit)
    ang = 0.40 * sit                                        # the body tips back about the front hips
    if look_at is None:
        look_at = (0.4, 0.0) if dist is not None else (0.3 * math.sin(t * 0.6 + seed), 0.0)
    if shadow:
        C.soft_shadow(ctx, x, y + 3 * u, 92 * u, 9 * u, 0.24)

    def rot(px, py):                                        # a body point after the tip-back
        dx, dy = px - hx0, py - hy0
        return hx0 + dx * math.cos(ang) + dy * math.sin(ang), hy0 - dx * math.sin(ang) + dy * math.cos(ang)

    ctx.save(); ctx.translate(x, y); ctx.scale(u * (1 if facing >= 0 else -1), u)       # facing left is the mirror image
    try:
        feet_ = []
        for i, ph in enumerate(PET['phase']):
            front_, near = i < 2, i % 2 == 0
            hx = hx0 * (1 if front_ else -1) + (-5 if near else 5)
            gx, gl = _step((dist or 0.0) * facing / u / PET['stride'] + ph, PET['stride']) if dist is not None else (0.0, 0.0)
            hip = (hx, hy0) if front_ else rot(hx, hy0)
            fx = hx + gx * w_ + (0 if front_ else 16 * sit)
            feet_.append((near, hip, (fx, -gl * w_)))
        tail0 = rot(-74, -104)

        def leg(hip, foot, col):
            _leg(ctx, hip, (foot[0], foot[1] - fh + 2), L1, L2, -1, 11, col, jointc)
            look.block(ctx, lambda: C.rrect(ctx, foot[0] - fw / 2 + 3, foot[1] - fh, fw, fh, fh * 0.45), darkc, shadow=False)

        for near, hip, foot in feet_:
            if not near:
                leg(hip, foot, farc)
        sway = wag * 0.5 * math.sin(C.TAU * 1.5 * t + seed) * (0.4 + 0.6 * (expr in ('happy', 'joy', 'love', 'wink', 'proud')))
        with C.at(ctx, tail0[0], tail0[1], rot=-ang + sway * 0.6):
            look.ink(ctx, lambda: (ctx.move_to(4, 0), ctx.curve_to(-14, -6, -22, -22, -20, -40)), lw=6)
            look.block(ctx, lambda: ctx.arc(-20, -44, 7, 0, C.TAU), 'accent', shadow=False)
            mark('tail', -20, -44)
        with C.at(ctx, hx0, hy0, rot=-ang):
            with C.at(ctx, -hx0, -hy0):
                look.block(ctx, lambda: C.rrect(ctx, -78, -122, 150, 52, 24), bodyc)
                look.block(ctx, lambda: C.rrect(ctx, -34, -110, 56, 12, 6), C.shade(bodyc, 0.3), shadow=False)
                C.circle(ctx, 34, -104, 4, S_.col('accent'))
                _rivets(ctx, [(-64, -84), (58, -84)], jointc)
        for near, hip, foot in feet_:
            if near:
                leg(hip, foot, limbc)
                look.block(ctx, lambda: ctx.arc(hip[0], hip[1], 9, 0, C.TAU), jointc, shadow=False)
        # the head stays level on its neck whatever the body does
        nx, ny = 62, -116
        tilt = 0.05 * math.sin(t * 0.8 + seed) + (0.10 * sit)
        look.block(ctx, lambda: _cap(ctx, nx - 6, ny + 8, nx + 10, ny - 16, 16), jointc, shadow=False)
        with C.at(ctx, nx + 14, ny - 20, rot=-tilt):
            look.block(ctx, lambda: (ctx.move_to(-22, -40), ctx.line_to(-12, -62), ctx.line_to(2, -40), ctx.close_path()), limbc, shadow=False)      # an ear fin
            look.ink(ctx, lambda: (ctx.move_to(22, -40), ctx.curve_to(22, -52, 26, -56, 28, -60)), lw=4)
            look.block(ctx, lambda: ctx.arc(28, -63, 5, 0, C.TAU), 'accent', shadow=False)
            look.block(ctx, lambda: C.rrect(ctx, -34, -44, 84, 62, 20), C.shade(bodyc, 0.12))
            screen_face(ctx, 14, -14, 58, 40, expr, t, seed, look_at, talk, expr_mix, screen=screen, led=led)
            mark('head', 14, -14)
            mark('top', 8, -44)
        mark('feet', 0, 0)
    finally:
        ctx.restore()
    C.log_box(ctx, x - 0.55 * s, y - s, 1.1 * s, s, 'robot pet')
    return anchors


def check_pet():
    """the pet's planted feet do not slide, both ways, and its trot loops"""
    worst = 0.0
    for fc in (1, -1):
        last = None
        for i in range(600):
            d = fc * i * 1.5
            f = pet_feet(100 + d, 220, d, fc)
            if last:
                for (x0, l0), (x1, l1) in zip(last, f):
                    if l0 == 0 and l1 == 0:
                        worst = max(worst, abs(x1 - x0))
            last = f
        cyc = PET['stride'] * 220 / 200
        worst = max(worst, max(abs(a[0] - b[0]) + abs(a[1] - b[1]) for a, b in zip(pet_feet(0, 220, 0, fc), pet_feet(0, 220, fc * cyc, fc))))
    return worst < 0.5, 'pet: planted feet slide %.4f px at most, both ways, the trot loops (limit 0.5)' % worst


CHECKS += [check_pet]


# ---------- a conveyor belt ----------
BELT = dict(h=70.0, roller=11.0, lug=36.0)             # design units at s = 1: height of the top, roller radius, lug spacing


def belt_marks(w, dist, gap=BELT['lug']):
    """the x of every lug on the top of a belt w long that has run `dist`: they travel with whatever rides on it"""
    n = int(w // gap) + 2
    off = dist % gap
    return [off + i * gap for i in range(-1, n) if 0 <= off + i * gap <= w]


def conveyor(ctx, x, y, w, dist=0.0, s=1.0, body='muted', belt=None):
    """a conveyor belt standing on the floor from x to x + w, y = the floor. dist: pixels the belt has run to the
    right (negative: to the left); the rollers turn by dist / radius and the lugs travel by dist, so a thing drawn
    at x0 + dist rides without slipping. Returns the y of the top surface: stand things on it."""
    S_ = look.S()
    bodyc = S_.col(body)
    beltc = _dark(bodyc) if belt is None else S_.col(belt)
    jointc = C.shade(bodyc, -0.35)
    H_, r = BELT['h'] * s, BELT['roller'] * s
    top = y - H_
    C.soft_shadow(ctx, x + w / 2, y + 3 * s, w * 0.5, 8 * s, 0.2)
    for lx in (x + 26 * s, x + w - 26 * s):
        look.block(ctx, lambda: C.rrect(ctx, lx - 6 * s, top + r, 12 * s, H_ - r, 3 * s), jointc, shadow=False)
        look.block(ctx, lambda: C.rrect(ctx, lx - 20 * s, y - 8 * s, 40 * s, 8 * s, 3 * s), jointc, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, x, top, w, 2 * r, r), beltc)
    look.block(ctx, lambda: C.rrect(ctx, x + r * 0.9, top + r * 0.55, w - r * 1.8, r * 0.9, r * 0.45), bodyc, shadow=False)
    n = max(2, int(round(w / (70 * s))) + 1)
    for i in range(n):
        rx = x + r + (w - 2 * r) * i / (n - 1)
        look.block(ctx, lambda: ctx.arc(rx, top + r, r * 0.72, 0, C.TAU), C.shade(bodyc, 0.25), shadow=False)
        with C.at(ctx, rx, top + r, rot=dist / r):
            look.ink(ctx, lambda: (ctx.move_to(-r * 0.6, 0), ctx.line_to(r * 0.6, 0)), lw=3)
    for mx in belt_marks(w - 2 * r, dist, BELT['lug'] * s):                 # on top they run with dist, underneath against it
        look.ink(ctx, lambda: (ctx.move_to(x + r + mx, top), ctx.line_to(x + r + mx, top + 4 * s)), lw=3, col=C.shade(bodyc, 0.25))
    for mx in belt_marks(w - 2 * r, -dist, BELT['lug'] * s):
        look.ink(ctx, lambda: (ctx.move_to(x + r + mx, top + 2 * r), ctx.line_to(x + r + mx, top + 2 * r - 4 * s)), lw=3, col=C.shade(bodyc, 0.25))
    C.log_box(ctx, x, top, w, H_, 'conveyor')
    return top


def check_belt():
    """a belt's lugs travel exactly as far as the belt has run, so what rides on it does not slip"""
    worst = 0.0
    gap = BELT['lug']
    for i in range(400):
        d0, d1 = i * 1.7, i * 1.7 + 1.3
        a, b = belt_marks(600, d0), belt_marks(600, d1)
        for xa in a:
            if xa + 1.3 <= 600:
                worst = max(worst, min(abs(xb - (xa + 1.3)) for xb in b))
    return worst < 1e-6, 'conveyor: lugs travel with the belt (worst slip %.1g px), rollers turn by distance / radius' % worst


def check_travel():
    """travel() starts and ends at rest: no speed and no stride at either end, and it arrives"""
    a, a2, b, b2 = travel(1.0, 1.0, 3.0, 200, 900), travel(1.0 + 1 / 30, 1.0, 3.0, 200, 900), travel(3.0, 1.0, 3.0, 200, 900), travel(3.0 - 1 / 30, 1.0, 3.0, 200, 900)
    ok = a['walk'] == 0 and b['walk'] == 0 and abs(a2['x'] - a['x']) < 0.2 and abs(b['x'] - b2['x']) < 0.2 and b['x'] == 900 and travel(2, 1, 3, 900, 200)['facing'] == -1
    return ok, 'travel: starts and stops at rest (first and last frame move %.2f and %.2f px), stride eased in and out' % (abs(a2['x'] - a['x']), abs(b['x'] - b2['x']))


CHECKS += [check_belt, check_travel, check_walk_to, check_route, check_gear]


# ---------- many small bots ----------
_SWARM_EXPR = ('happy', 'neutral', 'joy', 'surprised', 'thinking', 'proud', 'wink', 'smug', 'loading', 'deadpan')
_SWARM_POSE = ('idle', 'idle', 'wave', 'idle', 'cheer', 'think', 'idle', 'shrug', 'point')


def swarm_plan(n, x, y, w, h, s, seed=0, kinds=('chat', 'drone', 'desk'), colors=('primary', 'secondary', 'accent', 'soft', 'paper')):
    """where and how n small bots stand in the area x, y, w, h (y = their ground lines): a list of dicts, back
    row first. No two neighbours share a look: kind, colour, expression, pose and clock all step by different
    amounts, and each bot gets its own seed (blink, drift, sway)."""
    r = C.rnd(seed * 7919 + 13)
    rows = max(1, int(round(math.sqrt(n * max(h, 1.0) * 2.2 / max(w, 1.0)))))
    cols = int(math.ceil(n / rows))
    bots = []
    o1, o2, o3, o4 = r.randrange(50), r.randrange(50), r.randrange(50), r.randrange(50)
    for i in range(n):
        row, col = divmod(i, cols)
        inrow = min(cols, n - row * cols)
        cw = w / cols
        cw = w / inrow                                     # a short last row spreads over the whole width
        bx = x + (col + 0.5 + ((0.2 if row % 2 else -0.2) if inrow == cols else 0.0) + r.uniform(-0.15, 0.15)) * cw
        by = y + (h * (row + r.uniform(-0.12, 0.12)) / max(1, rows - 1) if rows > 1 else h / 2)
        depth = (by - y) / max(h, 1.0)
        j = i + row                                        # shifts every row, so columns do not repeat either
        bots.append(dict(x=bx, y=by, s=s * (0.82 + 0.18 * depth) * r.uniform(0.94, 1.06), kind=kinds[(j * 2 + o1) % len(kinds)],
                         body=colors[(j * 3 + o2) % len(colors)] if len(colors) % 3 else colors[(j + o2) % len(colors)],
                         expr=_SWARM_EXPR[(j * 3 + o3) % len(_SWARM_EXPR)], pose=_SWARM_POSE[(j * 4 + o4) % len(_SWARM_POSE)],
                         seed=seed * 100 + i * 7 + 1, phase=(i * 0.6180339887 * 9.0 + o1) % 9.0, facing=1 if r.random() < 0.5 else -1))
    bots.sort(key=lambda b: b['y'])
    return bots


def swarm(ctx, n, x, y, w, h, s, t=0.0, seed=0, plan=None, **kw):
    """draw n small bots spread over an area, each on its own clock (t + its phase), back row first; kw as
    swarm_plan(). Pass plan= (a swarm_plan you edited) to direct single bots. Returns the plan."""
    plan = plan or swarm_plan(n, x, y, w, h, s, seed, **kw)
    for b in plan:
        robot(ctx, b['x'], b['y'], b['s'], b['kind'], b['expr'], b['pose'], t=t + b['phase'], seed=b['seed'], facing=b['facing'], body=b['body'])
    return plan


def lag(xfn, t, freq=1.0, damp=0.3, settle=6.0, step=1 / 120.0):
    """follow-through: where a hanging load is at time t when its anchor is at xfn(time). A damped swing is worked
    out from `settle` seconds before t, so the same t always gives the same answer (no state between frames)."""
    w = C.TAU * freq
    tt = t - settle
    d, v = 0.0, 0.0                                  # the load's place and speed relative to its anchor
    x0, x1 = xfn(tt - step), xfn(tt)
    for _ in range(int(round(settle / step))):
        x2 = xfn(tt + step)
        v += (-w * w * d - 2 * damp * w * v - (x2 - 2 * x1 + x0) / (step * step)) * step
        d += v * step
        x0, x1 = x1, x2
        tt += step
    return x1 + d


def swing_at(xfn, t, length, freq=1.0, damp=0.3, most=0.5):
    """the angle (radians, 0 = straight down) of a load on a cord of `length` whose anchor is at xfn(time): it lags
    behind a start, swings on past a stop and settles; never more than `most`, and with no hard stop there"""
    return most * math.tanh((lag(xfn, t, freq, damp) - xfn(t)) / length / most)


def sling(ctx, ax, ay, length, swing=0.0, load=None, w=54):
    """a load hanging on two cords from ax, ay (a drone's 'belly' anchor, a crane's hook), swung by `swing` radians
    (from swing_at()); the cords keep their length, so the load moves on an arc. load(ctx, x, y) draws it
    (default: a crate). Returns the load's centre."""
    sw = swing
    lx, ly = ax + length * math.sin(sw), ay + length * math.cos(sw)
    with C.at(ctx, lx, ly, rot=-sw):
        for sg in (-1, 1):
            look.ink(ctx, lambda: (ctx.move_to(sg * 5, -length), ctx.line_to(sg * w * 0.34, -w * 0.3)), lw=2.5)
        (load or crate)(ctx, 0, 0)
    return lx, ly


def crane_hook(ctx, x, y, drop, swing=0.0, load=None, w=54, sling_len=70.0, col='muted'):
    """a crane's cable from x, y (the trolley) down `drop` pixels to a hook block, with a load slung under it. swing
    (radians, from swing_at() of the trolley's x): the cable leans a little, the load under the hook swings fully.
    load(ctx, x, y) draws the load (default: a crate; False: an empty hook). Returns (hook point, load centre)."""
    S_ = look.S()
    c = S_.col(col)
    a = swing * 0.35
    hx, hy = x + drop * math.sin(a), y + drop * math.cos(a)
    look.ink(ctx, lambda: (ctx.move_to(x, y), ctx.line_to(hx, hy)), lw=3)
    with C.at(ctx, hx, hy, rot=-a):
        look.ink(ctx, lambda: (ctx.move_to(0, 8), ctx.line_to(0, 22), ctx.arc(-8, 22, 8, 0, math.pi * 0.9)), lw=5, col=C.shade(c, -0.35))
        look.block(ctx, lambda: C.rrect(ctx, -13, -12, 26, 22, 6), C.shade(c, 0.1), shadow=False)
        look.block(ctx, lambda: ctx.arc(0, -1, 4.5, 0, C.TAU), C.shade(c, -0.35), shadow=False)
    px, py = hx + 28 * math.sin(a), hy + 28 * math.cos(a)
    if load is False:
        return (px, py), None
    return (px, py), sling(ctx, px, py, sling_len, swing, load, w)


PAD_H = 0.11        # a landing pad's height as a share of its width


def pad(ctx, x, y, w=170.0, lit=0.0, t=0.0, col='muted'):
    """a landing pad standing on x, y, w wide: a low deck with a ring of lights (lit 0..1: they brighten as a drone
    comes in, and run round). Returns the y of its top: draw the drone on that, robot(ctx, x, top, ...)."""
    S_ = look.S()
    c = S_.col(col)
    h = w * PAD_H
    C.soft_shadow(ctx, x, y + 2, w * 0.56, h * 0.5, 0.2)
    look.block(ctx, lambda: _rpoly(ctx, [(x - w * 0.5, y), (x - w * 0.42, y - h), (x + w * 0.42, y - h), (x + w * 0.5, y)], h * 0.3), C.shade(c, -0.3))
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.44, y - h - h * 0.3, w * 0.88, h * 0.5, h * 0.22), C.shade(c, 0.2), shadow=False)
    n = 5
    for i in range(n):
        on = C.clamp(lit) * (0.55 + 0.45 * math.sin(C.TAU * (t * 0.8 - i / n)) ** 2)
        C.circle(ctx, x + (i - (n - 1) / 2) * w * 0.17, y - h * 0.45, h * 0.16, C.mixc(C.shade(c, -0.55), S_.col('accent'), on))
    return y - h - h * 0.3


def dock_at(t, t0, dur, alt0):
    """a drone coming down from alt0 to land between t0 and t0 + dur: {'alt': ..., 'land': ...} to pass on as
    robot(ctx, x, top, s, 'drone', **dock_at(...)). The descent eases in and out, the thruster shuts off and the body
    settles on its belly over the last third; the shadow grows as it comes down (robot draws that from alt)."""
    k = C.inout(C.lin(t, t0, t0 + dur * 0.8))
    return dict(alt=alt0 * (1 - k), land=C.smooth(C.lin(t, t0 + dur * 0.62, t0 + dur)))


def check_dock():
    """a docking drone starts and ends at rest, only comes down, and its shadow only grows"""
    alt0, s, dur = 300.0, 160.0, 2.4
    prev, worst, up, sh = None, 0.0, 0, 0
    N = int(dur * 60) + 20
    for f in range(-10, N):
        m = dock_at(f / 60.0, 0.0, dur, alt0)
        if prev:
            d = prev['alt'] - m['alt']
            worst = max(worst, abs(d))
            up += d < -1e-9 or m['land'] < prev['land'] - 1e-9
            sh += shadow_k(m['alt'], s) < shadow_k(prev['alt'], s) - 1e-9
        prev = m
    first = alt0 - dock_at(1 / 60.0, 0.0, dur, alt0)['alt']
    end = dock_at(dur, 0.0, dur, alt0)
    ok = up == 0 and sh == 0 and first < 0.5 and end['alt'] == 0 and end['land'] == 1 and worst < alt0 * 0.03
    return ok, 'dock: starts at rest (first frame %.2f px), never rises (%d), shadow never shrinks (%d), fastest %.1f px a frame, ends landed' % (first, up, sh, worst)


def check_tray():
    """a tray on a wrist stays level and its top stays over the wrist joint whatever the arm and the body do"""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    worst = 0.0
    for kind in KINDS:
        for pz in POSES:
            for tt in (0.0, 0.7, 1.9):
                wd = KINDS[kind]['limb'] * 1.0
                for rot in (0.0, 0.3, -0.5):
                    with C.at(ctx, 0, 0, rot=rot):
                        tip = _tool(ctx, 'tray', wd, 0.5, look.S().col('muted'), look.S().col('ink'), tt, 0, 1.0, -rot)
                        cx, cy = ctx.user_to_device(wd * 1.4 * 0.5, 0)
                    worst = max(worst, abs(tip[0] - cx), abs((cy - tip[1]) - wd * 1.4 * 0.95))
    return worst < 0.01, 'tray: its top stays straight above the wrist at every forearm angle (worst %.4f px)' % worst


def check_sling():
    """a slung load hangs straight at rest, lags behind a start, swings on past a stop and settles, without a jump"""
    xf = lambda q: travel(q, 1.0, 4.0, 200.0, 1500.0)['x']
    L = 150.0
    sw = [swing_at(xf, f / 30.0, L) for f in range(0, 331)]
    step = max(abs(a - b) for a, b in zip(sw, sw[1:]))
    ok = abs(sw[0]) < 1e-6 and abs(sw[30]) < 1e-6 and min(sw[30:75]) < -0.05 and max(sw[75:150]) > 0.05 and abs(sw[-1]) < 0.01 and max(map(abs, sw)) <= 0.5 and step < 0.08
    return ok, 'sling: straight at rest, lags a start (%.2f rad), swings forward on the stop (%.2f rad), settles (%.3f), at most %.3f rad a frame (limit 0.08)' % (min(sw[30:75]), max(sw[75:150]), abs(sw[-1]), step)


CHECKS += [check_sling, check_dock, check_tray]


def check_arm():
    """the arm's parts keep their length and the gripper is on every target it can reach"""
    worst, hit = 0.0, 0.0
    u = 300 / 200.0
    for i in range(-12, 13):
        for j in range(0, 10):
            tg = (500 + i * 30.0, 600 - j * 40.0)
            sh, el, wr, gp = arm_solve(500, 600, 300, tg, elbow=1 if i >= 0 else -1)
            worst = max(worst, abs(math.dist(sh, el) - ARM['L'][0] * u), abs(math.dist(el, wr) - ARM['L'][1] * u), abs(math.dist(wr, gp) - ARM['wrist'] * u))
            w0 = (tg[0], tg[1] - ARM['wrist'] * u)
            if abs(ARM['L'][0] - ARM['L'][1]) * u + 1 < math.dist(sh, w0) < sum(ARM['L']) * u - 1:
                hit = max(hit, math.dist(gp, tg))
    return worst < 1e-6 and hit < 1e-6, 'robot arm: parts keep their length (%.1g px), gripper on every reachable target (%.1g px)' % (worst, hit)


def check_swarm():
    """no two bots that stand next to each other look or move alike"""
    twins, close = 0, 0
    for seed in range(6):
        for n in (8, 14, 24):
            p = swarm_plan(n, 0, 0, 1600, 300, 110, seed)
            for i, a in enumerate(p):
                for b in p[i + 1:]:
                    d = math.hypot(a['x'] - b['x'], a['y'] - b['y'])
                    if d < 40:
                        close += 1
                    if d < 330 and (a['kind'], a['body'], a['expr'], a['pose']) == (b['kind'], b['body'], b['expr'], b['pose']):
                        twins += 1
                    if d < 330 and a['kind'] == b['kind'] and a['body'] == b['body'] and abs(a['phase'] - b['phase']) < 0.15:
                        twins += 1
    return twins == 0 and close == 0, 'swarm: %d twins among neighbours, %d bots on top of each other (18 plans)' % (twins, close)


def check_states():
    """a state eases in: the twitch of a damaged head, sparks and smoke never jump between two frames"""
    worst = max(abs(glitch((f + 1) / 30, sd) - glitch(f / 30, sd)) for f in range(600) for sd in range(4))
    return worst < 0.3, 'states: the glitch twitch moves at most %.2f of its swing per frame (limit 0.3)' % worst


def check_turn():
    """turn=0 is the front view unchanged; a turn to the left mirrors a turn to the right; no jump along the turn"""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    worst_m, worst_j = 0.0, 0.0
    for kind in KINDS:
        kw = dict(kind=kind, pose='cheer', t=0.0, shadow=False, antenna=False)
        if kind == 'drone':
            kw['state'] = 'sleep'                                # landed: its hover drift and lean are not part of the turn
        prev = None
        for i in range(21):
            tn = i / 20
            a = robot(ctx, 0, 0, 200, turn=tn, facing=1, **kw)
            b = robot(ctx, 0, 0, 200, turn=tn, facing=-1, **kw)
            worst_m = max(worst_m, abs(a['hand_l'][0] - a['feet'][0] + b['hand_r'][0] - b['feet'][0]), abs(a['hand_r'][0] - a['feet'][0] + b['hand_l'][0] - b['feet'][0]), abs(a['hand_l'][1] - b['hand_r'][1]))
            if prev:
                worst_j = max(worst_j, max(math.dist(a[k], prev[k]) for k in ('hand_l', 'hand_r', 'head')))
            prev = a
    return worst_m < 0.05 and worst_j < 12, 'turn: left mirrors right (%.3f px), hands move at most %.1f px per 1/20 of a turn (limit 12)' % (worst_m, worst_j)


CHECKS += [check_arm, check_swarm, check_states, check_turn]


def talk_level(track, t):
    """how far a machine's mouth is open at t (0..1) for a lip-sync track from speech.lipsync(words): pass it as
    talk= to screen_face() or robot(). Closed on m, b, p and in pauses, eased like a person's mouth."""
    from . import speech
    m = speech.mouth_at(track, t)
    return C.clamp(m['open'] * m['k'] / 0.92)


def check_talk():
    """a robot's mouth follows timed words: shut before, between and after them, open on the vowels"""
    from . import speech
    tr = speech.lipsync([('hello', 0.5, 0.9), ('robot', 1.6, 2.1)])
    lv = [talk_level(tr, f / 30) for f in range(90)]
    ok = max(lv[:12]) < 0.05 and max(lv[36:44]) < 0.1 and lv[-1] < 0.05 and max(lv[15:27]) > 0.5 and max(lv[48:63]) > 0.5 and all(0 <= v <= 1 for v in lv)
    return ok, 'talk: shut before, between and after the words (%.2f, %.2f, %.2f), open on them (%.2f, %.2f)' % (max(lv[:12]), max(lv[36:44]), lv[-1], max(lv[15:27]), max(lv[48:63]))


def check_reach():
    """a claw sent to a point arrives on it, on every kind, at reach_k = 1"""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    worst = 0.0
    for kind, K in KINDS.items():
        u = 300 / 200.0
        R_ = (K['arm'][0] + K['arm'][1]) * u
        for ang in range(-60, 121, 20):
            for rr in (0.55, 0.8, 0.95):
                a = math.radians(ang)
                tg = (500 + (K['sho'][0] * u + rr * R_ * math.cos(a)), 700 + K['sho'][1] * u - rr * R_ * math.sin(a))
                kw = dict(state='sleep') if kind == 'drone' else {}
                an = robot(ctx, 500, 700, 300, kind, 'neutral', 'idle', t=0.0, shadow=False, reach={'r': tg}, **kw)
                if kind != 'drone':
                    worst = max(worst, math.dist(an['hand_r'], tg))
    return worst < 1.5, 'reach: the claw lands on its target (worst %.2f px on 105 targets, limit 1.5)' % worst


CHECKS += [check_talk, check_reach]


def _elbow_measure(elbow, kinds=('android', 'desk', 'wheel', 'rover', 'chat'), turns=(0.0, 0.5, 1.0)):
    """measures of arms solved to points level with the shoulder or below it: (worst miss on a reachable point, px;
    most an elbow rises over the shoulder-to-wrist line, px; most a part is drawn longer than it is, share; the most
    an elbow bends, degrees; the biggest elbow jump for a 2 px step of a point that passes under the shoulder, px)"""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    s, x, y = 300.0, 500.0, 700.0
    u = s / 200.0
    miss = rise = longer = bend = jump = 0.0
    for kind in kinds:
        K = KINDS[kind]
        L1, L2 = K['arm']
        reach_ = (L1 + L2) * u
        for turn in turns:
            for key, side in (('r', 1), ('l', -1)):
                sx_ = x + side * K['sho'][0] * u * math.cos(turn * math.pi / 2)
                sy_ = y + K['sho'][1] * u
                for ang in range(0, -121, -15):                     # level, down to straight below, and on in under the body
                    for rr in (0.4, 0.6, 0.8, 0.95):
                        a = math.radians(ang)
                        tg = (sx_ + side * rr * reach_ * math.cos(a), sy_ - rr * reach_ * math.sin(a))
                        an = robot(ctx, x, y, s, kind, 'neutral', 'idle', t=0.0, shadow=False, antenna=False, turn=turn, reach={key: tg}, elbow=elbow)
                        (shx, shy), (ex, ey), (wx, wy) = an['sho_' + key], an['elbow_' + key], an['wrist_' + key]
                        near = math.sqrt(L1 * L1 + L2 * L2 + 2 * L1 * L2 * math.cos(math.radians(ELBOW))) + 2.0    # nearer, the elbow's limit stops it short
                        if rr <= 0.8 and rr * (L1 + L2) - K['limb'] * 0.9 >= near and (turn == 0.0 or side == 1):    # turned to the right, the left arm reaches round the body
                            miss = max(miss, math.dist(an['hand_' + key], tg))
                        dx, dy = wx - shx, wy - shy
                        q = C.clamp(((ex - shx) * dx + (ey - shy) * dy) / max(dx * dx + dy * dy, 1e-9))
                        rise = max(rise, (shy + q * dy) - ey)       # + : the elbow is higher on the screen than the line under it
                        longer = max(longer, math.dist((shx, shy), (ex, ey)) / (L1 * u) - 1, math.dist((ex, ey), (wx, wy)) / (L2 * u) - 1)
                        if turn == 0.0:
                            d = math.dist((shx, shy), (wx, wy)) / u
                            bend = max(bend, 180 - math.degrees(math.acos(C.clamp((L1 * L1 + L2 * L2 - d * d) / (2 * L1 * L2), -1, 1))))
        sx_, sy_ = x + K['sho'][0] * u, y + K['sho'][1] * u
        prev = None
        for i in range(-30, 31):                                    # a point passing right under the shoulder, 2 px a step
            tg = (sx_ + 2.0 * i, sy_ + 0.55 * reach_)
            an = robot(ctx, x, y, s, kind, 'neutral', 'idle', t=0.0, shadow=False, antenna=False, reach={'r': tg}, elbow=elbow)
            if prev is not None:
                jump = max(jump, math.dist(prev, an['elbow_r']))
            prev = an['elbow_r']
    return miss, rise, longer, bend, jump


def check_elbows():
    """elbow='down': an arm solved to a point at or below its shoulder keeps its elbow under the line to the wrist
    (never out like a wing), lands on the point, draws no part longer than it is, bends no elbow more than ELBOW
    (a nearer point stops it short), and moves the elbow smoothly as the point passes under the shoulder. Self-test: the 'out' solver is
    caught raising its elbow, and with no back swing the elbow is caught jumping from side to side"""
    miss, rise, longer, bend, jump = _elbow_measure('down')
    _, wing, _, _, _ = _elbow_measure(None, kinds=('android',), turns=(0.0,))
    old = REACH['back']
    REACH['back'] = 0.0
    try:
        flip = _elbow_measure('down', kinds=('android',), turns=(0.0,))[4]
    finally:
        REACH['back'] = old
    self_ok = wing > 10.0 and flip > 12.0
    ok = miss < 1.5 and rise < 0.5 and longer < 1e-6 and bend <= ELBOW + 0.5 and jump < 3.0 and self_ok
    return ok, ('elbows: down - on its point (worst %.2f px, limit 1.5), the elbow at most %.2f px over the line (limit 0.5), no part drawn '
                'longer (%.1e), elbows bend at most %.0f deg (limit %.0f), the elbow moves at most %.1f px for a 2 px step under the '
                'shoulder (limit 3); self-test: out raises it %.0f px, no back swing jumps %.0f px, caught %s') % (
        miss, rise, longer, bend, ELBOW, jump, wing, flip, self_ok)


CHECKS += [check_elbows]


def _hold2_measure(fps=30):
    """measures of things held in both hands: (worst grip miss, px; worst hand off square to its bar from the front
    and turned 0.3, degrees; the android's finger tips on the box drawn in the finger's colour, share; the broom's head
    off the floor, px; the fastest grip move a frame while sweeping, px)"""
    import cairo
    import numpy as np
    miss = off = fast = 0.0
    skew = [0.0, 0.0]
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    x, y, s = 400.0, 700.0, 300.0
    for kind in ('android', 'desk', 'rover', 'wheel', 'chat'):
        for name in HOLD2:
            for turn in ((0.0, 0.3) if kind == 'android' else (0.0,)):
                for tt in (0.0, 0.37, 0.81):
                    kw = hold2(name, x, y, s, kind=kind, t=tt, k=1.0, turn=turn)
                    got, low = [], []
                    inner = kw['both']

                    def rec(c, gl, gr, sz, inner=inner):
                        got.append((gl, gr))
                        low.append(inner(c, gl, gr, sz))
                    kw['both'] = rec
                    an = robot(ctx, x, y, s, kind, 'neutral', 'idle', t=tt, shadow=False, antenna=False, turn=turn, **kw)
                    for key, g in zip(('l', 'r'), got[0]):
                        miss = max(miss, math.dist(g, kw['grip'][key][:2]))
                        if 'dir_' + key in an:
                            skew[turn > 0] = max(skew[turn > 0], abs(math.degrees(_wrap(an['dir_' + key] - (kw['grip'][key][2] - math.pi / 2)))))
                    if name == 'broom':
                        off = max(off, abs(low[0] - y))
        prev = None
        for f in range(int(1.2 * fps) + 1):                           # a sweep: the hands ride the handle, frame by frame
            kw = hold2('broom', x, y, s, kind=kind, t=f / fps, k=1.0)
            got = []
            kw['both'] = lambda c, gl, gr, sz: got.append((gl, gr))
            robot(ctx, x, y, s, kind, 'neutral', 'idle', t=f / fps, shadow=False, antenna=False, **kw)
            if prev is not None:
                fast = max(fast, math.dist(prev[0], got[0][0]), math.dist(prev[1], got[0][1]))
            prev = got[0]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 400)
    c2 = cairo.Context(surf)
    with _plain() as st:
        kw = hold2('box', 200, 390, 380)
        an = robot(c2, 200, 390, 380, 'android', 'neutral', 'idle', t=0.0, shadow=False, antenna=False, **kw)
        limbc = C.shade(st.col('muted'), 0.25)
    surf.flush()
    a = np.frombuffer(surf.get_data(), np.uint8).reshape(400, surf.get_stride() // 4, 4)
    seen = 0
    for key in ('l', 'r'):
        px, py = (int(round(v)) for v in an['tip_' + key])
        b, g, r = (int(v) for v in a[py, px, :3])
        seen += max(abs(r - limbc[0] * 255), abs(g - limbc[1] * 255), abs(b - limbc[2] * 255)) < 40
    return miss, tuple(skew), seen / 2.0, off, fast


def check_hold2():
    """things held in both hands (hold2): each hand's grip lands on its bar or edge, the hand lies square across it
    (within WRIST), the fingers are drawn over the thing, a broom's head rests on the floor, and a sweep moves the
    hands smoothly. Self-test: the thing drawn over the fingers is caught"""
    miss, skew, seen, off, fast = _hold2_measure()
    HOLD['defer'] = False
    try:
        bad = _hold2_measure(fps=5)[2]
    finally:
        HOLD['defer'] = True
    self_ok = bad < 1.0
    ok = miss < 1.5 and skew[0] <= 5.0 and skew[1] <= WRIST + 0.5 and seen == 1.0 and off < 0.5 and fast < 12.0 and self_ok
    return ok, ('hold2: grips on their bars (worst %.2f px, limit 1.5), hands off square %.1f deg from the front (limit 5), %.1f turned 0.3 '
                '(the wrist\'s limit %.0f), the fingers over the box %s, the broom\'s head %.2f px off the floor (limit 0.5), the hands '
                'move at most %.1f px a frame sweeping (limit 12); self-test: the box drawn over the fingers shows %.0f%% of the finger '
                'tips, caught %s') % (miss, skew[0], skew[1], WRIST, 'yes' if seen == 1.0 else 'no (%.0f%%)' % (100 * seen), off, fast, 100 * bad, self_ok)


CHECKS += [check_hold2]


def _bend(a, b, c):
    """the signed turn in degrees at b on the way a -> b -> c (0: straight on; + turns clockwise on screen)"""
    v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
    return math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1]))


def _wrap(d):
    """an angle difference in radians brought into -pi..pi"""
    return (d + math.pi) % C.TAU - math.pi


def _holds(hv, wd=1.0, r=0.26):
    """do the fingers close over a bar of radius r (hand widths) at the grip point: every finger (0.42 wide) reaches
    past it and its tip comes back over it"""
    return all(max(k[0], p1[0], p2[0]) + 0.21 * wd >= (GRIP_AT + r) * wd and p2[0] <= (GRIP_AT + r) * wd for _, k, p1, p2 in _fingers(wd, hv))


def check_hands():
    """an android's elbows and wrists bend within their limits (the elbow only forwards seen from the side, in every
    pose, walking, reaching and pointing); a pointing finger runs on to its target; a held bar sits in the grip and
    turns with the wrist; a grip closes over the bar. Self-test: an over-bent elbow, a backwards elbow, a missed aim and
    an open hand are each caught."""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 64, 64))
    el_max, back, wr_max = 0.0, -1e9, 0.0
    for pz in POSES:
        for turn in (0.0, 1.0):
            for fc in (1, -1):
                for t in (0.0, 0.7):
                    for dist in (None, 37.0):
                        an = robot(ctx, 0, 0, 200, 'android', pose=pz, t=t, turn=turn, facing=fc, dist=dist, shadow=False, antenna=False)
                        for k in 'lr':
                            b = _bend(an['sho_' + k], an['elbow_' + k], an['wrist_' + k])
                            el_max = max(el_max, abs(b))
                            if turn == 1.0:
                                back = max(back, b * fc)                 # above 0: the forearm folds backwards
    for wb in (-120, -70, -25, 0, 25, 70, 120):
        for turn in (0.0, 0.5, 1.0):
            for fc in (1, -1):
                an = robot(ctx, 0, 0, 200, 'android', pose='present', t=0.3, turn=turn, facing=fc, wrist={'r': wb, 'l': wb}, shadow=False, antenna=False)
                for k in 'lr':
                    e, w = an['elbow_' + k], an['wrist_' + k]
                    wr_max = max(wr_max, abs(math.degrees(_wrap(an['dir_' + k] - math.atan2(w[1] - e[1], w[0] - e[0])))))
    miss_line, miss_near, miss_far = 0.0, 0.0, 0.0
    sk = None
    for turn in (0.0, 1.0):
        for k in 'lr':
            for ang in range(-80, 181, 20):
                for rr in (180, 320):
                    a = math.radians(ang)
                    tg = (500 + (1 if k == 'r' else -1) * rr * math.cos(a), 360 - rr * math.sin(a))
                    an = robot(ctx, 500, 500, 200, 'android', pose='idle', t=0.0, turn=turn, aim={k: tg}, shadow=False, antenna=False)
                    w, tp = an['wrist_' + k], an['tip_' + k]
                    miss_line = max(miss_line, abs(math.degrees(_wrap(math.atan2(tg[1] - w[1], tg[0] - w[0]) - an['dir_' + k]))))
                    m = abs(math.degrees(_wrap(math.atan2(tg[1] - tp[1], tg[0] - tp[0]) - an['dir_' + k])))
                    if rr > 200:
                        miss_far = max(miss_far, m)
                    else:
                        miss_near = max(miss_near, m)
                    if turn == 1.0:
                        back = max(back, _bend(an['sho_' + k], an['elbow_' + k], an['wrist_' + k]))
                    if sk is None and rr > 200 and ang == 40 and k == 'r':
                        sk = (tg, an)
    tg, an = sk                                                      # the same arm checked against a target 10 degrees off
    sx_, sy_ = an['sho_r']
    a = math.atan2(tg[1] - sy_, tg[0] - sx_) + math.radians(10)
    off = (sx_ + 320 * math.cos(a), sy_ + 320 * math.sin(a))
    miss_off = abs(math.degrees(_wrap(math.atan2(off[1] - an['tip_r'][1], off[0] - an['tip_r'][0]) - an['dir_r'])))
    held, spin = 0.0, 0.0
    for wb in (-60, 0, 60):
        got = []
        an = robot(ctx, 300, 500, 240, 'android', pose=blend_pose('idle', dict(POSES['present'], r=(40, 55)), 1.0), t=0.5, hand={'r': 'grip'}, wrist={'r': wb},
                   held={'r': lambda c, gx, gy_, ang, sz: got.append((gx, gy_, ang))}, shadow=False, antenna=False)
        gx, gy_, ang = got[0]
        held = max(held, math.dist((gx, gy_), an['grip_r']))
        spin = max(spin, abs(math.cos(ang - an['dir_r'])))            # the bar runs square across the hand
    over_el = abs(_bend(*arm_points(0, 0, 1, 30, ELBOW + 25, 38, 36)))
    back_el = _bend(*arm_points(0, 0, 1, 30, -60, 38, 36))
    grips = _holds(HANDS['grip']), _holds(HANDS['open']), _holds(HANDS['relax'])
    self_ok = over_el > ELBOW + 0.5 and back_el > 0.5 and miss_off > 3.0 and grips == (True, False, False)
    ok = (el_max <= ELBOW + 0.5 and back <= 0.5 and wr_max <= WRIST + 0.5 and miss_line <= 0.5 and miss_far <= 3.0 and miss_near <= 10.0
          and held < 0.01 and spin < 1e-6 and self_ok)
    return ok, ('hands: elbows bend at most %.1f deg (limit %.0f), from the side never backwards (%.2f), wrists at most %.1f deg (limit %.0f); '
                'a pointing forearm runs through its target (%.2f deg), the finger within %.1f deg far and %.1f deg near (limits 3, 10); a held bar '
                'sits in the grip (%.3f px) and square across it; self-test: elbow %.0f, backwards %.0f, 10 deg off target %.1f, grip/open/relax '
                'close over a bar %s, caught %s') % (el_max, ELBOW, back, wr_max, WRIST, miss_line, miss_far, miss_near, held, over_el, back_el, miss_off,
                                                     '/'.join('yes' if g else 'no' for g in grips), self_ok)


CHECKS += [check_hands]



def _anchor_steps(frames):
    """the most any anchor moves from one frame to the next, over a list of anchor dicts"""
    keys = ('hand_l', 'hand_r', 'head', 'face', 'top')
    return max(max(math.dist(a[k], b[k]) for k in keys) for a, b in zip(frames, frames[1:]))


def _servo_shape(fn, fps=30, dur=None):
    """(overshoot, share of the way covered at half time, the most it moves in a frame, moves after the end) of an
    ease fn over a move of `dur` s"""
    dur = SERVO['dur'] if dur is None else dur
    n = int(round(dur * fps))
    vals = [fn(i / n) for i in range(n + 1)] + [fn(1 + i / n) for i in range(1, 6)]
    return max(vals) - 1, fn(0.5), max(abs(a - b) for a, b in zip(vals, vals[1:])), max(abs(v - 1) for v in vals[n:])


def check_servo():
    """servo(): quick (most of the way by half time), a hair past the mark (3..8%), a dead stop that holds, no jump of
    more than 35% of the move in a frame; organic has no overshoot. Self-test: a plain ease and a jump are caught."""
    def judge(fn):
        over, half, step, after = _servo_shape(fn)
        return 0.03 <= over <= 0.08 and half >= 0.7 and step <= 0.35 and after < 1e-12, (over, half, step)
    ok_s, (over, half, step) = judge(servo)
    plain_caught = not judge(C.inout)[0]
    jump_caught = not judge(lambda x: 1.0 if x >= 0.3 else 0.0)[0]
    org = max(servo_at([(0, 0.0), (0.1, 1.0)], f / 60.0, organic=True) for f in range(60))
    ok = ok_s and plain_caught and jump_caught and org <= 1.0
    return ok, ('servo: overshoot %.3f, %.2f of the way at half time, at most %.2f of the move a frame (limit 0.35), dead still after; '
                'organic peaks at %.3f; self-test: plain ease caught %s, a jump caught %s' % (over, half, step, org, plain_caught, jump_caught))


def check_gestures():
    """every gesture starts and ends at rest, holds still between its servo moves, and moves no anchor more than a
    tenth of the robot's height in a frame (30 fps), servo and organic"""
    import cairo
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    worst, ends, holds = 0.0, 0.0, 0
    s = 240.0
    for name, (dur, tracks) in GESTURES.items():
        for org in (False, True):
            for kind in ('desk', 'android', 'wheel'):
                frames = []
                for f in range(-3, int(dur * 30) + 12):
                    tt = 1.0 + f / 30.0
                    g = gesture(name, tt, 1.0, organic=org)
                    frames.append(robot(ctx, 300, 400, s, kind, t=0.0, shadow=False, antenna=False, **dict({'pose': 'idle'}, **g)))
                worst = max(worst, _anchor_steps(frames) / s)
            for key in tracks:
                v0, v1 = gesture(name, 0.99, 1.0, organic=org).get(key, 0.0), gesture(name, 1.0 + dur + 0.6, 1.0, organic=org).get(key, 0.0)
                ends = max(ends, abs(v0), abs(v1))
        if name == 'scan':                                   # between two steps the head is still
            a, b = gesture(name, 1.0 + 0.3, 1.0)['head_turn'], gesture(name, 1.0 + 0.52, 1.0)['head_turn']
            holds += abs(a - b) > 1e-9
    return worst <= 0.12 and ends < 1e-9 and holds == 0, ('gestures: %d gestures start and end at rest (%.1g), scan holds between steps (%d moving), '
                                                          'an anchor moves at most %.3f of the height a frame (limit 0.12)' % (len(GESTURES), ends, holds, worst))


def _closes(fn, period, times=(0.0, 0.37, 1.13)):
    """the most a dict of numbers (or nested poses) differs between t and t + period"""
    def flat(d):
        out = []
        for v in (d.values() if isinstance(d, dict) else d):
            if isinstance(v, (dict, tuple, list)):
                out += flat(v)
            elif isinstance(v, (int, float)):
                out.append(float(v))
        return out
    return max(max([0.0] + [abs(a - b) for a, b in zip(flat(fn(t)), flat(fn(t + period)))]) for t in times)


def check_groove():
    """the groove loops: every value, every anchor and every pixel of the last frame is the first again, on any
    tempo; the arms land ON the beat; no anchor jumps. Self-test: a hover clock that is not fitted to the loop is caught."""
    import cairo
    import numpy as np
    gap, px, late, worst = 0.0, 0, 0, 0.0
    for bpm, count in ((120, 8), (100, 8), (128, 4), (93, 8)):
        beat = 60.0 / bpm
        period = beat * count
        gap = max(gap, _closes(lambda tt: groove(tt, beat, count, t0=0.25), period))
        for kind in ('desk', 'android', 'drone'):
            shots = []
            for tt in (0.25, 0.25 + period):
                surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 320, 360)
                ctx = cairo.Context(surf)
                a = robot(ctx, 160, 330, 260, kind, 'happy', t=tt, seed=4, **groove(tt, beat, count, t0=0.25, kind=kind))
                surf.flush()
                shots.append((np.frombuffer(surf.get_data(), np.uint8).copy(), a))
            px += int((shots[0][0] != shots[1][0]).sum())
            gap = max(gap, max(math.dist(shots[0][1][k], shots[1][1][k]) for k in ('hand_l', 'hand_r', 'head', 'face', 'top')))
        for j in range(1, count):                            # the overshoot of each move peaks on its beat (within a frame at 60 fps)
            fr = [groove(j * beat + f / 60.0, beat, count)['pose']['r'][0] for f in range(-8, 9)]
            dev = [abs(v - fr[-1]) for v in fr]
            pk = max(range(len(fr)), key=lambda i: dev[i] if i >= 8 else -1)
            late += abs(pk - 8) > 1 and max(dev) > 1
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    beat = 0.5
    frames = [robot(ctx, 300, 400, 240, 'desk', t=f / 30.0, shadow=False, **groove(f / 30.0, beat, 8)) for f in range(130)]
    worst = _anchor_steps(frames) / 240.0
    caught = _closes(lambda tt: hover(tt, 3), 3.7) > 0.5 and _closes(lambda tt: hover(tt, 3, loop=3.7), 3.7) < 1e-9
    ok = gap < 1e-6 and px == 0 and late == 0 and worst <= 0.2 and caught
    return ok, ('groove: last frame = first on 4 tempos (values and anchors %.1g, %d pixels differ), %d moves off their beat, an anchor moves at most %.3f '
                'of the height a frame (limit 0.2); self-test: an unfitted hover clock caught %s' % (gap, px, late, worst, caught))


CHECKS += [check_servo, check_gestures, check_groove]


# ---------- silhouettes: every kind reads from its outline alone ----------
SIL = dict(head=0.9, body=0.85, n=48)        # the most two heads / two bodies may overlap (IoU, fitted in an n x n square)


def _plain():
    """a context in which the kit's default look is current, so no brand's outline, shadow or wobble changes a measure"""
    import contextlib

    @contextlib.contextmanager
    def cm():
        prev, hand = _style.CURRENT, dict(C.HAND)
        plain = _style.Style(_style.DEFAULTS)
        _style.CURRENT = plain
        C.HAND.update({k: plain.hand[k] for k in ('wobble', 'boil', 'misreg', 'text')})
        try:
            yield plain
        finally:
            _style.CURRENT = prev
            C.HAND.clear(); C.HAND.update(hand)
    return cm()


def sil_mask(draw, n=None):
    """the silhouette of whatever draw(ctx) paints, fitted into an n x n square (aspect kept, centred): a bool array"""
    import cairo
    import numpy as np
    n = n or SIL['n']
    W = 640
    s1 = cairo.ImageSurface(cairo.FORMAT_A8, W, W)
    draw(cairo.Context(s1))
    s1.flush()
    a = np.frombuffer(s1.get_data(), np.uint8).reshape(W, s1.get_stride())[:, :W] > 30
    ys, xs = np.nonzero(a)
    if not len(xs):
        return np.zeros((n, n), bool)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    k = n / max(x1 - x0, y1 - y0)
    s2 = cairo.ImageSurface(cairo.FORMAT_A8, n, n)
    c2 = cairo.Context(s2)
    c2.translate(n / 2, n / 2); c2.scale(k, k); c2.translate(-(x0 + x1) / 2, -(y0 + y1) / 2)
    draw(c2)
    s2.flush()
    return np.frombuffer(s2.get_data(), np.uint8).reshape(n, s2.get_stride())[:, :n] > 127


def sil_iou(a, b):
    """how much two silhouettes overlap, 0..1 (1: the same outline)"""
    return float((a & b).sum()) / max(1, int((a | b).sum()))


def _head_draw(kind, hstyle=None, sx=1.0):
    """draw(ctx) of a kind's head shell alone (its own screen size), black, for sil_mask"""
    K = KINDS[kind]
    hcx, hcy, w, h = K['head']
    blk = (0.0, 0.0, 0.0, 1.0)

    def draw(ctx):
        with C.at(ctx, 320, 320, sx=2 * sx, sy=2):
            _draw_head(ctx, hstyle or K['style'], 0, 0, w, h, 0.0, 1, blk, blk, blk)
    return draw


def _body_draw(kind, turn=0.0, pose='idle'):
    """draw(ctx) of a whole robot of this kind, standing still, for sil_mask"""
    return lambda ctx: robot(ctx, 320, 600, 520, kind, 'neutral', pose, t=0.0, shadow=False, turn=turn, state='sleep' if kind == 'drone' else None, state_k=0.0)


def check_silhouettes():
    """every kind reads from its silhouette alone: no two kinds share a head style, and no two heads, nor two whole
    bodies (front and three-quarter), are near copies of each other (self-test: a head 7% wider is caught)"""
    with _plain():
        return _check_silhouettes()


def _check_silhouettes():
    """check_silhouettes() in the plain look"""
    heads = [k for k in KINDS if KINDS[k].get('style')]
    styles = [KINDS[k]['style'] for k in heads]
    shared = len(styles) - len(set(styles))
    hm = {k: sil_mask(_head_draw(k)) for k in heads}
    worst_h = max((sil_iou(hm[a], hm[b]), a, b) for i, a in enumerate(heads) for b in heads[i + 1:])
    worst_b = (0.0, '', '')
    for turn in (0.0, 0.5):
        bm = {k: sil_mask(_body_draw(k, turn)) for k in KINDS}
        ks = list(KINDS)
        worst_b = max([worst_b] + [(sil_iou(bm[a], bm[b]), a, b) for i, a in enumerate(ks) for b in ks[i + 1:]])
    twin = sil_iou(hm['desk'], sil_mask(_head_draw('desk', sx=1.07)))          # the self-test: a near copy must be caught
    ok = shared == 0 and worst_h[0] < SIL['head'] and worst_b[0] < SIL['body'] and twin >= SIL['head']
    return ok, ('silhouettes: %d kinds share a head style; closest heads %s/%s %.2f (limit %.2f), closest bodies %s/%s %.2f (limit %.2f); '
                'self-test: a head 7%% wider scores %.2f, caught' % (shared, worst_h[1], worst_h[2], worst_h[0], SIL['head'], worst_b[1], worst_b[2], worst_b[0], SIL['body'], twin))


CHECKS += [check_silhouettes]


# ---------- the review sheets ----------
# --- a robot and a person (figure.person, used as it is)
PERSON = dict(build='pop', height=420.0)       # the person the sheets and checks use


def _person_rig(build, x, y, height, pose='stand', yaw=180.0, **joints):
    """a person's solved rig without drawing it (figure's own setup, no idle noise): for finding where a hand lands"""
    from . import figure as F
    st = F.STYLES[build] if isinstance(build, str) else build
    p = F.named(pose, st, yaw=yaw) if isinstance(pose, str) else dict(pose)
    for kk, v in joints.items():
        p[kk] = {**p[kk], **v} if isinstance(v, dict) and isinstance(p.get(kk), dict) else v
    k = height / F.stature(st)
    p['x'], p['y'], p['yaw'] = x, y, yaw
    return F.Rig(st, p, k)


def person_reach(target, x, y, height, build='pop', yaw=180.0, nm='L', pose='stand', part='hand', **joints):
    """the reach (f, y in head units) to pass as person(..., reachL=...) (nm 'L') so that this person's palm (part
    'hand') or wrist lands on a screen point; solved by trying it on the rig, never by guessing"""
    from . import figure as F
    st = F.STYLES[build] if isinstance(build, str) else build
    k = height / F.stature(st)
    c = math.cos(math.radians(yaw))
    c = c if abs(c) > 0.3 else math.copysign(0.3, c or 1.0)
    f, h = (target[0] - x) / (k * c), (target[1] - y) / k
    for _ in range(6):
        r = _person_rig(build, x, y, height, pose, yaw, **{'reach' + nm: (f, h)}, **joints)
        hx, hy = r.screen(part + nm)
        f, h = f + (target[0] - hx) / (k * c), h + (target[1] - hy) / k
    return f, h


def handover(t, t0, rx, px, y, s, height=None, build=None, kind='android', back=None, yaw=150.0):
    """a robot at rx hands a thing to a person at px (both standing on y; the robot s tall) at t0, and, with back
    (seconds after t0), the person hands it back. The robot reaches out like a machine (servo), the person like a
    person (eased), both hold it a beat at the meeting point, then the robot lets go and the person brings it in.
    The robot's elbow hangs under its reach (elbow='down'), never out like a wing.
    Returns {'robot': robot() keywords, 'person': person() keywords, 'holder': 'robot', 'both' or 'person', 'meet'}:
    draw it with draw_handover(ctx, plan, thing)."""
    height = PERSON['height'] if height is None else height
    build = PERSON['build'] if build is None else build
    u = s / 200.0
    meet = (C.mix(rx, px, 0.47), y - 0.52 * height)
    sd = 1.0 if px > rx else -1.0
    hw = KINDS[kind]['limb'] * u
    box = (meet[0] + sd * 0.32 * hw, meet[1])                       # the parcel's middle: in the robot's grip, a little past its reach point
    take = (box[0] + sd * PARCEL * hw * 0.3, box[1])                 # the person takes it by the near side
    hold = (px + (rx - px) * 0.12, y - 0.6 * height)              # the person holds it in front of the chest
    tt = t - t0
    out, rev = 1.0, False
    if back is not None and tt >= back:                             # the way back: the same moves the other way round
        tt, rev = tt - back, True
    rk_out = servo_at([(0.0, 0.0), (0.0, 1.0)], tt, dur=0.6) if not rev else servo_at([(0.0, 0.0), (0.75, 1.0)], tt, dur=0.6)
    if not rev:
        pk = C.smooth(C.lin(tt, 0.45, 1.15))                         # the person reaches out
        pin = C.smooth(C.lin(tt, 1.55, 2.35))                        # and brings it in
        rk = rk_out * (1 - C.smooth(C.lin(tt, 1.55, 2.1)))
        holder = 'robot' if tt < 1.15 else 'both' if tt < 1.55 else 'person'
        ptarget = (C.mix(take[0], hold[0], pin), C.mix(take[1], hold[1], pin))
        pw = pk
    else:
        pout = C.smooth(C.lin(tt, 0.0, 0.7))                         # the person holds it out
        rk = rk_out * (1 - C.smooth(C.lin(tt, 1.6, 2.15)))
        holder = 'person' if tt < 1.15 else 'both' if tt < 1.6 else 'robot'
        ptarget = (C.mix(hold[0], take[0], pout), C.mix(hold[1], take[1], pout))
        pw = 1 - C.smooth(C.lin(tt, 1.6, 2.3)) if tt >= 1.6 else 1.0
    gripping = holder in ('robot', 'both')
    rob = dict(kind=kind, pose='idle', reach={'r': meet}, reach_k=rk, look_at=look_to((rx, y - 0.9 * s), meet if rk > 0.2 else (px, y - 0.9 * height)),
               hand={'r': 'grip' if gripping else 'open'} if kind == 'android' else None, elbow={'r': 'down'})
    rest = _person_rig(build, px, y, height, 'stand', yaw).screen('handL')
    tgt = (C.mix(rest[0], ptarget[0], pw), C.mix(rest[1], ptarget[1], pw))
    per = dict(build=build, pose='stand', yaw=yaw, reachL=person_reach(tgt, px, y, height, build, yaw), handL='grip' if holder != 'robot' else None)
    return dict(robot=rob, person=per, holder=holder, meet=meet, rx=rx, px=px, y=y, s=s, height=height, off=(box[0] - take[0], box[1] - take[1]))


def draw_handover(ctx, plan, thing, t=0.0, robot_kw=None, person_kw=None):
    """draw a handover() moment: the robot, the person and thing(ctx, x, y, angle, size) in whoever's hand (the
    person's fingers drawn over it). Returns (the robot's anchors, the person's rig, where the thing was drawn)."""
    from . import figure as F
    drawn = []

    def put(c, x, y, ang, sz):
        drawn.append((x, y))
        thing(c, x, y, ang, sz)
    rk = dict(plan['robot'])
    rk.update(robot_kw or {})
    kind = rk.pop('kind')
    rb = plan['holder'] in ('robot', 'both')
    if kind == 'android':
        rk['held'] = {'r': put} if rb else None
    elif rb:
        rk['hold'] = lambda c, gx, gy: put(c, gx, gy, 0.0, plan['s'] * 0.06)
    an = robot(ctx, plan['rx'], plan['y'], plan['s'], kind, 'happy', t=t, **rk)
    pk = dict(plan['person'])
    pk.update(person_kw or {})
    rig = F.person(ctx, plan['px'], plan['y'], plan['height'], t=None, **pk)
    if plan['holder'] == 'person':                                  # held by its near side: the parcel sits off the palm by plan['off']
        gx, gy, ga, gs = F.grip(rig, 'L')
        put(ctx, gx + plan['off'][0], gy + plan['off'][1], ga, KINDS[kind]['limb'] * plan['s'] / 200.0)
        F.hand_over(ctx, rig, 'L')
    return an, rig, drawn[0] if drawn else None


PARCEL = 4.2        # the sheet's parcel is this many robot hand widths across (0.72 of that high)


def _parcel(ctx, x, y, ang, size):
    """a sheet prop: a small parcel held at x, y (a box with a band), level whatever the hand does"""
    w = size * PARCEL
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - w * 0.36, w, w * 0.72, w * 0.1), 'accent')
    look.block(ctx, lambda: C.rrect(ctx, x - w * 0.08, y - w * 0.36, w * 0.16, w * 0.72, 1), C.shade(look.S().col('accent'), -0.25), shadow=False)


def point_show(t, t0, rx, px, y, s, screen_at, height=None, build=None, yaw=100.0):
    """a robot at rx points at a thing on a screen (screen_at, a point) while a person at px turns to look at it:
    the arm comes up like a machine (servo, aim eased in), the person's head and eyes follow a beat later. Returns
    {'robot': robot() keywords, 'person': person() keywords}."""
    height = PERSON['height'] if height is None else height
    build = PERSON['build'] if build is None else build
    tt = t - t0
    ak = servo_at([(0.0, 0.0), (0.0, 1.0)], tt, dur=0.5)
    lk = C.smooth(C.lin(tt, 0.35, 0.95))
    side = 1.0 if screen_at[0] > px else -1.0
    key = 'r' if screen_at[0] > rx else 'l'
    rob = dict(kind='android', pose='idle', aim={key: screen_at}, aim_k=ak, look_at=look_to((rx, y - 0.9 * s), screen_at if ak > 0.3 else (px, y - 0.9 * height)))
    per = dict(build=build, pose='stand', yaw=C.mix(yaw, 90.0 - 70.0 * side, lk * 0.6), turn=side * 30.0 * lk, nod=-10.0 * lk)
    return dict(robot=rob, person=per, aim_k=ak, look_k=lk)


def high_five(t, t0, rx, px, y, s, height=None, build=None, yaw=150.0):
    """a robot at rx and a person at px give each other a high five at t0 + 0.9: both raise a hand to the same point
    above their heads, the palms meet flat (a flash on the hit), bounce off and come down. Returns {'robot',
    'person', 'contact' (0..1, the flash), 'meet'}."""
    height = PERSON['height'] if height is None else height
    build = PERSON['build'] if build is None else build
    meet = (C.mix(rx, px, 0.5), y - 0.98 * height)
    tt = t - t0
    up = C.smooth(C.lin(tt, 0.0, 0.8))
    hit = math.exp(-((tt - 0.9) / 0.07) ** 2)                       # the palms are together at 0.9 s
    down = C.smooth(C.lin(tt, 1.05, 1.8))
    gap = 26.0 * (1 - C.smooth(C.lin(tt, 0.5, 0.9))) + 30.0 * C.smooth(C.lin(tt, 0.9, 1.1))    # how far apart the palms are
    rmeet = (meet[0] - gap * 0.5 - s * 0.035, meet[1])
    pmeet = (meet[0] + gap * 0.5 + height * 0.018, meet[1])
    rk = up * (1 - down)

    def arc(a, b, k):                                               # out to the side first, then up: a hand never crosses the face
        c = (b[0], a[1])
        return ((1 - k) ** 2 * a[0] + 2 * k * (1 - k) * c[0] + k * k * b[0], (1 - k) ** 2 * a[1] + 2 * k * (1 - k) * c[1] + k * k * b[1])
    rrest = (rx + 0.2 * s, y - 0.42 * s)
    rob = dict(kind='android', pose='idle', reach={'r': arc(rrest, rmeet, rk)}, reach_k=C.smooth(C.clamp(rk * 4)), hand={'r': 'open'}, wrist={'r': -60 * rk},
               look_at=look_to((rx, y - 0.9 * s), meet))
    rest = _person_rig(build, px, y, height, 'stand', yaw).screen('handL')
    pk = rk
    tgt = arc(rest, pmeet, pk)
    per = dict(build=build, pose='stand', yaw=yaw, reachL=person_reach(tgt, px, y, height, build, yaw), handL='flat' if pk > 0.3 else None)
    return dict(robot=rob, person=per, contact=hit, meet=meet, k=rk)


def _together_measure(shift=0.0, fps=15):
    """measures of handover() and high_five() (the person moved by `shift` px for the self-test): (how far the
    person's palm is from the middle of the parcel the robot holds, while both hold it, as a share of the parcel's
    half size: up to 1 it is on it; how far it would jump changing hands, in parcel widths; its fastest move a frame,
    in px; the palms' distance at the hit and 0.4 s either side, in the person's hand sizes)"""
    import cairo
    from . import figure as F
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
    rx, px, y, s, h = 300.0, 430.0, 700.0, 240.0, 300.0
    both, jump, fast, prev = 0.0, 0.0, 0.0, None
    for f in range(int(6.0 * fps) + 1):
        tt = f / fps
        plan = handover(tt, 0.0, rx, px, y, s, height=h, back=3.6)
        pk = dict(plan['person'])
        rig = _person_rig(pk.pop('build'), px + shift, y, h, pk.pop('pose'), pk.pop('yaw'), **{k: v for k, v in pk.items() if k.startswith('reach')})
        rk = dict(plan['robot'])
        an = robot(ctx, rx, y, s, rk.pop('kind'), shadow=False, antenna=False, **rk)
        g = F.grip(rig, 'L')
        at = an['grip_r'] if plan['holder'] in ('robot', 'both') else (g[0] + plan['off'][0], g[1] + plan['off'][1])
        if plan['holder'] == 'both':                               # the person's palm on the parcel the robot holds
            w = PARCEL * KINDS['android']['limb'] * s / 200.0
            both = max(both, abs(g[0] - an['grip_r'][0]) / (w / 2), abs(g[1] - an['grip_r'][1]) / (0.36 * w))
            jump = max(jump, math.dist(an['grip_r'], (g[0] + plan['off'][0], g[1] + plan['off'][1])) / w)    # what changing hands here would jump
        if prev is not None:
            fast = max(fast, math.dist(at, prev))
        prev = at
    d = {}
    for tt in (0.5, 0.9, 1.3):
        plan = high_five(tt, 0.0, rx, px, y, s, height=h)
        pk = dict(plan['person'])
        rig = _person_rig(pk.pop('build'), px + shift, y, h, pk.pop('pose'), pk.pop('yaw'), **{k: v for k, v in pk.items() if k.startswith('reach')})
        rk = dict(plan['robot'])
        an = robot(ctx, rx, y, s, rk.pop('kind'), shadow=False, antenna=False, **rk)
        g = F.grip(rig, 'L')
        d[tt] = math.dist(an['palm_r'], g[:2]) / g[3]
    return both, jump, fast, d


def check_together():
    """a robot and a person: while both hold the parcel their hands are on it together, the parcel never jumps
    from hand to hand, the robot's finger runs on to the screen it shows, the person looks after the robot points,
    and in a high five the palms close in, meet on the beat and part. Self-test: the person standing 40 px off is
    caught (the hands miss the parcel and each other)."""
    import cairo
    both, jump, fast, d = _together_measure()
    b2, j2, f2, d2 = _together_measure(40.0)
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
    sp = (150.0, 300.0)
    late = min(f / 30 for f in range(60) if point_show(f / 30, 0.0, 300, 430, 700, 240, sp)['look_k'] > 0.05) - \
        min(f / 30 for f in range(60) if point_show(f / 30, 0.0, 300, 430, 700, 240, sp)['aim_k'] > 0.05)
    pl = point_show(2.0, 0.0, 300, 430, 700, 240, sp)
    rk = dict(pl['robot'])
    an = robot(ctx, 300, 700, 240, rk.pop('kind'), shadow=False, antenna=False, **rk)
    w = an['wrist_l']
    miss = abs(math.degrees(_wrap(math.atan2(sp[1] - w[1], sp[0] - w[0]) - an['dir_l'])))
    toward = pl['person']['yaw'] > 100.0                              # it turned towards the screen on its left
    hit_ok = d[0.9] < 0.7 and d[0.5] > d[0.9] + 0.3 and d[1.3] > d[0.9] + 0.3
    self_ok = b2 > 0.5 and d2[0.9] > 0.7
    self_ok = b2 > 1.0 and j2 > 0.25 and d2[0.9] > 0.7
    ok = both <= 1.0 and jump <= 0.25 and fast < 30.0 and miss < 0.5 and late > 0.2 and toward and hit_ok and self_ok
    return ok, ('together: while both hold the parcel the person\'s palm is on it (%.2f of its half size, limit 1), changing hands it jumps %.2f of its width (limit 0.25), its fastest move %.1f px a frame at 15 fps (limit 30), '
                'the pointing forearm runs through the screen point (%.2f deg), the person looks %.2f s after the robot points and turns '
                'towards the screen (%s); high five: palms %.2f hand sizes apart at the hit (limit 0.7), %.2f before and %.2f after; '
                'self-test: the person 40 px off puts the palm %.2f out on the parcel, a %.2f jump, %.2f apart at the hit, caught %s') % (
        both, jump, fast, miss, late, 'yes' if toward else 'no', d[0.9], d[0.5], d[1.3], b2, j2, d2[0.9], self_ok)


CHECKS += [check_together]


def _views_diff(kind, turn, facing):
    """(how much the side plane changes the picture, in whole pixels' worth; how far the middle of what it changes
    lies towards the camera's side of the robot's middle, px: below 0 it is on the side turned away) for one view"""
    import cairo
    import numpy as np
    out = []
    for shade in (SIDE['shade'], 0.0):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 240, 240)
        ctx = cairo.Context(surf)
        old = SIDE['shade']
        SIDE['shade'] = shade
        try:
            with _plain():
                robot(ctx, 120, 225, 200, kind, 'neutral', 'idle', t=0.0, turn=turn, facing=facing, shadow=False, antenna=False)
        finally:
            SIDE['shade'] = old
        surf.flush()
        out.append(np.frombuffer(surf.get_data(), np.uint8).reshape(240, surf.get_stride() // 4, 4)[:, :240].astype(int))
    a = np.abs(out[0] - out[1]).sum(axis=2)
    xs = np.nonzero(a)[1]
    return float(a.sum()) / 765.0, (float((xs - 120).mean()) * facing if len(xs) else -1.0)


def check_views():
    """three-quarter views: the side of a box-like robot shows as a darker band on the side turned away, it grows
    and fades smoothly with the turn, and the front and side views stay exactly as they were. Self-test: a band
    painted on the side towards the camera is caught."""
    worst_ends, worst_lead, mids, steps = 0.0, -1e9, [], 0.0
    for kind in ('desk', 'android', 'rover'):
        for fc in (1, -1):
            seq = []
            for i in range(11):
                n, lead = _views_diff(kind, i / 10, fc)
                seq.append(n)
                if i in (0, 10):
                    worst_ends = max(worst_ends, n)
                else:
                    worst_lead = max(worst_lead, lead)
            mids.append(min(seq[3:8]))
            steps = max(steps, max(abs(a - b) for a, b in zip(seq, seq[1:])) / max(1, max(seq)))
    import cairo
    import numpy as np
    def band_side(fc_draw, fc_ref):
        res = []
        for sh in (SIDE['shade'], 0.0):
            surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 240, 240)
            ctx = cairo.Context(surf)
            old = SIDE['shade']
            SIDE['shade'] = sh
            try:
                with _plain():
                    _side_plane(ctx, lambda: C.rrect(ctx, 70, 60, 100, 80, 14), 120, 50, look.S().col('primary'), 0.5, fc_draw, 0.78)
            finally:
                SIDE['shade'] = old
            surf.flush()
            res.append(np.frombuffer(surf.get_data(), np.uint8).reshape(240, surf.get_stride() // 4, 4)[:, :240].astype(int))
        xs = np.nonzero(np.abs(res[0] - res[1]).sum(axis=2))[1]
        return float((xs - 120).mean()) * fc_ref
    wrong = band_side(-1, 1)                                    # a band painted on the side towards the camera
    caught = wrong > 0 and band_side(1, 1) < 0
    ok = worst_ends == 0 and worst_lead < 0 and min(mids) > 60 and steps < 0.6 and caught
    return ok, ('views: front and side views unchanged (%.0f), the side band\'s middle always on the side turned away (at most %.1f px from '
                'the robot\'s middle, below 0), at least %.0f pixels\' worth of side between 0.3 and 0.7 of a turn, it changes at most %.2f of '
                'its most a tenth of a turn (limit 0.6); self-test: a band on the near side sits %+.1f px, caught %s') % (worst_ends, worst_lead, min(mids), steps, wrong, caught)


CHECKS += [check_views]


def _shake_shift(kind, hstyle=None, ht=0.45):
    """how far the dark screen of a head moves between a head turned -ht and +ht (flat colours), in screen widths
    (+: the way the head turns)"""
    import cairo
    import numpy as np
    hcx, hcy, w, h = KINDS[kind]['head']
    cs = []
    for sg in (-1, 1):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 240, 240)
        ctx = cairo.Context(surf)
        with _plain():
            robot(ctx, 120, 230, 200, kind, 'neutral', 'idle', t=0.0, head_turn=sg * ht, shadow=False, antenna=False, head_style=hstyle, look_at=(0.0, 0.0))
        surf.flush()
        a = np.frombuffer(surf.get_data(), np.uint8).reshape(240, surf.get_stride() // 4, 4)[:, :240].astype(float)
        y0, y1, x0, x1 = int(230 + hcy - h / 2 - 2), int(230 + hcy + h / 2 + 2), int(120 - w / 2 - 30), int(120 + w / 2 + 30)
        b = a[y0:y1, x0:x1]
        dark = ((0.2126 * b[..., 2] + 0.7152 * b[..., 1] + 0.0722 * b[..., 0]) / 255 < 0.22) & (b[..., 3] > 200)
        xs = np.nonzero(dark)[1]
        cs.append(xs.mean() if len(xs) else 0.0)
    return (cs[1] - cs[0]) / w


def check_shake():
    """a head shake reads: the dark screen moves the way the head turns by a tenth of its width or more, on every kind
    and every head style (the android's band once stood still while its dark face slid inside it). Self-test: the
    flat band is caught."""
    got = {k: _shake_shift(k) for k in KINDS}
    got.update({'android/' + hs: _shake_shift('android', hs) for hs in HEADS if hs != KINDS['android'].get('style')})
    WRAP['on'] = False
    try:
        flat = _shake_shift('android')
    finally:
        WRAP['on'] = True
    worst = min(got, key=got.get)
    ok = got[worst] >= 0.1 and flat < 0.05
    return ok, ('shake: a head turned -0.45 to +0.45 moves its dark screen %.2f of its width at least (%s; limit 0.1), the android %.2f; '
                'self-test: the flat band moves %.3f, caught %s') % (got[worst], worst, got['android'], flat, flat < 0.05)


CHECKS += [check_shake]


def _back_measure(kinds=None):
    """measures of the back view: (the most face left on a head seen from behind, share of the screen; the least face
    seen from the front; the outline from behind against the front's, least IoU; the biggest change of the picture
    between two steps of 0.02 of a turn through side on, over the median step)"""
    import cairo
    import numpy as np

    def img(kind, turn):
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 300, 260)
        ctx = cairo.Context(surf)
        with _plain():
            robot(ctx, 150, 250, 200, kind, 'neutral', 'idle', t=0.0, turn=turn, shadow=False, antenna=False, look_at=(0.0, 0.0))
        surf.flush()
        return np.frombuffer(surf.get_data(), np.uint8).reshape(260, surf.get_stride() // 4, 4)[:, :300].astype(float)

    def dark(a, kind):
        hcx, hcy, w, h = KINDS[kind]['head']
        b = a[int(250 + hcy - h / 2 - 4):int(250 + hcy + h / 2 + 4), int(150 + hcx - w / 2 - 30):int(150 + hcx + w / 2 + 30)]
        return (((0.2126 * b[..., 2] + 0.7152 * b[..., 1] + 0.0722 * b[..., 0]) / 255 < 0.22) & (b[..., 3] > 200)).sum() / (w * h)
    left, front_, iou, pop = 0.0, 1.0, 1.0, 0.0
    for kind in (kinds or KINDS):
        a0, a2 = img(kind, 0.0), img(kind, 2.0)
        left, front_ = max(left, dark(a2, kind)), min(front_, dark(a0, kind))
        m0, m2 = a0[..., 3] > 128, a2[..., 3] > 128
        iou = min(iou, (m0 & m2).sum() / max((m0 | m2).sum(), 1))
        prev, steps = None, []
        for i in range(21):
            a = img(kind, 0.9 + 0.02 * i)
            if prev is not None:
                steps.append(np.abs(a - prev).mean())
            prev = a
        pop = max(pop, max(steps) / max(float(np.median(steps)), 1e-9))
    return left, front_, iou, pop


def _depth_measure(far=True):
    """measures of a route in perspective: (worst size error against the distance to the horizon, share; planted feet
    slide on the screen, px; frames with both feet up; the screen path taken back to the floor against the flat
    route, px; the highest turn walking straight away, and with back=False)"""
    hz, s = 300.0, 260.0
    path = [(300, 1000), (1300, 1000), (1300, 520), (600, 440), (600, 700)]
    to_floor, _ = _floor_map(hz, path[0][1], 960.0)
    flat_path = [to_floor(px, py) for px, py in path]
    size = back_ = 0.0
    slide, air, off = 0.0, 0, 0.0
    for kind in ('android', 'desk', 'wheel'):
        fn = (lambda tt: route(kind, s, tt, 0.0, path, horizon=hz, vanish=960.0)) if far else (lambda tt: route(kind, s, tt, 0.0, path))
        end = route(kind, s, 0.0, 0.0, path, horizon=hz, vanish=960.0)['end']
        for f in range(0, int(end * 30) + 1, 3):
            m = fn(f / 30.0)
            size = max(size, abs(m['s'] * (path[0][1] - hz) / (s * (m['y'] - hz)) - 1.0))
            if far:
                fl = route(kind, s, f / 30.0, 0.0, flat_path)
                gx, gy = to_floor(m['x'], m['y'])
                off = max(off, math.hypot(gx - fl['x'], gy - fl['y']))
        if far and kind != 'wheel':
            sl, ai = _route_measure(fn, 0.0, end, s, kind, fps=120)[:2]
            slide, air = max(slide, sl), air + ai
    away = [(960, 1000), (960, 520)]
    for bk in (True, False):
        e_ = route('android', 200, 0.0, 0.0, away, back=bk)['end']
        top = max(route('android', 200, f / 30.0, 0.0, away, back=bk)['turn'] for f in range(int(e_ * 30) + 1))
        back_ = top if bk else (back_, top)
    return size, slide, air, off, back_[0], back_[1]


def check_depth():
    """from behind and far off: a robot seen from behind (turn 1..2) shows no face on any kind, keeps the front's
    outline, and turns through side on with no pop (the front fades round the far side as the back comes in); route()
    turns it to 2 walking straight away; on a floor in perspective (route(horizon=)) its size runs with the distance
    to the horizon, planted feet stay put on the screen and its path is the flat route's, seen in perspective.
    Self-tests: a face that never goes, a swap with no fade, back=False and a floor with no perspective are caught."""
    left, front_, iou, pop = _back_measure()
    size, slide, air, off, top, top_side = _depth_measure()
    f0 = BACK['fade']
    try:
        BACK['fade'] = 1e9
        stays = _back_measure(('desk',))[0]
        BACK['fade'] = 1e-6
        snap = _back_measure(('desk',))[3]
    finally:
        BACK['fade'] = f0
    flat_size = _depth_measure(far=False)[0]
    self_ok = stays > 0.1 and snap > 3.0 and top_side <= 1.0 and flat_size > 0.3
    ok = (left <= 0.02 and front_ >= 0.5 and iou >= 0.9 and pop <= 2.5 and top >= 1.99 and size < 1e-9 and slide < 1e-6 and air == 0
          and off < 1e-6 and self_ok)
    return ok, ('depth: from behind %.3f of a face shows (limit 0.02; from the front %.2f), the outline matches the front\'s (IoU %.3f, '
                'limit 0.9), through side on the picture changes at most %.2f times its median step (limit 2.5), walking away it turns to '
                '%.2f; in perspective the size is off its distance to the horizon by %.1e, planted feet slide %.4f px, both feet up on %d '
                'frames, the path is the flat route\'s to %.1e px; self-test: a face that never goes leaves %.2f, no fade jumps %.1f times, '
                'back=False turns to %.2f, no perspective is %.0f%% off, caught %s') % (left, front_, iou, pop, top, size, slide, air, off,
                                                                                        stays, snap, top_side, 100 * flat_size, self_ok)


CHECKS += [check_depth]


def _knee_off(hip, knee, ankle):
    """how far a knee sits off the line from its hip to its ankle (px, signed: + on the right going down)"""
    dx, dy = ankle[0] - hip[0], ankle[1] - hip[1]
    return ((knee[0] - hip[0]) * dy - (knee[1] - hip[1]) * dx) / max(math.hypot(dx, dy), 1e-9)


def _knee_measure(fps=60):
    """the knees of walkers over walks seen from every side: (largest distance off the hip-to-foot line seen from the
    front or from behind, px; frames where a turned knee changes the side it bends to while it walks; largest jump of a
    knee off its line from one frame to the next at 240 fps, share of the height)"""
    import cairo
    global _KNEES
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
    line = flips = jump = 0.0
    s = 300.0
    for kind in WALKERS:
        for turn in (0.0, 0.5, 1.0, 1.5, 2.0):
            dur = 1.0 + 600 / (1.8 * s)
            tf = lambda tt: walk_to(kind, s, tt, 0.0, dur, 200.0, 800.0, min(turn, 2.0 - turn))     # from behind, its feet as wide as from the front
            for ff in (fps, 240):
                prev, side_ = None, [0, 0]
                for f in range(int(dur * ff) + 1):
                    tt = f / ff
                    m = tf(tt)
                    _KNEES = []
                    try:
                        robot(cairo.Context(surf), m['x'], 700.0, s, kind, t=tt, dist=m['dist'], walk=m['walk'], facing=m['facing'],
                              steps=m['steps'], turn=turn, shadow=False)
                        ks = sorted(_KNEES)
                    finally:
                        _KNEES = None
                    o = [_knee_off(*k[1:]) for k in ks]
                    if turn in (0.0, 2.0):
                        line = max(line, max(abs(v) for v in o))
                    elif m['walk'] > 0:
                        for i, v in enumerate(o):
                            sg = 1 if v > 0.5 else -1 if v < -0.5 else 0
                            flips += sg != 0 and side_[i] != 0 and sg != side_[i]
                            side_[i] = sg or side_[i]
                    if prev and ff == 240:
                        jump = max(jump, max(abs(a - b) for a, b in zip(prev, o)) / s)
                    prev = o
    return line, flips, jump


def check_knees():
    """a walker's knees bend the way it walks: seen from the front (towards us) and from behind (away) they sit on the
    line from hip to foot, never out to one side; turned, a knee stays on the side it walks towards from the first
    step to the last (no flip as the stride eases in or out), and no knee jumps between frames. Self-test: the old
    knees (sideways from the front, flipping at half stride) are caught"""
    line, flips, jump = _knee_measure()
    KNEE['towards'] = False
    try:
        bad = _knee_measure(fps=30)
    finally:
        KNEE['towards'] = True
    self_ok = bad[0] > 5.0 and bad[1] > 0 and bad[2] > 0.05
    ok = line < 0.01 and flips == 0 and jump < 0.05 and self_ok
    return ok, ('knees: from the front and from behind %.3f px off the line from hip to foot (limit 0.01), turned a knee changes '
                'sides walking on %d frames, the largest jump %.3f of the height in 1/240 s (limit 0.05); self-test: sideways knees sit '
                '%.1f px off the line, flip on %d frames and jump %.3f, caught %s') % (line, flips, jump, bad[0], bad[1], bad[2], self_ok)


CHECKS += [check_knees]


def _behind_measure(side_first=True):
    """measures of things held in both hands as the robot turns 0..2: (largest grip miss turned 0..1 (a broom: the
    android's), px; largest jump
    of a grip for a twentieth of a turn, share of the height; share of the box's middle that shows over the body seen
    from behind; share of the android's near wrists over the box's side turned 0.5). side_first=False draws the side over the hand
    (the self-test)"""
    import cairo
    import numpy as np
    s = 300.0
    x, y = 400.0, 700.0
    miss = jump = 0.0
    ctx = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8))
    for kind in ('android', 'desk'):
        for name in HOLD2:
            prev = None
            for i in range(41):
                tn = i / 20.0
                kw = hold2(name, x, y, s, kind, turn=tn, facing=1)
                g = [kw['grip'][k_][:2] for k_ in ('l', 'r')]
                if prev:
                    jump = max(jump, max(math.dist(a_, b_) for a_, b_ in zip(prev, g)) / s)
                prev = g
                if tn <= 1.0 and i % 2 == 0 and (kind == 'android' or name != 'broom'):
                    got = []
                    kw['both'] = lambda c, gl, gr, sz: got.append((gl, gr))       # where the hands (or claws) hold it
                    robot(ctx, x, y, s, kind, turn=tn, facing=1, shadow=False, antenna=False, **kw)
                    miss = max(miss, max(math.dist(g_, kw['grip'][k_][:2]) for g_, k_ in zip(got[0], ('l', 'r'))))
    W_ = 600
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, W_)
    c2 = cairo.Context(surf)
    shown = over = 0.0
    with _plain() as st:
        boxc = st.col('accent')
        for kind in ('android', 'desk'):
            for facing in (1, -1):
                c2.set_source_rgb(1, 1, 1); c2.paint()
                kw = hold2('box', 300, 560, 400, kind, turn=2.0, facing=facing)
                robot(c2, 300, 560, 400, kind, turn=2.0, facing=facing, shadow=False, antenna=False, **kw)
                surf.flush()
                a = np.frombuffer(surf.get_data(), np.uint8).reshape(W_, surf.get_stride() // 4, 4)
                gy = int(round(kw['grip']['l'][1] - HOLD2_SIZE['box'][1] * 400 * 0.22))
                px = a[gy, 300 + 25, :3].astype(float)[::-1] / 255.0            # beside the tape down its middle
                shown += max(abs(px[j] - boxc[j]) for j in range(3)) < 0.06
                if kind != 'android':                                         # claws take a box from under it anyway
                    continue
                c2.set_source_rgb(1, 1, 1); c2.paint()
                kw = hold2('box', 300, 560, 400, kind, turn=0.5, facing=facing)
                if not side_first:
                    fr_, un_ = kw['both'], kw['both'].under
                    kw['both'] = lambda c, gl, gr, sz, fr_=fr_, un_=un_: (un_(c, gl, gr, sz), fr_(c, gl, gr, sz))
                an = robot(c2, 300, 560, 400, kind, turn=0.5, facing=facing, shadow=False, antenna=False, **kw)
                surf.flush()
                a = np.frombuffer(surf.get_data(), np.uint8).reshape(W_, surf.get_stride() // 4, 4)
                near = 'l' if facing > 0 else 'r'
                pt = an['wrist_' + near]                                       # its wrist's joint, on the box's side
                px = a[int(round(pt[1])), int(round(pt[0])), :3].astype(float)[::-1] / 255.0
                sidec = C.shade(boxc, -0.2)
                over += max(abs(px[j] - sidec[j]) for j in range(3)) > 0.06
    return miss, jump, shown / 4.0, over / 2.0


def check_behind():
    """a thing held in both hands (hold2) turns with the robot all the way round: the hands stay on its grips while
    they are seen (turn 0..1) and the grips move smoothly from front to back; turned, the box shows its near side
    under the near hand; from behind it is in front of the robot, so the body hides its middle. Self-tests: the box
    drawn over the body from behind (BACK['ahead'] off) and its side drawn over the near palm are caught"""
    miss, jump, shown, over = _behind_measure()
    BACK['ahead'] = False
    try:
        bad_shown = _behind_measure()[2]
    finally:
        BACK['ahead'] = True
    bad_over = _behind_measure(side_first=False)[3]
    self_ok = bad_shown > 0.5 and bad_over < 0.5
    ok = miss < 1.5 and jump < 0.05 and shown == 0.0 and over == 1.0 and self_ok
    return ok, ('behind: hold2 grips reached turned 0..1 (worst %.2f px, limit 1.5), a grip moves at most %.3f of the height for a '
                'twentieth of a turn (limit 0.05), from behind the box shows over the body in %.0f%% of cases (limit 0), turned the near '
                'hand lies over the box\'s side in %.0f%%; self-test: drawn as from the front the box shows in %.0f%%, its side over the '
                'hand leaves %.0f%%, caught %s') % (miss, jump, 100 * shown, 100 * over, 100 * bad_shown, 100 * bad_over, self_ok)


CHECKS += [check_behind]


def _held_measure():
    """how far (share of the height) a scanner held in a pointing hand rises above that hand, turned 1..2 by a
    twentieth (facing right and left): (the most, at turn 1, the turn of the most)"""
    import cairo
    import numpy as np
    W_, s, x, y = 700, 300.0, 350.0, 600.0
    most, side, at = 0.0, None, 1.0
    with _plain():
        for facing in (1, -1):
            for i in range(21):
                tn = 1.0 + i / 20
                m = []
                for held in (None, {'r': holding('scanner', t=1.0, k=1.0)}):
                    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, W_)
                    c = cairo.Context(surf)
                    c.set_source_rgb(1, 1, 1); c.paint()
                    an = robot(c, x, y, s, 'android', 'happy', pose='point', t=1.0, turn=tn, facing=facing, held=held,
                               shadow=False, antenna=False)
                    surf.flush()
                    m.append(np.frombuffer(surf.get_data(), np.uint8).reshape(W_, surf.get_stride() // 4, 4)[:, :W_, :3].astype(int))
                ys = np.nonzero(np.abs(m[0] - m[1]).sum(-1) > 30)[0]
                r = (an['hand_r'][1] - ys.min()) / s if len(ys) else 0.0
                if i == 0 and side is None:
                    side = r
                if r > most:
                    most, at = r, tn
    return most, side, at


def check_held():
    """from behind, a thing held in a posed hand that points away is foreshortened with its forearm: it never swings
    upright as the forearm's picture shortens (a scanner pointed straight up at the sky at turn 1.5). Measured: it
    rises above the hand at most 0.05 of the height more than seen from the side. Self-test: HELDF['fore'] off is
    caught"""
    most, side, at = _held_measure()
    HELDF['fore'] = False
    try:
        bad, _, bat = _held_measure()
    finally:
        HELDF['fore'] = True
    self_ok = bool(bad > side + 0.05)
    ok = bool(most <= side + 0.05) and self_ok
    return ok, ('held: from behind a scanner in a pointing hand rises %.3f of the height above it at most (turn %.2f; from '
                'the side %.3f, limit +0.05); self-test: not foreshortened it rises %.3f at turn %.2f, caught %s') % (
                    most, at, side, bad, bat, self_ok)


CHECKS += [check_held]


def _flash(ctx, x, y, r, k):
    """a sheet mark: a burst of short strokes round a hit, faded by k"""
    if k < 0.03:
        return
    for i in range(8):
        a = i * C.TAU / 8 + 0.2
        C.group(ctx, lambda: look.ink(ctx, lambda: (ctx.move_to(x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a)),
                                                    ctx.line_to(x + r * math.cos(a), y + r * math.sin(a))), lw=4, col=look.S().col('accent')), k)


def sheet_together(ctx, W, H):
    """a robot and a person: a handover there and back, pointing at a screen while the person looks, a high five"""
    from . import figure as F
    _label(ctx, 'robots.handover(): the robot hands a parcel over (a machine reach), the person takes it, and later hands it back', 60, 90, 18, 'l')
    gy = 400
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    times = (0.0, 0.6, 1.0, 1.3, 1.8, 2.6, 4.3, 4.9)
    for i, tt in enumerate(times):
        cx = 120 + i * 236
        plan = handover(tt, 0.0, cx - 40, cx + 75, gy, 190, height=250, back=3.6)
        draw_handover(ctx, plan, _parcel, t=tt)
        _label(ctx, '%.1f s, %s' % (tt, plan['holder']), cx + 20, gy + 26, 13)
    gy = 940
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'robots.point_show(): it points at the screen, the person turns to look a beat later', 60, gy - 470, 18, 'l')
    for i, tt in enumerate((0.0, 0.4, 0.8, 1.4)):
        ox = 50 + i * 470
        look.block(ctx, lambda: C.rrect(ctx, ox, gy - 420, 170, 115, 12), 'ink')
        for j in range(4):
            hh = (26, 52, 40, 75)[j]
            look.block(ctx, lambda: C.rrect(ctx, ox + 24 + j * 34, gy - 325 - hh, 22, hh, 3), ('accent', 'secondary', 'primary', 'accent')[j], shadow=False)
        sp = (ox + 141, gy - 405)
        plan = point_show(tt, 0.0, ox + 230, ox + 360, gy, 240, sp, height=300)
        robot(ctx, ox + 230, gy, 240, expr='happy', t=tt, body='soft', **plan['robot'])
        F.person(ctx, ox + 360, gy, 300, **plan['person'])
        _label(ctx, '%.1f s' % tt, ox + 290, gy + 26, 13)
    gy = 1440
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'robots.high_five(): both hands go up to one point, the palms meet flat on the beat, bounce off and come down', 60, gy - 380, 18, 'l')
    for i, tt in enumerate((0.0, 0.5, 0.8, 0.9, 1.05, 1.4, 2.0)):
        cx = 140 + i * 268
        plan = high_five(tt, 0.0, cx - 55, cx + 70, gy, 220, height=260)
        robot(ctx, cx - 55, gy, 220, expr='joy' if plan['contact'] > 0.3 else 'happy', t=tt, body='soft', **plan['robot'])
        F.person(ctx, cx + 70, gy, 260, expr='happy', **plan['person'])
        _flash(ctx, plan['meet'][0], plan['meet'][1] - 10, 46, plan['contact'])
        _label(ctx, '%.2f s' % tt, cx, gy + 26, 13)


def _label(ctx, s, x, y, size=18, align='c'):
    look.label(ctx, s, x, y, size, 'ink', 'mono', align)


def sheet_screens(ctx, W, H):
    """every screen name, the change between two faces, and the smallest size"""
    _label(ctx, 'robots.screen_face: the 16 expressions of faces.EXPRESSIONS and 5 machine states', 60, 60, 24, 'l')
    for i, e in enumerate(SCREENS):
        x, y = 150 + (i % 8) * 232, 190 + (i // 8) * 230
        screen_face(ctx, x, y, 190, 130, e, t=1.0 + i * 0.13, seed=i, talk=0.8 if e == 'speak' else 0.0)
        _label(ctx, e, x, y + 100)
    y = 190 + 3 * 230 + 30
    _label(ctx, "expr_mix=('happy', 'surprised', k): the old face shuts, the new one opens", 60, y - 100, 20, 'l')
    for i in range(8):
        k = i / 7
        screen_face(ctx, 150 + i * 232, y, 190, 130, expr_mix=('happy', 'surprised', k), t=1.0, blinks=False)
        _label(ctx, 'k %.2f' % k, 150 + i * 232, y + 100)
    y += 260
    _label(ctx, "to 'offline' and back (eased), talk 0..1, look_at, other led colours, and small (60 px wide)", 60, y - 100, 20, 'l')
    for i, k in enumerate((0.0, 0.35, 0.6, 1.0)):
        screen_face(ctx, 150 + i * 232, y, 190, 130, expr_mix=('neutral', 'offline', k), t=1.0, blinks=False)
        _label(ctx, 'off %.2f' % k, 150 + i * 232, y + 100)
    for i, tk in enumerate((0.3, 1.0)):
        screen_face(ctx, 150 + (4 + i) * 232, y, 190, 130, 'happy', t=1.0, talk=tk, blinks=False)
        _label(ctx, 'talk %.1f' % tk, 150 + (4 + i) * 232, y + 100)
    screen_face(ctx, 150 + 6 * 232, y, 190, 130, 'neutral', t=1.0, look_at=(1, -0.6), led='accent', blinks=False)
    _label(ctx, 'look_at, accent', 150 + 6 * 232, y + 100)
    for i, e in enumerate(('joy', 'angry', 'loading', 'error')):
        screen_face(ctx, 150 + 7 * 232 - 50 + (i % 2) * 100, y - 34 + (i // 2) * 68, 60, 42, e, t=1.0, led='soft' if i % 2 else None)
    _label(ctx, 'small', 150 + 7 * 232, y + 100)
    y += 260
    _label(ctx, "talk=talk_level(speech.lipsync(words), t) for the words 'hello robot': 'speak' bars (4) and a talking face (4)", 60, y - 100, 20, 'l')
    from . import speech
    tr = speech.lipsync([('hello', 0.5, 0.9), ('robot', 1.6, 2.1)])
    for i, tt in enumerate((0.2, 0.62, 0.8, 1.25, 1.7, 1.8, 1.95, 2.3)):
        screen_face(ctx, 150 + i * 232, y, 190, 130, 'speak' if i < 4 else 'happy', t=tt, talk=talk_level(tr, tt), blinks=False)
        _label(ctx, 't %.2f  %.2f' % (tt, talk_level(tr, tt)), 150 + i * 232, y + 100)


def sheet_family(ctx, W, H):
    """the five kinds at their relative sizes, alone, in other colours, without options, and small"""
    _label(ctx, 'robots.robot: six kinds at the relative sizes of robots.lineup', 60, 60, 24, 'l')
    gy = 540
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    order = ('chat', 'drone', 'wheel', 'desk', 'rover', 'android')
    xs = lineup(ctx, 150, gy, 400, order, gap=0.84, t=1.0, expr='happy')
    for x, k in zip(xs, order):
        _label(ctx, k, x, gy + 40)
    robot(ctx, 1640, gy, 150, 'desk', 'joy', 'wave', t=1.0, body='secondary', trim='soft', led='accent', facing=-1)
    robot(ctx, 1800, gy, 150, 'rover', 'smug', 'idle', t=1.0, body='accent', antenna=False, panel=False, rivets=False)
    _label(ctx, 'other colours, no options', 1720, gy + 40)
    gy = 1020
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'each kind large, another expression and colour; then 120 px tall', 60, gy - 400, 20, 'l')
    cols = ('soft', 'secondary', 'primary', 'accent', 'paper')
    cols = ('soft', 'secondary', 'primary', 'accent', 'secondary', 'paper')
    for i, (k, e) in enumerate(zip(KINDS, ('surprised', 'wink', 'thinking', 'love', 'smug', 'loading'))):
        robot(ctx, 140 + i * 212, gy, (270, 300, 250, 250, 270, 270)[i], k, e, t=2.0, seed=i + 3, body=cols[i])
        _label(ctx, k + ', ' + e, 140 + i * 212, gy + 40, 14)
    for i, k in enumerate(KINDS):
        robot(ctx, 1385 + i * 92, gy, 120, k, ('happy', 'joy', 'error', 'sad', 'speak', 'neutral')[i], ('idle', 'cheer', 'shrug', 'slump', 'present', 'wave')[i], t=1.0, seed=i, talk=0.8)
    _label(ctx, '120 px', 1610, gy + 40)


def sheet_poses(ctx, W, H):
    """every pose on three kinds, and a blend between two poses"""
    _label(ctx, 'robots.POSES on three kinds; last row: blend_pose idle to cheer, drone, rover', 60, 60, 24, 'l')
    names = [n for n in POSES if n != 'sad-slump'][:9]
    hold_ = lambda c, gx, gy: crate(c, gx, gy)
    for r_, (kind, s) in enumerate((('desk', 200), ('android', 250), ('chat', 150))):
        gy = (320, 680, 940)[r_]
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        for i, n in enumerate(names):
            x = 130 + i * 207
            e = dict(wave='joy', think='thinking', cheer='joy', shrug='deadpan', slump='sad', point='neutral', type='neutral', carry='proud').get(n, 'happy')
            robot(ctx, x, gy, s, kind, e, n, t=1.1, seed=i, hold=hold_ if n == 'carry' else None, body=('primary', 'soft', 'secondary')[r_])
            _label(ctx, n, x, gy + 36)
    gy = 1240
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i in range(5):
        k = i / 4
        robot(ctx, 130 + i * 207, gy, 200, 'desk', 'happy', blend_pose('idle', 'cheer', C.inout(k)), t=1.0, body='accent')
        _label(ctx, 'k %.2f' % k, 130 + i * 207, gy + 36)
    for i, (kind, n) in enumerate((('drone', 'wave'), ('drone', 'carry'), ('rover', 'point'), ('rover', 'think'))):
        robot(ctx, 1165 + i * 207, gy, 190, kind, 'happy', n, t=1.0 + i, seed=i, hold=hold_ if n == 'carry' else None, body='secondary' if kind == 'drone' else 'primary')
        _label(ctx, kind + ' ' + n, 1165 + i * 207, gy + 36)
    gy = 1540
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i, (kind, n, e) in enumerate((('desk', 'present', 'happy'), ('android', 'present', 'proud'), ('desk', 'hips', 'smug'), ('android', 'hips', 'angry'), ('wheel', 'salute', 'neutral'),
                                      ('android', 'salute', 'neutral'), ('chat', 'open', 'joy'), ('android', 'open', 'happy'), ('wheel', 'present', 'speak'))):
        robot(ctx, 130 + i * 207, gy, dict(desk=200, android=250, chat=150, wheel=200)[kind], kind, e, n, t=1.2, seed=i, talk=0.9, body=('primary', 'soft', 'secondary', 'accent')[i % 4])
        _label(ctx, n + (', speak' if e == 'speak' else ''), 130 + i * 207, gy + 36)


def sheet_gaits(ctx, W, H):
    """ten phases of each way of moving, on a ground line; a tick marks where each planted foot was put down"""
    _label(ctx, 'locomotion from distance covered: 10 phases each, drawn in place', 60, 60, 24, 'l')
    rows = (('desk', 210, 'walk'), ('android', 270, 'walk'), ('chat', 150, 'walk, facing left'), ('rover', 210, 'roll: wheel angle = distance / radius'), ('wheel', 200, 'one wheel: it leans into the roll, the valve shows the turn'), ('drone', 190, 'hover: side drift and lean, no bob'))
    gy = 60
    for kind, s, note in rows:
        gy += s + 112
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        _label(ctx, kind + ': ' + note, 60, gy - s - 36, 18, 'l')
        u = s / 200.0
        for i in range(10):
            x = 120 + i * 186
            if kind in WALKERS:
                cyc = KINDS[kind]['stride'] * u
                fc = -1 if kind == 'chat' else 1
                d = fc * cyc * i / 10
                robot(ctx, x, gy, s, kind, 'happy', 'idle', t=i * 0.1, dist=d, facing=fc, body=dict(desk='primary', android='soft', chat='secondary')[kind])
                _label(ctx, 'phase %.1f' % (i / 10), x, gy + 30, 14)
            elif kind in ('rover', 'wheel'):
                d = i * (22.0 if kind == 'rover' else 30.0)
                robot(ctx, x, gy, s, kind, 'neutral', 'idle', t=i * 0.1, dist=d, body='accent' if kind == 'rover' else 'primary')
                _label(ctx, '%d px, %d deg' % (d, math.degrees(wheel_angle(kind, s, d)) % 360), x, gy + 30, 14)
            else:
                tt = i * 0.5
                robot(ctx, x, gy, s, kind, 'happy', 'idle', t=tt, seed=0, body='secondary')
                look.ink(ctx, lambda: (ctx.move_to(x, gy + 6), ctx.line_to(x, gy + 16)), lw=2)
                _label(ctx, 't %.1f' % tt, x, gy + 36, 14)


def sheet_work(ctx, W, H):
    """the industrial arm picking and placing a crate, its reach, and two swarms"""
    _label(ctx, 'robots.arm: pick and place along arm_path; the crate hangs from the returned grip point', 60, 60, 22, 'l')
    gy = 420
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    cw = 60.0
    box = lambda c, gx, gy_: crate(c, gx, gy_ + cw * 0.42, cw, 'primary', handle=True)      # hangs from its handle
    for i, k in enumerate((0.0, 0.2, 0.5, 0.8, 1.0)):
        x = 130 + i * 320
        a, b = (x + 110, gy - cw * 0.78), (x + 205, gy - 70 - cw * 0.78)
        home = (x + 60, gy - 200)
        look.block(ctx, lambda: C.rrect(ctx, x + 165, gy - 70, 80, 70, 6), 'muted')
        if k <= 0.2:
            box(ctx, a[0], a[1])
            tg, g, h_ = arm_path(home, a, k / 0.2, 0), 1.0 - (k >= 0.2), None
        elif k < 0.8:
            tg, g, h_ = arm_path(a, b, (k - 0.2) / 0.6, 90), 0.0, box
        else:
            box(ctx, b[0], b[1])
            tg, g, h_ = arm_path(b, home, (k - 0.8) / 0.2, 0), 1.0, None
        arm(ctx, x, gy, 280, tg, grip=g, hold=h_)
        _label(ctx, 'k %.1f' % k, x, gy + 36)
    arm(ctx, 1790, gy, 280, (1540, gy - 470), grip=1.0, body='secondary', elbow=-1)
    _label(ctx, 'elbow=-1, too far', 1760, gy + 36)
    _label(ctx, 'robots.swarm: 14 and 24 small bots, every one on its own clock, no twins side by side', 60, gy + 110, 22, 'l')
    for y0, n, s_, sd in ((gy + 270, 14, 150, 1), (gy + 480, 24, 110, 4)):
        swarm(ctx, n, 80, y0, W - 160, 110, s_, t=1.0, seed=sd)
    gy += 880
    _label(ctx, 'robots.conveyor(dist=): a crate drawn at x0 + dist rides the belt', 60, gy - 260, 22, 'l')
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i in range(4):
        d = i * 48.0
        x = 160 + i * 410
        top = conveyor(ctx, x + 60, gy, 280, d)
        for j in (0, 1):
            cx = x + 100 + d - j * 150
            if x + 80 < cx < x + 320:
                crate(ctx, cx, top - 60 * 0.36, 60, 'primary', handle=True)
        _label(ctx, 'dist %d' % d, x + 200, gy + 34, 14)
        if i == 0:
            robot(ctx, x - 40, gy, 190, 'rover', 'happy', 'idle', t=1.0, reach={'r': (x + 68, top - 34)}, look_at=(0.7, 0.2))
        if i == 3:
            tg = (x + 100 + d, top - 60 * 0.78)
            arm(ctx, x + 420, gy, 230, tg, grip=0.0, elbow=-1, body='secondary')


def sheet_states(ctx, W, H):
    """damaged, charging and asleep on every kind, eased in, and the loose effects"""
    _label(ctx, "robots.robot(state=...): 'damaged', 'charging', 'sleep' on the six kinds", 60, 60, 24, 'l')
    for r_, st in enumerate(CONDITIONS):
        gy = 390 + r_ * 310
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        _label(ctx, st, 60, gy - 200, 20, 'l')
        for i, k in enumerate(KINDS):
            robot(ctx, 220 + i * 195, gy, (190, 250, 150, 170, 190, 200)[i], k, t=1.3 + i * 0.7, seed=i, state=st, body=('primary', 'soft', 'secondary', 'accent', 'secondary', 'paper')[i])
        for i, kk in enumerate((0.0, 0.35, 0.7, 1.0)):
            robot(ctx, 1420 + i * 140, gy, 140, 'desk', t=1.3, seed=2, state=st, state_k=kk)
            _label(ctx, 'k %.2f' % kk, 1420 + i * 140, gy + 34, 14)
    gy = 390 + 3 * 310 - 60
    _label(ctx, 'robots.sparks, smoke, battery (levels), glitch: each swells and fades, nothing pops', 60, gy - 120, 20, 'l')
    for i in range(6):
        sparks(ctx, 130 + i * 110, gy, 44, 0.02 + i * 0.08, seed=0, n=1)
    for i in range(4):
        smoke(ctx, 860 + i * 130, gy + 50, 50, i * 0.3, seed=2)
    for i, lv in enumerate((0.1, 0.4, 0.65, 1.0)):
        battery(ctx, 1450 + i * 110, gy, 80, lv)
    gy += 330
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "robots.boot_at(t, 0.3, then='happy') and shutdown_at(t, 0.3): pass the dict to robot(**...)", 60, gy - 215, 20, 'l')
    for i, tt in enumerate((0.2, 0.55, 0.75, 1.2, 1.5, 1.65, 1.9, 2.3)):
        robot(ctx, 120 + i * 138, gy, 150, 'desk', t=tt, **boot_at(tt, 0.3, then='happy'))
        _label(ctx, 't %.2f' % tt, 120 + i * 138, gy + 32, 14)
    for i, tt in enumerate((0.2, 0.6, 0.9, 1.3, 1.7)):
        robot(ctx, 1290 + i * 138, gy, 150, 'wheel', t=tt, body='secondary', **shutdown_at(tt, 0.3, frm='happy'))
        _label(ctx, 't %.2f' % tt, 1290 + i * 138, gy + 32, 14)


def sheet_turns(ctx, W, H):
    """every kind from the front, three-quarter and side, both ways, and a walk seen from the side"""
    _label(ctx, 'robots.robot(turn=): 0 front, 0.5 three-quarter, 1 side, towards facing; last row: a side-view walk', 60, 60, 22, 'l')
    cols = ((0.0, 1), (0.5, 1), (1.0, 1), (0.5, -1), (1.0, -1))
    sizes = dict(desk=190, android=250, chat=150, drone=170, rover=200)
    gy = 330
    for r_, pair in enumerate((('desk', 'chat', 'drone'), ('android', 'rover'))):
        gy = 340 + r_ * 340
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        x = 110
        for kind in pair:
            for tn, fc in cols:
                robot(ctx, x, gy, sizes[kind], kind, 'happy', 'idle', t=1.0, turn=tn, facing=fc, body=dict(desk='primary', android='soft', chat='secondary', drone='accent', rover='primary')[kind])
                _label(ctx, '%.1f %s' % (tn, '>' if fc > 0 else '<'), x, gy + 32, 14)
                x += sizes[kind] * dict(android=0.5, rover=0.75).get(kind, 0.66)
            x += 40
        if r_ == 1:
            for i, (pz, e) in enumerate((('point', 'happy'), ('carry', 'proud'))):
                robot(ctx, x + 60 + i * 170, gy, 190, 'desk', e, pz, t=1.0, turn=1.0, facing=1, body='secondary', hold=(lambda c, gx, gy_: crate(c, gx, gy_)) if pz == 'carry' else None)
                _label(ctx, 'side, ' + pz, x + 60 + i * 170, gy + 32, 14)
    gy = 340 + 2 * 340 + 10
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i in range(10):
        s_ = 250
        d = KINDS['android']['stride'] * s_ / 200 * i / 10
        robot(ctx, 120 + i * 186, gy, s_, 'android', 'happy', 'idle', t=i * 0.1, dist=d, turn=1.0, body='soft')
        _label(ctx, 'phase %.1f' % (i / 10), 120 + i * 186, gy + 32, 14)


def _button(ctx, x, y, lit=0.0):
    """a wall button for the sheet"""
    look.block(ctx, lambda: C.rrect(ctx, x - 26, y - 34, 52, 68, 8), 'paper')
    look.block(ctx, lambda: ctx.arc(x, y, 13, 0, C.TAU), C.mixc(look.S().col('muted'), look.S().col('accent'), lit), shadow=False)


def sheet_reach(ctx, W, H):
    """a claw sent to a point: eased in, at several heights, a hand-over, turned, and robots beside a person"""
    _label(ctx, "robots.robot(reach={'r': (x, y)}, reach_k=): the claw goes to the button, eased in", 60, 60, 22, 'l')
    gy = 400
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i, k in enumerate((0.0, 0.35, 0.7, 1.0)):
        x = 150 + i * 250
        b = (x + 118, gy - 150)
        _button(ctx, b[0], b[1], 1.0 if k >= 1 else 0.0)
        robot(ctx, x, gy, 230, 'desk', 'happy', 'idle', t=1.0, reach={'r': b}, reach_k=k, look_at=(0.7, -0.2))
        _label(ctx, 'reach_k %.2f' % k, x + 30, gy + 34, 14)
    for i, (kind, s_, dy, bd) in enumerate((('desk', 230, 96, 'secondary'), ('desk', 230, 225, 'secondary'), ('android', 300, 250, 'soft'), ('wheel', 230, 190, 'primary'))):
        x = (1140, 1340, 1540, 1750)[i]
        b = (x + 0.36 * s_ + 30, gy - dy)
        _button(ctx, b[0], b[1], 1.0)
        robot(ctx, x, gy, s_, kind, 'happy', 'idle', t=1.0, seed=i, reach={'r': b}, body=bd, look_at=(0.7, -0.3 if dy > 150 else 0.3))
    gy = 800
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'a hand-over (both claws on one point), a turned reach, a wave with the other claw sent away; sizes beside a person', 60, gy - 330, 20, 'l')
    p_ = (322, gy - 92)
    robot(ctx, 190, gy, 230, 'desk', 'happy', 'idle', t=1.0, reach={'r': (p_[0] - 24, p_[1])}, body='soft', look_at=(0.6, 0.3))
    robot(ctx, 430, gy, 150, 'chat', 'joy', 'idle', t=1.0, reach={'l': (p_[0] + 24, p_[1])}, body='secondary', look_at=(-0.6, -0.3))
    crate(ctx, p_[0], p_[1] - 2, 46)
    b = (760, gy - 170)
    _button(ctx, b[0], b[1], 1.0)
    robot(ctx, 640, gy, 230, 'desk', 'neutral', 'idle', t=1.0, turn=0.6, reach={'r': b})
    b = (868, gy - 96)
    _button(ctx, b[0], b[1], 1.0)
    robot(ctx, 980, gy, 230, 'rover', 'wink', 'wave', t=1.0, reach={'l': b}, body='accent')
    try:
        from . import figure
        figure.person(ctx, 1290, gy, 330, 'pop', 'wave', t=1.0)
        lineup(ctx, 1480, gy, 330, ('android', 'desk', 'chat'), gap=0.6, t=1.0, expr='happy')
        _label(ctx, 'a person 330 px, lineup(s=330)', 1560, gy + 34, 14)
    except Exception as e:                                  # the sheet must not depend on the people rig
        _label(ctx, 'figure.person: ' + str(e)[:60], 1480, gy + 34, 14)


def sheet_pet(ctx, W, H):
    """the robot pet: expressions, a trot both ways, sitting down, colours and small sizes"""
    _label(ctx, 'robots.pet: a four-legged robot pet (side view); expressions, then a trot from distance (10 phases)', 60, 60, 22, 'l')
    gy = 330
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i, e in enumerate(('happy', 'joy', 'surprised', 'sad', 'sleepy', 'love', 'error', 'speak')):
        pet(ctx, 140 + i * 235, gy, 190, e, t=0.4 + i * 0.3, seed=i, talk=0.8, body=('primary', 'secondary', 'accent', 'soft')[i % 4], facing=1 if i % 3 else -1)
        _label(ctx, e, 140 + i * 235, gy + 34, 16)
    gy = 640
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    cyc = PET['stride'] * 170 / 200
    for i in range(10):
        pet(ctx, 115 + i * 188, gy, 170, 'happy', t=i * 0.1, dist=cyc * i / 10)
        _label(ctx, 'phase %.1f' % (i / 10), 115 + i * 188, gy + 34, 14)
    gy = 950
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'facing left (4 phases), sit 0..1, and 90 px tall beside a desk bot', 60, gy - 250, 20, 'l')
    for i in range(4):
        pet(ctx, 130 + i * 200, gy, 170, 'joy', t=i * 0.1, dist=-cyc * i / 4, facing=-1, body='secondary')
        _label(ctx, 'phase %.2f' % (i / 4), 130 + i * 200, gy + 34, 14)
    for i, k in enumerate((0.0, 0.35, 0.7, 1.0)):
        pet(ctx, 960 + i * 200, gy, 170, 'happy' if k < 1 else 'proud', t=1.0, sit=C.inout(k), body='accent')
        _label(ctx, 'sit %.2f' % k, 960 + i * 200, gy + 34, 14)
    robot(ctx, 1740, gy, 170, 'desk', 'happy', 'idle', t=1.0, look_at=(0.6, 0.5))
    pet(ctx, 1840, gy, 90, 'joy', t=1.0, facing=-1, body='soft')


def sheet_steps(ctx, W, H):
    """walk_to(): a walk on planned footfalls from standing to standing, eight moments at their real places"""
    _label(ctx, 'robots.walk_to(): standing to standing on planned footfalls; ticks: where a foot was put down', 60, 60, 20, 'l')
    rows = (('android', 250, 0.0, 180, 1740, 'accent', 'front view'), ('desk', 200, 1.0, 1740, 180, 'primary', 'side view (turn=1), going left'), ('chat', 150, 0.0, 180, 1740, 'secondary', 'front view'))
    gy = 80
    for kind, s, turn, x0, x1, col, note in rows:
        gy += s + 100
        dur = 1.0 + abs(x1 - x0) / (1.8 * s)
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        _label(ctx, '%s, %s: %.1f s' % (kind, note, dur), 60, gy - s - 30, 18, 'l')
        falls = set()
        for f in range(int(dur * 120) + 1):
            for px, lf in walk_to(kind, s, f / 120.0, 0.0, dur, x0, x1, turn)['steps']:
                if lf == 0:
                    falls.add(round(px))
        for px in sorted(falls):
            look.ink(ctx, lambda: (ctx.move_to(px, gy + 5), ctx.line_to(px, gy + 15)), lw=2)
        n = 8
        for i in range(n):
            lo, hi = 0.0, dur                                     # the moment it is i/7 of the way
            for _ in range(30):
                mid = (lo + hi) / 2
                if abs(walk_to(kind, s, mid, 0.0, dur, x0, x1, turn)['x'] - x0) < abs(x1 - x0) * (0.0, 0.13, 0.285, 0.44, 0.56, 0.705, 0.87, 1.0)[i]:
                    lo = mid
                else:
                    hi = mid
            tt = 0.0 if i == 0 else dur if i == n - 1 else lo
            m = walk_to(kind, s, tt, 0.0, dur, x0, x1, turn)
            robot(ctx, m['x'], gy, s, kind, 'happy' if 0 < i < n - 1 else 'neutral', 'idle', t=tt, dist=m['dist'], walk=m['walk'], facing=m['facing'], steps=m['steps'], turn=turn, body=col)
            _label(ctx, 't %.2f' % tt, m['x'], gy + 34, 14)


def sheet_tools(ctx, W, H):
    """every wrist tool close up and in use, a tray kept level through a wave, a crane hook with a slung load, a drone docking on a pad"""
    S_ = look.S()
    _label(ctx, "robots.robot(tool=): what sits on a wrist, close up and in use (tool_k = 1: the welder sparks, the screwdriver turns)", 60, 60, 22, 'l')
    limbc, jointc = C.shade(S_.col('muted'), 0.25), C.shade(S_.col('muted'), -0.35)
    kinds = ('desk', 'android', 'drone', 'wheel', 'rover', 'chat', 'desk')
    gy = 560
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    for i, tl in enumerate(TOOLS):
        x = 130 + i * 262
        with C.at(ctx, x - 70, 160, scale=2.3):
            _arm(ctx, ((-6, 0), (10, 0), (30, 0)), 13, limbc, jointc, 0.7, tl, 0.4 + i, i, 1.0, 0.0)
        _label(ctx, tl, x - 30, 236, 18)
        kd = kinds[i]
        a = robot(ctx, x - 30, gy, 250 if kd == 'android' else 200 if kd not in ('chat', 'drone') else 170, kd, 'thinking' if tl in ('welder', 'screwdriver') else 'happy',
                  'present' if tl != 'welder' else blend_pose('present', 'idle', 0.45), t=0.3 + i * 0.37, seed=i, tool={'r': tl}, body=('primary', 'secondary', 'soft')[i % 3])
        if tl == 'tray':
            crate(ctx, a['tool_r'][0], a['tool_r'][1] - 15, 42)
        _label(ctx, kd, x - 30, gy + 30, 14)
    gy = 960
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'a tray stays level, carry to wave: the prop sits on the tool_r anchor', 60, gy - 300, 16, 'l')
    for i, k in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
        x = 120 + i * 168
        a = robot(ctx, x, gy, 190, 'wheel', 'proud', blend_pose('carry', 'wave', k), t=1.0, tool={'r': 'tray'}, dist=40 * k if i else None, body='secondary')
        crate(ctx, a['tool_r'][0], a['tool_r'][1] - 13, 36)
        _label(ctx, 'k %.2f' % k, x, gy + 30, 14)
    _label(ctx, 'crane_hook(): start, mid-run, stop', 940, gy - 300, 16, 'l')
    look.block(ctx, lambda: C.rrect(ctx, 930, gy - 262, 440, 14, 4), 'muted', shadow=False)
    xf = lambda q: travel(q, 1.0, 3.0, 0.0, 700.0)['x']
    for i, tt in enumerate((0.8, 1.5, 2.6, 3.15)):
        x = 985 + i * 110
        sw = swing_at(xf, tt, 150)
        look.block(ctx, lambda: C.rrect(ctx, x - 16, gy - 266, 32, 20, 5), 'ink', shadow=False)
        (hk, ld) = crane_hook(ctx, x, gy - 246, 80, sw, w=44, sling_len=62)
        C.soft_shadow(ctx, ld[0], gy + 2, 24, 5, 0.18)
        _label(ctx, '%d deg' % round(math.degrees(sw)), x, gy + 30, 14)
    _label(ctx, 'pad() + dock_at(): eased descent', 1440, gy - 300, 16, 'l')
    for i, tt in enumerate((0.0, 1.0, 1.5, 2.6)):
        x = 1475 + i * 126
        m = dock_at(tt, 0.0, 2.4, 150.0)
        top = pad(ctx, x, gy, 112, lit=C.lin(tt, 0.2, 1.2), t=tt)
        robot(ctx, x, top, 100, 'drone', 'happy' if tt < 2.4 else 'proud', 'idle', t=tt, seed=1, body='primary', **m)
        _label(ctx, 't %.1f' % tt, x, gy + 30, 14)


def sheet_delivery(ctx, W, H):
    """a drone at height (alt=) carrying a slung crate through a start and a stop, ten moments drawn in place"""
    _label(ctx, 'drone at height (alt=) with robots.sling() and swing_at(): the load lags a start, swings on at the stop', 60, 60, 20, 'l')
    gy, s, alt, L = H - 90, 170, 190, 95
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    xf = lambda q: travel(q, 1.0, 4.0, 0.0, 1300.0)['x']
    for i, tt in enumerate((0.8, 1.6, 2.1, 2.5, 2.8, 3.0, 3.3, 3.7, 4.2, 5.4)):
        x = 120 + i * 186
        m = travel(tt, 1.0, 4.0, 0.0, 1300.0)
        a = robot(ctx, x, gy, s, 'drone', 'happy' if 1.0 < tt < 4.0 else 'neutral', 'idle', t=tt, seed=2, dist=m['dist'], walk=m['walk'], alt=alt, body='secondary')
        sw = swing_at(xf, tt, L)
        sling(ctx, a['belly'][0], a['belly'][1], L, sw)
        _label(ctx, 't %.1f' % tt, x, gy + 28, 14)
        _label(ctx, 'swing %d deg' % round(math.degrees(sw)), x, gy + 48, 14)


def _sil(ctx, fn, col='ink'):
    """draw whatever fn() draws as one flat silhouette in a brand colour"""
    ctx.push_group()
    fn()
    pat = ctx.pop_group()
    C.src(ctx, look.S().col(col))
    ctx.mask(pat)


def sheet_silhouettes(ctx, W, H):
    """every kind as a black silhouette (front, three-quarter, side), the heads alone, and the closest pairs measured"""
    _label(ctx, 'silhouettes: each kind must read from its outline alone (check_silhouettes)', 60, 56, 22, 'l')
    order = ('chat', 'drone', 'wheel', 'desk', 'rover', 'android')
    for r_, (turn, note) in enumerate(((0.0, 'front'), (0.5, 'three-quarter'), (1.0, 'side'))):
        gy = 400 + r_ * 350
        for i, k in enumerate(order):
            x = 190 + i * 240
            s_ = 240 if k != 'android' else 250
            _sil(ctx, lambda: robot(ctx, x, gy, s_, k, 'neutral', 'idle', t=1.0, seed=i, turn=turn, shadow=False))
            _label(ctx, k, x, gy + 28, 14)
        _label(ctx, '%s (turn=%s)' % (note, turn), 60, gy - 290, 16, 'l')
    hx0 = 1690
    _label(ctx, 'the heads alone', hx0, 120, 18)
    for j, k in enumerate(('desk', 'android', 'wheel', 'rover')):
        hcx, hcy, w_, h_ = KINDS[k]['head']
        y = 250 + j * 200
        blk = look.S().col('ink')

        def one():
            with C.at(ctx, hx0, y, scale=1.3):
                _draw_head(ctx, KINDS[k]['style'], 0, 0, w_, h_, 0.0, 1, blk, blk, blk)
        _sil(ctx, one)
        _label(ctx, "%s: '%s'" % (k, KINDS[k]['style']), hx0, y + 76, 14)
    heads = [k for k in KINDS if KINDS[k].get('style')]
    with _plain():
        hm = {k: sil_mask(_head_draw(k)) for k in heads}
        bm = {k: sil_mask(_body_draw(k)) for k in KINDS}
    ph = sorted(((sil_iou(hm[a], hm[b]), a, b) for i, a in enumerate(heads) for b in heads[i + 1:]), reverse=True)[:3]
    pb = sorted(((sil_iou(bm[a], bm[b]), a, b) for i, a in enumerate(KINDS) for b in list(KINDS)[i + 1:]), reverse=True)[:3]
    _label(ctx, 'closest heads: ' + ', '.join('%s/%s %.2f' % (a, b, v) for v, a, b in ph) + ' (limit %.2f)' % SIL['head'], 60, H - 70, 16, 'l')
    _label(ctx, 'closest bodies, front: ' + ', '.join('%s/%s %.2f' % (a, b, v) for v, a, b in pb) + ' (limit %.2f)' % SIL['body'], 60, H - 40, 16, 'l')


def _plot(ctx, x, y, w, h, fns, labels):
    """a small graph of value-over-time curves for a sheet: fns map 0..1 to a value (0 at the bottom line, 1 at the top)"""
    look.ink(ctx, lambda: (ctx.move_to(x, y), ctx.line_to(x, y + h), ctx.line_to(x + w, y + h)), lw=2)
    look.ink(ctx, lambda: (ctx.move_to(x, y), ctx.line_to(x + w, y)), lw=1, col=look.S().col('muted'))
    for i, (fn, lab) in enumerate(zip(fns, labels)):
        col = look.S().col(('primary', 'accent', 'secondary')[i % 3])
        pts = [(x + w * j / 200, y + h - h * fn(j / 200)) for j in range(201)]
        look.ink(ctx, lambda: (ctx.move_to(*pts[0]), [ctx.line_to(*q) for q in pts[1:]]), lw=4, col=col)
        look.label(ctx, lab, x + w + 14, y + 16 + i * 24, 15, col, 'mono', 'l')


def sheet_servo(ctx, W, H):
    """servo() against the organic ease, and every gesture() as a strip of frames, servo above organic"""
    _label(ctx, 'servo motion: quick, a hair past the mark, a dead stop, a held beat (servo, servo_at, gesture)', 60, 56, 21, 'l')
    _plot(ctx, 80, 110, 360, 150, (lambda x: servo(x), lambda x: C.inout(x)), ('servo(x)', 'core.inout(x)'))
    keys = [(0.0, 0.0), (0.15, 0.25), (0.4, 0.5), (0.65, 0.75), (0.9, 1.0)]
    _plot(ctx, 700, 110, 360, 150, (lambda x: servo_at(keys, x * 1.2, dur=0.12), lambda x: servo_at(keys, x * 1.2, dur=0.12, organic=True)),
          ('servo_at: steps and holds', 'organic=True'))
    _label(ctx, '1.2 s', 1060, 290, 14, 'r')
    _label(ctx, '1', 70, 116, 14, 'r'); _label(ctx, '0', 70, 266, 14, 'r')
    rows = (('nod', 'desk', 0.0, 'happy', 190), ('shake', 'android', 0.0, 'deadpan', 230), ('scan', 'rover', 0.0, 'scan', 200),
            ('look', 'wheel', 0.5, 'neutral', 190), ('shrug', 'desk', 0.0, 'deadpan', 150), ('shrug', 'chat', 0.0, 'thinking', 130))
    gy = 330
    for name, kind, turn, e, s_ in rows:
        dur = GESTURES[name][0]
        for org in (False, True):
            if org and name not in ('nod', 'shrug'):
                continue
            gy += s_ + 120
            look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
            _label(ctx, "gesture('%s')%s on %s: 11 frames over %.2f s" % (name, ', organic=True' if org else '', kind, dur), 60, gy - s_ - 62, 16, 'l')
            for i in range(11):
                tt = 1.0 + dur * i / 10
                g = gesture(name, tt, 1.0, organic=org)
                robot(ctx, 120 + i * 172, gy, s_, kind, e, t=tt, seed=2, turn=turn, **dict({'pose': 'idle'}, **g))
                _label(ctx, '%.2f s' % (tt - 1.0), 120 + i * 172, gy + 26, 13)



def sheet_groove(ctx, W, H):
    """groove(): the dance at every beat of its loop (beat 8 is beat 0 again), at 30 fps round one hit, on every kind"""
    _label(ctx, 'robots.groove(t, beat=0.5, count=8): a dance that loops; first frame = last frame', 60, 56, 21, 'l')
    bt = 0.5
    rows = (('desk', 190, [i * bt for i in range(9)], lambda tt: 'beat %d' % round(tt / bt)),
            ('android', 240, [i * bt / 2 for i in range(9)], lambda tt: 'beat %.1f' % (tt / bt)),
            ('desk', 190, [bt - 0.2 + i / 30.0 for i in range(10)], lambda tt: '%+d fr' % round((tt - bt) * 30)))
    notes = ('desk: one frame on each beat of the 8-beat loop', 'android: every half beat', 'desk at 30 fps round the hit on beat 1 (0 fr = ON the beat)')
    gy = 60
    for (kind, s_, times, lab), note in zip(rows, notes):
        gy += s_ + 130
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        _label(ctx, note, 60, gy - s_ - 70, 16, 'l')
        for i, tt in enumerate(times):
            x = 130 + i * (1700 / max(1, len(times) - 1))
            robot(ctx, x, gy, s_, kind, 'joy', t=tt, seed=3, **groove(tt, bt, 8, kind=kind))
            _label(ctx, lab(tt), x, gy + 28, 13)
    gy += 330
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'every kind on beat 4 (point up) and beat 6 (point up, other side); the drone sways instead of dipping', 60, gy - 250, 16, 'l')
    for i, kind in enumerate(('chat', 'wheel', 'rover', 'drone', 'chat', 'wheel', 'rover', 'drone')):
        tt = (4 if i < 4 else 6) * bt
        x = 140 + i * 225
        robot(ctx, x, gy, dict(chat=150, wheel=190, rover=190, drone=170)[kind], kind, 'happy', t=tt, seed=i, body=('primary', 'secondary', 'accent', 'soft')[i % 4], **groove(tt, bt, 8, kind=kind))
        _label(ctx, '%s, beat %d' % (kind, tt / bt), x, gy + 28, 13)



def _bar(ctx, x, y, ang, size, length=3.2, col='accent'):
    """a sheet prop: a short bar (a handle) of `length` hand widths across a hand at x, y"""
    dx, dy = math.cos(ang) * size * length / 2, math.sin(ang) * size * length / 2
    look.block(ctx, lambda: _cap(ctx, x - dx, y - dy, x + dx + 1e-3, y + dy, size * 0.52), col, shadow=False)


def _target(ctx, x, y, r=16):
    """a sheet prop: a round target a robot points at"""
    look.block(ctx, lambda: ctx.arc(x, y, r, 0, C.TAU), 'paper')
    look.block(ctx, lambda: ctx.arc(x, y, r * 0.45, 0, C.TAU), 'accent', shadow=False)


def sheet_hands(ctx, W, H):
    """the android's jointed hands: every shape close up, in the poses, pointing at things, holding things, wrists
    bent, and the elbow seen from the side"""
    S_ = look.S()
    _label(ctx, 'robots.HANDS: the android\'s jointed hand, hanging, raised and held out', 60, 56, 20, 'l')
    limbc, jointc = C.shade(S_.col('muted'), 0.25), C.shade(S_.col('muted'), -0.35)
    for i, nm in enumerate(HANDS):
        x = 150 + i * 225
        for j, (ang, lat, wx, wy) in enumerate(((90, 1.0, 0, 215), (-90, -1.0, 0, 430), (0, -1.0, -20, 610))):
            with C.at(ctx, x + wx, wy, scale=3.0):
                a = math.radians(ang)
                _arm(ctx, ((-34 * math.cos(a), -34 * math.sin(a)), (-17 * math.cos(a), -17 * math.sin(a)), (0, 0)), 12, limbc, jointc, 0.5, 'hand', hand=HANDS[nm], lat=lat)
        _label(ctx, "'%s'" % nm, x, 690, 16)
    gy = 1080
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "each pose's own hands (blended with the pose): idle, wave, point, think, cheer, carry, hips, present", 60, gy - 345, 16, 'l')
    for i, pz in enumerate(('idle', 'wave', 'point', 'think', 'cheer', 'carry', 'hips', 'present')):
        x = 115 + i * 225
        robot(ctx, x, gy, 260, 'android', 'happy', pz, t=1.0, seed=i, body='soft', hold=(lambda c, gx, gy_: crate(c, gx, gy_, 44)) if pz == 'carry' else None)
        _label(ctx, pz, x, gy + 28, 14)
    gy = 1500
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "aim={'r': target}: the arm and the index finger point at it (aim_k 0, 0.5, 1; then other targets, the left hand, from the side)", 60, gy - 330, 16, 'l')
    cases = ((150, 0.0, (300, gy - 290), 'r', 0.0), (420, 0.5, (570, gy - 290), 'r', 0.0), (690, 1.0, (840, gy - 290), 'r', 0.0),
             (960, 1.0, (1120, gy - 30), 'r', 0.0), (1320, 1.0, (1170, gy - 300), 'l', 0.0), (1500, 1.0, (1640, gy - 200), 'r', 1.0), (1750, 1.0, (1850, gy - 330), 'r', 1.0))
    for i, (x, k, tg, key, turn) in enumerate(cases):
        _target(ctx, *tg)
        robot(ctx, x, gy, 280, 'android', 'happy', 'idle', t=1.0, seed=i, body='soft', aim={key: tg}, aim_k=k, turn=turn, look_at=look_to((x, gy - 260), tg))
        _label(ctx, 'aim_k %.1f' % k if i < 3 else ('side view' if turn else key + ' hand'), x, gy + 28, 13)
    gy = 1920
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "held={'r': fn}: a bar in the hand, wrist={'r': -60, 0, 60}; a thumbs-up; the elbow from the side folds forwards only (carry, reach)", 60, gy - 330, 16, 'l')
    for i, wb in enumerate((-60, 0, 60)):
        x = 120 + i * 260
        robot(ctx, x, gy, 260, 'android', 'happy', blend_pose('idle', dict(POSES['present'], r=(40, 55)), 1.0), t=1.0, seed=i, body='soft', hand={'r': 'grip'}, wrist={'r': wb},
              held={'r': lambda c, gx, gy_, ang, sz: _bar(c, gx, gy_, ang, sz)})
        _label(ctx, 'wrist %+d' % wb, x, gy + 28, 13)
    robot(ctx, 900, gy, 260, 'android', 'joy', blend_pose('idle', dict(POSES['present'], r=(40, 75)), 1.0), t=1.0, body='soft', hand={'r': 'thumbs'})
    _label(ctx, "hand 'thumbs'", 900, gy + 28, 13)
    for i, (pz, turn, fc) in enumerate((('carry', 1.0, 1), ('carry', 0.5, 1), ('type', 1.0, -1), ('think', 1.0, 1))):
        x = 1150 + i * 210
        robot(ctx, x, gy, 280, 'android', 'happy', pz, t=1.0, seed=i, body='soft', turn=turn, facing=fc, hold=(lambda c, gx, gy_: crate(c, gx, gy_, 40)) if pz == 'carry' else None)
        _label(ctx, '%s, turn %.1f' % (pz, turn), x, gy + 28, 13)


def _path_marks(ctx, pts, col='muted'):
    """a sheet mark: a route's path as a dotted line on the floor, a ring on each corner"""
    S_ = look.S()
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / 14))
        for j in range(n + 1):
            C.circle(ctx, C.mix(ax, bx, j / n), C.mix(ay, by, j / n), 2.6, S_.col(col))
    for px, py in pts[1:-1]:
        look.ink(ctx, lambda: ctx.arc(px, py, 9, 0, C.TAU), lw=2.5, col=S_.col('accent'))


def sheet_route(ctx, W, H):
    """route(): along a path with corners, walking, rolling and hovering; slowing into the corners; a settle at the stop"""
    S_ = look.S()
    _label(ctx, 'robots.route(): along a path of floor points; it turns to the way it goes', 60, 56, 20, 'l')
    path0 = [(50, 300), (370, 300), (370, 420), (90, 470)]
    for c, (kind, sz, col) in enumerate((('android', 150, 'soft'), ('rover', 120, 'secondary'), ('drone', 110, 'primary'))):
        ox = 40 + c * 630
        pts = [(ox + px, 60 + py) for px, py in path0]
        _path_marks(ctx, pts)
        end = route(kind, sz, 0.0, 0.0, pts)['end']
        tab = _route_table(kind, sz, pts, ROUTE_SPEED[kind], ROUTE['depth'], ROUTE['corner'], ROUTE['spin'])
        t_go = 0.7 * ROUTE['step'] if kind in WALKERS else 0.0
        times = [t_go + tab['T'][int(tab['n'] * k)] for k in (0.0, 0.2, 0.4, 0.6, 0.8)] + [end]          # evenly along the way
        for j, tt in enumerate(times):
            m = route(kind, sz, tt, 0.0, pts)
            if m['steps']:
                for fx_, lf, fy_ in m['steps']:
                    if lf == 0:
                        C.circle(ctx, fx_, fy_ + 2, 4, S_.col('accent'))
            al = 0.45 if j < len(times) - 1 else 1.0
            C.group(ctx, lambda: robot(ctx, m['x'], m['y'], sz, kind, 'happy', t=tt, seed=c, dist=m['dist'], walk=m['walk'], facing=m['facing'],
                                       turn=m['turn'], lean=m['lean'], crouch=m['crouch'], steps=m['steps'], body=col, alt=40 if kind == 'drone' else 0.0), al)
        _label(ctx, '%s: %.1f s, six moments evenly along the way' % (kind, end), ox + 230, 580, 15)
    gy = 960
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'from 0.8 s before a corner to 0.6 s after it, every 0.2 s (feet that are down marked on the floor: they never move); the stop', 60, gy - 300, 16, 'l')
    pts = [(0, 0), (700, 0), (700, 300)]
    kind, sz = 'android', 220
    tab = _route_table(kind, sz, pts, ROUTE_SPEED[kind], ROUTE['depth'], ROUTE['corner'], ROUTE['spin'])
    i_c = min(range(tab['n'] + 1), key=lambda i: math.dist(tab['pt'][i], (700, 0)))
    tcn = 0.7 * ROUTE['step'] + tab['T'][i_c]
    end = route(kind, sz, 0.0, 0.0, pts)['end']
    shots = [tcn + d for d in (-0.8, -0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6)] + [end - 0.15, end + 0.1, end + 0.35, end + 0.7]
    for j, tt in enumerate(shots):
        m = route(kind, sz, tt, 0.0, pts)
        cx = 110 + j * 152
        ox, oy = cx - m['x'], gy - 40 - m['y']
        if m['steps']:
            for fx_, lf, fy_ in m['steps']:
                if lf == 0:
                    look.block(ctx, lambda: C.rrect(ctx, fx_ + ox - 12, fy_ + oy, 24, 6, 3), 'accent', shadow=False)
        robot(ctx, m['x'] + ox, m['y'] + oy, sz, kind, 'happy', t=tt, dist=m['dist'], walk=m['walk'], facing=m['facing'], turn=m['turn'],
              lean=m['lean'], crouch=m['crouch'], steps=[(a + ox, b, c + oy) for a, b, c in m['steps']], body='soft')
        _label(ctx, ('%+.1f s' % (tt - tcn)) if j < 8 else ('stop %+.2f' % (tt - end)), cx, gy + 26, 13)
    gy = 1430
    _label(ctx, 'speed (share of cruising) on a route with three corners: it eases off for each and runs out to a stop; the lean at a stop', 60, gy - 380, 16, 'l')
    pts = [(0, 0), (900, 0), (900, 300), (200, 360), (200, 60)]
    fns, labs = [], []
    for kind in ('android', 'rover', 'drone'):
        tab = _route_table(kind, 200, pts, ROUTE_SPEED[kind], ROUTE['depth'], ROUTE['corner'], ROUTE['spin'])
        T = tab['T'][-1]
        fns.append(lambda k, tab=tab, T=T: _route_at(tab, _route_s(tab, k * T))[2] / tab['vmax'])
        labs.append('%s (%.1f s)' % (kind, T))
    _plot(ctx, 80, gy - 320, 1000, 260, fns, labs)
    end = route('wheel', 200, 0.0, 0.0, [(0, 0), (900, 0)])['end']
    lean_ = lambda k: 0.5 + route('wheel', 200, end - 1.0 + 3.5 * k, 0.0, [(0, 0), (900, 0)])['lean'] * 5
    _plot(ctx, 1290, gy - 320, 400, 260, [lean_], ['lean (wheel)'])
    _label(ctx, 'from 1 s before the stop to 2.5 s after', 1490, gy - 30, 13)


def _bolt_panel(ctx, x, y, w=120, h=90):
    """a sheet prop: a panel on the wall with a bolt in the middle; returns the bolt's centre"""
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - h / 2, w, h, 10), 'paper')
    look.block(ctx, lambda: _rpoly(ctx, [(x + 11 * math.cos(a), y + 11 * math.sin(a)) for a in [i * C.TAU / 6 for i in range(6)]], 2), 'muted', shadow=False)
    return x, y


def _plant(ctx, x, y, s=1.0, grow=0.0):
    """a sheet prop: a potted sprout standing on x, y that perks up with grow 0..1"""
    S_ = look.S()
    look.block(ctx, lambda: _rpoly(ctx, [(x - 34 * s, y - 56 * s), (x + 34 * s, y - 56 * s), (x + 26 * s, y), (x - 26 * s, y)], 6 * s), 'accent')
    for sgn in (-1, 1):
        a = -math.pi / 2 + sgn * (0.75 - 0.35 * grow)
        lx, ly = x + 46 * s * math.cos(a), y - 56 * s + 46 * s * math.sin(a)
        look.ink(ctx, lambda: (ctx.move_to(x, y - 56 * s), ctx.line_to(lx, ly)), lw=4 * s, col=S_.col('secondary'))
        look.block(ctx, lambda: ctx.arc(lx, ly, 13 * s, 0, C.TAU), 'secondary', shadow=False)


def sheet_gear(ctx, W, H):
    """GEAR: the hand tools a robot works with, close up idle and at work, in an android's hand, and clamped in a claw"""
    _label(ctx, 'robots.GEAR: hand tools in the robots\' own manner, idle and at work (k 0, 1)', 60, 56, 20, 'l')
    for i, nm in enumerate(GEAR):
        for j, k in enumerate((0.0, 1.0)):
            x = 130 + i * 370 + j * 160
            y = 250 if nm not in ('broom', 'can') else (150 if nm == 'broom' else 170)
            gear(ctx, nm, x, y, -math.pi / 2 if nm in ('broom',) else (0.0 if nm == 'can' else math.pi / 2), 22, t=1.3, k=k, seed=i, lead=1, floor=400 if nm == 'can' else None)
        _label(ctx, "'%s'" % nm, 210 + i * 370, 430, 16)
    gy = 960
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "at work in an android's hand: held={'r': holding(name, t, k)}", 60, gy - 450, 16, 'l')
    bx, by = _bolt_panel(ctx, 300, gy - 300)
    robot(ctx, 120, gy, 330, 'android', 'happy', 'idle', t=1.3, body='soft', reach={'r': (bx - 30, by + 32)}, hand={'r': 'grip'}, wrist={'r': 30},
          held={'r': holding('wrench', 1.3, 1.0, 1)}, look_at=look_to((120, gy - 300), (bx, by)))
    crate(ctx, 760, gy - 26, 72)
    robot(ctx, 520, gy, 330, 'android', 'thinking', 'idle', t=1.3, body='soft', aim={'r': (760, gy - 30)}, hand={'r': 'grip'},
          held={'r': holding('scanner', 1.3, 1.0, 2)}, look_at=look_to((520, gy - 300), (760, gy - 30)))
    robot(ctx, 980, gy, 330, 'android', 'happy', blend_pose('idle', dict(POSES['idle'], r=(25, 100)), 1.0), t=1.3, body='soft', turn=0.3,
          hand={'r': 'grip'}, wrist={'r': 70}, held={'r': holding('tablet', 1.3, 1.0, 3)}, look_at=(0.6, 0.1))
    robot(ctx, 1270, gy, 330, 'android', 'happy', blend_pose('idle', dict(POSES['idle'], r=(20, 30)), 1.0), t=1.3, body='soft', turn=0.6,
          hand={'r': 'grip'}, wrist={'r': 60}, held={'r': holding('broom', 1.3, 1.0, 4, floor=gy)}, look_at=(0.6, 0.6))
    _plant(ctx, 1800, gy, 1.2, 0.5)
    robot(ctx, 1600, gy, 330, 'android', 'joy', blend_pose('idle', dict(POSES['idle'], r=(36, 12)), 1.0), t=1.3, body='soft', turn=0.5,
          hand={'r': 'grip'}, held={'r': holding('can', 1.3, 1.0, 5, floor=gy - 70)}, look_at=(0.7, 0.6))
    for i, nm in enumerate(GEAR):
        _label(ctx, nm, (120, 520, 980, 1270, 1600)[i], gy + 28, 14)
    gy = 1440
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "clamped in a claw: robot(..., tool={'r': name}, tool_k=1) on the other kinds", 60, gy - 400, 16, 'l')
    for i, (kind, nm, sz) in enumerate((('desk', 'wrench', 280), ('rover', 'scanner', 280), ('chat', 'tablet', 220), ('wheel', 'broom', 300), ('desk', 'can', 280))):
        x = 150 + i * 370
        robot(ctx, x, gy, sz, kind, 'happy', blend_pose('idle', dict(POSES['idle'], r=(62, 28)), 1.0), t=1.3, seed=i, tool={'r': nm}, tool_k=1.0,
              body=('primary', 'secondary', 'accent', 'soft', 'primary')[i])
        _label(ctx, '%s, %s' % (kind, nm), x, gy + 28, 14)


def sheet_holds(ctx, W, H):
    """elbow='down' against the default for reaches under the shoulder, and things held in both hands (hold2): a box,
    a tablet that lights, a broom that sweeps, on the android and the claw kinds"""
    _label(ctx, "elbow={'r': 'down'}: a reach under the shoulder hangs the elbow (lower row); 'out', the default, lifts it", 60, 50, 18, 'l')
    cases = ((60, 40), (45, 65), (25, 80), (5, 85), (-20, 75))
    for j, mode in enumerate(('out', 'down')):
        gy = 300 + j * 250
        look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
        for i, (dx, dy) in enumerate(cases):
            for m, (kind, s_, x0) in enumerate((('android', 210, 110), ('desk', 170, 1060))):
                x = x0 + i * 180
                K = KINDS[kind]
                sh = (x + K['sho'][0] * s_ / 200, gy + K['sho'][1] * s_ / 200)
                tg = (sh[0] + dx * s_ / 200 * (0.8 if kind == 'desk' else 1.0), sh[1] + dy * s_ / 200 * (0.65 if kind == 'desk' else 1.0))
                _target(ctx, *tg, r=7)
                robot(ctx, x, gy, s_, kind, 'happy', 'idle', t=1.0, seed=i, body='soft' if kind == 'android' else 'secondary', reach={'r': tg}, elbow={'r': mode},
                      hand={'r': 'grip'} if kind == 'android' else None)
        _label(ctx, "elbow='%s'" % mode, W - 60, gy - 210, 16, 'r')
    gy = 940
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, "robot(..., **hold2(name, x, y, s, t=, k=)): a box, a tablet (k lights it), a broom that sweeps, turned 0.3", 60, gy - 360, 18, 'l')
    row = (('box', 0.0, 0.0, 0.0), ('tablet', 1.0, 0.0, 0.0), ('broom', 1.0, 0.1, 0.0), ('broom', 1.0, 0.38, 0.0), ('broom', 1.0, 0.66, 0.0), ('box', 0.0, 0.0, 0.3), ('tablet', 1.0, 0.5, 0.3))
    for i, (nm, k, tt, turn) in enumerate(row):
        x = 140 + i * 265
        kw = hold2(nm, x, gy, 300, t=tt, k=k, seed=i, turn=turn)
        robot(ctx, x, gy, 300, 'android', 'happy', 'idle', t=1.0 + tt, seed=i, body='soft', turn=turn, look_at=(0.0, 0.7), **kw)
        _label(ctx, '%s%s' % (nm, (', t %.2f' % tt) if nm == 'broom' else (', turn 0.3' if turn else '')), x, gy + 28, 14)
    gy = 1300
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'the claw kinds: a wide body holds it wider, a short reach holds a broom flatter', 60, gy - 300, 18, 'l')
    for i, (kind, nm, s_, bd) in enumerate((('desk', 'box', 240, 'primary'), ('rover', 'tablet', 240, 'secondary'), ('wheel', 'box', 250, 'soft'),
                                             ('chat', 'tablet', 200, 'accent'), ('desk', 'broom', 240, 'secondary'), ('rover', 'broom', 240, 'primary'), ('wheel', 'broom', 250, 'secondary'))):
        x = 150 + i * 265
        kw = hold2(nm, x, gy, s_, kind=kind, t=0.3, k=1.0, seed=i)
        robot(ctx, x, gy, s_, kind, 'happy', 'idle', t=1.0, seed=i, body=bd, **kw)
        _label(ctx, '%s, %s' % (kind, nm), x, gy + 28, 14)


def sheet_depth(ctx, W, H):
    """turn 0..2 (the back view), a route on a floor in perspective (route(horizon=)), and a walk straight away"""
    S_ = look.S()
    _label(ctx, "robot(turn=): 0 front, 1 side, 2 from behind (past side on the front fades round and the back comes in)", 60, 40, 18, 'l')
    gy = 320
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    turns = (0.0, 0.5, 1.0, 1.25, 1.5, 1.75, 2.0)
    for j, (kind, sz, bd) in enumerate((('android', 220, 'soft'), ('desk', 190, 'primary'))):
        for i, tn in enumerate(turns):
            x = 90 + j * 920 + i * 128
            robot(ctx, x, gy, sz, kind, 'happy', 'idle', t=1.0, seed=i, turn=tn, body=bd)
            _label(ctx, '%.2f' % tn, x, gy + 24, 13)
    hz, top = 440, 380
    _label(ctx, "route(..., horizon=): the floor in perspective; it shrinks going away and is seen from behind", 60, top, 18, 'l')
    look.ink(ctx, lambda: (ctx.move_to(40, hz), ctx.line_to(W - 40, hz)), lw=2, col=C.shade(S_.col('ink'), 0.6))
    for gx in range(-1200, W + 1300, 260):
        look.ink(ctx, lambda: (ctx.move_to(W / 2, hz), ctx.line_to(gx, 1060)), lw=1, col=C.shade(S_.col('ink'), 0.75))
    pts = [(260, 1020), (1300, 1020), (1300, 720), (760, 690), (760, 880)]
    _path_marks(ctx, pts)
    for kind, sz, bd, ph in (('android', 250, 'soft', 0.0), ):
        end = route(kind, sz, 0.0, 0.0, pts, horizon=hz, vanish=W / 2)['end']
        times = [end * k / 15 for k in range(16)]
        ms = [(tt, route(kind, sz, tt, 0.0, pts, horizon=hz, vanish=W / 2)) for tt in times]
        for j, (tt, m) in sorted(enumerate(ms), key=lambda jm: jm[1][1]['y']):
            al = 1.0 if j in (0, 3, 6, 15) else 0.4
            C.group(ctx, lambda: robot(ctx, m['x'], m['y'], m['s'], kind, 'happy', t=tt, dist=m['dist'], walk=m['walk'], facing=m['facing'], turn=m['turn'],
                                       lean=m['lean'], crouch=m['crouch'], steps=m['steps'], body=bd), al)
        _label(ctx, '%s: %.1f s, sixteen moments evenly in time: the far legs are as long on the floor, shorter on the screen' % (kind, end), 60, 1050, 14, 'l')
    gy = H - 50
    look.ink(ctx, lambda: (ctx.move_to(40, gy), ctx.line_to(W - 40, gy)), lw=3)
    _label(ctx, 'walking straight away, every 0.1 s: the knees bend away from us, the far foot lifts higher on the screen', 60, gy - 330, 16, 'l')
    away = [(960, gy), (960, gy - 400)]
    for f in range(12):
        tt = 0.6 + f * 0.1
        m = route('android', 250, tt, 0.0, away, horizon=gy - 700, vanish=960)
        cx = 100 + f * 156
        ox, oy = cx - m['x'], 0.0
        robot(ctx, m['x'] + ox, m['y'] + oy, m['s'], 'android', 'happy', t=tt, dist=m['dist'], walk=m['walk'], facing=m['facing'], turn=m['turn'],
              lean=m['lean'], crouch=m['crouch'], steps=[(a + ox, b, c + oy) for a, b, c in m['steps']], body='soft')


SHEETS = [('screens', sheet_screens, 1920, 1560), ('family', sheet_family, 1920, 1080), ('poses', sheet_poses, 1920, 1600),
          ('gaits', sheet_gaits, 1920, 2010),
          ('work', sheet_work, 1920, 1380),
          ('states', sheet_states, 1920, 1640),
          ('turns', sheet_turns, 1920, 1090),
          ('reach', sheet_reach, 1920, 880),
          ('pet', sheet_pet, 1920, 1010),
          ('steps', sheet_steps, 1920, 1020),
          ('delivery', sheet_delivery, 1920, 640),
          ('tools', sheet_tools, 1920, 1020),
          ('silhouettes', sheet_silhouettes, 1920, 1250),
          ('servo', sheet_servo, 1920, 2600),
          ('groove', sheet_groove, 1920, 1450),
          ('hands', sheet_hands, 1920, 1980),
          ('route', sheet_route, 1920, 1450),
          ('gear', sheet_gear, 1920, 1500),
          ('together', sheet_together, 1920, 1500),
          ('holds', sheet_holds, 1920, 1360),
          ('depth', sheet_depth, 1920, 1500)]


def main(out, only=()):
    """draw every sheet on two brands (or only the named ones) and run the checks; returns the paths written"""
    import os, cairo
    from . import style
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    root = os.path.dirname(C.KIT)
    stem = out[:-4] if out.endswith('.png') else out
    paths = []
    for name, fn, W, H in SHEETS:
        if only and name not in only:
            continue
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H * 2)
        ctx = cairo.Context(surf)
        for j, brand in enumerate(('blank', 'kerfuffle')):
            st = style.load(os.path.join(root, 'examples', brand, 'brand.json'))
            ctx.save(); ctx.translate(0, j * H)
            ctx.rectangle(0, 0, W, H); ctx.clip()
            C.src(ctx, st.bg); ctx.paint()
            fn(ctx, W, H)
            _label(ctx, 'brand: ' + brand, W - 40, 26, 16, 'r')
            ctx.restore()
        p = '%s-%s.png' % (stem, name)
        surf.write_to_png(p); paths.append(p); print(p)
    looks = [n for n in ('chalkboard', 'blueprint', 'synthwave-80s', 'watercolour', 'pixel-art', 'glass', 'crayon', 'paper-cutout')
             if os.path.exists(os.path.join(root, 'styles', n, 'brand.json'))]
    if looks and (not only or 'looks' in only):                                                # the same robots in other looks: nothing is redrawn
        W, H = 1920, 330
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H * len(looks))
        ctx = cairo.Context(surf)
        for j, n in enumerate(looks):
            st = style.load(os.path.join(root, 'styles', n, 'brand.json'))
            ctx.save(); ctx.translate(0, j * H)
            ctx.rectangle(0, 0, W, H); ctx.clip()
            C.src(ctx, st.bg); ctx.paint()
            lineup(ctx, 140, 300, 240, t=1.0, expr='happy', gap=1.05)
            robot(ctx, 1210, 300, 200, 'desk', 'joy', 'wave', t=1.0, dist=40)
            robot(ctx, 1410, 300, 200, 'rover', t=1.0, state='damaged')
            arm(ctx, 1640, 300, 220, (1740, 150))
            look.label(ctx, n, W - 30, 34, 18, st.on('bg'), 'mono', 'r')
            ctx.restore()
        p = stem + '-looks.png'
        surf.write_to_png(p); paths.append(p); print(p)
    bad = 0
    for chk in CHECKS:
        ok, msg = chk()
        print(('ok   ' if ok else 'FAIL ') + msg)
        bad += not ok
    if bad:
        raise SystemExit('%d robot check(s) failed' % bad)
    return paths


if __name__ == '__main__':
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else 'out/robots.png', sys.argv[2:])
