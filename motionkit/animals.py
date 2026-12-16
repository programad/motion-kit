"""Animals: one quadruped skeleton, many animals. A dog, a cat, a horse, a cow, a sheep, a goat and a pig are
parameter sets of the same rig (spine, neck, head, four two-bone legs solved by IK, a tail chain, ears), so every
gait, pose and expression works on all of them, and a new animal is a new entry in `KINDS`.

    animals.animal(ctx, x, y, 220, 'dog', t=t)                                  # stands, breathes, blinks
    animals.animal(ctx, x0 + d, y, 220, 'horse', dist=d, gait='trot', t=t)      # d = px covered: feet stay planted
    animals.animal(ctx, x, y, 160, 'cat', pose=animals.blend('stand', 'sit', k), expr='happy', t=t)
    animals.animal(ctx, x, y, 220, 'dog', expr='angry', talk=bark, flip=True)   # faces left
    animals.bird(ctx, x, y, 90, mode='fly', t=t)                                # also 'walk' (dist=) and 'perch'
    animals.animal(ctx, x + dx, y + dy, 220, 'dog', dist=d, yaw=35, pitch=12)   # three-quarter; dx, dy = animals.travel(d, 35, 12)
    animals.animal(ctx, x, y, 220, 'cat', look_to=(px, py), t=t)                # the neck and the head turn to a point
    animals.pet(ctx, x, y, 110, 'dog', u=u, t=t)                                # a person's hand lands on its head; also feed, fetch
    animals.sniff(ctx, x, y, dict(kind='dog', size=110), dict(kind='cat', size=60), u=u)    # also in_file, land_on, the pose 'bow'
    animals.animal(ctx, x0 + d, y, 50, 'rabbit', dist=d, gait='hop', t=t)       # a bound; also 'squirrel'; 'elephant', 'turtle'
    animals.bird(ctx, x0 + d, y, 80, 'chicken', mode='walk', dist=d, t=t)       # its wattle swings after the head
    animals.upright(ctx, x + dx, y + dy, 120, 'penguin', dist=d, yaw=60, t=t)   # it waddles; 'owl' turns its head: turn=170
    animals.frog(ctx, x, y, 40, jump=u, t=t)                                    # crouch, push, one parabola, land at x + reach
    animals.on_lap(ctx, x, y, 44, 'cat', u=u, t=t)                              # a person on a sofa; the cat leaps onto the lap
    animals.leap(ctx, x, y, 44, 'cat', u=u, to=props.sofa(ctx, ...)['seats'][1], flip=True)   # onto a sofa (or any point)
    animals.rub(ctx, x, y, 46, 'cat', u=u, t=t)                                 # in front of one shin, behind the other
    animals.walk_dog(ctx, x, y, 74, d, 'dog', t=t, pull=1.0)                    # a taut lead, the person leaning back
    look.character(ctx, lambda c: animals.animal(c, x, y, 150, 'cat'), at=(x, y))   # in a look: the eyes keep their glint

x, y is the ground under the middle of the body; `size` is the height at the withers (the top of the shoulders)
in px. `SCALE` holds real heights, so a cast is drawn to scale: size = px_per_metre * SCALE[kind] (for the birds
and the frog, which stand on two legs or sit, it is the whole height).
Side view facing right; `flip=True` faces left; `yaw=` turns it to any angle. Colours are brand colour NAMES
(`coat=`), shaded here. Where two things touch (a hand, a nose, a ball, a bird) the point is solved, and the
function returns the two points and the px between them.

    python -m motionkit.animals out/animals.png      # the review sheets on two brands, and the checks
"""
import math, os, sys
from . import core as C
from . import look
from . import faces

_WIDE = 0.88                                # a body is this wide for its depth, seen from in front (a kind says `wide=`)
_NECK_SHARE = 0.38                          # of a look at a point, the neck does this much and the head the rest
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
    'cat': dict(wide=0.95, cheek=0.6, prof=dict(dip=-0.06, tuck=0.2, wither=0.0, croup=0.06), body=0.92, chest=0.25, rump=0.24, neck=0.24, a_neck=0.75, neck_r=(0.2, 0.17), head=0.235, a_head=0.05,
                muzzle=0.1, muzzle_r=0.09, ear=('point', 0.23, 0.2, 0.2), tail=(0.95, 0.35, 0.26, 0.055, 0.04),
                leg_w=(0.075, 0.055), paw=(0.13, 0.055), stride=0.75, coat='muted', eye=0.04, whiskers=True),
    'horse': dict(flare=True, prof=dict(wither=0.1, dip=0.12, croup=0.06, tuck=0.2, breast=0.1), body=0.8, chest=0.205, rump=0.21, neck=0.54, a_neck=0.88, neck_r=(0.18, 0.1), head=0.105, a_head=0.85,
                  muzzle=0.27, muzzle_r=0.07, ear=('point', 0.12, 0.075, 0.05), tail=(0.62, -1.15, -0.06, 0.075, 0.05),
                  leg_w=(0.055, 0.036), paw=(0.085, 0.06), hoof=True, stride=0.95, coat='primary', eye=0.027,
                  mane=True, dark_tail=True, nod=1.35),
    'cow': dict(wide=1.0, prof=dict(dip=0.04, wither=0.08, croup=0.08, tuck=0.06, sag=0.05, breast=0.12), body=1.02, chest=0.275, rump=0.265, neck=0.3, a_neck=0.3, neck_r=(0.2, 0.15), head=0.135, a_head=0.62,
                muzzle=0.21, muzzle_r=0.1, ear=('leaf', 0.17, 0.1, 1.25), tail=(0.62, -1.4, -0.02, 0.022, 0.018),
                leg_w=(0.07, 0.05), paw=(0.1, 0.06), hoof=True, stride=0.8, coat='paper', eye=0.024, horns=0.14,
                patches=True, tuft=True, nose='soft', nod=1.2),
    'sheep': dict(wide=1.0, body=0.82, chest=0.29, rump=0.29, neck=0.25, a_neck=0.6, neck_r=(0.17, 0.13), head=0.12, a_head=0.5,
                  muzzle=0.17, muzzle_r=0.085, ear=('leaf', 0.15, 0.085, 1.7), tail=(0.12, -0.6, 0.0, 0.05, 0.04),
                  leg_w=(0.045, 0.036), paw=(0.075, 0.05), hoof=True, stride=0.6, coat='paper', eye=0.022, wool=True,
                  skin='ink'),
    'goat': dict(prof=dict(tuck=0.2, sag=0.04, croup=0.06), body=0.9, chest=0.23, rump=0.22, neck=0.33, a_neck=0.9, neck_r=(0.15, 0.1), head=0.115, a_head=0.45,
                 muzzle=0.19, muzzle_r=0.075, ear=('leaf', 0.16, 0.08, 1.75), tail=(0.14, 1.1, 0.1, 0.045, 0.03),
                 leg_w=(0.05, 0.036), paw=(0.075, 0.05), hoof=True, stride=0.7, coat='secondary', eye=0.024, horns=0.2,
                 beard=True),
    'pig': dict(wide=1.0, prof=dict(dip=-0.04, tuck=0.04, sag=0.06, wither=0.0), body=1.0, chest=0.33, rump=0.325, neck=0.2, a_neck=0.12, neck_r=(0.29, 0.22), head=0.2, a_head=0.22,
                muzzle=0.17, muzzle_r=0.105, ear=('point', 0.2, 0.17, 0.75), tail=(0.3, 0.35, 0.72, 0.024, 0.018), tail_len=0.46, tail_n=12,
                leg_w=(0.08, 0.06), paw=(0.09, 0.055), hoof=True, stride=0.55, coat='soft', eye=0.022, snout=True),
    'fox': dict(cheek=0.8, mask=True, prof=dict(tuck=0.38, dip=0.03, breast=0.06), body=0.98, chest=0.2, rump=0.18, neck=0.3, a_neck=0.7, neck_r=(0.15, 0.115), head=0.155, a_head=0.15,
                muzzle=0.23, muzzle_r=0.055, ear=('point', 0.2, 0.15, 0.25), tail=(0.72, -0.6, 0.11, 0.055, 0.1),
                leg_w=(0.06, 0.042), paw=(0.11, 0.05), stride=0.85, coat='primary', eye=0.032, dark_legs=True, tuft=True),
    'bear': dict(wide=1.0, prof=dict(wither=0.14, dip=0.02, tuck=0.08, sag=0.03, croup=0.0), body=0.85, chest=0.34, rump=0.34, neck=0.26, a_neck=0.3, neck_r=(0.28, 0.2), head=0.2, a_head=0.3,
                 muzzle=0.17, muzzle_r=0.09, ear=('leaf', 0.1, 0.12, 0.3), tail=(0.08, 0.2, 0.0, 0.05, 0.04),
                 leg_w=(0.11, 0.09), paw=(0.17, 0.07), stride=0.7, coat='muted', eye=0.024),
    'deer': dict(prof=dict(tuck=0.36, wither=0.06, dip=0.08, breast=0.1, croup=0.06), body=0.78, chest=0.19, rump=0.2, neck=0.44, a_neck=1.05, neck_r=(0.14, 0.085), head=0.1, a_head=0.4,
                 muzzle=0.19, muzzle_r=0.06, ear=('leaf', 0.17, 0.09, 1.0), tail=(0.1, 0.9, 0.0, 0.04, 0.03),
                 leg_w=(0.042, 0.028), paw=(0.07, 0.05), hoof=True, stride=0.95, coat='accent', eye=0.026, horns=0.26, antlers=True, nod=1.25),
    'mouse': dict(wide=1.0, prof=dict(dip=-0.1, tuck=0.0, wither=0.0), body=1.1, chest=0.34, rump=0.36, neck=0.2, a_neck=0.25, neck_r=(0.3, 0.22), head=0.25, a_head=0.2,
                  muzzle=0.2, muzzle_r=0.07, ear=('leaf', 0.24, 0.3, 0.35), tail=(1.3, 0.15, 0.09, 0.03, 0.015),
                  leg_w=(0.075, 0.06), paw=(0.16, 0.06), stride=0.6, coat='muted', eye=0.04, whiskers=True),
    'lion': dict(wide=0.92, mask=True, prof=dict(tuck=0.36, wither=0.08, dip=0.08, breast=0.08), body=0.98, chest=0.27, rump=0.23, neck=0.3, a_neck=0.7, neck_r=(0.2, 0.17), head=0.2, a_head=0.12,
                 muzzle=0.13, muzzle_r=0.1, ear=('leaf', 0.09, 0.11, 0.35), tail=(0.85, -0.9, 0.2, 0.03, 0.025),
                 leg_w=(0.09, 0.07), paw=(0.16, 0.065), stride=0.85, coat='accent', eye=0.028, tuft=True, ruff=True),
    'giraffe': dict(prof=dict(wither=0.12, dip=0.0, tuck=0.3, breast=0.15, croup=0.0), body=0.52, chest=0.15, rump=0.14, neck=0.72, a_neck=1.22, neck_r=(0.1, 0.055), head=0.065, a_head=0.45,
                    muzzle=0.13, muzzle_r=0.04, ear=('leaf', 0.08, 0.04, 1.2), tail=(0.36, -1.35, -0.02, 0.014, 0.012),
                    leg_w=(0.04, 0.026), paw=(0.05, 0.035), hoof=True, stride=0.9, coat='accent', eye=0.016, horns=0.05,
                    spots=True, tuft=True, hock=1.04, nod=1.4),
    # drawn by the view drawer at any angle (view=True): long hind feet, a puff of a tail, it hops (gait='hop')
    'rabbit': dict(view=True, wide=0.95, cheek=0.5, fore_h=0.78, prof=dict(dip=-0.22, wither=0.0, croup=0.12, tuck=0.12, breast=0.04), body=0.78, chest=0.24, rump=0.37,
                   neck=0.18, a_neck=0.95, neck_r=(0.2, 0.17), head=0.2, a_head=0.3, muzzle=0.1, muzzle_r=0.1, ear=('leaf', 0.62, 0.17, 0.32), ear_in='soft',
                   rest=dict(hip=0.3, h_foot=0.35), tail=(0.04, 0.7, 0.0, 0.07, 0.06), puff=True, leg_w=(0.07, 0.045), paw=(0.12, 0.045), hind_paw=0.3, hock=1.3,
                   stride=0.45, hop=1.25, coat='muted', eye=0.042, whiskers=True, nose_col='soft'),
    'squirrel': dict(view=True, wide=0.9, cheek=0.5, fore_h=0.82, prof=dict(dip=-0.16, croup=0.08, tuck=0.2), body=0.74, chest=0.22, rump=0.32, neck=0.18,
                     a_neck=0.9, neck_r=(0.18, 0.15), head=0.22, a_head=0.15, muzzle=0.13, muzzle_r=0.08, ear=('leaf', 0.17, 0.12, 0.1),
                     tail=(1.35, 0.35, 0.0, 0.06, 0.26), tail_n=10, plume=True, tail_bend=(0.6, 1.25, 1.6, 1.7, 1.3, 0.5), rest=dict(hip=0.15, h_foot=0.25),
                     leg_w=(0.065, 0.045), paw=(0.12, 0.045), hind_paw=0.24, hock=1.25, stride=0.5, hop=1.4, coat='accent', eye=0.045, whiskers=True),
    # a trunk that swings after the head (trunk=(length, root r, tip r, curl)), fanned ears, tusks, toenails
    'elephant': dict(view=True, wide=1.0, prof=dict(dip=0.02, wither=0.08, croup=0.0, tuck=0.0, sag=0.05, breast=0.04), body=0.85, chest=0.28, rump=0.27,
                     neck=0.14, a_neck=0.45, neck_r=(0.3, 0.27), head=0.29, a_head=0.75, muzzle=0.05, muzzle_r=0.15, ear=('fan', 0.6, 0.52, 0.0),
                     trunk=(0.74, 0.11, 0.042, 0.6), tusks=0.2, tail=(0.42, -1.35, -0.02, 0.022, 0.018), tuft=True, leg_w=(0.13, 0.115),
                     paw=(0.06, 0.05), nails=True, hock=1.005, stride=0.55, coat='muted', eye=0.02, nod=0.8),
    # a shell from any angle; pose dict(shy=1) pulls the head in
    'turtle': dict(view=True, shell=True, wide=0.85, body=0.5, chest=0.44, rump=0.44, neck=0.3, a_neck=0.55, neck_r=(0.1, 0.085), neck_at=(0.6, 0.35),
                   head=0.12, a_head=0.05, muzzle=0.06, muzzle_r=0.085, ear=('none', 0.0, 0.0, 0.0), tail=(0.14, -0.2, 0.0, 0.04, 0.015), tail_at=(0.85, -0.6), nose_col='muted',
                   leg_w=(0.1, 0.09), paw=(0.08, 0.05), hock=1.0, stride=0.32, coat='secondary', skin='muted', eye=0.026),
}

# the outline of the trunk, as fractions of the chest / rump radius: dip = the back sinks between withers and croup
# (negative = it arches), wither / croup = they stand above the back, tuck = the belly rises toward the flank,
# sag = the belly hangs, breast = the chest comes forward of the shoulder. A kind overrides what differs: `prof=`.
_PROF = dict(dip=0.07, wither=0.05, croup=0.03, tuck=0.24, sag=0.0, breast=0.0)
_BACK = True                                # draw the back of the head (form, mane, ruff, markings); False only for the self-test

# the height at the withers in metres, to draw a cast to scale
SCALE = {'dog': 0.55, 'cat': 0.26, 'horse': 1.55, 'cow': 1.4, 'sheep': 0.7, 'goat': 0.72, 'pig': 0.65, 'fox': 0.4, 'bear': 1.0,
         'deer': 1.0, 'mouse': 0.06, 'lion': 1.1, 'giraffe': 3.0, 'rabbit': 0.22, 'squirrel': 0.12, 'elephant': 2.9, 'turtle': 0.15,
         'chicken': 0.45, 'penguin': 0.65, 'owl': 0.38, 'frog': 0.06}

# sh, hip: how far the shoulders / the hips drop to the ground (0..1); f_foot, h_foot: the feet move forward
# (0..1 of what the leg can reach along the ground); h_fold 1 = the hind leg folds under the body; neck, head: radians (neck + lifts, head
# + lowers the nose); tuck 0..1 brings the hips under the body (a sitting back is steep); neck_down 0..1 lowers the neck to graze; ear -1 up .. +1 back; tail: radians up;
# shy 0..1 a turtle pulls its head in; arch 0..1 a cat arches its back (to rub against a leg); hook 0..1 the tip of the tail curls over
POSES = {
    'stand':   {},
    'sit':     dict(sh=0.05, tuck=0.2, hip=1.0, h_fold=1.0, h_foot=0.16, neck=0.16, head=-0.05, tail=-0.5),
    'lie':     dict(sh=1.0, hip=1.0, h_fold=1.0, f_foot=1.0, h_foot=0.6, neck=0.08, head=0.06, tail=-0.7),
    'eat':     dict(sh=0.1, neck_down=1.0, tail=-0.1),
    'look_up': dict(neck=0.22, head=-0.65, ear=0.5),
    'alert':   dict(neck=0.26, head=-0.12, ear=-1.0, tail=0.45),
    'bow':     dict(sh=0.72, f_foot=1.0, neck=-0.3, head=-0.2, ear=-0.6, tail=0.85),     # a play bow: elbows down, rump up
}
_POSE_KEYS = ('tuck', 'sh', 'hip', 'f_foot', 'h_foot', 'h_fold', 'neck', 'head', 'neck_down', 'ear', 'tail', 'shy', 'arch', 'hook')

# phase offsets of (near hind, near fore, far hind, far fore) and the share of a cycle a foot is on the ground
GAITS = {
    'walk': ((0.0, 0.25, 0.5, 0.75), 0.68, 0.07),      # four-beat, lateral sequence: hind, then the fore of that side
    'trot': ((0.0, 0.5, 0.5, 0.0), 0.5, 0.11),         # diagonal pairs together
    'gallop': ((0.0, 0.48, 0.1, 0.6), 0.3, 0.17),      # hind pair, then fore pair; the back stays level (no bounce)
}

# the hop (a bound) of a rabbit or a squirrel, `gait='hop'` on a kind with `hop=` (its length a cycle, x the withers):
# the hind pair lands together beside where the forefeet were and pushes off, the body flies one arc, the forefeet
# land one after the other and the rump comes over them. Phases of the cycle: the hind feet on the ground from 0 to
# 0.4, the forefeet from 0.58 to 0.9. body: (u, hip dx, hip dy, shoulder dx, shoulder dy) in units of U, dy + is down.
HOP = dict(feet=(0.0, 0.0, -0.02, -0.05), hind=(0.0, 0.4), fore=(0.58, 0.9), land_h=0.22, land_f=0.16,
           body=((0.0, 0.07, 0.05, -0.02, -0.02), (0.15, 0.04, -0.02, 0.0, -0.12), (0.3, -0.02, -0.14, 0.02, -0.24),
                 (0.42, -0.07, -0.3, 0.04, -0.28), (0.52, -0.07, -0.3, 0.03, -0.14), (0.62, -0.04, -0.24, 0.01, 0.02),
                 (0.75, 0.02, -0.18, 0.0, 0.05), (0.88, 0.07, -0.08, -0.02, 0.02)))


def _hop_body(u):
    """the hips and shoulders through one hop (u 0..1): (hip dx, hip dy, shoulder dx, shoulder dy) in units of U, a
    smooth closed curve through HOP['body'] (a cardinal spline, so the body never jerks and the cycle loops)"""
    K = HOP['body']
    n = len(K)
    u = u % 1.0
    i = max(j for j in range(n) if K[j][0] <= u)
    u0, u1 = K[i][0], (K[i + 1][0] if i + 1 < n else 1.0)
    def at(j):
        return K[j % n][1:], K[j % n][0] + (j // n) * 1.0
    (p0, t0), (p1, t1), (p2, t2), (p3, t3) = at(i - 1 + n) if i == 0 else at(i - 1), at(i), at(i + 1), at(i + 2)
    if i == 0:
        t0 -= 1.0
    s_ = (u - u0) / (u1 - u0)
    h00, h10, h01, h11 = 2 * s_ ** 3 - 3 * s_ ** 2 + 1, s_ ** 3 - 2 * s_ ** 2 + s_, -2 * s_ ** 3 + 3 * s_ ** 2, s_ ** 3 - s_ ** 2
    out = []
    for k in range(4):
        m1 = (p2[k] - p0[k]) / (t2 - t0) * (u1 - u0)
        m2 = (p3[k] - p1[k]) / (t3 - t1) * (u1 - u0)
        out.append(h00 * p1[k] + h10 * m1 + h01 * p2[k] + h11 * m2)
    return out


def _hop_foot(ph, hind, home, Ls):
    """where a foot is through a hop, in rig units on the body (x, y up negative) and whether it is on the ground: on
    the ground it goes back as fast as the body goes on; in the air the hind foot trails back and swings forward
    tucked under the belly, the forefoot tucks under the chest and reaches forward to land"""
    a, b = HOP['hind'] if hind else HOP['fore']
    land = home + U * (HOP['land_h'] if hind else HOP['land_f'])
    if a <= ph < b:
        return land - (ph - a) * Ls, 0.0, True, 0.0
    lift = land - (b - a) * Ls
    s0 = ((ph - b) % 1.0) / (1.0 - (b - a))
    s_ = C.mix(s0, C.inout(s0), 0.5)                            # it leaves the ground at once and slows as it lands
    if hind:                                                    # trails back off the ground, then comes forward tucked under the belly
        q = ((lift, 0.0), (lift - 0.08 * U, -0.14 * U), (land, -0.22 * U), (land, 0.0))
    else:                                                       # tucks under the chest, then reaches forward and down to land
        q = ((lift, 0.0), (lift, -0.16 * U), (land + 0.08 * U, -0.14 * U), (land, 0.0))
    v = 1 - s_
    return (v ** 3 * q[0][0] + 3 * v * v * s_ * q[1][0] + 3 * v * s_ * s_ * q[2][0] + s_ ** 3 * q[3][0],
            min(0.0, v ** 3 * q[0][1] + 3 * v * v * s_ * q[1][1] + 3 * v * s_ * s_ * q[2][1] + s_ ** 3 * q[3][1]), False, s0)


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
    if gait == 'hop':
        return p['hop'] * size
    beta = GAITS[gait][1]
    top = 1 - 0.03 - max(p['chest'], p['rump']) * 1.2 - p['paw'][1]
    slack = math.sqrt((top * _SLACK * (_STRETCH - 0.005)) ** 2 - top ** 2)             # how far a foot can go fore and aft of its hip
    k = {'walk': 1.0, 'trot': 1.25, 'gallop': 2.0}.get(gait, 1.0)
    return min(p['stride'] * k, 2 * slack / beta * 0.92) * size


def rig(kind='dog', pose='stand', dist=None, gait='walk', t=0.0, seed=0, expr='neutral', ears=None, settle=0.0, look=None, lean=None):
    """the skeleton in rig units (withers at -300, ground at 0, facing +x): every joint, for drawing and for checks.
    dist: ground covered in rig units (None = it stands still). settle 0..1: it comes to a halt from that step.
    look: a point in rig units the head looks at (the neck does part of the turn, the head the rest, the eye the last
    bit). lean: (x, y, amount 0..1) a point the head and neck press toward (a hand that pets it)."""
    p = KINDS[kind]
    po = blend(pose, pose, 0) if isinstance(pose, str) else {k: pose.get(k, 0.0) for k in _POSE_KEYS}
    rest = p.get('rest', {})                                    # a rabbit rests crouched: its pose keys never go below these
    po = {k: max(v, rest.get(k, v)) for k, v in po.items()}
    ex = _expr(expr)
    L = lambda v: v * U
    chest, rump, body = L(p['chest']), L(p['rump']), L(p['body'])
    breath = 1 + 0.022 * math.sin(t * 1.7 + seed)               # breathing widens the chest; nothing bobs
    ph_h = L(p['paw'][1])
    Uf = U * p.get('fore_h', 1.0)                               # a rabbit's shoulders stand lower than its rump
    legs = ((U - L(0.03) - rump * 1.2 - ph_h) * p.get('hock', _HOCK), (Uf - chest * 1.2 - ph_h) * _SLACK)     # hind, fore: nearly straight when it stands
    knee_r = L(p['leg_w'][0] + p['leg_w'][1]) * 0.52            # a knee that rests on the ground has its middle this high

    def stance_of(q):
        """shoulders, hips and the four resting feet of a pose. The hind feet are the anchor: to sit, the hips come
        down over them and the shoulders come back, and the forefeet step back under the shoulders."""
        q = {k_: max(q.get(k_, 0.0), v_) for k_, v_ in rest.items()} if rest else q
        sy = C.mix(-(Uf - chest), -chest, q.get('sh', 0.0))
        hy_ = C.mix(-(U - L(0.03) - rump), -rump, q.get('hip', 0.0))
        sp = max(body * (1 - q.get('tuck', 0.0)), abs(hy_ - sy) * 1.2)       # a sitting back leans, it never stands upright
        hp = (-body / 2, hy_)
        sh_ = (hp[0] + math.sqrt(max(sp ** 2 - (hy_ - sy) ** 2, 1.0)), sy)
        xs = []
        for i_, (top_, home_) in enumerate(((hp, hp[0] - L(0.02)), (sh_, sh_[0] + L(0.015)), (hp, hp[0] + L(0.05)), (sh_, sh_[0] - L(0.05)))):
            fwd = q.get('h_foot', 0.0) if i_ % 2 == 0 else q.get('f_foot', 0.0)
            if fwd:                                             # the foot goes forward along the ground, within reach
                ty = top_[1] + (rump if i_ % 2 == 0 else chest) * 0.2
                if i_ % 2 == 0:
                    tgt = top_[0] + 0.995 * math.sqrt(max(legs[0] ** 2 - (ty + ph_h) ** 2, 0.0)) - (L(0.05) if i_ >= 2 else 0)
                else:                                           # a foreleg laid forward rests on its knee: the paw lies ahead of it
                    tgt = top_[0] + math.sqrt(max((legs[1] * 0.52) ** 2 - (ty + knee_r) ** 2, 0.0)) + \
                        math.sqrt(max((legs[1] * 0.48) ** 2 - (knee_r - ph_h) ** 2, 0.0)) + (L(0.045) if i_ >= 2 else 0)
                home_ = C.mix(home_, tgt, fwd)
            xs.append(home_)
        return sh_, hp, xs

    sh, hip, homes = stance_of(po)
    hop = gait == 'hop' and dist is not None
    if gait == 'hop' and 'hop' not in p:
        raise ValueError(f"the hop is for kinds that bound ({', '.join(k_ for k_ in KINDS if 'hop' in KINDS[k_])}), not a {kind}")
    offs, beta, lift = GAITS[gait] if gait != 'hop' else (HOP['feet'], 0.0, 0.0)
    Ls = stride_of(kind, U, gait)
    cyc = (dist / Ls) if dist is not None else 0.0
    live = (1 - C.inout(C.clamp(settle))) if dist is not None else 0.0      # how much of the gait is left while it halts
    if hop:                                                     # a bound: the body flies one arc a hop, the spine gathers and stretches
        hb = _hop_body(cyc % 1.0)
        hip = (hip[0] + L(hb[0]) * live, hip[1] + L(hb[1]) * live); sh = (sh[0] + L(hb[2]) * live, sh[1] + L(hb[3]) * live)
        for i in range(4):                                      # a foot on the ground stays in reach: the hips or the shoulders come down to it
            hind_ = i % 2 == 0
            fx_, _, st_, _ = _hop_foot((cyc + offs[i]) % 1.0, hind_, (-body / 2 if hind_ else body / 2) + (L(0.01) if i < 2 else -L(0.01)), Ls)
            if st_:
                top_ = hip if hind_ else sh
                r_ = (rump if hind_ else chest) * 0.2
                reach = legs[i % 2] * _STRETCH * 0.994
                lo_ = -ph_h - r_ - math.sqrt(max(reach ** 2 - (fx_ - top_[0]) ** 2, 0.0))
                if top_[1] < lo_:
                    hip, sh = ((hip[0], lo_), sh) if hind_ else (hip, (sh[0], lo_))
    # the spine works in a gallop: it arches as the hind feet come under (the hips come forward), and stretches as the
    # forefeet reach. The back changes shape; the shoulders stay at their height (no bounce).
    flex = math.cos(TAU * (cyc - 0.9)) * live if gait == 'gallop' else 0.0
    if hop:
        flex = math.cos(TAU * (cyc - 0.95)) * live
    elif flex:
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
            if hop:                                             # a foot in the air rides up with the body: the whole animal leaves the ground
                fx, fy, stance, s0_ = _hop_foot(ph, i % 2 == 0, home, Ls)
                fy += min(0.0, L(hb[1 if i % 2 == 0 else 3])) * live * math.sin(math.pi * s0_) ** 0.6
            elif ph < beta:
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
        # the hock points back, the fore knee forward; a leg that folds (to sit, to lie) changes side early, while it is still straight
        bend = (1 - 2 * C.smooth(C.clamp(po['h_fold'] * 2.5))) if hind else (-1.0 + 2 * C.smooth(C.clamp(po['f_foot'] * 2.5)))
        joint, end = _two_bone(top, ankle, leg * (0.5 if hind else 0.52), leg * (0.5 if hind else 0.48), bend)
        if hind and po['sh'] > 0:                               # lying: the folded thigh lies beside the belly, under the back line
            joint = (joint[0], C.mix(joint[1], max(joint[1], hip[1] - rump * 0.45), po['sh']))
        feet.append(dict(name=name, top=top, joint=joint, ankle=end, ground=(end[0], end[1] + ph_h), stance=stance,
                         hind=hind, far=i >= 2))
    step = math.sin(TAU * 2 * cyc) if dist is not None else 0.0
    na = p.get('neck_at', (0.25, -0.3))                          # where the neck leaves the chest (a turtle's from under its shell)
    nb = (sh[0] + chest * na[0], sh[1] + chest * na[1])
    nl = L(p['neck']) * (1 + 0.4 * po['neck_down'])
    if p.get('shell'):                                          # a turtle pulls its head into the shell
        nl *= 1 - 0.72 * C.smooth(C.clamp(po['shy']))
        nb = (nb[0] - chest * 0.5 * C.smooth(C.clamp(po['shy'])), nb[1])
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
    nk = p.get('nod', 1.0)                                      # a long neck on a grazer nods more than a cat's
    nod = {'walk': 0.085 * nk * math.sin(TAU * 2 * cyc + 0.6), 'trot': 0.02 * nk * step}.get(gait, 0.07 * flex) * live
    stop = 0.12 * math.sin(math.pi * settle) * (1 - settle) if dist is not None else 0.0   # the feet stop, the head goes on a little
    a_neck += nod - stop + 0.012 * math.sin(t * 1.1 + seed)
    a_head += 0.6 * nod - 0.5 * stop
    ear_swing, mane, jiggle = 0.0, (0.0, 0.0, 0.0), 0.0
    ga, gf = {'walk': 1.0, 'trot': 1.7, 'gallop': 2.4, 'hop': 1.8}.get(gait, 1.0), (1 if gait in ('gallop', 'hop') else 2)
    run = live if gait == 'gallop' else 0.0
    if dist is not None:
        # follow-through: what hangs from the body follows it late. Ears lag the nod and are blown back in a gallop,
        # a mane lifts lock after lock, the belly comes down after the feet; all of it swings on when the body stops
        flop = p['ear'][0] == 'flop'
        ear_swing = (0.13 if flop else 0.045) * ga * math.sin(TAU * gf * cyc - 0.9) * live + (-0.42 if flop else 0.26) * run \
            - 0.5 * math.sin(max(0.0, settle * TAU * 1.3 - 0.4)) * (1 - settle) ** 2
        mane = tuple(C.clamp((0.22 + 0.2 * ga) * (0.55 + 0.45 * math.sin(TAU * gf * cyc - 1.1 - j * 0.75)) * live
                             + 0.7 * math.sin(max(0.0, settle * TAU * 1.4 - 0.3 - j * 0.4)) * (1 - settle) ** 2, 0.0, 1.0) for j in range(3))
        jiggle = ga * math.sin(TAU * gf * cyc - 1.3) * live
        if hop:                                                 # long ears trail the body's arc: back as it rises, forward as it lands
            ear_swing = 0.32 * math.sin(TAU * cyc - 2.0) * live - 0.5 * math.sin(max(0.0, settle * TAU * 1.3 - 0.4)) * (1 - settle) ** 2
    gaze, turn = (0.0, 0.0), 0.0
    if look is not None:                                        # look at a point: the neck goes part of the way, the head most of the rest
        a_n0, a_h0, dn = a_neck, a_head, 0.0
        for _ in range(4):
            hx_, hy_ = nb[0] + nl * math.cos(a_n0 + dn), nb[1] - nl * math.sin(a_n0 + dn)
            want = math.atan2(-(look[1] - hy_), abs(look[0] - hx_) + 1e-6)          # how far above the head's level the point is
            dn = C.clamp(_NECK_SHARE * (want + a_h0), -0.5, 0.42)
        amt = C.smooth(C.clamp(look[2])) if len(look) > 2 else 1.0   # (x, y, amount): a look that comes and goes eases
        a_neck = a_n0 + dn * amt
        dh = C.clamp(-want - a_h0, -0.95, 0.95)                 # the head turns until the nose points at it, or as far as it goes
        a_head = a_h0 + dh * amt
        gaze = (0.5 * amt, C.clamp(((-want - a_h0) - dh) / 0.45, -1.0, 1.0) * amt)   # what is left is for the eye
        turn = 1.15 * C.smooth(C.clamp((hx_ - look[0]) / (0.5 * U))) * amt           # a point behind it: the head comes round toward us
    if lean is not None and lean[2] > 0:                        # it leans into a hand: the neck and head go toward the point
        hx_, hy_ = nb[0] + nl * math.cos(a_neck), nb[1] - nl * math.sin(a_neck)
        d_ = math.hypot(lean[0] - hx_, lean[1] - hy_) or 1e-6
        side = ((lean[0] - hx_) * math.sin(a_neck) + (lean[1] - hy_) * math.cos(a_neck)) / d_   # + the point is on the throat side
        a_neck -= 0.2 * C.clamp(side, -1.0, 1.0) * C.smooth(C.clamp(lean[2]))
        a_head -= 0.16 * C.smooth(C.clamp(lean[2]))             # the chin lifts into it
    hd = (nb[0] + nl * math.cos(a_neck), nb[1] - nl * math.sin(a_neck))
    ear = ex[4] if ears is None else {'up': -1.0, 'rest': 0.0, 'back': 1.0, 'droop': 2.0}.get(ears, ears)
    ear = ear + po['ear'] if ear < 1.5 else ear
    tl = p['tail']
    wag = ex[5]
    ta_ = p.get('tail_at', (0.8, 0.35))                          # where the tail leaves the rump (a turtle's from under the shell)
    chain = [(hip[0] - rump * ta_[0], hip[1] - rump * ta_[1])]
    n = p.get('tail_n', 6)                                      # more links for a tail that curls
    a0 = tl[1] + po['tail'] + ex[6] * (0.5 if tl[1] > 0 else 0.15)
    if dist is not None and gait != 'walk':                     # at speed a tail streams out behind
        a0 = C.mix(a0, 0.12, (0.5 if gait == 'gallop' else 0.2) * live)
    tlen = p.get('tail_len', tl[0])                             # a curl is longer than it reaches
    ta = (0.14 + 0.04 * ga) * min(1.0, 0.45 + tlen) * ga ** 0.5
    for j in range(n):
        sway = (0.10 + 0.32 * wag) * math.sin(t * (2.2 + 9 * wag) + seed - j * 0.55) * (j + 1) / n   # follow-through
        if dist is not None:                                    # the gait runs down the tail, every link later than the one before
            sway += ta * math.sin(TAU * gf * cyc - 0.6 - j * 2.6 / n) * (j + 1) / n * live
            # the body stops, the tail goes on: every link starts a little after the one before, and it dies out
            sway += 0.55 * math.sin(max(0.0, settle * TAU * 1.5 - j * 0.3)) * (1 - settle) ** 2 * (j + 1) / n
        a = a0 + tl[2] * j * 6 / n + sway + po['hook'] * 2.2 * (j / n) ** 2
        if p.get('tail_bend'):                                  # a plume that curls up over the back in an S: its own bend at every link
            tb = p['tail_bend']; f_ = j / max(n - 1, 1) * (len(tb) - 1); k_ = min(int(f_), len(tb) - 2)
            a += C.mix(tb[k_], tb[k_ + 1], f_ - k_) * (1 - 0.5 * live if gait == 'hop' else 1.0)   # at a bound it streams out behind
        q = chain[-1]
        chain.append((q[0] - L(tlen) / n * math.cos(a), min(q[1] - L(tlen) / n * math.sin(a), -L(tl[3]))))   # it lies on the ground, never in it
    trunk = None
    if p.get('trunk'):                                          # a trunk hangs from the face and swings after the head, link after link
        tk = p['trunk']
        hr_, ca_, sa_ = L(p['head']), math.cos(a_head), math.sin(a_head)
        ru, rv = hr_ * 0.5 + L(p['muzzle']), hr_ * 0.22
        trunk = [(hd[0] + ru * ca_ - rv * sa_, hd[1] + ru * sa_ + rv * ca_)]
        nt = 10
        up = 0.9 * C.clamp(ex[3] / 0.45) + 0.6 * po['neck_down']    # a glad or startled elephant lifts it; grazing, it curls along the ground
        for j in range(nt):
            f_ = j / (nt - 1)
            a = C.mix(a_head + 0.12, math.pi / 2 + 0.12, C.smooth(C.clamp(f_ / 0.55))) - tk[3] * f_ ** 3 - up * f_ ** 1.5 * 2.2
            a += 0.07 * math.sin(t * 1.3 + seed - j * 0.45) * f_         # it idles, the tip most
            if dist is not None:                                # the walk runs down it, every link later than the one before
                a += 0.22 * ga ** 0.5 * math.sin(TAU * gf * cyc + 0.6 - j * 0.19) * f_ * live
                a += 0.6 * math.sin(max(0.0, settle * TAU * 1.4 - j * 0.35)) * (1 - settle) ** 2 * f_
            q = trunk[-1]
            trunk.append((q[0] + L(tk[0]) / nt * math.cos(a), min(q[1] + L(tk[0]) / nt * math.sin(a), -L(tk[2]))))
    return dict(kind=kind, p=p, sh=sh, hip=hip, flex=flex, ear_swing=ear_swing, mane=mane, jiggle=jiggle, gaze=gaze, turn=turn, neck_len=nl, breath=(breath - 1) / 0.022, chest=chest * breath, rump=rump, feet=feet, neck_base=nb, head=hd, trunk=trunk,
                a_head=a_head, a_neck=a_neck, ear=ear, tail=chain, stride=Ls, expr=expr, fold=po['h_fold'], lying=po['sh'], shy=po['shy'], arch=po['arch'], back=((sh[0] + hip[0]) / 2,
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
    pf['dip'] -= 0.3 * g.get('flex', 0.0) + 0.5 * g.get('arch', 0.0)   # arched when it gathers (or rubs a leg), hollow when it stretches
    pf['tuck'] += 0.08 * g.get('flex', 0.0)
    pf['sag'] += 0.035 * g.get('breath', 0.0) + 0.028 * g.get('jiggle', 0.0)   # it breathes with the belly (and the belly follows the gait late); the back stays where it is
    up = max(0.0, -ey - 0.05) * min(1.0, 2.0 * g.get('fold', 0.0))   # how steep a sitting back stands (0 on all fours and lying, about 0.6 sitting)
    if up:                                                      # a sitting back is round, not a plank, and the belly hangs
        pf['dip'] -= 0.34 * up; pf['sag'] += 0.22 * up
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


def _spots(g):
    """the patches of a patterned coat as (x, y, r, index) in rig units: rows along the trunk, a file up the neck"""
    sh, hip, rc, rr = g['sh'], g['hip'], g['chest'], g['rump']
    nb, hd = g['neck_base'], g['head']
    r0, r1 = g['p']['neck_r'][0] * U, g['p']['neck_r'][1] * U
    out, i = [], 0
    for row, v in enumerate((-0.62, 0.0, 0.62)):
        m = 5 if row != 1 else 4
        for c in range(m):
            u = (c + (0.5 if row != 1 else 1.0)) / m * 1.12 - 0.08
            out.append((hip[0] + (sh[0] - hip[0]) * u, hip[1] + (sh[1] - hip[1]) * u + v * C.mix(rr, rc, u), 0.3 * C.mix(rr, rc, u), i)); i += 1
    m = 7
    for c in range(m):
        u = 0.16 + 0.8 * c / (m - 1)
        side = (0.42 if c % 2 else -0.42) * C.mix(r0, r1, u)
        dx, dy = hd[0] - nb[0], hd[1] - nb[1]; d = math.hypot(dx, dy) or 1e-6
        out.append((nb[0] + dx * u - dy / d * side, nb[1] + dy * u + dx / d * side, 0.62 * C.mix(r0, r1, u), i)); i += 1
    return out


def _line(ctx, fn, w, col=None):
    ctx.new_path(); fn()
    if C.hand_on():
        C.wobble_path(ctx)
    C.stroke(ctx, look.S().ink if col is None else col, w)


def _horn_col(s, head_col):
    """the colour of a horn: pale bone, darker when the head behind it is as pale (a white cow's horns were lost)"""
    c = C.mixc(s.paper, s.col('muted'), 0.25)
    if abs(sum(c[:3]) - sum(head_col[:3])) / 3 < 0.08:
        c = C.mixc(c, C.mixc(s.ink, s.col('muted'), 0.5), 0.55)
    return c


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


def _traced():
    """True while look.character traces the drawing into a look (styled.capture draws it plain): small marks are
    drawn a little bolder and apart there, so the tracing keeps an eye an eye and whiskers whiskers"""
    return look._PLAIN > 0


def _eye(ctx, exy, er, kind, brow, lw, fink, look_at=(0.0, 0.0), t=0.0, seed=0, heart='primary'):
    """one eye from the side, by kind (dot, wide, arc, closed, line, heart), with its brow; it blinks by itself"""
    s = look.S()
    gx, gy = look_at[0] * er * 0.45, look_at[1] * er * 0.45
    if kind in ('dot', 'wide') and faces.blink(t, seed) < 0.35:
        kind = 'line'
    if kind == 'dot':
        if _traced():                                           # a look traces it: a bigger eye with a bigger glint, which survives
            dev = math.hypot(*ctx.user_to_device_distance(0.0, er))   # (at least 6.4 px across at 1080p: smaller prints as a blot)
            er_ = er * C.clamp(6.4 * max(C.RS, 0.05) / max(dev, 1e-6), 1.25, 2.2)
            C.circle(ctx, exy[0] + gx, exy[1] + gy, er_, fink)
            C.circle(ctx, exy[0] + gx + er_ * 0.28, exy[1] + gy - er_ * 0.3, er_ * 0.45, s.paper if fink == s.ink else s.ink)
        else:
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
           markings=(), collar=None, yaw=0.0, pitch=0.0, turn=0.0, look_to=None, lean_to=None):
    """a four-legged animal from the side. x, y: the ground under its middle; size: height at the withers in px.
    kind: a name of KINDS. pose: a name of POSES or a `blend(...)`. dist: px of ground covered so far (pass it and
    move x by the same amount: the feet stay planted); gait 'walk', 'trot' or 'gallop'. settle: 0..1 over about half a second
    after it stops (keep passing the last dist): every foot steps to where it stands, so the halt does not pop. expr: a name of EXPRESSIONS.
    talk 0..1 opens the mouth (bark, meow, neigh); chew 0..1 grinds the jaw; ears 'up' | 'rest' | 'back' | 'droop'
    overrides the expression's ears. coat: a brand colour name; tint: -0.2..0.2 darker / lighter (a herd).
    markings: any of 'patches', 'stripes', 'socks', 'none' (so two of a kind differ); collar: a brand colour name.
    expr may also be `acting(...)`, which eases from one expression to the next. Returns the rig, for `anchor`.
    yaw: degrees it is turned toward the camera (0 the side view, 45 three-quarter, 90 it faces us, -45 and -90 it goes
    away, 180 the side view facing left: any angle, and nothing pops on the way); pitch: degrees the camera looks down,
    so the far feet stand higher (move it by `travel(dist, yaw, pitch)` and the feet stay planted). turn: degrees the
    head alone turns toward us. look_to: a point (x, y) or (x, y, amount 0..1) it looks at, the neck doing part of the turn; lean_to:
    (x, y, amount 0..1) a point the head presses toward (a hand that pets it)."""
    if size < 1:
        return None
    k = size / U
    flip0 = flip
    flip, yaw = heading(yaw, flip)
    fl_ = -1.0 if flip else 1.0
    to_rig = lambda q: ((q[0] - x) / k * fl_, (q[1] - y) / k)
    g = rig(kind, pose, None if dist is None else dist / k, gait, t, seed, expr, ears, settle,
            look=None if look_to is None else to_rig(look_to) + tuple(look_to[2:3]),
            lean=None if lean_to is None else to_rig(lean_to) + (lean_to[2],))
    if look_to is not None:
        look_at = (look_at[0] + g['gaze'][0], look_at[1] + g['gaze'][1])
    g['mirror'] = flip != flip0                                 # past 90 degrees it is drawn as its mirror: what sways sideways keeps its side
    if yaw or pitch or turn or g['turn'] or KINDS[kind].get('view'):
        return _animal_view(ctx, x, y, size, kind, g, yaw, pitch, math.radians(turn) + g['turn'], t, expr, look_at, talk, chew,
                            flip, coat, seed, shadow, tag, tint, markings, collar)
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
            ctx.new_sub_path(); ctx.arc(ch[-1][0], min(ch[-1][1] + L(0.03), -L(0.045)), L(0.045), 0, TAU)
    look.block(ctx, tail_path, tcol if tl[4] < tl[3] else coat, shadow=False)
    if tl[4] > tl[3]:                                            # a brush: its tip is light
        look.block(ctx, lambda: _chain(ctx, [C_mid(ch[-3], ch[-2], 0.6), ch[-2], ch[-1]], [L(tl[4]) * 1.0, L(tl[4]) * 0.86, L(tl[3]) * 0.62]), light, shadow=False)
    if p.get('mane'):
        nb, hd = g['neck_base'], g['head']
        ux, uy = hd[0] - nb[0], hd[1] - nb[1]; d = math.hypot(ux, uy); nx, ny = uy / d, -ux / d
        for j, lift in enumerate(g.get('mane', ())):                # in motion its locks lift off the crest, one after the other
            if lift > 0.02:
                b_ = (C.mix(hd[0], nb[0], 0.12 + 0.3 * j) + nx * L(0.1), C.mix(hd[1], nb[1], 0.12 + 0.3 * j) + ny * L(0.1))
                be_ = 0.3 + 0.75 * lift                               # back along the crest, and off it as it lifts
                vx_, vy_ = -ux / d * math.cos(be_) + nx * math.sin(be_), -uy / d * math.cos(be_) + ny * math.sin(be_)
                look.block(ctx, lambda: _leaf(ctx, b_, math.atan2(-vx_, -vy_), L(0.3) * min(1.0, lift * 1.5), L(0.1) * min(1.0, lift * 4), False), dark, shadow=False)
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
    if p.get('spots') and 'none' not in markings:                 # a giraffe's net: many patches that ride on the trunk and up the neck
        for (cx_, cy_, r_, i_) in _spots(g):
            ctx.new_path(); _spline(ctx, [(cx_ + r_ * (0.82 + 0.3 * C.noise1(i_ * 3.1 + j_ * 1.7, 5)) * math.cos(j_ * TAU / 6 + i_),
                                           cy_ + r_ * (0.82 + 0.3 * C.noise1(i_ * 3.1 + j_ * 1.7, 5)) * math.sin(j_ * TAU / 6 + i_)) for j_ in range(6)])
            C.fill(ctx, C.mixc(s.ink, coat, 0.52))
    ctx.restore()
    hk = C.smooth(C.clamp((g['fold'] - 0.35) / 0.6))
    if hk > 0.01 and not p.get('wool'):                           # sitting or lying: the haunch and the hind paw show in front
        nh = g['feet'][0]
        rr = g['rump'] * C.mix(1.08, 0.93, g.get('lying', 0.0)) * hk
        look.block(ctx, lambda: C.oval(ctx, hip[0] + g['rump'] * 0.3, min(hip[1] + g['rump'] * 0.02, -rr), rr * 1.12, rr), coat, shadow=False)
        pr = phh * 0.7 * hk
        px_ = max(nh['ankle'][0], hip[0] + g['rump'] * 0.75)
        if p.get('hoof'):                                         # the cannon lies along the ground and ends in the hoof
            x1_ = px_ + pl * 1.0 * hk
            look.block(ctx, lambda: _cap(ctx, (px_ - pl * 0.5, -w1 * 1.05), (x1_, -w1 * 1.05), w1 * 1.05, w1 * 1.05), legc, shadow=False)
            look.block(ctx, lambda: C.poly(ctx, [(x1_ - w1 * 0.2, -w1 * 2.1), (x1_ + phh * 0.75, -w1 * 1.75), (x1_ + phh * 0.95, 0.0), (x1_ - w1 * 0.2, 0.0)]),
                       C.mixc(s.ink, legc, 0.3), shadow=False, outline=False)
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
        hornc = _horn_col(s, skin)
        look.block(ctx, lambda: _chain(ctx, [(-hr * 0.15, -hr * 0.8), (-hr * 0.35, -hr * 0.8 - hn * 0.7), (-hr * 0.35 - hn * 0.45, -hr * 0.8 - hn)],
                                       [hn * 0.2, hn * 0.13, hn * 0.05]),
                   hornc, shadow=False)
        if p.get('antlers'):
            look.block(ctx, lambda: (_cap(ctx, (-hr * 0.3, -hr * 0.8 - hn * 0.55), (-hr * 0.3 + hn * 0.35, -hr * 0.8 - hn * 1.0), hn * 0.1, hn * 0.05),
                                     _cap(ctx, (-hr * 0.35 - hn * 0.3, -hr * 0.8 - hn * 0.9), (-hr * 0.35 - hn * 0.25, -hr * 0.8 - hn * 1.35), hn * 0.08, hn * 0.04)),
                       hornc, shadow=False)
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
    if p.get('whiskers'):                                         # from the pad beside the nose: three sweep back over the cheek,
        pad = (hr * 0.5 + ml * 0.7, my + mr * 0.12)               # two of the far side show past the nose (they hung under the chin as a scribble)
        wl, ww = hr * 0.95, max(lw * 0.4, 1.0 / k)
        if _traced():                                             # traced into a look: two, bolder, and clear of the nose and the mouth
            for a in (-0.3, 0.12):
                _line(ctx, lambda: (ctx.move_to(pad[0] - wl * 0.3 * math.cos(a), pad[1] + wl * 0.3 * math.sin(a)),
                                    ctx.curve_to(pad[0] - wl * 0.55 * math.cos(a), pad[1] + wl * 0.55 * math.sin(a) - wl * 0.03,
                                                 pad[0] - wl * 0.8 * math.cos(a), pad[1] + wl * 0.8 * math.sin(a),
                                                 pad[0] - wl * 1.05 * math.cos(a), pad[1] + wl * 1.05 * math.sin(a) + wl * 0.06)), ww * 1.6, fink)
        for a in (() if _traced() else (-0.38, -0.08, 0.24)):
            _line(ctx, lambda: (ctx.move_to(*pad), ctx.curve_to(pad[0] - wl * 0.4, pad[1] + wl * 0.4 * math.sin(a) - wl * 0.05,
                                                                pad[0] - wl * 0.75 * math.cos(a), pad[1] + wl * 0.75 * math.sin(a),
                                                                pad[0] - wl * math.cos(a), pad[1] + wl * math.sin(a) + wl * 0.06)), ww, fink)
        for a in (() if _traced() else (0.2, 0.55)):
            _line(ctx, lambda: (ctx.move_to(pad[0] + mr * 0.3, pad[1] + mr * 0.25),
                                ctx.line_to(pad[0] + mr * 0.3 + wl * 0.5 * math.cos(a), pad[1] + mr * 0.25 + wl * 0.5 * math.sin(a))), ww, fink)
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
    crown_pt, nose_pt = ctx.user_to_device(*_crown(p)), ctx.user_to_device(tip[0] + mr, my)
    ctx.restore()
    dev = lambda q: ctx.user_to_device(*q)
    g['screen'] = dict(mouth=mouth_pt, eye=eye_pt, back=dev(g['back']), collar=dev(C_mid(g['neck_base'], g['head'], 0.35)),
                       head=dev(g['head']), tail=dev(g['tail'][-1]), crown=crown_pt, nose=nose_pt, perch=dev(_perch(g)),
                       withers=dev((g['sh'][0], g['sh'][1] - g['chest'])), rump=dev((g['hip'][0], g['hip'][1] - g['rump'])))
    ctx.restore()
    inv = ctx.get_matrix(); inv.invert()
    g['screen'] = {name: inv.transform_point(*q) for name, q in g['screen'].items()}
    g['flip'], g['size'], g['view'] = bool(flip), size, (0.0, 0.0)
    return g


# ---------------------------------------------------------------- the animal from any angle
def heading(yaw, flip=False):
    """any heading in degrees (0 faces right, 90 faces us, 180 faces left, 270 or -90 goes away) as the mirror and the
    turn of at most 90 degrees the drawing uses: (flip, yaw)"""
    yaw = (yaw + 180.0) % 360.0 - 180.0
    if abs(yaw) > 90.0:
        flip, yaw = not flip, (180.0 - yaw if yaw > 0 else -180.0 - yaw)
    return bool(flip), yaw


def travel(dist, yaw=0.0, pitch=0.0):
    """how far (dx, dy) an animal that has covered `dist` px moves on the screen when it walks at `yaw` degrees under a
    camera that looks down by `pitch` degrees: add it to x, y and the planted feet stay where they are"""
    a = math.radians(yaw)
    return dist * math.cos(a), dist * math.sin(a) * math.sin(math.radians(pitch))


def _lateral(g):
    """half the width of the chest and of the rump (rig units), and how far from the middle the fore and the hind legs stand"""
    wide = g['p'].get('wide', _WIDE)
    a_c, a_r = g['chest'] * wide, g['rump'] * wide
    return a_c, a_r, a_c * 0.6, a_r * 0.62


def view_pt(q, z, yaw, pitch=0.0):
    """a point of the rig (x, y in rig units; z toward the camera's side of the animal) as the view at `yaw` and `pitch`
    degrees draws it: (x, y, depth), depth + is nearer the camera. The drawing and the checks share it."""
    a = math.radians(yaw); c, sn = math.cos(a), math.sin(a)
    d = q[0] * sn + z * c
    return (q[0] * c - z * sn, q[1] + d * math.sin(math.radians(pitch)), d)


def leg_side(g, f):
    """how far to the camera's side of the animal's middle a leg stands (rig units; the far legs are negative)"""
    _, _, zf, zh = _lateral(g)
    return (-1 if f['far'] else 1) * (zh if f['hind'] else zf)


def leg_order(g, yaw):
    """the four legs in the order they are drawn at this yaw, the farthest from the camera first (indices of g['feet']):
    in the side view the far pair, then the near pair; facing us the hind pair, then the fore pair"""
    _, _, zf, zh = _lateral(g)
    zm = (zf + zh) / 2
    dep = [view_pt(f['top'], (-1 if f['far'] else 1) * zm, yaw)[2] for f in g['feet']]
    return sorted(range(4), key=lambda i: (round(dep[i], 6), (2, 3, 0, 1).index(i)))


def _spline_pts(pts, m=6):
    """the closed curve `_spline` draws through the points, as m points a span (for a shape that goes into `_outline`)"""
    n = len(pts)
    def tan(i):
        a, b = pts[(i - 1) % n], pts[(i + 1) % n]
        d = math.hypot(b[0] - a[0], b[1] - a[1]) or 1e-6
        return ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    out = []
    for i in range(n):
        p1, p2 = pts[i], pts[(i + 1) % n]
        h = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / 3
        t1, t2 = tan(i), tan(i + 1)
        c1, c2 = (p1[0] + t1[0] * h, p1[1] + t1[1] * h), (p2[0] - t2[0] * h, p2[1] - t2[1] * h)
        for j in range(m):
            u = j / m; v = 1 - u
            out.append((v ** 3 * p1[0] + 3 * v * v * u * c1[0] + 3 * v * u * u * c2[0] + u ** 3 * p2[0],
                        v ** 3 * p1[1] + 3 * v * v * u * c1[1] + 3 * v * u * u * c2[1] + u ** 3 * p2[1]))
    return out


def _outline(polys=(), ells=(), caps=(), h=5.0, k=6.0):
    """ONE outline round shapes that overlap (a body turned toward the camera is its profile, its chest and its rump):
    polygons [(x, y), ...], ellipses (cx, cy, rx, ry) and tapered capsules (ax, ay, bx, by, ra, rb). Returns the points
    of the closed line round their union, found on a grid of `h` units; a join is rounded over about `k`."""
    import numpy as np
    xs = [q[0] for pl_ in polys for q in pl_] + [e[0] + sg * e[2] for e in ells for sg in (-1, 1)] + \
         [cp[i] + sg * max(cp[4], cp[5]) for cp in caps for i in (0, 2) for sg in (-1, 1)]
    ys = [q[1] for pl_ in polys for q in pl_] + [e[1] + sg * e[3] for e in ells for sg in (-1, 1)] + \
         [cp[i] + sg * max(cp[4], cp[5]) for cp in caps for i in (1, 3) for sg in (-1, 1)]
    gx = np.arange(math.floor(min(xs) / h) * h - 2 * h, max(xs) + 2.5 * h, h)
    gy = np.arange(math.floor(min(ys) / h) * h - 2 * h, max(ys) + 2.5 * h, h)
    X, Y = np.meshgrid(gx, gy)
    F = None
    def add(f):
        nonlocal F
        if F is None:
            F = f
        else:
            w = np.maximum(k - np.abs(F - f), 0.0) / k
            F = np.minimum(F, f) - w * w * k * 0.25
    for pl_ in polys:
        A = np.asarray(pl_, dtype=float); B = np.roll(A, -1, axis=0)
        ex, ey = B[:, 0] - A[:, 0], B[:, 1] - A[:, 1]
        wx, wy = X[..., None] - A[:, 0], Y[..., None] - A[:, 1]
        tt = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey + 1e-12), 0.0, 1.0)
        d = np.sqrt(((wx - ex * tt) ** 2 + (wy - ey * tt) ** 2).min(axis=-1))
        py = Y[..., None]
        cross = ((A[:, 1] <= py) != (B[:, 1] <= py)) & (X[..., None] < A[:, 0] + (py - A[:, 1]) * ex / np.where(ey == 0, 1.0, ey))
        add(np.where(cross.sum(axis=-1) % 2 == 1, -d, d))
    for (cx, cy, rx, ry) in ells:
        if rx < 1e-3 or ry < 1e-3:
            continue
        add((np.sqrt(((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2) - 1.0) * min(rx, ry))
    for (ax, ay, bx, by, ra, rb) in caps:
        ex, ey = bx - ax, by - ay
        tt = np.clip(((X - ax) * ex + (Y - ay) * ey) / (ex * ex + ey * ey + 1e-12), 0.0, 1.0)
        add(np.hypot(X - ax - ex * tt, Y - ay - ey * tt) - (ra + (rb - ra) * tt))
    S = F < 0.0
    pts, link = {}, {}
    for i, j in zip(*np.nonzero(S[:, :-1] != S[:, 1:])):
        a, b = F[i, j], F[i, j + 1]; pts[(0, int(i), int(j))] = (gx[j] + h * a / (a - b), gy[i])
    for i, j in zip(*np.nonzero(S[:-1, :] != S[1:, :])):
        a, b = F[i, j], F[i + 1, j]; pts[(1, int(i), int(j))] = (gx[j], gy[i] + h * a / (a - b))
    cells = set()
    for (kd, i, j) in pts:
        cells.add((i, j)); cells.add((i - 1, j) if kd == 0 else (i, j - 1))
    ny, nx = F.shape
    for (i, j) in cells:
        if i < 0 or j < 0 or i >= ny - 1 or j >= nx - 1:
            continue
        e = [key for key in ((0, i, j), (1, i, j + 1), (0, i + 1, j), (1, i, j)) if key in pts]      # top, right, bottom, left
        if len(e) == 2:
            pairs = [(e[0], e[1])]
        elif len(e) == 4:                                         # a saddle: the middle says which corners belong together
            mid_in = (F[i, j] + F[i, j + 1] + F[i + 1, j] + F[i + 1, j + 1]) < 0
            pairs = [(e[0], e[1]), (e[2], e[3])] if bool(S[i, j]) == bool(mid_in) else [(e[0], e[3]), (e[1], e[2])]
        else:
            continue
        for a_, b_ in pairs:
            link.setdefault(a_, []).append(b_); link.setdefault(b_, []).append(a_)
    best, seen = [], set()
    for start in link:
        if start in seen:
            continue
        loop, prev, cur = [], None, start
        while cur is not None and cur not in seen:
            seen.add(cur); loop.append(pts[cur])
            nxt = [q for q in link[cur] if q != prev]
            prev, cur = cur, (nxt[0] if nxt else None)
        area = sum(loop[i_][0] * loop[(i_ + 1) % len(loop)][1] - loop[(i_ + 1) % len(loop)][0] * loop[i_][1] for i_ in range(len(loop)))
        if abs(area) > abs(sum(best[i_][0] * best[(i_ + 1) % len(best)][1] - best[(i_ + 1) % len(best)][0] * best[i_][1] for i_ in range(len(best)))) if best else True:
            best = loop if area > 0 else loop[::-1]
    return best


def _hull(pts):
    """the convex hull of points, counter-clockwise as `ctx.arc` goes on the screen (a dome's outline from any angle)"""
    q = sorted(set((round(a, 4), round(b, 4)) for a, b in pts))
    if len(q) < 3:
        return q
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for pt in q:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], pt) <= 0:
            lo.pop()
        lo.append(pt)
    for pt in reversed(q):
        while len(up) >= 2 and cr(up[-2], up[-1], pt) <= 0:
            up.pop()
        up.append(pt)
    return lo[:-1] + up[:-1]


def _poly_path(ctx, pts):
    """adds a closed polygon to the path"""
    ctx.new_sub_path(); ctx.move_to(*pts[0])
    for q in pts[1:]:
        ctx.line_to(*q)
    ctx.close_path()


def _leaf2(ctx, base, tip, w, sharp):
    """a leaf (an ear, a lock, a tuft) from its base to its tip, both already on the screen"""
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    ln = math.hypot(dx, dy)
    if ln > 1e-3:
        _leaf(ctx, base, math.atan2(-dx, -dy), ln, w, sharp)


def _animal_view(ctx, x, y, size, kind, g, yaw, pitch, turn, t, expr, look_at, talk, chew, flip, coat, seed, shadow, tag,
                 tint, markings, collar):
    """the animal turned `yaw` degrees toward the camera, the camera `pitch` degrees above the ground, the head turned
    a further `turn` radians: the rig of the side view, every part placed in depth and drawn from far to near"""
    p = g['p']; s = look.S(); k = size / U
    coat = s.col(coat or p['coat'])
    if (coat[0] + coat[1] + coat[2]) / 3 > 0.93:
        coat = C.mixc(coat, s.col('muted'), 0.1)
    coat = C.shade(coat, tint) if tint else coat
    far = C.shade(coat, -0.24)
    skin = C.mixc(s.col(p['skin']), coat, 0.12) if p.get('skin') else coat
    legc = skin if p.get('wool') or p.get('shell') else coat
    stock, dark, light = C.mixc(s.ink, coat, 0.35), C.mixc(s.ink, coat, 0.25), C.mixc(coat, s.paper, 0.55)
    L = lambda v: v * U
    eye, brow, curve, jaw, _, wag, _, shut = _expr(expr)
    if shut:
        eye, brow = 'line', None
    th = math.radians(yaw); c, sn = math.cos(th), math.sin(th)
    c = 0.0 if abs(c) < 1e-9 else c
    sp = math.sin(math.radians(pitch))
    side = sn == 0.0 and sp == 0.0                                # the plain side view (only the head is turned)
    a_c, a_r, zf, zh_ = _lateral(g)
    P = lambda q, z=0.0: (q[0] * c - z * sn, q[1] + (q[0] * sn + z * c) * sp)
    sh, hip, rc, rr = g['sh'], g['hip'], g['chest'], g['rump']
    nb, hd = g['neck_base'], g['head']
    zhd = g['neck_len'] * math.sin(0.4 * turn)                    # the neck bends: the head comes to the camera's side
    away = C.smooth(C.clamp(-sn / 0.3))                           # 0 until it turns its back on us, 1 from about 17 degrees
    ctx.save(); ctx.translate(x, y); ctx.scale(-k if flip else k, k)
    ext = [P((hip[0] - rr - 20, 0.0))[0], P((hd[0] + L(p['muzzle']) + 40, 0.0))[0], -(a_c + 20) * abs(sn), (a_c + 20) * abs(sn)]
    C.log_box(ctx, min(ext), -U - 40, max(ext) - min(ext), U + 40, tag or kind)
    mid = ((sh[0] + hip[0]) / 2, (sh[1] + hip[1]) / 2)
    if shadow:
        C.soft_shadow(ctx, mid[0] * c, 2 + mid[0] * sn * sp, (L(p['body']) * 0.62 + rc) * abs(c) + a_c * 1.3 * abs(sn),
                      15 + (L(p['body']) * 0.5 * abs(sn) + a_c * abs(c)) * abs(sp), 0.22)
    w0, w1 = L(p['leg_w'][0]), L(p['leg_w'][1])
    pl, phh = L(p['paw'][0]), g['paw_h']

    def leg(f):
        z = leg_side(g, f)
        dep = f['top'][0] * sn + z * c
        tone = C.clamp(0.5 - dep / (2 * (abs(z * c) + L(p['body']) * 0.5 * abs(sn) + 1e-9)))
        sh_ = lambda col_: C.shade(col_, -0.24 * tone) if tone > 1e-6 else col_
        a, j, e = P(f['top'], z), P(f['joint'], z), P(f['ankle'], z)
        pts = [a, C_mid(a, j, 0.55), j, C_mid(j, e, 0.45), e]
        rad = [w0 * 1.9, w0 * 1.45, (w0 + w1) * 0.5, w1 * 0.84, w1] if f['hind'] else [w0 * 1.5, w0 * 1.2, (w0 + w1) * 0.52, w1 * 0.84, w1]
        pr = phh * 0.7
        pl_ = L(p['hind_paw']) if f['hind'] and p.get('hind_paw') else pl   # a rabbit's long hind foot
        toe = (e[0] + pl_ * 0.62 * c, e[1] + phh - pr)
        hoof = [(e[0] - w1 * C.mix(1.2, 1.15, c), e[1] + phh), (e[0] + w1 * C.mix(1.2, 1.25, c) + pl * 0.12 * c, e[1] + phh)]
        def path():
            if not p.get('hoof'):
                _chain(ctx, pts + [toe], rad + [pr])
            else:
                _chain(ctx, pts, rad[:-1] + [w1 * 1.08])
                C.poly(ctx, _pos([(e[0] - w1, e[1] - 2), (e[0] + w1, e[1] - 2), hoof[1], hoof[0]]))
        look.block(ctx, path, sh_(legc), shadow=False)
        if p.get('dark_legs'):
            look.block(ctx, lambda: _chain(ctx, [C_mid(a, j, 0.9), j, pts[3], e, toe], [rad[2] * 1.1, rad[2] * 1.04, rad[3] * 1.04, w1 * 1.04, pr * 1.03]),
                       sh_(stock), shadow=False)
        if 'socks' in markings and not p.get('hoof'):
            pr2 = phh * 0.62
            look.block(ctx, lambda: _chain(ctx, [C_mid(j, e, 0.6), e, (e[0] + pl * 0.62 * c, e[1] + phh - pr2)], [w1 * 1.05, w1, pr2]), sh_(light), shadow=False)
        if p.get('hoof'):
            look.block(ctx, lambda: C.poly(ctx, [(e[0] - w1 * 1.02, e[1] + phh * 0.3), (e[0] + w1 * 1.08, e[1] + phh * 0.3), hoof[1], hoof[0]]),
                       C.mixc(s.ink, sh_(legc), 0.3), shadow=False, outline=False)
        if p.get('nails'):                                        # an elephant's foot: a column with pale toenails round its front
            for k_ in ((-0.55, 0.0, 0.55) if abs(sn) > 0.3 else (0.0, 0.6)):
                nx_ = e[0] + w1 * (0.55 * c + k_ * abs(sn)) if abs(sn) > 0.3 else e[0] + w1 * (0.35 + k_ * 0.5) * c
                look.block(ctx, lambda: C.oval(ctx, nx_, e[1] + phh * 0.55, w1 * 0.24, phh * 0.38), C.mixc(s.paper, sh_(legc), 0.35), shadow=False, outline=False)

    # ---- the tail: it sways sideways too, which shows from in front and from behind
    tl = p['tail']; ch = g['tail']; n = len(ch) - 1
    zt = [(-1.0 if g.get('mirror') else 1.0) * L(p.get('tail_len', tl[0])) * 0.25 * wag * (j / n) ** 1.5 * math.sin(t * (2.2 + 9 * wag) + seed - j * 0.55) for j in range(n + 1)]
    chp = [P(q, zt[j]) for j, q in enumerate(ch)]
    run_ = [0.0]
    for j in range(n):
        run_.append(run_[-1] + math.hypot(ch[j + 1][0] - ch[j][0], ch[j + 1][1] - ch[j][1]))
    tcol = dark if p.get('dark_tail') else (far if not p.get('wool') else coat)
    if p.get('shell'):
        tcol = C.shade(skin, -0.12)
    def tail(root):
        """root 0..1: how wide the part that starts inside the body is drawn (over the body, from behind)"""
        m = [C.mix(root, 1.0, C.clamp(run_[j] / (0.3 * rr))) for j in range(n + 1)]
        def tail_path():
            if p.get('plume'):                                    # a squirrel's plume: thin at the root, full and round to its tip
                _chain(ctx, chp, [m[j] * (L(tl[3]) + (L(tl[4]) - L(tl[3])) * C.smooth(C.clamp(j / n * 2.2))) for j in range(n)] + [L(tl[4]) * 0.8])
            elif tl[4] > tl[3]:
                _chain(ctx, chp, [m[j] * (L(tl[3]) + (L(tl[4]) - L(tl[3])) * math.sin(math.pi * (j / n) ** 0.8) ** 0.7 * 1.25) for j in range(n)] + [L(tl[3]) * 0.6])
            else:
                _chain(ctx, chp, [m[j] * C.mix(L(tl[3]), L(tl[4]), j / n) for j in range(n + 1)])
            if p.get('tuft') and tl[4] < tl[3]:
                gd = (ch[-1][0] * sn + zt[-1] * c) * sp
                ctx.new_sub_path(); ctx.arc(chp[-1][0], min(chp[-1][1] + L(0.03), gd - L(0.045)), L(0.045), 0, TAU)
        look.block(ctx, tail_path, tcol if tl[4] < tl[3] else coat, shadow=False)
        if p.get('plume'):                                        # fur: a paler edge along the plume's outer side
            ctx.save(); ctx.new_path(); tail_path(); ctx.clip()
            ctx.new_path(); _chain(ctx, [(q[0] + L(tl[4]) * 0.35, q[1] - L(tl[4]) * 0.2) for q in chp[2:]], [L(tl[4]) * 0.55] * (n - 1))
            C.fill(ctx, C.mixc(coat, s.paper, 0.35)); ctx.restore()
        if p.get('puff'):                                         # a cotton tail: a round puff, paler than the coat
            look.block(ctx, lambda: (ctx.new_sub_path(), ctx.arc(chp[-1][0], chp[-1][1], L(tl[3]) * 1.35, 0, TAU)), C.mixc(coat, s.paper, 0.7), shadow=False)
        if tl[4] > tl[3] and not p.get('plume'):
            look.block(ctx, lambda: _chain(ctx, [C_mid(chp[-3], chp[-2], 0.6), chp[-2], chp[-1]], [L(tl[4]) * 1.0, L(tl[4]) * 0.86, L(tl[3]) * 0.62]), light, shadow=False)

    items = [(round(g['feet'][i]['top'][0] * sn + (-1 if g['feet'][i]['far'] else 1) * (zf + zh_) / 2 * c, 6), (2, 3, 0, 1).index(i), i) for i in range(4)]
    items.append((round(ch[0][0] * sn, 6), 1.5, 'tail'))
    for _, _, it in sorted(items):                                # far to near, the tail among the legs
        tail(1.0) if it == 'tail' else leg(g['feet'][it])
    if p.get('mane'):
        ux, uy = hd[0] - nb[0], hd[1] - nb[1]; d = math.hypot(ux, uy); nx, ny = uy / d, -ux / d
        for j, lift in enumerate(g.get('mane', ())):
            if lift > 0.02:
                b_ = (C.mix(hd[0], nb[0], 0.12 + 0.3 * j) + nx * L(0.1), C.mix(hd[1], nb[1], 0.12 + 0.3 * j) + ny * L(0.1))
                be_ = 0.3 + 0.75 * lift
                ln_ = L(0.3) * min(1.0, lift * 1.5)
                tip_ = (b_[0] + (-ux / d * math.cos(be_) + nx * math.sin(be_)) * ln_, b_[1] + (-uy / d * math.cos(be_) + ny * math.sin(be_)) * ln_)
                look.block(ctx, lambda: _leaf2(ctx, P(b_, zhd * (0.88 - 0.3 * j) ** 2), P(tip_, zhd * (0.88 - 0.3 * j) ** 2), L(0.1) * min(1.0, lift * 4), False), dark, shadow=False)
        look.block(ctx, lambda: _cap(ctx, P((nb[0] + nx * L(0.13) - ux * 0.12, nb[1] + ny * L(0.13) - uy * 0.12)),
                                     P((hd[0] + nx * L(0.075), hd[1] + ny * L(0.075)), zhd), L(0.09), L(0.07)), dark, shadow=False)

    # ---- the body: the profile, the chest and the rump under one outline
    r0, r1 = L(p['neck_r'][0]), L(p['neck_r'][1])
    if not p.get('wool'):
        ring = body_outline(g)
        zr = [0.0] * 10 + [zhd * 0.44 ** 2, zhd, zhd, zhd, zhd * 0.36 ** 2]
        ringp = [P(q, zr[i]) for i, q in enumerate(ring)]
    else:
        rot = math.atan2(sh[1] - hip[1], sh[0] - hip[0])
        fx_, fy_ = L(p['body']) / 2 + rc * 0.72 + L(0.085), rc * 0.86 + L(0.085)
        ring = []
        for i in range(30):
            a = i * TAU / 30
            kk = 1.0 if i % 2 == 0 else 0.9
            ex_, ey_ = fx_ * math.cos(a) * kk, fy_ * math.sin(a) * kk
            ring.append((mid[0] + ex_ * math.cos(rot) - ey_ * math.sin(rot), min(mid[1] + ex_ * math.sin(rot) + ey_ * math.cos(rot), 0.0)))
        ringp = [P(q) for q in ring]
    if side:
        body_path = lambda: _spline(ctx, ringp)
    else:
        ax = lambda a_, e_: math.hypot(a_ * sn, e_ * c)
        if not p.get('wool'):
            B = math.hypot(sh[0] - hip[0], sh[1] - hip[1])
            ells = [P(sh) + (ax(a_c, rc * 0.9), rc * 0.95), P(hip) + (ax(a_r, rr * 0.9), rr * 0.95),
                    P(mid) + (ax((a_c + a_r) / 2, B * 0.42), (rc + rr) / 2 * 0.88)]
            a_, b_ = P(C_mid(nb, hd, 0.1), zhd * 0.01), P(hd, zhd)
            caps = [a_ + b_ + (r0 * 0.9, r1 * 0.9)]
        else:
            cm = P(mid)
            rx_, ry_ = ax(fy_ * p.get('wide', _WIDE), fx_ * 0.95), fy_ * 0.95
            ells = [cm + (rx_, ry_)] + [(cm[0] + rx_ * math.cos(i * TAU / 14) * 0.97, min(cm[1] + ry_ * math.sin(i * TAU / 14) * 0.97, -L(0.07)), L(0.075) * abs(sn), L(0.075) * abs(sn))
                                        for i in range(14)]
            caps = []
        loop = _outline([_spline_pts(ringp)], ells, caps)
        body_path = lambda: _poly_path(ctx, loop)
    if p.get('shell'):                                            # a turtle: a dome over the body, from any angle the same solid
        cp_ = math.cos(math.radians(pitch))
        view = (sn * cp_, -sp, c * cp_)
        scx = mid[0] + rc * 0.04
        yb = max(sh[1], hip[1]) + rc * 0.55
        A_, Wz, Hs = (sh[0] - hip[0]) / 2 + rc * 0.95, a_c * 1.08, yb + U * 0.98
        KM = 0.975                                                # the ring where the marginal plates start: the lowest fifth of the dome
        def dome(xx_, zz_):                                      # a point of the dome over (x, z) of its base, and whether it faces us
            q_ = max(0.0, 1 - ((xx_ - scx) / A_) ** 2 - (zz_ / Wz) ** 2)
            h_ = Hs * math.sqrt(q_)
            nrm = ((xx_ - scx) / A_ ** 2, -h_ / Hs ** 2, zz_ / Wz ** 2)
            return P((xx_, yb - h_), zz_), nrm[0] * view[0] + nrm[1] * view[1] + nrm[2] * view[2] > 0.0
        hullp = []
        for i in range(48):
            a_ = i * TAU / 48
            for kk in (1.03, 0.97, 0.8, 0.55, 0.25):
                hullp.append(dome(scx + A_ * kk * math.cos(a_), Wz * kk * math.sin(a_))[0])
            hullp.append(P((scx + A_ * 0.95 * math.cos(a_), yb + L(0.03)), Wz * 0.95 * math.sin(a_)))      # the plastron's edge under the rim
        hullp.append(P((scx, yb - Hs)))
        shell_loop = _hull(hullp)
        body_path = lambda: _poly_path(ctx, shell_loop)
        def seam(pts):                                            # a seam on the dome: only the runs that face us
            ctx.new_path()
            for xx_, zz_ in pts:
                q_, vis = dome(xx_, zz_)
                if vis:
                    ctx.line_to(*q_)
                else:
                    ctx.new_sub_path()
        def shell():
            look.block(ctx, body_path, coat)
            ctx.save(); ctx.new_path(); body_path(); ctx.clip()
            rim0 = [dome(scx + A_ * 1.03 * math.cos(i * TAU / 64), Wz * 1.03 * math.sin(i * TAU / 64)) for i in range(65)]
            rim1 = [dome(scx + A_ * KM * math.cos(i * TAU / 64), Wz * KM * math.sin(i * TAU / 64)) for i in range(65)]
            run = []
            for i in range(65):                                   # the band of marginal plates round the edge, darker
                if rim0[i][1] or rim1[i][1]:
                    run.append(i)
                if run and (i == 64 or not (rim0[i][1] or rim1[i][1])):
                    if len(run) > 1:
                        ctx.new_path(); ctx.move_to(*rim0[run[0]][0])
                        for j in run[1:]:
                            ctx.line_to(*rim0[j][0])
                        for j in reversed(run):
                            ctx.line_to(*rim1[j][0])
                        ctx.close_path(); C.fill(ctx, C.shade(coat, -0.16))
                    run = []
            hi_ = dome(scx - A_ * 0.1, -Wz * 0.15)[0]           # light on the top of the dome (a look that traces it shades it its own way)
            if not _traced():
                ctx.new_path(); C.oval(ctx, hi_[0], hi_[1] - L(0.02), A_ * 0.42 * max(abs(c), 0.5), Hs * 0.22); C.fill(ctx, C.alpha(C.mixc(coat, s.paper, 0.35), 0.7))
            ctx.set_line_width(max(L(0.016), 1.2 / k)); ctx.set_line_cap(1); ctx.set_line_join(1)
            sc = C.shade(coat, -0.3)
            for zz in (-0.32, 0.32):                              # the row down the spine and the rows on each side
                seam([(scx + A_ * (-0.78 + 1.56 * j / 30), Wz * zz * math.sqrt(max(0.0, 1 - (-0.78 + 1.56 * j / 30) ** 2))) for j in range(31)])
                C.src(ctx, sc); ctx.stroke()
            for xx in (-0.52, -0.17, 0.17, 0.52):                 # across the spine row
                kz = math.sqrt(max(0.0, 1 - xx * xx))
                seam([(scx + A_ * xx, Wz * kz * (-0.32 + 0.64 * j / 8)) for j in range(9)]); C.src(ctx, sc); ctx.stroke()
            for xx in (-0.35, 0.0, 0.35):                         # across the side rows, offset: plates like a honeycomb
                kz = math.sqrt(max(0.0, 1 - xx * xx))
                for sg in (-1, 1):
                    seam([(scx + A_ * xx, sg * Wz * kz * (0.32 + (KM - 0.32) * j / 8)) for j in range(9)]); C.src(ctx, sc); ctx.stroke()
            seam([(scx + A_ * KM * math.cos(i * TAU / 64), Wz * KM * math.sin(i * TAU / 64)) for i in range(65)]); C.src(ctx, sc); ctx.stroke()
            nm_ = 0 if _traced() else 24                          # (traced into a look they would print as a fringe along the rim)
            for i in range(nm_):                                  # the edges between the marginal plates
                a_ = (i + 0.5) * TAU / 24
                seam([(scx + A_ * kk * math.cos(a_), Wz * kk * math.sin(a_)) for kk in (KM, 1.0, 1.03)]); C.src(ctx, sc); ctx.stroke()
            ctx.restore()

    def body():
        if p.get('wool'):
            look.block(ctx, lambda: _cap(ctx, P(nb), P(hd, zhd), r0, r1), skin, shadow=False)
        look.block(ctx, body_path, coat)
        ctx.save(); ctx.new_path(); body_path(); ctx.clip()
        zs = a_c * 0.9                                            # the markings ride on the flank that faces us
        rear = C.smooth(C.clamp(-sn / 0.35)) if _BACK else 0.0    # how far we see it from behind: the back and the rump face us
        if 'stripes' in markings:
            ctx.set_line_width(L(0.05)); ctx.set_line_cap(1)
            for i in range(7):
                q_ = (hip[0] + (sh[0] - hip[0]) * (i + 0.3) / 7, hip[1] + (sh[1] - hip[1]) * (i + 0.3) / 7)
                ctx.new_path(); ctx.move_to(*P((q_[0] - L(0.03), q_[1] - rc * 1.2), zs * 0.3)); ctx.line_to(*P((q_[0] + L(0.05), q_[1] + rc * 0.15), zs))
                C.src(ctx, C.alpha(dark, 0.8 * (1 - rear))); ctx.stroke()
                if rear > 0.001:                                  # from behind a stripe runs over the back from flank to flank, a chevron
                    rr_ = C.mix(rr, rc, (i + 0.3) / 7)
                    cp_ = math.cos(math.radians(pitch))
                    ctx.set_line_width(L(0.036)); ctx.new_path()
                    for j in range(25):                           # only where that part of the barrel faces the camera
                        th_ = -1.9 + 3.8 * j / 24
                        if sp * math.cos(th_) + c * cp_ * math.sin(th_) > 0.02:
                            ctx.line_to(*P((q_[0] + L(0.04) * abs(th_) / 1.9, q_[1] - rr_ * 0.97 * math.cos(th_)), C.mix(a_r, a_c, (i + 0.3) / 7) * math.sin(th_)))
                        else:
                            ctx.new_sub_path()
                    C.src(ctx, C.alpha(dark, 0.8 * rear)); ctx.stroke(); ctx.set_line_width(L(0.05))
        if (p.get('patches') or 'patches' in markings) and 'none' not in markings:
            for (fx, fy, rx, ry) in ((0.3, -0.75, 0.2, 0.13), (-0.25, -0.9, 0.24, 0.12), (-0.42, -0.42, 0.13, 0.16), (0.1, -0.38, 0.1, 0.07)):
                q_ = P((L(fx) + mid[0], L(fy) * (-mid[1] / L(0.73))), zs)
                ctx.new_path(); C.oval(ctx, q_[0], q_[1], max(L(rx) * abs(c), 1e-3), L(ry)); C.fill(ctx, dark)
            if rear > 0.001:                                      # and from behind: patches on the rump and over the back
                for (fx, fy, fz, rx, ry) in ((-0.85, -0.25, 0.4, 0.2, 0.22), (-0.8, 0.3, -0.45, 0.13, 0.15), (-0.2, -0.95, -0.2, 0.32, 0.2)):
                    q_ = P((hip[0] + rr * fx, hip[1] + rr * fy), a_r * fz)
                    ctx.new_path(); C.oval(ctx, q_[0], q_[1], max(rr * rx * 1.6 * abs(sn), 1e-3), rr * ry * 1.6); C.fill(ctx, C.alpha(dark, rear))
        elif not p.get('wool'):
            q_ = P((mid[0], max(sh[1], hip[1]) + rc * 1.05))
            ctx.new_path(); C.oval(ctx, q_[0], q_[1], L(p['body']) * 0.55 * abs(c) + a_c * 0.8 * abs(sn), rc * 0.55)
            C.fill(ctx, C.alpha(light, 0.55))
        if p.get('spots') and 'none' not in markings:
            for (cx_, cy_, r_, i_) in _spots(g):
                q_ = P((cx_, cy_), zs * 0.6 if i_ < 14 else zhd * 0.5)
                ctx.new_path(); _spline(ctx, [(q_[0] + r_ * max(abs(c), 0.05) * (0.82 + 0.3 * C.noise1(i_ * 3.1 + j_ * 1.7, 5)) * math.cos(j_ * TAU / 6 + i_),
                                               q_[1] + r_ * (0.82 + 0.3 * C.noise1(i_ * 3.1 + j_ * 1.7, 5)) * math.sin(j_ * TAU / 6 + i_)) for j_ in range(6)])
                C.fill(ctx, C.mixc(s.ink, coat, 0.52))
        ctx.restore()
        hk = C.smooth(C.clamp((g['fold'] - 0.35) / 0.6))
        if hk > 0.01 and not p.get('wool'):                       # sitting or lying: the haunch and the hind paw of the side that faces us
            nh = g['feet'][0]
            rh = rr * C.mix(1.08, 0.93, g.get('lying', 0.0)) * hk
            q_ = P((hip[0] + rr * 0.3, min(hip[1] + rr * 0.02, -rh)), a_r * 0.45)
            look.block(ctx, lambda: C.oval(ctx, q_[0], q_[1], rh * (1.12 * abs(c) + 0.6 * abs(sn)), rh), coat, shadow=False)
            pr = phh * 0.7 * hk
            px_ = P((max(nh['ankle'][0], hip[0] + rr * 0.75) + pl * 0.3, -pr), a_r * 0.6)
            look.block(ctx, lambda: C.oval(ctx, px_[0], px_[1], (pl * 0.62 * hk + 1) * max(abs(c), 0.45), pr),
                       C.mixc(s.ink, legc, 0.3) if p.get('hoof') else (legc if 'socks' not in markings else light), shadow=False)
        if collar:
            n0, n1 = P(nb), P(hd, zhd)
            c0 = C_mid(n0, n1, 0.42 if not p.get('wool') else 0.6)
            ux, uy = n1[0] - n0[0], n1[1] - n0[1]; d_ = math.hypot(ux, uy) or 1
            nx, ny = -uy / d_, ux / d_
            hw = C.mix(rc, r1, 0.42) * (0.8 if not p.get('wool') else 0.75)
            look.block(ctx, lambda: _cap(ctx, (c0[0] - nx * hw, c0[1] - ny * hw), (c0[0] + nx * hw, c0[1] + ny * hw), L(0.028), L(0.028)), collar, shadow=False)
            look.block(ctx, lambda: ctx.arc(c0[0] + nx * hw * 0.9 * c + L(0.01), c0[1] + ny * hw * 0.9 * c + (1 - c) * hw * 0.5 + L(0.045), L(0.032), 0, TAU),
                       'accent' if collar != 'accent' else 'paper', shadow=False)

    # ---- the head: +u along the nose, +v down the face, +w to the camera's side; turned with the body and by itself
    hr, ml, mr = L(p['head']), L(p['muzzle']), L(p['muzzle_r'])
    et, eln, ew, ea = p['ear']
    phi, mir = th + turn, 1.0
    if phi > math.pi / 2:
        phi, mir = math.pi - phi, -1.0
    elif phi < -math.pi / 2:
        phi, mir = -math.pi - phi, -1.0
    cf, sf = math.cos(phi), math.sin(phi)
    cf = 0.0 if abs(cf) < 1e-9 else cf
    ah = g['a_head']; ca, sa = math.cos(ah), math.sin(ah)
    def hp(u, v, w=0.0):
        X, Y = u * ca - v * sa, u * sa + v * ca
        return (X * cf - w * sf, Y + (X * sf + w * cf) * sp)
    hdep = lambda u, v, w=0.0: (u * ca - v * sa) * sf + w * cf
    hc = P(hd, zhd)
    my, tipu = hr * 0.22, hr * 0.5 + ml
    E = hp(tipu, my)
    lw = max(hr * 0.07, 2.4 / k ** 0.5)
    head_col = skin
    fink = s.ink if sum(head_col[:3]) / 3 > 0.38 else s.paper
    face = C.smooth(C.clamp((sf + 0.6) / 0.3))                    # 0 from behind: no nose, no mouth to see
    front = C.smooth(C.clamp((sf - 0.2) / 0.6))                   # how far the muzzle comes toward us
    behind = C.smooth(C.clamp(-sf / 0.6)) if _BACK else 0.0       # how far the back of the head is turned to us (0 in profile and in front)
    jaw_open = max(jaw, talk) * 0.5 + chew * 0.12 * (0.5 + 0.5 * math.sin(t * 10.5 + seed))
    jx = chew * mr * 0.12 * math.sin(t * 10.5 + seed + 1.2)
    corner = (hr * 0.35 if not p.get('hoof') else hr * 0.5 + ml * 0.45, mr * 0.55 + hr * 0.12)
    ecol = far if not p.get('skin') else C.shade(skin, 0.12)
    e_ = g['ear']
    if e_ > 1.5:
        ea_now = C.mix(ea, 2.75, 0.8) if et != 'flop' else ea + 0.25
    else:
        ea_now = ea + (0.75 * e_ if e_ > 0 else 0.5 * e_ * (1.6 if et == 'flop' else 1.0))
    ea_now += g['ear_swing'] + 0.05 * math.sin(t * 2.6 + seed * 1.7) + (0.5 * faces.blink(t * 0.6, seed + 3, 5.1) - 0.5) * 0.3
    ear_base = (-hr * 0.42, -hr * 0.72) if et != 'flop' else (-hr * 0.62, -hr * 0.42)
    wb = hr * {'flop': 0.75, 'point': 0.5, 'leaf': 0.62, 'fan': 0.72, 'none': 0.5}[et]
    cp = max(cf, 0.0)
    trunk_hf = None
    if g.get('trunk'):                                            # the trunk in the head's own frame: it turns with the head
        hx_, hy_ = hd
        trunk_hf = [((q[0] - hx_) * ca + (q[1] - hy_) * sa, -(q[0] - hx_) * sa + (q[1] - hy_) * ca) for q in g['trunk']]
        tk = p['trunk']
        trunk_r = [C.mix(L(tk[1]), L(tk[2]), (j / (len(trunk_hf) - 1)) ** 0.8) for j in range(len(trunk_hf))]
    if trunk_hf:                                                  # head and trunk: one outline
        tp = [hp(u_, v_) for u_, v_ in trunk_hf]
        hloop = _outline(caps=[(0.0, 0.0, E[0], E[1], hr, mr)] + [(tp[j][0], tp[j][1], tp[j + 1][0], tp[j + 1][1], trunk_r[j], trunk_r[j + 1]) for j in range(len(tp) - 1)],
                         h=max(1.5, hr / 14), k=mr * 0.4)
        head_path = lambda: _poly_path(ctx, hloop)
    elif p.get('flare'):
        m_ = hp(hr * 0.5 + ml * 0.62, my * 0.8)
        hloop = _outline(caps=[(0.0, 0.0, m_[0], m_[1], hr, mr * 0.9), (m_[0], m_[1], E[0], E[1], mr * 0.9, mr * 1.1)], h=max(2.0, hr / 10), k=mr * 0.5)
        head_path = lambda: _poly_path(ctx, hloop)
    else:
        head_path = lambda: _cap(ctx, (0.0, 0.0), E, hr, mr)

    def _back_of_head(ctx, hp, head_path, behind, head_col, hr):
        """the head seen from behind: the skull lit, the part that turns under to the neck in shade, and what a kind
        carries there (tabby stripes over the crown, the top of a mane between the ears, a lion's ruff over it all)"""
        ctx.save(); ctx.new_path(); head_path(); ctx.clip()
        ctx.push_group()
        ctx.new_path(); head_path(); C.fill(ctx, C.shade(head_col, -0.11))
        q_ = hp(-hr * 0.22, -hr * 0.24)                          # the skull is lit in the middle and turns into shade at its rims
        ctx.new_path(); C.oval(ctx, q_[0], q_[1], hr * 0.66, hr * 0.74); C.fill(ctx, head_col)
        if 'stripes' in markings:                                 # tabby: lines from the brow over the crown down to the nape
            ctx.set_line_width(L(0.04)); ctx.set_line_cap(1)
            for wq in (-0.42, 0.0, 0.42):
                rw = hr * math.sqrt(1 - wq * wq) * 0.98
                ctx.new_path()
                for j in range(9):
                    s_ = 0.35 + 1.0 * j / 8
                    ctx.line_to(*hp(-rw * math.sin(s_), -rw * math.cos(s_), wq * hr * 0.98))
                C.src(ctx, C.alpha(dark, 0.8)); ctx.stroke()
        if p.get('mane'):                                         # the mane runs up the crest to the poll, between the ears
            look.block(ctx, lambda: _chain(ctx, [hp(-hr * 1.05, -hr * 0.1), hp(-hr * 0.85, -hr * 0.6), hp(-hr * 0.4, -hr * 0.92)], [L(0.075), L(0.065), L(0.05)]),
                       dark, shadow=False, outline=False)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(behind)
        ctx.restore()

    def ear(sgn, front_pass):
        if et == 'none':
            return
        if et == 'fan':                                           # an elephant's ear: a great rounded flap hinged behind the eye, that fans
            flap = 0.5 + 0.14 * math.sin(t * 1.25 + seed * 0.7 + (0.0 if sgn > 0 else 0.4)) + 0.5 * max(0.0, -e_) + 0.6 * g['ear_swing']
            eW = L(ew)
            ht, hb_ = (-hr * 0.15, -hr * 0.6), (hr * 0.0, hr * 0.5)
            shape = ((0.0, 0.0), (0.5, -0.1), (0.88, 0.1), (1.0, 0.42), (0.88, 0.78), (0.6, 1.02), (0.36, 1.3), (0.14, 1.08), (0.0, 0.8))
            def ep(a_, b_):                                       # the flap hangs level: back along the ground, whatever the head's tilt
                bu, bv = C.mix(ht[0], hb_[0], b_), C.mix(ht[1], hb_[1], b_)
                X_, Y_ = -a_ * eW * math.cos(flap), a_ * eW * 0.12
                return (bu + X_ * ca + Y_ * sa, bv - X_ * sa + Y_ * ca, sgn * (wb + a_ * eW * math.sin(flap)))
            cu, cv, cw = ep(0.5, 0.5)
            dep = hdep(cu, cv, cw)
            if (dep >= 0) != front_pass:
                return
            tone = C.clamp(0.5 - dep / (2 * wb))
            col = C.shade(head_col, -0.08 - 0.16 * tone)
            pts = [hp(*ep(a_, b_)) for a_, b_ in shape]
            look.block(ctx, lambda: _spline(ctx, pts), col, shadow=False)
            fold = [hp(*ep(a_, b_)) for a_, b_ in ((0.16, 0.25), (0.42, 0.42), (0.52, 0.75), (0.42, 1.05))]
            _line(ctx, lambda: (ctx.move_to(*fold[0]), ctx.curve_to(*fold[1], *fold[2], *fold[3])), lw * 0.7, C.shade(col, -0.22))
            return
        if sgn > 0 or et == 'flop':
            b2, a_, ln_ = ear_base, ea_now, L(eln)
        else:                                                     # the far ear of the side view sits a little ahead of the near one
            b2, a_, ln_ = (ear_base[0] + hr * 0.38 * cp, ear_base[1] + hr * 0.05 * cp), ea_now - 0.25 * cp, L(eln) * (1 - 0.08 * cp)
        dep = hdep(b2[0], b2[1], sgn * wb)
        if (dep >= 0) != front_pass:
            return
        tone = C.clamp(0.5 - dep / (2 * wb))
        col = far if et == 'flop' else C.shade(ecol, -0.15 * tone)
        if p.get('ear_in'):                                       # a rabbit's ears are its coat outside, pink inside
            col = C.shade(head_col, -0.04 - 0.14 * tone)
        if behind > 0.001 and p.get('dark_legs') and et != 'flop':  # the backs of a fox's ears are dark
            col = C.mixc(col, C.shade(stock, -0.1 * tone), behind)
        base = hp(b2[0], b2[1], sgn * wb)
        tip = hp(b2[0] - math.sin(a_) * ln_, b2[1] - math.cos(a_) * ln_, sgn * (wb + 0.9 * ln_ * abs(math.sin(a_))))
        look.block(ctx, lambda: _leaf2(ctx, base, tip, L(ew), et == 'point'), col, shadow=False)
        vis = C.smooth(C.clamp((sf + 0.25) / 0.5)) * (1.0 if sgn > 0 else C.smooth(C.clamp((sf - 0.2) / 0.4)))
        if p.get('ear_in') and vis > 0.02:                        # the inside shows as the ear comes round to us
            b3 = C_mid(base, tip, 0.12); t3 = C_mid(base, tip, 0.9)
            look.block(ctx, lambda: _leaf2(ctx, b3, t3, L(ew) * 0.5 * vis, False), C.mixc(s.col(p['ear_in']), head_col, 0.35), shadow=False, outline=False)

    def head():
        ctx.save(); ctx.translate(*hc); ctx.scale(mir, 1.0)
        if p.get('ruff'):
            q_ = hp(-hr * 0.35, hr * 0.05)
            look.block(ctx, lambda: C.oval(ctx, q_[0], q_[1], hr * 1.45, hr * 1.6), dark, shadow=False)
        for sgn in (-1, 1):
            ear(sgn, False)
        if p.get('horns'):
            hn = L(p['horns']); hornc = _horn_col(s, skin)
            for sgn in (-1, 1):
                wz = lambda q: sgn * (hr * 0.35 + hn * q)
                look.block(ctx, lambda: _chain(ctx, [hp(-hr * 0.15, -hr * 0.8, wz(0.0)), hp(-hr * 0.35, -hr * 0.8 - hn * 0.7, wz(0.45)), hp(-hr * 0.35 - hn * 0.45, -hr * 0.8 - hn, wz(0.5))],
                                               [hn * 0.2, hn * 0.13, hn * 0.05]), hornc, shadow=False)
                if p.get('antlers'):
                    look.block(ctx, lambda: (_cap(ctx, hp(-hr * 0.3, -hr * 0.8 - hn * 0.55, wz(0.35)), hp(-hr * 0.3 + hn * 0.35, -hr * 0.8 - hn * 1.0, wz(0.4)), hn * 0.1, hn * 0.05),
                                             _cap(ctx, hp(-hr * 0.35 - hn * 0.3, -hr * 0.8 - hn * 0.9, wz(0.5)), hp(-hr * 0.35 - hn * 0.25, -hr * 0.8 - hn * 1.35, wz(0.7)), hn * 0.08, hn * 0.04)),
                               hornc, shadow=False)
        def jawp(u, v):                                           # a point of the lower jaw, swung open about the corner of the mouth
            du, dv = u - corner[0] + jx, v - corner[1]
            return hp(corner[0] + du * math.cos(jaw_open) - dv * math.sin(jaw_open), corner[1] + du * math.sin(jaw_open) + dv * math.cos(jaw_open))
        if jaw_open > 0.02 and face > 0.01:
            look.block(ctx, lambda: _cap(ctx, jawp(corner[0], my + mr * 0.3), jawp(hr * 0.5 + ml * 0.86, my + mr * 0.42), mr * 0.6, mr * 0.5),
                       C.shade(head_col, -0.12), shadow=False)
            ctx.new_path(); _cap(ctx, jawp(corner[0] + mr * 0.3, my + mr * 0.1), jawp(hr * 0.5 + ml * 0.8, my + mr * 0.22), mr * 0.3, mr * 0.28)
            C.fill(ctx, C.mixc(s.ink, s.col('primary'), 0.35))
        if p.get('beard'):
            bb, ba = (hr * 0.45 + ml * 0.35, my + mr * 0.7), math.pi - 0.15 + jaw_open
            look.block(ctx, lambda: _leaf2(ctx, hp(*bb), hp(bb[0] - math.sin(ba) * L(0.13), bb[1] - math.cos(ba) * L(0.13)), L(0.07), True),
                       C.shade(head_col, -0.18), shadow=False)
        if p.get('cheek'):                                        # the fur of the cheeks: one each side, they stand out when it faces us
            cl = hr * (0.75 + p['cheek'] * 0.5)
            for sgn in ((-1, 1) if sf > 0.05 else (1,)):
                look.block(ctx, lambda: _leaf2(ctx, hp(hr * 0.05, hr * 0.45, sgn * hr * 0.5), hp(hr * 0.05 - math.sin(2.25) * cl, hr * 0.45 - math.cos(2.25) * cl, sgn * (hr * 0.5 + cl * 0.75)),
                                               hr * 0.8, True), light if p.get('mask') else head_col, shadow=False)
            if behind > 0.001 and sf <= 0.05:                     # from behind both cheeks stand out past the skull, not one
                ctx.push_group()
                look.block(ctx, lambda: _leaf2(ctx, hp(hr * 0.05, hr * 0.45, -hr * 0.5), hp(hr * 0.05 - math.sin(2.25) * cl, hr * 0.45 - math.cos(2.25) * cl, -(hr * 0.5 + cl * 0.75)),
                                               hr * 0.8, True), light if p.get('mask') else head_col, shadow=False)
                ctx.pop_group_to_source(); ctx.paint_with_alpha(behind)
        def tusk(sgn):
            tl_ = L(p['tusks'])
            u0_, v0_ = hr * 0.42, hr * 0.38                       # out of the upper lip beside the trunk, down, then forward and up
            ctl = ((0.0, 0.0), (0.12, 0.62), (0.62, 0.78), (1.0, 0.5))
            pts = []
            for j_ in range(6):
                q_ = j_ / 5; v_ = 1 - q_
                X_ = tl_ * sum(cc * w_ for cc, w_ in zip((c_[0] for c_ in ctl), (v_ ** 3, 3 * v_ * v_ * q_, 3 * v_ * q_ * q_, q_ ** 3)))
                Y_ = tl_ * sum(cc * w_ for cc, w_ in zip((c_[1] for c_ in ctl), (v_ ** 3, 3 * v_ * v_ * q_, 3 * v_ * q_ * q_, q_ ** 3)))
                pts.append(hp(u0_ + X_ * ca + Y_ * sa, v0_ - X_ * sa + Y_ * ca, sgn * hr * (0.46 + 0.06 * q_)))
            look.block(ctx, lambda: _chain(ctx, pts, [tl_ * C.mix(0.16, 0.05, j_ / 5) for j_ in range(6)]), _horn_col(s, head_col), shadow=False)
        if p.get('tusks') and sf < 0.35:                          # the far tusk is behind the head and the trunk, until it faces us
            tusk(-1)
        look.block(ctx, head_path, head_col, shadow=False)
        if trunk_hf:                                              # the trunk's rings, and its tip
            for j in range(2, len(trunk_hf) - 1):
                (u0_, v0_), (u1_, v1_) = trunk_hf[j], trunk_hf[j + 1]
                du, dv = u1_ - u0_, v1_ - v0_; dl = math.hypot(du, dv) or 1e-6
                r_ = trunk_r[j] * 0.75
                a_ = hp(u0_ - dv / dl * r_, v0_ + du / dl * r_); b_ = hp(u0_ + dv / dl * r_ * 0.2, v0_ - du / dl * r_ * 0.2)
                _line(ctx, lambda: (ctx.move_to(*a_), ctx.line_to(*b_)), lw * 0.45, C.shade(head_col, -0.2))
        if p.get('tusks'):
            if sf >= 0.35:
                tusk(-1)
            tusk(1)
        if behind > 0.001:                                        # the back of the head: no face to see, so the form, the fur and the markings say it
            _back_of_head(ctx, hp, head_path, behind, head_col, hr)
        ctx.save(); ctx.new_path(); head_path(); ctx.clip()
        if p.get('mask'):
            q_ = hp(hr * 0.5 + ml * 0.55, my + mr * 1.15)
            ctx.new_path(); C.oval(ctx, q_[0], q_[1], (ml * 0.95 + hr * 0.3) * abs(cf) + mr * 1.25 * abs(sf), mr * 1.05); C.fill(ctx, light)
        if front > 0.01 and not p.get('snout') and p.get('nose') != 'soft' and not trunk_hf:     # the muzzle comes toward us: a paler pad round the nose
            ctx.new_path(); C.oval(ctx, E[0], E[1] + mr * 0.15 * front, mr * (1.0 + 0.3 * front), mr * (1.0 + 0.12 * front))
            C.fill(ctx, C.mixc(head_col, light, 0.7 * front))
        if p.get('nose') == 'soft' and face > 0.01:
            q_ = hp(tipu + mr * 0.35 * cp, my + mr * 0.1)
            ctx.new_path(); C.oval(ctx, q_[0], q_[1], mr * math.hypot(0.95 * cf, 1.25 * sf) * face, mr * 1.4 * face)
            C.fill(ctx, C.mixc(light, s.col('primary'), 0.3))
        ctx.restore()
        if face > 0.01:
            if p.get('snout'):
                q_ = hp(tipu + mr * 0.72, my)
                look.block(ctx, lambda: C.oval(ctx, q_[0], q_[1], mr * math.hypot(0.42 * cf, 0.95 * sf) * face, mr * 0.95), C.shade(head_col, -0.14), shadow=False)
                for sgn in ((1, -1) if sf > 0.3 else (1,)):
                    C.circle(ctx, *hp(tipu + mr * 0.8, my - mr * 0.25 * cp, sgn * mr * 0.4), mr * 0.13 * face, dark)
            elif p.get('hoof'):
                for sgn in ((1, -1) if sf > 0.3 else (1,)):
                    C.circle(ctx, *hp(tipu + mr * 0.55, my - mr * 0.15, sgn * mr * 0.5), mr * 0.16 * face, dark)
            elif not trunk_hf:
                q_ = hp(tipu + mr * 0.78, my - mr * 0.42)
                ctx.new_path(); C.oval(ctx, q_[0], q_[1], mr * 0.34 * face, mr * 0.3 * face)
                C.fill(ctx, C.shade(s.col(p['nose_col']), -0.08) if p.get('nose_col') else s.ink)
            x1 = tipu + mr * (0.2 if p.get('hoof') else 0.45)
            x0 = C.mix(corner[0], C.mix(x1, corner[0], 0.22), front)
            y0 = my + mr * 0.62
            wm = mr * 0.8
            if trunk_hf and abs(cf) > 0.05:                       # under the trunk: a small lower lip, and the mouth a short curve over it (hidden by the trunk from in front)
                lp_ = hp(hr * 0.36, hr * 0.62 + mr * 0.1)
                lv_ = C.smooth(C.clamp(abs(cf) / 0.5))
                look.block(ctx, lambda: C.oval(ctx, lp_[0], lp_[1], mr * (0.5 * abs(cf) + 0.42 * abs(sf)) * lv_, mr * 0.3 * lv_), C.shade(head_col, -0.1), shadow=False)
                _line(ctx, lambda: (ctx.move_to(*hp(hr * 0.36 - mr * 0.42, hr * 0.62 - mr * 0.12 - mr * 0.2 * curve)),
                                    ctx.curve_to(*hp(hr * 0.36 - mr * 0.2, hr * 0.62 + mr * 0.05), *hp(hr * 0.36 + mr * 0.2, hr * 0.62 + mr * 0.05),
                                                 *hp(hr * 0.36 + mr * 0.42, hr * 0.62 - mr * 0.12 - mr * 0.2 * curve))), lw * 0.6 * face * lv_, fink)
            for sgn in (((1, -1) if sf > 0.1 else (1,)) if not trunk_hf else ()):   # the line of the mouth runs back along each side of the muzzle
                wq = lambda u: sgn * wm * C.clamp((x1 - u) / (x1 - x0)) ** 0.7
                def mouth():
                    ctx.move_to(*hp(x1, y0 - mr * 0.12, wq(x1)))
                    ctx.curve_to(*hp(C.mix(x1, x0, 0.4), y0 + mr * 0.12, wq(C.mix(x1, x0, 0.4))), *hp(C.mix(x1, x0, 0.75), y0 + mr * 0.1, wq(C.mix(x1, x0, 0.75))),
                                 *hp(x0, y0 - mr * 0.45 * curve, wq(x0)))
                _line(ctx, mouth, lw * 0.8 * face, fink)
            if p.get('whiskers'):
                pad = (hr * 0.5 + ml * 0.7, my + mr * 0.12)
                wl, ww = hr * 0.95, max(lw * 0.4, 1.0 / k)
                wk = C.smooth(C.clamp(sf / 0.6))
                for i, a in enumerate((-0.38, -0.08, 0.24)):
                    near = lambda q, a=a: hp(pad[0] - wl * q * math.cos(a), pad[1] + wl * q * math.sin(a) + (wl * 0.06 if q == 1 else -wl * 0.05 * (q < 0.5)), wm * 0.7 + wl * 0.6 * q)
                    _line(ctx, lambda: (ctx.move_to(*near(0.0)), ctx.curve_to(*near(0.4), *near(0.75), *near(1.0))), ww, fink)
                    fa = (0.2, 0.55, 0.4)[i]                      # the far side: seen past the nose in profile, a mirror of the near side from in front
                    fl = 0.5 if i < 2 else 0.0
                    def farp(q):
                        o = (pad[0] + mr * 0.3 + wl * fl * q * math.cos(fa), pad[1] + mr * 0.25 + wl * fl * q * math.sin(fa))
                        m2 = (pad[0] - wl * q * math.cos(a), pad[1] + wl * q * math.sin(a) + wl * 0.06 * q)
                        return hp(C.mix(o[0], m2[0], wk), C.mix(o[1], m2[1], wk), -(wm * 0.7 + wl * 0.6 * q) * wk)
                    if fl or wk > 0.02:
                        _line(ctx, lambda: (ctx.move_to(*farp(0.0)), ctx.line_to(*farp(0.5)), ctx.line_to(*farp(1.0))), ww, fink)
        er = L(p['eye']); we = hr * p.get('eye_w', 0.46)
        nf_, nl_ = (0.6, 0.8) if p.get('hoof') else (0.8, 0.6)    # a grazer's eyes look more to the side: its far eye shows later
        heart = 'primary' if abs(sum(head_col[:3]) - sum(s.col('primary')[:3])) > 0.25 else 'paper'
        eye_pt = None
        for sgn in (-1, 1):
            sx = C.clamp((0.5 * sf + 0.9 * cf) / 0.5) if sgn > 0 else C.clamp((nf_ * sf - nl_ * cf) / 0.5)
            if sx < 0.04:
                continue
            ctx.save(); ctx.translate(*hp(hr * 0.4, -hr * 0.25, sgn * we)); ctx.rotate(ah * cf); ctx.scale(sx, 1.0)
            _eye(ctx, (0.0, 0.0), er, eye, None, lw, fink, look_at, t, seed, heart)
            if brow:                                              # the brow's inner end is the one toward the nose: it mirrors on the far eye as the face comes round
                tilt = {'sad': -0.45, 'angry': 0.5, 'up': 0.0}[brow] * (1.0 if sgn > 0 else math.cos(2 * phi))
                by = -er * (2.9 if brow == 'up' else 2.1)
                _line(ctx, lambda: (ctx.move_to(-er * 1.5, by - math.sin(tilt) * er * 1.5), ctx.line_to(er * 1.5, by + math.sin(tilt) * er * 1.5)), lw, fink)
            if sgn > 0 or eye_pt is None:
                eye_pt = ctx.user_to_device(0.0, 0.0)
            ctx.restore()
        for sgn in (-1, 1):
            ear(sgn, True)
        out = dict(mouth=ctx.user_to_device(*hp(tipu + mr * 0.3, my + mr * 0.6)), eye=eye_pt or ctx.user_to_device(*hp(hr * 0.4, -hr * 0.25, we)),
                   crown=ctx.user_to_device(*hp(*_crown(p))), nose=ctx.user_to_device(*hp(tipu + mr, my)))
        ctx.restore()
        return out

    marks = None
    if p.get('shell'):                                            # the neck comes out from under the shell: behind it in profile, before it as it faces us
        tw = C.smooth(C.clamp((sn - 0.2) / 0.12)) * (1 - C.smooth(C.clamp((g.get('shy', 0.0) - 0.6) / 0.25)))   # pulled in, it goes under the shell
        neck = lambda: look.block(ctx, lambda: _cap(ctx, P(nb), P(hd, zhd), r0, r1), skin, shadow=False)
        if tw < 1:
            neck(); marks = head()
        shell()
        if tw > 0:
            ctx.push_group(); neck(); marks = head(); ctx.pop_group_to_source(); ctx.paint_with_alpha(tw)
        away = 1.0
    elif away > 0:                                                # it has its back to us: the head is beyond the body
        marks = head()
    if not p.get('shell'):
        body()
    if p.get('mane') and sn < 0 and _BACK:                        # from behind the mane lies along the top of the neck, over it
        ux, uy = hd[0] - nb[0], hd[1] - nb[1]; d = math.hypot(ux, uy) or 1e-6; nx, ny = uy / d, -ux / d
        crest = [(C.mix(nb[0], hd[0], u_) + nx * C.mix(r0, r1, u_) * 0.9, C.mix(nb[1], hd[1], u_) + ny * C.mix(r0, r1, u_) * 0.9) for u_ in (0.02, 0.35, 0.7, 1.0)]
        ctx.push_group()
        look.block(ctx, lambda: _chain(ctx, [P(q, zhd * u_ ** 2) for q, u_ in zip(crest, (0.02, 0.35, 0.7, 1.0))], [L(0.06), L(0.06), L(0.055), L(0.045)]),
                   dark, shadow=False, outline=False)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(C.smooth(C.clamp(-sn / 0.35)))
    if p.get('ruff') and sf < -0.45 and _BACK:                     # a lion from behind: the mane hides the back of the head and the neck
        rf = C.smooth(C.clamp((-sf - 0.45) / 0.4))                # it sweeps in from the back of the skull as the face goes
        hr_ = L(p['head'])
        bk = hp(-hr_ * 0.85, -hr_ * 0.1)
        q0 = (hc[0] + mir * bk[0], hc[1] + bk[1])
        q_ = C_mid(q0, hc, rf)
        sz = C.mix(0.45, 1.0, rf)
        ctx.push_group()
        for j in range(7):                                        # shaggy locks over the shoulders, then the mass of it
            a_ = math.pi * (0.12 + 0.76 * j / 6)
            b0 = (q_[0] + hr_ * 1.2 * sz * math.cos(a_), q_[1] + hr_ * 0.3 * sz + hr_ * 1.35 * sz * math.sin(a_))
            ln_ = hr_ * (0.8 - 0.3 * abs(j - 3) / 3) * sz
            look.block(ctx, lambda: _leaf2(ctx, b0, (b0[0] + ln_ * 0.55 * math.cos(a_), b0[1] + ln_ * math.sin(a_)), hr_ * 0.6 * sz, True),
                       dark, shadow=False)
        look.block(ctx, lambda: C.oval(ctx, q_[0], q_[1] + hr_ * 0.3 * sz, hr_ * 1.35 * sz, hr_ * 1.55 * sz), dark, shadow=False)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(C.smooth(C.clamp(rf * 4)))
    if sn < 0:                                                    # from behind the tail hangs in front of the rump
        tail(away)
    if away < 1:
        if away > 0:                                              # on the way round the head fades from over the neck to behind it
            ctx.push_group(); marks = head(); ctx.pop_group_to_source(); ctx.paint_with_alpha(1 - away)
        else:
            marks = head()
    dev = lambda q: ctx.user_to_device(*q)
    marks.update(back=dev(P(g['back'])), perch=dev(P(_perch(g))), collar=dev(C_mid(P(nb), P(hd, zhd), 0.35)), head=dev(P(hd, zhd)), tail=dev(chp[-1]),
                 withers=dev(P((sh[0], sh[1] - rc))), rump=dev(P((hip[0], hip[1] - rr))))
    ctx.restore()
    inv = ctx.get_matrix(); inv.invert()
    g['screen'] = {name: inv.transform_point(*q) for name, q in marks.items()}
    g['flip'], g['size'], g['view'] = bool(flip), size, (yaw, pitch)
    return g


def _crown(p):
    """the top of the head between the ears, in the head's own coordinates (the top of the mane on a kind that has one)"""
    return (-p['head'] * U * 0.1, -p['head'] * U * (1.5 if p.get('ruff') else 0.95))


def _perch(g):
    """the top of the back at its middle (rig units): where a hand or a bird comes down (on a fleece, the top of the wool)"""
    if not g['p'].get('wool'):
        return body_outline(g)[1]
    sh, hip = g['sh'], g['hip']
    B = math.hypot(sh[0] - hip[0], sh[1] - hip[1]) or 1e-6
    r = (g['chest'] * 0.86 + 0.085 * U) * 0.94
    return ((sh[0] + hip[0]) / 2 + (sh[1] - hip[1]) / B * r, (sh[1] + hip[1]) / 2 - (sh[0] - hip[0]) / B * r)


def C_mid(a, b, k):
    """the point k of the way from a to b"""
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def anchor(rig_, name):
    """where a thing attaches, in the coordinates `animal` was drawn in: 'back' (a rider, a saddle), 'mouth' (a
    stick, a leash end), 'collar' (a leash, a bell), 'eye', 'head', 'tail', and the points a hand or a partner touches:
    'crown' (the top of the head), 'nose', 'perch' (the top of the back), 'withers', 'rump'. rig_ is what `animal`
    returned (or `measure`, which draws nothing)."""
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


# ---------------------------------------------------------------- the checks of the views and of what follows late
def view_report(kinds=None, yaws=(-60.0, -30.0, 30.0, 45.0, 60.0, 120.0, 210.0), pitch=12.0, size=300.0, steps=96, advance=travel):
    """feet planted in the turned views: an animal that walks at a yaw and is moved by `advance(dist, yaw, pitch)` keeps
    every foot that is on the ground on its spot of the screen. Returns failures (empty = pass)."""
    bad = []
    k = size / U
    for kind in kinds or KINDS:
        for gait in ('walk', 'trot'):
            Ls = stride_of(kind, U, gait)
            for yw in yaws:
                fl, y_ = heading(yw)
                worst, prev = 0.0, None
                for i in range(steps + 1):
                    d = Ls * i / steps
                    g = rig(kind, 'stand', d, gait)
                    dx, dy = advance(d * k, yw, pitch)
                    now = []
                    for f in g['feet']:
                        q = view_pt(f['ground'], leg_side(g, f), y_, pitch)
                        now.append((dx + (-1 if fl else 1) * q[0] * k, dy + q[1] * k, f['stance']))
                    if prev:
                        worst = max([worst] + [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(prev, now) if a[2] and b[2]])
                    prev = now
                if worst > 0.5:
                    bad.append(f'{kind} {gait} at yaw {yw:g}: a planted foot slides {worst:.2f} px on the screen')
    for yw in (24.0, 150.0):                                     # a file of animals: the ground under each one stays where it is
        base = None
        for i in range(13):
            now = [(a['x'] - advance(a['dist'], yw, pitch)[0], a['y'] - advance(a['dist'], yw, pitch)[1]) for a in in_file(3, 0.0, 0.0, size, 7.0 * i, yaw=yw, pitch=pitch)]
            base = base or now
            if max(math.hypot(p_[0] - q_[0], p_[1] - q_[1]) for p_, q_ in zip(base, now)) > 0.5:
                bad.append(f'in_file at yaw {yw:g}: an animal of the file slides over its ground'); break
    return bad


def order_report(kinds=None, order=leg_order, step=5):
    """far legs behind near legs: at every yaw each leg is drawn before every leg that is nearer the camera.
    Returns failures (empty = pass)."""
    bad = []
    for kind in kinds or KINDS:
        g = rig(kind)
        _, _, zf, zh = _lateral(g)
        for yw in range(-90, 91, step):
            seq = order(g, yw)
            dep = [view_pt(f['top'], leg_side(g, f), yw)[2] for f in g['feet']]
            for a in range(4):
                for b in range(a + 1, 4):
                    if dep[seq[a]] > dep[seq[b]] + abs(zf - zh) + 1e-6:
                        bad.append(f'{kind} at yaw {yw}: leg {g["feet"][seq[a]]["name"]} is drawn behind {g["feet"][seq[b]]["name"]} but is nearer')
    return bad


def _spikes(series, k=2.6, floor=0.0):
    """the indices where a series jumps: a value more than k times the median of the series (plus `floor`)"""
    s_ = sorted(series)
    med = s_[len(s_) // 2]
    return [i for i, v in enumerate(series) if v > k * med + floor]


def turn_report(kinds=('dog', 'horse'), step=3.0, size=84.0, pitch=10.0, draw=None, verbose=False):
    """no pop across a turn: the animal is drawn at every `step` degrees all the way round; the picture may never change
    more between two neighbours than it does on the rest of the turn (a part that jumps, a draw order that flips with
    something showing), and no anchor may move further than a turn can carry it. Returns failures (empty = pass)."""
    import cairo
    import numpy as np
    bad = []
    W_, H_ = int(size * 3.4), int(size * 2.6)
    for kind in kinds:
        diffs, moves, prev_img, prev_pts = [], [], None, None
        n = int(round(360 / step))
        for i in range(n + 1):
            yw = -180.0 + i * step
            s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_); ctx = cairo.Context(s_)
            ctx.set_source_rgb(1, 1, 1); ctx.paint()
            g = (draw or animal)(ctx, W_ / 2, H_ - size * 0.5, size, kind, yaw=yw, pitch=pitch, t=0.0, shadow=False)
            img = np.frombuffer(s_.get_data(), dtype=np.uint8).astype(np.int16).reshape(H_, W_, 4)[:, :, :3]
            pts = [g['screen'][n_] for n_ in ('head', 'back', 'withers', 'rump', 'tail', 'collar', 'crown')]
            if prev_img is not None:
                diffs.append(float(np.abs(img - prev_img).mean()))
                moves.append(max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(prev_pts, pts)))
            prev_img, prev_pts = img, pts
        reach = 1.9 * size * math.radians(step) * 1.3              # the farthest point of an animal, a step of the turn, a margin
        for i in _spikes(diffs):
            bad.append(f'{kind}: the picture jumps at yaw {-180 + (i + 1) * step:g} ({diffs[i]:.2f} against a median of {sorted(diffs)[len(diffs) // 2]:.2f})')
        if max(moves) > reach:
            bad.append(f'{kind}: an anchor jumps {max(moves):.1f} px in one step of the turn (a turn carries it {reach:.1f} at most)')
        if verbose:
            print(f'  {kind:6s} turn: {n} steps of {step:g} degrees, picture change median {sorted(diffs)[len(diffs) // 2]:.2f}, worst {max(diffs):.2f}; '
                  f'anchors move {max(moves):.1f} px at most (limit {reach:.1f})')
    return bad


def _phase(series, harmonic=1):
    """the phase (radians) and the size of one harmonic of a series sampled over exactly one cycle"""
    n = len(series)
    m = sum(series) / n
    c_ = sum((v - m) * math.cos(TAU * harmonic * i / n) for i, v in enumerate(series)) * 2 / n
    s_ = sum((v - m) * math.sin(TAU * harmonic * i / n) for i, v in enumerate(series)) * 2 / n
    return math.atan2(s_, c_), math.hypot(c_, s_)


def follow_report(kinds=None, tail=None, n=96, trunk=None):
    """follow-through: in every gait the end of the tail swings later than its root and at least as wide, the whole
    of it loops with the cycle, and nothing of it is left when the animal stands; an elephant's trunk the same in a
    walk and a trot. Returns failures (empty = pass). tail, trunk: a function rig -> the chain to judge (the self-test
    passes a rigid one)."""
    bad = []
    for kind in [k_ for k_ in (kinds or KINDS) if KINDS[k_].get('trunk')]:
        for gait in ('walk', 'trot'):
            Ls = stride_of(kind, U, gait)
            rows = []
            for i in range(n):
                ch = (trunk or (lambda g_: g_['trunk']))(rig(kind, 'stand', Ls * i / n, gait))
                rows.append([math.atan2(ch[j + 1][1] - ch[j][1], ch[j + 1][0] - ch[j][0]) for j in range(len(ch) - 1)])
            m = len(rows[0])
            (p0, a0), (p1, a1) = _phase([r[1] for r in rows], 2), _phase([r[m - 1] for r in rows], 2)
            lag = (p1 - p0) % TAU
            if not (0.25 < lag < math.pi):
                bad.append(f'{kind} {gait}: the tip of the trunk does not follow its root late (it lags {math.degrees(lag):.0f} degrees of the swing)')
            if a1 < a0:
                bad.append(f'{kind} {gait}: the tip of the trunk swings less than its root')
            a, b = rig(kind, 'stand', 0.0, gait), rig(kind, 'stand', Ls, gait)
            if max(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(a['trunk'], b['trunk'])) > 0.5:
                bad.append(f'{kind} {gait}: the trunk does not loop with the cycle')
    for kind in kinds or KINDS:
        if KINDS[kind]['tail'][0] < 0.25:
            continue                                              # a stub of a tail has nothing to follow with
        for gait in GAITS:
            Ls = stride_of(kind, U, gait)
            har = 1 if gait == 'gallop' else 2
            rows = []
            for i in range(n):
                g = rig(kind, 'stand', Ls * i / n, gait)
                ch = (tail or (lambda g_: g_['tail']))(g)
                rows.append([math.atan2(-(ch[j + 1][1] - ch[j][1]), -(ch[j + 1][0] - ch[j][0])) for j in range(len(ch) - 1)])
            m = len(rows[0])
            (p0, a0), (p1, a1) = _phase([r[0] for r in rows], har), _phase([r[m - 1] for r in rows], har)
            lag = (p1 - p0) % TAU
            if not (0.25 < lag < math.pi):
                bad.append(f'{kind} {gait}: the end of the tail does not follow its root late (it lags {math.degrees(lag):.0f} degrees of the swing)')
            if a1 < a0:
                bad.append(f'{kind} {gait}: the end of the tail swings less than its root')
            a, b = rig(kind, 'stand', 0.0, gait), rig(kind, 'stand', Ls, gait)
            if math.hypot(a['tail'][-1][0] - b['tail'][-1][0], a['tail'][-1][1] - b['tail'][-1][1]) > 0.5 or abs(a['ear_swing'] - b['ear_swing']) > 1e-6 \
                    or max(abs(u - v) for u, v in zip(a['mane'], b['mane'])) > 1e-6 or abs(a['jiggle'] - b['jiggle']) > 1e-6:
                bad.append(f'{kind} {gait}: tail, ears, mane or belly do not loop with the cycle')
        st, e_ = rig(kind), rig(kind, 'stand', 0.4 * stride_of(kind, U), 'trot', settle=1.0)
        if any(st['mane']) or st['jiggle'] or st['ear_swing'] or any(abs(v) > 1e-9 for v in e_['mane']) or abs(e_['jiggle']) > 1e-9:
            bad.append(f'{kind}: something still swings when it stands')
    for kind in kinds or KINDS:                                   # breathing: the belly line moves, the skeleton does not
        gs = [rig(kind, t=i * 0.31) for i in range(24)]
        rings = [body_outline(g) for g in gs]
        go = lambda j: max(r_[j][1] for r_ in rings) - min(r_[j][1] for r_ in rings)
        if go(7) < 3.0 or go(7) < 1.5 * max(go(0), go(1), go(2)):
            bad.append(f'{kind}: the belly does not breathe more than the back ({go(7):.2f} against {max(go(0), go(1), go(2)):.2f} of 300)')
        if any(g[n_] != gs[0][n_] for g in gs for n_ in ('sh', 'hip')) or any(f['ground'] != h['ground'] for g in gs for f, h in zip(g['feet'], gs[0]['feet'])):
            bad.append(f'{kind}: shoulders, hips or feet move when it breathes')
    return bad


def hop_report(kinds=None, rig_=None, n=240, verbose=False):
    """the hop of a rabbit or a squirrel: a planted foot does not slide and stands on the ground, the cycle loops,
    once a hop the whole animal leaves the ground (every foot up a twentieth of its height while the hips rise by
    more than a tenth), no joint jumps between frames at 12 frames a hop, and a hop that settles ends in the stand.
    Returns failures (empty = pass). rig_: the rig to judge (the self-test passes broken ones)."""
    R = rig_ or rig
    bad = []
    for kind in kinds or [k_ for k_ in KINDS if 'hop' in KINDS[k_]]:
        Ls = stride_of(kind, U, 'hop')
        st = R(kind, 'stand')
        prev, worst, off, rise, jump, prevj, low = None, 0.0, 0.0, 0.0, 0.0, None, 0.0
        for i in range(n + 1):
            d = Ls * i / n
            g = R(kind, 'stand', d, 'hop')
            world = [(d + f['ground'][0], f['ground'][1], f['stance']) for f in g['feet']]
            low = max([low] + [abs(f['ground'][1]) for f in g['feet'] if f['stance']])
            if prev:
                worst = max([worst] + [abs(a[0] - b[0]) for a, b in zip(prev, world) if a[2] and b[2]])
            prev = world
            if not any(f['stance'] for f in g['feet']):
                off = max(off, min(-f['ground'][1] for f in g['feet']))
            rise = max(rise, st['hip'][1] - g['hip'][1])
            if i % (n // 12) == 0:
                pts = [f['joint'] for f in g['feet']] + [f['ankle'] for f in g['feet']] + [g['head'], g['hip'], g['sh'], g['tail'][-1]]
                if prevj:
                    jump = max(jump, max(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(prevj, pts)))
                prevj = pts
        a, b = R(kind, 'stand', 0.0, 'hop'), R(kind, 'stand', Ls, 'hop')
        gap = max([math.hypot(f['ankle'][0] - h['ankle'][0], f['ankle'][1] - h['ankle'][1]) for f, h in zip(a['feet'], b['feet'])] +
                  [math.hypot(a[n_][0] - b[n_][0], a[n_][1] - b[n_][1]) for n_ in ('head', 'hip', 'sh')])
        e_ = R(kind, 'stand', 0.45 * Ls, 'hop', settle=1.0)
        halt = max([math.hypot(f['ankle'][0] - h['ankle'][0], f['ankle'][1] - h['ankle'][1]) for f, h in zip(st['feet'], e_['feet'])] +
                   [math.hypot(st[n_][0] - e_[n_][0], st[n_][1] - e_[n_][1]) for n_ in ('head', 'hip', 'sh')])
        if worst > 0.5:
            bad.append(f'{kind} hop: a planted foot slides {worst:.2f} of 300')
        if low > 0.5:
            bad.append(f'{kind} hop: a planted foot is {low:.2f} of 300 off the ground (a leg too short)')
        if gap > 0.5:
            bad.append(f'{kind} hop: the cycle does not loop ({gap:.2f} of 300)')
        if off < 0.05 * U or rise < 0.1 * U:
            bad.append(f'{kind} hop: it never leaves the ground (feet up {off / U:.2f}, hips up {rise / U:.2f} of its height)')
        if jump > 0.3 * U:
            bad.append(f'{kind} hop: a joint jumps {jump / U:.2f} of its height between frames')
        if halt > 0.5:
            bad.append(f'{kind} hop: a hop that settles does not end in the stand ({halt:.2f} of 300)')
        if verbose:
            print(f'  {kind:8s} hop: stride {Ls:.0f} of 300, worst slide {worst:.3f}, loop gap {gap:.3f}, in the air with every foot '
                  f'{off / U:.2f} up and the hips {rise / U:.2f} up, a joint moves {jump / U:.2f} a frame at most, halt {halt:.3f}')
    return bad


def upright_report(kinds=None, rig_=None, draw=None, step=3.0, size=90.0, verbose=False):
    """an upright bird: in the waddle a planted foot does not slide, the cycle loops, the body rolls over the foot that
    carries it (never away from it) and a waddle that settles ends in the stand; turned all the way round, and its head
    turned on its body from -180 to 180 degrees, the picture never jumps between neighbours and no point jumps.
    Returns failures (empty = pass). rig_, draw: the self-test passes broken ones."""
    import cairo
    import numpy as np
    R, D = rig_ or upright_rig, draw or upright
    bad = []
    for kind in kinds or UPRIGHT:
        Ls = upright_stride(kind, U)
        prev, worst, wrong = None, 0.0, 0.0
        for i in range(241):
            d = Ls * i / 240
            g = R(kind, d)
            world = [(d + f['f'], f['stance']) for f in g['feet']]
            if prev:
                worst = max([worst] + [abs(a[0] - b[0]) for a, b in zip(prev, world) if a[1] and b[1]])
            prev = world
            st_ = [f for f in g['feet'] if f['stance']]
            if len(st_) == 1:                                     # one foot carries it: the body leans over that foot
                wrong = max(wrong, -g['roll'] * (1 if st_[0]['w'] > 0 else -1))
        a, b = R(kind, 0.0), R(kind, Ls)
        gap = max([abs(f['f'] - h['f']) + abs(f['lift'] - h['lift']) for f, h in zip(a['feet'], b['feet'])] + [abs(a['roll'] - b['roll']) * U])
        e_ = R(kind, 0.37 * Ls, settle=1.0)
        halt = max([abs(f['f']) + abs(f['lift']) for f in e_['feet']] + [abs(e_['roll']) * U, abs(e_['wob']) * U])
        if worst > 0.5:
            bad.append(f'{kind} waddle: a planted foot slides {worst:.2f} of 300')
        if gap > 0.5:
            bad.append(f'{kind} waddle: the cycle does not loop ({gap:.2f})')
        if wrong > 0.01:
            bad.append(f'{kind} waddle: the body rolls away from the foot that carries it ({wrong:.3f} rad)')
        if halt > 0.5:
            bad.append(f'{kind} waddle: a waddle that settles does not end in the stand ({halt:.2f})')
        W_, H_ = int(size * 2.4), int(size * 1.6)
        for what in ('yaw', 'turn'):
            diffs, moves, prev_img, prev_pts = [], [], None, None
            n = int(round(360 / step))
            for i in range(n + 1):
                a_ = -180.0 + i * step
                s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_); ctx = cairo.Context(s_)
                ctx.set_source_rgb(1, 1, 1); ctx.paint()
                kw = dict(yaw=a_) if what == 'yaw' else dict(yaw=90.0, turn=a_)
                g = D(ctx, W_ / 2, H_ - size * 0.25, size, kind, pitch=10.0, shadow=False, **kw)
                img = np.frombuffer(s_.get_data(), dtype=np.uint8).astype(np.int16).reshape(H_, W_, 4)[:, :, :3]
                pts = [g['screen'][n_] for n_ in ('head', 'beak', 'crown', 'belly')]
                if prev_img is not None:
                    diffs.append(float(np.abs(img - prev_img).mean()))
                    moves.append(max(math.hypot(u[0] - v[0], u[1] - v[1]) for u, v in zip(prev_pts, pts)))
                prev_img, prev_pts = img, pts
            reach = 1.3 * size * math.radians(step) * 1.3
            for i in _spikes(diffs, floor=0.4):                  # a change under 0.4 of 255 on average is not seen
                bad.append(f'{kind} {what}: the picture jumps at {-180 + (i + 1) * step:g} degrees ({diffs[i]:.2f} against a median of {sorted(diffs)[len(diffs) // 2]:.2f})')
            if max(moves) > reach:
                bad.append(f'{kind} {what}: a point jumps {max(moves):.1f} px in one step (a turn carries it {reach:.1f} at most)')
            if verbose:
                print(f'  {kind:8s} {what}: {n} steps of {step:g} degrees, picture change median {sorted(diffs)[len(diffs) // 2]:.2f}, worst {max(diffs):.2f}; points move {max(moves):.1f} px at most (limit {reach:.1f})')
        if verbose:
            print(f'  {kind:8s} waddle: stride {Ls:.0f} of 300, worst slide {worst:.3f}, loop gap {gap:.3f}, rolls over the carrying foot, halt {halt:.3f}')
    return bad


def wattle_report(wattle=None, n=96):
    """a hen's wattle follows through: it swings later than the head's thrust, and loops with the walk. Returns
    failures (empty = pass). wattle: a function bird rig -> its swing (the self-test passes one that does not lag)."""
    bad = []
    Ls = bird_stride('chicken', U)
    gs = [bird_rig('chicken', Ls * i / n) for i in range(n)]
    th = [g_['thrust'] for g_ in gs]
    vel = [-(th[(i + 1) % n] - th[i - 1]) for i in range(n)]    # the head going forward swings it back
    ws = [(wattle or (lambda g_: g_['wattle']))(g_) for g_ in gs]
    (p0, a0), (p1, a1) = _phase(vel, 2), _phase(ws, 2)
    lag = (p1 - p0) % TAU
    if not (0.15 < lag < math.pi) or a1 < 0.05:
        bad.append(f'chicken: the wattle does not swing after the head (it lags {math.degrees(lag):.0f} degrees, swings {a1:.2f})')
    if abs(bird_rig('chicken', 0.0)['wattle'] - bird_rig('chicken', Ls)['wattle']) > 1e-6:
        bad.append('chicken: the wattle does not loop with the walk')
    return bad


def look_report(kinds=None, share=None):
    """a look at a point: the nose points at it (within what the neck and head can do), the neck does its part, and
    a point that moves a little moves the head a little. Returns failures (empty = pass)."""
    bad = []
    for kind in kinds or KINDS:
        p = KINDS[kind]
        base = rig(kind)
        hx, hy = base['head']
        prev = None
        for i in range(-10, 21):
            a = i * 0.05                                          # points on an arc ahead of the head, from below to above
            tx, ty = hx + 260 * math.cos(a), hy - 260 * math.sin(a)
            g = rig(kind, look=(tx, ty))
            nose = -g['a_head']
            want = math.atan2(-(ty - g['head'][1]), tx - g['head'][0])
            dn, dh = g['a_neck'] - base['a_neck'], g['a_head'] - base['a_head']
            if abs(dh) < 0.94 and abs(nose - want) > 0.07:
                bad.append(f'{kind}: the nose misses the point it looks at by {math.degrees(abs(nose - want)):.0f} degrees'); break
            total = want + base['a_head']
            if abs(total) > 0.3 and -0.49 < dn < 0.41 and not (0.2 < dn / total < 0.6):
                bad.append(f'{kind}: the neck does {dn / total:.2f} of the look, not its share'); break
            if prev and (abs(g['a_neck'] - prev[0]) > 0.05 or abs(g['a_head'] - prev[1]) > 0.09):
                bad.append(f'{kind}: the head jumps while the point it looks at moves a little'); break
            prev = (g['a_neck'], g['a_head'])
    return bad


def back_report(kinds=None, size=200.0, verbose=False):
    """the back of the head and the back of the body are drawn, not left plain. Seen straight from behind (yaw -90,
    pitch 10): a maned kind shows its mane down the crest, a lion its ruff over the head (no face-coloured disc that
    reads as a face), a fox the dark backs of its ears, a patched coat its patches on the rump, and tabby stripes run
    over the back from flank to flank (they piled up into one dark slab on the near side). Needs a style loaded.
    Returns failures (empty = pass)."""
    import cairo
    import numpy as np
    bad = []
    s = look.S()
    W_, H_ = int(size * 3.2), int(size * 2.4)
    lum = lambda a: a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11
    yy, xx = np.mgrid[0:H_, 0:W_]
    for kind in kinds or KINDS:
        p = KINDS[kind]
        mk = ('stripes',) if kind == 'cat' else ()
        if not (p.get('ruff') or p.get('mane') or p.get('dark_legs') or p.get('patches') or mk):
            continue
        sf_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_); ctx = cairo.Context(sf_)
        ctx.set_source_rgb(1, 1, 1); ctx.paint()
        g = animal(ctx, W_ / 2, H_ - size * 0.3, size, kind, yaw=-90.0, pitch=10.0, t=0.6, seed=1, shadow=False, markings=mk)
        sf_.flush()
        img = np.frombuffer(sf_.get_data(), dtype=np.uint8).reshape(H_, W_, 4)[:, :, 2::-1].astype(float) / 255
        coat = s.col(p['coat'])
        if sum(coat[:3]) / 3 > 0.93:
            coat = C.mixc(coat, s.col('muted'), 0.1)
        head_col = C.mixc(s.col(p['skin']), coat, 0.12) if p.get('skin') else coat
        L0 = lum(np.array(coat[:3]))
        hr = p['head'] * size
        dark = lambda m: float((lum(img[m]) < L0 * 0.6).mean()) if m.any() else 0.0
        notes = []
        if p.get('ruff'):
            hx, hy = anchor(g, 'head')
            disc = np.hypot(xx - hx, yy - hy) < hr * 0.8
            face = float((np.abs(img[disc] - np.array(head_col[:3])).max(axis=1) < 0.04).mean())
            notes.append(f'face colour on {face:.0%} of the head')
            if face > 0.15:
                bad.append(f'{kind} from behind: {face:.0%} of the head is the face colour (a disc that reads as a face; the ruff should cover it)')
        if p.get('mane'):
            cx, cy = anchor(g, 'collar')
            m_ = dark((np.abs(xx - cx) < size * 0.05) & (np.abs(yy - cy) < size * 0.12))
            notes.append(f'mane on {m_:.0%} of the crest')
            if m_ < 0.2:
                bad.append(f'{kind} from behind: no mane down the crest ({m_:.0%} of it)')
        if p.get('dark_legs'):
            cx, cy = anchor(g, 'crown')
            m_ = dark((np.abs(xx - cx) < hr * 1.2) & (yy < cy + hr * 0.2) & (yy > cy - hr * 2.0) & (lum(img) < 0.97))
            notes.append(f'dark ear backs on {m_:.0%} of the ears')
            if m_ < 0.3:
                bad.append(f'{kind} from behind: the backs of the ears are not dark ({m_:.0%})')
        if p.get('patches'):
            cx, cy = anchor(g, 'rump')
            m_ = dark((np.abs(xx - cx) < size * 0.2) & (yy > cy) & (yy < cy + size * 0.45) & (lum(img) < 0.97))
            notes.append(f'patches on {m_:.0%} of the rump')
            if m_ < 0.08:
                bad.append(f'{kind} from behind: no patches on the rump ({m_:.0%} of it)')
        if mk:
            bx, by = anchor(g, 'back')
            band = (np.abs(yy - (by + size * 0.12)) < size * 0.05)
            span = lambda m: (xx[m].max() - xx[m].min()) if m.any() else 0.0
            sp_ = span(band & (lum(img) < L0 * 0.75)) / max(span(band & (lum(img) < 0.97)), 1e-6)
            notes.append(f'stripes span {sp_:.0%} of the back')
            if sp_ < 0.6:
                bad.append(f'{kind} from behind: the stripes cover {sp_:.0%} of the back\'s width (they should run flank to flank)')
        if verbose:
            print(f'  {kind:8s} from behind: ' + ', '.join(notes))
    return bad


def _edge_gap(draw, pt, box=90):
    """how far a screen point is from the edge of what `draw(ctx)` paints, in px (negative: that deep inside it)"""
    import cairo
    import numpy as np
    n = 2 * box + 1
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n); c = cairo.Context(s_)
    c.translate(box + 0.5 - pt[0], box + 0.5 - pt[1])
    draw(c)
    a = np.frombuffer(s_.get_data(), dtype=np.uint8).reshape(n, n, 4)[:, :, 3] > 127
    yy, xx = np.mgrid[0:n, 0:n]
    d = np.hypot(xx - box, yy - box)
    if a[box, box]:
        return -float(d[~a].min()) if (~a).any() else -float(box)
    return float(d[a].min()) if a.any() else float(box)


def contact_report(what=('pet', 'feed', 'sniff', 'land', 'fetch'), nudge=(0.0, 0.0), verbose=False):
    """contact points really meet. A hand that pets or feeds lies on its point (under 1 px beyond the palm's own
    thickness) and on the edge of the animal as drawn, not in the air and not sunk into it, and the person does not
    stand in the animal; two noses touch; a perch is on the back's edge; in a game of fetch the ball never jumps, the
    mouth is on it when it is taken, and the animal covers exactly the ground it moves over. Needs a style loaded.
    nudge: px every measured hand is moved by (the self-test: a hand beside its point must fail). Returns failures."""
    import cairo
    bad = []
    dry = lambda: cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
    keep = C.LOG, C.FOCUS
    C.LOG = C.FOCUS = None
    try:
        for fn, kind, size, kw in (('pet', 'dog', 110, dict(where='head')), ('pet', 'dog', 110, dict(where='back')), ('pet', 'horse', 210, dict(where='head')),
                                   ('pet', 'cow', 190, dict(where='back', flip=True)), ('pet', 'cat', 70, dict(where='head', height=300, flip=True)),
                                   ('pet', 'sheep', 100, dict(where='head')), ('pet', 'lion', 160, dict(where='head', flip=True)),
                                   ('feed', 'horse', 210, {}), ('feed', 'dog', 110, dict(flip=True)), ('feed', 'goat', 120, {}),
                                   ('feed', 'giraffe', 300, {}), ('feed', 'cow', 190, dict(flip=True)), ('feed', 'pig', 100, {})):
            if fn not in what:
                continue
            worst, lo, hi = 0.0, 1e9, -1e9
            for u in (0.7, 0.85, 1.0):
                for t in (0.0, 0.7, 1.9):
                    res = (pet if fn == 'pet' else feed)(dry(), 400.0, 500.0, size, kind, u=u, t=t, **kw)
                    hand = (res['hand'][0] + nudge[0], res['hand'][1] + nudge[1])
                    worst = max(worst, math.hypot(hand[0] - res['on'][0], hand[1] - res['on'][1]) - res['pad'])
                    e = _edge_gap(res['redraw'], hand)
                    lo, hi = min(lo, e), max(hi, e)
                    g, pr = res['animal'], res['person']
                    fl = -1 if g['flip'] else 1
                    if kw.get('where') != 'back' and min(fl * (pr.screen('toe' + s_)[0] - anchor(g, 'nose')[0]) for s_ in 'RL') < 0:
                        bad.append(f'{fn} {kind}: the person stands in the animal')
            pad = res['pad']
            if worst > 1.0:
                bad.append(f'{fn} {kind} {kw.get("where", "")}: the hand is {worst:.1f} px from the {res["name"]} it should lie on')
            if hi > pad + 2.0:
                bad.append(f'{fn} {kind} {kw.get("where", "")}: the hand floats {hi:.1f} px off the animal (the palm is {pad:.1f} px thick)')
            if lo < (-pad - 1.5 if fn == 'pet' else -2.0):
                bad.append(f'{fn} {kind} {kw.get("where", "")}: the hand is sunk {-lo:.1f} px into the animal')
            if verbose:
                print(f'  {fn:5s} {kind:7s} {kw.get("where", ""):5s} hand to {res["name"]}: {max(worst, 0.0):.2f} px beyond the palm; the palm is {lo:.1f} to {hi:.1f} px from the drawn edge (its half thickness {pad:.1f})')
        if 'sniff' in what:
            for a, b, wh in ((dict(kind='dog', size=110), dict(kind='dog', size=95), 'nose'), (dict(kind='dog', size=110), dict(kind='cat', size=60), 'nose'),
                             (dict(kind='horse', size=190), dict(kind='goat', size=95), 'nose'), (dict(kind='cow', size=170), dict(kind='pig', size=80), 'nose'),
                             (dict(kind='dog', size=110), dict(kind='dog', size=100), 'tail'), (dict(kind='cat', size=70), dict(kind='cat', size=62), 'tail')):
                worst, edge = 0.0, 0.0
                for t in (0.0, 0.8, 1.7):
                    res = sniff(dry(), 400.0, 500.0, a, b, u=1.0, t=t, where=wh)
                    nose = (res['hand'][0] + nudge[0], res['hand'][1] + nudge[1])
                    worst = max(worst, math.hypot(nose[0] - res['on'][0], nose[1] - res['on'][1]))
                    edge = max(edge, abs(_edge_gap(res['redraw'][0], res['on'])), abs(_edge_gap(res['redraw'][1], nose)))
                if worst > 1.0:
                    bad.append(f'sniff {a["kind"]} and {b["kind"]} ({wh}): the nose is {worst:.1f} px from the point it touches')
                if edge > 2.5:
                    bad.append(f'sniff {a["kind"]} and {b["kind"]} ({wh}): a point that should touch is {edge:.1f} px from the edge of its animal')
                if verbose:
                    print(f'  sniff {a["kind"]} and {b["kind"]} ({wh}): {worst:.2f} px apart, each point within {edge:.1f} px of its drawn edge')
        if 'land' in what:
            for kind, size, kw in (('cow', 150, dict(pose='eat')), ('horse', 200, {}), ('dog', 110, dict(dist=40.0)), ('sheep', 100, dict(flip=True)),
                                   ('cow', 150, dict(yaw=35.0, pitch=10.0)), ('horse', 200, dict(yaw=-40.0, pitch=10.0))):
                g = measure(400.0, 500.0, size, kind, t=0.4, **kw)
                res = land_on(dry(), g, 2.0, 0.0, 1.2)
                pt = (res['bird'][0] + nudge[0], res['bird'][1] + nudge[1])
                e = _edge_gap(lambda c: animal(c, 400.0, 500.0, size, kind, t=0.4, **kw), pt)
                if abs(e) > 2.5 or res['gap'] is None:
                    bad.append(f'land on {kind} {kw}: the bird\'s feet are {e:.1f} px from the edge of the back')
                if verbose:
                    print(f'  land  {kind:6s} {str(kw):28s} the feet are {e:.1f} px from the drawn edge of the back')
        if 'fetch' in what:
            for flip in (False, True):
                size, y = 90.0, 500.0
                end = fetch(dry(), 300.0, y, size, 0.0, flip=flip)
                times = [i / 30 for i in range(int(end['end'] * 30) + 1)] + [end['grab']]
                prev, jump, slide, grab, move = None, 0.0, 0.0, None, 0.0
                for t in sorted(times):
                    r = fetch(dry(), 300.0, y, size, t, flip=flip)
                    toy = r['toy']
                    if r['held'] == 'ground' and abs(toy[1] - (y - r['ball'])) > 0.01:
                        bad.append('fetch: the ball does not lie on the ground')
                    if r['gap'] is not None and abs(t - end['grab']) < 1e-9:
                        grab = r['gap']
                    if prev:
                        jump = max(jump, math.hypot(toy[0] - prev[0][0], toy[1] - prev[0][1]))
                        move = max(move, math.hypot(anchor(r['dog'], 'back')[0] - prev[3][0], anchor(r['dog'], 'back')[1] - prev[3][1]))
                        if r['phase'] == prev[1]:
                            slide = max(slide, abs(abs(r['at'][0] - prev[2][0]) - abs(r['at'][1] - prev[2][1])))
                    prev = (toy, r['phase'], r['at'], anchor(r['dog'], 'back'))
                for name, tt in end['times'].items():            # the ball changes hands without a jump: a thousandth of a second apart, it is in the same place
                    q0, q1 = fetch(dry(), 300.0, y, size, tt - 5e-4, flip=flip), fetch(dry(), 300.0, y, size, tt + 5e-4, flip=flip)
                    step = math.hypot(q1['toy'][0] + (nudge[0] if q1['held'] == 'mouth' else 0.0) - q0['toy'][0], q1['toy'][1] + (nudge[1] if q1['held'] == 'mouth' else 0.0) - q0['toy'][1])
                    if step > 1.0:
                        bad.append(f'fetch: the ball jumps {step:.1f} px at the {name} (from {q0["held"]} to {q1["held"]})')
                if jump > 0.6 * size:
                    bad.append(f'fetch: the ball moves {jump:.1f} px in one frame')
                grab = None if grab is None else grab + math.hypot(*nudge)
                if grab is None or grab > 1.5:
                    bad.append(f'fetch: the mouth is {grab if grab is None else round(grab, 1)} px from the ball when it takes it')
                if slide > 0.01:
                    bad.append(f'fetch: the animal moves {slide:.2f} px more or less than the ground it covers (its feet slide)')
                if move > 0.35 * size:
                    bad.append(f'fetch: the animal jumps {move:.1f} px in one frame')
                if verbose:
                    print(f'  fetch{" flipped" if flip else ""}: {end["end"]:.1f} s; the ball moves {jump:.1f} px a frame at most, the mouth takes it {grab:.2g} px from its middle; '
                          f'ground covered and distance moved differ by {slide:.3f} px at most')
    finally:
        C.LOG, C.FOCUS = keep
    return bad


def selftest():
    """every check of this module is shown a broken case and must refuse it. Returns failures (empty = pass)."""
    bad = []
    if not view_report(('dog',), yaws=(45.0,), advance=lambda d, yw, pt: (d, 0.0)):
        bad.append('selftest: the view check passed an animal moved without its yaw (its feet slide)')
    if not order_report(('dog',), order=lambda g, yw: leg_order(g, yw)[::-1]):
        bad.append('selftest: the order check passed legs drawn near to far')
    if _spikes([1.0, 1.1, 0.9, 1.0, 4.0, 1.0, 1.05]) != [4] or _spikes([1.0, 1.2, 0.8, 1.1, 0.9]):
        bad.append('selftest: the pop detector does not single out the one jump of a series')
    if not follow_report(('dog',), tail=lambda g: [g['tail'][0]] + [(g['tail'][0][0] + (g['tail'][-1][0] - g['tail'][0][0]) * j / 6,
                                                                 g['tail'][0][1] + (g['tail'][-1][1] - g['tail'][0][1]) * j / 6) for j in range(1, 7)]):
        bad.append('selftest: the follow-through check passed a tail that swings as one rigid rod')
    global _NECK_SHARE
    keep, _NECK_SHARE = _NECK_SHARE, 0.0
    try:
        if not look_report(('dog',)):
            bad.append('selftest: the look check passed a neck that takes no part')
    finally:
        _NECK_SHARE = keep
    disc = lambda c: (c.arc(0.0, 0.0, 20.0, 0, TAU), c.fill())
    if abs(_edge_gap(disc, (0.0, 0.0)) + 20) > 1.5 or abs(_edge_gap(disc, (30.0, 0.0)) - 10) > 1.5:
        bad.append('selftest: the edge meter does not measure a disc')
    for part in ('pet', 'feed', 'sniff', 'land', 'fetch'):
        if not contact_report((part,), nudge=(0.0, -14.0)):
            bad.append(f'selftest: the contact check passed a {part} that misses by 14 px')
    def sliding(kind, pose='stand', dist=None, gait='walk', **kw):
        g = rig(kind, pose, dist, gait, **kw)
        for f in g['feet']:
            if f['stance'] and dist:
                f['ground'] = (f['ground'][0] + dist * 0.5, f['ground'][1])
        return g
    if not any('slides' in f for f in hop_report(('rabbit',), rig_=sliding)):
        bad.append('selftest: the hop check passed planted feet that slide')
    keep = HOP['body']
    HOP['body'] = tuple((k_[0], 0.0, 0.0, 0.0, 0.0) for k_ in keep)
    try:
        if not any('leaves the ground' in f for f in hop_report(('rabbit',))):
            bad.append('selftest: the hop check passed a hop whose body never leaves the ground')
    finally:
        HOP['body'] = keep
    if not follow_report(('elephant',), trunk=lambda g: [g['trunk'][0]] + [(g['trunk'][0][0] + (g['trunk'][-1][0] - g['trunk'][0][0]) * j / 10,
                                                                           g['trunk'][0][1] + (g['trunk'][-1][1] - g['trunk'][0][1]) * j / 10) for j in range(1, 11)]):
        bad.append('selftest: the follow-through check passed a trunk that swings as one rigid rod')
    def leans_out(kind, dist=None, settle=0.0):
        g = upright_rig(kind, dist, settle)
        g['roll'] = -g['roll']
        return g
    if not any('rolls away' in f for f in upright_report(('penguin',), rig_=leans_out, step=30.0)):
        bad.append('selftest: the upright check passed a penguin that leans away from the foot that carries it')
    def snaps(ctx, x, y, size, kind, turn=0.0, **kw):
        return upright(ctx, x, y, size, kind, turn=(0.0 if abs(turn) < 100 else 180.0) if turn else 0.0, **kw)
    if not any('turn' in f and 'jumps' in f for f in upright_report(('owl',), draw=snaps)):
        bad.append('selftest: the upright check passed an owl whose head snaps round')
    if not wattle_report(wattle=lambda g_: -g_['wattle']):
        bad.append('selftest: the wattle check passed a wattle that swings ahead of the head')
    def toes_slide(jump=None, reach=660.0, height=270.0, t=0.0):
        g = frog_rig(jump, reach, height, t)
        if g['hind_stance'] and jump:
            g['toe'] = (g['toe'][0] + jump * 200.0, g['toe'][1])
        return g
    def bumpy(jump=None, reach=660.0, height=270.0, t=0.0):
        g = frog_rig(jump, reach, height, t)
        if jump is not None and _JUMP['fly'][0] < jump < _JUMP['fly'][1]:
            g['c'] = (g['c'][0], g['c'][1] - 12.0 * math.sin(math.pi * (jump - 0.3) / 0.42 * 3))
        return g
    for broken, what in ((toes_slide, 'slides'), (bumpy, 'parabola')):
        if not any(what in f for f in frog_report(rig_=broken)):
            bad.append(f'selftest: the frog check passed a broken jump ({what})')
    global _BACK
    keep, _BACK = _BACK, False
    try:
        fails = back_report()
        for kind in ('cat', 'horse', 'cow', 'fox', 'lion'):
            if not any(f.startswith(kind + ' ') for f in fails):
                bad.append(f'selftest: the back check passed a plain back of the {kind} (round 1\'s drawing)')
    finally:
        _BACK = keep
    global _traced
    keep_t, _traced = _traced, (lambda: False)
    try:
        if len(trace_report(('linocut', 'marker-whiteboard'))) < 2:
            bad.append('selftest: the trace check passed eyes drawn the old way, which print as blots')
    finally:
        _traced = keep_t
    for kw, what in ((dict(nudge=3.0), ('surface', 'flank', 'length')), (dict(drift=0.8), ('slides',)), (dict(what=('rub',), weave=False), ('behind that leg',))):
        fails = meet_report(**kw)
        for w in what:
            if not any(w in f for f in fails):
                bad.append(f'selftest: the meeting check passed a broken case ({", ".join(f"{k}={v}" for k, v in kw.items())}: {w})')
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
    # a hen: a round body, a fan of tail feathers held up, a comb, and a wattle that swings after the head's thrust
    'chicken': dict(body=(104, 80, -0.2), cy=-150, head=(78, -252, 38), beak=(30, 13), leg=78, hip=(-6, -78), tail=(112, 46, 0.3),
                    wing=(104, 64), span=170, coat='paper', belly=False, stride=0.42, toe=34, comb=True, fan=True),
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
    def thr(c_):
        u = (2 * c_) % 1.0
        return (C.inout(C.lin(u, 0.55, 1.0)) - u) * Ls * 0.5 * 0.55
    thrust = thr(cyc) if dist is not None else 0.0
    # the wattle hangs from the chin and swings after the head: back as it thrusts, forward as it stops (radians, + forward)
    wattle = C.clamp(-(thr(cyc - 0.05) - thr(cyc - 0.1)) / (Ls * 0.1), -1.0, 1.0) * 0.55 if dist is not None else 0.0
    return dict(feet=feet, stride=Ls, hip=hip, thrust=thrust, drop=drop, wattle=wattle)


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
    if p.get('fan'):                                              # a fan of tail feathers, the back ones darker
        for j_, (da_, lk_) in enumerate(((0.55, 0.8), (0.25, 0.95), (-0.05, 1.0))):
            look.block(ctx, lambda: _leaf(ctx, tail_base, ta_now + da_ + 0.04 * j_ * math.sin(t * 2.1 + seed + j_), tl * lk_, tw * 0.75, False),
                       C.shade(wingc, -0.12 * (2 - j_)), shadow=False)
    else:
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
    combc = C.mixc(C.shade(beakc, -0.3), s.col('primary'), 0.12)
    look.block(ctx, body_path, coat, shadow=not fly)
    if p.get('comb'):                                             # the comb: three rounded points along the crown; the wattle under the beak, swinging after the head
        def comb():
            for j_, (u_, r_) in enumerate(((0.42, 0.3), (0.02, 0.38), (-0.4, 0.32))):
                ctx.new_sub_path(); ctx.arc(hx + hr * u_, hy - hr * (1.02 - 0.25 * u_ * u_) - r_ * hr * 0.35, r_ * hr, 0, TAU)
            ctx.new_sub_path(); C.oval(ctx, hx + hr * 0.02, hy - hr * 0.86, hr * 0.62, hr * 0.22)
        look.block(ctx, comb, combc, shadow=False)
        wa_ = math.pi - 0.1 + g['wattle']
        look.block(ctx, lambda: _leaf(ctx, (hx + hr * 0.7, hy + hr * 0.5), wa_, hr * 0.85, hr * 0.5, False), combc, shadow=False)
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


# ---------------------------------------------------------------- upright birds: a penguin that waddles, an owl that turns its head
# rig units: the standing bird is 300 tall, ground at 0. body: (y of its middle, radius across, half height); head:
# (y of its middle, radius); +f is where it faces, +w its side toward the camera at yaw 0. A mark on the body or the
# face is a patch of its surface: it turns with it and goes out of sight past its edge.
UPRIGHT = {
    'penguin': dict(body=(-128, 74, 122), head=(-244, 50), beak=(36, 17), coat='ink', belly='paper', feet='accent', beakc='accent',
                    flipper=(116, 30), tail=(34, 26), stride=0.22, foot=(36, 15), apart=30, roll=0.12, wob=0.07, eye=0.13),
    'owl': dict(body=(-112, 80, 106), head=(-236, 68), beak=(22, 13), coat='accent', tone=-0.38, belly='paper', feet='accent', beakc='muted',
                wing=(132, 54), tail=(44, 34), stride=0.2, foot=(22, 12), apart=26, roll=0.05, wob=0.03, eye=0.23, disc=True, tufts=True),
}


def upright_stride(kind, size):
    """px of ground one waddle cycle of this upright bird covers at this size"""
    return UPRIGHT[kind]['stride'] * size


def upright_rig(kind='penguin', dist=None, settle=0.0):
    """the feet and the body of an upright bird in rig units: each foot planted or swinging, and how far the body
    rolls over the foot that carries it (radians, + toward its near side) and twists (the waddle)"""
    p = UPRIGHT[kind]
    Ls = upright_stride(kind, U)
    cyc = dist / Ls if dist is not None else 0.0
    live = (1 - C.inout(C.clamp(settle))) if dist is not None else 0.0
    beta, feet = 0.6, []
    for i in range(2):
        w = p['apart'] * (1 if i == 0 else -1)
        f, lift, stance = 0.0, 0.0, True
        if dist is not None:
            ph = (cyc + 0.5 * i) % 1.0
            if ph < beta:
                f = beta * Ls / 2 - ph * Ls
            else:
                u = (ph - beta) / (1 - beta)
                f = -beta * Ls / 2 + beta * Ls * C.inout(u); lift = -0.035 * U * math.sin(math.pi * u) ** 2; stance = False
            if settle > 0:                                      # it stops: each foot steps to where it stands
                u = C.lin(settle, 0.05, 0.55) if i == 0 else C.lin(settle, 0.45, 0.95)
                f, lift = C.mix(f, 0.0, C.inout(u)), C.mix(lift, 0.0, C.inout(u)) - (0.02 * U * math.sin(math.pi * u) ** 2 if abs(f) > 2 else 0.0)
                stance = lift > -0.5
        feet.append(dict(f=f, w=w, lift=lift, stance=stance, far=i == 1))
    # the weight goes over the foot that carries it: foot 0 alone on the ground from 0.1 to 0.5 of the cycle
    roll = p['roll'] * math.sin(TAU * (cyc - 0.05)) * live
    wob = p['wob'] * math.sin(TAU * (cyc - 0.05) + 0.6) * live
    flap = math.sin(TAU * (cyc - 0.05) - 0.5) * live             # the flippers swing out for balance, a little after the roll
    return dict(kind=kind, p=p, feet=feet, roll=roll, wob=wob, flap=flap, stride=Ls, pivot=p['apart'] * math.sin(TAU * (cyc - 0.05)) * live)


def _egg(ctx, c0, up, rx, ry, k=0.1):
    """an egg round its middle c0 along the unit vector `up` (screen), half height ry, radius rx, fuller below"""
    nx, ny = -up[1], up[0]
    ctx.new_sub_path()
    for j in range(49):
        a = TAU * j / 48
        v = math.cos(a)                                           # +1 at the top
        r_ = rx * math.sin(a) * (1 - k * v)
        ctx.line_to(c0[0] + up[0] * ry * v + nx * r_, c0[1] + up[1] * ry * v + ny * r_)
    ctx.close_path()


def upright(ctx, x, y, size, kind='penguin', t=0.0, dist=None, settle=0.0, yaw=0.0, pitch=0.0, turn=0.0, expr='neutral',
            look_at=(0.0, 0.0), flap=None, coat=None, seed=0, shadow=True, tag=None):
    """a bird that stands upright, at any angle: 'penguin' (it waddles: dist= px covered rolls it over the foot that
    carries it; move it by `travel(dist, yaw, pitch)` and the feet stay planted) or 'owl' (turn= degrees its head
    turns on its body, up to 180: past 90 we see the back of its head). x, y: the ground under it; size: its height
    in px; yaw as for `animal` (0 faces right, 90 faces us, -90 goes away). flap 0..1 lifts the flippers / wings.
    Returns the rig with screen points (head, beak, eye, crown, belly, feet)."""
    if size < 1:
        return None
    p = UPRIGHT[kind]
    s = look.S(); k = size / U
    coat = s.col(coat or p['coat'])
    if p.get('tone'):
        coat = C.shade(coat, p['tone'])
    if sum(coat[:3]) / 3 < 0.2:
        coat = C.mixc(coat, s.col('muted'), 0.18)
    dark, light = C.shade(coat, -0.22), C.mixc(coat, s.paper, 0.55)
    belly = C.mixc(s.col(p['belly']), coat, 0.06 if kind == 'penguin' else 0.3)
    footc, beakc = C.shade(s.col(p['feet']), -0.08), s.col(p['beakc'])
    eye, brow, curve, jaw, _, _, _, shut = _expr(expr)
    g = upright_rig(kind, None if dist is None else dist / k, settle)
    th = math.radians(yaw); sp = math.sin(math.radians(pitch))
    thb = th + g['wob']                                           # the body twists a little with the waddle
    roll, piv = g['roll'], g['pivot']
    cy, rx, ry = p['body']
    hy, hr = p['head']
    def R(f, yy, w):                                              # the body rolls about the ground line under the foot that carries it
        dw, cr, sr = w - piv, math.cos(roll), math.sin(roll)
        return f, dw * sr + yy * cr, piv + dw * cr - yy * sr
    def P(f, yy, w, a=None, rolled=True):
        a = thb if a is None else a
        if rolled:
            f, yy, w = R(f, yy, w)
        ca_, sa_ = math.cos(a), math.sin(a)
        return (f * ca_ - w * sa_, yy + (f * sa_ + w * ca_) * sp)
    dep = lambda f, w, a=None: f * math.sin(thb if a is None else a) + w * math.cos(thb if a is None else a)
    ctx.save(); ctx.translate(x, y); ctx.scale(k, k)
    C.log_box(ctx, -rx - 50, -U - 20, 2 * rx + 100, U + 20, tag or kind)
    if shadow:
        C.soft_shadow(ctx, 0, 2, rx * 1.15, 14 + rx * 0.5 * sp, 0.22)
    top, bot = P(0.0, cy - ry, 0.0), P(0.0, cy + ry, 0.0)
    c0 = ((top[0] + bot[0]) / 2, (top[1] + bot[1]) / 2)
    ln_ = math.hypot(top[0] - bot[0], top[1] - bot[1]) or 1.0
    up = ((top[0] - bot[0]) / ln_, (top[1] - bot[1]) / ln_)
    hc = P(0.0, hy, 0.0)
    thf = thb + math.radians(turn)                                # where the face looks
    def H(al, el, rr=1.0):                                        # a point on the head at azimuth al from the face, elevation el
        f_, w_ = hr * rr * math.cos(el) * math.cos(al), hr * rr * math.cos(el) * math.sin(al)
        yy = -hr * rr * math.sin(el)
        cf_, sf_ = math.cos(thf), math.sin(thf)
        return (hc[0] + f_ * cf_ - w_ * sf_, hc[1] + yy + (f_ * sf_ + w_ * cf_) * sp), f_ * sf_ + w_ * cf_
    def body_path():
        _egg(ctx, c0, up, rx, ln_ / 2, 0.12)
        ctx.new_sub_path(); ctx.arc(hc[0], hc[1], hr, 0, TAU); ctx.close_path()
        if kind == 'penguin':                                     # the neck: the head grows out of the body
            _cap(ctx, P(0.0, cy - ry * 0.55, 0.0), hc, rx * 0.72, hr * 0.98)

    def patch(al0, al1, v0, v1, a, n=24):                         # a patch of the body's surface: azimuth al0..al1 from its front, height v0..v1 of ry
        pts = []
        for j in range(n + 1):
            v = C.mix(v0, v1, j / n)
            r_ = rx * math.sqrt(max(0.0, 1 - v * v)) * (1 + 0.12 * v)
            al = C.clamp(a + al0, 0.0, math.pi) - a              # past the edge of the body it runs along the edge
            pts.append(P(r_ * math.cos(al), cy + v * ry, r_ * math.sin(al)))
        for j in range(n + 1):
            v = C.mix(v1, v0, j / n)
            r_ = rx * math.sqrt(max(0.0, 1 - v * v)) * (1 + 0.12 * v)
            al = C.clamp(a + al1, 0.0, math.pi) - a
            pts.append(P(r_ * math.cos(al), cy + v * ry, r_ * math.sin(al)))
        return pts
    a_vis = thb                                                   # a point at azimuth al faces us while thb + al is within 0..pi
    # ---- feet: planted on the ground, not rolled
    def foot(fd):
        fl, fw = p['foot']
        b_ = P(fd['f'] - fl * 0.25, fd['lift'], fd['w'], th, False); e_ = P(fd['f'] + fl * 0.75, fd['lift'], fd['w'], th, False)
        if kind == 'owl':                                         # talons: three toes forward
            for d_ in (-0.5, 0.0, 0.5):
                tip_ = P(fd['f'] + fl * math.cos(d_), fd['lift'], fd['w'] + fl * math.sin(d_), th, False)
                look.block(ctx, lambda: _cap(ctx, b_, tip_, fw * 0.55, fw * 0.4), footc, shadow=False)
        else:
            look.block(ctx, lambda: _cap(ctx, b_, e_, fw * 0.75, fw), footc, shadow=False)
    for fd in sorted(g['feet'], key=lambda fd: dep(fd['f'], fd['w'], th)):
        foot(fd)
    # ---- flippers / wings: hinged at the shoulder, the far one behind the body
    fl_ = p.get('flipper') or p.get('wing')
    lift_ = (0.0 if flap is None else C.clamp(flap)) * 1.2
    def wing(sg):
        sw = 0.18 + 0.22 * max(0.0, sg * g['flap']) + lift_ if kind == 'penguin' else 0.05 + lift_
        base = (-rx * 0.15, cy - ry * 0.42, sg * rx * 0.92)
        ln, wd = fl_
        tip = (base[0] - ln * (0.12 if kind == 'penguin' else 0.4), base[1] + ln * math.cos(sw), sg * (rx * 0.92 + ln * math.sin(sw)))
        if kind == 'owl':                                         # folded over the flank, its tip at the tail
            tip = (base[0] - ln * 0.36, base[1] + ln * 0.85 * math.cos(sw), sg * (rx * 0.82 + ln * math.sin(sw)))
        b2, t2 = P(*base), P(*tip)
        col = C.shade(coat, -0.12) if kind == 'penguin' else C.shade(coat, -0.16)
        look.block(ctx, lambda: _leaf2(ctx, b2, t2, wd, kind == 'penguin'), col, shadow=False)
        if kind == 'owl':                                         # bars across the folded wing
            for j in range(3):
                q0 = C_mid(b2, t2, 0.35 + 0.2 * j)
                _line(ctx, lambda: (ctx.move_to(q0[0] - wd * 0.3, q0[1] - wd * 0.1), ctx.line_to(q0[0] + wd * 0.3, q0[1] + wd * 0.1)), 4.0, C.shade(col, -0.25))
    sides = sorted((1, -1), key=lambda sg: dep(0.0, sg * rx, thb))
    over = C.smooth(C.clamp((dep(0.0, sides[1] * rx, thb) - 0.05 * rx) / (0.3 * rx)))   # the near wing comes over the body as it turns to us
    tail_dep = dep(-rx, 0.0, thb)
    def tail():
        tl, tw = p['tail']
        b2, t2 = P(-rx * 0.7, cy + ry * 0.62, 0.0), P(-rx * 0.7 - tl, cy + ry * 0.62 + tl * 0.7, 0.0)
        look.block(ctx, lambda: _leaf2(ctx, b2, t2, tw, False), dark, shadow=False)
    if tail_dep <= 0:
        tail()
    wing(sides[0])
    if over < 1:
        wing(sides[1])
    # ---- the body and the head: one shape
    look.block(ctx, body_path, coat, shadow=False)
    ctx.save(); ctx.new_path(); body_path(); ctx.clip()
    if kind == 'penguin':                                         # the white front, up to the throat
        ctx.new_path(); _poly_path(ctx, patch(-1.2, 1.2, -0.62, 1.0, a_vis)); C.fill(ctx, belly)
    else:                                                         # the owl's pale breast, streaked
        ctx.new_path(); _poly_path(ctx, patch(-0.95, 0.95, -0.55, 0.95, a_vis)); C.fill(ctx, C.mixc(belly, coat, 0.25))
        ctx.set_line_width(4.5); ctx.set_line_cap(1)
        for j, (al, v) in enumerate(((-0.45, -0.2), (0.0, -0.1), (0.45, -0.2), (-0.25, 0.15), (0.25, 0.15), (-0.5, 0.42), (0.0, 0.45), (0.5, 0.42), (-0.22, 0.68), (0.22, 0.68))):
            if math.sin(thb + al) > 0.15:                         # a small chevron on the side that faces us
                r_ = rx * math.sqrt(1 - v * v) * (1 + 0.12 * v)
                ctx.new_path()
                for dv, da in ((-0.05, -0.09), (0.0, 0.0), (-0.05, 0.09)):
                    ctx.line_to(*P(r_ * math.cos(al + da), cy + (v + dv) * ry, r_ * math.sin(al + da)))
                C.src(ctx, C.shade(coat, -0.2)); ctx.stroke()
    ctx.restore()
    if tail_dep > 0:
        tail()
    # ---- the face, on the head: what turns away goes behind the head's edge
    vis = lambda d: C.smooth(C.clamp(d / (hr * 0.35)))
    marks = {}
    face_dep = math.sin(thf)
    if kind == 'owl':
        ctx.save(); ctx.new_path(); ctx.arc(hc[0], hc[1], hr, 0, TAU); ctx.clip()
        ring = []                                                 # the facial disc: a pale dish ringed with dark
        for j in range(40):
            a_ = TAU * j / 40
            al, el = 1.02 * math.cos(a_), 0.15 + 0.72 * math.sin(a_) * (0.85 if math.sin(a_) < 0 else 1.0)
            q_, d_ = H(al, el)
            if d_ < 0:                                            # past the edge: on the edge
                al = C.clamp(thf + al, 0.0, math.pi) - thf
                q_, d_ = H(al, el)
            ring.append(q_)
        ctx.new_path(); _poly_path(ctx, ring); C.src(ctx, C.shade(coat, -0.2)); ctx.set_line_width(hr * 0.16); ctx.stroke_preserve()
        C.fill(ctx, C.mixc(light, s.paper, 0.35))
        back = C.smooth(C.clamp(-face_dep / 0.5))                 # the back of the head: a dark crown and spotted nape
        if back > 0.01:
            ctx.push_group()
            for j in range(9):
                al = math.pi + (j % 3 - 1) * 0.42 + (0.2 if j // 3 == 1 else 0.0)
                el = 0.55 - 0.32 * (j // 3)
                q_, d_ = H(al, el)
                if d_ > 0:
                    ctx.new_path(); C.oval(ctx, q_[0], q_[1], hr * 0.08 * C.clamp(d_ / hr * 2), hr * 0.07); C.fill(ctx, C.mixc(light, s.paper, 0.3))
            ctx.pop_group_to_source(); ctx.paint_with_alpha(back)
        ctx.restore()
    for sg in (-1, 1):                                            # eyes
        al, el = (0.4 if kind == 'owl' else 0.62) * sg, (0.12 if kind == 'owl' else 0.25)
        q_, d_ = H(al, el)
        v_ = vis(d_)
        if v_ <= 0.02:
            continue
        er = hr * p['eye']
        sx = max(0.15, d_ / hr)
        ctx.save(); ctx.translate(*q_); ctx.scale(sx, 1.0)
        shut_now = shut or faces.blink(t, seed + sg) < 0.35
        if kind == 'owl':
            if shut_now or eye == 'closed':
                _line(ctx, lambda: ctx.arc(0, -er * 0.2, er * 0.9, math.pi * 0.15, math.pi * 0.85), er * 0.22, s.ink)
            else:
                C.circle(ctx, 0, 0, er, C.mixc(beakc, s.ink, 0.2))
                C.circle(ctx, 0, 0, er * 0.86, C.mixc(s.col('accent'), s.paper, 0.15))
                lid = 0.45 if expr == 'sleepy' else 0.0
                C.circle(ctx, look_at[0] * er * 0.25, look_at[1] * er * 0.25, er * (0.48 if eye != 'wide' else 0.36), s.ink)
                C.circle(ctx, er * 0.2, -er * 0.25, er * 0.15, s.paper)
                if lid:
                    look.block(ctx, lambda: (ctx.new_sub_path(), ctx.arc(0, 0, er * 1.02, math.pi, TAU)), C.shade(coat, -0.05), shadow=False, outline=False)
        else:
            C.circle(ctx, 0, 0, er * 1.5, C.mixc(s.paper, coat, 0.1))
            _eye(ctx, (0.0, 0.0), er * 0.75, 'line' if shut_now else eye, None, er * 0.4, s.ink, look_at, t, seed)
        ctx.restore()
        if sg > 0 or 'eye' not in marks:
            marks['eye'] = ctx.user_to_device(*q_)
    bq, bd = H(0.0, -0.1 if kind == 'penguin' else -0.05)       # the beak
    bl, bw = p['beak']
    cf_, sf_ = math.cos(thf), math.sin(thf)
    if kind == 'owl':
        tip_ = (bq[0] + bl * cf_ * 0.6, bq[1] + bl * 1.0 + bl * sf_ * 0.6 * sp)
    else:
        tip_ = (bq[0] + bl * cf_, bq[1] + bl * 0.12 + bl * sf_ * sp)
    if bd > -hr * 0.4:
        def beak():
            _leaf2(ctx, bq, tip_, bw * (0.6 + 0.4 * abs(sf_)), True)
        if bd < 0:                                                # turning away: the head's edge covers it
            ctx.save(); ctx.new_path(); ctx.rectangle(-1e4, -1e4, 2e4, 2e4); ctx.arc_negative(hc[0], hc[1], hr, TAU, 0); ctx.clip()
            look.block(ctx, beak, beakc, shadow=False); ctx.restore()
        else:
            look.block(ctx, beak, beakc, shadow=False)
    if kind == 'owl' and p.get('tufts'):                          # ear tufts: up and out from the crown, seen from every side
        for sg in (-1, 1):
            b_, d_ = H(0.62 * sg, 0.72)
            t_, _ = H(0.95 * sg, 1.25, 1.45)
            if d_ < 0:
                look.block(ctx, lambda: _leaf2(ctx, b_, t_, hr * 0.32, True), C.shade(coat, -0.1), shadow=False)
        for sg in (-1, 1):
            b_, d_ = H(0.62 * sg, 0.72)
            t_, _ = H(0.95 * sg, 1.25, 1.45)
            if d_ >= 0:
                look.block(ctx, lambda: _leaf2(ctx, b_, t_, hr * 0.32, True), C.shade(coat, -0.1), shadow=False)
    if over > 0:
        ctx.push_group(); wing(sides[1]); ctx.pop_group_to_source(); ctx.paint_with_alpha(over)
    marks.update(head=ctx.user_to_device(*hc), beak=ctx.user_to_device(*tip_), crown=ctx.user_to_device(*H(0.0, 1.2)[0]),
                 belly=ctx.user_to_device(*P(rx, cy, 0.0)), feet=[ctx.user_to_device(*P(fd['f'], fd['lift'], fd['w'], th, False)) for fd in g['feet']])
    marks.setdefault('eye', marks['head'])
    ctx.restore()
    inv = ctx.get_matrix(); inv.invert()
    g['screen'] = {n_: (inv.transform_point(*q) if n_ != 'feet' else [inv.transform_point(*q_) for q_ in q]) for n_, q in marks.items()}
    g['view'], g['size'] = (yaw, pitch, turn), size
    return g


# ---------------------------------------------------------------- the frog: it sits, and it jumps
# rig units: the sitting frog is 300 tall to the top of its eyes, ground at 0, facing +x. A jump: it crouches, its
# hind legs push off while the toes stay planted, the body flies one parabola, the hands land first, then the hind
# feet fold under it and it settles where it lands.
FROG = dict(c=(0.0, -112.0), ang=-0.42, rx=150.0, ry=92.0, hip=(-92.0, 30.0), sh=(78.0, 40.0), thigh=108.0, shin=120.0, foot=140.0,
            arm=(62.0, 58.0), hand=(98.0, 0.0), toe=(38.0, 0.0), eye=(70.0, -88.0, 44.0), coat='secondary', spots=True)
_JUMP = dict(crouch=(0.0, 0.18), push=(0.18, 0.3), fly=(0.3, 0.72), hands=0.22, land_h=0.82, settle=(0.82, 1.0))


def _frog_local(q, c, ang):
    """a point of the frog's body frame (x along the body, y down from it) in rig units, for a body at c turned ang"""
    ca, sa = math.cos(ang), math.sin(ang)
    return (c[0] + q[0] * ca - q[1] * sa, c[1] + q[0] * sa + q[1] * ca)


def frog_rig(jump=None, reach=660.0, height=270.0, t=0.0):
    """the frog's skeleton in rig units: body middle and angle, and each limb's joints, through a jump (jump 0..1 of a
    jump `reach` long whose body rises `height` at the top; None = it sits). Feet that are on the ground say so."""
    F, J = FROG, _JUMP
    sit_c, sit_a = F['c'], F['ang']
    u = None if jump is None else C.clamp(jump)
    lx0, lx1 = 40.0, reach - 40.0                               # where the body leaves the push and meets the landing
    fy = sit_c[1] - 40.0                                        # the height of the body's middle at both ends of the flight
    def fly_at(s_):
        return (C.mix(lx0, lx1, s_), fy - 4 * height * s_ * (1 - s_))
    a_launch = math.atan2(-4 * height, lx1 - lx0)               # the body points along its path
    def fly_ang(s_):
        return C.clamp(math.atan2(-4 * height * (1 - 2 * s_), lx1 - lx0), -1.1, 0.9)
    breath = 0.5 + 0.5 * math.sin(t * 3.1)
    if u is None or u <= 0.0:
        c, a = sit_c, sit_a
    elif u < J['crouch'][1]:                                    # down into the crouch, nose up a little more
        k = C.inout(u / J['crouch'][1])
        c, a = (sit_c[0] - 10 * k, sit_c[1] + 22 * k), sit_a - 0.08 * k
    elif u < J['push'][1]:                                      # the push: up and forward, turning to its path
        k = C.inout((u - J['push'][0]) / (J['push'][1] - J['push'][0]))
        p0 = (sit_c[0] - 10, sit_c[1] + 22)
        k2 = k * k * (3 - 2 * k)
        c = (C.mix(p0[0], lx0, k), C.mix(p0[1], fy, k2))
        a = C.mix(sit_a - 0.08, a_launch * 0.9 + fly_ang(0.0) * 0.1, k)
    elif u < J['fly'][1]:                                       # one parabola, at an even speed across
        s_ = (u - J['fly'][0]) / (J['fly'][1] - J['fly'][0])
        c, a = fly_at(s_), C.mix(a_launch * 0.9 + fly_ang(0.0) * 0.1, fly_ang(1.0) * 0.6 + sit_a * 0.4, C.smooth(s_)) if s_ < 1 else fly_ang(1.0)
        a = C.mix(fly_ang(s_), a, 0.55)
    elif u < J['settle'][0]:                                    # it lands on its hands; the body comes down onto them
        k = C.inout((u - J['fly'][1]) / (J['settle'][0] - J['fly'][1]))
        a1 = C.mix(fly_ang(1.0), a_launch * 0.9 + fly_ang(0.0) * 0.1, 0.0)
        a1 = C.mix(fly_ang(1.0), C.mix(a_launch * 0.9 + fly_ang(0.0) * 0.1, fly_ang(1.0) * 0.6 + sit_a * 0.4, 1.0), 0.45)
        c = (C.mix(lx1, reach + sit_c[0] + 8, k), C.mix(fy, sit_c[1] + 26, k))
        a = C.mix(a1, sit_a + 0.12, k)
    else:                                                       # it settles: a little give, then it sits
        k = (u - J['settle'][0]) / (J['settle'][1] - J['settle'][0])
        e = C.inout(k)
        bump = math.sin(math.pi * k) * 0.25
        c = (C.mix(reach + sit_c[0] + 8, reach + sit_c[0], e), C.mix(sit_c[1] + 26, sit_c[1], e) + 6 * bump)
        a = C.mix(sit_a + 0.12, sit_a, e)
    L_ = lambda q: _frog_local(q, c, a)
    hip, sh = L_(F['hip']), L_(F['sh'])
    # the hind legs: toes planted at the start until the push ends, then tucked or trailing in the air, then planted where it lands
    toe0, toe1 = (F['toe'][0], 0.0), (reach + F['toe'][0], 0.0)
    def sit_leg(toe, hip_):
        """a folded hind leg: the foot flat on the ground behind its toes, the knee forward"""
        heel = (toe[0] - F['foot'], toe[1] - 6.0)
        knee, heel2 = _two_bone(hip_, heel, F['thigh'], F['shin'], -1.0)
        return knee, heel2, toe
    def planted_leg(toe, hip_, lift_heel):
        """the toes on the ground, the heel lifting as the leg straightens"""
        hl = lambda ph_: (toe[0] - F['foot'] * math.cos(ph_), toe[1] - F['foot'] * math.sin(ph_) - 6.0)
        far_ = lambda ph_: math.hypot(hl(ph_)[0] - hip_[0], hl(ph_)[1] - hip_[1]) - (F['thigh'] + F['shin']) * 0.97
        lo_, hi_ = 0.0, 1.4                                     # the heel rises just as far as the leg needs (a foot that rolls onto its toes)
        if lift_heel and far_(0.0) > 0:
            for _ in range(40):
                mid_ = (lo_ + hi_) / 2
                lo_, hi_ = (mid_, hi_) if far_(mid_) > 0 else (lo_, mid_)
        else:
            hi_ = 0.0
        knee, heel2 = _two_bone(hip_, hl(hi_), F['thigh'], F['shin'], -1.0)
        return knee, heel2, toe
    def air_leg(hip_, s_):
        """in the air: stretched out behind, then drawn up under the body to land"""
        back = (-math.cos(a), -math.sin(a))
        stretch_heel = (hip_[0] + back[0] * (F['thigh'] + F['shin']) * 0.97, hip_[1] + back[1] * (F['thigh'] + F['shin']) * 0.97 + 8)
        stretch_toe = (stretch_heel[0] + back[0] * F['foot'] * 0.95, stretch_heel[1] + back[1] * F['foot'] * 0.95 + 14)
        fold_heel = L_((F['hip'][0] - 20, F['hip'][1] + 45))
        fold_toe = L_((F['hip'][0] + 110, F['hip'][1] + 70))
        k_ = C.smooth(C.clamp((s_ - 0.45) / 0.55))
        heel = (C.mix(stretch_heel[0], fold_heel[0], k_), C.mix(stretch_heel[1], fold_heel[1], k_))
        toe = (C.mix(stretch_toe[0], fold_toe[0], k_), C.mix(stretch_toe[1], fold_toe[1], k_))
        knee, heel2 = _two_bone(hip_, heel, F['thigh'], F['shin'], -1.0)
        return knee, heel2, toe
    c0_, a0_ = (lx0, fy), a_launch * 0.9 + fly_ang(0.0) * 0.1   # the body as it leaves the ground
    def to_local(q):
        dx, dy = q[0] - c0_[0], q[1] - c0_[1]
        return (dx * math.cos(a0_) + dy * math.sin(a0_), -dx * math.sin(a0_) + dy * math.cos(a0_))
    hind_stance = True
    if u is None or u < J['push'][1]:
        lift_heel = u is not None and u > J['push'][0]
        knee, heel, toe = planted_leg(toe0, hip, lift_heel) if lift_heel else sit_leg(toe0, hip)
    elif u < J['fly'][1]:
        hind_stance = False
        s_ = (u - J['fly'][0]) / (J['fly'][1] - J['fly'][0])
        knee, heel, toe = air_leg(hip, s_)
        _, h0w, t0w = planted_leg(toe0, _frog_local(F['hip'], c0_, a0_), True)   # the leg as it left the ground goes on from there
        b_ = C.smooth(C.clamp(s_ / 0.3))
        h0, t0 = L_(to_local(h0w)), L_(to_local(t0w))
        pe = C.smooth(C.clamp(s_ / 0.12))                       # the toes peel off the ground: they start from rest
        h0 = (C.mix(h0w[0], h0[0], pe), C.mix(h0w[1], h0[1], pe)); t0 = (C.mix(t0w[0], t0[0], pe), C.mix(t0w[1], t0[1], pe))
        heel = (C.mix(h0[0], heel[0], b_), C.mix(h0[1], heel[1], b_)); toe = (C.mix(t0[0], toe[0], b_), C.mix(t0[1], toe[1], b_))
        knee, heel = _two_bone(hip, heel, F['thigh'], F['shin'], -1.0)
    elif u < J['land_h']:                                       # the folded feet come down to where they land
        hind_stance = False
        k = C.inout((u - J['fly'][1]) / (J['land_h'] - J['fly'][1]))
        _, ha, ta = air_leg(L_(F['hip']), 1.0)
        tgt_toe = (C.mix(ta[0], toe1[0], k), C.mix(ta[1], 0.0, k))
        tgt_heel = (C.mix(ha[0], toe1[0] - F['foot'], k), C.mix(ha[1], -6.0, k))
        knee, heel = _two_bone(hip, tgt_heel, F['thigh'], F['shin'], -1.0)
        toe = tgt_toe
    else:
        knee, heel, toe = sit_leg(toe1, hip)
    # the forelegs: hands planted until they leave in the push, tucked back in the air, reaching forward to land
    hand0, hand1 = (F['hand'][0], 0.0), (reach + F['hand'][0], 0.0)
    arm_stance = True
    if u is None or u < J['hands']:
        hand = hand0
    elif u < J['fly'][1]:
        arm_stance = False
        s_ = C.clamp((u - J['hands']) / (J['fly'][1] - J['hands']))
        tuck = L_((F['sh'][0] - 20, F['sh'][1] + 60))
        reach_ = L_((F['sh'][0] + 70, F['sh'][1] + 85))
        k_ = C.smooth(C.clamp((s_ - 0.55) / 0.45))
        lift_ = C.smooth(C.clamp(s_ / 0.25))
        start = (C.mix(hand0[0], tuck[0], lift_), C.mix(hand0[1], tuck[1], lift_))
        hand = (C.mix(start[0], reach_[0], k_), C.mix(start[1], reach_[1], k_))
        if s_ > 0.75:                                           # the last stretch: the hands come to the spot they land on
            k2 = C.inout((s_ - 0.75) / 0.25)
            hand = (C.mix(hand[0], hand1[0], k2), C.mix(hand[1], hand1[1], k2))
        lim = (F['arm'][0] + F['arm'][1]) * 0.92                # in the air the arm never snaps straight: it eases out to its length
        dx_, dy_ = hand[0] - sh[0], hand[1] - 8.0 - sh[1]; d_ = math.hypot(dx_, dy_) or 1e-6
        if d_ > 0.75 * lim:
            d2 = 0.75 * lim + 0.25 * lim * math.tanh((d_ - 0.75 * lim) / (0.25 * lim))
            hand = (sh[0] + dx_ / d_ * d2, sh[1] + dy_ / d_ * d2 + 8.0)
    else:
        hand = hand1
    elbow, wrist = _two_bone(sh, (hand[0], hand[1] - 8.0), F['arm'][0], F['arm'][1] * 1.0, 1.0)
    jaw = 0.0
    return dict(c=c, ang=a, hip=hip, sh=sh, knee=knee, heel=heel, toe=toe, elbow=elbow, wrist=wrist, hand=hand,
                hind_stance=hind_stance, arm_stance=arm_stance, breath=breath, jump=u, reach=reach, height=height)


def frog(ctx, x, y, size, jump=None, reach=None, height=None, t=0.0, expr='neutral', look_at=(0.0, 0.0), flip=False,
         coat=None, seed=0, shadow=True, tag=None):
    """a frog from the side. x, y: the ground under it where it sits; size: its sitting height in px. jump 0..1: a
    jump `reach` px forward (default 2.2 x size) whose body rises `height` px (default 0.9 x size): it crouches, pushes
    off with its toes planted, flies one parabola, lands on its hands, folds its legs and settles at x + reach. Its
    throat pulses while it sits. Returns the rig with screen points (eye, mouth, toe, hand, middle)."""
    if size < 1:
        return None
    F = FROG; s = look.S(); k = size / U
    reach = 2.2 * size if reach is None else reach
    height = 0.9 * size if height is None else height
    g = frog_rig(jump, reach / k, height / k, t)
    coat = s.col(coat or F['coat'])
    dark, light = C.shade(coat, -0.25), C.mixc(coat, s.paper, 0.6)
    far = C.shade(coat, -0.2)
    eye, brow, curve, jaw, _, _, _, shut = _expr(expr)
    ctx.save(); ctx.translate(x, y); ctx.scale(-k if flip else k, k)
    C.log_box(ctx, -170, -330, g['reach'] + 360, 340, tag or 'frog')
    c, a = g['c'], g['ang']
    L_ = lambda q: _frog_local(q, c, a)
    if shadow:
        lift = C.clamp(-(c[1] - F['c'][1]) / 300.0)
        C.soft_shadow(ctx, c[0], 2, F['rx'] * (1.1 - 0.4 * lift), 14, 0.22 * (1 - 0.6 * lift))
    def hind(col, dz):
        hip, knee, heel, toe = g['hip'], g['knee'], g['heel'], g['toe']
        o = lambda q: (q[0] + dz, q[1] - abs(dz) * 0.4)
        def path():
            _chain(ctx, [o(hip), o(knee)], [38, 22])
            _chain(ctx, [o(knee), o(heel)], [22, 13])
            _chain(ctx, [o(heel), o(toe)], [12, 9])
            for d_ in (-0.35, 0.0, 0.35):                       # webbed toes, spread
                ux, uy = toe[0] - heel[0], toe[1] - heel[1]; dl = math.hypot(ux, uy) or 1.0
                ca_, sa_ = math.cos(d_), math.sin(d_)
                tip = (toe[0] + (ux * ca_ - uy * sa_) / dl * 30, toe[1] + (ux * sa_ + uy * ca_) / dl * 30)
                _cap(ctx, o(toe), o(tip), 8, 6)
        look.block(ctx, path, col, shadow=False)
    def fore(col, dz):
        sh, elbow, wrist, hand = g['sh'], g['elbow'], g['wrist'], g['hand']
        o = lambda q: (q[0] + dz, q[1] - abs(dz) * 0.4)
        def path():
            _chain(ctx, [o(sh), o(elbow), o(wrist)], [20, 14, 11])
            for d_ in (-0.5, 0.0, 0.5):
                tip = (wrist[0] + math.sin(d_) * 26 + (8 if g['arm_stance'] else 4), wrist[1] + 8 + math.cos(d_) * 6)
                _cap(ctx, o(wrist), o(tip), 7, 5)
        look.block(ctx, path, col, shadow=False)
    hind(far, -14.0)
    fore(far, -10.0)
    def body_path():
        ctx.save(); ctx.translate(*c); ctx.rotate(a)
        ctx.new_sub_path()
        for j in range(49):                                     # the body: blunt in front, the head part of it
            an = TAU * j / 48
            ca_, sa_ = math.cos(an), math.sin(an)
            rr = F['rx'] * (1.0 - 0.1 * max(0.0, ca_) * (1 if sa_ < 0 else 0.4))
            ctx.line_to(rr * ca_, F['ry'] * sa_ * (1.0 + 0.12 * max(0.0, -ca_)))
        ctx.close_path(); ctx.restore()
        e_ = L_(F['eye'][:2]); ctx.new_sub_path(); ctx.arc(e_[0], e_[1], F['eye'][2], 0, TAU)
    look.block(ctx, body_path, coat)
    ctx.save(); ctx.new_path(); body_path(); ctx.clip()
    q_ = L_((10.0, 70.0)); ctx.new_path(); C.oval(ctx, q_[0], q_[1], F['rx'] * 0.95, F['ry'] * 0.55); C.fill(ctx, light)   # the pale belly
    if F.get('spots'):                                          # spots on the back
        for (sx_, sy_, sr_) in ((-80.0, -55.0, 16.0), (-30.0, -72.0, 13.0), (20.0, -60.0, 11.0), (-105.0, -10.0, 12.0), (-55.0, -25.0, 10.0)):
            q2 = L_((sx_, sy_)); ctx.new_path(); C.oval(ctx, q2[0], q2[1], sr_, sr_ * 0.8); C.fill(ctx, C.alpha(dark, 0.75))
    if g['jump'] is None or g['jump'] <= 0.0 or g['jump'] >= 1.0:  # the throat pulses while it sits
        th_ = L_((92.0, 52.0)); ctx.new_path(); C.oval(ctx, th_[0], th_[1], 34 + 6 * g['breath'], 20 + 8 * g['breath']); C.fill(ctx, C.mixc(light, s.paper, 0.4))
    ctx.restore()
    hind(coat, 0.0)
    fore(coat, 0.0)
    # the face: the mouth a long line under the eye, a nostril, the eye on top
    m0, m1 = L_((136.0, 6.0)), L_((22.0, 16.0))
    mm = L_((86.0, 22.0 - 10.0 * curve))
    _line(ctx, lambda: (ctx.move_to(*m0), ctx.curve_to(*C_mid(m0, mm, 0.6), *C_mid(mm, m1, 0.4), *m1)), 5.0, C.shade(coat, -0.45))
    no = L_((124.0, -34.0)); C.circle(ctx, no[0], no[1], 5.0, C.shade(coat, -0.45))
    e_ = L_(F['eye'][:2]); er = F['eye'][2]
    sq = C.clamp((g['jump'] or 0.0) / 0.18) if (g['jump'] or 0.0) < 0.3 else 0.0     # it narrows its eyes as it gathers itself
    C.circle(ctx, e_[0], e_[1], er * 0.82, C.mixc(s.col('accent'), s.paper, 0.2))
    blink = faces.blink(t, seed)
    if shut or blink < 0.35 or eye == 'closed':
        _line(ctx, lambda: (ctx.move_to(e_[0] - er * 0.7, e_[1]), ctx.line_to(e_[0] + er * 0.7, e_[1])), 6.0, s.ink)
    else:
        ctx.new_path(); C.oval(ctx, e_[0] + look_at[0] * er * 0.25 + er * 0.1, e_[1] + look_at[1] * er * 0.2, er * 0.5, er * (0.22 if eye != 'wide' else 0.4))
        C.fill(ctx, s.ink)
        C.circle(ctx, e_[0] + er * 0.32, e_[1] - er * 0.3, er * 0.13, s.paper)
    lid = max(sq * 0.55, 0.45 if expr == 'sleepy' else 0.0)
    if lid > 0.01:                                              # the lid comes down over the top of the eye
        ctx.save(); ctx.new_path(); ctx.arc(e_[0], e_[1], er * 0.84, 0, TAU); ctx.clip()
        ctx.new_path(); ctx.rectangle(e_[0] - er, e_[1] - er, 2 * er, er * 2 * lid); C.fill(ctx, coat); ctx.restore()
    dev = ctx.user_to_device
    marks = dict(eye=dev(*e_), mouth=dev(*mm), toe=dev(*g['toe']), hand=dev(*g['hand']), middle=dev(*c), heel=dev(*g['heel']))
    ctx.restore()
    inv = ctx.get_matrix(); inv.invert()
    g['screen'] = {n_: inv.transform_point(*q) for n_, q in marks.items()}
    return g


def frog_report(rig_=None, n=96, verbose=False):
    """the frog's jump: the toes stay planted through the push and the hands until they leave, the hands and then the
    toes stay where they land, the body flies one parabola at an even speed across, the bones keep their lengths, no
    joint jumps between frames (a jump of 24 frames), and it ends sitting where it lands. Returns failures (empty = pass).
    rig_: the rig to judge (the self-test passes broken ones)."""
    R = rig_ or frog_rig
    bad = []
    F, J = FROG, _JUMP
    for reach, height in ((660.0, 270.0), (420.0, 150.0)):
        gs = [R(i / n, reach, height) for i in range(n + 1)]
        slide = 0.0
        for g0, g1 in zip(gs, gs[1:]):
            for key, st in (('toe', 'hind_stance'), ('hand', 'arm_stance')):
                if g0[st] and g1[st]:
                    slide = max(slide, math.hypot(g0[key][0] - g1[key][0], g0[key][1] - g1[key][1]))
        sit = R(None, reach, height)
        if abs(gs[0]['toe'][0] - sit['toe'][0]) > 0.5 or abs(gs[0]['hand'][0] - sit['hand'][0]) > 0.5:
            bad.append(f'frog {reach:.0f}: the jump does not start from the sit')
        fl = [g for g in gs if J['fly'][0] <= g['jump'] <= J['fly'][1]]
        xs, ys = [g['c'][0] for g in fl], [g['c'][1] for g in fl]
        us = [g['jump'] for g in fl]
        import numpy as np
        cx = np.polyfit(us, xs, 1); cy = np.polyfit(xs, ys, 2)
        res_x = max(abs(np.polyval(cx, u_) - x_) for u_, x_ in zip(us, xs))
        res_y = max(abs(np.polyval(cy, x_) - y_) for x_, y_ in zip(xs, ys))
        top = min(ys) - max(ys[0], ys[-1])
        bones = max(max(abs(math.hypot(g['hip'][0] - g['knee'][0], g['hip'][1] - g['knee'][1]) - F['thigh']),
                        abs(math.hypot(g['knee'][0] - g['heel'][0], g['knee'][1] - g['heel'][1]) - F['shin'])) for g in gs)
        jump = 0.0                                              # a pop: one step moves a joint far more than the steps either side
        for n_ in ('c', 'hip', 'knee', 'heel', 'toe', 'sh', 'elbow', 'hand'):
            d_ = [math.hypot(g1[n_][0] - g0[n_][0], g1[n_][1] - g0[n_][1]) for g0, g1 in zip(gs, gs[1:])]
            for i in range(1, len(d_) - 1):
                jump = max(jump, d_[i] - 2.0 * max(d_[i - 1], d_[i + 1]))
        end = gs[-1]
        off = max(math.hypot(end[n_][0] - sit[n_][0] - reach, end[n_][1] - sit[n_][1]) for n_ in ('c', 'hip', 'knee', 'heel', 'toe', 'sh', 'elbow', 'hand'))
        if slide > 0.5:
            bad.append(f'frog {reach:.0f}: a planted foot slides {slide:.2f} of 300')
        if res_x > 0.5 or res_y > 0.5 or top > -0.5 * height:
            bad.append(f'frog {reach:.0f}: the flight is not one parabola at an even speed (off by {res_x:.2f} across, {res_y:.2f} up; it rises {-top:.0f})')
        if bones > 1.0:
            bad.append(f'frog {reach:.0f}: a leg bone changes length by {bones:.1f}')
        if jump > 2.0:
            bad.append(f'frog {reach:.0f}: a joint jumps {jump:.1f} in one step, more than twice the steps beside it')
        if off > 0.5:
            bad.append(f'frog {reach:.0f}: it does not end sitting where it lands ({off:.2f} off)')
        if verbose:
            print(f'  frog jump {reach:.0f} long, {height:.0f} high (of 300): worst slide {slide:.3f}, parabola off {max(res_x, res_y):.3f}, '
                  f'bones {bones:.3f}, no joint jumps (worst {jump:.2f}), ends {off:.3f} from the sit')
    return bad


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
        tr_ = _traced()                                           # traced into a look: a little higher and smaller, clear of the mouth
        ctx.new_path(); C.oval(ctx, 0, mcy - mry * (0.78 if tr_ else 0.55), r * (0.11 if tr_ else 0.13), r * (0.075 if tr_ else 0.09)); C.fill(ctx, s.ink)       # the nose
    faces.face(ctx, 0, fy, r * 0.95, expr if expr in faces.EXPRESSIONS else 'neutral', t=t, seed=seed, look_at=look_at,
               ink=fink if not (fink == 'paper') else 'paper', white='paper' if fink == 'ink' else 'ink', talk=talk)
    if p.get('whiskers'):
        w0 = mrx * (1.18 if _traced() else 0.8)                   # traced into a look, they start clear of the muzzle's edge
        for sx in (-1, 1):
            for a in (-0.2, 0.1):
                _line(ctx, lambda: (ctx.move_to(sx * w0, mcy), ctx.line_to(sx * (w0 + r * 0.55), mcy + r * 0.55 * a)), 2.2)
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


# ---------------------------------------------------------------- round 3 contacts: onto a lap or a sofa, a cat at the legs, a dog that pulls
LEAP = dict(crouch=(0.0, 0.2), push=(0.2, 0.3), fly=(0.3, 0.66), land=(0.66, 0.8), settle=(0.8, 1.0))
_CROUCH = dict(sh=0.3, hip=0.42, neck=0.12, head=-0.15, ear=-0.6, tail=-0.25)
_STRETCH_POSE = dict(f_foot=0.75, h_foot=-0.7, neck=-0.08, head=0.1, ear=0.4, tail=0.2)
_PUSH = dict(_CROUCH, sh=0.0, hip=0.0, neck=0.0, head=0.0)     # the legs straighten as it pushes off
_LAND = dict(_CROUCH, f_foot=_STRETCH_POSE['f_foot'])          # crouched on the forefeet it landed on, where they landed


def lap_of(person_rig, side=None):
    """the top of a seated person's lap (from `figure.person(..., 'sit-chair')`, at any yaw): (x, y) over the middle
    of both thighs (side 'R' or 'L': of one thigh), where an animal that jumps onto the lap stands (`leap(..., to=)`)"""
    r = person_rig
    sides = (side,) if side else ('R', 'L')
    pts = [r.screen(n + sd) for sd in sides for n in ('hip', 'knee')]
    w = r.st['build']['wThigh'] * r.k
    return (sum(p_[0] for p_ in pts) / len(pts), min(p_[1] for p_ in pts) - w * 0.5)


def _leap_arc(p0, p1, rise):
    """one parabola from p0 to p1 whose top is `rise` px above the higher end: s 0..1 -> (x, y), and its slope"""
    top = min(p0[1], p1[1]) - rise
    h0, h1 = p0[1] - top, p1[1] - top
    sa = math.sqrt(h0) / (math.sqrt(h0) + math.sqrt(h1))
    A = h0 / (sa * sa)
    pt = lambda s_: (C.mix(p0[0], p1[0], s_), top + A * (s_ - sa) ** 2)
    slope = lambda s_: math.atan2(2 * A * (s_ - sa), abs(p1[0] - p0[0]) + 1e-6)     # radians, + = going down
    return pt, slope


def _leap_state(kind, x, y, size, to, u, flip, endp, rise):
    """where a leaping animal is at u: its pose, the point it is drawn at, the turn and the point it turns about"""
    J = LEAP
    k = size / U
    dr = -1.0 if flip else 1.0
    fx = lambda po: rig(kind, po)['feet']
    cr, stf = fx(_CROUCH), fx(_STRETCH_POSE)
    hind0 = (x + dr * cr[0]['ground'][0] * k, y)                # the hind feet push off from here
    x_land = to[0]                                              # it lands with its middle over the spot
    fore_at = (to[0] + dr * stf[1]['ground'][0] * k, to[1])     # on its forefeet, reaching
    lift = 0.5 * size                                           # the body turns about a point this far over its feet in the air
    _, slope0 = _leap_arc((x, y), (x_land, to[1]), rise)
    p0, p1 = slope0(0.0) * 0.5, slope0(1.0) * 0.5               # the body leans half as steep as its path
    def turn(pt, piv, a):
        c_, s_ = math.cos(dr * a), math.sin(dr * a)
        dx_, dy_ = pt[0] - piv[0], pt[1] - piv[1]
        return (piv[0] + dx_ * c_ - dy_ * s_, piv[1] + dx_ * s_ + dy_ * c_)
    m0 = turn((x, y - lift), hind0, p0)                         # the middle as it leaves the floor
    m1 = turn((x_land, to[1] - lift), fore_at, p1)              # and as the forefeet touch down
    arc, slope = _leap_arc(m0, m1, rise)
    if u < J['push'][1]:                                        # on the floor: down into the crouch, then rearing on the hind feet
        k1 = C.clamp(u / J['crouch'][1])
        pr = C.clamp((u - J['push'][0]) / (J['push'][1] - J['push'][0]))
        pose = blend('stand', _CROUCH, k1) if u < J['push'][0] else blend(_CROUCH, _PUSH, pr)
        return dict(pose=pose, at=(x, y), pitch=p0 * pr * pr, pivot=hind0, phase='push' if u >= J['push'][0] else 'crouch', surface=y, pr=pr)
    if u < J['fly'][1]:                                         # one arc, the middle along it, the body turning with the path
        s_ = (u - J['fly'][0]) / (J['fly'][1] - J['fly'][0])
        m = arc(s_)
        a = slope(s_) * 0.5 + (1 - s_) * (p0 - slope(0.0) * 0.5) + s_ * (p1 - slope(1.0) * 0.5)
        return dict(pose=blend(_PUSH, _STRETCH_POSE, C.clamp(s_ / 0.4)), at=(m[0], m[1] + lift), pitch=a,
                    pivot=m, phase='fly', surface=None, s=s_)
    if u < J['settle'][0]:                                      # the forefeet stay where they land; the hind feet come down behind
        k2 = C.inout(C.clamp((u - J['land'][0]) / (J['land'][1] - J['land'][0])))
        pose = blend(_STRETCH_POSE, _LAND, C.smooth(C.clamp(k2 / 0.85)))
        gx = fore_at[0] - dr * fx(pose)[1]['ground'][0] * k
        return dict(pose=pose, at=(gx, to[1]), pitch=p1 * (1 - k2), pivot=fore_at, phase='land', surface=to[1])
    k3 = C.clamp((u - J['settle'][0]) / (J['settle'][1] - J['settle'][0]))
    return dict(pose=blend(_LAND, endp, k3), at=(to[0], to[1]), pitch=0.0, pivot=fore_at, phase='settle', surface=to[1])


def leap(ctx, x, y, size, kind='cat', u=0.0, to=None, t=0.0, flip=False, end='lie', rise=None, draw=True, **kw):
    """an animal leaps from the ground at (x, y) onto a surface at `to` = (x, y): a sofa's seat (`props.sofa(...)[
    'seats'][i]`) or a lap (`lap_of(person)`). It crouches and looks at the spot, rears on its hind feet and pushes off,
    flies one parabola (forelegs reaching, hind legs trailing, the body turning with its path), lands on its forefeet,
    brings the hind feet down behind them and settles into `end` ('lie', 'lap': lying with the head up, 'sit' or
    'stand') where it landed. u 0..1,
    about 1.5 s. rise: px the arc goes above the higher end (default 0.3 x size). kw goes to `animal`. Returns
    dict(animal=, feet= the four feet on the screen, middle= the point it turns about, surface= the y it stands on
    (None in the air), pitch=, phase=)."""
    dr = -1.0 if flip else 1.0
    to = to or (x + dr * 2.5 * size, y - 0.8 * size)
    u = C.clamp(u)
    endp = (dict(POSES['lie'], neck=0.3, head=-0.1, f_foot=0.35) if end == 'lap' else POSES[end]) if isinstance(end, str) else end
    rise = 0.3 * size if rise is None else rise
    S = _leap_state(kind, x, y, size, to, u, flip, endp, rise)
    look_to = None
    if S['phase'] in ('crouch', 'push'):                        # eyes on the spot until it goes
        look_to = (to[0] + dr * 0.2 * size, to[1] - 0.25 * size, C.smooth(C.clamp(u / 0.15)) * (1 - S['pr']))
    gx, gy = S['at']
    piv, pitch = S['pivot'], S['pitch']
    if draw:
        ctx.save()
        ctx.translate(*piv); ctx.rotate(dr * pitch); ctx.translate(-piv[0], -piv[1])
        g = animal(ctx, gx, gy, size, kind, pose=S['pose'], t=t, flip=flip, look_to=look_to, shadow=S['surface'] is not None, **kw)
        ctx.restore()
    else:
        g = measure(gx, gy, size, kind, pose=S['pose'], t=t, flip=flip, look_to=look_to, **kw)
    ca, sa = math.cos(dr * pitch), math.sin(dr * pitch)
    k = size / U
    def scr(q):
        px_, py_ = gx + dr * q[0] * k - piv[0], gy + q[1] * k - piv[1]
        return (piv[0] + px_ * ca - py_ * sa, piv[1] + px_ * sa + py_ * ca)
    feet = [scr(f_['ground']) for f_ in g['feet']]
    mid = scr((0.0, -0.5 * U))
    nz = anchor(g, 'nose')
    nose = (piv[0] + (nz[0] - piv[0]) * ca - (nz[1] - piv[1]) * sa, piv[1] + (nz[0] - piv[0]) * sa + (nz[1] - piv[1]) * ca)
    return dict(animal=g, feet=feet, middle=mid, nose=nose, surface=S['surface'], pitch=pitch, phase=S['phase'], to=to)


def on_lap(ctx, x, y, size, kind='cat', u=0.0, height=None, build='pop', t=0.0, flip=False, start=None, end='lap',
           face='happy', yaw=90.0, **kw):
    """a person sits on a sofa facing us at (x, y) and an animal leaps from the floor at their side onto their lap,
    lands across the thighs and lies down there: the sofa, the person, then the animal. flip: it comes from the left.
    start: the floor point it leaps from (default beside the knees). Returns dict(person=, lap=, leap=, sofa=)."""
    from . import figure
    from . import props
    height = height or size / SCALE[kind] * 1.7
    sy = figure.seat_y(build, y, height, 'sit-chair')
    sofa = props.sofa(ctx, x, y, (y - sy) / 0.1728, seats=2)
    pr = figure.person(ctx, x, y, height, build, 'sit-chair', yaw=yaw, expr=face, look_at=None)
    lap = lap_of(pr)
    dr = 1.0 if flip else -1.0                                  # the way it leaps
    start = start or (lap[0] - dr * size * 2.6, y)
    lp = leap(ctx, start[0], start[1], size, kind, u=u, to=lap, t=t, flip=not flip, end=end, **kw)
    if lp['phase'] in ('land', 'settle'):                       # once it is on the lap, the hand at its back end lies over it
        k = pr.k
        b_ = pr.st['build']
        sd = max(('R', 'L'), key=lambda n: -dr * pr.screen('hand' + n)[0])
        ctx.save(); ctx.new_path()
        _cap(ctx, pr.screen('elbow' + sd), pr.screen('wrist' + sd), b_['wElbow'] * k * 0.5, b_['wWrist'] * k * 0.5)
        _cap(ctx, pr.screen('wrist' + sd), pr.screen('hand' + sd), b_['wWrist'] * k * 0.55, b_['hand'] * k * 0.42)
        ctx.clip()
        figure.person(ctx, x, y, height, build, 'sit-chair', yaw=yaw, expr=face, look_at=None)
        ctx.restore()
    return dict(person=pr, lap=lap, leap=lp, sofa=sofa)


def _rub_plan(x, y, size, kind, height, build, pitch):
    """the person's stance and the cat's line for `rub`: the line passes in front of the left shin and behind the
    right one, each at the cat's half width plus the shin's, so its flank presses on both"""
    from . import figure
    st = figure.STYLES[build] if isinstance(build, str) else build
    height = height or size / SCALE[kind] * 1.7
    hk = height / figure.stature(st)
    pose = figure.named('stand', st, yaw=90.0)
    pose['legR'] = dict(pose['legR'], abd=8); pose['legL'] = dict(pose['legL'], abd=8)   # the feet a little apart
    r = figure.Rig(st, dict(pose, x=x, y=y, yaw=90.0), hk)
    hc = 0.55 * size                                            # the height of the cat's flank
    shins = []
    for sd in ('R', 'L'):
        an, kn = r.screen('ankle' + sd), r.screen('knee' + sd)
        f = C.clamp((an[1] - (y - hc)) / (an[1] - kn[1]))
        rad = C.mix(st['build']['wAnkle'], st['build']['wKnee'], f) * hk * 0.5
        shins.append((C.mix(an[0], kn[0], f), rad, sd))
    shins.sort()
    (xa, ra, sa), (xb, rb, sb) = shins
    a_c = max(_lateral(rig(kind))[:2]) * size / U               # the cat's half width
    da, db = a_c + ra, a_c + rb
    th = -math.asin(C.clamp((da + db) / (xb - xa), 0.0, 0.87))  # it walks right and away, steep enough to pass between
    # z toward us; the line: z = (x - x0) * tan(th) with z(xa) = +da / cos(th)
    x0 = xa + da / math.cos(th) / math.tan(-th)
    return dict(st=st, height=height, hk=hk, pose=pose, rig=r, xa=xa, xb=xb, ra=ra, rb=rb, sa=sa, sb=sb, a_c=a_c, da=da, db=db,
                th=th, x0=x0, yaw=math.degrees(th), hc=hc)


def rub(ctx, x, y, size, kind='cat', u=0.0, height=None, build='pop', t=0.0, pitch=10.0, face='happy', weave=True):
    """a cat rubs against a person's legs: the person stands facing us at (x, y), feet a little apart; the cat walks in
    from the left, passes in front of the left shin with its side pressed to it (back arched, tail up with its tip
    hooked, the cheek turned into the leg), goes on between the feet and behind the right leg, rubbing that one with
    its other side. u 0..1 over about 3 s. weave=False draws the cat over both legs (the self-test). Returns
    dict(person=, animal=, ground=, depth=, plan=, near=, draw_cat=, draw_person=)."""
    from . import figure
    P = _rub_plan(x, y, size, kind, height, build, pitch)
    th, x0 = P['th'], P['x0']
    ct, sn_ = math.cos(th), math.sin(th)
    sA, sB = (P['xa'] - x0) / ct, (P['xb'] - x0) / ct            # along the line: its middle at the left / right shin
    s0, s1 = sA - 1.5 * size, sB + 0.25 * size
    s_ = C.mix(s0, s1, C.clamp(u))
    dist = s_ - s0
    gx, gz = x0 + s_ * ct, s_ * sn_
    sp = math.sin(math.radians(pitch))
    gy = y + gz * sp
    bump = lambda c_: C.smooth(C.clamp(1 - abs(s_ - c_) / (0.9 * size)))
    nA, nB = bump(sA), bump(sB)
    near = max(nA, nB)
    pose = dict(arch=near, tail=0.35 + 0.55 * near, hook=0.55 * near, neck=-0.05 * near, ear=-0.3 * near)
    turn = -32.0 * nA                                           # the cheek into the left shin, which is on its far side
    expr_ = 'happy' if near > 0.3 else 'neutral'
    hk, height, st = P['hk'], P['height'], P['st']
    draw_person = lambda c: figure.person(c, x, y, height, st, P['pose'], yaw=90.0, expr=face)
    draw_cat = lambda c: animal(c, gx, gy, size, kind, pose=pose, dist=dist, gait='walk', yaw=math.degrees(th), pitch=pitch,
                                t=t, expr=expr_, turn=turn)
    pr = draw_person(ctx)
    g = draw_cat(ctx)
    sb = P['sb']
    b_ = st['build']
    def clipB(c):                                               # the right shin and shoe, which the cat is behind
        _cap(c, pr.screen('knee' + sb), pr.screen('ankle' + sb), b_['wKnee'] * hk * 0.5, b_['wAnkle'] * hk * 0.5)
        _cap(c, pr.screen('ankle' + sb), pr.screen('toe' + sb), b_['wAnkle'] * hk * 0.5, b_['wAnkle'] * hk * 0.62)
    if weave:
        ctx.save(); ctx.new_path(); clipB(ctx); ctx.clip()
        draw_person(ctx)
        ctx.restore()
    return dict(person=pr, animal=g, ground=(gx, gy), depth=gz, plan=P, near=near, nA=nA, nB=nB, dist=dist, s=s_, sA=sA, sB=sB,
                draw_cat=draw_cat, draw_person=draw_person, clipB=clipB)


def walk_dog(ctx, x, y, size, dist, kind='dog', height=None, build='pop', t=0.0, pull=1.0, lead=None, face='neutral', flip=False):
    """a dog pulls on its lead: it walks ahead leaning into its collar, the lead straight and taut and always the
    same length, the person behind leaning back with the arm held out to it; both walk with their feet planted.
    x, y: the ground under the person where the walk starts; dist: px both have walked. pull 0..1 (1: the lead taut
    and straight; less: the dog nearer, the lead sagging, the arm and the lean easing). lead: the lead's length in px
    (default 0.62 x the person's height). Returns dict(person=, animal=, hand=, collar=, lead= the px from hand to
    collar, target= the length it should be, miss= px the hand falls short of its grip, lean=)."""
    from . import figure
    st = figure.STYLES[build] if isinstance(build, str) else build
    height = height or size / SCALE[kind] * 1.7
    hk = height / figure.stature(st)
    dr = -1.0 if flip else 1.0
    yaw = 0.0 if not flip else 180.0
    pull = C.clamp(pull)
    px = x + dr * dist
    wp = figure.walk(st, dist / hk, yaw=yaw)
    wp['lean'] = wp.get('lean', 0) - 12 * pull                  # the person leans back against the pull
    pose_d = dict(sh=0.16 * pull, neck=-0.28 * pull, head=0.12 * pull, ear=0.5 * pull, tail=0.25 * pull)
    lead = lead or height * 0.62
    shoulder = figure.Rig(st, dict(wp, x=px, y=y, yaw=yaw), hk).screen('shR' if not flip else 'shL')
    arm = (st['build']['upper'] + st['build']['fore']) * hk * C.mix(0.72, 0.93, pull)
    span = lead * C.mix(0.85, 1.0, pull)                        # hand to collar: the whole lead when it is taut
    g0 = measure(0.0, 0.0, size, kind, pose=pose_d, gait='walk', flip=flip)
    col0 = anchor(g0, 'collar')
    w0 = figure.walk(st, 0.0, yaw=yaw)
    w0['lean'] = w0.get('lean', 0) - 12 * pull
    sh0 = figure.Rig(st, dict(w0, x=0.0, y=0.0, yaw=yaw), hk).screen('shR' if not flip else 'shL')
    # how far ahead the dog walks, once for the whole walk (so both keep their feet planted): its collar at lead + a
    # nearly straight arm from the shoulder of the person as they set off
    dy_ = col0[1] - sh0[1]
    ahead = math.sqrt(max((span + arm) ** 2 - dy_ ** 2, 0.0)) - dr * col0[0] + dr * sh0[0]
    gx = px + dr * ahead
    g_dog = animal(ctx, gx, y, size, kind, pose=pose_d, dist=dist, gait='walk', flip=flip, t=t, expr='happy')
    collar = anchor(g_dog, 'collar')
    ux, uy = shoulder[0] - collar[0], shoulder[1] - collar[1]; dl = math.hypot(ux, uy) or 1e-6
    hand_tgt = (collar[0] + ux / dl * span, collar[1] + uy / dl * span)
    pp, nm, miss = hand_to(build, px, y, height, hand_tgt, wp, yaw, arm='R' if not flip else 'L')
    pp['hand' + nm] = 'grip'
    pr = figure.person(ctx, px, y, height, build, pp, yaw=yaw, expr=face)
    hand = pr.screen('hand' + nm)
    leash(ctx, hand, collar, slack=0.2 * (1 - pull))
    return dict(person=pr, animal=g_dog, hand=hand, collar=collar, lead=math.hypot(hand[0] - collar[0], hand[1] - collar[1]),
                miss=miss, target=span, arm=nm, shoulder=shoulder, lean=wp['lean'], dog_at=(gx, y))


def trace_report(slugs=('linocut', 'marker-whiteboard', 'neon-sign', 'stained-glass', 'crayon', 'pixel-art'), verbose=False):
    """eyes survive a look: an animal drawn through look.character keeps a dark pupil and a light glint in each eye
    (a small eye used to print as one dark blot). Returns failures."""
    import numpy as np
    from . import style as style_, styled
    bad = []
    keep = style_.CURRENT, C.T, C.RS
    try:
        for slug in slugs:
            styled.load(slug)
            C.T, C.RS = 0.5, 1.0
            worst = 1.0
            for kind, size in (('cat', 130.0), ('rabbit', 110.0), ('fox', 120.0)):
                sf_, c = styled._surface(560, 400)
                c.set_source_rgb(*look.S().col('bg')[:3]); c.paint()
                g = look.character(c, lambda c_: animal(c_, 280, 350, size, kind, t=0.5, seed=1), at=(280, 350))
                a = styled._arr(sf_)[:, :, :3].astype(float) / 255
                lum = a @ np.array([0.0722, 0.7152, 0.2126])
                ex, ey = anchor(g, 'eye')
                yy, xx = np.mgrid[0:400, 0:560]
                m = np.hypot(xx - ex, yy - ey) <= KINDS[kind]['eye'] * size * 1.6
                lo, hi = float(lum[m].min()), float(lum[m].max())
                worst = min(worst, hi - lo)
                if lo > 0.4 or hi < 0.85:
                    bad.append(f'{slug}: the {kind}\'s eye prints as one blot (darkest {lo:.2f}, lightest {hi:.2f}; a pupil under .4 and a glint over .85)')
            if verbose:
                print(f'  {slug}: the cat\'s, the rabbit\'s and the fox\'s eyes keep a pupil and a glint (the least contrast in an eye {worst:.2f})')
    finally:
        style_.CURRENT, C.T, C.RS = keep
    return bad


def _feet_seen(g, x, y, size, yaw=0.0, pitch=0.0, flip=False):
    """the feet of a rig drawn at (x, y) as the screen shows them: [(x, y, on the ground)]"""
    k = size / U
    fl, y_ = heading(yaw, flip)
    out = []
    for f in g['feet']:
        q = view_pt(f['ground'], leg_side(g, f), y_, pitch) if (yaw or pitch) else f['ground']
        out.append((x + (-1 if fl else 1) * q[0] * k, y + q[1] * k, f['stance']))
    return out


def _pops(steps, floor=2.0):
    """the worst frame-to-frame jump that stands out from the frames either side (0: none); steps are px per frame"""
    worst = 0.0
    for i in range(1, len(steps) - 1):
        worst = max(worst, steps[i] - 2.0 * max(steps[i - 1], steps[i + 1]) - floor)
    return max(worst, 0.0)


def meet_report(what=('lap', 'sofa', 'rub', 'leash'), nudge=0.0, drift=0.0, weave=True, verbose=False):
    """an animal and a person or a prop really meet. A leap onto a lap or a sofa: the feet that bear its weight stay
    on their spots, it flies one parabola, it lands with all four feet on the surface (on its y and inside its width)
    and nothing pops. A cat that rubs: its feet stay planted, its flank is on each shin (its half width plus the
    shin's from the shin's middle), it is drawn in front of the left shin and behind the right one. A dog that pulls:
    the hand holds the lead at its grip, the lead keeps its length, the person leans back, the dog's feet stay
    planted. nudge: px every measured contact is moved by; drift: px per frame the animal is moved without its feet
    (the self-tests: both must fail); weave=False draws the cat over both legs (must fail). Needs a style loaded.
    Returns failures."""
    import cairo
    import numpy as np
    from . import figure, props
    bad = []
    dry = lambda: cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
    keep = C.LOG, C.FOCUS
    C.LOG = C.FOCUS = None
    try:
        for which in ('lap', 'sofa'):
            if which not in what:
                continue
            size, n = 50.0, 90
            if which == 'lap':
                mk = lambda c, u: on_lap(c, 400.0, 500.0, size, 'cat', u=u, t=u * 1.5)
                ref = on_lap(dry(), 400.0, 500.0, size, 'cat', u=0.0)
                pr = ref['person']
                xs = [pr.screen(nm + sd)[0] for nm in ('hip', 'knee') for sd in 'RL']
                w = pr.st['build']['wThigh'] * pr.k * 0.5
                lo_x, hi_x, top = min(xs) - w, max(xs) + w, ref['lap'][1]
                get = lambda r: r['leap']
            else:
                seats = props.sofa(dry(), 300.0, 500.0, 220.0)
                seat = seats['seats'][1]
                mk = lambda c, u: leap(c, 480.0, 500.0, size, 'cat', u=u, to=seat, t=u * 1.5, flip=True)
                lo_x, hi_x, top = 300.0 - 220.0 * 0.39, 300.0 + 220.0 * 0.39, seat[1]   # the seat cushions, all three
                get = lambda r: r
            frames = []
            for i in range(n + 1):
                r = get(mk(dry(), i / n))
                frames.append(dict(u=i / n, phase=r['phase'], feet=[(f_[0] + drift * i, f_[1] + nudge) for f_ in r['feet']],
                                   mid=(r['middle'][0] + drift * i, r['middle'][1]), nose=r['nose'],
                                   floor=500.0 if r['phase'] in ('crouch', 'push', 'fly') else top))
            slide = 0.0                                         # a foot on the floor or the surface in two frames stays on its spot
            for a_, b_ in zip(frames, frames[1:]):
                for fa, fb in zip(a_['feet'], b_['feet']):
                    if abs(fa[1] - a_['floor']) < 0.25 and abs(fb[1] - b_['floor']) < 0.25:
                        slide = max(slide, math.hypot(fa[0] - fb[0], fa[1] - fb[1]))
            fly = [f_ for f_ in frames if f_['phase'] == 'fly']
            mx = np.array([f_['mid'][0] for f_ in fly]); my = np.array([f_['mid'][1] for f_ in fly])
            off = float(np.abs(np.polyval(np.polyfit(mx, my, 2), mx) - my).max()) if len(fly) > 3 else 99.0
            touch = [f_ for f_ in frames if f_['phase'] in ('land', 'settle')]
            first, last = touch[0], frames[-1]
            # it lands on its forefeet, on the surface; it ends with all four on it, inside its width
            fore_y = max(abs(first['feet'][j][1] - top) for j in (1, 3))
            end_y = max(abs(f_[1] - top) for f_ in last['feet'])
            sink = max(f_[1] - t_['floor'] for t_ in frames for f_ in t_['feet'] if t_['phase'] != 'fly')
            out_x = max(max(lo_x - f_[0], f_[0] - hi_x, 0.0) for f_ in last['feet'])
            pts = lambda f_: f_['feet'] + [f_['mid'], f_['nose']]
            steps = [max(math.hypot(p_[0] - q_[0], p_[1] - q_[1]) for p_, q_ in zip(pts(a_), pts(b_))) for a_, b_ in zip(frames, frames[1:])]
            pop = _pops(steps)
            if slide > 0.5:
                bad.append(f'leap onto a {which}: a foot that bears its weight slides {slide:.2f} px')
            if off > 0.5:
                bad.append(f'leap onto a {which}: the flight is {off:.2f} px off one parabola')
            if fore_y > 0.5 or end_y > 0.5 or sink > 0.5:
                bad.append(f'leap onto a {which}: the feet are not on the surface (landing {fore_y:.1f}, end {end_y:.1f}, sunk {max(sink, 0):.1f} px)')
            if out_x > 0.5:
                bad.append(f'leap onto a {which}: a foot ends {out_x:.1f} px beyond the {which}')
            if pop > 0:
                bad.append(f'leap onto a {which}: a frame jumps {pop:.1f} px more than the frames either side')
            if verbose:
                print(f'  leap onto a {which}: worst slide {slide:.3f}, off the parabola {off:.3f}, lands {fore_y:.2f} and ends {end_y:.2f} px '
                      f'from the surface, {max(out_x, 0):.1f} px beyond it, the biggest step {max(steps):.1f} px, no pop')
        if 'rub' in what:
            size, n, X, Y = 56.0, 72, 200.0, 320.0
            worst_slide, worst_touch, prev = 0.0, 0.0, None
            for i in range(n + 1):
                u = i / n
                r = rub(dry(), X, Y, size, 'cat', u=u, t=u * 3.0)
                P = r['plan']
                g = r['animal']
                ft = _feet_seen(g, r['ground'][0] + drift * i, r['ground'][1], size, P['yaw'], 10.0)
                if prev:
                    worst_slide = max([worst_slide] + [math.hypot(a_[0] - b_[0], a_[1] - b_[1]) for a_, b_ in zip(prev, ft) if a_[2] and b_[2]])
                prev = ft
            for at, xs, rs, sgn in (('sA', 'xa', 'ra', 1.0), ('sB', 'xb', 'rb', -1.0)):
                ref = rub(dry(), X, Y, size, 'cat', u=0.0)
                P = ref['plan']
                s0, s1 = ref['sA'] - 1.5 * size, ref['sB'] + 0.25 * size
                u = (ref[at] - s0) / (s1 - s0)
                r = rub(dry(), X, Y, size, 'cat', u=u, t=1.0)
                gx, gz = r['ground'][0], r['depth'] + nudge
                th = P['th']
                d = (P[xs] - gx) * math.sin(th) + gz * math.cos(th)    # the shin's middle to the cat's line, on the floor (+: the cat in front)
                a_now = max(_lateral(r['animal'])[:2]) * size / U
                worst_touch = max(worst_touch, abs(sgn * d - (a_now + P[rs])))
            # in front of the left shin, behind the right: compare pixels on each shin's middle line
            def shot(draw, alpha=False):
                W, H_ = 400, 360
                s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H_); c = cairo.Context(s_)
                if not alpha:
                    c.set_source_rgb(1, 1, 1); c.paint()
                draw(c)
                a = np.frombuffer(s_.get_data(), dtype=np.uint8).reshape(H_, W, 4)
                return a[:, :, 3] > 200 if alpha else a[:, :, :3].astype(int).copy()
            ref = rub(dry(), X, Y, size, 'cat', u=0.0)
            s0, s1 = ref['sA'] - 1.5 * size, ref['sB'] + 0.25 * size
            order = []
            for at, sd_key, front in (('sA', 'sa', True), ('sB', 'sb', False)):
                u = (ref[at] - s0) / (s1 - s0)
                full = shot(lambda c: rub(c, X, Y, size, 'cat', u=u, t=1.0, weave=weave))
                r = rub(dry(), X, Y, size, 'cat', u=u, t=1.0)
                alone = shot(r['draw_person'])
                catmask = shot(r['draw_cat'], alpha=True)
                pr = r['person']
                sd = r['plan'][sd_key]
                an, kn = pr.screen('ankle' + sd), pr.screen('knee' + sd)
                hit, same = 0, 0
                for j in range(40):
                    f = 0.1 + 0.8 * j / 39
                    px_, py_ = int(round(C.mix(an[0], kn[0], f))), int(round(C.mix(an[1], kn[1], f)))
                    if catmask[py_, px_]:
                        hit += 1
                        same += int(np.abs(full[py_, px_] - alone[py_, px_]).max() <= 3)
                order.append((front, hit, same))
            for front, hit, same in order:
                if hit < 6:
                    bad.append(f'rub: the cat crosses the {"left" if front else "right"} shin at only {hit} points of its middle line')
                elif front and same > hit * 0.05:
                    bad.append(f'rub: the left shin shows through the cat at {same} of {hit} points (it should be behind the cat)')
                elif not front and same < hit * 0.95:
                    bad.append(f'rub: the cat covers the right shin at {hit - same} of {hit} points (it should be behind that leg)')
            if worst_slide > 0.5:
                bad.append(f'rub: a planted foot of the cat slides {worst_slide:.2f} px')
            if worst_touch > 1.5:
                bad.append(f'rub: the cat\'s flank is {worst_touch:.1f} px off the shin it rubs')
            if verbose:
                print(f'  rub: worst slide {worst_slide:.3f} px, the flank {worst_touch:.2f} px off each shin, '
                      + ', '.join(f'{"in front of the left" if fr else "behind the right"} shin at {sm if not fr else hit - sm} of {hit} points' for fr, hit, sm in order))
        if 'leash' in what:
            size, height, n = 80.0, 250.0, 48
            worst_len, worst_miss, leans, worst_slide, prev = 0.0, 0.0, [], 0.0, None
            for i in range(n + 1):
                d = 400.0 * i / n
                r = walk_dog(dry(), 100.0, 500.0, size, d, 'dog', height=height, t=d / 150.0)
                hand = (r['hand'][0] + nudge, r['hand'][1])
                worst_len = max(worst_len, abs(math.hypot(hand[0] - r['collar'][0], hand[1] - r['collar'][1]) - r['target']))
                worst_miss = max(worst_miss, r['miss'])
                pr = r['person']
                leans.append(((pr.screen('shR')[0] + pr.screen('shL')[0]) - (pr.screen('hipR')[0] + pr.screen('hipL')[0])) / 2)
                ft = _feet_seen(r['animal'], r['dog_at'][0] + drift * i, r['dog_at'][1], size)
                if prev:
                    worst_slide = max([worst_slide] + [math.hypot(a_[0] - b_[0], a_[1] - b_[1]) for a_, b_ in zip(prev, ft) if a_[2] and b_[2]])
                prev = ft
            back = sum(leans) / len(leans)
            if worst_len > 1.0:
                bad.append(f'walk_dog: the lead changes its length by {worst_len:.1f} px')
            if worst_miss > 0.5:
                bad.append(f'walk_dog: the hand falls {worst_miss:.1f} px short of the lead')
            if back > -0.02 * height:
                bad.append(f'walk_dog: the person does not lean back against the pull (shoulders {back:.1f} px from over the hips)')
            if worst_slide > 0.5:
                bad.append(f'walk_dog: a planted foot of the dog slides {worst_slide:.2f} px')
            if verbose:
                print(f'  walk_dog: the lead keeps its length within {worst_len:.3f} px, the hand {worst_miss:.2f} px from its grip, '
                      f'the shoulders {-back:.1f} px behind the hips, the dog\'s worst slide {worst_slide:.3f} px')
    finally:
        C.LOG, C.FOCUS = keep
    return bad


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

# ---------------------------------------------------------------- animals with people and with each other
# Contact is solved, never guessed: the animal is measured first, then the hand, the nose or the bird is put ON the
# point; every function returns the two points that should meet and the px between them (`contact_report` reads it).
def measure(x, y, size, kind='dog', **kw):
    """the rig `animal(ctx, x, y, size, kind, ...)` would return, with nothing drawn: its anchors, to place a hand, a
    prop or a partner before either is drawn"""
    import cairo
    keep = C.LOG, C.FOCUS
    C.LOG = C.FOCUS = None
    try:
        return animal(cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)), x, y, size, kind, **dict(kw, shadow=False))
    finally:
        C.LOG, C.FOCUS = keep


def head_point(g, name='nose'):
    """a point of the head in rig units, from the rig alone (the side view): 'nose', 'mouth', 'crown', or 'lip' (the
    front of the lower lip, on the rim of the muzzle: where it takes food)"""
    p = g['p']
    hr, ml, mr = p['head'] * U, p['muzzle'] * U, p['muzzle_r'] * U
    u, v = {'nose': (hr * 0.5 + ml + mr, hr * 0.22), 'mouth': (hr * 0.5 + ml + mr * 0.3, hr * 0.22 + mr * 0.6),
            'crown': _crown(p), 'lip': (hr * 0.5 + ml + mr * 0.8, hr * 0.22 + mr * 0.6)}[name]
    c, s_ = math.cos(g['a_head']), math.sin(g['a_head'])
    return (g['head'][0] + u * c - v * s_, g['head'][1] + u * s_ + v * c)


def stretch(pose, v):
    """a pose with the head carried lower (v < 0: at -1 the lips are on the ground) or higher (v > 0, up to 1): what a
    neck does to bring the nose to a hand, a bowl or another nose. The feet stay where they are."""
    src = POSES[pose] if isinstance(pose, str) else pose
    po = {key: src.get(key, 0.0) for key in _POSE_KEYS}
    v = C.clamp(v, -1.0, 1.0)
    if v < 0:
        po['neck_down'] = C.mix(po['neck_down'], 1.0, -v)
    else:
        po['neck'] += 0.5 * v; po['head'] -= 0.3 * v
    return po


def head_to(kind, height, pose='stand', name='nose', **rig_kw):
    """how far the neck must `stretch` (v, -1..1) for a point of the head ('nose', 'mouth', 'crown') to be `height` rig
    units above the ground, and where that point then is: (v, (x, y)). Out of the neck's reach, v stops at -1 or 1."""
    at = lambda v: head_point(rig(kind, stretch(pose, v), **rig_kw), name)
    lo, hi = -1.0, 1.0
    if -at(lo)[1] >= height:
        return lo, at(lo)
    if -at(hi)[1] <= height:
        return hi, at(hi)
    for _ in range(30):
        mid = (lo + hi) / 2
        if -at(mid)[1] < height:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2, at((lo + hi) / 2)


def hand_to(build, x, y, height, target, pose='stand', yaw=0.0, arm=None, **joints):
    """the pose of a person of `motionkit.figure` who stands on (x, y), `height` px tall, with the middle of a palm ON
    the screen point `target`: pass it to `figure.person(ctx, x, y, height, build, pose, yaw=yaw)` (without t=, which
    would sway the hand off). yaw: 0 or 180 and the three-quarter views near them. Returns (pose, the arm 'R' or 'L',
    the px that are left when the point is out of the arm's reach)."""
    import copy
    from . import figure
    st = figure.STYLES[build] if isinstance(build, str) else build
    k = height / figure.stature(st)
    p = figure.named(pose, st, yaw=yaw) if isinstance(pose, str) else copy.deepcopy(pose)
    for key, v in joints.items():
        p[key] = {**p[key], **v} if isinstance(v, dict) and isinstance(p.get(key), dict) else v
    c = math.cos(math.radians(yaw))
    c = c if abs(c) > 0.2 else (0.2 if c >= 0 else -0.2)
    nm = arm or ('R' if c >= 0 else 'L')                         # the arm on the camera's side
    p['x'], p['y'], p['yaw'] = x, y, yaw
    f, v = (target[0] - x) / (k * c), (target[1] - y) / k
    best = None
    for _ in range(8):
        p['reach' + nm] = (f, v)
        hx, hy = figure.Rig(st, p, k).screen('hand' + nm)
        ex, ey = target[0] - hx, target[1] - hy
        gap = math.hypot(ex, ey)
        if best is not None and gap >= best[0]:                 # out of the arm's reach: asking for more only swings it about
            break
        best = (gap, (f, v))
        if gap < 0.02:
            break
        f += ex / (k * c); v += ey / k
    p['reach' + nm] = best[1]
    return p, nm, best[0]


def _stand_by(build, height, target, face, y, clear=None,
              tries=(('stand', dict(lean=6)), ('stand', dict(lean=30)), ('crouch', {}), ('kneel', dict(lean=20)), ('kneel', dict(lean=44)))):
    """where a person stands and how (upright, bent over, crouching, kneeling) to lay a hand on `target` with a bent
    arm: (x, pose name, joints, arm, gap). face +1: the person faces right. clear: a screen x that no foot or knee of
    the person may pass (the animal's nose: nobody stands in an animal)."""
    from . import figure
    st = figure.STYLES[build] if isinstance(build, str) else build
    k = height / figure.stature(st)
    yaw = 0.0 if face > 0 else 180.0
    nm = 'R' if face > 0 else 'L'
    arm = (st['build']['upper'] + st['build']['fore']) * k
    best = None
    for name, joints in tries:
        p0 = figure.named(name, st, yaw=yaw)
        p0.update(joints); p0['x'], p0['y'], p0['yaw'] = 0.0, 0.0, yaw
        r0 = figure.Rig(st, p0, k)
        sx, sy = r0.screen('sh' + nm)
        dy = (target[1] - y) - sy
        dx = C.clamp(math.sqrt(max((arm * 0.86) ** 2 - dy ** 2, 0.0)), arm * 0.3, arm * 0.66)
        px = target[0] - face * dx - sx
        if clear is not None:                                   # step back until the toes and the knees are clear
            front = max(face * r0.screen(j + s_)[0] for j in ('toe', 'knee') for s_ in 'RL') + 0.03 * height
            px = face * min(face * px, face * clear - front)
        pose, nm, gap = hand_to(build, px, y, height, target, name, yaw, **joints)
        p_ = dict(pose); p_['x'], p_['y'], p_['yaw'] = px, y, yaw
        bent = figure.Rig(st, p_, k).J['anglesarm' + nm][2]
        if best is None or gap < best[4] - 0.05:
            best = (px, name, joints, nm, gap)
        if gap < 0.3 and bent > 16.0:
            break
    return best


def pet(ctx, x, y, size, kind='dog', height=None, build='pop', where='head', u=1.0, t=0.0, flip=False, pose=None,
        expr=None, face='happy', **kw):
    """a person pets an animal: the hand comes down on its head (where='head'; on the nose when the head is out of
    reach) or on its back ('back': the person stands beyond it), and the animal leans into the hand. x, y: the ground
    under the animal; height: the person's height in px (None: to scale, 1.7 m). u 0..1: at 0 the arm hangs, at 0.5
    the hand lands, by 0.9 the head has come up under it; t strokes. kw goes to `animal`. Returns dict(animal=,
    person=, hand=, on=, pad=, gap=): the palm, the point under it, and the px between them (None before it lands)."""
    from . import figure
    fl = -1.0 if flip else 1.0
    height = height or size / SCALE[kind] * 1.7
    st = figure.STYLES[build] if isinstance(build, str) else build
    hk = height / figure.stature(st)
    pad = st['build']['hand'] * hk * 0.22                       # the palm lies on the coat, not in it
    back = where == 'back'
    pose = pose or ('sit' if kind in ('dog', 'cat', 'fox') and not back else 'stand')
    land, press = C.smooth(C.clamp(u / 0.5)), C.smooth(C.clamp((u - 0.5) / 0.4))
    expr = expr or acting([(0.0, 'neutral'), (0.5, 'happy')], u, dur=0.3)
    akw = dict(kw, pose=pose, t=t, flip=flip, expr=expr)
    names = ['perch'] if back else (['crown', 'nose'] if where == 'head' else [where])
    rest = measure(x, y, size, kind, **akw)
    spot = None
    for name in names:                                          # where the person stands is settled on the pose at its fullest
        a0 = anchor(rest, name)
        lean1 = None if back else (a0[0], a0[1] - pad, 1.0)
        a1 = anchor(measure(x, y, size, kind, lean_to=lean1, **akw), name)
        tgt = (a1[0], a1[1] - pad)
        spot = _stand_by(build, height, tgt, fl if back else -fl, y, clear=None if back else anchor(rest, 'nose')[0])
        if spot[4] < 0.3:
            break
    px, pname, joints, nm, _ = spot
    yaw = 0.0 if (fl if back else -fl) > 0 else 180.0
    lean_now = None if back else (a0[0], a0[1] - pad, press * (0.84 + 0.16 * math.sin(t * 3.1)))
    now = anchor(measure(x, y, size, kind, lean_to=lean_now, **akw), name)
    on = now
    p0 = figure.named(pname, st, yaw=yaw); p0.update(joints); p0['x'], p0['y'], p0['yaw'] = px, y, yaw
    hang = figure.Rig(st, p0, hk).screen('hand' + nm)            # the hand before it reaches out
    if back:                                                    # up from behind the animal, then down onto its back
        way = (on[0], on[1] - pad - 0.14 * height)
        tgt = C_mid(hang, way, C.smooth(C.clamp(land / 0.6))) if land < 0.6 else C_mid(way, (on[0], on[1] - pad), C.smooth((land - 0.6) / 0.4))
    else:
        tgt = (C.mix(hang[0], on[0], land), C.mix(hang[1], on[1] - pad, land) - math.sin(math.pi * land) * 0.06 * height)
    pp, nm, miss = hand_to(build, px, y, height, tgt, pname, yaw, nod=14, **joints)
    draw_p = lambda: figure.person(ctx, px, y, height, build, pp, yaw=yaw, expr=face)
    if back:                                                    # the person stands beyond the animal; the forearm comes over its back
        pr = draw_p()
        g = animal(ctx, x, y, size, kind, lean_to=lean_now, **akw)
        over = C.clamp((land - 0.4) / 0.2)                      # the arm comes into sight while the hand is still above the back
        if over > 0:
            ctx.push_group(); figure.arms_over(ctx, draw_p, pr, sides=nm); ctx.pop_group_to_source(); ctx.paint_with_alpha(over)
    else:
        g = animal(ctx, x, y, size, kind, lean_to=lean_now, **akw)
        pr = draw_p()
    hand = pr.screen('hand' + nm)
    return dict(animal=g, person=pr, hand=hand, on=on, pad=pad, arm=nm, name=name, redraw=lambda c: animal(c, x, y, size, kind, lean_to=lean_now, **akw),
                gap=None if u < 0.5 else max(0.0, math.hypot(hand[0] - on[0], hand[1] - on[1]) - pad))


def feed(ctx, x, y, size, kind='horse', height=None, build='pop', u=1.0, t=0.0, flip=False, pose='stand', food='accent',
         face='happy', **kw):
    """a person feeds an animal from the hand: the open hand comes out with a piece of food on it, the neck stretches
    until the lips are on it, then the animal chews. x, y: the ground under the animal; height: the person's height in
    px (None: to scale). u 0..1: by 0.35 the hand is out, by 0.7 the mouth is on it, then it chews; food: a brand
    colour name. kw goes to `animal`. Returns dict(animal=, person=, hand=, on=, pad=, gap=) like `pet`."""
    from . import figure
    fl = -1.0 if flip else 1.0
    k = size / U
    height = height or size / SCALE[kind] * 1.7
    st = figure.STYLES[build] if isinstance(build, str) else build
    hk = height / figure.stature(st)
    fr = st['build']['hand'] * hk * 0.3                         # the piece of food, and so the gap from palm to lips
    seed = kw.get('seed', 0)
    q0 = head_point(rig(kind, pose, t=t, seed=seed), 'lip')
    want = C.clamp(C.mix(-q0[1] * k, height * 0.5, 0.55), height * 0.2, height * 0.9)     # between the mouth's own height and the person's waist, within the arm's reach
    v1, q1 = head_to(kind, want / k, pose, 'lip', t=t, seed=seed)
    m1 = (x + fl * q1[0] * k, y + q1[1] * k)                     # where the lips will be
    spot = _stand_by(build, height, (m1[0], m1[1] + fr), -fl, y, clear=m1[0] + fl * max(KINDS[kind]['muzzle_r'] * size * 0.2, 0.1 * height))
    px, pname, joints, nm, _ = spot
    yaw = 0.0 if -fl > 0 else 180.0
    out, come = C.smooth(C.clamp(u / 0.35)), C.smooth(C.clamp((u - 0.25) / 0.45))
    eat = C.clamp((u - 0.7) / 0.08)
    p0 = figure.named(pname, st, yaw=yaw); p0.update(joints); p0['x'], p0['y'], p0['yaw'] = px, y, yaw
    hang = figure.Rig(st, p0, hk).screen('hand' + nm)
    tgt = (C.mix(hang[0], m1[0], out), C.mix(hang[1], m1[1] + fr, out))
    arm = dict(joints.get('arm' + nm, {}), pron=-90, wrist=-8)
    pp, nm, miss = hand_to(build, px, y, height, tgt, pname, yaw, nod=10, **{**joints, 'arm' + nm: arm, 'hand' + nm: 'flat'})
    pr = figure.person(ctx, px, y, height, build, pp, yaw=yaw, expr=face)
    hand = pr.screen('hand' + nm)
    if u < 0.86:                                                # the food lies on the palm until it is eaten
        look.block(ctx, lambda: (ctx.new_sub_path(), ctx.arc(hand[0], hand[1] - fr * 0.9, fr * 0.8 * (1 - C.clamp((u - 0.74) / 0.12)) + 0.01, 0, TAU)), food, shadow=False)
    akw = dict(dict(expr=acting([(0.0, 'neutral'), (0.7, 'happy')], u, dur=0.2)), pose=stretch(pose, v1 * come), t=t, flip=flip,
               chew=eat * (0.6 + 0.4 * math.sin(t * 9.0)) if eat else 0.0, **kw)
    g = animal(ctx, x, y, size, kind, **akw)
    on = head_point(g, 'lip')
    on = (x + fl * on[0] * k, y + on[1] * k)
    return dict(animal=g, person=pr, hand=hand, on=on, pad=fr, arm=nm, name='lip', redraw=lambda c: animal(c, x, y, size, kind, **akw),
                gap=None if u < 0.7 else max(0.0, math.hypot(hand[0] - on[0], hand[1] - on[1]) - fr))


def sniff(ctx, x, y, a, b, u=1.0, t=0.0, where='nose'):
    """two animals greet. a and b are keyword sets for `animal` (kind=, size=, and what else it takes); x, y is the
    ground under the place they meet. where='nose': they face each other and the necks stretch until the noses touch,
    at a height both can reach. where='tail': b stands behind a and sniffs under its tail, and a looks round at it
    (for kinds that carry the tail off the rump: a dog, a cat, a fox; a horse's tail hangs over the spot).
    u 0..1 stretches the necks (the feet do not move). Returns dict(a=, b=, hand=, on=, gap=): the two points and the
    px between them."""
    a, b = dict(a), dict(b)
    (ka, kb), (pa, pb) = (a['size'] / U, b['size'] / U), (a.pop('pose', 'stand'), b.pop('pose', 'stand'))
    ra, rb = dict(t=t, seed=a.get('seed', 0)), dict(t=t, seed=b.get('seed', 0))
    e = C.smooth(C.clamp(u))
    if where == 'nose':
        ha, hb = -head_point(rig(a['kind'], pa, **ra), 'nose')[1] * ka, -head_point(rig(b['kind'], pb, **rb), 'nose')[1] * kb
        top = min(-head_to(a['kind'], 1e9, pa, **ra)[1][1] * ka, -head_to(b['kind'], 1e9, pb, **rb)[1][1] * kb)
        h = min((ha + hb) / 2, top)                              # a height both noses reach
        (va, qa), (vb, qb) = head_to(a['kind'], h / ka, pa, **ra), head_to(b['kind'], h / kb, pb, **rb)
        da = lambda c: animal(c, x - qa[0] * ka, y, pose=stretch(pa, va * e), t=t, **a)
        db = lambda c: animal(c, x + qb[0] * kb, y, pose=stretch(pb, vb * e), t=t, flip=True, **b)
        ga, gb = da(ctx), db(ctx)
        p1, p2 = anchor(ga, 'nose'), anchor(gb, 'nose')
    else:
        g0 = rig(a['kind'], pa, **ra)
        spot = (g0['tail'][0][0] - 0.03 * U, g0['tail'][0][1] + g0['rump'] * 0.5)      # under the root of the tail
        vb, qb = head_to(b['kind'], -spot[1] * ka / kb, pb, **rb)
        xa = x - spot[0] * ka
        xb = x - qb[0] * kb
        db = lambda c: animal(c, xb, y, pose=stretch(pb, vb * e), t=t, **b)
        da = lambda c: animal(c, xa, y, pose=pa, t=t, turn=50.0 * e, **a)
        gb, ga = db(ctx), da(ctx)
        p1, p2 = (xa + spot[0] * ka, y + spot[1] * ka), anchor(gb, 'nose')
    return dict(a=ga, b=gb, hand=p2, on=p1, gap=math.hypot(p1[0] - p2[0], p1[1] - p2[1]), redraw=(da, db))


def in_file(n, x, y, size, dist, kind='dog', gap=None, yaw=0.0, pitch=0.0, sizes=None, gait='walk', seed=1):
    """follow the leader: n animals in single file on one line of ground, the leader at x, y after `dist` px, every
    follower `gap` px behind the one ahead and out of step with it, at any `yaw` and `pitch` (see `animal`). Returns
    keyword sets, far ones first, and every foot stays planted:
    `for a in animals.in_file(4, x0, y, 90, d, yaw=30, pitch=12): animals.animal(ctx, t=t, **a)`"""
    out = []
    back = 0.0
    for i in range(n):
        sz = size * (sizes[i] if sizes else 1.0)
        if i:
            back += gap if gap is not None else (KINDS[kind]['body'] + 1.25) * (sz + prev) / 2
        dx, dy = travel(dist - back, yaw, pitch)
        out.append(dict(kind=kind, x=x + dx, y=y + dy, size=sz, dist=dist + i * 0.37 * stride_of(kind, sz, gait), gait=gait,
                        yaw=yaw, pitch=pitch, seed=seed + i * 3))
        prev = sz
    return sorted(out, key=lambda a: a['y'])


def land_on(ctx, rig_, t, t0, dur=1.2, start=(-420.0, -300.0), size=None, kind='songbird', where='perch', seed=0, **kw):
    """a bird flies down onto the animal `animal(...)` just drew (pass what it returned) and rides there: from t0 it
    glides for `dur` seconds from `start` (px from the landing point) to the `where` anchor, then it perches on that
    point frame after frame, wherever the animal carries it. size: the bird's height in px. Returns dict(bird=(x, y)
    under its feet, on=, gap=): gap is None while it is in the air."""
    on = anchor(rig_, where)
    size = size or rig_['size'] * 0.3
    k = size / U
    fl = start[0] > 0
    if t < t0 + dur:
        lift = (BIRDS[kind]['cy'] + 14) * k                       # the middle of the body above the feet
        bx, by, tilt = glide(t, t0, dur, (on[0] + start[0], on[1] + start[1]), (on[0], on[1] + lift), lift=0.12)
        u = C.clamp((t - t0) / dur)
        bird(ctx, bx, by, size, kind, mode='fly', t=t, tilt=tilt * (1 - u), flap=None if u < 0.8 else 0.25, flip=fl, seed=seed, **kw)
        return dict(bird=(bx, by - lift), on=on, gap=None)
    bird(ctx, on[0], on[1], size, kind, mode='perch', t=t, flip=fl, seed=seed, shadow=False, **kw)
    return dict(bird=on, on=on, gap=0.0)


def fetch(ctx, x, y, size, t, kind='dog', height=None, build='pop', far=None, flip=False, toy='primary', face='happy', **kw):
    """a game of fetch, second by second: a person who stands on x, y throws a ball; the animal watches it, gathers,
    gallops out with its feet planted, halts, takes the ball in its mouth, turns round toward the camera, gallops back
    and sits with the ball. t: seconds since the wind-up began ('end' in the result says when it is over). far: px from
    the animal to where the ball lands (None: five and a half times its size). Returns dict(dog=, person=, toy=(x, y),
    held='hand' | 'air' | 'ground' | 'mouth', phase=, at=(the animal's x, px covered, heading), end=, gap=): gap is
    the px between the mouth and the ball in the frames round the moment it is taken (None at other times)."""
    from . import figure
    fl = -1.0 if flip else 1.0
    k = size / U
    height = height or size / SCALE[kind] * 1.7
    st = figure.STYLES[build] if isinstance(build, str) else build
    hk = height / figure.stature(st)
    rb = max(size * 0.1, 3.0)                                   # the ball
    seed = kw.get('seed', 0)
    x0 = x + fl * (size * 1.0 + height * 0.16)                  # where the animal waits and where it comes back to
    far = far or size * 5.5
    xt = x0 + fl * far                                          # where the ball lands
    v = 2.3 * stride_of(kind, size, 'gallop')                   # px a second at a gallop
    t_rel, t_fly, t_grab = 0.5, 0.9, 3.0
    for _ in range(4):                                          # the halt is where the mouth reaches the ball; the reach sways a little with time
        v_pick, q = head_to(kind, rb / k, 'stand', 'mouth', t=t_grab, seed=seed)
        D = far - q[0] * k
        t1 = max(0.8, t_rel + t_fly + 0.15 - D / v)             # off as the ball leaves the hand; there after it has landed
        t2 = t1 + D / v + 0.15
        t3 = t2 + 0.45
        t_grab = t3 + 0.3
    xs = x0 + fl * D                                            # where it halts
    xb = x + fl * (height * 0.14 + head_point(rig(kind), 'nose')[0] * k + size * 0.2)     # back, and clear of the person's feet
    D2 = abs(xs - xb)
    t4 = t3 + 0.6; t5 = t4 + 0.75; t6 = t5 + 0.25 + D2 / v + 0.15; t7 = t6 + 0.45; end = t7 + 0.5
    mood = acting([(0.0, 'neutral'), (t5, 'happy')], t, dur=0.3)
    run = lambda tau: v * tau * tau / 0.6 if tau < 0.3 else v * (tau - 0.15)     # it gets up to speed in 0.3 s
    # the person: the arm goes back, comes over, lets go at t_rel and falls to the side
    yaw_p = 0.0 if fl > 0 else 180.0
    nm = 'R' if fl > 0 else 'L'
    p0 = figure.named('stand', st, yaw=yaw_p); p0['x'], p0['y'], p0['yaw'] = x, y, yaw_p
    r0 = figure.Rig(st, p0, hk)
    sx, sy = r0.screen('sh' + nm)
    hang = r0.screen('hand' + nm)
    arm = (st['build']['upper'] + st['build']['fore']) * hk
    def hand_at(tt):                                            # an arc round the shoulder; a shoulder goes 60 degrees back, no further
        if tt < 0.22:
            a = C.mix(8.0, -40.0, C.smooth(tt / 0.22))
        elif tt < t_rel:
            a = C.mix(-40.0, 118.0, ((tt - 0.22) / (t_rel - 0.22)) ** 1.6)
        else:
            a = C.mix(118.0, 8.0, C.smooth(C.clamp((tt - t_rel) / 0.5)))
        r_ = arm * C.mix(0.96, 0.86, C.smooth(C.clamp((a + 40.0) / 60.0)))
        w = C.smooth(C.clamp((tt - t_rel - 0.25) / 0.3)) if tt > t_rel else C.smooth(C.clamp(1 - tt / 0.12))
        pt = (sx + fl * r_ * math.sin(math.radians(a)), sy + r_ * math.cos(math.radians(a)))
        return C_mid(pt, hang, w)
    throw_lean = lambda tt: C.mix(-5.0, 9.0, C.smooth(C.clamp((tt - 0.15) / 0.4))) * (1 - C.smooth(C.clamp((tt - 0.7) / 0.5)))
    pp, nm, _ = hand_to(build, x, y, height, hand_at(t), 'stand', yaw_p, lean=throw_lean(t))
    pr = figure.person(ctx, x, y, height, build, pp, yaw=yaw_p, expr=face)
    hand = pr.screen('hand' + nm)
    # the ball before the mouth has it
    rel = figure.Rig(st, hand_to(build, x, y, height, hand_at(t_rel), 'stand', yaw_p, lean=throw_lean(t_rel))[0], hk).screen('hand' + nm)
    if t < t_rel:
        ball, held = hand, 'hand'
    elif t < t_rel + t_fly:
        s_ = (t - t_rel) / t_fly
        ball, held = (C.mix(rel[0], xt, s_), C.mix(rel[1], y - rb, s_) - 4 * s_ * (1 - s_) * size * 1.1), 'air'
    else:
        ball, held = (xt, y - rb), 'ground'
    # the animal
    akw = dict(kw, t=t, seed=seed)
    h_out, h_back = (0.0 if fl > 0 else 180.0), (180.0 if fl > 0 else 0.0)
    watch = lambda amt: None if amt <= 0 else (ball[0], ball[1], amt)
    gap = None
    if t < t1 - 0.25:
        phase, at = 'wait', (x0, 0.0, h_out)
        g = animal(ctx, x0, y, size, kind, yaw=h_out, look_to=watch(1.0), expr=mood, **akw)
    elif t < t2:
        d = run(max(0.0, t - t1)) if t >= t1 else 0.0
        d = min(d, D)
        phase, at = ('gather' if t < t1 else 'run out'), (x0 + fl * d, d, h_out)
        g = animal(ctx, at[0], y, size, kind, yaw=h_out, dist=d, gait='gallop', settle=C.clamp((t1 - t) / 0.25),
                   look_to=watch(C.clamp((D - d) / (1.5 * size))), expr=mood, **akw)
    elif t < t3:
        phase, at = 'halt', (xs, D, h_out)
        g = animal(ctx, xs, y, size, kind, yaw=h_out, dist=D, gait='gallop', settle=(t - t2) / 0.45, expr=mood, **akw)
    elif t < t4:
        phase, at = 'pick up', (xs, D, h_out)
        g = animal(ctx, xs, y, size, kind, yaw=h_out, pose=stretch('stand', v_pick * math.sin(math.pi * (t - t3) / 0.6) ** 2), expr=mood, **akw)
        if abs(t - t_grab) < 0.021:
            gap = math.hypot(anchor(g, 'mouth')[0] - xt, anchor(g, 'mouth')[1] - (y - rb))
    elif t < t5:
        phase, at = 'turn', (xs, D, h_out + fl * 180.0 * C.inout((t - t4) / 0.75))
        g = animal(ctx, xs, y, size, kind, yaw=at[2], expr=mood, **akw)
    elif t < t6:
        d = min(run(max(0.0, t - t5 - 0.25)), D2)
        phase, at = ('gather' if t < t5 + 0.25 else 'run back'), (xs - fl * d, D + d, h_back)
        g = animal(ctx, at[0], y, size, kind, yaw=h_back, dist=d, gait='gallop', settle=C.clamp((t5 + 0.25 - t) / 0.25), expr=mood, **akw)
    elif t < t7:
        phase, at = 'halt', (xb, D + D2, h_back)
        g = animal(ctx, xb, y, size, kind, yaw=h_back, dist=D2, gait='gallop', settle=(t - t6) / 0.45, expr=mood, **akw)
    else:
        phase, at = 'sit', (xb, D + D2, h_back)
        g = animal(ctx, xb, y, size, kind, yaw=h_back, pose=blend('stand', 'sit', (t - t7) / 0.5), expr=mood, **akw)
    if t >= t_grab:
        ball, held = anchor(g, 'mouth'), 'mouth'
    look.block(ctx, lambda: (ctx.new_sub_path(), ctx.arc(ball[0], ball[1], rb, 0, TAU)), toy, shadow=False)
    if held == 'hand':
        figure.hand_over(ctx, pr, nm)
    return dict(dog=g, person=pr, toy=ball, held=held, phase=phase, at=at, end=end, gap=gap, grab=t_grab, ball=rb,
                times=dict(release=t_rel, land=t_rel + t_fly, grab=t_grab))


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
    pn = [nm for nm in POSES if nm != 'bow']; cw, chh = 290, 250; rows = ('dog', 'cat', 'horse', 'cow')
    cols = pn + ['blend .33', 'blend .66', 'chew', 'talk', 'bow']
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
    # the turn-around: one animal every 15 degrees, from the side to the front and on, and round by the back
    n = 12; cw, chh = 160, 190
    rows = (('dog', 1), ('cat', 1), ('horse', 1), ('cow', 1), ('dog', -1), ('horse', -1))
    s, ctx = _page(cw * n, chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, (kd, sgn) in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 50
            _band(ctx, 0, y0, cw * n, chh, gy - 12)
            for i in range(n):
                animal(ctx, i * cw + cw / 2, gy, 72 if kd == 'cat' else 76, kd, yaw=sgn * i * 15.0, pitch=10.0, t=0.4 + i * 0.1, seed=1)
            look.label(ctx, f'{kd}, yaw 0 to {sgn * 165} by 15, pitch 10: ' + ('the side, three-quarter, the front, and on to the other side' if sgn > 0 else
                       'the side, three-quarter from behind, straight away, and on'), 12, gy + 36, 14, align='l')
    s.write_to_png(base + '-turn.png'); made.append(base + '-turn.png')
    # three-quarter: a cycle walked toward the camera and away from it; the animal moves by travel(), the feet stay planted
    n = 9; cw, chh = 213, 230
    rows = (('dog', 'walk', 35.0), ('horse', 'trot', 30.0), ('cat', 'walk', -35.0), ('dog', 'trot', 145.0), ('horse', 'walk', -150.0))
    s, ctx = _page(cw * n, chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, (kd, gt, yw) in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 58
            _band(ctx, 0, y0, cw * n, chh, gy - 26)
            size = 70 if kd == 'cat' else 76
            Ls = stride_of(kd, size, gt)
            for i in range(n):
                dx, dy = travel(Ls * i / n - Ls / 2, yw, 12.0)
                animal(ctx, i * cw + cw * 0.5 + dx, gy + dy, size, kd, dist=Ls * i / n, gait=gt, yaw=yw, pitch=12.0, t=i / n, seed=1)
            look.label(ctx, f'{kd} {gt} at yaw {yw:g}, pitch 12 ({"toward" if yw > 0 else "away from"} the camera): one cycle, moved by travel(dist, yaw, pitch)',
                       12, gy + 44, 14, align='l')
    s.write_to_png(base + '-threequarter.png'); made.append(base + '-threequarter.png')
    # what follows late: mane, tail, ears and belly in a gait; a look at a point; idling
    n = 10; cw, chh = 192, 256
    rows = (('horse', 'trot'), ('dog', 'trot'), ('dog', 'look'), ('cat', 'idle'))
    idle_t = (0.0, 0.05, 0.08, 0.12, 0.9, 1.85, 2.8, 3.4, 3.48, 3.56)
    s, ctx = _page(cw * n, chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, (kd, what) in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 64
            _band(ctx, 0, y0, cw * n, chh, gy)
            size = 96 if kd == 'horse' else 88
            for i in range(n):
                cx = i * cw + cw * 0.45
                if what in GAITS:
                    Ls = stride_of(kd, size, what)
                    animal(ctx, cx, gy, size, kd, dist=Ls * i / n, gait=what, t=i / n, seed=1)
                elif what == 'look':
                    a = -0.55 + i * 0.37                         # the point goes from low in front, over the head, to behind it
                    pt = (cx + size * 0.3 + size * 0.86 * math.cos(a), gy - size * 1.02 - size * 0.86 * math.sin(a))
                    animal(ctx, cx - size * 0.15, gy, size, kd, look_to=pt, t=0.5, seed=1)
                    look.block(ctx, lambda: (ctx.new_sub_path(), ctx.arc(pt[0], pt[1], 6, 0, TAU)), 'primary', shadow=False)
                else:
                    animal(ctx, cx + cw * 0.17, gy, size * 0.86, kd, pose='sit', t=idle_t[i], seed=0)
                    look.label(ctx, f't = {idle_t[i]:g}', cx + cw * 0.17, gy + 24, 14)
            cap = {'trot': f'{kd} trot: ' + ('the mane lifts lock after lock, the tail streams and its end swings after its root' if kd == 'horse' else
                                              'the ears swing after the nod, the end of the tail follows its root, the belly comes down after the feet'),
                   'look': 'look_to=(x, y): the neck does part of the turn, the head most of the rest, the eye the last bit; a point behind brings the head round',
                   'idle': 'idle: it blinks (here at t = 0.05 to 0.12 and at 3.48) and breathes with the belly; the feet, the shoulders and the hips do not move'}[what]
            look.label(ctx, cap, 12, gy + (48 if what == 'idle' else 30), 14, align='l')
    s.write_to_png(base + '-follow.png'); made.append(base + '-follow.png')
    # with a person: petting and feeding; the hand is solved onto the animal, the animal leans in or stretches to it
    W, chh = 1920, 320
    rows = (('pet', 'dog', 80, dict(where='head')), ('pet', 'dog', 80, dict(where='back', flip=True)), ('pet', 'horse', 170, dict(where='head')),
            ('pet', 'cat', 62, dict(where='head', height=250, build='cute', flip=True)), ('feed', 'horse', 170, dict(flip=True)), ('feed', 'goat', 100, {}))
    s, ctx = _page(W, chh * len(rows) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri, (fn, kd, size, kw) in enumerate(rows):
            y0 = (bi * len(rows) + ri) * chh; gy = y0 + chh - 70
            _band(ctx, 0, y0, W, chh, gy)
            for i, u in enumerate((0.0, 0.3, 0.6, 1.0)):
                x = i * 480 + (300 if kw.get('flip') else 180) + (0 if kd != 'horse' else (-30 if kw.get('flip') else 10))
                res = (pet if fn == 'pet' else feed)(ctx, x, gy, size, kd, u=u, t=0.4 + i * 0.5, **kw)
                look.label(ctx, f'u = {u:g}' + ('' if res['gap'] is None else f': {res["gap"]:.1f} px from the {res["name"]}'), i * 480 + 240, gy + 24, 14)
            look.label(ctx, f"{fn}(ctx, x, y, {size}, '{kd}'" + ''.join(f', {k_}={v_!r}' for k_, v_ in kw.items()) + ', u=u)', 12, gy + 52, 14, align='l')
    s.write_to_png(base + '-people.png'); made.append(base + '-people.png')
    # fetch: one game, twelve moments
    cw, chh = 640, 250
    s, ctx = _page(cw * 3, chh * 4 * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        probe = fetch(_page(8, 8)[1], 0.0, 0.0, 56, 0.0)
        tg, te = probe['grab'], probe['end']
        for i, t_ in enumerate((0.3, 0.5, 0.9, 1.3, tg - 0.55, tg, tg + 0.3, tg + 0.62, tg + 0.86, tg + 1.6, te - 0.75, te)):
            y0 = (bi * 4 + i // 3) * chh; gy = y0 + chh - 46; x0 = (i % 3) * cw
            _band(ctx, x0, y0, cw, chh, gy)
            res = fetch(ctx, x0 + 70, gy, 56, t_)
            look.label(ctx, f't = {t_:.2f} s: {res["phase"]}, the ball is ' + {'hand': 'in the hand', 'air': 'in the air', 'ground': 'on the ground', 'mouth': 'in the mouth'}[res['held']],
                       x0 + 14, gy + 30, 14, align='l')
    s.write_to_png(base + '-fetch.png'); made.append(base + '-fetch.png')
    # animal with animal: a greeting, a play bow, follow the leader, a bird that lands on a back
    cw, chh = 640, 270
    pairs = ((dict(kind='dog', size=92), dict(kind='dog', size=80, coat='secondary'), 'nose'), (dict(kind='dog', size=92), dict(kind='cat', size=54), 'nose'),
             (dict(kind='horse', size=128), dict(kind='goat', size=66), 'nose'), (dict(kind='dog', size=92), dict(kind='dog', size=84, coat='secondary'), 'tail'))
    s, ctx = _page(cw * 3, chh * 7 * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        for ri in range(7):
            y0 = (bi * 7 + ri) * chh; gy = y0 + chh - 70
            _band(ctx, 0, y0, cw * 3, chh, gy if ri != 5 else gy - 40)
            if ri < 4:
                a, b_, wh = pairs[ri]
                for i, u in enumerate((0.0, 0.5, 1.0)):
                    res = sniff(ctx, i * cw + cw * (0.62 if a['kind'] == 'horse' else 0.5), gy, a, b_, u=u, t=0.4 + i, where=wh)
                    look.label(ctx, f'u = {u:g}: {res["gap"]:.1f} px apart', i * cw + cw / 2, gy + 24, 14)
                look.label(ctx, f"sniff(ctx, x, y, {a['kind']}, {b_['kind']}, u=u, where='{wh}')", 12, gy + 52, 14, align='l')
            elif ri == 4:
                for i, u in enumerate((0.0, 0.5, 1.0)):
                    animal(ctx, i * cw + cw / 2 - 120, gy, 92, 'dog', pose=blend('stand', 'bow', u), expr='happy', t=0.3 + i, seed=1)
                    animal(ctx, i * cw + cw / 2 + 120, gy, 84, 'dog', pose=blend('stand', 'bow', max(0.0, u * 2 - 1)), expr='happy', t=0.5 + i, flip=True, coat='secondary', seed=2)
                    look.label(ctx, f"blend('stand', 'bow', {u:g})", i * cw + cw / 2, gy + 24, 14)
                look.label(ctx, "a play bow: the pose 'bow' (elbows down, rump up, tail up), eased with blend; the second dog answers", 12, gy + 52, 14, align='l')
            elif ri == 5:
                for i in range(3):
                    d = 40.0 + i * 23.0
                    for a in in_file(4, i * cw + 400, gy - 30, 84, d, kind='pig', sizes=(1.0, 0.56, 0.56, 0.56), yaw=24.0, pitch=13.0):
                        animal(ctx, t=0.3 + i, **a)
                look.label(ctx, 'in_file(4, x, y, size, dist, sizes=(1, .56, .56, .56), yaw=24, pitch=13): follow the leader, 23 px further on in each picture, every foot planted', 12, gy + 46, 14, align='l')
            else:
                for i, t_ in enumerate((0.25, 0.75, 1.1, 1.25, 2.2)):
                    x = 200 + i * 384
                    g = animal(ctx, x, gy, 104, 'cow', pose='eat' if i < 4 else 'stand', chew=1.0 if i < 4 else 0.0, t=t_, seed=3)
                    land_on(ctx, g, t_, 0.0, 1.2, start=(-130.0, -52.0), size=40)
                    look.label(ctx, f't = {t_:g}', x, gy + 24, 14)
                look.label(ctx, "land_on(ctx, rig, t, t0=0, dur=1.2): the bird glides to anchor(rig, 'perch'), then rides there", 12, gy + 52, 14, align='l')
    s.write_to_png(base + '-pairs.png'); made.append(base + '-pairs.png')
    # round 3: the new animals, each at the size a film would use, and how each one moves
    W = 1920
    rows_h = (360, 240, 240, 300, 240, 300, 290)
    s, ctx = _page(W, sum(rows_h) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        y0 = bi * sum(rows_h)
        hs = iter(rows_h)
        h = next(hs); gy = y0 + h - 70                      # the line-up
        _band(ctx, 0, y0, W, h, gy)
        for x, nm, draw in ((150, 'rabbit', lambda: animal(ctx, 150, gy, 110, 'rabbit', t=0.4, seed=1)),
                            (400, 'squirrel', lambda: animal(ctx, 420, gy, 90, 'squirrel', t=0.8, seed=2)),
                            (650, 'turtle', lambda: animal(ctx, 650, gy, 95, 'turtle', yaw=25.0, pitch=10.0, t=0.3)),
                            (840, 'frog', lambda: frog(ctx, 840, gy, 130, t=0.6)),
                            (1020, 'chicken', lambda: bird(ctx, 1020, gy, 200, 'chicken', t=0.5)),
                            (1225, 'penguin', lambda: upright(ctx, 1225, gy, 230, 'penguin', yaw=20.0, t=0.4)),
                            (1420, 'owl', lambda: upright(ctx, 1420, gy, 200, 'owl', yaw=15.0, t=0.7)),
                            (1710, 'elephant', lambda: animal(ctx, 1710, gy, 190, 'elephant', yaw=20.0, pitch=8.0, t=0.5, seed=3))):
            draw()
            look.label(ctx, f'{nm} ({SCALE[nm]:g} m)', x, gy + 30, 15)
        look.label(ctx, "animal(ctx, x, y, size, 'rabbit' | 'squirrel' | 'turtle' | 'elephant'), frog(...), bird(..., 'chicken'), upright(..., 'penguin' | 'owl'); SCALE in metres",
                   12, gy + 56, 14, align='l')
        y0 += h
        for kd in ('rabbit', 'squirrel'):                     # a bound: the hind feet land ahead of where the forefeet were
            h = next(hs); gy = y0 + h - 52
            _band(ctx, 0, y0, W, h, gy)
            size = 84 if kd == 'rabbit' else 70
            Ls = stride_of(kd, size, 'hop')
            for i in range(8):
                animal(ctx, i * 240 + 130, gy, size, kd, dist=Ls * i / 8, gait='hop', t=i / 8, seed=1)
                look.label(ctx, f'{i}/8', i * 240 + 130, gy + 22, 13)
            look.label(ctx, f"{kd} gait='hop': one bound of {Ls:.0f} px in 8 steps; every foot leaves the ground, the stance feet stay planted", 12, gy + 42, 14, align='l')
            y0 += h
        h = next(hs); gy = y0 + h - 52                      # the elephant: the trunk swings after the head
        _band(ctx, 0, y0, W, h, gy)
        Ls = stride_of('elephant', 150, 'walk')
        for i in range(6):
            animal(ctx, i * 320 + 150, gy, 150, 'elephant', dist=Ls * i / 6, gait='walk', yaw=15.0, pitch=6.0, t=i / 6, seed=3)
        look.label(ctx, f"elephant walking at yaw 15: the trunk swings late, after the head, and the ears flap; {Ls:.0f} px a stride", 12, gy + 42, 14, align='l')
        y0 += h
        h = next(hs); gy = y0 + h - 52                      # the turtle: a walk, its head drawn in, from behind
        _band(ctx, 0, y0, W, h, gy)
        Ls = stride_of('turtle', 100, 'walk')
        for i, (lab_, kw) in enumerate((('walk 0/3', dict(dist=0.0)), ('walk 1/3', dict(dist=Ls / 3)), ('walk 2/3', dict(dist=Ls * 2 / 3)),
                                        ("pose 'shy' .5", dict(pose=dict(shy=0.5))), ("pose 'shy' 1", dict(pose=dict(shy=1.0))),
                                        ('yaw 90', dict(yaw=90.0)), ('yaw 150', dict(yaw=150.0)), ('yaw -90', dict(yaw=-90.0)))):
            kw = dict(kw); kw.setdefault('yaw', 20.0)
            animal(ctx, i * 240 + 120, gy, 100, 'turtle', pitch=10.0, gait='walk', t=0.3 + i * 0.2, **kw)
            look.label(ctx, lab_, i * 240 + 120, gy + 22, 13)
        look.label(ctx, "turtle: the shell from any angle; pose=dict(shy=1) draws the head in under it", 12, gy + 42, 14, align='l')
        y0 += h
        h = next(hs); gy = y0 + h - 52                      # the penguin waddles; the owl turns its head
        _band(ctx, 0, y0, W, h, gy)
        Ls = upright_stride('penguin', 180)
        for i in range(4):
            upright(ctx, i * 240 + 120, gy, 180, 'penguin', dist=Ls * i / 4, yaw=30.0, t=i / 4)
            look.label(ctx, f'{i}/4', i * 240 + 120, gy + 22, 13)
        for i, tn in enumerate((0.0, 60.0, 120.0, 180.0)):
            upright(ctx, 960 + i * 240 + 120, gy, 180, 'owl', yaw=10.0, turn=tn, t=0.4)
            look.label(ctx, f'turn {tn:g}', 960 + i * 240 + 120, gy + 22, 13)
        look.label(ctx, "upright(..., 'penguin', dist=d): it rolls over the foot that carries it;  upright(..., 'owl', turn=0..180): the head goes round, the back of it marked", 12, gy + 42, 14, align='l')
        y0 += h
        h = next(hs); gy = y0 + h - 52                      # the frog's jump, every moment in one picture; a hen walks
        _band(ctx, 0, y0, W, h, gy)
        for u in (0.0, 0.3, 0.42, 0.55, 0.68, 0.82, 1.0):
            frog(ctx, 110, gy, 74, jump=u, reach=74 * 4.2, height=74 * 1.5, t=0.3)
        for i in range(4):
            bird(ctx, 900 + i * 260, gy, 170, 'chicken', mode='walk', dist=i * 34.0, t=i * 0.3)
        look.label(ctx, "frog(..., jump=u) at u = 0, .3, .42, .55, .68, .82, 1: crouch, push, one parabola, land, settle;  "
                        "bird(..., 'chicken', mode='walk', dist=0, 34, 68, 102): the wattle swings after the head", 12, gy + 42, 14, align='l')
    s.write_to_png(base + '-new.png'); made.append(base + '-new.png')
    # round 3: an animal and a person or a sofa: onto a lap, onto a sofa, a cat at the legs, a dog that pulls
    from . import props
    rows_h = (420, 290, 400, 360)
    s, ctx = _page(W, sum(rows_h) * 2)
    for bi, b in enumerate(brands):
        style.load(b)
        y0 = bi * sum(rows_h)
        h = rows_h[0]; gy = y0 + h - 50
        for i, u in enumerate((0.15, 0.28, 0.45, 0.7, 1.0)):
            x0 = i * 384
            ctx.save(); ctx.rectangle(x0, y0, 384, h); ctx.clip()
            _band(ctx, x0, y0, 384, h, gy)
            res = on_lap(ctx, x0 + 165, gy, 44, 'cat', u=u, t=u * 1.5)
            ctx.restore()
            look.label(ctx, f"u = {u:g}: {res['leap']['phase']}", x0 + 192, gy + 24, 13)
        y0 += h
        h = rows_h[1]; gy = y0 + h - 50
        for i, u in enumerate((0.12, 0.27, 0.42, 0.58, 0.7, 1.0)):
            x0 = i * 320
            ctx.save(); ctx.rectangle(x0, y0, 320, h); ctx.clip()
            _band(ctx, x0, y0, 320, h, gy)
            seats = props.sofa(ctx, x0 + 120, gy, 200)
            res = leap(ctx, x0 + 285, gy, 44, 'cat', u=u, to=seats['seats'][1], t=u * 1.5, flip=True)
            ctx.restore()
            look.label(ctx, f"u = {u:g}: {res['phase']}", x0 + 160, gy + 24, 13)
        y0 += h
        h = rows_h[2]; gy = y0 + h - 50
        for i, u in enumerate((0.15, 0.35, 0.47, 0.62, 0.8, 0.95)):
            x0 = i * 320
            ctx.save(); ctx.rectangle(x0, y0, 320, h); ctx.clip()
            _band(ctx, x0, y0, 320, h, gy)
            res = rub(ctx, x0 + 160, gy - 8, 46, 'cat', u=u, t=u * 3.0)
            ctx.restore()
            look.label(ctx, f'u = {u:g}', x0 + 160, gy + 24, 13)
        y0 += h
        h = rows_h[3]; gy = y0 + h - 50
        for i, (d, pull) in enumerate(((0.0, 1.0), (60.0, 1.0), (120.0, 1.0), (180.0, 1.0), (60.0, 0.3))):
            x0 = i * 384
            ctx.save(); ctx.rectangle(x0, y0, 384, h); ctx.clip()
            _band(ctx, x0, y0, 384, h, gy)
            ctx.translate(-d, 0)
            res = walk_dog(ctx, x0 + 60, gy, 74, d, 'dog', height=240, t=d / 150.0, pull=pull)
            ctx.restore()
            look.label(ctx, f'{d:g} px, pull {pull:g}: the lead {res["lead"]:.0f} of {res["target"]:.0f} px', x0 + 192, gy + 24, 13)
    s.write_to_png(base + '-contact.png'); made.append(base + '-contact.png')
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
    made.append(_looks_sheet(base + '-looks.png'))
    return made


LOOKS = ('linocut', 'marker-whiteboard', 'neon-sign', 'stained-glass', 'pixel-art')


def _looks_sheet(path, slugs=LOOKS):
    """two animals (a cat from the side and from in front, a turtle three-quarter and going) drawn through
    look.character in five looks, each in its own room"""
    import cairo
    from . import styled, finish as fin
    keep = C.T, C.RS
    rows = []
    try:
        for slug in slugs:
            styled.load(slug)
            C.T, C.RS = 0.5, 1.0
            sf_, c = styled._surface(C.W, C.H)
            styled.room(c, 0.5, plant=False)
            y = C.H * 0.88
            for x, draw in ((260, lambda c_: animal(c_, 260, y, 150, 'cat', t=0.5, seed=1, dist=40.0)),
                            (620, lambda c_: front(c_, 620, y, 220, 'cat', t=0.5, expr='happy')),
                            (1000, lambda c_: animal(c_, 1000, y, 150, 'turtle', yaw=30.0, pitch=10.0, t=0.4)),
                            (1380, lambda c_: animal(c_, 1380, y, 150, 'turtle', yaw=-150.0, pitch=10.0, t=0.4, pose=dict(shy=0.4))),
                            (1700, lambda c_: animal(c_, 1700, y, 150, 'cat', yaw=-60.0, pitch=10.0, t=0.9, seed=2, pose=dict(tail=0.6)))):
                look.character(c, draw, at=(x, y))
            rows.append((slug, styled._to_surface(fin.apply(styled._arr(sf_), 0.5))))
    finally:
        C.T, C.RS = keep
    top, bot, lab = 600, 1000, 26
    o, c = _page(C.W, len(rows) * (bot - top + lab))
    c.set_source_rgb(0.1, 0.1, 0.12); c.paint()
    for i, (slug, srf) in enumerate(rows):
        y_ = i * (bot - top + lab)
        c.save(); c.rectangle(0, y_ + lab, C.W, bot - top); c.clip(); c.set_source_surface(srf, 0, y_ + lab - top); c.paint(); c.restore()
        styled._caption(c, f'{slug}: look.character(ctx, lambda c: animals.animal(c, ...), at=(x, y))', 10, y_ + 18)
    o.write_to_png(path)
    return path


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/animals.png'
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    for f in _sheets(out):
        print('wrote', f)
    fails = check()
    from . import style
    style.load(os.path.join(os.path.dirname(C.KIT), 'examples', 'blank', 'brand.json'))      # the checks that draw need a style
    fails += hop_report(verbose=True) + upright_report(verbose=True) + wattle_report() + frog_report(verbose=True) + meet_report(verbose=True) + trace_report(verbose=True)
    fails += view_report() + order_report() + turn_report(('dog', 'horse', 'lion', 'fox', 'rabbit', 'squirrel', 'elephant', 'turtle'), verbose=True) + follow_report() + look_report() + back_report(verbose=True) + contact_report(verbose=True) + selftest()
    for f in fails:
        print('FAIL', f)
    if fails:
        sys.exit(1)
    print('animals: turned views planted, far legs behind near ones, no pop across a turn, tails, trunks and wattles follow late, hops leave the ground and land planted, a waddle rolls over the foot that carries it, an owl turns its head without a pop, a frog flies one parabola, a leap lands on the lap or the sofa, a cat rubs in front of one shin and behind the other, a pulled lead keeps its length, eyes keep their glint in a look, looks aimed, contacts meet; every new check refuses its broken case.')
    print('animals: feet planted, cycles loop, legs inside the body, poses grounded.')
