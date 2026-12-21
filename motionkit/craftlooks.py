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


def paper_layer(ctx, path, color, gap=12, torn=False, seed=1, holes=False):
    """Paint an irregular cut-card silhouette, lifted soft shadow, lit core edge and stable seeded fibres."""
    if gap < 0:
        raise ValueError('paper gap must not be negative')
    ctx.save()
    if holes:
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
    # A white core under the visible card stays brighter on top.
    ctx.save()
    ctx.translate(1, gap * .55)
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
    edge = cairo.LinearGradient(x0, y0, x1, y1)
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
    digits = max(C.text_w(f'{value:g}', size) for _, value in rows) + 14
    label = max(C.text_w(name, size) for name, _ in rows) + 20
    max_icons = max(1, math.ceil(max(value for _, value in rows)/unit))
    step = min(line*.74, (w-label-digits)/max_icons)
    if step <= 0 or max_icons > 240:
        raise ValueError('pictogram does not fit; use a larger unit or a wider box')
    for i, (name, value) in enumerate(rows):
        yy = y+i*line + line*.12
        C.text(ctx, name, x, yy+line*.49, size, ink, align='l')
        C.text(ctx, f'{value:g}', x+w, yy+line*.49, size, ink, align='r')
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


def annotate(ctx, point, text, offset, color):
    """Set an editorial callout on a short two-segment leader anchored to a real data point."""
    x, y = point
    dx, dy = offset
    side = 1 if dx >= 0 else -1
    C.line(ctx, [(x,y),(x+dx*.48,y+dy),(x+dx,y+dy)], color, 2)
    C.text(ctx, text, x+dx+12*side, y+dy+7, 23, color, align='l' if side > 0 else 'r')


def editorial_bars(ctx, box, rows, maximum, k, ink, quiet, highlight, source):
    """Set numeral values beside a fixed-scale bar comparison with a required source."""
    rows = tuple(rows)
    if (not rows or not isinstance(source, str) or not source.strip() or not math.isfinite(maximum)
            or maximum <= 0 or any(not math.isfinite(v) or not 0 <= v <= maximum for _, v in rows)):
        raise ValueError('bars require a source, a positive scale and finite values within that scale')
    from .data import hbars
    hbars(ctx, box, [v for _, v in rows], C.clamp(k), labels=[n for n, _ in rows],
          cols=(quiet, highlight), lead=len(rows)-1, text_col=ink, track=quiet,
          vmax=maximum, show_values=True)
    x, y, _, h = box
    C.text(ctx, 'SOURCE: '+source, x, y+h+45, 21, ink, 'mono', align='l')


def editorial_chart(ctx, box, series, source, k, max_value, ink, quiet, highlight):
    """Draw a factual comparison with a source, direct series labels and the highlighted line revealed last."""
    series = tuple((str(name), tuple(values)) for name, values in series)
    if (not isinstance(source, str) or not source.strip() or not series or not math.isfinite(max_value)
            or max_value <= 0 or any(len(v) < 2 or any(not math.isfinite(p) or not 0 <= p <= max_value
                                                       for p in v) for _, v in series)):
        raise ValueError('valid nonnegative series, chart maximum and a source are required')
    x, y, w, h = box
    gutter = max(C.text_w(name, 24) for name, _ in series) + 100
    if w <= gutter or h < 34 * len(series):
        raise ValueError('not enough room for direct labels')
    cw = w-gutter
    for f in (0, .25, .5, .75, 1):
        yy = y+h*(1-f)
        C.line(ctx, [(x, yy), (x+cw, yy)], C.alpha(quiet, .65), 1)
        C.text(ctx, f'{max_value*f:g}', x-10, yy+7, 18, ink, align='r')
    endpoints = []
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
        # Every label has its place from the start: the last one fades in as its line arrives and moves none of the others.
        endpoints.append((pts[-1][1], name, values[-1], col, C.smooth(C.lin(progress, .88, 1))))
    ordered = sorted(endpoints, key=lambda e: e[0])
    last = y-34
    for i, (yy, name, value, col, shown) in enumerate(ordered):
        label = min(y+h-34*(len(ordered)-1-i), max(last+34, yy))
        if shown > .004:
            C.line(ctx, [(x+cw+6, yy), (x+cw+26, label)], C.alpha(col, shown), 1.5)
            C.text(ctx, f'{name} {value:g}', x+cw+34, label+8, 24, C.alpha(ink, shown), align='l')
        last = label
    C.text(ctx, 'SOURCE: '+source, x, y+h+58, 21, ink, 'mono', align='l')
