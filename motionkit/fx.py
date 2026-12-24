"""Frame effects, applied in numpy to the finished picture (a film's optional `post(frame, t)`).

A frame is a uint8 array of shape (H, W, 4) in cairo's BGRA order. Keep effects light: they are the last 5 % of a look.
"""
import numpy as np
import cairo

_noise = {}


def unit(h, w):
    """one px of a 1080p film, in pixels of this (h, w) frame: its SHORT side is 1080 px, so a texture has the same
    size in a landscape film, in a vertical one and in a small preview"""
    return min(h, w) / 1080


def grain(fr, t, amount=0.02, fps=12, size=2):
    """film grain: a little brightness noise. amount 0.01 (barely) to 0.05 (strong).
    Grain is what a video encoder likes least, so it is kept cheap: `size` px wide grains that change `fps` times
    a second (fine grain that changes on every frame can make a file ten times larger for no visible gain)."""
    if amount <= 0:
        return fr
    h, w = fr.shape[:2]
    g = max(1, int(round(size * unit(h, w))))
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
    s = unit(h, w)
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


def glitch_hit(fr, t, hit, dur=0.3, seed=1, bands=7, px=110, split=0.15):
    """one digital break on one hit, in one call from the film's post(): glitch_slices at full strength on `hit`, new slices
    twelve times a second, gone `dur` seconds later. Outside those seconds the frame comes back untouched. Each hit has its
    own bands (from `seed` and its second), the same in every render. For a hit, never a look for a whole film"""
    dt = t - hit
    if dt < -1e-6 or dt >= dur - 1e-6:
        return fr
    k = 1 - max(0.0, dt) / dur
    return glitch_slices(fr, k, seed * 1000003 + int(round(hit * 1000)) * 100 + int(dt * 12 + 1e-6), bands, px, split)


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


def perspective_swing(fr, rx=0.0, ry=0.0, fov=1.1):
    """Project the entire frame through a 3D hinge with a calculated cover crop, not mirrored borders."""
    if max(abs(rx), abs(ry)) < 1e-4:
        return fr
    if not all(np.isfinite(v) for v in (rx, ry, fov)) or max(abs(rx), abs(ry)) > .45 or not .5 <= fov <= 1.5:
        raise ValueError('perspective swing requires finite angles within ±0.45 rad and a 0.5–1.5 rad FOV')
    h, w = fr.shape[:2]
    if min(h, w) < 2:
        return fr
    f = w / (2*np.tan(fov/2))
    cx, cy = (w-1)/2, (h-1)/2
    c, a, d, b = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry)
    rot = np.array([[d, b*a], [0, c], [-b, d*a]])
    proj = np.column_stack([rot, [0, 0, f]])
    proj[:2, :] *= f
    inv = np.linalg.inv(proj)
    corner = np.array([[-cx, cx, -cx, cx], [-cy, -cy, cy, cy], [1, 1, 1, 1]])
    def inside(scale):
        pts = inv @ (corner * np.array([[scale], [scale], [1]]))
        return (pts[2] > 0).all() and (np.abs(pts[0]/pts[2]) <= cx).all() and (np.abs(pts[1]/pts[2]) <= cy).all()
    # A projective transform maps rectangle sides to lines, so four corners suffice to bound the crop.
    lo, hi = 0., 1.
    for _ in range(16):
        mid = (lo+hi)/2
        if inside(mid):
            lo = mid
        else:
            hi = mid
    x = ((np.arange(w, dtype=np.float32)-cx)*lo)[None, :]
    y = ((np.arange(h, dtype=np.float32)-cy)*lo)[:, None]
    den = inv[2, 0]*x + inv[2, 1]*y + inv[2, 2]
    xx = np.clip((inv[0, 0]*x+inv[0, 1]*y+inv[0, 2])/den+cx, 0, w-1)
    yy = np.clip((inv[1, 0]*x+inv[1, 1]*y+inv[1, 2])/den+cy, 0, h-1)
    return fr[np.rint(yy).astype(np.int32), np.rint(xx).astype(np.int32)]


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
        s = unit(h, w)
        blot = field(max(8, int(220 * s))) * 0.22 + field(max(3, int(40 * s))) * 0.18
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
    k = unit(h, w)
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
    h, w = fr.shape[:2]
    p = max(2.0, period * unit(h, w))
    y = np.arange(h, dtype=np.float32) + roll * t * unit(h, w)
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
    c = cell * unit(h, w)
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
    s = unit(h, w)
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


# ---------- moments: effects that are eased in and out around a hit, a move or a mood (k = 0 is the plain picture) ----------
def _grid(h, w):
    if (h, w) not in _grids:
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        _grids[(h, w)] = (xs, ys)
    return _grids[(h, w)]


def _mirror(i, n):
    """indexes folded back into 0..n-1: past an edge the picture goes on as its own mirror image"""
    i = np.abs(i)
    i = np.where(i >= n, 2 * (n - 1) - i, i)
    return np.clip(i, 0, n - 1)


def _sample(fr, xs, ys):
    """the picture read at float positions (xs, ys), bilinear, mirrored past the edges"""
    h, w = fr.shape[:2]
    x0 = np.floor(xs).astype(np.int32); y0 = np.floor(ys).astype(np.int32)
    fx_ = (xs - x0)[..., None]; fy_ = (ys - y0)[..., None]
    xa, xb = _mirror(x0, w), _mirror(x0 + 1, w)
    ya, yb = _mirror(y0, h), _mirror(y0 + 1, h)
    top = fr[ya, xa] * (1 - fx_) + fr[ya, xb] * fx_
    bot = fr[yb, xa] * (1 - fx_) + fr[yb, xb] * fx_
    return (top * (1 - fy_) + bot * fy_).astype(np.uint8)


def _nearest(fr, xs, ys):
    h, w = fr.shape[:2]
    return fr[_mirror(np.rint(ys).astype(np.int32), h), _mirror(np.rint(xs).astype(np.int32), w)]


def zoom_blur(fr, k, cx=0.5, cy=0.5, samples=10, reach=0.16):
    """a radial blur out of the point (cx, cy) (0..1 of the picture): the smear of a fast push-in, a jump to light
    speed, a hit seen from inside. k 0..1; ease it up into the hit and down after it over a few frames"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    px, py = cx * w, cy * h
    acc = np.zeros(fr.shape, np.float32)
    for i in range(samples):
        s = 1 - reach * k * i / max(1, samples - 1)
        acc += _nearest(fr, px + (xs - px) * s, py + (ys - py) * s)
    return (acc / samples).astype(np.uint8)


def chroma(fr, k, cx=0.5, cy=0.5, amount=0.012):
    """a lens's colour fringe: red is drawn a little larger and blue a little smaller round (cx, cy), so edges split
    more the farther they are from the centre (rgb_split shifts the whole picture the same way). k 0..1 on a hit"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    px, py = cx * w, cy * h
    out = fr.copy()
    for ch, s in ((2, 1 - amount * k), (0, 1 + amount * k)):            # BGRA: 2 is red, 0 is blue
        out[..., ch] = _nearest(fr, px + (xs - px) * s, py + (ys - py) * s)[..., ch]
    return out


def shockwave(fr, k, cx=0.5, cy=0.5, width=0.09, amount=0.045, reach=1.1):
    """a ring that bends the picture as it travels out of (cx, cy): the air after an explosion, a drop in water, a
    bass hit you can see. k 0..1 is the ring's way from the point to past the corners (drive it with out_cubic over
    0.6 to 1 s); the bend fades as it goes"""
    if k <= 0.002 or k >= 0.998:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    px, py = cx * w, cy * h
    dx, dy = xs - px, ys - py
    d = np.sqrt(dx * dx + dy * dy) + 1e-3
    R = np.hypot(max(px, w - px), max(py, h - py)) * reach
    ring = (d - k * R) / (width * w)
    push = np.exp(-ring * ring) * np.sin(np.clip(ring, -1.5, 1.5) * np.pi / 1.5) * amount * w * (1 - k) ** 0.7
    return _sample(fr, xs - dx / d * push, ys - dy / d * push)


def bulge(fr, k, cx=0.5, cy=0.5, radius=0.5):
    """the picture swells towards the viewer round (cx, cy) (k > 0: a fisheye, a bass drum, a face too close) or is
    pinched away (k < 0). radius = how far the swell reaches, as a share of the picture's width. Keep |k| under 0.6"""
    if abs(k) <= 0.002:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    px, py = cx * w, cy * h
    dx, dy = xs - px, ys - py
    d = np.sqrt(dx * dx + dy * dy) / (radius * w)
    f = np.where(d < 1, 1 - k * (1 - d * d) ** 2, 1.0)
    return _sample(fr, px + dx * f, py + dy * f)


def ripple(fr, t, k, amp=14.0, length=90.0, speed=1.4, vertical=False):
    """the picture seen through heat or water: rows slide sideways on a slow travelling wave (vertical=True:
    columns slide up and down). k 0..1 its strength; amp px at 1080p; for a desert, a dream, a flashback, a fever"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    s = unit(h, w)
    if vertical:
        off = amp * s * k * (np.sin(xs / (length * s) + t * speed * 2.1) + 0.5 * np.sin(xs / (length * s * 0.37) - t * speed * 3.3))
        return _sample(fr, xs, ys + off)
    off = amp * s * k * (np.sin(ys / (length * s) + t * speed * 2.1) + 0.5 * np.sin(ys / (length * s * 0.37) - t * speed * 3.3))
    return _sample(fr, xs + off, ys)


def mosaic(fr, k, cell=64):
    """the picture breaks into blocks up to `cell` px (at 1080p) and comes back: censoring a thing for a beat, a
    bad connection, a memory failing. k 0..1. The blocks double in size step by step and each step is cross-faded
    into the next, so the grid never crawls: ease k and nothing pops"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    top = max(1.0, np.log2(max(2.0, cell * unit(h, w))))
    lvl = min(1.0, k) * top
    lo = int(np.floor(lvl)); frac = lvl - lo

    def at(level):                                       # every block takes the average of its pixels, so a change
        if level <= 0:                                   # inside a block still eases instead of flipping the block
            return fr
        c = 2 ** level
        ph, pw = (-h) % c, (-w) % c
        big = np.pad(fr, ((ph // 2, ph - ph // 2), (pw // 2, pw - pw // 2), (0, 0)), mode='reflect')
        H2, W2 = big.shape[0] // c, big.shape[1] // c
        m = big.reshape(H2, c, W2, c, 4).mean(axis=(1, 3), dtype=np.float32)
        full = np.repeat(np.repeat(m, c, 0), c, 1)
        return full[ph // 2:ph // 2 + h, pw // 2:pw // 2 + w]

    a = at(lo)
    if frac < 0.004:
        return a.astype(np.uint8)
    b = at(lo + 1)
    return (a.astype(np.float32) * (1 - frac) + b.astype(np.float32) * frac).astype(np.uint8)


def blur(fr, sigma):
    """the whole picture out of focus by sigma px (at 1080p): a focus pull between two things, the world going soft
    behind a title, waking up. Ease sigma to 0"""
    if sigma <= 0.3:
        return fr
    from .depth import blur_array
    h, w = fr.shape[:2]
    sg = sigma * unit(h, w)
    f = max(1, int(sg / 2.5))
    sm = _small(fr, f)
    return np.clip(_upscale(blur_array(sm, sg / f), h, w), 0, 255).astype(np.uint8)


def tilt_shift(fr, y=0.55, band=0.22, sigma=14.0):
    """only a band of the picture is sharp (round the height y, 0..1 from the top; `band` = half its height): the
    rest falls out of focus, so a wide scene reads as a miniature and the eye goes where the band is"""
    if sigma <= 0.3:
        return fr
    h, w = fr.shape[:2]
    soft = blur(fr, sigma).astype(np.float32)
    yy = np.abs(np.arange(h, dtype=np.float32) / h - y)
    m = np.clip((yy - band) / max(1e-3, band), 0, 1)
    m = (m * m * (3 - 2 * m))[:, None, None]
    return (fr * (1 - m) + soft * m).astype(np.uint8)


def streak(fr, threshold=0.7, strength=0.8, length=220, tint=(0.55, 0.75, 1.0)):
    """anamorphic streaks: every bright point throws a long horizontal line of light (headlights, neon, a lens in
    a film). length px at 1080p; tint is the colour of the streak. Strong on dark pictures"""
    if strength <= 0:
        return fr
    from .depth import _box_blur
    h, w = fr.shape[:2]
    f = max(1, int(min(h, w) / 270))
    sm = _small(fr, f)
    lum = sm[..., :3].max(axis=2, keepdims=True) / 255
    bright = sm[..., :3] * np.clip((lum - threshold) / max(1e-3, 1 - threshold), 0, 1)
    r = max(1, int(length * unit(h, w) / f / 2))
    for _ in range(3):
        bright = _box_blur(bright, r, 1)
    bright = _box_blur(bright, 1, 0)
    up = _upscale(np.concatenate([bright, np.zeros(bright.shape[:2] + (1,), np.float32)], axis=2), h, w)[..., :3]
    up *= np.array(tint[::-1], np.float32) * (strength * 6)
    out = fr.astype(np.float32)
    out[..., :3] = 255 - (255 - out[..., :3]) * (1 - np.clip(up / 255, 0, 1))
    return np.clip(out, 0, 255).astype(np.uint8)


def leak(fr, t, k, color=(1.0, 0.55, 0.2), x=0.85, y=0.2, size=0.7, drift=0.05):
    """a light leak: a soft warm glow that drifts in from a corner and lifts that part of the picture (nostalgia, a
    sunny memory, a film camera). k 0..1; (x, y) its centre as shares of the picture; colour r, g, b"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    px = (x + drift * np.sin(t * 0.7)) * w
    py = (y + drift * np.cos(t * 0.5)) * h
    d = ((xs - px) ** 2 + ((ys - py) * 1.3) ** 2) / (size * w) ** 2
    g = (np.exp(-d * 3.0) * k)[..., None]
    out = fr.astype(np.float32)
    add = np.array(color[::-1], np.float32) * 255
    out[..., :3] = 255 - (255 - out[..., :3]) * (1 - g * add / 255)
    return np.clip(out, 0, 255).astype(np.uint8)


def letterbox(fr, k, ratio=2.39, color=(0, 0, 0)):
    """cinema bars ease in from the top and the bottom until the picture is `ratio` wide (2.39: scope): the moment
    a film gets serious. k 0..1. Keep lyrics and captions out of the bars' way"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    bar = max(0.0, (h - w / ratio) / 2) * min(1.0, k)
    if bar < 0.5:
        return fr
    out = fr.copy()
    n = int(bar)
    c = np.array([color[2] * 255, color[1] * 255, color[0] * 255], np.float32)
    out[:n, :, :3] = c; out[h - n:, :, :3] = c
    frac = bar - n                                       # the last row is mixed, so the bar slides without stepping
    if frac > 0.01 and n < h // 2:
        out[n, :, :3] = fr[n, :, :3] * (1 - frac) + c * frac
        out[h - n - 1, :, :3] = fr[h - n - 1, :, :3] * (1 - frac) + c * frac
    return out


def spot(fr, k, cx=0.5, cy=0.5, radius=0.22, soft=0.12, dark=0.75):
    """everything but a circle round (cx, cy) goes dark: a spotlight on one thing, the thing the line is about.
    k 0..1; radius and soft edge as shares of the picture's width; dark = how dark the rest gets"""
    if k <= 0.002:
        return fr
    h, w = fr.shape[:2]
    xs, ys = _grid(h, w)
    d = np.sqrt((xs - cx * w) ** 2 + (ys - cy * h) ** 2) / w
    m = np.clip((d - radius) / max(1e-3, soft), 0, 1)
    m = m * m * (3 - 2 * m)
    out = fr.astype(np.float32)
    out[..., :3] *= (1 - dark * k * m)[..., None]
    return out.astype(np.uint8)


def grade(fr, k=1.0, exposure=0.0, contrast=1.0, saturation=1.0, warmth=0.0, lift=0.0):
    """a colour grade, mixed in by k (0..1): exposure in stops, contrast round mid grey, saturation (0 = black and
    white), warmth (-1 cold blue .. 1 warm orange), lift (raises the blacks: a faded print). Ease k to change the
    mood inside a shot: the memory goes grey, the room goes cold, the win goes golden"""
    if k <= 0.002:
        return fr
    x = fr[..., :3].astype(np.float32) / 255
    y = x * (2.0 ** exposure)
    y = (y - 0.5) * contrast + 0.5
    lum = (y[..., 2] * 0.299 + y[..., 1] * 0.587 + y[..., 0] * 0.114)[..., None]
    y = lum + (y - lum) * saturation
    if warmth:
        y = y * np.array([1 - 0.12 * warmth, 1 + 0.01 * warmth, 1 + 0.12 * warmth], np.float32)     # B, G, R
    y = lift + y * (1 - lift)
    out = fr.copy()
    out[..., :3] = np.clip((x + (y - x) * k) * 255, 0, 255).astype(np.uint8)
    return out


def negative(fr, k):
    """the picture turns into its negative by k (0..1): one beat of shock, an x-ray, a lightning strike seen from
    inside. Pass through grey at k = 0.5, so make the move quick (0.25 s) and come back"""
    if k <= 0.002:
        return fr
    out = fr.copy()
    x = fr[..., :3].astype(np.float32)
    out[..., :3] = (x + (255 - 2 * x) * min(1.0, k)).astype(np.uint8)
    return out


_gridf = {}

def grid_floor(fr, t=0.0, horizon=0.6, color=(1.0, 0.18, 0.6), key=None, tol=0.015, row=110.0, col=260.0, width=2.2,
               glow=0.55, speed=0.5, vx=0.5, fade=0.3):
    """a perspective grid floor running to the horizon (synthwave): glowing lines `width` px wide near the camera,
    thinner and fainter toward the horizon, its rows sliding toward the camera `speed` rows a second (it loops every
    1/speed s). horizon, vx: the vanishing point as shares of the height and width; row, col: a cell's height and
    width in px at the bottom of a 1080p frame. key: a colour (0..1 rgb); the grid is laid only where the frame shows
    that colour (the floor), so whatever stands on the floor hides it. Without key, everything under the horizon."""
    h, w = fr.shape[:2]
    s = unit(h, w)
    yh = horizon * h
    y0 = int(np.floor(yh)) + 1
    if y0 >= h:
        return fr
    gk = (h, w, horizon, vx)
    if gk not in _gridf:
        ys, xs = np.mgrid[y0:h, 0:w].astype(np.float32)
        _gridf[gk] = (ys - yh, xs - vx * w)
    dy, dx = _gridf[gk]
    db = h - yh                                              # depth of the frame's bottom row below the horizon
    K = db * db / (row * s)                                  # row index = K / dy: rows `row` px apart at the bottom
    du = col * s / db                                        # column index = (dx / dy) / du
    near = dy / db                                           # 0 at the horizon, 1 at the bottom
    lw = width * s * (0.35 + 0.65 * near)
    r = K / dy + speed * t
    dr = np.abs(r - np.round(r)) * dy * dy / K               # px to the nearest row line
    c = dx / dy / du
    tilt = 1 / np.sqrt(1 + (dx / dy) ** 2)                   # a column leaning out to the side is nearer across
    dc = np.abs(c - np.round(c)) * du * dy * tilt            # px to the nearest column line, across it
    gap_r, gap_c = dy * dy / K, du * dy * tilt                # px between two lines here: where they crowd, they fade
    a = np.zeros_like(dy)
    for d, gap in ((dr, gap_r), (dc, gap_c)):
        crowd = np.clip((gap - 2.5 * lw) / (4 * lw), 0, 1)
        core = np.clip(lw / 2 + 0.5 - d, 0, 1)
        halo = np.exp(-d / (lw * 2.5)) * glow
        a = np.maximum(a, np.clip(core + halo * (1 - core), 0, 1) * crowd)
    a *= np.clip(near / max(fade, 1e-3), 0, 1) ** 1.5
    if key is not None:
        px = fr[y0:h, :, :3].astype(np.float32)
        kc = np.array(key[:3], np.float32)[::-1] * 255
        dist = np.abs(px - kc).max(-1) / 255
        a *= np.clip(1 - (dist - tol) / tol, 0, 1)
    out = fr.copy()
    seg = out[y0:h, :, :3].astype(np.float32)
    cc = np.array(color[:3], np.float32)[::-1] * 255
    hot = cc + (255 - cc) * 0.45                             # the line's core runs hotter than its glow
    seg += (np.where((a > 0.85)[..., None], hot, cc) - seg) * a[..., None]
    out[y0:h, :, :3] = np.clip(seg, 0, 255).astype(np.uint8)
    return out


def strip(path, fn, hit, frames=(-1, 0, 2, 4, 6, 8, 9), scene='server-room', tw=300):
    """the review strip of an effect: fn(fr, t) over one picture of a scene, at these frames (30 a second) counted from the
    hit; the first and the last should be the plain picture"""
    import os
    import cairo
    from . import core as C, scenes
    sc = scenes.load(scene)
    old, C.RS = C.RS, 0.5
    try:
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, C.W // 2, C.H // 2)
        ctx = cairo.Context(sf)
        ctx.scale(0.5, 0.5)
        C.T = hit
        scenes.draw(ctx, hit, sc, 1.0)
        sf.flush()
        base = np.ndarray((sf.get_height(), sf.get_width(), 4), np.uint8, sf.get_data()).copy()
    finally:
        C.RS = old
    th, pad = int(tw * C.H / C.W), 8
    out = cairo.ImageSurface(cairo.FORMAT_RGB24, len(frames) * (tw + pad) + pad, th + 38)
    ctx = cairo.Context(out)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    for i, f in enumerate(frames):
        fr = np.ascontiguousarray(fn(base, hit + f / 30))
        im = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])
        ctx.save(); ctx.translate(pad + i * (tw + pad), pad); ctx.scale(tw / fr.shape[1], th / fr.shape[0])
        ctx.set_source_surface(im, 0, 0); ctx.paint(); ctx.restore()
        say = 'on the hit' if f == 0 else f'{f:+d} frame{"" if abs(f) == 1 else "s"}'
        C.text(ctx, say, pad + i * (tw + pad) + 2, th + 28, 14, (0.9, 0.9, 0.9, 1), 'mono', 'l')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    out.write_to_png(path)
    return path


if __name__ == '__main__':
    import argparse, os
    from . import style
    ap = argparse.ArgumentParser(description='the review strip of a glitch on one hit (fx.glitch_hit)')
    ap.add_argument('png')
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    style.load(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples', 'blank', 'brand.json'))
    print(strip(a.png, lambda fr, t: glitch_hit(fr, t, 2.0, seed=a.seed), 2.0))
