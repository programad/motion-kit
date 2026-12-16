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
import argparse, importlib.util, os, subprocess, sys, types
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
    'metal':  lambda s: C.mixc(s.muted, s.paper, 0.25),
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
    return bad


def check(brand=None, sizes=('1920x1080', '1080x1920')):
    """run check_one on every ready scene at every size (each size in its own process). Returns the problem count."""
    brand = brand or os.path.join(ROOT, 'examples', 'blank', 'brand.json')
    ready = [s for s, f, _ in all_scenes() if f.get('status') == 'ready']
    n = 0
    for size in sizes:
        env = dict(os.environ, MK_SIZE=size)
        code = ('import sys; from motionkit import scenes; '
                f'bad = [p for s in {ready!r} for p in scenes.check_one(s, {brand!r})]; '
                'print("\\n".join(bad)); sys.exit(len(bad))')
        r = subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True)
        out = (r.stdout + r.stderr).strip()
        if out:
            print(f'{size}:\n' + '\n'.join('  ' + ln for ln in out.splitlines()))
        n += r.returncode if r.returncode else 0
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
