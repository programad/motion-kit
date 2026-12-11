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
    c = max(1, int(round(cell * h / 1080)))
    if c == 1 and not colors:
        return fr
    hh, ww = h // c, w // c
    if c > 1:                                              # the median keeps edges hard: a cell is one side or the other
        sm = np.median(fr[:hh * c, :ww * c].reshape(hh, c, ww, c, 4).transpose(0, 2, 1, 3, 4).reshape(hh, ww, c * c, 4),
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
    out = np.pad(big, ((0, h - big.shape[0]), (0, w - big.shape[1]), (0, 0)), mode='edge')
    return out


def one_bit(fr, t=0.0, cell=3, dark=(0.1, 0.1, 0.12), light=(0.92, 0.93, 0.88), contrast=1.15):
    """two colours only, the greys made by an ordered dither: an early desktop computer, an e-paper screen"""
    h, w = fr.shape[:2]
    c = max(1, int(round(cell * h / 1080)))
    hh, ww = h // c, w // c
    sm = fx._small(fr, c) if c > 1 else fr.astype(np.float32)
    lum = (sm[..., 2] * 0.299 + sm[..., 1] * 0.587 + sm[..., 0] * 0.114) / 255
    lum = np.clip((lum - 0.5) * contrast + 0.5, 0, 1)
    on = lum > (np.tile(_BAYER, (hh // 4 + 1, ww // 4 + 1))[:hh, :ww] + 0.47) * 0.94 + 0.03
    px = np.where(on[..., None], _bgr(light), _bgr(dark)).astype(np.uint8)
    big = np.repeat(np.repeat(px, c, 0), c, 1)
    big = np.pad(big, ((0, h - big.shape[0]), (0, w - big.shape[1]), (0, 0)), mode='edge')
    out = fr.copy(); out[..., :3] = big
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
    p = pitch * h / 1080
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
    cloud = _static(max(2, h // 60), max(2, w // 60), 9, soft=2)
    cloud = np.repeat(np.repeat(cloud, 60, 0), 60, 1)[:h, :w]
    if cloud.shape != (h, w):
        cloud = np.pad(cloud, ((0, h - cloud.shape[0]), (0, w - cloud.shape[1])), mode='edge')
    from .depth import blur_array
    cl = blur_array(np.repeat(cloud[..., None], 4, 2) * 255, 30 * h / 1080)[..., 0] / 255
    res += (255 - res) * (cl * haze * 2)[..., None]
    out = fr.copy(); out[..., :3] = np.clip(res, 0, 255).astype(np.uint8)
    return out


def crt(fr, t=0.0, split=2.0, scan=0.16, roll=18.0, bleed=1.5, noise=0.03, track=0.0, curve=0.25):
    """an old tube or a worn tape: colour fringes, scanlines that roll, a sideways smear, static, dark rounded
    corners. track 0..1 adds a band of torn lines that crawls up the picture (a tape that mistracks)."""
    h, w = fr.shape[:2]
    k = h / 1080
    out = fx.rgb_split(fr, max(1, int(round(split * k)))) if split else fr.copy()
    if bleed:
        n = max(1, int(round(bleed * k)))
        f = out.astype(np.float32)
        acc = f.copy()
        for i in range(1, n + 1):
            acc += np.roll(f, i, 1)
        out = (acc / (n + 1)).astype(np.uint8)
    if track > 0:
        y0 = int((1 - (t * 0.13) % 1) * h)
        bh = int(70 * k)
        rng = np.random.default_rng(int(t * 30))
        for y in range(max(0, y0), min(h, y0 + bh)):
            out[y] = np.roll(out[y], int(rng.normal(0, 22 * k * track)), 0)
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
    ch = max(6, int(round(cell * h / 1080)))
    cw = max(4, int(round(ch * 0.56)))
    gh, gw = h // ch, w // cw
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
    sm = fr[:gh * ch, :gw * cw, :3].astype(np.float32).reshape(gh, ch, gw, cw, 3).mean(axis=(1, 3))
    lum = (sm[..., 2] * 0.299 + sm[..., 1] * 0.587 + sm[..., 0] * 0.114) / 255
    idx = np.clip((lum ** 0.8 * len(ramp)).astype(int), 0, len(ramp) - 1)
    m = masks[idx].transpose(0, 2, 1, 3).reshape(gh * ch, gw * cw)[..., None]
    if ink is not None:
        col = np.broadcast_to(_bgr(ink), (gh, gw, 3))
    else:
        col = np.clip(sm / np.maximum(sm.max(-1, keepdims=True), 40) * 255 * np.clip(lum[..., None] * boost + 0.45, 0, 1), 0, 255)
    col = np.repeat(np.repeat(col, ch, 0), cw, 1)
    b = _bgr(back)
    out = fr.copy()
    out[..., :3] = b.astype(np.uint8)
    out[:gh * ch, :gw * cw, :3] = (b + (col - b) * m).astype(np.uint8)
    return out


def stitch(fr, t=0.0, cell=12, cloth=(0.93, 0.9, 0.82), colors=None, bare=0.07):
    """the picture as cross-stitch: one X of thread per square of cloth, in a fixed palette of threads; squares the
    colour of the cloth stay bare. cell = px per stitch at 1080p (12 gives 160 by 90 stitches)."""
    h, w = fr.shape[:2]
    c = max(4, int(round(cell * h / 1080)))
    hh, ww = h // c, w // c
    sm = np.median(fr[:hh * c, :ww * c].reshape(hh, c, ww, c, 4).transpose(0, 2, 1, 3, 4).reshape(hh, ww, c * c, 4), axis=2).astype(np.float32)[..., :3]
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
    out = fr.copy()
    out[..., :3] = cl.astype(np.uint8)
    out[:hh * c, :ww * c, :3] = np.clip(res, 0, 255).astype(np.uint8)
    return out


def old_film(fr, t=0.0, flicker=0.07, scratches=0.6, dust=0.6, weave=2.0, fps=16):
    """a worn film print: the light flickers, the frame weaves in the gate, thin scratches run down it and specks
    of dust flash by. Each amount 0 (off) to 1. Pair it with duotone for sepia and a strong vignette."""
    h, w = fr.shape[:2]
    k = h / 1080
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


STEPS = {
    'pixelate': pixelate, 'one_bit': one_bit, 'duotone': duotone, 'engrave': engrave, 'dust': dust, 'crt': crt,
    'gloss': gloss, 'tint': tint, 'ascii_art': ascii_art, 'stitch': stitch, 'old_film': old_film,
    'grain': lambda fr, t=0.0, **k: fx.grain(fr, t, **k),
    'vignette': lambda fr, t=0.0, **k: fx.vignette(fr, **k),
    'glow': lambda fr, t=0.0, **k: fx.glow(fr, **k),
    'scanlines': lambda fr, t=0.0, **k: fx.scanlines(fr, t, **k),
    'paper': lambda fr, t=0.0, **k: fx.paper(fr, **k),
    'halftone': lambda fr, t=0.0, **k: fx.halftone(fr, **k),
    'riso': lambda fr, t=0.0, **k: fx.riso(fr, t=t, **k),
    'rgb_split': lambda fr, t=0.0, px=2: fx.rgb_split(fr, max(1, int(round(px * fr.shape[0] / 1080)))),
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
