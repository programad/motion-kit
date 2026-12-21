"""The places a film can happen in: one folder per scene under scenes/, described by its scene.md.

    python -m motionkit.scenes                      # every scene: name, status, what it is good for
    python -m motionkit.scenes standup              # only the scenes that mention every word given
    python -m motionkit.scenes --sheet out/scenes.png [--brand path/brand.json] [--only desk,phone] [--wide]
    python -m motionkit.scenes --check              # every ready scene, landscape and vertical

A scene is "ready" when scenes/<slug>/scene.py draws it, and a "recipe" when only its scene.md is written: the first
film that needs it builds it. A ready scene.py defines four things and draws only with look.* and tone():

    layout()                    -> {name: (x, y) or (x, y, w, h) or number}: anchors for this screen size
    framings()                  -> {'wide' | 'medium' | 'close' | 'insert' | ...: (zoom, x, y)}: camera keys
    back(ctx, t, dial=0.0, **o)    the place behind the cast
    front(ctx, t, dial=0.0, **o)   what stands in front of the cast (a desk top, an audience); may draw nothing

`dial` (0..1) is how far things have gone: tidy to wrecked, green to red. Ease it in the film; never swap drawings.
The scene offers framings and anchors; the shot chooses. A scene never decides the composition and carries no words
of its own: every label is passed in by the film, so one scene serves every language.

In a film:

    from motionkit import scenes
    DESK = scenes.load('late-night-desk')
    A = DESK.layout()
    scenes.frame(CAM, 0.0, DESK, 'wide')                    # the camera key for a framing
    def shot(ctx, t):
        DESK.back(ctx, t, dial=C.lin(t, 0, 8))
        person(ctx, *A['seat'], ...)                        # the film's own cast, placed on an anchor
        DESK.front(ctx, t, dial=C.lin(t, 0, 8))
"""
import argparse, colorsys, importlib.util, math, os, re, subprocess, sys, types
import cairo
from concurrent.futures import ThreadPoolExecutor
from . import core as C
from . import style as _style
from . import styles as _styles

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'scenes')
NEEDS = ('layout', 'framings', 'back', 'front')

# Colours a place needs beyond the brand's eight. A brand may name any of them in "colors"; otherwise each is mixed
# from the brand's own tokens, so a scene takes on every style without a hex code in it.
TONES = {
    'wall':   lambda s: C.mixc(s.bg, s.soft, 0.22),
    'floor':  lambda s: C.mixc(s.bg, s.ink, 0.22),
    'wood':   lambda s: C.mixc(s.accent, s.ink, 0.42),
    'screen': lambda s: C.mixc(s.ink, s.primary, 0.12),
    'glow':   lambda s: s.secondary,
    'plant':  lambda s: s.secondary,
    'night':  lambda s: C.mixc(s.ink, s.soft, 0.32),
    'sky':    lambda s: C.mixc(s.paper, s.secondary, 0.35),
    'ok':     lambda s: s.secondary,
    'alarm':  lambda s: C.hexc('FF4A4A'),       # a warning light keeps its own red unless the brand names one
    'skin':   lambda s: C.mixc(s.paper, s.accent, 0.2),
    'metal':  lambda s: C.mixc(s.paper, s.ink, 0.45),     # chrome, steel, a tyre's grooves
}


def tone(name):
    """a colour by name: the brand's own if it names it, else the scene default mixed from the brand (TONES)"""
    s = _style.CURRENT
    if name in s.colors:
        return s.colors[name]
    return TONES[name](s)


def deep_sky(k):
    """the sky higher up, or the sea and glass under it: the brand's sky made deeper by k (0..1) in its own hue. A sky
    mixed with the brand's main colour turns to mud when that colour is warm (a teal sky and a coral give grey)"""
    s = _style.CURRENT
    sky = tone('sky')
    h0, l0, s0 = colorsys.rgb_to_hls(*sky[:3])
    near = None
    for c in (s.primary, s.secondary, s.soft, s.accent):          # the brand's colour that is the same hue, if it has one
        h, l_, sat = colorsys.rgb_to_hls(*c[:3])
        gap = abs((h - h0 + 0.5) % 1.0 - 0.5)
        if sat > 0.25 and s0 > 0.08 and gap < 0.12 and l_ < l0 and (near is None or gap < near[0]):
            near = (gap, c)
    if near:
        return C.mixc(sky, near[1], k)
    return (*colorsys.hls_to_rgb(h0, l0 * (1 - 0.5 * k), s0), *sky[3:])


def hour(h):
    """(top, bottom): the sky's two colours as the day goes, h 0 day, 1/3 the golden hour, 2/3 dusk, 1 night. Blue mixed straight
    with orange is grey, so the evening goes by way of gold; paint them as one gradient down to the horizon"""
    s = _style.CURRENT
    night = tone('night')
    keys = ((deep_sky(0.25), C.mixc(tone('sky'), s.paper, 0.4)),
            (deep_sky(0.5), C.mixc(s.accent, s.paper, 0.4)),
            (C.mixc(C.mixc(night, s.primary, 0.45), s.soft, 0.12), C.mixc(C.mixc(s.accent, tone('alarm'), 0.3), s.paper, 0.1)),
            (C.mixc(night, s.ink, 0.5), C.mixc(night, s.primary, 0.22)))
    q = C.clamp(h) * 3
    i = min(2, int(q))
    k = C.smooth(q - i)
    return tuple(C.mixc(a, b, k) for a, b in zip(keys[i], keys[i + 1]))


def landscape():
    """is the screen wider than tall (lay a scene out for 16:9) or not (for 9:16)?"""
    return C.W >= C.H


def fit(z, x, y):
    """a framing (zoom, x, y) moved just enough to stay inside the drawn picture"""
    hw, hh = C.W / 2 / z, C.H / 2 / z
    return (z, C.clamp(x, hw, C.W - hw), C.clamp(y, hh, C.H - hh))


def glow(ctx, x, y, r, col, a):
    """a soft round light (a lamp, a screen, a beacon) over everything under it; a = its strength 0..1"""
    import cairo
    if a <= 0.01:
        return
    g = cairo.RadialGradient(x, y, 1, x, y, r)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.save(); ctx.set_source(g)
    with C.bleed():
        ctx.rectangle(x - r, y - r, 2 * r, 2 * r); ctx.fill()
    ctx.restore()


# ---------- things that come and go with the dial ----------
SOFT = 0.06         # how much of the dial one thing takes to come or go: a quarter of a second when a film turns the
#                     whole dial in four. A place never swaps drawings at a number: `if d > 0.5` is a pop in the film
HOLDS = (0.0, 0.25, 0.5, 0.75, 1.0)             # where films hold the dial: nothing may be caught half there
_half = []                                      # what come() and pieces() gave that is neither there nor not (the check)


def _noted(q):
    """q, noted for the check when a thing is caught on its way"""
    if 0.03 < q < 0.97:
        _half.append(q)
    return q


def come(d, at, soft=SOFT):
    """0 while the dial is short of `at`, 1 past it, eased over a short stretch around it (1 - come() to go). The stretch
    steps aside from 0, 1/4, 1/2, 3/4 and 1, where films hold the dial, so nobody stands there half gone"""
    for h in HOLDS:
        if abs(at - h) < soft / 2:
            at = h + math.copysign(soft / 2, at - h) if 0 < h < 1 else abs(h - soft / 2)
    return _noted(C.smooth(C.clamp((d - at) / soft + 0.5)))


def pieces(n, k, soft=SOFT):
    """[(i, how far in 0..1)] of n like things that come one after the other as k goes 0..1 (notes on a fridge, drops,
    a pile that grows): use it where a count follows the dial, never int(n * k), which pops one in every time"""
    w = min(soft, 0.7 / max(n, 1))
    lag = (1 - w) / max(1, n - 1)
    out = []
    for i in range(n):
        a = i * lag                                           # it starts here, or early enough to be in its place when a
        for h in HOLDS[1:-1] + (C.smooth(0.25), C.smooth(0.75)):   # film holds the dial (as it is, or eased)
            a = h - w if a < h < a + w else a
        q = _noted(C.smooth(C.clamp((k - a) / w)))
        if q > 0.004:
            out.append((i, q))
    return out


def arrive(ctx, k, x, y, fn, drop=0.0, small=0.6):
    """draw fn() as it comes (k = 0 not there, 1 in its place) or goes: it fades while it grows from `small` of its size
    about its foot (x, y), `drop` px above where it will stand"""
    if k <= 0.004:
        return
    if k >= 0.996:
        fn(); return

    def on():
        with C.at(ctx, x, y - drop * (1 - k), scale=small + (1 - small) * k):
            ctx.translate(-x, -y)
            fn()
    C.group(ctx, on, C.clamp(k * 1.6))


def all_scenes():
    """[(slug, fields, body)] of every scene, ready ones first"""
    out = []
    for slug in sorted(os.listdir(DIR)) if os.path.isdir(DIR) else []:
        p = os.path.join(DIR, slug, 'scene.md')
        if os.path.exists(p):
            f, b = _styles.read(p)
            out.append((slug, f, b))
    return sorted(out, key=lambda s: (s[1].get('status') != 'ready', s[1].get('group', ''), s[0]))


def load(slug):
    """the scene module of scenes/<slug>/scene.py (its layout, framings, back and front)"""
    path = os.path.join(DIR, slug, 'scene.py')
    if not os.path.exists(path):
        raise FileNotFoundError(f'scene "{slug}" is not built yet: scenes/{slug}/scene.md is its recipe')
    spec = importlib.util.spec_from_file_location(f'scene_{slug.replace("-", "_")}', path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.slug = slug
    return m


def frame(cam, t, scene, name, cut=True):
    """put the camera on one of the scene's framings at second t (cut=True: a hard cut, else an eased move)"""
    z, x, y = scene.framings()[name]
    return cam.cut(t, z, x, y) if cut else cam.key(t, z, x, y)


def draw(ctx, t, scene, dial=0.0, between=None, **o):
    """the whole place in one call: back, then between(ctx) (the film's cast), then front"""
    scene.back(ctx, t, dial, **o)
    if between:
        between(ctx)
    scene.front(ctx, t, dial, **o)


SEATED_LEG = 0.2214            # a seated stand-in's seat top above its feet, in standing heights (pop-sam's 'sit-chair')


def standin(ctx, x, y, h, kind='bust'):
    """a grey stand-in person for review sheets: x, y = the chest bottom (bust), the feet (stand) or the seat top the
    hips rest on (seated: facing the camera or from behind; seated-l, seated-r: from the side, facing left or right);
    h = its standing height"""
    from . import look
    col = C.alpha(C.mixc(look.S().muted, look.S().paper, 0.3), 0.85)
    if kind == 'stand':
        hr = h * 0.11
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.13, y - h * 0.78, h * 0.26, h * 0.78, h * 0.1), col, shadow=False)
        look.block(ctx, lambda: ctx.arc(x, y - h + hr, hr, 0, C.TAU), col, shadow=False)
    elif kind in ('seated', 'seated-l', 'seated-r'):
        _seated(ctx, x, y, h, kind, col)
    else:
        hr = h * 0.2
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.36, y - h * 0.52, h * 0.72, h * 0.6, h * 0.24), col, shadow=False)
        look.block(ctx, lambda: ctx.arc(x, y - h + hr, hr, 0, C.TAU), col, shadow=False)


def _seated(ctx, x, y, h, kind, col):
    """the seated stand-in: the hips on the seat top (x, y), the trunk and head over them, the thighs along the seat
    (toward the camera: a short lap; from the side: level, toward the way it faces) and the shins down to its feet"""
    from . import look
    leg, hr = h * SEATED_LEG, h * 0.1
    top = y - h * 0.37                                      # the shoulders
    look.block(ctx, lambda: C.rrect(ctx, x - h * 0.12, top, h * 0.24, h * 0.39, h * 0.09), col, shadow=False)
    look.block(ctx, lambda: ctx.arc(x, top - hr * 1.1, hr, 0, C.TAU), col, shadow=False)
    if kind == 'seated':                                    # the knees toward the camera: a lap, two shins
        look.block(ctx, lambda: C.rrect(ctx, x - h * 0.12, y - h * 0.035, h * 0.24, h * 0.08, h * 0.035), col, shadow=False)
        for q in (-1, 1):
            look.block(ctx, lambda q=q: C.rrect(ctx, x + q * h * 0.06 - h * 0.042, y + h * 0.01, h * 0.084, leg - h * 0.01, h * 0.035), col, shadow=False)
        return
    f = 1 if kind == 'seated-r' else -1
    kx = x + f * h * 0.26                                   # the knee
    look.block(ctx, lambda: C.rrect(ctx, min(x, kx) - h * 0.04, y - h * 0.07, abs(kx - x) + h * 0.08, h * 0.085, h * 0.04), col, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, kx - h * 0.045, y - h * 0.03, h * 0.08, leg + h * 0.03, h * 0.035), col, shadow=False)
    look.block(ctx, lambda: C.rrect(ctx, kx - h * 0.045 + f * h * 0.02, y + leg - h * 0.03, h * 0.1, h * 0.03, h * 0.015), col, shadow=False)


def standins(ctx, scene):
    """every stand-in the scene lists in STANDINS ({anchor: 'bust' | 'stand' | (kind, scale)}), at its person_h"""
    A = scene.layout()
    for name, kind in getattr(scene, 'STANDINS', {}).items():
        kind, k = kind if isinstance(kind, tuple) else (kind, 1.0)
        x, y = A[name][:2]
        standin(ctx, x, y, A.get('person_h', C.H * 0.4) * k, kind)


# ---------- the review sheet and the checks ----------
def _film(slugs, brand, wide_only=False):
    """a film made of every listed scene: wide at dial 0, wide at dial 1, then each other framing at dial 0.5"""
    from . import style
    from .camera import Camera
    style.load(brand)
    cam, shots, t = Camera(), [], 0.0
    for slug in slugs:
        sc = load(slug)
        fr = sc.framings()
        plan = [('wide', 0.0), ('wide', 1.0)] + ([] if wide_only else [(n, 0.5) for n in fr if n != 'wide'])
        for name, dial in plan:
            opts = getattr(sc, 'SHEET', {}).get(name, {})         # what the sheet switches on for this framing

            def shot(ctx, tt, sc=sc, dial=dial, t0=t, opts=opts):
                sc.back(ctx, tt - t0 + 1.0, dial, **opts)
                standins(ctx, sc)
                sc.front(ctx, tt - t0 + 1.0, dial, **opts)
            shot.__name__ = f'{slug} {name} {dial:g}'
            z, x, y = fr[name]
            cam.cut(t, z, x, y)
            shots.append((t, t + 1.0, shot))
            t += 1.0
    return types.SimpleNamespace(DUR=t, SHOTS=shots, CAM=cam, _dir=ROOT)


def sheet(path, slugs=None, brand=None, cols=4, wide_only=False):
    """a contact sheet of every ready scene (or the listed ones) in the given brand"""
    from . import render
    slugs = slugs or [s for s, f, _ in all_scenes() if f.get('status') == 'ready']
    m = _film(slugs, brand or os.path.join(ROOT, 'examples', 'blank', 'brand.json'), wide_only)
    render._film = m
    return render.sheet(m, path, cols=cols, at=0.5)


def pops(sc, secs=4.0, limit=25.0):
    """what jumps in one frame while a film turns the scene's whole dial in `secs` seconds, a minute into the film:
    [(dial, x, y, levels)], worst first. Only the dial turns: the scene's own life stands still at 61 s. A scene names the
    dials where something lands on purpose in HITS (a stamp on a page)"""
    from . import steady

    def draw(ctx, t):
        C.T = 61.0
        d = C.clamp(t / secs)
        sc.back(ctx, 61.0, d); sc.front(ctx, 61.0, d)
    found = [(round(q[0] / secs, 2), int(q[1]), int(q[2]), q[3]) for q in steady.steps(draw, -0.1, secs + 0.1, k=0.2)]
    return [q for q in found if q[3] > limit and all(abs(q[0] - h) > 0.02 for h in getattr(sc, 'HITS', ()))]


def scaled_clock(sc):
    """does the dial change how fast something runs (t * (a + b * dial))? Then turning it moves that thing by minutes of
    its own time at once. Two frames of a turning dial late in a film may not differ more than early in it: True if so"""
    import numpy as np
    from . import steady

    def moved(t0, d0, turn):
        def draw(ctx, t):
            C.T = t
            d = d0 + turn * (t - t0) / 4
            sc.back(ctx, t, d); sc.front(ctx, t, d)
        return float(np.abs(steady.picture(draw, t0 + 1 / 30, 0.15) - steady.picture(draw, t0, 0.15)).mean())
    early, late = (max(moved(t0, d, 1) - moved(t0, d, 0) for d in (0.35, 0.5, 0.65, 0.8)) for t0 in (7.0, 907.0))
    return late > early * 1.5 + 0.2


def held(sc):
    """[(dial, how far)] of the things come() and pieces() leave half there at a dial where films hold: empty when sound"""
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, 32, 32)
    out = []
    for d in HOLDS:
        ctx = cairo.Context(s_); ctx.scale(32 / C.W, 32 / C.H)
        _half.clear(); C.T = 2.0
        sc.back(ctx, 2.0, d); sc.front(ctx, 2.0, d)
        out += [(d, round(q, 2)) for q in _half]
    return out


_BY_HAND = re.compile(r'clamp\([^#\n]*\b(?:d|dial)\b[^#\n]*-\s*(?:[\d.]+\s*-\s*)?(?:i|j|order|rank)\b')


def by_hand(src):
    """[line number] where a scene times things that come one by one with the dial by hand (clamp(dial * 3 - i)): one of
    them is half there wherever a film holds the dial. come() and pieces() step aside from those places"""
    return [n for n, ln in enumerate(src.splitlines(), 1) if _BY_HAND.search(ln.split('#')[0])]


_MUD = re.compile(r"mixc\(tone\('sky'\), *(?:s|look\.S\(\))\.(?:primary|accent)\b")


def muddy_sky(src):
    """[line number] where a scene mixes the sky straight with the brand's main or accent colour: a warm one turns the sky
    grey. deep_sky() keeps the sky's own hue"""
    return [n for n, ln in enumerate(src.splitlines(), 1) if _MUD.search(ln.split('#')[0])]


def check_one(slug, brand):
    """what is wrong with one ready scene at the current screen size: [problem, ...]"""
    import numpy as np
    from . import style, render
    style.load(brand)
    bad = []
    try:
        sc = load(slug)
    except Exception as e:                                      # noqa: BLE001 (report any failure to load)
        return [f'{slug}: does not load: {e}']
    for n in NEEDS:
        if not callable(getattr(sc, n, None)):
            bad.append(f'{slug}: scene.py has no {n}()')
        elif not (getattr(sc, n).__doc__ or '').strip():
            bad.append(f'{slug}: {n}() has no one-line docstring')
    if bad:
        return bad
    if not (sc.__doc__ or '').strip():
        bad.append(f'{slug}: scene.py has no module docstring')
    with open(sc.__file__, encoding='utf-8') as f:
        src = f.read()
    bad += [f'{slug}: scene.py:{n} times things by hand with the dial, so one rests half there: use come() or pieces()' for n in by_hand(src)]
    bad += [f'{slug}: scene.py:{n} mixes the sky with the main colour, which turns to mud when that is warm: use deep_sky()' for n in muddy_sky(src)]
    fr = sc.framings()
    for need in ('wide', 'close'):
        if need not in fr:
            bad.append(f'{slug}: no "{need}" framing')
    for name, (z, x, y) in fr.items():
        hw, hh = C.W / 2 / z, C.H / 2 / z
        if z < 1 - 1e-6 or x - hw < -1 or x + hw > C.W + 1 or y - hh < -1 or y + hh > C.H + 1:
            bad.append(f'{slug}: framing "{name}" looks past the drawn place (zoom {z}, centre {x:.0f}, {y:.0f})')
    for name, v in sc.layout().items():
        if isinstance(v, tuple) and len(v) == 2:
            x, y = v
            if not (-1 <= x <= C.W + 1 and -1 <= y <= C.H + 1):
                bad.append(f'{slug}: anchor "{name}" is off the screen ({x:.0f}, {y:.0f})')
        elif isinstance(v, tuple) and len(v) == 4:
            x, y, w, h = v
            vis = max(0, min(x + w, C.W) - max(x, 0)) * max(0, min(y + h, C.H) - max(y, 0))
            if vis < 0.5 * w * h:
                bad.append(f'{slug}: box "{name}" is mostly off the screen ({x:.0f}, {y:.0f}, {w:.0f}, {h:.0f})')

    def shot_at(dial):
        def fn(ctx, t):
            sc.back(ctx, t, dial); sc.front(ctx, t, dial)
        return fn
    pics = {}
    for dial in (0.0, 1.0):
        render._film = types.SimpleNamespace(DUR=10.0, SHOTS=[(0.0, 10.0, shot_at(dial))], _dir=ROOT)
        try:
            pics[dial] = [render.frame(t, 0.125).astype(np.int16)[..., :3] for t in (1.0, 3.5)]
        except Exception as e:                                  # noqa: BLE001
            return bad + [f'{slug}: fails to draw at dial {dial:g}: {e}']
    from .camera import Camera
    for name, (z, x, y) in fr.items():                          # no see-through seam at any framing
        cam = Camera(); cam.key(0.0, z, x, y)
        render._film = types.SimpleNamespace(DUR=10.0, SHOTS=[(0.0, 10.0, shot_at(1.0))], CAM=cam, _dir=ROOT)
        a = render.frame(1.3, 0.5, finish=False)[..., 3]
        if a.min() < 250:
            ys = sorted(set((np.where(a < 250)[0] * 2).tolist()))
            bad.append(f'{slug}: framing "{name}" lets the bare canvas through (rows {ys[:3]}): two shapes that only '
                       f'touch leave a hairline; run the one behind under the other')
    a0, b0 = pics[0.0]
    if a0.std() < 12:
        bad.append(f'{slug}: the place is nearly one flat colour')
    if np.abs(a0 - b0).mean() < 0.15:
        bad.append(f'{slug}: nothing moves between 1.0 s and 3.5 s: a place needs its own slow life (a fan, a light, steam)')
    if np.abs(a0 - pics[1.0][0]).mean() < 1.0:
        bad.append(f'{slug}: dial 1 looks the same as dial 0')
    for d, x, y, v in pops(sc)[:3]:
        bad.append(f'{slug}: something appears, goes or jumps in one frame as the dial passes {d:g}, near ({x}, {y}): '
                   f'{v:.0f} levels. Bring it in with come(), pieces() or arrive()')
    if scaled_clock(sc):
        bad.append(f'{slug}: the dial changes how fast something runs (t * dial): late in a film turning it flings that '
                   f'thing about. Mix two motions of fixed speed: C.mix(f(t), f(2 * t), dial)')
    for d, q in held(sc)[:2]:
        bad.append(f'{slug}: at dial {d:g}, where films hold it, a thing is {q:.0%} there: move its moment a little')
    return bad


def check(brand=None, sizes=('1920x1080', '1080x1920')):
    """run check_one on every ready scene at every size, on every core. Returns the problem count."""
    brand = brand or os.path.join(ROOT, 'examples', 'blank', 'brand.json')
    ready = [s for s, f, _ in all_scenes() if f.get('status') == 'ready']
    lots = max(1, min(8, os.cpu_count() or 1))                  # each size split over the cores, one process a share
    runs = []
    with ThreadPoolExecutor(lots) as ex:
        for size in sizes:
            for k in range(lots):
                code = ('import sys; from motionkit import scenes; '
                        f'bad = [p for s in {ready[k::lots]!r} for p in scenes.check_one(s, {brand!r})]; '
                        'print("\\n".join(bad)); sys.exit(len(bad))')
                runs.append((size, ex.submit(subprocess.run, [sys.executable, '-c', code], cwd=ROOT, env=dict(os.environ, MK_SIZE=size),
                                             capture_output=True, text=True)))
    n = 0
    for size in sizes:
        done = [r.result() for z, r in runs if z == size]
        out = [ln for r in done for ln in (r.stdout + r.stderr).splitlines() if ln.strip()]
        if out:
            print(f'{size}:\n' + '\n'.join('  ' + ln for ln in sorted(out)))
        n += sum(r.returncode for r in done)
    print(f'scenes: {len(ready)} ready, {n} problem{"" if n == 1 else "s"} ({", ".join(sizes)})')
    return n


def main():
    """list the scenes that mention every word given, or draw their sheet, or check them"""
    ap = argparse.ArgumentParser(description='the places a film can happen in')
    ap.add_argument('words', nargs='*')
    ap.add_argument('--sheet', help='write a contact sheet of the ready scenes')
    ap.add_argument('--only', help='comma-separated scene names for the sheet')
    ap.add_argument('--wide', action='store_true', help='on the sheet, only the wide framing at dial 0 and 1')
    ap.add_argument('--brand', help='brand.json to draw them in (default: examples/blank)')
    ap.add_argument('--check', action='store_true', help='check every ready scene, landscape and vertical')
    a = ap.parse_args()
    if a.check:
        return 1 if check(a.brand) else 0
    if a.sheet:
        print(sheet(a.sheet, a.only.split(',') if a.only else None, a.brand, wide_only=a.wide))
        return 0
    words = [w.lower() for w in a.words]
    rows = [(s, f, b) for s, f, b in all_scenes() if all(w in f'{s} {f} {b}'.lower() for w in words)]
    for slug, f, _ in rows:
        print(f"{slug:24s} {f.get('status', '?'):7s} {f.get('good_for', '')}")
    print(f"\n{len(rows)} scene{'' if len(rows) == 1 else 's'}. Details: scenes/<name>/scene.md; "
          f"which scene for which moment: scenes/README.md")
    return 0


if __name__ == '__main__':
    sys.exit(main())
