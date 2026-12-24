"""The finish of a look: what lies over the whole finished frame. A brand lists its steps in brand.json, and a film
applies them with one call, so a style's finish travels with its tokens:

    "finish": [["pixelate", {"cell": 4, "colors": "brand"}], "vignette"]        # in brand.json
    def post(fr, t): return finish.apply(fr, t)                                 # in the film

A step is a name, or [name, {options}]. Names are the functions of this file and of motionkit/fx.py (grain,
vignette, glow, scanlines, paper, halftone, riso, rgb_split). An option that is a colour name of the brand
("ink", "primary") is looked up; "brand" stands for the whole palette. The brand's "grain" is added last unless a
step already is grain. Frames are (h, w, 4) uint8, BGRA, like everywhere in the kit.
"""
import numpy as np
from . import fx
from . import style as _style

_BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.47


def _bgr(c):
    return np.array([c[2], c[1], c[0]], np.float32) * 255


def _lum(fr):
    return (fr[..., 2] * 0.299 + fr[..., 1] * 0.587 + fr[..., 0] * 0.114).astype(np.float32) / 255


def ramp(colors, shades=(0.45, 0.72, 1.0), tint=0.45):
    """a pixel-art palette from a few colours: each one with its darker steps and one step toward white"""
    out = [tuple(c[:3]) for c in colors]                   # the named colours first: a flat fill stays exactly itself
    for c in colors:
        for cand in [(c[0] * k, c[1] * k, c[2] * k) for k in shades if k < 1] + [tuple(c[i] + (1 - c[i]) * tint for i in range(3))]:
            if all(sum((cand[i] - o[i]) ** 2 for i in range(3)) > 0.011 for o in out):     # no near twins: they dither
                out.append(cand)
    return out


def pixelate(fr, t=0.0, cell=4, colors=None, dither=0.3, shades=True):
    """big square pixels: the frame in cells of `cell` px (at 1080p: 4 gives 480x270, 6 gives 320x180). With
    `colors` every cell snaps to the nearest colour of that palette, with an ordered dither between neighbours
    (0 = hard bands, 0.6 = heavy); shades=True adds each colour's darker and lighter steps to the palette."""
    h, w = fr.shape[:2]
    c = max(1, int(round(cell * fx.unit(h, w))))
    if c == 1 and not colors:
        return fr
    fr = _whole(fr, c)
    hh, ww = fr.shape[0] // c, fr.shape[1] // c
    if c > 1:                                              # the median keeps edges hard: a cell is one side or the other
        sm = np.median(fr.reshape(hh, c, ww, c, 4).transpose(0, 2, 1, 3, 4).reshape(hh, ww, c * c, 4),
                       axis=2).astype(np.float32)
    else:
        sm = fr.astype(np.float32)
    if colors:
        pal = np.array([_bgr(p) for p in (ramp(colors) if shades else colors)], np.float32)
        px = sm[..., :3] + np.tile(_BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww, None] * dither * 96
        flat = px.reshape(-1, 3)
        idx = np.empty(len(flat), np.int32)
        for i in range(0, len(flat), 65536):
            d = ((flat[i:i + 65536, None, :] - pal[None]) ** 2).sum(-1)
            idx[i:i + 65536] = d.argmin(1)
        sm = np.concatenate([pal[idx].reshape(hh, ww, 3), sm[..., 3:]], axis=2)
    big = np.repeat(np.repeat(np.clip(sm, 0, 255).astype(np.uint8), c, 0), c, 1)
    return big[:h, :w]


def one_bit(fr, t=0.0, cell=3, dark=(0.1, 0.1, 0.12), light=(0.92, 0.93, 0.88), contrast=1.15):
    """two colours only, the greys made by an ordered dither: an early desktop computer, an e-paper screen"""
    h, w = fr.shape[:2]
    c = max(1, int(round(cell * fx.unit(h, w))))
    hh, ww = -(-h // c), -(-w // c)
    sm = fx._small(_whole(fr, c), c) if c > 1 else fr.astype(np.float32)
    lum = (sm[..., 2] * 0.299 + sm[..., 1] * 0.587 + sm[..., 0] * 0.114) / 255
    lum = np.clip((lum - 0.5) * contrast + 0.5, 0, 1)
    on = lum > (np.tile(_BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww] + 0.47) * 0.94 + 0.03
    px = np.where(on[..., None], _bgr(light), _bgr(dark)).astype(np.uint8)
    out = fr.copy(); out[..., :3] = np.repeat(np.repeat(px, c, 0), c, 1)[:h, :w]
    return out


def duotone(fr, t=0.0, dark=(0.08, 0.08, 0.2), light=(1.0, 0.95, 0.85), mid=None, keep=None, reach=0.34):
    """the picture in two inks: darks in one colour, lights in the other (mid: a third in between). keep: one
    colour of the picture that stays as it is (a single red in a black-and-white film); reach = how near counts."""
    l = _lum(fr)[..., None]
    d, li = _bgr(dark), _bgr(light)
    if mid is None:
        res = d + (li - d) * l
    else:
        m = _bgr(mid)
        res = np.where(l < 0.5, d + (m - d) * l * 2, m + (li - m) * (l - 0.5) * 2)
    out = fr.copy()
    if keep is not None:
        src = fr[..., :3].astype(np.float32)
        dist = np.sqrt(((src - _bgr(keep)) ** 2).mean(-1, keepdims=True)) / 255
        k = np.clip(1.5 - dist / reach * 1.5, 0, 1)
        res = res * (1 - k) + src * k
    out[..., :3] = np.clip(res, 0, 255).astype(np.uint8)
    return out


def engrave(fr, t=0.0, ink=(0.1, 0.12, 0.2), paper=(0.95, 0.92, 0.84), pitch=7.0, angle=0.6, cross=0.55):
    """the picture cut as an engraving: parallel lines that swell where it is dark, crossed by a second set in the
    deepest shadows (a banknote, a woodcut, an old encyclopedia). pitch = px between lines at 1080p."""
    h, w = fr.shape[:2]
    p = pitch * fx.unit(h, w)
    dk = 1 - _lum(fr)
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)

    def lines(a, need):
        v = (-xs * np.sin(a) + ys * np.cos(a)) / p
        f = np.abs(v - np.floor(v) - 0.5) * 2               # 0 at a line's centre, 1 between two lines
        return np.clip((need - f) * p / 2.4 + 0.5, 0, 1)
    cov = lines(angle, np.clip(dk * 1.15, 0, 1))
    if cross:
        cov = np.maximum(cov, lines(angle + 1.5708, np.clip((dk - cross) / (1 - cross), 0, 1)))
    out = fr.copy()
    out[..., :3] = (_bgr(paper) * (1 - cov[..., None]) + _bgr(ink) * cov[..., None]).astype(np.uint8)
    return out


_noise = {}


def _static(h, w, seed, soft=0):
    key = (h, w, seed, soft)
    if key not in _noise:
        n = np.random.default_rng(seed).random((h, w)).astype(np.float32)
        for _ in range(soft):
            n = (n + np.roll(n, 1, 0) + np.roll(n, 1, 1) + np.roll(np.roll(n, 1, 0), 1, 1)) / 4
        if soft:
            n = (n - n.min()) / (n.max() - n.min() + 1e-6)
        _noise[key] = n
    return _noise[key]


def dust(fr, t=0.0, board=(0.1, 0.25, 0.2), amount=0.5, haze=0.06):
    """chalk on a board: every mark is eaten by the board's tooth (still specks of board colour show through it),
    and a faint cloud of wiped chalk lies over the board. amount 0.3 (firm chalk) to 0.7 (dry and dusty)."""
    h, w = fr.shape[:2]
    b = _bgr(board)
    src = fr[..., :3].astype(np.float32)
    far = np.abs(src - b).max(-1) / 255                    # how much of a mark a pixel is
    tooth = _static(h, w, 5, soft=1 if h >= 720 else 0)
    hole = np.clip((tooth - (1 - amount * 0.75)) * 6, 0, 1) * np.clip(far * 3, 0, 1)
    res = src + (b - src) * (hole * 0.85)[..., None]
    c = max(4, int(round(60 * fx.unit(h, w))))
    cloud = _static(-(-h // c), -(-w // c), 9, soft=2)
    cloud = np.repeat(np.repeat(cloud, c, 0), c, 1)[:h, :w]
    from .depth import blur_array
    cl = blur_array(np.repeat(cloud[..., None], 4, 2) * 255, 30 * fx.unit(h, w))[..., 0] / 255
    res += (255 - res) * (cl * haze * 2)[..., None]
    out = fr.copy(); out[..., :3] = np.clip(res, 0, 255).astype(np.uint8)
    return out


def crt(fr, t=0.0, split=2.0, scan=0.16, roll=18.0, bleed=1.5, noise=0.03, track=0.0, curve=0.25):
    """an old tube or a worn tape: colour fringes, scanlines that roll, a sideways smear, static, dark rounded
    corners. track 0..1 adds a band of torn lines that crawls up the picture (a tape that mistracks)."""
    h, w = fr.shape[:2]
    k = fx.unit(h, w)
    out = fx.rgb_split(fr, max(1, int(round(split * k)))) if split else fr.copy()
    if bleed:
        n = max(1, int(round(bleed * k)))
        f = out.astype(np.float32)
        acc = f.copy()
        for i in range(1, n + 1):
            acc += _slid(f, i, 0)
        out = (acc / (n + 1)).astype(np.uint8)
    if track > 0:
        y0 = int((1 - (t * 0.13) % 1) * h)
        bh = int(70 * k)
        rng = np.random.default_rng(int(t * 30))
        for y in range(max(0, y0), min(h, y0 + bh)):
            out[y] = _slid(out[y:y + 1], int(rng.normal(0, 22 * k * track)), 0)[0]
    if noise:
        rng = np.random.default_rng(int(t * 24) + 1)
        n = rng.normal(0, noise * 255, (h // 2 + 1, w // 2 + 1)).astype(np.float32)
        n = np.repeat(np.repeat(n, 2, 0), 2, 1)[:h, :w]
        o = out.astype(np.float32); o[..., :3] += n[..., None]
        out = np.clip(o, 0, 255).astype(np.uint8)
    if scan:
        out = fx.scanlines(out, t, scan, 4, roll)
    if curve:
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = (xs / w - 0.5) * 2, (ys / h - 0.5) * 2
        m = np.clip(1 - curve * (u ** 4 + v ** 4 + 2 * (u * v) ** 2), 0, 1)
        o = out.astype(np.float32); o[..., :3] *= m[..., None]
        out = o.astype(np.uint8)
    return out


def gloss(fr, t=0.0, strength=0.06):
    """a whiteboard's shine: two broad soft bands of light lying still across the frame"""
    h, w = fr.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    d = (xs / w * 0.9 + ys / h * 0.5)
    band = np.exp(-((d - 0.42) / 0.07) ** 2) + 0.6 * np.exp(-((d - 0.62) / 0.03) ** 2)
    out = fr.astype(np.float32)
    out[..., :3] += (255 - out[..., :3]) * (band * strength * 2.5)[..., None] - 255 * strength * 0.35
    return np.clip(out, 0, 255).astype(np.uint8)


def tint(fr, t=0.0, color=(1.0, 0.9, 0.7), amount=0.2):
    """the whole frame leaning toward one colour (multiplied in): aged paper, a warm lamp, a cold screen"""
    out = fr.astype(np.float32)
    out[..., :3] *= 1 - amount + _bgr(color) / 255 * amount
    return np.clip(out, 0, 255).astype(np.uint8)

_masks = {}


def ascii_art(fr, t=0.0, cell=22, ramp=' .:-=+*#%@', ink=None, back=(0.02, 0.03, 0.03), boost=1.25):
    """the picture typed out: a grid of characters, denser where the picture is brighter, each in its cell's colour
    (or all in `ink`). cell = the height of a character in px at 1080p. Words in the film turn into texture: keep
    them very large, or leave this step to shots without words."""
    import cairo
    from . import core as C
    h, w = fr.shape[:2]
    ch = max(6, int(round(cell * fx.unit(h, w))))
    cw = max(4, int(round(ch * 0.56)))
    gh, gw = -(-h // ch), -(-w // cw)                      # the last row and column are cut by the frame, not left out
    key = (ch, cw, ramp)
    if key not in _masks:
        ms = []
        old = C.RS
        C.RS = 1.0
        for g in ramp:
            sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, cw, ch)
            cx = cairo.Context(sf)
            if g.strip():
                cx.new_path(); C.text_path(cx, g, cw / 2, ch * 0.8, ch * 0.62, 'mono', 'c')
                cx.set_source_rgba(1, 1, 1, 1); cx.fill()
            sf.flush()
            ms.append(np.ndarray((ch, cw, 4), np.uint8, sf.get_data())[..., 3].astype(np.float32) / 255)
        C.RS = old
        _masks[key] = np.stack(ms)
    masks = _masks[key]
    big = np.pad(fr[..., :3], ((0, gh * ch - h), (0, gw * cw - w), (0, 0)), mode='edge')
    sm = big.astype(np.float32).reshape(gh, ch, gw, cw, 3).mean(axis=(1, 3))
    lum = (sm[..., 2] * 0.299 + sm[..., 1] * 0.587 + sm[..., 0] * 0.114) / 255
    idx = np.clip((lum ** 0.8 * len(ramp)).astype(int), 0, len(ramp) - 1)
    m = masks[idx].transpose(0, 2, 1, 3).reshape(gh * ch, gw * cw)[..., None]
    if ink is not None:
        col = np.broadcast_to(_bgr(ink), (gh, gw, 3))
    else:
        col = np.clip(sm / np.maximum(sm.max(-1, keepdims=True), 40) * 255 * np.clip(lum[..., None] * boost + 0.45, 0, 1), 0, 255)
    col = np.repeat(np.repeat(col, ch, 0), cw, 1)
    b = _bgr(back)
    return _paste(fr, b + (col - b) * m)


def stitch(fr, t=0.0, cell=12, cloth=(0.93, 0.9, 0.82), colors=None, bare=0.07):
    """the picture as cross-stitch: one X of thread per square of cloth, in a fixed palette of threads; squares the
    colour of the cloth stay bare. cell = px per stitch at 1080p (12 gives 160 by 90 stitches)."""
    h, w = fr.shape[:2]
    c = max(4, int(round(cell * fx.unit(h, w))))
    sm = _cells(fr, c)
    hh, ww = sm.shape[:2]
    if colors:
        pal = np.array([_bgr(p) for p in ramp(colors)], np.float32)
        flat = sm.reshape(-1, 3)
        idx = np.empty(len(flat), np.int32)
        for i in range(0, len(flat), 65536):
            idx[i:i + 65536] = ((flat[i:i + 65536, None, :] - pal[None]) ** 2).sum(-1).argmin(1)
        sm = pal[idx].reshape(hh, ww, 3)
    cl = _bgr(cloth)
    sewn = (np.sqrt(((sm - cl) ** 2).mean(-1)) / 255 > bare).astype(np.float32)
    key = ('x', c)
    if key not in _masks:
        y, x = np.mgrid[0:c, 0:c].astype(np.float32) + 0.5
        d1, d2 = np.abs(x - y) / 1.414, np.abs(x + y - c) / 1.414
        th = c * 0.2
        a1, a2 = np.clip((th - d1) / 1.2 + 0.5, 0, 1), np.clip((th - d2) / 1.2 + 0.5, 0, 1)
        lit = 1 - 0.22 * np.clip(d1 / th, 0, 1) * a1                           # each thread is round: darker at its sides
        lit2 = 1 - 0.22 * np.clip(d2 / th, 0, 1) * a2
        cov = np.maximum(a1, a2)
        shade = np.where(a2 >= a1, lit2 * 1.0, lit * 0.86)                     # the under thread sits in shadow
        edge = np.minimum(np.minimum(x, y), np.minimum(c - x, c - y))
        weave = 1 - 0.1 * np.clip(1.5 - edge, 0, 1)                            # the cloth's own grid of holes
        _masks[key] = (cov, shade, weave)
    cov, shade, weave = (np.tile(a, (hh, ww)) for a in _masks[key])
    col = np.repeat(np.repeat(sm, c, 0), c, 1)
    on = np.repeat(np.repeat(sewn, c, 0), c, 1) * cov
    res = (cl * weave[..., None]) * (1 - on[..., None]) + col * shade[..., None] * on[..., None]
    return _paste(fr, res)


def old_film(fr, t=0.0, flicker=0.07, scratches=0.6, dust=0.6, weave=2.0, fps=16):
    """a worn film print: the light flickers, the frame weaves in the gate, thin scratches run down it and specks
    of dust flash by. Each amount 0 (off) to 1. Pair it with duotone for sepia and a strong vignette."""
    h, w = fr.shape[:2]
    k = fx.unit(h, w)
    tick = int(t * fps)
    rng = np.random.default_rng(tick + 77)
    out = fr
    if weave:
        out = fx.shift(out, int(round(rng.normal(0, weave * 0.5 * k))), int(round(rng.normal(0, weave * k))))
    o = out.astype(np.float32)
    o[..., :3] *= 1 + rng.normal(0, flicker)
    if scratches and rng.random() < scratches:
        for _ in range(rng.integers(1, 3)):
            x = int(rng.integers(0, w))
            wd = max(1, int(round(rng.uniform(1, 2.2) * k)))
            o[:, x:x + wd, :3] += rng.choice((-70.0, 90.0)) * rng.uniform(0.4, 1.0)
    if dust:
        ys, xs = np.mgrid[0:h, 0:w]
        for _ in range(rng.poisson(3 * dust)):
            x, y, r = rng.integers(0, w), rng.integers(0, h), rng.uniform(2, 7) * k
            x0, x1, y0, y1 = max(0, int(x - r)), min(w, int(x + r) + 1), max(0, int(y - r)), min(h, int(y + r) + 1)
            d = (xs[y0:y1, x0:x1] - x) ** 2 + (ys[y0:y1, x0:x1] - y) ** 2 < r * r
            o[y0:y1, x0:x1, :3] = np.where(d[..., None], o[y0:y1, x0:x1, :3] * 0.25, o[y0:y1, x0:x1, :3])
    return np.clip(o, 0, 255).astype(np.uint8)

def _whole(fr, c):
    """the frame carried on past its right and bottom edges (its last pixels held) to a whole number of c-px cells, so
    the last cells are cut by the frame like any other, and no strip of the picture is left over"""
    h, w = fr.shape[:2]
    dh, dw = -h % c, -w % c
    return fr if not (dh or dw) else np.pad(fr, ((0, dh), (0, dw), (0, 0)), mode='edge')


def _slid(a, dx, dy):
    """an array moved by whole pixels, its edge held where it came from (np.roll would bring in the opposite edge)"""
    h, w = a.shape[:2]
    return a[np.clip(np.arange(h) - dy, 0, h - 1)][:, np.clip(np.arange(w) - dx, 0, w - 1)]


def _cells(fr, c):
    """the frame as one median colour per c-px cell: (hh, ww, 3) float BGR, the last cells whole (_whole)"""
    fr = _whole(fr, c)
    h, w = fr.shape[:2]
    hh, ww = h // c, w // c
    return np.median(fr[:hh * c, :ww * c].reshape(hh, c, ww, c, 4).transpose(0, 2, 1, 3, 4).reshape(hh, ww, c * c, 4), axis=2).astype(np.float32)[..., :3]


def _paste(fr, res):
    """the cells' picture, cut to the frame"""
    h, w = fr.shape[:2]
    out = fr.copy()
    out[..., :3] = np.clip(res[:h, :w], 0, 255).astype(np.uint8)
    return out


def mosaic(fr, t=0.0, cell=18, grout=(0.85, 0.82, 0.76), vary=0.09, gap=0.14):
    """the picture laid in small square tiles: each tile one colour, a little lighter or darker than its neighbour,
    slightly bevelled, with grout between them. cell = px per tile at 1080p; gap = share of a tile that is grout."""
    h, w = fr.shape[:2]
    c = max(5, int(round(cell * fx.unit(h, w))))
    sm = _cells(fr, c)
    hh, ww = sm.shape[:2]
    sm = sm * (1 + (_static(hh, ww, 41)[..., None] - 0.5) * 2 * vary)
    key = ('tile', c, gap)
    if key not in _masks:
        y, x = np.mgrid[0:c, 0:c].astype(np.float32) + 0.5
        edge = np.minimum(np.minimum(x, y), np.minimum(c - x, c - y))
        g = max(1.0, c * gap / 2)
        cov = np.clip(edge - g + 0.5, 0, 1)                                       # 1 on the tile, 0 in the grout
        bevel = 1 + 0.1 * np.clip(1 - (np.minimum(x, y) - g) / (c * 0.18), 0, 1) - 0.13 * np.clip(1 - (np.minimum(c - x, c - y) - g) / (c * 0.18), 0, 1)
        _masks[key] = (cov, bevel)
    cov, bevel = (np.tile(a, (hh, ww))[..., None] for a in _masks[key])
    col = np.repeat(np.repeat(sm, c, 0), c, 1)
    gr = _bgr(grout)
    return _paste(fr, gr * (1 - cov) + col * bevel * cov)


def led(fr, t=0.0, cell=14, back=(0.03, 0.03, 0.04), off=0.07, gain=1.25):
    """the picture on a board of round lamps: one lamp per cell, lit in the cell's colour, unlit lamps faintly
    visible. cell = px per lamp at 1080p (14 gives 137 by 77 lamps). Follow it with glow."""
    h, w = fr.shape[:2]
    c = max(4, int(round(cell * fx.unit(h, w))))
    sm = np.clip(_cells(fr, c) * gain, 0, 255)
    hh, ww = sm.shape[:2]
    key = ('lamp', c)
    if key not in _masks:
        y, x = np.mgrid[0:c, 0:c].astype(np.float32) + 0.5
        d = np.hypot(x - c / 2, y - c / 2)
        _masks[key] = np.clip((c * 0.4 - d) / 1.2 + 0.5, 0, 1) * (1 - 0.25 * d / (c * 0.4))
    m = np.tile(_masks[key], (hh, ww))[..., None]
    col = np.maximum(np.repeat(np.repeat(sm, c, 0), c, 1), 255 * off)
    b = _bgr(back)
    return _paste(fr, b + (col - b) * m)


def false_colour(fr, t=0.0, colors=((0.02, 0.0, 0.15), (0.45, 0.0, 0.6), (0.95, 0.2, 0.25), (1.0, 0.75, 0.1), (1.0, 1.0, 0.9)), soft=0.0):
    """brightness read as colour along a ramp of colours, dark to light: a heat camera, night vision, an X-ray, a
    sunset poster. soft: px of blur at 1080p before the reading (a heat camera sees no sharp edge)."""
    h, w = fr.shape[:2]
    lum = _lum(fr)
    if soft:
        from .depth import blur_array
        f = 4
        sm = fx._small(fr, f)
        lum = fx._upscale(blur_array(sm, soft * fx.unit(h, w) / f), h, w)
        lum = (lum[..., 2] * 0.299 + lum[..., 1] * 0.587 + lum[..., 0] * 0.114) / 255
    pal = np.array([_bgr(c) for c in colors], np.float32)
    x = np.clip(lum, 0, 1) * (len(pal) - 1)
    i = np.clip(x.astype(int), 0, len(pal) - 2)
    k = (x - i)[..., None]
    out = fr.copy()
    out[..., :3] = (pal[i] * (1 - k) + pal[i + 1] * k).astype(np.uint8)
    return out


def letterpress(fr, t=0.0, paper=(0.96, 0.95, 0.92), depth=1.0, keep=0.0, light=-0.8, ink=None, inked=0.36):
    """the picture pressed into thick paper with no ink: dark shapes sink, light ones stand, and only the light
    from one side shows them. keep: 0..1 of the picture's own colour left in the hollows (0: blind, paper only).
    ink: a colour, and then the darkest parts of the picture (everything darker than `inked`, 0..1: the type, the
    lines, the black shapes) are printed in it, a little salty where the paper's tooth shows; the rest stays blind."""
    h, w = fr.shape[:2]
    from .depth import blur_array
    k = fx.unit(h, w)
    f = 2
    sm = fx._small(fr, f)
    hgt = blur_array(sm, 1.2 * k)                                                  # the pressed surface, edges eased
    z = (hgt[..., 2] * 0.299 + hgt[..., 1] * 0.587 + hgt[..., 0] * 0.114) / 255
    dx, dy = np.cos(light), np.sin(light)
    sh = int(max(1, round(2 * k)))
    rel = (z - _slid(z, int(round(dx * sh)), int(round(dy * sh)))) * 4.0 * depth
    wide = blur_array(np.repeat(rel[..., None], 4, 2), 3 * k)[..., 0]
    up = fx._upscale(np.repeat(((rel * 0.7 + wide * 0.6) * 127 + 127)[..., None], 4, 2), h, w)[..., 0] / 127 - 1
    p = _bgr(paper)
    base = p * (1 - keep) + fr[..., :3].astype(np.float32) * keep if keep else np.broadcast_to(p, (h, w, 3))
    if ink is not None:                                            # the forme's darkest parts carry the ink
        a = np.clip((inked - _lum(fr)) * (1 / 0.07), 0, 1)
        a *= 0.95 - 0.3 * np.clip(_static(h, w, 29, soft=1) * 3.0 - 2.05, 0, 1)
        base = base + (_bgr(ink) - base) * a[..., None]
    tooth = 1 + (_static(h, w, 23, soft=1)[..., None] - 0.5) * 0.035
    out = fr.copy()
    out[..., :3] = np.clip(base * tooth * (1 + np.clip(up, -1, 1)[..., None] * 0.22), 0, 255).astype(np.uint8)
    return out


def spray(fr, t=0.0, levels=3, wall=None, speck=0.5, bleed=5.0, seed=5, colors=None):
    """the picture sprayed through stencils: each colour flattened to a few tones, edges fuzzed with overspray
    and specks of paint thrown past them. colors: the cans of paint (every pixel takes the nearest; 'brand' in a
    brand file), else `levels` tones a channel. wall: a colour multiplied in as the concrete behind (None: the picture's own)."""
    h, w = fr.shape[:2]
    k = fx.unit(h, w)
    n1 = _static(h // 4 + 1, w // 4 + 1, seed, soft=2)
    n = fx._upscale(np.repeat((n1 * 255)[..., None], 4, 2), h, w)[..., 0] / 255 - 0.5
    fine = _static(h, w, seed + 1) - 0.5
    d = bleed * k
    ys, xs = np.mgrid[0:h, 0:w]
    sx = np.clip(xs + (n * 6 + fine * 2.2) * d, 0, w - 1).astype(np.int32)        # ragged, dusty edges
    sy = np.clip(ys + (np.roll(n, 97, 1) * 6 + np.roll(fine, 31, 0) * 2.2) * d, 0, h - 1).astype(np.int32)
    src = fr
    if colors:                                              # one can of paint per colour: the nearest one wins
        pal = np.array([_bgr(p) for p in ramp(colors, shades=(0.6, 1.0), tint=0.5)], np.float32)
        f = 3
        sm = fr[::f, ::f, :3].astype(np.float32)
        flat = sm.reshape(-1, 3)
        idx = np.empty(len(flat), np.int32)
        for i in range(0, len(flat), 65536):
            idx[i:i + 65536] = ((flat[i:i + 65536, None, :] - pal[None]) ** 2).sum(-1).argmin(1)
        src = fr.copy()
        src[..., :3] = pal[idx].reshape(sm.shape).repeat(f, 0).repeat(f, 1)[:h, :w].astype(np.uint8)
    o = src[sy, sx].astype(np.float32)
    q = 255 / levels
    if not colors:
        o[..., :3] = np.round(o[..., :3] / q) * q
    if speck:
        far = src[np.clip(sy + int(14 * k), 0, h - 1), np.clip(sx - int(22 * k), 0, w - 1)].astype(np.float32)
        dots = (_static(h // 2 + 1, w // 2 + 1, seed + 2).repeat(2, 0).repeat(2, 1)[:h, :w] > 1 - 0.012 * speck)[..., None]
        o[..., :3] = np.where(dots, far[..., :3], o[..., :3])
    if wall is not None:
        tex = 0.86 + 0.14 * _static(h // 2 + 1, w // 2 + 1, seed + 3, soft=3).repeat(2, 0).repeat(2, 1)[:h, :w]
        o[..., :3] *= (_bgr(wall) / 255) * tex[..., None]
    return np.clip(o, 0, 255).astype(np.uint8)

def photocopy(fr, t=0.0, toner=(0.07, 0.07, 0.08), paper=(0.95, 0.95, 0.93), cut=0.52, keep=None, reach=0.3, wear=0.5):
    """a photocopy of a photocopy: black toner or bare paper and nothing between, edges eaten, toner specks, a
    faint streak down the sheet. keep: one colour that survives (a highlighter drawn on the copy afterwards)."""
    h, w = fr.shape[:2]
    lum = _lum(fr)
    n = _static(h // 2 + 1, w // 2 + 1, 61, soft=1).repeat(2, 0).repeat(2, 1)[:h, :w]
    fine = _static(h, w, 62)
    ink = np.clip((cut + (n - 0.5) * 0.22 * wear - lum) * 14 + 0.5, 0, 1)
    ink = np.where(fine > 1 - 0.004 * wear, 1.0, ink)                              # specks of stray toner
    ink = np.where((fine < 0.05 * wear) & (n > 0.62), ink * 0.2, ink)              # places where the toner did not take
    streak = 1 - 0.06 * wear * (np.sin(np.arange(w) * 0.011 / fx.unit(h, w) + 1.3) > 0.93)
    p, k = _bgr(paper), _bgr(toner)
    res = (p * streak[None, :, None]) * (1 - ink[..., None]) + k * ink[..., None]
    if keep is not None:
        src = fr[..., :3].astype(np.float32)
        d = np.sqrt(((src - _bgr(keep)) ** 2).mean(-1)) / 255
        m = np.clip(1 - d / reach, 0, 1)[..., None]
        res = res * (1 - m) + (res * (_bgr(keep) / 255) * 0.25 + _bgr(keep) * 0.75) * m
    out = fr.copy()
    out[..., :3] = np.clip(res, 0, 255).astype(np.uint8)
    return out

def facets(fr, t=0.0, cell=54, vary=0.07, edge=0.05):
    """the picture in flat triangles, like a low-polygon model: each square of the grid is cut along one diagonal
    (the cut alternates) and each half takes its own average colour, a little lighter or darker than its neighbour."""
    h, w = fr.shape[:2]
    c = max(8, int(round(cell * fx.unit(h, w))))
    hh, ww = -(-h // c), -(-w // c)
    key = ('tri', c)
    if key not in _masks:
        y, x = np.mgrid[0:c, 0:c].astype(np.float32) + 0.5
        _masks[key] = ((x + y < c).astype(np.float32), (x > y).astype(np.float32))      # the two ways to cut a square
    ma, mb = _masks[key]
    cells = _whole(fr, c)[..., :3].astype(np.float32).reshape(hh, c, ww, c, 3).transpose(0, 2, 1, 3, 4)   # hh ww c c 3
    flip = ((np.add.outer(np.arange(hh), np.arange(ww)) % 2) == 0)[..., None, None]
    m = np.where(flip, ma[None, None], mb[None, None])                                   # hh ww c c
    up = (cells * m[..., None]).sum((2, 3)) / m.sum((2, 3))[..., None]
    dn = (cells * (1 - m[..., None])).sum((2, 3)) / (1 - m).sum((2, 3))[..., None]
    up = up * (1 + (_static(hh, ww, 71)[..., None] - 0.5) * 2 * vary)
    dn = dn * (1 + (_static(hh, ww, 72)[..., None] - 0.5) * 2 * vary - edge)
    res = up[:, :, None, None, :] * m[..., None] + dn[:, :, None, None, :] * (1 - m[..., None])
    res = res.transpose(0, 2, 1, 3, 4).reshape(hh * c, ww * c, 3)
    return _paste(fr, res)


def knit(fr, t=0.0, cell=16, colors=None, wool=0.5):
    """the picture knitted: one V-shaped stitch of wool per cell, in the cell's colour (colors: the balls of wool,
    every stitch takes the nearest; 'brand' in a brand file). cell = px per stitch at 1080p. wool: 0..1 of fuzz."""
    h, w = fr.shape[:2]
    c = max(6, int(round(cell * fx.unit(h, w)))) // 2 * 2
    sm = _cells(fr, c)
    hh, ww = sm.shape[:2]
    if colors:
        pal = np.array([_bgr(p) for p in ramp(colors, shades=(0.7, 1.0), tint=0.4)], np.float32)
        flat = sm.reshape(-1, 3)
        idx = np.empty(len(flat), np.int32)
        for i in range(0, len(flat), 65536):
            idx[i:i + 65536] = ((flat[i:i + 65536, None, :] - pal[None]) ** 2).sum(-1).argmin(1)
        sm = pal[idx].reshape(hh, ww, 3)
    key = ('knit', c)
    if key not in _masks:
        y, x = np.mgrid[0:c, 0:c].astype(np.float32) + 0.5
        xx = np.abs(x - c / 2)                                                     # a V: two strands leaning to the middle
        d = np.abs((y - c * 0.1) - (c / 2 - xx) * 1.5) / 1.8                       # distance to the strand's centre line
        d = np.minimum(d, np.abs((y + c - c * 0.1) - (c / 2 - xx) * 1.5) / 1.8)    # and to the stitch above, which overlaps
        th = c * 0.26
        strand = np.clip((th - d) / 1.5 + 0.5, 0, 1)
        _masks[key] = 0.62 + 0.38 * strand * (1 - 0.35 * np.clip(d / th, 0, 1)) - 0.1 * (xx < 1.0)
    m = np.tile(_masks[key], (hh, ww))[..., None]
    col = np.repeat(np.repeat(sm, c, 0), c, 1)
    fuzz = 1 + (_static(hh * c, ww * c, 81)[..., None] - 0.5) * 0.16 * wool
    return _paste(fr, col * m * fuzz)


def studs(fr, t=0.0, cell=30, colors=None):
    """the picture built from small plastic bricks seen from above: one square brick per cell with a round stud on
    it, lit from the upper left. colors: the box of bricks (every cell takes the nearest colour)."""
    h, w = fr.shape[:2]
    c = max(8, int(round(cell * fx.unit(h, w))))
    sm = _cells(fr, c)
    hh, ww = sm.shape[:2]
    if colors:
        pal = np.array([_bgr(p) for p in ramp(colors, shades=(0.7, 1.0), tint=0.4)], np.float32)
        flat = sm.reshape(-1, 3)
        idx = ((flat[:, None, :] - pal[None]) ** 2).sum(-1).argmin(1)
        sm = pal[idx].reshape(hh, ww, 3)
    key = ('stud', c)
    if key not in _masks:
        y, x = np.mgrid[0:c, 0:c].astype(np.float32) + 0.5
        d = np.hypot(x - c / 2, y - c / 2)
        r = c * 0.3
        on = np.clip((r - d) / 1.2 + 0.5, 0, 1)
        rim = np.clip(1 - np.abs(d - r) / (c * 0.07), 0, 1)
        side = ((x - c / 2) + (y - c / 2)) / (r * 1.414)                           # -1 upper left .. 1 lower right
        lit = 1 + on * 0.06 - rim * side * 0.22
        drop = np.clip(1 - np.abs(np.hypot(x - c / 2 - c * 0.05, y - c / 2 - c * 0.05) - r) / (c * 0.09), 0, 1) * (1 - on) * 0.14
        seam = np.minimum(np.minimum(x, y), np.minimum(c - x, c - y))
        _masks[key] = (lit - drop) * (1 - 0.16 * np.clip(1.2 - seam, 0, 1))
    m = np.tile(_masks[key], (hh, ww))[..., None]
    return _paste(fr, np.repeat(np.repeat(sm, c, 0), c, 1) * m)


def felt(fr, t=0.0, amount=0.5, seed=7):
    """wool felt: the whole picture covered in short fibres lying every way, so flat colour looks soft and matt"""
    h, w = fr.shape[:2]
    key = ('felt', h, w, seed)
    if key not in _masks:
        a = _static(h, w, seed) - 0.5
        f = np.zeros((h, w), np.float32)
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):                           # smear the noise four ways: short fibres
            g = a.copy() if (dx, dy) == (1, 0) else np.roll(a, 37 * dx + 11, 1)
            acc = np.zeros_like(g)
            for i in range(-3, 4):
                acc += np.roll(np.roll(g, i * dx, 1), i * dy, 0)
            f = np.where(np.abs(acc) > np.abs(f), acc, f)
        _masks[key] = f / (np.abs(f).max() + 1e-6)
    o = fr.astype(np.float32)
    o[..., :3] *= 1 + _masks[key][..., None] * 0.3 * amount
    return np.clip(o, 0, 255).astype(np.uint8)

def stipple(fr, t=0.0, cell=9, canvas=(0.96, 0.94, 0.88), vary=0.16, boil=0.0):
    """the picture painted in dots, two layers of small round dabs, each a little off its true colour (warmer,
    cooler, lighter), with the canvas showing between them. cell = px between dabs at 1080p. boil: redraws the
    dabs this many times a second (0: they stay put, and only what moves changes)."""
    h, w = fr.shape[:2]
    c = max(4, int(round(cell * fx.unit(h, w))))
    tick = int(t * boil) if boil else 0
    res = np.broadcast_to(_bgr(canvas), (h, w, 3)).astype(np.float32).copy()
    for layer in range(2):
        a, at, tint = _dabs(h, w, c, layer, tick, vary)
        res += (fr.reshape(-1, 4)[at, :3].astype(np.float32) * tint - res) * a
    out = fr.copy()
    out[..., :3] = np.clip(res, 0, 255).astype(np.uint8)
    return out


def _dabs(h, w, c, layer, tick, vary):
    """one layer of round dabs on a grid of c px: for every pixel how much paint it takes (h, w, 1), the pixel whose
    colour its dab carries (a flat index) and that dab's tint. A dab is wider than its cell, so every pixel looks at
    the dabs of the cells round it and takes the one it lies deepest in: whole round dabs, never cut by the grid"""
    key = ('dabs', h, w, c, layer, vary)
    if key in _masks and _masks[key][0] == tick:
        return _masks[key][1]
    off, size = ((0.0, 0.62), (0.5, 0.52))[layer]
    rng = np.random.default_rng(90 + layer + tick * 7)
    gh, gw = h // c + 4, w // c + 4
    jx, jy = rng.uniform(-0.3, 0.3, (gh, gw)).astype(np.float32), rng.uniform(-0.3, 0.3, (gh, gw)).astype(np.float32)
    rr = rng.uniform(0.8, 1.15, (gh, gw)).astype(np.float32) * size * c
    tint = 1 + rng.uniform(-vary, vary, (gh, gw, 3)).astype(np.float32)
    cy = (np.arange(gh, dtype=np.float32)[:, None] - 2 + off + 0.5 + jy) * c
    cx = (np.arange(gw, dtype=np.float32)[None, :] - 2 + off + 0.5 + jx) * c
    ys, xs = np.arange(h, dtype=np.float32)[:, None], np.arange(w, dtype=np.float32)[None, :]
    gy, gx = np.floor(ys[:, 0] / c - off).astype(np.int32) + 2, np.floor(xs[0] / c - off).astype(np.int32) + 2
    best = np.full((h, w), -1e9, np.float32)
    who = np.zeros((h, w), np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            iy, ix = np.clip(gy + dy, 0, gh - 1), np.clip(gx + dx, 0, gw - 1)
            deep = rr[iy][:, ix] - np.hypot(xs - cx[iy][:, ix], ys - cy[iy][:, ix])
            m = deep > best
            best = np.where(m, deep, best)
            who = np.where(m, iy[:, None] * gw + ix[None, :], who)
    a = np.clip(best / 1.2 + 0.5, 0, 1)[..., None]
    sy, sx = np.clip(cy, 0, h - 1).astype(np.int32), np.clip(cx, 0, w - 1).astype(np.int32)
    _masks[key] = (tick, (a, (sy * w + sx).reshape(-1)[who], tint.reshape(-1, 3)[who]))
    return _masks[key][1]


def glitch(fr, t=0.0, every=0.9, burst=0.18, amount=1.0, split=0.15, fringe=1.5, seed=3):
    """a signal that breaks now and then: for `burst` seconds in every `every`, bands of the picture slide
    sideways and its colours part; between bursts only a faint colour fringe stays. split = how far the colours part
    in a band, as a share of its shove (0.15 is clear); fringe = px of colour fringe at 1080p the rest of the time."""
    n = int(t / every)
    u = t - n * every
    rng = np.random.default_rng(seed + n)
    start = rng.uniform(0, max(1e-3, every - burst))
    out = fx.rgb_split(fr, max(1, int(round(fringe * fx.unit(*fr.shape[:2])))))
    if start <= u < start + burst:
        k = amount * (0.5 + 0.5 * rng.random())
        out = fx.glitch_slices(fr, k, seed=seed + n * 13 + int((u - start) * 12), bands=int(rng.integers(4, 9)), px=int(90 * k), split=split)
    return out


def instant(fr, t=0.0, frame=(0.97, 0.96, 0.93), fade=0.5, warm=0.5, margin=0.055, foot=0.2):
    """an instant photograph: the picture a little faded and warm (lifted blacks, soft highlights), inside a white
    card with a wide foot. margin, foot: shares of the frame's height. Draw the film inside C.SAFE: the edges are covered."""
    h, w = fr.shape[:2]
    o = fr.astype(np.float32)
    o[..., :3] = o[..., :3] * (1 - 0.16 * fade) + 255 * 0.09 * fade                # blacks lift, whites soften
    o[..., 2] *= 1 + 0.06 * warm
    o[..., 0] *= 1 - 0.1 * warm
    m, f = int(h * margin), int(h * foot)
    ph = h - m - f                                                                 # the photo keeps the film's shape
    pw = int(ph * w / h)
    small = _shrink(o, ph, pw)
    out = fr.copy()
    card = _bgr(frame)
    tooth = 1 + (_static(h, w, 33, soft=1)[..., None] - 0.5) * 0.03
    out[..., :3] = np.clip(card * tooth, 0, 255).astype(np.uint8)
    x0 = (w - pw) // 2
    out[m:m + ph, x0:x0 + pw, :3] = np.clip(small[..., :3], 0, 255).astype(np.uint8)
    out[m:m + 2, x0:x0 + pw, :3] = (out[m:m + 2, x0:x0 + pw, :3] * 0.8).astype(np.uint8)   # the card's lip casts a line
    return out


def _shrink(o, ph, pw):
    """a float frame scaled down smoothly to (ph, pw) by area: used once a frame, so plain numpy is enough"""
    import cairo
    h, w = o.shape[:2]
    src = cairo.ImageSurface.create_for_data(bytearray(np.clip(o, 0, 255).astype(np.uint8).tobytes()), cairo.FORMAT_ARGB32, w, h)
    dst = cairo.ImageSurface(cairo.FORMAT_ARGB32, pw, ph)
    c = cairo.Context(dst)
    c.scale(pw / w, ph / h)
    p = cairo.SurfacePattern(src); p.set_filter(cairo.FILTER_GOOD)
    c.set_source(p); c.paint(); dst.flush()
    return np.ndarray((ph, pw, 4), np.uint8, dst.get_data()).astype(np.float32)


# ---------- still textures of a print, a collage, a studio, an airbrush and a brush ----------
def _even(n):
    """a noise field (0..1) spread evenly: each value is its own rank, so a threshold of 0.1 passes a tenth of it"""
    flat = n.ravel()
    out = np.empty(flat.size, np.float32)
    out[np.argsort(flat, kind='stable')] = np.linspace(0, 1, flat.size, dtype=np.float32)
    return out.reshape(n.shape)


def _wide(h, w, cell, seed):
    """soft noise (0..1) with features about `cell` px wide, at full size"""
    sm = _static(max(2, h // cell + 2), max(2, w // cell + 2), seed, soft=1)
    up = fx._upscale(np.repeat((sm * 255)[..., None], 4, 2), h, w)[..., 0] / 255
    return up


def _quarter(fr):
    """the frame at a quarter of its size, quickly: (h/4, w/4, 4) float32, each pixel the mean of four taps down the
    diagonal of its 4 x 4 block (enough before a blur)"""
    h, w = fr.shape[:2]
    hh, ww = h // 4, w // 4
    v = fr[:hh * 4, :ww * 4]
    acc = v[0::4, 0::4].astype(np.uint16)
    for i in (1, 2, 3):
        acc += v[i::4, i::4]
    return acc.astype(np.float32) * 0.25


def _canvas(fr):
    """(surface, context, array): a cairo surface holding a copy of the frame, to composite over it at C speed, and
    the array that looks into the same memory (read it after surface.flush())"""
    import cairo
    h, w = fr.shape[:2]
    buf = bytearray(fr.tobytes())
    sf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_RGB24, w, h)
    return sf, cairo.Context(sf), np.frombuffer(buf, np.uint8).reshape(h, w, 4)


def _done(sf, out, fr):
    """finish a _canvas: the composited frame, with the alpha the frame came with"""
    sf.flush(); sf.finish()
    out[..., 3] = fr[..., 3]
    return out


def _a8(alpha):
    """a cairo A8 mask from a (h, w) float array 0..1"""
    import cairo
    h, w = alpha.shape
    stride = cairo.ImageSurface.format_stride_for_width(cairo.FORMAT_A8, w)
    buf = np.zeros((h, stride), np.uint8)
    buf[:, :w] = alpha * 255
    return cairo.ImageSurface.create_for_data(bytearray(buf.tobytes()), cairo.FORMAT_A8, w, h, stride)


def relief(fr, t=0.0, paper=(0.94, 0.91, 0.83), wear=0.5, lap=0.5, seed=17):
    """a block inked with a roller and pressed by hand: wherever there is ink, specks of bare paper show through it,
    more of them where the roller ran thin (broad soft bands across the sheet); bare paper stays clean. wear: 0.2 (a
    fresh, well inked pull) to 0.8 (a dry one); lap: 0..1 how much the roller's bands show. The specks stay put, and
    thin lines (type, a key line) keep their ink."""
    h, w = fr.shape[:2]
    key = ('relief', h, w, seed, wear, lap)
    if key not in _masks:
        c = 2 if h >= 720 else 1
        salt = _even(_static(h // c + 1, w // c + 1, seed, soft=1)).repeat(c, 0).repeat(c, 1)[:h, :w]
        clump = _wide(h, w, max(8, min(h, w) // 22), seed + 1)
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        v = (ys + xs * 0.16) / (min(h, w) / 4.6)
        band = 0.5 + 0.5 * np.sin(v * 6.283 + 1.6 * np.sin(v * 2.1 + 1.0))
        share = wear * (0.014 + 0.1 * lap * band ** 2 + 0.14 * np.clip(clump - 0.45, 0, 1))
        _masks[key] = np.clip((share - salt) * 40 + 0.5, 0, 1).astype(np.float32) * 0.85
    from .depth import blur_array
    p = _bgr(paper)
    lo = _quarter(fr)                                              # a thin line (a letter, a key line) holds its ink:
    ink = np.clip(np.abs(lo[..., :3] - p).max(-1) * (5.0 / 255), 0, 1)        # only a mass of it is rolled thin enough to speck
    mass = fx._upscale(blur_array(np.repeat((ink * 255)[..., None], 4, 2), 2.2 * fx.unit(h, w)), h, w)[..., 0]
    sf, cx, out = _canvas(fr)
    cx.set_source_rgb(p[2] / 255, p[1] / 255, p[0] / 255)
    cx.mask_surface(_a8(_masks[key] * np.clip(mass * (4 / 255) - 2.2, 0, 1)), 0, 0)
    return _done(sf, out, fr)


def fibres(fr, t=0.0, amount=0.5, seed=29, count=1.0):
    """handmade paper under everything: short curled fibres, lighter and darker, pressed into the sheet, and a soft
    mottle of pulp. Still (it belongs to the sheet, not to what moves on it). amount 0.3 (smooth) to 0.8 (rough)."""
    h, w = fr.shape[:2]
    key = ('fibres', h, w, seed, count)
    if key not in _masks:
        import cairo
        k = fx.unit(h, w)
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
        cx = cairo.Context(sf)
        cx.set_source_rgb(0.5, 0.5, 0.5); cx.paint()
        rng = np.random.default_rng(seed)
        cx.set_line_cap(cairo.LINE_CAP_ROUND)
        for _ in range(int(3000 * count * (w * h) / (1920 * 1080))):
            x, y, a = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, 6.283)
            ln, bend = rng.uniform(12, 48) * k, rng.uniform(-0.9, 0.9)
            v = 1.0 if rng.random() < 0.45 else 0.0
            cx.set_source_rgba(v, v, v, rng.uniform(0.25, 0.75)); cx.set_line_width(rng.uniform(0.8, 1.7) * k)
            cx.move_to(x, y)
            cx.curve_to(x + np.cos(a) * ln / 3, y + np.sin(a) * ln / 3, x + np.cos(a + bend) * ln * 0.66, y + np.sin(a + bend) * ln * 0.66,
                        x + np.cos(a + bend * 1.6) * ln, y + np.sin(a + bend * 1.6) * ln)
            cx.stroke()
        sf.flush()
        hair = np.ndarray((h, w, 4), np.uint8, sf.get_data())[..., 1].astype(np.float32) / 127.5 - 1
        pulp = _wide(h, w, max(6, int(34 * k)), seed + 1) - 0.5
        tooth = _static(h, w, seed + 2) - 0.5
        _masks[key] = (hair * 0.85 + pulp * 0.5 + tooth * 0.16)[..., None]
    out = fr.copy()
    out[..., :3] = np.clip(fr[..., :3] * (1 + _masks[key] * (amount * 0.22)), 0, 255).astype(np.uint8)
    return out


def sidelight(fr, t=0.0, strength=0.12, angle=-2.3, warm=0.3):
    """one large soft lamp to a side of the picture (angle: where it stands, radians; -2.3 is the upper left): the
    frame is a little lighter and warmer toward it, darker and cooler away from it. The light the blocks manner
    shades by."""
    h, w = fr.shape[:2]
    key = ('side', h, w, strength, angle, warm)
    if key not in _masks:
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        g = ((xs / w - 0.5) * np.cos(angle) + (ys / h - 0.5) * np.sin(angle)) * 1.6          # about -1 .. 1
        g = np.clip(g, -1, 1)[..., None]
        tint = np.array([-1.0, 0.0, 1.0], np.float32) * warm * 0.35                          # B, G, R
        _masks[key] = (1 + strength * g * (1 + tint)).astype(np.float32)
    out = fr.copy()
    out[..., :3] = np.clip(fr[..., :3] * _masks[key], 0, 255).astype(np.uint8)
    return out


def airbrush(fr, t=0.0, bloom=0.5, mist=0.5, radius=16.0, seed=13):
    """paint laid with an airbrush: light spreads from every bright shape into the dark beside it as a soft halo
    (bloom 0..1; radius in px at 1080p), never into the middle of a light area, so dark type on a light card stays
    sharp; and a fine still spatter of paint, darker and lighter specks, lies over the frame (mist 0..1)."""
    import cairo
    from .depth import blur_array
    h, w = fr.shape[:2]
    bl = np.clip(blur_array(_quarter(fr), radius * fx.unit(h, w) / 4), 0, 255)
    room = (1 - bl[..., :3].max(-1) * (1 / 255)) * min(1.0, bloom * 1.8)           # how dark the neighbourhood is
    halo = np.empty(bl.shape, np.uint8)
    halo[..., :3] = bl[..., :3] * room[..., None]                                   # premultiplied, as cairo wants it
    halo[..., 3] = room * 255
    sf, cx, out = _canvas(fr)
    lo = cairo.ImageSurface.create_for_data(bytearray(halo.tobytes()), cairo.FORMAT_ARGB32, halo.shape[1], halo.shape[0])
    cx.save(); cx.scale(w / halo.shape[1], h / halo.shape[0])
    pt = cairo.SurfacePattern(lo); pt.set_filter(cairo.FILTER_BILINEAR); pt.set_extend(cairo.EXTEND_PAD)
    cx.set_source(pt); cx.set_operator(cairo.OPERATOR_LIGHTEN); cx.paint(); cx.restore()   # lighter where the halo is lighter
    if mist:
        key = ('mist', h, w, seed, mist)
        if key not in _masks:
            c = 2 if h >= 720 else 1
            u = _even(_static(h // c + 1, w // c + 1, seed)).repeat(c, 0).repeat(c, 1)[:h, :w]
            fine = _static(h, w, seed + 1) - 0.5
            lite = np.clip((u > 0.975) * 0.6 + fine * 0.5, 0, 1) * (mist * 0.2)
            dark = np.clip((u < 0.03) * 0.6 - fine * 0.5, 0, 1) * (mist * 0.26)
            a = lite + dark
            spk = np.zeros((h, w, 4), np.uint8)
            spk[..., :3] = (lite * 255)[..., None]                                  # white specks, premultiplied; dark ones are alpha only
            spk[..., 3] = a * 255
            _masks[key] = cairo.ImageSurface.create_for_data(bytearray(spk.tobytes()), cairo.FORMAT_ARGB32, w, h)
        cx.set_operator(cairo.OPERATOR_OVER); cx.set_source_surface(_masks[key], 0, 0); cx.paint()
    return _done(sf, out, fr)


def bristle(fr, t=0.0, amount=0.5, length=70.0, seed=37):
    """paint brushed on by hand: fine level streaks, lighter and darker, each about `length` px long (at 1080p),
    left by the hairs of a flat brush, and the grain of the pigment. Still. amount 0.3 (smooth) to 0.8 (dry)."""
    h, w = fr.shape[:2]
    key = ('bristle', h, w, seed, length)
    if key not in _masks:
        k = fx.unit(h, w)

        def streaks(ln, sd):
            n = np.random.default_rng(sd).normal(0, 1, (h, w + ln)).astype(np.float32)
            cs = np.cumsum(n, axis=1)
            v = (cs[:, ln:] - cs[:, :-ln]) / np.sqrt(ln)          # a running mean along the stroke
            return (v + np.roll(v, 1, 0)) * 0.5
        tex = streaks(max(4, int(length * k)), seed) * 0.75 + streaks(max(3, int(length * k / 5)), seed + 1) * 0.45
        tex += (_static(h, w, seed + 2) - 0.5) * 0.7
        _masks[key] = np.clip(tex / 2.2, -1, 1)[..., None]
    out = fr.copy()
    out[..., :3] = np.clip(fr[..., :3] * (1 + _masks[key] * (amount * 0.2)), 0, 255).astype(np.uint8)
    return out


def sunprint(fr, t=0.0, blue=(0.04, 0.17, 0.4), paper=(0.96, 0.96, 0.93), edge=0.035, wash=0.5, seed=41, deep=0.08):
    """the picture as a sun print (a cyanotype): its tones in one blue on white paper, the mid tones turning cyan,
    and the blue coat brushed on by hand in level strokes, so it is streaked and stops in ragged brush ends short
    of the frame. edge: share of the short side left bare around the coat; wash: 0..1 how much the strokes show; deep:
    tones darker than this (0..1) print the full blue, so a ground that dark is the deepest thing in the print. Still."""
    h, w = fr.shape[:2]
    key = ('sunprint', h, w, seed, edge, wash)
    if key not in _masks:
        r = np.random.default_rng(seed)
        k = fx.unit(h, w)
        e = max(2.0, edge * min(h, w))
        band = max(6, int(58 * k))                                 # one stroke of the coating brush
        nb = h // band + 2
        bi = (np.arange(h) + int(r.integers(0, band))) // band

        def ends():
            hair = np.convolve(r.uniform(0, 1, h + 2) ** 3, (0.25, 0.5, 0.25), 'same')[1:-1] * 0.65        # single hairs
            hair = hair + np.convolve(r.uniform(0, 1, h + 10) ** 2, np.ones(11) / 11, 'same')[5:-5] * 0.6    # and tongues
            return (e * r.uniform(0.35, 1.45, nb))[bi] + hair * e * 1.5

        def lip(n):
            knots = r.uniform(0.45, 1.3, max(3, int(n / (150 * k)) + 2))
            return np.interp(np.linspace(0, len(knots) - 1, n), np.arange(len(knots)), knots) * e
        xs = np.arange(w, dtype=np.float32)[None, :]
        ys = np.arange(h, dtype=np.float32)[:, None]
        s = 1 / (1.6 * k)
        coat = np.clip((xs - ends()[:, None].astype(np.float32)) * s, 0, 1) * np.clip((w - 1 - ends()[:, None].astype(np.float32) - xs) * s, 0, 1)
        coat = coat * np.clip((ys - lip(w)[None, :].astype(np.float32)) * s, 0, 1) * np.clip((h - 1 - lip(w)[None, :].astype(np.float32) - ys) * s, 0, 1)
        row = np.convolve(r.uniform(0, 1, h + 4), np.ones(5) / 5, 'same')[2:-2].astype(np.float32)[:, None]
        thin = wash * (0.3 * (row - 0.5) * (0.5 + _wide(h, w, max(8, int(260 * k)), seed + 1))
                       + 0.26 * (_wide(h, w, max(8, int(150 * k)), seed + 2) - 0.5)
                       + 0.16 * (r.uniform(0, 1, nb)[bi][:, None].astype(np.float32) - 0.5))       # each stroke its own load
        _masks[key] = _a8(np.clip(1 - coat * (1 - np.clip(thin, -0.2, 0.6)), 0, 1))
    b, p = _bgr(blue), _bgr(paper)
    x = np.clip((np.linspace(0, 1, 256, dtype=np.float32)[:, None] - deep) / (1 - deep), 0, 1) ** 0.85
    lut = (b + (p - b) * x ** np.array([0.78, 1.05, 1.55], np.float32)).astype(np.uint8)       # B, G, R: the mids go cyan
    l = ((fr[..., 2].astype(np.uint16) * 77 + fr[..., 1].astype(np.uint16) * 150 + fr[..., 0].astype(np.uint16) * 29) >> 8).astype(np.uint8)
    toned = np.empty_like(fr)
    toned[..., :3] = lut[l]
    toned[..., 3] = 255
    sf, cx, out = _canvas(toned)
    cx.set_source_rgb(p[2] / 255, p[1] / 255, p[0] / 255)
    cx.mask_surface(_masks[key], 0, 0)
    return _done(sf, out, fr)



def offset_print(fr, t=0.0, dx=3.0, dy=2.0, key=0.1, paper=(0.98, 0.95, 0.87), age=0.06):
    """a cheap comic printed with its colour plates off register: the black key stays where it was drawn, the colours
    land (dx, dy) px away (at 1080p), so a sliver of paper shows on one side of a line and the colour runs under it
    on the other; age yellows the paper a little. key: the darkness 0..1 under which a pixel is the black plate"""
    h, w = fr.shape[:2]
    s = fx.unit(h, w)
    ox, oy = int(round(dx * s)), int(round(dy * s))
    lum = _lum(fr)
    k = np.clip((key + 0.03 - lum) / 0.06, 0, 1)[..., None]                 # the black plate, soft at its edge
    pap = _bgr(paper)
    col = fr[..., :3].astype(np.float32) * (1 - k) + pap * k               # the colour plates: the key is bare paper
    sh = np.empty_like(col)
    sh[...] = pap
    ys, yd = (slice(0, h - oy), slice(oy, h)) if oy >= 0 else (slice(-oy, h), slice(0, h + oy))
    xs, xd = (slice(0, w - ox), slice(ox, w)) if ox >= 0 else (slice(-ox, w), slice(0, w + ox))
    sh[yd, xd] = col[ys, xs]
    if age:
        sh = sh * (1 - age) + sh * (pap / 255) * age
    ink = fr[..., :3].astype(np.float32)
    out = fr.copy()
    out[..., :3] = np.clip(sh * (1 - k) + ink * k, 0, 255).astype(np.uint8)
    return out



def tooth(fr, t=0.0, paper=(0.72, 0.68, 0.61), grain=0.6, seed=53):
    """charcoal and chalk on toothed paper: a mark takes only on the peaks of the paper's grain, so a light mark
    breaks into specks and only a heavy one lies solid; the grain runs a little across the sheet and never moves.
    paper: the sheet's colour (a mark is anything darker or lighter than it); grain 0..1 how much of it shows"""
    h, w = fr.shape[:2]
    p = _bgr(paper)
    px = fr[..., :3].astype(np.float32)
    diff = px - p
    strength = np.abs(diff).max(-1) / 255
    key = ('tooth', h, w, seed)
    if key not in _noise:
        fine = _static(h, w, seed)
        fine = (fine + np.roll(fine, 1, 1) + np.roll(fine, 2, 1)) / 3                 # the grain runs across a little
        coarse = _static(h // 4 + 1, w // 4 + 1, seed + 1, soft=2).repeat(4, 0).repeat(4, 1)[:h, :w]
        n = fine * 0.65 + coarse * 0.35
        _noise[key] = (n - n.min()) / (n.max() - n.min() + 1e-6)
    tt = _noise[key]
    cover = np.clip((strength * 2.4 + 0.08 - tt) / 0.22, 0, 1)
    k = (1 - grain) + grain * cover
    out = fr.copy()
    out[..., :3] = np.clip(p + diff * k[..., None], 0, 255).astype(np.uint8)
    return out


def macro(fr, t=0.0, blur=5.0, reach=0.45, flicker=0.012, fps=12, seed=9):
    """a model set through a macro lens: sharp in the middle, falling softly out of focus toward the edges and the
    corners, and the light breathing a little from one stop-motion frame to the next (`fps` times a second)"""
    h, w = fr.shape[:2]
    out = fr
    if blur > 0.3:
        soft = fx.blur(fr, blur).astype(np.float32)
        key = ('macro', h, w, reach)
        if key not in _noise:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            r = np.sqrt(((xx / w - 0.5) * 2) ** 2 * 0.8 + ((yy / h - 0.5) * 2) ** 2) / np.sqrt(1.8)
            m = np.clip((r - reach) / max(1e-3, 1 - reach), 0, 1)
            _noise[key] = (m * m * (3 - 2 * m))[..., None]
        m = _noise[key]
        out = (fr.astype(np.float32) * (1 - m) + soft * m).astype(np.uint8)
    if flicker:
        k = 1 + flicker * float(np.random.default_rng(seed + int(np.floor(t * fps))).uniform(-1, 1))
        o = out.astype(np.float32)
        o[..., :3] *= k
        out = np.clip(o, 0, 255).astype(np.uint8)
    return out


def feather(fr, t=0.0, px=1.6, amount=0.4, dark=False):
    """ink or light that has crept a little into the paper: a soft copy of the light lines (dark=True: of the dark ones) added back beside them"""
    from .depth import blur_array
    f = fr[..., :3].astype(np.float32)
    soft = blur_array(f, max(0.6, px * fx.unit(*fr.shape[:2]))) - f
    out = fr.copy()
    out[..., :3] = np.clip(f + amount * 2 * (np.minimum(soft, 0) if dark else np.maximum(soft, 0)), 0, 255).astype(np.uint8)
    return out


def folds(fr, t=0.0, cols=4, rows=2, amount=0.5, seed=5):
    """a sheet that was folded up and opened again: still creases, worn pale on the fold with a soft shade beside it, the panels a hair apart in tone"""
    h, w = fr.shape[:2]
    key = ('folds', h, w, cols, rows, seed)
    if key not in _noise:
        rng = np.random.default_rng(seed)
        u = fx.unit(h, w)
        light, shade = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        for n, size, across in ((cols, w, False), (rows, h, True)):
            other = h if not across else w
            for i in range(1, n):
                worn = np.interp(np.arange(other), np.linspace(0, other, 40), rng.uniform(0.25, 1.0, 40)).astype(np.float32)      # worn in places
                walk = np.interp(np.arange(other), np.linspace(0, other, 9), rng.uniform(-1.5, 1.5, 9)).astype(np.float32) * u
                d = (np.arange(size, dtype=np.float32)[None, :] - size * i / n - walk[:, None]) / u
                line = np.exp(-(d / 1.1) ** 2) * worn[:, None]
                soft = np.exp(-np.abs(d) / 16) * np.where(d > 0, 0.5, -0.22)
                light += line.T if across else line
                shade += soft.T if across else soft
        panel = rng.uniform(-0.5, 0.5, (rows, cols)).astype(np.float32)
        shade += panel[np.minimum(np.arange(h) * rows // h, rows - 1)][:, np.minimum(np.arange(w) * cols // w, cols - 1)] * 0.22
        _noise[key] = light[..., None], shade[..., None]
    light, shade = _noise[key]
    f = fr[..., :3].astype(np.float32)
    f = f * (1 - 0.16 * amount * shade)
    out = fr.copy()
    out[..., :3] = np.clip(f + (255 - f) * 0.4 * amount * np.minimum(light, 1), 0, 255).astype(np.uint8)
    return out


def _test_frame(h=270, w=480):
    """a small BGRA frame for the self-test: a grey wall, a floor below the middle half in an indigo 'floor' colour and
    half in brown, a black bar and a red block, a checkerboard in one corner"""
    fr = np.zeros((h, w, 4), np.uint8)
    fr[..., 3] = 255
    fr[:, :, :3] = (128, 128, 128)
    fr[h // 2:, : w // 2, :3] = (56, 11, 23)                   # BGR of the floor colour (0.09, 0.043, 0.22)
    fr[h // 2:, w // 2:, :3] = (40, 70, 110)
    fr[40:60, 60:300, :3] = (0, 0, 0)
    fr[70:110, 60:200, :3] = (40, 40, 220)
    yy, xx = np.mgrid[0:60, 0:80]
    fr[:60, w - 80:, :3] = (((yy // 4 + xx // 4) % 2) * 255)[..., None].astype(np.uint8)
    return fr


def selftest():
    """the new steps do only what they say on a test frame, and a broken copy of each is caught: the grid floor draws
    only on its key colour and only below the horizon, the offset print keeps its black plate where it was drawn,
    the tooth leaves the bare sheet alone and keeps a heavy mark, the macro lens keeps the middle sharp and softens
    the corners. Returns the faults found or missed (empty when every step and every check works)."""
    out = []
    fr = _test_frame()
    h, w = fr.shape[:2]
    floor = (0.09, 0.043, 0.22)
    on = np.zeros((h, w), bool); on[h // 2:, : w // 2] = True

    def grid_bad(g):
        moved = np.abs(g.astype(np.int16) - fr.astype(np.int16)).max(-1) > 0
        return bool(moved[~on].any()) or moved[on].mean() < 0.05
    if grid_bad(fx.grid_floor(fr, 0.3, horizon=0.5, key=floor)):
        out.append('grid_floor drew off its key colour, or hardly at all on it')
    if not grid_bad(fx.grid_floor(fr, 0.3, horizon=0.5, key=None)):
        out.append('grid_floor: a grid laid on everything was not caught')

    black = _lum(fr) < 0.05

    def plate_bad(g):
        return not np.array_equal(g[black], fr[black])
    if plate_bad(offset_print(fr, 0.0, paper=(0.98, 0.95, 0.87))):
        out.append('offset_print moved the black plate')
    if not plate_bad(np.roll(offset_print(fr, 0.0, paper=(0.98, 0.95, 0.87)), 3, 1)):
        out.append('offset_print: a black plate printed off register was not caught')

    sheet = np.zeros((h, w, 4), np.uint8); sheet[..., 3] = 255; sheet[..., :3] = (128, 128, 128)

    def tooth_bad(g, src):
        return not np.array_equal(g, src) if src is sheet else \
            float(np.abs(g[black].astype(np.int16) - src[black].astype(np.int16)).mean()) > 40
    paper = (128 / 255,) * 3
    if tooth_bad(tooth(sheet, 0.0, paper=paper), sheet) or tooth_bad(tooth(fr, 0.0, paper=paper), fr):
        out.append('tooth marked the bare sheet, or broke up a heavy mark')
    if not tooth_bad(tooth(sheet, 0.0, paper=(0.4, 0.4, 0.4)), sheet):
        out.append('tooth: a sheet in the wrong colour was not caught')

    def lens_bad(g):
        d = np.abs(g[..., :3].astype(np.int16) - fr[..., :3].astype(np.int16))
        mid = d[h * 2 // 5: h * 3 // 5, w * 2 // 5: w * 3 // 5].max()
        corner = d[:60, w - 80:].mean()
        return mid > 6 or corner < 20
    if lens_bad(macro(fr, 0.0)):
        out.append('macro blurred the middle, or left the corners sharp')
    if not lens_bad(fx.blur(fr, 5.0)):
        out.append('macro: a lens soft all over was not caught')
    out += [f'{n}: a strip along the {side} edge is left out of the pattern ({off:.0f} grey levels off)' for n, side, off in leftover()]
    if not leftover(lambda n, f: np.pad(STEPS[n](f)[:-14, :-14], ((0, 14), (0, 14), (0, 0)))):
        out.append('leftover: a bare strip was not caught')
    if abs(fx.unit(1920, 1080) - 1) > 1e-6 or abs(fx.unit(1080, 1920) - 1) > 1e-6:
        out.append('unit: a texture has another size in a vertical film')
    return out


CELLS = ('pixelate', 'one_bit', 'ascii_art', 'stitch', 'mosaic', 'led', 'facets', 'knit', 'studs', 'stipple')


def leftover(draw=None):
    """the steps built on a grid, on a flat frame whose sides are no whole number of cells: the last band along the
    right and the bottom edge must look like the rest. Returns [(step, edge, grey levels off)]. draw(name, frame)
    stands in for the step in the self-test"""
    fr = np.zeros((1080, 1933, 4), np.uint8)
    fr[..., :3] = (90, 140, 200); fr[..., 3] = 255
    fr = fr[:1067]
    out = []
    for n in CELLS:
        g = (draw or (lambda n, f: STEPS[n](f)))(n, fr)[..., :3].astype(np.float32)
        for side, band, body in (('right', g[:, -60:], g[:, 900:1500]), ('bottom', g[-60:], g[300:900])):
            axis = (0, 1)
            off = float(np.abs(band.mean(axis) - body.mean(axis)).max())
            if off > 9:
                out.append((n, side, off))
    return out


STEPS = {
    'pixelate': pixelate, 'one_bit': one_bit, 'duotone': duotone, 'engrave': engrave, 'dust': dust, 'crt': crt,
    'gloss': gloss, 'tint': tint, 'ascii_art': ascii_art, 'stitch': stitch, 'old_film': old_film,
    'mosaic': mosaic, 'led': led, 'false_colour': false_colour, 'letterpress': letterpress, 'spray': spray, 'photocopy': photocopy,
    'facets': facets, 'knit': knit, 'studs': studs, 'felt': felt,
    'stipple': stipple, 'glitch': glitch, 'instant': instant,
    'relief': relief, 'fibres': fibres, 'sidelight': sidelight, 'airbrush': airbrush, 'bristle': bristle,
    'sunprint': sunprint, 'offset_print': offset_print, 'tooth': tooth, 'macro': macro,
    'feather': feather, 'folds': folds,
    'grid_floor': lambda fr, t=0.0, **k: fx.grid_floor(fr, t, **k),
    'grain': lambda fr, t=0.0, **k: fx.grain(fr, t, **k),
    'vignette': lambda fr, t=0.0, **k: fx.vignette(fr, **k),
    'glow': lambda fr, t=0.0, **k: fx.glow(fr, **k),
    'scanlines': lambda fr, t=0.0, **k: fx.scanlines(fr, t, **k),
    'paper': lambda fr, t=0.0, **k: fx.paper(fr, **k),
    'halftone': lambda fr, t=0.0, **k: fx.halftone(fr, **k),
    'riso': lambda fr, t=0.0, **k: fx.riso(fr, t=t, **k),
    'rgb_split': lambda fr, t=0.0, px=2: fx.rgb_split(fr, max(1, int(round(px * fx.unit(*fr.shape[:2]))))),
}


def _value(v, S):
    if isinstance(v, str):
        if v == 'brand':
            return [c[:3] for c in dict.fromkeys(S.colors.values())]
        if v in S.colors:
            return S.colors[v]
    if isinstance(v, list) and v and all(isinstance(x, str) for x in v):
        return [S.colors[x] for x in v]
    return v


def apply(fr, t=0.0, S=None, skip=()):
    """lay the brand's finish over a frame: every step of its "finish", then its grain. skip: step names to leave out"""
    S = S or _style.CURRENT
    grained = False
    for step in S.finish:
        name, kw = (step, {}) if isinstance(step, str) else (step[0], step[1] if len(step) > 1 else {})
        if name in skip:
            continue
        if name not in STEPS:
            raise SystemExit(f'{S.name}: unknown finish step "{name}" (motionkit/finish.py lists them)')
        fr = STEPS[name](fr, t, **{k: _value(v, S) for k, v in kw.items()})
        grained = grained or name in ('grain', 'riso')
    if S.grain and not grained and 'grain' not in skip:
        fr = fx.grain(fr, t, S.grain)
    return fr
