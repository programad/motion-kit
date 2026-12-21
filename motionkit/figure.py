"""Figure: a posable person drawn in code. One skeleton with human joint limits, any build, flat vector, no outlines.

For a film, call `person(...)` (at the end of this file); the rest is the rig it stands on.

Three layers kept apart (that is what makes the kit adaptable):
  skeleton  joints, bones and joint limits: anatomical, the same for every style (LIMITS)
  build     bone lengths and widths in head units: one preset per style (styles.py)
  skin      part shapes, face design and palette: one preset per style (styles.py)

The body is posed in 3D body coordinates (f forward, s toward the character's right, y down, ground y = 0) and
projected with one yaw, so the face, chest and feet always turn together, and limbs are layered by depth: far arm,
far leg, torso and head, near leg, near arm come out of the sort by themselves.
The anatomy rules came from reviews that found "totally wrong anatomy" in earlier rigs:
fixed bone lengths, reach clamped at 0.995 of the straight limb, elbows fold the forearm to the front, knees bend
forward only, the shoulder kept in a human range, a turn takes at least 0.3 s, the far side darkens smoothly.
"""
import copy
import bisect, functools, math, zlib
import cairo

from . import timeline as TL

# ---------------------------------------------------------------- joint limits (degrees), the same for every style
# shoulder flex: 0 = arm down, + forward/up; abduction: 0 = at the side, + out to the side
# elbow: 0 = straight, + folds the forearm forward (never backward); hip flex: + thigh forward; knee: + shin folds
# back (the knee points forward); ankle: + toes up; spine lean: + forward; head nod: + down; head turn: + to its right
LIMITS = {
    'shoulder': (-60, 180), 'abduct': (0, 170), 'elbow': (0, 150),
    'hip': (-30, 125), 'hipAbduct': (0, 45), 'knee': (0, 145), 'ankle': (-45, 40), 'twist': (-90, 100),
    'lean': (-20, 95), 'nod': (-35, 40), 'turn': (-70, 70), 'tilt': (-20, 20),
    # round 3: the thigh rolls on its own axis (legTwist, + outward: the knee and the toes turn out; a cross-legged
    # sit, feet that fall open lying down) and crosses toward the other leg (hipAdduct, a leg's 'add'); the shoulders
    # lift (a shrug: the pose's 'shoulders', or 'shouldersR' / 'shouldersL', 0..1 of SHOULDER_UP)
    'legTwist': (-40, 70), 'hipAdduct': (0, 30), 'shoulders': (0, 1),
}
REACH_K = 0.995           # a limb never straightens all the way (no hyperextension, no stretch)


def clamp(x, a=0.0, b=1.0):
    """x kept between a and b"""
    return a if x < a else b if x > b else x


def smooth(x):
    """easing: gentle in and out (0..1)"""
    x = clamp(x)
    return x * x * (3 - 2 * x)


def lerp(a, b, k):
    """the number between a and b (k = 0..1)"""
    return a + (b - a) * k


def rad(d):
    """degrees to radians"""
    return d * math.pi / 180


def hexc(h, a=1.0):
    """'#RRGGBB' as a colour tuple"""
    h = h.lstrip('#')
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


def mix(c1, c2, k):
    """the colour between c1 and c2"""
    return tuple(lerp(a, b, k) for a, b in zip(c1, c2))


# the top of the upper arm is a flattened dome, not a ball: a full round cap stood up above the shoulder line
# like a puffed sleeve (review: "sleeves right now they are rounded, but normally sleeves are a square")
SHOULDER = .8        # the cap at rest: round at the outer corner (review: "a little bit more round instead of square-ish")
SLEEVE_TOP = .4      # the cap of a raised bare arm: nearly flat. A sleeve's start is always a round ball over the
                     # shoulder; only its end is cut square (review, 9 Dec: "the shoulders should still be round")
SLEEVE_FLARE = 1.2  # a short sleeve's hem width over the upper arm's: it stands a little open, cut straight
CLEAR = 0.0        # the elbow's centre is kept this many elbow widths outside the torso (negative: inside)
SHOULDER_TOP = .1  # how far the cap reaches above the shoulder joint, in half widths of the arm
SHOULDER_W = .98   # the shoulder line's half width, as a share of the shoulder joint's
SHOULDER_U = .2     # where the shoulder line sits between the collar row and the chest row
COLLAR = (.85, .7, -.075)  # the collar's half breadth and half depth in neck widths (it hugs the neck), its height in hu
SHOULDER_Y = -.025  # the shirt's shoulder line, hu from the shoulder joints (the collar is well above it)
TRAP = (.4, .62)    # the slope from the collar to the shoulder: a row this far down, this far out
NECK_BASE = .25    # how round the neck's base is (1 a full round end): it sits into the torso
SIDE_CAP_DROP = .62  # in a side view a hanging arm's cap starts this many half widths further down the bone
SHOULDER_DROP = -.105  # shoulder_problems: side on, the near arm's top at most .105 hu above the neck's base (new
                       # drawing -.03 to -.10; the old one -.12 to -.22 on most builds)
SHOULDER_D = (.12, .25)  # the trapezius and shoulder rows' depth, between the collar's and the chest's (were .3, .5)


def luma(c):
    """how bright a colour is, 0..1"""
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


# what a person wears on top. tee and tank leave the forearms bare; the rest are long-sleeved, all in one colour
# (review, 9 Dec: "why long sleeves have two colors?"). layered is a short-sleeved tee over a long-sleeved top
# (palette 'under'); open-shirt and jacket hang open over a tee ('under'); hoodie, sweater and jacket have ribbed
# cuffs and hems.
OUTFITS = ('tee', 'tank', 'longsleeve', 'sweater', 'hoodie', 'layered', 'open-shirt', 'jacket', 'suit')
UNDER_LIGHT, UNDER_DARK = (.95, .93, .88, 1), (.24, .25, .3, 1)   # an off-white tee, a charcoal one
RIBBED = ('sweater', 'hoodie', 'jacket')
OPEN_FRONT = ('open-shirt', 'jacket', 'suit')
TIE = (.62, .14, .16, 1)       # a suit's tie, unless the palette names one ('tie')
SUIT_DROP = .55               # a suit's jacket ends this far (in torso lengths) below the waist, over the hips
# a top worn over the trousers, not tucked in, ends this far below the waist, so its hem covers the waistband
# (owner's review, 13 Dec: "shouldn't her coat or jacket be above her pants and not inside her pants?")
UNTUCKED = {'suit': SUIT_DROP, 'jacket': .3, 'hoodie': .28, 'sweater': .22, 'open-shirt': .25, 'layered': .22}


def hem_drop(st):
    """how far below the waist the top ends, in torso lengths: 0 for a top tucked into the trousers"""
    return UNTUCKED.get(outfit_of(st), 0.0)
# cloth over the arm: a hoodie, a sweater or a jacket is worn loose, so its sleeve is this much wider than the arm
# (owner's review, 9 Dec: the hoodie's shrug arms looked "thin and detached" at the shoulder)
BULK = {'hoodie': 1.16, 'sweater': 1.1, 'jacket': 1.1}
SASH = dict(colors=('#1F7A3A', '#F2C230', '#1F7A3A'), gold='#D9A925', side='R', width=.46, crest=True)
# hats: a body of revolution on the head, seen from a little above, so it reads the same at every yaw. Sizes in head
# half-widths (rx) and half-heights (ry): crown height, crown's top width over its band width, brim reach, brim
# droop (+ turned down, - curled up at the sides), band height; colours are kit defaults ('hat', 'hatband' in the
# palette, or hat=dict(kind=..., color=..., band=...)). panama: soft light straw, a dark band, the brim turned down
# all round and a pinched crown (a period aviator's hat); bowler: a hard round dome, a short curled brim; top: a
# tall flared cylinder, a curled brim; cap: a flat cap with a short peak to the front.
HATS = {
    'panama': dict(crown=.72, top=.9, brim=1.62, droop=.16, band=.17, dent=.1, color='#E9DDB4', bandc='#2B2622'),
    'bowler': dict(crown=.95, top=.0, brim=1.28, droop=-.1, band=.12, dent=0, color='#26252B', bandc='#3A3842'),
    'top':    dict(crown=1.5, top=1.08, brim=1.38, droop=-.12, band=.2, dent=0, color='#1F1E24', bandc='#3A3842'),
    # a paper party cone on the crown: base half width (rx), height (ry), the pompom's radius (rx); band = stripes
    'party':  dict(crown=1.0, top=0, brim=.36, droop=0, band=0, dent=0, pom=.13, color='#E2493B', bandc='#FFFFFF'),
}
PARTY_SINK = .1    # a party cone's base sits this far (in ry) down into the top of the hair
HAT_SEAT = .56       # the band's lower edge sits this far (in ry) above the head's centre: over the hairline
COLLAR_W = (.97, .97, .95, 1)   # a starched collar's white
V_SIDE = .5        # a suit's V, side on, is this share of its width from the front
LAPEL_COVER = .8  # how much of its half of the V the near lapel covers in a side view
FRONT_BY_ANGLE = False
FRONT_INSIDE = .2  # front_problems: the V's middle at least this share of the half width inside the outline (the
                   # old drawing measured .07-.14 in turned views, the new one .25-.30)
FRONT_IN = .8     # the clothes' front line sits this share of the torso's depth forward: on a deep, round body the V
                  # ran out to the silhouette's edge in a three-quarter view and along it in profile, a stripe on the edge
FRONT_FLAT = .6   # how much flatter than the torso's section the clothes' front is (0 round, 1 a flat panel)
# a sash of office (a mayor's faixa): stripes in the town's colours from one shoulder to the other hip, a rosette
# and a short gold fringe at the hip, worn right shoulder to left hip like a Brazilian faixa. Give a style sash=True
# for these colours or a dict over SASH (colors: the stripes, gold: rosette and fringe, side: 'R' or 'L', width: the
# band's breadth in head units, crest: the town's arms on the chest).


def outfit_of(st):
    """the style's outfit, one of OUTFITS: 'outfit' in the style, else a tee (sleeve='short') or a plain long sleeve"""
    o = st.get('outfit') or ('tee' if st.get('sleeve', 'short') == 'short' else 'longsleeve')
    if o not in OUTFITS:
        raise ValueError('outfit %r: choose one of %s' % (o, ', '.join(OUTFITS)))
    return o


def under_col(pal):
    """what is worn under the top (a long sleeve under a tee, a tee under an open shirt): the palette's 'under', else
    a light tee under a dark top and a dark one under a light top, so the layer always shows"""
    if 'under' in pal:
        return hexc(pal['under'])
    c = hexc(pal['shirt'])
    return UNDER_DARK if luma(c) > .7 else UNDER_LIGHT


def rib_col(c):
    """a ribbed band (a cuff, a waistband, a collar): its cloth one step darker"""
    return mix(c, shadow_of(c), .3)


def shadow_of(c):
    """A colour's own shadow: darker, and a little warmer in the light tones, the way a painter shades. Mixing
    toward one navy turned a yellow shirt olive and a lilac one grey (round 4)."""
    return (c[0] * .5, c[1] * .42, c[2] * .52, c[3])


def turn_yaw(t, t0, a, b, dur=0.45):
    """An eased turn from yaw a to yaw b. Never shorter than 0.3 s (no one-frame flips)."""
    return lerp(a, b, smooth((t - t0) / max(0.3, dur)))


def swing_at(angle, t, per=40.0, decay=.28, freq=1.5):
    """how hanging hair swings at time t after the head's moves: angle(t) is the head's yaw or turn in degrees.
    The head's speed over the last second, felt through a damped spring: the hair lags, overshoots a little and
    settles (-1..1, pass it as swing=). per: degrees of quick turn for a full swing."""
    dt, acc = 1 / 60, 0.0
    for i in range(1, 73):
        tau = i * dt
        v = (angle(t - tau + dt) - angle(t - tau)) / dt
        acc += v * math.exp(-tau / decay) * math.cos(2 * math.pi * freq * tau) * dt
    return clamp(acc / per * 2.2, -1, 1)


class Log:
    """Every pose records what it had to clamp, so a scene can be checked, not only looked at."""
    def __init__(self):
        self.clamped = []   # (joint, asked, given)
        self.gaps = []      # (limb, px) a target the limb could not reach

    def lim(self, name, v, key=None):
        """the angle held inside its joint limit; a clamp is recorded"""
        lo, hi = LIMITS[key or name]
        c = clamp(v, lo, hi)
        if abs(c - v) > 1e-6:
            self.clamped.append((name, round(v, 1), round(c, 1)))
        return c


# ---------------------------------------------------------------- 3D helpers (f, s, y)
def v_add(a, b):
    """3D vector sum"""
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_scale(a, k):
    """3D vector times a number"""
    return (a[0] * k, a[1] * k, a[2] * k)


def v_len(a):
    """3D vector length"""
    return math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)


def limb_dir(flex, abd, side):
    """Unit direction of a limb bone: flex in the sagittal plane from straight down, then abduction outward."""
    a, b = rad(flex), rad(abd)
    return (math.sin(a) * math.cos(b), side * math.sin(b), math.cos(a) * math.cos(b))


def cross(a, b):
    """3D cross product"""
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def forearm_dir(flex, abd, elbow, twist, side):
    """The forearm folds forward from the upper arm; a twist (the upper arm rolling inward, + toward the body)
    turns that fold toward the midline: hands on hips, arms crossed, a hand on the chest."""
    u = limb_dir(flex, abd, side)
    # the front of the upper arm (where the elbow folds to), carried by the same two rotations as the bone:
    # abduction about the forward axis leaves it forward, flex about the side axis tilts it. It is always
    # perpendicular to the bone and never flips. (The old version re-derived it from flex + 90 at the same
    # abduction, which turned it backward once the arm went past the horizontal: the wave's inverted elbow.)
    a = rad(flex)
    n0 = (math.cos(a), 0.0, -math.sin(a))
    c = cross(u, n0)
    t = rad(twist)
    n = tuple(n0[i] * math.cos(t) - side * c[i] * math.sin(t) for i in range(3))
    e = rad(elbow)
    return tuple(u[i] * math.cos(e) + n[i] * math.sin(e) for i in range(3))


def lean_rot(p, pivot, lean):
    """Rotate a body point about the hip centre by the spine lean (sagittal plane): + bends forward."""
    a = rad(lean)
    df, dy = p[0] - pivot[0], p[2] - pivot[2]
    return (pivot[0] + df * math.cos(a) - dy * math.sin(a), p[1], pivot[2] + df * math.sin(a) + dy * math.cos(a))


BEND = .62     # a side bend (pose 'side') curves the spine from the hip joints up this share of the torso; above it the
               # chest, the shoulders, the neck and the head go on straight, tilted by the whole angle
SIDE_MAX = 25.0  # how far a trunk bends sideways (degrees, each way)


def side_bend(q, hipY, torso, deg):
    """A point of the trunk (f, s, y) with the spine bent sideways by deg degrees (+ toward the body's right, s+): the
    lower back curves on an arc from the hip joints up BEND of the torso, the chest above it is carried over whole.
    The hips and the legs do not move. 0 returns the point itself."""
    v = hipY - q[2]                                     # how high above the hip joints
    if v <= 0 or not deg:
        return q
    b = rad(deg)
    v1 = torso * BEND
    if v < v1:                                          # on the arc: the angle grows evenly with the height
        a = b * v / v1
        Ss, Sv = v1 / b * (1 - math.cos(a)), v1 / b * math.sin(a)
    else:
        a = b
        Ss = v1 / b * (1 - math.cos(b)) + (v - v1) * math.sin(b)
        Sv = v1 / b * math.sin(b) + (v - v1) * math.cos(b)
    s = q[1]
    return (q[0], Ss + s * math.cos(a), hipY - (Sv - s * math.sin(a)))


def trunk_pt(rig, q):
    """a point of the trunk's own frame placed in the body of a solved rig (its side bend and lean)"""
    if getattr(rig, 'side', 0):
        return rig.body(q)
    return lean_rot(q, rig.hipC, rig.lean)


def trunk_tilt(rig, y, th):
    """how much a side bend turns the trunk's cross-section at height y on the screen (radians; 0 unbent)"""
    if not getattr(rig, 'side', 0):
        return 0.0
    return -rig.bend_at(y) * math.sin(th)


def ik2(hip, target, l1, l2, fold, log=None, name=''):
    """Two-bone IK in the sagittal plane (f, y). fold = +1: the middle joint points forward (a knee);
    fold = -1: it points back (an elbow, so the forearm folds to the front). Returns (flex1, bend), degrees.
    The reach is clamped short of straight; the miss is logged as a gap."""
    df, dy = target[0] - hip[0], target[2] - hip[2]
    d0 = math.hypot(df, dy)
    d = clamp(d0, abs(l1 - l2) + 1e-3, (l1 + l2) * REACH_K)
    if log is not None and d0 - d > 1e-3:
        log.gaps.append((name, d0 - d))
    phi = math.degrees(math.atan2(df, dy))                       # chord angle from straight down, + forward
    al = math.degrees(math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)))
    inner = math.degrees(math.acos(clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)))
    return phi + fold * al, 180 - inner


# ---------------------------------------------------------------- the pose
def groove(t, t0, t1, beats, deg=5.0, per=2, ease=1.0):
    """a slow head sway with the music between t0 and t1, for a person enjoying a song: the head rolls to one side
    and lands there on a beat, then rolls to the other side and lands on the beat `per` beats later; it eases in and
    out over `ease` s, so it never starts or stops in a frame. Sideways only (a nod on the beat reads as a bounce).
    beats: the film's beat times (T.beats). Returns degrees for the person's tilt= joint."""
    if t <= t0 or t >= t1 or len(beats) < 2:
        return 0.0
    env = smooth(clamp((t - t0) / ease)) * smooth(clamp((t1 - t) / ease))
    i = max(0, min(len(beats) - 2, bisect.bisect_right(beats, t) - 1))
    frac = clamp((t - beats[i]) / max(1e-6, beats[i + 1] - beats[i]))
    u = (i + frac) / per
    return deg * env * -math.cos(math.pi * u)


def default_pose():
    """the rest pose: arms and legs relaxed, facing the camera"""
    arm = dict(flex=4, abd=6, elbow=12)
    leg = dict(flex=0, abd=3, knee=2, ankle=0)
    return dict(x=0.0, y=0.0, yaw=0.0, lean=0.0, drop=0.0, nod=0.0, turn=0.0, tilt=0.0,
                armR=dict(arm), armL=dict(arm), legR=dict(leg), legL=dict(leg),
                footR=None, footL=None, reachR=None, reachL=None, handR=None, handL=None, face='neutral')


class Rig:
    """Solve a pose for one style. All lengths in head units (1 hu = one head height); scale = px per hu."""

    def __init__(self, style, pose, scale, log=None):
        self.st, self.p, self.k = style, pose, scale
        self.log = log or Log()
        self.T, self.hands = {}, {}
        self.solve()

    # -- projection ---------------------------------------------------------------------------
    def proj(self, q):
        """a body point (f, s, y) to the screen (x, y, depth) under the yaw"""
        th = rad(self.p['yaw'])
        x = q[0] * math.cos(th) - q[1] * math.sin(th)
        depth = q[0] * math.sin(th) + q[1] * math.cos(th)
        ph = self.p.get('pitch', 0.0)
        if ph:
            # the camera a little above, looking down by `pitch` degrees (workdesk.Cam uses the same map): a nearer
            # point sits lower on the screen, a higher one is nearer the lens
            c, s = math.cos(rad(ph)), math.sin(rad(ph))
            return (self.p['x'] + x * self.k, self.p['y'] + (q[2] * c + depth * s) * self.k, depth * c - q[2] * s)
        return (self.p['x'] + x * self.k, self.p['y'] + q[2] * self.k, depth)

    # -- solve -----------------------------------------------------------------------------------
    def solve(self):
        """place every joint from the pose, inside the joint limits"""
        B, p, L = self.st['build'], self.p, self.log
        legLen = B['thigh'] + B['shin']
        hipY = -(B['ankle'] + legLen) + p['drop']
        self.hipC = (0.0, 0.0, hipY)
        self.ffrm = {}            # round 3: the frame (forward, up, across) of a foot on a twisted leg (_leg3)
        lean = L.lim('lean', p['lean'])
        self.lean = lean
        sd = p.get('side', 0.0)
        if sd:                                          # a side bend (carrying on one side, a stretch, a slouch)
            c = clamp(sd, -SIDE_MAX, SIDE_MAX)
            if abs(c - sd) > 1e-6:
                L.clamped.append(('side', round(sd, 1), round(c, 1)))
            sd = c
        self.side = sd
        J = {}
        for side, nm in ((1, 'R'), (-1, 'L')):
            leg = p['leg' + nm]
            H = (0.0, side * B['hipW'], hipY)
            J['hip' + nm] = H
            foot = p['foot' + nm]
            if isinstance(foot, dict):      # on its way from one pose's place to another's (blend)
                foot, leg = None, self.foot_way(foot, nm)
            if foot is not None:            # a planted or placed foot: (f, y) of the ankle, foot pitch
                af, ay, pitch = foot
                flex, knee = ik2(H, (af, 0, ay), B['thigh'], B['shin'], +1, L, 'leg' + nm)
                ankle = pitch - (flex - knee)
            else:
                flex, knee, ankle = leg['flex'], leg['knee'], leg['ankle']
            flex = L.lim('hip' + nm, flex, 'hip')
            knee = L.lim('knee' + nm, knee, 'knee')
            abd = L.lim('hipAbd' + nm, leg['abd'], 'hipAbduct')
            if leg.get('add'):          # round 3: the thigh across toward the other leg (adduction), instead of out
                abd = -L.lim('hipAdd' + nm, leg['add'], 'hipAdduct')
            K = v_add(H, v_scale(limb_dir(flex, abd, side), B['thigh']))
            A = v_add(K, v_scale(limb_dir(flex - knee, abd, side), B['shin']))
            pitch = (flex - knee) + L.lim('ankle' + nm, ankle, 'ankle')    # foot angle: 0 flat, + toes up
            J['knee' + nm], J['ankle' + nm] = K, A
            J['pitch' + nm] = pitch
            pa = rad(pitch)
            fwd = (math.cos(pa), 0.0, -math.sin(pa))
            down = (math.sin(pa), 0.0, math.cos(pa))
            J['heel' + nm] = v_add(A, v_add(v_scale(fwd, -B['heel']), v_scale(down, B['ankle'])))
            J['toe' + nm] = v_add(A, v_add(v_scale(fwd, B['foot'] - B['heel']), v_scale(down, B['ankle'])))
            J['angles' + 'leg' + nm] = (flex, knee, pitch - (flex - knee))
            if 'twist' in leg or leg.get('add'):
                # round 3: a leg that rolls on its own axis (or crosses over): the knee folds as a hinge square to
                # the thigh and the thigh's roll carries the shin and the foot round it (_leg3)
                _leg3(J, nm, side, H, flex, abd, knee, L.lim('ankle' + nm, ankle, 'ankle'),
                      L.lim('legTwist' + nm, leg.get('twist', 0.0), 'legTwist'), B, self.ffrm, leg.get('sag', 0.0))
        # upper body, leaning about the hip centre
        shY = hipY - B['torso']
        neckB = (0.0, 0.0, shY - B['neckBase'])
        J['neckB'] = self.body(neckB)
        headC0 = (B['headFwd'], 0.0, neckB[2] - B['neck'] - B['headRy'] * 0.85)
        J['neckT'] = self.body((B['headFwd'] * .5, 0, neckB[2] - B['neck']))
        J['headC'] = self.body(headC0)
        if p.get('head3d'):          # round 3: the head turns, nods and tilts as a body about the top of the neck
            J['headC'] = self.body(v_add((B['headFwd'] * .5, 0, neckB[2] - B['neck']),
                                         head_rot(p, (B['headFwd'] * .5, 0.0, -B['headRy'] * .85))))
        for side, nm in ((1, 'R'), (-1, 'L')):
            arm = p['arm' + nm]
            S = self.body((0.0, side * B['shW'], shY - shoulder_up(p, nm, B, L)))
            J['sh' + nm] = S
            reach = p['reach' + nm]
            if isinstance(reach, dict):      # a hand on its way to or from a target (blend): between the two arms' angles
                a_, b_ = (Rig(self.st, reach[q], 1.0).J['anglesarm' + nm] for q in ('from', 'to'))
                arm = {**arm, **{kk: lerp(a_[i], b_[i], reach['u']) for i, kk in enumerate(('flex', 'abd', 'elbow'))}}
                reach = None
            if reach is not None:            # IK: a target in body coordinates (f, y)
                flex, elbow = ik2(S, (reach[0], 0, reach[1]), B['upper'], B['fore'], -1, L, 'arm' + nm)
                abd = arm['abd']
            else:
                flex, abd, elbow = arm['flex'] + lean, arm['abd'], arm['elbow']   # arm angles are relative to the trunk
            flex = L.lim('shoulder' + nm, flex - lean, 'shoulder') + lean
            abd = L.lim('abduct' + nm, abd, 'abduct')
            elbow = L.lim('elbow' + nm, elbow, 'elbow')
            twist = L.lim('twist' + nm, arm.get('twist', 0), 'twist')
            # an arm cannot pass through the body: if the elbow would sit inside the torso at its height, the arm
            # opens out just far enough to rest against the side. A hanging arm ran inside a wide torso's outline,
            # so it had to be drawn over the body or under it (found in review, the back view)
            abd = max(abd, self.clear_abd(S, flex, abd, side, lean))
            E = v_add(S, v_scale(limb_dir(flex, abd, side), B['upper']))
            fd = forearm_dir(flex, abd, elbow, twist, side)
            W = v_add(E, v_scale(fd, B['fore']))
            hd = forearm_dir(flex, abd, elbow + 8 + arm.get('wrist', 0), twist, side)     # 'wrist': the hand bent on
            if arm.get('hand_dir') is not None:     # a held thing's grip sets the hand's direction (motionkit.hands)
                hd = v_scale(arm['hand_dir'], 1.0 / max(v_len(arm['hand_dir']), 1e-9))
            Hd = v_add(W, v_scale(hd, B['hand'] * .55))
            J['elbow' + nm], J['wrist' + nm], J['hand' + nm] = E, W, Hd
            J['angles' + 'arm' + nm] = (flex - lean, abd, elbow)
            # the thumb's side of the hand: square to the hand in the plane the elbow folds in (forward on a hanging
            # arm, up on a forearm held level), turned about the hand by the forearm's own roll ('pron', + palm down)
            t3 = forearm_dir(flex, abd, elbow + 98, twist, side)
            hx = cross(hd, t3)
            pr = rad(clamp(arm.get('pron', 0), -90, 180))
            self.T[nm] = (hd, tuple(t3[i] * math.cos(pr) - side * hx[i] * math.sin(pr) for i in range(3)))
        self.J = J

    def foot_way(self, way, nm):
        """the leg's angles while a pose changes (blend): its foot goes from where the one pose has it to where the other
        has it, and a foot that has to stand somewhere else is picked up and set down, the right one first, instead of
        sliding there."""
        a, b = (Rig(self.st, way[q], 1.0) for q in ('from', 'to'))
        u, B, leg = way['u'], self.st['build'], self.p['leg' + nm]
        ends = [dict(zip(('flex', 'knee', 'ankle'), q.J['anglesleg' + nm])) for q in (a, b)]
        if any(q.p['leg' + nm].get('twist') or q.p['leg' + nm].get('add') for q in (a, b)):     # turned in the hip
            return {**leg, **{kk: lerp(ends[0][kk], ends[1][kk], u) for kk in ends[0]}}
        (fa, _, ya), (fb, _, yb) = a.J['ankle' + nm], b.J['ankle' + nm]
        far = smooth((abs(fb - fa) - .02) / .08)
        v = lerp(u, smooth((u - (0 if nm == 'R' else .5)) / .5), far)            # one foot in the air at a time
        lift = min(.3 * abs(fb - fa), .16) * math.sin(math.pi * clamp(v)) * far
        H = self.hipC
        flex, knee = ik2((0.0, 0.0, H[2]), (lerp(fa, fb, v), 0.0, lerp(ya, yb, v) - lift), B['thigh'], B['shin'], +1)
        got = dict(flex=flex, knee=knee, ankle=clamp(lerp(a.J['pitch' + nm], b.J['pitch' + nm], v) - (flex - knee), *LIMITS['ankle']))
        # a leg that stood nearly straight leaves and reaches that angle in time: solved over its foot it bent in a frame
        for q, end, k in ((a, ends[0], smooth(u / .1)), (b, ends[1], smooth((1 - u) / .1))):
            if q.p['foot' + nm] is None:
                got = {kk: lerp(end[kk], got[kk], k) for kk in got}
        return {**leg, **got}

    def body(self, q):
        """a point of the trunk in its own frame (f, s, y) placed in the body: bent sideways ('side'), then leaned"""
        if self.side:
            q = side_bend(q, self.hipC[2], self.st['build']['torso'], self.side)
        return lean_rot(q, self.hipC, self.lean)

    def unbody(self, q):
        """a body point back into the trunk's own frame (the inverse of body())"""
        q = lean_rot(q, self.hipC, -self.lean)
        if self.side:
            g = q
            for _ in range(12):
                f = side_bend(g, self.hipC[2], self.st['build']['torso'], self.side)
                g = (g[0], g[1] + q[1] - f[1], g[2] + q[2] - f[2])
            q = g
        return q

    def bend_at(self, y):
        """the side bend's angle (radians) at height y of the trunk's own frame: 0 at the hips, all of it from BEND up"""
        if not self.side:
            return 0.0
        v = self.hipC[2] - y
        return rad(self.side) * clamp(v / (self.st['build']['torso'] * BEND))

    def clear_abd(self, S, flex, abd, side, lean):
        """The least abduction (from abd up, at most 40 degrees more) that keeps the elbow outside the torso's
        cross-section at the elbow's height, with the elbow's own half width as the gap. Unchanged when the
        elbow is clear already (an arm in front, behind, or raised)."""
        st, B = self.st, self.st['build']
        shY = self.hipC[2] - B['torso']
        prof = st['torso']
        # the whole lower half of the upper arm, with its own half width as the gap: tested at the elbow's centre
        # alone, a round body's belly swallowed the upper arm and the elbow (owner's review, 9 Dec: "elbow
        # invading belly on the fat guy?")
        checks = ((.75, B['wUpper'] * .2), (1.0, B['wElbow'] * (.6 + CLEAR)))

        def inside(a):
            dr = limb_dir(flex, a, side)
            for f_, gap in checks:
                E = v_add(S, v_scale(dr, B['upper'] * f_))
                x, y, z = lean_rot(E, self.hipC, -lean) if not self.side else self.unbody(E)   # back into the trunk's own frame
                u = (z - shY) / max(self.hipC[2] - shY, 1e-6)
                if u < prof[0][0] or u > prof[-1][0]:
                    continue
                for (u0, W0, D0, F0), (u1, W1, D1, F1) in zip(prof, prof[1:]):
                    if u0 <= u <= u1:
                        t = (u - u0) / max(u1 - u0, 1e-9)
                        W, D, F = lerp(W0, W1, t), lerp(D0, D1, t), lerp(F0, F1, t)
                        if ((x - F) / (D + gap)) ** 2 + (y / (W + gap)) ** 2 < 1:
                            return True
                        break
            return False
        a = abd
        while inside(a) and a < abd + 40:
            a += 1
        return a

    # -- checks ------------------------------------------------------------------------------------
    def bone_lengths(self):
        """the length of every limb bone, to check that no bone stretches"""
        J, out = self.J, {}
        for nm in 'RL':
            out['thigh' + nm] = v_len(v_add(J['knee' + nm], v_scale(J['hip' + nm], -1)))
            out['shin' + nm] = v_len(v_add(J['ankle' + nm], v_scale(J['knee' + nm], -1)))
            out['upper' + nm] = v_len(v_add(J['elbow' + nm], v_scale(J['sh' + nm], -1)))
            out['fore' + nm] = v_len(v_add(J['wrist' + nm], v_scale(J['elbow' + nm], -1)))
        return out

    def thumb_lat(self, nm):
        """-1..1: the side of hand 'R' or 'L' its thumb is on as this camera sees it (+ is clockwise from the
        hand's direction on screen), and how square to the camera the palm is (0: the hand is edge-on)"""
        th = rad(self.p['yaw'])
        h, t = self.T[nm]
        sx = lambda q: (q[0] * math.cos(th) - q[1] * math.sin(th), q[2])
        (hx, hy), (tx, ty) = sx(h), sx(t)
        n = math.hypot(hx, hy)
        if n < 1e-6:
            return 0.0
        return clamp((-hy * tx + hx * ty) / n, -1, 1)

    def screen(self, name):
        """a joint on the screen (x, y): put a prop in a hand with screen("handR")"""
        if getattr(self, 'roll', None):          # round 3: a body turned on the screen (lying down)
            return roll_pt(self.roll, self.proj(self.J[name])[:2])
        return self.proj(self.J[name])[:2]


# ---------------------------------------------------------------- round 3: the rig's new joints
FLOOR_SINK = .12     # hu: how far a drawn shape of a body on the floor may reach under it before the floor cuts it
# (the trouser's top is drawn as wide as the seat looks from each side, so seen side-on it reaches a little under
# the seat's own lowest point; floor_report holds the cut to this, so the clip never hides a leg through the floor)


def _draw_on_floor(cr, rig, face, debug, only):
    """draw a person whose pose rests on the floor ('_floor'), cut at the floor line (a level camera only): the seat
    flattens where it sits, as a body does"""
    fy = rig.proj((0.0, 0.0, 0.0))[1]
    rig._on_floor = True
    cr.save()
    try:
        # a box round the body, not the clip's own: a recording (look.character, a safe-area check) has no edge, and a
        # box from one end of the number line to the other clips everything away: the person was not drawn at all
        R = 2.0 * stature(rig.st) * rig.k
        cr.rectangle(rig.p['x'] - R, fy - R, 2 * R, R)
        cr.clip()
        return draw(cr, rig, face, debug, only)
    finally:
        cr.restore()
        rig._on_floor = False


BREATH = .06         # how far the shoulders lift with a breath in, of SHOULDER_UP (about a pixel on a person 500 px tall)
SHOULDER_UP = .2     # how far a shoulder lifts at the top of a shrug, in head units (pose 'shoulders' = 1)
SHOULDER_COLLAR = .35  # the share of that lift the collar line takes (the trapezius bunches up round the neck)


def shoulder_up(p, nm, B=None, log=None):
    """how far shoulder 'R' or 'L' of pose p is lifted (hu): the pose's 'shoulders' (both) or 'shouldersR' /
    'shouldersL', 0..1 of SHOULDER_UP, held inside its limit; 0 for every pose that does not ask"""
    v = p.get('shoulders' + nm, p.get('shoulders', 0.0)) or 0.0
    if not v:
        return 0.0
    v = log.lim('shoulders' + nm, v, 'shoulders') if log is not None else clamp(v)
    return SHOULDER_UP * v


def _rodrigues(v, u, a):
    """the vector v turned by a radians about the unit axis u (right hand)"""
    c, s_ = math.cos(a), math.sin(a)
    uv = cross(u, v)
    d = u[0] * v[0] + u[1] * v[1] + u[2] * v[2]
    return tuple(v[i] * c + uv[i] * s_ + u[i] * d * (1 - c) for i in range(3))


def _leg_frame(flex, abd, side):
    """the thigh's direction and the knee's fold direction for a leg spread by abd: square to the thigh, in the
    upright plane through it (the shin of a thigh spread out while sitting still hangs straight down; a twist then
    turns it in or out from there, as a hip rolls)"""
    u = limb_dir(flex, abd, side)
    n = limb_dir(flex - 90, 0.0, side)
    d = _dot(n, u)
    n = v_add(n, v_scale(u, -d))
    return u, v_scale(n, 1.0 / max(v_len(n), 1e-9))


def _leg3(J, nm, side, H, flex, abd, knee, ankle, tw, B, frames, sag=0.0):
    """Rig.solve's round-3 leg (a leg with 'twist' or 'add'): the knee a hinge square to the thigh (a fold of `knee`
    degrees, whatever the spread), the shin and the foot then turned about the thigh's own axis by tw (+ outward: the
    toes and the fold of the knee turn away from the other leg). Sets the knee, ankle, heel, toe, pitch and the
    foot's frame frames[nm] = (forward, up, across) (the rig's ffrm). sag 0..1 eases the foot's frame toward the
    plain leg's (a foot that points straight ahead at its pitch, whatever the spread), so a move can hand a planted
    foot over from the plain leg to this one without the toes jumping sideways."""
    u, n = _leg_frame(flex, abd, side)
    kk, a = rad(knee), rad(ankle)
    sd = v_add(v_scale(u, math.cos(kk)), v_scale(n, math.sin(kk)))          # down the shin
    fd = v_add(v_scale(n, -math.cos(kk)), v_scale(u, math.sin(kk)))         # the shin's front, where the toes point
    fwd = v_add(v_scale(fd, math.cos(a)), v_scale(sd, -math.sin(a)))
    down = v_add(v_scale(fd, math.sin(a)), v_scale(sd, math.cos(a)))
    across = cross(down, fwd) if side > 0 else cross(fwd, down)
    r = rad(side * tw)
    sd, fwd, down, across = (_rodrigues(v, u, r) for v in (sd, fwd, down, across))
    if sag:
        P = rad((flex - knee) + ankle)
        fo, do = (math.cos(P), 0.0, -math.sin(P)), (math.sin(P), 0.0, math.cos(P))
        fwd = v_add(v_scale(fwd, 1 - sag), v_scale(fo, sag))
        fwd = v_scale(fwd, 1.0 / max(v_len(fwd), 1e-9))
        down = v_add(v_scale(down, 1 - sag), v_scale(do, sag))
        down = v_add(down, v_scale(fwd, -_dot(down, fwd)))
        down = v_scale(down, 1.0 / max(v_len(down), 1e-9))
        across = cross(down, fwd) if side > 0 else cross(fwd, down)
    K = v_add(H, v_scale(u, B['thigh']))
    A = v_add(K, v_scale(sd, B['shin']))
    J['knee' + nm], J['ankle' + nm] = K, A
    J['heel' + nm] = v_add(A, v_add(v_scale(fwd, -B['heel']), v_scale(down, B['ankle'])))
    J['toe' + nm] = v_add(A, v_add(v_scale(fwd, B['foot'] - B['heel']), v_scale(down, B['ankle'])))
    J['pitch' + nm] = math.degrees(math.atan2(-fwd[2], math.hypot(fwd[0], fwd[1])))
    frames[nm] = (fwd, v_scale(down, -1), across)
    J['angles' + 'leg' + nm] = (flex, knee, ankle)


def head_rot(p, v):
    """a vector of the head's own frame (f, s, y) turned as pose p turns the head about the top of the neck (with
    'head3d'): its tilt (+ toward its left) about the face's axis, then its nod (+ down), then its turn (+ to its
    right) about the neck, all in the trunk's frame"""
    f, s_, y = v
    k = rad(p.get('tilt', 0.0) or 0.0)
    s_, y = s_ * math.cos(k) + y * math.sin(k), -s_ * math.sin(k) + y * math.cos(k)
    n = rad(p.get('nod', 0.0) or 0.0)
    f, y = f * math.cos(n) - y * math.sin(n), f * math.sin(n) + y * math.cos(n)
    t = rad(p.get('turn', 0.0) or 0.0)
    f, s_ = f * math.cos(t) - s_ * math.sin(t), f * math.sin(t) + s_ * math.cos(t)
    return (f, s_, y)


def screen_axes(rig):
    """the screen's right, down and toward-the-lens directions as body-frame unit vectors (yaw and camera pitch)"""
    th, ph = rad(rig.p['yaw']), rad(rig.p.get('pitch', 0.0) or 0.0)
    X = (math.cos(th), -math.sin(th), 0.0)
    Y = (math.sin(th) * math.sin(ph), math.cos(th) * math.sin(ph), math.cos(ph))
    V = (math.sin(th) * math.cos(ph), math.cos(th) * math.cos(ph), -math.sin(ph))
    return X, Y, V


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def head_view(rig):
    """How a head turned in 3D ('head3d') is drawn: (turn, nod, roll) for the flat head drawing, in degrees. The
    head's own up and forward axes are turned by its tilt, nod and turn (head_rot) and by the trunk's lean and side
    bend, then seen by the camera: roll is how far its up axis leans on the screen (the head drawing turns by that
    about the neck), turn and nod are what is left of the face's direction once that roll is taken out (the
    features slide round the head by them). A nod seen side on is all roll; seen from the front, all slide."""
    nt = rig.unbody(rig.J['neckT'])
    F = v_add(rig.body(v_add(nt, head_rot(rig.p, (1.0, 0.0, 0.0)))), v_scale(rig.J['neckT'], -1))
    U = v_add(rig.body(v_add(nt, head_rot(rig.p, (0.0, 0.0, -1.0)))), v_scale(rig.J['neckT'], -1))
    X, Y, V = screen_axes(rig)
    ux, uy = _dot(U, X), _dot(U, Y)
    rho = math.atan2(ux, -uy) if math.hypot(ux, uy) > 1e-6 else 0.0
    fx, fy, fd = _dot(F, X), _dot(F, Y), _dot(F, V)
    fx_, fy_ = fx * math.cos(rho) + fy * math.sin(rho), -fx * math.sin(rho) + fy * math.cos(rho)
    th = math.degrees(math.atan2(fd, fx_))
    turn = (th - rig.p['yaw'] + 180.0) % 360.0 - 180.0
    nod = math.degrees(math.asin(clamp(fy_ / max(v_len(F), 1e-9), -1, 1)))
    return turn, nod, math.degrees(rho)


def _draw_head3d(cr, rig, face, debug, only):
    """draw() for a pose with 'head3d': the flat head drawn with head_view's turn, nod and roll, about the neck,
    centred where the turned head is"""
    turn, nod, roll = head_view(rig)
    keep = {kk: rig.p.get(kk) for kk in ('turn', 'nod', 'tilt')}
    hc = rig.J['headC']
    # the flat drawing rolls the head about the top of the neck: its centre is put where that roll carries it onto the
    # turned head's true centre
    n = rig.proj(rig.J['neckT'])
    h = rig.proj(hc)
    a = -rad(roll)
    dx, dy = h[0] - n[0], h[1] - n[1]
    px, py = n[0] + dx * math.cos(a) - dy * math.sin(a), n[1] + dx * math.sin(a) + dy * math.cos(a)
    X, Y, _ = screen_axes(rig)
    pre = v_add(hc, v_add(v_scale(X, (px - h[0]) / rig.k), v_scale(Y, (py - h[1]) / rig.k)))
    rig.p['turn'], rig.p['nod'], rig.p['tilt'] = turn, nod, roll
    rig.J['headC'] = pre
    rig._head_view = True
    try:
        return draw(cr, rig, face, debug, only)
    finally:
        rig._head_view = False
        rig.J['headC'] = hc
        for kk, v in keep.items():
            if v is None:
                rig.p.pop(kk, None)
            else:
                rig.p[kk] = v


GAZE = dict(turn=65.0, up=-30.0, down=35.0, eye_yaw=35.0, eye_pitch=25.0)   # how far the head turns, looks up and
# down to a point (degrees, inside LIMITS), and how far the eyes turn for lookX, lookY = 1 (they take the rest)
GAZE_BEHIND = (.3, .35)    # a point behind turns the head fully once its level share (hz) is past .3 + .35


def look_dir(rig, target):
    """the direction (trunk frame: f, s, y) from rig's head to target: a screen point (x, y), or (x, y, depth) with
    depth in px toward the lens from the person's ground point (a 2-tuple lies at the head's own depth)"""
    X, Y, V = screen_axes(rig)
    h = rig.proj(rig.J['headC'])
    dd = (target[2] / rig.k - h[2]) if len(target) > 2 else 0.0
    q = v_add(v_add(v_scale(X, (target[0] - h[0]) / rig.k), v_scale(Y, (target[1] - h[1]) / rig.k)), v_scale(V, dd))
    nt = rig.J['neckT']
    return v_add(rig.unbody(v_add(nt, q)), v_scale(rig.unbody(nt), -1))


def gaze_angles(rig, target, rest=None):
    """the head turn and nod (degrees) and the eyes' lookX, lookY that aim rig's face at target (see look_dir): the
    head turns as far as GAZE lets it, the eyes do the rest. Returns dict(turn, nod, lookX, lookY, want) with want
    the (turn, nod) of the whole aim; draw with head3d=True (person(look_at=) does all of it). rest: the turn the
    head keeps for a point nearly straight above or below it (the pose's own, by default)."""
    q = look_dir(rig, target)
    tw = math.degrees(math.atan2(q[1], q[0]))
    if abs(tw) > 90 and abs(q[1]) < .25 * abs(q[0]):
        # a point straight behind: turn the way the face stays to the lens, not the way a rounding error says
        tw = math.copysign(abs(tw), math.sin(rad(rig.p['yaw'] + GAZE['turn'])) - math.sin(rad(rig.p['yaw'] - GAZE['turn'])))
    hz = math.hypot(q[0], q[1]) / max(v_len(q), 1e-9)
    # a point nearly straight above or below says little about the turn: the head keeps its own there (a little
    # behind and below, like one's own chest, is a nod, not a turn round to the back); no jump as a point passes
    # from in front to behind
    w = lerp(smooth(hz / .45), smooth((hz - GAZE_BEHIND[0]) / GAZE_BEHIND[1]), smooth(-q[0] / max(v_len(q), 1e-9) / .4))
    tw = lerp(rig.p.get('turn', 0.0) or 0.0 if rest is None else rest, tw, w)
    nw = math.degrees(math.atan2(q[2], math.hypot(q[0], q[1])))
    tn, nd = clamp(tw, -GAZE['turn'], GAZE['turn']), clamp(nw, GAZE['up'], GAZE['down'])
    p = dict(rig.p, turn=tn, nod=nd, head3d=True)
    th = rad(p['yaw'] + head_view(Rig(rig.st, p, rig.k))[0])
    lx = clamp(-math.sin(th) * (tw - tn) / GAZE['eye_yaw'], -1, 1)
    ly = clamp((nw - nd) / GAZE['eye_pitch'], -1, 1)
    return dict(turn=tn, nod=nd, lookX=lx, lookY=ly, want=(tw, nw))


def aim_head(style, p, k, target):
    """pose p (changed in place) with its head turned to target (a screen point, see look_dir) for a person drawn
    at scale k (px per hu): sets 'head3d', 'turn' and 'nod', and returns the eyes' (lookX, lookY)"""
    p['head3d'] = True
    g, rest = None, p.get('turn', 0.0) or 0.0
    for _ in range(3):              # the head's centre moves as it turns: aim again from where it went
        r = Rig(style, p, k)
        g = gaze_angles(r, target, rest)
        p['turn'], p['nod'] = g['turn'], g['nod']
    return g['lookX'], g['lookY']


# ---------------------------------------------------------------- drawing
def _capsule_path(cr, pts, widths, ends=(True, True)):
    """A tapered limb: an outline through the bone points, offset by the width profile, with round ends.
    ends=(start, end): False cuts that end square, across the bone (a sleeve hem, a cuff, a trouser hem); a
    number between 0 and 1 flattens the round end to that depth (a shoulder: square-ish, not a ball)."""
    n = len(pts)
    left, right = [], []
    for i in range(n):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = widths[i] / 2
        left.append((pts[i][0] + nx * w, pts[i][1] + ny * w))
        right.append((pts[i][0] - nx * w, pts[i][1] - ny * w))
    cr.move_to(*left[0])
    for q in left[1:]:
        cr.line_to(*q)
    for q in reversed(right):
        cr.line_to(*q)
    cr.close_path()
    cr.fill()
    for i, rnd in zip((0, n - 1), ends):
        f = 1.0 if rnd is True else float(rnd)      # 1: a round end; 0: square; between: a flattened dome
        if f <= 0:
            continue
        j = 1 if i == 0 else n - 2
        ang = math.atan2(pts[i][1] - pts[j][1], pts[i][0] - pts[j][0])
        cr.save()
        cr.translate(*pts[i])
        cr.rotate(ang)
        cr.scale(max(f, 1e-3), 1.0)
        cr.arc(0, 0, widths[i] / 2, 0, 2 * math.pi)
        cr.restore()
        cr.fill()


def limb(cr, a, b, w0, w1, belly, col, n=10, ends=(True, True)):
    """A designed limb segment between two projected joints: taper plus a belly (muscle) toward the top."""
    pts, ws = [], []
    for i in range(n + 1):
        u = i / n
        pts.append((lerp(a[0], b[0], u), lerp(a[1], b[1], u)))
        ws.append(lerp(w0, w1, u) + belly * math.sin(math.pi * clamp(u * 1.25)))
    if isinstance(col[0], tuple):   # (a, b[, hold[, reach]]): b's tone is reached at reach and kept to b       # (colour at a, colour at b[, hold]): a smooth blend along the bone, so a joint has no
        g = cairo.LinearGradient(a[0], a[1], b[0], b[1])     # seam; hold keeps a's tone over the top of the limb
        g.add_color_stop_rgba(0, *col[0])
        if len(col) >= 3:
            g.add_color_stop_rgba(col[2], *col[0])
        if len(col) == 4:
            g.add_color_stop_rgba(col[3], *col[1])
        g.add_color_stop_rgba(1, *col[1])
        cr.set_source(g)
    else:
        cr.set_source_rgba(*col)
    _capsule_path(cr, pts, ws, ends)


def smooth_poly(cr, pts):
    """A closed Catmull-Rom outline through the points (soft body shapes, still crisp flat fills)."""
    n = len(pts)
    cr.move_to(*pts[0])
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        t1 = ((p2[0] - p0[0]) / 6, (p2[1] - p0[1]) / 6)
        t2 = ((p3[0] - p1[0]) / 6, (p3[1] - p1[1]) / 6)
        # a handle never reaches past a third of its own segment: where outline points bunch up (a shoe's heel,
        # a hull corner) the plain spline overshoots and leaves a small notch
        f1 = min(1.0, seg / 3 / (math.hypot(*t1) or 1e-9))
        f2 = min(1.0, seg / 3 / (math.hypot(*t2) or 1e-9))
        c1 = (p1[0] + t1[0] * f1, p1[1] + t1[1] * f1)
        c2 = (p2[0] - t2[0] * f2, p2[1] - t2[1] * f2)
        cr.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    cr.close_path()


ARM_WEB = True      # cloth between a hanging arm behind the body and the body (up_fn; where rig.arm_web is set)
SEAM = .022         # the seam between an arm and the torso of the same colour, in head units (about a pixel at 1080p)
SEAM_START = .3     # an upper arm's seam starts this far down from the shoulder joint
SEAM_TONE = .28      # how much darker than the cloth the seam is


def _sides(a, b, ra, rb):
    """the two long sides of a limb on screen: the outer tangents of the circles (a, ra) and (b, rb)"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy)
    if d < 1e-6 or abs(ra - rb) >= d:
        return []
    ux, uy = dx / d, dy / d
    c = (ra - rb) / d
    s_ = math.sqrt(1 - c * c)
    out = []
    for sg in (1, -1):
        nx, ny = ux * c - sg * uy * s_, uy * c + sg * ux * s_
        out.append(((a[0] + ra * nx, a[1] + ra * ny), (b[0] + rb * nx, b[1] + rb * ny)))
    return out


def seamed(fn, rig, st, which, nm):
    """An arm part that draws, after itself, a thin line a little darker than its own colour along its two long
    sides only (never round the shoulder or the elbow), where it lies over a part of the same colour: a sleeve over
    the shirt, a forearm folded over its own upper arm (owner, 11 Dec: "we just need the arm shape, not the round of
    the elbow or the shoulder. We just needed the two straight lines ... when an arm is folded, we also need a line
    to divide upper arm from lower arm"). A bare arm over a shirt needs none."""
    o = outfit_of(st)
    pal = st['palette']
    B = st['build']
    J = rig.J

    def segment():
        """the part's own (start, end, start radius, end radius in head units, colour, over the torso?)"""
        S3, E3, W3, H3 = J['sh' + nm], J['elbow' + nm], J['wrist' + nm], J['hand' + nm]
        bk = BULK.get(o, 1.0)
        if which == 'up':
            if o == 'tank':
                return S3, E3, B['wUpper'] * .5, B['wElbow'] * .5, hexc(pal['skin']), False
            if o in ('tee', 'layered'):
                down = v_add(rig.hipC, v_scale(J['neckB'], -1))
                bone = v_add(E3, v_scale(S3, -1))
                cosa = sum(x * y for x, y in zip(down, bone)) / max(v_len(down) * v_len(bone), 1e-9)
                sl = lerp(.5, .3, smooth((math.degrees(math.acos(clamp(cosa, -1, 1))) - 60) / 90))
                M3 = tuple(S3[i] + (E3[i] - S3[i]) * sl for i in range(3))
                return S3, M3, B['wUpper'] * .55, B['wUpper'] * SLEEVE_FLARE * .5, hexc(pal['shirt']), True
            return S3, E3, B['wUpper'] * .5 * bk, B['wElbow'] * .5 * bk, hexc(pal['shirt']), True
        if o in ('tee', 'tank'):
            return E3, W3, B['wElbow'] * .5, B['wWrist'] * .5, hexc(pal['skin']), False
        C3 = tuple(W3[i] + (H3[i] - W3[i]) * .3 for i in range(3))
        col = under_col(pal) if o == 'layered' else hexc(pal['shirt'])
        return E3, C3, B['wElbow'] * .5 * bk, B['wWrist'] * .59, col, o != 'layered'

    def wrapped(cr, *a, **kw):
        if not SEAM:
            return fn(cr, *a, **kw)
        cr.push_group()
        out = fn(cr, *a, **kw)
        part = cr.pop_group()
        cr.set_source(part)
        cr.paint()
        A3, B3, ra, rb, col, on_torso = segment()
        pa, pb = rig.proj(A3), rig.proj(B3)
        k = rig.k
        sides = _sides(pa, pb, ra * k, rb * k)
        if which == 'up':
            # the upper arm's own shape, for a forearm folded over it
            if len(sides) == 2:
                (p0, p1), (q0, q1) = sides
                rig.arm_quad = dict(getattr(rig, 'arm_quad', None) or {}, **{nm: ([p0, p1, q1, q0], col)})
        regions = []
        if on_torso and getattr(rig, 'torso_outline', None):
            regions.append(('smooth', rig.torso_outline))
        aq = (getattr(rig, 'arm_quad', None) or {}).get(nm)
        if which == 'lo' and aq is not None and max(abs(aq[1][i] - col[i]) for i in range(3)) < .04:
            regions.append(('poly', aq[0]))
        if not regions or not sides:
            return out
        w = max(.8, SEAM * k) * 2           # centred on the edge: only its inner half shows (masked by the part)
        cr.push_group()
        cr.save()
        cr.set_source_rgba(*mix(col, hexc(pal.get('shade', '#1D2033')), SEAM_TONE))
        cr.set_line_width(w)
        cr.set_line_cap(cairo.LINE_CAP_BUTT)
        for kind, pts in regions:
            cr.save()
            if kind == 'smooth':
                smooth_poly(cr, pts)
            else:
                cr.move_to(*pts[0])
                for p_ in pts[1:]:
                    cr.line_to(*p_)
                cr.close_path()
            cr.clip()
            for (p0, p1) in sides:
                if which == 'up':   # stop short of the shoulder: run into it, the line cut the shoulder off the body
                    p0 = tuple(p0[i] + (p1[i] - p0[i]) * SEAM_START for i in range(2))   # (owner, 13 Dec)
                cr.move_to(*p0[:2])
                cr.line_to(*p1[:2])
            cr.stroke()
            cr.restore()
        cr.restore()
        lines = cr.pop_group()
        cr.set_source(lines)
        cr.mask(part)          # on the part itself only: where its drawn edge leaves the line, the line stops
        return out
    return wrapped


def arm_depths(rig, nm):
    """The sort depths of an arm's upper part and forearm (0 is the body's own depth). An upper arm that hangs
    beside the body (its depth near 0) is neither in front of it nor behind it, so it takes its forearm's side:
    the arm is one layer. Sorted on its own, from behind, the hanging arm's sleeve lay over the shirt while its
    forearm went under the trousers (found in review). Blended, not switched, so a turn cannot pop."""
    P = lambda n: rig.proj(rig.J[n + nm])
    sh, el, wr = P('sh'), P('elbow'), P('wrist')
    d_up, d_lo = (sh[2] + el[2]) / 2, (el[2] + wr[2]) / 2
    side = .3 * rig.st['build']['shW']
    return lerp(d_lo, d_up, smooth(abs(d_up) / side)), d_lo


def hem_line(rig):
    """where the top ends (the waist, or a suit's hem over the hips): a screen point on it and its tilt"""
    st = rig.st
    cut = st['waist'] + hem_drop(st)
    shY = rig.hipC[2] - st['build']['torso']
    wl = rig.proj(trunk_pt(rig, (0, 0, lerp(shY, rig.hipC[2], cut))))
    if getattr(rig, 'side', 0):
        return wl, rad(rig.lean) * math.cos(rad(rig.p['yaw'])) + trunk_tilt(rig, lerp(shY, rig.hipC[2], cut), rad(rig.p['yaw']))
    return wl, rad(rig.lean) * math.cos(rad(rig.p['yaw']))


def draw(cr, rig, face=None, debug=False, only=None):
    """Draw one figure. Parts are sorted by depth; the far side is darkened smoothly (no swap pops at the front view).
    only: a set of part orders to draw alone (1 legs, 1.9 hanging hair, 2 torso, 3 neck and head, 4 upper arms,
    5 forearms and hands; (4, 'R') for one arm's part), for the layer checks."""
    if rig.p.get('head3d') and not getattr(rig, '_head_view', False):
        return _draw_head3d(cr, rig, face, debug, only)      # round 3: the head drawn as turned in 3D
    if rig.p.get('_floor') and not rig.p.get('pitch') and not getattr(rig, '_on_floor', False):
        return _draw_on_floor(cr, rig, face, debug, only)    # round 3: a body resting on the floor flattens on it
    if only is None or 2 in only:
        rig.torso_outline = None         # set again when the torso is drawn (seamed, up_fn)
    if only is None:
        rig.arm_quad = None              # set again when an upper arm is drawn (seamed)
    st, B, J, k = rig.st, rig.st['build'], rig.J, rig.k
    S = st['skin_set']
    pal = st['palette']
    th = rad(rig.p['yaw'])
    shade_col = hexc(pal.get('shade', '#1D2033'))

    def P(name):
        return rig.proj(J[name])

    def far(col, depth, ref):
        kf = smooth(-depth / max(ref, 1e-6)) * S['farShade']
        return mix(col, shadow_of(col), kf)

    # Shading is set per joint, not per part, and a limb blends from one joint's tone to the next. Shoulders
    # and hips are where a limb joins the body: they take the body's own tone, so a sleeve or a trouser leg
    # meets the shirt or the seat with no seam, and the elbow and knee have none either.
    def tone(col, pt, ref, attach=False):
        return col if attach else far(col, pt[2], ref)

    parts = []   # (depth, order, fn)
    # the seat's half width at its widest low row, seen from this yaw, less the hip joint's offset: twice that
    # is the width a trouser leg needs at the top to meet the seat's side
    W0, D0 = st['torso'][-1][1], st['torso'][-1][2]
    seat_half = math.sqrt((W0 * math.sin(th)) ** 2 + (D0 * math.cos(th)) ** 2)
    hip_off = abs(B['hipW'] * math.sin(th))
    seat_w = max(B['wThigh'], 2 * (seat_half - hip_off) * .98)

    # legs: thigh+shin in trousers, shoe
    for nm, side in (('R', 1), ('L', -1)):
        hip, kn, an = P('hip' + nm), P('knee' + nm), P('ankle' + nm)
        heel, toe = P('heel' + nm), P('toe' + nm)
        d = (hip[2] + kn[2] + an[2]) / 3

        def leg_fn(cr, hip=hip, kn=kn, an=an, heel=heel, toe=toe, d=d, nm=nm, part='all'):
            # a leg never shows above the top's hem: its round top, sorted over the torso in a turn, stood up over
            # the shirt as a hump (owner's review, 9 Dec: "circular elements ... trespassing the pants and going up
            # the shirt")
            wl, wa = hem_line(rig)
            cr.save()
            cr.translate(*wl[:2])
            cr.rotate(wa)
            cr.rectangle(-1e5, 0, 2e5, 2e5)
            cr.restore()
            cr.save()
            cr.clip()
            _leg(cr, hip, kn, an, heel, toe, d, nm, part)
            cr.restore()

        def _leg(cr, hip, kn, an, heel, toe, d, nm, part='all'):
            ref = B['hipW']
            T = hexc(pal['trousers'])
            sk = hexc(pal['skin'])
            hem = (kn[0] + (an[0] - kn[0]) * .9, kn[1] + (an[1] - kn[1]) * .9, an[2])
            # the shoe first, the hem over it: the ankle cap stays inside the hem (no bump above the shoe)
            shoe = lambda: shoe_draw(cr, rig, nm, tone(hexc(pal['shoe']), an, ref),
                                     tone(hexc(pal.get('sole', '#FFFFFF')), an, ref))
            if st.get('legwear', 'trousers') == 'shorts':
                # bare legs, the shoe over the bare ankle, then the shorts from the seat to above the knee, cut
                # straight and only a little wider than the thigh (a flare read as a skirt)
                # the bare thigh starts just inside the hem: under the shorts it would only peek out as slivers
                u0 = .6
                th0 = tuple(hip[i] + (kn[i] - hip[i]) * u0 for i in range(3))
                if part != 'shin':
                    limb(cr, th0, kn, lerp(B['wThigh'], B['wKnee'], u0) * k, B['wKnee'] * k, S['belly'] * .5 * k,
                         (tone(sk, th0, ref), tone(sk, kn, ref)))
                if part != 'thigh':
                    limb(cr, kn, an, B['wKnee'] * k, B['wAnkle'] * k, S['belly'] * .7 * k, (tone(sk, kn, ref), tone(sk, an, ref)))
                    shoe()
                end = (hip[0] + (kn[0] - hip[0]) * .7, hip[1] + (kn[1] - hip[1]) * .7, kn[2])
                if part == 'shin':
                    return
                limb(cr, hip, end, max(B['wThigh'] * 1.06, seat_w) * k, lerp(B['wThigh'], B['wKnee'], .7) * 1.1 * k, S['belly'] * k,
                     (tone(T, hip, ref, True), tone(T, end, ref), .5),
                     ends=(True, False))
            else:
                if part != 'thigh':
                    shoe()
                    cr.set_source_rgba(*tone(hexc(pal['shoe']), an, ref))
                    cr.arc(an[0], an[1], B['wAnkle'] * k * .45, 0, 2 * math.pi)
                    cr.fill()
                # the trouser leg starts as wide as the seat above it, so the hip runs straight into the leg (a
                # narrower thigh left a step under the seat: a nappy, not trousers)
                # no muscle belly on a trouser leg: cloth hangs straight from the seat, and a belly at the top of the
                # thigh pushed out past the seat's side, a bump that read as wide hips (review, 9 Dec)
                if part != 'shin':
                    limb(cr, hip, kn, seat_w * k, B['wKnee'] * k, 0.0, (tone(T, hip, ref, True), tone(T, kn, ref), .45))
                # the hem stops a little above the ankle, so the shoe shows below it in every view
                # cut square, like a real trouser hem
                if part == 'thigh':
                    return
                limb(cr, kn, hem, B['wKnee'] * k, B['wAnkle'] * 1.12 * k, S['belly'] * .7 * k, (tone(T, kn, ref), tone(T, hem, ref)),
                     ends=(True, False))
        if nm in rig.ffrm:
            # round 3: a twisted leg (crossed shins, a knee turned out) sorts its thigh and its shin apart, so one shin
            # crosses in front of the other while its own thigh stays behind
            parts.append(((hip[2] + kn[2]) / 2, 1, lambda cr, f=leg_fn: f(cr, part='thigh')))
            parts.append(((kn[2] + an[2]) / 2 + .02, 1, lambda cr, f=leg_fn: f(cr, part='shin')))
        else:
            parts.append((d, 1, leg_fn))
        # the thighs alone, drawn again only when asked (only={1.05}): a chair's seat goes over the shins that hang
        # behind it and under the thighs that lie on it (workdesk)
        parts.append((d, 1.05, lambda cr, f=leg_fn: f(cr, part='thigh')))

    # pelvis (shorts/trousers top) and torso: one shape from a width/depth profile per style
    def torso_fn(cr):
        hipC = rig.proj(trunk_pt(rig, rig.hipC))
        prof = list(st['torso'])
        # a shirt has a shoulder line: from the collar it runs out level to the shoulder joint, so the top of the
        # sleeve sits flush with it. Without this row the arm's top stood above a sloping torso like a shoulder
        # pad (round 4). Depth and offset are taken between the collar and chest rows.
        (u0_, W0_, D0_, F0_), (u1_, W1_, D1_, F1_) = prof[0], prof[1]
        su = lerp(u0_, u1_, SHOULDER_U)
        sw = max(B['shW'] * SHOULDER_W, lerp(W0_, W1_, SHOULDER_U))
        # the collar hugs the neck: a wide, deep top row stood out around the neck like a plate, and behind it
        # in a side view (review, 9 Dec: "too much t-shirt above the collar")
        W0_, D0_ = min(W0_, B['wNeck'] * COLLAR[0]), min(D0_, B['wNeck'] * COLLAR[1])
        u0_ = max(u0_, COLLAR[2] / B['torso'])
        prof[0] = (u0_, W0_, D0_, F0_)
        su = SHOULDER_Y / B['torso']                    # the shoulder line, below the collar
        # the shoulder rows are broad but not deep: seen from the side the top of the body slopes from the neck down
        # to the chest and the upper back, the deltoid under it. With half the chest's depth up there, a turned
        # figure had a flat-topped block for shoulders, the neck stuck in its middle (owner, 14 Dec: "not
        # forgetting the shapes of shoulders")
        prof.insert(1, (su, sw, lerp(D0_, D1_, SHOULDER_D[1]), lerp(F0_, F1_, SHOULDER_D[1])))
        # and from the collar the line slopes down to the shoulder (the trapezius), instead of running out level
        # and turning a corner: a box with a head on it (review, 9 Dec)
        prof.insert(1, (lerp(u0_, su, TRAP[0]), lerp(W0_, sw, TRAP[1]), lerp(D0_, D1_, SHOULDER_D[0]), lerp(F0_, F1_, SHOULDER_D[0])))
        up_ = (shoulder_up(rig.p, 'R') + shoulder_up(rig.p, 'L')) / 2
        if up_:          # round 3: a shrug lifts the shoulder line; the collar rises less, so the neck sinks between them
            c_ = SHOULDER_COLLAR * up_
            for i_, w_ in ((0, c_), (1, lerp(c_, up_, TRAP[0])), (2, up_)):
                prof[i_] = (prof[i_][0] - w_ / B['torso'],) + tuple(prof[i_][1:])
        shY = rig.hipC[2] - B['torso']
        # a rounded seat: the profile's last row is closed with a quarter-ellipse in every view (a seat seen from
        # the side, a crotch between the thighs from the front), not a straight hem: a flat bottom read as a skirt
        u0, W0, D0, F0 = prof[-1]
        n_rows = len(prof)                       # the rows before the seat's rounding
        cap = st.get('seat', .55) * min(W0, D0) / B['torso']
        for deg in (18, 36, 54, 70, 82, 90):
            ph = rad(deg)
            prof.append((u0 + cap * math.sin(ph), max(W0 * math.cos(ph), .02), max(D0 * math.cos(ph), .02), F0))
        left, right = [], []
        for (u, W, D, F) in prof:
            y = lerp(shY, rig.hipC[2], u)
            half = math.sqrt((W * math.sin(th)) ** 2 + (D * math.cos(th)) ** 2)
            c = trunk_pt(rig, (F, 0, y))
            cx, cy, _ = rig.proj(c)
            # the lean tilts the cross-section line with the spine
            a = rad(rig.lean) * math.cos(th)
            if rig.side:                 # a side bend turns the cross-section with the spine, seen from the front
                a += trunk_tilt(rig, y, th)
            ux, uy = math.cos(a), math.sin(a)
            left.append((cx - ux * half * k, cy - uy * half * k))
            right.append((cx + ux * half * k, cy + uy * half * k))
        pts = left + list(reversed(right))
        rig.torso_outline = pts          # for the seam an arm of the same colour draws where it crosses the body
        # trousers: the lower band
        n = len(prof)
        cut = st['waist'] + hem_drop(st)   # an untucked top (a jacket, a hoodie, a suit) runs over the waistband
        # each region is painted once (shirt above the waist, trousers below), each clipped to the outline:
        # painting the shirt everywhere and the trousers over it left a shirt-coloured hairline on the seat edge
        wy = lerp(shY, rig.hipC[2], cut)
        wl = rig.proj(trunk_pt(rig, (0, 0, wy)))
        a = rad(rig.lean) * math.cos(th)
        if rig.side:
            a += trunk_tilt(rig, wy, th)
        for col, y0 in ((pal['shirt'], -1000), (pal['trousers'], 0)):
            cr.save()
            smooth_poly(cr, pts)
            cr.clip()
            cr.translate(wl[0], wl[1])
            cr.rotate(a)
            cr.rectangle(-1000, y0, 2000, 1000)
            cr.set_source_rgba(*hexc(col))
            cr.fill()
            cr.restore()
        if outfit_of(st) in ('suit', 'jacket'):
            # the jacket's skirt: from the hips it hangs straight down over the seat to its hem, a little wider than
            # the body (owner's review, 9 Dec: "shouldn't suits be a little bit longer?"). The legs are clipped to
            # below the hem, so they only show under it.
            L0, R0 = left[n_rows - 2], right[n_rows - 2]
            hy = wl[1] - L0[1]
            dx, dy = -math.sin(a) * hy, math.cos(a) * hy
            fl = 0.0     # no flare: its corners stuck out past the hips as spikes (owner, 13 Dec: "the jacket has spikes")
            if math.hypot(dx, dy) < .06 * k:
                pass     # seen from the front the skirt is a sliver: it drew a dark line across the trousers (owner, 13 Dec)
            else:
              cr.set_source_rgba(*hexc(pal['shirt']))
              cr.move_to(*L0)
              cr.line_to(L0[0] + dx - fl, L0[1] + dy)
              cr.line_to(R0[0] + dx + fl, R0[1] + dy + (R0[1] - L0[1]))
              cr.line_to(*R0)
              cr.close_path()
              cr.fill()
        cr.save()
        smooth_poly(cr, pts)
        cr.clip()
        cr.translate(wl[0], wl[1])
        cr.rotate(a)
        if S.get('belt') and not hem_drop(st):           # a belt shows only under a tucked-in top
            cr.set_source_rgba(*hexc(pal['belt']))
            cr.rectangle(-1000, -0.06 * k, 2000, 0.12 * k)
            cr.fill()
        cr.restore()
        o = outfit_of(st)
        shoulder_fill(cr, rig, o, pal, prof, shY)
        if o not in ('tee', 'tank', 'longsleeve') or st.get('sash'):
            outfit_torso(cr, rig, o, prof, shY, cut, pts, wl, a, shade_col)
        # neckline: a notch in the neck's own tone that opens as the chest turns to the camera. It is never a
        # blend of shirt and skin (half-way, that drew a pale ring around the collar in a three-quarter view)
        fr = smooth((math.sin(th) - .3) / .5)
        if fr > 0 and S.get('neckline', True) and o != 'suit':   # a suit's shirt closes up to its collar
            nb = rig.proj(J['neckB'])
            hw, dp = .2 * k * (.55 + .45 * fr), .3 * k * fr
            ring = {'sweater': rib_col(hexc(pal['shirt'])), 'hoodie': rib_col(hexc(pal['shirt'])),
                    'layered': under_col(pal)}.get(o)
            if ring:          # a ribbed collar, or the long sleeve's crew neck showing inside the tee's
                cr.set_source_rgba(*ring)
                w2, d2 = hw + .05 * k, dp + .05 * k * fr
                cr.move_to(nb[0] - w2, nb[1] + .02 * k)
                cr.curve_to(nb[0] - w2 * .6, nb[1] + d2, nb[0] + w2 * .6, nb[1] + d2, nb[0] + w2, nb[1] + .02 * k)
                cr.close_path()
                cr.fill()
            # under a high collar the opening is the shirt's starched front, not skin
            cr.set_source_rgba(*mix(COLLAR_W if st.get('collar') == 'high' else hexc(pal['skin']), shade_col, .12))
            cr.move_to(nb[0] - hw, nb[1] + .02 * k)
            cr.curve_to(nb[0] - hw * .6, nb[1] + dp, nb[0] + hw * .6, nb[1] + dp, nb[0] + hw, nb[1] + .02 * k)
            cr.close_path()
            cr.fill()
    parts.append((0.0, 2, torso_fn))

    # hanging hair: behind the neck and the back, so under the torso (and over the far arm, which is further
    # back). Order 1.9 puts it after the legs at the same depth and before the torso.
    tilt = rig.p.get('tilt', 0.0)

    def rolled(cr):                    # tilt: the head rolls sideways about the top of the neck (+ to its left)
        if tilt:
            nx, ny = P('neckT')[:2]
            cr.translate(nx, ny); cr.rotate(rad(tilt)); cr.translate(-nx, -ny)

    def hair_back_fn(cr):
        cr.save(); rolled(cr)
        clipped = hat_clip(cr, rig, P('headC'))
        draw_hair_back(cr, rig, P('headC'))
        if clipped:
            cr.restore()
        cr.restore()
    parts.append((0.0, 1.9, hair_back_fn))

    # head: neck, hanging hair again when the back is turned to us (over the shirt and the neck), head, ears,
    # face, front hair
    def head_fn(cr):
        nb, nt, hc = P('neckB'), P('neckT'), P('headC')
        skin = hexc(pal['skin'])
        # its base cut nearly flat into the torso: a round end showed as a U dipping into the shirt beside a turned
        # shoulder, a front neckline on a side view (owner, 14 Dec)
        limb(cr, nb, nt, B['wNeck'] * k, B['wNeck'] * k * .92, 0, mix(skin, shade_col, .12), ends=(NECK_BASE, True))
        if st.get('collar') == 'high':
            draw_high_collar(cr, rig, nb, nt)
        cr.save(); rolled(cr)
        clipped = hat_clip(cr, rig, hc)
        draw_head(cr, rig, hc, face)
        # as the back of the head turns to us, hanging hair falls from the crown over the head, the neck and the back:
        # drawn only under the head, the skull showed as a bald dome above a curtain of hair (owner, 11 Dec: "her head
        # is appearing below the hair ... She looks like a little bald"). Its front edge comes round with the turn;
        # it used to fade in, and a see-through veil of hair lay over the cheek and the shirt
        if st['face']['hair'] in HANGING and back_clip(cr, rig, hc):
            draw_hair_back(cr, rig, hc, over=True)
            cr.restore()
        if clipped:
            cr.restore()
        draw_hat(cr, rig, hc)
        cr.restore()
    parts.append((0.0, 3, head_fn))

    # arms: upper (sleeve), forearm, mitten hand. Upper and lower parts sort separately.
    for nm, side in (('R', 1), ('L', -1)):
        sh, el, wr, hd = P('sh' + nm), P('elbow' + nm), P('wrist' + nm), P('hand' + nm)
        d_up, d_lo = arm_depths(rig, nm)
        ref = B['shW']

        # the shoulder dome: flat while the arm hangs by the body (a shirt's shoulder line), rounding out as the
        # arm lifts away from it (bent over or arms up, a flat top left a notch with the neck showing through)
        down = v_add(rig.hipC, v_scale(J['neckB'], -1))
        bone = v_add(J['elbow' + nm], v_scale(J['sh' + nm], -1))
        cosa = sum(a * b for a, b in zip(down, bone)) / max(v_len(down) * v_len(bone), 1e-9)
        lift = math.degrees(math.acos(clamp(cosa, -1, 1)))
        rest = 1 - smooth((lift - 30) / 45)
        dome = lerp(SLEEVE_TOP, SHOULDER, rest)

        side_k = smooth((abs(math.cos(th)) - .8) / .15)     # 0 from the front to three quarters, 1 side on

        def cap_start(w, sh=sh, el=el, dome=dome, rest=rest):
            """The arm's start moved down the bone, so a rounder cap still reaches only SHOULDER_TOP half widths
            above the joint: the outer corner rounds off without standing up above the shoulder line (a taller
            cap read as a puffed sleeve, round 4). None of it once the arm lifts, where the full round cap is
            what closes the shoulder."""
            dx, dy = el[0] - sh[0], el[1] - sh[1]
            n = math.hypot(dx, dy) or 1.0
            sft = max(0.0, dome - SHOULDER_TOP) * w / 2 * rest
            # turned to the side, the hanging arm's top sits under the slope from the neck (the trapezius), not up
            # level with the neck's base: there it stood up as a dome beside the neck (owner, 14 Dec: "not
            # forgetting the shapes of shoulders")
            sft += SIDE_CAP_DROP * w / 2 * rest * side_k
            return (sh[0] + dx / n * sft, sh[1] + dy / n * sft, sh[2])

        def up_fn(cr, sh=sh, el=el, d=d_up, dome=dome, cap_start=cap_start, lift=lift, nm=nm, rest=rest):
            o = outfit_of(st)
            SH, SK = hexc(pal['shirt']), hexc(pal['skin'])
            S3, E3 = J['sh' + nm], J['elbow' + nm]
            if rest * side_k > 0:          # side on, the hanging arm's top sits under the trapezius (see cap_start)
                bl = v_len(v_add(E3, v_scale(S3, -1))) or 1.0
                S3 = v_add(S3, v_scale(v_add(E3, v_scale(S3, -1)), SIDE_CAP_DROP * B['wUpper'] * .5 * rest * side_k / bl))
            if not hasattr(rig, 'cap_top'):
                rig.cap_top = {}
            rig.cap_top[nm] = rig.proj(S3)[1] - B['wUpper'] * .5 * k     # for shoulder_problems
            if ARM_WEB and getattr(rig, 'arm_web', False) and rest > .5 and getattr(rig, 'torso_outline', None) is None:
                # a hanging arm behind a seated body at a desk (drawn before it; workdesk sets rig.arm_web): the cloth
                # between the arm's inner side and the body, so a sliver of the room seen between them past the body does not read as a white spike
                # (owner, 11 Dec, the desk orbit: a light triangle by the wrist)
                sp = rig.proj((E3[0], 0.0, E3[2]))
                dx, dy = sp[0] - el[0], sp[1] - el[1]
                dn = math.hypot(dx, dy) or 1.0
                g = min(dn, B['wElbow'] * k * 1.2)
                ux, uy = dx / dn * g, dy / dn * g
                cr.set_source_rgba(*tone(SH, el, ref))
                bx, by = el[0] - sh[0], el[1] - sh[1]
                bn = math.hypot(bx, by) or 1.0
                e2 = (el[0] + bx / bn * B['wElbow'] * k * .5, el[1] + by / bn * B['wElbow'] * k * .5)   # round the elbow
                cr.move_to(*sh[:2]); cr.line_to(*e2); cr.line_to(e2[0] + ux, e2[1] + uy); cr.line_to(sh[0] + ux, sh[1] + uy)
                cr.close_path(); cr.fill()
            sl = lerp(.5, .3, smooth((lift - 60) / 90))
            if o == 'tank':              # a bare upper arm: a limb with a muscle and a rounded top
                limb(cr, cap_start(B['wUpper'] * k), el, B['wUpper'] * k, B['wElbow'] * k, S['belly'] * .8 * k,
                     (tone(SK, sh, ref, True), tone(SK, el, ref)), ends=(dome, True))
            elif o == 'tee':             # under a short sleeve the bare arm starts at the hem, cut flat: a muscle or
                # a round top drawn from the shoulder stood out of the sleeve as crescents (review, 9 Dec)
                M3 = tuple(S3[i] + (E3[i] - S3[i]) * sl for i in range(3))
                mid = rig.proj(M3)
                tube(cr, rig, M3, E3, lerp(B['wUpper'], B['wElbow'], sl) * .5, B['wElbow'] * .5,
                     (tone(SK, mid, ref), tone(SK, el, ref)))
            else:                        # a long sleeve: one cloth tube to the elbow, the elbow a round joint
                A = under_col(pal) if o == 'layered' else SH
                bk = BULK.get(o, 1.0)
                tube(cr, rig, S3, E3, B['wUpper'] * .5 * bk, B['wElbow'] * .5 * bk, (tone(A, sh, ref, True), tone(A, el, ref)), cap=True)
                cr.set_source_rgba(*tone(A, el, ref))
                cr.arc(el[0], el[1], B['wElbow'] * .5 * bk * k, 0, 2 * math.pi)
                cr.fill()
            if o in ('tee', 'layered'):   # a short sleeve over its top half: a tube cut flat at both ends
                # a raised arm pulls the sleeve up toward the shoulder (cloth bunches there): at full length it stood
                # beside the head as a block (review, 9 Dec: sleeves in every shoulder position)
                M3 = tuple(S3[i] + (E3[i] - S3[i]) * sl for i in range(3))
                mid = rig.proj(M3)
                up_ = raised(v_add(E3, v_scale(S3, -1)))   # a raised sleeve hangs slack round the arm: slimmer, less flare
                tube(cr, rig, S3, M3, B['wUpper'] * lerp(.55, .5, up_), B['wUpper'] * lerp(SLEEVE_FLARE, 1.04, up_) * .5, (tone(SH, sh, ref, True), tone(SH, mid, ref)), cap=True)
                if facing(rig, S3, E3) > .35:
                    # the arm comes out of the opening toward the camera: the part past the hem goes over it
                    U = SK if o == 'tee' else under_col(pal)
                    tube(cr, rig, M3, E3, lerp(B['wUpper'], B['wElbow'], sl) * .5, B['wElbow'] * .5,
                         (tone(U, mid, ref), tone(U, el, ref)))

        def lo_fn(cr, sh=sh, el=el, wr=wr, hd=hd, d=d_lo, side=side, nm=nm):
            o = outfit_of(st)
            if o in ('tee', 'tank'):
                C = hexc(pal['skin'])
                limb(cr, el, wr, B['wElbow'] * k, B['wWrist'] * k, S['belly'] * .5 * k, (tone(C, el, ref), tone(C, wr, ref)))
            else:
                # the sleeve runs on to a cuff a little over the base of the hand (cut at the wrist itself, a raised
                # arm showed a gap between cuff and mitten, round 4), a little wider than the wrist, cut flat
                C = under_col(pal) if o == 'layered' else hexc(pal['shirt'])
                E3, W3, H3 = J['elbow' + nm], J['wrist' + nm], J['hand' + nm]
                C3 = tuple(W3[i] + (H3[i] - W3[i]) * .3 for i in range(3))
                bk = BULK.get(o, 1.0)
                cr.set_source_rgba(*tone(C, el, ref))
                cr.arc(el[0], el[1], B['wElbow'] * .5 * bk * k, 0, 2 * math.pi)
                cr.fill()
                tube(cr, rig, E3, C3, B['wElbow'] * .5 * bk, B['wWrist'] * .59, (tone(C, el, ref), tone(C, wr, ref)))
                if o == 'suit':       # the shirt's cuff shows past the jacket's sleeve
                    U = under_col(pal)
                    R3 = tuple(E3[i] + (C3[i] - E3[i]) * .86 for i in range(3))
                    tube(cr, rig, R3, C3, B['wWrist'] * .56, B['wWrist'] * .56, (tone(U, wr, ref), tone(U, wr, ref)))
                if o in RIBBED:       # a ribbed cuff: the last fifth of the sleeve, a step darker and snug
                    R3 = tuple(E3[i] + (C3[i] - E3[i]) * .8 for i in range(3))
                    R = rib_col(C)
                    tube(cr, rig, R3, C3, lerp(B['wElbow'] * .5 * bk, B['wWrist'] * .59, .8) * 1.02, B['wWrist'] * .6, (tone(R, wr, ref), tone(R, wr, ref)))
            hcol = tone(hexc(pal['skin']), wr, ref)
            rig.hands[nm] = (wr, hd, B['hand'] * k, hcol)
            if rig.p.get('hand' + nm) == 'held':
                pass      # a hand that holds a thing is a 3D hand (motionkit.hands), drawn with what it holds
            elif rig.p.get('hand' + nm) is None:
                draw_hand(cr, wr, hd, B['hand'] * k, hcol, side, th, S)
            else:
                draw_hand_shape(cr, wr, hd, B['hand'] * k, hcol, rig.p['hand' + nm], rig.thumb_lat(nm), S)
        up_fn, lo_fn = seamed(up_fn, rig, st, 'up', nm), seamed(lo_fn, rig, st, 'lo', nm)
        up_fn.arm = lo_fn.arm = nm
        lo_fn.ring = outfit_of(st) not in ('tee', 'tank', 'layered')
        lo_fn.dir = (wr[0] - el[0], wr[1] - el[1])
        bias = 0.02          # arms over the torso when equally deep (front view)
        parts.append((d_up + bias, 4, up_fn))
        if st.get('sash') and nm == ((st['sash'].get('side', SASH['side']) if isinstance(st['sash'], dict) else SASH['side'])):
            def sash_fn(cr):     # the sash's top again, over the arm on its shoulder (drawn once the torso set it up)
                f = getattr(rig, 'sash_shoulder', None)
                if f:
                    f(cr)
            parts.append((d_up + bias, 4.5, sash_fn))
        parts.append((d_lo + bias + 1e-3, 5, lo_fn))

    # hanging hair lies on the back, behind both shoulders and sleeves, until the back turns to the camera (owner,
    # 11 Dec: "her hair that is behind everything, still appearing on top of the short sleeve of her shirt")
    if back_hair_turned(rig) < .5:
        ups = [t[0] for t in parts if t[1] == 4]
        if ups:
            lo = min(min(ups), 0.0) - 1e-3
            parts = [(lo, o_, f_) if o_ == 1.9 else (d_, o_, f_) for d_, o_, f_ in parts]
    parts.sort(key=lambda t: (t[0], t[1]))
    # Flat fills with no outlines: a part over a part of its own colour (a sleeve over the shirt, a hand on the
    # face, a thigh over the trousers) would vanish. So each part first casts a soft flat shadow, offset down
    # and away from a light at the top left, that falls only on the figure already painted, never on the
    # background: it is a shadow on the body, not a border.
    cast = S.get('cast', .26)
    off = (.035 * k, .06 * k)

    def cast_shadow(fn):
        # A shadow shows only where the offset moves it out from under its caster. A forearm lying along the
        # offset shows a 1-2 px dark edge, which reads as a seam, not a shadow: it fades out there (smoothly,
        # so it never pops in a turn) and is full where it falls as a band beside the arm.
        dx, dy = fn.dir
        n = math.hypot(dx, dy) or 1.0
        across = abs(off[0] * dy - off[1] * dx) / n / math.hypot(*off)
        amt = cast * smooth((across - .5) / .4)
        ring = getattr(fn, 'ring', False)
        if ring:
            # a sleeve in the shirt's own colour (one colour from shoulder to cuff, review 9 Dec) would vanish
            # where the forearm lies on the chest, so it sits in a thin contact shadow all round, not only on
            # the side away from the light
            amt = max(amt, cast * 1.1)
        if amt <= .005:
            return
        G = cr.get_group_target()
        cr.push_group()
        offs = [off]
        if ring:
            r = .04 * k
            offs += [(off[0] * .4 + r * math.cos(i * math.pi / 4), off[1] * .4 + r * math.sin(i * math.pi / 4)) for i in range(8)]
        for o_ in offs:
            cr.save()
            cr.translate(*o_)
            fn(cr)
            cr.restore()
        shape = cr.pop_group()
        cr.push_group()
        cr.set_source_rgba(*shade_col[:3], amt)
        cr.mask(shape)
        shadow = cr.pop_group()
        cr.save()
        cr.set_source(shadow)
        cr.identity_matrix()
        cr.mask_surface(G, 0, 0)
        cr.restore()

    # Only a forearm with its hand casts: it is the part that crosses the body (a hand on the face, an arm over
    # the shirt). Its shadow is laid down just before its own upper arm is painted, so the arm never shades
    # itself (that drew a dark crescent at the elbow). A sleeve, a trouser leg, the torso or the head casting
    # would draw a dark line where it joins the body: a seam.
    # The shadow goes down before whichever part of the arm is painted first: with the hand behind the back,
    # seen from behind, the forearm sorts under its upper arm, and a shadow laid with the upper arm then fell
    # on the forearm itself and darkened it (round 5, the layer check).
    lower = {fn.arm: fn for _, order, fn in parts if order == 5}
    shadowed = set()
    cr.push_group()
    for _, order, fn in parts:
        arm = getattr(fn, 'arm', None)
        if cast and order in (4, 5) and arm in lower and arm not in shadowed:
            shadowed.add(arm)
            if only is None or (4, arm) in only or 4 in only:
                cast_shadow(lower[arm])
        if only is not None and order not in only and (order, arm) not in only:
            continue
        if order == 1.05 and only is None:
            continue
        fn(cr)
    cr.pop_group_to_source()
    cr.paint()

    if debug:
        draw_skeleton(cr, rig)


def outfit_torso(cr, rig, o, prof, shY, cut, outline, wl, ang, shade_col):
    """what an outfit adds on the torso, inside its outline: the tee showing down an open front, an open shirt's
    collar, a jacket's zip and collar, a hoodie's hood, pocket and drawstrings, ribbed hems. Each piece sits on the
    torso's surface (a strip between two angles round the body), so it turns with the body and hides behind it."""
    st, B, pal, k = rig.st, rig.st['build'], rig.st['palette'], rig.k
    th = rad(rig.p['yaw'])
    SH = hexc(pal['shirt'])

    def row(u):
        """the profile (W, D, F) at u, between its rows"""
        for (ua, Wa, Da, Fa), (ub, Wb, Db, Fb) in zip(prof, prof[1:]):
            if ua <= u <= ub:
                f = (u - ua) / max(ub - ua, 1e-9)
                return lerp(Wa, Wb, f), lerp(Da, Db, f), lerp(Fa, Fb, f)
        return prof[0][1:] if u < prof[0][0] else prof[-1][1:]

    def surf(u, phi):
        """the screen point at u, phi on the torso (phi 0 the middle of the chest, pi the spine), and how much it
        faces the camera (> 0 seen)"""
        W, D, F = row(u)
        y = lerp(shY, rig.hipC[2], u)
        q = trunk_pt(rig, (F + D * math.cos(phi), W * math.sin(phi), y))
        return rig.proj(q), math.cos(phi) / D * math.sin(th) + math.sin(phi) / W * math.cos(th)

    REF = row(.34)[0]       # the chest's half breadth: a front piece's angle times it is its width across, in hu
    PEAK = max(((u, D, F) for u, W, D, F in prof[3:] if u <= cut), key=lambda r: r[1] + r[2])   # the most forward row
    ru = lerp(prof[0][0], cut, .5) if o == 'suit' else PEAK[0]          # the button, or the most forward row
    ROLL = (ru, max(row(ru)[2] + row(ru)[1] * FRONT_IN, PEAK[2] + PEAK[1] * FRONT_IN))   # its height and depth

    def front(u, phi):
        """the screen point on the front of the clothes, phi x REF hu across the middle of the chest, and how much it
        faces the camera. A jacket's front, its lapels, the shirt and tie in its V lie on a front FLATTER than the
        torso's round section, and are placed by width, not by angle: by angle, on the shoulder rows (twice as broad
        as the neck) the V and lapels fanned out over the shoulders, and turned sideways they lay across the
        shoulder like a sash (owner, 14 Dec: "they look like collars facing the camera straight, but they're
        actually on their sides"). Past the torso's outline the flat front is clipped: the far lapel makes the edge."""
        W, D, F = row(u)
        u0, d0 = prof[0][0], prof[0][3] + prof[0][2] * FRONT_IN
        if u < ROLL[0]:
            # down to the button (or the chest's most forward row) the front runs STRAIGHT from the throat, as a
            # jacket's lapels fold on a straight roll line from the collar to the top button: following the torso's
            # rows, it ran out level over the shoulders' broad top before turning down, a stripe along the shoulder
            # seen from the side (owner, 14 Dec). The lapels and the V lie on that line, whatever the chest does.
            f = (u - u0) / max(ROLL[0] - u0, 1e-9)
            D, F = D, lerp(d0, ROLL[1], f) - D * FRONT_IN
        else:
            # below it the cloth hangs straight down (a jacket drapes from the bust or the belly, it does not follow
            # the body back in under it): following it, the opening's edges bent into a kink in a three-quarter view
            # (owner, 14 Dec: the jacket misaligned round the T-shirt)
            D, F = D, max(F + D * FRONT_IN, ROLL[1]) - D * FRONT_IN
        if FRONT_BY_ANGLE:        # the old placement, kept only for front_problems' self-test
            return surf(u, phi)
        s = max(-.97 * W, min(.97 * W, phi * REF))
        r = math.sqrt(1 - (s / W) ** 2)
        D = D * FRONT_IN
        d = F + D * (1 - FRONT_FLAT * (1 - r))       # F + D: the front line's depth (set above), flatter to the sides
        y = lerp(shY, rig.hipC[2], u)
        q = trunk_pt(rig, (d, s, y))
        return rig.proj(q), math.sin(th) + D * FRONT_FLAT * s / (W * W * r) * math.cos(th)

    rig.front_polys = []    # (name, screen polygon) of the named front pieces, for front_problems
    rig.front_ref = dict(neck=rig.proj(rig.J['neckB']), outline=outline,
                         chest_y=rig.proj(trunk_pt(rig, (0, 0, lerp(shY, rig.hipC[2], prof[3][0]))))[1])

    def strip(u0, u1, phis, col, n=10, m=10, on=front, name=None):
        """paint the seen part of the strip between phis(t) = (a, b), t 0 at u0 and 1 at u1, on the clothes' front
        (on=front) or round the body by angle (on=surf: a hood down the back, a sash)"""
        L, R = [], []
        for i in range(n + 1):
            t = i / n
            pa, pb = phis(t)
            seen = [p for p, v in (on(lerp(u0, u1, t), lerp(pa, pb, j / m)) for j in range(m + 1)) if v > 0]
            if seen:
                L.append(min(seen, key=lambda p: p[0])[:2])
                R.append(max(seen, key=lambda p: p[0])[:2])
        if len(L) < 2:
            return
        if name:
            rig.front_polys.append((name, L + R[::-1]))
        cr.set_source_rgba(*col)
        cr.move_to(*L[0])
        for p in L[1:] + R[::-1]:
            cr.line_to(*p)
        cr.close_path()
        cr.fill()

    round_strip = lambda *a, **kw: strip(*a, on=surf, **kw)   # a sash goes round the body by angle
    top = prof[0][0]
    cr.save()
    smooth_poly(cr, outline)
    cr.clip()
    if o == 'hoodie':
        # the hood lies down the back in a point, and rolls round the back of the neck (seen beside the neck
        # from the front)
        HD = mix(SH, shade_col, .16)
        strip(top, top + .3, lambda t: (math.pi - .62 * (1 - t) - .05, math.pi + .62 * (1 - t) + .05), HD, on=surf)
    if o in RIBBED:          # a ribbed hem just above the waist, all the way round
        cr.save()
        cr.translate(*wl[:2])
        cr.rotate(ang)
        cr.rectangle(-1000, -.075 * k, 2000, .075 * k)
        cr.set_source_rgba(*rib_col(SH))
        cr.fill()
        cr.restore()
    if o == 'hoodie':        # the front pocket, a step darker, wider at the bottom
        strip(cut - .3, cut - .08, lambda t: (-lerp(.42, .62, t), lerp(.42, .62, t)), mix(SH, shade_col, .12))
    if o == 'suit':
        # a suit: a shirt and tie in a V that closes at the button, lapels folded over the jacket's edges, buttons
        bu = lerp(top, cut, .5)                         # the button: the V closes here
        # the V's half opening, t 0 at the collar, 1 at the button. Three flat shapes only (the shirt's V, the tie,
        # the lapels): collar rings and collar points read as clutter (owner, 14 Dec: "so confusing ... can we
        # simplify those"). Turned away from the front the V narrows, so a side view is the jacket and a lapel.
        opn = lerp(V_SIDE, 1.0, smooth((abs(math.sin(th)) - .2) / .7))
        g = lambda t: lerp(.42, .02, smooth(t)) * opn
        strip(top, bu, lambda t: (-g(t), g(t)), under_col(pal), name='shirt')
        TC = hexc(pal['tie']) if 'tie' in pal else TIE
        # the tie widens down, and tucks under the jacket where the lapels meet: never wider than the V it hangs in
        # (wider, its end lay over the jacket's closed front, owner, 14 Dec: "his tie appearing on top of his coat")
        tw = lambda t: min(lerp(.06, .12, t), .8 * g((lerp(top + .02, bu - .01, t) - top) / (bu - top)))
        strip(top + .02, bu - .01, lambda t: (-tw(t), tw(t)), TC, m=4, name='tie')
        LP = mix(SH, shade_col, .32) if luma(SH) > .25 else mix(SH, (1, 1, 1, 1), .14)
        # the lapels, widest at the chest, to a point at the button. They stand off the chest, so turned away from
        # the front the near one covers the shirt and the tie behind it (owner, 14 Dec: the tie over the coat)
        near, turn = (1 if math.cos(th) > 0 else -1), smooth(abs(math.cos(th)) / .9)
        for sg in (1, -1):
            cover = LAPEL_COVER * turn if sg == near else 0.0
            strip(top, bu, lambda t, sg=sg, cv=cover: tuple(sorted((sg * g(t) * (1 - cv), sg * (g(t) + lerp(.08, .3, smooth(t * 2.5)) * (1 - t) + .01)))), LP, m=4, name='lapel%+d' % (sg * near))
        strip(bu - .01, cut, lambda t: (-.012, .012), mix(SH, shade_col, .3), m=2)    # the jacket's closed front
        BC = mix(SH, shade_col, .45)
        for uu in (bu + .02, bu + .2):                  # two buttons
            (p0, v0) = front(uu, 0.0)
            if v0 > 0:
                cr.set_source_rgba(*BC)
                cr.arc(p0[0] + .045 * k, p0[1], .028 * k, 0, 2 * math.pi)
                cr.fill()
    elif o in OPEN_FRONT:
        # the tee down the opening: an open shirt falls open wider at the chest, a jacket's zip runs straight
        g = (lambda t: lerp(.5, .3, smooth(t * 2.2))) if o == 'open-shirt' else (lambda t: .3)
        # the tee under it is tucked in: it ends at the waist and the trousers show below it, down the opening to the
        # jacket's lower hem (owner, 13 Dec: "the jacket and the t-shirt limits should not be the same")
        wst = cut - hem_drop(st)
        strip(top, wst, lambda t: (-g(t), g(t)), under_col(pal), name='shirt')
        if cut > wst + 1e-6:
            gw = (lambda t: g(1.0)) if o == 'open-shirt' else g
            strip(wst, cut + .04, lambda t: (-gw(t), gw(t)), hexc(pal['trousers']))   # past the hem: no seam line
            if st['skin_set'].get('belt'):
                strip(wst - .03, wst + .04, lambda t: (-gw(t), gw(t)), hexc(pal['belt']), m=3)
        # the two front edges: a shirt's button band a step darker, a jacket's zip tape a step lighter
        edge = mix(SH, shade_col, .18) if o == 'open-shirt' else mix(SH, (1, 1, 1, 1), .3)
        for sg in (1, -1):
            strip(top + .04, cut, lambda t, sg=sg: tuple(sorted((sg * g(t), sg * (g(t) + .07)))), edge, m=3, name='edge')
        if o == 'open-shirt':   # the collar folds out over the chest in two points
            Cc = mix(SH, shade_col, .22)
            for sg in (1, -1):
                strip(top, top + .22, lambda t, sg=sg: tuple(sorted((sg * g(0), sg * (g(0) + .45 * (1 - t) + .02)))), Cc)
        else:                   # a jacket's collar stands round the neck, ribbed
            pass                # no dark collar band: along the shoulders it read as a shadow cast by the hair (owner, 13 Dec)
    if st.get('sash'):
        draw_sash(cr, rig, st, round_strip, surf, top, cut, row=row)
    cr.restore()
    if st.get('sash'):
        draw_sash(cr, rig, st, round_strip, surf, top, cut, 'finish', row=row)
        def shoulder(c):     # inside the torso's outline: it covers the arm's root, never stands above the shoulder
            c.save()
            smooth_poly(c, outline)
            c.clip()
            draw_sash(c, rig, st, round_strip, surf, top, cut, 'shoulder', row=row)
            c.restore()
        rig.sash_shoulder = shoulder
    if o == 'hoodie':
        # the hood's roll round the back of the neck, past the torso's outline: a thick collar that rises behind
        # the neck, its top edge dipping in the middle where the hood folds, its ends running down into the chest
        W0, D0, F0 = row(top)
        hw = B['wNeck'] * 1.5, B['wNeck'] * 1.05
        half = math.sqrt((hw[0] * math.sin(th)) ** 2 + (hw[1] * math.cos(th)) ** 2) * k
        q = rig.proj(trunk_pt(rig, (F0 - D0 * .35, 0, lerp(shY, rig.hipC[2], top))))
        x0, y0, hh = q[0], q[1] + .03 * k, .13 * k
        cr.set_source_rgba(*mix(SH, shade_col, .1))
        cr.move_to(x0 - half, y0 + hh * .5)
        cr.curve_to(x0 - half * 1.05, y0 - hh * .6, x0 - half * .55, y0 - hh * 1.05, x0 - half * .2, y0 - hh * .85)
        cr.curve_to(x0 - half * .05, y0 - hh * .75, x0 + half * .05, y0 - hh * .75, x0 + half * .2, y0 - hh * .85)
        cr.curve_to(x0 + half * .55, y0 - hh * 1.05, x0 + half * 1.05, y0 - hh * .6, x0 + half, y0 + hh * .5)
        cr.curve_to(x0 + half * .6, y0 + hh * .2, x0 - half * .6, y0 + hh * .2, x0 - half, y0 + hh * .5)
        cr.close_path()
        cr.fill()
        # two drawstrings from the neck, on the chest when it faces us
        if math.sin(th) > .25:
            cr.set_source_rgba(*mix(SH, (1, 1, 1, 1), .6))
            cr.set_line_width(.028 * k)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            for sg in (1, -1):
                (p0, v0), (p1, v1) = front(top + .05, sg * .2), front(top + .34, sg * .17)
                if v0 > 0 and v1 > 0:
                    cr.move_to(*p0[:2])
                    cr.line_to(*p1[:2])
                    cr.stroke()


def draw_sash(cr, rig, st, strip, surf, top, cut, part='band', row=None):
    """A sash of office (SASH): from the top of one shoulder across the chest to the other hip, in stripes, its back
    half seen from behind, ending at the hip in a rosette with two short tails and a gold fringe. part='band' paints
    the band on the torso's surface, inside its outline, under the arms; part='shoulder' paints its top again over
    the arm on that side (a sash lies on the shoulder, so a raised arm never covers it, owner's review, 9 Dec: "The
    ribbon is going below his shoulder pivot ... We need to pass in front of the arm"); part='finish' paints the
    rosette, tails and fringe outside the outline (the sash is not the clothes: it hangs past the body, "the ribbon
    needs to trespass a little bit his body shape").
    """
    o = dict(SASH)
    if isinstance(st.get('sash'), dict):
        o.update(st['sash'])
    k = rig.k
    cols = [hexc(c) if isinstance(c, str) else c for c in o['colors']]
    gold = hexc(o['gold']) if isinstance(o['gold'], str) else o['gold']
    sg = -1 if o['side'] == 'L' else 1                   # the shoulder it hangs from (phi < 0 is the body's left)
    hw = o['width'] / 2                                  # half the band's breadth, in head units
    end = max(st['waist'] + .14, 1.0)                    # the hip joint's height (a suit's jacket does not move it)
    # it lies close to the neck, on the slope from the collar to the shoulder, and runs straight across the chest
    # to the far hip's edge: started out on the shoulder it bent round it (owner's review, 9 Dec: "the ribbon makes
    # a terrible curve on the shoulder ... a little bit larger ... closer to the neck")
    a0, a1 = sg * 1.0, -sg * 1.42
    # it starts where the band's inner edge clears the neck, on the slope from the collar to the shoulder: from the
    # collar row itself it lay over the neck (owner's review, 9 Dec: "they are all invading the neck")
    clear = rig.st['build']['wNeck'] * .62 + hw
    u = top
    while u < top + .4 and row(u)[0] * math.sin(1.0) < clear:
        u += .01
    top = u
    n = len(cols)
    span = lambda t: hw / max(row(lerp(top, end, t))[0], .05)    # half breadth as an angle round the body there
    w = hw / .6
    if part in ('band', 'shoulder'):
        t1 = 1.0 if part == 'band' else .35
        faces = (0.0, math.pi) if part == 'band' else (0.0,)
        for face in faces:                               # the front, and the back down from the shoulder
            b0 = a0 if face == 0 else sg * (math.pi - 1.3)
            b1 = a1 if face == 0 else -sg * (math.pi - 1.42)
            if face:                                     # round the back the long way, through the spine
                b1 = b1 - 2 * math.pi if sg < 0 else b1 + 2 * math.pi
            for i, c in enumerate(cols):
                lo, hi = -1 + 2 * i / n, -1 + 2 * (i + 1) / n
                strip(top, lerp(top, end, t1),
                      lambda t, lo=lo, hi=hi, b0=b0, b1=b1: tuple(sorted((lerp(b0, b1, t * t1) + lo * span(t * t1),
                                                                           lerp(b0, b1, t * t1) + hi * span(t * t1)))),
                      c, n=max(6, int(30 * t1)), m=4)
        if part == 'band' and o.get('crest'):
            # the town's arms on the chest, where the band crosses it: a gold-rimmed shield in the middle stripe
            tc = .55
            (p, v) = surf(lerp(top, end, tc), lerp(a0, a1, tc))
            if v > .2:
                x0, y0, R = p[0], p[1], hw * .95 * k
                ang = math.atan2(*[q - p0 for q, p0 in zip(surf(lerp(top, end, tc + .05), lerp(a0, a1, tc + .05))[0][1::-1], (y0, x0))])
                cr.save()
                cr.translate(x0, y0)
                for col_, sc in ((gold, 1.0), (cols[len(cols) // 2 - (len(cols) % 2 == 0)], .74), (gold, .3)):
                    cr.set_source_rgba(*col_)
                    cr.move_to(-R * .8 * sc, -R * .85 * sc)
                    cr.line_to(R * .8 * sc, -R * .85 * sc)
                    cr.line_to(R * .8 * sc, R * .1 * sc)
                    cr.curve_to(R * .8 * sc, R * .6 * sc, R * .3 * sc, R * .85 * sc, 0, R * 1.05 * sc)
                    cr.curve_to(-R * .3 * sc, R * .85 * sc, -R * .8 * sc, R * .6 * sc, -R * .8 * sc, R * .1 * sc)
                    cr.close_path()
                    cr.fill()
                cr.restore()
        return
    # the finish at the hip, past the outline: two tails hanging from the knot, a gold fringe, the rosette on top
    (p, v) = surf(end - .03, a1)
    if v <= 0:
        return
    x0, y0 = p[0], p[1]
    r = hw * 1.3 * k
    out = 1 if (surf(end - .03, a1 + .3 * (-sg))[0][0] > x0) else -1
    for dx, ln in ((-.35, 2.1), (.45, 1.7)):             # the tails: striped, cut in a V, leaning out a little
        tx, tw = x0 + (dx + .35 * out) * r, r * .62
        for i, c in enumerate(cols):
            xa, xb = tx - tw / 2 + tw * i / n, tx - tw / 2 + tw * (i + 1) / n
            cut_ = r * .28 * (1 - abs((i + .5) / n - .5) * 2)
            cr.set_source_rgba(*c)
            cr.move_to(xa, y0)
            cr.line_to(xb, y0)
            cr.line_to(xb + out * r * .08, y0 + r * ln - cut_)
            cr.line_to(xa + out * r * .08, y0 + r * ln - cut_)
            cr.close_path()
            cr.fill()
    cr.set_source_rgba(*mix(gold, (0, 0, 0, 1), .15))
    cr.set_line_width(.022 * k)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for j in range(7):                                   # the fringe: short gold threads under the rosette
        xx = x0 + (j - 3) * r * .2
        cr.move_to(xx, y0 + r * .5)
        cr.line_to(xx, y0 + r * 1.35)
        cr.stroke()
    cr.set_source_rgba(*gold)                            # the rosette: a ruffled gold ring, the stripes, a boss
    cr.move_to(x0 + r, y0)
    for j in range(1, 73):
        t = 2 * math.pi * j / 72
        rr = r * (1 + .09 * math.cos(t * 12))
        cr.line_to(x0 + rr * math.cos(t), y0 + rr * math.sin(t))
    cr.close_path()
    cr.fill()
    for i, c in enumerate(cols):
        cr.set_source_rgba(*c)
        cr.arc(x0, y0, r * (.78 - .44 * i / max(n, 1)), 0, 2 * math.pi)
        cr.fill()
    cr.set_source_rgba(*gold)
    cr.arc(x0, y0, r * .26, 0, 2 * math.pi)
    cr.fill()


def cap_drop(ra, d=None):
    """how far down the bone the shoulder's round cap is centred: a hanging arm's cap tops out level with the shirt's
    shoulder line, never above it (owner's review, 9 Dec: "the shoulder rounded part is passing the shoulder")"""
    hang = max(ra * .85, ra + SHOULDER_Y)
    if d is None:
        return hang
    # a raised arm keeps the cap's centre near the joint: centred up the bone, the ball stood beside the head like a
    # shoulder pad (owner's review, 9 Dec: "they look weird in some body shapes" with the arms up)
    return lerp(hang, ra * .25, raised(d))


def raised(d):
    """0 while the bone hangs or reaches out level, 1 once it points up"""
    cosa = d[2] / (v_len(d) or 1e-9)
    return smooth((math.degrees(math.acos(clamp(cosa, -1, 1))) - 80) / 60)


def shoulder_fill(cr, rig, o, pal, prof, shY):
    """The web that joins each arm to the torso, in the torso's layer: the outline round the shoulder line's end, a
    point on the torso's side an arm's width under it, the round cap and a circle across the arm a little down the
    bone. It fills the armpit of a raised arm and runs the shoulder line straight onto the cap, so the arm never
    looks pinned on and the cap never stands above the line (owner's review, 9 Dec: "the shoulders look detached
    from the torso, specially on armpits when arms are raised" and "the top also needs a filler shape")."""
    B, J, k = rig.st['build'], rig.J, rig.k
    su, sw, _, sf = prof[2]                          # the shoulder line's row (collar, trapezius, shoulder line)
    hipZ = rig.hipC[2]
    col = hexc(pal['skin' if o == 'tank' else 'shirt'])
    for side, nm in ((1, 'R'), (-1, 'L')):
        S3, E3 = J['sh' + nm], J['elbow' + nm]
        d = v_add(E3, v_scale(S3, -1))
        n = v_len(d) or 1e-9
        ra = B['wUpper'] * .5 * BULK.get(o, 1.0)
        line = trunk_pt(rig, (sf, side * sw, lerp(shY, hipZ, su)))
        pit = trunk_pt(rig, (sf, side * sw * .92, shY + B['wUpper'] * .6))
        pit2 = trunk_pt(rig, (sf, side * sw * .8, shY + B['wUpper'] * 1.0))
        ball = rig.proj(v_add(S3, v_scale(d, cap_drop(ra, d) / n)))
        pts = [rig.proj(line)[:2], rig.proj(pit)[:2], rig.proj(pit2)[:2]]
        # the torso's own side down to an arm's width under the shoulder, and the trapezius above it: a broad chest
        # (the strong build) stood out past the joint in corners, with gaps between them and a raised arm
        for (u, W, D, F) in prof[1:]:
            if (u - su) * B['torso'] <= B['wUpper'] * 1.2:
                pts.append(rig.proj(trunk_pt(rig, (F, side * W * .97, lerp(shY, hipZ, u))))[:2])
        pts += [(ball[0] + ra * .97 * k * math.cos(t), ball[1] + ra * .97 * k * math.sin(t))
                for t in (2 * math.pi * i / 48 for i in range(48))]
        pts += ring(rig, v_add(S3, v_scale(d, min(.3 * n, ra * 2.2) / n)), d, ra * .95, 32)
        if o == 'tank':                              # a bare arm: only the armpit, the strap keeps its own edge
            pts = pts[1:]
        pts = hull(pts)
        if len(pts) < 3:
            continue
        cr.set_source_rgba(*col)
        cr.move_to(*pts[0])
        for q in pts[1:]:
            cr.line_to(*q)
        cr.close_path()
        cr.fill()


def facing(rig, a, b):
    """how much the bone from a to b points at the camera: 1 straight at it, 0 across, -1 away"""
    d = v_add(b, v_scale(a, -1))
    th = rad(rig.p['yaw'])
    return sum(x * y for x, y in zip(d, (math.sin(th), math.cos(th), 0.0))) / (v_len(d) or 1e-9)


def ring(rig, c, d, r, n=64):
    """a circle of radius r (head units) round the 3D point c, across the direction d, on the screen"""
    ln = v_len(d) or 1e-9
    d = v_scale(d, 1 / ln)
    ref = (0.0, 0.0, 1.0) if abs(d[2]) < .9 else (1.0, 0.0, 0.0)
    u = cross(d, ref)
    u = v_scale(u, 1 / (v_len(u) or 1e-9))
    v = cross(d, u)
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        q = tuple(c[j] + r * (math.cos(t) * u[j] + math.sin(t) * v[j]) for j in range(3))
        out.append(rig.proj(q)[:2])
    return out


def tube(cr, rig, a, b, ra, rb, col, cap=False):
    """A sleeve: a cloth tube between the 3D points a and b, radius ra at a and rb at b (head units), drawn as the
    outline round the two circles across the bone. Its ends are cut flat across the arm at every angle: from the
    side a straight hem, seen end-on a plain disc the arm comes out of (a dark opening read as a ring); never a
    ball on the joint nor a pointed corner (owner's review, 9 Dec: "a circle in or out and a pointy sleeve end"). col: a colour, or (colour at a, colour at b).
    cap=True rounds the start over the shoulder: the outline takes in a ball of radius ra at a, so the top of the
    shoulder is round and the sleeve runs on from it in one shape (no ball standing out at the joint)."""
    d = v_add(b, v_scale(a, -1))
    # with a cap the ball alone makes the start: the circle across the joint made the outer shoulder a square corner
    # (owner's review, 9 Dec: "the shoulders should still be round. The square part should be the end of the sleeve")
    pts = ([] if cap else ring(rig, a, d, ra)) + ring(rig, b, d, rb)
    if cap:
        # the ball sits down the bone, so it rounds the outer corner but reaches only a little above the joint: a
        # ball on the joint itself stood up over the shoulder line like a puffed sleeve
        pa = rig.proj(v_add(a, v_scale(d, cap_drop(ra, d) / (v_len(d) or 1e-9))))
        # only the ball's half toward the shoulder: its lower half reached past a short sleeve's hem and rounded it
        # off like a balloon (owner's review, 9 Dec: "why his sleeves are still rounded?")
        pb_ = rig.proj(b)
        dx, dy = pb_[0] - pa[0], pb_[1] - pa[1]
        pts += [(pa[0] + ra * rig.k * math.cos(t), pa[1] + ra * rig.k * math.sin(t))
                for t in (2 * math.pi * i / 64 for i in range(64))
                if math.cos(t) * dx + math.sin(t) * dy <= 0]
    pts = hull(pts)
    if len(pts) < 3:
        return
    if isinstance(col[0], tuple):
        pa, pb = rig.proj(a), rig.proj(b)
        if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) > 1:
            g = cairo.LinearGradient(pa[0], pa[1], pb[0], pb[1])
            g.add_color_stop_rgba(0, *col[0])
            g.add_color_stop_rgba(1, *col[1])
            cr.set_source(g)
        else:
            cr.set_source_rgba(*col[1])
    else:
        cr.set_source_rgba(*col)
    cr.move_to(*pts[0])
    for q in pts[1:]:
        cr.line_to(*q)
    cr.close_path()
    cr.fill()


def hull(pts):
    """the convex hull of 2D points"""
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts

    def half(seq):
        h = []
        for q in seq:
            while len(h) >= 2 and (h[-1][0] - h[-2][0]) * (q[1] - h[-2][1]) - (h[-1][1] - h[-2][1]) * (q[0] - h[-2][0]) <= 0:
                h.pop()
            h.append(q)
        return h
    lo, up = half(pts), half(reversed(pts))
    return lo[:-1] + up[:-1]


def shoe_draw(cr, rig, nm, upper, sole):
    """A sneaker: the whole block in the sole colour, then the upper over all but a band at the bottom."""
    cr.set_source_rgba(*sole)
    shoe_shape(cr, rig, nm)
    cr.set_source_rgba(*upper)
    shoe_shape(cr, rig, nm, lo=.3)


def shoe_shape(cr, rig, nm, lo=0.0):
    """The shoe is a rounded 3D block (heel to toe, its width, its height) projected with the body's yaw,
    so it reads as a long shoe in profile and as a wide toe cap from the front."""
    B, J = rig.st['build'], rig.J
    pitch = rad(J['pitch' + nm])
    fwd = (math.cos(pitch), 0.0, -math.sin(pitch))
    up = (-math.sin(pitch), 0.0, -math.cos(pitch))
    across = (0.0, 1.0, 0.0)
    if nm in getattr(rig, 'ffrm', {}):          # round 3: a twisted leg turns the foot with it
        fwd, up, across = rig.ffrm[nm]
    heel = J['heel' + nm]
    side = 1 if nm == 'R' else -1
    Lf, Wd, Ht = B['foot'], B['shoeW'], B['shoeH']
    pts = []
    for i in range(9):                       # a rounded sole outline: narrow heel, wide ball, round toe
        u = i / 8
        w = Wd / 2 * (.72 + .28 * math.sin(math.pi * min(1, u * 1.25)))
        for sg in (-1, 1):
            for h in (Ht * lo * (1 - .45 * u), Ht * (1 - .45 * u)):
                q = v_add(v_add(heel, v_scale(fwd, u * Lf)), v_add(v_scale(across, sg * w + side * 0.0), v_scale(up, h)))
                pts.append(rig.proj(q)[:2])
    hp = hull([(round(x, 2), round(y, 2)) for x, y in pts])
    smooth_poly(cr, hp)
    cr.fill()


def draw_hand(cr, wr, hd, size, col, side, th, S):
    """A mitten: palm along the forearm, a thumb on the front edge. No fingers (they read as noise at phone size)."""
    a = math.atan2(hd[1] - wr[1], hd[0] - wr[0])
    cr.save()
    cr.translate(hd[0], hd[1])
    cr.rotate(a)
    cr.set_source_rgba(*col)
    cr.save()
    cr.scale(size * .5, size * .34 * S.get('handW', 1))
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.fill()
    # thumb toward the front of the body (screen side depends on the facing)
    fs = 1 if math.cos(th) >= 0 else -1
    cr.save()
    cr.translate(-size * .12, -fs * size * .26)
    cr.rotate(-fs * .6)
    cr.scale(size * .2, size * .1)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.fill()
    cr.restore()


# hand shapes: how far the four fingers and the index reach (0 curled, 1 straight), the thumb (0 tucked over the
# fingers, 1 out at an angle, 2 straight out from the hand, -1 hidden behind what is held), flat (seen edge-on)
HAND_SHAPES = {
    'open':  dict(ext=1.0, idx=1.0, thumb=1.0, flat=0.0, spread=1.0),
    'fist':  dict(ext=0.0, idx=0.0, thumb=0.0, flat=0.0, spread=0.0),
    'point': dict(ext=0.0, idx=1.0, thumb=0.0, flat=0.0, spread=0.0),
    'thumb': dict(ext=0.0, idx=0.0, thumb=2.0, flat=0.0, spread=0.0),
    'grip':  dict(ext=.34, idx=.34, thumb=-1.0, flat=0.0, spread=0.0),
    'flat':  dict(ext=1.0, idx=1.0, thumb=.6, flat=1.0, spread=0.0),
    # round a mug's handle: every finger curled through the loop (drawn with the mug), only the closed hand here
    'handle': dict(ext=0.0, idx=0.0, thumb=-1.0, flat=0.0, spread=0.0),
    # on the keys: the fingers curled down onto them, so a hand seen from behind and above lies on the keyboard
    # instead of standing up past it like a raised palm (owner, 11 Dec)
    'type':  dict(ext=.45, idx=.5, thumb=.35, flat=0.0, spread=0.0),
    # a hand holding a thing: figure draws nothing, motionkit.hands draws it as one 3D hand with the thing
    'held': dict(ext=.2, idx=.2, thumb=-1.0, flat=0.0, spread=0.0),
    # the mitten's own outline as a shape: what a hand eases from and to when the other end is the default mitten
    'mitten': dict(ext=.7, idx=.7, thumb=1.0, flat=0.0, spread=0.0),
}
_FINGERS = (.40, .46, .42, .33)      # index to little finger, in hand lengths past the knuckles


def hand_shape(v):
    """the numbers of a hand shape: a name from HAND_SHAPES, a dict of them, or (from, to, u) for a hand on its way
    from one shape to another (u = 0..1, eased by the caller); None is the default mitten"""
    if v is None:
        return None
    if isinstance(v, str):
        return HAND_SHAPES[v]
    if isinstance(v, dict):
        return v
    a, b, u = v
    a, b = hand_shape(a or 'mitten'), hand_shape(b or 'mitten')
    return {kk: lerp(a[kk], b[kk], u) for kk in a}


def _capsule(cr, x0, y0, x1, y1, w):
    """a round-ended bar from one point to another, as a path"""
    a = math.atan2(y1 - y0, x1 - x0)
    cr.new_sub_path()
    cr.arc(x1, y1, w / 2, a - math.pi / 2, a + math.pi / 2)
    cr.arc(x0, y0, w / 2, a + math.pi / 2, a + 3 * math.pi / 2)
    cr.close_path()


def draw_hand_shape(cr, wr, hd, size, col, shape, lat=1.0, S=None, part=None):
    """A hand with grouped fingers and a thumb in one colour, in the shape given (see HAND_SHAPES). lat = -1..1 is
    the side of the hand the thumb is on as the camera sees it and how much of the palm's width shows (0: edge-on).
    part='fingers' draws the fingers alone: over a bar or a handle the hand grips, so the thumb stays behind it."""
    F = hand_shape(shape)
    a = math.atan2(hd[1] - wr[1], hd[0] - wr[0])
    sg = 1 if lat >= 0 else -1
    see = lerp(.62, 1.0, abs(lat)) * lerp(1.0, .55, clamp(F.get('flat', 0)))
    hw = .37 * (S or {}).get('handW', 1) * see                       # the palm's half width as seen
    cr.save()
    cr.translate(hd[0], hd[1])
    cr.rotate(a)
    cr.scale(size, size)
    cr.set_source_rgba(*col)
    ext, idx, th = F['ext'], max(F['ext'], F['idx']), F['thumb']
    if part != 'fingers':
        # the palm: a rounded block from the wrist to the knuckles
        r = min(hw, .2)
        x0, x1 = -.52, .16
        cr.new_sub_path()
        cr.arc(x1 - r, -hw + r, r, -math.pi / 2, 0); cr.arc(x1 - r, hw - r, r, 0, math.pi / 2)
        cr.arc(x0 + r, hw - r, r, math.pi / 2, math.pi); cr.arc(x0 + r, -hw + r, r, math.pi, 3 * math.pi / 2)
        cr.close_path()
        cr.fill()
        if th >= 0:
            # the thumb leaves the palm's edge near the wrist; its sideways reach shrinks as the hand turns edge-on
            t1 = clamp(th)
            t2 = clamp(th - 1)
            ang = rad(lerp(lerp(6, 38, t1), 90, t2))
            ln = lerp(lerp(.2, .36, t1), .46, t2)
            bx, by = lerp(lerp(.0, -.2, t1), -.16, t2), hw * lerp(.9, .7, t1)
            _capsule(cr, bx, sg * by * abs(lat), bx + ln * math.cos(ang), sg * (by + ln * math.sin(ang)) * abs(lat), .24)
            cr.fill()
    # four fingers side by side, the index on the thumb's side; curled, they are a row of knuckles
    fw = 2 * hw / 4
    for i, ln in enumerate(_FINGERS):
        e = idx if i == 0 else ext
        y = sg * (hw - fw * (i + .5))
        tip = .2 + ln * e
        _capsule(cr, .04, y, max(tip - fw * .5, .06), y * (1 + .16 * F.get('spread', 0) * e), max(fw * 1.08, .12 * see))
        cr.fill()
    cr.restore()


def draw_skeleton(cr, rig):
    """the bones and joints as lines and dots, for debugging a pose"""
    cr.set_line_width(3)
    for nm, colr in (('R', hexc('FF8A00')), ('L', hexc('22B8E6'))):
        cr.set_source_rgba(*colr)
        for a, b in (('hip', 'knee'), ('knee', 'ankle'), ('heel', 'toe'), ('sh', 'elbow'), ('elbow', 'wrist')):
            p, q = rig.screen(a + nm), rig.screen(b + nm)
            cr.move_to(*p)
            cr.line_to(*q)
            cr.stroke()
        for j in ('hip', 'knee', 'ankle', 'sh', 'elbow', 'wrist'):
            p = rig.screen(j + nm)
            cr.arc(p[0], p[1], 5, 0, 2 * math.pi)
            cr.fill()
    cr.set_source_rgba(1, 1, 1, 1)
    for a, b in (('neckB', 'neckT'),):
        p, q = rig.screen(a), rig.screen(b)
        cr.move_to(*p)
        cr.line_to(*q)
        cr.stroke()


# ---------------------------------------------------------------- the face kit
# An expression is a vector of numbers, so changing it is an ease, never a swap (nothing pops in one frame).
#   eye: 1 open, 0 closed line, -1 happy arc · lid: upper-lid droop 0..1 · pupil: size · lookX/lookY: gaze
#   brow: raise -1..1 · browTilt: + angry (inner ends down), - worried (inner ends up)
#   smile: -1 frown .. 1 smile · open: 0 shut .. 1 wide · width · teeth: 0..1 · blush 0..1
def _face(**kw):
    """an expression: every value of the face kit, the ones not given at rest. eye 1 open, -1 a happy arc; lid
    0..1 the upper lid down; squint 0..1 the lower lid up (a real smile pushes it); pupil size; lookX, lookY where
    the eyes look; brow -1 low .. 1 high; browTilt + angry (inner ends down), - worried (inner ends up); browSkew +
    raises one brow and lowers the other; wink 0..1 closes one eye; smile -1 frown .. 1 smile; open 0..1 the mouth;
    width of the mouth; mouthSkew + lifts one corner (a smirk); wavy 0..1 a wobbly nervous line; teeth 0..1;
    blush 0..1; sweat 0..1 a drop at the temple; tears 0..1; round, bite, tongueUp 0..1 are speech (see VISEMES)"""
    d = dict(eye=1, lid=.1, squint=0, pupil=1, lookX=0, lookY=0, brow=0, browTilt=0, browSkew=0, wink=0, smile=.1,
             open=0, width=1, mouthSkew=0, wavy=0, teeth=0, blush=0, sweat=0, tears=0, round=0, bite=0, tongueUp=0)
    d.update(kw)
    return d


EXPR = {
    'neutral':   _face(),
    'deadpan':   _face(lid=.55, pupil=.9, brow=-.25, smile=0, width=.8),
    'happy':     _face(lid=0, squint=.25, pupil=1.05, brow=.3, browTilt=-.1, smile=1, open=.25, width=1.15, teeth=.6, blush=.6),
    'laugh':     _face(eye=-1, lid=0, brow=.45, browTilt=-.2, smile=1, open=.8, width=1.2, teeth=.6, blush=.8),
    'excited':   _face(lid=0, pupil=1.15, brow=.8, browTilt=-.15, smile=1, open=.7, width=1.25, teeth=.7, blush=.7),
    'proud':     _face(eye=-1, lid=0, brow=.2, smile=.8, open=0, width=1.1, blush=.4, lookY=-.3),
    'smug':      _face(lid=.5, lookX=.35, brow=.15, browTilt=.35, browSkew=.5, smile=.75, width=.9, mouthSkew=.6, blush=.2),
    'wink':      _face(lid=0, wink=1, brow=.25, browSkew=-.4, smile=.9, open=.15, width=1.05, mouthSkew=.4, teeth=.4, blush=.4),
    'surprised': _face(lid=0, pupil=.75, brow=1, browTilt=-.05, smile=0, open=.72, width=.72, round=.9),
    'shocked':   _face(lid=0, pupil=.55, brow=1, browTilt=-.45, smile=-.3, open=1, width=.7, sweat=.8),
    'scared':    _face(lid=0, pupil=.6, lookX=.4, brow=.7, browTilt=-1, smile=-.6, open=.45, width=.9, teeth=.8, sweat=1),
    'worried':   _face(lid=.15, lookX=.3, brow=.35, browTilt=-1, smile=-.55, open=.15, width=.8, wavy=.6),
    'nervous':   _face(lid=.1, pupil=.85, lookX=-.4, brow=.4, browTilt=-.7, smile=.2, width=1.1, wavy=1, sweat=1),
    'thinking':  _face(lid=.25, lookX=.6, lookY=-.8, brow=.2, browSkew=.9, smile=-.1, width=.55, mouthSkew=-.6),
    'skeptical': _face(lid=.45, lookX=-.3, brow=0, browSkew=1, browTilt=.2, smile=-.2, width=.75, mouthSkew=-.7),
    'confused':  _face(lid=.05, lookY=-.3, brow=.3, browSkew=-1, browTilt=-.3, smile=-.15, width=.7, wavy=.7, mouthSkew=.3),
    'angry':     _face(lid=.35, squint=.3, pupil=.9, brow=-.5, browTilt=1, smile=-.7, open=.3, width=1, teeth=.9, blush=.3),
    'furious':   _face(lid=.3, squint=.45, pupil=.7, brow=-.8, browTilt=1.3, smile=-.9, open=.55, width=1.25, teeth=1, blush=.9),
    'disgusted': _face(lid=.4, squint=.6, lookX=-.4, brow=-.4, browTilt=.6, browSkew=.5, smile=-.7, width=.85, mouthSkew=-.8),
    'sad':       _face(lid=.35, pupil=1.05, lookY=.3, brow=.1, browTilt=-.8, smile=-.9, width=.8),
    'crying':    _face(lid=.3, pupil=1.1, lookY=.25, brow=.3, browTilt=-1, smile=-1, open=.6, width=1, teeth=.3, tears=1, blush=.5),
    'sleepy':    _face(lid=.8, pupil=.9, lookY=.2, brow=-.1, smile=0, open=.1, width=.4),
    'love':      _face(lid=0, pupil=1.25, brow=.45, browTilt=-.4, smile=.8, open=.1, width=.9, blush=1),
    'enjoy':     _face(eye=0, lid=0, brow=.3, browTilt=-.15, smile=.6, open=0, width=.85, blush=.35),   # eyes shut, into the song
}


# the mouth shapes of speech (visemes), the usual nine of hand-drawn lip sync. Each sets only the mouth; talk()
# lays one over any expression, so a scared face can still say "no".
VISEMES = {
    'rest': dict(open=0, width=1.0, round=0, bite=0, tongueUp=0, teeth=0),
    'MBP':  dict(open=0, width=.82, round=0, bite=0, tongueUp=0, teeth=0),       # m, b, p: lips pressed shut
    'EE':   dict(open=.24, width=1.22, round=0, bite=0, tongueUp=0, teeth=1),     # ee, s, t, k, d, n, ch: teeth
    'EH':   dict(open=.5, width=1.08, round=0, bite=0, tongueUp=0, teeth=.55),    # e, eh, a in "cat"
    'AA':   dict(open=.92, width=1.0, round=0, bite=0, tongueUp=0, teeth=.35),    # a, ah: wide open
    'OH':   dict(open=.66, width=.74, round=.85, bite=0, tongueUp=0, teeth=0),    # o, aw: a round O
    'OO':   dict(open=.48, width=.7, round=1, bite=0, tongueUp=0, teeth=0),       # oo, u, w: small and pushed out
    'FV':   dict(open=.24, width=.92, round=0, bite=1, tongueUp=0, teeth=0),      # f, v: top teeth on the lip
    'L':    dict(open=.52, width=.96, round=0, bite=0, tongueUp=1, teeth=.5),     # l, th: the tongue up
}
_MOUTH = ('open', 'width', 'round', 'bite', 'tongueUp', 'teeth')


def talk(face, mouth, k=1.0):
    """an expression saying a sound: the eyes and brows stay the expression's, the mouth takes the viseme
    (a name from VISEMES, or a dict from speech.mouth_at or lips.Lips(...).at). The expression's smile or frown stays at half, so a
    happy line still smiles. k 0..1 how much of the viseme (0 = the expression's own mouth)."""
    face = EXPR[face] if isinstance(face, str) else face
    m = VISEMES[mouth] if isinstance(mouth, str) else mouth
    k = k * m.get('k', 1.0)
    if k <= 0:
        return face
    out = dict(face)
    for kk in _MOUTH:
        out[kk] = lerp(face.get(kk, 0), m[kk] if kk in m else m.get('tongue', 0), k)       # lips.py's name for tongueUp
    out['smile'] = face['smile'] * (1 - .5 * k)
    out['wavy'] = face.get('wavy', 0) * (1 - k)
    out['mouthSkew'] = face.get('mouthSkew', 0) * (1 - .5 * k)
    return out


def expr_at(keys, t, ease=0.35):
    """keys: [(time, name)]. Each change eases over `ease` seconds (>= 0.3 s)."""
    ease = max(0.3, ease)
    cur = dict(EXPR[keys[0][1]])
    for (t0, nm) in keys[1:]:
        if t <= t0:
            break
        u = smooth((t - t0) / ease)
        tgt = EXPR[nm]
        cur = {kk: lerp(cur[kk], tgt[kk], u) for kk in cur}
    return cur


NATURAL = ('afro', 'locs', 'buzz', 'ponytail')   # hair with no fringe and (but the ponytail) no parting line
HANGING = ('bob', 'long', 'mullet', 'locs', 'ponytail')

# hair colours a cast picks from (natural first, then dyed); a film passes palette=dict(hair=figure.HAIR['ginger'])
HAIR = dict(black='#14141F', espresso='#2A1A17', brown='#4E3224', chestnut='#6B3A22', auburn='#8E3B2E',
            ginger='#C2602E', honey='#B98B4E', blonde='#E2BF73', platinum='#EDE2C4', grey='#8A8A93', white='#E6E4EA',
            blue='#3E6FD8', pink='#E07AA8', green='#3FA37E', purple='#7A5AB8')


def has_fringe(F):
    """True when the hair falls over the forehead (bangs). Every style but the slicked and natural ones has one
    unless the face says fringe=False (then the hairline is high and parted: part=0 middle, part=35 side)"""
    return F.get('fringe', F['hair'] not in NATURAL + ('bun', 'bald'))


def _hairline(F, a, back_drop):
    """The hairline at head azimuth a (degrees, 0 = the face's centre), as a fraction of ry (+ down).
    Front: the style's line, with clumps and a swoop away from the parting. Sides: down to the temple and in
    front of the ear. Back: down to the nape."""
    hs = F['hair']
    line = F.get('hairline', .3)
    part = F.get('part', 25)
    aa = abs(a)
    if hs == 'bun':                                   # slicked back: a clean, high line, no clumps
        front = -line
        clump = 0.0
    elif not has_fringe(F):
        # no fringe: the forehead shows. The line is highest at the parting and falls to the temples on each side
        # (a middle part: part=0, like curtains; a side part: part=35, the far side sweeps lower)
        nat = hs in NATURAL
        if nat:
            part = 0
        drape = F.get('drape', .06 if nat else .16)
        # high over the forehead, back to an ordinary line round the sides so the back of the head stays covered
        line = lerp(line, .36, smooth((aa - 40) / 50))
        front = -line + drape * smooth(abs(a - part) / 75) * (1 - smooth((aa - 70) / 30))
        if F.get('parting', hs not in NATURAL):
            front -= .05 * (1 - clamp(abs(a - part) / 7))
        clump = 0.0
    else:
        front = -line + .1 * smooth((part - a) / 70) * F.get('swoop', 1.0) * (1 - smooth((aa - 70) / 30))   # the side away from the part hangs lower
        n = F.get('clumps', 4)
        clump = F.get('clumpD', .07) * abs(math.sin(math.radians(a - part) * n * .5)) * (1 - smooth((aa - 70) / 30))
    if hs == 'bob':                                   # blunt bangs
        clump *= .35
    # temples: the line rises a little at the forehead's corners, then comes down the side of the head to a
    # sideburn in front of the ear, at the same height whatever the front line (a high or receding hairline still
    # has hair over the ears). The drop starts at the temple (about 36 degrees), not just before the ear: the side
    # from 72 to 92 degrees is a few pixels at the outline in a front view, so a drop kept there left the sides
    # above the ears bare, like a shaved undercut, on every short style (owner, 11 Dec: "no hair on the sides at
    # all"; side_hair_report checks it)
    side = F.get('sideburn', .22) - .3
    w = smooth((aa - 36) / 30)
    temple = (front + clump - .1 * smooth((aa - 28) / 16)) * (1 - w) + side * w - front - clump
    temple = -temple
    if hs == 'mullet':      # short at the sides: the line stays above the ear, and drops only well round the back
        temple += .2 * smooth((aa - 65) / 20) * (1 - smooth((aa - 125) / 25))
    # long hair and a bob cover the back of the head down past the jaw: stopping at the nape, they showed a bare
    # skin crescent from behind, like a face with no features (round 5)
    if hs in ('bob', 'long'):
        back_drop += .9
    elif hs in ('mullet', 'locs'):
        back_drop += .6
    back = (.55 + back_drop) * (smooth((aa - 125) / 30) if hs == 'mullet' else smooth((aa - 103) / 27))
    return front + clump - temple + back


def back_hair_turned(rig):
    """How far the back of the head is turned to the camera: 0 while the face or a profile shows, 1 from behind.
    It eases over a stretch of the turn (see back_clip for how hair comes over the head)."""
    th = rad(rig.p['yaw'] + rig.p.get('turn', 0))
    return smooth((-math.sin(th) - .05) / .45)


def back_clip(cr, rig, hc):
    """Clip to the part of the back of the head that a turn has brought round to us, for what lies on it (hanging hair,
    a ponytail, a bun): its front edge starts behind the head in profile, comes round with the turn, and is past the
    face once we see the back. True when something shows, and then the caller restores. Paint order cannot change in the
    middle of a turn without a jump, and fading the layer in left it see-through; an edge that moves does neither."""
    th = rad(rig.p['yaw'] + rig.p.get('turn', 0))
    away = math.degrees(math.asin(clamp(-math.sin(th))))       # 0 in profile, 90 from behind
    if away <= 0:
        return False
    s = 1 if math.cos(th) >= 0 else -1
    B, k = rig.st['build'], rig.k
    rx, ry = B['headRx'] * k, B['headRy'] * k
    x = lerp(-1.6, math.cos(rad(105 - away)), smooth(away / 25)) + .7 * smooth((away - 35) / 40)
    cr.save()
    cr.new_path()
    cr.move_to(hc[0] - s * rx * 6, hc[1] - ry * 4)
    cr.line_to(hc[0] + s * rx * (x + .3), hc[1] - ry * 4)
    cr.line_to(hc[0] + s * rx * (x + .3), hc[1] - ry * 1.2)
    cr.curve_to(hc[0] + s * rx * (x + .22), hc[1] - ry * .3, hc[0] + s * rx * (x - .02), hc[1] + ry * .3,
                hc[0] + s * rx * (x - .06), hc[1] + ry * 1.2)
    cr.line_to(hc[0] + s * rx * (x - .06), hc[1] + ry * 6)
    cr.line_to(hc[0] - s * rx * 6, hc[1] + ry * 6)
    cr.close_path()
    cr.clip()
    return True


def hair_mark(hair, shade_col):
    """the colour of a line drawn on hair (a curl, a strand, a wrap): a shade darker on light hair, a little lighter
    on dark hair, where a darker line vanished"""
    return mix(hair, (1, 1, 1, 1), .13) if luma(hair) < .15 else mix(hair, shade_col, .28)


def _lock_path(cr, centre, widths, tips=1, spread=.5):
    """a tapered lock of hair along a centre line: smooth sides that narrow to a point, or to `tips` points side by
    side (a ponytail's end splits into strands). widths are full widths at each centre point."""
    n = len(centre)
    left, right = [], []
    for i in range(n):
        a, b = centre[max(0, i - 1)], centre[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1
        nx, ny = -dy / ln, dx / ln
        w = widths[i] / 2
        left.append((centre[i][0] + nx * w, centre[i][1] + ny * w))
        right.append((centre[i][0] - nx * w, centre[i][1] - ny * w))
    end = centre[-1]
    a = centre[-2]
    dx, dy = end[0] - a[0], end[1] - a[1]
    ln = math.hypot(dx, dy) or 1
    ux, uy, nx, ny = dx / ln, dy / ln, -dy / ln, dx / ln
    w = widths[-2] / 2 * spread
    tip_pts = []
    for j in range(tips):
        o = (j - (tips - 1) / 2) / max(1, tips - 1) * 2 * w if tips > 1 else 0.0
        back = abs(o) / max(w, 1e-9) * ln * .35
        tip_pts.append((end[0] + nx * o - ux * back, end[1] + ny * o - uy * back))
        if j < tips - 1:
            o2 = o + w / max(1, tips - 1)
            tip_pts.append((end[0] + nx * o2 - ux * ln * .45, end[1] + ny * o2 - uy * ln * .45))
    pts = left + list(reversed(tip_pts)) + list(reversed(right))
    smooth_poly(cr, pts)


def _ponytail(cr, rig, hc):
    """a ponytail tied at the back of the crown: the tie sits into the back of the head and the tail falls from it
    as one tapered lock with an S-curve, splitting into strands at its end; it hangs to the side the back of the
    head faces and swings after the head (over the head once the back is turned to us)"""
    B, pal, k, F = rig.st['build'], rig.st['palette'], rig.k, rig.st['face']
    th = rad(rig.p['yaw'] + rig.p.get('turn', 0))
    rx, ry = B['headRx'] * k, B['headRy'] * k
    cx, cy = hc[0], hc[1]
    hair, shade_col = hexc(pal['hair']), hexc(pal.get('shade', '#1D2033'))
    bx = math.cos(math.pi + th)
    ax, ay = cx + bx * rx * .7, cy - ry * .45
    L = F.get('tail', 1.8)
    sw = rig.p.get('swing', 0) * rx * .6
    sway = bx * rx * .55
    pts = [(ax, ay), (ax + sway * .45 - sw * .15, ay + ry * L * .22), (ax + sway * .8 - sw * .4, ay + ry * L * .48),
           (ax + sway * .75 - sw * .75, ay + ry * L * .75), (ax + sway * .5 - sw, ay + ry * L)]
    body = mix(hair, shade_col, .1)
    cr.set_source_rgba(*body)
    _lock_path(cr, pts, [rx * .4, rx * .62, rx * .62, rx * .44, rx * .1], tips=1)
    cr.fill()
    # two flow lines down the tail, a shade darker
    cr.set_source_rgba(*hair_mark(hair, shade_col)[:3], .9)
    cr.set_line_width(max(1.0, rx * .035))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for off in (-.12, .1):
        cr.move_to(pts[0][0] + rx * off, pts[0][1] + ry * .12)
        cr.curve_to(pts[1][0] + rx * off * 1.4, pts[1][1], pts[2][0] + rx * off * 1.3, pts[2][1],
                    pts[3][0] + rx * off * .8, pts[3][1])
        cr.stroke()
    # the tie: a band across the root of the tail, not a dot
    tie = hexc(pal.get('tie', pal['shirt']))
    cr.set_source_rgba(*tie)
    limb(cr, (ax, ay - ry * .02), (ax + sway * .06, ay + ry * .09), rx * .44, rx * .42, 0, tie, n=2, ends=(.35, .35))


def draw_hair_back(cr, rig, hc, over=False):
    """Hair that hangs below the head (a bob, long hair). It hangs behind the neck, the shoulders and the back,
    so it is its own layer under the torso; painted with the head it lay over the shirt like a bib (found in review,
    7 Dec 2026). From behind it lies over the back: draw() lays it again over the head and the torso (over=True: in
    the light, the colour of the hair on the head), as far as the turn has brought it round (back_clip)."""
    st, B, pal, k = rig.st, rig.st['build'], rig.st['palette'], rig.k
    F = st['face']
    hs = F['hair']
    if hs not in HANGING:
        return
    th = rad(rig.p['yaw'] + rig.p.get('turn', 0))
    rx, ry = B['headRx'] * k, B['headRy'] * k
    cx, cy = hc[0], hc[1]
    fx0 = math.cos(th)
    hair, shade_col = hexc(pal['hair']), hexc(pal.get('shade', '#1D2033'))
    if hs == 'ponytail':
        _ponytail(cr, rig, hc)
        return
    if hs == 'locs':
        # locs: ropes that grow from the scalp. Each starts on the crown inside the head's outline (behind the head,
        # so it grows from it), runs out over the skull's side and falls to below the shoulders, tapering a little,
        # with a darker band every so often (the twist). A dark mass behind fills the gaps between them.
        L = F.get('tail', 1.9)
        back = lerp(1.0, .68, side_k(fx0))         # from the side they fall behind the face and the throat (see below)
        w = rx * (1.02 + .1 * abs(math.sin(th))) * back
        ox = cx - fx0 * rx * .15 - math.copysign(rx * 1.02 * (1 - back), fx0)
        cr.save()
        cr.set_source_rgba(*mix(hair, shade_col, .25))
        cr.translate(ox, cy)
        smooth_poly(cr, [(-w * .9, -ry * .4), (-w * .92, ry * L * .55), (0, ry * L * .62), (w * .92, ry * L * .55),
                         (w * .9, -ry * .4), (0, -ry * .9)])
        cr.fill()
        cr.restore()
        n = 11
        sw = rig.p.get('swing', 0) * rx * .45
        band = hair_mark(hair, shade_col)
        for i in range(n):
            u = i / (n - 1)
            sd = 2 * u - 1
            x0, y0 = ox + sd * rx * .55, cy - ry * (.62 + .28 * (1 - sd * sd))
            ln = ry * L * (.78 + .12 * math.sin(i * 2.1))
            out = sd * w * 1.0
            c = [(x0, y0), (ox + out * .95, cy - ry * .1), (ox + out * 1.02 - sw * .3, cy + ln * .4),
                 (ox + out * 1.0 + sd * rx * .08 - sw * .7, cy + ln * .75), (ox + out * .98 + sd * rx * .12 - sw, cy + ln)]
            col = mix(hair, (1, 1, 1, 1), .07) if i % 2 else hair
            cr.set_source_rgba(*col)
            _capsule_path(cr, c, [rx * .2, rx * .26, rx * .25, rx * .23, rx * .2])
            cr.fill()
            cr.set_source_rgba(*band[:3], .8)
            cr.set_line_width(max(1.0, rx * .03))
            for t_ in (.35, .55, .75, .92):        # the twist bands across the rope
                j = min(int(t_ * 4), 3)
                f_ = t_ * 4 - j
                p0, p1 = c[j], c[j + 1]
                mx_, my_ = lerp(p0[0], p1[0], f_), lerp(p0[1], p1[1], f_)
                cr.move_to(mx_ - rx * .1, my_ - rx * .03)
                cr.line_to(mx_ + rx * .1, my_ + rx * .03)
                cr.stroke()
        return
    if hs == 'mullet':
        # short on top, long at the back: a narrow fall from the nape to the shoulders, seen beside the neck
        # from the nape only: narrow and set well back, so from the front it shows only as a little hair beside
        # the neck, and from the side as a tail of hair behind it; it ends in soft locks
        w = rx * (.38 + .32 * abs(math.sin(th)))
        sw = -rig.p.get('swing', 0) * rx * .2
        cr.save()
        cr.set_source_rgba(*mix(hair, shade_col, .1))
        cr.translate(cx - fx0 * rx * .62, cy)
        smooth_poly(cr, [(-w, ry * .05), (-w * 1.05 + sw * .5, ry * .85), (-w * .75 + sw, ry * 1.3), (-w * .3 + sw, ry * 1.12),
                         (sw, ry * 1.3), (w * .3 + sw, ry * 1.12), (w * .75 + sw, ry * 1.3),
                         (w * 1.05 + sw * .5, ry * .85), (w, ry * .05), (0, -ry * .3)])
        cr.fill()
        cr.restore()
        return
    # seen from the side it falls behind the face and the neck: its front edge draws back to behind the ear with the
    # head's side drawing (spread evenly round the head, it stuck out in front of the nose and the throat in profile)
    sk = side_k(fx0)
    back = lerp(1.0, .62, sk)                       # half its width
    L = 1.2 if hs == 'bob' else 2.5   # long hair runs on behind the shoulders: a hem level with them read as hair lying on them (owner, 13 Dec)
    w = rx * (1.06 + .12 * abs(math.sin(th))) * back
    cr.save()
    # a step darker than the hair on the head: it hangs behind the neck and the shoulders, in their shade (owner,
    # 13 Dec: "her hair is in front of her body")
    cr.set_source_rgba(*mix(hair, shade_col, 0 if over else .3))
    cr.translate(cx - fx0 * rx * .2 - math.copysign(rx * 1.06 * (1 - back), fx0), cy)
    sw = -rig.p.get('swing', 0) * rx * .3                            # the ends swing after a head move
    if hs == 'bob':      # a blunt cut: a straight hem
        hem = [(-w * .82 + sw, ry * L * .78), (w * .82 + sw, ry * L * .78)]
    else:                # long hair ends in locks: a few soft points along the hem, the middle ones longest
        hem = []
        for i in range(9):
            u = i / 8
            x = -w * .86 + 2 * w * .86 * u + sw
            hem.append((x, ry * L * (.8 + (.07 if i % 2 == 0 else -.02) - .06 * abs(u - .5))))
    smooth_poly(cr, [(-w, -ry * .3), (-w * 1.0 + sw * .5, ry * L * .55)] + hem +
                [(w * 1.0 + sw * .5, ry * L * .55), (w, -ry * .3), (0, -ry * 1.05)])
    cr.fill()
    cr.restore()


def contrast(a, b):
    """WCAG contrast ratio of two colours (tuples 0..1 or '#hex'): 1 the same, 21 black on white"""
    def lum(c):
        c = hexc(c) if isinstance(c, str) else c
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c[:3]]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    la, lb = lum(a), lum(b)
    return (max(la, lb) + .05) / (min(la, lb) + .05)


FEATURE_MIN = 1.9      # eyes, brows and mouth against the skin: below this a face goes blank at phone size


def face_ink(pal, key='ink'):
    """the colour of the eyes and the mouth line (key='brow': the brows): the palette's colour, deepened toward
    black where it would sink into the skin (a face must read on every skin tone)"""
    ink, skin = hexc(pal.get(key) or pal['hair'] if key == 'brow' else pal[key]), hexc(pal['skin'])
    if contrast(ink, skin) >= 2.2:
        return ink
    for k in (.3, .5, .7, .85, 1.0):
        out = mix(ink, (0.03, 0.03, 0.04, 1.0), k)
        if contrast(out, skin) >= 2.2:
            break
    return out


def _bun(cr, az, cx, cy, rx, ry, hair, shade_col):
    """a bun on the back of the crown: a wound knot that sits into the head (its base overlaps the skull, so it
    grows from it), a shade darker than the hair, with two wraps of hair drawn round it so it reads as hair wound
    up and not as a ball stuck on"""
    bx, bd = az(180)
    x, y, r = cx + bx * rx * .66, cy - ry * .8, rx * .38
    body = mix(hair, shade_col, .24)
    cr.set_source_rgba(*body)
    # a knot a little wider than tall, flattened where it meets the head (toward the head's centre)
    ang = math.atan2(cy - ry * .2 - y, cx - x)
    cr.save()
    cr.translate(x, y)
    cr.rotate(ang)
    pts = []
    for i in range(12):
        ph = 2 * math.pi * i / 12
        rr = r * (1 - .2 * max(0.0, math.cos(ph)) ** 3)
        pts.append((math.cos(ph) * rr * 1.05, math.sin(ph) * rr))
    smooth_poly(cr, pts)
    cr.fill()
    # the wraps: two curved bands of a darker shade round the knot
    cr.set_source_rgba(*hair_mark(body, shade_col))
    cr.set_line_width(r * .13)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.arc(-r * .1, 0, r * .62, math.radians(110), math.radians(250))
    cr.stroke()
    cr.arc(-r * .2, r * .05, r * .3, math.radians(-80), math.radians(80))
    cr.stroke()
    cr.restore()


def draw_high_collar(cr, rig, nb, nt):
    """A tall stiff white stand collar round the neck, its wing tips folded out at the throat (a period gentleman's
    collar; owner's review, 9 Dec, on a period aviator). It goes most of the way up the neck, under the chin."""
    B, k = rig.st['build'], rig.k
    th = rad(rig.p['yaw'] + rig.p.get('turn', 0))
    fx0, fd = math.cos(th), math.sin(th)
    shade = hexc(rig.st['palette'].get('shade', '#1D2033'))
    w = B['wNeck'] * k * 1.06
    top = (nb[0] + (nt[0] - nb[0]) * .8, nb[1] + (nt[1] - nb[1]) * .8)
    bot = (nb[0] - (nt[0] - nb[0]) * .7, nb[1] - (nt[1] - nb[1]) * .7)   # down into the jacket's neckline
    # a band with flat ends round the neck (a limb's round ends drew it as a white disc behind the jaw at yaw 25,
    # owner's review, 9 Dec: "neck is in a weird place")
    ux, uy = top[0] - bot[0], top[1] - bot[1]
    n = math.hypot(ux, uy) or 1.0
    px, py = -uy / n, ux / n
    cr.set_source_rgba(*COLLAR_W)
    m = 16
    for i in range(m + 1):                          # the lower edge, curving down round the front
        t = -1 + 2 * i / m
        e = math.sqrt(1 - t * t) * w * .14
        cr.line_to(bot[0] + px * t * w * .62 + ux / n * -e, bot[1] + py * t * w * .62 + uy / n * -e)
    for i in range(m, -1, -1):                      # the upper edge, the same curve
        t = -1 + 2 * i / m
        e = math.sqrt(1 - t * t) * w * .14
        cr.line_to(top[0] + px * t * w * .49 + ux / n * -e, top[1] + py * t * w * .49 + uy / n * -e)
    cr.close_path()
    cr.fill()
    cr.set_source_rgba(*mix(COLLAR_W, shade, .16))  # the top edge: the collar's thickness
    cr.set_line_width(max(1.0, w * .06))
    cr.save(); cr.translate(*top); cr.scale(w * .48, w * .1)
    cr.arc(0, 0, 1, 0, math.pi); cr.restore(); cr.stroke()
    if fd > .2:                                     # the wings: two small points folded down and out at the throat
        fx = top[0] + fx0 * w * .3
        cr.set_source_rgba(*COLLAR_W)
        for sgn in (-1, 1):
            cr.move_to(fx, top[1] + w * .02)
            cr.line_to(fx + sgn * w * .3 * fd, top[1] + w * .2)
            cr.line_to(fx + sgn * w * .06, top[1] + w * .3)
            cr.close_path()
        cr.fill()
        cr.set_source_rgba(*mix(COLLAR_W, shade, .2))
        cr.set_line_width(max(1.0, w * .035))
        cr.move_to(fx, top[1]); cr.line_to(fx, (nb[1] + top[1]) / 2); cr.stroke()


def hat_of(st):
    """the hat a style wears as a dict (kind plus HATS' sizes and colours, the palette's 'hat' and 'hatband' over
    them), or None"""
    h = st.get('hat')
    if not h:
        return None
    h = {'kind': h} if isinstance(h, str) else dict(h)
    if h['kind'] not in HATS:
        raise ValueError(f"hat {h['kind']!r}: one of {', '.join(HATS)}")
    o = {**HATS[h['kind']], **h}
    pal = st['palette']
    o['color'] = hexc(h.get('color', pal.get('hat', o['color'])))
    o['bandc'] = hexc(h.get('band', pal.get('hatband', o['bandc'])))
    return o


def hat_seat(rig, hc):
    """(y of the band's lower edge, the crown's half width at it): wide enough to sit over the hair's volume"""
    st, B, k = rig.st, rig.st['build'], rig.k
    F = st['face']
    rx, ry = B['headRx'] * k, B['headRy'] * k
    yb = hc[1] - ry * HAT_SEAT
    w = rx * 1.0
    if F['hair'] not in ('bald', 'buzz'):
        vol = F.get('volume', 1.0 if F['hair'] == 'mullet' else 1.1)
        vry = ry * .92 * (vol * .5 + .5)
        q = 1 - ((yb - (hc[1] - ry * .2)) / vry) ** 2
        w = max(w, rx * vol * math.sqrt(max(q, 0)))
    return yb, w * 1.03


def hat_clip(cr, rig, hc):
    """clip what follows to below the hat's band, so no hair stands above the brim beside the crown; True if clipped"""
    h = hat_of(rig.st)
    if not h or h['kind'] == 'party':          # a party cone sits on the hair: the hair stays whole under it
        return False
    yb, _ = hat_seat(rig, hc)
    cr.save()
    cr.rectangle(-1e5, yb - rig.st['build']['headRy'] * rig.k * .05, 2e5, 2e5)
    cr.clip()
    return True


def draw_hat(cr, rig, hc):
    """The hat over the head: the far half of the brim, the crown with its band, then the near half of the brim. A
    turned-down brim shows its rolled front edge; a curled one its sides turned up. The crown's pinch and dent turn
    with the head (owner's review, 9 Dec: a period aviator "recognizable by his hat and his clothing")."""
    h = hat_of(rig.st)
    if not h:
        return
    if h['kind'] == 'party':
        return draw_party_hat(cr, rig, hc, h)
    B, k = rig.st['build'], rig.k
    rx, ry = B['headRx'] * k, B['headRy'] * k
    th = rad(rig.p['yaw'] + rig.p.get('turn', 0))
    fx0 = math.cos(th)
    shade = hexc(rig.st['palette'].get('shade', '#1D2033'))
    C, D = h['color'], mix(h['color'], shade, .22)
    cx = hc[0]
    yb, w = hat_seat(rig, hc)
    bw = rx * h['brim'] * (w / (rx * 1.03)) ** .5
    bh = bw * .16                                   # the brim seen from a little above
    dr = h['droop'] * ry
    ch = h['crown'] * ry

    def edge(sign, extra=0.0, f=1.0):
        """points along the brim's top face, its far (sign -1) or near (sign 1) half, ends drooped or curled"""
        n = 48
        out = []
        for i in range(n + 1):
            a = math.pi * i / n
            x = -math.cos(a)
            out.append((cx + x * bw * f, yb + sign * math.sin(a) * bh + extra * math.sin(a) ** .6 + dr * abs(x) ** 3))
        return out

    # the brim's whole top face first, then the crown and its band over its middle, then the near edge's lip:
    # drawn as two halves, the background showed through between them (owner's review, 9 Dec). Under them all, the lip
    # with the whole brim behind it, so the hair never shows as a hairline where the lip meets the top face
    lip = bh * (.35 if dr >= 0 else .7) + max(dr, 0) * .45   # the near edge: its thickness, or a rolled lip
    cr.set_source_rgba(*D)
    for p_ in edge(-1, 0, .985) + edge(1, lip, .985)[::-1]:
        cr.line_to(*p_)
    cr.close_path()
    cr.fill()
    cr.set_source_rgba(*C)
    for p_ in edge(-1) + edge(1)[::-1]:
        cr.line_to(*p_)
    cr.close_path()
    cr.fill()
    # the crown: a band-wide base rising to its top; a dome for a bowler (top=0)
    tw = w * (h['top'] or .1)
    pts = [(cx - w, yb), (cx - w * 1.0, yb - ch * .45)]
    if h['top']:
        dent = h['dent'] * ry
        mid = cx + fx0 * tw * .35                   # the crown's front crease turns with the head
        pts += [(cx - tw, yb - ch * .92), (cx - tw * .6, yb - ch), (mid, yb - ch + dent),
                (cx + tw * .6, yb - ch), (cx + tw, yb - ch * .92)]
    else:
        pts += [(cx - w * .82, yb - ch * .85), (cx, yb - ch * 1.02), (cx + w * .82, yb - ch * .85)]
    pts += [(cx + w * 1.0, yb - ch * .45), (cx + w, yb)]
    cr.set_source_rgba(*C)
    smooth_poly(cr, pts)
    cr.close_path()
    cr.fill()
    if h['top'] and h['kind'] == 'top':             # the flat top seen from a little above
        cr.set_source_rgba(*mix(C, (1, 1, 1, 1), .08))
        cr.save(); cr.translate(cx, yb - ch); cr.scale(tw, tw * .14)
        cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore(); cr.fill()
    # the band round the crown's base, curved with the brim
    bd = h['band'] * ry
    cr.set_source_rgba(*h['bandc'])
    n = 32
    for i in range(n + 1):
        x = -1 + 2 * i / n
        cr.line_to(cx + x * w * 1.005, yb + math.sqrt(1 - x * x) * bh * .55)
    for i in range(n, -1, -1):
        x = -1 + 2 * i / n
        cr.line_to(cx + x * w * 1.0, yb - bd + math.sqrt(1 - x * x) * bh * .55)
    cr.close_path()
    cr.fill()
    cr.set_source_rgba(*D)
    for p_ in edge(1) + edge(1, lip, .985)[::-1]:
        cr.line_to(*p_)
    cr.close_path()
    cr.fill()


def crown_top(rig, hc):
    """the screen y of the top of the head with its hair (the hair's volume over the skull), and the head's rx, ry"""
    B, k, F = rig.st['build'], rig.k, rig.st['face']
    rx, ry = B['headRx'] * k, B['headRy'] * k
    top = hc[1] - ry
    if F['hair'] not in ('bald', 'buzz'):
        vol = F.get('volume', 1.0 if F['hair'] == 'mullet' else 1.1)
        top = min(top, hc[1] - ry * .2 - ry * .92 * (vol * .5 + .5))
    return top, rx, ry


def draw_party_hat(cr, rig, hc, h):
    """A small paper party cone seated on the crown, its base sunk a little into the hair, a pompom on its tip and two
    stripes. Pasted at a fixed spot it sat on the forehead (owner, 14 Dec: "party hats need to be smaller and a
    little bit moved up ... right now it is on their foreheads")."""
    top, rx, ry = crown_top(rig, hc)
    w, H = rx * h['brim'], ry * h['crown']
    yb = top + ry * PARTY_SINK
    cx = hc[0]
    cr.set_source_rgba(*h['color'])
    cr.move_to(cx - w, yb)
    cr.line_to(cx, yb - H)
    cr.line_to(cx + w, yb)
    cr.curve_to(cx + w * .5, yb + w * .22, cx - w * .5, yb + w * .22, cx - w, yb)   # the base's round front
    cr.close_path()
    cr.fill()
    cr.set_source_rgba(*h['bandc'])                        # two stripes across the cone
    for f0, f1 in ((.28, .4), (.6, .7)):
        cr.move_to(cx - w * (1 - f0), yb - H * f0)
        cr.line_to(cx + w * (1 - f0), yb - H * f0)
        cr.line_to(cx + w * (1 - f1), yb - H * f1)
        cr.line_to(cx - w * (1 - f1), yb - H * f1)
        cr.close_path()
        cr.fill()
    cr.set_source_rgba(*h['bandc'])
    cr.arc(cx, yb - H, rx * h['pom'], 0, 2 * math.pi)
    cr.fill()


# ---- the head's outline: a front drawing and a side drawing, blended by the turn
# The side drawing (facing right, in head half-widths and half-heights, from the crown round the face and back):
# forehead, brow, the dip at the eyes, the lips' slope, chin, the jaw's line up to the ear, the nape and the back of
# the skull. The nose stands out of it by itself (_nose_out). Sliding the front oval round the head was not a
# profile: it had no forehead, no chin and no jaw, with a ball stuck on for a nose (the mascots' rule, 19 Dec: "a
# drawing that turns has a second drawing of what the turn changes").
HEAD_SIDE = ((0.0, -1.0), (.60, -.85), (.88, -.55), (.965, -.24), (.96, -.05), (.925, .10), (.925, .28), (.93, .44),
             (.895, .60), (.84, .76), (.68, .925), (.42, .985), (.08, .93), (-.24, .80), (-.52, .62), (-.78, .36),
             (-.95, .0), (-.94, -.45), (-.62, -.84))
SIDE_FROM, SIDE_FULL = .42, .97     # |cos| of the head's angle where the side drawing starts to show and is all there is
EYE_OUT = .24       # how far it goes back out while the last of it narrows away
EYE_IN = .11        # how far an eye keeps in from the outline as it nears it (a profile's eye sits back from the brow)


def side_k(fx0):
    """how much of the head's side drawing shows for a face turned to fx0 (cos of its angle on screen): 0 .. 1"""
    return smooth((abs(fx0) - SIDE_FROM) / (SIDE_FULL - SIDE_FROM))


def _poly_pts(pts, n=12):
    """points along the outline smooth_poly draws (n to a segment)"""
    out, m = [], len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        seg = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        t1, t2 = ((p2[0] - p0[0]) / 6, (p2[1] - p0[1]) / 6), ((p3[0] - p1[0]) / 6, (p3[1] - p1[1]) / 6)
        f1, f2 = min(1.0, seg / 3 / (math.hypot(*t1) or 1e-9)), min(1.0, seg / 3 / (math.hypot(*t2) or 1e-9))
        out += _bez(p1, (p1[0] + t1[0] * f1, p1[1] + t1[1] * f1), (p2[0] - t2[0] * f2, p2[1] - t2[1] * f2), p2, n)[:-1]
    return out


def _polar(pts, n=360):
    """an outline round (0, 0) as its radius at n even angles (0 = to the right, on toward the chin)"""
    import numpy as np
    a = np.array(pts, float)
    ang = np.degrees(np.arctan2(a[:, 1], a[:, 0])) % 360.0
    o = np.argsort(ang)
    return np.interp(np.arange(n) * 360.0 / n, ang[o], np.hypot(a[:, 0], a[:, 1])[o], period=360.0)


def _front_drawing(F, fx0):
    """the head's outline seen from the front, its chin carried round by the turn (the points smooth_poly takes)"""
    jaw, ck = F.get('jaw', 0.85), F.get('cheek', 1.0)      # cheekbones: >1 broader at the cheek, <1 narrower
    jx = (.55 + .42 * jaw) * (1 + (ck - 1) * .6)
    return [(0, -1), (.93, -.62), (ck, -.05 + (ck - 1) * .8), (jx + fx0 * .05, .5), (.5 * jaw + fx0 * .14, .88), (fx0 * .2, 1),
            (-.5 * jaw + fx0 * .14, .88), (-jx + fx0 * .05, .5), (-ck, -.05 + (ck - 1) * .8), (-.93, -.62)]


@functools.lru_cache(maxsize=256)
def _side_polar(jaw):
    """the side drawing's radii, its chin and jaw fuller or finer with the face's jaw"""
    k = 1 + (jaw - .86) * .55
    return _polar(_poly_pts([(x * (k if y > .5 and x > .3 else 1.0), y) for x, y in HEAD_SIDE]))


def nose_size(F):
    """(how far the nose stands out of the side drawing, its height, how far it runs up, how far down), in head units"""
    y = F.get('noseY', .28)
    if F['nose'] == 'none':
        return 0.0, y, .1, .05
    if F['nose'] == 'hook':
        return .24 * F.get('noseP', 1.0), y + .01, .27, .085
    if F['nose'] == 'dot':
        return .09, y, .14, .1
    return (.125 if F['nose'] == 'soft' else .14) * (.45 + .55 * F.get('noseP', 1.0)) * F.get('noseSize', 1.0) ** .5, y, .2, .115


def head_outline(F, fx0, fy=0.0):
    """the head's outline as (x, y) points in head half-widths and half-heights round its centre, for a face turned to
    fx0 (cos of its angle on screen: 0 to the lens, 1 a profile to the right) and nodded by fy. None while the front
    drawing alone holds (draw _front_drawing with smooth_poly then)."""
    import numpy as np
    w = side_k(fx0)
    if w <= 0:
        return None
    n = 360
    front = _polar(_poly_pts(_front_drawing(F, fx0)))
    side = _side_polar(round(F.get('jaw', .85), 3))
    if fx0 < 0:                                     # facing left: the side drawing mirrored
        side = side[(180 - np.arange(n)) % n]
    a = np.radians(np.arange(n) * 360.0 / n)
    r = front * (1 - w) + side * w
    x, y = r * np.cos(a), r * np.sin(a)
    # the nose: the face's middle line stands out of the outline once the turn carries it past the cheek
    h, ny, up, dn = nose_size(F)
    ny += fy
    if h > 0:
        s = 1.0 if fx0 > 0 else -1.0
        sx = side * np.cos(a) * s                   # how far forward the side drawing is at each height
        u = np.clip(np.abs(y - ny) / np.where(y < ny, up, dn), 0.0, 1.0)
        bump = h * (.5 + .5 * np.cos(np.pi * u)) ** np.where(y < ny, 1.0, .75)       # a round tip, a longer bridge
        d = abs(fx0) * (sx + bump) - x * s
        e = .012
        out = np.where((x * s > 0) & (bump > 1e-4), (d + np.sqrt(d * d + e * e)) / 2 - e / 2, 0.0)
        x = x + s * np.maximum(out, 0.0) * (x * s > .3)
    return list(zip(x.tolist(), y.tolist()))


def eye_fore(d):
    """how wide an eye still looks at depth d (sin of its angle: 1 toward the lens): it narrows until nothing is left"""
    return (.45 + .55 * clamp(d)) * smooth((d - .05) / .14)


def eye_x(x, fore=1.0, out=EYE_OUT):
    """an eye's place across the head (x = cos of its angle) kept in from the outline near the edge. fore: how wide it
    still looks; a far eye goes out over the face's edge as it narrows (it used to end as a thin dark line inside it),
    its lens by a smaller `out`: it stands on the edge of the nose"""
    into = EYE_IN * smooth((abs(x) - .46) / .5) - out * (1 - smooth((fore - .1) / .55))
    return x * .97 - (into if x >= 0 else -into)


def mouth_place(F, cx, cy, rx, ry, fx0, fd0, fy):
    """(x, y, width factor, 0..1 seen) of the mouth on a head turned to fx0, fd0. Seen from the side it lies at the
    front edge of the face, cut by the outline, at full strength; past the profile it slides out over the edge. It never
    turns see-through (in a side view, the one people walk in, it used to be half faded)."""
    w = side_k(fx0)
    x = fx0 * lerp(.76, .89, w) + math.copysign(max(0.0, -fd0) * .5, fx0)
    return (cx + x * rx, cy + ry * (F['mouthY'] + fy), lerp(.4 + .6 * clamp(fd0), .62, w), smooth((fd0 + .5) / .12))


def draw_head(cr, rig, hc, face):
    """A head built for flat vector: hair with volume past the skull, a clumped fringe that casts a soft shadow
    on the forehead, features clustered low on the face (a big forehead reads young and friendly), a soft
    nose, ears with an inner tone. Features slide around the head with the yaw."""
    st, B, pal, k = rig.st, rig.st['build'], rig.st['palette'], rig.k
    F = st['face']
    yaw = rig.p['yaw'] + rig.p.get('turn', 0)
    th = rad(yaw)
    rx, ry = B['headRx'] * k, B['headRy'] * k
    cx, cy = hc[0], hc[1]
    skin, hair = hexc(pal['skin']), hexc(pal['hair'])
    shade_col = hexc(pal.get('shade', '#1D2033'))
    face = face or EXPR['neutral']
    nod = rig.p.get('nod', 0)
    fy = nod / 90 * .45        # a nod slides the features down the head (a cheap look-down)
    skin_dk = mix(skin, shade_col, .14)

    def az(a_deg):
        a = rad(a_deg) + th
        return math.cos(a), math.sin(a)

    fx0, fd0 = az(0)
    hs = F['hair']
    vol = F.get('volume', 1.1)
    if hs == 'buzz':                   # a buzz cut: the hair is the skin with a shadow of colour, tight to the skull
        hair = mix(hair, skin, .4)
        vol = F.get('volume', .98)
    if hs == 'mullet':                 # short at the sides: the mass hugs the skull; the length is all at the back
        vol = F.get('volume', 1.0)
    # 1. hair volume behind the head: a cranium-sized mass past the skull at the top and the back. Curly hair and an
    # afro are the same mass with a scalloped edge (one outline, its lobes turning with the head), never a ring of
    # separate circles (review, 9 Dec: "they're just ellipses ... some don't even look attached")
    vcx, vcy = cx - fx0 * rx * .14, cy - ry * .2
    vrx, vry = rx * vol, ry * .92 * (vol * .5 + .5)

    def mass_path(n=0, amp=0.0, top_only=False):
        steps = 144
        for i in range(steps + 1):
            phi = 2 * math.pi * i / steps
            r = 1.0
            if n:
                lobe = abs(math.sin(n * phi / 2 + th * n * .35)) ** .55
                w = smooth((-math.sin(phi) + .3) / .5) if top_only else 1.0
                r += amp * (lobe - .55) * w
            x, y = vcx + math.cos(phi) * vrx * r, vcy + math.sin(phi) * vry * r
            cr.line_to(x, y) if i else cr.move_to(x, y)
        cr.close_path()

    if hs not in ('bald', 'buzz'):
        cr.set_source_rgba(*mix(hair, shade_col, .1))
        if hs == 'afro':
            mass_path(18, .1)
        elif hs == 'curly':
            mass_path(13, .16, top_only=True)
        else:
            mass_path()
        cr.fill()
        if hs == 'bun':
            _bun(cr, az, cx, cy, rx, ry, hair, shade_col)

    # 2. ears: an inner tone; behind the head on the far side
    def ear(a_deg, over):
        x, d = az(a_deg)
        if (d > 0) != over or d < -.35:
            return
        if hs in ('bob', 'long', 'locs'):  # hanging hair covers the ears (from behind they stuck out over it)
            return
        sc = .4 + .6 * abs(d)
        ex, ey = cx + x * rx * .95, cy + ry * (.14 + fy * .5)
        cr.set_source_rgba(*skin)
        cr.save()
        cr.translate(ex, ey)
        cr.scale(rx * .22 * sc, ry * .245)
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
        cr.fill()
        cr.set_source_rgba(*skin_dk)
        cr.save()
        cr.translate(ex + x * rx * .03, ey + ry * .02)
        cr.scale(rx * .105 * sc, ry * .13)
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
        cr.fill()
    for a in (95, -95):
        ear(a, False)

    # 3. the head: a round cranium, full cheeks, a soft chin; from the side its own drawing (head_outline)
    outline = head_outline(F, fx0, fy)

    def head_path():
        if outline is None:
            smooth_poly(cr, [(cx + x * rx, cy + y * ry) for x, y in _front_drawing(F, fx0)])
            return
        cr.move_to(cx + outline[0][0] * rx, cy + outline[0][1] * ry)
        for x, y in outline[1:]:
            cr.line_to(cx + x * rx, cy + y * ry)
        cr.close_path()
    cr.set_source_rgba(*skin)
    head_path()
    cr.fill()
    for a in (95, -95):
        ear(a, True)

    # 4. the fringe, with its soft shadow on the forehead (both clipped to the head and the hair volume)
    def hair_front_path(dy=0.0):
        pts = []
        for i in range(73):
            a = -180 + i * 5
            x, d = az(a)
            if d < -.02:
                continue
            pts.append((cx + x * rx * 1.04, cy + ry * (_hairline(F, a, 0) + dy)))
        pts.sort()
        if len(pts) < 2:
            return False
        top = cy - ry * 2
        cr.move_to(pts[0][0] - rx * .3, top)
        cr.line_to(pts[0][0] - rx * .3, pts[0][1])
        for p in pts:
            cr.line_to(*p)
        cr.line_to(pts[-1][0] + rx * .3, pts[-1][1])
        cr.line_to(pts[-1][0] + rx * .3, top)
        cr.close_path()
        return True
    if hs != 'bald':
        cr.save()
        head_path()
        cr.clip()
        cr.set_source_rgba(*mix(skin, shade_col, .09))      # the fringe's shadow on the skin: faint, not a rim
        if hair_front_path(.045):
            cr.fill()
        cr.set_source_rgba(*hair)
        if hair_front_path(0):
            cr.fill()
        cr.restore()
        # the head's soft edge under the hair: hair laid over a skin shape, clipped to that same shape, left a
        # pale ring round the back of the head (Iris from behind, round 5). A thin hair line along the outline,
        # only where the hair is, closes it.
        cr.save()
        if hair_front_path(0):
            cr.clip()
            head_path()
            cr.set_line_width(max(1.5, rx * .025))
            cr.set_source_rgba(*hair)
            cr.stroke()
        cr.new_path()
        cr.restore()
        # the fringe's edge past the head outline at the top (volume); a buzz cut stays inside the skull
        cr.save()                       # (saved, not reset: a hat's clip must hold for the hair that follows)
        cr.save()
        if hs == 'buzz':
            cr.new_path()
            cr.rectangle(0, 0, 0, 0)
        cr.translate(cx - fx0 * rx * .14, cy - ry * .2)
        cr.scale(rx * vol, ry * .92 * (vol * .5 + .5))
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
        cr.clip()
        cr.set_source_rgba(*hair)
        hair_front_path(0)
        cr.fill()
        cr.restore()
        if F.get('quiff', 0) > 0:
            # a styled cut: hair lifted above the forehead and past the skull's outline (a quiff, a pompadour),
            # placed on the head by its angle, so it turns with the head; it bounces a little after a head move
            q = F['quiff']
            qa = F.get('quiffAz', F.get('part', 25) * -.6)
            qx, qd = az(qa)
            lift = 1 + .06 * rig.p.get('swing', 0)
            # a swept lock, not a cap: it rises from the hairline at the front, rolls over toward the face and
            # tapers back over the crown into the hair (its base sits inside the head's outline, so it grows from
            # it). Seen from the front it is a rounded tuft; from the side the sweep shows.
            fx_, fy_ = cx + qx * rx * .7 - fx0 * rx * .05, cy - ry * .72        # the front root, at the hairline
            bx_, _ = az(qa + 180)
            kx_, ky_ = vcx + bx_ * rx * .55, cy - ry * .78                    # the back root, on the crown
            h = ry * (.2 + .26 * q) * lift                                   # how far it stands above the skull
            dx = fx_ - kx_
            ov = rx * .14 * (q + .3) * (1 if dx >= 0 else -1) * min(1.0, abs(dx) / (rx * .5))
            px_, py_ = fx_ - dx * .25 + ov, cy - ry * .94 - h                 # the crest, rolled toward the face
            hw = rx * (.32 + .1 * q) * (1 - .45 * min(1.0, abs(dx) / (rx * .9)))  # its half width seen face-on
            cr.set_source_rgba(*hair)
            cr.move_to(fx_ - hw, fy_ + ry * .08)
            cr.curve_to(fx_ - hw * 1.1, fy_ - h * .6, px_ - hw * .9, py_ - h * .1, px_, py_)
            cr.curve_to(px_ + hw * .9, py_ - h * .1, fx_ + hw * 1.1, fy_ - h * .6, fx_ + hw, fy_ + ry * .08)
            cr.close_path()
            cr.fill()
            # the sweep back to the crown: a tapered lock from the crest into the hair
            cr.move_to(px_, py_)
            cr.curve_to(px_ - dx * .35, py_ - h * .05, kx_ + dx * .15, ky_ - h * .45, kx_, ky_ + ry * .05)
            cr.line_to(fx_, fy_ + ry * .05)
            cr.close_path()
            cr.fill()
            # one flow line along it, a shade darker, so it reads as combed hair
            cr.set_source_rgba(*hair_mark(hair, shade_col)[:3], .9)
            cr.set_line_width(max(1.0, rx * .03))
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(fx_ + (px_ - fx_) * .3, fy_ - h * .25)
            cr.curve_to(px_ - dx * .1, py_ + h * .35, kx_ + dx * .3, ky_ - h * .25, kx_ + dx * .1, ky_ - h * .05)
            cr.stroke()
        if not has_fringe(F) and F.get('parting', hs not in NATURAL):
            # the parting: a thin line from the hairline back over the crown, turning with the head
            px_, pd_ = az(F.get('part', 25))
            if pd_ > .05:
                y0 = cy + ry * _hairline(F, F.get('part', 25), 0)
                cr.set_source_rgba(*mix(hair, shade_col, .22)[:3], .8 * smooth((pd_ - .05) / .3))
                cr.set_line_width(max(1.0, F['lineW'] * ry * .45))
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.move_to(cx + px_ * rx * .98, y0)
                cr.curve_to(cx + px_ * rx * .9, y0 - ry * .12, cx + px_ * rx * .75 - fx0 * rx * .08, cy - ry * .8,
                            cx + px_ * rx * .6 - fx0 * rx * .12, cy - ry * .9)
                cr.stroke()
        if hs in ('afro', 'curly'):
            # the texture: small curls (C shapes, a shade darker) over the hair, each placed on the head by its
            # angle and height, so they turn with it; none below the hairline
            cr.save()
            mass_path(18, .1) if hs == 'afro' else mass_path(13, .16, top_only=True)
            cr.clip()
            # a shade darker on light hair, a little lighter on dark hair (a darker mark vanished in black hair)
            cr.set_source_rgba(*hair_mark(hair, shade_col))
            cr.set_line_width(max(1.0, rx * (.035 if hs == 'afro' else .05)))
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            rr = rx * (.075 if hs == 'afro' else .12)
            for el in ((10, 32, 55) if hs == 'afro' else (32, 62)):
                n_ = 12 if hs == 'afro' and el < 50 else 8
                for i in range(n_):
                    a = -165 + i * 360 / n_ + (180 / n_ if el in (32, 62) else 0)
                    x, d = az(a)
                    ce, se = math.cos(math.radians(el)), math.sin(math.radians(el))
                    if d * ce + se * .35 < .08:
                        continue
                    px_, py_ = vcx + x * vrx * .86 * ce, vcy - vry * .86 * se + ry * .05
                    if py_ > cy + ry * (_hairline(F, a, 0) - .1) and d > 0:
                        continue
                    rot = (i * 2.3 + el) % 6.28
                    cr.new_sub_path()
                    cr.arc(px_, py_, rr, rot, rot + 3.6)
                    cr.stroke()
            cr.restore()
        if F.get('shine', hs != 'buzz'):                  # one flat highlight band on the hair
            # a crescent that follows the curve of the skull (light from the top left), not a loose oval
            cr.set_source_rgba(*mix(hair, hexc('#FFFFFF'), .16))
            cr.save()
            cr.translate(vcx, vcy)
            cr.scale(vrx, vry)
            a0, a1 = math.radians(-118), math.radians(-72)
            cr.arc(0, 0, .86, a0, a1)
            cr.arc_negative(math.cos((a0 + a1) / 2) * .03, math.sin((a0 + a1) / 2) * .03, .73, a1 - .06, a0 + .06)
            cr.close_path()
            cr.restore()
            cr.fill()
        if hs == 'bun':
            # the bun sits on the back of the crown: behind the head while the face shows, over it as the back
            # of the head turns to us (from behind it was hidden by the head, round 5). It comes round, no pop.
            bx, bd = az(180)
            over = smooth(bd / .45)
            if over > .005:
                # from behind, the hair is combed up from the nape into the knot: a few lines that meet at the bun
                bx_, _ = az(180)
                tx, ty = cx + bx_ * rx * .66, cy - ry * .72
                cr.set_source_rgba(*hair_mark(hair, shade_col)[:3], over * .55)
                cr.set_line_width(max(1.0, rx * .03))
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                for sd in (-.75, -.4, 0.0, .4, .75):
                    x0 = cx + bx_ * rx * .4 + sd * rx * .9
                    cr.move_to(x0, cy + ry * .45 - abs(sd) * ry * .25)
                    cr.curve_to(x0 + (tx - x0) * .1, cy + ry * .05, tx + sd * rx * .45, cy - ry * .4, tx + sd * rx * .18, ty + ry * .12)
                    cr.stroke()
                if back_clip(cr, rig, hc):
                    _bun(cr, az, cx, cy, rx, ry, hair, shade_col)
                    cr.restore()
        if hs == 'spiky':
            cr.set_source_rgba(*hair)
            cr.save()
            cr.translate(cx - fx0 * rx * .2, cy)
            for i in range(-2, 3):
                x0 = i * rx * .32
                cr.move_to(x0 - rx * .22, -ry * .78)
                cr.curve_to(x0 - rx * .1, -ry * 1.0, x0 - fx0 * rx * .14, -ry * 1.2 + abs(i) * ry * .07,
                            x0 - fx0 * rx * .16, -ry * 1.22 + abs(i) * ry * .07)
                cr.curve_to(x0 + rx * .02, -ry * 1.05, x0 + rx * .14, -ry * .95, x0 + rx * .22, -ry * .78)
                cr.close_path()
                cr.fill()
            cr.restore()

    ink = face_ink(pal)
    facial = facial_of(F)

    def beard():
        if facial == 'long-beard':
            draw_long_beard(cr, cx, cy, rx, ry, fx0, fd0, hair, face, rig.p.get('swing', 0))
        cr.save()          # every feature stays inside the head's outline (no mouth or brow past a profile)
        head_path()
        cr.clip()
        if facial:
            draw_facial(cr, F, facial, cx, cy, rx, ry, fx0, fd0, fy, hair, skin, face, rig.p.get('swing', 0), head_path)

    def lens_w(fore):      # the half width of the lens round it
        return rx * F['eyeR'] * 1.75 * (.35 + .65 * fore) * smooth(fore / .3)

    def glasses_arm():
        # the glasses' arm along the side of the head to the ear. It grows out of the rim as the head turns, lies on
        # the temple while the lens has gone round the face's edge, and goes round after it: it used to jump in at
        # full length near the front, stop in the middle of the cheek, and vanish with the eye in one frame
        sgn = 1 if fx0 >= 0 else -1
        ear_x = cx + az(sgn * 90)[0] * rx * .97
        eye_x_, eye_d = az(sgn * F['eyeAz'])
        f_ = eye_fore(eye_d)
        near = lerp(cx + sgn * rx * 1.2, cx + eye_x(eye_x_, f_) * rx - sgn * lens_w(f_), smooth(f_ / .3))
        gy = cy + ry * (F['eyeY'] + fy) - ry * F['eyeR'] * .55
        grow = smooth((abs(fx0) - .12) / .4)
        if sgn * (near - ear_x) > 0 and grow > 0:
            cr.set_source_rgba(*ink)
            cr.set_line_width(ry * .045)
            cr.set_line_cap(cairo.LINE_CAP_BUTT)
            cr.move_to(near, gy)
            cr.line_to(lerp(near, ear_x, grow), gy - ry * F['eyeR'] * .2 * grow)
            cr.stroke()

    if fd0 < -.62:         # seen from behind: no face, only a beard's edge and the glasses' arm. The rest has narrowed
        beard()            # away by here (an eye and half a mouth used to vanish in one frame of a turn)
        if F.get('glasses'):
            glasses_arm()
        cr.restore()
        return
    # 4b. cheeks: each blush sits on the head at its own angle (outside and below its eye) and turns with the head
    # like the eyes do. It is drawn under the nose, narrows as its side of the face turns away, and fades out
    # before the silhouette. (Review: the marks on the cheek did not turn with the eyes; they were placed beside
    # the eye on the screen, so in a three-quarter view one sat on the nose and one past the face's edge.)
    # Rosy cheeks are opt-in (owner, 13 Dec: "the little red shade in the cheeks of all characters should go away, and
    # we should only use that red shade on specific situations, like kids"): a face with blush='always' (a kid) keeps
    # them; any other face blushes only in a strong moment (an expression with blush .9 or more: love, fury).
    strong = face['blush'] >= .9
    if F.get('blush') == 'always' or (F.get('blush') and strong):
        cr.save()
        head_path()
        cr.clip()
        amt = .32 + .5 * face['blush']
        for a in (F['eyeAz'] * 1.5, -F['eyeAz'] * 1.5):
            bx, bd = az(a)
            bvis = smooth((bd - .3) / .35)
            if bvis <= 0:
                continue
            cr.set_source_rgba(*hexc(pal['blush'])[:3], .5 * amt * bvis)
            cr.save()
            cr.translate(cx + bx * rx * .9, cy + ry * (F['eyeY'] + F['eyeR'] + .17 + fy))
            cr.scale(rx * .15 * (.3 + .7 * clamp(bd)), ry * .085)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.fill()
        cr.restore()
    if F.get('freckles'):  # freckles across the cheeks and the nose, placed on the head so they turn with it
        cr.save()
        head_path()
        cr.clip()
        fcol = mix(skin, hexc(pal.get('freckle', '#A0522D')), .45)
        for i, (a, dy) in enumerate(((12, .26), (22, .3), (30, .24), (38, .31), (46, .27), (17, .35), (34, .36))):
            for sd in (-1, 1):
                bx, bd = az(sd * a)
                fv = smooth((bd - .25) / .3)
                if fv <= 0:
                    continue
                cr.set_source_rgba(*fcol[:3], .85 * fv)
                cr.arc(cx + bx * rx * .95, cy + ry * (dy + fy), rx * .022 * (.5 + .5 * clamp(bd)), 0, 2 * math.pi)
                cr.fill()
        cr.restore()
    # 5. nose: from the front one soft shape, a shade darker. As the head turns it slides back and shrinks to the shade
    # under the nose's wing, while the nose itself stands out of the outline in skin (head_outline). It used to be the
    # front shape with a skin patch over it: a curl on the cheek at three quarters, a dark ball stuck on in profile.
    ntype = F['nose']
    ny = cy + ry * (F.get('noseY', .28) + fy)
    ws = side_k(fx0)
    if ntype != 'none' and fd0 > -.35:
        cr.save()
        head_path()
        cr.clip()
        prof = abs(fx0)
        seen = smooth((fd0 + .35) / .3)
        nx = cx + fx0 * rx * lerp(.97, .9, ws)
        cr.set_source_rgba(*mix(skin, skin_dk, seen))
        if ntype in ('soft', 'button'):
            r = rx * (.11 if ntype == 'soft' else .13) * F.get('noseSize', 1.0)
            nw = F.get('noseW', 1.0)                   # >1 a broader nose
            if F.get('bridge', 0) > 0 and fd0 > 0:     # a long nose: a soft bridge line down from between the eyes
                cr.save()
                cr.set_source_rgba(*mix(skin, skin_dk, F['bridge'] * .8 * smooth(fd0 / .4) * (1 - ws)))
                cr.set_line_width(rx * .035)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                bx0 = cx + fx0 * rx * .9
                cr.move_to(bx0 + (1 if fx0 >= 0 else -1) * rx * .04 * prof, ny - ry * .22)
                cr.curve_to(bx0, ny - ry * .12, nx + fx0 * r * .2, ny - ry * .07, nx + fx0 * r * .3, ny - r * .5)
                cr.stroke()
                cr.restore()
            cr.save()
            cr.translate(nx + fx0 * r * .4 * prof * (1 - ws), ny + ry * .035 * ws)
            cr.scale(r * lerp(1.15 - .3 * prof, .5, ws) * nw, r * lerp(.8, .42, ws))
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.fill()
            if F.get('nostrils') and fd0 > .2:          # two small nostrils under a broad nose
                cr.set_source_rgba(*mix(skin_dk, mix(skin, shade_col, .3), smooth((fd0 - .2) / .3)))
                for sd in (-1, 1):
                    xx, dd = az(sd * 9)
                    cr.save()
                    cr.translate(cx + xx * rx * .97, ny + r * .35)
                    cr.scale(r * .26 * (.4 + .6 * clamp(dd)), r * .17)
                    cr.arc(0, 0, 1, 0, 2 * math.pi)
                    cr.restore()
                    cr.fill()
        elif ntype == 'hook':
            # a wedge of shade down one side of the nose, on the side the face turns to; even at the very front (it
            # used to jump from one side to the other there)
            q = clamp(fx0 / .22, -1, 1)
            k_ = 1 - .6 * ws
            ln = rx * (.1 + .16 * prof) * k_
            base = cx + fx0 * rx * lerp(.97, .86, ws)
            r_, l_ = lerp(rx * .055, ln, max(q, 0.0)), lerp(rx * .055, ln, max(-q, 0.0))
            bk = rx * .055 * k_
            r_, l_ = (r_ if q >= 0 else bk), (l_ if q <= 0 else bk)
            y0_, y1_ = ny - ry * .2 * k_, ny + ry * .08 * lerp(1, .8, ws)
            cr.move_to(base - q * rx * .05 * k_, y0_)
            cr.curve_to(base + r_, ny - ry * .05 * k_, base + r_, y1_, base + max(0.0, -q) * bk + (1 - abs(q)) * r_ * .5, y1_)
            cr.line_to(base - max(0.0, q) * bk - (1 - abs(q)) * l_ * .5, y1_)
            cr.curve_to(base - l_, y1_, base - l_, ny - ry * .05 * k_, base - q * rx * .05 * k_, y0_)
            cr.close_path()
            cr.fill()
        elif ntype == 'dot':
            cr.arc(nx - fx0 * rx * .08, ny, rx * .065 * lerp(1, .7, ws), 0, 2 * math.pi)
            cr.fill()
        cr.restore()

    beard()
    if F.get('glasses'):
        glasses_arm()
    rims = []
    # 6. eyes, brows, cheeks
    for a in (F['eyeAz'], -F['eyeAz']):
        x, d = az(a)
        # an eye going round the head narrows until nothing of it is left; it is never see-through (the far eye of a
        # three-quarter view was a grey smudge cut by the outline)
        fore = eye_fore(d)
        vis = clamp((fore - .07) / .08)
        thin = clamp(fore / .3)              # its lines (brow, rim) thin out with it
        if vis <= .02:
            continue
        side = 1 if a > 0 else -1
        ex = cx + eye_x(x, fore) * rx + face['lookX'] * rx * .05 * min(1.0, fore * 1.6)
        ey = cy + ry * (F['eyeY'] + fy) + face['lookY'] * ry * .03
        fe = face
        if side > 0 and face.get('wink', 0) > 0:       # a wink closes this eye only: down to a line, then an arc
            w = face['wink']
            fe = dict(face, eye=lerp(face['eye'], -1, w), lid=lerp(face['lid'], 0, w))      # shut to a line, then an arc
        draw_eye(cr, ex, ey, F, fe, rx, ry, fore, vis, ink, hexc(pal.get('white', '#FFFFFF')), skin,
                 outer=1 if x > fx0 else -1)
        if face.get('tears', 0) > .02:                 # a tear runs down the cheek under each eye
            r_ = F['eyeR'] * ry
            cr.set_source_rgba(.56, .83, 1.0, .85 * vis * face['tears'])
            cr.set_line_width(r_ * .55 * (.5 + .5 * fore))
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(ex + x * r_ * .3, ey + r_ * .9)
            cr.curve_to(ex + x * r_ * .6, ey + ry * .2, ex + x * r_ * .4, ey + ry * .3, ex + x * r_ * .5, ey + ry * .36)
            cr.stroke()
        if F.get('glasses'):
            rims.append((cx + eye_x(x, fore, .13) * rx, ey, lens_w(fore), ry * F['eyeR'] * 1.55, x, thin))
        if F['brows']:
            bw = rx * F['eyeR'] * 2.2 * fore
            by = ey - ry * (F['eyeR'] * 1.4 + .1 + .1 * face['brow'] + .07 * side * face.get('browSkew', 0))
            tilt = face['browTilt'] * ry * .08
            x0, x1 = ex - bw / 2, ex + bw / 2
            y_in, y_out = by + tilt, by - tilt * .4
            if abs(x0 - (cx + fx0 * rx)) < abs(x1 - (cx + fx0 * rx)):
                ya, yb = y_in, y_out
            else:
                ya, yb = y_out, y_in
            col = face_ink(pal, 'brow')
            cr.set_source_rgba(*col[:3], vis)
            cr.set_line_width(F['browW'] * ry * thin)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(x0, ya)
            arch = ry * .035 * F.get('browArch', 1.0)     # 1 a soft arch, 0 straight, 1.6 high
            cr.curve_to(x0 + bw * .3, (ya + yb) / 2 - arch, x1 - bw * .3, (ya + yb) / 2 - arch, x1, yb)
            cr.stroke()

    # 7. mouth
    if fd0 > -.5:
        mx, my, fore, vis = mouth_place(F, cx, cy, rx, ry, fx0, fd0, fy)
        _lower_lip(cr, mx, my, F, face, rx, ry, fore, vis, skin, ink)
        draw_mouth(cr, mx, my, F, face, rx, ry, fore, vis, ink, skin, hexc(pal.get('white', '#FFFFFF')))
    cr.restore()
    if rims:               # glasses: round rims over the eyes, a bridge when both show, an arm toward the ear. They stand
        # off the face, so the head's outline does not cut them (a lens was sliced flat in profile)
        cr.set_line_width(ry * .045)
        cr.set_source_rgba(*ink)
        for (ex, ey, gw, gh, x, thin) in rims:
            cr.set_line_width(ry * .045 * thin)
            cr.save()
            cr.translate(ex, ey)
            cr.scale(gw, gh)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.stroke()
        if len(rims) == 2:
            (a, b) = sorted(rims, key=lambda r: r[0])
            cr.set_line_width(ry * .045 * min(a[5], b[5]))
            cr.move_to(a[0] + a[2], a[1] - a[3] * .2)
            cr.curve_to(a[0] + a[2] + (b[0] - b[2] - a[0] - a[2]) * .3, a[1] - a[3] * .5,
                        b[0] - b[2] - (b[0] - b[2] - a[0] - a[2]) * .3, b[1] - b[3] * .5, b[0] - b[2], b[1] - b[3] * .2)
            cr.stroke()

    if face.get('sweat', 0) > .02:   # a drop at the temple on the side that faces the camera, turning with the head
        # one drop on the head's right temple: it turns with the head and fades as that side turns away, so it
        # never jumps from one side to the other during a turn
        for bx, bd in (az(-F['eyeAz'] * 2.9),):
            sv = smooth((bd + .1) / .4) * face['sweat']
            if sv <= .02:
                continue
            dx, dy, sz = cx + bx * rx * .98, cy - ry * (.22 - fy), ry * .11
            cr.set_source_rgba(.56, .83, 1.0, sv)
            cr.move_to(dx, dy - sz * 1.6)
            cr.curve_to(dx + sz * .9, dy - sz * .3, dx + sz, dy + sz, dx, dy + sz)
            cr.curve_to(dx - sz, dy + sz, dx - sz * .9, dy - sz * .3, dx, dy - sz * 1.6)
            cr.fill()
            cr.set_source_rgba(1, 1, 1, sv * .8)
            cr.arc(dx - sz * .3, dy + sz * .1, sz * .22, 0, 2 * math.pi)
            cr.fill()


# eye shapes any character can have: (width, height, tilt of the outer corner in degrees, the lowest upper lid,
# an upper-lid line). Every shape stays clearly open at rest, so it acts, blinks and winks like the round eye; a
# narrower eye is never drawn as a slit or a closed line (that is the old caricature).
EYE_SHAPES = {
    'round':   (1.0, 1.0, 0, 0.0, False),
    'almond':  (1.2, .72, 9, .06, True),      # wider than tall, the outer corner a little higher
    'monolid': (1.22, .68, 4, .12, True),      # wide and low, a smooth upper lid with no crease above it
    'hooded':  (1.06, .86, -3, .22, True),     # the upper lid rests lower, the outer corner a touch down
}


def draw_eye(cr, ex, ey, F, face, rx, ry, fore, vis, ink, white, skin, outer=1):
    """one eye of the face kit, from the expression values and the face's eyeShape (EYE_SHAPES); outer: the screen
    direction of this eye's outer corner (+1 right, -1 left)"""
    r = F['eyeR'] * ry
    e = face['eye']
    sw, sh, tilt, lid0, lidline = EYE_SHAPES[F.get('eyeShape', 'round')]
    cr.save()
    cr.translate(ex, ey)
    if tilt:
        cr.rotate(-outer * math.radians(tilt))
    # raised brows open the eyes wide: a shape's resting lid and its narrow height give way, or a hooded or almond
    # eye read as sleepy at 'surprised' (found on a frame check of the emotion reel)
    wide = smooth((face.get('brow', 0) - .5) / .4)
    lid0 *= 1 - .85 * wide
    sh = lerp(sh, 1.0, wide * .7)
    if sw != 1 or sh != 1:
        face = dict(face, lid=lid0 + face['lid'] * (1 - lid0))
        r_w = sw
    else:
        r_w = 1.0
    if e < 0:            # happy arc: the shut eye's line lifts into it at full strength (faded in, the eyes went missing
        q = smooth(-e)   # for three frames of every change into a laugh)
        w = r * lerp(.6, 1.1, q) * fore
        cr.set_source_rgba(*ink[:3], vis)
        cr.set_line_width(F['lineW'] * ry)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.move_to(-w, r * .25 * q)
        cr.curve_to(-w * .5, -r * .7 * q, w * .5, -r * .7 * q, w, r * .25 * q)
        cr.stroke()
        cr.restore()
        return
    openness = e * (1 - face['lid'] * .75)
    if F['eye'] == 'white':
        h = r * openness
        cr.save()
        cr.scale(r * .85 * fore, max(h, .02 * r))
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
        cr.set_source_rgba(*white[:3], vis)
        cr.fill_preserve()
        cr.save()
        cr.clip()
        pr = r * .52 * face['pupil']
        cr.set_source_rgba(*ink[:3], vis)
        cr.arc(face['lookX'] * r * .35 * fore, face['lookY'] * r * .3 + r * .08, pr, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, vis)
        cr.arc(face['lookX'] * r * .35 * fore + pr * .35, r * .08 - pr * .35, pr * .3, 0, 2 * math.pi)
        cr.fill()
        # upper lid in skin colour
        if face['lid'] > .02:
            cr.set_source_rgba(*skin[:3], 1)
            cr.rectangle(-r * 2, -r * 2, r * 4, r * 2 * (1 - (1 - face['lid']) * .9) + r * 0.02)
            cr.fill()
        cr.restore()
    else:                # 'dot', 'bean' or 'oval': a dark shape with a highlight
        tall = {'dot': 1.0, 'bean': 1.45, 'oval': 1.35}[F['eye']] * sh
        openness = e * (1 - face['lid'] * .75)
        h = r * tall * max(openness, 0)
        cr.scale(r_w, 1.0)
        cr.set_source_rgba(*ink[:3], vis)
        if h < r * .18:  # closed: a line
            cr.set_line_width(F['lineW'] * ry)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(-r * .6 * fore, 0)
            cr.line_to(r * .6 * fore, 0)
            cr.stroke()
        else:
            pu = face['pupil']
            pu0 = pu
            ew, eh = r * .62 * fore * pu, h * .62 * pu
            stare = smooth((face.get('brow', 0) - .5) / .3) * smooth((.88 - pu) / .22)
            pu = pu0 * (1 + .2 * stare)
            if stare > .01:         # wide with shock: the white shows round a small pupil (a dot that only shrank read as
                ew, eh = lerp(ew, r * .84 * fore, stare), lerp(eh, h * .86, stare)      # a face going blank)
                cr.save(); cr.scale(ew, eh); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
                cr.set_source_rgba(*white[:3], vis)
                cr.fill()
                cr.set_source_rgba(*ink[:3], vis)
            px, py = face['lookX'] * r * .16 * stare * fore, face['lookY'] * r * .2 * stare
            cr.save()
            cr.translate(px, py)
            cr.scale(r * .62 * fore * pu, h * .62 * pu)
            cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore()
            cr.fill()
            # the glint stays inside the eye it lies on, whatever the eye's size (on a small or a narrowed eye it hung off)
            gl = min(r * .16, .42 * min(r * .62 * fore * pu, h * .62 * pu))
            cr.set_source_rgba(1, 1, 1, vis * .95)
            cr.arc(px + (r * .2 * fore + face['lookX'] * r * .12) * min(1.0, pu), py - h * .22 * min(1.0, pu), gl, 0, 2 * math.pi)
            cr.fill()
            # the lids cut the eye and nothing else (as skin blocks they cut the beard, the fringe or the brow beside it)
            cr.save()
            cr.save(); cr.scale(ew + r * .03, eh + r * .03); cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore()
            cr.clip()
            if face['lid'] > .02:   # a flat lid line cuts the top
                cr.set_source_rgba(*skin[:3], 1)
                cr.rectangle(-r, -h, r * 2, h * face['lid'] * 1.1)
                cr.fill()
            if face.get('squint', 0) > .02:   # the cheek pushes the lower lid up: a curved cut from below
                cr.set_source_rgba(*skin[:3], 1)
                top = h * .62 * (1 - 1.1 * face['squint'])
                cr.move_to(-r, h); cr.line_to(-r, top + h * .2)
                cr.curve_to(-r * .3, top - h * .05, r * .3, top - h * .05, r, top + h * .2)
                cr.line_to(r, h); cr.close_path(); cr.fill()
            cr.restore()
            shut = smooth((r * .5 - h) / (r * .28))
            if shut > .01:          # nearly shut: the shut eye's line is there already (cut thinner than a line by its
                cr.set_source_rgba(*ink[:3], vis)      # lids, a small eye went missing for a frame of every blink)
                cr.set_line_width(F['lineW'] * ry)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                cr.move_to(-r * .6 * fore * shut, 0)
                cr.line_to(r * .6 * fore * shut, 0)
                cr.stroke()
            if lidline and wide < .98:   # the upper lid as a soft line over the eye, a little past its outer corner
                # wide eyes: the lid line fades (lifted off the eye, its tilt read as a second, slanted brow)
                cr.set_source_rgba(*ink[:3], vis * (1 - wide))
                cr.set_line_width(F['lineW'] * ry * .7 / r_w)
                cr.set_line_cap(cairo.LINE_CAP_ROUND)
                yl = max(-h * .62 * face['pupil'], -h + h * face['lid'] * 1.1)
                cr.move_to(-outer * r * .6 * fore, yl + r * .05)
                cr.curve_to(-outer * r * .3, yl - r * .06, outer * r * .3, yl - r * .06, outer * r * .74 * fore, yl - r * .02)
                cr.stroke()
    cr.restore()


def _lower_lip(cr, mx, my, F, face, rx, ry, fore, vis, skin, ink):
    """fuller lips: a soft lower-lip tone under the mouth (F['lips'] 0..1), a little lower as the mouth opens"""
    lp = F.get('lips', 0)
    if lp <= 0:
        return
    w = rx * F['mouthW'] * face['width'] * fore
    sm = face['smile'] * ry * .12
    op = face['open'] * ry * .3
    cr.set_source_rgba(*mix(skin, ink, .16)[:3], vis * .9)
    cr.save()
    cr.translate(mx, my + max(sm * .2, 0) + op * (1.1 if face['smile'] >= 0 else .45) + ry * .045 * lp)
    cr.scale(w * (.36 + .1 * lp) * (1 - .4 * face.get('round', 0)), ry * .035 * lp)
    cr.arc(0, 0, 1, 0, 2 * math.pi)
    cr.restore()
    cr.fill()


def _bez(p0, p1, p2, p3, n=16):
    """points along a cubic Bezier (for mouths that blend between shapes)"""
    out = []
    for i in range(n + 1):
        u = i / n
        a, b, c, d = (1 - u) ** 3, 3 * u * (1 - u) ** 2, 3 * u * u * (1 - u), u ** 3
        out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0], a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
    return out


FACIAL = ('stubble', 'mustache', 'goatee', 'beard', 'long-beard')


def facial_of(F):
    """a face's facial hair, one of FACIAL or None: 'facial' in the face, or beard=True for a full beard"""
    f = F.get('facial') or ('beard' if F.get('beard') else None)
    if f and f not in FACIAL:
        raise ValueError('facial %r: choose one of %s' % (f, ', '.join(FACIAL)))
    return f


def draw_facial(cr, F, kind, cx, cy, rx, ry, fx0, fd0, fy, hair, skin, face, swing, head_path):
    """Facial hair in the hair colour, placed round the mouth the way the mouth is (it slides round the head with
    the yaw and narrows as it turns away), drawn under the mouth so lips, teeth and every viseme stay on top. A
    long beard hangs past the chin over the chest and swings a little after the head. Called inside the head's
    clip (draw_long_beard draws the hanging part first)."""
    mx, my, fore, vis = mouth_place(F, cx, cy, rx, ry, fx0, fd0, fy)
    mw = rx * F['mouthW'] * fore                   # the mouth's width at rest, seen from here
    op = face.get('open', 0) * ry * .3             # an open mouth drops the jaw: a chin piece goes down with it

    def ell(x, y, ax, ay, col, a=1.0):
        cr.set_source_rgba(*col[:3], a)
        cr.save(); cr.translate(x, y); cr.scale(max(ax, 1e-3), max(ay, 1e-3)); cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore(); cr.fill()

    def jaw(col, a=1.0):                           # the jaw and cheeks below the cheekbones, in col
        # past the profile only its back edge is left on the cheek, and it goes round with the head
        if fd0 >= 0:
            x = fx0 * .32
        else:
            back = math.cos(rad(107 - 1.2 * math.degrees(math.asin(clamp(-fd0)))))
            x = (1 if fx0 >= 0 else -1) * (back + .62)
        ell(cx + rx * x, my + ry * .22, rx * (.62 + .4 * clamp(fd0)), ry * .5, col, a)

    def mustache(col, a=1.0, thick=1.0):
        # two soft wings from the middle of the lip, over its corners, thicker in the middle
        w, h = mw * .72 + rx * .08 * fore, ry * .085 * thick
        y0 = my - ry * .05 - op * .05
        cr.set_source_rgba(*col[:3], a * vis)
        cr.move_to(mx - w, y0 + h * .55)
        cr.curve_to(mx - w * .8, y0 - h * 1.1, mx - w * .25, y0 - h * 1.25, mx, y0 - h * .7)
        cr.curve_to(mx + w * .25, y0 - h * 1.25, mx + w * .8, y0 - h * 1.1, mx + w, y0 + h * .55)
        cr.curve_to(mx + w * .55, y0 + h * .25, mx + w * .2, y0 + h * .55, mx, y0 + h * .3)
        cr.curve_to(mx - w * .2, y0 + h * .55, mx - w * .55, y0 + h * .25, mx - w, y0 + h * .55)
        cr.close_path()
        cr.fill()

    def mouth_patch():                             # the skin round the lips stays clear inside a beard
        if fd0 > -.5:
            ell(mx, my + ry * .01 + op * .35, rx * (.13 + .12 * clamp(fd0)) + op * .1, ry * .085 + op * .45, skin)

    if kind == 'stubble':
        # a shadow of hair over the jaw and the upper lip: the hair colour over the skin, light
        cr.push_group()
        jaw(hair)
        mustache(hair, 1.0, .9)
        cr.pop_group_to_source()
        cr.paint_with_alpha(.2)
        return
    if kind == 'mustache':
        mustache(hair)
        return
    if kind == 'goatee':
        # the chin piece runs from the lip's corners round under the lower lip (a circle beard), clear round
        # the lips, with the mustache over it
        cr.push_group()
        ell(mx, my + ry * .12 + op * .5, mw * .62 + rx * .07 * fore, ry * .2 + op * .3, hair)
        cr.set_operator(cairo.OPERATOR_CLEAR)
        ell(mx, my + ry * .01 + op * .35, mw * .5 + rx * .02 * fore, ry * .07 + op * .45, hair)
        cr.set_operator(cairo.OPERATOR_OVER)
        cr.pop_group_to_source()
        cr.paint_with_alpha(vis)
        mustache(hair)
        return
    # a full beard: the jaw in the hair colour, a skin patch round the mouth, a mustache over it
    jaw(hair)
    mouth_patch()
    mustache(hair)


def draw_long_beard(cr, cx, cy, rx, ry, fx0, fd0, hair, face, swing):
    """the part of a long beard that hangs past the chin in a soft point, over the neck and the chest: narrower
    as the face turns away, and it swings a little after the head (drawn before the head's clip)"""
    op = face.get('open', 0) * ry * .3
    w = rx * (.5 + .3 * clamp(fd0)) * (.35 + .65 * smooth((fd0 + .5) / .6)) * smooth((fd0 + .85) / .5)
    bx = cx + fx0 * rx * .52
    top, bot = cy + ry * .55, cy + ry * 1.75 + op * .5
    tip = bx + fx0 * rx * .3 + swing * rx * .18
    cr.set_source_rgba(*hair)
    cr.move_to(bx - w, top)
    cr.curve_to(bx - w * 1.02, cy + ry * 1.2, tip - w * .45, bot - ry * .12, tip, bot)
    cr.curve_to(tip + w * .45, bot - ry * .12, bx + w * 1.02, cy + ry * 1.2, bx + w, top)
    cr.close_path()
    cr.fill()


def mouth_shape(F, face, rx, ry, fore=1.0):
    """the outline of a face's open mouth round its place: dict(top, bot: points along the upper and the lower edge,
    from the right corner... left to right and back; w, op, high: its topmost y, low: its lowest). A smile is a D with
    lifted corners, an unhappy mouth the D upside down, and a mouth that opens to speak rounds off: the lip lifts a
    little, the jaw drops most of the way, the corners draw in (a tall D was a slot with square corners)."""
    w = rx * F['mouthW'] * face['width'] * fore
    sm = face['smile'] * ry * .12
    op = face['open'] * ry * .3
    sk = face.get('mouthSkew', 0) * ry * .05            # + lifts the right corner, drops the left (a smirk)
    if sm >= 0:
        top_c = sm * .15
        low = op + sm * .8
        ct = [(-w / 2, -sm * .45 + sk), (-w / 4, top_c), (w / 4, top_c), (w / 2, -sm * .45 - sk)]
        cb = [(w / 2, -sm * .45 - sk), (w * .52, low * 1.3 - sk), (-w * .52, low * 1.3 + sk), (-w / 2, -sm * .45 + sk)]
    else:
        # an unhappy open mouth is the D upside down: the corners drop, the top arches up, the lower lip is
        # nearly flat (a crying, scared or furious mouth read as a grin when it kept the smile's shape)
        cn = -sm * .9                                     # how far the corners sit below the middle
        top_c = -op * .55 - cn * .35
        low = op * .45
        ct = [(-w / 2, cn + sk), (-w * .42, top_c), (w * .42, top_c), (w / 2, cn - sk)]
        cb = [(w / 2, cn - sk), (w * .35, cn + low * .5 - sk), (-w * .35, cn + low * .5 + sk), (-w / 2, cn + sk)]
    top, bot = _bez(*ct), _bez(*cb)
    # how round it is: speech says so (an O), and a tall mouth with no smile rounds by itself
    rnd = max(face.get('round', 0), .72 * smooth((face['open'] - .3) / .45) * (1 - clamp(abs(face['smile']) * 1.7)))
    if rnd > .005:
        mid = (top[0][1] + top[-1][1]) / 2
        up, dn = op * .24, op * .86                        # an O opens downward: the jaw drops, the upper lip hardly lifts

        def oval(pts, sgn, y1):
            n = len(pts) - 1
            out = []
            for i, (x, y) in enumerate(pts):
                th = math.pi * i / n
                ox, oy = -math.cos(th) * w / 2 * -sgn, mid + (dn - up) / 2 + sgn * (up + dn) / 2 * math.sin(th)
                out.append((lerp(x, ox, rnd), lerp(y, oy, rnd)))
            return out
        top, bot = oval(top, -1, up), oval(bot, 1, dn)
    ys = [p[1] for p in top + bot]
    return dict(top=top, bot=bot, w=w, op=op, high=min(ys), low=max(ys), round=rnd)


def draw_mouth(cr, mx, my, F, face, rx, ry, fore, vis, ink, skin, white):
    """the mouth of the face kit (open mouths are a D, never a V: mouth_shape). Speech adds round (an O, lips pushed
    out), bite (the top teeth on the lower lip: F, V) and tongueUp (the tongue on the top teeth: L, TH)."""
    w = rx * F['mouthW'] * face['width'] * fore
    sm = face['smile'] * ry * .12
    op = face['open'] * ry * .3
    rnd = face.get('round', 0)
    bite = face.get('bite', 0)
    tup = face.get('tongueUp', 0)
    cr.save()
    cr.translate(mx, my)
    sk = face.get('mouthSkew', 0) * ry * .05            # + lifts the right corner, drops the left (a smirk)
    wv = face.get('wavy', 0)
    if op < ry * .02:
        cr.set_source_rgba(*ink[:3], vis)
        cr.set_line_width(F['lineW'] * ry)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        if wv > .02:                                     # a wobbly nervous line
            n = 24
            for i in range(n + 1):
                u = i / n
                x = -w / 2 + w * u
                base = -sm * .6 + (sm * 1.3) * 4 * u * (1 - u) * .75 + sk * (1 - 2 * u)
                y = base + wv * ry * .025 * math.sin(u * 4 * math.pi)
                cr.line_to(x, y) if i else cr.move_to(x, y)
        else:
            cr.move_to(-w / 2, -sm * .6 + sk)
            cr.curve_to(-w / 4, sm * .7, w / 4, sm * .7, w / 2, -sm * .6 - sk)
        cr.stroke()
        if rnd > .02:                                    # closed and pushed out (the lead-in to an OO): a lip ring
            cr.set_source_rgba(*mix(skin, ink, .35 * rnd)[:3], vis)
            cr.save(); cr.scale(w * .62, max(F['lineW'] * ry * 1.6, ry * .05)); cr.arc(0, 0, 1, 0, 2 * math.pi)
            cr.restore(); cr.set_line_width(F['lineW'] * ry * .7); cr.stroke()
    else:
        m = mouth_shape(F, face, rx, ry, fore)
        cr.move_to(*m['top'][0])
        for pt in m['top'][1:] + m['bot'][1:]:
            cr.line_to(*pt)
        cr.close_path()
        inside = hexc(F.get('mouthCol', '#5A1A24'))
        cr.set_source_rgba(*inside[:3], vis)
        cr.fill_preserve()
        part = 1 - smooth((op / ry - .02) / .06)         # lips just parting keep the closed line's weight round the gap
        if part > .01:
            cr.set_source_rgba(*mix(inside, ink, part)[:3], vis)
            cr.set_line_width(F['lineW'] * ry * part)
            cr.set_line_join(cairo.LINE_JOIN_ROUND)
            cr.stroke_preserve()
        cr.save()
        cr.clip()
        tall = m['low'] - m['high']
        teeth = max(face['teeth'], bite)
        if teeth > .03:                                  # solid white from the first sliver: a band under the top lip
            cr.set_source_rgba(*white[:3], vis)
            band = m['high'] + tall * lerp(.34, .42, clamp(face['smile'])) * clamp(face['teeth'] * 1.25)
            if m['round'] > .3 and face['smile'] < .3:
                band = min(band, m['high'] + tall * .24)
            band = lerp(band, m['high'] + tall * .9, bite)       # F, V: the top teeth come down onto the lower lip
            cr.rectangle(-w, -ry, w * 2, ry + band)
            cr.fill()
        cr.set_source_rgba(*hexc(F.get('tongue', '#E0667A'))[:3], vis)
        cr.save()
        cr.translate(0, lerp(m['low'] - tall * .02, m['high'] + tall * .45, tup))
        cr.scale(w * lerp(.31, .22, tup), max(tall * lerp(.3 - .14 * m['round'], .36, tup), 1))
        cr.arc(0, 0, 1, 0, 2 * math.pi)
        cr.restore()
        if not bite > .5:
            cr.fill()
        cr.new_path()
        cr.restore()
        if bite > .02:                                   # the lower lip tucked under the teeth, in the lip's own tone
            cr.set_source_rgba(*mix(skin, hexc('#8C3A38'), .42 * bite)[:3], vis)
            cr.save(); cr.translate(0, m['low'] + ry * .004); cr.scale(w * .4, ry * .036)
            cr.arc(0, 0, 1, 0, 2 * math.pi); cr.restore(); cr.fill()
    cr.restore()


# ================================================================ poses and the walk


def pose(**kw):
    """a pose dict: the rest pose with the given joints changed"""
    p = default_pose()
    for key, val in kw.items():
        if isinstance(val, dict) and isinstance(p.get(key), dict):
            p[key] = {**p[key], **val}
        else:
            p[key] = val
    return p


# named poses: joint angles only, so the same pose fits every build
POSES = {
    'stand':   dict(),
    # the hand on the hip sits clearly behind it (flex -30): at -12 the forearm's depth was near 0, so the idle sway
    # (lean) flipped the hand in front of the trousers and back (found in a song film, 9 Dec)
    'contra':  dict(lean=-2, armR=dict(flex=-30, abd=38, elbow=105, twist=85), legR=dict(flex=8, knee=12, ankle=4),
                    legL=dict(flex=-4, abd=6, knee=0, ankle=4)),
    'wave':    dict(armR=dict(flex=10, abd=100, elbow=80, twist=-75), armL=dict(flex=0, abd=8, elbow=10)),
    'cheer':   dict(lean=-4, armR=dict(flex=170, abd=20, elbow=10), armL=dict(flex=165, abd=25, elbow=14)),
    # hands reach for the knees: with the arms forward of the lean (flex 55) a front view foreshortened them into
    # forearms raised beside the head, like hands up (owner's review, 9 Dec: "arms look broken")
    'crouch':  dict(lean=34, drop=None, armR=dict(flex=0, abd=16, elbow=30), armL=dict(flex=-4, abd=16, elbow=36)),
    'sit':     dict(lean=4, drop=None, legR=dict(flex=90, knee=90, ankle=0), legL=dict(flex=88, knee=86, ankle=2),
                    armR=dict(flex=14, abd=10, elbow=52, twist=15), armL=dict(flex=12, abd=10, elbow=55, twist=15)),
    'shrug':   dict(armR=dict(flex=12, abd=30, elbow=88, twist=-38), armL=dict(flex=12, abd=30, elbow=88, twist=-38)),
    # aimed across the picture by named(..., yaw=): pointed at the camera, the hand landed on the face
    'point':   dict(armR=dict(flex=90, abd=0, elbow=4), armL=dict(flex=-6, abd=8, elbow=20)),
    # ---- everyday poses (the sheet: -poses.png). Seat heights, the kneel and the carry are fitted to the build by named()
    'sit-chair': dict(lean=4, drop=None, armR=dict(flex=14, abd=10, elbow=52, twist=15), armL=dict(flex=12, abd=10, elbow=55, twist=15)),
    'sit-type': dict(lean=7, nod=6, drop=None,
                     armR=dict(flex=24, abd=8, elbow=64, pron=90), armL=dict(flex=22, abd=8, elbow=66, pron=90),
                     handR='flat', handL='flat'),
    'kneel':   dict(lean=5, drop=None, armR=dict(abd=5), armL=dict(flex=2, abd=8, elbow=14)),
    'lean':    dict(lean=17, nod=-8, armR=dict(flex=12, abd=10, elbow=62, pron=90), armL=dict(flex=8, abd=10, elbow=66, pron=90),
                    handR='flat', handL='flat', drop=None),
    'carry':   dict(lean=-4, armR=dict(flex=8, abd=7, elbow=78), armL=dict(flex=8, abd=7, elbow=78), handR='open', handL='open'),
    'phone-ear':  dict(turn=8, armR=dict(flex=58, abd=12, elbow=148, twist=18), armL=dict(flex=0, abd=8, elbow=10), handR='grip'),
    'phone-look': dict(nod=17, armR=dict(flex=24, abd=4, elbow=98, twist=24), armL=dict(flex=0, abd=8, elbow=10), handR='grip'),
    'arms-crossed': dict(lean=-2, armR=dict(flex=30, abd=4, elbow=98, twist=94, pron=60), armL=dict(flex=20, abd=4, elbow=102, twist=94, pron=60),
                         handR='fist', handL='fist'),
    'hands-on-hips': dict(armR=dict(flex=-30, abd=38, elbow=105, twist=85), armL=dict(flex=-30, abd=38, elbow=105, twist=85),
                          handR='fist', handL='fist'),
    'point-up': dict(armR=dict(flex=172, abd=14, elbow=6), armL=dict(flex=-4, abd=8, elbow=16), handR='point'),
    'point-at': dict(armR=dict(flex=90, abd=0, elbow=4), armL=dict(flex=-6, abd=8, elbow=20), handR='point'),
    'thumbs-up': dict(armR=dict(flex=35, abd=20, elbow=80, twist=-40), armL=dict(flex=0, abd=8, elbow=10), handR='thumb'),
    # round 3: the shrug with the shoulders lifted toward the ears ('shrug' keeps its old drawing)
    # the elbows stay by the sides and the forearms open out low, palms up: 'shrug''s higher forearms brought the hand
    # up to the chin in a three-quarter view once the shoulders lift
    'shrug-up': dict(shoulders=1.0, tilt=5, armR=dict(flex=6, abd=22, elbow=70, twist=-50, pron=-90),
                     armL=dict(flex=6, abd=22, elbow=70, twist=-50, pron=-90), handR='open', handL='open'),
}
HANDS_UP = ('cheer', 'wave', 'phone-ear', 'point-up')   # the poses whose hands are meant to be at the head's height
SEATED = ('sit', 'sit-chair', 'sit-type')


def aim_point(yaw):
    """(arm, abd) for a level point that lies across the picture at this yaw, so it never points into the lens: the
    arm and its spread out from the body (0 forward, 90 straight out) whose bone is most nearly square to the camera,
    going outward from its own shoulder on screen"""
    th = rad(yaw)
    view, h = (math.sin(th), math.cos(th)), (math.cos(th), -math.sin(th))
    best = None
    for arm, side in (('R', 1), ('L', -1)):
        for a in range(0, 91, 2):
            d = (math.cos(rad(a)), side * math.sin(rad(a)))
            along = abs(d[0] * view[0] + d[1] * view[1])
            out = (d[0] * h[0] + d[1] * h[1]) * (side * h[1])
            score = along - (.5 if out >= -1e-6 else 0) - (.01 if arm == 'R' else 0)
            if best is None or score < best[0]:
                best = (score, arm, a)
    return best[1], best[2]


def mirror(p):
    """a pose with its sides swapped (the right arm does what the left did): a person on the right of the picture
    gestures with the arm away from the middle, not across the face"""
    q = copy.deepcopy(p)
    for kk in list(p):
        if kk.endswith('R') and kk[:-1] + 'L' in p:
            q[kk], q[kk[:-1] + 'L'] = copy.deepcopy(p[kk[:-1] + 'L']), copy.deepcopy(p[kk])
    return q


def named(name, style, yaw=90.0, **kw):
    """A named pose fitted to a build and a view: seat and crouch heights come from the leg lengths, and a point is
    aimed across the picture at this yaw (person() passes its own)."""
    d = copy.deepcopy(POSES[name])
    if name in ('point', 'point-at'):
        arm, a = aim_point(yaw)
        d['armR'] = {**d['armR'], 'abd': a}
        if arm == 'L':
            d = mirror(d)
            d['handR'], d['handL'] = d.get('handL'), d.get('handR')
    B = style['build']
    if name == 'kneel':
        # one knee on the ground: the hip comes down until the back knee rests there, the back foot stands on its
        # toes (found by search: the pitch that puts the toe on the ground), the front foot is flat with its shin upright
        d['drop'] = B['thigh'] + B['shin'] + B['ankle'] - (B['thigh'] * math.cos(rad(8)) + B['wKnee'] * .5)
        shin = -8 - 96
        kneeY = -B['wKnee'] * .5
        ankY = kneeY + B['shin'] * math.cos(rad(shin))
        best = min(range(-150, -59), key=lambda q: abs(ankY - math.sin(rad(q)) * (B['foot'] - B['heel']) + math.cos(rad(q)) * B['ankle']))
        d['legL'] = dict(flex=-8, abd=3, knee=96, ankle=best - shin)
        d['footR'] = (B['thigh'] * .86, -B['ankle'], 0.0)
        # the hand rests on the front knee (a target, so it is on the knee on every build)
        d['reachR'] = (B['thigh'] * .9, -(B['ankle'] + B['thigh'] + B['shin']) + d['drop'] - B['wThigh'] * .55)
    if name == 'lean':
        # leaning on a counter: both feet stay flat, one a little ahead; the forearms lie level on the counter's top
        L = B['thigh'] + B['shin']
        d['drop'] = .035 * L
        d['footR'] = (-.25 * B['foot'], -B['ankle'], 0.0)
        d['footL'] = (min(.55 * B['foot'], math.sqrt((L * REACH_K) ** 2 - (L - d['drop']) ** 2)), -B['ankle'], 0.0)   # short legs
    if name in SEATED:
        # the thigh is level: the hip drops by the thigh's length (seat = knee height)
        d['drop'] = B['thigh'] * .98
        if name == 'sit':
            d['legR'] = {**d['legR']}
        else:
            # the newer seats plant both feet flat on the floor (solved, so they are ON it on every build); 'sit'
            # keeps its fixed angles, which leave the soles a few hundredths of a head off the floor
            d['footR'] = (B['thigh'] * .99, -B['ankle'], 0.0)
            d['footL'] = (B['thigh'] * .93, -B['ankle'], 0.0)
    if name == 'crouch':
        # the hip drops to 55 % of the leg; the feet stay flat on the ground and the knees are solved (IK)
        # (the joint-limit check refused deeper versions: they need more ankle bend than an ankle has)
        d['drop'] = .36 * (B['thigh'] + B['shin'])
        d['footR'] = (.78 * B['foot'], -B['ankle'], 0.0)
        d['footL'] = (.6 * B['foot'], -B['ankle'], 0.0)
    p = pose(**d)
    if p['drop'] is None:
        p['drop'] = 0.0
    if name in DAILY_FIT:                  # an everyday pose that touches something is fitted to the build (once)
        p = copy.deepcopy(_memo(('daily', name, _bkey(style), repr(POSES[name]), DAILY_FIT[name].__name__),
                                lambda: DAILY_FIT[name](p, style, yaw)))
    for key, val in kw.items():
        p[key] = val
    return p


# ------------------------------------------------------------------------------------------- the walk
STEP = .38     # step length, as a fraction of the leg
DROP = .015    # the hip sits this much lower than a straight leg (no vertical bob at all)

def _ankle(B, fa, pitch, piv):
    """Ankle position (f, y) for a foot whose flat-foot ankle is at fa, pitched, resting on its heel or toe."""
    pa = rad(pitch)
    fwd = (math.cos(pa), -math.sin(pa))
    down = (math.sin(pa), math.cos(pa))
    if piv == 'toe':
        toe_f = fa + B['foot'] - B['heel']
        return (toe_f - fwd[0] * (B['foot'] - B['heel']) - down[0] * B['ankle'],
                -fwd[1] * (B['foot'] - B['heel']) - down[1] * B['ankle'])
    heel_f = fa - B['heel']
    return (heel_f + fwd[0] * B['heel'] - down[0] * B['ankle'], fwd[1] * B['heel'] - down[1] * B['ankle'])


def walk(style, dist, yaw=0.0, t=0.0, energy=0.0):
    """Distance-driven walk (dist in hu). Feet are planted: the stance foot's contact point does not move in the
    world. Heel strike rolls on the heel, push-off on the toe. No vertical bob (rhythmic vertical bouncing
    looks terrible); the hip height is constant, the sway is the arms and a small lean.
    energy -1..1: -1 a tired walk (short steps, feet barely lifted, the trunk and head hang, the arms hardly swing),
    +1 a hurry (long steps, leaning in, elbows bent and pumping); 0 is the plain walk. Ease it over a second."""
    B = style['build']
    legLen = B['thigh'] + B['shin']
    e = clamp(energy, -1, 1)
    up, dn = max(e, 0.0), max(-e, 0.0)
    L = STEP * legLen * (1 + .16 * up - .3 * dn)                     # step length
    drop = (DROP + .008 * up + .012 * dn) * legLen   # a constant hip height (no bob), knees nearly straight mid-stance
    c0 = dist / (2 * L)
    p = pose(lean=4 + 5 * up + 8 * dn, drop=drop, yaw=yaw)
    if e:
        p['nod'] = 16 * dn - 3 * up
    p['_contact'], p['_stride'] = {}, 2 * L
    for nm, off in (('R', 0.0), ('L', .5)):
        c = (c0 + off) % 1.0
        if c < .5:                        # stance: the flat ankle moves back at the body's speed
            fa = L / 2 - 2 * L * c
            if c < .07:                   # heel strike: rolls about the heel from toes-up to flat
                pitch, piv = lerp(14, 0, smooth(c / .07)), 'heel'
            elif c > .34 - .09 * up:      # push-off: the heel rises, pivoting on the toe (sooner in a hurry)
                pitch, piv = lerp(0, -32, smooth((c - (.34 - .09 * up)) / (.16 + .09 * up))), 'toe'
            else:
                pitch, piv = 0.0, 'flat'
            lift = 0.0
        else:                             # swing: forward with an ease, a lift, the toe up for the strike
            u = (c - .5) / .5
            fa = -L / 2 + L * smooth(u)
            pitch, piv = lerp(-32, 14, smooth(clamp(u * 1.3))), 'swing'
            lift = (.09 - .012 * up - .05 * dn) * legLen * math.sin(math.pi * u) ** 1.2
        if piv == 'swing':                # from where push-off left the ankle to where the heel strikes
            a0 = _ankle(B, -L / 2, -32, 'toe')
            a1 = _ankle(B, L / 2, 14, 'heel')
            uu = smooth(u)
            af, ay = lerp(a0[0], a1[0], uu), lerp(a0[1], a1[1], uu) - lift
        else:
            af, ay = _ankle(B, fa, pitch, piv)
        heel_f = fa - B['heel']
        toe_f = fa + B['foot'] - B['heel']
        p['foot' + nm] = (af, ay, pitch)
        p['_contact'][nm] = (piv, heel_f if piv in ('heel', 'flat') else toe_f)
        # arms swing opposite the legs, about the shoulder (an arc), elbows bend more going forward
        sw = math.cos(2 * math.pi * c)    # +1 when this leg is at the front of its stance
        p['arm' + ('L' if nm == 'R' else 'R')] = dict(flex=(18 + 12 * up - 11 * dn) * sw - 3 * dn, abd=7,
                                                       elbow=18 + 52 * up - 8 * dn + 14 * max(0, sw))
    return p


# ------------------------------------------------------------------------------------------- the run
RUN_STEP = .95       # a running step (one foot's landing to the other's), as a fraction of the leg
RUN_STANCE = .34     # the share of the cycle a foot is on the ground: under one half, so both feet are in the air between
RUN_DROP = .07       # the hip rides this much lower than a straight leg, and stays there (no vertical bob)
RUN_LEAN = 16.0      # the trunk leans into the run, degrees


def _run_foot(B, c, L):
    """One foot of the run at its own phase c (0 = landing): ((ankle f, ankle y), pitch or None in the air, pivot)."""
    legLen = B['thigh'] + B['shin']
    a = RUN_STANCE * L                    # the flat ankle lands this far ahead of the hip and leaves this far behind
    if c < RUN_STANCE:                    # on the ground: the foot stays where it landed, the body passes over it
        fa = a - 2 * L * c
        u = c / RUN_STANCE
        if u < .16:                       # lands nearly flat, a little on the heel
            pitch, piv = lerp(7, 0, smooth(u / .16)), 'heel'
        elif u > .52:                     # pushes off the toe
            pitch, piv = lerp(0, -38, smooth((u - .52) / .48)), 'toe'
        else:
            pitch, piv = 0.0, 'flat'
        return _ankle(B, fa, pitch, piv), pitch, piv, fa
    u = (c - RUN_STANCE) / (1 - RUN_STANCE)
    a0 = _ankle(B, -a, -38, 'toe')
    a1 = _ankle(B, a, 7, 'heel')
    # in the air: the foot follows through behind and the heel kicks up, the knee drives forward, and the foot comes
    # down already moving back at the ground's speed, so it lands without a skid. One smooth curve through six
    # points (a spline), entered and left at the speed the planted foot has.
    v = 2 * L * (1 - RUN_STANCE) * .2
    keys = [(a0[0] + v, a0[1]), a0,
            (-a - .10 * legLen, a0[1] - .15 * legLen), (-.05 * legLen, a1[1] - .36 * legLen),
            (.20 * legLen, a1[1] - .30 * legLen), (a + .10 * legLen, a1[1] - .11 * legLen),
            a1, (a1[0] - v, a1[1])]
    i = min(int(u * 5), 4)
    w = u * 5 - i
    p0, p1, p2, p3 = keys[i], keys[i + 1], keys[i + 2], keys[i + 3]
    cr = lambda k: .5 * (2 * p1[k] + (p2[k] - p0[k]) * w + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * w * w
                         + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * w ** 3)
    return (cr(0), min(cr(1), -B['ankle'] * 1.02)), None, 'swing', None


def _shin_angle(B, hipY, ankle):
    """the shin's angle (hip flex minus knee bend) for an ankle at (f, y) under a hip at height hipY"""
    flex, knee = ik2((0.0, 0.0, hipY), (ankle[0], 0, ankle[1]), B['thigh'], B['shin'], +1)
    return flex - knee


def run(style, dist, yaw=0.0, t=0.0, speed=1.0):
    """Distance-driven run (dist in hu). The foot on the ground is planted (its contact point does not move in the
    world), both feet are off the ground between steps, and the hip height is constant: the flight shows in the
    legs, never as a bounce of the head. The trunk leans in, bent arms pump opposite the legs.
    speed 0.8..1.25 shortens or lengthens the step (a jog to a sprint)."""
    B = style['build']
    legLen = B['thigh'] + B['shin']
    L = RUN_STEP * legLen * clamp(speed, .8, 1.25)
    drop = (RUN_DROP + .14 * max(clamp(speed, .8, 1.25) - 1, 0.0)) * legLen     # a longer step needs a lower hip to reach
    hipY = -(B['ankle'] + legLen) + drop
    c0 = dist / (2 * L)
    p = pose(lean=RUN_LEAN, drop=drop, yaw=yaw, nod=-6)
    p['_contact'], p['_stride'] = {}, 2 * L
    lo, hi = LIMITS['ankle']
    # the ankle's own angle where the foot leaves the ground and where it lands: the swing eases between the two
    rel0 = -38 - _shin_angle(B, hipY, _run_foot(B, RUN_STANCE - 1e-9, L)[0])
    rel1 = 7 - _shin_angle(B, hipY, _run_foot(B, 0.0, L)[0])
    for nm, off in (('R', 0.0), ('L', .5)):
        c = (c0 + off) % 1.0
        (af, ay), pitch, piv, fa = _run_foot(B, c, L)
        if piv == 'swing':
            u = (c - RUN_STANCE) / (1 - RUN_STANCE)
            rel = clamp(lerp(rel0, rel1, smooth(u)), lo + 1, hi - 1)
            pitch = _shin_angle(B, hipY, (af, ay)) + rel
            p['_contact'][nm] = ('swing', None)
        else:
            p['_contact'][nm] = (piv, fa - B['heel'] if piv in ('heel', 'flat') else fa + B['foot'] - B['heel'])
        p['foot' + nm] = (af, ay, pitch)
        # the arm opposite this leg is forward while the leg is forward: elbows bent near a right angle, the hand
        # comes up to the chest in front and passes the hip behind
        sw = math.cos(2 * math.pi * (c - RUN_STANCE * .25))
        p['arm' + ('L' if nm == 'R' else 'R')] = dict(flex=-10 + 27 * sw, abd=9, elbow=94 + 8 * sw, twist=10)
    return p


def gait_report(fn=None, names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=96, tol=2.5e-3, lift=6e-3, **kw):
    """Problems of a distance-driven cycle (walk or run) as a list of strings, empty when it is sound: a foot on
    the ground whose contact point moves in the world or leaves the ground line, a foot in the air below the ground,
    a joint asked past its limit, a leg stretched past its reach, a hip that changes height, a cycle that does not
    close (the pose one stride later is not the same pose). tol and lift are in hu: under a quarter and half a
    pixel on a person 600 px tall (the legs' 3 degree spread alone moves a foot that much)."""
    fn = fn or walk
    bad = []
    for n in names:
        st = STYLES[n]
        B = st['build']
        stride = fn(st, 0.0, **kw)['_stride']
        held, hips = {}, []
        for i in range(steps * 2 + 1):
            d = stride * i / steps
            log = Log()
            p = fn(st, d, **kw)
            r = Rig(st, p, 1.0, log)
            hips.append(r.J['hipR'][2])
            if log.clamped:
                bad.append(f'{n} {fn.__name__} at {i}/{steps}: joint past its limit {log.clamped[0]}')
            if log.gaps:
                bad.append(f'{n} {fn.__name__} at {i}/{steps}: leg cannot reach its foot {log.gaps[0]}')
            for nm in 'RL':
                piv = p['_contact'][nm][0]
                heel, toe = r.J['heel' + nm], r.J['toe' + nm]
                if piv == 'swing':
                    held.pop(nm, None)
                    if max(heel[2], toe[2]) > lift:
                        bad.append(f'{n} {fn.__name__} at {i}/{steps}: foot {nm} in the air goes {max(heel[2], toe[2]):.3f} hu under the ground')
                    continue
                pts = {'heel': [heel], 'toe': [toe], 'flat': [heel, toe]}[piv]
                for q in pts:
                    if abs(q[2]) > lift:
                        bad.append(f'{n} {fn.__name__} at {i}/{steps}: foot {nm} on its {piv} is {q[2]:.4f} hu off the ground')
                key = d + pts[0][0]
                prev = held.get(nm)
                if prev and prev[0] == piv and abs(prev[1] - key) > tol:
                    bad.append(f'{n} {fn.__name__} at {i}/{steps}: foot {nm} slides {abs(prev[1] - key):.4f} hu on its {piv}')
                # a change of pivot (heel to flat to toe) keeps the flat foot where it is
                if prev and prev[0] != piv and 'flat' in (prev[0], piv):
                    here = d + (heel[0] if 'heel' in (prev[0], piv) else toe[0])
                    there = prev[2] if 'heel' in (prev[0], piv) else prev[3]
                    if abs(here - there) > tol:
                        bad.append(f'{n} {fn.__name__} at {i}/{steps}: foot {nm} jumps {abs(here - there):.4f} hu from {prev[0]} to {piv}')
                held[nm] = (piv, key, d + heel[0], d + toe[0])
            if i == 0:
                first = r.J
            if i == steps:
                gap = max(abs(a - b) for kk in first if kk[:5] != 'angle' and kk[:5] != 'pitch' for a, b in zip(first[kk], r.J[kk]))
                if gap > 1e-6:
                    bad.append(f'{n} {fn.__name__}: the cycle does not close ({gap:.5f} hu after one stride)')
        if max(hips) - min(hips) > 1e-9:
            bad.append(f'{n} {fn.__name__}: the hip bobs {max(hips) - min(hips):.4f} hu')
    return bad


def gait_sheet(path, names=('pop-sam', 'pop-max', 'pop-iris'), yaws=(0, 35, 90), phases=12, fn=None, **kw):
    """the run review sheet (or the walk's, fn=walk): twelve phases of one stride on a ground line, from the side,
    three-quarter and the front, on three builds, each with a contact shadow; a dot marks a foot that is planted.
    Prints the gait check's findings and returns their count."""
    fn = fn or run
    cw, ch, lw = 152, 250, 80
    rows = [(n, y) for n in names for y in yaws]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * phases, 24 + ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for i, (n, y) in enumerate(rows):
        st = STYLES[n]
        B = st['build']
        H = 172 * height_of(n) / height_of('pop')
        stride = fn(st, 0.0, **kw)['_stride']
        gy = 24 + i * ch + ch - 28
        c.set_source_rgb(.72, .7, .64); c.set_line_width(2); c.move_to(lw, gy + 1); c.line_to(lw + cw * phases, gy + 1); c.stroke()
        for j in range(phases):
            x0 = lw + j * cw
            p = fn(st, stride * j / phases, **kw)
            c.save(); c.rectangle(x0, 24 + i * ch, cw, ch); c.clip()
            c.save(); c.translate(x0 + cw / 2, gy + 2); c.scale(H * .2, H * .028)
            c.set_source_rgba(0, 0, 0, .16); c.arc(0, 0, 1, 0, 2 * math.pi); c.fill(); c.restore()
            r = person(c, x0 + cw / 2, gy, H, n, p, yaw=y, expr='determined' if 'determined' in EXPR else 'neutral')
            for nm in 'RL':
                piv = p['_contact'][nm][0]
                if piv != 'swing':
                    q = r.screen(('toe' if piv == 'toe' else 'heel') + nm)
                    c.set_source_rgb(.85, .25, .2); c.arc(q[0], gy + 9, 3, 0, 2 * math.pi); c.fill()
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.move_to(6, 24 + i * ch + ch / 2); c.show_text(f'{n[4:] or n}')
        c.move_to(6, 24 + i * ch + ch / 2 + 16); c.show_text(f'yaw {y}')
    for j in range(phases):
        c.set_source_rgb(.1, .1, .12); c.move_to(lw + j * cw + 6, 16); c.show_text(f'{j}/{phases}')
    s.write_to_png(path)
    bad = gait_report(fn, **kw)
    for b in bad[:12]:
        print('GAIT CHECK', b)
    return len(bad)


# ------------------------------------------------------------------------------------------- one jump
JUMP = (.24, .36, .72, .86)      # when the crouch ends, the feet leave, the feet land, the landing is absorbed (0..1)


def jump(style, u, height=.9, yaw=0.0, reach=0.0):
    """One jump on the spot as a pose, u = 0..1 over about 1.1 s (never looped): the crouch that gathers it (the
    arms go back), the push through the toes, one arc in the air with the knees a little tucked, a landing on the
    toes that the knees absorb, and back to standing. height is the top of the arc in hu. person() lifts the body
    by the pose's '_lift' itself, so the film keeps drawing the person on the same ground point (and a contact
    shadow there, smaller while rig.lift is large). The feet are on the ground until JUMP[1] and from JUMP[2]."""
    B = style['build']
    L = B['thigh'] + B['shin']
    t1, t2, t3, t4 = JUMP
    u = clamp(u)
    D = .15 * L                                          # how deep the crouch goes
    toe_pitch = -34.0
    rise = -_ankle(B, 0.0, toe_pitch, 'toe')[1] - B['ankle']     # how much standing on the toes lifts the ankle
    base = .02 * L                                       # standing with the knees just off straight
    ext = rise - base                                    # on the toes: the hip goes up by what the ankles do
    f0 = B['heel'] - B['foot'] * .28                     # the feet under the hips
    if u < t1:                                           # gather: down, leaning in, arms back
        w = smooth(u / t1)
        drop, pitch, lift, lean, arm, elbow, tuck = base + D * w, 0.0, 0.0, 26 * w, lerp(4, -42, w), lerp(12, 30, w), 0.0
    elif u < t2:                                         # push: the legs straighten, the heels rise, arms swing up
        w = ((u - t1) / (t2 - t1)) ** 2          # speeding up to the take-off: the body leaves at the arc's own speed
        pitch = toe_pitch * smooth(clamp(w * 1.4 - .4))
        drop, lift, lean = lerp(base + D, base, w) + _ankle(B, 0.0, pitch, 'toe' if pitch else 'flat')[1] + B['ankle'], 0.0, lerp(26, 4, w)
        arm, elbow, tuck = lerp(-42, 150, w), lerp(30, 14, w), 0.0
    elif u < t3:                                         # the air: one arc
        w = (u - t2) / (t3 - t2)
        drop, pitch, lift, lean = -ext, toe_pitch, height * 4 * w * (1 - w), lerp(4, 8, smooth(w))
        arm, elbow, tuck = lerp(150, 60, smooth(w)), lerp(14, 40, smooth(w)), .16 * L * math.sin(math.pi * w) ** 1.5
    elif u < t4:                                         # landing: toes first, the knees take it
        w = 1 - (1 - (u - t3) / (t4 - t3)) ** 2  # arriving at the arc's speed, slowing into the crouch
        pitch = toe_pitch * (1 - smooth(clamp(w * 1.6)))
        drop, lift, lean = lerp(base, base + D * .8, w) + _ankle(B, 0.0, pitch, 'toe' if pitch else 'flat')[1] + B['ankle'], 0.0, lerp(8, 22, w)
        arm, elbow, tuck = lerp(60, 20, w), lerp(40, 30, w), 0.0
    else:                                                # and up again
        w = smooth((u - t4) / (1 - t4))
        drop, pitch, lift, lean = base + D * .8 * (1 - w), 0.0, 0.0, 22 * (1 - w)
        arm, elbow, tuck = lerp(20, 4, w), lerp(30, 12, w), 0.0
    # the arms are one slower curve across the phases: back in the crouch, up through the push and the first of the
    # air, down again by the landing (swung inside the push alone they moved faster than an arm can)
    keys = ((0, 4), (t1 - .07, -38), (t2 + .17, 115), (t3, 50), (t4, 18), (1, 4))
    for (ua, va), (ub, vb) in zip(keys, keys[1:]):
        if ua <= u <= ub:
            arm = lerp(va, vb, smooth((u - ua) / (ub - ua)))
    p = pose(lean=lean, drop=drop, yaw=yaw)
    p['_lift'] = lift
    p['_contact'] = {}
    for nm, df in (('R', 0.0), ('L', -.07 * B['foot'])):
        af, ay = _ankle(B, f0 + df, pitch, 'toe' if pitch else 'flat')
        p['foot' + nm] = (af, ay - tuck, pitch)
        p['_contact'][nm] = ('swing' if lift > 0 else 'toe' if pitch else 'flat', None)
        # the arms swing clear of the trunk on their way past it: left to the rig's own clearance, a broad build's
        # arm opened and shut again in a few frames
        p['arm' + nm] = dict(flex=arm + (3 if nm == 'L' else 0), abd=16 + 24 * math.exp(-((arm - 30) / 34) ** 2), elbow=elbow)
    return p


def jump_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=220, **kw):
    """Problems of the jump as strings (empty when sound): a joint past its limit, a leg past its reach, a foot off
    the ground while the body is on it, any joint that moves in a jerk (its speed up by half and more from one of 220
    steps to the next: a pop, a snap, a body that stops before it takes off), a jump that does not start and end standing."""
    bad = []
    for n in names:
        st = STYLES[n]
        prev = None
        for i in range(steps + 1):
            p = jump(st, i / steps, **kw)
            log = Log()
            r = Rig(st, p, 1.0, log)
            if log.clamped or log.gaps:
                bad.append(f'{n} jump at {i}/{steps}: {(log.clamped + log.gaps)[0]}')
            J = {kk: (v[0], v[1], v[2] - p['_lift']) for kk, v in r.J.items() if kk[:5] not in ('angle', 'pitch')}
            for nm in 'RL':
                low = max(r.J['heel' + nm][2], r.J['toe' + nm][2])
                if p['_lift'] == 0 and abs(low) > 6e-3:
                    bad.append(f'{n} jump at {i}/{steps}: foot {nm} is {low:.4f} hu from the ground')
            if prev:
                d = max(v_len(v_add(J[kk], v_scale(prev[kk], -1))) for kk in J)
                if d > 1.5 * was + .006 * stature(st):
                    bad.append(f'{n} jump at {i}/{steps}: a joint jerks ({was:.3f} then {d:.3f} hu in one step)')
                was = d
            else:
                was = 0.0
            prev = J
            if i in (0, steps) and (abs(p['lean']) > 1e-6 or abs(p['drop']) > .021 * (st['build']['thigh'] + st['build']['shin'])):
                bad.append(f'{n} jump: does not {"start" if i == 0 else "end"} standing')
    return bad


def turn_step(style, u, a=0.0, b=90.0):
    """Turning on the spot from yaw a to yaw b with two small steps, u = 0..1 over 0.6 s or more: the body pivots on
    one planted foot while the other lifts and comes round, then on that one while the first follows, so no foot
    slides sideways under a body that spins like a sign. Returns a pose; draw it with yaw=p['_yaw'] (person() moves
    the body by the pose's '_shift' so the planted foot stays where it is). The person ends a little to the side of
    where they began, as a real turn does: p['_shift'] at u = 1 says how far (hu)."""
    B = style['build']
    L = B['thigh'] + B['shin']
    u = clamp(u)
    first = 'L' if b >= a else 'R'                 # the pivot foot of the first half
    mid = (a + b) / 2
    half = 0 if u < .5 else 1
    w = smooth(u * 2 - half)
    yaw = lerp(a, mid, w) if half == 0 else lerp(mid, b, w)
    drop = .02 * L
    p = pose(drop=drop, lean=2 * math.sin(math.pi * u))
    other = 'R' if first == 'L' else 'L'
    piv = first if half == 0 else other
    flat = (B['heel'] - B['foot'] * .3, -B['ankle'], 0.0)
    # where a planted foot's ankle is under the body (f, s), from the rig itself; its screen x is
    # f cos(yaw) - s sin(yaw), and holding it still means moving the body by what that changes
    r0 = Rig(style, pose(drop=drop, footR=flat, footL=flat), 1.0)
    g = lambda nm, th: r0.J['ankle' + nm][0] * math.cos(rad(th)) - r0.J['ankle' + nm][1] * math.sin(rad(th))
    shift = g(first, a) - g(first, mid if half else yaw)
    if half:
        shift += g(other, mid) - g(other, yaw)
    p['_shift'], p['_yaw'], p['_contact'] = shift, yaw, {}
    for nm in 'RL':
        if nm == piv:
            p['foot' + nm] = flat
            p['_contact'][nm] = ('flat', None)
        else:                                       # the free foot: lifted a little, toes down, set down again
            h = math.sin(math.pi * w) ** 1.2
            p['foot' + nm] = (B['heel'] - B['foot'] * .3, -B['ankle'] - (.3 * B['foot'] + .03 * L) * h, -14 * h)
            p['_contact'][nm] = ('swing' if 0 < w < 1 else 'flat', None)
    return p


def turnstep_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), turns=((0, 90), (90, 0), (0, 180), (90, -90)), steps=80):
    """Problems of the turn on the spot as strings (empty when sound): a planted foot that moves on the screen, a
    foot under the ground, a joint past its limit, a yaw that jumps."""
    bad = []
    for n in names:
        st = STYLES[n]
        for a, b in turns:
            held, py = None, None
            for i in range(steps + 1):
                p = turn_step(st, i / steps, a, b)
                log = Log()
                q = dict(p); q['yaw'] = p['_yaw']; q['x'] = p['_shift']
                r = Rig(st, q, 1.0, log)
                if log.clamped or log.gaps:
                    bad.append(f'{n} turn {a} to {b} at {i}/{steps}: {(log.clamped + log.gaps)[0]}')
                if py is not None and abs(p['_yaw'] - py) > 3.2 * abs(b - a) / steps:
                    bad.append(f'{n} turn {a} to {b} at {i}/{steps}: the yaw jumps {p["_yaw"] - py:.1f} degrees')
                py = p['_yaw']
                for nm in 'RL':
                    if max(r.J['heel' + nm][2], r.J['toe' + nm][2]) > 6e-3:
                        bad.append(f'{n} turn {a} to {b} at {i}/{steps}: foot {nm} is under the ground')
                piv = [nm for nm in 'RL' if p['_contact'][nm][0] == 'flat']
                if len(piv) == 1:
                    x = r.proj(r.J['ankle' + piv[0]])[0]
                    if held and held[0] == piv[0] and abs(x - held[1]) > 2.5e-3:
                        bad.append(f'{n} turn {a} to {b} at {i}/{steps}: the planted foot {piv[0]} slides {x - held[1]:.4f} hu')
                    held = (piv[0], x)
                else:
                    held = None
    return bad


def sit_down(style, u, pose_to='sit-chair'):
    """Sitting down as a pose, u = 0 (standing) to 1 (seated), over 0.7 s or more; standing up is the same run
    backward (1 - u). The feet stay planted where the person stood: the trunk leans forward, the hips go back and
    down to the seat, and the trunk comes up again. person() moves the body back by the pose's '_fwd' itself, so
    the film keeps one ground point (the standing one) from start to end and goes on drawing sit_down(st, 1.0) while
    the person sits. The seat is behind that point: seat_x(build, x, height, yaw) and seat_y(build, y, height)."""
    B = style['build']
    L = B['thigh'] + B['shin']
    u = clamp(u)
    w = smooth(u)
    end = named(pose_to, style)
    back = B['thigh'] * .96                                # how far the hips end up behind the standing point
    stand = pose(drop=.02 * L)
    p = blend(stand, {kk: v for kk, v in end.items() if kk[:4] != 'foot'}, w)
    for kk in ('handR', 'handL'):
        if end.get(kk) is not None:
            p[kk] = hand_shape((None, end[kk], w))
    # the hips come down a little ahead of going back, on one curve; the lean peaks in the middle (the head stays
    # over the feet while the weight is on them)
    p['drop'] = lerp(.02 * L, end['drop'], smooth(clamp(u * 1.08)))
    p['lean'] = end['lean'] * w + 30 * math.sin(math.pi * u) ** 1.3
    p['_fwd'] = -back * w
    p['_contact'] = {}
    for nm in 'RL':
        f_end = end['foot' + nm][0]
        p['foot' + nm] = (f_end - back * (1 - w), -B['ankle'], 0.0)     # the same spot on the floor all the way
        p['_contact'][nm] = ('flat', None)
    return p


def seat_x(build, x, height, yaw=0.0):
    """the screen x of the middle of the seat for sit_down(): behind the point the person stood on, by the hips'
    travel (use with seat_y for its top)"""
    st = STYLES[build] if isinstance(build, str) else build
    return x - st['build']['thigh'] * .96 * math.cos(rad(yaw)) * height / stature(st)


def sit_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=80):
    """Problems of sitting down as strings (empty when sound): a foot that moves on the floor or leaves it, a joint
    past its limit, a leg past its reach, an end that is not the seated pose."""
    bad = []
    for n in names:
        st = STYLES[n]
        first = None
        for i in range(steps + 1):
            p = sit_down(st, i / steps)
            log = Log()
            r = Rig(st, p, 1.0, log)
            if log.clamped or log.gaps:
                bad.append(f'{n} sit at {i}/{steps}: {(log.clamped + log.gaps)[0]}')
            spots = [(r.J[q + nm][0] + p['_fwd'], r.J[q + nm][2]) for nm in 'RL' for q in ('heel', 'toe')]
            first = first or spots
            for (x, y), (x0, y0) in zip(spots, first):
                if abs(x - x0) > 4e-3 or abs(y) > 6e-3:      # under half a pixel on a person 600 px tall
                    bad.append(f'{n} sit at {i}/{steps}: a foot moves {x - x0:.4f} hu or is {y:.4f} hu off the floor')
                    break
        end, want = Rig(st, sit_down(st, 1.0), 1.0), Rig(st, named('sit-chair', st), 1.0)
        gap = max(abs(a - b) for kk in want.J if kk[:5] not in ('angle', 'pitch') for a, b in zip(end.J[kk], want.J[kk]))
        if gap > 1e-6:
            bad.append(f'{n} sit: ends {gap:.4f} hu away from the seated pose')
    return bad


def with_arms(p, name, style, yaw=90.0, sides='RL'):
    """A moving pose (walk, run, stairs, turn_step, sit_down) with the arms and hands of a named pose: walking while
    carrying a box ('carry'), on the phone ('phone-ear', 'phone-look'), pointing the way. sides='R' takes one arm
    and leaves the other swinging. The legs, the lean and the distance stay the gait's own."""
    q = named(name, style, yaw=yaw)
    out = dict(p)
    for nm in sides:
        for key in ('arm', 'hand', 'reach'):
            out[key + nm] = copy.deepcopy(q[key + nm])
    return out


def drive(style, press=0.0, steer=0.0, brake=0.0):
    """A driver as a pose from the numbers that drive the car: press 0..1 the right foot on the accelerator, brake
    0..1 the same foot on the other pedal (the film draws that pedal from sole() too), steer -90..90 degrees the
    wheel turned (+ to the driver's right: the right hand goes down the rim, the left one up). Both hands grip the
    rim at ten and two and turn WITH it; the wheel itself comes from the pose, wheel_of(rig), so hands and rim
    cannot come apart. Seated like 'sit-chair' (seat_y gives the seat), leaning back a little."""
    B = style['build']
    p = named('sit-chair', style)
    L = B['thigh'] + B['shin']
    arm = B['upper'] + B['fore']
    hipY = -(B['ankle'] + L) + p['drop']
    lean = -8.0
    sh = lean_rot((0.0, 0.0, hipY - B['torso']), (0.0, 0.0, hipY), lean)
    cf, cy, r, tilt = sh[0] + arm * .7, sh[2] + B['torso'] * .3, B['torso'] * .3, 24.0
    p['lean'] = lean
    for nm, at in (('R', 60.0), ('L', -60.0)):
        up = r * math.cos(rad(at + clamp(steer, -90, 90)))      # how far up the rim's slope this hand is
        p['reach' + nm] = (cf - up * math.sin(rad(tilt)), cy - up * math.cos(rad(tilt)))
        p['arm' + nm] = dict(abd=10)
        p['hand' + nm] = 'grip'
    aim = {nm: p['reach' + nm] for nm in 'RL'}
    for _ in range(3):          # it is the palm that belongs on the rim, not the wrist: aim the wrist short by the hand
        r0 = Rig(style, p, 1.0)
        for nm in 'RL':
            h, w = r0.J['hand' + nm], r0.J['wrist' + nm]
            p['reach' + nm] = (aim[nm][0] - (h[0] - w[0]), aim[nm][1] - (h[2] - w[2]))
    p['footR'] = pedal_foot(style, max(clamp(press), clamp(brake)))
    p['_wheel'] = (cf, cy, r, tilt, tuple(r * math.cos(rad(at + clamp(steer, -90, 90))) for at in (60.0, -60.0)))
    return p


def wheel_of(rig):
    """the steering wheel of a drive() pose on the screen, placed FROM the two hands that hold it:
    (x, y, radius, (top x, top y), (bottom x, bottom y)): the hub, the rim's radius in px, and the two ends of the
    rim as a side view shows it (a slanted line through both grips); the column runs on from the hub away from
    the driver. (A broad build's arms stand off its trunk and reach a little short of where the pose aimed: the
    wheel follows the hands, never the other way round.)"""
    cf, cy, r, tilt, ups = rig.p['_wheel']
    th = rad(rig.p['yaw'])
    ux, uy = -math.sin(rad(tilt)) * math.cos(th), -math.cos(rad(tilt))         # up the rim's slope, on the screen
    a, b = rig.screen('handR'), rig.screen('handL')         # the palms: the rim runs through the grips
    k = rig.k
    # with the hands apart on the rim, the rim's slope is the line through them (eased in from the pose's own tilt,
    # which holds while the hands are level with each other)
    dx, dy = (a[0] - b[0]) * (1 if ups[0] >= ups[1] else -1), (a[1] - b[1]) * (1 if ups[0] >= ups[1] else -1)
    sep = math.hypot(dx, dy)
    w = smooth(sep / max(r * k * .5, 1e-6))
    if sep > 1e-6:
        ux, uy = lerp(ux, dx / sep, w), lerp(uy, dy / sep, w)
    n = math.hypot(ux, uy) or 1.0
    ux, uy = ux / n, uy / n
    hx = (a[0] + b[0]) / 2 - ux * (ups[0] + ups[1]) / 2 * k
    hy = (a[1] + b[1]) / 2 - uy * (ups[0] + ups[1]) / 2 * k
    return (hx, hy, r * k, (hx + ux * r * k, hy + uy * r * k), (hx - ux * r * k, hy - uy * r * k))


def drive_report(names=None, n=9):
    """Problems of the driver as strings (empty when sound): over every press and steer, a joint past its limit, an
    arm that cannot reach the rim or a leg its pedal, a hand that is not on the rim."""
    bad = []
    for nme in names or CAST_ORDER + ['classic', 'chunky', 'graphic', 'cute']:
        st = STYLES[nme]
        for i in range(n):
            for j in range(n):
                press, steer = i / (n - 1), -90 + 180 * j / (n - 1)
                log = Log()
                p = drive(st, press, steer)
                r = Rig(st, p, 1.0, log)
                if log.clamped or log.gaps:
                    bad.append(f'{nme} drive press {press:.2f} steer {steer:.0f}: {(log.clamped + log.gaps)[0]}')
                hx, hy, rr, top, bot = wheel_of(r)
                for nm in 'RL':
                    w = r.screen('hand' + nm)
                    ax, ay = (top[0] - bot[0]) / (2 * rr), (top[1] - bot[1]) / (2 * rr)
                    off = abs((w[0] - hx) * ay - (w[1] - hy) * ax)
                    along = abs((w[0] - hx) * ax + (w[1] - hy) * ay)
                    if off > .06 or along > rr * 1.12:
                        bad.append(f'{nme} drive press {press:.2f} steer {steer:.0f}: hand {nm} is {max(off, along - rr):.3f} hu off the rim')
    return bad


STAIR = (.56, .15, .025, 38.0)     # a foot is planted this share of the cycle; the hip's drop in rises and in leg lengths; the push-off's pitch


def stairs(style, dist, tread=None, rise=None, yaw=0.0):
    """Climbing a flight of stairs, driven by the distance covered along the floor (dist in hu, like walk). Step k's
    top is (k + 1) rises high and spans dist k to k + 1 treads; every foot lands flat in the middle of a step, two
    steps above where it left, and stays there until it pushes off its toe. The body rides the flight's slope at a
    steady height above it (person() lifts it by the pose's '_lift': the film draws the person at the foot of the
    stairs moved by dist only). tread and rise in hu: by default a little more than the shoe, and 0.6 of that."""
    B = style['build']
    L = B['thigh'] + B['shin']
    tread = tread or B['foot'] * 1.12
    rise = rise or tread * .6
    slope = rise / tread
    c0 = dist / (2 * tread)
    drop = rise * STAIR[1] + STAIR[2] * L
    p = pose(lean=9, drop=drop, yaw=yaw)
    p['_lift'] = (dist / tread + .5) * rise
    p['_contact'], p['_stride'], p['_stairs'] = {}, 2 * tread, (tread, rise)
    ST = STAIR[0]                                        # the share of the cycle a foot is planted
    mid = B['heel'] - B['foot'] * .5                     # the ankle of a foot centred on its step
    for nm, off in (('R', 0.0), ('L', .5)):
        c = (c0 + off + (ST - .5) / 2) % 1.0
        if c < ST:                                       # planted: the body climbs past it
            dx = (ST / 2 - c) * 2 * tread                # the step's middle, ahead of (+) or behind the body
            w = clamp((c - ST * .5) / (ST * .5))
            pitch = -STAIR[3] * smooth(w)
            af, ay = _ankle(B, dx + mid, pitch, 'toe' if w > 0 else 'flat')
            p['foot' + nm] = (af, ay - dx * slope, pitch)
            p['_contact'][nm] = ('toe' if w > 0 else 'flat', None)
        else:                                            # in the air: up and over the step between
            w = (c - ST) / (1 - ST)
            a0 = _ankle(B, -ST * tread + mid, -STAIR[3], 'toe')
            a0 = (a0[0], a0[1] + ST * tread * slope)
            a1 = (ST * tread + mid, -B['ankle'] - ST * tread * slope)
            # up first, then forward: the toe leaves close under the next step's edge and has to clear it
            wf, wy = smooth(clamp((w - .22) / .78)), smooth(clamp(w / .72))
            clear = (rise * .7 + .04 * L) * math.sin(math.pi * w) ** .8
            # the path is laid in the world (the body moves on under it meanwhile), so "up first" is true on screen
            adv = (1 - ST) * 2 * tread * w
            af = lerp(a0[0], a1[0] + (1 - ST) * 2 * tread, wf) - adv
            ay = lerp(a0[1], a1[1] - (1 - ST) * 2 * rise, wy) - clear + adv * slope
            # the ankle's own angle eases from the push-off's to the landing's (a foot held level on a folded shin
            # asked the ankle for more than it has)
            hipY = -(B['ankle'] + L) + drop
            rel = lerp(-STAIR[3] - _shin_angle(B, hipY, a0), 0 - _shin_angle(B, hipY, a1), smooth(w))
            rel = clamp(rel, LIMITS['ankle'][0] + 1, LIMITS['ankle'][1] - 1)
            p['foot' + nm] = (af, ay, _shin_angle(B, hipY, (af, ay)) + rel)
            p['_contact'][nm] = ('swing', None)
        sw = math.cos(2 * math.pi * (c - ST * .5))
        p['arm' + ('L' if nm == 'R' else 'R')] = dict(flex=16 * sw, abd=7, elbow=24 + 14 * max(0, sw))
    return p


def stairs_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=96, **kw):
    """Problems of the stair climb as strings (empty when sound): a planted foot that moves in the world or is not
    on its step's top, a foot in the air that passes through a step, a joint past its limit, a leg past its reach,
    a cycle that does not close."""
    bad = []
    for n in names:
        st = STYLES[n]
        p0 = stairs(st, 0.0, **kw)
        tread, rise = p0['_stairs']
        held, first = {}, None
        for i in range(steps * 2 + 1):
            d = 2 * tread * i / steps
            p = stairs(st, d, **kw)
            log = Log()
            r = Rig(st, p, 1.0, log)
            if log.clamped or log.gaps:
                bad.append(f'{n} stairs at {i}/{steps}: {(log.clamped + log.gaps)[0]}')
            for nm in 'RL':
                piv = p['_contact'][nm][0]
                pts = [(d + r.J[q + nm][0], p['_lift'] - r.J[q + nm][2]) for q in ('heel', 'toe')]   # world x, height
                if piv == 'swing':
                    held.pop(nm, None)
                    for x, h in pts:
                        if h < (math.floor(x / tread) + 1) * rise - 6e-3:
                            bad.append(f'{n} stairs at {i}/{steps}: foot {nm} passes through a step')
                    continue
                on = pts if piv == 'flat' else pts[1:]
                top = (math.floor((pts[0][0] + pts[1][0]) / 2 / tread) + 1) * rise
                for x, h in on:
                    if abs(h - top) > 6e-3:
                        bad.append(f'{n} stairs at {i}/{steps}: foot {nm} is {h - top:.4f} hu off its step')
                prev = held.get(nm)
                if prev and abs(prev - pts[1][0]) > 2.5e-3:
                    bad.append(f'{n} stairs at {i}/{steps}: foot {nm} slides {abs(prev - pts[1][0]):.4f} hu')
                held[nm] = pts[1][0]
            J = {kk: v for kk, v in r.J.items() if kk[:5] not in ('angle', 'pitch')}
            if i == 0:
                first = J
            if i == steps:
                gap = max(abs(a - b) for kk in first for a, b in zip(first[kk], J[kk]))
                if gap > 1e-6:
                    bad.append(f'{n} stairs: the cycle does not close ({gap:.5f} hu)')
    return bad


def moves_sheet(path, names=('pop-sam', 'pop-iris')):
    """the review sheet of the one-off moves: a jump in twelve steps (ground line, the contact shadow shrinking
    under the arc), a climb up drawn flights of stairs, a turn on the spot (half a turn, and front to back), sitting
    down on a stool placed from the body, and the tired and the hurried walk, on two
    builds from the side. Prints the findings of the jump, stair and gait checks and returns their count."""
    cw, ch, lw, cols = 152, 300, 80, 12
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * cols, 24 + ch * len(names) * 7)
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    row = 0

    def ground(gy):
        c.set_source_rgb(.72, .7, .64); c.set_line_width(2); c.move_to(lw, gy + 1); c.line_to(lw + cw * cols, gy + 1); c.stroke()

    def shadow(x, gy, H, k=1.0):
        c.save(); c.translate(x, gy + 2); c.scale(H * .2 * k, H * .028 * k)
        c.set_source_rgba(0, 0, 0, .16); c.arc(0, 0, 1, 0, 2 * math.pi); c.fill(); c.restore()

    def label(a, b):
        c.set_source_rgb(.1, .1, .12); c.move_to(6, 24 + row * ch + ch / 2); c.show_text(a)
        c.move_to(6, 24 + row * ch + ch / 2 + 16); c.show_text(b)
    for n in names:
        st = STYLES[n]
        H = 150 * height_of(n) / height_of('pop')
        k = H / stature(st)
        gy = 24 + row * ch + ch - 26
        ground(gy)
        for j in range(cols):
            x = lw + j * cw + cw / 2
            r = Rig(st, jump(st, j / (cols - 1)), k)
            shadow(x, gy, H, 1 - .45 * clamp(jump(st, j / (cols - 1))['_lift'] / .9))
            person(c, x, gy, H, n, jump(st, j / (cols - 1)), yaw=0)
        label(n[4:] or n, 'jump')
        row += 1
        gy = 24 + row * ch + ch - 26
        p0 = stairs(st, 0.0)
        tread, rise = p0['_stairs']
        Hs = H * .9                                  # smaller, so the flight fits the row
        k = Hs / stature(st)
        for half in range(4):                        # four flights side by side: twelve moments of the climb
            x0 = lw + 50 + half * cw * 3
            c.set_source_rgb(.72, .7, .64)
            c.move_to(x0 - 40, gy); c.line_to(x0, gy)
            for q in range(9):
                c.line_to(x0 + q * tread * k, gy - (q + 1) * rise * k); c.line_to(x0 + (q + 1) * tread * k, gy - (q + 1) * rise * k)
            c.line_to(x0 + 9 * tread * k + 50, gy - 9 * rise * k); c.line_to(x0 + 9 * tread * k + 50, gy); c.close_path(); c.fill()
            for j in range(3):
                d = (.5 + half * .5 + j * 2.6) * tread
                person(c, x0 + d * k, gy, Hs, n, stairs(st, d), yaw=0)
        label(n[4:] or n, 'stairs')
        row += 1
        gy = 24 + row * ch + ch - 26
        ground(gy)
        k = H / stature(st)
        for half, (ya, yb) in enumerate(((0, 180), (90, -90))):
            for j in range(6):
                p = turn_step(st, j / 5, ya, yb)
                x = lw + (half * 6 + j) * cw + cw / 2
                shadow(x + p['_shift'] * k, gy, H)
                person(c, x, gy, H, n, p, yaw=p['_yaw'])
        label(n[4:] or n, 'turn on the spot')
        row += 1
        gy = 24 + row * ch + ch - 26
        ground(gy)
        stride = walk(st, 0.0)['_stride']
        for j in range(cols):                        # walking with the arms of a named pose, the prop from the hands
            x = lw + j * cw + cw / 2
            shadow(x, gy, H)
            what = 'carry' if j < 6 else 'phone-ear'
            r = person(c, x, gy, H, n, with_arms(walk(st, stride * (j % 6) / 6), what, st, sides='RL' if j < 6 else 'R'), yaw=0 if j % 6 < 3 else 50)
            if j < 6:
                bx, by, bw = held_between(r)
                bw = max(bw - r.k * st['build']['hand'] * .2, H * .2)
                _prop(c, bx - bw / 2, by - H * .13, bx + bw / 2, by + H * .07, (.62, .5, .4, 1), 3)
                hand_over(c, r, 'R', None)
                if bw > H * .21:
                    hand_over(c, r, 'L', None)
            else:
                gx, gy2, ga, gs = grip(r, 'R')
                c.save(); c.translate(gx, gy2); c.rotate(ga + math.pi / 2)
                _prop(c, -gs * .75, -gs * .16, gs * .75, gs * .16, (.2, .21, .28, 1), 2)
                c.restore()
                hand_over(c, r, 'R')
        label(n[4:] or n, 'walk + arms')
        row += 1
        gy = 24 + row * ch + ch - 26
        ground(gy)
        for half, yw in enumerate((0, 60)):
            for j in range(6):
                x = lw + (half * 6 + j) * cw + cw / 2 + 24
                sx_, sy_ = seat_x(n, x, H, yw), seat_y(n, gy, H, 'sit-chair')
                _prop(c, sx_ - H * .12, sy_, sx_ + H * .1, sy_ + 8, (.62, .5, .4, 1))
                _prop(c, sx_ - H * .02, sy_ + 6, sx_ + H * .02, gy, (.62, .5, .4, 1), 1)
                person(c, x, gy, H, n, sit_down(st, j / 5), yaw=yw)
        label(n[4:] or n, 'sit down')
        row += 1
        for e, nm in ((-1.0, 'tired walk'), (1.0, 'hurried walk')):
            gy = 24 + row * ch + ch - 26
            ground(gy)
            stride = walk(st, 0.0, energy=e)['_stride']
            for j in range(cols):
                x = lw + j * cw + cw / 2
                shadow(x, gy, H)
                person(c, x, gy, H, n, walk(st, stride * j / cols, energy=e), yaw=0)
            label(n[4:] or n, nm)
            row += 1
    s.write_to_png(path)
    bad = jump_report() + stairs_report() + turnstep_report() + sit_report()
    for kw in (dict(energy=-1.0), dict(energy=1.0), dict(energy=.5)):
        bad += gait_report(walk, **kw)
    for b in bad[:12]:
        print('MOVES CHECK', b)
    return len(bad)


# ================================================================ builds: bone lengths, torso, face, palette

INK = '#1D2033'


def torso(*rows):
    """(u, half breadth, half depth, forward offset): u 0 = shoulder line, 1 = hip joints, in hu."""
    return list(rows)


STYLES = {
    # a big round head, short limbs, a soft body
    'pop': dict(
        name='Pop', note='about 5.5 heads, round, soft',
        build=dict(ankle=.18, shin=1.2, thigh=1.24, hipW=.32, torso=1.58, neckBase=.06, neck=.12,
                   headRy=.5, headRx=.47, headFwd=.04, shW=.58, upper=.95, fore=.86, hand=.52,
                   heel=.17, foot=.8, shoeH=.26, shoeW=.38,
                   wThigh=.62, wKnee=.44, wAnkle=.32, wUpper=.4, wElbow=.33, wWrist=.26, wNeck=.28),
        torso=torso((-.07, .34, .28, 0), (.06, .68, .4, .02), (.34, .68, .45, .08), (.62, .64, .44, .04),
                    (.88, .72, .46, -.02), (1.06, .68, .43, -.04)),
        waist=.6, sleeve='short',
        skin_set=dict(farShade=.22, belly=.035, belt=False, handW=1.05),
        face=dict(eye='oval', eyeAz=25, eyeY=.13, eyeR=.125, brows=True, browW=.06, nose='soft', noseY=.3,
                  mouthY=.46, mouthW=.3, hair='bob', blush=True, lineW=.045, jaw=.86, hairline=.22, part=30,
                  clumps=3, clumpD=.06, sideburn=.35),
        palette=dict(skin='#E9A77F', hair='#3B2230', shirt='#138A86', trousers='#2B3159', shoe='#E2493B',
                     belt='#E8B44A', ink=INK, white='#FFFFFF', blush='#E2493B', shade='#1D2033'),
    ),
    # realistic proportions (7.5 heads), drawn flat
    'classic': dict(
        name='Classic', note='7.5 heads, realistic',
        build=dict(ankle=.22, shin=1.72, thigh=1.85, hipW=.34, torso=2.35, neckBase=.1, neck=.3,
                   headRy=.5, headRx=.4, headFwd=.05, shW=.76, upper=1.38, fore=1.2, hand=.62,
                   heel=.22, foot=1.0, shoeH=.26, shoeW=.4,
                   wThigh=.62, wKnee=.4, wAnkle=.28, wUpper=.42, wElbow=.32, wWrist=.24, wNeck=.3),
        torso=torso((-.05, .44, .3, 0), (.04, .92, .42, .03), (.3, .82, .48, .1), (.6, .66, .42, .02),
                    (.86, .7, .45, -.03), (1.05, .66, .44, -.05)),
        waist=.62, sleeve='long',
        skin_set=dict(farShade=.24, belly=.04, belt=True, handW=1.0),
        face=dict(eye='oval', eyeAz=27, eyeY=.08, eyeR=.085, brows=True, browW=.06, nose='hook', noseY=.27,
                  mouthY=.47, mouthW=.3, hair='short', blush=False, lineW=.045, jaw=.8, hairline=.4, part=-30,
                  clumps=5, clumpD=.05, volume=1.06),
        palette=dict(skin='#C9875A', hair='#2A1A2E', shirt='#3A6FD8', trousers='#22306E', shoe='#1D2033',
                     belt='#16204A', ink=INK, white='#FFFFFF', blush='#E2493B', shade='#141A3A'),
    ),
    # big head, stubby limbs: reads at phone size from far away
    'chunky': dict(
        name='Chunky', note='about 3.6 heads, stubby',
        build=dict(ankle=.16, shin=.66, thigh=.7, hipW=.25, torso=1.05, neckBase=.04, neck=.06,
                   headRy=.5, headRx=.5, headFwd=.03, shW=.45, upper=.6, fore=.55, hand=.42,
                   heel=.14, foot=.6, shoeH=.22, shoeW=.32,
                   wThigh=.45, wKnee=.35, wAnkle=.27, wUpper=.3, wElbow=.27, wWrist=.23, wNeck=.22),
        torso=torso((-.05, .3, .3, 0), (.07, .55, .4, .02), (.4, .6, .47, .06), (.7, .58, .47, .02),
                    (1.06, .52, .42, -.02)),
        waist=.66, sleeve='long',
        skin_set=dict(farShade=.22, belly=.02, belt=False, handW=1.15),
        face=dict(eye='bean', eyeAz=26, eyeY=.14, eyeR=.11, brows=True, browW=.065, nose='soft', noseY=.3,
                  mouthY=.45, mouthW=.28, hair='spiky', blush=True, lineW=.05, jaw=.92, hairline=.38, part=0,
                  clumps=6, clumpD=.08),
        palette=dict(skin='#F2C29A', hair='#E8B44A', shirt='#E2493B', trousers='#3B4A7A', shoe='#1D2033',
                     belt='#1D2033', ink=INK, white='#FFFFFF', blush='#E2493B', shade='#1D2033'),
    ),
    # long and elegant, a small head, angular: an editorial look
    'graphic': dict(
        name='Graphic', note='about 8.3 heads, long, angular',
        build=dict(ankle=.24, shin=2.05, thigh=2.1, hipW=.33, torso=2.55, neckBase=.1, neck=.38,
                   headRy=.5, headRx=.36, headFwd=.06, shW=.8, upper=1.55, fore=1.38, hand=.62,
                   heel=.2, foot=1.0, shoeH=.22, shoeW=.34,
                   wThigh=.56, wKnee=.33, wAnkle=.21, wUpper=.35, wElbow=.25, wWrist=.19, wNeck=.25),
        torso=torso((-.05, .4, .28, 0), (.03, .9, .4, .02), (.3, .76, .44, .08), (.62, .54, .38, 0),
                    (.86, .68, .42, -.03), (1.04, .62, .4, -.04)),
        waist=.58, sleeve='long',
        skin_set=dict(farShade=.26, belly=.025, belt=False, handW=.9),
        face=dict(eye='oval', eyeAz=27, eyeY=.1, eyeR=.08, brows=True, browW=.05, nose='hook', noseY=.3,
                  mouthY=.5, mouthW=.26, hair='bun', blush=False, lineW=.04, jaw=.7, hairline=.4, volume=1.05),
        palette=dict(skin='#8D5A3B', hair='#1D2033', shirt='#E8B44A', trousers='#1D2033', shoe='#E2493B',
                     belt='#1D2033', ink=INK, white='#FFFFFF', blush='#E2493B', shade='#1D2033'),
    ),
    # chubby and cute: about 3 heads, a pear-shaped body, short thick limbs, features low on a big round head
    'cute': dict(
        name='Cute', note='about 3 heads, chubby',
        build=dict(ankle=.14, shin=.52, thigh=.5, hipW=.28, torso=.98, neckBase=.02, neck=.02,
                   headRy=.5, headRx=.53, headFwd=.02, shW=.44, upper=.52, fore=.46, hand=.4,
                   heel=.14, foot=.6, shoeH=.26, shoeW=.42,
                   wThigh=.5, wKnee=.4, wAnkle=.32, wUpper=.32, wElbow=.28, wWrist=.26, wNeck=.3),
        torso=torso((-.05, .32, .3, 0), (.08, .52, .42, .03), (.42, .7, .56, .12), (.76, .76, .6, .1),
                    (1.0, .7, .54, .02), (1.1, .62, .48, -.02)),
        waist=.78, sleeve='short', seat=.6,
        skin_set=dict(farShade=.2, belly=.02, belt=False, handW=1.2),
        face=dict(eye='oval', eyeAz=24, eyeY=.18, eyeR=.15, brows=True, browW=.07, nose='soft', noseY=.33,
                  mouthY=.47, mouthW=.26, hair='curly', blush=True, lineW=.05, jaw=.96, hairline=.34, part=20,
                  clumps=4, clumpD=.1, volume=1.12, sideburn=.3),
        palette=dict(skin='#F4BE96', hair='#6B3E2E', shirt='#F2A93B', trousers='#3E5C9A', shoe='#E2493B',
                     belt='#1D2033', ink=INK, white='#FFFFFF', blush='#EF6F5E', shade='#2A2540', brow='#4A2A20'),
    ),
}
ORDER = ['pop', 'classic', 'chunky', 'graphic', 'cute']


def heads_tall(style):
    """how many heads tall a build stands"""
    B = style['build']
    top = B['ankle'] + B['shin'] + B['thigh'] + B['torso'] + B['neckBase'] + B['neck'] + B['headRy'] * .85 + B['headRy']
    return top / (2 * B['headRy'])


# ------------------------------------------------------------------------------------------ the Pop cast
# One design language, many people. A variant changes the body (width, belly), the height, the head size, the
# hair, the skin, the face extras and the outfit; the skeleton, the joint limits and the drawing rules are Pop's.
# Every member uses the same size unit, so their heights compare truly in a shot (HEIGHTS below).

_LIMB_W = ('wThigh', 'wKnee', 'wAnkle', 'wUpper', 'wElbow', 'wWrist', 'wNeck')
_BONES = ('ankle', 'shin', 'thigh', 'torso', 'neckBase', 'neck', 'upper', 'fore', 'heel', 'foot')


def fit_hips(st):
    """Shape the torso below the waist to the build's 'hips' (hip breadth over waist breadth): 1.0 runs straight
    down from the waist into the legs (most men), 1.1 a little fuller (most women). No row below the waist is wider
    or deeper than that. The old profiles were widest at the hip rows, so every build read wide-hipped (review:
    "even a skinny man looks like have wide hips ... they all look female"). Returns st, changed in place."""
    rows = st['torso']
    wu = st.get('waist', .6)
    hips = st.get('hips', 1.0)
    for (u0, W0, D0, F0), (u1, W1, D1, F1) in zip(rows, rows[1:]):
        if u0 <= wu <= u1:
            t = (wu - u0) / max(u1 - u0, 1e-9)
            Ww, Dw = lerp(W0, W1, t), lerp(D0, D1, t)
            break
    else:
        return st
    st['torso'] = [(u, min(W, Ww * hips), min(D, Dw * max(1.0, hips * .97)), F) if u > wu else (u, W, D, F)
                   for (u, W, D, F) in rows]
    # the legs stand under the hips, not outside them: the outer edge of a thigh stays inside the hip breadth
    B = st['build']
    B['hipW'] = max(B['wThigh'] * .5, min(B['hipW'], Ww * hips - B['wThigh'] * .5))
    return st


def pop_variant(name, note, body=1.0, belly=0.0, height=1.0, head=1.0, face=None, palette=None, shoulders=1.0,
                arms=1.0, legs=1.0, chest=1.0, waist_k=1.0, bust=0.0, **extra):
    """a new person on the Pop design: body width, belly, height, head size, face, palette, outfit; shoulders,
    arms, legs, chest and waist_k shape a body beyond one width (a strong build: wide shoulders and chest, thick
    arms, a narrow waist); hips=1.0 straight, 1.1 fuller; bust 0..1 a woman's chest: a bust in front, round from the
    side, and a narrower waist, so a woman's torso is no longer one wide block (owner, 13 Dec: "her torso is
    too large ... we didn't create the concept of breasts in the human kit") (extra keys go into the build's dict)"""
    st = copy.deepcopy(STYLES['pop'])
    st['name'], st['note'] = name, note
    B = st['build']
    for key in _BONES:
        B[key] *= height
    B['hand'] *= (height + 1) / 2
    hs = height * .5 + .5                                          # widths follow height halfway (a kid is stout)
    for key in _LIMB_W:
        B[key] *= body * hs
    B['hipW'] *= (1 + body) / 2 * hs
    B['shW'] *= (.7 + .3 * body) * hs
    B['headRy'] *= head
    B['headRx'] *= head
    rows = []
    B['shW'] *= shoulders
    for key in ('wUpper', 'wElbow', 'wWrist'):
        B[key] *= arms
    for key in ('wThigh', 'wKnee', 'wAnkle'):
        B[key] *= legs
    for (u, W, D, F) in st['torso']:
        # a belly in front, centred low on the torso, round from the side: a straight falloff made it a point
        # (owner's review, 9 Dec: "his belly, when looking sideways, too pointy")
        bulge = belly * math.cos(min(1.0, abs(u - .62) / .6) * math.pi / 2)
        up = max(0.0, 1 - u / .55)                                 # 1 at the shoulders, 0 from the middle down
        mid = max(0.0, 1 - abs(u - .7) / .35)                      # the waist
        sk = 1 + (shoulders - 1) * up * .9 + (chest - 1) * max(0.0, 1 - abs(u - .2) / .4)
        wk = 1 + (waist_k - 1) * mid - .1 * bust * mid
        bb = bust * math.cos(min(1.0, abs(u - .3) / .26) * math.pi / 2)   # the bust: round, centred high on the chest
        rows.append((u, (W * body * sk * wk + bulge * .4) * hs, (D * body * (1 + (chest - 1) * up) + bulge + bb * .1) * hs,
                     (F + bulge * .7 + (chest - 1) * .15 * up + bb * .09) * hs))
    st['torso'] = rows
    st['face'].update(face or {})
    st['palette'].update(palette or {})
    st.update(extra)
    return fit_hips(st)


CAST = {
    'pop': STYLES['pop'],
    'pop-bruno': pop_variant('Bruno', 'big and round, beard', body=1.35, belly=.22, height=1.07,
                             face=dict(hair='short', hairline=.36, beard=True, eye='oval', eyeR=.115, part=-25,
                                       clumps=5, clumpD=.05, sideburn=.3, blush=False),
                             palette=dict(skin='#C98B62', hair='#2B1D1A', shirt='#E2493B', trousers='#2E3A5C',
                                          shoe='#8A5A3C', brow='#2B1D1A'), sleeve='short'),
    'pop-nana': pop_variant('Nana', 'short, round, glasses', bust=1.0, body=1.18, belly=.1, height=.88, hips=1.08,
                            face=dict(hair='bun', hairline=.42, glasses=True, eyeR=.11, blush=True, volume=1.06),
                            palette=dict(skin='#F0C4A4', hair='#C9C4D3', shirt='#9C7BC0', trousers='#4A3F66',
                                         shoe='#E8B44A', brow='#9E98AD'), sleeve='long'),
    'pop-leo': pop_variant('Leo', 'a kid', body=1.05, height=.62, head=1.0,
                           face=dict(hair='curly', hairline=.3, eyeR=.14, eyeY=.16, clumpD=.09, volume=1.12, blush='always'),
                           palette=dict(skin='#DDA47A', hair='#3A2418', shirt='#E8B44A', trousers='#138A86',
                                        shoe='#E2493B', brow='#3A2418'), legwear='shorts'),
    'pop-sam': pop_variant('Sam', 'tall and slim', body=.86, height=1.12,
                           face=dict(hair='short', hairline=.34, part=30, clumps=4, eyeR=.11, blush=False),
                           palette=dict(skin='#7A4B33', hair='#14141F', shirt='#E8B44A', trousers='#22306E',
                                        shoe='#FFFFFF', sole='#E2493B', brow='#14141F'), sleeve='long'),
    'pop-iris': pop_variant('Iris', 'long hair, full figure', bust=1.0, body=1.14, belly=.06, height=.98, hips=1.1,
                            face=dict(hair='long', hairline=.26, part=-30, clumps=3, eyeR=.125),
                            palette=dict(skin='#E9B48C', hair='#8E3B2E', shirt='#2B3159', trousers='#E2493B',
                                         shoe='#F3EBDD', sole='#1D2033', brow='#6B2B20'), sleeve='short'),
}
CAST.update({
    'pop-max': pop_variant('Max', 'very strong: broad shoulders, big arms, a narrow waist', body=1.12, height=1.1,
                           shoulders=1.4, arms=1.5, legs=1.05, chest=1.25, waist_k=.95, hips=1.0,
                           face=dict(hair='short', hairline=.4, part=0, clumps=6, clumpD=.03, eyeR=.105, blush=False, quiff=.4,
                                     jaw=.95),
                           palette=dict(skin='#B9754F', hair='#1E1715', shirt='#2B3159', trousers='#3B3B45',
                                        shoe='#E2493B', brow='#1E1715'), sleeve='short'),
    'pop-rui': pop_variant('Rui', 'very skinny and tall', body=.66, height=1.1, shoulders=.95, arms=.85, legs=.85,
                           hips=.98,
                           face=dict(hair='curly', hairline=.32, eyeR=.11, clumpD=.07, volume=1.08, blush=False, facial='goatee'),
                           palette=dict(skin='#E3B08C', hair='#5A3A22', shirt='#17B8A6', trousers='#3D3A4F',
                                        shoe='#F3EBDD', sole='#1D2033', brow='#5A3A22'), outfit='open-shirt'),
    'pop-ana': pop_variant('Ana', 'athletic: strong shoulders and legs', bust=1.0, body=.98, height=1.0, shoulders=1.12,
                           # hips 1.10, not 1.08: her strong thighs (legs 1.04) stood .016 hu past a 1.08 seat on each
                           # side, so the hip check failed (1.13 for 1.12 allowed); the seat now covers them (round 3)
                           arms=1.1, legs=1.04, chest=1.05, waist_k=.96, hips=1.10,
                           face=dict(hair='bun', hairline=.3, eyeR=.12, blush=True),
                           palette=dict(skin='#8A5A3C', hair='#1E1715', shirt='#E2493B', trousers='#1D2033',
                                        shoe='#F3EBDD', sole='#E2493B', brow='#1E1715'), sleeve='short'),
    'pop-tom': pop_variant('Tom', 'heavy and short, a big belly', body=1.28, belly=.3, height=.94, shoulders=1.0,
                           arms=1.05, hips=1.0,
                           face=dict(hair='short', hairline=.5, part=40, clumps=3, eyeR=.11, blush=True, facial='mustache'),
                           palette=dict(skin='#F0C4A4', hair='#8A8A93', shirt='#7FB3E8', trousers='#5A4632',
                                        shoe='#2B1D1A', brow='#6B6B73'), outfit='sweater'),
})
CAST.update({
    'pop-kenji': pop_variant('Kenji', 'slim, a side part, no fringe', body=.92, height=1.03, shoulders=1.02,
                             face=dict(hair='short', fringe=False, hairline=.6, part=35, eyeR=.12, eyeShape='monolid', quiff=.7, browArch=.15, cheek=1.07, noseSize=.85, noseP=.6, jaw=.92,
                                       blush=False, volume=1.06),
                             palette=dict(skin='#EBC29C', hair=HAIR['black'], shirt='#3E5C9A', trousers='#2B2B33',
                                          shoe='#F3EBDD', sole='#1D2033', brow=HAIR['black']), outfit='jacket'),
    'pop-mei': pop_variant('Mei', 'athletic, a high ponytail', bust=1.0, body=.95, height=.97, shoulders=1.05, arms=1.04,
                           hips=1.06,
                           face=dict(hair='ponytail', hairline=.42, part=0, eyeR=.13, eyeShape='almond', browArch=.25, cheek=1.06, noseSize=.85, noseP=.6, blush=True, volume=1.04,
                                     tail=1.8),
                           palette=dict(skin='#F2D0AE', hair=HAIR['espresso'], shirt='#E07AA8', trousers='#2B3159',
                                        shoe='#FFFFFF', sole='#E07AA8', brow=HAIR['espresso'], tie='#E8B44A'),
                           sleeve='short'),
    'pop-priya': pop_variant('Priya', 'long hair parted in the middle', bust=1.0, body=1.02, height=.96, hips=1.08,
                             face=dict(hair='long', fringe=False, hairline=.56, part=0, eyeR=.125, eyeShape='almond', browArch=1.5, browW=.075, bridge=.7, noseP=1.3, lips=.5, jaw=.8,
                                       blush=True),
                             palette=dict(skin='#B97E55', hair=HAIR['black'], shirt='#E8B44A', trousers='#7A3B6E',
                                          shoe='#2B1D1A', brow=HAIR['black']), sleeve='long'),
    'pop-arjun': pop_variant('Arjun', 'broad, a short beard, a side part', body=1.16, belly=.08, height=1.04,
                             shoulders=1.08,
                             face=dict(hair='short', fringe=False, hairline=.58, part=-35, beard=True, quiff=.45, eyeR=.115, eyeShape='hooded', browArch=.5, browW=.08,
                                       bridge=.8, noseP=1.4, blush=False, sideburn=.3),
                             palette=dict(skin='#A86E48', hair=HAIR['espresso'], shirt='#17B8A6', trousers='#3B3B45',
                                          shoe='#8A5A3C', brow=HAIR['espresso']), sleeve='short'),
    'pop-kofi': pop_variant('Kofi', 'tall and strong, locs', body=1.05, height=1.08, shoulders=1.2, arms=1.2,
                            chest=1.1,
                            face=dict(hair='locs', hairline=.46, part=0, eyeR=.115, eyeShape='almond', blush=False, volume=1.12, jaw=.95, noseW=1.35, nostrils=True,
                                      lips=.8, browW=.07),
                            palette=dict(skin='#5E3B29', hair=HAIR['black'], shirt='#E2493B', trousers='#2B3159',
                                         shoe='#F3EBDD', sole='#1D2033', brow=HAIR['black']), sleeve='short'),
    'pop-zola': pop_variant('Zola', 'an afro, full figure', bust=1.0, body=1.1, belly=.04, height=.99, hips=1.1,
                            face=dict(hair='afro', hairline=.5, part=0, eyeR=.13, blush=True, volume=1.42, noseW=1.3,
                                      nostrils=True, lips=.9, cheek=1.03),
                            palette=dict(skin='#6E4530', hair=HAIR['espresso'], shirt='#3FA37E', trousers='#E8B44A',
                                         shoe='#2B1D1A', brow=HAIR['black']), sleeve='short'),
    'pop-jake': pop_variant('Jake', 'lanky, a ginger mullet', body=.8, height=1.06, shoulders=.98, arms=.9, legs=.9,
                            hips=1.0,
                            face=dict(hair='mullet', hairline=.34, part=20, clumps=5, quiff=.5, eyeR=.115, eyeShape='hooded', blush=True, freckles=True,
                                      noseSize=1.05, noseP=1.3, browArch=.8, facial='stubble'),
                            palette=dict(skin='#F3CDB0', hair=HAIR['ginger'], shirt='#3E6FD8', trousers='#5A4632',
                                         shoe='#E2493B', brow='#A24E25', under='#2B2B33'), outfit='layered'),
    'pop-lena': pop_variant('Lena', 'a blonde bob parted at the side', bust=1.0, body=.94, height=.99, hips=1.07,
                            face=dict(hair='bob', fringe=False, hairline=.55, part=30, eyeR=.125,
                                      blush=True, cheek=.96, jaw=.74, noseSize=.9, noseP=1.35, browArch=1.4),
                            palette=dict(skin='#F5D3BC', hair=HAIR['blonde'], shirt='#7A5AB8', trousers='#2B3159',
                                         shoe='#E8B44A', brow='#B08A4E'), sleeve='long'),
    'pop-dre': pop_variant('Dre', 'tall, a buzz cut', body=.98, height=1.09, shoulders=1.1,
                           face=dict(hair='buzz', hairline=.5, eyeR=.11, eyeShape='hooded', blush=False, jaw=.98,
                                     noseW=1.3, nostrils=True, lips=.7, browW=.07, browArch=.4),
                           palette=dict(skin='#5A3826', hair=HAIR['black'], shirt='#E8B44A', trousers='#3D3A4F',
                                        shoe='#E2493B', brow=HAIR['black']), outfit='hoodie'),
})
CAST_ORDER = ['pop-max', 'pop-bruno', 'pop-sam', 'pop-rui', 'pop', 'pop-ana', 'pop-iris', 'pop-tom', 'pop-nana',
              'pop-leo', 'pop-kenji', 'pop-mei', 'pop-priya', 'pop-arjun', 'pop-kofi', 'pop-zola', 'pop-jake',
              'pop-lena', 'pop-dre']
for _k, _v in CAST.items():
    STYLES.setdefault(_k, _v)
for _v in STYLES.values():
    fit_hips(_v)


def stature(style):
    """Standing height in the shared size unit (hu of the base Pop head), from the build."""
    B = style['build']
    return B['ankle'] + B['shin'] + B['thigh'] + B['torso'] + B['neckBase'] + B['neck'] + B['headRy'] * 1.85


HEIGHTS = {k: round(stature(CAST[k]) / max(stature(CAST[c]) for c in CAST_ORDER), 3) for k in CAST_ORDER}


# ================================================================ the film's entry point
def _noise(x, i):
    """smooth noise in about -1..1 (the kit's own, so a figure is the same on every run)"""
    from .core import noise1
    return noise1(x, i)


IDLE_LEN = 600.0       # seconds of idle life worked out per person; it starts over after that


@functools.lru_cache(maxsize=256)
def _idle_plan(key):
    """(times and values of the looks, times of the blinks) of one person's idle life, from motionkit.timeline: a look
    to the side is held a moment, every other one comes back to the middle; about half the looks start with a blink"""
    clip, starts = TL.glances(IDLE_LEN, key, hold=(.9, 2.6))
    keys = clip.tracks['look.eyes']
    return ([k[0] / 60 for k in keys], [k[1] for k in keys],
            TL.blink_times(IDLE_LEN - 2, key, gap=(2.2, 5.2), double=.15, also=starts[::3]))


_BLINK = TL.blink()


def _look(seed, t):
    """where a person's idle look is at time t, -1..1 (idle)"""
    ts, vs, _ = _idle_plan(seed)
    i = bisect.bisect_right(ts, t)
    if i == 0 or i >= len(ts):
        return vs[0 if i == 0 else -1]
    return lerp(vs[i - 1], vs[i], TL.ease('ease', (t - ts[i - 1]) / max(ts[i] - ts[i - 1], 1e-6)))


def idle(t, seed=0):
    """what a living person does while standing still, at time t: dict(eyes, head, body: where they look, -1..1, the
    eyes first, the head 5 frames after them and the trunk 11; blink: how far the lids are shut, a little below 0 as
    the eye pops open; breath: 0..1, in faster than out, with a rest). Slow and small, never a bounce, not a loop; a
    different seed for each person. person(t=) uses it; a film's own character can too."""
    t = max(t, 0.0) % IDLE_LEN
    blinks = _idle_plan(seed)[2]
    b = 0.0
    for t0 in blinks[max(0, bisect.bisect_right(blinks, t) - 2):bisect.bisect_right(blinks, t)]:
        b = max(b, _BLINK.value('keys.blink', (t - t0) * 60), key=abs)
    per = 3.7 + .5 * _hash01(seed, 5)
    ph = (t / per + _hash01(seed, 6)) % 1.0
    breath = smooth(ph / .38) if ph < .38 else 1 - smooth((ph - .42) / .43)
    return dict(eyes=_look(seed, t), head=_look(seed, t - 5 / 60), body=_look(seed, t - 11 / 60), blink=b, breath=breath)


def _hash01(seed, i):
    """a fixed number 0..1 for a seed and a purpose"""
    return zlib.crc32(f'{seed}/{i}'.encode()) / 2 ** 32


def blinked(face, b):
    """an expression with the lids b of the way shut (idle()'s blink, or a film's own 0..1): only an open eye blinks"""
    return dict(face, eye=face['eye'] * (1 - b)) if b and face['eye'] > .3 else face


def height_of(build):
    """standing height of a build or cast member in head units (pass the name, e.g. 'pop' or 'pop-sam')"""
    return stature(STYLES[build] if isinstance(build, str) else build)


def C_FOCUS():
    """True while motionkit.sense is collecting places to crop"""
    from . import core as _C
    return _C.FOCUS is not None


def person(ctx, x, y, height, build='pop', pose='stand', yaw=90.0, expr='neutral', palette=None, log=None, t=None, seed=0,
           rim=None, light=(-1.0, -1.0), hat=None, collar=None, look_at=None, blinks=True, manner='auto', **joints):
    """Draw a person standing on (x, y) (the point between the feet), `height` px tall when standing.

    build    'pop', 'classic', 'chunky', 'graphic', 'cute', or a cast member ('pop-bruno', 'pop-sam', 'pop-iris',
             'pop-nana', 'pop-leo'); a dict from pop_variant(...) for a person of your own
    pose     a name from POSES ('stand', 'contra', 'wave', 'cheer', 'crouch', 'sit', 'shrug', 'point') or a pose dict
             (pose(...), walk(...), run(...), blend(...)); the everyday ones: 'sit-chair', 'sit-type', 'kneel', 'lean', 'carry',
             'phone-ear', 'phone-look', 'arms-crossed', 'hands-on-hips', 'point-up', 'point-at', 'thumbs-up'
    yaw      90 faces the camera, 0 is a side view facing right, 180 facing left, -90 from behind; turn with
             turn_yaw(t, t0, a, b) over at least 0.3 s
    expr     a name from EXPR, or a dict from expr_at([(t, name), ...], t) for an eased change
    palette  colour overrides {'shirt': S.primary, ...}: brand colours as tuples, or '#hex' in a cast file
    hat      'panama', 'bowler' or 'top' (or dict(kind=..., color=..., band=...)); collar='high' a tall stiff collar
    joints   overrides on top of the pose: lean=10, armR=dict(flex=40), nod=-10, turn=20 ...; swing=-1..1 swings
             hanging hair (a ponytail, long hair, locs) the other way after a head move (with t= it comes by itself)
    t, seed  pass the time to keep the person alive while posed (idle): the person breathes, blinks, and looks a little
             to one side and back, the eyes first, then the head, then the trunk, while the arms drift; never a bounce,
             never a loop; a different seed for each person. blinks=False for a face that must not blink
    rim      'auto' reads the picture behind the person and, where the skin or the hair would sink into it (a dark
             skin on a night scene), lights the silhouette's edge from `light` (a direction) in the scene's light
             colour; a colour forces the rim. r.edge says how well the person stands out (contrast, 1..21)
    look_at  a point on the screen (x, y), or (x, y, depth) with depth in px toward the lens: the head turns and
             nods to it as a body on the neck (head3d), as far as GAZE lets it, and the eyes do the rest
    manner   'auto': in a look with a drawing manner (chalk, clay, lino, a finish of few colours) the person is drawn by
             the same hand as the room, as look.character does it; a person under MANNER_MIN px stays flat. False
             keeps the flat drawing. Inside look.character it is always plain (never styled twice)
    Returns the solved Rig (r.screen('handR') gives a joint on the screen, to put a prop in a hand).
    Every joint is held inside human limits; pass log=figure.Log() to see what a pose asked for past them."""
    st = STYLES[build] if isinstance(build, str) else build
    if hat is not None or collar is not None:
        st = copy.deepcopy(st)
        if hat is not None:
            st['hat'] = hat
        if collar is not None:
            st['collar'] = collar
    if palette:
        st = copy.deepcopy(st)
        for kk, v in palette.items():
            st['palette'][kk] = v if isinstance(v, str) else '#%02X%02X%02X' % tuple(int(round(c * 255)) for c in v[:3])
    p = named(pose, st, yaw=yaw) if isinstance(pose, str) else copy.deepcopy(pose)
    for kk, v in joints.items():
        p[kk] = {**p[kk], **v} if isinstance(v, dict) and isinstance(p.get(kk), dict) else v
    if p.get('_roll'):          # round 3: a body turned on the screen (lying down, lie_back): drawn upright, turned
        rolled = lambda c: _person_rolled(c, x, y, height, st, p, yaw, expr, log, t, seed, rim, light, blinks)
        if manner == 'auto' and rim is None and mannered(ctx, height):
            from . import styled
            return styled.character(ctx, rolled, at=(x, y))
        return rolled(ctx)
    life = None
    if t is not None:
        # the same seed on two people is not the same life: everyone in a row blinked together
        who = seed * 101 + zlib.crc32(repr(sorted(st['palette'].items())).encode()) % 97
        life = idle(t, who)
        n = lambda f, i: _noise(t * f + seed * 7.1, i)
        p['turn'] = p.get('turn', 0) + 6 * life['head']
        p['nod'] = p.get('nod', 0) + 2 * n(0.3, 2) - .5 * life['breath']
        # hair follows the head a moment late and settles (swing_at); a film that turns a head with turn_yaw passes
        # swing=figure.swing_at(lambda u: turn_yaw(u, ...), t) itself
        if 'swing' not in joints:
            p['swing'] = swing_at(lambda tt: 6 * _look(who, tt % IDLE_LEN - 5 / 60), t, per=14)
        p['lean'] = p.get('lean', 0) + 1.2 * n(0.2, 3) - .35 * life['breath']
        p['shoulders'] = p.get('shoulders', 0) + BREATH * life['breath']
        for side, i in (('armR', 4), ('armL', 5)):
            if p.get('reach' + side[-1]) is None:
                p[side] = {**p[side], 'flex': p[side].get('flex', 0) + 3 * n(0.22, i), 'elbow': p[side].get('elbow', 0) + 4 * n(0.27, i + 2)}
    k = height / stature(st)
    look = None
    if look_at is not None:          # round 3: the gaze, aimed from where the person stands in this frame
        q = dict(p, x=(x + (p.get('_shift', 0.0) + p.get('_fwd', 0.0) * math.cos(rad(yaw))) * k), y=y - p.get('_lift', 0.0) * k, yaw=yaw)
        look = aim_head(st, q, k, look_at)
        p['head3d'], p['turn'], p['nod'] = True, q['turn'] + (2 * life['head'] if life else 0.0), q['nod']
    # a jump or a flight of stairs carries the body off the ground point: '_lift' (hu) raises the whole person;
    # a turn on the spot pivots on one foot and then the other: '_shift' (hu) moves the body so that foot stays put
    # sitting down takes the hips back over planted feet: '_fwd' (hu) moves the body along its own facing
    p['x'], p['y'], p['yaw'] = (x + (p.get('_shift', 0.0) + p.get('_fwd', 0.0) * math.cos(rad(yaw))) * k,
                                y - p.get('_lift', 0.0) * k, yaw)
    r = Rig(st, p, k, log)
    r.lift = p.get('_lift', 0.0) * k
    if C_FOCUS():
        from . import core as _C
        for nm in 'RL':
            hx, hy = r.screen('hand' + nm)
            _C.focus(ctx, hx, hy, st['build']['hand'] * k * 1.6, f'hand {nm} ({pose if isinstance(pose, str) else "pose"})')
    face = EXPR[expr] if isinstance(expr, str) else expr
    if look is not None:
        face = dict(face, lookX=look[0], lookY=look[1])
    if life:
        if look is None:                # the eyes go first and the head follows; an expression that looks somewhere stays
            face = dict(face, lookX=face.get('lookX', 0) + .55 * life['eyes'] * (1 - min(1.0, abs(face.get('lookX', 0)) * 2)))
        if blinks:
            face = blinked(face, life['blink'])
    paint = draw
    if manner == 'auto' and mannered(ctx, height):
        from . import styled

        def paint(c, r_, face_):
            styled.character(c, lambda c_: draw(c_, r_, face_), at=(x, y))
    if rim is None:
        paint(ctx, r, face)
        return r
    _draw_lit(ctx, r, face, rim, light, height, paint)
    return r


MANNER_MIN = 60.0      # px at 1080p: a person smaller than this has no room for a texture and is drawn flat


def mannered(ctx, height):
    """does the brand ask for a drawing manner here, for a person `height` units tall? (not while something measures or
    records the drawing, and not inside look.character, which styles the whole of it)"""
    from . import styled
    if styled._measuring(ctx):
        return False
    m = ctx.get_matrix()
    if height * math.sqrt(abs(m.xx * m.yy - m.xy * m.yx)) < MANNER_MIN * styled.C.RS:
        return False
    tr = styled.treatment()
    return tr['manner'] is not None or styled.quantised()


RIM_MIN = .65          # the share of a head's outline that must stand out from what is behind it (check)
EDGE_LOST = 1.35       # an outline pixel whose contrast with the picture just outside is below this is lost
RIM_COL = '#FFF1D6'


class InManner:
    """a person painted part by part with things in between (a desk over the lap, another person's arm) in a look with a
    drawing manner: the whole person is drawn once by look.character on a layer of its own, and each part then shows its
    own piece of that one drawing, so skin, cloth and line are the same in every part. parts: the draw(ctx) functions
    in the order they lie on each other.

        im = F.InManner(ctx, parts, at=(x, y)) if F.mannered(ctx, height) else None
        ... in the order of the picture: im.part(ctx, parts[0]); the desk; im.part(ctx, parts[1])"""

    EDGE = 5.0         # px at 1080p: a part shows this much of the line round it

    def __init__(self, ctx, parts, at):
        import numpy as np
        from . import styled
        tgt = ctx.get_target()
        self.size = tgt.get_width(), tgt.get_height()
        self.edge = max(1.0, self.EDGE * styled.C.RS)
        m = ctx.get_matrix()

        def whole(c):
            for fn in parts:
                fn(c)
        self.layer, self.flat = (cairo.ImageSurface(cairo.FORMAT_ARGB32, *self.size) for _ in range(2))
        for surf, fn in ((self.layer, lambda c: styled.character(c, whole, at=at)), (self.flat, whole)):
            c = cairo.Context(surf)
            c.set_matrix(m)
            fn(c)
            surf.flush()
        W, H = self.size
        self._px = [np.ndarray((H, W, 4), np.uint8, s_.get_data(), strides=(s_.get_stride(), 4, 1)) for s_ in (self.flat, self.layer)]

    def part(self, ctx, fn):
        """paint the part that draw function fn draws, as it looks in the whole person's drawing"""
        import numpy as np
        shape = cairo.ImageSurface(cairo.FORMAT_A8, *self.size)
        c = cairo.Context(shape)
        c.set_matrix(ctx.get_matrix())
        fn(c)
        shape.flush()
        a = np.ndarray((self.size[1], self.size[0]), np.uint8, shape.get_data(), strides=(shape.get_stride(), 1))
        ys, xs = np.flatnonzero(a.any(axis=1)), np.flatnonzero(a.any(axis=0))
        if not len(ys):
            return
        # the part's shape, grown by the width of a line (only its own box: a film frame is mostly empty)
        e = int(math.ceil(self.edge)) + 1
        h, w = ys[-1] - ys[0] + 1, xs[-1] - xs[0] + 1
        a = a[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
        mask = cairo.ImageSurface(cairo.FORMAT_A8, int(w + 2 * e), int(h + 2 * e))
        m = np.ndarray((h + 2 * e, w + 2 * e), np.uint8, mask.get_data(), strides=(mask.get_stride(), 1))
        for dx, dy in {(round(r * math.cos(q * math.pi / 4)), round(r * math.sin(q * math.pi / 4)))
                       for q in range(8) for r in (0.0, self.edge / 2, self.edge)}:
            box = m[e + dy:e + dy + h, e + dx:e + dx + w]
            np.maximum(box, a, out=box)
        mask.mark_dirty()
        ctx.save()
        ctx.identity_matrix()
        ctx.set_source_surface(self.layer, 0, 0)
        ctx.mask_surface(mask, float(xs[0] - e), float(ys[0] - e))
        ctx.restore()

    def ink(self, col):
        """what a flat colour of the person became in the manner (the skin, for a hand drawn apart)"""
        import numpy as np
        flat, styled_ = self._px
        want = np.array([round(float(v) * 255) for v in col[2::-1]])
        on = (np.abs(flat[..., :3].astype(np.int16) - want).max(axis=2) <= 2) & (flat[..., 3] == 255) & (styled_[..., 3] == 255)
        if on.sum() < 20:
            return tuple(col)
        b, g, r = np.median(styled_[on][:, :3], axis=0) / 255
        return float(r), float(g), float(b), 1.0

    def line(self):
        """the line the manner draws round the person (chalk, ink): (colour, width in device px), or None in a look
        without one"""
        import numpy as np
        flat, styled_ = self._px
        out = (flat[..., 3] == 0) & (styled_[..., 3] >= 250)
        inside = flat[..., 3] == 255
        edge = inside.sum() - (inside[1:-1, 1:-1] & inside[:-2, 1:-1] & inside[2:, 1:-1] & inside[1:-1, :-2] & inside[1:-1, 2:]).sum()
        if out.sum() < .6 * edge:
            return None
        b, g, r = np.median(styled_[out][:, :3], axis=0) / 255
        return (float(r), float(g), float(b), 1.0), 2.0 * float(out.sum()) / float(edge)     # half of it lies outside


def _draw_lit(ctx, r, face, rim, light, height, paint=None):
    """draw a person on its own layer, measure its edge against the picture under it, and light the edge when it
    sinks in (or always, for a given colour)"""
    import numpy as np
    paint = paint or draw
    tgt = ctx.get_target()
    if not isinstance(tgt, cairo.ImageSurface):         # measuring (a recording surface): no pixels to read
        r.edge = r.edge_raw = 21.0
        draw(ctx, r, face)
        return
    tgt.flush()
    W, H = tgt.get_width(), tgt.get_height()
    lay = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    lc = cairo.Context(lay)
    lc.set_matrix(ctx.get_matrix())
    paint(lc, r, face)
    lay.flush()
    a = np.ndarray((H, W, 4), np.uint8, lay.get_data(), strides=(lay.get_stride(), 4, 1))
    b = np.ndarray((H, W, 4), np.uint8, tgt.get_data(), strides=(tgt.get_stride(), 4, 1))
    px = max(2, int(round(height * ctx.get_matrix()[0] * .004)))
    hx, hy = ctx.user_to_device(*r.screen('headC'))
    hr = r.st['build']['headRx'] * r.k * ctx.get_matrix()[0] * 1.7
    box = (int(hx - hr), int(hy - hr), int(hx + hr), int(hy + hr))
    r.edge = r.edge_raw = edge_contrast(a, b, px, box)
    want = rim if rim != 'auto' else (RIM_COL if r.edge < RIM_MIN else None)
    if want is not None:
        L = math.hypot(*light) or 1
        dx, dy = light[0] / L * px * 1.6, light[1] / L * px * 1.6
        ctx.save()
        ctx.identity_matrix()
        col = hexc(want) if isinstance(want, str) else want
        ctx.set_source_rgba(*col[:3], .8)
        # a back light: a thin bright edge on both sides and over the top, broader on the side of the light; none
        # along the bottom (a rim, not a sticker outline)
        for ox, oy in ((-1, -.5), (1, -.5), (0, -1)):
            L2 = math.hypot(ox, oy)
            ctx.mask_surface(lay, ox / L2 * px, oy / L2 * px)
        ctx.mask_surface(lay, dx, dy)
        ctx.restore()
    ctx.save()
    ctx.identity_matrix()
    ctx.set_source_surface(lay, 0, 0)
    ctx.paint()
    ctx.restore()
    if want is not None:
        tgt.flush()
        r.edge = edge_contrast(a, b, px, box)


def edge_contrast(fig, pic, px=3, box=None):
    """how much of a drawn figure's outline stands out from the picture under it: each outline pixel of the figure
    is compared with the picture px pixels further out (WCAG contrast); returns the share that is at least
    EDGE_LOST (fig, pic: HxWx4 BGRA arrays; pic may already hold the figure; box (x0, y0, x1, y1) measures only
    there, the head). 1 = the whole outline reads, 0 = the figure is lost in the place"""
    import numpy as np
    m = fig[..., 3] > 128
    H, W = m.shape
    keep = np.zeros_like(m)
    if box:
        x0, y0, x1, y1 = box
        keep[max(y0, 0):max(y1, 0), max(x0, 0):max(x1, 0)] = True
    else:
        keep[:] = True

    def lum(arr):
        c = arr[..., 2::-1].astype(np.float32) / 255
        c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        return c @ np.array([.2126, .7152, .0722], np.float32)
    lf, lp = lum(fig), lum(pic)
    good = total = 0
    for dx, dy in ((px, 0), (-px, 0), (0, px), (0, -px)):
        ys, xs = np.nonzero(m & keep)
        ox, oy = xs + dx * 2, ys + dy * 2
        ok = (ox >= 0) & (ox < W) & (oy >= 0) & (oy < H)
        ys, xs, ox, oy = ys[ok], xs[ok], ox[ok], oy[ok]
        edge = ~m[oy, ox]                                 # inside pixel whose neighbour that way is outside
        if not edge.any():
            continue
        a, b = lf[ys[edge], xs[edge]], lp[oy[edge], ox[edge]]
        k = (np.maximum(a, b) + .05) / (np.minimum(a, b) + .05)
        good += int((k >= EDGE_LOST).sum()); total += int(edge.sum())
    return good / total if total else 1.0


# what moves together when a pose changes (blend, act_at)
GROUPS = dict(turn='head', nod='head', tilt='head', lean='body', side='body', shoulders='body', shouldersR='body',
              shouldersL='body', swing='body', flex='arm', abd='arm', elbow='fore', twist='fore')      # the rest: hand, legs


def blend(a, b, u):
    """a pose between pose a and pose b (u = 0..1): ease u for a gesture that arrives, never jump between poses. At 0 it
    is a, at 1 it is b, whole (past 1 an arm goes past b: an overshoot): what only one of them says (lifted shoulders, a twist, a foot put on a spot, a hand's
    shape) comes and goes with u. Feet that stand somewhere else in b step there (they used to stay where the walk had
    left them until the pose was swapped). u can be a dict of its own shares for 'head', 'body', 'arm' (the upper arm),
    'fore', 'hand' and 'legs': act_at moves a body part after part with it."""
    PARTS = ('head', 'body', 'arm', 'fore', 'hand', 'legs')
    w = {kk: u[kk] for kk in PARTS} if isinstance(u, dict) else dict.fromkeys(PARTS, u)
    if all(v == 0 for v in w.values()):
        return dict(a)
    if all(v == 1 for v in w.values()):
        return dict(b)
    rest = default_pose()
    out = {}
    for key in list(a) + [kk for kk in b if kk not in a]:
        va, vb = a.get(key), b.get(key)
        if key[:3] in ('arm', 'leg') and len(key) == 4:
            va, vb, out[key] = va or rest[key], vb or rest[key], {}
            for kk in list(va) + [q for q in vb if q not in va]:
                g = w['legs'] if key[:3] == 'leg' else w[GROUPS.get(kk, 'hand')]
                x, y = va.get(kk), vb.get(kk)
                if isinstance(x or 0, (int, float)) and isinstance(y or 0, (int, float)):
                    out[key][kk] = lerp(x or 0.0, y or 0.0, g)
                elif x is not None and y is not None:                 # a direction (hand_dir)
                    out[key][kk] = tuple(lerp(m, n, clamp(g)) for m, n in zip(x, y))
                elif (x if g < .5 else y) is not None:
                    out[key][kk] = x if g < .5 else y
        elif key in ('handR', 'handL'):
            g = clamp(w['hand'])         # a hand closes or opens over the blend, never in a frame
            out[key] = va if va == vb or g <= 0 else vb if g >= 1 else hand_shape((va, vb, g))
        elif key[:4] == 'foot' and len(key) == 5 or key[:5] == 'reach' and len(key) == 6:
            g = clamp(w['legs'] if key[0] == 'f' else w['arm'])
            same = va is None and vb is None or isinstance(va, tuple) and va == vb
            out[key] = va if same or g <= 0 else vb if g >= 1 else {'from': a, 'to': b, 'u': g}      # Rig solves it
        elif isinstance(va, bool) or isinstance(vb, bool):
            out[key] = bool(va or vb)
        elif isinstance(va or 0, (int, float)) and isinstance(vb or 0, (int, float)):
            if key in ('x', 'y', 'yaw', 'pitch') and (va is None or vb is None):
                out[key] = vb if va is None else va                   # where it stands and how it is seen: not a joint
            else:
                out[key] = lerp(va or 0.0, vb or 0.0, w[GROUPS.get(key, 'legs')])
        elif key == 'face':
            out[key] = va if w['head'] < .5 else vb
    return out


# When each part of the body starts on a change of pose, in frames after the head (60 a second), and its curve: read from
# Rive's character files, where every part starts 2 to 13 frames after the part it hangs on (timeline.py). The legs carry
# the weight, so they start with the trunk and never overshoot.
ACT_LAG = dict(head=0, legs=2, body=2, arm=3, fore=7, hand=10)
ACT_FREE = (.36, -.1, .35, 1.16)        # an arm in the air: a touch back first, 4 % past, and it settles
ACT_GIVE = (3.2, -1.6, 2.4)             # how far the trunk leans away and back, and the head dips, under a big arm (degrees)
ACT_TOUCH = 'ease'                      # an arm that comes to rest on something, or leaves it: neither
# poses whose hands rest on the body, on a thing or on each other
TOUCHING = ('contra', 'crouch', 'sit', 'sit-chair', 'sit-type', 'kneel', 'lean', 'carry', 'phone-ear', 'phone-look',
            'arms-crossed', 'hands-on-hips', 'pockets', 'facepalm', 'watch', 'lap-type', 'wall-lean', 'cross-wait', 'tie-shoe',
            'sit-cross', 'kneel-short')


def act_at(style, keys, t, yaw=90.0, dur=.6, touch=None):
    """The pose at time t of a person who changes pose the way a body does: keys = [(time, pose), ...], a pose by name
    or as a dict; each change starts at its time and takes about dur seconds (0.5 to 0.8). The head goes first, then the
    trunk with the legs, the upper arm, the forearm and the hand, each a few frames after the part it hangs on; an arm in
    the air draws back a touch, goes a little past and settles, and the trunk gives with it. An arm that lands on something (TOUCHING, or
    touch=True) lands softly instead. Pass the result as pose=, with t= for the breath and the blinks:
        P = [(0, 'stand'), (1.2, 'wave'), (3.0, 'arms-crossed')]
        F.person(ctx, x, y, h, 'pop-sam', F.act_at(F.STYLES['pop-sam'], P, t), t=t)
    A plain blend() moves every joint in step, and that reads as a machine."""
    st = STYLES[style] if isinstance(style, str) else style

    def solid(q):
        return touch if touch is not None else (q in TOUCHING if isinstance(q, str) else bool(q.get('_touch')))

    def full(q):
        return named(q, st, yaw=yaw) if isinstance(q, str) else q
    cur, was = full(keys[0][1]), keys[0][1]
    for t0, to in keys[1:]:
        if t <= t0:
            break
        free = not solid(to) and not solid(was)
        u = {}
        for g, lag in ACT_LAG.items():
            x = (t - t0 - lag / 60) / dur
            u[g] = TL.ease(ACT_FREE if free and g in ('arm', 'fore') else ACT_TOUCH, x)
        u['open'] = TL.ease('ease', (t - t0) / (dur * .75))
        nxt = full(to)
        old, cur, was = cur, blend(cur, nxt, u), to
        for nm in 'RL':
            a, b = old['arm' + nm], nxt['arm' + nm]
            # an arm unfolds as it leaves and folds as it arrives: with the forearm late both ways, crossed arms that
            # opened to point up swept a forearm over the face
            if b.get('elbow', 0) < a.get('elbow', 0):
                for kk in ('elbow', 'twist'):
                    cur['arm' + nm][kk] = lerp(a.get(kk, 0.0), b.get(kk, 0.0), u['open'])
            # a long way up or down goes round by the side, in an arc: straight through the front, the hand crossed the face
            far = smooth((abs(b.get('flex', 0) - a.get('flex', 0)) - 70) / 60)
            cur['arm' + nm]['abd'] += 62 * far * math.sin(math.pi * clamp(u['arm'])) ** 1.5
            # past the pose, not past the joint
            for kk, lim in (('flex', 'shoulder'), ('abd', 'abduct'), ('elbow', 'elbow'), ('twist', 'twist')):
                if kk in cur['arm' + nm]:
                    cur['arm' + nm][kk] = clamp(cur['arm' + nm][kk], *LIMITS[lim])
        # the trunk gives with a big arm: over to the other side before the hand leaves, back as the arm settles
        give = math.sin(math.pi * clamp((t - t0) / dur) ** .7) ** 2
        big = {nm: smooth((sum(abs(nxt['arm' + nm].get(kk, 0) - old['arm' + nm].get(kk, 0)) for kk in ('flex', 'abd')) - 20) / 90)
               for nm in 'RL'}
        for kk, deg in (('side', ACT_GIVE[0] * (big['L'] - big['R'])), ('lean', ACT_GIVE[1] * max(big.values())),
                        ('nod', ACT_GIVE[2] * max(big.values()))):
            if give > 0 and deg:
                cur[kk] = cur.get(kk, 0.0) + deg * give
    return cur


def seat_y(build, y, height, pose='sit'):
    """the screen y of a seat's top for a person drawn seated ('sit', 'sit-chair', 'sit-type') on the ground point y at `height`:
    draw the chair's seat with its top here and the hips rest ON it, not in it and not above it"""
    st = STYLES[build] if isinstance(build, str) else build
    B = st['build']
    p = named(pose, st) if isinstance(pose, str) else pose
    hip = B['ankle'] + B['thigh'] + B['shin'] - p['drop']
    return y - (hip - B['wThigh'] * .5) * height / stature(st)


def grip(rig, nm='R'):
    """Where hand 'R' or 'L' holds a thing, on the screen: (x, y, angle, size). x, y is the middle of the palm, angle
    the direction (radians) of a bar or a handle held across the hand, size the hand's length in px. Place the prop
    from this (a wheel's rim, a mug's handle, a phone, a box's edge), never the hand from a guess; then
    hand_over(ctx, rig, nm) closes the fingers over it."""
    w, h = rig.proj(rig.J['wrist' + nm]), rig.proj(rig.J['hand' + nm])
    return (h[0], h[1], math.atan2(h[1] - w[1], h[0] - w[0]) + math.pi / 2, rig.st['build']['hand'] * rig.k)


def hand_over(ctx, rig, nm='R', part='fingers', shape=None):
    """Draw hand 'R' or 'L' of a person already drawn once more, over a prop drawn after the person: the fingers
    alone (part='fingers', the thumb and palm stay behind the prop: a grip) or the whole hand (part=None: a hand
    lying on a box). Uses the hand's own shape, or `shape`."""
    if nm not in rig.hands:
        return
    wr, hd, size, col = rig.hands[nm]
    draw_hand_shape(ctx, wr, hd, size, col, shape or rig.p.get('hand' + nm) or 'grip', rig.thumb_lat(nm),
                    rig.st['skin_set'], part=part)


def wrap(ctx, rig, box, nm='R', n=4, reach=0.55, ink=(0.08, 0.08, 0.1, 1.0)):
    """A hand wrapped round a thing held by its body (a mug, a can, a bottle), drawn over that thing: the palm stays
    hidden behind it and `n` fingers bend round its edge on the wrist's side (a little curve outside it) and cross
    its front, each tip ending inside the thing's
    outline (clipped to box = (x, y, w, h), the body's box on the screen). Draw the thing centred on
    grip(rig, nm) first, over the person, then call this."""
    if nm not in rig.hands:
        return
    wr, hd, size, col = rig.hands[nm]
    x, y, w, h = box
    left = wr[0] <= x + w / 2                              # the fingers come round from the wrist's side
    fh = min(h * 0.8 / n, size * 0.26)                     # one finger's thickness
    top = hd[1] - fh * n / 2                               # the fingers centred on the palm's height
    top = min(max(top, y + fh * 0.4), y + h - fh * (n + 0.2))
    ln = w * reach
    out = fh * 0.55                                      # how far the bent fingers show past the thing's edge
    ctx.save()
    ctx.new_path(); ctx.rectangle(x - out * 1.6 if left else x, y - fh, w + out * 1.6, h + 2 * fh); ctx.clip()
    for i in range(n):
        fy = top + i * fh * 1.02
        l = ln * (0.86 if i in (0, n - 1) else 1.0)        # the outer fingers a little shorter
        r = fh * 0.48
        a0, a1 = (x - out, x + l) if left else (x + w - l, x + w + out)
        ctx.new_path()                                   # a capsule: the bend round the edge on the wrist side, the tip inside
        ctx.arc(a1 - r, fy + fh / 2, r, -math.pi / 2, math.pi / 2)
        ctx.arc(a0 + r, fy + fh / 2, r, math.pi / 2, 3 * math.pi / 2)
        ctx.close_path()
        ctx.set_source_rgba(*(tuple(col) + (1.0,))[:4]); ctx.fill_preserve()
        ctx.set_source_rgba(*ink); ctx.set_line_width(max(1.5, fh * 0.12)); ctx.stroke()
    ctx.restore()


def held_between(rig):
    """A thing carried in both hands, from the hands: (x, y, w) on the screen, the middle between the two palms and
    the distance between them (0 in a side view, where one hand hides the other). Draw the box centred here, at
    least as wide as w, then hand_over() the hands that are on the camera's side of it."""
    a, b = rig.screen('handR'), rig.screen('handL')
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, abs(a[0] - b[0]))


PEDAL = (34.0, 12.0)     # a foot on a pedal: its pitch released and pressed to the floor (degrees, toes up)


def pedal_foot(style, press, reach=.82, drop=None):
    """A seated driver's foot on a pedal, from ONE number: press 0 (released) to 1 (floored). The heel stays on the
    floor and the foot turns about it. Returns the foot for the pose (footR=pedal_foot(st, press)); after person(),
    sole(rig, 'R') gives where the pedal's face is and its angle, so the pedal is drawn from the foot that pushes it
    and the two can never come apart. reach: how far ahead the heel rests (1 = the leg straight)."""
    B = style['build']
    L = B['thigh'] + B['shin']
    drop = B['thigh'] * .98 if drop is None else drop
    h = L - drop
    far_ = math.sqrt(max((L * REACH_K) ** 2 - h * h, 0.0))
    fa = far_ * clamp(reach, .3, .95) - (B['foot'] - B['heel']) * .5
    hipY = -(B['ankle'] + L) + drop
    up = PEDAL[0]
    for _ in range(4):      # a short-legged build cannot lift its toes that far: released is as far as its ankle goes
        up = min(up, _shin_angle(B, hipY, _ankle(B, fa, up, 'heel')) + LIMITS['ankle'][1] - 3)
    pitch = lerp(up, up - (PEDAL[0] - PEDAL[1]), clamp(press))
    af, ay = _ankle(B, fa, pitch, 'heel')
    return (af, ay, pitch)


def sole(rig, nm='R', u=.72):
    """the sole of foot 'R' or 'L' on the screen: (x, y, angle), a point u of the way from heel to toe (the ball of
    the foot at .72) and the sole's direction in radians: a pedal, a skateboard, a stair's tread is placed from this"""
    a, b = rig.screen('heel' + nm), rig.screen('toe' + nm)
    return (lerp(a[0], b[0], u), lerp(a[1], b[1], u), math.atan2(b[1] - a[1], b[0] - a[0]))


# ================================================================ the review sheet and the hip check
def hip_report(build, px=600):
    """(ratio, allowed): the widest the front silhouette gets between the waist and the crotch, over its width at
    the waist, with the arms held out of the way; allowed is the build's 'hips' plus 4 %"""
    import numpy as np
    st = STYLES[build] if isinstance(build, str) else build
    H = px
    W = int(H * 0.9)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H + 20)
    c = cairo.Context(s)
    arms = dict(flex=0, abd=85, elbow=0)
    r = person(c, W / 2, H, H, st, 'stand', yaw=90, armR=arms, armL=arms)
    s.flush()
    a = np.ndarray((H + 20, W, 4), np.uint8, s.get_data())[..., 3] > 128
    B = st['build']
    shY, hipY = r.hipC[2] - B['torso'], r.hipC[2]
    y_w = int(r.p['y'] + lerp(shY, hipY, st.get('waist', .6)) * r.k)
    knee = int(r.proj(r.J['kneeR'])[1])
    rows = [a[y] for y in range(y_w, (y_w + knee) // 2)]
    width = lambda row: (np.nonzero(row)[0].max() - np.nonzero(row)[0].min()) if row.any() else 0
    w0 = max(1, width(a[y_w]))
    return max(width(rw) for rw in rows) / w0, st.get('hips', 1.0) * 1.04


def pose_report(names=('pop-bruno', 'pop-dre', 'pop-iris', 'pop-nana'), yaws=range(0, 181, 15)):
    """[(build, pose, yaw)] where a named pose (other than HANDS_UP) puts a hand over the face: a forward arm in a
    front view foreshortens onto the head (owner's review, 9 Dec: the crouch's "arms look broken")"""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
    bad = []
    for n in names:
        B = STYLES[n]['build']
        for name in POSES:
            if name in HANDS_UP:
                continue
            for y in yaws:
                r = person(cairo.Context(s), 0, 0, 600, n, name, yaw=y)
                hc = r.proj(r.J['headC'])
                for nm in 'RL':
                    hx, hy = r.proj(r.J['hand' + nm])[:2]
                    if math.hypot(hx - hc[0], hy - hc[1]) < B['headRy'] * r.k:
                        bad.append((n, name, y))
                        break
    return bad


def turn_report(build, expr='happy', step=3, px=900, start=0, stop=180):
    """(worst, at): a head turned from yaw start to stop (profile to profile past the front) in `step` degree steps;
    worst is the largest change between two steps over the median change. A feature that jumps (switches side, pops in,
    slides off its place) makes one step much larger than the rest; a smooth turn stays under about 3."""
    import numpy as np
    st = STYLES[build] if isinstance(build, str) else build
    B = st['build']
    H = px
    top = (stature(st) - B['headRy']) / stature(st) * H
    size = int(B['headRy'] * 2.6 * H / stature(st))
    prev, diffs = None, []
    yaws = list(range(start, stop + 1, step))
    for y in yaws:
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
        c = cairo.Context(s)
        c.set_source_rgb(1, 1, 1); c.paint()
        person(c, size / 2, size / 2 + top, H, st, 'stand', yaw=y, expr=expr)
        s.flush()
        a = np.ndarray((size, size, 4), np.uint8, s.get_data())[..., :3].astype(np.int16)
        if prev is not None:
            diffs.append(float(np.abs(a - prev).mean()))
        prev = a
    med = float(np.median(diffs)) or 1e-6
    i = int(np.argmax(diffs))
    return diffs[i] / med, yaws[i + 1]


def sheet(path, names=None):
    """the cast review sheet: every build and cast member to scale, front, three-quarter and side, with the hip
    check under each (PASS or FAIL). Prints the failures and returns their count."""
    names = names or CAST_ORDER + ['classic', 'chunky', 'graphic', 'cute']
    tallest = max(height_of(n) for n in names)
    cw, ch, cols = 240, 470, 3
    per_row = 2
    rows = (len(names) + per_row - 1) // per_row
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw * cols * per_row, ch * rows)
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    fails = 0
    for i, n in enumerate(names):
        ratio, ok = hip_report(n)
        bad = ratio > ok
        fails += bad
        if bad:
            print(f'HIP CHECK {n}: below the waist {ratio:.2f} x the waist (allowed {ok:.2f})')
        for j, yaw in enumerate((90, 35, 0)):
            x0, y0 = (i % per_row * cols + j) * cw, i // per_row * ch
            person(c, x0 + cw / 2, y0 + ch - 50, 380 * height_of(n) / tallest, n, 'stand', yaw=yaw)
        c.set_source_rgb(*((0.8, 0.1, 0.1) if bad else (0.1, 0.1, 0.12)))
        c.select_font_face('sans-serif'); c.set_font_size(15)
        c.move_to(i % per_row * cols * cw + 10, i // per_row * ch + ch - 18)
        c.show_text(f'{n}: {STYLES[n]["note"]}   hips {ratio:.2f} {"FAIL" if bad else "ok"}')
    s.write_to_png(path)
    return fails


EVERYDAY = ('sit-chair', 'sit-type', 'kneel', 'crouch', 'lean', 'carry', 'phone-ear', 'phone-look', 'arms-crossed',
            'hands-on-hips', 'point-up', 'point-at', 'thumbs-up')


def _prop(c, x0, y0, x1, y1, col, r=4):
    """a plain rounded block for the review sheets (a seat, a counter, a box, a phone)"""
    c.new_sub_path()
    c.arc(x1 - r, y0 + r, r, -math.pi / 2, 0); c.arc(x1 - r, y1 - r, r, 0, math.pi / 2)
    c.arc(x0 + r, y1 - r, r, math.pi / 2, math.pi); c.arc(x0 + r, y0 + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()
    c.set_source_rgba(*col); c.fill()


def poses_sheet(path, names=('pop-sam', 'pop-max', 'pop-iris'), yaws=(0, 60), poses=EVERYDAY):
    """the everyday-pose review sheet: sitting, typing, kneeling, crouching, leaning, carrying, on the phone, arms
    crossed, hands on hips, pointing and a thumbs-up, on three builds from the side and three-quarter, each with the
    prop placed FROM the body (the seat under the hips, the counter under the forearms, the box between the hands,
    the phone in the grip). Prints every pose that asks a joint past its limit or leaves a foot off the ground and
    returns the count."""
    cw, ch, lw = 160, 262, 80
    rows = [(n, y) for n in names for y in yaws]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(poses), 24 + ch * (len(rows) + 1))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    wood, dark = (.62, .5, .4, 1), (.2, .21, .28, 1)
    bad = 0
    for i, (n, y) in enumerate(rows):
        st = STYLES[n]
        H = 168 * height_of(n) / height_of('pop')
        gy = 24 + i * ch + ch - 26
        c.set_source_rgb(.72, .7, .64); c.set_line_width(2); c.move_to(lw, gy + 1); c.line_to(lw + cw * len(poses), gy + 1); c.stroke()
        for j, name in enumerate(poses):
            x = lw + j * cw + cw / 2 - (26 if name in ('lean', 'point-at', 'sit-type', 'carry', 'crouch') else 0)
            c.save(); c.rectangle(lw + j * cw, 24 + i * ch, cw, ch); c.clip()
            c.save(); c.translate(x, gy + 2); c.scale(H * .2, H * .028)
            c.set_source_rgba(0, 0, 0, .16); c.arc(0, 0, 1, 0, 2 * math.pi); c.fill(); c.restore()
            if name in SEATED:              # the stool goes in first, its top where seat_y says
                sy = seat_y(n, gy, H, name)
                _prop(c, x - H * .13, sy, x + H * .1, sy + 9, wood)
                _prop(c, x - H * .03, sy + 6, x + H * .0, gy, wood, 1)
            log = Log()
            r = person(c, x, gy, H, n, name, yaw=y, log=log)
            if log.clamped or log.gaps:
                bad += 1
                print(f'POSE LIMIT {n} {name} at yaw {y}:', (log.clamped + log.gaps)[0])
            for nm in 'RL':
                low = max(r.J['heel' + nm][2], r.J['toe' + nm][2])
                if name != 'kneel' and abs(low) > .02 or low > .02:
                    bad += 1
                    print(f'POSE GROUND {n} {name}: foot {nm} is {low:.3f} hu from the ground')
            if name == 'sit-type' or name == 'lean':    # the desk or counter top sits under the forearms
                ty = max(r.screen('wristR')[1], r.screen('wristL')[1], r.screen('elbowR')[1] if name == 'lean' else 0) + r.k * st['build']['wWrist'] * .55
                x0 = min(r.screen('elbowR')[0], r.screen('elbowL')[0]) + (H * .1 if name == 'sit-type' else -H * .04)
                _prop(c, x0, ty, x0 + H * .42, ty + 8, wood)
                _prop(c, x0 + H * .3, ty + 6, x0 + H * .34, gy, wood, 1)
                hand_over(c, r, 'R', None); hand_over(c, r, 'L', None)
            if name == 'carry':                         # the box sits between the palms
                bx, by, bw = held_between(r)
                w = max(bw - r.k * st['build']['hand'] * .2, H * .2)
                _prop(c, bx - w / 2, by - H * .13, bx + w / 2, by + H * .07, wood, 3)
                for nm in 'RL':
                    if r.proj(r.J['hand' + nm])[2] >= -1e-6 or bw > H * .1:
                        hand_over(c, r, nm, None)
            if name in ('phone-ear', 'phone-look'):     # the phone lies along the grip
                gx, gy2, ga, gs = grip(r, 'R')
                c.save(); c.translate(gx, gy2); c.rotate(ga + (math.pi / 2 if name == 'phone-ear' else 0))
                _prop(c, -gs * .75, -gs * .16, gs * .75, gs * .16, dark, 2)
                c.restore()
                hand_over(c, r, 'R')
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.move_to(6, 24 + i * ch + ch / 2); c.show_text(f'{n[4:] or n}')
        c.move_to(6, 24 + i * ch + ch / 2 + 16); c.show_text(f'yaw {y}')
    for j, name in enumerate(poses):
        c.set_source_rgb(.1, .1, .12); c.move_to(lw + j * cw + 6, 16); c.show_text(name)
    # the last row: a driver from two numbers, the pedal drawn from the foot and the wheel from the pose the hands hold
    i, n = len(rows), names[0]
    st = STYLES[n]
    H = 168 * height_of(n) / height_of('pop')
    gy = 24 + i * ch + ch - 26
    c.set_source_rgb(.72, .7, .64); c.move_to(lw, gy + 1); c.line_to(lw + cw * len(poses), gy + 1); c.stroke()
    for j in range(6):
        press = j / 5
        x = lw + j * cw * 2 + cw * .7
        sy = seat_y(n, gy, H, 'sit-chair')
        _prop(c, x - H * .16, sy, x + H * .1, sy + 9, wood)
        _prop(c, x - H * .16, sy - H * .3, x - H * .12, sy + 4, wood, 2)
        p = drive(st, press, steer=-80 + 160 * press)
        r = person(c, x, gy, H, n, p, yaw=0)
        px, py, pa = sole(r, 'R')
        c.save(); c.translate(px, py); c.rotate(pa)           # the pedal: a plate under the ball of the foot, on its arm
        _prop(c, -H * .05, 1, H * .05, 6, dark, 2)
        c.restore()
        c.set_source_rgba(*dark); c.set_line_width(3); c.move_to(px, py + 4); c.line_to(px + H * .12, gy - H * .16); c.stroke()
        hx, hy, hr, top, bot = wheel_of(r)                   # the wheel comes from the pose the hands are on
        c.set_line_width(H * .028); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.move_to(*top); c.line_to(*bot); c.stroke()
        c.set_line_width(H * .02); c.move_to(hx, hy); c.line_to(hx + H * .16, hy + H * .1); c.stroke()
        hand_over(c, r, 'R'); hand_over(c, r, 'L')
        c.set_source_rgb(.1, .1, .12); c.move_to(x - cw * .5, 24 + i * ch + 30); c.show_text(f'drive press {press:.1f} steer {-80 + 160 * press:.0f}')
    c.move_to(6, 24 + i * ch + ch / 2); c.show_text('driver')
    for b in pedal_report() + drive_report():
        bad += 1
        print('PEDAL CHECK', b)
    s.write_to_png(path)
    return bad


def pedal_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=20):
    """Problems of a foot on a pedal, as strings (empty when sound): pressed from 0 to 1 the heel must stay on its
    spot on the floor, the toe must go down, and no joint may pass its limit or the leg its reach."""
    bad = []
    for n in names:
        st = STYLES[n]
        heel0 = toe = None
        for i in range(steps + 1):
            p = named('sit-chair', st)
            p['footR'] = pedal_foot(st, i / steps)
            log = Log()
            r = Rig(st, p, 1.0, log)
            h, t = r.J['heelR'], r.J['toeR']
            heel0 = heel0 or h
            if log.clamped or log.gaps:
                bad.append(f'{n} press {i / steps:.2f}: {(log.clamped + log.gaps)[0]}')
            if abs(h[0] - heel0[0]) > 2.5e-3 or abs(h[2]) > 6e-3:
                bad.append(f'{n} press {i / steps:.2f}: the heel leaves its spot ({h[0] - heel0[0]:.4f}, {h[2]:.4f} hu)')
            if toe is not None and t[2] < toe - 1e-9:
                bad.append(f'{n} press {i / steps:.2f}: the toe goes up while the pedal goes down')
            toe = t[2]
    return bad


HAND_ARMS = [('down', dict(flex=4, abd=8, elbow=12)), ('forward', dict(flex=80, abd=6, elbow=10)),
             ('bent', dict(flex=20, abd=8, elbow=95)), ('up', dict(flex=165, abd=18, elbow=8))]


def hand_report(names=('pop', 'pop-max', 'pop-iris', 'cute')):
    """Thumbs on the wrong side, as a list of strings (empty when sound): a hanging hand's thumb is on the side the
    person faces, a forearm held level has its thumb on top, a raised arm's thumb is toward the back, and the left
    hand is the right hand's mirror image in a front view."""
    bad = []
    for n in names:
        st = STYLES[n]
        for yaw, fwd in ((0, 1), (180, -1)):
            for an, want in (('down', (fwd, 0)), ('bent', (0, -1)), ('up', (-fwd, 0))):
                arm = dict(HAND_ARMS)[an]
                r = Rig(st, pose(yaw=yaw, armR=dict(arm), armL=dict(arm), handR='open', handL='open'), 1.0)
                for nm in 'RL':
                    t = r.T[nm][1]
                    sx = (t[0] * math.cos(rad(yaw)) - t[1] * math.sin(rad(yaw)), t[2])
                    if sx[0] * want[0] + sx[1] * want[1] < .5:
                        bad.append(f'{n} hand {nm}, arm {an}, yaw {yaw}: the thumb points {sx[0]:.2f}, {sx[1]:.2f} on screen')
        for an, arm in HAND_ARMS:
            r = Rig(st, pose(yaw=90, armR=dict(arm), armL=dict(arm), handR='open', handL='open'), 1.0)
            if abs(r.thumb_lat('R') + r.thumb_lat('L')) > 1e-6:
                bad.append(f'{n} arm {an}: the left hand is not the mirror of the right in a front view')
    return bad


def hands_sheet(path, names=('pop-sam',), yaws=(0, 180, 60, 120)):
    """the hand review sheet: every hand shape (open, fist, point, thumb, grip, flat, and the default mitten) at four
    arm angles, facing right and left and three-quarter both ways (both hands show), drawn large; a last row shows a
    hand closing from open to a fist in eased steps. Prints the thumb check's findings and returns their count."""
    shapes = ['open', 'fist', 'point', 'thumb', 'grip', 'flat', None]
    cw, ch, lw = 230, 190, 120
    rows = [(n, y, a) for n in names for y in yaws for a in HAND_ARMS]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(shapes), 24 + ch * (len(rows) + 1))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    H = 420

    def cell(i, j, yaw, arm, shape, n):
        x0, y0 = lw + j * cw, 24 + i * ch
        c.save(); c.rectangle(x0 + 2, y0 + 2, cw - 4, ch - 4); c.clip()
        r = Rig(STYLES[n], pose(yaw=yaw, armR=dict(arm), armL=dict(arm)), H / stature(STYLES[n]))
        hx = (r.screen('handR')[0] + r.screen('handL')[0]) / 2
        hy = (r.screen('handR')[1] + r.screen('handL')[1]) / 2
        person(c, x0 + cw / 2 - hx * .93, y0 + ch / 2 - hy * .95, H, n, 'stand', yaw=yaw, armR=dict(arm), armL=dict(arm),
               handR=shape, handL=shape)
        c.restore()
    for i, (n, y, (an, arm)) in enumerate(rows):
        for j, sh in enumerate(shapes):
            cell(i, j, y, arm, sh, n)
        c.set_source_rgb(.1, .1, .12); c.move_to(6, 24 + i * ch + ch / 2); c.show_text(f'yaw {y}')
        c.move_to(6, 24 + i * ch + ch / 2 + 16); c.show_text(f'arm {an}')
    i = len(rows)
    for j in range(len(shapes)):
        u = smooth(j / (len(shapes) - 1))
        cell(i, j, 0, dict(HAND_ARMS)['bent'], ('open', 'fist', u), names[0])
    c.set_source_rgb(.1, .1, .12); c.move_to(6, 24 + i * ch + ch / 2); c.show_text('open to fist')
    for j, sh in enumerate(shapes):
        c.move_to(lw + j * cw + 6, 16); c.show_text(sh or 'mitten (default)')
    s.write_to_png(path)
    bad = hand_report()
    for b in bad[:12]:
        print('HAND CHECK', b)
    return len(bad)


TURN_MAX = 3.0
SCENES = ('late-night-desk', 'server-room', 'terminal', 'pitch-stage', 'call-grid', 'standup-circle')


def scene_sheet(path, names=None, slugs=SCENES, brand=None, scale=.5):
    """the cast standing in a row in front of several scenes (wide framing), every person drawn with rim='auto'.
    Each person's head must stand out from the place behind it (edge contrast at least RIM_MIN, after the rim);
    prints and returns the failures. Under each scene: who needed a rim to read."""
    import os
    import numpy as np
    import types
    from . import scenes as SC, render, style, core as C
    names = names or CAST_ORDER
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    tallest = max(height_of(n) for n in names)
    rows, fails = [], 0
    for slug in slugs:
        sc = SC.load(slug)
        got = []

        def shot(ctx, t, sc=sc, got=got):
            sc.back(ctx, t, 0.0)
            gap = C.W / (len(names) + 1)
            for i, n in enumerate(names):
                r = person(ctx, gap * (i + 1), C.H * .97, C.H * .5 * height_of(n) / tallest, n, 'stand', yaw=90 - 25 * (i % 3 - 1),
                           expr='happy', rim='auto')
                got.append((n, r.edge_raw, r.edge))
        render._film = types.SimpleNamespace(DUR=2.0, SHOTS=[(0.0, 2.0, shot)], _dir=root)
        fr = render.frame(1.0, scale, finish=False)
        lit = [n for n, a, b in got if a < RIM_MIN]
        for n, a, b in got:
            if b < RIM_MIN:
                fails += 1
                print(f'READ CHECK {slug} {n}: the head stands out {b:.2f} from the place (allowed {RIM_MIN})')
        rows.append((slug, fr, lit, [n for n, a, b in got if b < RIM_MIN]))
    h, w = rows[0][1].shape[:2]
    cap = 26
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, (h + cap) * len(rows))
    c = cairo.Context(out)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(15)
    for i, (slug, fr, lit, bad) in enumerate(rows):
        img = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, w, h)
        c.set_source_surface(img, 0, i * (h + cap) + cap); c.paint()
        c.set_source_rgb(*((0.8, 0.1, 0.1) if bad else (0.1, 0.1, 0.12)))
        c.move_to(8, i * (h + cap) + 18)
        c.show_text(f'{slug}   rim light on: {", ".join(n.replace("pop-", "") for n in lit) or "nobody"}'
                    + (f'   FAIL: {", ".join(bad)}' if bad else '   all read'))
    out.write_to_png(path)
    return fails


def feature_report(names=None):
    """every cast member's eyes, mouth and brows against the skin (contrast at least FEATURE_MIN); prints failures"""
    bad = 0
    for n in names or CAST_ORDER + list(ORDER):
        pal = STYLES[n]['palette']
        skin = hexc(pal['skin'])
        brows = STYLES[n]['face'].get('brows', True)
        for what, col in (('eyes and mouth', face_ink(pal)), ('brows', face_ink(pal, 'brow') if brows else None)):
            if col is None:
                continue
            k = contrast(col, skin)
            if k < FEATURE_MIN:
                bad += 1
                print(f'FACE CHECK {n}: {what} on the skin {k:.2f} (allowed {FEATURE_MIN})')
    return bad


def head_picture(style, yaw=90, expr='neutral', ry=48, hat=None):
    """one head alone on white as a pixel array (height, width, BGR), its middle in the middle of the picture and its
    half height `ry` pixels: for the checks that read a drawn face"""
    import numpy as np
    st = dict(STYLES[style] if isinstance(style, str) else style)
    if hat:
        st['hat'] = hat
    k = ry / st['build']['headRy']
    p = default_pose()
    p['yaw'] = yaw
    n = int(ry * 4.4)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, n, n)
    c = cairo.Context(s)
    c.set_source_rgb(1, 1, 1); c.paint()
    rig, hc = Rig(st, p, k), (n / 2, n / 2)
    clipped = hat_clip(c, rig, hc)
    draw_head(c, rig, hc, expr if isinstance(expr, dict) else EXPR[expr])
    if clipped:
        c.restore()
    draw_hat(c, rig, hc)
    s.flush()
    return np.ndarray((n, n, 4), np.uint8, s.get_data())[..., :3].astype(np.int16)


def face_drawing_report(names=None, exprs=None, frames=8):
    """what a face must keep while it changes and turns; returns the failures as text:
    an eye is never missing on the way from one expression to another (it vanished for three frames in every change
    into a laugh); in a side view the mouth is as solid as from the front (it was half see-through in every walk);
    a far eye goes out over the face's edge, it does not end as a dark line inside it;
    the side view is a drawing of its own, with a nose that stands out in front of the brow, the lips and the chin;
    no hair shows above a hat (a quiff stood on top of the crown)."""
    import numpy as np
    names = names or CAST_ORDER + ['classic', 'chunky', 'graphic', 'cute']
    out = []
    ry = 48
    mid = int(ry * 4.4) / 2

    def eye_ink(a, F, B, skin):
        # the pixels round each eye that are not skin, above the cheek and under the brow
        rx = ry * B['headRx'] / B['headRy']
        got = []
        for sd in (-1, 1):
            ex = mid + sd * eye_x(math.sin(rad(F['eyeAz']))) * rx
            ey = mid + ry * F['eyeY']
            w, h = rx * F['eyeR'] * 1.3, ry * F['eyeR'] * 1.15
            box = a[int(ey - h):int(ey + h) + 1, int(ex - w):int(ex + w) + 1]
            got.append(int((np.abs(box - skin).sum(axis=2) > 90).sum()))
        return got
    for n in ('pop', 'graphic', 'cute'):
        st = STYLES[n]
        skin = np.array([round(v * 255) for v in hexc(st['palette']['skin'])[:3]][::-1])
        for a_, b_ in [('neutral', e) for e in (exprs or EXPR)] + [('laugh', 'surprised'), ('wink', 'happy')]:
            ink = [eye_ink(head_picture(st, 90, expr_at([(-1, a_), (0, b_)], .35 * i / frames)), st['face'], st['build'], skin)
                   for i in range(frames + 1)]
            for sd in (0, 1):
                low = min(v[sd] for v in ink)
                if low < .3 * min(ink[0][sd], ink[-1][sd]):
                    out.append(f'{n}: an eye is gone on the way from {a_} to {b_} ({low} px of ink)')
    for n in names:
        st = STYLES[n]
        F = st['face']
        if facial_of(F) is None:
            # the darkest of the open mouth in profile against the same mouth from the front
            dark = [int(head_picture(st, y, 'laugh')[int(mid + ry * F['mouthY'] * .8):int(mid + ry * 1.0)].sum(axis=2).min())
                    for y in (90, 0)]
            if dark[1] > dark[0] + 60:
                out.append(f'{n}: the mouth is see-through in a side view ({dark[1]} against {dark[0]})')
        for y in range(20, 60):                       # the far eye, all but gone, is at the face's edge or past it
            a = rad(y - F['eyeAz'])
            fore = eye_fore(math.sin(a))
            o = head_outline(F, math.cos(rad(y)), 0.0) if .07 < fore < .25 else None
            if o and eye_x(math.cos(a), fore) < max(x for x, y_ in o if abs(y_ - F['eyeY']) < .06) - .03:
                out.append(f'{n} at yaw {y}: the far eye ends as a thin line inside the face')
        o = head_outline(F, 1.0, 0.0)
        if o is None:
            out.append(f'{n}: no side drawing of the head')
        elif F['nose'] != 'none':
            def front(y0, y1):
                return max(x for x, y in o if y0 <= y <= y1)
            ny = F.get('noseY', .28)
            nose = front(ny - .12, ny + .12)
            if nose < max(front(-.5, F['eyeY'] - .1), front(F['mouthY'], .95)) + .04:
                out.append(f'{n}: in profile the nose does not stand out of the face ({nose:.2f})')
        if F['hair'] != 'bald':
            pink = {**st, 'palette': {**st['palette'], 'hair': '#FF00FF'}}       # what changes with the hair's colour is hair
            for hat in ('panama', 'top'):
                rig = Rig({**st, 'hat': hat}, default_pose(), ry / st['build']['headRy'])
                above = int(hat_seat(rig, (mid, mid))[0] - ry * .12)
                for y in (90, 35, 0, -90):
                    a, b = (head_picture(q, y, hat=hat)[:above] for q in (st, pink))
                    k = int((np.abs(a - b).sum(axis=2) > 60).sum())
                    if k > 3:
                        out.append(f'{n}: hair above the {hat} hat at yaw {y} ({k} px)')
    return out


def heads_sheet(path, names=None, yaws=(0, 45, 90, 135, 180, 270), cell=200):
    """every head (a row per build and cast member, its hairstyle under the name) from one side, three quarters,
    the front, three quarters, the other side and behind, all at the same head size: hair on the sides of the head
    and over the ears, hairlines, ears and hanging hair at every angle"""
    names = names or list(dict.fromkeys(list(ORDER) + CAST_ORDER))
    lab = 150
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lab + cell * len(yaws), 30 + cell * len(names))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(15)
    tmp = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
    for j, y in enumerate(yaws):
        c.set_source_rgb(.1, .1, .12); c.move_to(lab + j * cell + cell / 2 - 25, 21); c.show_text(f'yaw {y}')
    for i, n in enumerate(names):
        st = STYLES[n]
        H = cell * .32 / st['build']['headRy'] * stature(st)
        c.set_source_rgb(.1, .1, .12)
        c.move_to(8, 30 + i * cell + cell / 2); c.show_text(n)
        c.move_to(8, 30 + i * cell + cell / 2 + 20); c.show_text(st['face']['hair'])
        for j, y in enumerate(yaws):
            r = person(tmp, 0, 0, H, n, 'stand', yaw=y)
            hx, hy, _ = r.proj(r.J['headC'])
            x0, y0 = lab + j * cell, 30 + i * cell
            c.save(); c.rectangle(x0 + 1, y0 + 1, cell - 2, cell - 2); c.clip()
            c.set_source_rgb(1, 1, 1); c.paint()
            person(c, x0 + cell / 2 - hx, y0 + cell * .48 - hy, H, n, 'stand', yaw=y)
            c.restore()
    s.write_to_png(path)


def side_hair_report(names=None, yaws=(90, 60, 120)):
    """every head with hair, seen from the front and a little turned: the side of the head beside the temple (above
    the ear, just inside the outline) must be hair, not skin. A hairline that drops only right at the outline reads
    as shaved sides (owner, 11 Dec). Bald heads and the mullet (short at the sides on purpose) are skipped.
    Prints failures and returns their count."""
    import numpy as np
    bad = 0
    for n in names or dict.fromkeys(list(ORDER) + CAST_ORDER):
        st = STYLES[n]
        hs = st['face']['hair']
        if hs in ('bald', 'mullet'):
            continue
        B, pal = st['build'], st['palette']
        size = 240
        H = size * .32 / B['headRy'] * stature(st)
        tmp = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
        for y in yaws:
            sides = (-1, 1) if y == 90 else ((-1,) if y < 90 else (1,))   # turned: the near side; the far one shows the temple
            r = person(tmp, 0, 0, H, n, 'stand', yaw=y)
            hx, hy, _ = r.proj(r.J['headC'])
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
            c = cairo.Context(s)
            c.set_source_rgb(1, 1, 1); c.paint()
            ox, oy = size / 2 - hx, size / 2 - hy
            person(c, ox, oy, H, n, 'stand', yaw=y)
            s.flush()
            a = np.ndarray((size, size, 4), np.uint8, s.get_data())[..., 2::-1].astype(float) / 255
            rx, ry = B['headRx'] * r.k, B['headRy'] * r.k
            skin = np.array(hexc(pal['skin'])[:3])
            hair = np.array(hexc(pal['hair'])[:3])
            if hs == 'buzz':
                hair = np.array(mix(hexc(pal['hair']), hexc(pal['skin']), .4)[:3])
            for side in sides:
                px, py = int(size / 2 + side * rx * .94), int(size / 2 - ry * .25)
                win = a[py - 3:py + 4, px - 3:px + 4].reshape(-1, 3)    # a 7 px patch: a curl's mark is not skin
                if (np.abs(win - skin).sum(1) < np.abs(win - hair).sum(1)).mean() > .5:
                    bad += 1
                    print(f'HAIR CHECK {n} ({hs}) at yaw {y}: bare skin on the {"left" if side < 0 else "right"} '
                          f'side of the head above the ear')
    return bad


def speech_sheet(path, names=('pop-sam', 'pop-mei', 'pop-zola', 'pop-tom'), exprs=('neutral', 'happy', 'sad'),
                 yaws=(90, 40)):
    """the mouth review sheet: every viseme (columns) on a few builds, expressions and head turns (rows)"""
    vis = list(VISEMES)
    rows = [(n, e, y) for n in names for e, y in zip(exprs, (90, 40, 140))]
    cw, ch, lw = 140, 140, 170
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(vis), 24 + ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for i, (n, e, y) in enumerate(rows):
        B = STYLES[n]['build']
        H = 600 * height_of(n) / height_of('pop')
        top = (height_of(n) - B['headRy']) / height_of(n) * H
        for j, v in enumerate(vis):
            x0, y0 = lw + j * cw, 24 + i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            person(c, x0 + cw / 2, y0 + ch * .5 + top, H, n, 'stand', yaw=y, expr=talk(e, v))
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.move_to(8, 24 + i * ch + ch / 2); c.show_text(f'{n} {e} {y}')
    for j, v in enumerate(vis):
        c.set_source_rgb(.1, .1, .12); c.move_to(lw + j * cw + 6, 17); c.show_text(v)
    s.write_to_png(path)


PAIRS = [('pop-kenji', 'pop-lena'), ('pop-mei', 'pop-iris'), ('pop-priya', 'pop-jake'), ('pop-arjun', 'pop-tom'),
         ('pop-kofi', 'pop-rui'), ('pop-zola', 'pop'), ('pop-dre', 'pop-max')]


def pairs_sheet(path, pairs=PAIRS, yaws=(90, 55, 20)):
    """two people side by side, head close-ups from the front, three-quarter and near profile: do they read as
    different people from different backgrounds (eyes, brows, nose, cheeks, lips, hair, skin), with no feature
    pushed into a caricature?"""
    cw, ch, gap = 170, 200, 30
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw * 6 + gap, ch * len(pairs))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for i, pair in enumerate(pairs):
        for k, n in enumerate(pair):
            B = STYLES[n]['build']
            H = 600 * height_of(n) / height_of('pop')
            top = (height_of(n) - B['headRy']) / height_of(n) * H
            for j, y in enumerate(yaws):
                x0, y0 = (k * 3 + j) * cw + k * gap, i * ch
                c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
                person(c, x0 + cw / 2, y0 + ch * .5 + top, H, n, 'stand', yaw=y, expr='neutral' if j == 1 else 'happy')
                c.restore()
            c.set_source_rgb(.1, .1, .12); c.move_to(k * (3 * cw + gap) + 4, i * ch + 15)
            c.show_text(f'{n}: {STYLES[n]["note"]}')
    s.write_to_png(path)


ARM_POSES = [('down', {}), ('out', dict(flex=0, abd=90, elbow=5)), ('up', dict(flex=170, abd=15, elbow=5)),
             ('forward', dict(flex=90, abd=5, elbow=5)), ('back', dict(flex=-45, abd=10, elbow=10)),
             ('hands on hips', dict(flex=10, abd=45, elbow=110, twist=60)), ('across', dict(flex=60, abd=0, elbow=70, twist=-40))]


def arms_sheet(path, names=('pop-sam', 'pop-max', 'pop-iris'), yaws=(90, 45, 10, -60)):
    """the shoulder review sheet: arms down, out, up, forward, back, on the hips and across the body, from four
    angles, on a long-sleeved, a short-sleeved and a full-figured build (neck to shoulder line, the cap, sleeves)"""
    cw, ch = 200, 270
    rows = [(n, y) for n in names for y in yaws]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw * len(ARM_POSES), 22 + ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for i, (n, y) in enumerate(rows):
        H = 470 * height_of(n) / height_of('pop')
        for j, (nm, arm) in enumerate(ARM_POSES):
            x0, y0 = j * cw, 22 + i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            kw = dict(armR=dict(arm), armL=dict(arm)) if arm else {}
            person(c, x0 + cw / 2, y0 + 25 + H, H, n, 'stand', yaw=y, **kw)
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.move_to(4, 22 + i * ch + 14); c.show_text(f'{n} {y}')
    for j, (nm, _) in enumerate(ARM_POSES):
        c.set_source_rgb(.1, .1, .12); c.move_to(j * cw + 6, 15); c.show_text(nm)
    s.write_to_png(path)


HAIR_ROWS = ('pop-tom', 'pop', 'pop-kenji', 'pop-jake', 'pop-rui', 'pop-zola', 'pop-lena', 'pop-priya', 'pop-nana',
             'pop-mei', 'pop-kofi', 'pop-dre')


def hair_sheet(path, names=HAIR_ROWS, frames=14, dur=1.6):
    """hair in motion, one row per hairstyle: each head turns from the side, past the front and the other side to
    the back (turn_yaw over 0.9 s) and settles, a frame every dur/frames seconds. Every piece must grow from the
    head at every angle (behind it when it is behind), and hanging hair swings after the head and comes to rest."""
    cw, ch = 130, 180
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 110 + cw * frames, ch * len(names))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for i, n in enumerate(names):
        B = STYLES[n]['build']
        H = 520 * height_of(n) / height_of('pop')
        top = (height_of(n) - B['headRy']) / height_of(n) * H
        for j in range(frames):
            t = j * dur / frames
            yaw = turn_yaw(t, .1, 0, 270, .9)
            sw = swing_at(lambda tt: turn_yaw(tt, .1, 0, 270, .9), t)
            x0, y0 = 110 + j * cw, i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            person(c, x0 + cw / 2, y0 + ch * .42 + top, H, n, 'stand', yaw=yaw, expr='happy', swing=sw)
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.move_to(6, i * ch + ch / 2); c.show_text(STYLES[n]['face']['hair'])
        c.move_to(6, i * ch + ch / 2 + 16); c.show_text(n)
    s.write_to_png(path)


FRONT_ROWS = [('suit', 'pop-bruno'), ('suit', 'pop-arjun'), ('suit', 'pop-kenji'), ('suit', 'pop-priya'),
              ('jacket', 'pop-kofi'), ('jacket', 'pop-priya'), ('open-shirt', 'pop-rui'), ('open-shirt', 'pop-bruno')]
FRONT_YAWS = (15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165)
FRONT_POSES = ('stand', 'cheer', 'arms-crossed')


def _edge_x(outline, y):
    """the torso outline's left and right x at screen height y (None above or below it)"""
    xs = []
    for (x0, y0), (x1, y1) in zip(outline, outline[1:] + outline[:1]):
        if (y0 - y) * (y1 - y) <= 0 and y0 != y1:
            xs.append(x0 + (x1 - x0) * (y - y0) / (y1 - y0))
    return (min(xs), max(xs)) if len(xs) >= 2 else None


def front_inside(rig):
    """for one drawn figure: how deep inside the torso's outline the tie or the opening's middle runs, as a share of
    the outline's half width at that height (1 when there is no front to measure)"""
    inside = 1.0
    for name, poly in rig.front_polys:
        if name not in ('tie', 'shirt'):
            continue
        ys = [y for _, y in poly]
        h = max(ys) - min(ys)
        for f in (.35, .65):                     # the piece's middle, at two heights down it
            y = min(ys) + h * f
            e = _edge_x(rig.front_ref['outline'], y)
            row = [x for x, yy in poly if abs(yy - y) < h * .2]
            if e and row:
                mid = (min(row) + max(row)) / 2
                inside = min(inside, min(mid - e[0], e[1] - mid) / max((e[1] - e[0]) / 2, 1e-9))
    return inside


def tie_outside(rig):
    """how far (px) the tie reaches past the shirt's V it hangs in, at worst: over 0 it lies on the jacket's closed
    front (owner, 14 Dec: "his tie appearing on top of his coat")"""
    polys = dict(rig.front_polys)
    if 'tie' not in polys or 'shirt' not in polys:
        return 0.0
    worst = 0.0
    for x, y in polys['tie']:
        e = _edge_x(polys['shirt'], y)
        worst = max(worst, (e[0] - x) if e and x < e[0] else (x - e[1]) if e and x > e[1] else 0.0 if e else 99.0)
    return worst


def front_problems(rows=None, yaws=FRONT_YAWS, poses=FRONT_POSES, inside_min=None):
    """The clothes' front (a suit's V, lapels and tie, a jacket's or an open shirt's opening) in every view and pose:
    the tie or the opening's middle runs inside the torso's outline (at least FRONT_INSIDE of the half width). Placed
    by angle on a round section, in a turned view it ran out to the silhouette and along it, the lapels lying over
    the shoulder like a sash (owner, 14 Dec: "they look like collars facing the camera straight, but they're actually
    on their sides"), and the tie stays inside the V (tie_outside). Returns a list of (outfit, build, pose, yaw,
    inside), inside -1 for a tie past the V."""
    lim = FRONT_INSIDE if inside_min is None else inside_min
    out = []
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 600)
    for o, n in rows or FRONT_ROWS:
        st = copy.deepcopy(STYLES[n]); st['outfit'] = o
        for pz in poses:
            for yaw in yaws:
                r = person(cairo.Context(s), 200, 580, 560, st, pz, yaw=yaw, t=0)
                if getattr(r, 'front_polys', None):
                    v = front_inside(r)
                    if v < lim:
                        out.append((o, n, pz, yaw, round(v, 2)))
                    if tie_outside(r) > 1.5:
                        out.append((o, n, pz, yaw, -1.0))     # -1: the tie past the V, over the jacket
    return out


def shoulder_problems(rows=None, yaws=(5, 15, 165, 175), drop=SHOULDER_DROP):
    """Side on, a hanging arm's top sits under the slope from the neck: no more than -drop hu above the neck's
    base. Level with it, the sleeve's dome stood beside the neck with the neck dipping between, a front neckline on a
    side view (owner, 14 Dec: "not forgetting the shapes of shoulders"). Returns (outfit, build, yaw, hu below)."""
    out = []
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 400, 600)
    for o, n in rows or FRONT_ROWS + [('tee', 'pop-sam'), ('longsleeve', 'pop-lena'), ('hoodie', 'pop-dre'), ('tank', 'pop-ana')]:
        st = copy.deepcopy(STYLES[n]); st['outfit'] = o
        for yaw in yaws:
            below = []
            for t in (0, 1.2, 2.4, 3.6):         # through a breath: it lifts the shoulders
                r = person(cairo.Context(s), 200, 580, 560, st, 'stand', yaw=yaw, t=t)
                ny = r.proj(r.J['neckB'])[1]
                near = 'R' if r.proj(r.J['shR'])[2] > r.proj(r.J['shL'])[2] else 'L'
                below.append((getattr(r, 'cap_top', {}).get(near, ny) - ny) / r.k)
            if min(below) < drop:
                out.append((o, n, yaw, round(min(below), 3)))
    return out


def shoulder_selftest():
    """shoulder_problems must catch the old side-on shoulder (no drop): True when it does"""
    global SIDE_CAP_DROP
    keep = SIDE_CAP_DROP
    SIDE_CAP_DROP = 0.0
    try:
        return bool(shoulder_problems(rows=[('tee', 'pop-sam')], yaws=(10,)))
    finally:
        SIDE_CAP_DROP = keep


def front_selftest():
    """front_problems must catch the old placement (by angle, round, no lapel cover): True when it does"""
    global FRONT_BY_ANGLE, LAPEL_COVER, FRONT_IN
    keep = FRONT_BY_ANGLE, LAPEL_COVER, FRONT_IN
    FRONT_BY_ANGLE, LAPEL_COVER, FRONT_IN = True, 0.0, 1.0
    try:
        return bool(front_problems(rows=[('suit', 'pop-bruno')], poses=('stand',), yaws=(15, 165)))
    finally:
        FRONT_BY_ANGLE, LAPEL_COVER, FRONT_IN = keep


OUTFIT_ROWS = [('tee', 'pop-sam'), ('tank', 'pop-ana'), ('longsleeve', 'pop-lena'), ('sweater', 'pop-tom'),
               ('hoodie', 'pop-dre'), ('layered', 'pop-jake'), ('open-shirt', 'pop-rui'), ('jacket', 'pop-kenji'),
               ('suit', 'pop-arjun'), ('suit+sash', 'pop-tom'),
               ('suit+panama+high', 'pop-kenji'), ('suit+bowler', 'pop-bruno'), ('suit+top', 'pop-rui'),
               ('tee+party', 'pop-zola')]


def outfits_sheet(path, rows=None):
    """the clothing review sheet: every outfit (a row, on a cast member) from the front, three quarters, the side
    and behind, then an arm across the chest, both arms up and hands on the hips (sleeves, cuffs, the open front)"""
    rows = rows or OUTFIT_ROWS
    cols = [(90, 'stand', {}), (45, 'stand', {}), (0, 'stand', {}), (-90, 'stand', {}),
            (60, 'stand', dict(armR=dict(ARM_POSES[6][1]))), (90, 'cheer', {}),
            (90, 'stand', dict(armR=dict(ARM_POSES[5][1]), armL=dict(ARM_POSES[5][1])))]
    cw, ch, lw = 170, 330, 150
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(cols), ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(14)
    for i, (o, n) in enumerate(rows):
        st = copy.deepcopy(STYLES[n])
        st['outfit'] = o.split('+')[0]
        for extra in o.split('+')[1:]:           # suit+sash, suit+panama+high: a sash, a hat, a high collar
            if extra == 'sash':
                st['sash'] = True
            elif extra in HATS:
                st['hat'] = extra
            elif extra == 'high':
                st['collar'] = 'high'
        for j, (yaw, pose, kw) in enumerate(cols):
            x0, y0 = lw + j * cw, i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            hh = 290 * (.8 if st.get('hat') else 1.0)     # room above for the hat's crown
            person(c, x0 + cw / 2, y0 + ch - 14, hh * height_of(n) / height_of('pop'), st, pose, yaw=yaw, expr='happy', **kw)
            c.restore()
        c.set_source_rgb(.1, .1, .12)
        c.move_to(8, i * ch + ch / 2); c.show_text(o)
        c.move_to(8, i * ch + ch / 2 + 18); c.show_text(n[4:])
    s.write_to_png(path)


FACIAL_ROWS = [('stubble', 'pop-jake'), ('mustache', 'pop-tom'), ('goatee', 'pop-rui'), ('beard', 'pop-arjun'),
               ('long-beard', 'pop-bruno'), ('beard', 'pop-kofi')]


def facial_sheet(path, rows=None):
    """the facial-hair review sheet: each kind (a row, on a cast member) with expressions, speech mouths (AA, OO,
    FV, EE) and a head turn from three quarters to the side and behind"""
    rows = rows or FACIAL_ROWS
    cols = [(90, 'neutral'), (90, 'laugh'), (90, 'shocked'), (90, ('happy', 'AA')), (90, ('neutral', 'OO')),
            (90, ('neutral', 'FV')), (90, ('happy', 'EE')), (55, 'happy'), (20, 'happy'), (0, 'neutral'), (150, 'sad'),
            (-90, 'neutral')]
    cw, ch, lw = 140, 200, 120
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(cols), 24 + ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for j, (yaw, e) in enumerate(cols):
        c.set_source_rgb(.1, .1, .12); c.move_to(lw + j * cw + 6, 17)
        c.show_text(e if isinstance(e, str) else '%s %s' % e)
    for i, (fa, n) in enumerate(rows):
        st = copy.deepcopy(STYLES[n])
        st['face']['facial'] = fa
        B = st['build']
        H = 560 * height_of(n) / height_of('pop')
        top = (height_of(n) - B['headRy']) / height_of(n) * H
        for j, (yaw, e) in enumerate(cols):
            x0, y0 = lw + j * cw, 24 + i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            ex = talk(*e) if isinstance(e, tuple) else e
            person(c, x0 + cw / 2, y0 + ch * .36 + top, H, st, 'stand', yaw=yaw, expr=ex)
            c.restore()
        c.set_source_rgb(.1, .1, .12)
        c.move_to(8, 24 + i * ch + ch / 2); c.show_text(fa)
        c.move_to(8, 24 + i * ch + ch / 2 + 18); c.show_text(n[4:])
    s.write_to_png(path)


def face_sheet(path, names=None, exprs=None, yaw=90):
    """the expression review sheet: every expression in EXPR (columns) on every build (rows), heads close up."""
    names = names or CAST_ORDER + ['classic', 'chunky', 'graphic', 'cute']
    exprs = exprs or list(EXPR)
    cw, ch, lw = 150, 150, 110
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(exprs), 24 + ch * len(names))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    for i, n in enumerate(names):
        B = STYLES[n]['build']
        H = 640 * height_of(n) / height_of('pop')
        top = (height_of(n) - B['headRy']) / height_of(n) * H
        for j, e in enumerate(exprs):
            x0, y0 = lw + j * cw, 24 + i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            person(c, x0 + cw / 2, y0 + ch * .5 + top, H, n, 'stand', yaw=yaw, expr=e)
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.move_to(8, 24 + i * ch + ch / 2); c.show_text(n)
    for j, e in enumerate(exprs):
        c.set_source_rgb(.1, .1, .12); c.move_to(lw + j * cw + 6, 17); c.show_text(e)
    s.write_to_png(path)


def turn_sheet(path, names=None, exprs=('happy', 'wink', 'scared'), step=15):
    """the head-turn review sheet: each build turned from profile to profile, one row per build and expression,
    with the turn check (worst step over the median step, allowed TURN_MAX) printed on each row. Returns failures."""
    names = names or CAST_ORDER + ['classic', 'chunky', 'graphic', 'cute']
    yaws = list(range(0, 181, step))
    cw, ch, lw = 120, 140, 200
    rows = [(n, e) for n in names for e in exprs]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * len(yaws), 24 + ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(.95, .94, .9); c.paint()
    c.select_font_face('sans-serif'); c.set_font_size(13)
    fails = 0
    for i, (n, e) in enumerate(rows):
        B = STYLES[n]['build']
        H = 560 * height_of(n) / height_of('pop')
        top = (height_of(n) - B['headRy']) / height_of(n) * H
        for j, y in enumerate(yaws):
            x0, y0 = lw + j * cw, 24 + i * ch
            c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
            person(c, x0 + cw / 2, y0 + ch * .5 + top, H, n, 'stand', yaw=y, expr=e)
            c.restore()
        worst, at = max(turn_report(n, e), turn_report(n, e, start=-90, stop=0))      # past the front, then to the back
        bad = worst > TURN_MAX
        fails += bad
        if bad:
            print(f'TURN CHECK {n} {e}: one step changes {worst:.1f} x the median at yaw {at} (allowed {TURN_MAX})')
        c.set_source_rgb(*((0.8, 0.1, 0.1) if bad else (0.1, 0.1, 0.12)))
        c.move_to(8, 24 + i * ch + ch / 2 - 8); c.show_text(f'{n} {e}')
        c.move_to(8, 24 + i * ch + ch / 2 + 10); c.show_text(f'turn {worst:.2f} {"FAIL" if bad else "ok"}')
    for j, y in enumerate(yaws):
        c.set_source_rgb(.1, .1, .12); c.move_to(lw + j * cw + 6, 17); c.show_text(f'yaw {y}')
    s.write_to_png(path)
    return fails


# ================================================================ actions: a hand put on a point, the checks of a move
# Round 2: stairs down and whole flights, moves with weight, everyday actions. Every move is a pose for u = 0..1
# (or for a distance, like walk) that says where it touches things: '_planted' lists the points that rest on the
# floor or on a fixed thing ((label, joint, height or None)), '_touch' the joints that must lie on a target
# ({label: (joint, (f, s, y))}); action_report() checks both on every build.
TOUCH_TOL = .025     # a hand counts as ON its target within this many hu (about 3 px on a person 600 px tall)


def _arm_fk(r0, nm, a, wrist=0.0, hand_dir=None):
    """where the elbow and hand of arm nm land for the angles a = (flex, abd, elbow, twist) on a solved rig r0, the
    way Rig.solve places them (limits, the clearance from the torso, the hand's bend): (elbow, wrist, hand)"""
    B = r0.st['build']
    side = 1 if nm == 'R' else -1
    S, lean = r0.J['sh' + nm], r0.lean
    fw = clamp(a[0], *LIMITS['shoulder']) + lean
    abd = clamp(a[1], *LIMITS['abduct'])
    el, tw = clamp(a[2], *LIMITS['elbow']), clamp(a[3], *LIMITS['twist'])
    abd = max(abd, r0.clear_abd(S, fw, abd, side, lean))
    E = v_add(S, v_scale(limb_dir(fw, abd, side), B['upper']))
    W = v_add(E, v_scale(forearm_dir(fw, abd, el, tw, side), B['fore']))
    hd = forearm_dir(fw, abd, el + 8 + wrist, tw, side) if hand_dir is None else v_scale(hand_dir, 1 / max(v_len(hand_dir), 1e-9))
    return E, W, v_add(W, v_scale(hd, B['hand'] * .55))


def arm_to(style, p, nm, target, pole=(-.2, 1.0, .5), part='hand', wrist=None, fallback=True):
    """Pose arm 'R' or 'L' of pose p so that its hand (part='hand': the middle of the palm; 'wrist') lies on a 3D
    point of the body frame (f forward, s to the body's own right, y down, the ground 0; hu). The elbow points
    toward `pole` (f, out, down: out is away from the body on that arm's side); the upper arm never crosses the
    middle (a forearm does that by turning in: a hand on the face, arms across the chest), and every angle stays
    inside its limit. Changes p in place and returns how far the hand misses (0 when it reaches). Keeps the arm's
    'pron', 'wrist' and the hand's shape. fallback=False keeps this pole even where it falls short (a move that
    solves every frame: a pole that only nearly reaches flipped frame by frame to another elbow)."""
    arm = {**default_pose()['arm' + nm], **(p.get('arm' + nm) or {})}
    if wrist is not None:
        arm['wrist'] = wrist
    p['arm' + nm] = arm
    p['reach' + nm] = None
    r0 = Rig(style, p, 1.0)
    wr, hdir = arm.get('wrist', 0.0), arm.get('hand_dir')
    k = 2 if part == 'hand' else 1
    best = None
    for pl in (pole, (-.6, .6, .6), (-.3, 1.0, .5), (0.0, 1.0, 0.0)) if fallback else (pole,):   # other elbows only if this one cannot reach
        x, miss = _arm_solve(r0, nm, target, pl, k, wr, hdir)
        if best is None or miss < best[1] - 1e-6:
            best = (x, miss)
        if best[1] < TOUCH_TOL * .4:
            break
    x = best[0]
    arm.update(flex=x[0], abd=x[1], elbow=x[2], twist=x[3])
    p['arm' + nm] = dict(arm)
    r = Rig(style, p, 1.0)
    return v_len(v_add(r.J[('hand' if part == 'hand' else 'wrist') + nm], v_scale(target, -1)))


def _arm_solve(r0, nm, target, pole, k, wr, hdir):
    """arm_to's solver for one elbow direction: the angles (flex, abd, elbow, twist) and how far the hand misses"""
    B = r0.st['build']
    side = 1 if nm == 'R' else -1
    S, lean = r0.J['sh' + nm], r0.lean
    l1, l2 = B['upper'], B['fore']
    emax = LIMITS['elbow'][1] - .5
    dmin = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(rad(emax)))
    out = (pole[0], side * pole[1], pole[2])
    # a first guess in closed form: the wrist aimed short of the target by the hand, the elbow on the circle of
    # solutions toward the pole
    aim = v_add(target, v_scale(forearm_dir(4 + lean, 6, 20, 0, side), -B['hand'] * .55 if k == 2 else 0))
    dv = v_add(aim, v_scale(S, -1))
    d0 = v_len(dv)
    d = clamp(d0, dmin + 1e-4, (l1 + l2) * REACH_K)
    dh = v_scale(dv, 1 / max(d0, 1e-9))
    al = math.acos(clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1))
    pp = v_add(out, v_scale(dh, -sum(out[i] * dh[i] for i in range(3))))
    if v_len(pp) < 1e-6:
        pp = v_add((0, 0, 1), v_scale(dh, -dh[2]))
    pp = v_scale(pp, 1 / max(v_len(pp), 1e-9))
    u = tuple(dh[i] * math.cos(al) + pp[i] * math.sin(al) for i in range(3))
    want_e = v_add(S, v_scale(u, l1))                   # the elbow the pole asks for
    if side * u[1] < 0:
        u = v_scale((u[0], 0.0, u[2]), 1 / max(math.hypot(u[0], u[2]), 1e-9))
    E = v_add(S, v_scale(u, l1))
    fd = v_add(aim, v_scale(E, -1))
    fd = v_scale(fd, 1 / max(v_len(fd), 1e-9))
    b = math.degrees(math.asin(clamp(side * u[1], -1, 1)))
    a = math.degrees(math.atan2(u[0], u[2]))
    e = math.degrees(math.acos(clamp(sum(u[i] * fd[i] for i in range(3)), -1, 1)))
    tw = 0.0
    if math.sin(rad(e)) > 1e-4:
        n = tuple((fd[i] - u[i] * math.cos(rad(e))) / math.sin(rad(e)) for i in range(3))
        n0 = (math.cos(rad(a)), 0.0, -math.sin(rad(a)))
        c = cross(u, n0)
        tw = math.degrees(math.atan2(-side * sum(n[i] * c[i] for i in range(3)), sum(n[i] * n0[i] for i in range(3))))
    x = [clamp(a - lean, *LIMITS['shoulder']), clamp(b, *LIMITS['abduct']), clamp(e, *LIMITS['elbow']), clamp(tw, *LIMITS['twist'])]

    import numpy as np
    lims = (LIMITS['shoulder'], LIMITS['abduct'], LIMITS['elbow'], LIMITS['twist'])
    reg = .15                                           # how much the elbow's place counts against the hand's

    def res(v):
        q = _arm_fk(r0, nm, v, wr, hdir)
        return np.array(list(v_add(target, v_scale(q[k], -1))) + [reg * c for c in v_add(want_e, v_scale(q[0], -1))])
    x = np.array(x)
    stage, it = 0, 0
    while it < 45:                                       # damped least squares on the angles, inside the limits
        it += 1
        r_ = res(x)
        if stage == 1 and math.sqrt(float(np.dot(r_[:3], r_[:3]))) < 2e-4:
            break
        Jm = np.zeros((6, 4))
        for i in range(4):
            y = x.copy()
            y[i] += .05
            Jm[:, i] = (res(y) - r_) / .05
        dx = np.linalg.solve(Jm.T @ Jm + 1e-5 * np.eye(4), -Jm.T @ r_)
        dx *= min(1.0, 15.0 / max(np.abs(dx).max(), 1e-12))
        y = np.array([clamp(x[i] + dx[i], *lims[i]) for i in range(4)])
        if np.dot(res(y), res(y)) < np.dot(r_, r_):
            x = y
        else:
            x = np.array([clamp(x[i] + .3 * dx[i], *lims[i]) for i in range(4)])
        if stage == 0 and (np.abs(dx).max() < .05 or it >= 25):
            stage, reg = 1, .005                         # then the hand alone, from where the elbow has settled
    x = [float(v) for v in x]
    return x, v_len(v_add(_arm_fk(r0, nm, x, wr, hdir)[k], v_scale(target, -1)))


def clear_arms(style, p, sides='RL'):
    """Open the arms of pose p just enough to clear the body, by fractions of a degree: Rig.clear_abd steps an arm
    that brushes the trunk out by whole degrees, which shows as a twitch of the hand in a move. Changes p in place."""
    r0 = Rig(style, p, 1.0)
    for nm in sides:
        if p.get('reach' + nm) is not None:
            continue
        side = 1 if nm == 'R' else -1
        arm = {**default_pose()['arm' + nm], **(p.get('arm' + nm) or {})}
        fw = clamp(arm['flex'], *LIMITS['shoulder']) + r0.lean
        S, a0 = r0.J['sh' + nm], clamp(arm['abd'], *LIMITS['abduct'])
        if r0.clear_abd(S, fw, a0, side, r0.lean) == a0:
            continue
        lo, hi = a0, min(a0 + 100.0, LIMITS["abduct"][1])
        for _ in range(24):
            m = (lo + hi) / 2
            if r0.clear_abd(S, fw, m, side, r0.lean) == m:
                hi = m
            else:
                lo = m
        arm['abd'] = hi
        p['arm' + nm] = arm
    return p


def world_of(p, q):
    """a body-frame point of a moving pose (f, s, y) in the world of the move: the travel ('_dist' or '_fwd' along
    the facing) and the lift added (y down, the floor of the move's start 0)"""
    if p.get('_roll'):          # round 3: a body turned over (lying back): about its pivot, which is on the floor
        a, pv = rad(p['_roll']), p.get('_pivot', (0.0, 0.0, 0.0))
        df, dy = q[0] - pv[0], q[2] - pv[2]
        return (df * math.cos(a) - dy * math.sin(a) + p.get('_fwd', 0.0), q[1] - pv[1], df * math.sin(a) + dy * math.cos(a))
    return (q[0] + p.get('_fwd', 0.0) + p.get('_dist', 0.0), q[1], q[2] - p.get('_lift', 0.0))


def _joints(r):
    return {kk: v for kk, v in r.J.items() if kk[:5] not in ('angle', 'pitch')}


def action_report(fn, names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=160, start=None, end=None,
                  span=(0.0, 1.0), label=None, legs=True, **kw):
    """Problems of a move fn(style, u, **kw) as strings (empty when sound), over u in span on every build: a joint
    past its limit or a limb past its reach; a planted point ('_planted') off its height or sliding while it is
    planted; a touch ('_touch') off its target by more than TOUCH_TOL; a bone that changes length; a joint that
    pops (one step in which it moves half as far again as in the steps on both sides of it); a hand, wrist, elbow
    or knee under the floor (y = 0 of the move's world); a start or end that is not the pose it must join (start=,
    end=: a pose name or a function of the style; compared in the body frame, as a move that ends moved by '_fwd'
    is held drawn at that point), so nothing jumps where a film cuts from the held pose into the move. legs=False
    leaves the legs out of the pop check: a move on walk()'s own legs, which gait_report checks."""
    bad = []
    lab = label or getattr(fn, '__name__', 'move')
    for n in names:
        st = STYLES[n]
        B = st['build']
        held, prev, moves = {}, None, []
        for i in range(steps + 1):
            u = lerp(span[0], span[1], i / steps)
            p = fn(st, u, **kw)
            log = Log()
            r = Rig(st, p, 1.0, log)
            tag = f'{n} {lab} at u={u:.3f}'
            if log.clamped or log.gaps:
                bad.append(f'{tag}: {(log.clamped + log.gaps)[0]}')
            for nm in 'RL':
                for bone, a, b, ln in (('thigh', 'hip', 'knee', B['thigh']), ('shin', 'knee', 'ankle', B['shin']),
                                       ('upper', 'sh', 'elbow', B['upper']), ('fore', 'elbow', 'wrist', B['fore'])):
                    got = v_len(v_add(r.J[b + nm], v_scale(r.J[a + nm], -1)))
                    if abs(got - ln) > 1e-6:
                        bad.append(f'{tag}: the {bone} {nm} is {got:.4f} hu long, not {ln:.4f}')
            now = {}
            for lb, jn, h in p.get('_planted', ()):
                q = world_of(p, r.J[jn])
                if h is not None and abs(-q[2] - h) > 6e-3:
                    bad.append(f'{tag}: {lb} is {(-q[2] - h):.4f} hu off what it rests on')
                if lb in held and math.hypot(q[0] - held[lb][0], q[1] - held[lb][1]) > 2.5e-3:
                    bad.append(f'{tag}: {lb} slides {math.hypot(q[0] - held[lb][0], q[1] - held[lb][1]):.4f} hu')
                now[lb] = held.get(lb, q)
            held = now
            for lb, (jn, tgt) in p.get('_touch', {}).items():
                m = v_len(v_add(r.J[jn], v_scale(tgt, -1)))
                if m > TOUCH_TOL:
                    bad.append(f'{tag}: {lb} misses by {m:.3f} hu')
            J = {kk: world_of(p, v) for kk, v in _joints(r).items()}
            if not p.get('_flight'):
                for kk in ('handR', 'handL', 'wristR', 'wristL', 'elbowR', 'elbowL', 'kneeR', 'kneeL'):
                    if J[kk][2] > 6e-3:
                        bad.append(f'{tag}: the {kk} is {J[kk][2]:.3f} hu under the floor')
            if prev:
                moves.append((tag, {kk: v_len(v_add(J[kk], v_scale(prev[kk], -1))) for kk in J}))
            prev = J
            for which, want in (('start', start), ('end', end)):
                if want is None or i != (0 if which == 'start' else steps):
                    continue
                q = named(want, st) if isinstance(want, str) else want(st)
                w = Rig(st, q, 1.0)
                gap = max(v_len(v_add(r.J[kk], v_scale(w.J[kk], -1))) for kk in _joints(w))
                if gap > 2e-3:
                    bad.append(f'{n} {lab}: does not {which} at the pose it joins ({gap:.4f} hu away)')
        # a pop: one step in which a joint moves far more than in the steps on either side of it (a joint that
        # speeds up and stays fast is a move; one that leaps and is slow again is a jump in the drawing)
        lim = .006 * stature(st) * 160 / steps
        for (_, a_), (tag, b_), (_, c_) in zip(moves, moves[1:], moves[2:]):
            for kk, dv in b_.items():
                if not legs and kk[:-1] in ('hip', 'knee', 'ankle', 'heel', 'toe'):
                    continue
                if dv > 1.5 * max(a_[kk], c_[kk]) + lim:
                    bad.append(f'{tag}: the {kk} pops ({a_[kk]:.3f}, {dv:.3f}, {c_[kk]:.3f} hu in three steps)')
                    break
    return bad


def action_selftest():
    """True when action_report passes a sound move (pick_up) and catches each broken copy of it: the body sliding
    over its planted feet, a hand off the thing it holds, a pop in the trunk, a knee past its limit, a start that is
    not the pose it joins (the slide, miss, pop, limit and jump the move checks exist for)"""
    good = lambda st, u: pick_up(st, u)
    if action_report(good, names=('pop',), steps=60, start='stand', label='good'):
        return False

    def slide(st, u):
        p = pick_up(st, u)
        p['_fwd'] = p['_fwd'] + .06 * u
        return p

    def miss(st, u):
        p = pick_up(st, u)
        p['_touch'] = {kk: (j, (t[0] + .2, t[1], t[2])) for kk, (j, t) in p['_touch'].items()}
        return p

    def pop(st, u):
        p = pick_up(st, u)
        p['lean'] += 14 if u > .5 else 0
        return p

    def limit(st, u):
        p = pick_up(st, u)
        p['legL'] = {**p['legL'], 'knee': 160}
        return p
    for fn in (slide, miss, pop, limit):
        if not action_report(fn, names=('pop',), steps=60, label=fn.__name__):
            return False
    return bool(action_report(good, names=('pop',), steps=60, start='crouch', label='jump'))


# ------------------------------------------------------------------------------- a whole flight of stairs, up or down
FLIGHT = dict(down_lean=3.0, up_lean=9.0, flat_lean=4.0, down_nod=14.0, up_nod=5.0, drop_weight=.75, rail=.8,
              down_drop=.035)


def _sole(B, af, ay, pitch, n=7):
    """points along the sole (f, y) of a foot whose ankle is at (af, ay), pitched (the rig's own heel-to-toe line)"""
    pa = rad(pitch)
    fwd, down = (math.cos(pa), -math.sin(pa)), (math.sin(pa), math.cos(pa))
    out = []
    for i in range(n):
        t = lerp(-B['heel'], B['foot'] - B['heel'], i / (n - 1))
        out.append((af + fwd[0] * t + down[0] * B['ankle'], ay + fwd[1] * t + down[1] * B['ankle']))
    return out


def flight_steps(style, n=6, down=False, tread=None, rise=None):
    """the steps of flight(): [(x0, x1, height)] in hu along the floor from the first riser, the floor before at 0 (going
    up) or at n rises (going down), the top or bottom landing after them; and (tread, rise). Draw the stairs from
    these numbers and the person's feet land on them."""
    B = style['build']
    tread = tread or B['foot'] * 1.12
    rise = rise or min(tread * .6, .22 * (B['thigh'] + B['shin']))     # a short-legged build gets shallow stairs
    out = [(-1e3, 0.0, n * rise if down else 0.0)]
    for k in range(n):
        h = (n - k - 1) * rise if down else (k + 1) * rise
        out.append((k * tread, (k + 1) * tread, h))
    out[-1] = (out[-1][0], 1e3, out[-1][2])
    return tuple(out), (tread, rise)


def _step_h(steps, x):
    """the height of the step under x"""
    for x0, x1, h in steps:
        if x0 <= x < x1:
            return h
    return steps[-1][2] if x >= steps[-1][0] else steps[0][2]


@functools.lru_cache(maxsize=8192)
def _line_h(steps, tread, x):
    """the body's floor line: through the middle of every tread, eased over one tread at each end of the flight"""
    def lin(z):
        j = math.floor(z / tread - .5)
        z0 = (j + .5) * tread
        h0, h1 = _step_h(steps, z0), _step_h(steps, z0 + tread)
        return lerp(h0, h1, (z - z0) / tread)
    return sum(lin(x + tread * (i / 8 - .5)) for i in range(9)) / 9


def _flight_drop(style, steps, tread, rise, d):
    """how far the hip sits below a straight leg at d: as on the stairs, and a little lower where the flight goes
    down (the knees stay soft to take each drop)"""
    B = style['build']
    L = B['thigh'] + B['shin']
    sl = (_line_h(steps, tread, d + .25 * tread) - _line_h(steps, tread, d - .25 * tread)) / (.5 * tread)
    return rise * STAIR[1] + STAIR[2] * L + FLIGHT['down_drop'] * L * clamp(-sl / (rise / tread))


def _flight_lift(steps, tread, rise, d, down):
    """how high the body rides at d: on the floor line, and going down on a soft staircase whose drop comes as the
    front foot takes the weight"""
    lift = _line_h(steps, tread, d)
    if down:
        sl = (_line_h(steps, tread, d + .25 * tread) - _line_h(steps, tread, d - .25 * tread)) / (.5 * tread)
        q = d / tread + (STAIR[0] - .5) - .04                    # 0 just after a front foot touches its tread
        z = q - math.floor(q)
        ease = FLIGHT['drop_weight'] * math.sin(2 * math.pi * z) / (2 * math.pi)   # a soft staircase less the line
        lift += sl * tread * ease * clamp(abs(sl) / (rise / tread))
    return lift


def rail_h(style, x, n=6, down=False, tread=None, rise=None):
    """the top of the hand rail of flight() at x along the floor (hu above the floor at the foot of the stairs): it
    runs parallel to the nosings and turns level over the landings, FLIGHT['rail'] above them"""
    steps, (tread, rise) = flight_steps(style, n, down, tread, rise)
    B = style['build']
    shoulder = B['ankle'] + B['thigh'] + B['shin'] - STAIR[2] * (B['thigh'] + B['shin']) + B['torso']
    return _line_h(steps, tread, x) + shoulder - FLIGHT['rail'] * (B['upper'] + B['fore'])


def flight(style, dist, n=6, down=False, tread=None, rise=None, yaw=0.0, rail=None):
    """Walking onto a flight of n stairs, up it or down it, and off at the far end, driven by the distance covered
    along the floor (dist in hu from the first riser, like walk; start at about -2 treads). Every foot lands on the
    middle of a tread, one tread a step, and stays until it pushes off: going up it lands flat, going down it lands
    on the ball of the foot and the heel comes down after, and the weight DROPS onto it (the body sinks fast while
    the front foot takes it, slowly while it rolls over it). The floor before and after is walked at the same
    rhythm, so the first step onto the stairs and the last one off them are steps like the others. The hip follows
    the steps: person() lifts the body by the pose's '_lift' (hu above the floor at the foot of the stairs), so the
    film keeps drawing the person on that floor moved by dist. rail='R' or 'L': that hand slides along the rail
    (rail_h) beside the body. Draw the steps from flight_steps()."""
    B = style['build']
    L = B['thigh'] + B['shin']
    steps, (tread, rise) = flight_steps(style, n, down, tread, rise)
    ST = STAIR[0]
    c0 = dist / (2 * tread)
    lift_at = lambda d: _flight_lift(steps, tread, rise, d, down)
    hip_at = lambda d: -(B['ankle'] + L) + _flight_drop(style, steps, tread, rise, d)
    lift, hipY, base = lift_at(dist), hip_at(dist), _flight_drop(style, steps, tread, rise, dist)
    sl = (_line_h(steps, tread, dist + .25 * tread) - _line_h(steps, tread, dist - .25 * tread)) / (.5 * tread)
    up_k, dn_k = clamp(sl / (rise / tread)), clamp(-sl / (rise / tread))
    p = pose(drop=base, yaw=yaw)
    p['lean'] = lerp(lerp(FLIGHT['flat_lean'], FLIGHT['up_lean'], up_k), FLIGHT['down_lean'], dn_k)
    p['nod'] = FLIGHT['up_nod'] * up_k + FLIGHT['down_nod'] * dn_k
    p['_lift'], p['_dist'] = lift, dist
    p['_contact'], p['_planted'], p['_touch'] = {}, [], {}
    p['_stride'], p['_stairs'], p['_flight'] = 2 * tread, (tread, rise), steps
    mid = B['heel'] - B['foot'] * .5                     # the ankle of a foot centred on its tread
    kind = lambda h0, h1: 'down' if h1 < h0 - 1e-9 else 'up' if h1 > h0 + 1e-9 else 'flat'
    PUSH = {'down': -26.0, 'up': -STAIR[3], 'flat': -30.0}

    def stance(j, d, c):
        """a foot planted on tread j with the body at d, c = 0 (it lands) .. ST (it leaves): the ankle (f, y) in
        the body frame, the pitch and what it rests on (heel, toe or flat)"""
        xj = (j + .5) * tread
        hj = _step_h(steps, xj)
        k_in, k_out = kind(_step_h(steps, xj - 2 * tread), hj), kind(hj, _step_h(steps, xj + 2 * tread))
        w_on = c / ST
        land, roll = (.22, .62) if k_in == 'down' else (.12, .5)
        if k_in == 'down' and w_on < land:               # on the ball of the foot: the heel comes down
            pitch, piv = lerp(-24, 0, smooth(w_on / land)), 'toe'
        elif k_in == 'flat' and w_on < land:             # a heel strike on the floor
            pitch, piv = lerp(10, 0, smooth(w_on / land)), 'heel'
        elif w_on > roll:                                # the push-off: the heel rises over the toe
            pitch, piv = PUSH[k_out] * smooth((w_on - roll) / (1 - roll)), 'toe'
        else:
            pitch, piv = 0.0, 'flat'
        fa, lf, hy = xj + mid - d, lift_at(d), hip_at(d)
        af, ay = _ankle(B, fa, pitch, piv)
        for _ in range(4):        # the heel rises sooner where the body has gone on and down past what an ankle folds
            over = pitch - _shin_angle(B, hy, (af, ay - (hj - lf))) - (LIMITS['ankle'][1] - 2)
            if over <= 0:
                break
            pitch, piv = pitch - over, 'toe'
            af, ay = _ankle(B, fa, pitch, piv)
        return af, ay - (hj - lf), pitch, piv

    for nm, off in (('R', 0.0), ('L', .5)):
        ct = c0 + off + (ST - .5) / 2
        m = math.floor(ct)
        c = ct - m
        j = 2 * m - (0 if nm == 'R' else 1)              # the tread this foot stands on (or has just left)
        xj = (j + .5) * tread
        hj, hn = _step_h(steps, xj), _step_h(steps, xj + 2 * tread)
        if c < ST:                                       # planted on tread j
            af, ay, pitch, piv = stance(j, dist, c)
            p['foot' + nm] = (af, ay, pitch)
            p['_contact'][nm] = (piv, None)
            for q_ in {'toe': ('toe',), 'heel': ('heel',), 'flat': ('heel', 'toe')}[piv]:
                p['_planted'].append((f'foot {nm} {q_} on tread {j}', q_ + nm, hj))
        else:                                            # in the air, from tread j to tread j + 2
            w = (c - ST) / (1 - ST)
            k_out = kind(hj, hn)
            d0, d1 = xj + ST * tread, xj + (2 - ST) * tread   # where the body is as it leaves and as it lands
            f0, y0, p0, _ = stance(j, d0, ST)
            f1, y1, p1, _ = stance(j + 2, d1, 0.0)
            a0, a1 = (f0 + d0, y0 - lift_at(d0)), (f1 + d1, y1 - lift_at(d1))      # in the world (y down)
            # the ankle's own angle eases from the push-off's to the landing's, each measured where it happens
            rel0 = p0 - _shin_angle(B, hip_at(d0), (f0, y0))
            rel1 = p1 - _shin_angle(B, hip_at(d1), (f1, y1))

            def path(w, need=()):
                """the swing foot at w (0 leaving .. 1 landing): ankle (f, y) from the body at that moment, pitch"""
                if k_out == 'up':                        # up first, then forward: the toe leaves right under the next edge
                    wf, wy = smooth(clamp((w - .22) / .78)), smooth(clamp(w / .72))
                    amp = rise * .7 + .04 * L
                elif k_out == 'down':                    # forward first, over the edge, then down onto the ball of the foot
                    wf, wy = smooth(clamp(w / .7)), smooth(clamp((w - .25) / .75))
                    amp = rise * .3 + .03 * L
                else:
                    wf = wy = smooth(w)
                    amp = .07 * L
                bump = math.sin(math.pi * w) ** 1.3      # leaves and lands at rest: no jerk at either end
                # what a step's edge asks for near this moment, on a smooth bump about where it asked
                up_ = max([h_ * smooth(1 - abs(w - w_) / .22) for w_, h_ in need] + [0.0]) * smooth(clamp(min(w, 1 - w) / .12))
                d_ = lerp(d0, d1, w)
                f_ = lerp(a0[0], a1[0], wf) - d_
                y_ = lerp(a0[1], a1[1], wy) - amp * bump - up_ + lift_at(d_)
                rl = clamp(lerp(rel0, rel1, smooth(w)), LIMITS['ankle'][0] + 1, LIMITS['ankle'][1] - 1)
                return f_, y_, _shin_angle(B, hip_at(d_), (f_, y_)) + rl, d_
            # the sole never dips into a step: where an edge would cut into it, the swing is raised there on a
            # smooth bump (a correction frame by frame put a kink in the swing; one bump over the whole arc lifted
            # a short leg's foot to its hip)
            need = []
            for _ in range(3):                           # raised, the foot's pitch changes a little: measure again
                more = []
                for i_ in range(1, 32):
                    w_ = i_ / 32
                    f_, y_, pt_, d_ = path(w_, need)
                    low = max(_step_h(steps, x_ + d_) + .02 * math.sin(math.pi * w_) - (lift_at(d_) - yy)
                              for x_, yy in _sole(B, f_, y_, pt_, 11))
                    if low > 1e-5:
                        more.append((w_, low))
                if not more:
                    break
                old = dict(need)
                for w_, h_ in more:
                    old[w_] = old.get(w_, 0.0) + h_ * 1.15
                need = sorted(old.items())
            af, ay, pitch, _ = path(w, need)
            p['foot' + nm] = (af, ay, pitch)
            p['_contact'][nm] = ('swing', None)
        sw = math.cos(2 * math.pi * (c - ST * .5))
        p['arm' + ('L' if nm == 'R' else 'R')] = dict(flex=16 * sw, abd=7, elbow=24 + 14 * max(0, sw))
    clear_arms(style, p, sides=''.join(nm for nm in 'RL' if nm != rail))
    if rail in ('R', 'L'):
        side = 1 if rail == 'R' else -1
        ahead = .55 * B['upper'] * (1 + 1.0 * up_k + .4 * dn_k)     # reaching on up the rail, or down it
        h = rail_h(style, dist + ahead, n, down, tread, rise)
        tgt = (ahead, side * (B['shW'] + .17 * (B['upper'] + B['fore'])), -(h - lift))
        p['hand' + rail] = 'grip'
        p['arm' + rail] = dict(pron=0)
        arm_to(style, p, rail, tgt, pole=(-.35, .45, 1.0))
        p['_touch']['hand on the rail'] = ('hand' + rail, tgt)
    return p


def flight_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), n=6, down=False, rail=None, per_tread=24):
    """Problems of flight() as strings (empty when sound): every action_report problem (a planted foot that slides
    or is off its tread, a hand off the rail, a joint past its limit, a pop), a foot in the air that passes through
    a step, and a hip that does not follow the steps: its height over the floor line under the body stays within a
    sixth of a rise of the walk's (and the drop's own depth going down), and going down it sinks at least 1.6 times as
    fast while the front foot takes the weight as on average, and at most half as fast while it rolls over it
    (the drop)."""
    bad = []
    for nme in names:
        st = STYLES[nme]
        B = st['build']
        L = B['thigh'] + B['shin']
        steps_, (tread, rise) = flight_steps(st, n, down)
        sp = (-3 * tread, (n + 3) * tread)
        k = int((sp[1] - sp[0]) / tread * per_tread)
        fn = lambda s_, d: flight(s_, d, n=n, down=down, rail=rail)
        bad += action_report(fn, names=(nme,), steps=k, span=sp,
                             label=f'flight {"down" if down else "up"}{" rail " + rail if rail else ""}')
        hips = []
        for i in range(k + 1):
            d = lerp(sp[0], sp[1], i / k)
            p = fn(st, d)
            r = Rig(st, p, 1.0)
            for nm in 'RL':
                if p['_contact'][nm][0] != 'swing':
                    continue
                for x, y in _sole(B, *p['foot' + nm]):           # heel to toe: a step's edge can poke in between
                    if p['_lift'] - y < _step_h(steps_, x + d) - 6e-3:
                        bad.append(f'{nme} flight at d={d:.2f}: foot {nm} passes through a step ({p["_lift"] - y - _step_h(steps_, x + d):.3f} hu)')
                        break
            hips.append((d, -world_of(p, r.J['hipR'])[2] - _line_h(steps_, tread, d)))
        worst = max(abs(h - (B['ankle'] + L - _flight_drop(st, steps_, tread, rise, d))) for d, h in hips)
        if worst > rise / 6 + (rise * .3 if down else 0):
            bad.append(f'{nme} flight: the hip strays {worst:.3f} hu from its height over the steps')
        if down:
            v = [hips[i + 1][1] - hips[i][1] + _line_h(steps_, tread, hips[i + 1][0]) - _line_h(steps_, tread, hips[i][0])
                 for i in range(len(hips) - 1) if tread < hips[i][0] < (n - 1) * tread]
            mean = sum(v) / max(len(v), 1)
            if not v or not (min(v) < 1.6 * mean < 0 and max(v) > .5 * mean):
                bad.append(f'{nme} flight down: the weight does not drop (fastest sink {min(v or [0]):.4f}, mean {mean:.4f} hu a step)')
    return bad



# ------------------------------------------------------------------------------- review strips for the actions
SHEET_BG, SHEET_GROUND, SHEET_WOOD, SHEET_DARK = (.95, .94, .9), (.72, .7, .64), (.62, .5, .4, 1), (.2, .21, .28, 1)
SHEET_STEP = (.78, .75, .69, 1)


def _strips(path, rows, cols=12, cw=150, ch=290, lw=104, H=150):
    """A review sheet of strips, one move a row: rows = [(title, sub, build, yaw, frames)], frames = [(pose, before,
    after, note)]: before(c, x, gy, k, p) draws what stands behind the person, after(c, r, x, gy, k, p) what is in
    front of it (a rail, a held thing) and the hands over it. Every cell is clipped, its note above the person."""
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, lw + cw * cols, 6 + ch * len(rows))
    c = cairo.Context(s)
    c.set_source_rgb(*SHEET_BG); c.paint()
    c.select_font_face('sans-serif')
    for i, (title, sub, n, yaw, frames) in enumerate(rows):
        st = STYLES[n]
        h = H * height_of(n) / height_of('pop')
        k = h / stature(st)
        y0 = 6 + i * ch
        gy = y0 + ch - 30
        c.set_source_rgb(.84, .82, .77); c.rectangle(0, y0 + ch - 1, lw + cw * cols, 1); c.fill()
        for j, fr in enumerate(frames[:cols]):
            p, before, after, note = (tuple(fr) + (None, None, None))[:4]
            x = lw + j * cw + cw / 2 + p.get('_sheet_dx', 0.0)     # a row with a thing ahead of the person sets it left
            c.save(); c.rectangle(lw + j * cw, y0, cw, ch); c.clip()
            if before:
                before(c, x, gy, k, p)
            else:
                c.set_source_rgb(*SHEET_GROUND); c.set_line_width(2); c.move_to(lw + j * cw, gy + 1); c.line_to(lw + (j + 1) * cw, gy + 1); c.stroke()
                c.save(); c.translate(x, gy + 2); c.scale(h * .2, h * .028)
                c.set_source_rgba(0, 0, 0, .14); c.arc(0, 0, 1, 0, 2 * math.pi); c.fill(); c.restore()
            yy = gy + p.get('_lift', 0.0) * k if p.get('_follow') else gy     # a camera that follows: the feet stay put
            r = person(c, x, yy, h, n, p, yaw=yaw if '_yaw' not in p else p['_yaw'], expr=p.get('_expr', 'neutral'))
            if after:
                after(c, r, x, gy, k, p)
            if note:
                c.set_source_rgb(.35, .34, .32); c.set_font_size(11)
                c.move_to(lw + j * cw + 5, y0 + 14); c.show_text(note)
            c.restore()
        c.set_source_rgb(.1, .1, .12); c.set_font_size(13)
        c.move_to(6, y0 + ch / 2 - 8); c.show_text(title)
        c.set_font_size(11); c.set_source_rgb(.35, .34, .32)
        for q, line in enumerate(sub.split('\n')):
            c.move_to(6, y0 + ch / 2 + 8 + 14 * q); c.show_text(line)
    s.write_to_png(path)


def _flight_bg(st, n, down, rail=None):
    """what a flight row draws behind the person: the steps under the person's feet (the camera follows the person,
    so the ground point stays put and the stairs move), and a far rail"""
    steps, (tread, rise) = flight_steps(st, n, down)

    def before(c, x, gy, k, p):
        yaw = rad(p.get('yaw', 0.0)) if 'yaw' in p else 0.0
        fx = math.cos(yaw)
        ox, oy = x - p['_dist'] * k * fx, gy + p['_lift'] * k
        if rail == 'L':                                   # the far rail, beside the body where the hand holds it
            B = st['build']
            s_ = -(B['shW'] + .17 * (B['upper'] + B['fore']))
            _rail(c, st, n, down, ox - s_ * math.sin(yaw) * k, oy, k, fx, steps, tread)
        c.set_source_rgba(*SHEET_STEP)
        c.move_to(ox - 40 * tread * k * fx, oy + 400)
        for x0, x1, h in steps:
            a, b = max(x0, -40 * tread), min(x1, 40 * tread)
            c.line_to(ox + a * k * fx, oy - h * k); c.line_to(ox + b * k * fx, oy - h * k)
        c.line_to(ox + 40 * tread * k * fx, oy + 400); c.close_path(); c.fill()
        c.set_source_rgba(.6, .57, .51, 1); c.set_line_width(1.2)
        for x0, x1, h in steps:
            if abs(x0) < 1e2:
                c.move_to(ox + x0 * k * fx, oy - h * k); c.line_to(ox + x1 * k * fx, oy - h * k); c.stroke()
    return before


def _rail(c, st, n, down, ox, oy, k, fx, steps, tread):
    """the hand rail of a flight on the sheet: a round bar on posts, from rail_h"""
    xs = [tread * (i / 4 - 3) for i in range(4 * (n + 6) + 1)]
    c.set_source_rgba(*SHEET_DARK); c.set_line_width(max(2.0, .09 * k)); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, xx in enumerate(xs):
        y = oy - rail_h(st, xx, n, down) * k
        (c.move_to if i == 0 else c.line_to)(ox + xx * k * fx, y)
    c.stroke()
    c.set_line_width(max(1.5, .05 * k))
    for q in range(-2, n + 3, 2):
        xx = (q + .5) * tread
        c.move_to(ox + xx * k * fx, oy - _step_h(steps, xx) * k)
        c.line_to(ox + xx * k * fx, oy - rail_h(st, xx, n, down) * k); c.stroke()


def flight_sheet(path, names=('pop-sam', 'pop-iris'), n=6):
    """the stairs review sheet: onto a flight, up it and off at the top; onto it at the top, down it and off at the
    bottom, with and without a hand on the rail, from the side and three-quarter, twelve moments a row around each
    end of the flight (the camera follows the person). Prints the flight check's findings and returns their count."""
    rows = []
    for nme in names:
        st = STYLES[nme]
        tread = st['build']['foot'] * 1.12
        for down, rail, yaw, where in ((False, None, 0, 'on'), (False, None, 0, 'off'), (True, None, 0, 'on'),
                                       (True, 'L', 0, 'off'), (True, None, 35, 'on'), (False, 'L', 35, 'on')):
            d0 = -2.2 * tread if where == 'on' else (n - 3.2) * tread
            ds = [d0 + tread * 3.6 * j / 11 for j in range(12)]
            frames = []
            for d in ds:
                p = flight(st, d, n=n, down=down, rail=rail)
                p['yaw'], p['_follow'] = yaw, True
                frames.append((p, _flight_bg(st, n, down, rail), None, f'd {d / tread:+.2f} tr'))
            rows.append((nme[4:] or nme, f'{"down" if down else "up"}, {"first" if where == "on" else "last"} steps\nyaw {yaw}' + (f'\nhand on rail' if rail else ''), nme, yaw, frames))
    _strips(path, rows)
    bad = []
    for down in (False, True):
        for rail in (None, 'L'):
            bad += flight_report(down=down, rail=rail)
    for b in bad[:12]:
        print('FLIGHT CHECK', b)
    return len(bad)




# ================================================================ moves with weight
# Every move here is a pose for u = 0..1 (or for a distance, like walk) built from key poses: each number on its
# own smooth curve through the keys (_track), the feet planted where they stood (their ankles put exactly,
# _put_foot), a hand put on what it holds (arm_to) wherever it must stay on it. A held thing's middle is '_obj'
# (world: (f, s, y), y down, the floor 0), so a film draws it where the hands are; '_fwd' moves the body along its
# facing (person() applies it), and u = 1 is the pose to hold after the move.
EFFORT = {
    # a face for work: kept out of EXPR so every expression sheet stays as it is; pass it as expr= or blend it in with
    # face_mix('neutral', 'strain', how_hard)
    'strain': _face(lid=.45, squint=.6, brow=-.35, browTilt=.75, smile=-.35, open=.1, width=1.2, teeth=.9, blush=.5),
    'yawn':   _face(lid=.85, squint=.35, brow=.4, browTilt=-.25, smile=0, open=1.0, width=.55, round=.7),
}
WEIGHT = dict(stoop=72.0, back=(2.0, 9.0), carry_bend=(3.0, 11.0), push_lean=(6.0, 26.0), pull_lean=(-3.0, -15.0),
              hold=(.06, .16))
_MEMO = {}


def face_mix(a, b, w):
    """a face between two expressions (names from EXPR or EFFORT, or face dicts), w = 0 (a) .. 1 (b)"""
    get = lambda e: (EXPR.get(e) or EFFORT[e]) if isinstance(e, str) else e
    fa, fb = get(a), get(b)
    return {kk: lerp(fa[kk], fb[kk], clamp(w)) for kk in fa}


def _pchip(u, xs, ys):
    """the value at u of a smooth curve through the keys (xs, ys) that never overshoots them and starts and ends at
    rest (a monotone cubic): a move through key poses with no stop at the keys between and no bounce past them"""
    if u <= xs[0]:
        return ys[0]
    if u >= xs[-1]:
        return ys[-1]
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    d = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = min(bisect.bisect_right(xs, u) - 1, n - 2)
    t = (u - xs[i]) / h[i]
    t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i] + (-2 * t3 + 3 * t2) * ys[i + 1]
            + (t3 - t2) * h[i] * m[i + 1])


def _track(u, keys):
    """the numbers of keyframes at u: keys = [(u, {name: value})], each name on its own _pchip curve through the keys
    that name it"""
    out = {}
    for kk in sorted({kk for _, d in keys for kk in d}):
        xs = [k for k, d in keys if kk in d]
        ys = [d[kk] for k, d in keys if kk in d]
        out[kk] = _pchip(u, xs, ys) if len(xs) > 1 else ys[0]
    return out


def _flat(arms):
    return {f'{nm}.{kk}': v for nm, a in arms.items() for kk, v in a.items()}


def _unflat(d):
    out = {}
    for kk, v in d.items():
        nm, q = kk.split('.')
        out.setdefault(nm, {})[q] = v
    return out


def _bkey(style):
    return (tuple(sorted((kk, v) for kk, v in style['build'].items() if isinstance(v, (int, float)))),
            tuple(tuple(r) for r in style['torso']), outfit_of(style))


def _memo(key, fn):
    """a key pose worked out once per build and setting (a move asks for it every frame)"""
    if key not in _MEMO:
        if len(_MEMO) > 512:
            _MEMO.clear()
        _MEMO[key] = fn()
    return _MEMO[key]


def _stand_rig(style):
    """the named standing pose of a build and its solved rig: where a move from standing plants its feet"""
    p = named('stand', style)
    return p, Rig(style, p, 1.0)


def _put_foot(style, p, nm, af, ay, pitch):
    """plant foot nm of pose p with its ankle exactly on (af, ay) of the body frame at this pitch: the leg's angles
    solved here (two bones in the leg's own plane, spread by its 'abd' as Rig.solve spreads it), so a straight
    standing leg ('stand': the knee bent 2 degrees, straighter than a foot target's IK goes) is reached too"""
    B = style['build']
    t, s = B['thigh'], B['shin']
    hipY = -(B['ankle'] + t + s) + p['drop']
    leg = dict(p['leg' + nm])
    c = math.cos(rad(clamp(leg.get('abd', 0.0), *LIMITS['hipAbduct'])))
    df, dy = af / c, (ay - hipY) / c
    d = clamp(math.hypot(df, dy), abs(t - s) + 1e-6, t + s - 1e-9)
    phi = math.degrees(math.atan2(df, dy))
    al = math.degrees(math.acos(clamp((t * t + d * d - s * s) / (2 * t * d), -1, 1)))
    inner = math.degrees(math.acos(clamp((t * t + s * s - d * d) / (2 * t * s), -1, 1)))
    flex, knee = phi + al, 180 - inner
    leg.update(flex=flex, knee=knee, ankle=pitch - (flex - knee))
    p['leg' + nm], p['foot' + nm] = leg, None


def _arms_of(style, p):
    """the angles of both arms of pose p with no targets: {nm: dict(flex, abd, elbow, twist)}, a reach solved as
    Rig.solve solves it, an arm given by its angles as it was asked (Rig.solve's clearance from the torso then
    comes out the same)"""
    r = Rig(style, p, 1.0)
    out = {}
    for nm in 'RL':
        arm = p['arm' + nm]
        if p.get('reach' + nm) is None:           # as asked: fed back, the torso's clearance comes out the same
            f, a, e = arm.get('flex', 0.0), arm.get('abd', 0.0), arm.get('elbow', 0.0)
        else:                                     # the reach's angles, the spread as asked (cleared the same way)
            f, _, e = r.J['anglesarm' + nm]
            a = arm.get('abd', 0.0)
        out[nm] = dict(flex=f, abd=a, elbow=e, twist=clamp(arm.get('twist', 0), *LIMITS['twist']))
    return out


def _set_arms(p, arms):
    for nm, a in arms.items():
        p['arm' + nm] = {**p['arm' + nm], **a}
        p['reach' + nm] = None


def _belly(style, u=.8):
    """how far forward the front of the clothes is at row u of the trunk (0 the shoulder line, 1 the hip joints), hu"""
    rows = style['torso']
    us = [r[0] for r in rows]
    i = max(0, min(bisect.bisect_right(us, u) - 1, len(rows) - 2))
    k = clamp((u - us[i]) / max(us[i + 1] - us[i], 1e-9))
    d = lerp(rows[i][2], rows[i + 1][2], k) * BULK.get(outfit_of(style), 1.0)
    return lerp(rows[i][3], rows[i + 1][3], k) + d + .03


def _reach_drop(style, q, nm, target, k=.93):
    """the least hip drop of pose q (its lean and arms as they are) at which arm nm's shoulder comes within k of the
    arm's length of target (body frame); q is not changed"""
    B = style['build']
    arm = B['upper'] + B['fore'] + .55 * B['hand']
    lo, hi = 0.0, .75 * (B['thigh'] + B['shin'])

    def far(d):
        r = Rig(style, dict(q, drop=d, footR=None, footL=None), 1.0)
        return v_len(v_add(r.J['sh' + nm], v_scale(target, -1))) - k * arm
    if far(lo) <= 0:
        return lo
    for _ in range(30):
        m = (lo + hi) / 2
        if far(m) > 0:
            lo = m
        else:
            hi = m
    return hi


def _frame(style, body, arms, feet, fwd):
    """a pose from tracked numbers: body = dict(lean, nod, drop, ...), arms = {nm: angles}, feet = {nm: (ankle f, y,
    pitch)} planted in the world, the body moved forward by fwd"""
    p = pose(**body)
    _set_arms(p, arms)
    for nm, (af, ay, pt) in feet.items():
        _put_foot(style, p, nm, af - fwd, ay, pt)
    p['_fwd'] = fwd
    return p


def _feet_planted(r0, names='RL'):
    """the '_planted' list of feet that stay as they stood in rig r0 (heel and toe, at their own heights)"""
    return [(f'foot {nm} {q}', q + nm, -r0.J[q + nm][2]) for nm in names for q in ('heel', 'toe')]


def _hip_back(style, foot, drop, abd=3.0, amax=None):
    """the furthest forward the hips may be (fwd, world) at this drop over a foot planted flat at foot = (ankle f, y,
    pitch), so the shin leans no further over it than the ankle folds: a squat goes down by going back"""
    B = style['build']
    amax = (LIMITS['ankle'][1] - 1.5 + foot[2]) if amax is None else amax
    c = math.cos(rad(abd))
    hy = (-(B['ankle'] + B['thigh'] + B['shin']) + drop - foot[1]) / c
    kf, ky = B['shin'] * math.sin(rad(amax)), -B['shin'] * math.cos(rad(amax))
    if abs(hy - ky) >= B['thigh']:
        return 1e9
    return foot[0] + c * (kf - math.sqrt(B['thigh'] ** 2 - (hy - ky) ** 2))


def _leg_drop(style, foot, fwd, abd=3.0):
    """the least hip drop at which a leg reaches a foot planted at foot = (ankle f, y, pitch) with the hips at fwd"""
    B = style['build']
    L = B['thigh'] + B['shin']
    c = math.cos(rad(abd))
    dx = (foot[0] - fwd) / c
    dy = math.sqrt(max((.985 * L) ** 2 - dx * dx, 0.0)) * c
    return max(0.0, foot[1] + B['ankle'] + L - dy)


def _pick_keys(style, nm, size):
    B = style['build']
    side, o = (1, 'L') if nm == 'R' else (-1, 'R')
    stand, r0 = _stand_rig(style)
    feet = {f: (r0.J['ankle' + f][0], r0.J['ankle' + f][2], r0.J['pitch' + f]) for f in 'RL'}
    arms0 = _arms_of(style, stand)
    obj = (r0.J['toe' + nm][0] + .3 * B['foot'] + .5 * size, side * (B['hipW'] + .12), -.5 * size)
    grab = (obj[0], obj[1], -(size + .05))                  # the palm comes down on top of it
    for lean in (WEIGHT['stoop'], WEIGHT['stoop'] - 6, WEIGHT['stoop'] + 6, WEIGHT['stoop'] - 12):
        for fk in (.2, .3, .4, .5, .6, .7, .8, .9, 1.0):        # the hips go back until the shins can take the bend
            fb = -fk * B['thigh']
            qb = pose(lean=lean, nod=-8.0)
            _set_arms(qb, arms0)
            tb = (grab[0] - fb, grab[1], grab[2])
            qb['drop'] = max(_reach_drop(style, qb, nm, tb, k=.9), _leg_drop(style, feet[nm], fb))
            for f in 'RL':
                _put_foot(style, qb, f, feet[f][0] - fb, feet[f][1], feet[f][2])
            if max(qb['leg' + f]['ankle'] for f in 'RL') < LIMITS['ankle'][1] - 6 and \
                    arm_to(style, copy.deepcopy(qb), nm, tb, pole=(-.5, .7, .3)) < TOUCH_TOL * .3:
                break
        else:
            continue
        break
    arm_to(style, qb, nm, tb, pole=(-.5, .7, .3))
    qb['arm' + o] = dict(flex=-.8 * qb['lean'], abd=12.0, elbow=28.0, twist=0.0)     # the other arm hangs, a little back
    clear_arms(style, qb, sides=o)
    body = lambda q: dict(lean=q['lean'], nod=q['nod'], drop=q['drop'])
    return dict(feet=feet, arms0=arms0, armsb=_arms_of(style, qb), b0=body(stand), bb=body(qb), fb=fb, obj=obj,
                grab=grab, tb=tb, planted=_feet_planted(r0))


def pick_up(style, u, nm='R', size=.35):
    """Picking a small thing (keys, a cup, a ball: `size` hu tall) off the floor in front of the foot with one hand,
    u = 0 ('stand') .. 1 (standing again, the thing held at the waist), about 1.6 s. The feet stay planted; the hips
    go back and down (further on a build whose shins cannot take the bend), the trunk bends over the soft knees and
    the other arm hangs a little back; the hand opens on the
    way down, closes on the thing (u .40 .. .50, '_touch') and brings it up. '_obj' is where the thing's middle is
    (world: on the floor until the hand closes, in the hand after)."""
    B = style['build']
    o = 'L' if nm == 'R' else 'R'
    K = _memo(('pick', _bkey(style), nm, size), lambda: _pick_keys(style, nm, size))
    hold = {o: K['arms0'][o], nm: dict(flex=22.0, abd=10.0, elbow=88.0, twist=8.0)}
    bk = [(0.0, {**K['b0'], 'fwd': 0.0}), (.40, {**K['bb'], 'fwd': K['fb']}), (.50, {**K['bb'], 'fwd': K['fb']}),
          (1.0, {**K['b0'], 'fwd': 0.0})]
    ak = [(0.0, _flat(K['arms0'])), (.40, _flat(K['armsb'])), (.50, _flat(K['armsb'])), (1.0, _flat(hold))]
    b = _track(u, bk)
    fwd = b.pop('fwd')
    p = _frame(style, b, _unflat(_track(u, ak)), K['feet'], fwd)
    w = smooth(clamp((u - .2) / .18))
    p['hand' + nm] = (hand_shape((None, 'open', w)) if w > 0 else None) if u < .40 else \
        hand_shape(('open', 'grip', smooth(clamp((u - .40) / .07))))
    p['_planted'] = list(K['planted'])
    p['_touch'] = {}
    if .40 <= u <= .50:
        p['_touch'] = {'hand on the thing': ('hand' + nm, K['tb'])}
    if u < .46:
        p['_obj'] = K['obj']
    else:
        h = world_of(p, Rig(style, p, 1.0).J['hand' + nm])
        p['_obj'] = tuple(h[i] + K['obj'][i] - K['grab'][i] for i in range(3))
    return p


def lift_box(style):
    """the box lift() carries for a build, unless one is given: (width, height, depth) in hu"""
    B = style['build']
    wide = max(r[1] for r in style['torso']) * BULK.get(outfit_of(style), 1.0)   # the arms come down past the body to it
    w = max(1.7 * B['shW'], 2 * wide + .12)
    # deep enough to read as a box, shallow enough that the hands reach its sides held against the belly
    r = Rig(style, named('stand', style), 1.0)
    S = r.J['shR']
    y = r.hipC[2] - .25 * B['torso']
    arm = .9 * (B['upper'] + B['fore'] + .55 * B['hand'])
    fmax = S[0] + math.sqrt(max(arm ** 2 - (w / 2 + .06 - S[1]) ** 2 - (y - S[2]) ** 2, 0.0))
    d = clamp(2 * (fmax - _belly(style, .75) - .02), .25 * B['torso'], .45 * B['torso'])
    return (w, .5 * B['torso'], d)


def _lift_keys(style, ld, box):
    B = style['build']
    L = B['thigh'] + B['shin']
    w, h, d = box
    stand, r0 = _stand_rig(style)
    feet = {f: (r0.J['ankle' + f][0], r0.J['ankle' + f][2], r0.J['pitch' + f]) for f in 'RL'}
    arms0 = _arms_of(style, stand)
    gs = w / 2 + .06                                       # the palms on the box's sides, halfway up
    # the end: standing, leaning back by the weight, the box against the belly a little above the hip joints
    qe = pose(lean=-lerp(*WEIGHT['back'], ld), drop=.025 * L * ld, nod=-2.0)
    _set_arms(qe, arms0)
    for f in 'RL':
        _put_foot(style, qe, f, *feet[f])
    re_ = Rig(style, qe, 1.0)
    for k in range(8):                                     # against the belly; lower where short arms cannot reach round it
        yb = re_.hipC[2] - (.25 - .05 * k) * B['torso']
        bel = re_.body((_belly(style, (yb - re_.hipC[2]) / B['torso'] + 1), 0.0, yb))
        box_e = (bel[0] + d / 2 + .02, 0.0, bel[2])
        miss = max(arm_to(style, qe, nm, (box_e[0], sd * gs, box_e[2]), pole=(-.6, .6, .5)) for nm, sd in (('R', 1), ('L', -1)))
        if miss < TOUCH_TOL * .3:
            break
    toe = max(r0.J['toeR'][0], r0.J['toeL'][0])
    best = None
    # the hips stay above the knees and the chest comes forward over the box, the arms hang straight down to it:
    # a trunk at 46 degrees first sank the hips below the knees, a squat to the floor rather than a lift
    for lean in (58.0, 52.0, 64.0, 46.0, 40.0, 34.0):
        for fk in (.2, .3, .4, .5, .6):
            fb = -fk * B['thigh']
            q = pose(lean=lean, nod=-16.0)
            _set_arms(q, arms0)
            bf = toe + .05 + d / 2
            for _ in range(4):                             # the box in front of the knees: they come forward as it goes down
                g = [(bf - fb, sd * gs, -.5 * h) for sd in (1, -1)]
                q['drop'] = max(_reach_drop(style, q, 'R', g[0], k=.95), _reach_drop(style, q, 'L', g[1], k=.95))
                for f in 'RL':
                    _put_foot(style, q, f, feet[f][0] - fb, feet[f][1], feet[f][2])
                r = Rig(style, q, 1.0)
                kf = max(r.J['kneeR'][0], r.J['kneeL'][0]) + B['wKnee'] * .55 + fb
                nb = max(toe + .05, kf + .03) + d / 2
                if abs(nb - bf) < 1e-3:
                    break
                bf = nb
            log = Log()
            miss = max(arm_to(style, q, nm, gg, pole=(-.6, .6, .5)) for nm, gg in zip('RL', g))
            Rig(style, q, 1.0, log)
            deep = max(q['leg' + f]['knee'] for f in 'RL') > LIMITS['knee'][1] - 5      # room for the set's sink
            if not (log.clamped or log.gaps or deep) and miss < TOUCH_TOL * .3 and fb <= _hip_back(style, feet['R'], q['drop']):
                best = (q, fb, bf)
                break
        if best:
            break
    q, fb, bf = best
    body = lambda p: dict(lean=p['lean'], nod=p['nod'], drop=p['drop'])
    bb = body(q)
    for k in (1.0, .6, .3, 0.0):            # sets: sinks into the legs, chest up (as far as the hands stay on the box)
        bs = dict(bb, drop=bb['drop'] + .012 * L * ld * k, lean=bb['lean'] - 3 * ld * k)
        fs = min(fb, _hip_back(style, feet['R'], bs['drop']))
        qs = _frame(style, bs, _arms_of(style, q), feet, fs)
        miss = max(arm_to(style, qs, nm, (bf - fs, sd * gs, -.5 * h), pole=(-.6, .6, .5)) for nm, sd in (('R', 1), ('L', -1)))
        a_b, a_s = _arms_of(style, q), _arms_of(style, qs)
        for w in (.25, .5, .75):              # the hands stay on the box all through the set, not only at its ends
            bw = {kk: lerp(bb[kk], bs[kk], smooth(w)) for kk in bb}
            fw = min(fb, _hip_back(style, feet['R'], bw['drop']))
            qw = _frame(style, bw, {nm: {kk: lerp(a_b[nm][kk], a_s[nm][kk], smooth(w)) for kk in a_b[nm]} for nm in 'RL'}, feet, fw)
            rw = Rig(style, qw, 1.0)
            miss = max([miss] + [v_len(v_add(rw.J['hand' + nm], v_scale((bf - fw, sd * gs, -.5 * h), -1))) for nm, sd in (('R', 1), ('L', -1))])
        if miss < TOUCH_TOL * .5:
            break
    return dict(feet=feet, arms0=arms0, armsb=_arms_of(style, q), armss=_arms_of(style, qs), armse=_arms_of(style, qe),
                b0=body(stand), bb=bb, bs=bs, be=body(qe), fb=fb, box0=(bf, 0.0, -.5 * h), box_e=box_e, gs=gs,
                planted=_feet_planted(r0))


def _spread_to(style, p, nm, s):
    """opens or closes arm nm of pose p (its abduction only) until its hand is s hu out from the middle"""
    side = 1 if nm == 'R' else -1
    lo, hi = 0.0, 120.0
    for _ in range(22):
        a = (lo + hi) / 2
        p['arm' + nm] = {**p['arm' + nm], 'abd': a}
        if side * Rig(style, p, 1.0).J['hand' + nm][1] < s:
            lo = a
        else:
            hi = a
    p['arm' + nm] = {**p['arm' + nm], 'abd': (lo + hi) / 2}


def _lift_frame(style, u, ld, K):
    """lift()'s body and arms at u, before the hands are put on the box"""
    t0 = .30
    t1 = t0 + lerp(*WEIGHT['hold'], ld)                  # the set: hands on, the body loads before it rises
    tm = (t1 + 1) / 2
    if u <= t1:
        b = _track(u, [(0.0, {**K['b0'], 'fwd': 0.0}), (t0, {**K['bb'], 'fwd': K['fb']}), (t1, {**K['bs'], 'fwd': K['fb']})])
    else:
        legs = _pchip(u, [t1, tm, 1.0], [0.0, .5 - .12 * ld, 1.0])        # the legs drive first ...
        trunk = _pchip(u, [t1, tm, 1.0], [0.0, .3 - .1 * ld, 1.0])        # ... and the trunk comes up after them
        b = dict(drop=lerp(K['bs']['drop'], K['be']['drop'], legs), lean=lerp(K['bs']['lean'], K['be']['lean'], trunk),
                 nod=lerp(K['bs']['nod'], K['be']['nod'], trunk), fwd=lerp(K['fb'], 0.0, legs))
    b['fwd'] = min(b['fwd'], _hip_back(style, K['feet']['R'], b['drop']))
    fwd = b.pop('fwd')
    if u <= t0:
        arms = _unflat(_track(u, [(0.0, _flat(K['arms0'])), (t0, _flat(K['armsb']))]))
    elif u <= t1:             # the set: from the hands' hold as they arrive to their hold as the body has loaded
        w = smooth((u - t0) / (t1 - t0))
        arms = {nm: {kk: lerp(K['armsb'][nm][kk], K['armss'][nm][kk], w) for kk in K['armsb'][nm]} for nm in 'RL'}
    else:                     # the arms swing the box up to the belly; only their spread is held, so the box stays whole
        m = _pchip(u, [t1, tm, 1.0], [0.0, .42 - .1 * ld, 1.0])
        arms = {nm: {kk: lerp(K['armss'][nm][kk], K['armse'][nm][kk], m) for kk in K['armss'][nm]} for nm in 'RL'}
    return _frame(style, b, arms, K['feet'], fwd), (t0, t1, tm)


def _lift_spread(style, ld, K):
    """how far out the hands hold the box: its own half width, or more where the arms cannot close in that far"""
    gs = K['gs']
    for i in range(41):
        p, (t0, t1, tm) = _lift_frame(style, lerp(.30, 1.0, i / 40), ld, K)
        p['armR'] = {**p['armR'], 'abd': 0.0}
        gs = max(gs, Rig(style, p, 1.0).J['handR'][1] + .005)
    return gs


def lift(style, u, load=.7, box=None):
    """Lifting a box off the floor with both hands, u = 0 ('stand') .. 1 (standing, the box held against the belly),
    about 2 s for a heavy one. A squat: the feet stay planted, the hips go back and down and the back stays
    straighter than in pick_up, the chin up; the hands take the box by its sides (u .3), the body sets and strains
    for a beat that grows with the load (sinks a little into the legs, chest up), the legs drive up first and the
    trunk follows, the box comes in to the belly; a heavier box leans the body further back at the end (the lean
    says the weight). load 0..1; box = (width, height, depth) in hu (lift_box() by default). '_obj' is the box's
    middle (world) and '_box' its size as drawn (a build whose arms cannot close in that far gets a wider box),
    '_strain' how hard it pulls now (0..1: face_mix('neutral', 'strain', ...)); the hands stay on its sides from
    u .3 ('_touch')."""
    ld = clamp(load)
    box = tuple(box or lift_box(style))
    for _ in range(3):        # a box too narrow for where these arms can close in is made wider, and fitted again
        K = _memo(('lift', _bkey(style), round(ld, 4), box), lambda: _lift_keys(style, ld, box))
        gs = _memo(('liftgs', _bkey(style), round(ld, 4), box), lambda: _lift_spread(style, ld, K))
        if gs <= K['gs'] + 1e-3:
            break
        box = (round(box[0] + 2 * (gs - K['gs']), 4), box[1], box[2])
    p, (t0, t1, tm) = _lift_frame(style, u, ld, K)
    fwd = p['_fwd']
    p['_planted'] = list(K['planted'])
    p['_touch'] = {}
    p['_box'] = (box[0] + 2 * (gs - K['gs']), box[1], box[2])
    if t0 < u <= t1:
        for nm, sd in (('R', 1), ('L', -1)):
            p['_touch'][f'hand {nm} on the box'] = ('hand' + nm, (K['box0'][0] - fwd, sd * K['gs'], K['box0'][2]))
    if u > t1:
        for nm in 'RL':
            _spread_to(style, p, nm, gs)
        hR = Rig(style, p, 1.0).J['handR']
        for nm, sd in (('R', 1), ('L', -1)):
            p['_touch'][f'hand {nm} on the box'] = ('hand' + nm, (hR[0], sd * gs, hR[2]))
        p['_obj'] = world_of(p, (hR[0], 0.0, hR[2]))
    else:
        p['_obj'] = K['box0']
    w = smooth(clamp((u - .12) / (t0 - .12)))
    for nm in 'RL':
        p['hand' + nm] = hand_shape((None, 'flat', w)) if w > 0 else None
    p['_strain'] = ld * (smooth(clamp((u - t0) / (t1 - t0))) if u < t1 else 1 - .7 * smooth(clamp((u - tm) / (1 - tm))))
    return p


def _walk_planted(p, dist, names='RL'):
    """the '_planted' points of a walk() pose: each stance foot's heel or toe (both when flat), one label a step"""
    out = []
    c0 = dist / p['_stride']
    for nm, off in (('R', 0.0), ('L', .5)):
        piv = p['_contact'][nm][0]
        if piv == 'swing' or nm not in names:
            continue
        m = math.floor(c0 + off)
        for q in {'heel': ('heel',), 'toe': ('toe',), 'flat': ('heel', 'toe')}[piv]:
            out.append((f'foot {nm} {q} step {m}', q + nm, None))
    return out


def _carry_keys(style, ld, nm, width):
    B = style['build']
    side = 1 if nm == 'R' else -1
    q = pose(side=-side * lerp(*WEIGHT['carry_bend'], ld))
    need = B['hipW'] + .55 * B['wThigh'] + width / 2 + .04 * B['hand']      # the load clears the thigh
    lo, hi = 0.0, 40.0
    for _ in range(24):
        a = (lo + hi) / 2
        q['arm' + nm] = dict(flex=0.0, abd=a, elbow=4.0)
        r = Rig(style, q, 1.0)
        if side * r.J['hand' + nm][1] < need:
            lo = a
        else:
            hi = a
    return hi


def carry_side(style, dist, load=.6, nm='R', yaw=0.0, width=None):
    """Walking with a heavy thing in one hand (a bucket, a suitcase, shopping), the walk driven by the distance:
    the trunk bends AWAY from the load (more for a heavier one: 'side'), the loaded arm hangs straight and out just
    far enough that the load (width hu across, default half a hip) clears the leg, and hardly swings; the free arm
    goes out for balance. load 0..1. '_obj' is where the handle is (world, in the closed hand); the steps shorten
    and the feet lift less as the load grows (walk's energy)."""
    B = style['build']
    ld = clamp(load)
    side, o = (1, 'L') if nm == 'R' else (-1, 'R')
    width = B['hipW'] if width is None else width
    p = walk(style, dist, yaw=yaw, energy=-.35 * ld)
    p['side'] = -side * lerp(*WEIGHT['carry_bend'], ld)
    abd = _memo(('carry', _bkey(style), round(ld, 4), nm, round(width, 4)), lambda: _carry_keys(style, ld, nm, width))
    c = (dist / p['_stride'] + (0.0 if nm == 'R' else .5)) % 1.0
    sw = math.cos(2 * math.pi * c)
    p['arm' + nm] = dict(flex=-3 * sw * (1 - ld), abd=abd, elbow=4.0)
    fl = p['arm' + o]
    p['arm' + o] = dict(flex=fl['flex'] * .6, abd=12 + 18 * ld, elbow=fl['elbow'] + 6)
    p['hand' + nm] = 'grip'
    clear_arms(style, p, sides=o)
    p['_dist'] = dist
    p['_planted'] = _walk_planted(p, dist)
    p['_obj'] = world_of(p, Rig(style, p, 1.0).J['hand' + nm])
    return p


def _push_keys(style, ld, pull):
    B = style['build']
    lean = lerp(*WEIGHT['pull_lean' if pull else 'push_lean'], ld)
    q = pose(lean=lean, drop=walk(style, 0.0, energy=-.75 * ld)['drop'])
    r = Rig(style, q, 1.0)
    arm = B['upper'] + B['fore'] + .55 * B['hand']
    S = r.J['shR']
    dx, dy = (.8, .35) if pull else (.68, .5)
    hy = S[2] + dy * arm
    hf = S[0] + dx * arm * (1 - .15 * ld if not pull else 1.0)
    gs = B['shW'] * .85
    for nm, sd in (('R', 1), ('L', -1)):
        q['arm' + nm] = dict(default_pose()['arm' + nm], pron=90.0)
        arm_to(style, q, nm, (hf, sd * gs, hy), pole=(-.4, .8, .6))
    return dict(lean=lean, arms=_arms_of(style, q), handle=(hf, gs, hy))


def push(style, dist, load=.5, pull=False, yaw=0.0):
    """Pushing something heavy along (a cart, a trolley, a stuck sofa), or with pull=True dragging it while walking
    backward, driven by the distance covered (dist >= 0, hu; pulling, the body moves BACK: draw it at x - dist). The
    body angle says the load (0 light .. 1 heavy): pushing leans into it, pulling sits back from it, more for more;
    the steps shorten and the feet hardly lift; both hands stay on the handle ('_touch'), which keeps its place
    ahead of the body ('_obj', world, its middle: the thing moves with the person)."""
    ld = clamp(load)
    K = _memo(('push', _bkey(style), round(ld, 4), bool(pull)), lambda: _push_keys(style, ld, pull))
    d = -dist if pull else dist
    p = walk(style, d, yaw=yaw, energy=-.75 * ld)
    p['lean'] = K['lean']
    p['nod'] = -.55 * K['lean'] if not pull else 6.0 - .3 * K['lean']     # eyes ahead pushing; on the load pulling
    _set_arms(p, K['arms'])
    p['handR'] = p['handL'] = 'grip'
    p['_dist'] = d
    p['_planted'] = _walk_planted(p, d)
    hf, gs, hy = K['handle']
    p['_touch'] = {f'hand {nm} on the handle': ('hand' + nm, (hf, sd * gs, hy)) for nm, sd in (('R', 1), ('L', -1))}
    p['_obj'] = world_of(p, (hf, 0.0, hy))
    return p


def arm_rests(style):
    """where the hands rest on the arms of the chair sit_hands(rest='arms') sits on: (f, s, y) of the right palm in the
    world of the move (f from the standing point, y down, the floor 0); the left is at -s. Draw the arm rests under it."""
    B = style['build']
    q = named('sit-chair', style)
    hip = B['ankle'] + B['thigh'] + B['shin'] - q['drop']
    seat = hip - B['wThigh'] * .5
    # the hands push on the front ends of the rests, well ahead of the hips: nearer the hips, a hand ended behind
    # a shoulder that leans forward, past how far a shoulder reaches back, and the elbows rose out to the sides
    return (-B['thigh'] * .96 + .7 * B['thigh'], B['hipW'] + .5 * B['wThigh'] + .2, -(seat + .42 * B['torso']))


SIT_ARMS_LEAN = .4      # how much of sit_down's forward lean is left when the hands on the arm rests take the weight


def _sit_body(style, u, rest):
    """sit_hands()'s legs, hips and trunk at u: sit_down's, the trunk kept upright where the arm rests hold it"""
    p = sit_down(style, u)
    if rest == 'arms':
        p['lean'] *= SIT_ARMS_LEAN
    return p


def _sit_keys(style, rest):
    B = style['build']
    stand, r0 = _stand_rig(style)
    arms0 = _arms_of(style, stand)
    arm = .97 * (B['upper'] + B['fore'] + .55 * B['hand'])
    first = 1.0
    for i in range(201):                                   # the first moment the hands can reach what they rest on
        u = i / 200
        p = _sit_body(style, u, rest)
        r = Rig(style, p, 1.0)
        if all(v_len(v_add(r.J['sh' + nm], v_scale(_sit_target(style, p, rest, nm, r), -1))) < arm for nm in 'RL'):
            first = u
            break
    u0 = first
    for pole in SIT_POLES[rest]:                           # the first elbow that reaches the rest every frame
        first = u0
        while True:                                        # near enough: now on, where the arm truly reaches
            p = _sit_body(style, first, rest)
            _set_arms(p, arms0)
            if _sit_arms(style, p, rest, pole) < TOUCH_TOL * .2 or first >= 1.0:
                break
            first = min(1.0, first + .005)
        armsF = _arms_of(style, p)
        if pole is None:
            break
        ok, prev = True, None
        for i in range(41):
            q = _sit_body(style, lerp(first, 1.0, i / 40), rest)
            _set_arms(q, armsF)
            ok = _sit_arms(style, q, rest, pole) < TOUCH_TOL * .4
            el = Rig(style, q, 1.0).J['elbowR']
            ok = ok and (prev is None or v_len(v_add(el, v_scale(prev, -1))) < .05)
            prev = el
            if not ok:
                break
        if ok:
            break
    return dict(arms0=arms0, first=first, armsF=armsF, pole=pole)


def _sit_target(style, p, rest, nm, r=None):
    B = style['build']
    sd = 1 if nm == 'R' else -1
    if rest == 'arms':
        a = arm_rests(style)
        return (a[0] - p['_fwd'], sd * a[1], a[2])
    r = r or Rig(style, p, 1.0)
    K_, H_ = r.J['knee' + nm], r.J['hip' + nm]
    t = tuple(lerp(H_[i], K_[i], .9) for i in range(3))
    return (t[0], t[1], t[2] - .55 * B['wThigh'] - .05)


# the elbows of sit_hands, in the order tried: on the rests they go back and only as far out as the build needs (a
# short arm on a wide body goes further out); None is arm_to's own choice frame by frame (the knees: they always reach)
SIT_POLES = dict(arms=((-.6, .6, .6), (-.45, .8, .55), (-.3, 1.0, .5), None), knees=(None,))


def _sit_arms(style, p, rest, pole=None):
    """puts both hands on what they rest on (the elbows toward pole, kept every frame; None: arm_to's choice); the
    worse miss"""
    r = Rig(style, p, 1.0)
    miss = 0.0
    for nm in 'RL':
        tg = _sit_target(style, p, rest, nm, r)
        if pole is None:
            miss = max(miss, arm_to(style, p, nm, tg, pole=(-.6, .6, .6) if rest == 'arms' else (-.2, 1.0, .4)))
        else:
            miss = max(miss, arm_to(style, p, nm, tg, pole=pole, fallback=False))
    return miss


def sit_hands(style, u, rest='knees'):
    """Sitting down (sit_down's legs, hips and trunk) with the hands taking some of the weight: rest='knees', the hands come
    onto the knees as the trunk leans over them and stay there; rest='arms', onto the arm rests of a chair
    (arm_rests(), their front ends), which they reach before the hips come down and hold to the end, the trunk
    upright as the arms take the weight (SIT_ARMS_LEAN of sit_down's lean). Standing up is the same run
    backward (1 - u): the hands push off. Starts as sit_down starts; u = 1 is the seated pose to hold. '_touch'
    from the moment the hands arrive."""
    K = _memo(('sit', _bkey(style), rest), lambda: _sit_keys(style, rest))
    p = _sit_body(style, u, rest)
    if u < K['first']:                                     # on the way: from the standing arms to where they arrive
        w = smooth(u / K['first'])
        _set_arms(p, {nm: {kk: lerp(K['arms0'][nm][kk], K['armsF'][nm][kk], w) for kk in K['arms0'][nm]} for nm in 'RL'})
    else:
        _set_arms(p, K['armsF'])
        _sit_arms(style, p, rest, K['pole'])
    w = smooth(clamp(u / max(K['first'], 1e-3)))
    for nm in 'RL':
        p['hand' + nm] = hand_shape((None, 'flat', w)) if w > 0 else None
    p['_planted'] = [(f'foot {nm} {q}', q + nm, None) for nm in 'RL' for q in ('heel', 'toe')]
    p['_touch'] = {}
    if u >= K['first']:
        r = Rig(style, p, 1.0)
        for nm in 'RL':
            p['_touch'][f'hand {nm} on the {"arm rest" if rest == "arms" else "knee"}'] = ('hand' + nm, _sit_target(style, p, rest, nm, r))
    return p


def _kneel_keys(style, name='kneel'):
    B = style['build']
    L = B['thigh'] + B['shin']
    stand, r0 = _stand_rig(style)
    kn = named(name, style)
    rk = Rig(style, kn, 1.0)
    fe = r0.J['toeR'][0] - (B['foot'] - B['heel']) - rk.J['ankleR'][0]   # the body ends this far back: the right toe stays put
    toeL = (rk.J['toeL'][0] + fe, rk.J['toeL'][2])        # where the left toe goes, and stays (world)
    # the back foot lands on the ball of the foot on its last spot while the body sinks back over the front leg (a
    # lunge): the first landing (least deep, least far back, flattest foot) whose legs stay inside their limits
    found = None
    for dk in (.45, .55, .65, .75, .85, .95):
        for fk in (.7, .8, .9, 1.0):
            for pl in (-60.0, -75.0, -90.0, -105.0):
                a = _ankle(B, toeL[0] - (B['foot'] - B['heel']), pl, 'toe')
                landL = (a[0], a[1] + toeL[1], pl)
                fa, da = fk * fe, dk * kn['drop']
                qa = pose(drop=da, lean=2.0)
                _put_foot(style, qa, 'R', r0.J['ankleR'][0] - fa, r0.J['ankleR'][2], r0.J['pitchR'])
                _put_foot(style, qa, 'L', landL[0] - fa, landL[1], pl)
                log = Log()
                ra = Rig(style, qa, 1.0, log)
                fl, kl, al = ra.J['anglesleg' + 'L']
                room = fl > LIMITS['hip'][0] + 3 and kl < LIMITS['knee'][1] - 5 and qa['legR']['ankle'] < LIMITS['ankle'][1] - 4
                if not (log.clamped or log.gaps) and room:
                    found = (landL, fa, da, (fl, kl, al))
                    break
            if found:
                break
        if found:
            break
    landL, fa, da, (fl, kl, al) = found
    ke = rk.J['anglesleg' + 'L']
    arms_k = _arms_of(style, kn)
    arms_a = {nm: dict(v, abd=v['abd'] + 6) for nm, v in _arms_of(style, stand).items()}    # a little out to balance
    return dict(fe=fe, toeL=toeL, landL=landL, fa=fa, da=da, legA=(fl, kl, al), legE=ke,
                absL=kn['legL'].get('abd', 3), ankR0=(r0.J['ankleR'][0], r0.J['ankleR'][2], r0.J['pitchR']),
                ankL0=(r0.J['ankleL'][0], r0.J['ankleL'][2], r0.J['pitchL']), ankRe=(rk.J['ankleR'][0] + fe, rk.J['ankleR'][2]),
                arms0=_arms_of(style, stand), arms_a=arms_a, arms_k=arms_k, kn=kn, toeR=r0.J['toeR'][0])


KNEEL_STEP = .55      # kneel_down: the share of the move the back foot takes to step back (the body sinking); the rest lowers onto the knee


def kneel_down(style, u, short=False):
    """Going down on one knee from standing, u = 0 ('stand') .. 1 (the 'kneel' pose, the body moved back by '_fwd'),
    about 1.4 s; getting up is the same run backward (1 - u). The left foot steps back and lands on the ball of the
    foot (u .38); the hips go down and back over it until the knee rests on the floor, the toes staying where they
    landed, the right foot flat where it stood all along; the right hand comes to rest on the front knee. Hold
    kneel_down(st, 1.0) afterwards (the named pose drawn at the moved point). short=True (round 3) kneels into
    'kneel-short': a short step back, the hips going down more than back, no lunge."""
    B = style['build']
    L = B['thigh'] + B['shin']
    if short:
        K = _memo(('kneel-short', _bkey(style)), lambda: _kneel_keys(style, 'kneel-short'))
    else:
        K = _memo(('kneel', _bkey(style)), lambda: _kneel_keys(style))
    ts = KNEEL_STEP
    # the right foot: flat where it stood (its heel comes down the last two degrees as the body goes back)
    w = smooth(clamp(u))
    pR = lerp(K['ankR0'][2], 0.0, w)
    if u <= ts:
        s = u / ts
        bd = _track(s, [(0.0, dict(drop=0.0, lean=0.0, fwd=0.0)), (1.0, dict(drop=K['da'], lean=2.0, fwd=K['fa']))])
        fwd = bd.pop('fwd')
        p = pose(**bd)
        e = smooth(s)                                       # the back foot's swing: up, back, onto the ball of the foot
        x0, y0, p0 = K['ankL0']
        x1, y1, p1 = K['landL']
        af, ay = lerp(x0, x1, e), lerp(y0, y1, e) - .07 * L * math.sin(math.pi * s) ** 1.2
        _put_foot(style, p, 'L', af - fwd, ay, lerp(p0, p1, smooth(clamp(s * 1.2))))
        arms = _unflat(_track(s, [(0.0, _flat(K['arms0'])), (1.0, _flat(K['arms_a']))]))
    else:
        s = (u - ts) / (1 - ts)
        e = smooth(s)
        fl, kl, al = (lerp(K['legA'][i], K['legE'][i], e) for i in range(3))
        p = pose(lean=lerp(2.0, K['kn']['lean'], e), legL=dict(flex=fl, knee=kl, ankle=al, abd=K['absL']))
        # the hips go where the left leg's angles put them with its toe on its spot
        rr = Rig(style, dict(p, drop=0.0), 1.0)
        toe = rr.J['toeL']
        p['drop'] = K['toeL'][1] - toe[2]
        fwd = K['toeL'][0] - toe[0]
        p['footL'] = None
        arms = _unflat(_track(s, [(0.0, _flat(K['arms_a'])), (1.0, _flat(K['arms_k']))]))
    # the right ankle: under the toe it pivots on while the heel comes down, then flat on its spot
    fR = K['toeR'] - (B['foot'] - B['heel']) * math.cos(rad(pR)) - B['ankle'] * math.sin(rad(pR))
    yR = lerp(K['ankR0'][1], K['ankRe'][1], w)
    _put_foot(style, p, 'R', fR - fwd, yR, pR)
    _set_arms(p, arms)
    p['_fwd'] = fwd
    p['_planted'] = [('foot R toe', 'toeR', None)] + ([('foot R heel', 'heelR', None)] if u > .98 else [])
    if u >= ts:
        p['_planted'].append(('foot L toe', 'toeL', -K['toeL'][1]))
    if u <= 0.0:
        p['_planted'] = _feet_planted(Rig(style, named('stand', style), 1.0))
    return p


def _trunk_angle(style, p):
    """the trunk's angle from upright (degrees, + leaning forward), hip joints to the base of the neck"""
    r = Rig(style, p, 1.0)
    h, n = r.hipC, r.J['neckB']
    return math.degrees(math.atan2(n[0] - h[0], h[2] - n[2]))


ELBOW_OUT_MAX = 55.0    # degrees from hanging: hands pushing on arm rests keep the elbows back (they rose to 71, like wings)


def _elbows_out(style, p):
    """how far out to the side the upper arms of pose p stand, in degrees from hanging straight down (0) to level
    with the shoulders (90), seen from the front: the larger of the two"""
    r = Rig(style, p, 1.0)
    m = 0.0
    for nm, sd in (('R', 1), ('L', -1)):
        S, E = r.J['sh' + nm], r.J['elbow' + nm]
        m = max(m, math.degrees(math.atan2(sd * (E[1] - S[1]), E[2] - S[2])))
    return m


def weight_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), quick=False):
    """Problems of the moves with weight as strings (empty when sound): every action_report problem of pick_up,
    lift (light and heavy), carry_side, push and pull, sit_hands (knees, arm rests) and kneel_down, each starting or
    ending at the pose it joins; and that the weight shows: pushing leans in more and pulling sits back more as the
    load grows, a heavier box leans the body further back at the end of a lift, a one-sided carry bends the trunk
    away from the load (more for more) while the loaded hand stays within a twentieth of a head of one height, and
    hands on arm rests keep the elbows back (_elbows_out at most ELBOW_OUT_MAX from the moment they arrive)."""
    bad = []
    n_ = 60 if quick else 120
    stand = 'stand'
    bad += action_report(pick_up, names=names, steps=n_, start=stand, label='pick_up')
    for ld in (0.0, 1.0):
        bad += action_report(lift, names=names, steps=n_, start=stand, label=f'lift load {ld:g}', load=ld)
    bad += action_report(kneel_down, names=names, steps=n_, start=stand, end='kneel', label='kneel_down')
    for rest in ('knees', 'arms'):
        bad += action_report(sit_hands, names=names, steps=n_ // 2 * 2 if not quick else 50, start=lambda st: sit_down(st, 0.0),
                             label=f'sit_hands {rest}', rest=rest)
    for nm in ('R', 'L'):
        bad += action_report(carry_side, names=names, steps=240 if quick else 480, span=(0, 8), legs=False,
                             label=f'carry_side {nm}', load=1.0, nm=nm)
    for pull in (False, True):
        bad += action_report(push, names=names, steps=240 if quick else 480, span=(0, 8), legs=False,
                             label='pull' if pull else 'push', load=1.0, pull=pull)
    for n in names:
        st = STYLES[n]
        for pull in (False, True):
            a = [_trunk_angle(st, push(st, 1.0, load=ld, pull=pull)) for ld in (0.0, .5, 1.0)]
            ok = a[0] > a[1] > a[2] if pull else a[0] < a[1] < a[2]
            if not ok:
                bad.append(f'{n} {"pull" if pull else "push"}: the trunk does not say the load ({", ".join(f"{x:.1f}" for x in a)} degrees for loads 0, .5, 1)')
        e = [_trunk_angle(st, lift(st, 1.0, load=ld)) for ld in (0.0, .5, 1.0)]
        if not e[0] > e[1] > e[2]:
            bad.append(f'{n} lift: a heavier box does not lean the body further back ({", ".join(f"{x:.1f}" for x in e)} degrees)')
        for nm, sd in (('R', 1), ('L', -1)):
            bends = [carry_side(st, 1.0, load=ld, nm=nm).get('side', 0.0) for ld in (0.0, .5, 1.0)]
            if not all(-sd * b > 0 for b in bends) or not abs(bends[0]) < abs(bends[1]) < abs(bends[2]):
                bad.append(f'{n} carry_side {nm}: the trunk does not bend away from the load, more for more ({bends})')
            ys = [carry_side(st, d * .05, load=1.0, nm=nm)['_obj'][2] for d in range(80)]
            if max(ys) - min(ys) > .05:
                bad.append(f'{n} carry_side {nm}: the load bobs {max(ys) - min(ys):.3f} hu')
        K = _memo(('sit', _bkey(st), 'arms'), lambda: _sit_keys(st, 'arms'))
        out = max(_elbows_out(st, sit_hands(st, lerp(K['first'], 1.0, i / 20), rest='arms')) for i in range(21))
        if out > ELBOW_OUT_MAX:
            bad.append(f'{n} sit_hands arms: the elbows rise out to the sides ({out:.0f} degrees from hanging, allowed {ELBOW_OUT_MAX:.0f})')
    return bad


def weight_selftest():
    """True when weight_report's own measures catch the broken cases: a push that leans the same for every load,
    a carry that bends toward the load, elbows that rise out like wings on the arm rests, and (action_report's) a
    planted foot that slides in a lift"""
    st = STYLES['pop']
    seated = sit_hands(st, .7, rest='arms')
    wings = dict(seated, armR=dict(seated['armR'], abd=70.0))
    if _elbows_out(st, seated) > ELBOW_OUT_MAX or not _elbows_out(st, wings) > ELBOW_OUT_MAX:
        return False
    flat = [_trunk_angle(st, dict(push(st, 1.0, load=ld), lean=10.0)) for ld in (0.0, .5, 1.0)]
    if flat[0] < flat[1] < flat[2]:
        return False
    toward = carry_side(st, 1.0, load=1.0, nm='R')
    toward['side'] = -toward['side']
    if -toward['side'] > 0:
        return False

    def slide(s_, u):
        p = lift(s_, u, load=1.0)
        p['_fwd'] = p['_fwd'] + .04 * u
        p['footR'] = None
        return p
    return bool(action_report(slide, names=('pop',), steps=40, label='slide')) and action_selftest()


# ------------------------------------------------------------------------------- review sheets for the moves
def _scr(x, gy, k, p, q, yaw):
    """a point of a move's world (f, s, y) on a strip's cell: the person's ground point at x, gy"""
    th = rad(yaw)
    f = q[0] - p.get('_dist', 0.0)
    return x + (f * math.cos(th) - q[1] * math.sin(th)) * k, gy + q[2] * k


def _box_draw(c, cx, cy, w, h, d, yaw, k, col=SHEET_WOOD):
    """a box around (cx, cy) on the screen (its middle), w across the body, d along it, h tall, seen at this yaw"""
    th = rad(yaw)
    a = (d * math.cos(th) * k / 2, w * math.sin(th) * k / 2)          # half extents along f and across, on screen
    top, bot = cy - h * k / 2, cy + h * k / 2
    x0, x1 = cx - abs(a[0]) - abs(a[1]), cx + abs(a[0]) + abs(a[1])
    _prop(c, x0, top, x1, bot, col, 2)
    c.set_source_rgba(0, 0, 0, .18); c.set_line_width(1)
    c.move_to(cx - abs(a[0]) + abs(a[1]), top); c.line_to(cx - abs(a[0]) + abs(a[1]), bot); c.stroke()
    c.move_to(x0, top + h * k * .12); c.line_to(x1, top + h * k * .12); c.stroke()


def weight_sheet(path, name='pop-sam'):
    """the moves-with-weight review sheet for one build: picking a thing up, lifting a heavy box and a light one,
    carrying a bucket on one side (front and side), pushing and pulling a heavy cart, sitting down with the hands on
    the knees and on the arm rests, going down on one knee and getting up, twelve moments a row, the props placed
    from the move's own numbers ('_obj', '_box', arm_rests). weight_report() checks them."""
    st = STYLES[name]
    B = st['build']
    rows = []

    def thing(c, r, x, gy, k, p):
        X, Y = _scr(x, gy, k, p, p['_obj'], p['yaw'])
        c.set_source_rgba(*SHEET_DARK); c.arc(X, Y, .17 * k, 0, 2 * math.pi); c.fill()
        arms_over(c, lambda: person(c, x, gy, r.k * stature(st), name, p, yaw=p['yaw']), r, sides='R')

    def boxed(c, r, x, gy, k, p):
        w, h, d = p['_box']
        X, Y = _scr(x, gy, k, p, p['_obj'], p['yaw'])
        _box_draw(c, X, Y, w, h, d, p['yaw'], k)
        arms_over(c, lambda: person(c, x, gy, r.k * stature(st), name, p, yaw=p['yaw'], expr=p.get('_expr', 'neutral')), r,
                  sides='R' if math.cos(rad(p['yaw'])) > .2 else 'RL')

    def bucket(nm):
        def after(c, r, x, gy, k, p):
            X, Y = _scr(x, gy, k, p, p['_obj'], p['yaw'])
            bw, bh = B['hipW'] * k, .55 * B['torso'] * k
            c.set_source_rgba(*SHEET_DARK); c.set_line_width(1.5)
            c.arc(X, Y + .25 * bh, bw * .5, math.pi, 2 * math.pi); c.stroke()
            c.move_to(X - bw * .55, Y + .25 * bh); c.line_to(X + bw * .55, Y + .25 * bh)
            c.line_to(X + bw * .42, Y + 1.2 * bh); c.line_to(X - bw * .42, Y + 1.2 * bh); c.close_path()
            c.set_source_rgba(*SHEET_WOOD); c.fill()
            near = nm if math.sin(rad(p['yaw'])) * (1 if nm == 'R' else -1) <= 0 or abs(math.cos(rad(p['yaw']))) > .9 else ''
            if near:
                arms_over(c, lambda: person(c, x, gy, r.k * stature(st), name, p, yaw=p['yaw']), r, sides=nm)
        return after

    def cart(c, r, x, gy, k, p):
        hf = p['_obj']
        X, Y = _scr(x, gy, k, p, hf, p['yaw'])
        L_ = 1.3 * B['torso'] * k
        y0, y1 = Y + .1 * k, gy - .35 * k
        c.set_source_rgba(*SHEET_DARK); c.set_line_width(2)
        c.move_to(X, Y); c.line_to(X + .25 * k, y0 + .4 * (y1 - y0)); c.stroke()
        _prop(c, X + .25 * k, y0 + .35 * (y1 - y0), X + .25 * k + L_, y1, SHEET_WOOD, 3)
        for wx in (X + .55 * k, X + L_ - .05 * k):
            c.set_source_rgba(*SHEET_DARK); c.arc(wx, gy - .2 * k, .2 * k, 0, 2 * math.pi); c.fill()

    def chair(rest):
        def before(c, x, gy, k, p):
            H = stature(st) * k
            sx, sy = seat_x(st, x, H, p['yaw']), seat_y(st, gy, H, 'sit-chair')
            hw = .55 * B['thigh'] * k
            _prop(c, sx - hw, sy, sx + hw, sy + .25 * k, SHEET_WOOD, 2)
            _prop(c, sx - hw, sy - 1.3 * B['torso'] * k, sx - hw + .2 * k, sy + .2 * k, SHEET_WOOD, 2)
            for lx in (sx - hw + .05 * k, sx + hw - .2 * k):
                _prop(c, lx, sy, lx + .15 * k, gy, SHEET_WOOD, 1)
            if rest == 'arms':
                a = arm_rests(st)
                ax, ay = _scr(x, gy, k, p, (a[0], -a[1], a[2] + .07), p['yaw'])
                _prop(c, sx - hw, ay, ax + .12 * k, ay + .14 * k, SHEET_WOOD, 2)
                _prop(c, ax - .1 * k, ay, ax + .04 * k, sy, SHEET_WOOD, 1)
        return before

    def near_rest(c, r, x, gy, k, p):
        a = arm_rests(st)
        H = stature(st) * k
        sx = seat_x(st, x, H, p['yaw'])
        ax, ay = _scr(x, gy, k, p, (a[0], a[1], a[2] + .07), p['yaw'])
        if math.cos(rad(p['yaw'])) > -.2:
            _prop(c, sx - .55 * B['thigh'] * k + (ax - _scr(x, gy, k, p, (a[0], -a[1], 0), p['yaw'])[0]), ay, ax + .12 * k, ay + .14 * k, SHEET_WOOD, 2)
            arms_over(c, lambda: person(c, x, gy, r.k * stature(st), name, p, yaw=p['yaw']), r, sides='R')

    def frames(fn, us, yaw, after=None, before=None, note='u', **kw):
        out = []
        for u in us:
            p = fn(st, u, **kw)
            p['yaw'] = yaw
            if '_strain' in p:
                p['_expr'] = face_mix('neutral', 'strain', p['_strain'])
            if fn is push:
                p['_sheet_dx'] = -34.0
            out.append((p, before, after, f'{note} {u:.2f}'))
        return out
    us = [i / 11 for i in range(12)]
    rows.append(('pick up', 'a small thing\noff the floor\nyaw 0', name, 0, frames(pick_up, us, 0, thing)))
    rows.append(('lift', 'a heavy box\nload 1, yaw 0', name, 0, frames(lift, us, 0, boxed, load=1.0)))
    rows.append(('lift', 'a light box\nload 0, yaw 35', name, 35, frames(lift, us, 35, boxed, load=0.0)))
    tr = walk(st, 0.0)['_stride']
    ds = [tr * i / 11 for i in range(12)]
    rows.append(('carry', 'a bucket, right\nload 1, yaw 90', name, 90, frames(carry_side, ds, 90, bucket('R'), note='d', load=1.0, nm='R')))
    rows.append(('carry', 'a bucket, right\nload .5, yaw 0', name, 0, frames(carry_side, ds, 0, bucket('R'), note='d', load=.5, nm='R')))
    rows.append(('push', 'a heavy cart\nload 1, yaw 0', name, 0, frames(push, ds, 0, cart, note='d', load=1.0)))
    rows.append(('push', 'a light cart\nload 0, yaw 0', name, 0, frames(push, ds, 0, cart, note='d', load=0.0)))
    rows.append(('pull', 'walking back\nload 1, yaw 0', name, 0, frames(push, ds, 0, cart, note='d', load=1.0, pull=True)))
    rows.append(('sit', 'hands on knees\nyaw 0', name, 0, frames(sit_hands, us, 0, None, chair('knees'), rest='knees')))
    rows.append(('sit', 'on arm rests\nyaw 0', name, 0, frames(sit_hands, us, 0, near_rest, chair('arms'), rest='arms')))
    rows.append(('kneel', 'down on one knee\nyaw 0', name, 0, frames(kneel_down, us, 0)))
    rows.append(('kneel', 'getting up (1 - u)\nyaw 60', name, 60, frames(lambda s_, u: kneel_down(s_, 1 - u), us, 60)))
    _strips(path, rows)


# ================================================================ everyday poses and actions
# Named poses ('pockets', 'facepalm', 'watch', 'lap-type', 'wall-lean', 'cross-wait', 'tie-shoe') are in POSES like
# the others; what must touch something (a hand in a pocket, on the forehead, on the keys, on a shoe; a back on a wall)
# is fitted to the build by named() through DAILY_FIT, so it touches on every build. The moves (head_yes, head_no,
# beckon, stretch, check_watch, phone_walk) start and end at 'stand' or are laid over any pose.
DAILY = ('pockets', 'facepalm', 'watch', 'lap-type', 'wall-lean', 'cross-wait', 'tie-shoe')
POSES.update({
    'pockets':    dict(lean=-2, tilt=3, armR=dict(flex=-8, abd=14, elbow=40, pron=30), armL=dict(flex=-8, abd=14, elbow=40, pron=30),
                       handR='held', handL='held', legR=dict(flex=4, abd=4, knee=4, ankle=-1), legL=dict(flex=-3, abd=6, knee=1, ankle=2)),
    'facepalm':   dict(lean=6, nod=16, armR=dict(flex=60, abd=10, elbow=120, pron=-20), armL=dict(flex=20, abd=4, elbow=100, twist=94, pron=60),
                       handR='flat', handL='fist'),
    'watch':      dict(nod=24, turn=-10, armL=dict(flex=40, abd=10, elbow=100, pron=90), handL='fist'),
    'lap-type':   dict(lean=8, nod=22, drop=None, armR=dict(flex=20, abd=10, elbow=70, pron=90), armL=dict(flex=20, abd=10, elbow=70, pron=90),
                       handR='type', handL='type'),
    'wall-lean':  dict(lean=-7, nod=-4, drop=None, armR=dict(flex=30, abd=4, elbow=98, twist=94, pron=60),
                       armL=dict(flex=20, abd=4, elbow=102, twist=94, pron=60), handR='fist', handL='fist'),
    'cross-wait': dict(lean=-2, tilt=-5, armR=dict(flex=30, abd=4, elbow=98, twist=94, pron=60),
                       armL=dict(flex=20, abd=4, elbow=102, twist=94, pron=60), handR='fist', handL='fist',
                       legR=dict(flex=8, knee=12, ankle=4), legL=dict(flex=-4, abd=6, knee=0, ankle=4)),
    'tie-shoe':   dict(lean=40, nod=14, drop=None, handR='grip', handL='grip'),
})
HANDS_UP = HANDS_UP + ('facepalm',)
SEATED = SEATED + ('lap-type',)


def _head_front(style, p, r=None, up=0.0):
    """the front of the face of pose p (body frame), `up` head heights above the eyes' line; a nod slides the
    features down the head as draw_head does"""
    B = style['build']
    r = r or Rig(style, p, 1.0)
    hc = r.J['headC']
    a = rad(p.get('turn', 0.0))
    fy = p.get('nod', 0.0) / 90 * .45
    return (hc[0] + B['headRx'] * math.cos(a), B['headRx'] * math.sin(a), hc[2] + (fy - .05 - up) * B['headRy'])


def _pocket(style, r, sd):
    """where a wrist goes into a front pocket (body frame) on rig r: the front of the hips at the hip joints, or as
    high as a short arm reaches (a stubby build's hands go in at the belly)"""
    B = style['build']
    arm = B['upper'] + B['fore']
    S = r.J['shR']
    y = min(r.hipC[2] - .06 * B['torso'], S[2] + .84 * arm)
    u = clamp((y - (r.hipC[2] - B['torso'])) / B['torso'])
    rows = style['torso']
    us = [q[0] for q in rows]
    i = max(0, min(bisect.bisect_right(us, u) - 1, len(rows) - 2))
    wide = lerp(rows[i][1], rows[i + 1][1], clamp((u - us[i]) / max(us[i + 1] - us[i], 1e-9))) * BULK.get(outfit_of(style), 1.0)
    side = r.p.get('_pocket', 0.0)               # 0 a front pocket .. 1 a side pocket (a round body's)
    return (_belly(style, u) * lerp(.8, .1, side), sd * wide * lerp(.9, 1.06, side), y)


def _fit_pockets(p, style, yaw):
    for side in (0.0, .25, .5, .75, 1.0):            # the wrist at the pocket's mouth, the hand inside it: the front
        p['_pocket'] = side                          # pocket, or as far round to the side as the arms reach
        r = Rig(style, p, 1.0)
        m = max(arm_to(style, p, nm, _pocket(style, r, sd), pole=(-.8, .6, .2), part='wrist') for nm, sd in (('R', 1), ('L', -1)))
        if m < TOUCH_TOL * .5:
            break
    return p


def _fit_facepalm(p, style, yaw):
    B = style['build']
    for up in (.12, 0.0, -.12, -.24, -.36):          # the forehead, or as low on the face as keeps the elbow down in front
        q = copy.deepcopy(p)
        q['_palm'] = up
        tg = _head_front(style, q, up=up)
        m = arm_to(style, q, 'R', (tg[0] + .05 * B['hand'], tg[1], tg[2]), pole=(.4, .25, 1.0))
        r = Rig(style, q, 1.0)
        if m < TOUCH_TOL * .5 and r.J['elbowR'][2] > r.J['shR'][2] + .2 * B['upper']:
            break
    return q


def _fit_watch(p, style, yaw):
    B = style['build']
    r = Rig(style, p, 1.0)
    S = r.J['shL']
    arm = B['upper'] + B['fore']
    tg = (S[0] + .52 * arm, -.12 * B['shW'], S[2] + .38 * arm)      # the wrist up in front of the chest, a little left
    arm_to(style, p, 'L', tg, pole=(-.3, .9, .4), part='wrist')
    return p


def _fit_lap(p, style, yaw):
    B = style['build']
    r = Rig(style, p, 1.0)
    for nm, sd in (('R', 1), ('L', -1)):              # the palms on the keys of a laptop lying on the thighs
        H_, K_ = r.J['hip' + nm], r.J['knee' + nm]
        top = lerp(H_[2], K_[2], .62) - B['wThigh'] * .5
        tg = (lerp(H_[0], K_[0], .62), sd * B['shW'] * .42, top - .1 - .12 * B['hand'])
        arm_to(style, p, nm, tg, pole=(-.4, .8, .5))
    return p


def wall_at(style, pose_='wall-lean'):
    """how far behind the ground point the wall is for 'wall-lean' (hu, body frame f, negative): draw the wall's face
    there and the shoulders rest on it"""
    B = style['build']
    p = named(pose_, style) if isinstance(pose_, str) else pose_
    r = Rig(style, p, 1.0)
    bk = BULK.get(outfit_of(style), 1.0)
    shY = r.hipC[2] - B['torso']
    back = min(r.body((row[3] - row[2] * bk, 0.0, shY + row[0] * B['torso']))[0] for row in style['torso'] if row[0] <= .5)
    return back


def _fit_wall(p, style, yaw):
    B = style['build']
    L = B['thigh'] + B['shin']
    p['drop'] = .05 * L
    p['footR'] = (.15 * L, -B['ankle'], 0.0)              # the feet a step out from the wall, flat
    p['footL'] = (.23 * L, -B['ankle'], 0.0)
    return p


def _laces(style, r, p):
    """where the hands hold the laces of the front shoe (body frame) on rig r: (right, left)"""
    B = style['build']
    A = r.J['ankleR']
    dl = p.get('_laces', -.35)
    return ((A[0] + .3 * B['foot'], A[1] + .12, A[2] - .17), (A[0] + .3 * B['foot'], A[1] + dl, A[2] - .17))


def _fit_tie(p, style, yaw):
    k = named('kneel', style)
    for kk in ('drop', 'footR', 'legL', 'legR'):
        p[kk] = copy.deepcopy(k[kk])
    p['legR'] = {**p['legR'], 'abd': 0.0}               # the front foot under the hip, where both hands reach it
    p['reachR'] = None
    best = None
    for lean in (48.0, 54.0, 60.0, 66.0, 72.0):        # leaning over just far enough for both hands to reach the laces
        for dl in (-.3, -.4, -.5, -.6, -.7):
            q = copy.deepcopy(p)
            q['lean'], q['_laces'] = lean, dl
            r = Rig(style, q, 1.0)
            m = max(arm_to(style, q, nm, t, pole=(-.3, .9, .5)) for nm, t in zip('RL', _laces(style, r, q)))
            if best is None or m < best[0] - 1e-4:
                best = (m, q)
        if best[0] < TOUCH_TOL * .5:
            break
    return best[1]


def _fit_ground(p, style, yaw):
    """a pose on fixed leg angles set down so its lowest sole is on the floor"""
    r = Rig(style, p, 1.0)
    p['drop'] = p['drop'] - max(r.J[q + nm][2] for q in ('heel', 'toe') for nm in 'RL')
    return p


DAILY_FIT = {'cross-wait': _fit_ground, 'pockets': _fit_pockets, 'facepalm': _fit_facepalm, 'watch': _fit_watch, 'lap-type': _fit_lap,
             'wall-lean': _fit_wall, 'tie-shoe': _fit_tie}


def daily_touch(style, name, p=None):
    """what pose `name` must touch, as '_touch' entries {label: (joint, target)} in the body frame (empty for a pose
    that touches nothing): the hands in the pockets, the palm on the forehead, the palms on the keys, the hands at
    the laces"""
    B = style['build']
    p = p or named(name, style)
    r = Rig(style, p, 1.0)
    out = {}
    if name == 'facepalm':
        tg = _head_front(style, p, r, up=p.get('_palm', .12))
        out['palm on the forehead'] = ('handR', (tg[0] + .05 * B['hand'], tg[1], tg[2]))
    if name == 'pockets':
        for nm, sd in (('R', 1), ('L', -1)):
            out[f'wrist {nm} at the pocket'] = ('wrist' + nm, _pocket(style, r, sd))
    if name == 'tie-shoe':
        for nm, t in zip('RL', _laces(style, r, p)):
            out[f'hand {nm} at the laces'] = ('hand' + nm, t)
    if name == 'lap-type':
        for nm, sd in (('R', 1), ('L', -1)):
            H_, K_ = r.J['hip' + nm], r.J['knee' + nm]
            top = lerp(H_[2], K_[2], .62) - B['wThigh'] * .5
            out[f'hand {nm} on the keys'] = ('hand' + nm, (lerp(H_[0], K_[0], .62), sd * B['shW'] * .42, top - .1 - .12 * B['hand']))
    return out


def daily_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute', 'pop-sam'), yaws=(0, 45, 90, -90), poses=DAILY):
    """Problems of the everyday poses as strings (empty when sound), each on every build in front, three-quarter,
    side and back view: a joint past its limit or a limb past its reach, a foot off the floor (not the kneeling
    one), a hand off what it must touch (daily_touch), a bone whose length differs between the views (the same pose
    must not grow or shrink a limb as it turns), and for 'wall-lean' a back that is off the wall (wall_at) by more
    than TOUCH_TOL."""
    bad = []
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
    for n in names:
        st = STYLES[n]
        B = st['build']
        for name in poses:
            lens = None
            for y in yaws:
                log = Log()
                r = person(cairo.Context(s), 0, 0, 600, n, name, yaw=y, log=log)
                tag = f'{n} {name} at yaw {y}'
                if log.clamped or log.gaps:
                    bad.append(f'{tag}: {(log.clamped + log.gaps)[0]}')
                for nm in 'RL':
                    low = max(r.J['heel' + nm][2], r.J['toe' + nm][2])
                    if (name != 'tie-shoe' or nm == 'R') and abs(low) > .02:
                        bad.append(f'{tag}: foot {nm} is {low:.3f} hu off the floor')
                now = {b: v_len(v_add(r.J[b2 + nm], v_scale(r.J[b1 + nm], -1))) for nm in 'RL'
                       for b, b1, b2 in (('upper' + nm, 'sh', 'elbow'), ('fore' + nm, 'elbow', 'wrist'),
                                         ('thigh' + nm, 'hip', 'knee'), ('shin' + nm, 'knee', 'ankle'))}
                if lens and max(abs(now[b] - lens[b]) for b in now) > 1e-6:
                    bad.append(f'{tag}: a limb is a different length than in the first view')
                lens = lens or now
                for lb, (jn, tg) in daily_touch(st, name, r.p).items():
                    m = v_len(v_add(r.J[jn], v_scale(tg, -1)))
                    if m > TOUCH_TOL:
                        bad.append(f'{tag}: {lb} misses by {m:.3f} hu')
                if name == 'wall-lean':
                    gap = wall_at(st) - wall_at(st, r.p)
                    if abs(gap) > TOUCH_TOL:
                        bad.append(f'{tag}: the back is {gap:.3f} hu off the wall')
    return bad


def daily_selftest():
    """True when daily_report passes the sound poses on one build and catches a broken copy of each kind: a palm off
    the forehead, a knee past its limit, a foot in the air"""
    if daily_report(names=('pop',), yaws=(0, 90), poses=('facepalm', 'pockets')):
        return False
    keep = copy.deepcopy(POSES['facepalm']), copy.deepcopy(POSES['pockets'])
    try:
        POSES['facepalm']['nod'] = 0                          # fitted for one nod, drawn at another: the palm slides off
        DAILY_FIT['facepalm'], fit = (lambda p, s, y: p), DAILY_FIT['facepalm']
        a = daily_report(names=('pop',), yaws=(0,), poses=('facepalm',))
        DAILY_FIT['facepalm'] = fit
        POSES['pockets']['legR'] = dict(flex=40, knee=170, ankle=0)
        b = daily_report(names=('pop',), yaws=(0,), poses=('pockets',))
    finally:
        POSES['facepalm'], POSES['pockets'] = keep
        DAILY_FIT['facepalm'] = _fit_facepalm
    return bool(a) and any('knee' in x for x in b) and any('off the floor' in x for x in b)


def head_yes(p, u, times=2, deg=12.0, rotate=False):
    """a nod (yes) laid over any pose p, u = 0..1 (about .5 s a nod): the head dips and comes back `times` times, from
    rest to rest; returns a new pose. rotate=True turns the head itself on the neck (head3d: side on it tips
    forward, from the front the features slide), not only the features"""
    q = dict(p)
    if rotate:
        q['head3d'] = True
    u = clamp(u)
    q['nod'] = p.get('nod', 0.0) + deg * .5 * (1 - math.cos(2 * math.pi * times * u)) * math.sin(math.pi * u) ** .5
    return q


def head_no(p, u, times=3, deg=20.0, rotate=False):
    """a head shake (no) laid over any pose p, u = 0..1 (about .3 s a shake): the head turns side to side `times`
    times, growing and dying away, from rest to rest; returns a new pose. rotate=True turns the head itself on the
    neck (head3d), its centre swinging round the neck, with a little roll into each turn"""
    q = dict(p)
    if rotate:
        q['head3d'] = True
    u = clamp(u)
    q['turn'] = p.get('turn', 0.0) + deg * math.sin(2 * math.pi * times * u) * math.sin(math.pi * u) ** .5
    if rotate:     # a real shake rolls a little into each turn, a beat late (the head is heavy)
        q['tilt'] = p.get('tilt', 0.0) + HEAD_SHAKE_ROLL * deg * math.sin(2 * math.pi * times * u - .6) * math.sin(math.pi * u) ** .5
    return q


HEAD_SHAKE_ROLL = .18    # head_no(rotate=True): the roll into each turn, a share of the turn


def shrug(style, u, nm=None):
    """A shrug, u = 0 ('stand') .. 1 ('stand'), about 1.2 s: the shoulders lift up toward the ears ('shoulders',
    SHOULDER_UP at the top) as the forearms come up and out with the palms up, the head tips a little to one side,
    a moment held, and all of it comes down. nm='R' or 'L' lifts one shoulder only (a half shrug)."""
    st = named('stand', style)
    a0 = _arms_of(style, st)
    top = {k_: {kk: float(v) for kk, v in POSES['shrug-up']['arm' + k_].items() if kk != 'pron'} for k_ in 'RL'}
    if nm:
        top[('L' if nm == 'R' else 'R')] = dict(a0['L' if nm == 'R' else 'R'])
    w = _pchip(u, [0.0, .35, .62, 1.0], [0.0, 1.0, 1.0, 0.0])
    lift = _pchip(u, [0.0, .12, .4, .6, .9, 1.0], [0.0, 0.0, 1.0, 1.0, 0.0, 0.0])      # the shoulders a beat after the arms start
    p = pose(lean=-1.0 * w, tilt=5.0 * lift)
    _set_arms(p, {k_: {kk: lerp(a0[k_][kk], top[k_][kk], w) for kk in a0[k_]} for k_ in 'RL'})
    for k_ in ('RL' if not nm else nm):
        p['arm' + k_]['pron'] = -90.0 * w
        p['hand' + k_] = hand_shape((None, 'open', w)) if w > 0 else None
    if nm:
        p['shoulders' + nm] = lift
    else:
        p['shoulders'] = lift
    p['_expr'] = dict(EXPR['neutral'], brow=.7 * lift, browTilt=-.3 * lift, smile=-.2 * lift, mouthSkew=.4 * lift)
    return p


def beckon(style, u, times=3, nm='R'):
    """Waving someone over (come here), u = 0 ('stand') .. 1 ('stand'), about .6 s a wave: the arm comes up
    forward, palm up, and the forearm and hand curl in toward the body `times` times, then the arm goes down."""
    st = named('stand', style)
    a0 = _arms_of(style, st)
    up = dict(flex=34.0, abd=34.0, elbow=22.0, twist=-25.0)       # forward and out, the palm up, below the face
    w = _pchip(u, [0.0, .2, .82, 1.0], [0.0, 1.0, 1.0, 0.0])
    c = clamp((u - .2) / .62)
    curl = .5 * (1 - math.cos(2 * math.pi * times * c))
    arm = {kk: lerp(a0[nm][kk], up[kk], w) for kk in a0[nm]}
    arm['elbow'] += 48 * curl * w
    arm['wrist'] = 34 * curl * w
    arm['pron'] = -90 * w
    p = pose(**{k_: v for k_, v in st.items() if k_ in ('lean', 'nod', 'drop', 'tilt', 'turn')})
    p['lean'] = 3 * w
    p['tilt'] = 4 * w
    p['arm' + nm] = arm
    p['hand' + nm] = hand_shape((None, 'open', w)) if w > 0 else None
    return p


def stretch(style, u, yawn=True):
    """A stretch after sitting, u = 0 ('stand') .. 1 ('stand'), about 2.5 s: the arms go up over the head, the back
    arches and the head tips back (with a yawn: '_expr' is the face, EFFORT['yawn'] at the top), a moment held,
    then the arms come down out to the sides."""
    st = named('stand', style)
    a0 = _arms_of(style, st)
    top = {nm: dict(flex=168.0, abd=14.0, elbow=16.0, twist=0.0) for nm in 'RL'}
    side = {nm: dict(flex=20.0, abd=95.0, elbow=10.0, twist=0.0) for nm in 'RL'}
    keys = [(0.0, dict(_flat(a0), lean=0.0, nod=0.0)), (.35, dict(_flat(top), lean=-8.0, nod=-14.0)),
            (.62, dict(_flat(top), lean=-10.0, nod=-16.0)), (.82, dict(_flat(side), lean=-2.0, nod=-4.0)),
            (1.0, dict(_flat(a0), lean=0.0, nod=0.0))]
    v = _track(u, keys)
    p = pose(lean=v.pop('lean'), nod=v.pop('nod'))
    _set_arms(p, _unflat(v))
    w = _pchip(u, [0.0, .3, .45, .62, .78], [0.0, 0.0, 1.0, 1.0, 0.0]) if yawn else 0.0
    p['_expr'] = face_mix('neutral', 'yawn', w)
    for nm in 'RL':
        q = _pchip(u, [0.0, .3, .7, 1.0], [0.0, 1.0, 1.0, 0.0])
        p['hand' + nm] = hand_shape((None, 'fist', q)) if q > 0 else None
    return p


def check_watch(style, u):
    """Looking at a wristwatch, u = 0 ('stand') .. 1 ('stand'), about 1.5 s: the left wrist comes up in front of the
    chest, the head goes down to it a beat later and turns to it, a look, and both go back."""
    st = named('stand', style)
    wt = named('watch', style)
    a0, aw = _arms_of(style, st), _arms_of(style, wt)
    arm = _pchip(u, [0.0, .3, .75, 1.0], [0.0, 1.0, 1.0, 0.0])
    head = _pchip(u, [0.0, .12, .38, .7, .92, 1.0], [0.0, 0.0, 1.0, 1.0, 0.0, 0.0])
    p = pose(nod=wt['nod'] * head, turn=wt['turn'] * head)
    _set_arms(p, {nm: {kk: lerp(a0[nm][kk], aw[nm][kk], arm) for kk in a0[nm]} for nm in 'RL'})
    p['armL']['pron'] = 90 * arm
    p['handL'] = hand_shape((None, 'fist', arm)) if arm > 0 else None
    return p


def phone_walk(style, dist, yaw=0.0):
    """Walking while reading a phone, driven by the distance like walk: shorter, slower steps, the head down to the
    screen held in the right hand in front of the chest ('phone-look'), the free arm hardly swinging."""
    p = with_arms(walk(style, dist, yaw=yaw, energy=-.25), 'phone-look', style, sides='R')
    p['nod'] = 22.0
    p['lean'] = 5.0
    a = p['armL']
    p['armL'] = dict(a, flex=a['flex'] * .5)
    clear_arms(style, p, sides='L')
    p['_dist'] = dist
    p['_planted'] = _walk_planted(p, dist)
    return p


def daily_moves_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute')):
    """Problems of the everyday moves as strings (empty when sound): action_report on beckon, stretch, check_watch,
    a nod and a head shake over 'stand' (each from 'stand' back to 'stand') and phone_walk (its arms; the legs are
    walk's)"""
    bad = []
    for fn in (beckon, stretch, check_watch):
        bad += action_report(fn, names=names, steps=120, start='stand', end='stand')
    for fn in (head_yes, head_no):
        bad += action_report(lambda st, u, f_=fn: f_(named('stand', st), u), names=names, steps=120, start='stand',
                             end='stand', label=fn.__name__)
    bad += action_report(phone_walk, names=names, steps=480, span=(0, 8), legs=False)
    return bad


def daily_sheet(path, names=('pop-sam', 'pop-iris'), yaws=(0, 45, 90, -90)):
    """the everyday review sheet: each new pose a row (hands in pockets, a facepalm, a look at the watch, typing on a
    laptop on the lap, leaning on a wall, arms crossed waiting, tying a shoe), on two builds from the side,
    three-quarter, front and back, with the wall, the seat and the laptop placed from the pose's own numbers; then
    the moves (waving someone over, a stretch with a yawn, a look at the watch, a nod, a head shake, walking on the
    phone), twelve moments a row, on a second sheet (path ending -moves.png). daily_report() and
    daily_moves_report() check them."""
    rows = []

    def wall(st):
        def before(c, x, gy, k, p):
            wf = wall_at(st)
            cs = math.cos(rad(p['yaw']))
            X = x + wf * cs * k
            c.set_source_rgba(*SHEET_STEP)
            if abs(cs) < .3:                          # face on, it is the whole background
                c.rectangle(x - 75, gy - 9 * k, 150, 9 * k + 2)
            else:
                c.rectangle(X - 60 if cs > 0 else X, gy - 9 * k, 60, 9 * k + 2)
            c.fill()
            c.set_source_rgba(*SHEET_GROUND); c.set_line_width(2); c.move_to(x - 70, gy + 1); c.line_to(x + 70, gy + 1); c.stroke()
        return before

    def seat(st):
        def before(c, x, gy, k, p):
            H = stature(st) * k
            sy = seat_y(st, gy, H, 'lap-type')
            _prop(c, x - .7 * st['build']['thigh'] * k, sy, x + .25 * st['build']['thigh'] * k, sy + .25 * k, SHEET_WOOD, 2)
            _prop(c, x - .1 * k, sy, x + .05 * k, gy, SHEET_WOOD, 1)
            c.set_source_rgba(*SHEET_GROUND); c.set_line_width(2); c.move_to(x - 70, gy + 1); c.line_to(x + 70, gy + 1); c.stroke()
        return before

    def laptop(st):
        def after(c, r, x, gy, k, p):
            B = st['build']
            th = rad(p['yaw'])
            mid = tuple((r.J['handR'][i] + r.J['handL'][i]) / 2 for i in range(3))
            base = (mid[0] - .1, 0.0, mid[2] + .12 * B['hand'] + .06)
            pts = []
            for df, ds in ((-.45, -.55), (.35, -.55), (.35, .55), (-.45, .55)):
                q = (base[0] + df * B['thigh'] * .7, ds * B['shW'] * 1.3, base[2])
                pts.append(r.proj(q)[:2])
            c.set_source_rgba(*SHEET_DARK)
            c.move_to(*pts[0]); [c.line_to(*q) for q in pts[1:]]; c.close_path(); c.fill()
            a, b = r.proj((base[0] + .35 * B['thigh'] * .7, 0, base[2]))[:2], r.proj((base[0] + .55 * B['thigh'] * .7, 0, base[2] - .75 * B['thigh']))[:2]
            c.set_line_width(max(2, .09 * k)); c.move_to(*a); c.line_to(*b); c.stroke()
            arms_over(c, lambda: person(c, x, gy, r.k * stature(st), st, p, yaw=p['yaw']), r)
        return after

    def watch_face(c, r, x, gy, k, p):
        X, Y = r.screen('wristL')
        c.set_source_rgba(*SHEET_DARK); c.arc(X, Y, max(1.5, .06 * k), 0, 2 * math.pi); c.fill()

    for name in DAILY:
        for n in names[:1]:
            pass
        frames = []
        for n in names:
            st = STYLES[n]
            for y in yaws:
                p = named(name, st, yaw=y)
                p['yaw'] = y
                before = wall(st) if name == 'wall-lean' else seat(st) if name == 'lap-type' else None
                after = laptop(st) if name == 'lap-type' else watch_face if name == 'watch' else None
                frames.append((p, before, after, f'{n[4:] or n} yaw {y}'))
        rows.append((name, ' / '.join(nm[4:] or nm for nm in names) + '\nside, 3/4,\nfront, back', names[0], 0, frames))
    _strips(path, [(t, s_, names[0], 0, [(dict(fr[0], **{'_yaw': fr[0]['yaw']}),) + tuple(fr[1:]) for fr in frs]) for t, s_, _, _, frs in rows],
            cols=len(names) * len(yaws))
    # the moves: a second sheet beside it
    mrows = []
    n = names[0]
    st = STYLES[n]
    us = [i / 11 for i in range(12)]

    def mv(fn, yaw, **kw):
        out = []
        for u in us:
            p = fn(st, u, **kw)
            p['yaw'] = yaw
            out.append((p, None, watch_face if fn is check_watch else None, f'u {u:.2f}'))
        return out
    mrows.append(('beckon', 'come here\nyaw 60', n, 60, mv(beckon, 60)))
    mrows.append(('stretch', 'with a yawn\nyaw 90', n, 90, mv(stretch, 90)))
    mrows.append(('stretch', 'yaw 0', n, 0, mv(stretch, 0)))
    mrows.append(('check watch', 'yaw 45', n, 45, mv(check_watch, 45)))
    mrows.append(('head_yes', 'over stand\nyaw 60', n, 60, mv(lambda s_, u: head_yes(named('stand', s_), u), 60)))
    mrows.append(('head_no', 'over stand\nyaw 90', n, 90, mv(lambda s_, u: head_no(named('stand', s_), u), 90)))
    tr = walk(st, 0.0, energy=-.25)['_stride']

    def phone(c, r, x, gy, k, p):
        X, Y = r.screen('handR')
        c.set_source_rgba(*SHEET_DARK); c.rectangle(X - .12 * k, Y - .28 * k, .24 * k, .42 * k); c.fill()
    mrows.append(('phone walk', 'reading, walking\nyaw 0', n, 0,
                  [(dict(phone_walk(st, tr * i / 11), yaw=0), None, phone, f'd {tr * i / 11:.2f}') for i in range(12)]))
    mrows.append(('phone walk', 'yaw 60', n, 60,
                  [(dict(phone_walk(st, tr * i / 11), yaw=60), None, phone, f'd {tr * i / 11:.2f}') for i in range(12)]))
    _strips(path[:-4] + '-moves.png', mrows)

def arms_over(cr, draw, rig, sides='RL', reach=1.0):
    """Draw a person's forearms and hands again over a prop held in front of the body (a box, a sign): `draw` draws
    the person again exactly as before (same rig), and only the forearm from the elbow to the hand shows, so every
    hand comes with its arm. Never redraw the hands alone in a clip: they float on the prop with no arm (owner, 14 Dec:
    "Some hands are disconnected from arms.")."""
    B, k = rig.st['build'], rig.k
    wd = max(B['wElbow'], B['wWrist']) * k * 0.55 + 1.5             # the forearm's own half width, a sleeve's included
    def path():
        for sd in sides:
            (ex, ey), (hx, hy) = rig.screen('elbow' + sd), rig.screen('hand' + sd)
            ex, ey = hx + (ex - hx) * reach, hy + (ey - hy) * reach
            L = math.hypot(hx - ex, hy - ey) or 1.0
            nx, ny = -(hy - ey) / L * wd, (hx - ex) / L * wd
            q = [(ex + nx, ey + ny), (hx + nx, hy + ny), (hx - nx, hy - ny), (ex - nx, ey - ny)]
            if sum(q[i][0] * q[i - 1][1] - q[i - 1][0] * q[i][1] for i in range(4)) > 0:
                q.reverse()                   # turn the same way as the arcs, or the winding rule cuts holes where they cross
            cr.move_to(*q[0]); [cr.line_to(*pt) for pt in q[1:]]
            cr.close_path()
            cr.new_sub_path(); cr.arc(hx, hy, wd * 1.5, 0, 2 * math.pi); cr.close_path()
            cr.new_sub_path(); cr.arc(ex, ey, wd, 0, 2 * math.pi); cr.close_path()
    cr.save()
    cr.new_path(); path()
    cr.set_fill_rule(cairo.FILL_RULE_WINDING)  # overlapping pieces stay in
    cr.clip()
    try:
        draw()
    finally:
        cr.restore()


# ================================================================ round 3: the floor, lying down, a short kneel
# The rig's new joints (round 3) at work: a leg that rolls on its own axis ('twist') and crosses over ('add') sits
# cross-legged; a whole person rolled on the screen lies down (lie(), '_roll'); a kneel with a short step. Each
# pose rests on what it touches by its own numbers (body_extent), and every move is a pose for u = 0..1 that lists
# what is planted, like the round-2 moves (action_report checks them).
def leg_to(style, p, nm, knee_at, ankle_at, ankle=None):
    """Pose leg 'R' or 'L' of pose p (changed in place) so its knee lies toward knee_at and its shin points at
    ankle_at (body frame, hu): the thigh's spread (or its crossing over, 'add'), the knee's fold and the thigh's
    roll ('twist') worked out in closed form (the bones keep their lengths: the knee goes on the thigh's sphere
    toward knee_at, the ankle on the shin's ray toward ankle_at). ankle: the foot's angle (+ toes up). Returns how
    far the ankle misses ankle_at."""
    B = style['build']
    side = 1 if nm == 'R' else -1
    q = dict(p, footR=None, footL=None)
    H = Rig(style, q, 1.0).J['hip' + nm]
    kv = v_add(knee_at, v_scale(H, -1))
    u = v_scale(kv, 1.0 / max(v_len(kv), 1e-9))
    abd = math.degrees(math.asin(clamp(side * u[1], -1, 1)))
    flex = math.degrees(math.atan2(u[0], u[2]))
    K = v_add(H, v_scale(u, B['thigh']))
    dv = v_add(ankle_at, v_scale(K, -1))
    d = v_scale(dv, 1.0 / max(v_len(dv), 1e-9))
    kb = math.acos(clamp(_dot(u, d), -1, 1))
    u_, n_ = _leg_frame(flex, abd, side)
    s0 = v_add(v_scale(u_, math.cos(kb)), v_scale(n_, math.sin(kb)))
    s0, dp = v_add(s0, v_scale(u_, -_dot(s0, u_))), v_add(d, v_scale(u_, -_dot(d, u_)))   # both seen down the thigh
    r = math.atan2(_dot(u_, cross(s0, dp)), _dot(s0, dp))
    leg = dict(p.get('leg' + nm) or {})
    for k_ in ('abd', 'add'):
        leg.pop(k_, None)
    if abd >= 0:
        leg['abd'] = abd
    else:
        leg['abd'], leg['add'] = 0.0, -abd
    leg.update(flex=flex, knee=math.degrees(kb), twist=math.degrees(r) * side)
    if ankle is not None:
        leg['ankle'] = ankle
    leg.setdefault('ankle', 0.0)
    p['leg' + nm], p['foot' + nm] = leg, None
    return v_len(v_add(v_add(K, v_scale(d, B['shin'])), v_scale(ankle_at, -1)))


def shoe_points(rig, nm, lo=0.0):
    """the 3D corners of shoe 'R' or 'L' as shoe_shape draws it (body frame, hu): where a foot touches the floor"""
    B, J = rig.st['build'], rig.J
    pitch = rad(J['pitch' + nm])
    fwd = (math.cos(pitch), 0.0, -math.sin(pitch))
    up = (-math.sin(pitch), 0.0, -math.cos(pitch))
    across = (0.0, 1.0, 0.0)
    if nm in rig.ffrm:
        fwd, up, across = rig.ffrm[nm]
    heel = J['heel' + nm]
    Lf, Wd, Ht = B['foot'], B['shoeW'], B['shoeH']
    out = []
    for i in range(9):
        u = i / 8
        w = Wd / 2 * (.72 + .28 * math.sin(math.pi * min(1, u * 1.25)))
        for sg in (-1, 1):
            for h in (Ht * lo * (1 - .45 * u), Ht * (1 - .45 * u)):
                out.append(v_add(v_add(heel, v_scale(fwd, u * Lf)), v_add(v_scale(across, sg * w), v_scale(up, h))))
    return out


def seat_drop(style, lean=0.0):
    """the hip drop that sets the bottom of the seat (the trunk's rounded lowest row) on the floor, for a trunk
    leaned by lean degrees: a person sitting on the floor rests on it"""
    p = pose(lean=lean, drop=0.0)
    r = Rig(style, p, 1.0)
    return -max(q[2] for q in trunk_points(r))      # the drop that brings the lowest point down to y = 0


def trunk_points(rig, n=16):
    """points round the trunk's surface (body frame, hu) as the drawing shapes it: each row of the style's profile
    (the collar, the trapezius and the shoulder line added, the seat's rounding below) an ellipse of its half width
    and depth, leaned and bent with the trunk"""
    st, B = rig.st, rig.st['build']
    prof = list(st['torso'])
    (u0_, W0_, D0_, F0_), (u1_, W1_, D1_, F1_) = prof[0], prof[1]
    W0_, D0_ = min(W0_, B['wNeck'] * COLLAR[0]), min(D0_, B['wNeck'] * COLLAR[1])
    u0_ = max(u0_, COLLAR[2] / B['torso'])
    prof[0] = (u0_, W0_, D0_, F0_)
    su = SHOULDER_Y / B['torso']
    sw = max(B['shW'] * SHOULDER_W, lerp(W0_, W1_, SHOULDER_U))
    prof.insert(1, (su, sw, lerp(D0_, D1_, SHOULDER_D[1]), lerp(F0_, F1_, SHOULDER_D[1])))
    prof.insert(1, (lerp(u0_, su, TRAP[0]), lerp(W0_, sw, TRAP[1]), lerp(D0_, D1_, SHOULDER_D[0]), lerp(F0_, F1_, SHOULDER_D[0])))
    u0, W0, D0, F0 = prof[-1]
    cap = st.get('seat', .55) * min(W0, D0) / B['torso']
    for deg in (18, 36, 54, 70, 82, 90):
        ph = rad(deg)
        prof.append((u0 + cap * math.sin(ph), max(W0 * math.cos(ph), .02), max(D0 * math.cos(ph), .02), F0))
    shY = rig.hipC[2] - B['torso']
    out = []
    for (u, W, D, F_) in prof:
        y = lerp(shY, rig.hipC[2], u)
        for i in range(n):
            a = 2 * math.pi * i / n
            out.append(trunk_pt(rig, (F_ + D * math.cos(a), W * math.sin(a), y)))
    return out


CROSS = dict(spread=40.0, knee_up=.9, ankle_in=.72, front=.18, lean=5.0, nod=10.0, point=12.0,
             knee_ups=(.9, 1.1, 1.3, 1.5, 1.8, 2.1, 2.4, .7), ankle_ins=(.72, .9, 1.1, 1.3), spreads=(40.0, 34.0, 28.0))   # a cross-legged
# sit: the knees spread (degrees), how high a knee rides (shoe widths over the floor: the other foot lies under it),
# how far forward the ankles are (a share of the knee's reach), how much further forward the front shin is, the
# trunk's lean and the head's nod, the slope (degrees) a foot pointed along its shin may lie at; the knee heights,
# ankle shares and spreads _fit_cross tries in turn (the first that keeps every joint inside its limits)


def _cross_legs(style, p, front='R', ankle_in=None, spread=None, knee_up=None):
    """the legs of a cross-legged sit on pose p (its drop and lean set): the knees out to the sides, each shin across
    to the middle in front of the body, the `front` one in front; each foot rests on its outer edge on the floor
    (its angle the one that lays it flattest, its lowest point on y = 0)"""
    B = style['build']
    T, S = B['thigh'], B['shin']
    hip_y = Rig(style, dict(p, footR=None, footL=None), 1.0).hipC[2]
    ky = -(B['shoeW'] * (CROSS['knee_up'] if knee_up is None else knee_up) + B['wKnee'] * .5)
    ai = CROSS['ankle_in'] if ankle_in is None else ankle_in
    spread = CROSS['spread'] if spread is None else spread
    for nm, sd in (('R', 1), ('L', -1)):
        dy = ky - hip_y
        hz = math.sqrt(max(T * T - dy * dy, 1e-6))
        knee = (hz * math.cos(rad(spread)), sd * (B['hipW'] + hz * math.sin(rad(spread))), ky)
        fa = knee[0] * (ai + (CROSS['front'] if nm == front else 0.0))
        ay = -B['shoeW'] * .5
        ank_at = lambda ay: (fa, knee[1] - sd * math.sqrt(max(S * S - (knee[2] - ay) ** 2 - (knee[0] - fa) ** 2, 0.0)), ay)
        for _ in range(2):            # the ankle's angle that lays the foot flattest, then its height that sets it down
            best = None
            for a in range(-40, 36, 5):       # the most pointed foot (along its shin) that lies near flat
                leg_to(style, p, nm, knee, ank_at(ay), ankle=float(a))
                pts = shoe_points(Rig(style, p, 1.0), nm)
                tilt = abs(max(q[2] for q in pts[:8]) - max(q[2] for q in pts[-8:]))    # heel against toe
                if best is None or tilt < best[0]:
                    best = (tilt, a)
                if tilt < B['foot'] * math.sin(rad(CROSS['point'])):
                    best = (tilt, a)
                    break
            for _ in range(12):
                leg_to(style, p, nm, knee, ank_at(ay), ankle=float(best[1]))
                lo = max(q[2] for q in shoe_points(Rig(style, p, 1.0), nm))
                ay -= lo
                if abs(lo) < 1e-4:
                    break
        leg_to(style, p, nm, knee, ank_at(ay), ankle=float(best[1]))
    return p


def _fit_cross(p, style, yaw):
    """named('sit-cross'): the seat on the floor, the legs crossed (_cross_legs), the hands resting on the knees"""
    p['drop'] = seat_drop(style, p['lean'])
    # the lowest knees, the ankles least far in and the widest spread that the hips and knees allow (a long leg
    # crosses with its knees higher: its shin would have to roll past what a thigh turns)
    best = None
    for ku in CROSS['knee_ups']:
        for ai in CROSS['ankle_ins']:
            for sp in CROSS['spreads']:
                q = copy.deepcopy(p)
                _cross_legs(style, q, ankle_in=ai, spread=sp, knee_up=ku)
                log = Log()
                Rig(style, q, 1.0, log)
                rq = Rig(style, q, 1.0)
                room = all(q['leg' + nm]['twist'] <= LIMITS['legTwist'][1] - 4 and q['leg' + nm]['knee'] <= LIMITS['knee'][1] - 3
                           and q['leg' + nm]['flex'] <= LIMITS['hip'][1] - 3
                           and abs(max(x[2] for x in shoe_points(rq, nm))) < FLOOR_TOL * .5 for nm in 'RL')
                if not log.clamped and room:
                    best = q
                    break
                if best is None:
                    best = q
            else:
                continue
            break
        else:
            continue
        break
    p.update(best)
    r = Rig(style, p, 1.0)
    B = style['build']
    for nm in 'RL':
        K = r.J['knee' + nm]
        arm_to(style, p, nm, (K[0] - .05, K[1] * .92, K[2] - B['wKnee'] * .5 - .06), pole=(-.4, .9, .3))
    return p


POSES['sit-cross'] = dict(lean=CROSS['lean'], nod=CROSS['nod'], head3d=True, handR='flat', handL='flat', _floor=True)
DAILY_FIT['sit-cross'] = _fit_cross


KNEEL_SHORT = dict(front=.6, back=6.0, lean=3.0)   # 'kneel-short': the front foot this many thighs ahead of the hip
# (the long kneel's is .86), the back thigh this many degrees forward of upright (-8), the trunk's lean


def _fit_kneel_short(p, style, yaw):
    """named('kneel-short'): one knee down without a lunge: the back knee on the floor under the hip, its shin as
    steep as lets the toes (tucked under) reach the floor, the front foot flat and near, the right hand on the front
    knee"""
    B = style['build']
    fl = KNEEL_SHORT['back']
    p['drop'] = B['thigh'] + B['shin'] + B['ankle'] - (B['thigh'] * math.cos(rad(fl)) + B['wKnee'] * .5)
    kneeY = -B['wKnee'] * .5
    toe_miss = lambda ankY, q: abs(ankY - math.sin(rad(q)) * (B['foot'] - B['heel']) + math.cos(rad(q)) * B['ankle'])
    for sh in range(-104, -131, -2):          # the steepest back shin whose tucked toe still reaches the floor
        ankY = kneeY + B['shin'] * math.cos(rad(sh))
        best = min(range(-170, -59), key=lambda q: toe_miss(ankY, q))
        if toe_miss(ankY, best) > .01 or not LIMITS['ankle'][0] + 3 <= best - sh <= LIMITS['ankle'][1] - 3:
            break
        found = (sh, best)
    sh, best = found
    p['legL'] = dict(flex=fl, abd=3, knee=fl - sh, ankle=best - sh)
    p['footR'] = (B['thigh'] * KNEEL_SHORT['front'], -B['ankle'], 0.0)
    done = False
    for frac in (1.0, .85, .7, .55):     # the hand on the knee, or along the thigh toward it for a short arm
        for lean in range(int(KNEEL_SHORT['lean']), int(KNEEL_SHORT['lean']) + 13, 3):    # leaned in as it needs
            p['lean'] = float(lean)
            r_ = Rig(style, p, 1.0)
            K, H = r_.J['kneeR'], r_.J['hipR']
            T = (lerp(H[0], K[0], frac), lerp(H[2], K[2], frac))
            p['reachR'] = (T[0] - B['wKnee'] * .4 * frac, T[1] - lerp(B['wThigh'], B['wKnee'], frac) * .5)
            log = Log()
            Rig(style, p, 1.0, log)
            if not log.gaps:
                done = True
                break
        if done:
            break
    return p


POSES['kneel-short'] = dict(lean=KNEEL_SHORT['lean'], drop=None, armR=dict(abd=5), armL=dict(flex=2, abd=8, elbow=14))
DAILY_FIT['kneel-short'] = _fit_kneel_short


# ---------------------------------------------------------------- lying down
# A person lying down is the upright figure turned on the screen ('_roll'): lying on the back seen side-on is the
# profile turned a quarter, lying on the side facing the camera is the front view turned a quarter, and a camera
# looking down by `view` degrees is the same figure at another yaw (on the back: yaw = view; on the side: yaw =
# 90 + view). The pose is fitted in the upright frame against the plane the body rests on (body_points): the seat,
# the back and the heels on it, the head on it or on a pillow, the resting arm on it.
def body_points(rig, n=10):
    """points round the whole body's surface (body frame, hu), each with its part's name ('trunk', 'head', 'thighR',
    'shinL', 'upperR', 'foreL', 'handR', 'shoeL' ...): the trunk as drawn (trunk_points), the head an ellipsoid of
    its drawn radii turned with it, each limb a tube of its drawn widths, the shoes' corners: what a body lying,
    sitting or leaning rests on"""
    B, J, p = rig.st['build'], rig.J, rig.p
    out = [('trunk', q) for q in trunk_points(rig)]
    c_t = rig.unbody(J['headC'])
    for j in range(-n // 2, n // 2 + 1):
        b = math.pi * j / n
        for i in range(n if abs(j) < n // 2 else 1):
            a = 2 * math.pi * i / n
            e = (B['headRx'] * math.cos(b) * math.cos(a), B['headRx'] * math.cos(b) * math.sin(a), B['headRy'] * math.sin(b))
            if p.get('head3d'):
                e = head_rot(p, e)
            out.append(('head', rig.body(v_add(c_t, e))))
    for nm in 'RL':
        for a, b, ra, rb, lab in ((J['hip' + nm], J['knee' + nm], B['wThigh'] / 2, B['wKnee'] / 2, 'thigh'),
                                  (J['knee' + nm], J['ankle' + nm], B['wKnee'] / 2, B['wAnkle'] / 2, 'shin'),
                                  (J['sh' + nm], J['elbow' + nm], B['wUpper'] / 2, B['wElbow'] / 2, 'upper'),
                                  (J['elbow' + nm], J['wrist' + nm], B['wElbow'] / 2, B['wWrist'] / 2, 'fore'),
                                  (J['wrist' + nm], J['hand' + nm], B['wWrist'] / 2, B['wWrist'] * .4, 'hand')):
            d = v_add(b, v_scale(a, -1))
            u = v_scale(d, 1.0 / max(v_len(d), 1e-9))
            e1 = cross(u, (0.0, 0.0, 1.0)) if abs(u[2]) < .9 else cross(u, (1.0, 0.0, 0.0))
            e1 = v_scale(e1, 1.0 / v_len(e1))
            e2 = cross(u, e1)
            for t in (0.0, .25, .5, .75, 1.0):
                c, r = v_add(a, v_scale(d, t)), lerp(ra, rb, t)
                for i in range(8):
                    w = 2 * math.pi * i / 8
                    out.append((lab + nm, v_add(c, v_add(v_scale(e1, r * math.cos(w)), v_scale(e2, r * math.sin(w))))))
        out += [('shoe' + nm, q) for q in shoe_points(rig, nm)]
    return out


def limb_reach(rig, n):
    """how far each limb (the tubes of body_points: 'thighR', 'shinL', 'upperR', 'foreL', 'handR' ...) reaches along
    direction n (body frame), exactly: a tube's reach is greatest at one of its ends"""
    B, J = rig.st['build'], rig.J
    out = {}
    for nm in 'RL':
        for a, b, ra, rb, lab in ((J['hip' + nm], J['knee' + nm], B['wThigh'] / 2, B['wKnee'] / 2, 'thigh'),
                                  (J['knee' + nm], J['ankle' + nm], B['wKnee'] / 2, B['wAnkle'] / 2, 'shin'),
                                  (J['sh' + nm], J['elbow' + nm], B['wUpper'] / 2, B['wElbow'] / 2, 'upper'),
                                  (J['elbow' + nm], J['wrist' + nm], B['wElbow'] / 2, B['wWrist'] / 2, 'fore'),
                                  (J['wrist' + nm], J['hand' + nm], B['wWrist'] / 2, B['wWrist'] * .4, 'hand')):
            d = v_add(b, v_scale(a, -1))
            un = _dot(d, n) / max(v_len(d), 1e-9)
            k = math.sqrt(max(1.0 - un * un, 0.0))
            out[lab + nm] = max(_dot(a, n) + ra * k, _dot(b, n) + rb * k)
    return out


def head_reach(rig, n):
    """how far the head (an ellipsoid of its drawn radii, turned with it) reaches along direction n (body frame)"""
    B, p = rig.st['build'], rig.p
    c = rig.J['headC']
    a, b = B['headRx'], B['headRy']
    # n in the head's own frame: undo the lean (body) and the head's turn on the neck (head3d)
    c_t = rig.unbody(c)
    nt = v_add(rig.unbody(v_add(c, n)), v_scale(c_t, -1))
    if p.get('head3d'):
        ex, ey, ez = head_rot(p, (1.0, 0.0, 0.0)), head_rot(p, (0.0, 1.0, 0.0)), head_rot(p, (0.0, 0.0, 1.0))
        nt = (_dot(nt, ex), _dot(nt, ey), _dot(nt, ez))
    return _dot(c, n) + math.sqrt(a * a * (nt[0] ** 2 + nt[1] ** 2) + b * b * nt[2] ** 2)


def rest_on(pts, n):
    """how far the body reaches along direction n (a unit vector of the body frame) and which part reaches it:
    (reach, part); a plane square to n at that reach is what it lies on"""
    best = max(pts, key=lambda q: _dot(q[1], n))
    return _dot(best[1], n), best[0]


LIE = dict(prop=34.0, hand_rest=.06, nod=(-35.0, 40.0), tilt=30.0, roll=8.0)   # lying down: how far the shoulders
# may be propped up (degrees) to reach a high pillow or a sofa's arm, how far over the surface a resting hand's palm
# lies (hu), the head's nod back and forward and its tilt to the side it lies on (degrees: the neck's own limits), how
# far a body on its side tilts head end up so that its shoulder and its hip both bear (degrees)
LYING = ('lie-back', 'lie-side')
LIE_LEGS = dict(R=dict(flex=0.0, abd=4.0, knee=4.0, ankle=-28.0, twist=0.0, sag=1.0),     # lying on the back: the
                L=dict(flex=0.0, abd=4.0, knee=4.0, ankle=-24.0, twist=0.0, sag=1.0))     # legs long, the feet fallen


def _solve1(fn, lo, hi, want, n=24):
    """x in [lo, hi] where the increasing or decreasing fn(x) meets want (bisection; the nearer end if it never does)"""
    a, b = fn(lo) - want, fn(hi) - want
    if a * b > 0:
        return lo if abs(a) < abs(b) else hi
    for _ in range(n):
        m = (lo + hi) / 2
        c = fn(m) - want
        if (c > 0) == (a > 0):
            lo, a = m, c
        else:
            hi = m
    return (lo + hi) / 2


def _flat_foot(style, p, nm, knee_at, ankle_at, n, plane, toes=(0.0, 0.0, 1.0)):
    """leg nm of pose p with its knee toward knee_at and its sole flat on the plane square to n at `plane` (the
    ankle moved along n until the shoe's lowest corner is on it; the ankle's angle the one that lays the sole flattest)"""
    a_ = list(ankle_at)
    for _ in range(6):
        best = None
        for a in range(-40, 41, 4):
            leg_to(style, p, nm, knee_at, tuple(a_), ankle=float(a))
            pts = shoe_points(Rig(style, p, 1.0), nm)
            tilt = abs(max(_dot(q, n) for q in pts[:8]) - max(_dot(q, n) for q in pts[-8:]))
            if best is None or tilt < best[0]:
                best = (tilt, a, max(_dot(q, n) for q in pts))
        a_ = [a_[i] - n[i] * (best[2] - plane) for i in range(3)]
    leg_to(style, p, nm, knee_at, tuple(a_), ankle=float(best[1]))
    return p


def lie_pose(style, on='back', pillow=0.0, knee=False):
    """the upright frame's pose of a person lying down (draw it with lie()): on='back' (the seat, the back and the
    heels on the surface, the right hand resting on the belly and the left forearm on the surface by the hip;
    knee=True raises the left knee, its foot flat on the surface) or 'side' (on the right side, the knees bent and
    stacked, the right arm up along the surface under the head, the left hand on the surface in front). pillow: what
    the head rests on (hu over the surface): 0 the surface itself, a pillow, a sofa's arm; past what the neck reaches
    the shoulders come up on it. Sets '_rest' (the surface's normal and reach in the body frame) and '_touch_rest'
    (the parts that must touch it)."""
    B = style['build']
    if on == 'back':
        n = (-1.0, 0.0, 0.0)
        p = pose(lean=0.0, drop=0.0, head3d=True, handR='flat', handL='flat',
                 legR=dict(LIE_LEGS['R']), legL=dict(LIE_LEGS['L']))
    else:
        n = (0.0, 1.0, 0.0)
        p = pose(lean=8.0, drop=0.0, head3d=True, handR='flat', handL='flat')
    prop = 0.0
    for _ in range(4):
        p['lean'] = (0.0 if on == 'back' else 8.0) + prop
        for k_ in ('nod', 'tilt'):
            p[k_] = 0.0
        r = Rig(style, p, 1.0)
        trunk = [('trunk', q) for q in trunk_points(r)]
        if on == 'side':
            # the lower shoulder and the hip both bear: the body tilted about its forward axis until the surface
            # touches the trunk's widest point low down and the shoulder's cap (broad shoulders lift the head end)
            cap = v_add(r.J['shR'], (0.0, B['wUpper'] * .5, 0.0))
            def bear(a_):                             # how much further the trunk reaches than the cap, tilted a_
                n_ = (0.0, math.cos(a_), math.sin(a_))
                return rest_on(trunk, n_)[0] - _dot(cap, n_)
            a = _solve1(bear, 0.0, rad(LIE['roll']), 0.0, n=16) if bear(0.0) < 0 else 0.0
            n = (0.0, math.cos(a), math.sin(a))     # (past that tilt the shoulder presses into the surface)
            plane = rest_on(trunk, n)[0]
        else:
            plane = rest_on(trunk, n)[0]
        s_at = lambda f_, y_, depth: (plane - depth - f_ * n[0] - y_ * n[2]) / n[1]   # (side) the s that puts a
        # point (f_, y_) depth inside the surface
        touch = ['trunk']
        if on == 'back':
            # the legs: back from the hip until the heels lie on the surface (or the left knee up, its foot flat)
            for nm in 'RL':
                p['leg' + nm] = dict(p['leg' + nm], flex=0.0)
                p['foot' + nm] = None
            def heel_reach(fl):
                q = dict(p, legR=dict(p['legR'], flex=fl), legL=dict(p['legL'], flex=fl))
                rr = Rig(style, q, 1.0)
                return max(_dot(x, n) for x in shoe_points(rr, 'R'))
            fl = _solve1(heel_reach, -20.0, 10.0, plane)
            p['legR'] = dict(p['legR'], flex=fl)
            p['legL'] = dict(p['legL'], flex=fl)
            touch += ['shoeR', 'shoeL']
            if knee:
                hL = Rig(style, p, 1.0).J['hipL']
                L_ = B['thigh'] + B['shin']
                ay = hL[2] + .8 * L_                    # the planted foot's ankle, this far down the body from the hip
                af = -plane + B['ankle']
                dy, df = ay - hL[2], af - hL[0]
                d_ = math.hypot(dy, df)
                c_ = clamp((B['thigh'] ** 2 + d_ * d_ - B['shin'] ** 2) / (2 * B['thigh'] * d_), -1, 1)
                ang = math.atan2(df, dy) + math.acos(c_)       # the knee up off the surface
                K = (hL[0] + B['thigh'] * math.sin(ang), hL[1] - .02, hL[2] + B['thigh'] * math.cos(ang))
                _flat_foot(style, p, 'L', K, (af, hL[1] - .02, ay), n, plane)
            # the right hand on the belly, the left forearm on the surface by the hip
            rr = Rig(style, p, 1.0)
            wy = lerp(rr.hipC[2] - B['torso'], rr.hipC[2], .72)
            front = max(q[0] for q in trunk_points(rr, 24) if abs(q[2] - wy) < .3 and abs(q[1]) < .3)
            best = None
            for w_ in range(-80, 81, 10):          # the wrist bent so the hand lies along the belly, not up off it
                q_ = copy.deepcopy(p)
                miss = arm_to(style, q_, 'R', (front + B['wWrist'] * .3, .12, wy), pole=(-.6, 1.0, .2), wrist=float(w_))
                J_ = Rig(style, q_, 1.0).J
                score = abs(J_['handR'][0] - J_['wristR'][0]) + 4 * miss
                if best is None or score < best[0]:
                    best = (score, q_['armR'], q_['reachR'])
            p['armR'], p['reachR'] = best[1], best[2]
            side_w = max(abs(q[1]) for q in trunk_points(rr) if abs(q[2] - rr.hipC[2] + .3) < .3)
            sh = rr.J['shL']
            arm = .93 * (B['upper'] + B['fore'] + .5 * B['hand'])
            hf, hs = -plane + B['wWrist'] * .5, -(side_w + B['hand'] * .35)
            room = arm * arm - (hf - sh[0]) ** 2 - (hs - sh[1]) ** 2
            placed = False
            if room > 0:                  # the wrist on the surface by the hip, or as near it as the arm reaches
                y0 = min(rr.hipC[2] - .1, sh[2] + math.sqrt(room))
                for i in range(8):
                    q_ = copy.deepcopy(p)
                    if arm_to(style, q_, 'L', (hf, hs, lerp(y0, sh[2] + .3, i / 8)), pole=(-.3, 1.0, .3), part='wrist') < .01:
                        p['armL'], p['reachL'] = q_['armL'], q_['reachL']
                        touch += ['foreL']
                        placed = True
                        break
            if not placed:                # propped too high to reach the surface: the hand on the thigh
                H_, K_ = rr.J['hipL'], rr.J['kneeL']
                T_ = tuple(lerp(H_[i], K_[i], .35) for i in range(3))
                arm_to(style, p, 'L', (T_[0] + B['wThigh'] * .5, T_[1], T_[2]), pole=(-.3, 1.0, .3))
        else:
            # the knees bent and stacked, the lower (right) leg on the surface
            hR, hL = (Rig(style, p, 1.0).J[k_] for k_ in ('hipR', 'hipL'))
            fk, yk = B['thigh'] * math.sin(rad(50)), hR[2] + B['thigh'] * math.cos(rad(50))
            kR = (fk, s_at(fk, yk, B['wKnee'] * .5), yk)
            fa, ya = kR[0] - B['shin'] * math.sin(rad(40)), kR[2] + B['shin'] * math.cos(rad(40))
            aR = (fa, s_at(fa, ya, B['wAnkle'] * .5), ya)
            _flat_foot(style, p, 'R', kR, aR, n, plane)
            fk, yk = B['thigh'] * math.sin(rad(62)), hL[2] + B['thigh'] * math.cos(rad(62))
            sL = min(s_at(fk, yk, B['wKnee'] * 1.5), hL[1] + B['thigh'] * math.sin(rad(LIMITS['hipAdduct'][1] - 4)))
            kL = (fk, sL, yk)
            aL = (kL[0] - B['shin'] * math.sin(rad(30)), sL - B['wKnee'] * .5 + B['wAnkle'] * .5, kL[2] + B['shin'] * math.cos(rad(30)))
            leg_to(style, p, 'L', kL, aL, ankle=-20.0)
            rr = Rig(style, p, 1.0)
            # the lower arm up along the surface past the head, the head on it; the upper hand on the surface in front
            sh = rr.J['shR']
            def arm_up(ds):                            # the forearm on the surface: the hand aimed ds deeper
                q_ = copy.deepcopy(p)
                f_, y_ = sh[0] + .1, sh[2] - B['upper'] - B['fore'] * .5
                arm_to(style, q_, 'R', (f_, s_at(f_, y_, B['wElbow'] * .5) + ds, y_), pole=(1.0, 0.0, 0.0))
                return q_
            fore = lambda d: limb_reach(Rig(style, arm_up(d), 1.0), n)['foreR'] - plane - FLOOR_TOL * .5
            ds_ = [i * .025 for i in range(-10, 11)]
            got = [fore(d) for d in ds_]
            cross_ = [i for i in range(20) if (got[i] < 0) != (got[i + 1] < 0)]   # where the forearm meets the
            if cross_:                                                            # surface, nearest the plain aim
                i = min(cross_, key=lambda i: abs(ds_[i] + ds_[i + 1]))
                q_ = arm_up(_solve1(fore, ds_[i], ds_[i + 1], 0.0, n=10))
            else:
                q_ = arm_up(ds_[min(range(21), key=lambda i: abs(got[i]))])
            p['armR'], p['reachR'] = q_['armR'], q_['reachR']
            r2 = Rig(style, p, 1.0)
            under = limb_reach(r2, n)['upperR'] - B['wUpper']
            lifted = min(head_reach(Rig(style, dict(p, tilt=t_), 1.0), n) for t_ in (-LIE['tilt'], LIE['tilt']))
            fwd_arm = lifted > under + .02
            if fwd_arm:                                # a head too big to lie on the arm: the arm forward on the
                hc = r2.J['headC']                     # surface in front of the face, the head on the surface
                for i in range(10):                    # as far out in front as the wrist reaches the surface
                    q_ = copy.deepcopy(p)
                    f_ = lerp(hc[0] + B['headRx'] + B['hand'] * .4, sh[0] + B['upper'] * .5, i / 10)
                    y_ = lerp(hc[2] + B['headRy'] * .6, sh[2] + B['upper'] * .3, i / 10)
                    if arm_to(style, q_, 'R', (f_, s_at(f_, y_, B['wWrist'] * .5), y_), pole=(1.0, 0.0, .6), part='wrist') < .005:
                        break
                p['armR'], p['reachR'] = q_['armR'], q_['reachR']
            H_, K_ = rr.J['hipL'], rr.J['kneeL']      # the upper hand rests on the upper thigh
            T_ = tuple(lerp(H_[i], K_[i], .4) for i in range(3))
            arm_to(style, p, 'L', (T_[0], T_[1] - B['wThigh'] * .5 - B['wWrist'] * .3, T_[2]), pole=(-1.0, .4, .2))
            touch += ['shoeR', 'foreR']
            p['_head_on'] = None if fwd_arm else 'upperR'   # the head lies on the upper arm, or on the surface
        # the head: nodded back onto the surface or forward onto a pillow (on the back); tilted onto the arm (side)
        rr = Rig(style, p, 1.0)
        if on == 'back':
            head_want = plane - pillow
            key, lo, hi = 'nod', LIE['nod'][1], LIE['nod'][0]
        else:
            arm_top = limb_reach(rr, n)['upperR'] - B['wUpper']
            head_want = (arm_top if p.get('_head_on') else plane) - pillow
            key, lo, hi = 'tilt', LIE['tilt'], -LIE['tilt']
        reach = lambda v: head_reach(Rig(style, dict(p, **{key: v}), 1.0), n)
        p[key] = _solve1(reach, lo, hi, head_want)
        miss = reach(p[key]) - head_want
        if on == 'back' and miss > .02 and prop < LIE['prop']:
            prop = min(prop + math.degrees(math.asin(clamp(miss / B['torso'], 0, 1))), LIE['prop'])
            continue
        break
    p['_rest'] = (n, plane)
    p['_touch_rest'] = touch + ['head' if pillow == 0 else 'head-pillow']
    p['_pillow'] = pillow
    return p


def roll_pt(roll, pt):
    """a point of a turned drawing (roll = (x, y, angle) from _person_rolled) on the screen"""
    x0, y0, a = roll
    u, v = pt
    return (x0 + u * math.cos(a) - v * math.sin(a), y0 + u * math.sin(a) + v * math.cos(a))


def _person_rolled(ctx, x, y, height, st, p, yaw, expr, log, t, seed, rim, light, blinks=True):
    """person() for a pose with '_roll' (degrees: the body turned over toward its front, + , or its back, -, as the
    person faces; on the screen + is clockwise for a person facing right): the upright figure drawn turned about
    (x, y), its body point '_pivot' (f, s, y; the ground point when not given) placed there, moved along its facing
    by '_fwd'. '_clip' cuts the drawing at the screen line through (x, y) (the surface a lying body rests on: a level
    camera only)"""
    q = dict(p)
    th = rad(yaw)
    a = rad(q.pop('_roll')) * (-1.0 if math.cos(th) < -1e-9 else 1.0)
    pv = q.get('_pivot', (0.0, 0.0, 0.0))
    k = height / stature(st)
    x += q.pop('_fwd', 0.0) * math.cos(th) * k
    ox, oy = -(pv[0] * math.cos(th) - pv[1] * math.sin(th)) * k, -pv[2] * k
    ctx.save()
    try:
        if q.get('_clip') and not q.get('pitch'):
            R = 2.0 * height                         # round the body (_draw_on_floor says why not the clip's own box)
            ctx.rectangle(x - R, y - R, 2 * R, R)
            ctx.clip()
        ctx.translate(x, y)
        ctx.rotate(a)
        r = person(ctx, ox, oy, height, st, q, yaw=yaw, expr=expr, log=log, t=t, seed=seed, rim=rim, light=light, blinks=blinks,
                   manner=False)
    finally:
        ctx.restore()
    r.roll = (x, y, a)
    return r


def _mirror_lie(p):
    """a lying pose with its sides swapped: on the left side instead of the right"""
    q = mirror(p)
    for k_ in ('tilt', 'turn', 'side'):
        if q.get(k_):
            q[k_] = -q[k_]
    n, plane = p['_rest']
    q['_rest'] = ((n[0], -n[1], n[2]), plane)
    q['_touch_rest'] = [t_[:-1] + {'R': 'L', 'L': 'R'}[t_[-1]] if t_[-1] in 'RL' else t_ for t_ in p['_touch_rest']]
    if p.get('_head_on'):
        q['_head_on'] = p['_head_on'][:-1] + {'R': 'L', 'L': 'R'}[p['_head_on'][-1]]
    return q


def lie(ctx, x, y, height, build='pop', on='back', head='left', view=0.0, pillow=0.0, knee=False, expr='neutral',
        palette=None, log=None, t=None, seed=0, rim=None, light=(-1.0, -1.0), **joints):
    """Draw a person lying on a surface, the hips over the screen point (x, y) on it; height is the standing height
    (px). on 'back' or 'side' (on the side facing the camera: the right side with the head 'left', the left side
    with the head 'right'); head 'left' or 'right': the end the head is at; view: how far the camera looks down (0
    side-on, the contact exact and cut flat on the surface; up to about 60); pillow: what the head rests on, in px
    over the surface (a pillow, a sofa's arm: draw it at r.rest['pillow']); knee=True (on the back) one knee up.
    Returns the Rig: r.screen('handR') etc. on the screen, r.rest = dict(pillow=(x, y): where the head rests,
    surface=y)."""
    st = STYLES[build] if isinstance(build, str) else build
    if palette:
        st = copy.deepcopy(st)
        for kk, v in palette.items():
            st['palette'][kk] = v if isinstance(v, str) else '#%02X%02X%02X' % tuple(int(round(c * 255)) for c in v[:3])
    k = height / stature(st)
    hl = head == 'left'
    p = lie_at(st, on, hl, pillow / k, knee)
    for kk, v in joints.items():
        p[kk] = {**p[kk], **v} if isinstance(v, dict) and isinstance(p.get(kk), dict) else v
    if on == 'back':
        yaw = view if hl else 180.0 - view
    else:
        yaw = 90.0 + view if hl else 90.0 - view
    p['_clip'] = not view
    if math.cos(rad(yaw)) < -1e-9:           # '_roll' is kept as the person faces (_person_rolled turns it back)
        p['_roll'] = -p['_roll']
    r = person(ctx, x, y, height, st, p, yaw=yaw, expr=expr, log=log, t=t, seed=seed, rim=rim, light=light)
    hc = r.screen('headC')
    r.rest = dict(surface=y, pillow=(hc[0], y - pillow))
    return r


def lie_at(style, on='back', left=True, pillow=0.0, knee=False):
    """the pose lie() draws (a copy): lie_pose for the side, mirrored for lying on the left side, with its '_roll'
    and '_pivot' (the surface under the hips) for a head at the left (left=True) or the right"""
    p = copy.deepcopy(_memo(('lie', on, round(pillow, 3), bool(knee), _bkey(style)), lambda: lie_pose(style, on, pillow, knee)))
    if on == 'side' and not left:
        p = _mirror_lie(p)
    n, plane = p['_rest']
    hip_y = Rig(style, p, 1.0).hipC[2]
    d = plane - hip_y * n[2]                 # the surface under the hips
    p['_pivot'] = (n[0] * d, n[1] * d, hip_y + n[2] * d)
    a = math.degrees(math.atan2(n[2], abs(n[1]))) if on == 'side' else 0.0   # a body on its side tilted head end up
    p['_roll'] = -(90.0 - a) if left else 90.0 - a
    return p


# ---------------------------------------------------------------- moves to the floor and onto the back
SIT_FLOOR = dict(squat=.38, seat=.66, plant=.66, lift=.82, back=35.0, reach=.86, lean=24.0, knee=62.0)   # sit_floor:
# the share of the move that squats, the share at which the seat reaches the floor, when the hands land behind and when
# they lift for the knees, how far round behind the shoulder they land (degrees from straight out) and how far out
# (a share of the arm's reach), the lean in the squat, the knees' fold when the seat lands


def _sit_floor_keys(style):
    """the key places of sit_floor for a build (worked out once): the feet where they stood, the hips' path, the
    hands' landing spots, the cross-legged end"""
    B = style['build']
    stand, r0 = _stand_rig(style)
    end = named('sit-cross', style)
    re_ = Rig(style, end, 1.0)
    feet = {nm: (r0.J['ankle' + nm][0], r0.J['ankle' + nm][2], r0.J['pitch' + nm]) for nm in 'RL'}
    heels = {nm: (r0.J['heel' + nm][0], r0.J['heel' + nm][2]) for nm in 'RL'}
    hip_h = -re_.hipC[2]
    t, s_ = B['thigh'], B['shin']
    d = math.sqrt(t * t + s_ * s_ - 2 * t * s_ * math.cos(rad(180 - SIT_FLOOR['knee'])))
    horiz = math.sqrt(max(d * d - (hip_h - B['ankle']) ** 2, 0.0))
    fwd_b = .5 * (feet['R'][0] + feet['L'][0]) - horiz         # where the seat lands (and stays)
    drop_a = .42 * (t + s_)
    fwd_a = min(_hip_back(style, feet['R'], drop_a), lerp(0.0, fwd_b, .45))
    # the hands land behind and out to the side, as far as the arm reaches from the seated shoulder (with room)
    side_w = max(abs(q[1]) for q in trunk_points(re_) if abs(q[2] - re_.hipC[2]) < .3)
    arm = B['upper'] + B['fore'] + .5 * B['hand']
    hands = {}
    for nm, sd in (('R', 1), ('L', -1)):
        sh = re_.J['sh' + nm]
        dy = -B['wWrist'] * .35 - sh[2]
        h = math.sqrt(max((SIT_FLOOR['reach'] * arm) ** 2 - dy * dy, 0.0))
        a = rad(SIT_FLOOR['back'])
        out = max(abs(sh[1]) + h * math.cos(a), side_w + B['hand'] * .45)        # clear of the seat's side
        back = math.sqrt(max(h * h - (out - abs(sh[1])) ** 2, 0.0))
        hands[nm] = (fwd_b + sh[0] - back, sd * out, -B['wWrist'] * .35)
    # where the legs start to fold, the foot's angle that keeps its toe and heel where the planted foot had them (a
    # leg that starts to roll turns its foot with the spread of the thigh: without this the toe jumped)
    q0 = pose(drop=end['drop'], lean=10.0)
    K_ = dict(feet=feet, heels=heels)
    _sf_feet(style, K_, q0, fwd_b)
    r0 = Rig(style, q0, 1.0)
    ankle_c = {}
    for nm in 'RL':
        def miss(a, nm=nm):
            q = copy.deepcopy(q0)
            leg_to(style, q, nm, r0.J['knee' + nm], r0.J['ankle' + nm], ankle=a)
            q['leg' + nm]['sag'] = 1.0
            r_ = Rig(style, q, 1.0)
            return sum(v_len(v_add(r_.J[j + nm], v_scale(r0.J[j + nm], -1))) for j in ('toe', 'heel'))
        a0 = q0['leg' + nm]['ankle']
        ankle_c[nm] = min((a0 + .25 * i for i in range(-60, 61)), key=miss)
    qa = pose(drop=drop_a, lean=SIT_FLOOR['lean'])
    _set_arms(qa, {nm: dict(SIT_FLOOR_ARMS) for nm in 'RL'})
    ra = Rig(style, qa, 1.0)
    bal = {nm: (ra.J['hand' + nm][0] + fwd_a, ra.J['hand' + nm][1], ra.J['hand' + nm][2]) for nm in 'RL'}
    return dict(stand=stand, feet=feet, heels=heels, end=end, ankle_c=ankle_c, bal=bal, fwd_b=fwd_b, drop_a=drop_a, fwd_a=fwd_a, hands=hands,
                hand0={nm: world_of(stand, r0.J['hand' + nm]) for nm in 'RL'}, arms0=_arms_of(style, stand))


SIT_FLOOR_ARMS = dict(flex=55.0, abd=12.0, elbow=35.0, twist=20.0)    # sit_floor: the arms forward in the squat


def _sf_feet(style, K, p, fwd):
    """sit_floor's feet planted where they stood, the legs solved over them (p changed); as the legs reach out the
    toes come up and the foot rocks on its heel, so the ankle stays inside its limit. True when a foot rocks"""
    B = style['build']
    up = False
    for nm in 'RL':
        af, ay, pt = K['feet'][nm]
        _put_foot(style, p, nm, af - fwd, ay, pt)
        pitch = pt
        hf, hy = K['heels'][nm]
        for _ in range(8):
            over = LIMITS['ankle'][0] + 2 - p['leg' + nm]['ankle']
            if over <= 1e-6:
                break
            pitch += over
            pa = rad(pitch)            # the ankle round the heel's spot, the foot at this pitch
            a_f = hf + B['heel'] * math.cos(pa) - B['ankle'] * math.sin(pa)
            a_y = hy - B['heel'] * math.sin(pa) - B['ankle'] * math.cos(pa)
            _put_foot(style, p, nm, a_f - fwd, a_y, pitch)
        up = up or pitch > pt + 1e-9
    return up


def sit_floor(style, u):
    """Sitting down on the floor from standing, u = 0 ('stand') .. 1 ('sit-cross', the body moved back by '_fwd'),
    about 2 s; getting up is the same run backward (1 - u). The feet stay where they stood while the hips go down and
    back into a squat, the arms forward for balance; the hands reach back and land on the floor behind, the seat comes
    down between them; then the knees fall out to the sides and the feet slide in and cross, the hands come to the
    knees. Hold sit_floor(st, 1.0) (the named pose drawn at the moved point)."""
    B = style['build']
    K = _memo(('sit-floor', _bkey(style)), lambda: _sit_floor_keys(style))
    end = K['end']
    ua, ub = SIT_FLOOR['squat'], SIT_FLOOR['seat']
    u = clamp(u)
    bd = _track(u, [(0.0, dict(drop=K['stand']['drop'], lean=0.0, nod=0.0, fwd=0.0)),
                    (ua, dict(drop=K['drop_a'], lean=SIT_FLOOR['lean'], nod=6.0, fwd=K['fwd_a'])),
                    (ub, dict(drop=end['drop'], lean=10.0, nod=4.0, fwd=K['fwd_b'])),
                    (SIT_FLOOR['lift'], dict(lean=10.0, nod=4.0)),
                    (1.0, dict(drop=end['drop'], lean=end['lean'], nod=end['nod'], fwd=K['fwd_b']))])
    fwd = bd.pop('fwd')
    p = pose(**bd)
    p['head3d'] = True
    p['_planted'] = []
    if u <= ub:                         # the feet planted where they stood, the legs solved over them
        up = _sf_feet(style, K, p, fwd)
        p['_planted'] += [x for x in _feet_planted(Rig(style, K['stand'], 1.0)) if 'heel' in x[0] or not up]
    else:                               # the legs fold from knees-up to crossed: knee and ankle each on its own path
        w = smooth((u - ub) / (1 - ub))
        q0 = dict(p, drop=end['drop'], lean=10.0)
        _sf_feet(style, K, q0, fwd)
        r0, r1 = Rig(style, q0, 1.0), Rig(style, end, 1.0)
        for nm, sd in (('R', 1), ('L', -1)):
            k0, k1 = r0.J['knee' + nm], r1.J['knee' + nm]
            a0, a1 = r0.J['ankle' + nm], r1.J['ankle' + nm]
            H = r1.J['hip' + nm]
            # the knee swings out round the hip (it keeps the thigh's length), the ankle slides in along the floor
            v0, v1 = v_add(k0, v_scale(H, -1)), v_add(k1, v_scale(H, -1))
            kv = v_add(v_scale(v0, 1 - w), v_scale(v1, w))
            kv = v_add(kv, (0.0, sd * .25 * math.sin(math.pi * w) * B['thigh'], 0.0))
            knee = v_add(H, v_scale(kv, B['thigh'] / max(v_len(kv), 1e-9)))
            ank = tuple(lerp(a0[i], a1[i], w) for i in range(3))
            leg_to(style, p, nm, knee, ank, ankle=lerp(K['ankle_c'][nm], end['leg' + nm]['ankle'], w))
            p['leg' + nm]['sag'] = 1 - smooth(clamp(w / .5))
        p['_floor'] = True
    # the arms: forward for balance in the squat, back to the floor for the seat, then onto the knees
    pl, lf = SIT_FLOOR['plant'], SIT_FLOOR['lift']
    rr = Rig(style, p, 1.0)
    for nm, sd in (('R', 1), ('L', -1)):
        h0, hf = K['hand0'][nm], K['hands'][nm]
        if u < ua:                      # forward for balance: by the arm's angles (a target path flipped the elbow)
            e = smooth(u / ua)
            a0 = K['arms0'][nm]
            p['arm' + nm] = {**p['arm' + nm], **{kk: lerp(a0[kk], SIT_FLOOR_ARMS[kk], e) for kk in a0}}
            p['reach' + nm] = None
            continue
        elif u < pl:
            e = smooth((u - ua) / (pl - ua))
            tgt = tuple(lerp(K['bal'][nm][i], hf[i], e) for i in range(3))
        elif u < lf:
            tgt = hf
        else:
            e = smooth((u - lf) / (1 - lf))
            Kn = rr.J['knee' + nm]
            kt = (Kn[0] - .05 + fwd, Kn[1] * .92, Kn[2] - B['wKnee'] * .5 - .06)
            tgt = tuple(lerp(hf[i], kt[i], e) for i in range(3))
        arm_to(style, p, nm, (tgt[0] - fwd, tgt[1], tgt[2]), pole=(-.4, .9, .3), fallback=False)
        if ua <= u < ua + .1:           # out of the balancing arms without a jump
            e = smooth((u - ua) / .1)
            got = _arms_of(style, p)[nm]
            p['arm' + nm] = {**p['arm' + nm], **{kk: lerp(SIT_FLOOR_ARMS[kk], got[kk], e) for kk in SIT_FLOOR_ARMS}}
            p['reach' + nm] = None
        if pl <= u < lf:
            p['_planted'].append((f'hand {nm}', 'hand' + nm, None))
    for nm in 'RL':
        p['hand' + nm] = 'flat' if u > ua else None
    if u >= 1.0:
        p = copy.deepcopy(end)
        p['_planted'] = []
    p['_fwd'] = fwd
    return p


LIE_BACK = dict(unfold=.3, hands=.5, nod=18.0)    # lie_back: the share of the move that stretches the legs out, the
# share by which the hands have left the floor, the chin's tuck while rolling back (degrees)


def _down(th):
    """the world's down in the frame of a body turned back by th degrees (lying back: 0 sitting up, 90 flat)"""
    t = rad(th)
    return (-math.sin(t), 0.0, math.cos(t))


def _rest_pivot(style, p, th):
    """the point of the floor under the hips of pose p turned back by th degrees, in its own frame: the trunk's
    lowest reach along the world's down, straight under the hip joints"""
    n = _down(th)
    r = Rig(style, p, 1.0)
    reach = max(_dot(q, n) for q in trunk_points(r))
    h = r.hipC
    return v_add(h, v_scale(n, reach - _dot(h, n)))


def _to_body(p, w):
    """a world point of a turned pose back into its own frame (the inverse of world_of)"""
    a, pv = rad(p.get('_roll', 0.0)), p.get('_pivot', (0.0, 0.0, 0.0))
    x, y = w[0] - p.get('_fwd', 0.0), w[2]
    return (pv[0] + x * math.cos(a) + y * math.sin(a), w[1] + pv[1], pv[2] - x * math.sin(a) + y * math.cos(a))


def _lie_back_keys(style):
    """the key places of lie_back for a build (worked out once)"""
    B = style['build']
    sit = named('sit-cross', style)
    end = lie_at(style, 'back', True)
    # the legs stretched out on the floor (sitting up): the lying legs turned up a quarter, the heels on the floor
    out = pose(lean=0.0, drop=sit['drop'], head3d=True, legR=dict(LIE_LEGS['R']), legL=dict(LIE_LEGS['L']))
    n = _down(0.0)
    plane = max(_dot(q, n) for q in trunk_points(Rig(style, out, 1.0)))
    def heel_reach(fl):
        q = dict(out, legR=dict(out['legR'], flex=fl), legL=dict(out['legL'], flex=fl))
        return max(_dot(x, n) for x in shoe_points(Rig(style, q, 1.0), 'R'))
    fl0 = _solve1(heel_reach, 70.0, 110.0, plane)
    side_w = max(abs(q[1]) for q in trunk_points(Rig(style, sit, 1.0)) if abs(q[2] - sit['drop'] + B['ankle'] + B['thigh'] + B['shin']) < .3)
    r_s = Rig(style, sit, 1.0)
    arm = B['upper'] + B['fore'] + .5 * B['hand']
    hands = {}
    for nm, sd in (('R', 1), ('L', -1)):        # behind and out, within reach of the sitting shoulder
        sh = r_s.J['sh' + nm]
        out = side_w + B['hand'] * .45
        dy = -B['wWrist'] * .35 - sh[2]
        back = math.sqrt(max((.8 * arm) ** 2 - dy * dy - (out - abs(sh[1])) ** 2, 0.0))
        hands[nm] = (sh[0] - min(back, B['upper'] * .55), sd * out, -B['wWrist'] * .35)
    # a body whose arms do not reach the floor from sitting (a big seat, short arms) leans back on nothing: the
    # hands stay on the thighs until they settle lying down
    plant = all(v_len(v_add(hands[nm], v_scale(r_s.J['sh' + nm], -1))) < .93 * arm for nm in 'RL')
    if not plant:
        r_o = Rig(style, _lie_back_frame(style, None, 0.0, 0.0, 4.0, sit['drop']), 1.0)
        hands = {nm: (r_o.J['knee' + nm][0] - .05, r_o.J['knee' + nm][1] * .92, r_o.J['knee' + nm][2] - B['wKnee'] * .5 - .06)
                 for nm in 'RL'}
    re_ = Rig(style, end, 1.0)
    lie_hands = {nm: world_of(dict(end, _fwd=0.0), re_.J['hand' + nm]) for nm in 'RL'}
    return dict(sit=sit, end=end, fl0=fl0, hands=hands, lie_hands=lie_hands, plane0=plane, plant=plant,
                arms_sit=_arms_of(style, sit), arms_end=_arms_of(style, end))


def _lie_back_frame(style, K, th, fl_bias, nod, drop):
    """lie_back's body turned back by th degrees: the legs' angle solved so the heels stay on the floor"""
    B = style['build']
    n = _down(th)
    p = pose(lean=0.0, drop=drop, head3d=True, nod=nod, handR='flat', handL='flat',
             legR=dict(LIE_LEGS['R']), legL=dict(LIE_LEGS['L']))
    plane = max(_dot(q, n) for q in trunk_points(Rig(style, p, 1.0)))
    def heel_reach(fl):
        q = dict(p, legR=dict(p['legR'], flex=fl), legL=dict(p['legL'], flex=fl))
        return max(_dot(x, n) for x in shoe_points(Rig(style, q, 1.0), 'R'))
    fl = _solve1(heel_reach, -25.0 + 0 * th, 115.0, plane)
    for nm in 'RL':
        p['leg' + nm] = dict(p['leg' + nm], flex=fl)
    return p


def lie_back(style, u):
    """Lying back on the floor from sitting cross-legged, u = 0 ('sit-cross') .. 1 (lying on the back, as lie()
    draws it with the head behind), about 2 s; sitting up is the same run backward (1 - u). The legs stretch out
    along the floor and the hands go back to it; the body rolls back on its seat, the heels staying where they came
    to rest and the chin tucked, the hands holding it until the shoulders are low, then the back and the head come
    down and the hands settle (one on the belly). The body is turned on the screen ('_roll' about '_pivot'), so the
    roll is exact seen side-on (yaw 0 or 180); hold lie_back(st, 1.0) afterwards."""
    B = style['build']
    K = _memo(('lie-back', _bkey(style)), lambda: _lie_back_keys(style))
    u = clamp(u)
    sit, end = K['sit'], K['end']
    uf = LIE_BACK['unfold']
    if u <= 0.0:
        p = copy.deepcopy(sit)
        p['_planted'] = []
        return p
    if u < uf:                          # the legs stretch out, the hands go back to the floor
        w = smooth(u / uf)
        p = pose(lean=lerp(sit['lean'], 0.0, w), drop=sit['drop'], head3d=True, nod=lerp(sit['nod'], 4.0, w),
                 handR='flat', handL='flat')
        q1 = _lie_back_frame(style, K, 0.0, 0.0, 4.0, sit['drop'])
        r0, r1 = Rig(style, sit, 1.0), Rig(style, q1, 1.0)
        for nm, sd in (('R', 1), ('L', -1)):
            H = r1.J['hip' + nm]
            v0, v1 = v_add(r0.J['knee' + nm], v_scale(H, -1)), v_add(r1.J['knee' + nm], v_scale(H, -1))
            kv = v_add(v_add(v_scale(v0, 1 - w), v_scale(v1, w)), (0.0, 0.0, -.08 * math.sin(math.pi * w)))
            knee = v_add(H, v_scale(kv, B['thigh'] / max(v_len(kv), 1e-9)))
            a0, a1 = r0.J['ankle' + nm], r1.J['ankle' + nm]
            ank = tuple(lerp(a0[i], a1[i], w) for i in range(3))
            ank = (ank[0], ank[1], ank[2] - .15 * math.sin(math.pi * w))         # the feet lift a little as they pass
            leg_to(style, p, nm, knee, ank, ankle=lerp(sit['leg' + nm]['ankle'], q1['leg' + nm]['ankle'], w))
            p['leg' + nm]['sag'] = w
        rr = Rig(style, p, 1.0)
        for nm in 'RL':
            Kn = Rig(style, sit, 1.0).J['knee' + nm]
            kt = (Kn[0] - .05, Kn[1] * .92, Kn[2] - B['wKnee'] * .5 - .06)
            if not K['plant']:              # the hands ride on the knees as the legs stretch out
                Kn = rr.J['knee' + nm]
                arm_to(style, p, nm, (Kn[0] - .05, Kn[1] * .92, Kn[2] - B['wKnee'] * .5 - .06), pole=(-.4, .9, .3), fallback=False)
                continue
            e = smooth(clamp(u / (uf * .9)))
            tgt = tuple(lerp(kt[i], K['hands'][nm][i], e) for i in range(3))
            sd = 1 if nm == 'R' else -1         # round by the side, not through the body
            tgt = (tgt[0], tgt[1] + sd * .35 * B['upper'] * math.sin(math.pi * e), tgt[2] - .3 * math.sin(math.pi * e))
            arm_to(style, p, nm, tgt, pole=(-.4, .9, .3), fallback=False)
        if u < .1:
            e = smooth(u / .1)
            for nm in 'RL':
                a0, got = K['arms_sit'][nm], _arms_of(style, p)[nm]
                p['arm' + nm] = {**p['arm' + nm], **{kk: lerp(a0[kk], got[kk], e) for kk in a0}}
                p['reach' + nm] = None
        p['_floor'] = True
        p['_planted'] = []
        return p
    # rolling back: the body turned by th about the floor under the hips, the heels where they came to rest
    s_ = (u - uf) / (1 - uf)
    th = 90.0 * smooth(s_)
    nod = lerp(4.0, end['nod'], smooth(s_)) + LIE_BACK['nod'] * math.sin(math.pi * s_)
    p = _lie_back_frame(style, K, th, 0.0, nod, lerp(sit['drop'], end['drop'], smooth(s_)))
    p['_roll'] = -th
    p['_pivot'] = _rest_pivot(style, p, th)
    r = Rig(style, p, 1.0)
    heel = world_of(dict(p, _fwd=0.0), r.J['heelR'])
    q1 = _lie_back_frame(style, K, 0.0, 0.0, 4.0, sit['drop'])
    q1['_roll'], q1['_pivot'] = 1e-9, _rest_pivot(style, q1, 0.0)
    heel0 = world_of(dict(q1, _fwd=0.0), Rig(style, q1, 1.0).J['heelR'])
    p['_fwd'] = heel0[0] - heel[0]
    # the hands: on the floor until the shoulders are low, then to where they rest lying down
    uh = LIE_BACK['hands']
    for nm in 'RL':
        if u < uh:
            tgt = K['hands'][nm]
        else:
            e = smooth((u - uh) / (1 - uh))
            lh = v_add(K['lie_hands'][nm], (end.get('_fwd', 0.0), 0.0, 0.0))
            tgt = tuple(lerp(K['hands'][nm][i], lh[i] + p['_fwd'] * 0, e) for i in range(3))
            tgt = (tgt[0], tgt[1], tgt[2] - .4 * math.sin(math.pi * e))
        arm_to(style, p, nm, _to_body(p, tgt), pole=(-.4, .9, .3), fallback=False)
    if u > .9:                          # into the lying arms exactly
        e = smooth((u - .9) / .1)
        for nm in 'RL':
            got, a1 = _arms_of(style, p)[nm], K['arms_end'][nm]
            p['arm' + nm] = {**p['arm' + nm], **{kk: lerp(got[kk], a1[kk], e) for kk in a1}}
            p['reach' + nm] = None
            if 'wrist' in end['arm' + nm]:
                p['arm' + nm]['wrist'] = lerp(p['arm' + nm].get('wrist', 0.0), end['arm' + nm]['wrist'], e)
    p['_clip'] = True
    p['_planted'] = [('heel R', 'heelR', None), ('heel L', 'heelL', None)]
    if u < uh and K['plant']:
        p['_planted'] += [(f'hand {nm}', 'hand' + nm, None) for nm in 'RL']
    return p


def get_up(style, u):
    """Getting up off the floor from lying on the back, u = 0 (lie_back's end) .. 1 (standing where sit_floor
    started): sitting up (lie_back run backward), then standing up (sit_floor run backward), about 4 s. The film
    keeps one ground point, the standing one."""
    st = style
    if u < .5:
        K = _memo(('sit-floor', _bkey(st)), lambda: _sit_floor_keys(st))
        p = lie_back(st, 1 - 2 * u)
        p['_fwd'] = p.get('_fwd', 0.0) + K['fwd_b']
        return p
    return sit_floor(st, 2 - 2 * u)


# ---------------------------------------------------------------- round 3: the checks
GAZE_TOL = 2.0       # degrees: the face and the eyes together point at a look_at point within this (where they reach)
FLOOR_TOL = .015     # hu: a seat, a sole, a knee or a resting hand counts as ON the floor (or what it lies on) within this


def _gaze_targets(r):
    """look_at points round the head of rig r (screen px, some with depth): ahead, aside, above, below, behind"""
    h = r.proj(r.J['headC'])
    k = r.k
    out = []
    for dx, dy, dd in ((3, 0, 0), (-3, 0, 0), (2, -2, 0), (-2, 2, 0), (0, -4, 0), (0, 3, 0), (1, 1, 3), (-1, -1, -3),
                       (.5, 0, 6), (6, 1, -2), (-6, -3, 1), (1.5, 4, 0)):
        t = (h[0] + dx * k, h[1] + dy * k)
        out.append(t if not dd else t + (h[2] + dd * k,))
    return out


def gaze_report(names=('pop', 'pop-iris', 'chunky', 'cute'), yaws=(90, 45, 0, -45, 135, -90), aim=None):
    """Problems of look_at as strings (empty when sound): for points all round the head (near and far, above, below,
    behind, toward the lens and away), on each build and view: the head's turn and nod inside GAZE, the eyes' lookX
    and lookY inside -1..1; the face turned toward the point (within GAZE_TOL of it once the eyes' share is taken off,
    so a head that turns or nods the wrong way fails), all of the turn and nod in the head while the neck reaches
    it, and the eyes taking the rest the right way (their turn and nod read back from lookX and lookY). aim: the
    aiming function to check (aim_head)."""
    aim = aim or aim_head
    bad = []
    for n in names:
        st = STYLES[n]
        k = 600 / stature(st)
        for yaw in yaws:
            base = dict(named('stand', st), x=400.0, y=700.0, yaw=float(yaw))
            for tg in _gaze_targets(Rig(st, base, k)):
                p = copy.deepcopy(base)
                lx, ly = aim(st, p, k, tg)
                r = Rig(st, p, k)
                tag = f'{n} yaw {yaw} at {tuple(round(v) for v in tg)}'
                if abs(p['turn']) > GAZE['turn'] + 1e-6 or not GAZE['up'] - 1e-6 <= p['nod'] <= GAZE['down'] + 1e-6:
                    bad.append(f'{tag}: the head turns {p["turn"]:.1f} and nods {p["nod"]:.1f}, past GAZE')
                if abs(lx) > 1 + 1e-9 or abs(ly) > 1 + 1e-9:
                    bad.append(f'{tag}: the eyes look ({lx:.2f}, {ly:.2f}), past -1..1')
                q = look_dir(r, tg)
                tw = math.degrees(math.atan2(q[1], q[0]))
                nw = math.degrees(math.atan2(q[2], math.hypot(q[0], q[1])))
                hz = math.hypot(q[0], q[1]) / max(v_len(q), 1e-9)
                f = (math.cos(rad(p['nod'])) * math.cos(rad(p['turn'])), math.cos(rad(p['nod'])) * math.sin(rad(p['turn'])), math.sin(rad(p['nod'])))
                off = math.degrees(math.acos(clamp(_dot(f, q) / max(v_len(q), 1e-9), -1, 1)))
                # what the head leaves to the eyes: the turn past GAZE (a point nearly straight above or below keeps
                # the pose's turn: its side angle says little) and the nod past GAZE
                full = hz >= .45 if q[0] >= -1e-9 else hz >= sum(GAZE_BEHIND) and abs(q[1]) >= .25 * abs(q[0])
                left = (max(abs(tw) - GAZE['turn'], 0.0) if full else 180.0) + max(nw - GAZE['down'], GAZE['up'] - nw, 0.0)
                if off > left + GAZE_TOL and off > GAZE_TOL:
                    bad.append(f'{tag}: the face points {off:.1f} degrees off the point (the eyes may take {left:.1f})')
                if hz > .45 and q[0] >= 0 and abs(tw) <= GAZE['turn'] and abs(p['turn'] - tw) > GAZE_TOL:
                    bad.append(f'{tag}: the head turns {p["turn"]:.1f}, not the {tw:.1f} the point asks')
                # the eyes take what the head leaves, the right way: their turn and nod read back from lookX, lookY
                th = math.sin(rad(yaw + head_view(r)[0]))
                rem, d_ = tw - p['turn'], -lx * GAZE['eye_yaw'] / th if abs(th) > .3 else None
                if full and d_ is not None and abs(rem) > GAZE_TOL \
                        and (d_ * rem < 0 or (abs(lx) < 1 - 1e-6 and abs(d_ - rem) > GAZE_TOL)):
                    bad.append(f'{tag}: the eyes turn {d_:.1f} degrees, the point asks {rem:.1f} more')
                rem, e_ = nw - p['nod'], ly * GAZE['eye_pitch']
                if abs(rem) > GAZE_TOL and (e_ * rem < 0 or (abs(ly) < 1 - 1e-6 and abs(e_ - rem) > GAZE_TOL)):
                    bad.append(f'{tag}: the eyes look {e_:.1f} degrees down, the point asks {rem:.1f} more')
    return bad


def gaze_selftest():
    """True when gaze_report passes look_at as built and catches each broken copy: the turn the wrong way, the nod
    the wrong way, the eyes the wrong way, a head turned past its limit"""
    one = dict(names=('pop',), yaws=(90, 30))
    if gaze_report(**one):
        return False

    def flip(key):
        def aim(st, p, k, tg):
            lx, ly = aim_head(st, p, k, tg)
            if key == 'eyes':
                return -lx, ly
            if key == 'far':
                p['turn'] = math.copysign(GAZE['turn'] + 20, p['turn'] or 1)
                return lx, ly
            p[key] = -p[key]
            return lx, ly
        return aim
    return all(gaze_report(aim=flip(kk), **one) for kk in ('turn', 'nod', 'eyes', 'far'))


def head_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), steps=80, broken=None):
    """Problems of the head turned as a body and of the shrug as strings (empty when sound): head_yes and head_no
    with rotate=True and shrug (both shoulders and one) pass action_report (limits, pops, start and end at
    'stand'); the head's centre keeps its distance from the top of the neck through every nod, shake and tilt; the
    shoulders reach SHOULDER_UP at the top of a shrug (one side only for a half shrug) and the hands stay below the
    chin in every view. broken: a function (style, u) -> pose to check in place of the shrug (the self-test)."""
    bad = []
    stand = 'stand'
    yes = lambda st, u: head_yes(named('stand', st), u, rotate=True)
    no = lambda st, u: head_no(named('stand', st), u, rotate=True)
    sh = broken or shrug
    bad += action_report(yes, names=names, steps=steps, start=stand, end=stand, label='head_yes rotate')
    bad += action_report(no, names=names, steps=steps, start=stand, end=stand, label='head_no rotate')
    bad += action_report(sh, names=names, steps=steps, start=stand, end=stand, label='shrug')
    bad += action_report(lambda st, u: sh(st, u, nm='R'), names=names, steps=steps, start=stand, end=stand, label='shrug R')
    for n in names:
        st = STYLES[n]
        B = st['build']
        r0 = Rig(st, named('stand', st), 1.0)
        for lab, fn in (('nod', yes), ('shake', no)):
            for i in range(0, steps + 1, 4):
                r = Rig(st, fn(st, i / steps), 1.0)
                nb = r.unbody(r.J['neckB'])
                c = r.unbody(r.J['headC'])
                want = v_len((B['headFwd'] * .5, 0.0, -B['headRy'] * .85))
                got = v_len(v_add(c, v_scale((B['headFwd'] * .5, 0, nb[2] - B['neck']), -1)))
                if abs(got - want) > 1e-6:
                    bad.append(f'{n} {lab} at {i}/{steps}: the head is {got:.4f} hu from the top of its neck, not {want:.4f}')
                    break
        for nm_ in (None, 'R'):
            top = sh(st, .5, nm=nm_) if nm_ else sh(st, .5)
            r = Rig(st, top, 1.0)
            for side in 'RL':
                lift = r0.J['sh' + side][2] - r.J['sh' + side][2]
                want = SHOULDER_UP if (nm_ is None or nm_ == side) else 0.0
                if abs(lift - want) > 2e-3:
                    bad.append(f'{n} shrug{" " + nm_ if nm_ else ""}: the {side} shoulder lifts {lift:.3f} hu, not {want:.3f}')
        s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 8, 8)
        for yaw in (0, 45, 90, -45, 135):
            for i in range(0, 21):
                q = sh(st, i / 20)
                r = person(cairo.Context(s_), 0, 0, 600, st, q, yaw=yaw)
                chin = r.proj(r.J['headC'])[1] + B['headRy'] * .75 * r.k
                for nm in 'RL':
                    if r.proj(r.J['hand' + nm])[1] < chin:
                        bad.append(f'{n} shrug at yaw {yaw}, u {i / 20:.2f}: the {nm} hand is up at the chin')
                        break
    return bad


def head_selftest():
    """True when head_report catches a shrug whose shoulders do not lift and one whose hands come up to the face"""
    def flat(st, u, nm=None):
        p = shrug(st, u, nm=nm)
        for kk in ('shoulders', 'shouldersR', 'shouldersL'):
            p.pop(kk, None)
        return p

    def high(st, u, nm=None):
        p = shrug(st, u, nm=nm)
        w = math.sin(math.pi * clamp(u)) ** 2
        for k_ in 'RL':
            p['arm' + k_] = {**p['arm' + k_], 'flex': p['arm' + k_]['flex'] + 60 * w, 'elbow': p['arm' + k_]['elbow'] + 60 * w}
        return p
    return all(head_report(names=('pop',), steps=40, broken=b) for b in (flat, high))


def _cross_problems(st, p, tag):
    """what is wrong with a cross-legged sit p: joints past their limits, the seat or a sole off the floor, a knee
    under it, a part sunk into it past FLOOR_SINK, a hand off its knee"""
    B = st['build']
    log = Log()
    r = Rig(st, p, 1.0, log)
    bad = [f'{tag}: {c}' for c in log.clamped + log.gaps]
    seat = max(q[2] for q in trunk_points(r))
    if abs(seat) > FLOOR_TOL:
        bad.append(f'{tag}: the seat is {seat:+.3f} hu from the floor')
    for nm in 'RL':
        lo = max(q[2] for q in shoe_points(r, nm))
        if abs(lo) > FLOOR_TOL:
            bad.append(f'{tag}: the {nm} foot is {lo:+.3f} hu from the floor')
        if r.J['knee' + nm][2] > 0:
            bad.append(f'{tag}: the {nm} knee is under the floor')
        K = r.J['knee' + nm]
        m = v_len(v_add(r.J['hand' + nm], v_scale((K[0] - .05, K[1] * .92, K[2] - B['wKnee'] * .5 - .06), -1)))
        if m > TOUCH_TOL:
            bad.append(f'{tag}: the {nm} hand is {m:.3f} hu off its knee')
    sink = max(q[1][2] for q in body_points(r))
    if sink > FLOOR_SINK:
        bad.append(f'{tag}: the {max(body_points(r), key=lambda q: q[1][2])[0]} is {sink:.3f} hu under the floor')
    return bad


def _kneel_problems(st, p, tag, long_spread=None):
    """what is wrong with a short kneel p: limits, the back knee or toes off the floor, the front foot not flat on
    it, the hand off the front knee, a step as long as the long kneel's"""
    B = st['build']
    log = Log()
    r = Rig(st, p, 1.0, log)
    bad = [f'{tag}: {c}' for c in log.clamped + log.gaps]
    kn = r.J['kneeL'][2] + B['wKnee'] * .5
    if abs(kn) > FLOOR_TOL:
        bad.append(f'{tag}: the back knee is {kn:+.3f} hu from the floor')
    if not -FLOOR_TOL <= r.J['toeL'][2] <= FLOOR_TOL * .5:
        bad.append(f'{tag}: the back toes are {r.J["toeL"][2]:+.3f} hu from the floor')
    for j in ('heelR', 'toeR'):
        if abs(r.J[j][2]) > FLOOR_TOL:
            bad.append(f'{tag}: the front {j[:-1]} is {r.J[j][2]:+.3f} hu from the floor')
    hand, K, H = r.J['wristR'], r.J['kneeR'], r.J['hipR']      # the wrist on the thigh, the hand over it
    near = min(math.hypot(hand[0] - lerp(H[0], K[0], t), hand[2] - (lerp(H[2], K[2], t) - lerp(B['wThigh'], B['wKnee'], t) * .5))
               for t in (.5, .6, .7, .8, .9, 1.0))
    if near > B['wKnee'] * .6:
        bad.append(f'{tag}: the hand is {near:.2f} hu off the front thigh by the knee')
    sp = r.J['toeR'][0] - r.J['toeL'][0]
    if long_spread is not None and sp > (1 - KNEEL_SHORT_LESS) * long_spread:
        bad.append(f'{tag}: the step is {sp:.2f} hu, not shorter than the long kneel\'s {long_spread:.2f}')
    return bad


KNEEL_SHORT_LESS = .15     # a short kneel's step is at least this much shorter than the long kneel's


def _lie_problems(st, p, tag, pillow=0.0):
    """what is wrong with a lying pose p (lie_pose): limits, a part that must rest on the surface off it, a part
    sunk into it past FLOOR_SINK, the head off its pillow (on the back) or off its arm (on the side)"""
    B = st['build']
    log = Log()
    r = Rig(st, p, 1.0, log)
    bad = [f'{tag}: {c}' for c in log.clamped + log.gaps]
    n, plane = p['_rest']
    pts = body_points(r)
    reach = {}
    for lab, q in pts:
        reach[lab] = max(reach.get(lab, -9.0), _dot(q, n))
    reach.update(limb_reach(r, n))
    for lab in p['_touch_rest']:
        if lab == 'head-pillow':
            continue
        if lab == 'head':                 # the head has its own measure (below): on its pillow, or on the arm
            continue
        got = reach.get(lab, -9.0) - plane
        if not -FLOOR_TOL <= got <= FLOOR_SINK:
            bad.append(f'{tag}: the {lab} is {got:+.3f} hu from the surface it rests on')
    reach['head'] = head_reach(r, n)
    worst = max(reach, key=reach.get)
    if reach[worst] - plane > FLOOR_SINK:
        bad.append(f'{tag}: the {worst} sinks {reach[worst] - plane:.3f} hu into the surface')
    if n[0]:                      # on the back: the head on the surface or the pillow
        got = reach['head'] - (plane - pillow)
        if abs(got) > FLOOR_TOL * 2:
            bad.append(f'{tag}: the head is {got:+.3f} hu off its pillow ({pillow:.2f} hu)')
    else:                         # on the side: the head on the arm under it (or on the surface, the arm forward)
        under = (reach[p['_head_on']] - B['wUpper']) if p.get('_head_on') else plane
        got = reach['head'] - (under - pillow)
        if got > FLOOR_TOL * 2 or (got < -FLOOR_TOL * 2 and abs(p.get('tilt', 0.0)) < LIE['tilt'] - 1):
            bad.append(f'{tag}: the head is {got:+.3f} hu off the arm it lies on')
    return bad


LIE_CASES = (('back', 0.0, False), ('back', .09, False), ('back', .22, True), ('side', 0.0, False))   # floor_report's lying
# poses: on the back on the floor, on a pillow, propped on a sofa's arm with a knee up (pillows as shares of the
# person's height), on the side


def _drawn_rows(fn, W=700, H=700):
    """the lowest and highest rows a drawing fn(ctx) covers (alpha > 40), or None. fn may return (x0, x1): columns
    left out (the hair round a lying head, which flattens on what it lies on)"""
    import numpy as np
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    skip = fn(cairo.Context(s_))
    s_.flush()
    a = np.ndarray((H, W, 4), np.uint8, s_.get_data(), strides=(s_.get_stride(), 4, 1))[..., 3].copy()
    if isinstance(skip, tuple):
        a[:, max(int(skip[0]), 0):max(int(skip[1]), 0)] = 0
    rows = np.where(a.max(1) > 40)[0]
    return (int(rows.max()), int(rows.min())) if len(rows) else None


def floor_report(names=('pop', 'pop-max', 'pop-iris', 'chunky', 'cute'), quick=False):
    """Problems of the floor poses and moves as strings (empty when sound): the cross-legged sit on every build
    (_cross_problems: limits, the seat and soles on the floor, the hands on the knees, nothing sunk), the short kneel
    (_kneel_problems: the back knee and toes and the front foot on the floor, the hand on the knee, a step at least
    KNEEL_SHORT_LESS shorter than the long kneel's), the lying poses on the back (on the floor, on a pillow, propped on
    a sofa's arm with a knee up) and on the side, mirrored too (_lie_problems); drawn in level views, the floor (or the
    surface) cuts no more than FLOOR_SINK off them and they touch it (no gap of more than 1.5 px); and the moves
    sit_floor, lie_back, get_up and kneel_down(short=True) through action_report, nothing in them sunk into the floor
    past FLOOR_SINK at any moment."""
    bad = []
    for n in names:
        st = STYLES[n]
        bad += _cross_problems(st, named('sit-cross', st), f'{n} sit-cross')
        ls = Rig(st, named('kneel', st), 1.0)
        bad += _kneel_problems(st, named('kneel-short', st), f'{n} kneel-short', ls.J['toeR'][0] - ls.J['toeL'][0])
        for on, pil, kn in LIE_CASES:
            pil = pil * stature(st)
            p = lie_pose(st, on, pil, kn)
            bad += _lie_problems(st, p, f'{n} lie {on} pillow {pil:g}{" knee" if kn else ""}', pil)
            if on == 'side':
                bad += _lie_problems(st, _mirror_lie(p), f'{n} lie {on} (left side)', pil)
        # drawn: cut by the floor no deeper than FLOOR_SINK, and touching it
        H = 420.0
        k = H / stature(st)
        for yaw in ((90, 0) if quick else (90, 45, 0, -45, 160)):
            for cut in (True, False):
                rows = _drawn_rows(lambda c: person(c, 350, 600, H, st, 'sit-cross', yaw=yaw, _floor=cut))
                if cut and rows[0] < 600 - 1.5:
                    bad.append(f'{n} sit-cross yaw {yaw}: drawn {600 - rows[0]} px over the floor')
                if not cut and rows[0] > 600 + FLOOR_SINK * k + 1:
                    bad.append(f'{n} sit-cross yaw {yaw}: the floor cuts {rows[0] - 600} px off it')
        for on, pil, kn in LIE_CASES:
            pil = pil * stature(st)
            for head in ('left', 'right'):
                for cut in (True, False):
                    def fn(c):
                        q = lie_at(st, on, head == 'left', pil, kn)
                        q['_clip'] = cut
                        yaw = 0.0 if on == 'back' else 90.0
                        yaw = yaw if head == 'left' or on == 'side' else 180.0
                        if math.cos(rad(yaw)) < -1e-9:
                            q['_roll'] = -q['_roll']
                        r_ = person(c, 350, 500, H * .8, st, q, yaw=yaw)
                        hx = r_.screen('headC')[0]
                        hw = st['build']['headRy'] * 1.5 * r_.k
                        return (hx - hw, hx + hw)
                    rows = _drawn_rows(fn)
                    tag = f'{n} lie {on} {head} pillow {pil:g}'
                    if cut and rows[0] < 500 - 1.5:
                        bad.append(f'{tag}: drawn {500 - rows[0]} px over the surface')
                    if not cut and rows[0] > 500 + FLOOR_SINK * k * .8 + 1:
                        bad.append(f'{tag}: the surface cuts {rows[0] - 500} px off it')
    steps = 60 if quick else 120
    bad += action_report(sit_floor, names=names, steps=steps, start='stand', end='sit-cross', label='sit_floor')
    bad += action_report(lie_back, names=names, steps=steps, start='sit-cross', end=lambda st: lie_at(st, 'back', True), label='lie_back')
    bad += action_report(get_up, names=names, steps=2 * steps, start=lambda st: lie_at(st, 'back', True), end='stand', label='get_up')
    bad += action_report(lambda st, u: kneel_down(st, u, short=True), names=names, steps=steps, start='stand', end='kneel-short',
                         label='kneel_down short')
    for n in names:
        st = STYLES[n]
        for lab, fn in (('sit_floor', sit_floor), ('lie_back', lie_back)):
            for i in range(0, 41, 2 if quick else 1):
                p = fn(st, i / 40)
                r = Rig(st, p, 1.0)
                worst = max(body_points(r, 6), key=lambda q: world_of(p, q[1])[2])
                y = world_of(p, worst[1])[2]
                if y > FLOOR_SINK + FLOOR_TOL:
                    bad.append(f'{n} {lab} at u={i / 40:.3f}: the {worst[0]} is {y:.3f} hu under the floor')
                    break
    return bad


def floor_selftest():
    """True when the floor checks pass the poses as built and catch each broken copy: a cross-legged seat off the
    floor and one sunk into it, a short kneel with its back knee up, a lying pose floating over its surface and one
    with a leg turned past its roll"""
    st = STYLES['pop']
    good = named('sit-cross', st)
    ls = Rig(st, named('kneel', st), 1.0)
    spread = ls.J['toeR'][0] - ls.J['toeL'][0]
    lie = lie_pose(st, 'back')
    if _cross_problems(st, good, 'ok') or _kneel_problems(st, named('kneel-short', st), 'ok', spread) or _lie_problems(st, lie, 'ok'):
        return False
    up = dict(good, drop=good['drop'] - .1)
    down = dict(good, drop=good['drop'] + .25)
    kn = copy.deepcopy(named('kneel-short', st))
    kn['legL'] = dict(kn['legL'], flex=kn['legL']['flex'] - 12)
    fl = copy.deepcopy(lie)
    fl['_rest'] = (fl['_rest'][0], fl['_rest'][1] + .1)
    tw = copy.deepcopy(good)
    tw['legR'] = dict(tw['legR'], twist=95.0)
    return bool(_cross_problems(st, up, 'up') and _cross_problems(st, down, 'down') and _kneel_problems(st, kn, 'kn', spread)
                and _lie_problems(st, fl, 'float') and _cross_problems(st, tw, 'twist'))


# ---------------------------------------------------------------- round 3 review sheets
def _sheet_parts(path, parts):
    """one sheet from several drawn parts stacked top to bottom: each part a cairo surface or a function(path) that
    writes a png (a _strips sheet); written to path (png)"""
    import os
    surfs = []
    for i, part in enumerate(parts):
        if callable(part):
            tmp = f'{path}.part{i}.png'
            part(tmp)
            surfs.append(cairo.ImageSurface.create_from_png(tmp))
            os.remove(tmp)
        else:
            surfs.append(part)
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, max(q.get_width() for q in surfs), sum(q.get_height() for q in surfs))
    c = cairo.Context(out)
    c.set_source_rgb(*SHEET_BG); c.paint()
    y = 0
    for q in surfs:
        c.set_source_surface(q, 0, y); c.paint()
        y += q.get_height()
    out.write_to_png(path)
    return path


def _sheet_title(c, x, y, title, sub):
    """a row's title and its lines under it, at the left of a review sheet"""
    c.set_source_rgb(.1, .1, .12); c.set_font_size(13)
    c.move_to(x, y - 8); c.show_text(title)
    c.set_font_size(11); c.set_source_rgb(.35, .34, .32)
    for q, line in enumerate(sub.split('\n')):
        c.move_to(x, y + 8 + 14 * q); c.show_text(line)


def gaze_sheet(path, n='pop-sam', yaws=(90, 45, 0, 135)):
    """the head review sheet (round 3), drawn close (head and shoulders): look_at in four views, the head aimed at a
    mark round it (eight on the screen, one toward the lens drawn large, one away drawn small); then head_yes and
    head_no with rotate=True (the head turned and nodded as a body) and the shrug (both shoulders, then one), twelve
    moments a row. gaze_report() and head_report() check them."""
    st = STYLES[n]
    lw, H, d = 104, 440.0, 58.0
    k = H / stature(st)
    marks = [(math.cos(rad(a)), -math.sin(rad(a)), 0.0, lab) for a, lab in
             ((0, 'right'), (45, 'up right'), (90, 'up'), (135, 'up left'), (180, 'left'), (225, 'down left'),
              (270, 'down'), (315, 'down right'))] + [(1.0, .75, 5.0, 'to the lens'), (-1.0, -.6, -5.0, 'away')]
    us = [i / 11 for i in range(12)]
    moves = [('head_yes', 'rotate=True', 60, H, [head_yes(named('stand', st), u, rotate=True) for u in us]),
             ('head_no', 'rotate=True', 90, H, [head_no(named('stand', st), u, rotate=True) for u in us]),
             ('head_no', 'rotate=True', 20, H, [head_no(named('stand', st), u, rotate=True) for u in us]),
             ('shrug', 'both shoulders', 90, H * .48, [shrug(st, u) for u in us]),
             ('shrug', "one: nm='R'", 45, H * .62, [shrug(st, u, 'R') for u in us])]
    ch1, ch2 = 200, 250
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1904, 6 + ch1 * len(yaws) + ch2 * len(moves))
    c = cairo.Context(s_)
    c.set_source_rgb(*SHEET_BG); c.paint()
    c.select_font_face('sans-serif')
    views = {90: 'front', 45: 'three-quarter', 0: 'side', 135: 'back three-quarter', 20: 'near side', 60: 'three-quarter'}

    def cell(x0, y0, cw, ch, hy, p, yaw, note, look_at=None, mark=None, h=H):
        x = x0 + cw / 2
        gy = hy + (stature(st) - st['build']['headRy']) * h / stature(st)
        c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
        tg = look_at(x, gy) if look_at else None
        person(c, x, gy, h, n, p, yaw=yaw, look_at=tg)
        if mark:
            mark(tg)
        c.set_source_rgb(.35, .34, .32); c.set_font_size(11)
        c.move_to(x0 + 5, y0 + 14); c.show_text(note)
        c.restore()

    def ring(dd):
        def draw(tg):
            c.set_source_rgba(*SHEET_DARK)
            if dd > 0:                                  # toward the lens: a large ring
                c.set_line_width(3); c.arc(tg[0], tg[1], 11, 0, 2 * math.pi); c.stroke()
            elif dd < 0:                                # away: a small ring
                c.set_line_width(1.5); c.arc(tg[0], tg[1], 4, 0, 2 * math.pi); c.stroke()
            else:
                c.arc(tg[0], tg[1], 5, 0, 2 * math.pi); c.fill()
        return draw

    y0 = 6
    cw = (1904 - lw) / len(marks)
    for yaw in yaws:
        c.set_source_rgb(.84, .82, .77); c.rectangle(0, y0 + ch1 - 1, 1904, 1); c.fill()
        for j, (dx, dy, dd, lab) in enumerate(marks):
            def aim(x, gy, dx=dx, dy=dy, dd=dd, yaw=yaw):
                r0 = Rig(st, dict(named('stand', st), x=x, y=gy, yaw=float(yaw)), k)
                h = r0.proj(r0.J['headC'])
                return (h[0] + dx * d, h[1] + dy * d) + ((h[2] * k + dd * k,) if dd else ())
            cell(lw + j * cw, y0, cw, ch1, y0 + ch1 * .55, 'stand', yaw, lab, aim, ring(dd))
        _sheet_title(c, 6, y0 + ch1 / 2, 'look_at', f'{views.get(yaw, "")}\nyaw {yaw}')
        y0 += ch1
    cw = (1904 - lw) / len(us)
    for title, sub, yaw, h, poses in moves:
        c.set_source_rgb(.84, .82, .77); c.rectangle(0, y0 + ch2 - 1, 1904, 1); c.fill()
        for j, (u, p) in enumerate(zip(us, poses)):
            cell(lw + j * cw, y0, cw, ch2, y0 + 72 * h / H, p, yaw, f'u {u:.2f}', h=h)
        _sheet_title(c, 6, y0 + ch2 / 2, title, f'{sub}\n{views.get(yaw, "")}\nyaw {yaw}')
        y0 += ch2
    s_.write_to_png(path)
    return path


def floor_sheet(path):
    """the floor review sheet (round 3): sitting cross-legged in six views and the short kneel beside the long one on
    three builds; lying down in places (on a towel, on a bed's pillow, propped on a sofa's arm with a knee up, on the
    side, seen from a little above); the moves sit_floor, lie_back, get_up and kneel_down(short=True), twelve
    moments a row. floor_report() checks them."""
    import os
    from . import props, style
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(os.path.join(root, 'examples', 'blank', 'brand.json'))
    rows = []
    for n in ('pop-sam', 'pop-iris', 'cute'):
        st = STYLES[n]
        fr = [(dict(named('sit-cross', st), _yaw=float(y)), None, None, f'sit yaw {y}') for y in (0, 45, 90, 135, -90, 180)]
        for y in (0, 45, 90):
            fr.append((dict(named('kneel-short', st), _yaw=float(y)), None, None, f'short kneel {y}'))
        for y in (0, 45, 90):
            fr.append((dict(named('kneel', st), _yaw=float(y)), None, None, f'kneel {y}'))
        rows.append(('sit-cross', f'{n[4:] or n}\nthen kneel-short\nand kneel', n, 0, fr))
    poses = lambda p_: _strips(p_, rows, ch=250, H=170)
    # lying down in places
    cw, ch, cols = 476, 250, 4
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1904, 2 * ch + 6)
    c = cairo.Context(s_)
    c.set_source_rgb(*SHEET_BG); c.paint()
    c.select_font_face('sans-serif')

    def at(i):
        return (i % cols) * cw, 6 + (i // cols) * ch

    def place(i, label, n, H, draw_under, **kw):
        x0, y0 = at(i)
        c.save(); c.rectangle(x0, y0, cw, ch); c.clip()
        st = STYLES[n]
        gy = y0 + ch - 34
        surf_y, pillow = draw_under(c, x0 + cw / 2, gy, H)
        # place the hips so the head lands where draw_under asked (a dry run on a scratch surface)
        probe = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 4, 4))
        hx = lie(probe, 0.0, surf_y, H, n, pillow=pillow, **kw).screen('headC')[0]
        want = draw_under.head_x if getattr(draw_under, 'head_x', None) is not None else x0 + cw / 2 + hx
        lie(c, want - hx, surf_y, H, n, pillow=pillow, **kw)
        c.set_source_rgb(.35, .34, .32); c.set_font_size(12)
        c.move_to(x0 + 6, y0 + 16); c.show_text(label)
        c.restore()
        c.set_source_rgb(.84, .82, .77); c.rectangle(x0 + cw - 1, y0, 1, ch); c.fill()

    def floor_line(cc, x, gy, w):
        cc.set_source_rgba(*SHEET_GROUND); cc.set_line_width(2); cc.move_to(x - w, gy + 1); cc.line_to(x + w, gy + 1); cc.stroke()

    def towel(view):
        def under(cc, x, gy, H):
            floor_line(cc, x, gy, 240)
            props.rug(cc, x, gy + (H * .02 if view else 2), H * 1.1, H * (.12 if view else .02), col='accent')
            under.head_x = None
            return gy, 0.0
        return under

    def bed_(cc, x, gy, H):
        floor_line(cc, x, gy, 240)
        a = props.bed(cc, x, gy, H * 1.18, head=-1)
        bed_.head_x = a['pillow'][0]
        return a['top'], a['top'] - a['pillow'][1]

    def sofa_(cc, x, gy, H):
        floor_line(cc, x, gy, 240)
        a = props.sofa(cc, x, gy, H * 1.3, seats=3, cushion=None)
        sy = a['seats'][0][1]
        sofa_.head_x = a['arm_l'][0] + H * .03
        return sy, sy - a['arm_l'][1]

    def ground(cc, x, gy, H):
        floor_line(cc, x, gy, 240)
        ground.head_x = None
        return gy, 0.0

    place(0, 'on a towel, on the back', 'pop-sam', 300, towel(0), on='back', head='left')
    place(1, "on a bed, the head on the pillow", 'pop-iris', 300, bed_, on='back', head='left')
    place(2, 'on a sofa, propped on its arm, a knee up', 'pop-max', 300, sofa_, on='back', head='left', knee=True)
    place(3, 'on the side, on the floor', 'pop-iris', 300, ground, on='side', head='left')
    place(4, 'on the other side, head right', 'pop-sam', 300, ground, on='side', head='right')
    place(5, 'on the back, head right', 'chunky', 300, ground, on='back', head='right')
    place(6, 'on a towel, seen from a little above', 'pop-iris', 300, towel(30), on='back', head='left', view=30.0)
    place(7, 'a child on the side', 'cute', 220, ground, on='side', head='left')
    # the moves
    us = [i / 11 for i in range(12)]
    n = 'pop-sam'
    st = STYLES[n]
    mv = lambda fn, yaw, nn=n, dx=0.0: [(dict(fn(STYLES[nn], u), _yaw=float(yaw), _sheet_dx=dx), None, None, f'u {u:.2f}') for u in us]
    sit = [('sit_floor', 'stand to\ncross-legged\nyaw 0', n, 0, mv(sit_floor, 0)),
           ('sit_floor', 'yaw 45', 'pop-iris', 45, mv(sit_floor, 45, 'pop-iris'))]
    lying = [('lie_back', 'cross-legged\nonto the back\nyaw 0', n, 0, mv(lie_back, 0)),     # drawn smaller: a body
             ('get_up', 'from the back\nto standing\nyaw 180', 'pop-iris', 180, mv(get_up, 180, 'pop-iris', -32.0))]   # lying fits
    kneel = [('kneel_down', 'short=True\nyaw 0', n, 0, mv(lambda s, u: kneel_down(s, u, short=True), 0)),
             ('kneel_down', 'short=True\nyaw 45', 'cute', 45, mv(lambda s, u: kneel_down(s, u, short=True), 45, 'cute'))]
    return _sheet_parts(path, [poses, s_, lambda p_: _strips(p_, sit, ch=250, H=150),
                               lambda p_: _strips(p_, lying, ch=190, H=112), lambda p_: _strips(p_, kneel, ch=250, H=150)])


def act_report(names=('pop', 'pop-max', 'cute'), move=None):
    """Problems of a change of pose as strings (empty when sound): blend() is pose a at 0 and pose b at 1 in every joint;
    act_at() between the standing poses passes action_report (limits, pops, its start and its end), keeps a foot on the
    floor, and takes no hand across the face between two poses that keep the hands off it. move: a function
    (style, a, b, share) to check in act_at's place (the self-test)."""
    down = ('sit', 'sit-chair', 'sit-type', 'lap-type', 'kneel', 'kneel-short', 'sit-cross', 'tie-shoe')   # sit_down & co.
    ways = [q for q in POSES if q not in down]
    bad = []
    st = STYLES['pop']
    full = {q: named(q, st) for q in POSES}
    for a in POSES if move is None else ():
        for b in POSES:
            for u, want in ((0, a), (1, b)):
                r, w = Rig(st, blend(full[a], full[b], u), 1.0), Rig(st, full[want], 1.0)
                gap = max(v_len(v_add(r.J[kk], v_scale(w.J[kk], -1))) for kk in _joints(w))
                if gap > 2e-3:
                    bad.append(f'blend {a} to {b} at {u} is not {want} ({gap:.3f} hu away)')

    def over(st, q, y):                  # a hand in front of the face, seen from yaw y
        r = Rig(st, dict(q, yaw=y), 1.0)
        hc, ry = r.proj(r.J['headC']), st['build']['headRy']
        return any(h[2] > -.05 and math.hypot(h[0] - hc[0], h[1] - hc[1]) < .9 * ry for h in (r.proj(r.J['hand' + nm]) for nm in 'RL'))
    dur = .8
    go = move or (lambda st, a, b, u, yaw=90.0: act_at(st, [(0, a), (1e-6, b)], u * dur, yaw=yaw))
    pairs = [('stand', q) for q in ways[1:]] + [(q, 'stand') for q in ways[1:]] + [
        ('wave', 'arms-crossed'), ('arms-crossed', 'point-up'), ('cheer', 'hands-on-hips'), ('phone-ear', 'wave'), ('thumbs-up', 'cheer')]
    for a, b in pairs:
        if move is None:
            bad += action_report(lambda st, u: go(st, a, b, u), names=names, steps=96, start=a, end=b, label=f'{a} to {b}')
        for n in names:
            st = STYLES[n]
            for y in (90, 60, 120):
                if {a, b} & {'phone-ear', 'facepalm'} or any(over(st, named(q, st, yaw=y), y) for q in (a, b)):
                    continue
                k = sum(over(st, go(st, a, b, i / 20, y), y) for i in range(1, 20))
                if k > 1:
                    bad.append(f'{n} {a} to {b} at yaw {y}: a hand crosses the face for {k} of 20 steps')
            low = min(max(r.J[j][2] for j in ('heelR', 'toeR', 'heelL', 'toeL')) for r in
                      (Rig(st, go(st, a, b, i / 40), 1.0) for i in range(41)))
            if low < -.05:
                bad.append(f'{n} {a} to {b}: both feet leave the floor ({-low:.2f} hu)')
    return bad


def act_selftest():
    """True while act_report still catches a change of pose that moves every joint in step, straight there"""
    return bool(act_report(names=('pop',), move=lambda st, a, b, u, yaw=90.0: blend(named(a, st, yaw=yaw), named(b, st, yaw=yaw), smooth(u))))


def idle_report(secs=120):
    """Problems of the life in a person standing still (idle) as strings: everyone blinks 8 to 30 times a minute and
    not together, the eyes go before the head and the head before the trunk, and nothing moves in a jump"""
    bad, first = [], {}
    for k in range(6):
        rows = [idle(i / 60, k) for i in range(secs * 60)]
        shut = [r['blink'] > .5 for r in rows]
        starts = [i for i in range(1, len(shut)) if shut[i] and not shut[i - 1]]
        rate = len(starts) * 60 / secs
        if not 8 <= rate <= 30:
            bad.append(f'seed {k}: {rate:.0f} blinks a minute')
        first[k] = set(i // 12 for i in starts)
        for ch, step in (('eyes', .09), ('head', .09), ('body', .09), ('breath', .03), ('blink', .4)):      # (a lid shuts in 8 frames)
            jump = max(abs(a[ch] - b[ch]) for a, b in zip(rows, rows[1:]))
            if jump > step:
                bad.append(f'seed {k}: {ch} jumps {jump:.2f} in a frame')
        lead = sum((b['eyes'] - a['eyes']) * (b['eyes'] - b['head']) for a, b in zip(rows, rows[1:]))
        if lead <= 0:
            bad.append(f'seed {k}: the eyes do not lead the head')
    for a in first:
        for b in first:
            if a < b and len(first[a] & first[b]) > .3 * len(first[a]):
                bad.append(f'seeds {a} and {b} blink together')
    return bad


def _s(n):
    return '' if n == 1 else 's'


LOOKS = ('claymation', 'chalkboard', 'linocut', 'paper-cutout', 'watercolour', 'stained-glass', 'pixel-art')


def looks_sheet(path, looks=LOOKS):
    """People in looks with a drawing manner, one look a row: standing, walking, sitting on a chair, cross-legged on the
    floor, lying down, at a desk with a mug, two shaking hands. Returns what is wrong as strings: a person who is not
    there (the drawing covers less than 90 % of the flat one), or one who stayed flat."""
    import os
    import numpy as np
    from . import core, look as lk, style, together, workdesk
    from . import figure as F                # (run as a program, this file is not the module the others draw with)
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'styles')
    W, H, was, rs = 460, 400, style.CURRENT, core.RS
    cells = [('stand', lambda c: F.person(c, 230, 372, 340, 'pop-zola', 'arms-crossed', yaw=60, t=1.0)),
             ('walk', lambda c: F.person(c, 230, 372, 340, 'pop-ana', F.walk(F.STYLES['pop-ana'], 100), yaw=0, t=1.0)),
             ('chair', lambda c: F.person(c, 230, 330, 380, 'pop-iris', 'sit-chair', yaw=70, t=1.0)),
             ('floor', lambda c: F.person(c, 230, 360, 460, 'pop-bruno', 'sit-cross', yaw=60, t=1.0)),
             ('lying', lambda c: F.lie(c, 250, 260, 400, 'pop-sam', on='back', t=1.0)),
             ('desk', lambda c: workdesk.draw(c, 160, 420, 400, build='pop-sam', holding=('mug', 'handle'))),
             ('two', lambda c: together.play(c, 'handshake', 230, 372, 330, .2, 0.0, 'pop-sam', 'pop-iris', view=20.0))]
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * len(cells), H * len(looks))
    oc = cairo.Context(out)
    bad = []

    def pixels(fn):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        fn(cairo.Context(s))
        s.flush()
        return s, np.ndarray((H, W, 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1))
    try:
        core.RS = .5
        for j, slug in enumerate(looks):
            style.load(os.path.join(root, slug, 'brand.json'))
            for i, (nm, fn) in enumerate(cells):
                oc.save()
                oc.rectangle(i * W, j * H, W, H)
                oc.clip()
                oc.translate(i * W, j * H)
                lk.backdrop(oc, 0.0, 'bg')
                sa, a = pixels(fn)
                oc.set_source_surface(sa, 0, 0)
                oc.paint()
                oc.restore()
                keep, F.MANNER_MIN = F.MANNER_MIN, 1e9              # the same, flat
                try:
                    _, b = pixels(fn)
                finally:
                    F.MANNER_MIN = keep
                on = b[..., 3] > 200
                there = float((a[..., 3][on] > 60).mean())
                if there < .9:
                    bad.append(f'{slug} {nm}: only {there:.0%} of the person is drawn')
                same = float((np.abs(a[on][:, :3].astype(int) - b[on][:, :3]).max(axis=1) <= 2).mean())
                if same > (.9 if nm == 'desk' else .5):             # (the desk is drawn by the look either way)
                    bad.append(f'{slug} {nm}: {same:.0%} of the drawing stayed flat')
    finally:
        core.RS = rs
        style.use(was)
    out.write_to_png(path)
    return bad


def _checks(stem):
    """the parts of `python -m motionkit.figure`: (what it counts, the sheets it draws, a function that draws them,
    prints each failure and returns how many). They do not depend on each other, so they run side by side."""
    def told(kind, found, most=30):
        for b in found[:most]:
            print(f'{kind} CHECK', b)
        return len(found)

    def tests(kind, *rows):
        return told(kind, [f'{nm} self-test: a broken case is no longer caught' for nm, fn in rows if not fn()])

    def fronts():
        a, b = front_problems(), shoulder_problems()
        told('FRONT', ['%s on %s, %s at yaw %d: the V runs along the outline, or the tie past it (%.2f)' % x for x in a])
        told('SHOULDER', ['%s on %s at yaw %d: the arm stands up beside the neck (%.3f hu)' % x for x in b])
        return len(a) + len(b) + tests('CLOTHES', ('the old side-on shoulder', shoulder_selftest), ('the old front by angle', front_selftest))

    def looks():
        for fn, nm in ((face_sheet, 'faces'), (speech_sheet, 'mouths'), (pairs_sheet, 'pairs'), (arms_sheet, 'arms'), (hair_sheet, 'hair'),
                       (heads_sheet, 'heads'), (outfits_sheet, 'outfits'), (facial_sheet, 'facial')):
            fn(f'{stem}-{nm}.png')
        return feature_report() + side_hair_report() + told('FACE DRAWING', face_drawing_report())
    return [
        ('hip', [''], lambda: sheet(stem + '.png')),
        ('turn', ['turns'], lambda: turn_sheet(stem + '-turns.png')),
        ('face and hair', ['faces', 'mouths', 'pairs', 'arms', 'hair', 'heads', 'outfits', 'facial'], looks),
        ('scene read', ['scenes'], lambda: scene_sheet(stem + '-scenes.png')),
        ('gait', ['run', 'moves'], lambda: gait_sheet(stem + '-run.png') + len(gait_report(walk)) + moves_sheet(stem + '-moves.png')
         + sum(len(gait_report(run, speed=v)) for v in (.8, 1.25))),
        ('pose limit and hand', ['poses', 'hands'], lambda: poses_sheet(stem + '-poses.png') + hands_sheet(stem + '-hands.png')
         + told('POSE', ['%s %s at yaw %d: a hand over the face' % b for b in pose_report()])),
        ('clothes front and shoulder', [], fronts),
        ('change of pose', [], lambda: told('CHANGE', act_report()) + tests('CHANGE', ('joints in step', act_selftest))
         + told('IDLE', idle_report())),
        # stairs up and down, moves with weight, everyday poses in four views and their moves
        ('stairs', ['flight'], lambda: flight_sheet(stem + '-flight.png') + tests('ACTION', ('action', action_selftest))),
        ('weight', ['weight'], lambda: weight_sheet(stem + '-weight.png') and 0 or told('ACTION', weight_report(quick=True))
         + tests('ACTION', ('weight', weight_selftest))),
        ('everyday', ['daily', 'daily-moves'], lambda: daily_sheet(stem + '-daily.png') and 0 or told('ACTION', daily_report() + daily_moves_report())
         + tests('ACTION', ('daily', daily_selftest))),
        # the head turned as a body (look_at, a turning nod and shake) and the shrug; sitting cross-legged, a short
        # kneel and lying down, and the moves to and from the floor
        ('head', ['gaze'], lambda: gaze_sheet(stem + '-gaze.png') and 0 or told('HEAD', gaze_report() + head_report())
         + tests('HEAD', ('gaze', gaze_selftest), ('head', head_selftest))),
        ('floor', ['floor'], lambda: floor_sheet(stem + '-floor.png') and 0 or told('FLOOR', floor_report(quick=True))
         + tests('FLOOR', ('floor', floor_selftest))),
        ('drawing style', ['looks'], lambda: told('LOOK', looks_sheet(stem + '-looks.png'))),
    ]


def _run_check(job):
    """one part of the figure check in its own process: (index, failures, what it printed)"""
    import contextlib
    import io
    stem, i = job
    said = io.StringIO()
    with contextlib.redirect_stdout(said):
        n = _checks(stem)[i][2]()
    return i, int(n or 0), said.getvalue()


if __name__ == '__main__':
    import multiprocessing
    import os
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else 'out/figures.png'
    stem = out[:-4] if out.endswith('.png') else out
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else None        # 'hip,turn': these parts alone
    os.makedirs(os.path.dirname(stem) or '.', exist_ok=True)
    parts = _checks(stem)
    jobs = [(stem, i) for i, q in enumerate(parts) if not only or any(q[0].startswith(w) for w in only)]
    total = 0
    with multiprocessing.Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        for i, n, said in pool.imap_unordered(_run_check, jobs, chunksize=1):
            what, sheets, _ = parts[i]
            print(said + f'{n} {what} check failure{_s(n)}', *(stem + ('-' + q if q else '') + '.png' for q in sheets), flush=True)
            total += n
    print(f'{total} failure{_s(total)} in all')
    sys.exit(1 if total else 0)
