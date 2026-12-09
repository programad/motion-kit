"""Frame effects, applied in numpy to the finished picture (a film's optional `post(frame, t)`).

A frame is a uint8 array of shape (H, W, 4) in cairo's BGRA order. Keep effects light: they are the last 5 % of a look.
"""
import numpy as np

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
