"""What the film should DO, written down and checked: "the title is up by 1.2 s", "the car drives right from 2 to
4 s", "the logo stays whole on screen", "the price lands before the button". A film lists them in

    EXPECT = [expect.visible('YOUR TITLE', by=1.2), expect.moves('car', 'right', 2, 4, at_least=300), ...]

and `python -m motionkit.render film.py --check` judges each one on the measured trace (the boxes that text and
core.log_box record every frame, by their tag). A failed expectation says what happened instead and how to fix it,
and a tag that never appears gets its closest names ("did you mean"). Pictures can only be looked at; this turns
the intent of a shot into a check that runs again after every change.

    python -m motionkit.expect film.py           # every tag the film logs: when it is on screen, where it starts and ends
    python -m motionkit.expect film.py --check   # judge EXPECT and optional READS (docs/READS.md)

Tags: a text's tag is its words; anything else is tagged where it calls core.log_box(ctx, x, y, w, h, 'tag').
Several boxes with one tag in a frame count as one thing (their union).
"""
import difflib, math, os, sys
from . import core as C

STEP = 1 / 15           # s between samples of the trace
_DIRS = {'right': (1, 0), 'left': (-1, 0), 'down': (0, 1), 'up': (0, -1)}


class _Trace:
    """the measured boxes of a film, sampled lazily and kept: tag -> union box at time t"""

    def __init__(self, measure, dur):
        self.measure, self.dur, self.cache = measure, dur, {}

    def at(self, t):
        t = round(min(max(t, 0.0), self.dur - 1e-3), 4)
        if t not in self.cache:
            d = {}
            for x0, y0, x1, y1, tag in self.measure(t):
                b = d.get(tag)
                d[tag] = (x0, y0, x1, y1) if b is None else (min(b[0], x0), min(b[1], y0), max(b[2], x1), max(b[3], y1))
            self.cache[t] = d
        return self.cache[t]

    def times(self, t0, t1, step=STEP):
        t0, t1 = max(0.0, t0), min(self.dur - 1e-3, t1)
        n = max(1, int(math.ceil((t1 - t0) / step)))
        return [t0 + (t1 - t0) * i / n for i in range(n + 1)]

    def box(self, tag, t):
        return self.at(t).get(tag)

    def tags(self):
        """every tag seen in the samples taken so far, plus a coarse pass over the film"""
        for t in self.times(0, self.dur, 0.5):
            self.at(t)
        return sorted({k for d in self.cache.values() for k in d})


def _shown(b):
    """at least half of the box is on the screen"""
    if b is None:
        return False
    area = max(1.0, (b[2] - b[0]) * (b[3] - b[1]))
    vis = max(0.0, min(b[2], C.W) - max(b[0], 0)) * max(0.0, min(b[3], C.H) - max(b[1], 0))
    return vis / area >= 0.5


def _mid(b):
    return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)


def _missing(tr, tag, t0, t1):
    """the message for a tag that is never drawn in the window, with its closest names"""
    near = difflib.get_close_matches(tag, tr.tags(), n=3, cutoff=0.5)
    hint = f'; did you mean {", ".join(repr(n) for n in near)}?' if near else \
        '; tag it with core.log_box(ctx, x, y, w, h, tag) where it is drawn (text is tagged by its words)'
    return f'{tag!r} is never drawn between {t0:.2f}s and {t1:.2f}s{hint}'


class Expect:
    """one expectation: `judge(trace)` returns None when it holds, else what happened and what to change"""
    what = ''

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        raise NotImplementedError

    def __repr__(self):
        return self.what


class visible(Expect):
    """the thing is on screen (at least half of it) by time `by` and stays until `until` (default: just at `by`)"""

    def __init__(self, tag, by, until=None):
        self.tag, self.by, self.until = tag, by, until
        self.what = f'{tag!r} visible by {by:.2f}s' + (f' until {until:.2f}s' if until else '')

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        seen = [t for t in tr.times(0, self.by) if _shown(tr.box(self.tag, t))]
        if not seen:
            later = next((t for t in tr.times(self.by, tr.dur) if _shown(tr.box(self.tag, t))), None)
            if later is None:
                return _missing(tr, self.tag, 0, tr.dur)
            return (f'first on screen at {later:.2f}s, {later - self.by:.2f} s late: start its entrance '
                    f'{later - self.by:.2f} s earlier, or set by={later:.2f}')
        if self.until:
            gap = next((t for t in tr.times(self.by, self.until) if not _shown(tr.box(self.tag, t))), None)
            if gap is not None:
                return f'off screen at {gap:.2f}s, before {self.until:.2f}s: hold it longer, or set until={gap:.2f}'
        elif not _shown(tr.box(self.tag, self.by)):
            return f'on screen from {seen[0]:.2f}s but gone again after {seen[-1]:.2f}s, before {self.by:.2f}s: hold it longer, or set by={seen[-1]:.2f}'


class gone(Expect):
    """the thing has left the screen by time `by` and does not come back before the end (or `until`)"""

    def __init__(self, tag, by, until=None):
        self.tag, self.by, self.until = tag, by, until
        self.what = f'{tag!r} gone by {by:.2f}s'

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        end = self.until or tr.dur
        still = [t for t in tr.times(self.by, end) if _shown(tr.box(self.tag, t))]
        if still:
            return (f'still on screen at {still[0]:.2f}s (last at {still[-1]:.2f}s): end its exit '
                    f'{still[-1] - self.by + STEP:.2f} s sooner, or set by={still[-1] + STEP:.2f}')


class before(Expect):
    """`first` comes on screen before `second` does, by at least `gap` seconds"""

    def __init__(self, first, second, gap=0.0):
        self.a, self.b, self.gap = first, second, gap
        self.what = f'{first!r} before {second!r}'

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        ts = tr.times(0, tr.dur)
        ta = next((t for t in ts if _shown(tr.box(self.a, t))), None)
        tb = next((t for t in ts if _shown(tr.box(self.b, t))), None)
        if ta is None:
            return _missing(tr, self.a, 0, tr.dur)
        if tb is None:
            return _missing(tr, self.b, 0, tr.dur)
        if ta + self.gap > tb + 1e-6:
            return (f'{self.a!r} arrives at {ta:.2f}s and {self.b!r} at {tb:.2f}s: bring {self.a!r} in at least '
                    f'{ta + self.gap - tb:.2f} s sooner, or {self.b!r} that much later')


class moves(Expect):
    """between t0 and t1 the thing travels `direction` ('left', 'right', 'up', 'down') by at least `at_least`
    pixels, and never steps back by more than `slack` pixels on the way (a drift that reverses reads as a wobble)"""

    def __init__(self, tag, direction, t0, t1, at_least=100, slack=12):
        if direction not in _DIRS:
            raise ValueError(f'direction {direction!r}: use one of {", ".join(_DIRS)}')
        self.tag, self.dir, self.t0, self.t1, self.min, self.slack = tag, direction, t0, t1, at_least, slack
        self.what = f'{tag!r} moves {direction} {t0:.2f}-{t1:.2f}s'

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        dx, dy = _DIRS[self.dir]
        pts = [(t, _mid(b)) for t in tr.times(self.t0, self.t1) for b in [tr.box(self.tag, t)] if b]
        if len(pts) < 2:
            return _missing(tr, self.tag, self.t0, self.t1)
        along = [(t, p[0] * dx + p[1] * dy) for t, p in pts]
        net = along[-1][1] - along[0][1]
        best, back = along[0][1], None
        for t, v in along:
            if v < best - self.slack and back is None:
                back = (t, best - v)
            best = max(best, v)
        if net < self.min:
            way = 'the other way' if net < 0 else self.dir
            return (f'travels {abs(net):.0f} px {way} (wants {self.min:.0f} px {self.dir}) from '
                    f'{pts[0][1][0]:.0f},{pts[0][1][1]:.0f} to {pts[-1][1][0]:.0f},{pts[-1][1][1]:.0f}: '
                    f'move its end point {self.min - net:.0f} px further {self.dir}, or lower at_least')
        if back:
            return f'steps back {back[1]:.0f} px at {back[0]:.2f}s on the way: use one easing from start to end'


class still(Expect):
    """the thing does not move between t0 and t1 (its centre stays within `tol` pixels): a prop at rest, a label"""

    def __init__(self, tag, t0, t1, tol=3):
        self.tag, self.t0, self.t1, self.tol = tag, t0, t1, tol
        self.what = f'{tag!r} still {t0:.2f}-{t1:.2f}s'

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        pts = [(t, _mid(b)) for t in tr.times(self.t0, self.t1) for b in [tr.box(self.tag, t)] if b]
        if not pts:
            return _missing(tr, self.tag, self.t0, self.t1)
        x0, y0 = pts[0][1]
        t, (x, y) = max(pts, key=lambda q: math.hypot(q[1][0] - x0, q[1][1] - y0))
        d = math.hypot(x - x0, y - y0)
        if d > self.tol:
            return (f'moves {d:.0f} px by {t:.2f}s (from {x0:.0f},{y0:.0f} to {x:.0f},{y:.0f}): pin it, or start '
                    f'the window after the motion ends')


class in_frame(Expect):
    """whenever it is drawn between t0 and t1, the whole thing is on the screen, `margin` (a fraction of the
    screen, e.g. 0.04 for the safe area) inside the edge"""

    def __init__(self, tag, t0=0.0, t1=None, margin=0.0):
        self.tag, self.t0, self.t1, self.m = tag, t0, t1, margin
        self.what = f'{tag!r} whole in frame from {t0:.2f}s to {"the end" if t1 is None else f"{t1:.2f}s"}'

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        t1 = self.t1 if self.t1 is not None else tr.dur
        mx, my = C.W * self.m, C.H * self.m
        hits = [(t, b) for t in tr.times(self.t0, t1) for b in [tr.box(self.tag, t)] if b]
        if not hits:
            return _missing(tr, self.tag, self.t0, t1)
        worst = None
        for t, b in hits:
            over = {'left': mx - b[0], 'top': my - b[1], 'right': b[2] - (C.W - mx), 'bottom': b[3] - (C.H - my)}
            side, px = max(over.items(), key=lambda kv: kv[1])
            if px > 0.5 and (worst is None or px > worst[2]):
                worst = (t, side, px)
        if worst:
            t, side, px = worst
            return f'pokes {px:.0f} px past the {side} edge at {t:.2f}s: move it {px:.0f} px in, or scale it down'


class at(Expect):
    """at time t the thing's centre is at (x, y), within `tol` pixels; give only x or only y to check one axis.
    For where a move must end: at('car', 4.0, x=1500)"""

    def __init__(self, tag, t, x=None, y=None, tol=24):
        self.tag, self.t, self.x, self.y, self.tol = tag, t, x, y, tol
        self.what = f'{tag!r} at {x},{y} at {t:.2f}s'

    def judge(self, tr):
        """None when it holds, else what happened instead and what to change"""
        b = tr.box(self.tag, self.t)
        if b is None:
            return _missing(tr, self.tag, self.t, self.t)
        cx, cy = _mid(b)
        ex = 0 if self.x is None else cx - self.x
        ey = 0 if self.y is None else cy - self.y
        if math.hypot(ex, ey) > self.tol:
            move = ' and '.join(f'{abs(e):.0f} px {(neg if e > 0 else pos)}' for e, neg, pos in
                                ((ex, 'left', 'right'), (ey, 'up', 'down')) if abs(e) >= 0.5)
            return f'its centre is at {cx:.0f},{cy:.0f} at {self.t:.2f}s: move it {move}'


# Provisional editing defaults in seconds. A distant detail gets at least
# the same time as a small subject, even if declared as a large one.
_HOLDS = {'big': 0.5, 'medium': 0.75, 'small': 1.0}


def _read_rows(m):
    """Group declared beats by shot while retaining their original order."""
    shots = getattr(m, 'SHOTS', None) or [(0, m.DUR, None)]
    groups = [[] for _ in shots]
    entries = getattr(m, 'READS', ())
    if entries is None:
        return groups
    if not isinstance(entries, (list, tuple)):
        raise ValueError('READS must be a list of (time, meaning, size[, tag]) entries')
    previous = 0
    for i, entry in enumerate(entries, 1):
        if not isinstance(entry, (list, tuple)) or len(entry) not in (3, 4):
            raise ValueError(f'READS item {i} needs (time, meaning, size[, tag])')
        t, label, size = entry[:3]
        tag = entry[3] if len(entry) == 4 else None
        if type(t) not in (int, float) or not 0 <= t < m.DUR or t < previous:
            raise ValueError(f'READS item {i} needs a time in film order before {m.DUR:g}s')
        if any(not isinstance(v, str) or not v.strip() for v in (label, *entry[3:])):
            raise ValueError(f'READS item {i} needs a short meaning and a nonempty tag if supplied')
        if not isinstance(size, str) or size not in _HOLDS:
            raise ValueError(f'READS item {i} needs a size of big, medium or small')
        shot = next((j for j, (a, b, _) in enumerate(shots) if a <= t < b), None)
        if shot is None:
            raise ValueError(f'READS item {i} at {t:g}s falls outside the shots')
        groups[shot].append((t, ' '.join(label.split()), size, tag))
        previous = t
    return groups


def reads(m, measure):
    """Check the time to understand each READS beat, optionally tracking a tagged subject."""
    return _read_findings(m, _Trace(measure, m.DUR))


def _read_findings(m, tr):
    if getattr(m, 'READS', None) is None:
        return []
    try:
        groups = _read_rows(m)
    except ValueError as error:
        return [f'  {error}']
    shots = getattr(m, 'SHOTS', None) or [(0, m.DUR, None)]
    out = []
    for group, (_, cut, _) in zip(groups, shots):
        for i, (t, label, size, tag) in enumerate(group):
            hold = _HOLDS[size]
            what = f'  Read {label!r} at {t:g}s'
            if tag is not None:
                box = tr.box(tag, t)
                if not _shown(box):
                    out.append(f'{what} needs {tag!r} on screen at the start')
                else:
                    w = min(C.W, box[2]) - max(0, box[0])
                    h = min(C.H, box[3]) - max(0, box[1])
                    if w * h < 0.01 * C.W * C.H:
                        hold = _HOLDS['small']
                    # Half-open interval. Never sample the following cut or read.
                    last = min(t + hold, cut) - 0.001
                    if last > t:
                        lost = next((s for s in tr.times(t, last) if not _shown(tr.box(tag, s))), None)
                        if lost is not None:
                            out.append(f'{what} loses {tag!r} at {lost:.3f}s. Hold it on screen')
                        else:
                            reason = still(tag, t, last).judge(tr)
                            if reason:
                                out.append(f'{what} needs a settled target. {tag!r} {reason}')
            end = t + hold
            if i + 1 < len(group) and group[i + 1][0] < end - 1e-9:
                out.append(f'{what} overlaps {group[i + 1][1]!r}. Delay the next read until {end:g}s')
            if end > cut + 1e-9:
                out.append(f'{what} needs {hold:g}s. The shot ends at {cut:g}s, {end - cut:g}s early')
    return out


def check(m, measure):
    """Return findings for EXPECT assertions and declared READS."""
    exp = getattr(m, 'EXPECT', None) or []
    tr = _Trace(measure, m.DUR)
    out = []
    for e in exp:
        try:
            why = e.judge(tr)
        except Exception as err:
            why = f'cannot be judged: {type(err).__name__}: {err}'
        if why:
            out.append(f'  {e.what}: {why}')
    out.extend(_read_findings(m, tr))
    return out


def report(m, measure, step=0.25):
    """every tag the film logs, with when it is first and last on screen and where its centre starts and ends:
    the facts to write EXPECT from. [(tag, first, last, (x, y), (x, y))]"""
    tr = _Trace(measure, m.DUR)
    rows = {}
    for t in tr.times(0, m.DUR, step):
        for tag, b in tr.at(t).items():
            if _shown(b):
                r = rows.setdefault(tag, [t, t, _mid(b), _mid(b)])
                r[1], r[3] = t, _mid(b)
    return sorted(((k, *v) for k, v in rows.items()), key=lambda r: r[1])


def main():
    """python -m motionkit.expect film.py [--check]: the tag table, then the EXPECT findings"""
    import argparse
    from . import render
    ap = argparse.ArgumentParser(description='list what a film logs, and judge its EXPECT list')
    ap.add_argument('film')
    ap.add_argument('--check', action='store_true', help='only judge EXPECT and READS')
    a = ap.parse_args()
    m = render.load(os.path.abspath(a.film))
    if not a.check:
        print(f'{"tag":40s} {"on":>7s} {"off":>7s}  from        to')
        for tag, t0, t1, p0, p1 in report(m, render.measure):
            print(f'{str(tag)[:40]:40s} {t0:6.2f}s {t1:6.2f}s  {p0[0]:4.0f},{p0[1]:<4.0f}  {p1[0]:4.0f},{p1[1]:<4.0f}')
    lines = check(m, render.measure)
    n = len(getattr(m, 'EXPECT', None) or [])
    if lines:
        print('EXPECT CHECK'); print('\n'.join(lines))
    if getattr(m, 'READS', None) is not None:
        print(f'expect and reads: {len(lines)} findings')
    else:
        print(f'expect: {len(lines)} of {n} failed' if n else 'expect: the film has no EXPECT list')
    sys.exit(1 if lines else 0)


if __name__ == '__main__':
    main()
