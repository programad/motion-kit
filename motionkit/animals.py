"""Animals: one quadruped skeleton, many animals. A dog, a cat, a horse, a cow, a sheep, a goat and a pig are
parameter sets of the same rig (spine, neck, head, four two-bone legs solved by IK, a tail chain, ears), so every
gait, pose and expression works on all of them, and a new animal is a new entry in `KINDS`.

    animals.animal(ctx, x, y, 220, 'dog', t=t)                                  # stands, breathes, blinks
    animals.animal(ctx, x0 + d, y, 220, 'horse', dist=d, gait='trot', t=t)      # d = px covered: feet stay planted
    animals.animal(ctx, x, y, 160, 'cat', pose=animals.blend('stand', 'sit', k), expr='happy', t=t)
    animals.animal(ctx, x, y, 220, 'dog', expr='angry', talk=bark, flip=True)   # faces left
    animals.bird(ctx, x, y, 90, mode='fly', t=t)                                # also 'walk' (dist=) and 'perch'

x, y is the ground under the middle of the body; `size` is the height at the withers (the top of the shoulders)
in px. `SCALE` holds real heights, so a cast is drawn to scale: size = px_per_metre * SCALE[kind].
Side view facing right; `flip=True` faces left. Colours are brand colour NAMES (`coat=`), shaded here.

    python -m motionkit.animals out/animals.png      # the review sheets on two brands, and the checks
"""
import math, os, sys
from . import core as C
from . import look
from . import faces

_SLACK = 1.006                              # a standing leg is this much longer than hip to ankle: nearly straight
_HOCK = 1.07                                # the hind leg stands bent: the hock sits back of the line from hip to foot
_STRETCH = 1.085                            # a leg at full stride may be this much longer than at rest (cartoon IK)
U = 300.0                                   # the rig is authored with the withers 300 units above the ground
TAU = C.TAU

# lengths are fractions of the height at the withers; a_* are angles in radians
KINDS = {
    'dog': dict(prof=dict(tuck=0.42, breast=0.08, dip=0.05), body=0.95, chest=0.24, rump=0.2, neck=0.36, a_neck=0.95, neck_r=(0.17, 0.125), head=0.165, a_head=0.12,
                muzzle=0.25, muzzle_r=0.08, ear=('flop', 0.26, 0.125, 2.6), tail=(0.55, 0.95, 0.14, 0.05, 0.022),
                leg_w=(0.075, 0.052), paw=(0.13, 0.055), stride=0.8, coat='accent', eye=0.034),
    'cat': dict(cheek=0.6, prof=dict(dip=-0.06, tuck=0.2, wither=0.0, croup=0.06), body=0.92, chest=0.25, rump=0.24, neck=0.24, a_neck=0.75, neck_r=(0.2, 0.17), head=0.235, a_head=0.05,
                muzzle=0.1, muzzle_r=0.09, ear=('point', 0.23, 0.2, 0.2), tail=(0.95, 0.35, 0.26, 0.055, 0.04),
                leg_w=(0.075, 0.055), paw=(0.13, 0.055), stride=0.75, coat='muted', eye=0.04, whiskers=True),
    'horse': dict(flare=True, prof=dict(wither=0.1, dip=0.12, croup=0.06, tuck=0.2, breast=0.1), body=0.8, chest=0.205, rump=0.21, neck=0.54, a_neck=0.88, neck_r=(0.18, 0.1), head=0.105, a_head=0.85,
                  muzzle=0.27, muzzle_r=0.07, ear=('point', 0.12, 0.075, 0.05), tail=(0.62, -1.15, -0.06, 0.075, 0.05),
                  leg_w=(0.055, 0.036), paw=(0.085, 0.06), hoof=True, stride=0.95, coat='primary', eye=0.027,
                  mane=True, dark_tail=True),
    'cow': dict(prof=dict(dip=0.04, wither=0.08, croup=0.08, tuck=0.06, sag=0.05, breast=0.12), body=1.02, chest=0.275, rump=0.265, neck=0.3, a_neck=0.3, neck_r=(0.2, 0.15), head=0.135, a_head=0.62,
                muzzle=0.21, muzzle_r=0.1, ear=('leaf', 0.17, 0.1, 1.25), tail=(0.62, -1.4, -0.02, 0.022, 0.018),
                leg_w=(0.07, 0.05), paw=(0.1, 0.06), hoof=True, stride=0.8, coat='paper', eye=0.024, horns=0.14,
                patches=True, tuft=True, nose='soft'),
    'sheep': dict(body=0.82, chest=0.29, rump=0.29, neck=0.25, a_neck=0.6, neck_r=(0.17, 0.13), head=0.12, a_head=0.5,
                  muzzle=0.17, muzzle_r=0.085, ear=('leaf', 0.15, 0.085, 1.7), tail=(0.12, -0.6, 0.0, 0.05, 0.04),
                  leg_w=(0.045, 0.036), paw=(0.075, 0.05), hoof=True, stride=0.6, coat='paper', eye=0.022, wool=True,
                  skin='ink'),
    'goat': dict(prof=dict(tuck=0.2, sag=0.04, croup=0.06), body=0.9, chest=0.23, rump=0.22, neck=0.33, a_neck=0.9, neck_r=(0.15, 0.1), head=0.115, a_head=0.45,
                 muzzle=0.19, muzzle_r=0.075, ear=('leaf', 0.16, 0.08, 1.75), tail=(0.14, 1.1, 0.1, 0.045, 0.03),
                 leg_w=(0.05, 0.036), paw=(0.075, 0.05), hoof=True, stride=0.7, coat='secondary', eye=0.024, horns=0.2,
                 beard=True),
    'pig': dict(prof=dict(dip=-0.04, tuck=0.04, sag=0.06, wither=0.0), body=1.0, chest=0.33, rump=0.325, neck=0.2, a_neck=0.12, neck_r=(0.29, 0.22), head=0.2, a_head=0.22,
                muzzle=0.17, muzzle_r=0.105, ear=('point', 0.2, 0.17, 0.75), tail=(0.3, 0.9, 1.15, 0.024, 0.018),
                leg_w=(0.08, 0.06), paw=(0.09, 0.055), hoof=True, stride=0.55, coat='soft', eye=0.022, snout=True),
    'fox': dict(cheek=0.8, mask=True, prof=dict(tuck=0.38, dip=0.03, breast=0.06), body=0.98, chest=0.2, rump=0.18, neck=0.3, a_neck=0.7, neck_r=(0.15, 0.115), head=0.155, a_head=0.15,
                muzzle=0.23, muzzle_r=0.055, ear=('point', 0.2, 0.15, 0.25), tail=(0.72, -0.6, 0.11, 0.055, 0.1),
                leg_w=(0.06, 0.042), paw=(0.11, 0.05), stride=0.85, coat='primary', eye=0.032, dark_legs=True, tuft=True),
    'bear': dict(prof=dict(wither=0.14, dip=0.02, tuck=0.08, sag=0.03, croup=0.0), body=0.85, chest=0.34, rump=0.34, neck=0.26, a_neck=0.3, neck_r=(0.28, 0.2), head=0.2, a_head=0.3,
                 muzzle=0.17, muzzle_r=0.09, ear=('leaf', 0.1, 0.12, 0.3), tail=(0.08, 0.2, 0.0, 0.05, 0.04),
                 leg_w=(0.11, 0.09), paw=(0.17, 0.07), stride=0.7, coat='muted', eye=0.024),
    'deer': dict(prof=dict(tuck=0.36, wither=0.06, dip=0.08, breast=0.1, croup=0.06), body=0.78, chest=0.19, rump=0.2, neck=0.44, a_neck=1.05, neck_r=(0.14, 0.085), head=0.1, a_head=0.4,
                 muzzle=0.19, muzzle_r=0.06, ear=('leaf', 0.17, 0.09, 1.0), tail=(0.1, 0.9, 0.0, 0.04, 0.03),
                 leg_w=(0.042, 0.028), paw=(0.07, 0.05), hoof=True, stride=0.95, coat='accent', eye=0.026, horns=0.26, antlers=True),
    'mouse': dict(prof=dict(dip=-0.1, tuck=0.0, wither=0.0), body=1.1, chest=0.34, rump=0.36, neck=0.2, a_neck=0.25, neck_r=(0.3, 0.22), head=0.25, a_head=0.2,
                  muzzle=0.2, muzzle_r=0.07, ear=('leaf', 0.24, 0.3, 0.35), tail=(1.3, 0.15, 0.09, 0.03, 0.015),
                  leg_w=(0.075, 0.06), paw=(0.16, 0.06), stride=0.6, coat='muted', eye=0.04, whiskers=True),
    'lion': dict(mask=True, prof=dict(tuck=0.36, wither=0.08, dip=0.08, breast=0.08), body=0.98, chest=0.27, rump=0.23, neck=0.3, a_neck=0.7, neck_r=(0.2, 0.17), head=0.2, a_head=0.12,
                 muzzle=0.13, muzzle_r=0.1, ear=('leaf', 0.09, 0.11, 0.35), tail=(0.85, -0.9, 0.2, 0.03, 0.025),
                 leg_w=(0.09, 0.07), paw=(0.16, 0.065), stride=0.85, coat='accent', eye=0.028, tuft=True, ruff=True),
    'giraffe': dict(prof=dict(wither=0.12, dip=0.0, tuck=0.3, breast=0.15, croup=0.0), body=0.52, chest=0.15, rump=0.14, neck=0.72, a_neck=1.22, neck_r=(0.1, 0.055), head=0.065, a_head=0.45,
                    muzzle=0.13, muzzle_r=0.04, ear=('leaf', 0.08, 0.04, 1.2), tail=(0.36, -1.35, -0.02, 0.014, 0.012),
                    leg_w=(0.04, 0.026), paw=(0.05, 0.035), hoof=True, stride=0.9, coat='accent', eye=0.016, horns=0.05,
                    patches=True, tuft=True),
}

# the outline of the trunk, as fractions of the chest / rump radius: dip = the back sinks between withers and croup
# (negative = it arches), wither / croup = they stand above the back, tuck = the belly rises toward the flank,
# sag = the belly hangs, breast = the chest comes forward of the shoulder. A kind overrides what differs: `prof=`.
_PROF = dict(dip=0.07, wither=0.05, croup=0.03, tuck=0.24, sag=0.0, breast=0.0)

# the height at the withers in metres, to draw a cast to scale
SCALE = {'dog': 0.55, 'cat': 0.26, 'horse': 1.55, 'cow': 1.4, 'sheep': 0.7, 'goat': 0.72, 'pig': 0.65, 'fox': 0.4, 'bear': 1.0,
         'deer': 1.0, 'mouse': 0.06, 'lion': 1.1, 'giraffe': 3.0}

# sh, hip: how far the shoulders / the hips drop to the ground (0..1); f_foot, h_foot: the feet move forward
# (0..1 of what the leg can reach along the ground); h_fold 1 = the hind leg folds under the body; neck, head: radians (neck + lifts, head
# + lowers the nose); tuck 0..1 brings the hips under the body (a sitting back is steep); neck_down 0..1 lowers the neck to graze; ear -1 up .. +1 back; tail: radians up
POSES = {
    'stand':   {},
    'sit':     dict(sh=0.05, tuck=0.2, hip=1.0, h_fold=1.0, h_foot=0.16, neck=0.16, head=-0.05, tail=-0.5),
    'lie':     dict(sh=1.0, hip=1.0, h_fold=1.0, f_foot=1.0, h_foot=0.6, neck=-0.25, tail=-0.7),
    'eat':     dict(sh=0.1, neck_down=1.0, tail=-0.1),
    'look_up': dict(neck=0.22, head=-0.65, ear=0.5),
    'alert':   dict(neck=0.26, head=-0.12, ear=-1.0, tail=0.45),
}
_POSE_KEYS = ('tuck', 'sh', 'hip', 'f_foot', 'h_foot', 'h_fold', 'neck', 'head', 'neck_down', 'ear', 'tail')

# phase offsets of (near hind, near fore, far hind, far fore) and the share of a cycle a foot is on the ground
GAITS = {
    'walk': ((0.0, 0.25, 0.5, 0.75), 0.68, 0.07),      # four-beat, lateral sequence: hind, then the fore of that side
    'trot': ((0.0, 0.5, 0.5, 0.0), 0.5, 0.11),         # diagonal pairs together
    'gallop': ((0.0, 0.48, 0.1, 0.6), 0.3, 0.17),      # hind pair, then fore pair; the back stays level (no bounce)
}

# name: (eye, brow, mouth curve -1 frown .. +1 smile, jaw open, ears -1 up .. +1 back / 2 droop, tail wag, tail lift)
EXPRESSIONS = {
    'neutral':   ('dot', None, 0.3, 0.0, 0.0, 0.25, 0.0),
    'happy':     ('arc', None, 1.0, 0.3, -0.6, 1.0, 0.25),
    'sad':       ('dot', 'sad', -1.0, 0.0, 2.0, 0.0, -0.7),
    'angry':     ('dot', 'angry', -0.7, 0.12, 1.0, 0.0, 0.2),
    'surprised': ('wide', 'up', 0.0, 0.45, -1.0, 0.0, 0.35),
    'sleepy':    ('closed', None, 0.1, 0.0, 2.0, 0.0, -0.6),
    'love':      ('heart', None, 1.0, 0.15, -0.3, 1.0, 0.3),
    'worried':   ('dot', 'sad', -0.4, 0.05, 1.0, 0.0, -0.5),
}


def _expr(expr):
    """an expression name, or (from, to, k) on the way between two: the numbers ease, the eye changes behind a blink"""
    if isinstance(expr, str):
        return EXPRESSIONS[expr] + (False,)
    a, b, k = EXPRESSIONS[expr[0]], EXPRESSIONS[expr[1]], C.inout(C.clamp(expr[2]))
    ea, eb = (min(a[4], 1.6), min(b[4], 1.6))                    # droop eases through "back"
    ear = C.mix(ea, eb, k) if 0 < k < 1 else (a[4] if k <= 0 else b[4])
    now = a if k < 0.5 else b
    return (now[0], now[1], C.mix(a[2], b[2], k), C.mix(a[3], b[3], k), ear, C.mix(a[5], b[5], k), C.mix(a[6], b[6], k),
            abs(k - 0.5) < 0.2 and a[0] != b[0])


def acting(keys, t, dur=0.3):
    """the expression at time t from a list of (time, name): pass the result as expr=. Each change eases over
    `dur` seconds (ears, tail and mouth move, the eye changes behind a blink): nothing pops."""
    cur = keys[0][1]
    for i, (t0, name) in enumerate(keys):
        if t >= t0 + dur:
            cur = name
        elif t >= t0 and i > 0:
            return (keys[i - 1][1], name, (t - t0) / dur)
    return cur


def blend(a, b, k):
    """the pose between two poses (names or dicts), k = 0..1 eased, so an animal sits down instead of popping"""
    a = POSES[a] if isinstance(a, str) else a
    b = POSES[b] if isinstance(b, str) else b
    k0 = C.clamp(k)
    k = C.inout(k0)
    out = {key: C.mix(a.get(key, 0.0), b.get(key, 0.0), k) for key in _POSE_KEYS}
    out['_ab'] = ({kk: v for kk, v in a.items() if kk != '_ab'}, {kk: v for kk, v in b.items() if kk != '_ab'}, k0)
    return out


def _two_bone(a, b, l1, l2, s):
    """the joint between a and b for bones l1 and l2 (they stretch a few percent at full reach). s = +1 / -1: the side it bends to; values between flatten it
    (the fold changes sides without a pop). Returns (joint, end); the end falls short when b is out of reach."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1e-6
    if d > (l1 + l2) * 0.9995:                                  # a little stretch, so a standing leg can be straight
        k = min(d / ((l1 + l2) * 0.9995), _STRETCH)
        l1, l2 = l1 * k, l2 * k
    reach = (l1 + l2) * 0.9999
    if d > reach:
        b = (a[0] + dx / d * reach, a[1] + dy / d * reach); d = reach
        dx, dy = b[0] - a[0], b[1] - a[1]
    d = max(d, abs(l1 - l2) + 1e-6)
    along = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - along * along, 0.0))
    ux, uy = dx / d, dy / d
    return (a[0] + ux * along - uy * h * s, a[1] + uy * along + ux * h * s), b


def stride_of(kind, size, gait='walk'):
    """px of ground one full cycle of the gait covers at this size (the legs are never asked to reach further)"""
    p = KINDS[kind]
    beta = GAITS[gait][1]
    top = 1 - 0.03 - max(p['chest'], p['rump']) * 1.2 - p['paw'][1]
    slack = math.sqrt((top * _SLACK * (_STRETCH - 0.005)) ** 2 - top ** 2)             # how far a foot can go fore and aft of its hip
    k = {'walk': 1.0, 'trot': 1.25, 'gallop': 2.0}.get(gait, 1.0)
    return min(p['stride'] * k, 2 * slack / beta * 0.92) * size


def rig(kind='dog', pose='stand', dist=None, gait='walk', t=0.0, seed=0, expr='neutral', ears=None, settle=0.0):
    """the skeleton in rig units (withers at -300, ground at 0, facing +x): every joint, for drawing and for checks.
    dist: ground covered in rig units (None = it stands still). settle 0..1: it comes to a halt from that step."""
    p = KINDS[kind]
    po = blend(pose, pose, 0) if isinstance(pose, str) else {k: pose.get(k, 0.0) for k in _POSE_KEYS}
    ex = _expr(expr)
    L = lambda v: v * U
    chest, rump, body = L(p['chest']), L(p['rump']), L(p['body'])
    breath = 1 + 0.022 * math.sin(t * 1.7 + seed)               # breathing widens the chest; nothing bobs
    ph_h = L(p['paw'][1])
    legs = ((U - L(0.03) - rump * 1.2 - ph_h) * _HOCK, (U - chest * 1.2 - ph_h) * _SLACK)     # hind, fore: nearly straight when it stands

    def stance_of(q):
        """shoulders, hips and the four resting feet of a pose. The hind feet are the anchor: to sit, the hips come
        down over them and the shoulders come back, and the forefeet step back under the shoulders."""
        sy = C.mix(-(U - chest), -chest, q.get('sh', 0.0))
        hy_ = C.mix(-(U - L(0.03) - rump), -rump, q.get('hip', 0.0))
        sp = max(body * (1 - q.get('tuck', 0.0)), abs(hy_ - sy) * 1.2)       # a sitting back leans, it never stands upright
        hp = (-body / 2, hy_)
        sh_ = (hp[0] + math.sqrt(max(sp ** 2 - (hy_ - sy) ** 2, 1.0)), sy)
        xs = []
        for i_, (top_, home_) in enumerate(((hp, hp[0] - L(0.02)), (sh_, sh_[0] + L(0.015)), (hp, hp[0] + L(0.05)), (sh_, sh_[0] - L(0.05)))):
            fwd = q.get('h_foot', 0.0) if i_ % 2 == 0 else q.get('f_foot', 0.0)
            if fwd:                                             # the foot goes forward along the ground, within reach
                ty = top_[1] + (rump if i_ % 2 == 0 else chest) * 0.2
                home_ = C.mix(home_, top_[0] + 0.995 * math.sqrt(max(legs[i_ % 2] ** 2 - (ty + ph_h) ** 2, 0.0)) - (L(0.05) if i_ >= 2 else 0), fwd)
            xs.append(home_)
        return sh_, hp, xs

    sh, hip, homes = stance_of(po)
    offs, beta, lift = GAITS[gait]
    Ls = stride_of(kind, U, gait)
    cyc = (dist / Ls) if dist is not None else 0.0
    live = (1 - C.inout(C.clamp(settle))) if dist is not None else 0.0      # how much of the gait is left while it halts
    # the spine works in a gallop: it arches as the hind feet come under (the hips come forward), and stretches as the
    # forefeet reach. The back changes shape; the shoulders stay at their height (no bounce).
    flex = math.cos(TAU * (cyc - 0.9)) * live if gait == 'gallop' else 0.0
    if flex:
        hip = (hip[0] + flex * body * 0.075, hip[1]); sh = (sh[0] - flex * body * 0.015, sh[1])
    step_lift = [0.0] * 4
    ab = pose.get('_ab') if isinstance(pose, dict) else None
    if ab:                                                      # between two poses a foot that must move takes a step:
        xa, xb = stance_of(ab[0])[2], stance_of(ab[1])[2]       # it lifts, goes, lands; the near one first
        for i in range(4):
            if abs(xa[i] - xb[i]) > 2.0:
                u = C.lin(ab[2], 0.08, 0.62) if i < 2 else C.lin(ab[2], 0.38, 0.92)
                homes[i] = C.mix(xa[i], xb[i], C.inout(u))
                step_lift[i] = L(0.05) * math.sin(math.pi * u) ** 2
    f_top = (sh[0], sh[1] + chest * 0.2)
    h_top = (hip[0], hip[1] + rump * 0.2)
    feet = []
    for i, (name, top) in enumerate((('nh', h_top), ('nf', f_top), ('fh', h_top), ('ff', f_top))):
        home = homes[i]
        leg = legs[i % 2]
        fx, fy, stance = home, -step_lift[i], step_lift[i] < 0.5
        if dist is not None:
            home = (-body / 2 if i % 2 == 0 else body / 2) + (L(0.01) if i < 2 else -L(0.01))
            fy, stance = 0.0, True
            ph = (cyc + offs[i]) % 1.0
            if ph < beta:
                fx = home + beta * Ls / 2 - ph * Ls             # on the ground: it goes back as fast as the body goes on
            else:
                u = (ph - beta) / (1 - beta)
                fx = home - beta * Ls / 2 + beta * Ls * C.inout(u)
                fy = -L(lift) * math.sin(math.pi * u) ** 2
                stance = False
        if dist is not None and settle > 0:                     # coming to a halt: each foot steps to where it stands
            u = C.lin(settle, 0.05, 0.6) if i < 2 else C.lin(settle, 0.4, 0.95)
            far_off = abs(fx - homes[i]) > 3.0
            fx = C.mix(fx, homes[i], C.inout(u))
            fy = C.mix(fy, 0.0, C.inout(u)) - (L(0.045) * math.sin(math.pi * u) ** 2 if far_off else 0.0)
            stance = fy > -0.5
        hind = i % 2 == 0
        ankle = (fx, fy - ph_h)
        bend = (1 - 2 * C.smooth(C.clamp(po['h_fold'] * 2.5))) if hind else -1.0    # it folds early, while the leg is still straight         # hock points back, the fore knee points forward
        joint, end = _two_bone(top, ankle, leg * (0.5 if hind else 0.52), leg * (0.5 if hind else 0.48), bend)
        feet.append(dict(name=name, top=top, joint=joint, ankle=end, ground=(end[0], end[1] + ph_h), stance=stance,
                         hind=hind, far=i >= 2))
    step = math.sin(TAU * 2 * cyc) if dist is not None else 0.0
    nb = (sh[0] + chest * 0.25, sh[1] - chest * 0.3)
    nl = L(p['neck']) * (1 + 0.4 * po['neck_down'])
    a_head = C.mix(p['a_head'], 1.15, po['neck_down']) + po['head']
    a_neck = p['a_neck'] + po['neck']
    if po['neck_down']:                                         # graze: the neck goes down until the lips reach the ground
        reach = L(p['head']) * 0.5 + L(p['muzzle']) + L(p['muzzle_r'])
        lo, hi = -1.35, a_neck
        for _ in range(24):
            mid = (lo + hi) / 2
            if nb[1] - nl * math.sin(mid) + reach * math.sin(1.15 + po['head']) > -L(p['muzzle_r']) * 0.4:
                lo = mid
            else:
                hi = mid
        a_neck = C.mix(a_neck, lo, po['neck_down'])
    # the head nods, not the body: twice a cycle in a walk (down as a forefoot takes the weight), hardly in a trot,
    # once a stride with the spine in a gallop; the face stays level because the head turns against the neck
    nod = {'walk': 0.065 * math.sin(TAU * 2 * cyc + 0.6), 'trot': 0.015 * step}.get(gait, 0.07 * flex) * live
    stop = 0.12 * math.sin(math.pi * settle) * (1 - settle) if dist is not None else 0.0   # the feet stop, the head goes on a little
    a_neck += nod - stop + 0.012 * math.sin(t * 1.1 + seed)
    a_head += 0.6 * nod - 0.5 * stop
    ear_swing = 0.0
    if dist is not None:                                        # ears follow: they lag the nod, and swing on when it stops
        ear_swing = (0.12 if p['ear'][0] == 'flop' else 0.04) * math.sin(TAU * 2 * cyc - 0.5) * live \
            - 0.5 * math.sin(max(0.0, settle * TAU * 1.3 - 0.4)) * (1 - settle) ** 2
    hd = (nb[0] + nl * math.cos(a_neck), nb[1] - nl * math.sin(a_neck))
    ear = ex[4] if ears is None else {'up': -1.0, 'rest': 0.0, 'back': 1.0, 'droop': 2.0}.get(ears, ears)
    ear = ear + po['ear'] if ear < 1.5 else ear
    tl = p['tail']
    wag = ex[5]
    chain = [(hip[0] - rump * 0.8, hip[1] - rump * 0.35)]
    n = 6
    a0 = tl[1] + po['tail'] + ex[6] * (0.5 if tl[1] > 0 else 0.15)
    for j in range(n):
        sway = (0.10 + 0.32 * wag) * math.sin(t * (2.2 + 9 * wag) + seed - j * 0.55) * (j + 1) / n   # follow-through
        if dist is not None:
            sway += 0.10 * math.sin(TAU * 2 * cyc - j * 0.6) * (j + 1) / n * live
            # the body stops, the tail goes on: every link starts a little after the one before, and it dies out
            sway += 0.55 * math.sin(max(0.0, settle * TAU * 1.5 - j * 0.3)) * (1 - settle) ** 2 * (j + 1) / n
        a = a0 + tl[2] * j + sway
        q = chain[-1]
        chain.append((q[0] - L(tl[0]) / n * math.cos(a), min(q[1] - L(tl[0]) / n * math.sin(a), -L(tl[3]))))   # it lies on the ground, never in it
    return dict(kind=kind, p=p, sh=sh, hip=hip, flex=flex, ear_swing=ear_swing, breath=(breath - 1) / 0.022, chest=chest * breath, rump=rump, feet=feet, neck_base=nb, head=hd,
                a_head=a_head, a_neck=a_neck, ear=ear, tail=chain, stride=Ls, expr=expr, fold=po['h_fold'], back=((sh[0] + hip[0]) / 2,
                (sh[1] + hip[1]) / 2 - (chest + rump) / 2), paw_h=ph_h)


def _pos(v):
    if (v[0][0] * v[1][1] - v[1][0] * v[0][1]) + (v[1][0] * v[2][1] - v[2][0] * v[1][1]) + \
       (v[2][0] * v[3][1] - v[3][0] * v[2][1]) + (v[3][0] * v[0][1] - v[0][0] * v[3][1]) < 0:
        v.reverse()
    return v


def _cap(ctx, a, b, ra, rb):
    """adds a tapered capsule to the path as ONE outline (two arcs and their tangents), so a manner that draws
    every outline (a hatch, a sketch) shows a limb and not two discs and a strip"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    ctx.new_sub_path()
    if d <= abs(ra - rb) + 1e-6:                                # one end swallows the other
        c, r = (a, ra) if ra >= rb else (b, rb)
        ctx.arc(c[0], c[1], r, 0, TAU); ctx.close_path()
        return
    th = math.atan2(dy, dx)
    be = math.acos(C.clamp((ra - rb) / d, -1.0, 1.0))
    ctx.arc(a[0], a[1], ra, th + be, th + TAU - be)
    ctx.arc(b[0], b[1], rb, th - be, th + be)
    ctx.close_path()


def _chain(ctx, pts, radii):
    """adds a limb through several joints to the path as ONE outline: round where it bends outward, a clean corner
    where it bends inward, round ends. radii: the half width at every joint."""
    pts = [p for i, p in enumerate(pts) if i == 0 or math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1e-4]
    radii = list(radii)[:len(pts)]
    if len(pts) < 2:
        ctx.new_sub_path(); ctx.arc(pts[0][0], pts[0][1], radii[0], 0, TAU); ctx.close_path()
        return
    th = [math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0]) for i in range(len(pts) - 1)]
    n = len(th)
    def off(i, a, side):
        return (pts[i][0] + radii[i] * math.cos(a + side * math.pi / 2), pts[i][1] + radii[i] * math.sin(a + side * math.pi / 2))
    def turn(i):
        return (th[i] - th[i - 1] + math.pi) % TAU - math.pi
    def corner(i, side):
        d = turn(i)
        m = (th[i - 1] + d / 2) + side * math.pi / 2
        r = radii[i] / max(math.cos(d / 2), 0.4)
        return (pts[i][0] + r * math.cos(m), pts[i][1] + r * math.sin(m))
    # wound the same way as an arc from 0 to TAU, so it unions with the discs and capsules beside it
    ctx.new_sub_path(); ctx.move_to(*off(0, th[0], -1))
    for i in range(1, n):                                         # out along one side
        if turn(i) > 0:
            ctx.arc(pts[i][0], pts[i][1], radii[i], th[i - 1] - math.pi / 2, th[i - 1] + turn(i) - math.pi / 2)
        else:
            ctx.line_to(*corner(i, -1))
    ctx.arc(pts[-1][0], pts[-1][1], radii[-1], th[-1] - math.pi / 2, th[-1] + math.pi / 2)
    for i in range(n - 1, 0, -1):                                 # and back along the other
        if turn(i) < 0:
            ctx.arc(pts[i][0], pts[i][1], radii[i], th[i - 1] + turn(i) + math.pi / 2, th[i - 1] + math.pi / 2)
        else:
            ctx.line_to(*corner(i, 1))
    ctx.arc(pts[0][0], pts[0][1], radii[0], th[0] + math.pi / 2, th[0] + 3 * math.pi / 2)
    ctx.close_path()


def _spline(ctx, pts):
    """adds a closed smooth curve through the points to the path as ONE outline. Every handle is a third of its own
    chord, so two points close together never throw a loop."""
    n = len(pts)
    def tan(i):
        a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    ctx.new_sub_path(); ctx.move_to(*pts[0])
    for i in range(n):
        p1, p2 = pts[i], pts[(i + 1) % n]
        h = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 3
        t1, t2 = tan(i), tan(i + 1)
        ctx.curve_to(p1[0] + t1[0] * h, p1[1] + t1[1] * h, p2[0] - t2[0] * h, p2[1] - t2[1] * h, p2[0], p2[1])
    ctx.close_path()


def body_outline(g):
    """the trunk and the neck of a rig as one ring of points (rig units): withers, back, croup, buttock, thigh, flank,
    belly, brisket, breast, throat, the end of the neck, crest. `_PROF` and the kind's `prof=` shape it."""
    p = g['p']
    pf = dict(_PROF); pf.update(p.get('prof', {}))
    sh, hip, rc, rr = g['sh'], g['hip'], g['chest'], g['rump']
    B = math.hypot(sh[0] - hip[0], sh[1] - hip[1]) or 1e-6
    ex, ey = (sh[0] - hip[0]) / B, (sh[1] - hip[1]) / B
    nx, ny = ey, -ex                                            # up, out of the back
    P = lambda u, v: (hip[0] + ex * u + nx * v, hip[1] + ey * u + ny * v)
    nb, hd = g['neck_base'], g['head']
    nl = math.hypot(hd[0] - nb[0], hd[1] - nb[1]) or 1e-6
    dx, dy = (hd[0] - nb[0]) / nl, (hd[1] - nb[1]) / nl
    mx, my = dy, -dx                                            # the side of the crest
    r0, r1 = p['neck_r'][0] * U, p['neck_r'][1] * U
    def out(q):                                                 # the neck never dents the chest: a point inside it goes to its rim
        d = math.hypot(q[0] - sh[0], q[1] - sh[1]) or 1e-6
        k = max(1.0, rc * 1.03 / d)
        return (sh[0] + (q[0] - sh[0]) * k, sh[1] + (q[1] - sh[1]) * k)
    rn = C.mix(r0, r1, 0.4)
    c1 = out((nb[0] + dx * nl * 0.36 + mx * rn, nb[1] + dy * nl * 0.36 + my * rn))
    t1 = out((nb[0] + dx * nl * 0.44 - mx * rn, nb[1] + dy * nl * 0.44 - my * rn))
    c2 = (hd[0] + mx * r1, hd[1] + my * r1); t2 = (hd[0] - mx * r1, hd[1] - my * r1)
    tip = (hd[0] + dx * r1 * 0.7, hd[1] + dy * r1 * 0.7)
    pf['dip'] -= 0.3 * g.get('flex', 0.0)                       # arched when it gathers, hollow when it stretches
    pf['tuck'] += 0.08 * g.get('flex', 0.0)
    pf['sag'] += 0.035 * g.get('breath', 0.0)                    # it breathes with the belly, the back stays where it is
    fl = rr * (1 - pf['tuck'])
    back = (c1[0] - hip[0]) * ex + (c1[1] - hip[1]) * ey - (B - 0.02 * rc)      # an upright neck: the crest stays ahead of the withers
    if back < 0:
        c1 = (c1[0] - back * ex, c1[1] - back * ey)
    # round the chest the order is brisket, breast, throat: a neck that hangs (grazing) takes the breast down with it
    ang = lambda q: math.atan2(-((q[0] - sh[0]) * nx + (q[1] - sh[1]) * ny), (q[0] - sh[0]) * ex + (q[1] - sh[1]) * ey)
    polar = lambda r, a: (sh[0] + r * (math.cos(a) * ex - math.sin(a) * nx), sh[1] + r * (math.cos(a) * ey - math.sin(a) * ny))
    a1 = ang(t1)
    if a1 > 1.1:
        t1 = polar(math.hypot(t1[0] - sh[0], t1[1] - sh[1]), 1.1)
    if ang(t2) > 1.1 and math.hypot(t2[0] - sh[0], t2[1] - sh[1]) < rc * 2.2:
        t2 = polar(max(math.hypot(t2[0] - sh[0], t2[1] - sh[1]), math.hypot(t1[0] - sh[0], t1[1] - sh[1]) * 1.03), 1.1)
    breast = polar(rc * (0.955 + pf['breast']), C.clamp(min(a1, 1.1) + 0.25, 0.23, 1.35))
    return [(q[0], min(q[1], 0.0)) for q in [P(B - 0.12 * rc, rc * (1 + pf['wither'])), P(B * 0.5, (rc + rr) / 2 * (1 - pf['dip'])), P(0.05 * rr, rr * (1 + pf['croup'])),
            P(-0.78 * rr, 0.6 * rr), P(-1.0 * rr, -0.12 * rr), P(-0.62 * rr, -0.84 * rr), P(0.45 * rr + 0.12 * B, -fl),
            P(B * 0.58, -C.mix(fl, rc, 0.7) * (1 + pf['sag'])), P(B + 0.05 * rc, -rc * 1.03), breast,
            t1, t2, tip, c2, c1]]


def _line(ctx, fn, w, col=None):
    ctx.new_path(); fn()
    if C.hand_on():
        C.wobble_path(ctx)
    C.stroke(ctx, look.S().ink if col is None else col, w)


def _leaf(ctx, base, a, ln, w, sharp):
    """an ear: a leaf from its base along angle a (0 = up, growing toward the tail)"""
    ux, uy = -math.sin(a), -math.cos(a)
    nx, ny = -uy, ux
    tip = (base[0] + ux * ln, base[1] + uy * ln)
    b0 = (base[0] + nx * w / 2, base[1] + ny * w / 2); b1 = (base[0] - nx * w / 2, base[1] - ny * w / 2)
    k = 0.35 if sharp else 0.75
    m0 = (b0[0] + ux * ln * 0.6 + nx * w * k * 0.5, b0[1] + uy * ln * 0.6 + ny * w * k * 0.5)
    m1 = (b1[0] + ux * ln * 0.6 - nx * w * k * 0.5, b1[1] + uy * ln * 0.6 - ny * w * k * 0.5)
    ctx.new_sub_path(); ctx.move_to(*b0)
    if sharp:
        ctx.curve_to(*m0, *tip, *tip); ctx.curve_to(*tip, *m1, *b1)
    else:
        t0 = (tip[0] + nx * w * 0.4, tip[1] + ny * w * 0.4); t1 = (tip[0] - nx * w * 0.4, tip[1] - ny * w * 0.4)
        ctx.curve_to(*m0, *t0, *tip); ctx.curve_to(*t1, *m1, *b1)
    ctx.close_path()


def _eye(ctx, exy, er, kind, brow, lw, fink, look_at=(0.0, 0.0), t=0.0, seed=0, heart='primary'):
    """one eye from the side, by kind (dot, wide, arc, closed, line, heart), with its brow; it blinks by itself"""
    s = look.S()
    gx, gy = look_at[0] * er * 0.45, look_at[1] * er * 0.45
    if kind in ('dot', 'wide') and faces.blink(t, seed) < 0.35:
        kind = 'line'
    if kind == 'dot':
        C.circle(ctx, exy[0] + gx, exy[1] + gy, er, fink)
        C.circle(ctx, exy[0] + gx + er * 0.3, exy[1] + gy - er * 0.35, er * 0.3, s.paper if fink == s.ink else s.ink)
    elif kind == 'wide':
        look.block(ctx, lambda: C.oval(ctx, exy[0], exy[1], er * 1.75, er * 1.75), 'paper', shadow=False, lw=3)
        C.circle(ctx, exy[0] + gx * 1.6, exy[1] + gy * 1.6, er * 0.8, s.ink)
    elif kind == 'arc':
        _line(ctx, lambda: ctx.arc(exy[0], exy[1] + er * 0.5, er * 1.25, math.pi * 1.12, math.pi * 1.88), lw, fink)
    elif kind == 'closed':
        _line(ctx, lambda: ctx.arc(exy[0], exy[1] - er * 0.7, er * 1.25, math.pi * 0.14, math.pi * 0.86), lw, fink)
    elif kind == 'line':
        _line(ctx, lambda: (ctx.move_to(exy[0] - er * 1.1, exy[1]), ctx.line_to(exy[0] + er * 1.1, exy[1])), lw, fink)
    elif kind == 'heart':
        ctx.new_path(); C.heart_path(ctx, exy[0], exy[1] - er * 0.3, er * 1.8); C.fill(ctx, s.col(heart))
    if brow:
        tilt = {'sad': -0.45, 'angry': 0.5, 'up': 0.0}[brow]      # the end toward the nose goes down (angry) or up (sad)
        by = exy[1] - er * (2.9 if brow == 'up' else 2.1)
        _line(ctx, lambda: (ctx.move_to(exy[0] - er * 1.5, by - math.sin(tilt) * er * 1.5),
                            ctx.line_to(exy[0] + er * 1.5, by + math.sin(tilt) * er * 1.5)), lw, fink)


def animal(ctx, x, y, size, kind='dog', pose='stand', t=0.0, dist=None, gait='walk', expr='neutral', look_at=(0.0, 0.0),
           talk=0.0, chew=0.0, ears=None, flip=False, coat=None, seed=0, shadow=True, tag=None, tint=0.0, settle=0.0,
           markings=(), collar=None):
    """a four-legged animal from the side. x, y: the ground under its middle; size: height at the withers in px.
    kind: a name of KINDS. pose: a name of POSES or a `blend(...)`. dist: px of ground covered so far (pass it and
    move x by the same amount: the feet stay planted); gait 'walk', 'trot' or 'gallop'. settle: 0..1 over about half a second
    after it stops (keep passing the last dist): every foot steps to where it stands, so the halt does not pop. expr: a name of EXPRESSIONS.
    talk 0..1 opens the mouth (bark, meow, neigh); chew 0..1 grinds the jaw; ears 'up' | 'rest' | 'back' | 'droop'
    overrides the expression's ears. coat: a brand colour name; tint: -0.2..0.2 darker / lighter (a herd).
    markings: any of 'patches', 'stripes', 'socks', 'none' (so two of a kind differ); collar: a brand colour name.
    expr may also be `acting(...)`, which eases from one expression to the next. Returns the rig, for `anchor`."""
    if size < 1:
        return None
    k = size / U
    g = rig(kind, pose, None if dist is None else dist / k, gait, t, seed, expr, ears, settle)
    p = g['p']
    s = look.S()
    coat = s.col(coat or p['coat'])
    if (coat[0] + coat[1] + coat[2]) / 3 > 0.93:                 # a white coat still needs to stand off white paper
        coat = C.mixc(coat, s.col('muted'), 0.1)
    coat = C.shade(coat, tint) if tint else coat
    far = C.shade(coat, -0.24)
    skin = C.mixc(s.col(p['skin']), coat, 0.12) if p.get('skin') else coat
    legc = skin if p.get('wool') else coat
    stock = C.mixc(s.ink, coat, 0.35)
    dark = C.mixc(s.ink, coat, 0.25)
    light = C.mixc(coat, s.paper, 0.55)
    L = lambda v: v * U
    eye, brow, curve, jaw, _, _, _, shut = _expr(expr)
    if shut:
        eye, brow = 'line', None
    ctx.save(); ctx.translate(x, y); ctx.scale(-k if flip else k, k)
    C.log_box(ctx, g['hip'][0] - g['rump'] - 20, -U - 40, g['head'][0] - g['hip'][0] + g['rump'] + L(p['muzzle']) + 60,
              U + 40, tag or kind)
    if shadow:
        C.soft_shadow(ctx, (g['sh'][0] + g['hip'][0]) / 2, 2, L(p['body']) * 0.62 + g['chest'], 15, 0.22)
    w0, w1 = L(p['leg_w'][0]), L(p['leg_w'][1])
    pl, phh = L(p['paw'][0]), g['paw_h']

    def leg(f, col):
        a, j, e = f['top'], f['joint'], f['ankle']
        # the width at every joint: a thigh (or a shoulder), the muscle under it, the hock (or the knee), the thin
        # cannon, the fetlock; then the paw or the hoof
        pts = [a, C_mid(a, j, 0.55), j, C_mid(j, e, 0.45), e]
        rad = [w0 * 1.9, w0 * 1.45, (w0 + w1) * 0.5, w1 * 0.84, w1] if f['hind'] else [w0 * 1.5, w0 * 1.2, (w0 + w1) * 0.52, w1 * 0.84, w1]
        def path():
            if not p.get('hoof'):
                pr = phh * 0.7
                _chain(ctx, pts + [(e[0] + pl * 0.62, e[1] + phh - pr)], rad + [pr])
            else:
                _chain(ctx, pts, rad[:-1] + [w1 * 1.08])
                C.poly(ctx, _pos([(e[0] - w1, e[1] - 2), (e[0] + w1, e[1] - 2), (e[0] + w1 * 1.25 + pl * 0.12, e[1] + phh),
                                  (e[0] - w1 * 1.15, e[1] + phh)]))
        look.block(ctx, path, col, shadow=False)
        if p.get('dark_legs'):                                    # stockings from the hock and the knee down
            pr = phh * 0.7
            look.block(ctx, lambda: _chain(ctx, [C_mid(a, j, 0.9), j, pts[3], e, (e[0] + pl * 0.62, e[1] + phh - pr)],
                                           [rad[2] * 1.1, rad[2] * 1.04, rad[3] * 1.04, w1 * 1.04, pr * 1.03]),
                       C.shade(stock, -0.24 if f['far'] else 0.0), shadow=False)
        if 'socks' in markings and not p.get('hoof'):
            pr = phh * 0.62
            look.block(ctx, lambda: _chain(ctx, [C_mid(j, e, 0.6), e, (e[0] + pl * 0.62, e[1] + phh - pr)], [w1 * 1.05, w1, pr]),
                       C.shade(light, -0.24 if f['far'] else 0.0), shadow=False)
        if p.get('hoof'):
            look.block(ctx, lambda: C.poly(ctx, [(e[0] - w1 * 1.02, e[1] + phh * 0.3), (e[0] + w1 * 1.08, e[1] + phh * 0.3),
                                                 (e[0] + w1 * 1.25 + pl * 0.12, e[1] + phh), (e[0] - w1 * 1.15, e[1] + phh)]),
                       C.mixc(s.ink, col, 0.3), shadow=False, outline=False)

    for f in g['feet']:
        if f['far']:
            leg(f, C.shade(legc, -0.24))
    # ---- the tail: a chain, every link a little later than the one before
    tl = p['tail']; ch = g['tail']; n = len(ch) - 1
    tcol = dark if p.get('dark_tail') else (far if not p.get('wool') else coat)
    def tail_path():
        if tl[4] > tl[3]:
            _chain(ctx, ch, [L(tl[3]) + (L(tl[4]) - L(tl[3])) * math.sin(math.pi * (j / n) ** 0.8) ** 0.7 * 1.25 for j in range(n)] + [L(tl[3]) * 0.6])
        else:
            _chain(ctx, ch, [C.mix(L(tl[3]), L(tl[4]), j / n) for j in range(n + 1)])
        if p.get('tuft') and tl[4] < tl[3]:
            ctx.new_sub_path(); ctx.arc(ch[-1][0], ch[-1][1] + L(0.03), L(0.045), 0, TAU)
    look.block(ctx, tail_path, tcol if tl[4] < tl[3] else coat, shadow=False)
    if tl[4] > tl[3]:                                            # a brush: its tip is light
        look.block(ctx, lambda: _chain(ctx, [C_mid(ch[-3], ch[-2], 0.6), ch[-2], ch[-1]], [L(tl[4]) * 1.0, L(tl[4]) * 0.86, L(tl[3]) * 0.62]), light, shadow=False)
    if p.get('mane'):
        nb, hd = g['neck_base'], g['head']
        ux, uy = hd[0] - nb[0], hd[1] - nb[1]; d = math.hypot(ux, uy); nx, ny = uy / d, -ux / d
        look.block(ctx, lambda: _cap(ctx, (nb[0] + nx * L(0.13) - ux * 0.12, nb[1] + ny * L(0.13) - uy * 0.12),
                                     (hd[0] + nx * L(0.075), hd[1] + ny * L(0.075)), L(0.09), L(0.07)), dark, shadow=False)
    for f in g['feet']:
        if not f['far']:
            leg(f, legc)
    # ---- the body and the neck: one shape, one outline
    sh, hip = g['sh'], g['hip']
    def body_path():
        if not p.get('wool'):                                     # rump, back, withers, neck, throat, chest, belly: one line
            _spline(ctx, body_outline(g))
        else:
            mx, my = (sh[0] + hip[0]) / 2, (sh[1] + hip[1]) / 2   # a fleece: one scalloped ring, not a ring of discs
            rot = math.atan2(sh[1] - hip[1], sh[0] - hip[0])
            ring = []
            for i in range(30):
                a = i * TAU / 30
                kk = 1.0 if i % 2 == 0 else 0.9
                ex_ = (L(p['body']) / 2 + g['chest'] * 0.72 + L(0.085)) * math.cos(a) * kk
                ey_ = (g['chest'] * 0.86 + L(0.085)) * math.sin(a) * kk
                ring.append((mx + ex_ * math.cos(rot) - ey_ * math.sin(rot), min(my + ex_ * math.sin(rot) + ey_ * math.cos(rot), 0.0)))
            _spline(ctx, ring)
    if p.get('wool'):
        look.block(ctx, lambda: _cap(ctx, g['neck_base'], g['head'], L(p['neck_r'][0]), L(p['neck_r'][1])), skin, shadow=False)
    look.block(ctx, body_path, coat)
    ctx.save(); ctx.new_path(); body_path(); ctx.clip()
    patched = (p.get('patches') or 'patches' in markings) and 'none' not in markings
    if 'stripes' in markings:
        ctx.set_line_width(L(0.05)); ctx.set_line_cap(1)
        for i in range(7):
            x_ = hip[0] + (sh[0] - hip[0]) * (i + 0.3) / 7
            y_ = hip[1] + (sh[1] - hip[1]) * (i + 0.3) / 7
            ctx.new_path(); ctx.move_to(x_ - L(0.03), y_ - g['chest'] * 1.2); ctx.line_to(x_ + L(0.05), y_ + g['chest'] * 0.15)
            C.src(ctx, C.alpha(dark, 0.8)); ctx.stroke()
    if patched:
        for (fx, fy, rx, ry) in ((0.3, -0.75, 0.2, 0.13), (-0.25, -0.9, 0.24, 0.12), (-0.42, -0.42, 0.13, 0.16), (0.1, -0.38, 0.1, 0.07)):
            ctx.new_path(); C.oval(ctx, L(fx) + (sh[0] + hip[0]) / 2, L(fy) * (-(sh[1] + hip[1]) / 2 / L(0.73)), L(rx), L(ry))
            C.fill(ctx, dark)
    elif not p.get('wool'):
        ctx.new_path(); C.oval(ctx, (sh[0] + hip[0]) / 2, max(sh[1], hip[1]) + g['chest'] * 1.05, L(p['body']) * 0.55, g['chest'] * 0.55)
        C.fill(ctx, C.alpha(light, 0.55))                         # a lighter belly
    ctx.restore()
    hk = C.smooth(C.clamp((g['fold'] - 0.35) / 0.6))
    if hk > 0.01 and not p.get('wool'):                           # sitting or lying: the haunch and the hind paw show in front
        nh = g['feet'][0]
        rr = g['rump'] * 1.08 * hk
        look.block(ctx, lambda: C.oval(ctx, hip[0] + g['rump'] * 0.3, min(hip[1] + g['rump'] * 0.02, -rr), rr * 1.12, rr), coat, shadow=False)
        pr = phh * 0.7 * hk
        px_ = max(nh['ankle'][0], hip[0] + g['rump'] * 0.75)
        if p.get('hoof'):
            look.block(ctx, lambda: C.rrect(ctx, px_ - pl * 0.3, -pr * 2, pl * 1.1 * hk + 2, pr * 2, pr * 0.5), C.mixc(s.ink, legc, 0.3), shadow=False)
        else:
            look.block(ctx, lambda: C.oval(ctx, px_ + pl * 0.3, -pr, pl * 0.62 * hk + 1, pr), legc if 'socks' not in markings else light, shadow=False)
    if collar:                                                    # round the neck, a third of the way up, with its tag
        c0 = C_mid(g['neck_base'], g['head'], 0.42 if not p.get('wool') else 0.6)
        ux, uy = g['head'][0] - g['neck_base'][0], g['head'][1] - g['neck_base'][1]; d_ = math.hypot(ux, uy) or 1
        nx, ny = -uy / d_, ux / d_
        hw = C.mix(g['chest'], L(p['neck_r'][1]), 0.42) * (0.8 if not p.get('wool') else 0.75)
        look.block(ctx, lambda: _cap(ctx, (c0[0] - nx * hw, c0[1] - ny * hw), (c0[0] + nx * hw, c0[1] + ny * hw), L(0.028), L(0.028)), collar, shadow=False)
        look.block(ctx, lambda: ctx.arc(c0[0] + nx * hw * 0.9 + L(0.01), c0[1] + ny * hw * 0.9 + L(0.045), L(0.032), 0, TAU), 'accent' if collar != 'accent' else 'paper', shadow=False)
    # ---- the head, in its own frame: +x along the nose
    hr, ml, mr = L(p['head']), L(p['muzzle']), L(p['muzzle_r'])
    et, eln, ew, ea = p['ear']
    ctx.save(); ctx.translate(*g['head']); ctx.rotate(g['a_head'])
    if p.get('ruff'):                                             # a mane all round the head
        look.block(ctx, lambda: C.oval(ctx, -hr * 0.35, hr * 0.05, hr * 1.45, hr * 1.6), dark, shadow=False)
    e = g['ear']
    if e > 1.5:
        ea_now = C.mix(ea, 2.75, 0.8) if et != 'flop' else ea + 0.25
    else:
        ea_now = ea + (0.75 * e if e > 0 else 0.5 * e * (1.6 if et == 'flop' else 1.0))
    ea_now += g['ear_swing'] + 0.05 * math.sin(t * 2.6 + seed * 1.7) + (0.5 * faces.blink(t * 0.6, seed + 3, 5.1) - 0.5) * 0.3
    ear_base = (-hr * 0.42, -hr * 0.72) if et != 'flop' else (-hr * 0.62, -hr * 0.42)
    ecol = far if not p.get('skin') else C.shade(skin, 0.12)
    if et != 'flop':
        look.block(ctx, lambda: _leaf(ctx, (ear_base[0] + hr * 0.38, ear_base[1] + hr * 0.05), ea_now - 0.25, L(eln) * 0.92, L(ew),
                                      et == 'point'), C.shade(ecol, -0.15), shadow=False)
    if p.get('horns'):
        hn = L(p['horns'])
        look.block(ctx, lambda: _chain(ctx, [(-hr * 0.15, -hr * 0.8), (-hr * 0.35, -hr * 0.8 - hn * 0.7), (-hr * 0.35 - hn * 0.45, -hr * 0.8 - hn)],
                                       [hn * 0.2, hn * 0.13, hn * 0.05]),
                   C.mixc(s.paper, s.col('muted'), 0.25), shadow=False)
        if p.get('antlers'):
            look.block(ctx, lambda: (_cap(ctx, (-hr * 0.3, -hr * 0.8 - hn * 0.55), (-hr * 0.3 + hn * 0.35, -hr * 0.8 - hn * 1.0), hn * 0.1, hn * 0.05),
                                     _cap(ctx, (-hr * 0.35 - hn * 0.3, -hr * 0.8 - hn * 0.9), (-hr * 0.35 - hn * 0.25, -hr * 0.8 - hn * 1.35), hn * 0.08, hn * 0.04)),
                       C.mixc(s.paper, s.col('muted'), 0.25), shadow=False)
    jaw_open = max(jaw, talk) * 0.5 + chew * 0.12 * (0.5 + 0.5 * math.sin(t * 10.5 + seed))
    jx = chew * mr * 0.12 * math.sin(t * 10.5 + seed + 1.2)
    corner = (hr * 0.35 if not p.get('hoof') else hr * 0.5 + ml * 0.45, mr * 0.55 + hr * 0.12)
    head_col = skin
    my = hr * 0.22
    if jaw_open > 0.02:                                           # the lower jaw swings on the corner of the mouth
        ctx.save(); ctx.translate(*corner); ctx.rotate(jaw_open); ctx.translate(-corner[0] + jx, -corner[1])
        look.block(ctx, lambda: _cap(ctx, (corner[0], my + mr * 0.3), (hr * 0.5 + ml * 0.86, my + mr * 0.42), mr * 0.6, mr * 0.5),
                   C.shade(head_col, -0.12), shadow=False)
        ctx.new_path(); _cap(ctx, (corner[0] + mr * 0.3, my + mr * 0.1), (hr * 0.5 + ml * 0.8, my + mr * 0.22), mr * 0.3, mr * 0.28)
        C.fill(ctx, C.mixc(s.ink, s.col('primary'), 0.35))
        ctx.restore()
        if p.get('beard'):
            pass
    if p.get('beard'):
        look.block(ctx, lambda: _leaf(ctx, (hr * 0.45 + ml * 0.35, my + mr * 0.7), math.pi - 0.15 + jaw_open, L(0.13), L(0.07), True),
                   C.shade(head_col, -0.18), shadow=False)
    def head_path():
        if p.get('flare'):                                        # a long face that widens again at the lips
            _chain(ctx, [(0, 0), (hr * 0.5 + ml * 0.62, my * 0.8), (hr * 0.5 + ml, my)], [hr, mr * 0.9, mr * 1.1])
        else:
            _cap(ctx, (0, 0), (hr * 0.5 + ml, my), hr, mr)
    if p.get('cheek'):                                            # the fur of the cheek, a point behind the jaw
        look.block(ctx, lambda: _leaf(ctx, (hr * 0.05, hr * 0.45), 2.25, hr * (0.75 + p['cheek'] * 0.5), hr * 0.8, True),
                   light if p.get('mask') else head_col, shadow=False)
    look.block(ctx, head_path, head_col, shadow=False)
    if p.get('mask'):                                             # light under the muzzle and the chin
        ctx.save(); ctx.new_path(); head_path(); ctx.clip()
        ctx.new_path(); C.oval(ctx, hr * 0.5 + ml * 0.55, my + mr * 1.15, ml * 0.95 + hr * 0.3, mr * 1.05)
        C.fill(ctx, light); ctx.restore()
    tip = (hr * 0.5 + ml, my)
    if p.get('snout'):
        look.block(ctx, lambda: C.oval(ctx, tip[0] + mr * 0.72, tip[1], mr * 0.42, mr * 0.95), C.shade(head_col, -0.14), shadow=False)
        C.circle(ctx, tip[0] + mr * 0.8, tip[1] - mr * 0.25, mr * 0.13, dark)
    elif p.get('hoof'):
        if p.get('nose') == 'soft':                               # the soft pink-ish end of a cow's muzzle
            ctx.save(); ctx.new_path(); head_path(); ctx.clip()
            ctx.new_path(); C.oval(ctx, tip[0] + mr * 0.35, tip[1] + mr * 0.1, mr * 0.95, mr * 1.4)
            C.fill(ctx, C.mixc(light, s.col('primary'), 0.3)); ctx.restore()
        C.circle(ctx, tip[0] + mr * 0.55, tip[1] - mr * 0.15, mr * 0.16, dark)           # a nostril
    else:
        ctx.new_path(); C.oval(ctx, tip[0] + mr * 0.78, tip[1] - mr * 0.42, mr * 0.34, mr * 0.3); C.fill(ctx, s.ink)   # the nose
    lw = max(hr * 0.07, 2.4 / k ** 0.5)
    fink = s.ink if sum(head_col[:3]) / 3 > 0.38 else s.paper     # face marks stay readable on a dark face
    if jaw_open <= 0.02 or True:                                  # the line of the mouth, curled by the mood
        x0, x1 = corner[0], tip[0] + mr * (0.2 if p.get('hoof') else 0.45)
        y0 = my + mr * 0.62
        def mouth():
            ctx.move_to(x1, y0 - mr * 0.12)
            ctx.curve_to(C.mix(x1, x0, 0.4), y0 + mr * 0.12, C.mix(x1, x0, 0.75), y0 + mr * 0.1, x0, y0 - mr * 0.45 * curve)
        _line(ctx, mouth, lw * 0.8, fink)
    if p.get('whiskers'):
        for a in (-0.25, 0.05, 0.35):
            _line(ctx, lambda: (ctx.move_to(hr * 0.75, my + mr * 0.1), ctx.line_to(hr * 0.75 + hr * 0.75 * math.cos(a) * 0.6 - hr * 0.2,
                                                                                    my + mr * 0.1 + hr * 0.9 * math.sin(a) + hr * 0.45)), lw * 0.35)
    er = L(p['eye'])
    exy = (hr * 0.4, -hr * 0.25)
    heart = 'primary' if abs(sum(head_col[:3]) - sum(s.col('primary')[:3])) > 0.25 else 'paper'
    _eye(ctx, exy, er, eye, brow, lw, fink, look_at, t, seed, heart)
    # the near ear, over the head
    if et == 'flop':
        look.block(ctx, lambda: _leaf(ctx, ear_base, ea_now, L(eln), L(ew), False), far, shadow=False)
    else:
        look.block(ctx, lambda: _leaf(ctx, ear_base, ea_now, L(eln), L(ew), et == 'point'), ecol, shadow=False)
    mouth_pt = ctx.user_to_device(tip[0] + mr * 0.3, my + mr * 0.6)
    eye_pt = ctx.user_to_device(*exy)
    ctx.restore()
    dev = lambda q: ctx.user_to_device(*q)
    g['screen'] = dict(mouth=mouth_pt, eye=eye_pt, back=dev(g['back']), collar=dev(C_mid(g['neck_base'], g['head'], 0.35)),
                       head=dev(g['head']), tail=dev(g['tail'][-1]))
    ctx.restore()
    inv = ctx.get_matrix(); inv.invert()
    g['screen'] = {name: inv.transform_point(*q) for name, q in g['screen'].items()}
    g['flip'], g['size'] = bool(flip), size
    return g


def C_mid(a, b, k):
    """the point k of the way from a to b"""
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def anchor(rig_, name):
    """where a thing attaches, in the coordinates `animal` was drawn in: 'back' (a rider, a saddle), 'mouth' (a
    stick, a leash end), 'collar' (a leash, a bell), 'eye', 'head', 'tail'. rig_ is what `animal` returned."""
    return rig_['screen'][name]


def _cross(a, b, c, d):
    """True when the segments a-b and c-d cross"""
    o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0


def check(size=300.0, verbose=True):
    """the automatic checks: feet on the ground do not slide, every cycle loops, legs start inside the body and
    reach the ground. Returns a list of failures (empty = pass)."""
    bad = []
    for kind in KINDS:
        k = size / U
        for gait in GAITS:
            Ls = stride_of(kind, U, gait)
            n = 240
            prev = None; worst = 0.0
            for i in range(n + 1):
                d = Ls * i / n
                g = rig(kind, 'stand', d, gait)
                world = [(d + f['ground'][0], f['ground'][1], f['stance']) for f in g['feet']]
                for j, f in enumerate(g['feet']):
                    if f['stance'] and abs(f['ground'][1]) > 0.5 / k:
                        bad.append(f'{kind} {gait}: a standing foot is {f["ground"][1] * k:.2f} px off the ground (leg too short)')
                    if math.hypot(f['top'][0] - (g['hip'] if f['hind'] else g['sh'])[0], f['top'][1] - (g['hip'] if f['hind'] else g['sh'])[1]) > \
                            (g['rump'] if f['hind'] else g['chest']) * 0.6:
                        bad.append(f'{kind} {gait}: a leg starts outside the body')
                if prev:
                    for a, b in zip(prev, world):
                        if a[2] and b[2]:
                            # a frame of a film covers far less ground than this step; the limit is per step all the same
                            worst = max(worst, abs(a[0] - b[0]) * k)
                prev = world
            if worst > 0.5:
                bad.append(f'{kind} {gait}: a planted foot slides {worst:.2f} px')
            a, b = rig(kind, 'stand', 0.0, gait), rig(kind, 'stand', Ls, gait)
            gap = max([math.hypot(f['ankle'][0] - h['ankle'][0], f['ankle'][1] - h['ankle'][1]) for f, h in zip(a['feet'], b['feet'])] +
                      [math.hypot(a[n_][0] - b[n_][0], a[n_][1] - b[n_][1]) for n_ in ('head', 'hip', 'sh')])
            if abs(max(rig(kind, 'stand', Ls * i_ / 24, gait)['sh'][1] for i_ in range(24)) - min(rig(kind, 'stand', Ls * i_ / 24, gait)['sh'][1] for i_ in range(24))) > 1e-6:
                bad.append(f'{kind} {gait}: the shoulders bob')
            if gap * k > 0.5:
                bad.append(f'{kind} {gait}: the cycle does not loop ({gap * k:.2f} px)')
            if verbose:
                print(f'  {kind:6s} {gait}: stride {Ls * k:.0f} px at {size:.0f}, worst slide {worst:.3f} px, loop gap {gap * k:.3f} px')
        st = rig(kind, 'stand')
        for d_ in (0.0, 0.37 * stride_of(kind, U), 0.71 * stride_of(kind, U)):       # a halt ends exactly in the stand
            e_ = rig(kind, 'stand', d_, 'walk', settle=1.0)
            if max(math.hypot(a['ankle'][0] - b['ankle'][0], a['ankle'][1] - b['ankle'][1]) for a, b in zip(st['feet'], e_['feet'])) * k > 0.5:
                bad.append(f'{kind}: a settled walk does not end in the stand')
            if max(math.hypot(st[n_][0] - e_[n_][0], st[n_][1] - e_[n_][1]) for n_ in ('head', 'hip', 'sh')) * k > 0.5 or \
                    math.hypot(st['tail'][-1][0] - e_['tail'][-1][0], st['tail'][-1][1] - e_['tail'][-1][1]) * k > 0.5 or abs(e_['ear_swing']) > 1e-6:
                bad.append(f'{kind}: head, tail or ears of a settled walk are not those of the stand')
            prev = None
            for i in range(16):
                g = rig(kind, 'stand', d_, 'walk', settle=i / 15)
                pts = [f['joint'] for f in g['feet']] + [f['ankle'] for f in g['feet']] + [g['head'], g['tail'][-1]]
                if prev and max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(prev, pts)) * k > 0.16 * size:
                    bad.append(f'{kind}: a joint jumps while it comes to a halt')
                prev = pts
        prev = None                                             # nothing pops: sit down over one second, frame by frame
        for i in range(31):
            g = rig(kind, blend('stand', 'sit', i / 30), t=i / 30)
            pts = [f['joint'] for f in g['feet']] + [f['ankle'] for f in g['feet']] + [g['head'], g['hip']]
            if prev:
                jump = max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(prev, pts)) * k
                if jump > 0.16 * size:                          # a fold that flips is a jump of a third of its size
                    bad.append(f'{kind} stand to sit: a joint jumps {jump:.0f} px in one frame')
            prev = pts
        for pose in POSES:
            g = rig(kind, pose)
            ring = body_outline(g)                               # the trunk: one ring that never crosses itself or the ground
            if max(q[1] for q in ring) > 1.0:
                bad.append(f'{kind} {pose}: the body outline goes under the ground')
            m = len(ring)
            for i_ in range(m):
                for j_ in range(i_ + 2, m):
                    if i_ == 0 and j_ == m - 1:
                        continue
                    if _cross(ring[i_], ring[(i_ + 1) % m], ring[j_], ring[(j_ + 1) % m]):
                        bad.append(f'{kind} {pose}: the body outline crosses itself (points {i_} and {j_})')
            for f in g['feet']:
                if abs(f['ground'][1]) * k > 0.5:
                    bad.append(f'{kind} {pose}: a foot is {f["ground"][1] * k:.1f} px off the ground')
                if f['joint'][1] > 1:
                    bad.append(f'{kind} {pose}: a leg joint is under the ground')
    for kind in BIRDS:
        Ls = bird_stride(kind, U); k = size / U; prev = None; worst = 0.0
        for i in range(241):
            d = Ls * i / 240
            g = bird_rig(kind, d)
            world = [(d + f['ground'][0], f['ground'][1], f['stance']) for f in g['feet']]
            if any(st and abs(y_) * k > 0.5 for _, y_, st in world):
                bad.append(f'{kind} walk: a standing foot is off the ground')
            if prev:
                worst = max([worst] + [abs(a[0] - b[0]) * k for a, b in zip(prev, world) if a[2] and b[2]])
            prev = world
        if worst > 0.5:
            bad.append(f'{kind} walk: a planted foot slides {worst:.2f} px')
        a, b = bird_rig(kind, 0.0), bird_rig(kind, Ls)
        if max(abs(f['ground'][0] - h['ground'][0]) for f, h in zip(a['feet'], b['feet'])) * k > 0.5 or abs(a['thrust'] - b['thrust']) * k > 0.5:
            bad.append(f'{kind} walk: the cycle does not loop')
        if verbose:
            print(f'  {kind:8s} walk: stride {Ls * k:.0f} px at {size:.0f}, worst slide {worst:.3f} px')
    return bad


# ---------------------------------------------------------------- birds
# rig units: the standing bird is 300 tall. body: (rx, ry, tilt); head: (x, y, r) of the standing bird
BIRDS = {
    'songbird': dict(body=(82, 60, -0.38), cy=-128, head=(66, -222, 44), beak=(46, 13), leg=86, hip=(-6, -86), tail=(120, 44, 1.85),
                     wing=(118, 62), span=175, coat='primary', belly=True, stride=0.5, toe=26),
    'duck': dict(body=(112, 66, -0.12), cy=-118, head=(104, -236, 40), beak=(60, 12), leg=62, hip=(-2, -62), tail=(62, 44, 1.25),
                 wing=(128, 66), span=190, coat='paper', belly=False, stride=0.42, toe=36, neck=30, flat_bill=True),
    'crow': dict(body=(92, 56, -0.3), cy=-130, head=(84, -226, 42), beak=(62, 15), leg=84, hip=(-4, -84), tail=(118, 50, 1.75),
                 wing=(130, 62), span=200, coat='ink', belly=False, stride=0.5, toe=30),
}


def bird_stride(kind, size):
    """px of ground one walk cycle of this bird covers at this size (never more than its legs reach)"""
    p = BIRDS[kind]
    h = -p['hip'][1]
    return min(p['stride'] * U, 2 * math.sqrt((h * 1.01 * (_STRETCH - 0.01)) ** 2 - h ** 2) / 0.62 * 0.95) * size / U


def bird_rig(kind='songbird', dist=None, mode='stand'):
    """the legs of a walking or standing bird in rig units (ground 0, 300 tall): for drawing and for the checks"""
    p = BIRDS[kind]
    Ls = bird_stride(kind, U)
    cyc = dist / Ls if dist is not None else 0.0
    beta, feet = 0.62, []
    drop = 14 if mode == 'perch' else 0
    hip = (p['hip'][0], p['hip'][1] + drop)
    leg = (-p['hip'][1]) * 1.01
    for i in range(2):
        fx, fy, stance = (10 if i == 0 else -6), 0.0, True
        if dist is not None:
            ph = (cyc + 0.5 * i) % 1.0
            if ph < beta:
                fx = hip[0] + beta * Ls / 2 - ph * Ls
            else:
                u = (ph - beta) / (1 - beta)
                fx = hip[0] - beta * Ls / 2 + beta * Ls * C.inout(u); fy = -22 * math.sin(math.pi * u) ** 2; stance = False
        joint, end = _two_bone(hip, (fx, fy), leg * 0.5, leg * 0.5, 1.0)
        feet.append(dict(top=hip, joint=joint, ground=end, stance=stance, far=i == 1))
    # a walking bird holds its head still over the ground, then puts it forward: a thrust, never a bounce
    u = (2 * cyc) % 1.0
    thrust = (C.inout(C.lin(u, 0.55, 1.0)) - u) * Ls * 0.5 * 0.55 if dist is not None else 0.0
    return dict(feet=feet, stride=Ls, hip=hip, thrust=thrust, drop=drop)


def glide(t, t0, dur, a, b, lift=0.05):
    """where a flying bird is at t on its way from a to b: one eased, shallow arc (no bobbing). Returns (x, y, tilt);
    pass tilt to `bird(..., tilt=)` so the body follows its path."""
    k = C.inout(C.lin(t, t0, t0 + dur))
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    arc = lambda q: -4 * q * (1 - q) * d * lift
    x, y = C.mix(a[0], b[0], k), C.mix(a[1], b[1], k) + arc(k)
    k2 = min(k + 0.02, 1.0); k1 = max(k2 - 0.04, 0.0)
    dx = (b[0] - a[0]) * (k2 - k1); dy = (b[1] - a[1]) * (k2 - k1) + arc(k2) - arc(k1)
    return x, y, (math.atan2(dy, abs(dx)) * 0.6 if abs(dx) + abs(dy) > 1e-6 else 0.0)


def bird(ctx, x, y, size, kind='songbird', mode='stand', t=0.0, dist=None, expr='neutral', look_at=(0.0, 0.0), talk=0.0,
         flap=None, tilt=0.0, flip=False, coat=None, seed=0, shadow=True, tag=None):
    """a bird from the side. mode 'stand' / 'walk' (pass dist= px covered, feet stay planted, the head thrusts) and
    'perch': x, y is the ground or the perch under its feet. mode 'fly': x, y is the middle of the body (move it with
    `glide`); flap None beats the wings by itself, or pass 0..1 (0 = up, 1 = down); 'swim' (a duck): y is the
    waterline. size: its standing height in px. kind: a name of BIRDS. expr: a name of EXPRESSIONS."""
    if size < 1:
        return None
    p = BIRDS[kind]
    k = size / U
    s = look.S()
    coat = s.col(coat or p['coat'])
    if sum(coat[:3]) / 3 > 0.93:
        coat = C.mixc(coat, s.col('muted'), 0.1)
    if sum(coat[:3]) / 3 < 0.2:
        coat = C.mixc(coat, s.col('muted'), 0.18)
    wingc = C.shade(coat, -0.18) if sum(coat[:3]) / 3 > 0.3 else C.shade(coat, 0.16)
    beakc = s.col('accent')
    eye, brow, _, jaw, _, _, _, shut = _expr(expr)
    if shut:
        eye, brow = 'line', None
    fly, swim = mode == 'fly', mode == 'swim'
    g = bird_rig(kind, None if dist is None else dist / k, mode)
    ctx.save(); ctx.translate(x, y); ctx.scale(-k if flip else k, k)
    rx, ry, rot = p['body']
    cy = p['cy'] + g['drop']
    if fly:
        ctx.rotate(tilt); ctx.translate(0, -cy); rot = rot * 0.25
    if swim:
        ctx.translate(0, -cy - ry * 0.55); ctx.rotate(0.03 * math.sin(t * 1.3 + seed)); rot = -0.05
    C.log_box(ctx, -rx - p['tail'][0] * 0.7, -U - 10 if not fly else cy - p['span'], rx * 2 + p['tail'][0] * 0.7 + p['beak'][0] + 30,
              U + 10 if not fly else 2 * p['span'], tag or kind)
    if shadow and not fly and not swim:
        C.soft_shadow(ctx, 0, 2, rx * 0.95, 12, 0.22)
    lean = (rot - p['body'][2])                                   # how far the body has levelled out
    hx, hy, hr = p['head']
    hy += g['drop']
    if fly or swim:
        hx, hy = hx + 26 * (1 if fly else 0.3), hy + (58 if fly else 12)
    hx += g['thrust']
    ph = TAU * 3.1 * t + seed if flap is None else math.pi * (flap - 0.5) + math.pi / 2
    beat = math.sin(ph) if flap is None else 2 * flap - 1         # -1 wings up .. +1 wings down
    tip_lag = math.sin(ph - 0.7) if flap is None else beat
    sx_, sy_ = 12, cy - ry * 0.45                                 # the shoulder

    def wing(col, far):
        ln, wd = p['span'], p['wing'][1] * 0.9
        a0 = 0.5 + 1.15 * (beat + 1) / 2 + (0.12 if far else 0)   # from up and a little back, down to back and down
        a1 = a0 + 0.35 * (tip_lag - beat) + 0.25
        def path():
            ux, uy = -math.sin(a0), -math.cos(a0)
            mid = (sx_ + ux * ln * 0.5, sy_ + uy * ln * 0.5)
            _leaf(ctx, (sx_, sy_), a0, ln * 0.62, wd, False)
            _leaf(ctx, mid, a1, ln * 0.55, wd * 0.8, True)
        look.block(ctx, path, col, shadow=False)

    def legs(far):
        for f in g['feet']:
            if f['far'] != far:
                continue
            col = C.shade(beakc, -0.3 if far else -0.12)
            a, j, e = f['top'], f['joint'], f['ground']
            e = (e[0], e[1] - 5)
            def path():
                _chain(ctx, [a, j, e, (e[0] + p['toe'], e[1] + 0.5)], [6, 5, 4.5, 4.5])
                _cap(ctx, e, (e[0] - p['toe'] * 0.4, e[1] + 0.5), 4.5, 4)
            look.block(ctx, path, col, shadow=False)

    tl, tw, ta = p['tail']
    tail_base = (-rx * 0.78 * math.cos(rot), cy + rx * 0.78 * math.sin(-rot) + 4)
    ta_now = ta + lean * 0.9 + 0.05 * math.sin(t * 2.1 + seed)
    if fly:
        wing(C.shade(wingc, -0.2), True)
    elif not swim:
        legs(True)
    look.block(ctx, lambda: _leaf(ctx, tail_base, ta_now, tl, tw, False), wingc, shadow=False)
    if not fly and not swim:
        legs(False)
    def body_path():
        ctx.save(); ctx.translate(0, cy); ctx.rotate(rot); ctx.new_sub_path(); ctx.scale(rx, ry); ctx.arc(0, 0, 1, 0, TAU); ctx.restore()
        ctx.close_path()
        _cap(ctx, (rx * 0.55, cy - ry * 0.35 + rx * 0.55 * math.sin(rot)), (hx, hy), ry * 0.62, hr * 0.92)
        ctx.new_sub_path(); ctx.arc(hx, hy, hr, 0, TAU); ctx.close_path()
    # the beak, behind the head's edge: the lower half opens
    bl, bh = p['beak']
    bx, by = hx + hr * 0.82, hy + hr * 0.12
    op = max(jaw * 0.6, talk) * 0.55
    flat = p.get('flat_bill')
    for half in (1, -1):
        ctx.save(); ctx.translate(bx, by); ctx.rotate(op * (1 if half == 1 else -0.25))
        if flat:
            look.block(ctx, lambda: C.rrect(ctx, -8, 0 if half == 1 else -bh, bl, bh, bh * 0.5), C.shade(beakc, -0.12 if half == 1 else 0), shadow=False)
        else:
            look.block(ctx, lambda: C.poly(ctx, [(-8, 0), (bl, 0), (-8, bh * half)]), C.shade(beakc, -0.12 if half == 1 else 0), shadow=False)
        ctx.restore()
    look.block(ctx, body_path, coat, shadow=not fly)
    if p.get('belly'):
        ctx.save(); ctx.new_path(); body_path(); ctx.clip()
        ctx.new_path(); C.oval(ctx, rx * 0.35, cy + ry * 0.45, rx * 0.8, ry * 0.75); C.fill(ctx, C.mixc(coat, s.paper, 0.6)); ctx.restore()
    fink = s.ink if sum(coat[:3]) / 3 > 0.38 else s.paper
    lw = max(hr * 0.11, 2.4 / k ** 0.5)
    _eye(ctx, (hx + hr * 0.3, hy - hr * 0.15), hr * 0.16, eye, brow, lw, fink, look_at, t, seed,
         'primary' if abs(sum(coat[:3]) - sum(s.col('primary')[:3])) > 0.25 else 'paper')
    if fly:
        wing(wingc, False)
    else:                                                         # the folded wing lies on the body
        wl, ww = p['wing']
        look.block(ctx, lambda: _leaf(ctx, (rx * 0.3, cy - ry * 0.3), 1.72 - rot + p['body'][2] * 0.0 + 0.03 * math.sin(t * 1.7 + seed), wl, ww, False),
                   wingc, shadow=False)
    if swim:                                                      # the water closes over the belly: two ripples
        for i, w_ in enumerate((rx * 1.5, rx * 1.05)):
            dxr = 8 * math.sin(t * 1.3 + i * 1.4 + seed)
            _line(ctx, lambda: (ctx.move_to(-w_ + dxr - 20 * i, cy + ry * 0.55 + 12 * i + 6), ctx.line_to(w_ * 0.8 + dxr - 20 * i, cy + ry * 0.55 + 12 * i + 6)),
                  6, C.alpha(s.paper, 0.85))
    ctx.restore()
    return g


def swimmer_clip(ctx, y):
    """clip to everything above the waterline y (call inside ctx.save()/restore()), so a swimming bird's belly is cut by the water"""
    ctx.new_path(); ctx.rectangle(-1e5, -1e5, 2e5, 1e5 + y); ctx.clip()


def front(ctx, x, y, size, kind='dog', expr='neutral', t=0.0, look_at=(0.0, 0.0), talk=0.0, tilt=0.0, coat=None, seed=0,
          shadow=True, tag=None, tint=0.0):
    """the animal sitting, facing the camera (a close-up, a pet looking at its person). x, y: the ground under it;
    size: its sitting height in px (to the top of the head, ears not counted). expr: any name of
    `faces.EXPRESSIONS` (two eyes, the whole menu); tilt: the head tips to one side, in radians (a curious dog).
    Made for the dog, cat, pig, cow, sheep and goat; a horse does not sit like this."""
    if size < 1:
        return
    p = KINDS[kind]
    s = look.S()
    coat = s.col(coat or p['coat'])
    if sum(coat[:3]) / 3 > 0.93:
        coat = C.mixc(coat, s.col('muted'), 0.1)
    coat = C.shade(coat, tint) if tint else coat
    skin = C.mixc(s.col(p['skin']), coat, 0.12) if p.get('skin') else coat
    back, light = C.shade(coat, -0.13), C.mixc(skin, s.paper, 0.6)
    dark = C.mixc(s.ink, coat, 0.25)
    ex = EXPRESSIONS.get(expr, EXPRESSIONS['neutral'])
    k = size / U
    r = C.clamp(52 + p['head'] * 150, 68, 88)
    hy = -U + r
    breath = 1 + 0.02 * math.sin(t * 1.7 + seed)
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
    C.log_box(ctx, -125, -U - 60, 250, U + 60, tag or kind)
    if shadow:
        C.soft_shadow(ctx, 0, 2, 130, 14, 0.22)
    tl = p['tail']                                                # the tail comes round from behind
    n = 6; pts = [(60, -30)]
    for j in range(n):
        a = -0.2 - (0.25 + (0.3 if tl[1] > 0 else 0.0)) * j + (0.08 + 0.3 * ex[5]) * math.sin(t * (2.2 + 9 * ex[5]) + seed - j * 0.55) * (j + 1) / n
        pts.append((pts[-1][0] + min(tl[0], 0.8) * U * 0.9 / n * math.cos(a), min(pts[-1][1] + min(tl[0], 0.8) * U * 0.9 / n * math.sin(a), -tl[3] * U)))
    look.block(ctx, lambda: _chain(ctx, pts, [C.mix(tl[3] * U, tl[4] * U, j / n) for j in range(n + 1)]),
               dark if p.get('dark_tail') else back, shadow=False)
    hoof = p.get('hoof')
    for sx in (-1, 1):                                            # the hind feet, out to the sides
        look.block(ctx, lambda: C.oval(ctx, sx * 82, -15, 36, 15), C.mixc(s.ink, skin, 0.3) if hoof else skin, shadow=False)
    if p.get('wool'):
        def body():
            _cap(ctx, (0, -150), (0, -78), 66 * breath, 90)
            for i in range(14):
                a = i * TAU / 14
                ctx.new_sub_path(); ctx.arc(88 * math.cos(a), -105 + 78 * math.sin(a), 24, 0, TAU)
    else:
        body = lambda: _cap(ctx, (0, -150), (0, -78), 62 * breath, 88)
    look.block(ctx, body, back if not p.get('wool') else coat)
    if not p.get('wool'):
        ctx.save(); ctx.new_path(); body(); ctx.clip()
        ctx.new_path(); C.oval(ctx, 0, -120, 40, 70); C.fill(ctx, C.alpha(light, 0.8)); ctx.restore()      # the chest
    lw_ = 22 * (p['leg_w'][0] / 0.075) ** 0.5
    for sx in (-1, 1):                                            # the forelegs stand in front of the body
        def leg():
            if hoof:
                _cap(ctx, (sx * 30, -150), (sx * 27, -24), lw_, lw_ * 0.8)
            else:
                _chain(ctx, [(sx * 30, -150), (sx * 27, -20), (sx * 29, -13)], [lw_, lw_ * 0.85, lw_ * 1.05])
        look.block(ctx, leg, skin, shadow=False)
        if hoof:
            look.block(ctx, lambda: C.rrect(ctx, sx * 27 - lw_ * 0.85, -22, lw_ * 1.7, 22, 5), C.mixc(s.ink, skin, 0.3), shadow=False)
    # ---- the head tips about the neck
    ctx.translate(0, hy + r * 0.8); ctx.rotate(tilt + 0.02 * math.sin(t * 1.1 + seed)); ctx.translate(0, -(hy + r * 0.8))
    et, eln, ew, ea = p['ear']
    e = ex[4]
    far = C.shade(coat, -0.24) if not p.get('skin') else C.shade(skin, 0.12)
    def ears():
        for sx in (-1, 1):
            if et == 'flop':
                a = 2.75 - (0.5 if e < 0 else 0) * -e + (0.2 if e > 1.5 else 0) + 0.04 * math.sin(t * 2.6 + seed + sx)
                look.block(ctx, lambda: _leaf(ctx, (sx * r * 0.98, hy - r * 0.5), -sx * (a - 0.12), eln * U * 1.1, ew * U * 1.0, False), far, shadow=False)
            else:
                a0 = 0.45 if et == 'point' else 1.35
                a = a0 + (0.55 * e if e <= 1.5 else 0.9) * (1 if e > 0 else 0.4) + 0.04 * math.sin(t * 2.6 + seed + sx)
                look.block(ctx, lambda: _leaf(ctx, (sx * r * (0.58 if et == 'point' else 0.85), hy - r * (0.62 if et == 'point' else 0.3)), -sx * a,
                                              eln * U * 1.25, ew * U * 1.3, et == 'point'), far if et != 'point' else skin, shadow=False)
    if et != 'flop':
        ears()
    if p.get('horns'):
        hn = p['horns'] * U
        for sx in (-1, 1):
            look.block(ctx, lambda: _chain(ctx, [(sx * r * 0.4, hy - r * 0.8), (sx * r * 0.62, hy - r * 0.8 - hn * 0.6), (sx * r * 0.55, hy - r * 0.8 - hn * 1.1)],
                                           [hn * 0.2, hn * 0.14, hn * 0.05]), C.mixc(s.paper, s.col('muted'), 0.25), shadow=False)
    long_ = p['muzzle'] > 0.15                                    # a long nose comes toward the camera as a bigger muzzle
    mrx, mry = r * (0.5 if long_ else 0.4), r * (0.42 if long_ else 0.3)
    def head():
        ctx.new_sub_path(); ctx.arc(0, hy, r, 0, TAU); ctx.close_path()
    look.block(ctx, lambda: _cap(ctx, (0, hy), (0, hy + r * (0.5 if long_ else 0.3)), r, mrx * 1.15), skin, shadow=False)
    if p.get('wool'):                                             # a woolly cap
        look.block(ctx, lambda: [(ctx.new_sub_path(), ctx.arc(i * r * 0.32, hy - r * 0.82 + abs(i) * r * 0.08, r * 0.27, 0, TAU)) for i in (-2, -1, 0, 1, 2)],
                   coat, shadow=False)
    mcy = hy + r * (0.5 if long_ else 0.36)
    ctx.new_path(); C.oval(ctx, 0, mcy, mrx, mry)
    C.fill(ctx, C.shade(skin, -0.14) if p.get('snout') else (C.mixc(light, s.col('primary'), 0.3) if p.get('nose') == 'soft' else light))
    fink = 'ink' if sum(skin[:3]) / 3 > 0.38 else 'paper'
    fy = hy - r * 0.02 + (r * 0.12 if long_ else 0)
    if p.get('snout') or hoof:
        for sx in (-1, 1):
            C.circle(ctx, sx * mrx * 0.38, mcy - mry * 0.25, r * 0.05, dark)
    else:
        ctx.new_path(); C.oval(ctx, 0, mcy - mry * 0.55, r * 0.13, r * 0.09); C.fill(ctx, s.ink)       # the nose
    faces.face(ctx, 0, fy, r * 0.95, expr if expr in faces.EXPRESSIONS else 'neutral', t=t, seed=seed, look_at=look_at,
               ink=fink if not (fink == 'paper') else 'paper', white='paper' if fink == 'ink' else 'ink', talk=talk)
    if p.get('whiskers'):
        for sx in (-1, 1):
            for a in (-0.2, 0.1):
                _line(ctx, lambda: (ctx.move_to(sx * mrx * 0.8, mcy), ctx.line_to(sx * (mrx * 0.8 + r * 0.55), mcy + r * 0.55 * a)), 2.2)
    if p.get('beard'):
        look.block(ctx, lambda: _leaf(ctx, (0, mcy + mry * 0.8), math.pi, 34, 22, True), C.shade(skin, -0.18), shadow=False)
    if et == 'flop':
        ears()
    ctx.restore()


def ride(ctx, rig_, height, build='pop', t=0.0, reins=True, **person):
    """a person from `motionkit.figure` in the saddle of the animal `animal(...)` just drew (pass what it returned):
    the hips rest on its back at every pose and phase, the person faces the way it faces, the hands hold reins that
    run to its mouth. height: the person's standing height in px (a horse at 1.55 m carries a person of 1.7 m)."""
    from . import figure
    bx, by = anchor(rig_, 'back')
    fl = -1 if rig_['flip'] else 1
    y0 = by + height * 0.03
    gy = y0 + (1000.0 - figure.seat_y(build, 1000.0, height, 'sit'))
    kw = dict(legR=dict(flex=42, knee=50, ankle=0), legL=dict(flex=42, knee=50, ankle=0), armR=dict(flex=42, elbow=38),
              armL=dict(flex=42, elbow=38))
    kw.update(person)
    pr = figure.person(ctx, bx + fl * rig_['size'] * 0.06, gy, height, build, 'sit', yaw=0.0 if fl == 1 else 180.0, t=t, **kw)
    if reins:
        try:
            hand = pr.screen('handR')
        except Exception:
            hand = None
        if hand:
            leash(ctx, hand, anchor(rig_, 'mouth'), slack=0.06, lw=max(2.5, height * 0.012))
    return pr


def leash(ctx, hand, collar_pt, slack=0.18, col='ink', lw=5.0):
    """a lead from a hand to a collar (`anchor(rig, 'collar')`): it hangs in a curve, more with more slack, and
    follows both ends, so the dog and its person stay tied together whatever they do"""
    (x0, y0), (x1, y1) = hand, collar_pt
    d = math.hypot(x1 - x0, y1 - y0)
    sag = d * slack
    def path():
        ctx.move_to(x0, y0)
        ctx.curve_to(C.mix(x0, x1, 0.3), C.mix(y0, y1, 0.3) + sag * 1.3, C.mix(x0, x1, 0.75), C.mix(y0, y1, 0.75) + sag * 1.3, x1, y1)
    _line(ctx, path, lw, look.S().col(col))


def flock(n, x, y, size, seed=1, spread=1.0):
    """n flying birds in a loose V behind the leader at x, y (facing right; mirror the x offsets for left), no two
    beating in step: `for b in animals.flock(7, x, y, 60): animals.bird(ctx, mode='fly', t=t, **b)`"""
    r = C.rnd(seed)
    out = [dict(x=x, y=y, size=size, seed=seed * 13)]
    for i in range(1, n):
        row, side = (i + 1) // 2, (1 if i % 2 else -1)
        out.append(dict(x=x - row * size * 1.15 * spread + r.uniform(-0.15, 0.15) * size,
                        y=y + side * row * size * 0.62 * spread + r.uniform(-0.12, 0.12) * size,
                        size=size * r.uniform(0.9, 1.05), seed=seed * 13 + i * 5 + r.randint(0, 9)))
    return sorted(out, key=lambda b: b['y'])


def herd(kind, n, x0, x1, y, size, seed=1, depth=0.12, poses=('stand', 'stand', 'eat', 'look_up', 'stand', 'eat')):
    """n animals between x0 and x1 that do not look copied: uneven gaps, sizes, tints, poses and idle timing, a few
    turned round, the far ones higher, smaller and first. Returns keyword sets, back to front:
    `for a in animals.herd('sheep', 9, 200, 1700, 820, 150): animals.animal(ctx, t=t, **a)`"""
    r = C.rnd(seed)
    out = []
    step = (x1 - x0) / max(n, 1)
    last_pose = None
    for i in range(n):
        d = r.random()                                          # 0 = far, 1 = near
        pose = r.choice([p_ for p_ in poses if p_ != last_pose or p_ == 'stand'])
        last_pose = pose
        out.append(dict(kind=kind, x=x0 + step * (i + 0.5) + r.uniform(-0.32, 0.32) * step, y=y - (1 - d) * size * depth * 4,
                        size=size * (1 - (1 - d) * depth * 1.6) * r.uniform(0.92, 1.06), pose=pose, flip=r.random() < 0.3,
                        seed=seed * 31 + i * 7, tint=r.uniform(-0.1, 0.06) - (1 - d) * 0.05))
    return sorted(out, key=lambda a: a['y'])


def fish(ctx, x, y, size, t=0.0, dist=None, coat='secondary', expr='neutral', flip=False, seed=0, tag='fish'):
    """a fish from the side; x, y is its middle, size its length in px. It swims by a wave that runs down the body
    and grows toward the tail; pass dist= (px covered) and the wave keeps step with the water it moves through."""
    if size < 1:
        return
    s = look.S()
    col = s.col(coat)
    k = size / U
    eye, brow, _, _, _, _, _, shut = _expr(expr)
    ph = (dist / (size * 0.9) * TAU) if dist is not None else t * 5.0
    ph += seed
    n = 8
    xs = [110 - 220 * i / n for i in range(n + 1)]
    ys = [26 * (i / n) ** 1.8 * math.sin(ph - i * 0.62) for i in range(n + 1)]
    rad = [22, 44, 54, 56, 50, 40, 28, 17, 10]
    ctx.save(); ctx.translate(x, y); ctx.scale(-k if flip else k, k)
    C.log_box(ctx, -150, -75, 300, 150, tag)
    fin = C.shade(col, -0.2)
    ta = math.atan2(ys[-1] - ys[-2], xs[-1] - xs[-2])            # the tail fin swings with the last link
    for sgn in (-1, 1):
        look.block(ctx, lambda: _leaf(ctx, (xs[-1] + 6, ys[-1]), math.pi / 2 - (ta - math.pi) + sgn * 0.62, 58, 34, False), fin, shadow=False)
    look.block(ctx, lambda: _leaf(ctx, (xs[3], ys[3] - rad[3] * 0.8), 1.05, 46, 44, False), fin, shadow=False)        # the back fin
    look.block(ctx, lambda: _chain(ctx, list(zip(xs, ys)), rad), col)
    ctx.save(); ctx.new_path(); _chain(ctx, list(zip(xs, ys)), rad); ctx.clip()
    ctx.new_path(); C.oval(ctx, 10, 52, 130, 34); C.fill(ctx, C.alpha(C.mixc(col, s.paper, 0.6), 0.7)); ctx.restore()
    look.block(ctx, lambda: _leaf(ctx, (xs[2] - 6, ys[2] + 14), 2.0 + 0.25 * math.sin(ph * 0.5), 36, 26, False), fin, shadow=False)   # the side fin
    fink = s.ink if sum(col[:3]) / 3 > 0.38 else s.paper
    _eye(ctx, (xs[0] - 6, ys[0] - 10), 8.5, 'line' if shut else eye, None if shut else brow, 5, fink, (0, 0), t, seed)
    _line(ctx, lambda: (ctx.move_to(xs[0] + 20, 8), ctx.curve_to(xs[0] + 12, 12, xs[0] + 4, 12, xs[0] - 2, 6)), 4, fink)
    ctx.restore()


# ---------------------------------------------------------------- review sheets
def _page(w, h):
    import cairo
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def _band(ctx, x, y, w, h, gy):
    s = look.S()
    C.rect(ctx, x, y, w, h, s.col('bg'))
    C.rect(ctx, x, gy, w, y + h - gy, C.mixc(s.col('bg'), s.ink, 0.12))


def _sheets(out):
    from . import style
    root = os.path.dirname(C.KIT)
    brands = [os.path.join(root, 'examples', b, 'brand.json') for b in ('blank', 'kerfuffle')]
    base = out[:-4] if out.lower().endswith('.png') else out
    made = []
    kinds = list(KINDS)
    # 2. expressions
    names = list(EXPRESSIONS); cw, chh = 240, 230; rows = ('dog', 'cat', 'horse', 'pig')
    s, ctx = _page(cw * len(names), chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, kd in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 44
            _band(ctx, 0, y0, cw * len(names), chh, gy)
            for i, nm in enumerate(names):
                size = 96 if kd != 'pig' else 90
                animal(ctx, i * cw + cw * 0.45, gy, size, kd, expr=nm, t=0.9 + i * 0.37, seed=i, talk=0.0)
                look.label(ctx, nm, i * cw + cw / 2, gy + 30, 15)
    s.write_to_png(base + '-expressions.png'); made.append(base + '-expressions.png')
    # 3. poses, and a sit-down eased with blend
    pn = list(POSES); cw, chh = 290, 250; rows = ('dog', 'cat', 'horse', 'cow')
    cols = pn + ['blend .33', 'blend .66', 'chew', 'talk']
    s, ctx = _page(cw * len(cols), chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, kd in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 44
            _band(ctx, 0, y0, cw * len(cols), chh, gy)
            for i, nm in enumerate(cols):
                kw = dict(pose=nm) if nm in POSES else {}
                if nm.startswith('blend'):
                    kw = dict(pose=blend('stand', 'sit', float(nm[5:])))
                if nm == 'chew':
                    kw = dict(pose='eat', chew=1.0)
                if nm == 'talk':
                    kw = dict(talk=1.0, expr='happy')
                animal(ctx, i * cw + cw * 0.45, gy, 108, kd, t=1.3 + i * 0.21, seed=i, **kw)
                look.label(ctx, nm, i * cw + cw / 2, gy + 30, 15)
    s.write_to_png(base + '-poses.png'); made.append(base + '-poses.png')
    # 4. gaits: 12 phases of a cycle; the dot under each animal is one fixed spot of ground
    n = 12; cw, chh = 160, 170; rows = [(kd, gt) for kd in ('dog', 'cat', 'horse') for gt in GAITS]
    s, ctx = _page(cw * n, chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, (kd, gt) in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 40
            _band(ctx, 0, y0, cw * n, chh, gy)
            size = 76
            Ls = stride_of(kd, size, gt)
            for i in range(n):
                d = Ls * i / n
                animal(ctx, i * cw + cw * 0.45, gy, size, kd, dist=d, gait=gt, t=i / n, seed=1)
            look.label(ctx, f'{kd} {gt}: one cycle, {Ls:.0f} px of ground', 12, gy + 28, 14, align='l')
    s.write_to_png(base + '-gaits.png'); made.append(base + '-gaits.png')
    # 5. birds: the kinds, expressions, a walk, a wing beat, a glide path
    n = 12; cw, chh = 160, 210
    s, ctx = _page(cw * n, chh * 5 * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri in range(5):
            y0 = (bi * 5 + ri) * chh; gy = y0 + chh - 40
            _band(ctx, 0, y0, cw * n, chh, gy if ri not in (3, 4) else y0 + chh)
            if ri == 0:
                cells = [('songbird', {}), ('duck', {}), ('crow', {}), ('songbird', dict(mode='perch', expr='sleepy')), ('duck', dict(flip=True)),
                         ('crow', dict(talk=1.0, expr='angry')), ('songbird', dict(expr='happy')), ('songbird', dict(expr='surprised')),
                         ('duck', dict(expr='love')), ('crow', dict(expr='worried')), ('songbird', dict(expr='sad')), ('duck', dict(mode='swim'))]
                for i, (kd, kw) in enumerate(cells):
                    if kw.get('mode') == 'swim':
                        C.rect(ctx, i * cw, gy - 30, cw, 30, look.S().col('secondary'))
                        bird(ctx, i * cw + cw / 2, gy - 30, 110, kd, t=0.7 + i, seed=i, **kw)
                    else:
                        bird(ctx, i * cw + cw / 2, gy, 110, kd, t=0.7 + i * 0.4, seed=i, **kw)
                    look.label(ctx, ' '.join([kd] + [str(v) for kk, v in kw.items() if kk in ('mode', 'expr')]), i * cw + cw / 2, gy + 28, 12)
            elif ri in (1, 2):
                kd = ('songbird', 'duck')[ri - 1]
                Ls = bird_stride(kd, 100)
                for i in range(n):
                    bird(ctx, i * cw + cw / 2, gy, 100, kd, mode='walk', dist=Ls * i / n, t=i / n, seed=1)
                look.label(ctx, f'{kd} walk: one cycle, {Ls:.0f} px of ground; the head thrusts, nothing bounces', 12, gy + 28, 14, align='l')
            elif ri == 3:
                for i in range(n):
                    bird(ctx, i * cw + cw / 2, y0 + chh * 0.5, 90, ('songbird', 'crow')[i >= 6], mode='fly', flap=(i % 6) / 5, t=0.5, seed=1)
                look.label(ctx, 'fly: the wing beat, flap = 0 .. 1 (songbird, crow)', 12, y0 + chh - 12, 14, align='l')
            else:
                a_, b_ = (90, y0 + chh - 75), (cw * n - 900, y0 + 75)
                for i in range(9):
                    tt = i / 8 * 2.0
                    gx, gyy, tl_ = glide(tt, 0.0, 2.0, a_, b_)
                    bird(ctx, gx, gyy, 70, 'songbird', mode='fly', t=tt, tilt=tl_, seed=2)
                for b_ in flock(7, cw * n - 520, y0 + 60, 46, seed=3):
                    bird(ctx, mode='fly', t=0.3, kind='crow', **b_)
                look.label(ctx, 'glide(t, t0, dur, a, b): one eased arc, the body follows the path          flock(7, ...): a loose V, no two beating in step', 12, y0 + chh - 12, 14, align='l')
    s.write_to_png(base + '-birds.png'); made.append(base + '-birds.png')
    # 6. in use: a herd that is not copied, things attached with anchor(), an expression eased, fish
    W_, H_ = 1920, 650
    s, ctx = _page(W_, H_ * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        y0 = bi * H_; gy = y0 + 330
        _band(ctx, 0, y0, W_, 400, gy - 70)
        for a in herd('sheep', 7, 40, 1080, gy, 112, seed=4):
            animal(ctx, t=2.0, **a)
        dg = animal(ctx, 1330, gy, 120, 'dog', dist=30, gait='trot', expr='happy', t=1.0)
        mx, my = anchor(dg, 'mouth')
        look.block(ctx, lambda: _cap(ctx, (mx - 22, my + 5), (mx + 30, my - 3), 6, 6), 'muted', shadow=False)   # a stick in its mouth
        cw_ = animal(ctx, 1660, gy, 190, 'cow', pose='eat', chew=1.0, t=0.7, seed=3)
        bx, by = anchor(cw_, 'back')
        bird(ctx, bx, by + 3, 62, 'songbird', mode='perch', t=1.1, seed=5, shadow=False, flip=True)
        look.label(ctx, "herd('sheep', 7, ...): uneven gaps, sizes, tints, poses; far ones first      anchor(rig, 'mouth' | 'back' | 'collar')", 16, y0 + 384, 14, align='l')
        y1 = y0 + 400
        _band(ctx, 0, y1, W_, 250, y1 + 190)
        d2 = animal(ctx, 1040, y1 + 190, 92, 'dog', pose='sit', collar='primary', markings=('socks', 'patches'), expr='happy', t=0.6, seed=4)
        leash(ctx, (1180, y1 + 40), anchor(d2, 'collar'))
        C.rect(ctx, 1174, y1 + 30, 12, 160, look.S().col('muted'))
        animal(ctx, 880, y1 + 190, 70, 'cat', markings=('stripes', 'socks'), coat='accent', t=0.2, seed=8)
        hs = animal(ctx, 680, y1 + 190, 104, 'horse', dist=40, gait='trot', t=0.4, seed=6)
        ride(ctx, hs, 112, 'pop', t=0.4)
        for i in range(3):
            tt = i * 0.14
            animal(ctx, 100 + i * 170, y1 + 190, 76, 'cat', expr=acting([(0.0, 'neutral'), (0.2, 'surprised')], tt * 2.4, dur=0.5), t=0.3, seed=2)
        look.label(ctx, "acting([(0, 'neutral'), (0.2, 'surprised')], t): eased           ride(ctx, rig, height)       markings=('stripes', 'socks')    collar=, leash(...)", 16, y1 + 222, 14, align='l')
        C.rect(ctx, 1240, y1, W_ - 1240, 250, look.S().col('secondary'))
        for i in range(4):
            fish(ctx, 1340 + i * 165, y1 + 70, 130, t=i * 0.3, coat='accent', seed=1)
            fish(ctx, 1340 + i * 165, y1 + 160, 110, t=i * 0.3 + 0.2, coat='soft', flip=True, seed=2, expr='surprised' if i == 2 else 'neutral')
        look.label(ctx, "fish(...): a wave that grows toward the tail", 1250, y1 + 236, 14, col='paper', align='l')
    s.write_to_png(base + '-scene.png'); made.append(base + '-scene.png')
    # 7. sitting, facing the camera
    cols = [('dog', 'neutral'), ('dog', 'joy'), ('dog', 'thinking'), ('cat', 'neutral'), ('cat', 'smug'), ('cat', 'shock'),
            ('pig', 'happy'), ('cow', 'deadpan'), ('sheep', 'worried'), ('goat', 'wink'), ('cat', 'love'), ('dog', 'sad')]
    cw, chh = 160, 250
    s, ctx = _page(cw * len(cols), chh * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        y0 = bi * chh; gy = y0 + chh - 44
        _band(ctx, 0, y0, cw * len(cols), chh, gy)
        for i, (kd, nm) in enumerate(cols):
            front(ctx, i * cw + cw / 2, gy, 140, kd, expr=nm, t=0.9 + i * 0.37, seed=i, tilt=0.22 if nm == 'thinking' else 0.0)
            look.label(ctx, f'{kd} {nm}', i * cw + cw / 2, gy + 30, 14)
    s.write_to_png(base + '-front.png'); made.append(base + '-front.png')
    # riders and leads: a person on the back, a dog on a lead, both ways round
    W, chh = 1920, 470
    s, ctx = _page(W, chh * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        y0 = bi * chh; gy = y0 + chh - 60
        _band(ctx, 0, y0, W, chh, gy)
        for i, (kd, fl, gt, d, sz) in enumerate((('horse', False, 'walk', 120, 225), ('horse', True, 'trot', 300, 225),
                                                 ('cow', False, 'walk', 60, 190), ('bear', True, 'walk', 200, 190))):
            x = 250 + i * 475
            r = animal(ctx, x, gy, sz, kd, dist=d, gait=gt, t=0.5 + i, flip=fl, seed=i)
            ride(ctx, r, sz, t=0.5 + i, reins=kd == 'horse')
            look.label(ctx, kd + ', ' + gt + (', flip' if fl else ''), x, gy + 38, 17)
    s.write_to_png(base + '-ride.png'); made.append(base + '-ride.png')
    # secondary motion: the spine in a gallop, a halt with follow-through
    n = 10; cw, chh = 192, 230
    s, ctx = _page(cw * n, chh * 3 * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, (kd, what) in enumerate((('horse', 'gallop'), ('dog', 'gallop'), ('dog', 'halt'))):
            y0 = (bi * 3 + ri) * chh; gy = y0 + chh - 44
            _band(ctx, 0, y0, cw * n, chh, gy)
            size = 100 if kd == 'horse' else 92
            for i in range(n):
                if what == 'gallop':
                    Ls = stride_of(kd, size, 'gallop')
                    animal(ctx, i * cw + cw * 0.45, gy, size, kd, dist=Ls * i / n, gait='gallop', t=i / n, seed=1)
                else:
                    Ls = stride_of(kd, size, 'walk')
                    d = Ls * min(i, 3) / 8
                    animal(ctx, i * cw + cw * 0.45, gy, size, kd, dist=d, gait='walk', t=i / 8, seed=1, settle=C.clamp((i - 3) / 6))
            look.label(ctx, f'{kd} gallop: the back arches as the hind feet come under and stretches as the forefeet reach; the shoulders stay level'
                       if what == 'gallop' else 'dog walk, then a halt (settle 0 .. 1): the feet step to the stand, the head goes on a little, the tail and the ears swing on and die out',
                       12, gy + 30, 14, align='l')
    s.write_to_png(base + '-motion.png'); made.append(base + '-motion.png')
    # 1. the family to scale, on a hand-drawn style too (drawn last: that style brings its own label font)
    W_, H_ = 1920, 560
    s, ctx = _page(W_, H_ * 3)
    for bi, b in enumerate(brands + [os.path.join(root, 'styles', 'marker-whiteboard', 'brand.json')]):
        style.load(b)
        y0 = bi * H_; gy = y0 + 300
        _band(ctx, 0, y0, W_, 360, gy)
        px = 98                                               # px per metre: the large animals to scale
        x = 30
        for kd in ('horse', 'cow', 'lion', 'bear', 'deer', 'goat', 'sheep', 'pig'):
            size = SCALE[kd] * px
            wd = (KINDS[kd]['body'] + 0.9) * size
            animal(ctx, x + wd * 0.42, gy, size, kd, t=1.0 + x * 0.01, seed=x)
            look.label(ctx, kd, x + wd * 0.42, gy + 40, 17)
            x += wd + 14
        animal(ctx, 1790, gy, 3.0 * px * 0.6, 'giraffe', t=0.4, seed=2, flip=True)
        look.label(ctx, 'giraffe x0.6', 1790, gy + 40, 17)
        gy = y0 + 500                                         # the small ones closer, each at the size a film would use
        _band(ctx, 0, y0 + 360, W_, 200, gy)
        x = 60
        for kd, size in (('dog', 118), ('fox', 104), ('cat', 96), ('mouse', 66), ('pig', 100), ('sheep', 104), ('cat', 60), ('fox', 60)):
            wd = (KINDS[kd]['body'] + 0.9) * size
            x += KINDS[kd]['tail'][0] * size * (0.5 if KINDS[kd]['tail'][0] < 1 else 1.0)
            animal(ctx, x + wd * 0.42, gy, size, kd, t=1.0 + x * 0.01, seed=x)
            look.label(ctx, kd + (' (60 px)' if size == 60 else ''), x + wd * 0.42, gy + 36, 17)
            x += wd + 26
    s.write_to_png(base + '-family.png'); made.append(base + '-family.png')
    return made


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/animals.png'
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for f in _sheets(out):
        print('wrote', f)
    fails = check()
    for f in fails:
        print('FAIL', f)
    if fails:
        sys.exit(1)
    print('animals: feet planted, cycles loop, legs inside the body, poses grounded.')
