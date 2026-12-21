"""Characters: the contract that lets one set of acting move ANY drawn mascot (an animal, a child, a truck).

A character is a `drawn.Art` that keeps a few promises, wrapped in `Character`:

    parts   'body' (bends), 'head' (a child of body; a vehicle's cab), 'eye_l' 'eye_r' 'pupil_l' 'pupil_r'
            'brow_l' 'brow_r' (may be missing), 'foot_l' 'foot_r' (or wheels), limbs 'arm_l' 'arm_r' (may be missing)
    keys    'blink' 'happy' 'sad' (eyes), 'open' 'wide' 'round' 'tongue' (mouth), 'breath' (body)
    extras  anything else, declared: `trail` (ears, hair, a tail, a flag: they swing after the head), `holds`
            (where each hand rests: on a prop, on the hips), `wear` (clothes and accessories by tag)

The builders below draw the parts every character needs with the right names and keys (`eye`, `mouth`, `hand`,
`shade`), so a new character's drawing is its silhouette and its own details. `Character.pose(fn, t)` adds what a
living thing does by itself (breath, blinks, parts that trail, hands that stay where they hold), `standard_poses`
gives the same six poses to any character from its own measures, `say` turns `lips` into mouth keys, `travel`
walks or rolls it, and `audit` says what a drawing still lacks.

    python -m motionkit.character        # self-test
"""
import bisect
import math

import numpy as np

from . import timeline
from .drawn import Art, blend, oval, pen, squircle
from .rig import Follow, smooth

EYE_KEYS = ('blink', 'happy', 'sad')
MOUTH_KEYS = ('open', 'wide', 'round', 'frown')


# ---------------------------------------------------------------- the part library
def eye(art, side, cx, cy, rx, ry, lid, socket=None, lash='ink', white='paper', pupil='pupil', shade=None, round_=False,
        iris=None):
    """one eye with the standard parts and keys: socket, white, pupil with two lights (an iris ring when given), an
    upper lid that closes ('blink') or droops ('sad'), a lash line, a lower lid that rises ('happy'). `lid` is the
    colour of the skin round the eye."""
    n = 'eye_' + side
    art.part(n, 'head', pivot=(cx, cy))
    art.part('pupil_' + side, n, pivot=(cx, cy))
    shp = oval if round_ else squircle
    if socket:
        art.add(n, shp(cx, cy + 3, rx + 5, ry + 5), socket, a=0.4)
    art.add(n, shp(cx, cy, rx, ry), white, name='white_' + side)
    if shade:
        art.add(n, oval(cx, cy + ry * 0.98, rx * 0.9, ry * 0.26), shade, clip='white_' + side, a=0.3)
    pr = rx * 0.56
    if iris:
        art.add('pupil_' + side, shp(cx, cy + 2, pr * 1.28, pr * 1.4), iris, clip='white_' + side)
    art.add('pupil_' + side, shp(cx, cy + 2, pr, pr * 1.12), pupil, clip='white_' + side)
    art.add('pupil_' + side, oval(cx - pr * 0.38, cy - pr * 0.42, pr * 0.34, pr * 0.34), 'paper', clip='white_' + side)
    art.add('pupil_' + side, oval(cx + pr * 0.36, cy + pr * 0.5, pr * 0.17, pr * 0.17), 'paper', clip='white_' + side, a=0.8)
    art.add('pupil_' + side, oval(cx - pr * 0.05, cy + pr * 0.62, pr * 0.5, pr * 0.2), 'paper', clip='white_' + side, a=0.14)
    art.add(n, pen([(cx - rx * 0.8, cy + ry * 0.86, 0), (cx, cy + ry * 0.97, None), (cx + rx * 0.8, cy + ry * 0.86, 0)], closed=False), 'paper',
            clip='white_' + side, stroke=max(2.0, rx * 0.07), a=0.7)
    art.add(n, oval(cx, cy - ry * 0.92, rx * 1.1, ry * 0.3), 'shadow', clip='white_' + side, a=0.12)        # the lid's shadow on the eye
    top, lo, hi = cy - ry - 12, cy - ry * 0.9, cy + ry + 8
    out, inn = (0.1, 0.9) if side == 'l' else (0.9, 0.1)
    art.add(n, pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, lo, 0), (cx, lo + 4, None), (cx - rx - 8, lo, 0)]),
            lid, clip='white_' + side, keys={
                'blink': pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, hi - 12, 0), (cx, hi, None), (cx - rx - 8, hi - 12, 0)]),
                'blink_' + side: pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, hi - 12, 0), (cx, hi, None), (cx - rx - 8, hi - 12, 0)]),
                'sad': pen([(cx - rx - 8, top, 0), (cx + rx + 8, top, 0), (cx + rx + 8, cy - ry * inn, 0), (cx, cy - ry * 0.5, None),
                            (cx - rx - 8, cy - ry * out, 0)])})
    art.add(n, pen([(cx - rx - 4, lo, 0), (cx, lo + 4, None), (cx + rx + 4, lo, 0)], closed=False), lash, clip='white_' + side,
            stroke=max(3.0, rx * 0.11),
            keys={'blink': pen([(cx - rx - 4, cy + ry * 0.22, 0), (cx, cy + ry * 0.5, None), (cx + rx + 4, cy + ry * 0.22, 0)], closed=False),
                  'blink_' + side: pen([(cx - rx - 4, cy + ry * 0.22, 0), (cx, cy + ry * 0.5, None), (cx + rx + 4, cy + ry * 0.22, 0)], closed=False)})
    art.add(n, pen([(cx - rx - 8, hi + 4, 0), (cx - rx - 8, hi, 0), (cx, hi, None), (cx + rx + 8, hi, 0), (cx + rx + 8, hi + 4, 0)]),
            lid, clip='white_' + side,
            keys={'happy': pen([(cx - rx - 8, hi + 4, 0), (cx - rx - 8, cy + ry * 0.75, 0), (cx, cy + ry * 0.28, None),
                                (cx + rx + 8, cy + ry * 0.75, 0), (cx + rx + 8, hi + 4, 0)])})


def mouth(art, part, cx, cy, w, colour='mouth', tongue='tongue', teeth=None, tooth='paper', drop=1.0, clip=None):
    """a mouth with the standard keys, w wide at rest round (cx, cy): a smile that opens ('open', the jaw drops
    `drop` times w * 0.62), widens ('wide') and rounds ('round'), a tongue inside it ('tongue' lifts it), and
    teeth: 'buck' (two front teeth, always seen), 'row' (an upper row, seen when open) or None"""
    h = w / 2
    d = w * 0.62 * drop

    def P(vs):
        return pen([(cx + x * h, cy + y * h, None if r is None else r * h) for x, y, r in vs])
    rest = [(-1, -0.17, 0.06), (-0.4, 0.06, None), (0.4, 0.06, None), (1, -0.17, 0.06), (0.4, 0.21, None), (-0.4, 0.21, None)]
    wide = [(-1.22, -0.21, 0.06), (-0.45, 0.04, None), (0.45, 0.04, None), (1.22, -0.21, 0.06), (0.45, 0.21, None), (-0.45, 0.21, None)]
    k = d / h
    opn = [(-1, -0.13, 0.2), (-0.4, -0.2, None), (0.4, -0.2, None), (1, -0.13, 0.2), (0.57, k - 0.15, 0.55), (-0.57, k - 0.15, 0.55)]
    rnd = [(-0.53, -0.04, 0.26), (-0.28, -0.19, None), (0.28, -0.19, None), (0.53, -0.04, 0.26), (0.32, k * 0.5, 0.34), (-0.32, k * 0.5, 0.34)]
    frn = [(-0.9, 0.24, 0.06), (-0.4, 0.0, None), (0.4, 0.0, None), (0.9, 0.24, 0.06), (0.4, 0.16, None), (-0.4, 0.16, None)]
    art.add(part, P(rest), colour, name='mouth', clip=clip, keys={'open': P(opn), 'wide': P(wide), 'round': P(rnd), 'frown': P(frn)})
    ty = cy + d * 0.45
    art.add(part, pen([(cx - h * 0.7, ty, h * 0.34), (cx + h * 0.7, ty, h * 0.34), (cx + h * 0.8, ty + d, h * 0.2), (cx - h * 0.8, ty + d, h * 0.2)]),
            tongue, clip='mouth',
            keys={'tongue': pen([(cx - h * 0.7, ty - d * 0.3, h * 0.34), (cx + h * 0.7, ty - d * 0.3, h * 0.34),
                                 (cx + h * 0.8, ty + d * 0.8, h * 0.2), (cx - h * 0.8, ty + d * 0.8, h * 0.2)])})
    if teeth == 'row':
        art.add(part, pen([(cx - h * 0.62, cy - h * 0.3, 0), (cx + h * 0.62, cy - h * 0.3, 0), (cx + h * 0.56, cy + h * 0.02, h * 0.12),
                           (cx - h * 0.56, cy + h * 0.02, h * 0.12)]), tooth, clip='mouth')
    if teeth == 'buck':
        art.add(part, pen([(cx - h * 0.37, cy - h * 0.15, 2), (cx + h * 0.37, cy - h * 0.15, 2), (cx + h * 0.32, cy + h * 0.4, 6),
                           (cx - h * 0.32, cy + h * 0.4, 6)]), tooth,
                keys={'round': pen([(cx - h * 0.28, cy - h * 0.15, 2), (cx + h * 0.28, cy - h * 0.15, 2), (cx + h * 0.25, cy + h * 0.16, 6),
                                    (cx - h * 0.25, cy + h * 0.16, 6)])})
        art.add(part, pen([(cx, cy - h * 0.1, 0), (cx, cy + h * 0.36, 0)], closed=False), 'mouth', stroke=2.0, a=0.25,
                keys={'round': pen([(cx, cy - h * 0.1, 0), (cx, cy + h * 0.14, 0)], closed=False)})


def hand(art, name, part, colour, sx=1, size=1.0, kind='mitten', pad=None, pad_light=None, line=None, group='skin', skin=True):
    """a hand at the end of an arm (drawn pointing down from the wrist): 'mitten' (palm, thumb, a finger line),
    'paw' (palm, thumb, three dark fingers with pads) or 'fingers' (palm, thumb, four rounded fingers)"""
    k = size
    if name not in art.parts:
        art.part(name, part, pivot=(0, 0))
    art.add(name, pen([(-20 * k, -10 * k, 14 * k), (20 * k, -10 * k, 14 * k), (23 * k, 30 * k, 17 * k), (-23 * k, 30 * k, 17 * k)]),
            colour, skin=skin or None, group=group)
    art.add(name, oval(sx * 22 * k, 8 * k, 9 * k, 12 * k, sx * 20), colour, skin=skin or None, group=group)
    if kind == 'paw':
        for fx, fy in ((-14, 33), (0, 38), (14, 33)):
            art.add(name, oval(fx * k, fy * k, 8 * k, 10 * k), pad or colour)
            if pad_light:
                art.add(name, oval((fx - 1) * k, (fy + 2) * k, 4 * k, 5 * k), pad_light)
    elif kind == 'fingers':
        for fx, fy in ((-15, 30), (-5, 36), (6, 36), (16, 30)):
            art.add(name, oval(fx * k, fy * k, 6.5 * k, 11 * k), colour, skin=skin or None, group=group)
    if line:
        art.add(name, pen([(-12 * k, 4 * k, 0), (0, 9 * k, None), (12 * k, 4 * k, 0)], closed=False), line, stroke=3 * k)
        if kind == 'mitten':
            for fx in (-7, 7):
                art.add(name, pen([(fx * k, 24 * k, 0), (fx * k, 36 * k, 0)], closed=False), line, stroke=2.6 * k, a=0.7)


def shade(art, part, clip, colour, x0, x1, y, depth, a=0.5, sag=0.3, tag=None):
    """a darker band across the bottom of a shape (clipped by it), its top edge sagging in the middle: the cheap
    way to give a flat form a round underside"""
    m = (x0 + x1) / 2
    art.add(part, pen([(x0, y, None), (m, y + depth * sag, None), (x1, y, None), (x1, y + depth, 0), (x0, y + depth, 0)]), colour,
            clip=clip, a=a, tag=tag, on='outline' if (art.parts[part].get('on') or {}).get('mode') == 'front' else None)


# ---------------------------------------------------------------- the character
def _add(pose, part, **kw):
    d = dict(pose.get(part, {}))
    for k, v in kw.items():
        d[k] = d.get(k, 1.0 if k in ('sx', 'sy') else 0.0) + v
    pose[part] = d


class Character:
    """a drawn mascot that keeps the contract. trail = ((part, gain, hz), ...) parts that swing after the head;
    holds = {arm: (part, (x, y))} or {arm: (part, (x, y), pose key, (dx, dy))} where a hand rests (a point of that
    part, in the body's space at rest; the key slides it, a strum); wheels = parts that turn when it travels;
    wear = the tags worn by default; face = {part: depth} how far each part of the head slides when the head turns
    (`turn` and `nod` in the pose, -1..1: eyes, brows and muzzle slide across the head and squash toward its edge,
    ears go the other way, so the head turns without a second drawing); rest = the pose it stands in; wheels =
    ((part, radius), ...); stiff = {part: 0..1} how much of a pose's turning and bending that part takes (a car's
    cabin leans a little where a neck leans a lot), so the same acting suits a rigid thing"""

    def __init__(self, name, art, trail=(), holds=None, wheels=(), wear=(), blink_every=2.7, kind='walker', face=None,
                 rest=None, stiff=None):
        self.stiff = dict(stiff or {})
        self.name, self.art, self.trail, self.holds = name, art, tuple(trail), dict(holds or {})
        self.face, self.rest = dict(face or {}), dict(rest or {})
        self.wheels, self.kind, self.blink_every = tuple(wheels), kind, blink_every
        art.wear = set(wear)

    def actor(self, pose_fn, blinks=True):
        """this character performing a pose function of time"""
        return Actor(self, pose_fn, blinks)

    def measure(self):
        """the character's own sizes, from its drawing (what the standard poses are scaled by)"""
        A = self.art
        W = A.solve({})
        box = np.vstack([A._shape(i, {}, W).pts for i in A.items if i['kind'] == 'shape' and not i.get('tag')])
        m = dict(height=float(-box[:, 1].min()), width=float(box[:, 0].max() - box[:, 0].min()))
        for arm, l in A.limbs.items():
            m[arm] = dict(root=l['root'], reach=l['l1'] + l['l2'])
        return m


class Actor:
    """a character and a pose function: `pose(t)` is the full pose with life added, `draw` paints it"""

    def __init__(self, ch, pose_fn, blinks=True):
        self.ch, self.fn, self.blinks = ch, pose_fn, blinks
        self.lag = {n: Follow(self._swing, freq=f, zeta=0.35) for n, g, f in ch.trail}
        ev = ch.blink_every                                          # the kit's blink (timeline.blink) at uneven gaps, its own per mascot
        self._lid, self._lids = timeline.blink(), timeline.blink_times(900.0, sum(map(ord, ch.name)), gap=(0.6 * ev, 1.75 * ev))

    def _swing(self, t):
        p, st = self.fn(t), self.ch.stiff                            # what is stiff swings its loose parts as little as it turns
        b = p.get('body', {})
        return ((b.get('rot', 0.0) + b.get('bend', 0.0)) * st.get('body', 1.0) + p.get('head', {}).get('rot', 0.0) * st.get('head', 1.0)
                + 0.15 * b.get('dx', 0.0))

    def pose(self, t):
        """the pose at t: breath, blinks, trailing parts, hands kept on what they hold"""
        ch, A = self.ch, self.ch.art
        p = dict(self.fn(t))
        for part, g in ch.stiff.items():
            if part in p:
                p[part] = {c: (v * g if c in ('rot', 'bend') else v) for c, v in p[part].items()}
        keys = dict(p.get('keys', {}))
        keys['breath'] = keys.get('breath', 0.0) + 0.5 + 0.5 * math.sin(t * 2.1)
        if self.blinks:
            i = bisect.bisect_right(self._lids, t) - 1
            if i >= 0 and t - self._lids[i] < self._lid.seconds():
                v = self._lid.value('keys.blink', (t - self._lids[i]) * self._lid.fps)
                keys['blink'] = max(keys.get('blink', 0.0), v) if v > 0.0 else keys.get('blink', 0.0) + v
        p['keys'] = {k: min(max(v, -0.2), 1.25) for k, v in keys.items()}
        if 'head' in A.parts:
            _add(p, 'head', dy=-2.0 * math.sin(t * 2.1 - 0.6))
        now = self._swing(t)
        for n, g, f in ch.trail:
            _add(p, n, rot=(self.lag[n].at(t) - now) * g)
        turn, nod = p.get('turn', 0.0), p.get('nod', 0.0)
        if (turn or nod) and ch.face and 'head' in A.names:
            hp = A.names['head']['shape'].pts
            hx, R, Rv = (hp[:, 0].max() + hp[:, 0].min()) / 2, np.ptp(hp[:, 0]) / 2, np.ptp(hp[:, 1]) / 2
            wraps = bool(A.surfs) and ch.kind != 'roller'             # a head on a surface really turns
            if wraps:
                p['head_yaw'] = p.get('head_yaw', 0.0) + 40.0 * turn
            for part, depth in ch.face.items():
                if part not in A.parts:
                    continue
                if wraps:
                    _add(p, part, dy=nod * depth * Rv * 0.6)
                    continue
                side = 1.0 if A.parts[part]['pivot'][0] > hx + 1 else (-1.0 if A.parts[part]['pivot'][0] < hx - 1 else 0.0)
                near = max(turn * side * (1 if depth > 0 else -1), 0.0)            # this part nears the head's edge
                _add(p, part, dx=turn * depth * R, dy=nod * depth * Rv * 0.6, sx=-0.3 * near * min(abs(depth) * 3, 1.0))
        roll = p.get('roll', 0.0)
        for n, r in ch.wheels:
            _add(p, n, rot=math.degrees(roll / r))
        hands, free = dict(p.get('hands', {})), p.get('free', {})
        for arm, h in ch.holds.items():
            part, (qx, qy) = h[0], h[1]
            if len(h) > 2:
                qx, qy = qx + h[3][0] * p.get(h[2], 0.0), qy + h[3][1] * p.get(h[2], 0.0)
            L = A._local(part, p) if part != A.limbs[arm]['part'] else np.eye(3)
            on = (L[0, 0] * qx + L[0, 1] * qy + L[0, 2], L[1, 0] * qx + L[1, 1] * qy + L[1, 2])
            w = free.get(arm, 0.0)
            off = hands.get(arm, on)
            hands[arm] = (on[0] * (1 - w) + off[0] * w, on[1] * (1 - w) + off[1] * w)
        p['hands'] = hands
        return p

    def draw(self, cv, t, x, y, s=1.0, wear=None):
        """paint the character at t with its ground point at (x, y)"""
        p = self.pose(t)
        if wear is not None:
            p['wear'] = set(wear)
        self.ch.art.draw(cv, p, x, y, s)


def standard_poses(ch, rest=None):
    """the same six poses for any character, scaled by its own measures: rest, happy, wave, sing, oops, lean.
    A part the character does not have is simply not moved (a truck has no arms and still leans and sings)."""
    m = ch.measure()
    R = dict(rest or ch.rest)
    k = m['height'] / 560.0
    P = {'rest': R}
    P['happy'] = blend(R, {'body': dict(rot=-2, bend=-5), 'head': dict(rot=10, dy=-6 * k), 'keys': {'happy': 1.0, 'open': 0.55, 'wide': 0.6},
                           'brow_l': dict(dy=-8 * k, rot=-8), 'brow_r': dict(dy=-10 * k, rot=8)}, 1.0)
    wave = {'body': dict(rot=3, bend=8), 'head': dict(rot=-14), 'keys': {'open': 0.8, 'wide': 0.3, 'happy': 0.4},
            'brow_l': dict(dy=-8 * k), 'brow_r': dict(dy=-12 * k), 'pupil_l': dict(dx=8 * k, dy=-3 * k), 'pupil_r': dict(dx=9 * k, dy=-3 * k)}
    if 'arm_r' in m:
        rx, ry = m['arm_r']['root']
        q = m['arm_r']['reach'] * 0.93
        wave.update(free={'arm_r': 1.0}, hands={'arm_r': (rx + q * math.cos(math.radians(-50)), ry + q * math.sin(math.radians(-50)))},
                    hand_r=dict(rot=10))
    P['wave'] = blend(R, wave, 1.0)
    P['sing'] = blend(R, {'body': dict(rot=-4, bend=-13, sy=1.03), 'head': dict(rot=-12, dy=-4 * k),
                          'keys': {'open': 1.0, 'blink': 1.0, 'tongue': 0.6}, 'brow_l': dict(dy=-14 * k, rot=-14),
                          'brow_r': dict(dy=-16 * k, rot=14), 'foot_r': dict(dy=-16 * k, rot=-22)}, 1.0)
    oops = {'body': dict(rot=2, bend=5, sy=0.94, sx=1.04), 'head': dict(rot=7, dy=10 * k), 'keys': {'round': 1.0, 'sad': 0.9},
            'brow_l': dict(dy=-4 * k, rot=-20), 'brow_r': dict(dy=-6 * k, rot=20), 'pupil_l': dict(dx=6 * k, dy=-12 * k),
            'pupil_r': dict(dx=7 * k, dy=-13 * k)}
    hands, free = {}, {}
    for arm, sg in (('arm_l', -1), ('arm_r', 1)):
        if arm in m:
            rx, ry = m[arm]['root']
            q = m[arm]['reach'] * 0.9
            hands[arm] = (rx + sg * q * math.cos(math.radians(28)), ry + q * math.sin(math.radians(28)))
            free[arm] = 1.0
    if hands:
        oops.update(hands=hands, free=free, hand_l=dict(rot=-40), hand_r=dict(rot=40))
    P['oops'] = blend(R, oops, 1.0)
    P['lean'] = blend(R, {'body': dict(rot=7, bend=20), 'head': dict(rot=-26), 'foot_l': dict(dy=-22 * k, rot=24, dx=-10 * k),
                          'keys': {'happy': 1.0, 'wide': 1.0, 'open': 0.3}, 'pupil_l': dict(dx=-9 * k), 'pupil_r': dict(dx=-10 * k)}, 1.0)
    return P


EXPRESSIONS = {
    'neutral': {},
    'happy': dict(keys=dict(happy=1.0, wide=0.9, open=0.3), brows=(-10, -8, 8)),
    'laugh': dict(keys=dict(happy=1.0, blink=0.55, open=1.0, wide=0.5, tongue=0.3), brows=(-14, -12, 12), head=-8),
    'sad': dict(keys=dict(sad=1.0, frown=1.0), brows=(-2, -22, 22), look=(0, 8), head=6),
    'angry': dict(keys=dict(frown=0.9, sad=0.15), brows=(12, 22, -22), head=3),
    'surprised': dict(keys=dict(round=1.0, open=0.35), brows=(-22, -4, 4), pupil=0.78),
    'scared': dict(keys=dict(round=0.5, open=0.6, frown=0.5), brows=(-18, -20, 20), pupil=0.6, look=(0, -4)),
    'sleepy': dict(keys=dict(blink=0.62, round=0.35), brows=(6, -6, 6), head=8),
    'wink': dict(keys=dict(blink_r=1.0, happy=0.6, wide=1.0, open=0.2), brows=(-8, -6, -8)),
    'cheeky': dict(keys=dict(blink_l=1.0, wide=0.6, open=0.6, tongue=1.0), brows=(-10, 10, 14), head=-10),
    'worried': dict(keys=dict(sad=0.7, frown=0.6, round=0.2), brows=(-8, -18, 18), look=(-6, 4)),
    'shy': dict(keys=dict(happy=0.7, wide=0.3), brows=(-4, -10, 10), look=(8, 9), head=9),
}


def express(ch, name, k=1.0):
    """a named expression as a pose to blend over any character's pose (`drawn.blend(pose, express(ch, 'sad'), 1)`):
    eye and mouth keys, brows (lift, and each brow's tilt), where the pupils look and how big they are, a head tilt"""
    e = EXPRESSIONS[name]
    u = ch.measure()['height'] / 560.0
    up, tl, tr = e.get('brows', (0, 0, 0))
    lx, ly = e.get('look', (0, 0))
    ps = 1.0 + (e.get('pupil', 1.0) - 1.0) * k
    p = {'keys': {n: v * k for n, v in e.get('keys', {}).items()},
         'brow_l': dict(dy=up * u * k, rot=tl * k), 'brow_r': dict(dy=up * 1.15 * u * k, rot=tr * k),
         'pupil_l': dict(dx=lx * u * k, dy=ly * u * k, sx=ps, sy=ps), 'pupil_r': dict(dx=lx * 1.1 * u * k, dy=ly * u * k, sx=ps, sy=ps)}
    if e.get('head'):
        p['head'] = dict(rot=e['head'] * k)
    return p


def say(m, smile=0.0):
    """mouth keys from a `lips.Lips.at(t)` dict (open, width, round, tongue), for any character's mouth"""
    return {'open': min(m['open'] * 1.35, 1.1), 'wide': max(min(max((m['width'] - 0.95) * 5, 0), 1) * (1 - m['round']), smile * (1 - m['open'])),
            'round': m['round'], 'tongue': m['tongue']}


def travel(ch, dist, stride=None):
    """the pose a character adds while it covers `dist` pixels: a walker steps (each foot lifts in turn, the body
    bobs and sways), a roller turns its wheels and rocks on its springs"""
    m = ch.measure()
    k = m['height'] / 560.0
    if ch.kind == 'roller':
        return {'roll': dist, 'body': dict(dy=-3 * k * abs(math.sin(dist / (40 * k))), rot=1.5 * math.sin(dist / (65 * k)))}
    st = stride or 120 * k
    ph = dist / st * math.pi
    s = math.sin(ph)
    return {'body': dict(dy=-9 * k * abs(math.cos(ph)), rot=3.5 * s, bend=4 * s), 'head': dict(rot=-4 * s),
            'foot_l': dict(dy=-20 * k * max(s, 0.0), rot=-14 * max(s, 0.0)), 'foot_r': dict(dy=-20 * k * max(-s, 0.0), rot=14 * max(-s, 0.0))}


def audit(ch, min_shapes=100):
    """what a character's drawing still lacks to keep the contract and to look made: a list of plain sentences
    (empty when it passes)"""
    A, out = ch.art, []
    c = A.count()
    if c['shapes'] < min_shapes:
        out.append(f"{ch.name}: only {c['shapes']} shapes; a mascot is drawn with {min_shapes} or more")
    for part in ('body', 'head', 'eye_l', 'eye_r', 'pupil_l', 'pupil_r'):
        if part not in A.parts:
            out.append(f'{ch.name}: no part {part!r}')
    if 'body' not in A.bends:
        out.append(f'{ch.name}: the body does not bend (art.bend)')
    if not any(i['kind'] == 'skin' for i in A.items):
        out.append(f'{ch.name}: no skin (art.skin): the forms of one colour are not one outline')
    have = set()
    for i in A.items:
        have |= set(i.get('keys') or ())
    for k in EYE_KEYS + MOUTH_KEYS + ('breath',):
        if k not in have:
            out.append(f'{ch.name}: no shape is keyed for {k!r}')
    if 'mouth' not in A.names:
        out.append(f"{ch.name}: no shape named 'mouth'")
    for i in A.items:
        if i['kind'] == 'shape' and i['clip']:
            for cl in ([i['clip']] if isinstance(i['clip'], str) else i['clip']):
                if cl not in A.names:
                    out.append(f'{ch.name}: a shape is clipped by {cl!r}, which no shape is named')
    for n, g, f in ch.trail:
        if n not in A.parts:
            out.append(f'{ch.name}: trailing part {n!r} does not exist')
    if 'eye_l' in A.names or ('white_l' in A.names and 'white_r' in A.names):
        a, b = A.names['white_l']['shape'].pts, A.names['white_r']['shape'].pts
        wa, wb = np.ptp(a[:, 0]), np.ptp(b[:, 0])
        if abs(wa - wb) / max(wa, wb) < 0.05:
            out.append(f'{ch.name}: both eyes are the same size; uneven eyes read as alive')
    P = standard_poses(ch)
    for nm, pose in P.items():                                   # every hand must reach what the pose asks of it
        full = ch.actor(lambda t, pose=pose: pose, blinks=False).pose(9.0)
        for arm, l in A.limbs.items():
            if arm in full.get('hands', {}):
                hx, hy = full['hands'][arm]
                d = math.hypot(hx - l['root'][0], hy - l['root'][1])
                if d > (l['l1'] + l['l2']) * 1.02:
                    out.append(f"{ch.name}: in {nm!r} the {arm} cannot reach its hand ({d:.0f} px, the arm is {l['l1'] + l['l2']:.0f})")
                if d < abs(l['l1'] - l['l2']) + 4 or d < (l['l1'] + l['l2']) * 0.22:
                    out.append(f"{ch.name}: in {nm!r} the {arm}'s hand is too close to its shoulder ({d:.0f} px): the arm folds on itself")
    return out


def check():
    """self-test: a minimal character keeps the contract, its hands stay on what they hold, the audit finds faults"""
    a = Art()
    a.part('root')
    a.part('body', 'root', pivot=(0, -20))
    a.bend('body', (0, -20), (0, -200))
    a.part('head', 'body', pivot=(0, -200))
    a.part('prop', 'body', pivot=(0, -100))
    a.skin('x')
    a.add('body', pen([(-80, 0, 30), (80, 0, 30), (60, -210, 40), (-60, -210, 40)]), 'x', name='body', skin='only',
          keys={'breath': pen([(-84, 0, 30), (84, 0, 30), (62, -212, 40), (-62, -212, 40)])})
    a.add('head', squircle(0, -300, 110, 100), 'x', name='head', skin=True)
    eye(a, 'l', -40, -310, 24, 28, 'x')
    eye(a, 'r', 44, -312, 30, 34, 'x')
    mouth(a, 'head', 0, -250, 60, teeth='row')
    a.limb('arm_l', 'body', (-60, -180), 'hand_l', 50, 50, (16, 14, 12), 'x', skin=True)
    hand(a, 'hand_l', 'body', 'x')
    ch = Character('test', a, holds={'arm_l': ('prop', (-20, -100))})
    p = ch.actor(lambda t: {'prop': dict(dx=30)}).pose(0.5)
    assert abs(p['hands']['arm_l'][0] - 10) < 1e-6, p['hands']
    faults = audit(ch)
    assert any('shapes' in f for f in faults) and not any('keyed' in f for f in faults), faults
    P = standard_poses(ch)
    assert set(P) == {'rest', 'happy', 'wave', 'sing', 'oops', 'lean'}
    assert travel(ch, 50.0)['foot_l']['dy'] <= 0
    print('character: all checks pass')


if __name__ == '__main__':
    check()
