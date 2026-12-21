"""STYLE REEL: the same two shots drawn in every built style of styles/, three seconds each. Nothing is redrawn for
a style: each shot switches the brand (tokens, drawing manner, finish) and calls the same look.* functions.

    python -m motionkit.render examples/style-reel/film.py --sheet out/style-reel.png
    python -m motionkit.render examples/style-reel/film.py --out out/style-reel.mp4 --max-mb 28

A film normally has one brand.json; this one loads them all to show them side by side (style.use, finish.apply).
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, styles, scenes, faces, widgets, finish
from motionkit import transitions as tr

ORDER = ['marker-whiteboard', 'code-terminal', 'paper-cutout', 'neon-sign', 'watercolour', 'future-interface',
         'memphis-pop', 'chalkboard', 'soft-3d', 'pixel-art', 'bauhaus', 'glass', 'crayon', 'blueprint',
         'neo-brutal', 'stained-glass', 'vintage-print', 'worn-tape', 'kawaii', 'film-noir', 'notebook-sketch',
         'one-bit', 'swiss-poster', 'engraving', 'duotone-poster', 'ink-wash', 'newsprint', 'grainy-gradient',
         'led-board', 'cross-stitch', 'art-deco', 'heat-camera', 'retro-rainbow', 'typed-characters', 'letterpress',
         'vaporwave', 'mosaic', 'street-stencil', 'kraft-paper', 'night-vision', 'shadow-theatre', 'toy-bricks',
         'editorial-line', 'gold-foil', 'felt-craft', 'vector-arcade', 'woodblock', 'knitted', 'photocopy-zine',
         'terrazzo', 'x-ray', 'pastel-on-black', 'low-poly', 'silent-film']
BUILT = {s: f for s, f, _ in styles.all_styles() if f.get('status') == 'built'}
SLUGS = [s for s in ORDER if s in BUILT] + sorted(set(BUILT) - set(ORDER))
BRANDS = {s: style.load(styles.brand_of(s)) for s in SLUGS}
PLACES = [scenes.load(n) for n in ('late-night-desk', 'standup-circle', 'pitch-stage', 'phone-screen', 'server-room')]
EACH, A = 3.0, 1.6                  # seconds per style, and how long its title shot lasts
DUR = EACH * len(SLUGS)
FADES = (0.5, 0.5)      # the fade to black is short: the last words land late
SWATCH = ('primary', 'secondary', 'accent', 'soft', 'muted')


def title_shot(slug, i):
    """the style's name landing over its backdrop, five swatches popping in, a face that reacts"""
    def fn(ctx, t):
        S = style.use(BRANDS[slug])
        u = t - i * EACH
        W, H = C.W, C.H
        look.backdrop(ctx, u + 1.0)
        name = S.name.upper()
        size = C.fit_size(name, W * 0.62, 150, 'display')
        if 'title' in S.raw['fonts']:   # a look that sets its titles in its own face (synthwave's chrome) fits that face
            size = min(size, C.fit_size(name, W * 0.62, 150, 'title', track=0.04))
        k = C.land(u, 0.4)
        with C.at(ctx, W * 0.4, H * 0.34, scale=0.5 + 0.5 * k):
            look.title(ctx, name, 0, size * 0.5, size, 'primary')
        kk = C.enter(u, 0.7)
        if kk > 0.01:
            mood = BUILT[slug].get('mood', '')
            with C.at(ctx, W * 0.4, H * 0.52, scale=kk):
                look.pill(ctx, mood, 0, 0, C.fit_size(mood, W * 0.52, 38, 'text'), 'ink', 'paper')
        sw = W * 0.085
        x0 = W * 0.4 - (len(SWATCH) * sw * 1.3 - sw * 0.3) / 2
        for j, n in enumerate(SWATCH):
            kj = C.enter(u, 0.5 + j * 0.09)
            if kj > 0.01:
                with C.at(ctx, x0 + j * sw * 1.3 + sw / 2, H * 0.72, scale=kj, rot=(1 - kj) * 0.4):
                    look.block(ctx, lambda: C.rrect(ctx, -sw / 2, -sw / 2, sw, sw, S.radius * 0.6), n)
        r = H * 0.15
        bob = C.wob(u, 0.9) * 10
        with C.at(ctx, W * 0.82, H * 0.5 + bob, scale=0.6 + 0.4 * C.land(u, 0.55)):
            look.block(ctx, lambda: ctx.arc(0, 0, r, 0, C.TAU), 'accent')
            faces.face(ctx, 0, 0, r, 'happy', u, seed=i)
    fn.__name__ = f'{slug} title'
    return fn


def place_shot(slug, i):
    """a ready scene with stand-ins, its dial easing up, a chart card sliding in over it"""
    sc = PLACES[i % len(PLACES)]

    def fn(ctx, t):
        S = style.use(BRANDS[slug])
        u = t - i * EACH - A
        W, H = C.W, C.H
        dial = C.smooth(C.lin(u, 0.1, EACH - A))
        opts = getattr(sc, 'SHEET', {}).get('wide', {})
        sc.back(ctx, u + 2.0, dial, **opts)
        scenes.standins(ctx, sc)
        sc.front(ctx, u + 2.0, dial, **opts)
        k = C.out_cubic(C.lin(u, 0.0, 0.45))
        w, h = W * 0.26, H * 0.3
        x, y = W * 0.955 - w + (1 - k) * (w + W * 0.06), H * 0.06
        if k > 0.01:
            look.card(ctx, x, y, w, h, tag='chart card')
            widgets.bars(ctx, x + w * 0.1, y + h * 0.16, w * 0.8, h * 0.68, [3, 5, 4, 7, 6, 9],
                         k=C.out_cubic(C.lin(u, 0.25, 1.0)), colors=('secondary', 'primary', 'accent'), tag=None)
    fn.__name__ = f'{slug} {sc.slug}'
    return fn


SHOTS = []
for _i, _s in enumerate(SLUGS):
    SHOTS.append((_i * EACH, _i * EACH + A, title_shot(_s, _i)))
    SHOTS.append((_i * EACH + A, (_i + 1) * EACH, place_shot(_s, _i)))

# a flash from the first look to the second: the change of finish happens in the white (a film over 20 s has a
# designed seam)
SEAMS = {EACH: tr.flash()}


def post(fr, t):
    """each style's own finish over its three seconds"""
    S = style.use(BRANDS[SLUGS[min(len(SLUGS) - 1, int(t / EACH))]])
    return finish.apply(fr, t, S)


def _slot(slug):
    i = SLUGS.index(slug)
    return i * EACH, (i + 1) * EACH


FORENSICS = [(_slot('code-terminal')[0], _slot('code-terminal')[0] + A, "the terminal title's block cursor blinks, as a cursor does"),
             (*_slot('silent-film'), 'a worn film print: the light flickers and the frame jumps in the gate (finish old_film)'),
             (*_slot('glitch'), 'the signal breaks for a few frames about once a second (finish glitch)'),
             (*_slot('knitted'), 'a few balls of wool: a stitch takes the nearest one, so an easing colour steps (finish knit)'),
             (*_slot('teletext'), 'eight colours and no others: an easing colour steps from one to the next (finish pixelate)')]
BED = dict(mood='cozy')             # a quiet music bed made in code: every demo has one (docs/RULES.md)
