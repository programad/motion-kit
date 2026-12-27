"""The brand over a day, from one number: the same `tau` as light.day (0 midnight, 0.25 dawn, 0.5 noon, 0.75 dusk).
light.day gives the sky, the sun and the moon; this gives the paper, the ink and every other colour of that hour, so a
film can go from a cold night to a warm dawn, or one shot from afternoon to night.

    from motionkit import daynight
    P = daynight.palette(0.86)                       # P.paper, P.ink, P.sky, P.light, P.night, P.flip, P.colors
    with daynight.at(tau):                           # type, cards and line art: dark ink on light paper by day, and
        look.title(ctx, ...)                         # by night the ink has flipped to a light line on dark paper
    with daynight.at(tau, place=True):               # a filled place: every scene in scenes/ takes the hour as it is
        PARK.back(ctx, t, dial)                      # (its ink stays dark: there it is the shade, not the line)
    k = daynight.lamp(tau, i, n)                     # window i of n: lit one after another at dusk, never together
    def post(fr, t): return daynight.glow(fr, tau)   # what is lit glows by night (fx.glow), nothing by day

The flip: a dark ink cannot become a light one without a moment in which neither reads, so the ink turns inside a short
window (FLIP either side of DUSK_FLIP, and again before dawn) while the paper crosses the middle greys. In every other
hour ink on paper keeps a contrast of 4.5 to 1. Put a cut, or a moment with nothing to read, on the window (`flipping`).

    python -m motionkit.daynight                               # the checks, in every style of the kit
    python -m motionkit.daynight --sheet out/hours.png         # one place at the seven hours, with the contrast of each
    python -m motionkit.daynight --sheet out/hours.png --scene park,map [--brand path/brand.json]
"""
import copy, os
from contextlib import contextmanager
from dataclasses import dataclass
import numpy as np
from . import core as C
from . import fx, light, style

DUSK_FLIP = 0.785       # the hour the ink flips; it flips back at the same distance before noon (0.215)
FLIP = 0.008            # half the window in which it turns: 0.016 of a day, so a film that takes 20 s over a day has a third of a second
CROSS = 0.035           # half the stretch in which the paper goes from its day to its night colour
READS = 4.5             # the contrast that ink on paper keeps outside the window (WCAG, for text of any size)
HOURS = (('day', 0.5), ('golden hour', 0.69), ('sunset', 0.75), ('the flip', DUSK_FLIP + FLIP), ('night', 0.86),
         ('late night', 0.0), ('dawn', 0.25))       # the review: the flip is seen at the moment the new ink has settled
GLOWS = ('glow', 'screen', 'alarm', 'night', 'lamp', 'lit_window')      # tones that make their own light, or are the night
OWN_LIGHT = ('ai-mascot-room', 'dashboard-wall', 'keynote-stage')      # dark rooms with no window: the hour outside does not reach them
LAMPS = (0.748, 0.80)   # the lamps of a street come on between these hours, and go off as far before noon


@dataclass(frozen=True)
class Palette:
    """the brand at one hour (daynight.palette): paper and ink (they flip at night), sky (top, bottom), light (the
    colour of the sun or the moon), night 0..1, flip 0..1 (0 the day's ink, 1 the night's), colors (every brand colour
    for type and line art) and place (every colour for a filled place, the scene tones too)"""
    tau: float
    paper: tuple
    ink: tuple
    sky: tuple
    light: tuple
    night: float
    flip: float
    colors: dict
    place: dict


def _from_flip(tau):
    """Signed distance from the nearest ink change, positive on the night side."""
    return abs(tau % 1.0 - 0.5) - (DUSK_FLIP - 0.5)


def _late(tau, half):
    """0 by day, 1 by night, eased over `half` of a day either side of the hour the ink flips (dusk and dawn alike)"""
    return C.smooth(C.clamp((_from_flip(tau) + half) / (2 * half)))


def flipping(tau):
    """is the ink turning at this hour? Nothing should have to be read then"""
    return 0.0 < _late(tau, FLIP) < 1.0


def legible(col, paper, ratio=READS):
    """the colour itself when it reads on the paper, else pushed as little as needed toward black or white (whichever side
    of the paper it is on) until its contrast is `ratio`"""
    if style.contrast(col, paper) >= ratio:
        return col
    black = (0.0, 0.0, 0.0, col[3])
    a, b = style.luminance(col), style.luminance(paper)
    # Equal tones have no preferred direction. White on white must be able to turn dark.
    end = black if a < b or (a == b and style.contrast(black, paper) >= ratio) else (1.0, 1.0, 1.0, col[3])
    lo, hi = 0.0, 1.0
    for _ in range(12):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if style.contrast(C.mixc(col, end, mid), paper) >= ratio else (mid, hi)
    return C.mixc(col, end, hi)


def _sunk(col, most=0.022):
    """the colour, taken toward black until it is dark enough for a night paper (a brand with a pastel ink has a pale night)"""
    while style.luminance(col) > most:
        col = C.mixc(col, (0.0, 0.0, 0.0, col[3]), 0.08)
    return col


def palette(tau, S=None):
    """every colour of the brand S (default: the current one) at the hour tau. A brand whose paper is dark by day already
    keeps its light ink: its night only goes deeper"""
    from . import scenes
    was = style.CURRENT
    S = style.use(S or was)
    try:
        D = light.day(tau)
        tones = {**{k: scenes.tone(k) for k in scenes.TONES}, **S.colors}
        dusk, moon = light._col('dusk'), light._col('moon')
        dark = style.luminance(S.paper) < style.luminance(S.ink)            # a brand that is night all day
        deep = S.paper if dark else S.ink
        dim = C.mixc(tones['night'], deep, 0.35)
        warm = 0.16 * D.warm * (1 - D.night)
        place = {}
        for k, c in tones.items():
            if k not in GLOWS:
                c = C.mixc(C.mixc(c, dusk, warm), dim, (0.35 if k == 'ink' else 0.6) * D.night)
            place[k] = c
        place['sky'] = C.mixc(D.top, D.bottom, 0.5)
        place.setdefault('lit_window', C.mixc(S.accent, S.paper, 0.45))       # a lit window stays bright
        n, flip = _late(tau, CROSS), _late(tau, FLIP)
        paper = C.mixc(C.mixc(S.paper, dusk, warm), _sunk(C.mixc(tones['night'], deep, 0.62)), n)
        pale = S.ink if dark else S.paper
        by_day, by_night = S.ink, C.mixc(pale, moon, 0.3)
        if flip < 1:
            by_day = legible(by_day, paper)
        if flip > 0:
            by_night = legible(by_night, paper)
        ink = C.mixc(by_day, by_night, flip)
        # If even black or white falls short, move only the paper. Within the cut, let that requirement
        # fall to 1 at the midpoint so the two inks can cross without pulling the paper along.
        edge = min(1.0, abs(_from_flip(tau)) / FLIP)
        paper = legible(paper, by_day if flip < 0.5 else by_night, 1.0 + (READS - 1.0) * edge)
        colors = {}
        for k, c in S.colors.items():                                      # the brand's own colours stay themselves, a shade cooler
            colors[k] = C.mixc(C.mixc(c, dusk, warm), dim, 0.18 * n)
        colors['bg'] = C.mixc(C.mixc(S.bg, dusk, warm), C.mixc(tones['night'], deep, 0.45), n)
        colors.update(paper=paper, ink=ink, sky=place['sky'], night=tones['night'])
        return Palette(tau % 1.0, paper, ink, (D.top, D.bottom), D.light.col, D.night, flip, colors, place)
    finally:
        style.use(was)


def brand(tau, place=False, S=None):
    """the brand itself at the hour tau, for style.use: S (default the current one) with that hour's colours"""
    S = S or style.CURRENT
    P = palette(tau, S)
    T = copy.copy(S)
    T.colors = dict(P.place if place else P.colors)
    for k, v in T.colors.items():
        setattr(T, k, v)
    T.shadow_color = T.colors.get(S.raw['shadow_color'], T.ink) if place else S.shadow_color
    return T


@contextmanager
def at(tau, place=False):
    """draw a block at the hour tau: everything in it that asks the brand for a colour gets that hour's. place=True for
    filled places and people (every scene in scenes/), else for type, cards and line art, whose ink flips by night"""
    was = style.CURRENT
    style.use(brand(tau, place))
    try:
        yield style.CURRENT
    finally:
        style.use(was)


def lamp(tau, i, n, seed=1, take=0.004):
    """how lit window or lamp i of n is at the hour tau, 0..1. They come on one after another at dusk in a mixed order,
    each easing on over `take` of a day before the next one starts, and go off the same way before the morning"""
    order = list(range(n))
    C.rnd(seed * 31 + 7).shuffle(order)
    a, b = LAMPS
    gap = (b - a) / max(1, n)
    on = a + gap * (order[i % n] + 0.35 * C.rnd(seed * 101 + i).random())
    return C.smooth(C.clamp((abs(tau % 1.0 - 0.5) + 0.5 - on) / min(take, gap * 0.6)))


def glow(fr, tau, strength=0.3, threshold=0.75):
    """the finished frame at that hour, for the film's post(): by night what is lit glows (fx.glow), by day nothing changes"""
    k = light.day(tau).night
    return fr if k <= 0.01 else fx.glow(fr, threshold, strength * k)


# ---------- the review sheet ----------
def street(ctx, tau, t=1.0, homes=5):
    """the review's place: a row of houses under the sky of the hour, their lights coming on one by one, and in front of
    them a card and a line drawing in the paper and the ink of that hour"""
    from . import buildings as B, depth, look, lines
    D = light.day(tau, horizon=C.H * 0.66)
    gy = C.H * 0.7
    with at(tau, place=True) as s:
        light.sky(ctx, D, t)
        far = C.mixc(D.bottom, s.muted, 0.35)
        depth.hills(ctx, C.H * 0.62, C.H * 0.05, far, seed=4)
        with C.bleed():
            C.rect(ctx, -200, gy, C.W + 400, C.H, C.mixc(s.col('plant'), s.ink, 0.12))
        for i in range(homes):
            x, w = C.W * (0.12 + 0.19 * i), C.W * 0.155
            B.house(ctx, x, gy + 6, w, col=('paper', 'soft', 'accent')[i % 3], roof=('primary', 'muted')[i % 2],
                    door='secondary', lit=lamp(tau, i, homes, seed=3), t=t, shadow=False)
    with at(tau) as s:
        x, y, w, h = C.W * 0.05, C.H * 0.75, C.W * 0.56, C.H * 0.2
        look.card(ctx, x, y, w, h, 'paper', s.radius)
        C.text_box(ctx, 'Paper and ink', x, y, w, h, 104, s.ink, 'display')
        look.card(ctx, C.W * 0.66, y, C.W * 0.29, h, 'paper', s.radius)
        cx, cy = C.W * 0.805, y + h * 0.88                                 # a tree in one line, in the ink
        lines.draw_on(ctx, lambda: (ctx.move_to(cx, cy), ctx.curve_to(cx - 4, cy - 40, cx + 6, cy - 60, cx, cy - 90),
                                    ctx.curve_to(cx - 90, cy - 80, cx - 70, cy - 170, cx, cy - 160),
                                    ctx.curve_to(cx + 80, cy - 170, cx + 80, cy - 80, cx, cy - 90)), 1.0, 'ink', 9)


def _picture(draw, scale=0.5):
    """what draw(ctx) paints, as an (h, w, 4) array"""
    import cairo
    old, C.RS = C.RS, scale
    try:
        sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, int(C.W * scale), int(C.H * scale))
        ctx = cairo.Context(sf)
        ctx.scale(scale, scale)
        draw(ctx)
        sf.flush()
        return np.ndarray((sf.get_height(), sf.get_width(), 4), np.uint8, sf.get_data()).copy()
    finally:
        C.RS = old


def sheet(path, slugs=None, tw=480):
    """the review: the street (or the listed scenes at dial 0), one row each, at the seven hours of HOURS, with the
    contrast of ink on paper under every picture"""
    import cairo
    from . import scenes
    rows = [(None, 'street')] if not slugs else [(scenes.load(s), s) for s in slugs]
    th, pad, lab = int(tw * C.H / C.W), 10, 30
    cols = 4 if len(rows) == 1 else len(HOURS)                        # one place: two rows of large pictures
    lines_ = -(-len(HOURS) // cols)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * (tw + pad) + pad, len(rows) * lines_ * (th + lab + pad) + pad)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.12, 0.12, 0.14); ctx.paint()
    for r, (sc, slug) in enumerate(rows):
        for i, (name, tau) in enumerate(HOURS):
            def draw(c, tau=tau, sc=sc):
                C.T = 2.0
                if sc is None:
                    return street(c, tau)
                with at(tau, place=True):
                    scenes.draw(c, 2.0, sc, 0.0)
            fr = glow(_picture(draw), tau)
            im = cairo.ImageSurface.create_for_data(bytearray(np.ascontiguousarray(fr).tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])
            x, y = pad + (i % cols) * (tw + pad), pad + (r * lines_ + i // cols) * (th + lab + pad)
            ctx.save(); ctx.translate(x, y); ctx.scale(tw / fr.shape[1], th / fr.shape[0])
            ctx.set_source_surface(im, 0, 0); ctx.paint(); ctx.restore()
            P = palette(tau)
            say = f'{name}  {tau:.3f}  ink on paper {style.contrast(P.ink, P.paper):.1f}'
            C.text(ctx, say, x + 2, y + th + 22, min(15, 15 * (tw - 6) / C.text_w(say, 15, 'mono')), (0.9, 0.9, 0.9, 1), 'mono', 'l')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    s.write_to_png(path)
    return path


# ---------- the checks ----------
STEP = 0.03             # the most a colour may change in 1/2000 of a day outside the ink's window


def contrast_problems(fn=None, n=400):
    """Check ink on paper around the clock, at the review hours and on both readable sides of each flip."""
    fn = fn or palette
    start, end = DUSK_FLIP - FLIP, DUSK_FLIP + FLIP
    times = [i / n for i in range(n)] + [1 - end, 1 - start, start, end]
    # Mirrored hours can differ from grid samples by one rounding error. Keep the exact time and any review name.
    samples = {round(t, 12): (f'{t:.4f}', t) for t in times}
    for name, t in HOURS:
        samples[round(t, 12)] = (name, t)
    out = []
    for name, tau in samples.values():
        if flipping(tau):
            continue
        P = fn(tau)
        k = style.contrast(P.ink, P.paper)
        if k < READS - 0.01:
            out.append(f'{name}: ink on paper is {k:.2f} to 1')
    return out


def smooth_problems(fn=None, n=2000):
    """the colours that jump as the hour moves (the ink inside its window apart), also from the last moment of a day to the first"""
    fn = fn or palette
    out, prev = [], fn(0.0)
    for i in range(1, n + 1):
        P = fn(i / n)
        for kind in ('colors', 'place'):
            a, b = getattr(prev, kind), getattr(P, kind)
            for k in b:
                if kind == 'colors' and k == 'ink' and (flipping(i / n) or flipping((i - 1) / n)):
                    continue
                d = max(abs(u - v) for u, v in zip(a[k], b[k]))
                if d > STEP:
                    out.append(f'{i / n:.4f}: {kind} {k} jumps by {d:.3f}')
        prev = P
    return out


def lamp_problems(fn=None, n=12, steps=6000):
    """lamps that come on together, that are on at noon or off at night"""
    fn = fn or lamp
    out = []
    if any(fn(0.5, i, n) > 0 for i in range(n)) or any(fn(0.0, i, n) < 1 for i in range(n)):
        out.append('a lamp is on at noon, or off at midnight')
    for j in range(steps):
        tau = j / steps
        half = [i for i in range(n) if 0.0 < fn(tau, i, n) < 1.0]
        if len(half) > 1:
            out.append(f'{tau:.4f}: lamps {half} change together')
    return out


def scene_problems(slugs=None, place=True):
    """the scenes that do not take the hour: a scene that cannot be drawn at one of the seven, or is not darker by night than by day"""
    from . import scenes, steady
    out = []
    for slug in slugs or [s for s, f, _ in scenes.all_scenes() if f.get('status') == 'ready' and s not in OWN_LIGHT]:
        sc = scenes.load(slug)
        lum = {}
        for name, tau in HOURS:
            def draw(ctx, t, tau=tau):
                C.T = t
                with at(tau, place=place) if place else _as_it_is():
                    scenes.draw(ctx, t, sc, 0.0)
            try:
                lum[name] = float(steady.picture(draw, 2.0, 0.1).mean())
            except Exception as e:                                            # noqa: BLE001: any crash is the finding
                out.append(f'{slug} at {name}: {type(e).__name__}: {e}')
                break
        else:
            if lum['night'] > lum['day'] * 0.9:
                out.append(f"{slug}: as bright by night ({lum['night']:.0f}) as by day ({lum['day']:.0f})")
    return out


@contextmanager
def _as_it_is():
    yield


def check(verbose=True, brands=None, places=True):
    """every check, each with a broken case it must catch, in every style of the kit (brands: only these files); returns the findings"""
    from . import styles
    was, bad = style.CURRENT, []
    try:
        for path in brands or [p for p in (styles.brand_of(row[0]) for row in styles.all_styles()) if os.path.exists(p)]:
            style.load(path)
            bad += [f'{style.CURRENT.name} {f}' for f in contrast_problems()]
        style.use(was)
        bad += smooth_problems() + lamp_problems()
        plain = lambda tau: Palette(tau, style.CURRENT.paper, C.mixc(style.CURRENT.ink, style.CURRENT.paper, _late(tau, CROSS)), (), (), 0, 0,
                                    dict(ink=style.CURRENT.ink if tau % 1 < 0.785 else style.CURRENT.paper), {})
        if not contrast_problems(plain):
            bad.append('self-test: an ink that fades into its paper by night is no longer caught')
        if not smooth_problems(lambda tau: Palette(tau, (), (), (), (), 0, 0, dict(bg=(0, 0, 0, 1) if tau % 1 < 0.5 else (1, 1, 1, 1)), {})):
            bad.append('self-test: a colour that jumps at noon is no longer caught')
        if not lamp_problems(lambda tau, i, n: C.smooth(C.clamp((abs(tau - 0.5) - 0.25) * 50))):
            bad.append('self-test: lamps that all come on together are no longer caught')
        if places:
            bad += scene_problems()
            if not scene_problems(['open-office'], place=False):
                bad.append('self-test: a scene that ignores the hour is no longer caught')
    finally:
        style.use(was)
    if verbose:
        print('\n'.join(bad[:30]))
        print(f'daynight: {len(bad)} finding{"" if len(bad) == 1 else "s"} (4 checks, each with its self-test)')
    return bad


def main():
    """the command line: the checks, or the review sheet"""
    import argparse
    ap = argparse.ArgumentParser(description='the brand at any hour of the day: the checks, or the sheet of the seven hours')
    ap.add_argument('--sheet', metavar='PNG', help='write the review sheet')
    ap.add_argument('--scene', help='scenes of scenes/ to show in it, comma separated (default: a street drawn here)')
    ap.add_argument('--brand', help='brand.json to work in (default: examples/blank)')
    a = ap.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    style.load(a.brand or os.path.join(root, 'examples', 'blank', 'brand.json'))
    if a.sheet:
        slugs = a.scene.split(',') if a.scene else None
        print(sheet(a.sheet, slugs, 260 if slugs and len(slugs) > 1 else 480))
        return
    raise SystemExit(1 if check() else 0)


if __name__ == '__main__':
    main()
