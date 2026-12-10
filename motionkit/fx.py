"""Frame effects, applied in numpy to the finished picture (a film's optional `post(frame, t)`).

A frame is a uint8 array of shape (H, W, 4) in cairo's BGRA order. Keep effects light: they are the last 5 % of a look.
"""
import numpy as np
import cairo

_noise = {}

def grain(fr, t, amount=0.02, fps=12, size=2):
    """film grain: a little brightness noise. amount 0.01 (barely) to 0.05 (strong).
    Grain is what a video encoder likes least, so it is kept cheap: `size` px wide grains that change `fps` times
    a second (fine grain that changes on every frame can make a file ten times larger for no visible gain)."""
    if amount <= 0:
        return fr
    h, w = fr.shape[:2]
    g = max(1, int(round(size * h / 1080)))
    key = (h, w, g)
    if key not in _noise:           # eight noise fields, reused in turn: much faster than new noise for every frame
        rng = np.random.default_rng(11)
        hh, ww = -(-h // g), -(-w // g)
        _noise[key] = [np.repeat(np.repeat(rng.normal(0, 1, (hh, ww, 1)).astype(np.float32), g, 0), g, 1)[:h, :w] for _ in range(8)]
    n = _noise[key][int(t * fps) % 8]
    out = fr.astype(np.float32)
    out[..., :3] += n * (amount * 255)
    return np.clip(out, 0, 255).astype(np.uint8)


_vig = {}

def vignette(fr, strength=0.18):
    """darken the corners a little"""
    h, w = fr.shape[:2]
    if (h, w) not in _vig:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        d = ((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2) * 2
        _vig[(h, w)] = d[..., None]
    out = fr.astype(np.float32)
    out[..., :3] *= 1 - strength * _vig[(h, w)]
    return out.astype(np.uint8)


def flash(fr, k, color=(255, 255, 255)):
    """mix the frame toward a colour by k (0..1): a hit on a beat. Fade k out over at least a quarter second."""
    if k <= 0:
        return fr
    out = fr.astype(np.float32)
    out[..., 0] += (color[2] - out[..., 0]) * k
    out[..., 1] += (color[1] - out[..., 1]) * k
    out[..., 2] += (color[0] - out[..., 2]) * k
    return out.astype(np.uint8)


def rgb_split(fr, px):
    """shift red and blue apart by px pixels: a glitch for one hit, not a look for a whole film"""
    px = int(round(px))
    if px == 0:
        return fr
    out = fr.copy()
    out[:, px:, 2] = fr[:, :-px, 2]
    out[:, :-px, 0] = fr[:, px:, 0]
    return out


def glitch_slices(fr, k, seed=0, bands=6, px=80, split=0.0):
    """horizontal bands of the picture shoved sideways, with an optional colour split per band: a glitch for one
    hit, not a look for a whole film. k = 0..1 strength (fade it out over the hit, like `flash`); px = the largest
    shove in px at 1080p; split = colour split per band as a share of its shove (0.15 is clear). The bands come from
    `seed` alone, so the same film renders the same pixels: give each hit its own seed, and step it a few times a
    second within the hit (seed = hit * 100 + int(dt * 12)) so the slices jump instead of sliding. A shoved band is
    filled with its own mirror image, so no bare edge ever shows."""
    if k <= 0 or bands <= 0:
        return fr
    h, w = fr.shape[:2]
    s = h / 1080
    rng = np.random.default_rng(seed)
    out = fr.copy()
    for _ in range(bands):
        bh = max(1, int(h * rng.uniform(0.01, 0.08)))
        y0 = int(rng.integers(0, max(1, h - bh)))
        dx = int(round(rng.choice((-1, 1)) * rng.uniform(0.3, 1.0) * px * s * k))
        dx = max(-(w - 2), min(w - 2, dx))
        if dx == 0:
            continue
        band = shift(fr[y0:y0 + bh], dx, 0)
        out[y0:y0 + bh] = rgb_split(band, abs(dx) * split)
    return out


_grids = {}

def tilt(fr, rx=0.0, ry=0.0, rz=0.0, fov=1.1):
    """turn the finished picture like a card in space (radians: rx nods, ry swings left and right, rz rolls) and
    look at it through a camera. Past its edges the picture goes on as its own mirror image, so no corner shows
    and nothing is cropped. Keep it small (0.05 is already a clear swing) and ease it in and out."""
    if abs(rx) < 1e-4 and abs(ry) < 1e-4 and abs(rz) < 1e-4:
        return fr
    h, w = fr.shape[:2]
    f = w / (2 * np.tan(fov / 2))
    cx, cy = w / 2, h / 2
    cxr, sxr, cyr, syr, czr, szr = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    R = np.array([[czr, -szr, 0], [szr, czr, 0], [0, 0, 1]]) @ np.array([[cyr, 0, syr], [0, 1, 0], [-syr, 0, cyr]]) \
        @ np.array([[1, 0, 0], [0, cxr, -sxr], [0, sxr, cxr]])
    K = np.array([[f, 0, cx], [0, f, cy], [0, 0, 1]])
    Hm = K @ np.column_stack([R[:, 0], R[:, 1], np.array([0, 0, f]) - R[:, 0] * cx - R[:, 1] * cy])
    Hi = np.linalg.inv(Hm / Hm[2, 2])
    if (h, w) not in _grids:
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        _grids[(h, w)] = (xs, ys)
    xs, ys = _grids[(h, w)]
    d = Hi[2, 0] * xs + Hi[2, 1] * ys + Hi[2, 2]
    ui = np.abs(np.floor((Hi[0, 0] * xs + Hi[0, 1] * ys + Hi[0, 2]) / d).astype(np.int32))
    vi = np.abs(np.floor((Hi[1, 0] * xs + Hi[1, 1] * ys + Hi[1, 2]) / d).astype(np.int32))
    ui = np.clip(np.where(ui >= w, 2 * (w - 1) - ui, ui), 0, w - 1)
    vi = np.clip(np.where(vi >= h, 2 * (h - 1) - vi, vi), 0, h - 1)
    return fr[vi, ui]


def shift(fr, dx, dy):
    """move the finished picture by dx, dy pixels; the strip that opens at the edge is filled with the picture's
    own mirror image. A shake done here (instead of with the camera) can never show a bare edge."""
    dx, dy = int(round(dx)), int(round(dy))
    if dx == 0 and dy == 0:
        return fr
    h, w = fr.shape[:2]
    px, py = abs(dx), abs(dy)
    big = np.pad(fr, ((py, py), (px, px), (0, 0)), mode='reflect')
    return big[py - dy:py - dy + h, px - dx:px - dx + w]


_paper = {}

def paper(fr, amount=0.12, seed=3):
    """the whole frame printed on one sheet of paper: a still tooth of fibres and blotches that type, fills and
    lines all share (multiplied in, fixed to the screen, so it does not crawl). amount 0.06 (faint) to 0.2 (rough)."""
    if amount <= 0:
        return fr
    h, w = fr.shape[:2]
    key = (h, w, seed)
    if key not in _paper:
        rng = np.random.default_rng(seed)
        def field(cell):
            gh, gw = max(2, h // cell + 2), max(2, w // cell + 2)
            g = rng.normal(0, 1, (gh, gw)).astype(np.float32)
            ys, xs = np.linspace(0, gh - 1.001, h), np.linspace(0, gw - 1.001, w)
            y0, x0 = ys.astype(int), xs.astype(int)
            fy, fx_ = (ys - y0)[:, None], (xs - x0)[None, :]
            fy, fx_ = fy * fy * (3 - 2 * fy), fx_ * fx_ * (3 - 2 * fx_)
            a, b = g[y0][:, x0], g[y0][:, x0 + 1]
            c, d = g[y0 + 1][:, x0], g[y0 + 1][:, x0 + 1]
            return (a + (b - a) * fx_) * (1 - fy) + (c + (d - c) * fx_) * fy
        s = max(1, h / 1080)
        blot = field(int(220 * s)) * 0.22 + field(int(40 * s)) * 0.18
        fib = rng.normal(0, 1, (h, w)).astype(np.float32)
        fib = (fib + np.roll(fib, 1, 1) + np.roll(fib, 2, 1) + np.roll(fib, -1, 1)) / 4      # short horizontal fibres
        tex = blot + fib * 0.6
        tex = (tex - tex.mean()) / (tex.std() + 1e-6)
        _paper[key] = tex[..., None]
    out = fr.astype(np.float32)
    out[..., :3] *= 1 + _paper[key] * amount * 0.5 - amount * 0.25
    return np.clip(out, 0, 255).astype(np.uint8)


def _upscale(small, h, w):
    """a small (h', w', 4) float array scaled smoothly up to (h, w, 4)"""
    sh, sw = small.shape[:2]
    src = cairo.ImageSurface.create_for_data(bytearray(np.clip(small, 0, 255).astype(np.uint8).tobytes()), cairo.FORMAT_ARGB32, sw, sh)
    dst = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    c = cairo.Context(dst)
    c.scale(w / sw, h / sh)
    p = cairo.SurfacePattern(src); p.set_filter(cairo.FILTER_BILINEAR); p.set_extend(cairo.EXTEND_PAD)
    c.set_source(p); c.paint(); dst.flush()
    return np.ndarray((h, w, 4), np.uint8, dst.get_data()).astype(np.float32)


def _small(fr, f):
    h, w = fr.shape[:2]
    hh, ww = h // f, w // f
    return fr[:hh * f, :ww * f].astype(np.float32).reshape(hh, f, ww, f, 4).mean(axis=(1, 3))


def glow(fr, threshold=0.75, strength=0.7, radius=24):
    """bloom: the brightest parts of the picture bleed soft light around them (neon, screens, sparks, the sun).
    threshold 0..1 of brightness that starts to glow; radius in px at 1080p. Strong on dark pictures, faint on light."""
    if strength <= 0:
        return fr
    h, w = fr.shape[:2]
    from .depth import blur_array
    k = h / 1080
    f = max(1, int(radius * k / 4))
    sm = _small(fr, f)
    lum = sm[..., :3].max(axis=2, keepdims=True) / 255
    bright = sm * np.clip((lum - threshold) / max(1e-3, 1 - threshold), 0, 1)
    bl = blur_array(bright, radius * k / f / 2) + blur_array(bright, radius * k / f) * 0.6
    up = _upscale(bl, h, w)
    out = fr.astype(np.float32)
    out[..., :3] = 255 - (255 - out[..., :3]) * (1 - np.clip(up[..., :3] * strength / 255, 0, 1))     # screen blend
    return np.clip(out, 0, 255).astype(np.uint8)


def scanlines(fr, t=0.0, strength=0.12, period=4, roll=0.0):
    """a screen's horizontal lines: every `period` px (at 1080p) a darker line; roll = px a second they drift down.
    A look for retro and screen shots (synthwave, a monitor), not for a whole film of type."""
    h = fr.shape[0]
    p = max(2.0, period * h / 1080)
    y = np.arange(h, dtype=np.float32) + roll * t * h / 1080
    m = 1 - strength * (0.5 + 0.5 * np.cos(2 * np.pi * y / p))
    out = fr.astype(np.float32)
    out[..., :3] *= m[:, None, None]
    return out.astype(np.uint8)


def _screen(cov, h, w, cell, angle, dx=0.0, dy=0.0):
    """a halftone of a coverage map (h, w) 0..1: round dots on a grid of `cell` px turned by `angle` radians"""
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    xs, ys = xs - dx, ys - dy
    ca, sa = np.cos(angle), np.sin(angle)
    u, v = (xs * ca + ys * sa) / cell, (-xs * sa + ys * ca) / cell
    fu, fv = u - np.floor(u) - 0.5, v - np.floor(v) - 0.5
    d = np.sqrt(fu * fu + fv * fv)                         # 0 at a dot's centre, ~0.707 at the cell's corner
    r = np.sqrt(np.clip(cov, 0, 1) / np.pi) * 1.27         # the dot radius for its share of ink (full = solid)
    edge = 1.2 / cell                                       # a soft edge of about one pixel
    return np.clip((r - d) / edge + 0.5, 0, 1)


def halftone(fr, cell=7, angle=0.785, ink=(0.11, 0.11, 0.12), paper=None):
    """the picture as one ink in dots on paper (newsprint, a comic). cell = dot spacing in px at 1080p"""
    h, w = fr.shape[:2]
    c = cell * h / 1080
    lum = (fr[..., 2] * 0.299 + fr[..., 1] * 0.587 + fr[..., 0] * 0.114).astype(np.float32) / 255
    dots = _screen(1 - lum, h, w, c, angle)
    pap = np.array(paper[:3] if paper else (0.96, 0.94, 0.89), np.float32)[::-1] * 255
    ik = np.array(ink[:3], np.float32)[::-1] * 255
    out = fr.copy()
    out[..., :3] = (pap * (1 - dots[..., None]) + ik * dots[..., None]).astype(np.uint8)
    return out


def riso(fr, inks, paper, t=0.0, cell=9, misreg=5.0, kick=0.0, grain_amt=0.04):
    """the picture printed as a risograph: up to three spot inks (colour tuples, e.g. S.primary) laid as halftones at
    different angles on paper, each a little off register. Each ink prints where the picture holds that ink's share
    of colour. kick (0..1) pushes the registration further apart for a moment: ease it in and out on a hit."""
    h, w = fr.shape[:2]
    s = h / 1080
    rgb = fr[..., 2::-1].astype(np.float32) / 255               # BGRA -> RGB
    inks = [np.array(i[:3], np.float32) for i in inks]
    P = np.array(paper[:3], np.float32)
    # how much of each ink a pixel needs: least squares on the "absorbed light" of paper minus picture
    A = np.stack([P - i for i in inks], axis=1)                  # (3, n)
    need = np.clip((P - rgb).reshape(-1, 3) @ np.linalg.pinv(A).T, 0, 1).reshape(h, w, len(inks))
    out = np.broadcast_to(P, (h, w, 3)).copy()
    angles = (0.26, 1.31, 0.0, 0.785)
    for j, ink in enumerate(inks):
        a = angles[j % 4]
        off = (misreg + 10 * kick) * s * (j - (len(inks) - 1) / 2)
        dx, dy = off * np.cos(a + 1.0), off * np.sin(a + 1.0)
        cov = _screen(need[..., j], h, w, cell * s, a, dx, dy)
        out *= 1 - cov[..., None] * (1 - ink / np.maximum(P, 1e-3))  # inks multiply, like ink on paper
    res = fr.copy()
    res[..., :3] = np.clip(out[..., ::-1] * 255, 0, 255).astype(np.uint8)
    return grain(res, t, grain_amt) if grain_amt else res
