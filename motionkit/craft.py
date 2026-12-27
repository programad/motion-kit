"""The craft checks: faults that an outside review of three demo reels found and that every other check passed
(docs/REVIEW.md). Each turns one rule into a number, and each has a self-test that proves it catches its broken case.

  END       The words on screen at the end land and hold: every word on the last frame is whole on screen, at
            rest and at full strength for at least END_HOLD seconds before the end (before the fade to black:
            render.fades). A title that lands 0.6 s before the end is never read.
  LABELS    No words ride through a seam. While a designed seam (SEAMS) lays two shots together, the words of the
            outgoing shot and the words of the incoming one never show at once in the same place (two headings
            cross-fading into noise), and the seam never carries words across the frame edge (a heading pushed off
            the top by a push, a slide or a spin). Words in the film's `overlay` are drawn above the seam and are
            never in question: that is the fix, or fade the words out before the seam and in after it.
  BOARD     The film's folder has a storyboard.csv that passes `python -m motionkit.storyboard` with the film's
            shots.
  SEAM      A film longer than SEAM_FROM seconds has at least one designed seam (SEAMS).
  RANDOM    Every random number of an item is drawn before the item can be skipped. Items share one seeded generator, so
            a number drawn after a possible skip gives later items different numbers. It also checks conditional
            expressions and short-circuit reads. It reads the film's own code (the .py files of its folder). A skip that is the
            same on every frame says so in a comment on its line: `# the same every frame`.
  STANDINS  A grey stand-in (scenes.standin) is for review sheets. In a film, one drawn at the cast's size
            (STANDIN of the tallest person in the frame, or of a person in a wide when no one is drawn) reads as an
            unfinished person: draw the person (figure.person, look.character) or keep the stand-in small and far.
            It sees only scenes.standin: a scene's own crowd figures (a waiting passenger, a queue) are not seen
            until they are drawn through one call that says what they are, so it is not in LANDED.
  BOARD and STANDINS run on request (--only board,standins); BOARD waits for every example to have a storyboard.

    python -m motionkit.craft film.py [film.py ...]   # the craft checks; exits 1 on a finding
    python -m motionkit.craft film.py --only end,labels
    python -m motionkit.craft --selftest              # each check catches its broken case

`python -m motionkit.render film.py --check` runs the checks that have landed (LANDED; render.run_checks).
"""
import argparse, ast, atexit, contextlib, glob, math, os, shutil, sys, tempfile, types
import numpy as np
import cairo
from . import core as C

END_HOLD = 1.5      # s: the last words are whole, at rest and at full strength this long before the end
END_STEP = 1 / 15   # s between the samples of the end check
REST = 2.0          # px: words whose box moves less than this from one sample to the next are at rest ...
JITTER = 24.0       # px: ... and words this near their last place (or a quarter of their height) have landed: a
                    # camera shake or a bob after the landing does not undo it, an entrance from farther does
STRENGTH = 0.8      # share of their final contrast that the last words show when the hold starts
MEASURE = 0.25      # scale of the measuring pass (boxes come back in full-size pixels)

SEAM_AT = (0.15, 0.3, 0.45, 0.55, 0.7, 0.85)    # where in each seam the label check looks
LAY = 0.25          # scale the two shots are laid together at, to see where their words land
SHOWS = 0.3         # a pixel of a word shows when at least this share of the word reaches the screen there
DOUBLE = 0.12       # words of both shots that show at once over this share of the smaller one read as noise
SAME = 8.0          # px: the same words within this of the same place on both sides are one label, not two
EDGE = 6.0          # px: words this close to the frame edge in their own shot are already at the edge

SEAM_FROM = 20.0    # s: a film longer than this has at least one designed seam
STANDIN = 0.6       # a stand-in this share of the tallest person in the frame (or of the screen) is at cast size
STANDIN_STEP = 0.5  # s between the samples of the stand-in check
CAST_H = 0.4        # of the screen height: a person in a wide (a scene's person_h), when no one else is in the frame


# ---------- measuring ----------
_RENDER = None      # the render module that loaded the film (run(via=...)), else motionkit.render


def _render():
    """the render module that holds the film being checked"""
    if _RENDER is not None:
        return _RENDER
    from . import render
    return render


def _measure(t, paint, scale=MEASURE):
    """draw with `paint(ctx)` without pixels and return what logged itself, [(box, tag, is_words)], boxes in full-size
    pixels. Words are what core.text (and any call with words=True) logged; the rest are pictures (core.log_box)"""
    rs = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    ctx = cairo.Context(rs)
    ctx.scale(scale, scale)
    marks, orig = set(), C.log_box

    def log_box(ctx_, x, y, w, h, tag, words=False):
        n = len(C.LOG) if C.LOG is not None else None
        orig(ctx_, x, y, w, h, tag, words)
        if words and n is not None and C.LOG is not None and len(C.LOG) > n:
            marks.add(n)

    C.RS, C.LOG, C.SPILL, C._HOLD[:] = scale, [], [], []
    C._ROOM.clear()
    C.log_box = log_box                     # core.text looks log_box up in core at each call
    try:
        C.T = t
        paint(ctx)
        log = C.LOG
    finally:
        C.log_box = orig
        C.LOG, C.SPILL = None, []
        C._HOLD[:] = []
        C._ROOM.clear()
    rs.finish()
    return [((a / scale, b / scale, c / scale, d / scale), tag, i in marks) for i, (a, b, c, d, tag) in enumerate(log)]


def words_at(t, shot=None):
    """the words drawn at t, [(box, words)] in full-size pixels: the whole frame (overlay included), or with `shot`
    that shot alone, held in its own camera as a seam draws it"""
    render = _render()
    if shot is None:
        paint = lambda ctx: render.draw(ctx, t)
    else:
        def paint(ctx):
            render._draw_shot(ctx, shot, t, True)
            C.CAMERA = getattr(render._film, 'CAM', None)
    return [(b, tag) for b, tag, w in _measure(t, paint) if w and str(tag).strip()]


def _visible(b):
    """at least half of the box is on the screen"""
    area = max(1.0, (b[2] - b[0]) * (b[3] - b[1]))
    vis = max(0.0, min(b[2], C.W) - max(b[0], 0)) * max(0.0, min(b[3], C.H) - max(b[1], 0))
    return vis / area >= 0.5


def _whole(b, tol=1.0):
    """the whole box is on the screen"""
    return b[0] >= -tol and b[1] >= -tol and b[2] <= C.W + tol and b[3] <= C.H + tol


def _near(b, c):
    """the largest distance between two boxes' edges"""
    return max(abs(b[i] - c[i]) for i in range(4))


def _frame(t, scale):
    render = _render()
    return render.frame(min(max(t, 0.0), render._film.DUR - 1e-3), scale, finish=False)


def _contrast(fr, b, scale):
    """how strongly the box stands out: the spread of its brightness (95th less 5th percentile)"""
    h, w = fr.shape[:2]
    x0, y0 = max(0, int(b[0] * scale) - 1), max(0, int(b[1] * scale) - 1)
    x1, y1 = min(w, int(math.ceil(b[2] * scale)) + 1), min(h, int(math.ceil(b[3] * scale)) + 1)
    if x1 - x0 < 2 or y1 - y0 < 2:
        return 0.0
    px = fr[y0:y1, x0:x1, :3].astype(np.float32)
    lum = 0.11 * px[..., 0] + 0.59 * px[..., 1] + 0.3 * px[..., 2]
    return float(np.percentile(lum, 95) - np.percentile(lum, 5))


# ---------- END: the last words land and hold ----------
def _camera_moves(m, t0, t1):
    """the film's camera moves, punches or shakes between t0 and t1: words that move with it have not left their place"""
    cam = getattr(m, 'CAM', None)
    if cam is None:
        return False
    return not cam.still(t0) or not cam.still(t1) or max(abs(a - b) for a, b in zip(cam.view(t0), cam.view(t1))) > 1e-3


def check_end(m, hold=END_HOLD):
    """the words on the last frame (before the fade to black) are whole on screen, at rest and at full strength for
    at least `hold` seconds before the end; returns the finding lines"""
    from .render import fades
    fade = fades(m)[1]
    t_end = m.DUR - max(fade, 1.0 / C.FPS)
    need = t_end - hold
    if need <= 0:
        return []
    n = int(math.ceil(hold / END_STEP))
    times = [t_end - hold * i / n for i in range(n + 1)]            # from the end back to `need`
    seen = {times[0]: words_at(times[0])}
    end = f'the fade to black at {t_end:.2f}s' if fade else f'the end ({m.DUR:.2f}s)'
    bad, kept = [], []
    for box, tag in seen[times[0]]:
        if not _visible(box):
            continue
        if not _whole(box):
            bad.append(f'  {tag!r} is cut by the frame edge at {end}: the last words sit whole on the screen')
            continue
        cur, landed, how, later = box, times[0], 'arrives', times[0]
        for s in times[1:]:
            if s not in seen:
                seen[s] = words_at(s)
            same = [b for b, tg in seen[s] if tg == tag]
            prev = min(same, key=lambda b: _near(b, cur)) if same else None
            settled = _near(prev, cur) <= REST or _near(prev, box) <= max(JITTER, 0.25 * (box[3] - box[1])) \
                or _camera_moves(m, s, later) if prev is not None else False
            later = s
            if prev is None or not _whole(prev) or not settled:
                how = 'arrives' if prev is None else 'comes to rest' if _whole(prev) else 'comes whole on screen'
                break
            cur, landed = prev, s
        if landed > need + 1e-6:
            bad.append(f'  {tag!r} {how} at {landed:.2f}s and holds {t_end - landed:.2f} s before {end}: land the last '
                       f'words by {need:.2f}s ({hold:g} s to read them), or end the film later')
        else:
            kept.append((box, tag))
    if kept:                                                        # at rest by `need`: at full strength too?
        a, b = _frame(need, 0.5), _frame(t_end, 0.5)
        for box, tag in kept:
            c0, c1 = _contrast(a, box, 0.5), _contrast(b, box, 0.5)
            if c1 > 8 and c0 < STRENGTH * c1:
                bad.append(f'  {tag!r} shows at {c0 / c1:.0%} of its final strength at {need:.2f}s ({hold:g} s before '
                           f'{end}): it is still fading in; have it at full strength by {need:.2f}s')
    return bad


# ---------- LABELS: no words ride through a seam ----------
def _shot_px(shot, t, s):
    """one shot alone at t, held in its own camera as a seam draws it: (h, w, 4) uint8 at scale s"""
    render = _render()
    w, h = int(C.W * s), int(C.H * s)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.scale(s, s)
    C.RS, C.LOG, C.T = s, None, t
    render._draw_shot(ctx, shot, t, True)
    C.CAMERA = getattr(render._film, 'CAM', None)
    surf.flush()
    return np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w].copy()


def _pattern(px, s):
    """a picture as the seam gets it from the renderer: a pattern whose matrix is the render scale"""
    h, w = px.shape[:2]
    surf = cairo.ImageSurface.create_for_data(bytearray(np.ascontiguousarray(px).tobytes()), cairo.FORMAT_ARGB32, w, h)
    p = cairo.SurfacePattern(surf)
    p.set_matrix(cairo.Matrix(xx=s, yy=s))
    return p


def _lay(sm, t, tc, A, B, s):
    """the seam laying pictures A and B together at t, as int16 pixels (a fresh copy of each: a whip smears its own)"""
    h, w = A.shape[:2]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    ctx.scale(s, s)
    C.RS = s
    ctx.save()
    sm.draw(ctx, t, tc, _pattern(A, s), _pattern(B, s))
    ctx.restore()
    surf.flush()
    return np.ndarray((h, surf.get_stride() // 4, 4), np.uint8, surf.get_data())[:, :w].astype(np.int16)


def _marked(px, box, s):
    """the picture with the words' box changed by exactly 128 in every colour (lighter where dark, darker where light):
    where that change reaches the screen, and how much of it, is where the seam shows those words"""
    h, w = px.shape[:2]
    x0, y0 = max(0, int(math.floor(box[0] * s))), max(0, int(math.floor(box[1] * s)))
    x1, y1 = min(w, int(math.ceil(box[2] * s))), min(h, int(math.ceil(box[3] * s)))
    out = px.copy()
    if x1 <= x0 or y1 <= y0:
        return out, 0
    reg = out[y0:y1, x0:x1]
    col = reg[..., :3].astype(np.int16)
    flip = np.where(col < 128, col + 128, col - 128).astype(np.uint8)
    solid = (reg[..., 3] == 255)[..., None]
    reg[..., :3] = np.where(solid, flip, reg[..., :3])
    return out, int(solid.sum())


def _shows(sm, t, tc, A, B, base, box, side, s):
    """where on the screen the seam shows the words in `box` of picture `side` ('A' or 'B'), 0..1 per pixel, and how
    many pixels the words cover in their own picture"""
    mk, n = _marked(A if side == 'A' else B, box, s)
    if n == 0:
        return None, 0
    lay = _lay(sm, t, tc, mk, B, s) if side == 'A' else _lay(sm, t, tc, A, mk, s)
    return np.clip(np.abs(lay - base)[..., :3].max(axis=2) / 128.0, 0, 1), n


def check_labels(m, at=SEAM_AT, s=LAY):
    """no words ride through a seam: the words of both shots never show at once in one place, and a seam never carries
    words across the frame edge; returns the finding lines"""
    bad, said = [], set()
    for t0, t1, tc, sm, a, b in getattr(m, '_seams', []):
        for u in at:
            t = t0 + (t1 - t0) * u
            wa = [(bx, tg) for bx, tg in words_at(t, a) if _visible(bx)]
            wb = [(bx, tg) for bx, tg in words_at(t, b) if _visible(bx)]
            if not wa and not wb:
                continue
            A, B = _shot_px(a, t, s), _shot_px(b, t, s)
            base = _lay(sm, t, tc, A, B, s)
            fa = [(bx, tg, *_shows(sm, t, tc, A, B, base, bx, 'A', s)) for bx, tg in wa]
            fb = [(bx, tg, *_shows(sm, t, tc, A, B, base, bx, 'B', s)) for bx, tg in wb]
            for side, group in (('outgoing', fa), ('incoming', fb)):
                for bx, tg, f, _ in group:
                    if f is None:
                        continue
                    inside = bx[0] >= EDGE and bx[1] >= EDGE and bx[2] <= C.W - EDGE and bx[3] <= C.H - EDGE
                    on = f >= SHOWS
                    rim = on[0].any() or on[-1].any() or on[:, 0].any() or on[:, -1].any()
                    key = (tc, 'edge', side, tg)
                    if inside and rim and key not in said:
                        said.add(key)
                        bad.append(f'  the {sm.kind} seam at {tc:.2f}s carries the {side} words {str(tg)[:40]!r} across '
                                   f'the frame edge ({t:.2f}s): draw them in the overlay, above the seam, or fade them '
                                   f'out before it')
            for ba, ta, ga, na in fa:
                for bb, tb, gb, nb in fb:
                    if ga is None or gb is None or (ta == tb and _near(ba, bb) <= SAME):
                        continue                                    # the same label on both sides is one label
                    both = int(((ga >= SHOWS) & (gb >= SHOWS)).sum())
                    small = max(1, min(na, nb))
                    key = (tc, 'both', ta, tb)
                    if both >= DOUBLE * small and key not in said:
                        said.add(key)
                        bad.append(f'  the {sm.kind} seam at {tc:.2f}s shows {str(ta)[:30]!r} (outgoing) and '
                                   f'{str(tb)[:30]!r} (incoming) at once over {both / small:.0%} of the smaller '
                                   f'({t:.2f}s): draw the words in the overlay, above the seam, or fade them out before it')
    return bad


# ---------- BOARD: a storyboard, and a seam in a longer film ----------
def check_board(m):
    """the film's folder has a storyboard.csv that passes the storyboard check with the film's shots; returns the
    finding lines"""
    from . import storyboard
    bad = []
    path = os.path.join(getattr(m, '_dir', '.'), 'storyboard.csv')
    if not os.path.exists(path):
        bad.append(f'  no storyboard.csv beside the film: copy examples/blank/storyboard.csv, one row per shot, and pass '
                   f'python -m motionkit.storyboard storyboard.csv --film <film.py>')
    else:
        try:
            found = storyboard.check(storyboard.load(path), m.SHOTS)
        except Exception as e:
            found = [f'  the storyboard cannot be read: {type(e).__name__}: {e}']
        bad += [f'  storyboard.csv:{line}' for line in found]
    return bad


def check_seam(m):
    """a film over SEAM_FROM seconds has at least one designed seam; returns the finding lines"""
    if m.DUR > SEAM_FROM + 1e-6 and not getattr(m, '_seams', None):
        return [f'  {m.DUR:.1f} s and every cut is a plain cut: a film over {SEAM_FROM:g} s has at least one designed '
                f'seam (SEAMS, motionkit/transitions.py) where the story turns or the place changes']
    return []


# ---------- RANDOM: every random number of an item is drawn before the item can be skipped ----------
DRAWS = {'uniform', 'random', 'choice', 'gauss', 'randint', 'randrange', 'triangular', 'normal', 'sample'}
CLOCK = {'t', 'k', 'lt', 'tt', 'p'}         # a function that takes one of these is drawn again every frame
STEADY = 'same every frame'                 # in a comment on the line of a skip that never changes during a film


def _late_in_loop(loop, text):
    """Lines where skipping a shared draw can change the next item's random numbers."""
    own = {x.id for s in ast.walk(loop) if isinstance(s, ast.Assign) for x in s.targets if isinstance(x, ast.Name)}
    index = {n.id for n in ast.walk(loop.target) if isinstance(n, ast.Name)} if isinstance(loop, ast.For) else set()
    skipped, lines = False, []

    def shared(n):
        return (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in DRAWS
                and isinstance(n.func.value, ast.Name) and n.func.value.id not in own)

    if not any(shared(n) for n in ast.walk(loop)):
        return []

    def changes(test):
        return (STEADY not in text[test.lineno - 1]
                and any(isinstance(n, ast.Name) and n.id not in index for n in ast.walk(test)))

    def single_draw(expr):
        # Arithmetic around the draw can vary. Both ranges in vfx.rays and both tree placements
        # in the timeline consume one number each. Nested choices and variable-cost draws need review.
        calls = []
        for n in ast.walk(expr):
            if isinstance(n, (ast.IfExp, ast.BoolOp, ast.Compare, ast.comprehension, ast.Lambda)):
                return None
            if shared(n):
                calls.append(n.func)
        if len(calls) == 1 and calls[0].attr in ('uniform', 'random'):
            return calls[0].value.id, calls[0].attr
        return None

    def scan(node, optional=False, nested=False):
        nonlocal skipped
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda, ast.GeneratorExp)):
            return  # deferred code has its own control flow
        if isinstance(node, (ast.For, ast.While)):
            if not (optional or skipped):
                return  # this loop will have its own pass
            nested = True
        if isinstance(node, (ast.Continue, ast.Break)) and optional and not nested:
            skipped = True
        elif isinstance(node, (ast.If, ast.IfExp)):
            scan(node.test, optional, nested)  # the condition itself runs even when false
            varying = STEADY not in text[node.lineno - 1] and changes(node.test)
            if isinstance(node, ast.IfExp):
                left = single_draw(node.body)
                if left and left == single_draw(node.orelse):
                    varying = False
                branches = (node.body, node.orelse)
            else:
                branches = node.body + node.orelse
            for part in branches:
                scan(part, optional or varying, nested)
        elif isinstance(node, ast.BoolOp):
            for part in node.values:
                scan(part, optional, nested)
                # Only later operands can be skipped by this one.
                optional = optional or changes(part)
        else:
            if (optional or skipped) and shared(node):
                lines.append(node.lineno)
            for child in ast.iter_child_nodes(node):
                scan(child, optional, nested)

    for statement in loop.body:
        scan(statement)
    return lines


def late_draws(source):
    """Return (function, line) pairs for shared random draws that can move between items."""
    text, out = source.splitlines(), []

    def loops(body):
        for child in ast.iter_child_nodes(body):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(child, (ast.For, ast.While)):
                yield child
            yield from loops(child)

    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, ast.FunctionDef):
            continue
        args = fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs
        if CLOCK & {arg.arg for arg in args}:
            for loop in loops(fn):
                out.extend((fn.name, line) for line in _late_in_loop(loop, text))
    return list(dict.fromkeys(out))


def check_random(m):
    """no random number in the film's own code is drawn after an item may be skipped; returns the finding lines"""
    bad = []
    for path in sorted(glob.glob(os.path.join(glob.escape(m._dir), '*.py'))):
        with open(path, encoding='utf-8') as f:
            source = f.read()
        bad += [f'  {os.path.basename(path)}:{line}  {fn}: a random number is drawn after an item may be skipped, so the '
                f'later items jump when one goes: draw all of an item\'s numbers first' for fn, line in late_draws(source)]
    return bad


# ---------- STANDINS: no grey stand-in at the cast's size in a film ----------
@contextlib.contextmanager
def _people(found):
    """while drawing: note every person (figure.draw) and every grey stand-in (scenes.standin) with its size and
    feet in full-size screen pixels: found['people'] [(height, x, feet)], found['standins'] [(height, x, y, kind)]"""
    from . import figure, scenes
    draw0, stand0 = figure.draw, scenes.standin

    def per_px(ctx):
        return math.hypot(*ctx.user_to_device_distance(0, 1)) / (C.RS or 1.0)

    def draw(cr, rig, *a, **k):
        try:
            head = cr.user_to_device(*rig.screen('headC'))
            feet = [cr.user_to_device(*rig.screen(n)) for n in ('heelR', 'heelL', 'toeR', 'toeL')]
            low = max(p[1] for p in feet)
            rs = C.RS or 1.0
            found['people'].append(((low - head[1]) / 0.9 / rs, head[0] / rs, low / rs))
        except Exception:
            pass
        return draw0(cr, rig, *a, **k)

    def standin(ctx, x, y, h, kind='bust'):
        px, py = ctx.user_to_device(x, y)
        rs = C.RS or 1.0
        found['standins'].append((h * per_px(ctx), px / rs, py / rs, kind))
        return stand0(ctx, x, y, h, kind)

    figure.draw, scenes.standin = draw, standin
    try:
        yield found
    finally:
        figure.draw, scenes.standin = draw0, stand0


def check_standins(m, step=STANDIN_STEP):
    """no grey stand-in at the cast's size: one STANDIN of the tallest person in the frame, or of a person in a wide
    (CAST_H) when no person is drawn, is a finding; returns the finding lines"""
    render = _render()
    bad, said = [], set()
    for t in np.arange(0, m.DUR, step):
        t = float(t)
        found = {'people': [], 'standins': []}
        with _people(found):
            try:
                _measure(t, lambda ctx: render.draw(ctx, t))
            except Exception:
                continue
        if not found['standins']:
            continue
        tall = max((p[0] for p in found['people']), default=0.0)
        ref, who = (tall, f'the tallest person ({tall:.0f} px)') if tall > 0 else \
            (CAST_H * C.H, f'a person in a wide ({CAST_H * C.H:.0f} px; nobody else is drawn)')
        for h, x, y, kind in found['standins']:
            onscreen = -h < x < C.W + h and 0 < y < C.H + h
            if onscreen and h >= STANDIN * ref:
                key = (round(x / 40), round(y / 40), kind, render.shot_at(t)[0])
                if key not in said:
                    said.add(key)
                    bad.append(f'  {t:7.2f}s  a grey stand-in ({kind}, {h:.0f} px tall at x={x:.0f}) is {h / ref:.0%} '
                               f'of {who}: in a film draw the person (figure.person, look.character), or keep '
                               f'stand-ins under {STANDIN:.0%} of the cast, small and far')
    return bad


# ---------- all of them ----------
CHECKS = {'end': ('END CHECK', check_end), 'labels': ('LABEL SEAM CHECK', check_labels),
          'board': ('STORYBOARD CHECK', check_board), 'seam': ('SEAM FLOOR CHECK', check_seam),
          'random': ('RANDOM CHECK', check_random), 'standins': ('STAND-IN CHECK', check_standins)}
LANDED = ('end', 'labels', 'seam', 'random')     # the ones `render --check` runs: every example film passes them


def run(m, only=None, via=None):
    """the craft checks on a loaded film (render.load): [(heading, finding lines)] for the checks asked. via: the render
    module that loaded the film, when it is not motionkit.render itself (`python -m motionkit.render` runs as __main__)"""
    global _RENDER
    _RENDER = via
    out = []
    for name in only or CHECKS:
        head, fn = CHECKS[name]
        try:
            lines = fn(m)
        except Exception as e:
            lines = [f'  the check cannot run: {type(e).__name__}: {e}']
        out.append((head, lines))
    return out


# ---------- the self-test: each check catches its broken case ----------
def _toy(shots, dur, seams=None, overlay=None, fades=None, folder=None, cam=None):
    """a made-up film on the blank brand, loaded into the renderer"""
    global _RENDER
    from . import render, style
    _RENDER = None
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(os.path.join(here, 'examples', 'blank', 'brand.json'))
    if folder is None:                  # a folder of its own, gone when the process ends
        folder = tempfile.mkdtemp(prefix='mk_craft_')
        atexit.register(shutil.rmtree, folder, True)
    m = types.SimpleNamespace(DUR=dur, SHOTS=sorted(shots, key=lambda s: s[0]), SEAMS=seams or {}, _dir=folder)
    if overlay:
        m.overlay = overlay
    m.FADES = fades                     # None: no fade, whatever the kit's default is
    if cam is not None:
        m.CAM = cam
    render._film = m
    render.prepare(m)
    return m


def _heading(ctx, s, x, y, a=1.0):
    """a heading pill with its words, as the demo reels draw them"""
    from . import look
    if a <= 0.01:
        return
    w = C.text_w(s, 54) + 60
    look.block(ctx, lambda: C.rrect(ctx, x - w / 2, y - 48, w, 72, 36), C.alpha(look.S().ink, a), shadow=False,
               outline=False)
    C.text(ctx, s, x, y, 54, C.alpha(look.S().paper, a))


def selftest():
    """run every check on made-up films, broken and sound: the lines that say what a check missed or wrongly found"""
    from . import look, transitions as tr
    fails = []

    def plain(col):
        def bg(ctx, t):
            look.backdrop(ctx, t, col)
            look.block(ctx, lambda: ctx.arc(400 + 300 * math.sin(t), 700, 160, 0, C.TAU), 'accent', shadow=False)
        return bg

    def expect(name, lines, want):
        if bool(lines) != want:
            fails.append(f'{name}: {"not caught" if want else "wrongly found: " + "; ".join(x.strip() for x in lines)}')

    # END: a title that lands late, slides in late, fades in late, sits half off the frame, or lands in the fade
    bg = plain('bg')

    def end_film(title, fades=None, cam=None):
        return _toy([(0, 4.0, lambda ctx, t: (bg(ctx, t), title(ctx, t)))], 4.0, fades=fades, cam=cam)

    on = lambda t0: (lambda ctx, t: _heading(ctx, 'THE END', C.W / 2, 540) if t >= t0 else None)
    expect('END sound: lands at 1.0 s', check_end(end_film(on(1.0))), False)
    expect('END broken: lands at 3.2 s', check_end(end_film(on(3.2))), True)
    expect('END broken: slides in until 3.5 s', check_end(end_film(
        lambda ctx, t: _heading(ctx, 'THE END', C.W / 2 + 600 * (1 - C.out_cubic(C.clamp((t - 1.5) / 2.0))), 540))), True)
    expect('END sound: lands at 1.0 s, then a camera shake at 3.6 s', check_end(end_film(
        lambda ctx, t: _heading(ctx, 'THE END', C.W / 2 + 14 * math.sin(t * 60) * (t > 3.6), 540) if t >= 1.0 else None)),
        False)
    expect('END broken: fades in until 3.4 s', check_end(end_film(
        lambda ctx, t: _heading(ctx, 'THE END', C.W / 2, 540, 0.25 + 0.75 * C.clamp((t - 1.0) / 2.4)))), True)
    from .camera import Camera
    expect('END sound: lands at 1.0 s, then a camera punch at 3.5 s', check_end(end_film(
        lambda ctx, t: _heading(ctx, 'THE END', 420, 160) if t >= 1.0 else None, cam=Camera().punch(3.5, 0.12))), False)
    expect('END broken: lands at 3.2 s under a camera punch', check_end(end_film(
        lambda ctx, t: _heading(ctx, 'THE END', 420, 160) if t >= 3.2 else None, cam=Camera().punch(3.5, 0.12))), True)
    expect('END broken: half off the right edge', check_end(end_film(
        lambda ctx, t: _heading(ctx, 'THE END', C.W - 40, 540))), True)
    expect('END broken: lands at 1.8 s, fades out from 3.0 s', check_end(end_film(on(1.8), fades=(0, 1.0))), True)
    expect('END sound: lands at 1.8 s, no fade', check_end(end_film(on(1.8))), False)

    # LABELS: two headings cross-fading in one place, a heading pushed off the frame; and the sound fixes
    a_bg, b_bg = plain('bg'), plain('ink')

    def two(head_a, head_b, seam, overlay=None):
        sa = lambda ctx, t: (a_bg(ctx, t), head_a(ctx, t))
        sb = lambda ctx, t: (b_bg(ctx, t), head_b(ctx, t))
        return _toy([(0, 2.0, sa), (2.0, 4.0, sb)], 4.0, seams={2.0: seam}, overlay=overlay)

    ha = lambda ctx, t: _heading(ctx, 'FIRST THING', 420, 140)
    hb = lambda ctx, t: _heading(ctx, 'SECOND THING', 440, 140)
    none = lambda ctx, t: None
    expect('LABELS broken: two headings dissolve in one place', check_labels(two(ha, hb, tr.dissolve(0.6))), True)
    expect('LABELS broken: a push carries the heading off the top', check_labels(two(ha, none, tr.push(0.7))), True)
    expect('LABELS broken: a slide shoves the heading out', check_labels(two(ha, none, tr.slide(0.6))), True)

    def over(ctx, t):
        _heading(ctx, 'FIRST THING' if t < 2.0 else 'SECOND THING', 420, 140)
    expect('LABELS sound: the headings in the overlay', check_labels(two(none, none, tr.dissolve(0.6), over)), False)
    keep = lambda ctx, t: _heading(ctx, 'SAME LABEL', 420, 140)
    expect('LABELS sound: the same label on both sides', check_labels(two(keep, keep, tr.dissolve(0.6))), False)
    fa = lambda ctx, t: _heading(ctx, 'FIRST THING', 420, 140, C.clamp((1.6 - t) / 0.3))
    fb = lambda ctx, t: _heading(ctx, 'SECOND THING', 440, 140, C.clamp((t - 2.4) / 0.3))
    expect('LABELS sound: faded out before the seam, in after', check_labels(two(fa, fb, tr.dissolve(0.6))), False)
    hc = lambda ctx, t: _heading(ctx, 'OVER HERE', 1450, 930)
    expect('LABELS sound: an iris between headings far apart',
           check_labels(two(ha, hc, tr.iris(0.6, x=1300, y=500))), False)

    # BOARD: no storyboard, a storyboard that fails, a long film of plain cuts
    m = _toy([(0, 4.0, bg), (4.0, 8.0, bg)], 8.0)
    expect('BOARD broken: no storyboard.csv', check_board(m), True)
    with open(os.path.join(m._dir, 'storyboard.csv'), 'w') as f:
        f.write('shot,start,end,words,place,framing,cast,colour,verb,prop,running,hits,seam,lyric,ideas\n'
                '1,0,8,,graphic,graphic,none,bg,,,,,cut,none,\n')
    expect('BOARD broken: a storyboard that fails', check_board(m), True)
    long = _toy([(0, 12.0, bg), (12.0, 24.0, bg)], 24.0)
    expect('SEAM broken: 24 s of plain cuts', check_seam(long), True)
    expect('SEAM sound: 18 s of plain cuts', check_seam(_toy([(0, 9.0, bg), (9.0, 18.0, bg)], 18.0)), False)
    long = _toy([(0, 12.0, bg), (12.0, 24.0, bg)], 24.0, seams={12.0: tr.dissolve()})
    expect('SEAM sound: 24 s with a seam', check_seam(long), False)

    # RANDOM: a number drawn after a skip in the film's own code; all of them drawn first
    late = ('def dots(ctx, t):\n    r = rnd(1)\n    for i in range(9):\n        a = r.random()\n        if a < t:{}\n'
            '            continue\n        dot(ctx, a, r.random())\n')
    for name, code, want in (('broken: a number after the skip', late.format(''), True),
                             ('sound: a skip that says it is the same every frame', late.format('   # the same every frame'), False),
                             ('sound: every number first', late.format('').replace('a = r', 'a, b = r.random(), r').replace('a, r.random()', 'a, b'), False)):
        m = _toy([(0, 1.0, bg)], 1.0)
        with open(os.path.join(m._dir, 'film.py'), 'w') as f:
            f.write(code)
        expect(f'RANDOM {name}', check_random(m), want)

    # STANDINS: a grey stand-in at the cast's size beside a person; a small far one
    from . import figure, scenes

    def crowd(h_stand, y_stand):
        def sh(ctx, t):
            bg(ctx, t)
            scenes.standin(ctx, 1300, y_stand, h_stand, 'stand')
            figure.person(ctx, 700, 950, 600, t=t)
        return _toy([(0, 1.0, sh)], 1.0)
    expect('STANDINS broken: a stand-in at the cast size', check_standins(crowd(560, 950)), True)
    expect('STANDINS sound: a small far stand-in', check_standins(crowd(150, 620)), False)
    expect('STANDINS broken: a stand-in at cast size and nobody else',
           check_standins(_toy([(0, 1.0, lambda ctx, t: (bg(ctx, t), scenes.standin(ctx, 900, 950, 700, 'stand')))], 1.0)),
           True)
    return fails


def main():
    """the command line: the craft checks on films, or the self-test"""
    from . import render
    ap = argparse.ArgumentParser(description='the craft checks: the last words hold, no words ride a seam, a '
                                             'storyboard and a seam, random numbers drawn before a skip, no grey stand-in '
                                             'at cast size')
    ap.add_argument('films', nargs='*')
    ap.add_argument('--only', help=f'comma separated: {",".join(CHECKS)}')
    ap.add_argument('--selftest', action='store_true', help='prove that each check catches its broken case')
    a = ap.parse_args()
    if a.selftest:
        fails = selftest()
        for f in fails:
            print(f'  self-test: {f}')
        print(f'craft self-test: {len(fails)} failure{"" if len(fails) == 1 else "s"}')
        sys.exit(1 if fails else 0)
    only = [x.strip() for x in a.only.split(',')] if a.only else None
    for name in only or ():
        if name not in CHECKS:
            ap.error(f'--only {name}: the checks are {", ".join(CHECKS)}')
    total = 0
    for path in a.films:
        m = render.load(os.path.abspath(path))
        n = 0
        for head, lines in run(m, only):
            if lines:
                n += len(lines)
                print(head)
                print('\n'.join(lines))
        print(f'craft: {n} finding{"" if n == 1 else "s"} ({os.path.relpath(path)}, {m.DUR:.1f}s)')
        total += n
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
