"""Technical drawing: what a drafter puts on a sheet. Dimensions, cut faces, numbered leaders, a zoned frame, a title block, shaded turned parts.

    from motionkit import drafting as D
    D.frame(ctx, k)                                                    # the border with its letters and numbers
    D.dimension(ctx, (400, 700), (900, 700), '120 mm', k, off=90)      # extension lines, arrows, the value in the line
    D.cut(ctx, path_fn, k)                                             # the hatching of a part cut through
    D.leaders(ctx, [((x, y), '1'), ...], k, left=300, right=1200)      # numbers beside a figure, their lines never cross
    D.solid(ctx, x, y, profile, k)                                     # a turned part (a knob, a wheel, a cup) seen from a little above
    D.title_block(ctx, x, y, w, rows, k)                               # the table in the corner

    python -m motionkit.drafting out/blueprint.png                     # the review sheet, white on blue
    python -m motionkit.drafting out/patent.png --patent               # the other one, black ink on old paper
    python -m motionkit.drafting out/strip.png --strip                 # the blueprint drawn in a plotter's order
    python -m motionkit.drafting --check                               # nothing turns up in one frame

Every piece takes k (0 nothing, 1 all there) and draws itself on. The order of a plotter: outline, then cut faces, then
dimensions, then words. Lines take the ink that reads on the page of the brand, so one drawing works on both sheets.
"""
import math

import cairo

from . import core as C, lines, look


def _pen(col=None):
    """the colour of the drawing's lines: the one asked for, or what reads best on the page"""
    s = look.S()
    return s.col(col if col is not None else s.on('bg'))


def _between(k, a, b):
    return C.smooth(C.lin(k, a, b))


# ---------------------------------------------------------------- lines
def outline(ctx, path_fn, k=1.0, lw=4.0, heavy=0.0, col=None, light=-2.36):
    """a closed outline that draws itself. heavy: how much thicker it gets on the sides turned away from the light (1 = twice as thick), the shade
    line of a patent drawing. light: the way to the light, in radians (up and to the left)"""
    if k <= 0.0005:
        return
    c = _pen(col)
    if heavy <= 0:
        return lines.draw_on(ctx, path_fn, k, c, lw)
    lx, ly = -math.cos(light), -math.sin(light)
    for pts in lines.trim(ctx, path_fn, 0.0, k):
        whole = lines.flat(path_fn, ctx)[0]
        way = 1 if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(whole, whole[1:] + whole[:1])) > 0 else -1
        wide = []
        for a, b in zip(pts, pts[1:]):
            n = math.dist(a, b) or 1.0
            out = ((b[1] - a[1]) / n * way, -(b[0] - a[0]) / n * way)        # the side of this piece that looks outward
            wide.append(lw * (1 + heavy * max(0.0, out[0] * lx + out[1] * ly)))
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            C.line(ctx, [a, b], c, wide[i])


def centre_line(ctx, a, b, k=1.0, col=None, lw=2.0, dash=(34, 9, 7, 9)):
    """the axis of a round part: a thin line of long and short dashes"""
    if k <= 0.0005:
        return
    ctx.save()
    ctx.set_dash(list(dash))
    ctx.new_path(); ctx.move_to(*a); ctx.line_to(C.mix(a[0], b[0], k), C.mix(a[1], b[1], k))
    C.stroke(ctx, C.alpha(_pen(col), 0.8), lw, cap_round=False)
    ctx.restore()


def cut(ctx, path_fn, k=1.0, gap=16.0, angle=-math.pi / 4, lw=2.0, col=None):
    """the face of a part cut through: even parallel lines, ruled one after the other. Give parts that touch another angle"""
    if k <= 0.0005:
        return
    ctx.save(); ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    ctx.clip()
    cx, cy, R = (x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0) / 2
    ux, uy = math.cos(angle), math.sin(angle)
    n = int(2 * R / gap) + 1
    for i in range(n + 1):
        kk = C.lin(k, 0.7 * i / (n + 1), 0.7 * i / (n + 1) + 0.3)
        if kk > 0.001:
            v = -R + (i + 0.5) * gap
            sx, sy = cx - uy * v - ux * R, cy + ux * v - uy * R
            C.line(ctx, [(sx, sy), (sx + ux * 2 * R * kk, sy + uy * 2 * R * kk)], _pen(col), lw)
    ctx.restore()


def stipple(ctx, path_fn, k=1.0, gap=11.0, dot=1.7, light=-2.36, seed=1, col=None, floor=0.0):
    """shade a shape with ink dots, thick on the side away from the light and none on the lit side (floor: how many there, 0..1)"""
    if k <= 0.0005:
        return
    ctx.save(); ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    path = ctx.copy_path()
    rn = C.rnd(seed * 31 + 7)
    spots = []
    lx, ly = -math.cos(light), -math.sin(light)
    span = (abs(lx) * (x1 - x0) + abs(ly) * (y1 - y0)) / 2 or 1.0
    y, row = y0, 0
    while y < y1:
        x = x0 + (gap / 2 if row % 2 else 0)
        while x < x1:
            px, py, keep, big = x + rn.uniform(-0.4, 0.4) * gap, y + rn.uniform(-0.4, 0.4) * gap, rn.random(), rn.uniform(0.75, 1.25)
            far = ((px - (x0 + x1) / 2) * lx + (py - (y0 + y1) / 2) * ly) / span
            if keep < max(floor, C.lin(far, -0.1, 0.95) ** 1.3) and ctx.in_fill(px, py):
                spots.append((px, py, dot * big))
            x += gap
        y += gap * 0.87; row += 1
    ctx.new_path(); ctx.append_path(path); ctx.clip()
    c = _pen(col)
    n = len(spots)
    for i, (px, py, r) in enumerate(spots):                    # the pen goes down the shape
        on = C.lin(k, 0.8 * i / n, 0.8 * i / n + 0.2)
        if on > 0:
            C.circle(ctx, px, py, r * on, c)
    ctx.restore()


# ---------------------------------------------------------------- dimensions
def _arrow(ctx, tip, ang, size, col, k=1.0):
    """a drafter's arrowhead: slim, its point at `tip`, heading along ang"""
    if k <= 0.01:
        return
    with C.at(ctx, tip[0], tip[1], rot=ang, scale=k):
        C.poly(ctx, [(0, 0), (-size, -size * 0.17), (-size, size * 0.17)]); C.fill(ctx, col)


def dimension(ctx, a, b, text, k=1.0, off=70, size=24, col=None, lw=2.0, fname='mono', gap=10):
    """the distance from a to b: two extension lines that leave a small gap at the part, a line with arrows, the value in its middle.
    off: how far the line lies from a to b, to the right of that way (minus: to its left). A value too wide for the gap goes over the line, with
    the arrows turned to push from outside. Returns the box of the value as four corners"""
    c = _pen(col)
    n = math.dist(a, b)
    if n < 1:
        raise ValueError('a dimension needs two points apart')
    ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    side = _sgn(off)
    nx, ny = -uy * side, ux * side
    d = abs(off)
    at = lambda u, v: (a[0] + ux * u + nx * v, a[1] + uy * u + ny * v)
    ang = math.atan2(uy, ux)
    if ang > math.pi / 2 - 1e-6 or ang < -math.pi / 2 - 1e-6:   # read from the bottom or from the right, never upside down
        turn = ang - math.pi if ang > 0 else ang + math.pi
    else:
        turn = ang
    tw, head = C.text_w(text, size, fname), size * 0.95
    fits = n >= tw + 2 * head + 2.6 * size
    mid = at(n / 2, d if fits else d + size * 1.25)
    half = tw / 2 + size * 0.45
    if k > 0.0005:
        grow = _between(k, 0.0, 0.4)
        for u in (0, n):
            if d > gap + 4 and grow > 0.001:
                C.line(ctx, [at(u, gap), at(u, C.mix(gap, d + size * 0.45, grow))], C.alpha(c, 0.85), lw * 0.8)
        run = _between(k, 0.3, 0.75)
        if run > 0.001:
            if fits:
                for s, e in ((n / 2 - half, 0), (n / 2 + half, n)):
                    tip = C.mix(s, e, run)
                    if abs(e - s) > 1:
                        C.line(ctx, [at(s, d), at(tip - head * 0.6 * _sgn(e - s) * run, d)], c, lw)
                    _arrow(ctx, at(tip, d), ang if e > s else ang + math.pi, head, c, min(1.0, run * 3))
            else:
                far = head * 2.2
                C.line(ctx, [at(0, d), at(n, d)], C.alpha(c, run), lw)
                for e, s in ((0, -1), (n, 1)):
                    C.line(ctx, [at(e + s * head * 0.6, d), at(e + s * C.mix(head * 0.6, far, run), d)], c, lw)
                    _arrow(ctx, at(e, d), ang + (math.pi if s > 0 else 0), head, c, run)
        said = _between(k, 0.6, 1.0)
        if said > 0.004:
            with C.at(ctx, mid[0], mid[1], rot=turn):
                C.text(ctx, text, 0, size / 2, size, C.alpha(c, c[3] * said), fname)
    ct, st = math.cos(turn), math.sin(turn)
    return [(mid[0] + p * ct - q * st, mid[1] + p * st + q * ct) for p, q in ((-tw / 2, -size / 2), (tw / 2, -size / 2), (tw / 2, size / 2), (-tw / 2, size / 2))]


def _sgn(v):
    return -1 if v < 0 else 1


def chain(ctx, points, texts, k=1.0, off=70, lag=0.5, **kw):
    """dimensions in a row that share one line, each a little after the one before. Returns the boxes of their values"""
    if len(texts) != len(points) - 1:
        raise ValueError(f'{len(points)} points make {len(points) - 1} dimensions, not {len(texts)}')
    n = max(1, len(texts) - 1)
    return [dimension(ctx, a, b, s, C.lin(k, lag * i / n, lag * i / n + 1 - lag) if len(texts) > 1 else k, off, **kw)
            for i, (a, b, s) in enumerate(zip(points, points[1:], texts))]


# ---------------------------------------------------------------- leaders
def leader(ctx, point, label, to, k=1.0, col=None, lw=2.2, size=30, bend=0.14, fname='text'):
    """a number (or a word) at `to` and a thin curved line from it to a point of the drawing. bend 0: a straight line"""
    c = _pen(col)
    pts = _lead(point, label, to, size, bend, fname)
    if k <= 0.0005:
        return
    said = _between(k, 0.0, 0.4)
    C.text(ctx, label, to[0], to[1] + size / 2, size, C.alpha(c, c[3] * said), fname)
    for p in lines._cut([pts], 0.0, _between(k, 0.2, 1.0)):
        C.line(ctx, p, c, lw)


def _lead(point, label, to, size, bend, fname):
    """the points of a leader: from beside its label to the point"""
    side = _sgn(point[0] - to[0])
    start = (to[0] + side * (C.text_w(label, size, fname) / 2 + size * 0.45), to[1])
    return lines._bezier(start, point, bend * side, 24)


def leaders(ctx, marks, k=1.0, left=None, right=None, top=80, bottom=None, size=30, lag=0.5, **kw):
    """number the parts of a figure: marks = [((x, y) on the part, its number)], the numbers in a column at x = left, x = right, or both.
    Each goes to its nearer column, stands as level with its part as the others let it, and no line crosses another. Returns {number: its place}"""
    if left is None and right is None:
        raise ValueError('leaders need a column: left, right or both')
    bottom = C.H - 80 if bottom is None else bottom
    from .craftlooks import label_spots
    bend = kw.pop('bend', 0.14)
    fname = kw.get('fname', 'text')
    cols = {}
    for i, (p, label) in enumerate(marks):
        x = min((v for v in (left, right) if v is not None), key=lambda v: abs(v - p[0]))
        cols.setdefault(x, []).append(i)
    to = {}
    for x, idx in cols.items():
        spots = sorted(label_spots([marks[i][0][1] for i in idx], top, bottom, size * 1.9))
        order = sorted(idx, key=lambda i: marks[i][0][1])
        for _ in range(len(idx) ** 2 + 1):                     # two lines that cross change places: the whole gets shorter each time, so it ends
            swap = next(((m, n) for m in range(len(order)) for n in range(m + 1, len(order))
                         if _cross((x, spots[m]), marks[order[m]][0], (x, spots[n]), marks[order[n]][0])), None)
            if swap is None:
                break
            order[swap[0]], order[swap[1]] = order[swap[1]], order[swap[0]]
        for i, y in zip(order, spots):
            to[i] = (x, y)
    from shapely.geometry import LineString
    ways = [LineString(_lead(p, s, to[i], size, bend, fname)) for i, (p, s) in enumerate(marks)]
    if any(a.crosses(b) for j, a in enumerate(ways) for b in ways[j + 1:]):
        bend = 0.0                                             # curved they would cross; straight they do not
    n = max(1, len(marks) - 1)
    for j, i in enumerate(sorted(to, key=lambda i: (to[i][0], to[i][1]))):
        leader(ctx, marks[i][0], marks[i][1], to[i], C.lin(k, lag * j / n, lag * j / n + 1 - lag), size=size, bend=bend, **kw)
    return {marks[i][1]: at for i, at in to.items()}


def _cross(a, b, c, d):
    side = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


# ---------------------------------------------------------------- the sheet
def frame(ctx, k=1.0, margin=34, band=30, cols=8, rows=4, col=None, size=16, fname='mono'):
    """the border of the sheet: two lines, and between them the zones, numbers along the top and bottom and letters down the sides.
    Returns the box (x, y, w, h) inside it"""
    c = _pen(col)
    x0, y0, x1, y1 = margin, margin, C.W - margin, C.H - margin
    b = band
    if k > 0.0005:
        with C.bleed():
            lines.draw_on(ctx, lambda: ctx.rectangle(x0, y0, x1 - x0, y1 - y0), _between(k, 0.0, 0.7), C.alpha(c, 0.8), 1.8)
            lines.draw_on(ctx, lambda: ctx.rectangle(x0 + b, y0 + b, x1 - x0 - 2 * b, y1 - y0 - 2 * b), _between(k, 0.1, 0.8), c, 4)
            f = _between(k, 0.6, 1.0)
            if f > 0.004:
                dim = C.alpha(c, 0.8 * f)
                for i in range(cols):
                    xa, xb = C.mix(x0 + b, x1 - b, i / cols), C.mix(x0 + b, x1 - b, (i + 1) / cols)
                    for y in (y0, y1 - b):
                        if i:
                            C.line(ctx, [(xa, y), (xa, y + b)], dim, 1.8)
                        C.text(ctx, str(i + 1), (xa + xb) / 2, y + b / 2 + size / 2, size, dim, fname)
                for j in range(rows):
                    ya, yb = C.mix(y0 + b, y1 - b, j / rows), C.mix(y0 + b, y1 - b, (j + 1) / rows)
                    for x in (x0, x1 - b):
                        if j:
                            C.line(ctx, [(x, ya), (x + b, ya)], dim, 1.8)
                        C.text(ctx, chr(65 + j), x + b / 2, (ya + yb) / 2 + size / 2, size, dim, fname)
    return x0 + b, y0 + b, x1 - x0 - 2 * b, y1 - y0 - 2 * b


def title_block(ctx, x, y, w, rows, k=1.0, row_h=62, col=None, size=23, fname='text', small='mono'):
    """the table in the corner of a sheet. rows: lists of (what, value) or (what, value, share of the width); each value shrinks to fit its box.
    Returns its height"""
    c = _pen(col)
    h = row_h * len(rows)
    lines.draw_on(ctx, lambda: ctx.rectangle(x, y, w, h), _between(k, 0.0, 0.6), c, 3.5)
    for j, row in enumerate(rows):
        yy = y + j * row_h
        kk = _between(k, 0.2 + 0.1 * j, 0.7 + 0.1 * min(j, 3))
        if j and kk > 0.001:
            C.line(ctx, [(x, yy), (x + w * kk, yy)], c, 1.8)
        shares = [r[2] if len(r) > 2 else 1.0 for r in row]
        xx = x
        for i, (cell, share) in enumerate(zip(row, shares)):
            cw = w * share / sum(shares)
            if i and kk > 0.001:
                C.line(ctx, [(xx, yy), (xx, yy + row_h * kk)], c, 1.8)
            f = _between(k, 0.55 + 0.08 * j, 0.8 + 0.06 * min(j, 3))
            if f > 0.004:
                with C.inside(ctx, xx, yy, cw, row_h, 'title block', pad=6):
                    C.text(ctx, cell[0], xx + 12, yy + 10 + size * 0.45, C.fit_size(cell[0], cw - 24, size * 0.45, small), C.alpha(c, 0.75 * f), small, 'l')
                    C.text(ctx, cell[1], xx + 12, yy + row_h * 0.74, C.fit_size(cell[1], cw - 24, size, fname), C.alpha(c, f), fname, 'l')
            xx += cw
    return h


# ---------------------------------------------------------------- turned parts
def smooth(profile, n=7):
    """a profile with its curves rounded: a point marked 1 (r, y, 1) stays a corner, the others lie on one curve between the corners"""
    P = [(p[0], p[1], bool(len(p) > 2 and p[2])) for p in profile]
    P[0], P[-1] = (*P[0][:2], True), (*P[-1][:2], True)
    out = [P[0]]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        if a[2] and b[2]:
            out.append(b)
            continue
        before = P[i - 1] if not a[2] else (2 * a[0] - b[0], 2 * a[1] - b[1])
        after = P[i + 2] if not b[2] else (2 * b[0] - a[0], 2 * b[1] - a[1])
        for j in range(1, n + 1):
            u = j / n
            q = [0.5 * (2 * a[m] + (b[m] - before[m]) * u + (2 * before[m] - 5 * a[m] + 4 * b[m] - after[m]) * u * u
                        + (3 * a[m] - before[m] - 3 * b[m] + after[m]) * u ** 3) for m in (0, 1)]
            out.append((max(0.0, q[0]), q[1], b[2] and j == n))
    return out


def profile_path(ctx, x, y, s, profile, side=0):
    """path: the front of a turned part. profile = [(radius, height), ...] from its top down, in units of s px; side 1 or -1 is one half of it"""
    r = [(x + p[0] * s, y + p[1] * s) for p in smooth(profile)]
    l = [(2 * x - q[0], q[1]) for q in r]
    if side > 0:
        C.poly(ctx, [(x, r[0][1])] + r + [(x, r[-1][1])])
    elif side < 0:
        C.poly(ctx, [(x, l[0][1])] + l + [(x, l[-1][1])])
    else:
        C.poly(ctx, r + l[::-1])


def solid(ctx, x, y, s, profile, k=1.0, tilt=0.22, lw=3.0, shade=1.0, heavy=0.8, col=None, page='bg', every=0.085):
    """a turned part seen from a little above, in line only: its rims as ellipses, ruled lines that follow its shape on the side away from the light.
    profile: [(radius, height)] or [(radius, height, 1)] from the top down, in units of s px; the 1 marks an edge that shows as a line.
    shade: how far the ruled lines come round (0 none). It hides what is behind it"""
    c, bg = _pen(col), look.S().col(page)
    pts = [(p[0] * s, y + p[1] * s, p[2]) for p in smooth(profile)]
    if len(pts) < 2:
        raise ValueError('a turned part needs two points or more')
    at = lambda i, a: (x + pts[i][0] * math.sin(a), pts[i][1] + pts[i][0] * tilt * math.cos(a))
    slope = [(b[0] - a[0]) / (b[1] - a[1] if abs(b[1] - a[1]) > 1e-6 else 1e-6) for a, b in zip(pts, pts[1:])]

    def side(i, band):
        """how far round, from the front, the surface is still seen at ring i of a band: its outline is there"""
        g = slope[band]
        if not pts[i][2]:
            g = (slope[i - 1] + slope[i]) / 2
        return math.acos(C.clamp(-g * tilt, -1.0, 1.0))
    arc = lambda i, a, n=40: [at(i, a * (2 * j / n - 1)) for j in range(n + 1)]
    ko, kh = _between(k, 0.0, 0.6), _between(k, 0.5, 1.0)
    last, edges = len(pts) - 1, []
    pen = lw * C.smooth(C.lin(ko, 0.0, 0.2))                   # every band starts at once: the pen comes down, no row of dots
    for hi in reversed(range(last)):                           # from the bottom band up, each one covers what it hides
        lo = hi + 1
        ah, al = side(hi, hi), side(lo, hi)
        for shape in (arc(lo, al) + arc(hi, ah)[::-1], arc(hi, math.pi)):
            ctx.new_path(); C.poly(ctx, shape); C.fill(ctx, bg)
        ctx.new_path(); C.poly(ctx, arc(lo, al) + arc(hi, ah)[::-1]); C.stroke(ctx, bg, 1.0)
        if kh > 0.001 and shade > 0 and al > 0.2:
            for j in range(int(1.6 / every)):
                a = math.pi / 2 - 0.05 - j * every * (1 + 0.05 * j)
                if a < math.pi / 2 - 1.05 * shade:
                    break
                if a > min(ah, al) or (max(pts[hi][0], pts[lo][0]) * abs(math.cos(a)) * every < 0.9 and j % 2):
                    continue                                   # round the back, or too tight to rule
                p, q = at(hi, a), at(lo, a)
                C.line(ctx, [p, (C.mix(p[0], q[0], kh), C.mix(p[1], q[1], kh))], C.alpha(c, 0.85), lw * 0.42)
        if ko > 0.001:
            if pts[lo][2] and pts[lo][0] > 0.5:
                rim = arc(lo, al)
                for p in lines._cut([rim], 0.0, ko):
                    for m, (u, v) in enumerate(zip(p, p[1:])):
                        C.line(ctx, [u, v], c, pen * (0.8 if lo < last else 1 + heavy * C.lin(m / 40, 0.35, 1.0)))
            flat = pts[hi][2] and pts[lo][2] and ah > 1.9      # a flange that nearly lies: its two rims say it all
            if not flat and (0.02 < ah < math.pi - 0.02 or 0.02 < al < math.pi - 0.02):
                edges += [([at(hi, sgn * ah), at(lo, sgn * al)], pen * (1 + extra)) for sgn, extra in ((-1, 0.0), (1, heavy))]
        if pts[hi][2]:                                         # a curve is whole: now its outline, so that its own bands do not nibble at it
            for (p, q), w in edges:
                C.line(ctx, [p, (C.mix(p[0], q[0], ko), C.mix(p[1], q[1], ko))], c, w)
            edges = []
    if pts[0][0] > 0.5 and ko > 0.001:                         # the top face
        for p in lines._cut([arc(0, math.pi)], 0.0, ko):
            C.line(ctx, p, c, pen * 0.9)


def apart(parts, k, gap):
    """how far each part of an exploded view has moved along the axis at k (0 assembled, 1 apart): [px], the middle part stays"""
    n = len(parts) if hasattr(parts, '__len__') else parts
    return [(i - (n - 1) / 2) * gap * C.inout(C.clamp(k)) for i in range(n)]


# ---------------------------------------------------------------- the review sheets: a humming top, invented for them
KNOB = [(0.0, -0.66), (0.045, -0.652), (0.075, -0.625), (0.085, -0.59), (0.072, -0.555), (0.042, -0.53), (0.03, -0.52, 1)]
SPINDLE = [(0.022, -0.52, 1), (0.022, -0.245, 1)]
COLLAR = [(0.07, -0.245, 1), (0.078, -0.235), (0.078, -0.195), (0.07, -0.185, 1)]
UPPER = [(0.07, -0.185, 1), (0.16, -0.172), (0.25, -0.145), (0.33, -0.105), (0.39, -0.055), (0.42, 0.0, 1)]
RIM = [(0.42, 0.0, 1), (0.445, 0.008, 1), (0.445, 0.042, 1), (0.42, 0.05, 1)]
WHEEL = [(0.30, -0.028, 1), (0.30, 0.03, 1)]
LOWER = [(0.42, 0.05, 1), (0.395, 0.105), (0.33, 0.17), (0.24, 0.225), (0.14, 0.262), (0.06, 0.28, 1)]
TIP = [(0.045, 0.28, 1), (0.045, 0.305, 1), (0.03, 0.34), (0.016, 0.37), (0.006, 0.382)]
WHOLE = KNOB + SPINDLE + COLLAR + UPPER + RIM + LOWER + TIP


def _shell(profile, thick):
    """a wall of this thickness under a profile, one half: the outside down, the inside back up"""
    out = [p[:2] for p in smooth(profile)]
    inside = []
    for i, p in enumerate(out):
        a, b = out[max(0, i - 1)], out[min(len(out) - 1, i + 1)]
        n = math.dist(a, b)
        inside.append((max(0.0, p[0] - (b[1] - a[1]) / n * thick), p[1] + (b[0] - a[0]) / n * thick))
    return out + inside[::-1]


def _front(ctx, x, y, s, k, kd):
    """the front view with its dimensions"""
    path = lambda: profile_path(ctx, x, y, s, WHOLE)
    outline(ctx, path, k, 4)
    for r, h in ((0.03, -0.52), (0.07, -0.245), (0.07, -0.185), (0.42, 0.0), (0.42, 0.05), (0.06, 0.28)):
        w = r * s * _between(k, 0.6, 1.0)
        if w > 0.5:
            C.line(ctx, [(x - w, y + h * s), (x + w, y + h * s)], _pen(), 2.2)
    holes = _between(k, 0.7, 1.0)                              # the slots that make it hum
    for i, r in ((-0.21, 0.020), (-0.07, 0.030), (0.07, 0.030), (0.21, 0.020)):
        if holes > 0.01:
            outline(ctx, lambda i=i, r=r: (ctx.new_sub_path(), C.rrect(ctx, x + (i - r) * s, y - 0.10 * s, 2 * r * s, 0.055 * s, 0.026 * s * min(1, r / 0.026))), holes, 2.6)
    centre_line(ctx, (x, y - 0.74 * s), (x, y + 0.46 * s), _between(k, 0.5, 1.0))
    boxes = [dimension(ctx, (x - 0.445 * s, y + 0.045 * s), (x + 0.445 * s, y + 0.045 * s), '89 mm', kd, 0.46 * s)]
    boxes.append(dimension(ctx, (x + 0.006 * s, y + 0.382 * s), (x + 0.006 * s, y - 0.66 * s), '104 mm', kd, 0.56 * s))
    boxes.append(dimension(ctx, (x + 0.085 * s, y - 0.245 * s), (x + 0.085 * s, y - 0.66 * s), '41', kd, 0.22 * s))
    return boxes


def _section(ctx, x, y, s, k, kh):
    """the same top cut through its middle: walls hatched, the wheel inside"""
    half = {'upper': _shell([(0.022, -0.185, 1)] + UPPER, 0.024), 'lower': _shell(LOWER[:-1] + [(0.045, 0.283, 1)], 0.024),
            'rim': [(0.392, 0.0), (0.42, 0.0), (0.445, 0.008), (0.445, 0.042), (0.42, 0.05), (0.392, 0.05)],
            'wheel': [(0.022, -0.016), (0.24, -0.016), (0.25, -0.03), (0.33, -0.03), (0.33, 0.034), (0.25, 0.034), (0.24, 0.02), (0.022, 0.02)],
            'collar': [(0.022, -0.245), (0.07, -0.245), (0.078, -0.235), (0.078, -0.195), (0.07, -0.185), (0.022, -0.185)]}
    turn = {'upper': -math.pi / 4, 'lower': math.pi / 4, 'rim': -math.pi / 4, 'wheel': -math.pi / 4, 'collar': math.pi / 4}
    pin = KNOB + [(0.022, -0.52, 1), (0.022, 0.255, 1), (0.045, 0.255, 1)] + TIP
    for name, pts in half.items():
        for sgn in (-1, 1):
            path = lambda: C.poly(ctx, [(x + sgn * p * s, y + q * s) for p, q in pts])
            ctx.new_path(); path(); C.fill(ctx, look.S().bg)
            cut(ctx, path, kh, 11 if name != 'wheel' else 15, turn[name] * sgn, 1.8)
            outline(ctx, path, k, 3)
    outline(ctx, lambda: profile_path(ctx, x, y, s, pin), k, 3)   # a solid pin is not hatched
    centre_line(ctx, (x, y - 0.74 * s), (x, y + 0.46 * s), _between(k, 0.5, 1.0))


def _top(ctx, x, y, s, k):
    """the view from above: circles, the slots in a ring"""
    for r, lw in ((0.445, 4), (0.42, 2.2), (0.078, 3), (0.07, 1.8), (0.085, 3)):
        outline(ctx, lambda r=r: (ctx.new_sub_path(), ctx.arc(x, y, r * s, -math.pi / 2, 1.5 * math.pi)), k, lw)
    for i in range(12):
        a = C.TAU * i / 12
        kk = C.lin(k, 0.5 + 0.03 * i, 0.65 + 0.03 * i)
        if kk > 0.01:
            with C.at(ctx, x + math.cos(a) * 0.30 * s, y + math.sin(a) * 0.30 * s, rot=a, scale=kk):
                C.rrect(ctx, -0.028 * s, -0.022 * s, 0.056 * s, 0.044 * s, 0.02 * s); C.stroke(ctx, _pen(), 2.4)
    R = 0.52 * s
    centre_line(ctx, (x - R, y), (x + R, y), _between(k, 0.4, 0.9)); centre_line(ctx, (x, y - R), (x, y + R), _between(k, 0.4, 0.9))


def blueprint(ctx, k=1.0):
    """the first review sheet: three views of an invented humming top, in the order a plotter draws them"""
    S = look.S()
    look.backdrop(ctx, 0.0, 'bg', drift=(0, 0))
    ko, kh, kd, kt = C.lin(k, 0.08, 0.5), C.lin(k, 0.42, 0.68), C.lin(k, 0.62, 0.9), C.lin(k, 0.75, 1.0)
    frame(ctx, C.lin(k, 0.0, 0.3))
    _front(ctx, 382, 522, 600, ko, kd)
    _section(ctx, 1030, 522, 600, C.lin(ko, 0.15, 1.0), kh)
    _top(ctx, 1612, 380, 430, C.lin(ko, 0.3, 1.0))
    leaders(ctx, [((1030 + 0.35 * 600, 522 - 0.077 * 600), 'A'), ((1030 + 0.30 * 600, 522), 'B'), ((1030 + 0.30 * 600, 522 + 0.177 * 600), 'C')],
            kd, right=1356, top=400, bottom=700, size=23, col='primary', bend=0.0)
    f = _between(kt, 0.0, 0.6)
    for s, x, y in (('FRONT VIEW', 382, 896), ('SECTION', 1030, 836), ('FROM ABOVE', 1612, 662)):
        if f > 0.004:
            C.text(ctx, s, x, y, 25, C.alpha(S.primary, f), 'text')
    title_block(ctx, 1246, 1016 - 3 * 70, 610, [[('TITLE', 'Humming top', 2), ('SHEET', '1 of 2', 1)], [('MADE OF', 'Tin and beech wood', 2), ('SCALE', '1 : 1', 1)],
                                      [('DRAWN BY', 'the motion kit', 2), ('UNITS', 'mm', 1)]], kt, row_h=70)
    if f > 0.004:
        for i, s in enumerate(('A  upper shell, slots for the hum', 'B  flywheel, pressed on the pin', 'C  lower shell, soldered to the rim')):
            C.text(ctx, s, 748, 906 + i * 34, 17, C.alpha(S.paper, f), 'mono', 'l')


def patent(ctx, k=1.0):
    """the second review sheet: the same top in ink on old paper, pulled apart along its axis and whole again, its parts numbered"""
    S = look.S()
    look.backdrop(ctx, 0.0, 'bg')
    ks, kn = C.lin(k, 0.0, 0.6), C.lin(k, 0.55, 1.0)
    x, s = 560, 540
    parts = [('knob', KNOB, 466), ('spindle', SPINDLE, 486), ('collar', COLLAR, 486), ('upper', UPPER, 512), ('wheel', WHEEL, 590), ('lower', RIM + LOWER[1:], 690), ('tip', TIP, 744)]
    y = {n: at for n, _, at in parts}
    centre_line(ctx, (x, 74), (x, 990), C.lin(k, 0.0, 0.3), lw=2.0)
    for n, p, _ in reversed(parts):
        solid(ctx, x, y[n], s, p, ks)
    X, Y, big = 1370, 640, 640
    shadow = lambda: C.oval(ctx, X + 100, Y + 0.385 * big, 170, 26)
    stipple(ctx, shadow, C.lin(k, 0.45, 0.8), 6.5, 1.7, light=0.0, floor=0.25)
    solid(ctx, X, Y, big, WHOLE, ks)
    for i in range(-2, 3):                                     # its slots, seen on the curve of the shell
        a = i * 0.42 - 0.1
        open_ = _between(ks, 0.5, 1.0)
        if open_ > 0.01:
            with C.at(ctx, X + 0.30 * big * math.sin(a), Y - 0.12 * big + 0.30 * big * 0.22 * math.cos(a), rot=-a * 0.35, scale=open_):
                ctx.new_path(); C.oval(ctx, 0, 0, 0.032 * big * math.cos(a), 0.02 * big); C.fill(ctx, _pen())
    at = lambda n, r, h: (x + r * s, y[n] + h * s)
    leaders(ctx, [(at('knob', 0.06, -0.60), '10'), (at('spindle', -0.012, -0.36), '12'), (at('collar', 0.06, -0.205), '14'), (at('upper', -0.27, -0.08), '16'),
                  (at('wheel', 0.24, 0.05), '18'), (at('lower', -0.40, 0.05), '20'), (at('lower', 0.24, 0.23), '22'), (at('tip', -0.02, 0.33), '24')],
            kn, left=210, right=910, top=150, bottom=940, size=30)
    leaders(ctx, [((X + 0.06 * big, Y - 0.60 * big), '10'), ((X + 0.205 * big, Y - 0.065 * big), '26'), ((X + 0.44 * big, Y + 0.055 * big), '20'), ((X + 0.03 * big, Y + 0.345 * big), '24')],
            kn, right=1772, top=200, bottom=940, size=30)
    f = _between(kn, 0.4, 1.0)
    if f > 0.004:
        c = C.alpha(_pen(), f)
        C.text(ctx, 'FIG. 1', x, 1034, 34, c, 'display')
        C.text(ctx, 'FIG. 2', X, 1034, 34, c, 'display')
        C.text(ctx, 'A HUMMING TOP', X, 130, 44, c, 'display', track=0.06)
        C.text(ctx, 'an invented toy, drawn for this sheet', X, 178, 21, c, 'text-medium')


def cases():
    """[(name, draw(ctx, t))] of what draws itself here, for the check that nothing turns up in one frame"""
    on = lambda t: C.lin(t, 1.0, 5.0)
    box = lambda ctx: lambda: ctx.rectangle(500, 300, 700, 400)
    return [('dimension', lambda ctx, t: dimension(ctx, (500, 500), (1300, 500), '80 mm', on(t), size=60, lw=6)),
            ('a small dimension', lambda ctx, t: dimension(ctx, (900, 500), (960, 500), '6 mm', on(t), size=60, lw=6)),
            ('cut', lambda ctx, t: cut(ctx, box(ctx), on(t), gap=40, lw=8)),
            ('leaders', lambda ctx, t: leaders(ctx, [((900, 300), '1'), ((960, 700), '2')], on(t), right=1500, size=60, lw=6)),
            ('stipple', lambda ctx, t: stipple(ctx, box(ctx), on(t), 40, 7)),
            ('a turned part', lambda ctx, t: solid(ctx, 960, 560, 800, UPPER, on(t), lw=8)),
            ('title block', lambda ctx, t: title_block(ctx, 400, 300, 1000, [[('WHAT', 'a thing')], [('BY', 'a hand')]], on(t), row_h=160, size=60)),
            ('the blueprint', lambda ctx, t: blueprint(ctx, on(t))), ('the patent', lambda ctx, t: patent(ctx, on(t)))]


STRIP = (0.15, 0.32, 0.48, 0.62, 0.8, 1.0)


def strip(path, cols=3, cw=620):
    """six moments of the blueprint drawing itself, on one picture"""
    from . import styles
    pad, ch = 10, int(cw * C.H / C.W)
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * (cw + pad) + pad, -(-len(STRIP) // cols) * (ch + pad) + pad)
    ctx = cairo.Context(sf)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for i, k in enumerate(STRIP):
        one = finished(lambda c, k=k: blueprint(c, k))
        ctx.save(); ctx.translate(pad + (i % cols) * (cw + pad), pad + (i // cols) * (ch + pad)); ctx.scale(cw / C.W, cw / C.W)
        ctx.set_source_surface(one, 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST); ctx.paint(); ctx.restore()
    return styles._save(sf, path)


def finished(draw):
    """one picture with the brand's finish on it, as a surface"""
    import numpy as np
    from . import finish
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W, C.H)
    draw(cairo.Context(sf)); sf.flush()
    fr = finish.apply(np.ndarray((C.H, C.W, 4), np.uint8, sf.get_data(), 0, (sf.get_stride(), 4, 1)).copy(), 0.0)
    return cairo.ImageSurface.create_for_data(bytearray(np.ascontiguousarray(fr).tobytes()), cairo.FORMAT_RGB24, C.W, C.H)


if __name__ == '__main__':
    import argparse
    from . import style, styles
    ap = argparse.ArgumentParser(description='the review sheets of the technical drawings')
    ap.add_argument('png', nargs='?')
    ap.add_argument('--check', action='store_true', help='every piece draws itself by degrees')
    ap.add_argument('--patent', action='store_true', help='the ink drawing on old paper')
    ap.add_argument('--strip', action='store_true', help='six moments of the blueprint drawing itself')
    a = ap.parse_args()
    style.load(styles.brand_of('patent-drawing' if a.patent else 'blueprint'))
    if a.check or not a.png:
        from . import steady
        raise SystemExit(1 if steady.check_cases('drafting', cases(), t1=5.5, quick=('cut', 'the blueprint')) else 0)
    print(strip(a.png) if a.strip else styles._save(finished(patent if a.patent else blueprint), a.png))
