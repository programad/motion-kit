"""Framing: where the camera stands and what the frame holds, worked out from the people's own numbers, and the
rules of composition and of the cut checked as numbers.

    from motionkit import framing as FR, together as TG
    res = TG.play(None, 'talk', x, y, h, t, t0, 'pop-sam', 'pop-iris', view)    # solved, not drawn
    a, b = FR.pair(res)                                  # each person's anchors: head top, eyes, chin, waist, knees ...
    CAM.cut(3.0, *FR.shot('two-shot', (a, b)))          # a shot is (zoom, x, y): what Camera.key and Camera.cut take
    CAM.cut(6.0, *FR.shot('over-shoulder', (a, b)))     # over a's shoulder onto b
    print(FR.report([wide, two, ots_b, ots_a]))          # headroom, eyes on the third, lead room, joints, balance,
                                                         # the 180-degree line, eye-lines, matching sizes, jump cuts

    python -m motionkit.framing                          # the anchor check and the self-test of every rule
    python -m motionkit.framing --sheet docs/img/framing.jpg     # every shot size, 16:9 and 9:16

Shot sizes, from the widest: wide, full, medium-wide, medium, medium-close, close, extreme-close; and the shots
made of them: over-shoulder (onto the far person, the near one's shoulder and head at the frame's edge), two-shot
(both, balanced) and insert (a thing, not a person). Each size is defined on the body (medium cuts below the
belt, medium-close mid-chest, close at the top of the chest), so a 3-head and an 8-head person framed 'medium'
show the same share of themselves. In 9:16 the frame's short side (its width) plays the part the height plays in
16:9, so a close-up still fills the width with the face; wide and full are set by the height in both.

Composition is numbers (TOL below): headroom by size (a share of the frame's short side), the eyes on the upper
third, lead room in the direction a person looks, the bottom edge never on a joint line (the chin, the neck, the
waist, the hem, the knees, the ankles), a two-shot centred on the pair. Across cuts: each person keeps the side of
the screen they look to (the 180-degree line), a shot and its reverse are the same size with eye-lines that meet,
and a cut to the same person changes the size by a step or the angle by 30 degrees (no jump cut).
"""
import math
import os
import subprocess
import sys
from . import core as C
from . import figure as F

SIZES = ('wide', 'full', 'medium-wide', 'medium', 'medium-close', 'close', 'extreme-close')
KINDS = SIZES + ('over-shoulder', 'two-shot', 'insert')
SHORT = {'wide': 'WS', 'full': 'FS', 'medium-wide': 'MWS', 'medium': 'MS', 'medium-close': 'MCU', 'close': 'CU',
         'extreme-close': 'ECU', 'over-shoulder': 'OTS', 'two-shot': '2S', 'insert': 'INS'}
RANK = {k: i for i, k in enumerate(SIZES)}
CUT_SIZES = SIZES[2:]                    # the sizes set by where the frame cuts the body

# headroom (the gap over the head top, a share of the frame's short side; negative: the head top is cut), and where
# the eyes sit (a share of the frame's height from the top), by size
HEADROOM = {'wide': (0.12, 0.62), 'full': (0.035, 0.14), 'medium-wide': (0.04, 0.15), 'medium': (0.03, 0.13),
            'medium-close': (-0.03, 0.10), 'close': (-0.12, 0.06), 'extreme-close': (-9.0, -0.04)}
EYES = {'medium-wide': (0.22, 0.42), 'medium': (0.22, 0.42), 'medium-close': (0.22, 0.43), 'close': (0.22, 0.45),
        'extreme-close': (0.30, 0.52)}
EYE_AIM = 1 / 3                          # the eyes on the upper third, where the headroom lets them
OTS_FACE = 0.19                          # over the shoulder, the far face sits this far off centre, away from the near one
VERTICAL = {'extreme-close': (.75, 0.0), 'close': (1.3, 0.0), 'medium-close': (1.6, 1.0), 'medium': (2.0, 1.3),
            'medium-wide': (2.6, 1.7)}        # in a tall frame a size's width: head widths, or shoulder spans if wider
ECU_EYES = 0.38                          # an extreme close-up puts the eyes a little lower, the brows under the top
LEAD = {'wide': 0.12, 'full': 0.14, 'medium-wide': 0.16, 'medium': 0.167, 'medium-close': 0.16, 'close': 0.12,
        'extreme-close': 0.07}           # how far off centre the face sits, away from where the person looks
TOL = dict(
    joint=0.12,          # the bottom edge stays this many head heights clear of every joint line
    lead=1.2,            # room in front of a face over room behind it, at least (a person looking sideways)
    lead_max=0.84,       # ... and the face no further than this share of the frame width from its back edge
    centre=0.12,         # a face looking at the lens sits this close to the frame's middle (share of the width)
    balance=0.06,        # a two-shot's middle within this share of the width from the frame's middle
    margins=1.7,         # ... and its outer margins within this ratio of each other
    eyeline=0.08,        # a shot and its reverse put the eyes at heights this close (share of the frame height)
    match=1.15,          # ... and the faces at sizes within this ratio
    jump=1.2,            # a cut to the same person changes the face's size by at least this ratio (and a size step)
    angle=30.0,          # ... or the camera's angle by at least this many degrees
    looking=0.3,         # a person looks sideways when the gaze's sideways part is at least this (cos of the yaw)
    shoulder=(0.12, 0.42),   # over the shoulder: the share of the frame's width the near head takes
    cover=0.12,          # ... and it covers at most this share of the far face's width
)


# ---------------------------------------------------------------------------------------------- the subjects
class Subject:
    """One person (or a thing) as a frame sees it: anchors in the film's own space, before the camera. y values:
    top (the head with its hair or hat), eyes, mouth, chin, neck, shoulders, chest, waist, hem, hips, knees, ankles,
    feet; x the face's centre (the eyes and mouth, which slide round the head as it turns), hx the head's own
    centre, head_w the head's width with its hair, face_hw half the width of the features, head its height (top
    to chin), body_w the shoulders' span, box the whole body, gaze the sideways part of where the face looks on the screen (+1 to the right, -1
    to the left, 0 at the lens)."""

    def __init__(self, name, a, x, head_w, box, gaze=0.0, view=0.0, kind='person', hx=None, face_hw=None, body_w=None):
        self.name, self.a, self.x, self.head_w, self.box = name, dict(a), float(x), float(head_w), tuple(box)
        self.gaze, self.view, self.kind = float(gaze), float(view), kind
        self.hx = self.x if hx is None else float(hx)
        self.face_hw = .35 * self.head_w if face_hw is None else float(face_hw)
        self.body_w = 1.6 * self.head_w if body_w is None else float(body_w)
        self.head = self.a['chin'] - self.a['top'] if kind == 'person' else self.box[3] - self.box[1]

    def __repr__(self):
        return f'Subject({self.name!r}, {self.kind}, x={self.x:.0f}, head={self.head:.0f}, gaze={self.gaze:+.2f})'

    def joints(self):
        """the joint lines a frame edge must not run along: {name: y}"""
        return {k: self.a[k] for k in ('chin', 'neck', 'waist', 'hem', 'knees', 'ankles') if k in self.a}

    def face(self):
        """the face's box (x0, y0, x1, y1): the features' width, from the brows to the chin"""
        a, hw = self.a, self.face_hw
        return (self.x - hw, a['eyes'] - 0.3 * self.head, self.x + hw, a['chin'])

    def head_box(self):
        """the whole head with its hair (x0, y0, x1, y1)"""
        return (self.hx - self.head_w / 2, self.a['top'], self.hx + self.head_w / 2, self.a['chin'])

    def eyes_box(self):
        """the band of the two eyes (x0, y0, x1, y1): what an extreme close-up must hold"""
        a, hw = self.a, self.face_hw
        return (self.x - .8 * hw, a['eyes'] - .1 * self.head, self.x + .8 * hw, a['eyes'] + .1 * self.head)

    def centred_in(self, left, width):
        """is the person's middle (the face's x) inside a frame's width? (a body only crossing its side does not count)"""
        return left <= self.x <= left + width

    def moved(self, dx=0.0, dy=0.0, k=1.0, gaze=None, name=None):
        """the same subject shifted by (dx, dy) and scaled by k about its feet (a copy; for tests and planning)"""
        fx, fy = self.x, self.a.get('feet', self.box[3])
        f = lambda y: fy + (y - fy) * k + dy
        a = {n: f(v) for n, v in self.a.items()}
        bx = (fx + (self.box[0] - fx) * k + dx, f(self.box[1]), fx + (self.box[2] - fx) * k + dx, f(self.box[3]))
        s = Subject(name or self.name, a, fx + (self.x - fx) * k + dx, self.head_w * k, bx,
                    self.gaze if gaze is None else gaze, self.view, self.kind, fx + (self.hx - fx) * k + dx,
                    self.face_hw * k, self.body_w * k)
        return s


def anchors(rig):
    """the anchors of a solved figure.Rig as {name: y} plus 'x' (the face), 'hx' (the head), 'head_w' and
    'face_hw', in the rig's screen
    space, read from the build's numbers (nothing is drawn): the head top with its hair (or hat), eyes, mouth,
    chin, neck, shoulders, chest, waist, hem (where the top ends), hips, knees, ankles, feet"""
    st, B, k = rig.st, rig.st['build'], rig.k
    Fc = st['face']
    hx, hy = rig.screen('headC')
    rx, ry = B['headRx'] * k, B['headRy'] * k
    fy = rig.p.get('nod', 0) / 90 * .45
    top, _, _ = F.crown_top(rig, (hx, hy))
    hs = Fc.get('hair', '')
    vol = Fc.get('volume', 1.1)
    if hs in ('afro', 'curly'):                    # the scalloped edge stands a little past the mass
        top -= ry * .92 * (vol * .5 + .5) * (.045 if hs == 'afro' else .07)
    if hs == 'buzz':                               # tight to the skull, but a hair over it
        top = min(top, hy - ry * (.2 + .92 * (Fc.get('volume', .98) * .5 + .5)))
    if Fc.get('quiff', 0) > 0:                     # a lifted lock over the forehead stands above the hair
        top = min(top, hy - ry * (1.16 + .29 * Fc['quiff']))
    hat = F.hat_of(st)
    if hat is not None:
        if hat['kind'] == 'party':                 # a cone on the crown with a pompom on its tip
            ht = top + ry * F.PARTY_SINK - ry * hat['crown'] - rx * hat.get('pom', 0)
        else:
            yb, w = F.hat_seat(rig, (hx, hy))
            ch = hat['crown'] * ry
            ht = yb - ch - (.15 * w * hat['top'] if hat['kind'] == 'top' else 0.0 if hat['top'] else .03 * ch)
        top = min(top, ht)
    wide = rx * max(1.0, vol if hs not in ('buzz', 'bald') else 1.0)
    shy = (rig.screen('shR')[1] + rig.screen('shL')[1]) / 2
    shY = rig.hipC[2] - B['torso']
    waist = rig.proj(F.trunk_pt(rig, (0, 0, F.lerp(shY, rig.hipC[2], st.get('waist', .6)))))[1]
    hem = F.hem_line(rig)[0][1]
    mid = lambda n: (rig.screen(n + 'R')[1] + rig.screen(n + 'L')[1]) / 2
    feet = max(rig.screen(n)[1] for n in ('heelR', 'heelL', 'toeR', 'toeL'))
    a = dict(top=top, eyes=hy + ry * (Fc['eyeY'] + fy), mouth=hy + ry * (Fc['mouthY'] + fy), chin=hy + ry,
             neck=rig.screen('neckB')[1], shoulders=shy, chest=F.lerp(shy, waist, .5), waist=waist, hem=hem,
             hips=mid('hip'), knees=mid('knee'), ankles=mid('ankle'), feet=feet)
    th = math.radians(rig.p['yaw'] + rig.p.get('turn', 0.0))
    a['x'], a['hx'], a['head_w'] = hx + math.cos(th) * rx * .8, hx, 2 * wide
    a['face_hw'] = rx * (.32 + .5 * abs(math.sin(th)))
    a['body_w'] = 2 * (B['shW'] + .6 * B['wUpper']) * k
    return a


def _body_box(rig, a):
    """the body's box on the screen from the joints and the build's widths"""
    B, k = rig.st['build'], rig.k
    xs = [a['hx'] - a['head_w'] / 2, a['hx'] + a['head_w'] / 2]
    for nm in 'RL':
        for j, r in (('sh', B['wUpper'] * .6), ('elbow', B['wElbow'] * .6), ('wrist', B['wWrist'] * .6),
                     ('hand', B['hand'] * .6), ('hip', B['wThigh'] * .6), ('knee', B['wKnee'] * .6),
                     ('heel', B['shoeH']), ('toe', B['shoeH'])):
            x = rig.screen(j + nm)[0]
            xs += [x - r * k, x + r * k]
    half = max(max(r[1], r[2]) for r in rig.st['torso']) * k
    cx = rig.screen('neckB')[0]
    xs += [cx - half, cx + half]
    return (min(xs), a['top'], max(xs), a['feet'])


def person(rig, name='person', view=0.0, gaze=None):
    """a Subject from a solved figure.Rig (what figure.person returns, or a together result's 'a' and 'b'); the
    gaze comes from the face's yaw (the body's yaw plus the head's turn) unless given"""
    a = anchors(rig)
    box = _body_box(rig, a)
    x, hx, hw, fhw, bw = a.pop('x'), a.pop('hx'), a.pop('head_w'), a.pop('face_hw'), a.pop('body_w')
    if gaze is None:
        gaze = math.cos(math.radians(rig.p['yaw'] + rig.p.get('turn', 0.0)))
    return Subject(name, a, x, hw, box, gaze, view, 'person', hx, fhw, bw)


def pair(res, names=None):
    """the two people of a together result (TG.play(None, ...) or TG.solve) as two Subjects, a then b; their view
    is the together camera's angle (for the 30-degree rule)"""
    sc = res['scene'] if isinstance(res, dict) else res
    names = names or (sc.A.name, sc.B.name)
    return (person(sc.A.rig, names[0], sc.view), person(sc.B.rig, names[1], sc.view))


def thing(box, name='thing'):
    """a Subject for an insert: a thing's box (x0, y0, x1, y1) on the screen, before the camera"""
    x0, y0, x1, y1 = box
    a = dict(top=y0, feet=y1)
    return Subject(name, a, (x0 + x1) / 2, x1 - x0, box, 0.0, 0.0, 'thing')


# ---------------------------------------------------------------------------------------------- a framed shot
class Framed(tuple):
    """A shot: (zoom, x, y) for Camera.key / Camera.cut, carrying what the frame was made of (kind, subjects, the
    person it is on, the screen size, the camera's angle) so report() can check it"""

    def __new__(cls, z, x, y, kind, subjects, on=None, W=None, H=None, view=0.0, size=None, cross=False, label=''):
        self = super().__new__(cls, (float(z), float(x), float(y)))
        self.kind, self.subjects, self.on = kind, tuple(subjects), on
        self.W, self.H = W or C.W, H or C.H
        self.view, self.size, self.cross, self.label = float(view), size, cross, label
        return self

    @property
    def zoom(self):
        """the camera's zoom"""
        return self[0]

    def rect(self):
        """the frame in the film's space: (left, top, width, height)"""
        z, x, y = self
        fw, fh = self.W / z, self.H / z
        return x - fw / 2, y - fh / 2, fw, fh

    def short(self):
        """the frame's short side in the film's space (the height in 16:9, the width in 9:16)"""
        _, _, fw, fh = self.rect()
        return min(fw, fh)

    def subject(self, name=None):
        """the subject called `name` (default: the one the shot is on)"""
        name = name or self.on
        for s in self.subjects:
            if s.name == name:
                return s
        return self.subjects[0]

    def to_screen(self, x, y):
        """a point of the film's space on the screen under this framing"""
        z, cx, cy = self
        return (self.W / 2 + (x - cx) * z, self.H / 2 + (y - cy) * z)

    def with_(self, z=None, x=None, y=None, **kw):
        """a copy with some numbers changed (for tests and for a planned move)"""
        d = dict(kind=self.kind, subjects=self.subjects, on=self.on, W=self.W, H=self.H, view=self.view,
                 size=self.size, cross=self.cross, label=self.label)
        d.update(kw)
        return Framed(self[0] if z is None else z, self[1] if x is None else x, self[2] if y is None else y, **d)


def _subs(subjects):
    if isinstance(subjects, Subject):
        return (subjects,)
    if isinstance(subjects, tuple) and len(subjects) == 4 and all(isinstance(v, (int, float)) for v in subjects):
        return (thing(subjects),)
    return tuple(subjects)


def _cut_target(s, size):
    """where a size's bottom edge falls on a person (y), defined on the body"""
    a, hh = s.a, s.head
    cu = max(a['chin'] + .35 * hh, a['shoulders'] + .2 * hh)
    if size == 'close':
        return cu
    if size == 'medium-close':
        return max(F.lerp(a['shoulders'], a['waist'], .5), cu + .35 * hh)
    if size == 'medium':
        return F.lerp(max(a['waist'], a['hem']), a['hips'], .45)
    if size == 'medium-wide':
        return F.lerp(a['hips'], a['knees'], .6)
    raise ValueError(size)


def _short_target(s, size):
    """the frame's short side a size wants for this person (the frame height of the size in 16:9)"""
    a, hh = s.a, s.head
    if size == 'extreme-close':                   # the brows to under the mouth: the chin stays out
        return (a['chin'] - (TOL['joint'] + .04) * hh - a['eyes']) / (1 - ECU_EYES)
    cut, eyes, top = _cut_target(s, size), a['eyes'], a['top']
    lo, hi = HEADROOM[size]
    e = EYE_AIM
    fh = (cut - eyes) / (1 - e)
    h = (top - (cut - fh)) / fh
    if h < lo:                                    # the eyes lower, until the head clears the top by `lo`
        fh = (cut - top) / (1 - lo)
    elif h > hi:
        fh = (cut - top) / (1 - hi)
    return fh


def _target_fh(s, size, aspect):
    """the frame height a size wants on person s for a screen of this aspect (W / H): wide and full by the body's
    height; the closer sizes by where they cut the body (16:9), or in a tall frame by the width the face or the
    shoulders fill (VERTICAL)"""
    a = s.a
    body = a['feet'] - a['top']
    if size == 'wide':
        return body / .40
    if size == 'full':
        return body / .84
    if aspect >= 1:
        return _short_target(s, size)
    kw, ks = VERTICAL[size]
    return max(kw * s.head_w, ks * s.body_w) / aspect


def _class_of(s, fh, aspect):
    """the size a frame of height fh reads as on person s: the one whose own frame height is nearest"""
    return min(SIZES[1:], key=lambda z: abs(math.log(fh / _target_fh(s, z, aspect)))) \
        if fh < _target_fh(s, 'full', aspect) * 1.25 else 'wide'


def _unit(size, fw, fh):
    """what headroom is measured in: the frame's height for wide and full, its short side for the closer sizes"""
    return fh if size in ('wide', 'full') else min(fw, fh)


def _place_y(s, size, fh, fw):
    """the frame's top for a person at this size and frame size: the eyes on the third, held inside the size's
    headroom and eye bands"""
    a = s.a
    u = _unit(size, fw, fh)
    if size == 'wide':
        return a['feet'] - .84 * fh
    if size == 'full':
        body = a['feet'] - a['top']
        room = (fh - body) / 2
        return a['top'] - min(max(room * .8, HEADROOM['full'][0] * u * 1.3), HEADROOM['full'][1] * u * .85)
    lo, hi = HEADROOM[size]
    elo, ehi = EYES[size]
    aim = ECU_EYES if size == 'extreme-close' else EYE_AIM
    top = a['eyes'] - aim * fh
    h = (a['top'] - top) / u
    if h < lo:
        top = a['top'] - lo * u
    elif h > hi:
        top = a['top'] - hi * u
    e = (a['eyes'] - top) / fh
    e = C.clamp(e, elo, ehi)
    return a['eyes'] - e * fh


def _clear(subs, top, fh, short, size, focus=None, span=(-1e9, 2e9)):
    """move the frame's top a little, and failing that change its height a little (keeping the focus person's eyes
    and headroom inside the size's bands), so its bottom edge runs along no joint line of any person it cuts (whose
    middle is inside span = (left, width)); returns (top, fh), the old ones when nothing near clears"""
    aspect = span[1] / fh if span[1] < 1e8 else 1.0

    def bad(tp, f):
        b = tp + f
        n = 0.0
        cx = span[0] + span[1] / 2
        sp = (cx - f * aspect / 2, f * aspect) if span[1] < 1e8 else span
        for s in subs:
            if s.kind != 'person' or not (s.a['top'] < b < s.a['feet']) or not s.centred_in(*sp):
                continue
            for j in s.joints().values():
                d = abs(b - j) / (TOL['joint'] * s.head)
                if d < 1:
                    n += 1 - d
        return n

    def fits(tp, f):
        if focus is None:
            return True
        eb = EYES.get(size)
        if eb and not eb[0] - 1e-9 <= (focus.a['eyes'] - tp) / f <= eb[1] + 1e-9:
            return False
        if size in HEADROOM:
            lo, hi = HEADROOM[size]
            if not lo - 1e-9 <= (focus.a['top'] - tp) / _unit(size, f * aspect, f) <= hi + 1e-9:
                return False
        return True

    if bad(top, fh) == 0:
        return top, fh
    best, cost = (top, fh), bad(top, fh)
    e0 = (focus.a['eyes'] - top) / fh if focus is not None else None
    for kf in (1.0, .98, 1.02, .96, 1.04, .94, 1.06, .92, 1.08, .9, 1.1):
        f = fh * kf
        tp0 = focus.a['eyes'] - e0 * f if focus is not None else top
        for i in range(0, 81):
            for sgn in ((1,) if i == 0 else (1, -1)):
                tp = tp0 + sgn * i * f * .0025
                if not fits(tp, f):
                    continue
                c = bad(tp, f)
                if c < cost - 1e-9:
                    best, cost = (tp, f), c
                if c == 0:
                    return tp, f
    return best


def _fit(z, x, y, W, H, bounds):
    """the framing moved and zoomed just enough to stay inside the drawn place `bounds` (x0, y0, x1, y1)"""
    if bounds is None:
        return z, x, y
    bx0, by0, bx1, by1 = bounds
    z = max(z, W / (bx1 - bx0), H / (by1 - by0))
    hw, hh = W / 2 / z, H / 2 / z
    return z, C.clamp(x, bx0 + hw, bx1 - hw), C.clamp(y, by0 + hh, by1 - hh)


def shot(kind, subjects, W=None, H=None, bounds=None, on=None, size=None, view=None, cross=False, label='',
         lead=None, zoom_k=1.0, zoom=None):
    """The camera for a shot of `kind` (one of KINDS) on `subjects` (Subjects, a pair from pair(), or a thing's box
    for an insert), for a W x H screen (default the film's). Returns a Framed (zoom, x, y): CAM.cut(t, *f).
    on       the person the shot is on (default the first; over-shoulder: the far one, default the second)
    size     the size of a two-shot (default 'medium-wide') or of an over-shoulder (default 'medium-close')
    bounds   the drawn place (x0, y0, x1, y1): the frame stays inside it, zoom at least 1 (default: the screen)
    view     the camera's angle in degrees, for the 30-degree rule (default: the subjects' together view)
    cross    True for a shot that crosses the 180-degree line on purpose (the camera seen moving across)
    lead     how far off centre the face sits (share of the width), to override the size's LEAD
    zoom_k   the size's zoom times this (a push in between two sizes)
    zoom     keep this zoom and compose the rest (a reverse shot that matches its shot: zoom=other.zoom)"""
    W, H = W or C.W, H or C.H
    subs = _subs(subjects)
    if bounds is None:
        bounds = (0.0, 0.0, float(W), float(H))
    elif bounds is False:
        bounds = None
    aspect = W / H
    people = [s for s in subs if s.kind == 'person']
    vw = view if view is not None else (people[0].view if people else 0.0)
    if kind == 'insert':
        s = subs[0]
        x0, y0, x1, y1 = s.box
        fw = max((x1 - x0) / .62, (y1 - y0) / .62 * aspect)
        z, x, y = W / fw, (x0 + x1) / 2, (y0 + y1) / 2
        z, x, y = _fit(z * zoom_k, x, y, W, H, bounds)
        return Framed(z, x, y, kind, subs, s.name, W, H, vw, None, cross, label)
    if kind in SIZES:
        s = next((p for p in people if p.name == on), people[0]) if on else people[0]
        z, x, y = _single(s, kind, W, H, lead, zoom_k, subs, H / zoom if zoom else None)
        z, x, y = _fit(z, x, y, W, H, bounds)
        return Framed(z, x, y, kind, subs, s.name, W, H, vw, kind, cross, label)
    if kind == 'two-shot':
        size = size or 'medium-wide'
        z, x, y, size = _two(people[0], people[1], size, W, H, zoom_k)
        z, x, y = _fit(z, x, y, W, H, bounds)
        return Framed(z, x, y, kind, subs, people[0].name, W, H, vw, size, cross, label)
    if kind == 'over-shoulder':
        size = size or 'medium-close'
        far = next((p for p in people if p.name == on), people[1]) if on else people[1]
        near = next(p for p in people if p is not far)
        z, x, y, size = _over(near, far, size, W, H, zoom_k, H / zoom if zoom else None)
        z, x, y = _fit(z, x, y, W, H, bounds)
        return Framed(z, x, y, kind, subs, far.name, W, H, vw, size, cross, label)
    raise ValueError(f'kind {kind!r}: one of {", ".join(KINDS)}')


def _single(s, kind, W, H, lead, zoom_k, subs, fix=None):
    """(zoom, x, y) of a one-person shot (fix: a frame height to keep)"""
    aspect = W / H
    fh = fix if fix else _target_fh(s, kind, aspect) / zoom_k
    fw = fh * aspect
    u = 0.5 - (LEAD[kind] if lead is None else lead) * _side(s.gaze)
    x = s.x + (0.5 - u) * fw
    if kind in ('wide', 'full', 'medium-wide'):        # the whole body stays in: give up lead room before a hand
        x0, _, x1, _ = s.box
        m = .04 * fw
        x = C.clamp(x, x1 + m - fw / 2, x0 - m + fw / 2) if (x1 - x0) + 2 * m < fw else (x0 + x1) / 2
    top = _place_y(s, kind, fh, fw)
    if kind not in ('wide', 'full') and not fix:
        f0 = fh
        top, fh = _clear(subs, top, fh, min(fw, fh), kind, s, (x - fw / 2, fw))
        fw = fh * aspect
        x = s.x + (x - s.x) * fh / f0                   # the face keeps its place across the width
    return W / fw, x, top + fh / 2


def _side(g):
    """how much lead room a gaze earns: 0 looking at the lens, 1 when it looks well to the side"""
    return math.copysign(C.clamp((abs(g) - .2) / .45), g)


def _two(a, b, size, W, H, zoom_k):
    """(zoom, x, y, size read) of a two-shot: both people to `size`, the pair centred, both inside with even
    margins (a frame too narrow for the pair widens, and is then composed as the size it reads as)"""
    aspect = W / H
    lo_box = min(a.box[0], b.box[0])
    hi_box = max(a.box[2], b.box[2])
    fh = max(_target_fh(p, size, aspect) for p in (a, b)) / zoom_k
    fw = fh * aspect
    need = (hi_box - lo_box) / (1 - 2 * .09)
    if fw < need:
        fw = need
        fh = fw / aspect
    lead_p = a if a.a['top'] < b.a['top'] else b
    size = _class_of(lead_p, fh, aspect)
    x = (lo_box + hi_box) / 2
    top = _place_y(lead_p, size, fh, fw)
    if size in CUT_SIZES:
        t2, f2 = _clear((a, b), top, fh, min(fw, fh), size, lead_p, (x - fw / 2, fw))
        if f2 * aspect >= need:
            top, fh, fw = t2, f2, f2 * aspect
    return W / fw, x, top + fh / 2, size


def _over(near, far, size, W, H, zoom_k, fix=None):
    """(zoom, x, y, size read) of an over-the-shoulder shot onto `far`: its face on the third away from `near`, the
    near head and shoulder at the frame's edge (the frame widens, up to 1.6 times, to take them in; fix: a frame
    height to keep, to match a reverse shot)"""
    aspect = W / H
    fh = _target_fh(far, size, aspect) / zoom_k
    side = 1 if far.x > near.x else -1                # the far face sits on this side of the frame
    hb = near.head_box()
    best = None
    for i in range(0, 49):
        f = fix if fix else fh * (1 + i * .0125)
        fw = f * aspect
        u = .5 + side * OTS_FACE
        x = far.x + (.5 - u) * fw
        sz = _class_of(far, f, aspect)
        top = _place_y(far, sz, f, fw)
        wide, seen = _near_head(hb, (x - fw / 2, top, fw, f))
        score = min(wide / (TOL['shoulder'][0] + .1), seen / .5)
        if best is None or score > best[0] + 1e-9:
            best = (score, f, x, top, sz)
        if score >= 1 or fix:
            break
    _, f, x, top, sz = best
    fw = f * aspect
    f0 = f
    top = _lift(far, hb, sz, top, f, x - fw / 2, fw)
    top, f = _clear((far,), top, f, min(fw, f), sz, far, (x - fw / 2, fw))
    if fix:
        f = f0
    x = far.x + (x - far.x) * f / f0
    return W / (f * aspect), x, top + f / 2, sz


def _lift(far, hb, size, top, f, left, fw, want=.36):
    """a frame's top raised, inside the far person's headroom and eye bands, until `want` of a taller near head is
    in (over the shoulder of someone taller, whose head the frame's top would otherwise cut away)"""
    if _near_head(hb, (left, top, fw, f))[1] >= want:
        return top
    u = _unit(size, fw, f)
    hi = HEADROOM.get(size, (0.0, 1.0))[1] - .01
    ehi = EYES.get(size, (0.0, 1.0))[1] - .01
    tp = top
    while (far.a['top'] - (tp - .004 * f)) / u <= hi and (far.a['eyes'] - (tp - .004 * f)) / f <= ehi:
        tp -= .004 * f
        if _near_head(hb, (left, tp, fw, f))[1] >= want:
            break
    return tp


def _near_head(hb, rect):
    """how a near head sits in a frame (left, top, w, h): (the share of the frame's width it takes, the share of
    the head inside)"""
    left, top, fw, fh = rect
    x0, y0, x1, y1 = hb
    w_in = max(0.0, min(x1, left + fw) - max(x0, left))
    h_in = max(0.0, min(y1, top + fh) - max(y0, top))
    return w_in / fw, w_in * h_in / max((x1 - x0) * (y1 - y0), 1e-9)


def over_view(W=None, H=None):
    """the together camera angle (degrees) that brings two people talking close enough on the screen for an
    over-the-shoulder shot: 45 in a wide frame, steeper (62) in a tall one, whose width is short. Pass -over_view()
    to shoot over a's shoulder onto b, +over_view() over b's onto a"""
    W, H = W or C.W, H or C.H
    return 45.0 if W >= H else 62.0


def move(a, b):
    """a camera move inside one shot, from the framing a to the framing b (a push in, a pull back): report() checks
    both ends, the cut into the shot on a and the cut out of it on b"""
    return (a, b)


# ---------------------------------------------------------------------------------------------- measuring a frame
def measure(fr, s=None):
    """what a framing does to one person (default the one it is on), in numbers: eyes (share of the height from
    the top), headroom (share of the short side), u (the face across the width), front/back (room before and behind
    the face, in widths), size (the size class it reads as), scale (head height over the short side), cut (the
    nearest joint line to the bottom edge and how far, in head heights), visible (share of the face inside)"""
    s = s or fr.subject()
    left, top, fw, fh = fr.rect()
    short = min(fw, fh)
    out = dict(name=s.name, kind=s.kind)
    if s.kind != 'person':
        x0, y0, x1, y1 = s.box
        out.update(fill=max((x1 - x0) / fw, (y1 - y0) / fh), u=((x0 + x1) / 2 - left) / fw, visible=_vis(s.box, fr))
        return out
    a = s.a
    out['size'] = classify(s, fr)
    out['eyes'] = (a['eyes'] - top) / fh
    out['headroom'] = (a['top'] - top) / _unit(fr.kind if fr.kind in SIZES else out['size'], fw, fh)
    out['u'] = (s.x - left) / fw
    out['scale'] = s.head / short
    g = _side(s.gaze)
    out['gaze'] = s.gaze
    front = (left + fw - s.x) if g > 0 else (s.x - left)
    back = fw - front
    out['front'], out['back'] = front / fw, back / fw
    bottom = top + fh
    js = s.joints()
    near = min(js.items(), key=lambda kv: abs(kv[1] - bottom))
    out['cut'] = (near[0], (bottom - near[1]) / s.head) if a['top'] < bottom < a['feet'] else (None, 9.0)
    out['visible'] = _vis(s.face(), fr)
    return out


def _vis(box, fr):
    """the share of a box (x0, y0, x1, y1) inside the frame"""
    left, top, fw, fh = fr.rect()
    x0, y0, x1, y1 = box
    a = max(1e-9, (x1 - x0) * (y1 - y0))
    return max(0.0, min(x1, left + fw) - max(x0, left)) * max(0.0, min(y1, top + fh) - max(y0, top)) / a


def classify(s, fr):
    """the size a frame reads as on person s: wide or full when the whole body is in (by the share of the height
    it takes), else the size whose own frame for this screen shape is nearest"""
    left, top, fw, fh = fr.rect()
    a = s.a
    if top + fh >= a['feet'] - .02 * s.head and top <= a['top'] + .02 * s.head:
        return 'full' if (a['feet'] - a['top']) / fh >= .62 else 'wide'
    return min(CUT_SIZES, key=lambda z: abs(math.log(fh / _target_fh(s, z, fw / fh))))


# ---------------------------------------------------------------------------------------------- the report
def _ends(item):
    return (item[0], item[1]) if isinstance(item, tuple) and len(item) == 2 and isinstance(item[0], Framed) else (item, item)


def _compose(fr, i, tag=''):
    """the composition rules of one framing: [(rule, text)]"""
    out = []
    say = lambda rule, msg: out.append((rule, f'shot {i + 1}{tag} ({fr.label or fr.kind}): {msg}'))
    left, top, fw, fh = fr.rect()
    short = min(fw, fh)
    if fr.kind == 'insert':
        m = measure(fr)
        if m['visible'] < .98:
            say('frame', f'the thing is cut by the frame ({m["visible"]:.0%} inside)')
        if not .35 <= m['fill'] <= .9:
            say('size', f'the thing fills {m["fill"]:.0%} of the frame: an insert fills 35 to 90 %')
        return out
    focus = fr.subject()
    people = [s for s in fr.subjects if s.kind == 'person']
    shown = [focus] if fr.kind != 'two-shot' else [p for p in people[:2]]
    lead_p = min(shown, key=lambda p: p.a['top'])
    size = classify(lead_p, fr) if fr.kind in ('two-shot', 'over-shoulder') else fr.kind
    for s in shown:
        m = measure(fr, s)
        who = s.name
        if size == 'extreme-close' and _vis(s.eyes_box(), fr) < .97:
            say('face', f"{who}'s eyes are cut by the frame ({_vis(s.eyes_box(), fr):.0%} inside)")
        elif size != 'extreme-close' and m['visible'] < .97:
            say('face', f"{who}'s face is cut by the frame ({m['visible']:.0%} inside)")
        if size in HEADROOM and s is min(shown, key=lambda p: p.a['top']):
            lo, hi = HEADROOM[size]
            if not lo - 1e-6 <= m['headroom'] <= hi + 1e-6:
                say('headroom', f"headroom over {who} is {m['headroom']:+.2f} of the frame; a {size} wants "
                                f'{lo:+.2f} to {hi:+.2f}')
        tallest = s is min(shown, key=lambda p: p.a['top'])
        if size in EYES and tallest:
            lo, hi = EYES[size]
            if not lo - 1e-6 <= m['eyes'] <= hi + 1e-6:
                say('eyes', f"{who}'s eyes sit at {m['eyes']:.2f} of the height; on the upper third means "
                            f'{lo:.2f} to {hi:.2f}')
        elif size in EYES and m['eyes'] > .5:
            say('eyes', f"{who}'s eyes sit at {m['eyes']:.2f} of the height: below the middle of a two-shot")
        if (fr.kind in SIZES and fr.kind != 'wide') or fr.kind == 'over-shoulder':
            g = _side(s.gaze)
            if abs(s.gaze) >= TOL['looking'] and abs(g) > .3 and size != 'extreme-close':
                if m['front'] < TOL['lead'] * m['back'] - 1e-6 or m['back'] < 1 - TOL['lead_max'] - 1e-6:
                    say('lead', f"{who} looks {'right' if g > 0 else 'left'} with {m['front']:.2f} of the width in "
                                f"front and {m['back']:.2f} behind: lead room goes where a person looks")
            elif abs(s.gaze) < TOL['looking'] and size != 'extreme-close' and abs(m['u'] - .5) > TOL['centre']:
                say('lead', f"{who} looks at the lens from {m['u']:.2f} across: centre a face that looks out")
        kind_m = m['size']
        if fr.kind in SIZES and kind_m != fr.kind:
            say('size', f'framed as {fr.kind} but reads as {kind_m} on {who}')
    bottom = top + fh
    for s in people:
        if not s.centred_in(left, fw) or not (s.a['top'] < bottom < s.a['feet']):
            continue
        if fr.kind == 'over-shoulder' and s is not focus:
            continue                                 # the near person is a shape at the edge, cut anywhere
        for jn, jy in s.joints().items():
            d = abs(bottom - jy) / s.head
            if d < TOL['joint'] - 1e-6:
                say('joint', f"the bottom edge runs {d:.2f} head heights from {s.name}'s {jn} line: cut between "
                             f'joints, never on one')
    if fr.kind == 'two-shot':
        a, b = people[0], people[1]
        mid = (min(a.box[0], b.box[0]) + max(a.box[2], b.box[2])) / 2
        off = (mid - (left + fw / 2)) / fw
        ml = (min(a.box[0], b.box[0]) - left) / fw
        mr = (left + fw - max(a.box[2], b.box[2])) / fw
        if abs(off) > TOL['balance'] or min(ml, mr) <= 0 or max(ml, mr) / max(min(ml, mr), 1e-6) > TOL['margins']:
            say('balance', f'the pair sits {off:+.2f} of the width off centre, margins {ml:.2f} | {mr:.2f}: a '
                           f'two-shot balances its two people')
    if fr.kind == 'over-shoulder':
        near = next(p for p in people if p is not focus)
        n0, _, n1, _ = near.head_box()
        vis, seen = _near_head(near.head_box(), (left, top, fw, fh))
        lo, hi = TOL['shoulder']
        f0, _, f1, _ = focus.face()
        cov = max(0.0, min(n1, f1) - max(n0, f0)) / max(f1 - f0, 1e-6)
        if not lo <= vis <= hi or seen < .3:
            say('shoulder', f"{near.name}'s head takes {vis:.2f} of the width ({seen:.0%} of it inside): over "
                            f'the shoulder wants {lo:.2f} to {hi:.2f} at the edge, and a third of the head in')
        if cov > TOL['cover']:
            say('shoulder', f"{near.name}'s head covers {cov:.0%} of {focus.name}'s face")
    return out


def _seen(fr):
    """the people a framing shows (their face at least half in): {name: Subject}"""
    return {s.name: s for s in fr.subjects if s.kind == 'person' and _vis(s.face(), fr) >= .5}


def findings(shots):
    """every finding of report() as (rule, text)"""
    out = []
    ends = [_ends(it) for it in shots]
    for i, (a, b) in enumerate(ends):
        out += _compose(a, i, ' start' if a is not b else '')
        if a is not b:
            out += _compose(b, i, ' end')
    # the 180-degree line: each person keeps the side they look to, and a pair keeps its order
    side, order, crossed = {}, {}, False
    for i, (a, b) in enumerate(ends):
        crossed = crossed or a.cross
        for fr in ((a, b) if a is not b else (a,)):
            seen = _seen(fr)
            if crossed:
                side.clear(); order.clear(); crossed = False
            for nm, s in seen.items():
                if abs(s.gaze) >= TOL['looking']:
                    sg = 1 if s.gaze > 0 else -1
                    if nm in side and side[nm][0] != sg:
                        out.append(('line', f'shot {i + 1} ({fr.label or fr.kind}): {nm} looks '
                                            f"{'right' if sg > 0 else 'left'}, but looked "
                                            f"{'right' if side[nm][0] > 0 else 'left'} in shot {side[nm][1] + 1}: the "
                                            f'camera crossed the 180-degree line'))
                    side.setdefault(nm, (sg, i))
            names = sorted(seen)
            for p in range(len(names)):
                for q in range(p + 1, len(names)):
                    key = (names[p], names[q])
                    o = 1 if seen[names[p]].x < seen[names[q]].x else -1
                    if key in order and order[key][0] != o:
                        out.append(('line', f'shot {i + 1} ({fr.label or fr.kind}): {names[p]} and {names[q]} swap '
                                            f'sides of the screen against shot {order[key][1] + 1}'))
                    order.setdefault(key, (o, i))
    # the cuts
    for i in range(1, len(ends)):
        pa, nb = ends[i - 1][1], ends[i][0]
        if pa.kind == 'insert' or nb.kind == 'insert':
            continue
        fa, fb = pa.subject(), nb.subject()
        tag = f'cut {i} > {i + 1} ({pa.label or pa.kind} > {nb.label or nb.kind})'
        ma, mb = measure(pa, fa), measure(nb, fb)
        dview = abs(pa.view - nb.view)
        same = fa.name == fb.name and (pa.kind == 'two-shot') == (nb.kind == 'two-shot')
        if same:
            step = abs(RANK[ma['size']] - RANK[mb['size']])
            ratio = max(ma['scale'], mb['scale']) / max(min(ma['scale'], mb['scale']), 1e-9)
            if (step < 1 or ratio < TOL['jump']) and dview < TOL['angle']:
                out.append(('jump', f'{tag}: the same {fa.name} from {ma["size"]} to {mb["size"]} (sizes x{ratio:.2f}) '
                                    f'and {dview:.0f} degrees round: a jump cut; change a size step or 30 degrees'))
        else:
            single = lambda fr: fr.kind in CUT_SIZES or fr.kind == 'over-shoulder'
            if single(pa) and single(nb) and fb.name not in _seen(pa) or (single(pa) and single(nb) and pa.kind == nb.kind == 'over-shoulder'):
                ga, gb = fa.gaze, fb.gaze
                if abs(ga) >= TOL['looking'] and abs(gb) >= TOL['looking']:
                    if (ga > 0) == (gb > 0):
                        out.append(('eyeline', f'{tag}: {fa.name} and {fb.name} both look '
                                               f"{'right' if ga > 0 else 'left'}: in a shot and its reverse they look at "
                                               f'each other, from opposite sides'))
                    if abs(ma['eyes'] - mb['eyes']) > TOL['eyeline']:
                        out.append(('eyeline', f"{tag}: the eyes sit at {ma['eyes']:.2f} and {mb['eyes']:.2f} of the "
                                               f'height: eye-lines that meet sit at one height'))
                ratio = max(ma['scale'], mb['scale']) / max(min(ma['scale'], mb['scale']), 1e-9)
                if ma['size'] != mb['size'] or ratio > TOL['match']:
                    out.append(('match', f'{tag}: {fa.name} at {ma["size"]} and {fb.name} at {mb["size"]} (faces '
                                         f'x{ratio:.2f}): a shot and its reverse match in size'))
    return out


def report(shots, quiet=True):
    """Check a list of framings in the order they are cut (a Framed, or move(a, b) for a push or pull inside a
    shot) against the rules of composition and of the cut. Returns the findings as lines of text (empty: it passes);
    quiet=False prints them and a last line."""
    lines = [t for _, t in findings(shots)]
    if not quiet:
        for ln in lines:
            print('  ' + ln)
        print(f'framing: {len(lines)} finding{"" if len(lines) == 1 else "s"} ({len(shots)} shots)')
    return lines


class _Expect:
    """the framing rules as one entry of a film's EXPECT list (motionkit/expect.py): judged by render --check"""

    def __init__(self, shots):
        self.shots = list(shots)
        self.what = f'framing: {len(self.shots)} shots and their cuts'

    def judge(self, tr=None):
        """None when every shot and cut keeps the rules, else the findings in one line"""
        lines = report(self.shots)
        return None if not lines else '; '.join(lines)


def expect(shots):
    """put the framing rules into a film's --check: EXPECT = [framing.expect([wide, two, ots_b, ots_a, ...])], the
    shots in the order they are cut (a Framed, or move(a, b)); a finding of report() fails the check"""
    return _Expect(shots)


def describe(fr):
    """one short line of what a framing does, for a caption: 'MCU  eyes .33  head +.02  lead 1.9'"""
    if fr.kind == 'insert':
        m = measure(fr)
        return f"{SHORT[fr.kind]}  fills {m['fill']:.0%}"
    m = measure(fr)
    lead = m['front'] / max(m['back'], 1e-6)
    s = f"{SHORT[fr.kind]}  eyes {m['eyes']:.2f}  head {m['headroom']:+.2f}"
    if abs(fr.subject().gaze) >= TOL['looking'] and fr.kind not in ('two-shot', 'extreme-close', 'wide'):
        s += f'  lead {lead:.1f}'
    return s


# ---------------------------------------------------------------------------------------------- the review sheet
SHEET_BRAND = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'framing-reel',
                           'brand.json')
SHEET_PAIR = ('pop-sam', 'pop-iris')
SHEET_TURNS = ((0.0, 1.7, 'a'), (1.9, 3.3, 'b'), (3.5, 4.6, 'a'))
SHEET_VIEW = 40.0                # the singles are shot from this angle, so the face is three-quarter on


def _sheet_plan():
    """the sheet's shots at the current screen size: [(kind, Framed, t, view)]: two people talking on the park
    path, every size on the one who speaks, a two-shot, over the shoulder and an insert of a speaking hand"""
    from . import scenes, together as TG
    sc = scenes.load('park')
    A = sc.layout()
    land = C.W >= C.H
    x, y = A['path'][0] - (120 if land else 40), A['path'][1]
    h = A['person_h']

    def solve(t, view):
        return TG.play(None, 'talk', x, y, h, t, 0.0, *SHEET_PAIR, view, turns=SHEET_TURNS)

    plan = []
    ta, va = 0.75, SHEET_VIEW                        # a speaks, seen three-quarter on; b listens, nearer the lens
    a, b = pair(solve(ta, va))
    for kind in SIZES:
        plan.append((kind, shot(kind, (a, b)), ta, va))
    w2, w2b = pair(solve(ta, 0.0))
    plan.append(('two-shot', shot('two-shot', (w2, w2b)), ta, 0.0))
    tb, vb = 2.45, -over_view()                      # b speaks: over a's shoulder onto b
    oa, ob = pair(solve(tb, vb))
    plan.append(('over-shoulder', shot('over-shoulder', (oa, ob)), tb, vb))
    res = solve(ta, 0.0)                             # an insert: their shoes on the path (in a tall frame, a's)
    feet = [res[n].screen(j + s_) for n in (('a', 'b') if land else ('a',)) for j in ('heel', 'toe') for s_ in 'RL']
    xs, ys = [p_[0] for p_ in feet], [p_[1] for p_ in feet]
    k = res['a'].k
    plan.append(('insert', shot('insert', thing((min(xs) - .3 * k, min(ys) - .9 * k, max(xs) + .3 * k, max(ys) + .15 * k),
                                                'shoes')), ta, 0.0))
    return sc, (x, y, h), plan


def _cell(sc, where, fr, t, view, tw):
    """one framing drawn through the renderer at width tw, with the thirds, the headroom and the eye line drawn
    faintly over it: a (h, w, 4) BGRA array"""
    import types
    import cairo
    import numpy as np
    from . import render, together as TG, style
    from .camera import Camera
    x, y, h = where
    cam = Camera().key(0.0, *fr)

    def draw(ctx, tt):
        sc.back(ctx, t + 3.0, 0.15, crowd=False)
        TG.play(ctx, 'talk', x, y, h, t, 0.0, *SHEET_PAIR, view, turns=SHEET_TURNS)
        sc.front(ctx, t + 3.0, 0.15, crowd=False)
    render._film = types.SimpleNamespace(DUR=10.0, SHOTS=[(0.0, 10.0, draw)], CAM=cam, _dir=os.getcwd())
    s = tw / C.W
    fr_ = render.frame(1.0, s)
    w, hh = fr_.shape[1], fr_.shape[0]
    surf = cairo.ImageSurface.create_for_data(fr_, cairo.FORMAT_ARGB32, w, hh)
    ctx = cairo.Context(surf)
    S = style.CURRENT
    ctx.set_line_width(1.0)
    C.src(ctx, C.alpha(S.paper, .55))
    for i in (1, 2):                                   # the thirds
        ctx.move_to(w * i / 3, 0); ctx.line_to(w * i / 3, hh)
        ctx.move_to(0, hh * i / 3); ctx.line_to(w, hh * i / 3)
    ctx.stroke()
    if fr.kind != 'insert':
        p = fr.subject()
        _, top = fr.to_screen(p.x, p.a['top'])
        _, ey = fr.to_screen(p.x, p.a['eyes'])
        top, ey = top * s, ey * s
        if top > 0:                                    # the headroom: a band from the frame's top to the head
            C.src(ctx, C.alpha(S.accent, .16))
            ctx.rectangle(0, 0, w, top); ctx.fill()
            C.src(ctx, C.alpha(S.accent, .9))
            ctx.move_to(0, top); ctx.line_to(w, top); ctx.stroke()
        C.src(ctx, C.alpha(S.primary, .95))            # the eye line: a tick at each edge
        ctx.set_line_width(2.0)
        for x0, x1 in ((0, w * .06), (w * .94, w)):
            ctx.move_to(x0, ey); ctx.line_to(x1, ey)
        ctx.stroke()
    surf.flush()
    return np.array(fr_)


def _cells(out_dir, tw):
    """render the sheet's cells for the current screen size into out_dir: cell_NN.png and captions.txt"""
    import numpy as np
    from . import style, render
    style.load(SHEET_BRAND)
    sc, where, plan = _sheet_plan()
    os.makedirs(out_dir, exist_ok=True)
    caps = []
    for i, (kind, fr, t, view) in enumerate(plan):
        img = _cell(sc, where, fr, t, view, tw)
        render.save_png(img, os.path.join(out_dir, 'cell_%02d.png' % i))
        bad = report([fr])
        m = measure(fr)
        lead = m['front'] / max(m['back'], 1e-6) if 'front' in m and abs(fr.subject().gaze) >= TOL['looking'] \
            and kind not in ('two-shot', 'extreme-close', 'wide') else None
        nums = [m.get('eyes'), m.get('headroom'), lead, m.get('fill')]
        caps.append('\t'.join([kind] + ['' if v is None else '%.3f' % v for v in nums] + [str(len(bad))]))
    with open(os.path.join(out_dir, 'captions.txt'), 'w') as f:
        f.write('\n'.join(caps))
    return len(plan)


def sheet(path, tw=368, tw_tall=178):
    """the review sheet: the same two people in the park at every shot size, 16:9 (two rows) and 9:16 (one row),
    the thirds, the headroom (amber) and the eye line (red ticks) drawn faintly over each; each size of each shape
    rendered in its own process (the screen size is fixed when Python starts). Returns the path"""
    import tempfile
    import cairo
    tmp = tempfile.mkdtemp(prefix='framing-')
    for size, w in (('1920x1080', tw), ('1080x1920', tw_tall)):
        env = dict(os.environ, MK_SIZE=size)
        code = f'from motionkit import framing; framing._cells({os.path.join(tmp, size)!r}, {w})'
        r = subprocess.run([sys.executable, '-c', code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           env=env, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr[-2000:])
    pad, lab, top = 12, 42, 64
    th, th2 = int(tw * 9 / 16), int(tw_tall * 16 / 9)
    W_ = max(5 * (tw + pad), 10 * (tw_tall + pad)) + pad
    H_ = top + 2 * (th + lab + pad) + 30 + th2 + lab + pad
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    C.RS = 1.0
    ink, dim = (0.94, 0.94, 0.94, 1), (0.62, 0.64, 0.68, 1)
    C.text(ctx, 'FRAMING: every shot size from the people\'s own numbers', pad, 34, 24, ink, 'display', 'l')
    C.text(ctx, 'thirds (white), headroom (amber band down to the head), eye line (red ticks)  |  16:9 above, 9:16 below',
           pad, 56, 14, dim, 'mono', 'l')

    def block(size, w, h, cols, y0):
        d = os.path.join(tmp, size)
        caps = open(os.path.join(d, 'captions.txt')).read().splitlines()
        for i, cap in enumerate(caps):
            kind, e, hr, ld, fill, nbad = cap.split('\t')
            x, y = pad + (i % cols) * (w + pad), y0 + (i // cols) * (h + lab + pad)
            img = cairo.ImageSurface.create_from_png(os.path.join(d, 'cell_%02d.png' % i))
            ctx.save(); ctx.translate(x, y); ctx.scale(w / img.get_width(), h / img.get_height())
            ctx.set_source_surface(img, 0, 0); ctx.paint(); ctx.restore()
            small = w < 300
            f2 = lambda v, sg=False: (('%+.2f' if sg else '%.2f') % float(v)).replace('0.', '.') if small else \
                (('%+.2f' if sg else '%.2f') % float(v))
            if kind == 'insert':
                l1, l2 = SHORT[kind] + ('' if small else ' ' + kind), f'fills {float(fill):.0%}'
            elif small:
                l1 = f'{SHORT[kind]}  e {f2(e)}'
                l2 = f'h {f2(hr, True)}' + (f'  L {float(ld):.1f}' if ld else '')
            else:
                l1 = f'{SHORT[kind]} {kind}'
                l2 = f'eyes {f2(e)}  head {f2(hr, True)}' + (f'  lead {float(ld):.1f}' if ld else '')
            if nbad != '0':
                l2 += f' ({nbad}!)'
            C.text(ctx, l1, x + 2, y + h + 17, 13 if small else 15, ink, 'mono', 'l')
            C.text(ctx, l2, x + 2, y + h + 35, 12 if small else 13, dim, 'mono', 'l')
    block('1920x1080', tw, th, 5, top)
    y2 = top + 2 * (th + lab + pad) + 18
    C.text(ctx, '9:16', pad, y2 + 4, 14, dim, 'mono', 'l')
    block('1080x1920', tw_tall, th2, 10, y2 + 12)
    os.makedirs(os.path.dirname(os.path.abspath(path)) or '.', exist_ok=True)
    if path.lower().endswith(('.jpg', '.jpeg')):
        import numpy as np
        png = path + '.png'
        surf.write_to_png(png)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', png, '-q:v', '3', path], check=True)
        os.remove(png)
    else:
        surf.write_to_png(path)
    return path


# ---------------------------------------------------------------------------------------------- the checks
ANCHOR_TOL = 0.04        # head units: a predicted head top or sole may miss the drawn one by this much


def check_anchors(builds=None, yaws=(90.0, 30.0, 0.0, -90.0), hats=('panama', 'bowler', 'top', 'party')):
    """the anchors read from the numbers against the drawing: every build (and a hat of each kind) drawn alone at a
    few yaws, the top of its ink and the bottom of its ink compared with the predicted head top and feet. Returns
    the problems as lines"""
    import cairo
    import numpy as np
    bad = []
    builds = builds or (list(F.ORDER) + list(F.CAST_ORDER))
    cases = [(b, y, None) for b in builds for y in yaws] + [('pop-sam', y, h) for h in hats for y in (90.0, 0.0)]
    for b, yaw, hat in cases:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 600, 760)
        rig = F.person(cairo.Context(surf), 300, 700, 500, b, 'stand', yaw=yaw, hat=hat)
        surf.flush()
        a = np.ndarray((760, 600, 4), np.uint8, surf.get_data())[..., 3]
        ys = np.where(a.max(axis=1) > 40)[0]
        an = anchors(rig)
        for name, got, want in (('head top', ys[0], an['top']), ('feet', ys[-1] + 1, an['feet'])):
            err = (got - want) / rig.k
            if abs(err) > ANCHOR_TOL:
                bad.append(f'  {b} yaw {yaw:g}{" " + hat if hat else ""}: the {name} is drawn {err:+.3f} head units '
                           f'from where the numbers put it')
    return bad


def _selftest_cast():
    """two people talking, solved (not drawn) at view 0 and at the over-the-shoulder angles"""
    from . import together as TG
    x, y, h = C.W * .55, C.H * .84, C.H * .42
    turns = ((0.0, 1.7, 'a'), (1.9, 3.3, 'b'), (3.5, 4.6, 'a'))
    sv = lambda t, v: pair(TG.play(None, 'talk', x, y, h, t, 0.0, *SHEET_PAIR, v, turns=turns))
    v = over_view()
    return sv(.75, 0.0), sv(2.45, -v), sv(.75, v)


def selftest(verbose=False):
    """prove every rule: a cut sequence that follows them all has no finding, and for each rule a sequence broken
    in that one way is caught by it. Returns the number of failures"""
    (a0, b0), (ab, bb), (aa, ba) = _selftest_cast()
    wide = shot('wide', (a0, b0), label='wide')
    two = shot('two-shot', (a0, b0), label='two-shot')
    ots_b = shot('over-shoulder', (ab, bb), label='over a onto b')
    ots_a = shot('over-shoulder', (ba, aa), zoom=ots_b.zoom, label='over b onto a')
    cu_b = shot('close', (bb, ab), label='b close')
    ms_b = shot('medium', (bb, ab), label='b medium')
    mcu_b = shot('medium-close', (bb, ab), label='b medium-close')
    ins = shot('insert', thing((ab.box[0], ab.a['knees'], ab.box[2], ab.a['feet']), 'shoes'), label='insert')
    good = [wide, two, ots_b, ots_a, move(mcu_b, cu_b), ins, ms_b, wide]
    fails = 0
    got = findings(good)
    if got:
        fails += 1
        print('  the good sequence has findings:\n    ' + '\n    '.join(t for _, t in got))
    elif verbose:
        print(f'  a cut sequence that keeps every rule: no finding ({len(good)} shots)')
    L, T, FW, FH = ms_b.rect()
    sh = lambda fr, dx=0.0, dy=0.0: fr.with_(x=fr[1] + dx * fr.rect()[2], y=fr[2] + dy * fr.rect()[3])
    waist_z = ms_b.H / ((bb.a['waist'] - (bb.a['eyes'] - .33 * FH)) / 1.0)
    e_ms = (bb.a['eyes'] - T) / FH
    at_waist = ms_b.with_(z=ms_b.H / ((bb.a['waist'] - bb.a['eyes']) / (1 - e_ms)))
    at_waist = at_waist.with_(y=bb.a['eyes'] - e_ms * at_waist.rect()[3] + at_waist.rect()[3] / 2)
    flipped = bb.moved(gaze=-bb.gaze)
    ecu = shot('extreme-close', (bb, ab), label='b extreme-close')
    broken = {
        'headroom': [two, sh(ms_b, dy=-.14)],
        'eyes': [two, sh(ecu, dy=-.22)],
        'lead': [two, ms_b.with_(x=ms_b[1] + 2 * (bb.x - ms_b[1]))],
        'joint': [two, at_waist],
        'balance': [wide, sh(two, dx=.16)],
        'face': [two, sh(cu_b, dx=-.45)],
        'shoulder': [two, sh(ots_b, dx=.3)],
        'size': [two, ms_b.with_(kind='close', label='labelled close')],
        'jump': [two, mcu_b, mcu_b.with_(z=mcu_b.zoom * 1.08, label='b medium-close, a hair closer')],
        'line': [two, ots_b, shot('medium-close', (flipped, ab), label='b from across the line')],
        'eyeline': [two, ots_b, sh(ots_a, dy=-.16)],
        'match': [two, ots_b, shot('over-shoulder', (ba, aa), size='close', label='over b onto a, closer')],
        'frame': [two, sh(ins, dx=.45)],
    }
    for rule, seq in broken.items():
        rules = [r for r, _ in findings(seq)]
        if rule not in rules:
            fails += 1
            print(f'  {rule}: a sequence broken for it is not caught (found: {", ".join(rules) or "nothing"})')
        elif verbose:
            print(f'  {rule:9s} catches it: ' + next(t for r, t in findings(seq) if r == rule)[:110])
    return fails


def main():
    """the command line: the anchor check and the self-test, or the review sheet"""
    import argparse
    ap = argparse.ArgumentParser(description='framing: shot sizes from the subjects and the rules of the cut')
    ap.add_argument('--sheet', help='write the review sheet (every size, 16:9 and 9:16) to this .png or .jpg')
    ap.add_argument('-v', '--verbose', action='store_true', help='say what each rule caught')
    a = ap.parse_args()
    if a.sheet:
        print(sheet(a.sheet))
        return 0
    from . import style
    style.load(SHEET_BRAND)
    bad = check_anchors()
    for ln in bad:
        print(ln)
    print(f'anchors: {len(bad)} problem{"" if len(bad) == 1 else "s"} (head top and feet against the drawing)')
    n = selftest(a.verbose)
    print(f'self-test: {n} failure{"" if n == 1 else "s"} ({len(RULES)} rules)')
    print(f'framing: {len(bad) + n} problem{"" if len(bad) + n == 1 else "s"}')
    return 1 if bad or n else 0


RULES = ('headroom', 'eyes', 'lead', 'joint', 'balance', 'face', 'shoulder', 'size', 'jump', 'line', 'eyeline',
         'match', 'frame')


if __name__ == '__main__':
    sys.exit(main())
