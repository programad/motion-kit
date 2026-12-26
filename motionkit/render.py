"""Check a film and render it. cairo draws each frame, numpy finishes it, ffmpeg encodes; chunks render in parallel.

A film is one Python file that defines:

    DUR      length in seconds
    SHOTS    [(t0, t1, fn), ...]     fn(ctx, t) draws one shot; the shots cover 0..DUR without gaps
    TRACK    timing.Track            (optional) words and beats; with beats, every cut must fall on one
    CAM      camera.Camera           (optional) applied to every shot
    overlay  fn(ctx, t)              (optional) a steady layer on top, not moved by the camera (logo, captions)
    post     fn(frame, t) -> frame   (optional) numpy effects on the finished frame (fx.grain ...)
    FADES    (in, out) seconds: the delivered file opens from black and closes to black, picture and sound, after the
             checks. Every film has them: (0.5, 1.5) when the film does not say (FADES = None for a film without)
    AUDIO    'song.mp3' or [{'file': ..., 'gain': dB, 'start': s, 'skip': s, 'fade_in': s, 'fade_out': s}, ...]
    CUES     [(t, kind), ...]        (optional) synthesized sound effects (sfx.py)
    BED      True or dict(mood=, key=, bpm=, seed=, gain=)  (optional) a quiet music bed made in code (music.py)
    SEAMS    {t: transitions.iris()}  (optional) designed transitions, each centred on the cut at t (transitions.py)
    OFFBEAT  {t: 'why'}              (optional) cuts that are allowed off the beat
    ON       2 or 3                  (optional) every shot is drawn on twos or threes; camera, seams and post() stay smooth
    SAFE     0.04                    (optional) the safe margin as a fraction of the screen
    HOLDS    [(t0, t1, 'why'), ...]  (optional) stretches that are allowed to stand still longer than 1.5 s
    FORENSICS [(t0, t1, 'why'), ...] (optional) meant findings on the rendered file (a smash cut to black, a strobe)
    READS    [(second, meaning, size[, tag]), ...]  (optional) holds within shots, see docs/READS.md
    EXPECT   [expect.visible(...), expect.moves(...), ...]  (optional) what the shots must do, judged by --check (expect.py)

    python -m motionkit.render film.py --check                  # hook, cuts, dead air, every frame drawn, nothing off screen
    python -m motionkit.render film.py --sheet out/sheet.png    # one frame per shot: look before you render
    python -m motionkit.render film.py --seams out/seams.png    # five frames across every transition
    python -m motionkit.render film.py --frames 1.0,2.5 --png out/f [--scale 0.5]
    python -m motionkit.render film.py --out out/film.mp4       # the 1080p master (--check first, forensics after)
    python -m motionkit.render film.py --out out/film.mp4 --max-mb 28   # and a copy that fits a size limit
"""
import argparse, importlib.util, json, math, multiprocessing as mp, os, shutil, subprocess, sys, tempfile, time
import numpy as np
import cairo
from . import core as C, sheets

_film = None
EDGE = 6            # px: nothing that logs itself may come closer to the screen edge than this, ever
CRF = 17            # x264 quality of the master: lower is better and larger. 17 is visually lossless for flat graphics
FADES = (0.5, 1.5)  # s: the fade from black and the fade to black of a film that does not set its own FADES
# The colours of an HD file are BT.709 and say so. Without this ffmpeg converts with the old standard-definition matrix
# and leaves the file unlabelled, and every HD player then shows the brand's colours shifted (a green 20 levels darker)
TO_709 = 'scale=out_color_matrix=bt709:out_range=tv:flags=bicubic+accurate_rnd+full_chroma_inp'
AS_709 = ['-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']


def fades(m):
    """(in, out): the seconds a film fades up from black and down to black. Every film fades (the owner's rule: "one thing
    you keep forgetting"), so a film that says nothing gets the kit's FADES; FADES = None in the film turns them off"""
    f = getattr(m, 'FADES', FADES)
    a, b = f if f else (0, 0)
    a, b = max(0.0, float(a or 0)), max(0.0, float(b or 0))
    k = min(1.0, m.DUR / 2 / (a + b)) if a + b > 0 else 1.0      # a very short clip still shows its picture
    return a * k, b * k


def _own_modules(folder):
    """forget helper files of the same name (cast.py, props.py) that another film loaded in this process, so that this
    film gets the ones beside it"""
    for f in os.listdir(folder):
        name = f[:-3] if f.endswith('.py') else None
        mod = sys.modules.get(name) if name else None
        at = getattr(mod, '__file__', None)
        if at and name != '__main__' and os.path.dirname(os.path.abspath(at)) != folder:
            del sys.modules[name]


def load(path):
    """read a film file and check its shot list; the film becomes the one that is drawn. Returns its module"""
    global _film
    path = os.path.abspath(path)
    folder = os.path.dirname(path)
    _own_modules(folder)
    if folder in sys.path:
        sys.path.remove(folder)
    sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location('film', path)
    m = importlib.util.module_from_spec(spec)
    cwd = os.getcwd()
    os.chdir(os.path.dirname(path))                 # a film reads its files relative to itself
    try:
        spec.loader.exec_module(m)
    finally:
        os.chdir(cwd)
    m._dir = os.path.dirname(path)
    shots = sorted(m.SHOTS, key=lambda s: s[0])
    assert abs(shots[0][0]) < 1e-6, 'the first shot must start at 0'
    for a, b in zip(shots, shots[1:]):
        assert abs(a[1] - b[0]) < 1e-6, f'gap or overlap between shots at {a[1]:.3f}s / {b[0]:.3f}s'
    assert abs(shots[-1][1] - m.DUR) < 1e-6, f'the last shot ends at {shots[-1][1]}, DUR is {m.DUR}'
    m.SHOTS = shots
    prepare(m)
    _film = m
    return m


def prepare(m):
    """what the renderer works out once per film: the table of its seams (transitions.py)"""
    from . import transitions
    m._seams = transitions.table(m)
    return m


def shot_at(t):
    for s in _film.SHOTS:
        if s[0] <= t < s[1]:
            return s
    return _film.SHOTS[-1]


def _draw_shot(ctx, s, t, held):
    """one shot under the camera; held=True keeps the camera inside the shot's own time (for a seam's overhang)"""
    ctx.save()
    cam = getattr(_film, 'CAM', None)
    if cam is not None and held:
        from .transitions import _Held
        cam = _Held(cam, s[0], s[1] - 1e-4)
    C.CAMERA = cam
    if cam is not None:
        k0 = _scale(ctx)
        cam.apply(ctx, t)                           # the camera keeps the real time ...
        C.ZOOM = _scale(ctx) / k0
    on = getattr(_film, 'ON', None)
    try:
        s[2](ctx, C.on_steps(t, on) if on else t)   # ... while the drawing may step on twos or threes (ON)
    finally:
        C.ZOOM = 1.0
    ctx.restore()


def _scale(ctx):
    """how much the transform on ctx enlarges things"""
    m = ctx.get_matrix()
    return max(1e-6, abs(m.xx * m.yy - m.xy * m.yx) ** 0.5)


def draw(ctx, t):
    """one frame onto ctx (already scaled): the shot under the camera (two shots laid together during a seam), then
    the steady overlay"""
    C.T = t
    sm = _seam_at(t)
    if sm is None:
        _draw_shot(ctx, shot_at(t), t, False)
    else:
        t0, t1, tc, seam, a, b = sm
        ctx.push_group(); _draw_shot(ctx, a, t, True); pa = ctx.pop_group()
        ctx.push_group(); _draw_shot(ctx, b, t, True); pb = ctx.pop_group()
        ctx.save(); seam.draw(ctx, t, tc, pa, pb); ctx.restore()
        C.CAMERA = getattr(_film, 'CAM', None)
    over = getattr(_film, 'overlay', None)
    if over:
        ctx.save(); over(ctx, t); ctx.restore()


def _seam_at(t):
    from . import transitions
    return transitions.at(getattr(_film, '_seams', []), t)


def frame(t, scale=1.0, finish=True):
    """the finished frame at t as a (h, w, 4) uint8 array (BGRA); finish=False leaves out the film's post()"""
    w, h = int(C.W * scale), int(C.H * scale)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(s)
    ctx.scale(scale, scale)
    C.RS, C.LOG = scale, None
    draw(ctx, t)
    s.flush()
    fr = np.ndarray((h, w, 4), np.uint8, s.get_data()).copy()
    return _finish_frame(_film, fr, t) if finish else fr


def _finish_frame(film, fr, t):
    post = getattr(film, 'post', None)
    if post:
        fr = post(fr, t)
    camera_finish = getattr(getattr(film, 'CAM', None), 'finish_frame', None)
    return camera_finish(fr, t) if camera_finish else fr


def measure(t, scale=0.25):
    """draw the frame without pixels and return what logged itself: [(x0, y0, x1, y1, tag)] in full-size pixels.
    The surface has no edges, so a box that leaves the screen is still measured whole."""
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    ctx = cairo.Context(rs)
    ctx.scale(scale, scale)
    global SPILL
    C.RS, C.LOG, C.SPILL, C._HOLD[:] = scale, [], [], []
    C._ROOM.clear()
    try:
        draw(ctx, t)
        log, spill = C.LOG, C.SPILL
    finally:
        C.LOG, C.SPILL = None, []
        C._HOLD[:] = []
        C._ROOM.clear()
    rs.finish()
    SPILL = [(a / scale, b / scale, c / scale, d / scale, tag, ct) for a, b, c, d, tag, ct in spill]
    return [(a / scale, b / scale, c / scale, d / scale, tag) for a, b, c, d, tag in log]


SPILL = []      # after measure(t): what poked out of its container in that frame


# ---------- checks ----------
def check_cuts(m, tol=0.05):
    """every cut within `tol` seconds of a beat, or listed in OFFBEAT with a reason"""
    tr = getattr(m, 'TRACK', None)
    if tr is None or not tr.beats:
        return []
    off = getattr(m, 'OFFBEAT', {})
    bad = []
    for s in m.SHOTS[1:]:
        t = s[0]
        if any(abs(t - k) < 1e-3 for k in off):
            continue
        b = tr.beat_near(t)
        if abs(b - t) > tol:
            bad.append(f'  cut at {t:.3f}s is {abs(b - t):.3f}s from the nearest beat ({b:.3f}s)')
    return bad


def check_hook(m):
    """frame 1 is the hook: a full picture (no fade from black) that is already moving across the screen"""
    a, b = frame(0.0, 0.125).astype(np.int16), frame(min(0.5, m.DUR - 1e-3), 0.125).astype(np.int16)
    bad = []
    if a[..., :3].std() < 12:
        bad.append('  the first frame is nearly one flat colour: open on the picture, not on a fade')
    d = np.abs(a - b)[..., :3].mean(axis=2)
    gh, gw = 4, 8
    cells = d[:d.shape[0] // gh * gh, :d.shape[1] // gw * gw].reshape(gh, d.shape[0] // gh, gw, d.shape[1] // gw).mean(axis=(1, 3))
    moving = (cells > 1.5).mean()
    if moving < 0.3:
        bad.append(f'  only {moving:.0%} of the screen moves in the first half second: the hook reads as a still')
    return bad


def check_cues(m):
    """every sound cue is (seconds, kind, optional gain in dB), with a kind sfx.py can make"""
    from . import sfx
    out = []
    for c in getattr(m, 'CUES', None) or []:
        ok = len(c) in (2, 3) and isinstance(c[0], (int, float)) and c[1] in sfx.KINDS and (len(c) == 2 or isinstance(c[2], (int, float)))
        if not ok:
            out.append(f'  {c!r}: a cue is (seconds, kind, optional dB); kinds: {", ".join(sorted(sfx.KINDS))}')
        elif not 0 <= c[0] <= m.DUR:
            out.append(f'  {c!r}: outside the film (0 to {m.DUR} s)')
    return out


def sounds(m):
    """the film's AUDIO as a list of entries, whichever way it was written"""
    spec = getattr(m, 'AUDIO', None)
    return [] if not spec else [{'file': spec}] if isinstance(spec, str) else [spec] if isinstance(spec, dict) else list(spec)


def check_audio(m):
    """every AUDIO file is there: a wrong path must stop the film, not deliver it without its song"""
    return [f'  {e["file"]}: no such file (AUDIO paths start at the film\'s folder)' for e in sounds(m)
            if not os.path.exists(os.path.join(m._dir, e['file']))]


STILL_MAX = 1.5     # seconds: the longest stretch in which (nearly) nothing on the screen may stand still
STILL_SHARE = 0.10  # a stretch is "still" while change is seen in less than this share of the screen's cells


def _moving(a, b, gh=9, gw=16, thr=10):
    """the share of a gh x gw grid of cells in which some pixel changed visibly between two small frames: motion
    spread across the picture counts, one blinking cursor does not"""
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))[..., :3].max(axis=2)
    h, w = d.shape[0] // gh * gh, d.shape[1] // gw * gw
    cells = d[:h, :w].reshape(gh, h // gh, gw, w // gw).max(axis=(1, 3))
    return float((cells > thr).mean())


def _motion_part(args):
    """a stretch of the motion check, in a worker: [(t, share of the picture that moved since the time before it (None
    for the first), or the error that stopped the frame)]. The stretches overlap by one time"""
    path, times, scale = args
    if _film is None:
        load(path)
    out, prev = [], None
    for t in times:
        t = float(t)
        try:
            raw = frame(t, scale, finish=False)
            _finish_frame(_film, raw.copy(), t)
        except Exception as e:
            out.append((t, f'{type(e).__name__}: {e}')); prev = None
            continue
        out.append((t, None if prev is None else _moving(prev, raw)))
        prev = raw
    return out


def _stretches(times, n, overlap=0):
    """times cut into about n runs of neighbours, each starting `overlap` times before its own first"""
    parts = [p for p in np.array_split(np.arange(len(times)), max(1, min(n, len(times)))) if len(p)]
    return [[times[i] for i in range(max(0, p[0] - overlap), p[-1] + 1)] for p in parts]


def check_motion(m, step=0.25, scale=0.25, run=None):
    """Two checks on one quick pass of small frames, every `step` seconds:
    - the smoke test: every sampled frame is drawn AND finished by post(), so a crash shows before a long render;
    - dead air: no stretch longer than STILL_MAX where less than STILL_SHARE of the screen moves (the picture before
      post(), so grain does not count as motion). A hold that is meant (a deadpan beat, the end card) is listed in
      the film's HOLDS = [(t0, t1, 'why')].
    run(fn, parts) maps a function over parts of the work, on the workers of run_checks"""
    holds = getattr(m, 'HOLDS', [])
    bad, prev, run0 = [], None, None
    times = [float(t) for t in np.arange(0, m.DUR, step)] + [m.DUR - 1e-3]
    seen = {}
    for part in (run or _here)(_motion_part, [(None, ts, scale) for ts in _stretches(times, 24 if run else 1, 1)]):
        for t, moved in part:
            if seen.get(t) is None:                      # the first time of a stretch is measured by the stretch before it
                seen[t] = moved

    def close(t_end):
        if run0 is not None and t_end - run0 > STILL_MAX + 1e-6:
            if not any(h0 <= run0 + 1e-3 and t_end <= h1 + 1e-3 for h0, h1, *_ in holds):
                bad.append(f'  {run0:7.2f}s to {t_end:.2f}s ({t_end - run0:.1f} s): almost nothing moves. Add ambient '
                           f'motion (motionkit.amb), or list it in HOLDS with a reason')

    for t in times:
        moved = seen[t]
        if isinstance(moved, str):
            bad.append(f'  {t:7.2f}s  the frame cannot be drawn: {moved}')
            prev = None; continue
        if prev is not None and moved is not None:
            if moved < STILL_SHARE:
                run0 = prev if run0 is None else run0
            else:
                close(prev); run0 = None
        prev = t
    close(times[-1])
    return bad


def _here(fn, parts):
    """run the parts of a check one after the other, in this process"""
    return [fn(p) for p in parts]


def _faults(log, cam_still, safe):
    mx, my = C.W * safe, C.H * safe
    out = []
    for x0, y0, x1, y1, tag in log:
        if x1 <= 0 or y1 <= 0 or x0 >= C.W or y0 >= C.H:
            continue                                # wholly off screen: not in yet, or already gone
        if x0 < EDGE or y0 < EDGE or x1 > C.W - EDGE or y1 > C.H - EDGE:
            out.append((x0, y0, x1, y1, tag, 'crosses the screen edge'))
        elif cam_still and (x0 < mx - 1 or y0 < my - 1 or x1 > C.W - mx + 1 or y1 > C.H - my + 1):
            out.append((x0, y0, x1, y1, tag, 'outside the safe area'))
    return out


def _by_tag(log):
    d = {}
    for b in log:
        d.setdefault(b[4], []).append(b[:4])
    return d


def check_safe(m, times):
    """At every time: everything that logged itself (all text, and whatever called core.log_box) must be on the
    screen, and inside the safe area while the camera is at rest, and inside the container it was drawn in
    (core.inside, core.clip): text that pokes out of a phone screen, a card or a bubble is a finding. A thing in flight is not a fault: one that is
    more than 12 px from where it is a tenth of a second later (or was a tenth earlier in the same shot), or that
    is already more than half outside. A thing that RESTS across the edge is.
    Returns [(t, tag, why, box)]; a frame that raises is reported as ('error', ...)."""
    cam = getattr(m, 'CAM', None)
    safe = getattr(m, 'SAFE', 0.04)
    bad, seen = [], set()
    known = set()
    for t in times:
        t = float(t)
        C.MISSING.clear()                           # what an earlier check drew is not a finding at this time
        try:
            log = measure(t)
        except Exception as e:                      # the dry pass: name the frame that cannot be drawn
            bad.append((round(t, 3), 'error', f'{type(e).__name__}: {e}', None)); continue
        still = cam is None or (cam.still(t) and abs(cam.view(t)[0] - 1) < 1e-3)
        f = _faults(log, still, safe) + [(x0, y0, x1, y1, tag, ct[1:] if ct.startswith('!') else f'spills out of {ct}') for x0, y0, x1, y1, tag, ct in SPILL]
        for ch, fnt in sorted(C.MISSING - known):         # a character the font cannot draw shows as '?'
            known.add((ch, fnt))
            bad.append((round(t, 3), f'{ch} (U+{ord(ch):04X})', f'no glyph in {fnt}', None))
        if not f:
            continue
        s0, s1 = shot_at(t)[0], shot_at(t)[1]
        later = _by_tag(measure(min(t + 0.1, s1 - 1e-3))) if t + 0.1 < s1 else None
        earlier = _by_tag(measure(t - 0.1)) if t - 0.1 >= s0 else None
        now = _by_tag(log)

        def moved(other, tag, box):
            if other is None:
                return False
            then, mine = other.get(tag, []), now.get(tag, [])
            if len(then) == len(mine) and box in mine:
                then = [then[mine.index(box)]]       # the same thing is the one drawn in the same order
            return not any(max(abs(b[i] - box[i]) for i in range(4)) < 12 for b in then)

        for x0, y0, x1, y1, tag, why in f:
            box = (x0, y0, x1, y1)
            area = max(1.0, (x1 - x0) * (y1 - y0))
            vis = max(0.0, min(x1, C.W) - max(x0, 0)) * max(0.0, min(y1, C.H) - max(y0, 0))
            if vis / area < 0.5 or moved(later, tag, box) or moved(earlier, tag, box):
                continue
            key = (tag, why, int(t))
            if key not in seen:
                seen.add(key); bad.append((round(t, 2), tag, why, tuple(int(v) for v in box)))
    return bad


def _safe_part(args):
    path, times = args
    if _film is None:
        load(path)
    return check_safe(_film, times)


def _solo(args):
    """one check that is not split, in a worker: its (heading, finding lines)"""
    path, name = args
    if _film is None:
        load(path)
    from . import transitions, expect, craft
    m = _film
    if name in craft.CHECKS:                                # the last words hold, no words ride a seam (craft.py)
        return craft.run(m, [name], via=sys.modules[__name__])[0]
    return name, {'hook': lambda: check_hook(m), 'cuts': lambda: check_cuts(m), 'cues': lambda: check_cues(m), 'audio': lambda: check_audio(m),
                  'seams': lambda: transitions.check(m, m._seams), 'wants': lambda: expect.check(m, measure)}[name]()


def run_checks(path, m, every=None, jobs=None, quiet=False):
    """all the checks (hook, cuts, sound cues, every frame drawn and inside the screen), on every core; returns the
    number of findings"""
    n = 0
    from . import craft
    times = np.arange(0, m.DUR, every or 1.0 / C.FPS)
    jobs = max(1, jobs or os.cpu_count() or 1)
    with mp.get_context('fork').Pool(jobs) as pool:
        # the slow ones first, all of them at once: the workers take the next part of whichever is left
        names = ['wants', *craft.LANDED, 'hook', 'cuts', 'cues', 'audio', 'seams']
        solo = [pool.apply_async(_solo, ((path, name),)) for name in names]
        safe = [pool.apply_async(_safe_part, ((path, part),)) for part in _stretches(times, 6 * jobs)]

        def spread(fn, parts):
            return pool.map(fn, [(path, *p[1:]) for p in parts], chunksize=1)

        motion, edges = check_motion(m, run=spread), check_edges(m, run=spread)
        found = [r.get() for r in solo]
        res = [r.get() for r in safe]
    crafted = found[1:1 + len(craft.LANDED)]
    found = dict(found[:1] + found[1 + len(craft.LANDED):])
    hook, cuts, cues, audio, seams, wants = (found[k] for k in ('hook', 'cuts', 'cues', 'audio', 'seams', 'wants'))
    for name, lines in (('HOOK CHECK', hook), ('CUT CHECK', cuts), ('CUE CHECK', cues), ('AUDIO CHECK', audio), ('MOTION CHECK', motion),
                        ('SEAM CHECK', seams), ('EDGE CHECK', edges), ('EXPECT CHECK', wants), *crafted):
        if lines:
            n += len(lines); print(name); print('\n'.join(lines))
    bad, seen = [], set()
    for b in sorted((x for r in res for x in r), key=lambda x: x[0]):
        key = (b[1], b[2]) if str(b[2]).startswith('no glyph') else (b[1], b[2], int(b[0]))
        if key not in seen:
            seen.add(key); bad.append(b)
    if bad:
        print('SAFE CHECK')
        runs = {}                                            # one line per thing and problem, with its time span
        for t, tag, why, box in bad:
            runs.setdefault((why, str(tag)), []).append((t, box))
        for (why, tag), hits in sorted(runs.items(), key=lambda kv: kv[1][0][0]):
            t0, t1 = hits[0][0], hits[-1][0]
            span = f'{t0:7.2f}s' if t0 == t1 else f'{t0:7.2f}-{t1:.2f}s'
            print(f'  {span:16s} {why:26s} {tag[:40]!r} {hits[0][1] or ""}{f"  x{len(hits)}" if len(hits) > 1 else ""}')
    n += len(bad)
    if not quiet or n:
        print(f'checks: {n} finding{"" if n == 1 else "s"} ({len(times)} frames drawn, {len(m.SHOTS)} shots, {m.DUR:.1f}s)')
    return n


def _edges_part(args):
    """a stretch of the edge check, in a worker: [(t, the sides where bare canvas shows, the first bare row)]"""
    path, times, scale, band = args
    if _film is None:
        load(path)
    out = []
    for t in times:
        try:
            a = frame(t, scale, finish=False)[..., 3]
        except Exception:
            continue                                # the motion check names a frame that cannot be drawn
        if a.min() < 250:
            sides = [n for n, e in (('top', a[:band]), ('bottom', a[-band:]), ('left', a[:, :band]), ('right', a[:, -band:]))
                     if e.min() < 250]
            out.append((t, sides, int(np.where(a.min(axis=1) < 250)[0][0])))
    return out


def check_edges(m, scale=0.125, band=3, run=None):
    """No bare canvas: the picture never shows the empty canvas, at the edge past a layer that is too small for a
    camera move or a seam, or inside it where two shapes only touch (a hairline seam). Checked on small frames
    (before post()) every 1/15 s while the camera moves, punches, shakes or a seam runs, and every half second
    otherwise: every pixel must be opaque."""
    cam = getattr(m, 'CAM', None)
    times = set()
    for t0, t1, *_ in getattr(m, '_seams', []):
        times.update(np.arange(t0, t1, 1 / 15).round(4))
    if cam is not None:
        for t in np.arange(0, m.DUR, 1 / 15):
            z, x, y = cam.view(t)
            moving = not cam.still(t) or max(abs(a - b) for a, b in zip(cam.view(t), cam.view(min(m.DUR, t + 1 / 15)))) > 1e-3
            if moving or abs(z - 1) > 1e-3 or abs(x - C.W / 2) > 0.5 or abs(y - C.H / 2) > 0.5:
                times.add(round(float(t), 4))
    times.update(np.arange(0, m.DUR, 0.5).round(4))
    bad, last = [], -9.0
    times = sorted(float(t) for t in times if t < m.DUR)
    parts = (run or _here)(_edges_part, [(None, ts, scale, band) for ts in _stretches(times, 48 if run else 1)])
    for t, sides, row in (x for p in parts for x in p):
        if t - last > 0.5:
            if sides:
                bad.append(f'  {t:7.2f}s  bare canvas at the {", ".join(sides)} edge: paint the layer wider than the '
                           f'move (look.backdrop paints the whole screen), or shorten the move')
            else:
                bad.append(f'  {t:7.2f}s  the bare canvas shows through inside the picture near y={int(row / scale)}: '
                           f'two shapes that only touch leave a hairline; run the one behind under the other')
        last = t
    return bad


# ---------- looking ----------
def save_png(fr, path):
    h, w = fr.shape[:2]
    s = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, w, h)
    s.write_to_png(path)


def sheet(m, path, cols=5, tw=480, at=0.6, times=None):
    """a contact sheet: one frame per shot (taken `at` of the way through it), with its time and name.
    With `times`, a strip of exactly those moments instead: the way to look at one move, frame by frame."""
    th = int(tw * C.H / C.W)
    if times:
        cells = [(t, f'{t:7.2f}s  {getattr(shot_at(t)[2], "__name__", "")}') for t in times]
    else:
        cells = [(t0 + (t1 - t0) * at, f'{i + 1:02d}  {t0:.2f}-{t1:.2f}s  {getattr(fn, "__name__", "")}') for i, (t0, t1, fn) in enumerate(m.SHOTS)]
    cols = max(1, min(cols, len(cells)))
    notes = [[] for _ in cells]
    if not times and getattr(m, 'READS', None) is not None:
        from . import expect
        for lines, group in zip(notes, expect._read_rows(m)):
            for start, label, size_name, _ in group:
                lines.append(f'{start:g}s  {size_name}  {label}')
    pad, lab = 12, 34
    # Expand only the row that needs the extra space.
    offsets = [pad]
    for i in range(0, len(cells), cols):
        extra = max(map(len, notes[i:i + cols])) * 20
        offsets.append(offsets[-1] + th + lab + pad + extra)
    W_, H_ = cols * (tw + pad) + pad, offsets[-1]
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    for i, (t, name) in enumerate(cells):
        fr = frame(min(t, m.DUR - 1e-3), tw / C.W)
        img = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])
        x, y = pad + (i % cols) * (tw + pad), offsets[i // cols]
        ctx.set_source_surface(img, x, y); ctx.paint()
        C.RS = 1.0
        size = min(15, 15 * (tw - 4) / max(1, C.text_w(name[:46], 15, 'mono')))      # a long name stays under its picture
        C.text(ctx, name[:46], x + 2, y + th + 24, size, (0.9, 0.9, 0.9, 1), 'mono', 'l')
        for j, note in enumerate(notes[i], 1):
            size = min(14, 14 * (tw - 4) / max(1, C.text_w(note, 14, 'mono')))
            C.text(ctx, note, x + 2, y + th + 24 + 20 * j, size, (0.69, 0.87, 0.95, 1), 'mono', 'l')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    s.write_to_png(path)
    return path


def seam_sheet(m, path, tw=320, steps=(0.0, 0.25, 0.5, 0.75, 1.0)):
    """the seam sheet: one row per seam (its kind and cut), five frames across it: the last frame before, a
    quarter, the middle, three quarters, the first frame after"""
    seams = getattr(m, '_seams', [])
    if not seams:
        raise SystemExit('this film has no SEAMS: every cut is a plain cut')
    th = int(tw * C.H / C.W)
    pad, lab = 10, 30
    cols = len(steps)
    W_, H_ = cols * (tw + pad) + pad + 220, len(seams) * (th + pad) + pad + lab
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W_, H_)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    C.RS = 1.0
    for j, st in enumerate(steps):
        C.text(ctx, f'{st:.0%}' if 0 < st < 1 else ('before' if st == 0 else 'after'), 220 + pad + j * (tw + pad) + tw / 2,
               lab - 8, 15, (0.7, 0.7, 0.7, 1), 'mono', 'c')
    for i, (t0, t1, tc, sm, a, b) in enumerate(seams):
        y = lab + pad + i * (th + pad)
        C.RS = 1.0
        C.text(ctx, sm.kind[:12], pad, y + th / 2 - 4, 20, (0.95, 0.95, 0.95, 1), 'mono', 'l')
        C.text(ctx, f'{tc:.2f}s  {sm.dur:g}s', pad, y + th / 2 + 24, 15, (0.7, 0.7, 0.7, 1), 'mono', 'l')
        for j, st in enumerate(steps):
            t = t0 - 1 / C.FPS if st == 0 else t1 if st == 1 else t0 + (t1 - t0) * st
            fr = frame(min(max(t, 0), m.DUR - 1e-3), tw / C.W)
            img = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])
            ctx.set_source_surface(img, 220 + pad + j * (tw + pad), y); ctx.paint()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    s.write_to_png(path)
    return path


# ---------- rendering ----------
def _chunk(args):
    path, f0, f1, scale, out, fps, crf, preset = (tuple(args) + (C.FPS, CRF, 'medium'))[:8]
    if _film is None:
        load(path)
    w, h = int(C.W * scale) // 2 * 2, int(C.H * scale) // 2 * 2
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{w}x{h}', '-r', str(fps),
                          '-i', '-', '-vf', TO_709, '-c:v', 'libx264', '-preset', preset, '-crf', str(crf), *AS_709, out + '.part.mp4'],
                         stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(frame(f / fps, scale)[:h, :w].tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f'ffmpeg failed on frames {f0}-{f1}')
    os.replace(out + '.part.mp4', out)
    return out


def audio_mix(m, out_path, tmp):
    """mix the film's AUDIO entries, its music BED and its sound-effect CUES to one file at -14 LUFS (a film with only
    a bed: music.BED_LUFS, quiet); returns None for a silent film"""
    entries = sounds(m)
    for line in check_audio(m):                 # a draft (--no-check, a preview) goes on without it, and says so
        print('AUDIO:' + line)
    entries = [e for e in entries if os.path.exists(os.path.join(m._dir, e['file']))]
    bed = getattr(m, 'BED', None)
    only_bed = bool(bed) and not entries
    if bed:
        from . import music
        o = dict(bed) if isinstance(bed, dict) else {}
        gain = o.pop('gain', -20)
        entries.append({'file': music.bed(m.DUR, os.path.join(tmp, 'bed.wav'), **o), 'gain': 0 if only_bed else gain})
    cues = getattr(m, 'CUES', None)
    if cues:
        from . import sfx
        entries.append({'file': sfx.render(cues, m.DUR, os.path.join(tmp, 'sfx.wav')), 'gain': getattr(m, 'SFX_DB', -14)})
    if not entries:
        return None
    cmd, parts = ['ffmpeg', '-v', 'error', '-y'], []
    for i, e in enumerate(entries):
        cmd += ['-i', os.path.join(m._dir, e['file'])]
        f = f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo'
        if e.get('skip'):
            f += f",atrim=start={e['skip']},asetpts=PTS-STARTPTS"
        if e.get('fade_in'):
            f += f",afade=t=in:d={e['fade_in']}"
        f += f",volume={e.get('gain', 0)}dB"
        if e.get('start'):
            f += f",adelay={int(e['start'] * 1000)}:all=1"
        if e.get('fade_out'):
            f += f",afade=t=out:st={m.DUR - e['fade_out']}:d={e['fade_out']}"
        parts.append(f + f'[a{i}]')
    mix = ''.join(f'[a{i}]' for i in range(len(entries))) + f'amix=inputs={len(entries)}:normalize=0:duration=longest,'
    if only_bed:
        from . import music
        lufs = music.BED_LUFS                 # a demo with only the bed (and maybe cues): quiet, under the picture
    else:
        lufs = -14
    mix += f'atrim=0:{m.DUR},afade=t=out:st={max(0.0, m.DUR - 0.4)}:d=0.4[mix]'
    raw = os.path.join(tmp, 'mix.wav')          # mixed once, then measured, then set to its loudness
    subprocess.run(cmd + ['-filter_complex', ';'.join(parts) + ';' + mix, '-map', '[mix]', '-ar', '48000', '-c:a', 'pcm_f32le', raw], check=True)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', f'{_loudness(raw, lufs)},apad=whole_dur={m.DUR}', '-t', str(m.DUR),
                    '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', out_path], check=True)
    return out_path


def _loudness(wav, lufs, tp=-1.5):
    """the ffmpeg filter that brings a mix to `lufs` with ONE gain for the whole film, and a limiter that holds the few
    peaks this would push over `tp`. loudnorm on its own rides the level as it goes: a quiet intro comes up and the
    chorus after it goes down, against how the song was mixed"""
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav, '-af', 'loudnorm=print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True, check=True).stderr
    d = json.loads(r[r.rindex('{'):r.rindex('}') + 1])
    loud, peak = float(d['input_i']), float(d['input_tp'])
    if not math.isfinite(loud) or not math.isfinite(peak):
        return 'anull'                          # silence has no loudness
    gain = f'volume={lufs - loud:.2f}dB'
    if peak + lufs - loud <= tp:
        return gain
    return f'{gain},aresample=192000,alimiter=limit={10 ** (tp / 20):.4f}:attack=5:release=80:level=disabled,aresample=48000'


def render(path, m, out, scale=1.0, t0=0.0, t1=None, jobs=None, fps=None, crf=None, preset='medium'):
    """the frames in parallel chunks, then the sound; fps, crf and preset are lowered only by a preview (preview.py)"""
    t1 = m.DUR if t1 is None else t1
    fps, crf = fps or C.FPS, CRF if crf is None else crf
    f0, f1 = int(round(t0 * fps)), int(round(t1 * fps))
    jobs = jobs or os.cpu_count() or 1
    n = max(1, min(jobs * 2, (f1 - f0) // 60 or 1))
    edges = np.linspace(f0, f1, n + 1).astype(int)
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = tempfile.mkdtemp(prefix='mk_', dir=os.path.dirname(out))
    try:
        # the sound first: it takes seconds, and a bad cue should stop the render before the frames are drawn
        audio = audio_mix(m, os.path.join(tmp, 'audio.m4a'), tmp) if (t0 == 0 and t1 == m.DUR) else None
        tasks = [(path, int(a), int(b), scale, os.path.join(tmp, f'c{i:03d}.mp4'), fps, crf, preset) for i, (a, b) in enumerate(zip(edges, edges[1:]))]
        with mp.get_context('fork').Pool(jobs) as pool:
            parts = pool.map(_chunk, tasks)
        with open(os.path.join(tmp, 'list.txt'), 'w') as f:
            f.write(''.join(f"file '{p}'\n" for p in parts))
        video = os.path.join(tmp, 'video.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', os.path.join(tmp, 'list.txt'), '-c', 'copy', video], check=True)
        if audio:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-i', audio, '-c', 'copy', '-movflags', '+faststart', out], check=True)
        else:
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-c', 'copy', '-movflags', '+faststart', out], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return out


def _seconds(path):
    """how long a video lasts: its picture, not the few ms of sound that may run past it"""
    def ask(what, *pick):
        return subprocess.run(['ffprobe', '-v', 'error', *pick, '-show_entries', f'{what}=duration', '-of', 'csv=p=0', path],
                              capture_output=True, text=True, check=True).stdout.strip()
    try:
        return float(ask('stream', '-select_streams', 'v:0'))
    except ValueError:                          # some containers only say it for the whole file
        return float(ask('format'))


def _has_sound(path):
    """whether a file has a sound stream"""
    return bool(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', path],
                               capture_output=True, text=True, check=True).stdout.strip())


def ends(src, fade_in, fade_out, crf=CRF, preset='medium'):
    """The film's fades (fades(m)): the delivered file opens from black and closes to black, picture and sound
    together, over those seconds. Applied to the rendered file after the checks and the forensics, so frame 1 is
    still checked as the hook and the fade is never mistaken for a dip"""
    dur = _seconds(src)
    vf, af = [], []
    if fade_in:
        vf.append(f'fade=t=in:st=0:d={fade_in}'); af.append(f'afade=t=in:st=0:d={fade_in}')
    if fade_out:
        st = max(0.0, dur - fade_out)
        vf.append(f'fade=t=out:st={st:.3f}:d={fade_out}'); af.append(f'afade=t=out:st={st:.3f}:d={fade_out}')
    if not vf:
        return src
    tmp = src[:-4] + '.ends.mp4'
    sound = ['-af', ','.join(af), '-c:a', 'aac', '-b:a', '256k'] if _has_sound(src) else []
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', ','.join(vf), *sound, '-c:v', 'libx264',
                    '-preset', preset, '-crf', str(crf), *AS_709, '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, src)
    return src


def size_copy(src, dst, max_mb):
    """a copy of the same picture size that fits under max_mb (two-pass H.264): for messengers and upload limits.
    A master already under the limit is copied as it is (a re-encode to the limit would make it larger)"""
    if os.path.getsize(src) / 1024 / 1024 < max_mb:
        shutil.copyfile(src, dst)
        return dst, os.path.getsize(dst) / 1024 / 1024
    dur = _seconds(src)
    total = max_mb * 8 * 1024 * 1024 * 0.965 / dur
    v = int(total - 132_000)
    if v < 100_000:
        raise SystemExit(f'{max_mb:g} MiB is too small for {dur:.0f} s of film: about {(232_000 * dur) / 8 / 1024 / 1024 / 0.965:.0f} MiB is the least')
    log = dst + '.2pass'
    base = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-c:v', 'libx264', '-preset', 'slow', '-b:v', str(v), *AS_709, '-passlogfile', log]
    subprocess.run(base + ['-pass', '1', '-an', '-f', 'mp4', os.devnull], check=True)
    subprocess.run(base + ['-pass', '2', '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', dst], check=True)
    for f in os.listdir(os.path.dirname(os.path.abspath(dst))):
        if f.startswith(os.path.basename(log)):
            os.remove(os.path.join(os.path.dirname(os.path.abspath(dst)), f))
    mb = os.path.getsize(dst) / 1024 / 1024
    if mb >= max_mb:
        raise SystemExit(f'{dst} is {mb:.1f} MiB, over the {max_mb} MiB limit')
    return dst, mb


def main():
    ap = argparse.ArgumentParser(description='check and render a motionkit film')
    ap.add_argument('film')
    ap.add_argument('--check', action='store_true', help='run the checks and stop')
    ap.add_argument('--every', type=float, help='check step in seconds (default: every frame)')
    ap.add_argument('--sheet', help='write a contact sheet PNG: one frame per shot, or the --frames times')
    ap.add_argument('--seams', help='write the seam sheet PNG: five frames across every transition')
    ap.add_argument('--frames', help='times in seconds, comma separated: saved as PNGs, or tiled when --sheet is given')
    ap.add_argument('--cols', type=int, default=5, help='columns of the contact sheet')
    ap.add_argument('--tw', type=int, default=480, help='width of one picture on the contact sheet')
    ap.add_argument('--parts', action='store_true', help='cut a tall --sheet or --seams into short, wide pictures to send to a person')
    ap.add_argument('--png', default='out/frame', help='prefix for --frames')
    ap.add_argument('--out', help='render to this .mp4')
    ap.add_argument('--scale', type=float, default=1.0, help='0.5 renders at half size (a quick look)')
    ap.add_argument('--from', dest='t0', type=float, default=0.0)
    ap.add_argument('--to', dest='t1', type=float)
    ap.add_argument('--max-mb', type=float, help='also write <out>-small.mp4 under this many MiB')
    ap.add_argument('--no-check', action='store_true', help='render without the checks (a draft only)')
    ap.add_argument('--no-forensics', action='store_true', help='skip the checks on the rendered file (a draft only)')
    ap.add_argument('--jobs', type=int)
    a = ap.parse_args()
    if a.out and not a.out.lower().endswith('.mp4'):
        ap.error(f'--out {a.out}: the film is an .mp4 file')
    path = os.path.abspath(a.film)
    m = load(path)

    def pieces(p):
        return sheets.split(p) if a.parts else [p]
    times = [float(v) for v in a.frames.split(',')] if a.frames else None
    if a.seams:
        print(*pieces(seam_sheet(m, a.seams)), sep='\n')
    if a.sheet:
        print(*pieces(sheet(m, a.sheet, a.cols, a.tw, times=times)), sep='\n')
    elif a.frames:
        os.makedirs(os.path.dirname(os.path.abspath(a.png)), exist_ok=True)
        for t in times:
            p = f'{a.png}_{t:07.2f}.png'
            save_png(frame(t, a.scale), p); print(p)
    if a.check and (a.t0 or a.t1 is not None):
        ap.error('--check looks at the whole film: --from and --to are for a render')
    if a.check:
        sys.exit(1 if run_checks(path, m, a.every, a.jobs) else 0)
    if a.out:
        if not a.no_check and run_checks(path, m, a.every, a.jobs, quiet=True):
            sys.exit('not rendered: fix the findings above (or pass --no-check for a draft)')
        t = time.time()
        out = render(path, m, a.out, a.scale, a.t0, a.t1, a.jobs)
        print(f'{out}  {os.path.getsize(out) / 1024 / 1024:.1f} MiB  rendered in {time.time() - t:.0f}s')
        found = []
        if a.t0 == 0 and a.t1 is None and not a.no_forensics:
            from . import forensics                 # the rendered file itself: pops, jumps, freezes, dips, sound sync
            found = forensics.check(out, m)
        f = fades(m)
        if any(f) and a.t0 == 0 and a.t1 is None:
            ends(out, *f)
            print(f'  ends: fades in over {f[0]:g} s and out over {f[1]:g} s (picture and sound)')
        if a.max_mb:
            dst, mb = size_copy(out, out[:-4] + '-small.mp4', a.max_mb)
            print(f'{dst}  {mb:.1f} MiB')
        if found:
            sys.exit('rendered, but not ready to deliver: fix the forensics findings above, or list a meant one in '
                     'FORENSICS = [(t0, t1, "why")]')


if __name__ == '__main__':
    main()
