"""Styled characters: a person, an animal, a mascot, a robot or a prop drawn in the film's own manner.

The kit's characters are drawn flat (figure.py draws with its own colours and never calls look.*), so in a linocut,
chalkboard or stained-glass film they looked pasted on. This module puts any draw function into the brand's look:

    look.character(ctx, lambda c: figure.person(c, x, y, h, 'pop-ana', 'wave'), at=(x, y))

It draws the character once on a layer of its own, reads the layer back as flat areas of colour (its materials:
skin, hair, shirt, trousers, shoes...), maps each material to an ink of the brand where the manner prints with few
inks, traces every material back into a shape, and hands each shape to the manner's own `block`: the knife-cut key
line and combs of the linocut, the marker's hatching, the neon tube, the lead line of a pane. So the person is drawn
by the same functions that drew the room. Details too small to carve (pupils, brows, a mouth) keep their drawing in
the mapped ink. A brand with no block manner (flat, sticker, comic, the finish-only looks) keeps the character's own
drawing, its colours pulled toward the brand's, with the brand's outline round the silhouette and the parts, and its
hard shadow.

    python -m motionkit.styled out/styled-people/people.png      # the review sheets and the checks

Everything is seeded from the character's place in its own frame (`at`) and from each material's own colour, never
from the clock, so a character that stands still is the same picture every frame (a hand-drawn manner boils at its
brand's declared rate) and a walking one keeps every colour in the same ink from frame to frame: an ink is chosen
from the colour alone, never from what touches it in one frame (where two parts in one ink touch, a thin seam of the
page keeps them apart). A face stays readable: a skin keeps FEATURE_MIN against its eyes in the brand's inks, and a
finish that would swallow a dark face (a photocopy, a halftone) lifts that skin a little, never past the light one.
"""
import contextlib
import math
import os
import sys
import time
import zlib
import cairo
import numpy as np
from . import core as C
from . import look
from . import style as _style

# ---------------------------------------------------------------- how each manner treats a character
# inks   'brand' every material takes the nearest ink of the brand (a print, a sign, a drawing in few colours);
#        'toward' its own colour pulled `pull` of the way to the nearest brand colour (a painting, paper, a 3D toy)
# base   a colour name laid under the whole silhouette first (the paper a print is pulled on), or None
# detail px (at 1080p) under which a part keeps its drawing instead of being carved: pupils, brows, a mouth
TREAT = {
    None: dict(inks='toward', pull=0.35),
    'marker': dict(inks='brand', base=None),
    'crayon': dict(inks='brand', base=None),
    'notebook': dict(inks='brand', base=None),
    'hud': dict(inks='brand', base=None),
    'deco': dict(inks='brand', base=None),
    'blueprint': dict(inks='brand', base=None),
    'terminal': dict(inks='brand', base=None),
    'cutout': dict(inks='toward', pull=0.6, base=None),
    'wash': dict(inks='toward', pull=0.5, base=None),
    'glass': dict(inks='toward', pull=0.6, base=None, solid=0.75),
    'soft3d': dict(inks='toward', pull=0.4, base=None, parts_shadow=False, soft_shadow=10.0),
    'neon': dict(inks='brand', base=None),
    'leaded': dict(inks='brand', base=None),
    'gradient': dict(inks='toward', pull=0.6, base=None),
    'patent': dict(inks='brand', base='bg'),
    'transit': dict(inks='toward', pull=0.35, base=None),
    'shadow': dict(inks='one', base=None),
    'outline': dict(inks='brand', base=None),
    'lino': dict(inks='brand', base='paper'),
    'torn': dict(inks='toward', pull=0.6, base=None),
    'blocks': dict(inks='toward', pull=0.6, base=None),
    'chrome': dict(inks='toward', pull=0.5, base=None),
    'gouache': dict(inks='toward', pull=0.45, base=None),
    'woodcut': dict(inks='brand', base='paper'),
    'comic': dict(inks='toward', pull=0.4, base=None),
    'synth': dict(inks='toward', pull=0.45, base=None, soft_shadow=8.0),
    'charcoal': dict(inks='brand', base=None),
    'clay': dict(inks='toward', pull=0.3, base=None, soft_shadow=9.0),
}
DETAIL = 7.0          # px at 1080p: a part thinner than this keeps its own drawing (in the mapped ink)
CACHE = {}


def S():
    """the current brand"""
    return _style.CURRENT


def treatment(manner=None):
    """the treatment of a character in a manner (TREAT), with the defaults filled in"""
    m = S().manner if manner is None else manner
    from . import manners
    if m not in TREAT and m in manners.MANNERS and 'block' not in manners.MANNERS[m]:
        m = None                                   # a manner that only changes the backdrop draws people flat
    t = dict(inks='toward', pull=0.35, base=None, detail=DETAIL)
    t.update(TREAT.get(m, TREAT[None] if m is None or 'block' not in manners.MANNERS.get(m, {}) else dict(inks='brand')))
    t['manner'] = m
    if t['inks'] == 'toward' and quantised():
        t['inks'] = 'brand'                        # the finish keeps only the brand's colours: give it those
    return t


# ---------------------------------------------------------------- colour
def oklab(rgb):
    """(..., 3) linear-ish sRGB 0..1 -> OKLab (L 0..1, a, b): distances in it follow what the eye sees"""
    c = np.asarray(rgb, np.float32)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    l = 0.4122214708 * c[..., 0] + 0.5363325363 * c[..., 1] + 0.0514459929 * c[..., 2]
    m = 0.2119034982 * c[..., 0] + 0.6806995451 * c[..., 1] + 0.1073969566 * c[..., 2]
    s = 0.0883024619 * c[..., 0] + 0.2817188376 * c[..., 1] + 0.6299787005 * c[..., 2]
    l, m, s = np.cbrt(l), np.cbrt(m), np.cbrt(s)
    return np.stack([0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
                     1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
                     0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s], -1)


def palette(exclude_bg=True):
    """the brand's inks for a character: [(name, rgba)], without the page itself and colours that sink into it"""
    s = S()
    key = ('palette', exclude_bg, tuple(sorted((n, tuple(c)) for n, c in s.colors.items())))
    if key in CACHE:
        return CACHE[key]
    CACHE[key] = out = _palette(s, exclude_bg)
    return out


def _palette(s, exclude_bg):
    bg = oklab(np.array(s.bg[:3]))
    out = []
    for n, c in s.colors.items():
        if n == 'bg' and exclude_bg:
            continue
        if n not in ('ink', 'paper') and exclude_bg and np.linalg.norm(oklab(np.array(c[:3])) - bg) < 0.05:
            continue
        if any(np.linalg.norm(oklab(np.array(c[:3])) - oklab(np.array(o[:3]))) < 0.02 for _, o in out):
            continue                                   # a twin (alarm = primary) adds nothing
        out.append((n, c))
    return out


# ---------------------------------------------------------------- image helpers (numpy only)
def _box(a, r, axis):
    """running mean of half width r along an axis (edges held)"""
    if r <= 0:
        return a
    n = a.shape[axis]
    pad = [(0, 0)] * a.ndim
    pad[axis] = (r + 1, r)
    c = np.cumsum(np.pad(a, pad, mode='edge'), axis=axis, dtype=np.float32)
    hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=axis)
    lo = np.take(c, np.arange(0, n), axis=axis)
    return (hi - lo) / (2 * r + 1)


def blur(a, r, passes=2):
    """a soft blur (a box blur run `passes` times both ways); r in px"""
    r = int(round(r))
    for _ in range(passes):
        a = _box(_box(a, r, 0), r, 1)
    return a


def _smooth121(a):
    """a [1 2 1] blur both ways: a tiny smoothing that keeps a contour where it is"""
    p = np.pad(a, 1, mode='edge')
    a = (p[:-2, 1:-1] + 2 * p[1:-1, 1:-1] + p[2:, 1:-1]) * 0.25
    p = np.pad(a, ((0, 0), (1, 1)), mode='edge')
    return (p[:, :-2] + 2 * p[:, 1:-1] + p[:, 2:]) * 0.25


# ---------------------------------------------------------------- tracing (marching squares)
_T, _R, _B, _L = 0, 1, 2, 3
_PAIRS = {1: [(_L, _T)], 2: [(_T, _R)], 3: [(_L, _R)], 4: [(_R, _B)], 6: [(_T, _B)], 7: [(_L, _B)], 8: [(_B, _L)],
          9: [(_T, _B)], 11: [(_R, _B)], 12: [(_L, _R)], 13: [(_T, _R)], 14: [(_L, _T)]}
_SADDLE = {5: ([(_T, _R), (_B, _L)], [(_L, _T), (_R, _B)]), 10: ([(_L, _T), (_R, _B)], [(_T, _R), (_B, _L)])}
_CORNERS = ((0, 0), (1, 0), (1, 1), (0, 1))          # tl, tr, br, bl as (x, y) in the cell
_MID = {_T: (0.5, 0), _R: (1, 0.5), _B: (0.5, 1), _L: (0, 0.5)}


def _orient(cfg, e1, e2):
    """(e1, e2) ordered so that the inside of the shape is on the same side of every segment"""
    (px, py), (qx, qy) = _MID[e1], _MID[e2]
    ins = [i for i in range(4) if cfg >> i & 1]
    outs = [i for i in range(4) if not cfg >> i & 1]
    side = lambda i: (qx - px) * (_CORNERS[i][1] - py) - (qy - py) * (_CORNERS[i][0] - px)
    si = sum(np.sign(side(i)) for i in ins) - sum(np.sign(side(i)) for i in outs)
    return (e1, e2) if si > 0 else (e2, e1)


def _table():
    tab = {}
    for cfg, prs in _PAIRS.items():
        tab[(cfg, 0)] = [_orient(cfg, *p) for p in prs]
    for cfg, (cin, cout) in _SADDLE.items():
        # a saddle's two segments: oriented by the corner each one cuts off
        tab[(cfg, 1)] = [_orient(cfg, *p) for p in cin]
        tab[(cfg, 0)] = [_orient(cfg, *p) for p in cout]
    return tab


_TAB = _table()


def trace(f, iso=0.5):
    """closed contours of a field at a level: [array (n, 2) of x, y], inside on one side (holes wind the other way).
    The field is padded with zeros, so every contour closes."""
    f = np.pad(np.asarray(f, np.float32), 1)
    h, w = f.shape
    b = f >= iso
    cfg = (b[:-1, :-1] * 1 + b[:-1, 1:] * 2 + b[1:, 1:] * 4 + b[1:, :-1] * 8).astype(np.int8)
    idx = np.flatnonzero((cfg > 0) & (cfg < 15))
    if not len(idx):
        return []
    cv = cfg.ravel()[idx]
    ci_all, cj_all = idx // (w - 1), idx % (w - 1)
    S, E, X, Y = [], [], [], []
    for (c, sad), segs in _TAB.items():
        m = cv == c
        if not m.any():
            continue
        ci, cj = ci_all[m], cj_all[m]
        if c in (5, 10):
            cen = (f[ci, cj] + f[ci, cj + 1] + f[ci + 1, cj + 1] + f[ci + 1, cj]) * 0.25 >= iso
            keep = cen == bool(sad)
            ci, cj = ci[keep], cj[keep]
            if not len(ci):
                continue
        for e1, e2 in segs:
            S.append(_eid(e1, ci, cj, w)); E.append(_eid(e2, ci, cj, w))
            x, y = _cross(f, e2, ci, cj, iso)
            X.append(x); Y.append(y)
    S, E, X, Y = (np.concatenate(v) for v in (S, E, X, Y))
    order = np.argsort(S)
    pos = np.searchsorted(S[order], E)
    nxt = order[np.minimum(pos, len(S) - 1)].tolist()          # segment that starts where this one ends
    seen = bytearray(len(S))
    loops = []
    for s0 in range(len(S)):
        if seen[s0]:
            continue
        loop = []
        e = s0
        while not seen[e]:
            seen[e] = 1
            loop.append(e)
            e = nxt[e]
        if len(loop) >= 3:
            ix = np.array(loop)
            loops.append(np.stack([X[ix] - 1, Y[ix] - 1], 1))
    return loops


def _eid(e, ci, cj, w):
    """the id of a cell's edge: horizontal edges 2*(i*w+j), vertical ones 2*(i*w+j)+1"""
    if e == _T:
        return 2 * (ci * w + cj)
    if e == _B:
        return 2 * ((ci + 1) * w + cj)
    if e == _L:
        return 2 * (ci * w + cj) + 1
    return 2 * (ci * w + cj + 1) + 1


def _cross(f, e, ci, cj, iso):
    """where the level crosses a cell's edge"""
    if e in (_T, _B):
        i = ci if e == _T else ci + 1
        a0, a1 = f[i, cj], f[i, cj + 1]
        t = (iso - a0) / np.where(a1 == a0, 1e-6, a1 - a0)
        return cj + t, i.astype(np.float32)
    j = cj if e == _L else cj + 1
    a0, a1 = f[ci, j], f[ci + 1, j]
    t = (iso - a0) / np.where(a1 == a0, 1e-6, a1 - a0)
    return j.astype(np.float32), ci + t


def simplify(pts, eps=0.5, every=3):
    """fewer points on a closed contour: every `every`-th point, and every point where the line turns sharply"""
    n = len(pts)
    if n < 4 * every:
        return pts
    d1 = pts - np.roll(pts, 1, 0)
    d2 = np.roll(pts, -1, 0) - pts
    cr = np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0])
    dot = (d1 * d2).sum(1)
    turn = np.arctan2(cr, dot)
    keep = (np.arange(n) % every == 0) | (turn > 0.45)
    return pts[keep]


def _path_of(ctx, loops):
    """a path_fn that adds closed loops (in user units) to the current path"""
    def path():
        for lp in loops:
            ctx.move_to(float(lp[0][0]), float(lp[0][1]))
            for x, y in lp[1:].tolist():
                ctx.line_to(x, y)
            ctx.close_path()
    return path


# ---------------------------------------------------------------- the layer
FAR = 1e5             # a page bigger than any picture (device px)


def capture(ctx, draw, pad=24):
    """draw(ctx) on a layer of its own, plain (no manner, no hand-drawn line): (what draw returned, BGRA premultiplied
    float32 array, (x0, y0) in device px) or (result, None, None) when nothing was drawn. The layer covers what was
    drawn, plus `pad` px at 1080p."""
    rec = cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None)
    rc = cairo.Context(rec)
    rc.rectangle(-FAR, -FAR, 2 * FAR, 2 * FAR); rc.clip()       # an endless page has no clip_extents: a draw that cuts itself
    rc.set_matrix(ctx.get_matrix())                             # by them (a person sitting on the floor) drew nothing at all
    # drawn plain and clean (a mascot or a prop that draws with look.* is not styled twice): the manner comes after
    with C.hand(0, C.HAND['boil'], (0, 0), C.HAND['text']):
        res = look.plain(draw, rc)
    x, y, w, h = rec.ink_extents()
    if w <= 0 or h <= 0:
        return res, None, None
    p = pad * max(C.RS, 0.05)
    ctx.save(); ctx.identity_matrix()
    cx0, cy0, cx1, cy1 = ctx.clip_extents()
    ctx.restore()
    x0, y0 = int(math.floor(max(x - p, cx0 - p))), int(math.floor(max(y - p, cy0 - p)))
    x1, y1 = int(math.ceil(min(x + w + p, cx1 + p))), int(math.ceil(min(y + h + p, cy1 + p)))
    if x1 <= x0 or y1 <= y0:
        return res, None, None
    img = cairo.ImageSurface(cairo.FORMAT_ARGB32, x1 - x0, y1 - y0)
    ic = cairo.Context(img)
    ic.set_source_surface(rec, -x0, -y0)
    ic.paint()
    img.flush()
    a = np.ndarray((y1 - y0, x1 - x0, 4), np.uint8, img.get_data(), strides=(img.get_stride(), 4, 1)).astype(np.float32) / 255
    return res, a, (x0, y0)


# ---------------------------------------------------------------- materials
_Q = 32               # levels per channel when colours are counted


def _blend(c, a, b, eps=0.03):
    """does colour c lie on the way from colour a to colour b (an antialiased edge between the two)?"""
    d = b - a
    L = float(np.dot(d, d))
    if L < 1e-6:
        return False
    t = float(np.dot(c - a, d)) / L
    return 0.08 < t < 0.92 and np.linalg.norm(a + t * d - c) < eps


def materials(lay, merge=0.045, tone=0.05):
    """the flat areas of colour a character is made of: (labels (h, w) int, -1 outside; colours (k, 3) rgb;
    areas (k,)). Antialiased fringes go to a neighbour; a shade of a colour (the far side of a sleeve, a hair's
    sheen) joins its colour."""
    a = lay[..., 3]
    on = a >= 0.5
    lab = np.full(a.shape, -1, np.int32)
    ys, xs = np.nonzero(on)
    if not len(ys):
        return lab, np.zeros((0, 3), np.float32), np.zeros(0), []
    px = (lay[ys, xs, 2::-1] / a[ys, xs, None]).clip(0, 1)
    q = (px * (_Q - 0.001)).astype(np.int32)
    key = (q[:, 0] * _Q + q[:, 1]) * _Q + q[:, 2]
    cnt = np.bincount(key, minlength=_Q ** 3)
    present = np.nonzero(cnt)[0]
    sums = np.stack([np.bincount(key, weights=px[:, i], minlength=_Q ** 3)[present] for i in range(3)], 1)
    mean = sums / cnt[present][:, None]
    plab = oklab(mean)
    n = cnt[present]
    N = len(ys)
    centres = _gather([], mean, plab, n, max(8, 0.0006 * N), merge)
    # what the first colours leave unexplained (a shade spread thin over a gradient): counted again in coarser steps
    d = np.sqrt(((plab[:, None, :] - np.array([c[1] for c in centres], np.float32)[None]) ** 2).sum(-1)).min(1)
    far = d > 0.06
    if n[far].sum() > max(60, 0.004 * N):
        ck = (mean[far] * 7.999).astype(np.int32)
        k2 = (ck[:, 0] * 8 + ck[:, 1]) * 8 + ck[:, 2]
        n2 = np.bincount(k2, weights=n[far], minlength=512)
        pr = np.nonzero(n2)[0]
        m2 = np.stack([np.bincount(k2, weights=mean[far][:, i] * n[far], minlength=512)[pr] for i in range(3)], 1) / n2[pr][:, None]
        centres = _gather(centres, m2, oklab(m2), n2[pr], max(30, 0.002 * N), merge)
    cl = np.array([c[1] for c in centres], np.float32)
    binlab = _hair_bins(((plab[:, None, :] - cl[None]) ** 2).sum(-1).argmin(1).astype(np.int32), mean, centres)
    lut = np.zeros(_Q ** 3, np.int32)
    lut[present] = binlab
    lab[ys, xs] = lut[key]
    # a colour that is only the antialiased edge between two others (a thin fringe, nearly all border) goes
    edge = _border(lab)
    k = len(centres)
    nb = np.bincount(lab[edge & (lab >= 0)], minlength=k)
    na = np.bincount(lab[lab >= 0], minlength=k)
    drop = [j for j in range(k) if na[j] and nb[j] / na[j] > 0.6 and
            any(_blend(centres[j][1], centres[p][1], centres[q][1]) for p in range(k) for q in range(p + 1, k)
                if p != j and q != j and na[p] > na[j] and na[q] > na[j])]
    if drop:
        keep = [j for j in range(k) if j not in drop]
        centres = [centres[j] for j in keep]
        cl = cl[keep]
        binlab = _hair_bins(((plab[:, None, :] - cl[None]) ** 2).sum(-1).argmin(1).astype(np.int32), mean, centres)
        lut[present] = binlab
        lab[ys, xs] = lut[key]
    k = len(centres)
    lab = _mode(lab)
    # tones of one colour: a shade and its colour (the far side of a sleeve, a hair's sheen). Where two tones meet in a
    # soft gradient they become one material; where they meet at a sharp edge (an arm in front of its own sleeve's
    # torso) they stay two, of one family, so the edge can still be drawn
    fam = list(range(k))
    def root(p, i):
        while p[i] != i:
            p[i] = p[p[i]]; i = p[i]
        return i
    def join(p, i, j):
        ri, rj = root(p, i), root(p, j)
        if ri != rj:
            if centres[ri][2] < centres[rj][2]:
                ri, rj = rj, ri
            p[rj] = ri
    big = sorted(range(k), key=lambda i: -centres[i][2])
    roots_f = []
    for i in big:                                   # a colour joins the biggest colour it is a tone of (no chains)
        for r in roots_f:
            if tones(cl[r], cl[i], centres[r][0], centres[i][0]):
                fam[i] = r
                break
        else:
            roots_f.append(i)
    rgb = np.zeros(a.shape + (3,), np.float32)
    rgb[ys, xs] = px
    soft = _soft_borders(lab, rgb, [c[0] for c in centres])
    parent = list(range(k))
    for i, j in soft:
        if root(fam, i) == root(fam, j):
            join(parent, i, j)
    roots = []
    for i in range(k):
        if root(parent, i) not in roots:
            roots.append(root(parent, i))
    new = {r: m for m, r in enumerate(roots)}
    remap = np.array([new[root(parent, i)] for i in range(k)] + [-1], np.int32)
    lab = remap[lab]                               # -1 indexes the last entry: outside stays outside
    cols = np.array([centres[r][0] for r in roots], np.float32)     # a material's colour is its biggest tone's
    _exact(lab, rgb, a, cols)
    family = [min(m2 for m2, r2 in enumerate(roots) if root(fam, r2) == root(fam, r)) for r in roots]
    family = _hair_family(cols, family)
    return lab, cols, np.bincount(lab[lab >= 0], minlength=len(roots)), family


def _hair_family(cols, family):
    """the families again, with a person's hair one of its own: the hair on the head and the hair that hangs behind the
    neck, which figure.py paints toward the build's shade, are one colour in two tones, and neither is a tone of the
    trousers (an auburn is close to a red in shade: a red cap over brown lengths, and brown again from the side).
    Found by colour alone (hair_shades), so it holds from every side and in every frame"""
    from .figure import shadow_of
    k = len(cols)
    skins = [C.mixc(c, shadow_of(c), q)[:3] for m in range(k) if is_skin(cols[m]) for c in [tuple(map(float, cols[m])) + (1.0,)]
             for q in np.linspace(0.05, SHADED, 11)]
    arm = [bool(skins) and float(np.abs(np.array(skins) - cols[i]).max(1).min()) < 0.012 for i in range(k)]     # a far arm
    hair = {}
    for n, (tones_, worn) in enumerate(hair_shades()):
        near = np.abs(cols[:, None, :] - tones_[None]).max(-1) < 0.006           # a flat fill: a level or so
        got = [i for i in range(k) if near[i].any() and not arm[i] and i not in hair]
        if worn and not (near[:, 0].any() and near[:, 1:].any()):   # a colour some build wears as a shirt: only with a tone
            continue
        hair.update((i, n) for i in got)
    if not hair:
        return family
    key = [('hair', hair[i]) if i in hair else family[i] for i in range(k)]
    return [key.index(q) for q in key]


def _hair_bins(binlab, mean, centres):
    """each counted colour's label again, with a person's hair kept to itself: a bun that shows behind the crown, the
    curls and the shine are too small to be colours of their own, and went to the nearest garment (a lilac bun over a
    lilac shirt, a patch of skin in black hair)"""
    c0 = np.array([c[0] for c in centres])
    for tones_, _ in hair_shades():
        off = np.abs(c0 - tones_[0]).max(1)
        j = int(off.argmin())
        if off[j] < 0.012:
            own = np.abs(mean[:, None, :] - tones_[None, 1:]).max(-1).min(1) < 0.012
            far = np.abs(c0[binlab][:, None, :] - tones_[None]).max(-1).min(1) > 0.03       # (its lengths may have their own)
            binlab[own & far] = j
    return binlab


def hair_shades():
    """every hair colour of the cast in the tones figure.py paints it in: [(tones (n, 3) rgb, does some build wear that
    colour as a garment?)], the hair itself first"""
    if 'hair-shades' not in CACHE:
        from . import figure
        hx, worn = hair_names()
        sh = np.array(C.hexc('#1D2033')[:3], np.float32)
        out = []
        for h in sorted(hx - {'#1D2033'}):                  # (the shade itself has no tones)
            c = np.array(C.hexc(h)[:3], np.float32)
            lit = [c + (1 - c) * q for q in (.13, .16)] if figure.luma(C.hexc(h)) < .15 else []      # the curls of black hair
            out.append((np.array([c] + lit + [c * (1 - q) + sh * q for q in (.1, .22, .24, .25, .28, .3)]), h in worn))
        CACHE['hair-shades'] = out
    return CACHE['hair-shades']


def _exact(lab, rgb, a, cols, share=0.2):
    """a material's colour, made exact: the one colour most of its inner pixels have (a flat fill), so it is the same
    in every frame however the shading round it grows; a gradient with no such colour keeps its mean"""
    inner = (lab >= 0) & ~_border(lab) & (a >= 0.999)
    li = lab[inner].astype(np.int64)
    if not len(li):
        return
    c8 = (rgb[inner] * 255 + 0.5).astype(np.int64)
    key = (li << 24) | (c8[:, 0] << 16) | (c8[:, 1] << 8) | c8[:, 2]
    u, n = np.unique(key, return_counts=True)
    tot = np.bincount(li, minlength=len(cols))
    best = np.zeros(len(cols), np.int64)
    top = np.full(len(cols), -1, np.int64)
    m = u >> 24
    order = np.lexsort((-n, m))                      # by material, the most common colour first
    first = order[np.r_[True, m[order][1:] != m[order][:-1]]]
    best[m[first]] = n[first]
    top[m[first]] = u[first] & 0xFFFFFF
    for i in range(len(cols)):
        if top[i] >= 0 and best[i] >= share * tot[i]:
            cols[i] = ((top[i] >> 16) & 255, (top[i] >> 8) & 255, top[i] & 255)
            cols[i] /= 255.0


def tones(a, b, ra=None, rb=None):
    """are two colours tones of one colour: the same colour in shade (scaled down, the way figure.shadow_of darkens),
    in light (mixed toward white), or the same hue and strength lighter or darker? a, b in OKLab; ra, rb in rgb"""
    if ra is not None and rb is not None:
        ra, rb = np.asarray(ra[:3], np.float64), np.asarray(rb[:3], np.float64)
        lt, dk = (ra, rb) if ra.sum() >= rb.sum() else (rb, ra)
        s = float(np.dot(lt, dk) / max(np.dot(lt, lt), 1e-9))
        if 0.55 < s < 0.995 and np.abs(dk - s * lt).max() < 0.04 and lt.max() > 0.12:
            return True
        up = 1 - dk
        t = float(np.dot(lt - dk, up) / max(np.dot(up, up), 1e-9))
        if 0.02 < t < 0.6 and np.abs(lt - (dk + t * up)).max() < 0.035:
            return True
    ca, cb = math.hypot(float(a[1]), float(a[2])), math.hypot(float(b[1]), float(b[2]))
    if abs(float(a[0]) - float(b[0])) > 0.22:
        return False
    if ca < 0.025 and cb < 0.025:
        return abs(float(a[0]) - float(b[0])) < 0.16
    if ca < 0.025 or cb < 0.025:
        return False
    dh = abs((_hue(a) - _hue(b) + 180) % 360 - 180)
    return dh < 16 and 0.6 < ca / cb < 1.65


def _soft_borders(lab, rgb, cols):
    """pairs of labels whose border is a soft gradient: across it, the colour steps only a little of the way, and it is
    as long as the smaller of the two is wide (a few stray edge pixels made a brown shoe one with the arm above it)"""
    acc = {}
    side = np.sqrt(np.bincount(lab[lab >= 0], minlength=len(cols)))
    for A, B, CA, CB in ((lab[:, :-1], lab[:, 1:], rgb[:, :-1], rgb[:, 1:]), (lab[:-1, :], lab[1:, :], rgb[:-1, :], rgb[1:, :])):
        m = (A != B) & (A >= 0) & (B >= 0)
        if not m.any():
            continue
        i, j = A[m], B[m]
        d = np.abs(CA[m] - CB[m]).sum(1)
        lo, hi = np.minimum(i, j), np.maximum(i, j)
        key = lo * 4096 + hi
        u, inv = np.unique(key, return_inverse=True)
        sd = np.bincount(inv, weights=d)
        n = np.bincount(inv)
        for kk, s_, n_ in zip(u.tolist(), sd.tolist(), n.tolist()):
            t = acc.setdefault(kk, [0.0, 0])
            t[0] += s_; t[1] += n_
    out = []
    for kk, (s_, n_) in acc.items():
        i, j = kk // 4096, kk % 4096
        full = float(np.abs(np.asarray(cols[i]) - np.asarray(cols[j])).sum()) or 1e-6
        if s_ / n_ < 0.5 * full and n_ >= min(side[i], side[j]):
            out.append((i, j))
    return out


def _gather(centres, mean, plab, n, least, merge):
    """add the colours counted at least `least` times to the centres, most common first (the first of all whatever its
    count); a colour within `merge` of a centre joins it"""
    order = np.argsort(-n)
    for i in order.tolist():
        if n[i] < least and centres:         # something tiny still has one colour: its most common one
            break
        for c in centres:
            if np.linalg.norm(plab[i] - c[1]) < merge:
                w0 = c[2]
                c[0] = (c[0] * w0 + mean[i] * n[i]) / (w0 + n[i]); c[1] = (c[1] * w0 + plab[i] * n[i]) / (w0 + n[i]); c[2] = w0 + n[i]
                break
        else:
            centres.append([np.array(mean[i], np.float64), np.array(plab[i], np.float64), float(n[i])])
    return centres


def _border(lab):
    """pixels with a 4-neighbour of another label"""
    h, w = lab.shape
    P = np.pad(lab, 1, constant_values=-1)
    edge = np.zeros((h, w), bool)
    for dy, dx in ((0, 1), (1, 0), (2, 1), (1, 2)):
        edge |= P[dy:dy + h, dx:dx + w] != lab
    return edge


def _mode(lab):
    """at the borders between labels, each pixel takes the label most common in its 3x3 neighbourhood: the 1 px
    fringes of a blend go, and big areas are left alone"""
    P = np.pad(lab, 1, constant_values=-1)
    ys, xs = np.nonzero(_border(lab) & (lab >= 0))
    if not len(ys):
        return lab
    nb = np.stack([P[ys + dy, xs + dx] for dy in range(3) for dx in range(3)], 1)       # (n, 9)
    votes = (nb[:, :, None] == nb[:, None, :]).sum(1)                                      # (n, 9)
    votes[nb < 0] = -1
    best = nb[np.arange(len(ys)), votes.argmax(1)]
    out = lab.copy()
    out[ys, xs] = best
    return out


def _last_on(m, axis, rev=False):
    """for every pixel, how far back along an axis the nearest pixel of the mask is (itself included; large if none)"""
    n = m.shape[axis]
    idx = np.arange(n, dtype=np.float32).reshape((-1, 1) if axis == 0 else (1, -1))
    if rev:
        m = np.flip(m, axis)
    last = np.maximum.accumulate(np.where(m, idx, -1e9), axis=axis)
    d = idx - last
    return np.flip(d, axis) if rev else d


def faces_of(lab, cols, reach=None):
    """the materials that hold a face: a skin-coloured material round small darker marks (eyes, a mouth) on all four
    sides. A brown shoe or brown trousers have the colour of a skin but no face, so only the face's own material and
    its tones are drawn as skin. Returns a set of material indices (empty when no face shows: a head seen from behind)"""
    k = len(cols)
    on = lab >= 0
    if not on.any():
        return set()
    ys = np.nonzero(on.any(1))[0]
    r = reach or max(6.0, 0.06 * (ys[-1] - ys[0] + 1))
    L = oklab(cols)[:, 0]
    out = set()
    for m in range(k):
        if not is_skin(cols[m]):
            continue
        M = lab == m
        if M.sum() < 50:
            continue
        enc = ~M & on
        for axis in (0, 1):
            enc &= (_last_on(M, axis) <= r) & (_last_on(M, axis, rev=True) <= r)
        dark = np.zeros(k + 1, bool)
        dark[:k] = L < L[m] - 0.15
        marks = enc & dark[lab]
        if marks.sum() >= max(12, 0.004 * M.sum()):
            out.add(m)
    return out


def rim_share(lab, k):
    """for each label, the share of its border pixels that look out of the silhouette"""
    h, w = lab.shape
    P = np.pad(lab, 1, constant_values=-1)
    out_ = np.zeros((h, w), bool)
    bord = np.zeros((h, w), bool)
    for dy, dx in ((0, 1), (1, 0), (2, 1), (1, 2)):
        nb = P[dy:dy + h, dx:dx + w]
        out_ |= nb < 0
        bord |= nb != lab
    on = lab >= 0
    nb_ = np.bincount(lab[bord & on], minlength=k).astype(np.float64)
    no = np.bincount(lab[out_ & on], minlength=k).astype(np.float64)
    return no / np.maximum(nb_, 1)


def adjacency(lab, k):
    """{(i, j): px of border} between labels that touch (i < j)"""
    out = {}
    for a, b in ((lab[:, :-1], lab[:, 1:]), (lab[:-1, :], lab[1:, :])):
        m = (a != b) & (a >= 0) & (b >= 0)
        if not m.any():
            continue
        lo, hi = np.minimum(a[m], b[m]), np.maximum(a[m], b[m])
        pairs, n = np.unique(lo * k + hi, return_counts=True)
        for p, c in zip(pairs.tolist(), n.tolist()):
            out[(p // k, p % k)] = out.get((p // k, p % k), 0) + c
    return out


def _shift(a, dy, dx, fill):
    """a moved by (dy, dx), the new edge filled"""
    h, w = a.shape
    out = np.full_like(a, fill)
    out[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = a[max(0, -dy):h + min(0, -dy), max(0, -dx):w + min(0, -dx)]
    return out


def opened(lab, r=3):
    """the labels with every part thinner than 2r+1 px taken out (-1): a hair's sheen, a seam, a lace. Two materials
    touch only where both are thick, so a thin stroke that happens to share a colour does not count"""
    same = lab >= 0
    for d in range(1, r + 1):                       # 2r+1 in a row across, then down: the square is one label
        same = same & (_shift(lab, 0, d, -2) == lab) & (_shift(lab, 0, -d, -2) == lab)
    core = same.copy()
    for d in range(1, r + 1):
        core &= _shift(same, d, 0, False) & _shift(same, -d, 0, False) & (_shift(lab, d, 0, -2) == lab) & (_shift(lab, -d, 0, -2) == lab)
    E = np.where(core, lab, -2)
    keep = core.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dy or dx:
                keep |= _shift(E, dy, dx, -2) == lab
    return np.where(keep, lab, -1)


# ---------------------------------------------------------------- inks
SKIN = dict(hue=(38.0, 75.0), chroma=(0.03, 0.115), L=(0.3, 0.93))   # what reads as skin (OKLab), and the range
SKIN_L = (0.38, 0.89)                                                   # of the cast's skins, darkest to lightest
EXACT = 0.03          # a material this close to a brand colour is that colour (a mascot in 'accent' stays 'accent')
CLASH = 0.12          # how much further an ink may be than the nearest, to keep two touching materials apart
TOUCH = 12            # px at 1080p of shared edge before two parts in one ink get a seam between them
PUSH = 0.05           # a part this big a share of the character keeps other colours off its ink (smaller ones never
                      # do: a sole that shows in some frames of a walk must not repaint the trousers in those frames)
SKINLIKE = 0.3        # how much further a garment's ink may be, to keep off an ink that reads as skin
VIVID = 0.12          # OKLab chroma from which a part is a vivid garment, kept off every ink that reads as skin
SEAM = 1.6            # px at 1080p: where two parts printed in one ink touch, a gap of the page this wide between them


def _hue(L):
    return math.degrees(math.atan2(float(L[2]), float(L[1]))) % 360


def is_skin(rgb):
    """does a colour read as skin (any of the cast's skins, light to dark)?"""
    L = oklab(np.asarray(rgb[:3], np.float32))
    ch = math.hypot(float(L[1]), float(L[2]))
    return SKIN['L'][0] <= L[0] <= SKIN['L'][1] and SKIN['chroma'][0] <= ch <= SKIN['chroma'][1] \
        and SKIN['hue'][0] <= _hue(L) <= SKIN['hue'][1]


def skin_ramp():
    """the brand's skins from dark to light: [(name, rgba)]. Its own 'skin' is the light end; the dark end is the
    brand's warm colour nearest a skin (often 'wood'), or else the skin printed over a little of the ink; the middle
    step is the two printed over each other. A name 'a+b' is an overprint of two brand colours."""
    s = S()
    key = ('skin', tuple(sorted((n, tuple(c)) for n, c in s.colors.items())))
    if key not in CACHE:
        CACHE[key] = _skin_ramp(s)
    return CACHE[key]


def _skin_ramp(s):
    pal = palette()
    light = ('skin', s.colors['skin']) if 'skin' in s.colors else None
    warm = []
    for n, c in pal:
        L = oklab(np.array(c[:3]))
        ch = math.hypot(float(L[1]), float(L[2]))
        h = _hue(L)
        score = min(abs(h - 55), 360 - abs(h - 55)) / 40 + abs(ch - 0.08) / 0.08
        if ch >= 0.03 and L[0] > 0.3:
            warm.append((score, float(L[0]), n, c))
    warm.sort()
    if light is None:
        if not warm or warm[0][0] > 1.6:
            return [min(pal, key=lambda nc: abs(float(oklab(np.array(nc[1][:3]))[0]) - 0.7))]
        light = (warm[0][2], warm[0][3])
    Ll = float(oklab(np.array(light[1][:3]))[0])
    dark = [w for w in warm if w[1] < Ll - 0.12 and w[2] != light[0]]
    quant = quantised()
    deep = min(pal, key=lambda nc: float(oklab(np.array(nc[1][:3]))[0]))
    over = C.mixc(light[1], deep[1], 0.45)
    if dark and dark[0][0] < 1.6:                   # a warm ink of the brand near a skin (often 'wood')
        d = (dark[0][2], dark[0][3])
    elif not quant and float(oklab(np.array(over[:3]))[0]) < Ll - 0.1 and _style.contrast(over, s.bg) >= SINK:
        d = (f"{light[0]}+{deep[0]}", over)          # the skin printed over a little of the deepest ink
    elif dark and dark[0][0] < 3.2:
        d = (dark[0][2], dark[0][3])
    else:
        return [light]
    if quant:
        return [d, light]
    mid = (f"{light[0]}+{d[0]}", C.mixc(light[1], d[1], 0.5))
    return [d, mid, light]


def quantised():
    """does the brand's finish snap every pixel to a palette (pixel art, teletext, stitches, bricks)? Then a character
    is drawn in the brand's exact inks, which the finish keeps"""
    for st in S().finish:
        if not isinstance(st, str) and st[0] in ('pixelate', 'stitch', 'knit', 'studs', 'spray') and st[1].get('colors'):
            return True
    return False


def _skin_pick(L, ramp):
    t = C.clamp((L - SKIN_L[0]) / (SKIN_L[1] - SKIN_L[0]))
    return ramp[int(round(t * (len(ramp) - 1)))]


def inks(cols, areas, adj, mode='brand', pull=0.35, family=None, rim=None, border=None, faces=None, keyed=False, hair=()):
    """the colour each material is drawn in: [(name, rgba, skin?)]. 'brand': the nearest ink of the brand, where near
    black is kept for the darkest things and the paper for the lightest, a skin takes the brand's skin of its depth,
    the tones of one colour (family) share one ink, and no part prints in the ink of a big part (PUSH: the hair, the
    skin, the top, the trousers) of another colour when an ink nearly as near is free; 'toward': its own colour pulled
    `pull` of the way to that ink (name None); 'one': all in the ink (a silhouette). rim: the share of each
    material's edge on the silhouette; a material that is mostly edge and would sink into the page takes the nearest
    ink that stands out from it (a dark coat on a dark board). faces: the materials that hold a face (faces_of);
    when given, only they and their tones are skin. keyed: every part gets a key line that stands out from the page
    (a print on paper), so a part in the page's own colour still reads. hair: materials that hold hair (hair_of): they
    and their tones keep their value class even where it sinks into the page (_plan then rims them). adj and border
    are not used (kept for callers)."""
    s = S()
    k = len(cols)
    if mode == 'one':
        return [('ink', s.ink, False)] * k
    family = list(range(k)) if family is None else family
    pal = palette()
    names = [n for n, _ in pal]
    P = np.array([c[:3] for _, c in pal], np.float32)
    PL = oklab(P)
    L = oklab(cols)
    ramp = skin_ramp()
    darkest = int(np.argmin(PL[:, 0]))
    lightest = int(np.argmax(PL[:, 0]))
    w = np.array([1.0, 1.6, 1.6], np.float32)
    d = (((L[:, None, :] - PL[None]) * w) ** 2).sum(-1)
    exact = [int(np.argmin(d[i])) if np.sqrt(d[i].min()) < EXACT else None for i in range(k)]
    fams = {}
    for i in range(k):
        fams.setdefault(family[i], []).append(i)
    head = {f: _head(m, areas, L) for f, m in fams.items()}     # a family's ink is its own colour's (not a shade's)
    if not faces:                                   # no face seen (from behind, or drawn small): a skin is its own colour
        faces = {head[f] for f in fams if is_skin(cols[head[f]])}
    face = _face_tones(cols, family, faces)
    skin = [is_skin(cols[head[family[i]]]) and exact[i] is None and face[i] for i in range(k)]
    # a colour that must leave its own lightness (it would sink into the page) keeps its hue first: navy trousers on
    # a navy page go the brand's blue-grey, not its olive, which is nearer in lightness only
    dh = (((L[:, None, :] - PL[None]) * np.array([0.35, 1.6, 1.6], np.float32)) ** 2).sum(-1)
    for dd in (d, dh):
        dd[L[:, 0] > 0.36, darkest] += 10           # the darkest ink only for what is near black
        dd[L[:, 0] < 0.78, lightest] += 10          # the lightest only for what is near white
    sinks = np.array([_style.contrast(c, s.bg) < SINK for _, c in pal])
    choice = [None] * k
    for i in range(k):                              # exact colours and skins first: the rest keep clear of them
        if exact[i] is not None:
            choice[i] = names[exact[i]], pal[exact[i]][1]
        elif skin[i]:
            choice[i] = _skin_pick(float(L[head[family[i]], 0]), ramp)
            feat = pal[darkest][1]
            if mode == 'brand' and _style.contrast(choice[i][1], feat) < FEATURE_MIN:
                # a face must read: its skin stands FEATURE_MIN from the ink of its eyes (the darkest ink)
                ok = [(n, c) for n, c in ramp + [nc for nc in pal if is_skin(nc[1])]    # a skin, never a blue face
                      if _style.contrast(c, feat) >= FEATURE_MIN]
                if ok:
                    choice[i] = min(ok, key=lambda nc: abs(float(oklab(np.array(nc[1][:3], np.float32))[0]) - float(L[i, 0])))
    tot = float(sum(areas)) or 1.0
    big = {f for f, ms in fams.items() if sum(areas[m] for m in ms) >= PUSH * tot}

    # the inks this character's skin is printed in (and any ink close to one): a garment keeps off them
    worn = [oklab(np.array(choice[i][1][:3], np.float32)) for i in range(k) if skin[i] and choice[i] is not None]
    skinlike = np.array([is_skin(pal[j][1]) and any(np.linalg.norm(PL[j] - q) < 0.1 for q in worn)
                         for j in range(len(pal))]) if worn else np.zeros(len(pal), bool)
    # and a vivid garment (a red or pink shirt) keeps off every ink that reads as skin, so it never prints as a bare
    # torso; hair, browns and greys may still take a brown ink
    skinish = np.array([is_skin(c) for _, c in pal]) if worn else np.zeros(len(pal), bool)
    vivid = np.hypot(L[:, 1], L[:, 2]) >= VIVID
    hairf = {family[i] for i in hair}
    cls = np.array([value_class(v) for v in PL[:, 0]])

    def pick(i, f, edge):
        # a garment keeps off an ink that reads as skin, where the character has skin (a red shirt on a red wall
        # must not turn the colour of an arm)
        base = dh[i] if edge and sinks[int(np.argmin(d[i]))] else d[i]
        keep = skinlike | (skinish & bool(vivid[i]))
        di = base + (sinks * 10 if edge else 0) + (keep * SKINLIKE if not skin[i] else 0)
        if f in hairf:                              # hair keeps its value class: black hair is never printed grey
            di = di + 10 * (cls != value_class(float(L[i, 0])))
        ranked = np.argsort(di)
        j0 = ranked[0]
        got = names[j0], pal[j0][1]
        rule = [o for o in range(k) if family[o] in big and o == head[family[o]] and choice[o] is not None]
        skin_by = any(skin[o] and choice[o][0] == names[j0] for o in rule)
        for j in ranked:
            if di[j] > di[j0] + (0.6 if skin_by else CLASH):           # never a shirt in its wearer's skin
                break
            clash = any(choice[o][0] == names[j] and family[o] != f and np.linalg.norm(L[i] - L[o]) > 0.08 for o in rule)
            if not clash:
                return names[j], pal[j][1]
        return got
    # the big parts first, the surest first: chosen by colour alone, so a hand that passes over the trousers in one
    # frame of a walk does not repaint them (where two parts in one ink touch, the plan cuts a seam between them)
    for f in sorted(fams, key=lambda f: (f not in big, float(np.sqrt(d[head[f]].min())))):
        i = head[f]
        edge = rim is not None and max(rim[m] for m in fams[f]) > RIM and not keyed and f not in hairf
        if choice[i] is None:
            choice[i] = pick(i, f, edge)
        # the tones of a part go toward one ink: the far leg is the same trousers, the far shoe the same pair (a yellow
        # shoe beside an orange one). A deep tone of a face's colour that is no face (a brown shoe under a tan face) has
        # an ink of its own
        for m in fams[f]:
            if choice[m] is None:
                choice[m] = choice[i] if face[m] == face[i] else pick(m, f, edge)
    looks = [skin[i] or (is_skin(cols[head[family[i]]]) and face[i]) for i in range(k)]   # drawn as skin (an exact 'skin' too)
    if mode == 'brand':
        return [(n, c, looks[i]) for i, (n, c) in enumerate(choice)]
    out = []
    sk = [oklab(np.array(choice[i][1][:3], np.float32)) for i in range(k) if skin[i]]
    near_skin = [any(np.linalg.norm(PL[j] - q) < 0.12 for q in sk) for j in range(len(pal))]   # never a shirt in skin
    for i, (n, c) in enumerate(choice):
        if exact[i] is not None:
            out.append((n, c, looks[i]))
            continue
        kk = pull * (0.6 if skin[i] else 1.0)
        mixed = tuple(float(cols[i][j] * (1 - kk) + c[j] * kk) for j in range(3)) + (1.0,)
        if rim is not None and max(rim[m] for m in fams[family[i]]) > RIM and _style.contrast(mixed, s.bg) < SINK \
                and not skin[i] and family[i] not in hairf:
            # it would vanish into the page: the same colour, lighter or darker until it stands out (white shoes on
            # a cream page go a light grey, not green); failing that, toward an ink that stands out
            ends = (pal[int(np.argmin(PL[:, 0]))][1], pal[int(np.argmax(PL[:, 0]))][1])    # the brand's darkest, lightest
            shift = [(k2, C.mixc(mixed, end, k2)) for k2 in (0.1, 0.2, 0.3, 0.4, 0.5) for end in ends]
            ok = [m2 for k2, m2 in shift if _style.contrast(m2, s.bg) >= SINK]
            nb = min((j for j in range(len(pal)) if not sinks[j] and not near_skin[j]), key=lambda j: d[i, j], default=None)
            if ok:
                mixed = ok[0]
            elif nb is not None:
                mixed = tuple(float(cols[i][j] * 0.25 + pal[nb][1][j] * 0.75) for j in range(3)) + (1.0,)
        out.append((None, legible(mixed) if skin[i] else mixed, skin[i]))
    return out


SHADED = 0.3            # the deepest a skin's own shadow goes on the way to figure.shadow_of (figure's farShade, and a little)


def _face_tones(cols, family, faces):
    """for each material: may it be skin? Every one when there is no skin at all; else a face's material, a colour within
    a hair of it, its light shades (the far hand, the shadow under the chin) and the skin's own shadow as figure.py
    paints it (the far arm: figure.shadow_of, up to SHADED of the way), never another deep tone (a brown shoe)"""
    from .figure import shadow_of
    k = len(cols)
    if not faces:
        return [True] * k
    L = oklab(cols)
    ramps = np.array([C.mixc(c, shadow_of(c), q)[:3] for f in faces for c in [tuple(map(float, cols[f][:3])) + (1.0,)]
                      for q in np.linspace(0, SHADED, 9)], np.float32)
    ramps = oklab(ramps)
    out = []
    for i in range(k):
        near = min(float(np.linalg.norm(L[f] - L[i])) for f in faces)
        shade = min((abs(float(L[f, 0] - L[i, 0])) for f in faces if family[f] == family[i]), default=1.0)
        dark = float(np.linalg.norm(ramps - L[i], axis=1).min())
        out.append(i in faces or near < 0.05 or shade < 0.1 or dark < 0.03)
    return out


def _head(members, areas, L, small=0.35):
    """the tone a family of tones is named after: its lightest (the shades are the far side of it), unless that is a
    small sheen, when it is the biggest. Chosen by colour, so it does not change when the far leg is the bigger"""
    big = max(members, key=lambda i: areas[i])
    light = max(members, key=lambda i: L[i, 0])
    return light if areas[light] >= small * areas[big] else big


def legible(col):
    """a skin colour, lifted a little if the brand's finish would swallow the face drawn in it (a dark face through a
    photocopy goes solid black): the least step toward the paper (at most LIFT[-1]) at which its eyes and mouth,
    through the finish, stand from the skin as well as they do on the brand's light skin (or FEATURE_MIN, figure.py's
    floor for a face, if that is less). A dark face stays darker than a light one. Probed once per brand and colour"""
    s = S()
    if not s.finish:
        return col
    brand = (repr(s.finish), tuple(sorted((n, tuple(c)) for n, c in s.colors.items())))
    key = ('legible', brand, tuple(int(v * 255 + 0.5) for v in col[:3]))
    if key not in CACHE:
        from . import figure
        rk = ('legible-ref', brand)
        if rk not in CACHE:
            CACHE[rk] = _face_contrast(s, [s.colors.get('skin', (0.93, 0.8, 0.7, 1.0))])[0]
        target = min(figure.FEATURE_MIN, 0.85 * CACHE[rk])
        steps = [C.mixc(col, s.paper, k) for k in LIFT]
        got = _face_contrast(s, steps)
        ok = [n for n, g in enumerate(got) if g >= target]
        CACHE[key] = steps[ok[0]] if ok else steps[int(np.argmax(got))]
    return CACHE[key]


LIFT = (0.0, 0.08, 0.16, 0.24, 0.32, 0.4)


def _face_contrast(s, skins):
    """how far a face's eyes and mouth stand from each skin once the brand's finish is laid over (WCAG ratio)"""
    from . import finish as fin
    feat = min((c for _, c in palette()), key=lambda c: -_style.contrast(c, (1, 1, 1, 1)))      # the darkest ink
    pw, h = 96, 140
    w = pw * len(skins)
    img, c = _surface(w, h)
    c.set_source_rgba(*s.bg); c.paint()
    mask, mc = _surface(w, h)
    for n, sk in enumerate(skins):
        x = n * pw + 12
        c.rectangle(x, 20, 72, 100); C.fill(c, sk)
        for cc, colr in ((c, feat), (mc, (1, 1, 1, 1))):
            for ex in (x + 22, x + 50):
                cc.arc(ex, 52, 5, 0, 2 * math.pi); C.fill(cc, colr)
            cc.rectangle(x + 24, 84, 24, 4); C.fill(cc, colr)
    rs, t = C.RS, C.T
    try:
        C.RS = 1.0
        out = fin.apply(_arr(img), 0.5)
    finally:
        C.RS, C.T = rs, t
    fm = _alpha(_arr(mask)) > 0.5
    near = _dilate(fm, 4)
    lumap = 0.2126 * _lin(out[..., 2] / 255) + 0.7152 * _lin(out[..., 1] / 255) + 0.0722 * _lin(out[..., 0] / 255)
    lum = lambda a: float((0.2126 * _lin(a[:, 2] / 255) + 0.7152 * _lin(a[:, 1] / 255) + 0.0722 * _lin(a[:, 0] / 255)).mean())
    got = []
    for n in range(len(skins)):
        x = n * pw + 12
        box = np.zeros((h, w), bool); box[26:114, x + 6:x + 66] = True
        lf = lum(out[box & fm][:, :3].astype(np.float32))
        lk = lum(out[box & ~near][:, :3].astype(np.float32))
        # a speckled finish (toner, grain) hides a feature in its noise: the feature must also clear the skin's
        # spread, seen a little soft (as at viewing size)
        soft = blur(lumap.astype(np.float32), 2)
        spread = float(soft[box & ~near].std())
        k = (max(lf, lk) + 0.05) / (min(lf, lk) + 0.05)
        got.append(k if abs(float(soft[box & fm].mean()) - float(soft[box & ~near].mean())) >= 2.0 * spread else min(k, 1.0))
    return got


FEATURE_MIN = 1.9     # a face's eyes against its skin, as figure.FEATURE_MIN (a skin ink darker than this goes blank)

SINK = 1.6            # a colour with less contrast than this against the page sinks into it (WCAG ratio)
RIM = 0.06            # a material with more than this share of its edge on the silhouette is seen against the page
                      # (low, so a sleeve that the swinging arm uncovers does not change colour from frame to frame)


VALUE = (0.45, 0.75)  # OKLab L that parts dark from mid and mid from light: hair keeps its class (black hair on a dark
                      # page was printed grey and read as grey-haired)
HAIR = dict(keep=True, rim=3.0)   # keep: hair keeps its value class (off only for the self-test); rim: px at 1080p of
                      # the light rim that parts hair kept dark from a dark page (at least a pixel finish's cell)
HAIR_OPTS = {'chrome': dict(shine=0.25, shade=-0.35)}     # a manner's options while it draws hair (shade: its fill darker): a chrome mirror's sky lit black
                      # hair silver


def value_class(L):
    """0 dark, 1 mid, 2 light: the class of an OKLab lightness (VALUE)"""
    return int(L >= VALUE[0]) + int(L >= VALUE[1])


def hair_names():
    """(every hair colour of the cast, every colour a build wears), as sets of hex strings: figure.HAIR and the builds"""
    from . import figure
    hx, worn = set(figure.HAIR.values()), set()
    for b in figure.STYLES.values():
        p = b.get('palette') or {}
        if p.get('hair'):
            hx.add(p['hair'])
        worn |= {p[key] for key in ('shirt', 'trousers', 'shoe', 'belt', 'sole') if p.get(key)}
    return hx, worn


def hair_colours():
    """the dark colours people's hair is drawn in (figure.HAIR's and each cast build's darker than VALUE[0]), less any
    a build also wears (a navy that is one build's hair and another's trousers is a garment), as rgb rows. Only dark
    hair: grey hair printed white still reads as grey hair, black hair printed grey does not"""
    if 'hair-colours' not in CACHE:
        hx, worn = hair_names()
        rgb = [C.hexc(h)[:3] for h in sorted(hx - worn)]
        rgb = [c for c in rgb if oklab(np.array([c], np.float32))[0, 0] < VALUE[0]]
        CACHE['hair-colours'] = np.array(rgb, np.float32).reshape(-1, 3)
    return CACHE['hair-colours']


def hair_of(lab, lay, k, only=None):
    """the materials that hold a person's dark hair: those with a share of their pixels in a hair colour
    (hair_colours, to within 2/255). Found by colour alone, as every ink is, so it is the same in every frame and
    from behind. only: the materials worth asking about (default all)"""
    hc = hair_colours()
    on = lab >= 0 if only is None else np.isin(lab, sorted(only))
    if not len(hc) or not on.any():
        return set()
    ys, xs = np.nonzero(on)
    a = lay[ys, xs, 3:4]
    px = (lay[ys, xs, 2::-1] / np.maximum(a, 1e-6)).clip(0, 1)
    near = np.zeros(len(ys), bool)
    for c in hc:
        near |= np.abs(px - c).max(-1) < 0.008
    li = lab[ys, xs]
    tot = np.bincount(li, minlength=k)
    got = np.bincount(li[near], minlength=k)
    return {i for i in range(k) if got[i] >= max(30.0 * C.RS * C.RS, 0.02 * tot[i])}


def hair_rim(col, brand=False):
    """the colour of the rim that parts hair kept in its value class from a page it sinks into: the manner's line where
    it stands out from both, else (brand=True: the nearest of the brand's inks to) the hair taken toward the brand's
    lightest ink (dark hair on a dark page: a rim light) or its darkest (light hair on a light page)"""
    s = S()
    lc = line_colour()
    if _style.contrast(lc, s.bg) >= SINK and _style.contrast(lc, col) >= SINK:
        return lc
    pal = [c for _, c in palette() if not is_skin(c)]
    light = (max if _style.luminance(col) <= _style.luminance(s.bg) else min)(pal, key=_style.luminance)
    lit = 2.5                                       # a rim light: clearly apart from the page, not a line just over SINK
    want = next((C.mixc(col, light, k) for k in (0.35, 0.45, 0.55, 0.65, 0.8) if _style.contrast(C.mixc(col, light, k), s.bg) >= lit), light)
    if not brand:
        return want
    ok = [c for c in pal if _style.contrast(c, s.bg) >= lit and _style.contrast(c, col) >= lit] or [light]
    wl = oklab(np.array([want[:3]], np.float32))[0]
    return min(ok, key=lambda c: float(np.linalg.norm(oklab(np.array([c[:3]], np.float32))[0] - wl)))


def allowed():
    """every colour a limited-ink manner may print a character in: the brand's inks and its skin overprints"""
    return [c for _, c in palette()] + [c for _, c in skin_ramp()]


# ---------------------------------------------------------------- pieces
def _area(lp):
    x, y = lp[:, 0], lp[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def _inside(pt, lp):
    """is a point inside a closed loop (even-odd ray test)"""
    x, y = pt
    xs, ys = lp[:, 0], lp[:, 1]
    xn, yn = np.roll(xs, -1), np.roll(ys, -1)
    m = (ys > y) != (yn > y)
    xc = xs[m] + (y - ys[m]) * (xn[m] - xs[m]) / (yn[m] - ys[m])
    return int((xc > x).sum()) % 2 == 1


def pieces(mask, eps=0.45):
    """the connected pieces of a mask, traced: [(outer loop, [holes], area px, thickness px)] in the mask's pixels"""
    f = _smooth121(mask.astype(np.float32))
    loops = [simplify(lp, eps) for lp in trace(f, 0.5)]
    loops = [lp for lp in loops if len(lp) >= 3]
    if not loops:
        return []
    ar = [_area(lp) for lp in loops]
    sign = 1 if max(ar, key=abs) > 0 else -1          # the largest loop is an outside one
    outs = [(lp, a * sign) for lp, a in zip(loops, ar) if a * sign > 0]
    holes = [lp for lp, a in zip(loops, ar) if a * sign <= 0]
    res = [[o, [], a] for o, a in sorted(outs, key=lambda oa: -oa[1])]
    for h in holes:
        pt = h[0]
        for r in sorted(res, key=lambda r: r[2]):     # the smallest outside loop that holds it
            if _inside(pt, r[0]):
                r[1].append(h)
                break
    out = []
    for o, hs, a in res:
        a_net = a - sum(abs(_area(h)) for h in hs)
        per = sum(float(np.hypot(*np.diff(np.vstack([lp, lp[:1]]), axis=0).T).sum()) for lp in [o] + hs)
        out.append((o, hs, a_net, 2 * a_net / max(per, 1e-6)))
    return out


# ---------------------------------------------------------------- the entry point
LINE = 4.0            # px at 1080p: a darker part thinner than this is a drawn line (a seam, a crease, a brow)


def line_colour():
    """the colour the manner draws a detail line in (what look.ink strokes with), found by drawing one"""
    s = S()
    key = ('line', s.manner, tuple(sorted((n, tuple(c)) for n, c in s.colors.items())))
    if key not in CACHE:
        img = cairo.ImageSurface(cairo.FORMAT_ARGB32, 96, 48)
        c = cairo.Context(img)
        rs, C.RS = C.RS, 1.0
        try:
            look.ink(c, lambda: (c.move_to(10, 24), c.line_to(86, 24)), lw=8)
        finally:
            C.RS = rs
        img.flush()
        a = np.ndarray((48, 96, 4), np.uint8, img.get_data(), strides=(img.get_stride(), 4, 1)).astype(np.float32)
        i = np.unravel_index(np.argmax(a[..., 3]), a.shape[:2])
        px = a[i]
        CACHE[key] = (px[2] / max(px[3], 1), px[1] / max(px[3], 1), px[0] / max(px[3], 1), 1.0) if px[3] > 0 else s.ink
    return CACHE[key]


def _measuring(ctx):
    return C.LOG is not None or not isinstance(ctx.get_target(), cairo.ImageSurface)


def _shadow(ctx, path_fn):
    """the brand's hard shadow under a whole silhouette, as look.block casts it under one shape"""
    s = S()
    if not (s.shadow[0] or s.shadow[1]):
        return
    k = look._k(ctx)
    f = C.RS * k ** 0.5
    dx, dy = ctx.device_to_user_distance(s.shadow[0] * f, s.shadow[1] * f)
    ctx.save(); ctx.translate(dx, dy); ctx.new_path(); path_fn()
    C.src(ctx, s.shadow_color)
    if s.outline:
        ctx.set_line_width(2 * look.line_w(ctx)); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.fill(); ctx.restore()


def _soft_shadow(ctx, path_fn, lift, dark=0.28, n=5):
    """one soft contact shadow under the whole silhouette (where the parts cast none on each other)"""
    s = S()
    k = look._k(ctx)
    f = C.RS * k ** 0.5
    u = abs(ctx.device_to_user_distance(1.0, 0.0)[0]) or 1.0
    for i in range(n, 0, -1):
        dx, dy = ctx.device_to_user_distance(lift * 0.5 * f, lift * f)
        ctx.save(); ctx.translate(dx, dy); ctx.new_path(); path_fn()
        C.src(ctx, C.alpha(s.shadow_color, dark / n * 1.2)); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_width(14.0 * i / n * 2 * u * k ** 0.5); ctx.stroke_preserve(); ctx.fill()
        ctx.restore()


def character(ctx, draw, at=None, manner=None, seed=0, treat=None):
    """Draw a character (any draw(ctx) function: figure.person, animals.animal, mascots.mascot, robots.robot, a prop)
    in the brand's manner. at=(x, y) is a point that travels with it (its feet), in the current units: hatching, grain
    and rough edges are laid from there, so they ride along when it walks. Returns what draw returned."""
    if _measuring(ctx):
        return draw(ctx)
    tr = treatment(manner) if treat is None else treat
    res, lay, org = capture(ctx, draw)
    if lay is None:
        return res
    t0 = time.perf_counter()
    plan = _plan(ctx, lay, org, tr, at)
    _paint(ctx, plan, tr, at)
    CACHE['last_ms'] = (time.perf_counter() - t0) * 1000
    return res


def _plan(ctx, lay, org, tr, at):
    """what to draw: the silhouette, and every piece with its ink and its role (block, line or detail)"""
    lab, cols, areas, family = materials(lay)
    k = len(cols)
    plan = dict(sil=[], pieces=[], cols=cols)
    if k == 0:
        return plan
    adj = adjacency(lab, k)
    ob = opened(lab)
    blen = np.bincount(ob[_border(ob) & (ob >= 0)], minlength=k)
    rims = rim_share(lab, k)
    args = (cols, areas, adjacency(ob, k), tr['inks'], tr.get('pull', 0.35), family, rims, blen)
    kw = dict(faces=faces_of(lab, cols), keyed=keyed(tr))
    ink = inks(*args, **kw)
    Lk = oklab(cols)[:, 0]
    moved = [i for i in range(k) if value_class(float(Lk[i])) != value_class(float(oklab(np.array([ink[i][1][:3]], np.float32))[0, 0]))]
    bg = S().bg
    dark = {i for i in range(k) if value_class(float(Lk[i])) == 0}     # hair is dark: only a dark part may hold it
    sunk = [i for i in range(k) if rims[i] > RIM and _style.contrast(ink[i][1], bg) < SINK]
    ask = dark if tr['manner'] in HAIR_OPTS else dark & set(moved + sunk)
    hair = hair_of(lab, lay, k, ask) if HAIR['keep'] and ask else set()
    kept = hair & set(moved)
    if kept:                                            # hair that would leave its value class keeps it, and a rim
        ink = inks(*args, hair=kept, **kw)              # parts it from the page
    plan['hair'] = [m_ for m_ in range(k) if family[m_] in {family[h_] for h_ in hair}]
    m = ctx.get_matrix()
    inv = cairo.Matrix(*m); inv.invert()
    ax, ay = (0.0, 0.0) if at is None else at
    ox, oy = org

    def user(lp):                                       # layer px -> the anchor's frame
        X, Y = lp[:, 0] + ox + 0.5, lp[:, 1] + oy + 0.5
        return np.stack([inv.xx * X + inv.xy * Y + inv.x0 - ax, inv.yx * X + inv.yy * Y + inv.y0 - ay], 1)
    sc = math.sqrt(abs(m.xx * m.yy - m.xy * m.yx)) / max(C.RS, 1e-6)       # how much the frame enlarges, at 1080p
    detail = tr.get('detail', DETAIL) * C.RS * sc ** 0.5
    line = LINE * C.RS * sc ** 0.5
    L = oklab(cols)[:, 0]
    host = {}
    for (i, j), n in adj.items():
        for a, b in ((i, j), (j, i)):
            if n > host.get(a, (None, 0))[1] and areas[b] > areas[a]:
                host[a] = (b, n)
    for i in range(k):
        mask = lab == i
        ys, xs = np.nonzero(mask)
        if not len(ys):
            continue
        y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
        h = host.get(i, (None, 0))[0]
        darker = h is not None and L[i] < L[h] - 0.06
        for o, hs, a, th in pieces(mask[y0:y1, x0:x1]):
            loops = [user(lp + (x0, y0)) for lp in [o] + hs]
            role = 'block' if th >= detail else ('line' if th < line and darker else 'detail')
            plan['pieces'].append((role, a, i, ink[i], loops))
    # two parts of different colours that print in one ink and touch here (a hand over the trousers): a thin gap of
    # the page between them, so the hand is still a hand
    w = max(1, int(round(SEAM / 2 * C.RS * sc ** 0.5)))
    for (i, j), n in adj.items():
        if n < TOUCH * C.RS or family[i] == family[j] or tuple(ink[i][1][:3]) != tuple(ink[j][1][:3]):
            continue
        mi, mj = lab == i, lab == j
        seam = (mi & _dilate(mj, w)) | (mj & _dilate(mi, w))
        sep = _separate(ink[i][1])
        if sep is None or not seam.any():
            continue
        ys, xs = np.nonzero(seam)
        y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
        for o, hs, a, th in pieces(seam[y0:y1, x0:x1]):
            plan['pieces'].append(('seam', a, i, (None, sep, False), [user(lp + (x0, y0)) for lp in [o] + hs]))
    # hair kept dark on a dark page: a light rim along its edge on the page (the manner's line where that shows)
    outside = lab < 0
    for i in plan['hair']:
        col = ink[i][1]
        if rims[i] <= RIM or _style.contrast(col, bg) >= SINK or keyed(tr):
            continue
        mask = lab == i
        th = 2.0 * areas[i] / max(1, int((mask & _border(lab)).sum()))
        w = max(1, int(round(min(max(HAIR['rim'] * C.RS * sc ** 0.5, _cell()), 0.25 * th))))
        band = mask & _dilate(outside, w)
        if not band.any():
            continue
        rc = hair_rim(col, brand=tr['inks'] == 'brand')
        ys, xs = np.nonzero(band)
        y0, y1, x0, x1 = max(0, ys.min() - 2), ys.max() + 3, max(0, xs.min() - 2), xs.max() + 3
        for o, hs, a, th_ in pieces(band[y0:y1, x0:x1]):
            plan['pieces'].append(('rim', a, i, (None, rc, False), [user(lp + (x0, y0)) for lp in [o] + hs]))
    plan['sil'] = [user(lp) for o, hs, a, th in pieces(lay[..., 3] >= 0.5) for lp in [o] + hs]
    return plan


def _cell():
    """the px of a pixel finish's cell (0 when the brand's finish has none): a rim thinner than it would be lost"""
    for st in S().finish:
        if not isinstance(st, str) and st[0] == 'pixelate':
            return float(st[1].get('cell', 4)) if len(st) > 1 else 4.0
    return 0.0


def keyed(tr):
    """does the treatment print every part on the paper inside a key line that stands out from the page (a linocut, a
    woodcut)? Then a part may take the page's own colour: white shoes stay the paper, not a tan of the floor"""
    return tr.get('base') == 'paper' and _style.contrast(line_colour(), S().bg) >= 3.0


def _separate(col):
    """the colour of a gap between two parts printed in one ink: the drawn line's colour, or else the page's, or the
    paper's, whichever stands out from the ink"""
    s = S()
    for c in (line_colour(), s.bg, s.paper):
        if _style.contrast(c, col) >= 1.5:
            return c
    return None


def _paint(ctx, plan, tr, at):
    """draw a planned character in the manner"""
    ax, ay = (0.0, 0.0) if at is None else at
    ctx.save()
    ctx.translate(ax, ay)
    sil = _path_of(ctx, plan['sil'])
    if tr['manner'] is None:
        _shadow(ctx, sil)
    if tr.get('soft_shadow'):
        _soft_shadow(ctx, sil, tr['soft_shadow'])
    if tr.get('base'):
        ctx.new_path(); sil(); C.fill(ctx, S().col(tr['base']))
    lc = line_colour()
    lc_seen = _style.contrast(lc, S().bg) >= SINK
    order = {'block': 0, 'detail': 1, 'rim': 1.5, 'line': 2, 'seam': 3}
    skin_fn = cloth_fn = None
    if tr['manner']:
        from . import manners
        skin_fn = manners.MANNERS.get(tr['manner'], {}).get('skin')
        cloth_fn = manners.MANNERS.get(tr['manner'], {}).get('cloth')
    cut = screened()
    for role, a, i, (name, col, skin), loops in sorted(plan['pieces'], key=lambda p: (order[p[0]], -p[1])):
        if role == 'block':
            # each piece in a frame of its own, from its own corner: the manner's grain, hatching and rough edge are
            # seeded from where a shape sits in its frame, so they stay on a limb that swings
            bx, by = min(float(lp[:, 0].min()) for lp in loops), min(float(lp[:, 1].min()) for lp in loops)
            ctx.save(); ctx.translate(bx, by)
            path = _path_of(ctx, [lp - (bx, by) for lp in loops])
            if tr.get('solid'):                     # a see-through manner: the body is solid under its glass
                ctx.new_path(); path(); C.fill(ctx, C.mixc(S().bg, col, tr['solid']))
            fn = skin_fn if skin and skin_fn else cloth_fn if not skin and cloth_fn else look.block
            cov = None if cut is None else _coverage(plan['cols'][i], cut)
            hair = dict(HAIR_OPTS.get(tr['manner']) or {}) if i in plan.get('hair', ()) else {}
            dk = hair.pop('shade', 0.0)                 # and a manner that lights every fill (a chrome mirror) starts from a darker one
            with _pinned(zlib.crc32(bytes(int(v * 255 + 0.5) for v in col[:3])) % 97), _no_brackets(), _opts(hair):
                fn(ctx, path, S().paper if cov else C.shade(col, dk) if dk else col, shadow=tr['manner'] is not None and tr.get('parts_shadow', True))
            if cov:                                 # a grey a threshold would turn to noise: a screen of toner instead
                _screen(ctx, path, cov, 'dots' if skin else 'lines')
            ctx.restore()
        else:
            lcol = lc if lc_seen else C.mixc(col, S().bg, 0.45)    # a line the page would swallow: the part's own, dim
            ctx.new_path(); _path_of(ctx, loops)(); C.fill(ctx, lcol if role == 'line' else col)
    ctx.restore()


@contextlib.contextmanager
def _no_brackets():
    """a line manner's corner brackets mark a box on a screen; on a trouser leg they are a stray mark"""
    o = S().manner_opts
    had = 'brackets' in o
    keep = o.get('brackets')
    o['brackets'] = 0
    try:
        yield
    finally:
        if had:
            o['brackets'] = keep
        else:
            o.pop('brackets', None)


@contextlib.contextmanager
def _opts(kv):
    """the manner's options set to kv while a piece is drawn (hair: HAIR_OPTS), then put back"""
    o = S().manner_opts
    keep = {key: o[key] for key in kv if key in o}
    o.update(kv)
    try:
        yield
    finally:
        for key in kv:
            if key in keep:
                o[key] = keep[key]
            else:
                o.pop(key, None)


def screened():
    """the cut of the brand's finish where it turns every pixel to toner or bare paper (a photocopy), or None. A
    character's greys are then printed as a screen (dots on skin, lines on cloth) that the cut keeps, not as a grey
    it would turn into speckle"""
    for st in S().finish:
        if not isinstance(st, str) and st[0] == 'photocopy':
            return float(st[1].get('cut', 0.52)) if len(st) > 1 else 0.52
        if st == 'photocopy':
            return 0.52
    return None


SCREEN = dict(band=0.3, cell=7.0, most=(0.42, 0.55))   # the greys screened (either side of the cut), the screen's
                                                        # pitch in px at 1080p, the most toner on skin and on cloth


def _coverage(rgb, cut):
    """how much toner a screen for this colour lays (0 = paper), or None when the cut already makes it clearly
    black or clearly white"""
    lum = float(rgb[0]) * 0.299 + float(rgb[1]) * 0.587 + float(rgb[2]) * 0.114
    if abs(lum - cut) >= SCREEN['band']:
        return None
    return C.clamp((cut + SCREEN['band'] - lum) / (2 * SCREEN['band']), 0.12, 1.0)


def _screen(ctx, path_fn, cov, kind='dots'):
    """a screen of the darkest ink over a part, laid from the part's own corner (so it rides along): dots for skin,
    diagonal lines for cloth; cov 0..1 of toner, capped so the features drawn over it still read"""
    s = S()
    col = min((c for _, c in palette()), key=lambda c: _style.luminance(c))
    u = 1.0 / look._k(ctx)
    p = SCREEN['cell'] * u
    ctx.save(); ctx.new_path(); path_fn()
    x0, y0, x1, y1 = ctx.path_extents()
    ctx.clip(); ctx.new_path()
    if kind == 'dots':
        c = min(cov, SCREEN['most'][0])
        r = p * math.sqrt(c / math.pi)
        for j in range(int((y1 + 2 * p) / p) + 1):                  # rows from the part's own origin (0, 0)
            yy = j * p
            if yy < y0 - p:
                continue
            off = p / 2 if j % 2 else 0.0
            for i in range(int((x1 + 2 * p) / p) + 1):
                xx = i * p + off
                if xx < x0 - p:
                    continue
                ctx.move_to(xx + r, yy); ctx.arc(xx, yy, r, 0, C.TAU)
    else:
        c = min(cov, SCREEN['most'][1])
        w = p * c
        n0, n1 = int((x0 + y0) / p) - 2, int((x1 + y1) / p) + 2         # lines x + y = n * p (45 degrees)
        for n in range(n0, n1 + 1):
            q = n * p
            ctx.move_to(q - y0 + w, y0 - 1); ctx.line_to(q - y1 + w, y1 + 1); ctx.line_to(q - y1, y1 + 1); ctx.line_to(q - y0, y0 - 1)
            ctx.close_path()
    C.fill(ctx, col)
    ctx.restore()


@contextlib.contextmanager
def _pinned(n):
    """while a character's piece is drawn, a manner's seed (which it takes from a shape's size, and a swinging limb
    changes size every frame) is the piece's material's, so its rough edge and grain do not flicker"""
    from . import manners
    keep = manners._PIN
    manners._PIN = n
    try:
        yield
    finally:
        manners._PIN = keep


# ---------------------------------------------------------------- review: the cast, frames, sheets
CAST = (('pop-ana', 'wave', 'happy', 90), ('pop-tom', 'arms-crossed', 'neutral', 62), ('pop-kenji', 'hands-on-hips', 'happy', 112))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def built(ready_too=True):
    """the styles the kit draws today: [slug] of every built (and ready) style with a brand.json"""
    from . import styles
    out = []
    for slug, f, _ in styles.all_styles():
        st = (f.get('status') or '').split()[:1]
        if st and st[0] in (('built', 'ready') if ready_too else ('built',)) and os.path.exists(styles.brand_of(slug)):
            out.append(slug)
    return sorted(out)


def load(slug):
    """make a style's brand the current one; returns it"""
    from . import styles
    return _style.load(styles.brand_of(slug))


def _surface(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    return s, cairo.Context(s)


def _arr(s):
    s.flush()
    return np.ndarray((s.get_height(), s.get_width(), 4), np.uint8, s.get_data(), strides=(s.get_stride(), 4, 1)).copy()


def room(ctx, t, plant=True):
    """the style's own room behind the cast: its backdrop, a floor and a plant, all drawn with look.*"""
    from . import scenes, props
    look.backdrop(ctx, t, 'bg')
    look.block(ctx, lambda: ctx.rectangle(-40, C.H * 0.86, C.W + 80, C.H * 0.2), scenes.tone('floor'), shadow=False)
    if plant:
        props.plant(ctx, C.W * 0.8, C.H * 0.87, C.H * 0.34, t=t, seed=2)


def cast_frame(slug, t=0.5, cast=CAST, styled_on=True, height=0.66, xs=(0.3, 0.47, 0.64), finish=True):
    """one picture of the cast in a style's room at 1920x1080 (BGRA array), styled or flat"""
    from . import figure, finish as fin
    load(slug)
    C.T, C.RS = t, 1.0
    s, ctx = _surface(C.W, C.H)
    room(ctx, t)
    for i, (who, pose, ex, yaw) in enumerate(cast):
        x, y = C.W * xs[i], C.H * 0.88
        d = lambda c, who=who, pose=pose, ex=ex, x=x, y=y, i=i, yaw=yaw: figure.person(
            c, x, y, C.H * height, who, pose, yaw=yaw, expr=ex, t=t, seed=i)
        if styled_on:
            character(ctx, d, at=(x, y))
        else:
            d(ctx)
    fr = _arr(s)
    return fin.apply(fr, t) if finish else fr


def _to_surface(fr):
    return cairo.ImageSurface.create_for_data(bytearray(np.ascontiguousarray(fr).tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])


def _caption(ctx, s, x, y, size=15, col=(0.92, 0.92, 0.9)):
    ctx.select_font_face('sans-serif', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ctx.set_source_rgb(*col)
    ctx.move_to(x, y)
    ctx.show_text(s)


def sheet(path, slugs=None, cols=6, cw=316, crop=(390, 100, 1730, 1010), page=None, q=3):
    """the people in every built style, one cell each in the style's own room and finish, named. page=(i, n) draws
    the i-th of n pages. Returns the path."""
    slugs = built() if slugs is None else slugs
    if page:
        per = -(-len(slugs) // page[1])
        slugs = slugs[page[0] * per:(page[0] + 1) * per]
    x0, y0, x1, y1 = crop
    chh = int(cw * (y1 - y0) / (x1 - x0))
    cap = 24
    rows = -(-len(slugs) // cols)
    pad = 6
    W, H = cols * (cw + pad) + pad, rows * (chh + cap + pad) + pad
    out, ctx = _surface(W, H)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for i, slug in enumerate(slugs):
        fr = cast_frame(slug)
        cx, cy = pad + (i % cols) * (cw + pad), pad + (i // cols) * (chh + cap + pad)
        ctx.save(); ctx.translate(cx, cy + cap); ctx.rectangle(0, 0, cw, chh); ctx.clip()
        k = cw / (x1 - x0)
        ctx.scale(k, k); ctx.translate(-x0, -y0)
        ctx.set_source_surface(_to_surface(fr), 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
        ctx.restore()
        m = treatment()['manner']
        _caption(ctx, f'{slug}', cx + 4, cy + 17)
        _caption(ctx, f'{m or "flat"}', cx + cw - 8 - 7.5 * len(m or 'flat'), cy + 17, 12, (0.6, 0.6, 0.62))
    _style.use(_style.Style(_style.DEFAULTS))
    return _save(out, path, q)


def _save(surface, path, q=3):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or '.', exist_ok=True)
    if path.lower().endswith(('.jpg', '.jpeg')):
        import subprocess, tempfile
        fd, tmp = tempfile.mkstemp(suffix='.png'); os.close(fd)
        surface.write_to_png(tmp)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-q:v', str(q), path], check=True)
        os.remove(tmp)
    else:
        surface.write_to_png(path)
    return path


KIND_STYLES = ('linocut', 'chalkboard', 'neon-sign', 'paper-cutout', 'stained-glass', 'watercolour')


def kinds(t=0.5):
    """one of each kind of thing look.character draws, along the floor of a 1920x1080 room: [(name, draw, at)]"""
    from . import figure, animals, mascots, robots, props
    y = C.H * 0.88
    return [
        ('person', lambda c: figure.person(c, 300, y, C.H * 0.5, 'pop-ana', 'wave', yaw=90, expr='happy', t=t, seed=1), (300, y)),
        ('animal', lambda c: animals.animal(c, 610, y, C.H * 0.15, 'dog', t=t, expr='happy', seed=2), (610, y)),
        ('mascot', lambda c: mascots.mascot(c, 1010, y, 1.2, 'blob', 'happy', 'wave', t=t, seed=3), (1010, y)),
        ('robot', lambda c: robots.robot(c, 1340, y, C.H * 0.34, 'desk', 'happy', t=t, seed=4), (1340, y)),
        ('prop', lambda c: props.guitar(c, 1640, y, C.H * 0.36, t=t), (1640, y)),
    ]


def kinds_frame(slug, t=0.5, styled_on=True, finish=True):
    """a person, a dog, a mascot, a robot and a guitar in a style's room, styled (BGRA array, 1920x1080)"""
    from . import finish as fin
    load(slug)
    C.T, C.RS = t, 1.0
    s, ctx = _surface(C.W, C.H)
    room(ctx, t, plant=False)
    ms = CACHE.setdefault('kind_ms', {})
    for name, draw, at in kinds(t):
        if styled_on:
            t0 = time.perf_counter()
            character(ctx, draw, at=at)
            ms[name] = max(ms.get(name, 0.0), (time.perf_counter() - t0) * 1000)
        else:
            draw(ctx)
    fr = _arr(s)
    return fin.apply(fr, t) if finish else fr


def kinds_sheet(path, slugs=KIND_STYLES, cols=2, cw=940, crop=(60, 330, 1840, 1010)):
    """look.character on every kind of thing (a person, an animal, a mascot, a robot, a prop) in a few styles"""
    x0, y0, x1, y1 = crop
    chh = int(cw * (y1 - y0) / (x1 - x0))
    cap, pad = 24, 6
    rows = -(-len(slugs) // cols)
    out, ctx = _surface(cols * (cw + pad) + pad, rows * (chh + cap + pad) + pad)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for i, slug in enumerate(slugs):
        fr = kinds_frame(slug)
        cx, cy = pad + (i % cols) * (cw + pad), pad + (i // cols) * (chh + cap + pad)
        ctx.save(); ctx.translate(cx, cy + cap); ctx.rectangle(0, 0, cw, chh); ctx.clip()
        k = cw / (x1 - x0)
        ctx.scale(k, k); ctx.translate(-x0, -y0)
        ctx.set_source_surface(_to_surface(fr), 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
        ctx.restore()
        _caption(ctx, f'{slug}  ({treatment()["manner"] or "flat"})', cx + 4, cy + 17)
    _style.use(_style.Style(_style.DEFAULTS))
    return _save(out, path)


# ---------------------------------------------------------------- checks
FLOORS = dict(trace=0.96, edge=0.6, holes=0.03, stray=0.01, ride=0.97, still=0, flips=0, bare=0.05)
SEE_THROUGH = ('hud', 'deco', 'outline', 'neon', 'terminal')     # manners whose fills are a faint tint: holes allowed


def _person(who=CAST[0], x=None, y=None, height=0.62, t=0.5):
    from . import figure
    x = C.W * 0.5 if x is None else x
    y = C.H * 0.9 if y is None else y
    name, pose, ex, yaw = who
    return (lambda c: figure.person(c, x, y, C.H * height, name, pose, yaw=yaw, expr=ex, t=t, seed=1)), (x, y)


def _alpha(fr):
    return fr[..., 3].astype(np.float32) / 255


def _dilate(m, r):
    return _box(_box(m.astype(np.float32), r, 0), r, 1) > 1e-3


def _erode(m, r):
    return _box(_box(m.astype(np.float32), r, 0), r, 1) > 1 - 1e-3


def _plan_mask(plan, at, org, shape, roles=('block', 'detail', 'line'), drop=None):
    """the planned pieces filled, as a mask in the layer's pixels (the check's frame has no transform)"""
    s, c = _surface(shape[1], shape[0])
    c.translate(at[0] - org[0], at[1] - org[1])
    for n, p in enumerate(plan['pieces']):
        if p[0] in roles and n != drop:
            c.new_path(); _path_of(c, p[4])(); c.set_source_rgba(0, 0, 0, 1); c.fill()
    return _alpha(_arr(s)) >= 0.5


def edge_share(comp, behind, mask, r=3, reach=6):
    """how much of a character's edge stands out from what is behind it: the share of a band just inside its
    silhouette whose colour differs from the picture without it (WCAG contrast 1.35, or a clear change of colour)
    there or within `reach` px further in (a dark line on a dark board, or a torn paper's white rim, is still read
    by the colour just inside it)"""
    band = mask & ~_erode(mask, r)
    if not band.any():
        return 0.0
    deep = mask & ~_erode(mask, r + reach + 2)
    a = comp[deep][:, 2::-1].astype(np.float32) / 255
    b = behind[deep][:, 2::-1].astype(np.float32) / 255
    lum = lambda c: (0.2126 * _lin(c[:, 0]) + 0.7152 * _lin(c[:, 1]) + 0.0722 * _lin(c[:, 2]))
    la, lb = lum(a), lum(b)
    con = (np.maximum(la, lb) + 0.05) / (np.minimum(la, lb) + 0.05)
    de = np.linalg.norm(oklab(a) - oklab(b), axis=1)
    seen = np.zeros(mask.shape, bool)
    seen[deep] = (con >= 1.35) | (de >= 0.1)
    # each pixel of the band, and the pixel `reach` further in along the way into the body
    gy, gx = np.gradient(blur(mask.astype(np.float32), 2))
    ys, xs = np.nonzero(band)
    n = np.hypot(gy[ys, xs], gx[ys, xs]) + 1e-6
    qy = np.clip(np.round(ys + gy[ys, xs] / n * reach).astype(int), 0, mask.shape[0] - 1)
    qx = np.clip(np.round(xs + gx[ys, xs] / n * reach).astype(int), 0, mask.shape[1] - 1)
    return float((seen[ys, xs] | (seen[qy, qx] & mask[qy, qx])).mean())


def _lin(v):
    return np.where(v <= 0.03928, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def bare(plan):
    """the share of a person's vivid garments (a red or pink shirt) printed in an ink that reads as skin: a bare torso"""
    L = oklab(plan['cols'])
    viv = np.hypot(L[:, 1], L[:, 2]) >= VIVID
    parts = [p for p in plan['pieces'] if p[0] != 'seam' and viv[p[2]] and p[3][1] is not None]
    tot = float(sum(p[1] for p in parts)) or 1.0
    return float(sum(p[1] for p in parts if is_skin(p[3][1]))) / tot


def palette_bad(plan, tr):
    """the inks of a plan that are not the brand's, for a manner that prints in the brand's inks only"""
    if tr['inks'] not in ('brand', 'one'):
        return []
    ok = {tuple(round(v, 4) for v in c[:3]) for c in allowed() + [S().ink, S().bg, line_colour()]}
    return sorted({tuple(round(v, 4) for v in p[3][1][:3]) for p in plan['pieces']} - ok)


def measure(slug, who=CAST[0], height=0.62, steps=8):
    """the numbers of one styled person in a style (see check): trace, palette, bare, holes, stray, edge, ride, still, ms"""
    load(slug)
    C.RS, C.T = 1.0, 0.5
    tr = treatment()
    draw, at = _person(who, height=height)
    s0, c0 = _surface(C.W, C.H)
    res, lay, org = capture(c0, draw)
    flat = lay[..., 3] >= 0.5
    plan = _plan(c0, lay, org, tr, at)
    pm = _plan_mask(plan, at, org, flat.shape)
    out = dict(slug=slug, manner=tr['manner'], inks=tr['inks'])
    out['trace'] = float((pm & flat).sum() / max(1, (pm | flat).sum()))
    out['palette'] = palette_bad(plan, tr)
    out['bare'] = bare(plan)
    # alone, on nothing: what the treatment covers
    s1, c1 = _surface(C.W, C.H)
    t0 = time.perf_counter()
    character(c1, draw, at=at)
    out['ms'] = (time.perf_counter() - t0) * 1000
    A = _alpha(_arr(s1))
    oy, ox = org[1], org[0]
    Af = np.zeros_like(A, bool); Af[oy:oy + flat.shape[0], ox:ox + flat.shape[1]] = flat
    out['holes'] = float((Af & (A < 0.1)).sum() / max(1, Af.sum()))
    out['stray'] = float(((A >= 0.5) & ~_dilate(Af, 30)).sum() / max(1, Af.sum()))
    # in its room: does its edge stand out from what is behind it
    s2, c2 = _surface(C.W, C.H); room(c2, 0.5, plant=False)
    behind = _arr(s2)
    character(c2, draw, at=at)
    out['edge'] = edge_share(_arr(s2), behind, A >= 0.5)
    # moved by whole pixels, it is the same picture moved: its texture rides along
    dx, dy = 37, -11
    d2, at2 = _person(who, x=C.W * 0.5 + dx, y=C.H * 0.9 + dy, height=height)
    s3, c3 = _surface(C.W, C.H)
    character(c3, d2, at=at2)
    B = _arr(s3)
    a1 = _arr(s1)
    y0, y1, x0, x1 = max(0, oy - 40), min(C.H - 60, oy + flat.shape[0] + 40), max(0, ox - 40), min(C.W - 60, ox + flat.shape[1] + 40)
    p, q = a1[y0:y1, x0:x1].astype(np.int16), B[y0 + dy:y1 + dy, x0 + dx:x1 + dx].astype(np.int16)
    out['ride'] = float((np.abs(p - q).max(-1) <= 2).mean()) if p.shape == q.shape else 0.0
    # standing still, frame after frame: it changes only when the brand's line boils
    out['still'], out['still_ok'] = still(*_person(who, height=0.3, t=0.5), steps=steps)
    out['flips'] = steady()
    return out


def still(draw, at, steps=8):
    """a character standing still, styled, frame after frame: (changes between two boils of the line, boils). A boil
    is a tick of floor(T * HAND['boil']), as core.wobble_path and the manners' hatching count it: the picture may
    change on a tick and never between two"""
    prev, changes, ticks = None, 0, 0
    boil = C.HAND['boil']
    for i in range(steps):
        C.T = 0.5 + i / C.FPS
        tick = math.floor(C.T * boil) if boil else 0
        s4, c4 = _surface(C.W // 2, C.H)
        character(c4, draw, at=at)
        fr = _arr(s4)
        if prev is not None:
            ticks += tick != prev[1]
            if tick == prev[1] and not np.array_equal(fr, prev[0]):
                changes += 1
        prev = fr, tick
    C.T = 0.5
    return changes, ticks


def problems(m):
    """what is wrong in one style's numbers, as sentences"""
    bad = []
    if m['trace'] < FLOORS['trace']:
        bad.append(f"the traced silhouette covers {m['trace']:.3f} of the drawn one (IoU, floor {FLOORS['trace']})")
    if m['palette']:
        bad.append(f"{len(m['palette'])} inks are not the brand's: {m['palette'][:3]}")
    if m['holes'] > FLOORS['holes'] and m['manner'] not in SEE_THROUGH:
        bad.append(f"{m['holes']:.3f} of the body is left bare (floor {FLOORS['holes']})")
    if m['stray'] > FLOORS['stray']:
        bad.append(f"{m['stray']:.3f} of the drawing lies more than 30 px off the body (floor {FLOORS['stray']})")
    if m['edge'] < FLOORS['edge']:
        bad.append(f"only {m['edge']:.2f} of the edge stands out from the room (floor {FLOORS['edge']})")
    if m['ride'] < FLOORS['ride']:
        bad.append(f"moved by whole pixels, only {m['ride']:.2f} of it is the same picture moved (floor {FLOORS['ride']})")
    if m['still'] > FLOORS['still']:
        bad.append(f"standing still it changed {m['still']} times between two boils of its line (floor {FLOORS['still']})")
    if m.get('bare', 0) > FLOORS['bare']:
        bad.append(f"{m['bare']:.2f} of its vivid clothes is printed in an ink that reads as skin (floor {FLOORS['bare']})")
    if m.get('flips', 0) > FLOORS['flips']:
        bad.append(f"walking, {m['flips']} of its colours change ink from frame to frame (floor {FLOORS['flips']})")
    return bad


def check(slugs=None, verbose=True):
    """every built style: one styled person keeps its silhouette, prints only the brand's inks where the manner has
    few, never prints a vivid shirt in a skin ink, leaves no bare body and no stray marks, stands out from its room, rides along when moved and holds still.
    Returns (problems, rows)."""
    slugs = built() if slugs is None else slugs
    rows, bad = [], []
    for slug in slugs:
        m = measure(slug)
        rows.append(m)
        for b in problems(m):
            bad.append(f'{slug}: {b}')
        if verbose:
            print(f"{slug:20s} {str(m['manner'] or 'flat'):10s} trace {m['trace']:.3f}  edge {m['edge']:.2f}  holes {m['holes']:.3f}  bare {m['bare']:.2f}  "
                  f"stray {m['stray']:.4f}  ride {m['ride']:.2f}  still {m['still']}/{m['still_ok']}  flips {m['flips']}  "
                  f"{m['ms']:.0f} ms")
    _style.use(_style.Style(_style.DEFAULTS))
    return bad, rows


def selftest():
    """each check catches the fault it is for, on a broken copy of a good person: a lost piece, a foreign ink, a
    shirt printed in skin, a face found on a shoe or on the back of a head, a person the colour of the wall, a stray mark, a texture nailed to the screen, a mark that changes every frame.
    Returns the faults that were NOT caught (empty when every check works)."""
    missed = []
    load('linocut')
    C.RS, C.T = 1.0, 0.5
    tr = treatment()
    draw, at = _person(height=0.4)
    s0, c0 = _surface(C.W, C.H)
    res, lay, org = capture(c0, draw)
    flat = lay[..., 3] >= 0.5
    plan = _plan(c0, lay, org, tr, at)
    big = max(range(len(plan['pieces'])), key=lambda n: plan['pieces'][n][1])
    pm = _plan_mask(plan, at, org, flat.shape, drop=big)
    if (pm & flat).sum() / max(1, (pm | flat).sum()) >= FLOORS['trace']:
        missed.append('trace: a lost piece was not caught')
    broken = dict(plan, pieces=[p[:3] + (('primary', (0.2, 0.9, 0.3, 1.0), False),) + p[4:] for p in plan['pieces'][:1]] + plan['pieces'][1:])
    if not palette_bad(broken, tr):
        missed.append('palette: a foreign ink was not caught')
    tan = skin_ramp()[len(skin_ramp()) // 2]
    if bare(plan) > FLOORS['bare']:
        missed.append(f'bare: a good person was reported bare ({bare(plan):.2f})')
    shirt = dict(plan, pieces=[p[:3] + ((tan[0], tan[1], False),) + p[4:] for p in plan['pieces']])
    if bare(shirt) <= FLOORS['bare']:
        missed.append('bare: a red shirt printed in a skin ink was not caught')
    # faces: a tan face is found by its features, the brown shoes in a skin colour below it are not, and a head seen
    # from behind has no face at all
    for yaw, front in ((90, True), (270, False)):
        sf, cf = _surface(C.W, C.H)
        lab_f, cols_f = materials(capture(cf, _person(('pop-bruno', 'shrug', 'worried', yaw), height=0.5)[0])[1])[:2]
        fc = faces_of(lab_f, cols_f)
        rows = np.nonzero((lab_f >= 0).any(1))[0]
        pos = {m: (np.nonzero(lab_f == m)[0].mean() - rows[0]) / max(1, rows[-1] - rows[0])
               for m in range(len(cols_f)) if (lab_f == m).sum() >= 50}
        shoes = {m for m in pos if pos[m] > 0.85 and is_skin(cols_f[m])}
        if front and (not fc or not shoes or fc & shoes):
            missed.append(f'faces: the face was not found, or a brown shoe was taken for one ({sorted(fc)}, shoes {sorted(shoes)})')
        if not front and fc:
            missed.append('faces: a head seen from behind was given a face')
    s1, c1 = _surface(C.W, C.H); room(c1, 0.5, plant=False)
    behind = _arr(s1)
    A = np.zeros(behind.shape[:2], bool); A[org[1]:org[1] + flat.shape[0], org[0]:org[0] + flat.shape[1]] = flat
    if edge_share(behind, behind, A) >= FLOORS['edge']:
        missed.append('edge: a person the colour of the room was not caught')
    m = dict(slug='selftest', manner='lino', trace=1.0, palette=[], holes=0.0, stray=0.0, edge=1.0, ride=1.0, still=0, still_ok=0)
    for key, val in (('stray', 0.05), ('holes', 0.2), ('ride', 0.9), ('still', 3), ('trace', 0.9), ('edge', 0.4)):
        if not problems(dict(m, **{key: val})):
            missed.append(f'{key}: a broken value was not reported')
    # a texture nailed to the screen: the moved picture is not the same picture moved
    def nailed(cx, cy):
        def d(c):
            r = character(c, _person(x=cx, y=cy, height=0.4)[0], at=(cx, cy))
            c.save(); c.set_operator(cairo.OPERATOR_ATOP)
            for i in range(0, C.W, 9):
                c.rectangle(i, 0, 3, C.H)
            c.set_source_rgba(1, 1, 1, 1); c.fill(); c.restore()
            return r
        return d
    sa, ca = _surface(C.W, C.H); nailed(C.W * 0.5, C.H * 0.9)(ca)
    sb, cb = _surface(C.W, C.H); nailed(C.W * 0.5 + 37, C.H * 0.9 - 11)(cb)
    a, b = _arr(sa), _arr(sb)
    y0, y1, x0, x1 = org[1], org[1] + flat.shape[0], org[0], org[0] + flat.shape[1]
    same = float((np.abs(a[y0:y1, x0:x1].astype(np.int16) - b[y0 - 11:y1 - 11, x0 + 37:x1 + 37].astype(np.int16)).max(-1) <= 2).mean())
    CACHE['selftest_ride'] = same
    if same >= FLOORS['ride']:
        missed.append(f'ride: a texture nailed to the screen was not caught ({same:.2f})')
    # a mark that moves every frame, standing still: per-frame noise
    small, sat = _person(height=0.3, t=0.5)
    def jitter(c):
        r = small(c)
        c.rectangle(sat[0] + (int(round(C.T * C.FPS)) % 3) * 4, sat[1] - 200, 6, 6); c.set_source_rgb(0, 0, 0); c.fill()
        return r
    if still(jitter, sat)[0] <= FLOORS['still']:
        missed.append('still: a mark that moves every frame was not caught')
    # an ink decided by something that changes every frame: the walk repaints a colour
    g = globals()
    keep = g['inks']
    def flicker(cols, *a, **kw):
        out = keep(cols, *a, **kw)
        if int(round(C.T * C.FPS)) % 2:
            out = out[1:] + out[:1]
        return out
    g['inks'] = flicker
    try:
        n = steady('linocut', frames=4)
    finally:
        g['inks'] = keep
    if n <= FLOORS['flips']:
        missed.append('flips: an ink that changes every frame was not caught')
    for key, val in (('flips', 2), ('bare', 0.5)):
        if not problems(dict(m, **{key: val})):
            missed.append(f'{key}: a broken value was not reported')
    _style.use(_style.Style(_style.DEFAULTS))
    return missed


HAIR_STYLES = ('pixel-art', 'pastel-on-black', 'stained-glass', 'art-deco', 'airbrush-chrome')   # dark pages where black
                      # hair was printed grey


def hair_measure(slug, cast=CAST, xs=(0.3, 0.47, 0.64), height=0.66):
    """the cast's hair in a style, in its room and finish (as cast_frame draws it): [(who, the OKLab L of its inside
    drawn flat, the L it is printed in, styled (medians, both through the finish), how far its outer edge stands from
    the page (WCAG ratio, the third quartile of its outer 4 px))]"""
    from . import figure
    flat = cast_frame(slug, cast=cast, height=height, xs=xs, styled_on=False)
    fr = cast_frame(slug, cast=cast, height=height, xs=xs)
    bg = S().bg
    lum = lambda c: 0.2126 * _lin(c[..., 0]) + 0.7152 * _lin(c[..., 1]) + 0.0722 * _lin(c[..., 2])
    out = []
    for i, (who, pose, ex, yaw) in enumerate(cast):
        x, y = C.W * xs[i], C.H * 0.88
        d = lambda c, who=who, pose=pose, ex=ex, x=x, y=y, i=i, yaw=yaw: figure.person(
            c, x, y, C.H * height, who, pose, yaw=yaw, expr=ex, t=0.5, seed=i)
        _, lay, (ox, oy) = capture(_surface(C.W, C.H)[1], d)
        hc = np.array(C.hexc(figure.STYLES[who]['palette']['hair'])[:3], np.float32)
        a = lay[..., 3]
        on = a >= 0.5
        rows = np.nonzero(on.any(1))[0]
        top = np.zeros_like(on); top[:rows[0] + int(0.25 * (rows[-1] - rows[0] + 1))] = True
        H = on & top & (np.abs(lay[..., 2::-1] / np.maximum(a, 1e-6)[..., None] - hc).max(-1) < 0.04)
        if H.sum() < 200:
            continue
        inner, edge = _erode(H, 6), H & _dilate(~on, 4)
        h, w = H.shape
        rgb = fr[oy:oy + h, ox:ox + w, 2::-1].astype(np.float32) / 255
        rgb0 = flat[oy:oy + h, ox:ox + w, 2::-1].astype(np.float32) / 255
        L0, Lp = (float(np.median(oklab(c[inner])[:, 0])) for c in (rgb0, rgb))
        lb, le = _style.luminance(bg), lum(rgb[edge])
        ec = float(np.percentile((np.maximum(le, lb) + 0.05) / (np.minimum(le, lb) + 0.05), 75))
        out.append((who, L0, Lp, ec))
    _style.use(_style.Style(_style.DEFAULTS))
    return out


def check_hair(slugs=HAIR_STYLES):
    """dark hair keeps its value class (VALUE: dark, mid, light) once a style has printed it, and its edge stands from
    the page (SINK): black hair on a dark page stays black, parted from the page by a light rim or the manner's line.
    Self-test: with HAIR['keep'] off, the black hair printed grey is caught. Returns (ok, message)"""
    def run():
        rows = [(slug,) + r for slug in slugs for r in hair_measure(slug) if value_class(r[1]) == 0]    # dark hair
        bad = [r for r in rows if value_class(r[2]) != value_class(r[3]) or r[4] < SINK]
        return rows, bad
    rows, bad = run()
    HAIR['keep'] = False
    try:
        _, bad0 = run()
    finally:
        HAIR['keep'] = True
    caught = bool(bad0)
    worst = min((r[4] for r in rows), default=0.0)
    msg = ('hair: %d of %d dark-haired heads stay dark in %s (%s), the edge stands %.2f from the page at least '
           '(limit %.1f); self-test: with hair not kept %d go another class, caught %s') % (
        len(rows) - len(bad), len(rows), ', '.join(slugs),
        '; '.join('%s %s %.2f->%.2f' % (r[0], r[1].split('-')[-1], r[2], r[3]) for r in bad) or 'none moved',
        worst, SINK, len(bad0), caught)
    return not bad and caught, msg


MOTION = ('linocut', 'chalkboard', 'neon-sign', 'stained-glass', 'torn-collage')


def walker(t, who='pop-sam', h=0.6, speed=330.0, x0=520.0):
    """a person walking at time t: (draw, at), at 1920x1080"""
    from . import figure
    st = figure.STYLES[who]
    px = C.H * h / figure.height_of(who)
    d = speed * t / px
    x, y = x0 + d * px, C.H * 0.88
    return (lambda c: figure.person(c, x, y, C.H * h, who, figure.walk(st, d), yaw=0, expr='happy', t=t, seed=3)), (x, y)


def walk_frame(slug, t, who='pop-sam', h=0.6, speed=330.0, x0=520.0, finish=True):
    """a person walking across the style's room at time t (styled), at 1920x1080: (BGRA array, x of the person)"""
    from . import finish as fin
    load(slug)
    C.T, C.RS = t, 1.0
    draw, at = walker(t, who, h, speed, x0)
    s, ctx = _surface(C.W, C.H)
    room(ctx, t, plant=False)
    character(ctx, draw, at=at)
    fr = _arr(s)
    return (fin.apply(fr, t) if finish else fr), at[0]


def steady(slug=None, frames=8, step=3, who='pop-sam'):
    """over a walk, how many of a person's colours change ink from one frame to another (0: none do). A colour's ink
    is decided again every frame, from what the frame shows; an arm that swings must not repaint the sleeve"""
    if slug is not None:
        load(slug)
    C.RS = 1.0
    tr = treatment()
    seen = {}
    for j in range(frames):
        t = 0.5 + j * step / C.FPS
        C.T = t
        draw, at = walker(t, who)
        s, ctx = _surface(C.W, C.H)
        res, lay, org = capture(ctx, draw)
        plan = _plan(ctx, lay, org, tr, at)
        for role, a, i, (name, col, skin), loops in plan['pieces']:
            if role == 'seam':
                continue
            src = tuple(int(v * 255 + 0.5) for v in plan['cols'][i]) + (('rim',) if role == 'rim' else ())    # a hair's rim: its own
            seen.setdefault(src, set()).add(tuple(int(v * 255 + 0.5) for v in col[:3]))
    C.T = 0.5
    return sum(1 for v in seen.values() if len(v) > 1)


def motion_sheet(path, slugs=MOTION, frames=10, step=2, cw=176, ch=300, q=3):
    """a walk in a few very different styles: `frames` frames `step` frames apart, one row a style, each cell
    following the walker, so the treatment can be seen holding from frame to frame"""
    lw = 150
    pad = 4
    W, H = lw + frames * (cw + pad), len(slugs) * (ch + pad) + 26
    out, ctx = _surface(W, H)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for j in range(frames):
        _caption(ctx, f'frame {j * step}', lw + j * (cw + pad) + 6, 18, 13, (0.7, 0.7, 0.72))
    for i, slug in enumerate(slugs):
        y = 26 + i * (ch + pad)
        for j in range(frames):
            fr, x = walk_frame(slug, 0.5 + j * step / C.FPS)
            if j == 0:
                _caption(ctx, slug, 8, y + ch / 2, 14)
                _caption(ctx, treatment()['manner'] or 'flat', 8, y + ch / 2 + 18, 12, (0.6, 0.6, 0.62))
            k = ch / 730
            ctx.save(); ctx.translate(lw + j * (cw + pad), y); ctx.rectangle(0, 0, cw, ch); ctx.clip()
            ctx.scale(k, k); ctx.translate(-(x - cw / k / 2), -(C.H * 0.88 - 700))
            ctx.set_source_surface(_to_surface(fr), 0, 0); ctx.get_source().set_filter(cairo.FILTER_GOOD); ctx.paint()
            ctx.restore()
    _style.use(_style.Style(_style.DEFAULTS))
    return _save(out, path, q)


# ---------------------------------------------------------------- the command
DOCS = ('docs/img/people-in-styles.jpg', 'docs/img/people-in-styles-2.jpg', 'docs/img/people-in-styles-motion.jpg')


def main(argv=None):
    """python -m motionkit.styled [out.png] [--docs] [--only a,b] [--check-only]: the self-test, the check of every
    built style, the hair check (check_hair), and the review sheets (out-1.png.. a cell a style, out-motion.png a walk, out-kinds.png every kind
    of thing). --docs also writes docs/img/people-in-styles*.jpg. Exit 1 when a check fails."""
    import argparse
    ap = argparse.ArgumentParser(prog='python -m motionkit.styled', description=main.__doc__)
    ap.add_argument('out', nargs='?', default='out/styled-people/people.png')
    ap.add_argument('--docs', action='store_true', help='also write the docs sheets (docs/img/people-in-styles*.jpg)')
    ap.add_argument('--only', default=None, help='a comma list of style slugs (default: every built style)')
    ap.add_argument('--check-only', action='store_true', help='the self-test and the check, no sheets')
    a = ap.parse_args(argv)
    if a.docs and a.only:
        ap.error('--docs draws every built style: leave --only out')
    missed = selftest()
    print('self-test: ' + ('every fault caught' if not missed else 'MISSED: ' + '; '.join(missed)), flush=True)
    slugs = a.only.split(',') if a.only else built()
    bad, rows = check(slugs)
    ms = sorted(r['ms'] for r in rows)
    if ms:
        slow = max(rows, key=lambda r: r['ms'])
        print(f"{len(rows)} styles: {len(bad)} problems. A person at 1920x1080 takes {ms[len(ms) // 2]:.0f} ms "
              f"(median; slowest {slow['ms']:.0f} ms in {slow['slug']})")
    for b in bad:
        print('  ' + b)
    hs = [h for h in HAIR_STYLES if h in slugs]
    if hs:
        hair_ok, hair_msg = check_hair(hs)
        print(('ok   ' if hair_ok else 'FAIL ') + hair_msg, flush=True)
        if not hair_ok:
            bad.append(hair_msg)
    if not a.check_only:
        base = a.out[:-4] if a.out.lower().endswith(('.png', '.jpg')) else a.out
        n = 3 if len(slugs) > 24 else 1
        for i in range(n):
            print(sheet(f'{base}-{i + 1}.png', slugs, page=(i, n)), flush=True)
        print(motion_sheet(f'{base}-motion.png'), flush=True)
        print(kinds_sheet(f'{base}-kinds.png'), flush=True)
        print('kinds, ms each (slowest of the styles): ' +
              ', '.join(f'{k} {v:.0f}' for k, v in CACHE.get('kind_ms', {}).items()), flush=True)
        if a.docs:
            root = ROOT
            print(sheet(os.path.join(root, DOCS[0]), slugs, cols=7, cw=266, page=(0, 2), q=5), flush=True)
            print(sheet(os.path.join(root, DOCS[1]), slugs, cols=7, cw=266, page=(1, 2), q=5), flush=True)
            print(motion_sheet(os.path.join(root, DOCS[2]), cw=170, ch=290, q=6), flush=True)
    return 1 if (bad or missed) else 0


if __name__ == '__main__':
    sys.exit(main())
