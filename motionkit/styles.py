"""The looks the kit can make: one folder per style under styles/, described by its style.md.

    python -m motionkit.styles              # every style: name, status, what it is good for
    python -m motionkit.styles neon         # only the styles that mention every word given
    python -m motionkit.styles --sheet out/style.jpg pixel-art      # the style's sample sheet: two style frames
                                            # and six ready scenes, drawn at full size with its manner and finish
    python -m motionkit.styles --frame out/one.png pixel-art --shot 3       # one of those pictures at 1920x1080
    python -m motionkit.styles --check      # every style with a brand.json loads, draws and finishes
    python -m motionkit.styles --gallery docs/STYLES.md                     # the page with every sample sheet
    python -m motionkit.styles --overview docs/img/styles-built.jpg         # every built style, one title frame each

A style is "ready" when a film in it was approved, "built" when the kit draws it today (tokens, manner, finish
and a sample sheet) but no film in it was approved yet, and a "recipe" when its first film still has to build the
drawing manner and the finish. See styles/README.md to add one.
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ROOT, 'styles')


def read(path):
    """(fields, body) of a style.md: the key: value lines between the --- markers, then the text"""
    with open(path) as f:
        text = f.read()
    fields, body = {}, text
    if text.startswith('---'):
        head, _, body = text[3:].partition('\n---')
        for ln in head.strip().splitlines():
            k, _, v = ln.partition(':')
            if k.strip():
                fields[k.strip()] = v.strip()
    return fields, body.strip()


def all_styles():
    """[(slug, fields, body)] of every style, ready ones first"""
    out = []
    for slug in sorted(os.listdir(DIR)):
        p = os.path.join(DIR, slug, 'style.md')
        if os.path.exists(p):
            f, b = read(p)
            out.append((slug, f, b))
    order = {'ready': 0, 'built': 1}
    return sorted(out, key=lambda s: (order.get(s[1].get('status', '').split()[0] if s[1].get('status') else '', 2), s[0]))


PEOPLE = (('pop-ana', 'wave', 'happy', 0.14), ('pop-bruno', 'shrug', 'worried', 0.375), ('pop-kofi', 'cheer', 'happy', 0.595),
          ('pop-mei', 'point', 'smug', 0.875))          # the people shot of every sample sheet: who, pose, face, x (a
                                                        # share of the width: the pointing hand stops short of Kofi)
SHEET_SCENES = (('late-night-desk', 0.0), ('terminal', 0.6), ('pitch-stage', 0.3), ('phone-screen', 0.2),
                ('server-room', 1.0), ('standup-circle', 0.2))


def brand_of(slug):
    """the brand.json of a style folder (or the path itself when a brand file is given)"""
    return slug if slug.endswith('.json') else os.path.join(DIR, slug, 'brand.json')


def _sample_film(brand):
    """a film of the style's sample pictures: a title frame, a card frame, four people, then six ready scenes with stand-ins"""
    import types
    from . import core as C, look, style, scenes, faces, widgets, finish
    S = style.load(brand)
    W, H = C.W, C.H

    def title(ctx, t):
        look.backdrop(ctx, t)
        look.title(ctx, S.name.upper(), W / 2, H * 0.36, C.fit_size(S.name.upper(), W * 0.84, 150, 'display'), 'primary')      # the whole name, however long
        look.pill(ctx, 'the same shapes, another hand', W / 2, H * 0.5, 40, 'ink', 'paper')
        names = [n for n in ('primary', 'secondary', 'accent', 'soft', 'muted', 'paper', 'ink') if n in S.colors]
        sw = W * 0.09
        x0 = W / 2 - (len(names) * sw * 1.25 - sw * 0.25) / 2
        for i, n in enumerate(names):
            x = x0 + i * sw * 1.25
            look.block(ctx, lambda x=x: C.rrect(ctx, x, H * 0.64, sw, sw, S.radius * 0.6), n)
            look.label(ctx, n, x + sw / 2, H * 0.64 + sw + 44, C.fit_size(n, sw * 1.15, 26, 'text'), S.on('bg'), 'text')
    def card(ctx, t):
        look.backdrop(ctx, t, 'bg')
        look.card(ctx, W * 0.07, H * 0.14, W * 0.5, H * 0.72)
        C.text_lines(ctx, ['A card with', 'words in it', '1 234 567'], W * 0.07, H * 0.14, W * 0.5, H * 0.44, 78,
                     S.col(S.on('paper')), 'text', 'l')
        widgets.bars(ctx, W * 0.11, H * 0.56, W * 0.42, H * 0.24, [3, 5, 4, 8, 6, 9], colors=('secondary', 'primary', 'accent'))
        look.block(ctx, lambda: ctx.arc(W * 0.77, H * 0.42, H * 0.17, 0, C.TAU), 'accent')
        faces.face(ctx, W * 0.77, H * 0.42, H * 0.17, 'happy', t)
        look.bubble(ctx, W * 0.62, H * 0.66, W * 0.3, H * 0.15, 'paper', tail='tl')
        C.text_box(ctx, 'hello there', W * 0.62, H * 0.66, W * 0.3, H * 0.15, 54, S.col(S.on('paper')), 'text')
        look.pill(ctx, 'a pill', W * 0.77, H * 0.16, 36, 'primary', S.on('primary'))
    def people(ctx, t):
        # the people in the look's own manner (look.character): its line, its inks, its texture, not pasted on flat
        from . import figure
        look.backdrop(ctx, t, 'bg')
        look.block(ctx, lambda: ctx.rectangle(-40, H * 0.86, W + 80, H * 0.2), scenes.tone('floor'), shadow=False)
        for i, (who, pose, ex, fx) in enumerate(PEOPLE):
            x, y = W * fx, H * 0.88
            look.character(ctx, lambda c, who=who, pose=pose, ex=ex, x=x, y=y, i=i: figure.person(
                c, x, y, H * 0.62, who, pose, expr=ex, t=t, seed=i), at=(x, y))
    shots, t = [(0.0, 1.0, title), (1.0, 2.0, card), (2.0, 3.0, people)], 3.0
    for slug, dial in SHEET_SCENES:
        sc = scenes.load(slug)
        opts = getattr(sc, 'SHEET', {}).get('wide', {})

        def shot(ctx, tt, sc=sc, dial=dial, t0=t, opts=opts):
            sc.back(ctx, tt - t0 + 1.0, dial, **opts)
            scenes.standins(ctx, sc)
            sc.front(ctx, tt - t0 + 1.0, dial, **opts)
        shot.__name__ = slug
        shots.append((t, t + 1.0, shot)); t += 1.0
    return types.SimpleNamespace(DUR=t, SHOTS=shots, _dir=ROOT, post=lambda fr, tt: finish.apply(fr, tt))


def _save(surface, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or '.', exist_ok=True)
    if path.lower().endswith(('.jpg', '.jpeg')):
        import subprocess, tempfile
        tmp = tempfile.mktemp(suffix='.png')
        surface.write_to_png(tmp)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-q:v', '3', path], check=True)
        os.remove(tmp)
    else:
        surface.write_to_png(path)
    return path


def frame(slug, shot=0):
    """one sample picture of a style at full size, finished: a (h, w, 4) uint8 BGRA array"""
    from . import render
    m = _sample_film(brand_of(slug))
    render._film = m
    return render.frame(m.SHOTS[shot][0] + 0.5, 1.0)


def sheet(slug, path, cols=3, tw=640):
    """the style's sample sheet: every sample picture drawn at full size with the finish, then laid out small"""
    import cairo
    from . import render, core as C
    m = _sample_film(brand_of(slug))
    render._film = m
    th = int(tw * C.H / C.W)
    n = len(m.SHOTS)
    rows = -(-n // cols)
    pad = 10
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * (tw + pad) + pad, rows * (th + pad) + pad)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for i, (t0, t1, fn) in enumerate(m.SHOTS):
        fr = render.frame(t0 + 0.5, 1.0)
        img = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])
        ctx.save(); ctx.translate(pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + pad)); ctx.scale(tw / C.W, tw / C.W)
        ctx.set_source_surface(img, 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST); ctx.paint(); ctx.restore()
    return _save(s, path)


def overview(path, cols=8, tw=640, pad=8, width=1920):
    """every built style on one picture, one title frame each, by name: the picture at the top of the gallery, laid out
    `cols` across and scaled down to `width` px (a docs picture stays under 1920 px and about 500 KB)"""
    import cairo
    from . import core as C
    slugs = sorted(s for s, f, _ in all_styles() if (f.get('status') or '').split()[:1] == ['built']
                   and os.path.exists(os.path.join(DIR, s, 'brand.json')))
    th = int(tw * C.H / C.W)
    rows = -(-len(slugs) // cols)
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, cols * (tw + pad) + pad, rows * (th + pad) + pad)
    ctx = cairo.Context(s)
    ctx.set_source_rgb(0.1, 0.1, 0.12); ctx.paint()
    for i, slug in enumerate(slugs):
        fr = frame(slug, 0)
        img = cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_ARGB32, fr.shape[1], fr.shape[0])
        ctx.save(); ctx.translate(pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + pad)); ctx.scale(tw / C.W, tw / C.W)
        ctx.set_source_surface(img, 0, 0); ctx.get_source().set_filter(cairo.FILTER_BEST); ctx.paint(); ctx.restore()
    if width and s.get_width() > width:
        k = width / s.get_width()
        small = cairo.ImageSurface(cairo.FORMAT_RGB24, width, round(s.get_height() * k))
        c2 = cairo.Context(small); c2.scale(k, k)
        c2.set_source_surface(s, 0, 0); c2.get_source().set_filter(cairo.FILTER_BEST); c2.paint()
        s = small
    _save(s, path)
    return f'{path}: {len(slugs)} built styles'


def check():
    """every style that has a brand.json: it loads, names a known manner and known finish steps, draws and finishes;
    and the finish self-test (finish.selftest) catches every fault it is for"""
    from . import manners, finish, style
    bad = []
    for slug, f, _ in all_styles():
        b = os.path.join(DIR, slug, 'brand.json')
        if not os.path.exists(b):
            if f.get('status') in ('ready', 'built') and not f.get('brand'):
                continue
            continue
        try:
            S = style.load(b)
            if S.manner and S.manner not in manners.MANNERS:
                bad.append(f'{slug}: unknown manner "{S.manner}"')
            for st in S.finish:
                if (st if isinstance(st, str) else st[0]) not in finish.STEPS:
                    bad.append(f'{slug}: unknown finish step {st}')
            for name, path in S.raw['fonts'].items():
                if not os.path.exists(os.path.join(DIR, slug, path)):
                    bad.append(f'{slug}: font "{name}" is missing ({path})')
            if _contrast_bad(S):
                bad.append(f'{slug}: {_contrast_bad(S)}')
            from . import render
            m = _sample_film(b)
            render._film = m
            for t0, _, fn in m.SHOTS[:3]:
                render.frame(t0 + 0.5, 0.25)
        except Exception as e:                                  # noqa: BLE001 (report any failure)
            bad.append(f'{slug}: {type(e).__name__}: {e}')
    bad += [f'finish self-test: {m}' for m in finish.selftest()]   # the grid floor, offset print, tooth and macro
    print('\n'.join(bad) if bad else 'styles: every brand loads, draws and finishes')
    return len(bad)


def _contrast_bad(S):
    """words must read: the page against the colour type is written in on it"""
    from . import style
    c = style.contrast(S.bg, S.col(S.on('bg')))
    if c < 4.5:
        return f'type on the page has a contrast of {c:.1f} (4.5 and more reads well)'
    c = style.contrast(S.paper, S.col(S.on('paper')))
    if c < 4.5:
        return f'type on a card has a contrast of {c:.1f} (4.5 and more reads well)'
    return ''


def gallery(path):
    """write the picture book of every built and ready style: name, what it is for, its first line and its sample sheet"""
    lines = ['# Style gallery', '',
             'Every look the kit draws today, with its sample sheet: the same title frame, card frame, four people (drawn in',
             'the look by `look.character`) and six ready scenes, drawn through the style\'s tokens, drawing manner and',
             'finish. This page is written by',
             '`python -m motionkit.styles --gallery docs/STYLES.md`; a style\'s own page says palette, line, type, texture,',
             'motion and what to watch for. To use one: copy its `brand.json` beside your film (with its `fonts/`), and end',
             'the film with `def post(fr, t): return finish.apply(fr, t)`.', '']
    rows = [(s, f, b) for s, f, b in all_styles() if (f.get('status') or '').split()[:1] in (['ready'], ['built'])]
    lines += ['All of them, one title frame each:', '', '![every built style](img/styles-built.jpg)', '']
    for slug, f, body in rows:
        first = ' '.join(l.strip() for l in body.strip().split('\n\n')[0].splitlines() if not l.startswith('-'))
        lines += [f"## {f.get('name', slug)}", '',
                  f"`{slug}` · {f.get('status').split()[0]} · [style page](../styles/{slug}/style.md)", '',
                  first, '', f"Good for: {f.get('good_for', '')}.", '']
        pv = f.get('preview')
        if pv and os.path.exists(os.path.join(os.path.dirname(DIR), pv)):
            lines += [f"![{f.get('name', slug)}]({os.path.relpath(os.path.join(os.path.dirname(DIR), pv), os.path.dirname(os.path.abspath(path)))})", '']
    open(path, 'w').write('\n'.join(lines))
    return f'{path}: {len(rows)} styles'


def main():
    """print the styles that mention every word given on the command line"""
    args = sys.argv[1:]
    if '--check' in args:
        return 1 if check() else 0
    if '--gallery' in args:
        print(gallery(args[args.index('--gallery') + 1]))
        return 0
    if '--overview' in args:
        print(overview(args[args.index('--overview') + 1]))
        return 0
    if '--sheet' in args or '--frame' in args:
        flag = '--sheet' if '--sheet' in args else '--frame'
        path, slug = args[args.index(flag) + 1], args[args.index(flag) + 2]
        if flag == '--sheet':
            print(sheet(slug, path))
        else:
            import cairo
            fr = frame(slug, int(args[args.index('--shot') + 1]) if '--shot' in args else 0)
            print(_save(cairo.ImageSurface.create_for_data(bytearray(fr.tobytes()), cairo.FORMAT_RGB24, fr.shape[1], fr.shape[0]), path))
        return 0
    words = [w.lower() for w in args]
    rows = [(s, f, b) for s, f, b in all_styles() if all(w in f'{s} {f} {b}'.lower() for w in words)]
    for slug, f, _ in rows:
        print(f"{slug:18s} {f.get('status', '?'):7s} {f.get('good_for', '')}")
        if f.get('status') in ('ready', 'built'):
            print(f"{'':26s} example {f.get('example')}, preview {f.get('preview')}")
    print(f"\n{len(rows)} style{'' if len(rows) == 1 else 's'}. Details: styles/<name>/style.md")
    return 0


if __name__ == '__main__':
    sys.exit(main())
