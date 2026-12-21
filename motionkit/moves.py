"""Moves: how any drawn thing comes in, goes out, or asks to be looked at. One `with` round what you already draw.

    with moves.enter(ctx, x, y, t, t0, 'drop'):          # the thing arrives, starting at t0
        look.card(ctx, x - 150, y - 100, 300, 200)
    with moves.enter(ctx, x, y, t, hit, 'pop', land=True):   # ... or it LANDS on the hit (it starts `dur` earlier)
        ...
    with moves.leave(ctx, x, y, t, t1, 'fall'):          # it goes, starting at t1
        ...
    with moves.emphasis(ctx, x, y, t, hit, 'tada'):      # it is there, and does one thing on the hit
        ...
    with moves.life(ctx, x, y, t, t0, t1, 'rise', 'shrink'):  # in at t0, out by t1
        ...

(x, y) is the pivot: the point the thing scales, turns and swings about (its centre, its foot, the nail a sign
hangs from). The block is drawn as ONE thing, so a fade fades the whole object, not each of its shapes.

Entrances (ENTER):  pop, fade, rise, drop, left, right, grow_x, grow_y, spin, flip, swing, zoom, roll, unfold
Exits (LEAVE):      shrink, fade, sink, fly, left, right, fall, spin, flip, zoom, squeeze
Emphasis (EMPHASIS): pulse, wiggle, shake, nod, tada, jello, heartbeat, stretch, lean, turn, blink, hop

Many things, or one thing made of parts, never move as one block: each starts a few frames after the one it hangs on.

    T = moves.parts({'card': None, 'photo': 'card', 'title': 'card', 'price': 'title'}, t)      # each part's own clock
    with moves.enter(ctx, x, y, T['card'], t0, 'rise'): ...
    with moves.enter(ctx, px, py, T['price'], t0, 'pop'): ...
    W = moves.ripple(centres, origin=centres[4])                    # a grid that opens from one card outward
    for i, c in enumerate(centres):
        with moves.enter(ctx, *c, t - W[i], t0, 'pop'): ...

    python -m motionkit.moves --check                    # nothing turns up or goes missing in one frame

Rules they keep (docs/RULES.md, Motion): every move is eased over at least core.MIN_EASE, an emphasis happens once
and settles (never a loop, never a bounce on the beat), and a thing on its way in or out may cross the screen edge.
"""
import math
import sys
from contextlib import contextmanager
import cairo
from . import core as C

ENTER = ('pop', 'fade', 'rise', 'drop', 'left', 'right', 'grow_x', 'grow_y', 'spin', 'flip', 'swing', 'zoom', 'roll', 'unfold')
LEAVE = ('shrink', 'fade', 'sink', 'fly', 'left', 'right', 'fall', 'spin', 'flip', 'zoom', 'squeeze')
EMPHASIS = ('pulse', 'wiggle', 'shake', 'nod', 'tada', 'jello', 'heartbeat', 'stretch', 'lean', 'turn', 'blink', 'hop')
DUR = {'drop': 0.55, 'swing': 0.9, 'roll': 0.6, 'unfold': 0.5, 'fall': 0.6, 'tada': 0.8, 'jello': 0.8, 'wiggle': 0.7,
       'shake': 0.5, 'heartbeat': 0.7, 'hop': 0.65, 'turn': 0.6}


def _st(dx=0.0, dy=0.0, rot=0.0, sx=1.0, sy=1.0, a=1.0, skew=0.0):
    return {'dx': dx, 'dy': dy, 'rot': rot, 'sx': sx, 'sy': sy, 'a': a, 'skew': skew}


def _bump(k):
    """0 -> 1 -> 0 over k 0..1, smooth at both ends"""
    return math.sin(math.pi * C.clamp(k)) ** 2


def enter_state(kind, k, dist=1.0, t=0.0, t0=0.0):
    """the state of an entrance at its progress k (0 not started .. 1 arrived): dict(dx, dy, rot, sx, sy, a, skew).
    dist scales the distance of the moves that travel (1 = about 300 px)"""
    assert kind in ENTER, f'entrance {kind!r}: one of {ENTER}'
    k = C.clamp(k)
    if k <= 0:
        return _st(a=0.0, sx=0.001, sy=0.001)
    if k >= 1 and kind != 'swing':
        return _st()
    oc, ob = C.out_cubic(k), C.out_back(k, 1.6)
    fade = C.smooth(C.clamp(k * 1.6))                     # as long as MIN_EASE in a move of 0.4 s: it does not pop in
    D = 300 * dist
    if kind == 'pop':
        return _st(sx=ob, sy=ob, a=C.smooth(C.clamp(k * 4)))
    if kind == 'fade':
        return _st(a=C.smooth(k))
    if kind == 'rise':
        return _st(dy=D * 0.4 * (1 - oc), a=fade)
    if kind == 'drop':                                   # falls in, lands at 55 %, squashes and recovers
        fall = C.clamp(k / 0.55) ** 2                     # gravity
        sq = 0.16 * math.sin(math.pi * C.clamp((k - 0.55) / 0.45)) * (1 - C.clamp((k - 0.55) / 0.45)) * 2.2 if k > 0.55 else 0.0
        return _st(dy=-D * 2.2 * (1 - fall), sx=1 + sq, sy=1 - sq, a=C.smooth(C.clamp(k * 3)))
    if kind in ('left', 'right'):
        return _st(dx=(-1 if kind == 'left' else 1) * D * 1.4 * (1 - ob), a=fade)
    if kind == 'grow_x':
        return _st(sx=max(0.001, ob), a=C.smooth(C.clamp(k * 5)))
    if kind == 'grow_y':
        return _st(sy=max(0.001, ob), a=C.smooth(C.clamp(k * 5)))
    if kind == 'spin':
        return _st(rot=-2.6 * (1 - oc), sx=ob, sy=ob, a=fade)
    if kind == 'flip':                                   # a card turning to face us: its width goes through nothing
        return _st(sx=max(0.001, math.sin(math.pi / 2 * oc)), sy=0.9 + 0.1 * oc, a=C.smooth(C.clamp(k * 5)))
    if kind == 'swing':                                  # hung from the pivot: it swings in and the swing dies
        ang = 0.9 * math.exp(-4.2 * k) * math.cos(C.TAU * 1.6 * k) if k < 1 else 0.0
        return _st(rot=ang * (1 - C.smooth(C.lin(k, 0.85, 1.0))), a=C.smooth(C.clamp(k * 6)))
    if kind == 'zoom':
        s = C.mix(2.2, 1.0, C.in_cubic(k) * 0.4 + oc * 0.6)
        return _st(sx=s, sy=s, a=C.smooth(C.clamp(k * 1.6)))
    if kind == 'roll':
        return _st(dx=-D * 1.6 * (1 - oc), rot=-3.2 * (1 - oc), a=fade)
    if kind == 'unfold':                                 # opens from its top edge, like a note unfolding
        return _st(sy=max(0.001, ob), dy=0.0, a=C.smooth(C.clamp(k * 5)), skew=0.25 * (1 - oc))
    return _st()


def leave_state(kind, k, dist=1.0):
    """the state of an exit at its progress k (0 still there .. 1 gone)"""
    assert kind in LEAVE, f'exit {kind!r}: one of {LEAVE}'
    k = C.clamp(k)
    if k <= 0:
        return _st()
    if k >= 1:
        return _st(a=0.0, sx=0.001, sy=0.001)
    ic = C.in_cubic(k)
    ib = k * k * (2.7 * k - 1.7)                         # in_back: it winds up before it goes
    fade = 1 - C.smooth(C.lin(k, 0.5, 1.0))
    D = 300 * dist
    if kind == 'shrink':
        s = max(0.001, 1 - ib)
        return _st(sx=s, sy=s, a=1 - C.smooth(C.lin(k, 0.7, 1.0)))
    if kind == 'fade':
        return _st(a=1 - C.smooth(k))
    if kind == 'sink':
        return _st(dy=D * 0.4 * ic, a=fade)
    if kind == 'fly':
        return _st(dy=-D * 1.6 * ib, sx=1 - 0.1 * ic, sy=1 + 0.15 * ic, a=fade)
    if kind in ('left', 'right'):
        return _st(dx=(-1 if kind == 'left' else 1) * D * 1.6 * ib, a=fade)
    if kind == 'fall':                                   # it tips over and drops out of the picture
        return _st(dy=D * 3.0 * ic, rot=0.9 * ic + 0.12 * C.smooth(C.clamp(k * 3)), a=1 - C.smooth(C.lin(k, 0.8, 1.0)))
    if kind == 'spin':
        s = max(0.001, 1 - ic)
        return _st(rot=2.6 * ic, sx=s, sy=s, a=fade)
    if kind == 'flip':
        return _st(sx=max(0.001, math.cos(math.pi / 2 * C.smooth(k))), a=1 - C.smooth(C.lin(k, 0.75, 1.0)))
    if kind == 'zoom':
        s = 1 + 1.4 * ic
        return _st(sx=s, sy=s, a=1 - C.smooth(k))
    if kind == 'squeeze':                                # pressed flat, then it shoots away sideways as a line
        return _st(sy=max(0.02, 1 - C.smooth(C.clamp(k / 0.5))), sx=1 + 0.3 * C.smooth(C.clamp(k / 0.5)) - 1.3 * C.in_cubic(C.lin(k, 0.5, 1.0)) + 0.001,
                   a=1 - C.smooth(C.lin(k, 0.8, 1.0)))
    return _st()


def emphasis_state(kind, k, amount=1.0):
    """the state of an emphasis at its progress k (0 before .. 1 settled): it starts and ends at rest"""
    assert kind in EMPHASIS, f'emphasis {kind!r}: one of {EMPHASIS}'
    k = C.clamp(k)
    if k <= 0 or k >= 1:
        return _st()
    die = (1 - k) ** 1.5                                  # the envelope of everything that rings
    b = _bump(k)
    A = amount
    if kind == 'pulse':
        s = 1 + 0.12 * A * b
        return _st(sx=s, sy=s)
    if kind == 'wiggle':
        return _st(rot=0.16 * A * die * math.sin(C.TAU * 2.5 * k))
    if kind == 'shake':                                  # a "no": sideways, dying away
        return _st(dx=26 * A * die * math.sin(C.TAU * 3.5 * k))
    if kind == 'nod':                                    # a "yes": one dip and back
        return _st(dy=22 * A * b, rot=0.03 * A * b)
    if kind == 'tada':
        s = 1 + 0.16 * A * math.sin(math.pi * C.clamp(k / 0.85)) ** 0.7 * (1 - C.smooth(C.lin(k, 0.7, 1.0)))
        return _st(sx=s, sy=s, rot=0.09 * A * die * math.sin(C.TAU * 3 * k))
    if kind == 'jello':
        return _st(skew=0.28 * A * die * math.sin(C.TAU * 2.5 * k))
    if kind == 'heartbeat':                              # two quick swells, the second smaller
        s = 1 + A * (0.14 * _bump(k / 0.4) + 0.09 * _bump((k - 0.45) / 0.4))
        return _st(sx=s, sy=s)
    if kind == 'stretch':                                # squash and stretch on the spot: volume kept
        v = 0.2 * A * die * math.sin(C.TAU * 2 * k)
        return _st(sx=1 / (1 + v), sy=1 + v)
    if kind == 'lean':                                   # leans into it and comes back
        return _st(rot=0.12 * A * b, dx=18 * A * b)
    if kind == 'turn':                                   # one full turn, eased
        return _st(rot=C.TAU * C.inout(k))
    if kind == 'blink':                                  # dims and comes back, once
        return _st(a=1 - 0.75 * A * b)
    if kind == 'hop':                                    # one small hop with a soft landing (an object, never on the beat)
        up = 0.0                                         # it crouches, goes up and comes down as a thrown thing does,
        if 0.22 < k < 0.7:                               # and gives a little where it lands
            u = (k - 0.22) / 0.48
            up = 4 * u * (1 - u)
        sq = 0.09 * A * _bump(k / 0.26) + (0.11 * A * _bump((k - 0.68) / 0.32) if k > 0.68 else 0.0)
        sq -= 0.06 * A * _bump((k - 0.2) / 0.3) if 0.2 < k < 0.5 else 0.0
        return _st(dy=-60 * A * up, sx=1 + sq, sy=1 - sq)
    return _st()


@contextmanager
def apply(ctx, x, y, st, moving=True):
    """draw the block in the state `st` (from *_state, or your own mix of them) about the pivot (x, y), as one thing"""
    ctx.save()
    ctx.push_group()
    ctx.translate(x + st['dx'], y + st['dy'])
    if st['rot']:
        ctx.rotate(st['rot'])
    if st['skew']:
        ctx.transform(cairo.Matrix(1, 0, -st['skew'], 1, 0, 0))
    ctx.scale(max(st['sx'], 1e-4) if st['sx'] >= 0 else st['sx'], max(st['sy'], 1e-4))
    ctx.translate(-x, -y)
    try:
        if moving:
            with C.bleed():                              # on its way it may cross the edge, and is not measured
                yield
        else:
            yield
    finally:
        ctx.pop_group_to_source()
        a = C.clamp(st['a'])
        if a > 0.004:
            ctx.paint_with_alpha(a)
        ctx.restore()


@contextmanager
def _plain():
    yield


def _dur(kind, dur):
    return max(C.MIN_EASE, dur if dur is not None else DUR.get(kind, 0.4))


def enter(ctx, x, y, t, t0, kind='pop', dur=None, land=False, dist=1.0):
    """the block arrives by the entrance `kind`, starting at t0 (land=True: arriving ON t0). Before it starts,
    nothing is drawn; once it has arrived the block is drawn plainly"""
    d = _dur(kind, dur)
    a = t0 - d if land else t0
    k = (t - a) / d
    if k >= 1:
        return _plain()
    return apply(ctx, x, y, enter_state(kind, k, dist, t, a))


def leave(ctx, x, y, t, t1, kind='shrink', dur=None, dist=1.0):
    """the block goes by the exit `kind`, starting at t1; after t1 + dur nothing is drawn"""
    d = _dur(kind, dur)
    k = (t - t1) / d
    if k <= 0:
        return _plain()
    return apply(ctx, x, y, leave_state(kind, k, dist))


def emphasis(ctx, x, y, t, t0, kind='pulse', dur=None, amount=1.0):
    """the block does one thing at t0 (it is there before and after): a pulse, a wiggle, a nod ..."""
    d = _dur(kind, dur)
    k = (t - t0) / d
    if k <= 0 or k >= 1:
        return _plain()
    return apply(ctx, x, y, emphasis_state(kind, k, amount), moving=False)


def life(ctx, x, y, t, t0, t1, enter_kind='pop', leave_kind='shrink', enter_dur=None, leave_dur=None, dist=1.0):
    """in at t0 by `enter_kind`, out by `leave_kind` so that it is gone AT t1: the whole life of a thing in one call"""
    dl = _dur(leave_kind, leave_dur)
    if t >= t1 - dl:
        return leave(ctx, x, y, t, t1 - dl, leave_kind, dl, dist)
    return enter(ctx, x, y, t, t0, enter_kind, enter_dur, False, dist)


# ---------- layered timing: the parts of one thing, the things of one group ----------
def parts(tree, t, frames=3):
    """the clock of every part of one thing, so that a move runs THROUGH it instead of hitting all of it at once.
    tree = {part: the part it hangs on, or None for the one that leads}, or {part: (parent, frames)} to set one lag;
    each part lags `frames` (2 to 13, the range of hand-animated files: timeline.py) behind its parent. Returns {part: seconds}: use T[part] where you would use t"""
    def lag(p, seen=()):
        assert p not in seen, f'moves.parts: {p!r} hangs on itself'
        up = tree[p]
        up, f = up if isinstance(up, tuple) else (up, frames)
        return 0.0 if up is None else lag(up, seen + (p,)) + f / C.FPS
    return {p: t - lag(p) for p in tree}


def ripple(points, origin=None, speed=2600.0, most=0.5):
    """the delay of each thing of a group, by its distance from `origin` (the first point if not given): a grid of cards
    or a crowd that opens from one place outward. speed in px a second; no delay is longer than `most` seconds"""
    ox, oy = origin if origin is not None else points[0]
    d = [math.hypot(x - ox, y - oy) / speed for x, y in points]
    far = max(d + [1e-9])
    return [v * min(1.0, most / far) for v in d]


# ---------- the check: python -m motionkit.moves --check ----------
def check(verbose=True):
    """every entrance, exit and emphasis on a card: nothing turns up or goes missing in one frame, an emphasis starts
    and ends at rest, and what lands ON a hit is whole on it. Returns the problems, as lines"""
    from . import steady
    x, y = C.W / 2, C.H / 2

    def card(ctx):
        C.rect(ctx, x - 200, y - 150, 400, 300, (1, 1, 1, 1), 30)

    def show(fn, kind):
        def draw(ctx, t):
            with fn(ctx, x, y, t, 1.0, kind):
                card(ctx)
        return draw
    bad = []
    if not steady.blobs(lambda ctx, t: card(ctx) if t > 1 else None, 0.5, 1.5):
        bad.append('moves: the check does not see its own planted fault')
    for word, fn, kinds in (('enter', enter, ENTER), ('leave', leave, LEAVE), ('emphasis', emphasis, EMPHASIS)):
        for kind in kinds:
            for t, px, py, share in steady.blobs(show(fn, kind), 0.7, 2.2)[:1]:
                bad.append(f'{word} {kind}: at {t:.2f} s a piece at ({px:.0f}, {py:.0f}) turns up or goes in one frame, {share:.0%} of its size')
    still = _st()
    for kind in EMPHASIS:
        for k in (0.001, 0.999):
            st = emphasis_state(kind, k)
            if any(abs(st[q] - still[q]) > (3 if q in ('dx', 'dy') else 0.05) and not (q == 'rot' and abs(st[q] - C.TAU) < 0.05) for q in still):
                bad.append(f'emphasis {kind}: not at rest at {k}')
    n = len(ENTER) + len(LEAVE) + len(EMPHASIS)
    if verbose:
        print('\n'.join('  ' + b for b in bad) + ('\n' if bad else '') + f'moves: {n} moves, {len(bad)} problem{"" if len(bad) == 1 else "s"}')
    return bad


if __name__ == '__main__':
    import os
    from . import style
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    sys.exit(1 if check() else 0)
