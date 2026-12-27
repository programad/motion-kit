"""Lines that draw themselves: strokes, arrows, connectors, marks made by a hand, and light that runs along a wire.

Everything takes k (0 nothing .. 1 all there), so you drive it with any ease:  k = C.smooth(C.lin(t, t0, t0 + 0.6))

    lines.draw_on(ctx, path_fn, k, 'accent', 8)          # any cairo path draws from its start to its end
    lines.write_on(ctx, 'hello', x, y, 120, k)           # the outline of a word draws, then it fills
    lines.arrow(ctx, a, b, k, bend=0.3)                  # a curved arrow grows from a, its head riding the tip
    lines.erase_board(ctx, old_marks, box, k)           # wipe old ink and leave a faint trace on the board
    lines.connector(ctx, a, b, k, 'elbow')               # the line between two boxes of a diagram, with end dots
    lines.callout(ctx, (x, y), (lx, ly), k, 'the bug')   # a dot on a thing, a leader line, a label at its end
    lines.circle_it(ctx, x, y, rx, ry, k)                # the hand-drawn oval round the thing that matters
    lines.underline(ctx, x0, x1, y, k)                   # a quick double underline
    lines.cross_out(ctx, x, y, w, h, k)                  # two strokes through a thing
    lines.tick(ctx, x, y, s, k)                          # a check mark
    lines.bracket(ctx, x, y0, y1, k)                     # a curly brace that opens along a list
    lines.hatch(ctx, path_fn, box, k)                    # a shape filled by a pen going back and forth
    lines.grid(ctx, box, k)                              # a grid whose lines run in one after the other
    lines.marching(ctx, path_fn, t)                      # marching dashes along a path (a selection, a route)
    lines.pulse(ctx, path_fn, t)                         # dots of light running along a path (data, current)
    lines.trim(ctx, path_fn, k0, k1)                     # the points of a share of any path, to draw your own way
    lines.point(ctx, path_fn, k)                         # (x, y, angle) at the share k of a path: put a thing on its tip

path_fn is a function of no arguments that adds a path to ctx (`lambda: C.rrect(ctx, x, y, w, h, 20)`).
Colours are brand names. A hand-made mark keeps one seed, so it never boils unless you ask.
"""
import math
import cairo
from . import core as C
from . import style

def _col(c):
    return style.CURRENT.col(c) if isinstance(c, str) else c


def flat(path_fn, ctx):
    """the path as lists of points, one list per stroke. path_fn adds its path to ctx"""
    c = ctx
    subs, cur = [], []
    c.save(); c.new_path(); path_fn()
    c.set_tolerance(0.25)
    path = c.copy_path_flat()
    c.new_path(); c.restore()
    for kind, pts in path:
        if kind == cairo.PATH_MOVE_TO:
            if len(cur) > 1:
                subs.append(cur)
            cur = [tuple(pts)]
        elif kind == cairo.PATH_LINE_TO:
            cur.append(tuple(pts))
        elif kind == cairo.PATH_CLOSE_PATH and cur:
            cur.append(cur[0])
    if len(cur) > 1:
        subs.append(cur)
    return subs


def _lengths(subs):
    segs = []
    for s in subs:
        segs.append([math.hypot(s[i + 1][0] - s[i][0], s[i + 1][1] - s[i][1]) for i in range(len(s) - 1)])
    return segs, sum(sum(x) for x in segs)


def _cut(subs, k0, k1, each=False):
    """the share k0..k1 of the strokes, by length. each=True: every stroke is cut on its own (all draw together)"""
    k0, k1 = C.clamp(k0), C.clamp(k1)
    if k1 <= k0:
        return []
    segs, total = _lengths(subs)
    out = []
    pos = 0.0
    for s, ls in zip(subs, segs):
        L = sum(ls)
        if L <= 0:
            continue
        a, b = (k0 * L, k1 * L) if each else (k0 * total - pos, k1 * total - pos)
        pos += L
        if b <= 0 or a >= L:
            continue
        a, b = max(0.0, a), min(L, b)
        cur, run = [], 0.0
        for i, l in enumerate(ls):
            p, q = s[i], s[i + 1]
            if l > 0 and run + l > a and run < b:
                u0, u1 = max(0.0, (a - run) / l), min(1.0, (b - run) / l)
                if not cur:
                    cur.append((C.mix(p[0], q[0], u0), C.mix(p[1], q[1], u0)))
                cur.append((C.mix(p[0], q[0], u1), C.mix(p[1], q[1], u1)))
            run += l
        if len(cur) > 1:
            out.append(cur)
    return out


def trim(ctx, path_fn, k0=0.0, k1=1.0, each=False):
    """the points of the share k0..k1 of a path (lists of (x, y), one per stroke), to draw your own way"""
    return _cut(flat(path_fn, ctx), k0, k1, each)


def point(ctx, path_fn, k):
    """(x, y, angle) at the share k of a path: where its tip is and which way it heads"""
    subs = flat(path_fn, ctx)
    segs, total = _lengths(subs)
    want = C.clamp(k) * total
    last = (0.0, 0.0, 0.0)
    for s, ls in zip(subs, segs):
        for i, l in enumerate(ls):
            p, q = s[i], s[i + 1]
            if l <= 0:
                continue
            ang = math.atan2(q[1] - p[1], q[0] - p[0])
            if want <= l:
                u = want / l
                return C.mix(p[0], q[0], u), C.mix(p[1], q[1], u), ang
            want -= l
            last = (q[0], q[1], ang)
    return last


def _strokes(ctx, parts, col, lw, of=None):
    """stroke the parts. of = the length of the whole they are cut from: a line that has only just begun is thin, so its round
    end never appears at once as a dot as wide as the pen"""
    for pts in parts:
        w = lw
        if of is not None:
            L = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts, pts[1:]))
            w = lw * min(1.0, L / max(1e-6, min(2.5 * lw, of)))
        C.line(ctx, pts, col, w)


def draw_on(ctx, path_fn, k, col='ink', lw=8, k0=0.0, each=False):
    """the path draws itself from its start: the share k0..k of its length is stroked. k0 > 0 lets the tail follow
    (a comet); each=True draws every stroke of the path at once instead of one after the other"""
    if k <= 0.0005:
        return
    subs = flat(path_fn, ctx)
    segs, total = _lengths(subs)
    _strokes(ctx, _cut(subs, k0, k, each), _col(col), lw, min([sum(x) for x in segs if sum(x) > 0] or [total]))


def write_on(ctx, s, x, y, size, k, col='ink', lw=None, fname='display', align='c', fill_from=0.6, track=0.0):
    """a word is written: the outlines of its letters draw (all together, left to right a little apart), then it
    fills in over the last part of k. At k = 1 it is plain filled type"""
    if k <= 0.0005:
        return
    c = _col(col)
    lw = lw if lw is not None else max(2.0, size * 0.035)
    path = lambda: C.text_path(ctx, s, x, y, size, fname, align, track)
    subs = flat(path, ctx)
    if not subs:
        return
    x0 = min(p[0] for sub in subs for p in sub); x1 = max(p[0] for sub in subs for p in sub)
    kd = C.lin(k, 0.0, 0.8)
    pen = lw * (1 - C.smooth(C.lin(k, 0.78, 1.0)))         # the pen's line thins away as the letters fill
    if pen > 0.05:
        for sub in subs:                                 # each contour starts when the pen reaches it
            late = 0.45 * (min(p[0] for p in sub) - x0) / max(1.0, x1 - x0)
            kk = C.smooth(C.lin(kd, late, late + 0.55))
            _strokes(ctx, _cut([sub], 0.0, kk), c, pen, _lengths([sub])[1])
    f = C.smooth(C.lin(k, fill_from, 1.0))
    if f > 0.004:
        ctx.new_path(); path()
        C.fill(ctx, C.alpha(c, c[3] * f))


def erase_board(ctx, marks, box, k, *, ghost=0.06, soft=44, smudge=12):
    """Wipe old ink left to right over a board, leaving a faint trace of the whole drawing.

    Paint the board first. Supply the old marks as a no-argument drawing function with a
    fixed time or seed, then draw fresh marks afterwards. Only the old ink inside the
    (left, top, width, height) box is drawn. The wipe travels from k=0 (full ink) to
    k=1 (ghost opacity). Set ghost=0 for a clean board or smudge=0 for a plain fade.
    The soft edge and the temporary drag of wet ink are measured in drawing units.
    """
    x, y, w, h = box
    if not all(math.isfinite(v) for v in (x, y, w, h, k, ghost, soft, smudge)):
        raise ValueError('expected finite board dimensions and wipe settings')
    if w <= 0 or h <= 0 or soft <= 0 or smudge < 0 or not 0 <= ghost <= 1:
        raise ValueError('use positive dimensions and softness, nonnegative smudge and a ghost from 0 to 1')

    path = ctx.copy_path()
    ctx.save()
    try:
        ctx.new_path()
        ctx.rectangle(x, y, w, h)
        ctx.clip()
        ctx.set_operator(cairo.OPERATOR_OVER)
        # Group the marks once. Wiping separate strokes leaves a dark knot where they meet.
        ctx.push_group()
        try:
            marks()
        finally:
            ink = ctx.pop_group()
        ctx.set_source(ink)
        if k <= 0 or ghost == 1:
            ctx.paint()
            return
        if k >= 1:
            ctx.paint_with_alpha(ghost)
            return

        left = x - soft + (w + soft) * k
        edge = cairo.LinearGradient(left, 0, left + soft, 0)
        edge.add_color_stop_rgba(0, 0, 0, 0, ghost)
        edge.add_color_stop_rgba(1, 0, 0, 0, 1)
        ctx.mask(edge)
        if smudge:
            # Keep the streaks inside the moving edge. Sample the same ink, never
            # the board or the last frame, so seeking to a frame gives the same wipe.
            ctx.new_path()
            ctx.rectangle(left, y, soft, h)
            ctx.clip()
            drag = cairo.LinearGradient(left, 0, left + soft, 0)
            drag.add_color_stop_rgba(0, 0, 0, 0, 0)
            drag.add_color_stop_rgba(0.45, 0, 0, 0, 0.11 * (1 - ghost))
            drag.add_color_stop_rgba(1, 0, 0, 0, 0)
            for fraction in (0.25, 0.5, 1):
                ctx.save()
                ctx.translate(fraction * smudge, 0)
                ctx.set_source(ink)
                ctx.translate(-fraction * smudge, 0)
                ctx.mask(drag)
                ctx.restore()
    finally:
        ctx.restore()
        ctx.new_path()
        ctx.append_path(path)


def _bezier(a, b, bend, n=40):
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    dx, dy = b[0] - a[0], b[1] - a[1]
    cx, cy = mx - dy * bend, my + dx * bend
    return [((1 - u) ** 2 * a[0] + 2 * u * (1 - u) * cx + u * u * b[0], (1 - u) ** 2 * a[1] + 2 * u * (1 - u) * cy + u * u * b[1])
            for u in [i / n for i in range(n + 1)]]


def arrow(ctx, a, b, k, col='ink', lw=10, bend=0.0, head=None, both=False, dash=None):
    """an arrow from a to b that grows with k, its head riding the tip. bend curves it (0.3 = a soft bow, the sign
    picks the side); both=True puts a head on the start too; dash=(on, off) makes it a dashed one"""
    if k <= 0.0005:
        return
    c = _col(col)
    head = head if head is not None else lw * 3.2
    pts = _bezier(a, b, bend)
    part = _cut([pts], 0.0, k)
    if not part:
        return
    p = part[0]
    L = sum(math.hypot(p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]) for i in range(len(p) - 1))
    hk = C.clamp(L / (head * 1.6))                        # the head grows with the first bit of line
    back = _cut([p], 0.0, max(0.0, 1 - head * 0.7 * hk / max(L, 1e-6)))       # the shaft stops inside the head
    if back:
        if dash:
            ctx.save(); ctx.set_dash(list(dash)); _strokes(ctx, back, c, lw, math.dist(a, b)); ctx.restore()
        else:
            _strokes(ctx, back, c, lw, math.dist(a, b))

    def tip(q, r):
        ang = math.atan2(q[1] - r[1], q[0] - r[0])
        with C.at(ctx, q[0], q[1], rot=ang, scale=max(hk, 1e-3)):
            C.poly(ctx, [(0, 0), (-head, -head * 0.55), (-head * 0.72, 0), (-head, head * 0.55)]); C.fill(ctx, c)

    tip(p[-1], p[-2])
    if both and len(p) > 1:
        tip(p[0], p[1])


def connector(ctx, a, b, k, kind='elbow', col='ink', lw=6, dot=None, r=26, arrow_head=False):
    """the line between two things in a diagram, drawing from a to b: 'straight', 'elbow' (out, across, in, with
    round corners) or 'curve' (an S). A dot sits on a from the start, and one lands on b when the line arrives"""
    if k <= 0.0005:
        return
    c = _col(col)
    dot = dot if dot is not None else lw * 1.5

    def path():
        ctx.move_to(*a)
        if kind == 'straight':
            ctx.line_to(*b)
        elif kind == 'curve':
            mx = (a[0] + b[0]) / 2
            ctx.curve_to(mx, a[1], mx, b[1], b[0], b[1])
        else:
            mx = (a[0] + b[0]) / 2
            rr = min(r, abs(b[1] - a[1]) / 2, abs(mx - a[0]))
            sy = 1 if b[1] > a[1] else -1
            sx = 1 if b[0] > a[0] else -1
            ctx.line_to(mx - sx * rr, a[1])
            ctx.curve_to(mx, a[1], mx, a[1], mx, a[1] + sy * rr)
            ctx.line_to(mx, b[1] - sy * rr)
            ctx.curve_to(mx, b[1], mx, b[1], mx + sx * rr, b[1])
            ctx.line_to(*b)

    draw_on(ctx, path, k, c, lw)
    C.circle(ctx, a[0], a[1], dot * C.out_back(C.clamp(k * 6)), c)
    end = C.out_back(C.lin(k, 0.85, 1.0))
    if end > 0.01:
        if arrow_head:
            x, y, ang = point(ctx, path, 1.0)
            with C.at(ctx, x, y, rot=ang, scale=end):
                C.poly(ctx, [(lw * 1.2, 0), (-lw * 2.4, -lw * 1.9), (-lw * 2.4, lw * 1.9)]); C.fill(ctx, c)
        else:
            C.circle(ctx, b[0], b[1], dot * end, c)


def callout(ctx, at, to, k, text=None, col='ink', lw=5, size=30, fname='text', shelf=70):
    """point at a thing and name it: a dot pops on `at`, a leader runs to `to` and along a short shelf, and the
    label writes itself in over the shelf. The shelf runs away from the thing"""
    if k <= 0.0005:
        return
    c = _col(col)
    side = 1 if to[0] >= at[0] else -1
    C.circle(ctx, at[0], at[1], lw * 2.0 * C.out_back(C.clamp(k * 5)), c)
    ring = C.lin(k, 0.0, 0.5)
    if 0 < ring < 1:
        ctx.new_path(); ctx.arc(at[0], at[1], lw * (2 + 6 * C.out_cubic(ring)), 0, C.TAU)
        C.stroke(ctx, C.alpha(c, (1 - ring) * C.smooth(ring / 0.15) if ring < 0.15 else 1 - ring), lw * 0.6)
    tw = C.text_w(text, size, fname) if text else 0
    run = max(shelf, tw)
    draw_on(ctx, lambda: (ctx.move_to(*at), ctx.line_to(*to), ctx.line_to(to[0] + side * run, to[1])), C.smooth(C.lin(k, 0.1, 0.7)), c, lw)
    if text:
        f = C.smooth(C.lin(k, 0.55, 1.0))
        if f > 0.004:
            C.text(ctx, text, to[0] + side * run / 2, to[1] - lw * 2.4 - 6 * (1 - f), size, C.alpha(c, c[3] * f), fname)


def circle_it(ctx, x, y, rx, ry, k, col='accent', lw=8, seed=1, turns=1.12, start=-2.4):
    """the oval a hand draws round the thing that matters: not quite closed, running a little past its start"""
    if k <= 0.0005:
        return
    rn = C.rnd(seed * 17 + 1)
    tilt, drift = rn.uniform(-0.08, 0.08), rn.uniform(0.04, 0.09)

    def path():
        n = 72
        for i in range(n + 1):
            u = i / n
            a = start + u * turns * C.TAU
            g = 1 + drift * (u - 0.5) + 0.02 * math.sin(a * 3 + seed)      # it spirals out a touch, as a hand does
            px, py = math.cos(a) * rx * g, math.sin(a) * ry * g
            qx, qy = px * math.cos(tilt) - py * math.sin(tilt), px * math.sin(tilt) + py * math.cos(tilt)
            (ctx.move_to if i == 0 else ctx.line_to)(x + qx, y + qy)

    draw_on(ctx, path, k, col, lw)


def underline(ctx, x0, x1, y, k, col='accent', lw=8, seed=1, double=True):
    """a quick underline by hand: one stroke out, and (double) a shorter one back under it"""
    if k <= 0.0005:
        return
    rn = C.rnd(seed * 29 + 5)
    d1, d2, d3 = rn.uniform(-5, 5), rn.uniform(-6, 6), rn.uniform(-4, 4)

    def path():
        ctx.move_to(x0, y + d1)
        ctx.curve_to(C.mix(x0, x1, 0.3), y + d2 - 6, C.mix(x0, x1, 0.7), y - d2 + 4, x1, y + d3)
        if double:
            ctx.curve_to(C.mix(x0, x1, 0.75), y + lw * 2.2 + d1, C.mix(x0, x1, 0.45), y + lw * 2.0 - d3, C.mix(x0, x1, 0.18), y + lw * 2.6)

    draw_on(ctx, path, k, col, lw)


def cross_out(ctx, x, y, w, h, k, col='primary', lw=10, single=False):
    """strike a thing out: one stroke through the box (single) or an X, one stroke after the other"""
    def path():
        if single:
            ctx.move_to(x - w * 0.04, y + h * 0.55); ctx.line_to(x + w * 1.04, y + h * 0.45)
        else:
            ctx.move_to(x, y); ctx.line_to(x + w, y + h)
            ctx.move_to(x + w, y); ctx.line_to(x, y + h)
    draw_on(ctx, path, k, col, lw)


def tick(ctx, x, y, s, k, col='secondary', lw=None):
    """a check mark, s wide, drawn in one stroke: down into the corner, then up and out"""
    lw = lw if lw is not None else s * 0.16
    draw_on(ctx, lambda: (ctx.move_to(x - s * 0.5, y), ctx.line_to(x - s * 0.15, y + s * 0.36), ctx.line_to(x + s * 0.5, y - s * 0.4)), k, col, lw)


def bracket(ctx, x, y0, y1, k, col='ink', lw=6, depth=26, left=True):
    """a curly brace that opens along a list from y0 to y1, its point towards the side `left`"""
    if k <= 0.0005:
        return
    d = -depth if left else depth
    ym = (y0 + y1) / 2

    def half(ya):
        ctx.move_to(x + d, ym)
        ctx.curve_to(x, ym, x + d, ya, x, ya)
        ctx.curve_to(x - d * 0.6, ya, x - d, ya, x - d, ya)

    draw_on(ctx, lambda: (half(y0), half(y1)), k, col, lw, each=True)


def hatch(ctx, path_fn, box, k, col='accent', lw=6, gap=18, angle=-0.6, seed=1):
    """fill a shape as a pen does: one zigzag stroke going back and forth, clipped to the shape. box = (x, y, w, h)"""
    if k <= 0.0005:
        return
    x, y, w, h = box
    cx, cy = x + w / 2, y + h / 2
    R = math.hypot(w, h) / 2 + gap
    rn = C.rnd(seed * 61 + 2)
    n = int(2 * R / gap) + 1
    ca, sa = math.cos(angle), math.sin(angle)
    zig = []
    for i in range(n + 1):
        v = -R + i * gap
        u = (R if i % 2 else -R) * rn.uniform(0.96, 1.0)
        zig.append((cx + u * ca - v * sa, cy + u * sa + v * ca))
    ctx.save()
    ctx.new_path(); path_fn(); ctx.clip()
    _strokes(ctx, _cut([zig], 0.0, k), _col(col), lw)
    ctx.restore()


def grid(ctx, box, k, cols=8, rows=5, col='ink', lw=2.5, lag=0.5, a=0.35):
    """a grid whose lines run in one after the other: the verticals from the top, the horizontals from the left"""
    if k <= 0.0005:
        return
    x, y, w, h = box
    c = C.alpha(_col(col), a)
    for i in range(cols + 1):
        kk = C.out_cubic(C.lin(k, lag * i / (cols + rows + 2), lag * i / (cols + rows + 2) + 1 - lag))
        if kk > 0.001:
            px = x + w * i / cols
            C.line(ctx, [(px, y), (px, y + h * kk)], c, lw)
    for j in range(rows + 1):
        late = lag * (cols + 1 + j) / (cols + rows + 2)
        kk = C.out_cubic(C.lin(k, late, late + 1 - lag))
        if kk > 0.001:
            py = y + h * j / rows
            C.line(ctx, [(x, py), (x + w * kk, py)], c, lw)


def marching(ctx, path_fn, t, col='ink', lw=5, dash=(22, 16), speed=60.0, k=1.0):
    """marching dashes along a path (a selection, a route, a cut-here line): they walk at `speed` px a second.
    k draws the path on first"""
    if k <= 0.0005:
        return
    parts = _cut(flat(path_fn, ctx), 0.0, k)
    ctx.save()
    ctx.set_dash(list(dash), -t * speed)
    for pts in parts:
        ctx.new_path()
        for i, p in enumerate(pts):
            (ctx.move_to if i == 0 else ctx.line_to)(*p)
        C.stroke(ctx, _col(col), lw, cap_round=False)
    ctx.restore()


def pulse(ctx, path_fn, t, col='accent', n=3, speed=0.35, r=9, tail=0.08, core='paper', a=1.0):
    """dots of light running along a path, each with a short tail: data down a wire, current, a message on its way.
    speed = shares of the path a second; n = how many are on the path at once"""
    subs = flat(path_fn, ctx)
    c, cc = _col(col), _col(core)
    with C.bleed():
        for i in range(n):
            u = (t * speed + i / n) % 1.0
            edge = C.smooth(C.clamp(u / 0.06)) * (1 - C.smooth(C.lin(u, 0.92, 1.0)))     # born and gone softly at the ends
            if edge <= 0.01:
                continue
            for j in range(6):
                k0 = max(0.0, u - tail * (j + 1) / 6)
                part = _cut(subs, k0, max(k0 + 1e-4, u - tail * j / 6))
                _strokes(ctx, part, C.alpha(c, a * edge * (1 - j / 6) * 0.8), r * (1.5 - j * 0.18))
            segs = _cut(subs, 0.0, u)
            if segs:
                px, py = segs[-1][-1]
                C.circle(ctx, px, py, r, C.alpha(c, a * edge))
                C.circle(ctx, px, py, r * 0.5, C.alpha(cc, a * edge))


def coil(ctx, a, b, k=1.0, sag=80.0, r=9.0, lw=6.0, col='ink', col2=None, sway=0.0, coils=None, path=None):
    """a coiled cord from a to b (an old telephone's): it hangs `sag` px in the middle, r is the size of its loops, k 0..1
    how much of it is there. col2 = the colour at b's end, met halfway (two people on one line). path = a function
    u (0..1) -> (x, y) to follow instead of the hanging line. Returns the function that gives a point of its middle
    line, so something small can run along it (`P(u)`)."""
    P = path or (lambda u: (C.mix(a[0], b[0], u) + sway * math.sin(math.pi * u), C.mix(a[1], b[1], u) + sag * 4 * u * (1 - u)))
    if k <= 0.01:
        return P
    q = [P(i / 60) for i in range(61)]
    n = coils or max(6, int(sum(math.dist(p0, p1) for p0, p1 in zip(q, q[1:])) / (r * 2.1)))
    m = n * 14
    ctx.new_path()
    for i in range(int(m * C.clamp(k)) + 1):
        u = i / m
        (x, y), (x1, y1), (x2, y2) = P(u), P(max(0.0, u - 0.004)), P(min(1.0, u + 0.004))
        d = math.hypot(x2 - x1, y2 - y1) or 1.0
        tx, ty = (x2 - x1) / d, (y2 - y1) / d
        e = C.smooth(C.clamp(min(u, k - u) * n / 1.5))                 # straight where it is plugged in
        ph = 2 * math.pi * n * u
        off, al = r * math.sin(ph) * e, r * 0.62 * math.cos(ph) * e
        (ctx.line_to if i else ctx.move_to)(x - ty * off + tx * al, y + tx * off + ty * al)
    c0, c1 = _col(col), _col(col2 or col)
    g = cairo.LinearGradient(*P(0.0), *P(1.0))
    for o, c in ((0, c0), (0.42, c0), (0.58, c1), (1, c1)):
        g.add_color_stop_rgba(o, *c)
    ctx.set_source(g); ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    return P


def cases():
    """[(name, draw(ctx, t))] of every mark in this file, drawing itself from 1 s to 3.5 s (slowly: a pen that crosses the picture
    in a few frames is quick, not a pop)"""
    W, H = C.W, C.H
    x, y, u = W / 2, H / 2, min(W, H)
    a, b = (x - u * 0.35, y + u * 0.2), (x + u * 0.35, y - u * 0.2)
    k = lambda t: C.smooth(C.lin(t, 1.0, 3.5))
    ring = lambda ctx: lambda: C.rrect(ctx, x - u * 0.35, y - u * 0.2, u * 0.7, u * 0.4, 40)
    return [('draw_on', lambda ctx, t: draw_on(ctx, ring(ctx), k(t), 'accent', 24)),
            ('draw_on, a comet', lambda ctx, t: draw_on(ctx, ring(ctx), k(t), 'accent', 24, k0=C.smooth(C.lin(t, 1.5, 4.0)))),
            ('write_on', lambda ctx, t: write_on(ctx, 'AÇÃO', x, y, u * 0.2, k(t), 'accent', lw=14)),
            ('arrow', lambda ctx, t: arrow(ctx, a, b, k(t), 'accent', 22, bend=0.3)),
            ('arrow both', lambda ctx, t: arrow(ctx, a, b, k(t), 'accent', 22, both=True)),
            ('connector', lambda ctx, t: connector(ctx, a, b, k(t), 'elbow', 'accent', 16)),
            ('connector head', lambda ctx, t: connector(ctx, a, b, k(t), 'curve', 'accent', 16, arrow_head=True)),
            ('callout', lambda ctx, t: callout(ctx, a, (x, y), k(t), 'aqui', 'accent', 14, 60)),
            ('circle_it', lambda ctx, t: circle_it(ctx, x, y, u * 0.3, u * 0.16, k(t), lw=22)),
            ('underline', lambda ctx, t: underline(ctx, a[0], b[0], y, k(t), lw=22)),
            ('cross_out', lambda ctx, t: cross_out(ctx, a[0], b[1], b[0] - a[0], a[1] - b[1], k(t), lw=24)),
            ('tick', lambda ctx, t: tick(ctx, x, y, u * 0.3, k(t))),
            ('bracket', lambda ctx, t: bracket(ctx, x, b[1], a[1], k(t), 'accent', 18, 60)),
            ('hatch', lambda ctx, t: hatch(ctx, ring(ctx), (x - u * 0.35, y - u * 0.2, u * 0.7, u * 0.4), k(t), lw=16, gap=36)),
            ('coil', lambda ctx, t: coil(ctx, a, b, k(t), 90, 26, 14, 'accent', 'primary')),
            ('pulse', lambda ctx, t: pulse(ctx, ring(ctx), t, r=26))]


def check(verbose=True):
    """every mark comes on by degrees: no dot as wide as the pen in one frame, no outline that goes at the end. Returns the problems, as lines"""
    from . import steady
    return steady.check_cases('lines', cases(), t1=4.2, quick=('hatch',), verbose=verbose)


if __name__ == '__main__':
    import os, sys
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    sys.exit(1 if check() else 0)
