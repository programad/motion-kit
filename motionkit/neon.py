"""The synthwave-80s drawing manner: neon strokes, chrome type, a perspective grid floor, a striped sunset sun,
wireframe mountains and palm silhouettes. Flat fills; the light comes from glowing lines, and `fx.glow` with
`fx.scanlines` in `post()` finish it.

    from motionkit import neon
    neon.sky(ctx, t, dial)                          # night to sunset, redder as dial rises
    neon.sun(ctx, C.W / 2, 560, 300, t)             # the striped sun sitting on the horizon
    neon.mountains(ctx, 600, t, seed=2)             # a dark range with a neon rim
    neon.grid(ctx, 600, t, speed=1.0)               # the floor running toward the camera
    neon.line(ctx, lambda: C.poly(ctx, pts), 'primary', 6)   # a neon tube
    neon.chrome(ctx, 'TITLE', C.W / 2, 500, 160)    # chrome lettering with a neon edge

Colours come from the brand by name (sky, night, sunset, primary, secondary, accent, chrome); a name the brand does
not have is mixed from its own colours, like scene tones.
"""
import math
import cairo
from . import core as C
from . import style


def _c(name):
    """a brand colour by name, or a colour tuple as it is"""
    if not isinstance(name, str):
        return name
    s = style.CURRENT
    if name in s.colors:
        return s.colors[name]
    fall = {'sky': lambda: C.mixc(s.bg, s.soft, 0.45), 'night': lambda: C.mixc(s.bg, s.soft, 0.18),
            'sunset': lambda: C.mixc(s.primary, s.accent, 0.5), 'chrome': lambda: C.mixc(s.paper, s.secondary, 0.12),
            'alarm': lambda: C.hexc('FF3355'), 'ok': lambda: C.hexc('3DFFA2')}
    return fall[name]() if name in fall else s.col(name)


def _f(fname):
    """a font role, or 'display' when the brand does not register that role (a neon title in a plain brand)"""
    return fname if fname in C.FONTS else 'display'


def line(ctx, path_fn, col='primary', w=6.0, glow=3.2, core=0.55, a=1.0):
    """a neon tube along path_fn(): a wide soft halo of the colour, the colour, and a pale hot core"""
    c = _c(col)
    if a <= 0.01:
        return
    for k, aa in ((glow * 2.2, 0.10), (glow * 1.4, 0.16), (glow * 0.8, 0.28)):
        ctx.new_path(); path_fn(); C.stroke(ctx, C.alpha(c, aa * a), w * (1 + k))
    ctx.new_path(); path_fn(); C.stroke(ctx, C.alpha(c, a), w)
    ctx.new_path(); path_fn(); C.stroke(ctx, C.alpha(C.mixc(c, (1, 1, 1, 1), 0.65), a), w * core)


def halo(ctx, x, y, r, col='primary', a=0.5):
    """a soft round light: the glow around a sun, a lamp, a screen"""
    if a <= 0.01:
        return
    c = _c(col)
    g = cairo.RadialGradient(x, y, 1, x, y, r)
    g.add_color_stop_rgba(0, c[0], c[1], c[2], a)
    g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
    ctx.save(); ctx.set_source(g)
    with C.bleed():
        ctx.rectangle(x - r, y - r, 2 * r, 2 * r); ctx.fill()
    ctx.restore()


def sky(ctx, t, dial=0.0, horizon=None, stars=True, seed=4):
    """the whole sky: deep night at the top to a warm band at the horizon; dial 0..1 turns it toward a red alarm sky"""
    hz = C.H * 0.56 if horizon is None else horizon
    top = C.mixc(_c('bg'), _c('alarm'), 0.25 * dial)
    mid = C.mixc(_c('sky'), _c('alarm'), 0.55 * dial)
    low = C.mixc(_c('primary'), _c('sunset'), 0.35 + 0.5 * dial)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); C.src(ctx, top); ctx.paint(); ctx.restore()
        g = cairo.LinearGradient(0, -300, 0, hz)
        for p, c in ((0.0, top), (0.55, mid), (1.0, low)):
            g.add_color_stop_rgba(p, *c[:3], 1)
        ctx.save(); ctx.set_source(g); ctx.rectangle(-600, -400, C.W + 1200, hz + 402); ctx.fill(); ctx.restore()
    if stars:
        r = C.rnd(seed)
        for i in range(70):
            x, y = r.uniform(-200, C.W + 200), r.uniform(-120, hz * 0.62)
            tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * r.uniform(1.2, 3.1) + r.uniform(0, 6.3)))
            C.circle(ctx, x, y, r.uniform(1.2, 3.2), C.alpha(_c('paper'), 0.75 * tw * (1 - 0.6 * dial)))


def sun(ctx, x, y, r, t=0.0, dial=0.0, cuts=7, rise=0.0, halo_a=0.45, gap=None):
    """the striped synthwave sun centred on (x, y); its lower half is cut by bands that slide slowly upward.
    dial 0..1 swells it and reddens it; rise moves it up by r * rise; gap = the colour seen through the bands
    (by default the sky's low colour, as neon.sky paints it)"""
    y = y - r * rise
    rr = r * (1 + 0.25 * dial)
    top = C.mixc(_c('accent'), _c('sunset'), 0.4 * dial)
    bot = C.mixc(_c('primary'), _c('alarm'), 0.6 * dial)
    halo(ctx, x, y, rr * 2.1, C.mixc(_c('primary'), _c('sunset'), 0.5), halo_a)

    def cut_path():
        ctx.arc(x, y, rr, 0, C.TAU)
    ctx.save()
    ctx.new_path(); cut_path(); ctx.clip()
    g = cairo.LinearGradient(0, y - rr, 0, y + rr)
    g.add_color_stop_rgba(0, *top[:3], 1); g.add_color_stop_rgba(1, *bot[:3], 1)
    ctx.set_source(g)
    ctx.rectangle(x - rr, y - rr, 2 * rr, 2 * rr); ctx.fill()
    ctx.restore()
    # the bands: stripes of the sky colour that slide up and thin out toward the middle
    sun_gaps(ctx, x, y, r, t, gap if gap is not None else C.mixc(_c('primary'), _c('sunset'), 0.35 + 0.5 * dial),
             dial, cuts)


def sun_gaps(ctx, x, y, r, t, col, dial=0.0, cuts=7):
    """paint the sun's band gaps with the sky colour (when the sun sits over a picture, not over the bare canvas)"""
    rr = r * (1 + 0.25 * dial)
    span = rr * 1.05
    ph = (t * 0.12) % 1.0
    with C.clip(ctx, lambda: ctx.arc(x, y, rr, 0, C.TAU)):
        for i in range(-1, cuts + 1):          # a new band rises from under the sun's edge, never appears on it
            k = (i + ph) / cuts
            yy = y + rr - k * span
            if yy < y - rr * 0.05:
                continue
            gap = rr * 0.11 * (1 - k) ** 1.2
            if gap > 0.5:
                C.rect(ctx, x - rr - 2, yy - gap / 2, 2 * rr + 4, gap, col)


def mountains(ctx, y, t=0.0, seed=2, col='night', rim='primary', amp=220, width=None, drift=6.0, wire=True):
    """a range of sharp peaks standing on y with a neon rim along the ridge and faint wireframe lines down the slopes"""
    r = C.rnd(seed)
    W = width or C.W + 800
    x0 = -400 - t * drift                    # the range goes on to the right as it drifts: it never jumps back
    pts = [(x0, y)]
    x = x0
    while x < W:
        x += r.uniform(90, 200)
        pts.append((x, y - r.uniform(0.25, 1.0) * amp))
        x += r.uniform(90, 200)
        pts.append((x, y - r.uniform(0.0, 0.3) * amp))
    pts.append((pts[-1][0], y))
    with C.bleed():
        C.poly(ctx, pts); C.fill(ctx, _c(col))
        if wire:
            for (ax, ay), (bx, by) in zip(pts[1:-1], pts[2:-1]):
                if ay < by:            # a peak: lines from it down to the foot
                    for k in (0.33, 0.66):
                        ctx.new_path(); ctx.move_to(ax, ay); ctx.line_to(ax + (bx - ax) * k * 2.2, y)
                        C.stroke(ctx, C.alpha(_c(rim), 0.18), 2)
        line(ctx, lambda: [ctx.move_to(*pts[1])] + [ctx.line_to(px, py) for px, py in pts[2:-1]], rim, 3, glow=2.2)


def grid(ctx, horizon, t=0.0, speed=1.0, col='primary', floor='ink', vx=None, rows=14, cols=26, fade=True, a=1.0,
         end=None):
    """the perspective floor from the horizon down past the bottom of the picture. Its rows run toward the camera:
    `speed` rows a second (0 stops it). vx = the vanishing point's x. end: a row depth 0..1 where the floor stops
    (the edge of the world; the void shows beyond)"""
    vx = C.W / 2 if vx is None else vx
    c = _c(col)
    bottom = C.H + 400
    with C.bleed():
        C.rect(ctx, -600, horizon, C.W + 1200, bottom - horizon + 400, _c(floor))
        # a glow band on the horizon
        g = cairo.LinearGradient(0, horizon, 0, horizon + 120)
        g.add_color_stop_rgba(0, *c[:3], 0.45 * a); g.add_color_stop_rgba(1, *c[:3], 0)
        ctx.save(); ctx.set_source(g); ctx.rectangle(-600, horizon, C.W + 1200, 120); ctx.fill(); ctx.restore()
        # rows: depth z from far (1) to near; screen y = horizon + f / z
        f = (C.H - horizon) * 0.9
        ph = (t * speed) % 1.0
        for i in range(rows * 3):
            z = (i + 1 - ph) * 0.35
            if z <= 0.05:
                continue
            yy = horizon + f / (z * 2.2)
            if yy > bottom:
                continue
            k = min(1.0, (yy - horizon) / 260) if fade else 1.0
            if end is not None:                 # a row comes over the edge of the world by degrees
                k *= C.clamp(((yy - horizon) / (bottom - horizon) - (1 - end)) / 0.03)
                if k <= 0:
                    continue
            w = 1.2 + 4 * (yy - horizon) / (C.H - horizon)
            line(ctx, lambda yy=yy: (ctx.move_to(-600, yy), ctx.line_to(C.W + 600, yy)), c, w, glow=1.1, a=a * k * 0.85)
        # columns: from the vanishing point out
        for j in range(-cols, cols + 1):
            xb = vx + j * (C.W / cols) * 3.2
            y0 = horizon
            if end is not None:
                y0 = horizon + (bottom - horizon) * (1 - end)
            x0 = vx + (xb - vx) * (y0 - horizon) / (bottom - horizon)
            line(ctx, lambda x0=x0, y0=y0, xb=xb: (ctx.move_to(x0, y0), ctx.line_to(xb, bottom)), c, 2.2, glow=1.0,
                 a=a * 0.75)


def road(ctx, horizon, t=0.0, speed=1.0, vx=None, width=900, col='secondary', dash='accent', top=None):
    """a road on the grid: a dark band to the vanishing point, neon edges and centre dashes rushing at `speed`"""
    vx = C.W / 2 if vx is None else vx
    bottom = C.H + 400
    y0 = horizon if top is None else top
    def at(yy):
        k = (yy - horizon) / (bottom - horizon)
        return k * width * 1.6
    hw0, hw1 = at(y0), at(bottom)
    with C.bleed():
        C.poly(ctx, [(vx - hw0, y0), (vx + hw0, y0), (vx + hw1, bottom), (vx - hw1, bottom)])
        C.fill(ctx, C.alpha(_c('ink'), 0.92))
        for s in (-1, 1):
            line(ctx, lambda s=s: (ctx.move_to(vx + s * hw0, y0), ctx.line_to(vx + s * hw1, bottom)), col, 4, glow=2.0)
        f = (C.H - horizon) * 0.9
        ph = (t * speed * 1.6) % 1.0
        for i in range(30):
            za, zb = (i + 1 - ph) * 0.5, (i + 1.45 - ph) * 0.5
            if za <= 0.05:
                continue
            ya, yb = horizon + f / (za * 2.2), horizon + f / (zb * 2.2)
            if ya <= y0 or yb > bottom:
                continue
            yb = max(yb, y0)                    # a dash comes over the road's far end little by little
            wa, wb = at(ya) * 0.025 + 1, at(yb) * 0.025 + 1
            C.poly(ctx, [(vx - wa, ya), (vx + wa, ya), (vx + wb, yb), (vx - wb, yb)])
            C.fill(ctx, _c(dash))


def palm(ctx, x, y, h, col='ink', rim=None, lean=0.0, t=0.0, seed=1):
    """a palm-tree silhouette standing on (x, y), h px tall; fronds sway a little in the wind"""
    r = C.rnd(seed)
    c = _c(col)
    tx, ty = x + lean * h * 0.35, y - h
    def trunk():
        ctx.move_to(x - h * 0.035, y); ctx.curve_to(x - h * 0.02, y - h * 0.5, tx - h * 0.03, ty + h * 0.3, tx - h * 0.015, ty)
        ctx.line_to(tx + h * 0.015, ty); ctx.curve_to(tx + h * 0.01, ty + h * 0.3, x + h * 0.03, y - h * 0.5, x + h * 0.035, y)
        ctx.close_path()
    ctx.new_path(); trunk(); C.fill(ctx, c)
    for i in range(7):
        a = -math.pi / 2 + (i - 3) * 0.48 + 0.05 * math.sin(t * 1.3 + i + seed)
        L = h * r.uniform(0.38, 0.5)
        ex, ey = tx + math.cos(a) * L, ty + math.sin(a) * L * 0.6 + L * 0.35
        mx, my = tx + math.cos(a) * L * 0.5, ty + math.sin(a) * L * 0.45 - L * 0.05
        ctx.new_path(); ctx.move_to(tx, ty)
        ctx.curve_to(mx, my - L * 0.12, ex, ey - L * 0.05, ex, ey)
        ctx.curve_to(ex - math.cos(a) * L * 0.1, ey + L * 0.05, mx, my + L * 0.1, tx, ty + h * 0.01)
        C.fill(ctx, c)
        if rim:
            line(ctx, lambda mx=mx, my=my, ex=ex, ey=ey: (ctx.move_to(tx, ty), ctx.curve_to(mx, my - L * 0.12, ex, ey - L * 0.05, ex, ey)),
                 rim, 1.6, glow=1.2, a=0.6)


def chrome(ctx, s, x, y, size, fname='title', align='c', edge='primary', track=0.04, tilt=0.0, shine=0.0):
    """chrome lettering: a cold sky gradient above a hard horizon line, a warm one below, and a neon edge.
    size = cap height, y = baseline; shine 0..1 runs a bright glint across it"""
    fname = _f(fname)
    ctx.save()
    if tilt:
        ctx.translate(x, y); ctx.transform(cairo.Matrix(1, 0, -tilt, 1, 0, 0)); ctx.translate(-x, -y)
    path = lambda: C.text_path(ctx, s, x, y, size, fname, align, track)
    line(ctx, path, edge, size * 0.07, glow=2.0, core=0.3)
    ctx.new_path(); path()
    top, hz = y - size * 1.02, y - size * 0.45
    g = cairo.LinearGradient(0, top, 0, y + size * 0.05)
    ch, sk = _c('chrome'), C.mixc(_c('secondary'), _c('soft'), 0.35)
    warm, deep = _c('accent'), C.mixc(_c('primary'), _c('ink'), 0.25)
    g.add_color_stop_rgba(0.0, *ch[:3], 1)
    g.add_color_stop_rgba(0.52, *sk[:3], 1)
    g.add_color_stop_rgba(0.53, *C.mixc(_c('ink'), _c('soft'), 0.3)[:3], 1)
    g.add_color_stop_rgba(0.62, *deep[:3], 1)
    g.add_color_stop_rgba(1.0, *warm[:3], 1)
    ctx.set_source(g); ctx.fill_preserve()
    if shine > 0:
        w = C.text_w(s, size, fname, track)
        x0 = (x - w / 2 if align == 'c' else x if align == 'l' else x - w) + (w + 400) * shine - 200
        g2 = cairo.LinearGradient(x0 - 120, 0, x0 + 120, 0)
        g2.add_color_stop_rgba(0, 1, 1, 1, 0); g2.add_color_stop_rgba(0.5, 1, 1, 1, 0.85); g2.add_color_stop_rgba(1, 1, 1, 1, 0)
        ctx.set_source(g2); ctx.fill_preserve()
    ctx.new_path()
    ctx.restore()
    w = C.text_w(s, size, fname, track)
    x0 = x - w / 2 if align == 'c' else x if align == 'l' else x - w
    C.log_box(ctx, x0, y - size, w, size * 1.05, s, words=True)


def tube_text(ctx, s, x, y, size, col='secondary', fname='neon', align='c', a=1.0, flicker=0.0, t=0.0):
    """words written in neon tubes (Monoton or any font): a halo and a hot core; flicker 0..1 makes it buzz"""
    fname = _f(fname)
    k = a
    if flicker > 0:
        n = C.noise1(t * 9.0, seed=len(s))
        k *= 1 - flicker * 0.7 * C.smooth(C.lin(n, 0.45, 0.8))      # it sags and comes back over a few frames
    path = lambda: C.text_path(ctx, s, x, y, size, fname, align)
    line(ctx, path, col, max(1.5, size * 0.03), glow=2.6, core=0.5, a=k)
    w = C.text_w(s, size, fname)
    x0 = x - w / 2 if align == 'c' else x if align == 'l' else x - w
    C.log_box(ctx, x0, y - size, w, size * 1.05, s, words=True)


def scan_reveal(ctx, draw, k, x, y, w, h, col='secondary'):
    """draw() appears from the top down, like a picture beaming in, with a bright line where it has reached; k 0..1"""
    if k <= 0:
        return
    if k >= 1:
        draw(); return
    yy = y + h * k
    with C.bleed():                     # words cut by the moving edge are the effect, not a spill: checked once whole
        with C.clip(ctx, lambda: ctx.rectangle(x - 4000, y - 4000, w + 8000, yy - y + 4000)):
            draw()
    line(ctx, lambda: (ctx.move_to(x, yy), ctx.line_to(x + w, yy)), col, 4, glow=3.0,
         a=C.smooth(C.clamp(min(k, 1 - k) / 0.08)))


def cases():
    """[(name, draw(ctx, t))] of what moves in this look, played on its own"""
    W, H = C.W, C.H
    hz = H * 0.55
    k = lambda t: C.smooth(C.lin(t, 1.0, 2.0))
    return [('the sun as a new band comes', lambda ctx, t: sun(ctx, W / 2, H * 0.5, H * 0.36, t + 6.8, halo_a=0, gap=(0, 0, 0, 1))),
            ('the edge of the world', lambda ctx, t: grid(ctx, hz, t, 0.6, floor=(0, 0, 0, 0), end=0.8, fade=False)),
            ('road', lambda ctx, t: road(ctx, hz, t, 0.6, top=hz + H * 0.12)),
            ('tube_text', lambda ctx, t: tube_text(ctx, 'AÇÃO', W / 2, H * 0.55, H * 0.2, flicker=1.0, t=t)),
            ('scan_reveal', lambda ctx, t: scan_reveal(ctx, lambda: None, k(t), W * 0.2, H * 0.2, W * 0.6, H * 0.6))]


def check(verbose=True):
    """the bands of the sun, the rows of the floor, the dashes of the road and the buzz of a tube all come and go by degrees. Returns the problems, as lines"""
    from . import steady
    return steady.check_cases('neon', cases(), verbose=verbose)


if __name__ == '__main__':
    import os, sys
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    sys.exit(1 if check() else 0)
