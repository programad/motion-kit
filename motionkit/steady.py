"""Does it pop? Every moving thing in the kit is played frame by frame, and what turns up or goes missing in ONE frame
is reported with its second and its place. The checks of the effects, the words, the seams, the styles and the scenes
all ask here, so "nothing pops" (docs/RULES.md, Motion) is measured the same way everywhere.

    python -m motionkit.steady                      # everything: vfx, kinetic, moves, transitions, lines, neon, comic, manners
    python -m motionkit.steady vfx kinetic          # only these
    python -m motionkit.steady --selftest           # the checks find the faults they are for

Two questions, because a thing can pop in two ways:

    blobs(draw, t0, t1)   for a thing drawn on nothing (an effect, a word): a solid piece that is there in one frame
                          and in no way in the next. It must have grown from little and shrunk to little.
    steps(draw, t0, t1)   for a full picture (a scene going from tidy to wrecked, a style while the camera pushes in):
                          one frame that changes far more than the frames around it, somewhere in the picture.

`draw(ctx, t)` draws in the film's own full-size pixels. Both return [(second, x, y, how much)], worst first.
"""
import argparse
import sys
import cairo
import numpy as np
from . import core as C

FPS = 30.0
THICK = 12          # px at 1080p: a piece thinner than this may end in one frame (a hairline, the tip of a streak)
SEEN = 0.22         # and so may one fainter than this (alpha 0..1)
REACH = 130         # px at 1080p: how far a piece can travel in a frame and still be the same piece
MOVED = 0.6         # the share of a piece's ink that must still be near it a frame on, for it to have moved, not gone
ALLOW = 0.4         # the share of its size a piece may have when it turns up or goes (an ease's first and last frame)
STEP = 13.0         # grey levels: the mean change of a cell that shows as a jump when its neighbours in time are calm
QUIET = 0.34        # ... calm: under this share of the step, in the two frames before and after it


def _grow(m, r):
    """a mask with every point spread r pixels to each side (a square brush)"""
    return _box(m, r) > 0.5


def _shrink(m, r):
    """a mask with r pixels taken off every edge: what is left is at least 2r + 1 thick"""
    return _box(m, r) > (2 * r + 1) ** 2 - 0.5


def _box(m, r):
    """the sum of the (2r + 1) square around every pixel (nothing beyond the edges)"""
    a = np.pad(m.astype(np.float32), ((r + 1, r), (r + 1, r)))
    a = a.cumsum(0, dtype=np.float64).cumsum(1)
    n = 2 * r + 1
    return a[n:, n:] - a[:-n, n:] - a[n:, :-n] + a[:-n, :-n]


def ink(draw, t, k=0.25, pad=0):
    """how much of every pixel the drawing covers at t (0..1), at the scale k, with `pad` px of room round the screen"""
    w, h = int((C.W + 2 * pad) * k), int((C.H + 2 * pad) * k)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(s)
    ctx.scale(k, k); ctx.translate(pad, pad)
    rs, C.RS = C.RS, k
    try:
        draw(ctx, t)
    finally:
        C.RS = rs
    s.flush()
    return np.ndarray((h, w, 4), np.uint8, s.get_data())[..., 3].astype(np.float32) / 255.0


def picture(draw, t, k=0.25):
    """the full picture at t as grey-ish colour (h, w, 3) float32 0..255, at the scale k"""
    w, h = int(C.W * k), int(C.H * k)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(s)
    ctx.scale(k, k)
    rs, C.RS = C.RS, k
    try:
        draw(ctx, t)
    finally:
        C.RS = rs
    s.flush()
    return np.ndarray((h, w, 4), np.uint8, s.get_data())[..., :3].astype(np.float32)


def blobs(draw, t0, t1, k=0.25, fps=FPS, allow=ALLOW, pad=0, reach=REACH):
    """solid pieces that turn up or go missing in one frame between t0 and t1: [(second, x, y, share)], worst first.
    share = how much of it was there at once, against the most it has within the next (or last) third of a second"""
    n = int(round((t1 - t0) * fps)) + 1
    f = [ink(draw, t0 + i / fps, k, pad) for i in range(n)]
    r = max(1, int(round(THICK * k / 2)))
    far = max(1, int(round(reach * k)))
    solid = [_shrink(a > SEEN, r) for a in f]
    out = []
    span = max(2, int(fps / 3))
    for i in range(n - 1):
        for a, b, way in ((i, i + 1, -1), (i + 1, i, 1)):     # a has it, b does not: gone (looking back), new (ahead)
            if not solid[a].any():
                continue
            lost = solid[a] & ~_grow(f[b] > SEEN * 0.5, far)
            if not lost.any():
                continue
            ys, xs = np.nonzero(lost)
            y, x = int(ys.mean()), int(xs.mean())
            near = (slice(max(0, y - 3 * far), y + 3 * far + 1), slice(max(0, x - 3 * far), x + 3 * far + 1))
            had = float(f[a][near].sum())
            if float(f[b][near].sum()) > MOVED * had:         # its ink is still close by: it moved, it did not go
                continue
            most = max([float(f[j][near].sum()) for j in range(max(0, a - span), min(n, a + span + 1))
                        if (j <= a if way < 0 else j >= a)] or [had])
            share = had / max(most, 1e-6)
            if share > allow:
                out.append(((b if way < 0 else a) / fps + t0, x / k - pad, y / k - pad, round(share, 2)))
    return sorted(out, key=lambda q: -q[3])


def steps(draw, t0, t1, k=0.25, fps=FPS, step=STEP, quiet=QUIET, cell=60):
    """frames that change one place of the full picture far more than the frames around them: [(second, x, y, levels)],
    worst first. A cell counts when it was calm in the two frames before and after, and nothing came from next door"""
    n = int(round((t1 - t0) * fps)) + 1
    q = max(2, int(round(cell * k)))
    d, last = [], None
    for i in range(n):
        p = picture(draw, t0 + i / fps, k)
        gh, gw = p.shape[0] // q, p.shape[1] // q
        if last is not None:
            e = np.abs(p - last).mean(axis=2)[:gh * q, :gw * q]
            d.append(e.reshape(gh, q, gw, q).mean(axis=(1, 3)))
        last = p
    d = np.array(d)
    out = []
    for i in range(2, len(d) - 2):
        calm = np.maximum(step, d[i]) * quiet
        near = np.maximum.reduce([d[j] for j in (i - 2, i - 1, i + 1, i + 2)])
        around = _dilate(np.maximum(d[i - 1], d[i + 1]))
        m = (d[i] > step) & (near < calm) & (around < np.maximum(step, d[i]) * 0.6)
        if m.any():
            ys, xs = np.nonzero(m)
            j = int(np.argmax(d[i][m]))
            out.append((t0 + (i + 1) / fps, (xs[j] + 0.5) * cell, (ys[j] + 0.5) * cell, round(float(d[i][ys[j], xs[j]]), 1)))
    return sorted(out, key=lambda q: -q[3])


def _dilate(c):
    """each cell takes the largest value of itself and its eight neighbours"""
    p = np.pad(c, 1, mode='edge')
    return np.max([p[1 + dy:1 + dy + c.shape[0], 1 + dx:1 + dx + c.shape[1]] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)


# ---------- every module's own check, in one run ----------
_PLAYED = None      # the job a worker process does (it is copied into the workers, not sent: a drawing cannot be sent)


def _play(i):
    """what one case does wrong: the job of a worker process"""
    name, cases, t0, t1, pad, quick = _PLAYED
    what, fn = cases[i]
    bad = [f'{name} {what}: at {t:.2f} s a piece at ({x:.0f}, {y:.0f}) turns up or goes in one frame, {share:.0%} of its size'
           for t, x, y, share in blobs(fn, t0, t1, pad=pad)[:1]]
    if what not in quick:
        bad += [f'{name} {what}: at {t:.2f} s the picture jumps at ({x:.0f}, {y:.0f}) by {much:.0f} levels' for t, x, y, much in steps(fn, t0, t1)[:1]]
    return bad


def check_cases(name, cases, t0=0.6, t1=2.8, pad=300, quick=(), verbose=True):
    """play every (name, draw(ctx, t)) of a module and report the pieces that turn up or go in one frame, and the places
    where one frame changes far more than those around it (a band cut out of a sun, a line that leaves a word), as lines.
    quick: the cases that cross the picture in a frame or two on purpose, asked only the first question"""
    import multiprocessing, os
    global _PLAYED
    _PLAYED = (name, cases, t0, t1, pad, quick)
    n = min(4, os.cpu_count() or 1, len(cases))
    if n > 1 and 'fork' in multiprocessing.get_all_start_methods():
        with multiprocessing.get_context('fork').Pool(n) as pool:
            bad = sum(pool.map(_play, range(len(cases)), 1), [])
    else:
        bad = sum(map(_play, range(len(cases))), [])
    if verbose:
        print('\n'.join('  ' + b for b in bad) + ('\n' if bad else '') + f'{name}: {len(cases)} things played, {len(bad)} problem{"" if len(bad) == 1 else "s"}')
    return bad


MODULES = ('vfx', 'kinetic', 'moves', 'transitions', 'lines', 'neon', 'comic', 'manners')


def selftest():
    """both questions on faults planted for them, and on moves that are fine: ['what went wrong', ...]"""
    x, y = C.W / 2, C.H / 2

    def disc(r):
        return lambda ctx, t: C.circle(ctx, x, y, max(0.01, r(t)), (1, 1, 1, 1))

    def scene(ctx, k, slide=0.0):
        C.rect(ctx, 0, 0, C.W, C.H, (0.2, 0.2, 0.25, 1))
        C.rect(ctx, x - 200 + slide, y - 200, 400, 400, (0.9, 0.7, 0.2, k))
    bad = []
    if not blobs(disc(lambda t: 90 if t < 1 else 0), 0.5, 1.5):
        bad.append('blobs() does not see a disc that vanishes')
    if not blobs(disc(lambda t: 90 if t > 1 else 0), 0.5, 1.5):
        bad.append('blobs() does not see a disc that turns up')
    if blobs(disc(lambda t: 90 * C.out_cubic(C.lin(t, 0.6, 0.9)) * (1 - C.in_cubic(C.lin(t, 1.1, 1.4)))), 0.5, 1.5):
        bad.append('blobs() takes an eased disc for a pop')
    if not steps(lambda ctx, t: scene(ctx, float(t > 1)), 0.5, 1.5):
        bad.append('steps() does not see a block that turns up')
    if steps(lambda ctx, t: scene(ctx, C.smooth(C.lin(t, 0.8, 1.2))), 0.5, 1.5):
        bad.append('steps() takes a fade for a jump')
    if steps(lambda ctx, t: scene(ctx, 1.0, 300 * C.inout(C.lin(t, 0.5, 1.5))), 0.5, 1.5):
        bad.append('steps() takes a slide for a jump')
    return bad


def main():
    """run the pop checks of the modules named (default: all of them)"""
    import importlib
    import os
    from . import style
    ap = argparse.ArgumentParser(description='does anything turn up or go missing in one frame?')
    ap.add_argument('modules', nargs='*', help='any of: ' + ', '.join(MODULES))
    ap.add_argument('--selftest', action='store_true', help='only check that the two questions find planted faults')
    a = ap.parse_args()
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    bad = selftest()
    print('\n'.join('  ' + b for b in bad) if bad else 'steady: finds its planted faults')
    if not a.selftest:
        for name in a.modules or MODULES:
            m = importlib.import_module(f'motionkit.{name}')
            bad += getattr(m, 'check_all', m.check)()
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
