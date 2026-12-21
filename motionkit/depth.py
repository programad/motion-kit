"""Depth: layers that move at their own speed under the camera, haze toward the sky, soft focus off the subject.

The rule (docs/RULES.md, Layout): a shot that wants depth has at least four layers, back to front:

    far      p about 0.2   sky gradient, light pool, far hills or skyline, hazed nearly to the sky colour, blurred
    mid      p about 0.5   hills, trees, buildings in two or three haze steps
    subject  p = 1         crisp, full contrast: the only plane that is
    near     p about 1.4   framing shapes that cross a screen edge, darker and blurred

    depth.sky(ctx, 'soft', 'bg')                                   # the whole screen, ignores the camera
    with depth.layer(ctx, 0.2):
        depth.blurred(ctx, 3, lambda c: depth.hills(c, 640, 60, depth.haze('secondary', 'soft', 0.7), seed=1))
    with depth.layer(ctx, 0.5):
        depth.hills(ctx, 760, 90, depth.haze('secondary', 'soft', 0.35), seed=2)
    ...the subject, drawn as usual (p = 1)...
    with depth.layer(ctx, 1.4):
        depth.framers(ctx, t, 'ink')

Parallax needs a camera that moves (camera.Camera keys): a far layer then slides a fifth as much as the subject.
Shapes stay flat; only whole layers are blurred, and a blur costs time on every frame, so blur the far and near
layers only, inside the box they occupy when you can.
"""
import math
from contextlib import contextmanager
import numpy as np
import cairo
from . import core as C
from . import style


def _col(c):
    return style.CURRENT.col(c)


@contextmanager
def layer(ctx, p):
    """draw inside at depth p: the camera moves this layer p times as much as the subject (needs the film's CAM)"""
    cam, zoom = C.CAMERA, C.ZOOM
    ctx.save()
    if cam is not None and p != 1.0:
        ctx.set_matrix(cairo.Matrix(C.RS, 0, 0, C.RS, 0, 0))
        cam.apply(ctx, C.T, p)
        m = ctx.get_matrix()
        C.ZOOM = max(1e-6, abs(m.xx * m.yy - m.xy * m.yx) ** 0.5) / C.RS        # this layer's own enlargement
    try:
        yield
    finally:
        C.ZOOM = zoom
        ctx.restore()


def haze(col, sky='bg', k=0.5):
    """a colour pushed back into the distance: mixed toward the sky colour by k (0 = near, 0.8 = far away)"""
    return C.mixc(_col(col), _col(sky), k)


def steps(col, sky='bg', n=3, far=0.75, near=0.2):
    """n colours from far (most hazed) to near (least), for hills or buildings in rows"""
    return [haze(col, sky, far + (near - far) * i / max(1, n - 1)) for i in range(n)]


def sky(ctx, top='soft', bottom='bg', pool=None, pool_r=700, pool_a=0.35):
    """the whole screen as a vertical gradient between two brand colours (it ignores the camera, so no edge ever
    shows), with an optional soft pool of light (x, y) behind the subject"""
    a, b = _col(top), _col(bottom)
    with C.bleed():
        ctx.save(); ctx.identity_matrix(); ctx.scale(C.RS, C.RS)
        ctx.set_source(C.lgrad(0, 0, 0, C.H, [(0, a), (1, b)])); ctx.paint()
        if pool:
            x, y = pool
            c = C.shade(b, 0.5)
            g = cairo.RadialGradient(x, y, 0, x, y, pool_r)
            g.add_color_stop_rgba(0, c[0], c[1], c[2], pool_a)
            g.add_color_stop_rgba(1, c[0], c[1], c[2], 0)
            ctx.set_source(g); ctx.paint()
        ctx.restore()


def hills(ctx, y, amp, col, seed=1, width=None, waves=3.0):
    """a rolling ridge from far left to far right (wider than the screen, for parallax) filled down past the bottom"""
    r = C.rnd(seed * 97 + 1)
    w = width or C.W * 2.2
    x0 = C.W / 2 - w / 2
    ph = [r.uniform(0, C.TAU) for _ in range(3)]
    n = 90
    pts = [(x0 + w * i / n, y - amp * (0.6 * math.sin(waves * C.TAU * i / n + ph[0]) + 0.3 * math.sin(2.3 * waves * C.TAU * i / n + ph[1])
                                        + 0.1 * math.sin(5.1 * waves * C.TAU * i / n + ph[2]))) for i in range(n + 1)]
    with C.bleed():
        ctx.new_path(); ctx.move_to(x0, C.H * 3)
        for p in pts:
            ctx.line_to(*p)
        ctx.line_to(x0 + w, C.H * 3); ctx.close_path()
        C.fill(ctx, col if isinstance(col, tuple) else _col(col))


def skyline(ctx, y, col, seed=1, width=None, h=(80, 300), bw=(60, 160), windows=None, t=0.0):
    """a row of flat buildings standing on y, wider than the screen; windows = a colour name lights some of them"""
    r = C.rnd(seed * 89 + 3)
    w = width or C.W * 2.2
    x = C.W / 2 - w / 2
    c = col if isinstance(col, tuple) else _col(col)
    lit = []
    with C.bleed():
        while x < C.W / 2 + w / 2:
            bwid, bh = r.uniform(*bw), r.uniform(*h)
            C.rect(ctx, x, y - bh, bwid - 6, bh + C.H, c)
            if windows:
                for wy in range(int(y - bh + 24), int(y - 20), 38):
                    for wx in range(int(x + 14), int(x + bwid - 26), 30):
                        if r.random() < 0.3:
                            lit.append((wx, wy))
            x += bwid
        if windows:
            wc = _col(windows)
            for i, (wx, wy) in enumerate(lit):
                k = 0.55 + 0.45 * C.smooth(0.5 + 2 * math.sin(t / (2.5 + i % 7 * 0.6) + i))
                C.rect(ctx, wx, wy, 12, 18, C.alpha(wc, k))


def framers(ctx, t, col='ink', side='both', seed=1, size=1.0, darker=0.0):
    """big leaf shapes that reach in from the bottom corners, swaying slowly: a near layer that frames the subject
    (draw it under layer(ctx, 1.4) and blurred(...))"""
    r = C.rnd(seed * 61 + 5)
    c = col if isinstance(col, tuple) else _col(col)
    c = C.shade(c, -darker) if darker else c
    sides = ('left', 'right') if side == 'both' else (side,)
    with C.bleed():
        for sd in sides:
            bx = -40 if sd == 'left' else C.W + 40
            d = 1 if sd == 'left' else -1
            for i in range(4):
                ang = -math.pi / 2 + d * (0.35 + 0.28 * i) + 0.05 * C.noise1(t * 0.35 + i, seed)
                L = r.uniform(380, 560) * size
                Wd = L * 0.22
                with C.at(ctx, bx, C.H + 60, rot=ang + math.pi / 2):
                    ctx.new_path(); ctx.move_to(0, 0)
                    ctx.curve_to(Wd, -L * 0.3, Wd, -L * 0.7, 0, -L)
                    ctx.curve_to(-Wd, -L * 0.7, -Wd, -L * 0.3, 0, 0)
                    C.fill(ctx, C.shade(c, r.uniform(-0.1, 0.1)))


def _box_blur(a, r, axis):
    if r < 1:
        return a
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float32)
    n = a.shape[axis]
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return (hi - lo) / (2 * r + 1)


def blur_array(a, sigma):
    """a Gaussian-like blur of an (h, w, 4) float array: three box blurs each way"""
    r = max(0, int(round(math.sqrt(12 * sigma * sigma / 3 + 1) - 1) // 2))
    for _ in range(3):
        a = _box_blur(_box_blur(a, r, 0), r, 1)
    return a


def blurred(ctx, sigma, draw, box=None):
    """draw(c) out of focus (draw takes the context to draw on: lambda c: depth.hills(c, ...)): drawn on its own
    sheet, blurred by sigma screen px (at full size), then laid on the frame. A strong blur is done on a smaller sheet
    and scaled up, which looks the same and costs a fraction. box = (x, y, w, h) on the screen limits the work."""
    m = ctx.get_matrix()
    s = C.RS
    W, H = int(C.W * s), int(C.H * s)
    if box is not None:
        bx, by, bw, bh = box
        pad = 3 * sigma
        x0, y0 = max(0, int((bx - pad) * s)), max(0, int((by - pad) * s))
        x1, y1 = min(W, int((bx + bw + pad) * s)), min(H, int((by + bh + pad) * s))
    else:
        x0, y0, x1, y1 = 0, 0, W, H
    if x1 <= x0 or y1 <= y0:
        return
    sig = sigma * s
    f = max(1.0, sig / 2.5)                         # downsample so that the blur is about 2.5 px on the small sheet
    w, h = max(1, int(math.ceil((x1 - x0) / f))), max(1, int(math.ceil((y1 - y0) / f)))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c2 = cairo.Context(surf)
    c2.scale(1 / f, 1 / f)
    c2.translate(-x0, -y0)
    c2.transform(m)
    with C.bleed():                     # a blurred layer is background or framing: it may cross the edge
        draw(c2)
    surf.flush()
    arr = np.ndarray((h, w, 4), np.uint8, surf.get_data()).astype(np.float32)
    arr = blur_array(arr, sig / f)
    out = cairo.ImageSurface.create_for_data(bytearray(np.clip(arr, 0, 255).astype(np.uint8).tobytes()), cairo.FORMAT_ARGB32, w, h)
    ctx.save(); ctx.identity_matrix(); ctx.translate(x0, y0); ctx.scale(f, f)
    pat = cairo.SurfacePattern(out); pat.set_filter(cairo.FILTER_BILINEAR); pat.set_extend(cairo.EXTEND_PAD)
    ctx.rectangle(0, 0, w, h); ctx.clip()
    ctx.set_source(pat); ctx.paint(); ctx.restore()
