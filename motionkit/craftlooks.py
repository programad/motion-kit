"""Native pixels, frosted glass, editorial data and physical cut-card drawing primitives."""
import math

import cairo
import numpy as np

from . import core as C, depth, finish, fx


def native_layer(ctx, draw, width=320, height=180):
    """Paint an opaque native-size pixel canvas into the shot using nearest-neighbour sampling."""
    surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
    small = cairo.Context(surface)
    small.set_antialias(cairo.ANTIALIAS_NONE)
    draw(small, width, height)
    ctx.save()
    ctx.scale(C.W / width, C.H / height)
    ctx.set_source_surface(surface, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_NEAREST)
    ctx.paint()
    ctx.restore()


def dialog_box(ctx, box, text, progress, t, dark, light, size=9):
    """Draw a native-pixel RPG dialogue box with a clipped, typed message and a blinking continue arrow."""
    x, y, w, h = box
    ctx.rectangle(x, y, w, h)
    C.fill(ctx, light)
    ctx.rectangle(x + 1, y + 1, w - 2, h - 2)
    C.fill(ctx, dark)
    ctx.save()
    ctx.rectangle(x + 5, y + 1, w - 18, h - 2)
    ctx.clip()
    C.text(ctx, text[:int(len(text) * C.clamp(progress))], x + 6, y + h * .65,
           size, light, 'display', align='l')
    ctx.restore()
    if progress >= 1 and int(t * 3) % 2 == 0:
        C.poly(ctx, [(x+w-13, y+h-10), (x+w-5, y+h-10), (x+w-9, y+h-6)])
        C.fill(ctx, light)


def lcd_frame(fr, colors, width=320, previous=None, ghost=.18):
    """Quantize a handheld frame to four greens; grid and optional prior frame never add colors."""
    if len(colors) != 4:
        raise ValueError('LCD requires exactly four ordered colors, darkest first')
    if width < 1 or not 0 <= ghost <= 1:
        raise ValueError('width must be positive and ghost must be a fraction')
    h, w = fr.shape[:2]
    wide = min(w, width)
    tall = max(1, round(h * wide / w))
    sx = np.minimum(w - 1, ((np.arange(wide) + .5) * w / wide).astype(int))
    sy = np.minimum(h - 1, ((np.arange(tall) + .5) * h / tall).astype(int))
    pixels = fr[sy[:, None], sx].astype(np.float32)
    if previous is not None:
        if previous.shape != fr.shape:
            raise ValueError('previous frame must match the current frame')
        old = previous[sy[:, None], sx, :3]
        pixels[..., :3] = pixels[..., :3] * (1 - ghost) + old * ghost
    palette = np.rint(np.array([finish._bgr(c) for c in colors])).astype(np.uint8)
    ordered = np.tile(finish._BAYER, (tall // 4 + 1, wide // 4 + 1))[:tall, :wide]
    delta = pixels[..., None, :3] + ordered[..., None, None] * 10 - palette
    nearest = (delta * delta).sum(axis=-1).argmin(axis=-1)
    yy, xx = np.arange(h) * tall / h, np.arange(w) * wide / w
    codes = nearest[yy.astype(int)[:, None], xx.astype(int)]
    if w / wide >= 3 and h / tall >= 3:
        edge = ((yy % 1)[:, None] > .81) | ((xx % 1)[None, :] > .81)
        # Fixed subpixel shadow: the brightest cells keep their core, darken one swatch at the grid.
        codes = np.maximum(0, codes - edge)
    out = fr.copy()
    out[..., :3] = palette[codes]
    return out


def glass_panel(ctx, box, radius, blur, tint, seed=1):
    """Frost a rounded crop of the already painted Cairo image surface, then add tint, sheen and rim."""
    if blur <= 0:
        raise ValueError('glass blur must be positive')
    x, y, w, h = box
    target = ctx.get_target()
    if isinstance(target, cairo.RecordingSurface):
        # The kit's bounds/measurement pass has no pixels. Trace the same panel geometry there.
        ctx.new_path()
        C.rrect(ctx, x, y, w, h, radius)
        C.fill(ctx, tint)
        return
    if not isinstance(target, cairo.ImageSurface) or target.get_format() != cairo.FORMAT_ARGB32:
        raise TypeError('glass_panel needs an ARGB32 Cairo image surface')
    sw, sh = target.get_width(), target.get_height()
    if w <= 0 or h <= 0:
        return
    corners = [ctx.user_to_device(a, b) for a in (x, x+w) for b in (y, y+h)]
    sigma = max(.5, max(math.hypot(*ctx.user_to_device_distance(blur, 0)),
                        math.hypot(*ctx.user_to_device_distance(0, blur))))
    pad = math.ceil(sigma * 3 + 2)
    x0 = max(0, math.floor(min(p[0] for p in corners)) - pad)
    y0 = max(0, math.floor(min(p[1] for p in corners)) - pad)
    x1 = min(sw, math.ceil(max(p[0] for p in corners)) + pad)
    y1 = min(sh, math.ceil(max(p[1] for p in corners)) + pad)
    if x1 <= x0 or y1 <= y0:
        return
    target.flush()
    frame = np.ndarray((sh, sw, 4), np.uint8, target.get_data(), strides=(target.get_stride(), 4, 1))
    roi = frame[y0:y1, x0:x1]
    factor = 2 if min(roi.shape[:2]) >= 4 else 1
    # Work from a padded region at half size; do not sample or blur a previously generated layer again by accident.
    smaller = fx._small(roi, factor) if factor > 1 else roi.astype(np.float32)
    softened = depth.blur_array(smaller, sigma / factor)
    noise = np.random.default_rng(seed).normal(0, 1.1, softened.shape[:2])
    softened[..., :3] += noise[..., None] * (softened[..., 3:4] / 255)
    softened[..., :3] = np.minimum(softened[..., :3], softened[..., 3:4])
    out = np.ascontiguousarray(np.clip(softened, 0, 255).astype(np.uint8))
    surface = cairo.ImageSurface.create_for_data(out, cairo.FORMAT_ARGB32, out.shape[1], out.shape[0])
    ctx.save()
    for layer in (11, 8, 5, 2):
        ctx.new_path()
        C.rrect(ctx, x-layer, y+8-layer, w+2*layer, h+2*layer, radius+layer)
        C.fill(ctx, (.02,.03,.09,.052))
    ctx.new_path()
    C.rrect(ctx, x, y, w, h, radius)
    ctx.clip()
    ctx.save()
    ctx.identity_matrix()
    ctx.translate(x0, y0)
    ctx.scale((x1-x0) / out.shape[1], (y1-y0) / out.shape[0])
    ctx.set_source_surface(surface, 0, 0)
    ctx.get_source().set_extend(cairo.EXTEND_PAD)
    ctx.get_source().set_filter(cairo.FILTER_BILINEAR)
    ctx.paint()
    ctx.restore()
    C.src(ctx, tint)
    ctx.paint()
    sheen = cairo.LinearGradient(x, y, x+w, y+h)
    sheen.add_color_stop_rgba(0, 1, 1, 1, .25)
    sheen.add_color_stop_rgba(.48, 1, 1, 1, .025)
    sheen.add_color_stop_rgba(1, 1, 1, 1, .11)
    ctx.set_source(sheen)
    ctx.paint()
    ctx.restore()
    rim = cairo.LinearGradient(x, y, x+w, y+h)
    rim.add_color_stop_rgba(0, 1, 1, 1, .9)
    rim.add_color_stop_rgba(1, 1, 1, 1, .28)
    C.rrect(ctx, x, y, w, h, radius)
    ctx.set_source(rim)
    ctx.set_line_width(1.4)
    ctx.stroke()


def paper_layer(ctx, path, color, gap=12, torn=False, seed=1, holes=False, turn=0.0):
    """Paint an irregular cut-card silhouette, lifted soft shadow, lit core edge and stable seeded fibres.

    turn = how far (radians) the context is rotated for this card, so its shadow still falls down the picture and its
    upper edge is still the lit one when a limb swings or a card spins."""
    if gap < 0:
        raise ValueError('paper gap must not be negative')
    ctx.save()
    if holes:
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    # A white core under the visible card stays brighter on top.
    ctx.save()
    ctx.translate(math.cos(turn) + gap*.55*math.sin(turn), gap*.55*math.cos(turn) - math.sin(turn))
    for i in range(7, 0, -1) if gap else ():
        ctx.new_path()
        path(ctx)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(gap * i / 8)
        C.src(ctx, (.10, .075, .045, .026 + (7-i)*.006))
        ctx.stroke_preserve()
        ctx.fill()
    ctx.restore()
    ctx.new_path()
    path(ctx)
    x0, y0, x1, y1 = ctx.path_extents()
    shape = ctx.copy_path()
    ctx.save()
    ctx.clip()
    C.src(ctx, color)
    ctx.paint()
    rng = np.random.default_rng(seed)
    count = int(min(3100, max(0, (x1-x0)*(y1-y0)/175)))
    for _ in range(count):
        xx, yy = rng.uniform(x0, x1), rng.uniform(y0, y1)
        a = rng.uniform(.06, .22)
        ctx.move_to(xx, yy)
        ctx.rel_line_to(rng.uniform(.7, 5), rng.uniform(-.9, .9))
        ctx.set_line_width(.75)
        C.src(ctx, (1, .98, .87, a) if rng.random() < .5 else (.19, .12, .08, a * .53))
        ctx.stroke()
    if torn:
        for xx in np.arange(x0, x1, 5):
            yy = y0 + float(rng.uniform(-1, 4))
            C.circle(ctx, xx, yy, 1.1, (1, .97, .85, .36))
    ctx.restore()
    ctx.append_path(shape)
    mx, my, dx, dy = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2, (y1-y0)/2
    if turn:                                                    # the same corner to corner light, turned back
        dx, dy = dx*math.cos(turn) + dy*math.sin(turn), dy*math.cos(turn) - dx*math.sin(turn)
    edge = cairo.LinearGradient(mx-dx, my-dy, mx+dx, my+dy)
    edge.add_color_stop_rgba(0, 1, .97, .87, .99 if torn else .78)
    edge.add_color_stop_rgba(.47, 1, .97, .87, .47)
    edge.add_color_stop_rgba(1, .27, .14, .10, .47)
    ctx.set_source(edge)
    ctx.set_line_width(3.1 if torn else 1.8)
    ctx.stroke()
    ctx.restore()


def pictogram_rows(ctx, box, rows, unit, icon, color, ink, size=30):
    """Label data rows and repeat one icon per unit, clipping the last icon to the true fraction."""
    rows = tuple(rows)
    if (not rows or not math.isfinite(unit) or unit <= 0
            or any(not math.isfinite(v) or v < 0 for _, v in rows)):
        raise ValueError('pictogram rows require finite nonnegative values and a positive unit')
    x, y, w, h = box
    line = h/len(rows)
    size = min(size, line*.7)                                   # words never taller than their own row
    digits = max(C.text_w(figure_text(value), size) for _, value in rows) + 14
    label = max(C.text_w(name, size) for name, _ in rows) + 20
    max_icons = max(1, math.ceil(max(value for _, value in rows)/unit))
    step = min(line*.74, (w-label-digits)/max_icons)
    if step <= 0 or max_icons > 240:
        raise ValueError('pictogram does not fit; use a larger unit or a wider box')
    for i, (name, value) in enumerate(rows):
        yy = y+i*line + line*.12
        C.text(ctx, name, x, yy+line*.49, size, ink, align='l')
        C.text(ctx, figure_text(value), x+w, yy+line*.49, size, ink, align='r')
        n = value/unit
        for j in range(math.ceil(n)):
            xx = x+label+j*step
            d = step*.84
            share = min(1, n-j)
            ctx.save()
            ctx.rectangle(xx, yy, d*share, d)
            ctx.clip()
            icon(ctx, xx, yy, d, color)
            ctx.restore()


def figure_text(v):
    """a number from the data as it is printed: thousands parted, six figures, never rounded above the point or put in powers of ten"""
    return f'{v:,.{max(6, len(str(int(abs(v)))))}g}'


def label_spots(wanted, lo, hi, gap):
    """where labels stand on a line from lo to hi: each as near to the place it wants as it can, `gap` apart, in the same order"""
    n = len(wanted)
    if (n-1)*gap > hi-lo + 1e-9:
        raise ValueError(f'{n} labels {gap:g} px apart do not fit in {hi-lo:g} px')
    order = sorted(range(n), key=lambda i: wanted[i])
    heaps = []                                                  # labels that touch move as one: [the sum of their wishes, how many]
    for place, i in enumerate(order):
        heaps.append([wanted[i]-place*gap, 1])
        while len(heaps) > 1 and heaps[-2][0]/heaps[-2][1] > heaps[-1][0]/heaps[-1][1]:
            total, count = heaps.pop()
            heaps[-1][0] += total
            heaps[-1][1] += count
    at = [min(max(total/count, lo), hi-(n-1)*gap) for total, count in heaps for _ in range(count)]
    spots = [0.0]*n
    for place, i in enumerate(order):
        spots[i] = at[place] + place*gap
    return spots


def _crosses(p, q, box):
    """does the straight line from p to q touch the box (x, y, w, h)?"""
    x, y, w, h = box
    t0, t1 = 0.0, 1.0
    for a, d, low, high in ((p[0], q[0]-p[0], x, x+w), (p[1], q[1]-p[1], y, y+h)):
        if abs(d) < 1e-9:
            if not low <= a <= high:
                return False
            continue
        u, v = sorted(((low-a)/d, (high-a)/d))
        t0, t1 = max(t0, u), min(t1, v)
    return t0 <= t1


def annotate(ctx, point, text, offset, color, clear_of=None, size=23, margin=24):
    """Set an editorial callout on a two-segment leader; it stays in the frame and off what editorial_chart returned."""
    x, y = point
    wide = C.text_w(text, size)
    drawn = clear_of or {'lines': [], 'boxes': []}

    def place(dx, dy):
        side = 1 if dx >= 0 else -1
        left = x+dx+12*side - (wide if side < 0 else 0)
        return side, (left, y+dy+7-size, wide, size*1.3), [(x, y), (x+dx*.48, y+dy), (x+dx, y+dy)]

    def free(box, leader):
        bx, by, bw, bh = box
        if bx < margin or by < margin or bx+bw > C.W-margin or by+bh > C.H-margin:
            return False
        roomy = (bx-8, by-8, bw+16, bh+16)
        if any(_crosses(p, q, roomy) for line in drawn['lines'] for p, q in zip(line, line[1:])):
            return False
        return not any(bx-8 < ox+ow and ox < bx+bw+8 and by-6 < oy+oh and oy < by+bh+6
                       or any(_crosses(p, q, (ox, oy, ow, oh)) for p, q in zip(leader, leader[1:]))
                       for ox, oy, ow, oh in drawn['boxes'])

    # The place asked for first, then nearer to it before further from it, on its own side of the point before the other
    # three. It depends on where the lines end up, never on how far one has come, so a callout does not jump.
    sx, sy = 1 if offset[0] >= 0 else -1, 1 if offset[1] >= 0 else -1
    wx, wy = max(24, abs(offset[0])), max(24, abs(offset[1]))
    tries = [(abs(fx-1)*wx + abs(fy-1)*wy + (60 if mx < 0 else 0) + (40 if my < 0 else 0), (wx*fx*sx*mx, wy*fy*sy*my))
             for fx in (1, .5, 1.5, 2.2, 3) for fy in (1, .6, 1.5, 2, 2.6, 3.4, 4.4, 5.5) for mx in (1, -1) for my in (1, -1)]
    for dx, dy in [tuple(offset)] + [o for _, o in sorted(tries)]:
        side, box, leader = place(dx, dy)
        if free(box, leader):
            C.line(ctx, leader, color, 2)
            C.text(ctx, text, x+dx+12*side, y+dy+7, size, color, align='l' if side > 0 else 'r')
            if clear_of is not None:
                clear_of['boxes'].append(box)                   # the next callout keeps off this one
            return box
    raise ValueError(f'no clear place for the annotation {text!r}: give it another offset or fewer words')


def _source(ctx, source, x, y, w, ink):
    """the source line under a chart, on as many lines as the chart's width asks for"""
    for i, line in enumerate(C.wrap('SOURCE: '+source, w, 21, 'mono')):
        C.text(ctx, line, x, y+i*34, 21, ink, 'mono', align='l')


def editorial_bars(ctx, box, rows, maximum, k, ink, quiet, highlight, source):
    """Set numeral values beside a fixed-scale bar comparison with a required source."""
    rows = tuple(rows)
    if (not rows or not isinstance(source, str) or not source.strip() or not math.isfinite(maximum)
            or maximum <= 0 or any(not math.isfinite(v) or not 0 <= v <= maximum for _, v in rows)):
        raise ValueError('bars require a source, a positive scale and finite values within that scale')
    from .data import hbars
    x, y, w, h = box
    size = h/len(rows)*.325                                     # hbars' own size, smaller where the names would push out the bars
    places = max(_places(v) for _, v in rows)
    words = max(C.text_w(n, size) for n, _ in rows) + size + C.text_w(f'{maximum:,.{places}f}', size)
    size *= min(1, w*.6/words)
    hbars(ctx, box, [v for _, v in rows], C.clamp(k), labels=[n for n, _ in rows], size=size, decimals=places,
          cols=(quiet, highlight), lead=len(rows)-1, text_col=ink, track=None,
          vmax=maximum, show_values=True)
    _source(ctx, source, x, y+h+45, w, ink)


def _places(v):
    """how many decimals a value needs to be printed as it is (two at most)"""
    return next((p for p in (0, 1) if abs(round(v, p)-v) < 1e-9), 2)


def editorial_chart(ctx, box, series, source, k, max_value, ink, quiet, highlight):
    """Draw a factual comparison with a source, labels on the lines that never overlap, the highlighted line last; returns its geometry.

    What it returns is where everything ends up, whatever k is: {'ends': {name: the last point}, 'lines': [points],
    'boxes': [each label's (x, y, w, h)]}. Give it to `annotate(..., clear_of=)`, so a callout keeps off all of it."""
    series = tuple((str(name), tuple(values)) for name, values in series)
    if (not isinstance(source, str) or not source.strip() or not series or not math.isfinite(max_value)
            or max_value <= 0 or any(len(v) < 2 or any(not math.isfinite(p) or not 0 <= p <= max_value
                                                       for p in v) for _, v in series)):
        raise ValueError('valid nonnegative series, chart maximum and a source are required')
    x, y, w, h = box
    said = [f'{name} {figure_text(values[-1])}' for name, values in series]
    gutter = max(max(C.text_w(name, 24) for name, _ in series) + 100, max(C.text_w(s, 24) for s in said) + 40)
    if w <= gutter or h < 34 * len(series):
        raise ValueError('not enough room for direct labels')
    cw = w-gutter
    for f in (0, .25, .5, .75, 1) if h >= 104 else (0, .5, 1) if h >= 52 else (0, 1):     # the figures of the scale never touch
        yy = y+h*(1-f)
        C.line(ctx, [(x, yy), (x+cw, yy)], C.alpha(quiet, .65), 1)
        C.text(ctx, figure_text(max_value*f), x-10, yy+7, 18, ink, align='r')
    lines, tones = [], []
    for i, (name, values) in enumerate(series):
        col = highlight if i == len(series)-1 else quiet
        progress = C.clamp(k) if i == len(series)-1 else 1
        # Equal-height data points use bounded linear intervals. The line stays true to the observations.
        pts = [(x+cw*j/(len(values)-1), y+h*(1-v/max_value)) for j, v in enumerate(values)]
        pos = progress*(len(pts)-1)
        j = min(int(pos), len(pts)-2)
        p, q = pts[j], pts[j+1]
        along = pos-j
        tip = (C.mix(p[0], q[0], along), C.mix(p[1], q[1], along))
        if progress > 0:
            grown = min(1, progress/.06)                        # the pen comes down, it is not there at once
            C.line(ctx, pts[:j+1]+[tip], col, (6 if i == len(series)-1 else 3)*grown)
            C.circle(ctx, *tip, (7 if i == len(series)-1 else 4)*grown, col)
        lines.append(pts)
        tones.append((col, C.smooth(C.lin(progress, .88, 1))))
    # Every label has its place from the start: the last one fades in as its line arrives and moves none of the others.
    ends = [pts[-1][1] for pts in lines]
    boxes = []
    for yy, label, text, (col, shown) in zip(ends, label_spots(ends, y, y+h, 34), said, tones):
        if shown > .004:
            C.line(ctx, [(x+cw+6, yy), (x+cw+26, label)], C.alpha(col, shown), 1.5)
            C.text(ctx, text, x+cw+34, label+8, 24, C.alpha(ink, shown), align='l')
        boxes.append((x+cw+4, label-16, gutter-4, 31))
    _source(ctx, source, x, y+h+58, w, ink)
    return {'ends': {name: pts[-1] for (name, _), pts in zip(series, lines)}, 'lines': lines, 'boxes': boxes}


# ---------------------------------------------------------------- the review page of the chart pieces
TOWNS = (('Alder', (22, 24, 27, 29, 31, 33.5)), ('Birch', (31, 30, 32, 33, 33, 34)), ('Cedar', (12, 15, 21, 26, 30, 32.5)),
         ('Dogwood', (40, 38, 37, 36, 35, 34.5)), ('Elm', (18, 18, 17, 16, 14, 12)), ('Hazel', (9, 9, 10, 10, 11, 11)),
         ('Linden', (6, 9, 17, 29, 41, 46)))
VISITS = (('Linden', 1284500), ('Dogwood', 964200), ('Hazel', 307900))


def _parcel(ctx, x, y, s, color):
    """a small parcel, the pictogram of the review page"""
    C.rect(ctx, x, y+s*.2, s*.9, s*.7, color, s*.06)
    C.rect(ctx, x+s*.36, y+s*.2, s*.18, s*.7, (1, 1, 1, .55))


def _news_page(ctx, t=0.0):
    """a newspaper page of made-up data: seven lines that end close together, two callouts, long numbers, a pictogram"""
    from . import look
    S = look.S()
    look.backdrop(ctx, t, 'bg', pattern='none')
    C.text(ctx, 'THE RIVER REGISTER', 110, 108, 26, S.ink, 'mono', 'l')
    C.line(ctx, [(110, 134), (1810, 134)], S.ink, 3)
    C.text(ctx, 'Linden overtakes every town on the river', 110, 226, C.fit_size('Linden overtakes every town on the river', 1700, 62, 'display'), S.ink, 'display', 'l')
    C.text(ctx, 'Parcels a day, in thousands, over six years. The numbers are made up for this page.', 110, 290, 27, S.ink, 'text-medium', 'l')
    made = editorial_chart(ctx, (170, 370, 960, 520), TOWNS, 'made-up figures, drawn to test the labels of this chart', 1, 50, S.ink, S.muted, S.primary)
    last = made['lines'][-1]
    annotate(ctx, last[3], 'The new bridge opens', (110, 64), S.primary, made)
    annotate(ctx, made['lines'][4][4], 'Elm loses its ferry', (-110, 40), S.ink, made)
    C.line(ctx, [(1200, 356), (1200, 960)], C.alpha(S.muted, .5), 1.5)
    C.text(ctx, 'VISITS TO THE COUNTER', 1250, 384, 22, S.ink, 'mono', 'l')
    editorial_bars(ctx, (1250, 410, 560, 190), VISITS[::-1], 1500000, 1, S.ink, S.muted, S.primary, 'made-up figures')
    C.text(ctx, 'COUNTERS OPEN', 1250, 716, 22, S.ink, 'mono', 'l')
    pictogram_rows(ctx, (1250, 740, 560, 170), (('Linden', 26), ('Dogwood', 19), ('Hazel', 7)), 4, _parcel, S.primary, S.ink, 25)
    C.text(ctx, '1 parcel = 4 counters', 1250, 948, 21, S.ink, 'text-medium', 'l')


if __name__ == '__main__':
    import argparse
    from . import style, styles
    ap = argparse.ArgumentParser(description='the review page of the newspaper charts: labels, callouts, bars, pictograms')
    ap.add_argument('png')
    a = ap.parse_args()
    style.load(styles.brand_of('editorial-chart'))
    sf = cairo.ImageSurface(cairo.FORMAT_RGB24, C.W, C.H)
    _news_page(cairo.Context(sf))
    print(styles._save(sf, a.png))
