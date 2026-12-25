"""Timeline: keyed character animation, built the way Rive's own character files are built.

Read from the files (docs/MASCOT-RIG.md, round 18): a Rive character moves on 20 to 50 channels at once, as poses a
few frames apart (a key every 13 to 30 frames), nearly all eased with one cubic curve; the same beat reaches each
part a few frames after the part it hangs on (stagger, 2 to 13 frames); the body squashes and stretches with the
beat; and the acting is several clips playing at once on layers (a base loop, a blink, a mouth, a look), a change of
clip being a crossfade of 0.1 to 0.4 s. This module is that mechanism for any pose the kit draws.

    idle = Clip(120)                                          # 120 frames at 60 fps, looping
    idle.swing('body.dy', (0, 6), every=30)                   # down, up, down, up: a key every 30 frames
    idle.swing('head.rot', (-2, 2), every=30)
    idle.stagger({'head': 7, 'tuft_l': 12})                   # the head takes the beat 7 frames later, the tuft 12
    show = Show().play('base', idle).play('base', dance, at=4.0, fade=0.4)
    show.shots('blink', blink(), blink_times(20.0))
    pose = merge(rest, show.at(t))                            # a pose for drawn.Art.draw / character

A channel is 'part.prop' (prop: rot, dx, dy, bend in the art's units, added to the pose; sx, sy as factors, 1 = at
rest) or 'keys.name' (a morph key, added). Everything is a pure function of time: any frame can be drawn alone.
"""
import bisect
import math
import random

# cubic curves read out of Rive's sample characters (x1, y1, x2, y2): time runs along x, the move along y
CURVES = {
    'ease': (0.42, 0.0, 0.58, 1.0),       # Rive's default: 86 to 100% of the keys in its character files
    'out': (0.09, 0.45, 0.32, 1.0),       # leaves fast, lands softly (look.riv, the face rising when glad)
    'in': (0.42, 0.0, 0.83, 0.47),        # starts slowly and is still moving when it arrives: into a hit
    'antic': (0.17, -0.31, 0.18, 1.03),   # backs away first, then goes and arrives 3% past (look.riv, sad)
    'snap': (0.42, 0.0, 0.11, 1.0),       # a quick move with a long settle (centaur.riv, the bow fires)
    'over': (0.46, 0.0, 0.3, 1.24),       # arrives a fifth past and comes back (birb.riv)
    'rise': (0.33, 0.67, 0.67, 1.0),      # thrown up: fast at first, slowing to the top (a parabola)
    'fall': (0.33, 0.0, 0.67, 0.33),      # falling: slow at the top, fastest on arrival (a parabola)
    'land': (0.15, 0.6, 0.4, 1.0),        # what the body does after a fall: it keeps the speed it arrived with and sinks to a stop
}
SCALES = ('sx', 'sy')                     # props that are factors (1 = at rest); every other prop is added
_TABLES = {}


def _table(c, n=96):
    """a cubic ease as n+1 values at even steps of time"""
    if c not in _TABLES:
        x1, y1, x2, y2 = c
        xs, ys = [], []
        for i in range(4 * n + 1):
            m = i / (4 * n)
            xs.append(3 * (1 - m) ** 2 * m * x1 + 3 * (1 - m) * m * m * x2 + m ** 3)
            ys.append(3 * (1 - m) ** 2 * m * y1 + 3 * (1 - m) * m * m * y2 + m ** 3)
        tab = []
        for i in range(n + 1):
            x = i / n
            j = min(max(bisect.bisect_left(xs, x), 1), len(xs) - 1)
            f = (x - xs[j - 1]) / max(xs[j] - xs[j - 1], 1e-12)
            tab.append(ys[j - 1] + (ys[j] - ys[j - 1]) * f)
        _TABLES[c] = tab
    return _TABLES[c]


def ease(curve, u):
    """how far a move has got at the share u of its time (0..1): curve is a name in CURVES, 'linear', 'hold', or
    a cubic (x1, y1, x2, y2) as Rive stores it. The result may leave 0..1 (anticipation, overshoot)."""
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    if curve == 'linear':
        return u
    if curve == 'hold':
        return 0.0
    tab = _table(CURVES[curve] if isinstance(curve, str) else tuple(curve))
    x = u * (len(tab) - 1)
    i = int(x)
    return tab[i] + (tab[i + 1] - tab[i]) * (x - i)


class Clip:
    """keys on channels over a number of frames, looping or played once. A key is (frame, value, the curve of the
    move INTO it). A channel's delay shifts all its keys later (stagger); in a loop the shift wraps round."""

    def __init__(self, frames, loop=True, fps=60):
        self.frames, self.loop, self.fps = frames, loop, fps
        self.tracks, self.delays = {}, {}

    def key(self, chan, frame, value, curve='ease'):
        """one key: the channel has this value at this frame, reached along this curve"""
        tr = self.tracks.setdefault(chan, [])
        tr[:] = [k for k in tr if k[0] != frame] + [(frame, float(value), curve)]
        tr.sort(key=lambda k: k[0])
        return self

    def pose(self, frame, values, curve='ease'):
        """a whole pose at a frame: values is {channel: value}"""
        for chan, v in values.items():
            self.key(chan, frame, v, curve)
        return self

    def swing(self, chan, values, every, start=0, curve='ease', delay=None):
        """the values in turn, one every `every` frames from `start` to the end of the clip: (0, 6) is down, up,
        down, up. A loop should hold a whole number of rounds."""
        n = int(math.ceil((self.frames - start) / every))
        for i in range(n + (0 if self.loop else 1)):
            self.key(chan, start + i * every, values[i % len(values)], curve)
        if delay is not None:
            self.delays[chan] = delay
        return self

    def stagger(self, order):
        """delay parts: order is {part or channel: frames}. Every channel of a named part starts that many frames
        late, so the beat runs through the body instead of hitting all of it at once."""
        for chan in self.tracks:
            part = chan.split('.')[0]
            if chan in order:
                self.delays[chan] = order[chan]
            elif part in order:
                self.delays[chan] = order[part]
        return self

    def channels(self):
        """the channels this clip moves"""
        return sorted(self.tracks)

    def seconds(self):
        """the clip's length in seconds"""
        return self.frames / self.fps

    def value(self, chan, f):
        """the channel's value at frame f (a fraction is fine)"""
        tr = self.tracks.get(chan)
        if not tr:
            return 1.0 if chan.rsplit('.', 1)[-1] in SCALES else 0.0
        f -= self.delays.get(chan, 0)
        if self.loop:
            f %= self.frames
            if len(tr) == 1:
                return tr[0][1]
            if f < tr[0][0]:                                   # between the last key and the first, round the loop
                a, b = tr[-1], tr[0]
                span = b[0] + self.frames - a[0]
                u = (f + self.frames - a[0]) / span
                return a[1] + (b[1] - a[1]) * ease(b[2], u)
            if f >= tr[-1][0]:
                a, b = tr[-1], tr[0]
                span = b[0] + self.frames - a[0]
                return a[1] + (b[1] - a[1]) * ease(b[2], (f - a[0]) / span) if span > 0 else a[1]
        else:
            if f <= tr[0][0]:
                return tr[0][1]
            if f >= tr[-1][0]:
                return tr[-1][1]
        i = bisect.bisect_right([k[0] for k in tr], f)
        a, b = tr[i - 1], tr[i]
        return a[1] + (b[1] - a[1]) * ease(b[2], (f - a[0]) / (b[0] - a[0]))

    def at(self, t):
        """the pose this clip adds at t seconds: {part: {prop: value}}, morph keys under 'keys'"""
        f = t * self.fps
        out = {}
        for chan in self.tracks:
            part, prop = chan.rsplit('.', 1)
            out.setdefault(part, {})[prop] = self.value(chan, f)
        return out


def _lerp(a, b, k):
    """between two clip poses (missing channels are at rest)"""
    out = {}
    for part in set(a) | set(b):
        pa, pb = a.get(part, {}), b.get(part, {})
        out[part] = {}
        for prop in set(pa) | set(pb):
            d = 1.0 if prop in SCALES else 0.0
            out[part][prop] = pa.get(prop, d) * (1 - k) + pb.get(prop, d) * k
    return out


def add(base, more, w=1.0):
    """two clip poses played at once: turns and moves add up, squashes multiply; `more` counts w"""
    out = {p: dict(v) for p, v in base.items()}
    for part, props in more.items():
        d = out.setdefault(part, {})
        for prop, v in props.items():
            if prop in SCALES:
                d[prop] = d.get(prop, 1.0) * (1.0 + (v - 1.0) * w)
            else:
                d[prop] = d.get(prop, 0.0) + v * w
    return out


def merge(pose, more, w=1.0):
    """a drawable pose: what the clips add (Show.at, Clip.at) put on top of a pose of the art. Parts and morph keys
    are combined; everything else in the pose (yaw, hands, wear) is kept as it is."""
    out = dict(pose)
    for part, props in more.items():
        cur = dict(out.get(part) or {})
        for prop, v in props.items():
            if part != 'keys' and prop in SCALES:
                cur[prop] = cur.get(prop, 1.0) * (1.0 + (v - 1.0) * w)
            else:
                cur[prop] = cur.get(prop, 0.0) + v * w
        out[part] = cur
    return out


class Show:
    """clips on layers over time. A layer plays one clip at a time; `play` changes it with a crossfade (Rive's
    state transitions: 0.1 to 0.4 s). Layers add up: a base loop, and on top a blink, a mouth, a look."""

    def __init__(self):
        self.layers = {}

    def play(self, layer, clip, at=0.0, fade=0.25, speed=1.0, weight=1.0, clock=None):
        """from `at` on, this layer plays `clip` (None: nothing), faded in over `fade` seconds from what it played
        before (from nothing if it is the layer's first clip; a clip that plays from 0 is there from the first frame). clock(t) -> seconds inside the clip replaces the wall clock (a dance locked to the beats)."""
        self.layers.setdefault(layer, []).append((at, clip, fade, speed, weight, clock))
        self.layers[layer].sort(key=lambda c: c[0])
        return self

    def shots(self, layer, clip, times):
        """play a one-shot clip (a blink, a hop) at each of these times on its own layer"""
        for t in times:
            self.play(layer, clip, at=t, fade=0.05)
        return self

    def _cue(self, cues, i, t):
        at, clip, fade, speed, weight, clock = cues[i]
        cur = {}
        if clip is not None:
            cur = clip.at(clock(t) if clock else (t - at) * speed)
            if weight != 1.0:
                cur = _lerp({}, cur, weight)
        if fade <= 0.0 or t - at >= fade or (i == 0 and at <= 0.0):     # what plays from the start is there from the start
            return cur
        before = self._cue(cues, i - 1, t) if i else {}                 # the first clip of a layer fades in from nothing
        return _lerp(before, cur, ease('ease', (t - at) / fade))

    def layer(self, name, t):
        """what one layer adds at t"""
        cues = self.layers.get(name, ())
        i = bisect.bisect_right([c[0] for c in cues], t) - 1
        return self._cue(cues, i, t) if i >= 0 else {}

    def at(self, t):
        """what all the layers add at t: put it on a pose with merge()"""
        out = {}
        for name in self.layers:
            out = add(out, self.layer(name, t))
        return out


def delta(rest, pose, rest_yaw=0.0):
    """what a pose adds to the rest pose, as clip channels {'part.prop': value}: turns and moves as differences,
    squashes as ratios, morph keys as 'keys.name', which way it faces and looks as 'turn.yaw' and 'turn.gaze'"""
    out = {}
    for part in set(rest) | set(pose):
        a, b = rest.get(part), pose.get(part)
        if part in ('yaw', 'gaze'):
            ra = (rest_yaw if part == 'yaw' else 0.0) if a is None else a
            if b is not None and abs(b - ra) > 1e-9:
                out['turn.' + part] = b - ra
            continue
        if not isinstance(a if a is not None else b, dict):
            continue                                                  # hands, wear, hide: not a channel
        a, b = a or {}, b or {}
        for prop in set(a) | set(b):
            if part != 'keys' and prop in SCALES:
                v = b.get(prop, 1.0) / (a.get(prop, 1.0) or 1.0)
                if abs(v - 1.0) > 1e-9:
                    out[part + '.' + prop] = v
            else:
                v = b.get(prop, 0.0) - a.get(prop, 0.0)
                if abs(v) > 1e-9:
                    out[part + '.' + prop] = v
    return out


def act_clip(rest, pose, order=None, hold=48, antic=10, move=26, back=30, rest_yaw=0.0):
    """a one-shot clip that acts a pose and comes back to rest, the way a change of pose is keyed in Rive's files: the
    face changes first, the body backs away a little (antic frames), goes, arrives a touch past the pose and settles
    (move frames), holds it, and goes home over `back` frames. order = {part: frames} makes each part take the move a
    few frames after the part it hangs on. The clip starts and ends at rest, so it can be fired at any time."""
    ch = delta(rest, pose, rest_yaw)
    go = antic + move
    c = Clip(go + hold + back + max(list((order or {}).values()) + [0]) + 2, loop=False)
    for name, v in ch.items():
        scale = name.rsplit('.', 1)[-1] in SCALES and not name.startswith('keys.')
        at = (lambda k, v=v: 1.0 + (v - 1.0) * k) if scale else (lambda k, v=v: v * k)
        if name.startswith('keys.'):                                  # the face: straight there, no backing away
            c.key(name, 0, 0.0).key(name, 12, v).key(name, go + hold, v, 'hold').key(name, go + hold + back, 0.0)
        elif name.startswith('turn.'):                                # a turn: no backing away, arrives a touch past
            c.key(name, 0, 0.0).key(name, go, v, (0.12, 0.5, 0.3, 1.1)).key(name, go + hold, v, 'hold')
            c.key(name, go + hold + back, 0.0)
        else:
            c.key(name, 0, at(0.0)).key(name, antic, at(-0.11)).key(name, go, at(1.0), (0.12, 0.5, 0.3, 1.1))
            c.key(name, go + hold, at(1.0), 'hold').key(name, go + hold + back, at(0.0))
    if order:
        c.stagger({k: v for k, v in order.items() if k not in ('keys', 'turn')})
    return c


def held(rest, pose, rest_yaw=0.0):
    """a looping clip that only holds a pose (a state such as asleep): fade it in and out with Show.play"""
    c = Clip(60)
    for name, v in delta(rest, pose, rest_yaw).items():
        c.key(name, 0, v)
    return c


class Repertoire:
    """a character's short list of what it can be told to do, as a Rive character's view model is: ACTIONS are
    one-shot clips fired by name at a time (wave, hop, laugh), STATES are loops that are on between two times
    (dancing, talking, asleep). The character's life (breath, looks, blinks) keeps playing under both.

        rep = Repertoire().action('wave', act_clip(rest, wave_pose)).state('dance', dance)
        rep.cue(show, 'wave', T.at('hello'))                  # fired on a word
        rep.cue(show, 'dance', T.bar_near(8.0), until=16.0)   # on from a bar to a time

    A new action crossfades from the one before in `fade` seconds (Rive's any-state transition), so firing one
    while another plays never jumps."""

    def __init__(self, fade=0.15, state_fade=0.35):
        self.actions, self.states = {}, {}
        self.fade, self.state_fade = fade, state_fade

    def action(self, name, clip):
        """add a one-shot action (a clip that starts and ends at rest)"""
        self.actions[name] = clip
        return self

    def state(self, name, clip):
        """add a state (a looping clip)"""
        self.states[name] = clip
        return self

    def names(self):
        """{'actions': [...], 'states': [...]}: what this character can be told to do"""
        return dict(actions=sorted(self.actions), states=sorted(self.states))

    def cue(self, show, name, at, until=None, fade=None):
        """put an action (at a time) or a state (from `at` to `until`, or to the end) on a show"""
        if name in self.actions:
            show.play('act', self.actions[name], at=at, fade=self.fade if fade is None else fade)
        elif name in self.states:
            f = self.state_fade if fade is None else fade
            show.play('state.' + name, self.states[name], at=at, fade=f)
            if until is not None:
                show.play('state.' + name, None, at=until, fade=f)
        else:
            raise KeyError(f'{name!r} is not in this repertoire: {self.names()}')
        return show

    def plan(self, show, cues):
        """cue many: [(time, name)] for actions, [(start, end, name)] for states"""
        for c in cues:
            if len(c) == 2:
                self.cue(show, c[1], c[0])
            else:
                self.cue(show, c[2], c[0], until=c[1])
        return show

    def check(self, step=0.6):
        """what is wrong: an action that does not start and end at rest, or a clip that pops: moves between two frames by
        more than `step` (degrees or art units; a 20th of that for squashes and keys) and four times more than it
        moves in the frames either side"""
        bad = []
        for kind, clips in (('action', self.actions), ('state', self.states)):
            for name, c in clips.items():
                if kind == 'action' and c.loop:
                    bad.append(f'action {name!r} loops: an action is played once')
                n = c.frames + max(list(c.delays.values()) + [0])
                for chan in c.tracks:
                    rest = 1.0 if chan.rsplit('.', 1)[-1] in SCALES and not chan.startswith('keys.') else 0.0
                    if kind == 'action':
                        for f in (0, n):
                            if abs(c.value(chan, f) - rest) > 1e-6:
                                bad.append(f'action {name!r}: {chan} is not at rest at frame {f}')
                    vals = [c.value(chan, f) for f in range(n + 1)]
                    d = [abs(b - a) for a, b in zip(vals, vals[1:])] + [0.0]
                    low = step / 20 if (chan.startswith('keys.') or rest == 1.0) else step
                    for f in range(len(d) - 1):                     # a pop: a step far bigger than the steps either side of it
                        if d[f] > low and d[f] > 4.0 * max(d[f - 1] if f else 0.0, d[f + 1]):
                            bad.append(f'{kind} {name!r}: {chan} jumps by {d[f]:.3f} at frame {f + 1}')
                            break
        return bad


def blink(key='blink', close=8, hold=8, open_=10, pop=0.12, settle=14):
    """a blink as Rive's characters blink (frames at 60 fps): the lid shuts fast, stays shut long enough to be seen,
    opens, and the eye pops a little wider than normal before it settles. Read from spotify_kids_demo.riv
    (9 shut, 11 held, 10 open), centaur.riv (5, 9, 6, then 23 to settle from 1.2 wide) and birb.riv (7 held)."""
    c = Clip(close + hold + open_ + settle, loop=False)
    ch = 'keys.' + key
    c.key(ch, 0, 0.0).key(ch, close, 1.0, 'ease').key(ch, close + hold, 1.0, 'hold')
    c.key(ch, close + hold + open_, -pop, 'ease').key(ch, close + hold + open_ + settle, 0.0)
    return c


def blink_times(t1, seed=1, gap=(1.6, 4.8), double=0.25, also=()):
    """when to blink up to t1: at uneven gaps, now and then twice in a row (0.47 s apart, as centaur.riv does), and
    at each time in `also` (a blink belongs on a turn of the head: look.riv blinks as the face starts to move)"""
    rnd = random.Random(seed)
    out, t = [], rnd.uniform(0.5, gap[0])
    while t < t1:
        out.append(t)
        if rnd.random() < double:
            out.append(t + 28 / 60)
        t += rnd.uniform(*gap)
    for a in also:
        if all(abs(a - b) > 0.75 for b in out):
            out.append(a)
    return sorted(out)


def glances(t1, seed=1, hold=(0.7, 2.2), move=27, wide=1.0, start=0.8, side=0):
    """a clip of looking around, as look.riv's idle does it: the look moves to a new place in about 27 frames, stays
    0.5 to 1.1 s or longer, and comes back to the middle every other time. Channels 'look.eyes' (leads),
    'look.head' (5 frames later) and 'look.body' (11 frames later), each -1..1 times `wide`; side = 1 or -1 looks
    only that way (a neck that turns one way). Also returns the times the looks start, for blinks."""
    rnd = random.Random(seed)
    c = Clip(int(t1 * 60) + 1, loop=False)
    t, v, starts, home = start, 0.0, [], False
    for ch in ('look.eyes', 'look.head', 'look.body'):
        c.key(ch, 0, 0.0)
    while t < t1 - 1.0:
        nv = 0.0 if home else (side or rnd.choice((-1, 1))) * rnd.uniform(0.45, 1.0) * wide
        f = int(t * 60)
        for ch in ('look.eyes', 'look.head', 'look.body'):
            c.key(ch, f, v, 'hold').key(ch, f + move, nv, 'ease')
        starts.append(t)
        v, home = nv, not home
        t += move / 60 + rnd.uniform(*hold)
    c.stagger({'look.head': 5, 'look.body': 11})
    return c, starts


def beat_clock(beats, per_beat, fps=60):
    """a clock for Show.play that locks a clip to music: beat i falls on frame i * per_beat of the clip, whatever
    the tempo does. Before the first beat and after the last it runs at the nearest tempo."""
    def clock(t):
        if len(beats) < 2:
            return t
        i = min(max(bisect.bisect_right(beats, t) - 1, 0), len(beats) - 2)
        u = (t - beats[i]) / (beats[i + 1] - beats[i])
        return (i + u) * per_beat / fps
    return clock


_MOVES = dict(rot=0.25, bend=0.25, dx=0.3, dy=0.3, sx=0.004, sy=0.004)


def measure(fn, t0=0.0, t1=4.0, fps=60, height=1.0, skip=('yaw', 'hide', 'wear', 'hands', 'free')):
    """what moves in fn(t) -> pose between t0 and t1, in the terms used to read Rive's files: how many channels and
    parts move, the biggest turn in degrees, the biggest move as a share of `height`, the squash range, and how
    many frames apart the parts take the beat (stagger: each channel's lag behind the body's main channel). An
    animation whose parts all move in step has stagger [0]."""
    n = int(round((t1 - t0) * fps))
    rows = {}
    for i in range(n + 1):
        p = fn(t0 + i / fps)
        for part, props in p.items():
            if part in skip or not isinstance(props, dict):
                continue
            for prop, v in props.items():
                if isinstance(v, (int, float)):
                    rows.setdefault(part + '.' + prop, [0.0] * (n + 1))[i] = float(v)
    mov = {}
    for ch, v in rows.items():
        prop = ch.rsplit('.', 1)[-1]
        amp = max(v) - min(v)
        if amp > (_MOVES.get(prop, 0.03) if not ch.startswith('keys.') else 0.03):
            mov[ch] = (v, amp)
    out = dict(channels=len(mov), parts=len(set(c.split('.')[0] for c in mov)), turn=0.0, move=0.0, squash=None, stagger=[], lags={})
    if not mov:
        return out
    out['turn'] = round(max([a for c, (v, a) in mov.items() if c.rsplit('.', 1)[-1] in ('rot', 'bend')] or [0.0]), 1)
    out['move'] = round(100 * max([a for c, (v, a) in mov.items() if c.rsplit('.', 1)[-1] in ('dx', 'dy')] or [0.0]) / height, 1)
    sq = [x for c, (v, a) in mov.items() if c.rsplit('.', 1)[-1] in SCALES for x in (min(v), max(v))]
    out['squash'] = (round(min(sq), 2), round(max(sq), 2)) if sq else None
    refs = [c for c in mov if c.startswith('body.')] or [max(mov, key=lambda c: mov[c][1] / _MOVES.get(c.rsplit('.', 1)[-1], 0.03))]

    def norm(v):
        m = sum(v) / len(v)
        d = [x - m for x in v]
        s = math.sqrt(sum(x * x for x in d)) or 1.0
        return [x / s for x in d]
    rs = [norm(mov[c][0]) for c in refs]
    for ch, (v, a) in mov.items():
        w = norm(v)
        best, lag = 0.0, 0
        for r in rs:                                                 # against the body channel it follows best
            for L in sorted(range(-20, 21), key=abs):                # of equal fits, the smaller lag
                ii = range(max(0, -L), min(n + 1, n + 1 - L))
                e = math.sqrt(sum(r[i] * r[i] for i in ii) * sum(w[i + L] * w[i + L] for i in ii)) or 1.0
                s = abs(sum(r[i] * w[i + L] for i in ii)) / e
                if s > best + 1e-6:
                    best, lag = s, L
        if best > 0.5:
            out['lags'][ch] = lag
    out['stagger'] = sorted(set(out['lags'].values()))
    return out


def check():
    """self-test: curves, loops, stagger, layers and the measure"""
    bad = []
    if abs(ease('ease', 0.5) - 0.5) > 0.01 or not ease('ease', 0.25) < 0.25:
        bad.append('the default curve is not an ease in and out')
    if not min(ease('antic', i / 50) for i in range(51)) < -0.02 or not max(ease('antic', i / 50) for i in range(51)) > 1.0:
        bad.append('the anticipation curve neither backs away nor overshoots')
    c = Clip(120).swing('body.dy', (0, 6), 30).swing('head.rot', (-2, 2), 30).swing('body.sy', (1.0, 0.96), 30).stagger({'head': 7})
    if abs(c.value('body.dy', 0) - c.value('body.dy', 120)) > 1e-9 or abs(c.value('head.rot', 3.5) - c.value('head.rot', 123.5)) > 1e-9:
        bad.append('a loop does not close')
    if abs(c.value('head.rot', 37) - 2.0) > 1e-9 or abs(c.value('body.dy', 30) - 6.0) > 1e-9:
        bad.append('a delayed channel is not its keys shifted later')
    steps = [abs(c.value('head.rot', f + 0.5) - c.value('head.rot', f)) for f in range(0, 240)]
    if max(steps) > 0.2:
        bad.append('a staggered loop jumps where it wraps')
    m = measure(lambda t: c.at(t), 0.0, 4.0, height=100.0)
    if m['channels'] != 3 or m['lags'].get('head.rot') != 7 or m['squash'] != (0.96, 1.0):
        bad.append('measure does not find the stagger it was given: %r' % (m, ))
    s = Show().play('base', c).play('base', None, at=1.0, fade=0.4)
    a, b = s.at(0.99)['body']['dy'], s.at(1.01)['body']['dy']
    if abs(a - b) > 0.5 or abs(s.at(1.5).get('body', {}).get('dy', 0.0)) > 1e-9:
        bad.append('a crossfade jumps or does not finish')
    late = Show().play('dance', c, at=1.0, fade=0.4)
    if abs(late.at(1.001)['body']['dy']) > 0.05 or abs(late.at(1.4)['body']['dy'] - c.at(0.4)['body']['dy']) > 1e-9:
        bad.append('the first clip on a layer jumps in instead of fading in')
    if abs(Show().play('base', c).at(0.0)['head']['rot'] - c.at(0.0)['head']['rot']) > 1e-9:
        bad.append('a clip that plays from the start is not there on the first frame')
    bl = blink()
    v = [bl.at(f / 60)['keys']['blink'] for f in range(bl.frames + 1)]
    if max(v) != 1.0 or min(v) > -0.05 or abs(v[-1]) > 1e-9 or sum(1 for x in v if x >= 0.999) < 8:
        bad.append('the blink does not shut, hold, pop and settle')
    p = merge({'body': dict(rot=2.0, sy=1.1), 'keys': dict(open=0.5), 'yaw': 30.0}, {'body': dict(rot=3.0, sy=0.9), 'keys': dict(open=0.2)})
    if abs(p['body']['rot'] - 5.0) > 1e-9 or abs(p['body']['sy'] - 0.99) > 1e-9 or abs(p['keys']['open'] - 0.7) > 1e-9 or p['yaw'] != 30.0:
        bad.append('merge does not add turns and multiply squashes')
    bt = [0.0, 0.5, 1.1, 1.6]
    ck = beat_clock(bt, 30)
    if abs(ck(1.1) * 60 - 60) > 1e-9 or abs(ck(0.25) * 60 - 15) > 1e-9:
        bad.append('the beat clock does not put beats on their frames')
    rest = {'body': dict(rot=2.0), 'head': {}, 'yaw': 10.0}
    wave = {'body': dict(rot=12.0, sy=1.1), 'head': dict(dy=-6.0), 'keys': {'glad': 1.0}, 'yaw': 40.0}
    d = delta(rest, wave)
    if abs(d['body.rot'] - 10.0) > 1e-9 or abs(d['body.sy'] - 1.1) > 1e-9 or abs(d['turn.yaw'] - 30.0) > 1e-9 or d['keys.glad'] != 1.0:
        bad.append('delta does not give what a pose adds to the rest: %r' % (d, ))
    rep = Repertoire().action('wave', act_clip(rest, wave, order={'head': 6})).state('dance', c).state('asleep', held(rest, wave))
    if rep.check():
        bad.append('a clean repertoire fails its check: %r' % (rep.check(), ))
    a = act_clip(rest, wave, order={'head': 6})
    top = min(a.value('body.rot', f) for f in range(0, 20))
    if not top < -0.5 or not max(a.value('body.rot', f) for f in range(30, 45)) > 10.0:
        bad.append('an act does not back away first and arrive past the pose')
    sh = rep.plan(Show(), [(1.0, 'wave'), (1.3, 'wave'), (2.0, 4.0, 'dance')])
    v = [sh.at(i / 60).get('body', {}).get('rot', 0.0) for i in range(0, 360)]
    own = max(abs(a.value('body.rot', f + 1) - a.value('body.rot', f)) for f in range(a.frames))
    if max(abs(x - y) for x, y in zip(v, v[1:])) > 1.2 * own:
        bad.append('firing an action over another, or a state, jumps')
    if abs(sh.at(5.5).get('body', {}).get('rot', 0.0)) > 1e-6:
        bad.append('an action or a state does not end')
    broken = Repertoire().action('bad', Clip(30, loop=False).key('body.rot', 0, 0.0).key('body.rot', 10, 9.0))
    if not broken.check():
        bad.append('an action that never comes home passes the check')
    try:
        rep.cue(Show(), 'fly', 1.0)
        bad.append('an unknown action is accepted')
    except KeyError:
        pass
    return bad


if __name__ == '__main__':
    problems = check()
    print('\n'.join(problems) if problems else 'timeline: keys, stagger, layers and the measure behave')
    raise SystemExit(1 if problems else 0)
